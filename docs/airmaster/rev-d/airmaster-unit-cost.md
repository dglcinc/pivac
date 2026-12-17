<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# AirMaster Rev D: cost of one unit

Prices are US dollars, read on 2026-12-16 from the order pages at Digi-Key, Mouser, JLCPCB and Xometry, and from a JLCPCB assembly quote made the same day. One unit is a Rev D.1 carrier with its Pico W, its four plugs and the printed case. The four sensors, the label, solder and labour are outside every figure.

## Three ways to build one

| Route | Before fees | Landed |
|---|---|---|
| Hand build | $64.53 | about $71 |
| JLCPCB places all but four parts | $73.10 | about $95 |
| JLCPCB places everything | $74.85 | about $104 |

"Before fees" is the sum of the prices paid or quoted. "Landed" adds tariff, duty and sales tax, and JLCPCB's shipping; it leaves out the $8.49 that Digi-Key and Mouser each charge to ship an order. The JLCPCB landed figures are estimates (note 4 under the assembly table).

A hand build is cheapest at five units. JLCPCB charges $68 to $70 an order in setup, stencil and feeder fees, which is $14 a board at five, and customs duty falls on the whole assembled value.

## Hand build

| Item | Per unit | Basis |
|---|---|---|
| Parts, 23 lines | $37.86 | Latest price paid |
| LEDs, six | $0.60 | Estimate, note 1 |
| Bare board | $0.38 | JLCPCB order of 11-22 |
| Case | $25.69 | Xometry, half price |
| **Total** | **$64.53** | |

1. LEDs: the six 0805 LEDs come from an Amazon kit with no price on record. Ten cents each is the price of the Rev C LEDs (LTST-S220KGKT, Mouser, 11-11).
2. Landed: the parts carry about $2.00 a unit in tariff and 6.625 % sales tax, the board is $0.91 with its share of the order's shipping and duty, and the case is $27.39 with tax. That makes about $71.
3. At today's quantity-1 prices the parts are $40.41 and the board $0.80, which makes $67.50.

### Bare board

JLCPCB order W2026112311339626 of 2026-11-22 held five boards and three JLC3DP case sets.

| Line | USD |
|---|---|
| Five boards, `ahpd-board-gerbers_Y8` | 1.91 |
| Three bases | 8.49 |
| Three tops | 15.84 |
| Shipping, UPS Express Saver DDP | 18.59 |
| Customs duties and taxes | 10.42 |
| Duty and tax disbursement fee | 4.44 |
| Sales tax | 2.97 |
| **Order total** | **62.66** |

The boards are FR-4, two layers, 65.4 × 56 mm, 1.6 mm, blue, HASL with lead. They are 7.3 % of the merchandise, so their share of the other charges is $2.65, and a board lands at $0.91. JLCPCB's quote page asks $4.00 for the same five boards today, or $2.00 through its desktop app.

### Case

Xometry order 116435-15003, confirmed 2026-12-07, is six sets in black MJF nylon 12, vapor smoothed, under the half-price code HOLIDAY2026.

| Line | USD |
|---|---|
| Six `airmaster-top-well-d1.step` | 161.16 |
| Six `airmaster-base-d1.step` | 147.06 |
| Discount | −154.11 |
| Shipping | 0.00 |
| Tax | 10.21 |
| **Order total** | **164.32** |

A case is $25.69 before tax (top $13.43, base $12.26) and $27.39 with it. At full price it is $51.37.

### Parts

"Paid" is the unit price on the latest order that held the part, at the quantity bought. "Today" is the lower quantity-1 price of the two sellers on 2026-12-16, from a seller with stock. DK is Digi-Key and M is Mouser.

| Ref | Part | Qty | Paid | Today |
|---|---|---|---|---|
| U4 | SC0918 | 1 | 6.00 M | 6.00 M |
| U3 | ADS1115IDGSR | 1 | 5.59 DK | 7.08 DK |
| U2 | DS2482S-100+T&R | 1 | 3.57 DK | 1.81 M |
| U5 | FSUSB42MUX | 1 | 0.618 M | 0.81 M |
| Q1 | DMG2305UX-13 | 1 | 0.229 M | 0.40 M |
| U1 | AM3GH-4805SH30LPZ | 1 | 9.67 DK | 9.67 DK |
| R1, R2 | RC0805FR-074K7L | 2 | note 5 | 0.10 |
| R3, R4 | RT0805BRD0710KL | 2 | 0.073 M | 0.12 |
| R5–R10 | ERJ-6ENF2200V | 6 | 0.032 M | 0.12 |
| R11 | RC0805FR-07100KL | 1 | 0.013 M | 0.10 M |
| R12 | RC0805FR-0722KL | 1 | 0.013 M | 0.10 |
| R13 | RC0805FR-0733KL | 1 | 0.013 M | 0.10 |
| C1 | UUD1H470MCL1GS | 1 | 0.41 DK | 0.61 M |
| C2 | CL31A107MQHNNNE | 1 | 0.441 DK | 0.67 DK |
| C3–C7 | CC0805KRX7R9BB104 | 5 | 0.069 DK | 0.18 DK |
| F1 | 1812L020/60DR | 1 | 0.566 DK | 0.74 DK |
| D1 | S1M-E3/61T | 1 | 0.202 DK | 0.33 |
| D2 | SMAJ43CA | 1 | 0.269 DK | 0.29 DK |
| J1 | 1803277 | 1 | note 6 | 0.73 |
| J1 plug | 1803578 | 1 | note 6 | 2.11 |
| J2 | 1778777 | 1 | 1.01 DK | 1.01 |
| J3, J5 | 1778764 | 2 | 0.70 DK | 0.70 |
| J4 | UJ2-AH-1-SMT-TR | 1 | 1.183 DK | 1.21 M |
| J2 plug | 1778845 | 1 | 1.065 DK | 1.30 |
| J3, J5 plugs | 1778832 | 2 | 0.94 DK | 0.94 |
| | **One unit** | | **37.86** | **40.41** |

1. U4: Mouser adds $0.66 tariff to each Pico W. Digi-Key charges $7.65 and $0.57.
2. U3: Mouser lists $6.55 with none in stock until 2027-03-04. Digi-Key charged $5.59 each for three on 11-29 and 12-11, and $7.08 for one today.
3. U2: Mouser's page says the part will not be restocked once its 11,157 are sold.
4. U1: Digi-Key has two in stock. The Traco TMR 3-4811WI is $25.10 at Mouser and $26.21 at Digi-Key, which adds $15.43 a unit. The TEC 3-4811WI was $16.65 at Digi-Key on 11-10.
5. R1, R2: no order since 10-24 holds this part; the Paid total uses today's $0.10.
6. J1 and its plug: the bench parts came from Amazon with no part number. Both columns use Digi-Key's price for the Phoenix parts.
7. C2: neither seller has stock; $0.67 is Digi-Key's backorder price.
8. Q1 and R11 are out of stock at Digi-Key.

The orders read:

| Seller | Order | Date | Parts | Tariff | Total |
|---|---|---|---|---|---|
| Digi-Key | 103502010 | 12-11 | 71.58 | 1.94 | 87.44 |
| Digi-Key | 103217669 | 11-29 | 136.54 | 8.51 | 172.78 |
| Digi-Key | 102840140 | 11-10 | 69.13 | 8.09 | 97.25 |
| Digi-Key | 102617558 | 10-31 | 95.03 | 5.32 | 116.05 |
| Mouser | 282964750 | 11-12 | 39.85 | 2.78 | 51.12 |
| Mouser | 282946193 | 11-11 | 13.11 | 0.83 | 27.93 |
| Mouser | 282924401 | 11-10 | 39.60 | 2.88 | 56.47 |

Tariff by line, from a Digi-Key cart of one unit's parts: 44 % on J1, 25 % on J4 and D2, 7.5 % on the Pico W and C1, 9 % on C2, the J1 plug and the resistors, 3 to 6 % on the PTSM headers and plugs, and none on U1, U2 and U3. The fourteen lines Digi-Key accepted came to $37.67 with $1.79 tariff, $8.49 shipping and $3.18 tax.

## JLCPCB assembly

Both quotes are for five boards from `ahpd-board-d1-gerbers.zip`, `ahpd-board-d1-jlc-bom.csv` and `ahpd-board-d1-jlc-cpl.csv`, top side, on the Standard service. The quote page offers no Economic service for this board, and it adds edge rails because the board is under 70 mm.

| Charge | Everything | All but four |
|---|---|---|
| Bare boards | 4.00 | 4.00 |
| Setup | 25.75 | 25.75 |
| Stencil | 8.27 | 8.27 |
| Components | 134.30 | 49.82 |
| Feeder loading | 35.65 | 34.10 |
| SMT assembly | 1.78 | 1.39 |
| Hand soldering | 3.61 | 0.00 |
| Manual assembly | 0.74 | 0.00 |
| Packaging | 0.50 | 0.50 |
| **Five boards** | **214.61** | **123.83** |
| **One board** | **42.92** | **24.77** |

1. Everything: JLCPCB has no stock of the USB-A jack (J4, U-A-24SS-W-1), so it places 25 of the 26 lines and J4 is fitted by hand.
2. All but four: U4 (Pico W), U1 (converter), J1 (24 VAC header) and J4 are left off and fitted by hand. Those parts cost $17.58 from the distributors: $6.00, $9.67, $0.73 and $1.18.
3. JLCPCB's dearest lines for five boards: Pico W $63.82 ($12.76 each against $6.00 at Mouser), URB4805S-3WR3 $17.83, DS2482S-100 $12.98, the two 1778764 headers $12.12, 1778777 $7.82, ADS1115 $5.88.
4. Landed: the estimate adds duty at 40 % of the merchandise, the $4.44 disbursement fee, $30 shipping and 6.625 % tax. JLCPCB's four shipped orders since 10-20 paid 35 to 50 % in duty and $19 to $36 in shipping. That is about $351 for everything ($70 a board) and $218 for all but four ($44 a board). The checkout page gives the real figures.
5. U1 on the JLCPCB BOM is the URB4805S-3WR3, which is still to be tried on the half-wave rail (the plan's check 2).

| Per unit | Everything | All but four |
|---|---|---|
| Assembled board | 42.92 | 24.77 |
| Parts fitted by hand | 1.18 | 17.58 |
| Four plugs | 5.06 | 5.06 |
| Case | 25.69 | 25.69 |
| **Total** | **74.85** | **73.10** |

The plugs are the J1 screw plug, one 1778845 and two 1778832, which JLCPCB does not fit.
