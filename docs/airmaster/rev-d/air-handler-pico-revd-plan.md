<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->
# AirMaster carrier Rev D and its printed case

Rev D is the AirMaster Pico W carrier laid out so that David can build it by hand or have JLCPCB assemble it, with a printed case that opens without tools. Every part is on the front and in JLCPCB's assembly stock, and the board has no mounting holes. The circuit and the Pico's pin assignments are Rev C's (`docs/airmaster/rev-a/air-handler-shield-pcb-plan.md` §0), so the `AirMaster` firmware runs on it unchanged. The hand build on bare boards from JLCPCB is in `air-handler-pico-revd-assembly.md`.

![Rev D from above](air-handler-pico-revd-board-top.png)
![Rev D](air-handler-pico-revd-board-iso.png)
![Back of the board](air-handler-pico-revd-board-back.png)
![Board on the base, top off](air-handler-pico-revd-case-open.png)
![Closed, from above](air-handler-pico-revd-case-closed-top.png)
![Closed, power end](air-handler-pico-revd-case-closed-power.png)
![Closed, sensor end](air-handler-pico-revd-case-closed-sensors.png)
![Windowless top, from above](air-handler-pico-revd-case-skin-closed-top.png)
![Windowless top, sensor end](air-handler-pico-revd-case-skin-closed-sensors.png)

Three drawings carry the detail: `air-handler-pico-revd-board-front.svg` and `air-handler-pico-revd-board-back.svg` show the pads and every legend as the fabricator prints them, and `air-handler-pico-revd-case.svg` shows the case in plan, elevation and section with its label.

## How Rev D differs from Rev C

| Subject | Rev C | Rev D |
|---|---|---|
| Board | 56.4 × 56 mm | 65.4 × 56 mm |
| Mounting | 3 screws, 2 notches | none; the top's hooks hold it |
| Back | 18 parts | bare, with the checkout table |
| LEDs | back, through the floor | front, under light pipes |
| Test points | three loops | three loops and 13 holes |
| Air sensors | one 4-pin header | two 2-pin headers |
| USB-A jack | through-hole | surface-mount |
| U1 | TMR 3-4811WI | URB4805S-3WR3 |
| D1 | S1M | M7 |
| C2 | 10 µF | 100 µF 6.3 V |
| Box | Hammond 1593K, 2 screws | printed base and top, 2 latches |
| Label | 57 × 60 mm, notched | 56.8 × 57.6 mm rectangle |

## The board

`hardware/gen-ah-pico-d.py` generates it in `hardware/ahpd-board/`, and `sh hardware/ahpd-build.sh` routes it, checks it and exports the gerbers and JLCPCB's two files. The generator stops if any silkscreen legend touches a pad, a part's body, other text or the board's edge, or if any part has no visible reference. The finished board runs x 0.3–65.7, y 0–56. The top edge carries the USB-A jack, the Pico's micro-USB and the 24 VAC header. The bottom edge carries the two air-sensor headers on the left and the 1-wire header on the right, with the Pico's antenna between them.

| Ref | Part | LCSC |
|---|---|---|
| U4 | Raspberry Pi Pico W | C7203003 |
| U1 | URB4805S-3WR3 | C20198635 |
| U2 | DS2482S-100+ | C143306 |
| U3 | ADS1115IDGS | C37593 |
| U5 | FSUSB42MUX | C11355 |
| Q1 | DMG2305UX-7 | C150470 |
| J1 | Phoenix 1803277 | C480537 |
| J2 | Phoenix 1778777 | C3583902 |
| J3, J5 | Phoenix 1778764 | C5149246 |
| J4 | HRO U-A-24SS-W-1 | C283549 |
| F1 | 1812L020/60DR | C315900 |
| D1 | M7 | C95872 |
| D2 | SMAJ43CA | C223990 |
| C1 | 47 µF 50 V | C445256 |
| C2 | 100 µF 6.3 V 1206 | C15008 |
| C3–C7 | 100 nF 0805 | C49678 |
| R1, R2, R5 | 4k7 0805 | C17673 |
| R3, R4 | 10k0 0.1 % 0805 | C110775 |
| R6–R10 | 220 Ω 0805 | C17557 |
| R11 | 100 k 0805 | C149504 |
| R12 | 22 k 0805 | C17560 |
| R13 | 33 k 0805 | C17633 |
| LED1 | green 0805 | C2297 |
| LED2 | yellow 0805 | C2296 |
| LED3, LED4 | blue 0805 | C2293 |
| LED5, LED6 | red 0805 | C84256 |

1. U4: the footprint is KiCad's hand-solder Pico W pattern with two plated holes, 0.7 mm in 1.1 mm pads, under the Pico's TP2 (D−) and TP3 (D+), as on Rev C. Fill both with solder from the back once the Pico is down, on a hand-built board and on an assembled one: the stencil puts no paste in a hole. The back marks them `D−` and `D+`. The paste layer opens each castellated pad over its own copper (`hardware/ahp-paste.py`).
2. U1: the footprint takes the URB4805S-3WR3 and the Traco TMR 3-4811WI. Both have the same pins at the same positions. The URB's body is 9.5 mm thick with its pin row 2.5 to 2.7 mm from the face nearest the Pico, so it reaches 1.4 mm further toward C1 than the Traco, and C1, D1 and C2 stand 0.7 mm clear of it. Pin 8 has a hole and no net: it is an internal node on the HI-LINK and YLPTEC parts. Pin 3, the remote input, is open, which runs every make. Murata's NCS3S4805SC (Digi-Key 811-3087-ND, $12.27, 1,079 in stock on 2026-11-16) has the same six pins at the same positions by JLCPCB's library footprint, 21.95 × 9.45 × 11.25 mm; check its pin row's distance from the body faces and its control pin against Murata's data sheet before fitting one.
3. U1: the URB needs a 30 mA load at 5 V for its ripple figure. The node draws about 90 mA with the Unico USB board (plan §0, bench results).
4. C2: HI-LINK's application circuit puts 100 µF on the output and Mornsun's 10 µF. 100 µF is inside the limit of each converter, the Traco's 1,680 µF included.
5. J3, J5: one 2-pin header for each air sensor, `SUP` then `RET`, beside U3 and its dividers. A 10K NTC has no polarity. The two plugs are alike, so mark them. JLCPCB had no stock of the 4-pin header, 1778780, on 2026-11-16.
6. J2: the 1-wire header, pins V, D, G from the right, on the right of the antenna.
7. U1, J1: through-hole, nine joints. JLCPCB solders them, or they take three minutes with the iron. The surface-mount converters of this rating (Traco TMR 3-4811WISM, TDN 3-4811WISM) cost $45 to $49 at JLCPCB against $3.59.
   J1: the 3.81 mm header of Rev B and Rev C, so the 24 VAC screw plug is unlike every other plug on the board and cannot enter a sensor header.
   J4: a surface-mount USB-A jack: four signal pads, a 2.2 × 5.0 mm shell pad each side and two plastic pegs in unplated 1.3 mm holes. Its face stands 2.8 mm past the board edge, flush with the outside of the top's wall, which keeps its pads clear of U5. Pads are from HRO's drawing and JLCPCB's footprint. HRO is sold by LCSC and JLCPCB only. For a hand build the Same Sky UJ2-AH-1-SMT-TR fits the same pads (Digi-Key 102-4133-1-ND, 16,550 in stock at $1.39; Mouser 490-UJ2-AH-1-SMT-TR, 17,067 at $1.39 plus tariff, both on 2026-11-23): its drawing gives pegs 5.00 mm apart in 1.30 mm holes, shell pads 2.15 × 4.80 mm centred 7.33 mm out, the signal row on the 2.5, 2.0, 2.5 mm pitch and the face 10.25 mm from the pegs against the footprint's 10.2 mm. The comparison is from the drawings; no UJ2 has been placed on a board. The Adam Tech USB-A-S-RA-TSMT and Samtec USB-A-S-x-x-SM2 take the same pads with the face 0.65 and 1.3 mm further in, and the Amphenol 87583 and Würth 629104190121 do not fit.
8. LED1–LED6: one column down the left strip at x 3.2, y 21 to 41, 4 mm apart, cathodes outboard on a ground bus that runs up to the GND test loop. Each LED's reference and its call (`LED3 Y1`) stand in the gap above it, and its resistor's reference beside the resistor. LED1 is wired to `3V3` through R5, so it shows power with no firmware running and takes no brightness setting. R5 is 4k7, about 0.25 mA, so the steady green light sits among the other five, which the firmware lights by PWM at the unit's setting through 220 Ω.
9. U5, C7, R13: under the jack's pins, with U5's HSD1 pair going straight up into the jack's pins 2 and 3. Q1, R11 and R12 stand beside the Pico's VBUS and VSYS pins.
10. The licence legend is on the back under the Pico, since the sensor legends leave no room beside the title block. The title block reads `AirMaster` over `Rev D`, centred on the monogram.
11. R12 stands 2.4 mm below R11 so both references fit between them, and J1 to J5 each carry their reference beside their own pads.
12. U3, U5: the 0.5 mm parts have hand-build pads. Each pad is 0.28 mm wide, which leaves a 0.22 mm dam of solder mask between neighbours, and 0.5 mm longer at its toe than KiCad's stock MSOP-10 pad. U5's row toward the jack gains 0.3 mm and stands 0.45 mm from J4's pads. U3 stands 0.3 mm right of its Rev D position, so its longer pads clear R4 and C6. The two share a package, and each in the other's place stops the board, so the silkscreen names the part at each position: `ADS1115` beside the U3 reference and `FSUSB42` under the U5 reference.

The top's four pins meet the board at x 2.4, y 14.5; x 62.6, y 7.6; x 2.4, y 44.1; and x 49.5, y 42.0. The nearest pad to any of them is 0.95 mm away.

### Test points

`VS`, `COM` and `GND` keep their loops outside the Pico and are named on both faces. Thirteen more 1.0 mm holes stand in one column under the Pico at x 30, 2.4 mm apart, and are read from the back, where a table beside them gives each reading with the power off and on 24 VAC. With the top off its base the back of a live board faces the bench.

| Hole | Power off | On 24 VAC |
|---|---|---|
| `GND` | | reference |
| `3V3` | no short | 3.3 V |
| `VSYS` | no short | 5 V |
| `VBUS` | no short | 0 V; 5 V on a laptop |
| `5V` | no short | 5.1 V |
| `OE` | no short | 0 V; 3 V on a laptop |
| `SUP`, `RET` | 20 k | 3.3 V unplugged |
| `1W` | no short | 3.3 V idle |
| `SDA`, `SCL` | 4k7 to `3V3` | 3.3 V idle |
| `D+`, `D−` | 0 Ω to its filled hole | |

1. Every reading is to `GND` unless the row says otherwise. Below the column the table adds `VS` to `COM` (no short; 35 V), `COM` to `GND` (open both ways, the isolation across U1) and `D+` to `D−` (no short).
2. `D+`, `D−`: the column holes are the U5 end of the USB pair. Each beeps to its filled hole under the Pico's micro-USB, which proves the hole took solder and the track to U5 is whole. A micro-USB cable plugged into the Pico, beeped from its USB-A plug (pin 3 `D+`, pin 2 `D−`) to the column, also proves the joint to the Pico's pad.
3. `SDA`, `SCL`: 4k7 to `3V3` is R1 and R2; a bridge at U2 or U3 changes it.
4. The column cannot be reached from the front once the Pico is on.
5. Under the Pico's micro-USB the back reads `MICRO-USB IN TURNS J4 OFF`: a cable there raises `OE` and U5 disconnects the jack, so J4 is tested on 24 VAC with the micro-USB empty. The front has no room for the legend beside that jack.

## The case

`hardware/ahpd-case.py`, run with `freecadcmd`, writes the base and the top to `hardware/ahpd-case/` as STEP and STL, and the case drawing to this folder. Each file name ends in the case's revision, `-d1` for Rev D.1: `airmaster-base-d1.step` and `airmaster-top-d1.step`. Closed, the case is 71.0 × 61.6 × 22.1 mm at its corners, 77.8 mm across its bowed sides and 79.8 mm across the two paddles.

| Item | Value |
|---|---|
| Wall | 2.4 mm |
| Base plate, face | 2.0 mm |
| Side bow | 3.4 mm |
| Corner, face edge | R 4.5, R 2.5 mm |
| Board to rib | 0.15 mm |
| Top to tongue bump | 0, they meet |
| Tab to notch side | 0.3 mm |
| Tab to connector | 1.0 mm |
| Under the board | 3.5 mm |
| Above the board | 13.0 mm |
| Base volume | 11.3 cm³ |
| Top volume | 18.1 cm³ |
| Label pocket | 57.4 × 55.0 × 0.3 mm |
| Light pipes | 6, Bivar PLPC2-500 |

1. The base is a plate that stays on the air handler, on VHB tape or on two #6 pan-head screws through its 4 × 10 mm slots, one slot along each axis. Its lower edge has a 0.8 mm chamfer.
2. The side walls bow outward on a 120 mm radius, 3.4 mm at mid length, and the ends are straight. The face meets the walls on a 2.5 mm radius, and a groove 0.6 mm deep and 0.8 mm high runs round the seam, so a seam that prints uneven reads as a line. No slit or lug shows on the outside.
3. The top carries the board. The board presses in from below, parts toward the face, against four pins. Eight ribs locate its edge, two on each wall, 0.15 mm from it; a rib is 1.2 mm wide, so a tight print scrapes it and still closes. Four hooks hang from the face inside the bowed walls, two a side, and catch the board's back. Each catch face slopes 25°, rising toward the hook's arm, so the hook's spring wedges the board up against the pins. With the board home a hook stands bent 0.8 mm at 0.7 % strain; that bend takes up about 0.37 mm of print tolerance either way in the board's seat, so the board is firm in the top with the base off. A hook is 14.5 mm long and bends 1.65 mm at 1.4 % strain as the board passes. By beam formula a pull of 15 N frees the board with no friction, and near 47 N with a friction coefficient of 0.3.
4. Every connector stands in a notch in one of the top's end walls, open toward the base, so the top comes away with the board and its plugs. The upper corners of each notch are rounded. A tab on the base stands in each notch but the 24 VAC one, whose plug reaches down to the base. A tab is as thick as the wall and 0.3 mm from the notch's sides, and closes its notch to 1.0 mm under the connector; the tab under the micro-USB stops at the tongue's height, 0.8 mm under its plug, which hangs 1.2 mm below the board's face. The seam's groove runs across each tab.
5. The latch is an arm on each side of the base, at mid length, standing inside the top's wall. Two ears on the arm sit over shoulders in a pocket in the wall, 1.25 mm deep in engagement, with a square catch face. A paddle on the arm, 9.4 mm wide, fills a slot in the wall and stands 1 mm proud. Pressing the two paddles together, about 8 N each, moves the ears 1.4 mm out of the pockets at 1.5 % strain, and the top lifts off.
6. A tongue on the base stands inside the top's walls, 0.25 mm from them, with eight bumps that meet the walls. A bump is 0.9 mm wide, so a tight print scrapes it and still closes. If the bumps print flat the top can slide 0.5 mm at most on a print 0.25 mm wide of nominal, and the ears then still hold by 0.75 mm. The base goes on one way: the tabs match the notches of their own end, and turned end for end the base stands 4.25 mm open. An arrow sunk 0.6 mm in the base's floor, between the screw slots, points to the power end.
7. Four spring fingers on the base, each a 12 mm beam under or beside one of the pins, press the board against the pins and the top against the ears with 6.1 N together. Each stands bent 0.9 mm at 1.1 % strain with the case closed, and that bend is the print tolerance they take up, so neither the board nor the top rattles.
8. A block on the left of the top has a shaft over each LED. With the top face down on the bench a light pipe drops into each shaft, head toward the LED, and pressing the board in traps all six: each pipe stands between a 0.8 mm lip at the face, with a 1.5 mm window through it, and its LED, with 0.4 mm of play. The shafts print at 2.7 mm and need no drilling, press fit or glue. A strip of the face over the column, its ends rounded, is sunk 0.2 mm to put the lip at that height. With no pipe fitted a shaft is an open hole over its LED.
9. The pipes fall out when the board comes out, unless the top is face down.
10. A second top, `airmaster-top-skin-d1.step`, has no pipes and no opening. A well in the face, 4.4 mm wide, 24 mm long and 12.8 mm deep with a chamfered mouth, goes down to a floor 0.8 mm thick that stands 0.5 mm above the LEDs, and each LED shows as a spot on the floor. A wall under the floor between each pair of LEDs keeps one spot out of the next. The base, the latch, the hooks and the label are the same. `AHPD_LEDS=skin` makes the script write this top and its drawing, `air-handler-pico-revd-case-skin.svg`. This top must print in white nylon and stay undyed, because the light passes through the floor. Seen across the well, a spot is hidden from more than about 13° off square to the face; the well's wall then shows its light. Along the well the spots stay in view to about 45°.
11. A third top, `airmaster-top-well-d1.step`, is for black nylon, which passes no light. It has the same well with a floor 1.0 mm thick and a 1.6 mm hole through it over each LED. Under the floor each LED stands in its own cell: a wall between each pair of LEDs and a wall along the board's edge reach to 0.3 mm above the board, and the wall on the inner side stops 1.1 mm above it to clear R5 to R10. An LED's light leaves by its own hole, and the black well absorbs what strikes its walls. `AHPD_LEDS=well` writes this top and `air-handler-pico-revd-case-well.svg`. The viewing angles are those of the windowless top. This is the top to order. On the printed samples a Bivar pipe made no appreciable difference to the LEDs, and the holed well shows each lit LED alone to a technician standing over it.
12. One pocket in the face takes the printed label, a 56.8 × 54.4 mm rectangle: each port named at its notch with its pin letters at their true positions, the LED names down the left edge beside the windows, the blue monogram with `AirMaster` and "for the Unico SMART controller", and the QR code beside the WiFi name, password and serial number. Nothing is cut into the face. `Arduino AirMaster/factory/label.py` prints it, and the case drawing shows the same layout with sample values.
13. The script stops unless all of these hold: none of 34 part, plug and screw-head bodies shares volume with either half; the board's path into the top and the top's path onto the base are clear at every millimetre but for the barbs and ears that bend; each light pipe has clearance in its shaft and play over its LED; each well top's floor has its thickness over each LED, whole or holed, with the face open above it; and the top, slid 0.5 mm in any direction and lifted, is still caught by both latches.

### One-piece sleeve

`hardware/ahpd-sleeve.py` writes the same case as one part, `hardware/ahpd-case/airmaster-sleeve.step`, for a service that charges by the piece. Its drawing is `air-handler-pico-revd-sleeve.svg`.

![Sleeve, open end](air-handler-pico-revd-sleeve-open-end.png)
![Sleeve, power end](air-handler-pico-revd-sleeve-power-end.png)

| Item | Value |
|---|---|
| Outside | 71.0 × 61.6 × 22.1 mm at the corners |
| Across the sides | 77.8 mm |
| Volume | 27.5 cm³ |
| Board to guide pad | 0.15 mm |
| Catch travel | 1.5 mm |
| LED holes | 6, 1.6 mm |

1. The sleeve is the floor, the bowed side walls, the face and the power-end wall in one shell, with the sensor end open. The outside, the face edge, the groove and the label pocket are those of the two-piece case.
2. The sleeve goes on the air handler first, on VHB tape or hung on two #6 pan heads in keyhole slots in its floor. A screw cannot be driven with the sleeve in place, so set the screws first, their heads 2.2 mm off the cabinet, and slide the sleeve on toward the sensor end.
3. The board slides in through the open end, power end first. A ledge runs under each long edge and a rail over it; the right rail stops at y 24, short of C1, and the left runs the board's length. Three guide pads on each wall stand 0.15 mm from the board's edge.
4. Four tabs on the power-end wall stand over the board's leading edge between the windows, and a stop under each tab sets the board 0.4 mm from the wall. The USB jack's nose then stands flush in its window.
5. Three spring fingers on the floor press the board up against the rails and tabs with 2.5 N together. Nothing stands over the board's trailing right corner, where C1 and D1 pass on the way in; the board's stiffness holds that corner.
6. The catch is a bump that rises 1.3 mm up the board's trailing edge, on a beam that runs across the floor from a root at x 25. Its tab stands 1 mm out of the open end between the J5 and J2 plugs. Pressing the tab 1.5 mm toward the floor, about 4 N, frees the board. A plug pushed into the power end loads the beam edgewise, where it is 16 mm wide at the root: 35 N stresses it to 11 MPa.
7. The USB jack, the Pico's port and the 24 VAC plug pass through three windows in the power-end wall. J3, J5 and J2 stand in the open end.
8. The LED well is the black-nylon one, with a floor 1.5 mm thick and a 1.6 mm hole over each LED. No wall stands between the LEDs under the floor, because the board slides beneath it; the depth of each hole keeps a neighbour's light out. The sleeve prints in an opaque nylon.
9. To take the board out, unplug the power end, press the tab and draw the board out by its sensor headers. The sensor plugs can stay in.
10. The script stops unless these hold: none of 34 part, plug and screw-head bodies shares volume with the sleeve with the board home; none does at any millimetre of the board's way in, with the fingers and the catch pressed down; the catch stands behind the board and the rails over it; the catch's beam frees the board before it meets the floor; and the well's floor has its thickness over each LED.

### Printing

Print in nylon 12. Ask for each half to be built standing on one of its ends, so the hooks, the latch arms and the fingers lie in the layers; their strain is 1.5 % or less in case the service nests them another way. Order the two halves dyed black: raw white nylon shows every powder grain and scuff. The windowless top is the exception: order it in white SLS nylon 12, undyed, with vapor smoothing if the service offers it on white, and the base to match. MJF nylon is grey through its thickness and passes no light. The holed top suits MJF nylon dyed black or black SLS nylon. Vapor smoothing closes the surface to a semi-gloss; the services ask for features of 1 mm or more under it, which every hook, arm, finger and paddle here meets. The 0.8 mm lips over the light pipes are the thinnest features.

| Service, process | Tolerance at 78 mm | Finish |
|---|---|---|
| Xometry, SLS nylon 12 | ±0.38 mm | dyed black, vapor smoothed |
| Xometry, MJF nylon 12 | ±0.39 mm reviewed | dyed black, vapor smoothed |
| Protolabs, MJF nylon 12 | ±0.38 mm | black, vapor smoothed |
| Shapeways, MJF nylon 12 Smooth | ±0.31 mm | black, smoothed |
| JLC3DP, MJF nylon 12 | ±0.3 mm | dyed black |
| JLC3DP, SLS 1172Pro | ±0.3 mm | none |
| Form Now, SLS nylon 12 | ±0.39 mm | dyed black |

1. Xometry MJF: the instant quote carries ±1.40 mm at 50 to 80 mm; the ±0.39 mm in XY and ±0.60 mm in Z need its engineering review. Ask for the review, or take SLS, whose published limit is ±0.015 in.
2. Protolabs MJF: ±0.30 mm plus 0.1 % per inch. Its MJF is the tightest published limit that comes with vapor smoothing.
3. Shapeways Smooth: ±0.4 % with a ±0.2 mm floor, and a 1.5 mm minimum wall, which the 1.2 mm arms and hooks and the 0.8 mm lips fall under; ask before ordering.
4. JLC3DP MJF: the cheapest way to prove the fits before paying for a smoothed set. JLC3DP lists no vapor smoothing.
5. JLC3DP SLS 1172Pro, undyed, printed the earlier two-latch case: the finish was rough and the fits loose.
6. Vapor smoothing melts the surface and spreads it; Xometry states that it removes no material and keeps dimensions, and no service publishes a figure. It flattens small raised features, which is why the bumps stand the full 0.25 mm.
7. Tumbling rounds thin features and is not for this part.
8. Form Now, dyed black, printed a base and a holed-well top with hooks bent 0.55 mm, fingers bent 0.5 mm, bumps 0.15 mm high and no tabs. Faces came within 0.1 mm of the model: 56.74 mm between the end walls against 56.8, 56.25 mm over the tongue against 56.3, 61.51 mm outside against 61.6. Narrow raised features came 0.05 to 0.10 mm short: the bumps stood 0.10 mm, and the ribs left 0.20 mm at the board's ends and 0.27 mm at its sides. The latch and tongue fit; the board was loose in the hooks and under the fingers, which is why both now bend further. The surface is rough but acceptable. Its limit is ±0.3 mm or ±0.5 %, the larger.
9. Xometry MJF, dyed black and vapor smoothed, printed six sets of the Rev D.1 files (order 116435-15003, received 2026-12-18). The halves close with no play and without force, and the finish is good. The D.1 dimensions stand as drawn.

| | Digi-Key | Mouser |
|---|---|---|
| Bivar PLPC2-500 | 492-1993-ND | 749-PLPC2500 |
| Stock, 2026-11-22 | 12,224 | 8,648 |
| Each at 1 / 10 / 100 | $1.54 / $1.09 / $0.82 | $1.54 / $1.09 / $0.82 |

The pipe is clear polycarbonate, 12.7 mm long, with a 1.9 mm body and a 2.3 mm head. Mouser adds a 15 % tariff. Industrial Fiber Optics IF-C-U2000 (Digi-Key FB198-ND, $5.86 a metre), a 2.0 mm PMMA fibre cut to 12.7 mm, is the cheaper stand-in at about $0.45 a unit.

`sh hardware/ahpd-render.sh docs/airmaster/rev-d` renders the board and the case, and `hardware/ahpd-svg.py`, run with KiCad's Python, draws the two board faces.

## Ordering from JLCPCB

| JLCPCB asks for | File in `hardware/ahpd-board/` |
|---|---|
| Gerbers | `ahpd-board-d1-gerbers.zip` |
| BOM | `ahpd-board-d1-jlc-bom.csv` |
| CPL | `ahpd-board-d1-jlc-cpl.csv` |

The board in these files is Rev D.1 and says so on its front. A board marked `Rev D` has the stock pads at U3 and U5, 220 Ω at R5, no part names at U3 and U5 and no J4 legend on its back.

The assembly is one side: 40 parts on 26 BOM lines, 148 surface-mount joints and nine through-hole joints on U1 and J1. Eleven lines are basic parts and fifteen extended. The parts cost $27.99 a board, of which the Pico W is $12.84. Stock and prices are JLCPCB's of 2026-11-16.

Estimate for five boards on the Economic service, from JLCPCB's published fees:

| Item | USD |
|---|---|
| Parts | 140 |
| Extended parts, 15 at $3 | 45 |
| Setup and stencil, one side | 10 |
| Placement, 150 joints a board | 1 |
| Bare boards | 5–10 |
| Total | about 205 |

Through-hole soldering of U1 and J1 (about $4 an order by JLCPCB's FAQ), shipping and duty are extra. The upload shows whether the Economic service takes the Pico W and the headers; the Standard service adds about $58 at its two-sided rate. The case is about $9 from JLC3DP (the case section, note 8).

## To check before ordering

1. Rotations. The placement file carries KiCad's angles. Check U4, U1, U2, U3, U5, Q1, C1, D1, D2 and the six LEDs in JLCPCB's placement preview.
2. The URB4805S-3WR3 on the bench: start-up on the half-wave rail, whose valley is about 27 V, and ripple at the node's load.
3. RSSI in the closed printed case, against the Rev B figure in the Hammond box.
4. The windowless top on its first print: brightness through the 0.8 mm floor, bleed between spots, and the angle from which each can be read.
5. U1's alternatives. The Mean Well SPBW03G-05 body is not in the case's fit check.
