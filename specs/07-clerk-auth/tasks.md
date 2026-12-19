# Tasks: Clerk sign-in (web authentication)

- Plan: specs/07-clerk-auth/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (C1, C2): Write offline verifier tests with generated RS256 keys: valid token, expired token, wrong issuer, bad signature, missing subject, malformed token and JWKS failure | Files: `tests/test_auth.py` | Done when: tests run and fail without the verifier
- [x] 2 (C1, C2): Build `ClerkVerifier` and `build_clerk_verifier` with issuer cleanup and safe errors | Files: `copilot/auth.py` | Done when: task 1 tests pass
- [x] 3 (C4, C5, C6): Write API auth tests: public health, 401 on every protected route, bad scheme/token, valid token on chat/approval/logs/staff, env-driven auth and explicit test opt-out | Files: `tests/test_api.py` | Done when: tests run and fail without route auth
- [x] 4 (A-4, A-5): Add optional verifier/`require_auth` to `create_app`, the bearer dependency and protected routes | Files: `copilot/api.py` | Done when: task 3 tests pass
- [x] 5 (C7, C8): Add `@clerk/react`, an `AuthRoot` gate with `SignIn`/sign-out, and pass the session token through every API call | Files: `frontend/package.json`, `frontend/src/AuthRoot.jsx`, `frontend/src/main.jsx`, `frontend/src/App.jsx`, `frontend/src/api.js`, `frontend/src/components/StaffPanel.jsx` | Done when: lint/build pass and a test build with a publishable key compiles
- [x] 6 (A-2, A-3): Style the sign-in screen and keep the app usable in no-auth local mode | Files: `frontend/src/App.css`, `frontend/src/AuthRoot.jsx` | Done when: desktop and narrow layout remain readable
- [x] 7 (A-1, A-9): Document both env sides, Docker build arg and public-deployment warning; add Clerk placeholders to `.env.example` | Files: `README.md`, `.env.example`, `Dockerfile` | Done when: setup steps are copy-paste clear
- [x] Last: run `uv run pytest`, `npm run lint`, `npm run build`, set the spec status to Done, commit on the feature branch | Done when: all checks are green and no secret or `.env` file is committed
