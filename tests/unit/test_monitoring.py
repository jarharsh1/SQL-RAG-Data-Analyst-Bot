from prometheus_client import generate_latest
from src.utils.monitoring import observe_query, operation
from time import perf_counter


def test_metrics_exposed():
    observe_query(perf_counter(), "success")
    payload = generate_latest().decode()
    assert 'analyst_queries_total{outcome="success"}' in payload
    assert "analyst_query_duration_seconds_bucket" in payload


def test_span_without_exporter():
    with operation("test"):
        pass
