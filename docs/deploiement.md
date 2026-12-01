# Déploiement : Terraform + Kubernetes

## 1. Créer l'infrastructure (Terraform, Azure AKS)

Prérequis : `az` CLI, Terraform ≥ 1.6, un abonnement Azure (Azure for Students convient).

```bash
az login
cd terraform
cp terraform.tfvars.example terraform.tfvars   # renseigner subscription_id et votre IP
terraform init
terraform plan
terraform apply
$(terraform output -raw get_credentials_command)
```

Pour le pipeline : `terraform output -raw kube_config | base64 -w0` → secret GitHub `KUBE_CONFIG`.

Coût : un nœud `Standard_B2s` en tier Free, environ 30 €/mois. **Lancer `terraform destroy` après la démo.**

## 2. Préparer le cluster

```bash
# Ingress controller + cert-manager (HTTPS Let's Encrypt)
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm install ingress-nginx ingress-nginx/ingress-nginx -n ingress-nginx --create-namespace
helm repo add jetstack https://charts.jetstack.io
helm install cert-manager jetstack/cert-manager -n cert-manager --create-namespace --set crds.enabled=true

# Namespace + secret de la base
kubectl apply -f k8s/namespace.yaml
kubectl -n devsecops create secret generic backend-secrets \
  --from-literal=POSTGRES_PASSWORD='<mot-de-passe-fort>' \
  --from-literal=DATABASE_URL='postgresql+psycopg2://devsecops:<mot-de-passe-fort>@postgres:5432/devsecops'
```

Si le dépôt GitHub est privé, les images GHCR sont privées : créer un `imagePullSecret` ou rendre les packages publics.

## 3. Déployer

Automatique à chaque push sur `main`. Manuellement :

```bash
kubectl apply -f k8s/
kubectl -n devsecops get pods,svc,ingress
```

## Variante sans cloud (gratuite)

Pour une démo sans abonnement : créer un cluster local avec **kind** ou **minikube**, ignorer `terraform/` (ou utiliser le provider `tehcyx/kind` dans Terraform), et déployer avec `kubectl apply -f k8s/`. Le job `deploy` du pipeline nécessite dans ce cas un runner self-hosted sur la machine.

## Variante AWS

Remplacer `terraform/main.tf` par le module `terraform-aws-modules/eks/aws` (VPC + EKS). Les manifests `k8s/` restent identiques, seule la classe de stockage peut changer.
