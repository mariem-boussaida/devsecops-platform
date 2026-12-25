variable "subscription_id" {
  description = "ID de l'abonnement Azure"
  type        = string
}

variable "project" {
  description = "Nom court du projet (utilisé dans le nom des ressources)"
  type        = string
  default     = "devsecops"
}

variable "environment" {
  description = "Environnement (dev, staging, prod)"
  type        = string
  default     = "dev"
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment doit valoir dev, staging ou prod."
  }
}

variable "location" {
  description = "Région Azure"
  type        = string
  default     = "francecentral"
}

variable "kubernetes_version" {
  description = "Version de Kubernetes (null = version par défaut d'AKS)"
  type        = string
  default     = null
}

variable "node_vm_size" {
  description = "Taille des VM des nœuds"
  type        = string
  default     = "Standard_B2s"
}

variable "node_min_count" {
  type    = number
  default = 1
}

variable "node_max_count" {
  type    = number
  default = 3
}

variable "api_authorized_ip_ranges" {
  description = "Plages IP autorisées à joindre l'API Kubernetes (ex. votre IP publique /32)."
  type        = list(string)
  default     = ["203.0.113.10/32"]
}
