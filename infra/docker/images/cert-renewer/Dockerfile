# cert-renewer — PKI-EVAL-ZERO: leaf auto-renewal + CRL + secret-age alerts.
# Minimal operator image: openssl (re-issue/CRL), curl+jq (restart via
# docker-socket-proxy), nothing else. Runs unprivileged posture like the
# backup-agent: cap_drop ALL + no-new-privileges + read_only rootfs.
FROM alpine:3.20@sha256:d9e853e87e55526f6b2917df91a2115c36dd7c696a35be12163d44e6e2a4b6bc

RUN apk add --no-cache \
        openssl \
        curl \
        jq \
        ca-certificates

COPY cert-renewer.sh /usr/local/bin/cert-renewer.sh
RUN chmod 0755 /usr/local/bin/cert-renewer.sh && mkdir -p /state

# Runs as root but with cap_drop:[ALL] in compose: openssl re-issue needs
# to read /certs/ca.key (0600) and write renewed leafs back into the
# certs bind — same pattern as backup-agent's DAC_READ_SEARCH scope.
ENTRYPOINT ["/usr/local/bin/cert-renewer.sh"]
