from types import SimpleNamespace
from src.utils.telemetry import trace_context, record_llm_call, record_usage


def test_usage_and_context_reset():
    state = {"llm_calls": 0, "prompt_tokens": None, "completion_tokens": None}
    token = trace_context.set(state)
    try:
        record_llm_call()
        record_usage(SimpleNamespace(response_metadata={"token_usage": {"prompt_tokens": 12, "completion_tokens": 4}}))
        assert state == {"llm_calls": 1, "prompt_tokens": 12, "completion_tokens": 4}
    finally:
        trace_context.reset(token)
    assert trace_context.get() is None


def test_missing_usage_remains_unknown():
    state = {"llm_calls": 0, "prompt_tokens": None, "completion_tokens": None}
    token = trace_context.set(state)
    try:
        record_usage(SimpleNamespace(response_metadata={}))
        assert state["prompt_tokens"] is None
        assert state["completion_tokens"] is None
    finally:
        trace_context.reset(token)
