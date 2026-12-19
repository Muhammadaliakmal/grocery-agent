# Spec: Web frontend (bonus 4)

- Feature: 06 Frontend
- Status: Done
- Plan: specs/06-frontend/plan.md
- Tasks: specs/06-frontend/tasks.md

> A spec says WHAT and WHY. No code, file names or libraries.

## 1. Goal
Give QuickBasket staff a browser page for the copilot: a chat with the customer, visible tool steps, an approval card when a refund waits for a human, and a staff panel with the eight log counts, tickets, refunds and recent log lines. The page talks only to the backend API; the Gemini API key never reaches the browser. The built page can be served by the backend or hosted separately with a configured API URL.

## 2. User stories
- As a staff member, I want to type a customer message in the browser and see which tools the copilot used and the checked final reply, so that I can answer customers without the terminal.
- As a staff member, I want a refund waiting for approval shown as a card with masked details, and approve or reject (with a reason) controls, so that no refund moves without my explicit decision.
- As a support manager, I want a staff panel showing the eight counts, tickets, refunds and recent log lines, so that I can check activity at a glance.
- As the project owner, I want the frontend to work in dev through a proxy and in production served by the backend or a static host, without ever embedding secrets.

## 3. Rules
- F-1: The chat page sends `{message, thread_id}` to the backend, shows the customer message immediately, shows the copilot's tool steps and final reply, and keeps the thread ID for follow-up messages. A "New chat" control clears the conversation and starts a fresh thread.
- F-2: When the backend returns a `pending_approval`, the chat stops sending new messages and shows an approval card with each refund action's masked arguments and description.
- F-3: Each action on the approval card must be set to approve or reject; a rejection reason can be typed and is sent with the decision. Submitting sends `{decisions}` to the approval endpoint, updates the chat with the continued reply/tool steps, and shows any further pending approval.
- F-4: Errors from the backend (network, validation, configuration, 503) are shown as a clear message in the chat area; the page never crashes or shows a blank screen.
- F-5: The staff panel shows the eight log counts, the ticket list, the refund list and recent log lines in a readable form, with a refresh control and a close control. It opens on demand and refreshes after chat/approval activity.
- F-6: The frontend uses only the backend HTTP API. No API key, secret or model call exists in browser code. `VITE_API_URL` (optional) sets the backend origin at build time; otherwise same-origin `/api` paths are used.
- F-7: The build output is a static site; the backend serves it at `/` when present. The Vite dev server proxies `/api` to `http://127.0.0.1:8000`.
- F-8: The page is usable on desktop and mobile widths: readable text, keyboard-submittable input, labeled buttons, visible focus and sensible scrolling.

## 4. Acceptance criteria
- F-1a: Given the chat page, when the user submits a message, then it appears in the transcript, the input clears, and the reply and tool steps appear when the backend responds.
- F-1b: Given an existing thread, when a second message is sent, then the same thread ID is sent; when New chat is clicked, then the next message sends a null thread ID.
- F-2a: Given a reply with pending refund actions, then the approval card renders each action with masked arguments and the message input is blocked until decisions are submitted.
- F-3a: Given the approval card, when staff choose approve for one action and reject with a reason for another and submit, then the decisions payload carries the chosen types and reason in order, and the continued reply is shown.
- F-3b: Given an approval card where an action has no valid choice, then submission is prevented with a clear hint.
- F-4a: Given the backend is unreachable or returns an error, then a readable error banner appears and the chat remains usable after dismissal/retry.
- F-5a: Given the staff panel is opened, then all eight counts, tickets, refunds and recent log lines load; Refresh reloads them, Close hides the panel.
- F-6a: Given the built assets, when searched for the API key or model calls, then no secret or direct model call is present.
- F-7a: Given `npm run build`, then the static output is produced and can be served by the backend at `/`.
- F-8a: Given a narrow viewport, then the layout stays readable without horizontal page scroll.

## 5. Edge cases
- An empty or whitespace-only message is not sent.
- Sending a new message while a reply is still loading or while an approval is pending is blocked.
- A reply with no text and no pending actions shows a friendly fallback message.
- A missing staff overview field falls back to empty lists instead of crashing the panel.
- Approval arguments may contain nested values; they are displayed readably and escaped by React.

## 6. Not included
- User accounts or authentication (deploy behind an access gateway; noted in README).
- Real-time push updates or websockets; staff panel refreshes on demand and after turns.
- Editing templates/styles in the browser.

## 7. Change log
- Bonus spec written after the React frontend was built and merged into the bonus branch.
