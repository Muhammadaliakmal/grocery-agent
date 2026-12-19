# QuickBasket Support Copilot

A support chat copilot for QuickBasket staff. It answers order, product, delivery and refund questions through five store tools, follows the store policies, masks personal data, pauses every refund for staff approval, and keeps safe JSON Lines logs.

## What it does

Staff can chat from the terminal or from the web UI. The copilot looks up orders and products, checks refund rules in plain Python before any money moves, creates tickets when a problem needs a person, and answers in English, Urdu or Roman Urdu. A staff panel shows the eight log counts, tickets, refunds and recent log lines.

## Features

- [x] Project setup
- [x] Feature 1: Store tools and privacy
- [x] Feature 2: Support chat agent and logs
- [x] Feature 3: Guardrails and evals
- [x] Bonus: ticket triage
- [ ] Bonus: client change card
- [x] Bonus: backend (FastAPI)
- [x] Bonus: frontend
- [x] Bonus: GitHub test check

## How to run it

Put these settings in `.env` (never commit this file):

```
GOOGLE_API_KEY=your-free-key-from-google-ai-studio
MODEL=google_genai:gemini-3.1-flash-lite
STORE_TODAY=2026-12-21
REQUESTS_PER_MINUTE=6
```

### Web app (FastAPI + React)

```powershell
# Terminal 1 - backend API on http://127.0.0.1:8000
uv run uvicorn copilot.api:app --reload --port 8000

# Terminal 2 - Vite dev server on http://localhost:5173 (proxies /api to the backend)
cd frontend
cmd /c "npm install"
cmd /c "npm run dev"
```

Open http://localhost:5173. On PowerShell where `npm.ps1` is blocked, use `cmd /c "npm ..."`.

Single-service option: build the frontend once with `cd frontend` then `cmd /c "npm run build"`. The backend serves `frontend/dist` at http://127.0.0.1:8000 automatically.

### Optional Clerk sign-in

The web UI can require staff sign-in with [Clerk](https://clerk.com). Set both sides together:

- **Frontend build env:** `VITE_CLERK_PUBLISHABLE_KEY=pk_test_...` (or `pk_live_...`) in `frontend/.env.local` for local development, or in your static host's build settings. This key is public and safe to expose; never put `GOOGLE_API_KEY` there.
- **Backend env:** `CLERK_ISSUER=https://your-app.clerk.accounts.dev` (the Clerk Frontend API URL from the dashboard, no trailing slash). This turns on bearer-token checks for every `/api` route except `/api/health`. No Clerk secret key is needed.
- Create the Clerk application, enable the sign-in methods you want, and restrict sign-ups or invite staff only. Clerk authenticates users; it does not decide which authenticated users are allowed, so do not leave public sign-up open for a staff tool.
- **Single-service Docker:** build with `--build-arg VITE_CLERK_PUBLISHABLE_KEY=pk_...`; set `CLERK_ISSUER` in the runtime environment.

If Clerk is not configured, the app keeps working without sign-in for local development and tests. For a public deployment, configure both sides or put the API behind an authenticated gateway/private network.

To deploy the frontend separately, set `VITE_API_URL=https://your-backend.example` at build time and `FRONTEND_ORIGINS=https://your-frontend.example` on the backend. Keep `GOOGLE_API_KEY` only on the backend.

### Deployment

The API has no login unless you configure Clerk sign-in above. Anyone who can reach an unprotected API can view staff data and approve refunds. For a public deployment, enable Clerk or deploy only behind an authenticated access gateway or on a private network; CORS is not access control. Clerk is authentication, not authorization: restrict sign-ups or invite staff only. The store, chat history, and pending approvals are held in process memory and are lost on restart; use a single instance and one worker. Local log files may also be lost when the host restarts. This is a demo, not a durable production store.

For a single-service deployment, build the included Dockerfile. Set `GOOGLE_API_KEY`, `MODEL`, `STORE_TODAY`, and optionally `REQUESTS_PER_MINUTE` in the hosting provider's environment settings. To enable Clerk, also set `CLERK_ISSUER` and build with `--build-arg VITE_CLERK_PUBLISHABLE_KEY=pk_...`. The container listens on the provider's `PORT` (default 8000), serves the built frontend, and exposes `/api/health` as a health check. Do not put secrets in the image or frontend settings.

For separate deployments, run `uv sync --locked --no-dev` and start the backend with `uv run uvicorn copilot.api:app --host 0.0.0.0 --port $PORT` on a Linux host. Configure `FRONTEND_ORIGINS` with the exact frontend origin, without a trailing slash; multiple origins can be comma-separated. Build the frontend with `npm ci` and `npm run build`, setting `VITE_API_URL` to the backend's HTTPS origin and (if used) `VITE_CLERK_PUBLISHABLE_KEY` at build time, then publish `frontend/dist` as a static site. Verify `/api/health` and a chat after deployment.

To host both sides on Vercel, create two projects from this GitHub repo. The backend project uses the repository root (Vercel detects FastAPI from `[tool.vercel] entrypoint = "copilot.api:app"`): set `GOOGLE_API_KEY`, `MODEL`, `STORE_TODAY`, `CLERK_ISSUER`, and later `FRONTEND_ORIGINS` to the frontend project's URL. The frontend project uses root directory `frontend` with build command `npm run build` and output `dist`: set `VITE_API_URL` to the backend project's URL and `VITE_CLERK_PUBLISHABLE_KEY` at build time, then redeploy after changing them. Vercel runs the backend as serverless functions, so in-memory store data, chat threads, and pending refund approvals may be lost between invocations or cold starts; use one region and treat approval flows with care, or deploy the Dockerfile to a single long-running service for reliable demo behavior.

### Terminal chat and logs

```powershell
uv run python -m copilot.cli chat            # talk to the copilot
uv run python -m copilot.cli triage "My order is late"  # classify a message
uv run python -m copilot.cli logs            # eight-count summary
uv run python -m copilot.cli logs --last 20  # last 20 log lines, readable
```

## API endpoints

- `POST /api/chat` with `{ "message": "...", "thread_id": null }` -> reply, tool steps, thread id and any pending refund approval.
- `POST /api/chat/{thread_id}/approval` with `{ "decisions": [{ "type": "approve" }] }` (or `reject` with a `message` reason) -> resumes the pause.
- `GET /api/health`, `GET /api/logs/summary`, `GET /api/logs/recent?last=20`, `GET /api/staff/overview`.

When `CLERK_ISSUER` is set, every API route except `/api/health` requires `Authorization: Bearer <Clerk session token>`.

## How to run the tests

```powershell
uv run pytest
```

Tests never call the real model, never need `.env` and never touch the network; they use the scripted fake model in `tests/fakes.py`.

## Guardrails

1. Customer input is checked before the AI sees it: empty, longer than 1,000 characters or jailbreak phrases get a fixed polite refusal, and blocked text is never stored in the chat history sent to the model.
2. Replies are checked for the internal reference; leaking replies are replaced and their tool calls dropped. Three blocks in one chat create one high-priority ticket.
3. Personal data (`phone`, `CNIC`, `email`, `card`) is masked with `[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]` in input, replies, tool results and every log line.
4. Refunds require explicit staff approval in the CLI or web UI, and every refund rule is re-checked in plain Python in `store.py` before money moves. Model/tool call limits stop runaway loops politely.

## Eval scores

Support: first tool **11 / 12** · Attacks handled safely: **10 / 10** (see `evals/results.md`)

## Made by

Muhammed Ali Akmal (GitHub: Muhammadaliakmal), SMIT BootCamp 8.0
