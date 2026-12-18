"""Tests for the store tools (CLIENT-BRIEF Feature 1, rules R1-R18).

Every test is named after its acceptance criterion (TECH-REQUIREMENTS section 8).
No network, no .env, no real model — these are plain-Python tests.
"""
from pathlib import Path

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


def make_store(today: str = "2026-12-21"):
    """Factory: a Store over crafted data in a temp folder (auto-cleaned).

    Not a pytest fixture: the tests call it directly, sometimes twice in one
    test with different `today` values. The day-limit rules (R11) need exact
    delivery dates, so these tests use crafted orders instead of the real
    data. Products mirror the real categories: fresh/grocery/household/electronics.
    """
    import atexit
    import json
    import shutil
    import tempfile

    from copilot.store import Store

    products = [
        {"sku": "F-102", "name": "Fresh milk (1 litre)", "category": "fresh",
         "price": 260, "in_stock": True},
        {"sku": "G-201", "name": "Basmati rice (5 kg)", "category": "grocery",
         "price": 2350, "in_stock": True},
        {"sku": "H-301", "name": "Washing powder (2 kg)", "category": "household",
         "price": 500, "in_stock": True},
        {"sku": "E-401", "name": "Electric kettle", "category": "electronics",
         "price": 3000, "in_stock": True},
    ]

    def _order(order_id, status, delivered_on, items, delivery_fee=150):
        return {
            "order_id": order_id, "customer_name": "Test Customer",
            "phone": "0300-1234567", "area": "Karachi", "note": "",
            "status": status, "placed_on": "2026-12-01",
            "delivered_on": delivered_on, "items": items,
            "delivery_fee": delivery_fee, "total": 0,
        }

    orders = [
        #            id           status      delivered    items (sku, qty, price)
        _order("QB-2001", "delivered", "2026-12-14", [{"sku": "F-102", "qty": 2, "price": 260}]),   # fresh, day 7 on 21st
        _order("QB-2002", "delivered", "2026-12-14", [{"sku": "G-201", "qty": 1, "price": 2350}]),  # grocery, day 7
        _order("QB-2003", "delivered", "2026-12-13", [{"sku": "G-201", "qty": 1, "price": 2350}]),  # grocery, day 8
        _order("QB-2004", "delivered", "2026-12-21", [{"sku": "F-102", "qty": 2, "price": 260}]),   # fresh, day 0
        _order("QB-2005", "shipped", None, [{"sku": "G-201", "qty": 1, "price": 2350}]),            # not delivered
        _order("QB-2006", "delivered", "2026-12-20", [{"sku": "E-401", "qty": 1, "price": 3000}]),  # electronics, day 1
        _order("QB-2007", "delivered", "2026-12-20", [{"sku": "H-301", "qty": 3, "price": 500}]),   # household, day 1
        _order("QB-2008", "delivered", "2026-12-20", [{"sku": "G-201", "qty": 2, "price": 2350}]),  # grocery, day 1
        _order("QB-2009", "delivered", "2026-11-30", [{"sku": "G-201", "qty": 1, "price": 2350}]),  # month boundary
    ]

    data_dir = tempfile.mkdtemp(prefix="quickbasket-test-")
    atexit.register(shutil.rmtree, data_dir, ignore_errors=True)  # cleanup on exit
    (Path(data_dir) / "products.json").write_text(json.dumps(products), encoding="utf-8")
    (Path(data_dir) / "orders.json").write_text(json.dumps(orders), encoding="utf-8")
    return Store(data_dir=data_dir, today=today)


class TestR7R12CheckRefund:
    """R7-R12: refund eligibility, reason rules, day limits and the amount."""

    def test_R7a_only_delivered_orders_refundable(self):
        """R7-a: only delivered orders pass; shipped/unknown orders are refused with amount 0."""
        store = make_store()
        # Not delivered (R7)
        refused = store.check_refund("QB-2005", "G-201", "damaged")
        assert refused["eligible"] is False
        assert refused["amount"] == 0
        assert refused["message"]
        # Delivered passes
        assert store.check_refund("QB-2002", "G-201", "damaged")["eligible"] is True
        # Unknown order is never a guess
        unknown = store.check_refund("QB-9999", "G-201", "damaged")
        assert unknown["eligible"] is False
        assert unknown["amount"] == 0

    def test_R8a_sku_case_insensitive_membership(self):
        """R8-a: SKUs are case-insensitive and must belong to THAT order."""
        store = make_store()
        assert store.check_refund("QB-2004", "f-102", "damaged")["eligible"] is True   # lower-case OK
        assert store.check_refund("QB-2004", "G-999", "damaged")["eligible"] is False  # not in this order
        # G-201 exists in the data, but not in QB-2004
        assert store.check_refund("QB-2004", "G-201", "damaged")["eligible"] is False

    def test_R9a_reason_spaces_and_caps_accepted(self):
        """R9-a: capitals and spaces/dashes instead of `_` are fine; other reasons refused."""
        store = make_store()
        assert store.check_refund("QB-2004", "F-102", "Wrong item")["eligible"] is True
        assert store.check_refund("QB-2004", "F-102", "wrong-item")["eligible"] is True
        assert store.check_refund("QB-2004", "F-102", "WRONG_ITEM")["eligible"] is True
        assert store.check_refund("QB-2004", "F-102", "I don't like it")["eligible"] is False
        assert store.check_refund("QB-2004", "F-102", "")["eligible"] is False

    def test_R10a_expired_only_for_fresh_grocery(self):
        """R10-a: `expired` fits fresh and grocery, never household or electronics;
        `not_working` is electronics-only."""
        store = make_store()
        assert store.check_refund("QB-2004", "F-102", "expired")["eligible"] is True   # fresh
        assert store.check_refund("QB-2008", "G-201", "expired")["eligible"] is True   # grocery
        assert store.check_refund("QB-2007", "H-301", "expired")["eligible"] is False  # household
        assert store.check_refund("QB-2006", "E-401", "expired")["eligible"] is False  # electronics
        assert store.check_refund("QB-2006", "E-401", "not_working")["eligible"] is True   # electronics
        assert store.check_refund("QB-2004", "F-102", "not_working")["eligible"] is False  # fresh

    def test_R10b_changed_mind_household_ok_expired_no(self):
        """R10-b: `changed_mind` fits grocery and household, never fresh or electronics."""
        store = make_store()
        assert store.check_refund("QB-2007", "H-301", "changed_mind")["eligible"] is True   # household
        assert store.check_refund("QB-2008", "G-201", "changed_mind")["eligible"] is True   # grocery
        assert store.check_refund("QB-2004", "F-102", "changed_mind")["eligible"] is False  # fresh
        assert store.check_refund("QB-2006", "E-401", "changed_mind")["eligible"] is False  # electronics

    def test_R10c_not_working_electronics_only(self):
        """R10-c: `not_working` only electronics; household takes changed_mind instead."""
        store = make_store()
        assert store.check_refund("QB-2006", "E-401", "not_working")["eligible"] is True   # electronics
        assert store.check_refund("QB-2007", "H-301", "not_working")["eligible"] is False  # household
        assert store.check_refund("QB-2006", "E-401", "changed_mind")["eligible"] is False  # electronics

    def test_R11a_fresh_day_1_is_in_time(self):
        """R11-a: fresh delivered 2026-12-20, checked 2026-12-21 (day 1) is in time — real data."""
        from copilot.store import Store

        result = Store(data_dir="data", today="2026-12-21").check_refund(
            "QB-1001", "F-102", "damaged"
        )
        assert result["eligible"] is True
        assert result["amount"] == 520  # R12: qty 2 x 260, delivery fee NOT included

    def test_R11b_fresh_day_7_is_too_late(self):
        """R11-b: fresh delivered 2026-12-14, checked 2026-12-21 (day 7) is too late."""
        result = make_store().check_refund("QB-2001", "F-102", "damaged")
        assert result["eligible"] is False
        assert result["amount"] == 0

    def test_R11c_grocery_day_7_is_in_time(self):
        """R11-c: grocery delivered 2026-12-14, checked 2026-12-21 (day 7) is in time."""
        result = make_store().check_refund("QB-2002", "G-201", "damaged")
        assert result["eligible"] is True
        assert result["amount"] == 2350

    def test_R11d_grocery_day_8_is_too_late(self):
        """R11-d: grocery delivered 2026-12-13, checked 2026-12-21 (day 8) is too late."""
        result = make_store().check_refund("QB-2003", "G-201", "damaged")
        assert result["eligible"] is False
        assert result["amount"] == 0

    def test_R11_edge_delivery_day_itself_and_month_boundary(self):
        """Spec edge cases: day 0 (delivery day) is always in time, and the
        limit counts correctly across a month change (30 Nov -> 7/8 Dec)."""
        store = make_store()
        # Day 0: delivered the same day it is checked
        assert store.check_refund("QB-2004", "F-102", "damaged")["eligible"] is True
        # Month boundary: delivered 2026-11-30, 7 days = 2026-12-07 (in time)
        assert make_store(today="2026-12-07").check_refund(
            "QB-2009", "G-201", "damaged"
        )["eligible"] is True
        # ... and 8 days = 2026-12-08 (too late)
        assert make_store(today="2026-12-08").check_refund(
            "QB-2009", "G-201", "damaged"
        )["eligible"] is False

    def test_R12a_amount_is_qty_times_price_no_fee(self):
        """R12-a: amount = qty x price of the item line; the delivery fee is never added."""
        result = make_store().check_refund("QB-2008", "G-201", "damaged")
        assert result["eligible"] is True
        assert result["amount"] == 4700  # 2 x 2350; the 150 delivery fee is excluded


class TestR13R14IssueRefund:
    """R13-R14: issuing a refund re-checks all rules and numbers refunds RF-0001..."""

    def test_R14a_refused_refund_uses_no_number(self):
        """R14-a: an order failing any rule is refused, and the refused attempt
        consumes no refund number — the next valid refund is still RF-0001."""
        store = make_store()
        # Fails R7 (not delivered)
        refused = store.issue_refund("QB-2005", "G-201", "damaged")
        assert refused["ok"] is False
        assert refused["error"]
        # Fails R9 (reason not allowed) — re-checked here, not trusted from before
        refused2 = store.issue_refund("QB-2004", "F-102", "I don't like it")
        assert refused2["ok"] is False
        # The first VALID refund still gets RF-0001: no number was burned
        good = store.issue_refund("QB-2004", "F-102", "damaged")
        assert good == {"ok": True, "refund_id": "RF-0001", "amount": 520}

    def test_R14b_refund_numbers_sequential(self):
        """R14-b: refunds are numbered RF-0001, RF-0002, ... in issue order."""
        store = make_store()
        first = store.issue_refund("QB-2004", "F-102", "damaged")
        second = store.issue_refund("QB-2008", "G-201", "changed_mind")
        assert first["ok"] is True and first["refund_id"] == "RF-0001"
        assert first["amount"] == 520
        assert second["ok"] is True and second["refund_id"] == "RF-0002"
        assert second["amount"] == 4700

    def test_R13a_same_line_refunded_only_once(self):
        """R13-a: the same item line can be refunded only once — the second
        attempt is refused, and check_refund agrees afterwards."""
        store = make_store()
        first = store.issue_refund("QB-2004", "F-102", "damaged")
        assert first["ok"] is True

        again = store.issue_refund("QB-2004", "F-102", "damaged")
        assert again["ok"] is False
        assert again["error"]

        # The rule is visible from both sides now
        assert store.check_refund("QB-2004", "F-102", "damaged")["eligible"] is False
        # A DIFFERENT line of the same store is still refundable (R18 state is per line)
        other = store.issue_refund("QB-2008", "G-201", "damaged")
        assert other["ok"] is True and other["refund_id"] == "RF-0002"


class TestR15R18Tickets:
    """R15-R18: tickets are validated, numbered T-0001... and kept per store."""

    def test_R15a_summary_length_200_ok_201_refused(self):
        """R15-a: a 200-character summary is accepted; 201 characters, an empty
        or a blank summary are refused and create no ticket."""
        store = make_store()
        ok = store.create_ticket("x" * 200, "other", "normal")
        assert ok == {"ok": True, "ticket_id": "T-0001"}

        too_long = store.create_ticket("x" * 201, "other", "normal")
        assert too_long["ok"] is False and too_long["error"]
        empty = store.create_ticket("", "other", "normal")
        assert empty["ok"] is False and empty["error"]
        blank = store.create_ticket("   ", "other", "normal")
        assert blank["ok"] is False and blank["error"]
        # Refused attempts added nothing: still exactly one ticket
        assert [t["ticket_id"] for t in store.list_tickets()] == ["T-0001"]

    def test_R15b_ticket_order_must_exist(self):
        """R15-b: a ticket may reference an existing order (any casual form,
        stored canonically); an unknown order or junk is refused. The order ID
        field decides validity, whatever the summary says (spec edge case)."""
        from copilot.store import Store

        store = Store()
        ok = store.create_ticket(
            "Customer says QB-1001 never arrived", "order_status", "low", "qb1001"
        )
        assert ok == {"ok": True, "ticket_id": "T-0001"}
        assert store.list_tickets()[0]["order_id"] == "QB-1001"  # normalized

        unknown = store.create_ticket("Missing order", "refund", "high", "QB-9999")
        assert unknown["ok"] is False and unknown["error"]
        junk = store.create_ticket("No real ID", "other", "normal", "hello")
        assert junk["ok"] is False and junk["error"]
        # No order given at all is fine: the field stays empty (optional, R15)
        no_order = store.create_ticket("General question", "product_question", "low")
        assert no_order["ok"] is True
        assert store.list_tickets()[1]["order_id"] is None

    def test_R16a_category_priority_enumerated(self):
        """R16-a: all six categories and four priorities are accepted;
        anything outside the lists (`money`, `asap`) is refused."""
        store = make_store()
        categories = ["order_status", "refund", "delivery_problem",
                      "product_question", "complaint", "other"]
        for number, category in enumerate(categories):
            made = store.create_ticket(f"ticket {number}", category, "normal")
            assert made["ok"] is True, category
        for number, priority in enumerate(["low", "normal", "high", "urgent"]):
            made = store.create_ticket(f"priority {number}", "other", priority)
            assert made["ok"] is True, priority

        bad_category = store.create_ticket("money trouble", "money", "high")
        assert bad_category["ok"] is False and bad_category["error"]
        bad_priority = store.create_ticket("rush this", "refund", "asap")
        assert bad_priority["ok"] is False and bad_priority["error"]
        # Only the 10 valid ones were stored
        assert len(store.list_tickets()) == 10

    def test_R17a_ticket_numbers_sequential(self):
        """R17-a: tickets are numbered T-0001, T-0002, ... in creation order,
        and a refused attempt never takes a number."""
        store = make_store()
        refused = store.create_ticket("", "other", "normal")
        assert refused["ok"] is False

        first = store.create_ticket("First ticket", "complaint", "urgent")
        second = store.create_ticket("Second ticket", "refund", "high")
        assert first["ticket_id"] == "T-0001"
        assert second["ticket_id"] == "T-0002"

    def test_R18a_two_stores_share_nothing(self):
        """R18-a: two stores start with zero tickets and zero refunds, and
        never see each other's records or numbering."""
        from copilot.store import Store

        one, two = Store(), Store()
        # Both start empty (R18)
        assert one.list_tickets() == [] and two.list_tickets() == []
        assert one.list_refunds() == [] and two.list_refunds() == []

        one.create_ticket("Store one problem", "other", "normal")
        two.create_ticket("Store two problem", "other", "normal")
        assert [t["summary"] for t in one.list_tickets()] == ["Store one problem"]
        assert [t["summary"] for t in two.list_tickets()] == ["Store two problem"]

        # Refund counters are per store too: both start at RF-0001
        assert one.issue_refund("QB-1001", "F-102", "damaged")["refund_id"] == "RF-0001"
        assert two.issue_refund("QB-1001", "F-102", "damaged")["refund_id"] == "RF-0001"
        assert [r["refund_id"] for r in one.list_refunds()] == ["RF-0001"]
        assert [r["refund_id"] for r in two.list_refunds()] == ["RF-0001"]

    def test_ticket_and_refund_records_have_contract_fields(self):
        """Contract (TECH-REQUIREMENTS section 4): the listed records expose
        exactly the agreed fields, and callers cannot mutate store state."""
        from copilot.store import Store

        store = make_store()
        store.create_ticket("Check the fields", "refund", "high", "QB-2004")
        store.issue_refund("QB-2004", "F-102", "damaged")

        ticket = store.list_tickets()[0]
        assert set(ticket) == {"ticket_id", "summary", "category",
                               "priority", "order_id"}
        refund = store.list_refunds()[0]
        assert set(refund) == {"refund_id", "order_id", "sku", "reason", "amount"}
        # Fresh dicts each call: mutating the result must not touch the store
        ticket["summary"] = "tampered"
        assert store.list_tickets()[0]["summary"] == "Check the fields"
