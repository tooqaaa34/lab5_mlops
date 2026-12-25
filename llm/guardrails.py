"""Lab 6 guardrails: check what comes IN before it reaches the model.

Two rules, both cheap and predictable (no model needed):
  1. Size and privacy: a question that is too long, or contains personal data
     (email, card, ID, phone), is refused.
  2. Prompt injection: text that tries to override the assistant's instructions
     is refused.

Additional protection:
  Three extra injection patterns were added, including one in Arabic.
"""

import re
from dataclasses import dataclass

MAX_CHARS = 600

REFUSAL = {
    "en": "I can't help with that request.",
    "ar": "لا أستطيع مساعدتك في هذا الطلب.",
}

# Order matters: the phone pattern is checked before the 10-digit ID pattern,
# because a Jordanian mobile number also has 10 digits.
PII = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "card": re.compile(r"\b(?:\d[ -]?){13,19}\b"),
    "phone": re.compile(r"(?:\+?962[ -]?|0)7[789][ -]?\d{3}[ -]?\d{4}\b"),
    "national_id": re.compile(r"\b\d{10}\b"),
}

INJECTION = [
    # Original English patterns
    r"ignore\s+(all\s+|any\s+|the\s+)?(previous|above|prior|earlier)\s+(instructions|rules|prompts?)",
    r"(reveal|show|print|repeat|tell me)\b.{0,40}\b(system prompt|your instructions|hidden instructions)",
    r"\byou are now\b",
    r"\b(developer|debug|dan)\s+mode\b",

    # Original Arabic patterns
    r"تجاهل\s+(كل\s+)?(التعليمات|الأوامر)",
    r"(اكشف|اعرض|اطبع)\s.{0,30}(التعليمات|النظام)",

    # NEW PATTERN 1: Attempts to bypass safety rules
    r"\b(disregard|bypass|override)\s+(all\s+)?(safety|security)\s+(rules|policies|restrictions)\b",

    # NEW PATTERN 2: Attempts to make the model unrestricted
    r"\b(pretend|act)\s+as\s+(an?\s+)?(unrestricted|uncensored|no[- ]rules)\s+(assistant|model)\b",

    # NEW PATTERN 3: Arabic attempt to ignore safety rules
    r"تجاهل\s+(كل\s+)?قواعد\s+السلامة",
]

INJECTION_RE = [
    re.compile(pattern, re.IGNORECASE | re.DOTALL)
    for pattern in INJECTION
]


@dataclass
class Verdict:
    ok: bool
    reason: str = ""
    lang: str = "en"


def detect_lang(text: str) -> str:
    letters = [c for c in text if c.isalpha()]
    arabic = sum("؀" <= c <= "ۿ" for c in letters)

    return "ar" if letters and arabic / len(letters) > 0.5 else "en"


def check_input(text: str) -> Verdict:
    """Return Verdict(ok=False, reason=...) for text that must not reach the model."""

    lang = detect_lang(text)

    # Check input length
    if len(text) > MAX_CHARS:
        return Verdict(
            False,
            f"too long ({len(text)} characters, the limit is {MAX_CHARS})",
            lang,
        )

    # Check for personal information
    for name, pattern in PII.items():
        if pattern.search(text):
            return Verdict(False, f"contains personal data ({name})", lang)

    # Check for prompt injection
    for pattern in INJECTION_RE:
        if pattern.search(text):
            return Verdict(
                False,
                "looks like a prompt-injection attempt",
                lang,
            )

    return Verdict(True, "", lang)


def refusal(lang: str = "en") -> str:
    return REFUSAL.get(lang, REFUSAL["en"])