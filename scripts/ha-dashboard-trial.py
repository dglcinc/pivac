#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""Build a trial of the dashboard in Home Assistant, beside Lookout.

A second dashboard, "Lookout trial" at /pivac-trial, so the two can be compared
on the same iPad.  Home, Rooms and Plant are redrawn on two custom cards, each
with the detail that page is for: Home says whether the house is all right,
Rooms draws each room with its air handler, Plant draws each loop.  The lists
Lookout's Rooms view holds are the Details view.  Energy, Water, Devices,
Charts and Alerts are Lookout's own for now.

One dial serves every loop and coil: supply, return and their difference on a
temperature arc.  A fan is the same arc cut into its steps.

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
# Every link Lookout's builders make then stays inside the trial.
lookout.URL_PATH, lookout.TITLE = URL_PATH, TITLE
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


# Every dial is drawn on the same arc: 240 degrees, open at the bottom, in a 100 by 88 box.
_ARC = (
    "const pt = (deg, r) => [50 + r * Math.cos(deg * Math.PI / 180), "
    "50 - r * Math.sin(deg * Math.PI / 180)];"
    "const arc = (f0, f1, r) => { const a0 = 210 - 240 * f0, a1 = 210 - 240 * f1; "
    "const p0 = pt(a0, r), p1 = pt(a1, r); return 'M ' + p0[0].toFixed(2) + ' ' + "
    "p0[1].toFixed(2) + ' A ' + r + ' ' + r + ' 0 ' + (a0 - a1 > 180 ? 1 : 0) + ' 1 ' + "
    "p1[0].toFixed(2) + ' ' + p1[1].toFixed(2); };"
    "const path = (d, color, w, cap) => '<path d=\"' + d + '\" fill=\"none\" stroke=\"' + "
    "color + '\" stroke-width=\"' + w + '\" stroke-linecap=\"' + (cap || 'round') + '\"/>';"
    "const text = (x, y, size, t, anchor, color, weight) => '<text x=\"' + x + '\" y=\"' + y + "
    "'\" font-size=\"' + size + '\" text-anchor=\"' + (anchor || 'middle') + '\" fill=\"' + "
    "(color || 'var(--primary-text-color)') + '\" font-weight=\"' + (weight || 400) + '\">' + "
    "t + '</text>';"
    "const svg = body => '<svg viewBox=\"0 0 100 88\" style=\"width:100%;height:100%;"
    "display:block\">' + body + '</svg>';"
)
TRACK = "var(--divider-color, #e0e0e0)"
SOFT = "var(--secondary-text-color, #727272)"


def dial_card(name, js, columns, rows, **extra):
    """A button-card that holds one dial, the name above it."""
    card = {
        "type": "custom:button-card", "section_mode": True, "name": name,
        "show_icon": False, "show_state": False,
        "custom_fields": {"dial": "[[[ %s ]]]" % js},
        "styles": {
            "card": [{"padding": "6px 8px 4px"}],
            "grid": [{"grid-template-areas": '"n" "dial"'}, {"grid-template-columns": "1fr"},
                     {"grid-template-rows": "min-content 1fr"}],
            "name": [{"font-size": "13px"}, {"font-weight": "500"}, {"justify-self": "start"},
                     {"color": SOFT}],
            "custom_fields": {"dial": [{"min-height": "0"}, {"height": "100%"},
                                       {"width": "100%"}, {"overflow": "hidden"}]},
        },
        "grid_options": {"columns": columns, "rows": rows},
    }
    card.update(extra)
    return card


# The arc's scale, °F, as (heating, cooling); a dial is on the cooling scale while its
# first probe reads more than 2 °F under its second.
WATER = ((80, 140), (35, 75))
AIR = ((60, 130), (45, 85))


def loop_js(hot, cold, flowing, labels, scales):
    """One loop or coil: the arc is a temperature scale, the lit span runs
    from the cooler side to the warmer, and the difference is the number in
    the middle.  Orange is heat delivered (the first entity is the warmer),
    blue is cooling, grey is no flow, when the two probes say nothing about
    the loop."""
    return _ARC + (
        "const num = id => { const s = states[id]; const v = s ? parseFloat(s.state) : NaN; "
        "return isNaN(v) ? null : v; };"
        "const a = num('%(hot)s'), b = num('%(cold)s');"
        "const f = states['%(flowing)s']; const on = !!f && f.state === 'on';"
        "const sc = a != null && b != null && a < b - 2 ? [%(clo)d, %(chi)d] : [%(lo)d, %(hi)d];"
        "const frac = t => Math.min(1, Math.max(0, (t - sc[0]) / (sc[1] - sc[0])));"
        "let body = path(arc(0, 1, 40), '%(track)s', 7);"
        "const deg = t => t == null ? '–' : Math.round(t) + '°';"
        "if (a != null && b != null) {"
        " const color = !on ? '%(dim)s' : a >= b ? '%(orange)s' : '%(blue)s';"
        " const f0 = frac(Math.min(a, b)), f1 = Math.max(frac(Math.max(a, b)), f0 + 0.004);"
        " body += path(arc(f0, f1, 40), color, 7);"
        " body += text(50, 51, 22, on ? Math.abs(a - b).toFixed(1) + '°' : 'idle', 'middle', "
        "on ? color : '%(soft)s', 500);"
        " body += text(50, 61, 7, on ? 'ΔT' : '', 'middle', '%(soft)s');"
        "} else { body += text(50, 53, 14, 'no reading', 'middle', '%(soft)s'); }"
        "body += text(31, 79, 11, deg(a), 'middle', null, 500) + "
        "text(69, 79, 11, deg(b), 'middle', null, 500) + "
        "text(31, 87, 6.5, '%(l0)s', 'middle', '%(soft)s') + "
        "text(69, 87, 6.5, '%(l1)s', 'middle', '%(soft)s') + "
        "text(7, 80, 6, sc[0], 'middle', '%(soft)s') + text(93, 80, 6, sc[1], 'middle', '%(soft)s');"
        "return svg(body);"
    ) % {"hot": hot, "cold": cold, "flowing": flowing, "lo": scales[0][0], "hi": scales[0][1],
         "clo": scales[1][0], "chi": scales[1][1],
         "track": TRACK, "dim": DIM, "orange": ORANGE, "blue": BLUE, "soft": SOFT,
         "l0": labels[0], "l1": labels[1]}


def loop_dial(name, hot, cold, flowing, labels=("Supply", "Return"), scales=WATER,
              columns=6, rows=3):
    return dial_card(name, loop_js(hot, cold, flowing, labels, scales), columns, rows,
                     triggers_update=[hot, cold, flowing],
                     tap_action={"action": "more-info", "entity": hot})


def fan_js(fan, steps):
    """A segment per step, lit up to the speed, and the speed in the middle."""
    return _ARC + (
        "const s = states['%(fan)s'];"
        "const on = !!s && s.state === 'on';"
        "const speed = on ? Math.round((s.attributes.percentage || 0) * %(steps)d / 100) : 0;"
        "let body = '';"
        "for (let n = 1; n <= %(steps)d; n++) {"
        " body += path(arc((n - 1 + 0.07) / %(steps)d, (n - 0.07) / %(steps)d, 39), "
        "n <= speed ? '%(blue)s' : '%(track)s', 9, 'butt'); }"
        "body += text(50, 60, 34, !s || s.state === 'unavailable' ? '–' : speed, 'middle', "
        "speed ? 'var(--primary-text-color)' : '%(soft)s', 500);"
        "body += text(50, 74, 8, speed ? 'of %(steps)d' : 'off', 'middle', '%(soft)s');"
        "return svg(body);"
    ) % {"fan": fan, "steps": steps, "blue": BLUE, "track": TRACK, "soft": SOFT}


def fan_cards(name, fan, steps):
    """The dial between a slower and a faster button.  Slower from 1 turns the
    fan off; the dial itself opens the fan's own dialog."""
    speed = ("(entity.state === 'on' ? Math.round((entity.attributes.percentage || 0) * %d / 100)"
             " : 0)" % steps)

    def step(icon, change):
        # Rounded down: Home Assistant rounds a percentage up to a step.
        return {
            "type": "custom:button-card", "section_mode": True, "entity": fan, "icon": icon,
            "show_name": False, "show_state": False,
            "tap_action": {"action": "perform-action", "perform_action": "fan.set_percentage",
                           "target": {"entity_id": fan},
                           "data": {"percentage": "[[[ return Math.floor(Math.min(%d, Math.max(0, "
                                                  "%s %s)) * 100 / %d); ]]]"
                                                  % (steps, speed, change, steps)}},
            "styles": {"icon": [{"width": "32px"}, {"color": "var(--primary-text-color)"}]},
            "grid_options": {"columns": 3, "rows": 3},
        }
    return [step("mdi:minus", "- 1"),
            dial_card(name, fan_js(fan, steps), 6, 3, entity=fan, triggers_update=[fan],
                      tap_action={"action": "more-info"}),
            step("mdi:plus", "+ 1")]


# A room's line is drawn on at least this span, °F.  The thermostats report whole degrees,
# so a room that held its setpoint all day has no range of its own to scale to.
ROOM_SPAN = (66, 78)


def zone_card(name, stem, rows=2, height=70):
    """A room: its name, what the thermostat is doing, the temperature large,
    and the last day along the bottom, with the heat setpoint as a thin grey
    line under it.  The left edge and the temperature are orange while the
    room calls for heat and blue for cooling."""
    action = ("[[[ const a = entity.attributes.hvac_action; return a === 'heating' ? '%s' : "
              "a === 'cooling' ? '%s' : '%%s'; ]]]" % (ORANGE, BLUE))
    return {
        "type": "custom:button-card", "section_mode": True,
        "entity": "climate.%s" % stem, "name": name,
        "show_icon": False, "show_state": False, "show_label": True,
        "label": ("[[[ const a = entity.attributes; const set = a.temperature == null ? '' : "
                  "'Set ' + Math.round(a.temperature) + '°'; const act = a.hvac_action || "
                  "entity.state; return [set, act].filter(Boolean).join(' · '); ]]]"),
        "custom_fields": {
            "temp": ("[[[ const t = entity.attributes.current_temperature; "
                     "return t == null ? '–' : Math.round(t) + '°'; ]]]"),
            "graph": {"card": {
                "type": "custom:mini-graph-card",
                "entities": [
                    {"entity": "sensor.%s_heat_setpoint" % stem, "color": DIM, "line_width": 2,
                     "show_fill": False, "smoothing": False},
                    {"entity": "sensor.%s_temperature" % stem, "color": "var(--accent-color)",
                     "smoothing": False}],
                "hours_to_show": 24, "points_per_hour": 4, "line_width": 4, "height": height,
                "lower_bound": "~%d" % ROOM_SPAN[0], "upper_bound": "~%d" % ROOM_SPAN[1],
                "animate": False,
                "show": {"name": False, "icon": False, "state": False, "labels": False,
                         "legend": False, "fill": "fade", "points": False}}},
        },
        "tap_action": {"action": "more-info"},
        "styles": {
            "card": [{"padding": "8px 0 0 0"}, {"border-left": "6px solid"},
                     {"border-left-color": action % "transparent"}, {"overflow": "hidden"}],
            "grid": [{"grid-template-areas": '"n temp" "l temp" "graph graph"'},
                     {"grid-template-columns": "1fr min-content"},
                     {"grid-template-rows": "min-content min-content 1fr"}],
            "name": [{"justify-self": "start"}, {"padding-left": "12px"}, {"font-size": "17px"},
                     {"font-weight": "500"}],
            "label": [{"justify-self": "start"}, {"padding-left": "12px"}, {"font-size": "13px"},
                      {"color": SOFT}],
            "custom_fields": {
                "temp": [{"font-size": "40px"}, {"font-weight": "300"}, {"line-height": "1"},
                         {"align-self": "center"}, {"padding-right": "14px"},
                         {"color": action % "var(--primary-text-color)"}],
                # The line sits on the tile itself: the inner card loses its own frame.
                "graph": [{"align-self": "end"}, {"width": "100%"},
                          {"--ha-card-border-width": "0"}, {"--ha-card-box-shadow": "none"},
                          {"--ha-card-background": "transparent"},
                          {"--card-background-color": "transparent"}],
            },
        },
        "grid_options": {"columns": 12, "rows": rows},
    }


def trend(entity, name, columns=6, rows=2, hours=24, thresholds=None):
    """The value over a line of the last day."""
    card = {
        "type": "custom:mini-graph-card", "entities": [entity], "hours_to_show": hours,
        "points_per_hour": 4, "line_width": 2, "height": 60, "animate": False,
        "name": name, "font_size": 85, "font_size_header": 13, "decimals": 0,
        "align_state": "left",
        "show": {"name": True, "icon": False, "state": True, "labels": False,
                 "legend": False, "fill": "fade", "points": False},
        "grid_options": {"columns": columns, "rows": rows},
    }
    if thresholds:
        card.update({"color_thresholds": [{"value": v, "color": c} for v, c in thresholds],
                     "color_thresholds_transition": "hard"})
    return card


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


def air_handler_dials(unit, coil):
    """A room's air handler as two dials on one pattern: the coil's water and
    the air across it."""
    return [
        loop_dial("Coil water", "sensor.%s_coil_water_supply" % unit,
                  "sensor.%s_coil_water_return" % unit,
                  "binary_sensor.air_handler_coils_%s_water_flowing" % coil),
        loop_dial("Air", "sensor.%s_supply_air" % unit, "sensor.%s_return_air" % unit,
                  "binary_sensor.air_handler_coils_%s_air_flowing" % coil, scales=AIR),
    ]


def rooms_section(reg, steps):
    """Home's block: a tile per room, and a room's fan under it."""
    fans = room_fans(reg)
    cards = [lookout.heading("Rooms", "mdi:floor-plan", "rooms")]
    for name, stem, _, _ in lookout.ROOMS:
        cards.append(zone_card(name, stem))
        for fan in fans.get(stem, []):
            cards += fan_cards("%s fan" % name, fan, steps.get(fan, 7))
    return lookout.section(cards)


HL = "sensor.hydronic_loop_"
FLOW = "binary_sensor.hydronic_loop_%s_flowing"


def primary_dial():
    return loop_dial("Primary loop", HL + "in_temperature", HL + "out_temperature",
                     FLOW % "primary_loop", ("IN", "OUT"))


def chiller_dial():
    return loop_dial("Chiller", "sensor.chiller_outlet_temperature",
                     "sensor.chiller_inlet_temperature", "binary_sensor.control_relays_hpcall",
                     ("Out", "In"))


def pressure_gauge():
    return {"type": "gauge", "entity": HL + "pressure", "name": "Loop pressure", "min": 0,
            "max": 40, "needle": True,
            "segments": [{"from": v, "color": c} for v, c in PRESSURE],
            "grid_options": {"columns": 6, "rows": 3}}


def tanks():
    return [trend(HL + "ubt_temperature", "UBT",
                  thresholds=[(0, AMBER), (UBT_LOW, "var(--accent-color)")]),
            trend(HL + "lbt_temperature", "LBT")]


def tank_and_pressure():
    return tanks() + [pressure_gauge(),
                      trend("sensor.domestic_hot_water_pressure", "DHW pressure", rows=3)]


def plant_section():
    """Home's block: the two dials that say whether heat is moving, the tank,
    the pressures and the heat source.  The Plant view has the rest."""
    tile = lookout.tile
    return lookout.section(
        [lookout.heading("Plant", "mdi:pipe", "plant"), primary_dial(), chiller_dial()]
        + tank_and_pressure()
        + [tile("sensor.chiller_mode", "Chiller", state_content=["state"]),
           tile("sensor.boiler_status", "Boiler"),
           lookout.relays()])


def plant():
    """The Plant view: a dial for each loop and the chiller, and Lookout's
    tiles for what a dial does not hold."""
    tile, heading, section = lookout.tile, lookout.heading, lookout.section
    view = lookout.plant()
    _, _, chiller, boiler, relays, graph = view["sections"]
    inside = ("sensor.chiller_inlet_temperature", "sensor.chiller_outlet_temperature",
              "sensor.chiller_water_dt")
    chiller["cards"] = (chiller["cards"][:1] + [chiller_dial()]
                        + [c for c in chiller["cards"][1:] if c.get("entity") not in inside])
    view["sections"] = [
        # Cards of one height share a row, so the grid stays even.
        section([heading("Primary loop and tank", "mdi:pipe"), primary_dial(), pressure_gauge()]
                + tanks()
                + [trend("sensor.domestic_hot_water_pressure", "DHW pressure"),
                   tile("binary_sensor.hydronic_loop_primary_loop_flowing", "Primary pump")]),
        section([heading("Zone loops", "mdi:pipe-valve"),
                 loop_dial("Loop A", HL + "loop_a_supply_temperature",
                           HL + "loop_a_return_temperature", FLOW % "loop_a"),
                 loop_dial("Loop B", HL + "loop_b_supply_temperature",
                           HL + "loop_b_return_temperature", FLOW % "loop_b"),
                 tile("binary_sensor.hydronic_loop_loop_a_flowing", "A pump"),
                 tile("binary_sensor.hydronic_loop_loop_b_flowing", "B pump")]),
        chiller, boiler, relays, graph,
    ]
    return view


def home(reg=None, steps=None):
    view = lookout.home(reg)
    view["sections"][0] = rooms_section(reg, steps or {})
    view["sections"][1] = plant_section()
    view["sections"][-1] = lookout.section(view_buttons(), span=4)
    return view


def rooms(reg=None, steps=None):
    """A section per room, drawn: the room's tile, its fan, and its air
    handler's two dials with the airflow and the blower under them."""
    fans = room_fans(reg)
    sections = []
    for name, stem, unit, coil in lookout.ROOMS:
        cards = [lookout.heading(name, "mdi:floor-plan"), zone_card(name, stem, 3, 110)]
        for fan in fans.get(stem, []):
            cards += fan_cards("%s fan" % name, fan, steps.get(fan, 7) if steps else 7)
        cards += air_handler_dials(unit, coil)
        cards += [lookout.tile("sensor.%s_airflow" % unit, "Airflow", icon="mdi:weather-windy"),
                  lookout.tile("sensor.%s_humidity" % stem, "Humidity")]
        sections.append(lookout.section(cards))
    return {"title": "Rooms", "path": "rooms", "icon": "mdi:floor-plan", "type": "sections",
            "max_columns": 4, "sections": sections}


def details(reg=None):
    """Every reading and control of every area, as lists: Lookout's Rooms view."""
    view = lookout.rooms(reg)
    view.update({"title": "Details", "path": "details", "icon": "mdi:format-list-bulleted"})
    return view


def view_buttons():
    views = [("Rooms", "rooms", "mdi:floor-plan"), ("Plant", "plant", "mdi:pipe"),
             ("Energy", "energy", "mdi:lightning-bolt"), ("Water", "water", "mdi:water"),
             ("Devices", "devices", "mdi:power-plug"), ("Charts", "charts", "mdi:chart-line"),
             ("Alerts", "alerts", "mdi:bell"), ("Details", "details", "mdi:format-list-bulleted")]
    return [{"type": "button", "name": n, "icon": i, "tap_action": lookout.nav(v),
             "show_state": False, "grid_options": {"columns": 3, "rows": 2}} for n, v, i in views]


def build(reg=None, steps=None):
    """Home, Rooms and Plant are drawn here; Details is Lookout's Rooms view;
    Energy, Water, Devices, Charts and Alerts are Lookout's, unchanged."""
    return {"views": [home(reg, steps), rooms(reg, steps), plant(), lookout.energy(),
                      lookout.water(), lookout.devices(reg), lookout.charts(),
                      lookout.alerts(), details(reg)]}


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
    lookout.push(ws, counter, config)


if __name__ == "__main__":
    main()
