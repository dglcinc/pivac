<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# Home Assistant dashboard design

One dashboard serves the wall iPad and the portable iPad. It opens on a Home view that answers "is the house all right, and what is on" at a glance, and seven further views sit one tap away. Charts come from two places: Home Assistant's own short history on the tiles, and Grafana panels from InfluxDB on a Charts view.

The dashboard is built. "The dashboard as built" below says what `scripts/ha-dashboard.py` makes and where it departs from this design. `docs/home-assistant-plan.md` is the plan it belongs to.

## What the design rests on

| Fact | Source |
|---|---|
| Home Assistant runs at `http://10.0.0.141` | the Late 2014 mini |
| The five AirMaster units are in it | `ha-airmaster` |
| A "House" dashboard exists | five AirMaster tiles, two switches, weather |
| pivac's values arrive over MQTT | `pivac-ha-mqtt`, `docs/home-assistant-mqtt.md` |
| Grafana refuses to be framed | `allow_embedding` unset, 13.3.2 |
| Grafana has no anonymous access | `grafana.ini` |

Rooms, plant, energy and water on every view below are pivac values, which reach Home Assistant through `pivac-ha-mqtt`. The dashboard is built once that service is running on the Pi.

## Structure

![Home view wireframe](home-assistant-dashboard-home.svg)

The Home view has a status bar, four blocks and a row of view buttons.

| Block | Holds | Tap opens |
|---|---|---|
| Status bar | date, outside, heat source, DHW, alert count | Alerts |
| A Rooms | five rooms: temperature, setpoint, call, 24 h trend | Climate |
| B Plant | loop and tank temperatures, pressures, boiler, chiller, relays | Plant |
| C Devices | the switches and lights used daily | Devices |
| D Today | house power, heat pump power, water, DHW tank | Energy, Water |
| Alerts line | the firing alert, or "none firing" | Alerts |

1. Block B is the WilhelmSK main page: the four water temperatures, the two pressures, the boiler's status, temperature and gas input, and the relay bank in the WilhelmSK order. The chiller tile is new.
2. Block C lists eight favourites by hand. "All devices" opens the Devices view, which Home Assistant fills by room, so a new bulb or plug appears there without an edit.
3. The status bar's three chips turn amber or red: heat source shows boiler or lockout, and the alert count is the number of firing Grafana rules from `pivac.GrafanaAlerts`.
4. A room tile is a thermostat card: it sets the setpoint and the mode through `pivac.RedLink` (`docs/home-assistant-mqtt.md`, Thermostat control). A room with a ceiling fan has the fan's tile under it, showing its speed in the fan's own steps, 0 (off) to 7, with a slider that sets it; the great room's speed automation overrides a hand setting at its next two-minute check. The script gives a tile to every fan Home Assistant places in a room's area. The tile's entity is a template number helper, since a fan entity gives only a percentage: its state is the percentage times the fan's step count over 100, rounded, and setting it calls `fan.set_percentage` with the step's percentage rounded down, or `fan.turn_off` at 0. `--push` makes the helper when Home Assistant has none, as "<Area> fan speed" (`number.great_room_fan_speed`), and leaves an existing one alone.

The other views:

| View | Holds |
|---|---|
| Climate | a card per room and the five AirMaster cards |
| Plant | a schematic of the loops with each probe, pump, ΔT and relay at its place |
| Energy | Emporia circuits, heat pump power and COP, Home Assistant's energy page |
| Water | domestic meter, DHW tank and recirculation, sprinkler zones |
| Devices | every light, plug, switch and sensor, by room |
| Charts | Grafana panels from InfluxDB |
| Alerts | every Grafana rule and its state, newest change first |

## Why this structure

**Tiles in place of a floor plan on Home.** Half of what the WilhelmSK page shows has no room: loop temperatures, pressures, the boiler, the relays. A floor plan puts those in a side panel anyway. Tiles also read the same at arm's length on the portable iPad and across a room on the wall. A floor plan needs a drawing per floor and suits the Devices view, where every item does sit in a room; it can be added there later without changing Home.

**One dashboard, two users.** The wall iPad signs in as a non-admin user named `kiosk`; the portable iPad signs in as David. Cards are identical. The kiosk user loses the sidebar and header. One dashboard means one place to edit.

**Sections layout.** Home Assistant's sections view places tiles on a grid that reflows: four columns on an iPad in landscape, two in portrait, one on a phone. The same dashboard therefore serves the phone app with no second design.

**Built-in cards first.** Tile, heading, badge, history graph, statistics graph, webpage and picture-elements cards cover every block. Each custom card is one more thing a monthly update can break and one more thing for a new owner to learn. The exceptions are the AirMaster card and one small add-on that hides the header for the kiosk user.

**Charts off the Home view.** A framed Grafana page is the heaviest thing on the dashboard, and WilhelmSK's Grafana widget goes blank after hours in the background. Home holds only native tiles, so the wall display stays light and never depends on Grafana being up.

## Charts

Three layers, each for a different question.

| Layer | Source | History | Where |
|---|---|---|---|
| 1 Tile trends | Home Assistant recorder | 10 days, then hourly | Home, Climate, Plant |
| 2 Grafana panels | InfluxDB | years, full resolution | Charts view |
| 3 Full Grafana | InfluxDB | years | button, opens Grafana |

1. **Tile trends** are the 24-hour line on a room tile and the history graph behind any tile's tap. They need no login and no Grafana. Their history starts on the day the pivac MQTT output starts; nothing is backfilled.
2. **Grafana panels** are the WilhelmSK charts. Each card on the Charts view frames one panel of the existing `PivacR` dashboard through Grafana's single-panel URL, with a fixed range such as the last 24 hours. Tabs on the view switch between heating, DHW, power and water.
3. **Full Grafana** is for analysis: zoom, other ranges, other dashboards. A button opens it in the browser.

Layer 2 needs two changes to Grafana, and a choice.

| Option | Change | Consequence |
|---|---|---|
| G1 Same-site login | `allow_embedding = true`; Home Assistant served at a `dglc.com` name through the Pi's nginx | one Grafana login per iPad, then panels load; also gives Home Assistant HTTPS and access away from home |
| G2 Shared dashboard link | `allow_embedding = true`; share `PivacR` externally | no login; anyone holding the link can read it; no template variables |
| G3 Anonymous viewer | `allow_embedding = true`; anonymous Viewer role | every dashboard readable by anyone on the internet |
| G4 No framing | none | Charts view is a page of buttons that open Grafana |

**G1 is the recommendation.** Safari blocks a framed site's login cookie when the frame and the page are on unrelated sites, which is the case for `10.0.0.141` framing `68lookout.dglc.com`. Under one parent domain the cookie is first-party and the login holds. G1 is untested here; if the cookie does not hold, G2 is the fallback. G3 is ruled out because Grafana faces the internet.

**Home Assistant reading InfluxDB directly** has a narrower use than it sounds. Its InfluxDB sensor runs a Flux query and returns one number, so it suits derived figures on tiles: yesterday's heat pump COP, gallons of DHW today, hours of boiler this week. It does not draw a series. I know of no built-in card that charts InfluxDB; the custom chart cards draw Home Assistant's own recorder.

**The other direction is worth having.** Home Assistant's InfluxDB integration can write its own entities to InfluxDB. Pointed at a separate bucket, `homeassistant`, it puts the coffee maker, the bulbs and any other native device into Grafana beside the pivac data, without touching the `pivac` bucket's names.

## The two iPads

| | Wall iPad | Portable iPad |
|---|---|---|
| App | Home Assistant app | Home Assistant app |
| User | `kiosk`, non-admin | David |
| Header and sidebar | hidden | shown |
| Lock | Guided Access, auto-lock off | none |
| Opens on | Home | last view |
| Away from home | not needed | needs G1 or Nabu Casa |

1. Wall iPad: landscape, on power, brightness on a schedule or dimmed at night. An iPad that offers the 80 % charge limit should have it on.
2. The kiosk user can switch lights and plugs and cannot reach the settings. A return to Home after an idle period needs a second add-on; it is left out unless wanted.
3. A Fire tablet with Fully Kiosk Browser shows the same dashboard at a lower price; the design does not depend on the iPad.

## Order of build

1. `pivac-ha-mqtt` in service on the Pi, with thermostat control on (`docs/home-assistant-mqtt.md`).
2. Home view with blocks A, B and D and the status bar, on a new dashboard beside "House".
3. Block C and the Devices view, from the device list in Home Assistant.
4. Climate, Plant, Energy, Water and Alerts views.
5. Charts view, after the Grafana choice.
6. The `kiosk` user and the wall iPad.
7. Make it the default dashboard and remove "House".

## The dashboard as built

`scripts/ha-dashboard.py --push` creates the dashboard "Lookout" at `/pivac-home` and replaces it whole, so a change is made in that script and pushed, never in Home Assistant's editor. It has eight views in the sections layout, four columns in landscape, from built-in cards only. Rooms takes the place of Climate: a section per Home Assistant area with its thermostat and everything placed in that area. Devices holds what is in no area and links to Home Assistant's own pages (`/home`, `/light`, `/security`), which list every device live. Both are read from Home Assistant's registries on each push, so a device added there appears at the next push; assign it an area and it moves to its room. An area created in Home Assistant gets a room and a tile on Home the same way. The Mac mini pushes hourly from `origin/master` through the launchd agent `com.dglc.ha-dashboard` (log in `~/Library/Logs/ha-dashboard.log`), and a push that changes nothing saves nothing, so open dashboards do not reload. "House" is untouched.

**Housekeeping** closes the Alerts view and lists what in Home Assistant waits on a person; Home carries its counts on one line under the alerts. Four lists are read on each push: discovered devices waiting to be added or ignored, integrations that failed to load, open repairs, and devices that an integration reaches on the LAN at an address the gateway has not reserved. The last compares the MAC addresses in Home Assistant's device registry with the UniFi gateway's clients, read with `~/.config/unifi/claude-agent.key`; a machine without that key leaves the list out. Pending updates and unavailable entities are templates, so they stay current between pushes.

1. The Plant view is tiles by loop, chiller and boiler; the schematic is not drawn.
2. The Charts view holds Home Assistant history graphs and a button that opens Grafana. Framed Grafana panels wait on the choice among G1, G2 and G4.
3. Room tiles carry no trend line; the Climate view has the 24-hour room graph.
4. Energy shows power per circuit. Energy in kWh needs an Integral helper per circuit.
5. The `kiosk` user and the hidden header are not set up.

## The trial dashboard

`scripts/ha-dashboard-trial.py --push` makes a second dashboard, "Lookout trial" at `/pivac-trial`, to compare with Lookout on the same iPad. It uses two custom cards from the Marketplace, `button-card` and `mini-graph-card`. No scheduled job runs it, and Lookout itself still uses built-in cards only.

Each view carries the detail that view is for.

| View | Holds |
|---|---|
| Home | a tile per room, the great room fan, the primary loop and chiller dials, the tank, the pressures, the heat source, alerts |
| Rooms | each room drawn: its tile, its fan, its air handler's water and air dials, airflow and humidity |
| Plant | a dial for the primary loop, the chiller and each zone loop; the tank, pressures, chiller and boiler tiles, relays |
| Energy | the three mains over their day; each panel's circuits as rows ranked by what they draw now; the 24-hour graph |
| Water | gallons by hour for a day and by day for two weeks, from the meter; flow now, the last draw and the two flow alerts; hot water; irrigation |
| Devices | lights by area with their scenes; plugs and switches; each appliance as a block; the plugs that power the monitoring |
| Details | every reading and control as lists: Lookout's Rooms view, then its Devices view |
| Charts | a section per subject (rooms, loop and tank, heat source, power, pressure), each as the last 24 hours in full and the last 30 days by day; a button to Grafana |
| Alerts | one tile that reads "All clear" or lists what is firing and why; the changes of the last three days; every rule as a row with a green, red or grey dot, grouped by what it watches; the readers' own health |

Three drawn elements repeat.

1. **The loop dial** serves every loop and coil. Its arc is a temperature scale; the lit span runs from the cooler probe to the warmer, the difference is the number in the middle, and the two temperatures sit under it. Orange is heat delivered, blue is cooling, and grey with "idle" is no flow, when the two probes say nothing about the loop. Water reads on 80 to 140 °F and air on 60 to 130 °F; a dial moves to its cooling scale, 35 to 75 °F for water and 45 to 85 °F for air, while its supply reads more than 2 °F under its return.
2. **The fan dial** is the same arc cut into the fan's steps, lit up to the speed, with the speed in the middle. The buttons beside it step the speed down and up, and stepping down from 1 turns the fan off.
3. **The room tile** shows the name, the setpoint and action, the temperature at 40 px and the last 24 hours along its bottom edge, with the heat setpoint as a thin grey line under the temperature's. The line is drawn on a span of at least 66 to 78 °F: the thermostats report whole degrees, so a room that held its setpoint all day gives a flat line, and a line scaled to its own range then sits on the tile's bottom edge and reads as empty. Its left edge and the temperature are orange while the room calls for heat and blue for cooling.

Loop pressure is a gauge: red under 15 psi and from 30, amber 15 to 18 and 28 to 30, green between. The 18 and 30 are the expansion tank's precharge and the relief valve's setting (`docs/hydronic-pressure-reset-checklist.md`); 15 and 28 are margins chosen for the display. UBT's line is amber under 105 °F.

The Devices view is read from Home Assistant's registries and grouped by what a thing is. A light or scene goes under Lights, a switch under Plugs and switches, and anything else under its device's name, where it shows its controls and the readings that have a device class. Two integrations whose devices are one thing to a person share a block: the cats and their flap, and the phone line. The printer's cartridges are drawn as four bars, red under 15 %. Bookkeeping entities stay on Details. The two plugs that power the Arduinos and the Sentry camera sit in their own block, where a tap opens the dialog in place of switching them.

A view that reads better on the trial moves into `ha-dashboard.py`, with built-in tiles in its place when a card is absent.

## Open questions

1. **A hostname for Home Assistant.** G1 needs a name such as `home.dglc.com` on Route 53 and a server block in the Pi's nginx. The alternative for remote access is a Nabu Casa subscription (price not checked).
2. **Which Grafana option**: G1, G2 or G4.
3. **The device list.** The Home Assistant token is on the M2, so this proposal was written without reading the entity list. Block C's eight favourites are placeholders.
4. **The wall iPad**: which model, where it hangs, landscape or portrait.
5. **A floor plan on the Devices view**: wanted or not. It needs a sketch per floor.
