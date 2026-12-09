"""Seam: the eyeball caps (model/printed/skin.py) and the Seats cut into what carries them, as model/stages.py places
them: each a valid solid, each Seat flush in its carrier, and each cap clear of every part but what carries it, at rest,
with each servo at either end, and with the head's tilt, pan and jaw at their ends together, the jaw as open as
the nod lets it."""

import functools
import itertools
import math

import cadquery as cq
import numpy as np
import pytest
import trimesh
from scipy.spatial import cKDTree

from model import geometry as g
from model import gimbal as gm
from model import neck as nk
from model import skin as sk
from model import stages
from model.printed import PARTS, gimbal, skin, styled

CLEAR_MM = gm.LID_CLEAR_MM  # a Shell's least room to a part it does not sit on (#51 shell containment)
DOC = next(d for d in g.MECH if d in g.SIMULATED)  # the whole Mech, mechanical: as physics runs it, Skin and all
REAL = next(d for d in g.MECH if g.SKULL_SUB in g.MECH[d])  # the realistic one: the skull's bones on it


DRAWN = [s for s in sk.SHELLS if s in PARTS]  # the Shells drawn here; a Sculpt's are held in model/morty/test_shells.py


@pytest.mark.parametrize("stem", DRAWN)
def test_a_shell_is_one_valid_solid(stem):
    shape = PARTS[stem]().val()
    assert shape.isValid() and len(shape.Solids()) == 1


def _at(side, az, el, r):
    """The point `r` mm from the `side` eye's centre along gm.ray(az, el), as cadquery takes it."""
    return cq.Vector(*(gm.ray(az, el) * r * ((1, 1, 1) if side == "L" else (-1, 1, 1))))


@pytest.mark.parametrize("side", "LR")
def test_each_cap_is_a_shell_on_a_stem_grown_round_its_sphere_as_far_as_it_is_free(side):
    """#967 (Cansin, 2026-11-28, #893's eighth round): the cap is hollow but for its stem on the core's seat, so a
    liner can stand inside it, and it is grown on its own sphere where nothing comes at any yaw and pitch: outward past
    its equator and over its top, toward the other eye over and under the lids' hubs, where it stays at gm.CAP_IN on
    the eye line's height, and down to the yaw bearing's sweep."""
    cap, mid = PARTS[f"{side} eyeball cap"]().val(), gm.CAP_R - gm.CAP_WALL / 2
    inside = lambda az, el, r=mid: cap.isInside(_at(side, az, el, r))  # noqa: E731
    # the stem, down to the core's seat (off the gaze: its magnet's pocket is on it)
    assert inside(8, 0, 30.0) and inside(gm.CAP_STEM - 2, 0, 30.0)
    assert not inside(gm.CAP_STEM + 2, 0, 30.0) and not inside(0, gm.CAP_STEM + 2, gm.CAP_R - gm.CAP_WALL - 0.2)
    assert inside(30, 20) and inside(110, 0) and inside(0, 89) and inside(180, 70) and inside(100, -50)
    assert inside(-80, 55) and inside(-80, -38) and not inside(-63, 0) and not inside(-80, 40)
    assert not inside(118, 0) and not inside(0, -70) and not inside(-80, -50)


@pytest.mark.parametrize("side", "LR")
def test_each_pupil_is_the_sculpts_disc_keyed_flush_in_its_caps_seat(side):
    """#1149 (Cansin, 2026-11-30: the jagged star was neither Morty's shape nor his colour): the pupil is his Sculpt's,
    the disc that stands 2 mm proud of his eyeball on model/morty/sculpt.ply, seen from his eye's centre from 0.2 deg
    inward to 19.9 outward and from 10.8 deg under the eye line to 11.2 over it (measured; the cut it is drawn from,
    skin.cuts(), within 0.5 deg of it), turned gm.TOE_IN toward the other eye as the seat always was (#630). It fills
    its seat, flush with the cap's dome, gm.PUPIL_FIT off it all round (#650) and off its floor (the glue's room); the
    seat is PUPIL_DEPTH deep at its middle and stays inside the cap's stem with two perimeters (0.8 mm) to its hollow,
    where the liner is, and to the stem's back."""
    pupil, cap = (PARTS[f"{side} {p}"]().val() for p in ("pupil", "eyeball cap"))
    assert pupil.isValid() and len(pupil.Solids()) == 1
    assert pupil.intersect(cap).Volume() < 1e-6
    v = np.array([p.toTuple() for p in pupil.tessellate(0.02)[0]])
    r = np.linalg.norm(v, axis=1)
    assert r.max() == pytest.approx(gm.CAP_R, abs=0.02)
    face = v[r > gm.CAP_R - 0.02] / gm.CAP_R
    out = 1 if side == "L" else -1
    az, el = np.degrees(np.arctan2(out * face[:, 0], -face[:, 1])), np.degrees(np.arcsin(face[:, 2]))
    fit = math.degrees(gm.PUPIL_FIT / gm.CAP_R)
    assert (az.min(), az.max()) == pytest.approx((-0.2 + fit - gm.TOE_IN, 19.9 - fit - gm.TOE_IN), abs=0.5)
    assert (el.min(), el.max()) == pytest.approx((-10.8 + fit, 11.2 - fit), abs=0.5)
    mid = gm.ray((az.min() + az.max()) / 2, (el.min() + el.max()) / 2) * (out, 1, 1)
    # the seat PUPIL_DEPTH deep at its middle, the pupil gm.PUPIL_FIT off its floor
    depth = lambda part, mm: part.isInside(cq.Vector(*(mid * (gm.CAP_R - mm))))  # noqa: E731
    floor = skin.PUPIL_DEPTH - gm.PUPIL_FIT
    assert not depth(cap, skin.PUPIL_DEPTH - 0.05) and depth(cap, skin.PUPIL_DEPTH + 0.05)
    assert depth(pupil, floor - 0.05) and not depth(pupil, floor + 0.05)
    # the seat's rim PUPIL_FIT off the pupil's: the cap's nearest point on the dome
    rim = np.array([p.toTuple() for p in cap.tessellate(0.02)[0]])
    rim = rim[np.linalg.norm(rim, axis=1) > gm.CAP_R - 0.02]
    assert cKDTree(rim).query(face * gm.CAP_R)[0].min() == pytest.approx(gm.PUPIL_FIT, abs=0.03)
    # the seat, the pupil and its play, inside the stem's cone and in front of its back, two perimeters in
    seat = np.degrees(np.arccos(-v[:, 1] / r)) + math.degrees(gm.PUPIL_FIT / r.min())
    assert (seat <= gm.CAP_STEM - np.degrees(np.arcsin(0.8 / r))).all(), seat.max()
    back = gm.CAP_R * math.cos(math.radians(gm.CAP_HALF)) + sk.GAP
    assert -v[:, 1].min() >= back + 0.8


@pytest.mark.parametrize("side", "LR")
def test_each_eye_liner_is_one_valid_solid_inside_its_caps_shell_open_where_the_stem_sweeps(side):
    """#967: the liner is a shell gm.LINER_R about its eye's centre, the lids' clearance under the cap's, standing in
    front of the eye wherever nothing comes, with a window where the cap's stem sweeps over the yaw and the pitch; its
    foot, a collar round the yaw bearing's post, lies inside its own sphere."""
    liner = PARTS[f"{side} eye liner"]().val()
    assert liner.isValid() and len(liner.Solids()) == 1
    v = np.array([p.toTuple() for p in liner.tessellate(0.05)[0]])
    assert np.linalg.norm(v, axis=1).max() <= gm.LINER_R[1] + 1e-6 <= gm.CAP_R - gm.CAP_WALL - gm.LID_CLEAR_MM
    inside = lambda az, el: liner.isInside(_at(side, az, el, sum(gm.LINER_R) / 2))  # noqa: E731
    reach = gm.CAP_STEM + 0.5  # the stem's edge, and a little of the liner's room round it
    for yaw, pitch in ((gm.YAW, 0), (-gm.YAW, 0), (0, gm.PITCH), (0, -gm.PITCH), (gm.YAW, gm.PITCH)):
        for th in np.radians(np.arange(0, 360, 30)):
            d = gm.core(yaw, pitch) @ gm.ray(reach * math.cos(th), reach * math.sin(th))
            az, el = math.degrees(math.atan2(d[0], -d[1])), math.degrees(math.asin(d[2]))
            assert not inside(az, el), (yaw, pitch, th)
    assert inside(gm.YAW + gm.CAP_STEM + 3, 0) and inside(-gm.YAW - gm.CAP_STEM - 3, 0)
    assert inside(0, gm.PITCH + gm.CAP_STEM + 3) and inside(0, -gm.PITCH - gm.CAP_STEM - 3)
    assert inside(80, 0) and inside(0, 80) and inside(-72, 0) and not inside(-72, 25)  # the lid bar's sweep


@pytest.mark.model
@pytest.mark.parametrize(
    "seat",
    [s for s in sk.SEATS if s.carrier in PARTS and s.carrier not in sk.SHELLS],  # a Seat in bone: model/skeleton's
    ids=lambda s: f"{s.shell} on {s.carrier} {s.at[0]:+.0f}",
)
def test_a_seat_on_the_skeleton_is_flush_in_its_carriers_surface(seat):
    """#852: nothing of a Skeleton part stands in front of a Seat's face, and the part is there right behind it, round
    its magnet's pocket: no raised pad, the pocket and the grooves sunk into the carrier, in each of its styles."""
    proud = skin._placed(gimbal.cyl("z", (0, 0, 0), sk.PAD_R, (0.05, 3.0)), seat).val()
    ring = gimbal.cyl("z", (0, 0, 0), sk.RING - sk.GROOVE - 0.1, (-0.5, -0.2))  # under a lid's curve at its edge
    behind = skin._placed(ring.cut(gimbal.cyl("z", (0, 0, 0), sk.MAGNET[0] / 2 + sk.FIT + 0.1, (-1, 1))), seat).val()
    for style in dict.fromkeys((seat.carrier, styled(seat.carrier, mechanical=True))):
        carrier = PARTS[style]().val()
        assert carrier.intersect(proud).Volume() < 1e-3, style
        assert carrier.intersect(behind).Volume() == pytest.approx(behind.Volume(), rel=0.02), style


@pytest.mark.model
@pytest.mark.parametrize("pair", sorted({(s.shell, s.carrier) for s in sk.SEATS if s.shell in DRAWN}), ids=" on ".join)
def test_a_shell_meets_what_carries_it_only_where_its_balls_touch(pair):
    """Drawn in the same frame, a Shell and its carrier share at most the balls' contacts in the grooves: no boss or wall
    of the Shell runs into the part it sits on (the clearance test skips that pair)."""
    shell, carrier = (PARTS[s]().val() for s in pair)
    assert shell.intersect(carrier).Volume() < 0.1


SPACING = 0.4  # mm between the points sampled on each surface
# shortcut: sampled surfaces read a distance up to SPACING long; OCCT's exact distance took minutes a pose (#665)


@functools.cache
def _cloud(stem):
    """Points on the part's mesh (just ours): its vertices and its surface every SPACING."""
    mesh = trimesh.load(stages.stl(stem), force="mesh")
    return np.vstack([mesh.vertices, trimesh.sample.sample_surface_even(mesh, int(mesh.area / SPACING**2), seed=0)[0]])


@functools.cache
def _tree(stem):
    return cKDTree(_cloud(stem))


# the head's drives, outermost first: the pan rides the tilt, the jaw the pan
HEAD = {"tilt": "tilt horn", "pan": "pan horn", "jaw": "jaw horn"}


@functools.cache
def _poses(doc=DOC):
    stage = stages.WEIGHED[doc]  # the mechanical Mech with the Skin its realistic document wears (#850)
    rest = {n: p.matrix for n, p in stage.parts.items()}
    out = {"rest": rest}
    for horn, h in stage.horns.items():
        out |= {f"{horn} {deg:.0f}": stages.pose(stage, horn, deg).parts for deg in h.limits}
    # #1154: the head's drives together, each at rest or an end, the jaw open as far as the nod lets it
    # (nk.jaw_open, its knee too), each drive's move carried by the drives outside it
    for tilt, pan in itertools.product((0.0, *nk.RANGES["tilt"], nk.NOD_JAW[0][0]), (0.0, *nk.RANGES["pan"])):
        for jaw in dict.fromkeys((0.0, nk.jaw_open(tilt))):
            head = {d: a for d, a in zip(HEAD, (tilt, pan, jaw)) if a}
            if len(head) > 1:
                moves = [stages.pose(stage, HEAD[d], nk.servo_for(d, a)).parts for d, a in head.items()]
                out[" ".join(f"{d} {a:g}" for d, a in head.items())] = {
                    n: functools.reduce(np.matmul, [m[n] @ np.linalg.inv(r) for m in moves]) @ r
                    for n, r in rest.items()
                }
    return out


def _carriers():
    """{Shell: the parts it sits on}: its Seats' carriers (a bone's worn copy too, which a document wearing the
    Shell carries: g.WORN), the Shell it is glued in, and what it RIDES."""
    out = {s: set() for s in (*sk.SHELLS, *sk.GLUED)}
    for s in sk.SEATS:
        out[s.shell] |= {s.carrier, g.WORN.get(s.carrier, s.carrier)}
    for shell, carrier in sk.GLUED.items():
        out[shell].add(carrier)
    for rider, carrier in stages.RIDES.items():
        if rider.removesuffix(":1") in out:
            out[rider.removesuffix(":1")].add(carrier.removesuffix(":1"))
    return out


@pytest.mark.model
@pytest.mark.parametrize("pose", list(_poses()))
def test_every_shell_clears_every_part_but_what_carries_it(pose):
    """At rest, at each servo's ends and with the head's tilt, pan and jaw each at rest or an end together (#1154),
    each Shell keeps CLEAR_MM from each part it does not sit on, printed or hardware (#51 shell containment): Morty's
    on the mechanical Mech, as physics weighs them (#850)."""
    assert _near(DOC, pose) == []


@pytest.mark.model
@pytest.mark.bones
@pytest.mark.parametrize("pose", list(_poses(REAL)))
def test_every_shell_clears_the_realistic_skulls_bones(pose):
    """The Shells fit the realistic Skeleton too (#838): each CLEAR_MM off the skull's bones as a Skin wears them
    (g.WORN), which the mechanical document has none of."""
    assert _near(REAL, pose, only=set(g.BONES)) == []


def _near(doc, pose, only=None):
    """[(Shell, part, mm)] closer than CLEAR_MM in `doc` at `pose`: of the parts `only` names, if given."""
    stage, mats, carriers, near = stages.WEIGHED[doc], _poses(doc)[pose], _carriers(), []
    for n, p in stage.parts.items():
        stem = stages.stem(p.file)
        if stem not in carriers:
            continue
        into = np.linalg.inv(mats[n])  # the other parts into the Shell's own frame, where its tree is
        lo, hi = _cloud(stem).min(axis=0) - CLEAR_MM, _cloud(stem).max(axis=0) + CLEAR_MM
        for other, q in stage.parts.items():
            o = stages.stem(q.file).removesuffix(g.MECHANICAL)
            if other == n or o in carriers[stem] or stem in carriers.get(o, ()):
                continue
            if only is not None and o not in only:
                continue
            pts = trimesh.transform_points(_cloud(stages.stem(q.file)), into @ mats[other])
            pts = pts[np.all((pts > lo) & (pts < hi), axis=1)]
            d = _tree(stem).query(pts, distance_upper_bound=CLEAR_MM)[0] if len(pts) else [np.inf]
            if np.min(d) < CLEAR_MM:
                near.append((n, other, round(float(np.min(d)), 2)))
    return near
