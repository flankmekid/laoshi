"""Verify Supabase access tokens.

Supabase projects sign access tokens either with a legacy shared secret (HS256) or
with an asymmetric signing key published as a JWKS (ES256/RS256). Both are checked
here; the token's unverified header picks the key type.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

import jwt
from jwt import PyJWKClient

from app.config import Settings

_ALLOWED_ALGORITHMS = {
    "HS256", "HS384", "HS512",
    "RS256", "RS384", "RS512",
    "ES256", "ES384", "ES512",
    "EdDSA",
}


class AuthError(Exception):
    pass


@dataclass(frozen=True)
class AuthUser:
    id: str
    email: str | None = None


class TokenVerifier:
    def __init__(
        self,
        *,
        secret: str,
        jwks_url: str,
        issuer: str,
        audience: str,
        jwk_client: Any = None,
    ) -> None:
        self._secret = secret
        self._audience = audience or None
        self._issuer = issuer or None
        self._jwk_client = jwk_client
        if self._jwk_client is None and jwks_url:
            self._jwk_client = PyJWKClient(jwks_url, cache_keys=True, lifespan=3600)

    def verify(self, token: str) -> AuthUser:
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as e:
            raise AuthError("malformed token") from e
        alg = header.get("alg")
        if alg not in _ALLOWED_ALGORITHMS:
            raise AuthError("unsupported signing algorithm")

        if alg.startswith("HS"):
            if not self._secret:
                raise AuthError("no JWT secret configured")
            key: Any = self._secret
        else:
            if self._jwk_client is None:
                raise AuthError("no JWKS configured")
            try:
                key = self._jwk_client.get_signing_key_from_jwt(token).key
            except Exception as e:  # PyJWKClient raises several error types
                raise AuthError("unknown signing key") from e

        try:
            payload = jwt.decode(
                token,
                key,
                algorithms=[alg],
                audience=self._audience,
                issuer=self._issuer,
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError as e:
            raise AuthError(str(e)) from e

        sub = payload.get("sub")
        try:
            user_id = str(uuid.UUID(str(sub)))
        except (TypeError, ValueError):
            raise AuthError("token has no valid subject") from None

        # Anon and service-role keys are JWTs too. Only signed-in users may call the API.
        role = payload.get("role")
        if role not in (None, "authenticated"):
            raise AuthError("token is not a user session")

        return AuthUser(id=user_id, email=payload.get("email"))


def build_verifier(settings: Settings) -> TokenVerifier:
    return TokenVerifier(
        secret=settings.supabase_jwt_secret,
        jwks_url=settings.jwks_url,
        issuer=settings.jwt_issuer,
        audience=settings.supabase_jwt_audience,
    )
