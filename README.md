# TP3 : analyse de performance de microservices avec eBPF (Grafana Beyla)

Chaîne `order-api` (Python/FastAPI) -> `pricing-engine` (Go), sans SDK de télémétrie.
Les métriques RED sont extraites par eBPF (Grafana Beyla) puis collectées par Prometheus et affichées dans Grafana.

## Contenu
- `services/` : code des deux microservices et Dockerfiles
- `k8s/` : manifestes Kubernetes (services, stack Prometheus/Grafana, Beyla en DaemonSet, ServiceMonitor)
- `k6/` : scénario de charge (50 RPS constants ou rampe jusqu'à 150 RPS) et Job Kubernetes
- `grafana/` : export JSON du dashboard (`dashboard-red.json`) et scripts de génération
- `scenarios.sh` : régimes de test (nominal, errors, tail, saturation)
- `scripts/`, `results/` : relevé des indicateurs depuis Prometheus

## Déploiement (WSL2/Ubuntu, Docker, kind, kubectl, Helm)
    kind create cluster --name perf-lab
    kubectl apply -f k8s/namespace.yaml
    helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
    helm install kps prometheus-community/kube-prometheus-stack -n monitoring --create-namespace -f k8s/monitoring/values.yaml
    docker build -t pricing-engine:1.0 services/pricing-engine
    docker build -t order-api:1.0 services/order-api
    kind load docker-image pricing-engine:1.0 order-api:1.0 --name perf-lab
    kubectl apply -f k8s/pricing-engine.yaml -f k8s/order-api.yaml
    kubectl apply -f k8s/beyla/beyla.yaml

## Tests de charge
    ./scenarios.sh nominal        # puis nominal | errors | tail | saturation
    ./k6/run.sh constant 50 3m    # ou : ./k6/run.sh ramp 50 5m
