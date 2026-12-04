---
id: DOC-18-E2E-SUITE-BACKLOG-9OF10
title: "18 — Backlog Maestro E2E para alcanzar 9/10"
description: "Backlog específico de la suite E2E (`tests/e2e/`): convierte la evaluación estática de 5,6/10 en una ruta de trabajo para llevar la suite a 9/10, priorizando falsos verdes, aislamiento, repetibilidad, contratos, recuperación, rendimiento y…"
type: explanation
subtype: backlog
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-EPICS-1, DOC-EPICS-2, DOC-KPI-QUALITY, DOC-EXECUTION-GATES, DOC-INDEX, DOC-17-TECHNICAL-BACKLOG-9OF10, DOC-22-SUBTEST-EVALUATION, DOC-26-E2E-OPS-RUNBOOK]
tags: [explanation, backlog]
---

# 18 — Backlog Maestro E2E para alcanzar 9/10

> Backlog específico de la suite E2E (`tests/e2e/`): convierte la evaluación
> estática de 5,6/10 en una ruta de trabajo para llevar la suite a 9/10,
> priorizando falsos verdes, aislamiento, repetibilidad, contratos,
> recuperación, rendimiento y evidencia real. El objetivo no es aumentar el
> número de tests, sino conseguir que cada test pueda fallar por el motivo
> correcto, seleccione sus propios recursos y produzca evidencia
> reproducible. Complementa —no sustituye— el backlog general de `docs/17`.

## Índice

- [1. Objetivo de calidad](#1-objetivo-de-calidad)
  - [1.1 Situación actual](#11-situación-actual)
  - [1.2 Objetivo final](#12-objetivo-final)
- [2. Modelo de puntuación para conceder el 9](#2-modelo-de-puntuación-para-conceder-el-9)
  - [2.1 Regla de puntuación](#21-regla-de-puntuación)
  - [2.2 Puertas obligatorias](#22-puertas-obligatorias)
- [3. Prioridades](#3-prioridades)

## 1. Objetivo de calidad

### 1.1 Situación actual

- 49 ficheros E2E.
- Aproximadamente 26 000 líneas.
- Nota estática actual: 5,6/10.
- Nivel de evidencia actual: E2, análisis de código sin ejecución completa.
- Infraestructura compartida fuerte.
- Calidad muy desigual entre casos.
- Aproximadamente uno de cada cuatro tests podría dar verde sin demostrar su finalidad.
- Referencias internas de calidad:
  - TC-18, inyección real de fallos.
  - TC-26, control de concurrencia y reconciliación.
  - TC-31 containment, contrato HTTP preciso.

### 1.2 Objetivo final

Alcanzar al menos:

```text
Nota estática de diseño:       >= 9,0
Nota dinámica de ejecución:    >= 9,0
Evidencia:                     E4
Falsos verdes conocidos:       0
Soft-fails centrales:          0
Tests racy conocidos:          0
Tests críticos flaky:          0
Tests con cleanup probado:     100 %
Propósitos cubiertos:          100 %
E2E críticos ejecutados:       100 %
```

## 2. Modelo de puntuación para conceder el 9

Cada fichero o caso de prueba se evaluará en ocho dimensiones.

| Dimensión | Peso |
| --- | --- |
| Validez del oráculo | 25 % |
| Cobertura del propósito | 15 % |
| Selección y correlación de datos | 15 % |
| Independencia y aislamiento | 10 % |
| Repetibilidad y control temporal | 10 % |
| Gestión de errores | 10 % |
| Limpieza y restauración | 5 % |
| Evidencia y diagnóstico | 10 % |
| Total | 100 % |

### 2.1 Regla de puntuación

Cada dimensión se valora de 0 a 4:

| Nivel | Interpretación |
| --- | --- |
| 0 | Ausente |
| 1 | Declarativo o casi inútil |
| 2 | Parcial, permite falsos positivos |
| 3 | Correcto y automatizado |
| 4 | Verificado, reproducible y resistente a condiciones adversas |

Fórmula:

```text
nota = suma((nivel / 4) × peso) × 10
```

### 2.2 Puertas obligatorias

Aunque la media supere 9, la suite no recibirá esa nota si ocurre cualquiera de estos supuestos:

- Existe un assert central dentro de un `try/except` que lo transforma en warning.
- Un test puede seleccionar recursos de otro test.
- Una prueba crítica acepta `EXECUTING` como éxito.
- Una prueba de seguridad acepta tanto rechazo como aceptación sin comprobar efectos.
- Un test de degradación no inyecta realmente el fallo.
- Un test declara un SLA que no aplica en el assert.
- Una prueba deja servicios detenidos después de fallar.
- Una prueba que descarga malware real no está aislada y desactivada por defecto.
- La suite depende del orden de ejecución.
- Existen tests que se ejecutan dos veces porque una función de test llama a otra.

## 3. Prioridades

| Prioridad | Significado |
| --- | --- |
| P0 | Bloquea el 9 y puede producir falsos verdes |
| P1 | Necesaria para obtener evidencia E4 y repetibilidad |
| P2 | Mejora sustancial de cobertura y mantenibilidad |
| P3 | Excelencia, optimización o ampliación |

Tamaños:

| Tamaño | Esfuerzo orientativo |
| --- | --- |
| XS | Menos de 4 horas |
| S | 1 día |
| M | 2 a 4 días |
| L | 1 a 2 semanas |
| XL | Más de 2 semanas |

<!-- split-h2:v1 -->

> Contenido movido a documentos temáticos — mapa:

| Documento | Contenido |
|---|---|
| [`e2e-backlog/epics-1.md`](e2e-backlog/epics-1.md) | Épicas E2E — oráculo, correlación, aislamiento, ejecución, tiempo (5 secciones) |
| [`e2e-backlog/epics-2.md`](e2e-backlog/epics-2.md) | Épicas E2E — HTTP, evidencia y correcciones por caso (3 secciones) |
| [`e2e-backlog/kpi-quality.md`](e2e-backlog/kpi-quality.md) | Backlog KPI, automatizaciones y reorganización (3 secciones) |
| [`e2e-backlog/execution-gates.md`](e2e-backlog/execution-gates.md) | Pipeline CI, fases, DoD y gates del 9 (7 secciones) |