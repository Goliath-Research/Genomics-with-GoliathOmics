#!/usr/bin/env bash
# Create a throwaway CA and server certificate for the disposable course database.
# The certificate is valid for the Compose hostname `db`, localhost and 127.0.0.1.
set -euo pipefail

TLS_DIR="${TLS_DIR:-/tls}"
mkdir -p "$TLS_DIR"
if [[ -f "$TLS_DIR/ca.crt" && -f "$TLS_DIR/server.crt" && -f "$TLS_DIR/server.key" ]]; then
  echo "lab TLS already present"
  exit 0
fi

openssl req -x509 -newkey rsa:2048 -nodes -days 2 \
  -subj "/CN=goliath-academy-lab-ca" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign" \
  -keyout "$TLS_DIR/ca.key" -out "$TLS_DIR/ca.crt"
openssl req -newkey rsa:2048 -nodes -subj "/CN=db" \
  -keyout "$TLS_DIR/server.key" -out "$TLS_DIR/server.csr"
printf '%s\n' \
  "subjectAltName=DNS:db,DNS:localhost,IP:127.0.0.1" \
  "basicConstraints=critical,CA:FALSE" \
  "keyUsage=critical,digitalSignature,keyEncipherment" \
  "extendedKeyUsage=serverAuth" > "$TLS_DIR/server.ext"
openssl x509 -req -in "$TLS_DIR/server.csr" -CA "$TLS_DIR/ca.crt" -CAkey "$TLS_DIR/ca.key" \
  -CAcreateserial -days 2 -extfile "$TLS_DIR/server.ext" -out "$TLS_DIR/server.crt"

# Official postgres image runs as uid 999.
chown 999:999 "$TLS_DIR/server.key" "$TLS_DIR/server.crt" "$TLS_DIR/ca.crt" || true
chmod 600 "$TLS_DIR/server.key" "$TLS_DIR/ca.key"
chmod 644 "$TLS_DIR/server.crt" "$TLS_DIR/ca.crt"
echo "lab TLS ready"
