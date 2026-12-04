---
id: DOC-68-EVAL-CI-IDS-SIGMA-ZERO-RESIDUAL
title: "68 — Evaluación: CI coverage, linters, IDS Suricata, Sigma (zero-residual)"
description: "Evaluación zero-residual del pipeline CI, detección de intrusos (Sigma) y cobertura de reglas."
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
related: [DOC-INDEX, DOC-36-EVAL-DOMAIN-CONTENT, DOC-45-EVAL-RESIDUAL-HARDENING, DOC-56-EVAL-DOMAIN-CONTENT-ATTACK-CACAO, DOC-59-EVAL-NETWORK-PERIMETER-800207-CIS, DOC-64-EVAL-RESIDUAL-HARDENING-CIS-80053, DOC-65-EVAL-BACKUP-DR-ZERO-RESIDUAL, DOC-66-EVAL-PERIMETER-EGRESS-ZERO-RESIDUAL]
tags: [explanation, evaluation]
---

# 68 — Evaluación: CI coverage, linters, IDS Suricata, Sigma (zero-residual)

## Índice

- [1. Hallazgos y resolución](#1-hallazgos-y-resolución)
- [2. Decisiones de diseño](#2-decisiones-de-diseño)
- [3. Invariantes gateadas (física → arquitectura)](#3-invariantes-gateadas-física--arquitectura)
- [4. Evidencia](#4-evidencia)
- [5. Residuales (justificados)](#5-residuales-justificados)
- [6. Referencias](#6-referencias)

## 1. Hallazgos y resolución

| ID | Hallazgo | Resolución | Estado |
|----|----------|------------|--------|
| CI-EVAL-001 | Job `test-local-suites` corría 7 suites sin `--cov` — cobertura real subestimada en Codecov | `--cov=src.soar_lab --cov-report=xml` + upload con `flags: local-suites`; unit upload recibe `flags: unittests` | ✅ |
| CI-EVAL-002 | ShellCheck solo cubría `infra src` — `scripts/` entero sin lint (`revoke_cert.sh`, backups legacy) | find ampliado a `infra src scripts`; **0 findings** tras fixes | ✅ |
| CI-EVAL-003 | **Bug real expuesto por el lint**: `write_manifest()` en `backup-agent.sh` usaba `%s` sin pasar `$2` → `"ts": ""` en todo `manifest.json` | `printf ... "$2"` — verificado en vivo (`"ts": "20261113T000000Z"`); imagen rebuildeada | ✅ |
| CI-EVAL-004 | `prune_local` y legacy usaban `ls -1d` (SC2012) | `find -mindepth 1 -maxdepth 1` — robusto ante nombres con espacios | ✅ |
| CI-EVAL-005 | SC2154 en `s3-entrypoint.sh` (indirecta POSIX vía `eval`) | Falso positivo documentado con `# shellcheck disable` en la línea leída (`case "$val"`) | ✅ |
| IDS-EVAL-001 | **No existía motor IDS** — el lab consumía alertas que no generaba (doc 14, ➖ pendiente) | `victim-ids`: Suricata 7.0.17 pineada compartiendo netns de `victim-sim` (af-packet eth0) — ve TODO el tráfico del victim | ✅ verificado en vivo |
| IDS-EVAL-002 | T1071 era telemetría de texto sin paquetes reales | Drill emite SYNs reales a `cortex:4444`/`:443` (refused esperado — el intento ES la señal) | ✅ 2 alertas EVE reales |
| IDS-EVAL-003 | EVE→Loki: `docker_sd` jamás descubre un contenedor en netns compartido (sin networks/ports → sin `__address__`) | Volumen `suricata_eve` (named, cross-project) + job estático `suricata-eve` en promtail; copia a stdout para `docker logs` | ✅ `{job="suricata"}` consultable |
| SIGMA-EVAL-001 | **Bug real**: `fail_count\|gt`/`bytes_out\|gt` no implementados — caían a igualdad estricta (credential-stuffing solo disparaba con exactamente 20 fallos) | `gt/gte/lt/lte` en `_match_scalar` + validación `_check_supported_mods` en `load_rules` (fail-loud, no degradación silenciosa) | ✅ boundaries verificados |
| SIGMA-EVAL-002 | Reglas sin verificación funcional (solo estructura) | Fixtures positivas/negativas/frontera por regla — 6/6 evalúan correcto | ✅ |
| MAN-EVAL-001 | Makefiles: targets solo en `.win` rompen la paridad | `test-e2e-tc42` portado a ambos + PHONY + agregado `test-e2e` | ✅ `352 targets` paridad |

## 2. Decisiones de diseño

- **Tap de red**: el único punto donde un contenedor ve TODO el tráfico ajeno sin TEE/mirror es el propio netns — `network_mode: service:victim-sim`. El victim es la superficie de ataque del lab (drills atómicos); af-packet pasivo no emite flujos.
- **Home interno**: `soar_net` es `internal:true` sin ruta por defecto — un beacon a IP pública nunca sale de eth0. Las reglas apuntan a lo que SÍ cruza: SYNs a servicios/gateway (TLS 443, puertos C2 clásicos, SSH 22).
- **Handoff EVE por volumen** (no por docker logs): documentado que `docker_sd` descarta contenedores sin red propia — el volumen `suricata_eve` es el canal fiable, con `name:` explícito para resolución cross-project.
- **`cap_drop ALL` + `DAC_OVERRIDE`**: root sin DAC_OVERRIDE no escribe en el volumen `suricata:suricata` ni lee el yaml bind-mounted — mismo patrón ya validado en backup-agent.
- **`suricata_eve` exento de backup**: buffer efímero post-ingesta (los eventos viven en `loki_data`, que sí se archiva).

## 3. Invariantes gateadas (física → arquitectura)

| Gate | Invariante |
|------|-----------|
| `test_ids_suricata.py` ×11 | netns sharing, caps mínimas, mounts ro, pin de imagen, EVE a volumen+stdout, sids únicos namespaced, T1071 emite paquetes reales, recursos acotados, volumen compartido y nombrado, job promtail estático |
| `test_domain_content.py` SIGMA-EVAL ×3 | carga fail-loud, paridad fixture↔disco, evaluación correcta por regla (positivas/negativas/boundary `gt`) |
| `tests/e2e/TC-42` ×2 | engine sano + alerta post-drill en Loki <90s (scoping temporal — alertas stale no satisfacen) |
| `check_makefile_parity` | `test-e2e-tc42` en ambos Makefiles |

## 4. Evidencia

```
$ python -m pytest tests/architecture/ -q --no-cov   (soar_api)
  425 passed, 1 skipped
$ docker exec soar_api pytest tests/e2e/TC-42/ -v
  2 passed — alerta T1071 10.100.0.31 -> 10.100.0.20 en Loki
$ docker run shellcheck ... (infra src scripts)
  EXIT=0 — 0 findings
$ docker exec soar_backup_agent ... write_manifest
  "ts": "20261113T000000Z"  (antes: "")
$ python scripts/ci/check_makefile_parity.py
  Makefile parity OK: 352 targets
```

## 5. Residuales (justificados)

| Residual | Por qué permanece |
|----------|-------------------|
| Sigma `status: experimental` | Honesto: reglas de lab sin telemetría de producción; `falsepositives`/`references` ya cubiertos (doc 56) |
| Suricata solo ve el victim | Por diseño: taps por-netns escalan 1:1 con el plano; el victim es la superficie que genera tráfico malicioso. Egress/analyzer planes ya tienen metadatos vía network-watcher+tenzir |
| `sys_nice` no concedido a Suricata | Afinidad de CPU opcional — warning benigno, no deuda |

## 6. Referencias

- `infra/docker/compose/docker-compose.victim.yml` · `infra/docker/config/suricata/` · `infra/docker/config/templates/promtail-config.yml.template`
- `src/soar_lab/application/use_cases/sigma_eval.py` (comparadores + fail-loud)
- `tests/architecture/test_ids_suricata.py` · `tests/e2e/TC-42/` · `detections/sigma/`
- Evals previas: `65` (backup/DR) · `66` (perímetro) · `67` (PKI)