"""Offline tests for Clerk JWT verification (copilot.auth).

These tests sign their own RS256 tokens with a generated test key and inject a
fake JWKS client, so they never need Clerk keys, the network or `.env`.
"""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from copilot.auth import AuthError, ClerkVerifier, build_clerk_verifier

ISSUER = "https://quickbasket-test.clerk.accounts.dev"


@pytest.fixture(scope="module")
def signing_keys():
    """One RSA key pair for the offline token tests."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


class FakeJWKClient:
    """Return a fixed public key or raise a scripted error, counting calls."""

    def __init__(self, key=None, error=None):
        self.key = key
        self.error = error
        self.calls = 0

    def get_signing_key_from_jwt(self, token):
        """Record the token lookup and return the configured key."""
        self.calls += 1
        if self.error is not None:
            raise self.error
        return SimpleNamespace(key=self.key)


def make_token(
    private_key,
    *,
    issuer=ISSUER,
    subject="user_123",
    expires_in=300,
):
    """Sign a Clerk-like session token with the given test key."""
    now = datetime.now(timezone.utc)
    payload = {
        "iss": issuer,
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
    }
    if subject is None:
        payload.pop("sub")
    return jwt.encode(
        payload, private_key, algorithm="RS256", headers={"kid": "test-key"}
    )


def test_C1_valid_clerk_session_token_is_accepted(signing_keys):
    """C1: a correctly signed, unexpired token with the right issuer is accepted."""
    private_key, public_key = signing_keys
    client = FakeJWKClient(key=public_key)
    verifier = ClerkVerifier(ISSUER, jwk_client=client)
    token = make_token(private_key)

    claims = verifier(token)

    assert claims["sub"] == "user_123"
    assert claims["iss"] == ISSUER
    assert client.calls == 1


def test_C1_expired_wrong_issuer_and_bad_signature_are_rejected(signing_keys):
    """C1: expiry, issuer and signature checks reject bad session tokens."""
    private_key, public_key = signing_keys
    verifier = ClerkVerifier(ISSUER, jwk_client=FakeJWKClient(key=public_key))
    other_private = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    cases = [
        make_token(private_key, expires_in=-10),
        make_token(private_key, issuer="https://other.clerk.accounts.dev"),
        make_token(private_key, subject=None),
        make_token(other_private),
        "not-a-jwt",
        "",
    ]
    for token in cases:
        with pytest.raises(AuthError) as excinfo:
            verifier(token)
        assert str(excinfo.value) in {
            "Sign in required.",
            "Invalid or expired session.",
        }
        if token:
            assert token not in str(excinfo.value)


def test_C1_jwks_fetch_failure_is_rejected_without_leaking_details(signing_keys):
    """C1: a JWKS network/client failure denies access instead of allowing it."""
    private_key, _public_key = signing_keys
    client = FakeJWKClient(error=RuntimeError("jwks host down: secret-host"))
    verifier = ClerkVerifier(ISSUER, jwk_client=client)

    with pytest.raises(AuthError) as excinfo:
        verifier(make_token(private_key))

    assert str(excinfo.value) == "Invalid or expired session."
    assert "secret-host" not in str(excinfo.value)
    assert client.calls == 1


def test_C1_build_clerk_verifier_trims_issuer_and_requires_it(
    monkeypatch, signing_keys
):
    """C1: the issuer is cleaned, and a missing issuer is a clear config error."""
    private_key, public_key = signing_keys
    client = FakeJWKClient(key=public_key)
    verifier = build_clerk_verifier(f"{ISSUER}/", jwk_client=client)

    assert verifier.issuer == ISSUER
    assert verifier(make_token(private_key))["sub"] == "user_123"

    monkeypatch.delenv("CLERK_ISSUER", raising=False)
    with pytest.raises(ValueError, match="CLERK_ISSUER"):
        build_clerk_verifier()
