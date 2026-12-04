---
id: ADR-0005
title: "ADR-0005: Verificación TLS ON por defecto"
description: "`verify=False` estaba hardcodeado en el alert sender y como dict inline"
type: explanation
subtype: adr
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: high
language: es
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-05-31
review_cycle_days: 180
related: [ADR-0000, ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0006, ADR-0007, ADR-0008]
tags: [explanation, adr]
---

# ADR-0005: Verificación TLS ON por defecto

## Índice

- [Contexto](#contexto)
- [Decisión](#decisión)
- [Consecuencias](#consecuencias)

## Contexto

`verify=False` estaba hardcodeado en el alert sender y como dict inline
en el composition root — un comportamiento inseguro por defecto, invisible
para el operador.

## Decisión

Cero `False` hardcodeado en producción: cada integración lee
`<SERVICIO>_VERIFY_TLS` (`AIOHTTP`, `THEHIVE`, `CORTEX`, `SHUFFLE`,
`ALERT_SENDER`, `MISP`, `GRAFANA`, `ELASTICSEARCH`), default `true`.
Desactivar exige una env var explícita y emite un warning en logs. Las
URLs `http://` internas del lab no se ven afectadas (no hay TLS que
verificar); solo aplica a `https://`.

## Consecuencias

- Postura segura por omisión; el lab sigue funcionando sobre HTTP interno.
- Si un endpoint futuro usa HTTPS autofirmado, requiere la env var
  explícita — el apagado queda auditado en config, no escondido en código.