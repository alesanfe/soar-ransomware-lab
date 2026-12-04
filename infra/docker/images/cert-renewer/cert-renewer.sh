#!/bin/sh
# cert-renewer — PKI-EVAL-ZERO: leaf auto-renewal + CRL maintenance +
# secret-age alerting. Runs a daily cycle:
#
#   1. CRL: ensure ca-db exists and crl.pem is fresh (< CRL_DAYS old).
#   2. LEAF RENEWAL: for each CERT_MAP entry (cert -> containers), if the
#      leaf expires within RENEW_BEFORE_DAYS, re-issue it under the lab
#      CA preserving its SANs, then POST /containers/<name>/restart to
#      the docker-socket-proxy so the service picks up the new cert.
#   3. SECRET AGE: entries in rotation_state.json older than
#      SECRET_MAX_AGE_DAYS emit SECRET_AGE_ALERT lines — promtail ships
#      them to Loki where an alert rule fires (no values, names only).
#
# Writes /state/agent.state as health signal (same pattern as
# backup-agent). Never prints private key or secret material.
set -eu

CERTS=${CERTS_DIR:-/certs}
STATE=${STATE_DIR:-/state}
ROTATION_STATE=${ROTATION_STATE:-/rotation/rotation_state.json}
RENEW_BEFORE_DAYS=${RENEW_BEFORE_DAYS:-30}
SECRET_MAX_AGE_DAYS=${SECRET_MAX_AGE_DAYS:-90}
CRL_DAYS=${CRL_DAYS:-30}
INTERVAL=${CERT_RENEWER_INTERVAL:-86400}
FIRST_DELAY=${CERT_RENEWER_FIRST_DELAY:-60}
DOCKER_HOST=${DOCKER_HOST:-tcp://docker-socket-proxy:2375}
PROJECT=${COMPOSE_PROJECT_NAME:-soar}

# cert -> comma-separated containers restarted after re-issue.
# Server leafs only (client/bundle/jks excluded). oauth2-proxy covers
# both proxy containers; shuffle TLS sidecar owns backend TLS.
CERT_MAP=${CERT_MAP:-"elasticsearch:elasticsearch opensearch:opensearch thehive:thehive cortex:cortex grafana:grafana keycloak:keycloak oauth2-proxy:oauth2_web,oauth2_shuffle misp:misp loki:loki prometheus:prometheus redis:redis shuffle-backend:shuffle_backend_tls taxii:taxii tempo:tempo tenzir-node:tenzir_node"}

log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) [$1] $2"; }
mark() { echo "$1 $(date +%s)" > "$STATE/agent.state.tmp" && mv "$STATE/agent.state.tmp" "$STATE/agent.state"; }

days_left() {  # days_left CERT -> integer days until notAfter
    end=$(openssl x509 -in "$1" -noout -enddate | cut -d= -f2)
    end_s=$(date -d "$end" +%s 2>/dev/null || date -D "%b %d %H:%M:%S %Y" -d "$end" +%s)
    now_s=$(date +%s)
    echo $(( (end_s - now_s) / 86400 ))
}

init_ca_db() {
    # openssl-ca compatible db used only for CRL generation/revocation —
    # issuance itself stays with `openssl x509 -req` (gen_certs parity).
    mkdir -p "$CERTS/ca-db"
    [ -f "$CERTS/ca-db/index.txt" ] || : > "$CERTS/ca-db/index.txt"
    [ -f "$CERTS/ca-db/crlnumber" ] || echo 1000 > "$CERTS/ca-db/crlnumber"
    [ -f "$CERTS/ca-db/serial" ] || cp "$CERTS/ca.srl" "$CERTS/ca-db/serial" 2>/dev/null || echo 1000 > "$CERTS/ca-db/serial"
    cat > "$STATE/ca.cnf" <<EOF
[ca]
default_ca = lab
[lab]
database = $CERTS/ca-db/index.txt
new_certs_dir = $CERTS
certificate = $CERTS/ca.crt
private_key = $CERTS/ca.key
serial = $CERTS/ca-db/serial
crlnumber = $CERTS/ca-db/crlnumber
default_md = sha256
default_crl_days = $CRL_DAYS
default_days = 365
policy = policy_any
[policy_any]
commonName = supplied
EOF
}

regen_crl() {
    openssl ca -config "$STATE/ca.cnf" -gencrl -out "$CERTS/crl.pem.new" 2>/dev/null \
        && mv "$CERTS/crl.pem.new" "$CERTS/crl.pem" \
        && log INFO "crl.pem regenerated (${CRL_DAYS}d validity)"
}

ensure_crl() {
    init_ca_db
    if [ ! -f "$CERTS/crl.pem" ]; then
        regen_crl && return
        log ERROR "CRL_GENERATE_FAILED crl.pem missing"
        return 1
    fi
    # openssl crl -checkend N fails when the CRL expires within N seconds
    if ! openssl crl -in "$CERTS/crl.pem" -noout -checkend $((CRL_DAYS * 43200)) 2>/dev/null; then
        regen_crl || log ERROR "CRL_GENERATE_FAILED refresh"
    fi
}

san_config() {  # san_config CERT CONF — rebuild SAN block from the leaf
    crt=$1; conf=$2
    cn=$(openssl x509 -in "$crt" -noout -subject -nameopt RFC2253 | sed -n 's/.*CN=\([^,]*\).*/\1/p')
    {
        echo "[req]"
        echo "distinguished_name = dn"
        echo "req_extensions = v3_req"
        echo "prompt = no"
        echo "[dn]"
        echo "CN = ${cn:-renewed}"
        echo "[v3_req]"
        # CERT_MAP is server leafs only — EKU/KU are the gen_certs server
        # values (openssl conf needs short names, not the long-form text
        # that `x509 -text` renders).
        echo "keyUsage = digitalSignature, keyEncipherment"
        echo "extendedKeyUsage = serverAuth"
        echo "crlDistributionPoints = URI:file:///opt/certs/crl.pem"
        # Preserve the leaf's SAN list verbatim (DNS + IP entries).
        if openssl x509 -in "$crt" -noout -ext subjectAltName >/dev/null 2>&1; then
            echo "subjectAltName = @alt_names"
            echo "[alt_names]"
            openssl x509 -in "$crt" -noout -ext subjectAltName | tail -n +2 \
                | tr ',' '\n' | sed 's/^ *//' | grep -v '^$' \
                | awk -v i=1 '
                    /^DNS:/ { printf "DNS.%d = %s\n", d++, substr($0, 5) }
                    /^IP Address:/ { printf "IP.%d = %s\n", p++, substr($0, 12) }'
        fi
    } > "$conf"
}

restart_containers() {  # restart_containers "name1,name2"
    for n in $(echo "$1" | tr ',' ' '); do
        c="${PROJECT}_${n}"
        code=$(curl -s -o /dev/null -w '%{http_code}' -X POST \
            "http://docker-socket-proxy:2375/containers/$c/restart" 2>/dev/null || echo 000)
        if [ "$code" = "204" ]; then
            log INFO "RESTARTED $c (leaf renewal pickup)"
        else
            # Optional-profile services may be down — only warn.
            log WARN "RESTART_FAILED $c http=$code"
        fi
    done
}

renew_leaf() {  # renew_leaf NAME
    name=$1; crt="$CERTS/$name.crt"
    [ -f "$crt" ] || { log WARN "no leaf $name — skip"; return 0; }
    [ -f "$CERTS/$name.key" ] || { log WARN "no key $name — skip"; return 0; }
    dl=$(days_left "$crt")
    if [ "$dl" -ge "$RENEW_BEFORE_DAYS" ]; then
        return 0
    fi
    log INFO "RENEWING $name — ${dl}d left (< ${RENEW_BEFORE_DAYS}d)"
    san_config "$crt" "$STATE/$name.cnf"
    openssl req -new -key "$CERTS/$name.key" -out "$STATE/$name.csr" \
        -config "$STATE/$name.cnf" 2>/dev/null || { log ERROR "RENEW_FAILED $name csr"; return 1; }
    openssl x509 -req -days 365 -in "$STATE/$name.csr" \
        -CA "$CERTS/ca.crt" -CAkey "$CERTS/ca.key" \
        -CAcreateserial -out "$STATE/$name.crt" \
        -extensions v3_req -extfile "$STATE/$name.cnf" 2>/dev/null \
        || { log ERROR "RENEW_FAILED $name sign"; return 1; }
    # Sanity gate: the re-issued leaf must carry the SAME SAN set as the
    # source — a malformed san_config must never replace a good cert.
    old_san=$(openssl x509 -in "$crt" -noout -ext subjectAltName 2>/dev/null | tr -d ' ' | sort)
    new_san=$(openssl x509 -in "$STATE/$name.crt" -noout -ext subjectAltName 2>/dev/null | tr -d ' ' | sort)
    if [ "$old_san" != "$new_san" ]; then
        log ERROR "RENEW_FAILED $name san-mismatch — kept old cert"
        rm -f "$STATE/$name.csr" "$STATE/$name.crt" "$STATE/$name.cnf"
        return 1
    fi
    # Atomic replace so a service restarting mid-write never sees a
    # truncated cert.
    cat "$STATE/$name.crt" > "$CERTS/$name.crt.new" && mv "$CERTS/$name.crt.new" "$crt"
    rm -f "$STATE/$name.csr" "$STATE/$name.crt" "$STATE/$name.cnf"
    touch "$STATE/.renewed.$name"
    log INFO "CERT_RENEWED $name (was ${dl}d left)"
    return 0
}

check_secret_age() {
    [ -f "$ROTATION_STATE" ] || return 0
    now_s=$(date +%s)
    jq -r 'to_entries[] | "\(.key) \(.value)"' "$ROTATION_STATE" 2>/dev/null \
        | while read -r name ts; do
            age_d=$(( (now_s - ts) / 86400 ))
            if [ "$age_d" -gt "$SECRET_MAX_AGE_DAYS" ]; then
                log WARN "SECRET_AGE_ALERT $name age=${age_d}d limit=${SECRET_MAX_AGE_DAYS}d"
            fi
        done
}

cycle() {
    log INFO "cycle start"
    rc=0
    ensure_crl || rc=1
    for entry in $CERT_MAP; do
        renew_leaf "${entry%%:*}" || rc=1
    done
    # Restart pass — only for leafs re-issued THIS cycle (marker files).
    for entry in $CERT_MAP; do
        cert=${entry%%:*}; targets=${entry#*:}
        if [ -f "$STATE/.renewed.$cert" ]; then
            rm -f "$STATE/.renewed.$cert"
            restart_containers "$targets"
        fi
    done
    check_secret_age
    if [ $rc -eq 0 ]; then mark healthy; else mark degraded; fi
    log INFO "cycle complete"
}

sleep "$FIRST_DELAY"
while :; do
    cycle || true
    sleep "$INTERVAL"
done
