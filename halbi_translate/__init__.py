"""halbi_translate — Hybrid machine translation library for Halbi (ISO 639-3: hlb)."""

from .api import (
    get_default_translator,
    supported_languages,
    translate,
    translate_async,
    translate_batch,
    translate_batch_async,
)
from .backends import HybridTranslator, NeuralPivotBackend
from .config import SUPPORTED_DIALECTS, SUPPORTED_SCRIPTS
from .lexicon import HalbiLexicon
from .lid import detect_language, detect_language_detailed
from .scripts import convert_script, detect_script, normalize_unicode
from .tm import TranslationMemory
from .types import LanguageDetectionResult, LanguageInfo, TranslationResult

__version__ = "0.1.0"

__all__ = [
    "HalbiLexicon",
    "HybridTranslator",
    "LanguageDetectionResult",
    "LanguageInfo",
    "NeuralPivotBackend",
    "SUPPORTED_DIALECTS",
    "SUPPORTED_SCRIPTS",
    "TranslationMemory",
    "TranslationResult",
    "__version__",
    "convert_script",
    "detect_language",
    "detect_language_detailed",
    "detect_script",
    "get_default_translator",
    "normalize_unicode",
    "supported_languages",
    "translate",
    "translate_async",
    "translate_batch",
    "translate_batch_async",
]
