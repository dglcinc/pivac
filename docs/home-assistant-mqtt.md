<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->
# pivac to Home Assistant over MQTT

`pivac.HomeAssistantMQTT` republishes pivac's Signal K values to the Mosquitto broker on Home Assistant, with a discovery message per entity. Entities appear in Home Assistant with names, units and device classes and need no YAML there. It is step 2 of `docs/home-assistant-plan.md`.

```
sensors -> pivac modules -> Signal K -> InfluxDB -> Grafana
                               |
                               +-> pivac-ha-mqtt -> Mosquitto -> Home Assistant
```

The module reads Signal K's REST tree every 5 s, as `pivac.LoopDelta` does, and holds one broker connection. The other pivac services are unchanged, and RedLink and Emporia keep their single poller. Nothing goes back to Signal K, so InfluxDB gains no measurement.

## What is published

A path becomes an entity only if a rule in `RULES` in `pivac/HomeAssistantMQTT.py` matches it. The live tree gives 176 entities in 19 devices, and five thermostat entities more with thermostat control on.

| Device in Home Assistant | Entities | Source |
|---|---|---|
| `<Room>` thermostat (five) | 6 each | `RedLink` |
| Outdoor | 2 | `RedLink` |
| Hydronic loop | 15 | `OneWireTherm`, `LoopDelta`, pressure board |
| Domestic hot water | 2 | pressure board |
| Air handler coils | 20 | `LoopDelta` |
| Control relays | 10 | `GPIO` |
| Chiller | 18 | `ChiltrixModbus` |
| Boiler | 14 | `Sentry` |
| House power, Apartment power | 11 each | `Emporia` |
| Domestic water | 5 | `DomesticWater` |
| Irrigation | 2 | `Sprinkler` |
| pivac alerts | 34 | `GrafanaAlerts` |
| pivac | 2 | `RedLink` error counters |

1. **Thermostats** give temperature, humidity, heat setpoint, cool setpoint and state (`off`, `heat`, `cool`, `fan`). With thermostat control on, each also has a thermostat entity that sets the setpoint and the mode; see Thermostat control below. `mode` is the switch position, and `state` is what the equipment is doing.
2. **Air handler coils** carries only the gated ΔT and flow that `LoopDelta` derives. Every other value under `environment.inside.hvac.ah.<zone>` is left out, because each AirMaster unit reports to Home Assistant itself and a second source would create each entity twice.
3. **Chiller** leaves out the 221 `raw.r<n>` registers. They stay in InfluxDB.
4. **pivac alerts** has one problem sensor per Grafana rule, on while the rule fires, with the rule's state and message as attributes.
5. **Relays** use `.state`; `.statenum` is the same value as a number and is left out. Thermostat `scale`, `redlinkid` and `statenum`, and the water meter's `runningFor` text, are left out too.
6. **Emporia** publishes watts. Home Assistant's Energy dashboard needs kWh, which an Integral helper per circuit provides there. **Domestic water**'s meter total is a `water` sensor in gallons with `total_increasing`, which the Energy dashboard takes directly.

## Units

| Signal K value | Sent as | Home Assistant class |
|---|---|---|
| Temperature, K | °C | `temperature` |
| Setpoint, boiler display, °F | °F | `temperature` |
| ΔT, K | °F (× 1.8) | none |
| Humidity, 0 to 1 | % | `humidity` |
| Pressure | psi | `pressure` |
| Power | W | `power` |
| Water flow | gal/min | `volume_flow_rate` |
| Chiller flow | L/min | `volume_flow_rate` |

Home Assistant converts a `temperature` sensor to the unit system it is set to, so kelvin goes out as Celsius and shows in Fahrenheit. That conversion adds 32, which is wrong for a difference, so ΔT goes out already in Fahrenheit with no device class.

## Stale and offline

| Event | What Home Assistant shows |
|---|---|
| A source stops (Signal K timestamp over 300 s old) | that entity unavailable after 600 s |
| `pivac-ha-mqtt` or the Pi stops | every entity unavailable at once |
| Home Assistant restarts | values return within one 5 s cycle |
| The broker restarts | values return when the connection does |

Signal K holds a dead path at its last value, so the module checks each timestamp and stops publishing a stale one. Each entity carries `expire_after: 600`. An unchanged value is sent again every 60 s to keep it alive. The broker's last-will message on `pivac/bridge/status` covers the process itself.

## Topics

| Topic | Payload | Retained |
|---|---|---|
| `pivac/bridge/status` | `online` or `offline` | yes |
| `pivac/state/<path>` | the value | no |
| `pivac/attr/<path>` | JSON attributes (alerts) | no |
| `homeassistant/<component>/pivac/<id>/config` | discovery JSON | yes |

`<path>` is the Signal K path with `/` for `.`; `<id>` is the path in lower case with `_` for every other character. The entity's `unique_id` is `pivac_<id>`, so it follows the Signal K path: a renamed path is a new entity.

## Install on the Pi

1. In Home Assistant, create the broker login: **Settings**, **People**, **Users**, **Add user**, name `pivac`, with **Can only log in from the local network** on. The Mosquitto add-on accepts any Home Assistant user.
2. Install the client library:
   ```bash
   ~/pivac-venv/bin/pip install "paho-mqtt>=2"
   ```
3. Copy the `pivac.HomeAssistantMQTT` block from `config/config.yml.sample` into `/etc/pivac/config.yml` and set `mqtt.password`.
4. Check the mapping with no broker involved. This prints the counts and connects to nothing:
   ```bash
   cd ~/github/pivac && ~/pivac-venv/bin/python -c "
   import pivac.HomeAssistantMQTT as m
   r = m.status({'dry_run': True}); r.pop('messages'); print(r)"
   ```
5. Install and start the unit:
   ```bash
   sudo cp ~/github/pivac/scripts/systemd/pivac-ha-mqtt.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now pivac-ha-mqtt
   journalctl -u pivac-ha-mqtt -n 20 --no-pager
   ```
   The journal shows `Connected to MQTT broker` and `announced 176 entities`.
6. In Home Assistant, open **Settings**, **Devices & services**, **MQTT**. The devices in the table above are listed.

Do step 5 before the next `pivac-services.sh restart`, which names this unit.

## Thermostat control

Home Assistant sets a thermostat through pivac, and `pivac.RedLink` stays the only client of the Honeywell account. Home Assistant's own Honeywell integration is not installed: a second poller doubles the calls against a rate limit that already trips.

```
thermostat card -> Mosquitto -> pivac-redlink -> Honeywell -> thermostat
                   pivac/cmd/thermostat/<ZONE>/temperature | heatset | coolset | mode
```

| Setting | Block | Default |
|---|---|---|
| `thermostat_control` | `pivac.HomeAssistantMQTT` | `false` |
| `commands.enabled` | `pivac.RedLink` | `false` |
| `commands.setpoint_min`, `setpoint_max` | `pivac.RedLink` | 55, 85 °F |
| `commands.modes` | `pivac.RedLink` | `off`, `heat`, `cool` |
| `commands.zone_modes` | `pivac.RedLink` | none |
| `commands.max_age_s` | `pivac.RedLink` | 120 |

1. **Turn both on.** `thermostat_control` creates the thermostat entities; `commands.enabled` makes `pivac-redlink` listen. With only the first, the cards show and do nothing. Restart `pivac-redlink` and `pivac-ha-mqtt` after the change; the RedLink restart costs its 75 s login.
2. **A setpoint goes to the mode the thermostat is in**: the heat setpoint in Heat, the cool setpoint in Cool. In Off it is refused. In Auto the card shows both setpoints and sets each by itself. Home Assistant keeps either the single target or the low and high pair, whichever it heard last, so the bridge publishes only the set the mode uses on `pivac/climate/<ZONE>/target`, `/low` and `/high`, and clears the other.
3. **A change acts as the thermostat's own arrows do.** On a schedule it starts a temporary hold that ends at the next schedule period. In a hold it keeps the hold.
4. **The card shows the new value after RedLink's next refresh**, about 10 to 20 s, and until then the old one. A refresh fails 15 to 30 % of the time at Honeywell, which adds a cycle.
5. **Auto is offered only on a thermostat named in `zone_modes`**, and Home Assistant shows it as heat/cool. The great room and kitchen run in Auto and are listed; the other three sit on Heat and are offered Off, Heat and Cool. The limits and mode lists are written once, in RedLink's `commands:` block, and the bridge reads them from there.
6. **Refused and failed commands are in the journal**: `journalctl -u pivac-redlink | grep -i "RedLink"`. A setpoint outside the range, a mode not in the list, and a command older than 120 s are dropped there and nowhere else.
7. **Anyone who can publish to the broker can set a thermostat.** The broker takes logins only, on the LAN.

Each thermostat also gains a `mode` path in Signal K, `environment.inside.thermostat.<ZONE>.mode`, which InfluxDB records.

## Changing what is published

1. **Rename a room or probe in Home Assistant's lists.** Add it under `labels:` in the config block, keyed by the path segment (`DSTRS_FAM_ROOM: Family room`), and restart the unit. Home Assistant keeps the entity and takes the new name.
2. **Keep a path out.** Add a regular expression under `exclude:`. An entity already created stays in Home Assistant as unavailable; list its path under `remove:` to delete it.
3. **Add a path.** Add a rule to `RULES`: a pattern on the full path, a `kind` from `KINDS`, a name and a device. The first matching rule wins, and a rule of `None` excludes. `tests/test_homeassistant_mqtt.py` checks every rule.
4. **Retire a path.** List it under `remove:`. The module publishes an empty retained discovery message, which deletes the entity. Leave the line in place until Home Assistant has seen it once.
