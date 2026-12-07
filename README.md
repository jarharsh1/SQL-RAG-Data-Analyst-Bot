![cover](docs/cover.png)

# SQL-RAG Data Analyst Bot

A natural-language interface for querying structured business data. The project combines retrieval of metric definitions and schema documentation with LLM-generated SQL, so analysts can inspect the query behind an answer.

## Code map

| Area | Purpose |
| --- | --- |
| `src/` | FastAPI app, retrieval, SQL validation, LangGraph workflow |
| `frontend/` | React UI for questions, results and audit logs |
| `scripts/` | Database initialisation and knowledge-base ingestion |
| `tests/` | Unit tests and regression coverage |
| `docs/` | Runbook, evaluation and telemetry notes |

## Local setup

```bash
git clone --branch main https://github.com/jarharsh1/SQL-RAG-Data-Analyst-Bot.git
cd SQL-RAG-Data-Analyst-Bot
cp .env.example .env
# Configure the LLM key, database URL and read-only database credentials
docker compose up -d
# In a separate terminal, initialise the knowledge base:
docker compose exec backend python scripts/init_knowledge_base.py
```

The configured local endpoints are the web UI at http://localhost:3000 and API documentation at http://localhost:8000/docs. For CSV-based experimentation see [CSV mode](CSV_MODE.md).

## Safety and limitations

- LLM-generated SQL is validated before execution. Only `SELECT` statements are allowed, and a curated allowlist limits the tables and columns that can be queried.
- Read-only database credentials are used; the app never creates, updates or deletes records.
- The current knowledge base is seeded from a small set of sample CSV files, so it does not cover every metric or data source.

## Tests

```bash
pip install -r requirements.txt
python -m pytest tests/unit/test_sql_validator.py tests/unit/test_telemetry.py tests/unit/test_monitoring.py -v
```

Regression tests cover blocked tables and columns, wildcard projections, multiple statements and row limits. Passing status and end-to-end deployment have not been verified for the current revision.

## Status

Development prototype. Remaining work includes validating the end-to-end flow in a real deployment, adding broader test coverage and improving error handling for malformed queries.
