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
