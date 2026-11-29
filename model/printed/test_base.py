"""Seam: the Mech's Torso (model/printed/base.py) as model/stages.py places it at rest with the neck and the
gimbal: the Torso holds the neck socket on its lid, and the pack, the switch board and the power-path board in the
storey under it (#879; the pan servo rides the head since #978); its boards, the cranium tray's and the tray overlap
nothing."""

import itertools

import cadquery as cq
import numpy as np
import pytest

from model import base, printed, stages
from model import geometry as g
from model import neck as nk
from model import skin as sk
from model.printed import base as printed_base
from model.printed import bone
from model.printed.test_gimbal import _overlaps
from model.printed.test_neck import _shape

PLUGGED = {frozenset((f"Core {n}:1", f"Shield {n}:1")) for n in (1, 2)}  # each Core in its Shield's header
BASE = ("torso", "pack", "switch", "power-path", "test stand")  # and the cranium's (#858)
BASE += ("cranium tray", "Core", "Shield", "hub")


@pytest.mark.model
def test_the_torso_holds_the_neck_socket_on_its_lid_and_the_boards_in_its_storey():
    """#685, #879: the shirt is the base. The Torso's foot is its outline and its bottom, so nothing hangs below it. In
    plan each part lies inside the posts and the outline, and each but the switch board inside the ribs too, so it
    goes straight in past them with the lid out (the switch board, the last in, slides back under the ribs): the neck
    socket on the lid, the pack, the switch board and the power-path board on the foot, under the lid."""
    (x0, x1), (y0, y1), (z0, _) = base.TORSO
    parts = stages.neck_sub().parts | stages.base_sub().parts
    foot = printed_base.torso().val().BoundingBox()
    assert (foot.xmin, foot.xmax, foot.ymin, foot.ymax, foot.zmin) == pytest.approx((x0, x1, y0, y1, z0))
    posts = cq.Workplane()
    for x, y in base.POSTS:
        posts = posts.add(cq.Solid.makeCylinder(base.POST_R + printed_base.FIT, 60, cq.Vector(x, y, z0)))
    room = printed_base._outline(z0, 60, printed_base.FIT).cut(posts.combine())  # in plan, up past the lid
    opening = room.intersect(printed_base._outline(z0, 60, base.RIB[0] + printed_base.FIT))
    floor, lid = base.FOOT_Z + base.FOOT_T, nk.MOUNT_Z[0] - base.LID_T
    for name, stands, past in (
        ("neck socket:1", nk.MOUNT_Z[0], opening),
        ("pack:1", floor, opening),
        ("switch board:1", floor, room),
        ("power-path board:1", floor, opening),
    ):
        shape = _shape(parts[name])
        assert shape.cut(past.val()).Volume() < 1e-6, name
        b = shape.BoundingBox()
        assert b.zmin == pytest.approx(stands), name
        assert stands == nk.MOUNT_Z[0] or b.zmax < lid, name


@pytest.fixture(params=g.SIMULATED)  # the whole Mech and Stage 1's test stand (#720), mechanical (#809)
def placed(request):
    """{part: its solid at rest} in the document, built in setup: CI's 15 s times the test alone."""
    return {n: _shape(p) for n, p in stages.STAGES[request.param].parts.items()}


@pytest.mark.model
def test_each_variants_carriers_and_boards_overlap_nothing_at_rest(placed):
    """No two overlap where one is the base's or the boards'."""
    pairs = [
        (a, b)
        for a, b in itertools.combinations(placed, 2)
        if (a.startswith(BASE) or b.startswith(BASE)) and frozenset((a, b)) not in PLUGGED
    ]
    assert _overlaps(placed, pairs) == []


def test_the_torso_is_a_ribcage_on_its_foot_and_prints_upright_its_lid_flat():
    """#879, Cansin's pick 4, drawn one way (printed.UNSTYLED). Its posts stand from the foot to the top rib and each carries
    the lid on its cone; between them the storey is open, and the ribs over the lid ring it, each its own; the lid
    lies on the cones, inside the ribs. Neither part overhangs past 45 deg as it prints, the Torso upright, the lid
    flat."""
    torso, lid = printed_base.torso().val(), printed_base.lid().val()
    under, (w, h) = nk.MOUNT_Z[0] - base.LID_T, base.RIB
    for x, y in base.POSTS:
        assert all(torso.isInside(cq.Vector(x, y, z)) for z in np.linspace(base.FOOT_Z + 1, base.RIBS[-1] - 0.5, 9))
        inward = np.multiply((x, y - 73.0), -1 / np.hypot(x, y - 73.0))  # toward the chest's middle
        p = np.add((x, y), (base.POST_R + 1.0) * inward)
        assert torso.isInside(cq.Vector(*p, under - 0.5)) and lid.isInside(cq.Vector(*p, under + 0.5))
    for top in base.RIBS:
        assert torso.isInside(cq.Vector(5.0, base.OUTLINE[0][1] + w / 3, top - 0.2))  # in the rib, at the front
        assert not torso.isInside(cq.Vector(5.0, base.OUTLINE[0][1] + w / 3, top - h - 0.5))  # open under it
        assert not torso.isInside(cq.Vector(0.0, 73.0, top - h / 2))
    assert not torso.isInside(cq.Vector(30.0, base.OUTLINE[0][1] + 6.0, base.FOOT_Z + 10.0))  # the storey, open
    assert lid.BoundingBox().zmin == pytest.approx(under) and lid.distance(torso) == pytest.approx(0.0, abs=1e-6)
    assert bone.overhang_deg(torso) <= 45 and bone.overhang_deg(lid) <= 45


def test_the_torso_still_prints_upright_with_the_shirts_seats_on_it():
    """#879: each of the shirt's Seats on the Torso (model/skin.py) stands on its pad, a point under its disc, so the
    Torso as printed overhangs nowhere past 45 deg; the magnet's pocket and its grooves aside, as a bore is (each bridges
    under 5 mm)."""
    seats = [s for s in sk.SEATS if s.carrier == "torso"]
    assert len(seats) == 6

    def off_a_seat(centre):
        for seat in seats:
            local = np.linalg.inv(np.array(sk.frame(seat))) @ (*centre, 1.0)
            if np.hypot(*local[:2]) < sk.RING + sk.GROOVE + 0.5 and -sk.MAGNET[1] - 0.5 < local[2] < 1.5:
                return False
        return True

    assert bone.overhang_deg(printed.PARTS["torso"]().val(), keep=off_a_seat) <= 45
