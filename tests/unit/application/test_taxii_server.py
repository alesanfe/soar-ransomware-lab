#!/usr/bin/env python3
"""Unit tests for taxii_server — TAXII-lite discovery, paging, write path."""

import json
from unittest.mock import Mock

import pytest

from soar_lab.application.use_cases.taxii_server import (
    ALERTS_COLLECTION_ID,
    WRITABLE_COLLECTION_ID,
    TaxiiLiteServer,
)


def _stix(objs):
    stix = Mock()
    stix.build_bundle = Mock(side_effect=lambda limit=None: {"objects": objs[: limit or len(objs)]})
    return stix


def _store(objs=None):
    s = Mock()
    s.list_objects = Mock(return_value=[json.dumps(o) for o in (objs or [])])
    s.append_object = Mock()
    s.set_status = Mock()
    s.get_status = Mock(return_value=None)
    return s


ALERT_OBJS = [
    {"type": "indicator", "id": "indicator--1", "created": "2026-01-01T00:00:00Z"},
    {"type": "indicator", "id": "indicator--2", "created": "2026-01-02T00:00:00Z"},
    {"type": "grouping", "id": "grouping--9", "created": "2026-01-03T00:00:00Z"},
]


class TestDiscovery:
    def test_discovery_and_api_root(self):
        s = TaxiiLiteServer(_stix([]), base_url="/api/v1/taxii2/")
        d = s.discovery()
        assert d["default"] == "/api/v1/taxii2/api/"
        assert d["api_roots"] == ["/api/v1/taxii2/api/"]
        r = s.api_root()
        assert r["versions"] == ["taxii-2.1"]

    def test_collections_advertise_writable_only_with_store(self):
        s = TaxiiLiteServer(_stix([]))
        cols = s.collections()["collections"]
        assert len(cols) == 1 and cols[0]["id"] == ALERTS_COLLECTION_ID
        s2 = TaxiiLiteServer(_stix([]), write_store=_store())
        assert len(s2.collections()["collections"]) == 2
        assert s2.collection(WRITABLE_COLLECTION_ID)["can_write"]
        assert s2.collection(ALERTS_COLLECTION_ID)["id"] == ALERTS_COLLECTION_ID
        assert s2.collection("nope") is None
        assert s.collection(WRITABLE_COLLECTION_ID) is None


class TestObjects:
    def test_alerts_collection_paging(self):
        s = TaxiiLiteServer(_stix(ALERT_OBJS))
        env = s.objects(ALERTS_COLLECTION_ID, limit=2)
        assert env["more"] and env["next"] == "2"
        assert len(env["objects"]) == 2
        env2 = s.objects(ALERTS_COLLECTION_ID, limit=2, next_token="2")
        assert not env2["more"] and len(env2["objects"]) == 1

    def test_match_type_and_added_after(self):
        s = TaxiiLiteServer(_stix(ALERT_OBJS))
        env = s.objects(ALERTS_COLLECTION_ID, match_type="grouping")
        assert [o["id"] for o in env["objects"]] == ["grouping--9"]
        env = s.objects(ALERTS_COLLECTION_ID, added_after="2026-01-02T00:00:00Z")
        assert len(env["objects"]) == 2

    def test_unknown_collection_and_no_store(self):
        s = TaxiiLiteServer(_stix(ALERT_OBJS))
        assert s.objects("bogus") is None
        assert s.objects(WRITABLE_COLLECTION_ID) is None

    def test_writable_reads_store_and_skips_bad_json(self):
        store = _store([{"type": "indicator", "id": "indicator--w1"}])
        store.list_objects.return_value = ["not-json", '{"type":"x","id":"x--1"}', 42]
        s = TaxiiLiteServer(_stix([]), write_store=store)
        env = s.objects(WRITABLE_COLLECTION_ID)
        assert env["objects"] == [{"type": "x", "id": "x--1"}]

    def test_store_outage_returns_empty(self):
        store = _store()
        store.list_objects.side_effect = RuntimeError("redis down")
        s = TaxiiLiteServer(_stix([]), write_store=store)
        assert s.objects(WRITABLE_COLLECTION_ID)["objects"] == []

    def test_invalid_next_token_offset_zero(self):
        s = TaxiiLiteServer(_stix(ALERT_OBJS))
        env = s.objects(ALERTS_COLLECTION_ID, next_token="garbage")
        assert len(env["objects"]) == 3


class TestManifest:
    def test_manifest_entries(self):
        s = TaxiiLiteServer(_stix(ALERT_OBJS))
        m = s.manifest(ALERTS_COLLECTION_ID)
        assert len(m["objects"]) == 3
        assert m["objects"][0]["id"] == "indicator--1"
        assert m["objects"][0]["media_type"].startswith("application/stix+json")
        assert m["objects"][0]["date_added"] == "2026-01-01T00:00:00Z"

    def test_manifest_unknown_and_no_store(self):
        s = TaxiiLiteServer(_stix([]))
        assert s.manifest("bogus") is None
        assert s.manifest(WRITABLE_COLLECTION_ID) is None

    def test_manifest_skips_idless(self):
        s = TaxiiLiteServer(_stix([{"type": "x"}, {"type": "i", "id": "i--1"}]))
        assert len(s.manifest(ALERTS_COLLECTION_ID)["objects"]) == 1


class TestWritePath:
    def _writable(self):
        store = _store()
        return TaxiiLiteServer(_stix([]), write_store=store), store

    def test_readonly_rejected(self):
        s, _ = self._writable()
        with pytest.raises(PermissionError):
            s.add_objects(ALERTS_COLLECTION_ID, {"objects": []})
        s2 = TaxiiLiteServer(_stix([]))
        assert s2.add_objects(WRITABLE_COLLECTION_ID, {"objects": []}) is None
        assert s.add_objects("bogus", {"objects": []}) is None

    def test_bad_envelope(self):
        s, _ = self._writable()
        with pytest.raises(ValueError):
            s.add_objects(WRITABLE_COLLECTION_ID, {"nope": 1})
        with pytest.raises(ValueError):
            s.add_objects(WRITABLE_COLLECTION_ID, "notdict")

    def test_mixed_validity_status(self):
        s, store = self._writable()
        status = s.add_objects(
            WRITABLE_COLLECTION_ID,
            {
                "objects": [
                    {"type": "indicator", "id": "indicator--abc"},
                    {"type": "indicator", "id": "wrongprefix--abc"},
                    {"type": "note"},
                    "not a dict",
                ]
            },
        )
        assert status["status"] == "complete"
        assert status["success_count"] == 1 and status["failure_count"] == 3
        assert status["total_count"] == 4
        assert status["successes"] == ["indicator--abc"]
        assert status["failures"][0]["object_index"] == 1
        assert store.append_object.call_count == 1
        assert store.set_status.call_args.args[0] == status["id"]

    def test_status_readback(self):
        s, store = self._writable()
        st = {"id": "s1", "status": "complete"}
        store.get_status.return_value = json.dumps(st)
        assert s.status("s1") == st
        store.get_status.return_value = "bad json{"
        assert s.status("s1") is None
        store.get_status.return_value = '["list"]'
        assert s.status("s1") is None
        store.get_status.side_effect = RuntimeError("down")
        assert s.status("s1") is None
        assert TaxiiLiteServer(_stix([])).status("s1") is None
