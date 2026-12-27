#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""Build a trial of the Home view in Home Assistant, beside Lookout.

A second dashboard, "Lookout trial" at /pivac-trial, holding one view: Lookout's
Home with its Rooms and Plant blocks redrawn on two custom cards, so the two can
be compared on the same iPad.  The other blocks and the view buttons are
Lookout's own, and the buttons open Lookout's views.

    ha-dashboard-trial.py            print the dashboard's JSON
    ha-dashboard-trial.py --push     create the dashboard if it is absent, then save it

It needs `button-card` and `mini-graph-card`, installed from Home Assistant's
Marketplace, and `--push` stops when either is missing.  No scheduled job runs
it.  Everything else is as for ha-dashboard.py, which it loads.
"""
import argparse
import importlib.util
import json
import os
import sys

_spec = importlib.util.spec_from_file_location(
    "ha_dashboard", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ha-dashboard.py"))
lookout = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lookout)

URL_PATH = "pivac-trial"
TITLE = "Lookout trial"
CARDS = ("button-card", "mini-graph-card")

ORANGE = "var(--orange-color, #ff9800)"
BLUE = "var(--blue-color, #2196f3)"
AMBER = "var(--amber-color, #ffc107)"
RED = "var(--red-color, #f44336)"
GREEN = "var(--green-color, #4caf50)"
DIM = "var(--disabled-color, #bdbdbd)"

# The upper tank under this, °F, outside a defrost is the balance-point rule's limit
# (.claude/rules/chiltrix.md), so its line turns amber there.
UBT_LOW = 105
# Loop pressure, psi: the tank's precharge is about 18, the cold fill 20 and the relief
# valve 30 (docs/hydronic-pressure-reset-checklist.md).  The 15 and 28 are margins.
PRESSURE = [(0, RED), (15, AMBER), (18, GREEN), (28, AMBER), (30, RED)]


def room_card(name, stem):
    """Name, what the thermostat is doing, and the temperature large.  The left
    edge is orange while the room calls for heat and blue for cooling."""
    edge = ("[[[ const a = entity.attributes.hvac_action; return a === 'heating' ? '%s' : "
            "a === 'cooling' ? '%s' : 'transparent'; ]]]" % (ORANGE, BLUE))
    return {
        "type": "custom:button-card", "section_mode": True,
        "entity": "climate.%s" % stem, "name": name,
        "show_icon": False, "show_state": False, "show_label": True,
        "label": ("[[[ const a = entity.attributes; const set = a.temperature == null ? '' : "
                  "'Set ' + Math.round(a.temperature) + '°'; const act = a.hvac_action || "
                  "entity.state; return [set, act].filter(Boolean).join(' · '); ]]]"),
        "custom_fields": {"temp": (
            "[[[ const t = entity.attributes.current_temperature; "
            "return t == null ? '–' : Math.round(t) + '°'; ]]]")},
        "tap_action": {"action": "more-info"},
        "styles": {
            "card": [{"padding": "8px 12px"}, {"border-left": "6px solid"},
                     {"border-left-color": edge}],
            "grid": [{"grid-template-areas": '"n temp" "l temp"'},
                     {"grid-template-columns": "1fr min-content"},
                     {"grid-template-rows": "1fr 1fr"}],
            "name": [{"justify-self": "start"}, {"align-self": "end"}, {"font-size": "17px"},
                     {"font-weight": "500"}],
            "label": [{"justify-self": "start"}, {"align-self": "start"}, {"font-size": "13px"},
                      {"color": "var(--secondary-text-color)"}],
            "custom_fields": {"temp": [{"font-size": "40px"}, {"font-weight": "300"},
                                       {"line-height": "1"}, {"align-self": "center"},
                                       {"color": edge.replace("'transparent'",
                                                              "'var(--primary-text-color)'")}]},
        },
        "grid_options": {"columns": 7, "rows": 2},
    }


def trend(entity, name=None, columns=5, rows=2, hours=24, thresholds=None, **extra):
    """A line of the last day.  With a name it also shows the value."""
    card = {
        "type": "custom:mini-graph-card", "entities": [entity], "hours_to_show": hours,
        "points_per_hour": 4, "line_width": 3, "height": 60, "animate": False,
        "show": {"name": bool(name), "icon": False, "state": bool(name), "labels": False,
                 "legend": False, "fill": "fade", "points": False},
        "grid_options": {"columns": columns, "rows": rows},
    }
    if name:
        card.update({"name": name, "font_size": 85, "font_size_header": 13, "decimals": 0,
                     "align_state": "left"})
    if thresholds:
        card.update({"color_thresholds": [{"value": v, "color": c} for v, c in thresholds],
                     "color_thresholds_transition": "hard"})
    card.update(extra)
    return card


def fan_cards(name, fan, steps):
    """The fan as on its own face: the speed as a number and a bar per step,
    lit up to the speed.  A bar sets its speed; the number's tile turns the fan
    off or on."""
    speed = ("(entity.state === 'on' ? Math.round((entity.attributes.percentage || 0) * %d / 100)"
             " : 0)" % steps)
    cards = [{
        "type": "custom:button-card", "section_mode": True, "entity": fan, "name": name,
        "icon": "mdi:ceiling-fan", "show_state": False, "show_label": True,
        "label": "[[[ return %s === 0 ? 'Off' : 'Speed ' + %s + ' of %d'; ]]]"
                 % (speed, speed, steps),
        "rotate": "[[[ return entity.state === 'on'; ]]]",
        "tap_action": {"action": "toggle"}, "hold_action": {"action": "more-info"},
        "layout": "icon_name_state2nd",
        "styles": {
            "card": [{"padding": "8px 12px"}],
            "icon": [{"width": "30px"},
                     {"color": "[[[ return entity.state === 'on' ? '%s' : '%s'; ]]]"
                               % (BLUE, DIM)}],
            "name": [{"justify-self": "start"}, {"font-size": "15px"}, {"font-weight": "500"}],
            "label": [{"justify-self": "start"}, {"font-size": "13px"},
                      {"color": "var(--secondary-text-color)"}],
        },
        "grid_options": {"columns": 12 - steps, "rows": 1},
    }]
    for n in range(1, steps + 1):
        lit = "[[[ return %s >= %d ? '%s' : '%s'; ]]]" % (speed, n, BLUE, DIM)
        height = 30 + round(70 * n / steps)
        cards.append({
            "type": "custom:button-card", "section_mode": True, "entity": fan,
            "show_icon": False, "show_name": False, "show_state": False,
            "tap_action": {"action": "perform-action", "perform_action": "fan.set_percentage",
                           "target": {"entity_id": fan},
                           # Rounded down: Home Assistant rounds a percentage up to a step.
                           "data": {"percentage": n * 100 // steps}},
            "hold_action": {"action": "more-info"},
            "styles": {"card": [
                {"padding": "0"}, {"border": "none"}, {"box-shadow": "none"},
                {"background": "none"}, {"position": "relative"}],
                "custom_fields": {"bar": [
                    {"position": "absolute"}, {"left": "15%"}, {"right": "15%"}, {"bottom": "8%"},
                    {"height": "%d%%" % round(height * 0.84)}, {"border-radius": "4px"},
                    {"background-color": lit}]}},
            "custom_fields": {"bar": "&nbsp;"},
            "grid_options": {"columns": 1, "rows": 1},
        })
    return cards


def room_fans(reg):
    """The fans Home Assistant places in each room's area, by thermostat stem."""
    found = {}
    stems = {a[0]: a[2] for a in lookout.AREAS}
    for ent in sorted((reg or {}).get("entities", []), key=lambda e: e["entity_id"]):
        if not ent["entity_id"].startswith("fan.") or ent.get("disabled_by") \
                or ent.get("hidden_by"):
            continue
        area = ent.get("area_id") or reg["device_area"].get(ent.get("device_id"))
        if area in stems:
            found.setdefault(stems[area], []).append(ent["entity_id"])
    return found


def rooms_section(reg, steps):
    fans = room_fans(reg)
    cards = [lookout.heading("Rooms", "mdi:floor-plan", "rooms")]
    for name, stem, _, _ in lookout.ROOMS:
        cards += [room_card(name, stem), trend("sensor.%s_temperature" % stem)]
        for fan in fans.get(stem, []):
            cards += fan_cards("%s fan" % name, fan, steps.get(fan, 7))
    return lookout.section(cards)


def plant_section():
    hl = "sensor.hydronic_loop_"
    tile = lookout.tile
    return lookout.section([
        lookout.heading("Plant", "mdi:pipe", "plant"),
        trend(hl + "in_temperature", "IN", 6), trend(hl + "out_temperature", "OUT", 6),
        trend(hl + "ubt_temperature", "UBT", 6,
              thresholds=[(0, AMBER), (UBT_LOW, "var(--accent-color)")]),
        trend(hl + "lbt_temperature", "LBT", 6),
        {"type": "gauge", "entity": hl + "pressure", "name": "Loop pressure", "min": 0,
         "max": 40, "needle": True,
         "segments": [{"from": v, "color": c} for v, c in PRESSURE],
         "grid_options": {"columns": 6, "rows": 3}},
        trend("sensor.domestic_hot_water_pressure", "DHW pressure", 6, 3),
        tile("sensor.chiller_mode", "Chiller", state_content=["state"]),
        tile("sensor.chiller_compressor_speed", "Compressor", icon="mdi:sine-wave"),
        tile("sensor.boiler_status", "Boiler"),
        tile("sensor.boiler_water_temperature", "Boiler water"),
        lookout.relays(),
    ])


def build(reg=None, steps=None):
    view = lookout.home(reg)
    view["sections"][0] = rooms_section(reg, steps or {})
    view["sections"][1] = plant_section()
    return {"views": [view]}


def fan_steps(ws, counter):
    """Each fan's number of speeds, from the step its percentage moves in."""
    return {s["entity_id"]: round(100 / (s["attributes"].get("percentage_step") or 100))
            for s in lookout._call(ws, counter, {"type": "get_states"})
            if s["entity_id"].startswith("fan.")}


def missing_cards(ws, counter):
    urls = [r["url"] for r in lookout._call(ws, counter, {"type": "lovelace/resources"})]
    return [c for c in CARDS if not any("/%s/" % c in u for u in urls)]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--push", action="store_true", help="save the dashboard to Home Assistant")
    args = parser.parse_args()
    ws, counter = lookout.connect()
    config = build(lookout.registries(ws, counter), fan_steps(ws, counter))
    if not args.push:
        json.dump(config, sys.stdout, indent=1)
        print()
        return
    absent = missing_cards(ws, counter)
    if absent:
        sys.exit("Install from Settings > Marketplace first: %s" % ", ".join(absent))
    # The view's buttons were built on Lookout's path; the save goes to the trial's.
    lookout.URL_PATH, lookout.TITLE = URL_PATH, TITLE
    lookout.push(ws, counter, config)


if __name__ == "__main__":
    main()
