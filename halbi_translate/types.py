"""Core data types for ``halbi_translate``."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

ScriptName = Literal["devanagari", "odia", "latin"]
DialectName = Literal["bastar", "kanker", "koraput"]


@dataclass(slots=True)
class TranslationAlternative:
    """An alternative candidate translation produced by another layer or dialect."""

    text: str
    confidence: float
    source_layer: str
    notes: str | None = None


@dataclass(slots=True)
class TranslationResult:
    """Structured translation output returned by :func:`halbi_translate.translate`.

    Attributes:
        text: Translated output string in the requested target language and script.
        source_lang: Resolved ISO/canonical source language code (e.g. ``"en"``, ``"hi"``, ``"hlb"``).
        target_lang: Resolved target language code (e.g. ``"hlb"``, ``"en"``, ``"hi"``).
        script: Output script (``"devanagari"``, ``"odia"``, or ``"latin"``).
        dialect: Target/source Halbi dialect (``"bastar"``, ``"kanker"``, or ``"koraput"``).
        confidence: Estimated reliability score in ``[0.0, 1.0]``. Never inflated beyond
            what the active backend supports.
        alternatives: Alternate translation candidates (e.g. fuzzy TM hits, dialect variants).
        warnings: Explicit transparency flags (OOV tokens, fallback layer, unverified lexicon, etc.).
        metadata: Optional structured diagnostic metadata (backend name, coverage ratio, etc.).
    """

    text: str
    source_lang: str
    target_lang: str
    script: str
    dialect: str
    confidence: float
    alternatives: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.confidence = round(max(0.0, min(1.0, float(self.confidence))), 4)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the result into a JSON-compatible dictionary."""
        return {
            "text": self.text,
            "source_lang": self.source_lang,
            "target_lang": self.target_lang,
            "script": self.script,
            "dialect": self.dialect,
            "confidence": self.confidence,
            "alternatives": list(self.alternatives),
            "warnings": list(self.warnings),
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class LanguageInfo:
    """Metadata describing a supported language."""

    code: str
    iso639_3: str
    name: str
    native_name: str
    default_script: str
    nllb_code: str | None = None
    indictrans_code: str | None = None
    support_tier: str = "pivot"
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize language metadata to a dictionary."""
        return {
            "code": self.code,
            "iso639_3": self.iso639_3,
            "name": self.name,
            "native_name": self.native_name,
            "default_script": self.default_script,
            "nllb_code": self.nllb_code,
            "indictrans_code": self.indictrans_code,
            "support_tier": self.support_tier,
            "notes": self.notes,
        }


@dataclass(slots=True)
class LanguageDetectionResult:
    """Detailed language identification output."""

    language: str
    confidence: float
    script: str
    candidates: dict[str, float] = field(default_factory=dict)
    ambiguous: bool = False
    warnings: list[str] = field(default_factory=list)
