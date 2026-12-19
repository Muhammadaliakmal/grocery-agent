"""Clerk session-token checks for the FastAPI backend (optional web sign-in).

Clerk's React SDK signs support staff in and gives the browser a short-lived
session JWT. The API verifies that JWT against Clerk's public JWKS for the
configured issuer on every protected route. Verification only needs the public
issuer URL, so no Clerk secret key lives on the server and the browser never
sees `GOOGLE_API_KEY`. Tests inject a fake verifier and never fetch keys.
"""
import os
from collections.abc import Callable
from typing import Any

import jwt
from jwt import PyJWKClient

TokenVerifier = Callable[[str], dict[str, Any]]


class AuthError(Exception):
    """A missing, invalid or unverifiable staff session token (HTTP 401)."""


class ClerkVerifier:
    """Verify Clerk session JWTs with the issuer's cached public keys (RS256).

    The client is only created here; the JWKS is fetched lazily on the first
    signed-in request, so importing `copilot.api` and running tests stay offline.
    """

    def __init__(self, issuer: str, jwk_client: Any = None) -> None:
        """Store the cleaned issuer and a lazy JWKS client for that issuer."""
        cleaned = issuer.strip().rstrip("/")
        if not cleaned:
            raise ValueError("CLERK_ISSUER is required to verify Clerk sessions.")
        self.issuer = cleaned
        self._client = jwk_client or PyJWKClient(
            f"{cleaned}/.well-known/jwks.json"
        )

    def __call__(self, token: str) -> dict[str, Any]:
        """Return verified claims for one session token, or raise `AuthError`."""
        if not token or not token.strip():
            raise AuthError("Sign in required.")
        try:
            signing_key = self._client.get_signing_key_from_jwt(token)
            # Auth: verify signature, expiry and issuer; `aud` is not set on
            # Clerk's default session token, so only the required claims matter.
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=self.issuer,
                options={
                    "verify_aud": False,
                    "require": ["exp", "iat", "sub"],
                },
            )
        except Exception as exc:
            # Auth: never leak token text or key-fetch details to the client.
            raise AuthError("Invalid or expired session.") from exc
        if not str(claims.get("sub", "")).strip():
            raise AuthError("Invalid or expired session.")
        return claims


def build_clerk_verifier(
    issuer: str | None = None, jwk_client: Any = None
) -> ClerkVerifier:
    """Build a verifier from `CLERK_ISSUER` or the issuer argument."""
    resolved = (issuer if issuer is not None else os.getenv("CLERK_ISSUER", "")).strip()
    if not resolved:
        raise ValueError(
            "CLERK_ISSUER is missing. Add your Clerk Frontend API URL to the "
            "backend environment to turn on sign-in."
        )
    return ClerkVerifier(resolved, jwk_client=jwk_client)
