"""Seam: model/base.py, the Mech's head variants (#686; Back alone since #712): where the boards go, the leads that
cross pan and tilt, and the ranking of their sim reports."""

import functools
import itertools

import numpy as np
import pytest
import trimesh
from scipy.spatial import ConvexHull, cKDTree

from model import base, envelopes, skeleton, skin, stages
from model import geometry as g
from model import gimbal as gm
from model.test_envelopes import BOXES, solid

TOUCH_MM = 0.5  # two parts touch: a fit's clearance (a pin in its bore, a servo in its collar) is under it


@pytest.mark.model
@pytest.mark.parametrize(
    "doc",
    [pytest.param(d, marks=pytest.mark.bones) if g.SKULL_SUB in g.STAGES[d] else d for d in sorted(g.STAGES)],
)  # the skull: its bones
def test_every_part_of_the_mech_is_mounted_on_the_assembly(doc):
    """#687: the Viewer and the pictures draw the Mech assembled, nothing lying apart: every part of each document
    touches one that leads, part on part, down to the Torso (Stage 1's test stand, #720). Each part's surface sampled about 1 mm apart, plus its
    vertices: two touching faces have samples closer than TOUCH_MM, two 1 mm apart none."""
    parts = stages.STAGES[doc].parts
    meshes = {n: trimesh.load(p.file, force="mesh").apply_transform(p.matrix) for n, p in parts.items()}
    points = {
        n: np.vstack([m.vertices, trimesh.sample.sample_surface(m, int(m.area), seed=0)[0]]) for n, m in meshes.items()
    }
    trees = {n: cKDTree(p) for n, p in points.items()}
    near = {n: set() for n in meshes}
    for a, b in itertools.combinations(meshes, 2):
        (lo_a, hi_a), (lo_b, hi_b) = meshes[a].bounds, meshes[b].bounds
        if not (np.maximum(lo_a - hi_b, lo_b - hi_a) < TOUCH_MM).all():
            continue
        close = points[a][((points[a] > lo_b - TOUCH_MM) & (points[a] < hi_b + TOUCH_MM)).all(axis=1)]  # by b alone
        if len(close) and trees[b].query(close, distance_upper_bound=TOUCH_MM)[0].min() < TOUCH_MM:
            near[a].add(b)
            near[b].add(a)
    reached, todo = set(), ["torso:1" if "torso:1" in parts else "test stand:1"]
    while todo:
        n = todo.pop()
        if n not in reached:
            reached.add(n)
            todo += near[n]
    assert sorted(set(parts) - reached) == []


def test_the_boards_stand_in_a_row_from_their_envelopes_extents():
    """The row's copy of the Envelopes' extents (ADR 0011) is theirs, and the boards stand side by side GAP apart with
    their backs on the plane asked for and their bottoms level (#687): the switch board, 32 tall, its middle on -90, the
    Shield, 30 tall, on -91."""
    for parts, (x0, x1), back, bottom in base.ROW:
        (lo, hi) = BOXES[parts[0][1]]
        assert (x0, x1) == (lo[0], hi[0])
        assert back == min(BOXES[mesh][0][1] for _, mesh in parts)
        assert bottom == min(BOXES[mesh][0][2] for _, mesh in parts)
    placed = {n: at[:3, 3] for n, (_, at) in base.standing(10.0, -90.0).items()}
    assert placed["Shield 1"] == pytest.approx((-26.75, 20.68, -91.0))
    assert placed["Core 1"] == pytest.approx(placed["Shield 1"])
    assert placed["switch board"] == pytest.approx((28.0, 14.6, -90.0))


def _box(mesh, m):
    """The Envelope's box placed by m: (low, high corner)."""
    v = np.array(list(itertools.product(*zip(*BOXES[mesh])))) @ m[:3, :3].T + m[:3, 3]
    return v.min(axis=0).round(2).tolist(), v.max(axis=0).round(2).tolist()


def test_the_cores_lie_on_the_cranium_tray_and_the_switch_and_power_path_boards_on_the_torsos_foot():
    """#858: each Core under its Shield lies flat on the cranium tray (base.TRAY_Z), Core 1 at -x, Core 2 its mirror
    image, 3 mm apart, the Core's USB-C end back; the hub on its riser, its port's end back at HUB_Y; the power-path
    board flat on the Torso's foot across his chest, and the switch board standing on it behind the board, its lever
    back and to his left (+x, #879), both within the Torso's box."""
    boards, ((x0, x1), (y0, y1), _) = base.cranium(), base.TORSO
    shield, core = (_box(*boards[f"{n} 1"]) for n in ("Shield", "Core"))
    assert core[0][2] == pytest.approx(base.TRAY_Z[1]) and shield[1][2] - core[0][2] == pytest.approx(21.46, abs=0.01)
    assert shield[0][0] == pytest.approx(-30.5) and shield[1][0] == pytest.approx(-1.5)
    assert core[1][1] > shield[1][1] - 2  # its USB-C end
    assert _box(*boards["Shield 2"]) == ([-shield[1][0], *shield[0][1:]], [-shield[0][0], *shield[1][1:]])
    hub = _box(*boards["hub"])
    assert hub[1][1] == pytest.approx(base.HUB_Y) and hub[0][2] == pytest.approx(base.HUB_Z)
    switch, power = _box(*base.switch_board()["switch board"]), _box(*base.power_board()["power-path board"])
    for lo, hi in (switch, power):
        assert (
            lo[2] == pytest.approx(base.FOOT_Z + base.FOOT_T) and x0 < lo[0] and hi[0] < x1 and y0 < lo[1] < hi[1] < y1
        )
    assert power[1][1] < switch[0][1] and 0 < switch[0][0]
    lever = base.switch_board()["switch board"][1] @ (-1.76, 15.16, 0.0, 1.0)  # its lever's tip, the Envelope's
    assert lever[:2] == pytest.approx((base.SWITCH_AT[0], switch[1][1]))
    assert base.HUB_LENGTH == BOXES["hub"][1][0] - BOXES["hub"][0][0]  # its copy of the Envelope's (ADR 0011)


@functools.cache
def _skull_faces():
    """The finished skull's hull, its calvaria on (#874), as its faces' plane equations."""
    whole = [trimesh.load(stages.stl(stem), force="mesh").vertices for stem in (skeleton.CAPPED, skeleton.CAP)]
    return ConvexHull(np.vstack(whole)).equations


def _depth_in_skull(points):
    """mm each point lies in from the nearest face of the finished skull's hull."""
    faces = _skull_faces()
    return -(faces[:, :3] @ np.transpose(points) + faces[:, 3:]).max(axis=0)


def _hub_mouth():
    """The corners of the hub's USB-C socket's mouth, in the head's frame."""
    _, m = base.cranium()["hub"]
    (_, x1), ys, zs = envelopes.HUB["usb"]
    return np.array([(x1, y, z) for y in ys for z in zs]) @ m[:3, :3].T + m[:3, 3]


@pytest.mark.model
@pytest.mark.bones
def test_the_boards_in_the_head_lie_inside_the_realistic_skull():
    """#858: each Core and Shield, the bulk capacitor and the tray's plate under them, at least the finished skull's WALL inside the cranium's
    hull, so the finish (model/skeleton) leaves its outside whole over them; the hub's port within 10 mm of the gimbal
    frame's plate."""
    boards = base.cranium()
    for name in ("Core 1", "Shield 1", "Core 2", "Shield 2", "bulk capacitor"):
        mesh, m = boards[name]
        points = np.array([v.toTuple() for v in solid(mesh).tessellate(0.5)[0]]) @ m[:3, :3].T + m[:3, 3]
        assert _depth_in_skull(points).min() >= skeleton.WALL, name
    plate = [
        (x, y, z) for x in (-30.5, 30.5) for y in (base.CORES_AT[1] - 15, base.CORES_AT[1] + 15) for z in base.TRAY_Z
    ]
    assert _depth_in_skull(plate).min() >= skeleton.WALL
    assert _hub_mouth()[:, 2].max() < gm.PLATE_Z[1] + 10.0


def test_the_usb_c_port_stands_behind_its_opening_low_on_his_back():
    """#1014 (#893's third round): the Mech's one USB-C port is in the Torso, its receptacle's mouth facing straight
    back (+y) with its middle at its opening's (skin.OPENINGS, OPENING_Z over the base plane), wholly inside it; the
    board lies on the Torso's riser, on its foot; and the base's copy of the Envelope's length is the Envelope's."""
    (_, m), (x, w, h, _) = base.port_board()["USB-C port"], skin.OPENINGS["USB-C port"]
    (_, x1), ys, zs = envelopes.PORT["usb"]
    mouth = np.array([(x1, y, z) for y in ys for z in zs]) @ m[:3, :3].T + m[:3, 3]
    assert m[:3, 0] == pytest.approx((0, 1, 0))  # its length back, the mouth's end last
    assert mouth.mean(axis=0)[[0, 2]] == pytest.approx((x, base.FOOT_Z + skin.OPENING_Z))
    assert np.ptp(mouth[:, 0]) < w and np.ptp(mouth[:, 2]) < h and mouth[0, 1] == pytest.approx(base.PORT_Y)
    assert _box(*base.port_board()["USB-C port"])[0][2] == pytest.approx(base.PORT_Z)
    assert base.PORT_LENGTH == BOXES["port"][1][0] - BOXES["port"][0][0]


def test_stage_1s_test_stand_stands_on_the_desk():
    """#720: geometry's copy of the stand's height (ADR 0011): Stage 1's frame puts the stand's foot (base.STAND_Z, the
    gimbal frame plate's underside less STAND_H) on z 0, the eye block on it."""
    (origin, x, z), *rest = g.STAGES["stage1"].values()
    assert rest == [(origin, x, z)] and origin[2] + base.STAND_Z == 0


def test_the_pack_lies_across_x_as_its_envelope_is_long_and_wide():
    """The Torso's copy of the pack's footprint (ADR 0011) is the battery Envelope's, its length along x."""
    lo, hi = BOXES["battery"]
    assert base.PACK == (hi[1] - lo[1], hi[0] - lo[0])


def test_the_leads_that_cross_pan_and_tilt_are_the_neck_servos_and_the_neck_cable():
    """The Cores ride the head (#858): the tilt and pan servos sit on the nod plate (their leads cross pan to the
    Shields), and the neck cable's two pairs from the power-path board cross both tilt and pan; the eyes' and the
    mouth's stay on the head, the pack's and the switch board's in the Torso."""
    assert base.leads(stages.STAGES["mech-back"]) == {"pan pivot": 4, "tilt pivot": 2}


def _report(pairs=(), hold=0.1, peak=0.2, rest=0.0, hz=20.0, leads=None, tip=30.0, printed=2, tilt=0.03):
    servo = {"hold_kgf_cm": hold, "peak_kgf_cm": peak, "rest_kgf_cm": rest, "rated_kgf_cm": 0.4, "stall_kgf_cm": 1.0}
    return {
        "mujoco": {
            "clearance_mm": 0.1,
            "loop_mm": 0.05,
            "pairs": [{"pair": list(p), "min_mm": mm} for p, mm in pairs],
            "residuals": {"tilt pivot": {"max_mm": tilt}, "pan pivot": {"max_mm": 0.01}},
            "actuators": {"tilt horn": {"hold_kgf_cm": hold, "rated_kgf_cm": 0.4}},
            "motions": {"servos": {"tilt horn": servo}},
            "vibration": {"tilt horn": {"servo_loop_hz": hz}, "pan horn": {"servo_loop_hz": hz + 5}},
            "tip_over": {"margin_mm": tip, "moving": {"margin_mm": tip}},
        },
        "variant": {
            "parts": ["torso:1", "Shield 1:1", "shelf:1"],
            "printed": printed,
            "leads": leads or {"pan pivot": 2},
        },
    }


def test_a_variant_whose_boards_meet_the_head_ranks_last_whatever_its_figures():
    bad = _report(pairs=[(("shelf:1", "L upper lid:1"), -2.0)], hold=0.01)
    ranked = base.rank({"mech-back": _report(hold=0.3), "mech-later": bad})
    assert ranked["order"] == ["mech-back", "mech-later"]
    assert ranked["variants"]["mech-later"]["gates"]["clearance"] == [["L upper lid:1", "shelf:1"]]
    assert ranked["variants"]["mech-later"]["fails"] == ["clearance"]


def test_a_variant_whose_tilt_loop_opens_past_the_gate_ranks_last_and_names_it():
    """#705: a variant's tilt pivot opened 0.0557 mm at the tilt's back end (the gate 0.05): it stays in the ranking, last
    though its servo holds least, its gates listing the loop and its `fails` saying "tilt loop"; 0.0483 passes."""
    ranked = base.rank(
        {
            "mech-back": _report(hold=0.3, tilt=0.0411),
            "mech-later": _report(hold=0.01, tilt=0.0557),
            "mech-third": _report(hold=0.2, tilt=0.0483),
        }
    )
    assert ranked["order"] == ["mech-third", "mech-back", "mech-later"]
    assert ranked["variants"]["mech-later"]["gates"]["loops"] == ["tilt pivot"]
    assert ranked["variants"]["mech-later"]["fails"] == ["tilt loop"]
    assert ranked["variants"]["mech-third"]["fails"] == []


def test_the_first_criterion_in_51s_order_that_differs_decides():
    """Simplicity ties, so the servo torque decides, though the other has the lower rest torque and more leads."""
    ranked = base.rank(
        {
            "mech-back": _report(hold=0.12, rest=0.05, leads={"pan pivot": 1}),
            "mech-later": _report(hold=0.10, rest=0.0, leads={"pan pivot": 6}),
        }
    )
    assert ranked["order"] == ["mech-later", "mech-back"]


def test_the_leads_decide_after_the_mode_and_before_the_tip_over_margin():
    """#51's order: ... lowest mode, fewest leads, tip-over margin: all else equal, the one with fewer leads across
    pan and tilt ranks first, though the other stands further inside its footprint. The head's fit is neither a
    figure nor a gate here since #1089: model/review's tests hold every part under Morty's skin."""
    ranked = base.rank(
        {
            "mech-back": _report(leads={"pan pivot": 6}, tip=40.0),
            "mech-later": _report(leads={"pan pivot": 1}, tip=30.0),
        }
    )
    assert ranked["order"] == ["mech-later", "mech-back"]
    assert set(ranked["variants"]["mech-back"]["gates"]) == {"clearance", "loops"}


def test_a_mark_missed_outranks_a_better_figure_after_it_and_names_what_it_fails():
    """#51's marks (hold at most rated, peak at most half the stall, lowest mode at least MODE_HZ, the moving centre of
    mass inside the footprint) come before any figure: a mode under MODE_HZ loses to one
    over it, though its rest torque is lower; a peak over half the stall fails the torque."""
    ranked = base.rank(
        {
            "mech-back": _report(rest=0.05, peak=0.6),
            "mech-later": _report(rest=0.0, hz=base.MODE_HZ - 1, peak=0.6, tip=-1.0),
        }
    )
    assert ranked["order"] == ["mech-back", "mech-later"]
    assert ranked["variants"]["mech-later"]["criteria"]["mode_hz"] == base.MODE_HZ - 1
    assert ranked["variants"]["mech-later"]["fails"] == ["torque", "mode", "tip-over"]
    assert ranked["variants"]["mech-back"]["fails"] == ["torque"]
