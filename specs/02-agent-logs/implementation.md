# Implementation: Support chat agent and logs

- Spec: specs/02-agent-logs/spec.md
- Plan: specs/02-agent-logs/plan.md
- Tasks: specs/02-agent-logs/tasks.md
- Status: Done

> This file tracks the real state of implementation. Tick items only when verified.
> Update the progress log after every completed task.

## 1. Build order (from tasks.md — update as you go)
| # | Task | Rules | State |
|---|---|---|---|
| 1 | `tests/fakes.py` + fake-model-in-agent setup test | S6, S7 | done |
| 2–3 | `get_model()` + config check (tests → code) | S4, S5, R29 | done |
| 4–5 | `log_event()` (tests → code) | L1–L4 | done |
| 6–7 | `summarize_logs()` (tests → code) | L3, L6, L7 | done |
| 8–9 | Tools, instructions, `build_agent()` (tests → code) | R24, R25 | done |
| 10–11 | Logging middleware + tool error handling (tests → code) | R25, R26, R28, L5 | done |
| 12–13 | CLI `chat`, `logs`, `logs --last N` (tests → code) | R27, L8 | done |
| Last | Full pytest, spec → Done, feature branch | — | done |

## 2. Environment notes
- Feature 1 tests stay green and need no `.env` / key.
- Feature 2 tests use `tests/fakes.py` and `tmp_path` for logs; only `python -m copilot.config` makes a real call (S5).
- Middleware order (Feature 2): `[_LoggingMiddleware, ToolErrorMiddleware]`; Feature 3 will insert guardrails into this list.
- `python -m copilot.config` with a missing setting prints `Configuration error: ...` and exits 1 (no traceback); with a real key it makes one call and prints the reply (S5).
- `FakeChatModel` is a `BaseChatModel` subclass: scripted replies via `text(...)` / `tool_call(...)`, records `seen` message lists and `bound_tools`, supports `bind_tools` and `with_structured_output` (for Feature 3/bonus).

## 3. Progress log
- 2026-12-18: implementation.md created; spec, plan and tasks written from CLIENT-BRIEF.md Feature 2 and TECH-REQUIREMENTS.md sections 4–6. Branch `feature/02-agent-logs` from the Feature 1 tip.
- 2026-12-18: tasks 1–3 done — `tests/fakes.py`, fake-model-in-agent setup test, `get_model()` + `python -m copilot.config` startup check. Setup tests: 7 passed. Commit `37f7c0c`.
- 2026-12-18: tasks 4–7 done — `copilot/logs.py` (`log_event`, `summarize_logs`) with tests for L1–L4, L6, L7. Logs tests: 7 passed. Commit `d92cd95`.
- 2026-12-18: tasks 8–11 done — `copilot/agent.py`: `TOOL_NAMES`, five store-backed tools, policy instructions (R25), `_LoggingMiddleware` (message_in/tool_call/message_out), `ToolErrorMiddleware` on_error (apology + ticket offer, error line), `InMemorySaver` memory. Tests: R24–R28, L5 passed (57 total). Commit `dabe741`.
- 2026-12-18: tasks 12–13 done — `copilot/cli.py`: `run_chat` (streamed tool steps, reply after run, `new`/`exit`/blank, error apology), `show_logs`, `format_log_line`, `main` for `chat` / `logs` / `logs --last N`. Full suite: **61 passed** (setup 7, store 35, logs 9, agent 10).
- 2026-12-18: Last step — tasks ticked, spec status Done, committed on `feature/02-agent-logs`.
