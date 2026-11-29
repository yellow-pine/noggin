"""The Mech's head variants (#686, #51; GLOSSARY), clean-room (#618): their numbers (one source: model/printed/base.py
draws the parts from them, model/stages.py places them and the boards), what the sim report reads (sway(), leads())
and the ranking of their reports (rank()); model/candidates.py reports their figures.

Frame: the head's (model/neck.py), z up, -y forward. In each the base is the Torso (#685, #879, GLOSSARY): a ribcage of
primitives inside his shirt on a floor plate, its foot, and its lid over a storey on it, which the neck socket stands
on. In the storey lie the pack, across x in front, the power-path board (power_board(), #858) across his chest behind
it, and behind that the switch board standing, which switches the pack, its lever back (switch_board(), #828), and at
the back the USB-C port, the Mech's one (port_board(), #1014). The head carries the rest: both Cores, each plugged in
under its Shield, lying flat on the cranium tray in the realistic skull's cranium, and the USB-C hub low at the back of
the skull base, its upstream the port's, up the neck cable (cranium(), #858). The neck cable runs up the neck tube to
the head, every servo's lead to the Shields (leads(); #51's wiring rules). Nothing but the mechanism and the boards ride
the head under its skull and Skin, every part of them at least a Shell's wall and its clearance under Morty's skin, his
Sculpt's surface (docs/adr/0027; model/review/test_hidden.py, test_nape.py and test_head.py hold it, #1089), in one
variant since Cansin picked it (#712; the ranking stays for the next):
- Back, mech-back: the eye gimbal on the head mount, the jaw at the realistic skull's condyles, nothing over the
  eyes but the cranium tray and the skull's vault (#708).
Every size is ours and inferred (no build settles one yet)."""

import os

import numpy as np

from model import envelopes, gimbal, neck

# The Torso (#879) inside his shirt (Cansin, 2026-11-29, #893's eleventh round): a ribcage of primitives on a floor
# plate, the foot. Its outline in plan, x >= 0 (mirrored to -x), from the front round to the back, measured on his
# Sculpt: the convex hull of what lies a Shell's wall and its clearance (2.1 mm) and 1.5 more under his skin at every
# height from the foot to the top rib (z -201 to -146, his arms left out past x 61; model/review/test_torso.py holds
# every part under him)
OUTLINE = (
    (9.5, 22.0),
    (24.5, 26.0),
    (33.5, 29.0),
    (39.5, 32.0),
    (45.5, 36.0),
    (53.5, 44.0),
    (59.5, 53.0),
    (59.5, 95.0),
    (58.5, 98.0),
    (55.5, 102.0),
    (48.5, 109.0),
    (44.5, 112.0),
    (41.5, 114.0),
    (33.5, 118.0),
    (30.5, 119.0),
    (23.5, 121.0),
    (12.5, 124.0),
)
# its foot plate, then the storey under the lid (the neck's floor, which the neck socket stands on) that holds the
# pack, the power-path board and the switch board standing (20.5 tall), then the lid: so the base plane, the
# documents' z 0, is B, 24 mm under where the box stood (Cansin's pick 1, #879)
FOOT_T, STOREY, LID_T = 3.0, 21.0, 3.0
FOOT_Z = neck.MOUNT_Z[0] - LID_T - STOREY - FOOT_T
# the ribs over the lid, each a ring round the outline: its top's z; its width on top and its height, its underside
# 37 deg off upright, so each prints upright between the posts (inferred)
RIBS, RIB = (-166.0, -158.0, -150.0), (3.0, 4.0)
# the posts up from the foot to the top rib, their outer sides on the outline, clear of the boards and of the back's
# middle (the USB-C port's board, #1014); each carries the lid on a cone under it (inferred)
POSTS = ((0.0, 24.0), (41.4, 35.7), (-41.4, 35.7), (57.5, 78.0), (-57.5, 78.0), (41.9, 111.3), (-41.9, 111.3))
POSTS += ((13.0, 121.8),)
POST_R = 2.0
# the Torso's box: x, y, and z from its foot to its top rib
TORSO = (
    (-max(x for x, _ in OUTLINE), max(x for x, _ in OUTLINE)),
    (OUTLINE[0][1], OUTLINE[-1][1]),
    (FOOT_Z, RIBS[-1]),
)
# the pack's middle, lying across x in front of the power-path board, its lead out to -x; its front at the ribs'
# opening, so it goes in past them (model/printed/test_base.py)
PACK_Y = 44.2
PACK = (51.2, 28.36)  # the pack's footprint lying across x: model/envelopes.py battery's (model/test_base.py)
TRAY_T = 3.0  # the carriers' plates
MODE_HZ = 8.0  # #51's lowest mode, at least (docs/research/2026-11-02-literature-motion-control.md)
GAP = 2.0  # between two boards in a row
RACK_Y = gimbal.PLATE_Y[1]  # the gimbal frame plate's back edge, the test stand's back face
# the switch board standing on the foot behind the power-path board, its lever back toward his back 20 mm to his
# left of the middle (#879 pick 3, where the shirt's opening comes): its lever's x, and its board's front face's y
# (inferred, #828)
SWITCH_AT = (20.0, 105.0)
# the power-path board (#858: charges the pack from the USB-C port and feeds the Shields through the switch board)
# lying flat on the foot across his chest, where it is widest, 1 mm behind the pack: its middle's (x, y) (inferred)
POWER_AT = (0.0, 79.4)
# the ballast (Cansin, 2026-11-29, #893's thirteenth and fourteenth rounds): steel shot poured into a pocket on the foot at the back of
# the storey, beside the power-path board on his right, under the lid: it holds the centre of mass back from the
# foot's front edge, which binds as the head nods (the sim's tip-over margin while moving, model/test_report.py). The
# pocket's outside, x and y, from the foot to under the lid: 1 mm behind the board, clear of the lid's cone on the
# post at x -41.9 and of the light pipe at x -16 (model/review/test_torso.py); its walls; the shot's density packed, steel's 7.85
# g/cm3 at about 62% (inferred)
BALLAST = ((-35.5, -18.5), (POWER_AT[1] + 21.0, 114.5), (FOOT_Z + FOOT_T, neck.MOUNT_Z[0] - LID_T - 0.5))
BALLAST_WALL, SHOT_G_CM3 = 1.2, 4.9
# the board's own charge light, at its back edge 16 mm to his right (#879 pick 3, where the shirt's opening comes):
# its x. A 3 mm light pipe runs straight back from it to the opening, level with it (model/review/test_torso.py
# holds its way clear); where the light is on the board, and that it shows at its back edge, are inferred
LIGHT_X = -16.0
# the USB-C port (#1014; #893's third round: the Mech's one port, in the Torso, low on his back): its board lying flat
# on a riser on the foot, its receptacle's mouth back behind its opening in his shirt (model/skin.py OPENINGS), the
# mouth's middle at the opening's: the board's back edge (PORT_Y) as far back as keeps its corners a Shell's wall and
# its clearance under his skin (model/review/test_torso.py), its underside (PORT_Z) so the receptacle's middle is at the
# opening's height (its 10 mm over the base plane is skin.OPENING_Z's, which reads this module). Its VBUS charges the
# pack through the power-path board, and its USB lead runs up the neck cable to the hub (leads()). Pushed in from behind
# between the posts, the shirt's back half off, against the riser's stop, and glued (inferred)
PORT_Y = 127.1
PORT_Z = FOOT_Z + 10.0 - (envelopes.PORT["usb"][2][0] + envelopes.PORT["usb"][2][1]) / 2
PORT_LENGTH = 13.97  # the board's, its pads' edge to its mouth's: model/envelopes.py port's (model/test_base.py)
# the realistic skull's cranium (#858; model/skeleton): the cranium tray's plate over the eyes' drives (TRAY_Z), its
# legs down to the gimbal frame's plate behind the bail (LEG_X, LEG_Y); on it the Cores lying flat, each under its
# Shield, their USB-C ends back toward the hub (their middles' x, and y); the hub on the tray's riser on the plate, its
# socket's end back at the skull base (HUB_X, its back end HUB_Y, its underside HUB_Z), the neck cable's USB lead on its
# upstream's header holes at its other end (#1014; docs/research/2026-11-29-usb-c-port-in-the-base.md 1), beside the
# pitch bar and over the head mount's rear L screw; the bulk capacitor lying across x on the tray behind the Cores
# (CAP_Y); the hub's back end and the capacitor's top where #921 set them; every number inferred, held inside the skull
# by model/test_base.py
TRAY_Z, LEG_X, LEG_Y = (30.0, 33.0), (44.0, 48.0), (81.0, 87.0)  # #978: outside the lower standard case's pan sweep
TRAY_X = (-30.5, 30.5)  # the plate under the Cores; at the back behind the bail it widens to the legs
CORES_AT = ((-16.0, 16.0), 50.0)
HUB_X, HUB_Y, HUB_Z = (-41.2, -20.8), 78.5, gimbal.PLATE_Z[1] + 4.0  # #978: off C0's bearing
HUB_LENGTH = 31.6  # the hub's, port to back: model/envelopes.py hub's (model/test_base.py)
CAP_Y = 71.0
# each place in the row: (the parts on it, as (name, Envelope); the Envelope's x extent, its back (the -y face) and its
# bottom: model/envelopes.py, held to it by model/test_base.py)
ROW = (
    ((("Shield 1", "receiver"), ("Core 1", "core")), (-14.5, 14.5), -10.68, -15.0),
    ((("Shield 2", "receiver"), ("Core 2", "core")), (-14.5, 14.5), -10.68, -15.0),
    ((("switch board", "switch"),), (-7.25, 13.25), -4.6, -16.0),
)
BOARD_H = 32.0  # the row's height (the switch board's)


def width(row=ROW):
    return sum(x1 - x0 for _, (x0, x1), _, _ in row) + GAP * (len(row) - 1)


def _row(row):
    """{part name: (Envelope, 4x4)}: the boards upright in a row along x, centred on x 0, their backs on y 0, their
    bottoms on z 0."""
    x, out = -width(row) / 2, {}
    for parts, (x0, x1), y0, z0 in row:
        for name, mesh in parts:
            m = np.eye(4)
            m[:3, 3] = (x - x0, -y0, -z0)
            out[name] = (mesh, m)
        x += x1 - x0 + GAP
    return out


def _moved(row, m):
    return {n: (mesh, m @ at) for n, (mesh, at) in row.items()}


def standing(back, z, row=ROW):
    """The row upright, its backs on the plane y = back, its bottoms level BOARD_H / 2 under z (the tallest's middle at
    z), so each stands on what holds them (#687)."""
    m = np.eye(4)
    m[:3, 3] = (0, back, z - BOARD_H / 2)
    return _moved(_row(row), m)


def cranium():
    """The boards in the head (#858): {part name: (Envelope, 4x4)}: each Core plugged in under its Shield, lying flat on
    the cranium tray, the Shield's pins up and its USB-C end back, Core 1 at -x; the bulk capacitor lying across x on the
    tray behind them, on the Y lead where it enters the Shields; the hub lying on the tray's riser, its socket's
    end back."""
    out = {}
    for (parts, _, _, _), x in zip(ROW, CORES_AT[0]):
        m = np.eye(4)
        m[:3, :3] = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0))).T  # its x across, y up, z forward
        m[:3, 3] = (x, CORES_AT[1], TRAY_Z[1] + 10.68)  # the Core's USB-C on the tray
        out |= {name: (mesh, m) for name, mesh in parts}
    cap = np.eye(4)
    cap[:3, :3] = np.array(((0, 0, -1), (0, 1, 0), (1, 0, 0))).T  # its can's axis along x
    cap[:3, 3] = (-envelopes.CAPACITOR[1] / 2, CAP_Y, TRAY_Z[1] + envelopes.CAPACITOR[0])
    out["bulk capacitor"] = ("capacitor", cap)
    m = np.eye(4)
    m[:3, :3] = np.array(((0, 1, 0), (-1, 0, 0), (0, 0, 1))).T  # its length back, its port's end last
    m[:3, 3] = (sum(HUB_X) / 2, HUB_Y - HUB_LENGTH, HUB_Z)
    return out | {"hub": ("hub", m)}


def power_board():
    """The power-path board on the Torso's foot (#858): {part name: (Envelope, 4x4)}, lying flat."""
    m = np.eye(4)
    m[:3, 3] = (*POWER_AT, FOOT_Z + FOOT_T)
    return {"power-path board": ("power", m)}


def port_board():
    """The USB-C port on the Torso's riser (#1014): {part name: (Envelope, 4x4)}, lying flat, its mouth back."""
    m = np.eye(4)
    m[:3, :3] = np.array(((0, 1, 0), (-1, 0, 0), (0, 0, 1))).T  # its length back, its mouth's end last
    m[:3, 3] = (0.0, PORT_Y - PORT_LENGTH, PORT_Z)
    return {"USB-C port": ("port", m)}


def switch_board():
    """The switch board on the Torso's foot (#828): {part name: (Envelope, 4x4)}, standing, its lever back, its long
    side across x."""
    (parts, (x0, _), _, _), m = ROW[2], np.eye(4)
    m[:3, :3] = np.array(((0, 0, 1), (0, 1, 0), (-1, 0, 0))).T  # its x up, its lever's side back, its z to -x
    m[:3, 3] = (SWITCH_AT[0], SWITCH_AT[1], FOOT_Z + FOOT_T - x0)
    return {name: (mesh, m) for name, mesh in parts}


# Stage 1's test stand (#720): a box under the gimbal frame's plate, screwed up through the head mount's holes, from the
# desk to the plate's underside, the eyes Core (Shield 1, Core 1) standing on the desk against its back face (inferred)
STAND_H = 40.0
STAND_Z = gimbal.PLATE_Z[0] - STAND_H  # its foot, in the head's frame
STAND_TOP_Y = 45.5  # its top's front, behind the hanging mouth and yaw servos' collars (#838)


def stand_boards():
    return standing(RACK_Y, STAND_Z + BOARD_H / 2, ROW[:1])


def leads(stage):
    """{pivot: leads crossing it} for the pan and tilt pivots: each servo's lead to the Shields, the pack's to the
    power-path board, the board's output to the switch board, whose output pair runs up the neck tube to the Shields,
    and the USB-C port's lead up it to the hub (the neck cable's two, #858, #1014), so one crosses each pivot that turns
    one end and not the other."""

    def rides(part):
        return {loop.joint for h in stage.horns.values() for loop in h.loops if part in loop.rockers} | {
            h.direct.joint for h in stage.horns.values() if h.direct and part in h.direct.driven
        }

    shield, switch, power = rides("Shield 1:1"), rides("switch board:1"), rides("power-path board:1")
    port, hub = rides("USB-C port:1"), rides("hub:1")
    ends = [
        (rides(n), shield)
        for n, p in stage.parts.items()
        if os.path.basename(p.file) in ("servo.stl", "standard servo.stl")
    ]
    ends += [(rides(n), power) for n, p in stage.parts.items() if os.path.basename(p.file) == "battery.stl"]
    ends += [(power, switch), (port, power), (switch, shield), (port, hub)]  # the last two: the neck cable's
    return {j: sum(j in a ^ b for a, b in ends) for j in ("pan pivot", "tilt pivot")}


def rank(reports):
    """The head variants ranked from their sim reports ({doc: model/build/reports/<doc>-sim.json}): the gates first (a
    variant whose boards or their carriers meet another part anywhere in the sweep or along a motion is out; its fit
    under Morty's skin is no gate here but model/review's tests', #1089), then #51's marks in its order (each
    servo holds at most its rated torque and peaks at most half its stall, the lowest mode at least MODE_HZ, the moving
    centre of mass inside the footprint), then its figures in that order, the first that differs deciding: simplicity (the printed parts beside the neck and gimbal),
    servo torque (worst hold, then peak), gravity torque at rest (the tilt servo's), the lowest mode (the servos'
    loops), the leads crossing pan and tilt, the tip-over
    margin. Pack access is no criterion here: the pack lies in the same Torso in each. Each variant's `fails` names the
    gates and marks it misses, as the viewer marks its button; a four-bar its sweep opens past the report's gate is one
    ("tilt loop", #705), which model/test_report.py then excuses for any variant but the first."""
    out = {}
    for doc, r in reports.items():
        m, v = r["mujoco"], r["variant"]
        servos = m["motions"]["servos"].values()
        modes = [x["servo_loop_hz"] for x in m["vibration"].values() if isinstance(x, dict)]
        c = {
            "printed": v["printed"],
            "hold_kgf_cm": max(
                [s["hold_kgf_cm"] for s in servos] + [a["hold_kgf_cm"] for a in m["actuators"].values()]
            ),
            "peak_kgf_cm": max(s["peak_kgf_cm"] for s in servos),
            "rest_kgf_cm": m["motions"]["servos"]["tilt horn"]["rest_kgf_cm"],
            "mode_hz": min(modes),
            "leads": sum(v["leads"].values()),
            "tip_mm": min(m["tip_over"]["margin_mm"], m["tip_over"]["moving"]["margin_mm"]),
        }
        rated, stall = (max(s[k] for s in servos) for k in ("rated_kgf_cm", "stall_kgf_cm"))
        marks = {
            "torque": c["hold_kgf_cm"] > rated or c["peak_kgf_cm"] > stall / 2,
            "mode": c["mode_hz"] < MODE_HZ,
            "tip-over": c["tip_mm"] <= 0,
        }
        band = -m["clearance_mm"]  # past the pieces' own reading of a designed contact
        clear = sorted(sorted(p["pair"]) for p in m["pairs"] if p["min_mm"] < band and set(p["pair"]) & set(v["parts"]))
        gates = {
            "clearance": clear,
            "loops": [n for n, x in m["residuals"].items() if x["max_mm"] > m["loop_mm"]],
        }
        costs = (c["printed"], c["hold_kgf_cm"], c["peak_kgf_cm"], c["rest_kgf_cm"], -c["mode_hz"])
        out[doc] = {
            "gates": gates,
            "fails": (["clearance"] if gates["clearance"] else [])
            + [f"{n.removesuffix(' pivot')} loop" for n in gates["loops"]]
            + [n for n, missed in marks.items() if missed],
            "criteria": c,
            "_key": (sum(map(bool, gates.values())), tuple(marks.values()), (*costs, c["leads"], -c["tip_mm"])),
        }
    order = sorted(out, key=lambda d: out[d]["_key"])
    return {"order": order, "variants": {d: {k: v for k, v in out[d].items() if k != "_key"} for d in order}}
