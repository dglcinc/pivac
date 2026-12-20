# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""
pivac.Sentry — NTI Trinity Ti-200 boiler monitor via Tapo C120 / Sentry 2100 display.

Reads the 3-digit 7-segment LED display and 4 indicator LEDs on the Sentry 2100
controller by capturing frames from an RTSP camera stream.  On each poll cycle
the module opens the stream, collects one stable reading per display mode
(water_temp, air, gas_input), reads LED states from the last frame,
releases the stream, and returns the results.

The display cycles through three modes: water_temp → air → gas_input, then loops.
Water temp is only valid when the water_temp indicator is explicitly lit; when no
mode indicators are lit the display still shows the last mode's value (gas_input)
during the cycling gap.

The dhw_temp indicator is a boiler-status light, not a display-mode indicator.
It is lit when the boiler is in DHW priority and stays lit during the cycling gap,
independent of what the display is showing.  It is emitted as the boolean
hvac.boiler.sentry.dhwPriority.

Required config keys:
    rtsp_url            RTSP stream URL (include camera credentials)
    display_warp        Perspective-warp corners + dst_w/dst_h (from calibration)
    digit_positions     List of 3 digit bounding boxes (relative to rectified display)
    leds                Centre-pixel coords for burner/circ/circ_aux/thermostat_demand
    indicators          Centre-pixel coords for water_temp/air/gas_input/dhw_temp

Optional config keys:
    cycle_timeout       Seconds to poll for all three modes  (default: 30)
    mode_stable_frames  Consecutive stable frames before sampling a reading (default: 3)
    min_samples         Plausible reads required per mode before its median is
                        emitted; fewer = skip that mode this cycle (default: 3)
    led_ratio           Spot/bg brightness ratio for the dim green boiler STATUS LEDs
                        (burner/circ/circ_aux/thermostat_demand). Default 1.05 (IR-calibrated).
    indicator_ratio     Spot/bg ratio for the bright display-mode + dhw_temp indicators.
                        Default 1.15.
    lens_spot_radius    Half-width in px of the box sampled on each LED and indicator lens
                        (default: 8). Scale it and lens_bg_radius with the size of the
                        lenses in the frame; the ratios above are judged against both.
    lens_bg_radius      Half-width in px of the background box around each lens (default: 25)
    digit_threshold_factor  Threshold = mean + factor*(max-mean) per digit (default: 0.50)
    daemon_sleep        Seconds between poll cycles (framework key; recommend >= 30)
    registration        Camera-creep tracking (see "Registration" below). Keys:
                        enabled (True), state_dir (/var/lib/pivac), max_shift (15 px),
                        min_score (0.6), min_margin (40)

Signal K paths emitted:
    hvac.boiler.sentry.waterTemp        °F as shown on display (when water_temp indicator lit)
    hvac.boiler.sentry.outdoorTemp      °F as shown on display (when air indicator lit)
    hvac.boiler.sentry.gasInputValue    Raw 40–240 scale (when gas_input indicator lit)
    hvac.boiler.sentry.status           String: "Idle" | "Call" | "Run" | "dh2o" | error code
                                        Emitted every cycle — keeps WilhelmSK fresh.
                                        Priority: error > DHW > burner > demand > idle.
    hvac.boiler.sentry.dhwPriority      bool (dhw_temp indicator state — DHW priority active)
    hvac.boiler.sentry.burnerOn         bool
    hvac.boiler.sentry.circOn           bool
    hvac.boiler.sentry.circAuxOn        bool
    hvac.boiler.sentry.thermostatDemand bool
    hvac.boiler.sentry.registrationX    px, camera creep applied to the quad this cycle
    hvac.boiler.sentry.registrationY    px, same, vertical
    hvac.boiler.sentry.registrationScore  0-1 match against the reference structure

Registration
    The camera mount creeps a few pixels whenever the boiler room is disturbed,
    and every creep so far has needed a manual recalibration of display_warp,
    leds and indicators. The module now measures the creep itself. Each cycle
    it keeps the per-pixel minimum of the frames over a region around the
    display, which leaves the fixed structure (bezel, printed labels, lens
    holes) and removes most of the lit digits, masks the digit area, and
    matches it against a reference structure saved the first time the
    calibration read sound (decodeMargin >= min_margin, no misses). The
    measured translation, the median of the last few cycles, is applied to the
    quad corners and every lens coordinate on the next cycle. A change to the
    configured corners or lens coordinates resets the reference, so a manual
    recalibration stays the authority. A shift beyond max_shift, or a match
    under min_score, is not applied and is logged: that is a knock or a
    day/night flip, and needs the manual procedure.
"""

import hashlib
import json
import logging
import os
import re
import statistics
import time

# Quiet libavcodec's H.264 SEI chatter ("SEI type ... truncated") that OpenCV's
# FFmpeg backend otherwise floods into journald (~7 lines/sec, ~72k lines/3h).
# Must be set before cv2/FFmpeg initialises. 8 = AV_LOG_FATAL (keeps real fatals).
os.environ.setdefault("OPENCV_FFMPEG_LOGLEVEL", "8")

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# CV imports — deferred so the module can be imported without opencv installed;
# the ImportError surfaces only when status() is called.
# ---------------------------------------------------------------------------

CALIBRATED_CV = "4.13"
_cv_version_checked = False


def _require_cv():
    try:
        import cv2
        import numpy as np
        global _cv_version_checked
        if not _cv_version_checked:
            _cv_version_checked = True
            if not cv2.__version__.startswith(CALIBRATED_CV + "."):
                logger.warning(
                    "OpenCV %s is installed; the reader's thresholds and quad were calibrated on %s.x, "
                    "so recalibrate (docs/sentry-cv-notes.md) or reinstall %s",
                    cv2.__version__, CALIBRATED_CV, CALIBRATED_CV)
        return cv2, np
    except ImportError:
        raise ImportError(
            "Sentry module requires opencv-python-headless. "
            "Run: pip install opencv-python-headless --break-system-packages"
        )


# ---------------------------------------------------------------------------
# RTSP helpers
# ---------------------------------------------------------------------------

def _redact_url(url: str) -> str:
    """The URL with its user and password replaced, safe for a log line."""
    return re.sub(r"//[^/]*@", "//***@", url, count=1)


def _open_stream(rtsp_url: str, timeout_sec: int = 10):
    cv2, _ = _require_cv()
    cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        if cap.isOpened():
            return cap
        time.sleep(0.5)
    cap.release()
    raise RuntimeError("Could not open RTSP stream: %s" % _redact_url(rtsp_url))


def _to_gray(img):
    cv2, np = _require_cv()
    if len(img.shape) == 2:
        return img
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


# ---------------------------------------------------------------------------
# Display extraction (perspective warp or legacy rectangle crop)
# ---------------------------------------------------------------------------

def _get_display_crop(frame, config: dict):
    cv2, np = _require_cv()
    if "display_warp" in config:
        warp = config["display_warp"]
        src = np.float32([[c["x"], c["y"]] for c in warp["corners"]])
        dst_w, dst_h = warp["dst_w"], warp["dst_h"]
        dst = np.float32([[0, 0], [dst_w, 0], [dst_w, dst_h], [0, dst_h]])
        M = cv2.getPerspectiveTransform(src, dst)
        return cv2.warpPerspective(frame, M, (dst_w, dst_h))
    roi = config["display_roi"]
    return frame[roi["y"]:roi["y"] + roi["h"],
                 roi["x"]:roi["x"] + roi["w"]]


# ---------------------------------------------------------------------------
# 7-segment digit recognition
# ---------------------------------------------------------------------------

# Fractional coords: (x_start, y_start, width, height) relative to digit crop.
# Every rectangle samples the middle of its segment and keeps clear of the
# neighbours' ends: under IR a lit bar blooms 2-3 px past its own outline, and
# a rectangle that reaches into that bloom reads an unlit segment as lit once
# the quad drifts a pixel or two. The verticals start at 14 % and stop at 42 %
# (58-86 % below), away from the a, g and d bars; the bars keep to the middle
# 40 % of the cell, away from the verticals' ends. Measured 2026-09-12 on three
# 600-frame captures (cold and hot display, digits 0 1 2 4 5 6 7 8 9): the old
# verticals at y 0.07-0.45 put b inside the top bar's bloom and read every 6 as
# an 8 on the 09-09 quad, and lit/unlit separation was 8-19 grey levels on
# whichever quad suited one thermal state; these rectangles give 62-70 on the
# same quad across all three captures and 38 or more on every +/-1 px neighbour.
_SEGMENT_RECTS = {
    "a": (0.30, 0.02, 0.40, 0.10),  # top horizontal (centre only)
    "b": (0.80, 0.14, 0.15, 0.28),  # upper right vertical
    "c": (0.80, 0.58, 0.15, 0.28),  # lower right vertical
    "d": (0.30, 0.88, 0.40, 0.10),  # bottom horizontal (centre only)
    "e": (0.05, 0.58, 0.15, 0.28),  # lower left vertical
    "f": (0.05, 0.14, 0.15, 0.28),  # upper left vertical
    "g": (0.30, 0.45, 0.40, 0.10),  # middle horizontal (centre only)
}

# Bit order: a=bit6(MSB) … g=bit0(LSB)
_SEGMENT_MAP = {
    # Standard digits
    0b1111110: "0",
    0b0110000: "1",
    0b0000110: "1",   # left-side '1' — Sentry 2100 uses left verticals
    0b1101101: "2",
    0b1111001: "3",
    0b0110011: "4",
    0b1110011: "4",   # fallback: 'a' corner spillover from b+f
    0b1011011: "5",
    0b1011111: "6",
    0b1110000: "7",
    0b1111111: "8",
    0b1111011: "9",
    # Error / status characters
    0b1001111: "E",
    0b0000101: "r",
    0b1110111: "A",
    0b1000011: "F",
    0b1001110: "C",
    0b0001110: "c",
    0b0111110: "U",
    0b0111101: "d",
    0b0000001: "-",
    0b0000000: " ",
    # Single/double-segment ghost patterns from H.264 P-frame artefacts —
    # appear on blank digit positions when compression noise pushes one
    # segment rect slightly over threshold.  Not valid characters.
    0b0010000: " ",   # c only     (lower-right ghost)
    0b0010001: " ",   # c+g        (lower-right + middle ghost)
    0b0010010: " ",   # c+f        (lower-right + upper-left ghost)
}


def _segment_brightness(digit_roi, seg_name: str) -> float:
    _, np = _require_cv()
    h, w = digit_roi.shape[:2]
    xf, yf, wf, hf = _SEGMENT_RECTS[seg_name]
    x1, y1 = int(xf * w), int(yf * h)
    x2, y2 = int((xf + wf) * w), int((yf + hf) * h)
    region = digit_roi[y1:y2, x1:x2]
    if region.size == 0:
        return 0.0
    return float(np.percentile(_to_gray(region), 90))


_SEGMENTS = ("a", "b", "c", "d", "e", "f", "g")


def _display_threshold(bg: float, hi: float, factor: float) -> int:
    """Absolute lit/off threshold for ALL digits, derived once per display from
    the background level ``bg`` and the bright reference ``hi`` (the genuinely-lit
    segments — the units digit is always lit for any reading, so ``hi`` tracks a
    real LED segment). Every digit reads as lit only against this common, real bar.

    Replaces a per-digit-crop relative threshold whose fatal flaw was that a
    *blank* digit crop (e.g. the hundreds position for any temp < 100) holds only
    dark background + IR glare, so its own max set the bar and the brightest glare
    pixel cleared it — manufacturing a phantom hundreds digit (~84 read as 184).
    Anchoring the bar to a real lit segment elsewhere on the display keeps blank
    digits blank regardless of glare."""
    return int(bg + factor * (hi - bg))


def _decode_segments(brightness: dict, threshold: float) -> str:
    """Map per-segment brightness to a character given an absolute threshold.
    ``brightness`` maps each of a..g to its measured value; a segment counts as
    lit when it meets ``threshold``."""
    bits = 0
    for i, seg in enumerate(_SEGMENTS):
        if brightness[seg] >= threshold:
            bits |= (1 << (6 - i))
    return _SEGMENT_MAP.get(bits, "?" + format(bits, "07b"))


def _read_digit(digit_roi, threshold: float) -> str:
    brightness = {seg: _segment_brightness(digit_roi, seg) for seg in _SEGMENTS}
    return _decode_segments(brightness, threshold)


def _display_segments(frame, config: dict):
    """Warp the display and measure every segment of every digit.

    Returns ``(threshold, segments)`` where ``segments`` is one ``{a..g: value}``
    dict per configured digit position. Decoding and the per-cycle separation
    metric both work from this one measurement, so the metric costs nothing
    extra per frame."""
    _, np = _require_cv()
    display_crop = _get_display_crop(frame, config)
    factor = config.get("digit_threshold_factor", 0.65)
    bg_pct = config.get("display_bg_percentile", 40)
    gray_disp = _to_gray(display_crop)
    bg = float(np.percentile(gray_disp, bg_pct))
    hi = float(np.percentile(gray_disp, 99))   # 99th, not max: ignore a hot pixel
    threshold = _display_threshold(bg, hi, factor)
    segments = []
    for pos in config["digit_positions"]:
        digit_crop = display_crop[pos["y"]:pos["y"] + pos["h"],
                                  pos["x"]:pos["x"] + pos["w"]]
        segments.append({seg: _segment_brightness(digit_crop, seg) for seg in _SEGMENTS})
    return threshold, segments


def _decode_display(segments, threshold: float) -> str:
    return "".join(_decode_segments(s, threshold) for s in segments).strip()


def _read_display(frame, config: dict) -> str:
    threshold, segments = _display_segments(frame, config)
    return _decode_display(segments, threshold)


def _percentile(values, q: float) -> float:
    """Nearest-rank percentile on a plain list, so the metric helper stays
    numpy-free for the dependency-free tests."""
    ordered = sorted(values)
    return float(ordered[int(round(q * (len(ordered) - 1)))])


def _segment_margin(lit, unlit):
    """Separation between the lit and unlit segment populations, in grey levels:
    the 1st percentile of segments read as lit minus the 99th percentile of
    those read as unlit. This is the number a calibration is judged on. A quad
    that decodes 100 % clean can still sit on a knife edge -- on 2026-09-09 one
    scored 100 % on the digits shown that night and read ~10 here, then read
    every 6 as an 8 once the outdoor temperature reached the 60s; a sound quad
    reads 40 or more. ``None`` when either population is empty (no frame with a
    display mode this cycle)."""
    if not lit or not unlit:
        return None
    return round(_percentile(lit, 0.01) - _percentile(unlit, 0.99), 1)


# ---------------------------------------------------------------------------
# LED / indicator detection
# ---------------------------------------------------------------------------

def _roi_ratio(frame, coord: dict,
               spot_radius: int = 8, bg_radius: int = 25) -> float:
    """Spot/background brightness ratio at a coordinate, or 0.0 off-frame."""
    _, np = _require_cv()
    x, y = coord["x"], coord["y"]
    h, w = frame.shape[:2]
    gray = _to_gray(frame)
    sx1, sy1 = max(0, x - spot_radius), max(0, y - spot_radius)
    sx2, sy2 = min(w, x + spot_radius), min(h, y + spot_radius)
    spot = gray[sy1:sy2, sx1:sx2]
    if spot.size == 0:
        return 0.0
    spot_brightness = float(np.mean(spot))
    bx1, by1 = max(0, x - bg_radius), max(0, y - bg_radius)
    bx2, by2 = min(w, x + bg_radius), min(h, y + bg_radius)
    bg_brightness = float(np.mean(gray[by1:by2, bx1:bx2]))
    if bg_brightness < 1.0:
        bg_brightness = 1.0
    return spot_brightness / bg_brightness


def _lens_radii(config: dict) -> tuple:
    """(spot, background) half-widths for the lens ratio, from config."""
    return config.get("lens_spot_radius", 8), config.get("lens_bg_radius", 25)


def _roi_is_lit(frame, coord: dict,
                spot_radius: int = 8, bg_radius: int = 25,
                ratio: float = 1.15) -> bool:
    return _roi_ratio(frame, coord, spot_radius, bg_radius) >= ratio


# Two separate lit-thresholds. The four boiler STATUS LEDs (burner/circ/circ_aux/
# thermostat_demand) are dim GREEN LEDs; the camera is locked in IR/Night mode, where
# green emits almost no near-IR, so a lit status LED only reaches ~1.11-1.17x its local
# background (measured live during a firing 2026-07-20) while an off one sits ~0.85-0.96.
# The DISPLAY-MODE indicators (water_temp/air/gas_input/dhw_temp) are bright and reach
# ~1.29-1.46x. So the status LEDs need a much lower ratio (1.05, mid-gap between 0.96 off
# and 1.11 on) than the indicators keep (1.15) — a single 1.15 threshold read the burner
# and circ_aux pumps as OFF for most of every call even while gas input was pinned high.
_DEFAULT_LED_RATIO = 1.05        # boiler status LEDs (dim green, IR)
_DEFAULT_INDICATOR_RATIO = 1.15  # display-mode + dhw_temp indicators (bright)


# A spot centred on its LED lens sits far from the lit-threshold in BOTH states
# (measured 2026-09-06: 0.81 dark, and the equivalent re-centring lifted the lit
# indicators from ~1.18 to ~1.39). A spot that has drifted onto the bright bezel
# around the lens loses the dark end of that span and creeps up onto the bar,
# where sensor noise alone flips it. `_low_margin` names any spot whose ratio
# spends most of a cycle within `_MARGIN_BAND` of its threshold — the LED-side
# analogue of the "nothing decoded" warning that dates a display_warp drift.
_MARGIN_BAND = 0.03

# Minimum separation between a spot's dark and lit clusters. Aimed spots clear
# this easily (0.39-0.52 measured on the three cycling indicators); the drifted
# water_temp indicator managed 0.09 and was one noisy frame from misassigning a
# display mode. Only applied when a cycle actually observed both states.
_MIN_SEPARATION = 0.15


def _low_margin(ratios: dict, threshold: float, band: float = _MARGIN_BAND,
                min_separation: float = _MIN_SEPARATION):
    """Name spots whose lit/unlit decision this cycle rests on noise.

    Two ways that happens. A spot that never changes state but parks on the
    threshold (a drifted LED reading the bezel) is caught by `band`. A spot that
    does switch, but whose two clusters nearly touch, is caught by
    `min_separation` -- the majority test cannot see that one, because it spends
    most of the cycle comfortably dark.

    Returns [(name, detail)] with detail as the median ratio, or the observed
    dark->lit separation when that is what tripped.
    """
    flagged = []
    for name, samples in sorted(ratios.items()):
        if not samples:
            continue
        near = sum(1 for r in samples if abs(r - threshold) <= band)
        if near * 2 > len(samples):
            flagged.append((name, "median %.3f" % statistics.median(samples)))
            continue
        lit = [r for r in samples if r >= threshold]
        dark = [r for r in samples if r < threshold]
        if lit and dark:
            gap = min(lit) - max(dark)
            if gap < min_separation:
                flagged.append((name, "gap %.3f" % gap))
    return flagged


def _read_leds(frame, config: dict, ratios: dict = None) -> dict:
    ratio = config.get("led_ratio", _DEFAULT_LED_RATIO)
    leds = config.get("leds", {})
    out = {}
    for key, name in (("burner", "burnerOn"), ("circ", "circOn"),
                      ("circ_aux", "circAuxOn"),
                      ("thermostat_demand", "thermostatDemand")):
        r = _roi_ratio(frame, leds[key], *_lens_radii(config))
        out[name] = r >= ratio
        if ratios is not None:
            ratios.setdefault(key, []).append(r)
    return out


_DISPLAY_MODES = {"water_temp", "air", "gas_input"}


def _read_indicators(frame, config: dict, ratios: dict = None):
    """Return the active display mode (water_temp/air/gas_input), or None.

    dhw_temp is intentionally excluded: it is a boiler-status light that stays
    lit whenever DHW priority is active, independent of what the display shows.
    Use _read_dhw_priority() to read it as a boolean.

    With `ratios` given, every mode indicator is measured rather than stopping
    at the first lit one, so the cycle-end aim check sees all of them.
    """
    ratio = config.get("indicator_ratio", _DEFAULT_INDICATOR_RATIO)
    active = None
    for mode, coord in config.get("indicators", {}).items():
        if mode not in _DISPLAY_MODES:
            continue
        if active is not None and ratios is None:
            break
        r = _roi_ratio(frame, coord, *_lens_radii(config))
        if ratios is not None:
            ratios.setdefault(mode, []).append(r)
        if r >= ratio and active is None:
            active = mode
    return active


def _read_dhw_priority(frame, config: dict, ratios: dict = None) -> bool:
    """Return True if the DHW priority indicator is lit."""
    ratio = config.get("indicator_ratio", _DEFAULT_INDICATOR_RATIO)
    coord = config.get("indicators", {}).get("dhw_temp")
    if coord is None:
        return False
    r = _roi_ratio(frame, coord, *_lens_radii(config))
    if ratios is not None:
        ratios.setdefault("dhw_temp", []).append(r)
    return r >= ratio


# ---------------------------------------------------------------------------
# Error code classification
# ---------------------------------------------------------------------------

def _classify_error(display_str: str):
    """
    Return a normalised error code string if the 3-character display matches
    a known Sentry 2100 error pattern, else None.

    Rules (per Sentry 2100 manual):
    - d0 == 'E': error codes ER1–ER6, ER9.  d1 is always 'r' (7-seg); d2 is
      the digit.  Normalised form: 'ER' + d2  (e.g. "Er3" → "ER3").
    - d0 == 'A': status codes ASO or ASC.  d1 is always 'S'/'5' (same 7-seg
      pattern); d2 is 'O'/'0' or 'C'.  Normalised: 'AS' + ('O'|'C').
    - Any other d0: not an error code.
    """
    s = display_str.strip()
    if len(s) != 3:
        return None
    d0 = s[0].upper()
    if d0 == "E":
        return "ER" + s[2]          # d2 is always a digit; preserve as-is
    if d0 == "A":
        d2 = s[2].upper()
        d2_norm = "O" if d2 == "0" else d2   # '0' and 'O' share 7-seg pattern
        return "AS" + d2_norm
    return None


# ---------------------------------------------------------------------------
# Boiler status derivation
# ---------------------------------------------------------------------------

def _compute_status(raw: dict) -> str:
    """
    Derive a human-readable boiler status string from a poll cycle result.

    Priority order (highest wins):
    1. Error code present  → error string (e.g. "ER3", "ASO")
    2. DHW priority active → "dh2o"
    3. Burner firing       → "Run"
    4. Thermostat demand   → "Call"
    5. Otherwise           → "Idle"

    Emitted every cycle so WilhelmSK never shows a stale-data indicator.
    """
    if "error_code" in raw:
        return raw["error_code"]
    if raw.get("dhw_priority"):
        return "dh2o"
    leds = raw.get("leds", {})
    if leds.get("burnerOn"):
        return "Run"
    if leds.get("thermostatDemand"):
        return "Call"
    return "Idle"


# ---------------------------------------------------------------------------
# Unit conversion
# ---------------------------------------------------------------------------

def _f_to_k(f: float) -> float:
    return round((f - 32) * 5 / 9 + 273.15, 2)


# ---------------------------------------------------------------------------
# Reading plausibility (range-sanity)
# ---------------------------------------------------------------------------

# Per-mode plausible ranges for the displayed value. A CV misread — a phantom
# hundreds digit, or a compression-noise segment — usually lands outside these
# and is rejected before it can reach Signal K. Wrong reads that still fall
# inside the range are caught by the median-of-samples vote in _poll_cycle.
_SANE_RANGE = {
    "water_temp": (40.0, 205.0),   # boiler water °F: idle ~80s, firing peak ~200
    "air":        (-40.0, 140.0),  # outdoor air °F
    "gas_input":  (40.0, 240.0),   # Ti-200 gas-input scale (0 = off, handled below)
}

# Idle ceiling for water temperature. With the burner LED dark (boiler idle, or
# coasting down after a call) the water physically cannot sit near its firing
# peak, so a read at or above this is the phantom-hundreds-digit misread — a real
# ~98 read gaining a spurious leading '1' -> 198 — rather than a true value. It
# survives the absolute range (198 < 205) and, if the bad frame persists, the
# per-cycle median too, so the absolute range alone can't catch it. Set above the
# early-cooldown band (~165-180 just after the burner drops) so the genuine
# cooldown curve is preserved; only the impossible idle-spike is rejected.
_WATER_IDLE_CEILING = 185.0


def _reading_sane(mode: str, value_str: str, burner_on=None,
                  idle_ceiling: float = _WATER_IDLE_CEILING):
    """Parse a display string to float and bounds-check it for the given mode.
    Returns the float if plausible, else None.

    When ``mode`` is ``water_temp`` and ``burner_on`` is explicitly ``False``,
    the idle ceiling also applies (see ``_WATER_IDLE_CEILING``): a value at/above
    it with the burner off is the phantom-hundreds-digit misread and is rejected.
    Firing reads (``burner_on`` True) are bounded only by the absolute range, so
    genuine peaks pass. ``burner_on=None`` (unknown) skips the idle check."""
    try:
        v = float(value_str)
    except (ValueError, TypeError):
        return None
    if mode == "gas_input" and v == 0:
        return 0.0                 # burner off / idle — a valid 0
    lo, hi = _SANE_RANGE.get(mode, (float("-inf"), float("inf")))
    if not (lo <= v <= hi):
        return None
    if mode == "water_temp" and burner_on is False and v >= idle_ceiling:
        return None
    return v


# ---------------------------------------------------------------------------
# Polling loop — shared by status() and the __main__ block
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Registration: track camera creep and re-derive the quad and lens spots
# ---------------------------------------------------------------------------

_REG_DEFAULTS = {
    "enabled": True,
    "state_dir": "/var/lib/pivac",   # reference structure + last shift
    "max_shift": 15,                 # px; beyond this it is a knock, not creep
    "min_score": 0.6,                # normalised correlation floor for a match
    "min_margin": 40,                # decodeMargin needed to capture a reference
    "history": 3,                    # cycles in the median that becomes the shift
    "pad": 60,                       # region margin around quad + lenses, px
    "border": 24,                    # template inset = search range, px
    "blur_sigma": 6,                 # high-pass radius for the structure image
    "mask_pad": 8,                   # digit-area mask grown by this, px
}

_REG_FILE = "sentry-registration.npz"

# Module state: one camera, one reference, persists across cycles in the daemon.
_REG = {"key": None, "ref": None, "mask": None, "region": None,
        "shift": (0.0, 0.0), "history": [], "score": None,
        "path": None, "warned": set()}


def _np_minimum(a, b):
    _, np = _require_cv()
    return np.minimum(a, b, out=a)


def _reg_cfg(config: dict) -> dict:
    return dict(_REG_DEFAULTS, **(config.get("registration") or {}))


def _calibration_key(config: dict) -> str:
    """Fingerprint of the calibrated coordinates. Any edit to them resets the
    reference, so a manual recalibration always wins over the tracker."""
    warp = config["display_warp"]
    payload = {
        "corners": [[c["x"], c["y"]] for c in warp["corners"]],
        "dst": [warp["dst_w"], warp["dst_h"]],
        "leds": {k: [v["x"], v["y"]] for k, v in config.get("leds", {}).items()},
        "indicators": {k: [v["x"], v["y"]]
                       for k, v in config.get("indicators", {}).items()},
    }
    return hashlib.sha1(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:12]


def _registration_region(config: dict, frame_shape, pad: int):
    """(x0, y0, x1, y1) around the quad and every lens, clamped to the frame."""
    xs, ys = [], []
    for c in config["display_warp"]["corners"]:
        xs.append(c["x"]); ys.append(c["y"])
    for key in ("leds", "indicators"):
        for v in config.get(key, {}).values():
            xs.append(v["x"]); ys.append(v["y"])
    h, w = frame_shape[:2]
    return (max(0, int(min(xs)) - pad), max(0, int(min(ys)) - pad),
            min(w, int(max(xs)) + pad), min(h, int(max(ys)) + pad))


def _structure(acc_min, sigma: float):
    """High-passed per-pixel minimum: the fixed structure of the panel."""
    cv2, np = _require_cv()
    m = acc_min.astype(np.float32)
    return m - cv2.GaussianBlur(m, (0, 0), sigma)


def _digit_mask(shape, corners, region, pad: int):
    """255 everywhere except the digit area (the quad grown by ``pad``), in
    region coordinates, so the match ignores whatever the display shows."""
    cv2, np = _require_cv()
    x0, y0 = region[0], region[1]
    mask = np.full(shape, 255, np.uint8)
    pts = np.array([[c["x"] - x0, c["y"] - y0] for c in corners], np.int32)
    cv2.fillConvexPoly(mask, pts, 0)
    k = 2 * pad + 1
    return cv2.erode(mask, np.ones((k, k), np.uint8))


def _register(ref, cur, mask, border: int):
    """Translation (dx, dy, score) that moves the reference structure onto the
    current one: masked normalised cross-correlation of the reference, inset by
    ``border`` on every side, slid across the current image, with a parabolic
    sub-pixel refinement at the peak. Measured on a 300-frame capture
    (2026-09-13): synthetic shifts to +/-15 px recovered exactly, sub-pixel to
    0.05 px, and an air-only reference against water-only frames read 0.02 px,
    so the digit content does not steer it. Beyond the search range the score
    falls to about 0.35."""
    cv2, np = _require_cv()
    t = ref[border:-border, border:-border]
    tm = mask[border:-border, border:-border]
    r = cv2.matchTemplate(cur, t, cv2.TM_CCOEFF_NORMED, mask=tm)
    r = np.nan_to_num(r, nan=-1.0)
    py, px = np.unravel_index(int(r.argmax()), r.shape)
    score = float(r[py, px])

    def refine(a, b, c):
        d = a - 2 * b + c
        return 0.0 if d == 0 else float(0.5 * (a - c) / d)

    sx = refine(r[py, px - 1], r[py, px], r[py, px + 1]) if 0 < px < r.shape[1] - 1 else 0.0
    sy = refine(r[py - 1, px], r[py, px], r[py + 1, px]) if 0 < py < r.shape[0] - 1 else 0.0
    return float(px - border + sx), float(py - border + sy), score


def _effective_config(config: dict, shift) -> dict:
    """The configured coordinates moved by the current registration shift:
    corners as floats (the warp takes them), lens spots rounded (they index)."""
    dx, dy = shift
    if not dx and not dy:
        return config
    out = dict(config)
    warp = dict(config["display_warp"])
    warp["corners"] = [{"x": c["x"] + dx, "y": c["y"] + dy} for c in warp["corners"]]
    out["display_warp"] = warp
    rx, ry = int(round(dx)), int(round(dy))
    for key in ("leds", "indicators"):
        if key in config:
            out[key] = {k: {"x": v["x"] + rx, "y": v["y"] + ry}
                        for k, v in config[key].items()}
    return out


def _reg_path(reg: dict) -> str:
    return os.path.join(reg["state_dir"], _REG_FILE)


def _reg_warn_once(tag: str, msg: str, *args):
    if tag not in _REG["warned"]:
        _REG["warned"].add(tag)
        logger.warning(msg, *args)


def _reg_clear_warn(tag: str):
    _REG["warned"].discard(tag)


def _reg_prepare(config: dict, reg: dict):
    """Called at the start of a cycle: bind the module state to the current
    calibration, loading a saved reference and last shift for it if any."""
    key = _calibration_key(config)
    if key == _REG["key"]:
        return
    _REG.update(key=key, ref=None, mask=None, region=None,
                shift=(0.0, 0.0), history=[], score=None, path=_reg_path(reg))
    _REG["warned"].clear()
    try:
        _, np = _require_cv()
        with np.load(_REG["path"], allow_pickle=False) as z:
            if str(z["key"]) == key:
                _REG.update(ref=z["ref"], mask=z["mask"],
                            region=tuple(int(v) for v in z["region"]),
                            shift=(float(z["shift"][0]), float(z["shift"][1])))
                _REG["history"] = [_REG["shift"]] if any(_REG["shift"]) else []
                logger.info("Sentry: registration reference loaded, shift (%+.1f, %+.1f) px",
                            *_REG["shift"])
            else:
                logger.info("Sentry: calibration changed; registration reference reset")
    except FileNotFoundError:
        pass
    except Exception as exc:  # a corrupt file is not worth a dead reader
        logger.warning("Sentry: registration state unreadable (%s); starting fresh", exc)


def _reg_persist(created: float):
    _, np = _require_cv()
    path = _REG["path"]
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "wb") as fh:
            np.savez(fh, key=np.array(_REG["key"]), ref=_REG["ref"], mask=_REG["mask"],
                     region=np.array(_REG["region"]), shift=np.array(_REG["shift"]),
                     created=np.array(created))
        os.replace(tmp, path)
        _reg_clear_warn("persist")
    except OSError as exc:
        _reg_warn_once("persist", "Sentry: cannot write registration state to %s (%s); "
                       "tracking continues in memory only until restart", path, exc)


def _reg_update(config: dict, reg: dict, acc_min, margin, misses: int):
    """End of cycle: capture the reference if there is none and the calibration
    read sound, else measure the creep and fold it into the applied shift.
    Returns (dx, dy, score) as applied for the next cycle."""
    if acc_min is None:
        return _REG["shift"] + (_REG["score"],)
    _, np = _require_cv()
    cur = _structure(acc_min, reg["blur_sigma"])

    if _REG["ref"] is None:
        if margin is not None and margin >= reg["min_margin"] and misses == 0:
            _REG["ref"] = cur
            _REG["mask"] = _digit_mask(cur.shape, config["display_warp"]["corners"],
                                       _REG["region"], reg["mask_pad"])
            _REG["shift"], _REG["history"], _REG["score"] = (0.0, 0.0), [], 1.0
            _reg_persist(time.time())
            logger.warning("Sentry: registration reference captured for calibration %s "
                           "(margin %.0f); camera creep is tracked from here", _REG["key"], margin)
        return _REG["shift"] + (_REG["score"],)

    if cur.shape != _REG["ref"].shape:
        _reg_warn_once("shape", "Sentry: frame size changed; registration reference reset")
        _REG.update(ref=None, mask=None, shift=(0.0, 0.0), history=[], score=None)
        return _REG["shift"] + (None,)

    dx, dy, score = _register(_REG["ref"], cur, _REG["mask"], reg["border"])
    _REG["score"] = score
    if score < reg["min_score"]:
        _reg_warn_once("score", "Sentry: registration match %.2f is under %.2f; holding the "
                       "last shift (%+.1f, %+.1f). Sustained, the view has changed more than "
                       "a creep: check the day/night lock, then recalibrate",
                       score, reg["min_score"], *_REG["shift"])
        return _REG["shift"] + (score,)
    _reg_clear_warn("score")
    if max(abs(dx), abs(dy)) > reg["max_shift"]:
        _reg_warn_once("range", "Sentry: registration measured a %+.1f, %+.1f px move, beyond "
                       "max_shift %d; holding (%+.1f, %+.1f). That is a knock: recalibrate "
                       "display_warp, leds and indicators", dx, dy, reg["max_shift"], *_REG["shift"])
        return _REG["shift"] + (score,)
    _reg_clear_warn("range")

    hist = _REG["history"][-(reg["history"] - 1):] + [(dx, dy)] if reg["history"] > 1 else [(dx, dy)]
    _REG["history"] = hist
    new = (statistics.median(h[0] for h in hist), statistics.median(h[1] for h in hist))
    old = _REG["shift"]
    _REG["shift"] = new
    if (round(new[0]), round(new[1])) != (round(old[0]), round(old[1])):
        logger.warning("Sentry: registration shift now (%+.1f, %+.1f) px, score %.2f "
                       "(was %+.1f, %+.1f); quad and lens spots follow", new[0], new[1],
                       score, old[0], old[1])
        _reg_persist(time.time())
    return _REG["shift"] + (score,)


def registration_shift(config: dict):
    """(dx, dy) saved for this calibration, or (0, 0). For tools that need the
    quad the reader is using now rather than the one in config.yml."""
    reg = _reg_cfg(config)
    try:
        _, np = _require_cv()
        with np.load(_reg_path(reg), allow_pickle=False) as z:
            if str(z["key"]) == _calibration_key(config):
                return float(z["shift"][0]), float(z["shift"][1])
    except Exception:
        pass
    return 0.0, 0.0


# ---------------------------------------------------------------------------
# Poll cycle
# ---------------------------------------------------------------------------

def _poll_cycle(config: dict) -> dict:
    """
    Open the RTSP stream, collect one stable reading per display mode plus LED
    states, release the stream, and return a raw dict:

        {
            "water_temp":  "179",   # raw display string, or absent if not seen
            "air":         "42",
            "gas_input":   "168",
            "error_code":  "ER3",   # present only if a non-numeric display was seen
            "dhw_priority": True,   # DHW priority indicator state
            "leds": {"burnerOn": True, ...},
        }
    """
    rtsp_url = config.get("rtsp_url")
    if not rtsp_url:
        raise ValueError("Sentry: 'rtsp_url' required in config")

    cycle_timeout    = config.get("cycle_timeout", 30)
    mode_stable_min  = config.get("mode_stable_frames", 3)
    min_samples      = config.get("min_samples", 3)
    idle_ceiling     = config.get("water_idle_ceiling", _WATER_IDLE_CEILING)

    # Registration: decode this cycle with the coordinates moved by the creep
    # measured so far, and accumulate the structure image for the next measure.
    reg = _reg_cfg(config)
    base = config
    if reg["enabled"] and "display_warp" in config:
        _reg_prepare(config, reg)
        config = _effective_config(base, _REG["shift"])
    acc_min = None

    cap = _open_stream(rtsp_url)
    logger.debug("Sentry: connected to RTSP stream, polling for up to %ds", cycle_timeout)

    # Drain initial buffer so we start on a fresh frame.
    for _ in range(5):
        cap.grab()

    samples      = {}    # mode -> [sane float readings this cycle]
    seen_modes   = set() # modes the display was stably in, decodable or not
    led_samples  = {}    # led key -> [bool reads this cycle] (voted at cycle end)
    dhw_samples  = []    # dhw-priority bool reads this cycle (voted at cycle end)
    led_ratios   = {}    # led key -> [raw spot/bg ratios] (aim check at cycle end)
    ind_ratios   = {}    # indicator key -> [raw spot/bg ratios] (same)
    seg_lit      = []    # segment brightness read as lit, stable mode frames
    seg_unlit    = []    # segment brightness read as unlit, same frames
    confirmed    = set() # modes with >= min_samples (enough to trust the median)
    error_code   = None
    last_frame   = None
    prev_mode    = None
    stable_count = 0
    deadline     = time.time() + cycle_timeout
    expected     = _DISPLAY_MODES & set(config.get("indicators", {}).keys())

    try:
        while time.time() < deadline:
            ret, frame = cap.read()
            if not ret or frame is None:
                continue
            last_frame = frame

            if reg["enabled"] and "display_warp" in base:
                if _REG["region"] is None:
                    _REG["region"] = _registration_region(base, frame.shape, reg["pad"])
                x0, y0, x1, y1 = _REG["region"]
                sub = _to_gray(frame)[y0:y1, x0:x1]
                acc_min = sub.copy() if acc_min is None else _np_minimum(acc_min, sub)

            mode  = _read_indicators(frame, config, ind_ratios)
            threshold, segments = _display_segments(frame, config)
            value = _decode_display(segments, threshold)

            # Track mode stability to skip transition-frame artefacts.
            if mode == prev_mode:
                stable_count += 1
            else:
                prev_mode    = mode
                stable_count = 0

            # Record that the display was stably in this mode, even if the value
            # failed to decode. Without this, a mode whose digits decode to an
            # unknown segment pattern every frame never reaches `samples` at all
            # and the cycle ends silently — the exact blind spot that let a
            # drifted warp quad starve water_temp unnoticed (2026-07-28).
            if mode is not None and stable_count >= mode_stable_min:
                seen_modes.add(mode)
                # Every segment of every digit, split by the side of the bar it
                # fell on, feeds the cycle's separation metric (decodeMargin).
                for digit in segments:
                    for b in digit.values():
                        (seg_lit if b >= threshold else seg_unlit).append(b)

            if "?" in value or stable_count < mode_stable_min:
                continue

            # Sample the LED/indicator states on every stable frame so the cycle
            # can resolve each by majority vote (one frame's IR glare can't flip
            # the result). The same per-frame read feeds the phantom guard below.
            frame_leds = _read_leds(frame, config, led_ratios)
            for k, v in frame_leds.items():
                led_samples.setdefault(k, []).append(bool(v))
            dhw_samples.append(_read_dhw_priority(frame, config, ind_ratios))

            if mode is None:
                code = _classify_error(value)
                if code:
                    error_code = code
                    logger.debug("Sentry: error/status code detected: '%s'", code)
                continue

            # Collect plausible readings for this mode. Out-of-range reads are
            # dropped here; the per-cycle median (below) then rejects the odd
            # one-frame digit misread that slips through the range check.
            sane = _reading_sane(mode, value)   # absolute range only
            if sane is None:
                logger.debug("Sentry: rejecting out-of-range '%s' = '%s'", mode, value)
                continue
            # Phantom-hundreds guard, evaluated lazily: only a water_temp read in
            # the suspect band (>= idle_ceiling) is worth the per-frame burner-LED
            # read. The burner LED disambiguates a real firing peak (lit) from a
            # phantom hundreds-digit spike on an idle reading (dark) -> reject.
            if (mode == "water_temp" and sane >= idle_ceiling
                    and frame_leds.get("burnerOn") is False):
                logger.debug("Sentry: rejecting phantom-hundreds water_temp '%s' "
                             "(burner off)", value)
                continue
            samples.setdefault(mode, []).append(sane)
            if len(samples[mode]) >= min_samples:
                confirmed.add(mode)

            if confirmed >= expected:
                logger.debug("Sentry: all display modes have >= %d samples", min_samples)
                break
    finally:
        cap.release()

    # Resolve each mode to the median of its plausible readings (outlier-robust,
    # and tolerant of a genuinely changing temperature). A mode with fewer than
    # min_samples reads is skipped this cycle rather than emitting a low-
    # confidence guess — the next cycle retries and the freshness alert covers
    # any prolonged gap. Stored as the rounded integer string the display shows.
    # A mode the display actually showed but that yielded no usable sample is a
    # CV failure, not a missed dwell — surface it. Modes the display never
    # reached this cycle stay silent.
    for mode in sorted(seen_modes - set(samples)):
        samples[mode] = []

    collected = {}
    misses = 0
    for mode, vals in samples.items():
        if len(vals) >= min_samples:
            collected[mode] = str(int(round(statistics.median(vals))))
            continue
        misses += 1
        if vals:
            logger.warning("Sentry: '%s' only %d plausible read(s) this cycle (%s); "
                           "skipping", mode, len(vals), vals)
        else:
            # Shown on the display for several stable frames yet nothing decoded:
            # a CV failure, not a missed dwell. Sustained, this is what a drifted
            # display_warp quad looks like from the inside (2026-07-28).
            logger.warning("Sentry: '%s' was displayed but nothing decoded this "
                           "cycle; skipping. Sustained, suspect the display_warp "
                           "calibration or a camera day/night flip", mode)

    # Resolve LED/indicator states by majority vote over the cycle's frames so a
    # single IR-glare frame can't flip burnerOn (which otherwise flickered the
    # Run/Idle status). Fall back to a last-frame read if no stable frames were
    # collected (e.g. the whole cycle showed transition artefacts).
    def _vote(bools):
        return sum(1 for b in bools if b) * 2 > len(bools)

    if led_samples:
        leds = {k: _vote(v) for k, v in led_samples.items()}
    elif last_frame is not None:
        leds = _read_leds(last_frame, config)
    else:
        leds = {}

    if dhw_samples:
        dhw_priority = _vote(dhw_samples)
    elif last_frame is not None:
        dhw_priority = _read_dhw_priority(last_frame, config)
    else:
        dhw_priority = False

    # A spot sitting on its own threshold reports a state it has not measured.
    # Sustained, this means the coordinate has drifted off its LED lens onto the
    # surrounding bezel -- re-aim `leds`/`indicators` the way `display_warp` is
    # re-aimed, and in the same pass (they share the camera's drift).
    for label, ratios, thr in (
            ("leds", led_ratios, config.get("led_ratio", _DEFAULT_LED_RATIO)),
            ("indicators", ind_ratios,
             config.get("indicator_ratio", _DEFAULT_INDICATOR_RATIO))):
        flagged = _low_margin(ratios, thr)
        if flagged:
            logger.warning(
                "Sentry: %s %s decided this cycle on the %.2f lit-threshold by a "
                "margin too small to be a measurement. Sustained, re-aim the %s "
                "coordinates onto the LED lens centres",
                label,
                ", ".join("%s (%s)" % (n, d) for n, d in flagged),
                thr, label)

    result = dict(collected)
    if error_code:
        result["error_code"] = error_code
    result["leds"] = leds
    result["dhw_priority"] = dhw_priority
    result["decode_misses"] = misses
    result["decode_margin"] = _segment_margin(seg_lit, seg_unlit)

    if reg["enabled"] and "display_warp" in base:
        dx, dy, score = _reg_update(base, reg, acc_min, result["decode_margin"], misses)
        result["registration"] = {"dx": dx, "dy": dy, "score": score}

    return result


# ---------------------------------------------------------------------------
# Module entry point
# ---------------------------------------------------------------------------

_MODE_SK = {
    "water_temp": "hvac.boiler.sentry.waterTemp",
    "air":        "hvac.boiler.sentry.outdoorTemp",
    "gas_input":  "hvac.boiler.sentry.gasInputValue",
}

_LED_SK = {
    "burnerOn":         "hvac.boiler.sentry.burnerOn",
    "circOn":           "hvac.boiler.sentry.circOn",
    "circAuxOn":        "hvac.boiler.sentry.circAuxOn",
    "thermostatDemand": "hvac.boiler.sentry.thermostatDemand",
}


def status(config={}, output="default"):
    """
    Poll the Sentry 2100 display and return current boiler state.

    In default output mode returns a flat dict of Signal K path -> value pairs.
    In 'signalk' output mode returns a Signal K delta structure.
    """
    raw = _poll_cycle(config)

    if output == "signalk":
        from pivac import sk_init_deltas, sk_add_source, sk_add_value
        deltas = sk_init_deltas()
        sk_source = sk_add_source(deltas)

    result = {}

    gas_emitted = False
    for mode, sk_path in _MODE_SK.items():
        if mode not in raw:
            continue
        value_str = raw[mode]
        try:
            val = float(value_str)
        except ValueError:
            logger.warning("Sentry: could not parse '%s' value '%s' as number",
                           mode, value_str)
            continue

        if mode == "gas_input":
            sk_val = int(val)
            gas_emitted = True
        else:
            sk_val = val  # raw °F as shown on display — no conversion

        if output == "signalk":
            sk_add_value(sk_source, sk_path, sk_val)
        else:
            result[sk_path] = sk_val
        logger.debug("Sentry: %s = %s", sk_path, sk_val)

    # Idle-fill gas input. waterTemp/outdoorTemp/gasInputValue are only emitted on
    # cycles where the display actually rotated to that mode; at idle the display
    # shows gas-input mode infrequently, so gasInputValue would gap for many minutes
    # and look stale on the chart. But when the burner LED (read every cycle) is off,
    # the firing rate IS 0 — so emit 0 every cycle to keep the series dense/fresh at
    # idle. When firing (burnerOn True) we never fabricate a value: the real reading
    # is emitted the next cycle the display shows gas mode (fast when active).
    if not gas_emitted and raw.get("leds", {}).get("burnerOn") is False:
        gas_path = _MODE_SK["gas_input"]
        if output == "signalk":
            sk_add_value(sk_source, gas_path, 0)
        else:
            result[gas_path] = 0
        logger.debug("Sentry: %s = 0 (idle fill; burner off, gas mode not shown this cycle)", gas_path)

    boiler_status = _compute_status(raw)
    sk_path = "hvac.boiler.sentry.status"
    if output == "signalk":
        sk_add_value(sk_source, sk_path, boiler_status)
    else:
        result[sk_path] = boiler_status
    if raw.get("error_code"):
        logger.info("Sentry: status = %s (error active)", boiler_status)
    else:
        logger.debug("Sentry: status = %s", boiler_status)

    dhw_priority = int(raw.get("dhw_priority", False))
    sk_path = "hvac.boiler.sentry.dhwPriority"
    if output == "signalk":
        sk_add_value(sk_source, sk_path, dhw_priority)
    else:
        result[sk_path] = dhw_priority
    logger.debug("Sentry: %s = %s", sk_path, dhw_priority)

    for led_key, sk_path in _LED_SK.items():
        val = int(raw["leds"].get(led_key, False))
        if output == "signalk":
            sk_add_value(sk_source, sk_path, val)
        else:
            result[sk_path] = val
        logger.debug("Sentry: %s = %s", sk_path, val)

    # Reader health, published every cycle so a drifting calibration shows on a
    # chart and can alert (sentry-decode-margin) before any value goes wrong.
    # decodeMargin: lit/unlit segment separation in grey levels (see
    # _segment_margin); decodeMisses: modes shown this cycle but not decoded.
    health = {
        "hvac.boiler.sentry.decodeMisses": int(raw.get("decode_misses", 0)),
    }
    if raw.get("decode_margin") is not None:
        health["hvac.boiler.sentry.decodeMargin"] = float(raw["decode_margin"])
    # registrationX/Y: the camera creep (px) the quad and lens spots were moved
    # by this cycle; registrationScore: the match behind it (1.0 = reference).
    if raw.get("registration"):
        r = raw["registration"]
        health["hvac.boiler.sentry.registrationX"] = round(float(r["dx"]), 2)
        health["hvac.boiler.sentry.registrationY"] = round(float(r["dy"]), 2)
        if r.get("score") is not None:
            health["hvac.boiler.sentry.registrationScore"] = round(float(r["score"]), 3)
    for sk_path, val in health.items():
        if output == "signalk":
            sk_add_value(sk_source, sk_path, val)
        else:
            result[sk_path] = val
        logger.debug("Sentry: %s = %s", sk_path, val)

    if output == "signalk":
        return deltas
    return result


# ---------------------------------------------------------------------------
# Standalone test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import json
    import sys
    logging.basicConfig(
        format="%(name)s %(levelname)s: %(message)s",
        level=logging.DEBUG,
    )
    try:
        import yaml
    except ImportError:
        sys.exit("PyYAML required: pip install pyyaml --break-system-packages")

    cfg_path = "/etc/pivac/config.yml"
    if len(sys.argv) > 1:
        cfg_path = sys.argv[1]
    with open(cfg_path) as f:
        full_config = yaml.safe_load(f)
    config = full_config.get("pivac.Sentry", {})
    print(json.dumps(status(config), indent=2))
