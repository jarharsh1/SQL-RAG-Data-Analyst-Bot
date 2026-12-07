# Observability and evaluation

The UI reports measurements from the current browser session and query response. Server latency excludes HTTP transit; database time is separate. LLM calls count application-level generation attempts, not provider-internal retries or embedding requests. Token counts are nullable when the provider does not report usage.

Run the local stack with synthetic data before evaluating:

    docker compose up --build -d
    docker compose exec backend python scripts/init_knowledge_base.py
    python scripts/evaluate.py data/evals/demo.jsonl

The two seed cases are smoke tests for the initialized PostgreSQL sample, not a representative accuracy benchmark. Add reviewed cases for joins, time windows, aggregation, empty results and refusal behavior. Compare execution results rather than matching SQL text. Source recall is available when expected source identifiers are supplied. Faithfulness and semantic answer quality require separately labeled cases or a calibrated judge; they are not inferred from retrieval similarity.

For tuning, hold the dataset, model, prompt and cases fixed. Record warm/cold runs separately and compare latency, correctness and token usage. Use enough requests for meaningful tail latency. Do not optimize latency at the expense of accuracy.

Next: configure a private OpenTelemetry collector and export spans/metrics using OTLP; optionally enable LangSmith only for synthetic data after checking its data retention and payload tracing configuration. Never export patient data, SQL literals, prompts, result rows or credentials to external telemetry by default.

The application has no authentication. Keep the demo on loopback; external deployment requires authentication, authorization, restricted database roles and an approved hosting environment.
