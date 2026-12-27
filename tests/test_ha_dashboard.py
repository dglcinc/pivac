#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""scripts/ha-dashboard.py: what it derives from Home Assistant's registries.

Dependency-free: run directly with

    python tests/test_ha_dashboard.py
"""
import importlib.util
import json
import os

_PATH = os.path.join(os.path.dirname(__file__), "..", "scripts", "ha-dashboard.py")
_spec = importlib.util.spec_from_file_location("ha_dashboard", _PATH)
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

REG = {
    "areas": [{"area_id": "great_room", "name": "Great Room"},
              {"area_id": "mancave", "name": "Mancave"}],
    "entities": [
        {"entity_id": "fan.great_room_my_fan", "device_id": "d1", "platform": "baf"},
        {"entity_id": "fan.mancave_a", "area_id": "mancave", "platform": "x"},
        {"entity_id": "fan.mancave_b", "area_id": "mancave", "platform": "x"},
        {"entity_id": "fan.hidden", "area_id": "mancave", "platform": "x", "hidden_by": "user"},
        {"entity_id": "fan.nowhere", "platform": "x"},
    ],
    "device_area": {"d1": "great_room"},
}


def test_a_fan_in_a_rooms_area_gets_a_helper_named_for_the_room():
    assert m.fans(REG)["great_room"] == [
        ("fan.great_room_my_fan", "Great room fan speed", "number.great_room_fan_speed")]


def test_a_second_fan_in_an_area_is_numbered_and_hidden_or_unplaced_fans_are_left_out():
    assert m.fans(REG)["mancave"] == [
        ("fan.mancave_a", "Mancave fan speed", "number.mancave_fan_speed"),
        ("fan.mancave_b", "Mancave fan 2 speed", "number.mancave_fan_2_speed")]
    assert set(m.fans(REG)) == {"great_room", "mancave"}


def test_home_puts_the_fan_tile_under_its_room():
    cards = m.home(REG)["sections"][0]["cards"]
    names = [c.get("name") for c in cards]
    at = names.index("Great room")
    assert cards[at + 1]["entity"] == "number.great_room_fan_speed"
    assert cards[at + 1]["name"] == "Great room fan"
    assert not any(c.get("entity", "").startswith("number.") for c in m.home()["sections"][0]["cards"])


def test_the_helper_counts_in_the_fans_steps_and_rounds_the_percentage_down():
    helper = m.fan_helper("fan.f", "F fan speed", 7)
    assert helper["max"] == 7
    assert "* 7 / 100" in helper["state"]
    assert helper["set_value"][0]["else"][0]["data"]["percentage"] == \
        "{{ (value | int * 100 / 7) | int }}"


def test_discovered_leaves_out_a_persons_own_flow_and_names_a_reauth():
    flows = [
        {"handler": "shelly", "context": {"source": "zeroconf",
                                          "title_placeholders": {"name": "plug"}}},
        {"handler": "template", "context": {"source": "user"}},
        {"handler": "tuya", "context": {"source": "reauth"}},
    ]
    assert m.discovered(flows, {"shelly": "Shelly"}) == [
        "Shelly: plug", "tuya needs its sign-in again"]


def test_not_loaded_leaves_out_loaded_disabled_and_ignored_entries():
    entries = [
        {"title": "Kids Room", "domain": "airmaster", "state": "setup_retry",
         "reason": "10.0.0.187 answers as AM-0007, not AM-0004"},
        {"title": "A", "domain": "a", "state": "loaded"},
        {"title": "B", "domain": "b", "state": "not_loaded", "disabled_by": "user"},
        {"title": "C", "domain": "c", "state": "not_loaded", "source": "ignore"},
    ]
    assert m.not_loaded(entries, {"airmaster": "AirMaster"}) == [
        "Kids Room (AirMaster): setup retry, 10.0.0.187 answers as AM-0007, not AM-0004"]


def test_unreserved_lists_a_local_device_on_a_plain_lease_only():
    entries = [{"entry_id": "e1", "domain": "baf"}, {"entry_id": "e2", "domain": "tuya"}]
    devices = [
        {"name": "Fan", "config_entries": ["e1"], "connections": [["mac", "AA:BB:CC:00:00:01"]]},
        {"name": "Pinned", "config_entries": ["e1"], "connections": [["mac", "aa:bb:cc:00:00:02"]]},
        {"name": "Cloud bulb", "config_entries": ["e2"],
         "connections": [["mac", "aa:bb:cc:00:00:03"]]},
        {"name": "Offline", "config_entries": ["e1"], "connections": [["mac", "aa:bb:cc:00:00:04"]]},
    ]
    clients = {"aa:bb:cc:00:00:01": {"ip": "10.0.0.86", "use_fixedip": False},
               "aa:bb:cc:00:00:02": {"ip": "10.0.0.87", "use_fixedip": True},
               "aa:bb:cc:00:00:03": {"ip": "10.0.0.88", "use_fixedip": False}}
    assert m.unreserved(devices, entries, {"baf"}, clients) == ["Fan at 10.0.0.86"]


def test_housekeeping_shows_only_the_lists_that_hold_something():
    reg = dict(REG, house={"discovered": ["Shelly: plug"], "entries": [], "repairs": [],
                           "leases": ["Fan at 10.0.0.86"]})
    read = m.housekeeping_cards(reg)[1]["content"]
    assert "Discovered" in read and "- Shelly: plug" in read and "- Fan at 10.0.0.86" in read
    assert "not loaded" not in read and "Repairs" not in read
    assert "1 discovered, 1 unreserved, " in m.housekeeping_line(reg)["content"]
    # With nothing read, only the live card remains.
    assert len(m.housekeeping_cards(None)) == 2


def test_the_dashboard_builds_without_home_assistant_and_is_stable():
    assert json.dumps(m.build(REG), sort_keys=True) == json.dumps(m.build(REG), sort_keys=True)
    assert len(m.build()["views"]) == 8


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  " + name)
