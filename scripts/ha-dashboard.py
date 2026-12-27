#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""Build the pivac dashboard in Home Assistant.

The dashboard of docs/home-assistant-dashboard-design.md, written as code so it
can be rebuilt after a change here or a loss there.  It shows the entities
`pivac-ha-mqtt` and the AirMaster integration create.  The views are drawn in
ha-dashboard-views.py, which must sit beside this file; this file holds the
connection, the registries, the tile builders those views use and the
built-in-card views they replaced, which `--tiles` prints.

    ha-dashboard.py            print the dashboard's JSON
    ha-dashboard.py --push     create the dashboard if it is absent, then save it

The Rooms and Devices views are read from Home Assistant's registries on each
run: Rooms holds everything placed in each area, Devices what is in no area.
A device added in Home Assistant therefore appears at the next push.  A fan
placed in a room's area gets a speed tile under that room on Home, and
`--push` makes the helper the tile reads if Home Assistant lacks it.

The Alerts view ends with Housekeeping: what in Home Assistant waits on a
person.  Discovered devices, integrations that failed to load, repairs and
devices on an unreserved address are read on each run; pending updates and
unavailable entities are templates and stay live between runs.  The address
check reads the UniFi gateway with ~/.config/unifi/claude-agent.key and is
left out where that file is absent.

`--push` replaces the whole dashboard, so an edit made in Home Assistant's own
editor is lost at the next push: change this file instead.  It talks to the
WebSocket API with the token in ~/.config/homeassistant/claude-agent.key and
needs `websocket-client`.
"""
import argparse
import importlib.util
import json
import os
import re
import ssl
import sys
import urllib.request

HOST = os.environ.get("HA_HOST", "10.0.0.141")
TOKEN_FILE = os.path.expanduser("~/.config/homeassistant/claude-agent.key")
UNIFI = os.environ.get("UNIFI_HOST", "10.0.0.1")
UNIFI_KEY_FILE = os.path.expanduser("~/.config/unifi/claude-agent.key")
URL_PATH = "pivac-home"
TITLE = "Lookout"
GRAFANA = "https://68lookout.dglc.com/grafana/"

# Room: (thermostat entity stem, AirMaster entity stem, pivac coil stem).
ROOMS = [
    ("Great room", "great_room_thermostat", "living_room_great_room", "great_room"),
    ("Kitchen", "kitchen_thermostat", "kitchen_kitchen", "kitchen"),
    ("Master bedroom", "master_bedroom_thermostat", "bedroom_master_bedroom", "master_bedroom"),
    ("Kids room", "kids_room_thermostat", "kids_room_kids_room", "kids_room"),
    ("Downstairs family room", "downstairs_family_room_thermostat", "utility_utility", "utility"),
]
# Home Assistant areas: (area id, title, thermostat stem, pivac coil stem, entity
# prefixes that belong here though their device has no area).
AREAS = [
    ("great_room", "Great room", "great_room_thermostat", "great_room", ()),
    ("kitchen", "Kitchen", "kitchen_thermostat", "kitchen", ()),
    ("mbr", "Master bedroom", "master_bedroom_thermostat", "master_bedroom",
     ("sensor.bedroom_master_bedroom_", "binary_sensor.bedroom_master_bedroom_")),
    ("kids_room", "Kids room", "kids_room_thermostat", "kids_room", ()),
    ("utility", "Utility and downstairs family room", "downstairs_family_room_thermostat",
     "utility", ()),
]
CONTROL_DOMAINS = ("light", "switch", "lock", "cover", "fan", "scene", "select", "climate",
                   "media_player", "vacuum", "camera", "button", "number", "humidifier")
# Left behind by the master bedroom unit's old MQTT discovery; all unavailable.
STALE = ("sensor.master_bedroom_airflow", "sensor.master_bedroom_blower_speed",
         "sensor.master_bedroom_coil_water", "sensor.master_bedroom_return_air",
         "sensor.master_bedroom_supply_air", "sensor.master_bedroom_unit_type",
         "sensor.master_bedroom_wifi_signal", "binary_sensor.master_bedroom_call_",
         "binary_sensor.master_bedroom_control_board", "number.master_bedroom_stored_airflow_")
# Integrations whose unplaced entities are plant or system values, shown elsewhere.
NOT_DEVICES = ("mqtt", "airmaster", "hassio", "sun", "backup", "person", "google_translate",
               "marketplace", "met", "shopping_list", "template")
# A flow from one of these sources is a person's own, open in their browser.
OWN_FLOWS = ("user", "reconfigure", "import", "system")

# The order of the WilhelmSK Control Relays tile.
RELAYS = ["zv", "blr", "dhw", "hpheat", "hpcool", "hpcall", "dhwx", "bos1", "bos2", "scala"]
HOUSE = ["main", "chiltrix", "hall_sub_panel", "utility_sub_panel", "bova_great_room",
         "bova_kitchen", "wall_oven", "microwave_refrigerator", "downstairs_bath_floor",
         "dont_know", "balance"]
APARTMENT = ["main", "furnace", "air_conditioner", "clothes_washer", "kitchen_plugs_1",
             "kitchen_plugs_2", "garage_entry_basement", "gfi_garage_outlets", "trophy_a",
             "upstairs_back", "balance"]
ALERTS = [
    "ah_greatroom_air_return_stale", "ah_kids_air_return_stale", "ah_kitchen_air_return_stale",
    "ah_mbr_air_return_stale", "ah_utility_air_return_stale", "arduino_dhw_psi_stale",
    "arduino_hydronic_psi_stale", "chiltrix_cooling_cold", "chiltrix_fault_latched",
    "chiltrix_modbus_stale", "chiltrix_pump_only_flow_low", "chiltrix_zero_flow",
    "circ_temp_stale", "domestic_flow_continuous", "domestic_flow_high", "domestic_water_stale",
    "hydronic_in_stale", "hydronic_lbt_stale", "hydronic_out_stale", "hydronic_ubt_stale",
    "hz432_mode_changeover", "loop_a_return_stale", "loop_a_supply_stale", "loop_b_return_stale",
    "loop_b_supply_stale", "redlink_error_burst", "redlink_stale", "redlink_stale_fast",
    "sentry_cycle_stale", "sentry_decode_margin", "sentry_outdoor_divergence",
    "sentry_watertemp_stale", "zone_coolset_spread", "zone_heatset_spread",
]

# Tuya bulbs and scenes: (entity, name).
LIGHTS = [
    ("light.hall_lamp", "Hall lamp"),
    ("light.family_room", "Family room"),
    ("light.mancave_mancave_1", "Mancave 1"),
    ("light.mancave_2", "Mancave 2"),
    ("light.mancave_fp_1", "Mancave fireplace 1"),
    ("light.mancave_fp_2", "Mancave fireplace 2"),
    ("light.mancave_entry_inside", "Mancave entry"),
    ("light.mancave_outside", "Mancave outside"),
    ("light.smart_bulb_a19_led_2", "Bulb 2"),
    ("light.smart_bulb_a19_led_3", "Bulb 3"),
    ("light.smart_bulb_a19_led_4", "Bulb 4"),
]
SCENES = [
    ("scene.turn_off_all_lights", "All lights off"),
    ("scene.mancave_lights_on", "Mancave lights on"),
    ("scene.turn_on", "Turn on"),
    ("scene.turn_off", "Turn off"),
]

FIRING = ("{% set on = states.binary_sensor | selectattr('entity_id', 'search', "
          "'^binary_sensor.pivac_alerts_') | selectattr('state', 'eq', 'on') | list %}")


def nav(view):
    return {"action": "navigate", "navigation_path": "/%s/%s" % (URL_PATH, view)}


def tile(entity, name=None, columns=6, **extra):
    card = {"type": "tile", "entity": entity, "grid_options": {"columns": columns}}
    if name:
        card["name"] = name
    card.update(extra)
    return card


def link(name, path, icon):
    return {"type": "button", "name": name, "icon": icon, "show_state": False,
            "tap_action": {"action": "navigate", "navigation_path": path},
            "grid_options": {"columns": 3, "rows": 2}}


def heading(text, icon, view=None):
    card = {"type": "heading", "heading": text, "heading_style": "title", "icon": icon}
    if view:
        card["tap_action"] = nav(view)
    return card


def section(cards, span=1):
    out = {"type": "grid", "cards": cards}
    if span > 1:
        out["column_span"] = span
    return out


def graph(title, entities, hours=24):
    return {"type": "history-graph", "title": title, "hours_to_show": hours,
            "entities": [{"entity": e, "name": n} for e, n in entities],
            "grid_options": {"columns": "full"}}


def room_tile(name, stem, columns=12):
    return tile("climate.%s" % stem, name, columns,
                state_content=["hvac_action", "current_temperature"],
                features=[{"type": "target-temperature"}])


def fan_tile(name, entity, columns=12):
    return tile(entity, name, columns, icon="mdi:ceiling-fan",
                features=[{"type": "numeric-input", "style": "slider"}])


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def fans(reg):
    """The fans Home Assistant places in each area, as {area id: [(fan entity,
    helper name, helper entity)]}.  The helper is a template number that reads
    and sets the fan's speed in the fan's own steps; `ensure_fan_helpers` makes
    it.  The first fan of an area is "<Area> fan speed", the next "<Area> fan 2
    speed"."""
    found = {}
    if not reg:
        return found
    titles = {a[0]: a[1] for a in AREAS}
    titles.update({a["area_id"]: a["name"] for a in reg.get("areas", [])
                   if a["area_id"] not in titles})
    for ent in sorted(reg["entities"], key=lambda e: e["entity_id"]):
        if not ent["entity_id"].startswith("fan.") or ent.get("disabled_by") \
                or ent.get("hidden_by"):
            continue
        area = ent.get("area_id") or reg["device_area"].get(ent.get("device_id"))
        if area not in titles:
            continue
        mine = found.setdefault(area, [])
        name = "%s fan%s speed" % (titles[area], " %d" % (len(mine) + 1) if mine else "")
        mine.append((ent["entity_id"], name, "number." + slug(name)))
    return found


def fan_helper(fan, name, steps):
    """The template number's settings.  Home Assistant turns a percentage into
    a step by rounding up, so the percentage sent is the step's, rounded down."""
    return {
        "name": name,
        "state": "{{ ((state_attr('%s', 'percentage') | float(0)) * %d / 100) | round | int "
                 "if is_state('%s', 'on') else 0 }}" % (fan, steps, fan),
        "min": 0, "max": steps, "step": 1,
        "set_value": [{
            "if": [{"condition": "template", "value_template": "{{ value | int == 0 }}"}],
            "then": [{"action": "fan.turn_off", "target": {"entity_id": fan}}],
            "else": [{"action": "fan.set_percentage", "target": {"entity_id": fan},
                      "data": {"percentage": "{{ (value | int * 100 / %d) | int }}" % steps}}]}],
        "additional_options": {
            "availability": "{{ states('%s') not in ['unavailable', 'unknown'] }}" % fan},
    }


def relays():
    return {"type": "glance", "columns": 5, "state_color": True, "show_state": False,
            "entities": [{"entity": "binary_sensor.control_relays_%s" % r, "name": r.upper()}
                         for r in RELAYS],
            "grid_options": {"columns": "full"}}


def alerts_card():
    return {"type": "markdown", "grid_options": {"columns": "full"}, "content": FIRING + (
        "{% if on %}**{{ on | count }} firing**\n"
        "{% for a in on %}- {{ a.name | replace('pivac alerts ', '') }}"
        "{% if a.attributes.message %}: {{ a.attributes.message }}{% endif %}\n{% endfor %}"
        "{% else %}No alerts firing.{% endif %}")}


def view_buttons():
    views = [("Rooms", "rooms", "mdi:floor-plan"), ("Plant", "plant", "mdi:pipe"),
             ("Energy", "energy", "mdi:lightning-bolt"), ("Water", "water", "mdi:water"),
             ("Devices", "devices", "mdi:power-plug"), ("Charts", "charts", "mdi:chart-line"),
             ("Alerts", "alerts", "mdi:bell")]
    return [{"type": "button", "name": n, "icon": i, "tap_action": nav(v), "show_state": False,
             "grid_options": {"columns": 3, "rows": 2}} for n, v, i in views]


def home(reg=None):
    plant = [
        heading("Plant", "mdi:pipe", "plant"),
        tile("sensor.hydronic_loop_in_temperature", "IN"),
        tile("sensor.hydronic_loop_out_temperature", "OUT"),
        tile("sensor.hydronic_loop_ubt_temperature", "UBT"),
        tile("sensor.hydronic_loop_lbt_temperature", "LBT"),
        tile("sensor.hydronic_loop_pressure", "Hydronic", icon="mdi:gauge"),
        tile("sensor.domestic_hot_water_pressure", "DHW", icon="mdi:gauge"),
        tile("sensor.chiller_mode", "Chiller", state_content=["state"]),
        tile("sensor.chiller_compressor_speed", "Compressor", icon="mdi:sine-wave"),
        tile("sensor.boiler_status", "Boiler"),
        tile("sensor.boiler_water_temperature", "Boiler water"),
        relays(),
    ]
    devices = [
        heading("Devices", "mdi:power-plug", "devices"),
        tile("switch.kitchen_coffee_maker", "Coffee maker"),
        tile("switch.utility_wemo_deck_lights", "Deck lights"),
        tile("light.hall_lamp", "Hall lamp"),
        tile("light.family_room", "Family room"),
        tile("scene.turn_off_all_lights", "All lights off"),
        tile("scene.mancave_lights_on", "Mancave lights on"),
        tile("sensor.kitchen_hp_color_laserjet_mfp_m277dw", "Printer"),
        tile("weather.home", "Weather"),
    ]
    today = [
        heading("Today", "mdi:calendar-today", "energy"),
        tile("sensor.house_power_main", "House power"),
        tile("sensor.house_power_chiltrix", "Heat pump power"),
        tile("sensor.apartment_power_main", "Apartment power"),
        tile("sensor.domestic_water_flow", "Water flow"),
        {"type": "statistic", "entity": "sensor.domestic_water_meter_total", "name": "Water today",
         "stat_type": "change", "period": {"calendar": {"period": "day"}},
         "grid_options": {"columns": 6}},
        tile("sensor.domestic_hot_water_recirculation_temperature", "DHW recirculation"),
        heading("Alerts", "mdi:bell", "alerts"),
        alerts_card(),
        housekeeping_line(reg),
    ]
    by_area = fans(reg)
    room_fans = {a[2]: by_area[a[0]] for a in AREAS if a[0] in by_area}
    return {
        "title": "Home", "path": "home", "icon": "mdi:home", "type": "sections", "max_columns": 4,
        "badges": [
            {"type": "entity", "entity": "sensor.outdoor_temperature", "name": "Outside",
             "show_name": True},
            {"type": "entity", "entity": "binary_sensor.control_relays_hpheat", "name": "Heat pump",
             "show_name": True, "icon": "mdi:heat-pump"},
            {"type": "entity", "entity": "binary_sensor.control_relays_blr", "name": "Boiler",
             "show_name": True, "icon": "mdi:water-boiler"},
            {"type": "entity", "entity": "binary_sensor.control_relays_dhw", "name": "DHW",
             "show_name": True, "icon": "mdi:water-thermometer"},
            {"type": "entity", "entity": "sensor.chiller_fault_code", "name": "Chiller fault",
             "show_name": True},
        ],
        "sections": [
            section([heading("Rooms", "mdi:floor-plan", "rooms")]
                    + [card for n, t, _, _ in ROOMS
                       for card in [room_tile(n, t)]
                       + [fan_tile(name[:-len(" speed")], helper)
                          for _, name, helper in room_fans.get(t, [])]]
                    + [{"type": "area", "area": a[0], "navigation_path":
                        "/%s/rooms" % URL_PATH, "grid_options": {"columns": 6}}
                       for a in other_areas(reg)]),
            section(plant),
            section(devices),
            section(today),
            section(view_buttons(), span=4),
        ],
    }


def area_entities(reg, area_id, extra_prefixes=()):
    """Every enabled, visible entity Home Assistant places in an area, as
    (controls, readings): the things to operate and the things to read.
    Configuration and diagnostic entities are left to the device's own page."""
    controls, readings = [], []
    if not reg:
        return controls, readings
    for ent in sorted(reg["entities"], key=lambda e: e["entity_id"]):
        eid = ent["entity_id"]
        if ent.get("disabled_by") or ent.get("hidden_by") or ent.get("entity_category"):
            continue
        if eid.startswith(STALE) or eid.endswith("_assigned_device"):
            continue
        area = ent.get("area_id") or reg["device_area"].get(ent.get("device_id"))
        if area != area_id and not eid.startswith(tuple(extra_prefixes)):
            continue
        domain = eid.split(".")[0]
        if domain in CONTROL_DOMAINS:
            controls.append(eid)
        elif domain in ("sensor", "binary_sensor"):
            readings.append(eid)
    return controls, readings


def readings_card(title, entities):
    return {"type": "entities", "title": title, "state_color": True, "entities": entities,
            "grid_options": {"columns": "full"}}


def other_areas(reg):
    """Areas made in Home Assistant that AREAS does not name, in its order, so
    a new area gets a room without a change here."""
    named = {a[0] for a in AREAS}
    return [(a["area_id"], a["name"], None, None, ())
            for a in (reg or {}).get("areas", []) if a["area_id"] not in named]


def rooms(reg=None):
    """A section per Home Assistant area holding everything in it.  The list
    is read from the registries when the dashboard is pushed, so a device
    added to an area appears at the next push."""
    sections = []
    for area_id, name, stat, coil, extra in AREAS + other_areas(reg):
        cards = [heading(name, "mdi:floor-plan")]
        static = []
        if stat:
            cards.append({"type": "thermostat", "entity": "climate.%s" % stat,
                          "show_current_as_primary": True,
                          "features": [{"type": "climate-hvac-modes"}],
                          "grid_options": {"columns": "full"}})
            static = ["sensor.%s_humidity" % stat, "sensor.%s_mode" % stat,
                      "sensor.air_handler_coils_%s_water_dt" % coil,
                      "sensor.air_handler_coils_%s_air_dt" % coil]
        controls, readings = area_entities(reg, area_id, extra)
        cards += [tile(e, features=[{"type": "light-brightness"}]) if e.startswith("light.")
                  else tile(e) for e in controls if not e.startswith("climate.")]
        if static or readings:
            cards.append(readings_card("Readings", static + readings))
        sections.append(section(cards))
    sections.append(section([graph("Room temperature, 24 h", [
        ("sensor.%s_temperature" % stat, name) for name, stat, _, _ in ROOMS]
        + [("sensor.outdoor_temperature", "Outside")])], span=2))
    return {"title": "Rooms", "path": "rooms", "icon": "mdi:floor-plan", "type": "sections",
            "max_columns": 4, "sections": sections}


def plant():
    hl = "sensor.hydronic_loop_"
    return {"title": "Plant", "path": "plant", "icon": "mdi:pipe", "type": "sections",
            "max_columns": 4, "sections": [
        section([
            heading("Primary loop and tank", "mdi:pipe"),
            tile(hl + "in_temperature", "IN"), tile(hl + "out_temperature", "OUT"),
            tile(hl + "ubt_temperature", "UBT"), tile(hl + "lbt_temperature", "LBT"),
            tile(hl + "primary_loop_dt", "Primary ΔT"),
            tile("binary_sensor.hydronic_loop_primary_loop_flowing", "Primary pump"),
            tile(hl + "pressure", "Hydronic pressure", icon="mdi:gauge"),
            tile("sensor.domestic_hot_water_pressure", "DHW pressure", icon="mdi:gauge"),
        ]),
        section([
            heading("Zone loops", "mdi:pipe-valve"),
            tile(hl + "loop_a_supply_temperature", "A supply"),
            tile(hl + "loop_a_return_temperature", "A return"),
            tile(hl + "loop_a_dt", "A ΔT"),
            tile("binary_sensor.hydronic_loop_loop_a_flowing", "A pump"),
            tile(hl + "loop_b_supply_temperature", "B supply"),
            tile(hl + "loop_b_return_temperature", "B return"),
            tile(hl + "loop_b_dt", "B ΔT"),
            tile("binary_sensor.hydronic_loop_loop_b_flowing", "B pump"),
        ]),
        section([
            heading("Chiller", "mdi:heat-pump"),
            tile("sensor.chiller_mode", "Mode", state_content=["state"]),
            tile("binary_sensor.chiller_switched_on", "Switch"),
            tile("sensor.chiller_inlet_temperature", "Inlet"),
            tile("sensor.chiller_outlet_temperature", "Outlet"),
            tile("sensor.chiller_water_dt", "Water ΔT"),
            tile("sensor.chiller_water_flow", "Flow"),
            tile("sensor.chiller_compressor_speed", "Compressor"),
            tile("sensor.chiller_input_current", "Current"),
            tile("sensor.house_power_chiltrix", "Power"),
            tile("sensor.chiller_ambient_temperature", "Ambient"),
            tile("sensor.chiller_heating_target", "Heating target"),
            tile("sensor.chiller_cooling_target", "Cooling target"),
            tile("sensor.chiller_startup_flow", "Startup flow"),
            tile("sensor.chiller_fault_code", "Fault code"),
        ]),
        section([
            heading("Boiler", "mdi:water-boiler"),
            tile("sensor.boiler_status", "Status"),
            tile("sensor.boiler_water_temperature", "Water"),
            tile("sensor.boiler_gas_input", "Gas input"),
            tile("sensor.boiler_outdoor_temperature", "Outdoor"),
            tile("binary_sensor.boiler_burner", "Burner"),
            tile("binary_sensor.boiler_circulator", "Circulator"),
            tile("binary_sensor.boiler_thermostat_demand", "Demand"),
            tile("binary_sensor.boiler_dhw_priority", "DHW priority"),
            {"type": "picture-entity", "entity": "camera.utility_boiler_sentry_monitor_live_view",
             "camera_view": "auto", "show_name": False, "show_state": False,
             "grid_options": {"columns": "full"}},
        ]),
        section([heading("Control relays", "mdi:electric-switch"), relays()], span=2),
        section([graph("Loop and tank, 24 h", [
            (hl + "in_temperature", "IN"), (hl + "out_temperature", "OUT"),
            (hl + "ubt_temperature", "UBT"), (hl + "lbt_temperature", "LBT")])], span=2),
    ]}


def energy():
    def circuits(panel, names):
        return [tile("sensor.%s_power_%s" % (panel, n), n.replace("_", " ").capitalize())
                for n in names]
    return {"title": "Energy", "path": "energy", "icon": "mdi:lightning-bolt", "type": "sections",
            "max_columns": 4, "sections": [
        section([heading("House", "mdi:home-lightning-bolt")] + circuits("house", HOUSE)),
        section([heading("Apartment", "mdi:home-city")] + circuits("apartment", APARTMENT)),
        section([graph("Power, 24 h", [
            ("sensor.house_power_main", "House"), ("sensor.house_power_chiltrix", "Heat pump"),
            ("sensor.apartment_power_main", "Apartment")])], span=2),
    ]}


def water():
    return {"title": "Water", "path": "water", "icon": "mdi:water", "type": "sections",
            "max_columns": 4, "sections": [
        section([
            heading("Domestic water", "mdi:water-pump"),
            tile("sensor.domestic_water_flow", "Flow"),
            tile("binary_sensor.domestic_water_flowing", "Flowing"),
            tile("sensor.domestic_water_draw_volume", "Last draw"),
            tile("sensor.domestic_water_draw_duration", "Draw time"),
            tile("sensor.domestic_water_meter_total", "Meter"),
            {"type": "statistic", "entity": "sensor.domestic_water_meter_total", "name": "Today",
             "stat_type": "change", "period": {"calendar": {"period": "day"}},
             "grid_options": {"columns": 6}},
        ]),
        section([
            heading("Hot water", "mdi:water-thermometer"),
            tile("sensor.domestic_hot_water_pressure", "Pressure", icon="mdi:gauge"),
            tile("sensor.domestic_hot_water_recirculation_temperature", "Recirculation"),
            tile("binary_sensor.control_relays_dhw", "DHW call"),
            tile("binary_sensor.control_relays_scala", "Booster pump"),
        ]),
        section([
            heading("Irrigation", "mdi:sprinkler"),
            tile("sensor.irrigation_flow", "Flow"),
            tile("binary_sensor.irrigation_active", "Active"),
        ]),
        section([graph("Water flow, 24 h", [
            ("sensor.domestic_water_flow", "Domestic"), ("sensor.irrigation_flow", "Irrigation")]),
            graph("DHW pressure, 24 h", [("sensor.domestic_hot_water_pressure", "DHW")])], span=2),
    ]}


def devices(reg=None):
    """What sits in no area, by integration, and links to Home Assistant's own
    pages, which list every device live.  Things in an area are on Rooms."""
    by = {}
    if reg:
        for ent in sorted(reg["entities"], key=lambda e: e["entity_id"]):
            eid = ent["entity_id"]
            if ent.get("disabled_by") or ent.get("hidden_by") or ent.get("entity_category"):
                continue
            if ent.get("area_id") or reg["device_area"].get(ent.get("device_id")):
                continue
            if ent.get("platform") in NOT_DEVICES or eid.startswith(STALE):
                continue
            by.setdefault(ent["platform"], []).append(eid)
    sections = [section([
        heading("Home Assistant's own pages", "mdi:home-assistant"),
        link("All devices", "/home", "mdi:devices"),
        link("Lights", "/light", "mdi:lightbulb-group"),
        link("Security", "/security", "mdi:shield-home"),
        link("Air handlers", "/airmaster", "mdi:air-filter"),
        tile("todo.shopping_list", "Shopping list"),
        {"type": "weather-forecast", "entity": "weather.home", "forecast_type": "daily",
         "grid_options": {"columns": "full"}},
    ])]
    for platform in sorted(by):
        ids = by[platform]
        controls = [e for e in ids if e.split(".")[0] in CONTROL_DOMAINS]
        readings = [e for e in ids if e.split(".")[0] in ("sensor", "binary_sensor")]
        cards = [heading("No area: %s" % platform, "mdi:help-circle-outline")]
        cards += [tile(e, features=[{"type": "light-brightness"}]) if e.startswith("light.")
                  else tile(e) for e in controls]
        if readings:
            cards.append(readings_card("Readings", readings))
        sections.append(section(cards))
    return {"title": "Devices", "path": "devices", "icon": "mdi:power-plug", "type": "sections",
            "max_columns": 4, "sections": sections}


def charts():
    hl = "sensor.hydronic_loop_"
    rooms = [("sensor.%s_temperature" % stat, name) for name, stat, _, _ in ROOMS]
    return {"title": "Charts", "path": "charts", "icon": "mdi:chart-line", "type": "sections",
            "max_columns": 2, "sections": [
        section([graph("Rooms, 3 days", rooms + [("sensor.outdoor_temperature", "Outside")], 72)]),
        section([graph("Loop and tank, 3 days", [
            (hl + "in_temperature", "IN"), (hl + "out_temperature", "OUT"),
            (hl + "ubt_temperature", "UBT"), (hl + "lbt_temperature", "LBT")], 72)]),
        section([graph("Power, 3 days", [
            ("sensor.house_power_main", "House"), ("sensor.house_power_chiltrix", "Heat pump"),
            ("sensor.apartment_power_main", "Apartment")], 72)]),
        section([graph("Pressure, 3 days", [
            (hl + "pressure", "Hydronic"), ("sensor.domestic_hot_water_pressure", "DHW")], 72)]),
        section([graph("Heat source, 3 days", [
            ("binary_sensor.control_relays_hpheat", "Heat pump"),
            ("binary_sensor.control_relays_blr", "Boiler"),
            ("sensor.chiller_compressor_speed", "Compressor")], 72)]),
        section([heading("Full history", "mdi:chart-areaspline"),
                 {"type": "button", "name": "Open Grafana", "icon": "mdi:chart-areaspline",
                  "tap_action": {"action": "url", "url_path": GRAFANA},
                  "grid_options": {"columns": 6, "rows": 2}}]),
    ]}


UPDATES = "{% set ups = states.update | selectattr('state', 'eq', 'on') | list %}"
GONE = "{% set gone = states | selectattr('state', 'eq', 'unavailable') | list %}"


def waiting(reg):
    """The Housekeeping items read at this run, as (title, word, page, lines)."""
    house = (reg or {}).get("house") or {}
    return [(title, word, page, house[key]) for title, word, page, key in [
        ("Discovered, waiting to be added or ignored", "discovered",
         "/config/integrations/dashboard", "discovered"),
        ("Integrations not loaded", "not loaded", "/config/integrations/dashboard", "entries"),
        ("Repairs", "repairs", "/config/repairs", "repairs"),
        ("On an address the gateway has not reserved", "unreserved", None, "leases"),
    ] if house.get(key)]


def housekeeping_line(reg):
    """Home's one line: the counts, and the way to the list."""
    counted = "".join("%d %s, " % (len(lines), word) for _, word, _, lines in waiting(reg))
    return {"type": "markdown", "grid_options": {"columns": "full"}, "content": UPDATES + GONE + (
        "[Housekeeping](/%s/alerts): %s{{ ups | count }} updates, "
        "{{ gone | count }} unavailable" % (URL_PATH, counted))}


def housekeeping_cards(reg):
    read = "".join("**[%s](%s)**\n%s\n\n" % (title, page, "".join("- %s\n" % l for l in lines))
                   if page else
                   "**%s**\n%s\n\n" % (title, "".join("- %s\n" % l for l in lines))
                   for title, _, page, lines in waiting(reg))
    live = UPDATES + GONE + (
        "**[Updates](/config/updates)**\n"
        "{% for u in ups %}- {{ u.name }}: {{ u.attributes.installed_version }} to "
        "{{ u.attributes.latest_version }}\n{% else %}- none\n{% endfor %}\n"
        "**[Unavailable entities](/config/entities)**\n"
        "{% for e in gone %}- {{ e.name }} (`{{ e.entity_id }}`)\n"
        "{% else %}- none\n{% endfor %}")
    cards = [heading("Housekeeping", "mdi:broom")]
    if read:
        cards.append({"type": "markdown", "grid_options": {"columns": "full"},
                      "content": read.rstrip()})
    cards.append({"type": "markdown", "grid_options": {"columns": "full"}, "content": live})
    return cards


def alerts(reg=None):
    every = ["binary_sensor.pivac_alerts_%s" % a for a in ALERTS]
    return {"title": "Alerts", "path": "alerts", "icon": "mdi:bell", "type": "sections",
            "max_columns": 3, "sections": [
        section([heading("Firing", "mdi:bell-alert"), alerts_card()]),
        section([heading("Every rule", "mdi:format-list-checks"),
                 {"type": "entities", "state_color": True, "grid_options": {"columns": "full"},
                  "entities": [{"entity": e, "secondary_info": "last-changed"} for e in every]}]),
        section([heading("Sources", "mdi:lan-connect"),
                 tile("sensor.pivac_redlink_consecutive_errors", "RedLink errors"),
                 tile("sensor.pivac_redlink_last_error", "RedLink last error"),
                 tile("sensor.boiler_reader_decodemargin", "Boiler reader margin"),
                 tile("sensor.chiller_registers_read", "Chiller registers")]),
        section(housekeeping_cards(reg)),
    ]}


def build(reg=None):
    return {"views": [home(reg), rooms(reg), plant(), energy(), water(), devices(reg), charts(),
                      alerts(reg)]}


def registries(ws, counter):
    """The entity registry and each device's area, for the generated views,
    and what waits on a person, for Housekeeping."""
    devices_ = _call(ws, counter, {"type": "config/device_registry/list"})
    return {"areas": _call(ws, counter, {"type": "config/area_registry/list"}),
            "entities": _call(ws, counter, {"type": "config/entity_registry/list"}),
            "device_area": {d["id"]: d.get("area_id") for d in devices_},
            "house": house(ws, counter, devices_)}


def house(ws, counter, devices_):
    """Housekeeping's lists, each sorted so an unchanged house gives an
    unchanged dashboard."""
    entries = _call(ws, counter, {"type": "config_entries/get"})
    manifests = _call(ws, counter, {"type": "manifest/list"})
    names = {m["domain"]: m["name"] for m in manifests}
    local = {m["domain"] for m in manifests if (m.get("iot_class") or "").startswith("local")}
    flows = _call(ws, counter, {"type": "config_entries/flow/progress"})
    issues = _call(ws, counter, {"type": "repairs/list_issues"})["issues"]
    return {
        "discovered": sorted(discovered(flows, names)),
        "entries": sorted(not_loaded(entries, names)),
        "repairs": sorted("%s: %s" % (names.get(i["domain"], i["domain"]), i["issue_id"])
                          for i in issues if not i.get("ignored")),
        "leases": sorted(unreserved(devices_, entries, local, unifi_clients())),
    }


def discovered(flows, names):
    out = []
    for flow in flows:
        context = flow.get("context", {})
        if context.get("source") in OWN_FLOWS:
            continue
        what = (context.get("title_placeholders") or {}).get("name", "")
        name = names.get(flow["handler"], flow["handler"])
        if context.get("source") == "reauth":
            out.append("%s%s needs its sign-in again" % (name, ": " + what if what else ""))
        else:
            out.append("%s%s" % (name, ": " + what if what else ""))
    return out


def not_loaded(entries, names):
    return ["%s (%s): %s%s" % (e["title"], names.get(e["domain"], e["domain"]),
                               e["state"].replace("_", " "),
                               ", " + e["reason"] if e.get("reason") else "")
            for e in entries
            if e["state"] != "loaded" and not e.get("disabled_by") and e.get("source") != "ignore"]


def unreserved(devices_, entries, local, clients):
    """Devices an integration reaches on the LAN whose address is a plain
    lease: a new lease can leave the integration holding a dead address."""
    domain = {e["entry_id"]: e["domain"] for e in entries}
    out = []
    for dev in devices_:
        if dev.get("disabled_by"):
            continue
        if not any(domain.get(c) in local for c in dev.get("config_entries", [])):
            continue
        for kind, mac in dev.get("connections", []):
            client = clients.get(mac.lower()) if kind == "mac" else None
            if client and not client.get("use_fixedip"):
                out.append("%s at %s" % (dev.get("name_by_user") or dev.get("name"),
                                         client.get("ip", "no address")))
    return out


def unifi_clients():
    """The gateway's connected clients by MAC, or none where this machine has
    no key for it or it does not answer."""
    try:
        with open(UNIFI_KEY_FILE) as fh:
            key = fh.read().strip()
    except OSError:
        return {}
    context = ssl.create_default_context()   # the gateway's certificate is self-signed
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request("https://%s/proxy/network/api/s/default/stat/sta" % UNIFI,
                                 headers={"X-API-KEY": key})
    try:
        with urllib.request.urlopen(req, timeout=15, context=context) as resp:
            return {c["mac"].lower(): c for c in json.loads(resp.read().decode("utf-8"))["data"]}
    except (OSError, ValueError, KeyError) as exc:
        print("UniFi gateway not read, address check left out: %s" % exc, file=sys.stderr)
        return {}


def _flow(path, body):
    with open(TOKEN_FILE) as fh:
        token = fh.read().strip()
    req = urllib.request.Request(
        "http://%s/api/config/config_entries/flow%s" % (HOST, path),
        data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"Authorization": "Bearer %s" % token, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def ensure_fan_helpers(ws, counter, reg):
    """Make the speed helper of each fan that has none.  One that exists is
    left alone, so a change to `fan_helper` reaches it only after it is
    deleted in Home Assistant."""
    states = {s["entity_id"]: s for s in _call(ws, counter, {"type": "get_states"})}
    for area in fans(reg).values():
        for fan, name, helper in area:
            if helper in states or fan not in states:
                continue
            step = states[fan]["attributes"].get("percentage_step") or 100
            flow = _flow("", {"handler": "template"})
            _flow("/" + flow["flow_id"], {"next_step_id": "number"})
            done = _flow("/" + flow["flow_id"], fan_helper(fan, name, round(100 / step)))
            if done.get("type") != "create_entry":
                raise RuntimeError("helper %s not made: %s" % (helper, done))
            print("made helper %s for %s" % (helper, fan))


def entities(config):
    """Every entity id a config refers to."""
    found = set()

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "entity" and isinstance(value, str):
                    found.add(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(config)
    return found


def _call(ws, counter, message):
    counter[0] += 1
    ws.send(json.dumps(dict(message, id=counter[0])))
    while True:
        reply = json.loads(ws.recv())
        if reply.get("id") == counter[0] and reply.get("type") == "result":
            if not reply.get("success"):
                raise RuntimeError("%s: %s" % (message["type"], reply.get("error")))
            return reply.get("result")


def connect():
    import websocket
    ws = websocket.create_connection("ws://%s/api/websocket" % HOST, timeout=30)
    ws.recv()
    with open(TOKEN_FILE) as fh:
        ws.send(json.dumps({"type": "auth", "access_token": fh.read().strip()}))
    if json.loads(ws.recv()).get("type") != "auth_ok":
        raise RuntimeError("Home Assistant refused the token")
    return ws, [0]


def push(ws, counter, config):
    known = {s["entity_id"] for s in _call(ws, counter, {"type": "get_states"})}
    missing = sorted(entities(config) - known)
    if missing:
        print("Not in Home Assistant (their cards will show an error):", file=sys.stderr)
        for entity in missing:
            print("  " + entity, file=sys.stderr)
    boards = _call(ws, counter, {"type": "lovelace/dashboards/list"})
    if not any(b["url_path"] == URL_PATH for b in boards):
        _call(ws, counter, {"type": "lovelace/dashboards/create", "url_path": URL_PATH,
                            "title": TITLE, "icon": "mdi:home-thermometer",
                            "show_in_sidebar": True, "require_admin": False, "mode": "storage"})
        print("created dashboard %s" % URL_PATH)
    else:
        # A save makes every open copy of the dashboard reload, so an unchanged
        # dashboard is left alone; the hourly run then disturbs nothing.
        try:
            current = _call(ws, counter, {"type": "lovelace/config", "url_path": URL_PATH,
                                          "force": True})
        except RuntimeError:
            current = None
        if current == config:
            print("unchanged")
            return
    _call(ws, counter, {"type": "lovelace/config/save", "url_path": URL_PATH, "config": config})
    print("saved %d views to http://%s/%s" % (len(config["views"]), HOST, URL_PATH))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--push", action="store_true", help="save the dashboard to Home Assistant")
    parser.add_argument("--tiles", action="store_true",
                        help="print the built-in-card views in place of the drawn ones")
    args = parser.parse_args()
    if args.tiles:
        ws, counter = connect()
        json.dump(build(registries(ws, counter)), sys.stdout, indent=1)
        print()
        return
    views = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ha-dashboard-views.py")
    spec = importlib.util.spec_from_file_location("ha_dashboard_views", views)
    drawn = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(drawn)
    drawn.main()


if __name__ == "__main__":
    main()
