---
id: ADR-0004
title: "ADR-0004: Rate limiter con backend intercambiable"
description: "La ventana deslizante vivía en memoria del proceso: N réplicas ⇒ N×"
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
related: [ADR-0000, ADR-0001, ADR-0002, ADR-0003, ADR-0005, ADR-0006, ADR-0007, ADR-0008]
tags: [explanation, adr]
---

# ADR-0004: Rate limiter con backend intercambiable

## Índice

- [Contexto](#contexto)
- [Decisión](#decisión)
- [Consecuencias](#consecuencias)

## Contexto

La ventana deslizante vivía en memoria del proceso: N réplicas ⇒ N×
presupuesto efectivo. Además `X-Forwarded-For` de cualquier peer creaba
buckets (bypass total) y `X-RateLimit-Reset` mentía (`now+60`).

## Decisión

Contrato común `record(key, now, window_s) -> (count, oldest_epoch)`:

- `InMemorySlidingWindowStore` — default, por instancia.
- `RedisSlidingWindowStore` — ZSET `ratelimit:<client>` con
  `ZREMRANGEBYSCORE`+`ZADD`(member único `epoch:uuid`)+`ZCARD`+`ZRANGE`
  +`EXPIRE` en un pipeline: ventana compartida entre réplicas.
- Selección: `RATE_LIMIT_BACKEND=redis` + `RATE_LIMIT_REDIS_URL`/`REDIS_URL`.
- XFF solo se honra desde `RATE_LIMIT_TRUSTED_PROXIES` (CIDRs, default
  vacío = fail-closed), resolución right-to-left; identidad = Bearer-token
  fingerprint (sha256) o IP.
- Fail-open ante error del backend (ver ADR-0007); hits denegados SÍ
  ocupan ventana (anti-probing).

## Consecuencias

- Multi-instancia íntegro con Redis; single-node sin dependencias extra.
- Un fallo de Redis degrada la limitación, no la disponibilidad.