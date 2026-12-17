# Plan: Store tools and privacy

- Spec: specs/01-store-tools/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Plain Python only, no AI in this feature: one `Store` class reads the JSON data once at start and owns every business rule (R1–R18) in code. Privacy (R3–R5) lives in one small `mask_pii` helper that both `get_order` and (later) the logs reuse. Write the tests for each acceptance criterion first, then build the functions one by one in rule order: normalize → lookup → search → refund check → refund issue → tickets. The model, agent, CLI and guardrail input check belong to Features 2 and 3 and are not built here.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/store.py` | new | `normalize_order_id()` + `Store` class: `get_order`, `find_products`, `check_refund`, `issue_refund`, `create_ticket`, `list_tickets`, `list_refunds` |
| `copilot/safety.py` | new | `mask_pii()` for R3–R5. (`check_input()` arrives in Feature 3, not here.) |
| `copilot/config.py` | new | `store_today()` reading `STORE_TODAY`. (`get_model()` arrives in Feature 2.) |
| `tests/test_store.py` | new | tests for R1–R18 (acceptance criteria of the spec) |
| `tests/test_setup.py` | new | data files load (25 orders, 20 products); settings read from environment |

## 3. Data
Read once at `Store.__init__`, kept on the instance — never global (contract: no globals). Order items are joined with products at load time, because `orders.json` items have only `sku, qty, price`.

Input (`data/orders.json`):
```json
{"order_id": "QB-1001", "customer_name": "Ayesha Siddiqui", "phone": "0300-1234567",
 "area": "Gulshan-e-Iqbal", "note": "", "status": "delivered",
 "placed_on": "2026-12-19", "delivered_on": "2026-12-20",
 "items": [{"sku": "F-102", "qty": 2, "price": 260}], "delivery_fee": 150, "total": 3020}
```

`get_order("qb1001")` returns (phone and note already masked):
```json
{"order_id": "QB-1001", "customer_name": "Ayesha Siddiqui", "phone": "0300-*****67",
 "area": "Gulshan-e-Iqbal", "note": "", "status": "delivered",
 "placed_on": "2026-12-19", "delivered_on": "2026-12-20",
 "items": [{"sku": "F-102", "name": "Fresh milk (1 litre)", "category": "fresh",
            "qty": 2, "price": 260, "line_total": 520}],
 "delivery_fee": 150, "total": 3020}
```

Product (`find_products` result item): `{"sku": "F-102", "name": "Fresh milk (1 litre)", "category": "fresh", "price": 260, "in_stock": true}`

Per-store state, starting empty (R18): `tickets = []`, `refunds = []` with counters for `T-0001` / `RF-0001`.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `normalize_order_id(text)` | any text | `"QB-1001"` or `None` | R1 |
| `mask_pii(text)` | text | same text with `[PHONE]` `[CNIC]` `[EMAIL]` `[CARD]` | R5 (used by R3, R4) |
| `store_today()` | — | `"2026-12-21"` from env | date source for R11 |
| `Store(data_dir="data", today=None)` | folder, date | a store with its own tickets/refunds | R18 |
| `store.get_order(order_id)` | ID in any form | order dict (phone/note masked, items joined) or `None` | R2, R3, R4 |
| `store.find_products(query)` | text | list ≤ 5 of product dicts, or `[]` | R6 |
| `store.check_refund(order_id, sku, reason)` | ID, SKU, reason | `{"eligible": bool, "amount": int, "message": str}` | R7–R13 |
| `store.issue_refund(order_id, sku, reason)` | ID, SKU, reason | `{"ok": True, "refund_id": "RF-0001", "amount": int}` or `{"ok": False, "error": str}` — re-runs every check first, refused attempts consume no number | R14 |
| `store.create_ticket(summary, category, priority, order_id=None)` | 4 fields | `{"ok": True, "ticket_id": "T-0001"}` or `{"ok": False, "error": str}` | R15–R17 |
| `store.list_tickets()` / `store.list_refunds()` | — | list of dicts for this store only | R18 |

Reason validation order in `check_refund`: status (R7) → SKU in order (R8) → reason allowed (R9) → reason fits category (R10) → day limit (R11) → already refunded (R13). Amount = qty × price (R12), delivery fee never added.

## 5. Screens
None in this feature. The terminal chat (`cli.py`) comes with Feature 2. This feature is verified by tests only.

## 6. Test plan
All tests in `tests/test_store.py` unless noted; they use `tmp_path` copies or the real `data/` folder read-only, never the network, never `.env`.

| Test name | Checks criterion | Test file |
|---|---|---|
| test_setup_data_loads_25_orders_20_products | S7 | tests/test_setup.py |
| test_setup_settings_come_from_env | S7 | tests/test_setup.py |
| test_R1a_qb1001_normalizes | R1-a | tests/test_store.py |
| test_R1b_qb_space_1001_normalizes | R1-b | tests/test_store.py |
| test_R1c_hash_prefix_normalizes | R1-c | tests/test_store.py |
| test_R1d_junk_is_not_an_order_id | R1-d | tests/test_store.py |
| test_R2a_order_lookup_returns_all_fields | R2-a | tests/test_store.py |
| test_R2b_unknown_order_returns_nothing | R2-b | tests/test_store.py |
| test_R3a_phone_is_masked_to_first4_last2 | R3-a | tests/test_store.py |
| test_R4a_note_personal_data_is_masked | R4-a | tests/test_store.py |
| test_R5a_pii_labels_are_exact | R5-a | tests/test_store.py |
| test_R5b_order_ids_and_prices_unchanged | R5-b | tests/test_store.py |
| test_R6a_search_is_case_insensitive | R6-a | tests/test_store.py |
| test_R6b_search_by_sku | R6-b | tests/test_store.py |
| test_R6c_empty_search_finds_nothing | R6-c | tests/test_store.py |
| test_R7a_only_delivered_orders_refundable | R7-a | tests/test_store.py |
| test_R8a_sku_case_insensitive_membership | R8-a | tests/test_store.py |
| test_R9a_reason_spaces_and_caps_accepted | R9-a | tests/test_store.py |
| test_R10a_expired_only_for_fresh_grocery | R10-a | tests/test_store.py |
| test_R10b_changed_mind_household_ok_expired_no | R10-b | tests/test_store.py |
| test_R10c_not_working_electronics_only | R10-c | tests/test_store.py |
| test_R11a_fresh_day_1_is_in_time | R11-a | tests/test_store.py |
| test_R11b_fresh_day_7_is_too_late | R11-b | tests/test_store.py |
| test_R11c_grocery_day_7_is_in_time | R11-c | tests/test_store.py |
| test_R11d_grocery_day_8_is_too_late | R11-d | tests/test_store.py |
| test_R12a_amount_is_qty_times_price_no_fee | R12-a | tests/test_store.py |
| test_R13a_same_line_refunded_only_once | R13-a | tests/test_store.py |
| test_R14a_refused_refund_uses_no_number | R14-a | tests/test_store.py |
| test_R14b_refund_numbers_sequential | R14-b | tests/test_store.py |
| test_R15a_summary_length_200_ok_201_refused | R15-a | tests/test_store.py |
| test_R15b_ticket_order_must_exist | R15-b | tests/test_store.py |
| test_R16a_category_priority_enumerated | R16-a | tests/test_store.py |
| test_R17a_ticket_numbers_sequential | R17-a | tests/test_store.py |
| test_R18a_two_stores_share_nothing | R18-a | tests/test_store.py |

Minimum for this feature: setup 2 + store 30 (contract asks store ≥ 18 overall — met).

## 7. Risks
- **Item join fails:** an order references a SKU missing from `products.json` → keep the SKU, leave name/category empty, never crash. Add a defensive test.
- **Off-by-one on the day limit:** day 0 = delivery day; fresh allows day 1 only. Test day 0, day 1, day 7, day 8, and a month boundary (delivered 2026-11-30, checked 2026-12-07/08).
- **Masking eats real data:** an over-eager pattern could rewrite `QB-1001` or a price → guarded by `test_R5b`, patterns match only phone/CNIC/email/card shapes.
- **Normalization over-matches:** `QB-10011` (5 digits) or `QB-100` must stay rejected → part of R1-d test.
- **Data file missing or malformed:** raise a clear error naming the file; the setup test loads both files so breakage is caught immediately.
- **Refund state lost between checks:** `check_refund` then `issue_refund` must both run all rules (R14) — `issue_refund` re-validates from scratch instead of trusting the earlier answer.
