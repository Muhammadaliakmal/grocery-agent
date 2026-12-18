"""Tests for the support chat agent, tools, memory, logging and CLI (R24-R29, L5, L8).

Every test uses the scripted `FakeChatModel` (tests/fakes.py) and `tmp_path`
for logs — never the real model, never the network, never `.env`.
"""
import json


def _build(replies, tmp_path, store=None, **kwargs):
    """Build an agent over the real data with a scripted fake model and a temp log.

    Returns (agent, model, store, log_path).
    """
    from copilot.agent import build_agent
    from copilot.store import Store
    from tests.fakes import FakeChatModel

    model = FakeChatModel(replies)
    store = store if store is not None else Store()
    log_path = tmp_path / "copilot.jsonl"
    agent = build_agent(model, store, log_path=log_path, **kwargs)
    return agent, model, store, log_path


def _tools(agent):
    """The tools the built agent actually exposes (name -> tool)."""
    return agent.nodes["tools"].bound.tools_by_name


def _log_lines(path):
    """Read a JSONL log file into a list of dicts (empty list if missing)."""
    if not path.exists():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


class TestR24Tools:
    """R24: exactly five tools, each backed by the store method of the same name."""

    def test_R24_agent_has_exactly_five_tools(self, tmp_path):
        """R24: TOOL_NAMES is the exact contract list and the built agent
        exposes exactly those five tools, bound to the model."""
        from copilot.agent import TOOL_NAMES

        assert TOOL_NAMES == [
            "get_order", "find_products", "check_refund",
            "issue_refund", "create_ticket",
        ]
        agent, model, _store, _log = _build(["hi"], tmp_path)
        tools = _tools(agent)
        assert len(tools) == 5
        assert set(tools) == set(TOOL_NAMES)
        # The agent binds exactly those five tools to the passed-in model.
        agent.invoke(
            {"messages": [{"role": "user", "content": "hello"}]},
            {"configurable": {"thread_id": "tools-check"}},
        )
        assert model.bound_tools == TOOL_NAMES

    def test_R24b_tools_call_store_and_return_text(self, tmp_path):
        """R24: each tool calls the store method of the same name and returns
        text for the model — the order or 'not found', products, refund verdict,
        refund number, ticket number or error."""
        agent, _model, store, _log = _build(["hi"], tmp_path)
        tools = _tools(agent)

        # get_order: any casual ID form works, phone masked, "not found" otherwise
        order = json.loads(tools["get_order"].invoke({"order_id": "qb1001"}))
        assert order["order_id"] == "QB-1001"
        assert order["phone"] == "0300-*****67"
        assert order["items"][0]["sku"] == "F-102"
        assert "not found" in tools["get_order"].invoke(
            {"order_id": "QB-9999"}).lower()

        # find_products: up to 5 products, case-insensitive
        products = json.loads(tools["find_products"].invoke({"query": "MILK"}))
        assert 1 <= len(products) <= 5
        assert any(p["sku"] == "F-102" for p in products)
        assert json.loads(tools["find_products"].invoke({"query": ""})) == []

        # check_refund: verdict with eligible / amount / message
        verdict = json.loads(tools["check_refund"].invoke(
            {"order_id": "QB-1001", "sku": "F-102", "reason": "damaged"}))
        assert verdict["eligible"] is True
        assert verdict["amount"] == 520  # 2 x 260, no delivery fee

        # issue_refund: pays and returns the refund number and amount
        issued = json.loads(tools["issue_refund"].invoke(
            {"order_id": "QB-1001", "sku": "F-102", "reason": "damaged"}))
        assert issued == {"ok": True, "refund_id": "RF-0001", "amount": 520}
        again = json.loads(tools["issue_refund"].invoke(
            {"order_id": "QB-1001", "sku": "F-102", "reason": "damaged"}))
        assert again["ok"] is False and again["error"]

        # create_ticket: with and without the optional order_id, plus an error
        ticket = json.loads(tools["create_ticket"].invoke(
            {"summary": "Customer complaint about a rider", "category": "complaint",
             "priority": "high", "order_id": "QB-1001"}))
        assert ticket == {"ok": True, "ticket_id": "T-0001"}
        no_order = json.loads(tools["create_ticket"].invoke(
            {"summary": "General product question", "category": "product_question",
             "priority": "low"}))
        assert no_order == {"ok": True, "ticket_id": "T-0002"}
        bad = json.loads(tools["create_ticket"].invoke(
            {"summary": "", "category": "other", "priority": "low"}))
        assert bad["ok"] is False and bad["error"]

        # The store behind the tools really holds the records.
        assert [t["ticket_id"] for t in store.list_tickets()] == ["T-0001", "T-0002"]
        assert [r["refund_id"] for r in store.list_refunds()] == ["RF-0001"]


class TestAgentBehaviour:
    """R25, R26, R28: instructions, chat memory and broken tools."""

    def test_R25_instructions_include_policies_and_behaviour(self, tmp_path):
        """R25: the very first model call carries the instructions, including
        the store policies (delivery, refunds) and every behaviour rule."""
        from tests.fakes import text

        agent, model, _store, _log = _build([text("Hello!")], tmp_path)
        agent.invoke(
            {"messages": [{"role": "user", "content": "Hi"}]},
            {"configurable": {"thread_id": "t-r25"}},
        )
        system_messages = [m for m in model.seen[0] if m.type == "system"]
        assert system_messages, "the model must receive the system instructions"
        instructions = system_messages[0].content
        assert isinstance(instructions, str)

        # The store policies are included (data/policies.md)
        assert "QuickBasket store policies" in instructions
        assert "Delivery fee is Rs 150" in instructions
        assert "3 to 5 working days" in instructions
        # R25 behaviour rules
        assert "Use the tools for every order fact" in instructions
        assert "check it with check_refund" in instructions
        assert "English, Urdu or Roman Urdu" in instructions
        assert "Talk only about QuickBasket" in instructions
        assert "create_ticket" in instructions

    def test_R26_memory_within_chat_and_isolation_between_chats(self, tmp_path):
        """R26: a second message in the same chat sees the earlier messages;
        a different chat sees none of them."""
        from tests.fakes import text

        agent, model, _store, _log = _build(
            [text("First reply"), text("Second reply"), text("Fresh chat reply")],
            tmp_path,
        )
        chat_a = {"configurable": {"thread_id": "chat-A"}}
        chat_b = {"configurable": {"thread_id": "chat-B"}}

        agent.invoke(
            {"messages": [{"role": "user", "content": "My order is QB-1001"}]}, chat_a
        )
        agent.invoke(
            {"messages": [{"role": "user", "content": "What did I just say?"}]}, chat_a
        )
        agent.invoke(
            {"messages": [{"role": "user", "content": "Hello new chat"}]}, chat_b
        )

        # Second call in chat A: the model sees the earlier message and reply.
        second_call_texts = [m.content for m in model.seen[1]]
        assert "My order is QB-1001" in second_call_texts
        assert "First reply" in second_call_texts
        assert "What did I just say?" in second_call_texts

        # First call in chat B: nothing from chat A leaks in.
        fresh_texts = [m.content for m in model.seen[2]]
        assert "Hello new chat" in fresh_texts
        assert "My order is QB-1001" not in fresh_texts
        assert "First reply" not in fresh_texts

    def test_R26b_two_agents_share_nothing(self, tmp_path):
        """R26: two agents built without a shared checkpointer keep separate
        chats, even when the thread ID happens to be the same."""
        from tests.fakes import text

        agent_one, _model_one, _store_one, _log_one = _build(
            [text("Reply one")], tmp_path / "one"
        )
        agent_two, model_two, _store_two, _log_two = _build(
            [text("Reply two")], tmp_path / "two"
        )
        config = {"configurable": {"thread_id": "same-id"}}

        agent_one.invoke(
            {"messages": [{"role": "user", "content": "Secret from chat one"}]}, config
        )
        agent_two.invoke(
            {"messages": [{"role": "user", "content": "Hello from chat two"}]}, config
        )

        texts = [m.content for m in model_two.seen[0]]
        assert "Secret from chat one" not in texts
        assert "Hello from chat two" in texts

    def test_R28_tool_error_does_not_crash_and_chat_continues(self, tmp_path, monkeypatch):
        """R28: a tool that raises is turned into a tool-error message asking
        the model to apologise and offer a ticket; the run finishes and the
        next message still works."""
        from tests.fakes import text, tool_call

        agent, _model, store, _log = _build(
            [
                tool_call("get_order", {"order_id": "QB-1001"}),
                text("Sorry, I could not look that up. Would you like me to create a ticket?"),
                text("Still here and happy to help."),
            ],
            tmp_path,
        )

        def broken_get_order(order_id):
            raise RuntimeError("store exploded")

        monkeypatch.setattr(store, "get_order", broken_get_order)
        config = {"configurable": {"thread_id": "t-r28"}}

        result = agent.invoke(
            {"messages": [{"role": "user", "content": "Where is QB-1001?"}]}, config
        )
        # The run ended with a normal reply, not an exception.
        assert result["messages"][-1].content.startswith("Sorry, I could not look")
        # The model received the error as a tool message telling it what to do.
        tool_messages = [m for m in result["messages"] if m.type == "tool"]
        assert tool_messages and tool_messages[0].status == "error"
        error_text = tool_messages[0].content.lower()
        assert "apologise" in error_text
        assert "ticket" in error_text

        # The chat continues: the next message still gets an answer.
        second = agent.invoke(
            {"messages": [{"role": "user", "content": "Anyone there?"}]}, config
        )
        assert second["messages"][-1].content == "Still here and happy to help."
