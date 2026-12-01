# Pipeline CI/CD

Fichier : `.github/workflows/ci-cd.yml`. Déclenché sur `push` (`main`, `develop`), `pull_request` vers `main` et manuellement.

| # | Job | Outils | Bloquant si… |
|---|---|---|---|
| 1 | `tests` | pytest, pytest-cov | un test échoue |
| 2 | `sast` | Bandit, pip-audit | faille Python moyenne+ ou CVE dans une dépendance |
| 3 | `secrets-iac` | Gitleaks, Trivy config | secret dans l'historique git, mauvaise config CRITICAL/HIGH (Dockerfile, k8s, Terraform) |
| 4 | `sonarqube` | SonarQube | Quality Gate en échec |
| 5 | `build-scan-push` | Buildx, Trivy, GHCR | vulnérabilité CRITICAL/HIGH corrigeable dans l'image |
| 6 | `deploy` | kubectl | rollout ou smoke test en échec |

Règles :

- Les jobs 1, 2 et 3 tournent en parallèle ; le build n'a lieu que si **tous** réussissent.
- Sur une pull request, l'image est construite et scannée mais **jamais publiée ni déployée**.
- Sur `main`, l'image est taguée avec le SHA du commit (traçabilité) et `latest`.
- Le déploiement utilise l'environnement GitHub `production` : on peut y ajouter une **approbation manuelle** (Settings > Environments > Required reviewers).
- Les résultats Trivy (SARIF) apparaissent dans **Security > Code scanning** ; les rapports texte sont dans les artefacts du run.

## Démonstration pour la soutenance

1. Push normal : tout passe, l'application est déployée.
2. Ajouter une dépendance vulnérable (ex. `requests==2.19.0`) : `pip-audit` bloque.
3. Changer l'image de base en `python:3.8` : Trivy bloque le build.
4. Commiter un faux secret (`AWS_SECRET_ACCESS_KEY=...`) : Gitleaks bloque.
5. Ajouter du code dupliqué ou non testé : le Quality Gate SonarQube bloque.
