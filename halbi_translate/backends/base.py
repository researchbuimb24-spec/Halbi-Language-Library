"""Protocol and exceptions for translation backends."""

from __future__ import annotations

from typing import Protocol

from ..types import TranslationResult


class NeuralBackendUnavailable(RuntimeError):
    """Raised when optional neural ML dependencies or fine-tuned checkpoints are unavailable."""


class TranslationBackend(Protocol):
    """Minimal protocol implemented by translation backends."""

    name: str

    def translate(
        self,
        text: str,
        *,
        source_lang: str,
        target_lang: str,
        script: str,
        dialect: str,
    ) -> TranslationResult:
        """Translate a single text segment."""
        ...
