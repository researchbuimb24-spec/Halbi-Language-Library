"""Configuration, constants, and canonical language/dialect registries."""

from __future__ import annotations

from pathlib import Path

from .types import LanguageInfo

PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent
DEFAULT_LEXICON_DIR = PROJECT_ROOT / "lexicon"
DEFAULT_TM_PATH = PROJECT_ROOT / "data" / "translation_memory.jsonl"

SUPPORTED_SCRIPTS: tuple[str, ...] = ("devanagari", "odia", "latin")
SUPPORTED_DIALECTS: tuple[str, ...] = ("bastar", "kanker", "koraput")

# Default open models used when the optional `[ml]` extra is installed.
DEFAULT_PIVOT_MODEL = "facebook/nllb-200-distilled-600M"  # CC BY-NC 4.0 (non-commercial)
DEFAULT_INDIC_PIVOT_MODEL = "ai4bharat/indictrans2-en-indic-dist-200M"  # MIT License
DEFAULT_HALBI_TOKEN = "hlb_Deva"

# Canonical mapping from user-friendly language names/aliases to ISO codes.
LANGUAGE_ALIASES: dict[str, str] = {
    "auto": "auto",
    "halbi": "hlb",
    "halabi": "hlb",
    "bastari": "hlb",
    "hlb": "hlb",
    "hindi": "hi",
    "hin": "hi",
    "hi": "hi",
    "english": "en",
    "eng": "en",
    "en": "en",
    "chhattisgarhi": "hne",
    "chattisgarhi": "hne",
    "hne": "hne",
    "cg": "hne",
    "odia": "or",
    "oriya": "or",
    "ory": "or",
    "or": "or",
    "marathi": "mr",
    "mar": "mr",
    "mr": "mr",
    "bengali": "bn",
    "ben": "bn",
    "bn": "bn",
    "telugu": "te",
    "tel": "te",
    "te": "te",
    "tamil": "ta",
    "tam": "ta",
    "ta": "ta",
    "gujarati": "gu",
    "guj": "gu",
    "gu": "gu",
    "punjabi": "pa",
    "pan": "pa",
    "pa": "pa",
    "kannada": "kn",
    "kan": "kn",
    "kn": "kn",
    "malayalam": "ml",
    "mal": "ml",
    "ml": "ml",
    "urdu": "ur",
    "urd": "ur",
    "ur": "ur",
    "nepali": "ne",
    "npi": "ne",
    "ne": "ne",
    "sanskrit": "sa",
    "san": "sa",
    "sa": "sa",
    "french": "fr",
    "fra": "fr",
    "fr": "fr",
    "spanish": "es",
    "spa": "es",
    "es": "es",
    "german": "de",
    "deu": "de",
    "de": "de",
    "arabic": "ar",
    "arb": "ar",
    "ar": "ar",
    "japanese": "ja",
    "jpn": "ja",
    "ja": "ja",
    "chinese": "zh",
    "zho": "zh",
    "zh": "zh",
}

SUPPORTED_LANGUAGES: dict[str, LanguageInfo] = {
    "hlb": LanguageInfo(
        code="hlb",
        iso639_3="hlb",
        name="Halbi",
        native_name="हल्बी / ହାଲବୀ",
        default_script="devanagari",
        nllb_code="hlb_Deva",
        indictrans_code=None,
        support_tier="primary",
        notes="Hybrid TM + Lexicon + Rules + optional fine-tuned NLLB-200 LoRA adapter.",
    ),
    "hi": LanguageInfo(
        code="hi",
        iso639_3="hin",
        name="Hindi",
        native_name="हिन्दी",
        default_script="devanagari",
        nllb_code="hin_Deva",
        indictrans_code="hin_Deva",
        support_tier="direct_lexicon_and_pivot",
    ),
    "en": LanguageInfo(
        code="en",
        iso639_3="eng",
        name="English",
        native_name="English",
        default_script="latin",
        nllb_code="eng_Latn",
        indictrans_code="eng_Latn",
        support_tier="direct_lexicon_and_pivot",
    ),
    "hne": LanguageInfo(
        code="hne",
        iso639_3="hne",
        name="Chhattisgarhi",
        native_name="छत्तीसगढ़ी",
        default_script="devanagari",
        nllb_code="hne_Deva",
        indictrans_code=None,
        support_tier="transfer_and_pivot",
        notes="Closest Indo-Aryan transfer-learning neighbor in NLLB-200 (hne_Deva).",
    ),
    "or": LanguageInfo(
        code="or",
        iso639_3="ory",
        name="Odia",
        native_name="ଓଡ଼ିଆ",
        default_script="odia",
        nllb_code="ory_Orya",
        indictrans_code="ory_Orya",
        support_tier="pivot",
    ),
    "mr": LanguageInfo(
        code="mr",
        iso639_3="mar",
        name="Marathi",
        native_name="मराठी",
        default_script="devanagari",
        nllb_code="mar_Deva",
        indictrans_code="mar_Deva",
        support_tier="pivot",
    ),
    "bn": LanguageInfo("bn", "ben", "Bengali", "বাংলা", "bengali", "ben_Beng", "ben_Beng", "pivot"),
    "te": LanguageInfo("te", "tel", "Telugu", "తెలుగు", "telugu", "tel_Telu", "tel_Telu", "pivot"),
    "ta": LanguageInfo("ta", "tam", "Tamil", "தமிழ்", "tamil", "tam_Taml", "tam_Taml", "pivot"),
    "gu": LanguageInfo("gu", "guj", "Gujarati", "ગુજરાતી", "gujarati", "guj_Gujr", "guj_Gujr", "pivot"),
    "pa": LanguageInfo("pa", "pan", "Punjabi", "ਪੰਜਾਬੀ", "gurmukhi", "pan_Guru", "pan_Guru", "pivot"),
    "kn": LanguageInfo("kn", "kan", "Kannada", "ಕನ್ನಡ", "kannada", "kan_Knda", "kan_Knda", "pivot"),
    "ml": LanguageInfo("ml", "mal", "Malayalam", "മലയാളം", "malayalam", "mal_Mlym", "mal_Mlym", "pivot"),
    "ur": LanguageInfo("ur", "urd", "Urdu", "اردو", "arabic", "urd_Arab", "urd_Arab", "pivot"),
    "ne": LanguageInfo("ne", "npi", "Nepali", "नेपाली", "devanagari", "npi_Deva", "npi_Deva", "pivot"),
    "sa": LanguageInfo("sa", "san", "Sanskrit", "संस्कृतम्", "devanagari", "san_Deva", "san_Deva", "pivot"),
    "fr": LanguageInfo("fr", "fra", "French", "Français", "latin", "fra_Latn", None, "pivot"),
    "es": LanguageInfo("es", "spa", "Spanish", "Español", "latin", "spa_Latn", None, "pivot"),
    "de": LanguageInfo("de", "deu", "German", "Deutsch", "latin", "deu_Latn", None, "pivot"),
    "ar": LanguageInfo("ar", "arb", "Arabic", "العربية", "arabic", "arb_Arab", None, "pivot"),
    "ja": LanguageInfo("ja", "jpn", "Japanese", "日本語", "japanese", "jpn_Jpan", None, "pivot"),
    "zh": LanguageInfo("zh", "zho", "Chinese", "中文", "han", "zho_Hans", None, "pivot"),
}


def normalize_lang_code(lang: str) -> str:
    """Normalize a language name or ISO code to its canonical key."""
    key = lang.strip().lower()
    if key in LANGUAGE_ALIASES:
        return LANGUAGE_ALIASES[key]
    if key in SUPPORTED_LANGUAGES:
        return key
    raise ValueError(
        f"Unsupported language identifier: {lang!r}. "
        f"Use one of: {', '.join(sorted(SUPPORTED_LANGUAGES.keys()))} or 'auto'."
    )


def normalize_script(script: str) -> str:
    """Validate and normalize a script name."""
    key = script.strip().lower()
    aliases = {
        "deva": "devanagari",
        "devanagari": "devanagari",
        "orya": "odia",
        "odia": "odia",
        "oriya": "odia",
        "latn": "latin",
        "latin": "latin",
        "roman": "latin",
        "iast": "latin",
    }
    if key not in aliases:
        raise ValueError(
            f"Unsupported script {script!r}. Expected one of: {', '.join(SUPPORTED_SCRIPTS)}."
        )
    return aliases[key]


def normalize_dialect(dialect: str) -> str:
    """Validate and normalize a Halbi dialect name."""
    key = dialect.strip().lower()
    aliases = {
        "bastar": "bastar",
        "bastari": "bastar",
        "jagdalpur": "bastar",
        "kanker": "kanker",
        "koraput": "koraput",
        "odisha": "koraput",
        "orissa": "koraput",
    }
    if key not in aliases:
        raise ValueError(
            f"Unsupported dialect {dialect!r}. Expected one of: {', '.join(SUPPORTED_DIALECTS)}."
        )
    return aliases[key]
