# Analytics App

## Purpose

The **analytics** app provides data analysis and reporting capabilities for the Corporate Job Cleanser application. It generates statistics and insights on data quality, cleansing effectiveness, and operational metrics.

## Features

- **Data Quality Metrics**: Track data completeness and quality indicators
- **Cleansing Statistics**: Analyze rule application success rates and patterns
- **Performance Analytics**: Monitor cleansing run performance and efficiency
- **Client-specific Reports**: Generate reports scoped to individual clients

## Key Components

### Views (`views.py`)

- Analytics API endpoints for retrieving statistics
- Report generation endpoints
- Dashboard metrics endpoints

### URLs (`urls.py`)

API routes for analytics endpoints.

## API Endpoints

- Analytics data retrieval
- Report generation
- Statistical summaries

## Usage

The analytics app is consumed by the frontend dashboard and reporting pages. It provides read-only endpoints for data visualization.

## Dependencies

- **clients**: References `CorporateClient` for client-scoped analytics
- **cleanser**: Analyzes `CleanseRun` data
- **jobs**: Analyzes `Job` and `ConciergeItem` data
- **rules**: Analyzes rule application statistics

## Testing

Tests are located in `analytics/tests/`. Run with:

```bash
pytest analytics/tests/
```
