# The USB-C port in the base: the hub, a sink receptacle board, the plug, the wire (#1014)

Researched 2026-11-29. Purpose: the Mech's one external USB-C port moves from the head's hub to the Torso, about
30 cm of wire away, up the 8 mm bore of the neck tube and through the tilt and pan joints. Facts for that move: the
hub board's geometry and pads, a USB-C sink receptacle board to sit behind a 13 x 7 mm opening, what the USB
specifications say about the plug, the opening and the wire, and a thin wire's outside diameter. Facts and
arithmetic only; no design decision. [I] marks inference.

Sources:

- [HUB] Adafruit CH334F Mini 4-Port USB Hub Breakout, product 5997: <https://www.adafruit.com/product/5997>; its
  design files, Eagle board and schematic, `Adafruit CH334F Mini 4-Port USB Hub Breakout.brd`/`.sch` in
  <https://github.com/adafruit/Adafruit-CH334F-Breakout-PCB> (last push 2024-08-12); its guide's pinout page:
  <https://learn.adafruit.com/adafruit-ch334f-mini-4-port-usb-hub-breakout/pinouts>.
- [4090] Adafruit USB Type C Breakout Board - Downstream Connection, product 4090:
  <https://www.adafruit.com/product/4090>; design files `Adafruit USB Type C Downstream Breakout rev B.brd`/`.sch`
  in <https://github.com/adafruit/Adafruit-USB-C-Downstream-Breakout> (last push 2020-05-11).
- [6050] Adafruit Sunken USB Type C Breakout Board - Downstream Connection, product 6050:
  <https://www.adafruit.com/product/6050>; design files in
  <https://github.com/adafruit/Adafruit-Sunken-USB-Type-C-Breakout-PCB>.
- [HRO] Korean Hroparts Elec TYPE-C-31-M-12 drawing (16-pin USB 2.0 Type-C receptacle, SMT, right angle), via LCSC
  part C165948: <https://www.lcsc.com/product-detail/C165948.html>, drawing
  <https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf?productCode=C165948>.
- [USB2] Universal Serial Bus Specification Revision 2.0, from usb.org's current bundle
  <https://www.usb.org/sites/default/files/usb_20_20250603.zip> (file `usb_20.pdf`), linked from
  <https://www.usb.org/document-library/usb-20-specification>.
- [TC] USB Type-C Cable and Connector Specification Release 2.5, March 2026, from
  <https://www.usb.org/sites/default/files/USB%20Type-C%202.5%20Release%20202603.zip>. Its connector drawings are
  embedded raster images at 150 ppi; figures read from them are flagged where a digit was hard to read.
- [ALPHA] Alpha Wire hook-up wire catalogue pages 377-383 (no edition printed), as Farnell serves it:
  <https://www.farnell.com/datasheets/4381101.pdf>; and Alpha Wire's own product page for 422807:
  <https://www.alphawire.com/products/wire/hook-up-wire/premium/422807?device=pdf>.
- [ADA30] Adafruit Silicone Cover Stranded-Core Wire 30 AWG, product 2051: <https://www.adafruit.com/product/2051>;
  and the 4-wire silicone ribbon, product 3889: <https://www.adafruit.com/product/3889>.

Board coordinates below are the Eagle files' own: millimetres, origin at the board's lower-left corner, the USB-C
receptacle at the top edge, seen from the component side. They were read from the `.brd` XML (layer 20 for the
outline, element and pad positions, signal names), not measured off a picture.

## 1. The hub, Adafruit 5997

Outline and holes ([HUB] `.brd`):

- Board outline 20.32 x 30.48 mm (0.8 x 1.2 in), four corners rounded R 2.54.
- Four plated mounting holes, 2.5 mm drill, at (2.54, 2.54), (17.78, 2.54), (2.54, 27.94), (17.78, 27.94): a
  15.24 x 25.40 mm rectangle, each 2.54 mm in from both edges.
- The store gives 31.6 x 20.4 x 4.8 mm and 2.9 g ([HUB] product page). The 31.6 is the board plus the receptacle's
  overhang (next list); the 4.8 is the receptacle's 3.26 mm ([HRO]) on a board of about 1.6 mm [I: the board files do
  not state the thickness].

The upstream USB-C receptacle (part X1, [HUB] `.brd`):

- At the top edge, centred on x = 10.16. Its shell spans x 5.69 to 14.63 (8.94 wide) and runs from y 24.27 back to
  31.62 in front, 7.35 long, so its mouth overhangs the top edge (y 30.48) by 1.14 mm.
- The part is the Hroparts TYPE-C-31-M-12: the Adafruit library's USB_C device on this package carries the LCSC
  number C165948 ([HUB] `.sch`), which LCSC lists as that part ([HRO]). Its geometry is in section 2.
- Its CC pins each have a 5.1 kΩ resistor to GND (R1 on A5/CC1, R2 on B5/CC2), so the hub's own socket is a sink.
  D+ (A6, B6) and D− (A7, B7) go to the nets DPH and DMH. VBUS (A4B9, B4A9) is the net "5.0V" ([HUB] `.brd`).

The upstream on header holes, "USBHOST" ([HUB] `.brd`; guide: "You can use these pins instead of the USB C port for
the USB host connection"):

- Part JP5, four plated holes, 1.0 mm drill, 2.54 mm pitch, in one row at y = 2.54 along the bottom edge (the edge
  opposite the USB-C): GND x 6.35, D− x 8.89, D+ x 11.43, 5V x 13.97. Silkscreen "USBHOST" on top and "Host Port"
  on the back.
- D+ and D− there are the same nets (DPH, DMH) as the USB-C's data pins: the header and the socket are one port, in
  parallel.
- The header's 5V is not the socket's VBUS. The socket's VBUS (net 5.0V) runs through a polyfuse, PTC2, value
  "5V/2A" in an 0805 case, to the net VBUS; the header's 5V, all four downstream 5V pins and the four 100 µF
  bulk capacitors are on that far side. The CH334F's own 5 V pin (QFN pin 19) is on the 5.0V side. So power fed in
  at the header reaches the downstream ports without passing the polyfuse, and reaches the chip back through it
  [I: read from the netlist; the guide does not mention the polyfuse].

Downstream ports ([HUB] `.brd`, guide):

- No sockets: four 4-hole rows, 1.0 mm drill, 2.54 mm pitch, two down each long edge. Left edge x = 2.54, right
  edge x = 17.78. Upper pair 5V y 24.13, D+ 21.59, D− 19.05, GND 16.51; lower pair 5V 13.97, D+ 11.43, D− 8.89,
  GND 6.35.
- By the chip's nets and the top silkscreen: left upper PORT1, right upper PORT2, left lower PORT3, right lower
  PORT4. The guide: "Each port exposes 5V ... D+, D-, and GND", meant for soldered wires or Adafruit's simple USB
  breakout cables ([HUB] README).
- Each port and the host port has a green LED; cutting the "LEDs" jumper on the back disables them (guide).

Licence: the repository's README says "Creative Commons Attribution/Share-Alike, all text above must be included in
any redistribution", and `license.txt` is CC BY-SA 3.0 Unported ([HUB] repo). GitHub's licence detector reports
NOASSERTION.

## 2. A USB-C sink receptacle board: Adafruit 4090

Status: in stock, $2.95 ([4090] product page). Store size 20.4 x 14.2 x 5.0 mm, 1.3 g.

Outline, receptacle and holes ([4090] rev B `.brd`):

- Board outline 20.32 x 13.97 mm, corners R 2.54.
- The receptacle at the top edge, centred on x = 10.16, shell x 5.69 to 14.63 (8.94 wide), from y 6.62 to 13.97
  (7.35 long). Its front is on the board edge: no overhang in the board file. The store's 14.2 mm depth is 0.23 mm
  more than the board; the files do not explain the difference [I: rounding or tolerance].
- Two plated mounting holes, 2.5 mm drill, at (2.54, 11.43) and (17.78, 11.43): 15.24 mm apart, 2.54 mm behind
  the mouth edge, one each side of the receptacle (the shell's side is 3.15 mm from each hole's centre).
- The receptacle's package is the same Adafruit USB_C package as on the hub (USB_C_CUSB31-CFM2AX-01-X). This
  schematic carries no part number; that it is also the Hroparts TYPE-C-31-M-12 is [I] from the shared package.

Pads: one 8-hole row, 1.0 mm drill, 2.54 mm pitch, at y = 2.54 along the bottom edge (part JP1, silkscreened):

| x (mm) | 19.05 | 16.51 | 13.97 | 11.43 | 8.89 | 6.35 | 3.81 | 1.27 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pin | GND | VBUS | SBU2 | CC1 | D− | D+ | SBU1 | CC2 |

CC resistors: two 5.1 kΩ 0603 resistors, R2 from CC1 to GND and R1 from CC2 to GND ([4090] `.brd`), one on each CC
pin. The product page and README say "The two 5.1K resistors on the CC1 pins"; the board has one on each, which is
what a sink needs. 5.1 kΩ to GND is the Type-C sink termination Rd ([TC] Table 4-28: 5.1 kΩ ± 20 % or ± 10 %).

Current: the product page says the resistors "indicate to the upstream port to provide 5V and up to 1.5A". In
[TC] the current a 5 V source offers is set by the source's own pull-up (Default USB Power, 1.5 A or 3.0 A, Table 2-1
in section 2.4); the sink's Rd only asks for VBUS. A sink with 10 % resistors can read which one it got ([TC] Table
4-28, "Can detect power capability? Yes"); 1.5 A is not a rating of this board [I]. The receptacle is rated 5 A and
20 V ([HRO] note 4-1).

The receptacle itself ([HRO] drawing, TYPE-C-31-M-12):

- Body 8.94 wide, 7.35 long; 3.26 mm above the board top, tails 1.01 below; mouth opening 8.34 (+0.06/−0.02)
  x 2.56 ± 0.04.
- The front through-hole tabs sit 2.60 mm behind the shell front. That matches both Adafruit footprints (front tab
  centre 2.60 behind the shell outline's front), so the Eagle outline's front is the shell's front.
- The maker's recommended layout puts the board edge 5.79 mm in front of the SMT pad row's rear edge. In the
  Adafruit footprint that leaves the shell 2.14 mm beyond the board edge [arithmetic from the footprint]. The hub
  moves the edge 1.00 mm forward (1.14 overhang), the 4090 2.14 mm forward (flush).
- Insertion force 0.5 to 2.0 kgf, removal 0.8 to 2.0 kgf, 10 000 cycles, −30 to +80 °C; contacts copper alloy,
  housing UL94 V-0.

Licence: the repository holds both `LICENSE`, MIT ("Copyright (c) 2019 Adafruit Industries"), and `license.txt`,
CC BY-SA 3.0 Unported; the README says "Creative Commons Attribution/Share-Alike". GitHub's detector reports MIT.
Conflict kept as found: both files are Adafruit's, in the same repository.

Alternative, same maker: the Sunken breakout, 6050, in stock, $2.95, store size 20.4 x 14.7 x 3.3 mm ([6050]
product page). Its board is the 4090's outline, 20.32 x 13.97, with a 9.14 x 6.10 mm notch (x 5.588 to 14.732, y
7.874 to 13.97) the receptacle straddles; its shell runs to y 14.526, 0.56 mm beyond the edge. Same 8-hole row,
same pin order, same two 5.1 kΩ resistors (CC1, CC2 to GND). Two 2.5 mm holes at (2.29, 10.41) and (18.03, 10.41),
15.75 apart ([6050] `.brd`). Its mid-mount receptacle has no part number in the files, so its height above and
below the board is not known beyond the store's 3.3 mm total. Licence CC BY-SA 3.0 (README, `license.txt`). Other
makers' USB-C breakouts were not checked.

## 3. The plug, and how far the mouth may sit behind the outer surface ([TC])

- Straight plug overmold, maximum size: 12.85 x 7.0 mm ([TC] Figure 3-3, Section A-A "12.85 MAX." and Section C-C
  "7.0 MAX."). The 12.85 is read from the raster at 150 ppi, where an 8 and a 3 look alike; Figure 3-81's
  recommended side-by-side spacing of 13.35 and stacked spacing of 7.50 are each exactly these plus 0.5, which
  supports 12.85 [I].
- Plug length in front of the overmold: 6.65 ± 0.10 mm from the overmold's face to the plug's tip ([TC] Figure 3-3,
  Section C-C). Exposed shell at least 6.51 mm (Figure 3-3, page 53). The plug shell itself: 8.25 ± 0.03 wide
  (Section A-A), 2.40 ± 0.03 high (Section C-C).
- Right-angle plugs: overmold no more than 6.4 mm past the plug's centreline on the horizontal type, 3.5 mm on the
  vertical, body (30) mm max ([TC] Figure 3-4).
- The receptacle's shell is 6.20 ± 0.20 mm long from Datum A, the face the plug's tip meets, and "at the system
  level should be implemented such that the USB Type-C receptacle connector mounted in the associated system
  hardware has an effective shell length equal to 6.20 ± 0.20 mm" ([TC] 3.2.1, Figure 3-1 note 7; Figure 3-1 Section
  A-A). If the shell is shortened, the lead-in from tongue to plug entry should be at least 1.5 mm (note 8).
- Recess: the spec gives no recess figure. Its informative section 3.10.3, Figure 3-82 "Recommended Minimum Plug
  Overmold Clearance", draws the fully seated plug with its overmold face at least 0.05 mm clear of the product's
  exterior surface, and the opening at least 0.05 mm clear of the overmold on each side. Figure 3-83 draws the
  overmold face (6.65) from Datum A.
- From those [arithmetic, I]: a fully seated plug puts its overmold face 6.55 to 6.75 mm in front of Datum A. With
  0.05 clearance the outer surface may stand at most 6.50 mm in front of Datum A for every compliant plug, which
  is 0.30 mm in front of a nominal 6.20 shell front (0.10 to 0.50 across the shell's tolerance). So the mouth may sit
  about 0.3 mm behind the outer surface, unless the opening lets the overmold in.
- To let the overmold in, the opening must be at least 12.95 x 7.10 mm by Figure 3-82's clearances [arithmetic]. A
  13 x 7 opening passes the width and is 0.10 mm short in height for a maximum-size overmold [I].
- What this means for the 4090 [I]: its 20.32 mm board cannot enter a 13 x 7 opening, and its shell's front is on
  the board's edge, so with the board against the inside of the wall the mouth is recessed by the wall's
  thickness. Either the wall around the mouth is at most about 0.3 mm thick, or the inside is pocketed so the
  board's edge passes the wall, or the opening grows. The 6050's 0.56 mm overhang raises that to about 0.86, the
  hub-style 1.14 overhang to about 1.44.

## 4. Wire for USB 2.0 full speed over about 0.3 m ([USB2])

- Full speed needs twisted pair and a shield: "High-speed (480 Mb/s) and full-speed (12 Mb/s) require the use of a
  shielded cable with two power conductors and twisted pair signal conductors. Low-speed (1.5 Mb/s) recommends, but
  does not require ... twisted pair" (6.1). Again in 6.3 and 7.1.1.1.
- Impedance: "A full-speed USB connection is made through a shielded, twisted pair cable with a differential
  characteristic impedance (Z0) of 90 Ω ±15%, a common mode impedance (ZCM) of 30 Ω ±30%, and a maximum one-way
  delay (TFSCBL) of 26 ns" (7.1.1.1).
- Length is set by delay and attenuation, not a number of metres: total one-way delay 30 ns, of which 26 ns for the
  cable, at most 3 ns from a host or hub transceiver to its downstream connector and at most 1 ns "from the upstream
  facing connector to the upstream facing transceiver of any device"; cable delay also under 5.2 ns per metre
  (7.1.16). 26 ns at 5.2 ns/m is 5 m [arithmetic].
- Skew between D+ and D− under 100 ps (7.1.3).
- Standard cable construction (6.6.1, 6.6.2, Tables 6-3 and 6-5): data pair 28 AWG stranded tinned copper (7 x 36 or
  19 x 40), HDPE insulation 0.31 mm wall, one full twist every 60 to 80 mm; power pair 28 to 20 AWG, untwisted;
  aluminised polyester inner shield, 28 AWG drain, ≥ 65 % braid, PVC jacket; a 28/28 cable is 4.06 mm nominal
  outside. 28 AWG at most 23.20 Ω per 100 m (Table 6-6).
- A hard-wired ("captive") high-/full-speed cable: impedance must match the drivers, length is set by attenuation
  and delay, the delay difference between the two signal wires minimised; GND length by its voltage drop; VBUS
  gauge "vendor specific" (6.4.2).
- For the Mech [I]: about 0.3 m of wire inside the Mech is about 1.5 ns at the 5.2 ns/m limit, more than the 1 ns
  the spec gives a device between its upstream connector and its transceiver; the overrun comes out of the 26 ns
  cable budget, so a user cable of up to about 4.9 m keeps the 30 ns total ((26 − 0.56) / 5.2). Loose twisted
  hook-up wire without a shield is not a USB cable by 6.6; its impedance was not looked up.

Thin conductors, from makers' sheets:

| Wire | AWG, stranding | Insulation | Nominal OD | Source |
| --- | --- | --- | --- | --- |
| Alpha 422807 | 28, 7/36 tinned | semi-rigid PVC, 0.25 mm wall, 300 V, −10 to +80 °C, UL AWM 1061 | 0.89 mm (0.035 ± 0.002 in) | [ALPHA] product page, catalogue p. 380 |
| Alpha 1852 | 28, 7/36 | PVC, 0.25 mm wall, 600 V | 0.89 mm | [ALPHA] catalogue p. 383 |
| Alpha 1851 | 30, 7/38 | PVC, 0.25 mm wall, 600 V | 0.81 mm | [ALPHA] catalogue p. 383 |
| Alpha 2841/7 | 30, 7/38 | PTFE, 0.15 mm wall | 0.61 mm | [ALPHA] catalogue |
| Adafruit 2051 | 30, stranded (count not given) | silicone, 600 V, −60 to +200 °C, 331 Ω/km | 0.8 mm | [ADA30] |
| Adafruit 3889 (4-wire ribbon) | 30 | silicone, 340 Ω/km | 0.8 ± 0.1 mm each | [ADA30] |

Four round wires of diameter d bundle inside a circle of d(1 + √2) = 2.41 d [geometry]: 2.15 mm for 0.89 mm wires,
1.93 mm for 0.8 mm, 1.47 mm for 0.61 mm, each well inside the 8 mm bore.

## Not verified

- The hub's and the 4090's board thickness (taken as 1.6 mm from the store heights).
- The 4090's receptacle part number (inferred from the shared footprint) and the 6050's mid-mount part.
- The 12.85 digit in [TC] Figure 3-3 (raster; supported by Figure 3-81's spacing).
- No USB-C breakout from another maker (SparkFun, Pololu) was compared.
