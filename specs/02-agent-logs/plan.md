# Plan: Support chat agent and logs

- Spec: specs/02-agent-logs/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Build the chat stack bottom-up with tests first: a scriptable fake chat model so no test touches the network, the model settings (`get_model`), the log writer and summary, the agent (five store-backed tools, policy instructions, logging middleware, tool-error handling, in-memory chat memory), then the terminal CLI (`chat`, `logs`, `logs --last N`). LangChain 1.x only: `create_agent` and middleware; no model is ever created inside `agent.py`, `logs.py` or `cli.py` — they use the model passed in. Guardrails G1–G9 stay for Feature 3; the middleware list is shaped so they can be inserted without touching the tools or the logging.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/config.py` | changed | adds `get_model()` (S4) and the `python -m copilot.config` real-call check (S5); `store_today()` stays |
| `copilot/logs.py` | new | `log_event()` (L1–L4) and `summarize_logs()` (L7) |
| `copilot/agent.py` | new | `TOOL_NAMES`, the five tools, `_build_instructions()`, `_LoggingMiddleware`, `build_agent()` (R24–R29, L5) |
| `copilot/cli.py` | new | `chat`, `logs`, `logs --last N` commands (R27, L8) |
| `tests/fakes.py` | new | `FakeChatModel`: scripted text/tool-call replies, records every messages list, supports `bind_tools` and scripted structured output (S6) |
| `tests/test_setup.py` | changed | fake-model-in-agent test (S7), `get_model()` settings tests (S4, R29) |
| `tests/test_logs.py` | new | tests for L1–L4, L5, L6, L7 |
| `tests/test_agent.py` | new | tests for R24–R29, L5, CLI R27/L8 |

## 3. Data
One log line (TECH-REQUIREMENTS section 6), JSON object per line:
```json
{"time": "2026-12-21T14:05:09", "level": "INFO", "event": "tool_call", "thread_id": "3f2a...", "tool": "get_order", "args": {"order_id": "QB-1001"}, "ok": true, "ms": 2}
```
Key order written by `log_event`: `time`, `level`, `event`, `thread_id` (only when given), then the extra fields. `text` is masked first, then cut to 500 characters (200 for `guardrail_blocked`).

Fake model scripts (`tests/fakes.py`):
```python
model = FakeChatModel([
    tool_call("get_order", {"order_id": "QB-1001"}),   # AIMessage with tool_calls
    text("Order QB-1001 was delivered on 2026-12-20."),
])
model.seen          # one list of messages per model call, in order
model.bound_tools   # tool names the agent bound with bind_tools
```
- `FakeChatModel(structured=[...])` → `with_structured_output(schema)` hands out those objects (for the triage bonus).
- Running out of scripted replies raises a clear error instead of hanging.

Agent identity: LangGraph checkpointer state is keyed by `config["configurable"]["thread_id"]`. One chat = one thread id (`uuid4().hex`); `new` picks a fresh one. The checkpointer is `InMemorySaver` when the caller passes none, so each `build_agent` call owns its own memory — two agents share nothing (R26, R18 spirit).

Messages in one agent run (LangChain types): `SystemMessage` (instructions, first in the list the model sees), `HumanMessage`, `AIMessage` (tool calls), `ToolMessage` (result), `AIMessage` (final text).

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `get_model()` | env: `MODEL`, `GOOGLE_API_KEY`, `REQUESTS_PER_MINUTE` | chat model with `max_retries=3`, an `InMemoryRateLimiter` (rpm/60, bucket 1), temperature untouched; `RuntimeError` naming the setting when key/model/rate is bad | S4, R29 |
| `log_event(path, event, level="INFO", **fields)` | file path, event name, level, details | dict written as one JSON line: masked PII everywhere, `text` cut 500 (200 for `guardrail_blocked`), folder made, `thread_id` kept only when not None | L1–L4 |
| `summarize_logs(path)` | file path | dict with exactly `messages_in`, `messages_out`, `tool_calls`, `tool_errors`, `blocked`, `refunds_approved`, `refunds_rejected`, `errors`; all zeros for a missing file | L7 |
| `TOOL_NAMES` | — | `["get_order", "find_products", "check_refund", "issue_refund", "create_ticket"]` | R24 |
| `build_agent(model, store, checkpointer=None, log_path="logs/copilot.jsonl")` | chat model, store, optional checkpointer, log path | `create_agent` graph with the 5 tools, instructions, `[LoggingMiddleware, ToolErrorMiddleware]`, own `InMemorySaver` when checkpointer is None | R24–R29, L5 |
| tools `get_order(order_id)`, `find_products(query)`, `check_refund(order_id, sku, reason)`, `issue_refund(order_id, sku, reason)`, `create_ticket(summary, category, priority, order_id="")` | inputs from TECH section 5 | text for the model: JSON result, or `"Order not found."` for an unknown order; blank optional ticket order ID becomes `None` | R24 |
| `cli.main(argv=None)` | `chat` / `logs` / `logs --last N` | runs the command, returns exit code | R27, L8 |
| `cli.run_chat(agent, log_path, input_fn, print_fn, new_thread_id)` | agent + I/O hooks (so tests use scripted input/output) | chat loop: stream tool steps, print final reply after the stream, `new`/`exit`/blank handling, errors apologise and continue | R27, R28 |
| `cli.show_logs(path, last=None, print_fn=print)` / `cli.format_log_line(line)` | log path, optional N | prints the 8-count summary, or the last N lines one event per line; missing file handled politely | L7, L8 |

### LangChain parts (1.x only)
- `create_agent(model, tools=..., system_prompt=..., middleware=[...], checkpointer=...)` — the agent graph.
- `@tool` functions created inside `build_agent` from the passed-in `store` (no globals; each tool calls the store method of the same name).
- `InMemorySaver` (LangGraph) as the default checkpointer (R26); the agent state per thread holds the messages.
- `AgentMiddleware` subclass `_LoggingMiddleware(log_path)`:
  - `before_agent(state, runtime)` → finds the newest `HumanMessage`, logs `message_in` with `text` (masked by `log_event`), `chars` (raw length), `thread_id`.
  - `wrap_tool_call(request, handler)` → starts a timer, calls the handler; after it returns or raises writes one `tool_call` line with `tool`, `args` (masked by `log_event`), `ok`, `ms`. `ok` is false when the handler raised **or** returned a `ToolMessage` with `status="error"` (both paths covered so middleware order cannot hide failures).
  - `after_agent(state, runtime)` → finds the last `AIMessage` with non-empty text, logs `message_out` with `text`, `thread_id`.
  - `thread_id` read with `langgraph.config.get_config()["configurable"]["thread_id"]`; omitted when absent.
- `ToolErrorMiddleware(on_error=...)` — inner layer: catches a tool's exception, logs an `error` line (`where` = `tool:<name>`, `error` = exception type + masked message) and returns text telling the model the tool failed, to apologise to the customer and offer to create a ticket (R28). The chat continues.
- **Middleware order (Feature 2):** `[LoggingMiddleware(log_path), ToolErrorMiddleware(on_error=...)]` — logging is first, so it is outermost around the tool and sees every call's timing and result (including the converted error `ToolMessage`); ToolError is inner, right around the tool. Feature 3 inserts the guardrails around these and restates the final order in its own plan.
- Streaming in the CLI: `agent.stream({"messages": [{"role": "user", "content": text}]}, config, stream_mode="updates")`. `"model"` chunks show requested tool calls (printed as tool steps with masked args, R27), `"tools"` chunks are ignored for printing, and the final reply is read from `agent.get_state(config).values["messages"]` **after** the stream ends — never printed token by token, and from Feature 3 only after the checks have replaced/approved the reply.
- `get_model()` uses `init_chat_model(model, max_retries=3, rate_limiter=limiter)`; no `temperature` argument (S4).

## 5. Screens
Terminal chat (`uv run python -m copilot.cli chat`):
```
QuickBasket support copilot. Type 'new' for a new chat, 'exit' to stop.
You: Where is my order QB-1001?
  [tool] get_order {"order_id": "QB-1001"}
Copilot: Order QB-1001 was delivered on 2026-12-20.
You: new
New chat started.
You: exit
```
`uv run python -m copilot.cli logs` prints the eight summary counts with labels.

`uv run python -m copilot.cli logs --last 20` prints the last 20 log lines, one per line:
```
2026-12-21T14:05:09 INFO  message_in  thread=3f2a1b9c text="Where is my order QB-1001?"
```

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_setup_fake_model_calls_one_tool_in_agent | S6, S7 | tests/test_setup.py |
| test_S4_model_built_from_settings | S4, R29 | tests/test_setup.py |
| test_S4_missing_key_or_model_stops_clearly | S4, R29 | tests/test_setup.py |
| test_L1_log_event_appends_json_lines_and_makes_folder | L1 | tests/test_logs.py |
| test_L2_line_has_time_level_event_and_thread_id | L2 | tests/test_logs.py |
| test_L4_pii_masked_at_top_level_and_inside_dicts_lists | L4 | tests/test_logs.py |
| test_L4_text_cut_to_500_and_block_text_to_200 | L4 | tests/test_logs.py |
| test_L3_each_event_has_its_level_and_keys | L3 | tests/test_logs.py |
| test_L6_approval_decision_logged_with_reason | L6 | tests/test_logs.py |
| test_L7_summarize_logs_counts_all_eight | L7 | tests/test_logs.py |
| test_L7b_missing_file_gives_all_zeros | L7 | tests/test_logs.py |
| test_R24_agent_has_exactly_five_tools | R24 | tests/test_agent.py |
| test_R24b_tools_call_store_and_return_text | R24 | tests/test_agent.py |
| test_R25_instructions_include_policies_and_behaviour | R25 | tests/test_agent.py |
| test_R26_memory_within_chat_and_isolation_between_chats | R26 | tests/test_agent.py |
| test_R26b_two_agents_share_nothing | R26 | tests/test_agent.py |
| test_R28_tool_error_does_not_crash_and_chat_continues | R28 | tests/test_agent.py |
| test_L5_tool_call_logged_with_tool_args_ok_ms | L5 | tests/test_logs.py |
| test_L5b_failed_tool_logged_ok_false_and_error_line | L5, L3 | tests/test_logs.py |
| test_R27_chat_shows_tool_steps_then_final_reply | R27 | tests/test_agent.py |
| test_R27b_new_starts_fresh_chat_and_exit_ends | R27 | tests/test_agent.py |
| test_L8_logs_command_prints_summary_and_last_lines | L8, L7 | tests/test_agent.py |

Minimum for this feature: setup 5 + logs 10 + agent 8 (contract asks agent and logs ≥ 8 overall — met). Every test uses `FakeChatModel` and `tmp_path` for logs; never the network, never `.env`.

## 7. Risks
- **Fake model compatibility:** `create_agent` calls `bind_tools` and expects a `BaseChatModel`; test the fake inside `create_agent` first (task 1) before anything depends on it.
- **Middleware order hiding tool errors:** logging must record `ok` false both when the handler raises and when ToolError converts the exception to `ToolMessage(status="error")`; handle both and test the real order.
- **Masking vs cutting:** cut after masking so a phone number across the cut cannot leak; test a phone at the boundary.
- **Wrong thread ID in logs:** read it with `get_config()` inside the hooks; test two chats give different `thread_id`s.
- **Memory leaking between chats:** fresh `InMemorySaver` per `build_agent`, fresh uuid on `new`; test same chat vs new thread vs second agent.
- **Policy file path depends on cwd:** read `data/policies.md` relative to the package (`Path(__file__).resolve().parent.parent / "data" / "policies.md"`).
- **A tool error stopping the run by default:** that is why `ToolErrorMiddleware` wraps every tool (no `tools=` filter) and its `on_error` returns text; tested with a store method that raises.
- **API cost / hanging in tests:** tests never call `get_model()` to invoke; construction with a dummy key is offline and is the only `get_model()` success test.
- **Rate limiter math:** `requests_per_second = rpm / 60`, `max_bucket_size=1` so bursts cannot exceed the minute budget; invalid values stop with a clear error naming `REQUESTS_PER_MINUTE`.
