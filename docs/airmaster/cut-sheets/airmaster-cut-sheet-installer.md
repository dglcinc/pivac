<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# AirMaster for the installer

Cut sheet for installing contractors. Draft for review.

![AirMaster in its case](../rev-d/air-handler-pico-revd-case-closed-top.png)

AirMaster puts a Unico air handler's control board on your phone. Plug it into the control box's USB port and 24 VAC, scan the label, and read the calls, the airflow and the coil temperatures. Set airflow from the same page.

## What you get

| Task | With AirMaster | Note |
|---|---|---|
| Set airflow | From a phone, per call | 1 |
| Undo a change | One-step restore | 2 |
| Check wiring | Calls shown live | 3 |
| Commission a coil | Water and air ΔT | 4 |
| Prove delivery | Airflow × air ΔT | 5 |
| Several units | One page, a tile each | 6 |
| Service call | Read the unit first | 7 |
| Custom systems | Documented interface | 8 |

1. The page sets the stored airflow and RPM limit for G, Y1, Y2, W1, W2 and E, and the Air Cycle, comfort style and damper settings. It refuses a value beyond the model's limit. You need no Windows laptop and no ECMConfig.
2. The unit reads and keeps the settings it finds before it allows a change. Restore writes them back.
3. LEDs on the case show the fan and the calls. The page names the call in force, such as "Cooling, high", with actual CFM and RPM. A miswired thermostat or zone panel shows at once.
4. ΔT reads positive when the coil works with the call. A negative figure means the coil works against it.
5. BTU/h = 1.08 × CFM × air ΔT, from airflow the control board reports and temperatures the unit measures.
6. Each unit finds the others on the network. `airmaster.local` opens one of them, and its tiles open the rest.
7. With the owner's network reachable, the same page works remotely. That needs a secure path the owner or an integrator sets up; the unit has none built in.
8. Home Assistant finds the units by itself. Other software reads them over HTTP or MQTT.

## Found on a working system

Five units in one house, in service since November 2026, showed:

1. A zone valve passing water to an idle coil, seen as coil heat with no call.
2. Ductwork that reached the 1800 RPM limit at about 495 CFM on a 2430.
3. A hot water coil at 0.84 effectiveness against 0.89 in the bulletin.
4. Water circulating through an idle coil after a control wiring error.
5. The change in output from 375 to 450 to 400 CFM on one zone, measured night by night.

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
