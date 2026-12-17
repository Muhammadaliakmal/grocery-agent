# Tasks: Store tools and privacy

- Plan: specs/01-store-tools/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (S1–S3): Set up the Python project — `uv init`, add `langchain langgraph langchain-google-genai python-dotenv`, `uv add --dev pytest`, create the folders from TECH-REQUIREMENTS §2, confirm `.env.example` and `.gitignore` cover secrets | Files: `pyproject.toml`, `uv.lock`, `.env` | Done when: `uv sync` works and `uv run pytest` runs (0 tests collected is fine)
- [x] 2 (S7): Write the setup tests — `data/orders.json` loads with 25 orders, `data/products.json` loads with 20 products, `store_today()` reads `STORE_TODAY` from the environment | Files: `tests/test_setup.py` | Done when: the tests run and fail
- [x] 3 (S4): Build `store_today()` in `copilot/config.py` (no model yet — that is Feature 2) | Files: `copilot/config.py` | Done when: task 2 tests pass
- [x] 4 (R1): Write the normalization tests — `qb1001`, `QB 1001`, `#qb-1001` → `QB-1001`; `1001`, `QB-100`, `hello`, `QB-10011` → not an order ID | Files: `tests/test_store.py` | Done when: the tests run and fail
- [x] 5 (R1): Build `normalize_order_id(text)` | Files: `copilot/store.py` | Done when: task 4 tests pass
- [x] 6 (R5): Write the masking tests — `[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]` labels exactly; `QB-1001` and prices unchanged | Files: `tests/test_store.py` | Done when: the tests run and fail
- [x] 7 (R5): Build `mask_pii(text)` in `copilot/safety.py` | Files: `copilot/safety.py` | Done when: task 6 tests pass
- [x] 8 (R2–R4): Write the `get_order` tests — all fields present, items joined with name/category and `line_total`, phone `0300-*****67`, note masked, unknown order → nothing | Files: `tests/test_store.py` | Done when: the tests run and fail
- [x] 9 (R2–R4, R18): Build `Store(data_dir, today)` with per-instance tickets/refunds and `get_order()` | Files: `copilot/store.py` | Done when: task 8 tests pass
- [x] 10 (R6): Write the `find_products` tests — case-insensitive partial name and SKU, max 5, price + `in_stock`, empty search → `[]`. Then build `find_products(query)` | Files: `tests/test_store.py`, `copilot/store.py` | Done when: `test_R6a`, `test_R6b`, `test_R6c` pass
- [ ] 11 (R7–R13): Write the `check_refund` tests — delivered only, SKU membership, reason spelling, category matrix (R10 a/b/c), day limits (R11 a–d, incl. day 0 and a month boundary), amount = qty × price, no delivery fee | Files: `tests/test_store.py` | Done when: the tests run and fail
- [ ] 12 (R7–R13): Build `check_refund(order_id, sku, reason)` in validation order R7→R8→R9→R10→R11→R13, amount per R12 | Files: `copilot/store.py` | Done when: task 11 tests pass
- [ ] 13 (R13, R14): Write the `issue_refund` tests — re-checks every rule itself, `RF-0001`/`RF-0002` sequential, refused attempt consumes no number, second refund of the same line refused | Files: `tests/test_store.py` | Done when: the tests run and fail
- [ ] 14 (R14): Build `issue_refund(order_id, sku, reason)` — full re-validation first, then append | Files: `copilot/store.py` | Done when: task 13 tests pass
- [ ] 15 (R15–R17, R18): Write the ticket tests — summary 200 ok / 201 refused / empty refused, order must exist, category and priority enumerated, `T-0001` sequential, two stores share nothing | Files: `tests/test_store.py` | Done when: the tests run and fail
- [ ] 16 (R15–R17, R18): Build `create_ticket()`, `list_tickets()`, `list_refunds()` | Files: `copilot/store.py` | Done when: task 15 tests pass
- [ ] Last: run `uv run pytest`, set the spec status to Done, commit the feature on its own branch | Done when: all tests are green and nothing from `.gitignore` is committed
