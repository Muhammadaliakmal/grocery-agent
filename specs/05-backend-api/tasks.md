# Tasks: Backend API (bonus 3)

- Plan: specs/05-backend-api/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (B1, B13): Write health and app-factory tests with an injected fake model and temp log path; app starts with no key | Files: `tests/test_api.py` | Done when: tests run and fail
- [x] 2 (B1, B2): Add FastAPI, uvicorn and httpx dependencies; build `create_app` with `/api/health` and `/api/chat` returning reply, tool steps, thread id and pending approval | Files: `pyproject.toml`, `copilot/api.py` | Done when: task 1 tests pass
- [x] 3 (B3, B4): Write and pass tests for per-thread memory, chat isolation and blocked messages returning the G3 reply without calling the model | Files: `tests/test_api.py`, `copilot/api.py` | Done when: B3/B4 tests pass
- [x] 4 (B5, B6): Write and pass refund approval tests: pause returns pending approval with no refund stored, approve pays and logs, reject logs reason and pays nothing | Files: `tests/test_api.py`, `copilot/api.py` | Done when: approval tests pass
- [x] 5 (B7): Write and pass approval validation tests (no pending, wrong decision count, unknown type, unknown thread) | Files: `tests/test_api.py`, `copilot/api.py` | Done when: validation tests pass
- [x] 6 (B8): Add logs summary, recent (capped) and staff overview endpoints and tests | Files: `copilot/api.py`, `tests/test_api.py` | Done when: B8 test passes
- [x] 7 (B9, B10): Add clear 503 for missing settings, friendly apology + error log for model failure, and tests | Files: `copilot/api.py`, `tests/test_api.py` | Done when: B9/B10 tests pass
- [x] 8 (B11, B12): Serve built frontend when present, set CORS origins from `FRONTEND_ORIGINS`, mask pending approval details, and test both | Files: `copilot/api.py`, `tests/test_api.py` | Done when: B11/B12 tests pass
- [x] 9 (Deploy): Add `Dockerfile` and `.dockerignore`, honour `$PORT`, verify `/api/health`, update README deployment section | Files: `Dockerfile`, `.dockerignore`, `README.md` | Done when: container builds/serves and docs explain single-service and split deployment
- [x] Last: run `uv run pytest`, set the spec status to Done, commit on the bonus branch | Done when: all tests are green and nothing from `.gitignore` is committed
