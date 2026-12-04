---
id: BCK-001
title: "BCK-001 — Matriz de backups y restauración"
description: "Cobertura de backup verificable del sistema. Toda afirmación de \"respaldo\" debe tener mecanismo + verificación + límite honesto — sin las tres, no es un control."
type: reference
subtype: control
audience: [reviewer, maintainer]
owner: ops-team
status: active
criticality: critical
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-03-02
review_cycle_days: 90
related: [RB-RESTORE, DOC-04-OPERATIONS, CTL-README, CHG-WEB-001, CTR-HARD-001, CTRL-MAP-001, IMG-INV-001, LOG-001]
tags: [reference, control, backup, dr, controls]
---

# BCK-001 — Matriz de backups y restauración

> Cobertura de backup verificable del sistema. Toda afirmación de
> "respaldo" debe tener mecanismo + verificación + límite honesto —
> sin las tres, no es un control.

## Índice

- [Propósito](#propósito)
- [Riesgo mitigado](#riesgo-mitigado)
- [Alcance](#alcance)
- [Matriz de cobertura](#matriz-de-cobertura)
- [Retención](#retención)
- [Verificación de restore](#verificación-de-restore)
- [Evidencias](#evidencias)
- [Verificación](#verificación)
- [Excepciones](#excepciones)
- [Límites honestos](#límites-honestos)
- [Controles relacionados](#controles-relacionados)
- [Runbooks relacionados](#runbooks-relacionados)
- [Referencias](#referencias)

## Propósito

Documentar qué estado del sistema está protegido contra pérdida, cómo
se verifica que el backup sirve, y qué NO cubre (límites honestos).

## Riesgo mitigado

Pérdida de datos y estado operacional: configs, métricas, casos TheHive,
índices de búsqueda, credenciales y evidencia de auditoría.

## Alcance

Todo el estado persistente del stack Docker: volúmenes, bind-mounts de
`runtime/`, configuraciones versionadas y bases de datos de los
servicios. El código fuente está en git (fuera del alcance de backup —
usa su propio versionado).

## Matriz de cobertura

| Sistema | Qué se respalda | Mecanismo | Verificación |
|---|---|---|---|
| api/app state | `runtime/` + configs | tar+gzip + sha256 sidecar | `POST /backup/validate` (tar -tzf + checksum, sin extraer) |
| elasticsearch/opensearch | índices soar-* | backup agent + snapshots ES | validación sidecar |
| grafana | grafana_data (dashboards/datasources) | volumen en backup agent | `make drill-obs` |
| loki/prometheus/tempo | métricas y trazas | volúmenes obs | `make drill-obs` |
| thehive/cortex/misp | datos de casos/atributos | volúmenes de servicio | restore drill parcial |
| configs del repo | `infra/docker/config/` | git (versionado) | git history |
| secretos | `.env.full` + `*_FILE` | generación reproducible `gen_secret_files.py` | `make generate-secrets` |

## Retención

`POST /backup/retention?keep=N` — count-based, borra archive+sidecar.
La política de retención se ajusta con `keep` según criticidad del
activo; la evidencia de backups se conserva en `reports/`.

## Verificación de restore

- `make drill-obs`: restore a volúmenes `*_drill` scratch, **nunca**
  contra volúmenes live — valida que el backup es restaurable sin
  riesgo.
- Checksums sha256 por archivo (sidecar `.sha256`) — corrupción
  detectable antes de restaurar.
- `/backup/validate` verifica archive+checksum SIN extraer (dry-run
  real del restore).

## Evidencias

- `runtime/backups/soar_backup_<ts>.tar.gz` + `.sha256`.
- `reports/` — salidas de drills y validaciones.
- `docs/evidence/dr/` — reportes de restore drills fechados.

## Verificación

1. `make backup` → archive + sidecar creados.
2. `POST /backup/validate` → checksum OK sin extracción.
3. `make drill-obs` → restore a scratch OK (RTO medido ~94s en última
   evidencia).
4. `ls runtime/backups/*.sha256` → sidecars presentes.

## Excepciones

- Activos efímeros (colas Redis, ejecuciones Shuffle en curso) no se
  respaldan — se regeneran.
- La PKI interna se regenera con `make certs` (determinista por CA).

## Límites honestos

- **Inmutabilidad a nivel FS requiere storage externo** (S3 Object
  Lock/WORM) — fuera del host local. Seaweedfs S3 existe en el stack
  pero sin Object Lock configurado.
- Restores contra infra completamente independiente: parcialmente
  cubierto por drill-obs (mismo host, volúmenes scratch).
- Backup ≠ HA: no hay failover automático; la recuperación es manual
  vía runbook `restore.md`.

## Controles relacionados

- `SEC-INV-001` — los secretos se regeneran, no se respaldan en claro.
- `SEC-CERT-001` — la PKI se regenera de forma determinista.
- `CTR-HARD-001` — hardening que protege los volúmenes en reposo.

## Runbooks relacionados

- `docs/runbooks/restore.md` — procedimiento de restore verificado.
- `docs/runbooks/dlq-disaster-recovery.md` — DR específico de la DLQ.
- `docs/runbooks/dlq-backlog.md` — recuperación de mensajes encolados.

## Referencias

- `infra/docker/` — backup agent y scripts de backup.
- `docs/evidence/dr/` — evidencia de drills.
- `docs/35-eval-backup-dr.md` y `docs/55-eval-backup-dr-iso-22301.md`.