# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""pivac.HomeAssistantMQTT — pivac's values as Home Assistant entities over MQTT.

A derived module: it reads what the other pivac modules have already published
to Signal K and republishes it to an MQTT broker, with a Home Assistant
discovery message per entity.  Entities then appear in Home Assistant with
names, units and device classes and need no YAML there.  Signal K, InfluxDB and
Grafana are untouched; this is a second output beside them.

Why a bridge off Signal K and not a second output in every provider: one
process holds one broker connection, the twenty-odd running services do not
change, and the cloud sources (RedLink, Emporia) keep their single poller.
Home Assistant's own Honeywell integration uses the library `pivac.RedLink`
uses, and two pollers double the calls against a rate limit that already
trips.

What is published is decided by RULES below: a path that matches no rule is
not published, so a new diagnostic path does not become an entity by accident.
A rule is a regular expression on the full Signal K path and a description of
the entity.  The air-handler units' own readings (`...hvac.ah.<zone>.*`) are
left out because each AirMaster unit reports to Home Assistant itself, and two
sources would create every entity twice; only the gated delta-T and flow that
`pivac.LoopDelta` derives are taken from that subtree.

Units.  Signal K holds temperatures in kelvin.  They go out in degrees Celsius
with device class `temperature`, which Home Assistant converts to the unit
system it is set to.  A temperature DIFFERENCE must not take that conversion
(it would add 32), so delta-T goes out already in degrees Fahrenheit with no
device class.

Staleness.  Signal K holds a path at its last value for ever, so a value whose
timestamp is older than `max_age_s` is not published.  Each entity carries
`expire_after`, so Home Assistant shows it unavailable once the publishes stop.
The broker's last-will message marks every entity unavailable at once if this
process dies.

Topics, under `base_topic` (default `pivac`):

    pivac/bridge/status                    online | offline (retained, last will)
    pivac/state/<path with / for .>        the value
    pivac/attr/<path with / for .>         JSON attributes (alerts only)
    homeassistant/<component>/pivac/<id>/config    discovery (retained)

Thermostat control.  With `thermostat_control: true` each thermostat also gets
a `climate` entity, whose setpoint and mode commands go to

    pivac/cmd/thermostat/<ZONE>/temperature | heatset | coolset | mode

where `pivac.RedLink` picks them up (pivac/redlink_commands.py).  This module
only announces the entity and publishes its target; it carries out nothing.

Needs `paho-mqtt` 2.x in the pivac venv, and a broker login in
/etc/pivac/config.yml on the Pi, never in the repo.
"""
import json
import logging
import re
import time
import urllib.request
from datetime import datetime

logger = logging.getLogger(__name__)

_DEFAULT_URL = "http://localhost:3000/signalk/v1/api/vessels/self"

# Entity kinds: Home Assistant component and attributes, and the conversion
# from the Signal K value.  `conv` is applied before rounding to `digits`.
KINDS = {
    "temp_k": dict(component="sensor", device_class="temperature", unit="°C",
                   state_class="measurement", conv=lambda v: v - 273.15, digits=2),
    "temp_f": dict(component="sensor", device_class="temperature", unit="°F",
                   state_class="measurement", digits=1),
    # A difference in kelvin times 9/5 is the difference in Fahrenheit.  No
    # device class, or Home Assistant would apply the absolute conversion.
    "delta_k": dict(component="sensor", unit="°F", state_class="measurement",
                    conv=lambda v: v * 1.8, digits=1, icon="mdi:thermometer-lines"),
    "humidity_ratio": dict(component="sensor", device_class="humidity", unit="%",
                           state_class="measurement", conv=lambda v: v * 100.0, digits=0),
    "psi": dict(component="sensor", device_class="pressure", unit="psi",
                state_class="measurement", digits=1),
    "power_w": dict(component="sensor", device_class="power", unit="W",
                    state_class="measurement", digits=0),
    "flow_gpm": dict(component="sensor", device_class="volume_flow_rate", unit="gal/min",
                     state_class="measurement", digits=2),
    "flow_lpm": dict(component="sensor", device_class="volume_flow_rate", unit="L/min",
                     state_class="measurement", digits=1),
    "water_total_gal": dict(component="sensor", device_class="water", unit="gal",
                            state_class="total_increasing", digits=1),
    "gallons": dict(component="sensor", unit="gal", state_class="measurement",
                    digits=1, icon="mdi:water"),
    "duration_s": dict(component="sensor", device_class="duration", unit="s",
                       state_class="measurement", digits=0),
    "freq_hz": dict(component="sensor", device_class="frequency", unit="Hz",
                    state_class="measurement", digits=0),
    "current_a": dict(component="sensor", device_class="current", unit="A",
                      state_class="measurement", digits=1),
    "number": dict(component="sensor", state_class="measurement", digits=3),
    "text": dict(component="sensor"),
    "bool": dict(component="binary_sensor"),
    # A Signal K notification: on while its state is anything but `normal`.
    "problem": dict(component="binary_sensor", device_class="problem"),
}

# Chiltrix register 141, from pivac.ChiltrixModbus.
CHILLER_MODES = {0: "cool", 1: "heat", 2: "DHW", 3: "cool + DHW", 4: "heat + DHW"}

# Friendly names for path segments.  A segment with no entry is shown with
# underscores as spaces and the first letter capitalised.  `labels:` in the
# config adds to and overrides these.
DEFAULT_LABELS = {
    "DSTRS_FAM_ROOM": "Downstairs family room",
    "KIDS_ROOM": "Kids room",
    "MASTER_BR": "Master bedroom",
    "GREAT_ROOM": "Great room",
    "KITCHEN": "Kitchen",
    "mbr": "Master bedroom",
    "greatroom": "Great room",
    "utility": "Utility",
    "kids": "Kids room",
    "kitchen": "Kitchen",
    "IN": "IN", "OUT": "OUT", "UBT": "UBT", "LBT": "LBT",
    "LOOPA_SUP": "Loop A supply", "LOOPA_RET": "Loop A return",
    "LOOPB_SUP": "Loop B supply", "LOOPB_RET": "Loop B return",
    "LOOPA": "Loop A", "LOOPB": "Loop B", "primary": "Primary loop",
    "house": "House", "apartment": "Apartment", "dhw": "DHW",
}

_TH = r"environment\.inside\.thermostat\.(?P<z>[A-Z0-9_]+)\."
_HV = r"environment\.inside\.hvac\."
_CH = r"hvac\.chiller\.chiltrix\."
_BO = r"hvac\.boiler\.sentry\."
_TH_DEV = dict(device="thermostat_{z}", device_name="{z_label} thermostat")
_LOOP = dict(device="hydronic", device_name="Hydronic loop")
_AH = dict(device="air_handlers", device_name="Air handler coils")
_CHD = dict(device="chiller", device_name="Chiller")
_BOD = dict(device="boiler", device_name="Boiler")
_DW = dict(device="domestic_water", device_name="Domestic water")
_DIAG = dict(category="diagnostic")

# (pattern, spec).  The first match wins; a spec of None excludes the path.
# In `name`, `device` and `device_name`, `{g}` is a named group from the
# pattern and `{g_label}` its friendly name.
RULES = [
    # Thermostats (pivac.RedLink).  Setpoints are in degrees F as RedLink gives them.
    (_TH + r"temperature", dict(kind="temp_k", name="Temperature", **_TH_DEV)),
    (_TH + r"humidity", dict(kind="humidity_ratio", name="Humidity", **_TH_DEV)),
    (_TH + r"heatset", dict(kind="temp_f", name="Heat setpoint", digits=0, **_TH_DEV)),
    (_TH + r"coolset", dict(kind="temp_f", name="Cool setpoint", digits=0, **_TH_DEV)),
    (_TH + r"state", dict(kind="text", name="State", icon="mdi:hvac", **_TH_DEV)),
    (_TH + r"mode", dict(kind="text", name="Mode", icon="mdi:thermostat", **_TH_DEV)),
    (r"environment\.inside\.thermostat\.redlink\.consecutiveErrors",
     dict(kind="number", name="RedLink consecutive errors", digits=0,
          device="pivac", device_name="pivac", **_DIAG)),
    (r"environment\.inside\.thermostat\.redlink\.lastErrorType",
     dict(kind="text", name="RedLink last error", device="pivac", device_name="pivac", **_DIAG)),
    (r"environment\.outside\.thermostat\.temperature",
     dict(kind="temp_k", name="Temperature", device="outdoor", device_name="Outdoor")),
    (r"environment\.outside\.thermostat\.humidity",
     dict(kind="humidity_ratio", name="Humidity", device="outdoor", device_name="Outdoor")),

    # Air-handler coils: only what pivac.LoopDelta derives.  The rest of the
    # subtree comes to Home Assistant from the AirMaster units themselves.
    (_HV + r"ah\.(?P<z>\w+)\.(?P<side>water|air)\.deltaT",
     dict(kind="delta_k", name="{z_label} {side} ΔT", **_AH)),
    (_HV + r"ah\.(?P<z>\w+)\.(?P<side>water|air)\.flowing",
     dict(kind="bool", name="{z_label} {side} flowing", device_class="running", **_AH)),
    (_HV + r"ah\..*", None),

    # Hydronic loop: 1-Wire probes, gated loop delta-T, pressures.
    (_HV + r"dhw\.recirc\.temperature",
     dict(kind="temp_k", name="Recirculation temperature",
          device="dhw", device_name="Domestic hot water")),
    (_HV + r"(?P<p>\w+)\.temperature", dict(kind="temp_k", name="{p_label} temperature", **_LOOP)),
    (_HV + r"(?P<p>\w+)\.deltaT", dict(kind="delta_k", name="{p_label} ΔT", **_LOOP)),
    (_HV + r"(?P<p>\w+)\.flowing",
     dict(kind="bool", name="{p_label} flowing", device_class="running", **_LOOP)),
    # The two names are inverted by legacy: arduinoThermPSI is the boiler loop,
    # arduinoPSI the potable DHW side.
    (r"electrical\.ac\.arduinoThermPSI\.psi", dict(kind="psi", name="Pressure", **_LOOP)),
    (r"electrical\.ac\.arduinoPSI\.psi",
     dict(kind="psi", name="Pressure", device="dhw", device_name="Domestic hot water")),

    # Control relays (pivac.GPIO).  `.statenum` duplicates `.state`.
    (r"electrical\.ac\.switch\.utility\.(?P<r>\w+)\.state",
     dict(kind="bool", name="{r}", device="relays", device_name="Control relays")),
    (r"electrical\.ac\.switch\..*\.statenum", None),

    # Emporia circuits, in watts.
    (r"electrical\.emporia\.(?P<panel>\w+)\.(?P<c>\w+)",
     dict(kind="power_w", name="{c_label}", device="power_{panel}",
          device_name="{panel_label} power")),

    # Water.
    (r"environment\.water\.domestic\.flowRate", dict(kind="flow_gpm", name="Flow", **_DW)),
    (r"environment\.water\.domestic\.consumption",
     dict(kind="water_total_gal", name="Meter total", **_DW)),
    (r"environment\.water\.domestic\.flowing",
     dict(kind="bool", name="Flowing", device_class="running", **_DW)),
    (r"environment\.water\.domestic\.runDuration",
     dict(kind="duration_s", name="Draw duration", **_DW)),
    (r"environment\.water\.domestic\.runVolume", dict(kind="gallons", name="Draw volume", **_DW)),
    (r"environment\.water\.irrigation\.flowRate",
     dict(kind="flow_gpm", name="Flow", device="irrigation", device_name="Irrigation")),
    (r"environment\.water\.irrigation\.active",
     dict(kind="bool", name="Active", device_class="running",
          device="irrigation", device_name="Irrigation")),

    # Chiller (pivac.ChiltrixModbus).  The raw register dump stays in InfluxDB.
    (_CH + r"raw\..*", None),
    (_CH + r"switchOn", dict(kind="bool", name="Switched on", device_class="power", **_CHD)),
    (_CH + r"operatingMode",
     dict(kind="text", name="Mode", states=CHILLER_MODES, icon="mdi:heat-pump", **_CHD)),
    (_CH + r"(?P<t>cooling|heating|dhw)Target", dict(kind="temp_k", name="{t_label} target", **_CHD)),
    (_CH + r"ambientTemp", dict(kind="temp_k", name="Ambient temperature", **_CHD)),
    (_CH + r"outletTemp", dict(kind="temp_k", name="Outlet temperature", **_CHD)),
    (_CH + r"inletTemp", dict(kind="temp_k", name="Inlet temperature", **_CHD)),
    (_CH + r"evaporatorDelta", dict(kind="delta_k", name="Water ΔT", **_CHD)),
    (_CH + r"waterFlow", dict(kind="flow_lpm", name="Water flow", **_CHD)),
    (_CH + r"startupFlow", dict(kind="flow_lpm", name="Startup flow", **_CHD)),
    (_CH + r"compressorHz", dict(kind="freq_hz", name="Compressor speed", **_CHD)),
    (_CH + r"inputCurrent", dict(kind="current_a", name="Input current", **_CHD)),
    (_CH + r"runDuration", dict(kind="duration_s", name="Run duration", **_CHD)),
    (_CH + r"faultCode", dict(kind="number", name="Fault code", digits=0,
                              icon="mdi:alert-circle-outline", **_CHD)),
    (_CH + r"(?P<m>heating|dhw)AuMode",
     dict(kind="number", name="{m_label} AU mode", digits=0, **_CHD, **_DIAG)),
    (_CH + r"registerCount",
     dict(kind="number", name="Registers read", digits=0, **_CHD, **_DIAG)),

    # Boiler (pivac.Sentry reads the display, in degrees F).
    (_BO + r"waterTemp", dict(kind="temp_f", name="Water temperature", digits=0, **_BOD)),
    (_BO + r"outdoorTemp", dict(kind="temp_f", name="Outdoor temperature", digits=0, **_BOD)),
    (_BO + r"gasInputValue", dict(kind="number", name="Gas input", digits=0, icon="mdi:fire", **_BOD)),
    (_BO + r"status", dict(kind="text", name="Status", icon="mdi:water-boiler", **_BOD)),
    (_BO + r"burnerOn", dict(kind="bool", name="Burner", device_class="heat", **_BOD)),
    (_BO + r"circOn", dict(kind="bool", name="Circulator", device_class="running", **_BOD)),
    (_BO + r"circAuxOn", dict(kind="bool", name="Aux circulator", device_class="running", **_BOD)),
    (_BO + r"dhwPriority", dict(kind="bool", name="DHW priority", **_BOD)),
    (_BO + r"thermostatDemand", dict(kind="bool", name="Thermostat demand", **_BOD)),
    (_BO + r"(?P<d>decodeMisses|decodeMargin|registrationX|registrationY|registrationScore)",
     dict(kind="number", name="Reader {d}", **_BOD, **_DIAG)),

    # Grafana alert rules (pivac.GrafanaAlerts).
    (r"notifications\.pivac\.(?P<uid>\w+)",
     dict(kind="problem", name="{uid_label}", device="alerts", device_name="pivac alerts")),
]
_COMPILED = [(re.compile(p + r"\Z"), spec) for p, spec in RULES]


def label(segment, labels):
    """A path segment's friendly name."""
    if segment in labels:
        return labels[segment]
    text = segment.replace("_", " ").strip()
    return text[:1].upper() + text[1:]


def slug(text):
    """Lower-case identifier safe in a topic and a unique_id."""
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def match(path, rules=None, labels=None):
    """The entity description for a Signal K path, or None if it is not published.

    Returns the rule's spec merged over its kind, with `name`, `device` and
    `device_name` filled from the pattern's groups."""
    labels = DEFAULT_LABELS if labels is None else labels
    for pattern, spec in (_COMPILED if rules is None else rules):
        m = pattern.match(path)
        if not m:
            continue
        if spec is None:
            return None
        groups = dict(m.groupdict())
        groups.update({"%s_label" % k: label(v, labels) for k, v in m.groupdict().items()})
        entity = dict(KINDS[spec["kind"]])
        entity.update(spec)
        for key in ("name", "device", "device_name"):
            entity[key] = entity[key].format(**groups)
        entity["device"] = slug(entity["device"])
        return entity
    return None


def convert(entity, value):
    """The MQTT payload for a Signal K value, or None when it cannot be stated."""
    kind = entity["kind"]
    if kind == "problem":
        state = value.get("state") if isinstance(value, dict) else None
        if state is None:
            return None
        return "OFF" if state == "normal" else "ON"
    if kind == "bool":
        if isinstance(value, str) or value is None:
            return None
        return "ON" if value else "OFF"
    if kind == "text":
        if "states" in entity:
            try:
                return entity["states"].get(int(value), str(value))
            except (TypeError, ValueError):
                return None
        text = "" if value is None else str(value)
        return text[:255] if text else "none"
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = entity["conv"](value) if "conv" in entity else value
    digits = entity.get("digits", 3)
    number = round(number, digits)
    return str(int(number)) if digits == 0 else str(number)


def attributes(entity, value):
    """JSON attributes for kinds that carry any (an alert's state and message)."""
    if entity["kind"] != "problem" or not isinstance(value, dict):
        return None
    return json.dumps({"state": value.get("state"), "message": value.get("message", "")},
                      sort_keys=True)


def topics(path, entity, base="pivac", discovery="homeassistant"):
    tail = path.replace(".", "/")
    return {
        "state": "%s/state/%s" % (base, tail),
        "attr": "%s/attr/%s" % (base, tail),
        "config": "%s/%s/%s/%s/config" % (discovery, entity["component"], slug(base), slug(path)),
    }


def discovery(path, entity, base="pivac", discovery_prefix="homeassistant", expire_after=600):
    """The Home Assistant discovery payload for one entity."""
    t = topics(path, entity, base, discovery_prefix)
    payload = {
        "name": entity["name"],
        "unique_id": "%s_%s" % (slug(base), slug(path)),
        "state_topic": t["state"],
        "availability_topic": "%s/bridge/status" % base,
        "expire_after": expire_after,
        "device": {
            "identifiers": ["%s_%s" % (slug(base), entity["device"])],
            "name": entity["device_name"],
            "manufacturer": "pivac",
        },
        "origin": {"name": "pivac", "url": "https://github.com/dglcinc/pivac"},
    }
    for src, dst in (("device_class", "device_class"), ("unit", "unit_of_measurement"),
                     ("state_class", "state_class"), ("icon", "icon"),
                     ("category", "entity_category")):
        if entity.get(src):
            payload[dst] = entity[src]
    if entity["component"] == "sensor" and "digits" in entity and "unit" in entity:
        payload["suggested_display_precision"] = min(entity["digits"], 1)
    if entity["kind"] == "problem":
        payload["json_attributes_topic"] = t["attr"]
    return payload


_THERMOSTAT = re.compile(r"environment\.inside\.thermostat\.([A-Z0-9_]+)\.mode\Z")


def climate_setpoints(values, zone):
    """The setpoints a thermostat's card shows, as [(topic tail, payload)] in
    the order to publish them, or None when they are not known.

    Home Assistant keeps either the single target or the low and high pair,
    whichever it heard last, so only the set the mode uses carries values and
    it goes out last: the pair in auto, the single target otherwise (the cool
    setpoint in cool, the heat setpoint in heat and off).  The other set is
    sent first as `None`, which clears it."""
    root = "environment.inside.thermostat.%s." % zone
    heat, cool = values.get(root + "heatset"), values.get(root + "coolset")
    mode = values.get(root + "mode")
    if heat is None or cool is None:
        return None
    heat, cool = str(round(float(heat), 1)), str(round(float(cool), 1))
    if mode == "auto":
        return [("target", "None"), ("low", heat), ("high", cool)]
    return [("low", "None"), ("high", "None"), ("target", cool if mode == "cool" else heat)]


_HA_MODE = {"auto": "heat_cool"}


def zone_modes(config, zone):
    """The modes a thermostat's card offers: `zone_modes` for that zone, or
    `modes`.  They are the lists `pivac.RedLink` accepts, so the card offers
    nothing RedLink would refuse.  A bare `off` in YAML arrives as False."""
    modes = (config.get("zone_modes") or {}).get(zone) or config.get(
        "modes", ["off", "heat", "cool"])
    return ["off" if m is False else str(m) for m in modes]


def control_config(config, packages=None):
    """The bridge's config with the thermostat limits and modes filled in from
    the `commands:` block of `pivac.RedLink`, where they are written once."""
    if packages is None:
        from pivac import get_config
        packages = get_config().get("packages") or {}
    commands = (packages.get("pivac.RedLink") or {}).get("commands") or {}
    merged = dict(config)
    for key in ("modes", "zone_modes", "setpoint_min", "setpoint_max"):
        if key not in merged and key in commands:
            merged[key] = commands[key]
    return merged


def climate_discovery(zone, labels, config, base="pivac"):
    """Discovery payload for one thermostat's `climate` entity.  It reads the
    state topics the sensors already use; only the target is its own topic."""
    state = "%s/state/environment/inside/thermostat/%s/" % (base, zone)
    cmd = "%s/cmd/thermostat/%s/" % (base, zone)
    return {
        # No name: the entity takes the device's.
        "name": None,
        "unique_id": "%s_climate_%s" % (slug(base), slug(zone)),
        "availability_topic": "%s/bridge/status" % base,
        "device": {
            "identifiers": ["%s_thermostat_%s" % (slug(base), slug(zone))],
            "name": "%s thermostat" % label(zone, labels),
            "manufacturer": "pivac",
        },
        "origin": {"name": "pivac", "url": "https://github.com/dglcinc/pivac"},
        "modes": [_HA_MODE.get(m, m) for m in zone_modes(config, zone)],
        "mode_state_topic": state + "mode",
        # The thermostat's auto is Home Assistant's heat_cool: two setpoints.
        # Home Assistant has no emergency-heat mode; show it as heat.
        "mode_state_template":
            "{{ {'emheat': 'heat', 'auto': 'heat_cool'}.get(value, value) }}",
        "mode_command_topic": cmd + "mode",
        "mode_command_template": "{{ 'auto' if value == 'heat_cool' else value }}",
        # In auto the card shows both setpoints and sets each by itself.
        "temperature_low_state_topic": "%s/climate/%s/low" % (base, zone),
        "temperature_low_command_topic": cmd + "heatset",
        "temperature_high_state_topic": "%s/climate/%s/high" % (base, zone),
        "temperature_high_command_topic": cmd + "coolset",
        "action_topic": state + "state",
        "action_template":
            "{{ {'heat': 'heating', 'cool': 'cooling', 'fan': 'fan'}.get(value, 'idle') }}",
        # The temperature sensor's topic is in Celsius; this entity is in Fahrenheit.
        "current_temperature_topic": state + "temperature",
        "current_temperature_template": "{{ (value | float * 1.8 + 32) | round(1) }}",
        "current_humidity_topic": state + "humidity",
        "temperature_state_topic": "%s/climate/%s/target" % (base, zone),
        "temperature_command_topic": cmd + "temperature",
        "temperature_unit": "F",
        "temp_step": 1,
        "precision": 0.5,
        "min_temp": config.get("setpoint_min", 55),
        "max_temp": config.get("setpoint_max", 85),
    }


def _age(stamp, now):
    if not stamp:
        return None
    try:
        return now - datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def leaves(tree, now, max_age_s):
    """Every fresh value in a Signal K tree as {dotted path: value}.

    A value older than max_age_s is left out: Signal K keeps a dead path at its
    last value, and Home Assistant must see that source go unavailable."""
    found = {}

    def walk(node, parts):
        if not isinstance(node, dict):
            return
        if "value" in node and "timestamp" in node:
            age = _age(node["timestamp"], now)
            if age is None or age <= max_age_s:
                found[".".join(parts)] = node["value"]
            return
        for key, child in node.items():
            walk(child, parts + [key])

    walk(tree, [])
    return found


class Bridge:
    """Publishing state across status() calls: what has been announced and
    what was last sent, so a value goes out when it changes and at least every
    `republish_s`, which keeps `expire_after` from lapsing on a steady value."""

    def __init__(self, publish, config=None, rules=None):
        config = config or {}
        self.publish = publish            # publish(topic, payload, retain)
        self.config = config
        self.base = config.get("base_topic", "pivac")
        self.prefix = config.get("discovery_prefix", "homeassistant")
        self.max_age_s = config.get("max_age_s", 300)
        self.expire_after = config.get("expire_after", 600)
        self.republish_s = config.get("republish_s", 60)
        self.labels = dict(DEFAULT_LABELS)
        self.labels.update(config.get("labels") or {})
        self.exclude = [re.compile(p + r"\Z") for p in config.get("exclude") or []]
        self.rules = rules
        self.announced = set()
        self.sent = {}                    # topic -> (payload, time)
        self.removed = False
        self.remove = config.get("remove") or []

    def reset(self):
        """Forget what was sent, so the next cycle announces and publishes
        everything.  Called when the broker connection or Home Assistant
        itself comes back."""
        self.announced.clear()
        self.sent.clear()
        self.removed = False

    def _send(self, topic, payload, now):
        last = self.sent.get(topic)
        if last and last[0] == payload and now - last[1] < self.republish_s:
            return 0
        self.publish(topic, payload, False)
        self.sent[topic] = (payload, now)
        return 1

    def cycle(self, tree, now):
        """Publish one Signal K snapshot.  Returns counts for the log."""
        counts = {"entities": 0, "announced": 0, "published": 0}
        if not self.removed:
            # An empty retained config deletes the entity in Home Assistant.
            for path in self.remove:
                for component in ("sensor", "binary_sensor"):
                    topic = "%s/%s/%s/%s/config" % (self.prefix, component,
                                                     slug(self.base), slug(path))
                    self.publish(topic, "", True)
            self.removed = True
        fresh = leaves(tree, now, self.max_age_s)
        for path, value in sorted(fresh.items()):
            if path in self.remove or any(p.match(path) for p in self.exclude):
                continue
            entity = match(path, self.rules, self.labels)
            if entity is None:
                continue
            payload = convert(entity, value)
            if payload is None:
                continue
            counts["entities"] += 1
            t = topics(path, entity, self.base, self.prefix)
            if path not in self.announced:
                self.publish(t["config"], json.dumps(
                    discovery(path, entity, self.base, self.prefix, self.expire_after),
                    sort_keys=True), True)
                self.announced.add(path)
                counts["announced"] += 1
            attr = attributes(entity, value)
            if attr is not None:
                self._send(t["attr"], attr, now)
            counts["published"] += self._send(t["state"], payload, now)
        if self.config.get("thermostat_control"):
            self._climates(fresh, now, counts)
        return counts

    def _climates(self, values, now, counts):
        """Announce a climate entity per thermostat and publish its target."""
        for path in sorted(values):
            m = _THERMOSTAT.match(path)
            if not m:
                continue
            zone = m.group(1)
            key = "climate:" + zone
            if key not in self.announced:
                topic = "%s/climate/%s/%s/config" % (self.prefix, slug(self.base), slug(zone))
                self.publish(topic, json.dumps(
                    climate_discovery(zone, self.labels, self.config, self.base),
                    sort_keys=True), True)
                self.announced.add(key)
                counts["announced"] += 1
            setpoints = climate_setpoints(values, zone)
            if setpoints is None:
                continue
            # All three go together and in order, when any is due.
            last = self.sent.get(key)
            if last and last[0] == setpoints and now - last[1] < self.republish_s:
                continue
            for tail, payload in setpoints:
                self.publish("%s/climate/%s/%s" % (self.base, zone, tail), payload, False)
            self.sent[key] = (setpoints, now)


# One broker connection and one Bridge for the life of the daemon.
_state = {"client": None, "bridge": None, "connected": False, "reset": False}


def _connect(config):
    """Open the broker connection with paho's background loop.  paho
    reconnects by itself; on_connect asks for a full re-announce each time."""
    import paho.mqtt.client as mqtt

    mq = config["mqtt"]
    base = config.get("base_topic", "pivac")
    prefix = config.get("discovery_prefix", "homeassistant")
    status_topic = "%s/bridge/status" % base
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=mq.get("client_id", "pivac-bridge"))
    if mq.get("username"):
        client.username_pw_set(mq["username"], mq.get("password"))
    client.will_set(status_topic, "offline", qos=1, retain=True)

    def on_connect(cl, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            logger.warning("MQTT broker refused the connection: %s", reason_code)
            return
        logger.warning("Connected to MQTT broker %s:%s", mq["host"], mq.get("port", 1883))
        cl.publish(status_topic, "online", qos=1, retain=True)
        # Home Assistant announces itself here when it starts; entities it
        # forgot over a restart need their states again.
        cl.subscribe("%s/status" % prefix)
        _state["connected"] = True
        _state["reset"] = True

    def on_disconnect(cl, userdata, flags, reason_code, properties):
        _state["connected"] = False
        logger.warning("MQTT broker connection lost: %s", reason_code)

    def on_message(cl, userdata, msg):
        if msg.payload == b"online":
            _state["reset"] = True

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=60)
    client.connect_async(mq["host"], mq.get("port", 1883), keepalive=mq.get("keepalive", 60))
    client.loop_start()
    return client


def _fetch(url, timeout):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        logger.warning("HomeAssistantMQTT could not read %s (%s)", url, exc)
        return None


def status(config={}, output="default"):
    """One cycle: read Signal K, publish to the broker.

    Returns None under the provider (nothing goes back to Signal K).  Run
    standalone it returns the counts, and with `dry_run: true` or no `mqtt:`
    block it connects to nothing and returns what it would publish."""
    tree = _fetch(config.get("sk_url", _DEFAULT_URL), config.get("request_timeout", 5))
    now = time.time()

    if config.get("dry_run") or not config.get("mqtt"):
        out = []
        bridge = Bridge(lambda topic, payload, retain: out.append((topic, payload, retain)),
                        control_config(config))
        counts = bridge.cycle(tree or {}, now)
        counts["messages"] = out
        return None if output == "signalk" else counts

    if _state["client"] is None:
        _state["client"] = _connect(config)
        client = _state["client"]
        _state["bridge"] = Bridge(
            lambda topic, payload, retain: client.publish(topic, payload, qos=0, retain=retain),
            control_config(config))
    if tree is None or not _state["connected"]:
        return None
    bridge = _state["bridge"]
    if _state["reset"]:
        _state["reset"] = False
        bridge.reset()
    counts = bridge.cycle(tree, now)
    if counts["announced"]:
        logger.warning("HomeAssistantMQTT announced %d entities (%d in all)",
                       counts["announced"], counts["entities"])
    return None if output == "signalk" else counts
