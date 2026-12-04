#!/usr/bin/env python3
"""Unit tests for integrations: CortexClient, TheHiveClient, ShuffleClient.

All HTTP calls are mocked via requests_mock / patch so no external
services needed.
"""


import pytest

from soar_lab.common.exceptions import IntegrationError
from soar_lab.infrastructure.integrations.cortex.client import CortexClient
from soar_lab.infrastructure.integrations.shuffle.client import ShuffleClient
from soar_lab.infrastructure.integrations.thehive.client import TheHiveClient

__all__ = [
    "TestCortexClientInit",
    "TestCortexClientListAnalyzers",
    "TestCortexClientRunAnalyzer",
    "TestCortexClientGetJob",
    "TestCortexClientHealthCheck",
    "TestTheHiveClientInit",
    "TestTheHiveClientCreateAlert",
    "TestTheHiveClientCreateCase",
    "TestTheHiveClientGetCase",
    "TestTheHiveClientAddObservable",
    "TestTheHiveClientListCases",
    "TestTheHiveClientHealthCheck",
    "TestShuffleClientInit",
    "TestShuffleClientSendWebhook",
    "TestShuffleClientListWorkflows",
    "TestShuffleClientGetWorkflow",
    "TestShuffleClientHealthCheck",
]

# ---------------------------------------------------------------------------
# ===========================================================================
# CortexClient
# ===========================================================================


class TestCortexClientInit:
    def test_init_defaults(self):
        # Non-localhost URLs pass through unchanged — only localhost:*
        # is rewritten to Docker service names (see _DOCKER_HOST_MAP).
        client = CortexClient(base_url="https://cortex:9443", api_key="cortexkey")
        assert client.base_url == "https://cortex:9443"

    def test_init_explicit_url_and_key(self):
        client = CortexClient(base_url="https://cortex:9443", api_key="mykey")
        assert client.base_url == "https://cortex:9443"

    def test_init_strips_trailing_slash(self):
        client = CortexClient(base_url="https://cortex:9443/", api_key="k")
        assert not client.base_url.endswith("/")


class TestCortexClientListAnalyzers:
    def test_list_analyzers_success(self, requests_mock):
        analyzers = [{"id": "a1", "name": "Abuse_Finder"}]
        requests_mock.post("https://cortex:9443/api/analyzer/_search", json=analyzers)
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        result = client.list_analyzers()
        assert result == analyzers

    def test_list_analyzers_non_list_response(self, requests_mock):
        requests_mock.post("https://cortex:9443/api/analyzer/_search", json={"error": "oops"})
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        result = client.list_analyzers()
        assert result == []

    def test_list_analyzers_http_error(self, requests_mock):
        requests_mock.post("https://cortex:9443/api/analyzer/_search", status_code=500)
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        with pytest.raises(IntegrationError):
            client.list_analyzers()


class TestCortexClientRunAnalyzer:
    def test_run_analyzer_success(self, requests_mock):
        job = {"id": "job-1", "status": "Waiting"}
        requests_mock.post("https://cortex:9443/api/analyzer/_search", json=[])
        requests_mock.post("https://cortex:9443/api/analyzer/Abuse_Finder_3_0/run", json=job)
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        result = client.run_analyzer("Abuse_Finder_3_0", "ip", "1.2.3.4")
        assert result == job

    def test_run_analyzer_resolves_name_to_internal_id(self, requests_mock):
        analyzers = [
            {
                "_id": "e646ef883f7e1a6877f73b0bb8027f9f",
                "name": "FileInfo_8_0",
                "workerDefinitionId": "FileInfo_8_0",
            }
        ]
        job = {"id": "job-9", "status": "Waiting"}
        requests_mock.post("https://cortex:9443/api/analyzer/_search", json=analyzers)
        requests_mock.post(
            "https://cortex:9443/api/analyzer/e646ef883f7e1a6877f73b0bb8027f9f/run", json=job
        )
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        result = client.run_analyzer("FileInfo_8_0", "hash", "abc123")
        assert result == job

    def test_run_analyzer_sends_correct_payload(self, requests_mock):
        requests_mock.post("https://cortex:9443/api/analyzer/_search", json=[])
        requests_mock.post("https://cortex:9443/api/analyzer/Abuse_Finder_3_0/run", json={})
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        client.run_analyzer("Abuse_Finder_3_0", "domain", "evil.com")
        sent = requests_mock.last_request.json()
        assert sent["dataType"] == "domain"
        assert sent["data"] == "evil.com"

    def test_run_analyzer_http_error(self, requests_mock):
        requests_mock.post("https://cortex:9443/api/analyzer/_search", json=[])
        requests_mock.post("https://cortex:9443/api/analyzer/X/run", status_code=400)
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        with pytest.raises(IntegrationError):
            client.run_analyzer("X", "ip", "1.2.3.4")


class TestCortexClientGetJob:
    def test_get_job_success(self, requests_mock):
        job = {"id": "job-1", "status": "Success"}
        requests_mock.get("https://cortex:9443/api/job/job-1", json=job)
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        assert client.get_job("job-1") == job

    def test_get_job_report_success(self, requests_mock):
        report = {"id": "job-1", "report": {"summary": {}}}
        requests_mock.get("https://cortex:9443/api/job/job-1/report", json=report)
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        assert client.get_job_report("job-1") == report


class TestCortexClientHealthCheck:
    def test_health_check_true(self, requests_mock):
        # GET / returns HTML (JSON parse fails) — the check must use the
        # JSON versions endpoint /api/status, never the HTML root page.
        requests_mock.get("https://cortex:9443/api/status", json={"versions": {}})
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        assert client.health_check() is True

    def test_health_check_false_on_html_root(self, requests_mock):
        # Regression: an HTML 200 from the status path would also break JSON
        # parsing — the check must degrade to False, not crash.
        requests_mock.get("https://cortex:9443/api/status", text="<html></html>")
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        assert client.health_check() is False

    def test_health_check_false_on_exception(self, requests_mock):
        requests_mock.get("https://cortex:9443/api/status", exc=ConnectionError("refused"))
        client = CortexClient(base_url="https://cortex:9443", api_key="k")
        assert client.health_check() is False


# ===========================================================================
# TheHiveClient
# ===========================================================================


class TestTheHiveClientInit:
    def test_init_defaults(self):
        client = TheHiveClient(base_url="http://hive:9000", api_key="hivekey")
        assert "9000" in client.base_url or "localhost" in client.base_url

    def test_init_explicit(self):
        client = TheHiveClient(base_url="http://hive:9000", api_key="hivekey")
        assert client.base_url == "http://hive:9000"


class TestTheHiveClientCreateAlert:
    def test_create_alert_success(self, requests_mock):
        alert_resp = {"id": "alert-1", "status": "New"}
        requests_mock.post("http://hive:9000/api/v1/alert", json=alert_resp)
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        result = client.create_alert({"title": "Ransomware detected", "severity": 2})
        assert result == alert_resp

    def test_create_alert_sends_payload(self, requests_mock):
        requests_mock.post("http://hive:9000/api/v1/alert", json={})
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        client.create_alert({"title": "Test", "severity": 3})
        sent = requests_mock.last_request.json()
        assert sent["title"] == "Test"
        assert sent["severity"] == 3

    def test_create_alert_http_error(self, requests_mock):
        requests_mock.post("http://hive:9000/api/v1/alert", status_code=401)
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        with pytest.raises(IntegrationError):
            client.create_alert({"title": "X"})


class TestTheHiveClientCreateCase:
    def test_create_case_success(self, requests_mock):
        case_resp = {"id": "case-1", "title": "SOAR Case"}
        requests_mock.post("http://hive:9000/api/v1/case", json=case_resp)
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        result = client.create_case({"title": "SOAR Case", "severity": 2})
        assert result == case_resp

    def test_create_case_http_error(self, requests_mock):
        requests_mock.post("http://hive:9000/api/v1/case", status_code=500)
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        with pytest.raises(IntegrationError):
            client.create_case({"title": "X"})


class TestTheHiveClientGetCase:
    def test_get_case_success(self, requests_mock):
        case = {"id": "case-1", "title": "My Case"}
        requests_mock.get("http://hive:9000/api/v1/case/case-1", json=case)
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        assert client.get_case("case-1") == case

    def test_get_case_not_found(self, requests_mock):
        requests_mock.get("http://hive:9000/api/v1/case/missing", status_code=404)
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        with pytest.raises(IntegrationError):
            client.get_case("missing")


class TestTheHiveClientAddObservable:
    def test_add_observable_success(self, requests_mock):
        obs_resp = {"id": "obs-1"}
        requests_mock.post("http://hive:9000/api/v1/case/case-1/observable", json=obs_resp)
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        result = client.add_observable("case-1", {"dataType": "ip", "data": "1.2.3.4"})
        assert result == obs_resp

    def test_add_observable_http_error(self, requests_mock):
        requests_mock.post("http://hive:9000/api/v1/case/case-1/observable", status_code=422)
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        with pytest.raises(IntegrationError):
            client.add_observable("case-1", {"dataType": "ip", "data": "1.2.3.4"})


class TestTheHiveClientListCases:
    def test_list_cases_success(self, requests_mock):
        cases = [{"id": "case-1"}, {"id": "case-2"}]
        requests_mock.post("http://hive:9000/api/v1/query", json=cases)
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        result = client.list_cases()
        assert result == cases

    def test_list_cases_non_list(self, requests_mock):
        requests_mock.post("http://hive:9000/api/v1/query", json={"error": "bad"})
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        assert client.list_cases() == []


class TestTheHiveClientHealthCheck:
    def test_health_check_true(self, requests_mock):
        requests_mock.get("http://hive:9000/api/v1/status/public", json={"status": "ok"})
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        assert client.health_check() is True

    def test_health_check_false(self, requests_mock):
        requests_mock.get("http://hive:9000/api/v1/status/public", exc=ConnectionError("down"))
        client = TheHiveClient(base_url="http://hive:9000", api_key="k")
        assert client.health_check() is False


# ===========================================================================
# ShuffleClient
# ===========================================================================


class TestShuffleClientInit:
    def test_init_defaults(self):
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="shufflekey")
        assert "5001" in client.base_url or "localhost" in client.base_url

    def test_init_explicit(self):
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="shufflekey")
        assert client.base_url == "http://shuffle:5001"


class TestShuffleClientSendWebhook:
    def test_send_webhook_success(self, requests_mock):
        wh_resp = {"id": "exec-1", "status": "EXECUTING"}
        requests_mock.post("http://shuffle:5001/api/v1/hooks/wh-abc", json=wh_resp)
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="k")
        result = client.send_webhook("wh-abc", {"alert": "ransomware"}, token="test-token")
        assert result == wh_resp

    def test_send_webhook_with_explicit_token(self, requests_mock):
        requests_mock.post("http://shuffle:5001/api/v1/hooks/wh-abc", json={})
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="k")
        client.send_webhook("wh-abc", {"x": 1}, token="override-token")
        assert "override-token" in requests_mock.last_request.headers.get("Authorization", "")

    def test_send_webhook_http_error(self, requests_mock):
        requests_mock.post("http://shuffle:5001/api/v1/hooks/wh-abc", status_code=403)
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="k")
        with pytest.raises(IntegrationError):
            client.send_webhook("wh-abc", {"x": 1})


class TestShuffleClientListWorkflows:
    def test_list_workflows_success(self, requests_mock):
        wfs = [{"id": "wf-1", "name": "SOAR Workflow"}]
        requests_mock.get("http://shuffle:5001/api/v1/workflows", json=wfs)
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="k")
        assert client.list_workflows() == wfs

    def test_list_workflows_non_list(self, requests_mock):
        requests_mock.get("http://shuffle:5001/api/v1/workflows", json={"error": "x"})
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="k")
        assert client.list_workflows() == []

    def test_list_workflows_http_error(self, requests_mock):
        requests_mock.get("http://shuffle:5001/api/v1/workflows", status_code=500)
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="k")
        with pytest.raises(IntegrationError):
            client.list_workflows()


class TestShuffleClientGetWorkflow:
    def test_get_workflow_success(self, requests_mock):
        wf = {"id": "wf-1", "name": "My Flow"}
        requests_mock.get("http://shuffle:5001/api/v1/workflows/wf-1", json=wf)
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="k")
        assert client.get_workflow("wf-1") == wf

    def test_get_workflow_not_found(self, requests_mock):
        requests_mock.get("http://shuffle:5001/api/v1/workflows/missing", status_code=404)
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="k")
        with pytest.raises(IntegrationError):
            client.get_workflow("missing")


class TestShuffleClientHealthCheck:
    def test_health_check_true(self, requests_mock):
        requests_mock.get("http://shuffle:5001/api/v1/health", json={"status": "ok"})
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="k")
        assert client.health_check() is True

    def test_health_check_false(self, requests_mock):
        requests_mock.get("http://shuffle:5001/api/v1/health", exc=ConnectionError("down"))
        client = ShuffleClient(base_url="http://shuffle:5001", api_key="k")
        assert client.health_check() is False
