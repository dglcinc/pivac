#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""pivac.HomeAssistantMQTT: Signal K paths -> Home Assistant discovery and state.

The mapping tests need nothing beyond the standard library.  The broker test
needs paho-mqtt and is skipped without it.
"""
import json
import os
import socket
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest  # noqa: E402

from pivac import HomeAssistantMQTT as ham  # noqa: E402

NOW = 1_800_000_000.0


def _stamp(age=0):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(NOW - age, timezone.utc).isoformat().replace("+00:00", "Z")


def _tree(values, age=0):
    """A Signal K tree from {dotted path: value}."""
    tree = {}
    for path, value in values.items():
        node = tree
        for key in path.split("."):
            node = node.setdefault(key, {})
        node.update(value=value, timestamp=_stamp(age))
    return tree


def _run(values, config=None, age=0):
    out = []
    bridge = ham.Bridge(lambda t, p, r: out.append((t, p, r)), config)
    counts = bridge.cycle(_tree(values, age), NOW)
    return bridge, out, counts


def _by_topic(out):
    return {t: p for t, p, _ in out}


def test_kelvin_goes_out_in_celsius_with_the_temperature_class():
    _, out, _ = _run({"environment.inside.thermostat.MASTER_BR.temperature": 295.93})
    sent = _by_topic(out)
    assert sent["pivac/state/environment/inside/thermostat/MASTER_BR/temperature"] == "22.78"
    cfg = json.loads(sent["homeassistant/sensor/pivac/"
                          "environment_inside_thermostat_master_br_temperature/config"])
    assert cfg["device_class"] == "temperature"
    assert cfg["unit_of_measurement"] == "°C"
    assert cfg["device"]["name"] == "Master bedroom thermostat"
    assert cfg["name"] == "Temperature"
    assert cfg["unique_id"] == "pivac_environment_inside_thermostat_master_br_temperature"
    assert cfg["availability_topic"] == "pivac/bridge/status"
    assert cfg["expire_after"] == 600


def test_delta_t_is_fahrenheit_with_no_device_class():
    # A device class would make Home Assistant add 32 to a difference.
    _, out, _ = _run({"environment.inside.hvac.LOOPA.deltaT": -3.64,
                      "hvac.chiller.chiltrix.evaporatorDelta": 5.0})
    sent = _by_topic(out)
    assert sent["pivac/state/environment/inside/hvac/LOOPA/deltaT"] == "-6.6"
    assert sent["pivac/state/hvac/chiller/chiltrix/evaporatorDelta"] == "9.0"
    cfg = json.loads(sent["homeassistant/sensor/pivac/environment_inside_hvac_loopa_deltat/config"])
    assert "device_class" not in cfg
    assert cfg["unit_of_measurement"] == "°F"
    assert cfg["name"] == "Loop A ΔT"


def test_setpoints_and_boiler_temperatures_stay_in_fahrenheit():
    _, out, _ = _run({"environment.inside.thermostat.KITCHEN.heatset": 73,
                      "hvac.boiler.sentry.waterTemp": 103})
    sent = _by_topic(out)
    assert sent["pivac/state/environment/inside/thermostat/KITCHEN/heatset"] == "73"
    assert sent["pivac/state/hvac/boiler/sentry/waterTemp"] == "103"
    cfg = json.loads(sent["homeassistant/sensor/pivac/hvac_boiler_sentry_watertemp/config"])
    assert cfg["unit_of_measurement"] == "°F"


def test_humidity_ratio_becomes_percent():
    _, out, _ = _run({"environment.outside.thermostat.humidity": 0.7})
    assert _by_topic(out)["pivac/state/environment/outside/thermostat/humidity"] == "70"


def test_relay_state_is_a_binary_sensor_and_statenum_is_dropped():
    _, out, counts = _run({"electrical.ac.switch.utility.HPCALL.state": True,
                           "electrical.ac.switch.utility.HPCALL.statenum": 1,
                           "electrical.ac.switch.utility.BLR.state": False})
    sent = _by_topic(out)
    assert sent["pivac/state/electrical/ac/switch/utility/HPCALL/state"] == "ON"
    assert sent["pivac/state/electrical/ac/switch/utility/BLR/state"] == "OFF"
    assert counts["entities"] == 2
    assert "homeassistant/binary_sensor/pivac/electrical_ac_switch_utility_hpcall_state/config" in sent


def test_airmaster_readings_are_left_to_the_units():
    # Each unit reports to Home Assistant itself; only LoopDelta's values pass.
    _, out, counts = _run({
        "environment.inside.hvac.ah.mbr.water.supply.temperature": 320.4,
        "environment.inside.hvac.ah.mbr.call.w1": 1,
        "environment.inside.hvac.ah.mbr.fan.airflow": 250,
        "environment.inside.hvac.ah.mbr.water.deltaT": -3.48,
        "environment.inside.hvac.ah.mbr.water.flowing": 1,
    })
    sent = _by_topic(out)
    assert counts["entities"] == 2
    assert sent["pivac/state/environment/inside/hvac/ah/mbr/water/deltaT"] == "-6.3"
    assert sent["pivac/state/environment/inside/hvac/ah/mbr/water/flowing"] == "ON"


def test_chiller_raw_registers_and_unknown_paths_are_not_published():
    _, out, counts = _run({"hvac.chiller.chiltrix.raw.r210": 123,
                           "navigation.position": {"latitude": 1, "longitude": 2},
                           "environment.inside.thermostat.KITCHEN.redlinkid": "7718216",
                           "some.new.path": 1})
    assert counts["entities"] == 0
    assert not [t for t, _, _ in out if "/state/" in t]


def test_chiller_mode_is_named():
    _, out, _ = _run({"hvac.chiller.chiltrix.operatingMode": 1})
    assert _by_topic(out)["pivac/state/hvac/chiller/chiltrix/operatingMode"] == "heat"


def test_emporia_circuits_group_by_panel():
    _, out, _ = _run({"electrical.emporia.house.hall_sub_panel": 1515.3,
                      "electrical.emporia.apartment.main": 621})
    sent = _by_topic(out)
    assert sent["pivac/state/electrical/emporia/house/hall_sub_panel"] == "1515"
    cfg = json.loads(sent["homeassistant/sensor/pivac/electrical_emporia_house_hall_sub_panel/config"])
    assert cfg["name"] == "Hall sub panel"
    assert cfg["device"]["name"] == "House power"
    assert cfg["device_class"] == "power"


def test_water_meter_total_feeds_the_water_dashboard():
    _, out, _ = _run({"environment.water.domestic.consumption": 68002.5})
    cfg = json.loads(_by_topic(out)[
        "homeassistant/sensor/pivac/environment_water_domestic_consumption/config"])
    assert cfg["device_class"] == "water"
    assert cfg["state_class"] == "total_increasing"
    assert cfg["unit_of_measurement"] == "gal"


def test_alert_is_a_problem_sensor_with_its_message():
    _, out, _ = _run({
        "notifications.pivac.chiltrix_zero_flow":
            {"state": "alarm", "method": ["visual"], "message": "no flow"},
        "notifications.pivac.redlink_stale": {"state": "normal", "method": [], "message": ""},
    })
    sent = _by_topic(out)
    assert sent["pivac/state/notifications/pivac/chiltrix_zero_flow"] == "ON"
    assert sent["pivac/state/notifications/pivac/redlink_stale"] == "OFF"
    assert json.loads(sent["pivac/attr/notifications/pivac/chiltrix_zero_flow"]) == {
        "state": "alarm", "message": "no flow"}
    cfg = json.loads(sent["homeassistant/binary_sensor/pivac/"
                          "notifications_pivac_chiltrix_zero_flow/config"])
    assert cfg["device_class"] == "problem"
    assert cfg["json_attributes_topic"] == "pivac/attr/notifications/pivac/chiltrix_zero_flow"


def test_stale_value_is_not_published():
    # Signal K holds a dead path at its last value; Home Assistant must see it lapse.
    _, out, counts = _run({"environment.inside.hvac.IN.temperature": 322.7}, age=301)
    assert counts["entities"] == 0 and out == []


def test_discovery_is_retained_and_state_is_not():
    _, out, _ = _run({"electrical.ac.arduinoThermPSI.psi": 22.9})
    retained = {t: r for t, _, r in out}
    assert retained["homeassistant/sensor/pivac/electrical_ac_arduinothermpsi_psi/config"] is True
    assert retained["pivac/state/electrical/ac/arduinoThermPSI/psi"] is False


def test_unchanged_value_waits_for_the_republish_interval():
    values = {"electrical.ac.arduinoThermPSI.psi": 22.9}
    bridge, out, _ = _run(values)
    del out[:]
    assert bridge.cycle(_tree(values), NOW + 5)["published"] == 0 and out == []
    # A changed value goes out at once.
    assert bridge.cycle(_tree({"electrical.ac.arduinoThermPSI.psi": 23.4}), NOW + 10)["published"] == 1
    # A steady one goes out again before expire_after can lapse.
    del out[:]
    tree = _tree({"electrical.ac.arduinoThermPSI.psi": 23.4})
    tree["electrical"]["ac"]["arduinoThermPSI"]["psi"]["timestamp"] = _stamp(-75)
    assert bridge.cycle(tree, NOW + 75)["published"] == 1
    assert [t for t, _, _ in out] == ["pivac/state/electrical/ac/arduinoThermPSI/psi"]


def test_reset_announces_everything_again():
    values = {"electrical.ac.arduinoThermPSI.psi": 22.9}
    bridge, out, _ = _run(values)
    del out[:]
    bridge.reset()
    counts = bridge.cycle(_tree(values), NOW + 1)
    assert counts["announced"] == 1 and counts["published"] == 1


def test_config_labels_exclude_and_remove():
    config = {"labels": {"DSTRS_FAM_ROOM": "Family room"},
              "exclude": [r"electrical\.emporia\.apartment\..*"],
              "remove": ["hvac.boiler.sentry.gasInputValue"]}
    _, out, counts = _run({"environment.inside.thermostat.DSTRS_FAM_ROOM.state": "heat",
                           "electrical.emporia.apartment.main": 621,
                           "hvac.boiler.sentry.gasInputValue": 0}, config)
    sent = _by_topic(out)
    assert counts["entities"] == 1
    cfg = json.loads(sent["homeassistant/sensor/pivac/"
                          "environment_inside_thermostat_dstrs_fam_room_state/config"])
    assert cfg["device"]["name"] == "Family room thermostat"
    # An empty retained config deletes the entity in Home Assistant.
    assert sent["homeassistant/sensor/pivac/hvac_boiler_sentry_gasinputvalue/config"] == ""


_ZONE = {"environment.inside.thermostat.MASTER_BR.mode": "heat",
         "environment.inside.thermostat.MASTER_BR.state": "heat",
         "environment.inside.thermostat.MASTER_BR.temperature": 295.93,
         "environment.inside.thermostat.MASTER_BR.heatset": 73,
         "environment.inside.thermostat.MASTER_BR.coolset": 77}


def test_no_climate_entity_unless_control_is_on():
    _, out, _ = _run(_ZONE)
    assert not [t for t, _, _ in out if "/climate/" in t]
    assert _by_topic(out)["pivac/state/environment/inside/thermostat/MASTER_BR/mode"] == "heat"


def test_climate_entity_reads_the_sensor_topics_and_commands_redlink():
    _, out, _ = _run(_ZONE, {"thermostat_control": True, "setpoint_max": 78})
    sent = _by_topic(out)
    cfg = json.loads(sent["homeassistant/climate/pivac/master_br/config"])
    assert cfg["name"] is None
    assert cfg["device"]["identifiers"] == ["pivac_thermostat_master_br"]
    assert cfg["modes"] == ["off", "heat", "cool"]
    assert cfg["temperature_low_command_topic"] == "pivac/cmd/thermostat/MASTER_BR/heatset"
    assert cfg["temperature_high_state_topic"] == "pivac/climate/MASTER_BR/high"
    assert cfg["temperature_unit"] == "F"
    assert cfg["max_temp"] == 78 and cfg["min_temp"] == 55
    assert cfg["mode_state_topic"] == "pivac/state/environment/inside/thermostat/MASTER_BR/mode"
    assert cfg["temperature_command_topic"] == "pivac/cmd/thermostat/MASTER_BR/temperature"
    assert cfg["mode_command_topic"] == "pivac/cmd/thermostat/MASTER_BR/mode"
    # In heat the pair is cleared first and the single target goes last:
    # Home Assistant keeps whichever set it heard last.
    assert [(t, p) for t, p, _ in out if t.startswith("pivac/climate/")] == [
        ("pivac/climate/MASTER_BR/low", "None"), ("pivac/climate/MASTER_BR/high", "None"),
        ("pivac/climate/MASTER_BR/target", "73.0")]
    retained = {t: r for t, _, r in out}
    assert retained["homeassistant/climate/pivac/master_br/config"] is True


def test_climate_target_is_the_cool_setpoint_in_cool():
    values = dict(_ZONE)
    values["environment.inside.thermostat.MASTER_BR.mode"] = "cool"
    _, out, _ = _run(values, {"thermostat_control": True})
    assert _by_topic(out)["pivac/climate/MASTER_BR/target"] == "77.0"


def test_auto_publishes_the_pair_and_clears_the_single_target():
    values = dict(_ZONE)
    values["environment.inside.thermostat.MASTER_BR.mode"] = "auto"
    bridge, out, _ = _run(values, {"thermostat_control": True})
    assert [(t, p) for t, p, _ in out if t.startswith("pivac/climate/")] == [
        ("pivac/climate/MASTER_BR/target", "None"), ("pivac/climate/MASTER_BR/low", "73.0"),
        ("pivac/climate/MASTER_BR/high", "77.0")]
    # Unchanged, nothing is sent until the republish interval; then all three.
    del out[:]
    bridge.cycle(_tree(values), NOW + 5)
    assert not [t for t, _, _ in out if t.startswith("pivac/climate/")]


def test_auto_is_offered_as_heat_cool_where_redlink_allows_it():
    packages = {"pivac.RedLink": {"commands": {
        "setpoint_max": 80, "zone_modes": {"KITCHEN": [False, "heat", "cool", "auto"]}}}}
    config = ham.control_config({"thermostat_control": True}, packages)
    assert config["setpoint_max"] == 80
    kitchen = ham.climate_discovery("KITCHEN", ham.DEFAULT_LABELS, config)
    assert kitchen["modes"] == ["off", "heat", "cool", "heat_cool"]
    assert kitchen["max_temp"] == 80
    assert ham.climate_discovery("KIDS_ROOM", ham.DEFAULT_LABELS, config)["modes"] == [
        "off", "heat", "cool"]
    # A value set in the bridge's own block wins.
    assert ham.control_config({"setpoint_max": 78}, packages)["setpoint_max"] == 78


def test_command_topics_match_the_redlink_listener():
    from pivac import redlink_commands
    cfg = ham.climate_discovery("KIDS_ROOM", ham.DEFAULT_LABELS, {})
    assert redlink_commands.parse(cfg["temperature_command_topic"], b"70") == (
        "KIDS_ROOM", "temperature", 70.0)
    assert redlink_commands.parse(cfg["mode_command_topic"], b"heat") == (
        "KIDS_ROOM", "mode", "heat")
    assert redlink_commands.parse(cfg["temperature_low_command_topic"], b"70") == (
        "KIDS_ROOM", "heatset", 70.0)
    assert redlink_commands.parse(cfg["temperature_high_command_topic"], b"76") == (
        "KIDS_ROOM", "coolset", 76.0)


def test_every_rule_names_a_known_kind_and_device():
    for pattern, spec in ham.RULES:
        if spec is None:
            continue
        assert spec["kind"] in ham.KINDS, pattern
        assert spec.get("name") and spec.get("device") and spec.get("device_name"), pattern


def test_provider_gets_nothing_back(monkeypatch):
    # Under pivac-provider.py the module must send nothing to Signal K.
    monkeypatch.setattr(ham, "_fetch", lambda url, timeout: _tree(
        {"electrical.ac.arduinoThermPSI.psi": 22.9}))
    assert ham.status({"dry_run": True}, "signalk") is None
    assert ham.status({"dry_run": True})["entities"] == 1


# ---- the broker connection, against a minimal in-process MQTT 3.1.1 broker ----

def _read_packet(conn):
    head = conn.recv(1)
    if not head:
        return None, None
    length, shift = 0, 0
    while True:
        b = conn.recv(1)[0]
        length |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80:
            break
    body = b""
    while len(body) < length:
        body += conn.recv(length - len(body))
    return head[0], body


def _broker(server, seen, stop):
    conn, _ = server.accept()
    conn.settimeout(5)
    try:
        while not stop.is_set():
            head, body = _read_packet(conn)
            if head is None:
                return
            kind = head >> 4
            if kind == 1:                                   # CONNECT
                conn.sendall(b"\x20\x02\x00\x00")
            elif kind == 8:                                 # SUBSCRIBE
                conn.sendall(b"\x90\x03" + body[:2] + b"\x00")
            elif kind == 12:                                # PINGREQ
                conn.sendall(b"\xd0\x00")
            elif kind == 3:                                 # PUBLISH
                qos = (head >> 1) & 3
                n = int.from_bytes(body[:2], "big")
                topic = body[2:2 + n].decode()
                rest = body[2 + n:]
                if qos:
                    conn.sendall(b"\x40\x02" + rest[:2])
                    rest = rest[2:]
                seen.append((topic, rest.decode(), bool(head & 1)))
    except (socket.timeout, OSError):
        pass
    finally:
        conn.close()


def test_connects_announces_and_publishes_through_a_broker(monkeypatch):
    pytest.importorskip("paho.mqtt.client")
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    seen, stop = [], threading.Event()
    threading.Thread(target=_broker, args=(server, seen, stop), daemon=True).start()

    monkeypatch.setattr(ham, "_fetch", lambda url, timeout: _tree(
        {"electrical.ac.switch.utility.BLR.state": True}))
    monkeypatch.setattr(ham.time, "time", lambda: NOW)
    monkeypatch.setattr(ham, "_state",
                        {"client": None, "bridge": None, "connected": False, "reset": False})
    config = {"mqtt": {"host": "127.0.0.1", "port": server.getsockname()[1],
                       "username": "pivac", "password": "x"}}
    try:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            ham.status(config, "signalk")
            if any("/state/" in t for t, _, _ in seen):
                break
            time.sleep(0.05)
    finally:
        stop.set()
        if ham._state["client"]:
            ham._state["client"].loop_stop()
            ham._state["client"].disconnect()
        server.close()

    sent = {t: (p, r) for t, p, r in seen}
    assert sent["pivac/bridge/status"] == ("online", True)
    assert sent["pivac/state/electrical/ac/switch/utility/BLR/state"] == ("ON", False)
    payload, retained = sent["homeassistant/binary_sensor/pivac/"
                             "electrical_ac_switch_utility_blr_state/config"]
    assert retained and json.loads(payload)["name"] == "BLR"


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
