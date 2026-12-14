from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.auth import AuthError, TokenVerifier, build_verifier
from app.config import Settings

SECRET = "test-secret-that-is-long-enough"
USER_ID = str(uuid4())


def make_token(secret=SECRET, **overrides):
    payload = {
        "sub": USER_ID,
        "email": "owner@example.com",
        "aud": "authenticated",
        "role": "authenticated",
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    payload.update(overrides)
    return jwt.encode(payload, secret, algorithm="HS256")


def verifier(**kwargs):
    defaults = dict(
        secret=SECRET,
        jwks_url="",
        issuer="",
        audience="authenticated",
    )
    defaults.update(kwargs)
    return TokenVerifier(**defaults)


def test_valid_token_returns_user():
    user = verifier().verify(make_token())
    assert user.id == USER_ID
    assert user.email == "owner@example.com"


def test_wrong_secret_is_rejected():
    with pytest.raises(AuthError):
        verifier().verify(make_token(secret="wrong-secret"))


def test_expired_token_is_rejected():
    token = make_token(exp=datetime.now(timezone.utc) - timedelta(seconds=1))
    with pytest.raises(AuthError):
        verifier().verify(token)


def test_wrong_audience_is_rejected():
    with pytest.raises(AuthError):
        verifier().verify(make_token(aud="service"))


def test_anon_role_is_rejected():
    token = make_token(role="anon")
    with pytest.raises(AuthError):
        verifier().verify(token)


def test_missing_or_bad_subject_is_rejected():
    with pytest.raises(AuthError):
        verifier().verify(make_token(sub="not-a-uuid"))
    with pytest.raises(AuthError):
        verifier().verify(make_token(sub=None))


def test_no_secret_configured_rejects_hs_token():
    with pytest.raises(AuthError):
        verifier(secret="").verify(make_token())


def test_asymmetric_token_uses_jwks():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    token = jwt.encode(
        {
            "sub": USER_ID,
            "aud": "authenticated",
            "role": "authenticated",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        private_key,
        algorithm="RS256",
    )

    class FakeJWKClient:
        def get_signing_key_from_jwt(self, _token):
            return SimpleNamespace(key=public_key)

    fake = verifier(secret="", jwk_client=FakeJWKClient())
    assert fake.verify(token).id == USER_ID


def test_build_verifier_uses_supabase_issuer_and_jwks():
    settings = Settings(
        supabase_url="https://abc.supabase.co",
        supabase_jwt_secret=SECRET,
        supabase_jwt_audience="authenticated",
    )
    v = build_verifier(settings)
    payload = {
        "sub": USER_ID,
        "aud": "authenticated",
        "role": "authenticated",
        "iss": "https://abc.supabase.co/auth/v1",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    token = jwt.encode(payload, SECRET, algorithm="HS256")
    assert v.verify(token).id == USER_ID

    wrong_issuer = dict(payload, iss="https://other.supabase.co/auth/v1")
    with pytest.raises(AuthError):
        v.verify(jwt.encode(wrong_issuer, SECRET, algorithm="HS256"))
