"""Cloudflare Access JWT check.

Cloudflare Access adds a signed JWT to every request it lets through
(header Cf-Access-Jwt-Assertion). Checking it here blocks anyone who reaches the
container without going through Access, e.g. directly on the LAN.

Environment:
  CF_ACCESS_TEAM_DOMAIN  e.g. "myteam.cloudflareaccess.com"
  CF_ACCESS_AUD          the Access application's Audience (AUD) tag
  CF_ACCESS_EMAIL        optional: also require this email claim
  LAOSHI_ACCESS_CHECK    "on" (default) or "off" (local development only)

Fails closed: with the check on and the domain or AUD missing, every request
except /health gets 503.
"""

import asyncio
import json
import logging
import os
import time
from dataclasses import dataclass, field

import httpx
import jwt
from jwt.algorithms import RSAAlgorithm
from starlette.requests import Request
from starlette.responses import PlainTextResponse

log = logging.getLogger("laoshi.access")

HEADER = "cf-access-jwt-assertion"
COOKIE = "CF_Authorization"
EXEMPT_PATHS = {"/health"}  # scraped by Prometheus on the LAN; returns no user data
JWKS_TTL = 3600
JWKS_MIN_REFRESH = 60


@dataclass
class AccessConfig:
    enabled: bool
    team_domain: str = ""
    audience: str = ""
    email: str = ""

    @property
    def issuer(self) -> str:
        return f"https://{self.team_domain}"

    @property
    def certs_url(self) -> str:
        return f"{self.issuer}/cdn-cgi/access/certs"

    @property
    def configured(self) -> bool:
        return bool(self.team_domain and self.audience)

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "AccessConfig":
        env = dict(os.environ) if env is None else env
        enabled = env.get("LAOSHI_ACCESS_CHECK", "on").strip().lower() not in ("off", "0", "false")
        domain = env.get("CF_ACCESS_TEAM_DOMAIN", "").strip()
        domain = domain.removeprefix("https://").removeprefix("http://").rstrip("/")
        return cls(enabled=enabled, team_domain=domain,
                   audience=env.get("CF_ACCESS_AUD", "").strip(),
                   email=env.get("CF_ACCESS_EMAIL", "").strip().lower())


class AccessDenied(Exception):
    pass


@dataclass
class AccessVerifier:
    config: AccessConfig
    fetch_jwks: object = None  # async () -> dict; replaced in tests
    _keys: dict[str, object] = field(default_factory=dict)
    _fetched_at: float = 0.0
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    async def _default_fetch(self) -> dict:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(self.config.certs_url)
            r.raise_for_status()
            return r.json()

    async def _refresh(self, force: bool) -> None:
        async with self._lock:
            age = time.monotonic() - self._fetched_at
            if self._keys and (age < JWKS_MIN_REFRESH or (not force and age < JWKS_TTL)):
                return
            fetch = self.fetch_jwks or self._default_fetch
            data = await fetch()
            keys = {}
            for k in data.get("keys", []):
                if k.get("kty") == "RSA" and k.get("kid"):
                    keys[k["kid"]] = RSAAlgorithm.from_jwk(json.dumps(k))
            if not keys:
                raise AccessDenied("no signing keys from Cloudflare")
            self._keys, self._fetched_at = keys, time.monotonic()
            log.info("loaded %d Cloudflare Access signing keys", len(keys))

    async def _key_for(self, kid: str):
        await self._refresh(force=False)
        if kid not in self._keys:
            await self._refresh(force=True)  # keys rotate; try once more
        if kid not in self._keys:
            raise AccessDenied("unknown signing key")
        return self._keys[kid]

    async def verify(self, token: str) -> dict:
        if not token:
            raise AccessDenied("missing Access token")
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as e:
            raise AccessDenied("malformed token") from e
        if header.get("alg") != "RS256":
            raise AccessDenied("unexpected algorithm")
        try:
            key = await self._key_for(header.get("kid", ""))
        except httpx.HTTPError as e:
            raise AccessDenied("could not fetch Cloudflare signing keys") from e
        try:
            claims = jwt.decode(token, key=key, algorithms=["RS256"], audience=self.config.audience,
                                issuer=self.config.issuer, leeway=30,
                                options={"require": ["exp", "iat", "aud", "iss"]})
        except jwt.PyJWTError as e:
            raise AccessDenied(f"invalid token: {type(e).__name__}") from e
        if self.config.email and str(claims.get("email", "")).lower() != self.config.email:
            raise AccessDenied("email not allowed")
        return claims


def install(app, config: AccessConfig | None = None) -> AccessVerifier:
    config = config or AccessConfig.from_env()
    verifier = AccessVerifier(config)
    app.state.access = verifier
    if not config.enabled:
        log.warning("Cloudflare Access check is OFF (LAOSHI_ACCESS_CHECK=off). Use only for local development.")
    elif not config.configured:
        log.error("Cloudflare Access check is on but CF_ACCESS_TEAM_DOMAIN / CF_ACCESS_AUD are not set: "
                  "all requests will be refused.")

    @app.middleware("http")
    async def access_check(request: Request, call_next):
        v: AccessVerifier = request.app.state.access
        if not v.config.enabled or request.url.path in EXEMPT_PATHS:
            return await call_next(request)
        if not v.config.configured:
            return PlainTextResponse("Access check is not configured on the server.", status_code=503)
        token = request.headers.get(HEADER) or request.cookies.get(COOKIE, "")
        try:
            claims = await v.verify(token)
        except AccessDenied as e:
            log.warning("access denied for %s %s: %s", request.method, request.url.path, e)
            return PlainTextResponse("Forbidden", status_code=403)
        request.state.user_email = claims.get("email", "")
        return await call_next(request)

    return verifier
