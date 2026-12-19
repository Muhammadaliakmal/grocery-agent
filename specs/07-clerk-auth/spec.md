# Spec: Clerk sign-in (web authentication)

- Feature: 07 Clerk sign-in
- Status: Done
- Plan: specs/07-clerk-auth/plan.md
- Tasks: specs/07-clerk-auth/tasks.md

> A spec says WHAT and WHY. No code, file names or libraries.

## 1. Goal
Protect the staff web app and its API with a real sign-in so a public deployment does not expose customer orders, staff logs or refund approvals. Staff sign in through Clerk in the browser, the browser sends the short-lived Clerk session token with each API request, and the backend accepts only tokens signed by the configured Clerk application. Local development and the existing offline tests must keep working without Clerk keys or network access.

## 2. User stories
- As a support agent, I want to sign in with my staff account before I can chat, approve refunds or see staff data.
- As a support manager, I want the API to reject unsigned or expired sessions so a shared link cannot expose staff data.
- As the project owner, I want no Clerk secret or Google key in the browser, and no Clerk network call during tests.
- As a developer, I want to run the app locally without sign-in when Clerk is not configured.

## 3. Rules
- A-1: Clerk sign-in is optional and enabled only when both sides are configured: the frontend has `VITE_CLERK_PUBLISHABLE_KEY` at build time and the backend has `CLERK_ISSUER`.
- A-2: When enabled, the frontend shows a Clerk sign-in screen and renders the support desk only for a signed-in user. A sign-out control ends the session.
- A-3: The frontend sends `Authorization: Bearer <session token>` on every chat, approval, logs and staff-overview request. It never sends a Clerk secret or the Google API key.
- A-4: When `CLERK_ISSUER` is set, every `/api` route except `/api/health` requires a valid bearer token; the health check and static frontend files stay public.
- A-5: The backend verifies the session token's RS256 signature against the issuer's public JWKS, checks the issuer, expiry and subject, and fails closed on any error. No Clerk secret key is required.
- A-6: Missing, malformed, expired or unverifiable tokens return HTTP 401 with `WWW-Authenticate: Bearer` and a short message; tokens and key-fetch details never appear in the response.
- A-7: The API keeps all existing guardrails, masking, refund approval and logging behavior after authentication; authentication runs before protected route logic but does not change those rules.
- A-8: Tests inject a fake token verifier or signed test keys, so `uv run pytest` stays offline, needs no `.env` and does not fetch Clerk keys.
- A-9: Without `CLERK_ISSUER`, the API behaves as before for local development; an explicit test-only switch can disable auth even when the environment has an issuer.

## 4. Acceptance criteria
- C1: Given a valid signed, unexpired token from the configured issuer, when a protected request is made, then the request reaches the route and the claims are available.
- C2: Given an expired token, wrong issuer, bad signature, missing subject, malformed token or failing JWKS lookup, then the verifier rejects it with a safe auth error.
- C3: Given a valid bearer token, when staff chat, approve a refund, read logs and read the staff overview, then each request succeeds and the refund is recorded normally.
- C4: Given no token or a non-bearer authorization header, when any protected route is called, then it returns 401 and `/api/health` still returns 200.
- C5: Given `CLERK_ISSUER` in the environment, when the app is created without an injected verifier, then auth is on and an unauthenticated request gets 401 without fetching keys.
- C6: Given no `CLERK_ISSUER` and an explicit auth request without a verifier, then app creation fails with a clear configuration error.
- C7: Given a signed-in browser session, when the frontend calls the API, then every API call carries the Clerk bearer token; when signed out, the chat UI is not shown.
- C8: Given the frontend build without a Clerk key, then it still builds and runs in no-auth mode; with a publishable key, the Clerk sign-in UI is included.

## 5. Edge cases
- A blank or whitespace-only token is rejected before any key lookup.
- A bearer header with the wrong case (`bearer`) is accepted case-insensitively; other schemes are rejected.
- A Clerk JWKS outage denies access rather than accepting the token.
- A Clerk publishable key is public and may be in the built bundle; a Clerk secret key and `GOOGLE_API_KEY` must never be.
- The frontend token getter may return no token while the session is changing; the API answers 401 and the UI shows a readable error.
- Clerk authentication does not create roles: restrict sign-ups or invite staff only in the Clerk dashboard.

## 6. Not included
- Role-based permissions, organization roles or an allowlist of individual staff users.
- Server-side session storage; Clerk issues and validates short-lived tokens.
- Replacing the existing refund approval or guardrails with Clerk.

## 7. Change log
- Initial Clerk sign-in spec added after the web app was deployed.
