"""Trajectories (#179): each motion the Mech plays, the eye program's gestures and Rest through its eye gimbal's
command map (model/traces.py commands, #663) and the hero (model/render/hero.py, #642), played on each document
by MuJoCo (model/mjcf.py) through the servos' own dynamics, every part's place in the world per 100 ms frame: the one
source of motion the pictures render from (#150, poses()) and the web viewer's GLBs bake (web/build.py).
Each command goes straight to its servo, a DC motor behind its own P loop that reads it one PWM frame late
(mjcf.drive, #625): the load, the stall torque and the no-load speed set how fast it follows; contacts are off, as in
mjcf.pose.
`python -m model.trajectories [doc ...]` (`just trajectories`) writes model/build/trajectories/<doc>/<motion>.json for
every document (geometry.STAGES), skipping one whose files still carry its stamp: {"doc", "motion", "fps", "stamp",
"parts": {part: {"pos": [[x, y, z] metres per frame], "quat": [[w, x, y, z] per frame]}}}, each part's own frame (its
mesh's, as model/build/ours draws it) in MuJoCo's Z-up world."""

import glob
import hashlib
import json
import math
import os
import sys
from importlib.metadata import version

import mujoco
import numpy as np
import trimesh

from model import geometry, mjcf, neck, stages, traces
from model.render import hero, scene

OUT = os.path.join(mjcf.BUILD, "trajectories")
FPS = 1000 // traces.FRAME_MS
PWM_MS = 20  # a hobby servo takes a new pulse every 20 ms (50 Hz): the hero is commanded at that rate
# what a trajectory is computed from besides the Stage's meshes (stamp; their test files skipped): the Core program
# and its calibration too, which model/traces.py plays
SOURCES = [
    "model/geometry.py",
    "model/stages.py",
    "model/gimbal.py",  # the Mech's (#663)
    "model/skin.py",  # the Skin's Shells, drawn alone (#665)
    "model/neck.py",  # the Mech's (#641, #642), which stages.py places from
    "model/linkage.py",
    "model/base.py",
    "model/electrical.py",
    "model/mjcf.py",
    "model/printed/*.py",  # our parts
    "model/envelopes.py",
    "eyes/servo.py",  # the servo's speed and torque
    "model/servo_fit.json",  # the filmed servo's, once fitted
    "model/traces.py",
    "model/trajectories.py",
    "model/render/hero.py",
    "model/render/scene.py",
    "eyes/eyes.py",
    "eyes/gaze_trace.py",
    "eyes/calibration.json",
]


def hero_commands():
    """The hero as servo writes every PWM_MS, its first pose held from before ms 0 (the rest a gesture starts
    from)."""
    ms = round(hero.SECONDS * 1000)
    writes = [(t, s, d) for t in range(-PWM_MS, ms, PWM_MS) for s, d in hero.keys_at(max(t, 0) / 1000).items()]
    return writes, range(0, ms, traces.FRAME_MS)


def commands(doc, motion):
    """(writes, frame times) of the motion: a gesture or Rest through the eye gimbal (#663), or the hero (#642), the
    one motion that turns the neck and jaw."""
    return hero_commands() if motion == "hero" else traces.commands(motion)


def play(model, writes, times, read=lambda data: (data.xpos.copy(), data.xquat.copy())):
    """read(data) at each of times (ms), by default (xpos, xquat) per body: the Mech settled (mjcf.pose) at the writes
    before ms 0, then every write from ms 0 on sent to its servo (a Core's servo name, or its horn's) at its time;
    writes to servos the model lacks are skipped."""
    actuators = {model.actuator(k).name for k in range(model.nu)}
    horns = {s: h for s, h in scene.HORNS.items() if h in actuators} | {h: h for h in actuators}
    writes = [(ms, horns[s], d) for ms, s, d in writes if s in horns]
    command = {h: d for ms, h, d in writes if ms < 0}
    data = mjcf.pose(model, command)
    assert all(h in command for _, h, _ in writes), "every servo is placed before ms 0"
    driven = list(command)
    ids = [model.actuator(h).id for h in driven]
    per_ms = round(0.001 / model.opt.timestep)
    i, step, out = sum(ms < 0 for ms, _, _ in writes), 0, []
    flags = model.opt.disableflags
    model.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_CONTACT
    try:
        for t in times:
            while step < t * per_ms:
                while i < len(writes) and writes[i][0] <= step / per_ms:
                    command[writes[i][1]] = writes[i][2]
                    i += 1
                data.ctrl[ids] = [math.radians(command[h]) for h in driven]
                mujoco.mj_step(model, data)
                step += 1
            out.append(read(data))
    finally:  # the model is the caller's: its contacts come back on
        model.opt.disableflags = flags
    return out


def stamp(doc):
    """sha256 of SOURCES, the Stage's meshes and the MuJoCo and CoACD versions: a trajectory that no longer carries
    it is stale."""
    h = hashlib.sha256(f"mujoco {version('mujoco')} coacd {version('coacd')}".encode())
    paths = [p for pattern in SOURCES for p in sorted(glob.glob(os.path.join(stages.REPO, pattern)))]
    carriers = {neck.HEAD_CARRIERS["fixed"], neck.HEAD_CARRIERS["jaw"]}
    if carriers <= stages.STAGES[doc].parts.keys() and mjcf.finished():  # the bones mjcf.spec loads it with
        paths += [stages.stl(stem) for stem in geometry.SKULL]
    for path in [p for p in paths if not os.path.basename(p).startswith("test_")] + sorted(
        {p.file for p in stages.WEIGHED[doc].parts.values()}  # what mjcf.spec weighs: a Skin it is drawn without too
    ):
        h.update(os.path.relpath(path, stages.REPO).encode() + b"\0" + open(path, "rb").read())
    return h.hexdigest()


def motions(doc):
    """The document's motions: every gesture and Rest through its eye gimbal (#663), and the hero (#642) on a Stage
    with the neck."""
    return [*traces.MOTIONS, *(["hero"] if "pan horn" in stages.STAGES[doc].horns else [])]


def bake(doc, names=None):
    """model/build/trajectories/<doc>/<motion>.json for each of names (default motions(doc)), the paths returned."""
    model, key, paths = mjcf.model(doc, collide=False), stamp(doc), []  # contacts are off: no CoACD (#276)
    os.makedirs(os.path.join(OUT, doc), exist_ok=True)
    for name in names or motions(doc):
        frames = play(model, *commands(doc, name))
        parts = {
            model.body(b).name: {
                "pos": [np.round(pos[b], 6).tolist() for pos, _ in frames],
                "quat": [np.round(quat[b], 6).tolist() for _, quat in frames],
            }
            for b in mjcf.parts(model)
        }
        paths.append(os.path.join(OUT, doc, name + ".json"))
        with open(paths[-1], "w") as f:
            json.dump({"doc": doc, "motion": name, "fps": FPS, "stamp": key, "parts": parts}, f)
    return paths


def stale(doc):
    """True when a motion's file of the Stage is missing or no longer carries its stamp."""
    key, files = stamp(doc), [os.path.join(OUT, doc, m + ".json") for m in motions(doc)]
    return not all(os.path.isfile(f) and json.load(open(f))["stamp"] == key for f in files)


def poses(doc, motion):
    """The baked motion as [{part: 4x4 world matrix, metres} per frame]: what Blender poses each picture from (#150) and
    the web viewer's GLBs are baked from (web/build.py); a Stage in another Skin (geometry.DRESSED) plays the one it
    wears it on. Each part MuJoCo plays none of (the skull's bones, mjcf.spec; that Skin's Shells) rides its carrier
    (stages.RIDES) as model/stages.py places it on it, or stays where it is placed (a Shell on the Torso)."""
    parts = json.load(open(os.path.join(OUT, geometry.undressed(doc), motion + ".json")))["parts"]
    placed = stages.STAGES[doc].parts
    parts = {n: p for n, p in parts.items() if n in placed}
    rides = {}
    for name in (n for n in placed if n not in parts):
        carrier = stages.RIDES.get(name)  # one that rides needs its carrier baked
        rides[name] = (carrier, np.linalg.inv(placed[carrier].matrix if carrier else np.eye(4)) @ placed[name].matrix)
        rides[name][1][:3, 3] /= 1000  # mm to MuJoCo's metres
    frames = []
    for i in range(len(next(iter(parts.values()))["pos"])):
        frames.append({})
        for name, p in parts.items():
            m = trimesh.transformations.quaternion_matrix(p["quat"][i])  # w x y z, as MuJoCo's
            m[:3, 3] = p["pos"][i]
            frames[-1][name] = m
        for name, (carrier, rel) in rides.items():
            frames[-1][name] = frames[-1][carrier] @ rel if carrier else rel
    return frames


if __name__ == "__main__":
    for doc in [d for a in sys.argv[1:] for d in (geometry.STAGES if a == "all" else [a])] or geometry.STAGES:
        print(f"{doc}: {len(bake(doc))} trajectories" if stale(doc) else f"{doc}: fresh")
