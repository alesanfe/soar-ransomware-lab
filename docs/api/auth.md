---
id: DOC-AUTH
title: "1. Generar nueva API key desde TheHive UI"
description: "Todas las APIs requieren configuración de autenticación vía variables de entorno en `.env.full`:"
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
related: [DOC-CONTRACTS, DOC-03-API-AND-INTEGRATIONS, DOC-OVERVIEW-ENDPOINTS, DOC-INTEGRATIONS, DOC-25-EVAL-CORE-STACK, ADR-0010, RB-THEHIVE-DOWN, DOC-E2E-DOCKER]
tags: [explanation, general, api]
---

## Índice

- [Autenticación y autorización](#autenticación-y-autorización)
  - [Configuración de autenticación](#configuración-de-autenticación)
  - [Resumen de variables de entorno por API](#resumen-de-variables-de-entorno-por-api)
  - [Detalle de autenticación JWT de Lab API](#detalle-de-autenticación-jwt-de-lab-api)
  - [Ejemplos de uso](#ejemplos-de-uso)
    - [Flujo de integración de APIs](#flujo-de-integración-de-apis)
    - [Procedimientos Específicos de Rotación de API keys](#procedimientos-específicos-de-rotación-de-api-keys)
    - [Ejemplo completo de autenticación JWT](#ejemplo-completo-de-autenticación-jwt)
    - [Ejemplos de Error Handling para Cada API](#ejemplos-de-error-handling-para-cada-api)

## Autenticación y autorización

### Configuración de autenticación

Todas las APIs requieren configuración de autenticación vía variables de entorno en `.env.full`:

- API keys para servicios externos
- Tokens Bearer para webhooks
- `JWT_SECRET_KEY` (preferente) o `API_AUTH_SECRET` (legacy fallback) para firma/verificación JWT en Lab API
- `JWT_ALGORITHM` (default `HS256`) y `JWT_EXPIRATION_MINUTES` (default 60)
- `WEB_UI_USER` y `WEB_UI_PASSWORD` para `/auth/login`
- Tokens reservados para integraciones futuras (EDR, Firewall)

### Resumen de variables de entorno por API

Ver tabla completa en [3.3.3 Resumen de variables de entorno por API](contracts.md#resumen-de-variables-de-entorno-por-api).

### Detalle de autenticación JWT de Lab API

**`POST /auth/login`**

- **Body** (`LoginRequest`):
 ```json
 {"username": "admin", "password": "<WEB_UI_PASSWORD>"}
 ```
- **Response 200** (`LoginResponse`):
 ```json
 {"token": "eyJ0...", "message": "Login successful", "token_type": "Bearer"}
 ```
- **Errores**:
  - `401 Unauthorized`: credenciales incorrectas (`WEB_UI_USER` / `WEB_UI_PASSWORD`).
  - `500 Internal Server Error`: `JWT_SECRET_KEY`/`API_AUTH_SECRET` no configurado o error interno.

**`POST /auth/verify`**

- **Auth**: `Authorization: Bearer <token>`
- **Response 200** (`VerifyAuthResponse`):
 ```json
 {"valid": true, "user": {"user": "admin"}}
 ```
- **Errores**:
  - `401 Unauthorized`: token inválido, expirado o ausente.

> **Nota**: El token JWT contiene claims `sub` (usuario), `iat`, `exp` y `scope: access`. Tras rotar `JWT_SECRET_KEY` o `API_AUTH_SECRET`, los tokens emitidos previamente quedan inválidos; los clientes deben renovarlos llamando de nuevo a `/auth/login`.

### Ejemplos de uso

#### Flujo de integración de APIs

**Diagrama de Flujo de Integración de APIs:**

```mermaid
sequenceDiagram
 participant Sim as Simulador
 participant Shuffle as Shuffle Webhook
 participant Backend as Shuffle Backend
 participant TheHive as TheHive API
 participant Cortex as Cortex API
 participant MISP as MISP API
 participant LabAPI as Lab API

 Sim->>Shuffle: POST /api/v1/hooks/{workflow_id} (alert)
 Shuffle->>Backend: Reenvía alerta
 Backend->>TheHive: POST /api/v1/case (crear caso)
 TheHive-->>Backend: Case ID
 Backend->>Cortex: POST /api/analyzer/run (analyzers)
 Cortex-->>Backend: Resultados (score, verdict)
 Backend->>MISP: POST /events/add (enriquecimiento IoC)
 MISP-->>Backend: Evento creado
 Backend->>Backend: Decisión (score >= 80?)
 alt Score ≥ 80 or verdict malicioso
 Backend->>Backend: Acción de contención simulada
 Backend->>TheHive: PATCH /api/v1/case/{id} (InProgress)
 else Score < 80 and verdict benigno
 Backend->>TheHive: PATCH /api/v1/case/{id} (FalsePositive)
 end
 LabAPI->>Backend: GET /soar/status /metrics
```

**Pasos del flujo:**

1. **Ingestión de Alertas**: detecta actividad sospechosa o el simulador `src/soar_lab/simulator/simulate_alerts.py` genera alertas de prueba.
2. **Disparo de Workflow**: La alerta se envía al webhook de Shuffle configurado en `init_shuffle_webhook.py`.
3. **Creación de Caso**: Shuffle crea caso en TheHive con observables.
4. **Análisis de IoCs**: Cortex ejecuta analyzers sobre los observables.
5. **Enriquecimiento**: MISP recibe y enriquece IoCs cuando corresponde.
6. **Contención**: El playbook registra acciones de contención simuladas con estados `pending`, `executed` o `failed`.
7. **Observabilidad**: Lab API expone métricas, KPIs y estado de integraciones vía REST y WebSocket `/ws/logs`.

#### Procedimientos Específicos de Rotación de API keys

**Rotación de API keys para TheHive:**

```bash
# 1. Generar nueva API key desde TheHive UI
# Acceder a <http://localhost:8100/#/administration/users>
# Seleccionar usuario y generar nueva API key

# 2. Actualizar .env.full
nano .env.full
THEHIVE_API_KEY=<nueva_api_key>

# 3. Reiniciar servicios que usan TheHive
docker compose restart shuffle-backend shuffle-frontend

# 4. Verificar conexión
curl -H "Authorization: Bearer $THEHIVE_API_KEY" -X POST \
  -H "Content-Type: application/json" \
  -d '{"query":[{"_name":"listCase"},{"_name":"page","from":0,"to":10}]}' \
  <http://localhost:8100/api/v1/query>
```

**Rotación de API keys para Cortex:**

```bash
# 1. Generar nueva API key desde Cortex UI
# Acceder a <http://localhost:8101/#/management/users>
# Seleccionar usuario y generar nueva API key

# 2. Actualizar .env.full
nano .env.full
CORTEX_API_KEY=<nueva_api_key>

# 3. Actualizar TheHive con nueva key de Cortex
# Acceder a <http://localhost:8100/#/administration/organizations>
# Editar organización y actualizar Cortex API key

# 4. Reiniciar servicios
docker compose restart shuffle-backend

# 5. Verificar conexión
curl -H "Authorization: Bearer $CORTEX_API_KEY" <http://localhost:8101/api/analyzer>
```

**Rotación de Webhook Token de Shuffle:**

```bash
# 1. Generar nuevo token seguro
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# 2. Actualizar .env.full
nano .env.full
SIEM_WEBHOOK_TOKEN=<nuevo_token>

# 3. Verificar simulador SIEM
# El simulador lee SHUFFLE_WEBHOOK_URL o SIEM_WEBHOOK_TOKEN desde .env.full/webhook_info.json

# 4. Reiniciar Shuffle
docker compose restart shuffle-backend shuffle-frontend

# 5. Verificar webhook
curl -H "Authorization: Bearer $SIEM_WEBHOOK_TOKEN" <http://localhost:5001/api/v1/health>
```

**Rotación de JWT Secret para Lab API:**

```bash
# 1. Generar nuevo secret seguro
python3 -c "import secrets; print(secrets.token_urlsafe(64))"

# 2. Actualizar .env.full
nano .env.full
API_AUTH_SECRET=<nuevo_secret>

# 3. Reiniciar Lab API
docker compose restart api

# 4. Regenerar todos los tokens JWT existentes
# Los usuarios deben hacer login nuevamente

# 5. Verificar
curl -X POST <http://localhost:8000/auth/login> -d '{"username":"admin","password":"<WEB_UI_PASSWORD>"}'
```

#### Ejemplo completo de autenticación JWT

**Swagger / OpenAPI:** La interfaz interactiva de documentación se encuentra en:

- Directo: `<http://localhost:8000/docs`> y `<http://localhost:8000/redoc`>
- Vía Nginx: `<https://soar.local/api/docs`> y `<https://soar.local/api/redoc`>

**Ejemplo de login y uso con `curl`:**

```bash
# 1. Login y guardar token
TOKEN=$(curl -s -X POST <http://localhost:8000/auth/login> \
 -H "Content-Type: application/json" \
 -d '{"username":"admin","password":"<WEB_UI_PASSWORD>"}' | \
 python -c "import sys, json; print(json.load(sys.stdin).get('token',''))")

# 2. Verificar token
curl -X POST <http://localhost:8000/auth/verify> \
 -H "Authorization: Bearer $TOKEN"

# 3. Llamar a un endpoint protegido (ejemplo: health no requiere auth; kpis tampoco requiere auth)
# Para endpoints JWT-protegidos:
curl -X GET <http://localhost:8000/<endpoint-protegido>> \
 -H "Authorization: Bearer $TOKEN"
```

**Consideraciones:**

- El token incluye claims `sub`, `iat`, `exp` y `scope: access`.
- El algoritmo por defecto es `HS256` y el secreto se lee de `JWT_SECRET_KEY` (preferente) o `API_AUTH_SECRET` (fallback).
- Tras rotar el secreto, los tokens emitidos previamente quedan inválidos.

#### Ejemplos de Error Handling para Cada API

**Error Handling para TheHive API:**

```python
import requests
from requests.exceptions import RequestException

def create_thehive_case(alert_data):
    try:
        response = requests.post(
            f"<http://localhost:{THEHIVE_HTTP_PORT}/api/v1/case">,
            headers={"Authorization": f"Bearer {THEHIVE_API_KEY}"},
            json=alert_data,
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if response.status_code == 401:
            raise Exception("TheHive API key inválida o expirada")
        elif response.status_code == 403:
            raise Exception("Permisos insuficientes en TheHive")
        elif response.status_code == 409:
            raise Exception("El caso ya existe")
        else:
            raise Exception(f"Error HTTP {response.status_code}: {response.text}")
    except requests.exceptions.Timeout:
        raise Exception("Timeout al conectar con TheHive")
    except requests.exceptions.ConnectionError:
        raise Exception("TheHive no está disponible")
    except RequestException as e:
        raise Exception(f"Error de conexión con TheHive: {str(e)}")
```

**Error Handling para Cortex API:**

```python
def run_cortex_analyzer(analyzer_id, data_type, data):
    try:
        response = requests.post(
            f"<http://localhost:{CORTEX_HTTP_PORT}/api/analyzer/run">,
            headers={"Authorization": f"Bearer {CORTEX_API_KEY}"},
            json={"analyzerId": analyzer_id, "dataType": data_type, "data": data},
            timeout=60
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if response.status_code == 401:
            raise Exception("Cortex API key inválida")
        elif response.status_code == 400:
            raise Exception("Payload inválido para analyzer")
        elif response.status_code == 429:
            raise Exception("Límite de analyzers concurrentes alcanzado")
        else:
            raise Exception(f"Error HTTP {response.status_code}: {response.text}")
    except requests.exceptions.Timeout:
        raise Exception("Timeout en ejecución de analyzer")
    except requests.exceptions.ConnectionError:
        raise Exception("Cortex no está disponible")
```

**Error Handling para Shuffle Webhook:**

```python
def send_alert_to_shuffle(alert_data):
    try:
        response = requests.post(
            f"<http://localhost:{SHUFFLE_API_PORT}/api/v1/hooks/{WORKFLOW_ID}">,
            headers={"Authorization": f"Bearer {SIEM_WEBHOOK_TOKEN}"},
            json=alert_data,
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if response.status_code == 401:
            raise Exception("Webhook token inválido")
        elif response.status_code == 404:
            raise Exception("Workflow ID no encontrado")
        elif response.status_code == 413:
            raise Exception("Payload excede tamaño máximo (64KB)")
        else:
            raise Exception(f"Error HTTP {response.status_code}: {response.text}")
    except requests.exceptions.Timeout:
        raise Exception("Timeout al enviar alerta a Shuffle")
    except requests.exceptions.ConnectionError:
        raise Exception("Shuffle webhook no está disponible")
```

**Error Handling para Lab API:**

```python
def execute_lab_tests(category):
    try:
        # Primero obtener JWT token
        auth_response = requests.post(
            f"<http://localhost:{API_PORT}/auth/login">,
            json={"username": "admin", "password": "<WEB_UI_PASSWORD>"},
            timeout=10
        )
        auth_response.raise_for_status()
        token = auth_response.json().get("token")

        # Ejecutar tests con token
        response = requests.post(
            f"<http://localhost:{API_PORT}/tests/run">,
            headers={"Authorization": f"Bearer {token}"},
            json={"category": category},
            timeout=300
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if response.status_code == 401:
            raise Exception("Credenciales de Lab API inválidas")
        elif response.status_code == 403:
            raise Exception("Permisos insuficientes para ejecutar tests")
        else:
            raise Exception(f"Error HTTP {response.status_code}: {response.text}")
    except requests.exceptions.Timeout:
        raise Exception("Timeout en ejecución de tests")
    except requests.exceptions.ConnectionError:
        raise Exception("Lab API no está disponible")
```