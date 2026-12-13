# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""Thermostat commands for pivac.RedLink, received over MQTT.

Home Assistant's thermostat cards publish a setpoint or a mode to

    <base_topic>/cmd/thermostat/<ZONE>/temperature     degrees F
    <base_topic>/cmd/thermostat/<ZONE>/heatset         degrees F
    <base_topic>/cmd/thermostat/<ZONE>/coolset         degrees F
    <base_topic>/cmd/thermostat/<ZONE>/mode            off | heat | cool | auto

and `pivac.RedLink` carries them out on its own Honeywell session.  RedLink
stays the only client of the Honeywell account: Home Assistant's Honeywell
integration uses the same library, and a second poller doubles the calls
against a rate limit that already trips.

A command waits in a queue until RedLink's next cycle, at most a few seconds.
Only the newest command of each kind per zone is kept, so five taps on "+"
make one call.  A command older than `max_age_s` is dropped: if the Honeywell
session is down for an hour, a setpoint asked for then must not arrive when
it returns.

`temperature` is applied to the mode the thermostat is in: the heat setpoint
in heat, the cool setpoint in cool.  A thermostat in auto has both, and takes
`heatset` and `coolset` instead.  The library then does what the thermostat's
own arrows do.  On a schedule it starts a temporary hold that ends at the next
schedule period; in a hold it keeps the hold.

This file imports no network library at load, so its logic tests anywhere.
"""
import logging
import threading
import time

logger = logging.getLogger(__name__)

KINDS = ("temperature", "heatset", "coolset", "mode")
DEFAULT_MODES = ("off", "heat", "cool")


def parse(topic, payload, base="pivac"):
    """(zone, kind, value) for a command message, or None if it is not one."""
    parts = topic.split("/")
    prefix = base.split("/") + ["cmd", "thermostat"]
    if parts[:len(prefix)] != prefix or len(parts) != len(prefix) + 2:
        return None
    zone, kind = parts[-2], parts[-1]
    if kind not in KINDS:
        return None
    text = payload.decode("utf-8", "replace") if isinstance(payload, bytes) else str(payload)
    text = text.strip()
    if kind != "mode":
        try:
            return zone, kind, float(text)
        except ValueError:
            return None
    return zone, kind, text.lower()


class Queue:
    """Pending commands, newest per (zone, kind).  Filled from paho's thread,
    drained from RedLink's."""

    def __init__(self, max_age_s=120):
        self.max_age_s = max_age_s
        self._lock = threading.Lock()
        self._pending = {}

    def put(self, zone, kind, value, now=None):
        with self._lock:
            self._pending[(zone, kind)] = (value, time.time() if now is None else now)

    def drain(self, now=None):
        """Every fresh command, modes before setpoints so a setpoint sent with
        a mode change lands on the new mode.  Stale ones are logged and dropped."""
        now = time.time() if now is None else now
        with self._lock:
            pending, self._pending = self._pending, {}
        out = []
        for (zone, kind), (value, stamp) in pending.items():
            if now - stamp > self.max_age_s:
                logger.warning("RedLink dropped a %s command for %s, %.0f s old",
                               kind, zone, now - stamp)
                continue
            out.append((zone, kind, value))
        out.sort(key=lambda c: (c[0], c[1] != "mode"))
        return out


def plan(kind, value, system_mode, config=None):
    """What to do for one command: (action, argument) or (None, reason).

    `action` is `set_system_mode`, `set_setpoint_heat` or `set_setpoint_cool`,
    the names of the library's device methods."""
    config = config or {}
    if kind == "mode":
        # A bare `off` in YAML arrives as False.
        modes = ["off" if m is False else str(m) for m in config.get("modes", DEFAULT_MODES)]
        if value not in modes:
            return None, "mode %r is not one of %s" % (value, ", ".join(modes))
        if value == system_mode:
            return None, "already in %s" % value
        return "set_system_mode", value
    low = config.get("setpoint_min", 55)
    high = config.get("setpoint_max", 85)
    if not low <= value <= high:
        return None, "setpoint %s is outside %s to %s" % (value, low, high)
    # The thermostats take whole and half degrees F.
    value = round(value * 2) / 2.0
    if kind == "heatset":
        return "set_setpoint_heat", value
    if kind == "coolset":
        return "set_setpoint_cool", value
    if system_mode in ("heat", "emheat"):
        return "set_setpoint_heat", value
    if system_mode == "cool":
        return "set_setpoint_cool", value
    return None, "thermostat is in %s, which has no single setpoint" % system_mode


def zone_config(config, zone):
    """The command settings for one thermostat: `zone_modes` gives a zone its
    own list of modes, so auto can be allowed on some thermostats only."""
    config = config or {}
    modes = (config.get("zone_modes") or {}).get(zone)
    return dict(config, modes=modes) if modes else config


def listen(queue, mqtt_config, base="pivac"):
    """Subscribe to the command topics with paho's background loop and feed
    the queue.  Returns the client.  paho reconnects by itself, and the
    subscription is renewed in on_connect."""
    import paho.mqtt.client as mqtt

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=mqtt_config.get("command_client_id", "pivac-redlink"))
    if mqtt_config.get("username"):
        client.username_pw_set(mqtt_config["username"], mqtt_config.get("password"))

    def on_connect(cl, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            logger.warning("RedLink command listener refused by the broker: %s", reason_code)
            return
        cl.subscribe("%s/cmd/thermostat/+/+" % base, qos=1)
        logger.warning("RedLink listening for thermostat commands on %s:%s",
                       mqtt_config["host"], mqtt_config.get("port", 1883))

    def on_message(cl, userdata, msg):
        # A retained command would be replayed at every reconnect.
        if msg.retain:
            return
        command = parse(msg.topic, msg.payload, base)
        if command is None:
            logger.warning("RedLink ignored command %s %r", msg.topic, msg.payload[:40])
            return
        queue.put(*command)

    client.on_connect = on_connect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=60)
    client.connect_async(mqtt_config["host"], mqtt_config.get("port", 1883), keepalive=60)
    client.loop_start()
    return client
