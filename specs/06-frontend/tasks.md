# Tasks: Web frontend (bonus 4)

- Plan: specs/06-frontend/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (F-6, F-7): Scaffold the Vite + React app under `frontend/` with scripts, favicon, `/api` dev proxy and `VITE_API_URL` support | Files: `frontend/package.json`, `frontend/vite.config.js`, `frontend/index.html`, `frontend/src/main.jsx` | Done when: `npm run dev` starts and proxies `/api`
- [x] 2 (F-6): Build the API client (`sendMessage`, `sendDecisions`, log/staff fetchers) with clear error handling and no secrets | Files: `frontend/src/api.js` | Done when: functions hit the documented API paths and shape errors clearly
- [x] 3 (F-1, F-2): Build the chat page: transcript, message input, suggestions, tool-step chips, per-thread memory and New chat | Files: `frontend/src/App.jsx`, `frontend/src/components/Message.jsx` | Done when: chat round-trip works and new chat clears state
- [x] 4 (F-2, F-3): Build the approval card: masked action details, approve/reject choice per action, rejection reason, validation and submit | Files: `frontend/src/components/ApprovalCard.jsx`, `frontend/src/App.jsx` | Done when: approve pays and reject sends the reason through the backend
- [x] 5 (F-5): Build the staff panel: eight counts, tickets, refunds, recent log lines, loading/error states, refresh and close | Files: `frontend/src/components/StaffPanel.jsx` | Done when: panel shows live data from the backend
- [x] 6 (F-8): Style the app responsively for desktop and mobile, with visible focus and readable tool/approval/panel layouts | Files: `frontend/src/App.css`, `frontend/src/index.css` | Done when: layout is readable at desktop and narrow widths
- [x] 7 (F-7): Build production assets, serve them from the backend, and verify embedded-key absence; run `npm run lint` and `npm run build` | Files: `frontend/dist/**` | Done when: build succeeds, lint passes and `/` serves the app
- [x] Last: run `uv run pytest`, set the spec status to Done, commit on the bonus branch | Done when: all tests are green and nothing from `.gitignore` is committed
