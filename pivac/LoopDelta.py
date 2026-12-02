# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""pivac.LoopDelta — gated supply/return delta-T for the chilled-water loops and
the air-handler node's coil pairs.

A loop's delta-T only means something while that loop is pumping.  With the
pump off the probes sit in stagnant water in a short dead leg off the header,
and they do not converge: the supply leg hangs off the cold half of the header
and the return leg off the warm half, so the pair keeps a plausible positive
delta-T for as long as the loop is idle.  Measured on this system, loop A holds
+3.6 K while only loop B is running, against a genuine +5.0 K of its own — 72%
of the real value, with nothing in the trace to mark it false.  So the gate is
not polish; an ungated series is mostly fiction between calls.

The first minutes of a run are no better.  Cold water reaches the supply probe
before the return responds, so delta-T overshoots — +6.2 K against a settled
+4.0 K at one minute in — and only lands by minute three.  `settle_s` discards
that window.

So `.deltaT` carries the live difference while the loop is pumping and **0**
while it is not.  Zero means "no valid measurement", never a measured zero, and
the point of using it rather than simply publishing nothing is that it keeps a
GAP meaning what a gap should mean: a source is stale or this module is down.
Idle-as-gap conflates the two and throws that away.

The first `settle_s` of a run also reads 0.  The probes still hold the stagnant
values they drifted to with the pump off, so plotting those as live would be the
very fiction the gate exists to remove.  Once past it the instantaneous value is
published rather than a running mean: the charge-up is real data, the shape
within a call is worth seeing, and an average would hide both.

This is a derived module: it reads what other pivac modules have already
published to Signal K rather than touching hardware.  That keeps it off the
1-wire bus and the GPIO pins their owners have already claimed, and away from
the Honeywell session, which tolerates exactly one client.

Delta-T is published in KELVIN, matching `hvac.chiller.chiltrix.evaporatorDelta`
and every other temperature in this repo.  A difference in kelvin equals one in
degrees Celsius, so Fahrenheit is `* 9/5` with NO offset — a panel that applies
the absolute conversion `* 9/5 - 459.67` to these paths is wrong by 459.67.
"""
import json
import logging
import time
import urllib.request
from datetime import datetime

logger = logging.getLogger(__name__)

_DEFAULT_URL = "http://localhost:3000/signalk/v1/api/vessels/self"

# Per-loop run state, persisting across status() calls in the daemon.
_runs = {}


def _new_state():
    return {"running": False, "start": 0.0, "sum": 0.0, "n": 0}


def _fetch(url, timeout):
    """GET a Signal K subtree.  Returns None on any failure — a module that
    cannot read its inputs must publish nothing rather than guess."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        logger.warning("LoopDelta could not read %s (%s)", url, exc)
        return None


def _age(stamp, now):
    """Seconds since an ISO8601 Signal K timestamp, or None if unparseable."""
    if not stamp:
        return None
    try:
        return now - datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _value(tree, *path, **kw):
    """Pluck value from a Signal K subtree, rejecting anything staler than
    max_age_s.  Stale is treated as missing: a probe that stopped reporting an
    hour ago must not keep contributing to a delta-T."""
    max_age_s = kw.get("max_age_s")
    now = kw.get("now")
    node = tree
    for key in path:
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    if not isinstance(node, dict) or "value" not in node:
        return None
    if max_age_s is not None:
        age = _age(node.get("timestamp"), now)
        if age is not None and age > max_age_s:
            logger.warning("LoopDelta ignoring %s, %.0fs stale", ".".join(path), age)
            return None
    return node["value"]


def _probe(name):
    """A probe name is its path under sk_path, dotted where it is nested: `IN` is a
    loop probe at `<sk_path>.IN.temperature`, `ah.mbr.water.supply` the air-handler
    node's at `<sk_path>.ah.mbr.water.supply.temperature`."""
    return tuple(name.split("."))


def _any_relay(states):
    """Combine the states of a loop's relays.  None if none of them is readable
    (no evidence of flow), else True if any readable one is closed.  The
    HZ-432 raises `HPCALL` (Y1) on a heat-pump call and `BLR` (W1) on a boiler
    call, and the zone pumps run on either; the primary also runs on `DHWX` (a
    boiler call the boiler refused for DHW, bridged to the tank)."""
    known = [s for s in states if s is not None]
    if not known:
        return None
    return any(bool(s) for s in known)


def _calling(z):
    """A zone is calling on a heat (1) or cool (-1) equipment state.  RedLink's
    fan-only state is 0.5 and moves no water, so it must not open a gate."""
    return z is not None and (z >= 1 or z <= -1)


def _gate_paths(values):
    """A gate read straight from equipment call bits (the utility unit's SCB
    publishes `call.g`, `call.y1`, ... as 0/1 every 5 s).  Open when any
    readable value is 1.  Shut when every readable value is 0, and shut when
    none is readable: a dead reader is no evidence of flow, and the freshness
    rule on the SCB path is what reports it."""
    known = [v for v in values if v is not None]
    return any(v >= 1 for v in known)


def _gate_open(relay_state, zone_states, heat_zone_states=None):
    """True when this loop is pumping.

    `relay_state` is the loop's own pump relay once one is wired, or the shared
    HPCALL relay until then.  HPCALL alone is not sufficient for a secondary,
    because it asserts when ANY hydronic zone calls — including one on the other
    loop, which is exactly the case that fabricates a delta-T.  `zone_states`
    narrows it to this loop's zones: any heat or cool call counts.

    `heat_zone_states` are zones that heat from this loop but cool from their
    own equipment (the kitchen and great room have Bosch compressors), so only
    a heat call (state >= 1) counts for them.  Their cool call runs a Bosch and
    moves no water here.  All five zones heat hydronically, so in heating every
    zone belongs to some loop's gate.

    Returns False if the relay is unreadable: no evidence of flow is not
    evidence of flow.
    """
    if not relay_state:
        return False
    if zone_states is None and heat_zone_states is None:
        return True                       # no zone narrowing configured
    if any(_calling(z) for z in zone_states or []):
        return True
    return any(z is not None and z >= 1 for z in heat_zone_states or [])


def _advance(state, gated, delta, now, settle_s):
    """Advance one loop's run state machine.

    Returns (value, flowing), where value is one of three things and each means
    something different:

      a number — the loop's live delta-T, measured and valid
      0        — the loop is not producing a measurement (idle, or still
                 charging within settle_s of the start of a run)
      None     — no data at all; a source is stale or unreadable

    Keeping idle at 0 rather than publishing nothing is what preserves the third
    case.  If idle were a gap, a gap would mean either "not running" or "this
    module is down", and the chart could not tell you which.
    """
    if not gated:
        state["running"] = False
        return 0.0, False
    if not state["running"]:
        state.update(running=True, start=now, sum=0.0, n=0)
    if delta is None:
        return None, True
    if now - state["start"] < settle_s:
        return 0.0, True
    return round(delta, 3), True


def status(config={}, output="default"):
    sk_path = config.get("sk_path", "environment.inside.hvac")
    base = config.get("sk_url", _DEFAULT_URL).rstrip("/")
    timeout = config.get("request_timeout", 5)
    max_age_s = config.get("max_age_s", 120)
    settle_s = config.get("settle_s", 60)
    loops = config.get("loops", {})
    rounding = config.get("rounding", 3)

    now = time.time()
    hvac = _fetch("%s/%s" % (base, sk_path.replace(".", "/")), timeout)
    relays = _fetch("%s/electrical/ac/switch/utility" % base, timeout)
    want_zones = any(loop.get("zones") or loop.get("heat_zones") for loop in loops.values())
    zones = _fetch("%s/environment/inside/thermostat" % base, timeout) if want_zones else {}

    result = {}
    if hvac is None or relays is None or (want_zones and zones is None):
        return _emit(result, sk_path, output)

    for name, loop in loops.items():
        state = _runs.setdefault(name, _new_state())

        sup = _value(hvac, *_probe(loop["supply"]), "temperature", max_age_s=max_age_s, now=now)
        ret = _value(hvac, *_probe(loop["return"]), "temperature", max_age_s=max_age_s, now=now)
        delta = None if sup is None or ret is None else ret - sup

        if loop.get("gate"):
            # `gate:` is a list of paths under sk_path carrying 0/1 call bits;
            # it replaces `relay:` and the zone narrowing for this loop.
            paths = loop["gate"] if isinstance(loop["gate"], list) else [loop["gate"]]
            gated = _gate_paths([_value(hvac, *_probe(g), max_age_s=max_age_s, now=now)
                                 for g in paths])
        else:
            names = loop["relay"] if isinstance(loop["relay"], list) else [loop["relay"]]
            relay = _any_relay([_value(relays, n, "state", max_age_s=max_age_s, now=now)
                                for n in names])
            zone_states = heat_zone_states = None
            if loop.get("zones"):
                zone_states = [_value(zones, z, "statenum", max_age_s=max_age_s, now=now)
                               for z in loop["zones"]]
            if loop.get("heat_zones"):
                heat_zone_states = [_value(zones, z, "statenum", max_age_s=max_age_s, now=now)
                                    for z in loop["heat_zones"]]
            gated = _gate_open(relay, zone_states, heat_zone_states)

        value, flowing = _advance(state, gated, delta, now, settle_s)
        result["%s.flowing" % name] = 1 if flowing else 0
        if value is not None:
            result["%s.deltaT" % name] = round(value, rounding)

    return _emit(result, sk_path, output)


def _emit(result, sk_path, output):
    if output != "signalk":
        return result
    from pivac import sk_init_deltas, sk_add_source, sk_add_value
    deltas = sk_init_deltas()
    source = sk_add_source(deltas)
    for key, value in result.items():
        sk_add_value(source, "%s.%s" % (sk_path, key), value)
    return deltas
