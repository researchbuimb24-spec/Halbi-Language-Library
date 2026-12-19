"""Public translation API: sync, batch, and async interfaces."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence

from .backends.hybrid import HybridTranslator
from .config import (
    SUPPORTED_DIALECTS,
    SUPPORTED_LANGUAGES,
    SUPPORTED_SCRIPTS,
    normalize_dialect,
    normalize_lang_code,
    normalize_script,
)
from .lid import detect_language_detailed
from .types import LanguageInfo, TranslationResult

_DEFAULT_TRANSLATOR: HybridTranslator | None = None


def get_default_translator() -> HybridTranslator:
    """Return the lazily initialized global :class:`HybridTranslator` instance."""
    global _DEFAULT_TRANSLATOR
    if _DEFAULT_TRANSLATOR is None:
        _DEFAULT_TRANSLATOR = HybridTranslator()
    return _DEFAULT_TRANSLATOR


def supported_languages() -> list[LanguageInfo]:
    """Return metadata for all supported languages (Halbi + pivot/transfer languages)."""
    return list(SUPPORTED_LANGUAGES.values())


def translate(
    text: str,
    source: str = "auto",
    target: str = "halbi",
    script: str = "devanagari",
    dialect: str = "bastar",
    *,
    translator: HybridTranslator | None = None,
) -> TranslationResult:
    """Translate ``text`` from any supported language into Halbi or from Halbi into another language.

    Args:
        text: Input text segment.
        source: Source language code/name or ``"auto"`` for language detection.
        target: Target language code/name (default ``"halbi"``).
        script: Output script (``"devanagari"``, ``"odia"``, or ``"latin"``).
        dialect: Halbi dialect (``"bastar"``, ``"kanker"``, or ``"koraput"``).
        translator: Optional custom :class:`HybridTranslator` (useful for testing or custom TM/LoRA).

    Returns:
        :class:`TranslationResult` containing ``text``, ``source_lang``, ``target_lang``,
        ``script``, ``dialect``, ``confidence``, ``alternatives``, and ``warnings``.
    """
    norm_target = normalize_lang_code(target)
    if norm_target == "auto":
        raise ValueError("Target language cannot be 'auto'.")
    norm_script = normalize_script(script)
    norm_dialect = normalize_dialect(dialect)

    if not text or not text.strip():
        return TranslationResult(
            text="",
            source_lang=normalize_lang_code(source) if source != "auto" else "unknown",
            target_lang=norm_target,
            script=norm_script,
            dialect=norm_dialect,
            confidence=0.0,
            alternatives=[],
            warnings=["empty_input"],
            metadata={"supported_scripts": SUPPORTED_SCRIPTS, "supported_dialects": SUPPORTED_DIALECTS},
        )

    lid_warnings: list[str] = []
    if source.strip().lower() == "auto":
        lid = detect_language_detailed(text)
        norm_source = lid.language
        lid_warnings.extend(lid.warnings)
    else:
        norm_source = normalize_lang_code(source)

    engine = translator or get_default_translator()
    result = engine.translate(
        text,
        source_lang=norm_source,
        target_lang=norm_target,
        script=norm_script,
        dialect=norm_dialect,
    )
    if lid_warnings:
        # Preserve LID warnings at the front without duplicating.
        for w in reversed(lid_warnings):
            if w not in result.warnings:
                result.warnings.insert(0, w)
    return result


def translate_batch(
    texts: Sequence[str],
    source: str = "auto",
    target: str = "halbi",
    script: str = "devanagari",
    dialect: str = "bastar",
    *,
    translator: HybridTranslator | None = None,
) -> list[TranslationResult]:
    """Translate a sequence of texts synchronously."""
    engine = translator or get_default_translator()
    return [
        translate(
            item,
            source=source,
            target=target,
            script=script,
            dialect=dialect,
            translator=engine,
        )
        for item in texts
    ]


async def translate_async(
    text: str,
    source: str = "auto",
    target: str = "halbi",
    script: str = "devanagari",
    dialect: str = "bastar",
    *,
    translator: HybridTranslator | None = None,
) -> TranslationResult:
    """Translate a single text asynchronously via a worker thread."""
    return await asyncio.to_thread(
        translate,
        text,
        source=source,
        target=target,
        script=script,
        dialect=dialect,
        translator=translator,
    )


async def translate_batch_async(
    texts: Sequence[str],
    source: str = "auto",
    target: str = "halbi",
    script: str = "devanagari",
    dialect: str = "bastar",
    *,
    translator: HybridTranslator | None = None,
) -> list[TranslationResult]:
    """Translate a batch of texts asynchronously."""
    engine = translator or get_default_translator()
    tasks = [
        translate_async(
            item,
            source=source,
            target=target,
            script=script,
            dialect=dialect,
            translator=engine,
        )
        for item in texts
    ]
    return list(await asyncio.gather(*tasks))
