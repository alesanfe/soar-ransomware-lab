"""Evidence profiles per E2E test type (REP-001/REP-002/REP-003).

Every E2E test declares a ``test_type`` (taxonomy below).  Each type maps to
an *evidence profile* that defines which artifacts the per-test ``evidence/``
directory must contain.  Pipeline files that do not apply to a type are
``NOT_APPLICABLE`` — they never count as missing and never fail the test.

Per-file states (REP-002):
    PRESENT           file exists in the evidence directory
    MISSING           required file absent            -> evidence failure
    NOT_APPLICABLE    file does not apply to this type -> never a failure
    OPTIONAL_MISSING  optional file absent             -> informational only
    INVALID           file exists but is unreadable/corrupt -> evidence failure
"""

from __future__ import annotations

# ── Taxonomy (REP-001) ────────────────────────────────────────────────────────
TEST_TYPE_UNIT = "unit"
TEST_TYPE_INTEGRATION = "integration"
TEST_TYPE_SECURITY = "security"
TEST_TYPE_PERFORMANCE = "performance"
TEST_TYPE_PIPELINE_E2E = "pipeline_e2e"
TEST_TYPE_UI_E2E = "ui_e2e"
TEST_TYPE_ACCESSIBILITY = "accessibility"
TEST_TYPE_VISUAL_REGRESSION = "visual_regression"
TEST_TYPE_RESILIENCE = "resilience"

VALID_TEST_TYPES = frozenset(
    {
        TEST_TYPE_UNIT,
        TEST_TYPE_INTEGRATION,
        TEST_TYPE_SECURITY,
        TEST_TYPE_PERFORMANCE,
        TEST_TYPE_PIPELINE_E2E,
        TEST_TYPE_UI_E2E,
        TEST_TYPE_ACCESSIBILITY,
        TEST_TYPE_VISUAL_REGRESSION,
        TEST_TYPE_RESILIENCE,
    }
)

# Per-file evidence states (REP-002).
EVIDENCE_PRESENT = "present"
EVIDENCE_MISSING = "missing"
EVIDENCE_NOT_APPLICABLE = "not_applicable"
EVIDENCE_OPTIONAL_MISSING = "optional_missing"
EVIDENCE_INVALID = "invalid"

# Overall evidence_status values written to result artifacts (REP-003).
EVIDENCE_STATUS_COMPLETE = "complete"
EVIDENCE_STATUS_INCOMPLETE = "incomplete"
EVIDENCE_STATUS_NOT_APPLICABLE = "not_applicable"
EVIDENCE_STATUS_INVALID = "invalid"

# ── Pipeline artifact names ───────────────────────────────────────────────────
_PAYLOAD_JSON = "payload.json"
_WORKFLOW_EXECUTION_JSON = "workflow_execution.json"
_SERVICE_HEALTH_JSON = "service_health.json"
_DOCKER_STATE_JSON = "docker_state.json"
_PIPELINE_OPTIONAL = [
    "thehive_case.json",
    "cortex_jobs.json",
    "misp_data.json",
    "elasticsearch_docs.json",
    "opensearch_docs.json",
    "loki_logs.json",
]

# All pipeline artifact names — used to mark them NOT_APPLICABLE for test
# types whose evidence contract does not include the alert pipeline.
_ALL_PIPELINE_FILES = [
    _PAYLOAD_JSON,
    _WORKFLOW_EXECUTION_JSON,
    _SERVICE_HEALTH_JSON,
    _DOCKER_STATE_JSON,
    *_PIPELINE_OPTIONAL,
]

# UI-type tests run on the host where container-internal hostnames and the
# Docker socket are unreachable; their ``collect_evidence`` override skips
# pipeline export by design (the browser assertions ARE the evidence).
# Pipeline artifacts are therefore NOT_APPLICABLE for these types.
_UI_NOT_APPLICABLE = {name: EVIDENCE_NOT_APPLICABLE for name in _ALL_PIPELINE_FILES}


def _profile(
    *,
    required: list[str],
    optional: list[str],
    not_applicable: dict[str, str],
    evidence_applicable: bool,
) -> dict:
    return {
        "required": required,
        "optional": optional,
        "not_applicable": not_applicable,
        "evidence_applicable": evidence_applicable,
    }


EVIDENCE_PROFILES: dict[str, dict] = {
    # Alert-pipeline tests: the workflow execution plus service/docker state
    # are mandatory; integration artifacts are optional enrichment.
    TEST_TYPE_PIPELINE_E2E: _profile(
        required=[_WORKFLOW_EXECUTION_JSON, _SERVICE_HEALTH_JSON, _DOCKER_STATE_JSON],
        optional=list(_PIPELINE_OPTIONAL),
        not_applicable={_PAYLOAD_JSON: "conditional"},
        evidence_applicable=True,
    ),
    # Types that still exercise the alert pipeline inherit its profile.
    TEST_TYPE_RESILIENCE: _profile(
        required=[_WORKFLOW_EXECUTION_JSON, _SERVICE_HEALTH_JSON, _DOCKER_STATE_JSON],
        optional=list(_PIPELINE_OPTIONAL),
        not_applicable={_PAYLOAD_JSON: "conditional"},
        evidence_applicable=True,
    ),
    TEST_TYPE_SECURITY: _profile(
        required=[_WORKFLOW_EXECUTION_JSON, _SERVICE_HEALTH_JSON, _DOCKER_STATE_JSON],
        optional=list(_PIPELINE_OPTIONAL),
        not_applicable={_PAYLOAD_JSON: "conditional"},
        evidence_applicable=True,
    ),
    TEST_TYPE_PERFORMANCE: _profile(
        required=[_WORKFLOW_EXECUTION_JSON, _SERVICE_HEALTH_JSON, _DOCKER_STATE_JSON],
        optional=list(_PIPELINE_OPTIONAL),
        not_applicable={_PAYLOAD_JSON: "conditional"},
        evidence_applicable=True,
    ),
    TEST_TYPE_INTEGRATION: _profile(
        required=[_WORKFLOW_EXECUTION_JSON, _SERVICE_HEALTH_JSON, _DOCKER_STATE_JSON],
        optional=list(_PIPELINE_OPTIONAL),
        not_applicable={_PAYLOAD_JSON: "conditional"},
        evidence_applicable=True,
    ),
    # Pure-UI types: no pipeline evidence is produced or required.  The
    # functional result is the pytest/browser assertion outcome; visual
    # artifacts live under reports/e2e/ui-screenshots/ (campaign-level).
    TEST_TYPE_UI_E2E: _profile(
        required=[],
        optional=[],
        not_applicable=dict(_UI_NOT_APPLICABLE),
        evidence_applicable=False,
    ),
    TEST_TYPE_ACCESSIBILITY: _profile(
        required=[],
        optional=[],
        not_applicable=dict(_UI_NOT_APPLICABLE),
        evidence_applicable=False,
    ),
    TEST_TYPE_VISUAL_REGRESSION: _profile(
        required=[],
        optional=[],
        not_applicable=dict(_UI_NOT_APPLICABLE),
        evidence_applicable=False,
    ),
    TEST_TYPE_UNIT: _profile(
        required=[],
        optional=[],
        not_applicable=dict(_UI_NOT_APPLICABLE),
        evidence_applicable=False,
    ),
}

# Fallback for unknown/missing test_type — the strictest applicable profile so
# an unclassified pipeline test can never silently skip evidence checks.
DEFAULT_TEST_TYPE = TEST_TYPE_PIPELINE_E2E


def get_profile(test_type: str) -> dict:
    """Return the evidence profile for *test_type* (pipeline fallback)."""
    return EVIDENCE_PROFILES.get(test_type) or EVIDENCE_PROFILES[DEFAULT_TEST_TYPE]


# ── TC-level type registry (REP-001) ──────────────────────────────────────────
# Explicit per-case classification for suites whose whole directory shares a
# non-default type.  Class-level ``test_type`` attributes take precedence;
# this registry covers cases where every class in the TC shares the type.
# ``pipeline_e2e`` is the default and is intentionally not listed.
TC_TEST_TYPE: dict[str, str] = {
    # Chaos / degradation suites — they still drive the alert pipeline but
    # their subject is resilience behavior.
    "TC-18": TEST_TYPE_RESILIENCE,  # service kill/restart (cortex, misp, orborus)
    "TC-22": TEST_TYPE_RESILIENCE,  # container/volume persistence under restart
    "TC-30": TEST_TYPE_RESILIENCE,  # offline mode / DNS boundaries
    "TC-36": TEST_TYPE_RESILIENCE,  # observability stack outages
    "TC-37": TEST_TYPE_RESILIENCE,  # netem network degradation
    # Performance suite — latency/percentile focus.
    "TC-04": TEST_TYPE_PERFORMANCE,
    # PKI / certificate lifecycle — security boundary tests.
    "TC-40": TEST_TYPE_SECURITY,
}


def resolve_test_type(class_value: str, tc_id: str) -> str:
    """Resolve the effective test type for a test instance.

    Precedence: explicit non-empty class attribute > TC registry > default.
    An unknown class value falls back to the registry/default rather than
    silently producing an untyped artifact.
    """
    if class_value and class_value in VALID_TEST_TYPES:
        return class_value
    if class_value:
        # Unknown type — keep it visible but safe: registry/default apply.
        return TC_TEST_TYPE.get(tc_id, DEFAULT_TEST_TYPE)
    return TC_TEST_TYPE.get(tc_id, DEFAULT_TEST_TYPE)
