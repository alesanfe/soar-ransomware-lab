---
id: DOC-GLOSSARY
title: "Glosario central"
description: "﻿# Glosario de Acrónimos del SOAR Ransomware Lab"
type: reference
subtype: glossary
audience: [contributor, maintainer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-01-GETTING-STARTED, DOC-02-ARCHITECTURE, DOC-03-API-AND-INTEGRATIONS, DOC-04-OPERATIONS]
tags: [reference, glossary]
---

﻿# Glosario de Acrónimos del SOAR Ransomware Lab

## Índice

- [Abreviaturas Técnicas](#abreviaturas-técnicas)
- [Abreviaturas de Herramientas y Plataformas](#abreviaturas-de-herramientas-y-plataformas)
- [Abreviaturas de Seguridad y Threat Intelligence](#abreviaturas-de-seguridad-y-threat-intelligence)
- [Abreviaturas Académicas y de Investigación](#abreviaturas-académicas-y-de-investigación)
- [Términos relacionados con testing](#términos-relacionados-con-testing)
- [Términos relacionados con métricas](#términos-relacionados-con-métricas)
- [Uso en documentación](#uso-en-documentación)

## Abreviaturas Técnicas

| Abreviatura | Término Completo                                |
|-------------|-------------------------------------------------|
| **AES**     | Advanced Encryption Standard (Estándar de Cifrado Avanzado) — cifrado simétrico usado en blobs C2 de Pulsar RAT |
| **API**     | Application Programming Interface               |
| **AV**      | Antivirus                                       |
| **CACAO**   | Collaborative Automated Course of Action Operations (estándar OASIS para playbooks de seguridad) |
| **CI/CD**   | Continuous Integration / Continuous Deployment  |
| **CIS**     | Center for Internet Security (Centro para la Seguridad de Internet) — benchmarks y controles CIS |
| **CLI**     | Command Line Interface (Interfaz de Línea de Comandos) |
| **CPU**     | Central Processing Unit                         |
| **CSV**     | Comma-Separated Values                          |
| **DLL**     | Dynamic-Link Library (Biblioteca de Enlace Dinámico) — componentes Windows cargados por TREZ_cor |
| **DNS**     | Domain Name System (Sistema de Nombres de Dominio) |
| **Docker**  | Plataforma de contenerización                   |
| **E2E**     | End-to-End (Extremo a Extremo) — pruebas sobre el flujo completo de alerta |
| **EDR**     | Endpoint Detection and Response                 |
| **ENISA**   | European Union Agency for Cybersecurity (Agencia de Ciberseguridad de la UE) |
| **ES**      | Elasticsearch — motor de búsqueda y análisis; índices `soar-alerts` y `soar-metrics` |
| **GCM**     | Galois/Counter Mode (modo de cifrado autenticado AES-GCM usado en config C2 de Pulsar RAT) |
| **HTTP**    | Hypertext Transfer Protocol                     |
| **HTTPS**   | Hypertext Transfer Protocol Secure              |
| **HVNC**    | Hidden Virtual Network Computing (escritorio virtual oculto usado por Pulsar RAT) |
| **IaaS**    | Infrastructure as a Service                     |
| **IEC**     | International Electrotechnical Commission (Comisión Electrotécnica Internacional) — coautora de ISO/IEC 27001 |
| **IETF**    | Internet Engineering Task Force — organización que publica RFCs |
| **IoC**     | Indicator of Compromise (Indicador de Compromiso) — hashes, IPs, dominios analizados por Cortex/MISP |
| **IP**      | Internet Protocol                               |
| **IR**      | Incident Response (Respuesta a Incidentes)      |
| **JSON**    | JavaScript Object Notation                      |
| **KB**      | Kilobyte                                        |
| **KPI**     | Key Performance Indicator (Indicador Clave de Rendimiento), p. ej. MTTR |
| **MB**      | Megabyte                                        |
| **MTTR**    | Mean Time to Respond (Tiempo Medio de Respuesta) |
| **OS**      | Operating System                                |
| **PDF**     | Portable Document Format                        |
| **PYME**    | Pequeña y Mediana Empresa                       |
| **RAM**     | Random Access Memory                            |
| **RaaS**    | Ransomware as a Service                         |
| **RAR**     | Roshal Archive (formato de compresión usado por GMinst4ll para empaquetado anidado) |
| **REST**    | Representational State Transfer                 |
| **RF**      | Requisito Funcional (Functional Requirement)    |
| **RFC**     | Request for Comments (estándares técnicos publicados por IETF) |
| **RNF**     | Requisito No Funcional (Non-Functional Requirement) |
| **ROI**     | Return on Investment                            |
| **SANS**    | SysAdmin, Audit, Network, Security — instituto de investigación de ciberseguridad (DShield) |
| **SHA256**  | Secure Hash Algorithm 256-bit (algoritmo de hash usado para fingerprints de malware) |
| **Sigma**   | Formato genérico de reglas de detección para SIEM |
| **SIRP**    | Security Incident Response Playbook (playbook de respuesta a incidentes) |
| **SIEM**    | Security Information and Event Management       |
| **SLA**     | Service Level Agreement                         |
| **SMART**   | Specific, Measurable, Achievable, Relevant, Time-bound (criterios para objetivos) |
| **SOAR**    | Security Orchestration, Automation and Response |
| **SQL**     | Structured Query Language                       |
| **SSD**     | Solid State Drive                               |
| **SSH**     | Secure Shell                                    |
| **SSL**     | Secure Sockets Layer                            |
| **TLS**     | Transport Layer Security                        |
| **TFM**     | Trabajo Fin de Máster                           |
| **UI**      | User Interface                                  |
| **URL**     | Uniform Resource Locator                        |
| **VBS**     | Visual Basic Script (VBScript) — scripts de persistencia usados por GMinst4ll |
| **VM**      | Virtual Machine                                 |
| **XDR**     | Extended Detection and Response                 |
| **YARA**    | Yet Another Ridiculous Acronym — lenguaje de reglas para identificación de malware |
| **AI**      | Artificial Intelligence (Inteligencia Artificial) |
| **APT**     | Advanced Persistent Threat (Amenaza Persistente Avanzada) |
| **ATT&CK**  | Adversarial Tactics, Techniques, and Common Knowledge (framework de MITRE) |
| **C4**      | Context, Containers, Components, Code — modelo de arquitectura de software |
| **CA**      | Certificate Authority                           |
| **CERT**    | Computer Emergency Response Team                 |
| **CORS**    | Cross-Origin Resource Sharing (Intercambio de Recursos de Origen Cruzado) — configurado en la API de FastAPI y Nginx |
| **CSIRT**   | Computer Security Incident Response Team (Equipo de Respuesta a Incidentes) |
| **CSS**     | Cascading Style Sheets                          |
| **DMZ**     | Demilitarized Zone                              |
| **GDPR**    | General Data Protection Regulation (Reglamento General de Protección de Datos) |
| **HPR**     | Holistic Project Radar (radar de 5 capas y 16 dimensiones para evaluación de proyectos) |
| **HSM**     | Hardware Security Module                        |
| **HTML**    | HyperText Markup Language                       |
| **IaC**     | Infraestructura como Código (Infrastructure as Code) — Docker Compose, Dockerfiles y scripts del repositorio |
| **ISO**     | International Organization for Standardization   |
| **JS**      | JavaScript                                      |
| **JWT**     | JSON Web Token (Token Web JSON) — autenticación HS256 en la API |
| **MITRE**   | MITRE Corporation — organización que mantiene ATT&CK |
| **MFA**     | Multi-Factor Authentication                     |
| **ML**      | Machine Learning (Aprendizaje Automático)        |
| **MTTD**    | Mean Time to Detect (Tiempo Medio de Detección)  |
| **NIST**    | National Institute of Standards and Technology   |
| **NLP**     | Natural Language Processing (Procesamiento de Lenguaje Natural) |
| **OIDC**    | OpenID Connect                                  |
| **OTP**     | One-Time Password                               |
| **OpenSearch** | Motor de búsqueda y análisis open source (fork de Elasticsearch) |
| **PDCA**    | Plan-Do-Check-Act (ciclo de mejora continua)      |
| **RBAC**    | Role-Based Access Control                       |
| **SOC**     | Security Operations Center (Centro de Operaciones de Seguridad) |
| **SSO**     | Single Sign-On                                  |
| **TC**      | Test Case (Caso de Prueba) — identificador de tests E2E (TC-00 a TC-33, TC-KPI-01 a TC-KPI-06) |
| **TCO**     | Total Cost of Ownership (Costo Total de Propiedad) |
| **Tenzir**  | Plataforma de análisis de datos de red (pipeline de eventos) |
| **TOTP**    | Time-based One-Time Password                    |
| **WAF**     | Web Application Firewall                        |
| **WebSocket** | Protocolo de comunicación bidireccional en tiempo real |
| **YAML**    | YAML Ain't Markup Language                      |

## Abreviaturas de Herramientas y Plataformas

| Abreviatura         | Término Completo                                        |
|---------------------|---------------------------------------------------------|
| **TheHive**         | Plataforma de gestión de casos e incidentes             |
| **Cortex**          | Motor de análisis de amenazas e IoCs                    |
| **Shuffle**         | Plataforma de orquestación SOAR                         |
| **MISP**            | Malware Information Sharing Platform                    |
| **Elasticsearch**   | Motor de búsqueda y análisis                            |
| **Redis**           | Sistema de caché y broker de mensajes                   |
| **Grafana**         | Plataforma de visualización de métricas                 |
| **Loki**            | Sistema de agregación de logs                           |
| **Promtail**        | Agente de recolección de logs                           |
| **Nginx**           | Servidor web y proxy inverso                            |
| **MariaDB**         | Sistema de gestión de bases de datos                    |
| **PostgreSQL**      | Sistema de gestión de bases de datos                    |
| **Git**             | Sistema de control de versiones                         |
| **GitHub**          | Plataforma de alojamiento de código                     |
| **Docker Compose**  | Herramienta de orquestación de contenedores             |
| **PowerShell**      | Shell de línea de comandos de Windows                   |
| **Bash**            | Shell de línea de comandos de Unix/Linux                |
| **Python**          | Lenguaje de programación                                |
| **Pytest**          | Framework de testing para Python                        |
| **FastAPI**         | Framework web para Python                               |

## Abreviaturas de Seguridad y Threat Intelligence

| Abreviatura      | Término Completo                                      |
|------------------|-------------------------------------------------------|
| **MITRE ATT&CK** | Adversarial Tactics, Techniques, and Common Knowledge |
| **CISA**         | Cybersecurity and Infrastructure Security Agency      |
| **TLP**          | Traffic Light Protocol                                |
| **CVE**          | Common Vulnerabilities and Exposures                  |
| **CVSS**         | Common Vulnerability Scoring System                   |
| **XSS**          | Cross-Site Scripting                                  |
| **CSRF**         | Cross-Site Request Forgery                            |

## Abreviaturas Académicas y de Investigación

| Abreviatura | Término Completo                                    |
|-------------|-----------------------------------------------------|
| **DOI**     | Digital Object Identifier                           |
| **IEEE**    | Institute of Electrical and Electronics Engineers   |
| **ACM**     | Association for Computing Machinery                 |
| **IJCRT**   | International Journal of Creative Research Thoughts |

## Términos relacionados con testing

- **Collección/collected**: casos de prueba encontrados por `pytest` durante la fase de recolección.
- **Deselected**: casos excluidos por marcadores (`-m`) o filtros.
- **Selected**: casos que finalmente se ejecutarán.
- **Skipped**: casos omitidos en runtime mediante `pytest.skip` (por ejemplo, falta de dependencia externa).
- **Xfail**: caso marcado como fallo esperado; no se usa masivamente en este repositorio, pero puede aparecer en pruebas experimentales.
- **Smoke test**: prueba rápida post-despliegue para verificar que el stack está operativo.
- **Atomic test**: prueba aislada de un componente o escenario con dependencias mínimas.

## Términos relacionados con métricas

- **Observada**: valor real obtenido de las ejecuciones del workflow y almacenado en `soar-metrics`.
- **Objetivo**: valor deseado o umbral de mejora continua definido por el equipo.
- **Umbral (`threshold_p50`, `threshold_p90`)**: valor límite que una métrica observada no debería superar.
- **Cobertura (`coverage`)**: porcentaje de código fuente ejecutado por los tests.

## Uso en documentación

- Al usar un acrónimo por primera vez en un documento, escribir la expansión completa seguida del acrónimo entre paréntesis.
- No emplear acrónimos en títulos de sección sin haberlos definido previamente en el documento.
- Mantener este glosario actualizado cuando se introduzcan nuevos términos técnicos.