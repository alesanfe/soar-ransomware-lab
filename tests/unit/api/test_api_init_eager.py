#!/usr/bin/env python3
"""Eager-init branch: accessing ``app`` without SOAR_SKIP_EAGER_INIT
calls create_app. HEX-C1: resolution is lazy via module ``__getattr__`` —
the app builds on first attribute access, so the read must happen while
the factory patch is active."""

import importlib
import sys
from unittest.mock import patch


def test_eager_init_calls_create_app():
    import soar_lab.interfaces.api as pkg

    sentinel = object()
    with patch.dict("os.environ", {"SOAR_SKIP_EAGER_INIT": "0"}):
        import soar_lab.bootstrap.composition as comp

        with patch.object(comp, "create_app", return_value=sentinel) as ca:
            pkg = importlib.reload(pkg)
            # lazy __getattr__ resolves app on first access — must read it
            # while create_app is still patched.
            assert pkg.app is sentinel
            assert ca.called
    try:
        pass
    finally:
        # Restore skip-eager state for the rest of the suite.
        with patch.dict("os.environ", {"SOAR_SKIP_EAGER_INIT": "1"}):
            importlib.reload(pkg)
        sys.modules.pop("soar_lab.interfaces.api", None)
        import soar_lab.interfaces.api  # noqa: F401 — clean module state
