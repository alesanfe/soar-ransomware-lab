---
id: ADR-0017
title: "ADR-0017: Persistent asynchronous Test Job Engine"
description: "ADR aceptado: motor de Test Jobs persistente y asíncrono que sustituye la ejecución síncrona de pytest en POST /tests/run."
type: explanation
subtype: adr
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: high
language: en
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-05-31
review_cycle_days: 180
related: [ADR-0000, ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005, ADR-0006, ADR-0007]
tags: [explanation, adr]
---

# ADR-0017: Persistent asynchronous Test Job Engine

## Índice

- [Status](#status)
- [Context](#context)
- [Decision](#decision)
- [Consequences](#consequences)

## Status
Accepted (implemented, verified live)

## Context
`POST /tests/run` executed pytest **synchronously** inside the HTTP
request. The web-management nginx proxy times out at 60s, so 5 of 8
suites could never return a result — pytest kept running orphaned while
the UI showed 504. That is an architectural antipattern, not a bug.

## Decision
- `TestJob` entity + formal state machine
  (QUEUED→STARTING→RUNNING→FINISHING→COMPLETED/FAILED/CANCELLED/TIMEOUT/
  INTERRUPTED), forward-only transitions.
- asyncio queue + `MAX_CONCURRENT_TEST_JOBS` concurrency cap.
- Redis persistence (`soar:testjobs:*`, cap 1000, TTL 7d): jobs survive
  API restarts; on boot, non-terminal jobs are restored as INTERRUPTED.
- Bounded ring-buffer output, incremental progress parsed from pytest
  verbose lines, per-job `--junitxml` artifact under the mounted reports
  path, cancellation via proc.terminate, retry with `retried_from`
  linkage, rerun-failed via junit nodeid harvesting.
- Reads (list/status/output/trends/export) are any-authenticated-role;
  writes (enqueue/cancel/retry/rerun) are operator+ per RBAC matrix.

## Consequences
- Synchronous `/tests/run` is retired for the UI; no request ever holds
  pytest open again.
- Interrupted runs are distinguishable from failures (auditable).
- Trade-off: job progress is poll-based (5s UI poll), not pushed — WS
  push was rejected as over-engineering for bounded suites.