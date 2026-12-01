# Architecture

## Vue d'ensemble

```mermaid
flowchart LR
  dev[Développeur] -->|git push| gh[GitHub]
  gh --> ci[GitHub Actions]
  subgraph Pipeline
    ci --> t[Tests pytest]
    ci --> s[Bandit + pip-audit]
    ci --> g[Gitleaks + Trivy config]
    t --> sq[SonarQube Quality Gate]
    sq --> b[Build image]
    s --> b
    g --> b
    b --> tv[Scan Trivy]
    tv -->|OK| reg[(GHCR)]
  end
  reg --> k8s
  subgraph k8s[Kubernetes AKS]
    ing[Ingress NGINX + TLS] --> fe[Frontend nginx]
    ing --> be[Backend FastAPI x2..5]
    be --> pg[(PostgreSQL)]
  end
  be -->|/metrics| prom[Prometheus]
  prom --> graf[Grafana]
  prom --> al[Alertes]
  tf[Terraform] -.crée.-> k8s
```

## Composants

| Couche | Outil | Rôle |
|---|---|---|
| Code | Git, GitHub | Versionnement, revue par pull request |
| Application | FastAPI, PostgreSQL, nginx | API REST + frontend |
| Conteneurs | Docker (multi-stage, non-root) | Image légère et reproductible |
| Local | Docker Compose | App + base + monitoring + SonarQube en une commande |
| CI/CD | GitHub Actions | Automatisation de bout en bout |
| Qualité | SonarQube | Bugs, code smells, couverture, Quality Gate |
| Sécurité | Bandit, pip-audit, Gitleaks, Trivy | SAST, CVE, secrets, image, IaC |
| Orchestration | Kubernetes | Haute dispo, rolling update, autoscaling |
| Infrastructure | Terraform | Cluster AKS reproductible (IaC) |
| Observabilité | Prometheus, Grafana | Métriques, dashboards, alertes |

## Réseaux Docker Compose

Les services sont isolés par réseau : `frontend` (nginx ↔ backend), `backend` (backend ↔ db), `monitoring` (Prometheus ↔ backend, Grafana), `quality` (SonarQube). La base n'est donc pas joignable depuis le frontend ni depuis Grafana.
