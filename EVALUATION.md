# Evaluation Report — `halbi_translate`

> **Honesty Policy:** No BLEU, chrF++, or human adequacy/fluency score is claimed unless actually measured on a real native-speaker-reviewed test set.

## Current Measured Metrics

| Metric | Value | Status |
|---|---|---|
| Native-speaker-reviewed test set size | **0 sentences** | Pending collection (`eval/test_set_template.csv`; target: 500+ sentences across Bastar + Kanker/Koraput) |
| chrF++ | **Not yet measured** | Run `eval/evaluate.py` once test set exists and `sacrebleu` is installed |
| BLEU | **Not yet measured** | Run `eval/evaluate.py` once test set exists and `sacrebleu` is installed |
| Human Adequacy / Fluency (1–5) | **Not yet measured** | Collect via `review/workflow.py` CSV export |
| Seed Lexicon Size | Measured locally | See `HalbiLexicon().stats()` — all starter entries currently `verified=false` |

## Planned Comparisons (Once Trained)
1. **Baseline A:** Lexicon + Rules fallback (current active offline engine).
2. **Baseline B:** `NLLB-200-distilled-600M + LoRA` (`hi -> hlb`, `hlb_Deva` initialized from `hin_Deva`).
3. **Transfer Baseline C:** `NLLB-200-distilled-600M + LoRA` (`hne -> hlb`, `hlb_Deva` initialized from Chhattisgarhi `hne_Deva`).
4. **Ablation:** Religious-only training (`eBible`) vs. religious + community conversational + back-translated data.
5. **Dialect Breakdown:** Separate scores reported for `bastar`, `kanker`, and `koraput`.
