locals {
  rg_name           = "${var.prefix}-rg"
  storage_name      = replace("${var.prefix}store", "-", "")
  servicebus_name   = "${var.prefix}-sb"
  queue_name        = "jobs"
  plan_name         = "${var.prefix}-plan"
  app_name          = "${var.prefix}-api"
  func_name         = "${var.prefix}-func"
}

resource "azurerm_resource_group" "rg" {
  name     = local.rg_name
  location = var.location
}

resource "azurerm_storage_account" "sa" {
  name                     = local.storage_name
  resource_group_name      = azurerm_resource_group.rg.name
  location                 = azurerm_resource_group.rg.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
}

resource "azurerm_servicebus_namespace" "sb" {
  name                = local.servicebus_name
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  sku                 = "Basic"
}

resource "azurerm_servicebus_queue" "queue" {
  name                = local.queue_name
  namespace_id        = azurerm_servicebus_namespace.sb.id
  enable_partitioning = true
}

resource "azurerm_service_plan" "plan" {
  name                = local.plan_name
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  os_type             = "Linux"
  sku_name            = "B1"
}

resource "azurerm_linux_web_app" "app" {
  name                = local.app_name
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  service_plan_id     = azurerm_service_plan.plan.id

  site_config {
    application_stack {
      python_version = "3.11"
    }
  }

  app_settings = {
    "AZURE_STORAGE_CONNECTION_STRING" = azurerm_storage_account.sa.primary_connection_string
    "RESULTS_CONTAINER"               = "results"
  }
}

resource "azurerm_linux_function_app" "func" {
  name                = local.func_name
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  storage_account_name       = azurerm_storage_account.sa.name
  storage_account_access_key = azurerm_storage_account.sa.primary_access_key
  service_plan_id            = azurerm_service_plan.plan.id

  site_config {
    application_stack {
      python_version = "3.11"
    }
  }

  app_settings = {
    "AzureWebJobsStorage"             = azurerm_storage_account.sa.primary_connection_string
    "FUNCTIONS_WORKER_RUNTIME"        = "python"
    "SERVICE_BUS_CONNECTION_STRING"   = azurerm_servicebus_namespace.sb.default_primary_connection_string
    "SERVICE_BUS_QUEUE_NAME"          = local.queue_name
    "AZURE_STORAGE_CONNECTION_STRING" = azurerm_storage_account.sa.primary_connection_string
    "MODEL_BLOB_CONTAINER"            = "models"
    "MODEL_BLOB_PATH"                 = "models/model.pkl"
    "RESULTS_CONTAINER"               = "results"
  }
}

output "function_app_name" {
  value = azurerm_linux_function_app.func.name
}

output "app_service_name" {
  value = azurerm_linux_web_app.app.name
}

output "servicebus_queue" {
  value = azurerm_servicebus_queue.queue.name
}

output "storage_account" {
  value = azurerm_storage_account.sa.name
}
