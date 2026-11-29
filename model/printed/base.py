"""The Mech's Torso (#685, #879), the cranium tray that carries the Cores in the head (#858), and Stage 1's test stand
(#720) as CadQuery parts, every size from model/base.py, each drawn where it sits at rest in the head's frame
(model/neck.py)."""

import itertools
import math

import cadquery as cq
import numpy as np

from model import base as nb
from model import envelopes
from model import gimbal as gm
from model import neck as nk
from model.envelopes import box
from model.printed import bone
from model.printed.gimbal import cyl, frame

WALL, RIM = 2.0, 6.0  # the pack cradle's walls and height, 0.5 mm clear round the pack; the test stand's walls
ROUND = 12.0  # as Bones (#704): the test stand's upright edges round by a third of it
# an M3 countersunk head's seat (ISO 10642's 90 deg): its radius under the lid, the hole's, and its depth, a hair
# steeper than the head so the lid prints on its underside with no overhang past 45 deg
SINK = (3.4, 1.7, 1.8)
# the cone under the lid on each post: its radius at the lid, and its height (41 deg off upright, so it prints
# upright, its facets too); the lid's room inside the posts and ribs
CORBEL, FIT = (6.0, 7.0), 0.3


def _box(x, y, z, r=0.0, edges="|Z"):
    """A box (envelopes.box), its `edges` filleted r when r."""
    out = box(x, y, z)
    return out.edges(edges).fillet(r) if r else out


def _outline(z, h, inset=0.0, taper=0.0):
    """The Torso's outline (nb.OUTLINE mirrored), `inset` in, extruded from z up h, its sides `taper` deg inward."""
    half = list(nb.OUTLINE)
    wire = cq.Workplane("XY", origin=(0, 0, z)).polyline(half + [(-x, y) for x, y in reversed(half)]).close()
    return (wire.offset2D(-inset, "intersection") if inset else wire).extrude(h, taper=taper)


def torso(mechanical=False):
    """The Torso (printed upright on its foot, #879), a ribcage of primitives drawn one way, in every Skeleton, as the
    tray: its foot plate on the outline; a post up from it at each of nb.POSTS to the top rib, its outer side on the
    outline; the ribs, rings round the outline, each its outer face upright and its underside sloped, so it spans from
    post to post; under the lid a cone on each post, which the lid lies on; and on the foot the pack's cradle, open
    behind for the power-path board, the ballast's pocket, open on top under the lid, and the USB-C port's riser at the
    back, a stop along its front edge (#1014)."""
    del mechanical
    z0, floor, (w, h) = nb.FOOT_Z, nb.FOOT_Z + nb.FOOT_T, nb.RIB
    out = _outline(z0, nb.FOOT_T)
    for top in nb.RIBS:
        out = out.union(_outline(top - h, h).cut(_outline(top - h, h, taper=math.degrees(math.atan(w / h)))))
    under, (r, rise) = nk.MOUNT_Z[0] - nb.LID_T, CORBEL
    cones = cq.Workplane()
    for x, y in nb.POSTS:
        out = out.union(cyl("z", (x, y, 0), nb.POST_R, (floor, nb.RIBS[-1])))
        cones = cones.add(cq.Solid.makeCone(0.0, r, rise, cq.Vector(x, y, under - rise)))
    out = out.union(cones.combine().intersect(_outline(under - rise, rise)))
    px, py = nb.PACK[0] / 2 + 0.5, nb.PACK[1] / 2 + 0.5
    ring = box((-px - WALL, px + WALL), (nb.PACK_Y - py - WALL, nb.PACK_Y + py), (floor, floor + RIM))
    out = out.union(ring.cut(box((-px, px), (nb.PACK_Y - py, nb.PACK_Y + py), (floor, floor + RIM))))
    (x0, x1), (y0, y1), (_, top), w = *nb.BALLAST, nb.BALLAST_WALL  # the ballast's pocket, open on top
    out = out.union(box((x0, x1), (y0, y1), (floor, top)).cut(box((x0 + w, x1 - w), (y0 + w, y1 - w), (floor, top))))
    # the port's riser under its board behind its pads (their joints stand under it), inside the foot's outline; the
    # stop's wall, against the board's front edge, as high as the board, takes a plug's push (2 kgf at most); it ends
    # 0.5 mm short of the switch board's face (x 4), whose XH socket stands in front of the board's +x corner
    (_, x1), front = envelopes.PORT["pcb"][1], nb.PORT_Y - nb.PORT_LENGTH
    riser = box((-x1, x1), (front + 5.0, nb.PORT_Y), (floor, nb.PORT_Z))
    stop = box((-x1, nb.SWITCH_AT[0] - 16.5), (front - WALL, front), (floor, nb.PORT_Z + envelopes.PORT["pcb"][2][1]))
    return out.union(riser.union(stop).intersect(_outline(floor, nb.PORT_Z + 2.0 - floor)))


def lid(mechanical=False):
    """The Torso's lid (printed flat), the neck's floor (#879): it lies on the posts' cones, inside the posts and the
    ribs, which it passes on its way in; the neck socket stands on it under four M3 up through it, each head
    countersunk (#1062); and a hole beside the socket's L side for the leads down to the storey. Drawn one way."""
    del mechanical
    under, (xs, _, _), (_, fy, _) = nk.MOUNT_Z[0] - nb.LID_T, nk.SOCKET_FLANGE, nk.TUBE_FOOT
    out = _outline(under, nb.LID_T, max(nb.RIB[0], 2 * nb.POST_R) + FIT)
    for x, y in nk.SOCKET_SCREWS:
        out = out.cut(cyl("z", (x, y, 0), 1.7, (under, nk.MOUNT_Z[0])))
        out = out.cut(cq.Workplane().add(cq.Solid.makeCone(*SINK, cq.Vector(x, y, under))))
    return out.cut(cyl("z", (xs[1] + 4.0, fy, 0), 4.0, (under, nk.MOUNT_Z[0])))  # the leads' way down


def tray(mechanical=False):
    """The cranium tray (#858; printed on its plate's top, upside down), hidden in the realistic skull's cranium in every
    Skeleton, so drawn one way (mechanical alike): its plate over the eyes' drives that the Cores lie on, two legs
    behind the bail down to the gimbal frame's plate, and the hub's riser on the plate from
    the R foot forward, a hole in it round the head mount's rear L screw's nut."""
    (x0, x1), (y0, y1) = nb.LEG_X, nb.LEG_Y
    px, py, _ = nk.PAN_ANCHOR
    out = box(nb.TRAY_X, (nb.CORES_AT[1] - 17, y1), nb.TRAY_Z).union(box((-x1, x1), (py - 6.6, y1), nb.TRAY_Z))
    for s in (-1, 1):
        out = out.union(box(sorted((s * x0, s * x1)), (y0, y1), (gm.PLATE_Z[1], nb.TRAY_Z[0])))
    # The real head-rocker post passes through the tray; an open rear slot keeps the tray removable.
    out = out.cut(box((px - 7.8, px + 7.8), (py + 2.2, y1 + 1), nb.TRAY_Z))
    # Carry the relocated hub from the negative-X leg; its riser is physically connected, not a floating plate.
    riser = box((nb.HUB_X[0], nb.HUB_X[1]), (nb.HUB_Y - nb.HUB_LENGTH, nb.HUB_Y), (gm.PLATE_Z[1], nb.HUB_Z))
    riser = riser.union(
        box((-x1, nb.HUB_X[0] + 1.0), (nb.HUB_Y - 6.0, y0 + 3.0), (gm.PLATE_Z[1], nb.HUB_Z))
    )  # to the leg
    sx, sy = next((x, y) for x, y in nk.HEAD_SCREWS if x < 0 and y > nb.HUB_Y - nb.HUB_LENGTH)
    return out.union(riser.cut(cyl("z", (sx, sy, 0), 3.5, (gm.PLATE_Z[1], nb.HUB_Z))))


@bone.carved
def stand(mechanical=False):
    """Stage 1's test stand (printed upside down, on its top): an open box under the gimbal frame's plate, from the desk
    to the plate's underside round the hanging yaw servo, its top behind that, with the holes under the head mount's
    (nk.HEAD_SCREWS), the eyes Core against its back face; as Bones (#704) its upright edges round."""
    x, top, r = gm.EYE["L"][0] + gm.FOOT_X[1], gm.PLATE_Z[0], 0.0 if mechanical else ROUND / 3
    y = (gm.PLATE_Y[0] - 5.0, gm.PLATE_Y[1])  # its front behind the lower lids' sweep, before the yaw servo (#901)
    out = _box((-x, x), y, (nb.STAND_Z, top), r)
    out = out.cut(_box((-x + WALL, x - WALL), (y[0] + WALL, y[1] - WALL), (nb.STAND_Z, top), r and r - WALL))
    # the front wall's window round the hanging yaw servo and its collar (its tabs 2 mm out), 1 mm clear: since #1005
    # it hangs 6 mm forward, through the wall's line
    face, shaft, tab, _ = gm.drives()["yaw"]
    tabs = gm.servo_matrix(face, shaft, tab) @ np.c_[list(itertools.product(*envelopes.SERVO["tabs"])), np.ones(8)].T
    out = out.cut(box((tabs[0].min() - 3.0, tabs[0].max() + 3.0), (y[0] - 1.0, y[0] + WALL + 1.0), (nb.STAND_Z, top)))
    out = out.union(box((-x + WALL, x - WALL), (nb.STAND_TOP_Y, y[1] - WALL), (top - nb.TRAY_T, top)))
    for sx, sy in nk.HEAD_SCREWS:
        out = out.cut(cyl("z", (sx, sy, 0), 1.7, (top - nb.TRAY_T, top)))
    return out.cut(frame(mechanical=True))  # the jaw's lugs and the mouth servo's post hang under the plate (#978)
