"""Neural pivot backend: any <-> Hindi/English (NLLB-200 / IndicTrans2) + LoRA Halbi adapter.

This module uses lazy imports so core ``halbi_translate`` works with zero heavy ML
dependencies. To enable neural inference, install ``pip install halbi-translate[ml]``
and provide a fine-tuned Halbi LoRA adapter directory (produced by ``train/train_lora.py``).

License notes:
- ``facebook/nllb-200-distilled-600M`` is licensed under **CC BY-NC 4.0** (non-commercial).
- ``ai4bharat/indictrans2-*`` is licensed under **MIT** (commercial-friendly).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..config import DEFAULT_HALBI_TOKEN, DEFAULT_PIVOT_MODEL, SUPPORTED_LANGUAGES
from ..rules import apply_dialect_rules
from ..scripts import convert_script
from ..types import TranslationResult
from .base import NeuralBackendUnavailable


class NeuralPivotBackend:
    """Lazy-loading NLLB-200 distilled pivot + optional LoRA fine-tuned Halbi adapter."""

    name = "neural_pivot_nllb_lora"

    def __init__(
        self,
        *,
        pivot_model_name: str = DEFAULT_PIVOT_MODEL,
        halbi_adapter_path: str | Path | None = None,
        halbi_token: str = DEFAULT_HALBI_TOKEN,
        device: str | None = None,
        max_new_tokens: int = 256,
    ) -> None:
        self.pivot_model_name = pivot_model_name
        self.halbi_adapter_path = Path(halbi_adapter_path) if halbi_adapter_path else None
        self.halbi_token = halbi_token
        self.device = device
        self.max_new_tokens = max_new_tokens
        self._tokenizer: Any = None
        self._model: Any = None
        self._loaded = False

    def is_available(self) -> tuple[bool, str]:
        """Check whether ``torch``, ``transformers``, and ``peft`` are importable."""
        try:
            import torch  # noqa: F401
            import transformers  # noqa: F401
        except ImportError:
            return False, "optional_ml_dependencies_not_installed"
        if self.halbi_adapter_path is None or not self.halbi_adapter_path.exists():
            return False, "halbi_lora_adapter_not_found"
        try:
            import peft  # noqa: F401
        except ImportError:
            return False, "peft_not_installed"
        return True, "ok"

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        available, reason = self.is_available()
        if not available:
            raise NeuralBackendUnavailable(reason)

        import torch
        from peft import PeftModel
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        self._tokenizer = AutoTokenizer.from_pretrained(self.pivot_model_name)
        base_model = AutoModelForSeq2SeqLM.from_pretrained(self.pivot_model_name)

        if self.halbi_token not in self._tokenizer.get_vocab():
            self._tokenizer.add_special_tokens(
                {"additional_special_tokens": [self.halbi_token]}
            )
            base_model.resize_token_embeddings(len(self._tokenizer))

        self._model = PeftModel.from_pretrained(base_model, str(self.halbi_adapter_path))
        target_device = self.device or ("cuda" if torch.cuda.is_available() else "cpu")
        self._model.to(target_device)
        self._model.eval()
        self._loaded = True

    def _generate(self, text: str, src_code: str, tgt_code: str) -> str:
        import torch

        self._tokenizer.src_lang = src_code
        encoded = self._tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        encoded = {k: v.to(self._model.device) for k, v in encoded.items()}
        forced_bos = self._tokenizer.convert_tokens_to_ids(tgt_code)
        with torch.no_grad():
            generated = self._model.generate(
                **encoded,
                forced_bos_token_id=forced_bos,
                max_new_tokens=self.max_new_tokens,
                num_beams=4,
            )
        return str(self._tokenizer.batch_decode(generated, skip_special_tokens=True)[0]).strip()

    def translate(
        self,
        text: str,
        *,
        source_lang: str,
        target_lang: str,
        script: str,
        dialect: str,
    ) -> TranslationResult:
        """Translate via Hindi pivot when translating between non-Hindi languages and Halbi."""
        self._ensure_loaded()

        src_info = SUPPORTED_LANGUAGES[source_lang]
        tgt_info = SUPPORTED_LANGUAGES[target_lang]
        warnings: list[str] = ["nllb_200_cc_by_nc_4_0_non_commercial_model"]

        if target_lang == "hlb":
            if source_lang in ("hi", "hne") and src_info.nllb_code:
                deva = self._generate(text, src_info.nllb_code, self.halbi_token)
                route = f"{source_lang}->hlb"
            else:
                if not src_info.nllb_code:
                    raise NeuralBackendUnavailable(f"No NLLB code for {source_lang}")
                pivot_hi = self._generate(text, src_info.nllb_code, "hin_Deva")
                deva = self._generate(pivot_hi, "hin_Deva", self.halbi_token)
                route = f"{source_lang}->hi->hlb"
                warnings.append("pivoted_via_hindi")
            adapted = apply_dialect_rules(deva, dialect)
            final_text = convert_script(adapted, script, source_script="devanagari")
        elif source_lang == "hlb":
            src_deva = convert_script(text, "devanagari")
            if target_lang in ("hi", "hne") and tgt_info.nllb_code:
                final_text = self._generate(src_deva, self.halbi_token, tgt_info.nllb_code)
                route = f"hlb->{target_lang}"
            else:
                pivot_hi = self._generate(src_deva, self.halbi_token, "hin_Deva")
                if not tgt_info.nllb_code:
                    raise NeuralBackendUnavailable(f"No NLLB code for {target_lang}")
                final_text = self._generate(pivot_hi, "hin_Deva", tgt_info.nllb_code)
                route = f"hlb->hi->{target_lang}"
                warnings.append("pivoted_via_hindi")
            if script != tgt_info.default_script:
                final_text = convert_script(final_text, script)
        else:
            if not src_info.nllb_code or not tgt_info.nllb_code:
                raise NeuralBackendUnavailable("Missing NLLB language code")
            final_text = self._generate(text, src_info.nllb_code, tgt_info.nllb_code)
            route = f"{source_lang}->{target_lang}"

        return TranslationResult(
            text=final_text,
            source_lang=source_lang,
            target_lang=target_lang,
            script=script,
            dialect=dialect,
            confidence=0.68,
            alternatives=[],
            warnings=warnings,
            metadata={"backend": self.name, "route": route},
        )
