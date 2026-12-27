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
    {"entity_id": "fan.great_room_my_fan", "device_id": "d1"},
    {"entity_id": "fan.nowhere"}]}


def test_each_room_is_a_card_and_a_trend_and_a_section_row_is_twelve_columns():
    cards = m.rooms_section(None, {})["cards"][1:]
    assert len(cards) == 2 * len(m.lookout.ROOMS)
    for room, line in zip(cards[::2], cards[1::2]):
        assert room["type"] == "custom:button-card" and room["entity"].startswith("climate.")
        assert line["type"] == "custom:mini-graph-card"
        assert room["grid_options"]["columns"] + line["grid_options"]["columns"] == 12


def test_a_fan_follows_its_room_with_a_bar_per_step():
    cards = m.rooms_section(REG, {"fan.great_room_my_fan": 7})["cards"]
    at = [c.get("name") for c in cards].index("Great room fan")
    assert cards[at - 2]["name"] == "Great room"
    row = cards[at:at + 8]
    assert sum(c["grid_options"]["columns"] for c in row) == 12
    sent = [c["tap_action"]["data"]["percentage"] for c in row[1:]]
    # Rounded down, so Home Assistant's rounding up lands on the step meant.
    assert sent == [14, 28, 42, 57, 71, 85, 100]
    assert m.room_fans(REG) == {"great_room_thermostat": ["fan.great_room_my_fan"]}


def test_the_view_keeps_lookouts_other_blocks_and_its_buttons_open_lookout():
    view = m.build(REG, {})["views"][0]
    assert len(view["sections"]) == len(m.lookout.home()["sections"])
    assert view["sections"][2:] == m.lookout.home(REG)["sections"][2:]
    assert view["sections"][-1]["cards"][0]["tap_action"]["navigation_path"] == "/pivac-home/rooms"


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  " + name)
