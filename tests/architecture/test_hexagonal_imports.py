"""Architecture test: domain layer must not import infrastructure or
interfaces.

FASE 56 — N013: Añadir pruebas arquitectónicas automáticas que impidan
imports desde domain hacia infrastructure o interfaces.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest


def _get_imports(source: str) -> tuple[set[str], set[str]]:
    """Return (module imports, from X import modules) found at top level."""
    tree = ast.parse(source)
    modules: set[str] = set()
    from_modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                modules.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                from_modules.add(node.module.split(".")[0])
    return modules, from_modules


@pytest.mark.unit
@pytest.mark.architecture
def test_domain_does_not_import_infrastructure_or_interfaces():
    """Domain packages must not depend on infrastructure, interfaces or other
    outer layers."""
    project_root = Path(__file__).resolve().parents[2]
    domain_dir = project_root / "src" / "soar_lab" / "domain"
    assert domain_dir.exists(), f"Domain directory not found: {domain_dir}"

    forbidden_full_prefixes = {
        "soar_lab.infrastructure",
        "soar_lab.interfaces",
        "soar_lab.application",
        "soar_lab.scripts",
        "scripts",
        "soar_lab.api",
        "soar_lab.auth",
        "soar_lab.config",
        "soar_lab.data",
        "soar_lab.db",
        "soar_lab.logging",
        "soar_lab.resilience",
        "soar_lab.security",
        "soar_lab.simulator",
        "soar_lab.validation",
        "soar_lab.analytics",
        "soar_lab.common",
    }

    violations: list[str] = []
    for py_file in domain_dir.rglob("*.py"):
        source = py_file.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source)
        except SyntaxError as exc:
            violations.append(f"{py_file.relative_to(project_root)}: syntax error {exc}")
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module = alias.name
                    if any(module.startswith(p) for p in forbidden_full_prefixes):
                        violations.append(
                            f"{py_file.relative_to(project_root)}: forbidden import '{module}'"
                        )
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if any(module.startswith(p) for p in forbidden_full_prefixes):
                    violations.append(
                        f"{py_file.relative_to(project_root)}: forbidden from-import '{module}'"
                    )

    assert not violations, "Domain layer imports outer layers:\n" + "\n".join(violations)


# ---------------------------------------------------------------------------
# HEX-B1: application layer purity + dynamic-import detection
# ---------------------------------------------------------------------------

# Modules application code MUST NOT depend on — concrete adapters, the
# interface ring, the bootstrap assembly layer, and runtime scripts.
_APPLICATION_FORBIDDEN_PREFIXES = {
    "soar_lab.infrastructure",
    "soar_lab.interfaces",
    "soar_lab.bootstrap",
    "soar_lab.api",
    "soar_lab.scripts",
    "scripts",
    "soar_lab.simulator",
    "soar_lab.db",
}

# Cross-cutting libraries application may legitimately use — pure-Python
# helpers with no adapter/concrete-IO coupling (logging facade, settings,
# RBAC models, redaction, shared constants/exceptions).
_APPLICATION_ALLOWED_PREFIXES = {
    "soar_lab.domain",
    "soar_lab.application",
    "soar_lab.common",
    "soar_lab.config",
    "soar_lab.auth",
    "soar_lab.security",
    "soar_lab.data",
    "soar_lab.logging",
    "soar_lab.resilience",
    "soar_lab.validation",
}


def _scan_forbidden_imports(source_dir: Path, project_root: Path,
                            forbidden: set[str]) -> list[str]:
    """AST scan of a layer; reports ``file:line`` for every forbidden import.

    ``ast.walk`` visits nested nodes, so lazy/function-level imports are
    caught identically to top-level ones — the auth_service.py leaks
    (lazy ``from soar_lab.infrastructure...`` inside methods) would have
    failed this check.
    """
    violations: list[str] = []
    for py_file in sorted(source_dir.rglob("*.py")):
        rel = py_file.relative_to(project_root)
        try:
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            violations.append(f"{rel}: syntax error {exc}")
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if any(alias.name.startswith(p) for p in forbidden):
                        violations.append(
                            f"{rel}:{node.lineno}: forbidden import '{alias.name}'"
                        )
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                # relative imports resolve to the layer itself — level>0
                # is safe; level==0 module names checked against the list.
                if node.level == 0 and any(
                    module.startswith(p) for p in forbidden
                ):
                    violations.append(
                        f"{rel}:{node.lineno}: forbidden from-import '{module}'"
                    )
            elif isinstance(node, ast.Call):
                # Dynamic imports — importlib.import_module("...") and
                # __import__("...") with literal string args.
                func = node.func
                name = ""
                if isinstance(func, ast.Attribute) and func.attr == "import_module":
                    name = "importlib.import_module"
                elif isinstance(func, ast.Name) and func.id in (
                    "__import__",
                    "import_module",
                ):
                    name = func.id
                if name and node.args and isinstance(node.args[0], ast.Constant):
                    target = str(node.args[0].value)
                    if any(target.startswith(p) for p in forbidden):
                        violations.append(
                            f"{rel}:{node.lineno}: dynamic import "
                            f"'{name}({target!r})' bypasses static checks"
                        )
    return violations


@pytest.mark.unit
@pytest.mark.architecture
def test_application_does_not_import_outer_layers():
    """Application layer must not import infrastructure, interfaces,
    bootstrap or scripts — dependencies arrive via injected ports."""
    project_root = Path(__file__).resolve().parents[2]
    app_dir = project_root / "src" / "soar_lab" / "application"
    assert app_dir.exists(), f"Application directory not found: {app_dir}"

    violations = _scan_forbidden_imports(
        app_dir, project_root, _APPLICATION_FORBIDDEN_PREFIXES
    )
    assert not violations, (
        "Application layer imports outer layers "
        "(allowed: domain/common/config/auth/security/stdlib):\n"
        + "\n".join(violations)
    )


@pytest.mark.unit
@pytest.mark.architecture
def test_application_imports_stay_within_whitelist():
    """Application may only import domain + declared cross-cutting libs —
    anything else is an unreviewed coupling the architecture board must
    approve explicitly."""
    project_root = Path(__file__).resolve().parents[2]
    app_dir = project_root / "src" / "soar_lab" / "application"

    unexpected: list[str] = []
    for py_file in sorted(app_dir.rglob("*.py")):
        rel = py_file.relative_to(project_root)
        try:
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mod = node.module
            elif isinstance(node, ast.Import):
                mod = None
                for alias in node.names:
                    m = alias.name
                    if m.startswith("soar_lab.") and not any(
                        m.startswith(p) for p in _APPLICATION_ALLOWED_PREFIXES
                    ):
                        unexpected.append(f"{rel}:{node.lineno}: '{m}'")
            else:
                continue
            if mod and mod.startswith("soar_lab.") and not any(
                mod.startswith(p) for p in _APPLICATION_ALLOWED_PREFIXES
            ):
                unexpected.append(f"{rel}:{node.lineno}: '{mod}'")

    assert not unexpected, (
        "Application imports outside the allowed whitelist "
        "(domain/common/config/auth/security/data/logging/resilience/"
        "validation):\n" + "\n".join(unexpected)
    )


@pytest.mark.unit
@pytest.mark.architecture
def test_interface_routes_do_not_import_infrastructure():
    """Route modules must consume ports/use cases only — concrete
    adapters are wired by ``bootstrap/`` and injected via ``app.state``
    (HEX-A2/B2.1 adapter isolation fitness function)."""
    project_root = Path(__file__).resolve().parents[2]
    api_dir = project_root / "src" / "soar_lab" / "interfaces" / "api"

    route_forbidden = {
        "soar_lab.infrastructure",
        "soar_lab.bootstrap",
    }
    # main.py is the FastAPI assembly module — legitimately touches
    # telemetry/ws-ticket wiring; composition.py/lifecycle.py are
    # back-compat shims that import bootstrap by design.
    exempt = {"main.py", "composition.py", "lifecycle.py"}

    violations: list[str] = []
    for py_file in sorted(api_dir.glob("routes_*.py")):
        if py_file.name in exempt:
            continue
        violations.extend(
            _scan_forbidden_imports(
                Path(py_file), project_root, route_forbidden
            )
            if py_file.is_dir()
            else _scan_file(py_file, project_root, route_forbidden)
        )
    assert not violations, (
        "Route modules import concrete adapters/bootstrap "
        "(routes must consume injected ports):\n" + "\n".join(violations)
    )


@pytest.mark.unit
@pytest.mark.architecture
def test_infrastructure_does_not_import_application():
    """Driven adapters must not know the use-case layer — they implement
    ``domain.ports`` and are invoked by the composition root. Driving
    adapters (queue workers, consumers) are no exception: they invoke
    domain/input ports, never a concrete use case module
    (HEX-D1 — ``messaging/admission_worker`` was the violation this gates)."""
    project_root = Path(__file__).resolve().parents[2]
    infra_dir = project_root / "src" / "soar_lab" / "infrastructure"
    assert infra_dir.exists(), f"Infrastructure directory not found: {infra_dir}"

    violations = _scan_forbidden_imports(
        infra_dir, project_root, {"soar_lab.application"}
    )
    assert not violations, (
        "Infrastructure imports the application layer "
        "(adapters must implement domain ports, not consume use cases):\n"
        + "\n".join(violations)
    )


def _scan_file(py_file: Path, project_root: Path,
               forbidden: set[str]) -> list[str]:
    """Single-file variant of ``_scan_forbidden_imports``."""
    violations: list[str] = []
    rel = py_file.relative_to(project_root)
    try:
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
    except SyntaxError as exc:
        return [f"{rel}: syntax error {exc}"]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if any(alias.name.startswith(p) for p in forbidden):
                    violations.append(
                        f"{rel}:{node.lineno}: forbidden import '{alias.name}'"
                    )
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level == 0 and any(module.startswith(p) for p in forbidden):
                violations.append(
                    f"{rel}:{node.lineno}: forbidden from-import '{module}'"
                )
        elif isinstance(node, ast.Call):
            func = node.func
            name = ""
            if isinstance(func, ast.Attribute) and func.attr == "import_module":
                name = "importlib.import_module"
            elif isinstance(func, ast.Name) and func.id in (
                "__import__",
                "import_module",
            ):
                name = func.id
            if name and node.args and isinstance(node.args[0], ast.Constant):
                target = str(node.args[0].value)
                if any(target.startswith(p) for p in forbidden):
                    violations.append(
                        f"{rel}:{node.lineno}: dynamic import "
                        f"'{name}({target!r})' bypasses static checks"
                    )
    return violations
