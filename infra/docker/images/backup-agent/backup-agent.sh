#!/usr/bin/env bash
# backup-agent — scheduled application-consistent encrypted backups with an
# S3 replica (DR-ZERO-001..004). Runs forever inside the stack; one backup
# set per BACKUP_AGENT_INTERVAL seconds.
#
# Pipeline per cycle:
#   quiesce  — ES/OpenSearch _flush, redis SAVE, postgres CHECKPOINT,
#              sqlite wal_checkpoint(TRUNCATE), MariaDB FTWRL held over a
#              fifo during its tar (real point-in-time, not crash-only)
#   archive  — tar.gz every /sources/<name> into /backups/agent/<ts>/
#   encrypt  — AES-256-CBC / PBKDF2-600k, identical format to
#              backup_*_stack.sh so the same drill restores agent sets
#   manifest — manifest.json + SHA256SUMS (drill-compatible)
#   replica  — aws s3 cp set -> s3://$BACKUP_S3_BUCKET/<ts>/ (scoped creds)
#   prune    — local + remote retention, keep $BACKUP_KEEP newest sets
#
# Health: touches /backups/.agent-heartbeat after each successful cycle;
# the compose healthcheck fails when it goes stale. A failed cycle writes
# the reason to /backups/.agent-state.
set -euo pipefail

SOURCES_DIR="${BACKUP_SOURCES_DIR:-/sources}"
OUT_ROOT="${BACKUP_OUT_ROOT:-/backups/agent}"
INTERVAL="${BACKUP_AGENT_INTERVAL:-86400}"
KEEP="${BACKUP_KEEP:-5}"
S3_BUCKET="${BACKUP_S3_BUCKET:-backups}"
S3_ENDPOINT="${BACKUP_S3_ENDPOINT:-http://s3:8333}"
FIRST_DELAY="${BACKUP_AGENT_FIRST_DELAY:-120}"
STAMP="/backups/.agent-heartbeat"
STATE="/backups/.agent-state"
CA="/certs/ca.crt"
LOCKFIFO=""

log() { printf '%s [backup-agent] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }

fail() {
    log "ERROR: $*"
    echo "$(date -u +%FT%TZ) FAIL: $*" >"$STATE" 2>/dev/null || true
    exit 1
}

# ------------------------------------------------------------------ env
required_vars=(
    BACKUP_PASSPHRASE
    BACKUP_S3_ACCESS_KEY BACKUP_S3_SECRET_KEY
    ELASTIC_PASSWORD OPENSEARCH_PASSWORD
    REDIS_PASSWORD GRAFANA_DATABASE_PASSWORD MISP_DB_PASSWORD
)
for v in "${required_vars[@]}"; do
    [ -n "${!v:-}" ] || fail "required env $v unset"
done
export BACKUP_PASSPHRASE
export AWS_ACCESS_KEY_ID="$BACKUP_S3_ACCESS_KEY"
export AWS_SECRET_ACCESS_KEY="$BACKUP_S3_SECRET_KEY"
export AWS_EC2_METADATA_DISABLED=true
export AWS_DEFAULT_REGION=us-east-1

# Constrain awscli memory: the agent runs under a small cgroup limit and
# `s3 sync` buffers concurrent_requests x chunksize. Default 10x8MB plus
# the Python runtime OOM'd (Errno 12) on 160-195MB archives. 4x8MB keeps
# upload memory under ~64MB regardless of archive size.
AWS_CONFIG_FILE="$(mktemp)"
export AWS_CONFIG_FILE
cat >"$AWS_CONFIG_FILE" <<'EOF'
[default]
s3 =
    max_concurrent_requests = 4
    multipart_chunksize = 8MB
    multipart_threshold = 8MB
    max_queue_size = 100
EOF

# -------------------------------------------------------------- wait_ready
wait_ready() {
    local deadline=$(( $(date +%s) + 600 )) ok=0
    while [ "$(date +%s)" -lt "$deadline" ]; do
        ok=0
        curl -sf --cacert "$CA" -u "elastic:${ELASTIC_PASSWORD}" \
            "https://elasticsearch:9200/_cluster/health" >/dev/null 2>&1 && ok=$((ok + 1))
        curl -sf --cacert "$CA" -u "admin:${OPENSEARCH_PASSWORD}" \
            "https://opensearch:9200/_cluster/health" >/dev/null 2>&1 && ok=$((ok + 1))
        # S3 root returns 403 to anonymous — probe the master status API
        curl -sf "http://s3:9333/cluster/status" >/dev/null 2>&1 && ok=$((ok + 1))
        [ "$ok" -eq 3 ] && { log "dependencies ready"; return 0; }
        sleep 10
    done
    fail "dependencies not ready after 600s"
}

# ----------------------------------------------------------------- quiesce
mysql_lock_acquire() {
    LOCKFIFO="$(mktemp -u)"
    mkfifo "$LOCKFIFO"
    # 'misp'@'%' holds RELOAD (initdb grant) — mariadb root is localhost-only
    mariadb --batch --skip-ssl-verify-server-cert \
        -h misp-db -umisp -p"${MISP_DB_PASSWORD}" <"$LOCKFIFO" &
    MYSQL_LOCK_PID=$!
    exec 9>"$LOCKFIFO"
    printf 'FLUSH TABLES WITH READ LOCK;\n' >&9
    sleep 2
    kill -0 "$MYSQL_LOCK_PID" 2>/dev/null \
        || fail "mariadb lock session died"
    log "mariadb: FTWRL held"
}

mysql_lock_release() {
    printf 'UNLOCK TABLES;\n' >&9 || true
    exec 9>&- || true
    wait "${MYSQL_LOCK_PID:-}" 2>/dev/null || true
    [ -n "$LOCKFIFO" ] && rm -f "$LOCKFIFO"
    log "mariadb: lock released"
}

quiesce() {
    curl -sf --cacert "$CA" -u "elastic:${ELASTIC_PASSWORD}" \
        -XPOST "https://elasticsearch:9200/_flush" >/dev/null \
        || fail "elasticsearch _flush"
    curl -sf --cacert "$CA" -u "admin:${OPENSEARCH_PASSWORD}" \
        -XPOST "https://opensearch:9200/_flush" >/dev/null \
        || fail "opensearch _flush"
    redis-cli --tls --cacert "$CA" -h redis -p 6379 \
        -a "${REDIS_PASSWORD}" --no-auth-warning SAVE >/dev/null \
        || log "WARN: redis SAVE failed (continuing — RDB stays crash-safe)"
    PGPASSWORD="${GRAFANA_DATABASE_PASSWORD}" psql \
        "host=grafana-db port=5432 user=grafana dbname=grafana sslmode=disable" \
        -c CHECKPOINT >/dev/null \
        || log "WARN: postgres CHECKPOINT failed (WAL replay covers crash)"
    log "quiesce complete"
}

# ------------------------------------------------------------------ archive
encrypt_one() {  # $1=tgz path — same cipher as backup_*_stack.sh
    openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt \
        -pass env:BACKUP_PASSPHRASE -in "$1" -out "$1.enc" \
        || return 1
    rm -f "$1"
}

archive_one() {  # $1=name  $2=srcdir  $3=outdir
    local name="$1" src="$2" out="$3" tgz="$3/$1.tar.gz" members rc=0 stage=""
    # api_data: sqlite .backup writes a consistent snapshot into /tmp —
    # the live -wal is merged in, then dropped so restore is clean.
    if [ "$name" = "api_data" ] && [ -f "$src/soar_data.db" ]; then
        stage="$(mktemp -d)"
        cp -a "$src/." "$stage/" 2>/dev/null || true
        sqlite3 "$src/soar_data.db" ".backup '$stage/soar_data.db'" \
            || log "WARN: sqlite .backup failed — archiving raw dir"
        rm -f "$stage/soar_data.db-wal" "$stage/soar_data.db-shm"
        src="$stage"
    fi
    # tar rc: 0 ok | 1 some files changed mid-read (live logs/WALs — the
    # archive is still valid, that member is just a slightly stale copy)
    # | 2 fatal. Accept 1 as success-with-warning, fail on 2+.
    tar -C "$src" -czf "$tgz" . || rc=$?
    [ "$rc" -le 1 ] || { [ -n "$stage" ] && rm -rf "$stage"; log "FAIL  $name tar (rc=$rc)"; return 1; }
    [ "$rc" -eq 1 ] && log "WARN  $name: file(s) changed mid-read"
    [ -n "$stage" ] && rm -rf "$stage"
    members="$(tar tzf "$tgz" | wc -l)"
    [ "$members" -gt 0 ] || { log "FAIL  $name empty archive"; return 1; }
    encrypt_one "$tgz" || { log "FAIL  $name encrypt"; return 1; }
    sha256sum "$tgz.enc" | awk -v n="$name" '{print $1"  "n".tar.gz.enc"}' \
        >>"$out/SHA256SUMS"
    log "OK    $name (${members} members)"
}

write_manifest() {  # $1=outdir $2=ts
    {
        printf '{\n  "ts": "%s",\n  "producer": "backup-agent",\n' "$2"
        printf '  "quiesced": true,\n  "encrypted": "aes-256-cbc/pbkdf2-600k",\n'
        printf '  "archives": ['
        first=1
        for f in "$1"/*.tar.gz.enc; do
            [ "$first" -eq 0 ] && printf ','
            first=0
            printf '\n    "%s"' "$(basename "$f")"
        done
        printf '\n  ]\n}\n'
    } >"$1/manifest.json" 2>/dev/null || {
        # manifest.json is metadata — never fail the set on it
        log "WARN: manifest write failed"
    }
}

# ------------------------------------------------------------------ upload
replica_upload() {  # $1=outdir $2=ts
    # `s3 sync` skips already-uploaded objects — retry-safe after
    # transient failures (raft leader election, gateway restart).
    #
    # s3_* archives are the SeaweedFS volume data itself: replicating
    # them INTO the store they describe is self-referential (each cycle
    # re-uploads the previous replica's bytes — compounding growth) and
    # useless for DR (they die with the store). They stay in the local
    # set only, where a corrupted-volume-on-live-host restore can use
    # them.
    local attempt
    for attempt in 1 2 3; do
        if aws --endpoint-url "$S3_ENDPOINT" s3 sync \
            "$1" "s3://${S3_BUCKET}/$2/" --no-progress \
            --exclude 's3_*.tar.gz.enc'; then
            log "OK    replica s3://${S3_BUCKET}/$2/"
            return 0
        fi
        log "WARN  s3 upload attempt $attempt failed — retrying in 20s"
        sleep 20
    done
    log "FAIL  s3 upload $2"
    return 1
}

# ------------------------------------------------------------------- prune
prune_local() {
    find "$OUT_ROOT" -mindepth 1 -maxdepth 1 -type d | sort -r \
        | tail -n "+$((KEEP + 1))" \
        | while read -r d; do rm -rf "$d"; log "pruned local $(basename "$d")"; done
}

prune_remote() {
    aws --endpoint-url "$S3_ENDPOINT" s3 ls "s3://${S3_BUCKET}/" \
        | awk '{print $2}' | tr -d '/' | sort -r \
        | tail -n "+$((KEEP + 1))" \
        | while read -r d; do
            aws --endpoint-url "$S3_ENDPOINT" s3 rm --recursive \
                "s3://${S3_BUCKET}/$d" --no-progress >/dev/null \
                && log "pruned remote $d"
        done || log "WARN: remote prune skipped"
}

# -------------------------------------------------------------- one cycle
run_cycle() {
    local ts out
    ts="$(date -u +%Y%m%dT%H%M%SZ)"
    out="$OUT_ROOT/$ts"
    mkdir -p "$out"

    quiesce

    local rc=0 locked=0
    for src in "$SOURCES_DIR"/*/; do
        name="$(basename "$src")"
        if [ "$name" = "misp_db" ]; then
            mysql_lock_acquire && locked=1
        fi
        archive_one "$name" "$src" "$out" || rc=1
        [ "$locked" -eq 1 ] && { mysql_lock_release; locked=0; }
    done

    if [ "$rc" -ne 0 ]; then
        rm -rf "$out"   # never leave a partial set in the backup root
        fail "one or more archives failed"
    fi

    write_manifest "$out" "$ts"
    replica_upload "$out" "$ts" || fail "replica upload failed"
    prune_local
    prune_remote

    date -u +%FT%TZ >"$STAMP"
    echo "$(date -u +%FT%TZ) OK $ts" >"$STATE"
    log "cycle complete: $ts"
}

# -------------------------------------------------------------------- main
log "starting (interval=${INTERVAL}s keep=${KEEP} bucket=${S3_BUCKET})"
wait_ready
sleep "$FIRST_DELAY"
while :; do
    run_cycle
    sleep "$INTERVAL"
done
