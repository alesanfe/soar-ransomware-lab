#!/usr/bin/env python3
"""Gap-fill tests for sigma_engine — modifiers, keywords, error paths."""

import pytest

from soar_lab.domain.services.sigma_engine import (
    SigmaRule,
    SigmaUnsupportedError,
    check_supported_mods,
    evaluate_rule,
)


def _rule(detection):
    return SigmaRule({"title": "t", "detection": detection})


ALERT = {
    "severity": 3,
    "data": {
        "path": "/tmp/evil.exe",
        "score": 42,
        "mitre_techniques": ["T1486", "T1059"],
        "desc": "Ransom note dropped",
    },
}


class TestCheckSupportedMods:
    def test_unsupported_modifier_raises(self):
        with pytest.raises(SigmaUnsupportedError, match="unsupported"):
            check_supported_mods("r", {"sel": {"field|windash": 1}})

    def test_supported_passes_and_non_dict_skipped(self):
        check_supported_mods("r", {"sel": {"f|contains|all": 1}, "other": "x"})
        check_supported_mods("r", {"condition": "sel"})


class TestModifiers:
    def test_regex_modifier(self):
        rule = _rule({"sel": {"desc|re": r"Ransom.*drop"}, "condition": "sel"})
        assert evaluate_rule(rule, ALERT)
        rule2 = _rule({"sel": {"desc|re": r"^xyz"}, "condition": "sel"})
        assert not evaluate_rule(rule2, ALERT)

    def test_numeric_comparators(self):
        for mod, expected in [
            ("gt", True), ("gte", True), ("lt", False), ("lte", False),
        ]:
            rule = _rule({"sel": {f"score|{mod}": 40}, "condition": "sel"})
            assert evaluate_rule(rule, ALERT) is expected
        rule = _rule({"sel": {"score|lt": 50}, "condition": "sel"})
        assert evaluate_rule(rule, ALERT)
        # non-numeric actual -> False, not crash
        rule = _rule({"sel": {"desc|gt": 1}, "condition": "sel"})
        assert not evaluate_rule(rule, ALERT)

    def test_contains_startswith_endswith(self):
        assert evaluate_rule(_rule({"sel": {"path|contains": "evil"}, "condition": "sel"}), ALERT)
        assert not evaluate_rule(_rule({"sel": {"path|startswith": "evil"}, "condition": "sel"}), ALERT)
        assert not evaluate_rule(_rule({"sel": {"path|endswith": "evil"}, "condition": "sel"}), ALERT)
        rule = _rule({"sel": {"path|endswith": ".exe"}, "condition": "sel"})
        assert evaluate_rule(rule, ALERT)
        rule = _rule({"sel": {"path|startswith": "/tmp"}, "condition": "sel"})
        assert evaluate_rule(rule, ALERT)

    def test_list_all_modifier_and_list_actual(self):
        rule = _rule(
            {"sel": {"mitre_techniques": ["T1486", "T9999"]}, "condition": "sel"}
        )
        assert evaluate_rule(rule, ALERT)  # OR — one hits
        rule2 = _rule(
            {
                "sel": {"mitre_techniques|all": ["T1486", "T9999"]},
                "condition": "sel",
            }
        )
        # |all requires EVERY candidate to match some element — T9999 misses
        assert not evaluate_rule(rule2, ALERT)

    def test_numeric_field_equality(self):
        rule = _rule({"sel": {"severity": "3"}, "condition": "sel"})
        assert evaluate_rule(rule, ALERT)
        rule = _rule({"sel": {"severity": "9"}, "condition": "sel"})
        assert not evaluate_rule(rule, ALERT)


class TestConditions:
    def test_keywords_condition(self):
        rule = _rule(
            {"sel": {"x": 1}, "condition": "keywords", "keywords": ["ransom"]}
        )
        rule = SigmaRule({"title": "t", "detection": {"condition": "keywords", "keywords": ["ransom"]}})
        assert evaluate_rule(rule, ALERT)
        rule["detection"]["keywords"] = ["nonexistent"]
        assert not evaluate_rule(rule, ALERT)
        rule["detection"]["keywords"] = []
        assert not evaluate_rule(rule, ALERT)

    def test_one_of_prefix_and_empty(self):
        rule = _rule(
            {
                "s1": {"a": 1},
                "s2": {"score": 42},
                "condition": "1 of s*",
            }
        )
        assert evaluate_rule(rule, ALERT)
        rule2 = _rule({"s1": {"a": 1}, "condition": "1 of z*"})
        with pytest.raises(SigmaUnsupportedError, match="no selection"):
            evaluate_rule(rule2, ALERT)

    def test_and_or_and_unsupported(self):
        rule = _rule(
            {"s1": {"score": 42}, "s2": {"severity": 3}, "condition": "s1 and s2"}
        )
        assert evaluate_rule(rule, ALERT)
        rule = _rule(
            {"s1": {"score": 99}, "s2": {"severity": 3}, "condition": "s1 or s2"}
        )
        assert evaluate_rule(rule, ALERT)
        rule = _rule({"s1": {"a": 1}, "condition": "not s1"})
        with pytest.raises(SigmaUnsupportedError, match="unsupported condition"):
            evaluate_rule(rule, ALERT)

    def test_missing_condition(self):
        with pytest.raises(SigmaUnsupportedError, match="missing condition"):
            evaluate_rule(SigmaRule({"title": "t", "detection": {}}), ALERT)

    def test_field_resolution_root_and_data(self):
        rule = _rule({"sel": {"severity": 3}, "condition": "sel"})
        assert evaluate_rule(rule, ALERT)
        rule = _rule({"sel": {"path": "/tmp/evil.exe"}, "condition": "sel"})
        assert evaluate_rule(rule, ALERT)
        rule = _rule({"sel": {"missing.deep": 1}, "condition": "sel"})
        assert not evaluate_rule(rule, ALERT)
