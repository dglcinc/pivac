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
             if "dial" in c.get("custom_fields", {}) and c["name"] not in ("Great room fan",)]
    names = [d["name"] for d in dials]
    # Home: primary and chiller.  Rooms: water and air for five units.  Plant: four.
    assert names.count("Primary loop") == 2 and names.count("Chiller") == 2
    assert names.count("Loop A") == 1 and names.count("Loop B") == 1
    assert names.count("Coil water") == 5 and names.count("Air") == 5
    for d in dials:
        hot, cold, flowing = d["triggers_update"]
        assert all(e in d["custom_fields"]["dial"] for e in (hot, cold, flowing))
        assert d["grid_options"] == {"columns": 6, "rows": 3}


def test_a_dial_reads_the_units_own_entities():
    water, air = m.air_handler_dials("kids_room_kids_room", "kids_room")
    assert water["triggers_update"] == [
        "sensor.kids_room_kids_room_coil_water_supply",
        "sensor.kids_room_kids_room_coil_water_return",
        "binary_sensor.air_handler_coils_kids_room_water_flowing"]
    assert air["triggers_update"][:2] == ["sensor.kids_room_kids_room_supply_air",
                                          "sensor.kids_room_kids_room_return_air"]


def test_every_link_stays_inside_the_trial():
    config = m.build(REG, {})
    paths = [v["path"] for v in config["views"]]
    assert paths == ["home", "rooms", "plant", "energy", "water", "devices", "charts", "alerts",
                     "details"]
    for button in config["views"][0]["sections"][-1]["cards"]:
        where = button["tap_action"]["navigation_path"]
        assert where.startswith("/pivac-trial/") and where.split("/")[-1] in paths


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  " + name)
