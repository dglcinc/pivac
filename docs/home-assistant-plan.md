<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# Home Assistant plan

Home Assistant becomes the house's user interface and notification layer. Pivac, InfluxDB and Grafana stay as the collectors and the history store. WilhelmSK retires once the Home Assistant dashboards cover what it shows today.

## Goals

1. A widely adopted, well supported codebase for the UI.
2. A handoff a buyer of the house can accept: a standard phone app, standard dashboards, installers who know the product.
3. A working example for AirMaster customers, and an easy way for them to adopt a unit.
4. A dedicated wall display.

## Options reviewed

| Option | Adoption | Handoff | Wall display |
|---|---|---|---|
| Home Assistant | largest open-source project in the field | app on iOS and Android, installers, docs | tablet kiosk, ESPHome panels |
| openHAB | far smaller | Java, harder setup | possible |
| Grafana kiosk | large | already in place | charts only, no control |
| Custom app | one owner | none | whatever is built |
| WilhelmSK on Signal K | one developer, iOS only, marine | poor | iPad only |

Home Assistant meets all four goals. openHAB offers nothing Home Assistant lacks. Grafana stays as the analysis tool. A custom app works against goals 1 and 2.

## Architecture

```
sensors -> pivac -> Signal K -> InfluxDB -> Grafana      (unchanged)
               \-> MQTT ----\
AirMaster units -> MQTT ----+-> Home Assistant -> phone app, wall tablet
Shelly, UniFi --------------/
```

Three constraints shape it.

1. **One poller per cloud account.** Home Assistant's Honeywell integration uses `aiosomecomfort`, the library `pivac.RedLink` uses. Running both doubles the calls against a rate limit that already trips. Thermostats and Emporia reach Home Assistant from pivac over MQTT. A native integration replaces a pivac module only when that module is turned off.
2. **History stays in InfluxDB.** Home Assistant keeps about 10 days of raw data, then hourly statistics. InfluxDB holds years at full resolution under the Signal K path names. Pivac keeps writing there, so no path is renamed.
3. **Home Assistant runs on its own machine.** Home Assistant OS takes the whole device, and the pivac Pi should not carry its database writes.

## How each source arrives

| Source | Path into Home Assistant |
|---|---|
| AirMaster units | MQTT discovery, in firmware 1.3.2 |
| Shelly plugs, UniFi | native integrations |
| Thermostats, Emporia | pivac over MQTT |
| OpenSprinkler | community integration, or pivac over MQTT |
| Relays, 1-Wire, chiller, boiler, pressures, water meter | pivac over MQTT |
| `LoopDelta`, Grafana alert state | pivac over MQTT |

The pivac side is one new output beside the Signal K one. It publishes each value to a state topic and a Home Assistant discovery message per entity, so entities appear with names, units and device classes and need no YAML in Home Assistant. It is `pivac.HomeAssistantMQTT`, described in `docs/home-assistant-mqtt.md`.

## Order of work

1. Install Home Assistant and its Mosquitto broker add-on. Give each of the five AirMaster units the broker address on its Unit page. No code is needed, and the result is what a customer sees.
2. Add the MQTT discovery output to pivac.
3. Build the dashboards. Move alert notifications to the Home Assistant app.
4. Fit the wall tablet.
5. Run both UIs for a heating season, then retire WilhelmSK.
6. Write the AirMaster integration (below).

The running cost is a second system that updates monthly and sometimes breaks an integration, until step 5 removes WilhelmSK. Signal K can remain pivac's internal bus; retiring it is a separate decision.

## AirMaster: HTTP and MQTT

The firmware already has both halves a broker-free path needs. `GET /` and `GET /api/info` return the readings and settings with no login, and each unit advertises `_airmaster._tcp` over mDNS with its serial, name and host. The missing piece is on the Home Assistant side: a custom integration that finds units by that mDNS record, polls the two endpoints, and creates the same entities the MQTT path creates. A customer then adds a unit in two taps with no broker. Distribution is through HACS, the community store.

Firmware changes for it are small:

1. A token for airflow writes. `POST /api/set` needs the login cookie today, and an integration should hold a revocable token in place of the admin password.
2. The firmware version in the mDNS record, so the integration can refuse a unit too old for it.
3. A written, versioned description of the two JSON bodies, so a firmware change cannot break the integration unnoticed.

Offer both paths. Each suits a different installation.

| | HTTP integration | MQTT |
|---|---|---|
| Needs | Home Assistant only | a broker |
| Setup | found automatically | broker address typed on each unit |
| Updates | polled, every 10 to 30 s | pushed, every 10 s |
| Consumers | one poller per client | any number, one publish |
| Other platforms | Home Assistant only | openHAB, Node-RED, anything |
| Across VLANs | mDNS does not cross | works |
| Offline detection | after a missed poll | broker's last-will message |

MQTT is the better choice in four cases: the customer already runs a broker (anyone with Zigbee2MQTT does), the customer uses a platform other than Home Assistant, the units sit on a different VLAN from Home Assistant, or several systems read the same unit. This house is the last case. Each unit already answers two pivac services over HTTP, and the Pico W serves one request at a time, so Home Assistant should take its data from the broker here.

Use one path per unit. Both at once create every entity twice.

## Hardware

Prices were read on 2026-12-10. Digi-Key's and Mouser's search pages and Amazon could not be opened from the session, so rows marked "search" come from a web search and need a look at the live page before ordering.

| Ref | Part | Maker no. | Price | Source |
|---|---|---|---|---|
| H1 | Home Assistant Green | NC-GREEN-9703 | $198.90 | Seeed 113110024 (search) |
| H1 | same | DFR1189 | none in stock | Digi-Key 1738-DFR1189-ND |
| H1 | same | NC-GREEN-9703 | $219 | Amazon (search, 12-04) |
| H2 | Raspberry Pi 5, 8 GB | SC1432 | $175.00 | Mouser 358-SC1112 |
| H3 | N150 mini PC, 16 GB | Beelink S13 or like | $180 to $250 | Amazon (not checked) |
| D1 | Fire HD 8 tablet | current model | about $50 on sale | Amazon (search) |
| D2 | Fully Kiosk Browser | licence | $8 | fully-kiosk.com (search) |
| D3 | iPad 11 in (A16) | current model | not priced | Apple |

Links: [Home Assistant Green](https://www.home-assistant.io/green/), [Seeed](https://www.seeedstudio.com/Home-Assistant-Green-p-5792.html), [Digi-Key DFR1189](https://www.digikey.com/en/products/detail/dfrobot/DFR1189/26460589), [Mouser SC1432](https://www.mouser.com/c/?q=SC1432).

1. **H1 is the recommendation.** It is the supported appliance: 4 GB RAM, 32 GB eMMC, Ethernet, 12 V supply and cable in the box, about 2 W. Nabu Casa's list price is $199. Mouser does not list it. Digi-Key shows no stock and a restock date in 2028. It has no Zigbee or Thread radio, and this plan needs none.
2. **H2 costs more than H1 once built.** The board alone is $175 at Mouser (3,655 in stock, 8 % tariff may apply), and it still needs a supply, a case, a cooler and storage. Choose it only to keep one platform in the house.
3. **H3 is the choice if Home Assistant will also run add-ons that need CPU**, such as camera object detection. It is a generic PC with no vendor support for Home Assistant, which works against goal 2.
4. **D1 with D2 is the cheap wall display.** The tablet runs the dashboard full-screen in Fully Kiosk Browser, which also dims the screen and wakes it on motion. Limit charging, or power it from a Shelly plug on a schedule, to spare the battery.
5. **D3 is the long-lived wall display.** Apple supports it for about six years. It runs the Home Assistant app in Guided Access.
6. **Remote access.** Home Assistant Cloud from Nabu Casa is a subscription and replaces the nginx and DNS setup for a new owner. Check the current price on [nabucasa.com](https://www.nabucasa.com/). The existing nginx proxy can carry Home Assistant in the meantime.

A minimum start is H1 alone, about $200. The wall display adds about $60 with D1 and D2.
