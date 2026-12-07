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

The backend uses Python, FastAPI, LangGraph, ChromaDB and SQLGlot. The repository includes a React frontend, CLI, sample data and Docker configuration.

## Local setup

```bash
git clone --branch main https://github.com/jarharsh1/SQL-RAG-Data-Analyst-Bot.git
cd SQL-RAG-Data-Analyst-Bot
cp .env.example .env
# Configure the LLM key and database settings in .env
docker compose up -d
docker compose exec backend python scripts/init_knowledge_base.py
```

The configured local endpoints are the web UI at http://localhost:3000 and API documentation at http://localhost:8000/docs.

For CSV-based experimentation see [CSV mode](CSV_MODE.md).

## Code map

| Path | Responsibility |
|---|---|
| src/agent/ | Workflow orchestration |
| src/core/rag.py | Business context retrieval |
| src/core/sql_generator.py | SQL generation |
| src/core/sql_validator.py | Statement and access checks |
| src/core/sql_executor.py | Database execution |
| src/main.py | HTTP API |
| tests/ | Test cases |

## Safety and limitations

- The validator checks single SELECT statements, table allowlists, explicit column references and row limits. PostgreSQL execution uses a read-only transaction and a statement timeout. These controls are not a substitute for database-level permissions and restricted views. The validator is not a complete SQL sandbox; other SQL dialects and CSV execution require separate verification.

- The API is intended for local development. Authentication and authorization are not implemented; audit logs are local-only. Do not expose the service publicly or connect it to sensitive production data without additional controls.

- Deployments must use a database role granted only SELECT on the approved tables.

## Tests

```bash
python -m pip install -r requirements.txt
python -m pytest tests/unit/test_sql_validator.py -v
```

Regression tests cover blocked tables and columns, wildcard projections, multiple statements and row limits. Passing status and end-to-end deployment have not been verified for the current revision.

## Status

Development prototype. Remaining work includes reproducible integration tests, SQL dialect coverage, authenticated API access, dependency review and measured retrieval/SQL accuracy. Deployment configuration is provided, not evidence of a live production service.
