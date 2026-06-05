# ETL Pipeline API

A schema-driven data ingestion and transformation REST API — upload CSV, JSON, or TSV files, validate against a defined schema, apply transformation rules, and store clean records with full job tracking. Built with Python 3.12, FastAPI, async SQLAlchemy 2.0, PostgreSQL, and Docker.

## Business Problem

Enterprise systems receive bulk data files from partners, field devices, or legacy systems on a regular basis. This service provides a configurable, schema-enforced ETL (Extract, Transform, Load) pipeline where each pipeline definition describes the expected data shape and transformation rules — without writing custom code per data source.

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                   FastAPI REST Layer                      │
│          /pipelines    /jobs/{pipeline}/run              │
├──────────────────────────────────────────────────────────┤
│                   ETL Service Layer                       │
│   Parse → Validate → Transform → Persist → Job Report   │
├──────────────────────────────────────────────────────────┤
│            Repository Layer (async SQLAlchemy)           │
├──────────────────────────────────────────────────────────┤
│              PostgreSQL 16 + Alembic Migrations          │
└──────────────────────────────────────────────────────────┘
```

## Tech Stack

- **Python 3.12** + **FastAPI**
- **SQLAlchemy 2.0** async
- **Pandas** for CSV/JSON/TSV parsing and transformation
- **asyncpg** driver for PostgreSQL
- **Alembic** for schema migrations
- **Pydantic v2** for validation
- **Docker** & **Docker Compose**

## Features

- Define reusable pipelines with JSON schema and transformation rules
- Supported input formats: **CSV**, **JSON**, **TSV**
- Schema-driven validation: column presence, type casting (int/float/str/bool), null checks
- Transformation rules: rename columns, drop columns, filter nulls
- Per-row validation error tracking with column name, error type, raw value
- Job lifecycle: PENDING → RUNNING → COMPLETED/FAILED
- Job summary: success rate %, duration, row counts
- Pipeline statistics: aggregate across all runs
- File size limit enforcement (default 50MB)

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/pipelines` | Define new ETL pipeline |
| GET | `/api/v1/pipelines` | List active pipelines |
| GET | `/api/v1/pipelines/{id}/stats` | Pipeline aggregate stats |
| POST | `/api/v1/jobs/{pipeline_id}/run` | Upload file and run pipeline |
| GET | `/api/v1/jobs/{job_id}` | Get job details |
| GET | `/api/v1/jobs/{job_id}/summary` | Job success rate + metrics |
| GET | `/api/v1/jobs/{job_id}/errors` | All validation errors |
| GET | `/api/v1/jobs/{job_id}/records` | Successfully processed records |

## Pipeline Schema Example

```json
{
  "name": "Device Telemetry Ingest",
  "source_format": "CSV",
  "schema_definition": {
    "device_id": "str",
    "latency_ms": "float",
    "cpu_pct": "float",
    "active": "bool"
  },
  "transformation_rules": {
    "rename": { "device_id": "node_id" },
    "drop_columns": ["internal_flag"],
    "filter_nulls": ["node_id", "latency_ms"]
  }
}
```

## Running Locally

```bash
docker-compose up --build
# Docs: http://localhost:8002/docs
```

## Design Patterns

- **Pipeline Pattern** — each pipeline is a reusable, configurable processing unit
- **Strategy Pattern** — type casters (`int`, `float`, `str`, `bool`) as a callable map
- **Template Method Pattern** — ETL flow: parse → validate → transform → persist
- **Repository Pattern** — SQLAlchemy async session abstraction per entity
- **Dependency Injection** — FastAPI `Depends()` for DB sessions
