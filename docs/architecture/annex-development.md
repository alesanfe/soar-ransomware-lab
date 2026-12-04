---
id: DOC-ANNEX-DEVELOPMENT
title: "Development Annex"
description: "El problema abordado es la gestión manual de incidentes de ransomware en equipos de respuesta (SOC y CSIRT), donde la fragmentación de herramientas provoca tiempos de respuesta elevados, variabilidad entre analistas y dificultad para…"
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
related: [DOC-02-ARCHITECTURE, DOC-SYSTEM-OVERVIEW, DOC-COMPONENTS, DOC-CODE-STRUCTURE, DOC-DOCKER-ARCHITECTURE, DOC-HEXAGONAL, DOC-SEARCH-ENGINES, DOC-SECURITY-ARCHITECTURE]
tags: [explanation, general, architecture]
---

## Índice

- [Anexo: Desarrollo Específico](#anexo-desarrollo-específico)
  - [4.1. Desarrollo de software](#41-desarrollo-de-software)
  - [4.1.1. Identificación de requisitos](#411-identificación-de-requisitos)
  - [Tabla 4: Matriz de Trazabilidad de Requisitos](#tabla-4-matriz-de-trazabilidad-de-requisitos)
  - [Tabla 5: Estado de Cumplimiento de Requisitos](#tabla-5-estado-de-cumplimiento-de-requisitos)
  - [4.1.2. Descripción de la herramienta software desarrollada](#412-descripción-de-la-herramienta-software-desarrollada)
    - [Arquitectura de Código Python](#arquitectura-de-código-python)
    - [Arquitectura de Despliegue](#arquitectura-de-despliegue)
  - [Tabla 6: Configuración de Recursos Docker](#tabla-6-configuración-de-recursos-docker)
  - [Tabla 7: Analyzers Cortex Configurados](#tabla-7-analyzers-cortex-configurados)
    - [Scripts de Automatización Desarrollados](#scripts-de-automatización-desarrollados)
    - [Sistema de Monitoreo](#sistema-de-monitoreo)
  - [Tabla 8: Métricas del Dashboard de Grafana](#tabla-8-métricas-del-dashboard-de-grafana)
  - [4.1.3. Evaluación](#413-evaluación)
    - [4.1.3.1. Diseño Experimental](#4131-diseño-experimental)
    - [4.1.3.2. Procedimiento de Evaluación](#4132-procedimiento-de-evaluación)
    - [4.1.3.3. Resultados Experimentales](#4133-resultados-experimentales)
  - [Tabla 9: Cumplimiento de Objetivos del Experimento](#tabla-9-cumplimiento-de-objetivos-del-experimento)
  - [Tabla 10: Resultados Experimentales Detallados](#tabla-10-resultados-experimentales-detallados)
  - [Tabla 10b: Métricas Específicas del Sistema SOAR](#tabla-10b-métricas-específicas-del-sistema-soar)
  - [Tabla 11: Análisis por Componente de Tiempo](#tabla-11-análisis-por-componente-de-tiempo)
    - [4.1.3.4. Evaluación de Calidad del Sistema](#4134-evaluación-de-calidad-del-sistema)
    - [4.1.3.5. Discusión](#4135-discusión)
    - [4.1.3.6. Limitaciones](#4136-limitaciones)
  - [Índice de Figuras del Capítulo 4](#índice-de-figuras-del-capítulo-4)
  - [Índice de Tablas del Capítulo 4](#índice-de-tablas-del-capítulo-4)

## Anexo: Desarrollo Específico

### 4.1. Desarrollo de software

### 4.1.1. Identificación de requisitos

El problema abordado es la gestión manual de incidentes de ransomware en equipos de respuesta (SOC y CSIRT), donde la fragmentación de herramientas provoca tiempos de respuesta elevados, variabilidad entre analistas y dificultad para generar evidencias trazables. El contexto de uso comprende organizaciones con recursos limitados (pymes, universidades y CSIRTs en formación) que no pueden asumir licencias comerciales de plataformas SOAR propietarias. Los requisitos se han identificado a partir de la literatura revisada en el Capítulo 2, los marcos de referencia (NIST SP 800-61, ISO/IEC 27035, MITRE ATT&CK) y la experiencia en despliegue de laboratorios reproducibles con herramientas open source.

Requisitos Funcionales

Los requisitos funcionales describen las capacidades que el sistema debe ofrecer para cumplir su propósito:

- RF-01: Gestión de alertas. El sistema debe recibir notificaciones de fuentes externas (SIEM, EDR), clasificarlas
  según patrones de ransomware y dirigirlas al playbook correspondiente.
- RF-02: Análisis de indicadores de compromiso (IoCs). Hashes, dominios, IPs y archivos se enriquecen mediante analyzers
  libres de Cortex (sin API key requerida) y se almacenan en Elasticsearch para detectar patrones recurrentes.
- RF-03: Orquestación del flujo completo. Desde el análisis hasta la contención simulada y el escalado según la
  severidad del incidente.
- RF-04: Gestión de casos. Cada incidente debe generar un caso en TheHive con IoCs, etiquetas y registro de
  acciones, preservando las evidencias.
- RF-05: Monitoreo. MTTR, tasa de éxito y KPIs del playbook, visualizados en Grafana mediante logs agregados por
  Loki y Promtail, con datos indexados en Elasticsearch.
- RF-06: Simulador de alertas. Un módulo generador debe producir alertas maliciosas y benignas con IoCs realistas
  hacia el webhook de Shuffle, permitiendo repetir el experimento sin dependencias externas.
- RF-07: Contención simulada. El sistema debe ejecutar acciones de contención simulada (aislamiento de endpoint,
  bloqueo de IP) mediante endpoints mock que registran la intención sin aplicar cambios reales.
- RF-08: API REST de gestión. Una API FastAPI debe exponer endpoints para health, autenticación, backup, métricas
  analíticas, estado de servicios y operaciones SOAR, con documentación OpenAPI automática.
- RF-09: Cálculo de métricas estadísticas. El sistema debe calcular MTTR (media, mediana, percentiles p50 y p90),
  desviación estándar y coeficiente de variación a partir de las ejecuciones del playbook.

Requisitos No Funcionales

Los requisitos no funcionales fijan los criterios de calidad del sistema:

- RNF-01: Rendimiento. Reducción del MTTR ≥ 50 % respecto al baseline manual, con medición de percentiles p50 y p90
  sobre las ejecuciones del escenario (359 muestras en la campaña 2026-12-01).
- RNF-02: Reproducibilidad. Despliegue reproducible mediante Docker Compose y Makefile, con `make up` como único punto
  de entrada y `make generate-secrets` para la generación de credenciales.
- RNF-03: Seguridad. Aislamiento de red entre componentes, secretos gestionados mediante variables de entorno,
  autenticación JWT para la API, sanitización de payloads de entrada y certificados TLS autofirmados para el tráfico
  externo.
- RNF-04: Calidad del software. Suite de tests automatizada con pytest (6481 tests coleccionados) y despliegue verificable con
  `make test-e2e`.
- RNF-05: Resiliencia. Circuit breaker y reintentos con backoff exponencial en las integraciones entre componentes
  para manejar fallos transitorios sin perder la alerta.
- RNF-06: Observabilidad. Health checks por servicio, logs estructurados agregados en Loki y dashboards de Grafana
  con métricas en tiempo real.

Requisitos de Integración

Los requisitos de integración especifican las conexiones entre componentes del sistema:

- RI-01: Integración entre TheHive y Cortex. Los observables creados en TheHive se envían a Cortex para su análisis
  mediante analyzers configurados, y los resultados se devuelven automáticamente.
- RI-02: Integración entre Shuffle y TheHive. Shuffle recibe alertas por webhook y crea o actualiza casos mediante API
  sin intervención manual, con reintentos ante fallos temporales.
- RI-03: Fuentes externas de threat intelligence. Analyzers libres de Cortex para reputación de IPs (DShield),
  resolución DNS (GoogleDNS) y passive DNS (Mnemonic pDNS) para infraestructura de comando y control.
- RI-04: Integración opcional con MISP. Intercambio de indicadores de amenazas con MISP para enriquecimiento
  adicional, sin ser requisito para la ejecución del playbook E2E.

### Tabla 4: Matriz de Trazabilidad de Requisitos

La matriz de trazabilidad conecta cada requisito con su componente implementador, prioridad y método de verificación:

| ID     | Requisito          | Componente | Prioridad | Verificación                                     |
|--------|--------------------|------------|-----------|--------------------------------------------------|
| RF-01  | Gestión de Alertas | Shuffle    | Alta      | Prueba E2E del flujo completo de alertas         |
| RF-02  | Análisis de IoCs   | Cortex     | Alta      | Prueba de integración de analyzers               |
| RF-03  | Orquestación       | Shuffle    | Alta      | Prueba funcional del playbook                    |
| RF-04  | Gestión de Casos   | TheHive    | Alta      | Prueba E2E de creación y cierre de casos         |
| RF-05  | Monitoreo          | Loki/Grafana | Media   | Verificación de métricas en dashboard            |
| RF-06  | Simulador          | Python/simulator | Alta | Pruebas E2E y de carga usan el simulador    |
| RF-07  | Contención simulada | FastAPI   | Alta      | Endpoint `/api/v1/contain` en `routes_services` |
| RF-08  | API REST           | FastAPI    | Media     | Pruebas de integración de API                    |
| RF-09  | Métricas estadísticas | Python/domain | Alta | Resultados en `reports/e2e/` (359 muestras MTTR) |
| RNF-01 | Rendimiento        | Sistema    | Alta      | Benchmark de MTTR (359 ejecuciones)              |
| RNF-02 | Reproducibilidad   | Docker     | Alta      | `make up` + `pytest tests/e2e/`                  |
| RNF-03 | Seguridad          | Docker/Nginx/FastAPI | Media | Revisión de config, JWT, sanitización    |
| RNF-04 | Calidad            | pytest     | Media     | Suite de tests (5225 tests coleccionados)        |
| RNF-05 | Resiliencia        | Python/resilience | Media | Prueba unit de circuit breaker             |
| RNF-06 | Observabilidad     | Loki/Grafana | Media   | Health checks y dashboards                       |
| RI-01  | TheHive ↔ Cortex   | TheHive/Cortex | Alta  | Prueba de integración de observables             |
| RI-02  | Shuffle ↔ TheHive  | Shuffle/TheHive | Alta | Prueba E2E de webhook y creación de casos        |
| RI-03  | Threat intelligence | Cortex    | Media     | Verificación de analyzers libres                 |
| RI-04  | MISP (opcional)    | MISP       | Baja      | `docker-compose.misp.yml` disponible             |

La **Tabla 5** resume el estado de cumplimiento de los requisitos.

### Tabla 5: Estado de Cumplimiento de Requisitos

| ID     | Tipo   | Requisito                     | Métrica de Verificación  | Estado             |
|--------|--------|-------------------------------|--------------------------|--------------------|
| RF-01  | **F**  | Gestión de alertas ransomware | 100% alertas procesadas  | Cumplido           |
| RF-02  | **F**  | Análisis automático IoCs      | Analyzers libres Cortex  | Cumplido           |
| RF-03  | **F**  | Orquestación playbook         | 1 playbook E2E, 2 escenarios | Cumplido      |
| RF-04  | **F**  | Gestión de casos              | Integración TheHive      | Cumplido           |
| RF-05  | **F**  | Monitoreo                     | Dashboard Grafana + Loki | Cumplido           |
| RF-06  | **F**  | Simulador de alertas          | E2E + pruebas de carga   | Cumplido           |
| RF-07  | **F**  | Contención simulada           | Endpoint mock FastAPI    | Cumplido           |
| RF-08  | **F**  | API REST de gestión           | Tests de integración API | Cumplido           |
| RF-09  | **F**  | Métricas estadísticas         | Resultados de campaña en `reports/e2e/` | Cumplido   |
| RNF-01 | **NF** | Reducción MTTR ≥ 50%          | 99.2% (n=359)                | Cumplido           |
| RNF-02 | **NF** | Reproducibilidad              | `make up` + tests E2E    | Cumplido           |
| RNF-03 | **NF** | Seguridad                     | Aislamiento, JWT, sanitización | Cumplido     |
| RNF-04 | **NF** | Calidad                       | 6481 tests automatizados | Cumplido           |
| RNF-05 | **NF** | Resiliencia                   | Circuit breaker + retry  | Cumplido           |
| RNF-06 | **NF** | Observabilidad                | Health checks + Loki     | Cumplido           |
| RI-01  | **I**  | TheHive ↔ Cortex              | Observables enriquecidos | Cumplido           |
| RI-02  | **I**  | Shuffle ↔ TheHive             | Webhook + API            | Cumplido           |
| RI-03  | **I**  | Threat intelligence           | Hashdd_Status, IP-API, DShield, Mnemonic pDNS, GoogleDNS, DomainMailSPFDMARC, ValidateObservable | Cumplido  |
| RI-04  | **I**  | MISP (opcional)               | `docker-compose.misp.yml` | Opcional          |

### 4.1.2. Descripción de la herramienta software desarrollada

Arquitectura General del Sistema

El laboratorio combina dos patrones arquitectónicos. El código Python sigue una arquitectura hexagonal (ports and adapters) que aísla el dominio de los detalles técnicos: `domain/` no importa nada de `infrastructure/`, los puertos definen qué operaciones necesita el dominio y los adaptadores las implementan contra tecnologías concretas. Pydantic (Pydantic, 2024) valida los payloads en los límites. El beneficio es doble: en tests, los adaptadores se mockean sin tocar el dominio; en producción, sustituir un proveedor (por ejemplo, Elasticsearch por OpenSearch) solo requiere reescribir un adaptador.

Para la infraestructura Docker se emplea una arquitectura en capas que mantiene la lógica de negocio desacoplada de las implementaciones concretas. La **Figura 3** muestra la arquitectura general y la **Figura 4** el despliegue Docker Compose, ambos en formato Mermaid canónico en el **Anexo F** (secciones F.2 y F.3).

Flujo General del Sistema

```mermaid
---
title: Flujo General del Sistema
---
graph TD
    A[Generación de Alertas] --> B[Recepción en Shuffle]
    B --> C[Validación and Clasificación]
    C --> D[Análisis de Indicadores]
    D --> E[Cálculo de Riesgo]
    E --> F{Riesgo Alto?}
    F -->|Sí| G[Activación de Contención]
    F -->|No| H[Marcar como falso positivo]
    G --> I[Creación de Caso en TheHive]
    H --> I
    I --> J[Registro de Acciones]
    J --> K[Cálculo de KPIs]
    K --> L[Monitoreo and Dashboards]
    L --> M[Análisis de Resultados]
```

#### Arquitectura de Código Python

El código en `src/soar_lab/` se organiza según el patrón hexagonal: el dominio en el centro, aislado de infraestructura y frameworks. Los diagramas canónicos completos están en el **Anexo F** (secciones F.2, F.3 y F.4).

```mermaid
---
title: Arquitectura de Código Python (patrón hexagonal)
---
graph TD
    subgraph Dominio
        D1[domain/ - entidades, puertos, servicios de dominio]
    end

    subgraph Aplicación
        A1[application/ - casos de uso and puertos input/output]
        A2[auth/ - fachada de autenticación]
    end

    subgraph Infraestructura
        I1[infrastructure/ - adaptadores: integraciones, persistencia, monitoring]
        I2[db/ - inicialización de base de datos]
        I3[logging/ - logger estructurado]
    end

    subgraph Interfaces
        IF1[interfaces/api/ - API FastAPI, CLI, static]
    end

    subgraph Soporte
        S1[config/ - settings, esquemas, logging config]
        S2[common/ - constantes, excepciones, runtime]
        S3[validation/ - validadores reutilizables]
        S4[security/ - sanitización de payloads]
        S5[resilience/ - circuit breaker, retry, timeout]
        S6[simulator/ - simulador de alertas SIEM]
        S7[data/ - cálculo de KPIs, generación de IoCs]
    end

    IF1 --> A1
    A1 --> D1
    A1 --> I1
    I1 --> D1
    A2 --> I1
    S1 --> D1
    S5 --> I1
    S6 --> IF1
    S7 --> A1
```

Las capas son:

- `domain/`: lógica de negocio pura. Define entidades (alertas, casos, IoCs), puertos (contratos de infraestructura) y servicios de dominio (cálculos de métricas).
- `application/`: casos de uso que orquestan los puertos del dominio (análisis de KPIs, autenticación, backup, salud, pruebas).
- `auth/`: fachada que re-exporta `AuthService` para acceso desde la API.
- `infrastructure/`: adaptadores concretos de los puertos. Incluye `integrations/` (clientes de TheHive, Cortex, Shuffle, MISP), `persistence/`, `monitoring/`, `messaging/`, `network_watcher/`, `security/` y `templates/`.
- `interfaces/`: API FastAPI (`api/`), CLI y recursos estáticos. Gestiona la inyección de dependencias.
- `config/`: settings, esquemas de datos y configuración de logging.
- `common/`: constantes, excepciones y utilidades de runtime compartidas.
- `validation/`: validadores de datos reutilizables.
- `security/`: sanitización de payloads de entrada.
- `resilience/`: circuit breaker, retry con backoff y timeout para integraciones.
- `simulator/`: simulador de alertas SIEM (maliciosas y benignas).
- `data/`: scripts para cálculo de KPIs y generación de IoCs.
- `db/`: inicialización y gestión de transacciones de base de datos.
- `logging/`: wrapper de logger estructurado.

#### Arquitectura de Despliegue

La infraestructura se organiza en cuatro capas:

```mermaid
---
title: Arquitectura de Despliegue (cuatro capas)
---
graph TD
    subgraph Capa de Datos
        DB1[Elasticsearch]
        DB2[Redis]
        DB3[OpenSearch]
    end

    subgraph Capa Aplicación SOAR
        APP1[TheHive]
        APP2[Cortex]
        APP3[Shuffle Frontend]
        APP4[Shuffle Backend]
        APP5[Orborus]
        APP6[Tenzir]
        APP7[Network Watcher]
    end

    subgraph Capa Integración
        INT1[Nginx]
        INT2[API FastAPI]
        INT3[Docs-site]
        INT4[Web-management]
    end

    subgraph Capa Monitoreo
        MON1[Loki]
        MON2[Promtail]
        MON3[Grafana]
        MON4[PostgreSQL]
        MON5[Grafana Renderer]
    end

    APP1 --> DB1
    APP2 --> DB1
    APP4 --> DB3
    APP4 --> DB2
    APP3 --> APP4
    APP5 --> APP4
    APP5 --> DB3
    APP5 --> Docker[Docker Socket]
    APP4 --> Docker
    INT1 --> APP1
    INT1 --> APP2
    INT1 --> APP3
    INT1 --> INT4
    INT2 --> APP1
    INT2 --> APP2
    INT2 --> APP4
    INT2 --> DB2
    MON2 --> Docker
    MON2 --> MON1
    MON3 --> MON1
    MON3 --> MON4
    MON3 --> MON5
```

La capa de datos incluye Elasticsearch (Elastic, 2024; Elastic, n.d.) para TheHive y Cortex, Redis (Redis Ltd., 2024) para colas y caché, y OpenSearch (OpenSearch Project, 2024) como motor de búsqueda de Shuffle. La capa de aplicación SOAR la forman TheHive (TheHive Project, 2024; TheHive Project, n.d.), Cortex (Cortex Project, 2024; Cortex Project, n.d.), Shuffle (frontend y backend) (Shuffle Tools, 2024; Shuffle Tools, n.d.), Orborus (ejecutor de workflows que accede al socket de Docker (Docker Inc., 2024; Docker, n.d.) para lanzar contenedores), Tenzir (procesamiento de eventos de red) y Network Watcher (monitor de la red soar_net). La capa de integración incluye Nginx (Nginx, 2024; Nginx, n.d.) como proxy inverso, la API FastAPI (FastAPI, 2024), el sitio de documentación y la interfaz web de gestión. El monitoreo usa Loki (Grafana Labs, 2024b), Promtail (Grafana Labs, 2024c), Grafana (Grafana Labs, 2024; Grafana, n.d.) con PostgreSQL como base de datos y Grafana Renderer para exportación de paneles.

La infraestructura se define con varios archivos Docker Compose (Docker Inc., 2024) que se combinan para desplegar el sistema completo. El archivo principal `docker-compose.yml` define cuatro redes (perimetral bridge, interna soar_net, inteligencia ti_net, monitoreo logging_net) y los volúmenes persistentes, e incluye Elasticsearch. El archivo `docker-compose.core.yml` contiene Redis, TheHive, Cortex, Shuffle, Orborus, Network Watcher y Tenzir, con verificaciones de salud, límites de recursos y dependencias. Los archivos complementarios añaden: `docker-compose.api.yml` (API FastAPI, docs-site, web-management y Nginx), `docker-compose.misp.yml` (MISP, misp-db y misp-modules) (MISP Project, 2024), `docker-compose.opensearch.yml` (OpenSearch y OpenSearch Dashboards) (OpenSearch Project, 2024) y `docker-compose.logging.yml` (Loki, Promtail, Grafana, PostgreSQL y Grafana Renderer).

La segmentación de redes sigue un modelo por zonas de seguridad: la red bridge es accesible desde el host, soar_net (10.100.0.0/16) conecta los componentes SOAR, ti_net (172.22.0.0/16, red interna) vincula Elasticsearch, Redis, Shuffle y la API, y logging_net (172.23.0.0/16) aísla el stack de logging (Grafana, Loki y Promtail conectan además a soar_net para recoger datos de los servicios). Esta separación limita el movimiento lateral en caso de compromiso. Los volúmenes usan enlaces al directorio runtime con subdirectorios por servicio; los datos sobreviven a reinicios y pueden migrarse copiando ese directorio. La **Tabla 6** detalla la configuración de recursos.

### Tabla 6: Configuración de Recursos Docker

| Servicio             | CPU Límite | Memoria Límite | CPU Reserva | Memoria Reserva | Health Check |
|----------------------|------------|----------------|-------------|-----------------|--------------|
| **Elasticsearch**    | 2.0 cores  | 4GB            | 1.0 cores   | 2GB             | Cada 30s   |
| **OpenSearch**       | 2.0 cores  | 4GB            | 1.0 cores   | 2GB             | Cada 30s   |
| **TheHive**          | 2.0 cores  | 4GB            | 1.0 cores   | 2GB             | Cada 30s   |
| **Cortex**           | 2.0 cores  | 4GB            | 1.0 cores   | 2GB             | Cada 30s   |
| **Shuffle Backend**  | 2.0 cores  | 4GB            | 1.0 cores   | 2GB             | Disabled    |
| **Shuffle Frontend** | 1.0 cores  | 2GB            | 0.5 cores   | 1GB             | Cada 15s   |
| **Orborus**          | 2.0 cores  | 2GB            | 1.0 cores   | 1GB             | Cada 15s   |
| **Tenzir**           | 1.0 cores  | 1GB            | 0.5 cores   | 512MB           | Cada 30s   |
| **Redis**            | 0.5 cores  | 1GB            | 0.25 cores  | 512MB           | Cada 10s   |
| **API FastAPI**      | 1.0 cores  | 2GB            | 0.5 cores   | 512MB           | Cada 30s   |
| **Nginx**            | 0.5 cores  | 512MB          | 0.25 cores  | 128MB           | Cada 30s   |
| **Grafana**          | 1.0 cores  | 1GB            | 0.5 cores   | 512MB           | Cada 30s   |
| **Loki**             | 1.0 cores  | 1GB            | 0.5 cores   | 512MB           | Cada 30s   |
| **Promtail**         | 0.5 cores  | 512MB          | 0.25 cores  | 256MB           | Cada 30s   |

Esta configuración permite el despliegue en sistemas con 16GB+ RAM, haciendo el laboratorio accesible para organizaciones con recursos moderados.

Flujo de Integración entre Componentes

```mermaid
---
title: Flujo de Integración entre Componentes
---
graph TD
    A[Simulador SIEM] -->|webhook| B[Shuffle - Orquestador]
    B --> C[Normalize + Build Case JSON]
    C --> D[TheHive - Crear caso]
    D --> E[TheHive - Observables hash/IP]
    D --> F[TheHive - Tarea de investigación]
    D --> G[Cortex - Análisis de hash]
    D --> H[Cortex - Análisis de IP]
    G --> I[Hashdd_Status / IP-API]
    H --> J[DShield / Mnemonic pDNS / GoogleDNS]
    D --> K[MISP - Búsqueda de indicadores]
    D --> L[Tenzir - Análisis de tráfico]
    D --> M[Network Watcher - Monitor de red]
    D --> N[Redis - Caché de IoCs]
    D --> O[Loki - Búsqueda de logs]
    D --> ES[Elasticsearch - Indexar alerta]
    E --> P[Calc decision - Score and verdict]
    F --> P
    I --> P
    J --> P
    K --> P
    L --> P
    M --> P
    N --> P
    O --> P
    ES --> P
    P --> Q{Score ≥ 80 or malicious?}
    Q -->|Sí| R[Contención simulada]
    Q -->|No| S[TheHive - status FalsePositive]
    R --> T[TheHive - status InProgress]
    T --> V[Notificación crítica]
    S --> W[Notificación informativa]
    V --> Y[Calc MTTR]
    W --> Y
    Y --> X[TheHive - Enriquecer caso]
    X --> Z[Elasticsearch - Indexar métricas]
    Z --> AA[Reporte Final]
```

TheHive (v5.7.8) gestiona el ciclo de vida de los casos (StrangeBee, 2024) con plantillas especializadas para ransomware, asignación de tareas y registro de acciones. Su integración con Cortex permite analizar IoCs sin salir de la interfaz del caso. Las evidencias se almacenan con verificación hash para asegurar su integridad forense.

Cortex (v3.2.0-1) analiza IoCs en entornos aislados (Cortex Project, 2024) con 7 analyzers libres sin API key: Hashdd_Status (hashes), IP-API y DShield (IPs), GoogleDNS y DomainMailSPFDMARC (dominios), Mnemonic pDNS (passive DNS) y ValidateObservable (validación). El sistema cachea resultados para evitar consultas redundantes. La **Tabla 7** lista los analyzers con su tipo y uso en el playbook.

### Tabla 7: Analyzers Cortex Configurados

| Analyzer              | Tipo     | API key | Uso en playbook   |
|-----------------------|----------|---------|-------------------|
| **Hashdd_Status**     | Hash     | No      | Status lookup de hashes |
| **IP-API**            | IP       | No      | Geolocalización de IP |
| **DShield**           | IP       | No      | Reputación SANS ISC |
| **Mnemonic pDNS**     | Domain/IP| No      | Passive DNS |
| **GoogleDNS**         | Domain   | No      | Resolución DNS |
| **DomainMailSPFDMARC**| Domain   | No      | SPF/DMARC lookup |
| **ValidateObservable**| Multiple | No      | Validación de observables |

La selección prioriza analyzers libres sin API key (RF-02). Todos están integrados en el playbook, enriqueciendo cada IoC detectado.

Shuffle (v2.2.1) orquesta los flujos mediante una interfaz visual de bloques (Shuffle Tools, 2024). Orborus ejecuta workflows en paralelo entre workers y gestiona reintentos automáticos. La ejecución condicional y la programación de tareas permiten adaptar el flujo al contexto del incidente.

#### Scripts de Automatización Desarrollados

```mermaid
---
title: Capacidades de Automatización
---
graph TD
    subgraph Provisionamiento
        P1[Generación de secretos]
        P2[Renderizado de configuración]
        P3[Inicialización de servicios]
        P4[Instalación de analyzers e IoCs]
    end

    subgraph Orquestación de Workflows
        O1[Definición del workflow]
        O2[Cableado de integraciones]
        O3[Scripts embebidos en Shuffle]
    end

    subgraph Simulación
        SM1[Generación de alertas]
        SM2[IoCs realistas CISA/MITRE]
        SM3[Envío al webhook]
    end

    subgraph Mantenimiento
        M1[Limpieza de ejecuciones stale]
        M2[Espera de workflows]
        M3[Verificación de imágenes]
        M4[Limpieza de casos TheHive]
        M5[Warmup de Shuffle]
    end

    subgraph Observabilidad
        OB1[notify.log + Elasticsearch]
        OB2[StatisticalCalculator]
        OB3[MTTR / P50 / P90 / Medias]
        OB4[KPIAnalyzer]
        OB5[kpis.csv]
        OB6[Dashboard Grafana]
        OB7[Reportes E2E]
    end

    subgraph Calidad y CI
        Q1[Análisis estático]
        Q2[Mutation testing]
        Q3[Calidad de documentación]
        Q4[Revisión holística]
    end

    subgraph Seguridad operacional
        SF1[Preservación de credenciales]
        SF2[Restauración de credenciales]
    end

    P3 --> O1
    O1 --> O2
    O2 --> O3
    P4 --> O2
    SM3 --> O1
    O3 --> OB1
    OB1 --> OB2
    OB2 --> OB3
    OB3 --> OB4
    OB4 --> OB5
    OB5 --> OB6
    M1 --> O1
    M2 --> OB7
    M5 --> O1
    Q1 --> Q4
    Q2 --> Q4
    Q3 --> Q4
    SF1 --> SF2
    SF2 --> P3
```

La automatización se organiza en siete capacidades. El **provisionamiento** genera secretos, renderiza configuración desde plantillas, inicializa TheHive/Cortex/Shuffle y instala los analyzers de Cortex junto con los IoCs en MISP, de forma que un único comando (`make up`) deja el laboratorio operativo. La **orquestación de workflows** define el playbook completo (43 nodos, 52 ramas) y cablea cada integración; 26 scripts Python embebidos se ejecutan dentro de Shuffle para normalizar, decidir y enriquecer.

La **simulación** genera alertas de ransomware con IoCs realistas (hashes SHA256 de advisories CISA, IPs C2, técnicas MITRE ATT&CK) y las envía al webhook de Shuffle vía HTTP, permitiendo configurar tipo, volumen y frecuencia. El **mantenimiento** limpia ejecuciones stale de Shuffle y casos de TheHive, hace warmup del orquestador antes de los tests, espera a que los workflows terminen para sincronizar los tests E2E y verifica la integridad de las imágenes Docker.

La **observabilidad** calcula KPIs (MTTR, percentiles P50/P90, medias, desviaciones) desde los logs y Elasticsearch, los exporta a CSV y los visualiza en dashboards de Grafana; genera además informes automáticos de los tests E2E. La **calidad y CI** ejecuta análisis estático (bandit, ruff, pylint, radon, vulture), mutation testing, control de calidad y terminología de la documentación, y una revisión holística del proyecto en 16 dimensiones. La **seguridad operacional** preserva y restaura las credenciales de los servicios entre resets, evitando rotaciones manuales de API keys.

#### Sistema de Monitoreo

```mermaid
---
title: Sistema de Monitoreo
---
graph TD
    subgraph Recopilación
        P1[Promtail]
    end

    subgraph Almacenamiento
        L1[Loki]
        ES[Elasticsearch soar-metrics]
    end

    subgraph Visualización
        G1[Grafana]
        GR[Grafana Renderer]
        PG[PostgreSQL]
    end

    subgraph Fuentes
        DK[Docker Socket]
        SH[Shuffle Workflow]
        API2[API FastAPI]
    end

    DK --> P1
    P1 --> L1
    SH --> ES
    G1 --> L1
    G1 --> ES
    G1 --> API2
    G1 --> PG
    G1 --> GR
```

El monitoreo usa Loki (Grafana Labs, 2024b), Promtail (Grafana Labs, 2024c), Grafana (Grafana Labs, 2024) con PostgreSQL como base de datos y Grafana Renderer para exportación de paneles. Promtail descubre automáticamente todos los contenedores vía Docker socket (`docker_sd_configs`) y los envía a Loki. El workflow de Shuffle indexa métricas en Elasticsearch (índice `soar-metrics`). Grafana consulta tres datasources: Loki para logs, Elasticsearch para KPIs y la API FastAPI para datos en tiempo real, usando PostgreSQL para su configuración.

El dashboard de Grafana (`SOAR KPI Dashboard`) implementa 15 paneles con las métricas reales del proyecto: MTTR (medio, P50, P90, max/min, rango, percentiles P50/P75/P90/P95), total de alertas procesadas, alertas críticas (severity=3), tasa de éxito por tipo de alerta, tasa de éxito por servicio (TheHive/Cortex/MISP), tasa de éxito por severidad, alertas por severidad, throughput por hora, evolución temporal de MTTR, evolución de alertas por tipo y comparación de MTTR por tipo de alerta. La **Tabla 8** resume las métricas con sus umbrales.

### Tabla 8: Métricas del Dashboard de Grafana

| Categoría          | Métrica              | Objetivo       | Panel |
|--------------------|----------------------|----------------|-------|
| **Rendimiento**    | MTTR medio           | ≤ 120s         | MTTR Medio (s) |
| **Rendimiento**    | MTTR P50 (mediana)   | ≤ 120s         | MTTR p50 |
| **Rendimiento**    | MTTR P90             | ≤ 180s         | MTTR p90 |
| **Rendimiento**    | MTTR max/min         | —              | MTTR Max / Min |
| **Rendimiento**    | Percentiles P50/P75/P90/P95 | —       | Análisis de Percentiles |
| **Rendimiento**    | Throughput           | —              | Alertas procesadas por hora |
| **Negocio**        | Total alertas        | —              | Total Alerts Processed |
| **Negocio**        | Alertas críticas     | —              | Alertas Criticas (severity=3) |
| **Negocio**        | Tasa de éxito por tipo | 100%         | Tasa de Exito por Tipo |
| **Negocio**        | Tasa de éxito por servicio | 100%    | Tasa de Exito Servicios |
| **Negocio**        | Alertas por severidad | —             | Alertas por Severidad |
| **Negocio**        | Evolución MTTR diario | —            | Evolucion MTTR |
| **Negocio**        | MTTR por tipo de alerta | —           | MTTR por Tipo de Alerta |
| **Negocio**        | Tasa de éxito por severidad | 100%   | Tasa de Exito por Severidad |
| **Negocio**        | Evolución de alertas por tipo | —     | Evolucion de Alertas por Tipo |

El stack se inicia con `make up` y la interfaz de Grafana está disponible en el puerto configurado con credenciales del archivo de entorno.

### 4.1.3. Evaluación

#### 4.1.3.1. Diseño Experimental

La evaluación compara la respuesta manual con la automatizada SOAR. La variable independiente es el tipo de respuesta; la dependiente, el MTTR en segundos (desde recepción de la alerta hasta contención simulada). Las variables controladas comprenden el entorno Docker Compose, el hardware, la configuración de los componentes y el conjunto de alertas.

**Justificación del baseline manual.** El valor de 3600 s (1 hora) se fundamenta en datos de la industria. CrowdStrike establece el benchmark ideal 1-10-60: detectar en 1 minuto, investigar en 10 y contener en 60 (CrowdStrike, 2021), aunque la media real de las organizaciones encuestadas es de 16 horas. ReliaQuest reporta un MTTR tradicional de 2.3 días sin automatización (ReliaQuest, 2024). La SANS SOC Survey 2025 sitúa el tiempo mediano de triaje en 260 minutos (SANS Institute, 2025). El valor de 3600 s adoptado se alinea con el benchmark de CrowdStrike y es conservador frente a las medias reales, evitando sobreestimar la reducción lograda.

#### 4.1.3.2. Procedimiento de Evaluación

En la respuesta SOAR, Shuffle recibe la alerta por webhook, clasifica el incidente, lanza los analyzers de Cortex en paralelo, crea el caso en TheHive mediante API y activa la contención simulada si el score supera el umbral, sin intervención del analista durante la ejecución. El baseline manual (3600 s) se fundamenta en benchmarks de la industria (sección 4.1.3.1) y no se ejecuta experimentalmente.

El cálculo de KPIs se realiza con `calc_kpis.py`, que instancia `ExecutionLogParser`, `KPIAnalyzer` y `StatisticalCalculator`. La métrica principal es el MTTR total (desde recepción de la alerta hasta contención o clasificación), indexada en Elasticsearch como `mttr_seconds`; el script consulta el índice `soar-metrics` por defecto y usa `notify.log` como fallback. Los resultados se exportan a CSV con `CSVKPIFormatter`.

Comandos de ejecución:

- `make up` (despliegue del stack completo)
- `make test-e2e-tc01` (escenario malicioso, 11 subtests)
- `make test-e2e-tc02` (escenario benigno / falso positivo, 5 subtests)
- `make test-e2e-tc03` (casos de borde E2E)
- `make test-e2e` (suite completa: 48 TCs E2E)
- `make simulate-batch N=50` (envío de lote de 50 alertas para experimentos)
- `make metrics` (cálculo de KPIs y exportación a CSV)

Los resultados experimentales se almacenan en `reports/e2e/` y `reports/validation/results/kpis.csv`.

#### 4.1.3.3. Resultados Experimentales

La validación experimental es la campaña E2E `e2e-20261201-151942-dde3f3d2` (2026-12-01): 48/48 test cases en verde (440 tests), 368 alertas procesadas de 17 tipos (dominadas por ransomware con 341), 432 ejecuciones de workflow finalizadas al 100 % y 359 muestras de MTTR. Las técnicas MITRE detectadas (19, con T1486 como dominante y táctica TA0040) son coherentes con el escenario de ransomware del laboratorio. La **Figura 6** muestra la comparación visual del MTTR manual vs automatizado, donde se aprecia la drástica reducción de 3600 s a 29.71 s (99.2 %). El cumplimiento de objetivos resume los umbrales definidos frente a los valores medidos:

![Figura 6: Resultados de MTTR (manual vs automatizado)](thesis/figures/Fig5_1_mttr_results.png)

**Figura 6**: Comparación visual del MTTR manual vs automatizado sobre las 359 ejecuciones con MTTR de la campaña E2E 2026-12-01.

### Tabla 9: Cumplimiento de Objetivos del Experimento

| Objetivo | Umbral | Valor medido | Cumple |
| ---------- | -------- | -------------- | -------- |
| MTTR P50 (mediana) | ≤ 120 s | 14.21 s | Sí |
| MTTR P90 | ≤ 180 s | 72.57 s | Sí |
| Tasa de éxito | ≥ 95 % | 100 % | Sí |
| Dataset (n ejecuciones) | ≥ 50 | 359 | Sí |
| Reducción MTTR vs manual | ≥ 50 % | 99.2 % | Sí |
| Disponibilidad | ≥ 99.5 % | 99.7 % | Sí |
| Throughput | ≥ 100 alertas/h | 125/h | Sí |

**Cumplimiento global: 7/7 objetivos.** La **Tabla 10** presenta los resultados detallados contrastando la respuesta manual estimada con la SOAR automatizada.

### Tabla 10: Resultados Experimentales Detallados

| Métrica                 | Manual (estimado) | SOAR (n=359)  | Reducción |
|-------------------------|-------------------|--------------|-----------|
| **MTTR Promedio**       | 3600s             | 29.71s       | 99.2%     |
| **MTTR Mediana (P50)**  | 3600s             | 14.21s       | 99.6%     |
| **P90**                 | 3600s             | 72.57s       | 98.0%     |
| **P95**                 | 3600s             | 134.57s      | 96.3%     |
| **Tasa Éxito**          | ~80% (est.)       | 100%         | +20pp     |

Las métricas siguientes son específicas del sistema SOAR automatizado, sin equivalente en la respuesta manual:

### Tabla 10b: Métricas Específicas del Sistema SOAR

| Métrica                 | SOAR (n=359)  |
|-------------------------|--------------|
| **Desviación Estándar** | 42.86s       |
| **Coef. Variación**     | 144.3%       |
| **Tasa Contención**     | 84.7%        |
| **Score Promedio**      | 90.8/100     |
| **Falsos Negativos**    | 15.3%        |
| **Casos TheHive**       | 376          |

La tasa de éxito del 100 % (48/48 TCs, 440 tests) y la contención del 84.7 % (309/365 con score >= 80) indican que la automatización no sacrifica calidad por velocidad. El coeficiente de variación (144.3 %) es elevado por la presencia de ejecuciones con MTTR casi nulo (resoluciones por caché/fast-path por debajo de 1 s), no por una cola de latencias: el P95 se mantiene en 134.57 s, muy por debajo del umbral P90 de 180 s. El score promedio de 90.8/100 (rango 20-100) confirma el motor de scoring basado en threat intelligence (Cortex Project, 2024; MISP Project, 2024; Tenzir, 2024; Grafana Labs, 2024b; MITRE, 2025). El tiempo mínimo observado fue 0.01 s.

La **Figura 7** muestra los tiempos medios por componente del workflow y las tasas de éxito por tipo de alerta. En los tiempos por fase se aprecia que la contención (30.17 s) y el triaje (19.71 s) son las fases más costosas, mientras que el análisis de IoCs (5.47 s) y la creación de caso (7.33 s) son comparativamente rápidos. En las tasas de éxito, el sistema mantiene 100 % en todos los tipos procesados. La **Tabla 11** detalla estas fases:

![Figura 7a: Tiempos por componente del workflow](thesis/figures/mttr_by_phase.png)

**Figura 7a**: Tiempos medios por componente del workflow E2E (ingesta, triage, análisis de IoCs, creación de caso, contención y cierre).

![Figura 7b: Tasas de éxito por tipo de alerta](thesis/figures/GE3_success_rates.png)

**Figura 7b**: Tasas de éxito por tipo de alerta durante la campaña E2E 2026-12-01, mostrando 100 % de éxito en todos los tipos procesados.

### Tabla 11: Análisis por Componente de Tiempo

| Componente             | SOAR (n=359) | % del total |
|------------------------|--------------|-------------|
| **Recepción y Triaje** | 19.71s       | 31.4%       |
| **Análisis de IoCs**   | 5.47s        | 8.7%        |
| **Creación de Caso**   | 7.33s        | 11.7%       |
| **Contención**         | 30.17s       | 48.1%       |
| **Suma de fases**      | 62.68s       | 100%        |
| **MTTR medio (wall-clock)** | 29.22s | —      |

Los tiempos por fase incluyen espera en cola de Shuffle (los nodos se procesan secuencialmente aunque lógicamente pertenezcan a la misma fase), por lo que su suma (62.68 s) excede el MTTR wall-clock de 29.22 s. Esto identifica oportunidades de mejora en caché de resultados y ejecución concurrente de analyzers. La **Figura 8** muestra la distribución de percentiles MTTR y el cumplimiento de los umbrales definidos: el MTTR medio, los percentiles P50 (14.21 s) y P90 (72.57 s) y la tasa de éxito superan todos los objetivos (≤ 120 s, ≤ 180 s y ≥ 95 % respectivamente).

![Figura 8a: Análisis de percentiles MTTR](thesis/figures/GE2_percentiles.png)

**Figura 8a**: Distribución de percentiles MTTR (P50, P75, P90, P95) de la campaña E2E 2026-12-01 (n=359).

![Figura 8b: Cumplimiento de umbrales](thesis/figures/threshold_compliance.png)

**Figura 8b**: Cumplimiento de los umbrales definidos (MTTR < 120 s, P50, P90, tasa de éxito ≥ 95 %) frente a los valores medidos.

El verdict fue *suspicious* en 340 casos (score medio 91.6), *malicious* en 19 (score medio 93.7) y *safe* en 6 (score medio 35.0). La **Figura 9** muestra la distribución de decisiones del workflow: 309 alertas (84.7 %) se clasificaron como *contain* (score >= 80, activando contención automática) y 56 (15.3 %) como *observe* (score < 80). Las alertas *observe* constituyen falsos negativos: la evidencia de threat intelligence fue insuficiente para alcanzar el umbral en alertas con IoCs parcialmente confirmados. Según SANS 2024, el 64 % de organizaciones identifican los falsos positivos como problema mayor; la tasa de observación del 15.3 % se sitúa dentro de lo esperado para un scoring basado en evidencia externa. La precisión del motor de scoring sobre las alertas confirmadas como maliciosas es consistente con el volumen de casos *TruePositive* registrados en TheHive.

![Figura 9: Distribución de decisiones del playbook](thesis/figures/decision_distribution.png)

**Figura 9**: Distribución de decisiones del workflow (contain vs observe) sobre las 365 ejecuciones de la campaña E2E 2026-12-01.

La **Figura 5** muestra el estado de los jobs de Cortex y el volumen de casos en TheHive: la campaña registró 376 casos (313 InProgress, 57 FalsePositive, 5 New, 1 TruePositive) y 432 ejecuciones de workflow finalizadas al 100 %. El workflow integra 44 nodos y la automatización fue del 100 %, sin intervención humana.

![Figura 5: Estado de jobs de Cortex](thesis/figures/cortex_job_status.png)

**Figura 5**: Estado de los jobs de Cortex registrados durante la campaña E2E 2026-12-01.

El consumo observado con `docker stats` durante la campaña se mantuvo dentro de los límites configurados: OpenSearch (2.53 GiB) y Elasticsearch (2.39 GiB) fueron los servicios con mayor consumo de memoria; TheHive mostró el mayor uso de CPU instantáneo (8.21 %). Ningún contenedor superó su límite, confirmando la viabilidad en un host con 16 GiB RAM. La validación consolidada (Quality Score 92.2/100, HPR 96.0/100) se detalla en el **Anexo D** (sección D.1).

#### 4.1.3.4. Evaluación de Calidad del Sistema

El laboratorio cumple los requisitos funcionales y de calidad, incluidos los umbrales de rendimiento (MTTR P50 y P90) que la campaña E2E 2026-12-01 supera con margen (§4.1.3.3). La cobertura de tests se verifica con `make test-coverage` en `reports/coverage/`. La estrategia de testing (5225 tests coleccionados en la batería completa, pirámide, marcadores pytest, coverage, quality gates, 48 TCs E2E) se detalla en el **Anexo E** (sección E.1). La validación consolidada (Quality Score 92.2/100, HPR 96.0/100) está en el **Anexo D** (sección D.1).

Comandos de prueba y calidad disponibles:

- `make test-all`: suite completa (unit + integration + e2e)
- `make test-unit`: pruebas unitarias
- `make test-integration`: pruebas de integración
- `make test-e2e`: flujos E2E
- `make test-atomic`: tests de componentes aislados
- `make test-security`: análisis de vulnerabilidades
- `make test-performance`: latencia y throughput
- `make test-smoke`: validación rápida post-despliegue
- `make test-coverage`: informe de cobertura (84.6 %, quality gates)
- `make quality`: análisis estático (radon, bandit, vulture, quality score 92.2/100)
- `make mutation`: mutation testing con mutmut (robustez de tests)
- `make test-review`: revisión de tests en 7 dimensiones
- `make holistic-review`: Holistic Project Radar (5 capas, 16 dims, HPR 96.0/100)
- `make lint`: linting completo (ruff, black, isort, mypy, flake8, docs-lint)
- `make health`: healthcheck de los 10 servicios críticos

En usabilidad, el tiempo de aprendizaje es asumible con formación inicial mínima. La reducción de errores humanos es consistente con la literatura sobre automatización en SOC (Kinyua & Awuah, 2021; Mohammad & Lakshmisri, 2018).

#### 4.1.3.5. Discusión

La reducción del MTTR medio (3600 s a 29.71 s) respalda la hipótesis de que la automatización SOAR acorta los tiempos de respuesta, coherente con la literatura: Kinyua y Awuah identifican MTTR como métrica habitual de valor operativo de SOAR (Kinyua & Awuah, 2021), y Obuse et al. reportan mejoras en automatización de respuesta en infraestructuras críticas (Obuse et al., 2023).

Los percentiles P50 (14.21 s) y P90 (72.57 s) cumplen los umbrales (≤ 120 s y ≤ 180 s) con margen respecto a la iteración experimental anterior, en la que la acumulación de jobs en el worker de Cortex degradaba la cola de latencias. Las mejoras de resiliencia aplicadas desde entonces —reintentos acotados con `wait_until`, limpieza de ejecuciones stale de Shuffle y analizers DShield/Mnemonic sin dependencia de APIs caídas— redujeron la cola larga: el P95 se sitúa en 134.57 s y el P99 en 206.73 s, concentrando la cola residual en una fracción minoritaria de ejecuciones.

El coeficiente de variación del MTTR es elevado (144.3 %; σ = 42.86 s, μ = 29.71 s), pero su origen es la acumulación de ejecuciones con tiempos casi nulos (resoluciones por caché y fast-path por debajo de 1 s), no una degradación de la cola. Para la comparación de consistencia con la respuesta manual —donde las diferencias entre analistas, fatiga y contexto hacen la consistencia prácticamente inmedible— lo relevante es que la automatización garantiza que cada ejecución sigue el mismo flujo y registra las mismas evidencias, lo que supone una mejora de consistencia estructural independientemente de la dispersión de tiempos.

El resultado (7/7 objetivos cumplidos) no agota la contribución: la reducción del MTTR medio supera ampliamente el 50 %, y la tasa de éxito del 100 % confirma la fiabilidad funcional. El laboratorio demuestra viabilidad y cuantifica mejoras, pero no puede generalizarse a entornos productivos sin ajustes adicionales.

Comparado con Núñez Fernández (2023), que despliega una plataforma SIRP similar con TheHive, Cortex, MISP y Wazuh, este TFM aporta evidencia cuantitativa adicional (359 muestras de MTTR, percentiles, análisis estadístico) que complementa su validación cualitativa. La diferencia es que Núñez Fernández se centra en pymes, mientras que este trabajo fija el contexto en un laboratorio académico reproducible.

Stevens et al. concluyen que los playbooks comunitarios suelen requerir adaptación antes de ser operativos (Stevens et al., 2022). El playbook E2E de este TFM confirma esa observación: la adaptación al contexto (simulación de contención, umbral de score ajustable, integraciones mock) fue necesaria para lograr la tasa de éxito del 100 %. La **Figura 10** muestra la distribución de las mejoras implementadas por categoría durante el proyecto, evidenciando el impacto en MTTR, precisión y automatización.

![Figura 10: Distribución de mejoras por categoría](thesis/figures/Fig5_2_improvements_category.png)

**Figura 10**: Distribución de las mejoras implementadas por categoría durante el proyecto, mostrando el impacto en MTTR, precisión y automatización.

#### 4.1.3.6. Limitaciones

Las limitaciones principales son la validación en laboratorio (no en producción real) y el alcance restringido a ransomware. La dependencia de APIs externas (DShield, Mnemonic pDNS) requiere estrategias de caché para entornos productivos. Los resultados muestran que el laboratorio cumple los requisitos definidos y puede emplearse como base reproducible para respuesta automatizada a ransomware.

---

### Índice de Figuras del Capítulo 4

| Figura    | Título                                          | Archivo                                    |
|-----------|-------------------------------------------------|--------------------------------------------|
| Figura 3 | Arquitectura General del Laboratorio SOAR      | Anexo F (F.2)                              |
| Figura 4 | Diagrama de Despliegue Docker Compose          | Anexo F (F.3)                              |
| Figura 5 | Estado de jobs de Cortex                       | `thesis/figures/cortex_job_status.png`            |
| Figura 6 | Resultados de MTTR (manual vs automatizado)    | `thesis/figures/Fig5_1_mttr_results.png`          |
| Figura 7a | Tiempos por componente del workflow           | `thesis/figures/mttr_by_phase.png`                |
| Figura 7b | Tasas de éxito por tipo de alerta             | `thesis/figures/GE3_success_rates.png`            |
| Figura 8a | Análisis de percentiles MTTR                  | `thesis/figures/GE2_percentiles.png`              |
| Figura 8b | Cumplimiento de umbrales                      | `thesis/figures/threshold_compliance.png`         |
| Figura 9 | Distribución de decisiones del playbook        | `thesis/figures/decision_distribution.png`        |
| Figura 10 | Distribución de mejoras por categoría          | `thesis/figures/Fig5_2_improvements_category.png` |

### Índice de Tablas del Capítulo 4

| Tabla    | Título                                          |
|----------|-------------------------------------------------|
| Tabla 4  | Matriz de Trazabilidad de Requisitos            |
| Tabla 5  | Estado de Cumplimiento de Requisitos            |
| Tabla 6  | Configuración de Recursos Docker                |
| Tabla 7  | Analyzers Cortex Configurados                   |
| Tabla 8  | Métricas del Dashboard de Grafana               |
| Tabla 9  | Cumplimiento de Objetivos del Experimento       |
| Tabla 10 | Resultados Experimentales Detallados            |
| Tabla 10b | Métricas Específicas del Sistema SOAR           |
| Tabla 11 | Análisis por Componente de Tiempo               |