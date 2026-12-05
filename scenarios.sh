
#!/usr/bin/env bash
# Regimes de test du TP3.
# Usage : ./scenarios.sh <nominal|errors|tail|saturation>

set -euo pipefail

NS=perf-lab
D=deployment/pricing-engine

regime() {
  # regime <ERROR_RATE> <SLOW_PROBABILITY> <CPU_BURN_MS> <limite_cpu>

  # Mettre en pause uniquement si le Deployment ne l'est pas déjà.
  PAUSED=$(kubectl -n "$NS" get "$D" -o jsonpath='{.spec.paused}')

  if [[ "$PAUSED" != "true" ]]; then
    kubectl -n "$NS" rollout pause "$D" >/dev/null
  fi

  kubectl -n "$NS" set env "$D" \
    BASE_LATENCY_MS=15 \
    SLOW_LATENCY_MS=600 \
    ERROR_RATE="$1" \
    SLOW_PROBABILITY="$2" \
    CPU_BURN_MS="$3" >/dev/null

  if [[ "$4" == "0" ]]; then
    kubectl -n "$NS" set resources "$D" \
      --limits=cpu- \
      --limits=memory=128Mi >/dev/null
  else
    kubectl -n "$NS" set resources "$D" \
      --limits=cpu="$4",memory=128Mi >/dev/null
  fi

  kubectl -n "$NS" rollout resume "$D" >/dev/null
  kubectl -n "$NS" rollout status "$D"

  echo "--- Configuration appliquee ---"

  kubectl -n "$NS" get "$D" \
    -o jsonpath='{.spec.template.spec.containers[0].env}{"\n"}{.spec.template.spec.containers[0].resources}{"\n"}'

  echo "Attends ~30 s que Beyla redecouvre le nouveau pod avant de lancer k6."
}

case "${1:-}" in
  nominal)    regime 0    0    0 0    ;;
  errors)     regime 0.1  0    0 0    ;;
  tail)       regime 0    0.05 0 0    ;;
  saturation) regime 0    0    1 100m ;;
  *) echo "Usage : $0 <nominal|errors|tail|saturation>"; exit 1 ;;
esac
