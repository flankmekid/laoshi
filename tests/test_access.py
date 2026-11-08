"""Cloudflare Access JWT check."""

import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from jwt.algorithms import RSAAlgorithm

from app.access import AccessConfig, install

TEAM = "myteam.cloudflareaccess.com"
AUD = "aud-tag-123"


def make_key(kid):
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(RSAAlgorithm.to_jwk(priv.public_key()))
    jwk.update(kid=kid, alg="RS256", use="sig")
    return priv, jwk


KEY1, JWK1 = make_key("k1")
KEY2, JWK2 = make_key("k2")
OTHER, _ = make_key("k1")  # same kid, different key: forged signature


def token(key=KEY1, kid="k1", **over):
    now = int(time.time())
    claims = {"aud": [AUD], "iss": f"https://{TEAM}", "email": "me@example.com",
              "iat": now, "exp": now + 600, "sub": "u1"}
    claims.update(over)
    claims = {k: v for k, v in claims.items() if v is not None}
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": kid})


@pytest.fixture
def make_client(tmp_path, monkeypatch):
    monkeypatch.setenv("LAOSHI_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("LAOSHI_VOICE", "off")
    monkeypatch.setenv("LAOSHI_MAINTENANCE", "off")
    from tests.conftest import _migrate
    _migrate(tmp_path / "laoshi.db")

    def build(env, jwks_sets=None):
        from app.main import create_app
        from tests.fakes import FakeLLM

        app = create_app(access=AccessConfig.from_env(env))
        app.state.llm = FakeLLM()
        sets = list(jwks_sets or [[JWK1]])
        calls = {"n": 0}

        async def fetch():
            calls["n"] += 1
            return {"keys": sets.pop(0) if len(sets) > 1 else sets[0]}

        app.state.access.fetch_jwks = fetch
        client = TestClient(app)
        client.jwks_calls = calls
        return client
    return build


ENV = {"CF_ACCESS_TEAM_DOMAIN": f"https://{TEAM}/", "CF_ACCESS_AUD": AUD}


def get(client, tok=None, path="/", **kw):
    headers = {"Cf-Access-Jwt-Assertion": tok} if tok else {}
    return client.get(path, headers=headers, **kw)


def test_valid_token_passes(make_client):
    with make_client(ENV) as c:
        assert get(c, token()).status_code == 200


def test_cookie_also_accepted(make_client):
    with make_client(ENV) as c:
        c.cookies.set("CF_Authorization", token())
        assert c.get("/").status_code == 200


@pytest.mark.parametrize("tok", [
    None,
    "not-a-jwt",
    token(key=OTHER),                           # bad signature
    token(aud=["someone-else"]),                # wrong audience
    token(iss="https://evil.cloudflareaccess.com"),
    token(exp=int(time.time()) - 3600),         # expired
    token(exp=None),                            # no expiry
    token(kid="nope"),                          # unknown key
])
def test_bad_tokens_rejected(make_client, tok):
    with make_client(ENV) as c:
        assert get(c, tok).status_code == 403


def test_hs256_token_rejected(make_client):
    forged = jwt.encode({"aud": AUD, "iss": f"https://{TEAM}", "exp": int(time.time()) + 60,
                         "iat": int(time.time())}, "s" * 64, algorithm="HS256", headers={"kid": "k1"})
    with make_client(ENV) as c:
        assert get(c, forged).status_code == 403


def test_email_restriction(make_client):
    with make_client({**ENV, "CF_ACCESS_EMAIL": "Me@Example.com"}) as c:
        assert get(c, token()).status_code == 200
        assert get(c, token(email="other@example.com")).status_code == 403


def test_key_rotation_refetches(make_client):
    with make_client(ENV, jwks_sets=[[JWK1], [JWK1, JWK2]]) as c:
        assert get(c, token()).status_code == 200
        assert c.jwks_calls["n"] == 1
        # k2 is unknown -> one forced refresh, but not within the minimum refresh gap...
        assert get(c, token(key=KEY2, kid="k2")).status_code == 403
        c.app.state.access._fetched_at -= 120  # ...so let time pass
        assert get(c, token(key=KEY2, kid="k2")).status_code == 200


def test_health_is_exempt(make_client):
    with make_client(ENV) as c:
        assert get(c, path="/health").status_code == 200
        assert get(c, path="/static/app.css").status_code == 403


def test_unconfigured_fails_closed(make_client):
    with make_client({}) as c:
        assert get(c, token()).status_code == 503
        assert get(c, path="/health").status_code == 200


def test_check_off_for_dev(make_client):
    with make_client({"LAOSHI_ACCESS_CHECK": "off"}) as c:
        assert get(c).status_code == 200
