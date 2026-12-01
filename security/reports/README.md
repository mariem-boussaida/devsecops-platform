# Rapports de sécurité

Les rapports générés arrivent ici (ils sont ignorés par git, sauf ce fichier) :

| Rapport | Outil | Généré par |
|---|---|---|
| `bandit.txt` | Bandit (SAST Python) | job `sast` |
| `trivy-backend.txt`, `trivy-frontend.txt` | Trivy (images) | job `build-scan-push`, ou `security/trivy/scan.sh` |
| `iac.txt` | Trivy (config Docker/k8s/Terraform) | `security/trivy/scan.sh` |

Dans GitHub, les rapports du pipeline sont aussi dans **Actions > run > Artifacts** et
les résultats Trivy au format SARIF dans l'onglet **Security > Code scanning**.
Ces captures sont utiles pour le rapport de PFE (avant / après correction).
