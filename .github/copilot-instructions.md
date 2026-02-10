# Corporate Job Cleanser - Copilot Instructions

## Project Overview

A Django-based web application for cleansing and managing corporate job data with automated rule-based transformations and AI-powered cleansing capabilities.

**Tech Stack:**
- **Backend**: Django 5.0+, Django REST Framework, Celery, Redis
- **Frontend**: React 19, Vite, React Router
- **Database**: SQLite (dev), PostgreSQL (production)
- **AI**: Azure OpenAI for AI-based rules
- **Data**: Snowflake connector for ingestion
- **Testing**: pytest (backend), vitest (frontend)
- **Python**: 3.11 minimum
- **Node.js**: 20

**Repository Structure:**
```
/backend - Django backend application
  /analytics - Analytics and reporting
  /approvals - Approval periods and locking
  /cleanser - Core cleansing engine
  /clients - Client and scheme management
  /config - Django settings and configuration
  /ingestion - Snowflake data ingestion
  /jobs - Job and ConciergeItem models
  /review - Review workflow
  /rules - Rule engine (Standard and AI rules)
  /users - Authentication and user management
  manage.py - Django management script
  requirements.txt - Python dependencies
  pytest.ini - pytest configuration
  conftest.py - Shared test fixtures
/frontend - React frontend application
  /src - Source code
    /components - Reusable UI components
    /pages - Page components
    /context - React Context providers
    /tests - Frontend tests
  package.json - npm dependencies and scripts
  vite.config.js - Vite configuration
  vitest.config.js - Vitest test configuration
/.github - GitHub configuration
  /workflows - CI/CD workflows
    ci.yml - Main CI pipeline
  copilot-instructions.md - This file
```

## Environment Setup

**Prerequisites:**
1. Python 3.11+ installed
2. Node.js 20+ installed
3. Docker Desktop (for Redis) OR Redis installed natively
4. Azure OpenAI API credentials (for AI rules)

**Initial Setup Steps:**

1. **Clone and setup environment:**
   ```bash
   git clone https://github.com/tenproduct/transformation-corporate-job-cleanser.git
   cd transformation-corporate-job-cleanser
   ```

2. **Backend setup (ALWAYS run these in order):**
   ```bash
   # Create virtual environment
   python -m venv .venv
   
   # Activate virtual environment (Windows PowerShell)
   .venv\Scripts\Activate.ps1
   
   # Install Python dependencies (takes ~2-3 minutes)
   cd backend
   pip install -r requirements.txt
   
   # Configure environment variables
   cd ..
   cp .env.example .env
   # Edit .env with your Azure OpenAI credentials and other settings
   
   # Run database migrations (takes ~10-15 seconds)
   cd backend
   python manage.py migrate
   
   # Create superuser
   python scripts/create_superuser.py
   
   # (Optional) Load seed data
   python scripts/seed_data.py
   ```

3. **Frontend setup:**
   ```bash
   cd frontend
   npm ci  # Use npm ci for clean installs, takes ~1-2 minutes
   ```

4. **Redis setup (required for Celery):**
   ```bash
   # Option A: Using Docker (recommended)
   docker run -d -p 6379:6379 --name corporate-job-cleanser-redis redis:7-alpine
   
   # Option B: For development without Redis, set in .env:
   # CELERY_TASK_ALWAYS_EAGER=True  (runs tasks synchronously)
   ```

## Build Commands

**Backend:**
```bash
# Always activate virtual environment first
.venv\Scripts\Activate.ps1

cd backend

# Run development server (default port 8000)
python manage.py runserver
# Server starts in ~3-5 seconds

# Run migrations (ALWAYS run after model changes)
python manage.py migrate

# Create migrations (after model changes)
python manage.py makemigrations

# Create superuser
python scripts/create_superuser.py
```

**Frontend:**
```bash
cd frontend

# Development server (default port 5173)
npm run dev
# Server starts in ~2-3 seconds

# Production build
npm run build
# Build takes ~10-15 seconds, outputs to dist/

# Preview production build
npm run preview
```

**Full Development Environment (Windows PowerShell):**
```powershell
# Use the provided dev.ps1 script to start all services
.\dev.ps1
# This starts: Redis container, Django backend, Celery worker, and React frontend
```

## Testing

**Backend Tests (pytest):**
```bash
cd backend
.venv\Scripts\Activate.ps1

# Run all tests (takes ~15-30 seconds)
pytest

# Run with verbose output
pytest --verbose --tb=short

# Run specific test file
pytest rules/tests/test_rules.py

# Run specific test
pytest rules/tests/test_rules.py::test_rule_creation

# Run with coverage
pytest --cov=. --cov-report=html
```

**Important:** Backend tests require Redis to be running. Tests use shared fixtures from `backend/conftest.py` which provides fixtures for users, clients, schemes, rules, jobs, and cleanse runs.

**Frontend Tests (vitest):**
```bash
cd frontend

# Run tests in watch mode
npm test

# Run tests once
npm test:run

# Run with coverage
npm test:coverage
```

**Common Test Issues:**
- **Backend tests fail with Redis connection error**: Ensure Redis is running on localhost:6379 or set `CELERY_TASK_ALWAYS_EAGER=True` in environment
- **Frontend tests fail with module errors**: Run `npm ci` to ensure clean install
- **Tests timeout**: Some tests may need increased timeout for Celery tasks

## Linting and Code Quality

**Backend (flake8):**
```bash
cd backend
pip install flake8

# Check for critical errors only
flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics

# Full check (max line length 150)
flake8 . --count --max-complexity=10 --max-line-length=150 --statistics
```

**Frontend (eslint):**
```bash
cd frontend

# Run linter
npm run lint

# Auto-fix issues
npm run lint -- --fix
```

## CI/CD Pipeline

**GitHub Actions Workflow:** `.github/workflows/ci.yml`

The CI pipeline runs on push/PR to main/master/develop branches and includes:

1. **Backend Tests Job:**
   - Sets up Python 3.11
   - Starts Redis service container
   - Installs dependencies from requirements.txt
   - Runs Django migrations
   - Runs pytest with verbose output
   - Runs flake8 linting (continue-on-error)

2. **Frontend Tests Job:**
   - Sets up Node.js 20
   - Installs dependencies with npm ci
   - Runs vitest tests (continue-on-error)
   - Builds frontend with Vite
   - Runs eslint linting (continue-on-error)

3. **Security Check Job:**
   - Runs safety check on Python dependencies
   - Runs npm audit on frontend dependencies
   - Both continue-on-error to not block PRs

**To replicate CI locally:**
```bash
# Backend (with Redis running)
cd backend
python manage.py migrate
pytest --verbose --tb=short
flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics

# Frontend
cd frontend
npm ci
npm test:run
npm run build
npm run lint
```

## Architecture and Key Concepts

**Data Flow:**
1. **Ingestion** → Data imported from Snowflake into Job/ConciergeItem models
2. **Cleansing** → CleanseRun applies RuleGroups to data in date ranges
3. **Review** → Users review cleansed data before approval
4. **Approval** → ApprovalPeriod locks data for final submission

**Rule System:**
- **RuleGroup**: Collection of rules, can be global or shared across clients
- **Rule Types**:
  - `STANDARD`: JSON-based conditions with operators (equals, contains, etc.)
  - `AI`: LLM-based using Azure OpenAI with natural language prompts
- **Actions**: JSON-defined actions (delete, update, split, highlight)
- **Conditions**: Support recursive AND/OR logic for complex matching

**Models:**
- `clients.CorporateClient`: Multi-tenant client isolation
- `clients.Scheme`: Client schemes and groupings
- `jobs.Job`: CRM v1 job data
- `jobs.ConciergeItem`: CRM v2 concierge item data
- `rules.Rule`: Individual cleansing rule
- `rules.RuleGroup`: Collection of rules
- `cleanser.CleanseRun`: Cleansing execution record
- `approvals.ApprovalPeriod`: Data locking for approval

## Development Guidelines

**Code Changes:**
1. Always write/update tests for new features or bug fixes
2. Update `backend/seed_data.py` if models change
3. Update this file if architectural changes are made
4. Run tests before committing
5. Check linting passes

**Testing Strategy:**
- Backend: Use fixtures from `conftest.py`, mark tests with `@pytest.mark.django_db`
- Frontend: Use @testing-library/react, mock API calls with axios
- Integration: Test complete workflows (ingestion → cleansing → review)

**Common Patterns:**
- Rules use JSONField for flexible conditions/actions
- Celery tasks for async processing (cleansing, ingestion)
- Rate limiting configured via django-ratelimit
- All API endpoints use DRF with token authentication

**Environment Variables:**
- Use `.env.example` as template
- Never commit `.env` files
- Key variables: `DJANGO_SECRET_KEY`, `AZURE_OPENAI_*`, `CELERY_BROKER_URL`

**Known Issues/Workarounds:**
- Windows: Use PowerShell for `.venv\Scripts\Activate.ps1`
- Celery on Windows: Use `--pool=solo` flag for worker
- Redis timeout: Increase `initial_wait` for long-running commands
- SQLite limitations: Use PostgreSQL for production deployments

## File Locations

- **Configuration**: `backend/config/settings.py`, `.env`
- **Root files**: `README.md`, `docker-compose.yml`, `Dockerfile`, `dev.ps1`
- **Deployment docs**: `DEPLOYMENT.md`, `DEPLOYMENT_PILOT.md`, `DEPLOYMENT_PORTAL.md`, `CELERY_SETUP.md`, `REDEPLOY_CHECKLIST.md`
- **Architecture**: `docs/ARCHITECTURE.md` - Software and infrastructure architecture documentation
- **Frontend config**: `frontend/vite.config.js`, `frontend/eslint.config.js`, `frontend/package.json`
- **Frontend README**: `frontend/README.md` - Frontend-specific documentation
- **Backend app READMEs**: Each Django app has a README at `backend/{app}/README.md`
- **Test config**: `backend/pytest.ini`, `backend/conftest.py`, `frontend/vitest.config.js`

## Documentation Maintenance

**IMPORTANT**: After making changes to the codebase, update relevant documentation:

1. **Django App Changes**: If you modify a Django app (add models, views, services, etc.), update that app's README in `backend/{app}/README.md`
   - Document new models and their purpose
   - Document new API endpoints
   - Update integration points if changed
   - Update usage examples

2. **Architecture Changes**: If you change the system architecture, update `docs/ARCHITECTURE.md`
   - New external integrations
   - Changes to deployment strategy
   - New infrastructure components
   - Security model changes
   - Data flow modifications

3. **Frontend Changes**: If you add/modify major frontend features, update `frontend/README.md`
   - New pages or components
   - New routing patterns
   - State management changes
   - API integration changes

4. **Main README**: Update `README.md` for:
   - New features or capabilities
   - Changed prerequisites
   - Updated quick start steps
   - New environment variables

5. **Copilot Instructions**: Update `.github/copilot-instructions.md` for:
   - New build/test commands
   - Changed development workflow
   - New tools or dependencies
   - Updated file locations
