# Azure Pilot Deployment Guide

Quick deployment guide for a 1-day pilot using Azure App Service with persistent SQLite storage.

## What You'll Deploy

- **App Service Web App**: Django + React frontend
- **Azure Files**: Persistent storage for SQLite database and uploads
- **Redis Sidecar Container**: Message broker for background jobs
- **Celery Worker Sidecar Container**: Background job processing

**Total Estimated Cost**: ~£8-10/month (includes main app + sidecar containers)

**Note**: This guide uses sidecar containers for Redis and Celery, which share the same App Service instance. This is more cost-effective than separate services while still providing full background job processing capabilities.

---

## Prerequisites

1. **Azure Account** with active subscription
2. **Docker Desktop** installed locally
3. **PowerShell** or Command Prompt

---

## Step 1: (Optional) Build and Test Docker Image Locally

This step is optional if you trust the public image. Skip to Step 2 if you prefer.

```powershell
# Navigate to project directory
cd "C:\Users\JustinCragg\OneDrive - Ten Group\Documents\Transformations Team\Coding Projects\Q4 Projects\corporate_job_cleanser_v2"

# Build the image
docker build -t corporate-job-cleanser:latest .

# Test locally (with frontend)
docker run -p 8000:8000 `
  -e DJANGO_SECRET_KEY="test-secret-key-change-in-production" `
  -e DJANGO_DEBUG="False" `
  -e DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1" `
  -e DISABLE_SSL_REDIRECT="True" `
  corporate-job-cleanser:latest
```

**Test the build**: 
1. Open http://localhost:8000/ in your browser to see the React frontend
2. Open http://localhost:8000/admin/ to see the Django admin panel
3. You may need to wait 2-3 minutes for the app to fully start and serve the frontend

Press `Ctrl+C` to stop the container.

---

## Step 2: Create Azure Resources

### 2.1 Create Resource Group

1. Go to https://portal.azure.com
2. Search for **"Resource groups"** → Click **"+ Create"**
3. Fill in:
   - **Resource group**: `rg-job-cleanser-pilot`
   - **Region**: UK South
4. Click **"Review + create"** → **"Create"**

### 2.2 Create Storage Account (For SQLite Persistence)

1. Search for **"Storage accounts"** → Click **"+ Create"**
2. Fill in:
   - **Resource group**: `rg-job-cleanser-pilot`
   - **Storage account name**: `stjobcleanser` (must be unique, lowercase only)
   - **Region**: UK South
   - **Performance**: Standard
   - **Redundancy**: Locally-redundant storage (LRS)
3. Click **"Review + create"** → **"Create"**

4. **Create File Share**:
   - Go to the storage account → **"File shares"** (under Data storage)
   - Click **"+ File share"**
   - **Name**: `appdata`
   - **Tier**: Transaction optimized
   - Click **"Create"**

5. **Get Access Credentials**:
   - Go to storage account → **"Access keys"**
   - Copy **Storage account name** and **Key 1** (you'll need these in Step 4)

---

## Step 3: Create App Service Plan and Web App

### 3.1 Create App Service Plan

1. Search for **"App Service plans"** → Click **"+ Create"**
2. Fill in:
   - **Resource group**: `rg-job-cleanser-pilot`
   - **Name**: `asp-job-cleanser`
   - **Operating System**: Linux
   - **Region**: UK South
   - **Pricing tier**: Click **"Change size"** → Select **B1** (Basic, ~£7-8/month)
3. Click **"Review + create"** → **"Create"**

### 3.2 Create Web App

1. Search for **"App Services"** → Click **"+ Create"** → **"Web App"**
2. In the **Basics** tab:
   - **Resource group**: `rg-job-cleanser-pilot`
   - **Name**: `app-job-cleanser-pilot` (must be globally unique)
   - **Publish**: Docker Container
   - **Operating System**: Linux
   - **Region**: UK South
   - **App Service Plan**: Select `asp-job-cleanser`
3. Click **"Next: Docker >"**

4. In the **Docker** tab:
   - **Image Source**: Docker Hub
   - **Image and tag**: `justincragg/corporate-job-cleanser:latest`
   - **Startup Command**: Leave blank
5. Click **"Review + create"** → **"Create"**
6. ⏳ Wait for deployment, then click **"Go to resource"**

---

## Step 4: Mount Persistent Storage

1. In your Web App, go to **"Configuration"** in the left menu
2. Click **"Path mappings"** tab
3. Click **"+ New Azure Storage Mount"**
4. Fill in:
   - **Name**: `DataMount`
   - **Configuration options**: Basic
   - **Storage accounts**: Select `stjobcleanser`
   - **Storage type**: Azure Files
   - **Storage container**: Select `appdata`
   - **Mount path**: `/app/data`
5. Click **"OK"** then **"Save"**
6. The app will restart automatically

---

## Step 5: Configure Environment Variables

1. In your Web App, go to **"Configuration"** in the left menu
2. Click **"Application settings"** tab

3. **Generate Django Secret Key** (in PowerShell):
   ```powershell
   .venv\Scripts\Activate.ps1
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

4. Click **"+ New application setting"** for each variable:

   | Name | Value |
   |------|-------|
   | `DJANGO_SECRET_KEY` | Your generated secret key |
   | `DJANGO_DEBUG` | `False` |
   | `DJANGO_ALLOWED_HOSTS` | Get from Web App URL (see below) |
   | `CORS_ALLOWED_ORIGINS` | `https://YOUR-APP-URL` |
   | `CSRF_TRUSTED_ORIGINS` | `https://YOUR-APP-URL` |
   | `DATABASE_PATH` | `/app/data/db.sqlite3` |
   | `AZURE_OPENAI_API_KEY` | Your OpenAI API key |
   | `AZURE_OPENAI_ENDPOINT` | Your OpenAI endpoint |
   | `AZURE_OPENAI_API_VERSION` | `2024-02-15-preview` |
   | `AZURE_OPENAI_DEPLOYMENT_NAME` | `gpt-4o` |
   | `WEBSITES_PORT` | `8000` |
   | `PORT` | `8000` |
   | `CELERY_BROKER_URL` | `redis://localhost:6379/0` |
   | `CELERY_RESULT_BACKEND` | `redis://localhost:6379/0` |
   | `DJANGO_SUPERUSER_USERNAME` | `admin` (or your preferred username) |
   | `DJANGO_SUPERUSER_EMAIL` | Your email |
   | `DJANGO_SUPERUSER_PASSWORD` | A strong password |

   **To get your app URL**: Go to **"Overview"** → Copy the **Default domain** (e.g., `app-job-cleanser-pilot.azurewebsites.net`)

   **Important for DJANGO_ALLOWED_HOSTS**: Include `localhost,127.0.0.1` along with your domain:
   ```
   app-job-cleanser-pilot.azurewebsites.net,localhost,127.0.0.1
   ```

   Use this URL format for CORS/CSRF: `https://app-job-cleanser-pilot.azurewebsites.net`

5. Click **"Save"** at the top
6. The app will restart automatically

### 5.1 Configure Sidecar Containers

Sidecar containers run alongside your main app container and share the `localhost` network. This allows Redis and Celery to communicate without exposing ports externally.

#### Add Redis Sidecar

1. In your Web App, go to **"Deployment Center"** in the left menu
2. Click the **"Containers"** tab
3. Click **"+ Add"** to add a container
4. Fill in:
   - **Name**: `redis`
   - **Type**: Sidecar
   - **Image source**: Other container registries
   - **Registry**: `https://index.docker.io`
   - **Image and tag**: `mirror/docker/library/redis:7.2`
   - **Port**: Leave empty (Redis doesn't need external port exposure)
   - **Startup command**: Leave empty (uses default)
5. Click **"Apply"**

#### Add Celery Worker Sidecar

1. Still in **"Deployment Center"** → **"Containers"** tab
2. Click **"+ Add"** again
3. Fill in:
   - **Name**: `celery-worker`
   - **Type**: Sidecar
   - **Image source**: Other container registries
   - **Registry**: `https://index.docker.io`
   - **Image and tag**: `justincragg/corporate-job-cleanser:latest`
   - **Port**: Leave empty (Celery workers don't expose ports)
   - **Startup command**: `celery -A config worker --loglevel=info --concurrency=2`
4. **Important**: Check **"Allow access to all app settings"** to inherit environment variables
5. Click **"Apply"**

6. Click **"Save"** at the top of the Deployment Center
7. The app will restart with all three containers (main, redis, celery-worker)

**Verification**:
- Go to **"Log stream"** and you should see logs from all three containers
- Look for "Ready to accept connections" from Redis
- Look for "celery@... ready" from the Celery worker

### 5.2 Configure HTTPS (Optional - For Production)

For the pilot, HTTPS can be disabled. For production, follow these steps:

1. Go to **Configuration** → **General settings**
2. Set **HTTPS Only** to **Off** for now (pilot testing)
3. Click **Save**

**For Production**: To enable HTTPS properly:
- Keep **HTTPS Only** set to **On**
- Django needs to trust Azure's proxy headers (this requires code changes in `settings.py`)
- See the "Production Deployment" guide for full HTTPS configuration

---

## Step 6: Initialize Database

The superuser will be created automatically on first startup using the credentials from your environment variables (`DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD`).

Check the Log stream to confirm:
```
✓ Superuser created: admin
```

If you need to create additional users or change the superuser password later, you can use the Django admin panel at `/admin/`.

---

## Step 7: Access Your Application

1. In your Web App, go to **"Overview"**
2. Click the **Default domain** link
3. You should see the login page!
4. Login with the superuser credentials you created
5. Open `/admin/` to access the Django admin panel

---

## Architecture Summary

```
┌───────────────────────────────────────────────┐
│   Azure App Service (B1 Basic)                │
│                                               │
│   ┌──────────────────────┐                    │
│   │  Main Container      │                    │
│   │  Django + React App  │                    │
│   │  (Port 8000)         │                    │
│   └──────────────────────┘                    │
│             ↕ localhost                       │
│   ┌──────────────────────┐                    │
│   │  Redis Sidecar       │                    │
│   │  (Port 6379)         │                    │
│   └──────────────────────┘                    │
│             ↕ localhost                       │
│   ┌──────────────────────┐                    │
│   │  Celery Worker       │                    │
│   │  Sidecar             │                    │
│   └──────────────────────┘                    │
│                                               │
│   All containers mount:                       │
│   - /app/data/db.sqlite3                      │
│   - /app/data/uploads/                        │
└───────────────────────────────────────────────┘
              │
              └─── Azure Files (SQLite + uploads)
```

**Data Persistence**: 
- SQLite database: `/app/data/db.sqlite3` (persisted via Azure Files)
- Uploaded files: `/app/data/job_uploads/` and `/app/data/concierge_item_uploads/`
- Survives app restart/redeploy

**Sidecar Containers**:
- **Redis**: Message broker for Celery tasks, accessible at `localhost:6379`
- **Celery Worker**: Processes background jobs (data cleansing, AI analysis)
- All containers share the same `localhost` network - no external ports exposed
- Redis and Celery worker restart automatically with the main app

---

## Monitoring & Logs

### View Logs

1. Go to your Web App → **"Log stream"** (under Monitoring)
2. Select:
   - **Docker Container logs**: Application and HTTP request logs
   - **Docker Container stderr**: Error messages

### View Metrics

1. Go to **"Metrics"** (under Monitoring)
2. View:
   - CPU percentage
   - Memory percentage
   - HTTP requests
   - Response times
   - Error rates

### Application Insights (Optional)

1. Go to your Web App → **"Application Insights"**
2. Click **"Enable"** if not already enabled
3. After a few minutes, view detailed metrics and performance data

---

## Common Issues & Solutions

### Issue: App won't start or stuck on "Starting..."
**Solution**: 
- Check Log stream for errors
- Verify all environment variables are set correctly in Configuration
- Ensure DJANGO_ALLOWED_HOSTS matches your domain exactly
- Check that Azure Files storage account access key is correct

### Issue: Can't upload/save data (permission denied)
**Solution**:
- Verify Azure Files mount is connected: Go to Configuration → Path mappings
- Check storage account access key is correct (Key 1 from Access keys)
- Ensure mount path is `/app/data`
- Restart the Web App (Overview → Restart)

### Issue: Files lost after redeploy
**Solution**:
- Verify Volume mount is persisted to Azure Files (not container storage)
- Check Django settings use `/app/data/db.sqlite3` for database path
- Ensure mount path is `/app/data` in Configuration → Path mappings

### Issue: 500 errors on API calls
**Solution**:
- Check CORS_ALLOWED_ORIGINS and CSRF_TRUSTED_ORIGINS match your domain exactly
- Include `https://` in the URLs
- No trailing slashes
- Clear browser cache and cookies

### Issue: Slow startup (takes > 5 minutes)
**Solution**:
- First startup is slower due to image download and dependencies (3 images: main, redis, celery-worker)
- Subsequent restarts will be faster
- Check Log stream to see progress

### Issue: Background jobs not processing (Connection refused)
**Solution**:
- Verify Redis sidecar is running: Check Deployment Center → Containers tab
- Check Log stream for "Ready to accept connections" from Redis container
- Verify `CELERY_BROKER_URL=redis://localhost:6379/0` is set in Environment variables
- Ensure Celery worker sidecar has "Allow access to all app settings" checked
- Check Log stream for "celery@... ready" from celery-worker container

### Issue: Only main container logs visible
**Solution**:
- In Log stream, you should see logs from all three containers
- If only seeing main container logs, go to Deployment Center → Containers
- Verify all three containers (main, redis, celery-worker) are listed
- Click Restart to reload container configuration

### Issue: "Application Error" or site won't load
**Solution**:
- Ensure `WEBSITES_PORT` and `PORT` are both set to `8000` in Environment variables
- Ensure `DJANGO_ALLOWED_HOSTS` includes `localhost,127.0.0.1` along with your domain
- For pilot: Set **HTTPS Only** to **Off** in Configuration → General settings
- Check Log stream for errors after trying to access the site
- Remove the Azure Files mount temporarily to test if it's causing permission issues

---

## Updating Your Application

When you push a new version to Docker Hub (`justincragg/corporate-job-cleanser:latest`):

1. Go to your Web App → **"Deployment Center"** (under Deployment)
2. The app is configured to pull from Docker Hub automatically
3. To manually trigger an update:
   - Go to **"Overview"** → Click **"Restart"**
   - The app will pull the latest image from Docker Hub and restart

Alternatively, you can redeploy from CLI:
```powershell
# If using Azure CLI
az webapp deployment container config --name app-job-cleanser-pilot --resource-group rg-job-cleanser-pilot
az webapp deployment container push --name app-job-cleanser-pilot --resource-group rg-job-cleanser-pilot
```

---

## Cost Breakdown

| Resource | SKU | Estimated Cost/Month |
|----------|-----|---------------------|
| App Service Plan | Linux B1 Basic | ~£7-8 |
| Storage Account | LRS with file share | ~£2 |
| **Total** | | **~£9-10/month** |

### Cost Saving Tips:
- B1 Basic tier is the minimum for production-like apps (F1 Free has limitations)
- Stop the Web App when not in use (Overview → Stop)
- Storage Account continues charging when Web App is stopped
- Delete entire resource group when pilot complete to stop all charges
- Consider Standard S1 (~£50/month) if you need better performance for production

---

## Cleanup

When pilot is complete:

1. Go to **"Resource groups"** in Azure Portal
2. Select `rg-job-cleanser-pilot`
3. Click **"Delete resource group"**
4. Type the resource group name to confirm
5. Click **"Delete"**

All resources and billing will stop immediately.

---

## Security Checklist

- [x] HTTPS enabled automatically by Azure App Service
- [x] Database persisted in Azure Files (private to your subscription)
- [x] Environment variables stored securely in Configuration
- [x] SQLite accessible only to App Service instance
- [x] No external message broker exposed (no Celery for pilot)
- [x] Docker image from public registry (check image before deploying to production)

---

## Scaling and Production Considerations

### Current Setup (Sidecar Architecture)

The pilot uses **sidecar containers** for Redis and Celery worker, which is cost-effective and simple for development/testing:

**Pros**:
- ✅ Low cost (~£8-10/month total)
- ✅ Simple configuration
- ✅ All components in one App Service
- ✅ Shared localhost network

**Cons**:
- ⚠️ All containers share CPU/memory on B1 Basic tier (1.75 GB RAM, 1 vCPU)
- ⚠️ If one container crashes, may affect others
- ⚠️ Limited scalability

### Production Scaling Options

For production workloads with higher traffic or more intensive background processing:

#### Option 1: Upgrade App Service Plan

Scale vertically to get more resources for all containers:
- **S1 Standard**: 1.75 GB RAM, 1 vCPU (~£50/month) - Auto-scaling, staging slots
- **P1v3 Premium**: 8 GB RAM, 2 vCPU (~£120/month) - Better performance, VNet integration

#### Option 2: Separate App Service for Celery Worker

Move Celery to its own App Service for independent scaling:
1. Create another App Service with the same Docker image
2. Override startup command: `celery -A config worker --loglevel=info --concurrency=4`
3. Keep Redis as sidecar or move to Azure Cache for Redis
4. Both App Services use same `CELERY_BROKER_URL`
5. Cost: ~£15-20/month (two B1 instances)

#### Option 3: Azure Cache for Redis

Replace Redis sidecar with managed Redis:
1. Create **Azure Cache for Redis** (Basic C0: ~£12/month)
2. Update `CELERY_BROKER_URL` to Redis endpoint
3. Remove Redis sidecar container
4. Benefits: Persistence, monitoring, better reliability

#### Option 4: Migrate to Azure Container Apps

For microservices architecture:
- Separate scaling for web app, worker, and Redis
- Pay per second of compute
- Built-in KEDA-based autoscaling
- Cost: Variable based on usage

**Recommendation for Production**: 
- Start with current sidecar setup
- Monitor CPU/Memory usage in Metrics
- If CPU > 70% sustained or memory issues, upgrade to S1 Standard
- If background jobs are slow, add separate Celery App Service
- Consider Azure Cache for Redis for better reliability and persistence
