#!/usr/bin/env python3
"""Extract per-node timing metrics from Shuffle workflow executions.

Driven adapter (HEX-D1): queries OpenSearch (where Shuffle stores
workflow execution results with per-node started_at/completed_at
timestamps) and indexes the structured timing breakdown into
Elasticsearch soar-metrics.

The timing-extraction rules themselves (ms→s conversion, corrupt-clock
rejection, duplicate-label accumulation, parallel grouping) are domain
logic — they live in ``soar_lab.domain.services.node_timings``.

The resulting data is used to:
  1. Index per-node durations into soar-metrics for dashboards.
  2. Identify bottlenecks for workflow optimization.
  3. Provide data for the TFM's performance analysis tables.
"""

from __future__ import annotations

import base64
import json
from datetime import UTC, datetime
from typing import Any

from soar_lab.common.constants import (
    AUTH_BASIC_PREFIX,
    CONTENT_TYPE_JSON,
    DEFAULT_ELASTICSEARCH_URL,
    DEFAULT_NODE_TIMING_TIMEOUT,
    DEFAULT_OPENSEARCH_URL,
    HEADER_AUTHORIZATION,
    HEADER_CONTENT_TYPE,
    METRICS_INDEX,
    SHUFFLE_EXECUTION_INDEX,
)
from soar_lab.common.opensearch import id_terms_filter
from soar_lab.config.logging import get_logger
from soar_lab.domain.services.node_timings import compute_node_timings

logger = get_logger(__name__)

__all__ = ["NodeTimingExtractor"]


class NodeTimingExtractor:
    """Extract per-node timing data from Shuffle/OpenSearch executions."""

    def __init__(
        self,
        opensearch_url: str = DEFAULT_OPENSEARCH_URL,
        opensearch_user: str = "admin",
        opensearch_pass: str | None = None,
        elasticsearch_url: str = DEFAULT_ELASTICSEARCH_URL,
        elasticsearch_user: str = "elastic",
        elasticsearch_pass: str | None = None,
        metrics_index: str = METRICS_INDEX,
        http_post=None,
    ) -> None:
        """Initialize the extractor with OpenSearch and Elasticsearch.

        credentials.

        Args:
            opensearch_url: OpenSearch base URL (e.g. ``https://opensearch:9200``).
            opensearch_user: OpenSearch username (default ``admin``).
            opensearch_pass: OpenSearch password (None to skip auth).
            elasticsearch_url: Elasticsearch base URL for indexing metrics.
            elasticsearch_user: Elasticsearch username (default ``elastic``).
            elasticsearch_pass: Elasticsearch password (None to skip auth).
            metrics_index: Target ES index for node-timing documents.
            http_post: Injected HTTP POST callable — the composition root
                passes ``requests.post``; kept injectable so tests never
                hit the network.
        """
        self.os_url = opensearch_url.rstrip("/")
        self.os_auth = (
            base64.b64encode(f"{opensearch_user}:{opensearch_pass}".encode()).decode()
            if opensearch_pass
            else ""
        )
        self.es_url = elasticsearch_url.rstrip("/")
        self.es_auth = (
            base64.b64encode(f"{elasticsearch_user}:{elasticsearch_pass}".encode()).decode()
            if elasticsearch_pass
            else ""
        )
        self.metrics_index = metrics_index
        self._http_post = http_post

    def _post(self, *args, **kwargs):
        """HTTP POST via the injected adapter (ARC-001)."""
        if self._http_post is None:
            raise RuntimeError(
                "http_post adapter not injected — wire requests.post at the composition root"
            )
        return self._http_post(*args, **kwargs)

    def _os_headers(self) -> dict[str, str]:
        """Build HTTP headers for OpenSearch requests with optional auth."""
        h = {HEADER_CONTENT_TYPE: CONTENT_TYPE_JSON}
        if self.os_auth:
            h[HEADER_AUTHORIZATION] = f"{AUTH_BASIC_PREFIX} {self.os_auth}"
        return h

    def _es_headers(self) -> dict[str, str]:
        """Build HTTP headers for Elasticsearch requests with optional auth."""
        h = {HEADER_CONTENT_TYPE: CONTENT_TYPE_JSON}
        if self.es_auth:
            h[HEADER_AUTHORIZATION] = f"{AUTH_BASIC_PREFIX} {self.es_auth}"
        return h

    def fetch_execution(self, execution_id: str) -> dict[str, Any] | None:
        """Fetch a single workflow execution from OpenSearch by execution_id.

        Args:
            execution_id: Shuffle execution identifier to query.

        Returns:
            dict: Execution document from OpenSearch, or None if not found.
        """
        body = json.dumps(
            {
                "size": 1,
                "query": id_terms_filter("execution_id", [execution_id]),
                "_source": True,
            }
        ).encode()
        try:
            r = self._post(
                f"{self.os_url}/{SHUFFLE_EXECUTION_INDEX}/_search",
                data=body,
                headers=self._os_headers(),
                timeout=DEFAULT_NODE_TIMING_TIMEOUT,
            )
            r.raise_for_status()
            data = r.json()
            hits = data.get("hits", {}).get("hits", [])
            if hits:
                return dict(hits[0]["_source"])
        except Exception as e:
            logger.warning("Failed to fetch execution %s: %s", execution_id, e)
        return None

    def extract_timings(self, execution: dict[str, Any]) -> dict[str, Any]:
        """Extract per-node timings from a workflow execution document.

        Delegates to ``domain.services.node_timings.compute_node_timings``
        — kept as a method so existing callers/tests are unchanged.
        """
        return compute_node_timings(execution)

    def index_timings(self, timings: dict[str, Any], alert_id: str = "") -> bool:
        """Index per-node timing data into soar-metrics index.

        Args:
            timings: Timings dict from ``extract_timings``.
            alert_id: Optional alert ID to associate with the document.

        Returns:
            bool: True if the document was indexed successfully.
        """
        doc = {
            "alert_id": alert_id or timings.get("execution_id", ""),
            "metric_type": "node_timings",
            "@timestamp": datetime.now(UTC).isoformat(),
            "timestamp": datetime.now(UTC).isoformat(),
            "source": "node-timing-extractor",
        } | timings
        body = json.dumps(doc).encode()
        try:
            r = self._post(
                f"{self.es_url}/{self.metrics_index}/_doc",
                data=body,
                headers=self._es_headers(),
                timeout=DEFAULT_NODE_TIMING_TIMEOUT,
            )
            r.raise_for_status()
            logger.info("Indexed node timings for %s", alert_id)
            return True
        except Exception as e:
            logger.warning("Failed to index node timings: %s", e)
            return False

    def process_execution(self, execution_id: str, alert_id: str = "") -> dict[str, Any] | None:
        """Fetch an execution, extract timings, and index them.

        Args:
            execution_id: Shuffle execution identifier to process.
            alert_id: Optional alert ID to associate with the timings.

        Returns:
            dict: Extracted timings if the execution was found, None otherwise.
        """
        execution = self.fetch_execution(execution_id)
        if not execution:
            return None
        timings = self.extract_timings(execution)
        self.index_timings(timings, alert_id)
        return timings
