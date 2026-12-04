"""FastAPI application package — single composition root.

There is exactly one wiring: ``bootstrap/composition.py``'s
``CompositionRoot`` (used by the Dockerfile CMD and the ``soar-lab api``
CLI). This module delegates to it so ``uvicorn
soar_lab.interfaces.api:app`` resolves the SAME application instead of a
parallel, dependency-starved wiring.

HEX-C1: both ``create_app`` and ``app`` resolve lazily through
``__getattr__``. ``bootstrap.composition`` imports
``interfaces.api.main`` during its own load, so importing the
composition root eagerly here would deadlock whichever direction the
import arrives from — lazy resolution breaks the cycle in both orders.

Tests can skip eager instantiation entirely with ``SOAR_SKIP_EAGER_INIT``
— importing this package then performs no I/O, no client construction and
no settings resolution.
"""

import os

_SKIP_EAGER_INIT = os.getenv("SOAR_SKIP_EAGER_INIT", "").lower() in ("1", "true", "yes")


def __getattr__(name: str):
    if name == "create_app":
        from soar_lab.bootstrap.composition import create_app

        return create_app
    if name == "app":
        if _SKIP_EAGER_INIT:
            return None
        # Build once, then bind in module globals so later attribute
        # reads hit the cached app (uvicorn only looks it up once).
        from soar_lab.bootstrap.composition import create_app as _create_app

        built = _create_app()
        globals()["app"] = built
        return built
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["app", "create_app"]
