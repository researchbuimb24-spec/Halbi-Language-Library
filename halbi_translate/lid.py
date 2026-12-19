"""Language identification tailored for Halbi vs. neighboring Indo-Aryan languages.

Distinguishing Halbi (``hlb``) from Chhattisgarhi (``hne``), Hindi (``hi``),
Marathi (``mr``), and Odia (``or``) is challenging because they share Devanagari
(or Odia) script and heavy lexical overlap. This module combines script cues with
high-signal function words, morphological suffixes, and explicit ambiguity flags
so downstream pipelines can route borderline sentences to human verification.
"""

from __future__ import annotations

import re

from .scripts import detect_script, normalize_unicode
from .types import LanguageDetectionResult

_TOKEN_RE = re.compile(r"[\w\u0900-\u097F\u0B00-\u0B7F]+", re.UNICODE)

# High-signal lexical markers per language (Devanagari + Latin tokens).
_MARKERS: dict[str, set[str]] = {
    "hlb": {
        "मी", "हमन", "हुन", "एन", "हुनमन", "हुनमॅन", "एनमन", "गेलो", "गेली", "गेला",
        "जजसे", "जसोत", "आसे", "आसय", "नाय", "काये", "कथ", "ख", "को", "मोर", "तोर",
        "बस्तर", "हल्बी", "जेवण", "भात", "पान", "हाट", "पिला", "पिलामन", "चो", "चे",
        "mi", "haman", "hun", "hunman", "gelo", "geli", "gela", "aase", "nay", "halbi",
        "bastari", "pilaman", "kaye",
    },
    "hne": {
        "मोर", "तोर", "ओखर", "मन", "हवै", "हवे", "आवय", "नाहि", "काबर", "कइसे",
        "जाहूं", "जाबो", "गइस", "कहत", "छत्तीसगढ़ी", "ला", "मा", "ले", "अउ", "त",
        "हवय", "मोर", "तैं", "तुमन", "हमर",
        "kabar", "kaise", "au", "hawai", "have", "gais", "chhattisgarhi", "okhar",
    },
    "hi": {
        "मैं", "हम", "आप", "यह", "वह", "है", "हैं", "था", "थी", "थे", "नहीं", "क्या",
        "क्यों", "कैसे", "और", "के", "की", "का", "में", "से", "को", "पर", "गया", "गई",
        "गए", "करना", "रहा", "रही", "रहे", "बहुत", "लेकिन",
        "main", "hai", "hain", "nahi", "kya", "kaise", "aur", "mein", "gaya", "bahut",
    },
    "mr": {
        "मी", "आम्ही", "तुम्ही", "तो", "ती", "ते", "आहे", "आहेत", "नाही", "काय", "कसे",
        "आणि", "च्या", "ची", "चा", "मध्ये", "पासून", "ला", "गेला", "गेली", "गेले", "होते",
        "ahe", "ahet", "nahi", "kay", "kase", "ani", "madhye",
    },
    "en": {
        "the", "is", "are", "was", "were", "and", "or", "to", "of", "in", "that",
        "this", "have", "has", "for", "with", "not", "you", "we", "they", "what",
        "where", "how", "hello", "good", "morning", "thank", "market", "house", "water",
    },
}

# Halbi-specific suffixes (animate plural -मन/-मॅन, classifier -ठन, locative -मा, etc.)
_HALBI_SUFFIXES = ("मन", "मॅन", "ठन", "लो", "ली", "जसे", "सोत", "चो", "चे")


def detect_language_detailed(text: str) -> LanguageDetectionResult:
    """Identify the language of ``text`` with candidate scores and ambiguity flags."""
    cleaned = normalize_unicode(text)
    if not cleaned:
        return LanguageDetectionResult(
            language="en",
            confidence=0.0,
            script="latin",
            candidates={},
            ambiguous=True,
            warnings=["empty_input"],
        )

    script = detect_script(cleaned)
    tokens = [t.lower() for t in _TOKEN_RE.findall(cleaned)]
    warnings: list[str] = []

    if script == "odia":
        # Odia script could be either Odia or Koraput-dialect Halbi.
        hlb_hits = sum(1 for t in tokens if t in _MARKERS["hlb"])
        candidates = {"or": 0.72, "hlb": 0.28 + min(0.3, hlb_hits * 0.12)}
        total = sum(candidates.values())
        norm = {k: round(v / total, 4) for k, v in candidates.items()}
        best = max(norm, key=lambda k: norm[k])
        warnings.append("odia_script_ambiguous_with_koraput_halbi")
        return LanguageDetectionResult(
            language=best,
            confidence=norm[best],
            script=script,
            candidates=norm,
            ambiguous=True,
            warnings=warnings,
        )

    scores: dict[str, float] = {lang: 0.0 for lang in _MARKERS}
    for tok in tokens:
        for lang, marker_set in _MARKERS.items():
            if tok in marker_set:
                scores[lang] += 1.0
        if script == "devanagari" and len(tok) >= 3:
            if tok.endswith(_HALBI_SUFFIXES):
                scores["hlb"] += 0.6
            if tok.endswith(("िस", "बो", "हूं")):
                scores["hne"] += 0.6
            if tok.endswith(("आहे", "मध्ये", "ल्या")):
                scores["mr"] += 0.6

    # Script prior
    if script == "devanagari":
        scores["hi"] += 0.25
        scores["hlb"] += 0.2
        scores["hne"] += 0.2
        scores["mr"] += 0.1
    elif script == "latin":
        scores["en"] += 0.35

    total = sum(scores.values())
    if total == 0:
        default_lang = "en" if script == "latin" else "hi"
        return LanguageDetectionResult(
            language=default_lang,
            confidence=0.35,
            script=script,
            candidates={default_lang: 0.35},
            ambiguous=True,
            warnings=["low_signal_language_id"],
        )

    probs = {k: round(v / total, 4) for k, v in scores.items() if v > 0}
    ordered = sorted(probs.items(), key=lambda kv: kv[1], reverse=True)
    top_lang, top_prob = ordered[0]
    second_prob = ordered[1][1] if len(ordered) > 1 else 0.0
    ambiguous = (top_prob - second_prob) < 0.18 or top_prob < 0.55

    if ambiguous and script == "devanagari":
        warnings.append("ambiguous_devanagari_indo_aryan_verify_manually")

    return LanguageDetectionResult(
        language=top_lang,
        confidence=top_prob,
        script=script,
        candidates=probs,
        ambiguous=ambiguous,
        warnings=warnings,
    )


def detect_language(text: str) -> str:
    """Return the predicted ISO language code for ``text`` (e.g. ``'hlb'``, ``'hi'``, ``'en'``)."""
    return detect_language_detailed(text).language
