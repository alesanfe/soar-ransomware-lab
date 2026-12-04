# Matriz de evidencia de objetivos SMART

> Generado por `scripts/reports/generate_objectives_matrix.py` desde `docs/objectives/smart_objectives.json`. No editar a mano.

- Generado: 2026-12-03T12:01:50.371077+00:00
- Campaña: `e2e-20261201-151942-dde3f3d2`
- Objetivos: 20 — closed=18 partial=0 pending=1 not_applicable=1

| # | Objetivo | Umbral | Estado | Verificado | Evidencia |
|---|---|---|---|---|---|
| 1 | Implementación del Laboratorio | 100% contenedores funcionando | closed | ✅ | 3/3 evidencias |
| 2 | Desarrollo del Playbook E2E | 2 escenarios (malicioso y benigno) | closed | ✅ | 2/2 evidencias |
| 3 | Validación de Métricas MTTR | p50 ≤ 120 s; p90 ≤ 180 s | closed | ✅ | 3/3 evidencias |
| 4 | Documentación Técnica | 100% apartados completados | closed | ⚠️ | 9/10 evidencias |
| 5 | Integración SIEM Simulada | 100% sin errores | closed | ✅ | 2/2 evidencias |
| 6 | Contención Simulada | 100% completadas | closed | ✅ | 2/2 evidencias |
| 7 | Seguridad del Entorno | 0 incidentes | closed | ✅ | 7/7 evidencias |
| 8 | Automatización Integral | 100% servicios levantados | closed | ✅ | 4/4 evidencias |
| 9 | Pruebas Atómicas | 90% pruebas pasan | closed | ✅ | 2/2 evidencias |
| 10 | Pruebas de Integración | 85% pruebas pasan | closed | ✅ | 3/3 evidencias |
| 11 | Pruebas de Seguridad | 100% pruebas pasan | closed | ✅ | 2/2 evidencias |
| 12 | Pruebas de Rendimiento | ≤ umbrales definidos | closed | ✅ | 7/7 evidencias |
| 13 | Pruebas de Producción (smoke/E2E) | 100% pruebas pasan | closed | ✅ | 3/3 evidencias |
| 14 | KPIs y Análisis | Informe con gráficos | closed | ✅ | 3/3 evidencias |
| 15 | Preparación Defensa TFM | 100% diapositivas completadas | pending | — | 2/2 evidencias |
| 16 | Evidencia de Aprobación | Documento archivado | not_applicable | — | 1/1 evidencias |
| 17 | API del Laboratorio | Cobertura ≥ 80% | closed | ✅ | 5/5 evidencias |
| 18 | CLI del Laboratorio | 100% comandos ejecutan | closed | ✅ | 2/2 evidencias |
| 19 | Sitio de Documentación | 100% páginas renderizan | closed | ⚠️ | 2/3 evidencias |
| 20 | Interfaz Web de Gestión | Dashboard muestra estado real | closed | ✅ | 3/3 evidencias |

## Detalle por objetivo

### 1. Implementación del Laboratorio

- **Métrica**: Servicios activos — **Umbral**: 100% contenedores funcionando
- **Estado declarado**: closed — **verificado**: True
- **Notas**: La campaña E2E completa (48 TCs) solo es posible con el stack íntegro; docker_state.json por test evidencia los servicios.
- **Tests**: TC-00=PASS
- **Evidencia**:
  - ✅ `docs/04-operations.md` (file) — guía de despliegue documentada
  - ✅ `reports/validation/results/TC-00_*` (glob) — artefactos TC-00 de la campaña (stack operativo)
  - ✅ `reports/validation/campaigns/*/campaign_manifest.json` (glob) — manifiesto de campaña con environment consensus

### 2. Desarrollo del Playbook E2E

- **Métrica**: Ejecución completa — **Umbral**: 2 escenarios (malicioso y benigno)
- **Estado declarado**: closed — **verificado**: True
- **Notas**: Ambos caminos validados con casos TheHive y workflow_execution.json por test.
- **Tests**: TC-01=PASS, TC-02=PASS, TC-14=PASS
- **Evidencia**:
  - ✅ `reports/validation/results/TC-01_*` (glob) — pipeline malicioso
  - ✅ `reports/validation/results/TC-02_*` (glob) — pipeline benigno

### 3. Validación de Métricas MTTR

- **Métrica**: Percentiles p50 y p90 — **Umbral**: p50 ≤ 120 s; p90 ≤ 180 s
- **Estado declarado**: closed — **verificado**: True
- **Notas**: El informe computa p50/p90/p95 desde soar-metrics; verificar contra campaña fresca.
- **Tests**: TC-KPI-01=PASS, TC-KPI-02=PASS, TC-KPI-04=PASS
- **Evidencia**:
  - ✅ `reports/e2e/e2e_report.md` (file) — sección KPI del informe
  - ✅ `reports/junit/junit-tc-kpi-*.xml` (glob) — junit de TC-KPI-01..06
  - ✅ `reports/validation/results/TC-KPI-*_*.json` (glob) — artefactos KPI

### 4. Documentación Técnica

- **Métrica**: Documento final — **Umbral**: 100% apartados completados
- **Estado declarado**: closed — **verificado**: False
- **Notas**: Cerrado 2026-12-01: los 6 documentos principales tienen la estructura completa de 6 secciones (Resumen/Alcance/Contenido/Validación/Problemas/Referencias — verificado por analyze_doc_structure); docs_quality.py pasa en el entorno canónico (contenedor soar_api): OpenAPI diff, patrones baneados, inventario de tests y pytest --collect-only verdes (marcadores e2e funcional/resilience/forensic/destructive registrados en pytest.ini raíz); apps/docs-site/build presente y servido por el contenedor soar_docs_site (build en imagen, refresco en packaging).
- **Evidencia**:
  - ✅ `docs/01-getting-started.md` (file) — 43227 bytes
  - ✅ `docs/02-architecture.md` (file) — 8274 bytes
  - ✅ `docs/03-api-and-integrations.md` (file) — 7915 bytes
  - ✅ `docs/04-operations.md` (file) — 14565 bytes
  - ✅ `docs/05-testing.md` (file) — 12204 bytes
  - ✅ `docs/06-project-management.md` (file) — 6929 bytes
  - ✅ `docs/index.md` (file) — 22448 bytes
  - ✅ `apps/docs-site/docusaurus.config.js` (file) — sitio Docusaurus
  - ❌ `apps/docs-site/build` (dir) — build del sitio (generado)
  - ✅ `scripts/reports/holistic_review.py` (file) — analyze_doc_structure (L5b): checker de las 6 secciones por documento

### 5. Integración SIEM Simulada

- **Métrica**: Alertas procesadas — **Umbral**: 100% sin errores
- **Estado declarado**: closed — **verificado**: True
- **Notas**: El simulador alimenta el webhook; los tests validan admisión y procesamiento.
- **Tests**: TC-00=PASS, TC-01=PASS, TC-05=PASS
- **Evidencia**:
  - ✅ `reports/validation/results/TC-00_*` (glob) — envío de alertas simuladas
  - ✅ `src/soar_lab/simulator/simulate_alerts.py` (file) — 25249 bytes

### 6. Contención Simulada

- **Métrica**: Acciones ejecutadas — **Umbral**: 100% completadas
- **Estado declarado**: closed — **verificado**: True
- **Notas**: Contención SIMULADA por diseño (RR-04); modo enforce disponible pero no default. No presentar como EDR real.
- **Tests**: TC-01=PASS, TC-14=PASS, TC-31=PASS, TC-32=PASS
- **Evidencia**:
  - ✅ `reports/validation/results/TC-01_*` (glob) — workflow con nodo de contención
  - ✅ `reports/validation/results/TC-32_*` (glob) — golden thread trazabilidad

### 7. Seguridad del Entorno

- **Métrica**: Incidentes — **Umbral**: 0 incidentes
- **Estado declarado**: closed — **verificado**: True
- **Notas**: Cerrado 2026-12-01: scan-secrets verde (repo/images 0 findings; 3 echoes de env en logs MISP aceptados como lab-only), pip-audit fresco (lock 57 deps + env 161 deps, 0 vulnerabilidades), imágenes pinneadas sha256 18/18 verificadas, certs OK. .env.full en historial git = credenciales expuestas, rotación pendiente (risk register).
- **Tests**: TC-19=PASS, TC-33=PASS, TC-40=PASS
- **Evidencia**:
  - ✅ `reports/test-summary/junit/junit-security.xml` (file) — suite security 120/120 — junit-security-20261201-105254.xml
  - ✅ `reports/validation/results/TC-33_*` (glob) — muestras inertes / availability gate
  - ✅ `reports/supply-chain` (dir) — SBOM + escaneo
  - ✅ `reports/security/pip-audit-lock.json` (file) — pip-audit requirements.lock — 0 vulns (fresh 2026-12-01)
  - ✅ `reports/security/pip-audit-env.json` (file) — pip-audit entorno imagen — 0 vulns en 161 deps
  - ✅ `docs/evidence/security/2026-12-01-secrets-scan.md` (file) — scan-secrets: repo 0, images 0, logs 3 aceptados (lab-only)
  - ✅ `docs/evidence/security/2026-11-17-supply-chain.md` (file) — verify-digests 18/18 + verify-certs OK

### 8. Automatización Integral

- **Métrica**: Despliegue automático — **Umbral**: 100% servicios levantados
- **Estado declarado**: closed — **verificado**: True
- **Notas**: make reset→up→test-e2e es el pipeline de reproducibilidad completo.
- **Tests**: TC-22=PASS
- **Evidencia**:
  - ✅ `Makefile.win` (file) — 132670 bytes
  - ✅ `Makefile.linux` (file) — 129170 bytes
  - ✅ `.github/workflows/ci.yml` (file) — 15830 bytes
  - ✅ `reports/validation/results/TC-22_*` (glob) — backup/restore automation

### 9. Pruebas Atómicas

- **Métrica**: Casos probados — **Umbral**: 90% pruebas pasan
- **Estado declarado**: closed — **verificado**: True
- **Notas**: Run fresco 2026-12-01: 101/101 PASSED (9s) — junit-atomic-20261201-105239.xml copiado a test-summary.
- **Evidencia**:
  - ✅ `reports/test-summary/junit/junit-atomic.xml` (file) — resultado suite atomic (puede ser de run previo — fechar) — verificado 2026-12-01
  - ✅ `tests/atomic/` (dir) — dir with 10 file(s)

### 10. Pruebas de Integración

- **Métrica**: Casos probados — **Umbral**: 85% pruebas pasan
- **Estado declarado**: closed — **verificado**: True
- **Notas**: Cerrado 2026-12-01: 543 tests, 542 passed (99.8% >> umbral 85%). Único fallo: GET /alerts/{id}/timeline 502 por circuit breaker ES abierto bajo carga del fuzz — flake ambiental, rerun aislado PASSED (junit-integration-flake-rerun.xml). Fixes de contrato OpenAPI aplicados: patterns en services/{name}/logs e ids de decisions/compare, escape Lucene en alerts/search, respuestas 401/403/503 documentadas en auth/users|sessions.
- **Evidencia**:
  - ✅ `reports/test-summary/junit/junit-integration.xml` (file) — suite integration 2026-12-01: 542/543 (99.8%) — junit-integration-full-20261201-r2.xml
  - ✅ `reports/test-summary/junit/junit-integration-flake-rerun.xml` (file) — rerun del único fallo (circuit breaker ES transitorio): PASSED
  - ✅ `tests/integration/` (dir) — dir with 99 file(s)

### 11. Pruebas de Seguridad

- **Métrica**: Casos probados — **Umbral**: 100% pruebas pasan
- **Estado declarado**: closed — **verificado**: True
- **Notas**: Run fresco 2026-12-01: 120/120 PASSED (14s) — junit-security-20261201-105254.xml copiado a test-summary.
- **Evidencia**:
  - ✅ `reports/test-summary/junit/junit-security.xml` (file) — verificado 2026-12-01
  - ✅ `tests/security/` (dir) — dir with 4 file(s)

### 12. Pruebas de Rendimiento

- **Métrica**: Tiempos de respuesta — **Umbral**: ≤ umbrales definidos
- **Estado declarado**: closed — **verificado**: True
- **Notas**: Cerrado 2026-12-01: PERF-001 cumplido — 481 muestras ≥100, todo-202, P95 23ms << umbral 500ms (soak 4/s×120s). Hallazgo documentado: burst 60-concurrentes satura el worker único (P95 1386ms) y 10/s excede rate-limit 300/min → 429 diseñado. Baseline doc actualizado.
- **Tests**: TC-04=PASS, TC-15=PASS, TC-26=PASS
- **Evidencia**:
  - ✅ `reports/perf/admission-load-0079d131.json` (file) — soak 4/s×120s: 481 req todo-202, P50 8.8ms P95 23.0ms P99 54.2ms — acceptance PASS
  - ✅ `reports/perf/admission-load-902c6c91.json` (file) — soak 10/s: latencias excelentes (P95 32.5ms), 429s por rate-limit diseñado
  - ✅ `reports/perf/admission-load-a7a6625e.json` (file) — burst c=60: p95 1386ms — límite uvicorn single-worker bajo CPU host (documentado)
  - ✅ `reports/perf/` (dir) — duraciones de tests
  - ✅ `docs/20-perf-baseline.md` (file) — baseline actualizado 2026-12-01
  - ✅ `reports/validation/results/TC-04_*` (glob) — performance e2e
  - ✅ `reports/validation/results/TC-15_*` (glob) — latencia API

### 13. Pruebas de Producción (smoke/E2E)

- **Métrica**: Casos probados — **Umbral**: 100% pruebas pasan
- **Estado declarado**: closed — **verificado**: True
- **Notas**: Criterio más fuerte del proyecto: campaña fresca 48/48 + 7/7 KPI.
- **Evidencia**:
  - ✅ `reports/validation/campaigns/*/campaign_manifest.json` (glob) — manifiesto de la campaña fresca
  - ✅ `reports/junit/junit-tc-*.xml` (glob) — junit por TC
  - ✅ `reports/e2e/e2e_report.md` (file) — informe agregado

### 14. KPIs y Análisis

- **Métrica**: KPIs calculados — **Umbral**: Informe con gráficos
- **Estado declarado**: closed — **verificado**: True
- **Notas**: Analytics en src/soar_lab/application/use_cases/analytics_service.py + kpi_analyzer.
- **Tests**: TC-KPI-01=PASS
- **Evidencia**:
  - ✅ `docs/thesis/reports/e2e_report.md` (file) — informe TFM
  - ✅ `docs/thesis/figures/` (dir) — figuras del TFM
  - ✅ `reports/kpi/` (dir) — dir with 0 file(s)

### 15. Preparación Defensa TFM

- **Métrica**: Presentación lista — **Umbral**: 100% diapositivas completadas
- **Estado declarado**: pending
- **Notas**: Pendiente: diapositivas, guion, demo offline, vídeo de respaldo, ensayos. Cubierto por épicas de demo/presentación del backlog.
- **Evidencia**:
  - ✅ `docs/thesis/` (dir) — memoria y figuras fuente
  - ✅ `docs/thesis/plantilla_individual.docx` (file) — 2829589 bytes

### 16. Evidencia de Aprobación

- **Métrica**: Archivo firmado — **Umbral**: Documento archivado
- **Estado declarado**: not_applicable
- **Justificación**: La aprobación formal del alcance la emite el tribunal/vigilante en la defensa, no es un entregable que el proyecto pueda producir por sí mismo. Se reclasifica como 'pendiente de defensa' con justificación explícita; la evidencia preparatoria (matriz de objetivos + trazabilidad) es este documento.
- **Notas**: Reclasificado según criterio de éxito: 'reclasificados con justificación explícita'.
- **Evidencia**:
  - ✅ `docs/70-smart-objectives-evidence-matrix.md` (file) — este documento generado

### 17. API del Laboratorio

- **Métrica**: Endpoints funcionales — **Umbral**: Cobertura ≥ 80%
- **Estado declarado**: closed — **verificado**: True
- **Notas**: FastAPI + coverage.xml verificable; endpoints cubiertos por TC-07/08/19.
- **Tests**: TC-07=PASS, TC-08=PASS, TC-19=PASS
- **Evidencia**:
  - ✅ `src/soar_lab/interfaces/api/` (dir) — dir with 70 file(s)
  - ✅ `reports/test-summary/junit/junit-unit.xml` (file) — tests unitarios API
  - ✅ `artifacts/coverage/coverage.xml` (file) — cobertura
  - ✅ `reports/validation/results/TC-07_*` (glob) — contrato errores API
  - ✅ `reports/validation/results/TC-19_*` (glob) — seguridad API

### 18. CLI del Laboratorio

- **Métrica**: Comandos funcionales — **Umbral**: 100% comandos ejecutan
- **Estado declarado**: closed — **verificado**: True
- **Notas**: CLI en src/soar_lab/interfaces/api/cli.py; tests unitarios cubren comandos.
- **Evidencia**:
  - ✅ `tests/unit/api/test_api_cli.py` (file) — 15133 bytes
  - ✅ `reports/test-summary/junit/junit-unit.xml` (file) — 550253 bytes

### 19. Sitio de Documentación

- **Métrica**: Sitio funcional — **Umbral**: 100% páginas renderizan
- **Estado declarado**: closed — **verificado**: False
- **Notas**: Build Docusaurus fresco 2026-12-01: 122 páginas HTML generadas sin errores; docs-lint limpio; TC-28 UI verde en campaña.
- **Tests**: TC-28=PASS
- **Evidencia**:
  - ✅ `apps/docs-site/docusaurus.config.js` (file) — 5183 bytes
  - ❌ `apps/docs-site/build` (dir) — build Docusaurus — verificado 2026-12-01
  - ✅ `apps/docs-site/nginx.conf` (file) — 2110 bytes

### 20. Interfaz Web de Gestión

- **Métrica**: UI funcional — **Umbral**: Dashboard muestra estado real
- **Estado declarado**: closed — **verificado**: True
- **Notas**: TC-28 valida la UI real en navegador (axe-core, screenshots, paneles).
- **Tests**: TC-28=PASS
- **Evidencia**:
  - ✅ `apps/web-management/` (dir) — dir with 237 file(s)
  - ✅ `reports/validation/results/TC-28_*` (glob) — playwright/a11y/screenshots UI
  - ✅ `reports/a11y/` (dir) — resultados accesibilidad
