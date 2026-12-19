# Plan: Web frontend (bonus 4)

- Spec: specs/06-frontend/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Create a Vite + React 19 single-page app under `frontend/`. `src/api.js` is the only module that calls the backend: it reads `VITE_API_URL` at build time (empty means same-origin), appends `/api` paths, parses JSON and turns errors into clear messages. `App.jsx` owns the transcript, `threadId`, pending approvals, busy state and staff-panel visibility. `components/Message.jsx` renders a message with its tool steps; `components/ApprovalCard.jsx` renders each pending refund action as a decision form; `components/StaffPanel.jsx` fetches summary, recent logs and staff overview in parallel. Vite proxies `/api` to `http://127.0.0.1:8000` in development. CSS in `App.css`/`index.css` provides a responsive grocery-themed layout, message bubbles, cards and panel.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `frontend/package.json`, `package-lock.json` | new | React, React DOM, Vite, oxlint scripts (`dev`, `build`, `lint`, `preview`) |
| `frontend/vite.config.js` | new | React plugin and `/api` dev proxy to the backend |
| `frontend/index.html`, `public/favicon.svg` | new | page shell and favicon |
| `frontend/src/main.jsx` | new | mounts the app |
| `frontend/src/api.js` | new | `sendMessage`, `sendDecisions`, `fetchLogSummary`, `fetchRecentLogs`, `fetchStaffOverview` |
| `frontend/src/App.jsx` | new | chat state, suggestions, send/approval flow, new chat, staff panel toggle |
| `frontend/src/components/Message.jsx` | new | message bubble + tool-step chips |
| `frontend/src/components/ApprovalCard.jsx` | new | approve/reject decisions with reasons and validation |
| `frontend/src/components/StaffPanel.jsx` | new | eight counts, tickets, refunds, recent log lines |
| `frontend/src/App.css`, `index.css` | new | responsive visual design |
| `frontend/dist/**` | built | production bundle served by the backend |
| `specs/06-frontend/*` | new | this spec, plan and tasks |

## 3. Data
### API calls
| Function | Request | Response used |
|---|---|---|
| `sendMessage(threadId, message)` | `POST /api/chat` with `{message, thread_id}` | `reply`, `tool_steps`, `thread_id`, `pending_approval` |
| `sendDecisions(threadId, decisions)` | `POST /api/chat/{thread_id}/approval` with `{decisions}` | `reply`, `tool_steps`, `thread_id`, `pending_approval` |
| `fetchLogSummary()` | `GET /api/logs/summary` | eight counts |
| `fetchRecentLogs(last=20)` | `GET /api/logs/recent?last=20` | `lines` |
| `fetchStaffOverview()` | `GET /api/staff/overview` | `tickets`, `refunds`, `summary`, `pending_approvals`, recent lines |

### UI state in `App.jsx`
- `messages`: `{id, role, content, tools}` list.
- `threadId`: string or null.
- `pending`: pending approval actions or null.
- `busy`: blocks duplicate sends; `error`: banner text; `staffOpen`/`staffRefresh` control the staff panel.

### Approval decision state
Each action has `{type: 'approve' | 'reject', reason: string}`; submission maps to `{type, message}` (reason only for reject).

## 4. Functions
| Function / component | Responsibility | Rules |
|---|---|---|
| `api.request(path, options)` | fetch wrapper, JSON parsing, clear error messages | F-4, F-6 |
| `App.applyTurn(data)` | append reply or fallback, set pending approval, refresh staff panel | F-1, F-2 |
| `App.submitMessage(text)` | validate, add user bubble, call chat, apply turn | F-1 |
| `App.submitDecisions(decisions)` | call approval endpoint, apply continued turn | F-3 |
| `ApprovalCard({actions, busy, onSubmit})` | render masked action details, track choices/reasons, validate, submit | F-2, F-3 |
| `Message({message})` | render role bubble and tool-step chips | F-1 |
| `StaffPanel({open, refreshKey, onClose})` | load and render summary, tickets, refunds, recent lines; refresh/close | F-5 |
| `new chat` control | reset messages, thread id and pending approval | F-1 |

## 5. Build and serving
- Dev: `npm run dev` on port 5173; `/api` proxied to the backend on port 8000.
- Build: `npm run build` writes `frontend/dist`; backend mounts it at `/` when present.
- Separate hosting: set `VITE_API_URL` to the backend HTTPS origin at build time and set backend `FRONTEND_ORIGINS` to the frontend origin. No secret goes in frontend env.
- Lint: `npm run lint` (oxlint). There is no browser-based unit test runner in the starter; API behaviour is covered by `tests/test_api.py` and manual browser checks.

## 6. Tests and checks
| Check | Criterion |
|---|---|
| Manual browser chat with fake/real backend | F-1a, F-1b |
| Manual pending approval approve + reject with reason | F-2a, F-3a, F-3b |
| Backend stopped / error banner | F-4a |
| Staff panel loads counts, tickets, refunds, logs; refresh/close | F-5a |
| Search built assets for secrets/model calls | F-6a |
| `npm run build` then backend serves `/` (`test_B11_static_frontend_is_served_when_built`) | F-7a |
| Narrow viewport check | F-8a |

## 7. Risks and decisions
- Keep all API access in `api.js` so the secret rule (F-6) is easy to audit.
- Disable the composer while busy or while approval is pending to prevent overlapping threads/approvals.
- Show plain error text from FastAPI `detail` when present (including validation lists) so staff see why something failed.
- Built `dist/` is committed so single-service deploy works without a Node build on the host.

## 8. Out of scope
- Frontend login, routing, i18n framework, unit test runner.
