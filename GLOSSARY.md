# noggin

An animatronic eye mech on a desk that reacts when Claude Code finishes a response or needs attention. This glossary covers the physical mech, the board program, and the Mac-side process that connects them.

## Language

### Hardware

**Mech**:
The physical animatronic, our own design (#51), being designed and not built yet: two linked eyes with an upper and a
lower lid each, the pan-and-tilt neck and the mouth, seven servos on two Cores, a Skeleton that wears a Skin. There is
one Mech: the project begins at its Stage 1 (docs/adr/0024).
_Avoid_: robot, head, beast, eye mech, next Mech, today's Mech, Mech 2, new Mech

**Skeleton**:
The Mech's structural parts, the same under every Skin: the eye gimbal, the jaw, the neck, the Torso and the
electronics mount, in PETG. A Theme category: its Shape realistic, every part drawn as Bones, or mechanical, every
part in boxes and cylinders; its Palette anatomical, robot or black (docs/adr/0022).
_Avoid_: frame, chassis, core

**Bone**:
A Skeleton link between two joints drawn organic: thick at the joints, waisted mid-span, rounded in section, its
joints kept exact. Each Skeleton part is drawn both as Bones and mechanical, the same interfaces in both, its Bones
carved from its mechanical part, so they differ only in look (docs/adr/0020).
_Avoid_: strut, organic bar

**Test stand**:
The box the Mech's eye block stands on in Stage 1, screwed under the gimbal frame where the head mount goes later,
the eyes Core against its back; not part of the whole Mech.
_Avoid_: base, desk stand, jig

**Torso**:
The Mech's base, inside Morty's shirt: a ribcage of primitives on a floor plate, its foot, the plane his Skin is
cut at; its lid lies over a storey on the foot that holds the pack, the switch board and the power-path board, and
nothing else (#858, #879); the neck socket stands on the lid, the neck tube rising from it to the head, the neck
cable up inside it.
_Avoid_: base plate, body, stand

**Head variant**:
One way to place the Mech's boards in its head, under the Skin, ranked against any others. Cansin picked Back, and
it is the one variant today; since #858 the Cores and
the hub ride the head in the realistic skull's cranium, the pack, the switch board and the power-path board lie low
in the Torso.
_Avoid_: Base candidate (the two it replaced, #642), option, layout

**Eye gimbal**:
The Skeleton's linked eyes: each eyeball core turns up/down inside a yoke that turns left/right, one servo turns both
yokes through a tie-bar, one turns both cores through push-rods, and each eye's upper and lower lid turn against each
other about the up/down axis on that eye's own servo, between the eyes: the upper lid through the lid bar, the lower
through a link off it. The eyeball caps (Shells) sit on the cores, an eye liner inside each.
_Avoid_: eye mech, eye frame, linked eyes (as a part name)

**Eye liner**:
The white part fixed to the gimbal frame inside each eyeball cap: it stands still while the cap turns, so an eye
opening shows white, not the dark inside the head, where a turned cap has left it. An eye white like the cap, and no
Shell: it never comes off with a Skin.
_Avoid_: bowl, backdrop, inner cap, sclera

**Shell**:
One printed piece of a Skin, in PLA, held on the Skeleton by magnets: a piece of its Character's Sculpt, cut along the
Skin's seams and Motion regions, its wall grown inward from the Sculpt's surface (docs/adr/0027). None is drawn by
hand: the eyeball caps are the mechanism's own, and the eye whites; Morty's are his hair (in two pieces, its crown and
its back), his face, each brow (its
ridge, in the hair's filament, laid on the face and glued there), his chin (under the mouth line, on the jaw), his mouth (in the hair's filament, glued in the chin: the flange behind
the chin's seam along the mouth line and its lining over the jaw, which the open mouth shows) and his shirt (under
the collar, the whole fixed body, in a front and a back half). Each has its Seats.
_Avoid_: cover, cosmetic

**Seat**:
Where a Shell sits on what carries it, the same for every Skin: a magnet pair that holds it on and three balls in
V-grooves that take the shear. The skull's calvaria sits on its skull on Seats too.
_Avoid_: mount, socket, pad

**Skin**:
Every Shell of one Character, pulled off and pressed on together to swap Characters: its outside is the Character's
Sculpt, its silhouette exactly (docs/adr/0027). A Theme category: its Shape morty, or none: the Skeleton bare, its
full bones on; its Palette morty or default. *Upcoming (#913): Bart returns when he has a sculpt to be cut from.*
*Upcoming (#917): Cansin returns when he has a sculpt to be cut from.*
_Avoid_: shell set, character shells, kit, costume

**Sculpt**:
A Character's whole figure as its author sculpted it, a mesh adopted under its own licence (Morty's: `model/morty`).
Its surface is the outside of that Character's Skin, and every limit on bone and mechanism is measured from it. Not a
bone's Sculpt key, the hand edits over its Warp.
_Avoid_: reference (what Morty's was while it stayed local), donor mesh, hull

**Motion region**:
A part of a Skin that moves as one with the Skeleton part that carries it: the head, the jaw, each eye, each lid; the
neck, whose skin rides the head down to the collar, round neck bones that stand still (docs/adr/0030); the shoulders
and torso carried by nothing, fixed whatever the head does. The Morty reference and the Shells share the same regions.
_Avoid_: band, section (a Colour group's), zone

**Character**:
Who the Mech looks like, Morty today: its Skin and its gaze speed, picked in the noggin service's settings.
_Avoid_: persona, theme

**Theme**:
A Shape and a Palette for each Theme category, today the Skeleton and the Skin, which together choose the Mech's
look in the Model, the Web viewer and every picture; the Default build unless another Preset is picked
(docs/adr/0022).
_Avoid_: look (Blender's style B is the look), style

**Shape**:
The form one Theme category's parts are drawn in: the Skeleton's realistic or mechanical, a Skin's morty or none.
Blender draws each Shape; any Palette of its category paints it.
_Avoid_: style, model (the Model is the digital Mech)

**Palette**:
The filament each Colour group of one Theme category prints in: the Skeleton's anatomical, robot or black, a Skin's
morty or default (Milky Pink, Apricot, Pure White and Absolute Black PLA Pure).
_Avoid_: colour scheme, theme (for one category's colours)

**Preset**:
A named Theme, what the site's Theme bar picks: the Default build or Morty (realistic, anatomical, morty, morty).
_Avoid_: theme (for the named set), skin (for the whole look)

**Default build**:
The first Preset, the look every picture, viewer and page opens on until another is picked: the mechanical Skeleton in
black, with no Skin, the default Skin palette (mechanical, black, none, default).
_Avoid_: Cansin's build, default look, default theme

**Colour group**:
The parts of one Theme category printed in one filament: the Skeleton's Bones, Joints, Linkages and Mounts, a Skin's
face, hair, pupils, clothes, eye whites and accessories; each Palette names its filament per group, so any Palette
paints any Shape of its category.
_Avoid_: spool, colour (for the group)

**Face**:
A Skin's flesh-coloured Colour group: the head under the hair, the ears and the nose.
_Avoid_: skin (for the colour), flesh

**Core**:
The controller board (ESP32-C3 running MicroPython) that drives the servos; the noggin service reaches it over its Link.
_Avoid_: board, receiver, controller, ESP

**Shield**:
The expansion board the Core sits on; carries the servo ports and the power input; one per Core.
_Avoid_: receiver, receiver shield, product codes

**Hub**:
The USB-C hub in the Mech's head (#858): its upstream is the USB-C port's, up the neck cable (#1014), and it feeds
both Cores data and power, so a laptop cable flashes and commands both directly.
_Avoid_: splitter, dock

**Power-path board**:
The board in the Torso that charges the pack from the USB-C port and feeds the Shields through the switch board,
switching over between the two seamlessly (#858), so the pack charges with the Mech switched off.
_Avoid_: charger, UPS (for the board)

**Neck tube**:
The one bought aluminium tube the Mech's neck stands on, up the cervical canal from the neck socket on the Torso's
floor to the cervical carrier under the head; cut and drilled by the builder (docs/adr/0031).
_Avoid_: post, spine, rail (the printed rails it replaced), rod

**Neck cable**:
The one cable up the Mech's neck from the Torso to the head, through the neck tube's bore: the USB-C port's USB lead
up to the hub (#1014) and the pack's supply up to the Shields (#858); the pan's range limits its twist, no slip ring.
_Avoid_: link (the Link is the noggin service's), lead (a servo's or the pack's)

**USB-C port**:
The Mech's one USB-C socket, low on the Torso's back behind its opening in his shirt (#1014): a laptop's or a
charger's cable plugs in there; its VBUS charges the pack through the power-path board, and its USB lead runs up the
neck cable to the hub.
_Avoid_: the head's port (it moved to the base)

**Pack cut**:
The battery pack's protection switching the pack off under a load it can no longer carry (near empty), so every Core
and servo goes dark at once. The noggin service knows one by both Cores restarting together without a reboot it sent;
the cure is to charge the pack.
_Avoid_: brownout (the Core's own reset, which a pack cut comes before), power loss, crash

**Servo**:
One of the seven actuators, named by what it moves: yaw (both eyes left and right), pitch (both eyes up and down), left
lid, right lid (eyes Core); tilt, mouth, pan (neck Core).
_Avoid_: channel, PWM, actuator, motor

**Link**:
The connection between the noggin service and one Core: Wi-Fi (UDP datagrams, found by the Core's beacon) first, the USB serial port as fallback. See docs/adr/0005.
_Avoid_: serial, REPL, cable, connection, relay

**Mech stand-in**:
The Core's own program on its MicroPython's unix port, with small machine, network and socket stubs, beside the real noggin service: CI's stand-in for the Mech in the Link's live checks (mech/, `just mech`).
_Avoid_: emulator, simulator, fake Core

### Motion

**Pose**:
The angle of every servo at one instant.
_Avoid_: position, frame, state

**Start budget**:
How many servos one Core lets jump at full speed at once (two): a jump draws stall current until the servo arrives, so any further jump waits for one to finish.
_Avoid_: stall budget, current limit, power budget

**Gesture**:
A named, timed sequence of poses the Core plays to completion, such as eureka or attention.
_Avoid_: animation, routine, effect, cue, sequence

**Eureka**:
The gesture for "Claude just thought of something great": played when Claude Code finishes a response.

**Attention**:
The gesture for "Claude needs you": played when Claude Code is waiting on the user.

**Bored**:
The gesture for "you walked away": played when Claude Code has been waiting on the user for a while.

**Wince**:
The gesture for "something went wrong": played when a Claude Code turn fails with an error.

**Thinking**:
The background state while any session is mid-turn: half lids, slow eye drifts, occasional blinks. Not a gesture; gestures interrupt it.
_Avoid_: working, busy, idle animation

**Rest**:
The state when no session is mid-turn and no gesture is playing: lids at their rest level, eyes centred, servos holding, the mech still but for an occasional blink (one every few seconds: a face held still reads as lifeless).
_Avoid_: idle, sleep, neutral, home

**Intensity**:
How big a gesture plays, 1 to 3. For eureka it follows the Tier of the turn that ended.

**Tier**:
The size class of a turn by how long Claude worked on it: small under 20 s, normal up to 3 min, big beyond.
_Avoid_: length, level, duration class

### Control

**Trigger**:
A request for a gesture arriving at the noggin service, normally from a Claude Code hook.
_Avoid_: hook, event, signal, poke

**Noggin service**:
The always-running Mac process that owns the Link and turns Triggers into gesture commands for the Core. Just "noggin" in commands.
_Avoid_: daemon, server, agent, bridge, puppeteer

**Busy**:
The noggin service's state while a gesture is playing; any Trigger arriving while Busy is dropped.
_Avoid_: cooldown, debounce, lock

**Turn**:
One session's work from the user's prompt to Claude's answer, timed by the noggin service to pick a Tier.
_Avoid_: request, response, round

**Mute**:
The noggin service setting that drops every Trigger until switched back on.
_Avoid_: pause, disable, sleep mode

**Program**:
The MicroPython files on the Core's filesystem. The stock program is the vendor's remote-control app; the eye program is ours and replaces it.
_Avoid_: firmware, app, code, sketch

**Firmware**:
The MicroPython image flashed into the Core by the vendor's tools. Never modified by this project.
_Avoid_: program, image, OS

### Model

**Model**:
The Mech as code: our CadQuery parts (model/printed) and hardware Envelopes (model/envelopes.py), placed into
documents by model/stages.py; MuJoCo simulates them from one MJCF per document (model/mjcf.py, docs/adr/0007), and
Blender renders the pictures from MuJoCo's Trajectories.
_Avoid_: twin, digital twin, CAD, simulation

**Stage**:
A cumulative build state of the Mech, each complete on the desk: Stage 1 the eye block on its Test stand with the eyes
Core, Stage 2 the eye block on the Torso's neck under the head mount with the boards and the neck Core, Stage 3 Stage 2
with the jaw (the whole Mech); each in every Skeleton. The build guides go Stage by Stage.
_Avoid_: part, module, phase, top assembly

**Web viewer**:
The page that shows a document of the Mech in 3D from Blender's glTF, turned by the reader (and zoomed on its own
page, docs/adr/0008): the Mech Stage by Stage, playing the Hero (Rest where there is none) or a gesture, whole or
exploded. The Mech's one motion: pictures are stills. A page embeds it at most once (#1163) and links the /viewer
page for every other use, each opening on its own Stage, gesture, Explode level, view, part and Preset.
_Avoid_: twin viewer, web app, demo

**Site**:
The project's public web site, built by Astro Starlight from the repo's Markdown where it stands (the `site/` package,
docs/adr/0013): a landing page at its root, the build guide, how to use the Mech, the Model and the reference docs
(docs/adr/0009), each page marking what an open issue will change (docs/adr/0024). The README is for contributors
and stays on GitHub.
_Avoid_: docs site, homepage, Pages (the host)

**Numbers from the code**:
The values a doc shows that the code owns (the behaviour table, the wiring, the picture sizes and colours): `macros.py` derives them, and the Site puts each where the doc's hidden `<!--{{ name }}-->` marker
stands; GitHub shows a link to the Site's table instead (docs/adr/0009, 0013).
_Avoid_: generated docs

**Release**:
One version of the whole repo, noggin vX.Y.Z: the Core program, the noggin service, the Model and the Site together,
tagged vX.Y.Z on main, its notes on its GitHub release (docs/adr/0010, 0017).
_Avoid_: build, drop, version of one part

**Docs version**:
A Release's own copy of the Site's docs, once at /noggin/vX.Y/; retired (docs/adr/0021). The Site has one set of docs,
main's, labelled with the newest Release's tag, and an old version's URL lands on the same page there.
_Avoid_: docs snapshot, archived docs

**Bot App**:
The repo's own GitHub App, which the workflows act as when they open a PR or tag a Release, so its
checks, review or Release Assets run as they would for a person's (docs/adr/0010, 0017).
_Avoid_: release App, bot token

**Hero**:
The Mech's showcase loop: talking, glancing aside and nodding. The web viewer's default, round and round, on a Stage
with the neck (Rest on Stage 1); a gesture picked plays once, then the Hero goes on, and an embedded viewer opened on
a gesture repeats that gesture instead (#889).
_Avoid_: banner, idle loop, Tour (retired), demo, autoplay

**Sub-assembly**:
An ownership unit that owns its parts exactly once (the Mech's eyes, neck, jaw, base and Test stand) and is placed into a document at a frame (model/stages.py).

**Assembly direction**:
The way a part slides off what holds it: a servo or Horn along its shaft, a part on a Pivot along the Pivot's axis, a
board off its carrier's face, the pack up off its floor; Explode's Parts level moves each part out along it.
_Avoid_: explode vector, pull direction

**Envelope**:
Our simple CadQuery stand-in for a piece of bought hardware (servo, Horn, Shield, Core, switch board, battery): its interfaces at the STEP's numbers, its body a few boxes and plates (model/envelopes.py).
_Avoid_: proxy, dummy, placeholder

**Skeleton scene**:
The committed Blender scene that is the realistic Skeleton's bones' one source: the bones, their Landmarks and Warp, a
Finish for each, and the Scene Mech they are fitted round (docs/adr/0025).
_Avoid_: skeleton.blend (the file), the prototype, the bust file

**Review file**:
Cansin's one local Blender file of the Mech (`just review`, model/review): the Skeleton scene fitted to the Stage 3
document, in Assembled (Mech, Skeleton, Skin and Morty layers, a looping motion), Exploded and Print bed scenes: the
Skin layer is the Shells cut from the Sculpt and the eyeball caps, whether or not a document wears them yet; the Morty
layer is the private reference, out of view among the hidden helpers, where the motion checks read it. Never committed
or published.
_Avoid_: the Desktop file, the preview

**Latest file**:
Cansin's second local Blender file (`just latest`, model/latest): one rest-pose scene with each layer (Mechanism,
Skeleton, Skin Shells) from its candidate, the newest pushed open PR whose changes touch that layer and whose head
contains main's newest commit touching it, else main, labelled with where it came from, its gate status and the PRs
passed over for lacking main's commit; the Skin Shells are the candidate's own cut of the Sculpt. Never committed or
published.
_Avoid_: the dashboard, the overview, the status file

**Scene Mech**:
The light copy of the Stage 3 Mech saved in the Skeleton scene, so it opens fitted; CI deletes it and fits the bones
to the Mech it just built.
_Avoid_: stand-in (the Mech stand-in is the Link's), placeholder, decimated Mech

**Warp**:
The deformation that carries the bones from their anatomy onto the Mech: each region (skull, mandible, neck) resized
uniformly and placed, the skull and the mandible then by one smooth field each within the local length budget, held as
a shape key under the hand edits (model/skeleton/fit.py).
_Avoid_: morph, fit, deform

**Landmark**:
A point on a bone's anatomy (an orbit, a condyle, the menton) that the Warp carries to its target on the Mech (an eye's
centre, the jaw's hinge, the head's box), the target derived from the Mech's own numbers.
_Avoid_: control point, pin

**Finish**:
What turns a bone as authored into one that prints round the Mech: shelled, carved clear of every part that moves
against it, crumbs dropped, remeshed; live in the Skeleton scene, run at export.
_Avoid_: carve (one of its steps), post-process, bake

**Horn**:
The printed arm on a servo spline; the driven link of every chain.
_Avoid_: arm, lever

**Bar**:
A rigid link between two Pivots: tie-bar, pitch bar, lid bar, pan bar, tilt bar, jaw bar, and the push-rods and lid
links.
_Avoid_: rod, linkage

**Crank**:
The lever on a turning part that a Bar drives: the yaw yoke's, each upper lid's.

**Printed part**:
A part we print, by our name (model/printed); the Skeleton's:
- gimbal frame: the eye block's plate, carrying the eyes' pivots and the four eye servos;
- yaw yoke: one per eye, turning left and right in the frame; tie-bar: joins both yokes to the yaw Horn;
- eyeball core: turns up and down in its yoke, its eyeball cap (a Shell) on it, a pupil glued in the cap; eye liner: the Eye liner, one per
  eye, on the gimbal frame;
- bail, push-rod, pitch bar: turn both cores up and down from the pitch Horn;
- upper lid, lower lid: an eye's two lids; lid bar: the upper lid's Bar from its lid Horn; lid link: the lower lid's,
  from the same Horn's inner hole;
- test stand: the Test stand;
- torso: the Torso; torso lid: its lid, the neck's floor; neck socket: bolted on the lid, holding the Neck tube's foot;
  cervical carrier: fixed on the Neck tube's top, the nod plate's trunnions and the tilt's reaction anchor on it;
- cranium tray: on the gimbal frame's plate, up into the realistic skull's cranium, both Cores lying on it and the hub
  on its riser at the back of the skull base;
- head mount: turns on the yoke's cheeks for tilt, the gimbal frame on it; tilt bar: the tilt Horn to the head mount;
- jaw: turns on the gimbal frame's lugs at the realistic skull's condyles; jaw bar: the jaw Horn to the jaw.
- skull, mandible, atlas, axis: the realistic Skeleton's own bones, adapted from others' meshes under their
  licences (docs/adr/0023): the skull on the gimbal frame, the mandible on the jaw, the atlas and axis round the
  post on the pan yoke; the mechanical Skeleton has none. Calvaria: the skull's cap, cut off it along a level seam
  over the eyes and lifted off to reach the head's mechanism, sitting on three Seats on the skull.
  Worn skull, worn calvaria, worn mandible: those bones carved
  round a Skin's Shells too (the eyeball caps alone, while they are the only Shells a document wears), printed to wear a Skin; bare,
  the Skeleton shows the full ones.
_Avoid_: the designer's file names, version suffixes, earlier part names (git history)

**Coupon**:
A test piece we print to find a fit on our printer and filament before a Printed part relies on it, such as the
clearance coupon's pins and magnet pockets; not part of the Mech.
_Avoid_: test part, calibration print, sample

**Take**:
One filmed run of a servo through the servo test's moves at one known load, and the record made of it: when each
command was written and where the marked Horn was at each frame. The servo's values in the Model are fitted to Takes.
_Avoid_: clip, recording, trial, run

**Pivot**:
A revolute axis between two parts; in the Model, a MuJoCo joint (model/mjcf.py) and a joint of the four-bar
kinematics that pose a horn angle without simulating (model/linkage.py).
_Avoid_: hinge, axle

**Singularity margin**:
How far a four-bar is from its toggle over its Horn's range: the smallest singular value of the loop's constraint
Jacobian over its free Pivots, in mm of pin per radian; zero at the toggle, where a Bar and its lever line up.
_Avoid_: dead point margin, condition number

**Port**:
A named point on a connector where a cable plugs in.
_Avoid_: socket, header

**Flexing span**:
The stretch of the Mech's leads that crosses a moving Pivot (pan or tilt), clamped at its two ends only and bent
no tighter than ten times the thickest lead's diameter.
_Avoid_: service loop, cable loop, slack

**Trajectory**:
One Gesture, Rest or the Hero on one document as MuJoCo plays its servo commands through the servos' own dynamics:
every part's place in the world per 100 ms frame (model/trajectories.py, baked to model/build/trajectories). The one
source of motion every picture and the web viewer's GLBs render from (#150, #182).
_Avoid_: animation, recording, track, trace (the trace is the commands it plays)
