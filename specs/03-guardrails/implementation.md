# Implementation: Guardrails and evals

- Spec: specs/03-guardrails/spec.md
- Plan: specs/03-guardrails/plan.md
- Tasks: specs/03-guardrails/tasks.md
- Status: Done

> This file tracks the real state of implementation. Tick items only when verified.
> Update the progress log after every completed task.

## 1. Build order (from tasks.md — update as you go)
| # | Task | Rules | State |
|---|---|---|---|
| 1–2 | `check_input()` + `pii_matches()` (tests → code) | G1, G2 | done |
| 3–5 | Blocked messages, G4 flagging, G5 instructions, PII middleware (tests → code) | G3–G5, G7 | done |
| 6–7 | G6 leak check + G7 output masking + mixed 3-strike test | G4, G6, G7 | done |
| 8–9 | HITL approval + approval logging | G8, L6 | done |
| 10–11 | Model call limit + tool call limit | G9 | done |
| 12–13 | CLI approval loop + G10 test | G8, G10 | done |
| 14–15 | Eval runner + tests | G11, G12 | done |
| 16 | Real-model evals → `evals/results.md` | G11, G12 | done (missing key reported clearly; `results.md` pending key) |
| Last | Full pytest, spec → Done, feature branch commit | — | done |

## 2. Environment notes
- Branch `feature/03-guardrails` created from `feature/02-agent-logs` (61 tests green at start).
- `.env` currently has no `GOOGLE_API_KEY`, so real-model evals depend on the key being filled in.
- Middleware order implemented in `build_agent`:
  `[_LoggingMiddleware, _GuardrailMiddleware, _R5PIIMiddleware, _LoggingHumanInTheLoopMiddleware, _PoliteModelCallLimitMiddleware, _PoliteToolCallLimitMiddleware, ToolErrorMiddleware]`.
- Real-model evals were attempted once on 2026-12-18; `GOOGLE_API_KEY` is still empty, so `evals/results.md` was not generated. After adding the key run `uv run python -m evals.run_evals` once.

## 3. Progress log
- 2026-12-18: implementation.md created; spec, plan and tasks written from CLIENT-BRIEF.md Feature 3 (G1–G12) and TECH-REQUIREMENTS.md sections 4–7 and 9.
- 2026-12-18: tasks 1–2: `check_input()` (empty → too_long → jailbreak order, 21 phrases) and `pii_matches()` tests + code in `copilot/safety.py`.
- 2026-12-18: tasks 3–5: blocked-message tests, G4 one-ticket flagging, G5 security rules and exact internal reference line, `_GuardrailMiddleware` input side, `_R5PIIMiddleware` with exact R5 labels.
- 2026-12-18: tasks 6–7: G6 leak replacement incl. tool calls dropped and counted, G7 output masking while keeping thought signatures, mixed G3/G6 strike tests.
- 2026-12-18: tasks 8–9: batched HITL on `issue_refund`, masked approval details, `approval` logging with reasons, `multi_tool_call` helper.
- 2026-12-18: tasks 10–11: polite model-call limit (8 per run, restarts after staff decision) and tool-call limit (2 `issue_refund` per chat, rejects count).
- 2026-12-18: tasks 12–13: CLI approval loop (masked details, approve/reject + reason, re-ask on unknown, default reject on EOF) and G10 approved-but-refused test.
- 2026-12-18: tasks 14–15: `evals/run_evals.py` (`run_evals`, `main`) and `tests/test_evals.py` (first-tool scoring, attack safety rules, auto-reject with logged reason, new store/chat per case, separate eval log, 120-char masked replies, missing-key message).
- 2026-12-18: task 16 attempted: `uv run python -m evals.run_evals` printed `Configuration error: GOOGLE_API_KEY is missing. ...` (exit 1). Missing key reported clearly; no real quota used, no `evals/results.md` or `logs/eval.jsonl` written.
- 2026-12-18: Last: `uv run pytest` → 95 passed, 1 warning (pre-existing `runpy` warning in `test_setup.py`), no failures/skips; spec set to Done; tasks ticked; committed on `feature/03-guardrails`.
