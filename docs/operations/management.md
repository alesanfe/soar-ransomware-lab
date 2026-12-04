---
id: DOC-MANAGEMENT
title: "1.4.0"
description: "`apps/web-management` es el dashboard web central del SOAR Ransomware Lab. Se sirve a través de Nginx en"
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
related: [DOC-03-API-AND-INTEGRATIONS, DOC-02-ARCHITECTURE, DOC-04-OPERATIONS, DOC-CONFIGURATION, DOC-CONFIGURATION-OPS, DOC-ANNEX-CONFIGURATION, DOC-INFRASTRUCTURE, DOC-BACKUP-RESTORE]
tags: [explanation, general, operations]
---

## Índice

- [Gestión web](#gestión-web)
  - [1. Resumen](#1-resumen)
  - [2. Acceso](#2-acceso)
  - [3. Funcionalidades principales](#3-funcionalidades-principales)
  - [4. Autenticación y flujo WebSocket](#4-autenticación-y-flujo-websocket)
  - [Llamadas a la API](#llamadas-a-la-api)
  - [Manejo del token](#manejo-del-token)
  - [WebSocket de logs (`/ws/logs`)](#websocket-de-logs-wslogs)
  - [Seguridad del front](#seguridad-del-front)
  - [5. Requisitos previos](#5-requisitos-previos)
  - [6. Solución de problemas](#6-solución-de-problemas)
  - [7. Referencias](#7-referencias)
- [Manual CLI](#manual-cli)
  - [1. Resumen](#1-resumen-1)
  - [2. Instalación del comando](#2-instalación-del-comando)
  - [3. Comandos disponibles](#3-comandos-disponibles)
  - [`soar-lab version`](#soar-lab-version)
  - [`soar-lab api`](#soar-lab-api)
  - [`soar-lab generate-iocs`](#soar-lab-generate-iocs)
  - [`soar-lab generate-secrets`](#soar-lab-generate-secrets)
  - [Uso seguro de `generate-secrets --env`](#uso-seguro-de-generate-secrets---env)
  - [4. Uso típico](#4-uso-típico)
  - [Simulador de alertas (`simulate_alerts.py`)](#simulador-de-alertas-simulate_alertspy)
  - [5. Referencias](#5-referencias)

## Gestión web

### 1. Resumen

`apps/web-management` es el dashboard web central del SOAR Ransomware Lab. Se sirve a través de Nginx en
`<https://soar.local`> (puertos 80/443) y, de forma directa, en `<http://localhost:8085`>.

### 2. Acceso

| Modo | URL | Credenciales |
| --- | --- | --- |
| Via Nginx (recomendado) | `<https://soar.local`> | `admin` / `WEB_UI_PASSWORD` (`.env.full`) |
| Directo | `<http://localhost:${WEB_UI_PORT:-8085}`> | `admin` / `WEB_UI_PASSWORD` (`.env.full`) |

> Requisito: tener `soar.local` resuelto a `127.0.0.1` en `/etc/hosts` o `C:\Windows\System32\drivers\etc\hosts`.

El SPA usa rutas relativas (`const API_BASE = '/api'`) para funcionar tanto por puerto directo como detrás de Nginx. Nginx expone el Lab API bajo el subpath `/api/`.

### 3. Funcionalidades principales

- **Estado de servicios**: tabla con salud de cada contenedor, basada en `GET /services/status` de la API.
- **Métricas del host**: CPU, memoria y disco (`GET /analytics/metrics`).
- **KPIs del laboratorio**: MTTR, detecciones, histogramas (`GET /analytics/kpis` y `GET /analytics/kpis/aggregated`).
- **Tests**: lanzar suites de pruebas desde el navegador (`POST /tests/run`) con categoría `unit`, `integration`, `e2e`, `smoke`, `all`.
- **Backups**: crear (`POST /backup/create`) y restaurar (`POST /backup/restore`) backups con un nombre.
- **Logs en tiempo real**: WebSocket `/ws/logs` que transmite logs del contenedor `soar_api`.
- **Acciones de contención**: registro de acciones simuladas `pending`, `executed`, `failed`.

### 4. Autenticación y flujo WebSocket

La aplicación web (`apps/web-management/script.js`) implementa un SPA que se autentica contra la Lab API.

### Llamadas a la API

- **Base URL**: `const API_BASE = '/api'` (ruta relativa). Esto funciona cuando el SPA se sirve a través de Nginx (`<https://soar.local`>), que enruta `/api/` al contenedor `soar_api:8000`.
- **URLs exactas** usadas por el front:
  - Login: `POST /api/auth/login` con `{username, password}`
  - Verificar token: `POST /api/auth/verify` con `Authorization: Bearer <token>`
  - Métricas: `GET /api/analytics/metrics`
  - KPIs: `GET /api/analytics/kpis`
  - Estado de servicios: `GET /api/services/status`
  - Lanzar tests: `POST /api/tests/run`
  - Backups: `POST /api/backup/create`, `POST /api/backup/restore`, `GET /api/backup/list`
- **Acceso directo por `<http://localhost:8085`**:> Nginx no está en medio, por lo que `/api` no se enruta automáticamente a `soar_api`. Se recomienda acceder a través de `<https://soar.local`> para que las rutas relativas funcionen correctamente.

### Manejo del token

- Tras un login exitoso, el front almacena `data.token` en `localStorage` como `auth_token`.
- Cada petición a la API incluye la cabecera `Authorization: Bearer <auth_token>` a través de `getAuthHeaders`.
- Al cargar la página, `checkAuthStatus` envía el token a `POST /api/auth/verify`. Si el token es inválido o ha expirado, se elimina de `localStorage` y se vuelve a la pantalla de login.
- `logout` elimina `auth_token` y detiene las actualizaciones periódicas.

### WebSocket de logs (`/ws/logs`)

- **URL construida dinámicamente**:
 ```javascript
 const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
 const wsUrl = `${protocol}//${window.location.host}/api/ws/logs`;
 ```
- La conexión se abre al pulsar el botón *Start Live Logs* y se cierra al pulsar *Stop Live Logs*.
- `ws.onmessage` recibe entradas JSON del log parser y las añade a la interfaz.
- `ws.onerror` y `ws.onclose` muestran un mensaje de error y resetean el botón a *Start Live Logs*.
- **Reconexión**: actualmente no existe reconexión automática; si el WebSocket se cierra, el usuario debe volver a pulsar *Start Live Logs*. Si se desea reconexión automática, implementar un backoff exponencial en `startWebSocketLogs`.

### Seguridad del front

- El token JWT reside en `localStorage`, por lo que una vulnerabilidad XSS podría comprometer la sesión. El frontend no almacena contraseñas.
- Se recomienda servir siempre la web-management a través de Nginx con HTTPS (`<https://soar.local`>).

### 5. Requisitos previos

- Todos los servicios levantados con `make up`.
- La API en `<http://localhost:8000`> (o por Nginx `<https://soar.local/api/`>) debe estar saludable.
- Variables `API_AUTH_SECRET`, `WEB_UI_USER` y `WEB_UI_PASSWORD` en `.env.full`.

### 6. Solución de problemas

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| `ERR_CONNECTION_REFUSED` en `<https://soar.local`> | Nginx no arrancó o `soar.local` no está en hosts | `docker compose ps nginx`; añadir `127.0.0.1 soar.local` |
| Login incorrecto | Contraseña distinta a `.env.full` | Actualizar `WEB_UI_PASSWORD` y reiniciar `web-management` |
| Logs vacíos | WebSocket cerrado o API no inyectó `websocket_manager` | Verificar `docker logs soar_api` |
| Tests no devuelven resultado | `test_runner` no disponible o contenedor sin tests | Revisar `pytest` en contenedor `soar_api` |
| Métricas a 0 | `system_metrics` no configurado | Verificar que `psutil` esté instalado y `system_metrics` esté en `CompositionRoot` |

### 7. Referencias

- [Especificación de APIs](../03-api-and-integrations.md)
- [Arquitectura general](../02-architecture.md)
- [Composition Root](../02-architecture.md)

## Manual CLI

### 1. Resumen

El proyecto expone el comando nativo `soar-lab` como entry point del paquete Python. Permite arrancar la API de gestión,
generar IOCs simulados y generar secretos seguros sin depender de los contenedores Docker.

### 2. Instalación del comando

Desde el directorio raíz del repositorio con Python 3.11+:

```bash
python -m pip install -e .
```

Esto registra el comando `soar-lab` (definido en `pyproject.toml` como
`soar-lab = "soar_lab.interfaces.api.cli:main"`).

> **Ruta canónica:** La implementación real del CLI está en `src/soar_lab/interfaces/api/cli.py`.
> `src/soar_lab/interfaces/api/cli.py` es un re-export de compatibilidad; `pyproject.toml` apunta a la ruta canónica.
> En la documentación y en dependencias internas se debe referir siempre a `src/soar_lab/interfaces/api/cli.py`.

### 3. Comandos disponibles

### `soar-lab version`

Muestra la versión del paquete.

```bash
soar-lab version
# 1.4.0
```

### `soar-lab api`

Arranca el servidor de management API con el `CompositionRoot` completo.

```bash
soar-lab api --host 0.0.0.0 --port 8000
```

- Equivalente a `uvicorn soar_lab.interfaces.api.composition:create_app --host 0.0.0.0 --port 8000 --factory`.
- Requiere que las variables de entorno o `.env.full` tengan los valores necesarios.

### `soar-lab generate-iocs`

Genera un paquete de IOCs simulados.

```bash
# Imprimir por pantalla (JSON)
soar-lab generate-iocs --count 10

# Guardar a fichero JSON
soar-lab generate-iocs --count 20 --output runtime/results/iocs.json

# Valores por defecto:
# - count = 5
# - output = stdout si no se especifica
```

**Formatos y destino:**

- El comando imprime un objeto JSON con hashes, IPs, dominios y URLs simulados.
- Se recomienda guardar la salida bajo `runtime/results/` o un directorio temporal para tests.
- El nombre del fichero debe seguir el patrón `iocs_<entorno>_<fecha>.json` en entornos compartidos.

**Limpieza y reproducibilidad:**

- No existe parámetro `--seed` en la CLI actualmente. Las IPs, dominios y URLs se generan con
 `random` no inicializado, por lo que las ejecuciones sucesivas producen resultados distintos.
- Los hashes simulados (benignos/maliciosos) usan un contador interno: `malicious_0`, `benign_0`, etc.
 Si se necesita reproducibilidad, invocar `SimulatedIOCGenerator` directamente con `seed` desde un
 script propio o añadir `random.seed` antes de la llamada.
- Eliminar los IOCs generados cuando finalicen las pruebas para evitar datos obsoletos en `runtime/results/`.

### `soar-lab generate-secrets`

Genera secretos seguros para el laboratorio.

```bash
# Formato JSON legible
soar-lab generate-secrets --output secrets.json

# Formato .env (listo para copiar a .env.full)
# Redirigir a un fichero, NUNCA mostrar en terminal compartida
soar-lab generate-secrets --env > .env.full

# Ejemplo de salida .env
# ELASTIC_PASSWORD=<random>
# SHUFFLE_DEFAULT_PASSWORD=<random>
# SHUFFLE_DEFAULT_APIKEY=<random>
# THEHIVE_SECRET=<random>
# THEHIVE_API_KEY=<random>
# CORTEX_SECRET=<random>
# CORTEX_API_KEY=<random>
# SIEM_WEBHOOK_TOKEN=<random>
# EDR_SIM_TOKEN=<random>
# FIREWALL_SIM_TOKEN=<random>
# POSTGRES_PASSWORD=<random>
# REDIS_PASSWORD=<random>
# JWT_SECRET_KEY=<random>
# JWT_EXPIRATION_MINUTES=60
# JWT_ALGORITHM=HS256
```

### Uso seguro de `generate-secrets --env`

1. **Destino**: redirigir siempre la salida a un fichero, por ejemplo `.env.full`:
 ```bash
 soar-lab generate-secrets --env > .env.full
 ```
2. **Permisos**: restringir acceso al fichero generado:
 ```bash
 chmod 600 .env.full
 ```
3. **No exponer en terminal**: no ejecutar `soar-lab generate-secrets --env` en logs de CI, capturas de pantalla o sesiones compartidas sin redirección.
4. **Validación posterior**:
 ```bash
 grep -E 'JWT_SECRET_KEY|ELASTIC_PASSWORD|SHUFFLE_DEFAULT_APIKEY' .env.full
 ```
 El fichero debe contener valores aleatorios de 32-64 caracteres y no contener literales como `change-me` o `CHANGE_ME`.
5. **No versionar**: asegurar que `.env.full`, `secrets.json` y cualquier otro artefacto con credenciales estén en `.gitignore`.

> **Atención:** El modo `--env` genera `JWT_SECRET_KEY`, `JWT_EXPIRATION_MINUTES` y `JWT_ALGORITHM`.
> La variable `API_AUTH_SECRET` es un fallback legacy; preferir `JWT_SECRET_KEY`.
> Nunca se deben commitear esos valores.

### 4. Uso típico

1. Generar credenciales iniciales:

 ```bash
 soar-lab generate-secrets --env > .env.full
 ```

2. Ajustar el resto de variables de entorno (puertos, hosts, nombres de proyecto).

3. Levantar el stack:

 ```bash
 make up
 ```

4. (Opcional) Arrancar la API manualmente para depuración:

 ```bash
 soar-lab api --host 0.0.0.0 --port 8000
 ```

### Simulador de alertas (`simulate_alerts.py`)

El simulador genera alertas de ransomware de prueba y las envía al webhook de Shuffle. No requiere una VM Windows real.

```bash
# Desde dentro del contenedor / red Docker (valor por defecto del script)
PYTHONPATH=src python -m soar_lab.simulator.simulate_alerts --count 5 --delay 2

# Desde el host apuntando al webhook expuesto
PYTHONPATH=src python -m soar_lab.simulator.simulate_alerts \
 --count 10 \
 --delay 1 \
 --webhook <http://localhost:5001/api/v1/hooks/<workflow_id>>
```

- La URL se resuelve automáticamente desde `SHUFFLE_WEBHOOK_URL`, `SIEM_WEBHOOK_TOKEN` o `webhook_info.json`.
- Internamente usa `<http://shuffle-backend:5001/api/v1/hooks/<workflow_id>>`.
- Desde el host expuesto se usa el puerto `5001`, **no** `8081` (ese es la UI de Shuffle).

**Payload generado por el simulador (ejemplo):**

```json
{
 "alert_id": "SIM-WIN-0001",
 "timestamp": "2026-07-18T00:00:00Z",
 "severity": "critical",
 "classification": "malicious",
 "src_ip": "185.220.101.42",
 "dst_ip": "192.168.56.10",
 "description": "Ransomware WannaCry detectado",
 "file_hash": "d41d8cd98f00b204e9800998ecf8427e",
 "process_name": "encryptor.exe",
 "host": "victima-windows-sim",
 "source": "windows_defender_sim",
 "MITRE": "T1486"
}
```

> El workflow de Shuffle (`init_shuffle_webhook.py`) normaliza estos campos al modelo `RansomwareAlert` esperado por la API.

### 5. Referencias

- [Especificación de APIs](../03-api-and-integrations.md)
- [Composition Root](../02-architecture.md)
- `../src/soar_lab/interfaces/api/cli.py`