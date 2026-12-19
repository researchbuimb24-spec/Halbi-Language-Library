# Model Card — `halbi_translate`

## Overview
- **Library Version:** `0.1.0`
- **Target Language:** Halbi (`hlb`, Glottocode `halb1244`)
- **Architecture:** Hybrid tiered system:
  1. Translation Memory (exact + fuzzy matching)
  2. Optional Neural Pivot + LoRA (`facebook/nllb-200-distilled-600M` with added `hlb_Deva` token initialized from `hne_Deva` Chhattisgarhi or `hin_Deva` Hindi)
  3. Structured Lexicon + Rule-based fallback (postpositions, dialect rules, OOV preservation)

## Licensing Matrix
| Component | License | Commercial Use |
|---|---|---|
| `halbi_translate` package code | MIT | Yes |
| `facebook/nllb-200-distilled-600M` (optional base model) | **CC BY-NC 4.0** | **No** (Research / non-commercial only) |
| `ai4bharat/indictrans2-en-indic-dist-200M` (recommended commercial pivot) | MIT | Yes |
| `sentence-transformers/LaBSE` (alignment tool) | Apache 2.0 | Yes |

## Current Status & Honest Limitations
- **No fine-tuned `hlb_Deva` LoRA checkpoint is bundled** in this repository yet (no Halbi GPU training run has been executed in this workspace).
- Until a checkpoint is trained and supplied via `NeuralPivotBackend(halbi_adapter_path=...)`, translation operates via **Translation Memory + Lexicon + Rules** and explicitly emits `neural_backend_unavailable` warnings.
- Out-of-vocabulary tokens are preserved verbatim and reported in `warnings` rather than hallucinated.
- Starter lexicon entries are marked `verified: false` pending review by native Halbi speakers.
- Dialect coverage is strongest for Bastar reference forms; Kanker and Koraput rules are conservative starter substitutions.
