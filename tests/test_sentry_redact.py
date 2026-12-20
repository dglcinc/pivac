#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""pivac.Sentry keeps the camera's credentials out of its error text.

Dependency-free: run directly with

    python tests/test_sentry_redact.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pivac.Sentry import _redact_url  # noqa: E402


def test_user_and_password_removed():
    out = _redact_url("rtsp://user:secret@10.0.0.19:554/stream1")
    assert out == "rtsp://***@10.0.0.19:554/stream1"


def test_user_holding_an_at_sign():
    out = _redact_url("rtsp://name@example.com:secret@10.0.0.19:554/stream1")
    assert out == "rtsp://***@10.0.0.19:554/stream1"


def test_url_without_credentials_unchanged():
    url = "rtsp://10.0.0.19:554/stream1"
    assert _redact_url(url) == url


if __name__ == "__main__":
    test_user_and_password_removed()
    test_user_holding_an_at_sign()
    test_url_without_credentials_unchanged()
    print("ok")
