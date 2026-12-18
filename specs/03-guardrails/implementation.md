# Implementation: Guardrails and evals

- Spec: specs/03-guardrails/spec.md
- Plan: specs/03-guardrails/plan.md
- Tasks: specs/03-guardrails/tasks.md
- Status: In progress

> This file tracks the real state of implementation. Tick items only when verified.
> Update the progress log after every completed task.

## 1. Build order (from tasks.md — update as you go)
| # | Task | Rules | State |
|---|---|---|---|
| 1–2 | `check_input()` + `pii_matches()` (tests → code) | G1, G2 | todo |
| 3–5 | Blocked messages, G4 flagging, G5 instructions, PII middleware (tests → code) | G3–G5, G7 | todo |
| 6–7 | G6 leak check + G7 output masking + mixed 3-strike test | G4, G6, G7 | todo |
| 8–9 | HITL approval + approval logging | G8, L6 | todo |
| 10–11 | Model call limit + tool call limit | G9 | todo |
| 12–13 | CLI approval loop + G10 test | G8, G10 | todo |
| 14–15 | Eval runner + tests | G11, G12 | todo |
| 16 | Real-model evals → `evals/results.md` | G11, G12 | todo |
| Last | Full pytest, spec → Done, feature branch commit | — | todo |

## 2. Environment notes
- Branch `feature/03-guardrails` created from `feature/02-agent-logs` (61 tests green at start).
- `.env` currently has no `GOOGLE_API_KEY`, so real-model evals depend on the key being filled in.
- Planned middleware order: `[_LoggingMiddleware, _GuardrailMiddleware, _R5PIIMiddleware, _LoggingHumanInTheLoopMiddleware, _PoliteModelCallLimitMiddleware, _PoliteToolCallLimitMiddleware, ToolErrorMiddleware]`.

## 3. Progress log
- 2026-12-18: implementation.md created; spec, plan and tasks written from CLIENT-BRIEF.md Feature 3 (G1–G12) and TECH-REQUIREMENTS.md sections 4–7 and 9.
