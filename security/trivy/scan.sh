#!/usr/bin/env bash
# Scan Trivy local des images + de la configuration IaC. Rapports dans security/reports/.
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT=security/reports
mkdir -p "$OUT"
TRIVY="docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v $PWD:/src -w /src aquasec/trivy:0.57.1"

for img in devsecops-backend:local devsecops-frontend:local; do
  name=${img%%:*}
  echo ">> Scan image $img"
  $TRIVY image --config security/trivy/trivy.yaml --format table --output "$OUT/$name.txt" "$img"
  $TRIVY image --config security/trivy/trivy.yaml --format json  --output "$OUT/$name.json" "$img"
done

echo ">> Scan configuration (Dockerfile, k8s, Terraform)"
$TRIVY config --config security/trivy/trivy.yaml --format table --output "$OUT/iac.txt" .
echo "Rapports écrits dans $OUT/"
