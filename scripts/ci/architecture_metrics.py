#!/usr/bin/env python3
"""Architecture metrics (HEX-E1) - ports, adapters, violations, coupling.

Emits JSON to stdout so CI can store it as a historical artifact::

    python scripts/ci/architecture_metrics.py > arch-metrics.json
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src" / "soar_lab"

LAYERS = {
    "domain": SRC / "domain",
    "application": SRC / "application",
    "infrastructure": SRC / "infrastructure",
    "interfaces": SRC / "interfaces",
    "bootstrap": SRC / "bootstrap",
}


def _ports() -> int:
    n = 0
    ports_dir = SRC / "domain" / "ports"
    for f in ports_dir.glob("*.py"):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ClassDef) and any(
                getattr(b, "id", getattr(b, "attr", "")) == "Protocol"
                for b in node.bases
            ):
                n += 1
    return n


def _layer_imports(layer_dir: Path) -> dict[str, int]:
    """Count soar_lab imports per target top-package for a layer."""
    counts: dict[str, int] = {}
    if not layer_dir.exists():
        return counts
    for f in layer_dir.rglob("*.py"):
        try:
            tree = ast.parse(f.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            mods: list[str] = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods = [node.module]
            for m in mods:
                if m.startswith("soar_lab."):
                    top = m.split(".")[1]
                    counts[top] = counts.get(top, 0) + 1
    return counts


def _adapters() -> int:
    n = 0
    for f in (SRC / "infrastructure").rglob("*.py"):
        try:
            tree = ast.parse(f.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        n += sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree))
    return n


def _collect() -> dict:
    coupling = {name: _layer_imports(d) for name, d in LAYERS.items()}
    return {
        "ports": _ports(),
        "adapter_classes": _adapters(),
        "layer_coupling": coupling,
        "forbidden_edges": {
            # edges that must always be zero (HEX-B1/B2)
            "domain->outer": sum(
                v for k, v in coupling["domain"].items() if k != "domain"
            ),
            "application->infrastructure": coupling["application"].get(
                "infrastructure", 0
            ),
            "application->interfaces": coupling["application"].get(
                "interfaces", 0
            ),
            "application->bootstrap": coupling["application"].get("bootstrap", 0),
            "infrastructure->application": coupling["infrastructure"].get(
                "application", 0
            ),
        },
    }


def main() -> int:
    metrics = _collect()
    if "--out" in sys.argv:
        # HEX-E1.2/B2.2: emit the machine metrics AND the health dashboard
        # as CI artifacts (historical record per commit).
        out_dir = Path(sys.argv[sys.argv.index("--out") + 1])
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "arch-metrics.json").write_text(
            json.dumps(metrics, indent=2) + "\n", encoding="utf-8"
        )
        (out_dir / "arch-health.md").write_text(_markdown(metrics), encoding="utf-8")
        print(f"wrote {out_dir}/arch-metrics.json + arch-health.md")
    elif "--markdown" in sys.argv:
        print(_markdown(metrics))
    else:
        json.dump(metrics, sys.stdout, indent=2)
        print()
    bad = [k for k, v in metrics["forbidden_edges"].items() if v]
    return 1 if bad else 0




def _markdown(metrics: dict) -> str:
    """Render the architecture health dashboard (HEX-E1.2)."""
    edges = metrics["forbidden_edges"]
    clean = all(v == 0 for v in edges.values())
    rows = [
        "| Indicador | Valor | Estado |",
        "|---|---|---|",
        f"| Puertos (Protocols) | {metrics['ports']} | - |",
        f"| Clases adaptador | {metrics['adapter_classes']} | - |",
        f"| domain -> outer | {edges['domain->outer']} | {'OK' if edges['domain->outer']==0 else 'VIOLATION'} |",
        f"| application -> infrastructure | {edges['application->infrastructure']} | {'OK' if edges['application->infrastructure']==0 else 'VIOLATION'} |",
        f"| application -> interfaces | {edges['application->interfaces']} | {'OK' if edges['application->interfaces']==0 else 'VIOLATION'} |",
        f"| application -> bootstrap | {edges['application->bootstrap']} | {'OK' if edges['application->bootstrap']==0 else 'VIOLATION'} |",
        f"| infrastructure -> application | {edges['infrastructure->application']} | {'OK' if edges['infrastructure->application']==0 else 'VIOLATION'} |",
        f"| **Pureza de dependencias** | {'100%' if clean else 'violada'} | {'PASS' if clean else 'FAIL'} |",
    ]
    coupling_rows = ["", "### Acoplamiento por capa (imports soar_lab)", "",
                     "| Capa | Destinos |", "|---|---|"]
    for layer, deps in metrics["layer_coupling"].items():
        coupling_rows.append(f"| {layer} | {deps} |")
    return "\n".join(
        ["# Architecture Health Dashboard", "",
         f"Generado por `scripts/ci/architecture_metrics.py` - hexagonal fitness (HEX-E1.2).",
         ""] + rows + coupling_rows + [""]
    )


if __name__ == "__main__":
    sys.exit(main())
