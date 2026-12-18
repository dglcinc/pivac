<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# AirMaster carrier Rev D: build sheet

This sheet covers the hand build of the Pico W carrier in `hardware/ahpd-board/` and its fitting into the printed case: the base and the holed-well top of `air-handler-pico-revd-plan.md`, in black nylon 12 from Form Now. Every part is on the front and every joint is made with the iron. The back takes no part; it carries the checkout table and the two USB holes that are filled with solder.

![Where each part goes](air-handler-pico-revd-assembly.svg)

Print the drawing by itself in landscape for the bench: open `air-handler-pico-revd-assembly.svg` in a browser and print at "fit to page".

## Parts for one board

Part is the maker's number, which the seller prints on the bag beside its own. Source says where the part on the bench comes from: Digi-Key sales order 103217669 of 2026-11-29 (`DK 11-29`), the stock left from the Rev C builds (`Rev C stock`, itemised in `docs/airmaster/rev-c/air-handler-pico-revc-assembly.md`), or a Rev B or Rev C carrier taken out of service. Every resistor and C3–C7 are 0805.

| Ref | Part | Value | Source |
|---|---|---|---|
| U4 | SC0918 | Pico W | DK 11-29 (3) |
| U3 | ADS1115IDGSR | ADC, VSSOP-10 | DK 11-29 (3) |
| U2 | DS2482S-100+T&R | 1-wire master | Rev C stock |
| U5 | FSUSB42MUX | USB switch | Rev C stock |
| Q1 | DMG2305UX-13 | P-FET, SOT-23 | Rev C stock |
| U1 | AM3GH-4805SH30LPZ | 24 V to 5 V | DK 11-29 (3), note 1 |
| U1 | TMR 3-4811WI | the same | old carrier, note 1 |
| U1 | TEC 3-4811WI | the same | old carrier, note 1 |
| R1, R2, R5 | RC0805FR-074K7L | 4.7 k | Rev C stock |
| R3, R4 | RT0805BRD0710KL | 10 k 0.1 % | Rev C stock |
| R6–R10 | ERJ-6ENF2200V | 220 Ω | Rev C stock, note 8 |
| R11 | RC0805FR-07100KL | 100 k | Rev C stock |
| R12 | RC0805FR-0722KL | 22 k | Rev C stock |
| R13 | RC0805FR-0733KL | 33 k | Rev C stock |
| C1 | UUD1H470MCL1GS | 47 µF 50 V can | Rev C stock |
| C2 | CL31A107MQHNNNE | 100 µF 6.3 V, 1206 | DK 11-29 (10), note 2 |
| C3–C7 | CC0805KRX7R9BB104 | 100 nF | Rev C stock |
| F1 | 1812L020/60DR | PTC fuse 0.2 A | Rev C stock |
| D1 | S1M-E3/61T | rectifier, SMA | Rev C stock, note 3 |
| D2 | SMAJ43CA | TVS 43 V, SMA | DK 11-29 (10) |
| LED1 | 0805 green | PWR | Amazon kit, note 7 |
| LED2 | 0805 yellow | FAN | Amazon kit, note 7 |
| LED3, LED4 | 0805 blue | Y1, Y2 | Amazon kit, note 7 |
| LED5, LED6 | 0805 red | W1, W2 | Amazon kit, note 7 |
| J1 | 3.81 mm 2-pin header | 24 VAC | Rev C stock |
| J2 | 1778777 | PTSM 3-pin header | note 4 |
| J3, J5 | 1778764 | PTSM 2-pin header | DK 11-29 (15), note 10 |
| J4 | UJ2-AH-1-SMT-TR | USB-A jack | DK 11-29 (10), note 5 |
| Plug, J1 | 3.81 mm 2-pin screw plug | 24 VAC | Rev C stock |
| Plug, J2 | 1778845 | PTSM 3-pin plug | Rev C stock |
| Plugs, J3, J5 | 1778832 | PTSM 2-pin plug | DK 11-29 (20) |
| Case | base and well top | black nylon 12 | Form Now, note 6 |

## Seller numbers

The Digi-Key numbers are read from the order confirmations of 2026-10-31, 11-10 and 11-29, and the Mouser numbers from the Mouser orders and carts. A blank cell means no number is on record for that seller.

| Ref | Part | Digi-Key | Mouser |
|---|---|---|---|
| U4 | SC0918 | 2648-SC0918CT-ND | 358-SC0918 |
| U3 | ADS1115IDGSR | 296-38849-1-ND | 595-ADS1115IDGSR |
| U2 | DS2482S-100+T&R | DS2482S-100+T&RCT-ND | |
| U5 | FSUSB42MUX | | 512-FSUSB42MUX |
| Q1 | DMG2305UX-13 | | 621-DMG2305UX-13 |
| U1 | AM3GH-4805SH30LPZ | 5245-AM3GH-4805SH30LPZ-ND | |
| U1 | TMR 3-4811WI | | 495-TMR-3-4811WI |
| U1 | TEC 3-4811WI | 1951-1492-ND | 495-TEC3-4811WI |
| R1, R2, R5 | RC0805FR-074K7L | | 603-RC0805FR-074K7L |
| R3, R4 | RT0805BRD0710KL | YAG1763CT-ND | 603-RT0805BRD0710KL |
| R6–R10 | ERJ-6ENF2200V | | 667-ERJ-6ENF2200V |
| R11 | RC0805FR-07100KL | | 603-RC0805FR-07100KL |
| R12 | RC0805FR-0722KL | | 603-RC0805FR-0722KL |
| R13 | RC0805FR-0733KL | | 603-RC0805FR-0733KL |
| C1 | UUD1H470MCL1GS | 493-2303-1-ND | |
| C2 | CL31A107MQHNNNE | 1276-1782-1-ND | 187-CL31A107MQHNNNE |
| C3–C7 | CC0805KRX7R9BB104 | 311-1140-1-ND | 603-CC805KRX7R9BB104 |
| F1 | 1812L020/60DR | | 576-1812L020/60DR |
| D1 | S1M-E3/61T | S1M-E3/61TGICT-ND | |
| D2 | SMAJ43CA | 732-SMAJ43CACT-ND, note 9 | 652-SMAJ43CA |
| J2 | 1778777 | | 651-1778777 |
| J3, J5 | 1778764 | 277-2315-1-ND | 651-1778764 |
| J4 | UJ2-AH-1-SMT-TR | 102-4133-1-ND | 490-UJ2-AH-1-SMT-TR |
| Plug, J2 | 1778845 | | 651-1778845 |
| Plugs, J3, J5 | 1778832 | 277-2322-ND | 651-1778832 |

The LEDs are the 200-piece 0805 kit, Amazon B09Y1K1MFD. The J1 header and its plug came from Amazon with no part number.

1. U1: the footprint takes all three. No AM3GH has been on a board. Test-fit the first one dry against C1, D1 and C2, which stand 0.7 mm from the body the board was drawn for, and run that board on 24 VAC through the powered checks before fitting more. A recovered Traco must read TMR 3-4811WI or TEC 3-4811WI; the TMR 3-4811WIE needs a 150 mA load the node does not draw.
2. C2 is 100 µF 6.3 V in 1206. Rev C's 10 µF part does not go here.
3. D1: the board names an M7. The S1M is the same 1 A, 1000 V rectifier in the same SMA case.
4. J2: order 103217669 carries no 1778777. Use a header left from the Rev C builds, or order one a board.
5. J4: the footprint is drawn for the HRO jack and the UJ2 matches it by its drawing. Seat the first one dry and check that both pegs enter and the four signal pins lie on their pads.
6. The well top has a hole over each LED and takes no light pipe. The 18 Bivar PLPC2-500 on the order belong to the pipe top.
7. The LEDs are unbranded. Find each one's cathode with the meter's diode test before it goes on: the LED glows with the red lead on the anode.
8. R6–R10: a bag marked RC0805FR-07220RL (Digi-Key 311-220CRCT-ND) is also 220 Ω in 0805 and fits. The bag marked RC0603FR-07220RL is 0603 and does not.
9. D2: the bag from the order of 2026-10-31 reads SMAJ43CALFCT-ND. Both are SMAJ43CA.
10. J3, J5: the Phoenix 1808190 header fits the same pads and works here.

## Assembly order

Work flattest to tallest. For each two-pad part, tin one pad, slide the part in against the molten tin, solder the other end, then reflow the first. Check the red dot on the drawing before soldering any part with a pad 1.

1. **U3, U2, U5, Q1.** U3 and U5 have 0.5 mm pitch and go on first, with solder paste and hot air. They share the MSOP-10 package and each fits the other's pads, so read the top mark before placing either: U3, the ADS1115, is marked `BOGI`. The board names the part at each position, `ADS1115` at U3 and `FSUSB42` at U5. Lay a thin line of paste across each row of pads from a syringe, set the chip in it with its dot to pad 1, and heat at about 300 °C until the paste flows on every pin and the chip settles. Clear a bridge with flux and braid laid against the body. U5 goes on before the jack, whose pads end 0.45 mm from its upper row. U2 and Q1 take the iron. U2's marking must say DS2482 and -100.
2. **R1–R13, C3–C7.** R3 and R4 are the 0.1 % parts; keep them apart from R1 and R2. R5, beside the PWR LED, is 4.7 k like R1 and R2; R6 to R10 are 220 Ω. Each reference is printed beside its part.
3. **LED1–LED6.** From the top: green PWR, yellow FAN, blue Y1, blue Y2, red W1, red W2. Each cathode goes to the outer pad at the board edge. Keep the iron brief, because the lens is plastic.
4. **D1, D2, F1, C2.** D1's band goes to the dot. D2, F1 and C2 have no polarity.
5. **J4.** Press the two pegs into their holes with the jack flat on the board. Solder one shell pad, check that it sits square with its face past the board edge, then the four signal pins and the other shell pad. Look along the pins with a lens for a bridge.
6. **U4, the Pico W.** Pin 1 and the micro-USB go to the top. Tack two diagonally opposite castellations, check that every pad is centred, then solder the rest with flux. Turn the board over and fill the two small plated holes marked `D−` and `D+`: flux the ring, hold the iron on it for five seconds and feed solder until the fill sinks and tops up, which is the solder wetting the Pico's pad above. A hole that only fills gives a joint that comes and goes. The three SWD holes and the column of thirteen test holes stay empty.
7. **J3, J5, J2.** Push each header's pegs into their holes with the entry face flush to the board edge, solder one end anchor, check it sits square, then the contacts and the other anchor. Keep the iron off the housing.
8. **C1.** The + pad is the dot; the can's stripe marks the minus side.
9. **U1, J1.** U1's pin 1 is the dot, at the sensor end. Seat U1 upright and flat before soldering its seven pins. J1's entry faces the top edge. Wash the board with isopropyl alcohol, around U3 and U5 most of all.

## Checks

Read every hole from the back, where the table beside the column names each one. Every reading is to `GND` unless the row says otherwise.

Unpowered, nothing on the micro-USB:

| Between | Expect |
|---|---|
| `COM` and `GND` | open both ways |
| `VS` and `COM` | no short |
| `3V3`, `VSYS`, `VBUS`, `5V`, `OE` | no short |
| `SUP`, `RET` | 20 k |
| `SDA`, `SCL` to `3V3` | 4k7 |
| `1W` | no short |
| `D+` to `D−` | no short |
| `D+`, `D−` to its filled hole | 0 Ω |
| `D+`, `D−` to the Pico's micro-USB | under 30 Ω, note 1 |

1. A filled hole can tone to its test hole and still not touch the Pico's pad. Plug a micro-USB data cable into the Pico and probe the two inner contacts of its loose USB-A plug: each must tone to one of `D+` and `D−`, and stay toned while the board is flexed.

Then plug a micro-USB cable into the Pico with its far end free. The `D+` hole reads 0 Ω to pin 3 of the USB-A plug and the `D−` hole to pin 2, which proves that each hole's solder reached the Pico's pad. J4 needs both joints to reach the Pico.

Powered from a bench 24 VAC transformer on J1, micro-USB empty:

| Between | Expect |
|---|---|
| `VS` and `COM` | about 35 V DC |
| `VSYS` | 5 V |
| `VBUS` | 0 V |
| `3V3` | 3.3 V; LED1 lit |
| `5V` | 5.1 V |
| `OE` | 0 V |
| `SUP`, `RET` | 3.3 V unplugged |
| `1W`, `SDA`, `SCL` | 3.3 V idle |

Then plug a laptop into the micro-USB, 24 VAC still on: `VBUS` reads 5 V, `OE` about 3 V and `5V` still 5.1 V.

Load the firmware and take the unit's label as `~/github/Arduino/AirMaster/README.md` describes under "Flash boards".

## The case

1. **Base.** Fix the base to the air handler with VHB tape or with two #6 pan-head screws through its slots. The arrow in its floor points to the power end, where the 24 VAC and USB plugs go.
2. **Board into the top.** Lay the top face down on the bench. Hold the board with its parts toward the face and the USB-A jack at the notch for it, and press it down until all four hooks catch its back. The board then sits against the four pins with each connector in its notch and does not move in the top.
3. **Plugs.** With the top in the hand, plug in 24 VAC at J1, the Unico USB cable at J4, the supply-air sensor at J3, the return-air sensor at J5 and the 1-wire plug at J2. Mark the J3 and J5 plugs, which are alike.
4. **Close.** Lower the top onto the base, power end over the arrow, until both latches click. The base's tabs rise into the notches under the connectors, and the top goes on one way only.
5. **Open.** Press the two paddles together and lift. The top comes away with the board and its plugs, and the back of the live board faces up for the powered checks.
6. **Board out of the top.** Pull the board straight out by its edges; the four hooks let go under a firm pull.
7. **Label.** The face pocket takes the 56.8 × 54.4 mm Rev D label, which the factory tool prints by default. For a unit that keeps its identity from a Rev C box, `airmaster_factory.py labels AM-0003` prints its label in this shape.

The drawing is generated by `python3 docs/airmaster/rev-b/air-handler-pico-assembly.gen.py revd` from the board file.
