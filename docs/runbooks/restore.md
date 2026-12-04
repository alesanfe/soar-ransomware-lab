---
id: RB-RESTORE
title: "Runbook — Backup → restore verificado (OP3)"
description: "`make backup` → `soar_backup_<ts>.tar.gz` + sidecar `.sha256` en"
type: how-to
subtype: runbook
audience: [operator, analyst]
owner: ops-team
status: active
criticality: critical
language: es
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-03-02
review_cycle_days: 90
related: [RB-README, RB-ANALYST-APPROVAL, RB-DLQ-BACKLOG, RB-DLQ-DISASTER-RECOVERY, RB-ELASTICSEARCH-ISSUES, RB-MISP-DEGRADED, RB-REDIS-DOWN, RB-SERVICE-TOKEN-ROTATION]
tags: [how-to, runbook, runbooks]
---

# Runbook — Backup → restore verificado (OP3)

## Índice

- [Crear](#crear)
- [Validar sin restaurar (dry-run)](#validar-sin-restaurar-dry-run)
- [Restaurar](#restaurar)
- [Retención](#retención)
- [Evidencia automática](#evidencia-automática)

## Crear

`make backup` → `soar_backup_<ts>.tar.gz` + sidecar `.sha256` en
`BACKUP_DIR` (driver `TarBackupDriver`, verificado al escribirse).

## Validar sin restaurar (dry-run)

El endpoint `validate` corre `tar -tzf` + checksum sin tocar el árbol
vivo — usar antes de cualquier restore real.

## Restaurar

`make restore` → verifica integridad (sidecar sha256 + tar listing)
**antes** de extraer: un archivo corrupto nunca clobbers live files.
Los bind-mounts read-only se saltan automáticamente.

## Retención

`BackupService.apply_retention(keep=N)` — count-based; los `.sha256`
se borran con su archivo.

## Evidencia automática

`tests/unit/application/test_backup_restore_roundtrip.py` hace el
round-trip real en tmp dirs (crear → corromper → restaurar → bytes
idénticos) y verifica que un tarball manipulado se rechaza por sha256.