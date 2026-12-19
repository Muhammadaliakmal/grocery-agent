# Tasks: Ticket triage (bonus 1)

- Plan: specs/04-triage/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (R19): Write the structured shape and call tests - exact fields and allowed values, one `with_structured_output` call, PII masked before the model | Files: `tests/test_triage.py`, `tests/fakes.py` | Done when: the tests run and fail
- [x] 2 (R19): Build `TicketTriage` and `triage_message(text, model)` | Files: `copilot/triage.py` | Done when: task 1 tests pass
- [x] 3 (R20): Write the order-ID tests - model ID normalised, missing/invalid ID taken from the message (`QB 1017`, `#qb-1009`), none when absent | Files: `tests/test_triage.py` | Done when: the tests run and fail
- [x] 4 (R21, R22): Write the priority tests - all safety words whole-word urgent + human, `shocked` is not `shock`, legal words raise to at least high, urgent never lowered | Files: `tests/test_triage.py` | Done when: the tests run and fail
- [x] 5 (R20-R22): Build `apply_priority_rules(triage, text)` order-ID fallback, whole-word safety/legal patterns and priority ranking | Files: `copilot/triage.py` | Done when: tasks 3-4 tests pass
- [x] 6 (R23): Write the summary tests - one line, masked, 120-char cap, blank summary falls back to masked message; then build the summary rules | Files: `tests/test_triage.py`, `copilot/triage.py` | Done when: R23 tests pass
- [x] 7 (CLI): Write the `triage` command tests - prints the result, clear error for missing settings and empty message; build the command | Files: `tests/test_triage.py`, `copilot/cli.py` | Done when: CLI tests pass
- [x] 8 (Eval): Score triage categories for the 12 support cases in `evals/run_evals.py` and report them in `evals/results.md` | Files: `evals/run_evals.py`, `tests/test_evals.py` | Done when: triage eval test passes
- [x] Last: run `uv run pytest`, set the spec status to Done, commit on the bonus branch | Done when: all tests are green and nothing from `.gitignore` is committed
