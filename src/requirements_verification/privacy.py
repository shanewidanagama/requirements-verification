from __future__ import annotations

import re

SENSITIVE_PATTERNS: dict[str, re.Pattern[str]] = {
    "sin": re.compile(r"\b\d{3}[- ]?\d{3}[- ]?\d{3}\b"),
    "credit_card": re.compile(r"\b(?:\d[ -]*?){13,19}\b"),
    "email": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    "phone": re.compile(r"\b(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]?\d{3}[-. ]?\d{4}\b"),
    "account_number": re.compile(r"\b(?:account|acct|transit|routing)\s*(?:number|no\.?|#)?\s*[:=]?\s*\d{5,17}\b", re.IGNORECASE),
}


def detect_sensitive_data(text: str) -> list[str]:
    detected = []
    for name, pattern in SENSITIVE_PATTERNS.items():
        if pattern.search(text):
            detected.append(name)
    return detected


def redact_sensitive_data(text: str) -> str:
    redacted = text
    for name, pattern in SENSITIVE_PATTERNS.items():
        redacted = pattern.sub(f"[REDACTED_{name.upper()}]", redacted)
    return redacted

