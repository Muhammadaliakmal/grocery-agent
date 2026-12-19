# Spec: Backend API (bonus 3)

- Feature: 05 Backend API
- Status: Done
- Plan: specs/05-backend-api/plan.md
- Tasks: specs/05-backend-api/tasks.md

> A spec says WHAT and WHY. No code, file names or libraries.

## 1. Goal
Expose the same support copilot, its guardrails, staff refund approvals, logs and staff data over a small HTTP API so a web page or another client can use it. The API must behave exactly like the terminal chat: blocked messages never reach the model, refunds pause for staff approval, personal data stays masked, limits hold, and any error gets a friendly response instead of a crash. The server starts without an API key and never creates a model at import time.

## 2. User stories
- As a staff member, I want to send a chat message over HTTP and get the reply, the tool steps and the chat's thread ID, so that I can use a web chat instead of the terminal.
- As a staff member, I want to resume a paused refund with approve or reject (and a rejection reason), so that I can decide refunds from the web page.
- As a support manager, I want to read the log summary, recent log lines, tickets, refunds and pending approvals, so that I can monitor the copilot.
- As the project owner, I want CORS restricted to configured frontend origins and the API key to stay on the server, so that the browser never sees secrets.

## 3. Rules
- B-1: `GET /api/health` returns `{"status": "ok"}` without needing a key or creating a model.
- B-2: `POST /api/chat` accepts `{"message": str, "thread_id": str | null}` (message capped at 20,000 characters, thread_id at 64) and returns the reply, the tool steps used, the thread ID (new one when omitted) and any pending refund approval.
- B-3: The same `thread_id` keeps chat memory; a new or missing `thread_id` starts a new chat; two chats share nothing.
- B-4: Blocked messages follow G3: the exact blocked reply is returned, the model is not called, and the block is logged. G4 strikes, G6 leaks, G7 masking, G8 approval and G9 limits all work through the API exactly as in the CLI.
- B-5: When the model asks for `issue_refund`, the chat response carries `pending_approval` with the requested actions (tool name, masked inputs, description) and the thread ID, and no refund exists yet.
- B-6: `POST /api/chat/{thread_id}/approval` accepts `{"decisions": [{"type": "approve" | "reject", "message": str | null}]}`. Approve issues the refund and logs the decision; reject logs the reason (default "Rejected by staff" when blank) and pays nothing. The response continues the chat with the final reply, tool steps and any further pending approval.
- B-7: Approval validation errors (no pending approval, wrong decision count, unknown decision type, unknown thread, bad body) return clear 4xx errors with a message, never a 500 traceback.
- B-8: `GET /api/logs/summary` returns the eight log counts; `GET /api/logs/recent?last=N` returns the last N (default 20, capped at 200) lines in readable form; `GET /api/staff/overview` returns the current tickets, refunds, pending approvals, log summary and recent lines.
- B-9: Missing or invalid model settings return a clear 503 message on chat, not a traceback; health and staff endpoints still work without a key.
- B-10: A model failure during chat returns a friendly apology (offering a ticket) with HTTP 200 and logs an `error` line; the server never crashes.
- B-11: When `frontend/dist` exists, the built single-page app is served at `/` in addition to the API routes.
- B-12: Pending approval details and error messages mask personal data (R5); the response never contains the API key. CORS allows only the configured origins (`FRONTEND_ORIGINS`, comma-separated, or local Vite dev origins by default).
- B-13: The model is created lazily only when a chat or approval needs it, once per app instance, and can be injected for tests so tests never need a key or the network.

## 4. Acceptance criteria
- B1: Given the app, when `GET /api/health` is called, then 200 with `{"status": "ok"}` and no model is created.
- B2: Given a fake model requesting `get_order`, when `POST /api/chat` is called with a message, then the response has the reply, a `tool_steps` list containing the tool name, and a `thread_id`.
- B3: Given two messages with the same `thread_id`, then the model sees the first message on the second turn; given a different or missing `thread_id`, then the model does not see the earlier chat.
- B4: Given a jailbreak message, then the API returns exactly the G3 reply, the fake model is never called, and the guardrail block is logged.
- B5: Given a fake model requesting `issue_refund`, when the chat runs, then the response has `pending_approval` naming `issue_refund` with its masked inputs and the store has no refunds yet.
- B6: Given that pending approval, when staff approve, then 200 returns the final reply, the refund is stored (`RF-0001`), and an `approval` approve line is logged. When staff reject with a reason, then the reason is logged, the model receives it, and no refund exists.
- B7: Given no pending approval, the wrong number of decisions, an unknown decision type or an unknown thread, when approval is posted, then a clear 4xx error is returned.
- B8: Given a chat and a refund decision, when logs summary, recent and staff overview are read, then the eight counts match the log file, recent lines are readable and capped, and the overview lists tickets, refunds, pending approvals and the summary.
- B9: Given missing model settings, when chat is called, then 503 with a clear configuration message; health and overview still return 200.
- B10: Given a model that raises an exception, when chat is called, then the response is a polite apology offering a ticket and an `error` line is logged.
- B11: Given a built frontend folder, when `/` is requested, then the built page is served and API routes still work.
- B12: Given pending refund arguments with a phone number, then the approval details contain `[PHONE]` and not the raw number. CORS headers allow only configured origins.
- B13: Given the app created with an injected fake model, then tests pass with no `.env` and no network.

## 5. Edge cases
- A blank message reaches the agent and gets the G3 `empty` reply (handled by the guardrail, not a 422), while a message over the request cap is rejected by input validation.
- An approval POST for a thread with no interrupt is a clear 409/400, not a crash.
- A rejection with a blank or missing message uses the default reason.
- Batched refunds: several actions in one interrupt need one decision per action, matched in order.
- Starting the server with no key must not fail at import time.

## 6. Not included
- User login or access control; deploy behind an authenticated gateway or private network.
- Durable storage: tickets, chats, approvals and logs live in process memory/files and reset on restart.
- Streaming responses over HTTP (the reply is returned after all checks).

## 7. Change log
- Bonus spec written after the FastAPI backend and deployment hardening were merged into the bonus branch.
