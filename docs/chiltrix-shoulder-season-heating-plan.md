<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# Chiltrix shoulder-season heating — plan

**Date:** 2026-09-07.
**Status:** the HZ-432 is configured (heat pump, dual fuel, conventional thermostats) and the
`HPHEAT` relay is wired, proven in the panel's test mode and monitored on the Pi under the same
name, all on 8 September
2026, and `HPCOOL` fitted on 14 September with the `H`-`COM` pair moved to it, so the block now
runs as option 2, and the C7089U1006 outdoor sensor is fitted. Still to do: the heating target
confirmed at 50 °C and the live-call proof in §5. The controls are read from the CX65 IOM (pp. 37–41, 67) and the HZ-432 installation guide
(69-2198).
**Goal:** heat the house from the Chiltrix CX75 when outdoor air is mild, from the NTI Ti-200 boiler
when it is cold, and let the changeover happen on its own with a manual override.

## 1. What the plant already allows

Source selection on the primary is only which pump runs. Each source carries its own circulator
into the header: the boiler's UP26-99F puts the boiler in circuit, and the Taco 0015 puts the
buffer tank in circuit. In cooling the Taco runs and the primary passes through the tank; in
heating today the boiler pump runs and the primary bypasses the tank for the boiler loop. Run the
Taco with the Chiltrix in heating mode and the tank is back in circuit, so the Chiltrix heats the
house through the buffer exactly as it cools it. No valve moves and no pipe changes.

The zone side is unchanged too. The HZ-432 opens each zone's valve and starts its secondary pump
on a call of either kind, and all five zones take hot water in winter, kitchen and great room
through their M3036 hydronic modules. Loop B carries three coils in heating and wants HIGH, which
is already on the seasonal list.

Two consequences follow from the geometry. The tank is a 37 gallon thermal mass at 304 BTU/°F,
so a mode change is not instant: moving it between the 50 °F cooling target and the 122 °F heating
target is about 24,000 BTU, 25 to 45 minutes of Chiltrix output before the first heat call gets hot
water; §7 prices it. And in heating the loop-probe offsets belong to the 140 °F column in the `config.yml`
comment rather than the 45 °F values that are live, and every ΔT on the loop panel inverts sign.

## 2. The Chiltrix side

The CX75 is a reversible heat pump rated 72,000 BTU/hr and COP 4.57 at 47 °F ambient, and it has
never heated here: register 141 reads mode 0 and register 143 holds a 50 °C heating target it has
not been asked to reach. Its external-control interface is the `C`-`H`-`COM` dry-contact block on
the main board, `DIN7` for cooling and `DIN6` for heating, enabled by `P111`. The panel shows
`P111` enabled, and register 111 does not track it: it read 0 before, during and after a three-minute
disabled window on 8 September 2026 with three polls inside it, so the panel is the only reference
for this setting. With the block enabled it behaves as a single-stage heat-pump thermostat input
in one of two ways, chosen by relay type:

| Option | Relays | Behaviour |
|---|---|---|
| 1 | normally open | Closing `H` puts the unit in heating and runs it to the heating target; closing `C` does the same for cooling; both open is standby, and the tank drifts between calls. Chiltrix names this as a shoulder-season choice |
| 2 | normally closed | The unit stays in its last commanded mode and maintains the tank at target between calls, so the first call gets hot water at once |

The block has four states, drawn on IOM p. 40: both contacts open is standby, `C` alone is
cooling, `H` alone is heating, and both closed hands the mode to the wired controller. Option 2
is two normally closed relays, one per contact, each opened by the thermostat's call for the
other mode. On this plant the relays are driven by the HZ-432's `O` and `B`, which are
changeover-valve outputs: the panel holds `O` for as long as it is in cooling mode and `B` for as
long as it is in heating mode, call or no call, to spare a reversing valve the wear of cycling.
So the chiller sees `C` alone throughout cooling mode and `H` alone throughout heating mode, the
panel does the latching, and both contacts are closed only when the panel is in neither mode,
where the controller keeps its last mode. Either way the unit holds the mode of the last call and
maintains the tank on its `P12` band until the panel changes mode. This plan wires option 2. Under option 1 a satisfied heat call drops the unit
to standby and the tank coasts, which is tolerable, but a single relay driven by `B` can only ever
show the chiller one contact closed, and with `C` on its resting pole every satisfied heat call
commands cooling: the 8 September test ended with the unit back in mode 0 within a minute and 36
minutes and 1.13 kWh spent re-chilling the tank (§7). Option 2 pays the swing only when the
thermostats change their mind. A short zone call under option 2 also finds the tank already at
temperature, which matters for the kids' room and its ten-minute cycles.

Today `HPHEAT`'s normally closed pole holds `C` closed at rest and its normally open pole closes
`H` while `B` is energised, which is why `C64` reads 1 with `HPCALL` open and the compressor starts
with `HPCALL` open on 16 % of its starts. The `C` side of option 2 is therefore already wired: the
pole opens `C` on a heating call. The `H` side is what §4 adds.
Register 143 sets the heating target, whole °C. Start at 50 °C (122 °F), which is where the
unit's own `P72` caps it and the most the coils can be given, so the first heating test is
unambiguous: a zone that cannot hold at 50 °C is a balance-point problem. Step down afterward if
the zones hold with runtime to spare; each °C of water is worth about 2 to 3 % of COP, and the
coils give up about 4 % of output per °C on the way down. Chiltrix support's advice (16 September
2026) is to take the target well below 40 °C, as low as the rooms allow, since every degree off the
tank saves compressor work and standby loss alike; on these coils the floor is the water
temperature that still carries the load at the balance point. The target stays at 50 °C (decided
16 September 2026) until the first heating weeks show the zones holding with runtime to spare.
Register 143 is read/write over Modbus, so a Pi-side schedule could hold a low standby target below
the balance point and raise it for the shoulder season; pivac stays read only (function 03) until
such a write path is designed and tested. Heating AU mode (register 145, with `P48` capping the curve at 45 °C and `P49` an
offset) floats that target with outdoor air and is worth enabling once a fixed target has run a
few days. `P42`/`P43` auto switch-over cannot be combined with `C`-`H`-`COM` and stays off. `P08`
reads 1, DHW disabled, so a mode change carries no DHW state with it.

What the coils will deliver is the constraint that makes this shoulder-season only. Unico's
hydronic ratings assume 140 to 180 °F water, and a heating coil's output scales roughly with the
water-to-air temperature difference, so 120 °F water into a 70 °F room delivers about 70 % of the
140 °F rating and 110 °F water about 55 %. The Chiltrix's own capacity also falls with outdoor
temperature. The balance point in §3 is where those two curves cross the house's load, and it will
find itself by observation.

## 3. The decision point: HZ-432 dual fuel

The HZ-432 already contains the changeover logic, and this plan uses it rather than building one.
Configured as a heat pump system with dual-fuel operation, the panel calls the heat pump on `Y1`
with `B` energised for heating above an outdoor balance temperature, and calls the fossil
stage on `W1/E` below it. The relevant settings, from the installation guide:

| Setting | Range and default | Use here |
|---|---|---|
| System type | CONV / HEATPUMP | HEATPUMP |
| Compressor stages | 1 / 2 | 1 |
| Dual fuel operation | NO / YES | YES; requires the C7089U1006 wired outdoor sensor |
| Dual-fuel heat stages | 1 / 2 | 1, the boiler |
| Zone thermostat type, per zone | HTPUMP-O, HTPUMP-B, CONVENTIONAL | CONVENTIONAL: the Prestige IAQ zones are wired as heat/cool thermostats and the panel does the changeover |
| Dual fuel changeover | OT / OT+MULTISTG | OT, read on the panel 2026-11-14. OT+MULTISTG, where a second-stage heat call hands the panel to the boiler for at least an hour, needs compressor stages 2 (§8.1) |
| OT balance temperature | 0 to 50 °F, default 30 | 40 °F since 2026-11-25. The panel calls the boiler when RedLink reads 35 to 37 °F, just above the 32 to 34 °F where the load meets the chiller's capacity (§8.1) |
| Changeover delay | 15 to 180 min, default 30 | 30 |
| Auto changeover delay | 15 / 20 / 30 min | 30, the arbitration when one zone calls heat and another cool in the same hour |
| Emergency Heat | button on the panel | Forces the boiler regardless of outdoor temperature |

Winter conversion is then a number or a button: raise the balance temperature to 50 °F, or press
Emergency Heat, and the boiler carries the house. Spring is the reverse. Nothing is rewired
between seasons.

The alternative, kept for the record, is a selector relay in the CDP where `W1` leaves the panel:
de-energised it passes the call to the boiler as today, energised it passes it to a relay that
closes the Chiltrix `H` contact and runs the Taco, with the coil driven by a manual switch or a
Shelly 1 Mini that pivac commands from the RedLink outdoor temperature. It fails to the boiler and
it needs no panel reconfiguration, but the balance point, the cannot-keep-up fallback and the
override would all have to be built, and the automated version puts software on the heating path.
The panel does all three already.

## 4. Wiring

The HZ-432's `Y1` drives the `HPCALL` relay (named `CHIL` until 15 September 2026), whose poles
run the Taco, enable the calling zones' secondary pumps and feed the Pi input on BCM 25; its `W1`
drives the `BLR` relay, which carries the boiler call and the Pi input, with the zone valves locked
out while `DHW` and `W1` call together (§4.1); its `B` drives `HPHEAT`, whose
normally closed pole holds the chiller's `C`-`COM` closed and opens it while `B` is energised;
and, since 14 September 2026, its `O` drives `HPCOOL`, whose normally closed pole holds `H`-`COM`
closed and opens it while `O` is energised. The two pairs from the chiller are two pairs,
`C`-`COM` on `HPHEAT`'s pole 1 and `H`-`COM` on `HPCOOL`'s, both `COM` conductors on the block's
one `COM` terminal. The jumpers Chiltrix ships on the block are out and `P111` is enabled. The
panel holds `O` through cooling mode and `B` through heating mode (confirmed 14 September 2026:
`HPCOOL` read 1 without a break through calls and idle while `HPCALL` cycled), so one contact stays
open for as long as the panel is in a mode, and both are closed only when it is in neither.

| Signal | Source | Does |
|---|---|---|
| `Y1` | HZ-432 equipment terminal | Energises the `HPCALL` coil, as today: the Taco and the calling zones' pumps run on any heat-pump call, heating or cooling. `HPCALL` no longer touches the chiller |
| `B` | HZ-432 equipment terminal, held for as long as the panel is in heating mode (25.6 VAC on `Y1` and `O` with `B` dark on a cooling call, `B` energised in the panel's Checkout heat-stage test, 8 September 2026) | Energises `HPHEAT`; its normally closed pole opens `C`-`COM`, leaving `H` alone: heating |
| `O` | HZ-432 equipment terminal, held for as long as the panel is in cooling mode (1 without a break on `HPCOOL` through calls and idle, 14 September 2026) | Energises `HPCOOL`; its normally closed pole opens `H`-`COM`, leaving `C` alone: cooling |
| neither | The panel in neither mode, as after a power-up before any call | Both contacts closed: the controller keeps the mode it last held and maintains the tank |
| both | Only if the panel raised `B` and `O` together, which it does not | Both contacts open: standby. Harmless |
| `COM` | chiller | Return for each contact, dry, no voltage applied; each pair carries its own `COM` conductor to its relay's pole 1 common |
| `W1/E` | HZ-432 | Energises the `BLR` relay: boiler call and the Pi input. §4.1 gates it through the `DHW` relay |
| `HPHEAT` spare pole | | J3.3 on the I/O board, BCM 24, as `HPHEAT`: 1 while the panel is in heat-pump heating mode |
| `HPCOOL` spare pole | | The `SP-C` channel, J4.2 on the perfboard, BCM 13, as `HPCOOL`: 1 while the panel is in cooling mode, so all summer. On the rev A board `SP-C` ends on the J8 pads, so at the swap the wire goes to J4.3 `SP-D` and the config pin to 19 |

A lost `O` lead leaves the chiller in its last mode and never commands cooling; a lost `B` lead
never commands heating. Neither runs anything it should not. `HPHEAT` was fitted and proven
against `B` on 8 September 2026 and `HPCOOL` on 14 September, when it read 1 in Signal K against
a live cooling call with `HPCALL` 1 and `HPHEAT` 0.

Both relays are Magnecraft 782 series 4PDT ice cubes with 24 VAC coils in 70-782EL14-1 sockets.
The socket's terminals, from its datasheet (Schneider legacy general purpose relays, socket
specifications p. 62): normally closed 1 to 4, normally open 5 to 8, common 9 to 12, coil 13 (A1)
and 14 (A2), with the poles in columns 1·5·9, 2·6·10, 3·7·11 and 4·8·12. Pole 1 carries the
chiller contact and pole 2 the Pi input; poles 3 and 4 are spare. The socket's coil bus jumpers
link A1 and A2 across neighbouring sockets: the A2 side may carry the shared 24 VAC common, and
**the A1 side must not be fitted**, since the two coils are driven by different terminals.

| Socket terminal | `HPHEAT` | `HPCOOL` |
|---|---|---|
| 13 (A1, coil) | HZ-432 `B` | HZ-432 `O` |
| 14 (A2, coil) | HZ-432 `C`, 24 VAC common | HZ-432 `C`, 24 VAC common |
| 9 (pole 1 common) | `COM` conductor of the `C` pair | `COM` conductor of the `H` pair |
| 1 (pole 1 normally closed) | Chiltrix `C` | Chiltrix `H` |
| 5 (pole 1 normally open) | nothing | nothing |
| 10 (pole 2 common) | I/O board `COM` (J3.4) | I/O board `COM` (J4.4) |
| 6 (pole 2 normally open) | I/O board J3.3, `HPHEAT`, BCM 24 | I/O board J4.2, `SP-C`, `HPCOOL`, BCM 13 |
| 2 (pole 2 normally closed) | nothing | nothing |
| 3, 4, 7, 8, 11, 12 | spare | spare |

![HPHEAT and HPCOOL wiring on 70-782EL14-1 sockets](hpheat-hpcool-wiring.svg)

The `C`-`H`-`COM` block takes dry contacts only; the IOM warns against applying voltage to it, and
both pole 1 contacts meet that. `P112`, the on-board auto switch-over, shows disabled for both
heating and cooling on the panel and stays that way, since it cannot be combined with
`C`-`H`-`COM` control. The freed `Y2FAN` relay in the CDP is a plain 24 VAC relay and can serve as
`HPCOOL` if a second 782 is not to hand; `Y2ON` is a timer relay and cannot.

### 4.1 The DHW bridge: the tank covers a heat call the boiler refuses

As built, `W1` reaches the boiler through the `BLR` relay whatever the boiler is doing. The Ti-200
serves DHW or space heat and never both, so a `W1` that arrives during a DHW call is refused at the
boiler, and the CDP locks the zone valves out while `DHW` and `W1` call together so that no cold
water circulates through the coils in the meantime. `BLR` on the Pi reads `W1` upstream of all of
this, which is why the record holds refused calls: 38 of them in the two weeks from 30 March to
13 April 2026, 8 to 39 minutes long and most 12 to 15, through which the Sentry's circulator LED
stayed dark and its aux circulator LED, the DHW pump, stayed lit. The header is isolated from the
boiler for the whole of such a call. The gap is the DHW call itself; the Ti-200's DHW priority time
limit does not shorten it, because the boiler never accepts the space-heat call.

The change moves the gate from the zone valves to `W1`. `W1` goes to the boiler through a normally
closed pole of the `DHW` relay, so the boiler is never offered a call it will refuse. The normally
open contact of the same pole carries the refused call, `W1` AND `DHW`, to a new relay `DHWX` whose
contacts parallel `HPCALL`'s, so the Taco and the calling zones' pumps run from the tank for the
length of the DHW call. The chiller, in heat mode under option 2, reheats the tank on its own band
as the zones draw it down.

`DHWX` must be its own relay. Driving the `HPCALL` coil from the gated `W1` would tie the coil node
to two panel terminals: on a bridged call `W1` would appear on `Y1`, and on a cool call during DHW
`Y1` would appear on `W1`, where the `BLR` relay would read it as a heat call and the zone-valve
lockout would act on it. Dry contacts paralleled contact for contact have no such path.

| Terminal | Connection |
|---|---|
| `DHW` relay, a changeover pole | common `W1` from the panel; normally closed to the `BLR` relay coil and the boiler call as today; normally open to `DHWX` coil A1 |
| `DHWX`, Magnecraft 782 with 24 VAC coil in a 70-782EL14-1 socket | A2 to the panel's `C` common; the socket's A2 bus bar may be fitted, the A1 bar must not, since a neighbouring socket's A1 is `B` or `O` |
| Pole 1 | across `HPCALL`'s contact on the Taco 503 zone controller's input, so either relay starts the 0015 and the calling zones' pumps. Wired 15 September 2026 |
| Pole 2 normally open | I/O board J4.3 `SP-D`, BCM 19, published as `DHWX`: 1 while the tank is covering the boiler. Wired 15 September 2026; SwitchBank order 11 |
| Inhibit | a switch in series with `DHWX` A1, opened with the controller in §9's out-of-service procedure |

If the `DHW` relay has no free changeover pole, a second relay with its coil in parallel with
`DHW`'s supplies one. Keep the `BLR` coil upstream of the gate: `BLR` then keeps meaning `W1`, the
record keeps showing refused calls as it does now, and `DHWX` marks the bridged ones. With `W1`
blocked at the boiler the zone-valve lockout no longer protects anything against the boiler, and it
must not act during a bridged call, so it goes; what it protected against remains in one case, a
bridged call against a tank at room temperature with the controller off for the winter, and the
inhibit switch covers that. A Shelly 1 Mini in the same position, commanded by pivac from register
140, would automate it and fail to no bridge, which is harmless.

Capacity is adequate. The house needs about 50 kBTU/h of output at 20 °F, the CX75 makes 40 to 45
kBTU/h there, and the tank's 11 °F band holds 3,300 BTU, so a 30-minute call is covered on all but
the coldest nights. `HPCALL` stays de-energised on a bridged call, so the Pi sees `BLR` 1, `DHW` 1, `HPCALL` 0 and
`DHWX` 1, and `LoopDelta` gates the primary on either relay.

The relay went in on 15 September 2026. A bench test at 22:05 that evening moved the boiler call to
`DHWX` on a DHW call and started the Taco; the pulses were seconds long, so the 1-minute record
cannot show whether the zone valves opened. The first real call, below the balance point with a heat
call and a DHW call together, should show `DHWX` 1 and `ZV` 1 with `BLR` 1 and `DHW` 1, `IN`
climbing toward the tank temperature within a minute, and the chiller restarting on its band.

Where it pays: above the balance point the panel raises `Y1` and no `W1`, so the bridge is idle and
DHW blocks nothing. It engages when the panel is on the boiler with the chiller on: the second-stage
hour under `OT+MULTISTG`, the changeover delay, or a day near the balance point. Below the balance
point with the controller off it does nothing, and §9 prices keeping the chiller on for it.

## 5. Sequence

1. On the Chiltrix panel, read `C63` (the `H` contact) and `C64` (the `C` contact). Today `C64`
   is 1 and `C63` is 0 at rest and they swap while `B` is energised; after the §4 rewire both read
   1 at rest, `C64` drops to 0 on a heating call and `C63` drops to 0 on a cooling call. That
   proves the contacts register. The IOM's own preconditions for relay control (p. 40) are met or
   become so here: DHW is disabled at `P08`, `P112` auto
   switch-over is off, `P111` is enabled, and each mode's target is set from the controller
   before the relays are relied on. Use the Mode button to enter heating, confirm the heating
   target at 50 °C, return to cooling, and read register 143 back through
   `hvac.chiller.chiltrix.heatingTarget`. The IOM adds that the controller's schedule timers are
   unavailable under relay control, which changes nothing here.
2. The C7089U1006 outdoor sensor is fitted to the HZ-432 (14 September 2026). Make the two
   changes that need no panel work: Loop B to HIGH, the 140 °F loop-probe offsets swapped in.
3. `HPHEAT` is wired per §4 and proven with the HZ-432's test mode. Its spare pole is on J3.3,
   BCM 24, and publishes as `electrical.ac.switch.utility.HPHEAT` since 8 September.
4. `HPCOOL` is fitted per §4 (14 September 2026), `13: outname: HPCOOL` is in the GPIO block of
   `/etc/pivac/config.yml`, its `order` is 5 in `~/.signalk/baseDeltas.json`, and it publishes as
   `electrical.ac.switch.utility.HPCOOL`, reading 1 for as long as the panel is in cooling mode.
   Still to confirm on the panel: in cooling mode `C64` reads 1 and `C63` 0, with or without a
   call; the first heat call swaps them, `HPCOOL` drops to 0 and `HPHEAT` rises to 1, and they
   stay swapped after the call ends with register 141 holding 1.
5. Reconfigure the HZ-432 per §3 and prove the heating side of the changeover with a real
   call: with the outdoor sensor reading above the balance temperature, a zone heat call should
   put 24 VAC on `Y1` and `B` and none on `W1/E`; with Emergency Heat pressed, 24 VAC on `W1/E`
   and none on `Y1`. Checkout steps 11 to 14 show which terminals each zone thermostat raises.
6. Force one heating call on a mild evening and watch four things: register 141 goes to 1, the
   Taco runs on `HPCALL`, the boiler stays quiet on `BLR`, and `UBT` climbs toward the target with
   loop supply following it after the tank lag.
7. Hold each balance temperature for a week of cold nights and read the record: zone droop,
   second-stage calls, and the Chiltrix's runtime and COP against outdoor temperature decide
   whether it moves.

## 6. pivac and the dashboards

The Modbus feed already publishes everything the changeover shows: `operatingMode`,
`heatingTarget`, `inletTemp`, `outletTemp`, `compressorHz` and `startupFlow`, which works in
heating as it does in cooling because the pump-only plateau precedes every start. `HPHEAT` and `HPCOOL` join
the relay roster and the Relays panel. `pivac.LoopDelta` needs no change to gate, since `HPCALL`
closes on either call, but every ΔT it publishes reads negative in heating under the warm-minus-cold
convention; the panel's soft limits already allow it. The `chiltrix-pump-only-flow-low` and
`chiltrix-zero-flow` rules stay armed and mean the same thing. `P59` and the E14 exposure are
cooling-only and do not apply.

A heating COP falls out of the same energy balance the assessment uses in cooling: chiller output
from registers 213, 281 and 205 over the Emporia CT, with the tank term reversed in sign. The
record from 15 to 27 September 2026 gives 3.4 to 4.1 between 45 and 60 °F ambient with a 120 °F
return (`docs/chiltrix-modbus.md`, Measured heating performance), and §8 prices heat with it. At
today's prices only capacity and comfort set the balance point.

## 7. The cost of a changeover

Every changeover moves the buffer tank between the two targets, and the tank does not drift far
enough between calls to shorten the trip. Its 2" of polyurethane on about 27 ft² of shell gives a
UA near 2 BTU/hr·°F, perhaps 4 with the fittings and primary piping, so the time constant is about
three days and an overnight idle moves it 5 to 8 °F. The full swing is therefore paid at every
changeover.

The mass the chiller has to move is 304 BTU/°F for the tank, about 5 gallons in the exchanger and
primary piping, and the calling secondary loop, which the first call brings into circuit: 200 ft of
1¼" PEX holds about 9 gallons. Call it 350 to 400 BTU/°F. Cooling holds the tank between 43 and
53 °F and heating targets 122 °F at the return.

| Direction | Swing | Chiller output | Compressor time | Electricity | At 18 ¢/kWh |
|---|---|---|---|---|---|
| Cool → heat, 48 → 122 °F | 74 °F | 26,000 to 29,000 BTU | 30 to 45 min | 2.3 kWh (2.0 to 2.8) | 41 ¢ (36 to 50) |
| Heat → cool, 122 → 45 °F | 77 °F | 27,000 to 30,000 BTU | 25 to 40 min | 1.6 kWh (1.4 to 1.9) | 29 ¢ (25 to 34) |

The output rate assumes the inverter runs near its ceiling against a 70 °F error: cooling has
measured 55,400 BTU/hr at p99 and 3,740 W peak, and in heating the 72,000 BTU/hr rating is at
47 °F ambient and cooler water than 122 °F, so 40,000 to 55,000 BTU/hr is the working range,
stretched by defrost below about 45 °F outdoor. Measured output with the tank at temperature is
53 to 55 kBTU/h at a COP of 3.4 to 4.1 between 45 and 60 °F ambient, and 68 kBTU/h at a COP of 6.8
while the return is under 95 °F. Cooling is priced at
the measured EER of 16.8 above 2,500 W, and the first part of a pull-down runs better than that
because warm return water raises evaporator capacity.

A shoulder day that heats in the morning and cools in the afternoon pays both, about 3.9 kWh or
70 ¢. The chiller averaged about 17 kWh a day, $3.06, over the clean cooling week (1,492 W mean
running at 47 % duty), so two changeovers a day cost a quarter of a summer day's chiller
electricity on days whose own load is small. The HZ-432's 30 minute changeover delay is the only
thing rationing this. If the record shows changeovers on most shoulder days, widen the deadband or
lengthen the delay on the panel, or hold one mode for the day.

The first call after a changeover feels the pull-down. The zone fan runs throughout, and a coil's output
scales with the water-to-air difference, so in heating it delivers nothing until the water passes
room temperature, about 10 minutes in, and about half its 122 °F output once the water reaches
100 °F, around 20 minutes in. Going to cooling the coil is useful within a few minutes because the
tank passes 70 °F early on the way down.

Two things would change these numbers. The heating target is assumed to be a return-water target
like register 142; step 1 of §5 reads register 143 back. Pulling 122 °F glycol through the
evaporator on the first cooling call may trip a high-inlet limit in the cooling logic, and neither
the IOM notes here nor the Modbus record shows one, so watch `r284` and `operatingMode` on the
first heat-to-cool changeover. The pull-down rate is an estimate until a changeover is measured
with the zones quiet.

The first measured changeover, on 2026-09-08 at 70 °F ambient, ran a partial swing: 14 minutes of
heating at 55–60 Hz and 0.45 kWh moved the return from 51 to 77.5 °F with the supply at 86 °F, about
85 kBTU/h from 3.2 kW, above the 40,000 to 55,000 BTU/hr working range assumed above because the
water was still cool. The trip back from 77.7 to 44.6 °F took 36 minutes and 1.13 kWh, 0.034 kWh
per °F of swing against the 0.021 in the table, with zones calling throughout, so the table's
cooling figure is a floor until a changeover is measured with the zones quiet.

### 7.1 Wrong-temperature water at a changeover, and the interlock that would stop it

The panel runs one mode at a time and holds the other mode's zone valves closed until the changeover, so hot water never reaches a cool-calling zone mid-mode. At the changeover itself the panel opens the calling zone's valve and raises `Y1` with the new mode terminal in the same instant, while the tank still holds the old mode's temperature for the 33 minutes the chiller takes to swing it; on 15 September 2026 the kids room took eight minutes of 100 to 118 °F water on a cool call. The HZ-432 has no water-temperature input and no setting that waits for one.

The `hz432-mode-changeover` rule (added 16 September 2026) counts these: one email and one Signal K notification per changeover, with the Relays panel showing which zone called. The remedy, if the wrong water proves to matter, is a water-temperature interlock on the `ZV` relay's coil signal, the single point every valve call passes through, selected by mode through the spare poles of the two mode relays. Nothing already wired moves.

**The interlock is deferred on measurement (22 September 2026).** The record from 8 to 22 September holds four heating episodes (the evenings and mornings of 8, 15, 16 and 22 September), eight changeovers with a zone calling through the swing, and four sub-two-minute blips from mains events and a pair of 6-minute panel flips on 16 September that started two chiller heat runs and delivered nothing. Wrong-side water (under 80 °F on a heat call, over 70 °F on a cool call) reached a calling zone for 3 to 25 minutes per changeover, 12 to 18 minutes on the heat side from a 47 to 56 °F tank and 11 to 26 on the cool side from a 124 to 126 °F tank. Integrated from the primary ΔT at the energy-balance flows of the assessment, the heat delivered in the wrong direction was 0.4 to 6.6 kBTU per changeover and about 17 kBTU in all, which the chiller then removed again for about 1 kWh, under $0.20 for the fortnight. The worst case was 22 September at 10:21, when the family room called for cooling one minute after the panel dropped heat mode and took 115 °F water for 14 minutes. No thermostat moved during any wrong-water window: every zone that took wrong water held its reading at the 1 °F resolution RedLink reports, so the droop the interlock would prevent is below what the thermostats can see. The master bedroom drifted 71 to 75 °F in the hour after the 15 September 09:04 changeover and 71 to 73 °F after this one, but it was not calling either time, both were sunny mornings on that side, and the zone that took the hot water held steady.

Two things in the same record matter more. In three of the four episodes the kids room called for cooling while the master called for heat on the same loop, so loop A carried 60 to 110 °F water through the kids coil on a cool call; the water was right for the master, so the interlock does nothing for it, and the setpoint-spread rules are the remedy. And every full swing costs 25 to 45 minutes of compressor time whatever the valves do, so the changeover count is the number to watch. Revisit when the shoulder season produces daily changeovers, or sooner if a thermostat moves a full degree inside a wrong-water window or a changeover lands with two zones calling opposite ways. The analysis is a per-changeover table of the relay edges (`HPHEAT`, `HPCOOL`, `HPCALL`, and `CHIL` for the history before 15 September), `IN`, `OUT`, the tank and loop probes, the chiller registers and the five zones' RedLink state, at one-minute resolution; `IN` reads basement ambient while the primary is idle, so a threshold crossing counts only while a call is on.

Both revisit conditions held in October 2026. The thermostats stay on Auto while the top storey needs daytime cooling for solar gain, and the panel changed over to cooling 24 times from 7 to 21 October; the master bedroom was the first cool caller on six of them, all between 09:58 and 10:52. On 21 October the master's cool call at 10:24 changed the panel over and took 105 to 110 °F water through its coil on the high fan for 18 minutes. Its supply air reached 109 °F, the return air rose from 75.6 to 77.5 °F on the air-handler node, and the thermostat moved from 75 to 77 °F at 10:44 as the cold water arrived (`docs/unico-cooling-assessment-and-tuning.md` §5.10). The interlock would have held that zone's valve for those 18 minutes, at the cost of the room drifting on the sun alone until the tank had swung.

**Parts.** One Honeywell L6006C1018 strap-on aquastat (SPDT, 65 to 200 °F, 5 to 30 °F differential, 8 A contacts) on the primary supply after the tank, set to about 70 °F with a 10 °F differential: `R`-`B` is closed while the water is under 70 °F and `R`-`W` while it is over 80 °F. It sells for $164 to $208. The Inkbird ITC-1000 (110 V version, $20) does the same job with two independent dry 10 A relay contacts and an NTC probe strapped to the pipe: with the target at 75 °F and both differentials at 5 °F its heating contact closes under 70 °F and opens at 75 (the `R`-`B` role) and its cooling contact closes over 80 °F and opens at 75 (the `R`-`W` role), and the two differentials are set separately, so the two-threshold refinement below costs nothing. It needs 120 V from a boiler-room outlet and an enclosure, and it carries no HVAC listing; a hung controller opens both contacts, which holds the valves on a heat-pump call while the boiler path still opens them, the safe direction. The Ranco ETC-111000 ($80 to $91) sits between the two and offers no saving. Gating the coil from the Pi's `IN` probe would be free and is ruled out: a pivac restart or a Pi outage would hold every zone valve, and the I/O boards have no output hardware.

The wire that feeds the `ZV` relay coil is lifted at the coil and becomes the source for four parallel paths back to that coil terminal; the coil's other side stays on 24 VAC common.

| Path | Contacts | Why |
|---|---|---|
| Cooling | aquastat `R`-`B` (under 70 °F) through `HPCOOL` pole 3 (sockets 11 to 7) | cold tank water to a cool call |
| Heat pump heating | aquastat `R`-`W` (over 80 °F) through `HPHEAT` pole 3 (11 to 7) | hot tank water to a heat call |
| DHW bridge | aquastat `R`-`W` through `DHWX` pole 3 (11 to 7) | the tank feeds a refused boiler call, and only when it is hot, which is the bridge's own condition |
| Boiler | the lifted feed through a spare pole of the `BLR` relay, no aquastat | the boiler loop bypasses the tank, so its water is never the wrong temperature, and the valves must open even when the tank is cold; the panel releases `B` when it sends a call to the boiler, so the heat-pump path cannot be relied on |

The aquastat's `R` takes the lifted feed. Put the aquastat on the primary supply after the tank and after the boiler loop's tee, so it reads whichever source is serving. If the `BLR` relay has no spare pole, a 24 VAC relay on `W1` in the CDP does the same job; the freed `Y2FAN` relay is a candidate. In cooling mode the coil is fed only while the supply is under 70 °F, in heat-pump heating only while it is over 80 °F, and after a changeover by neither path until the tank has swung, about 30 minutes. The Pi's `ZV` input reads the relay, so a held changeover shows as `ZV` 0 with `HPCALL` 1, and the calling zone waits for water of the right temperature instead of getting the wrong kind for eight minutes; the thermostat's droop over the wait is the whole cost. Pole 1's spare terminal on any of the mode relays shares its common with the Chiltrix contact and must not be used; poles 3 and 4 are the spares.

**Point-to-point.** Socket numbers are the 70-782EL14-1 layout: 9 to 12 pole commons, 5 to 8 normally open, 1 to 4 normally closed, 13 and 14 coil; pole 3 is the column 3·7·11.

| # | From | To | Purpose |
|---|---|---|---|
| 1 | The wire that feeds the `ZV` relay coil, lifted at the coil terminal | new terminal `FEED` | the call signal, before any gate |
| 2 | `FEED` | aquastat `R` | supplies both aquastat contacts |
| 3 | aquastat `B` | `HPCOOL` socket 11 (pole 3 common) | cold-water contact into the cooling gate |
| 4 | `HPCOOL` socket 7 (pole 3 NO) | `ZV` relay coil terminal (the one wire 1 was lifted from) | cooling path: `O` held and supply under 70 °F |
| 5 | aquastat `W` | `HPHEAT` socket 11 (pole 3 common) | hot-water contact into the heat-pump gate |
| 6 | `HPHEAT` socket 7 (pole 3 NO) | `ZV` relay coil terminal | heat-pump path: `B` held and supply over 80 °F |
| 7 | aquastat `W` (daisy-chained from wire 5) | `DHWX` socket 11 (pole 3 common) | hot-water contact into the bridge gate |
| 8 | `DHWX` socket 7 (pole 3 NO) | `ZV` relay coil terminal | bridge path: refused boiler call and the tank hot |
| 9 | `FEED` | `BLR` relay spare pole common | boiler path, no aquastat |
| 10 | `BLR` relay spare pole NO | `ZV` relay coil terminal | boiler path: `W1` at the boiler |

The `ZV` relay coil's other terminal stays on 24 VAC common. Wires 4, 6, 8 and 10 land together on the one coil terminal; a bus terminal beside the relay keeps that neat. Wires 3, 5 and 7 carry only the aquastat's contact current, so 18 AWG thermostat wire throughout. Aquastat strapped to bare copper with thermal paste under the sensing surface and insulation over it. Do not use socket 5 (pole 1 normally open) on `HPHEAT`, `HPCOOL` or `DHWX`: its common is the Chiltrix contact or the Taco input. Proof on the record after wiring: a changeover shows `HPHEAT` flipping, `HPCALL` 1 and `ZV` 0, then `ZV` 1 once `IN` crosses the aquastat threshold about 30 minutes later; a boiler call shows `BLR` 1 and `ZV` 1 at once.

**The loop pumps start from the valve end switches** (confirmed 16 September 2026), so holding the valves holds the pumps and nothing dead-heads during the swing. Two aquastats with independent thresholds (cool below 65 °F, heat above 95 °F) are the refinement if 70 to 80 °F water proves to matter.

## 8. Chiller or boiler: the price of heat

At $1.93 a therm and 18 ¢/kWh the Chiltrix heats the house for less than the boiler on every
shoulder day, and the margin only closes near 35 °F outdoor. The balance temperature is therefore a
capacity and comfort setting; price does not argue for handing mild days to the boiler.

The boiler side is measured. The Sentry record from 1 April to 20 May 2026 covers a full shoulder
season with every zone on the boiler. Integrating the gas input value through the manual's Ti200
conversion chart (page 48: a display of 40 is 25 kBTU/h in, 48 is 40, 65 is 65, 90 is 105, 240 is
199) at native sample resolution, with DHW-priority minutes excluded, gives a daily space-heating
input that tracks the RedLink outdoor mean:

```
gas input, kBTU/day = 1884 − 28.9 × T(°F)      38 days, residual sd 78, zero at 65 °F
```

Firing hours from the gas value and from the status word agree within 0.2 h on most days. The
boiler ran at minimum fire most of the time (median display 50, about 42 kBTU/h in), started 20 to
57 times a day with median runs of 9 to 11 minutes, and supplied 128 to 135 °F water on mild days
and 140 to 150 °F below 46 °F. DHW took a further 1.5 to 2.5 therms a day and stays on the boiler
in either mode, so the boiler never goes cold and its standby loss is sunk. The script is
`scripts/boiler-heat-by-outdoor.py`.

The comparison takes boiler efficiency at 90 % (AFUE 93.5, condensing returns at minimum fire, a
few points lost to cycling), boiler electricity as the UP26-99F at 197 W over the call hours plus
about 80 W of fan and controls while firing. The chiller's COP at 50 and 55 °F is measured, 3.6 and
3.9 at a 120 °F return (15 to 27 September 2026, `docs/chiltrix-modbus.md`); at 45 °F and below it
is the 4.57 rating at 47 °F with §2's 2 to 3 % per °C derate, which the measured band exceeds by
14 to 19 % where the two overlap. The chiller column includes the Taco 0015 at 90 W. Delivered
heat is the same in both columns.

| Outdoor | Heat delivered | Boiler gas | Boiler cost | Chiller COP | Chiller kWh | Chiller cost | Saving | Break-even gas |
|---|---|---|---|---|---|---|---|---|
| 55 °F | 265 kBTU | 2.95 therms | $5.94 | 3.9 | 20.4 | $3.67 | $2.27 | $1.17/therm |
| 50 °F | 395 | 4.39 | $8.85 | 3.6 | 33.0 | $5.94 | $2.91 | $1.27 |
| 45 °F | 526 | 5.84 | $11.77 | 2.9 | 54.2 | $9.76 | $2.01 | $1.59 |
| 40 °F | 655 | 7.28 | $14.68 | 2.7 | 72.4 | $13.03 | $1.65 | $1.70 |
| 35 °F | 786 | 8.73 | $17.60 | 2.4 | 97.6 | $17.57 | $0.03 | $1.93 |

Per 100 kBTU delivered the boiler costs 1.11 × P + $0.10 and the chiller $5.28 ÷ COP + $0.04, so
the break-even gas price is $4.76 ÷ COP − $0.05 and, at $1.93, the chiller wins at any COP above
2.4. The saving is $2 to $3 a day through the 45 to 55 °F band, and a 46 °F day costs about $10 on
the chiller against $12 on gas; either is three to four times a summer cooling day.

Three things move the chiller's column. The heating target is the lever: each °C below 50 °C is
worth 2 to 3 % of COP, so the 45 °C that heating AU mode settles at on a mild day raises COP by
10 to 15 % and widens the saving. A day that both heats and cools adds the 70 ¢ changeover from
§7, which takes a third of the saving on such a day. From 22 to 27 September 2026 the panel
changed mode 35 times in six days at 56 to 61 °F outdoor, with the thermostats holding a 71 °F
heat setpoint and 74 to 76 °F cool setpoints: the chiller made 1,010 kBTU of heat for 70.4 kWh,
removed 362 kBTU again from water above 62 °F for 12.2 kWh, and spent 26 kWh in all on tank
swings. The same heat from the boiler costs $22.60; the chiller's $14.87 is a saving if all of the
heat was wanted and a tie with the boiler's $14.50 if only the 648 kBTU net was. The changeovers
are what decide the saving. They continue while the top storey needs daytime cooling for solar gain, and the hydronic thermostats on Heat end them for the winter (§9). And a 40 °F day averages 27 kBTU/h with peaks
near twice that, close to what the CX75 delivers at that ambient through coils giving 70 % of
their rating, so capacity decides before price does. The week from 11 to 18 October 2026, with the
balance at 35 °F, put every heat call on the chiller. The night of the 17th fell to 38 °F, and
from 01:00 to 08:00 the compressor ran 75 to 87 % of each hour for 49 to 61 kBTU/h, the first
defrosts on record among them, with no room below its setpoint. Overall COP was 2.94 at 33 to
36 °F ambient and 3.12 at 36 to 39 °F. §8.1 measures the cutover from the November record.

### 8.1 The cutover from the cold running of November 2026

The balance point belongs at 40 °F on the panel. The load meets the chiller's capacity at 32 to
34 °F on RedLink. Set to 40 °F, the panel called the boiler when RedLink read 35 to 37 °F on five
nights from 1 to 10 December, just above that crossing. Set to 35 °F, it called at 32.0 °F on
25 November, after a room had read 2 °F short for over an hour. Price holds the chiller
cheaper than gas at every temperature on record, down to 31 °F, and does not set the cutover.

The record from the 46 °C target (29 October 2026, 13:00 EDT) to 1 December 18:00 EST holds 616
hours with the panel in heat mode all hour and no boiler call. Heat is the chiller's water side,
flow × (205 − 281) for 25 % PG at 1.02 kg/L and 3.85 kJ/kg·K; power is the Emporia `chiltrix`
circuit, so COP includes the fan, controls and defrost. Hours are grouped by their mean RedLink
outdoor temperature, which reads about 3 °F above the Chiltrix's own sensor (register 202) while
the unit runs. `scripts/chiltrix-heat-by-outdoor.py` produces the table from the per-minute export
of `scripts/chiltrix-heat-fetch.sh`.

| Outdoor | Hours | Heat delivered | Power | COP | Duty |
|---|---|---|---|---|---|
| 30–34 °F | 3 | 61 kBTU/h | 5.7 kW | 3.1 | 99 % |
| 34–36 °F | 6 | 52 | 4.9 | 3.1 | 92 % |
| 36–38 °F | 25 | 47 | 4.2 | 3.3 | 89 % |
| 38–40 °F | 65 | 44 | 3.7 | 3.4 | 83 % |
| 40–44 °F | 100 | 37 | 3.1 | 3.5 | 71 % |
| 44–48 °F | 128 | 28 | 2.3 | 3.6 | 56 % |
| 48–52 °F | 120 | 23 | 1.8 | 3.7 | 46 % |
| 52–56 °F | 89 | 14 | 1.1 | 3.9 | 31 % |

Over the 616 hours the chiller delivered 16,300 kBTU for 1,341 kWh, a COP of 3.56.

The night of 13 to 14 November was the first cold one. RedLink read 36 to 37 °F until
05:00 and 34 °F at 07:00. After the 17:36 restart from the day's P4 lockout, the compressor ran
in stretches of 33 to 83 minutes with 7 to 10 minute gaps, at 75 to 79 Hz, with seven 4 to
5 minute defrosts at 65 Hz. The hours at 37 °F ran 93 to 100 % duty for 40 to 55 kBTU/h, and the
06:00 hour at 34.4 °F gave 63 kBTU/h at 98 %. No room fell below its heat setpoint, and the upper
tank cycled between 105 and 124 °F, dipping to 95 °F in a defrost and recovering each time.

The night of 24 to 25 November held the record's coldest hours. From 22:00 to 03:00 RedLink fell
from 36 to 33 °F and the compressor ran 98 to 100 % of each hour for 51 to 65 kBTU/h at a COP of
3.1 to 3.4. Every room held to 02:00; in the 02:00 hour, at 33.0 °F, one room read 2 °F below its
setpoint. The panel called the boiler at 03:00 with RedLink at 32.4 °F. The 07:00 hour, at 31.4 °F,
gave 64.8 kBTU/h with a room 4 °F short, but it followed a power interruption at 06:26 and is a
recovery, so it does not measure the shortfall.

Capacity sets the cutover. The load grows 1.9 kBTU/h for each °F colder (118 − 1.92 × T over the
table), to about 56 kBTU/h at 32 °F and 60 kBTU/h at 30 °F, against 56 to 65 kBTU/h of full output
at 31 to 36 °F. The two meet near 32 to 34 °F, and the one room 2 °F short at 33 °F agrees. Three
hours under 34 °F are on record, so the figure wants more cold nights before it is treated as
settled.

The panel reads its own outdoor sensor, a C7089U1006, which nothing logs. Checkout step 1 shows it
(`OT SENSOR VAL`), and that step turns every relay off, so read it between compressor runs. On
14 November at 09:30 EST it read 41 °F against RedLink's 39 °F and 40.9 °F on the Chiltrix's
register 202 with the compressor off. Register 202 with the compressor off for 20 minutes or more
is therefore the logged stand-in for the panel: over 1,253 such night minutes (20:00 to 06:00,
29 October to 14 November) it reads 1.0 °F above RedLink, sd 1.1 °F. In daylight sun on the unit
spreads the difference to sd 3.3 °F, and with the compressor running the coil's air pulls it about
3 °F below RedLink. The night of 13 November, RedLink's 34 °F low at 07:00 was about 35 to 36 °F
at the panel, and the panel made no boiler call. The boiler's own outdoor sensor reads 7 to 8 °F
above RedLink at night and 1 to 4 °F by day, which is its location; it plays no part here.

Price does not. At 35 °F, COP 3.1 makes 100 kBTU cost $1.74 on the chiller against $2.24 on gas.
COP falls about 0.03 per °F from 57 to 31 °F and is still 3.1 at 31 to 33 °F, against the 2.4
break-even of §8. A straight line through the table does not reach 2.4 above 10 °F, but no hour
below 31 °F is on record, and defrost below freezing will bring the break-even warmer.

Over the 616 hours the chiller's heat cost $248 in electricity, the Taco 0015 included. The same 16,300 kBTU from the
boiler costs $366 by §8's formula, so the saving is about $118, or $4.60 a day; §8's table
projected $1.65 to $3 a day from its estimated COP of 2.4 to 2.9 below 45 °F. The comparison
assumes the boiler would deliver the same heat. On most of these days the chiller delivered 10 to
50 % more than the spring gas regression of §8 gives for the same outdoor temperature, and against
that regression the daily cost is about even. The boiler's few November hours favour the equal-heat
reading: on 26 November from 11:00 to 15:00, at 38 to 39 °F, it burned a mean 45 kBTU/h, close to
the chiller's 44 kBTU/h in that band and well above the regression's 32 kBTU/h. Those are five
hours of one day with any hot-water firing included, so the saving lies between nothing and
$4.60 a day, more likely near the top, until more boiler hours are on record.

The balance has been 40 °F since 25 November. From 26 November to 10 December 09:00 EST the
record holds 346 hours. The chiller carried 315 of them alone, 9,470 kBTU for 771 kWh at a COP of
3.60, and no room fell below its setpoint for want of capacity. Sixty-four of those hours were at
36 to 40 °F on RedLink, at 86 % duty and 47 kBTU/h, and ten were at 35 to 37 °F, at 91 % duty and
52 kBTU/h. The boiler ran in six episodes, 25 hours of `BLR` across 31 clock hours:

| Boiler episode (EST) | Minutes | RedLink at start | RedLink at end |
|---|---|---|---|
| 26 Nov 10:57 to 15:46 | 249 | 39 °F | 39 °F |
| 1 Dec 06:16 to 08:48 | 153 | 37 | 39 |
| 2 Dec 03:05 to 09:12 | 348 | 35 | 36 |
| 8 Dec 07:16 to 08:13 | 58 | 35 | 36 |
| 9 Dec 02:22 to 08:52 | 377 | 36 | 38 |
| 10 Dec 03:14 to 08:53 | 331 | 36 | 37 |

The five December episodes began on a falling night at 35 to 37 °F and ended after sunrise at 36 to
39 °F. The panel's 40 °F therefore acts at about 36 °F on RedLink, a wider gap than the single
14 November reading below gives, and the chiller ran up to three hours at 36 to 37 °F before some
of the calls. The 26 November episode began in daylight at 39 °F with the compressor off.

The seven clock hours the boiler held throughout burned a mean 51 kBTU/h of gas at 34.9 °F, about
46 kBTU/h delivered, against the 52 kBTU/h the chiller delivered at 35 to 37 °F. That is far above
the 36 kBTU/h the spring regression of §8 gives at 35 °F, and it supports pricing the two at equal
heat. An hour at 35 °F then costs about $0.84 on the chiller (4.5 kW and the Taco 0015) and about
$1.03 on the boiler (0.51 therm and 0.28 kW), and the chiller drew a further 0.45 kW in those hours
holding the tank. The boiler's 25 hours cost about $7 more than the chiller would have. What 40 °F
buys for that is the boiler in service before the load passes the chiller's capacity.

The next setting down, 35 °F, would act near 31 to 32 °F on RedLink, below the crossing. The night
of 24 to 25 November is the only record of it: rooms 2 °F short from 02:00 and 4 °F short by 06:00.
The next setting up, 45 °F, would hand the boiler the 40 to 44 °F band, where the chiller runs at
69 % duty with every room held, for about 20 ¢ an hour more.

Judge the setting by the rooms and the tank, never by duty. Raise the balance to 45 °F if a room
falls 1 °F below its setpoint overnight above the handover, or the upper tank stays under 105 °F
outside a defrost.
Five hours of the night of 13 November ran above 95 % duty with every room held, so a duty test
would have handed the boiler a night the chiller carried for less.

A latched lockout above the balance point leaves the house on the tank. The panel calls the boiler
only below the balance point, so a P4 or double P1 that latches above it stops all heat until a
breaker power cycle. On 7 November the lockout of 21:07 EST left the great room 3 °F and the
master bedroom and kitchen 2 °F below setpoint for up to 131 minutes, with `BLR` open throughout.
The P4 trips of 13 November came at 28.0 to 28.5 A at the top of fast ramps to 71 to 74 Hz at
37 °F; through the night that followed the current held at 27.0 A with no fault, and 28.2 A came
only on the run from 07:46. On 6 December the compressor stopped at 23:41 EST with a call standing
and stayed off for 162 minutes, after P1 trips in each of the hours before, at 52 to 55 °F outdoor.
The supply fell from 124 to 71 °F, the great room read 3 °F and the master bedroom and kitchen
2 °F below setpoint, and `BLR` stayed open. `chiltrix-fault-latched` emails six minutes into a
latch, and the 40 °F balance keeps the coldest nights on the boiler but does nothing for a latch
on a mild one.

The panel's dual fuel changeover is `OT` alone (read 14 November), which is why the 7 November
shortfall raised no boiler call in 131 minutes. `OT+MULTISTG` would cover both cases: a
second-stage heat call hands the panel to the boiler for at least an hour after the changeover
delay. The manual's flow chart shows `STAGE 2 CONTROL` only when a stage count is 2, so it needs
these settings:

| Setting | Now | For the boiler as second stage |
|---|---|---|
| Compressor stages | 1 | 2 |
| Stage 2 control | not shown | TSTAT |
| Dual fuel changeover | OT | OT+MULTISTG |
| Dual fuel Mstage changeover delay (15 to 180 min) | 30 min | 60 min |

`STAGE 2 CONTROL` offers TSTAT, TIMER, % ZONES and OFF. TSTAT is the one that follows a lost
setpoint. TIMER raises stage 2 after a call has stood for the `STAGE 2 TIMER` (5 to 60 minutes)
and needs no wiring, but a cold night near the balance point holds a call for hours with every
room at setpoint, so it would hand those nights to the boiler.

1. Compressor stages 2 makes the panel drive its `Y2` terminal on a second-stage call. The CX75 has
   one stage on `C`-`H`-`COM`, so `Y2` must stay unwired at the panel.
2. The changeover delay counts from the second-stage call. The thermostats call stage 2 at 1 °F
   (ISU 3030), which also drives the air handlers' high fan, so 60 minutes keeps a morning recovery
   of 2 to 3 °F on the chiller while a lockout reaches the boiler within the hour.
3. A second-stage heat call must reach the panel. The zones are CONVENTIONAL, so that is each EIM's
   stage 2 heat output on the panel's `W2` zone terminal. Check it before changing the settings;
   without it the setting does nothing. Checkout steps 11 to 14 (`ZONE1 STAT INPTS` to
   `ZONE4 STAT INPTS`) list the terminals each thermostat has energised with the equipment off:
   hold a thermostat 2 °F above the room and look for `W2`.
4. Prove it with the chiller's breaker off on a mild day: hold one thermostat 2 °F above the room,
   and `BLR` should close one changeover delay after its stage 2 call.

The manual fallback needs no setting. The Emergency Heat button on the panel sends heat calls to
the boiler at any outdoor temperature while the `EM HEAT` light is on, and a second press returns
the panel to the heat pump. Checkout step 4 (`TEST EMERG HEAT`) confirms the boiler answers it.


The gas side carries about ±10 % from reading the chart and the weather scatter above. The chiller
side carries ±10 % on the measured COP at 50 and 55 °F and ±20 % on §8's estimate below 45 °F, which the
table above replaces with measurement down to 31 °F; the boiler efficiency band of 87 to 92 % moves the break-even by about 5 ¢. The chiller at a
122 °F target also runs the air handlers about 40 % longer than 140 °F boiler water does, a few
cents per 100 kBTU that is not in the table.

## 9. Winter: the chiller stays on, and taking it out of service

The chiller stays on through the winter in heat mode (decided 15 September 2026). The HZ-432
balance point, 40 °F (§8.1), sends every call
below it to the boiler; the chiller holds the tank on
its 117 to 128 °F band, and the §4.1 bridge feeds the zones from it whenever the boiler refuses a
call for DHW. Above the balance point the chiller heats the house as in the shoulder season. Below
it the chiller sees both contacts closed, which under option 2 means the mode it last held, heat, and
there is no off signal on the block. The `DHWX` inhibit stays closed. The five hydronic thermostats
sit on Heat, never Auto: a cool call puts the unit in cooling mode, and cooling with 0 °F condenser
air drives the evaporator far colder than summer, with an E14 lockout the likely outcome, which
needs a breaker cycle to clear; `chiltrix-cooling-cold` emails and raises a Signal K notification
once the unit has sat enabled in cooling with its own ambient under 40 °F for 30 minutes, and the
remedy is a heating call.

The price of staying on is the standby. It was measured on 15 September
2026 with the mode held, the primary off and no compressor run: the tank fell from 130.4 to 125.3 °F
in 56 minutes against a 56 to 63 °F ambient, about 1,700 BTU/h at 304 BTU/°F, a UA of about
25 BTU/h·°F for the tank, the near piping and the chiller circuit together. The chiller circuit is the
part that scales with the weather, because `P52` = 0 kept the pump idling at 8 L/min through the
outdoor exchanger (until 16 September 2026; the table is the mode 0 loss, and the mode 2 record
replaces it), so the loss scales with the tank-to-ambient difference, 5 °F an hour at the
60 °F it was measured at and more in winter:

| Ambient | Loss | Tank drift | Reheat on the 117 to 128 °F band (3,300 BTU) | Starts a day |
|---|---|---|---|---|
| 60 °F (measured) | 1,700 BTU/h | 5 °F/h | every 2 h | 12 |
| 31 °F (January mean) | 2,200 BTU/h | 7 °F/h | every 1.5 h | 16 |
| 0 °F (coldest nights) | 3,000 BTU/h | 10 °F/h | every 1.1 h | 22 |

At the January mean that is 16 kWh a day of heat, 5.5 to 6.5 kWh of electricity at a COP of 2.5 to
3, about $1.10 a day and $100 for December through February, and about 1,400 starts over the
winter, plus whatever defrosts those short runs need: the coil only frosts while the compressor
runs, since at idle it carries tank-warm glycol, and a defrost reverses the cycle and draws its heat
from the tank. In cool mode the summer figure is 0.14 kWh a day for runs with no primary call. The
first cold week's record replaces these estimates: the Emporia circuit on days without a `Y1` call
gives the standby electricity, `compressorHz` the starts, and `C16` on the panel reports defrost
(Chiltrix support, 16 September 2026). Address 216 is the register candidate if the `C` readouts
sit at 200 plus their number as `C13` does at 213, so `raw.r215` to `raw.r217` are polled and the
first defrost confirms or refutes it; until then sub-minute cool-mode runs with the outlet dropping
mark the defrosts. `P52` = 2, the pump one minute in every fifteen at target, removes most of the
coil loss, and Chiltrix support concurred with it on 16 September 2026: the coil's glycol stands for
fourteen minutes at a time, and at 30 % it will not slush. It was set on the panel at 18:10 EDT on
16 September 2026 and register 52 read 2 on the next poll. The IOM defines mode 2 as the pump
stopping at target and running one minute after each fifteen-minute stop, so idle flow should read
0 for most of every gap between runs, where mode 0 held a 6.9 L/min trickle (it still read 6.9 in
the first samples after the change, with the unit already at target); the first night's record
shows what the meter reads at idle and when the pump stops. Two things follow if it reads 0.
`chiltrix-zero-flow` fires on seven minutes of zero flow with the unit on, which would then be the
ordinary idle state, so the rule needs a window long enough to contain the pump's restarts (a
45-minute window spans three) or a different signal, decided on that record. The `startupFlow` sentinel takes the
maximum flow from the last stop through the first 150 s of a run, so the one-minute restarts feed
it; if they run at the pre-start pump speed the sentinel is unchanged, and if not the baseline
moves and the first clean start after the change sets the new one. Support regards the cycle
count, the minimum run time and oil return as no concern at this duty, so the 1,400 winter starts
cost electricity and nothing else. The reheat count in the table also assumes the 117 to 128 °F band
measured on 15 September; `P12` sets it, at 2 °C, and the measured heating band (restart 2 to 3 °C
below target, stop 3 °C above) is wider than that, so the count is an upper bound.
Below the balance point the tank serves only the §4.1 bridge, so a lower heating target cuts the
loss in the table in proportion to the tank-to-ambient difference: a 35 °C (95 °F) tank at the
January mean loses about 30 % less than a 50 °C one, and the bridge then feeds the zones cooler
water.

Neither controller can block a cool call on outdoor temperature. The HZ-432's advanced configuration (guide
69-2198, Table 5) holds two outdoor settings: the OT balance temperature, which moves a dual-fuel
heat call to the boiler, and the OT lockout temperature, which locks out second and third heating
stages and applies only to conventional and heat pump panels. Nothing in it blocks a cool call. The
Chiltrix has an outdoor-temperature standby (`P112` with `P42` and `P43`), and the IOM says it
cannot be used with `C`-`H`-`COM` relay control, which is how this plant is wired; `P58`, the
ambient floor that disables the compressor, defaults to −27 °C and protects against nothing above
−17 °F.

Taking the unit out of service, for a fault, a cold spell the compressor should sit out, or a change
of mind, is the HMI: the unit stays powered and the controller goes to off. The IOM gives this as the
procedure for relay-control wiring: "to turn the system off, you would select off at the thermostat and then also
use the Chiltrix controller to stop the heat pump." In off the unit ignores the `C` and `H`
contacts, keeps whatever standby protection it runs on its own power (the IOM lists `C17` "Freeze
Protection" as a status independent of mode and treats standby as a normal powered state; it does
not name a crankcase heater, but Chiltrix support confirmed one on 15 September 2026, and an inverter
compressor warms its windings at standby either way),
and holds the off state through a mains outage because `P00` power-down recovery is on. Modbus
reads are function 03 and continue, so register 140 reads 0 all winter, ambient and water
temperatures keep logging, any freeze-protection pump or compressor run shows in the record, and
the `chiltrix-*` freshness alerts stay quiet. Breaker off would leave every
`hvac.chiller.chiltrix.*` path stale and the rules firing until paused, and the IOM's only
low-ambient advice is glycol.

Out of service is four settings together:

1. Chiltrix controller to off on the HMI. The breaker stays on. Confirm through
   `hvac.chiller.chiltrix.switchOn` reading 0.
2. HZ-432 to boiler-only: balance temperature to 50 °F or the Emergency Heat button (§3). The panel
   cannot tell that the heat pump is stopped, and a January day above 35 °F would otherwise call it
   and heat nothing.
3. The five hydronic thermostats on Heat, never Auto, so solar gain in the master bedroom cannot
   raise a cool call. With the chiller off a cool call harms nothing, but it runs the Taco against
   a tank that has drifted to room temperature. Under option 2 a cool call that slips through
   leaves the unit in cooling mode, and `chiltrix-cooling-cold` emails and raises a Signal K
   notification once it has sat enabled in cooling with its own ambient under 40 °F for 30
   minutes; the remedy is a heating call or the HMI off.
4. The `DHWX` inhibit switch open (§4.1), so a refused boiler call cannot run the Taco against a
   tank at room temperature.

Return to service is the reverse in the same order: controller back on, `DHWX` inhibit closed,
balance temperature back to 40 °F, thermostats back to Heat. No warm-up wait is needed because the
unit never lost power. Spring, whether the unit ran all winter or not, is thermostats to Cool or
Auto, Loop B to LOW and the 45 °F loop-probe offsets swapped in, then a check of the loop pressure,
the glycol reading and the first cooling run's `startupFlow` against 51.7 L/min.

Glycol at 30 % covers the outdoor exchanger whatever the controller does: freeze point about 8 °F
and burst protection well below 0 °F, and Chiltrix support expects no slush in the still coil at
that concentration (16 September 2026). At 25 % the freeze point is 14 °F, which is why the top-up to 30 % belongs before the
first hard frost.

One thing the manuals leave open: whether `P10` "Cooling Validation" set to invalid would also
block the `C` contact with the controller on is untested, and the off route does not need the
answer. Standby freeze protection is settled: `C17` runs the pump at full speed when the water
reaches the antifreeze temperature (Chiltrix support, 16 September 2026), and the first cold week's
Modbus log will show whether it ever does.

The bridge covers DHW refusals of 12 to 15 minutes, up to 39, that the house would otherwise coast
through; with the chiller on all winter it costs nothing beyond the standby above, and on its own it
would not justify that standby.

### 9.1 The boiler's reset curve and DHW water

The Sentry 2100 sets the heating water target from its own outdoor sensor as
`RES + (RES − outdoor) × (HI − RES) / RES` (Trinity manual, Table 13-3 and p. 51), so the curve
only matters below the balance point and through a chiller lockout. The settings are:

| Item | Setting | Purpose |
|---|---|---|
| `HI` | 175 | Heating target with the sensor at 0 °F |
| `RES` | 82 | Where the curve meets the outdoor temperature |
| `DIF` | 10 | Relight below target |
| `LO` | 160 | Boiler water on a DHW call |
| `SFS`/`HFS`/`LFS` | 85/240/40 | Gas input start, maximum, minimum |
| `ER5`, `FRE` | ON | DHW timeout, freeze protection |

1. **What the coils need.** Above the balance point the chiller's 115 to 122 °F water held every
   room this season, and the great room is the zone that limits the curve: from 34 to 38 °F
   outside it held setpoint calling 73 to 100 % of the time on 119 °F supply, with its coil's mean
   water 40.5 °F above the room. Scaled with the measured boiler load, `1884 − 28.9 × T`
   kBTU/day (zero at 65 °F), at 85 % duty, the supply needed against RedLink's outdoor reading is
   about 125 °F at 35 °F, 140 °F at 20 °F, 150 °F at 10 °F and 160 °F at 0 °F.
2. **The boiler's outdoor sensor reads warm.** It is NTI's 6000083604 (10 kΩ), on 50 ft of
   thermostat wire to O and D, with no heat source near it. On 2026-11-14 at 39 °F it read 20.7 kΩ
   on its own and 19.75 kΩ through the run, against about 27.5 kΩ for a sound 10k sensor, while
   the boiler showed 47 °F. From 2026-10-15 to 11-14 at night the display read above RedLink by
   5.1 °F at 65 °F, 5.9 at 55, 7.6 at 45, 8.5 at 40 and 8.2 at 35, so the gap is modelled as
   `11.85 − 0.1 × RedLink`, extrapolated to 10 °F at 20 °F and 12 °F at 0 °F. HI 175 and RES 82
   put the targets above back on RedLink's scale: 110 °F at 50 °F, 126 at 35, 141 at 20, 151 at
   10 and 160 at 0. With a sound sensor the same curve is HI 160, RES 80. The control reads the Type II 10k curve: fixed resistors across O and D showed 77 °F at 10 kΩ and 32 °F at 33 kΩ (Type II gives 32.9 °F, Type III 26.6 °F), so a replacement is any 10K Type II outdoor sensor, such as the BAPI BA/10K-2-O-BB.
3. **Condensing.** The previous curve, HI 190 and RES 100, gave 151 °F at 35 °F and returned
   water above 140 °F on every call. On this one the return is under 130 °F, and the boiler
   condenses, whenever RedLink reads above about 20 °F.
4. **Checking it.** `sentry-outdoor-divergence` fires when the boiler's outdoor reading departs
   from the modelled drift by more than 5 °F for two hours, so a sensor that drifts further
   announces itself (`docs/grafana-alerting-notes.md`). On the first nights below 30 °F, where
   the drift is extrapolated, compare the boiler's `air` reading with RedLink; if the gap reaches
   12 °F above 0 °F outside, raise `HI` by 5. If the great room falls 1 °F below setpoint on a
   boiler call, raise `HI` by 5; if it never calls more than 80 % of an hour, lower it by 5.
5. **DHW.** `LO` is the boiler water during a tank call and leaves the tank temperature to the
   Burnham AL119CLT's own aquastat. At 160 °F the coil heats the 119 gal tank about a quarter
   slower than at 180 °F (Burnham rates it at 200 °F boiler water), more of the recovery condenses,
   and the tank calls, already 7.4 % of the day, run longer while the `DHWX` bridge carries the
   zones. The recirc probe on the return beside the tank reads 94 to 110 °F between the recirc
   pump's runs, inside Legionella's 77 to 113 °F growth range, so the tank goes no lower: 140 °F
   behind an ASSE 1017 mixing valve at 120 to 125 °F, with the return held at 115 °F or more, or
   125 to 130 °F until a mixing valve is fitted.

## 10. What this plan does not touch

The boiler beyond the Sentry 2100 settings of §9.1, its pump and the Sentry path. The BOVA condensers, which cool their two zones and take
no part in heating. The buffer tank and the glycol loop, which run at 110 to 120 °F on 25 %
propylene glycol without complaint. The `.wlyt` layouts, since the SwitchBank enumerates the relay
roster on its own.

## 11. Open questions

- Does the boiler's pump start from the boiler's own call input, so that dropping `W1` stops it,
  or from a separate relay that would keep it running against the Taco?
- Does the `DHW` relay have a free changeover pole for `W1`, or does the bridge need a second relay
  in parallel with its coil?
- How far do the rooms fall during a refused call? The RedLink record over last spring's 38 refused
  calls would say, and it decides how much the bridge is worth.
- Does each EIM's stage 2 heat output reach the panel's `W2` zone terminal (§8.1)?
- Has the glycol been re-measured since the 3 September top-up? The concentration sets nothing in
  heating, but the record wants it.
