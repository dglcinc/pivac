#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""Lookout's views, drawn on two custom cards.

ha-dashboard.py holds the connection to Home Assistant, the registries, the
tile builders and Housekeeping, and runs this file's main().  Each view has
the detail its page is for: Home says whether the house is all right, Rooms
draws each room with its air handler, Plant draws each loop, Devices is
grouped by what each thing is, Energy ranks each panel's circuits by what they
draw, Water shows use by hour and by day, Charts pairs the last day with the
last 30 for each subject, and Alerts says what is firing and lists every rule
by what it watches.  Details holds every reading and control as lists.

One dial serves every loop and coil: supply, return and their difference on a
temperature arc.  A fan is the same arc cut into its steps.

It needs `button-card` and `mini-graph-card`, installed from Home Assistant's
Marketplace, and `--push` stops when either is missing.
"""
import argparse
import importlib.util
import json
import os
import re
import sys

_spec = importlib.util.spec_from_file_location(
    "ha_dashboard", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ha-dashboard.py"))
lookout = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lookout)

URL_PATH, TITLE = lookout.URL_PATH, lookout.TITLE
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
            dial_card(name, fan_js(fan, steps), 6, 3, entity=fan,
                      tap_action={"action": "more-info"}),
            step("mdi:plus", "+ 1")]


# A room's line is drawn on at least this span, °F.  The thermostats report whole degrees,
# so a room that held its setpoint all day has no range of its own to scale to.


# A thermostat's equipment states in the order the room tile stacks them: the graph's
# height is the state's place in this list.
CALLS = ("off", "fan", "heat", "cool")


def zone_card(name, stem, rows=2, height=70):
    """A room: its name, what the thermostat is doing, the temperature large,
    and the last day's calls along the bottom: a block wherever the room
    called, orange for heat, blue for cooling and a low grey one for the fan
    alone.  The thermostats report whole degrees and hold their setpoint, so
    the temperature's own line is flat; the calls are what changes.  The left
    edge and the temperature are orange while the room calls for heat and
    blue for cooling."""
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
                "entities": [{"entity": "sensor.%s_state" % stem, "smoothing": False,
                              "aggregate_func": "max"}],
                "state_map": [{"value": v} for v in CALLS],
                "color_thresholds": [{"value": 3, "color": "#2196f3"},
                                     {"value": 2, "color": "#ff9800"},
                                     {"value": 0, "color": "#9e9e9e"}],
                "color_thresholds_transition": "hard",
                "hours_to_show": 24, "points_per_hour": 6, "line_width": 1, "height": height,
                "lower_bound": 0, "upper_bound": len(CALLS) - 1,
                "animate": False,
                "show": {"name": False, "icon": False, "state": False, "labels": False,
                         "legend": False, "graph": "bar", "points": False}}},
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


def trend(entity, name, columns=6, rows=2, hours=24, thresholds=None, **extra):
    """The value over a line of the last day."""
    card = {
        "type": "custom:mini-graph-card", "entities": [entity], "hours_to_show": hours,
        # The card scales its drawing with its width, so a full-width one is drawn shorter.
        "points_per_hour": 4, "line_width": 2, "height": 60 if columns <= 6 else 26,
        "animate": False, "name": name, "font_size": 85, "font_size_header": 13, "decimals": 0,
        "align_state": "left",
        "show": {"name": True, "icon": False, "state": True, "labels": False,
                 "legend": False, "fill": "fade", "points": False},
        "grid_options": {"columns": columns, "rows": rows},
    }
    if thresholds:
        card.update({"color_thresholds": [{"value": v, "color": c} for v, c in thresholds],
                     "color_thresholds_transition": "hard"})
    card.update(extra)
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


# Plugs that power the monitoring itself: shown, and a tap opens the dialog in place of
# switching them.
INFRASTRUCTURE = ("switch.utility_arduinos", "switch.utility_boiler_sentry_monitor")
# Left to Details: bookkeeping entities, and the printer's second integration.
NOISE = re.compile(r"_entity_information$|_assigned_devices?$|_pages_(printed|remaining)$|"
                   r"_(black|cyan|magenta|yellow)_level$|_energy_returned$|_illuminance_level$|"
                   r"_whoosh$|_auto_comfort$|_last_reboot$|_reboot_required$")
TONER = re.compile(r"^sensor\.(.+)_(black|cyan|magenta|yellow)_cartridge_")
INK = {"black": "#9e9e9e", "cyan": "#00aeef", "magenta": "#ec008c", "yellow": "#ffd500"}
# Integrations whose devices are one thing to a person, with the heading they share.
GROUPS = {"surepcha": "Cats and cat flap", "obihai": "Phone"}
# Left to Details whole: the printer's second integration repeats its first.
QUIET = ("hp_printer",)
READ_CLASSES = ("temperature", "humidity", "power", "energy", "presence", "connectivity",
                "occupancy", "enum")


def subheading(text):
    return {"type": "heading", "heading": text, "heading_style": "subtitle"}


def light_tile(entity):
    """One light to a row, its brightness beside its name."""
    return lookout.tile(entity, columns=12, features=[{"type": "light-brightness"}],
                        features_position="inline")


def toner_card(name, cartridges):
    """A printer's cartridges as four bars, each in its own colour, the
    percentage under it and red when under 15."""
    bars = "".join(
        "{ const s = states['%s']; const v = s ? parseFloat(s.state) : NaN; "
        "const h = isNaN(v) ? 0 : Math.max(1, v * 0.5); const x = %d;"
        "body += '<rect x=\"' + x + '\" y=\"6\" width=\"14\" height=\"50\" rx=\"3\" "
        "fill=\"%s\"/>' + '<rect x=\"' + x + '\" y=\"' + (56 - h) + '\" width=\"14\" "
        "height=\"' + h + '\" rx=\"3\" fill=\"%s\"/>' + '<text x=\"' + (x + 7) + "
        "'\" y=\"68\" font-size=\"8\" text-anchor=\"middle\" fill=\"' + "
        "(v < 15 ? '%s' : 'var(--primary-text-color)') + '\" font-weight=\"' + "
        "(v < 15 ? 700 : 400) + '\">' + (isNaN(v) ? '–' : Math.round(v) + '%%') + '</text>'; }"
        % (entity, 8 + 23 * i, TRACK, INK[colour], RED)
        for i, (colour, entity) in enumerate(cartridges))
    js = ("let body = ''; %s return '<svg viewBox=\"0 0 100 72\" style=\"width:100%%;"
          "height:100%%;display:block\">' + body + '</svg>';" % bars)
    return dial_card(name, js, 6, 3,
                     tap_action={"action": "more-info", "entity": cartridges[0][1]})


def placed(reg):
    """Every enabled, visible, non-diagnostic entity that is a device of the
    house, with its area, device and class: the plant, the air handlers and
    Home Assistant's own are shown on other views."""
    out = []
    classes = reg.get("device_class", {})
    for ent in sorted(reg["entities"], key=lambda e: e["entity_id"]):
        eid = ent["entity_id"]
        if ent.get("disabled_by") or ent.get("hidden_by") or ent.get("entity_category"):
            continue
        if ent.get("platform") in lookout.NOT_DEVICES + ("template", "automation") + QUIET \
                or eid.startswith(lookout.STALE) or NOISE.search(eid):
            continue
        out.append({"id": eid, "domain": eid.split(".")[0], "device": ent.get("device_id"),
                    "platform": ent.get("platform"),
                    "area": ent.get("area_id") or reg["device_area"].get(ent.get("device_id")),
                    "class": classes.get(eid)})
    return out


def devices(reg=None):
    """The house's devices by what they are.  Lights with their scenes, by
    area; plugs and switches; then each appliance as its own block, with a
    drawing where one says more than a list.  All of it is read from Home
    Assistant's registries, so a new bulb or plug appears at the next push."""
    tile, heading, section = lookout.tile, lookout.heading, lookout.section
    things = placed(reg) if reg else []
    area_names = {a["area_id"]: a["name"] for a in (reg or {}).get("areas", [])}
    device_names = (reg or {}).get("device_name", {})

    lights = [heading("Lights", "mdi:lightbulb-group")]
    lights += [tile(t["id"], columns=6) for t in things if t["domain"] == "scene"]
    for area in sorted({t["area"] for t in things if t["domain"] == "light"},
                       key=lambda a: area_names.get(a, "")):
        lights.append(subheading(area_names.get(area, "House")))
        lights += [light_tile(t["id"]) for t in things
                   if t["domain"] == "light" and t["area"] == area]

    plugs = [heading("Plugs and switches", "mdi:power-socket-us")]
    plugs += [tile(t["id"], columns=6) for t in things
              if t["domain"] == "switch" and t["id"] not in INFRASTRUCTURE]

    taken = {t["id"] for t in things if t["domain"] in ("light", "scene", "switch")}
    # A device with a fan is on Rooms, and the monitoring plugs are in their own block below.
    elsewhere = {t["device"] for t in things
                 if t["domain"] == "fan" or t["id"] in INFRASTRUCTURE} - {None}
    names = (reg or {}).get("names", {})
    appliances = {}
    for t in things:
        if t["id"] in taken or t["device"] in elsewhere \
                or t["domain"] in ("camera", "fan", "climate"):
            continue
        if t["domain"] in ("sensor", "binary_sensor") and t["class"] not in READ_CLASSES \
                and not TONER.match(t["id"]) and t["platform"] not in GROUPS:
            continue
        title = GROUPS.get(t["platform"]) or device_names.get(t["device"]) or "Other"
        appliances.setdefault(title, []).append(t)

    def short(t, title):
        """The entity's name without the device's or the group's in front."""
        name = names.get(t["id"]) or t["id"]
        # In a group of several devices the device's name is what tells the tiles apart.
        leads = (title, t["platform"].capitalize()) if t["platform"] in GROUPS else \
            (device_names.get(t["device"]) or "", title)
        for lead in leads:
            if lead and name.lower().startswith(lead.lower() + " "):
                name = name[len(lead) + 1:]
        return name[:1].upper() + name[1:]

    sections = [section(lights), section(plugs)]
    for title in sorted(appliances):
        mine = appliances[title]
        cards = [heading(title, "mdi:devices")]
        toner = [(TONER.match(t["id"]).group(2), t["id"]) for t in mine if TONER.match(t["id"])]
        if toner:
            cards.append(toner_card("Toner", sorted(toner, key=lambda c: list(INK).index(c[0]))))
        cards += [tile(t["id"], title, 12, features=[{"type": "target-humidity"}])
                  if t["domain"] == "humidifier" else tile(t["id"], short(t, title), 6)
                  for t in mine if not TONER.match(t["id"])]
        sections.append(section(cards))
    sections.append(section(
        [heading("Monitoring power", "mdi:server-network")]
        + [tile(e, columns=6, tap_action={"action": "more-info"},
                icon_tap_action={"action": "more-info"}) for e in INFRASTRUCTURE]
        + [tile("sensor.utility_arduinos_power", "Arduinos power", columns=6)]
        + [subheading("Home Assistant's own pages"),
           lookout.link("All devices", "/home", "mdi:devices"),
           lookout.link("Lights", "/light", "mdi:lightbulb-group"),
           lookout.link("Security", "/security", "mdi:shield-home"),
           lookout.link("Air handlers", "/airmaster", "mdi:air-filter")]))
    return {"title": "Devices", "path": "devices", "icon": "mdi:power-plug", "type": "sections",
            "max_columns": 4, "sections": sections}


def number_trend(entity, name, columns=6, rows=2, **extra):
    return trend(entity, name, columns, rows, **extra)


def bars(entity, name, hours, group_by, columns=12, rows=3, unit=None):
    """A meter's use per hour or per day, as bars, with the period's total as
    the number."""
    card = {
        "type": "custom:mini-graph-card", "name": name, "hours_to_show": hours,
        "entities": [{"entity": entity, "aggregate_func": "delta"}],
        "group_by": group_by, "height": 90, "animate": False, "font_size": 85,
        "font_size_header": 13, "decimals": 0, "align_state": "left", "lower_bound": 0,
        "show": {"graph": "bar", "name": True, "icon": False, "state": "overall",
                 "labels": False, "legend": False},
        "grid_options": {"columns": columns, "rows": rows},
    }
    if unit:
        card["unit"] = unit
    return card


def circuits_js(panel, names):
    """A panel's circuits as rows: the name and the watts over a bar scaled to
    the largest.  Largest first, so the row at the top is what is drawing now."""
    rows = json.dumps([["sensor.%s_power_%s" % (panel, n), n.replace("_", " ").capitalize()]
                       for n in names])
    return (
        "const rows = %s.map(r => { const s = states[r[0]]; const v = s ? parseFloat(s.state) : "
        "NaN; return [r[1], isNaN(v) ? null : v]; }).sort((a, b) => (b[1] || 0) - (a[1] || 0));"
        "const top = Math.max(1, ...rows.map(r => r[1] || 0));"
        "let body = '';"
        "rows.forEach((r, i) => { const y = i * 13; const w = r[1] == null ? 0 : "
        "Math.max(0.5, 100 * r[1] / top); const live = (r[1] || 0) >= 1;"
        "body += '<text x=\"0\" y=\"' + (y + 5) + '\" font-size=\"4.6\" fill=\"' + "
        "(live ? 'var(--primary-text-color)' : '%s') + '\">' + r[0] + '</text>' + "
        "'<text x=\"100\" y=\"' + (y + 5) + '\" font-size=\"4.6\" text-anchor=\"end\" "
        "font-weight=\"500\" fill=\"' + (live ? 'var(--primary-text-color)' : '%s') + '\">' + "
        "(r[1] == null ? '–' : r[1] >= 1000 ? (r[1] / 1000).toFixed(1) + ' kW' : "
        "Math.round(r[1]) + ' W') + '</text>' + "
        "'<rect x=\"0\" y=\"' + (y + 7) + '\" width=\"100\" height=\"3\" rx=\"1.5\" "
        "fill=\"%s\"/>' + '<rect x=\"0\" y=\"' + (y + 7) + '\" width=\"' + w + "
        "'\" height=\"3\" rx=\"1.5\" fill=\"%s\"/>'; });"
        "return '<svg viewBox=\"0 0 100 ' + (rows.length * 13) + '\" "
        "preserveAspectRatio=\"xMidYMin meet\" style=\"width:100%%;height:100%%;"
        "display:block\">' + body + '</svg>';"
    ) % (rows, SOFT, SOFT, TRACK, ORANGE)


def circuits_card(title, panel, names):
    # A row of the drawing is about 0.63 of a grid row at a section's width.
    return dial_card(title, circuits_js(panel, names), 12, round(len(names) * 0.63) + 1,
                     tap_action={"action": "none"})


def energy():
    """Power now and where it goes: the three mains over their day, then each
    panel's circuits ranked by what they draw."""
    heading, section = lookout.heading, lookout.section
    house = [n for n in lookout.HOUSE if n != "main"]
    apartment = [n for n in lookout.APARTMENT if n != "main"]
    return {"title": "Energy", "path": "energy", "icon": "mdi:lightning-bolt",
            "type": "sections", "max_columns": 4, "sections": [
        section([heading("Now", "mdi:lightning-bolt"),
                 number_trend("sensor.house_power_main", "House", 12),
                 number_trend("sensor.house_power_chiltrix", "Heat pump"),
                 number_trend("sensor.apartment_power_main", "Apartment")]),
        section([heading("House circuits", "mdi:home-lightning-bolt"),
                 circuits_card("Drawing now, largest first", "house", house)]),
        section([heading("Apartment circuits", "mdi:home-city"),
                 circuits_card("Drawing now, largest first", "apartment", apartment)]),
        section([lookout.graph("Power, 24 h", [
            ("sensor.house_power_main", "House"), ("sensor.house_power_chiltrix", "Heat pump"),
            ("sensor.apartment_power_main", "Apartment")])], span=2),
    ]}


def water():
    """Water used, by hour and by day, from the meter; what is flowing now;
    the hot side; irrigation."""
    tile, heading, section = lookout.tile, lookout.heading, lookout.section
    meter = "sensor.domestic_water_meter_total"
    return {"title": "Water", "path": "water", "icon": "mdi:water", "type": "sections",
            "max_columns": 4, "sections": [
        section([heading("Domestic water", "mdi:water-pump"),
                 bars(meter, "Last 24 hours, by hour", 24, "hour", unit="gal"),
                 bars(meter, "Last 14 days, by day", 336, "date", unit="gal")]),
        section([heading("Now", "mdi:water"),
                 number_trend("sensor.domestic_water_flow", "Flow", 12),
                 tile("binary_sensor.domestic_water_flowing", "Flowing"),
                 tile("sensor.domestic_water_draw_volume", "Last draw"),
                 tile("sensor.domestic_water_draw_duration", "Draw time"),
                 tile(meter, "Meter"),
                 tile("binary_sensor.pivac_alerts_domestic_flow_continuous", "Continuous flow"),
                 tile("binary_sensor.pivac_alerts_domestic_flow_high", "High flow")]),
        section([heading("Hot water", "mdi:water-thermometer"),
                 number_trend("sensor.domestic_hot_water_pressure", "Pressure"),
                 number_trend("sensor.domestic_hot_water_recirculation_temperature",
                              "Recirculation"),
                 tile("binary_sensor.control_relays_dhw", "DHW call"),
                 tile("binary_sensor.control_relays_scala", "Booster pump")]),
        section([heading("Irrigation", "mdi:sprinkler"),
                 number_trend("sensor.irrigation_flow", "Flow", 12),
                 tile("binary_sensor.irrigation_active", "Active")]),
    ]}


def history(title, entities, hours=24):
    return lookout.graph(title, entities, hours)


def month(title, entities, stats=("mean",), days=30):
    """Daily figures from Home Assistant's long-term statistics, which outlast
    the ten days of full history."""
    return {"type": "statistics-graph", "title": title, "days_to_show": days, "period": "day",
            "chart_type": "line", "stat_types": list(stats), "hide_legend": False,
            "entities": [{"entity": e, "name": n} for e, n in entities],
            "grid_options": {"columns": "full"}}


def charts():
    """A subject to a section, each as the last day in full and the last 30
    days by day.  Grafana holds the years."""
    heading, section = lookout.heading, lookout.section
    room_temps = [("sensor.%s_temperature" % stem, name) for name, stem, _, _ in lookout.ROOMS]
    outside = [("sensor.outdoor_temperature", "Outside")]
    tank = [(HL + "in_temperature", "IN"), (HL + "out_temperature", "OUT"),
            (HL + "ubt_temperature", "UBT"), (HL + "lbt_temperature", "LBT")]
    power = [("sensor.house_power_main", "House"), ("sensor.house_power_chiltrix", "Heat pump"),
             ("sensor.apartment_power_main", "Apartment")]
    pressure = [(HL + "pressure", "Hydronic"), ("sensor.domestic_hot_water_pressure", "DHW")]
    subjects = [
        ("Rooms", "mdi:floor-plan", room_temps + outside, room_temps + outside, ("mean",)),
        ("Loop and tank", "mdi:pipe", tank, tank[2:], ("min", "mean", "max")),
        ("Heat source", "mdi:heat-pump",
         [("binary_sensor.control_relays_hpheat", "Heat pump"),
          ("binary_sensor.control_relays_blr", "Boiler"),
          ("sensor.chiller_compressor_speed", "Compressor")],
         [("sensor.chiller_compressor_speed", "Compressor"), outside[0]], ("mean",)),
        ("Power", "mdi:lightning-bolt", power, power, ("mean",)),
        ("Pressure", "mdi:gauge", pressure, pressure, ("min", "max")),
    ]
    sections = [section([heading(title, icon), history("Last 24 hours", day),
                         month("Last 30 days, by day", long, stats)])
                for title, icon, day, long, stats in subjects]
    sections.append(section([
        heading("Full history", "mdi:chart-areaspline"),
        {"type": "button", "name": "Open Grafana", "icon": "mdi:chart-areaspline",
         "tap_action": {"action": "url", "url_path": lookout.GRAFANA},
         "grid_options": {"columns": 6, "rows": 2}}]))
    return {"title": "Charts", "path": "charts", "icon": "mdi:chart-line", "type": "sections",
            "max_columns": 3, "sections": sections}


# Alert rules by what they watch: (title, icon, the prefixes of their ids).
RULE_GROUPS = [
    ("Chiller", "mdi:heat-pump", ("chiltrix_",)),
    ("Loop and zones", "mdi:pipe", ("hydronic_", "loop_", "hz432_", "zone_", "circ_")),
    ("Air handlers", "mdi:air-filter", ("ah_",)),
    ("Water and pressure", "mdi:water", ("domestic_", "arduino_")),
    ("Thermostats", "mdi:thermostat", ("redlink_",)),
    ("Boiler reader", "mdi:water-boiler", ("sentry_",)),
]
_RULE = "binary_sensor.pivac_alerts_"


def rule_name(rule):
    return rule.replace("_", " ").capitalize()


def _text_card(field, js, padding):
    return {"type": "custom:button-card", "show_icon": False, "show_name": False,
            "show_state": False, "custom_fields": {field: "[[[ %s ]]]" % js},
            "tap_action": {"action": "none"},
            "styles": {"card": [{"padding": padding}, {"font-size": "14px"}],
                       "grid": [{"grid-template-areas": '"%s"' % field}],
                       "custom_fields": {field: [{"justify-self": "stretch"},
                                                 {"text-align": "left"}]}},
            "grid_options": {"columns": "full"}}


def firing_card(rules):
    """The page's answer in one tile: all clear, or what is firing and why."""
    js = (
        "const on = %s.map(r => [r[1], states['%s' + r[0]]]).filter(r => r[1] && "
        "r[1].state === 'on');"
        "if (!on.length) return '<div style=\"font-size:22px;font-weight:500;color:%s\">"
        "All clear</div><div style=\"color:%s;font-size:13px\">%d rules, none firing</div>';"
        "return '<div style=\"font-size:22px;font-weight:500;color:%s\">' + on.length + "
        "' firing</div>' + on.map(r => '<div style=\"margin-top:8px;font-weight:500\">' + r[0] + "
        "'</div><div style=\"color:%s;font-size:13px;white-space:normal\">' + "
        "(r[1].attributes.message || '') + '</div>').join('');"
    ) % (json.dumps([[r, rule_name(r)] for r in rules]), _RULE, GREEN, SOFT, len(rules), RED, SOFT)
    return _text_card("text", js, "14px 16px")


def rules_card(rules):
    """A group's rules as rows: a dot, green for quiet, red for firing and
    grey for a rule Home Assistant has no state for, then the rule's name, and
    its message while it fires."""
    js = (
        "return %s.map(r => { const s = states['%s' + r[0]]; const st = s ? s.state : null; "
        "const c = st === 'on' ? '%s' : st === 'off' ? '%s' : '%s'; "
        "return '<div style=\"display:flex;align-items:baseline;gap:8px;padding:3px 0\">"
        "<span style=\"width:9px;height:9px;border-radius:50%%;flex:none;background:' + c + "
        "'\"></span><span style=\"white-space:normal;' + (st === 'on' ? "
        "'font-weight:600' : '') + '\">' + r[1] + (st === 'on' && s.attributes.message ? "
        "'<br><span style=\"font-weight:400;font-size:12px;color:%s\">' + "
        "s.attributes.message + '</span>' : '') + '</span></div>'; }).join('');"
    ) % (json.dumps([[r, rule_name(r)] for r in rules]), _RULE, RED, GREEN, DIM, SOFT)
    return _text_card("rows", js, "10px 14px")


def alerts(reg=None):
    """What is firing, then every rule by what it watches, what changed in the
    last three days, and the readers' own health."""
    heading, section, tile = lookout.heading, lookout.section, lookout.tile
    grouped = [(title, icon, [r for r in lookout.ALERTS if r.startswith(prefixes)])
               for title, icon, prefixes in RULE_GROUPS]
    rest = [r for r in lookout.ALERTS if not any(r in rules for _, _, rules in grouped)]
    if rest:
        grouped.append(("Other", "mdi:bell", rest))
    sections = [section([heading("Now", "mdi:bell-alert"), firing_card(lookout.ALERTS),
                         {"type": "logbook", "title": "Changes, last 3 days",
                          "hours_to_show": 72, "entities": [_RULE + r for r in lookout.ALERTS],
                          "grid_options": {"columns": "full"}}])]
    sections += [section([heading(title, icon), rules_card(rules)])
                 for title, icon, rules in grouped if rules]
    sections.append(section([
        heading("Sources", "mdi:lan-connect"),
        number_trend("sensor.pivac_redlink_consecutive_errors", "RedLink errors"),
        number_trend("sensor.boiler_reader_decodemargin", "Boiler reader margin"),
        tile("sensor.pivac_redlink_last_error", "RedLink last error", 12),
        tile("sensor.chiller_registers_read", "Chiller registers")]))
    # Housekeeping, where Lookout has it.
    if hasattr(lookout, "housekeeping_cards"):
        sections.append(section(lookout.housekeeping_cards(reg)))
    return {"title": "Alerts", "path": "alerts", "icon": "mdi:bell", "type": "sections",
            "max_columns": 4, "sections": sections}


def details(reg=None):
    """Every reading and control as lists: Lookout's Rooms view by area, then
    Lookout's Devices view for what is in no area."""
    view = lookout.rooms(reg)
    view["sections"] += lookout.devices(reg)["sections"][1:]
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
    """Every view is drawn here; Details holds Lookout's lists."""
    return {"views": [home(reg, steps), rooms(reg, steps), plant(), energy(),
                      water(), devices(reg), charts(), alerts(reg),
                      details(reg)]}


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
    reg = lookout.registries(ws, counter)
    reg["device_class"] = {s["entity_id"]: s["attributes"].get("device_class")
                           for s in lookout._call(ws, counter, {"type": "get_states"})}
    reg["names"] = {s["entity_id"]: s["attributes"].get("friendly_name")
                    for s in lookout._call(ws, counter, {"type": "get_states"})}
    reg["device_name"] = {d["id"]: d.get("name_by_user") or d.get("name")
                          for d in lookout._call(ws, counter,
                                                 {"type": "config/device_registry/list"})}
    if args.push:
        lookout.ensure_fan_helpers(ws, counter, reg)
    config = build(reg, fan_steps(ws, counter))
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
