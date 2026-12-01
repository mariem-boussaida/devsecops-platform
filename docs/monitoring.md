# Monitoring

## Métriques

Le backend expose `/metrics` (via `prometheus-fastapi-instrumentator`) :

- `http_requests_total{handler, method, status}` : nombre de requêtes (status groupé : 2xx, 4xx, 5xx)
- `http_request_duration_seconds_bucket` : histogramme de latence
- `process_*` : CPU, mémoire, descripteurs de fichiers

## Dashboard Grafana

`monitoring/dashboards/backend.json`, chargé automatiquement (dossier **DevSecOps**) :
état du backend, débit, taux d'erreurs 5xx, latence p50/p95/p99, codes HTTP, requêtes 4xx (signal sécurité), CPU et mémoire.

## Alertes

`monitoring/alerts/backend-alerts.yml` :

| Alerte | Condition | Sévérité |
|---|---|---|
| `BackendDown` | backend injoignable 1 min | critical |
| `HighErrorRate` | > 5 % de 5xx pendant 5 min | critical |
| `HighLatencyP95` | p95 > 500 ms pendant 10 min | warning |
| `SuspiciousClientErrors` | > 5 req/s en 4xx pendant 5 min | warning (sécurité) |

Visibles dans Prometheus (http://localhost:9090/alerts). Pour recevoir des notifications (e-mail, Slack, Telegram), ajouter Alertmanager ou utiliser les contact points de Grafana.

## Générer du trafic pour la démo

```bash
for i in $(seq 1 200); do curl -s localhost:8000/api/tasks > /dev/null; curl -s localhost:8000/api/tasks/9999 > /dev/null; done
```

## Sur Kubernetes

Installer `kube-prometheus-stack` (Helm) ; les pods du backend portent les annotations `prometheus.io/scrape`. Importer le même dashboard JSON et les mêmes règles (sous forme de `PrometheusRule`).
