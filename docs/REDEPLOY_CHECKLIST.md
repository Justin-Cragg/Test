# Azure App Service Redeploy Checklist

**Image Status**: ✅ Built locally and pushed to Docker Hub  
**Image**: `justincragg/corporate-job-cleanser:latest`  
**Changes**: WAL mode + Redis result backend + batch saves

---

## Steps to Redeploy (5 minutes)

### 1. Trigger Image Update in Azure Portal
```
https://portal.azure.com → Search "app-job-cleanser-pilot" → Go to resource
```

### 2. Restart to Pull Latest Image
- Navigate to: **Overview** (left sidebar)
- Click: **Restart** button (top right)
- **Wait 3-5 minutes** for app to restart

### 3. Monitor Startup Logs
- Navigate to: **Log stream** (left sidebar, under Monitoring)
- Watch for startup messages:
  ```
  Starting Gunicorn server
  ✓ SQLite WAL mode enabled
  ✓ Celery worker ready
  ```

### 4. Verify App is Running
- Open: `https://app-job-cleanser-pilot.azurewebsites.net`
- Login with your credentials
- Confirm dashboard loads

---

## Test the Fix

### Run a Test Cleansing
1. Go to **Cleanse** section
2. Create a test run with:
   - **Dataset**: 10,000 items (small test)
   - **Rules**: Select any active rule group
3. Monitor **Log stream** during cleansing:
   - Should see: `Batch saved 5000 items (progress: 5000/10000)`
   - Should see: `Batch saved 5000 items (progress: 10000/10000)`

### Verify Lock is No Longer Blocking
While cleansing is running (at step 2):
- **In another browser tab**: Try to login or access dashboard
- **Expected**: ✅ Success (may take 30 sec if unlucky, but won't timeout)
- **Before fix**: ❌ Would timeout completely

---

## If Issues Occur

### App won't restart
- Check **Log stream** for errors
- Verify `CELERY_RESULT_BACKEND=redis://localhost:6379/1` is set in **Configuration → Application settings**
- If error shows "PRAGMA", WAL mode may need adjustment:
  - Add environment variable: `DATABASE_WAL_DISABLED=true`
  - Restart app

### Slow startup (>10 minutes)
- First restart may be slow due to image pull
- Check **Deployment Center → Containers** to see pull progress
- Subsequent restarts will be faster

### Cleansing still hangs
- Check that **Redis sidecar** is running: **Deployment Center → Containers**
- Verify both Redis and Celery worker sidecars are listed
- Click **Restart** if any are missing

---

## Completion

After successful redeploy and test:
1. ✅ Note the deployment timestamp in your logs
2. ✅ Test with small dataset (5-10K items)
3. ✅ Confirm users can login during cleansing
4. ✅ Monitor next large production cleansing run for improvements

**Time to deploy**: ~5 minutes  
**Time to test**: ~5-10 minutes (depending on test data size)  
**Total**: ~15 minutes
