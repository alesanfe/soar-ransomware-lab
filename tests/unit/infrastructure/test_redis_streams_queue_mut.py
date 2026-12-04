#!/usr/bin/env python3
"""Mutation-hardening tests for RedisStreamsQueue — exact call args,
reason strings, DLQ lifecycle and retry-budget boundaries."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock

import pytest

from soar_lab.infrastructure.messaging.redis_streams_queue import RedisStreamsQueue


def _q():
    c = AsyncMock()
    return RedisStreamsQueue(c), c


class TestEnqueueAndRead:
    async def test_enqueue_exact_args_and_default_str(self):
        q, c = _q()
        c.xadd.return_value = "1-0"
        # non-JSON-serializable value -> default=str renders it
        out = await q.enqueue({"n": object()})
        assert out == "1-0"
        (stream, fields), kw = c.xadd.call_args
        assert stream == "soar:admissions"
        assert kw["maxlen"] == 100_000 and kw["approximate"] is True
        payload = json.loads(fields["payload"])
        assert payload["n"].startswith("<object object")

    async def test_read_exact_args(self):
        q, c = _q()
        c.xreadgroup.return_value = []
        await q.read("g1", "c1", count=7, block_ms=123)
        assert c.xreadgroup.call_args.args == ("g1", "c1", {"soar:admissions": ">"})
        assert c.xreadgroup.call_args.kwargs == {"count": 7, "block": 123}
        c.xgroup_create.assert_awaited_once()

    async def test_claim_stale_exact_args(self):
        q, c = _q()
        c.xautoclaim.return_value = ("0-0", [], [])
        out = await q.claim_stale("g", "c", 5000)
        assert out == []
        args, kw = c.xautoclaim.call_args
        assert args == ("soar:admissions", "g", "c")
        assert kw == {"min_idle_time": 5000, "start_id": "0-0", "count": 100}

    async def test_claim_stale_exception_logs_and_empty(self, caplog):
        q, c = _q()
        c.xautoclaim.side_effect = RuntimeError("redis gone")
        with caplog.at_level("WARNING"):
            assert await q.claim_stale("g", "c", 1) == []
        assert "XAUTOCLAIM failed" in caplog.text

    async def test_claim_stale_decodes_and_poisons(self):
        q, c = _q()
        c.xautoclaim.return_value = (
            "0-0",
            [("1-0", {b"payload": b'{"a":1}'}), ("2-0", {b"payload": b"bad{"})],
            [],
        )
        out = await q.claim_stale("g", "c", 1)
        assert out == [("1-0", {"a": 1})]
        # poison entry went to DLQ and was acked
        assert c.xadd.await_count == 1
        c.xack.assert_awaited_once_with("soar:admissions", "g", "2-0")

    async def test_ack_exact_args(self):
        q, c = _q()
        await q.ack("g", "1-0")
        c.xack.assert_awaited_once_with("soar:admissions", "g", "1-0")


class TestDeadLetter:
    async def test_reason_truncated_512(self):
        q, c = _q()
        await q.dead_letter({"a": 1}, "r" * 600)
        (_, fields), kw = c.xadd.call_args
        assert fields["reason"] == "r" * 512
        assert kw["approximate"] is True

    async def test_ensure_group_busygroup_ok_other_raises(self):
        q, c = _q()
        c.xgroup_create.side_effect = Exception("BUSYGROUP exists")
        await q.ensure_group("g")
        c.xgroup_create.side_effect = Exception("OOM")
        with pytest.raises(Exception, match="OOM"):
            await q.ensure_group("g")
        args, kw = c.xgroup_create.call_args
        assert kw == {"id": "0", "mkstream": True}


class TestDepth:
    async def test_pending_plus_lag_bytes_keys(self):
        q, c = _q()
        c.xinfo_groups.return_value = [
            {b"pending": 3, b"lag": 4},
            {b"pending": 0, b"lag": 0},
        ]
        assert await q.depth() == 7

    async def test_str_key_fallback(self):
        q, c = _q()
        c.xinfo_groups.return_value = [{"pending": 2, "lag": 5}]
        assert await q.depth() == 7

    async def test_missing_keys_default_zero(self):
        q, c = _q()
        c.xinfo_groups.return_value = [{"pending": 2}]
        assert await q.depth() == 2

    async def test_xinfo_error_falls_to_xlen(self):
        q, c = _q()
        c.xinfo_groups.side_effect = RuntimeError("nope")
        c.xlen.return_value = 9
        assert await q.depth() == 9
        c.xlen.assert_awaited_once_with("soar:admissions")

    async def test_stream_length_and_dlq_size_streams(self):
        q, c = _q()
        c.xlen.side_effect = [10, 3]
        assert await q.stream_length() == 10
        assert await q.dlq_size() == 3
        assert c.xlen.await_args_list[0].args == ("soar:admissions",)
        assert c.xlen.await_args_list[1].args == ("soar:admissions:dlq",)


class TestDlqList:
    async def test_count_default_50(self):
        q, c = _q()
        c.xrange.return_value = []
        await q.dlq_list()
        assert c.xrange.call_args.args == ("soar:admissions:dlq",)
        assert c.xrange.call_args.kwargs == {"count": 50}

    async def test_decodes_and_unknown_reason(self):
        q, c = _q()
        c.xrange.return_value = [
            ("1-0", {b"payload": b'{"a":1}', b"reason": b"fwd"}),
            ("2-0", {}),
            ("3-0", {b"payload": b"notjson", b"reason": b"decode_failed"}),
        ]
        out = await q.dlq_list()
        assert out[0] == {
            "dlq_entry_id": "1-0",
            "reason": "fwd",
            "payload": {"a": 1},
        }
        assert out[1]["reason"] == "unknown" and out[1]["payload"] is None
        assert out[2]["payload"] is None and out[2]["reason"] == "decode_failed"


class TestDlqRedrive:
    async def test_missing_returns_false(self):
        q, c = _q()
        c.xrange.return_value = []
        assert await q.dlq_redrive("9-9") is False
        assert c.xrange.call_args.kwargs == {"min": "9-9", "max": "9-9"}

    async def test_bad_payload_false(self):
        q, c = _q()
        c.xrange.return_value = [("1-0", {b"payload": b"[1,2]"})]
        assert await q.dlq_redrive("1-0") is False

    async def test_success_resets_attempts_and_cleans(self):
        q, c = _q()
        c.xrange.return_value = [
            ("1-0", {b"payload": json.dumps({"attempts": 4, "x": 1}).encode()})
        ]
        c.xadd.return_value = "2-0"
        assert await q.dlq_redrive("1-0") is True
        sent = json.loads(c.xadd.call_args.args[1]["payload"])
        assert sent["attempts"] == 0
        assert isinstance(sent["redriven_at"], float)
        c.xdel.assert_awaited_once_with("soar:admissions:dlq", "1-0")


class TestDlqForward:
    """dlq_forward — real implementation (routes tests mock it away)."""

    async def test_missing_entry_returns_false(self):
        q, c = _q()
        c.xrange.return_value = []
        assert await q.dlq_forward("9-9", "soar:reprocess") is False
        args, kw = c.xrange.call_args
        assert args == ("soar:admissions:dlq",)
        assert kw == {"min": "9-9", "max": "9-9"}
        c.xadd.assert_not_awaited()

    async def test_non_dict_payload_returns_false(self):
        q, c = _q()
        c.xrange.return_value = [("1-0", {b"payload": b"[1,2]"})]
        assert await q.dlq_forward("1-0", "soar:reprocess") is False
        c.xadd.assert_not_awaited()
        c.xdel.assert_not_awaited()

    async def test_missing_payload_key_returns_false(self):
        q, c = _q()
        c.xrange.return_value = [("1-0", {b"reason": b"fwd"})]
        assert await q.dlq_forward("1-0", "soar:reprocess") is False
        c.xadd.assert_not_awaited()

    async def test_bad_json_payload_returns_false(self):
        q, c = _q()
        c.xrange.return_value = [("1-0", {b"payload": b"{{oops"})]
        assert await q.dlq_forward("1-0", "soar:reprocess") is False

    async def test_success_enriches_moves_and_logs(self, caplog):
        import logging

        q, c = _q()
        c.xrange.return_value = [
            ("1-0", {b"payload": json.dumps({"alert": "x"}).encode()})
        ]
        c.xadd.return_value = "7-0"
        with caplog.at_level(logging.INFO):
            assert await q.dlq_forward("1-0", "soar:reprocess") is True
        args, kw = c.xadd.call_args
        assert args[0] == "soar:reprocess"
        sent = json.loads(args[1]["payload"])
        assert sent["alert"] == "x"
        assert sent["forwarded_from_dlq"] == "soar:admissions:dlq"
        assert isinstance(sent["forwarded_at"], float)
        c.xdel.assert_awaited_once_with("soar:admissions:dlq", "1-0")
        msgs = [r.getMessage() for r in caplog.records]
        assert msgs == ["Forwarded DLQ entry 1-0 to stream soar:reprocess"]


class TestDlqImport:
    """dlq_import — real implementation."""

    async def test_imports_only_dicts_and_counts(self, caplog):
        import logging

        q, c = _q()
        with caplog.at_level(logging.INFO):
            n = await q.dlq_import([{"a": 1}, "junk", None, {"b": 2}])
        assert n == 2
        assert c.xadd.await_count == 2
        first = c.xadd.call_args_list[0].args
        assert first[0] == "soar:admissions:dlq"
        fields = first[1]
        assert json.loads(fields["payload"]) == {"a": 1}
        assert fields["reason"] == "imported"
        msgs = [r.getMessage() for r in caplog.records]
        assert msgs == ["Imported 2 entries into DLQ soar:admissions:dlq"]

    async def test_reason_truncated_at_200(self):
        q, c = _q()
        n = await q.dlq_import([{"x": 1}], reason="R" * 300)
        assert n == 1
        assert c.xadd.call_args.args[1]["reason"] == "R" * 200

    async def test_empty_imports_nothing(self):
        q, c = _q()
        assert await q.dlq_import([]) == 0
        c.xadd.assert_not_awaited()


class TestDlqPurgeAndAuto:
    async def test_purge_trims_and_counts(self):
        q, c = _q()
        c.xlen.return_value = 4
        assert await q.dlq_purge() == 4
        c.xtrim.assert_awaited_once_with("soar:admissions:dlq", maxlen=0)

    async def test_purge_empty_no_trim(self):
        q, c = _q()
        c.xlen.return_value = 0
        assert await q.dlq_purge() == 0
        c.xtrim.assert_not_awaited()

    _SENT = object()

    def _dlq_row(self, eid="0-0", reason="fwd", payload=_SENT):
        if payload is self._SENT:
            payload = {}
        return {"dlq_entry_id": eid, "reason": reason, "payload": payload}

    async def test_auto_redrive_skips_decode_failed_and_nondict(self):
        q, c = _q()
        q.dlq_list = AsyncMock(
            return_value=[
                self._dlq_row(reason="decode_failed"),
                self._dlq_row(payload=None),
            ]
        )
        assert await q.dlq_auto_redrive() == 0
        c.xadd.assert_not_awaited()

    async def test_auto_redrive_budget_and_redrive(self):
        q, c = _q()
        q.dlq_list = AsyncMock(
            return_value=[
                self._dlq_row("1-0", payload={"redrive_count": 3}),  # over budget
                self._dlq_row("2-0", payload={"x": 1}),
            ]
        )
        c.xadd.return_value = "9-9"
        n = await q.dlq_auto_redrive()
        assert n == 1
        sent = json.loads(c.xadd.call_args.args[1]["payload"])
        assert sent["redrive_count"] == 1 and sent["attempts"] == 0
        c.xdel.assert_awaited_once_with("soar:admissions:dlq", "2-0")

    async def test_auto_redrive_min_age_blocks(self):
        import time as _t

        q, c = _q()
        young_ms = int(_t.time() * 1000) - 1000  # 1s old
        q.dlq_list = AsyncMock(
            return_value=[self._dlq_row(f"{young_ms}-0", payload={"x": 1})]
        )
        assert await q.dlq_auto_redrive(min_age_s=60.0) == 0
        c.xadd.assert_not_awaited()

    async def test_auto_redrive_backoff_exponential(self):
        import time as _t

        q, c = _q()
        # redrive_count=1 -> needs 120s age; entry is 90s old -> skipped
        entry_ms = int(_t.time() * 1000) - 90_000
        q.dlq_list = AsyncMock(
            return_value=[
                self._dlq_row(f"{entry_ms}-0", payload={"redrive_count": 1})
            ]
        )
        assert await q.dlq_auto_redrive(min_age_s=60.0) == 0

    async def test_auto_redrive_bad_entry_id_still_redrives(self):
        q, c = _q()
        c.xadd.return_value = "9-9"
        q.dlq_list = AsyncMock(
            return_value=[self._dlq_row("garbage", payload={"x": 1})]
        )
        assert await q.dlq_auto_redrive() == 1


class TestMetrics:
    async def test_metrics_shape_and_group_values(self):
        q, c = _q()
        c.xlen.side_effect = [8, 2]
        c.xinfo_groups.return_value = [
            {b"name": b"other", b"pending": 99, b"lag": 99},
            {b"name": b"soar-api", b"pending": 5, b"lag": 7},
        ]
        out = await q.metrics()
        assert out["pending"] == 5
        assert out["consumer_lag"] == 7
        assert out["stream_length"] == 8
        assert out["dlq_size"] == 2
        # queue_depth sums pending+lag over ALL groups: 99+99+5+7
        assert out["queue_depth"] == 210

    async def test_metrics_missing_lag_none(self):
        q, c = _q()
        c.xlen.side_effect = [0, 0]
        c.xinfo_groups.return_value = [{"name": "soar-api", "pending": 2}]
        out = await q.metrics()
        assert out["pending"] == 2
        assert out["consumer_lag"] is None

    async def test_metrics_xinfo_error_safe(self):
        q, c = _q()
        c.xlen.return_value = 0
        c.xinfo_groups.side_effect = RuntimeError("down")
        out = await q.metrics()
        assert out["pending"] is None
        assert out["consumer_lag"] is None


class TestPoisonAndDecode:
    async def test_poison_fields_exact(self, caplog):
        q, c = _q()
        fields = {b"payload": b"\xff\xfe{bad"}
        with caplog.at_level("WARNING"):
            await q._poison_to_dlq("g", "1-0", fields)
        (_, f), kw = c.xadd.call_args
        assert f["reason"] == "decode_failed"
        assert f["source_entry_id"] == "1-0"
        assert len(f["payload"]) <= 4000
        c.xack.assert_awaited_once_with("soar:admissions", "g", "1-0")
        assert "Poison queue entry" in caplog.text

    async def test_decode_rows_none(self):
        q, _ = _q()
        assert await q._decode(None, "g") == []

    def test_decode_fields_variants(self, caplog):
        f = RedisStreamsQueue._decode_fields
        assert f({}) is None
        assert f({b"payload": b'{"x":2}'}) == {"x": 2}
        with caplog.at_level("WARNING"):
            assert f({b"payload": b"oops"}) is None
        assert "Undecodable queue payload skipped" in caplog.text

    def test_decode_fields_invalid_utf8_replaced_not_raised(self):
        """errors="replace" — invalid UTF-8 yields � (json fails → None),
        not a UnicodeDecodeError (kills errors→strict/removal mutants)."""
        f = RedisStreamsQueue._decode_fields
        assert f({b"payload": b"\xff\xfe"}) is None

    def test_s_helper(self):
        assert RedisStreamsQueue._s(b"a") == "a"
        assert RedisStreamsQueue._s(3) == "3"


class TestMetricsWaitPercentiles:
    """Kill the XPENDING wait_seconds block mutants — exact call args,
    every idle-key form, tuple rows, percentile math and error logging."""

    async def test_xpending_call_exact_args(self):
        q, c = _q()
        c.xlen.return_value = 0
        c.xinfo_groups.return_value = []
        c.xpending_range.return_value = []
        await q.metrics("g1")
        c.xpending_range.assert_awaited_once_with(
            "soar:admissions", "g1", min="-", max="+", count=512
        )

    async def test_wait_percentiles_exact_100(self):
        q, c = _q()
        c.xlen.return_value = 0
        c.xinfo_groups.return_value = []
        # 100 unsorted samples: idle_ms = i*100+37 -> distinct float
        # centiseconds; sorted = [137, 237, ..., 10037]
        c.xpending_range.return_value = [
            {"idle": (99 - i) * 100 + 37} for i in range(100)
        ]
        out = await q.metrics()
        # idx = round(p*99): p50->round(49.5)=50->5037ms, p95->94->9437,
        # p99->round(98.01)=98->9837
        assert out["wait_seconds"] == {
            "p50": 5.037,
            "p95": 9.437,
            "p99": 9.837,
            "samples": 100,
        }

    async def test_wait_dict_key_variants_and_non_dict_keys(self):
        q, c = _q()
        c.xlen.return_value = 0
        c.xinfo_groups.return_value = []
        c.xpending_range.return_value = [
            {"idle": 4000},                      # str "idle"
            {b"time_since_delivered": 1000},     # bytes tsd
            {b"idle": 3000},                     # bytes "idle"
            {"time_since_delivered": 2000},      # str tsd
            {"a": 1, "b": 2, "c": 3},            # >=3 keys, no idle -> skip
        ]
        out = await q.metrics()
        # sorted idles [1000, 2000, 3000, 4000]; n=4
        # p50->round(1.5)=2->3.0, p95->round(2.85)=3->4.0, p99->3->4.0
        assert out["wait_seconds"] == {
            "p50": 3.0,
            "p95": 4.0,
            "p99": 4.0,
            "samples": 4,
        }

    async def test_wait_tuple_form_len3(self):
        q, c = _q()
        c.xlen.return_value = 0
        c.xinfo_groups.return_value = []
        c.xpending_range.return_value = [
            ("1-0", "consumer-a", 5000, 2),
            ["2-0", "consumer-b", 7000, 1],
            ("3-0", "consumer-c", 9000),  # len exactly 3 -> e[2]
        ]
        out = await q.metrics()
        # sorted [5000, 7000, 9000]; n=3 -> p50 idx1, p95/p99 idx2
        assert out["wait_seconds"] == {
            "p50": 7.0,
            "p95": 9.0,
            "p99": 9.0,
            "samples": 3,
        }

    async def test_wait_empty_pend_no_key(self):
        q, c = _q()
        c.xlen.return_value = 0
        c.xinfo_groups.return_value = []
        c.xpending_range.return_value = []
        out = await q.metrics()
        assert "wait_seconds" not in out

    async def test_wait_xpending_error_logs_and_omits(self, caplog):
        q, c = _q()
        c.xlen.return_value = 0
        c.xinfo_groups.return_value = []
        c.xpending_range.side_effect = RuntimeError("boom-xpend")
        with caplog.at_level("DEBUG"):
            out = await q.metrics()
        assert "wait_seconds" not in out
        assert "xpending_range unavailable" in caplog.text
        assert "boom-xpend" in caplog.text


class TestDeadLetterSerialization:
    async def test_dead_letter_default_str_serializes(self):
        import datetime

        q, c = _q()
        entry = {"when": datetime.datetime(2024, 1, 2, 3, 4, 5), "b": b"x"}
        await q.dead_letter(entry, "r" * 600)
        (_, fields), _ = c.xadd.call_args
        payload = json.loads(fields["payload"])
        assert payload["when"] == "2024-01-02 03:04:05"
        assert payload["b"] == "b'x'"
        assert len(fields["reason"]) == 512


class TestPoisonRawDecode:
    """Bytes payloads must be *decoded* (not str-repr'd) and non-bytes
    payloads stringified — kills decode-path/arg mutants."""

    async def test_poison_bytes_decoded_not_repr(self):
        q, c = _q()
        await q._poison_to_dlq("g", "1-0", {b"payload": b'{"k": 7}'})
        (_, fields), _ = c.xadd.call_args
        assert fields["payload"] == '{"k": 7}'

    async def test_poison_str_payload_stringified(self):
        q, c = _q()
        await q._poison_to_dlq("g", "1-0", {"payload": "plain-text"})
        (_, fields), _ = c.xadd.call_args
        assert fields["payload"] == "plain-text"

    async def test_poison_invalid_utf8_replaced(self):
        q, c = _q()
        await q._poison_to_dlq("g", "1-0", {b"payload": b"\xff\xfe!"})
        (_, fields), _ = c.xadd.call_args
        assert fields["payload"] == "��!"
        assert fields["payload"] != "<undecodable>"


class TestAutoRedriveBoundaries:
    _SENT = object()

    def _row(self, eid="0-0", reason="fwd", payload=_SENT):
        if payload is self._SENT:
            payload = {}
        return {"dlq_entry_id": eid, "reason": reason, "payload": payload}

    async def test_default_min_age_boundary(self):
        # entry ~60.5s old with default min_age_s=60 -> redrives; a 61s
        # default would skip it.
        import time as _t

        q, c = _q()
        entry_ms = int(_t.time() * 1000) - 60_500
        q.dlq_list = AsyncMock(
            return_value=[self._row(f"{entry_ms}-0", payload={"x": 1})]
        )
        c.xadd.return_value = "9-9"
        assert await q.dlq_auto_redrive() == 1

    async def test_nondict_payload_continues_not_breaks(self):
        q, c = _q()
        q.dlq_list = AsyncMock(
            return_value=[
                self._row("1-0", payload="not-a-dict"),
                self._row("2-0", payload={"x": 1}),
            ]
        )
        c.xadd.return_value = "9-9"
        assert await q.dlq_auto_redrive() == 1
        c.xdel.assert_awaited_once_with("soar:admissions:dlq", "2-0")

    async def test_young_entry_continues_not_breaks(self):
        import time as _t

        q, c = _q()
        young_ms = int(_t.time() * 1000) - 1000
        q.dlq_list = AsyncMock(
            return_value=[
                self._row(f"{young_ms}-0", payload={"x": 1}),  # too young
                self._row("2-0", payload={"y": 2}),            # epoch -> old
            ]
        )
        c.xadd.return_value = "9-9"
        assert await q.dlq_auto_redrive() == 1
        c.xdel.assert_awaited_once_with("soar:admissions:dlq", "2-0")

    async def test_wait_percentiles_low_index_boundary(self):
        """N<=2 samples make idx = round(p*(N-1)) == 0 — a floor of
        ``max(1, ...)`` (mutant) picks idles[1] for p50 instead of
        idles[0]."""
        q, c = _q()
        c.xlen.return_value = 0
        c.xinfo_groups.return_value = []
        c.xpending_range.return_value = [{"idle": 1000}, {"idle": 2000}]
        out = await q.metrics()
        # p50 -> round(0.5*1)=round(0.5)=0 -> idles[0]=1000ms=1.0s
        assert out["wait_seconds"]["p50"] == 1.0
        # single sample: p50/p95/p99 all idx 0
        c.xpending_range.return_value = [{"idle": 4000}]
        out = await q.metrics()
        assert out["wait_seconds"] == {
            "p50": 4.0, "p95": 4.0, "p99": 4.0, "samples": 1,
        }

    async def test_wait_percentiles_failure_log_prefix(self, caplog):
        """The debug log must start with the literal — a decorated
        ``XX...XX`` message mutant is observable via startswith."""
        q, c = _q()
        c.xlen.return_value = 0
        c.xinfo_groups.return_value = []
        c.xpending_range.side_effect = ConnectionError("redis gone")
        with caplog.at_level("DEBUG"):
            out = await q.metrics()
        assert "wait_seconds" not in out
        msgs = [r.getMessage() for r in caplog.records]
        assert any(m.startswith("xpending_range unavailable") for m in msgs)
