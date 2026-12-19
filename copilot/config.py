"""Project settings (TECH-REQUIREMENTS S4-S5).

Everything comes from the environment (.env). This module is the ONLY place
allowed to create a chat model; every other module receives its model from
outside, so tests can pass the fake one (R29, contract section 4).
"""
import os

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage
from langchain_core.rate_limiters import InMemoryRateLimiter

# Read .env into the environment once, at import.
# load_dotenv never overwrites variables already set, so tests can monkeypatch.
load_dotenv()

# S4: a few retries for short network hiccups. The temperature is never set:
# Google advises keeping Gemini 3 models at their default (1.0).
_MAX_RETRIES = 3
# S4: REQUESTS_PER_MINUTE falls back to 6 when missing or blank.
_DEFAULT_REQUESTS_PER_MINUTE = "6"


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
            "STORE_TODAY is missing. Add STORE_TODAY=2026-12-21 to your .env file."
        )
    return today


def _requests_per_minute() -> float:
    """Read REQUESTS_PER_MINUTE and turn it into requests per second (S4).

    Missing or blank falls back to 6. Anything that
    is not a positive whole number stops with a clear error naming the
    setting, so a typo never silently hammers the free-tier limit.
    """
    raw = os.getenv("REQUESTS_PER_MINUTE", "").strip() or _DEFAULT_REQUESTS_PER_MINUTE
    try:
        rpm = int(raw)
    except ValueError:
        rpm = 0
    if rpm <= 0:
        raise RuntimeError(
            f"REQUESTS_PER_MINUTE must be a positive whole number (got {raw!r})."
        )
    return rpm / 60.0


def get_model():
    """Create the chat model named in MODEL, with retries and a rate limiter (S4, R29).

    Reads three settings from the environment (never hardcoded, R29):
    `GOOGLE_API_KEY`, `MODEL` (like `google_genai:gemini-3.1-flash-lite`) and
    `REQUESTS_PER_MINUTE`. No temperature is passed on purpose: Google advises
    keeping Gemini 3 models at their default (S4).

    Returns:
        A ready LangChain chat model; constructing it makes no network call.

    Raises:
        RuntimeError: when the key or the model name is missing, or the rate
            setting is not a positive whole number — always naming the setting.
    """
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "GOOGLE_API_KEY is missing. Add your free key from Google AI Studio "
            "to your .env file."
        )
    model_name = os.getenv("MODEL", "").strip()
    if not model_name:
        raise RuntimeError(
            "MODEL is missing. Add MODEL=google_genai:gemini-3.1-flash-lite "
            "to your .env file."
        )
    # S4: keep under the free-tier limit — one shared bucket, no bursts.
    limiter = InMemoryRateLimiter(
        requests_per_second=_requests_per_minute(),
        check_every_n_seconds=0.1,
        max_bucket_size=1,
    )
    # S4: no temperature argument here on purpose (Gemini 3 default is advised).
    return init_chat_model(
        model_name,
        api_key=api_key,
        max_retries=_MAX_RETRIES,
        rate_limiter=limiter,
    )


def _reply_text(content: object) -> str:
    """Return the readable text of a model reply, joining content blocks (S5)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            block if isinstance(block, str) else block.get("text", "")
            for block in content
            if isinstance(block, str) or isinstance(block, dict)
        ]
        return " ".join(str(part) for part in parts if part)
    return str(content)


def _check_model() -> None:
    """S5: make one real call to the model and print its reply."""
    model = get_model()
    reply = model.invoke([
        HumanMessage(content="Reply with a short hello to the QuickBasket support team.")
    ])
    print(_reply_text(reply.content))


if __name__ == "__main__":
    try:
        _check_model()
    except RuntimeError as exc:
        print(f"Configuration error: {exc}")
        raise SystemExit(1)
