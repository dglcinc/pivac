# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""pivac.HomeAssistantFan — a ceiling fan's state, read from Home Assistant.

Home Assistant holds the one connection to each fan (the Big Ass Fans
integration for the great room Haiku) and makes every change to it.  This
module reads the fan's entities from Home Assistant's REST API each cycle and
publishes them to Signal K, so the fan's speed sits in InfluxDB on the same
time axis as the air handler's return air and the thermostat.

Per fan, under its `sk_path`:

    .speed        0 when off, else the step 1..N (N = 7 on a Haiku)
    .direction    1 forward (air pushed down), 0 reverse
    .auto         1 while the fan's `auto` preset (Auto Comfort) is in force
    .temperature  the fan's own sensor, K           (if `temperature_entity`)
    .occupancy    1 occupied, 0 empty               (if `occupancy_entity`)

A value Home Assistant gives as `unavailable` or `unknown` is left out, so its
path goes stale; a fan whose main entity is unavailable publishes nothing.

Reads only.  The token is a Home Assistant long-lived access token, kept in a
mode 600 file on the Pi named by `token_file` and never in the repo.
"""
import json
import logging
import urllib.request

logger = logging.getLogger(__name__)

_DEFAULT_URL = "http://10.0.0.141"
_MISSING = ("unavailable", "unknown", "", None)

# Fans whose entity was unreadable last cycle, so a change logs once.
_state = {"down": [], "token": None}


def _get(url, token, timeout):
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer %s" % token,
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        logger.debug("HomeAssistantFan could not read %s (%s)", url, exc)
        return None


def _token(config):
    if config.get("token"):
        return config["token"]
    if _state["token"] is None and config.get("token_file"):
        try:
            with open(config["token_file"]) as fh:
                _state["token"] = fh.read().strip()
        except OSError as exc:
            logger.warning("HomeAssistantFan cannot read its token file (%s)", exc)
    return _state["token"] or ""


def fan_values(entity, speeds=None):
    """A `fan.*` state object -> {speed, direction, auto}; {} when the entity
    is missing or unavailable."""
    if not isinstance(entity, dict) or entity.get("state") in _MISSING:
        return {}
    attrs = entity.get("attributes") or {}
    out = {}
    step = attrs.get("percentage_step")
    steps = int(speeds) if speeds else (int(round(100.0 / step)) if step else 0)
    pct = attrs.get("percentage")
    if entity["state"] == "off":
        out["speed"] = 0
    elif pct is not None and steps:
        out["speed"] = int(round(float(pct) * steps / 100.0))
    direction = attrs.get("direction")
    if direction in ("forward", "reverse"):
        out["direction"] = 1 if direction == "forward" else 0
    out["auto"] = 1 if attrs.get("preset_mode") == "auto" else 0
    return out


def temperature_kelvin(entity):
    """A temperature `sensor.*` state object -> K, or None."""
    if not isinstance(entity, dict) or entity.get("state") in _MISSING:
        return None
    try:
        value = float(entity["state"])
    except (TypeError, ValueError):
        return None
    unit = (entity.get("attributes") or {}).get("unit_of_measurement", "")
    if unit == "°F":
        value = (value - 32.0) * 5.0 / 9.0
    elif unit == "K":
        return round(value, 2)
    return round(value + 273.15, 2)


def on_off(entity):
    """A `binary_sensor.*` state object -> 1, 0 or None."""
    if not isinstance(entity, dict) or entity.get("state") not in ("on", "off"):
        return None
    return 1 if entity["state"] == "on" else 0


def status(config={}, output="default"):
    base = config.get("ha_url", _DEFAULT_URL).rstrip("/")
    timeout = float(config.get("request_timeout", 5))
    token = _token(config)

    def read(entity_id):
        return _get("%s/api/states/%s" % (base, entity_id), token, timeout)

    result = {}
    down = []
    for name, fan in sorted((config.get("fans") or {}).items()):
        values = fan_values(read(fan["entity"]), fan.get("speeds"))
        if not values:
            down.append(name)
            continue
        if fan.get("temperature_entity"):
            kelvin = temperature_kelvin(read(fan["temperature_entity"]))
            if kelvin is not None:
                values["temperature"] = kelvin
        if fan.get("occupancy_entity"):
            occupied = on_off(read(fan["occupancy_entity"]))
            if occupied is not None:
                values["occupancy"] = occupied
        for key, value in values.items():
            result["%s.%s" % (fan["sk_path"], key)] = value

    if down != _state["down"]:
        logger.warning("HomeAssistantFan unreadable: %s", ", ".join(down) or "none")
        _state["down"] = down
    if not result:
        return None

    if output != "signalk":
        return result
    from pivac import sk_init_deltas, sk_add_source, sk_add_value
    deltas = sk_init_deltas()
    source = sk_add_source(deltas)
    for path, value in sorted(result.items()):
        sk_add_value(source, path, value)
    return deltas
