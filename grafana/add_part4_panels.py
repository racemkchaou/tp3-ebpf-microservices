import json

SRV = "http_server_request_duration_seconds"
A = 'service_name=~".*order-api"'
B = 'service_name=~".*pricing-engine"'
POD_A = 'namespace="perf-lab",pod=~"order-api.*",container="order-api"'

with open("grafana/dashboard-red.json", encoding="utf-8") as f:
    dash = json.load(f)

# idempotent : on retire d'abord les panneaux deja ajoutes
dash["panels"] = [p for p in dash["panels"] if not p["title"].startswith("P4 -")]
next_id = max(p["id"] for p in dash["panels"]) + 1


def panel(title, targets, unit, x, y, overrides=None):
    global next_id
    p = {
        "id": next_id, "type": "timeseries", "title": title,
        "gridPos": {"x": x, "y": y, "w": 12, "h": 8},
        "fieldConfig": {"defaults": {"unit": unit, "custom": {"lineWidth": 2, "fillOpacity": 8}},
                        "overrides": overrides or []},
        "options": {"legend": {"displayMode": "table", "placement": "bottom",
                               "calcs": ["mean", "max", "lastNotNull"]},
                    "tooltip": {"mode": "multi"}},
        "targets": [{"refId": chr(65 + i), "expr": e, "legendFormat": l}
                    for i, (e, l) in enumerate(targets)],
    }
    next_id += 1
    dash["panels"].append(p)


right_axis = [{"matcher": {"id": "byRegexp", "options": "latence.*"},
               "properties": [{"id": "unit", "value": "s"},
                              {"id": "custom.axisPlacement", "value": "right"}]}]

# 1. Point d'inflexion : debit servi par B (axe gauche) et latence de B (axe droit)
panel("P4 - Saturation : debit servi par B et latence de B",
      [(f"sum(rate({SRV}_count{{{B}}}[1m]))", "debit B (req/s)"),
       (f"sum(rate({SRV}_sum{{{B}}}[1m])) / sum(rate({SRV}_count{{{B}}}[1m]))", "latence moyenne B"),
       (f"histogram_quantile(0.99, sum(rate({SRV}_bucket{{{B}}}[1m])) by (le))", "latence p99 B")],
      "reqps", 0, 24, right_axis)

# 2. Loi de Little : L = lambda x W = rate(somme des durees)
panel("P4 - Loi de Little : requetes en cours (L = debit x latence)",
      [(f"sum(rate({SRV}_sum{{{B}}}[1m]))", "L dans pricing-engine"),
       (f"sum(rate({SRV}_sum{{{A}}}[1m]))", "L dans order-api")],
      "short", 12, 24)

# 3. Verifier qu'order-api n'est pas le goulot d'etranglement
panel("P4 - CPU d'order-api (coeurs)",
      [(f"sum(rate(container_cpu_usage_seconds_total{{{POD_A}}}[1m]))", "CPU order-api (coeurs)")],
      "short", 0, 32)

with open("grafana/dashboard-red.json", "w", encoding="utf-8") as f:
    json.dump(dash, f, indent=2, ensure_ascii=False)
print("3 panneaux P4 ajoutes a grafana/dashboard-red.json")
