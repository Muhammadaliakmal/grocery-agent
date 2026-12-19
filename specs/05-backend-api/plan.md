# Plan: Backend API (bonus 3)

- Spec: specs/05-backend-api/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Add `copilot/api.py` with a FastAPI `create_app(model=None, ...)` factory. The app owns one `Store`, one guardrail log path and one lazily built agent; tests inject a fake model and temporary log path. Routes wrap the existing `build_agent` graph: chat streams updates to collect tool steps, checks `agent.get_state(config).interrupts` for pending refund approvals, and returns reply + tool steps + thread id + pending approval. Approval resumes the same thread with `Command(resume={"decisions": ...})` and loops if another approval is pending. Staff endpoints read the store lists, log summary/recent lines and pending approvals from active threads. Static files from `frontend/dist` are mounted at `/` when present. Model creation is isolated behind a provider function that raises a clean settings error mapped to HTTP 503.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/api.py` | new | FastAPI app factory, request models, chat/approval routes, logs/staff/health routes, CORS, static mount, lazy model, pending-approval tracking, readable log formatting |
| `tests/test_api.py` | new | FastAPI TestClient tests with `FakeChatModel` (13 tests: B1-B11 and masking) |
| `Dockerfile`, `.dockerignore` | new | single-service deployment serving built frontend from the backend on `$PORT` |
| `frontend/dist/**` | new (built) | built React app available for single-service serving |
| `specs/05-backend-api/*` | new | this spec, plan and tasks |

## 3. Data
### Request shapes
```json
POST /api/chat
{"message": "Where is my order QB-1005?", "thread_id": null}

POST /api/chat/{thread_id}/approval
{"decisions": [{"type": "reject", "message": "Outside refund window"}]}
```
### Response shapes (chat / approval)
```json
{
  "thread_id": "uuid",
  "reply": "final checked reply or null while waiting",
  "tool_steps": [{"id": "call_1", "name": "get_order", "args": {"order_id": "QB-1005"}}],
  "pending_approval": {
    "thread_id": "uuid",
    "actions": [{"name": "issue_refund", "args": {...}, "description": "..."}]
  }
}
```
`pending_approval` is `null` when nothing waits.

### Endpoints
| Method | Path | Returns |
|---|---|---|
| GET | `/api/health` | `{"status": "ok"}` |
| POST | `/api/chat` | reply, tool steps, thread id, pending approval |
| POST | `/api/chat/{thread_id}/approval` | continued turn (reply, tool steps, next pending approval) |
| GET | `/api/logs/summary` | eight log counts |
| GET | `/api/logs/recent?last=20` | last lines formatted for reading (max 200) |
| GET | `/api/staff/overview` | summary, recent lines, tickets, refunds, pending approvals |

### In-memory state
- One `Store` per app (tickets only; the store is reset on restart).
- One `build_agent` instance per app with an `InMemorySaver`.
- `_pending` mapping `thread_id -> action requests` while a refund waits for staff.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `create_app(model=None, store=None, log_path=...)` | optional injected model/store/log path | configured FastAPI app | B-1, B-13 |
| `health()` | - | `{"status": "ok"}` | B-1 |
| `chat(body)` | `ChatRequest` | reply, tool_steps, thread_id, pending_approval | B-2 to B-5, B-10 |
| `approve(thread_id, body)` | thread id + `ApprovalRequest` | continued turn response | B-6, B-7 |
| `logs_summary()` | - | `summarize_logs` dict | B-8 |
| `logs_recent(last=20)` | line count (1..200) | formatted recent lines | B-8 |
| `staff_overview()` | - | summary, recent, tickets, refunds, pending approvals | B-8 |
| `_allowed_origins()` | env `FRONTEND_ORIGINS` | configured origins or local dev defaults | B-12 |

## 5. Middleware and model rules
- The API adds only CORS middleware. All guardrail, PII, approval, limit, logging and tool-error middleware stays inside `build_agent`.
- No model at import time; `get_model()` is called lazily on the first chat request and cached on the app. Tests inject a fake model.
- Static files are mounted only if the built frontend folder exists.

## 6. Tests
| Test | Criterion |
|---|---|
| `test_B1_health_returns_ok` | B1 |
| `test_B2_chat_returns_reply_tool_steps_and_thread_id` | B2 |
| `test_B3_thread_keeps_history_and_new_chat_is_isolated` | B3 |
| `test_B4_blocked_message_returns_g3_reply_without_calling_model` | B4 |
| `test_B5_refund_pauses_for_approval_then_approve_pays` | B5, B6 |
| `test_B6_reject_logs_reason_and_blank_reason_uses_default` | B6 |
| `test_B7_approval_validation_errors` | B7 |
| `test_B8_logs_summary_recent_and_staff_overview` | B8 |
| `test_B9_missing_settings_return_clear_503` | B9 |
| `test_B10_model_failure_returns_apology_and_logs_error` | B10 |
| `test_B11_static_frontend_is_served_when_built` | B11 |
| `test_pending_approval_description_masks_personal_data` | B12 |

## 7. Risks and decisions
- In-memory state means one worker only; documented in README deployment notes.
- A model error must not surface as a 500 traceback; it is caught and returned as the friendly R28 apology.
- Approval details are masked twice (middleware and API) as defence in depth.
- CORS defaults to local Vite origins; production must set `FRONTEND_ORIGINS`.

## 8. Out of scope
- Authentication, durable database, websocket streaming.
