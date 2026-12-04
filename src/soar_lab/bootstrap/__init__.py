"""Bootstrap layer — the composition root of the hexagonal architecture.

This package is the outermost ring: it is the *only* place allowed to
import concrete infrastructure adapters, use cases and interface
assembly simultaneously, because its entire job is wiring them
together (HEX-C1).

Layout::

    bootstrap/
    ├── composition.py   — CompositionRoot + create_app factory
    ├── lifecycle.py     — startup/shutdown hooks (workers, GC, alerts)
    └── factories.py     — request-scoped use-case factories

Nothing inside ``domain/`` or ``application/`` may import from this
package — the dependency arrow points strictly inward→outward, with
bootstrap at the edge. The architecture gate
(``tests/architecture/test_hexagonal_imports.py``) enforces it.
"""
