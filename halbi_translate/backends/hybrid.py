"""Hybrid translation orchestrator: TM -> Neural Pivot/LoRA -> Lexicon + Rules."""

from __future__ import annotations

from ..lexicon import HalbiLexicon
from ..rules import apply_dialect_rules, translate_with_lexicon_and_rules
from ..scripts import convert_script
from ..tm import TranslationMemory
from ..types import TranslationResult
from .base import NeuralBackendUnavailable
from .neural import NeuralPivotBackend


class HybridTranslator:
    """Combines Translation Memory, optional Neural Pivot/LoRA, and Lexicon+Rules.

    Design principles:
    - Exact verified TM hits win immediately (highest reliability).
    - If a neural checkpoint is configured and available, use it for open-domain text,
      and attach fuzzy TM or lexicon alternatives when helpful.
    - Otherwise fall back transparently to Lexicon + Rules, always emitting warnings
      and honest confidence scores (never silently inventing words).
    """

    def __init__(
        self,
        *,
        lexicon: HalbiLexicon | None = None,
        tm: TranslationMemory | None = None,
        neural: NeuralPivotBackend | None = None,
    ) -> None:
        self.lexicon = lexicon or HalbiLexicon()
        self.tm = tm or TranslationMemory()
        self.neural = neural or NeuralPivotBackend()

    def translate(
        self,
        text: str,
        *,
        source_lang: str,
        target_lang: str,
        script: str,
        dialect: str,
    ) -> TranslationResult:
        """Run the tiered hybrid translation pipeline."""
        warnings: list[str] = []
        alternatives: list[str] = []

        if source_lang == target_lang:
            converted = convert_script(text, script) if target_lang == "hlb" else text
            return TranslationResult(
                text=converted,
                source_lang=source_lang,
                target_lang=target_lang,
                script=script,
                dialect=dialect,
                confidence=1.0,
                alternatives=[],
                warnings=["source_equals_target"],
                metadata={"backend": "identity"},
            )

        # Normalize Halbi input script to Devanagari internally.
        internal_text = convert_script(text, "devanagari") if source_lang == "hlb" else text

        # Layer 1: Translation Memory (exact + fuzzy)
        tm_matches = self.tm.lookup(
            internal_text,
            source_lang=source_lang,
            target_lang=target_lang,
            dialect=dialect,
        )
        if tm_matches and tm_matches[0].exact:
            best = tm_matches[0]
            out_text = best.target_text
            if target_lang == "hlb":
                out_text = convert_script(apply_dialect_rules(out_text, dialect), script, source_script="devanagari")
            if not best.verified:
                warnings.append("unverified_tm_entry")
            return TranslationResult(
                text=out_text,
                source_lang=source_lang,
                target_lang=target_lang,
                script=script,
                dialect=dialect,
                confidence=0.95 if best.verified else 0.75,
                alternatives=[m.target_text for m in tm_matches[1:]],
                warnings=warnings,
                metadata={"backend": "translation_memory_exact", "origin": best.origin},
            )

        for m in tm_matches:
            alt = m.target_text
            if target_lang == "hlb":
                alt = convert_script(apply_dialect_rules(alt, dialect), script, source_script="devanagari")
            alternatives.append(alt)

        # Layer 2: Neural Pivot + Fine-tuned Halbi LoRA (when installed & checkpoint available)
        try:
            neural_res = self.neural.translate(
                internal_text,
                source_lang=source_lang,
                target_lang=target_lang,
                script=script,
                dialect=dialect,
            )
            neural_res.alternatives = alternatives
            return neural_res
        except NeuralBackendUnavailable as exc:
            warnings.append(f"neural_backend_unavailable:{exc}")

        # Layer 3: Lexicon + Rule-based fallback (honest, deterministic, OOV-preserving)
        out_text, lex_conf, lex_warnings, lex_meta = translate_with_lexicon_and_rules(
            internal_text,
            source_lang=source_lang,
            target_lang=target_lang,
            dialect=dialect,
            lexicon=self.lexicon,
        )
        warnings.extend(lex_warnings)

        if target_lang == "hlb":
            out_text = convert_script(out_text, script, source_script="devanagari")

        # If a strong fuzzy TM hit exists and lexicon coverage is low, promote it as an explicit alternative.
        if tm_matches and lex_meta.get("match_type") != "phrase_exact":
            warnings.append(f"fuzzy_tm_candidate_available:{tm_matches[0].score:.2f}")

        return TranslationResult(
            text=out_text,
            source_lang=source_lang,
            target_lang=target_lang,
            script=script,
            dialect=dialect,
            confidence=lex_conf,
            alternatives=alternatives,
            warnings=warnings,
            metadata=lex_meta,
        )
