"""Back-compat shim — the composition root moved to ``soar_lab.bootstrap``.

HEX-C1: canonical location is ``soar_lab.bootstrap.composition``.
This module re-exports its public surface so existing imports
(``from soar_lab.interfaces.api.composition import create_app``)
keep working during the migration window.
"""

from soar_lab.bootstrap.composition import (  # noqa: F401
    CompositionRoot,
    create_app,
)

__all__ = ["CompositionRoot", "create_app"]
