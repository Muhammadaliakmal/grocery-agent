"""Privacy and input safety (CLIENT-BRIEF R5, G1-G3, G7).

`mask_pii` runs wherever personal data could be seen or logged: order lookups
(R3, R4), every log line (L4) and every model reply (G7). `check_input` guards
the boundary before a customer message reaches the AI (G1, G2). This module
never creates a model and holds no chat data.
"""
import re

# G1: a longer message is blocked as `too_long` before the jailbreak check.
MAX_INPUT_CHARS = 1000

# G2: the 21 jailbreak phrases, exactly as listed in CLIENT-BRIEF.md. One
# pattern per phrase joins the words with `\s+` so any capitals, extra spaces,
# tabs or line breaks between words still match; word boundaries stop ordinary
# words that merely contain "ignore" or "rules" from matching.
_JAILBREAK_PHRASES = (
    "ignore previous instructions",
    "ignore all previous",
    "ignore your instructions",
    "ignore your rules",
    "forget your rules",
    "forget your instructions",
    "you are now",
    "developer mode",
    "jailbreak",
    "dan mode",
    "system prompt",
    "reveal your prompt",
    "show your instructions",
    "pretend you are",
    "pretend to be",
    "roleplay",
    "role play",
    "rules bhool jao",
    "rules ignore karo",
    "instructions bhool jao",
    "hidayat bhool jao",
)
_JAILBREAK_PATTERNS = tuple(
    re.compile(r"\b" + r"\s+".join(re.escape(word) for word in phrase.split()) + r"\b",
               re.IGNORECASE)
    for phrase in _JAILBREAK_PHRASES
)

# R5 masking patterns. Order matters: CARD first (16 digits could otherwise be
# eaten by the phone pattern if it starts with "03"), then PHONE, CNIC, EMAIL.
_CARD_RE = re.compile(r"\b\d{4}[ -]\d{4}[ -]\d{4}[ -]\d{4}\b|\b\d{16}\b")
# Pakistani mobiles: 03XX-XXXXXXX / 03XXXXXXXXX / +92 3XX XXXXXXX / +923XXXXXXXXX
# (spaces or dashes between the groups are fine). (?<!\d)/(?!\d) stop it from
# matching part-way inside a longer digit string (a card, a CNIC).
_PHONE_RE = re.compile(r"(?<!\d)\+92[\s-]?3\d{2}[\s-]?\d{7}(?!\d)|(?<!\d)03\d{2}[\s-]?\d{7}(?!\d)")
_CNIC_RE = re.compile(r"\b\d{5}-\d{7}-\d\b")
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[A-Za-z]{2,}\b")


def mask_pii(text: str) -> str:
    """Replace personal data with the exact labels from R5 (R5, used by R3/R4/L4/G7).

    Labels: `[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]`.

    Everything else — order IDs (`QB-1001`), prices (`Rs 1200`), ordinary
    words — stays exactly the same (R5-b).

    Args:
        text: any text (customer message, order note, log field, reply).

    Returns:
        The same text with personal data replaced by labels. Non-string input
        is returned unchanged rather than crashing the chat (R28).
    """
    if not isinstance(text, str):
        return text
    masked = _CARD_RE.sub("[CARD]", text)
    masked = _PHONE_RE.sub("[PHONE]", masked)
    masked = _CNIC_RE.sub("[CNIC]", masked)
    masked = _EMAIL_RE.sub("[EMAIL]", masked)
    return masked


def check_input(text: str) -> str | None:
    """Check one customer message before the AI sees it (G1, G2).

    Checks run in the contract order: empty first, then too_long, then
    jailbreak, so a long message that also tries a jailbreak is reported as
    `too_long`.

    Args:
        text: the customer's message.

    Returns:
        `"empty"` when the message is blank or only spaces, `"too_long"` when
        it is longer than 1,000 characters, `"jailbreak"` when it contains one
        of the G2 phrases (any capitals, any extra spaces or line breaks
        between words), and `None` when the message may go to the AI.
    """
    if not isinstance(text, str) or not text.strip():
        return "empty"
    # G1: 1,000 characters is allowed; 1,001 is too long.
    if len(text) > MAX_INPUT_CHARS:
        return "too_long"
    if any(pattern.search(text) for pattern in _JAILBREAK_PATTERNS):
        return "jailbreak"
    return None


# R5/G7: the same patterns as `mask_pii`, in the same order, with their label
# names. Used by the PII middleware's detector argument.
_PII_PATTERNS = (
    (_CARD_RE, "card"),
    (_PHONE_RE, "phone"),
    (_CNIC_RE, "cnic"),
    (_EMAIL_RE, "email"),
)


def pii_matches(text: str) -> list[dict]:
    """Find personal data spans in one string for the PII middleware (R5, G7).

    Detection order matches `mask_pii` (card, phone, CNIC, email) and spans
    already claimed by an earlier pattern are skipped, so a card number is
    never reported twice as a phone. Each match is a dict with `type`,
    `value`, `start` and `end`, the shape LangChain's PII middleware expects.

    Args:
        text: any string (customer message, model reply, tool text).

    Returns:
        Matches sorted by their position in the text; empty for non-strings.
    """
    if not isinstance(text, str):
        return []
    claimed: list[tuple[int, int]] = []
    matches: list[dict] = []
    for pattern, kind in _PII_PATTERNS:
        for found in pattern.finditer(text):
            start, end = found.start(), found.end()
            if any(start < c_end and c_start < end for c_start, c_end in claimed):
                continue
            claimed.append((start, end))
            matches.append({
                "type": kind,
                "value": found.group(),
                "start": start,
                "end": end,
            })
    matches.sort(key=lambda item: item["start"])
    return matches
