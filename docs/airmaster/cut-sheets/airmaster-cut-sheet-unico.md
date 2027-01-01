<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# AirMaster: a connected module for the Unico S.M.A.R.T. Control Board

> An easy way for dealers and owners to monitor and adjust Unico air handlers remotely, with integration options for other systems, including full house automation.

Cut sheet for Unico. Draft for review.

![AirMaster Rev D.1 in its black case](airmaster-d1-black.png)

AirMaster is a WiFi module that plugs into the control box's USB port and the air handler's 24 VAC. It shows what the control board is doing, measures what the coil delivers, and sets airflow from a phone. It needs no cloud service, no account and no change to the control board.

## What it does

1. Reads the control board every 0.85 s: the six thermostat calls, actual airflow, blower speed and the stored airflow for each call.
2. Measures coil water supply and return, and supply and return air.
3. Serves its own page to any phone, tablet or computer on the home network.
4. Changes the stored airflow and the other ECMConfig settings from that page, after a login, and keeps the original settings for a one-step restore.
5. Publishes every reading to Home Assistant and to custom software through a documented interface.

## Benefits

| For | Feature | Benefit |
|---|---|---|
| Installer | Airflow settings on a phone | Sets every call's CFM with no Windows laptop, ECMConfig install or cable at the unit. The page enforces the model's limit and keeps the settings it found. |
| Installer | Live calls, CFM and RPM | Confirms thermostat and zone wiring in one look, on the case LEDs and on the page. |
| Installer | Coil water and air ΔT | Measures delivered heat: BTU/h = 1.08 × CFM × ΔT. |
| Installer | Readings on every unit | Finds faults from data. Five units showed a leaking zone valve, ductwork at the 1800 RPM limit near 495 CFM, and a coil at 0.84 effectiveness against 0.89 in the bulletin. |
| Installer | Return air temperature | Finds room air flow problems. A ceiling fan cut return air from 7.8 to 3.3 °F above the thermostat and raised coil output 16 to 18 %. |
| Homeowner | A tile for each air handler | Sees every unit's call, airflow and temperatures on a phone. |
| Homeowner | Served from the unit | Needs no account and no subscription. Nothing leaves the house. |
| Homeowner | Home Assistant discovery | Gets history, alerts and a dashboard card with no configuration. |
| Homeowner | Choice of who monitors | Lets the installer watch the system, the owner, or both. |
| Unico | The unit is the server | Adds a connected product with nothing to host and no customer data to hold. |
| Unico | Settings and calls on a phone | Replaces laptop support sessions. An owner or dealer reads the unit during the call. |
| Unico | Measured CFM, RPM and coil ΔT | Shows how installed units perform against the bulletins. The owner chooses whether to share; the unit sends nothing by default. |
| Unico | Documented, versioned interface | Lets a controls integrator build on a Unico system without a gateway. |

Trane, Carrier, Lennox and Daikin offer their dealers remote diagnostics on their own communicating equipment (`../competitive-analysis.md`).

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
4. A new name. "AirMaster" is crowded in HVAC: Airmaster Fan Company holds live registrations and 2026 applications that name air handlers (`../competitive-analysis.md`, section 13).
5. A production build. The units in service are hand built, at about $71 in parts and case in a batch of five.
