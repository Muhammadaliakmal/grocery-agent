# Implementation: Store tools and privacy

- Spec: specs/01-store-tools/spec.md
- Plan: specs/01-store-tools/plan.md
- Tasks: specs/01-store-tools/tasks.md
- Status: **Done** — all 16 tasks + Last complete, 38 tests green

> This file tracks the real state of implementation. Tick items only when verified.
> Update the progress log after every completed task.

## 1. Installation checklist (task 1 — must pass before any code)
- [x] Python 3.12+ available (`python --version`) → system 3.14, so uv installed **3.13.15** (S1 allows only 3.12/3.13)
- [x] uv installed (`uv --version`) → uv 0.12.3
- [x] Project initialized: `pyproject.toml` + `uv.lock` (`requires-python = ">=3.12,<3.14"` to keep 3.14 out)
- [x] Packages: `langchain 1.7.0`, `langgraph 1.3.4`, `langchain-google-genai 4.6.0`, `python-dotenv 1.2.4` + dev `pytest 9.2.0`
- [x] Folders exist: `copilot/`, `tests/`, `evals/`, `specs/`, `logs/`, `.github/`, `data/`
- [x] `.env` created from `.env.example` (`STORE_TODAY=2026-12-21`; `GOOGLE_API_KEY` still empty — fill in before Feature 2)
- [x] `.gitignore` covers `.env`, `logs/`, `.venv/`, `__pycache__/`, `.pytest_cache/` — verified with `git check-ignore`
- [x] `uv run pytest` runs (0 tests collected, expected before task 2)

## 2. Environment check (no key needed for Feature 1)
- `uv run python -m copilot.config` → only needed from Feature 2 onward (`get_model()`), requires the real key
- Feature 1 tests must pass **without** `.env` and without any API key

## 3. Build order (from tasks.md — update as you go)
| # | Task | Rules | State |
|---|---|---|---|
| 1 | Project setup / installation | S1–S3 | **done** |
| 2 | Setup tests (data loads, settings from env) | S7 | **done** |
| 3 | `store_today()` | S4 | **done** |
| 4–5 | `normalize_order_id()` (tests → code) | R1 | **done** |
| 6–7 | `mask_pii()` (tests → code) | R5 | **done** |
| 8–9 | `Store` + `get_order()` (tests → code) | R2–R4, R18 | **done** |
| 10 | `find_products()` (tests + code) | R6 | **done** |
| 11–12 | `check_refund()` (tests → code) | R7–R13 | **done** |
| 13–14 | `issue_refund()` (tests → code) | R13–R14 | **done** |
| 15–16 | `create_ticket()` + lists (tests → code) | R15–R18 | **done** |
| Last | Full pytest, spec → Done, feature branch | — | **done** |

## 4. Rules that apply during implementation
- Tests first: write the failing tests of a task, then the code (AGENTS.md §4, §9).
- Exact contract names from TECH-REQUIREMENTS §4 — the hidden tests use them.
- No globals holding data; no model creation except `config.get_model()` (Feature 2).
- Docstrings on every function; comment the tricky parts with their rule number.
- `uv run pytest` must be green before a task is ticked.
- One task at a time, then stop and report (AGENTS.md §4).

## 5. Progress log
- 2026-12-17: implementation.md created; spec, plan and tasks approved by review; installation started.
- 2026-12-17: task 1 (installation) complete — uv 0.12.3, Python 3.13.15 (venv pinned via `requires-python = ">=3.12,<3.14"`), all packages installed, folders created, `.env` made, secrets verified ignored, `uv run pytest` runs with 0 tests. Not yet committed.
- 2026-12-17: tasks 2–3 done (TDD cycle) — `tests/test_setup.py` written first (settings test failed: `ModuleNotFoundError`), then `copilot/config.py::store_today()` built with a clear error when `STORE_TODAY` is missing. Result: 2 passed. Branch `feature/01-store-tools`.
- 2026-12-17: tasks 4–5 done (TDD cycle) — R1 tests written first (failed: `No module named 'copilot.store'`), then `normalize_order_id()` built with a strict `^qb-?\d{4}$` check so `QB-100`/`QB-10011` stay rejected. Result: 6 passed.
- 2026-12-17: tasks 6–7 done (TDD cycle) — R5 tests written first (3 failed: `No module named 'copilot.safety'`), then `mask_pii()` built in `copilot/safety.py` with CARD→PHONE→CNIC→EMAIL order and digit-boundary guards on the phone pattern. Result: 9 passed.
- 2026-12-17: tasks 8–9 done (TDD cycle) — `get_order` tests written first (4 failed: `cannot import name 'Store'`), then the `Store` class built: data loaded once per instance, items joined with products.json, phone masked to `0300-*****67` (R3), notes masked with R5 labels (R4), fresh dict per call so callers can't mutate store data. Result: 13 passed.
- 2026-12-17: task 10 done (tests + code) — R6 tests written first (3 failed: no `find_products`), then `find_products()` built: case-insensitive partial match on name/SKU, catalogue order, hard cap at 5, empty/blank search → `[]`. Tests use real data ("kg" matches 6 names → capped at 5). Result: 16 passed.
- 2026-12-17: tasks 11–12 done (TDD cycle) — 12 refund tests written first (all failed), then `check_refund()` built with strict validation order R7→R8→R9→R10→R11→R13 and amount R12. Added `tests/conftest.py` (autouse `STORE_TODAY` pin) so tests never depend on a local `.env`, and a `make_store` temp-data factory for exact day boundaries. Two test bugs found and fixed on the way (fixture called directly; positive R8 case used a day-7 order). Result: 28 passed.
- 2026-12-17: tasks 13–14 done (TDD cycle) — 3 issue_refund tests written first (all failed: no method), then `issue_refund()` built: re-runs `check_refund` from scratch (R14), counter advances only on success so refused attempts burn no number, record stored with the five contract fields. Result: 31 passed.
- 2026-12-17: tasks 15–16 done (TDD cycle) — 6 ticket tests written first (all failed: no `create_ticket`), then `create_ticket()` built (R15 summary 1–200 after trim, R16 closed category/priority lists, R15 order must exist normalized via `normalize_order_id`, counter only advances on success) plus `list_tickets()` / `list_refunds()` returning fresh dicts with the five contract fields each. Added the third setup test (`STORE_TODAY` missing → clear `RuntimeError`) to meet the AGENTS.md minimum of 3. Result: 38 passed.
- 2026-12-17: Last step done — full `uv run pytest` green (38 passed, 0 failed, 0 skipped: setup 3, store 35), tasks.md ticked, spec status set to **Done**, feature committed on `feature/01-store-tools`.
