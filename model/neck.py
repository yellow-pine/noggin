"""The Mech's neck and jaw (#902/#978), clean-room (#618): geometry, kinematics and report in the eye gimbal's
head-local frame. x follows the eye line (L at +x), -y is forward and z is up; the origin is between the eye centres.

One aluminium tube up the cervical canal carries the neck (#1075): the neck socket holds its foot on the Torso's
floor, and the fixed cervical carrier on its top supports the nod plate's C0 trunnions. The standard tilt servo stands upright in the plate's
low rear cradle and reacts through a reduction four-bar against the fixed carrier (#978): its 22 mm crank and the
carrier's 46 mm arm turn the head about 2.1x slower than the servo, reversed, so the servo holds under its rating with
no balance spring.
The plate carries the pan bearing and, on a rear mast, the standard pan servo behind the C0 axis; both cases ride
inside the compact head (#978). The head mount transfers head weight to the bearing. The neck cable's
six conductors (the pack's supply, and the USB-C port's lead to the hub, #1014) run up the neck tube's bore (#1075) and
pass through the 8 mm C0 bearing bore, flexing across tilt and pan.
The jaw follows the mandible's ramus and body (MANDIBLE_CHAIN) and turns on the gimbal frame's lugs at its condyles.

Busy pivots use greased M3 shanks and separate turning/tapping bores. All sizes remain inferred until built. The
power leads require a real continuous route and flexing spans across both head joints. The full #902
torque/current/stability proof with finished anatomical/Skin loads remains open.
Angles are degrees, right-handed about +z for pan and +x for tilt and jaw (face down and mouth open)."""

import math

import numpy as np
from scipy.optimize import brentq, linprog
from scipy.sparse import diags, hstack, vstack

from model import geometry as g
from model import linkage

# #902's actual mechanical interface in the head's frame. #874 verifies anatomical registration and finished loads;
# prototype canal estimates are not anatomical anchors.
HEAD_FRAME = g._HEAD
HEAD_AXES = {
    "tilt": ((0.0, 76.6, -48.7), g.X),
    "pan": ((0.0, 76.6, -21.5), g.Z),  # actual new bearing line; anatomical registration remains unverified
    "jaw": ((0.0, 60.05856, -41.60731), g.X),  # measured #874 v7 condylar patch line, within 0.03 mm of +X
}
HEAD_PARENTS = {"tilt": None, "pan": "tilt", "jaw": "pan"}
HEAD_CARRIERS = {"fixed": "cervical carrier:1", "tilt": "nod plate:1", "pan": "head mount:1", "jaw": "jaw:1"}
BONE_CARRIERS = {"head": HEAD_CARRIERS["pan"], "jaw": HEAD_CARRIERS["jaw"], "fixed": HEAD_CARRIERS["fixed"]}
HEAD_SERVOS = {"tilt": "tilt", "pan": "tilt", "mouth": "pan"}  # cases: both head servos on the nod plate
# The C0 pan bearing: SKF 61804-2RS1, 20x32x7, with an 8 mm wire bore and three retained M2 fasteners; anatomical
# registration of HEAD_AXES remains #874's.
PAN_STUDY_BEARING = (20.0, 32.0, 7.0)
PAN_STUDY_Z = tuple(HEAD_AXES["tilt"][0][2] + d for d in (23.7, 30.7))
PAN_STUDY_SCREWS = ((16.0, 48.0), (-16.0, 48.0), (19.5, 83.0), (-21.5, 83.0))
NOD_X, NOD_Y = (-28.0, 28.0), (34.2, 88.6)
NOD_Z = tuple(HEAD_AXES["tilt"][0][2] + d for d in (-3.3, 1.7))
BEARING_Z = (-47.0, -42.0)  # lower axial stack clears the actual condylar lugs throughout pan
# #978: the tilt case stands upright (its long axis up, TILT_CASE) low behind the canal, inside the compact head's back
# (y <= 135.9 with its lever's disc), under the frame plate's and the bail's pan sweeps (inferred, held by
# model/printed/test_base.py)
TILT_SHAFT = (-21.45, 123.8, -62.0)
TILT_CASE = (0.0, 0.0, 1.0)
# #978: the reduction four-bar seen from the moving case: its crank (the lever on the horn) 22 mm down and back, the
# fixed carrier's arm 46 mm down and back from the tilt axis, so the head turns at most 0.48 of the servo's turn over the
# range, and the bar meets both the crank and the arm at 35 deg or more (inferred). The pin clears the case's corner; the bar runs inboard
# of the jaw's sweep to an anchor on the carrier's strut, R of the neck tube and behind it.
TILT_ARMS = ((22.0, -76.0), (46.0, -72.0))  # (mm, deg from +y toward +z): the crank's, the carrier's arm's


def _arm(i):
    length, deg = TILT_ARMS[i]
    return length * math.cos(math.radians(deg)), length * math.sin(math.radians(deg))


TILT_CRANK = _arm(0)
TILT_PIN = (0.0, TILT_SHAFT[1] + TILT_CRANK[0], TILT_SHAFT[2] + TILT_CRANK[1])
TILT_ANCHOR = (0.0, *np.add(HEAD_AXES["tilt"][0][1:], _arm(1)).tolist())
TILT_BAR_PATH = (TILT_ANCHOR, TILT_PIN)
# #978: the pan case behind the C0 axis, hung shaft down over the tray, its shaft at its back (PAN_CASE: its long axis
# forward), its lever and crank under it, over the tray and clear of the Shields' and capacitor's sweeps; its top sets
# the head's height (inferred, held by model/printed/test_base.py)
PAN_SHAFT = (0.0, 118.4, 36.0)
PAN_CASE = (0.0, -1.0, 0.0)
PAN_ARM = (-30.0, 0.0)
PAN_LEVER_Z = (PAN_SHAFT[2] - 4.0, PAN_SHAFT[2] - 1.5)
PAN_TAP_Z, PAN_LINK_Z = (PAN_SHAFT[2] + 0.7, PAN_SHAFT[2] + 4.7), (PAN_SHAFT[2] + 5.0, PAN_SHAFT[2] + 11.0)
PAN_PIN = (*np.add(PAN_SHAFT[:2], PAN_ARM), sum(PAN_LINK_Z) / 2)
PAN_ANCHOR = (*np.add(HEAD_AXES["tilt"][0][:2], PAN_ARM), sum(PAN_LINK_Z) / 2)
REACTION_BAR_X = (-14.5, -9.5)  # R of the canal, inboard of the anchor's strut, under the case's shaft end (inferred)
REACTION_TAP_X = (REACTION_BAR_X[0] - 4.3, REACTION_BAR_X[0] - 0.3)
PAN_HORN_Z = BEARING_Z[0] - 7.0  # keyed torque foot below the plate; quill passes freely through the 8 mm bearing
WIRE_R = 4.0  # the neck cable's six conductors through the actual cervical canal, never a full-width tilt axle
# (y, z), up from the feet in front of the pack, then straight from C7's foot to the canal's top (#1039): the neck's
# skin rides the head, so its rim at the collar swings through the neck as the head nods, the nape's forward to y 86 at
# z -119 (tilt -20) and the throat's back to y 58 at z -131 (tilt 20), and what stands still passes between them
# (model/review/test_nape.py). The foot's y is the one #874 measured best for the vertebrae that follow this path
CERVICAL_PATH = (
    (64.0, -171.0),
    (69.4, -154.0),
    (72.0, -146.0),
    (78.5, -60.7),
    (76.6, -48.7),
)
# #1075: the neck stands on one aluminium tube up the cervical canal (Cansin, 2026-11-27), on the path's long span's
# line, so the vertebrae's fit (model/skeleton/fit.py canal_y) and the tube read one line; the path's first two points
# were the printed rails' feet (#1060) and nothing follows them now. TUBE: its outer radius, its bore's and its cut
# length. Its top is the canal's top (the path's fourth point); its foot stands in the neck socket on the Torso's
# floor. The neck cable's six conductors run through its bore
TUBE = (5.0, WIRE_R, 100.0)
_SPAN = np.subtract(CERVICAL_PATH[3], CERVICAL_PATH[2])
TUBE_AXIS = (0.0, *(_SPAN / np.linalg.norm(_SPAN)).tolist())  # up the tube
TUBE_TOP = (0.0, *CERVICAL_PATH[3])
TUBE_FOOT = tuple(np.subtract(TUBE_TOP, np.multiply(TUBE[2], TUBE_AXIS)).tolist())


def tube_at(s):
    """The point on the tube's axis `s` mm up from its foot."""
    return tuple(np.add(TUBE_FOOT, np.multiply(s, TUBE_AXIS)).tolist())


# each M3 across the tube and a printed part, mm up the tube from its foot: the neck socket's, under the Torso's lid,
# and the cervical carrier's, in its strut's root. Along x, the axis the head's torque bends the tube about, where a
# hole costs 2 % of its strength (on the outer fibres, 40 %: docs/research/2026-11-28-neck-tube-aluminium.md). Each
# holds its part against the pan servo's stall, which twists the tube. SCREW_X: the head's seat on L, the tip on R
TUBE_SCREWS = (6.0, 66.0)
TUBE_HOLE_R = 1.75  # each screw's hole through the tube: a 3.5 mm bit
SCREW_X = (-8.5, 7.5)
# the lowest cited 0.2 % proof stress of a 6060, 6063 or 6061 tube in T6 or T66, MPa: EN AW-6060 T6 by EN 1999-1-1
# Table 3.2b (retail 10 x 1 tube is 6060 T66, 160 by EN 755-2: the note above); Young's modulus, its 3.2.5
TUBE_PROOF_MPA, TUBE_E_MPA = 140.0, 70_000.0
# an M3 in the weakest common steel, stainless A2-70: its stress area (ISO 898-1:2013 Table 4), its proof and tensile
# stress (EN 1999-1-1 Table 3.4, after ISO 3506-1), all in that note; its nut's width across flats (ISO 4032's,
# recalled, not read)
M3 = {"stress_mm2": 5.03, "proof_mpa": 450.0, "tensile_mpa": 700.0, "nut_flats": 5.5}
# the neck socket (model/printed/neck.py): its tower grips the tube from its foot up to C7's foot (the path's third
# point); its flange lies on the Torso's lid, the neck's floor (#879), under four M3, countersunk from under the lid,
# a nut on each over the flange (#1062): SOCKET_SCREWS, (x, y)
SOCKET_TOP_Z = CERVICAL_PATH[2][1]
SOCKET_FLANGE = ((-22.0, 22.0), (48.0, 78.0), 5.0)  # x, y, its thickness
SOCKET_SCREWS = ((-15.0, 51.5), (15.0, 51.5), (-15.0, 61.0), (15.0, 61.0))
FRAME_OPEN_R = 7.8  # 12.4 mm hollow neck tube plus 1.6 mm radial clearance, below its bearing flare

CRANK = g.HORN_STEP["pin"]  # every horn's pin from its hub
SERVO_DEG, TRANSMISSION_DEG = 90.0, 40.0  # a servo's travel either side of its centre; the bars' floor (#641)
RANGES = {"pan": (-45.0, 45.0), "tilt": (-20.0, 20.0), "jaw": (0.0, 25.0)}  # the eyes take +-25 more (#51)
# #1154: nodded down past the knee's tilt, the jaw opens less, down to the second jaw at the nod's end (jaw_open()).
# Wider, the chin Shell runs into C7: 92 mm3 at tilt 20 and jaw 25; on this line 0.7 mm at least (tilt 20, pan 0),
# 1.26 at the knee (pan 45), measured on the finished bones, 2026-12-08
NOD_JAW = ((16.0, RANGES["tilt"][1]), (RANGES["jaw"][1], 20.0))  # (tilts), (the jaw's open ends), deg
AXIS = (61.0, -42.0)  # legacy base/Skin layout datum; actual physical joint axes are HEAD_AXES
FLANGE_Z = (-41.0, -38.0)  # the head mount's flange, under the gimbal frame's plate's back (model/gimbal.py PLATE_Z)
HEAD_SCREWS = PAN_STUDY_SCREWS
CHEEK_X, LUG_X, BOSS_R = (9.0, 13.0), (13.0, 17.0), 4.0
JAW_FIXED_R = 3.3  # M3 tapping bore r1.25 leaves 2.05 mm; clears the upper C0 knuckle through pan
# The neck as a spine (#838): the neck mount's post rising from its foot on the Torso's floor through the lid, hollow for
# the neck cable, and the pan at its top under the head (#858): the yoke's disc on it under its top floor, on which the
# tilt servo stands, the cheeks up from it to the tilt axis; the pan servo hangs on the post over the lid
DISC_R, DISC_Z = 15.0, (-84.0, -80.0)  # the yoke's disc on the post's thrust face, under its top floor
POST_R, TOP_Z = 10.0, (-80.0, -76.0)  # the neck mount's post, and the yoke's top floor under the tilt servo
MOUNT_Z = (-174.0, -171.0)  # the neck mount's foot: the base (#642) carries it
SHELF_Z = (-123.5, -120.5)  # the post's shelf under the pan servo, 1.5 mm over the Torso's lid (model/base.py)
PAN_LEVER, PAN_BAR, PAN_Z = 15.0, 30.0, (-87.0, -84.0)  # the yoke's lever back along +y; the bar along x under it
# the head's lever back along +y; the bar down to the horn, its servo on the yoke's top floor, clear of the Skin's back
# as the head tilts (#838)
TILT_LEVER, TILT_BAR, TILT_BAR_X = 28.0, 26.0, (1.5, 4.5)
JAW = HEAD_AXES["jaw"][0][1:]
# #968: the jaw's crank forward along its L ramus to its pin (its chain's third joint), the bar down from it to the mouth
# Horn's pin, the Horn pointing back, its servo hanging under the frame's plate inside the mandible's U, in front of the
# neck's cheeks however the head tilts (#838): the bar and the Horn inboard of the ramus' inner face, so the mandible is
# carved round them in one piece
# the frame's lugs (model/printed/gimbal.py), the jaw's pivot bosses 0.5 mm outside
JAW_LUG_X, JAW_X = (32.0, 36.0), (36.5, 40.5)
JAW_PIN = (35.5, -48.0)  # in the ramus' plate, under the notch (inferred)
# the mouth horn's (y, z): its collar 1 mm behind the yaw servo's case, which it now stands behind (#1005, #978,
# inferred); the bar's slab, the horn's face on its inside, the pin's post from its outside out to the chain
MOUTH_HORN, JAW_BAR_X = (31.0, -70.0), (24.4, 27.4)
# #968: the carrier's chain of joints down each side of the mandible (the Skeleton scene's, as #1032 refitted it inside
# Morty's skin: docs/adr/0025), measured on it: the pivot, the condyle's neck, the pin, then down the ramus' plate and
# along the body to where the arch turns across. The carrier is laid on the bone's inner face, half let in (Cansin,
# 2026-11-28, #893's sixth round), so the one-piece bone comes off it (model/skeleton OFF): each joint's x is that
# face's there. But the L chain's fifth joint, which stands 7.0 mm outboard of it: the mouth Horn and the jaw bar
# sweep past the face there as the jaw opens (their outer faces at x 24.5 and 27.5), and the Finish carves the bone
# back from them. model/skeleton/test_skeleton.py holds the chain to the finished bone (ADR 0011). Their (y, z) path
# is inferred
MANDIBLE_CHAIN = {
    "L": (
        (40.5, *JAW),
        (43.3, 50.5, -47.5),
        (39.6, *JAW_PIN),
        (33.0, 27.0, -57.0),
        (30.0, 19.0, -65.5),
        (19.5, 13.0, -70.0),
        (9.7, 0.0, -78.0),
    ),
    "R": (
        (-40.5, *JAW),
        (-42.8, 50.5, -47.5),
        (-40.1, *JAW_PIN),
        (-33.7, 27.0, -57.0),
        (-23.4, 19.0, -65.5),
        (-19.9, 13.0, -70.0),
        (-10.7, 0.0, -78.0),
    ),
}
# where the bar across between the two chains' last joints crosses the head's middle: level, behind the mandible's
# symphysis, let into the bone's inner face by half at its two ends and 0.6 mm clear of it at the middle, where the
# chin Shell's Seat sits in the bone's front (#850). So 6 mm or more under his chin's skin and from the skin under
# his chin as the jaw opens (model/review/test_head.py; #976's chains met 1.9 mm under it and swung through it)
JAW_CHIN = (0.0, *MANDIBLE_CHAIN["L"][-1][1:])
# #968: the two magnet pairs that hold the mandible on its carrier (Cansin, 2026-11-28, #893's sixth round), where
# each pair's faces meet: on the bar's front, which is this far ahead of JAW_CHIN's line, either side of the chin
# Shell's Seat (model/skin.py), as far out as a pocket stays clear of the ends of the chains' last spans in the bar
# (at 6.5 mm it cuts through them and leaves edges of 0.01 to 0.3 mm, which Linux's OCCT has read as an invalid jaw).
# A flush pocket each side and no balls: the bone's grooves locate it on the carrier, the magnets only hold it there.
# Glue one pair N toward the bone and the other reversed, so the two cancel at the Seat's magnet between them
# (inferred)
JAW_HOLD = tuple((x, JAW_CHIN[1] - 2.6, JAW_CHIN[2]) for x in (6.0, -6.0))
# the thickest lead that crosses, a 22 AWG conductor (inferred insulation OD): the neck cable's six conductors up
# from the Torso, the switched output and GND to the Shields (docs/research/2026-11-03-usb-c-power.md 7), and the
# USB-C port's lead to the hub, its VBUS and GND in 22 AWG and its D+ and D- a thinner twisted pair (#1014,
# docs/research/2026-11-29-usb-c-port-in-the-base.md). Their bundle's radius: six circles of the thickest round one
# another, the tightest pack of six (3 radii), so the thinner pair only gives it room
LEAD_OD = 1.6
BUNDLE_R = 3 * LEAD_OD / 2
BEND_X = 10  # the flexing spans' floor: 10 x the lead's diameter (docs/research/2026-11-02-literature-electrical.md 4)
# its clamps in front of the pan axis at this radius: the post's, over where the neck cable leaves it, then the yoke's disc's
PAN_SPAN = (18.0, (-112.0, -82.0))
# a bend that never flexes, at least 3 x the lead's diameter (the same source's minimum; 10 x is its optimum): the
# leads' turn out of the neck tube's foot onto the Torso's lid, which has 13.6 mm under the tube (#1075)
STATIC_BEND_X = 3
# the parts the tilt turns with the eye gimbal: model/report.py weighs the head from them
HEAD = ("head mount:1", "jaw:1", "jaw bar:1", "mouth servo:1", "mouth horn:1")


def _four_bar(o4, lever, horn, axis, turn=1):
    """The drive with its lever from the pivot o4 to `lever` (its pin) and the horn's pivot at `horn`, the horn's arm
    along the lever (`turn` -1: against it), the bar between the two pins square to both at rest."""
    pin = np.add(horn, turn * np.subtract(lever, o4) / np.linalg.norm(np.subtract(lever, o4)) * CRANK)
    return linkage.four_bar(horn, tuple(pin), o4, lever, axis)


def pins():
    """{drive: (rocker pivot, its lever's pin, the horn's pivot, axis)} at rest."""
    y, z = AXIS
    pan_z = sum(PAN_Z) / 2
    return {
        "pan": ((0, y, pan_z), (0, y + PAN_LEVER, pan_z), (PAN_BAR, y + PAN_LEVER - CRANK, pan_z), g.Z),
        "tilt": ((0, y, z), (0, y + TILT_LEVER, z), (0, y + TILT_LEVER - CRANK, z - TILT_BAR), g.X),
        "jaw": ((0, *JAW), (0, *JAW_PIN), (0, *MOUTH_HORN), g.X),
    }


TURN = {"jaw": -1}  # the mouth Horn pointing back, the jaw's crank forward
LINKAGES = {d: _four_bar(o4, b, o2, axis, TURN.get(d, 1)) for d, (o4, b, o2, axis) in pins().items() if d == "jaw"}
LINKAGES["pan"] = linkage.four_bar(PAN_SHAFT, PAN_PIN, HEAD_AXES["pan"][0], PAN_ANCHOR, g.Z)
# seen from the moving case, the fixed carrier is the rocker: the head turns the other way (model/stages.py Reaction)
TILT_LOOP = linkage.four_bar(TILT_SHAFT, TILT_PIN, HEAD_AXES["tilt"][0], TILT_ANCHOR, g.X)


def _tilt(servo_deg):
    rocker, a, b = TILT_LOOP(servo_deg)
    return -rocker, a, b


_tilt.o4, _tilt.axis = TILT_LOOP.o4, TILT_LOOP.axis
LINKAGES["tilt"] = _tilt


def output(drive, servo_deg):
    """Physical output angle from a servo command."""
    return LINKAGES[drive](servo_deg)[0]


def drives():
    """{label: (horn's outer face centre, shaft direction, tab direction, arm direction at rest)}: the neck Core's three
    servos, each horn on its bar (model/stages.py mounts them, model/printed/neck.py seats them)."""
    p = pins()
    pan, tilt, jaw = (p[d][2] for d in ("pan", "tilt", "jaw"))
    return {
        "pan": ((pan[0], pan[1], PAN_Z[0]), g.Z, g.Y, g.Y),
        "tilt": ((TILT_BAR_X[1], *tilt[1:]), (-1, 0, 0), (0, -1, 0), g.Y),
        "mouth": (
            (JAW_BAR_X[0], *jaw[1:]),
            g.X,
            (0, 0, -1),
            tuple(-np.subtract(p["jaw"][1], p["jaw"][0]) / math.dist(p["jaw"][1], p["jaw"][0])),
        ),
    }


def servo_for(drive, out):
    """The servo angle (deg from its centre) that turns the drive's output to `out` deg: walked out from rest a degree at
    a time, then found within the degree."""
    if out == 0:
        return 0.0
    solve = LINKAGES[drive]
    step = 1.0 if (solve(1.0)[0] > 0) == (out > 0) else -1.0
    s = 0.0
    while (solve(s + step)[0] - out) * (solve(s)[0] - out) > 0:
        s += step
        assert abs(s) < 180, f"{drive} never reaches {out} deg"
    return brentq(lambda a: solve(a)[0] - out, *sorted((s, s + step)))


def jaw_open(tilt):
    """The jaw's open end (deg) with the head at `tilt` deg (+ down): its RANGES' own, less as the nod passes the knee
    (NOD_JAW)."""
    return float(np.interp(tilt, *NOD_JAW))


def transmission(drive, servo_deg):
    """The angle between the bar and its lever at the servo's angle, folded to 0..90 (0 at the toggle); the tilt's lever
    is the fixed carrier's arm, as the moving case sees it."""
    solve = LINKAGES[drive]
    _, a, b = solve(servo_deg)
    u, v = linkage._PLANE[tuple(solve.axis)]
    bar, lever = np.subtract(b, a)[[u, v]], np.subtract(b, solve.o4)[[u, v]]
    return math.degrees(math.acos(abs(bar @ lever) / (np.linalg.norm(bar) * np.linalg.norm(lever))))


def _sweep(drive):
    lo, hi = (servo_for(drive, d) if d else 0.0 for d in RANGES[drive])
    return np.linspace(*sorted((lo, hi)), 41)


def _weight(head, deg):
    """kgf.cm the head's weight turns it with about the tilt axis at `deg`, right-handed about +x: its grams times its
    com's horizontal distance from the axis (g x mm / 10^4 = kgf.cm)."""
    grams, (_, cy, cz) = head
    _, y, z = HEAD_AXES["tilt"][0]
    dy, dz = cy - y, cz - z
    a = math.radians(deg)
    return -grams * (dy * math.cos(a) - dz * math.sin(a)) / 1e4


def _gain(drive, servo_deg):
    """deg the drive's output turns a degree of its servo's at `servo_deg`."""
    return output(drive, servo_deg + 0.5) - output(drive, servo_deg - 0.5)


def _hold(head, servo_deg):
    """kgf.cm the tilt servo holds the head with at `servo_deg`: the weight's turn through the four-bar's gain there."""
    return abs(_weight(head, output("tilt", servo_deg)) * _gain("tilt", servo_deg))


def tilt_bend(deg):
    """The gentlest bend, mm, the neck cable's leads can take from the neck tube's bore up into the nod plate's with the
    head tilted `deg` (#1075): their bundle loose in both bores (WIRE_R), free between the tube's top and the plate's
    underside. The path is y over z in the Mech's middle plane, kept inside each bore by the bundle's play, its second
    derivative made as small as it goes (a linear programme); a path's curvature is no more than that, so the true
    bend is no tighter."""
    play = WIRE_R - BUNDLE_R
    (_, ay, az), (_, ty, tz), a = HEAD_AXES["tilt"][0], TUBE_TOP, math.radians(deg)
    z = np.arange(tz - 30.0, az + 30.0, 0.5)
    tube, bore = ty + (z - tz) * TUBE_AXIS[1] / TUBE_AXIS[2], ay - (z - az) * math.tan(a)
    mouth = az + (NOD_Z[0] - az) * math.cos(a) - WIRE_R * abs(math.sin(a))  # the lowest of the plate's bore's rim
    lo, hi = np.full(len(z), -np.inf), np.full(len(z), np.inf)
    for axis, inside in ((tube, z <= tz + WIRE_R * TUBE_AXIS[1]), (bore, z >= mouth)):
        lo[inside], hi[inside] = axis[inside] - play, axis[inside] + play
    n = len(z)
    second = diags([1.0, -2.0, 1.0], [0, 1, 2], shape=(n - 2, n)) / 0.25
    ones = np.ones((n - 2, 1))
    found = linprog(
        [*np.zeros(n), 1.0],
        A_ub=vstack([hstack([second, -ones]), hstack([-second, -ones])]),
        b_ub=np.zeros(2 * (n - 2)),
        bounds=[*zip(lo, hi), (0.0, None)],
    )
    assert found.status == 0, found.message
    return min(1.0 / max(found.x[-1], 1e-9), 1e3)


def _spans():
    """The leads' tightest bends, mm. Pan: its two clamps hold the lead along z, the yoke's swung by the pan's
    largest turn, so the lead runs an S of two equal arcs. Tilt: from the neck tube's bore into the nod plate's
    (tilt_bend), the tightest over the range. Foot: where they leave the tube's foot and turn flat onto the Torso's
    floor, a bend that never flexes, against its own floor."""
    r, (z0, z1) = PAN_SPAN
    off = 2 * r * math.sin(math.radians(max(map(abs, RANGES["pan"]))) / 2)
    pan = ((z1 - z0) ** 2 / 4 + off**2 / 4) / off
    tilt = min(tilt_bend(d) for d in np.linspace(*RANGES["tilt"], 41))
    foot = TUBE_FOOT[2] - MOUNT_Z[0] - LEAD_OD
    return {
        "pan": {"bend_mm": round(pan, 2)},
        "tilt": {"bend_mm": round(float(tilt), 2)},
        "foot": {"bend_mm": round(foot, 2), "floor_mm": STATIC_BEND_X * LEAD_OD},
        "floor_mm": BEND_X * LEAD_OD,
    }


def report(head, bare=None):
    """The neck's numbers against #641's gates, for a head of (grams, centre of mass in this frame, mm), and its `bare`
    one (its Skin off, #830): per drive its output range, the servo angles that reach it, the bar's worst transmission
    angle on the way and the gain at rest; for tilt each head's hold at rest and at worst; where the head's centre of mass
    sits from the tilt axis; and the flexing spans' tightest bends against their floor."""
    out = {}
    for drive in LINKAGES:
        sweep = _sweep(drive)
        out[drive] = {
            "range_deg": list(RANGES[drive]),
            "servo_deg": [round(servo_for(drive, d), 1) for d in RANGES[drive]],
            "transmission_deg": round(min(transmission(drive, s) for s in sweep), 1),
            "gain": round(_gain(drive, 0.0), 3),
        }
    sweep = _sweep("tilt")

    def holds(h):
        return {"rest_kgf_cm": round(_hold(h, 0.0), 3), "hold_kgf_cm": round(max(_hold(h, s) for s in sweep), 3)}

    out["tilt"] |= {"drive": "reduction four-bar", **holds(head), "bare": holds(bare or head)}
    grams, (_, cy, cz) = head
    out["head"] = {
        "grams": round(grams, 1),
        "above_tilt_mm": round(cz - HEAD_AXES["tilt"][0][2], 1),
        "behind_tilt_mm": round(cy - HEAD_AXES["tilt"][0][1], 1),
    }
    out["spans"] = _spans()
    return out
