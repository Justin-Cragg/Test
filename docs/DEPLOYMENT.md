# Azure Deployment Guide

This guide covers deploying the Corporate Job Cleanser v2 to Azure App Service using a containerized approach.

## Architecture Overview

The application is packaged as a single Docker container that includes:
- **Backend**: Django REST API with Gunicorn WSGI server
- **Frontend**: React SPA served via WhiteNoise static file serving
- **Database**: Azure PostgreSQL Flexible Server (recommended) or SQLite with persistent storage

## Prerequisites

1. **Azure Account** with an active subscription
2. **Azure CLI** installed and authenticated (`az login`)
3. **Docker** installed locally for building/testing
4. **Git** for source control

## Quick Start (1-Day Pilot)

### Step 1: Build and Test Locally

```bash
# Build the Docker image
docker build -t corporate-job-cleanser:latest .

# Test locally
docker run -p 8000:8000 \
  -e DJANGO_SECRET_KEY="your-test-secret-key" \
  -e DJANGO_DEBUG="False" \
  -e DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1" \
  corporate-job-cleanser:latest
```

Visit http://localhost:8000 to verify the application works.

### Step 2: Create Azure Resources

```bash
# Set variables
RESOURCE_GROUP="rg-job-cleanser-pilot"
LOCATION="uksouth"
ACR_NAME="acrjobcleanser"  # Must be globally unique
APP_NAME="app-job-cleanser-pilot"
APP_SERVICE_PLAN="asp-job-cleanser"

# Create Resource Group
az group create --name $RESOURCE_GROUP --location $LOCATION

# Create Azure Container Registry
az acr create \
  --resource-group $RESOURCE_GROUP \
  --name $ACR_NAME \
  --sku Basic \
  --admin-enabled true

# Create App Service Plan (Linux, B1 for pilot)
az appservice plan create \
  --resource-group $RESOURCE_GROUP \
  --name $APP_SERVICE_PLAN \
  --is-linux \
  --sku B1

# Create Web App for Container
az webapp create \
  --resource-group $RESOURCE_GROUP \
  --plan $APP_SERVICE_PLAN \
  --name $APP_NAME \
  --deployment-container-image-name "$ACR_NAME.azurecr.io/job-cleanser:latest"
```

### Step 3: Push Image to ACR

```bash
# Login to ACR
az acr login --name $ACR_NAME

# Tag and push image
docker tag corporate-job-cleanser:latest $ACR_NAME.azurecr.io/job-cleanser:latest
docker push $ACR_NAME.azurecr.io/job-cleanser:latest

# Configure Web App to use ACR
az webapp config container set \
  --resource-group $RESOURCE_GROUP \
  --name $APP_NAME \
  --docker-custom-image-name "$ACR_NAME.azurecr.io/job-cleanser:latest" \
  --docker-registry-server-url "https://$ACR_NAME.azurecr.io"
```

### Step 4: Configure Environment Variables

```bash
# Generate a secure secret key
DJANGO_SECRET_KEY=$(python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")

# Set environment variables
az webapp config appsettings set \
  --resource-group $RESOURCE_GROUP \
  --name $APP_NAME \
  --settings \
    DJANGO_SECRET_KEY="$DJANGO_SECRET_KEY" \
    DJANGO_DEBUG="False" \
    DJANGO_ALLOWED_HOSTS="$APP_NAME.azurewebsites.net" \
    CORS_ALLOWED_ORIGINS="https://$APP_NAME.azurewebsites.net" \
    CSRF_TRUSTED_ORIGINS="https://$APP_NAME.azurewebsites.net" \
    AZURE_OPENAI_API_KEY="your-openai-api-key" \
    AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/" \
    AZURE_OPENAI_API_VERSION="2024-02-15-preview" \
    AZURE_OPENAI_DEPLOYMENT_NAME="gpt-4o" \
    WEBSITES_PORT="8000"
```

### Step 5: Access Your Application

Your app will be available at: `https://$APP_NAME.azurewebsites.net`

## Production Setup (Recommended)

### Database: Azure PostgreSQL Flexible Server

For production workloads, use Azure PostgreSQL instead of SQLite:

```bash
# Create PostgreSQL Flexible Server
POSTGRES_SERVER="psql-job-cleanser"
POSTGRES_ADMIN="jobcleanser"
POSTGRES_PASSWORD="<generate-strong-password>"

az postgres flexible-server create \
  --resource-group $RESOURCE_GROUP \
  --name $POSTGRES_SERVER \
  --location $LOCATION \
  --admin-user $POSTGRES_ADMIN \
  --admin-password $POSTGRES_PASSWORD \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --storage-size 32

# Create database
az postgres flexible-server db create \
  --resource-group $RESOURCE_GROUP \
  --server-name $POSTGRES_SERVER \
  --database-name jobcleanser

# Allow Azure services
az postgres flexible-server firewall-rule create \
  --resource-group $RESOURCE_GROUP \
  --name $POSTGRES_SERVER \
  --rule-name AllowAzureServices \
  --start-ip-address 0.0.0.0 \
  --end-ip-address 0.0.0.0

# Set DATABASE_URL in App Service
DATABASE_URL="postgres://$POSTGRES_ADMIN:$POSTGRES_PASSWORD@$POSTGRES_SERVER.postgres.database.azure.com:5432/jobcleanser?sslmode=require"

az webapp config appsettings set \
  --resource-group $RESOURCE_GROUP \
  --name $APP_NAME \
  --settings DATABASE_URL="$DATABASE_URL"
```

### Redis: Azure Cache for Redis (For Background Tasks)

If using Celery for background task processing:

```bash
# Create Redis Cache
REDIS_NAME="redis-job-cleanser"

az redis create \
  --resource-group $RESOURCE_GROUP \
  --name $REDIS_NAME \
  --location $LOCATION \
  --sku Basic \
  --vm-size c0 \
  --enable-non-ssl-port false

# Get connection string
REDIS_KEY=$(az redis list-keys --resource-group $RESOURCE_GROUP --name $REDIS_NAME --query primaryKey -o tsv)
CELERY_BROKER_URL="rediss://:$REDIS_KEY@$REDIS_NAME.redis.cache.windows.net:6380/0"

az webapp config appsettings set \
  --resource-group $RESOURCE_GROUP \
  --name $APP_NAME \
  --settings CELERY_BROKER_URL="$CELERY_BROKER_URL"
```

**Note**: For Celery workers, you'll need a separate container instance or Azure Container Apps job running the celery worker command.

### Persistent Storage (For SQLite or File Uploads)

If using SQLite or need persistent file storage:

```bash
# Create storage account
STORAGE_ACCOUNT="stjobcleanser"

az storage account create \
  --resource-group $RESOURCE_GROUP \
  --name $STORAGE_ACCOUNT \
  --sku Standard_LRS

# Create file share
az storage share create \
  --account-name $STORAGE_ACCOUNT \
  --name data

# Mount to App Service
az webapp config storage-account add \
  --resource-group $RESOURCE_GROUP \
  --name $APP_NAME \
  --custom-id DataMount \
  --storage-type AzureFiles \
  --share-name data \
  --account-name $STORAGE_ACCOUNT \
  --mount-path /app/data
```

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `DJANGO_SECRET_KEY` | ✅ | Django secret key (generate unique per environment) |
| `DJANGO_DEBUG` | ✅ | Set to `False` in production |
| `DJANGO_ALLOWED_HOSTS` | ✅ | Comma-separated hostnames |
| `CORS_ALLOWED_ORIGINS` | ✅ | Allowed CORS origins (include https://) |
| `CSRF_TRUSTED_ORIGINS` | ✅ | Trusted CSRF origins (include https://) |
| `DATABASE_URL` | ⚪ | PostgreSQL connection string (uses SQLite if not set) |
| `AZURE_OPENAI_API_KEY` | ✅ | Azure OpenAI API key |
| `AZURE_OPENAI_ENDPOINT` | ✅ | Azure OpenAI endpoint URL |
| `AZURE_OPENAI_API_VERSION` | ⚪ | API version (default: 2024-02-15-preview) |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | ✅ | Deployment name (e.g., gpt-4o) |
| `CELERY_BROKER_URL` | ⚪ | Redis URL for Celery (if using background tasks) |
| `WEBSITES_PORT` | ⚪ | Port for Azure (default: 8000) |
| `GUNICORN_WORKERS` | ⚪ | Number of Gunicorn workers (default: 2) |
| `GUNICORN_THREADS` | ⚪ | Threads per worker (default: 4) |
| `GUNICORN_TIMEOUT` | ⚪ | Request timeout in seconds (default: 120) |

## Monitoring & Logging

### View Application Logs

```bash
# Stream live logs
az webapp log tail --resource-group $RESOURCE_GROUP --name $APP_NAME

# Enable container logging
az webapp log config \
  --resource-group $RESOURCE_GROUP \
  --name $APP_NAME \
  --docker-container-logging filesystem
```

### Application Insights (Recommended)

```bash
# Create Application Insights
az monitor app-insights component create \
  --app "ai-job-cleanser" \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION

# Get instrumentation key and add to app settings
APPINSIGHTS_KEY=$(az monitor app-insights component show \
  --app "ai-job-cleanser" \
  --resource-group $RESOURCE_GROUP \
  --query instrumentationKey -o tsv)

az webapp config appsettings set \
  --resource-group $RESOURCE_GROUP \
  --name $APP_NAME \
  --settings APPLICATIONINSIGHTS_CONNECTION_STRING="InstrumentationKey=$APPINSIGHTS_KEY"
```

## CI/CD with GitHub Actions

Create `.github/workflows/azure-deploy.yml`:

```yaml
name: Deploy to Azure

on:
  push:
    branches: [main]

env:
  AZURE_WEBAPP_NAME: app-job-cleanser-pilot
  ACR_NAME: acrjobcleanser

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Login to Azure
        uses: azure/login@v1
        with:
          creds: ${{ secrets.AZURE_CREDENTIALS }}

      - name: Login to ACR
        run: az acr login --name ${{ env.ACR_NAME }}

      - name: Build and push image
        run: |
          docker build -t ${{ env.ACR_NAME }}.azurecr.io/job-cleanser:${{ github.sha }} .
          docker push ${{ env.ACR_NAME }}.azurecr.io/job-cleanser:${{ github.sha }}

      - name: Deploy to App Service
        uses: azure/webapps-deploy@v2
        with:
          app-name: ${{ env.AZURE_WEBAPP_NAME }}
          images: ${{ env.ACR_NAME }}.azurecr.io/job-cleanser:${{ github.sha }}
```

## Troubleshooting

### Application Won't Start

1. Check container logs: `az webapp log tail --resource-group $RESOURCE_GROUP --name $APP_NAME`
2. Verify all required environment variables are set
3. Ensure WEBSITES_PORT is set to 8000

### Database Connection Issues

1. Verify DATABASE_URL format is correct
2. Check PostgreSQL firewall rules allow Azure services
3. Ensure SSL mode is set to `require`

### Static Files Not Loading

1. Ensure `collectstatic` ran during container startup
2. Check WhiteNoise is properly configured
3. Verify STATIC_ROOT directory exists

### CORS Errors

1. Ensure CORS_ALLOWED_ORIGINS includes the full URL with `https://`
2. Check CSRF_TRUSTED_ORIGINS matches

## Security Checklist

- [ ] DJANGO_DEBUG is set to False
- [ ] DJANGO_SECRET_KEY is unique and securely generated
- [ ] HTTPS is enforced (Azure handles this by default)
- [ ] Database credentials are stored in App Settings (not in code)
- [ ] CORS and CSRF origins are restrictive
- [ ] Sensitive files excluded in .dockerignore
- [ ] Non-root user runs the container

## Cleanup

To remove all resources after the pilot:

```bash
az group delete --name $RESOURCE_GROUP --yes --no-wait
```
