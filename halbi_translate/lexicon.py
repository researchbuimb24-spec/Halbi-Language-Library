"""Loader and bidirectional lookup for the structured Halbi lexicon."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from .config import DEFAULT_LEXICON_DIR, normalize_dialect


@dataclass(frozen=True, slots=True)
class LexiconEntry:
    """Single word or phrase entry from ``lexicon/``."""

    entry_id: str
    category: str
    english: str
    hindi: str
    halbi_deva: str
    halbi_latin: str
    halbi_odia: str
    pos: str
    dialect: str
    verified: bool
    source: str
    notes: str = ""


class HalbiLexicon:
    """In-memory index over ``core_vocabulary.csv``, ``phrases_dialogues.csv``, and grammar tables."""

    def __init__(self, lexicon_dir: Path | str | None = None) -> None:
        self.lexicon_dir = Path(lexicon_dir) if lexicon_dir else DEFAULT_LEXICON_DIR
        self.entries: list[LexiconEntry] = []
        self.phrases: list[LexiconEntry] = []
        self._by_en: dict[str, list[LexiconEntry]] = {}
        self._by_hi: dict[str, list[LexiconEntry]] = {}
        self._by_hlb_deva: dict[str, list[LexiconEntry]] = {}
        self._by_hlb_latin: dict[str, list[LexiconEntry]] = {}
        self._phrase_by_en: dict[str, list[LexiconEntry]] = {}
        self._phrase_by_hi: dict[str, list[LexiconEntry]] = {}
        self._phrase_by_hlb: dict[str, list[LexiconEntry]] = {}
        self.postpositions: list[dict[str, object]] = []
        self.pronouns: dict[str, object] = {}
        self.verbs: dict[str, object] = {}
        self._load()

    def _index_entry(self, entry: LexiconEntry, *, is_phrase: bool = False) -> None:
        en_key = entry.english.strip().lower().rstrip(".!?")
        hi_key = entry.hindi.strip().rstrip("।.!?")
        hlb_key = entry.halbi_deva.strip().rstrip("।.!?")
        hlb_lat_key = entry.halbi_latin.strip().lower().rstrip(".!?")

        if is_phrase:
            self.phrases.append(entry)
            if en_key:
                self._phrase_by_en.setdefault(en_key, []).append(entry)
            if hi_key:
                self._phrase_by_hi.setdefault(hi_key, []).append(entry)
            if hlb_key:
                self._phrase_by_hlb.setdefault(hlb_key, []).append(entry)
        else:
            self.entries.append(entry)
            if en_key:
                self._by_en.setdefault(en_key, []).append(entry)
            if hi_key:
                self._by_hi.setdefault(hi_key, []).append(entry)
            if hlb_key:
                self._by_hlb_deva.setdefault(hlb_key, []).append(entry)
            if hlb_lat_key:
                self._by_hlb_latin.setdefault(hlb_lat_key, []).append(entry)

    def _load(self) -> None:
        vocab_path = self.lexicon_dir / "core_vocabulary.csv"
        if vocab_path.exists():
            with vocab_path.open("r", encoding="utf-8", newline="") as fh:
                for row in csv.DictReader(fh):
                    entry = LexiconEntry(
                        entry_id=row.get("id", ""),
                        category=row.get("category", ""),
                        english=row.get("english", ""),
                        hindi=row.get("hindi", ""),
                        halbi_deva=row.get("halbi_deva", ""),
                        halbi_odia=row.get("halbi_odia", ""),
                        halbi_latin=row.get("halbi_latin", ""),
                        pos=row.get("pos", ""),
                        dialect=row.get("dialect", "common"),
                        verified=row.get("verified", "false").strip().lower() == "true",
                        source=row.get("source", ""),
                        notes=row.get("notes", ""),
                    )
                    self._index_entry(entry, is_phrase=False)

        phrases_path = self.lexicon_dir / "phrases_dialogues.csv"
        if phrases_path.exists():
            with phrases_path.open("r", encoding="utf-8", newline="") as fh:
                for row in csv.DictReader(fh):
                    entry = LexiconEntry(
                        entry_id=row.get("id", ""),
                        category=row.get("category", ""),
                        english=row.get("english", ""),
                        hindi=row.get("hindi", ""),
                        halbi_deva=row.get("halbi_deva", ""),
                        halbi_odia="",
                        halbi_latin=row.get("halbi_latin", ""),
                        pos="PHRASE",
                        dialect=row.get("dialect", "common"),
                        verified=row.get("verified", "false").strip().lower() == "true",
                        source=row.get("source", ""),
                        notes=row.get("notes", ""),
                    )
                    self._index_entry(entry, is_phrase=True)

        postp_path = self.lexicon_dir / "postpositions.json"
        if postp_path.exists():
            data = json.loads(postp_path.read_text(encoding="utf-8"))
            self.postpositions = list(data.get("postpositions", []))

        pron_path = self.lexicon_dir / "pronouns.json"
        if pron_path.exists():
            self.pronouns = json.loads(pron_path.read_text(encoding="utf-8"))

        verb_path = self.lexicon_dir / "verbs_conjugation.json"
        if verb_path.exists():
            self.verbs = json.loads(verb_path.read_text(encoding="utf-8"))

    @staticmethod
    def _pick_for_dialect(candidates: list[LexiconEntry], dialect: str) -> LexiconEntry | None:
        if not candidates:
            return None
        norm_dialect = normalize_dialect(dialect)
        for cand in candidates:
            if cand.dialect == norm_dialect:
                return cand
        for cand in candidates:
            if cand.dialect in ("common", "bastar"):
                return cand
        return candidates[0]

    def lookup_phrase(self, text: str, source_lang: str, dialect: str = "bastar") -> LexiconEntry | None:
        """Exact normalized lookup in ``phrases_dialogues.csv``."""
        key_en = text.strip().lower().rstrip(".!?")
        key_hi = text.strip().rstrip("।.!?")
        if source_lang == "en":
            return self._pick_for_dialect(self._phrase_by_en.get(key_en, []), dialect)
        if source_lang == "hi":
            return self._pick_for_dialect(self._phrase_by_hi.get(key_hi, []), dialect)
        if source_lang == "hlb":
            return self._pick_for_dialect(self._phrase_by_hlb.get(key_hi, []), dialect)
        return None

    def lookup_word(self, token: str, source_lang: str, dialect: str = "bastar") -> LexiconEntry | None:
        """Look up a single token in the core vocabulary."""
        if source_lang == "en":
            return self._pick_for_dialect(self._by_en.get(token.strip().lower(), []), dialect)
        if source_lang in ("hi", "hne", "mr"):
            return self._pick_for_dialect(self._by_hi.get(token.strip(), []), dialect)
        if source_lang == "hlb":
            found = self._by_hlb_deva.get(token.strip(), [])
            if not found:
                found = self._by_hlb_latin.get(token.strip().lower(), [])
            return self._pick_for_dialect(found, dialect)
        return None

    def stats(self) -> dict[str, int]:
        """Return counts of loaded entries and native-verified entries."""
        verified_words = sum(1 for e in self.entries if e.verified)
        verified_phrases = sum(1 for e in self.phrases if e.verified)
        return {
            "core_words": len(self.entries),
            "verified_core_words": verified_words,
            "phrases": len(self.phrases),
            "verified_phrases": verified_phrases,
            "postpositions": len(self.postpositions),
        }
