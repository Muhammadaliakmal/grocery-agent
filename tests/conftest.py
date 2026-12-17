"""Shared test fixtures.

Tests never need a local `.env` (TECH-REQUIREMENTS S7 / AGENTS.md section 9):
the store date is pinned for every test, so results are identical on any
machine and in CI — no dependency on real files or the real clock.
"""
import pytest


@pytest.fixture(autouse=True)
def fixed_store_today(monkeypatch):
    """Pin STORE_TODAY to the project's fixed date (CLIENT-BRIEF: 21 Dec 2026)."""
    monkeypatch.setenv("STORE_TODAY", "2026-12-21")
