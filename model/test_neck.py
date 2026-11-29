"""Seam: model/neck.py, the Mech's neck and jaw (#641): what the servos turn the head and jaw through, the servo
angles each range needs, and the report's numbers against #641's gates."""

import numpy as np
import pytest
import trimesh

from model import base, mjcf, neck, stages
from model import geometry as g

# a head of 300 g with its centre of mass 40 mm above the tilt axis, straight over it at rest
TILT_Y, TILT_Z = neck.HEAD_AXES["tilt"][0][1:]
HEAD = (300.0, (0.0, TILT_Y, TILT_Z + 40.0))


def test_the_head_interface_publishes_the_fixed_frame_and_tilt_then_pan_order():
    """#902's functional anchors, from the accepted Stage 3 coordinates; anatomy alignment remains #874's gate."""
    frame = stages.align(*neck.HEAD_FRAME)
    assert frame[:3, 3] == pytest.approx((0, -150, 201))
    for drive, point in (("tilt", (0, -73.4, 152.3)), ("pan", (0, -73.4, 179.5)), ("jaw", (0, -89.94144, 159.39269))):
        local, axis = neck.HEAD_AXES[drive]
        assert (frame @ np.r_[local, 1])[:3] == pytest.approx(point)
        assert tuple(axis) == (g.Z if drive == "pan" else g.X)
    assert neck.HEAD_PARENTS == {"tilt": None, "pan": "tilt", "jaw": "pan"}
    assert neck.HEAD_SERVOS == {"tilt": "tilt", "pan": "tilt", "mouth": "pan"}
    assert len(set(neck.HEAD_CARRIERS.values())) == 4


def test_the_real_neck_uses_a_fixed_cervical_carrier_then_nod_plate_then_pan_bearing():
    sub = stages.neck_sub()
    assert {"cervical carrier:1", "nod plate:1", "head mount:1", "pan bearing:1"} <= sub.parts.keys()
    assert not {"neck mount:1", "pan yoke:1", "tilt bar:1"} & sub.parts.keys()
    assert {"pan bar:1", "pan lever:1", "pan fixed cap:1", "pan moving cap:1"} <= sub.parts.keys()
    assert stages.stem(sub.parts["tilt servo:1"].file) == "standard servo"
    assert sub.parts["tilt servo:1"].material == (55, "documented")
    tilt, pan = sub.horns["tilt horn"], sub.horns["pan horn"]
    assert tilt.direct.joint == "tilt pivot" and tilt.direct.sign == -1
    assert pan.direct is None and pan.loops[0].joint == "pan pivot"
    assert pan.crank == ("pan horn:1", "pan lever:1")
    assert {"nod plate:1", "tilt servo:1", "pan servo:1", "head mount:1"} <= set(tilt.direct.driven)
    assert "cervical carrier:1" not in tilt.direct.driven
    assert tilt.direct.reaction and "tilt horn:1" in tilt.direct.reaction.driven
    assert "head mount:1" in pan.loops[0].rockers and "pan servo:1" not in pan.loops[0].rockers


def test_pan_has_the_actual_standard_case_mass_and_five_volt_working_limit():
    """The micro servo cannot hold the measured C0 load; the actual standard actuator must reach every model seam."""
    from model import electrical, sim

    case = stages.neck_sub().parts["pan servo:1"]
    assert stages.stem(case.file) == "standard servo"
    assert case.material == (55, "documented")
    assert sim.limits("pan horn")["rated_kgf_cm"] == pytest.approx(3.222)
    assert electrical.servo.profile("pan")["stall_a"] == pytest.approx(1.4)


def test_a_stock_horn_and_its_printed_adapter_share_one_real_motor_joint(tmp_path, monkeypatch):
    """A bolted adapter is rigidly driven with its stock horn in both the poses and the physical actuator model."""
    mesh = tmp_path / "gimbal frame.stl"
    trimesh.creation.box((2, 2, 2)).export(mesh)
    parts = {
        n: stages.Part(str(mesh), stages.translate(p), (1.0, "documented"), None)
        for n, p in (("fixed:1", (0, 0, 0)), ("stock:1", (10, 0, 0)), ("adapter:1", (0, 10, 0)))
    }
    horn = stages.Horn({"point": (0, 0, 0), "axis": g.Z}, (-45, 45), ("stock:1", "adapter:1"), [], [], np.eye(4))
    doc = "mech-back-mechanical"
    stage = stages.Doc(doc, parts, {"pan horn": horn})
    pose = stages.pose(stage, "pan horn", 20)
    for name in ("stock:1", "adapter:1"):
        expected = neck.linkage.rotation(g.Z, 20) @ parts[name].matrix
        assert pose.parts[name] == pytest.approx(expected)
    monkeypatch.setitem(stages.WEIGHED, doc, stage)
    spec = mjcf.spec(doc, collide=False)
    spec.modelfiledir = mjcf.BUILD
    model = spec.compile()
    data = mjcf.pose(model, {"pan horn": 20})
    for name in ("stock:1", "adapter:1"):
        assert data.body(name).xpos == pytest.approx(pose.parts[name][:3, 3] / 1000, abs=0.0002)


def test_the_physical_jaw_hinge_meets_the_actual_fitted_condylar_patches():
    """#968: measured public #874 v7 patch centres, not the obsolete gimbal hinge or target empties."""
    pivot = stages.jaw_sub().horns["jaw horn"].loops[0].rocker_pivot[0]
    for condyle in ((42.17778, 60.06154, -41.61859), (-42.43407, 60.05559, -41.59603)):
        assert np.linalg.norm(np.subtract(condyle[1:], pivot[1:])) < 0.05


@pytest.mark.parametrize("sign", (-1, 1))
def test_a_direct_servo_turns_its_carrier_and_riders_but_not_its_fixed_reaction(sign):
    """A servo case on the moving plate reacts against a fixed horn; its output sign reverses (#902)."""
    parts = {
        name: stages.Part("unused.stl", stages.translate(point), (1.0, "documented"), None)
        for name, point in (("fixed:1", (0, 0, 0)), ("plate:1", (0, 10, 0)), ("head:1", (0, 20, 0)))
    }
    horn = stages.Horn(
        {"point": (0, 0, 0), "axis": g.X},
        (-20, 20),
        "plate:1",
        [],
        [],
        np.eye(4),
        direct=stages.Direct("tilt pivot", ["plate:1", "head:1"], sign),
    )
    pose = stages.pose(stages.Doc("direct", parts, {"tilt horn": horn}), "tilt horn", 20)
    assert pose.joints["tilt pivot"] == 20 * sign
    assert np.allclose(pose.parts["fixed:1"], parts["fixed:1"].matrix)
    for name, radius in (("plate:1", 10), ("head:1", 20)):
        assert pose.parts[name][:3, 3] == pytest.approx(
            (0, radius * np.cos(np.deg2rad(20)), sign * radius * np.sin(np.deg2rad(20)))
        )


@pytest.mark.parametrize("sign", (-1, 1))
def test_a_direct_servo_in_mujoco_drives_its_joint_and_riders_with_the_physical_sign(tmp_path, monkeypatch, sign):
    """#902: the real actuator, not just the kinematic command map, turns the rigid carrier against ground."""
    mesh = tmp_path / "gimbal frame.stl"
    trimesh.creation.box((2, 2, 2)).export(mesh)
    parts = {
        name: stages.Part(str(mesh), stages.translate(point), (16.0, "documented"), None)
        for name, point in (("fixed:1", (0, 0, 0)), ("plate:1", (0, 10, 0)), ("head:1", (0, 20, 0)))
    }
    horn = stages.Horn(
        {"point": (0, 0, 0), "axis": g.Z},
        (-45, 45),
        "plate:1",
        [],
        [],
        np.eye(4),
        direct=stages.Direct("pan pivot", ["plate:1", "head:1"], sign),
    )
    doc = "mech-back-mechanical"
    monkeypatch.setitem(stages.WEIGHED, doc, stages.Doc(doc, parts, {"pan horn": horn}))
    spec = mjcf.spec(doc, collide=False)
    spec.modelfiledir = mjcf.BUILD
    model = spec.compile()
    assert model.actuator("pan horn").trnid[0] == model.joint("pan pivot").id
    assert model.actuator("pan horn").gear[0] == sign
    data = mjcf.pose(model, {"pan horn": 20})
    assert np.degrees(data.joint("pan pivot").qpos[0]) == pytest.approx(20 * sign, abs=0.5)
    assert data.body("fixed:1").xpos == pytest.approx((0, 0, 0))
    assert data.body("head:1").xpos == pytest.approx(
        (-sign * 0.02 * np.sin(np.deg2rad(20)), 0.02 * np.cos(np.deg2rad(20)), 0), abs=0.0002
    )


@pytest.mark.parametrize("command", (-40, 0, 40))
def test_a_moving_case_reduction_drives_the_real_motor_joint_and_reads_the_bar_against_the_fixed_arm(
    tmp_path, monkeypatch, command
):
    """#978: a 10 mm crank on the moving case and a 25 mm fixed arm about the tilt axis, both square to a 40 mm bar at
    rest: the head turns 0.4 of the servo's turn, reversed, the loop closes under a head's weight on its light bar
    (MuJoCo's soft connect opens au (1 - d) tc^2, mjcf.LOOP_SOLIMP), and gates.loops reads the bar against the
    fixed arm (90 deg at rest), the angle the case sees, not against the line from the tilt axis to the crank's pin
    (atan(25 / 40) = 32 deg at rest), which no load of the bar turns about."""
    from model import gates, linkage

    mesh = tmp_path / "gimbal frame.stl"
    trimesh.creation.box((2, 2, 2)).export(mesh)
    p = np.array(neck.HEAD_AXES["tilt"][0])
    q = p + (0, 40, -15)
    a, b = q + (0, 0, -10), p + (0, 0, -25)
    frame = stages.align(*neck.HEAD_FRAME)
    parts = {
        name: stages.Part(str(mesh), frame @ stages.translate(point), (grams, "documented"), None)
        for name, point, grams in (
            ("fixed:1", p, 1),
            ("plate:1", p + (0, -30, 40), 750),  # a head's weight, hung in front of the axis
            ("servo:1", q, 55),
            ("lever:1", q, 1),
            ("bar:1", (a + b) / 2, 1.3),
        )
    }
    solve = linkage.four_bar(tuple(q), tuple(a), tuple(p), tuple(b), g.X)
    reaction = stages.Reaction(tuple(q), tuple(a), tuple(b), ["lever:1"], "bar:1", "fixed:1", solve)
    horn = stages.Horn(
        {"point": tuple(p), "axis": g.X},
        (-60, 60),
        "lever:1",
        [],
        [],
        frame,
        direct=stages.Direct("tilt pivot", ["plate:1", "servo:1", "lever:1"], -1, reaction),
    )
    doc = "mech-back-mechanical"
    stage = stages.Doc(doc, parts, {"tilt horn": horn})
    monkeypatch.setitem(stages.WEIGHED, doc, stage)
    assert solve(0.5)[0] - solve(-0.5)[0] == pytest.approx(0.4, abs=1e-3)
    posed = stages.pose(stage, "tilt horn", command)
    assert posed.joints["tilt pivot"] == pytest.approx(-solve(command)[0], abs=0.01)
    bar = posed.parts["bar:1"] @ np.linalg.inv(parts["bar:1"].matrix)
    assert (bar @ [*(frame @ [*b, 1])[:3], 1])[:3] == pytest.approx((frame @ [*b, 1])[:3])  # the anchor stays put
    spec = mjcf.spec(doc, collide=False)
    spec.modelfiledir = mjcf.BUILD
    model = spec.compile()
    assert model.actuator("tilt horn").trnid[0] == model.joint("tilt horn").id  # the actual offset motor shaft
    data = mjcf.pose(model, {"tilt horn": command})
    held = np.degrees(data.joint("tilt horn").qpos[0])  # the head's weight sags the servo inside its band
    assert held == pytest.approx(command, abs=mjcf.motor("tilt horn")["band_deg"])
    assert np.degrees(data.joint("tilt pivot").qpos[0]) == pytest.approx(-solve(held)[0], abs=0.5)
    assert max(mjcf.residuals(model, data).values()) < 0.05
    if command == 0:
        ((_, angle),) = gates.loops(model, data).values()
        assert angle == pytest.approx(90.0, abs=1.0)


@pytest.fixture(scope="module")
def report():
    return neck.report(HEAD)


@pytest.mark.parametrize("drive", ["jaw", "tilt"])
def test_every_drive_reaches_its_range_within_the_servos_travel_at_40_deg_or_better(report, drive):
    """#641: each bar meets its lever at a transmission angle of at least 40 deg over the whole range, and the servo
    turns no further than its travel to get there."""
    r = report[drive]
    assert r["transmission_deg"] >= neck.TRANSMISSION_DEG
    assert all(abs(s) <= neck.SERVO_DEG for s in r["servo_deg"])


def test_the_servo_angles_give_the_ranges_ends():
    for drive, (lo, hi) in neck.RANGES.items():
        for out in (lo, hi):
            assert neck.output(drive, neck.servo_for(drive, out)) == pytest.approx(out, abs=1e-3)


def test_a_bar_parallel_to_its_lever_meets_it_square_at_rest():
    """At rest the pan's horn and its lever lie parallel, the bar square to both: a transmission angle of 90 deg; the
    jaw's bar runs from the pin in the ramus' plate down to the mouth horn behind the yaw servo (#968), 81.9 deg."""
    for drive, expected in (("pan", 90.0), ("jaw", 81.9436)):
        assert neck.transmission(drive, 0.0) == pytest.approx(expected, abs=1e-4)


def test_the_tilt_servo_holds_the_heads_weight_through_a_reduction_of_2_to_3_at_rest(report):
    """#978: no balance spring; a reduction four-bar between the moving case and the fixed carrier turns the head
    2 to 3x slower than its servo, so the servo holds a third to a half of the head's turn. A head of 300 g 40 mm in front of
    the tilt axis turns itself face down with 300 g x 40 mm = 1.2 kgf.cm at rest: the servo holds 1.2 x the gain."""
    ahead = neck.report((300.0, (0.0, TILT_Y - 40.0, TILT_Z + 30.0)))["tilt"]
    assert 1 / 3 <= abs(ahead["gain"]) <= 1 / 2
    assert ahead["rest_kgf_cm"] == pytest.approx(1.2 * abs(ahead["gain"]), abs=2e-3)
    assert ahead["hold_kgf_cm"] < 1.2  # under the head's own turn at every pose of the range
    assert "spring" not in ahead
    assert report["tilt"]["rest_kgf_cm"] == pytest.approx(0.0, abs=1e-3)  # straight over the axis
    assert report["head"] == {"grams": 300.0, "above_tilt_mm": 40.0, "behind_tilt_mm": 0.0}


def test_each_flexing_span_bends_no_tighter_than_ten_lead_diameters(report):
    spans = report["spans"]
    assert spans["floor_mm"] == pytest.approx(10 * neck.LEAD_OD)
    assert min(spans["pan"]["bend_mm"], spans["tilt"]["bend_mm"]) >= spans["floor_mm"]


def test_the_pan_span_bends_in_an_s_and_the_tilt_span_runs_through_the_bores(report):
    """Pan: clamps 30 mm apart along z at 18 mm from the axis, the yoke's swung 45 deg: 36 sin 22.5 = 13.78 mm across,
    two arcs of (15^2 + 6.89^2) / 13.78 = 19.78 mm. Tilt (#1075): the leads leave the neck tube's bore for the nod
    plate's, 1.6 mm of play in each for their six (#1014), so they bend most with the face up 20 deg, and gently; with no play at all (a bore
    the bundle fills) the same path could not be made at 16 mm, so the bores stay WIRE_R wide."""
    assert report["spans"]["pan"]["bend_mm"] == pytest.approx(19.78, abs=0.01)
    assert report["spans"]["tilt"]["bend_mm"] == pytest.approx(neck.tilt_bend(-20.0), abs=0.01)
    assert 60 < neck.tilt_bend(-20.0) < neck.tilt_bend(-10.0)
    assert neck.TUBE[1] == neck.WIRE_R


def test_the_leads_leave_the_tubes_foot_in_a_bend_that_never_flexes(report):
    """#1075: under the neck tube's foot the leads turn flat onto the Torso's floor, 13.6 mm below: a 12 mm bend, 7.5
    lead diameters. Not the flexing spans' 10: the Torso is 24 mm high inside, and a tube 4 mm shorter would leave
    its socket too little of it (model/printed/test_neck.py). It never flexes, and stands over that bend's own
    floor, 3 diameters (docs/research/2026-11-02-literature-electrical.md 4)."""
    foot = report["spans"]["foot"]
    assert foot["bend_mm"] == pytest.approx(11.99, abs=0.01)
    assert foot["bend_mm"] >= 2 * foot["floor_mm"] == pytest.approx(2 * 3 * neck.LEAD_OD)


def test_the_neck_tube_stands_on_the_cervical_canals_line_from_its_socket_to_the_canals_top():
    """#1075, ADR 0030: the tube's axis is the path's long span, which the vertebrae's canals are fitted on
    (model/skeleton/fit.py canal_y), its top the canal's top; its foot stands over the Torso's lid, the neck's floor
    (#879), and its two cross screws lie inside the tube's length, the socket's under the Torso's top rib."""
    from model.skeleton import fit

    for s in (20.0, 60.0, neck.TUBE[2]):  # over C7's foot, where the fit's path starts
        x, y, z = neck.tube_at(s)
        assert x == 0 and y == pytest.approx(fit.canal_y(z))
    assert neck.tube_at(neck.TUBE[2]) == pytest.approx(neck.TUBE_TOP) and neck.TUBE_TOP[1:] == neck.CERVICAL_PATH[3]
    assert neck.MOUNT_Z[0] < neck.TUBE_FOOT[2]
    assert neck.tube_at(neck.TUBE_SCREWS[0])[2] + 2.75 < base.TORSO[2][1]  # its head, inside the ribcage
    assert all(3.0 < s < neck.TUBE[2] - 3.0 for s in neck.TUBE_SCREWS)


@pytest.mark.parametrize("doc", g.MECH)
def test_the_neck_and_the_gimbal_share_the_heads_frame_the_torsos_foot_on_z_0(doc):
    """geometry.MECH copies the Torso's depth (ADR 0011): the neck, the gimbal and the base are drawn in one frame, the
    head's, and the document stands the Torso's foot on z 0."""
    frames = g.MECH[doc]
    assert len({f for f in frames.values()}) == 1
    assert frames["neck"][0][2] == -base.TORSO[2][0]


@pytest.mark.parametrize("doc", g.MECH)
@pytest.mark.parametrize("drive,horn,pivot", [("pan", "pan horn", "pan pivot"), ("tilt", "tilt horn", "tilt pivot")])
def test_each_neck_servo_turns_the_head_with_the_gimbal_on_it(doc, drive, horn, pivot):
    """#642: the neck moves in the model. Its servo at the angle servo_for gives turns the head its range's end about its
    pivot, and every part of the eye gimbal turns with the head mount, rigidly."""
    stage = stages.STAGES[doc]
    end = neck.RANGES[drive][1]
    pose = stages.pose(stage, horn, neck.servo_for(drive, end))
    assert pose.joints[pivot] == pytest.approx(end, abs=0.01)
    mats = pose.parts
    carry = mats["head mount:1"] @ np.linalg.inv(stage.parts["head mount:1"].matrix)
    for name in stages.eyes_sub().parts:
        assert np.allclose(mats[name], carry @ stage.parts[name].matrix)
    assert not np.allclose(carry, np.eye(4))


def test_the_head_is_the_parts_the_tilt_turns():
    parts = stages.neck_sub().parts | stages.jaw_sub().parts
    assert set(neck.HEAD) <= set(parts)
    assert {f"{label} servo:1" for label in neck.drives()} <= set(parts)
