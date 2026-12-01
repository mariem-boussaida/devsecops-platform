output "resource_group_name" {
  value = azurerm_resource_group.main.name
}

output "aks_cluster_name" {
  value = azurerm_kubernetes_cluster.main.name
}

output "get_credentials_command" {
  description = "Commande pour récupérer le kubeconfig"
  value       = "az aks get-credentials -g ${azurerm_resource_group.main.name} -n ${azurerm_kubernetes_cluster.main.name}"
}

output "kube_config" {
  description = "kubeconfig (à encoder en base64 pour le secret GitHub KUBE_CONFIG)"
  value       = azurerm_kubernetes_cluster.main.kube_config_raw
  sensitive   = true
}
