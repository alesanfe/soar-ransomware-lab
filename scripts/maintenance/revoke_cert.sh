#!/usr/bin/env bash
# revoke_cert.sh — revoke a leaf cert under the lab CA and refresh crl.pem.
#
# Usage:  scripts/maintenance/revoke_cert.sh <cert-name> [reason]
#   <cert-name>   leaf file name without extension (e.g. "misp", "cortex")
#   [reason]      optional RFC 5280 reason (default: keyCompromise)
#
# The cert stays revoked in ca-db/index.txt; crl.pem is regenerated and
# lands in the shared certs dir every service mounts at /opt/certs.
# Restart the affected service afterwards so clients learn the new CRL.
set -euo pipefail

CERT_DIR="${CERT_DIR:-infra/docker/config/certs}"
NAME="${1:?usage: revoke_cert.sh <cert-name> [reason]}"
REASON="${2:-keyCompromise}"
CRT="$CERT_DIR/$NAME.crt"
CA_CNF="$CERT_DIR/ca-db/ca.cnf"

[ -f "$CRT" ] || { echo "ERROR: $CRT not found" >&2; exit 1; }
[ -f "$CA_CNF" ] || { echo "ERROR: CA db missing — run scripts/setup/gen_certs.sh first" >&2; exit 1; }

SERIAL=$(openssl x509 -in "$CRT" -noout -serial | cut -d= -f2)
echo ">> Revoking $NAME (serial $SERIAL, reason $REASON)"

openssl ca -config "$CA_CNF" -revoke "$CRT" -crl_reason "$REASON"
openssl ca -config "$CA_CNF" -gencrl -out "$CERT_DIR/crl.pem.new"
mv "$CERT_DIR/crl.pem.new" "$CERT_DIR/crl.pem"

echo ">> crl.pem regenerated — serial $SERIAL revoked"
openssl crl -in "$CERT_DIR/crl.pem" -noout -text | grep -A2 "Serial Number: $SERIAL" \
    | head -3 || echo "   (verify: serial not found in CRL — check output)"
