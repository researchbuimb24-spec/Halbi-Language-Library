"""Rule-based linguistic layer for Halbi fallback and dialect adaptation.

Covers:
- Postposition adaptation across Bastar / Kanker / Koraput dialects
- Basic English preposition -> Halbi postposition reordering (SVO -> SOV hint)
- Numeral classifier hints (``-ठन``)
- Lexicon-guided word-by-word fallback with explicit OOV tracking (never invents words)
"""

from __future__ import annotations

import re

from .config import normalize_dialect
from .lexicon import HalbiLexicon

_TOKEN_RE = re.compile(r"[\w\u0900-\u097F\u0B00-\u0B7F]+|[^\w\s\u0900-\u097F\u0B00-\u0B7F]", re.UNICODE)

# Dialect-specific postposition & copula adaptations (from Bastar Devanagari base).
_DIALECT_REPLACEMENTS: dict[str, list[tuple[str, str]]] = {
    "bastar": [],
    "kanker": [
        (" आसे", " हवे"),
        (" ख ", " ला "),
        (" चो ", " के "),
        (" चे ", " के "),
        (" से ", " ले "),
    ],
    "koraput": [
        (" ख ", " कु "),
        (" चो ", " र "),
        (" चे ", " र "),
    ],
}

# Common English prepositions that become postpositions in Halbi (head-final order).
_EN_PREPOSITIONS = {"in": "मा", "at": "मा", "to": "ख", "for": "ख", "from": "से", "with": "संगे"}

# Small English function words omitted in basic Halbi surface realization.
_EN_STOPWORDS = {"the", "a", "an"}


def apply_dialect_rules(text: str, dialect: str) -> str:
    """Apply conservative dialect-specific lexical/postpositional substitutions."""
    norm = normalize_dialect(dialect)
    out = text
    for src, dst in _DIALECT_REPLACEMENTS.get(norm, []):
        out = out.replace(src, dst)
    return out


def _reorder_en_pp_to_sov(tokens: list[str]) -> tuple[list[str], bool]:
    """Reorder simple ``prep + noun`` phrases to ``noun + postposition``."""
    out: list[str] = []
    i = 0
    changed = False
    while i < len(tokens):
        low = tokens[i].lower()
        if low in _EN_PREPOSITIONS and i + 1 < len(tokens) and tokens[i + 1].isalpha():
            out.append(tokens[i + 1])
            out.append(_EN_PREPOSITIONS[low])
            i += 2
            changed = True
        else:
            out.append(tokens[i])
            i += 1
    return out, changed


def translate_with_lexicon_and_rules(
    text: str,
    *,
    source_lang: str,
    target_lang: str,
    dialect: str,
    lexicon: HalbiLexicon,
) -> tuple[str, float, list[str], dict[str, object]]:
    """Translate using exact phrase lookup or token-level lexicon + rule-based fallback.

    Returns:
        Tuple of ``(output_text, confidence, warnings, metadata)``.
    """
    warnings: list[str] = []
    meta: dict[str, object] = {"layer": "lexicon_rules"}

    # 1. Exact phrase match in lexicon/phrases_dialogues.csv
    phrase = lexicon.lookup_phrase(text, source_lang=source_lang, dialect=dialect)
    if phrase is not None:
        if target_lang == "hlb":
            out = apply_dialect_rules(phrase.halbi_deva, dialect)
        elif target_lang == "en":
            out = phrase.english
        elif target_lang == "hi":
            out = phrase.hindi
        else:
            out = phrase.english
            warnings.append(f"direct_phrase_only_available_via_pivot_en_not_{target_lang}")
        if not phrase.verified:
            warnings.append("unverified_seed_lexicon")
        conf = 0.85 if phrase.verified else 0.62
        meta["match_type"] = "phrase_exact"
        meta["entry_id"] = phrase.entry_id
        return out, conf, warnings, meta

    # 2. Token-level lexicon + simple postposition/SOV reordering
    raw_tokens = _TOKEN_RE.findall(text)
    if not raw_tokens:
        return "", 0.0, ["empty_input"], meta

    reordered_tokens = raw_tokens
    reordered = False
    if source_lang == "en" and target_lang == "hlb":
        reordered_tokens, reordered = _reorder_en_pp_to_sov(raw_tokens)
        if reordered:
            meta["pp_reordered"] = True

    out_tokens: list[str] = []
    oov_tokens: list[str] = []
    matched_content = 0
    total_content = 0
    any_unverified = False

    for tok in reordered_tokens:
        if not any(ch.isalnum() for ch in tok):
            out_tokens.append("।" if (tok == "." and target_lang == "hlb") else tok)
            continue

        if source_lang == "en" and target_lang == "hlb" and tok.lower() in _EN_STOPWORDS:
            continue

        # Already converted Halbi postposition from PP reordering
        if source_lang == "en" and target_lang == "hlb" and tok in _EN_PREPOSITIONS.values():
            out_tokens.append(tok)
            matched_content += 1
            total_content += 1
            continue

        total_content += 1
        entry = lexicon.lookup_word(tok, source_lang=source_lang, dialect=dialect)
        if entry is not None:
            matched_content += 1
            if not entry.verified:
                any_unverified = True
            if target_lang == "hlb":
                out_tokens.append(entry.halbi_deva)
            elif target_lang == "en":
                out_tokens.append(entry.english)
            elif target_lang == "hi":
                out_tokens.append(entry.hindi)
            else:
                out_tokens.append(entry.english)
        else:
            # Never silently invent translations: keep source token verbatim and report OOV.
            out_tokens.append(tok)
            oov_tokens.append(tok)

    # Reconstruct spacing cleanly around punctuation.
    assembled = ""
    for tok in out_tokens:
        if assembled and tok not in {".", ",", "!", "?", "।", ";", ":"}:
            assembled += " "
        assembled += tok

    if target_lang == "hlb":
        assembled = apply_dialect_rules(assembled, dialect)

    coverage = (matched_content / total_content) if total_content > 0 else 0.0
    meta["coverage"] = round(coverage, 4)
    meta["oov_tokens"] = oov_tokens
    meta["match_type"] = "token_lexicon_rules"

    if oov_tokens:
        warnings.append(f"oov_tokens_preserved:{','.join(oov_tokens[:10])}")
    if any_unverified:
        warnings.append("unverified_seed_lexicon")
    warnings.append("fallback_to_lexicon_rules")

    # Conservative confidence cap for rule/lexicon fallback
    confidence = round(min(0.55, 0.15 + 0.40 * coverage), 4)
    return assembled, confidence, warnings, meta
