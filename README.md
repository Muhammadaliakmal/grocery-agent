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

To deploy the frontend separately, set `VITE_API_URL=https://your-backend.example` at build time and `FRONTEND_ORIGINS=https://your-frontend.example` on the backend. Keep `GOOGLE_API_KEY` only on the backend.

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

Your name, roll no. SMIT BootCamp 8.0
