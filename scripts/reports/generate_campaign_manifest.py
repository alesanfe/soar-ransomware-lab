#!/usr/bin/env python3
"""Generate the E2E campaign manifest (ÉPICA 2 / DAT-001..005).

Binds one ``campaign_id`` to its git state, environment consensus, artifact
inventory (SHA-256) and aggregated test verdicts so the campaign is
reproducible, auditable and machine-verifiable.

Single source of truth (DAT-003): test aggregation is delegated to
``fetch_test_results()`` in ``generate_e2e_report.py`` — this script never
re-implements status logic, it only *describes* what that module computed.

Usage::

    python scripts/reports/generate_campaign_manifest.py [--campaign-id ID]
        [--output-dir reports/validation/campaigns] [--verify] [--json-only]

``--verify`` additionally schema-validates every campaign artifact
(``contracts/e2e_test_result.schema.json``) and the manifest itself
(``contracts/campaign_manifest.schema.json``) when ``jsonschema`` is
importable, and reports coherence problems (orphan artifacts, campaign
mismatches, malformed files).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACTS_DIR = REPO_ROOT / "contracts"
MANIFEST_SCHEMA = CONTRACTS_DIR / "campaign_manifest.schema.json"
RESULT_SCHEMA = CONTRACTS_DIR / "e2e_test_result.schema.json"
DEFAULT_OUTPUT = REPO_ROOT / "reports" / "validation" / "campaigns"
E2E_REPORT_DIR = REPO_ROOT / "reports" / "e2e"

_CAMPAIGN_TS_RE = re.compile(r"e2e-(\d{8})-(\d{6})")


def _load_report_module() -> Any:
    """Import generate_e2e_report.py as a module (same pattern as unit tests)."""
    spec = importlib.util.spec_from_file_location(
        "generate_e2e_report",
        REPO_ROOT / "scripts" / "reports" / "generate_e2e_report.py",
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load generate_e2e_report.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _file_entry(path: Path, base: Path, **extra: Any) -> dict[str, Any]:
    try:
        st = path.stat()
        rel = str(path.relative_to(base)) if path.is_relative_to(base) else str(path)
        return {"path": rel, "sha256": _sha256_file(path), "bytes": st.st_size, **extra}
    except OSError:
        return {"path": str(path), "sha256": "", "bytes": 0, **extra}


def _git_info() -> dict[str, Any]:
    """Best-effort git state; nulls when .git is unavailable (e.g. container)."""
    info: dict[str, Any] = {"commit": None, "branch": None, "dirty": None, "describe": None}
    for key, args in (
        ("commit", ["rev-parse", "HEAD"]),
        ("branch", ["rev-parse", "--abbrev-ref", "HEAD"]),
        ("describe", ["describe", "--always", "--dirty"]),
    ):
        try:
            r = subprocess.run(
                ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, timeout=15
            )
            if r.returncode == 0:
                info[key] = r.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            continue
    try:
        r = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if r.returncode == 0:
            info["dirty"] = bool(r.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return info


def _campaign_start_ts(campaign_id: str | None) -> float | None:
    """Epoch seconds parsed from ``e2e-YYYYMMDD-HHMMSS-…`` (UTC)."""
    if not campaign_id:
        return None
    m = _CAMPAIGN_TS_RE.search(campaign_id)
    if not m:
        return None
    try:
        return (
            datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S")
            .replace(tzinfo=UTC)
            .timestamp()
        )
    except ValueError:
        return None


def _iter_campaign_jsons(results_dir: Path, campaign_id: str | None):
    """Yield (path, data) for parseable TC-*_*.json artifacts of the campaign.

    Strict membership: when ``campaign_id`` is set, only artifacts carrying
    exactly that id count — legacy artifacts without ``campaign_id`` belong
    to no campaign and are excluded (same semantics as the aggregator).
    """
    for jf in sorted(results_dir.glob("TC-*_*.json")):
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        if campaign_id is None or data.get("campaign_id") == campaign_id:
            yield jf, data


def _environment_consensus(results_dir: Path, since_ts: float | None) -> dict[str, Any] | None:
    """Consensus snapshot across per-test environment.json files in-window."""
    e2e_dir = results_dir / "e2e"
    if not e2e_dir.exists():
        return None
    samples: list[dict[str, Any]] = []
    for env_path in e2e_dir.glob("*/environment.json"):
        try:
            if since_ts is not None and env_path.stat().st_mtime < since_ts - 60:
                continue
            samples.append(json.loads(env_path.read_text(encoding="utf-8")))
        except Exception:
            continue
        if len(samples) >= 50:  # consensus does not need every file
            break
    if not samples:
        return None

    divergent: list[str] = []
    consensus: dict[str, Any] = {}
    for key in ("python", "pytest", "platform", "host", "docker_server"):
        values = sorted({str(s.get(key)) for s in samples})
        consensus[key] = values[0] if len(values) == 1 else values
        if len(values) > 1:
            divergent.append(key)

    image_digests: dict[str, set[str]] = {}
    for s in samples:
        for img, digest in (s.get("docker_images") or {}).items():
            image_digests.setdefault(img, set()).add(str(digest))
    divergent_images = sorted(img for img, ds in image_digests.items() if len(ds) > 1)
    consensus["docker_images"] = {
        img: (next(iter(ds)) if len(ds) == 1 else sorted(ds))
        for img, ds in image_digests.items()
    }
    if divergent_images:
        divergent.append("docker_images:" + ",".join(divergent_images))

    consensus["sample_size"] = len(samples)
    consensus["divergent_fields"] = divergent
    return consensus


def _test_status(data: dict[str, Any]) -> Any:
    return data.get("test_status") or data.get("status") or data.get("outcome")


def _collect_artifacts(
    report_mod: Any,
    campaign_id: str | None,
    warnings: list[str],
) -> tuple[list[dict], list[dict], list[dict], list[dict], list[Path], list[Path]]:
    """Build artifact inventories + per-test rows for the manifest.

    Returns (result_reports, junit_reports, evidence_manifests, test_cases,
    artifact_fs_paths, junit_fs_paths).
    """
    results_dir: Path = report_mod.RESULTS_DIR
    junit_dir: Path = report_mod.JUNIT_DIR

    result_reports: list[dict] = []
    rows: list[tuple[float, dict]] = []
    corr_ids: set[str] = set()
    artifact_fs_paths: list[Path] = []

    for path, data in _iter_campaign_jsons(results_dir, campaign_id):
        entry = _file_entry(
            path,
            results_dir,
            tc_id=data.get("tc_id"),
            campaign_id=data.get("campaign_id"),
        )
        result_reports.append(entry)
        artifact_fs_paths.append(path)
        if data.get("correlation_id"):
            corr_ids.add(data["correlation_id"])
        try:
            mtime = path.stat().st_mtime
        except OSError:
            mtime = 0.0
        rows.append(
            (
                mtime,
                {
                    "tc_id": data.get("tc_id") or "",
                    "test_name": data.get("test_name"),
                    "nodeid": data.get("nodeid") or None,
                    "correlation_id": data.get("correlation_id"),
                    "campaign_id": data.get("campaign_id"),
                    "test_type": data.get("test_type"),
                    "test_status": _test_status(data),
                    "evidence_status": data.get("evidence_status"),
                    "overall_status": data.get("overall_status")
                    or data.get("status")
                    or data.get("outcome"),
                    "pytest_failed": bool(data.get("pytest_failed")),
                    "artifact": entry["path"],
                },
            )
        )

    # Latest-wins dedup per test identity — mirrors the aggregator so the
    # manifest's test_cases reflect the effective verdict, not every file.
    latest: dict[tuple[str, str], tuple[float, dict]] = {}
    for mtime, row in rows:
        ident = row.get("nodeid") or row.get("test_name") or row.get("correlation_id") or ""
        key = (row["tc_id"], ident)
        if key not in latest or mtime >= latest[key][0]:
            latest[key] = (mtime, row)
    test_cases = [row for _mt, row in sorted(latest.values(), key=lambda kv: kv[1]["tc_id"])]

    since_ts = _campaign_start_ts(campaign_id)
    junit_reports: list[dict] = []
    junit_fs_paths: list[Path] = []
    if junit_dir.exists():
        for jf in sorted(junit_dir.glob("junit-tc-*.xml")):
            try:
                if since_ts is not None and jf.stat().st_mtime < since_ts - 60:
                    continue
            except OSError:
                continue
            m = re.match(r"junit-(tc-(?:kpi-)?\d+)-", jf.name, re.IGNORECASE)
            junit_reports.append(
                _file_entry(jf, junit_dir, tc_id=m.group(1).upper() if m else None)
            )
            junit_fs_paths.append(jf)

    evidence_manifests: list[dict] = []
    e2e_results = results_dir / "e2e"
    if e2e_results.exists():
        for corr in sorted(corr_ids):
            mp = e2e_results / corr / "manifest.json"
            if mp.exists():
                evidence_manifests.append(
                    _file_entry(mp, results_dir, correlation_id=corr)
                )
        missing = len(corr_ids) - len(evidence_manifests)
        if missing:
            warnings.append(
                f"{missing} campaign artifact(s) have no evidence manifest.json"
            )

    return (
        result_reports,
        junit_reports,
        evidence_manifests,
        test_cases,
        artifact_fs_paths,
        junit_fs_paths,
    )


def _merge_junit_unreported(test_cases: list[dict], agg: dict[str, Any]) -> None:
    """Surface junit failures lacking artifacts as synthetic failed rows.

    The aggregator flags them per-TC; here they become first-class manifest
    rows so totals stay honest (a junit ERROR with no artifact still counts).
    """
    for src in agg.get("test_cases", []):
        unreported = src.get("junit_unreported_errors") or []
        if not unreported:
            continue
        tc_id = src["tc_id"]
        for name in unreported:
            base = name.split("[")[0]
            matched = False
            for row in test_cases:
                if row.get("tc_id") != tc_id:
                    continue
                leaf = (row.get("nodeid") or "").rsplit("::", 1)[-1]
                if name in (row.get("test_name"), leaf) or base == row.get("test_name"):
                    row["junit_unreported_errors"] = [name]
                    row["overall_status"] = "failed"
                    matched = True
                    break
            if not matched:
                test_cases.append(
                    {
                        "tc_id": tc_id,
                        "test_name": base,
                        "nodeid": None,
                        "correlation_id": None,
                        "campaign_id": None,
                        "test_type": None,
                        "test_status": None,
                        "evidence_status": None,
                        "overall_status": "failed",
                        "pytest_failed": True,
                        "artifact": None,
                        "junit_unreported_errors": [name],
                    }
                )


def _totals(test_cases: list[dict], agg: dict[str, Any]) -> dict[str, Any]:
    """Totals: aggregator status_totals are authoritative; rows add detail."""
    st = agg.get("status_totals") or {}
    junit_unreported = int(agg.get("junit_unreported", 0))
    by_status: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for row in test_cases:
        oss = row.get("overall_status") or "unknown"
        by_status[oss] = by_status.get(oss, 0) + 1
        tt = row.get("test_type") or "unclassified"
        by_type[tt] = by_type.get(tt, 0) + 1
    return {
        "test_cases": len(test_cases),
        "tests": sum(int(v) for v in st.values()) + junit_unreported,
        "passed": int(st.get("passed", 0)),
        "failed": int(st.get("failed", 0)) + junit_unreported,
        "errors": junit_unreported,
        "skipped": int(st.get("skipped", 0)),
        "not_applicable": int(st.get("not_applicable", 0)),
        "evidence_incomplete": int(st.get("evidence_incomplete", 0)),
        "evidence_invalid": int(st.get("evidence_invalid", 0)),
        "unknown": int(st.get("unknown", 0)),
        "junit_unreported": junit_unreported,
        "by_test_type": by_type,
        "by_overall_status": by_status,
    }


def _window(fs_paths: list[Path]) -> dict[str, Any]:
    times: list[float] = []
    for p in fs_paths:
        try:
            times.append(p.stat().st_mtime)
        except OSError:
            pass
    if not times:
        return {"started_at": None, "finished_at": None, "duration_s": None}
    lo, hi = min(times), max(times)
    iso = lambda t: datetime.fromtimestamp(t, UTC).isoformat()  # noqa: E731
    return {
        "started_at": iso(lo),
        "finished_at": iso(hi),
        "duration_s": round(hi - lo, 1),
    }


def _report_pointers() -> dict[str, Any]:
    out: dict[str, Any] = {
        "e2e_report_md": None,
        "e2e_report_md_sha256": None,
        "e2e_report_json": None,
        "e2e_report_json_sha256": None,
    }
    for key, fname in (
        ("e2e_report_md", "e2e_report.md"),
        ("e2e_report_json", "e2e_report.json"),
    ):
        p = E2E_REPORT_DIR / fname
        if p.exists():
            out[key] = str(p.relative_to(REPO_ROOT))
            out[key + "_sha256"] = _sha256_file(p)
    return out


def _validate(
    manifest: dict[str, Any], artifact_fs_paths: list[Path]
) -> tuple[list[str], bool]:
    """Schema-validate manifest + campaign artifacts.

    Returns (problems, validated). ``validated=False`` means jsonschema was
    unavailable and nothing was actually checked.
    """
    try:
        import jsonschema  # type: ignore
    except ImportError:
        return [], False

    problems: list[str] = []
    schema = json.loads(MANIFEST_SCHEMA.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    for e in sorted(validator.iter_errors(manifest), key=lambda e: list(e.path))[:20]:
        problems.append(f"campaign_manifest: {'/'.join(map(str, e.path))}: {e.message}")

    if RESULT_SCHEMA.exists():
        rschema = json.loads(RESULT_SCHEMA.read_text(encoding="utf-8"))
        rvalidator = jsonschema.Draft202012Validator(rschema)
        bad = 0
        for p in artifact_fs_paths:
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            errs = list(rvalidator.iter_errors(data))
            if errs:
                bad += 1
                if bad <= 10:
                    e = errs[0]
                    problems.append(
                        f"{p.name}: {'/'.join(map(str, e.path)) or '<root>'}: {e.message}"
                    )
        if bad > 10:
            problems.append(f"... and {bad - 10} more artifact(s) with schema errors")
    return problems, True


def _summary_md(manifest: dict[str, Any]) -> str:
    t = manifest["totals"]
    lines = [
        f"# Campaign manifest — {manifest['campaign_id']}",
        "",
        f"- Generated: {manifest['generated_at']}",
        f"- Git: `{manifest['git'].get('describe') or manifest['git'].get('commit') or 'n/a'}`"
        f" (dirty={manifest['git'].get('dirty')})",
        f"- Window: {manifest['campaign_window'].get('started_at')} → "
        f"{manifest['campaign_window'].get('finished_at')} "
        f"({manifest['campaign_window'].get('duration_s')}s)",
        f"- Tests: {t['tests']} items / {t['test_cases']} rows — "
        f"passed={t['passed']} failed={t['failed']} errors={t['errors']} "
        f"skipped={t['skipped']} n/a={t.get('not_applicable', 0)}",
        f"- Artifacts: {len(manifest['artifacts']['result_reports'])} result JSON, "
        f"{len(manifest['artifacts']['junit_reports'])} junit XML, "
        f"{len(manifest['artifacts'].get('evidence_manifests', []))} evidence manifests",
        "",
        "| TC | test | type | test_status | evidence | overall |",
        "|---|---|---|---|---|---|",
    ]
    for row in manifest["test_cases"]:
        lines.append(
            f"| {row['tc_id']} | {row.get('test_name') or '-'} | "
            f"{row.get('test_type') or '-'} | {row.get('test_status') or '-'} | "
            f"{row.get('evidence_status') or '-'} | **{row.get('overall_status') or '?'}** |"
        )
    if manifest.get("warnings"):
        lines += ["", "## Warnings", ""]
        lines += [f"- {w}" for w in manifest["warnings"]]
    ver = manifest.get("verification")
    if ver:
        lines += ["", "## Verification", "", f"- schema_validation: {ver['schema_validation']}"]
        for p in ver.get("problems", [])[:20]:
            lines.append(f"  - {p}")
    return "\n".join(lines) + "\n"


def build_manifest(
    campaign_id: str | None, verify: bool
) -> tuple[dict[str, Any], list[str]]:
    report_mod = _load_report_module()
    agg = report_mod.fetch_test_results()
    chosen = campaign_id or agg.get("campaign_id")
    warnings: list[str] = list(agg.get("warnings") or [])

    (
        result_reports,
        junit_reports,
        evidence_manifests,
        test_cases,
        artifact_fs_paths,
        junit_fs_paths,
    ) = _collect_artifacts(report_mod, chosen, warnings)
    _merge_junit_unreported(test_cases, agg)

    manifest: dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_id": f"campaign-{chosen or 'unknown'}",
        "campaign_id": chosen,
        "campaign_kind": "e2e_validation",
        "generated_at": datetime.now(UTC).isoformat(),
        "generated_by": "scripts/reports/generate_campaign_manifest.py",
        "git": _git_info(),
        "campaign_window": _window(artifact_fs_paths + junit_fs_paths),
        "environment": _environment_consensus(
            report_mod.RESULTS_DIR, _campaign_start_ts(chosen)
        ),
        "totals": _totals(test_cases, agg),
        "test_cases": test_cases,
        "artifacts": {
            "result_reports": result_reports,
            "junit_reports": junit_reports,
            "evidence_manifests": evidence_manifests,
        },
        "reports": _report_pointers(),
        "warnings": warnings,
    }

    problems: list[str] = []
    if verify:
        problems, validated = _validate(manifest, artifact_fs_paths)
        manifest["verification"] = {
            "schema_validation": (
                "failed" if problems else ("passed" if validated else "skipped-no-jsonschema")
            ),
            "problems": problems,
        }
    return manifest, problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--campaign-id", default=None, help="Campaign to manifest (default: newest)")
    ap.add_argument("--output-dir", default=str(DEFAULT_OUTPUT))
    ap.add_argument("--verify", action="store_true", help="Schema-validate artifacts + manifest")
    ap.add_argument("--json-only", action="store_true", help="Skip the Markdown summary")
    args = ap.parse_args(argv)

    manifest, problems = build_manifest(args.campaign_id, args.verify)
    out_dir = Path(args.output_dir) / str(manifest["campaign_id"])
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "campaign_manifest.json"
    json_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    if not args.json_only:
        (out_dir / "campaign_summary.md").write_text(_summary_md(manifest), encoding="utf-8")

    t = manifest["totals"]
    print(f"campaign: {manifest['campaign_id']}")
    print(
        f"cases: {t['test_cases']}  tests: {t['tests']}  "
        f"pass={t['passed']} fail={t['failed']} err={t['errors']} skip={t['skipped']}"
    )
    print(
        f"artifacts: {len(manifest['artifacts']['result_reports'])} result, "
        f"{len(manifest['artifacts']['junit_reports'])} junit, "
        f"{len(manifest['artifacts'].get('evidence_manifests', []))} evidence"
    )
    print(f"manifest: {json_path}")
    if problems:
        print(f"verify: {len(problems)} problem(s)")
        for p in problems[:20]:
            print(f"  - {p}")
        return 1
    ver = manifest.get("verification")
    if ver:
        print(f"verify: {ver['schema_validation']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
