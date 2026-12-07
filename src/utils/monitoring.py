"""Local-first operational telemetry; no question, SQL, rows or user identifiers."""
import os
from contextlib import contextmanager
from time import perf_counter

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from prometheus_client import Counter, Histogram

REQUESTS = Counter("analyst_queries_total", "Completed query attempts", ["outcome"])
LATENCY = Histogram("analyst_query_duration_seconds", "Agent invocation duration", buckets=(.1,.25,.5,1,2,3,5,10,20,30,60,120))
STAGES = Histogram("analyst_stage_duration_seconds", "Workflow stage duration", ["stage"], buckets=(.001,.01,.05,.1,.25,.5,1,2,5,10,30,60))
CALLS = Counter("analyst_llm_calls_total", "Application-level model invocation attempts")
TOKENS = Counter("analyst_llm_tokens_total", "Provider-reported tokens", ["kind"])

_provider = None


def configure_tracing():
    global _provider
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
    if not endpoint or _provider is not None:
        return
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    _provider = TracerProvider(resource=Resource.create({"service.name": "sql-rag-analyst"}))
    _provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))
    trace.set_tracer_provider(_provider)


def shutdown_tracing():
    if _provider is not None:
        _provider.shutdown()


@contextmanager
def operation(name):
    # Explicit spans only: disable automatic exception recording, which may expose data.
    with trace.get_tracer(__name__).start_as_current_span(name, record_exception=False, set_status_on_exception=False) as span:
        try:
            yield span
        except Exception:
            span.set_status(Status(StatusCode.ERROR))
            raise


def observe_query(start, outcome):
    REQUESTS.labels(outcome=outcome).inc()
    LATENCY.observe(perf_counter() - start)
