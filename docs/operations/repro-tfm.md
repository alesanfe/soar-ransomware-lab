---
id: DOC-REPRO-TFM
title: "o para un TC concreto dentro del contenedor:"
description: "Esta sección documenta cómo reproducir íntegramente los resultados del TFM"
type: explanation
subtype: general
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-04-OPERATIONS, DOC-CONFIGURATION, DOC-CONFIGURATION-OPS, DOC-ANNEX-CONFIGURATION, DOC-INFRASTRUCTURE, DOC-MANAGEMENT, DOC-BACKUP-RESTORE, DOC-OBSERVABILITY]
tags: [explanation, general, operations]
---

## Índice

- [Reproducción del TFM (REPOD-001..006)](#reproducción-del-tfm-repod-001006)
  - [Dependencias fijadas (REPOD-001)](#dependencias-fijadas-repod-001)
  - [Comando único de reproducción (REPOD-002)](#comando-único-de-reproducción-repod-002)
  - [Prueba desde máquina limpia (REPOD-003)](#prueba-desde-máquina-limpia-repod-003)
  - [Control de la aleatoriedad (REPOD-004)](#control-de-la-aleatoriedad-repod-004)
  - [Detección de pruebas inestables (REPOD-005)](#detección-de-pruebas-inestables-repod-005)
  - [Paquete de reproducción (REPOD-006)](#paquete-de-reproducción-repod-006)

## Reproducción del TFM (REPOD-001..006)

Esta sección documenta cómo reproducir íntegramente los resultados del TFM
desde un entorno limpio, qué está fijado, cómo se controla la aleatoriedad y
cómo se detectan pruebas inestables.

### Dependencias fijadas (REPOD-001)

| Capa | Mecanismo | Fichero |
|---|---|---|
| Python (API/contenedor) | `==` exactos | `requirements.lock` |
| Python (tests en contenedor) | `==` exactos | `requirements-test.lock` |
| Python (linters host) | `==` exactos | `requirements-lint.lock` |
| Python (E2E/UI en host) | `==` exactos | `requirements-e2e-host.lock` |
| Imágenes Docker | `@sha256:` en compose + lock | `requirements-docker.lock` |
| Navegadores Playwright | revisión fijada por `playwright==` (browsers.json) | `requirements-e2e-host.lock` |
| Plugins pytest | `==` en locks + `plugins:` en environment.json | locks + evidencia |

No se usan etiquetas flotantes (`latest`) en las imágenes de compose; las
imágenes construidas localmente (`soar_api`, `soar-cortex`, orborus
parcheado) se reproducen desde sus Dockerfiles pineados.

### Comando único de reproducción (REPOD-002)

```bash
make reproduce-thesis
```

Orquesta en orden: `preflight-checks` (docker/python/.env) → `make up`
(entorno + datos + servicios) → `make health` → `make test-e2e` (campaña
completa) → `make metrics` (KPIs) → `audit-report` + `evidence-score` →
`campaign-manifest` (validación de esquemas) → `objectives-matrix` (20
objetivos SMART) → `repro-package` (empaquetado).  Cada fase delega en
 targets Makefile ya existentes y auditados; el tiempo total está dominado
por la campaña E2E (~10 h).

### Prueba desde máquina limpia (REPOD-003)

Checklist verificado:

- **Sin ficheros no versionados**: `.env.full` se genera desde
  `.env.example` + `scripts/setup/generate_env.py`; secretos con
  `make generate-secrets`.  Los bind-mounts (`src/`, `tests/`, `scripts/`,
  `reports/validation/results/`) son directorios versionados.
- **Sin credenciales personales**: las API keys de TheHive/Shuffle se crean
  en el bootstrap (`init_thehive.py`, `init_shuffle_webhook.py`) y se
  guardan en `runtime/results/` (volumen, no versionado).
- **Sin reutilización accidental de datos**: `make test-e2e` ejecuta
  `clean-shuffle clean-thehive clean-containers` antes de la campaña;
  `make reset` elimina volúmenes para un arranque realmente limpio.
- **Solo documentación**: el procedimiento completo es `make up` →
  `make reproduce-thesis` siguiendo `docs/01-getting-started.md` y esta
  sección; el paquete `reports/repro/` incluye `REPRODUCE.md` autónomo.

Entornos validados: máquina local (Docker Desktop/WSL2), contenedor
`soar_api` para la suite, host para TC-28 UI.  CI reproduce los gates de
lint/tests; la campaña E2E completa es bajo demanda por su duración.

### Control de la aleatoriedad (REPOD-004)

- **Semilla por ejecución**: pytest-randomly siembra el orden de tests; la
  semilla real usada queda registrada en `session.randomly_seed` de cada
  `environment.json` (entero, no el literal `"default"`).
- **Repetir un caso**: `pytest tests/e2e/TC-XX -k <test>` para un caso
  individual; `--randomly-seed=<N>` repite la misma semilla;
  `--randomly-seed=last` reutiliza la última del cache de pytest.
- **Orden independiente**: la campaña ya corre con orden aleatorio en cada
  invocación; `make flake-hunt` (abajo) detecta dependencias de orden.
- **Datos aleatorios**: el dataset público es determinista por seed
  (`make build-dataset`, ver `datasets/MANIFEST.json`); los IoCs de tests
  usan fixtures versionadas salvo las marcadas en el propio test.

### Detección de pruebas inestables (REPOD-005)

```bash
make flake-hunt RUNS=5 TARGET="tests/integration/test_smoke.py" MARKER="smoke_critical"
# o para un TC concreto dentro del contenedor:
make flake-hunt RUNS=3 TARGET="tests/e2e/TC-27"
# o un comando arbitrario (p.ej. host):
python scripts/perf/flake_hunt.py --runs 3 --cmd "python -m pytest tests/e2e/TC-28 -q --junitxml={junit}"
```

`scripts/perf/flake_hunt.py` ejecuta N legs, parsea cada JUnit y declara
flake todo test cuyo veredicto difiera entre runs (pass↔fail, error↔pass,
aparición de skips), imprimiendo nodeid + semillas divergentes para
reproducirlo.  Protocolo objetivo: 20 campañas consecutivas de la suite
crítica con 0 intermitentes; cualquier flake queda etiquetado, reproducido
y corregido antes de declarar la suite estable.

### Paquete de reproducción (REPOD-006)

```bash
make repro-package          # o: python scripts/reports/build_repro_package.py [--with-source]
```

Genera `reports/repro/soar-tfm-repro-<fecha>/` con: `REPRODUCE.md`
(instrucciones), `MANIFEST.json` (commit git + dirty + inventario sha256),
`SHA256SUMS.txt`, `LICENSE`, `DATA-NOTICE.md`, `LIMITATIONS.md`,
`config/` (.env.example + compose), `dataset/` (dataset anonimizado +
MANIFEST), `results/` (informe E2E, manifiesto de campaña, matriz de
objetivos, evidence-score, kpis), `pins/` (todos los locks) y
`scripts-index.json` (huella sha256 de `scripts/`).  `--with-source` añade
`source-snapshot.tar.gz` del árbol de trabajo para reproducir el estado no
commiteado exacto.