# Security Policy

## Alcance

Este repositorio contiene un laboratorio SOAR (Security Orchestration,
Automation and Response) para respuesta ante ransomware. Corre sobre
Docker Compose con datos **sintéticos** — no procesa información real ni
personal. Aun así, los defectos de seguridad en el código son bugs y se
tratan con la misma seriedad que en producción.

## Reportar una vulnerabilidad

**No abras un issue público** para vulnerabilidades de seguridad.

1. Usa *GitHub Security Advisories* del repositorio:
   https://github.com/alesanfe/soar-ransomware-lab/security/advisories/new
   (`Security → Report a vulnerability`), o
2. Contacta al maintainer por el canal privado del proyecto
   (perfil: https://github.com/alesanfe).

Incluye: descripción, pasos de reproducción, impacto esperado y, si
puedes, una propuesta de mitigación. Se acusa recibo en 72 h y se publica
un análisis de causa raíz junto al fix.

## Postura de seguridad del laboratorio

- **Autenticación**: `API_REQUIRE_AUTH=true` en el despliegue real —
  JWT Bearer para humanos, `X-Service-Token` con scopes (`_SCOPE_RULES`)
  para servicios. Comparación constant-time.
- **Perímetro**: las redes `soar_net`/`logging_net`/`ti_net`/`misp_db_net`
  son `internal: true`; el egress sale solo por `egress_net` (Cortex y
  Shuffle backend). `publish_net` es el único plano con puertos de host,
  todos en loopback.
- **Secretos**: `.env.full` está gitignored; el pipeline corre TruffleHog
  + `scan_secrets` en cada PR. Rota cualquier secreto que haya tocado un
  commit.
- **Ejecución**: los workflows de Shuffle spawnean workers efímeros;
  `docker.sock` es RW por diseño de laboratorio — el perfil
  `docker-compose.hardened.yml` lo sirve vía socket-proxy.
- **Contención**: `SOAR_CONTAIN_ENFORCE` desarmada por defecto; la
  allowlist `victim_*` excluye duramente `soar_*`. Nunca la actives fuera
  del lab.

## Riesgos aceptados formales

El registro vivo está en `docs/risk-register.md` (R-01…R-08): OpenSearch
sin auth (loopback-only, datos sintéticos), Shuffle community edition,
vulnerabilidades npm del toolchain de build, `IGNORE_HTTPS_ERRORS` del
renderer, replicación S3 en un solo host y cAdvisor privilegiado. Todos
llevan controles compensatorios y fecha de revisión.

## Prácticas que pedimos a contribuidores

- Nada de secretos en commits — usa `.env.example` con placeholders.
- Imágenes pinneadas por tag y GitHub Actions pinneadas por SHA.
- Tests adversariales antes que feature (failing-first), con regresión
  permanente en `tests/architecture/`.
- Si tu PR toca autenticación, redes, contención o persistencia,
  menciónalo explícitamente en la descripción.
