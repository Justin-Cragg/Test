# Azure Portal Deployment Guide

This guide covers deploying the Corporate Job Cleanser v2 to Azure App Service using the Azure Portal UI.

## Architecture Overview

The application is packaged as a single Docker container that includes:
- **Backend**: Django REST API with Gunicorn WSGI server
- **Frontend**: React SPA served via WhiteNoise static file serving
- **Database**: Azure PostgreSQL Flexible Server (recommended) or SQLite with persistent storage

## Prerequisites

1. **Azure Account** with an active subscription
2. **Docker Desktop** installed locally for building/testing
3. **Git** for source control

## Quick Start (1-Day Pilot)

### Step 1: Build and Test Locally

Open PowerShell/Command Prompt and navigate to your project directory:

```powershell
# Build the Docker image
docker build -t corporate-job-cleanser:latest .

# Test locally
docker run -p 8000:8000 `
  -e DJANGO_SECRET_KEY="your-test-secret-key" `
  -e DJANGO_DEBUG="False" `
  -e DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1" `
  corporate-job-cleanser:latest
```

Visit http://localhost:8000 to verify the application works.

### Step 2: Create Azure Container Registry

1. **Sign in to Azure Portal**: Navigate to https://portal.azure.com
2. **Create Resource Group**:
   - Click "Resource groups" in the left menu
   - Click "+ Create"
   - Fill in:
     - **Subscription**: Select your subscription
     - **Resource group**: `rg-job-cleanser-pilot`
     - **Region**: UK South (or your preferred region)
   - Click "Review + create" → "Create"

3. **Create Container Registry**:
   - Search for "Container registries" in the top search bar
   - Click "+ Create"
   - Fill in:
     - **Subscription**: Your subscription
     - **Resource group**: `rg-job-cleanser-pilot`
     - **Registry name**: `acrjobcleanser` (must be globally unique, lowercase letters and numbers only)
     - **Location**: UK South
     - **SKU**: Basic (for pilot)
   - Click "Review + create" → "Create"
   - Wait for deployment to complete, then click "Go to resource"

4. **Enable Admin Access** (for pushing images):
   - In your Container Registry, go to "Access keys" in the left menu
   - Toggle "Admin user" to **Enabled**
   - Note down the **Login server**, **Username**, and **Password** (you'll need these)

### Step 3: Push Image to Container Registry

In PowerShell, use the credentials from Step 2:

```powershell
# Login to ACR (replace with your registry name)
docker login acrjobcleanser.azurecr.io
# Enter username and password from Access keys

# Tag your image
docker tag corporate-job-cleanser:latest acrjobcleanser.azurecr.io/job-cleanser:latest

# Push to ACR
docker push acrjobcleanser.azurecr.io/job-cleanser:latest
```

### Step 4: Create App Service

1. **Create App Service Plan**:
   - Search for "App Service plans" in the portal
   - Click "+ Create"
   - Fill in:
     - **Subscription**: Your subscription
     - **Resource group**: `rg-job-cleanser-pilot`
     - **Name**: `asp-job-cleanser`
     - **Operating System**: Linux
     - **Region**: UK South
     - **Pricing tier**: Click "Explore pricing plans" → Select "Basic B1" (for pilot)
   - Click "Review + create" → "Create"

2. **Create Web App**:
   - Search for "App Services" in the portal
   - Click "+ Create" → "Web App"
   - In the **Basics** tab:
     - **Subscription**: Your subscription
     - **Resource group**: `rg-job-cleanser-pilot`
     - **Name**: `app-job-cleanser-pilot` (must be globally unique)
     - **Publish**: Docker Container
     - **Operating System**: Linux
     - **Region**: UK South
     - **App Service Plan**: Select `asp-job-cleanser`
   - Click "Next: Docker >"

3. **Configure Docker Settings**:
   - **Image Source**: Azure Container Registry
   - **Registry**: Select your registry (acrjobcleanser)
   - **Image**: job-cleanser
   - **Tag**: latest
   - Click "Review + create" → "Create"
   - Wait for deployment, then click "Go to resource"

### Step 5: Configure Environment Variables

1. In your App Service (`app-job-cleanser-pilot`):
   - Go to "Configuration" in the left menu under "Settings"
   - Click "Application settings" tab

2. **Generate Django Secret Key** (in PowerShell):
   ```powershell
   .venv\Scripts\Activate.ps1
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
   Copy the generated key.

3. **Add Required Settings** (click "+ New application setting" for each):

   | Name | Value |
   |------|-------|
   | `DJANGO_SECRET_KEY` | Paste the generated secret key |
   | `DJANGO_DEBUG` | `False` |
   | `DJANGO_ALLOWED_HOSTS` | `app-job-cleanser-pilot.azurewebsites.net` |
   | `CORS_ALLOWED_ORIGINS` | `https://app-job-cleanser-pilot.azurewebsites.net` |
   | `CSRF_TRUSTED_ORIGINS` | `https://app-job-cleanser-pilot.azurewebsites.net` |
   | `AZURE_OPENAI_API_KEY` | Your Azure OpenAI API key |
   | `AZURE_OPENAI_ENDPOINT` | `https://your-resource.openai.azure.com/` |
   | `AZURE_OPENAI_API_VERSION` | `2024-02-15-preview` |
   | `AZURE_OPENAI_DEPLOYMENT_NAME` | `gpt-4o` |
   | `WEBSITES_PORT` | `8000` |

4. Click "Save" at the top, then "Continue" to restart the app

### Step 6: Access Your Application

Your app will be available at: `https://app-job-cleanser-pilot.azurewebsites.net`

**Note**: First startup may take 2-3 minutes. You can monitor progress in "Log stream" under Monitoring.

---

## Production Setup (Recommended)

### Option 1: Azure PostgreSQL Flexible Server

For production workloads, use Azure PostgreSQL instead of SQLite:

1. **Create PostgreSQL Server**:
   - Search for "Azure Database for PostgreSQL flexible servers" in the portal
   - Click "+ Create"
   - Fill in:
     - **Subscription**: Your subscription
     - **Resource group**: `rg-job-cleanser-pilot`
     - **Server name**: `psql-job-cleanser` (must be globally unique)
     - **Region**: UK South
     - **PostgreSQL version**: 15 (or latest)
     - **Workload type**: Development (for pilot) or Production
     - **Compute + storage**: Click "Configure server"
       - Select "Burstable" tier
       - Choose "Standard_B1ms" (1 vCore, 2 GiB RAM)
       - Storage: 32 GiB
       - Click "Save"
   - **Authentication**:
     - **Authentication method**: PostgreSQL authentication only
     - **Admin username**: `jobcleanser`
     - **Password**: Create a strong password (note it down securely)
   - Click "Next: Networking >"

2. **Configure Networking**:
   - **Firewall rules**: 
     - Check "Allow public access from any Azure service within Azure to this server"
   - Click "Review + create" → "Create"
   - Wait for deployment (5-10 minutes)

3. **Create Database**:
   - Go to your PostgreSQL server resource
   - Click "Databases" in the left menu
   - Click "+ Add"
   - **Name**: `jobcleanser`
   - Click "Save"

4. **Add Database Connection to App Service**:
   - Go to your App Service → Configuration → Application settings
   - Add new setting:
     - **Name**: `DATABASE_URL`
     - **Value**: `postgres://jobcleanser:YOUR_PASSWORD@psql-job-cleanser.postgres.database.azure.com:5432/jobcleanser?sslmode=require`
       (Replace `YOUR_PASSWORD` with your actual password)
   - Click "Save"

### Option 2: Azure Cache for Redis (For Background Tasks)

If using Celery for background task processing:

1. **Create Redis Cache**:
   - Search for "Azure Cache for Redis" in the portal
   - Click "+ Create"
   - Fill in:
     - **Subscription**: Your subscription
     - **Resource group**: `rg-job-cleanser-pilot`
     - **DNS name**: `redis-job-cleanser` (must be globally unique)
     - **Location**: UK South
     - **Cache type**: Basic C0 (250 MB, for pilot)
   - Click "Review + create" → "Create"
   - Wait for deployment (15-20 minutes)

2. **Get Connection String**:
   - Go to your Redis Cache resource
   - Click "Access keys" in the left menu
   - Copy the "Primary connection string (StackExchange.Redis)"

3. **Add to App Service**:
   - Go to your App Service → Configuration → Application settings
   - Add new setting:
     - **Name**: `CELERY_BROKER_URL`
     - **Value**: Paste the connection string
   - Click "Save"

**Note**: For Celery workers, you'll need a separate container. Consider using Azure Container Instances or Azure Container Apps for this.

### Option 3: Persistent Storage (For File Uploads)

If you need persistent file storage for uploads or SQLite:

1. **Create Storage Account**:
   - Search for "Storage accounts" in the portal
   - Click "+ Create"
   - Fill in:
     - **Subscription**: Your subscription
     - **Resource group**: `rg-job-cleanser-pilot`
     - **Storage account name**: `stjobcleanser` (must be globally unique, lowercase only)
     - **Region**: UK South
     - **Performance**: Standard
     - **Redundancy**: Locally-redundant storage (LRS)
   - Click "Review + create" → "Create"

2. **Create File Share**:
   - Go to your Storage Account
   - Click "File shares" in the left menu under "Data storage"
   - Click "+ File share"
   - **Name**: `data`
   - **Tier**: Transaction optimized
   - Click "Create"

3. **Mount to App Service**:
   - Go to your App Service
   - Click "Configuration" in the left menu
   - Click "Path mappings" tab
   - Under "Azure Storage mounts", click "+ New Azure Storage Mount"
   - Fill in:
     - **Name**: `DataMount`
     - **Configuration options**: Basic
     - **Storage accounts**: Select `stjobcleanser`
     - **Storage type**: Azure Files
     - **Storage container**: Select `data`
     - **Mount path**: `/app/data`
   - Click "OK" then "Save"

---

## Monitoring & Logging

### View Application Logs

1. **Enable Logging**:
   - Go to your App Service
   - Click "App Service logs" in the left menu under "Monitoring"
   - **Application logging**: On
   - **Web server logging**: File System
   - Click "Save"

2. **Stream Logs**:
   - Go to "Log stream" in the left menu under "Monitoring"
   - Select "Application logs" or "Web server logs"
   - Watch real-time logs as your application runs

### Application Insights (Recommended)

1. **Enable Application Insights**:
   - Go to your App Service
   - Click "Application Insights" in the left menu under "Settings"
   - Click "Turn on Application Insights"
   - **Application Insights**: Create new
   - **New resource name**: `ai-job-cleanser`
   - **Location**: UK South
   - Click "Apply" → "Yes" to restart

2. **View Metrics**:
   - After a few minutes, go to Application Insights resource
   - Explore "Live metrics", "Performance", "Failures", and "Logs"

---

## Continuous Deployment Setup

### Option 1: Deploy from GitHub

1. **Connect GitHub**:
   - Go to your App Service
   - Click "Deployment Center" in the left menu
   - **Source**: GitHub
   - Click "Authorize" and sign in to GitHub
   - Select:
     - **Organization**: tenproduct
     - **Repository**: transformation-corporate-job-cleanser
     - **Branch**: deployment (or main)
   - Click "Save"

2. **Configure Build**:
   - Azure will create a GitHub Actions workflow automatically
   - Each push to the selected branch will trigger a new deployment

### Option 2: Deploy from Local Docker

1. **Enable Registry Webhooks**:
   - Go to your Container Registry
   - Click "Webhooks" in the left menu
   - Click "+ Add"
   - **Name**: `WebAppDeploy`
   - **Service URI**: Get this from App Service → Deployment Center → Webhook URL
   - **Actions**: push
   - Click "Create"

2. **Deploy Updates**:
   - Build and push new images to ACR (as in Step 3)
   - The webhook will automatically trigger App Service to pull the latest image

---

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `DJANGO_SECRET_KEY` | ✅ | Django secret key (generate unique per environment) |
| `DJANGO_DEBUG` | ✅ | Set to `False` in production |
| `DJANGO_ALLOWED_HOSTS` | ✅ | Your App Service hostname |
| `CORS_ALLOWED_ORIGINS` | ✅ | Full URL with https:// |
| `CSRF_TRUSTED_ORIGINS` | ✅ | Full URL with https:// |
| `DATABASE_URL` | ⚪ | PostgreSQL connection string (optional, uses SQLite if not set) |
| `AZURE_OPENAI_API_KEY` | ✅ | Azure OpenAI API key |
| `AZURE_OPENAI_ENDPOINT` | ✅ | Azure OpenAI endpoint URL |
| `AZURE_OPENAI_API_VERSION` | ⚪ | API version (default: 2024-02-15-preview) |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | ✅ | Deployment name (e.g., gpt-4o) |
| `CELERY_BROKER_URL` | ⚪ | Redis connection string (if using background tasks) |
| `WEBSITES_PORT` | ⚪ | Port for Azure (set to 8000) |
| `GUNICORN_WORKERS` | ⚪ | Number of Gunicorn workers (default: 2) |
| `GUNICORN_THREADS` | ⚪ | Threads per worker (default: 4) |
| `GUNICORN_TIMEOUT` | ⚪ | Request timeout in seconds (default: 120) |

---

## Troubleshooting

### Application Won't Start

1. **Check Logs**:
   - Go to App Service → Log stream
   - Look for error messages in the startup logs

2. **Common Issues**:
   - Verify all required environment variables are set in Configuration
   - Ensure `WEBSITES_PORT` is set to `8000`
   - Check that the Docker image was successfully pushed to ACR

3. **Test Image Locally**:
   ```powershell
   docker run -p 8000:8000 acrjobcleanser.azurecr.io/job-cleanser:latest
   ```

### Database Connection Issues

1. **PostgreSQL Firewall**:
   - Go to PostgreSQL server → Networking
   - Verify "Allow public access from any Azure service" is enabled
   - Or add your App Service's outbound IP addresses to firewall rules

2. **Connection String**:
   - Verify `DATABASE_URL` format is correct
   - Ensure password special characters are URL-encoded if needed
   - Check SSL mode is set to `require`

### Static Files Not Loading

1. **Check Container Logs**:
   - Look for "collectstatic" execution in startup logs
   - Verify no errors during static file collection

2. **WhiteNoise Configuration**:
   - Ensure WhiteNoise is in INSTALLED_APPS in settings.py
   - Verify STATIC_ROOT is correctly configured

### CORS Errors

1. **Check Settings**:
   - Go to App Service → Configuration
   - Verify `CORS_ALLOWED_ORIGINS` includes the full URL with `https://`
   - Ensure no trailing slashes

2. **CSRF Issues**:
   - Verify `CSRF_TRUSTED_ORIGINS` matches your domain exactly
   - Include the protocol (`https://`)

### Scaling Issues

1. **Scale Up** (increase VM size):
   - Go to App Service → Scale up (App Service plan)
   - Select a higher tier (e.g., S1, P1V2)

2. **Scale Out** (increase instances):
   - Go to App Service → Scale out (App Service plan)
   - Increase instance count manually or enable autoscaling

---

## Security Checklist

- [ ] `DJANGO_DEBUG` is set to `False`
- [ ] `DJANGO_SECRET_KEY` is unique and securely generated
- [ ] HTTPS is enabled (Azure handles this by default for *.azurewebsites.net)
- [ ] Database credentials are stored in App Settings (not in code)
- [ ] `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` are restrictive
- [ ] Container Registry admin access is disabled after initial setup (use managed identities instead)
- [ ] Sensitive files are excluded in `.dockerignore`
- [ ] Application Insights is enabled for monitoring
- [ ] Regular backups are configured for PostgreSQL (if used)

---

## Cost Management

### Pilot Configuration (Estimated ~£30-50/month)
- App Service Plan: B1 Basic (~£10/month)
- Container Registry: Basic (~£4/month)
- PostgreSQL: Burstable B1ms (~£12/month, if used)
- Redis: Basic C0 (~£13/month, if used)

### Tips to Reduce Costs:
1. **Use Free Tier** for pilot:
   - App Service: F1 Free tier (with limitations)
   - Container Registry: Use Docker Hub instead (free public repos)

2. **Stop Resources When Not in Use**:
   - Go to App Service → Overview → Click "Stop"
   - Note: PostgreSQL and Redis continue charging even when stopped

3. **Set Cost Alerts**:
   - Go to Subscriptions → Cost Management → Budgets
   - Create a budget with email alerts

---

## Cleanup

To remove all resources after the pilot:

1. Go to "Resource groups" in the Azure Portal
2. Find `rg-job-cleanser-pilot`
3. Click the resource group
4. Click "Delete resource group" at the top
5. Type the resource group name to confirm
6. Click "Delete"

All resources in the group will be deleted, and billing will stop.

---

## Next Steps

- **Custom Domain**: Add your own domain in App Service → Custom domains
- **SSL Certificate**: Upload or create a managed certificate
- **Backup Strategy**: Configure automated backups for PostgreSQL
- **Monitoring Alerts**: Set up alerts for errors, performance, and availability
- **CI/CD Pipeline**: Implement automated testing before deployment
