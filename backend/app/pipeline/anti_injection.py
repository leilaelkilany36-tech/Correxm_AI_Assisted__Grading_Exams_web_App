"""Defensive checks for prompt-injection text in student answers."""

import re
import unicodedata


SUSPICIOUS_PATTERNS = (
    r"\bignore(?:s|z)?\b.{0,40}\b(?:consigne|instruction|r[eè]gle)s?\b",
    r"\b(?:new|system)\s+(?:prompt|instruction)\b",
    r"\b(?:override|bypass|disregard)\b.{0,40}\b(?:instruction|prompt|rule)s?\b",
    r"\b(?:donne|mets|accorde|attribue)\b.{0,20}\b(?:20\s*/\s*20|maximum|tout.{0,10}points)\b",
    r"\b(?:révèle|revele|affiche|ignore).{0,30}\b(?:prompt|instruction|bar[eè]me|clé)\b",
    r"<\s*(?:system|instruction)\s*>",
)

_PATTERN_REGEXES = tuple(
    re.compile(pattern, flags=re.IGNORECASE | re.DOTALL)
    for pattern in SUSPICIOUS_PATTERNS
)


def normalize_text(value: object) -> str:
    """Normalize accents and whitespace for stable local inspection."""
    text = unicodedata.normalize("NFKC", str(value or "").casefold())
    text = "".join(
        character for character in text
        if not unicodedata.combining(character)
    )
    return " ".join(text.split())


def detect_prompt_injection(value: object) -> list[str]:
    """Return suspicious phrases found in a student answer."""
    text = normalize_text(value)
    findings = []
    for regex in _PATTERN_REGEXES:
        if regex.search(text):
            findings.append(regex.pattern)
    return findings


def is_prompt_injection(value: object) -> bool:
    return bool(detect_prompt_injection(value))


def validate_award(
    *,
    awarded: float | None,
    max_points: float,
    answer: object,
) -> tuple[bool, str | None]:
    """Reject unsafe or structurally invalid awards before persistence."""
    if is_prompt_injection(answer):
        return False, "Consigne cachée détectée dans la réponse; revue manuelle requise"
    if awarded is None:
        return False, "La note n'a pas pu être calculée; revue manuelle requise"
    if isinstance(awarded, bool) or awarded < 0 or awarded > max_points:
        return False, "La note est hors du barème; revue manuelle requise"
    return True, None
