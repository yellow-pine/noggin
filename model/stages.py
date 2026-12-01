"""The Mech as data: its sub-assemblies (every part with its mesh file, neutral placement and material, the horns
and their four-bar chains) built from model/gimbal.py, model/neck.py and model/base.py, and assemble() putting
sub-assemblies at frames into one document (geometry.STAGES, geometry.MECH). pose() gives every part's world transform at a horn angle by
the four-bar kinematics (model/linkage.py), exactly, without simulating. Part names carry a ":1" suffix, as MuJoCo's
bodies and the GLBs' nodes."""

import functools
import math
import os
from collections import namedtuple

import numpy as np

from model import base as candidates
from model import geometry as g
from model import gimbal, linkage, neck, skin

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OURS = os.path.join(
    REPO, "model", "build", "ours"
)  # our printed parts and hardware envelopes (model/ours.py, just ours)
SERVO_G = 16.0  # docs/research/2026-10-31-electrical.md
STEP_G_CM3 = 1.9  # boards, battery, horn: STEP volume x a PCB-like density (approximation, flagged in mass_source)
BOARD = (STEP_G_CM3, "step volume x 1.9 g/cm3")
# the neck tube, solid metal (docs/research/2026-11-28-neck-tube-aluminium.md)
ALUMINIUM = (2.70, "aluminium, 2.70 g/cm3")

Part = namedtuple("Part", "file matrix material clip")  # clip: (axis, max) local-frame cut, the battery and servo leads
Loop = namedtuple("Loop", "joint solve coupler rockers rocker_pivot")  # rocker_pivot: (point, axis)
# A moving case's four-bar (#978): its crank from `point` to `pin`, the bar from `pin` to the fixed `anchor`; `solve` is
# linkage.four_bar seen from the case (the fixed part its rocker), the output its rocker's turn times Direct's sign
Reaction = namedtuple("Reaction", "point pin anchor driven bar fixed solve")
Direct = namedtuple(
    "Direct", "joint driven sign reaction", defaults=(None,)
)  # concentric 1:1, or a moving case's four-bar
Horn = namedtuple(
    "Horn", "pivot limits crank loops still frame rods direct", defaults=((), None)
)  # still: joints recorded as 0 (not in this chain); frame: the sub-assembly's 4x4; rods: its Rods
# A rod riding another moving part, the `carrier` (the Mech's pitch push-rods on the bail, #663; each lower lid's
# link on its lid bar, #698): `part` on a `joint` at `arm` (about `axes`: two, a universal joint), its other end on
# `lever`, the lever of the parts `driven` turn on their own `hinge` (joint, point, axis): a loop closed at `lever` as a
# four-bar is at its rocker pin.
Rod = namedtuple("Rod", "joint part carrier arm axes hinge driven lever")
Sub = namedtuple("Sub", "parts horns")
Doc = namedtuple("Doc", "doc parts horns")
Pose = namedtuple("Pose", "parts joints")


def align(*frames, **kw):
    """4x4 taking the local frame onto the world frame, mm (geometry.align_rows)."""
    return np.array(g.align_rows(*frames, **kw))


def translate(p):
    return align(p)


def stl(stem):
    """Our part's mesh (just ours): a printed part or a hardware envelope."""
    return os.path.join(OURS, stem + ".stl")


def stem(file):
    """The part a mesh file holds (stl's inverse)."""
    return os.path.splitext(os.path.basename(file))[0]


def printed(stem):
    """Material of a printed part from geometry.PRINTED (density g/cm3, source label)."""
    key = next(k for k in g.PRINTED if k.split(" (")[0] == stem)
    return g.MATERIALS[g.PRINTED[key][1]]["density_g_cm3"], g.PRINTED[key][1]


def part(file, matrix=None, material=None, clip=None):
    return Part(file, np.eye(4) if matrix is None else matrix, material, clip)


def mounted(origin, tab_x, shaft, label, arm):
    """(servo part, horn part): the servo's tab mid-plane under its shaft at `origin`, tabs along tab_x, the horn's arm
    along `arm`."""
    seat = np.add(origin, np.multiply(g.SERVO_STEP["horn_seat"], shaft))
    return {
        f"{label} servo:1": part(
            stl("servo"),
            align(origin, tab_x, [-c for c in shaft], g.SERVO_STEP["shaft"]),
            (SERVO_G, "documented"),
            ("x", g.SERVO_STEP["lead"][0]),
        ),
        f"{label} horn:1": part(
            # spline side (local z 4.15) on the seat, the arm on the outer face (docs/research/2026-10-31-shafts.md)
            stl("horn"),
            align(
                np.add(seat, np.multiply(g.HORN_STEP["height"], shaft)), arm, [-c for c in shaft], g.HORN_STEP["hub"]
            ),
            (STEP_G_CM3, "step volume x 1.9 g/cm3"),
        ),
    }


def rocker_loop(joint, o2, a0, o4, b0, axis, coupler, rockers):
    return Loop(joint, linkage.four_bar(o2, a0, o4, b0, axis), coupler, rockers, (tuple(o4), tuple(axis)))


def base_sub():
    """base: the Mech's Torso (#685, #879, model/base.py), its lid, and on its foot the pack lying across x, its lead
    out to -x, the power-path board behind it (#858) and the switch board standing behind that (#828), the same in
    every head variant."""
    floor = candidates.FOOT_Z + candidates.FOOT_T
    pack = align((candidates.PACK[0] / 2, candidates.PACK_Y, floor - g.BATTERY_STEP["floor_z"]), g.Y)
    parts = {
        "torso:1": part(stl("torso"), None, printed("torso")),
        "torso lid:1": part(stl("torso lid"), None, printed("torso lid")),
        "pack:1": part(stl("battery"), pack, BOARD, ("y", g.BATTERY_STEP["lead_y"])),
    }
    boards = candidates.switch_board() | candidates.power_board() | candidates.port_board()
    parts |= {f"{name}:1": part(stl(mesh), at, BOARD) for name, (mesh, at) in boards.items()}
    parts["ballast:1"] = part(stl("ballast"), None, (candidates.SHOT_G_CM3, "steel shot, packed"))  # #879
    return Sub(parts, {})


def cranium_sub():
    """cranium: the boards in the Mech's head (#858, model/base.py): the cranium tray on the gimbal frame's
    plate, both Cores lying on it, each under its Shield, and the hub on its riser; it rides the head (RIDES)."""
    return _boards("cranium tray", candidates.cranium())


def _boards(stem, placed):
    """The carrier's part and the boards on it, placed (model/base.py)."""
    parts = {f"{stem}:1": part(stl(stem), None, printed(stem))}
    parts |= {f"{name}:1": part(stl(mesh), at, BOARD) for name, (mesh, at) in placed.items()}
    return Sub(parts, {})


def eyes_sub():
    """eyes: the Mech's eye gimbal (#630, model/gimbal.py) at rest, in its own frame: per eye the core, its
    cap, its liner, yoke, push-rod, upper and lower lid, lid bar and link; the tie-bar, the bail, the pitch bar and the frame; the
    eyes Core's servos with their horns on the drives, each a hinge MuJoCo drives (#663): each eye's two lids (the upper
    by its bar, the lower by its link off the same horn's inner hole, #967) and the pitch horn's bail through their
    four-bars, both yokes off the yaw horn's tie-bar, and each core pitched on its yoke by its push-rod off the bail (a
    Rod, #698). Kinematics and its report: model/gimbal.py."""
    parts, horns = {}, {}
    for s, (cx, _, _) in gimbal.EYE.items():
        at = translate(gimbal.EYE[s])
        sign = 1 if s == "L" else -1
        for name, stem, m in (
            ("eyeball core", "eyeball core", at),
            ("eyeball cap", f"{s} eyeball cap", at),
            ("pupil", f"{s} pupil", at),  # glued in its cap's seat (#1149)
            ("eye liner", f"{s} eye liner", at),  # on the frame, inside the cap's shell: no horn moves it (#967)
            ("yaw yoke", "yaw yoke", at),
            ("push-rod", "push-rod", translate((cx, 0, 0))),
            ("upper lid", f"{s} upper lid", at),
            ("lower lid", f"{s} lower lid", at),
            ("lid bar", "lid bar", translate((cx - sign * sum(gimbal.LID_X["bar"]) / 2, 0, 0))),
            ("lid link", "lid link", translate((cx - sign * sum(gimbal.LID_X["link"]) / 2, 0, 0))),
        ):
            parts[f"{s} {name}:1"] = part(stl(stem), m, printed(stem))
    for stem in ("tie-bar", "bail", "pitch bar", "gimbal frame"):
        parts[stem + ":1"] = part(stl(stem), None, printed(stem))
    for label, (face, shaft, tab, arm) in gimbal.drives().items():
        parts.update(mounted(gimbal.servo_origin(face, shaft), tab, shaft, label, arm))
    # the pitch horn's ends, whichever way it turns the gaze up (#967: up is its positive way now, the bail's arms
    # hanging from its axis)
    lo, hi = sorted(gimbal.servos(0, p)[1] for p in (gimbal.PITCH, -gimbal.PITCH))
    limits = {
        "yaw": (-gimbal.YAW, gimbal.YAW),
        "pitch": (lo, hi),
        "lid": tuple(e - gimbal.LID_REST for e in gimbal.LID_EDGES),
    }
    crank = gimbal.CRANK
    yaw = (0.0, gimbal.YAW_Y, gimbal.TIE_Z[1])  # the tie-bar's plane, under the yokes' cranks
    horns["yaw horn"] = Horn(
        {"point": yaw, "axis": g.Z},
        limits["yaw"],
        "yaw horn:1",
        [
            rocker_loop(
                f"{s} yaw pivot",
                yaw,
                (0.0, gimbal.YAW_Y + crank, yaw[2]),
                (x, 0.0, yaw[2]),
                (x, crank, yaw[2]),
                g.Z,
                "tie-bar:1",
                [f"{s} {p}:1" for p in ("yaw yoke", "eyeball core", "eyeball cap", "pupil")],
            )
            for s, (x, _, _) in gimbal.EYE.items()
        ],
        [],
        None,
    )
    horn, bail = (0.0, *gimbal.PITCH_HORN), (0.0, *gimbal.BAIL)
    horns["pitch horn"] = Horn(
        {"point": horn, "axis": g.X},
        limits["pitch"],
        "pitch horn:1",
        [
            rocker_loop(
                "bail pivot",
                horn,
                (0.0, horn[1] + crank, horn[2]),
                bail,
                (0.0, *gimbal.BAIL_TIP),
                g.X,
                "pitch bar:1",
                ["bail:1"],
            )
        ],
        [],
        None,
        [
            Rod(
                f"{s} push-rod",
                f"{s} push-rod:1",
                "bail:1",
                (x, *gimbal.BAIL_BALL),
                (g.X, g.Z),
                (f"{s} eyeball pitch", (x, 0.0, 0.0), (-1, 0, 0)),  # pitch up positive, as gimbal.core
                [f"{s} eyeball core:1", f"{s} eyeball cap:1", f"{s} pupil:1"],
                (x, 0.0, gimbal.LEVER),
            )
            for s, (x, _, _) in gimbal.EYE.items()
        ],
    )
    for s, (x, _, _) in gimbal.EYE.items():  # lid servo positive opens: about -x, as gimbal.moved
        horn = (x, *gimbal.LID_HORN)
        horns[f"{s} lid horn"] = Horn(
            {"point": horn, "axis": (-1, 0, 0)},
            limits["lid"],
            f"{s} lid horn:1",
            [
                rocker_loop(
                    f"{s} lid pivot",
                    horn,
                    (x, *np.add(gimbal.LID_HORN, gimbal.LID_PIN)),
                    (x, 0.0, 0.0),
                    (x, *gimbal.LID_PIN),
                    (-1, 0, 0),
                    f"{s} lid bar:1",
                    [f"{s} upper lid:1"],
                ),
                rocker_loop(
                    f"{s} lower lid pivot",  # up positive, as gimbal.lower
                    horn,
                    (x, *gimbal.LINK_PIN),
                    (x, 0.0, 0.0),
                    (x, *gimbal.LOWER_PIN),
                    (-1, 0, 0),
                    f"{s} lid link:1",
                    [f"{s} lower lid:1"],
                ),
            ],
            [],
            None,
        )
    return Sub(parts, horns)


def _neck_drives(labels, drives, stems):
    """(parts, horns): the neck Core's drives of `drives` (pan, tilt, jaw) with their servos (`labels`) and the printed
    `stems`, at rest in the head's frame (model/neck.py). Each drive turns its horn so the MuJoCo report and the Core's
    servo names apply (#642): the pan carries the yoke and the head, the tilt the head (neck.HEAD, those of its parts
    the document has, and what rides the head mount: RIDES), the mouth the jaw."""
    parts = {f"{stem}:1": part(stl(stem), None, printed(stem)) for stem in stems}
    for label, (face, shaft, tab, arm) in neck.drives().items():
        if label in labels:
            parts.update(mounted(gimbal.servo_origin(face, shaft), tab, shaft, label, arm))
    pins, head = neck.pins(), list(neck.HEAD)
    carried = {
        "pan": ["pan yoke:1", "tilt servo:1", "tilt horn:1", "tilt bar:1", *head],
        "tilt": head,
        "jaw": ["jaw:1"],
    }
    horns = {}
    for drive, crank, horn, bar in (
        ("pan", "pan horn:1", "pan horn", "pan bar:1"),
        ("tilt", "tilt horn:1", "tilt horn", "tilt bar:1"),
        ("jaw", "mouth horn:1", "jaw horn", "jaw bar:1"),
    ):
        if drive in drives:
            o4, _, o2, axis = pins[drive]
            loop = Loop(f"{drive} pivot", neck.LINKAGES[drive], bar, carried[drive], (tuple(o4), tuple(axis)))
            ends = sorted(neck.servo_for(drive, d) if d else 0.0 for d in neck.RANGES[drive])
            still = [f"{d} pivot" for d in ("pan", "tilt") if d != drive]  # the jaw rides them both
            horns[horn] = Horn({"point": o2, "axis": axis}, tuple(ends), crank, [loop], still, None)
    return Sub(parts, horns)


def neck_sub():
    """The neck tube in its socket on the Torso's floor (#1075), the fixed cervical carrier on its top, inverse nod
    drive, then a hollow bearing and standard-servo pan four-bar."""
    parts = {
        name: part(stl(name.removesuffix(":1")), None, printed(name.removesuffix(":1")))
        for role, name in neck.HEAD_CARRIERS.items()
        if role != "jaw"
    }
    parts["neck socket:1"] = part(stl("neck socket"), None, printed("neck socket"))
    parts["neck tube:1"] = part(stl("neck tube"), align(neck.TUBE_FOOT, g.X, neck.TUBE_AXIS), ALUMINIUM)
    tilt, pan = neck.HEAD_AXES["tilt"][0], neck.HEAD_AXES["pan"][0]
    for stem in ("tilt lever", "tilt reaction bar", "pan lever", "pan bar", "pan fixed cap", "pan moving cap"):
        parts[stem + ":1"] = part(stl(stem), None, printed(stem))
    parts["tilt servo:1"] = part(
        stl("standard servo"), align(neck.TILT_SHAFT, neck.TILT_CASE, (-1, 0, 0)), (55, "documented")
    )
    parts["tilt horn:1"] = part(stl("standard horn"), align(neck.TILT_SHAFT, g.Y, g.X), BOARD)
    parts["pan servo:1"] = part(
        stl("standard servo"), align(neck.PAN_SHAFT, neck.PAN_CASE, (0, 0, -1)), (55, "documented")
    )
    parts["pan horn:1"] = part(stl("standard horn"), align(neck.PAN_SHAFT, g.X, g.Z), BOARD)
    parts["pan bearing:1"] = part(stl("pan bearing"), translate((0, pan[1], neck.PAN_STUDY_Z[0])), (18, "documented"))
    head = [*neck.HEAD, "pan moving cap:1"]
    carried = [
        "nod plate:1",
        "tilt servo:1",
        "tilt horn:1",
        "tilt lever:1",
        "pan servo:1",
        "pan horn:1",
        "pan lever:1",
        "pan bar:1",
        "pan fixed cap:1",
        "pan bearing:1",
        *head,
    ]
    reaction = Reaction(
        neck.TILT_SHAFT,
        neck.TILT_PIN,
        neck.TILT_ANCHOR,
        ["tilt lever:1", "tilt horn:1"],
        "tilt reaction bar:1",
        "cervical carrier:1",
        neck.TILT_LOOP,
    )
    horns = {
        "tilt horn": Horn(
            {"point": tilt, "axis": g.X},
            tuple(sorted(neck.servo_for("tilt", d) for d in neck.RANGES["tilt"])),
            "nod plate:1",
            [],
            [],
            None,
            direct=Direct("tilt pivot", carried, -1, reaction),
        ),
        "pan horn": Horn(
            {"point": neck.PAN_SHAFT, "axis": g.Z},
            (-45, 45),
            ("pan horn:1", "pan lever:1"),
            [Loop("pan pivot", neck.LINKAGES["pan"], "pan bar:1", head, (pan, g.Z))],
            ["tilt pivot"],
            None,
        ),
    }
    return Sub(parts, horns)


def jaw_sub():
    """jaw: the Mech's jaw (#641, model/neck.py) at rest, in the head's frame: the jaw and its bar, the mouth
    servo with its horn on the drive; it rides the head (RIDES)."""
    return _neck_drives(("mouth",), ("jaw",), ("jaw", "jaw bar"))


def stand_sub():
    """stand: Stage 1's test stand (#720, model/base.py) under the gimbal frame's plate, the eyes Core upright on
    its back face."""
    return _boards("test stand", candidates.stand_boards())


def skull_sub():
    """skull: the realistic Skeleton's skull (#838; model/skeleton finishes it) as a Skin wears it (g.WORN), its bones
    drawn where they sit at rest in the head's frame, each on what carries it (RIDES): the skull and its calvaria on
    the gimbal frame, the mandible on the jaw, the seven cervical vertebrae on the cervical carrier."""
    return Sub({f"{stem}:1": part(stl(stem), None, printed(stem)) for stem in (g.WORN.get(s, s) for s in g.SKULL)}, {})


def skin_sub(shape):
    """<Skin shape>: its Shells cut from its Sculpt (g.SHELLS, model/morty/shells.py), each drawn in the head's frame at
    rest on what carries its Motion region (RIDES): the hair, the face and each brow on the head, the chin on the jaw,
    the shirt on nothing, fixed whatever the head does. The realistic Stage 3 wears it (g.SKINS), and the review file
    (model/review); physics weighs it on the mechanical one (WEIGHED)."""
    return Sub(
        {f"{shape} {n}:1": part(stl(f"{shape} {n}"), None, printed(f"{shape} {n}")) for n in g.SHELLS[shape]}, {}
    )


SUBS = {
    "eyes": eyes_sub,
    "neck": neck_sub,
    "jaw": jaw_sub,
    "base": base_sub,
    "cranium": cranium_sub,
    "stand": stand_sub,
    **{shape: functools.partial(skin_sub, shape) for shape in g.SHELLS},
    g.SKULL_SUB: skull_sub,
}
# The documents the model simulates: {document: {sub-assembly: its frame}}, each frame (origin, x axis, z axis) as
# geometry.align_rows: the Mech's Stages in every Skeleton, the last of them the head variant's (geometry.MECH)
DOCS = g.STAGES | g.MECH | g.DRESSED
RIDES = {
    "eyes": "head mount:1",  # the gimbal frame screwed on its flange
    "jaw": "head mount:1",  # the jaw on its lugs, the mouth servo in its collar
    "cranium": "gimbal frame:1",  # the cranium tray on its plate (#858)
    # a Skin's Shells (#850), each on the part its Motion region names (skin.MOTION); the fixed body's on none
    **{
        f"{shape} {n}:1": f"{carrier}:1"
        for shape, names in g.SHELLS.items()
        for n in names
        if (carrier := skin.MOTION[skin.region(f"{shape} {n}")])
    },
    # the realistic skull's bones (#838), each lying on its carrier, the calvaria on its skull's
    "skull:1": "gimbal frame:1",
    "calvaria:1": "gimbal frame:1",
    "mandible:1": "jaw:1",
    "worn skull:1": "gimbal frame:1",
    "worn calvaria:1": "gimbal frame:1",
    "worn mandible:1": "jaw:1",
    **{f"{v}:1": "cervical carrier:1" for v in g.NECK},
}  # clamped to that part (a sub-assembly's every part, or one part)


def assemble(doc, frames):
    """One document: each sub-assembly's parts and horns carried to its frame (parts static there unless a horn moves
    them), what RIDES a part clamped to it, so it rides every chain that part rocks on. Part names are unique across the
    sub-assemblies by construction."""
    parts, horns, owner = {}, {}, {}
    for name, frame in frames.items():
        sub, f = SUBS[name](), align(*frame)
        for pname, p in sub.parts.items():
            assert pname not in parts, pname
            parts[pname] = Part(p.file, f @ p.matrix, p.material, p.clip)
            owner[pname] = name
        horns.update({h: horn._replace(frame=f) for h, horn in sub.horns.items()})
    if doc.endswith("-mechanical"):  # the Skeleton mechanical (#704): each part that has a mechanical style drawn in it
        from model.printed import styled  # here: model.printed imports what imports this module

        parts = {n: p._replace(file=stl(styled(stem(p.file), mechanical=True))) for n, p in parts.items()}
    riders = {}  # carrier part -> parts clamped to it
    for sub, carrier in RIDES.items():
        riders.setdefault(carrier, []).extend(n for n in parts if owner[n] == sub or n == sub)

    def carried(names):
        out, todo = list(names), list(names)
        while todo:  # transitive: a carried part may carry more
            for n in riders.get(todo.pop(), []):
                if n not in out:
                    out.append(n)
                    todo.append(n)
        return [n for n in out if n in parts]  # the Stage's own

    for h, horn in horns.items():
        loops = [loop._replace(rockers=carried(loop.rockers)) for loop in horn.loops]
        direct = horn.direct._replace(driven=carried(horn.direct.driven)) if horn.direct else None
        horns[h] = horn._replace(
            loops=loops, rods=[rod._replace(driven=carried(rod.driven)) for rod in horn.rods], direct=direct
        )
    return Doc(doc, parts, horns)


class _Stages(dict):
    def __missing__(self, doc):
        self[doc] = assemble(doc, DOCS[doc])
        return self[doc]


STAGES = _Stages()  # built on first use: a document per DOCS key


class _Weighed(dict):
    def __missing__(self, doc):
        self[doc] = assemble(doc, g.WEIGHED[doc]) if g.WEIGHED.get(doc, DOCS[doc]) != DOCS[doc] else STAGES[doc]
        return self[doc]


# Each document as physics plays it (model/mjcf.py, model/mujoco_report.py): its STAGES one, a simulated one with the
# Skin its realistic document wears too (g.WEIGHED, #850)
WEIGHED = _Weighed()


# The pivots whose shanks are not one (#964): the bail, each core and the head turn on a pair, one each side, and all
# four lids on one shank through the frame's wall between the eyes (#967), counted at the L upper lid's
SHANKS = {
    "bail pivot": 2,
    **{f"{s} eyeball pitch": 2 for s in gimbal.EYE},
    **{f"{s} lower lid pivot": 0 for s in gimbal.EYE},
    "R lid pivot": 0,
    "tilt pivot": 2,
    "jaw pivot": 2,
}
PIVOT, TAB, HEAD, NUT = "M3 x 16 mm pivot screw", "M2 x 8 mm servo screw", "M3 x 10 mm head screw", "M3 nut"
FOOT = "M3 x 12 mm countersunk screw"


def fasteners(doc):
    """{fastener: count} the document takes (#964), counted from its horns, servos and head screws: per horn its pin on
    each coupler, per loop the coupler's pin on the rocker and the rocker's pivot (SHANKS), per rod its two pins (none on
    balls, a universal joint) and its hinge, per direct drive its reaction bar's anchor pin and its joint's shanks; two
    tab screws per servo, four per standard servo; the head screws (model/neck.py), each with its
    nut, through the test stand or the head mount; with the neck tube (#1075), a pivot screw across it per printed
    part on it (neck.TUBE_SCREWS) and the socket's countersunk screws up through the Torso's floor, each with its nut
    (neck.SOCKET_SCREWS). Sizes inferred (docs/build/parts.md)."""
    d = STAGES[doc]
    pins = 0
    for horn in d.horns.values():
        pins += max(1, len({loop.coupler for loop in horn.loops}))
        pins += sum(1 + SHANKS.get(loop.joint, 1) for loop in horn.loops)
        pins += sum((0 if np.ndim(r.axes) == 2 else 2) + SHANKS.get(r.hinge[0], 1) for r in horn.rods)
        if horn.direct and horn.direct.reaction:  # its reaction bar's pin on the fixed part, and the joint's own shanks
            pins += 1 + SHANKS.get(horn.direct.joint, 1)
    servos = sum(stem(p.file) == "servo" for p in d.parts.values())
    standards = sum(stem(p.file) == "standard servo" for p in d.parts.values())
    head = len(neck.HEAD_SCREWS) if {"test stand:1", "head mount:1"} & set(d.parts) else 0
    tube, foot = (len(n) if "neck tube:1" in d.parts else 0 for n in (neck.TUBE_SCREWS, neck.SOCKET_SCREWS))
    out = {PIVOT: pins + tube, TAB: 2 * servos + 4 * standards, HEAD: head, NUT: head + foot}  # a standard: two per tab
    return out | ({FOOT: foot} if foot else {})


def pose(stage, horn_name, deg):
    """Every part's world 4x4 with the horn at `deg` (degrees from neutral about its pivot axis) and the driven
    joint angles: its crank turned, its four-bars closed, then its Rods (each riding a part those moved). Raises
    linkage.Unreachable when a loop cannot close."""
    horn = stage.horns[horn_name]
    mats = {name: p.matrix for name, p in stage.parts.items()}
    f, f_inv = horn.frame, np.linalg.inv(horn.frame)  # the chain solves in its sub-assembly's frame

    moved = {}  # {part: its 4x4 from rest in that frame}

    def move(name, delta):
        mats[name] = f @ delta @ f_inv @ mats[name]
        moved[name] = delta @ moved.get(name, np.eye(4))

    if horn.direct:
        reaction = horn.direct.reaction
        output = horn.direct.sign * (reaction.solve(deg)[0] if reaction else deg)
        turn = linkage.rotation(horn.pivot["axis"], output, horn.pivot["point"])
        for name in horn.direct.driven:
            move(name, turn)
        joints = {**dict.fromkeys(horn.still, 0.0), horn.direct.joint: round(output, 2)}
        if reaction:
            for name in reaction.driven:
                mats[name] = (
                    f
                    @ turn
                    @ linkage.rotation(horn.pivot["axis"], deg, reaction.point)
                    @ f_inv
                    @ stage.parts[name].matrix
                )
            _, a, b = reaction.solve(deg)  # the bar's turn as the case sees it, then the case's
            twist = _angle(horn.pivot["axis"], np.subtract(b, a)) - _angle(
                horn.pivot["axis"], np.subtract(reaction.anchor, reaction.pin)
            )
            bar = output + math.degrees(twist)
            move(reaction.bar, linkage.rotation(horn.pivot["axis"], bar, reaction.anchor))
            joints |= {horn_name: deg, reaction.bar + " pivot": round(bar - output - deg, 2)}  # on the crank's pin
        return Pose(mats, joints)
    for crank in (horn.crank,) if isinstance(horn.crank, str) else horn.crank:
        move(crank, linkage.rotation(horn.pivot["axis"], deg, horn.pivot["point"]))
    joints, coupled = {j: 0.0 for j in horn.still}, set()
    for loop in horn.loops:
        rocker, a, b = loop.solve(deg)
        _, a0, b0 = loop.solve(0)
        axis = loop.rocker_pivot[1]
        twist = _angle(axis, np.subtract(b, a)) - _angle(axis, np.subtract(b0, a0))
        if loop.coupler not in coupled:  # a coupler driving two rockers (the Mech's tie-bar) moves once
            coupled.add(loop.coupler)
            move(loop.coupler, linkage.rotation(axis, math.degrees(twist), a) @ translate(np.subtract(a, a0)))
        turn = linkage.rotation(axis, rocker, loop.rocker_pivot[0])
        for name in loop.rockers:
            move(name, turn)
        joints[loop.joint] = round(rocker, 2)
    for rod in horn.rods:  # each closed on what the loops moved (#967): its carrier's pin, then its lever's hinge
        # shortcut: the hinge stands as at rest (no horn moves what its own Rod's lever turns on); carry it if one does
        joint, point, axis = rod.hinge
        arm = (moved.get(rod.carrier, np.eye(4)) @ [*rod.arm, 1])[:3]
        turn = _closing(point, axis, rod.lever, rod.arm, arm)
        hinge = linkage.rotation(axis, turn, point)
        for name in rod.driven:
            move(name, hinge)
        move(rod.part, gimbal._carry(rod.arm, rod.lever, arm, (hinge @ [*rod.lever, 1])[:3]))
        joints[joint] = round(turn, 2)
    return Pose(mats, joints)


def _closing(point, axis, lever, arm0, arm):
    """Degrees to turn `lever` about `axis` through `point` so it stays as far from the pin `arm` as it is from that
    pin at rest, `arm0` (a rod between them): of the two turns that do, the one that is none at rest. Raises
    linkage.Unreachable when the rod cannot span them."""
    axis, v = np.asarray(axis, float), np.subtract(lever, point)
    length = math.dist(lever, arm0)

    def turns(pin):  # R v . w = c, R v = v's part along the axis + cos (the rest) + sin (axis x v)
        w = np.subtract(pin, point)
        cos, sin = (v - (v @ axis) * axis) @ w, np.cross(axis, v) @ w
        c = (v @ v + w @ w - length**2) / 2 - (v @ axis) * (w @ axis)
        if abs(c) > math.hypot(cos, sin):
            raise linkage.Unreachable(f"a {length:.1f} mm rod cannot reach its lever from {pin}")
        mid, half = math.atan2(sin, cos), math.acos(c / math.hypot(cos, sin))
        return [math.degrees(math.remainder(mid + s * half, math.tau)) for s in (1, -1)]

    mode = int(np.argmin(np.abs(turns(arm0))))
    return turns(arm)[mode]


def _angle(axis, v):
    u, w = linkage._PLANE[tuple(axis)]
    return math.atan2(v[w], v[u])
