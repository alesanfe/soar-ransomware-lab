"""Architecture gates — test suite as an asset (eval 41).

Static invariants for the quality of the test suite itself, documented in
``docs/41-eval-test-suite.md``: the E2E oracle ratchet must stay seeded and
cover zero-oracle tests, the workflow exporter must scrub live secrets, and
the mutation gate must remain bounded.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "scripts" / "quality" / "e2e_oracle_audit.py"
BASELINE = ROOT / "tests" / "e2e" / "oracle_baseline.json"
EXPORT = ROOT / "scripts" / "maintenance" / "export_workflows.py"
CI = ROOT / ".github" / "workflows" / "ci.yml"
PYTEST_INI = ROOT / "pytest.ini"
PLAYBOOKS = ROOT / "playbooks"
SUPPLY_CHAIN = ROOT / "tests" / "contracts" / "test_supply_chain.py"


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


# --- Oracle audit ratchet ----------------------------------------------------

def test_oracle_baseline_exists_and_seeded():
    data = json.loads(_read(BASELINE))
    fps = data.get("fingerprints", [])
    assert len(fps) >= 50, "oracle baseline missing or too small — ratchet not seeded"


def test_oracle_audit_detects_zero_oracle_functions():
    src = _read(AUDIT)
    assert '"no_oracle"' in src or "'no_oracle'" in src
    assert "_has_any_oracle" in src


def test_oracle_audit_scans_for_swallowed_asserts():
    src = _read(AUDIT)
    for category in ("except_pass", "permissive_status", "arbitrary_sleep", "swallowed_assert"):
        assert category in src, f"audit lost check for {category}"


# --- Secret hygiene in tracked GitOps exports ---------------------------------

def test_exporter_scrubs_live_secrets():
    src = _read(EXPORT)
    assert "_scrub" in src, "export_workflows.py lost the secret-scrub step"
    assert "__INTERNAL_SERVICE_TOKEN__" in src or "_secret_placeholders" in src


def test_playbooks_carry_placeholders_not_live_tokens():
    """Tracked playbook exports must use __VAR__ placeholders, never live values."""
    for pb in PLAYBOOKS.glob("*.json"):
        body = _read(pb)
        for m in re.finditer(r'"(?:X-Service-Token|Authorization)"\s*:\s*"([^"]+)"', body):
            value = m.group(1)
            assert re.fullmatch(r"__[A-Z_]+__", value), (
                f"{pb.name} embeds a live credential header — scrub to placeholder"
            )


def test_supply_chain_scan_has_secret_allowlist_narrow():
    src = _read(SUPPLY_CHAIN)
    assert "ALLOWLIST" in src or "allowlist" in src.lower()


# --- Mutation gate stays bounded ----------------------------------------------

def test_mutation_gate_bounded_in_ci():
    lines = _read(CI).splitlines()
    for i, line in enumerate(lines):
        if "mutmut run" in line:
            window = " ".join(lines[i : i + 4])
            assert "--paths-to-mutate" in window, (
                "CI runs unbounded mutation testing — scope with --paths-to-mutate"
            )


def test_pytest_enforces_coverage_floor():
    """The 80% coverage floor must be enforced by config or Makefile flags."""
    sources = [
        ROOT / ".coveragerc",
        ROOT / "pyproject.toml",
        ROOT / "Makefile.win",
        ROOT / "Makefile.linux",
    ]
    found = False
    for src_path in sources:
        if src_path.exists():
            body = _read(src_path)
            m = re.search(r"(?:fail_under|cov-fail-under)\s*[= ]\s*(\d+)", body)
            if m and int(m.group(1)) >= 80:
                found = True
                break
    assert found, "coverage floor >=80% not found in .coveragerc/pyproject/Makefiles"


# --- Weak-oracle regression ----------------------------------------------------

def test_no_pass_only_test_bodies_in_atomic_suite():
    """TST-EVAL: no atomic test may be a bare `pass`/docstring placeholder."""
    atomic = ROOT / "tests" / "atomic"
    offenders = []
    for f in atomic.rglob("test_*.py"):
        tree = _read(f)
        for m in re.finditer(r"def (test_\w+)\([^)]*\):\s*\n((?:\s+.+\n)+)", tree):
            body = m.group(2)
            code_lines = [
                ln for ln in body.splitlines()
                if ln.strip() and not ln.strip().startswith(("#", '"""', "'''"))
            ]
            if not code_lines or all(ln.strip() in ("pass", "...") for ln in code_lines):
                offenders.append(f"{f.name}::{m.group(1)}")
    assert not offenders, f"hollow test bodies: {offenders}"


# --- TST-EVAL-2 (eval 60): ISO 29119 reporting + coverage criteria ------------

def test_ci_emits_junit_reports_for_test_jobs():
    """ISO 29119 test completion reporting: every CI test run must emit a
    JUnit artifact so results are preserved per-run (not console-only)."""
    src = _read(CI)
    for suite in ("tests/unit/", "tests/integration/", "tests/atomic"):
        assert suite in src, suite
    assert src.count("--junitxml=reports/junit/") >= 3
    assert src.count("name: junit-") >= 3


def test_branch_coverage_enabled():
    """Line-only coverage hides untested branch paths (ISO 29119 coverage
    criteria). .coveragerc must keep branch=True."""
    src = _read(ROOT / ".coveragerc")
    assert re.search(r"^branch\s*=\s*True", src, re.M)


def test_coverage_ratchet_declared():
    """The PR-level ratchet lives in codecov.yml — project regression and
    patch target must be declared, not left to defaults."""
    codecov = ROOT / "codecov.yml"
    if not codecov.exists():
        pytest.skip("codecov.yml not present in this runtime image")
    src = _read(codecov)
    assert "project:" in src and "patch:" in src and "target:" in src


def test_no_flaky_retry_plugin():
    """SAMM verification posture: flaky tests are defects, not retries.
    pytest-rerunfailures (or equivalent) must not be a dependency —
    masking flakiness hides real nondeterminism bugs."""
    for req in ("requirements.lock", "requirements-dev.lock", "requirements-test.lock"):
        p = ROOT / req
        if p.exists():
            assert "rerunfailures" not in _read(p).lower(), req
    assert "rerun" not in _read(PYTEST_INI).lower()


def test_secret_scanning_in_ci():
    """NIST SSDF RV.3 / SAMM: secret detection must run in the pipeline,
    not only locally (TruffleHog + custom scanner)."""
    src = _read(CI)
    assert "trufflehog" in src.lower()
    assert "scan_secrets" in src


# --- Manual poll-loop ratchet (E2E-TIME-001/002) ------------------------------

POLL_BASELINE = ROOT / "tests" / "e2e" / "poll_loop_baseline.json"
_MANUAL_LOOP = re.compile(r"while\s+.*time\.(time|monotonic)\s*\(\)")


def _current_poll_sites() -> set[str]:
    """file:line for every hand-rolled `while time.*()` poll loop in e2e TCs."""
    sites = set()
    for tc_dir in sorted((ROOT / "tests" / "e2e").glob("TC-*")):
        for py in tc_dir.rglob("*.py"):
            for i, line in enumerate(_read(py).splitlines(), 1):
                if _MANUAL_LOOP.search(line) and "wait_until" not in line:
                    rel = py.relative_to(ROOT).as_posix()
                    sites.add(f"{rel}:{i}")
    return sites


def test_pytest_budget_covers_internal_wait_budgets():
    """A pytest-timeout kill must never land before the test's own wait
    deadline — observed as TC-05's 900s pytest budget vs its 1200s
    WORKFLOW_TIMEOUT, which made every slow-mass run a guaranteed kill.

    Rule: for each TC-XX dir, the largest internal deadline (``X_TIMEOUT =
    N`` class constants plus resolved ``timeout("kind")``/``timeout_kind``
    values) plus setup/teardown slack must fit inside the pytest budget
    from ``tests/e2e/conftest.py`` ``TIMEOUTS``.
    """
    e2e = ROOT / "tests" / "e2e"
    conf = _read(e2e / "conftest.py")
    budgets = {f"TC-{m.group(1)}": int(m.group(2)) for m in re.finditer(r'"TC-(\d+|KPI-\d+)":\s*(\d+)', conf)}
    default_budget = int(re.search(r"DEFAULT_TIMEOUT = (\d+)", conf).group(1))

    kinds_src = _read(e2e / "base" / "timeouts.py")
    kinds = {m.group(1): int(m.group(2)) for m in re.finditer(r'"(\w+)":\s*(\d+)', kinds_src)}

    slack = 120  # sends, ES/refresh checks, teardown after the wait
    violations = []
    for tc_dir in sorted(e2e.glob("TC-*")):
        tc = tc_dir.name
        budget = budgets.get(tc, default_budget)
        internal_max = 0
        for f in tc_dir.glob("test_*.py"):
            src = _read(f)
            for m in re.finditer(r"^\s*(\w*TIMEOUT\w*)\s*=\s*(\d+)", src, re.M):
                if not m.group(1).startswith(("SELF", "self")):
                    internal_max = max(internal_max, int(m.group(2)))
            for m in re.finditer(r'timeout(?:_kind)?\s*[=(]\s*"(\w+)"', src):
                internal_max = max(internal_max, kinds.get(m.group(1), 0))
        if internal_max and internal_max + slack > budget:
            violations.append(f"{tc}: internal {internal_max}s + {slack}s slack > pytest {budget}s")
    assert not violations, (
        "pytest-timeout budget smaller than the test's own wait deadline "
        f"(guaranteed kill): {violations}"
    )


def test_no_term_query_on_alert_id_keyword_subfield():
    """``alert_id`` in ``soar-alerts`` is mapped ``{"type": "keyword"}`` —
    so ``term: alert_id.keyword`` addresses a sub-field that does not
    exist and ALWAYS returns zero hits. Verified live: same doc, term
    ``alert_id`` → 1 hit, term ``alert_id.keyword`` → 0 hits. Tests using
    the dead form either fail falsely (``==1``) or pass vacuously
    (``==0``) — both are broken oracles.
    """
    bad = []
    for f in sorted((ROOT / "tests" / "e2e").rglob("*.py")):
        for i, line in enumerate(_read(f).splitlines(), 1):
            if "alert_id.keyword" in line and "noqa" not in line:
                bad.append(f"{f.relative_to(ROOT)}:{i}")
    assert not bad, (
        "term queries on dead sub-field alert_id.keyword (always 0 hits "
        f"— field itself is keyword-typed): {bad}"
    )


def test_manual_poll_loops_do_not_grow():
    """TIME-001: hand-rolled `while time.time()` polls must only shrink.

    Every remaining site is registered in ``poll_loop_baseline.json``;
    new manual loops must use ``self.wait_until(timeout_kind=...)`` —
    the baseline may only lose entries, never gain them.
    """
    baseline = set(json.loads(_read(POLL_BASELINE))["manual_poll_loops"])
    current = _current_poll_sites()
    new_sites = current - baseline
    assert not new_sites, (
        f"New manual poll loops detected — use wait_until(timeout_kind=...): "
        f"{sorted(new_sites)}"
    )


def test_poll_loop_baseline_reflects_reality():
    """The baseline must not keep stale entries: every registered site must
    still contain a manual loop line (migrated sites must be re-baselined)."""
    baseline = set(json.loads(_read(POLL_BASELINE))["manual_poll_loops"])
    current = _current_poll_sites()
    stale = baseline - current
    # Allow small line-number drift within the same file: compare file sets.
    baseline_files = {s.rsplit(":", 1)[0] for s in baseline}
    current_files = {s.rsplit(":", 1)[0] for s in current}
    stale_files = baseline_files - current_files
    assert not stale_files, (
        f"Baseline lists files with no remaining manual loops — regenerate "
        f"poll_loop_baseline.json: {sorted(stale_files)} (raw stale: {len(stale)})"
    )
