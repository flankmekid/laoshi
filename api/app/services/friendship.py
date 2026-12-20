"""Friendship is per character, independent of vocabulary, streaks and spending."""

from typing import Any
from uuid import UUID

from psycopg import AsyncConnection

from app.services.prompts import is_yue

STAGES = (
    (0, "Getting acquainted", "Be curious and share small opinions. Let shared jokes develop."),
    (5, "Finding a rhythm", "Share a small story when it fits. Follow up on a real interest."),
    (15, "Familiar faces", "Offer your own take, including kind disagreement. Allow tangents."),
    (35, "Friends", "Be candid. Bring back an established joke occasionally if welcome."),
    (70, "Good friends", "Share small failures and half-formed ideas. Ask for their opinion."),
    (120, "Close friends", "Speak with easy warmth and brevity. A shared joke can stand alone."),
)

# Each story is a consistent piece of Yue's fictional history, never a learner memory.
STORIES = (
    ("The tea stall", "My grandmother used to give me the chipped cups at her tea stall. "
     "I thought I was in charge of quality control. I was six. What was your first job?"),
    ("One rainy afternoon", "I missed the last bus in Lyon because I was in a secondhand "
     "bookshop. I still have the book. It's a bus timetable from 1987. Worth it?"),
    ("The wrong subtitles", "I once watched half a detective film with subtitles from a "
     "cooking show. The inspector kept asking about the garlic. I liked him better that way. "
     "What film would you try that with?"),
    ("Side B", "My grandmother taped herself singing over the end of my favourite cassette. "
     "I was furious. Now that's the part I rewind. Which sound takes you straight home?"),
    ("The margin", "I found a note in one of my old poetry books. It says 这里不对, "
     "‘this part is wrong’. Apparently at sixteen I felt qualified to correct Su Shi. "
     "What would your younger self argue about for hours?"),
)


def progress(points: int, *, custom: bool = False) -> dict[str, Any]:
    index = max(i for i, stage in enumerate(STAGES) if stage[0] <= points)
    start, label, _ = STAGES[index]
    target = STAGES[index + 1][0] if index + 1 < len(STAGES) else None
    return {
        "level": index + 1, "label": label, "points": points, "start": start, "next": target,
        "stories": [] if custom else [
            {"id": i, "title": title, "available": i < index}
            for i, (title, _) in enumerate(STORIES)
        ],
    }


async def friendship(conn: AsyncConnection, user_id: str, character: dict) -> dict[str, Any]:
    cur = await conn.execute(
        "select coalesce(sum(points), 0) as points from public.friendship_days "
        "where user_id = %s and character_id = %s", (user_id, character["id"]),
    )
    return progress(int((await cur.fetchone())["points"]),
                    custom=not is_yue(character))


async def complete_exchange(conn: AsyncConnection, turn_id: UUID, tz: str) -> None:
    # The transition and point share one transaction. Retrying a completed turn is a no-op.
    await conn.execute(
        "with finished as (update public.chat_turns set status = 'complete', error = null, "
        "finished_at = now() where id = %s and status = 'streaming' returning *) "
        "insert into public.friendship_days as d (user_id, character_id, study_day, points) "
        "select t.user_id, c.id, (t.created_at at time zone %s)::date, 1 from finished t "
        "join public.sessions s on s.id = t.session_id and s.user_id = t.user_id "
        "join public.characters c on c.user_id = t.user_id and c.id::text = s.meta->>'character_id' "
        "where s.kind = 'chat' and exists (select 1 from public.messages m "
        "where m.turn_id = t.id and m.role = 'user') "
        "on conflict (user_id, character_id, study_day) do update "
        "set points = least(5, d.points + 1) where d.points < 5",
        (turn_id, tz),
    )


def guidance(state: dict, familiarity: str) -> str:
    tone = STAGES[state["level"] - 1][2]
    if familiarity == "reserved":
        tone = "Show increasing thoughtfulness while staying formal. Avoid teasing or personal stories."
    return (
        "\nFriendship: " + tone + " Respect the selected tone. Never mention points or levels. "
        "Ground callbacks only in this chat or approved memories. Never invent shared history. "
        "Keep friendship platonic, with no pressure to return or disclose personal information."
    )
