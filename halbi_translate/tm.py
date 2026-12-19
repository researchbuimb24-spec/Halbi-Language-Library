"""Exact and fuzzy Translation Memory (TM) for Halbi."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

from .config import DEFAULT_TM_PATH


def _normalize_key(text: str) -> str:
    cleaned = text.strip().lower()
    cleaned = re.sub(r"[।.,!?;:\"'()\[\]]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


@dataclass(frozen=True, slots=True)
class TMMatch:
    """Result from a translation memory lookup."""

    source_text: str
    target_text: str
    source_lang: str
    target_lang: str
    dialect: str
    score: float
    exact: bool
    verified: bool
    origin: str = "tm"


class TranslationMemory:
    """Lightweight JSONL-backed translation memory with exact and fuzzy matching."""

    def __init__(self, path: Path | str | None = None, *, fuzzy_threshold: float = 0.78) -> None:
        self.path = Path(path) if path else DEFAULT_TM_PATH
        self.fuzzy_threshold = fuzzy_threshold
        self._records: list[dict[str, object]] = []
        self._exact_index: dict[tuple[str, str, str, str], dict[str, object]] = {}
        if self.path.exists():
            self.load(self.path)

    def add(
        self,
        source_text: str,
        target_text: str,
        *,
        source_lang: str,
        target_lang: str,
        dialect: str = "bastar",
        verified: bool = False,
        origin: str = "manual",
    ) -> None:
        """Insert a parallel segment into memory."""
        record = {
            "source_text": source_text.strip(),
            "target_text": target_text.strip(),
            "source_lang": source_lang,
            "target_lang": target_lang,
            "dialect": dialect,
            "verified": bool(verified),
            "origin": origin,
            "_norm": _normalize_key(source_text),
        }
        self._records.append(record)
        key = (source_lang, target_lang, dialect, str(record["_norm"]))
        # Do not overwrite a verified entry with an unverified one.
        existing = self._exact_index.get(key)
        if existing is None or (verified or not existing.get("verified")):
            self._exact_index[key] = record

    def load(self, path: Path | str) -> int:
        """Load JSONL entries from disk. Returns number of loaded rows."""
        p = Path(path)
        count = 0
        with p.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                obj = json.loads(line)
                self.add(
                    source_text=str(obj["source_text"]),
                    target_text=str(obj["target_text"]),
                    source_lang=str(obj["source_lang"]),
                    target_lang=str(obj["target_lang"]),
                    dialect=str(obj.get("dialect", "bastar")),
                    verified=bool(obj.get("verified", False)),
                    origin=str(obj.get("origin", "tm_file")),
                )
                count += 1
        return count

    def save(self, path: Path | str | None = None) -> Path:
        """Persist current TM entries to JSONL."""
        target = Path(path) if path else self.path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as fh:
            for rec in self._records:
                payload = {k: v for k, v in rec.items() if not k.startswith("_")}
                fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
        return target

    def lookup(
        self,
        text: str,
        *,
        source_lang: str,
        target_lang: str,
        dialect: str = "bastar",
        max_alternatives: int = 3,
    ) -> list[TMMatch]:
        """Return exact match (score=1.0) or top fuzzy matches above threshold."""
        norm = _normalize_key(text)
        if not norm:
            return []

        exact_key = (source_lang, target_lang, dialect, norm)
        exact_rec = self._exact_index.get(exact_key)
        if exact_rec is None and dialect != "bastar":
            exact_rec = self._exact_index.get((source_lang, target_lang, "bastar", norm))
        if exact_rec is not None:
            return [
                TMMatch(
                    source_text=str(exact_rec["source_text"]),
                    target_text=str(exact_rec["target_text"]),
                    source_lang=source_lang,
                    target_lang=target_lang,
                    dialect=str(exact_rec["dialect"]),
                    score=1.0,
                    exact=True,
                    verified=bool(exact_rec["verified"]),
                    origin=str(exact_rec["origin"]),
                )
            ]

        scored: list[TMMatch] = []
        for rec in self._records:
            if rec["source_lang"] != source_lang or rec["target_lang"] != target_lang:
                continue
            cand_norm = str(rec["_norm"])
            score = SequenceMatcher(None, norm, cand_norm).ratio()
            if score >= self.fuzzy_threshold:
                scored.append(
                    TMMatch(
                        source_text=str(rec["source_text"]),
                        target_text=str(rec["target_text"]),
                        source_lang=source_lang,
                        target_lang=target_lang,
                        dialect=str(rec["dialect"]),
                        score=round(score, 4),
                        exact=False,
                        verified=bool(rec["verified"]),
                        origin=str(rec["origin"]),
                    )
                )
        scored.sort(key=lambda m: (m.score, m.verified), reverse=True)
        return scored[:max_alternatives]

    def __len__(self) -> int:
        return len(self._records)
