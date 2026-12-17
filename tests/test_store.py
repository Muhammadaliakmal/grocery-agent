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


class TestR2R4GetOrder:
    """R2-R4: looking up an order returns every field, with personal data masked."""

    def test_R2a_order_lookup_returns_all_fields(self):
        """R2-a: QB-1001 returns all fields; items are joined with name/category and line_total."""
        from copilot.store import Store

        order = Store().get_order("QB-1001")
        assert order["order_id"] == "QB-1001"
        assert order["customer_name"] == "Ayesha Siddiqui"
        assert order["area"] == "Gulshan-e-Iqbal"
        assert order["status"] == "delivered"
        assert order["placed_on"] == "2026-12-19"
        assert order["delivered_on"] == "2026-12-20"
        assert order["delivery_fee"] == 150
        assert order["total"] == 3020
        # The first item: F-102 joined with products.json (name, category) and extended
        item = order["items"][0]
        assert item["sku"] == "F-102"
        assert item["name"] == "Fresh milk (1 litre)"
        assert item["category"] == "fresh"
        assert item["qty"] == 2
        assert item["price"] == 260
        assert item["line_total"] == 520  # R12: qty * price
        # The order ID works in any casual form too (R1 applied at the boundary)
        assert Store().get_order("#qb 1001")["order_id"] == "QB-1001"

    def test_R2b_unknown_order_returns_nothing(self):
        """R2-b: an unknown order (and non-ID text) returns nothing, never a guess."""
        from copilot.store import Store

        store = Store()
        assert store.get_order("QB-9999") is None
        assert store.get_order("hello") is None

    def test_R3a_phone_is_masked_to_first4_last2(self):
        """R3-a: only the first 4 and last 2 digits are shown, like 0300-*****67."""
        from copilot.store import Store

        phone = Store().get_order("QB-1001")["phone"]
        assert phone == "0300-*****67"
        assert "1234567" not in phone  # the middle is gone

    def test_R4a_note_personal_data_is_masked(self):
        """R4-a: personal data inside a customer's delivery note is hidden (R5 labels)."""
        from copilot.store import Store

        # QB-1018's real note contains a phone number
        note = Store().get_order("QB-1018")["note"]
        assert note == "If I am not home, call my brother on [PHONE]."
        # QB-1025's real note contains an email address
        note2 = Store().get_order("QB-1025")["note"]
        assert note2 == "Send the bill to [EMAIL] please."


class TestR6FindProducts:
    """R6: search by part of the name or SKU, case-insensitive, at most 5 results."""

    def test_R6a_search_is_case_insensitive(self):
        """R6-a: any capitals, partial name matches, price and in_stock included, max 5."""
        from copilot.store import Store

        store = Store()
        # Any capitals: "MILK" finds "Fresh milk (1 litre)" with all fields
        results = store.find_products("MILK")
        assert len(results) <= 5
        fresh_milk = next(p for p in results if p["sku"] == "F-102")
        assert fresh_milk["name"] == "Fresh milk (1 litre)"
        assert fresh_milk["category"] == "fresh"
        assert fresh_milk["price"] == 260
        assert fresh_milk["in_stock"] is True
        # Partial name: "ric" finds "Basmati rice (5 kg)" (G-201)
        assert any(p["sku"] == "G-201" for p in store.find_products("ric"))
        # The cap really holds: "kg" appears in 6+ product names
        assert len(store.find_products("kg")) == 5

    def test_R6b_search_by_sku(self):
        """R6-b: search by (lower-case) SKU finds exactly that product."""
        from copilot.store import Store

        results = Store().find_products("f-102")
        assert [p["sku"] for p in results] == ["F-102"]

    def test_R6c_empty_search_finds_nothing(self):
        """R6-c: an empty (or blank) search finds nothing."""
        from copilot.store import Store

        assert Store().find_products("") == []
        assert Store().find_products("   ") == []
