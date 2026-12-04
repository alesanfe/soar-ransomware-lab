---
id: DOC-EPICS-2
title: "Épicas E2E — HTTP, evidencia y correcciones por caso"
description: "Épicas E2E de contratos HTTP, evidencia forense y correcciones por caso de prueba (prioridad P0)."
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
related: [DOC-18-E2E-SUITE-BACKLOG-9OF10, DOC-EPICS-1, DOC-KPI-QUALITY, DOC-EXECUTION-GATES, DOC-21-UI-EVALUATION, DOC-70-SMART-OBJECTIVES-EVIDENCE-MATRIX, ADR-0008, ADR-0009]
tags: [explanation, general, e2e-backlog]
---

## Índice

- [9. Épica E2E-HTTP: contratos coherentes](#9-épica-e2e-http-contratos-coherentes)
  - [E2E-HTTP-001: crear una matriz contractual del webhook](#e2e-http-001-crear-una-matriz-contractual-del-webhook)
  - [E2E-HTTP-002: helpers de respuesta estricta](#e2e-http-002-helpers-de-respuesta-estricta)
- [10. Épica E2E-EVIDENCE: artifacts forenses E4](#10-épica-e2e-evidence-artifacts-forenses-e4)
  - [E2E-EVID-001: generar un paquete por test](#e2e-evid-001-generar-un-paquete-por-test)
  - [E2E-EVID-002: registrar el entorno completo](#e2e-evid-002-registrar-el-entorno-completo)
  - [E2E-EVID-003: puntuación automática de calidad](#e2e-evid-003-puntuación-automática-de-calidad)
- [11. Correcciones específicas por caso de prueba](#11-correcciones-específicas-por-caso-de-prueba)
  - [11.1 Núcleo funcional](#111-núcleo-funcional)
  - [11.2 Integraciones](#112-integraciones)
  - [11.3 Resiliencia, seguridad y escenarios](#113-resiliencia-seguridad-y-escenarios)

## 9. Épica E2E-HTTP: contratos coherentes

### E2E-HTTP-001: crear una matriz contractual del webhook

Prioridad: P0
Tamaño: M

| Entrada | Respuesta esperada | Efecto esperado |
| --- | --- | --- |
| Válida | 200 o 202, según contrato | ejecución creada |
| JSON malformado | 400 | ningún efecto |
| Esquema inválido | 422 | ningún efecto |
| Sin autenticación | 401 | ningún efecto |
| Sin permisos | 403 | ningún efecto |
| Replay | 200/409 según diseño | sin duplicado |
| Rate limit | 429 | sin nueva ejecución |
| Payload excesivo | 413 | ningún efecto |
| Saturación | 429 o 503 | comportamiento trazable |

Criterios de aceptación:

- Cada test usa la misma matriz.
- Se eliminan combinaciones como `status < 500`.
- Aceptar varios códigos requiere justificación contractual.
- Cada código verifica efectos.
- OpenAPI coincide con la matriz.

**Estado (2026-11-06): HECHO con desviaciones documentadas.** Matriz
canónica en `tests/e2e/base/webhook_contract.py` (`WEBHOOK_CONTRACT`,
9 filas); suite TC-34 (10 tests parametrizados, `test-e2e-tc34*`) la
ejecuta entera en vivo — **10/10 verde (172 s)**. Desviaciones reales
del documento aspiracional, ya verificadas: `malformed_json`→**422**
(FastAPI, no 400); `oversized`→**422** (`AdmissionValidationError`, no
413); `bad_token`→**401** (no hay tier 403); `replay`→**202** con el
mismo `admission_id` (dedup por idempotency_key). La matriz cazó
**BUG-071**: el handler global de `HTTPException` descartaba
`exc.headers` → 401 sin `WWW-Authenticate` (RFC 7235) en dos paths.
`test_rate_limited` lee el budget real del header `X-RateLimit-Limit`
(300/min en despliegue) y verifica 429 + `Retry-After`.

### E2E-HTTP-002: helpers de respuesta estricta

Prioridad: P1
Tamaño: M

```python
assert_problem_details(response, status=422, field="hash")
assert_accepted(response)
assert_rejected_without_side_effects(response, alert_id)
assert_rate_limited(response)
assert_replay_deduplicated(first, second)
```

Criterios de aceptación:

- Se verifica `Content-Type`.
- Se verifica el esquema.
- Se verifica `Retry-After` para 429.
- Se verifica `correlation_id`.
- Los errores no exponen stack traces.
- Se comprueban efectos posteriores.

**Estado (2026-11-06): PARCIAL dentro de TC-34.** Ya verificado en vivo:
`Content-Type: application/json` en 202, `admission_id`/`status_url` en el
body, `WWW-Authenticate` en 401, `Retry-After` + `X-RateLimit-*` en 429,
`x-request-id` presente en respuestas, efectos posteriores por fila.

**Actualización 2026-11-15 — helpers ENTREGADOS** en
`NegativeAssertionsMixin` (reutilizables por toda la suite):

- `assert_problem_details(response, status=…, field=…)` — exige body JSON
  con forma `{"detail": …}` (FastAPI) o RFC 7807 (`title`/`type`/`status`),
  status exacto o cualquier 4xx/5xx, campo nombrado en errores de
  validación, y **rechaza stack traces** en el body
  (`Traceback (most recent call last)`, `File "…", line`,
  `ExceptionGroup`).
- `assert_rejected_without_side_effects(response, alert_id, status=…,
  snapshot=…)` — oráculo triple: 4xx estructurado (nunca
  2xx-silent-drop ni 5xx), cero docs `soar-alerts` ni casos TheHive con
  `alert_id`, y contadores de efectos sin crecer cuando se pasa el
  snapshot de `take_side_effect_snapshot()`.

- `assert_accepted(response, status=(200, 202))` — 2xx estructurado:
  body JSON parseable y sin stack traces (un 2xx con body vacío o
  traceback es defecto).
- `assert_rate_limited(response)` — 429 **con contrato**: `Retry-After`
  presente y numérico + body problem-details vía el primer helper.
- `assert_replay_deduplicated(first, second)` — dos submissions con la
  misma idempotency-key → mismo `admission_id` (un id nuevo en el replay
  significa dedup perdido).

E2E-HTTP-002 queda **COMPLETO**: la familia documentada (5 helpers) es
API reutilizable de la suite.


## 10. Épica E2E-EVIDENCE: artifacts forenses E4

### E2E-EVID-001: generar un paquete por test

Prioridad: P1
Tamaño: L

Estructura:

```text
e2e-results/
  <run_id>/
    manifest.json
    environment.json
    junit.xml
    summary.json
    TC-18-01/
      request.json
      response.json
      execution.json
      case.json
      opensearch.json
      logs.jsonl
      trace.json
      cleanup.json
      verdict.json
```

Criterios de aceptación:

- Cada test tiene carpeta propia.
- Los secretos están redactados.
- Los archivos llevan timestamps.
- Se calcula SHA-256 de cada artifact.
- El resumen enlaza las evidencias.
- La evidencia se conserva aunque falle el test.
- Se registra el commit.

### E2E-EVID-002: registrar el entorno completo

Prioridad: P1
Tamaño: M

Datos:

- Commit.
- Rama.
- Estado de Git.
- Python.
- Pytest.
- Plugins.
- Host.
- CPU.
- RAM.
- Docker.
- Compose.
- Imágenes y digests.
- Configuración efectiva redactada.
- Hora de inicio.
- Zona horaria.
- Semilla aleatoria.
- Número de workers.

Criterios de aceptación:

- El entorno se registra antes de ejecutar.
- Se detecta un repositorio sucio.
- Se guardan digests, no solo tags.
- La reproducción usa el mismo manifiesto.
- Los resultados no mezclan commits.

### E2E-EVID-003: puntuación automática de calidad

Prioridad: P2
Tamaño: L

Criterios de aceptación:

- Se calcula nota por test.
- Se muestran gates incumplidos.
- Se diferencia evidencia E2, E3 y E4.
- La nota no usa tests omitidos como aprobados.
- Se publica la evolución histórica.
- La nota final incluye intervalo de confianza operativo.


## 11. Correcciones específicas por caso de prueba

### 11.1 Núcleo funcional

**TC00-001: corregir consistencia entre workflows** — Prioridad: P1

- Asentar que la intersección de campos no está vacía.
- Comparar valores semánticos, no solo nombres de campos.
- Sustituir la heurística de varianza por tolerancia declarada.
- Verificar ausencia de duplicados en cada sistema.
- Mantener el paralelismo de tres ejecuciones.
- Puntaje objetivo: 9,0.

**TC01-001: activar o eliminar los `_step_verify_*` muertos** — Prioridad: P0

- Todos los pasos definidos se ejecutan o se eliminan.
- Las verificaciones de observables se realizan contra datos recuperados.
- El mismatch estricto deja de ser warning.
- Se añade cleanup de casos y jobs.
- Se conserva el contrato `score >= 80`.
- Puntaje objetivo: 9,3.

**TC02-001: endurecer el path benigno** — Prioridad: P0

- Eliminar tolerancia de hasta 50 % de fallos.
- Validar cada ejecución, no solo la última.
- Corregir el mapeo `file`.
- Hacer fallar la comprobación MISP cuando sea obligatoria.
- Verificar que no hay acciones de contención.
- Puntaje objetivo: 9,2.

**TC03-001: convertir payloads límite en pruebas con oráculo real** — Prioridad: P0

- Definir el resultado esperado para cada uno de los nueve payloads.
- Eliminar `except: pass`.
- Verificar que los rechazados no crean ejecuciones.
- Verificar recuperación tras el barrage.
- Limpiar ejecuciones stale.
- Puntaje objetivo: 9,0.

**TC04-001: rehacer rendimiento como prueba contractual** — Prioridad: P0

- Sustituir 900 s por presupuestos reales.
- Aplicar el SLA declarado en los asserts.
- Usar al menos 30 muestras para percentiles.
- Evitar `p95=p99=max` por tamaño insuficiente.
- Fallar si `docker stats` no está disponible cuando es requisito.
- Usar exactamente el mismo payload para cache hit.
- Eliminar suite-llama-test.
- Guardar dataset bruto.
- Puntaje objetivo: 9,0.

**TC05-001: consolidar envío concurrente** — Prioridad: P1

- Unificar tres `_send_with_retry`.
- Cancelar esperas imposibles si un envío falla definitivamente.
- No contar `EXECUTING` como éxito.
- Separar admisión aceptada y ejecución completada.
- Mantener unicidad 1:1.
- Puntaje objetivo: 9,2.

**TC06-001: endurecer severidad crítica** — Prioridad: P1

- Parsear JSON en vez de buscar `"skipped": true`.
- Eliminar asserts compuestos tautológicos.
- Usar un hash hexadecimal válido.
- Aplicar SLA de 15 segundos o cambiar el requisito.
- Verificar tareas específicas por ID o tipo.
- Puntaje objetivo: 9,0.

**TC07-001: especificar contratos para campos ausentes** — Prioridad: P0

- Definir qué campos son obligatorios.
- Definir cuándo corresponde 422.
- Definir qué defaults puede derivar el sistema.
- No retornar sin verificar efectos.
- Seleccionar caso por `alert_id`.
- Puntaje objetivo: 9,0.

**TC08-001: completar round-trip de campos adicionales** — Prioridad: P1

- Recuperar el campo desconocido o verificar explícitamente su descarte.
- Exigir persistencia de metadata cuando el contrato lo establezca.
- Hacer fallar un override no permitido.
- Verificar protección de campos internos.
- Puntaje objetivo: 9,1.

**TC09-001: reparar escenario ransomware multi-etapa** — Prioridad: P0

- Sustituir `"g"*64` por SHA-256 válido.
- Validar status de cada workflow.
- Implementar helpers actualmente no-op.
- Convertir warnings centrales en errores.
- Comprobar correlación entre las tres etapas.
- Verificar progresión de severidad.
- Puntaje objetivo: 9,0.

### 11.2 Integraciones

**TC10-001: validar integración Tenzir con un contrato soportado**

- Usar una API o CLI real documentada para la versión desplegada.
- No aceptar HTTP 500 como manejo correcto.
- Inyectar el evento que después se consulta.
- Eliminar `returncode==0 or no error`.
- Verificar datos exportados, no solo existencia de la acción.
- Objetivo: 9,0.

**TC11-001: comprobar captura Network Watcher durante el workflow**

- Muestrear mientras el workflow está activo.
- Inyectar tráfico conocido.
- Verificar origen, destino, protocolo y ventana temporal.
- Evitar que lista vacía convierta el filtro en verdad vacua.
- Objetivo: 9,0.

**TC12-001: aislar Redis**

- Usar namespace por run.
- Sustituir `KEYS` por `SCAN`.
- Verificar la clave exacta derivada del IoC enviado.
- Integrar el workflow validator.
- Limpiar claves.
- Objetivo: 9,2.

**TC13-001: validar Loki con labels reales**

- Detectar labels disponibles antes de construir queries.
- Inyectar un log con correlation ID.
- Consultar ese ID.
- Fallar si el dato no aparece.
- Sustituir `sleep(10)` por polling.
- Objetivo: 9,0.

**TC14-INT-001: exigir resultado por integración**

- Eliminar el umbral agregado de 3/4.
- Reportar resultado individual.
- Fallar si una integración obligatoria no funciona.
- Usar `verify_redis_cache()` realmente.
- Establecer contrato exacto para alertas malformadas.
- Objetivo: 9,0.

**TC14-TRACE-001: reconstruir trazabilidad**

- Hacer obligatorio el `trace_id`.
- Implementar Cortex y MISP, no placeholders.
- Eliminar try/except que transforma errores en warnings.
- Seleccionar casos por alerta.
- Verificar igualdad cross-system.
- Objetivo: 9,3.

**TC15-001: estabilizar latencias externas**

- Eliminar suite-llama-test.
- Usar fixture compartida por clase cuando sea válido.
- Tomar al menos 30 muestras.
- Separar warm-up.
- Registrar P50, P90, P95 y P99.
- Limpiar observables.
- Objetivo: 9,0.

**TC16-ERR-001: corregir el error de tipos**

- No iterar strings como diccionarios.
- Añadir tipado sobre nodos de error.
- Inyectar fallos reales.
- No aceptar `FAILURE` como éxito genérico.
- Dejar de capturar el validator.
- Objetivo: 9,1.

**TC16-RATE-001: aislar la ventana de errores**

- Filtrar por `run_id`.
- No usar 24 horas de historia.
- Inyectar errores contra componentes del sistema.
- Eliminar SSL contra un puerto ajeno.
- Verificar numerador y denominador.
- Objetivo: 9,0.

**TC17-001: monitorización en tiempo real real**

- Muestrear durante la ejecución.
- Eliminar `count >= 0`.
- Parametrizar nombres de contenedor.
- Verificar puerto y protocolo esperados.
- Mantener restart real y restauración.
- Objetivo: 9,0.

### 11.3 Resiliencia, seguridad y escenarios

**TC18-001: cerrar huecos del mejor test de resiliencia**

- Incluir Orborus en teardown de seguridad.
- Recuperar o terminar ejecuciones huérfanas.
- Sustituir `sleep(30)` por polling.
- Verificar ausencia de acciones duplicadas tras restaurar.
- Objetivo: 9,5.

**TC19-001: rediseñar seguridad por propiedades**

- Cada ataque tendrá resultado esperado.
- JWT expirado debe devolver 401.
- API key revocada debe devolver 401 o 403.
- Rate limit debe producir 429.
- SQLi/XSS aceptados por el esquema deben persistirse de forma segura o rechazarse según contrato.
- Replay no debe duplicar ejecución.
- Oversized debe devolver 413.
- Usar IDs únicos.
- Verificar efectos negativos.
- Objetivo: 9,3.

**TC20-001: corregir Zero Trust**

- Usar `_expected_port` o eliminarlo.
- Diferenciar bloqueo de red, timeout y error DNS.
- No interpretar cualquier excepción como control exitoso.
- No aceptar 404 como prueba de privilegio mínimo.
- Ejecutar pruebas desde la red correcta.
- Objetivo: 9,1.

**TC21-001: cadena de custodia real**

- Recuperar eventos de custodia del sistema.
- Eliminar estructuras construidas localmente.
- Intentar mutaciones reales donde sea seguro.
- Comparar timestamps parseados.
- Eliminar duplicación con TC-22 y TC-26.
- Objetivo: 9,2.

**TC22-001: persistencia, backup y restore reales**

- Los tests de reinicio deben reiniciar realmente.
- El backup debe provenir del mecanismo productivo.
- Restaurar en almacenamiento limpio.
- Comparar hashes y conteos.
- Evitar que `docker compose down` destruya al runner.
- Usar un controlador externo o entorno anidado autorizado.
- Sustituir sleeps por health polling.
- Objetivo: 9,3.

**TC23-001: endurecer privacidad**

- PII en claro debe fallar.
- Ampliar patrones de secretos a JSON, cabeceras y URLs.
- Definir transformación esperada.
- Distinguir redacción, hashing y eliminación.
- Eliminar skips silenciosos.
- Verificar logs, documentos y casos.
- Objetivo: 9,2.

**TC24-001: respuestas específicas por malware**

- Sustituir palabras genéricas por códigos o tipos de tarea.
- Definir acciones esperadas por ransomware, RAT, worm y cryptominer.
- Filtrar todos los casos por `alert_id`.
- Añadir polling.
- Añadir assertions negativas contra acciones de otro tipo.
- Objetivo: 9,0.

**TC25-001: detección conductual comprobable**

- No verificar inputs locales.
- Definir el evento o correlación que constituye detección.
- Simular low-and-slow con timestamps controlados.
- Verificar ventana temporal.
- Verificar canary mediante evento observable.
- Ajustar timeout para diez workflows o paralelizar de forma segura.
- Objetivo: 9,0.

**TC26-001: reforzar carga extrema**

- No acceder a miembros privados.
- Esperar las ejecuciones del límite de concurrencia.
- La deduplicación debe exigir exactamente un caso.
- Enviar backpressure realmente en paralelo.
- Verificar `Retry-After`.
- Comprobar recuperación de cola.
- Objetivo: 9,5.

**TC27-001: convertir configuración en smoke test real**

- Aplicar cambios permitidos en un entorno temporal.
- Arrancar el servicio.
- Consultar configuración efectiva.
- Detectar drift.
- Retirar regex frágiles.
- Objetivo E2E: 8,8.

**TC28-001: UI E2E con navegador**

Herramienta recomendada: Playwright.

- Abrir las UIs en navegador real.
- Verificar login.
- Navegar a una pantalla significativa.
- Verificar ausencia de errores de consola críticos.
- Ejecutar accesibilidad con axe-core.
- No aceptar 404.
- Limpiar casos creados.
- Capturar screenshot y trace.
- Objetivo: 9,0.

**TC29-COMP-001: integridad MITRE**

- Corregir prefijos.
- La ausencia de técnicas almacenadas debe fallar.
- Seleccionar casos por alerta.
- Sustituir keywords genéricas por mappings definidos.
- Verificar ATT&CK técnica por técnica.
- Objetivo: 9,0.

**TC29-EVID-001: evidencia grande real**

- Renombrar el caso si solo prueba hashes.
- O añadir subida real de ficheros sintéticos.
- Distinguir 413 de fallo de red.
- Monitorizar el workflow provocado por 900 KB.
- Limpiar caso y observables.
- Verificar checksum después de recuperación.
- Objetivo: 9,0.

**TC30-001: modo offline fiable**

- `_disconnect` y `_reconnect` deben fallar si Docker falla.
- Verificar estado real de contenedor.
- Polling de MISP hasta readiness.
- Eliminar dependencia de orden.
- No tratar `FAILED` como `skipped`.
- Verificar recuperación de funcionalidad.
- Objetivo: 9,2.

**TC31-COMP-001: reparar compliance**

- Inicializar cliente Loki.
- Eliminar fallback global por caso máximo.
- Implementar verificación D3FEND real.
- Acotar logs por correlation ID.
- Evitar patrones genéricos.
- Objetivo: 9,1.

**TC31-CONTAIN-001: ampliar contrato containment**

- Validar timestamp con parser.
- Corregir prefijos.
- Probar modo no simulado en entorno seguro.
- Probar JSON malformado.
- Probar autenticación y autorización.
- Probar idempotencia.
- Mantener ausencia de efectos en simulation.
- Objetivo: 9,5.

**TC32-GOLDEN-001: convertir golden thread en gate**

- Eliminar captura de `AssertionError`.
- Sustituir `assert_no_data_loss` tautológico.
- Correlacionar cada sistema.
- Verificar contenido, no solo existencia.
- Fallar si una fuente obligatoria pierde datos.
- Objetivo: 9,5.

**TC32-IOTIME-001: robustecer análisis por IoC**

- Descubrir nodos por contrato, no por labels rígidos.
- Eliminar fallback `total/2`.
- Rechazar duraciones no válidas.
- Ejecutar varias muestras.
- Separar cola, ejecución y persistencia.
- Objetivo: 9,0.

**TC33-001: aislar IoCs reales**

- No descargar 844 MiB por defecto.
- El test requiere marcador `malware`, permiso explícito y sandbox.
- Activar TLS verification.
- Fijar hash esperado.
- Usar una muestra segura o fixture sintético por defecto.
- Implementar `list_case_observables`.
- Seleccionar caso por alerta.
- Verificar cada tipo de IoC.
- Limpiar todos los recursos.
- Objetivo: 9,0.