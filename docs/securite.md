# Sécurité (DevSecOps)

La sécurité est intégrée à chaque étape (*shift left*) plutôt que vérifiée à la fin.

## Dans le pipeline

| Menace | Contrôle |
|---|---|
| Faille dans le code (injection, `eval`, crypto faible…) | Bandit (SAST) + règles de sécurité SonarQube |
| Dépendance Python vulnérable | pip-audit |
| Secret commité (clé API, mot de passe) | Gitleaks sur tout l'historique |
| Vulnérabilité dans l'image (OS, librairies) | Trivy image, bloquant sur CRITICAL/HIGH corrigeables |
| Dockerfile / manifest k8s / Terraform mal configuré | Trivy config |
| Déploiement d'un code non vérifié | Le déploiement dépend de tous les jobs précédents |

Les exceptions Trivy se déclarent dans `security/trivy/.trivyignore`, une CVE par ligne avec justification et date de revue.

## Dans l'application

- Validation stricte des entrées (Pydantic : longueurs, enum, champs inconnus refusés contre le *mass assignment*).
- Requêtes SQL via ORM (pas d'injection SQL).
- En-têtes de sécurité : `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, HSTS ; CSP stricte côté nginx.
- Frontend : `textContent` uniquement (pas de XSS via `innerHTML`).
- CORS limité aux origines configurées ; Swagger désactivé en production.

## Dans les conteneurs et Kubernetes

- Images multi-stage, minimales, **utilisateur non-root**, pas d'outils de test en production.
- Compose : `read_only`, `no-new-privileges`, `cap_drop: ALL`, réseaux séparés.
- Kubernetes : Pod Security Admission `restricted`, `readOnlyRootFilesystem`, `seccompProfile: RuntimeDefault`, aucune capability, pas de token de service account monté.
- NetworkPolicies : tout refusé par défaut, PostgreSQL joignable **uniquement** par le backend.
- Secrets dans des `Secret` Kubernetes / GitHub Secrets, jamais dans le code (`.env` ignoré par git).
- Terraform : RBAC, Azure Policy, accès à l'API Kubernetes restreint par IP.

## En production

- Alerte `SuspiciousClientErrors` : pic de 4xx (scan, brute force, fuzzing).
- Rate limiting à l'Ingress (20 req/s par IP).

## Pistes d'amélioration

Signature des images (Cosign), SBOM (Trivy `--format cyclonedx`), DAST avec OWASP ZAP sur l'environnement de staging, authentification JWT sur l'API, gestion des secrets avec Azure Key Vault / Vault.
