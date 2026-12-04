#!/usr/bin/env python3
"""Coverage-guided fuzz target for the untrusted-input pipeline.

Fuzzes PayloadSanitizer and the JSON/alert envelope parsing that backs
``POST /api/v1/alerts`` — every byte of ``data`` crosses the same code an
attacker-controlled SIEM alert would. Run standalone (libFuzzer-style
batch via atheris) or under ClusterFuzzLite/OSS-Fuzz.
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import atheris

with atheris.instrument_imports():
    import json
    from soar_lab.security.sanitization import PayloadSanitizer

_sanitizer = PayloadSanitizer()


def TestOneInput(data: bytes) -> None:
    fdp = atheris.FuzzedDataProvider(data)
    raw = fdp.ConsumeString(sys.maxsize)

    # String/HTML/JS sanitizers must never raise on hostile input.
    _sanitizer._sanitize_string(raw, 512)
    try:
        _sanitizer.sanitize_html(raw)
    except ValueError:
        pass
    try:
        _sanitizer.sanitize_js(raw)
    except ValueError:
        pass

    # Fuzz the dict path: JSON parse + recursive sanitize, as the API does.
    blob = fdp.ConsumeString(sys.maxsize)
    try:
        parsed = json.loads(blob)
    except (json.JSONDecodeError, ValueError):
        return
    if isinstance(parsed, (dict, list, str, int, float, bool)) or parsed is None:
        _sanitizer.sanitize(parsed)


if __name__ == "__main__":
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()
