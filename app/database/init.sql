-- Schéma initial de la base PostgreSQL (exécuté au premier démarrage du conteneur db)
CREATE TABLE IF NOT EXISTS tasks (
    id          SERIAL PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description TEXT,
    done        BOOLEAN      NOT NULL DEFAULT FALSE,
    priority    VARCHAR(10)  NOT NULL DEFAULT 'medium'
                CHECK (priority IN ('low', 'medium', 'high')),
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_tasks_done ON tasks (done);

-- Données de démonstration
INSERT INTO tasks (title, description, priority) VALUES
  ('Configurer le pipeline CI/CD', 'GitHub Actions : tests, SonarQube, Trivy, déploiement', 'high'),
  ('Analyser le code avec SonarQube', 'Quality Gate obligatoire avant le build', 'high'),
  ('Scanner l''image Docker avec Trivy', 'Bloquer si vulnérabilités CRITICAL/HIGH', 'high'),
  ('Créer le dashboard Grafana', 'Latence, débit, taux d''erreurs', 'medium')
ON CONFLICT DO NOTHING;
