#!/usr/bin/env python3
"""Mutation-kill tests for sigma_engine — each case targets an operator
flip class that survived the documented mutmut run (91 survivors,
60 in ``_match_scalar``): boundary comparisons, case-folding,
search-vs-match, bool guards, and all/any swaps."""

import pytest

from soar_lab.domain.services.sigma_engine import (
    SigmaRule,
    SigmaUnsupportedError,
    evaluate_rule,
)


def _rule(detection):
    return SigmaRule({"title": "t", "detection": detection})


ALERT = {
    "severity": 3,
    "data": {
        "path": "/tmp/Evil.Exe",          # mixed case — .lower() matters
        "score": 40,                       # boundary value for gt/gte/lt/lte
        "desc": "xRansom note droppedx",   # mid-string hits for re/contains
        "mitre_techniques": ["T1486", "T1059"],
        "user": {"name": "svc-backup"},
        "count_str": "42",
    },
}


class TestMatchScalarBoundaries:
    """gt/gte/lt/lte flips — need the boundary itself, not nearby values."""

    @pytest.mark.parametrize(
        "mod,threshold,expected",
        [
            ("gt", 40, False),   # 40 > 40  — kills gt→gte swap
            ("gte", 40, True),   # 40 >= 40 — kills gte→gt swap
            ("lt", 40, False),   # 40 < 40  — kills lt→lte swap
            ("lte", 40, True),   # 40 <= 40 — kills lte→lt swap
            ("gt", 41, False),
            ("gte", 41, False),
            ("lt", 41, True),
            ("lte", 39, False),
            ("lte", 41, True),  # 40 <= 41 — kills "lte"→"LTE" (falls to equality)
        ],
    )
    def test_comparator_boundary(self, mod, threshold, expected):
        rule = _rule({"sel": {f"score|{mod}": threshold}, "condition": "sel"})
        assert evaluate_rule(rule, ALERT) is expected

    def test_comparator_string_actual_numeric(self):
        """count_str is '42' — float() coercion still compares correctly."""
        rule = _rule({"sel": {"count_str|gt": 41}, "condition": "sel"})
        assert evaluate_rule(rule, ALERT)
        rule = _rule({"sel": {"count_str|gt": 42}, "condition": "sel"})
        assert not evaluate_rule(rule, ALERT)

    def test_comparator_non_numeric_expected_returns_false(self):
        """expected='abc' can't float() — suppress path must give False."""
        rule = _rule({"sel": {"score|gt": "abc"}, "condition": "sel"})
        assert not evaluate_rule(rule, ALERT)


class TestMatchScalarCaseFolding:
    """contains/startswith/endswith lowercase BOTH sides — a mutant
    dropping either .lower() turns case-mismatch False into True."""

    def test_contains_case_insensitive(self):
        assert evaluate_rule(
            _rule({"sel": {"path|contains": "evil"}, "condition": "sel"}), ALERT
        )
        assert evaluate_rule(
            _rule({"sel": {"path|contains": "EVIL"}, "condition": "sel"}), ALERT
        )

    def test_startswith_case_insensitive(self):
        assert evaluate_rule(
            _rule({"sel": {"path|startswith": "/tmp/"}, "condition": "sel"}), ALERT
        )
        assert evaluate_rule(
            _rule({"sel": {"path|startswith": "/TMP/EVIL"}, "condition": "sel"}), ALERT
        )
        assert not evaluate_rule(
            _rule({"sel": {"path|startswith": "tmp"}, "condition": "sel"}), ALERT
        )

    def test_endswith_case_insensitive(self):
        assert evaluate_rule(
            _rule({"sel": {"path|endswith": ".EXE"}, "condition": "sel"}), ALERT
        )
        assert not evaluate_rule(
            _rule({"sel": {"path|endswith": ".dll"}, "condition": "sel"}), ALERT
        )


class TestMatchScalarRegexAndNumericEq:
    def test_re_search_not_match(self):
        """`re` is search, not match — an unanchored pattern hits mid-string."""
        assert evaluate_rule(
            _rule({"sel": {"desc|re": r"note dropped"}, "condition": "sel"}), ALERT
        )
        # and a pattern that only matches with a real anchor still works
        assert evaluate_rule(
            _rule({"sel": {"desc|re": r"^xRansom"}, "condition": "sel"}), ALERT
        )
        assert not evaluate_rule(
            _rule({"sel": {"desc|re": r"^nope"}, "condition": "sel"}), ALERT
        )

    def test_re_non_string_actual_returns_false(self):
        """isinstance(actual, str) guard — numeric field + re mod → False,
        not a TypeError."""
        assert not evaluate_rule(
            _rule({"sel": {"score|re": r"4\d"}, "condition": "sel"}), ALERT
        )

    def test_numeric_equality_int_vs_string(self):
        """int actual coerces expected through float() — '3' == 3."""
        assert evaluate_rule(_rule({"sel": {"severity": "3"}, "condition": "sel"}), ALERT)
        assert not evaluate_rule(_rule({"sel": {"severity": "3.5"}, "condition": "sel"}), ALERT)

    def test_numeric_equality_bool_expected(self):
        """expected bool must NOT take the float() path — True != 3 and
        falls to str() comparison ('True' != '3')."""
        assert not evaluate_rule(_rule({"sel": {"severity": True}, "condition": "sel"}), ALERT)

    def test_numeric_equality_non_numeric_expected(self):
        """score vs 'abc': float('abc') raises inside suppress → False."""
        assert not evaluate_rule(_rule({"sel": {"score": "abc"}, "condition": "sel"}), ALERT)

    def test_str_fallback_equality(self):
        assert evaluate_rule(
            _rule({"sel": {"path": "/tmp/Evil.Exe"}, "condition": "sel"}), ALERT
        )
        assert not evaluate_rule(
            _rule({"sel": {"path": "/tmp/evil.exe"}, "condition": "sel"}), ALERT
        )  # plain equality is case-SENSITIVE — only string mods fold case


class TestEvalConditionLogic:
    """all/any swaps inside `and`/`or` — need mixed-truth operands."""

    def test_and_with_one_false_operand(self):
        """`and` uses all() — [True, False] → False; an any() mutant
        returns True."""
        rule = _rule(
            {
                "s1": {"severity": 3},
                "s2": {"score": 99},
                "condition": "s1 and s2",
            }
        )
        assert not evaluate_rule(rule, ALERT)

    def test_or_with_both_false(self):
        """`or` uses any() — [False, False] → False; an all() mutant
        also gives False, but combined with the mixed case above the
        op-dispatch flips die."""
        rule = _rule(
            {
                "s1": {"score": 99},
                "s2": {"severity": 9},
                "condition": "s1 or s2",
            }
        )
        assert not evaluate_rule(rule, ALERT)

    def test_multi_operand_and(self):
        """Three-part condition exercises split(op) fully."""
        rule = _rule(
            {
                "s1": {"severity": 3},
                "s2": {"score": 40},
                "s3": {"desc|contains": "ransom"},
                "condition": "s1 and s2 and s3",
            }
        )
        assert evaluate_rule(rule, ALERT)
        # one false leg kills the whole AND
        rule["detection"]["s2"] = {"score": 99}
        assert not evaluate_rule(rule, ALERT)

    def test_one_of_matches_multiple_prefix(self):
        """`1 of sel*` must evaluate EVERY sel-prefixed selection, not
        just the first — any() over the hits."""
        rule = _rule(
            {
                "selA": {"score": 99},
                "selB": {"severity": 3},
                "other": {"path": "x"},
                "condition": "1 of sel*",
            }
        )
        assert evaluate_rule(rule, ALERT)

    def test_one_of_no_false_positive_on_all_false(self):
        rule = _rule(
            {
                "selA": {"score": 99},
                "selB": {"score": 98},
                "condition": "1 of sel*",
            }
        )
        assert not evaluate_rule(rule, ALERT)


class TestGetFieldAndSelection:
    def test_nested_non_dict_mid_path(self):
        """data.user is a dict, data.path is a string — path.x must
        return None (no crash, no false match)."""
        assert not evaluate_rule(
            _rule({"sel": {"path.x": "y"}, "condition": "sel"}), ALERT
        )

    def test_deep_field_hit(self):
        assert evaluate_rule(
            _rule({"sel": {"user.name": "svc-backup"}, "condition": "sel"}), ALERT
        )

    def test_field_on_list_node_returns_none(self):
        """mitre_techniques is a list — mitre_techniques.x digs into a
        non-dict and resolves None."""
        assert not evaluate_rule(
            _rule({"sel": {"mitre_techniques.x": 1}, "condition": "sel"}), ALERT
        )

    def test_scalar_expected_against_list_actual(self):
        """any() over the actual list — 'T1486' matches one element."""
        assert evaluate_rule(
            _rule({"sel": {"mitre_techniques": "T1486"}, "condition": "sel"}), ALERT
        )
        assert not evaluate_rule(
            _rule({"sel": {"mitre_techniques": "T9999"}, "condition": "sel"}), ALERT
        )

    def test_all_mod_with_all_present(self):
        """|all where every candidate matches → True (kills all→any on
        the satisfied path; the unsatisfied path is covered elsewhere)."""
        assert evaluate_rule(
            _rule(
                {
                    "sel": {"mitre_techniques|all": ["T1486", "T1059"]},
                    "condition": "sel",
                }
            ),
            ALERT,
        )

    def test_selection_multi_field_and_semantics(self):
        """Two fields in one selection AND — second false fails it."""
        rule = _rule(
            {"sel": {"severity": 3, "score": 99}, "condition": "sel"}
        )
        assert not evaluate_rule(rule, ALERT)
        rule = _rule({"sel": {"severity": 3, "score": 40}, "condition": "sel"})
        assert evaluate_rule(rule, ALERT)

    def test_bad_field_expression_raises(self):
        """A field expression the regex can't parse → unsupported."""
        # A genuinely unparseable name needs an illegal char:
        rule2 = _rule({"sel": {"f i e l d": "x"}, "condition": "sel"})
        with pytest.raises(SigmaUnsupportedError):
            evaluate_rule(rule2, ALERT)


class TestCheckSupportedMods:
    """15 survivors — the set-difference and skip-guard mutants."""

    def test_supported_mods_pass(self):
        from soar_lab.domain.services.sigma_engine import check_supported_mods

        check_supported_mods("r", {"sel": {"f|contains": "x", "g|gt|lte": 1}})

    def test_unsupported_mod_raises_named(self):
        from soar_lab.domain.services.sigma_engine import check_supported_mods

        with pytest.raises(SigmaUnsupportedError, match="bogus"):
            check_supported_mods("r", {"sel": {"f|bogus": "x"}})

    def test_mixed_supported_unsupported_reports_only_unknown(self):
        """`mods - _SUPPORTED_MODS` — a `&`/`+` mutant reports wrong set."""
        from soar_lab.domain.services.sigma_engine import check_supported_mods

        with pytest.raises(SigmaUnsupportedError) as e:
            check_supported_mods("r", {"sel": {"f|contains|evilmod": "x"}})
        assert "evilmod" in str(e.value)
        assert "contains" not in str(e.value)

    def test_condition_key_not_scanned(self):
        from soar_lab.domain.services.sigma_engine import check_supported_mods

        check_supported_mods("r", {"condition": "sel", "sel": {"f": "x"}})

    def test_non_dict_spec_skipped(self):
        from soar_lab.domain.services.sigma_engine import check_supported_mods

        check_supported_mods("r", {"sel": "bare-string", "other": ["list"]})

    def test_plain_field_no_mods_passes(self):
        from soar_lab.domain.services.sigma_engine import check_supported_mods

        check_supported_mods("r", {"sel": {"plain_field": 1}})

    def test_x_edged_mod_name_reported_verbatim(self):
        """`.strip("|")`→`.strip("XX|XX")` strips uppercase 'X' from the
        edges — ``lteX`` must raise verbatim, not silently pass as ``lte``."""
        from soar_lab.domain.services.sigma_engine import check_supported_mods

        with pytest.raises(SigmaUnsupportedError, match="lteX"):
            check_supported_mods("r", {"sel": {"f|lteX": "v"}})

    def test_every_supported_mod_accepted(self):
        from soar_lab.domain.services.sigma_engine import check_supported_mods

        mods = ["contains", "startswith", "endswith", "re", "all", "gt", "gte", "lt", "lte"]
        check_supported_mods("r", {"sel": {f"f|{m}": "x" for m in mods}})


class TestEvaluateRuleEdge:
    """10 survivors — detection/condition guards and filtering."""

    def test_missing_condition_raises(self):
        with pytest.raises(SigmaUnsupportedError):
            evaluate_rule(_rule({"sel": {"f": "x"}}), ALERT)

    def test_empty_detection_raises(self):
        with pytest.raises(SigmaUnsupportedError):
            evaluate_rule(_rule({}), ALERT)

    def test_condition_whitespace_stripped(self):
        rule = _rule({"sel": {"severity": 3}, "condition": "  sel  "})
        assert evaluate_rule(rule, ALERT)

    def test_non_dict_detection_entries_excluded(self):
        """`isinstance(spec, dict)` — bare entries can't become selections."""
        rule = _rule({"sel": {"severity": 3}, "junk": "not-a-dict", "condition": "sel"})
        assert evaluate_rule(rule, ALERT)

    def test_condition_named_selection_wins_over_ops(self):
        """A selection literally named 'a or b' resolves by name first."""
        rule = _rule({"a or b": {"severity": 3}, "condition": "a or b"})
        assert evaluate_rule(rule, ALERT)


class TestEvalConditionOps:
    """Remaining _eval_condition survivors — op ordering and 1-of prefix."""

    def test_or_binds_tighter_than_and_documented(self):
        """Condition 'a or b and c' iterates ops left→right: splits on
        ' and ' first → (a or b) and c. Pins the actual precedence —
        an op-order mutant produces the standard (wrong here) result."""
        # sel_a=True, sel_b=False, sel_c=False → (T or F) and F = False
        rule = _rule(
            {
                "a": {"severity": 3},
                "b": {"severity": 99},
                "c": {"severity": 99},
                "condition": "a or b and c",
            }
        )
        assert not evaluate_rule(rule, ALERT)

    def test_one_of_no_matching_selection_raises(self):
        rule = _rule({"sel": {"severity": 3}, "condition": "1 of nonexistent_*"})
        with pytest.raises(SigmaUnsupportedError, match="matches no selection"):
            evaluate_rule(rule, ALERT)

    def test_one_of_prefix_filters_by_name(self):
        """Only prefixed selections count — 'other' must be ignored."""
        rule = _rule(
            {
                "det_a": {"severity": 99},   # fails
                "det_b": {"severity": 3},    # hits
                "other": {"severity": 99},   # not prefixed — ignored
                "condition": "1 of det_*",
            }
        )
        assert evaluate_rule(rule, ALERT)

    def test_keywords_condition_matches_blob(self):
        rule = _rule({"keywords": ["ransom", "nomatch"], "condition": "keywords"})
        assert evaluate_rule(rule, ALERT)
        rule = _rule({"keywords": ["zzz-not-there"], "condition": "keywords"})
        assert not evaluate_rule(rule, ALERT)

    def test_empty_keywords_false(self):
        rule = _rule({"keywords": [], "condition": "keywords"})
        assert not evaluate_rule(rule, ALERT)


class TestGetFieldSemantics:
    def test_falsy_but_present_field_matches(self):
        """0/False are real values — `node is not None`, not truthiness."""
        rule = _rule({"sel": {"zero_count": 0}, "condition": "sel"})
        assert evaluate_rule(rule, {"zero_count": 0})
        rule = _rule({"sel": {"flag": False}, "condition": "sel"})
        assert evaluate_rule(rule, {"flag": False})

    def test_root_wins_over_data(self):
        """Root is scanned first — a data-shadowed field uses root value."""
        alert = {"severity": 3, "data": {"severity": 99}}
        rule = _rule({"sel": {"severity": 3}, "condition": "sel"})
        assert evaluate_rule(rule, alert)
        rule = _rule({"sel": {"severity": 99}, "condition": "sel"})
        assert not evaluate_rule(rule, alert)

    def test_intermediate_non_dict_breaks(self):
        """alert.a = 'str', field a.b.c → None (no crash, no match)."""
        rule = _rule({"sel": {"a.b.c": "x"}, "condition": "sel"})
        assert not evaluate_rule(rule, {"a": "plain-string"})

    def test_data_non_dict_ignored(self):
        """data: 'garbage' → second scan root is {} — field absent at
        root yields no match, and the non-dict data doesn't crash."""
        rule = _rule({"sel": {"inner.f": "x"}, "condition": "sel"})
        assert not evaluate_rule(rule, {"data": "garbage", "severity": 1})
        # but a root-level match still wins even with garbage data
        rule = _rule({"sel": {"severity": 1}, "condition": "sel"})
        assert evaluate_rule(rule, {"data": "garbage", "severity": 1})


class TestEvalKeywordsInternals:
    """15 'no tests' mutants in _eval_keywords — internals of the JSON
    blob search: lowercasing, any-vs-all, scalar-vs-list, default=str."""

    def test_keyword_case_insensitive(self):
        """Blob is .lower()'d — an UPPERCASE keyword still hits."""
        rule = _rule({"keywords": ["EVIL.EXE"], "condition": "keywords"})
        assert evaluate_rule(rule, ALERT)  # alert has /tmp/Evil.Exe

    def test_scalar_keyword_non_list(self):
        """keywords may be a bare scalar — wrapped to [kw]."""
        rule = _rule({"keywords": "svc-backup", "condition": "keywords"})
        assert evaluate_rule(rule, ALERT)

    def test_keyword_matches_any_field_value(self):
        """The blob is the whole alert JSON — a value anywhere counts."""
        rule = _rule({"keywords": ["42"], "condition": "keywords"})
        assert evaluate_rule(rule, ALERT)  # count_str "42" in blob

    def test_no_keywords_key_is_false_not_error(self):
        """Missing keywords key → detection.get → falsy → False."""
        rule = _rule({"sel": {"severity": 3}, "condition": "keywords"})
        assert not evaluate_rule(rule, ALERT)

    def test_multiple_keywords_or_semantics(self):
        """any() — one hit suffices; an all() mutant requires both."""
        rule = _rule({"keywords": ["ransom", "absent-zzz"], "condition": "keywords"})
        assert evaluate_rule(rule, ALERT)  # only first hits

    def test_numeric_keyword_matches(self):
        """str(w) — non-str keyword coerced before blob search."""
        rule = _rule({"keywords": [1486], "condition": "keywords"})
        assert evaluate_rule(rule, ALERT)  # "T1486" contains "1486"


class TestConditionSkipGuard:
    """check_supported_mods mutmut_1/3 — `or`→`and` and literal-name
    mutants both stop skipping a dict-valued `condition` key."""

    def test_dict_valued_condition_not_scanned(self):
        """A dict under the 'condition' KEY is still the condition clause,
        not a selection — its 'mods' must NOT be validated."""
        from soar_lab.domain.services.sigma_engine import check_supported_mods

        check_supported_mods(
            "r", {"condition": {"f|bogus": "x"}, "sel": {"f": "y"}}
        )


class TestMatchScalarNumericCoercion:
    """``_match_scalar`` mutmut_66/67/70 — the int/float-vs-bool guard and
    the ``float(expected)`` coercion are observable only at the boundary
    where numeric and string semantics diverge."""

    def test_numeric_actual_int_vs_float_expected_matches(self):
        """5 == float(5.0) — a ``float(None)`` mutant falls through to
        ``str(5) == "5.0"`` and mismatches."""
        from soar_lab.domain.services.sigma_engine import _match_scalar

        assert _match_scalar(5, 5.0, []) is True
        assert _match_scalar(5, 6.0, []) is False

    def test_bool_expected_uses_string_compare_not_numeric(self):
        """``not isinstance(expected, bool)`` keeps bools out of the
        numeric path: ``1 vs True`` compares ``"1" == "True"`` → False —
        an ``isinstance``-flipped mutant yields ``1 == 1.0`` → True."""
        from soar_lab.domain.services.sigma_engine import _match_scalar

        assert _match_scalar(1, True, []) is False
        assert _match_scalar(0, False, []) is False

    def test_string_actual_stays_on_string_path(self):
        """``and``→``or`` sends str actuals into the float path where
        ``"5" == 5.0`` wrongly mismatches."""
        from soar_lab.domain.services.sigma_engine import _match_scalar

        assert _match_scalar("5", "5", []) is True
        assert _match_scalar("abc", "abc", []) is True


class TestEvalConditionKeywordsPropagation:
    """``_eval_condition`` mutmut_45 — recursion must propagate
    ``keywords``; ``None`` makes the keywords part always False."""

    def test_and_keywords_both_must_match(self):
        rule = _rule(
            {
                "sel": {"file": "evil.exe"},
                "keywords": ["ransom"],
                "condition": "sel and keywords",
            }
        )
        alert = {"file": "evil.exe", "note": "ransom note dropped"}
        assert evaluate_rule(rule, alert) is True
        # and the negative: keyword absent → and-clause False
        assert evaluate_rule(rule, {"file": "evil.exe"}) is False

    def test_or_keywords_alone_suffices(self):
        rule = _rule(
            {
                "sel": {"file": "evil.exe"},
                "keywords": ["ransom"],
                "condition": "sel or keywords",
            }
        )
        assert evaluate_rule(rule, {"note": "ransom here"}) is True
        assert evaluate_rule(rule, {"note": "clean"}) is False


class TestEvalKeywordsInternalsRound2:
    """``_eval_keywords`` mutmut_6/8/11 — the ``default=str`` fallback and
    the list-wrap of scalar keywords are observable behavior."""

    def test_non_serializable_alert_values_stringified(self):
        """``default=str`` makes bytes/sets serializable — a mutant that
        drops it raises TypeError instead of matching."""
        from soar_lab.domain.services.sigma_engine import _eval_keywords

        assert _eval_keywords(["dead"], {"f": b"deadbeef"}) is True
        assert _eval_keywords(["dead"], {"f": {1, 2}}) is False

    def test_scalar_keyword_wrapped_as_whole_word(self):
        """``keywords if isinstance(list) else [keywords]`` — an
        ``or True`` mutant iterates the string char-by-char, so 'x'
        alone inside the blob falsely matches."""
        from soar_lab.domain.services.sigma_engine import _eval_keywords

        # 'x' appears in the blob but the full word "xy" does not.
        assert _eval_keywords("xy", {"f": "x1"}) is False
        assert _eval_keywords("xy", {"f": "xy1"}) is True
        # list form unchanged
        assert _eval_keywords(["xy"], {"f": "x1"}) is False

    def test_keyword_casefold_match(self):
        from soar_lab.domain.services.sigma_engine import _eval_keywords

        assert _eval_keywords(["RANSOM"], {"note": "paid Ransom now"}) is True
