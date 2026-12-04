# syntax=docker/dockerfile:1
# Scheduled, quiesced, encrypted, replicated backup agent (DR-ZERO-001).
#
# Why a dedicated image instead of the host-side backup_*_stack.sh scripts:
# the scripts need the docker CLI + socket to spawn per-volume helpers —
# giving a scheduled job raw socket access would violate the hardened
# posture. This agent mounts every stateful volume :ro directly and needs
# no docker API at all.
#
# Toolset: aws-cli (S3 replica), openssl (AES-256-CBC encrypt), curl
# (ES/OpenSearch _flush), mariadb-client + postgresql-client + redis +
# sqlite (quiesce calls), bash (fifo-held FTWRL).
ARG ALPINE_VERSION=3.20@sha256:d9e853e87e55526f6b2917df91a2115c36dd7c696a35be12163d44e6e2a4b6bc
FROM alpine:${ALPINE_VERSION}

RUN apk add --no-cache \
        aws-cli \
        bash \
        coreutils \
        curl \
        gzip \
        mariadb-client \
        openssl \
        postgresql16-client \
        redis \
        sqlite \
        tar \
        tzdata

COPY backup-agent.sh /usr/local/bin/backup-agent.sh
RUN chmod 0755 /usr/local/bin/backup-agent.sh

# Runs as root on purpose: backup targets are foreign-owned volume files
# (postgres 70, mysql 999, grafana 472...) — no single non-root uid can
# read them all, and a uid allowlist per volume is unmanageable. The risk
# is bounded by :ro volume mounts (kernel-enforced), cap_drop:[ALL],
# no-new-privileges and a read_only rootfs — all set in compose.
ENTRYPOINT ["/bin/bash", "/usr/local/bin/backup-agent.sh"]
