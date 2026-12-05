import json

SRV = "http_server_request_duration_seconds"
CLI = "http_client_request_duration_seconds"
A = 'service_name=~".*order-api"'
B = 'service_name=~".*pricing-engine"'
E = 'http_response_status_code=~"5.."'
POD = 'namespace="perf-lab",pod=~"pricing-engine.*",container="pricing-engine"'

panels = []


def add(title, targets, unit, x, y):
    panels.append({
        "id": len(panels) + 1,
        "type": "timeseries",
        "title": title,
        "gridPos": {"x": x, "y": y, "w": 12, "h": 8},
        "fieldConfig": {
            "defaults": {"unit": unit, "custom": {"lineWidth": 2, "fillOpacity": 8}},
            "overrides": [],
        },
        "options": {
            "legend": {"displayMode": "table", "placement": "bottom",
                       "calcs": ["mean", "max", "lastNotNull"]},
            "tooltip": {"mode": "multi"},
        },
        "targets": [
            {"refId": chr(65 + i), "expr": expr, "legendFormat": legend}
            for i, (expr, legend) in enumerate(targets)
        ],
    })


def quantile(p, sel):
    return f"histogram_quantile({p}, sum(rate({SRV}_bucket{{{sel}}}[1m])) by (le))"


def average(metric, sel):
    return f"sum(rate({metric}_sum{{{sel}}}[1m])) / sum(rate({metric}_count{{{sel}}}[1m]))"


# --- Rate ---
add("Rate : debit par service (req/s)",
    [(f"sum(rate({SRV}_count[1m])) by (service_name)", "{{service_name}}")],
    "reqps", 0, 0)

# --- Errors ---
add("Errors : part des reponses 5xx",
    [(f"sum(rate({SRV}_count{{{E}}}[1m])) by (service_name) / sum(rate({SRV}_count[1m])) by (service_name)",
      "{{service_name}} (serveur)"),
     (f"sum(rate({CLI}_count{{{A},{E}}}[1m])) / sum(rate({CLI}_count{{{A}}}[1m]))",
      "order-api vers pricing-engine (client)")],
    "percentunit", 12, 0)

# --- Duration ---
for title, sel, x in [("Duration : order-api (serveur)", A, 0),
                      ("Duration : pricing-engine (serveur)", B, 12)]:
    add(title,
        [(quantile(0.50, sel), "p50"), (quantile(0.95, sel), "p95"),
         (quantile(0.99, sel), "p99"), (average(SRV, sel), "moyenne")],
        "s", x, 8)

# --- Decomposition de la latence : T_interne(A) = T_serveur(A) - T_client(A->B) ---
add("Decomposition de la latence d'order-api",
    [(average(SRV, A), "T serveur (A)"),
     (average(CLI, A), "T client (A vers B)"),
     (f"({average(SRV, A)}) - ({average(CLI, A)})", "T interne (A) = serveur - client")],
    "s", 0, 16)

# --- CPU de pricing-engine (utile pour la Partie 4) ---
add("CPU de pricing-engine (coeurs) et throttling",
    [(f"sum(rate(container_cpu_usage_seconds_total{{{POD}}}[1m]))", "CPU utilise (coeurs)"),
     (f"sum(rate(container_cpu_cfs_throttled_periods_total{{{POD}}}[1m])) / "
      f"sum(rate(container_cpu_cfs_periods_total{{{POD}}}[1m]))", "part de periodes limitees")],
    "short", 12, 16)

dashboard = {
    "uid": "tp3-red",
    "title": "TP3 - RED order-api / pricing-engine (eBPF)",
    "tags": ["tp3", "ebpf"],
    "schemaVersion": 39,
    "version": 1,
    "editable": True,
    "time": {"from": "now-15m", "to": "now"},
    "refresh": "10s",
    "panels": panels,
}

with open("grafana/dashboard-red.json", "w", encoding="utf-8") as f:
    json.dump(dashboard, f, indent=2, ensure_ascii=False)
print("grafana/dashboard-red.json genere")