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
