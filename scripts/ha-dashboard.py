#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""Build the pivac dashboard in Home Assistant.

The dashboard of docs/home-assistant-dashboard-design.md, written as code so it
can be rebuilt after a change here or a loss there.  It uses built-in cards
only and the entities `pivac-ha-mqtt` and the AirMaster integration create.

    ha-dashboard.py            print the dashboard's JSON
    ha-dashboard.py --push     create the dashboard if it is absent, then save it

The Rooms and Devices views are read from Home Assistant's registries on each
run: Rooms holds everything placed in each area, Devices what is in no area.
A device added in Home Assistant therefore appears at the next push.

`--push` replaces the whole dashboard, so an edit made in Home Assistant's own
editor is lost at the next push: change this file instead.  It talks to the
WebSocket API with the token in ~/.config/homeassistant/claude-agent.key and
needs `websocket-client`.
"""
import argparse
import json
import os
import sys

HOST = os.environ.get("HA_HOST", "10.0.0.141")
TOKEN_FILE = os.path.expanduser("~/.config/homeassistant/claude-agent.key")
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
# Ceiling fans, by the thermostat stem of the room each is in: a tile under that room on Home.
# The entity is a template number helper in Home Assistant that reads and sets the fan's
# speed in the fan's own steps, 0 (off) to 7; docs/home-assistant-dashboard-design.md has it.
FANS = {"great_room_thermostat": "number.great_room_fan_speed"}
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
               "marketplace", "met", "shopping_list")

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
    ]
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
                       + ([fan_tile("%s fan" % n, FANS[t])] if t in FANS else [])]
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


def alerts():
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
    ]}


def build(reg=None):
    return {"views": [home(reg), rooms(reg), plant(), energy(), water(), devices(reg), charts(),
                      alerts()]}


def registries(ws, counter):
    """The entity registry and each device's area, for the generated views."""
    devices_ = _call(ws, counter, {"type": "config/device_registry/list"})
    return {"areas": _call(ws, counter, {"type": "config/area_registry/list"}),
            "entities": _call(ws, counter, {"type": "config/entity_registry/list"}),
            "device_area": {d["id"]: d.get("area_id") for d in devices_}}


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
    args = parser.parse_args()
    ws, counter = connect()
    config = build(registries(ws, counter))
    if args.push:
        push(ws, counter, config)
    else:
        json.dump(config, sys.stdout, indent=1)
        print()


if __name__ == "__main__":
    main()
