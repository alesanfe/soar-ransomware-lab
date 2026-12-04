---
id: DOC-BACKUP-RESTORE
title: "o directamente con la API en <http://localhost:8000>"
description: "La funcionalidad de backup crea un archivo comprimido `.tar.gz` del directorio base del proyecto, excluyendo artefactos generados, contenedores y dependencias. Se expone como endpoint REST y se implementa con el adaptador `TarBackupDriver`."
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
related: [DOC-02-ARCHITECTURE, DOC-04-OPERATIONS, DOC-CONFIGURATION, DOC-CONFIGURATION-OPS, DOC-ANNEX-CONFIGURATION, DOC-INFRASTRUCTURE, DOC-MANAGEMENT, DOC-OBSERVABILITY]
tags: [explanation, general, operations]
---

## Índice

- [Backups y restauración](#backups-y-restauración)
  - [1. Resumen](#1-resumen)
  - [2. Arquitectura del backup](#2-arquitectura-del-backup)
  - [3. Crear un backup](#3-crear-un-backup)
  - [API](#api)
  - [CLI (desde el contenedor o entorno Python)](#cli-desde-el-contenedor-o-entorno-python)
  - [4. Listar backups](#4-listar-backups)
  - [5. Restaurar un backup](#5-restaurar-un-backup)
  - [6. Metadatos y exclusión de archivos](#6-metadatos-y-exclusión-de-archivos)
  - [Metadatos](#metadatos)
  - [Exclusiones](#exclusiones)
  - [7. Backups de volúmenes Docker](#7-backups-de-volúmenes-docker)
  - [8. Pruebas](#8-pruebas)
  - [9. Referencias](#9-referencias)
- [Ciclo de vida de certificados](#ciclo-de-vida-de-certificados)
  - [Certificados gestionados](#certificados-gestionados)
  - [Permisos y montajes Docker](#permisos-y-montajes-docker)
  - [Generación](#generación)
  - [Nginx y servicios del laboratorio](#nginx-y-servicios-del-laboratorio)
  - [Confianza en el navegador / sistema operativo](#confianza-en-el-navegador--sistema-operativo)
  - [Renovación](#renovación)
  - [Verificar fechas de expiración](#verificar-fechas-de-expiración)
  - [Renovar certificados de servicio](#renovar-certificados-de-servicio)
  - [Renovar certificados](#renovar-certificados)
  - [Automatización en CI/CD](#automatización-en-cicd)
  - [Referencias](#referencias)

## Backups y restauración

### 1. Resumen

La funcionalidad de backup crea un archivo comprimido `.tar.gz` del directorio base del proyecto, excluyendo artefactos generados, contenedores y dependencias. Se expone como endpoint REST y se implementa con el adaptador `TarBackupDriver`.

---

### 2. Arquitectura del backup

| Componente | Archivo | Responsabilidad |
| ------------ | --------- | ----------------- |
| Endpoint REST | `src/soar_lab/interfaces/api/main.py` | Recibe peticiones en `/backup/create`, `/backup/list` y `/backup/restore` |
| Servicio de aplicación | `src/soar_lab/application/use_cases/backup_service.py` | Orquesta creación, listado y restauración |
| Adaptador de infraestructura | `src/soar_lab/infrastructure/tar_backup_driver.py` | Ejecuta `tar`, encapsula los flags y valida exclusiones |
| Almacenamiento | `src/soar_lab/infrastructure/filesystem_storage.py` | Persiste metadatos (`backup_metadata.json`), resuelve rutas (`get_backup_directory`) y gestiona listado de backups |

---

### 3. Crear un backup

### API

```bash
curl -k -X POST <https://soar.local/api/backup/create> \
 -H "Authorization: Bearer $TOKEN" \
 -H "Content-Type: application/json" \
 -d '{"backup_name": "manual-backup"}'
```

Respuesta:

```json
{
 "backup_name": "soar_backup_20260101_120000.tar.gz",
 "status": "success",
 "message": "Backup created successfully"
}
```

### CLI (desde el contenedor o entorno Python)

```bash
python -m soar_lab.interfaces.api.cli api
# o directamente con la API en <http://localhost:8000>
```

El backup se guarda en el directorio devuelto por `storage.get_backup_directory` (por defecto `runtime/backups/` dentro del proyecto).

---

### 4. Listar backups

```bash
curl -k -X GET <https://soar.local/api/backup/list> \
 -H "Authorization: Bearer $TOKEN"
```

Respuesta:

```json
{
 "backups": [
 {
 "name": "soar_backup_20260101_120000.tar.gz",
 "size": "12.34 MB",
 "date": "2026-01-01 12:00"
 }
 ]
}
```

---

### 5. Restaurar un backup

```bash
curl -k -X POST <https://soar.local/api/backup/restore> \
 -H "Authorization: Bearer $TOKEN" \
 -H "Content-Type: application/json" \
 -d '{"backup_name": "soar_backup_20260101_120000.tar.gz"}'
```

Respuesta:

```json
{
 "backup_name": "soar_backup_20260101_120000.tar.gz",
 "status": "success",
 "message": "Backup soar_backup_20260101_120000.tar.gz restored successfully"
}
```

> **Atención:** La restauración extrae el contenido sobre el directorio base del proyecto (`tar -xzf ... --skip-old-files`). No sobrescribe archivos más recientes por defecto, pero sí debe ejecutarse con precaución para evitar dejar el stack en un estado incoherente.

---

### 6. Metadatos y exclusión de archivos

### Metadatos

Cada backup registra:

- `created_by`: usuario que solicitó el backup
- `created_at`: timestamp ISO
- `size`: tamaño en bytes

Los metadatos se almacenan en `backup_metadata.json` junto al archivo `.tar.gz`.

### Exclusiones

`TarBackupDriver` excluye automáticamente:

```text
__pycache__, *.pyc, .git, node_modules, htmlcov, .pytest_cache,
coverage.xml, .coverage, artifacts, *.tar.gz, venv, env, .env,
.mypy_cache, .tox, dist, build, .eggs, *.egg-info
```

Esto evita que el backup contenga contenedores, cachés, secretos locales o archivos de cobertura.

---

### 7. Backups de volúmenes Docker

El backup a nivel de aplicación no incluye volúmenes Docker. Para proteger datos persistentes (Elasticsearch, MISP DB, Grafana, TheHive, Cortex, etc.), realiza un backup de volúmenes adicional:

```bash
# Listar volúmenes del proyecto
docker volume ls | grep soar

# Backup de un volumen específico (ejemplo: datos de Elasticsearch)
docker run --rm -v soar_es_data:/data -v $(pwd)/backups:/backup alpine \
 tar -czf /backup/soar_es_data_$(date +%Y%m%d_%H%M%S).tar.gz -C /data .

# Restaurar el volumen
docker run --rm -v soar_es_data:/data -v $(pwd)/backups:/backup alpine \
 tar -xzf /backup/soar_es_data_20260101_120000.tar.gz -C /data
```

> En Windows con Docker Desktop, los volúmenes que usan bind mounts (por ejemplo `misp_db` en versiones antiguas) pueden dar `Permission denied`. La solución es usar volúmenes Docker normales (ver [logging stack notes](../02-architecture.md)).

---

### 8. Pruebas

La suite de tests incluye pruebas de integración del driver y del servicio:

```bash
python -m pytest tests/unit/infrastructure/test_tar_backup_driver.py -v
python -m pytest tests/unit/services/test_backup_service.py -v
```

---

### 9. Referencias

- `../src/soar_lab/application/use_cases/backup_service.py`
- `../src/soar_lab/infrastructure/tar_backup_driver.py`
- `../src/soar_lab/interfaces/api/main.py`

## Ciclo de vida de certificados

El laboratorio utiliza certificados autofirmados para Nginx (`soar.local`), servicios internos y componentes. Esta guía describe su generación, confianza y renovación.

### Certificados gestionados

| Certificado | Uso | Ubicación por defecto | Generador |
| ------------- | ----- | ---------------------- | ----------- |
| `soar.local.crt` / `soar.local.key` | Terminación TLS en Nginx para `<https://soar.local`> | `infra/docker/config/nginx/ssl/` | `make certs` / `scripts/setup/gen_certs.sh` |
| `misp.crt` / `misp.key` (si aplica) | Servicio MISP con TLS interno | `infra/docker/config/nginx/ssl/` | `gen_certs.sh` con `--host misp` |
| CA local (`ca.crt` / `ca.key`) | Firma de certificados de servicio | `infra/docker/config/nginx/ssl/` | `gen_certs.sh` |

### Permisos y montajes Docker

- Las claves privadas (`*.key`) deben tener permisos **600** (`-rw-------`); los certificados (`*.crt`) **644** (`-rw-r--r--`).
- Evitar exponer claves privadas en bind mounts accesibles desde contenedores que no las necesiten; montar únicamente el certificado/CA cuando sea posible.
- En `docker-compose*.yml` no mapear el directorio `ssl/` completo como `ro` en servicios que solo necesiten la CA o el certificado: mapear archivos individuales (`soar.local.crt`, `ca.crt`) para minimizar superficie.
- Los certificados generados y claves privadas están incluidos en `.gitignore`; no deben versionarse.

### Generación

### Nginx y servicios del laboratorio

Ejecutar desde la raíz del repositorio:

```bash
# Linux / macOS
make certs

# Windows (PowerShell)
make -f Makefile.win certs

# Manual
scripts/setup/gen_certs.sh
```

`gen_certs.sh` realiza los siguientes pasos:

1. Crea el directorio destino (`infra/docker/config/nginx/ssl/` por defecto).
2. Genera una CA local RSA 4096 bits y certificado autofirmado válido 10 años.
3. Genera claves RSA 2048 bits y certificados firmados por la CA para cada hostname solicitado (`soar.local` por defecto).
4. Verifica la cadena con `openssl verify`.

En un despliegue nuevo o tras regenerar certificados:

```bash
bash scripts/setup/gen_certs.sh
```

El script usa OpenSSL directamente para generar la CA (`ca.crt`), certificados de servidor (`soar.local.crt`) y el bundle `fullchain.pem` en `infra/docker/config/nginx/ssl/`.

### Confianza en el navegador / sistema operativo

Para evitar advertencias de certificado al acceder a `<https://soar.local`:>

- **Windows**: importar `infra/docker/config/nginx/ssl/soar.local.crt` (o `soar.local.crt`) en *Certificados* → *Autoridades de certificación raíz de confianza* (`certmgr.msc`).
- **Linux**: copiar `ca.crt` a `/usr/local/share/ca-certificates/` y ejecutar `sudo update-ca-certificates` (nombre Debian/Ubuntu).
- **macOS**: `sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain ca.crt`.
- **Navegadores**: importar la CA local en el almacén de certificados raíz del navegador.

> **Nota**: Los certificados son autofirmados y solo son válidos para el entorno de laboratorio. No deben usarse en producción sin una CA corporativa o pública.

### Renovación

Los certificados de servicio tienen una validez de **365 días**; la CA local es válida **10 años**.

### Verificar fechas de expiración

```bash
openssl x509 -in infra/docker/config/nginx/ssl/soar.local.crt -noout -dates
openssl x509 -in infra/docker/config/nginx/ssl/ca.crt -noout -dates
```

### Renovar certificados de servicio

Antes de la renovación se recomienda hacer un backup del directorio `ssl/`:

```bash
cp -r infra/docker/config/nginx/ssl infra/docker/config/nginx/ssl.bak.$(date +%Y%m%d)
```

Luego regenerar:

```bash
make certs
# o manualmente
scripts/setup/gen_certs.sh -o infra/docker/config/nginx/ssl
```

Finalmente, reiniciar Nginx para cargar los nuevos certificados:

```bash
docker compose -f infra/docker/compose/docker-compose.yml -f infra/docker/compose/docker-compose.api.yml restart nginx
```

### Renovar certificados

1. Detener los servicios:

 ```bash
 docker compose -f infra/docker/compose/docker-compose.opensearch.yml down
 ```

2. Regenerar certificados:

 ```bash
 bash scripts/setup/gen_certs.sh
 ```

3. Levantar los servicios:

 ```bash
 docker compose -f infra/docker/compose/docker-compose.opensearch.yml up -d
 ```

### Automatización en CI/CD

Para evitar certificados expirados en despliegues automatizados, se recomienda:

- Incluir un job de CI que verifique las fechas de expiración con `openssl x509 -noout -enddate`.
- Rechazar builds cuyos certificados expiren en menos de 30 días.
- No versionar certificados generados (`infra/docker/config/nginx/ssl/` está en `.gitignore`).

### Referencias

- `scripts/setup/gen_certs.sh`
- `docs/01-getting-started.md`
- [3.7 Ciclo de vida de certificados](#ciclo-de-vida-de-certificados)