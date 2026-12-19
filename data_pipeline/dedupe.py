"""Exact and normalized deduplication for parallel records."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable


def _fingerprint(source_text: str, target_text: str) -> str:
    norm_s = re.sub(r"\s+", " ", source_text.strip().lower())
    norm_t = re.sub(r"\s+", " ", target_text.strip().lower())
    return hashlib.sha256(f"{norm_s}\t{norm_t}".encode("utf-8")).hexdigest()


def deduplicate_pairs(records: Iterable[dict[str, object]]) -> list[dict[str, object]]:
    """Remove duplicate ``(source_text, target_text)`` pairs while preserving order."""
    seen: set[str] = set()
    kept: list[dict[str, object]] = []
    for rec in records:
        fp = _fingerprint(str(rec.get("source_text", "")), str(rec.get("target_text", "")))
        if fp not in seen:
            seen.add(fp)
            kept.append(rec)
    return kept
