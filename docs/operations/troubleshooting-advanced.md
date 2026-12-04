---
id: DOC-TROUBLESHOOTING-ADVANCED
title: "Troubleshooting — advanced diagnostics, performance & CI"
description: "Extraído de `operations/troubleshooting.md` (cola del documento). Índice en `troubleshooting.md`."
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
related: [DOC-CONFIGURATION-OPS, DOC-06-PROJECT-MANAGEMENT, DOC-04-OPERATIONS, DOC-CONFIGURATION, DOC-ANNEX-CONFIGURATION, DOC-INFRASTRUCTURE, DOC-MANAGEMENT, DOC-BACKUP-RESTORE]
tags: [explanation, general, operations]
---

## Índice

- [Problemas de rendimiento](#problemas-de-rendimiento)
- [Tiempo de respuesta excesivo](#tiempo-de-respuesta-excesivo)
- [Alto uso de CPU/Memoria](#alto-uso-de-cpumemoria)
- [MISP lento en arranque](#misp-lento-en-arranque)
- [Recursos de soporte](#recursos-de-soporte)
- [Logs de servicios](#logs-de-servicios)
- [Comandos de diagnóstico](#comandos-de-diagnóstico)
- [Documentación oficial](#documentación-oficial)
- [Puerto o URL incorrecto para acceder a un servicio](#puerto-o-url-incorrecto-para-acceder-a-un-servicio)
- [Diagnóstico de Nginx, certificados, `hosts`, DNS Docker y WebSockets](#diagnóstico-de-nginx-certificados-hosts-dns-docker-y-websockets)
- [Recuperación de mappings e índices con advertencia de pérdida de datos](#recuperación-de-mappings-e-índices-con-advertencia-de-pérdida-de-datos)
- [Validación de credenciales con `make validate-credentials`](#validación-de-credenciales-con-make-validate-credentials)
- [Problemas de CI/CD](#problemas-de-cicd)
- [Tests fallan por servicios no listos, recursos insuficientes o Docker Desktop](#tests-fallan-por-servicios-no-listos-recursos-insuficientes-o-docker-desktop)
- [4. Validación](#4-validación)
- [Verificación](#verificación)
- [Criterios de aceptación](#criterios-de-aceptación)
- [Evidencias](#evidencias)
- [5. Problemas](#5-problemas)
  - [Validación de servicios Docker (FASE 3)](#validación-de-servicios-docker-fase-3)
    - [Elasticsearch mapping error en Shuffle](#elasticsearch-mapping-error-en-shuffle)
    - [TheHive conector Cortex error](#thehive-conector-cortex-error)
    - [Orborus healthcheck endpoint](#orborus-healthcheck-endpoint)
    - [Shuffle frontend y web management connectivity](#shuffle-frontend-y-web-management-connectivity)
    - [API autenticación JWT](#api-autenticación-jwt)
    - [MISP HTTPS puerto no mapeado](#misp-https-puerto-no-mapeado)
    - [Promtail health endpoint](#promtail-health-endpoint)
    - [Shuffle healthcheck deshabilitado](#shuffle-healthcheck-deshabilitado)
  - [Limitaciones](#limitaciones)
  - [Riesgos y recomendaciones](#riesgos-y-recomendaciones)
- [6. Referencias](#6-referencias)

## Problemas de rendimiento

## Tiempo de respuesta excesivo

**Síntoma:**
Playbook E2E tarda más de 180s (p90).

**Diagnóstico:**
Medir tiempos por paso del workflow y revisar uso de recursos.

**Causa:**
Demasiados analyzers activos, analyzers lentos/online, recursos insuficientes o timeout corto.

**Solución:**
- Reducir número de analyzers activos.
- Priorizar analyzers offline (DShield_lookup_1_0, Mnemonic_pDNS_Public_3_0).
- Aumentar timeout en configuración de Cortex.
- Verificar uso de recursos del host.

**Verificación:**
Re-ejecutar el playbook E2E y comprobar que el p90 es menor a 180s.

## Alto uso de CPU/Memoria

**Síntoma:**
Host se vuelve lento o inestable.

**Diagnóstico:**
Revisar consumo de recursos por contenedor.

```bash
docker stats
```

**Causa:**
Contenedores sin límites, servicios ineficientes o recursos insuficientes del host.

**Solución:**
- Verificar uso de recursos por contenedor.
- Ajustar límites de recursos en `infra/docker/compose/docker-compose*.yml`.
- Desactivar servicios no críticos.
- Aumentar recursos del host si es posible.

**Verificación:**
El host y los contenedores clave mantienen uso de CPU/memoria dentro de umbrales aceptables.

## MISP lento en arranque

**Síntoma:**
MISP tarda más de 3 minutos en iniciar.

**Diagnóstico:**
Revisar logs y estado de salud del contenedor MISP.

**Causa:**
MISP realiza inicializaciones pesadas (base de datos, workers) en el primer arranque.

**Solución:**
- Este comportamiento es conocido y documentado.
- `depends_on: condition: service_healthy` configurado.
- Esperar a que MISP esté healthy antes de ejecutar workflows.
- Documentado en README.md.

**Verificación:**
Comprobar `docker ps` y el healthcheck de MISP; ejecutar workflows una vez esté `healthy`.

## Recursos de soporte

## Logs de servicios

```bash
# Ver logs de todos los servicios
docker logs soar_thehive
docker logs soar_cortex
docker logs soar_shuffle_backend
docker logs soar_orborus
docker logs soar_elasticsearch
docker logs soar_misp
```

## Comandos de diagnóstico

```bash
# Ver estado de contenedores
docker ps -a

# Ver uso de recursos
docker stats

# Ver redes Docker
docker network ls
docker network inspect soar_net

# Ver volúmenes Docker
docker volume ls
```

## Documentación oficial

- **Docker**: <https://docs.docker.com/>
- **Shuffle**: <https://shuffler.io/docs>
- **TheHive**: <https://docs.strangebee.com/thehive/>
- **Cortex**: <https://docs.strangebee.com/cortex/>
- **MISP**: <https://www.misp-project.org/documentation/>
- **Elasticsearch**: <https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html>

## Puerto o URL incorrecto para acceder a un servicio

**Síntoma:**
Al acceder a un servicio se obtiene `404`, `ERR_CONNECTION_REFUSED` o se redirige a una página inesperada; no está claro si usar `<http://localhost:<puerto>>` o `<https://soar.local/<ruta>>`.

**Diagnóstico:**
Comprobar en la matriz canónica de puertos la URL y el acceso vía Nginx para el servicio concreto.

**Causa:**
Algunas UIs (Shuffle, MISP, Grafana, Docs Site Dashboard) no soportan subpath y deben accederse directamente por puerto; otras (Web Management, Lab API, TheHive, Cortex, Shuffle Backend) están proxyadas por Nginx bajo `/`, `/api/`, `/thehive/`, `/cortex/` y `/shuffle-api/`.

**Solución:**
Consultar la tabla canónica en [3.3 Puertos y URLs](configuration-ops.md#puertos-y-urls) (fuente de verdad) y las variables de entorno en `.env.full`. Usar:
- `<https://soar.local`> para Web Management y subpaths proxyados.
- `<http://localhost:<puerto>>` para servicios que no soportan subpath o para diagnóstico directo.
- Para comunicación entre contenedores, usar el nombre del servicio (`api`, `thehive`, `cortex`, `shuffle-backend`, `elasticsearch`, etc.) en `soar_net`.

**Verificación:**
Desde el host probar cada URL esperada y comprobar que devuelve código `2xx` / login.

---

## Diagnóstico de Nginx, certificados, `hosts`, DNS Docker y WebSockets

**Síntoma:**
- `<https://soar.local`> no resuelve o muestra `ERR_CERT_AUTHORITY_INVALID` / `NET::ERR_CERT_COMMON_NAME_INVALID`.
- Peticiones a la API desde `<http://localhost:8085`> devuelven `CORS error`.
- Workflows de Shuffle fallan con `Connection refused` o `No route to host` hacia `shuffle-backend`, `elasticsearch`, `thehive` o `misp`.
- Conexiones WebSocket se cierran inmediatamente.

**Diagnóstico:**
```bash
# Validez de configuración de nginx
docker exec soar_nginx nginx -t

# Logs de nginx
docker logs soar_nginx

# Resolución DNS de los servicios en la red Docker
docker network inspect soar_net

# Resolución desde dentro de un contenedor
docker exec soar_api getent hosts shuffle-backend
docker exec soar_api getent hosts elasticsearch

# Prueba manual HTTPS con certificado autofirmado
curl -k -I <https://soar.local>

# Prueba WebSocket con Upgrade/Connection
curl -k -i -N \
 -H "Upgrade: websocket" \
 -H "Connection: Upgrade" \
 -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" \
 -H "Sec-WebSocket-Version: 13" \
 <https://soar.local/api/v1/health>
```

**Causa:**
- `soar.local` no está en el archivo `hosts` del sistema operativo.
- El certificado autofirmado de `infra/docker/config/nginx/ssl/soar.local.crt` no ha sido aceptado por el navegador.
- La configuración de `nginx` no transmite correctamente las cabeceras `Upgrade` y `Connection` para WebSocket.
- Un contenedor no está en `soar_net` o el nombre de servicio no se resuelve.

**Solución:**
1. Añadir a `hosts`:
 ```text
 127.0.0.1 soar.local
 ```
  - Windows: `C:\Windows\System32\drivers\etc\hosts`
  - Linux/macOS: `/etc/hosts`
2. Instalar o aceptar el certificado autofirmado. El par de claves se encuentra en `infra/docker/config/nginx/ssl/` (`soar.local.crt` / `soar.local.key`).
3. Validar que `nginx.conf` incluye `proxy_set_header Upgrade $http_upgrade;` y `proxy_set_header Connection "upgrade";` en los bloques que requieren WebSocket.
4. Aumentar timeouts si las conexiones WebSocket son cerradas por inactividad:
 ```nginx
 proxy_read_timeout 300s;
 proxy_connect_timeout 10s;
 proxy_send_timeout 300s;
 ```
5. Para CORS, verificar que la variable `CORS_ORIGINS` del contenedor `api` incluye los orígenes utilizados (`<http://localhost:8085`>, `<http://localhost:8086`>, etc.).

**Verificación:**
- `curl -k -I <https://soar.local`> devuelve `HTTP/2 200` (o `HTTP/1.1 200`) sin errores SSL.
- `docker exec soar_api getent hosts shuffle-backend` devuelve una IP.
- El test de WebSocket llega al backend sin cortes de conexión.

---

## Recuperación de mappings e índices con advertencia de pérdida de datos

**Síntoma:**
- Dashboard de KPI vacío o métricas sin datos.
- Error `mapper_parsing_exception` o campos con tipo erróneo en Elasticsearch/OpenSearch.
- El índice `workflowexecution-000001` o `soar-metrics` tiene un mapping incompatible.

**Diagnóstico:**
```bash
# Listar índices
curl -s <http://localhost:8200/_cat/indices?v>

# Revisar mapping de soar-metrics
curl -s <http://localhost:8200/soar-metrics/_mapping> | python3 -m json.tool

# Logs relevantes
docker logs soar_shuffle_backend | grep -i "mapper\|mapping\|error"
```

**Causa:**
El índice se creó automáticamente con un mapping erróneo (p. ej., `mttr_seconds` como `object` en lugar de `float`, falta `@timestamp`) o un alias apunta a una versión antigua. El `auto_create_index` de Elasticsearch/OpenSearch acepta el primer documento recibido como esquema.

**Solución:**

> **ADVERTENCIA**: eliminar un índice borra todos sus documentos. Siempre realizar un backup (`make backup` o copiar los snapshots) antes de reconstruir.

1. Hacer backup:
 ```bash
 make backup
 ```
2. Eliminar el índice/alias conflictivo (ejemplo con `soar-metrics`):
 ```bash
 # En Linux/macOS desde el contenedor api o host
 curl -X DELETE <http://localhost:8200/soar-metrics>
 ```
3. Recrear el índice con el mapping correcto:
 ```bash
 docker exec soar_api python /app/scripts/setup/init_shuffle_webhook.py
 ```
 O para Cortex (índice ES corrupto) re-ejecutar su init correspondiente;
 TheHive 5 no usa Elasticsearch (storage embebido — para un bootstrap
 limpio recrear los volúmenes `thehive_data`/`thehive_index`/`thehive_files`
 y ejecutar `init_thehive.py`).
4. Si el problema es solo réplicas en un clúster de un nodo, reconfigurar:
 ```bash
 docker exec soar_api python /app/scripts/setup/configure_es.py
 ```

**Verificación:**
- `curl -s <http://localhost:8200/_cat/indices`> muestra el índice recreado y `health` green/yellow.
- El mapping correcto aparece en `soar-metrics/_mapping` (por ejemplo, `mttr_seconds` tipo `float` y `@timestamp` tipo `date`).
- Grafana/Shuffle muestra datos tras reejecutar los workflows.

---

## Validación de credenciales con `make validate-credentials`

**Síntoma:**
Tras un `make reset` / `make up`, accesos a TheHive, Cortex, Grafana o Shuffle devuelven `401 Unauthorized` o las pruebas E2E fallan por credenciales incorrectas.

**Diagnóstico:**
El target `validate-credentials` compara los valores de `.env.full` con los valores por defecto declarados en los `docker-compose.*.yml` y los scripts Python.

```bash
# Ejecutar desde la raíz del repositorio (Windows)
make validate-credentials
# o, en Linux/macOS:
make validate-credentials
```

**Causa:**
`make reset` borra volúmenes y regenera credenciales internas, pero `.env.full` conserva los valores antiguos. Los scripts y contenedores inician con los valores de `.env.full`, mientras que servicios como TheHive o Grafana crean sus propios secretos internos si el volumen de datos es nuevo.

**Solución:**
1. Ejecutar `make validate-credentials` antes y después de un reset.
2. Si detecta discrepancias:
  - Asegurar que `.env.full` contiene las credenciales actualizadas.
  - Restaurar credenciales previamente preservadas:
 ```bash
 docker exec soar_api python /app/scripts/setup/preserve_credentials.py
 make reset
 make up
 docker exec soar_api python /app/scripts/setup/restore_credentials.py
 ```
3. Regenerar un servicio concreto si es necesario:
  - TheHive: `docker exec soar_api python /app/scripts/setup/init_thehive.py`
  - Cortex: `docker exec soar_api python /app/scripts/setup/reset_cortex.py`

**Verificación:**
`make validate-credentials` finaliza sin errores y se puede acceder a TheHive/Grafana/Shuffle con las credencias definidas en `.env.full`.

---

## Problemas de CI/CD

El workflow `.github/workflows/ci.yml` ejecuta `markdownlint`, `lychee`, `scripts/ci/docs_quality.py`, la validación del contrato OpenAPI y `pytest --collect-only`. `vale.yml` ejecuta Vale con `fail_on_error: false` (arranque progresivo).

**Síntoma:**

- El job `docs-quality` falla en GitHub Actions.
- `make docs-lint` devuelve errores.
- Se reciben reportes de Vale, enlaces rotos o discrepancias en OpenAPI.

**Diagnóstico:**

```bash
# Ejecutar localmente los mismos controles que CI
make docs-lint

# O paso a paso:
npx markdownlint-cli2 "docs/**/*.md" --config .markdownlint.json || true
lychee --offline docs/ README.md CONTRIBUTING.md
python scripts/ci/terminology_check.py docs/
python -m pytest tests/integration/test_openapi_spec_sync.py -v
python scripts/ci/docs_quality.py
python -m pytest --collect-only -q
vale docs/
```

**Causas comunes:**

- Markdown con líneas excesivamente largas, espacios al final de línea o encabezados desnivelados (`markdownlint`).
- Enlaces relativos rotos por renombrado de archivos (`lychee`).
- Términos no permitidos por el proyecto (`terminology_check.py`).
- `docs/03-api-and-integrations.md` desincronizado respecto a la implementación FastAPI (`test_openapi_spec_sync.py`).
- Bloques Mermaid mal cerrados o patrones prohibidos en documentación (`scripts/ci/docs_quality.py`).
- Errores de import o clases de utilidad sin `__test__ = False` (`pytest --collect-only`).

**Solución:**

1. Corregir advertencias de `markdownlint`; mantener líneas dentro del límite configurado.
2. Actualizar enlaces rotos reportados por `lychee`.
3. Ejecutar `python scripts/ci/docs_quality.py` y corregir bloques Mermaid/patrones prohibidos.
4. Regenerar el contrato OpenAPI y reemplazar `docs/03-api-and-integrations.md`:
 ```bash
 # Linux / macOS
 PYTHONPATH=src python -c "from soar_lab.interfaces.api.composition import create_app; import json; print(json.dumps(create_app.openapi))" > docs/03-api-and-integrations.md
 # PowerShell (Windows)
 $env:PYTHONPATH="src"; python -c "from soar_lab.interfaces.api.composition import create_app; import json; print(json.dumps(create_app.openapi))" | Out-File -Encoding utf8 docs/03-api-and-integrations.md
 ```
5. Si `pytest --collect-only` falla, revisar imports circulares y añadir `__test__ = False` a clases de servicio con nombre `*Test*`.
6. Para Vale, ajustar el estilo o el archivo `.vale.ini`; mantener `fail_on_error: false` hasta que el corpus esté limpio.

**Verificación:**

- `python scripts/ci/docs_quality.py` imprime `Documentation quality checks passed`.
- `python -m pytest --collect-only -q` finaliza y muestra el recuento esperado.
- `lychee --offline docs/ README.md CONTRIBUTING.md` no reporta enlaces rotos internos.

## Tests fallan por servicios no listos, recursos insuficientes o Docker Desktop

**Síntoma:**

- `make test-integration`, `make test-e2e` o `make test-all` reportan `ConnectionRefusedError`, `skipped`, timeouts o `docker.errors.DockerException`.
- Tests E2E alcanzan el timeout (`--timeout=300` o `600`).
- Resultados inconsistentes entre ejecuciones.

**Diagnóstico y solución:**

1. **Servicios aún no listos:**
  - Ejecutar `make health` antes de lanzar tests de integración/E2E. `docker compose ps` solo muestra contenedores en ejecución, no su salud interna.
  - Consultar logs: `docker compose logs -f <servicio>`.
  - Servicios como TheHive, OpenSearch y MISP pueden tardar varios minutos en iniciar; aumentar `HEALTHCHECK` esperas si es necesario.

2. **Recursos insuficientes:**
  - Asignar al menos 8 GB de RAM y 4 vCPU a Docker Desktop / WSL.
  - Revisar `OOMKilled`: `docker inspect <contenedor> --format='{{.State.OOMKilled}}'`.
  - Limitar memoria heap si es preciso: `ES_JAVA_OPTS`, `OPENSEARCH_JAVA_OPTS`.

3. **Docker Desktop / WSL / Windows:**
  - Activar integración WSL2 y file sharing para el directorio del repo.
  - Ejecutar `make` desde WSL2 o PowerShell (no `cmd`) para evitar problemas de interpretación de `$(...)`.
  - Si `make` no está disponible, usar `make -f Makefile.win <target>` o ejecutar WSL.
  - Algunos tests `requires_docker` requieren acceso al socket Docker (`/var/run/docker.sock`); ejecutar desde host o montar el socket correctamente.

4. **Variables de entorno / `.env.full` desactualizadas:**
  - Tras `make reset`, el `SHUFFLE_DEFAULT_APIKEY` cambia. Actualizar `.env.full` o confiar en el self-heal de `ShuffleClient`.
  - Regenerar secretos: `make generate-secrets`.

5. **Uso directo de `pytest` sin el entorno preparado:**
  - `pytest` directo no configura `.env.full`, perfiles de Compose ni servicios. Para tests que requieren Docker, usar los targets `make test-*`.
  - Verificar recolección sin errores: `python -m pytest --collect-only -q`.

**Verificación:**

- `make health` finaliza con todos los checks `OK`.
- `make test-unit` pasa sin servicios levantados.
- `make test-integration` / `make test-e2e` pasan con el stack completo y saludable.

## 4. Validación

## Verificación

La solución de un problema se considera exitosa cuando:

- El servicio o funcionalidad afectado se restaura
- Los logs no muestran errores críticos
- El playbook E2E se ejecuta sin errores
- Las métricas de rendimiento cumplen los umbrales

## Criterios de aceptación

El troubleshooting se considera aceptado cuando:

- El problema se resuelve sin afectar otros servicios
- La solución se documenta para futuras referencias
- Se identifican las causas raíz del problema
- Se implementan medidas preventivas

## Evidencias

Las evidencias de solución exitosa incluyen:

- Logs de servicios sin errores
- Ejecuciones exitosas de workflows
- Métricas de rendimiento dentro de umbrales
- Documentación de la solución aplicada

## 5. Problemas

### Validación de servicios Docker (FASE 3)

#### Elasticsearch mapping error en Shuffle

**Síntoma:**
Shuffle backend logs muestran error: `No mapping found for [started_at]` en índice `workflowexecution-000001`.

**Diagnóstico:**
Verificar logs de Shuffle backend y consultar el mapping del índice.

**Causa:**
El índice no tiene el mapping correcto para el campo `started_at`.

**Solución:**
- Verificar mapping del índice: `curl -u elastic:<ELASTIC_PASSWORD> <http://localhost:8200/workflowexecution-000001/_mapping`>
- Si el campo no existe, recrear el índice con el mapping correcto o usar Shuffle API para crear workflows.

**Verificación:**
Documentado como limitación conocida; confirmar que el índice tiene el campo `started_at` antes de crear workflows.

#### TheHive conector Cortex error

**Síntoma:**
TheHive API status muestra: `{"connectors":{"cortex":{"status":"ERROR"}}}`.

**Diagnóstico:**
Consultar el endpoint `/connectors` de TheHive y verificar la integración con Cortex.

**Causa:**
TheHive no tiene configurada la API key de Cortex.

**Solución:**
Configurar la API key de Cortex en TheHive:
```bash
# Editar configuración de TheHive
docker exec soar_thehive vi /etc/thehive/application.conf
# Agregar configuración de Cortex con API key
docker restart soar_thehive
```

**Verificación:**
Requiere configuración manual de API key; confirmar que el estado del conector pasa a `OK`.

#### Orborus healthcheck endpoint

**Síntoma:**
Orborus no tiene un endpoint de healthcheck estándar expuesto y no responde a peticiones HTTP.

**Diagnóstico:**
Verificar estado del contenedor y logs de Orborus.

**Causa:**
Orborus no expone un endpoint HTTP público; su salud se verifica mediante Docker healthcheck.

**Solución:**
- Verificar estado del contenedor: `docker ps | grep soar_orborus`
- Verificar logs: `docker logs soar_orborus`
- El servicio funciona correctamente sin endpoint HTTP público.

**Verificación:**
Comportamiento esperado: el contenedor aparece `healthy` y los workflows se ejecutan correctamente.

#### Shuffle frontend y web management connectivity

**Síntoma:**
Desde el contenedor API, Shuffle frontend y web management no responden; desde el host, ambos responden correctamente (HTTP 200).

**Diagnóstico:**
Probar conectividad desde el host con `Invoke-WebRequest`.

**Causa:**
Los servicios están configurados para acceso desde el host, no desde otros contenedores.

**Solución:**
Validar desde el host:
```powershell
Invoke-WebRequest -Uri <http://localhost:8081> -UseBasicParsing # Shuffle frontend
Invoke-WebRequest -Uri <http://localhost:8085> -UseBasicParsing # Web management
```

**Verificación:**
Resuelto: servicios accesibles desde el host y responden `HTTP 200`.

#### API autenticación JWT

**Síntoma:**
 API requiere autenticación JWT; sin token responde: `{"title": "Unauthorized", "detail": "No authorization token provided"}`.

**Diagnóstico:**
Intentar acceder sin token y verificar la respuesta `401`.

**Causa:**
Los endpoints protegidos de requieren un JWT válido en el header `Authorization`.

**Solución:**
Obtener token JWT:
```bash
TOKEN=$(curl -s -X POST <http://localhost:8000/auth/login> \
 -H "Content-Type: application/json" \
 -d '{"username":"admin","password":"<WEB_UI_PASSWORD>"}' | jq -r '.token')
```
Usar el token en requests posteriores con header: `Authorization: Bearer $TOKEN`.

**Verificación:**
Resuelto: autenticación JWT funciona correctamente.

#### MISP HTTPS puerto no mapeado

**Síntoma:**
MISP está configurado para HTTPS en puerto 443 del contenedor; el puerto 80 redirige a HTTPS, pero el 443 no está mapeado al host.

**Diagnóstico:**
Verificar mapeo de puertos del contenedor MISP y acceso desde el host.

**Causa:**
Solo el puerto 80 está mapeado al host (8083), por lo que el 443 no es accesible desde fuera.

**Solución:**
- Opción 1: Mapear puerto 443 del contenedor al host en `docker-compose.misp.yml`:
 ```yaml
 ports:
  - "${MISP_PORT:-8083}:80"
  - "${MISP_HTTPS_PORT:-8443}:443"
 ```
- Opción 2: Usar MISP vía HTTP desde el contenedor (no recomendado para producción).

**Verificación:**
Limitación conocida; aplicar la opción 1 y confirmar acceso HTTPS desde el host si es necesario.

#### Promtail health endpoint

**Síntoma:**
Promtail no tiene un endpoint de healthcheck estándar y no responde a peticiones HTTP en puertos conocidos.

**Diagnóstico:**
Verificar estado del contenedor y logs de Promtail.

**Causa:**
Promtail funciona como agente de recolección de logs; no expone API pública.

**Solución:**
- Verificar estado del contenedor: `docker ps | grep soar_promtail`
- Verificar logs: `docker logs soar_promtail`
- Promtail funciona como agente de recolección de logs, no expone API pública.

**Verificación:**
Comportamiento esperado: el contenedor está `running` y Loki recibe logs.

#### Shuffle healthcheck deshabilitado

**Síntoma:**
Shuffle backend healthcheck retorna: `{"success": false, "reason": "Healthcheck disabled (not default). Set SHUFFLE_HEALTHCHECK_DISABLED=false to re-enable it."}`.

**Diagnóstico:**
Consultar el endpoint `/api/v1/health` del backend de Shuffle o los logs.

**Causa:**
La variable `SHUFFLE_HEALTHCHECK_DISABLED` está establecida en `true`, deshabilitando el healthcheck.

**Solución:**
Habilitar healthcheck en `docker-compose.core.yml`:
```yaml
environment:
 SHUFFLE_HEALTHCHECK_DISABLED: "false"
```
Reiniciar Shuffle backend: `docker restart soar_shuffle_backend`.

**Verificación:**
Resuelto: el endpoint de healthcheck devuelve `success: true`.

### Limitaciones

**Limitaciones de la Guía:**

- No cubre todos los problemas posibles
- Las soluciones pueden variar según el entorno
- Algunos problemas requieren conocimientos avanzados

**Análisis de archivos obsoletos e incongruencias:**

El análisis completo está en [`docs/06-project-management.md`](../06-project-management.md). Puntos clave:

- Los scripts temporales de remediación (`_*.py`, `tmp_*.py`, etc.) se mantienen ignorados en `.gitignore` y no se versionan.
- `.env.full` está en el historial de Git; si el repositorio se publica, rotar todos los secretos y purgar el historial (`git filter-repo` / `git filter-branch`).
- Algunos compose/scripts mantienen valores fallback; `.env.full` debe ser la fuente de verdad y los fallbacks deben ser placeholders, no secretos reales.

### Riesgos y recomendaciones

**Riesgos de Troubleshooting:**

- Modificaciones de configuración pueden afectar otros servicios
- Reiniciar servicios puede causar pérdida de datos no persistidos
- Cambios en red pueden afectar conectividad

**Recomendaciones:**

- Documentar todas las modificaciones de configuración
- Realizar backups antes de cambios importantes
- Probar soluciones en entorno de prueba primero
- Mantener actualizada la documentación del problema

## 6. Referencias

- **Repositorio del Proyecto**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Documentación de Docker**: <https://docs.docker.com/>
- **Documentación de Docker Compose**: <https://docs.docker.com/compose/>
- **Documentación de Shuffle**: <https://shuffler.io/docs>
- **Documentación de TheHive**: <https://docs.strangebee.com/thehive/>
- **Documentación de Cortex**: <https://docs.strangebee.com/cortex/>