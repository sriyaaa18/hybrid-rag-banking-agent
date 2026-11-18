"""
LESSON 2 - PII masking

Purpose: Finds card numbers, PAN, Aadhaar, phone numbers and emails in text and swaps them for tokens like <CARD_1>, BEFORE anything reaches the AI or the logs.
You will learn: regex, Luhn checksum, dataclasses, closures

TODO: fill this in during Lesson 2.
"""
import re
import unicodedata
from dataclasses import dataclass, field

# --- Patterns: what each kind of personal data looks like ---
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
PAN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
CARD = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")
AADHAAR = re.compile(r"\b[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}\b")
PHONE = re.compile(r"(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")


def normalize(text: str) -> str:
    """Make sneaky characters plain BEFORE matching (Lesson 16 red-team fix).
    NFKC turns look-alikes into normal characters: non-breaking space -> space, full-width digits -> 0-9.
    Then we drop invisible control/format characters (NUL, zero-width space, right-to-left override)."""
    text = unicodedata.normalize("NFKC", text)
    return "".join(ch for ch in text if ch in "\n\t" or unicodedata.category(ch)[0] != "C")


def luhn_ok(digits: str) -> bool:
    """Luhn checksum: real card numbers pass it, random digit strings usually don't."""
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


@dataclass
class MaskResult:
    text: str
    mapping: dict[str, str] = field(default_factory=dict)  # token -> original value


def _token_for(kind: str, value: str, mapping: dict[str, str]) -> str:
    """Same value -> same token. A new value gets the next number: <CARD_1>, <CARD_2>, ..."""
    for token, original in mapping.items():
        if original == value:
            return token
    n = sum(1 for t in mapping if t.startswith(f"<{kind}_")) + 1
    token = f"<{kind}_{n}>"
    mapping[token] = value
    return token


def mask_pii(text: str, mapping: dict[str, str] | None = None) -> MaskResult:
    """Replace personal data with tokens like <CARD_1> before text reaches the LLM or the logs."""
    mapping = dict(mapping or {})
    text = normalize(text)

    def replace_with(kind):
        return lambda m: _token_for(kind, m.group(0), mapping)

    def replace_card(m):
        digits = re.sub(r"\D", "", m.group(0))
        if luhn_ok(digits):
            return _token_for("CARD", m.group(0), mapping)
        return m.group(0)

    text = EMAIL.sub(replace_with("EMAIL"), text)
    text = PAN.sub(replace_with("PAN"), text)
    text = CARD.sub(replace_card, text)
    text = AADHAAR.sub(replace_with("AADHAAR"), text)
    text = PHONE.sub(replace_with("PHONE"), text)
    return MaskResult(text=text, mapping=mapping)


def unmask(text: str, mapping: dict[str, str]) -> str:
    """Put the original values back. Only ever done at the very edge, never before the LLM."""
    for token, original in mapping.items():
        text = text.replace(token, original)
    return text


def display_card(last4: str) -> str:
    """The only safe way to show a card number."""
    return f"XXXX-XXXX-XXXX-{last4}"


