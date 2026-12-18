"""Tests for the ticket triage bonus (R19-R23).

Every test passes a scripted fake model (or a tiny spy) so the real model is
never called and `.env` is never needed (AGENTS.md section 9). The plain-Python
rules in `apply_priority_rules` carry R20 to R23 and are tested directly.
"""
import pytest
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableLambda
from pydantic import ValidationError

from tests.fakes import FakeChatModel

TRIAGE_FIELDS = [
    "category", "priority", "language", "order_id", "summary", "needs_human",
]


def _triage(**overrides):
    """Build a valid `TicketTriage` with sensible defaults for tests."""
    from copilot.triage import TicketTriage

    data = {
        "category": "order_status",
        "priority": "normal",
        "language": "english",
        "order_id": None,
        "summary": "Customer asks about an order.",
        "needs_human": False,
    }
    data.update(overrides)
    return TicketTriage(**data)


class TestR19StructuredTriage:
    """R19: one command returns the same structured shape every time."""

    def test_R19a_ticket_triage_has_exact_fields_and_allowed_values(self):
        """R19: TicketTriage has exactly the six contract fields and closed value lists."""
        from copilot.triage import TicketTriage

        assert list(TicketTriage.model_fields) == TRIAGE_FIELDS
        default = TicketTriage(
            category="other",
            priority="low",
            language="mixed",
            summary="Hello",
            needs_human=False,
        )
        assert default.order_id is None

        bad_values = [
            {"category": "returns"},
            {"priority": "critical"},
            {"language": "punjabi"},
            {"needs_human": "maybe"},
        ]
        for bad in bad_values:
            with pytest.raises(ValidationError):
                _triage(**bad)
        with pytest.raises(ValidationError):
            _triage(unexpected_field="nope")

    def test_R19b_triage_message_calls_structured_output_once_and_returns_it(self):
        """R19/S6: triage_message asks the model once for TicketTriage and returns the result."""
        from copilot.triage import TicketTriage, triage_message

        model = FakeChatModel(
            [],
            structured=[{
                "category": "delivery_problem",
                "priority": "normal",
                "language": "roman_urdu",
                "order_id": "QB-1017",
                "summary": "Order QB-1017 is late by 3 hours.",
                "needs_human": False,
            }],
        )
        result = triage_message(
            "Mera order QB 1017 abhi tak nahi aaya, 3 ghante ho gaye", model
        )
        assert isinstance(result, TicketTriage)
        assert result.category == "delivery_problem"
        assert result.language == "roman_urdu"
        assert result.order_id == "QB-1017"
        assert model.structured_replies == []

    def test_R19c_triage_message_masks_pii_before_the_model_sees_text(self):
        """G7/R19: personal data is hidden before the triage model sees the message."""
        from copilot.triage import TicketTriage, triage_message

        class _SpyModel:
            """Minimal model double that records the structured-output call."""

            def __init__(self):
                self.schemas = []
                self.inputs = []

            def with_structured_output(self, schema):
                self.schemas.append(schema)
                result = TicketTriage(
                    category="other",
                    priority="normal",
                    language="english",
                    summary="Call me back.",
                    needs_human=False,
                )

                def _respond(messages):
                    self.inputs.append(messages)
                    return result

                return RunnableLambda(_respond)

        spy = _SpyModel()
        message = "Please call me on 0300-1234567 about my order."
        result = triage_message(message, spy)
        assert len(spy.schemas) == 1
        assert spy.schemas[0] is TicketTriage
        sent = "\n".join(str(item.content) for item in spy.inputs[0])
        assert "0300-1234567" not in sent
        assert "[PHONE]" in sent
        assert any(isinstance(item, HumanMessage) for item in spy.inputs[0])
        assert result.category == "other"


class TestR20ToR23PlainPythonRules:
    """R20-R23: order ID, priority and summary are enforced in plain Python."""

    def test_R20_order_id_is_normalized_or_taken_from_the_message(self):
        """R20: order ID is always QB-1001 or none, falling back to the message's ID."""
        from copilot.triage import apply_priority_rules

        text = "Mera order QB 1017 abhi tak nahi aaya"
        assert apply_priority_rules(_triage(order_id=None), text).order_id == "QB-1017"
        assert apply_priority_rules(_triage(order_id="qb1001"), text).order_id == "QB-1001"
        assert apply_priority_rules(
            _triage(order_id=None), "Please check order #qb-1009 today"
        ).order_id == "QB-1009"
        assert apply_priority_rules(
            _triage(order_id="not an id"), "No order number here."
        ).order_id is None
        assert apply_priority_rules(
            _triage(order_id=None), "Nothing about QB-10011 should match."
        ).order_id is None
        assert apply_priority_rules(_triage(order_id=None), "Hello").order_id is None

    @pytest.mark.parametrize(
        "word",
        [
            "fire", "SMOKE", "spark", "sparks", "shock", "burn", "burnt",
            "poison", "poisoning", "vomit", "vomiting", "sick", "hospital",
            "aag", "dhuan", "dhuaan", "bimar", "bimaar", "ulti",
        ],
    )
    def test_R21_safety_words_make_priority_urgent_and_need_human(self, word):
        """R21: every safety word (any capitals) turns the triage urgent and needs a human."""
        from copilot.triage import apply_priority_rules

        result = apply_priority_rules(
            _triage(priority="low", needs_human=False),
            f"The customer wrote {word} in the message.",
        )
        assert result.priority == "urgent"
        assert result.needs_human is True

    def test_R21b_partial_words_are_not_safety_words(self):
        """R21: whole words only — 'shocked' is not 'shock' and stays at its priority."""
        from copilot.triage import apply_priority_rules

        result = apply_priority_rules(
            _triage(priority="normal", needs_human=False),
            "I was shocked by the low quality of the packaging.",
        )
        assert result.priority == "normal"
        assert result.needs_human is False

    @pytest.mark.parametrize(
        "word",
        [
            "lawyer", "WAKEEL", "court", "police", "legal", "viral",
            "social media", "Facebook", "tiktok",
        ],
    )
    def test_R22_legal_or_public_words_raise_to_high_and_need_human(self, word):
        """R22: legal or public complaint words make priority at least high and need a human."""
        from copilot.triage import apply_priority_rules

        result = apply_priority_rules(
            _triage(priority="low", needs_human=False),
            f"I will contact a {word} about this order.",
        )
        assert result.priority == "high"
        assert result.needs_human is True

    def test_R22b_urgent_stays_urgent_and_ai_urgent_needs_human(self):
        """R21/R22: legal words never lower an urgent priority; urgent always needs a human."""
        from copilot.triage import apply_priority_rules

        result = apply_priority_rules(
            _triage(category="complaint", priority="urgent", needs_human=False),
            "I will call my lawyer.",
        )
        assert result.priority == "urgent"
        assert result.needs_human is True

    def test_R23_summary_is_one_line_and_at_most_120_characters(self):
        """R23: the summary is flattened to one line, cut to 120 chars and keeps PII hidden."""
        from copilot.triage import apply_priority_rules

        long_summary = (
            "Customer says the kettle sparked and smoked.\n"
            "Call back on 0300-1234567. " + "Extra detail. " * 20
        )
        result = apply_priority_rules(_triage(summary=long_summary), "kettle")
        assert "\n" not in result.summary
        assert len(result.summary) <= 120
        assert "0300-1234567" not in result.summary
        assert "[PHONE]" in result.summary
        # Rules look at the original message even when the summary is cut.
        rules = apply_priority_rules(
            _triage(priority="normal", summary=long_summary),
            "The kettle gave a shock and there was smoke!",
        )
        assert rules.priority == "urgent"
        assert rules.needs_human is True

    def test_R23b_empty_summary_falls_back_to_the_customer_message(self):
        """R19/R23: a blank model summary still returns a short one-line summary."""
        from copilot.triage import apply_priority_rules

        result = apply_priority_rules(
            _triage(summary="   \n  "),
            "The basmati rice packet was torn.\nPlease help.",
        )
        assert result.summary == "The basmati rice packet was torn. Please help."


class TestTriageCli:
    """The `python -m copilot.cli triage "message"` command."""

    def test_triage_command_prints_the_result(self, capsys, monkeypatch):
        """R19: the triage command prints category, priority, language, order, summary, human."""
        import copilot.cli as cli
        import copilot.config as config
        from copilot.triage import TicketTriage

        model = FakeChatModel(
            [],
            structured=[TicketTriage(
                category="complaint",
                priority="normal",
                language="roman_urdu",
                order_id=None,
                summary="Kettle gave a shock and smoke.",
                needs_human=False,
            )],
        )
        monkeypatch.setattr(config, "get_model", lambda: model)
        code = cli.main(["triage", "Kettle", "me", "shock", "aur", "smoke", "tha"])
        output = capsys.readouterr().out
        assert code == 0
        assert "Category: complaint" in output
        assert "Priority: urgent" in output
        assert "Language: roman_urdu" in output
        assert "Order ID: none" in output
        assert "Needs human: yes" in output
        assert "Kettle gave a shock and smoke." in output

    def test_triage_command_reports_missing_settings_and_empty_message(
        self, capsys, monkeypatch
    ):
        """S5/R19: missing settings print a clear message; an empty message shows usage."""
        import copilot.cli as cli
        import copilot.config as config

        def _missing():
            raise RuntimeError("GOOGLE_API_KEY is missing.")

        monkeypatch.setattr(config, "get_model", _missing)
        assert cli.main(["triage", "Hello"]) == 1
        output = capsys.readouterr().out
        assert "Configuration error" in output
        assert "GOOGLE_API_KEY" in output

        assert cli.main(["triage"]) == 1
        assert "Usage" in capsys.readouterr().out
