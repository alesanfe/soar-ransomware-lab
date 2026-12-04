"""F6: StixExportUseCase — STIX 2.1 bundle from alert corpus."""

from soar_lab.application.use_cases.stix_export import StixExportUseCase

SHA = "ed01ebfbc9eb5bbea545af4d01bf5f107166184ded876d9e1168d6588e7dc4cb"
ALERTS = [
    {
        "alert_id": "AL-1",
        "data": {"hash": SHA, "source_ip": "185.220.101.4", "domain": "c2.example.com"},
    },
    {"alert_id": "AL-2", "data": {}},  # no IoCs → skipped
    {"alert_id": "AL-3", "hash": SHA},  # same IoC different alert → own indicator
]


def _uc(alerts=ALERTS):
    return StixExportUseCase(alerts_provider=lambda: alerts)


class TestBundle:
    def test_bundle_structure(self):
        b = _uc().build_bundle()
        assert b["type"] == "bundle"
        assert b["id"].startswith("bundle--")
        types = {o["type"] for o in b["objects"]}
        assert {"identity", "indicator", "grouping"} <= types

    def test_indicator_patterns(self):
        b = _uc().build_bundle()
        patterns = {o["pattern"] for o in b["objects"] if o["type"] == "indicator"}
        assert any("SHA-256" in p for p in patterns)
        assert any("ipv4-addr" in p for p in patterns)
        assert any("domain-name" in p for p in patterns)

    def test_alert_without_iocs_no_grouping(self):
        b = _uc().build_bundle()
        groupings = [o for o in b["objects"] if o["type"] == "grouping"]
        names = {g["name"] for g in groupings}
        assert "Lab incident AL-2" not in names

    def test_deterministic_ids(self):
        ids_a = {o["id"] for o in _uc().build_bundle()["objects"]}
        ids_b = {o["id"] for o in _uc().build_bundle()["objects"]}
        assert ids_a == ids_b

    def test_limit(self):
        b = _uc().build_bundle(limit=1)
        assert "Lab incident AL-3" not in {o.get("name") for o in b["objects"]}

    def test_requires_provider(self):
        import pytest

        with pytest.raises(ValueError):
            StixExportUseCase(None)


class TestIocExtraction:
    """IoC extraction coverage — real alert fields map to typed patterns."""

    def test_url_field_extracted(self):
        b = _uc([{"alert_id": "U1", "url": "http://c2.evil.example/dl/p.exe"}]).build_bundle()
        patterns = {o["pattern"] for o in b["objects"] if o["type"] == "indicator"}
        assert "[url:value = 'http://c2.evil.example/dl/p.exe']" in patterns

    def test_c2_ips_list_iterated(self):
        b = _uc(
            [{"alert_id": "L1", "c2_ips": ["185.220.101.4", "91.121.0.1"]}]
        ).build_bundle()
        patterns = {o["pattern"] for o in b["objects"] if o["type"] == "indicator"}
        assert "[ipv4-addr:value = '185.220.101.4']" in patterns
        assert "[ipv4-addr:value = '91.121.0.1']" in patterns

    def test_md5_and_sha1_typed_by_length(self):
        md5 = "d41d8cd98f00b204e9800998ecf8427e"
        sha1 = "da39a3ee5e6b4b0d3255bfef95601890afd80709"
        b = _uc([{"alert_id": "H1", "md5": md5, "sha1": sha1}]).build_bundle()
        patterns = {o["pattern"] for o in b["objects"] if o["type"] == "indicator"}
        assert f"[file:hashes.'MD5' = '{md5}']" in patterns
        assert f"[file:hashes.'SHA-1' = '{sha1}']" in patterns

    def test_invalid_ipv4_rejected(self):
        # 999.x passed the old regex — ipaddress must reject it.
        b = _uc([{"alert_id": "B1", "src_ip": "999.1.1.1"}]).build_bundle()
        assert not [o for o in b["objects"] if o["type"] == "indicator"]

    def test_ipv6_extracted(self):
        b = _uc([{"alert_id": "V6", "ip": "2001:db8::ff00:42:8329"}]).build_bundle()
        patterns = {o["pattern"] for o in b["objects"] if o["type"] == "indicator"}
        assert "[ipv6-addr:value = '2001:db8::ff00:42:8329']" in patterns

    def test_file_path_extracts_name_and_directory(self):
        b = _uc(
            [{"alert_id": "F1", "file_path": "C:\\ProgramData\\evil\\max.vbs"}]
        ).build_bundle()
        patterns = {o["pattern"] for o in b["objects"] if o["type"] == "indicator"}
        assert "[file:name = 'max.vbs']" in patterns
        assert "[directory:path = 'C:\\\\ProgramData\\\\evil']" in patterns

    def test_every_emitted_pattern_grammar_valid(self):
        from stix2patterns.validator import validate

        alerts = [
            {
                "alert_id": "ALL",
                "hash": SHA,
                "src_ip": "10.0.0.1",
                "domain": "c2.example.com",
                "url": "http://c2.example/x?y='z'",
                "file_path": "/tmp/ev il.sh",
                "c2_ips": ["1.2.3.4", "not-an-ip"],
            }
        ]
        b = _uc(alerts).build_bundle()
        for o in b["objects"]:
            if o["type"] == "indicator":
                assert validate(o["pattern"]), f"invalid pattern: {o['pattern']}"
        # The malformed IP in c2_ips must have been dropped.
        assert all("not-an-ip" not in o.get("name", "") for o in b["objects"])
