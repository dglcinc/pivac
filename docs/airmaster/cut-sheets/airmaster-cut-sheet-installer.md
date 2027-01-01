<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# WiFi monitoring and airflow control for Unico air handlers

> Finally, an easy way to monitor and adjust Unico air handlers remotely, with open integrations for the rest of the plant, up to full house automation.

Cut sheet for installing contractors. Draft for review.

![AirMaster Rev D.1 in its black case](airmaster-d1-black.png)

AirMaster puts a Unico air handler's control board on your phone. Plug it into the control box's USB port and 24 VAC, scan the label, and read the calls, the airflow and the coil temperatures. Set airflow from the same page.

## What you get

| Feature | Benefit |
|---|---|
| Airflow settings on your phone | Set the CFM for every call in a minute, with no Windows laptop and no ECMConfig. The page refuses a value beyond the model's limit. |
| One-step restore | Try a setting without risk. The unit saves the settings it found and writes them back when you ask. |
| Live calls, CFM and RPM | Catch a miswired thermostat or zone panel before you leave. The case LEDs and the page name the call in force, such as "Cooling, high". |
| Coil water and air ΔT | Commission by measurement. A negative ΔT tells you the coil is working against the call. |
| Delivered BTU/h | Show the owner what the system delivers: 1.08 × CFM × air ΔT, from the board's own airflow and measured temperatures. |
| Return air temperature | Find problems with room air flow. Return air far above the thermostat reading means heat is pooling at the ceiling. |
| A tile for every unit | See the whole house on one page. The units find each other, and `airmaster.local` opens them. |
| Remote view | Read the unit before you drive out, once the owner gives you a secure path into their network. |
| Open interface | Build the custom system your client asks for. Home Assistant finds the units by itself, and other software reads them over HTTP or MQTT. |

## Found on a working system

Five units in one house, in service since November 2026, showed:

1. A zone valve passing water to an idle coil, seen as coil heat with no call.
2. Ductwork that reached the 1800 RPM limit at about 495 CFM on a 2430.
3. A hot water coil at 0.84 effectiveness against 0.89 in the bulletin.
4. Water circulating through an idle coil after a control wiring error.
5. The change in output from 375 to 450 to 400 CFM on one zone, measured night by night.
6. Heat pooling under a high ceiling: return air 7.8 °F above the thermostat, cut to 3.3 °F by a ceiling fan, with 16 to 18 % more heat from the coil.

## Installation

| Step | Action |
|---|---|
| 1 | Plug the USB cable into the control box |
| 2 | Clip the two water probes to the coil pipes |
| 3 | Place the two air sensors in supply and return |
| 4 | Land 24 VAC on the two-pin plug |
| 5 | Scan the label's QR code |
| 6 | Choose the home WiFi and name the unit |

1. Every connection is a plug. The case opens without tools.
2. The unit takes up to eight water probes on one connector, for a second coil or a refrigerant line.
3. Each probe has its own offset on the page, in °F.
4. If the unit loses its WiFi it brings up its setup network until someone uses it, and retries the home network.

## Specifications

| Item | Value |
|---|---|
| Control board | Unico S.M.A.R.T. Control Board |
| Models in service | M1218, M2430, M3036 |
| Power | 24 VAC, about 0.5 W |
| Water sensors | DS18B20, two to eight |
| Air sensors | Two 10K NTC |
| Radio | 2.4 GHz WiFi |
| Update rate | 0.85 s from the control board |
| Case | 71.0 × 61.6 × 22.1 mm |
| Interfaces | Web page, HTTP JSON, MQTT, mDNS |
| Updates | Over WiFi, from the page |

## Limits

1. The unit shows live readings. History, charts and alerts come from Home Assistant or other software that reads it.
2. The unit's login and its MQTT link have no encryption, so it belongs on the home network behind the router.
3. Airflow changes through Home Assistant are off by default and limited to one every 10 minutes.
