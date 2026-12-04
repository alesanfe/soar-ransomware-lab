#!/usr/bin/env python3
"""Mutation-kill tests for domain node_timings — targets the 74
documented survivors in ``collect_node_timings``/``parallel_groups``:
comparison flips, counter increments, min/max/sum swaps, the 2s
parallel window boundary, and the singleton-group rule."""


import pytest

from soar_lab.domain.services.node_timings import compute_node_timings

BASE = 1723848000  # epoch seconds


def _node(label, offset_s, duration_s, status="SUCCESS"):
    return {
        "action": {"label": label},
        "started_at": int((BASE + offset_s) * 1000),
        "completed_at": int((BASE + offset_s + duration_s) * 1000),
        "status": status,
    }


def _exec(results, start=BASE, end=BASE + 100):
    return {
        "execution_id": "x",
        "started_at": start,
        "completed_at": end,
        "results": results,
    }


class TestTemporalValidationBoundaries:
    def test_zero_duration_node_accepted(self):
        """end == start is VALID — kills `end < start` → `<=`/`>` flips."""
        out = compute_node_timings(_exec([_node("instant", 1, 0)]))
        assert "instant" in out["nodes"]
        assert out["nodes"]["instant"]["duration_s"] == 0.0
        assert out["data_quality"]["invalid_node_timings"] == 0

    def test_end_before_start_counted_and_dropped(self):
        """M-018: corrupt clock — dropped AND counted."""
        out = compute_node_timings(_exec([_node("corrupt", 5, -2)]))
        assert "corrupt" not in out["nodes"]
        assert out["data_quality"]["invalid_node_timings"] == 1

    def test_invalid_count_accumulates(self):
        """Counter increments — kills +=1 → -=1/=1 mutants."""
        out = compute_node_timings(
            _exec([_node("c1", 5, -1), _node("c2", 6, -1), _node("ok", 1, 1)])
        )
        assert out["data_quality"]["invalid_node_timings"] == 2
        assert out["total_nodes"] == 1

    def test_falsy_node_timestamps_skipped(self):
        """`start_ms and end_ms` truthiness — 0/None/missing all skip."""
        results = [
            {"action": {"label": "zero_start"}, "started_at": 0, "completed_at": 5000},
            {"action": {"label": "zero_end"}, "started_at": 5000, "completed_at": 0},
            {"action": {"label": "none_ts"}, "started_at": None, "completed_at": 5000},
            {"action": {"label": "missing"}, "status": "SKIPPED"},
            {"action": {"label": "no_start"}, "completed_at": 5000},
            _node("real", 1, 2),
        ]
        out = compute_node_timings(_exec(results))
        assert list(out["nodes"]) == ["real"]

    def test_missing_status_defaults_empty(self):
        """`r.get("status", "")` — a result with no status must record ""
        (kills the ""→"XXXX"/None default mutants)."""
        r = {
            "action": {"label": "nostatus"},
            "started_at": BASE * 1000,
            "completed_at": (BASE + 5) * 1000,
        }
        out = compute_node_timings(_exec([r]))
        node = out["nodes"]["nostatus"]
        assert node["status"] == ""
        assert node["statuses"] == [""]

    def test_non_dict_results_skipped(self):
        """isinstance(r, dict) guard — garbage entries don't crash/count."""
        results = ["str", 42, None, [1], _node("good", 1, 1)]
        out = compute_node_timings(_exec(results))
        assert out["total_nodes"] == 1

    def test_wf_parse_error_skips_all_nodes(self):
        """Unparseable workflow timestamps → wf_parse_error → no node is
        ever timed against a corrupt baseline."""
        out = compute_node_timings(_exec([_node("n", 1, 1)], start="garbage"))
        assert out["data_quality"]["wf_timestamp_parse_error"] is True
        assert out["total_nodes"] == 0

    def test_ms_to_seconds_conversion(self):
        """Node ts are ms, workflow ts are s — a /1000 → *1000 mutant
        produces absurd durations/offsets."""
        out = compute_node_timings(_exec([_node("n", 10, 30)]))
        assert out["nodes"]["n"]["duration_s"] == 30.0
        assert out["nodes"]["n"]["start_offset_s"] == 10.0


class TestDuplicateLabelAccumulation:
    """M-016 — repeated labels accumulate; each field flips independently."""

    def test_duplicate_occurrences_and_statuses(self):
        results = [
            _node("retry_node", 5, 10, status="FAILURE"),
            _node("retry_node", 20, 5, status="SUCCESS"),
        ]
        out = compute_node_timings(_exec(results))
        node = out["nodes"]["retry_node"]
        assert node["occurrences"] == 2
        assert node["durations_s"] == [10.0, 5.0]
        assert node["duration_s"] == 15.0  # SUM of occurrences
        assert node["status"] == "SUCCESS"  # latest wins
        assert node["statuses"] == ["FAILURE", "SUCCESS"]
        assert node["start_offset_s"] == 5.0  # MIN of offsets
        assert out["data_quality"]["duplicate_labels"] == 1

    def test_triple_duplicate_min_offset_and_sum(self):
        results = [
            _node("fan", 30, 4),
            _node("fan", 10, 4),
            _node("fan", 20, 4),
        ]
        out = compute_node_timings(_exec(results))
        node = out["nodes"]["fan"]
        assert node["occurrences"] == 3
        assert node["duration_s"] == 12.0
        assert node["start_offset_s"] == 10.0  # earliest of 30/10/20
        assert out["data_quality"]["duplicate_labels"] == 2


class TestParallelGroupsBoundaries:
    """The 2.0s window: `<=` keeps exactly-2s-apart nodes; singletons
    never form groups; group boundaries respect start order."""

    def test_exactly_window_edge_groups(self):
        """offset diff == 2.0 groups (kills <= → < flip)."""
        results = [_node("a", 0, 1), _node("b", 2.0, 1), _node("z", 60, 1)]
        out = compute_node_timings(_exec(results))
        groups = out["parallel_groups"]
        assert len(groups) == 1
        assert sorted(groups[0]["nodes"]) == ["a", "b"]
        assert "z" not in [n for g in groups for n in g["nodes"]]

    def test_just_beyond_window_splits(self):
        """offset diff > 2.0 splits (kills <= → >= direction change)."""
        results = [_node("a", 0, 1), _node("b", 2.5, 1)]
        out = compute_node_timings(_exec(results))
        assert out["parallel_groups"] == []

    def test_singleton_never_groups(self):
        """len(group) > 1 required — a lone node emits NO group."""
        results = [_node("solo", 0, 1), _node("far", 100, 1)]
        out = compute_node_timings(_exec(results))
        assert out["parallel_groups"] == []

    def test_three_in_one_group(self):
        """Grouping anchors at the FIRST node's offset — a node groups iff
        within 2s of the group start (not of the previous node)."""
        results = [_node("a", 0, 1), _node("b", 1.5, 1), _node("c", 2.0, 1)]
        out = compute_node_timings(_exec(results))
        groups = out["parallel_groups"]
        assert len(groups) == 1
        assert sorted(groups[0]["nodes"]) == ["a", "b", "c"]
        assert groups[0]["start_offset_s"] == 0.0

    def test_anchor_is_group_start_not_previous(self):
        """a@0, b@1.5, c@3.0: c is 1.5s after b but 3.0s after the anchor
        → c does NOT group (documents anchor semantics; a mutant switching
        to `offset - previous_offset` would wrongly include c)."""
        results = [_node("a", 0, 1), _node("b", 1.5, 1), _node("c", 3.0, 1)]
        out = compute_node_timings(_exec(results))
        groups = out["parallel_groups"]
        assert len(groups) == 1
        assert sorted(groups[0]["nodes"]) == ["a", "b"]
        assert "c" not in [n for g in groups for n in g["nodes"]]

    def test_two_disjoint_groups(self):
        """Two clusters → two groups, each anchored at its first node."""
        results = [
            _node("a1", 0, 1), _node("a2", 1, 1),
            _node("b1", 50, 1), _node("b2", 51, 1),
            _node("lonely", 200, 1),
        ]
        out = compute_node_timings(_exec(results))
        groups = sorted(out["parallel_groups"], key=lambda g: g["start_offset_s"])
        assert len(groups) == 2
        assert sorted(groups[0]["nodes"]) == ["a1", "a2"]
        assert groups[0]["start_offset_s"] == 0.0
        assert sorted(groups[1]["nodes"]) == ["b1", "b2"]
        assert groups[1]["start_offset_s"] == 50.0

    def test_group_start_is_earliest_offset(self):
        """Group start_offset_s = the FIRST node's offset (sorted input),
        not the mean or last."""
        results = [_node("early", 5, 1), _node("late", 6.5, 1)]
        out = compute_node_timings(_exec(results))
        assert out["parallel_groups"][0]["start_offset_s"] == 5.0


class TestTopLevelSemantics:
    def test_wf_duration_requires_both_ts(self):
        """wf_duration needs start AND end — one missing → 0."""
        out = compute_node_timings(
            {"execution_id": "x", "started_at": BASE, "completed_at": 0, "results": []}
        )
        assert out["workflow_duration_s"] == 0
        out = compute_node_timings(
            {"execution_id": "x", "started_at": 0, "completed_at": BASE + 5, "results": []}
        )
        assert out["workflow_duration_s"] == 0
        out = compute_node_timings(
            {"execution_id": "x", "started_at": BASE,
             "completed_at": BASE + 5, "results": []}
        )
        assert out["workflow_duration_s"] == 5.0

    def test_non_list_results(self):
        out = compute_node_timings(
            {"execution_id": "x", "started_at": BASE,
             "completed_at": BASE + 1, "results": "not-a-list"}
        )
        assert out["total_nodes"] == 0
        assert out["nodes"] == {}

    def test_slowest_sorted_desc_and_capped(self):
        """reverse=True sort — top-N takes the slowest, not fastest."""
        results = [_node(f"n{i}", i * 10, i) for i in range(12)]
        out = compute_node_timings(_exec(results))
        slowest = out["slowest_nodes"]
        assert len(slowest) == 10
        assert slowest[0]["duration_s"] == 11.0
        assert slowest[0]["label"] == "n11"
        durations = [n["duration_s"] for n in slowest]
        assert durations == sorted(durations, reverse=True)

    def test_missing_label_defaults(self):
        """No label → '?' key, still timed."""
        r = {
            "action": {},
            "started_at": BASE * 1000,
            "completed_at": (BASE + 5) * 1000,
            "status": "SUCCESS",
        }
        out = compute_node_timings(_exec([r]))
        assert "?" in out["nodes"]


class TestTopLevelFields:
    """compute_node_timings pass-through fields — raw values, not
    reinterpreted; constant/None mutants die on exact assertions."""

    def test_execution_id_and_raw_wf_timestamps(self):
        out = compute_node_timings(_exec([_node("n", 1, 1)]))
        assert out["execution_id"] == "x"
        assert out["workflow_start"] == BASE  # raw, not wf_start_s
        assert out["workflow_end"] == BASE + 100
        assert out["workflow_duration_s"] == 100.0

    def test_extracted_at_iso_format(self):
        from datetime import datetime

        out = compute_node_timings(_exec([]))
        dt = datetime.fromisoformat(out["extracted_at"])
        assert dt.tzinfo is not None  # UTC-aware, not naive

    def test_total_nodes_matches_nodes_dict(self):
        out = compute_node_timings(_exec([_node("a", 1, 1), _node("b", 2, 1)]))
        assert out["total_nodes"] == 2 == len(out["nodes"])

    def test_slowest_node_carries_full_info(self):
        """Each slowest entry = label + ALL node fields (dict merge)."""
        out = compute_node_timings(_exec([_node("slow", 0, 99), _node("fast", 1, 1)]))
        top = out["slowest_nodes"][0]
        assert top["label"] == "slow"
        assert top["duration_s"] == 99.0
        assert top["occurrences"] == 1
        assert top["status"] == "SUCCESS"
        assert top["start_offset_s"] == 0.0

    def test_missing_execution_id_defaults_empty(self):
        out = compute_node_timings({"started_at": BASE, "completed_at": BASE + 1, "results": []})
        assert out["execution_id"] == ""

    def test_wf_duration_round_3dp(self):
        """round(…,3) applied — an unrounded mutant leaks full float noise.
        Expected computed over the same big-epoch floats (cancellation
        noise is inherent, not a bug)."""
        start, end = BASE + 0.1234, BASE + 5.6789
        out = compute_node_timings(
            {"execution_id": "x", "started_at": start, "completed_at": end, "results": []}
        )
        assert out["workflow_duration_s"] == round(end - start, 3)
        assert out["workflow_duration_s"] != end - start


class TestCollectNodeTimingsRound2:
    def test_duplicate_label_latest_status_and_min_offset(self):
        """Second occurrence overwrites status (latest wins) and keeps
        the MIN start_offset — mutants swapping to first-wins or max
        are caught here."""
        exec_doc = {
            "execution_id": "x",
            "started_at": BASE,
            "completed_at": BASE + 100,
            "results": [
                {"action": {"label": "n"}, "started_at": (BASE + 5) * 1000,
                 "completed_at": (BASE + 6) * 1000, "status": "SUCCESS"},
                {"action": {"label": "n"}, "started_at": (BASE + 2) * 1000,
                 "completed_at": (BASE + 4) * 1000, "status": "FAILED"},
            ],
        }
        n = compute_node_timings(exec_doc)["nodes"]["n"]
        assert n["occurrences"] == 2
        assert n["status"] == "FAILED"          # latest run wins
        assert n["statuses"] == ["SUCCESS", "FAILED"]
        assert n["start_offset_s"] == 2.0        # min(5, 2)
        assert n["duration_s"] == 3.0            # sum(1+2)

    def test_parallel_groups_second_cluster_after_else(self):
        """Two clusters separated by >2s: the else-branch must emit the
        first group and START a fresh one — killing mutants that drop
        or corrupt the reset."""
        nodes = {
            "a": {"start_offset_s": 0.0, "duration_s": 1.0, "status": "SUCCESS",
                  "occurrences": 1, "durations_s": [1.0], "statuses": ["SUCCESS"]},
            "b": {"start_offset_s": 0.5, "duration_s": 1.0, "status": "SUCCESS",
                  "occurrences": 1, "durations_s": [1.0], "statuses": ["SUCCESS"]},
            "c": {"start_offset_s": 5.0, "duration_s": 1.0, "status": "SUCCESS",
                  "occurrences": 1, "durations_s": [1.0], "statuses": ["SUCCESS"]},
            "d": {"start_offset_s": 5.5, "duration_s": 1.0, "status": "SUCCESS",
                  "occurrences": 1, "durations_s": [1.0], "statuses": ["SUCCESS"]},
        }
        from soar_lab.domain.services.node_timings import _parallel_groups
        groups = _parallel_groups(nodes)
        assert len(groups) == 2
        assert groups[0]["nodes"] == ["a", "b"]
        assert groups[0]["start_offset_s"] == 0.0
        assert groups[1]["nodes"] == ["c", "d"]
        assert groups[1]["start_offset_s"] == 5.0

    def test_compute_full_return_shape(self):
        out = compute_node_timings(
            {"execution_id": "e1", "started_at": BASE, "completed_at": BASE + 10,
             "results": []}
        )
        assert set(out) == {"execution_id", "workflow_start", "workflow_end",
                            "workflow_duration_s", "nodes", "slowest_nodes",
                            "parallel_groups", "data_quality", "extracted_at",
                            "total_nodes"}
        assert out["workflow_start"] == BASE
        assert out["workflow_end"] == BASE + 10
        assert out["workflow_duration_s"] == 10.0


class TestParallelGroupsDirect:
    """Direct ``_parallel_groups`` calls — the ``.get``-default and
    sort-key mutants are unreachable through ``compute_node_timings``
    because ``_collect_node_timings`` always sets ``start_offset_s``."""

    def test_missing_start_offset_defaults_to_zero(self):
        from soar_lab.domain.services.node_timings import _parallel_groups

        # x (missing → 0) vs y@2.5: |2.5-0|=2.5 > 2.0 → no group.
        # Mutant default-1 would compute |2.5-1|=1.5 → spurious group.
        assert _parallel_groups({"x": {}, "y": {"start_offset_s": 2.5}}) == []
        # x (missing → 0) vs y@1.5: group anchored at x's offset 0.
        assert _parallel_groups({"x": {}, "y": {"start_offset_s": 1.5}}) == [
            {"nodes": ["x", "y"], "start_offset_s": 0}
        ]

    def test_sorted_by_offset_not_insertion_or_label_order(self):
        from soar_lab.domain.services.node_timings import _parallel_groups

        # Labels scramble the offset order: b@0, a@10, c@10.5.
        # Sorting by (label, info) tuples puts a@10, b@0, c@10.5 → all
        # singletons; sorting by offset yields the {a,c} group.
        out = _parallel_groups(
            {
                "b": {"start_offset_s": 0},
                "a": {"start_offset_s": 10},
                "c": {"start_offset_s": 10.5},
            }
        )
        assert out == [{"nodes": ["a", "c"], "start_offset_s": 10}]

    def test_spread_nodes_stay_singletons(self):
        from soar_lab.domain.services.node_timings import _parallel_groups

        # Nodes 10s apart never group — a key returning a constant 0 for
        # every node would collapse them into one group.
        out = _parallel_groups(
            {
                "p": {"start_offset_s": 0},
                "q": {"start_offset_s": 10},
                "r": {"start_offset_s": 20},
            }
        )
        assert out == []

    def test_sort_key_wrong_column_splits_real_group(self):
        """Kills the sort-key mutants (``start_offset_s`` → misspelled/
        uppercased). Under the mutant every sort key is 0 so insertion
        order is kept: a@0, b@10, c@0.5 → a and c never reach the same
        group window. Correct sort puts a and c adjacent → one group."""
        from soar_lab.domain.services.node_timings import _parallel_groups

        out = _parallel_groups(
            {
                "a": {"start_offset_s": 0.0},
                "b": {"start_offset_s": 10.0},
                "c": {"start_offset_s": 0.5},
            }
        )
        assert out == [{"nodes": ["a", "c"], "start_offset_s": 0.0}]


class TestWorkflowDefaults:
    """``started_at``/``completed_at`` defaults: missing ``started_at``
    defaults to 0 (no parse error); missing ``completed_at`` defaults to
    0 (no parse error, zero duration)."""

    def test_missing_started_at_is_zero_not_error(self):
        out = compute_node_timings(
            {"execution_id": "x", "completed_at": BASE + 100, "results": []}
        )
        assert out["data_quality"]["wf_timestamp_parse_error"] is False
        assert out["workflow_start"] == 0

    def test_missing_completed_at_is_zero_not_error(self):
        out = compute_node_timings(
            {"execution_id": "x", "started_at": BASE, "results": []}
        )
        assert out["data_quality"]["wf_timestamp_parse_error"] is False
        assert out["workflow_end"] == 0
        # end=0 falsy → duration 0, not round(0-BASE,3) negative garbage
        assert out["workflow_duration_s"] == 0

    def test_missing_started_at_node_offsets_from_zero(self):
        # Missing started_at → wf_start_s = 0.0 → node offset = its own
        # timestamp (huge) — NOT offset-by-1 (mutant default 1).
        out = compute_node_timings(
            {"execution_id": "x", "completed_at": BASE + 100,
             "results": [_node("n", 0, 1)]}
        )
        assert out["data_quality"]["wf_timestamp_parse_error"] is False
        assert out["nodes"]["n"]["start_offset_s"] == pytest.approx(BASE, abs=1)
