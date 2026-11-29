"""Seam: the Mech's Torso (model/printed/base.py) as model/stages.py places it at rest with the neck and the
gimbal: the Torso holds the neck socket on its lid, and the pack, the switch board and the power-path board in the
storey under it (#879; the pan servo rides the head since #978); its boards, the cranium tray's and the tray overlap
nothing."""

import itertools

import cadquery as cq
import numpy as np
import pytest

from model import base, envelopes, stages
from model import geometry as g
from model import neck as nk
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
    plan each part lies inside the ribs and the posts, so each goes in past them with the lid out: the neck socket on
    the lid, the pack, the switch board and the power-path board on the foot, under the lid."""
    (x0, x1), (y0, y1), (z0, _) = base.TORSO
    parts = stages.neck_sub().parts | stages.base_sub().parts
    foot = printed_base.torso().val().BoundingBox()
    assert (foot.xmin, foot.xmax, foot.ymin, foot.ymax, foot.zmin) == pytest.approx((x0, x1, y0, y1, z0))
    opening = printed_base._outline(z0, 1, base.RIB[0] + printed_base.FIT)  # the ribs' and the posts', in plan
    for x, y in base.POSTS:
        opening = opening.cut(
            cq.Workplane().add(cq.Solid.makeCylinder(base.POST_R + printed_base.FIT, 1, cq.Vector(x, y, z0)))
        )
    floor, lid = base.FOOT_Z + base.FOOT_T, nk.MOUNT_Z[0] - base.LID_T
    for name, stands in (
        ("neck socket:1", nk.MOUNT_Z[0]),
        ("pack:1", floor),
        ("switch board:1", floor),
        ("power-path board:1", floor),
    ):
        b = _shape(parts[name]).BoundingBox()
        plan = envelopes.box((b.xmin, b.xmax), (b.ymin, b.ymax), (z0, z0 + 1))
        assert plan.cut(opening).val().Volume() < 1e-6, name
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
    """#879, Cansin's pick 4: the same in both styles. Its posts stand from the foot to the top rib and each carries
    the lid on its cone; between them the storey is open, and the ribs over the lid ring it, each its own; the lid
    lies on the cones, inside the ribs. Neither part overhangs past 45 deg as it prints, the Torso upright, the lid
    flat."""
    torso, plain = printed_base.torso().val(), printed_base.torso(mechanical=True).val()
    lid, flat = printed_base.lid().val(), printed_base.lid(mechanical=True).val()
    assert torso.Volume() == pytest.approx(plain.Volume()) and lid.Volume() == pytest.approx(flat.Volume())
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
