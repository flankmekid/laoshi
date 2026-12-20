"""Run all of laoshi on this machine with no accounts, keys or paid services.

    cd api && uv run python -m scripts.dev_stack

It starts a throwaway Postgres in api/var/dev, the API on 8010, the web app on 5180, and
one stand-in on 8790 for Supabase Auth, the language model, web search and speech.
The project .env is never used. Sign in as any name at laoshi.test with DEV_PASSWORD.
Add --reset to start from an empty database.
"""

from __future__ import annotations

import asyncio
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import wave
from pathlib import Path
from uuid import NAMESPACE_DNS, uuid5

API_PORT, WEB_PORT, STUB_PORT = 8010, 5180, 8790
STUB = f"http://127.0.0.1:{STUB_PORT}"
DEV_PASSWORD = "laoshi-dev"
JWT_SECRET = "local-development-secret-not-used-anywhere-else"
ROOT = Path(__file__).resolve().parents[2]
DEV_DIR = ROOT / "api" / "var" / "dev"

# Set before the app is imported. Environment variables win over the project .env.
os.environ.update(
    SUPABASE_URL=STUB,
    SUPABASE_ANON_KEY="dev",
    SUPABASE_SERVICE_ROLE_KEY="",
    SUPABASE_JWT_SECRET=JWT_SECRET,
    DEEPSEEK_API_KEY="dev",
    DEEPSEEK_BASE_URL=STUB,
    DEEPSEEK_MODEL="deepseek-flash",
    QWEN_API_KEY="",
    EMBEDDINGS_PROVIDER="hash",
    STT_SERVICE_URL=STUB,
    TTS_SERVICE_URL=STUB,
    SEARCH_ENABLED="true",
    COSMETICS_PREVIEW="true",
    VAR_DIR=str(DEV_DIR),
    SEED_ON_START="false",
    AUTO_MIGRATE="false",
)

# ruff: noqa: E402
import jwt
import psycopg
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse

from app.migrate import apply_migrations
from tests import localdb

stub = FastAPI()
stub.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


# --- Supabase Auth ---------------------------------------------------------


def session_for(email: str) -> dict:
    user_id = str(uuid5(NAMESPACE_DNS, email))
    now = int(time.time())
    claims = {
        "sub": user_id, "email": email, "aud": "authenticated", "role": "authenticated",
        "iss": f"{STUB}/auth/v1", "iat": now, "exp": now + 3600,
    }
    return {
        "access_token": jwt.encode(claims, JWT_SECRET, algorithm="HS256"),
        "token_type": "bearer",
        "expires_in": 3600,
        "expires_at": now + 3600,
        "refresh_token": email,
        "user": {
            "id": user_id, "email": email, "aud": "authenticated", "role": "authenticated",
            "app_metadata": {}, "user_metadata": {}, "created_at": "2026-01-01T00:00:00Z",
        },
    }


@stub.post("/auth/v1/token")
async def token(request: Request, grant_type: str):
    body = await request.json()
    if grant_type == "refresh_token":
        return session_for(body["refresh_token"])
    email = body.get("email", "").strip().lower()
    if not email.endswith("@laoshi.test") or body.get("password") != DEV_PASSWORD:
        return JSONResponse(
            status_code=400,
            content={"code": "invalid_credentials", "message": "Invalid login credentials"},
        )
    session = session_for(email)
    async with await psycopg.AsyncConnection.connect(os.environ["DATABASE_URL"]) as conn:
        await conn.execute(
            "insert into auth.users (id, aud, role, email) "
            "values (%s, 'authenticated', 'authenticated', %s) on conflict do nothing",
            (session["user"]["id"], email),
        )
    return session


@stub.get("/auth/v1/user")
async def user(request: Request):
    bearer = request.headers.get("authorization", "").removeprefix("Bearer ")
    try:
        claims = jwt.decode(bearer, JWT_SECRET, algorithms=["HS256"], audience="authenticated")
    except jwt.PyJWTError as e:
        raise HTTPException(401) from e
    return session_for(claims["email"])["user"]


@stub.post("/auth/v1/logout", status_code=204)
async def logout() -> None:
    return None


# --- Language model and search ---------------------------------------------

USAGE = {"prompt_tokens": 2400, "prompt_cache_hit_tokens": 1500, "completion_tokens": 120}
SCENE = {
    "setting": "A small noodle shop at lunchtime.",
    "laoshi_role": "the owner", "user_role": "a hungry customer",
    "goal": "Order one bowl of noodles and something to drink.",
    "key_words": ["面条", "茶", "要", "多少钱"], "hsk_band": 1,
}


def chat_lines(text: str, roleplay: bool, has_reference: bool) -> list[dict]:
    """Canned replies for the conversations in the acceptance walkthrough."""
    done = {"done": True, "expression": "neutral", "corrections": [], "tips": []}
    if "break" in text:
        return [{"b": 1, "t": "等一下，", "en": "Hang on,"}]
    if roleplay:
        return [
            {"b": 1, "t": "你好！", "en": "Hello!"},
            {"b": 1, "t": "你要吃什么？", "en": "What would you like to eat?"},
            {**done, "expression": "happy"},
        ]
    if has_reference:
        return [
            {"b": 1, "t": "这首歌很老。", "en": "This song is old.", "src": [1]},
            {"b": 2, "t": "Teresa Teng's version is the one everybody's parents know.", "src": [1]},
            {**done, "expression": "happy"},
        ]
    if "月亮" in text or "moon" in text.lower():
        return [
            {"b": 1, "t": "月亮！", "en": "The moon!"},
            {"b": 1, "t": "I like that one.", "en": ""},
            {"b": 2, "t": "今天晚上你能看见月亮吗？", "en": "Can you see the moon tonight?"},
            {**done, "expression": "proud"},
        ]
    if "三个书" in text:
        return [
            {"b": 1, "t": "三本书？", "en": "Three books?"},
            {"b": 1, "t": "Which one are you reading first?", "en": ""},
            {**done, "expression": "thinking", "corrections": [
                {"original": "三个书", "corrected": "三本书", "category": "measure_word",
                 "note": "Books are counted with 本."}]},
        ]
    if "我想喝水" in text:
        return [
            {"b": 1, "t": "那快去喝水。", "en": "Go and drink some water, then."},
            {**done, "tips": [{"text": "我有点儿渴。", "note": "What you'd say if you're thirsty."}]},
        ]
    return [
        {"b": 1, "t": "真的吗？", "en": "Really?"},
        {"b": 1, "t": "Tell me more.", "en": ""},
        {"b": 2, "t": "我在喝茶，慢慢说。", "en": "I'm having tea, take your time."},
        {**done, "expression": "happy"},
    ]


def json_reply(system: str, text: str) -> dict:
    if "web search would help" in system:
        wanted = "song" in text or "歌" in text
        return {"search": wanted, "query": "月亮代表我的心 邓丽君" if wanted else ""}
    if "running notes" in system:
        return {"summary": "They talked about the moon, tea and a book."}
    if "short title" in system:
        return {"title": "The moon" if "月亮" in text or "moon" in text else "Tea and talk"}
    if "roleplay scenarios" in system:
        settings = ["A noodle shop.", "A busy market.", "A quiet tea house.", "A train station."]
        return {"scenarios": [{**SCENE, "setting": setting} for setting in settings]}
    if "one roleplay scenario" in system:
        return SCENE
    if "practice prompts" in system:
        words = re.findall(r"^- ([\u4e00-\u9fff]+)", system, re.MULTILINE)[:3]
        words += ["水"] * (3 - len(words))
        return {
            "prompts": [
                {"text": f"Write one sentence with {word}.", "target_hanzi": [word]}
                for word in words
            ]
        }
    if "Grade one practice answer" in system:
        return {"correct": True, "corrected_sentence": None, "mistake_category": None, "note": ""}
    if "session has ended" in system:
        return {"summary": "You talked about the moon.", "corrections": []}
    if "long-term memory" in system:
        facts = []
        for number, line in re.findall(r"\[m(\d+)\] learner: (.*)", text):
            if "I " in line:
                facts.append({"kind": "fact", "content": f"Said: {line[:100]}", "importance": 3,
                              "sources": [int(number)], "sensitive": False})
        return {"summary": "", "memories": facts[:3], "mistakes": []}
    if "idle lines" in system:
        return {"lines": [
            {"text": "今天喝茶了吗？", "translation": "Had any tea today?", "expression": "happy"},
            {"text": "我在看书。", "translation": "I'm reading.", "expression": "neutral"},
            {"text": "你好！", "translation": "Hello!", "expression": "happy"},
        ]}
    if "Explain one Mandarin sentence" in system:
        return {"translation": "Can you see the moon tonight?",
                "parts": [{"text": text.strip()[:8], "role": "whole sentence", "note": ""}],
                "pattern": "time + subject + verb"}
    if "graded reader" in system:
        return {"title": "月亮", "text": "今天晚上月亮很大。我和朋友在家喝茶。我们都很高兴。"}
    return {"reply": "我买了一本书，很好看。", "translation": "I bought a book and it's good.",
            "expression": "happy", "corrections": []}


def message_text(content) -> str:
    return content if isinstance(content, str) else content[0]["text"]


@stub.post("/chat/completions")
async def completions(request: Request):
    body = await request.json()
    system = message_text(body["messages"][0]["content"])
    text = message_text(body["messages"][-1]["content"])
    if not body.get("stream"):
        answer = json.dumps(json_reply(system, text), ensure_ascii=False)
        return {"choices": [{"message": {"content": answer}}], "usage": USAGE}

    reference = any("<reference>" in message_text(m["content"]) for m in body["messages"][1:])
    lines = chat_lines(text, "The scene starts" in text or "Setting:" in system, reference)

    async def chunks():
        for line in lines:
            raw = json.dumps(line, ensure_ascii=False) + "\n"
            for start in range(0, len(raw), 12):
                await asyncio.sleep(0.04)
                delta = {"choices": [{"delta": {"content": raw[start : start + 12]}}]}
                yield f"data: {json.dumps(delta, ensure_ascii=False)}\n\n"
        if "break" in text:
            raise ConnectionError("the stub cuts this reply off on purpose")
        yield f"data: {json.dumps({'choices': [], 'usage': USAGE})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(chunks(), media_type="text/event-stream")


@stub.post("/v1/tools/search")
async def search():
    return {"results": [{
        "title": "The Moon Represents My Heart", "rerank_score": 3.1,
        "url": "https://en.wikipedia.org/wiki/The_Moon_Represents_My_Heart",
        "summary": "A Mandarin song from the 1970s made famous by Teresa Teng.",
    }]}


# --- Speech ----------------------------------------------------------------


@stub.get("/health")
async def health():
    return {"status": "ok", "providers": ["local"]}


@stub.get("/voices")
async def voices():
    return {
        "voices": [
            {"id": "dev-zh", "name": "Dev tone", "provider": "local", "language": "zh", "description": "Even hum"},
            {"id": "dev-en", "name": "Dev tone", "provider": "local", "language": "en", "description": "Even hum"},
        ],
        "providers": ["local"],
    }


@stub.post("/synthesize")
async def synthesize(request: Request):
    """A hum with one pulse per character, so lip sync has real levels to follow."""
    text = (await request.json())["text"]
    rate, samples = 16000, []
    for index, character in enumerate(text[:60]):
        length = int(rate * (0.28 if character.isalnum() else 0.2))
        for n in range(length):
            loud = math.sin(math.pi * n / length) ** 2 if character.isalnum() else 0
            pitch = 190 + 25 * (index % 4)
            samples.append(int(11000 * loud * math.sin(2 * math.pi * pitch * n / rate)))
    out = io.BytesIO()
    with wave.open(out, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(rate)
        audio.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return Response(out.getvalue(), media_type="audio/wav")


@stub.post("/transcribe")
async def transcribe():
    return {"text": "我喜欢月亮。", "words": []}


# --- Startup ---------------------------------------------------------------


def prepare_database(reset: bool) -> None:
    if reset:
        shutil.rmtree(DEV_DIR, ignore_errors=True)
    data = DEV_DIR / "postgres"
    fresh = not data.exists()
    data.mkdir(parents=True, exist_ok=True)
    prepare_database.server, uri = localdb.start(data)  # kept alive with the process
    if fresh:
        database = localdb.create_database(uri, "laoshi_dev")
    else:
        database = localdb.database_uri(uri, "laoshi_dev")
    os.environ["DATABASE_URL"] = database
    apply_migrations(database, ROOT / "supabase" / "migrations")
    if fresh:
        localdb.seed_hsk(database, ROOT / "data" / "hsk")


def start_web() -> subprocess.Popen:
    env = {
        **os.environ,
        "PUBLIC_SUPABASE_URL": STUB,
        "PUBLIC_SUPABASE_ANON_KEY": "dev",
        "API_INTERNAL_URL": f"http://127.0.0.1:{API_PORT}",
    }
    node = shutil.which("node") or "node"
    vite = ROOT / "web" / "node_modules" / "vite" / "bin" / "vite.js"
    return subprocess.Popen(
        [node, str(vite), "dev", "--host", "127.0.0.1", "--port", str(WEB_PORT), "--strictPort"],
        cwd=ROOT / "web", env=env,
    )


async def serve() -> None:
    from app.main import app

    servers = [
        uvicorn.Server(uvicorn.Config(target, port=port, log_level="warning"))
        for target, port in ((stub, STUB_PORT), (app, API_PORT))
    ]
    print(f"laoshi: http://localhost:{WEB_PORT}  sign in: yue@laoshi.test / {DEV_PASSWORD}", flush=True)
    await asyncio.gather(*(server.serve() for server in servers))


def main() -> None:
    prepare_database("--reset" in sys.argv)
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    web = None if "--no-web" in sys.argv else start_web()
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        pass
    finally:
        if web is not None:
            web.terminate()


if __name__ == "__main__":
    main()
