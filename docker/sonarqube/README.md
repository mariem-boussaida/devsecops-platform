# SonarQube

## Option A : SonarQube local (docker compose)

```bash
docker compose --profile quality up -d sonarqube sonar-db
# Linux : SonarQube (Elasticsearch) exige
sudo sysctl -w vm.max_map_count=524288
```

1. Ouvrir http://localhost:9000 (admin / admin, changer le mot de passe).
2. Créer le projet `devsecops-platform` et générer un token.
3. Lancer une analyse locale :

```bash
cd app/backend && pytest --cov=app --cov-report=xml:coverage.xml && cd ../..
docker run --rm --network host -e SONAR_HOST_URL=http://localhost:9000 \
  -e SONAR_TOKEN=<token> -v "$PWD:/usr/src" sonarsource/sonar-scanner-cli
```

## Option B : pipeline GitHub Actions

Ajouter dans *Settings > Secrets and variables > Actions* :

- `SONAR_TOKEN` : token généré dans SonarQube (ou SonarCloud)
- `SONAR_HOST_URL` : URL du serveur (ex. `https://sonarcloud.io` ou votre serveur)

Le pipeline lit `sonar-project.properties` à la racine et attend le **Quality Gate** :
si le Quality Gate échoue, le pipeline s'arrête avant le build de l'image.

Le serveur SonarQube doit être joignable depuis GitHub (SonarCloud est le plus simple pour un PFE).
