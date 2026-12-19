"""Script normalization and Devanagari <-> Odia <-> Latin conversion for Halbi."""

from __future__ import annotations

import re
import unicodedata

from .config import normalize_script

# Unicode block starts: Devanagari (U+0900) and Odia (U+0B00) share aligned offsets.
DEVA_START = 0x0900
DEVA_END = 0x097F
ORYA_START = 0x0B00
ORYA_END = 0x0B7F
DEVA_TO_ORYA_OFFSET = ORYA_START - DEVA_START  # 0x0200

# Characters in Devanagari that have specific Odia equivalents or fallbacks.
_DEVA_TO_ORYA_SPECIAL: dict[str, str] = {
    "।": "।",
    "॥": "॥",
    "ँ": "ଁ",
    "ं": "ଂ",
    "ः": "ଃ",
    "अ": "ଅ",
    "आ": "ଆ",
    "इ": "ଇ",
    "ई": "ଈ",
    "उ": "ଉ",
    "ऊ": "ଊ",
    "ऋ": "ଋ",
    "ए": "ଏ",
    "ऐ": "ଐ",
    "ओ": "ଓ",
    "औ": "ଔ",
    "ऑ": "ଓ",
    "ऍ": "ଏ",
    "ॲ": "ଏ",
    "क": "କ",
    "ख": "ଖ",
    "ग": "ଗ",
    "घ": "ଘ",
    "ङ": "ଙ",
    "च": "ଚ",
    "छ": "ଛ",
    "ज": "ଜ",
    "झ": "ଝ",
    "ञ": "ଞ",
    "ट": "ଟ",
    "ठ": "ଠ",
    "ड": "ଡ",
    "ढ": "ଢ",
    "ण": "ଣ",
    "त": "ତ",
    "थ": "ଥ",
    "द": "ଦ",
    "ध": "ଧ",
    "न": "ନ",
    "प": "ପ",
    "फ": "ଫ",
    "ब": "ବ",
    "भ": "ଭ",
    "म": "ମ",
    "य": "ଯ",
    "र": "ର",
    "ल": "ଲ",
    "ळ": "ଳ",
    "व": "ଵ",
    "श": "ଶ",
    "ष": "ଷ",
    "स": "ସ",
    "ह": "ହ",
    "ा": "ା",
    "ि": "ି",
    "ी": "ୀ",
    "ु": "ୁ",
    "ू": "ୂ",
    "ृ": "ୃ",
    "े": "େ",
    "ै": "ୈ",
    "ो": "ୋ",
    "ौ": "ୌ",
    "ॉ": "ୋ",
    "ॅ": "େ",
    "्": "୍",
    "़": "଼",
    "ड़": "ଡ଼",
    "ढ़": "ଢ଼",
    "०": "୦",
    "१": "୧",
    "२": "୨",
    "३": "୩",
    "४": "୪",
    "५": "୫",
    "६": "୬",
    "७": "୭",
    "८": "୮",
    "९": "୯",
}

_ORYA_TO_DEVA_SPECIAL: dict[str, str] = {}
for _deva_ch, _orya_ch in _DEVA_TO_ORYA_SPECIAL.items():
    if len(_deva_ch) == 1:
        _ORYA_TO_DEVA_SPECIAL.setdefault(_orya_ch, _deva_ch)
_ORYA_TO_DEVA_SPECIAL.update(
    {
        "ୟ": "य",
        "ୱ": "व",
        "ଵ": "व",
        "ଡ଼": "ड़",
        "ଢ଼": "ढ़",
        "ଁ": "ँ",
        "ଂ": "ं",
        "ଃ": "ः",
    }
)

# Devanagari -> Latin (practical IAST-adjacent scheme used for Halbi literacy/NLP)
_DEVA_VOWELS: dict[str, str] = {
    "अ": "a",
    "आ": "aa",
    "इ": "i",
    "ई": "ee",
    "उ": "u",
    "ऊ": "oo",
    "ऋ": "ri",
    "ए": "e",
    "ऐ": "ai",
    "ओ": "o",
    "औ": "au",
    "ऑ": "o",
    "ऍ": "e",
    "ॲ": "a",
}

_DEVA_MATRAS: dict[str, str] = {
    "ा": "aa",
    "ि": "i",
    "ी": "ee",
    "ु": "u",
    "ू": "oo",
    "ृ": "ri",
    "े": "e",
    "ै": "ai",
    "ो": "o",
    "ौ": "au",
    "ॉ": "o",
    "ॅ": "e",
}

_DEVA_CONSONANTS: dict[str, str] = {
    "क": "k",
    "ख": "kh",
    "ग": "g",
    "घ": "gh",
    "ङ": "ng",
    "च": "ch",
    "छ": "chh",
    "ज": "j",
    "झ": "jh",
    "ञ": "ny",
    "ट": "t",
    "ठ": "th",
    "ड": "d",
    "ढ": "dh",
    "ण": "n",
    "त": "t",
    "थ": "th",
    "द": "d",
    "ध": "dh",
    "न": "n",
    "प": "p",
    "फ": "ph",
    "ब": "b",
    "भ": "bh",
    "म": "m",
    "य": "y",
    "र": "r",
    "ल": "l",
    "ळ": "l",
    "व": "v",
    "श": "sh",
    "ष": "sh",
    "स": "s",
    "ह": "h",
    "क़": "q",
    "ख़": "kh",
    "ग़": "gh",
    "ज़": "z",
    "ड़": "r",
    "ढ़": "rh",
    "फ़": "f",
}

_DEVA_SIGNS: dict[str, str] = {
    "ं": "n",
    "ँ": "n",
    "ः": "h",
    "।": ".",
    "॥": ".",
    "०": "0",
    "१": "1",
    "२": "2",
    "३": "3",
    "४": "4",
    "५": "5",
    "६": "6",
    "७": "7",
    "८": "8",
    "९": "9",
}

_LATIN_TO_DEVA_CONSONANTS: list[tuple[str, str]] = [
    ("chh", "छ"),
    ("kh", "ख"),
    ("gh", "घ"),
    ("ng", "ङ"),
    ("ch", "च"),
    ("jh", "झ"),
    ("ny", "ञ"),
    ("th", "थ"),
    ("dh", "ध"),
    ("ph", "फ"),
    ("bh", "भ"),
    ("sh", "श"),
    ("rh", "ढ़"),
    ("k", "क"),
    ("g", "ग"),
    ("j", "ज"),
    ("t", "त"),
    ("d", "द"),
    ("n", "न"),
    ("p", "प"),
    ("f", "फ"),
    ("b", "ब"),
    ("m", "म"),
    ("y", "य"),
    ("r", "र"),
    ("l", "ल"),
    ("v", "व"),
    ("w", "व"),
    ("s", "स"),
    ("h", "ह"),
    ("z", "ज़"),
    ("q", "क"),
]

_LATIN_TO_DEVA_VOWELS: list[tuple[str, str, str]] = [
    ("aa", "आ", "ा"),
    ("ee", "ई", "ी"),
    ("oo", "ऊ", "ू"),
    ("ai", "ऐ", "ै"),
    ("au", "औ", "ौ"),
    ("ri", "ऋ", "ृ"),
    ("a", "अ", ""),
    ("i", "इ", "ि"),
    ("u", "उ", "ु"),
    ("e", "ए", "े"),
    ("o", "ओ", "ो"),
]

_VIRAMA = "्"


def normalize_unicode(text: str) -> str:
    """Normalize Unicode to NFC, strip zero-width clutter, and collapse excess whitespace."""
    if not text:
        return ""
    norm = unicodedata.normalize("NFC", text)
    # Remove BOM and zero-width space; preserve ZWNJ/ZWJ only where meaningful
    norm = norm.replace("\ufeff", "").replace("\u200b", "")
    norm = re.sub(r"[ \t]+", " ", norm)
    return norm.strip()


def detect_script(text: str) -> str:
    """Detect the dominant script of ``text``: ``devanagari``, ``odia``, or ``latin``."""
    counts = {"devanagari": 0, "odia": 0, "latin": 0}
    for ch in text:
        cp = ord(ch)
        if DEVA_START <= cp <= DEVA_END:
            counts["devanagari"] += 1
        elif ORYA_START <= cp <= ORYA_END:
            counts["odia"] += 1
        elif ("a" <= ch.lower() <= "z") and ch.isascii():
            counts["latin"] += 1
    dominant = max(counts, key=lambda k: counts[k])
    if counts[dominant] == 0:
        return "latin"
    return dominant


def devanagari_to_odia(text: str) -> str:
    """Transliterate Devanagari text into Odia script."""
    text = normalize_unicode(text)
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        # Handle nukta digraphs (ड़, ढ़)
        if i + 1 < n and text[i : i + 2] in _DEVA_TO_ORYA_SPECIAL:
            out.append(_DEVA_TO_ORYA_SPECIAL[text[i : i + 2]])
            i += 2
            continue
        if ch in _DEVA_TO_ORYA_SPECIAL:
            out.append(_DEVA_TO_ORYA_SPECIAL[ch])
        else:
            cp = ord(ch)
            if DEVA_START <= cp <= DEVA_END:
                # Fallback block mapping for rare codepoints in the shared range
                out.append(chr(cp + DEVA_TO_ORYA_OFFSET))
            else:
                out.append(ch)
        i += 1
    return "".join(out)


def odia_to_devanagari(text: str) -> str:
    """Transliterate Odia text into Devanagari script."""
    text = normalize_unicode(text)
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        if i + 1 < n and text[i : i + 2] in _ORYA_TO_DEVA_SPECIAL:
            out.append(_ORYA_TO_DEVA_SPECIAL[text[i : i + 2]])
            i += 2
            continue
        ch = text[i]
        if ch in _ORYA_TO_DEVA_SPECIAL:
            out.append(_ORYA_TO_DEVA_SPECIAL[ch])
        else:
            cp = ord(ch)
            if ORYA_START <= cp <= ORYA_END:
                out.append(chr(cp - DEVA_TO_ORYA_OFFSET))
            else:
                out.append(ch)
        i += 1
    return "".join(out)


def devanagari_to_latin(text: str) -> str:
    """Transliterate Devanagari text into a readable phonetic Latin romanization."""
    text = normalize_unicode(text)
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        # Check nukta consonant pairs first
        if i + 1 < n and text[i : i + 2] in _DEVA_CONSONANTS:
            cons = _DEVA_CONSONANTS[text[i : i + 2]]
            i += 2
            if i < n and text[i] == _VIRAMA:
                out.append(cons)
                i += 1
            elif i < n and text[i] in _DEVA_MATRAS:
                out.append(cons + _DEVA_MATRAS[text[i]])
                i += 1
            else:
                # Word-final schwa deletion is common in modern Halbi/Hindi
                is_word_end = i == n or not (DEVA_START <= ord(text[i]) <= DEVA_END)
                out.append(cons if is_word_end else cons + "a")
            continue

        ch = text[i]
        if ch in _DEVA_CONSONANTS:
            cons = _DEVA_CONSONANTS[ch]
            i += 1
            if i < n and text[i] == _VIRAMA:
                out.append(cons)
                i += 1
            elif i < n and text[i] in _DEVA_MATRAS:
                out.append(cons + _DEVA_MATRAS[text[i]])
                i += 1
            else:
                is_word_end = i == n or not (DEVA_START <= ord(text[i]) <= DEVA_END)
                out.append(cons if is_word_end else cons + "a")
        elif ch in _DEVA_VOWELS:
            out.append(_DEVA_VOWELS[ch])
            i += 1
        elif ch in _DEVA_MATRAS:
            out.append(_DEVA_MATRAS[ch])
            i += 1
        elif ch in _DEVA_SIGNS:
            out.append(_DEVA_SIGNS[ch])
            i += 1
        elif ch == _VIRAMA or ch == "़":
            i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _match_prefix(text: str, pos: int, table: list[tuple[str, ...]]) -> tuple[tuple[str, ...] | None, int]:
    for entry in table:
        token = entry[0]
        if text.startswith(token, pos):
            return entry, len(token)
    return None, 0


def latin_to_devanagari(text: str) -> str:
    """Convert phonetic Latin romanization into Devanagari script (best-effort)."""
    text = normalize_unicode(text).lower()
    out: list[str] = []
    i = 0
    n = len(text)
    after_consonant = False
    while i < n:
        ch = text[i]
        if not ch.isalpha():
            if ch == ".":
                out.append("।")
            else:
                out.append(ch)
            after_consonant = False
            i += 1
            continue

        vowel_match, vlen = _match_prefix(text, i, _LATIN_TO_DEVA_VOWELS)
        if vowel_match:
            _, indep, matra = vowel_match
            if after_consonant:
                out.append(matra)
            else:
                out.append(indep)
            after_consonant = False
            i += vlen
            continue

        cons_match, clen = _match_prefix(text, i, _LATIN_TO_DEVA_CONSONANTS)
        if cons_match:
            _, deva = cons_match
            if after_consonant:
                out.append(_VIRAMA)
            out.append(deva)
            after_consonant = True
            i += clen
            continue

        out.append(ch)
        after_consonant = False
        i += 1
    return "".join(out)


def convert_script(text: str, target_script: str, source_script: str | None = None) -> str:
    """Convert ``text`` between ``devanagari``, ``odia``, and ``latin``.

    Args:
        text: Input text.
        target_script: Desired output script (``"devanagari"``, ``"odia"``, or ``"latin"``).
        source_script: Optional explicit input script; auto-detected when omitted.

    Returns:
        Transliterated text in ``target_script``.
    """
    if not text:
        return ""
    target = normalize_script(target_script)
    source = normalize_script(source_script) if source_script else detect_script(text)

    if source == target:
        return normalize_unicode(text)

    # Convert via Devanagari as the canonical hub.
    if source == "devanagari":
        deva = normalize_unicode(text)
    elif source == "odia":
        deva = odia_to_devanagari(text)
    elif source == "latin":
        deva = latin_to_devanagari(text)
    else:
        raise ValueError(f"Unsupported source script: {source!r}")

    if target == "devanagari":
        return deva
    if target == "odia":
        return devanagari_to_odia(deva)
    if target == "latin":
        return devanagari_to_latin(deva)
    raise ValueError(f"Unsupported target script: {target!r}")
