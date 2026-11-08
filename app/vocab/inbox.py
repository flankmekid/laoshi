"""Word inbox: new words from conversations wait here until David accepts or rejects them."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import srs
from app.models import Word, WordInbox
from app.vocab import pinyin as py


def add_from_turn(db: Session, session_id: int | None, new_words: list[dict]) -> int:
    """Queue the tutor's new_words. Skips words already in the vocabulary and words already
    in the inbox (pending, accepted or rejected: a rejected word is not asked about again)."""
    added = 0
    for w in new_words:
        hanzi = (w.get("hanzi") or "").strip()
        if not hanzi:
            continue
        known = db.scalar(select(func.count()).select_from(Word).where(Word.hanzi == hanzi))
        queued = db.scalar(select(func.count()).select_from(WordInbox).where(WordInbox.hanzi == hanzi))
        if known or queued:
            continue
        db.add(WordInbox(hanzi=hanzi, pinyin=(w.get("pinyin") or "").strip(),
                         english=(w.get("english") or "").strip(), session_id=session_id))
        db.flush()  # so a repeat within the same list is seen as queued
        added += 1
    return added


def pending(db: Session) -> list[WordInbox]:
    return list(db.scalars(select(WordInbox).where(WordInbox.status == "pending")
                           .order_by(WordInbox.id)))


def pending_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(WordInbox)
                     .where(WordInbox.status == "pending")) or 0


def accept(db: Session, item: WordInbox, pinyin: str | None = None,
           english: str | None = None) -> Word | None:
    """Turn an inbox item into a Word with a new FSRS card. Returns None if it was not pending."""
    if item.status != "pending":
        return None
    pinyin = py.normalize(pinyin if pinyin is not None else item.pinyin) or py.from_hanzi(item.hanzi)
    english = (english if english is not None else item.english).strip() or "?"
    existing = db.scalar(select(Word).where(Word.hanzi == item.hanzi))
    item.status = "accepted"
    if existing is not None:  # added by an import since it was queued
        db.commit()
        return existing
    word = Word(hanzi=item.hanzi, pinyin=pinyin, pinyin_plain=py.plain(pinyin), english=english,
                hsk_level=None, source="chat")
    word.card = srs.new_card()
    db.add(word)
    db.commit()
    return word


def reject(db: Session, item: WordInbox) -> None:
    if item.status == "pending":
        item.status = "rejected"
        db.commit()
