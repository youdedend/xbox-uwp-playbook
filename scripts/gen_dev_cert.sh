#!/usr/bin/env bash
# gen_dev_cert.sh — Zero-PC Xbox Dev Mode Self-Signed Certificate Generator
#
# Generates a Windows signtool.exe-compatible PKCS#12 (.pfx) + DER (.cer)
# with Code Signing EKU (1.3.6.1.5.5.7.3.3) and legacy PBE-SHA1-3DES encryption
# so OpenSSL 3.x output is 100% accepted by Windows signtool.exe and Xbox Dev Mode.
#
# Usage:
#   ./scripts/gen_dev_cert.sh "CN=MyXboxPort" ./certs/dev_test.pfx [password]
#
# Example:
#   ./scripts/gen_dev_cert.sh "CN=BloodborneXboxDev" certs/dev_test.pfx devmode
#
# Outputs:
#   <out.pfx>  — Commit once (or store base64 in XBOX_CERT_PFX_BASE64) for in-place MSIX upgrades
#   <out.cer>  — Upload alongside .msix in Xbox Device Portal on first install

set -euo pipefail

if [[ $# -lt 2 || $# -gt 3 ]]; then
  echo "Usage: $0 \"CN=<PublisherName>\" <output.pfx> [password=devmode]" >&2
  exit 1
fi

SUBJECT_CN="$1"
OUT_PFX="$2"
PASSWORD="${3:-devmode}"

if [[ "$SUBJECT_CN" != CN=* ]]; then
  echo "ERROR: Subject must start with 'CN=' (e.g., \"CN=MyXboxPort\") so it matches AppxManifest.xml <Identity Publisher=\"...\"> byte-for-byte." >&2
  exit 1
fi

if ! command -v openssl >/dev/null 2>&1; then
  echo "ERROR: openssl is required (install via apt/brew/pkg)." >&2
  exit 1
fi

OUT_DIR="$(dirname "$OUT_PFX")"
mkdir -p "$OUT_DIR"

OUT_CER="${OUT_PFX%.pfx}.cer"
if [[ "$OUT_CER" == "$OUT_PFX" ]]; then
  OUT_CER="${OUT_PFX}.cer"
fi

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

EXT_CNF="$TMP_DIR/codesign.cnf"
cat > "$EXT_CNF" <<EOF
[req]
distinguished_name = dn
x509_extensions = v3_codesign
prompt = no

[dn]
CN = ${SUBJECT_CN#CN=}

[v3_codesign]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature
extendedKeyUsage = critical,1.3.6.1.5.5.7.3.3
subjectKeyIdentifier = hash
EOF

echo "[1/4] Generating RSA-2048 self-signed Code Signing certificate (${SUBJECT_CN}, valid 5 years)..."
openssl req -x509 -newkey rsa:2048 -sha256 -days 1825 -nodes \
  -config "$EXT_CNF" \
  -keyout "$TMP_DIR/key.pem" \
  -out "$TMP_DIR/cert.pem" 2>/dev/null

echo "[2/4] Exporting DER certificate -> ${OUT_CER}"
openssl x509 -in "$TMP_DIR/cert.pem" -outform DER -out "$OUT_CER"

echo "[3/4] Exporting Windows signtool-compatible PKCS#12 (.pfx) -> ${OUT_PFX}"
# OpenSSL 3 defaults to AES-256-CBC/PBES2 which breaks older Windows signtool.exe / X509Certificate2.
# Force PBE-SHA1-3DES + sha1 MAC for guaranteed Windows & Xbox Dev Mode compatibility.
openssl pkcs12 -export \
  -out "$OUT_PFX" \
  -inkey "$TMP_DIR/key.pem" \
  -in "$TMP_DIR/cert.pem" \
  -name "${SUBJECT_CN#CN=}" \
  -certpbe PBE-SHA1-3DES \
  -keypbe PBE-SHA1-3DES \
  -macalg sha1 \
  -passout "pass:${PASSWORD}"

echo "[4/4] Verifying DER certificate & PKCS#12 bundle..."
openssl x509 -inform DER -in "$OUT_CER" -noout -subject -dates -ext extendedKeyUsage
openssl pkcs12 -in "$OUT_PFX" -passin "pass:${PASSWORD}" -noout -info >/dev/null 2>&1

echo ""
echo "SUCCESS!"
echo "  PFX: ${OUT_PFX}  (password: ${PASSWORD})"
echo "  CER: ${OUT_CER}"
echo "  AppxManifest.xml: <Identity ... Publisher=\"${SUBJECT_CN}\" />"
echo ""
echo "Optional GitHub Secret (base64):"
echo "  base64 -w 0 \"${OUT_PFX}\"   # save as XBOX_CERT_PFX_BASE64"
