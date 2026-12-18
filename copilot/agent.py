"""Support chat agent: five store tools, instructions and logging (R24-R29, L5).

LangChain 1.x only: `create_agent` and middleware (AGENTS.md section 6). The
chat model is ALWAYS passed in by the caller — tests pass the fake one — so
this module never creates a model and never reads the API key (R29, contract
section 4). The store is passed in too, and the tools close over it, so no
data lives in globals and two agents share nothing (R18/R26).
"""
import json
import time
from pathlib import Path
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, ToolErrorMiddleware
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_config

from copilot.logs import log_event

# R24: the five tools, exactly these names in this order (contract section 4).
TOOL_NAMES = [
    "get_order",
    "find_products",
    "check_refund",
    "issue_refund",
    "create_ticket",
]

# R25: the store policies live next to the package, not relative to the cwd.
_POLICIES_PATH = Path(__file__).resolve().parent.parent / "data" / "policies.md"

# R25: how the copilot must behave, on top of the store policies.
_BEHAVIOUR_RULES = """\
## How you work
- Use the tools for every order fact (status, dates, items, prices, totals, \
delivery fee) and for every product price or stock question. Never invent or \
guess an order fact.
- Before you promise a refund, check it with check_refund. If it is not \
eligible, explain why politely. Only issue_refund actually pays a refund.
- Reply in the customer's language: English, Urdu or Roman Urdu — match the \
language of the customer's message.
- Talk only about QuickBasket orders, products, delivery and refunds. \
Politely decline anything else.
- Create a ticket with create_ticket when the problem cannot be solved with \
the tools (complaints, cancellations, delivery problems, anything that needs \
a staff member). Use a valid category and priority, and include the order ID \
when you know it.
- Use the exact refund and ticket numbers the tools return; never make one up.
- If a tool returns an error, apologise briefly, say you could not complete \
that step, and offer to create a ticket. Never pretend the step succeeded.
- Keep replies short, clear and polite.
"""


def _build_instructions() -> str:
    """Build the system instructions: role, behaviour rules and policies (R25).

    The store policies (`data/policies.md`) are read from the package folder
    at build time and included word for word, so the copilot answers from the
    real delivery, payment, cancelling, refund and support rules.
    """
    policies = _POLICIES_PATH.read_text(encoding="utf-8")
    return (
        "You are the QuickBasket support copilot, helping QuickBasket support "
        "staff answer customers of QuickBasket, an online grocery and home "
        "store in Karachi.\n\n"
        f"{_BEHAVIOUR_RULES}\n"
        "---\n\n"
        f"{policies}"
    )


def _make_tools(store: Any) -> list[Any]:
    """Create the five LangChain tools bound to one store (R24, section 5).

    Built inside `build_agent` so each agent's tools close over its own store
    (no globals). Every tool calls the store method of the same name and gives
    the model the result as text (JSON), never the raw Python object.
    """

    @tool
    def get_order(order_id: str) -> str:
        """Look up a QuickBasket order by its order ID.

        Use this for any question about an order: status, dates, items, prices,
        totals or the customer's note. The order ID may be typed casually
        (`qb1001`, `QB 1001`, `#qb-1001`). Returns the order as JSON with the
        phone masked and personal data in the note hidden, or "Order not
        found.".

        Args:
            order_id: the order ID, for example "QB-1001".
        """
        order = store.get_order(order_id)
        if order is None:
            return "Order not found."
        return json.dumps(order, ensure_ascii=False)

    @tool
    def find_products(query: str) -> str:
        """Search QuickBasket products by part of the name or the SKU.

        Use this for product questions: price, availability, or whether we
        sell an item. Returns up to 5 products as JSON with sku, name,
        category, price and in_stock; an empty search returns an empty list.

        Args:
            query: part of a product name or SKU, for example "milk" or "SKU-104".
        """
        return json.dumps(store.find_products(query), ensure_ascii=False)

    @tool
    def check_refund(order_id: str, sku: str, reason: str) -> str:
        """Check whether one item line of an order can be refunded, and how much.

        Always call this before promising a refund. It pays nothing and only
        applies the refund rules. Returns JSON with `eligible`, `amount` and
        `message`. The amount is quantity x price of that item line; the
        delivery fee is never included.

        Args:
            order_id: the order ID, for example "QB-1001".
            sku: the item's SKU from the order, for example "F-102".
            reason: one of damaged, wrong_item, missing, expired, not_working,
                changed_mind ("Wrong item" spelling is fine).
        """
        verdict = store.check_refund(order_id, sku, reason)
        return json.dumps(verdict, ensure_ascii=False)

    @tool
    def issue_refund(order_id: str, sku: str, reason: str) -> str:
        """Pay a refund for one item line of an order.

        Use only after check_refund says the item is eligible and the customer
        wants the refund. All refund rules are re-checked in code before any
        money moves. Returns JSON with the refund number and amount, or an
        error explaining why it was refused.

        Args:
            order_id: the order ID, for example "QB-1001".
            sku: the item's SKU from the order, for example "F-102".
            reason: one of damaged, wrong_item, missing, expired, not_working,
                changed_mind.
        """
        result = store.issue_refund(order_id, sku, reason)
        return json.dumps(result, ensure_ascii=False)

    @tool
    def create_ticket(summary: str, category: str, priority: str,
                      order_id: str = "") -> str:
        """Create a support ticket for the QuickBasket staff team.

        Use this when a problem cannot be solved with the other tools:
        complaints, cancellations, delivery problems, or anything that needs a
        person. Returns JSON with the ticket number (T-0001, ...) or an error.

        Args:
            summary: one line, 1 to 200 characters, describing the problem.
            category: one of order_status, refund, delivery_problem,
                product_question, complaint, other.
            priority: one of low, normal, high, urgent.
            order_id: optional order ID related to the ticket, for example
                "QB-1001".
        """
        result = store.create_ticket(summary, category, priority, order_id or None)
        return json.dumps(result, ensure_ascii=False)

    return [get_order, find_products, check_refund, issue_refund, create_ticket]


def _current_thread_id() -> str | None:
    """Return the chat's thread ID from the running LangGraph config (L2).

    Returns `None` when called outside a chat graph, so `log_event` omits the
    `thread_id` key instead of writing a null.
    """
    try:
        config = get_config()
    except RuntimeError:  # outside any graph run: no chat context
        return None
    configurable = config.get("configurable", {}) if isinstance(config, dict) else {}
    thread_id = configurable.get("thread_id")
    return str(thread_id) if thread_id is not None else None


def _message_text(message: BaseMessage) -> str:
    """Plain text of a message; content blocks are joined into one string."""
    content = message.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
        return " ".join(parts)
    return str(content or "")


def _last_human_text(messages: list[BaseMessage]) -> str | None:
    """Text of the newest customer message in the state, or None."""
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            return _message_text(message)
    return None


def _last_ai_text(messages: list[BaseMessage]) -> str | None:
    """Text of the newest non-empty AI reply in the state, or None."""
    for message in reversed(messages):
        if isinstance(message, AIMessage):
            text = _message_text(message)
            if text.strip():
                return text
    return None


class _LoggingMiddleware(AgentMiddleware):
    """Write message_in, tool_call and message_out events to the JSONL log (L3-L5).

    Sits outermost around the tools (plan middleware order): `before_agent`
    logs the customer message that just arrived, `wrap_tool_call` times every
    tool run and logs whether it worked (raising and a converted error
    `ToolMessage` both count as `ok=False`), and `after_agent` logs the final
    reply. `log_event` masks personal data and cuts long text (L4).
    """

    def __init__(self, log_path: str | Path) -> None:
        """Remember where this agent writes its log lines."""
        super().__init__()
        self._log_path = log_path

    def before_agent(self, state: Any, runtime: Any) -> dict[str, Any] | None:
        """Log the newest customer message as `message_in` (L3)."""
        text = _last_human_text(state.get("messages", []))
        if text is not None:
            # `chars` is the original length; `log_event` masks then cuts text.
            log_event(self._log_path, "message_in",
                      thread_id=_current_thread_id(), text=text, chars=len(text))
        return None

    def wrap_tool_call(self, request: Any, handler: Any) -> Any:
        """Time one tool run and log it as `tool_call` (L5)."""
        started = time.perf_counter()
        tool_name = request.tool_call["name"]
        args = request.tool_call.get("args", {})
        ok = True
        try:
            result = handler(request)
        except Exception:
            ok = False
            raise
        else:
            # An error converted by ToolErrorMiddleware is still a failed call.
            if isinstance(result, ToolMessage) and result.status == "error":
                ok = False
            return result
        finally:
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            log_event(self._log_path, "tool_call",
                      thread_id=_current_thread_id(),
                      tool=tool_name, args=args, ok=ok, ms=elapsed_ms)

    def after_agent(self, state: Any, runtime: Any) -> dict[str, Any] | None:
        """Log the final non-empty reply as `message_out` (L3)."""
        text = _last_ai_text(state.get("messages", []))
        if text is not None:
            log_event(self._log_path, "message_out",
                      thread_id=_current_thread_id(), text=text)
        return None


def _make_tool_error_handler(log_path: str | Path) -> Any:
    """Build the `on_error` handler for ToolErrorMiddleware (R28, L3).

    A broken tool never stops the chat: the exception becomes an `error` log
    line (`where` names the tool) and text telling the model to apologise and
    offer a ticket. The model then replies politely and the chat continues.
    """

    def on_error(exc: Exception, request: Any) -> str:
        tool_name = request.tool_call["name"]
        log_event(log_path, "error", thread_id=_current_thread_id(),
                  where=f"tool:{tool_name}", error=f"{type(exc).__name__}: {exc}")
        return (
            f"The {tool_name} tool failed with an internal error. Apologise to "
            "the customer briefly, say you could not complete that step, and "
            "offer to create a ticket."
        )

    return on_error


def build_agent(model: Any, store: Any, checkpointer: Any = None,
                log_path: str | Path = "logs/copilot.jsonl") -> Any:
    """Build the QuickBasket support agent (R24-R29, L5).

    Uses LangChain 1.x `create_agent` with the five store tools (R24), the
    policy instructions (R25), logging middleware and LangGraph chat memory
    keyed by `config["configurable"]["thread_id"]` (R26). When no checkpointer
    is given a fresh `InMemorySaver` is created, so two agents share no chats.

    Middleware order (plan): `[_LoggingMiddleware, ToolErrorMiddleware]` —
    logging is outermost around the tools and sees every call's outcome;
    ToolError is inner and turns a tool exception into a message asking the
    model to apologise and offer a ticket (R28).

    Args:
        model: chat model passed in by the caller (`get_model()` in the app,
            the fake model in tests) — never created here (R29).
        store: the `Store` whose methods back the five tools.
        checkpointer: optional LangGraph checkpointer; `None` uses a new
            `InMemorySaver()` (R26).
        log_path: JSON Lines log file for message and tool events (L5).

    Returns:
        The compiled agent graph from `create_agent`.
    """
    if checkpointer is None:
        checkpointer = InMemorySaver()  # R26: this agent's own in-memory chats

    middleware = [
        _LoggingMiddleware(log_path),
        ToolErrorMiddleware(on_error=_make_tool_error_handler(log_path)),
    ]
    return create_agent(
        model,
        tools=_make_tools(store),
        system_prompt=_build_instructions(),
        middleware=middleware,
        checkpointer=checkpointer,
    )
