# Setting Up Celery for Background Processing

## Option 1: Quick Fix for Pilot (Synchronous Processing)

Add this environment variable to run tasks immediately without Celery:

**Environment Variable:**
- `CELERY_TASK_ALWAYS_EAGER` = `True`

This makes cleansing run synchronously (blocking) but requires no additional infrastructure.

---

## Option 2: Full Async Setup with Redis + Celery Worker

For production-ready async processing, you need:
1. Redis instance (message broker)
2. Celery worker (separate process or container)

### Step 1: Create Azure Cache for Redis

1. In Azure Portal, search for **"Azure Cache for Redis"** → Click **"+ Create"**
2. Fill in:
   - **Resource group**: `rg-job-cleanser-pilot`
   - **DNS name**: `job-cleanser-redis` (must be unique)
   - **Location**: Canada Central (same as your app)
   - **Cache type**: **Basic C0** (250 MB, ~£12/month)
3. Click **"Review + create"** → **"Create"**
4. ⏳ Wait 10-15 minutes for deployment

### Step 2: Get Redis Connection String

1. Go to your Redis instance
2. Click **"Access keys"** (under Settings)
3. Copy the **Primary connection string**
   - Format: `redis://:PASSWORD@job-cleanser-redis.redis.cache.windows.net:6379/0`
   - Or use **"Show access keys"** and build manually:
     ```
     redis://:YOUR_PRIMARY_KEY@job-cleanser-redis.redis.cache.windows.net:6380?ssl_cert_reqs=required
     ```

### Step 3: Update Web App Environment Variables

1. Go to your Web App → **Configuration** → **Environment variables**
2. Add or update:
   - `CELERY_BROKER_URL` = Your Redis connection string from Step 2
   - `CELERY_RESULT_BACKEND` = Same Redis connection string
3. **Remove** `CELERY_TASK_ALWAYS_EAGER` if you added it
4. Click **Save**

### Step 4: Create Celery Worker App Service

You have two options:

#### Option A: Separate App Service (Recommended)

1. Create a new Web App (same steps as main app):
   - **Name**: `app-job-cleanser-worker`
   - **Docker image**: Same `justincragg/corporate-job-cleanser:latest`
   - **Same App Service Plan**: Use `asp-job-cleanser` (no extra cost)
   
2. In the new Web App, go to **Configuration**:
   
   **General settings** → **Startup Command**:
   ```bash
   celery -A config worker --loglevel=info --concurrency=2
   ```

3. **Environment variables** - Add ALL the same variables as your main app:
   - `DJANGO_SECRET_KEY`
   - `DJANGO_ALLOWED_HOSTS`
   - `CELERY_BROKER_URL`
   - `CELERY_RESULT_BACKEND`
   - `AZURE_OPENAI_*` (all OpenAI settings)
   - Mount the SAME Azure Files storage (for database access)

4. Click **Save** and restart

#### Option B: Single Container with Supervisor (More Complex)

Modify your Dockerfile to run both Django + Celery worker using `supervisor`.

---

### Step 5: Verify Celery is Working

1. Check worker logs:
   - Go to your Celery worker app → **Log stream**
   - Look for: `celery@... ready.`

2. Test cleansing:
   - Try triggering a cleanse operation
   - Check worker logs for task execution
   - Main app should return immediately (not block)

---

## Cost Breakdown with Celery

| Resource | SKU | Cost/Month |
|----------|-----|-----------|
| App Service (main) | B1 Basic | £7-8 |
| App Service (worker) | Uses same plan | £0 (shared) |
| Azure Cache for Redis | Basic C0 | £12 |
| Storage Account | LRS | £2 |
| **Total** | | **~£21-22/month** |

**Note**: The worker runs on the same App Service Plan, so no extra compute cost.

---

## Monitoring Celery

### View Worker Status
- Worker App → **Log stream**: See task execution logs
- Main App logs: See task dispatch (`Task sent: ...`)

### Common Issues

**Worker not picking up tasks:**
- Verify `CELERY_BROKER_URL` is identical in both apps
- Check Redis connection from worker logs
- Ensure both apps can reach Redis (check firewall rules)

**Tasks failing:**
- Check worker logs for Python errors
- Ensure worker has same environment variables (OpenAI keys, etc.)
- Verify storage mount is accessible from worker

**Slow task execution:**
- Increase worker concurrency: `--concurrency=4`
- Scale up App Service Plan (B2 or higher)
- Consider multiple worker instances

---

## Cleanup

To remove Celery infrastructure:

1. Delete the worker Web App
2. Delete Azure Cache for Redis
3. Remove `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` from main app
4. Add back `CELERY_TASK_ALWAYS_EAGER=True` for synchronous operation
