# DevSecOps Platform

**Conception et mise en place d'une plateforme DevSecOps pour l'automatisation, la sécurisation et le monitoring du déploiement d'applications conteneurisées.**

À chaque `git push`, le pipeline teste le code, l'analyse (SonarQube, Bandit), cherche les secrets et les mauvaises configurations, construit l'image Docker, la scanne avec Trivy, puis la publie et la déploie sur Kubernetes **seulement si tous les contrôles passent**. Prometheus et Grafana surveillent l'application en continu.

```
 git push ─► GitHub Actions
             ├─ Tests (pytest + couverture)
             ├─ SAST (Bandit) + CVE dépendances (pip-audit)
             ├─ Secrets (Gitleaks) + IaC (Trivy config)
             ├─ SonarQube + Quality Gate
             ├─ Build image ─► Scan Trivy ─► Push GHCR   (bloqué si CRITICAL/HIGH)
             └─ Déploiement Kubernetes (AKS) + smoke test
                                   │
                    Prometheus ◄───┘ /metrics ──► Grafana (dashboards + alertes)
```

## Application de démonstration

Une API **FastAPI** de gestion de tâches (CRUD) avec PostgreSQL, et un petit frontend HTML/JS servi par nginx.

| Endpoint | Rôle |
|---|---|
| `GET/POST /api/tasks` | Lister / créer des tâches |
| `GET/PATCH/DELETE /api/tasks/{id}` | Lire / modifier / supprimer |
| `GET /health` | Liveness probe |
| `GET /ready` | Readiness probe (teste la base) |
| `GET /metrics` | Métriques Prometheus |
| `GET /docs` | Swagger (désactivé en production) |

## Démarrage rapide (local)

Prérequis : Docker + Docker Compose.

```bash
cp .env.example .env              # puis changer les mots de passe
docker compose up -d --build
```

| Service | URL |
|---|---|
| Frontend | http://localhost:8080 |
| API + Swagger | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (identifiants du `.env`) |
| SonarQube (optionnel) | `docker compose --profile quality up -d` puis http://localhost:9000 |

Tests du backend sans Docker :

```bash
cd app/backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest --cov=app
```

Scan de sécurité local des images : `./security/trivy/scan.sh` (rapports dans `security/reports/`).

## Structure

```
devsecops-platform/
├── app/
│   ├── backend/            API FastAPI (routers, models, schemas, tests, Dockerfile)
│   ├── frontend/           HTML/JS + nginx (non-root, CSP)
│   └── database/init.sql   Schéma PostgreSQL + données de démo
├── docker/
│   ├── prometheus/         Configuration du scraping
│   ├── grafana/            Provisioning (datasource + dashboards)
│   └── sonarqube/          Guide SonarQube local / CI
├── k8s/                    Namespace, Deployments, Services, Ingress, PostgreSQL, NetworkPolicies
├── terraform/              Cluster AKS (Azure) + Log Analytics
├── monitoring/
│   ├── dashboards/         Dashboard Grafana (JSON)
│   └── alerts/             Règles d'alerte Prometheus
├── security/
│   ├── trivy/              Config Trivy, .trivyignore, script de scan
│   └── reports/            Rapports générés
├── .github/workflows/ci-cd.yml
├── docs/                   Architecture, pipeline, sécurité, déploiement, monitoring
├── sonar-project.properties
├── docker-compose.yml
└── .env.example
```

## Mise en place du pipeline sur GitHub

1. Pousser ce dossier dans un dépôt GitHub (branche `main`).
2. Dans **Settings > Secrets and variables > Actions**, ajouter :
   - `SONAR_TOKEN` et `SONAR_HOST_URL` (SonarCloud ou votre serveur SonarQube)
   - `KUBE_CONFIG` : `terraform output -raw kube_config | base64 -w0`
3. Dans `k8s/deployment.yaml`, remplacer `OWNER/REPO` par votre dépôt en minuscules.
4. Créer le secret de la base dans le cluster (voir `k8s/secret.example.yaml.txt`).

Sans ces secrets le pipeline fonctionne quand même : les jobs SonarQube et déploiement sont simplement sautés avec un avertissement.

## Hypothèses à valider

| Sujet | Choix par défaut | Où le changer |
|---|---|---|
| Cloud pour Terraform | **Azure AKS** (offre Azure for Students, sans carte bancaire) | `terraform/` (voir `docs/deploiement.md` pour AWS ou un cluster local) |
| Registre d'images | **GitHub Container Registry** (gratuit) | `REGISTRY` dans `ci-cd.yml` |
| Domaine | `devsecops.example.com` | `k8s/ingress.yaml`, `k8s/deployment.yaml` (CORS) |
| CI/CD | **GitHub Actions** (pas Jenkins) | `.github/workflows/ci-cd.yml` |
| SonarQube en CI | SonarCloud ou serveur accessible depuis Internet | secrets `SONAR_*` |
| Application | API de gestion de tâches | `app/` |

## Documentation

- [Architecture](docs/architecture.md)
- [Pipeline CI/CD](docs/pipeline.md)
- [Sécurité (DevSecOps)](docs/securite.md)
- [Déploiement Kubernetes + Terraform](docs/deploiement.md)
- [Monitoring](docs/monitoring.md)
# devsecops-platform
