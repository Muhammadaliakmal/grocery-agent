"""Project settings (TECH-REQUIREMENTS S4).

Everything comes from the environment (.env). This module is the ONLY place
allowed to create a chat model (get_model arrives with Feature 2); the rest
of the code always receives its model from outside, so tests can pass a fake.
"""
import os

from dotenv import load_dotenv

# Read .env into the environment once, at import.
# load_dotenv never overwrites variables already set, so tests can monkeypatch.
load_dotenv()


def store_today() -> str:
    """Return the store's date as text, like "2026-12-21" (STORE_TODAY setting).

    The project fixes today at 21 December 2026 (CLIENT-BRIEF); the real
    system date is never used in business logic (R11 refund day counting).

    Raises:
        RuntimeError: if STORE_TODAY is missing or empty — better a clear
            stop than a wrong refund decision later.
    """
    today = os.getenv("STORE_TODAY", "").strip()
    if not today:
        raise RuntimeError(
            "STORE_TODAY is missing. Copy .env.example to .env and set "
            "STORE_TODAY=2026-12-21."
        )
    return today
