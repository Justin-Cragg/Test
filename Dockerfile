# =============================================================================
# Corporate Job Cleanser v2 - Production Dockerfile
# Multi-stage build: Frontend (Node) -> Backend (Python)
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1: Build Frontend
# -----------------------------------------------------------------------------
FROM node:20-alpine AS frontend-builder

WORKDIR /app/frontend

# Copy package files first for better caching
COPY frontend/package*.json ./

# Install dependencies
RUN npm ci --only=production=false

# Copy frontend source
COPY frontend/ ./

# Build the frontend for production
RUN npm run build

# -----------------------------------------------------------------------------
# Stage 2: Python Backend with Frontend Assets
# -----------------------------------------------------------------------------
FROM python:3.11-slim AS production

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY backend/requirements.txt ./

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source code
COPY backend/ ./

# Create static directory and copy frontend build output
RUN mkdir -p static
COPY --from=frontend-builder /app/frontend/dist/ ./static/

# Create necessary directories (including subdirectories for exports and reports)
RUN mkdir -p logs \
    media/reports/exports \
    media/reports \
    data/job_uploads \
    data/concierge_item_uploads

# Make startup script executable
RUN chmod +x startup.sh

# Create non-root user for security
RUN adduser --disabled-password --gecos '' appuser && \
    chown -R appuser:appuser /app && \
    chmod -R 755 /app/logs /app/media /app/data
USER appuser

# Expose port
EXPOSE 8000

# Health check - check if the server is healthy via dedicated endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import sys, urllib.request; \
import urllib.error; \
url = 'http://localhost:8000/health/'; \
try: \
    with urllib.request.urlopen(url, timeout=5) as resp: \
        code = resp.getcode(); \
        sys.exit(0 if 200 <= code < 400 else 1); \
except Exception: \
    sys.exit(1)" || exit 1

# Start application
CMD ["./startup.sh"]
