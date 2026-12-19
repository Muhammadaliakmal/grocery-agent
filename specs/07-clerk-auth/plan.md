# Plan: Clerk sign-in (web authentication)

- Spec: specs/07-clerk-auth/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Add `@clerk/react` to the Vite frontend and `pyjwt[crypto]` to the backend. The frontend wraps the app in `ClerkProvider` only when `VITE_CLERK_PUBLISHABLE_KEY` is set; a small `AuthRoot` component shows `SignIn` for signed-out users and passes `getToken`/`signOut` into the existing app. `api.js` gets the session token before each request and adds `Authorization: Bearer ...`; every API call (chat, approval, logs, staff) accepts the getter. On the backend, `copilot/auth.py` verifies Clerk session JWTs with `PyJWKClient` against the issuer's public JWKS, checking RS256 signature, issuer, expiry and subject. `create_app` builds the verifier from `CLERK_ISSUER` or an injected test verifier, and a FastAPI dependency protects every API route except `/api/health`. The static frontend and health check remain public. Tests inject fake verifiers or local test keys, so pytest never fetches Clerk keys.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/auth.py` | new | `AuthError`, `ClerkVerifier`, `build_clerk_verifier`, JWKS-backed RS256 checks |
| `copilot/api.py` | changed | optional verifier/`require_auth`, bearer dependency, protected routes |
| `tests/test_auth.py` | new | offline signed-token verifier tests |
| `tests/test_api.py` | changed | auth gate tests plus explicit no-auth test setup |
| `frontend/package.json`, `frontend/package-lock.json` | changed | `@clerk/react` dependency |
| `frontend/src/AuthRoot.jsx` | new | Clerk provider, sign-in gate and sign-out wiring |
| `frontend/src/main.jsx` | changed | mounts `AuthRoot` |
| `frontend/src/App.jsx` | changed | accepts token getter/sign-out and passes auth to the staff panel |
| `frontend/src/api.js` | changed | adds bearer token to API requests |
| `frontend/src/components/StaffPanel.jsx` | changed | passes the token getter to log/staff calls |
| `frontend/src/App.css` | changed | sign-in screen styling |
| `Dockerfile` | changed | optional Clerk publishable key build arg |
| `.env.example`, `README.md`, `specs/README.md` | changed | Clerk setup and deployment docs |
| `specs/07-clerk-auth/*` | new | this spec, plan and tasks |

## 3. Data
### Frontend environment
| Name | Where | Secret? | Purpose |
|---|---|---|---|
| `VITE_CLERK_PUBLISHABLE_KEY` | frontend build env (`frontend/.env.local`, host build settings or Docker build arg) | No | enables Clerk in the browser |
| `VITE_API_URL` | frontend build env | No | backend origin for separate hosting |
| `CLERK_ISSUER` | backend env | No | Clerk Frontend API URL used as the token issuer |
| `GOOGLE_API_KEY` | backend env only | Yes | model provider key; never in frontend |
### Token checks
- `Authorization: Bearer <token>` is parsed case-insensitively; missing or non-bearer headers return 401.
- The JWKS URL is `{CLERK_ISSUER}/.well-known/jwks.json`, fetched lazily and cached by `PyJWKClient`.
- Claims required: `exp`, `iat`, `sub`; the issuer is checked; audience is not required for Clerk's default session token.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `ClerkVerifier.__init__(issuer, jwk_client=None)` | issuer URL and optional test client | verifier with cleaned issuer | A-5, A-8 |
| `ClerkVerifier.__call__(token)` | bearer token | verified claims or `AuthError` | A-5, A-6 |
| `build_clerk_verifier(issuer=None, jwk_client=None)` | issuer/env and optional test client | `ClerkVerifier` | A-5, A-9 |
| `create_app(..., token_verifier=None, require_auth=None)` | existing app inputs plus auth options | configured FastAPI app | A-1, A-4, A-9 |
| `current_staff(authorization)` | `Authorization` header | claims or HTTP 401 | A-4, A-6 |
| `AuthRoot` / `ClerkGate` | browser Clerk session | sign-in screen or app with token getter | A-2, A-3, A-7 |
| `request(path, options, getToken)` | API request and token getter | JSON response or readable error | A-3, A-6 |

## 5. Middleware and model rules
- Authentication is a FastAPI dependency, not a replacement for the agent middleware; guardrails, PII masking, approval and limits stay unchanged.
- `/api/health` and the static `/` mount stay public so hosting health checks and the sign-in page can load.
- No model is created at import time; auth setup does not touch the model or `.env` secrets.
- CORS stays configured by `FRONTEND_ORIGINS`; `Authorization` is allowed through `allow_headers=["*"]`.

## 6. Tests
| Test | Criterion |
|---|---|
| `test_C1_valid_clerk_session_token_is_accepted` | C1 |
| `test_C1_expired_wrong_issuer_and_bad_signature_are_rejected` | C2 |
| `test_C1_jwks_fetch_failure_is_rejected_without_leaking_details` | C2 |
| `test_C1_build_clerk_verifier_trims_issuer_and_requires_it` | C6 |
| `test_C1_health_is_public_but_data_routes_require_sign_in` | C4 |
| `test_C2_bad_scheme_and_invalid_token_return_401_without_leaks` | C2, C4 |
| `test_C3_valid_token_allows_chat_approval_and_staff_routes` | C3 |
| `test_C4_issuer_env_enables_auth_and_explicit_false_disables_it` | C5, C6 |

Frontend checks: `npm run lint` and `npm run build` without a Clerk key, plus a build with a test publishable key to confirm the Clerk code path compiles.

## 7. Risks and decisions
- Public sign-up is not authorization: the Clerk dashboard must restrict sign-ups or invite staff only. This spec deliberately does not add a user allowlist.
- Auth is opt-in so local development, the assignment demo and the existing offline tests keep working without Clerk keys.
- JWKS is public; no Clerk secret key is needed, reducing deployment risk.
- If only one side is configured, the app can run without sign-in or the browser may receive 401; deployment docs require configuring both sides together.
- Built frontend assets do not contain secrets; `VITE_CLERK_PUBLISHABLE_KEY` is public by design.

## 8. Out of scope
- Clerk roles, organizations, user allowlists and server-side session storage.
- Social login configuration, email templates and Clerk branding.
