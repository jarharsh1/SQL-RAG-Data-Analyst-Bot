![cover](docs/cover.png)

# SQL-RAG Data Analyst Bot

A natural-language interface for querying structured business data. The project combines retrieval of metric definitions and schema documentation with LLM-generated SQL, so analysts can inspect the query behind an answer.

## Workflow

```mermaid
flowchart LR
    Q[Question] --> R[Retrieve business context]
    R --> G[Generate SQL]
    G --> V{Validate SQL}
    V -->|Accepted| E[Execute query]
    V -->|Rejected| X[Reject or revise]
    E --> S[Summarize results]
```

The backend uses Python, FastAPI, LangGraph, ChromaDB and SQLGlot. The repository includes a React frontend and Docker Compose services for local development.

## Local setup

```bash
git clone --branch main https://github.com/jarharsh1/SQL-RAG-Data-Analyst-Bot.git
cd SQL-RAG-Data-Analyst-Bot
cp .env.example .env
# Fill in LLM credentials and database settings before running the app
docker compose up --build
```

For local development without Docker, see `docs/runbook.md`.

## Verification

The backend runs safety-focused checks:

```bash
python -m pytest tests/unit/test_sql_validator.py tests/unit/test_telemetry.py tests/unit/test_monitoring.py -v
```

Regression tests cover blocked tables and columns, wildcard projections, multiple statements and row limits. Passing status and end-to-end deployment have not been verified for the current revision.

## Docs

- `docs/runbook.md`: local development, operations and troubleshooting.
- `docs/eval.md`: offline evaluation and performance tuning.
- `docs/telemetry.md`: tracing, metrics and audit logging.

## Security and privacy

Queries run read-only. SQL validation rejects unsafe statements, and the app never sends record-level values or secrets to model providers.
