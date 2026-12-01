# ---------- Étape 1 : build des dépendances ----------
FROM python:3.12-slim AS builder
WORKDIR /build
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
COPY requirements.txt .
# Seules les dépendances runtime (sans pytest) vont dans l'image finale
RUN grep -vE "^(pytest|#)" requirements.txt > requirements.prod.txt \
 && pip install --prefix=/install -r requirements.prod.txt

# ---------- Étape 2 : image d'exécution minimale ----------
FROM python:3.12-slim
LABEL org.opencontainers.image.title="devsecops-chatbot" \
      org.opencontainers.image.description="Agent conversationnel IA qui interroge les microservices de la plateforme"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home app
COPY --from=builder /install /usr/local
WORKDIR /app
COPY --chown=app:app app ./app
# Exécution en utilisateur non-root (bonne pratique sécurité, vérifiée par Trivy)
USER 10001
EXPOSE 8001
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8001/health')" || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001", "--proxy-headers"]
