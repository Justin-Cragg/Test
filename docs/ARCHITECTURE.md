# Corporate Job Cleanser - Architecture Documentation

## Table of Contents

1. [System Overview](#system-overview)
2. [Software Architecture](#software-architecture)
3. [Infrastructure Architecture](#infrastructure-architecture)
4. [Data Architecture](#data-architecture)
5. [Security Architecture](#security-architecture)
6. [Deployment Architecture](#deployment-architecture)
7. [Integration Points](#integration-points)
8. [Scalability Considerations](#scalability-considerations)

---

## System Overview

The Corporate Job Cleanser is a full-stack web application designed to automate and streamline the cleansing of corporate job data from multiple CRM systems (v1 and v2). It provides a comprehensive workflow for data ingestion, rule-based transformation, AI-powered cleansing, human review, and final approval.

### Key Capabilities

- **Multi-tenant Architecture**: Support for multiple corporate clients with isolated data
- **Dual Data Sources**: Handle Jobs (CRM v1) and Concierge Items (CRM v2)
- **Automated Ingestion**: Scheduled data import from Snowflake data warehouse
- **Rule Engine**: Standard condition-based and AI-powered cleansing rules
- **Review Workflow**: Human-in-the-loop approval before finalizing changes
- **Approval Periods**: Lock mechanisms to prevent changes to finalized data
- **Analytics**: Comprehensive reporting on data quality and cleansing effectiveness

### Target Users

- **Regular Users**: Create rules, run cleansing, review data
- **Admin Users**: Manage users, clients, global rules, system configuration
- **Reviewers**: Approve or reject cleansing changes
- **Analysts**: View analytics and generate reports

---

## Software Architecture

### Architecture Pattern

The system follows a **Three-Tier Architecture** with clear separation of concerns.

### Backend Architecture (Django)

#### Django Apps

The backend is organized into specialized Django applications:

- **users/**: Authentication and user management
- **clients/**: Multi-tenant client and scheme management
- **jobs/**: Job and ConciergeItem data models
- **rules/**: Rule engine (standard + AI)
- **cleanser/**: Core cleansing orchestration
- **ingestion/**: Snowflake data pipeline
- **review/**: Review workflow
- **approvals/**: Approval periods and locking
- **analytics/**: Reporting and analytics

#### Key Design Patterns

1. **Service Layer Pattern**: Complex business logic in service modules
2. **Repository Pattern**: Data access through Django ORM
3. **Task Queue Pattern**: Long-running operations via Celery
4. **Strategy Pattern**: Different rule types use different strategies
5. **Observer Pattern**: Future WebSocket integration

### Frontend Architecture (React)

Single-page application with:
- **Context API** for global state management
- **Component-based** architecture
- **RESTful API** communication via Axios
- **Protected routes** for authentication

---

## Infrastructure Architecture

### Development Environment

- **Python 3.11+** with virtual environment
- **Node.js 20+** for frontend
- **Docker** for Redis container
- **SQLite** database (development only)
- **Local services** on ports 8000 (Django), 5173 (Vite), 6379 (Redis)

### Production Environment (Azure)

- **Azure App Service**: Django + React hosting
- **Azure Container Instances**: Celery workers
- **Azure Database for PostgreSQL**: Primary data store
- **Azure Cache for Redis**: Message broker and caching
- **Azure Blob Storage**: Static and media files
- **Application Insights**: Logging and monitoring
- **Azure Key Vault**: Secrets management

---

## Data Architecture

### Database Schema

Multi-tenant design with client-based data isolation:
- **CustomUser** ↔ **CorporateClient** (M:N)
- **CorporateClient** → **Scheme** (1:N)
- **CorporateClient** → **Job/ConciergeItem** (1:N)
- **CorporateClient** → **RuleGroup** (1:N)
- **RuleGroup** → **Rule** (1:N)
- **CleanseRun** tracks cleansing operations
- **ApprovalPeriod** manages data locking

### Data Flow

1. **Ingestion**: Snowflake → Django (scheduled, every 12 hours)
2. **Cleansing**: Rules applied to data via Celery tasks
3. **Review**: Human review of changes
4. **Approval**: Lock periods prevent further changes
5. **Export**: Cleansed data exported to Excel/CSV

---

## Security Architecture

### Authentication & Authorization

- **Email/password** authentication
- **Microsoft SSO** via django-allauth
- **Token-based API** access (DRF tokens)
- **Role-Based Access Control** (superuser, staff, regular user)
- **Client-scoped queries** for data isolation

### Data Security

- **HTTPS/TLS** for all connections
- **Encryption at rest** (Azure PostgreSQL)
- **Azure Key Vault** for secrets
- **Input validation** via Django forms/DRF serializers
- **CORS** restrictions
- **Rate limiting** on API endpoints

---

## Deployment Architecture

### CI/CD Pipeline

**GitHub Actions** workflow:
1. Run backend tests (pytest, flake8)
2. Run frontend tests (vitest, eslint)
3. Security checks (safety, npm audit)
4. Build artifacts (frontend build, Docker images)
5. Deploy to Azure (App Service, Container Instances)

### Database Migrations

- **Development**: `python manage.py migrate`
- **Production**: Automated in deployment script
- **Strategy**: Forward-only, backward-compatible migrations

### Rollback Strategy

- **Code**: Revert to previous Docker image
- **Database**: Point-in-time restore from backups
- **Keep last 3 versions** available

---

## Integration Points

### External Systems

#### Snowflake Data Warehouse

- **Connection**: snowflake-connector-python
- **Direction**: Pull-based ingestion (Snowflake → Django)
- **Frequency**: Every 12 hours (scheduled)
- **Pattern**: Watermark-based incremental ingestion

#### Azure OpenAI

- **Connection**: REST API via openai package
- **Direction**: Request/response (Django → Azure OpenAI)
- **Frequency**: On-demand (during cleansing)
- **Pattern**: Retry logic with fallback to manual review

### Internal Integrations

#### Celery + Redis

- **Purpose**: Asynchronous task processing
- **Tasks**: Cleansing, ingestion, exports, scheduled jobs
- **Monitoring**: Flower (future)

---

## Scalability Considerations

### Horizontal Scaling

- **App Service**: Auto-scaling based on CPU/memory
- **Celery Workers**: Add more container instances
- **Database**: Add read replicas for analytics

### Vertical Scaling

- **App Service**: Upgrade to higher tier (more CPU/memory)
- **Database**: Increase PostgreSQL tier
- **Redis**: Upgrade to Premium tier

### Performance Optimization

- **Database**: Indexes, query optimization, caching
- **Frontend**: Code splitting, lazy loading, CDN
- **Backend**: API caching, pagination, async I/O

---

## Monitoring and Observability

### Logging

- **Application logs**: Structured JSON via Application Insights
- **Infrastructure logs**: Azure platform logs
- **Retention**: 90 days

### Metrics

- **Application**: Request count, error rates, active users
- **Infrastructure**: CPU, memory, database connections
- **Custom**: Jobs processed, AI API calls, rule success rate

### Alerting

- **Critical**: Application down, database errors, queue backing up
- **Warning**: High resource usage, slow responses
- **Channels**: Email, Microsoft Teams (future)

### Health Checks

- `/health/` - Basic health
- `/health/db/` - Database connectivity
- `/health/redis/` - Redis connectivity
- `/health/celery/` - Worker status

---

## Technology Stack Summary

### Backend
- Django 5.0+, Django REST Framework
- PostgreSQL 15+, Redis 7+
- Celery 5.3+, Azure OpenAI
- Snowflake connector, pytest

### Frontend
- React 19, Vite 7+
- React Router 7+, Axios
- Lucide React, Vitest

### Infrastructure
- Azure App Service, Azure PostgreSQL
- Azure Redis Cache, Azure Blob Storage
- Application Insights, Azure Key Vault
- GitHub Actions (CI/CD)

---

## Future Considerations

- **WebSocket Integration**: Real-time updates
- **Read Replicas**: Scale database reads
- **CDN**: Global static asset serving
- **Elasticsearch**: Full-text search
- **GraphQL**: Alternative to REST
- **Microservices**: Split monolith for scaling
- **Multi-region**: Deploy to multiple Azure regions

---

**Document Version**: 1.0  
**Last Updated**: 2026-02-09  
**Maintained By**: Development Team
