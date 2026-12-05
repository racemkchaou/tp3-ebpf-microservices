#!/usr/bin/env bash
# Usage : ./k6/run.sh <constant|ramp> <rps> <duree>
#   exemple : ./k6/run.sh constant 50 3m
set -euo pipefail
MODE=${1:-constant}
RATE=${2:-50}
DURATION=${3:-3m}

kubectl apply -f k6/namespace.yaml >/dev/null
kubectl -n load delete job k6 --ignore-not-found >/dev/null
kubectl -n load create configmap k6-script --from-file=k6/load-test.js \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null
sed -e "s/__MODE__/${MODE}/" -e "s/__RATE__/${RATE}/" -e "s/__DURATION__/${DURATION}/" \
  k6/k6-job.yaml | kubectl apply -f -

echo "Attente du pod k6..."
until kubectl -n load get pod -l job-name=k6 -o name 2>/dev/null | grep -q pod; do sleep 1; done
kubectl -n load wait --for=condition=Ready pod -l job-name=k6 --timeout=120s || true
kubectl -n load logs -f job/k6