<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# AirMaster: a connected module for the Unico S.M.A.R.T. Control Board

Cut sheet for Unico. Draft for review.

![AirMaster in its case](../rev-d/air-handler-pico-revd-case-closed-top.png)

AirMaster is a WiFi module that plugs into the control box's USB port and the air handler's 24 VAC. It shows what the control board is doing, measures what the coil delivers, and sets airflow from a phone. It needs no cloud service, no account and no change to the control board.

## What it does

1. Reads the control board every 0.85 s: the six thermostat calls, actual airflow, blower speed and the stored airflow for each call.
2. Measures coil water supply and return, and supply and return air.
3. Serves its own page to any phone, tablet or computer on the home network.
4. Changes the stored airflow and the other ECMConfig settings from that page, after a login, and keeps the original settings for a one-step restore.
5. Publishes every reading to Home Assistant and to custom software through a documented interface.

## Benefits

| For | Benefit | Note |
|---|---|---|
| Installer | Airflow set from a phone | 1 |
| Installer | Calls and airflow seen live | 2 |
| Installer | Coil performance measured | 3 |
| Installer | Faults found from data | 4 |
| Homeowner | Each air handler on a phone | 5 |
| Homeowner | No account, no subscription | 6 |
| Homeowner | Works with Home Assistant | 7 |
| Unico | A connected product, no cloud to run | 8 |
| Unico | Fewer laptop support sessions | 9 |
| Unico | Field data on installed units | 10 |
| Unico | Open to integrators | 11 |

1. The installer needs no Windows laptop, ECMConfig install or USB cable at the unit. The page enforces the model's airflow limit and keeps the settings found at first read.
2. Five LEDs on the case show the fan and the calls at the air handler. The page shows the same calls with airflow in CFM and blower speed in RPM, which confirms thermostat and zone wiring in one look.
3. Water ΔT and air ΔT read in the direction of the call. Airflow and air ΔT together give delivered heat: BTU/h = 1.08 × CFM × ΔT.
4. On the five units in service the readings found a zone valve passing water to an idle coil, ductwork that reached the 1800 RPM limit at about 495 CFM, and a coil at 0.84 effectiveness against 0.89 in the bulletin.
5. A tile for every unit in the house shows its call, airflow and temperatures.
6. The page is served by the unit. Nothing leaves the house.
7. The units appear in Home Assistant without configuration, with a dashboard card.
8. The unit is the server. Unico would host nothing and hold no customer data. Trane, Carrier, Lennox and Daikin offer their dealers remote diagnostics on their own communicating equipment (`../competitive-analysis.md`).
9. An owner or dealer on a support call reads the unit's calls, airflow and settings from a phone, with no laptop at the air handler.
10. Measured airflow, blower speed and coil ΔT on installed systems show how units perform against the bulletins. Collection would be the owner's choice; the unit sends nothing by default.
11. The interface is documented and versioned, so a controls integrator can build on a Unico system without a gateway.

## Specifications

| Item | Value |
|---|---|
| Control board | Unico S.M.A.R.T. Control Board |
| Connection | USB-A to the control box's USB board |
| Models in service | M1218, M2430, M3036 |
| Models with the board | M1218 to M4860, V2430 to V3642 |
| Power | 24 VAC from the air handler |
| Consumption | About 0.5 W |
| Isolation | Isolated DC converter |
| Input protection | Resettable fuse, TVS diode |
| Water sensors | Two DS18B20 probes, six more optional |
| Air sensors | Two 10K NTC |
| Radio | 2.4 GHz WiFi, 802.11n |
| Indicators | Power and five status LEDs |
| Case | 71.0 × 61.6 × 22.1 mm, nylon |
| Setup | QR code on the label |
| Updates | Over WiFi, from the page |
| Firmware | 1.3.4 |

## Open integrations

| Interface | Use |
|---|---|
| Web page | Status, settings, setup |
| HTTP, JSON | Read and change, documented calls |
| MQTT | Home Assistant discovery |
| mDNS | Units found on the network |
| Home Assistant | Integration with card and panel |

1. Reading needs no login. A change needs the unit's password.
2. The JSON bodies carry a version number that rises only when a key is removed or changes meaning.
3. A custom system can read the units beside plant data: heat pump, boiler, pumps, zone calls and energy. The reference installation does this with open-source software and records every reading for charts and alerts.

## Before it is a product

1. Safety and radio approval of the assembly. The radio module carries its own FCC grant; the assembly has none.
2. Unico's review of the control board protocol as the unit speaks it, and of which settings the page may change.
3. Validation on each Unico model and control board firmware. Five units have run since November 2026.
4. A name search on "AirMaster".
5. A production build. The units in service are hand built, at about $71 in parts and case in a batch of five.
