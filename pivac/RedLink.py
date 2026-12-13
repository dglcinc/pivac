# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""RedLink — Honeywell thermostat polling via the official mobile API.

Replaces the previous mytotalconnectcomfort.com HTML scraper. The scraper
triggered Honeywell's bot detection on the login endpoint, causing repeated
"Too Many Attempts" lockouts. aiosomecomfort uses the same TCC mobile API the
iOS app uses, with long-lived OAuth-style session cookies.

A single AIOSomeComfort client + aiohttp.ClientSession is kept alive across
status() calls in a background event loop. Re-creating the session every poll
would hit the library's MAX_LOGIN_ATTEMPTS / MIN_LOGIN_TIME rate limit.
"""
import asyncio
import logging
import re
import socket
import threading
import time

import aiohttp
import aiosomecomfort
import pytemperature

logger = logging.getLogger(__name__)

# Warn if a full status() cycle (connect + parallel refresh) exceeds this many
# seconds. Healthy cycles run 5–15s; sustained values above this threshold
# show up as stale-data flicker in WilhelmSK widgets long before the
# `redlink-stale-fast` (10m) freshness alert fires.
CYCLE_WARN_THRESHOLD = 20.0

# Hard per-device deadline for `dev.refresh()`. Independent of the config's
# `request_timeout` (which governs the aiosomecomfort client used for login —
# cold-start login on the Pi takes ~75s and must not be cut short). With
# refreshes parallelised, this is the worst-case cycle time when one device
# stalls: a single slow thermostat can no longer drag the others past it.
# Empirically tuned: 20s sounds more lenient but produced ~25% per-device
# failure rate vs 12.5% at 12s, because Honeywell appears to rate-limit
# parallel requests and longer cycles let the rate-limiter saturate. The
# longer cycles also caused WebSocket-to-SignalK disconnects mid-cycle.
# Stick with 12s — failed devices skip a cycle but the cycle itself
# completes fast and the WS stays warm.
REFRESH_DEADLINE = 12.0

_loop = None
_loop_thread = None
_session = None
_client = None
_lock = threading.Lock()

# Health state — exported as SK values every cycle so Grafana can alert on
# sustained errors without waiting for the freshness rule to time out.
# `_last_error_type` is "" on success, otherwise the exception class name
# (AuthError, APIRateLimited, UnexpectedResponse, TimeoutError, ...).
_consecutive_errors = 0
_last_error_type = ""

_STATENUMS = {"heat": 1, "cool": -1, "fan": 0.5, "off": 0}

# Per-device refresh failures are Honeywell-side and run at 15–30 % of
# refreshes, about 8,000 journal lines a day when each one is a WARNING. They
# are logged at INFO and rolled up: one WARNING per SUMMARY_INTERVAL with each
# device's failure share, and one as soon as a device misses CONSEC_WARN
# refreshes in a row (about 3.5 min), which is the case that needs attention.
SUMMARY_INTERVAL = 3600.0
CONSEC_WARN = 10

# Thermostat commands from Home Assistant (pivac/redlink_commands.py): the
# queue and its MQTT listener, created on the first cycle with `commands:` on.
_commands = {"queue": None, "client": None, "failed": False}

_refresh_attempts = {}
_refresh_failures = {}
_refresh_consecutive = {}
_summary_start = None


def _note_refresh(name, failed, kind=""):
    _refresh_attempts[name] = _refresh_attempts.get(name, 0) + 1
    if not failed:
        _refresh_consecutive[name] = 0
        return
    _refresh_failures[name] = _refresh_failures.get(name, 0) + 1
    _refresh_consecutive[name] = _refresh_consecutive.get(name, 0) + 1
    if _refresh_consecutive[name] == CONSEC_WARN:
        logger.warning("RedLink %s has failed %d refreshes in a row (last: %s)",
                       name, CONSEC_WARN, kind)


def _summarise_refreshes(now):
    """Emit the rollup once per SUMMARY_INTERVAL and start a new window."""
    global _summary_start
    if _summary_start is None:
        _summary_start = now
        return
    if now - _summary_start < SUMMARY_INTERVAL:
        return
    failed = sum(_refresh_failures.values())
    if failed:
        shares = ", ".join(
            "%s %d/%d" % (n, _refresh_failures.get(n, 0), _refresh_attempts[n])
            for n in sorted(_refresh_attempts)
        )
        logger.warning("RedLink refresh failures in the last %d min: %s",
                       round((now - _summary_start) / 60), shares)
    _refresh_attempts.clear()
    _refresh_failures.clear()
    _summary_start = now


def _ensure_loop():
    global _loop, _loop_thread
    if _loop is not None and _loop.is_running():
        return
    _loop = asyncio.new_event_loop()
    _loop_thread = threading.Thread(
        target=_loop.run_forever, daemon=True, name="redlink-loop"
    )
    _loop_thread.start()


def _run(coro):
    _ensure_loop()
    return asyncio.run_coroutine_threadsafe(coro, _loop).result()


async def _connect(uid, pwd, timeout):
    global _session, _client
    if _session is None or _session.closed:
        # force_close=True works around an aiohttp+Python 3.13 hang on the
        # second request to mytotalconnectcomfort.com — login() POSTs then
        # GETs /portal, and the GET stalls indefinitely if connection
        # pooling is on. Closing after each request is fine here: we only
        # poll every few seconds and TLS resumption keeps the cost low.
        connector = aiohttp.TCPConnector(force_close=True, family=socket.AF_INET)
        _session = aiohttp.ClientSession(connector=connector)
    if _client is None:
        _client = aiosomecomfort.AIOSomeComfort(
            uid, pwd, timeout=timeout, session=_session
        )
        try:
            await _client.login()
        except Exception:
            # Login failed before completing — drop the half-built client so
            # next cycle retries cleanly. Without this, _client would survive
            # but be unusable.
            _client = None
            raise
    # Discover is split from login: aiosomecomfort.discover() does five
    # *sequential* device fetches internally, each subject to the aiohttp
    # request_timeout (30s). On the Pi a single slow Honeywell response
    # kills the whole discover, but the login session is still good. Keep
    # _client and let the next cycle retry just the discover step — saves
    # the ~75s cold-start login from happening on every transient failure.
    if not _client.locations_by_id:
        await _client.discover()


async def _refresh_one(dev):
    try:
        await asyncio.wait_for(dev.refresh(), timeout=REFRESH_DEADLINE)
        _note_refresh(dev.name, False)
        return dev
    except (asyncio.TimeoutError, aiosomecomfort.ConnectionTimeout,
            aiosomecomfort.ConnectionError) as e:
        logger.info("RedLink %s refresh failed (%s); skipping this cycle",
                    dev.name, type(e).__name__)
        _note_refresh(dev.name, True, type(e).__name__)
        return None
    except aiosomecomfort.UnauthorizedError:
        # 401 from Honeywell means the access token has expired. Don't
        # swallow it — every device will hit the same 401 on the same
        # cycle, so the only path to recovery is to surface it to status()
        # which then triggers _reset() and a fresh login. With
        # return_exceptions=True on the outer gather, raising here doesn't
        # cancel sibling refreshes; _refresh_all picks the 401 out of the
        # results and re-raises.
        raise
    except Exception as e:
        # Anything else aiohttp / aiosomecomfort throws (UnexpectedResponse,
        # transient client state after a sibling task's cancellation, etc.)
        # must NOT propagate — gather would cancel the surviving sibling
        # refreshes, and the outer except in status() would tear down the
        # session and force a fresh ~75s login next cycle. Per-device errors
        # are isolated; the other thermostats still publish.
        logger.info("RedLink %s refresh raised %s: %s; skipping this cycle",
                    dev.name, type(e).__name__, e)
        _note_refresh(dev.name, True, type(e).__name__)
        return None


async def _refresh_all():
    """Refresh every device concurrently. Sequential refreshes serialise five
    HTTPS round-trips to Honeywell per cycle (each ~5–15s on the Pi with
    force_close=True), pushing total cycle time to 30–75s and producing
    visible stale-data flicker in WilhelmSK widgets. asyncio.gather brings
    cycle time down to max(per-device latency). Per-device failures are
    logged and dropped — publishing 4 of 5 thermostats is better than
    dropping the whole poll."""
    devs = [
        dev
        for loc in _client.locations_by_id.values()
        for dev in loc.devices_by_id.values()
    ]
    # return_exceptions=True ensures a single-device unhandled raise (which
    # _refresh_one is supposed to catch but might miss for unexpected types)
    # is treated as a normal return value rather than cancelling the entire
    # gather and bringing down the session.
    results = await asyncio.gather(
        *[_refresh_one(d) for d in devs], return_exceptions=True
    )
    # If any device hit a 401, the access token is dead — surface it so
    # status() can _reset() and force a fresh login. Without this, every
    # cycle would log 5×UnauthorizedError indefinitely until the service
    # is restarted by hand.
    for r in results:
        if isinstance(r, aiosomecomfort.UnauthorizedError):
            raise r
    return [r for r in results if r is not None and not isinstance(r, BaseException)]


def _zone_key(dev):
    """A device's name as it appears in its Signal K path and command topic."""
    return re.sub(r"\s+", "_", dev.name or str(dev.deviceid))


def _command_queue(config):
    """The command queue, or None when `commands:` is off.  The broker comes
    from `commands.mqtt`, or from the `pivac.HomeAssistantMQTT` block so its
    login is written once."""
    cfg = config.get("commands") or {}
    if not cfg.get("enabled") or _commands["failed"]:
        return None
    if _commands["queue"] is None:
        from pivac import get_config, redlink_commands
        bridge = (get_config().get("packages") or {}).get("pivac.HomeAssistantMQTT") or {}
        mq = cfg.get("mqtt") or bridge.get("mqtt")
        if not mq:
            logger.error("RedLink commands are enabled but no mqtt: block was found")
            _commands["failed"] = True
            return None
        queue = redlink_commands.Queue(cfg.get("max_age_s", 120))
        try:
            _commands["client"] = redlink_commands.listen(
                queue, mq, cfg.get("base_topic", bridge.get("base_topic", "pivac")))
        except Exception:
            logger.exception("RedLink could not start its command listener")
            _commands["failed"] = True
            return None
        _commands["queue"] = queue
    return _commands["queue"]


async def _apply_commands(commands, cfg):
    """Carry out queued commands on the live session.  Nothing here may
    raise: a rejected setpoint must not cost the cycle its refresh or the
    session its login."""
    from pivac import redlink_commands
    devs = {
        _zone_key(dev): dev
        for loc in _client.locations_by_id.values()
        for dev in loc.devices_by_id.values()
    }
    for zone, kind, value in commands:
        dev = devs.get(zone)
        if dev is None:
            logger.warning("RedLink command for unknown thermostat %s", zone)
            continue
        try:
            action, arg = redlink_commands.plan(
                kind, value, dev.system_mode, redlink_commands.zone_config(cfg, zone))
            if action is None:
                logger.warning("RedLink did not apply %s %s to %s: %s", kind, value, zone, arg)
                continue
            await asyncio.wait_for(getattr(dev, action)(arg), timeout=REFRESH_DEADLINE)
            logger.warning("RedLink %s: %s %s", zone, action, arg)
        except Exception as e:
            logger.warning("RedLink %s: %s %s failed (%s: %s)",
                           zone, kind, value, type(e).__name__, e)


async def _reset():
    global _session, _client
    if _client is not None:
        try:
            await _client.logoff()
        except Exception:
            pass
        _client = None
    if _session is not None and not _session.closed:
        await _session.close()
    _session = None


def _to_kelvin(value, scale):
    if scale == "celsius":
        return pytemperature.c2k(float(value))
    return pytemperature.f2k(float(value))


def status(config={}, output="default"):
    global _consecutive_errors, _last_error_type

    if "uid" not in config or "pwd" not in config:
        logger.error("Credentials not specified in config file.")
        raise ValueError

    uid = config["uid"]
    pwd = config["pwd"]
    timeout = config.get("request_timeout", 30)
    inputs = config.get("inputs", {})

    inside_path = inputs.get("thermostat", {}).get(
        "sk_path", "environment.inside.thermostat"
    )
    outside_path = inputs.get("outdoor_sensor", {}).get(
        "sk_path", "environment.outside.thermostat"
    )

    devices = None
    error = None
    must_reset = False
    cycle_start = time.monotonic()
    with _lock:
        try:
            _run(_connect(uid, pwd, timeout))
            # Commands go first, so the refresh that follows reads them back.
            queue = _command_queue(config)
            commands = queue.drain() if queue else []
            if commands:
                _run(_apply_commands(commands, config.get("commands") or {}))
            devices = _run(_refresh_all())
        except aiosomecomfort.AuthError as e:
            logger.exception("Honeywell auth failed")
            error = e
            must_reset = True  # auth is bad, must re-login
        except aiosomecomfort.APIRateLimited as e:
            logger.warning("Honeywell rate-limited; will retry next cycle")
            error = e
            must_reset = True  # MIN_LOGIN_TIME guard, full reset to back off
        except aiosomecomfort.SessionTimedOut as e:
            logger.warning("RedLink session timed out; resetting")
            error = e
            must_reset = True  # session is dead
        except aiosomecomfort.UnauthorizedError as e:
            # Honeywell 401 mid-refresh — access token expired. Observed
            # after ~2 days of continuous uptime; every device hits 401
            # simultaneously and the only fix is a fresh login. Re-raised
            # from _refresh_all so we land here instead of being swallowed
            # by _refresh_one's catch-all.
            logger.warning("RedLink token expired (401); resetting session")
            error = e
            must_reset = True  # token is dead, force re-login
        except (
            aiosomecomfort.ConnectionError,
            aiosomecomfort.ConnectionTimeout,
            aiosomecomfort.UnexpectedResponse,
            aiosomecomfort.ServiceUnavailable,
        ) as e:
            logger.warning("RedLink transient error: %s: %s", type(e).__name__, e)
            error = e
            # Session is probably still good — let the next cycle retry. A
            # full _reset() here would force a ~75s re-login for what is
            # often a single slow request from Honeywell.
        except Exception as e:
            # Catches asyncio.TimeoutError from aiohttp's internal request
            # timer (a single HTTP call exceeded the client timeout). The
            # session is almost certainly still valid; reset only if we're
            # sure something is broken.
            logger.exception("RedLink unexpected error: %s", type(e).__name__)
            error = e

        if must_reset:
            _run(_reset())

    cycle_elapsed = time.monotonic() - cycle_start
    if cycle_elapsed > CYCLE_WARN_THRESHOLD:
        logger.warning("RedLink cycle took %.1fs (threshold %.0fs) — expect WilhelmSK widget freshness flicker",
                       cycle_elapsed, CYCLE_WARN_THRESHOLD)
    _summarise_refreshes(time.monotonic())

    if error is not None:
        _consecutive_errors += 1
        _last_error_type = type(error).__name__
    elif not devices:
        # connect/login worked but every device refresh failed individually
        _consecutive_errors += 1
        _last_error_type = "AllDevicesFailed"
    else:
        _consecutive_errors = 0
        _last_error_type = ""

    # Surface health metrics every cycle (success or failure) so Grafana can
    # alert on sustained errors without waiting for the data-freshness rule.
    # On error we return a deltas object containing only the health values —
    # the orchestrator pushes them to Signal K, while existing thermostat
    # values age out and the redlink-stale alerts eventually fire too.
    if output == "signalk":
        from pivac import sk_init_deltas, sk_add_source, sk_add_value
        deltas = sk_init_deltas()
        sk_source = sk_add_source(deltas)
        sk_add_value(sk_source, f"{inside_path}.redlink.consecutiveErrors", _consecutive_errors)
        sk_add_value(sk_source, f"{inside_path}.redlink.lastErrorType", _last_error_type)
        if not devices:
            return deltas

    if not devices:
        # default-output callers (manual scripts, tests) still want to see errors.
        raise IOError(f"RedLink poll failed: {_last_error_type} (consecutive={_consecutive_errors})")

    result = {}
    outdoor_humidity_pct = None
    outdoor_temp_raw = None
    outdoor_temp_scale = None

    for dev in devices:
        name = dev.name or str(dev.deviceid)
        fname = re.sub(r"\s+", "_", name)

        scale = "fahrenheit" if dev.temperature_unit == "F" else "celsius"
        if name in inputs and "scale" in inputs[name]:
            scale = inputs[name]["scale"]

        if dev.current_temperature is None:
            logger.warning("Skipping %s — no current_temperature", name)
            continue
        ktemp = _to_kelvin(dev.current_temperature, scale)

        state = dev.equipment_output_status or "off"
        if state not in _STATENUMS:
            state = "off"

        # The switch position (off, heat, cool, auto, emheat), as distinct from
        # `state`, which is what the equipment is doing now.
        try:
            mode = dev.system_mode
        except Exception:
            mode = None

        humidity_pct = float(dev.current_humidity) if dev.current_humidity is not None else 0.0
        # Setpoints are degrees F and Honeywell supports half-degree steps, so int() both
        # quantised them to 1 F *and* truncated (72.5 -> 72, always downward). Rounding to
        # 1 dp preserves the half-degree the thermostat actually holds.
        heatset = round(float(dev.setpoint_heat), 1) if dev.setpoint_heat is not None else None
        coolset = round(float(dev.setpoint_cool), 1) if dev.setpoint_cool is not None else None

        if dev.outdoor_humidity is not None and outdoor_humidity_pct is None:
            outdoor_humidity_pct = float(dev.outdoor_humidity)

        # Honeywell-reported outdoor temperature (gated on OutdoorTemperatureAvailable
        # inside aiosomecomfort; returns None when the thermostat has no outdoor sensor).
        # Published to the .thermostat. node alongside humidity so it can be cross-checked
        # against the physical DS18B20 published to environment.outside.temperature.
        if dev.outdoor_temperature is not None and outdoor_temp_raw is None:
            outdoor_temp_raw = float(dev.outdoor_temperature)
            outdoor_temp_scale = scale

        if output == "signalk":
            # Kelvin, 2 dp. int() here was TRUNCATION, not rounding: it discarded up to a
            # whole Kelvin (1.8 F) and always downward, so every zone read up to 1.8 F cold
            # (mean ~0.9 F). That biases droop (temperature - coolset) *low*, understating
            # how far a room actually drifts -- the one number the comfort analysis turns on.
            # Same defect and same fix as pivac.OneWireTherm (PR #118). See CLAUDE.md.
            sk_add_value(sk_source, f"{inside_path}.{fname}.temperature", round(ktemp, 2))
            sk_add_value(sk_source, f"{inside_path}.{fname}.scale", scale)
            sk_add_value(sk_source, f"{inside_path}.{fname}.humidity", humidity_pct / 100.0)
            sk_add_value(sk_source, f"{inside_path}.{fname}.redlinkid", str(dev.deviceid))
            sk_add_value(sk_source, f"{inside_path}.{fname}.state", state)
            sk_add_value(sk_source, f"{inside_path}.{fname}.statenum", _STATENUMS[state])
            if mode is not None:
                sk_add_value(sk_source, f"{inside_path}.{fname}.mode", mode)
            if heatset is not None:
                sk_add_value(sk_source, f"{inside_path}.{fname}.heatset", heatset)
            if coolset is not None:
                sk_add_value(sk_source, f"{inside_path}.{fname}.coolset", coolset)
        else:
            result[str(dev.deviceid)] = {
                "name": name,
                "temp": dev.current_temperature,
                "scale": scale,
                "hum": humidity_pct,
                "status": state,
                "mode": mode,
                "heatset": heatset,
                "coolset": coolset,
            }

    if output == "signalk":
        if outdoor_humidity_pct is not None:
            sk_add_value(sk_source, f"{outside_path}.humidity", outdoor_humidity_pct / 100.0)
        if outdoor_temp_raw is not None:
            sk_add_value(sk_source, f"{outside_path}.temperature",
                         round(_to_kelvin(outdoor_temp_raw, outdoor_temp_scale), 2))
        return deltas

    if outdoor_humidity_pct is not None:
        result["outhum"] = outdoor_humidity_pct
    if outdoor_temp_raw is not None:
        result["outtemp"] = outdoor_temp_raw
    return result
