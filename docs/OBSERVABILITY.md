# Observability and evaluation

The UI reports measurements from the current browser session and query response. Server latency excludes HTTP transit; database time is separate. LLM calls count application-level generation attempts, not provider-internal retries or embedding requests. Token counts are nullable when the provider does not report usage.

Run the local stack with synthetic data before evaluating:

    docker compose up --build -d
    docker compose exec backend python scripts/init_knowledge_base.py
    python scripts/evaluate.py data/evals/demo.jsonl

The two seed cases are smoke tests for the initialized PostgreSQL sample, not a representative accuracy benchmark. Add reviewed cases for joins, time windows, aggregation, empty results and refusal behavior. Compare execution results rather than matching SQL text. Source recall is available when expected source identifiers are supplied. Faithfulness and semantic answer quality require separately labeled cases or a calibrated judge; they are not inferred from retrieval similarity.

For tuning, hold the dataset, model, prompt and cases fixed. Record warm/cold runs separately and compare latency, correctness and token usage. Use enough requests for meaningful tail latency. Do not optimize latency at the expense of accuracy.

## Local monitoring stack

Set GRAFANA_ADMIN_PASSWORD in your local .env (never commit it), then run:

    docker compose -f docker-compose.yml -f compose.observability.yml up --build -d

Grafana: http://localhost:3001 (admin and your configured password).
Jaeger: http://localhost:16686 (service sql-rag-analyst).
Prometheus: http://localhost:9090.
Chat: http://localhost:3000.

The Grafana dashboard is provisioned automatically. Select a query trace ID in the chatbot and search for that ID in Jaeger. Prometheus scrapes the backend directly. The collector sends traces to Jaeger only. The stack is local-only; no external trace provider is required. Metrics have seven-day retention; Jaeger uses ephemeral storage.

LangSmith is not enabled by default. Before opting into any external tracing, use synthetic data, review retention and redaction policies, and never export patient data, SQL literals, prompts, results or credentials. Automatic LangChain payload tracing is not part of this local stack.

CI checks the frontend build and selected backend unit tests without API credentials. It is not an end-to-end integration test.


The application has no authentication. Keep the demo on loopback; external deployment requires authentication, authorization, restricted database roles and an approved hosting environment.
