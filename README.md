# Autonomous Lead Discovery
![Postgres](https://img.shields.io/badge/postgres-%23316192.svg?style=for-the-badge&logo=postgresql&logoColor=white)
![LangChain](https://img.shields.io/badge/langchain-%231C3C3C.svg?style=for-the-badge&logo=langchain&logoColor=white)
![uv](https://img.shields.io/badge/uv-%23DE5FE9.svg?style=for-the-badge&logo=uv&logoColor=white)
![Python](https://img.shields.io/badge/python-%233670A0.svg?style=for-the-badge&logo=python&logoColor=ffdd54)
![SQLAlchemy](https://img.shields.io/badge/sqlalchemy-%23D71F00.svg?style=for-the-badge&logo=sqlalchemy&logoColor=white)
![Pydantic](https://img.shields.io/badge/pydantic-%23E92063.svg?style=for-the-badge&logo=pydantic&logoColor=white)
	
An automated lead discovery pipeline that finds accommodation businesses in Bansko, Bulgaria, analyzes their public websites, and identifies potential digitalization opportunities.

The project explores how public business data, website extraction, deterministic qualification, and LLM-assisted analysis can be combined into an autonomous workflow.

## Overview

The pipeline performs four main stages:

1. **Business discovery** — finds hotels, guest houses, hostels, and motels using OpenStreetMap.
2. **Website extraction** — collects publicly available website content, links, contact details, and booking-related signals.
3. **Lead qualification** — evaluates businesses using deterministic rules and supporting evidence.
4. **AI analysis** — uses an LLM to interpret ambiguous website information and produce structured assessments.

Results are stored in PostgreSQL and can be inspected through a REST API or exported as CSV.

## Architecture

```mermaid
flowchart TD
    A["Pipeline Orchestrator"] --> B["Business Discovery"]
    B --> C["OpenStreetMap APIs"]
    C --> D["Normalization & Persistence"]

    D --> E["Website Extraction"]
    E --> F["HTTPX + BeautifulSoup"]
    F --> G["Website Evidence"]

    G --> H["Deterministic Qualification"]
    H --> I["AI Analysis"]
    I --> J["Groq LLM"]
    J --> K["Structured Output Validation"]

    K --> L[("PostgreSQL")]
    D --> L
    G --> L
    H --> L

    L --> M["FastAPI"]
    M --> N["Business Inspection"]
    M --> O["CSV Export"]
```

## Technology Stack

- **Python 3.12**
- **FastAPI** — REST API
- **SQLAlchemy** — database access
- **PostgreSQL** — persistent storage
- **Alembic** — database migrations
- **HTTPX + BeautifulSoup** — website extraction
- **Pydantic** — data validation and structured AI output
- **LangChain + Groq** — LLM integration
- **uv** — dependency management

## Getting Started

### Requirements

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- PostgreSQL
- A Groq API key

### 1. Clone the repository

```bash
git clone https://github.com/allllpina/pcs-automation.git
cd pcs-automation
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```dotenv
POSTGRES_USER=your_user
POSTGRES_PASSWORD=your_password
POSTGRES_DB=your_database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b

SQL_ECHO=false
```

### 3. Install dependencies

```bash
uv sync
```

### 4. Apply database migrations

```bash
uv run alembic upgrade head
```

### 5. Run the pipeline

```bash
uv run python -m scripts.run_pipeline
```

The pipeline executes discovery, website extraction, qualification, and AI analysis sequentially.

An execution summary is printed after completion, including stage statuses, processing statistics, and execution duration.

## API

Start the API server:

```bash
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### Available endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks API and database connectivity |
| GET | `/businesses` | Lists businesses with their latest qualification and AI analysis |
| GET | `/businesses/export.csv` | Exports business records and analysis results |
| POST | `/pipeline/run` | Triggers a complete pipeline execution |

The business listing supports `limit` and `offset` pagination parameters.

Example:

```bash
curl http://127.0.0.1:8000/businesses
```

Download the CSV export:

```bash
curl -OJ http://127.0.0.1:8000/businesses/export.csv
```

## Lead Qualification

The deterministic qualification stage evaluates business category, website availability, contact information, and booking-related signals.

Current statuses:

- `potential` — a target-category business with a successful website scan and enough information for heuristic assessment.
- `not_qualified` — the discovered business category is outside the target categories.
- `insufficient_information` — available data is insufficient for a meaningful assessment.

The heuristic score is a lead-priority indicator, **not a probability of conversion**.

The AI analysis provides additional context, including:

- Business fit assessment
- Booking functionality assessment
- Potential digitalization gaps
- Supporting evidence references
- Confidence and uncertainty reasons

AI output is validated before being persisted.

## Reliability and Incremental Processing

The pipeline includes several mechanisms to avoid unnecessary repeated work:

- Duplicate OSM records are skipped during persistence.
- Successful website scans are reused when the website URL has not changed.
- Failed website scans are retried on subsequent runs.
- Changed website URLs trigger a new scan.
- Existing completed AI analyses are skipped for the same scan, provider, and model.
- Individual stage failures are recorded in the execution summary, while subsequent stages are still attempted.

## Current Limitations

This is an MVP, with a deliberately limited scope.

- Discovery currently targets Bansko, Bulgaria.
- Website extraction uses HTTP requests and does not execute JavaScript.
- External booking providers are not crawled.
- Booking detection is heuristic and may miss booking functionality implemented through scripts or third-party widgets.
- Not detecting a booking signal does not prove that online booking is unavailable.
- AI assessments depend on the quality and completeness of extracted website evidence.
- The API currently has no authentication.
- Pipeline execution is sequential and does not use a distributed task queue.

The project collects publicly available business information. It does not submit forms, contact businesses, or perform automated outreach.

## Running Tests

```bash
uv run pytest -q
```

The automated tests use mocked external services and database sessions, so they do not require live website requests or Groq API calls.

## Project Structure

```text
app/
├── core/           # Configuration and logging
├── db/             # Database setup and ORM models
├── models/          # Pydantic schemas
├── repositories/    # Database operations
├── services/        # Discovery, extraction, qualification, AI, orchestration
└── main.py          # FastAPI application

migrations/          # Alembic migrations
scripts/             # Pipeline CLI and cron management
tests/               # Automated tests
```

---

**Autonomous Lead Discovery** — an exploration of automated business discovery, evidence-based qualification, and AI-assisted analysis.
