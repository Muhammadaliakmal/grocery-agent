"""Privacy and input safety (CLIENT-BRIEF R5, G1-G3).

`mask_pii` runs wherever personal data could be seen or logged: order lookups
(R3, R4), every log line (L4) and every model reply (G7). `check_input` arrives
with Feature 3 (guardrails G1-G2) — this module never creates a model.
"""
import re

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
