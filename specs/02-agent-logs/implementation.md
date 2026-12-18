# Implementation: Support chat agent and logs

- Spec: specs/02-agent-logs/spec.md
- Plan: specs/02-agent-logs/plan.md
- Tasks: specs/02-agent-logs/tasks.md
- Status: In progress (task 1 next)

> This file tracks the real state of implementation. Tick items only when verified.
> Update the progress log after every completed task.

## 1. Build order (from tasks.md — update as you go)
| # | Task | Rules | State |
|---|---|---|---|
| 1 | `tests/fakes.py` + fake-model-in-agent setup test | S6, S7 | not started |
| 2–3 | `get_model()` + config check (tests → code) | S4, S5, R29 | not started |
| 4–5 | `log_event()` (tests → code) | L1–L4 | not started |
| 6–7 | `summarize_logs()` (tests → code) | L3, L6, L7 | not started |
| 8–9 | Tools, instructions, `build_agent()` (tests → code) | R24, R25 | not started |
| 10–11 | Logging middleware + tool error handling (tests → code) | R25, R26, R28, L5 | not started |
| 12–13 | CLI `chat`, `logs`, `logs --last N` (tests → code) | R27, L8 | not started |
| Last | Full pytest, spec → Done, feature branch | — | not started |

## 2. Environment notes
- Feature 1 tests must stay green and need no `.env` / key.
- Feature 2 tests use `tests/fakes.py` and `tmp_path` for logs; only `python -m copilot.config` makes a real call (S5).
- Middleware order (Feature 2): `[LoggingMiddleware, ToolErrorMiddleware]`; Feature 3 will insert guardrails into this list.

## 3. Progress log
- 2026-12-18: implementation.md created; spec, plan and tasks written from CLIENT-BRIEF.md Feature 2 and TECH-REQUIREMENTS.md sections 4–6. Branch `feature/02-agent-logs` from the Feature 1 tip.
