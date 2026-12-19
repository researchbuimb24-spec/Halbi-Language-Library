"""Cleaning, Unicode normalization, and quality filtering for parallel corpora."""

from __future__ import annotations

import re

from halbi_translate.scripts import normalize_unicode

_URL_RE = re.compile(r"https?://\S+|www\.\S+")


def clean_sentence(text: str) -> str:
    """Normalize Unicode, remove stray URLs, and collapse whitespace."""
    cleaned = _URL_RE.sub("", text)
    return normalize_unicode(cleaned)


def passes_quality_filter(
    source_text: str,
    target_text: str,
    *,
    min_chars: int = 2,
    max_chars: int = 512,
    max_length_ratio: float = 3.5,
) -> tuple[bool, str]:
    """Filter empty, excessively long, or badly mismatched parallel sentence pairs."""
    src = source_text.strip()
    tgt = target_text.strip()
    if len(src) < min_chars or len(tgt) < min_chars:
        return False, "too_short"
    if len(src) > max_chars or len(tgt) > max_chars:
        return False, "too_long"
    ratio = max(len(src), len(tgt)) / max(1, min(len(src), len(tgt)))
    if ratio > max_length_ratio:
        return False, f"length_ratio_{ratio:.2f}"
    return True, "ok"
