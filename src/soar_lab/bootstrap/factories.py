"""Request-scoped use-case factories (HEX-A2/HEX-C1).

These were originally inline in ``routes_analytics`` — moved here so
the interface ring never imports concrete adapters. Kept lazy: a fresh
client per call preserves the historical failure semantics (503 on
request, not boot failure when a backend is down).
"""

from __future__ import annotations

from typing import Any

import requests

from soar_lab.application.use_cases.aggregated_kpis import AggregatedKpisUseCase
from soar_lab.application.use_cases.node_timings import NodeTimingsUseCase
from soar_lab.common.constants import DEFAULT_OPENSEARCH_URL
from soar_lab.domain.services.kpi_analyzer import KPIAnalyzer
from soar_lab.domain.statistical_calculator import StatisticalCalculator
from soar_lab.infrastructure.integrations.elasticsearch.client import (
    ElasticsearchClient,
)
from soar_lab.infrastructure.monitoring.node_timing_extractor import NodeTimingExtractor


def _build_aggregated_kpis(config_provider: Any) -> AggregatedKpisUseCase:
    """Request-scoped use-case factory (HEX-A2 — was routes_analytics).

    Kept lazy: a fresh ES client per call preserves the historical
    failure semantics (503 on request, not boot failure when ES is down).
    """
    es = ElasticsearchClient(
        base_url=config_provider.get("elasticsearch_url"),
        config_provider=config_provider,
    )
    statistical_calculator = StatisticalCalculator()
    kpi_analyzer = KPIAnalyzer(statistical_calculator)
    return AggregatedKpisUseCase(
        es_client=es,
        kpi_analyzer=kpi_analyzer,
        statistical_calculator=statistical_calculator,
    )


def _build_node_timings(config_provider: Any) -> NodeTimingsUseCase:
    """Request-scoped use-case factory (HEX-A2 — was routes_analytics)."""
    extractor = NodeTimingExtractor(
        opensearch_url=config_provider.get(
            "SHUFFLE_OPENSEARCH_URL",
            config_provider.get("OPENSEARCH_URL", DEFAULT_OPENSEARCH_URL),
        ),
        opensearch_user=config_provider.get(
            "SHUFFLE_OPENSEARCH_USERNAME",
            config_provider.get("OPENSEARCH_USERNAME", "admin"),
        ),
        opensearch_pass=config_provider.get(
            "SHUFFLE_OPENSEARCH_PASSWORD",
            config_provider.get("OPENSEARCH_PASSWORD", ""),
        ),
        elasticsearch_url=config_provider.get("elasticsearch_url"),
        elasticsearch_user=config_provider.get("elasticsearch_user", "elastic"),
        elasticsearch_pass=config_provider.get("elasticsearch_password", ""),
        http_post=requests.post,
    )
    es = ElasticsearchClient(
        base_url=config_provider.get("elasticsearch_url"),
        config_provider=config_provider,
    )
    return NodeTimingsUseCase(es_client=es, node_timing_extractor=extractor)


