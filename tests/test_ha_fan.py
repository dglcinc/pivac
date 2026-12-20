#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""pivac.HomeAssistantFan mapping: Home Assistant state objects -> values.

Dependency-free: run directly with

    python tests/test_ha_fan.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pivac import HomeAssistantFan as m  # noqa: E402

# The great room Haiku as Home Assistant reported it on 2026-12-19.
FAN_ON = {"state": "on", "attributes": {
    "preset_modes": ["auto"], "direction": "forward", "percentage": 42,
    "percentage_step": 14.285714285714286, "preset_mode": None}}


def _fan(state="on", **attrs):
    merged = dict(FAN_ON["attributes"], **attrs)
    return {"state": state, "attributes": merged}


def test_speed_is_the_step_of_seven():
    assert m.fan_values(FAN_ON) == {"speed": 3, "direction": 1, "auto": 0}
    assert m.fan_values(_fan(percentage=14))["speed"] == 1
    assert m.fan_values(_fan(percentage=100))["speed"] == 7


def test_off_is_speed_zero_whatever_the_percentage():
    assert m.fan_values(_fan("off", percentage=42))["speed"] == 0
    assert m.fan_values(_fan("off", percentage=None))["speed"] == 0


def test_reverse_and_auto():
    values = m.fan_values(_fan(direction="reverse", preset_mode="auto"))
    assert values["direction"] == 0 and values["auto"] == 1


def test_configured_speeds_override_the_step():
    assert m.fan_values(_fan(percentage=50), speeds=10)["speed"] == 5


def test_unavailable_fan_gives_nothing():
    assert m.fan_values({"state": "unavailable", "attributes": {}}) == {}
    assert m.fan_values(None) == {}


def test_temperature_to_kelvin():
    f = {"state": "69.908", "attributes": {"unit_of_measurement": "°F"}}
    c = {"state": "21.06", "attributes": {"unit_of_measurement": "°C"}}
    assert m.temperature_kelvin(f) == 294.21
    assert m.temperature_kelvin(c) == 294.21
    assert m.temperature_kelvin({"state": "unknown", "attributes": {}}) is None


def test_occupancy():
    assert m.on_off({"state": "on"}) == 1
    assert m.on_off({"state": "off"}) == 0
    assert m.on_off({"state": "unavailable"}) is None


def test_status_builds_paths_and_skips_a_dead_fan():
    states = {
        "fan.a": FAN_ON,
        "sensor.a_t": {"state": "69.908", "attributes": {"unit_of_measurement": "°F"}},
        "binary_sensor.a_o": {"state": "unavailable"},
        "fan.b": {"state": "unavailable", "attributes": {}},
    }
    real = m._get
    m._get = lambda url, token, timeout: states.get(url.rsplit("/", 1)[1])
    try:
        out = m.status({"token": "x", "fans": {
            "a": {"entity": "fan.a", "temperature_entity": "sensor.a_t",
                  "occupancy_entity": "binary_sensor.a_o", "sk_path": "x.a.fan"},
            "b": {"entity": "fan.b", "sk_path": "x.b.fan"}}})
    finally:
        m._get = real
    assert out == {"x.a.fan.speed": 3, "x.a.fan.direction": 1, "x.a.fan.auto": 0,
                   "x.a.fan.temperature": 294.21}


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
