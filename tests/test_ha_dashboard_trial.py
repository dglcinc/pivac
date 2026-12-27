#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""scripts/ha-dashboard-trial.py: the trial Home view.

Dependency-free: run directly with

    python tests/test_ha_dashboard_trial.py
"""
import importlib.util
import os

_PATH = os.path.join(os.path.dirname(__file__), "..", "scripts", "ha-dashboard-trial.py")
_spec = importlib.util.spec_from_file_location("ha_dashboard_trial", _PATH)
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

REG = {"areas": [], "device_area": {"d1": "great_room"}, "entities": [
    {"entity_id": "fan.great_room_my_fan", "device_id": "d1", "platform": "baf"},
    {"entity_id": "fan.nowhere", "platform": "x"}]}


def test_a_home_room_is_one_tile_with_its_history_inside():
    cards = m.rooms_section(None, {})["cards"][1:]
    assert len(cards) == len(m.lookout.ROOMS)
    for card in cards:
        assert card["entity"].startswith("climate.") and card["grid_options"]["columns"] == 12
        inner = card["custom_fields"]["graph"]["card"]
        assert inner["type"] == "custom:mini-graph-card"
        stem = card["entity"].replace("climate.", "sensor.")
        assert [e["entity"] for e in inner["entities"]] == [stem + "_heat_setpoint",
                                                            stem + "_temperature"]
        # A fixed span, so a room that held one whole degree all day still draws mid-tile.
        assert (inner["lower_bound"], inner["upper_bound"]) == ("~66", "~78")


def test_a_fan_follows_its_room_as_a_dial_between_slower_and_faster():
    cards = m.rooms_section(REG, {"fan.great_room_my_fan": 7})["cards"]
    at = [c.get("name") for c in cards].index("Great room fan")
    assert cards[at - 2]["name"] == "Great room"
    slower, dial, faster = cards[at - 1:at + 2]
    assert sum(c["grid_options"]["columns"] for c in (slower, dial, faster)) == 12
    assert "n <= 7" in dial["custom_fields"]["dial"]
    # Rounded down, so Home Assistant's rounding up lands on the step meant.
    assert "Math.floor(" in faster["tap_action"]["data"]["percentage"]
    assert "- 1" in slower["tap_action"]["data"]["percentage"]
    assert m.room_fans(REG) == {"great_room_thermostat": ["fan.great_room_my_fan"]}


def test_every_loop_and_coil_is_the_same_dial():
    dials = [c for v in m.build(REG, {})["views"] for sec in v["sections"] for c in sec["cards"]
             if "dial" in c.get("custom_fields", {}) and c["name"] in (
                 "Primary loop", "Chiller", "Loop A", "Loop B", "Coil water", "Air")]
    names = [d["name"] for d in dials]
    # Home: primary and chiller.  Rooms: water and air for five units.  Plant: four.
    assert names.count("Primary loop") == 2 and names.count("Chiller") == 2
    assert names.count("Loop A") == 1 and names.count("Loop B") == 1
    assert names.count("Coil water") == 5 and names.count("Air") == 5
    for d in dials:
        js = d["custom_fields"]["dial"]
        assert js.count("num('sensor.") == 2 and js.count("states['binary_sensor.") == 1
        assert d["grid_options"] == {"columns": 6, "rows": 3}


def test_a_dial_reads_the_units_own_entities():
    water, air = m.air_handler_dials("kids_room_kids_room", "kids_room")
    for entity in ("sensor.kids_room_kids_room_coil_water_supply",
                   "sensor.kids_room_kids_room_coil_water_return",
                   "binary_sensor.air_handler_coils_kids_room_water_flowing"):
        assert "'%s'" % entity in water["custom_fields"]["dial"]
    for entity in ("sensor.kids_room_kids_room_supply_air",
                   "sensor.kids_room_kids_room_return_air"):
        assert "'%s'" % entity in air["custom_fields"]["dial"]


def test_every_link_stays_inside_the_trial():
    config = m.build(REG, {})
    paths = [v["path"] for v in config["views"]]
    assert paths == ["home", "rooms", "plant", "energy", "water", "devices", "charts", "alerts",
                     "details"]
    for button in config["views"][0]["sections"][-1]["cards"]:
        where = button["tap_action"]["navigation_path"]
        assert where.startswith("/pivac-trial/") and where.split("/")[-1] in paths


DEVICES = dict(REG, areas=[{"area_id": "mancave", "name": "Mancave"}], entities=[
    {"entity_id": "light.hall", "platform": "tuya", "device_id": "l1"},
    {"entity_id": "light.mancave_1", "platform": "tuya", "device_id": "l2", "area_id": "mancave"},
    {"entity_id": "scene.all_off", "platform": "tuya"},
    {"entity_id": "switch.coffee", "platform": "tplink", "device_id": "c"},
    {"entity_id": "switch.utility_arduinos", "platform": "shelly", "device_id": "a"},
    {"entity_id": "sensor.utility_arduinos_power", "platform": "shelly", "device_id": "a"},
    {"entity_id": "binary_sensor.kitchen_mini_presence", "platform": "surepcha", "device_id": "m"},
    {"entity_id": "sensor.kitchen_mini_entity_information", "platform": "surepcha",
     "device_id": "m"},
    {"entity_id": "sensor.p_black_cartridge_hp_cf400x", "platform": "ipp", "device_id": "p"},
    {"entity_id": "sensor.p_cyan_cartridge_hp_cf401x", "platform": "ipp", "device_id": "p"},
    {"entity_id": "sensor.p_black_level", "platform": "hp_printer", "device_id": "p"},
    {"entity_id": "sensor.hydronic_loop_pressure", "platform": "mqtt"},
], device_class={"binary_sensor.kitchen_mini_presence": "presence"},
    device_name={"p": "Printer", "m": "Mini", "a": "Arduinos", "c": "Coffee"},
    names={"binary_sensor.kitchen_mini_presence": "Mini Presence"})


def test_devices_are_grouped_by_what_they_are():
    sections = m.devices(DEVICES)["sections"]
    titles = [s["cards"][0]["heading"] for s in sections]
    assert titles == ["Lights", "Plugs and switches", "Cats and cat flap", "Printer",
                      "Monitoring power"]
    lights, plugs, cats, printer, power = [s["cards"] for s in sections]
    assert [c.get("entity") or c["heading"] for c in lights[1:]] == [
        "scene.all_off", "House", "light.hall", "Mancave", "light.mancave_1"]
    # The plug that powers the Arduinos is shown apart, and a tap does not switch it.
    assert [c["entity"] for c in plugs[1:]] == ["switch.coffee"]
    assert power[1]["entity"] == "switch.utility_arduinos"
    assert power[1]["tap_action"] == {"action": "more-info"}
    # A cat keeps its name; the bookkeeping entity and the plant's values stay off the view.
    assert [(c["entity"], c["name"]) for c in cats[1:]] == [
        ("binary_sensor.kitchen_mini_presence", "Mini Presence")]
    assert printer[1]["name"] == "Toner" and len(printer) == 2
    assert all(e in printer[1]["custom_fields"]["dial"] for e in (
        "sensor.p_black_cartridge_hp_cf400x", "sensor.p_cyan_cartridge_hp_cf401x"))


def test_energy_ranks_each_panels_circuits_and_water_counts_from_the_meter():
    energy = m.energy()["sections"]
    house = energy[1]["cards"][1]
    assert "sensor.house_power_chiltrix" in house["custom_fields"]["dial"]
    assert "sensor.house_power_main" not in house["custom_fields"]["dial"]
    by_hour, by_day = m.water()["sections"][0]["cards"][1:]
    for card, group in ((by_hour, "hour"), (by_day, "date")):
        assert card["entities"] == [{"entity": "sensor.domestic_water_meter_total",
                                     "aggregate_func": "delta"}]
        assert card["group_by"] == group and card["show"]["graph"] == "bar"


def test_every_alert_rule_is_in_one_group_and_the_firing_tile_reads_them_all():
    sections = m.alerts()["sections"]
    listed = [r for sec in sections for c in sec["cards"]
              if "rows" in c.get("custom_fields", {})
              for r in m.lookout.ALERTS if '"%s"' % r in c["custom_fields"]["rows"]]
    assert sorted(listed) == sorted(m.lookout.ALERTS)
    assert [s["cards"][0]["heading"] for s in sections][:2] == ["Now", "Chiller"]
    firing = sections[0]["cards"][1]["custom_fields"]["text"]
    assert all('"%s"' % r in firing for r in m.lookout.ALERTS)


def test_each_chart_subject_has_a_day_and_a_month():
    for sec in m.charts()["sections"][:-1]:
        _, day, long = sec["cards"]
        assert day["type"] == "history-graph" and day["hours_to_show"] == 24
        assert long["type"] == "statistics-graph" and long["days_to_show"] == 30


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  " + name)
