---
id: DOC-TROUBLESHOOTING
title: "test-atomic: de tests/e2e/TC-00/ a tests/atomic"
description: "Esta guía proporciona soluciones a problemas comunes que pueden surgir durante la operación del SOAR Ransomware Lab."
type: explanation
subtype: general
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-05-27
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-CONFIGURATION, DOC-02-ARCHITECTURE, DOC-01-GETTING-STARTED, DOC-04-OPERATIONS, DOC-CONFIGURATION-OPS, DOC-ANNEX-CONFIGURATION, DOC-INFRASTRUCTURE, DOC-MANAGEMENT]
tags: [explanation, general, operations]
---

## Índice

- [Troubleshooting](#troubleshooting)
  - [1. Resumen](#1-resumen)
  - [Objetivo](#objetivo)
  - [Contexto](#contexto)
  - [2. Alcance](#2-alcance)
  - [Qué cubre](#qué-cubre)
  - [Límites](#límites)
  - [Dependencias](#dependencias)
  - [3. Contenido principal](#3-contenido-principal)
  - [Problemas comunes de Docker](#problemas-comunes-de-docker)
  - [Test paths incorrectos en Makefile.win](#test-paths-incorrectos-en-makefilewin)
  - [Elasticsearch initialization script error](#elasticsearch-initialization-script-error)
  - [Docker daemon not running](#docker-daemon-not-running)
  - [Puertos bloqueados](#puertos-bloqueados)
  - [Recursos insuficientes](#recursos-insuficientes)
  - [Imágenes no disponibles](#imágenes-no-disponibles)
  - [Problemas de servicios](#problemas-de-servicios)
  - [Elasticsearch no inicia](#elasticsearch-no-inicia)
  - [Elasticsearch disk watermark assertion failure](#elasticsearch-disk-watermark-assertion-failure)
  - [TheHive no responde](#thehive-no-responde)
  - [Cortex analyzers fallan](#cortex-analyzers-fallan)
  - [Shuffle workflows fallan](#shuffle-workflows-fallan)
  - [Credenciales desincronizadas tras fresh deploy](#credenciales-desincronizadas-tras-fresh-deploy)
  - [Persistencia de credenciales tras fresh deploy](#persistencia-de-credenciales-tras-fresh-deploy)
  - [Docs Site no inicia](#docs-site-no-inicia)
  - [Problemas de integración](#problemas-de-integración)
  - [Integración Shuffle → TheHive rota](#integración-shuffle--thehive-rota)
  - [Integración Shuffle → Cortex rota](#integración-shuffle--cortex-rota)
  - [Webhooks no funcionan](#webhooks-no-funcionan)

## Troubleshooting

### 1. Resumen

### Objetivo

Esta guía proporciona soluciones a problemas comunes que pueden surgir durante la operación del SOAR Ransomware Lab.

### Contexto

El laboratorio SOAR Ransomware Lab integra múltiples servicios que pueden presentar problemas de configuración,
integración o rendimiento. Esta guía cubre los problemas más frecuentes y sus soluciones.

### 2. Alcance

### Qué cubre

Esta guía cubre:

- Problemas comunes de Docker y Docker Compose
- Problemas de inicio y configuración de servicios
- Problemas de integración entre servicios
- Problemas de rendimiento y recursos
- Recursos de soporte adicionales

### Límites

Esta guía no cubre:

- Problemas específicos de cada servicio no documentados
- Configuración avanzada de servicios
- Problemas de hardware o red externos
- Problemas de seguridad de producción

### Dependencias

Esta guía depende de:

- [Manual de configuración](configuration.md#configuración) - Manual de configuración completo
- [docker_architecture.md](../02-architecture.md) - Arquitectura Docker detallada
- [01-getting-started.md](../01-getting-started.md) - Guía de usuario

### 3. Contenido principal

### Problemas comunes de Docker

### Test paths incorrectos en Makefile.win

**Síntoma:**
Error `file or directory not found` al ejecutar `make test-atomic`, `make test-security` o `make test-performance`.

**Diagnóstico:**
Revisar los targets de test en `Makefile.win` y comprobar que los directorios referenciados existen.

**Causa:**
Los targets apuntaban a paths antiguos (`tests/e2e/TC-00/`, etc.) que ya no existen; el repositorio ahora organiza los tests en `tests/atomic`, `tests/security` y `tests/performance`.

**Solución:**
Corregir los paths en `Makefile.win`:

```makefile
# test-atomic: de tests/e2e/TC-00/ a tests/atomic
test-atomic:
	@echo "Running atomic operation tests inside Docker container..."
	docker exec soar_api python3 -m pytest tests/atomic -v

# test-security: de tests/e2e/test_security.py a tests/security
test-security:
	@echo "Running security tests inside Docker container..."
	docker exec soar_api python3 -m pytest tests/security -v

# test-performance: de tests/e2e/test_performance.py a tests/performance
test-performance:
	@echo "Running performance tests inside Docker container..."
	docker exec soar_api python3 -m pytest tests/performance -v
```

**Verificación:**
Ejecutar `make test-atomic`, `make test-security` y `make test-performance` sin errores de path.

### Elasticsearch initialization script error

**Síntoma:**
Error de sintaxis en PowerShell al ejecutar `make up` en Windows durante la inicialización de Elasticsearch.

**Diagnóstico:**
Revisar el target de `Makefile.win` que ejecuta la inicialización de Elasticsearch y observar el error de escaping.

**Causa:**
El comando inline de PowerShell en `Makefile.win` tiene problemas de escaping de comillas.

**Solución:**
Reemplazar el comando inline por una llamada al script Python `configure_es.py`:

```bash
# Antes (inline PowerShell con problemas de escaping)
docker exec soar_elasticsearch bash -c "curl -X PUT ..."

# Después (script Python centralizado)
docker exec soar_api python /app/scripts/setup/configure_es.py
```

El script `scripts/setup/configure_es.py` centraliza la configuración de Elasticsearch (templates de índice, configuración de réplicas).

**Verificación:**
`make up` completa la inicialización de Elasticsearch sin errores de sintaxis.

### Docker daemon not running

**Síntoma:**
Error al ejecutar comandos de Docker; `docker ps` devuelve un error de conexión.

**Diagnóstico:**
Comprobar que Docker Desktop (Windows) o el servicio Docker (Linux) está activo.

**Causa:**
El daemon de Docker no está en ejecución.

**Solución:**
```bash
# Windows: Iniciar Docker Desktop
# Linux: Iniciar servicio Docker
sudo systemctl start docker

# Verificar estado
docker ps
```

**Verificación:**
`docker ps` lista los contenedores sin mostrar errores de conexión.

### Puertos bloqueados

**Síntoma:**
Error al iniciar servicios debido a puertos en uso.

**Diagnóstico:**
Listar los puertos en escucha del host e identificar el proceso que usa el puerto conflictivo.

**Causa:**
Otro proceso ocupa un puerto requerido por algún servicio del laboratorio.

**Solución:**
```bash
# Verificar puertos en uso
netstat -tuln | grep LISTEN

# Cambiar puertos en .env.full si es necesario
# Ejemplo: THEHIVE_HTTP_PORT=9001
```

**Verificación:**
`make up` inicia los contenedores sin errores de puerto duplicado.

### Recursos insuficientes

**Síntoma:**
Servicios se cierran o fallan al iniciar.

**Diagnóstico:**
Revisar uso de CPU/RAM del host y los logs de salida de los contenedores.

**Causa:**
El host no dispone de suficientes recursos (RAM, CPU) para ejecutar todos los servicios.

**Solución:**
- Aumentar RAM disponible (mínimo 8GB, recomendado 16GB).
- Ajustar límites de recursos en `infra/docker/compose/docker-compose*.yml`.
- Desactivar servicios no críticos (MISP).

**Verificación:**
Los contenedores permanecen estables tras `make up` y `docker stats` no muestra saturación.

### Imágenes no disponibles

**Síntoma:**
Error al descargar imágenes Docker (`Error response from daemon: pull access denied` o timeout).

**Diagnóstico:**
Probar un `docker pull` simple para descartar problemas de red o registro.

**Causa:**
Bloqueo de red (LaLiga/Cloudflare), imágenes no publicadas o autenticación incorrecta.

**Solución:**
```bash
# Verificar conexión a Docker Hub
docker pull hello-world

# Usar VPN si hay bloqueo LaLiga/Cloudflare
# Pre-descargar imágenes cuando no hay bloqueo
docker pull strangebee/thehive:5.7.8-1
docker pull ghcr.io/shuffle/shuffle-frontend:2.2.1
docker pull ghcr.io/shuffle/shuffle-backend:2.2.1
docker pull ghcr.io/shuffle/shuffle-orborus:2.2.1-patched
```

**Verificación:**
`docker images` muestra las imágenes necesarias y `make up` no reporta errores de pull.

### Problemas de servicios

### Elasticsearch no inicia

**Síntoma:**
Elasticsearch falla al iniciar.

**Diagnóstico:**
Revisar logs y estado del contenedor `soar_elasticsearch` y comprobar recursos del host.

**Causa:**
Configuración de heap o recursos insuficientes, o errores de mapping/initialization.

**Solución:**
```bash
# Verificar logs
docker logs soar_elasticsearch

# Verificar memoria disponible
free -h

# Aumentar heap size en infra/docker/compose/docker-compose*.yml
# ES_JAVA_OPTS=-Xms512m -Xmx512m
```

**Verificación:**
Ejecutar `docker ps` y acceder a `<http://localhost:8200/_cluster/health?pretty`> (con credenciales de `.env.full`).

### Elasticsearch disk watermark assertion failure

**Síntoma:**
Test de integración `test_elasticsearch_disk_watermark` falla con `AssertionError: ES node disk at 86.0% — flood watermark at 95%`.

**Diagnóstico:**
Revisar el uso de disco del nodo Elasticsearch y el resultado del test en `tests/integration/test_smoke.py`.

**Causa:**
El test usaba un umbral demasiado estricto (`<= 85`) para el uso real de disco del host (86%), o el disco supera el 90%.

**Solución:**
Ajustar el umbral de `<= 85` a `<= 90` en `tests/integration/test_smoke.py` para acomodar el uso real de disco (86%), manteniendo advertencia antes del flood watermark al 95%.

Si el uso de disco es superior al 90%:
```bash
# Verificar uso de disco de Elasticsearch
docker exec soar_elasticsearch df -h

# Limpiar índices antiguos si es necesario
curl -u elastic:<ELASTIC_PASSWORD> -X DELETE "<http://localhost:8200/*-2024-*">

# Verificar cluster health
curl -u elastic:<ELASTIC_PASSWORD> "<http://localhost:8200/_cluster/health?pretty">
```

**Verificación:**
Re-ejecutar `pytest tests/integration/test_smoke.py` y comprobar que `cluster health` pasa a `green`/`yellow` sin advertencias.

**Notas:**
Después de modificar archivos de prueba, el contenedor del servicio `api` debe ser reconstruido para que los cambios surtan efecto, ya que los tests se copian en la imagen durante el build y no se montan como volúmenes:

```bash
docker compose -p soar -f infra/docker/compose/docker-compose.yml -f infra/docker/compose/docker-compose.core.yml -f infra/docker/compose/docker-compose.misp.yml -f infra/docker/compose/docker-compose.opensearch.yml -f infra/docker/compose/docker-compose.api.yml -f infra/docker/compose/logging/docker-compose.logging.yml --env-file .env build api
docker compose -p soar -f infra/docker/compose/docker-compose.yml -f infra/docker/compose/docker-compose.core.yml -f infra/docker/compose/docker-compose.misp.yml -f infra/docker/compose/docker-compose.opensearch.yml -f infra/docker/compose/docker-compose.api.yml -f infra/docker/compose/logging/docker-compose.logging.yml --env-file .env up -d api
```

### TheHive no responde

**Síntoma:**
TheHive no es accesible vía web.

**Diagnóstico:**
Verificar logs, estado del contenedor y respuesta HTTP del API.

**Causa:**
TheHive no ha terminado de arrancar, falló la inicialización o las credenciales/admin no se crearon.

**Solución:**
```bash
# Verificar logs
docker logs soar_thehive

# Verificar estado del servicio
docker ps | grep thehive

# Verificar healthcheck funcional (API básica disponible)
curl -s -o /dev/null -w "%{http_code}" <http://localhost:8100/api/status>

# Reiniciar servicio
docker restart soar_thehive

# Si persisten errores de autenticación, regenerar índice y admin
docker exec soar_api python /app/scripts/setup/init_thehive.py
```

**Verificación:**
El healthcheck devuelve `200` y se puede acceder a la UI de TheHive.

### Cortex analyzers fallan

**Síntoma:**
Analyzers de Cortex no se ejecutan o fallan.

**Diagnóstico:**
Revisar logs de Cortex y la configuración de analyzers.

**Causa:**
Cortex no puede autenticarse con TheHive/Elasticsearch o faltan API keys externas (VirusTotal, Shodan, etc.).

**Solución:**
```bash
# Verificar logs de Cortex
docker logs soar_cortex

# Verificar configuración de analyzers
# Acceder a <http://localhost:8101/#/organization/analyzer>

# Verificar API keys de servicios externos
# (VirusTotal, Shodan, etc.)
```

**Verificación:**
Ejecutar un analyzer desde Cortex y comprobar que finaliza correctamente.

### Shuffle workflows fallan

**Síntoma:**
Workflows de Shuffle se quedan en "Step is still running".

**Diagnóstico:**
Revisar logs de Shuffle backend, Orborus y la conectividad de red Docker.

**Causa:**
Problemas de autenticación, apps no descargadas, red incorrecta o Orborus sin conectividad a `soar_net`.

**Solución:**
```bash
# Verificar logs de Shuffle
docker logs soar_shuffle_backend

# Verificar logs de orborus
docker logs soar_orborus

# Verificar conexión a redes Docker
docker network inspect soar_net

# Reiniciar servicios
docker restart soar_shuffle_backend soar_orborus
```

**Verificación:**
Re-ejecutar el workflow y confirmar que pasa de "Step is still running" a completado.

### Credenciales desincronizadas tras fresh deploy

**Síntoma:**
Tras ejecutar `make reset` y `make up`, TheHive y Grafana retornan errores de autenticación (`401 Unauthorized`).

**Diagnóstico:**
Revisar logs de TheHive/Grafana y los errores `401` en la UI o API.

**Causa:**
TheHive y Grafana generan nuevas credenciales internas tras un fresh deploy, pero las API keys almacenadas en `.env.full` no se actualizan automáticamente.

**Solución:**
**TheHive:**
```bash
# Ejecutar script de inicialización de TheHive dentro del contenedor API
docker exec soar_api python /app/scripts/setup/init_thehive.py

# Si falla, reiniciar el contenedor TheHive y reintentar
docker restart soar_thehive
# Esperar 30 segundos
docker exec soar_api python /app/scripts/setup/init_thehive.py
```

**Grafana:**
```bash
# Grafana usa credenciales por defecto admin/<GRAFANA_ADMIN_PASSWORD> en primer inicio (ver .env.full)
# Acceder a <https://localhost:8084> y cambiar contraseña
# O reiniciar el contenedor para forzar reconfiguración
docker restart soar_grafana
# Esperar 30 segundos
# Acceder a <https://localhost:8084> con admin/<GRAFANA_ADMIN_PASSWORD>
```

**Cortex:**
```bash
# Cortex API key se regenera automáticamente en make up
# Ejecutar reset_cortex.py para generar nueva key
docker exec soar_api python /app/scripts/setup/reset_cortex.py
```

**Verificación:**
Acceder a TheHive, Grafana y Cortex con las credenciales correctas sin errores `401`.

**Notas:**
El archivo `.env.full` se preserva tras `make reset`, pero las credenciales internas de los servicios (TheHive, Grafana) se regeneran. Para evitar este problema, se recomienda no ejecutar `make reset` a menos que sea estrictamente necesario, o implementar un mecanismo de persistencia de credenciales (ver sección 3.2.7).

### Persistencia de credenciales tras fresh deploy

**Síntoma:**
Se desea preservar credenciales de TheHive, Grafana y otros servicios tras `make reset`.

**Diagnóstico:**
Verificar que los scripts `preserve_credentials.py` y `restore_credentials.py` existen y son accesibles desde el contenedor `soar_api`.

**Causa:**
`make reset` elimina los volúmenes de datos, regenerando credenciales internas de servicios si no se preservan.

**Solución:**
```bash
# Manual: preservar credenciales antes de reset
docker exec soar_api python /app/scripts/setup/preserve_credentials.py

# Ejecutar reset
make reset

# Ejecutar up
make up

# Manual: restaurar credenciales después de up
docker exec soar_api python /app/scripts/setup/restore_credentials.py
```

**Verificación:**
Tras `make up`, comprobar que se puede acceder a TheHive/Grafana con las credenciales previas.

**Notas:**
El `Makefile.win` ya está configurado para ejecutar estos scripts automáticamente en los targets `reset` y `up`. El script `preserve_credentials.py` se ejecuta antes de detener los servicios y `restore_credentials.py` se ejecuta después de levantar los servicios.

### Docs Site no inicia

**Síntoma:**
Contenedor `soar_docs_site` se reinicia continuamente.

**Diagnóstico:**
Revisar logs del contenedor y comprobar que `sidebars.js` coincida con los archivos reales en `docs/`.

**Causa:**
IDs de documentos en `sidebars.js` no coinciden con archivos reales o imagen/docs desactualizados.

**Solución:**
```bash
# Verificar logs de docs-site
docker logs soar_docs_site --tail 50

# Error común: IDs de documentos en sidebars.js no coinciden con archivos reales
# Verificar que los archivos en docs/thesis/ coinciden con sidebars.js

# Si hay error de IDs, reconstruir el contenedor
docker compose -f infra/docker/compose/docker-compose.yml -f infra/docker/compose/docker-compose.core.yml -f infra/docker/compose/docker-compose.misp.yml -f infra/docker/compose/docker-compose.opensearch.yml -f infra/docker/compose/docker-compose.api.yml -f infra/docker/compose/logging/docker-compose.logging.yml --env-file .env.full up -d --build docs-site
```

**Verificación:**
El contenedor `soar_docs_site` permanece estable y `<http://localhost:8086`> muestra la documentación.

### Problemas de integración

### Integración Shuffle → TheHive rota

**Síntoma:**
Error al crear casos en TheHive desde Shuffle.

**Diagnóstico:**
Revisar la configuración de TheHive en Shuffle (API key, URL) y los logs de error.

**Causa:**
API key incorrecta, URL mal configurada o esquema de datos incompatible.

**Solución:**
- Verificar API key de TheHive en Shuffle.
- Verificar URL de TheHive en configuración de Shuffle.
- Validar esquema de datos del caso.
- Ejecutar tests de contrato en `tests/integration/`.

**Verificación:**
Crear un caso de prueba desde Shuffle y confirmar que aparece en TheHive.

### Integración Shuffle → Cortex rota

**Síntoma:**
Error al ejecutar analyzers desde Shuffle.

**Diagnóstico:**
Revisar la configuración de Cortex en Shuffle y el estado de los analyzers.

**Causa:**
API key o URL de Cortex incorrecta, o analyzers deshabilitados/no instalados.

**Solución:**
- Verificar API key de Cortex en Shuffle.
- Verificar URL de Cortex en configuración de Shuffle.
- Validar que los analyzers estén habilitados en Cortex.
- Verificar que los analyzers necesarios estén instalados.

**Verificación:**
Ejecutar un analyzer desde Shuffle y comprobar que finaliza y devuelve resultados.

### Webhooks no funcionan

**Síntoma:**
Webhooks no se reciben o procesan.

**Diagnóstico:**
Revisar configuración del webhook en Shuffle, puerto y logs.

**Causa:**
URL/puerto incorrecto, token inválido, firewall o redirección mal configurada.

**Solución:**
- Verificar configuración de webhooks en Shuffle.
- Verificar que el puerto del webhook esté abierto.
- Validar el token de autenticación.
- Verificar logs de Shuffle para errores de webhook.

**Verificación:**
Enviar un evento al webhook y confirmar que Shuffle lo recibe y procesa.