"""Tests for the store tools (CLIENT-BRIEF Feature 1, rules R1-R18).

Every test is named after its acceptance criterion (TECH-REQUIREMENTS section 8).
No network, no .env, no real model — these are plain-Python tests.
"""
from copilot.store import normalize_order_id


class TestR1NormalizeOrderId:
    """R1: customers type order IDs in many ways; all must become QB-1001."""

    def test_R1a_qb1001_normalizes(self):
        """R1-a: `qb1001` (no dash, lowercase) is QB-1001."""
        assert normalize_order_id("qb1001") == "QB-1001"

    def test_R1b_qb_space_1001_normalizes(self):
        """R1-b: `QB 1001` (space instead of dash) is QB-1001."""
        assert normalize_order_id("QB 1001") == "QB-1001"

    def test_R1c_hash_prefix_normalizes(self):
        """R1-c: `#qb-1001` (chat-style hash prefix) is QB-1001."""
        assert normalize_order_id("#qb-1001") == "QB-1001"

    def test_R1d_junk_is_not_an_order_id(self):
        """R1-d: anything that is not QB + dash + exactly 4 digits is not an order ID."""
        assert normalize_order_id("1001") is None       # no QB prefix
        assert normalize_order_id("QB-100") is None      # only 3 digits
        assert normalize_order_id("QB-10011") is None    # 5 digits
        assert normalize_order_id("hello") is None       # not an ID at all
        assert normalize_order_id("") is None            # empty


class TestR5MaskPii:
    """R5: personal data becomes a label; everything else stays exactly the same."""

    def test_R5a_pii_labels_are_exact(self):
        """R5-a: phone (both Pakistani formats), CNIC, email and card get their exact labels."""
        from copilot.safety import mask_pii

        assert mask_pii("call 03001234567 now") == "call [PHONE] now"
        assert mask_pii("call +92 300 1234567 now") == "call [PHONE] now"
        assert mask_pii("my cnic is 12345-1234567-1 ok") == "my cnic is [CNIC] ok"
        assert mask_pii("mail name@example.com please") == "mail [EMAIL] please"
        assert mask_pii("card 4111 1111 1111 1111 used") == "card [CARD] used"

    def test_R5b_order_ids_and_prices_unchanged(self):
        """R5-b: order IDs, prices and words are not personal data and never change."""
        from copilot.safety import mask_pii

        assert mask_pii("order QB-1001 total Rs 1200") == "order QB-1001 total Rs 1200"

    def test_R5c_dashed_phone_and_grouped_card(self):
        """Edge cases from the spec: `0300-1234567` and `4111-1111-1111-1111` are also masked;
        a 15-digit number is NOT a card."""
        from copilot.safety import mask_pii

        assert mask_pii("0300-1234567") == "[PHONE]"
        assert mask_pii("+923001234567") == "[PHONE]"
        assert mask_pii("4111-1111-1111-1111") == "[CARD]"
        assert mask_pii("123456789012345") == "123456789012345"  # 15 digits: untouched
