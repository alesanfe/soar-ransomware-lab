#!/usr/bin/env python3
"""Mutation-kill tests for domain stix_export — targets the 29 documented
survivors in ``_identity`` (16), ``_emit`` (7), ``_iter_ip`` (4), ``_esc`` (2)
and ``iter_iocs`` edge semantics."""

import logging
import uuid

from soar_lab.domain.services.stix_export import (
    STIX_NS,
    STIX_SPEC_VERSION,
    _identity,
    build_bundle,
    iter_iocs,
)

SHA = "ed01ebfbc9eb5bbea545af4d01bf5f107166184ded876d9e1168d6588e7dc4cb"
CREATED = "2026-01-01T00:00:00Z"


def _patterns(alerts):
    return build_bundle(alerts, CREATED)["objects"]


class TestIdentity:
    """16 survivors were dict-literal flips — assert every field exactly."""

    def test_identity_fields_exact(self):
        obj = _identity(CREATED)
        assert obj["type"] == "identity"
        assert obj["spec_version"] == "2.1"
        assert obj["name"] == "SOAR Ransomware Lab"
        assert obj["identity_class"] == "system"
        assert obj["created"] == CREATED
        assert obj["modified"] == CREATED

    def test_identity_id_deterministic_uuid5(self):
        expected = f"identity--{uuid.uuid5(STIX_NS, 'identity:SOAR Ransomware Lab')}"
        assert _identity(CREATED)["id"] == expected
        assert _identity("other-ts")["id"] == expected  # ts doesn't change id

    def test_bundle_contains_identity_and_marking_first(self):
        objs = _patterns([{"alert_id": "A", "hash": SHA}])
        assert objs[0]["type"] == "identity"
        assert objs[1]["type"] == "marking-definition"
        assert objs[1]["definition_type"] == "tlp"
        assert objs[1]["definition"] == {"tlp": "clear"}
        assert objs[1]["name"] == "TLP:CLEAR"


class TestEmit:
    """Invalid patterns must be dropped (yield nothing) AND logged."""

    def test_valid_pattern_yields_pair(self):
        from soar_lab.domain.services.stix_export import _emit

        out = list(_emit("[ipv4-addr:value = '1.2.3.4']", "ipv4:1.2.3.4"))
        assert out == [("[ipv4-addr:value = '1.2.3.4']", "ipv4:1.2.3.4")]

    def test_invalid_pattern_dropped_and_logged(self, caplog):
        from soar_lab.domain.services.stix_export import _emit

        with caplog.at_level(logging.WARNING, "soar_lab.domain.services.stix_export"):
            out = list(_emit("[this is (not valid stix", "bad"))
        assert out == []
        assert any("dropping invalid STIX pattern" in r.message for r in caplog.records)

    def test_invalid_pattern_log_message_exact(self, caplog):
        """``_emit`` mutmut_3/5/6 — the pattern must be logged via the %r
        arg: a None arg renders ``'None'``, a missing arg crashes
        getMessage(), and a decorated ``XX…XX`` literal breaks equality."""
        from soar_lab.domain.services.stix_export import _emit

        with caplog.at_level(logging.WARNING, "soar_lab.domain.services.stix_export"):
            list(_emit("[this is (not valid stix", "bad"))
        rec = next(
            r for r in caplog.records if "STIX pattern" in r.getMessage()
        )
        assert rec.getMessage() == (
            "dropping invalid STIX pattern: '[this is (not valid stix'"
        )


class TestIterIp:
    def test_label_prefix_ipv4(self):
        iocs = list(iter_iocs({"alert_id": "A", "src_ip": "185.220.101.4"}))
        assert ("[ipv4-addr:value = '185.220.101.4']", "ipv4:185.220.101.4") in iocs

    def test_label_prefix_ipv6(self):
        iocs = list(iter_iocs({"alert_id": "A", "ipv6": "2001:db8::1"}))
        assert ("[ipv6-addr:value = '2001:db8::1']", "ipv6:2001:db8::1") in iocs

    def test_whitespace_stripped_before_parse(self):
        """`.strip()` — ' 1.2.3.4 ' must still parse (deletion → ValueError)."""
        iocs = list(iter_iocs({"alert_id": "A", "src_ip": " 1.2.3.4 "}))
        assert ("[ipv4-addr:value = '1.2.3.4']", "ipv4:1.2.3.4") in iocs

    def test_non_string_ip_items_skipped(self):
        iocs = list(iter_iocs({"alert_id": "A", "ips": ["1.2.3.4", 42, None, {}]}))
        assert iocs == [("[ipv4-addr:value = '1.2.3.4']", "ipv4:1.2.3.4")]


class TestEsc:
    def test_quote_escaped(self):
        iocs = list(iter_iocs({"alert_id": "A", "url": "http://x/y?z='q'"}))
        assert ("[url:value = 'http://x/y?z=\\'q\\'']", "url:http://x/y?z='q'") in iocs

    def test_backslash_escaped_before_quote(self):
        """Order matters: \\ then ' — a swapped order corrupts \\\' sequences."""
        iocs = list(iter_iocs({"alert_id": "A", "file_path": "C:\\dir\\name.txt"}))
        file_ioc = [p for p in iocs if p[1].startswith("file:")][0]
        assert file_ioc == ("[file:name = 'name.txt']", "file:name.txt")


class TestIterIocsSemantics:
    def test_data_non_dict_ignored(self):
        iocs = list(iter_iocs({"alert_id": "A", "data": "garbage", "hash": SHA}))
        assert any("SHA-256" in p for p, _ in iocs)

    def test_non_hex_hash_rejected(self):
        iocs = list(iter_iocs({"alert_id": "A", "sha256": "zz" * 32}))
        assert iocs == []

    def test_hex_wrong_length_rejected(self):
        iocs = list(iter_iocs({"alert_id": "A", "hash": "a" * 16}))
        assert iocs == []

    def test_hash_lowercased_in_pattern_label_truncated(self):
        """Pattern lowercases the hash; label = algo.lower() + ':' +
        first 12 chars of the ORIGINAL value (case preserved)."""
        iocs = list(iter_iocs({"alert_id": "A", "hash": SHA.upper()}))
        pat, label = iocs[0]
        assert pat == f"[file:hashes.'SHA-256' = '{SHA}']"
        assert label == f"sha-256:{SHA.upper()[:12]}"

    def test_domain_lowercased_pattern_original_label(self):
        iocs = list(iter_iocs({"alert_id": "A", "domain": "C2.Evil.COM"}))
        assert ("[domain-name:value = 'c2.evil.com']", "domain:C2.Evil.COM") in iocs

    def test_url_without_scheme_rejected(self):
        iocs = list(iter_iocs({"alert_id": "A", "url": "not a url"}))
        assert iocs == []

    def test_path_trailing_slash_no_name_skipped(self):
        iocs = list(iter_iocs({"alert_id": "A", "file_path": "C:\\dir\\"}))
        assert iocs == []

    def test_path_root_only_directory(self):
        """/tmp/evil.sh → name + directory '/tmp'."""
        iocs = list(iter_iocs({"alert_id": "A", "file_path": "/tmp/evil.sh"}))
        assert ("[file:name = 'evil.sh']", "file:evil.sh") in iocs
        assert ("[directory:path = '/tmp']", "dir:/tmp") in iocs

    def test_root_and_data_both_scanned(self):
        iocs = list(
            iter_iocs({"alert_id": "A", "src_ip": "1.2.3.4",
                       "data": {"domain": "d.evil.com"}})
        )
        pats = [p for p, _ in iocs]
        assert "[ipv4-addr:value = '1.2.3.4']" in pats
        assert "[domain-name:value = 'd.evil.com']" in pats

    def test_blank_path_skipped(self):
        iocs = list(iter_iocs({"alert_id": "A", "file_path": "   "}))
        assert iocs == []


class TestBuildBundleSemantics:
    def test_non_dict_alert_skipped(self):
        objs = _patterns(["garbage", {"alert_id": "A", "hash": SHA}])
        assert any(o["type"] == "indicator" for o in objs)

    def test_same_ioc_different_alert_distinct_indicator(self):
        """iid keyed on alert_id+pattern — same IoC in two alerts → 2 objects."""
        objs = _patterns([{"alert_id": "A", "hash": SHA}, {"alert_id": "B", "hash": SHA}])
        inds = [o for o in objs if o["type"] == "indicator"]
        assert len(inds) == 2
        assert inds[0]["id"] != inds[1]["id"]

    def test_indicator_fields(self):
        objs = _patterns([{"alert_id": "AL-9", "hash": SHA}])
        ind = next(o for o in objs if o["type"] == "indicator")
        assert ind["spec_version"] == STIX_SPEC_VERSION
        assert ind["pattern_type"] == "stix"
        assert ind["valid_from"] == CREATED
        assert ind["confidence"] == 80
        assert ind["created_by_ref"] == objs[0]["id"]
        assert ind["object_marking_refs"] == [objs[1]["id"]]
        assert ind["name"].endswith("(AL-9)")
        assert ind["created"] == ind["modified"] == CREATED
        assert ind["id"].startswith("indicator--")
        assert "--None" not in ind["id"]
        assert ind["description"] == "IoC observed in lab alert AL-9"
        assert set(ind) == {
            "type", "spec_version", "id", "created", "modified", "name",
            "description", "pattern", "pattern_type", "valid_from",
            "created_by_ref", "confidence", "object_marking_refs",
        }

    def test_identity_and_marking_ids(self):
        objs = _patterns([{"alert_id": "AL-9", "hash": SHA}])
        assert objs[0]["id"].startswith("identity--")
        assert objs[0]["name"] == "SOAR Ransomware Lab"
        assert objs[1]["id"].startswith("marking-definition--")
        assert "--None" not in objs[0]["id"]

    def test_grouping_refs_and_fields(self):
        objs = _patterns([{"alert_id": "AL-9", "hash": SHA, "src_ip": "1.2.3.4"}])
        grp = next(o for o in objs if o["type"] == "grouping")
        ind_ids = [o["id"] for o in objs if o["type"] == "indicator"]
        assert grp["object_refs"] == ind_ids
        assert grp["context"] == "suspicious-activity"
        assert grp["name"] == "Lab incident AL-9"
        assert grp["created_by_ref"] == objs[0]["id"]
        assert grp["object_marking_refs"] == [objs[1]["id"]]
        assert grp["spec_version"] == STIX_SPEC_VERSION
        assert grp["id"].startswith("grouping--")
        assert "--None" not in grp["id"]
        assert grp["created"] == grp["modified"] == CREATED
        assert set(grp) == {
            "type", "spec_version", "id", "created", "modified", "name",
            "context", "object_refs", "created_by_ref", "object_marking_refs",
        }

    def test_alert_without_alert_id_fallback(self):
        objs = _patterns([{"hash": SHA}])
        grp = next(o for o in objs if o["type"] == "grouping")
        assert grp["name"].startswith("Lab incident alert-")

    def test_bundle_id_changes_with_object_count(self):
        b1 = build_bundle([{"alert_id": "A", "hash": SHA}], CREATED)
        b2 = build_bundle(
            [{"alert_id": "A", "hash": SHA},
             {"alert_id": "B", "src_ip": "1.2.3.4"}],
            CREATED,
        )
        assert b1["id"] != b2["id"]
        assert b1["id"].startswith("bundle--")


class TestIocFieldNames:
    """iter_iocs mutmut_11/12/13/41 — every literal field name in the
    tuples must reach extraction (a typo'd name silently drops the IoC)."""

    def test_sha256_field(self):
        iocs = list(iter_iocs({"alert_id": "A", "sha256": SHA}))
        assert any("SHA-256" in p for p, _ in iocs)

    def test_file_hash_field(self):
        iocs = list(iter_iocs({"alert_id": "A", "file_hash": SHA}))
        assert any("SHA-256" in p for p, _ in iocs)

    def test_md5_and_sha1_fields(self):
        iocs = list(iter_iocs({"alert_id": "A", "md5": "d41d8cd98f00b204e9800998ecf8427e"}))
        assert any("MD5" in p for p, _ in iocs)
        iocs = list(
            iter_iocs({"alert_id": "A",
                       "sha1": "da39a3ee5e6b4b0d3255bfef95601890afd80709"})
        )
        assert any("SHA-1" in p for p, _ in iocs)

    def test_hostname_domain_field(self):
        iocs = list(iter_iocs({"alert_id": "A", "hostname_domain": "c2.evil.com"}))
        assert ("[domain-name:value = 'c2.evil.com']", "domain:c2.evil.com") in iocs

    def test_c2_domain_and_c2_url_fields(self):
        iocs = list(iter_iocs({"alert_id": "A", "c2_domain": "d.evil.com", "c2_url": "https://x.evil/y"}))
        pats = [p for p, _ in iocs]
        assert "[domain-name:value = 'd.evil.com']" in pats
        assert "[url:value = 'https://x.evil/y']" in pats

    def test_every_ip_field_name(self):
        for field in ("source_ip", "src_ip", "ip", "dest_ip", "c2_ip", "ipv6"):
            val = "1.2.3.4" if field != "ipv6" else "2001:db8::1"
            iocs = list(iter_iocs({"alert_id": "A", field: val}))
            assert iocs, f"field {field} not extracted"


class TestBuildBundleRound2:
    def test_marking_definition_exact_fields(self):
        md = build_bundle([], CREATED)["objects"][1]
        assert md["type"] == "marking-definition"
        assert md["spec_version"] == STIX_SPEC_VERSION
        assert md["definition_type"] == "tlp"
        assert md["name"] == "TLP:CLEAR"
        assert md["definition"] == {"tlp": "clear"}
        assert md["created"] == CREATED

    def test_same_alert_dup_pattern_deduped(self):
        """Two fields holding the same IoC value in ONE alert produce the
        same indicator SID — emitted once via seen_ids, killing the
        membership-check flip."""
        bundle = build_bundle(
            [{"alert_id": "A1", "hash": SHA, "sha256": SHA}], CREATED
        )
        indicators = [o for o in bundle["objects"] if o["type"] == "indicator"]
        groupings = [o for o in bundle["objects"] if o["type"] == "grouping"]
        assert len(indicators) == 1
        assert len(groupings) == 1
        assert indicators[0]["id"] in groupings[0]["object_refs"]

    def test_grouping_exact_fields(self):
        grp = [o for o in build_bundle([{"alert_id": "G1", "hash": SHA}],
               CREATED)["objects"] if o["type"] == "grouping"][0]
        assert grp["context"] == "suspicious-activity"
        assert grp["name"] == "Lab incident G1"
        assert grp["created_by_ref"].startswith("identity--")
        assert grp["object_marking_refs"] == [
            [o for o in build_bundle([], CREATED)["objects"]
             if o["type"] == "marking-definition"][0]["id"]
        ]

    def test_indicator_confidence_and_marking(self):
        ind = [o for o in build_bundle([{"alert_id": "I", "hash": SHA}],
               CREATED)["objects"] if o["type"] == "indicator"][0]
        assert ind["confidence"] == 80
        assert ind["pattern_type"] == "stix"
        assert len(ind["object_marking_refs"]) == 1
        assert ind["valid_from"] == CREATED

    def test_bundle_envelope_and_alert_without_iocs(self):
        """Alert with no IoCs produces no grouping; bundle envelope
        embeds the object count."""
        bundle = build_bundle(
            [{"alert_id": "NOIOC", "severity": "low"},
             {"alert_id": "A", "hash": SHA}],
            CREATED,
        )
        assert bundle["type"] == "bundle"
        assert bundle["id"].startswith("bundle--")
        # Different corpora → different bundle SIDs (the object count
        # feeds the deterministic UUID).
        assert bundle["id"] != build_bundle([], CREATED)["id"]
        groupings = [o for o in bundle["objects"] if o["type"] == "grouping"]
        assert len(groupings) == 1
        assert groupings[0]["name"] == "Lab incident A"

    def test_non_dict_alert_skipped(self):
        bundle = build_bundle(["junk", {"alert_id": "A", "hash": SHA}], CREATED)
        types = [o["type"] for o in bundle["objects"]]
        assert types.count("indicator") == 1
        assert "grouping" in types


class TestIterPaths:
    """_iter_paths — file_path/dropped_path → file:name + directory:path."""

    def test_windows_path_emits_name_and_dir(self):
        from soar_lab.domain.services.stix_export import _iter_paths

        out = list(_iter_paths({"file_path": r"C:\Users\victim\enc.exe"}))
        assert ("[file:name = 'enc.exe']", "file:enc.exe") in out
        assert ("[directory:path = 'C:\\\\Users\\\\victim']", "dir:C:\\Users\\victim") in out

    def test_posix_path_and_dropped_field(self):
        from soar_lab.domain.services.stix_export import _iter_paths

        out = list(_iter_paths({"dropped_path": "/tmp/x/payload.bin"}))
        assert ("[file:name = 'payload.bin']", "file:payload.bin") in out
        assert ("[directory:path = '/tmp/x']", "dir:/tmp/x") in out

    def test_bare_filename_no_directory(self):
        from soar_lab.domain.services.stix_export import _iter_paths

        out = list(_iter_paths({"file_path": "enc.exe"}))
        assert out == [("[file:name = 'enc.exe']", "file:enc.exe")]

    def test_trailing_slash_empty_name_skipped(self):
        from soar_lab.domain.services.stix_export import _iter_paths

        assert list(_iter_paths({"file_path": "dir/sub/"})) == []

    def test_blank_and_nonstring_skipped(self):
        from soar_lab.domain.services.stix_export import _iter_paths

        assert list(_iter_paths({"file_path": "   "})) == []
        assert list(_iter_paths({"file_path": 123})) == []
        assert list(_iter_paths({})) == []

    def test_dir_label_truncated_to_40(self):
        from soar_lab.domain.services.stix_export import _iter_paths

        long_dir = "/" + "d" * 60 + "/f.exe"
        out = list(_iter_paths({"file_path": long_dir}))
        assert ("[file:name = 'f.exe']", "file:f.exe") in out
        assert ("[directory:path = '/" + "d" * 60 + "']", "dir:/" + "d" * 39) in out


class TestIterEmitters:
    """Direct coverage of the per-category emitters."""

    def test_hashes_each_field_and_algo(self):
        from soar_lab.domain.services.stix_export import _iter_hashes

        sha256 = "A" * 64
        sha1 = "b" * 40
        md5 = "c" * 32
        out = list(
            _iter_hashes(
                {
                    "sha256": sha256, "sha1": sha1, "md5": md5,
                    "file_hash": sha256, "hash": md5,
                }
            )
        )
        pats = [p for p, _ in out]
        assert f"[file:hashes.'SHA-256' = '{sha256.lower()}']" in pats
        assert f"[file:hashes.'SHA-1' = '{sha1}']" in pats
        assert f"[file:hashes.'MD5' = '{md5}']" in pats
        labels = [lb for _, lb in out]
        assert f"sha-256:{sha256[:12]}" in labels
        assert f"sha-1:{sha1[:12]}" in labels
        assert f"md5:{md5[:12]}" in labels

    def test_hashes_rejects_nonhex_and_bad_len(self):
        from soar_lab.domain.services.stix_export import _iter_hashes

        assert list(_iter_hashes({"sha256": "z" * 64})) == []
        assert list(_iter_hashes({"sha256": "a" * 63})) == []
        assert list(_iter_hashes({"sha256": 5})) == []

    def test_ips_scalar_and_list_fields(self):
        from soar_lab.domain.services.stix_export import _iter_ips

        out = list(
            _iter_ips({"src_ip": "1.2.3.4", "c2_ips": ["5.6.7.8", 9, "bad"], "ip": "10.0.0.1"})
        )
        pats = [p for p, _ in out]
        assert "[ipv4-addr:value = '1.2.3.4']" in pats
        assert "[ipv4-addr:value = '5.6.7.8']" in pats
        assert "[ipv4-addr:value = '10.0.0.1']" in pats
        assert len(out) == 3

    def test_ips_invalid_skipped(self):
        from soar_lab.domain.services.stix_export import _iter_ips

        assert list(_iter_ips({"src_ip": "999.1.1.1"})) == []

    def test_domains_fields_and_regex(self):
        from soar_lab.domain.services.stix_export import _iter_domains

        out = list(_iter_domains({"domain": "C2.ExAmple.com", "hostname_domain": "x.y.io"}))
        pats = [p for p, _ in out]
        assert "[domain-name:value = 'c2.example.com']" in pats
        assert "[domain-name:value = 'x.y.io']" in pats
        assert ("[domain-name:value = 'c2.example.com']", "domain:C2.ExAmple.com") in out
        assert list(_iter_domains({"domain": "not a domain"})) == []

    def test_urls_scheme_required_and_truncation(self):
        from soar_lab.domain.services.stix_export import _iter_urls

        out = list(_iter_urls({"url": "https://" + "a" * 60}))
        assert ("[url:value = 'https://" + "a" * 60 + "']", "url:https://" + "a" * 32) in out
        assert list(_iter_urls({"url": "no-scheme"})) == []
        assert list(_iter_urls({"c2_url": "https://x.io" })) == [
            ("[url:value = 'https://x.io']", "url:https://x.io")
        ]
