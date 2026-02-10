# Corporate Job Cleanser

A Django-based web application for cleansing and managing corporate job data and concierge items. This application allows organizations to upload, cleanse, review, and analyze job data using user-defined rules and AI-powered transformations.

## 🚀 Features

- **Data Management**: Upload and manage Jobs (from CRM v1) and Concierge Items (from CRM v2)
- **Flexible Rule Engine**: Define both standard condition-based rules and AI-powered rules
- **Rule Groups**: Organize and share rule sets across clients
- **Automated Cleansing**: Apply rules to cleanse data with comprehensive change tracking
- **Review Workflow**: Review cleansed data before final submission with approval process
- **Analytics & Reporting**: Analyze data quality and cleansing statistics
- **Multi-Tenant**: Support for multiple corporate clients with isolated data
- **User Management**: Role-based access control with admin and regular user roles
- **Scheme Management**: Organize data by schemes, groupings, and hierarchies

## 🏗️ Architecture

### Backend (Django)
- **Framework**: Django 5.0+ with Django REST Framework
- **Database**: SQLite (development) / PostgreSQL (production ready)
- **Task Queue**: Celery for asynchronous processing
- **Message Broker**: Redis
- **AI Integration**: Azure OpenAI for AI-powered rules
- **Authentication**: Django-allauth with Microsoft SSO support

### Frontend (React)
- **Framework**: React 19 with React Router
- **Build Tool**: Vite for fast development and building
- **UI Components**: Custom component library with Lucide icons
- **API Client**: Axios for REST API communication

### Core Modules

```
backend/
├── analytics/      # Analytics and reporting
├── cleanser/       # Core cleansing engine and workflows
├── clients/        # Client and scheme management
├── config/         # Django settings and configuration
├── jobs/           # Job and ConciergeItem models
├── rules/          # Rule engine (Standard and AI rules)
├── review/         # Review workflow for cleansed data
└── users/          # User authentication and management

frontend/
└── src/
    ├── components/ # Reusable React components
    ├── pages/      # Application pages
    ├── context/    # React context for state management
    └── constants/  # Application constants
```

## 📋 Prerequisites

- **Python**: 3.10 or higher
- **Node.js**: 16 or higher
- **Docker**: For Redis (or install Redis natively)
- **Azure OpenAI**: API key and endpoint (for AI rules)

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/tenproduct/transformation-corporate-job-cleanser.git
cd transformation-corporate-job-cleanser
```

### 2. Backend Setup

```bash
# Create and activate virtual environment (Windows PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# Install dependencies
cd backend
pip install -r requirements.txt

# Configure environment variables
cp ../.env.example ../.env
# Edit .env with your Azure OpenAI credentials

# Run migrations
python manage.py migrate

# Create superuser
python create_superuser.py

# (Optional) Load seed data
python seed_data.py

# Start development server
python manage.py runserver
```

### 3. Redis Setup

```bash
# Start Redis using Docker
docker run -d -p 6379:6379 --name corporate-job-cleanser-redis redis:7-alpine

# Or start existing container
docker start corporate-job-cleanser-redis
```

### 4. Celery Worker

```bash
# In a new terminal (with activated virtual environment)
cd backend
celery -A config worker --loglevel=info --pool=solo
```

### 5. Frontend Setup

```bash
# In a new terminal
cd frontend
npm install
npm run dev
```

### 6. Access the Application

- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **Django Admin**: http://localhost:8000/admin

### Quick Start with PowerShell Script

For Windows users, use the provided development script:

```powershell
.\scripts\dev.ps1
```

This script automatically:
- Checks and starts Redis
- Launches Django backend
- Launches Celery worker
- Launches React frontend

## 📚 Documentation

- **[User Guide](USER_GUIDE.md)**: Detailed usage instructions and workflows
- **[Architecture Guide](docs/ARCHITECTURE.md)**: Software and infrastructure architecture
- **[Frontend README](frontend/README.md)**: Frontend-specific documentation
- **Backend App READMEs**: Each Django app has its own README in `backend/{app}/README.md`
  - [Analytics](backend/analytics/README.md): Analytics and reporting
  - [Approvals](backend/approvals/README.md): Approval periods and locking
  - [Cleanser](backend/cleanser/README.md): Core cleansing engine
  - [Clients](backend/clients/README.md): Client and scheme management
  - [Ingestion](backend/ingestion/README.md): Snowflake data ingestion
  - [Jobs](backend/jobs/README.md): Job and ConciergeItem models
  - [Review](backend/review/README.md): Review workflow
  - [Rules](backend/rules/README.md): Rule engine
  - [Users](backend/users/README.md): User authentication

## 🔑 Environment Variables

Create a `.env` file in the root directory (use `.env.example` as template):

```env
# Django Settings
DJANGO_SECRET_KEY=your-secret-key-here

# Azure OpenAI Settings (required for AI rules)
AZURE_OPENAI_API_KEY=your_api_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource-name.openai.azure.com/
AZURE_OPENAI_API_VERSION=2024-02-15-preview
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o

# Microsoft SSO (Optional)
# SOCIAL_AUTH_MICROSOFT_TENANT_ID=your_tenant_id
# SOCIAL_AUTH_MICROSOFT_CLIENT_ID=your_client_id
# SOCIAL_AUTH_MICROSOFT_SECRET=your_client_secret
```

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# Run specific test files
pytest cleanser/tests/test_full_workflow.py
pytest rules/tests/test_comprehensive_rules.py
```

## 📦 Building for Production

### Backend

```bash
# Ensure environment variables are set for production
# Use PostgreSQL instead of SQLite
# Set DEBUG=False in settings

python manage.py collectstatic
python manage.py migrate
```

### Frontend

```bash
cd frontend
npm run build
# Built files will be in dist/
```

## 🔐 Security

- **Authentication**: Token-based authentication with Microsoft SSO support
- **Authorization**: Role-based access control (Admin vs Regular users)
- **Data Isolation**: Multi-tenant architecture with client-level data separation
- **Secrets Management**: Environment variables for sensitive data
- **Input Validation**: Comprehensive validation using Django ORM and Pydantic

## 🛠️ Technology Stack

### Backend
- Django 5.0+
- Django REST Framework
- Celery
- Redis
- Pandas & OpenPyXL (data processing)
- Azure OpenAI API
- Pytest (testing)

### Frontend
- React 19
- Vite
- React Router
- Axios
- Lucide React (icons)

## 📝 License

[Add your license information here]

## 🤝 Contributing

[Add contribution guidelines here]

## 📧 Support

[Add support contact information here]

## 🗺️ Roadmap

See [todo.md](todo.md) for current development priorities and known issues.
