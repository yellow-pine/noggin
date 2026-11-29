"""Seam: the Torso and what is in it inside Morty's Sculpt (#879; #893's directive of 2026-11-27: his shirt is the
body's Skin, and everything else keeps a Shell's wall and its clearance under it): the Torso, its lid, the pack, the
switch board, the power-path board, the USB-C port (#1014), and the neck socket and the neck tube that stand on its
floor, at rest, read on the Sculpt git holds (model/morty) as test_head.py reads the cranium and the jaw, so every
run of the Model's tests holds it. These stand still, as his shirt does, so rest is every pose.
The skin that rides the head (test_nape.py) is not read here: that test's measure holds only near the neck's line,
and the Torso stands no higher than the box did, whose nearest point was 14.7 mm from it at the nine poses measured
directly (tilt 0 and +-20, pan 0 and +-45, #879). Whoever grows the Torso up under the collar holds that too."""

import numpy as np
import pytest
import trimesh

from model import base, envelopes, mjcf, skin, stages
from model import geometry as g
from model.morty import shells
from model.review.test_head import _placed, _sculpt
from model.review.test_hidden import MARGIN, depth

PARTS = sorted({*stages.base_sub().parts, "neck socket:1", "neck tube:1"})


@pytest.fixture(scope="module")
def whole():
    """depth() of Morty's Sculpt, placed on the Mech's eyes in the documents' world."""
    return depth(_sculpt())


@pytest.mark.model
@pytest.mark.parametrize("part", PARTS)
@pytest.mark.parametrize("doc", list(g.MECH))
def test_each_part_of_the_torso_lies_under_mortys_shirt_at_rest(doc, part, whole):
    """#879: at rest every point of the part lies MARGIN inside his outer surface; one that comes nearer or pokes
    through fails with its worst mm."""
    assert round(float(whole(_placed(stages.STAGES[doc], part)).max()), 2) <= -MARGIN


def test_the_switchs_lever_slides_behind_its_opening():
    """#879 (Cansin's pick 3): the switch board's lever (model/envelopes.py SWITCH, at one end of its slide, the other
    the slide's mirror about the switch's middle) lies across x inside its opening on his back (skin.OPENINGS), and
    its middle at either end of the slide inside it in height, so it is reached through it."""
    ((_, matrix),) = base.switch_board().values()
    (sx0, sx1), _, _ = envelopes.SWITCH["parts"][2]  # the slide switch
    (lx0, lx1), (_, tip), (lz0, lz1) = envelopes.SWITCH["parts"][3]  # its lever
    mirrored = (sx0 + sx1 - lx1, sx0 + sx1 - lx0)
    x, w, h, _ = skin.OPENINGS["switch"]
    z = base.FOOT_Z + skin.OPENING_Z
    for ends in ((lx0, lx1), mirrored):
        lever = trimesh.transform_points([(u, tip, v) for u in ends for v in (lz0, lz1)], matrix)
        assert (np.abs(lever[:, 0] - x) < w / 2).all(), lever
        assert abs(lever[:, 2].mean() - z) < h / 2, lever


@pytest.mark.model
@pytest.mark.parametrize("doc", list(g.MECH))
def test_the_usb_c_ports_mouth_stands_just_under_his_shirt(doc, whole):
    """#1014: the port's receptacle's mouth (its middle, model/envelopes.py PORT) lies at most 3 mm under his surface,
    so a plug whose overmold passes the opening (13 x 7.2, model/skin.py) goes in at most 2.7 mm past it to seat (a
    seated plug's overmold face is 0.3 mm beyond the receptacle's: docs/research/2026-11-29-usb-c-port-in-the-base.md
    3); the board's corners keep a Shell's wall and its clearance (the test above, 2.3 mm at its worst)."""
    (_, x1), ys, zs = envelopes.PORT["usb"]
    mouth = trimesh.transform_points([(x1, sum(ys) / 2, sum(zs) / 2)], stages.STAGES[doc].parts["USB-C port:1"].matrix)
    assert -3.0 <= float(whole(mouth)[0]) <= -MARGIN


@pytest.mark.model
def test_the_light_pipes_way_back_from_the_power_path_boards_light_is_clear():
    """#879 (Cansin's pick 3): a 3 mm light pipe runs straight back from the power-path board's charge light (its back
    edge at base.LIGHT_X, inferred) to its opening on his back (skin.OPENINGS), level with it: it starts on the
    board's back face, within its height and width, and shares nothing with any part of either Mech at rest. The
    Shells aside: it ends in the shirt's opening, which is its own size (model/morty/test_shells.py holds the opening),
    so the two meet line to line and their meshes' chords share 0.003 mm3 (measured, #850: the first document to wear
    the shirt)."""
    x, w, _, _ = skin.OPENINGS["charge light"]
    z, start = base.FOOT_Z + skin.OPENING_Z, base.POWER_AT[1] + envelopes.POWER[1][1]
    (bx0, bx1), _, (bz0, bz1) = envelopes.POWER
    assert x == base.LIGHT_X and bx0 < x < bx1 and bz0 < z - base.FOOT_Z - base.FOOT_T < bz1
    for doc in g.MECH:
        stage, eyes = stages.STAGES[doc], stages.align(*stages.DOCS[doc]["eyes"])
        # along y, from the board's back face back 200 mm, in the documents' world
        pipe = shells.m3.Manifold.cylinder(200.0, w / 2, circular_segments=32)
        pipe = pipe.transform((eyes @ [[1, 0, 0, x], [0, 0, 1, start + 0.01], [0, -1, 0, z], [0, 0, 0, 1]])[:3])
        for name, part in stage.parts.items():
            if stages.stem(part.file) in skin.SHELLS:
                continue
            mesh = mjcf._mesh(part.file, None)
            mesh = mesh if mesh.is_volume else mesh.convex_hull
            solid = shells._solid(mesh.vertices, mesh.faces).transform(part.matrix[:3])
            assert (pipe ^ solid).volume() == 0.0, (doc, name)
