"""Owner-only exchange year operations. All spends share the existing profile lock."""
import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg import AsyncConnection
from pydantic import BaseModel, ConfigDict, Field

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.services.exchange import GATES, SHOP, STARTER, chapter, gates, public_state, require
from app.services.rewards import award, totals
from app.services.store import ensure_user
from app.timeutil import study_day, utcnow

router = APIRouter(prefix="/api/world")


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, str_max_length=60)
    preferred: str = ""
    chinese: str = ""
    pronouns: str = ""
    country: str = ""
    motivation: str = ""
    background: str = ""
    pair: Literal["ff", "fm", "mf", "mm", "random"] = "random"
    friendship: bool = True
    detail: Literal["brief", "normal", "detailed"] = "normal"


class Action(BaseModel):
    revision: int = Field(ge=0)
    op: Literal["profile", "quiz", "answer", "start", "advance", "buy", "place", "water",
                "inspect", "home", "reset", "saver"]
    key: str = Field(default="", max_length=32)
    slot: str = Field(default="", max_length=32)
    number: int = -1
    profile: Profile | None = None


async def apply(conn, uid, state, body, today):
    key, op = body.key, body.op
    if op == "profile":
        require(body.profile is not None)
        if state.get("cast"):
            require(body.profile.pair == state.get("profile", {}).get("pair", "random"),
                    "Your friends have already been introduced.")
        state["profile"] = body.profile.model_dump()
    elif op in ("quiz", "answer", "start", "advance"):
        chapter(state, op, key, body.number)
    elif op == "saver":
        state["saver"] = bool(body.number)
    else:
        require("a01" in state.get("done", []), "Finish the arrival scene first.")
        owned = state.setdefault("owned", [])
        layout = state["layout"]
        if op in ("buy", "place"):
            require(key in SHOP)
            price, slots = SHOP[key]
            if op == "buy" and (key in owned or key in STARTER):
                return
            slot = body.slot or (slots[0] if op == "buy" else "")
            require(not slot or slot in slots)
            if slot:
                require(all(s != slot for k, s in layout.items() if k != key),
                        "That spot is already in use.")
            if op == "buy":
                require((await totals(conn, uid))["coins"] >= price, "You need more coins.")
                await award(conn, uid, "studio:" + key, "Studio " + key, coins=-price)
                owned.append(key)
            else:
                require(key in owned or key in STARTER)
            if slot:
                layout[key] = slot
            else:
                layout.pop(key, None)
        elif op == "home":
            require(key in ("study", "apartment"))
            state["home"] = key
        elif op == "water":
            require("plant" in layout)
            if state.get("watered") != today.isoformat():
                state["growth"] = min(3, state.get("growth", 0) + 1)
                state["watered"] = today.isoformat()
        elif op == "inspect":
            require(key in layout or key in ("journal", "mug"))
            if key not in state.setdefault("seen", []):
                state["seen"].append(key)
        elif op == "reset":
            state["layout"] = STARTER.copy()


async def exchange(request, user, conn, body=None):
    today = study_day(utcnow(), request.app.state.settings.laoshi_tz)
    uid = user.id
    await ensure_user(conn, uid, user.email)
    async with conn.transaction():
        await conn.execute("select 1 from public.profiles where user_id=%s for update", (uid,))
        await conn.execute("insert into public.exchange_year(user_id) values (%s) on conflict do nothing", (uid,))
        row = await (await conn.execute(
            "select revision,state from public.exchange_year where user_id=%s for update", (uid,)
        )).fetchone()
        state, rev = row["state"], row["revision"]
        before = json.dumps(state)
        completed = {r["lesson_id"] for r in await (await conn.execute(
            "select lesson_id from public.lesson_progress where user_id=%s and status='complete'", (uid,)
        )).fetchall()}
        words = {r["hanzi"] for r in await (await conn.execute(
            "select distinct w.hanzi from public.skill_events e join public.words w on w.id=e.word_id "
            "where e.user_id=%s and e.assistance='none' and e.result='success' "
            "and w.hanzi = any(%s)", (uid, [w for _, targets, _ in GATES.values() for w in targets])
        )).fetchall()}
        cards = gates(state, completed, words)
        if body:
            if rev != body.revision:
                raise HTTPException(409, "Progress changed on another device. Refresh and try again.")
            await apply(conn, uid, state, body, today)
            cards = gates(state, completed, words)
        if json.dumps(state) != before:
            rev += 1
            await conn.execute(
                "update public.exchange_year set revision=%s,state=%s::jsonb,updated_at=now() where user_id=%s",
                (rev, json.dumps(state, ensure_ascii=False), uid))
        return public_state(state, cards, rev, (await totals(conn, uid))["coins"], today)


@router.get("")
async def read_world(request: Request, user: AuthUser = Depends(current_user),
                     conn: AsyncConnection = Depends(get_conn)):
    return await exchange(request, user, conn)


@router.post("")
async def change_world(body: Action, request: Request, user: AuthUser = Depends(current_user),
                       conn: AsyncConnection = Depends(get_conn)):
    return await exchange(request, user, conn, body)
