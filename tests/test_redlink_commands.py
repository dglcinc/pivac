#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""Thermostat commands: MQTT message -> queue -> a call on the Honeywell device."""
import asyncio
import importlib.util
import logging
import os
import sys
import types

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pivac import redlink_commands as rc  # noqa: E402

# RedLink imports its network libraries at load; none is needed here.
for _name in ("aiohttp", "aiosomecomfort", "pytemperature"):
    sys.modules.setdefault(_name, types.ModuleType(_name))
_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "redlink_cmd_under_test", os.path.join(_HERE, os.pardir, "pivac", "RedLink.py"))
redlink = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(redlink)


def test_parse_accepts_a_setpoint_and_a_mode():
    assert rc.parse("pivac/cmd/thermostat/MASTER_BR/temperature", b"72.5") == (
        "MASTER_BR", "temperature", 72.5)
    assert rc.parse("pivac/cmd/thermostat/KITCHEN/mode", b"Heat\n") == ("KITCHEN", "mode", "heat")


def test_parse_rejects_anything_else():
    assert rc.parse("pivac/cmd/thermostat/KITCHEN/temperature", b"warm") is None
    assert rc.parse("pivac/cmd/thermostat/KITCHEN/fan", b"on") is None
    assert rc.parse("pivac/state/thermostat/KITCHEN/mode", b"heat") is None
    assert rc.parse("pivac/cmd/thermostat/KITCHEN/extra/mode", b"heat") is None
    assert rc.parse("other/cmd/thermostat/KITCHEN/mode", b"heat") is None


def test_queue_keeps_the_newest_command_of_each_kind():
    q = rc.Queue()
    for value in (70.0, 71.0, 72.0):
        q.put("KITCHEN", "temperature", value, now=100)
    q.put("KITCHEN", "mode", "heat", now=100)
    q.put("KIDS_ROOM", "temperature", 68.0, now=100)
    # Modes come before setpoints within a zone.
    assert q.drain(now=101) == [("KIDS_ROOM", "temperature", 68.0),
                                ("KITCHEN", "mode", "heat"),
                                ("KITCHEN", "temperature", 72.0)]
    assert q.drain(now=102) == []


def test_queue_drops_a_stale_command():
    # A setpoint asked for while Honeywell was down must not arrive an hour later.
    q = rc.Queue(max_age_s=120)
    q.put("KITCHEN", "temperature", 72.0, now=100)
    assert q.drain(now=221) == []


def test_setpoint_follows_the_thermostat_mode():
    assert rc.plan("temperature", 72.0, "heat") == ("set_setpoint_heat", 72.0)
    assert rc.plan("temperature", 72.0, "emheat") == ("set_setpoint_heat", 72.0)
    assert rc.plan("temperature", 76.0, "cool") == ("set_setpoint_cool", 76.0)
    assert rc.plan("temperature", 72.0, "off")[0] is None
    assert rc.plan("temperature", 72.0, "auto")[0] is None


def test_setpoint_is_limited_and_rounded_to_half_degrees():
    assert rc.plan("temperature", 90.0, "heat")[0] is None
    assert rc.plan("temperature", 50.0, "heat")[0] is None
    assert rc.plan("temperature", 78.0, "heat", {"setpoint_max": 76})[0] is None
    assert rc.plan("temperature", 72.3, "heat") == ("set_setpoint_heat", 72.5)


def test_auto_thermostat_takes_each_setpoint_by_itself():
    assert rc.parse("pivac/cmd/thermostat/KITCHEN/heatset", b"72") == ("KITCHEN", "heatset", 72.0)
    assert rc.plan("heatset", 72.0, "auto") == ("set_setpoint_heat", 72.0)
    assert rc.plan("coolset", 77.0, "auto") == ("set_setpoint_cool", 77.0)
    assert rc.plan("coolset", 90.0, "auto")[0] is None


def test_zone_modes_allow_auto_on_named_thermostats_only():
    cfg = {"modes": ["off", "heat", "cool"],
           "zone_modes": {"KITCHEN": ["off", "heat", "cool", "auto"]}}
    assert rc.plan("mode", "auto", "heat", rc.zone_config(cfg, "KITCHEN")) == (
        "set_system_mode", "auto")
    assert rc.plan("mode", "auto", "heat", rc.zone_config(cfg, "KIDS_ROOM"))[0] is None


def test_mode_is_limited_to_the_allowed_list():
    assert rc.plan("mode", "cool", "heat") == ("set_system_mode", "cool")
    # Auto is not offered: the hydronic thermostats sit on Heat, never Auto.
    assert rc.plan("mode", "auto", "heat")[0] is None
    assert rc.plan("mode", "heat", "heat")[0] is None
    # YAML reads a bare `off` as False.
    assert rc.plan("mode", "off", "heat", {"modes": [False, "heat"]}) == ("set_system_mode", "off")
    assert rc.plan("mode", "auto", "heat", {"modes": ["heat", "auto"]}) == (
        "set_system_mode", "auto")


class _Dev:
    def __init__(self, name, mode, fail=False):
        self.name, self.deviceid, self.system_mode = name, 1, mode
        self.calls, self.fail = [], fail

    async def set_setpoint_heat(self, value):
        if self.fail:
            raise RuntimeError("API rejected thermostat settings")
        self.calls.append(("heat", value))

    async def set_setpoint_cool(self, value):
        self.calls.append(("cool", value))

    async def set_system_mode(self, value):
        self.calls.append(("mode", value))
        self.system_mode = value


def _client(*devs):
    loc = types.SimpleNamespace(devices_by_id={i: d for i, d in enumerate(devs)})
    return types.SimpleNamespace(locations_by_id={1: loc})


def test_apply_calls_the_device_and_a_failure_does_not_raise(caplog):
    mbr, kitchen, broken = _Dev("MASTER BR", "heat"), _Dev("KITCHEN", "heat"), _Dev("KIDS ROOM", "heat", fail=True)
    redlink._client = _client(mbr, kitchen, broken)
    commands = [("MASTER_BR", "temperature", 72.0),
                ("KITCHEN", "mode", "cool"), ("KITCHEN", "temperature", 76.0),
                ("KIDS_ROOM", "temperature", 70.0),
                ("NO_SUCH", "temperature", 70.0),
                ("MASTER_BR", "mode", "auto")]
    with caplog.at_level(logging.WARNING):
        asyncio.run(redlink._apply_commands(commands, {}))
    assert mbr.calls == [("heat", 72.0)]
    # The mode change lands first, so the setpoint goes to the cool side.
    assert kitchen.calls == [("mode", "cool"), ("cool", 76.0)]
    assert broken.calls == []
    text = caplog.text
    assert "KIDS_ROOM" in text and "failed" in text
    assert "unknown thermostat NO_SUCH" in text
    assert "did not apply mode auto" in text


def test_commands_are_off_unless_enabled():
    assert redlink._command_queue({}) is None
    assert redlink._command_queue({"commands": {"enabled": False}}) is None


def test_listener_subscribes_and_queues_a_command_from_a_broker():
    import socket
    import threading
    import time
    import pytest
    pytest.importorskip("paho.mqtt.client")
    sys.path.insert(0, _HERE)
    from test_homeassistant_mqtt import _read_packet

    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    subscribed = []

    def publish(topic, payload, retain):
        body = len(topic).to_bytes(2, "big") + topic.encode() + payload
        return bytes([0x30 | (1 if retain else 0), len(body)]) + body

    def broker():
        conn, _ = server.accept()
        conn.settimeout(5)
        try:
            while True:
                head, body = _read_packet(conn)
                if head is None:
                    return
                if head >> 4 == 1:
                    conn.sendall(b"\x20\x02\x00\x00")
                elif head >> 4 == 8:
                    n = int.from_bytes(body[2:4], "big")
                    subscribed.append(body[4:4 + n].decode())
                    conn.sendall(b"\x90\x03" + body[:2] + b"\x01")
                    # A retained command must be ignored; a live one queued.
                    conn.sendall(publish("pivac/cmd/thermostat/KITCHEN/mode", b"cool", True))
                    conn.sendall(publish("pivac/cmd/thermostat/KITCHEN/temperature", b"71", False))
                elif head >> 4 == 12:
                    conn.sendall(b"\xd0\x00")
        except (socket.timeout, OSError):
            pass

    threading.Thread(target=broker, daemon=True).start()
    queue = rc.Queue()
    client = rc.listen(queue, {"host": "127.0.0.1", "port": server.getsockname()[1],
                               "username": "pivac", "password": "x"})
    try:
        got, deadline = [], time.monotonic() + 5
        while not got and time.monotonic() < deadline:
            time.sleep(0.05)
            got = queue.drain()
    finally:
        client.loop_stop()
        client.disconnect()
        server.close()
    assert subscribed == ["pivac/cmd/thermostat/+/+"]
    assert got == [("KITCHEN", "temperature", 71.0)]


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
