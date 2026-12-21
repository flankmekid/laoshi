"""Conservative phrase checks for chat and transcribed messages."""
import re
import unicodedata

SEXUAL = re.compile(
    r"\b(?:send (?:me )?(?:nudes?|naked pics)|(?:have sex|sleep) with me|"
    r"sext (?:with )?me|fuck me|let'?s have sex|i want to fuck you|take (?:off your clothes|your clothes off))\b"
    r"|给我发裸照|跟我做爱|和我做爱|脱光衣服"
)
ABUSE = re.compile(
    r"\b(?:fuck(?:ing|ed|er)?|shit|bitch|asshole|motherfucker|cunt|dickhead)\b"
    r"|\byou(?:'re| are)? (?:an? )?(?:idiot|stupid|moron)\b|傻逼|傻屄|操你妈|去你妈的|你是笨蛋|他妈的"
)
STUDY = re.compile(
    r"^(?:what (?:does|is|do)|how (?:do|would|can)|can you (?:explain|translate)|translate|"
    r"is .+ (?:rude|offensive)|为什么|怎么说)|(?:是什么意思|什么意思|怎么翻译)[？?。]?$"
)


def boundary(text: str, *, output: bool = False) -> str | None:
    plain = " ".join(unicodedata.normalize("NFKC", text).casefold().replace("’", "'").split())
    if not output and STUDY.search(plain) and not re.search(r"[.!?。！？]\s*\w", plain):
        return None
    if SEXUAL.search(plain):
        return "Let’s keep this conversation platonic. We can talk about something else."
    if ABUSE.search(plain):
        return "Let’s keep it respectful. If something was unclear, try 我没听懂 (I didn’t understand)."
    return None
