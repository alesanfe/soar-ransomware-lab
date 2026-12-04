---
id: DOC-C-TEMPLATES
title: "Plantillas documentales"
description: "Variante *explanation*: sustituir Procedimiento por `Conceptos`,"
type: how-to
subtype: governance
audience: [contributor, maintainer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-C-README, DOC-C-METADATA, DOC-C-STYLE-GUIDE]
tags: [how-to, governance, contributing]
---

# Plantillas documentales

## Índice

- [Plantilla base (front matter)](#plantilla-base-front-matter)
- [Tutorial / How-to / Reference / Explanation](#tutorial--how-to--reference--explanation)
- [Runbook](#runbook)
- [Control](#control)
- [ADR](#adr)
- [Evaluación](#evaluación)
- [Política](#política)
- [Postmortem](#postmortem)

## Plantilla base (front matter)

```yaml
---
id: <DOC-RB-001>
title: "<Título descriptivo>"
description: "<Resumen de una línea.>"
type: <tutorial|how-to|reference|explanation>
subtype: <runbook|control|policy|adr|evaluation|report|catalog|glossary|architecture|api|testing|operations|demo|security|evidence|index|governance>
audience: [<operator|analyst|maintainer|reviewer|contributor|auditor>]
owner: <ops-team|security-team|soar-team|eval-team>
status: active
criticality: <critical|high|medium|low>
language: es
created: <YYYY-MM-DD>
last_reviewed: <YYYY-MM-DD>
next_review: <YYYY-MM-DD>
review_cycle_days: <90|180|365|730>
related: [<IDs relacionados>]
tags: [<tipo>, <dominio>]
---
```

## Tutorial / How-to / Reference / Explanation

```markdown
# <Título>

> <Resumen en una frase: qué obtendrá el lector.>

## Índice
<!-- regenerar con scripts/docs/normalize_markdown_toc.py -->

## Objetivo            <!-- how-to: la tarea concreta -->
## Alcance             <!-- qué cubre / qué no cubre -->
## Requisitos previos  <!-- permisos, herramientas, estado -->
## Procedimiento       <!-- pasos numerados, uno por línea -->
## Validación          <!-- resultado esperado + comprobación -->
## Rollback            <!-- cómo deshacer (si aplica) -->
## Referencias         <!-- docs relacionados -->
```

Variante *explanation*: sustituir Procedimiento por `Conceptos`,
`Arquitectura`, `Decisiones` y `Consecuencias`. Variante *reference*:
`Datos`, `Campos`, `Valores permitidos`, `Ejemplos`.

## Runbook

```markdown
# RB-XXX — <Nombre del runbook>

## Índice

## Objetivo
## Cuándo utilizarlo
## Cuándo no utilizarlo
## Impacto
## Roles autorizados
## Precondiciones
## Señales y síntomas
## Diagnóstico
## Procedimiento
## Validación
## Rollback
## Escalado
## Evidencias que conservar
## Comunicación
## Acciones posteriores
## Riesgos
## Runbooks relacionados
## Historial de pruebas
```

Reglas: comandos completos y copiables, variables marcadas como
`<VARIABLE>`, entorno indicado, timeout definido, punto de no retorno
explícito, rollback realista, evidencia para postmortem.

## Control

```markdown
# <CTL-ID> — <Nombre del control>

## Índice

## Propósito
## Riesgo mitigado
## Alcance
## Activos afectados
## Responsable
## Implementación
## Configuración
## Evidencias
## Verificación
## Pruebas negativas
## Excepciones
## Limitaciones
## Frecuencia de revisión
## Controles relacionados
## Runbooks relacionados
## Referencias
```

## ADR

```markdown
# ADR-XXXX — <Título de la decisión>

## Estado            <!-- propuesto | aceptado | sustituido por ADR-YYYY | rechazado -->
## Contexto
## Problema
## Fuerzas de decisión
## Opciones consideradas
## Decisión
## Consecuencias positivas
## Consecuencias negativas
## Riesgos
## Plan de migración
## Validación
## Documentos afectados
```

Los ADR sustituidos se conservan con `status: deprecated` y referencia
al sustituto — nunca se borran.

## Evaluación

```markdown
# NN — Evaluación <ámbito> (<fecha>)

> <Alcance, método y fecha efectiva de la evaluación.>

## Índice

## 1. Resumen
## 2. Metodología y métricas
## 3. Hallazgos          <!-- hallazgo → evidencia → veredicto -->
## 4. Verificación
## 5. Positivos
## 6. Negativos / deuda residual
## 7. Nota por dimensión
```

Las evaluaciones son *point-in-time*: fecha efectiva, versión/commit
evaluado y advertencia de que el estado actual no está garantizado.

## Política

```markdown
# <POL-ID> — <Nombre de la política>

## Índice

## 1. Objetivo y alcance
## 2. Roles y responsabilidades
## 3. Requisitos
## 4. Procedimientos
## 5. Excepciones y excepciones temporales
## 6. Cumplimiento y evidencia
## 7. Revisiones
## 8. Referencias
```

## Postmortem

```markdown
# PM-<fecha>-<slug> — Postmortem <incidente>

## Índice

## Resumen
## Impacto
## Línea temporal
## Causa raíz
## Detección
## Respuesta
## Qué funcionó
## Qué falló
## Acciones correctivas   <!-- con owner y fecha -->
## Lecciones aprendidas
```