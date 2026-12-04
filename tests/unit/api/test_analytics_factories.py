#!/usr/bin/env python3
"""Tests for the analytics use-case factories.

HEX-A2/HEX-C1: the factories live in ``soar_lab.bootstrap.factories`` —
``_build_aggregated_kpis`` / ``_build_node_timings`` wire real adapters
(config provider → ES client / NodeTimingExtractor). Constructors must
be side-effect-free (no network) so the factory is callable in unit
tests — that property is part of the composition contract (ARC-001).
"""

from unittest.mock import Mock, patch

import soar_lab.bootstrap.factories as fac
from soar_lab.application.use_cases.aggregated_kpis import AggregatedKpisUseCase
from soar_lab.application.use_cases.node_timings import NodeTimingsUseCase


class TestAggregatedKpisFactory:
    def test_factory_builds_use_case_with_wired_deps(self):
        cp = Mock()
        cp.get.side_effect = lambda k, d=None: {"elasticsearch_url": "http://es:9200"}.get(k, d)
        with patch.object(fac, "ElasticsearchClient", Mock()):
            use_case = fac._build_aggregated_kpis(cp)
        assert isinstance(use_case, AggregatedKpisUseCase)


class TestNodeTimingsFactory:
    def test_factory_injects_http_post_adapter(self):
        extractor_holder = {}

        class SpyExtractor(fac.NodeTimingExtractor):
            def __init__(self, **kw):
                extractor_holder.update(kw)
                super().__init__(**kw)

        cp = Mock()
        cp.get.side_effect = lambda k, d=None: {
            "elasticsearch_url": "http://es:9200",
            "SHUFFLE_OPENSEARCH_URL": "http://os:9200",
        }.get(k, d)
        with (
            patch.object(fac, "ElasticsearchClient", Mock()),
            patch.object(fac, "NodeTimingExtractor", SpyExtractor),
        ):
            use_case = fac._build_node_timings(cp)

        assert isinstance(use_case, NodeTimingsUseCase)
        # ARC-001: the composition root wires a callable for HTTP POST —
        # the application layer never imports requests itself.
        assert callable(extractor_holder.get("http_post"))
