"""Store tools: orders, products, refunds and tickets (CLIENT-BRIEF Feature 1, R1-R18).

Plain Python, no AI. Every business rule lives here in code, never only in a
prompt (R14, G10): the model's instructions are never trusted with money.
Each store instance keeps its own tickets and refunds — no globals (R18).
"""
import json
import re
from pathlib import Path

from copilot.config import store_today
from copilot.safety import mask_pii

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


def _load_json(path: Path) -> list:
    """Read a data file, with a clear error naming the file (never a bare crash)."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise FileNotFoundError(f"Data file not found: {path}") from None
    except json.JSONDecodeError as exc:
        raise ValueError(f"Data file is not valid JSON: {path} ({exc})") from None


def _mask_phone(phone: str) -> str:
    """R3: show only the first 4 and last 2 digits, e.g. `0300-*****67`.

    A phone too short to mask safely becomes `[PHONE]` instead of a guess.
    """
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) < 6:
        return "[PHONE]"
    return f"{digits[:4]}-*****{digits[-2:]}"


class Store:
    """Order, product, refund and ticket tools for one store (R1-R18).

    Plain Python, no AI. Each instance loads the data once and keeps its own
    tickets and refunds starting empty (R18) — nothing is shared globally, so
    two stores (or two tests) can never see each other's state.
    """

    def __init__(self, data_dir: str = "data", today: str | None = None):
        """Load orders and products from `data_dir`.

        Args:
            data_dir: folder holding `orders.json` and `products.json`.
            today: store date like `"2026-12-21"`; `None` uses `store_today()`
                from the settings (the refund day counting of R11 uses it).
        """
        data_path = Path(data_dir)
        self._today = today if today is not None else store_today()
        orders = _load_json(data_path / "orders.json")
        products = _load_json(data_path / "products.json")

        # Index orders by ID and products by lower-case SKU (SKUs are
        # case-insensitive, R8), for fast lookups later.
        self._orders: dict[str, dict] = {o["order_id"]: o for o in orders}
        self._products: dict[str, dict] = {p["sku"].lower(): p for p in products}

        # Per-store state (R18): starts empty, own counters for T-0001 / RF-0001.
        self._tickets: list[dict] = []
        self._refunds: list[dict] = []
        self._next_ticket = 1
        self._next_refund = 1

    def get_order(self, order_id: str) -> dict | None:
        """Look up an order given in any form (`qb1001`, `QB 1001`, ...) (R1-R4).

        Returns a fresh dict each call (callers can never mutate our data):
        all fields from R2, phone masked to first 4 + last 2 digits (R3),
        personal data in the note hidden (R4), items joined with product name
        and category plus `line_total = qty * price` (R12).

        Returns:
            The order dict, or `None` when the text is not an order ID or the
            order does not exist — `None` means "not found", never a guess.
        """
        canonical = normalize_order_id(order_id)
        if canonical is None:
            return None
        raw = self._orders.get(canonical)
        if raw is None:
            return None

        items = []
        for item in raw["items"]:
            # Join with products.json; a SKU missing there keeps its ID with
            # empty name/category instead of crashing (plan: risk table).
            product = self._products.get(item["sku"].lower(), {})
            items.append({
                "sku": item["sku"],
                "name": product.get("name", ""),
                "category": product.get("category", ""),
                "qty": item["qty"],
                "price": item["price"],
                "line_total": item["qty"] * item["price"],  # R12
            })

        return {
            "order_id": raw["order_id"],
            "customer_name": raw["customer_name"],
            "phone": _mask_phone(raw["phone"]),           # R3
            "area": raw["area"],
            "note": mask_pii(raw.get("note", "")),        # R4 (R5 labels)
            "status": raw["status"],
            "placed_on": raw["placed_on"],
            "delivered_on": raw.get("delivered_on"),
            "items": items,
            "delivery_fee": raw["delivery_fee"],
            "total": raw["total"],
        }

    def find_products(self, query: str) -> list[dict]:
        """Search products by part of the name or the SKU (R6).

        Case-insensitive, partial matches, at most 5 results — each with
        `sku`, `name`, `category`, `price` and `in_stock`. An empty search
        finds nothing (R6-c), it never dumps the whole catalogue.

        Args:
            query: any text the staff typed.

        Returns:
            List of product dicts (0 to 5), in catalogue order.
        """
        if not isinstance(query, str):
            return []
        needle = query.strip().lower()
        if not needle:  # R6-c: empty or blank search finds nothing
            return []

        results = []
        # self._products keeps the file's order, so results are stable.
        for product in self._products.values():
            if needle in product["name"].lower() or needle in product["sku"].lower():
                results.append({
                    "sku": product["sku"],
                    "name": product["name"],
                    "category": product["category"],
                    "price": product["price"],
                    "in_stock": product["in_stock"],
                })
                if len(results) == 5:  # R6: at most 5 results
                    break
        return results
