#!/bin/bash
#
# SOAR Ransomware Lab - Certificate Generation Script
# This script generates SSL/TLS certificates for secure communications
#

set -euo pipefail

# Git Bash (MSYS) rewrites -subj "/C=US/..." as a Windows path and openssl
# rejects the mangled DN — opt out of path conversion for this script.
export MSYS_NO_PATHCONV=1

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CERT_DIR="${CERT_DIR:-$SCRIPT_DIR/../../infra/docker/config/certs}"
# With MSYS_NO_PATHCONV=1 openssl.exe receives the literal /c/... MSYS path
# and silently fails to open output files — normalize to Windows form.
if command -v cygpath >/dev/null 2>&1; then
    CERT_DIR="$(cd "$CERT_DIR" 2>/dev/null && cygpath -m "$PWD" || echo "$CERT_DIR")"
fi
LOG_DIR="${LOG_DIR:-$CERT_DIR/.logs}"
LOG_FILE="${LOG_DIR}/gen_certs.log"

# Certificate settings
COUNTRY="${CERT_COUNTRY:-US}"
STATE="${CERT_STATE:-California}"
CITY="${CERT_CITY:-San Francisco}"
ORGANIZATION="${CERT_ORG:-SOAR Ransomware Lab}"
ORG_UNIT="${CERT_ORG_UNIT:-Security Team}"
COMMON_NAME="${CERT_CN:-localhost}"
EMAIL="${CERT_EMAIL:-security@soar-lab.local}"

# Logging function
log() {
    local level="$1"
    shift
    local message="$*"
    local timestamp
    timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "${timestamp} [${level}] ${message}" | tee -a "${LOG_FILE}"
}

# Function to check if OpenSSL is available
check_openssl() {
    if ! command -v openssl >/dev/null 2>&1; then
        log "ERROR" "OpenSSL is not installed or not in PATH"
        exit 1
    fi
}

# Function to create directories
create_directories() {
    mkdir -p "$CERT_DIR"
    mkdir -p "$LOG_DIR"
    log "INFO" "Created directories: $CERT_DIR, $LOG_DIR"
}

# Function to generate CA certificate
generate_ca() {
    # Idempotent: an existing CA is reused so that adding a service cert
    # later (e.g. gen_certs.sh tenzir-node) does not silently rotate the
    # CA and invalidate every issued certificate.
    if [[ -f "$CERT_DIR/ca.key" && -f "$CERT_DIR/ca.crt" ]]; then
        log "INFO" "CA already exists — reusing it (delete $CERT_DIR to force rotation)"
        return 0
    fi
    log "INFO" "Generating CA certificate"
    
    # Generate CA private key
    openssl genrsa -out "$CERT_DIR/ca.key" 4096 2>/dev/null
    chmod 600 "$CERT_DIR/ca.key"
    
    # Generate CA certificate
    openssl req -new -x509 -days 3650 -key "$CERT_DIR/ca.key" \
        -out "$CERT_DIR/ca.crt" \
        -subj "/C=$COUNTRY/ST=$STATE/L=$CITY/O=$ORGANIZATION/OU=$ORG_UNIT/CN=$ORGANIZATION CA/emailAddress=$EMAIL" \
        2>/dev/null
    
    log "INFO" "CA certificate generated successfully"
}

# Function to generate server certificate
generate_server_cert() {
    local hostname="$1"
    log "INFO" "Generating server certificate for $hostname"
    
    # Create config file for SAN
    local config_file="$CERT_DIR/${hostname}.conf"
    cat > "$config_file" << EOF
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
C = $COUNTRY
ST = $STATE
L = $CITY
O = $ORGANIZATION
OU = $ORG_UNIT
CN = $hostname
emailAddress = $EMAIL

[v3_req]
# TLS 1.3/ECDHE require digitalSignature on the server cert — without it
# Chromium aborts with ERR_SSL_KEY_USAGE_INCOMPATIBLE even when the CA is
# trusted or https errors are ignored.
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
# PKI-ZERO: every leaf carries the CRL location (shared certs mount).
crlDistributionPoints = URI:file:///opt/certs/crl.pem
subjectAltName = @alt_names

[alt_names]
DNS.1 = $hostname
DNS.2 = localhost
IP.1 = 127.0.0.1
EOF

    # Generate private key
    openssl genrsa -out "$CERT_DIR/${hostname}.key" 2048 2>/dev/null
    chmod 600 "$CERT_DIR/${hostname}.key"
    
    # Generate certificate signing request
    openssl req -new -key "$CERT_DIR/${hostname}.key" \
        -out "$CERT_DIR/${hostname}.csr" \
        -config "$config_file" \
        2>/dev/null
    
    # Sign certificate with CA
    openssl x509 -req -days 365 -in "$CERT_DIR/${hostname}.csr" \
        -CA "$CERT_DIR/ca.crt" -CAkey "$CERT_DIR/ca.key" \
        -CAcreateserial -out "$CERT_DIR/${hostname}.crt" \
        -extensions v3_req -extfile "$config_file" \
        2>/dev/null
    
    # Clean up CSR and config
    rm -f "$CERT_DIR/${hostname}.csr" "$config_file"
    
    log "INFO" "Server certificate for $hostname generated successfully"
}

# Function to generate client certificate
generate_client_cert() {
    local client_name="$1"
    log "INFO" "Generating client certificate for $client_name"
    
    # Create config file
    local config_file="$CERT_DIR/${client_name}.conf"
    cat > "$config_file" << EOF
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
C = $COUNTRY
ST = $STATE
L = $CITY
O = $ORGANIZATION
OU = $ORG_UNIT
CN = $client_name
emailAddress = $EMAIL

[v3_req]
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = clientAuth
crlDistributionPoints = URI:file:///opt/certs/crl.pem
EOF

    # Generate private key
    openssl genrsa -out "$CERT_DIR/${client_name}.key" 2048 2>/dev/null
    chmod 600 "$CERT_DIR/${client_name}.key"
    
    # Generate certificate signing request
    openssl req -new -key "$CERT_DIR/${client_name}.key" \
        -out "$CERT_DIR/${client_name}.csr" \
        -config "$config_file" \
        2>/dev/null
    
    # Sign certificate with CA
    openssl x509 -req -days 365 -in "$CERT_DIR/${client_name}.csr" \
        -CA "$CERT_DIR/ca.crt" -CAkey "$CERT_DIR/ca.key" \
        -CAcreateserial -out "$CERT_DIR/${client_name}.crt" \
        -extensions v3_req -extfile "$config_file" \
        2>/dev/null
    
    # Clean up CSR and config
    rm -f "$CERT_DIR/${client_name}.csr" "$config_file"
    
    log "INFO" "Client certificate for $client_name generated successfully"
}

# PKI-ZERO: openssl-ca compatible db + initial empty CRL. The renewer
# keeps crl.pem fresh; revoke_cert.sh adds revoked serials to it.
init_ca_db() {
    mkdir -p "$CERT_DIR/ca-db"
    [ -f "$CERT_DIR/ca-db/index.txt" ] || : > "$CERT_DIR/ca-db/index.txt"
    [ -f "$CERT_DIR/ca-db/crlnumber" ] || echo 1000 > "$CERT_DIR/ca-db/crlnumber"
    [ -f "$CERT_DIR/ca-db/serial" ] || cp "$CERT_DIR/ca.srl" "$CERT_DIR/ca-db/serial" 2>/dev/null \
        || echo 1000 > "$CERT_DIR/ca-db/serial"
    cat > "$CERT_DIR/ca-db/ca.cnf" << EOF
[ca]
default_ca = lab
[lab]
database = $CERT_DIR/ca-db/index.txt
new_certs_dir = $CERT_DIR
certificate = $CERT_DIR/ca.crt
private_key = $CERT_DIR/ca.key
serial = $CERT_DIR/ca-db/serial
crlnumber = $CERT_DIR/ca-db/crlnumber
default_md = sha256
default_crl_days = 30
default_days = 365
policy = policy_any
[policy_any]
commonName = supplied
EOF
    chmod 600 "$CERT_DIR/ca-db/index.txt" "$CERT_DIR/ca-db/crlnumber" 2>/dev/null || true
}

generate_crl() {
    init_ca_db
    if openssl ca -config "$CERT_DIR/ca-db/ca.cnf" -gencrl \
            -out "$CERT_DIR/crl.pem" 2>/dev/null; then
        log "INFO" "CRL generated: $CERT_DIR/crl.pem"
    else
        log "WARN" "CRL generation failed — cert-renewer will retry"
    fi
}

# Function to verify certificates
verify_certificates() {
    log "INFO" "Verifying generated certificates"
    
    # Verify CA certificate
    if openssl x509 -in "$CERT_DIR/ca.crt" -text -noout >/dev/null 2>&1; then
        log "INFO" "CA certificate verified"
    else
        log "ERROR" "CA certificate verification failed"
        return 1
    fi
    
    # Verify server certificates — only certs ISSUED by this CA belong in
    # the check. Bundle files (ca-bundle.crt, debian-ca-plus-lab.crt) hold
    # public roots that were never signed here; verifying them against the
    # lab CA made --verify fail unconditionally once they existed.
    local ca_subject
    ca_subject=$(openssl x509 -in "$CERT_DIR/ca.crt" -noout -subject -nameopt RFC2253 \
        | sed 's/^subject=//')
    for cert in "$CERT_DIR"/*.crt; do
        if [[ "$cert" != "$CERT_DIR/ca.crt" ]]; then
            local hostname issuer
            hostname=$(basename "$cert" .crt)
            issuer=$(openssl x509 -in "$cert" -noout -issuer -nameopt RFC2253 2>/dev/null \
                | sed 's/^issuer=//')
            if [[ "$issuer" != "$ca_subject" ]]; then
                log "INFO" "Skipping $hostname (not issued by lab CA)"
                continue
            fi
            if openssl verify -CAfile "$CERT_DIR/ca.crt" "$cert" >/dev/null 2>&1; then
                log "INFO" "Certificate for $hostname verified"
            else
                log "ERROR" "Certificate verification failed for $hostname"
                return 1
            fi
        fi
    done
    
    log "INFO" "All certificates verified successfully"
}

# Function to create certificate bundle
create_bundle() {
    log "INFO" "Creating certificate bundle"
    
    # Create full chain file
    cat "$CERT_DIR/ca.crt" > "$CERT_DIR/fullchain.pem"
    
    log "INFO" "Certificate bundle created: $CERT_DIR/fullchain.pem"
}

# Function to display certificate info
show_cert_info() {
    local cert_file="$1"
    
    if [[ -f "$cert_file" ]]; then
        echo "Certificate Information for $cert_file:"
        echo "=========================================="
        openssl x509 -in "$cert_file" -text -noout | grep -E "(Subject:|Issuer:|Not Before:|Not After:)"
        echo ""
    fi
}

# Function to display help
show_help() {
    cat << EOF
SOAR Ransomware Lab - Certificate Generation Script

Usage: $0 [OPTIONS] [HOSTNAME...]

Options:
    -c, --cert-dir DIR       Certificate directory (default: ../certs)
    -l, --log-dir DIR        Log directory (default: /var/log/soar-lab)
    -C, --country COUNTRY    Country code (default: US)
    -S, --state STATE        State/province (default: California)
    -L, --city CITY          City (default: San Francisco)
    -O, --organization ORG   Organization (default: SOAR Ransomware Lab)
    -U, --org-unit UNIT       Organizational unit (default: Security Team)
    -e, --email EMAIL        Email address (default: security@soar-lab.local)
    -n, --common-name NAME    Common name (default: localhost)
    -v, --verify             Verify existing certificates
    -i, --info FILE          Show certificate information
    -h, --help              Show this help message

Examples:
    $0                                    # Generate CA and localhost cert
    $0 thehive cortex                    # Generate certs for specific hosts
    $0 -c /etc/ssl/certs -O "My Org" web # Custom directory and org
    $0 --verify                          # Verify all certificates
    $0 --info /path/to/cert.crt         # Show certificate info

Description:
    This script generates SSL/TLS certificates for secure communications
    in the SOAR Ransomware Lab environment. It creates a Certificate
    Authority and server/client certificates with proper SAN extensions.

EOF
}

# Main function
main() {
    local verify_only=false
    local show_info=""
    local hostnames=()
    
    # Parse command line arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            -c|--cert-dir)
                CERT_DIR="$2"
                shift 2
                ;;
            -l|--log-dir)
                LOG_DIR="$2"
                LOG_FILE="${LOG_DIR}/gen_certs.log"
                shift 2
                ;;
            -C|--country)
                COUNTRY="$2"
                shift 2
                ;;
            -S|--state)
                STATE="$2"
                shift 2
                ;;
            -L|--city)
                CITY="$2"
                shift 2
                ;;
            -O|--organization)
                ORGANIZATION="$2"
                shift 2
                ;;
            -U|--org-unit)
                ORG_UNIT="$2"
                shift 2
                ;;
            -e|--email)
                EMAIL="$2"
                shift 2
                ;;
            -n|--common-name)
                COMMON_NAME="$2"
                shift 2
                ;;
            -v|--verify)
                verify_only=true
                shift
                ;;
            -i|--info)
                show_info="$2"
                shift 2
                ;;
            -h|--help)
                show_help
                exit 0
                ;;
            -*)
                log "ERROR" "Unknown option: $1"
                show_help
                exit 1
                ;;
            *)
                hostnames+=("$1")
                shift
                ;;
        esac
    done
    
    # Handle special modes
    if [[ -n "$show_info" ]]; then
        show_cert_info "$show_info"
        exit 0
    fi
    
    if [[ "$verify_only" == true ]]; then
        verify_certificates
        exit $?
    fi
    
    # Check prerequisites
    check_openssl
    
    # Create directories
    create_directories
    
    # Set default hostname if none provided
    if [[ ${#hostnames[@]} -eq 0 ]]; then
        hostnames=("$COMMON_NAME")
    fi
    
    log "INFO" "Starting certificate generation"
    log "INFO" "Certificate directory: $CERT_DIR"
    log "INFO" "Hostnames: ${hostnames[*]}"
    
    # Generate CA certificate
    generate_ca
    
    # Generate server certificates
    for hostname in "${hostnames[@]}"; do
        generate_server_cert "$hostname"
    done
    
    # Create certificate bundle
    create_bundle
    
    # PKI-ZERO: CA db + initial CRL (empty — revocation is via
    # scripts/maintenance/revoke_cert.sh)
    generate_crl
    
    # Verify all certificates
    verify_certificates
    
    log "INFO" "Certificate generation completed successfully"
    log "INFO" "Generated files:"
    log "INFO" "  - $CERT_DIR/ca.key (CA private key)"
    log "INFO" "  - $CERT_DIR/ca.crt (CA certificate)"
    log "INFO" "  - $CERT_DIR/fullchain.pem (Certificate bundle)"
    
    for hostname in "${hostnames[@]}"; do
        log "INFO" "  - $CERT_DIR/${hostname}.key (Private key)"
        log "INFO" "  - $CERT_DIR/${hostname}.crt (Certificate)"
    done
}

# Run main function with all arguments
main "$@"
