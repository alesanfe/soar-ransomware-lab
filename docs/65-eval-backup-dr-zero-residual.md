---
id: DOC-65-EVAL-BACKUP-DR-ZERO-RESIDUAL
title: "65 — Evaluación: Backups/DR a residual cero (ISO 22301)"
description: "**Fecha**: 2026-11-12 · **Alcance**: eliminación completa del residual de backups documentado en evals anteriores (crash-consistent, RPO manual, sin réplica externa). **Veredicto**: residual eliminado — 4 controles nuevos en producción…"
type: explanation
subtype: evaluation
audience: [reviewer, maintainer]
owner: eval-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-INDEX, DOC-66-EVAL-PERIMETER-EGRESS-ZERO-RESIDUAL, DOC-67-EVAL-PKI-CRL-RENEWAL-ZERO-RESIDUAL, DOC-45-EVAL-RESIDUAL-HARDENING, DOC-55-EVAL-BACKUP-DR-ISO-22301, DOC-64-EVAL-RESIDUAL-HARDENING-CIS-80053, DOC-68-EVAL-CI-IDS-SIGMA-ZERO-RESIDUAL, BCK-001]
tags: [explanation, evaluation]
---

# 65 — Evaluación: Backups/DR a residual cero (ISO 22301)

> **Fecha**: 2026-11-12 · **Alcance**: eliminación completa del residual de
> backups documentado en evals anteriores (crash-consistent, RPO manual,
> sin réplica externa). **Veredicto**: residual eliminado — 4 controles
> nuevos en producción verificados en vivo.

## Índice

- [1. Resumen](#1-resumen)
- [2. Defectos corregidos](#2-defectos-corregidos)
- [3. Arquitectura resultante](#3-arquitectura-resultante)
- [4. Verificación live](#4-verificación-live)
- [5. Gates (10 nuevos en `test_backup_dr.py` → 40 total)](#5-gates-10-nuevos-en-test_backup_drpy--40-total)
- [6. Residuales](#6-residuales)

## 1. Resumen

El residual declarado en `docs/45`/`docs/64` ("backups crash-consistent,
invocación manual, sin copia fuera de línea") se elimina con un servicio
nuevo **`backup-agent`** que corre dentro del stack: ciclo programado,
quiesce real de cada almacén, cifrado idéntico al formato del drill,
réplica a un bucket S3 dedicado con identidad de alcance mínimo, y
retención dual local+remota. Tres defectos de infraestructura latentes
se descubrieron y corrigieron en el proceso (límite de volúmenes de
SeaweedFS, límite de memoria insuficiente, permisos de lectura cruzada).

## 2. Defectos corregidos

| ID | Defecto | Fix | Evidencia live |
|----|---------|-----|----------------|
| DR-ZERO-001 | Sin scheduler — el backup dependía de invocación manual (RPO = "cuando se recuerde") | Servicio `backup-agent` en `docker-compose.yml`: bucle `BACKUP_AGENT_INTERVAL` (24h), `restart: unless-stopped`, healthcheck sobre `.agent-state` | `docker inspect` → `running healthy`; ciclo completo `20261112T231631Z` |
| DR-ZERO-002 | Crash-consistent (copia de ficheros vivos) | Quiesce antes de cada ciclo: ES/OS `_flush`, redis `SAVE`, postgres `CHECKPOINT`, sqlite online `.backup` a staging, **MariaDB `FLUSH TABLES WITH READ LOCK` sostenido sobre fifo durante su tar** | log: `quiesce complete`, `mariadb: FTWRL held`→`lock released` |
| DR-ZERO-003 | Sin réplica fuera del disco local | Subida a `s3://backups/<ts>/` con `aws s3 sync` + 3 reintentos (sobrevivió a un recreate completo de s3 en vivo) | 24 objetos en `s3://backups/20261112T231631Z/` |
| DR-ZERO-004 | Identidad S3 con privilegios amplios | Identidad `backup` + política `backups-bucket-only` (`arn:aws:s3:::backups*`), mismo patrón OBS-015 que loki/tempo | PUT/GET/DELETE verificado con las credenciales scoped |
| DR-ZERO-005 | Buckets nuevos no aceptaban escrituras | `-volume.max=64` en `weed server` — el nodo s3 reportaba `free:-27` y la colección `backups` no podía crecer (`no writable volumes`) | topología `rack1: 35/64 free:29`; PUT OK |
| DR-ZERO-006 | Raft flapping bajo carga | Límite de memoria de s3 `512M→1G` — corría al 97% y el heartbeat raft se paraba (`Not current leader` ×315/90min) | `mem=76MiB/1GiB`, réplica completada tras recreate |
| DR-ZERO-007 | Lectura de volúmenes ajenos | `cap_add:[DAC_READ_SEARCH]` (capability mínimo de backup: leer cualquier fichero, sin bypass de escritura — mounts siguen `:ro`) + root acotado por `cap_drop ALL`, `no-new-privileges`, `read_only` rootfs, tmpfs `/tmp` | 23/23 volúmenes archivados, 0 errores de permiso |

## 3. Arquitectura resultante

```
backup-agent (alpine + aws-cli + clientes DB)
  │ quiesce: ES/OS _flush · redis SAVE · pg CHECKPOINT · sqlite .backup
  │          mariadb FTWRL (fifo-held) solo durante su propio tar
  │ tar.gz → openssl AES-256-CBC/PBKDF2-600k → SHA256SUMS + manifest.json
  │ → runtime/backups/agent/<ts>/   (formato idéntico a backup_*_stack.sh
  │   → el drill existente restaura estos sets sin cambios)
  │ → aws s3 sync s3://backups/<ts>/ (identidad backups-bucket-only)
  │ → prune local + remoto a BACKUP_KEEP=5
```

Postura: **sin docker.sock** (los volúmenes van montados `:ro`
directamente — a diferencia de los scripts host que lanzan helpers con
docker CLI), `cap_drop:[ALL]` + `cap_add:[DAC_READ_SEARCH]`,
`no-new-privileges`, rootfs `read_only`, `tmpfs /tmp`.

## 4. Verificación live

- Ciclo completo: **23 volúmenes → `20261112T231631Z`**, cero fallos.
- Réplica: 24 objetos remotos con retry funcionando (sobrevivió a la
  recreación del gateway a mitad de upload).
- Descifrado+SHA256 verificado con el mismo comando del drill:
  `redis_data.tar.gz.enc` → `dump.rdb` (del `SAVE` quiesced) + hash
  coincidente con `SHA256SUMS`.
- Grant `RELOAD` al usuario `misp` aplicado en vivo **y** persistido
  para despliegues nuevos vía `docker-entrypoint-initdb.d`.

## 5. Gates (10 nuevos en `test_backup_dr.py` → 40 total)

Cobertura de volúmenes `:ro` en el agente · quiesce completo · formato de
cifrado idéntico al drill · identidad S3 scoped · bucket en s3-init ·
`-volume.max` pineado · grant RELOAD en initdb · scheduler+healthcheck ·
retención dual · **cero docker.sock**.

## 6. Residuales

**Ninguno activo.** Los scripts host (`backup_core_stack.sh`,
`backup_obs_stack.sh`) permanecen como herramienta de drill on-demand —
su rol cambia de productor principal a validador/restaurador. La copia
"off-site" es S3 interno del lab (misma premisa física que el resto del
entorno — documentado como restricción del lab, no deuda del proyecto).

**Puntuación: ~9.7/10** — programado, quiesced, cifrado, replicado,
retenido, saludable y verificado en vivo con formato drill-compatible.