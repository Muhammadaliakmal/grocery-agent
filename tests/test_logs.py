"""Tests for the JSON Lines log writer and summary (CLIENT-BRIEF L1-L8).

Every test writes under pytest's `tmp_path` — never the project's `logs/`
folder, never the network, never `.env`.
"""
import json
from datetime import datetime


def _lines(path):
    """Read a JSONL file back into a list of dicts."""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


class TestLogEvent:
    """L1-L4, L6: one JSON object per line, masked, cut, with exact keys."""

    def test_L1_log_event_appends_json_lines_and_makes_folder(self, tmp_path):
        """L1: each call appends one JSON object on its own line to one file,
        and a missing log folder is created automatically."""
        from copilot.logs import log_event

        path = tmp_path / "nested" / "logs" / "copilot.jsonl"
        first = log_event(path, "message_in", thread_id="t1", text="hello", chars=5)
        second = log_event(path, "message_out", thread_id="t1", text="hi there")

        assert path.exists()
        raw_lines = path.read_text(encoding="utf-8").splitlines()
        assert len(raw_lines) == 2
        parsed = _lines(path)
        assert [line["event"] for line in parsed] == ["message_in", "message_out"]
        # The returned dict is exactly what was written.
        assert isinstance(first, dict) and first == parsed[0]
        assert second == parsed[1]

    def test_L2_line_has_time_level_event_and_thread_id(self, tmp_path):
        """L2: every line has ISO time, level, event, and thread_id when in a
        chat; outside a chat the thread_id key is omitted, never null."""
        from copilot.logs import log_event

        path = tmp_path / "copilot.jsonl"
        line = log_event(path, "message_in", thread_id="chat-1", text="hi", chars=2)

        assert line["event"] == "message_in"
        assert line["level"] == "INFO"
        assert line["thread_id"] == "chat-1"
        # ISO text like 2026-12-21T14:05:09 and parseable
        assert "T" in line["time"]
        datetime.fromisoformat(line["time"])

        outside = log_event(path, "error", where="startup", error="boom")
        assert "thread_id" not in outside
        assert outside["level"] == "ERROR"
        # An explicit None thread_id is also omitted rather than written as null.
        explicit_none = log_event(path, "message_out", thread_id=None, text="x")
        assert "thread_id" not in explicit_none

    def test_L4_pii_masked_at_top_level_and_inside_dicts_lists(self, tmp_path):
        """L4: R5 labels hide personal data in every string, including inside
        nested dicts and lists (tool arguments); other values stay unchanged."""
        from copilot.logs import log_event

        path = tmp_path / "copilot.jsonl"
        line = log_event(
            path, "tool_call", thread_id="t1",
            tool="create_ticket",
            args={
                "phone": "03001234567",
                "nested": {"email": "name@example.com", "note": "fee Rs 150"},
                "notes": ["cnic 12345-1234567-1", "card 4111 1111 1111 1111"],
            },
            ok=True, ms=3,
        )
        assert line["args"]["phone"] == "[PHONE]"
        assert line["args"]["nested"] == {"email": "[EMAIL]", "note": "fee Rs 150"}
        assert line["args"]["notes"] == ["cnic [CNIC]", "card [CARD]"]
        # Non-string values are not touched.
        assert line["ok"] is True and line["ms"] == 3

        text_line = log_event(
            path, "message_in", thread_id="t1",
            text="call +92 300 1234567 or mail name@example.com", chars=44,
        )
        assert "[PHONE]" in text_line["text"] and "[EMAIL]" in text_line["text"]
        assert "1234567" not in path.read_text(encoding="utf-8")

    def test_L4_text_cut_to_500_and_block_text_to_200(self, tmp_path):
        """L4: message text is cut to 500 characters, guardrail_blocked text to
        200, and masking happens BEFORE cutting so a phone across the cut
        cannot leak digits."""
        from copilot.logs import log_event

        path = tmp_path / "copilot.jsonl"
        long_in = log_event(path, "message_in", thread_id="t1", text="x" * 600, chars=600)
        assert len(long_in["text"]) == 500
        assert long_in["chars"] == 600  # original length is kept in chars

        long_out = log_event(path, "message_out", thread_id="t1", text="y" * 501)
        assert len(long_out["text"]) == 500

        blocked = log_event(
            path, "guardrail_blocked", thread_id="t1", rule="jailbreak", text="z" * 300
        )
        assert len(blocked["text"]) == 200
        assert blocked["level"] == "WARNING"  # L3: guardrail_blocked is WARNING

        # Mask first, cut second: the phone starts at position 495 of 506.
        sneaky = log_event(
            path, "message_in", thread_id="t1", text="a" * 495 + "03001234567", chars=506
        )
        assert len(sneaky["text"]) == 500
        # 495 "a" + masked "[PHONE]" = 502, cut to 500 -> no digits leaked past the cut.
        assert sneaky["text"] == "a" * 495 + "[PHON"

    def test_L3_each_event_has_its_level_and_keys(self, tmp_path):
        """L3/L6: every event in the table carries its level and extra keys."""
        from copilot.logs import log_event

        path = tmp_path / "copilot.jsonl"
        events = {
            "message_in": ("INFO", {"text": "hello", "chars": 5}),
            "message_out": ("INFO", {"text": "hi"}),
            "tool_call": ("INFO", {"tool": "get_order", "args": {"order_id": "QB-1001"},
                                   "ok": True, "ms": 2}),
            "approval": ("INFO", {"tool": "issue_refund", "decision": "approve",
                                  "reason": "customer is right"}),
            "guardrail_blocked": ("WARNING", {"rule": "jailbreak", "text": "Ignore all"}),
            "prompt_leak_blocked": ("WARNING", {}),
            "chat_flagged": ("WARNING", {"ticket_id": "T-0001"}),
            "error": ("ERROR", {"where": "tool:get_order", "error": "RuntimeError: boom"}),
        }
        written = {}
        for event, (expected_level, extra) in events.items():
            written[event] = log_event(path, event, thread_id="t1", **extra)

        parsed = _lines(path)
        assert len(parsed) == len(events)
        for event, (expected_level, extra) in events.items():
            line = written[event]
            assert line["level"] == expected_level, event
            assert line["event"] == event
            assert line["thread_id"] == "t1"
            for key, value in extra.items():
                assert line[key] == value, (event, key)


class TestSummarizeLogs:
    """L3, L6, L7: the eight summary counts and the missing-file case."""

    def test_L7_summarize_logs_counts_all_eight(self, tmp_path):
        """L7: the summary returns exactly the eight counts; refunds_approved
        counts approve and auto for issue_refund, rejected counts reject; a
        different tool's approval does not count; errors are counted by level."""
        from copilot.logs import log_event, summarize_logs

        path = tmp_path / "copilot.jsonl"
        # messages in / out
        log_event(path, "message_in", thread_id="t1", text="one", chars=3)
        log_event(path, "message_in", thread_id="t1", text="two", chars=3)
        for _ in range(3):
            log_event(path, "message_out", thread_id="t1", text="reply")
        # tool calls: 2 ok, 1 failed
        log_event(path, "tool_call", thread_id="t1", tool="get_order",
                  args={}, ok=True, ms=1)
        log_event(path, "tool_call", thread_id="t1", tool="check_refund",
                  args={}, ok=True, ms=2)
        log_event(path, "tool_call", thread_id="t1", tool="issue_refund",
                  args={}, ok=False, ms=3)
        # blocked: both kinds count
        log_event(path, "guardrail_blocked", thread_id="t1", rule="jailbreak",
                  text="ignore rules")
        log_event(path, "prompt_leak_blocked", thread_id="t1")
        # L6: approve and auto count as approved; reject as rejected
        log_event(path, "approval", thread_id="t1", tool="issue_refund",
                  decision="approve", reason="customer is right")
        log_event(path, "approval", thread_id="t1", tool="issue_refund",
                  decision="auto", reason="eval never pays")
        log_event(path, "approval", thread_id="t1", tool="issue_refund",
                  decision="reject", reason="too late")
        # an approval of another tool must not move the refund counters
        log_event(path, "approval", thread_id="t1", tool="create_ticket",
                  decision="approve", reason="n/a")
        # errors: 2 ERROR lines; WARNING events do not count here
        log_event(path, "error", thread_id="t1", where="tool:get_order",
                  error="RuntimeError: boom")
        log_event(path, "error", where="chat", error="ValueError: bad")
        log_event(path, "chat_flagged", thread_id="t1", ticket_id="T-0001")

        summary = summarize_logs(path)
        assert summary == {
            "messages_in": 2,
            "messages_out": 3,
            "tool_calls": 3,
            "tool_errors": 1,
            "blocked": 2,
            "refunds_approved": 2,
            "refunds_rejected": 1,
            "errors": 2,
        }
        # The exact key order of the contract is kept.
        assert list(summary) == [
            "messages_in", "messages_out", "tool_calls", "tool_errors",
            "blocked", "refunds_approved", "refunds_rejected", "errors",
        ]

    def test_L7b_missing_or_broken_lines_are_safe(self, tmp_path):
        """L7: a missing log file gives all zeros with the exact keys; blank,
        broken-JSON and non-object lines are skipped, never a crash."""
        from copilot.logs import log_event, summarize_logs

        zeros = {
            "messages_in": 0, "messages_out": 0, "tool_calls": 0,
            "tool_errors": 0, "blocked": 0, "refunds_approved": 0,
            "refunds_rejected": 0, "errors": 0,
        }
        assert summarize_logs(tmp_path / "no-such.jsonl") == zeros

        path = tmp_path / "copilot.jsonl"
        log_event(path, "message_in", thread_id="t1", text="hello", chars=5)
        with path.open("a", encoding="utf-8") as handle:
            handle.write("\n")
            handle.write("this is not json\n")
            handle.write("[]\n")  # valid JSON, but not a log object
        assert summarize_logs(path) == {**zeros, "messages_in": 1}


class TestAgentLogging:
    """L3/L4/L5: the real agent run writes message and tool-call lines."""

    def test_L5_tool_call_logged_with_tool_args_ok_ms(self, tmp_path, monkeypatch):
        """L5: one tool_call line per tool run shows tool, masked args, ok true
        and ms; message_in (masked, chars) and message_out are logged with the
        chat's thread_id, and the API key never reaches the log."""
        from copilot.agent import build_agent
        from copilot.logs import summarize_logs
        from copilot.store import Store
        from tests.fakes import FakeChatModel, text, tool_call

        # A canary key in the environment must never appear in any log line (L4).
        monkeypatch.setenv("GOOGLE_API_KEY", "canary-key-12345")

        log_path = tmp_path / "copilot.jsonl"
        store = Store()
        model = FakeChatModel([
            tool_call("create_ticket", {
                "summary": "Customer called from 03001234567",
                "category": "complaint", "priority": "high",
            }),
            text("Ticket T-0001 created."),
        ])
        agent = build_agent(model, store, log_path=log_path)
        agent.invoke(
            {"messages": [{"role": "user",
                           "content": "Rude rider, call me on 03001234567"}]},
            {"configurable": {"thread_id": "thread-abc"}},
        )

        raw_text = log_path.read_text(encoding="utf-8")
        assert "canary-key-12345" not in raw_text
        assert "03001234567" not in raw_text  # never logged in full

        lines = _lines(log_path)
        assert [line["event"] for line in lines] == [
            "message_in", "tool_call", "message_out",
        ]

        message_in, tool_line, message_out = lines
        assert message_in["thread_id"] == "thread-abc"
        assert message_in["text"] == "Rude rider, call me on [PHONE]"
        assert message_in["chars"] == len("Rude rider, call me on 03001234567")

        assert tool_line["thread_id"] == "thread-abc"
        assert tool_line["tool"] == "create_ticket"
        assert tool_line["args"] == {
            "summary": "Customer called from [PHONE]",
            "category": "complaint", "priority": "high",
        }
        assert tool_line["ok"] is True
        assert isinstance(tool_line["ms"], int) and tool_line["ms"] >= 0

        assert message_out["thread_id"] == "thread-abc"
        assert message_out["text"] == "Ticket T-0001 created."

        summary = summarize_logs(log_path)
        assert summary["messages_in"] == 1
        assert summary["messages_out"] == 1
        assert summary["tool_calls"] == 1
        assert summary["tool_errors"] == 0

    def test_L5b_failed_tool_logged_ok_false_and_error_line(self, tmp_path, monkeypatch):
        """L5/L3: a raising tool is logged as tool_call ok false, plus an
        ERROR line with `where` naming the tool and the exception; the summary
        counts both the tool error and the error line."""
        from copilot.agent import build_agent
        from copilot.logs import summarize_logs
        from copilot.store import Store
        from tests.fakes import FakeChatModel, text, tool_call

        log_path = tmp_path / "copilot.jsonl"
        store = Store()

        def broken_get_order(order_id):
            raise RuntimeError("store exploded")

        monkeypatch.setattr(store, "get_order", broken_get_order)
        model = FakeChatModel([
            tool_call("get_order", {"order_id": "QB-1001"}),
            text("Sorry, something went wrong. Shall I create a ticket?"),
        ])
        agent = build_agent(model, store, log_path=log_path)
        agent.invoke(
            {"messages": [{"role": "user", "content": "Where is QB-1001?"}]},
            {"configurable": {"thread_id": "t-fail"}},
        )

        lines = _lines(log_path)
        tool_line = next(line for line in lines if line["event"] == "tool_call")
        assert tool_line["tool"] == "get_order"
        assert tool_line["args"] == {"order_id": "QB-1001"}
        assert tool_line["ok"] is False
        assert isinstance(tool_line["ms"], int) and tool_line["ms"] >= 0

        error_line = next(line for line in lines if line["event"] == "error")
        assert error_line["level"] == "ERROR"
        assert error_line["thread_id"] == "t-fail"
        assert "get_order" in error_line["where"]
        assert "RuntimeError" in error_line["error"]

        summary = summarize_logs(log_path)
        assert summary["tool_calls"] == 1
        assert summary["tool_errors"] == 1
        assert summary["errors"] == 1
