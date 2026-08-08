#!/usr/bin/env bash
set -euo pipefail

: "${AZURE_RESOURCE_GROUP:?Set AZURE_RESOURCE_GROUP}"
: "${AZURE_LOCATION:?Set AZURE_LOCATION, for example eastus}"
: "${FOUNDRY_ENDPOINT:?Set FOUNDRY_ENDPOINT ending in /openai/v1}"
: "${FOUNDRY_MODEL:?Set FOUNDRY_MODEL to the deployment name}"
: "${FOUNDRY_API_KEY:?Set FOUNDRY_API_KEY}"
: "${CLOUDX_ADMIN_TOKEN:?Set CLOUDX_ADMIN_TOKEN}"

app_name="${CLOUDX_APP_NAME:-cloudx}"
az group create --name "$AZURE_RESOURCE_GROUP" --location "$AZURE_LOCATION" --output none
az containerapp up --name "$app_name" --resource-group "$AZURE_RESOURCE_GROUP" \
  --location "$AZURE_LOCATION" --source . --ingress external --target-port 8000 \
  --env-vars MODEL_PROVIDER=foundry MODEL_ENDPOINT="$FOUNDRY_ENDPOINT" \
  MODEL_NAME="$FOUNDRY_MODEL" CLOUDX_CONFIG_FILE=/tmp/cloudx-config.json
az containerapp secret set --name "$app_name" --resource-group "$AZURE_RESOURCE_GROUP" \
  --secrets foundry-key="$FOUNDRY_API_KEY" admin-token="$CLOUDX_ADMIN_TOKEN" --output none
az containerapp update --name "$app_name" --resource-group "$AZURE_RESOURCE_GROUP" \
  --set-env-vars FOUNDRY_API_KEY=secretref:foundry-key CLOUDX_ADMIN_TOKEN=secretref:admin-token --output none

fqdn="$(az containerapp show --name "$app_name" --resource-group "$AZURE_RESOURCE_GROUP" --query properties.configuration.ingress.fqdn -o tsv)"
echo "CloudX: https://$fqdn"
echo "Maintainer console: https://$fqdn/admin"
