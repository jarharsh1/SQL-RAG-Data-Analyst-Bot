"""Request-scoped telemetry. Never record prompt or result content here."""
from contextvars import ContextVar
from src.utils.monitoring import CALLS, TOKENS

trace_context = ContextVar("query_trace", default=None)


def record_llm_call():
    CALLS.inc()
    trace = trace_context.get()
    if trace is not None:
        trace["llm_calls"] += 1


def record_usage(response):
    trace = trace_context.get()
    if trace is None:
        return
    meta = getattr(response, "response_metadata", {}) or {}
    usage = getattr(response, "usage_metadata", None) or meta.get("token_usage") or meta.get("usage") or {}
    for key, alternate in (("prompt_tokens", "input_tokens"), ("completion_tokens", "output_tokens")):
        value = usage.get(key, usage.get(alternate))
        if isinstance(value, int) and value >= 0:
            trace[key] = (trace[key] or 0) + value
            TOKENS.labels(kind=key).inc(value)
