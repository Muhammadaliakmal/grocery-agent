# Tasks: Support chat agent and logs

- Plan: specs/02-agent-logs/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [ ] 1 (S6, S7): Build `tests/fakes.py` — `FakeChatModel` with scripted text / tool-call replies, records every messages list, `bind_tools`, scripted structured output for the bonus. Then add the setup test: fake model works inside `create_agent` and calls one tool | Files: `tests/fakes.py`, `tests/test_setup.py` | Done when: the test passes
- [ ] 2 (S4, R29): Write the `get_model` tests — model built from settings with retries and rate limiter and no temperature; missing key or model name stops with a clear error naming the setting; bad `REQUESTS_PER_MINUTE` stops clearly | Files: `tests/test_setup.py` | Done when: the tests run and fail
- [ ] 3 (S4, S5, R29): Build `get_model()` and the `python -m copilot.config` real-call check | Files: `copilot/config.py` | Done when: task 2 tests pass
- [ ] 4 (L1–L4): Write the `log_event` tests — JSON Lines, folder created, `time`/`level`/`event`/`thread_id`, PII masked at top level and inside dicts/lists, `text` cut 500 (200 for guardrail blocks), API key never logged | Files: `tests/test_logs.py` | Done when: the tests run and fail
- [ ] 5 (L1–L4): Build `log_event()` | Files: `copilot/logs.py` | Done when: task 4 tests pass
- [ ] 6 (L3, L6, L7): Write the `summarize_logs` tests — eight exact counts, approve + auto both approved, rejected, tool errors, blocked both kinds, errors by level, missing file all zeros, event keys/levels from L3 | Files: `tests/test_logs.py` | Done when: the tests run and fail
- [ ] 7 (L3, L6, L7): Build `summarize_logs()` | Files: `copilot/logs.py` | Done when: task 6 tests pass
- [ ] 8 (R24): Write the tool tests — `TOOL_NAMES` exact, built agent exposes exactly 5 tools, each tool calls its store method and returns text (order found / "not found", products, refund check, refund issue, ticket) | Files: `tests/test_agent.py` | Done when: the tests run and fail
- [ ] 9 (R24, R25): Build `TOOL_NAMES`, the 5 tools, the instructions (policies + behaviour rules) and `build_agent()` (uses the passed model, own `InMemorySaver` when none given) | Files: `copilot/agent.py` | Done when: task 8 tests pass
- [ ] 10 (R25, R26, R28, L5): Write the agent behaviour tests — instructions reach the model, memory within a chat, isolation between chats and between two agents, tool error converted and chat continues, `tool_call` logged with tool/masked args/ok/ms plus an `error` line on failure | Files: `tests/test_agent.py`, `tests/test_logs.py` | Done when: the tests run and fail
- [ ] 11 (R25, R26, R28, L5): Build `_LoggingMiddleware` and wire `ToolErrorMiddleware` in `build_agent()` in the planned order | Files: `copilot/agent.py` | Done when: task 10 tests pass
- [ ] 12 (R27, R28, L8): Write the CLI tests — streaming shows tool steps before the reply, `new` starts a fresh chat, `exit` stops, blank input ignored, errors apologise and continue, `logs` prints the summary, `logs --last N` prints readable lines, missing log handled | Files: `tests/test_agent.py` | Done when: the tests run and fail
- [ ] 13 (R27, L8): Build `copilot/cli.py` — `chat`, `logs`, `logs --last N` commands | Files: `copilot/cli.py` | Done when: task 12 tests pass
- [ ] Last: run `uv run pytest`, set the spec status to Done, commit the feature on `feature/02-agent-logs` | Done when: all tests are green and nothing from `.gitignore` is committed
