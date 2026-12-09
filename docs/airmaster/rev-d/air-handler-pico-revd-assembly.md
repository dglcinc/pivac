<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# AirMaster carrier Rev D: build sheet

This sheet covers the hand build of the Pico W carrier in `hardware/ahpd-board/` and its fitting into the printed case: the base and the holed-well top of `air-handler-pico-revd-plan.md`, in black nylon 12 from Form Now. Every part is on the front and every joint is made with the iron. The back takes no part; it carries the checkout table and the two USB holes that are filled with solder.

![Where each part goes](air-handler-pico-revd-assembly.svg)

Print the drawing by itself in landscape for the bench: open `air-handler-pico-revd-assembly.svg` in a browser and print at "fit to page".

## Parts for one board

Source says where the part on the bench comes from: Digi-Key sales order 103217669 of 2026-11-29 (`DK 11-29`), the stock left from the Rev C builds (`Rev C stock`, itemised in `docs/airmaster/rev-c/air-handler-pico-revc-assembly.md`), or a Rev B or Rev C carrier taken out of service.

| Ref | Part | Source |
|---|---|---|
| U4 | Pico W, SC0918 | DK 11-29 (3) |
| U3 | ADS1115IDGSR | DK 11-29 (3) |
| U2 | DS2482S-100+ | Rev C stock |
| U5 | FSUSB42MUX | Rev C stock |
| Q1 | DMG2305UX-13 | Rev C stock |
| U1 | AM3GH-4805SH30LPZ | DK 11-29 (3), note 1 |
| U1 | TMR 3-4811WI, TEC 3-4811WI | old carrier, note 1 |
| R1, R2 | 4.7 k, 0805 | Rev C stock |
| R3, R4 | 10 k 0.1 %, 0805 | Rev C stock |
| R5–R10 | 220 Ω, 0805 | Rev C stock |
| R11 | 100 k, 0805 | Rev C stock |
| R12 | 22 k, 0805 | Rev C stock |
| R13 | 33 k, 0805 | Rev C stock |
| C1 | 47 µF 50 V can | Rev C stock |
| C2 | CL31A107MQHNNNE | DK 11-29 (10), note 2 |
| C3–C7 | 100 nF, 0805 | Rev C stock |
| F1 | 1812L020/60DR | Rev C stock |
| D1 | S1M-E3/61T | Rev C stock, note 3 |
| D2 | SMAJ43CA | DK 11-29 (10) |
| LED1 | 0805 green | Amazon kit |
| LED2 | 0805 yellow | Amazon kit |
| LED3, LED4 | 0805 blue | Amazon kit |
| LED5, LED6 | 0805 red | Amazon kit |
| J1 | 3.81 mm 2-pin header | Rev C stock |
| J2 | Phoenix 1778777 | note 4 |
| J3, J5 | Phoenix 1778764 | DK 11-29 (15) |
| J4 | UJ2-AH-1-SMT-TR | DK 11-29 (10), note 5 |
| Plug, J1 | 3.81 mm 2-pin screw plug | Rev C stock |
| Plug, J2 | Phoenix 1778845 | Rev C stock |
| Plugs, J3, J5 | Phoenix 1778832 | DK 11-29 (20) |
| Case | base and well top | Form Now, note 6 |

1. U1: the footprint takes all three. No AM3GH has been on a board. Test-fit the first one dry against C1, D1 and C2, which stand 0.7 mm from the body the board was drawn for, and run that board on 24 VAC through the powered checks before fitting more. A recovered Traco must read TMR 3-4811WI or TEC 3-4811WI; the TMR 3-4811WIE needs a 150 mA load the node does not draw.
2. C2 is 100 µF 6.3 V in 1206. Rev C's 10 µF part does not go here.
3. D1: the board names an M7. The S1M is the same 1 A, 1000 V rectifier in the same SMA case.
4. J2: order 103217669 carries no 1778777. Use a header left from the Rev C builds, or order one a board.
5. J4: the footprint is drawn for the HRO jack and the UJ2 matches it by its drawing. Seat the first one dry and check that both pegs enter and the four signal pins lie on their pads.
6. The well top has a hole over each LED and takes no light pipe. The 18 Bivar PLPC2-500 on the order belong to the pipe top.
7. The LEDs are unbranded. Find each one's cathode with the meter's diode test before it goes on: the LED glows with the red lead on the anode.

## Assembly order

Work flattest to tallest. For each two-pad part, tin one pad, slide the part in against the molten tin, solder the other end, then reflow the first. Check the red dot on the drawing before soldering any part with a pad 1.

1. **U3, U2, U5, Q1.** U3 and U5 have 0.5 mm pitch and go on first, with solder paste and hot air. Lay a thin line of paste across each row of pads from a syringe, set the chip in it with its dot to pad 1, and heat at about 300 °C until the paste flows on every pin and the chip settles. Clear a bridge with flux and braid laid against the body. U5 goes on before the jack, whose pads end 0.45 mm from its upper row. U2 and Q1 take the iron. U2's marking must say DS2482 and -100.
2. **R1–R13, C3–C7.** R3 and R4 are the 0.1 % parts; keep them apart from R1 and R2. Each reference is printed beside its part.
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

1. **Base.** Fix the base to the air handler with VHB tape or with two #6 pan-head screws through its slots.
2. **Board into the top.** Lay the top face down on the bench. Hold the board with its parts toward the face and the USB-A jack at the notch for it, and press it down until all four hooks catch its back. The board then sits against the four pins with each connector in its notch and does not move in the top.
3. **Plugs.** With the top in the hand, plug in 24 VAC at J1, the Unico USB cable at J4, the supply-air sensor at J3, the return-air sensor at J5 and the 1-wire plug at J2. Mark the J3 and J5 plugs, which are alike.
4. **Close.** Lower the top onto the base until both latches click.
5. **Open.** Press the two paddles together and lift. The top comes away with the board and its plugs, and the back of the live board faces up for the powered checks.
6. **Board out of the top.** Pull the board straight out by its edges; the four hooks let go under a firm pull.
7. **Label.** The face pocket takes the 56.8 × 54.4 mm Rev D label, which the factory tool prints by default. For a unit that keeps its identity from a Rev C box, `airmaster_factory.py labels AM-0003` prints its label in this shape.

The drawing is generated by `python3 docs/airmaster/rev-b/air-handler-pico-assembly.gen.py revd` from the board file.
