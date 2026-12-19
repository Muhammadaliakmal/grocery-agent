"""Setup tests (TECH-REQUIREMENTS S7): data files load and settings come from the environment.

These tests never touch the network and never need a real API key.
"""
import json
from pathlib import Path

import pytest

# Project root: one level above tests/ (works no matter where pytest is started from)
ROOT = Path(__file__).resolve().parent.parent


def test_setup_data_loads_25_orders_20_products():
    """S7: the given data files load and hold exactly 25 orders and 20 products."""
    orders = json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))
    products = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))

    assert len(orders) == 25
    assert len(products) == 20
    # Every order must have the fields the store returns (R2)
    for order in orders:
        assert "order_id" in order and "items" in order and "status" in order


def test_setup_settings_come_from_env(monkeypatch):
    """S7: settings are read from the environment, never hardcoded (R29)."""
    from copilot.config import store_today

    # Simulate a different machine's .env value
    monkeypatch.setenv("STORE_TODAY", "2026-01-02")
    assert store_today() == "2026-01-02"


def test_setup_missing_store_today_fails_clearly(monkeypatch):
    """S7: a missing STORE_TODAY is a clear error naming the setting —
    never a guessed date that could decide a refund wrongly (R11, R29)."""
    from copilot.config import store_today

    monkeypatch.delenv("STORE_TODAY", raising=False)
    with pytest.raises(RuntimeError, match="STORE_TODAY"):
        store_today()


def test_setup_fake_model_calls_one_tool_in_agent():
    """S6/S7: the fake model scripts a tool call, `create_agent` runs the tool,
    the result comes back to the model and the final reply is returned — all
    offline, with no key and no network."""
    from langchain.agents import create_agent
    from langchain_core.tools import tool

    from tests.fakes import FakeChatModel, text, tool_call

    @tool
    def double(number: int) -> str:
        """Return twice the number."""
        return str(number * 2)

    model = FakeChatModel([
        tool_call("double", {"number": 21}),
        text("The answer is 42."),
    ])
    agent = create_agent(model, tools=[double])
    result = agent.invoke({"messages": [{"role": "user", "content": "Double 21"}]})

    # The tool really ran and its result went back to the model.
    tool_messages = [m for m in result["messages"] if m.type == "tool"]
    assert tool_messages and tool_messages[0].content == "42"
    assert result["messages"][-1].content == "The answer is 42."
    # The fake recorded both model calls and accepted the bound tool list.
    assert len(model.seen) == 2
    assert model.bound_tools == ["double"]


def _set_model_env(monkeypatch, **overrides):
    """Set a valid offline settings environment for get_model() tests."""
    values = {
        "GOOGLE_API_KEY": "test-dummy-key",
        "MODEL": "google_genai:gemini-3.1-flash-lite",
        "REQUESTS_PER_MINUTE": "6",
    }
    values.update(overrides)
    for name, value in values.items():
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)


def test_S4_model_built_from_settings(monkeypatch):
    """S4/R29: the model comes from MODEL and the key from GOOGLE_API_KEY, with
    retries, a rate limiter sized from REQUESTS_PER_MINUTE, and NO temperature
    set (Google advises Gemini 3's default). Construction is offline."""
    from langchain_core.language_models import BaseChatModel
    from langchain_core.rate_limiters import InMemoryRateLimiter

    from copilot.config import get_model

    _set_model_env(monkeypatch)
    model = get_model()

    assert isinstance(model, BaseChatModel)
    assert model.model == "gemini-3.1-flash-lite"   # from MODEL, after the provider prefix
    assert model.max_retries >= 1                    # a few retries (S4)
    assert isinstance(model.rate_limiter, InMemoryRateLimiter)
    assert model.temperature is None                 # S4: do not set temperature

    # REQUESTS_PER_MINUTE missing falls back to 6.
    _set_model_env(monkeypatch, REQUESTS_PER_MINUTE=None)
    assert get_model().rate_limiter is not None


def test_S4_missing_key_or_model_stops_clearly(monkeypatch):
    """S4/R29: a missing key, a missing model name or a bad
    REQUESTS_PER_MINUTE stops with a clear error naming the setting."""
    from copilot.config import get_model

    _set_model_env(monkeypatch, GOOGLE_API_KEY=None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GOOGLE_API_KEY"):
        get_model()

    _set_model_env(monkeypatch, MODEL=None)
    with pytest.raises(RuntimeError, match="MODEL"):
        get_model()

    _set_model_env(monkeypatch, REQUESTS_PER_MINUTE="lots")
    with pytest.raises(RuntimeError, match="REQUESTS_PER_MINUTE"):
        get_model()

    _set_model_env(monkeypatch, REQUESTS_PER_MINUTE="0")
    with pytest.raises(RuntimeError, match="REQUESTS_PER_MINUTE"):
        get_model()


def test_S4_config_module_runs_real_check(monkeypatch, capsys):
    """S5: `python -m copilot.config` calls the model once and prints the
    reply; with a missing setting it prints the clear error and exits
    non-zero instead of a traceback."""
    import runpy

    # Never read the local .env here: it may hold a real key, and tests must
    # never call the real model (AGENTS.md section 9).
    monkeypatch.setattr("dotenv.load_dotenv", lambda *args, **kwargs: False)
    _set_model_env(monkeypatch, GOOGLE_API_KEY="")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with pytest.raises(SystemExit) as stopped:
        runpy.run_module("copilot.config", run_name="__main__")
    assert stopped.value.code != 0
    captured = capsys.readouterr()
    assert "GOOGLE_API_KEY" in (captured.out + captured.err)
    assert "Traceback" not in (captured.out + captured.err)


def test_S5_reply_text_joins_content_blocks():
    """S5: the config check prints readable text even when Gemini returns blocks."""
    from copilot.config import _reply_text

    assert _reply_text("Hello") == "Hello"
    blocks = [{"type": "text", "text": "Hello"}, {"type": "text", "text": "team"}]
    assert _reply_text(blocks) == "Hello team"
