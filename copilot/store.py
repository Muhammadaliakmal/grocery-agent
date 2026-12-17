"""Store tools: orders, products, refunds and tickets (CLIENT-BRIEF Feature 1, R1-R18).

Plain Python, no AI. Every business rule lives here in code, never only in a
prompt (R14, G10): the model's instructions are never trusted with money.
Each store instance keeps its own tickets and refunds — no globals (R18).
"""
import re

# R1: an order ID is "QB-" + exactly 4 digits. The customer's text is cleaned
# first (case, spaces, "#" prefixes), then matched against this shape, so
# "QB-100" (3 digits) and "QB-10011" (5 digits) stay rejected.
_ORDER_ID_RE = re.compile(r"^qb-?(\d{4})$")


def normalize_order_id(text: str) -> str | None:
    """Turn a customer-typed order ID into the canonical `QB-1001` form (R1).

    Accepts the casual forms real customers use: `qb1001`, `QB 1001`,
    `#qb-1001`, `##QB-1001`, extra spaces, any capitals.

    Args:
        text: any text the customer typed.

    Returns:
        `"QB-1001"` (QB, dash, 4 digits) or `None` when the text is not an
        order ID — `None` means "not found", never a guess.
    """
    if not isinstance(text, str):
        return None
    # Clean: trim, drop chat-style "#" prefixes, remove spaces, ignore case.
    cleaned = text.strip().lstrip("#").strip().replace(" ", "").lower()
    match = _ORDER_ID_RE.match(cleaned)
    if match is None:
        return None
    # Rebuild in the canonical form instead of trusting the user's dashes.
    return f"QB-{match.group(1)}"
