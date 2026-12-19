# Halbi Translation (`halbi_translate`) — Feasibility & Data-Availability Report

**Date:** 2026-12-19
**Target Language:** Halbi (ISO 639-3: `hlb`, Glottocode: `halb1244`)
**Primary Region:** Bastar division, Chhattisgarh (plus adjoining Odisha, Maharashtra, and Andhra Pradesh)
**Scripts:** Devanagari (primary), Odia (regional, Odisha side), Latin (transliteration/romanization)
**Dialects Tracked:** `bastar` (default), `kanker`, `koraput` (Odisha border)

---

## 1. Executive Summary

Building a **production-quality, honest, low-resource translation library** for Halbi is **feasible as a hybrid system** (Translation Memory + Bilingual Lexicon + Rule-based Morphology/SOV layer + Neural Pivot/LoRA fine-tuning pipeline), **NOT** as a high-accuracy purely zero-shot neural translator out of the box.

The single largest bottleneck is **parallel training and evaluation data** for Halbi (`hlb`), which is severely under-resourced compared to scheduled Indian languages. Every claim in this repository separates:
- **Verified open/public-domain data sources** (listed in `SOURCES.csv`)
- **Starter/seed linguistic entries** (marked `verified: false` until reviewed by native Halbi speakers)
- **Measured metrics** vs. **unmeasured / pending evaluation** (we never fabricate BLEU/chrF++ numbers)

---

## 2. Data Availability Assessment

| Source | Type | Script / Dialect | License / Access | Status | Notes |
|---|---|---|---|---|---|
| **eBible.org (`hlb`)** — Halbi New Testament (*परमेस्वर को सच्चो वचन ख जाननू*, 2023) | Parallel text (verse-aligned) | Devanagari / Bastar-MP border | **CC BY-SA 4.0** (The Word for the World Intl. & Mehra Bhasha Samiti, Betul, MP) | `available_verified` | Highest-value openly licensed parallel Halbi corpus found. Note: religious domain register and regional dialect nuances (Betul/Bastar); requires domain adaptation and separate native-speaker conversational test set. |
| **Linguistic Survey of India (Grierson, Vol. VII, 1905)** | Grammar sketch, vocabulary, specimens | Latin + Devanagari / Bastar | **Public Domain** (Internet Archive / DLI) | `available_verified` | Foundational grammatical and lexical reference; historical orthography (1905) requires modernization and OCR QA. |
| **Wikipedia / Wikisource / Wiktionary (`hlb`)** | Encyclopedia / dictionary | Devanagari | CC BY-SA 4.0 | `no_active_edition` | No standalone `hlb.wikipedia.org`, `hlb.wikisource.org`, or `hlb.wiktionary.org` exists yet. Only metadata/about pages on English/Odia Wikipedia and sparse Wiktionary entries. Monitor Wikimedia Incubator. |
| **Glottolog (`halb1244`) & OLAC (`hlb`)** | Language metadata & bibliography | Latin | CC BY 4.0 | `available_verified` | Authoritative language code, dialect family metadata, and citation index. |
| **PanLex** | Cross-lingual lexical mappings | Mixed | CC0 1.0 (metadata/DB) | `to_fetch` | Useful for seed bilingual pairs; verify individual dictionary provenance before training. |
| **Shodhganga / NDLI Theses** (e.g., Chitra Kaushikkar, *Descriptive Analysis of Halbi*, Deccan College / SPPU) | Academic linguistic description | Latin / Devanagari | Academic open access (check per thesis) | `manual_review` | Read-only scholarly reference for grammar rules; check copyright before extracting text into distributable corpora. |
| **Census of India / CG Tribal Welfare / AIR / Folk literature** | Monolingual / cultural texts | Devanagari / Odia | Varies (Govt / copyrighted) | `manual_review` | Must confirm explicit open license or written permission before redistributing. |
| **Related Languages (Transfer Learning)** | | | | | |
| **FLORES-200 / NLLB-200 (`hne_Deva` Chhattisgarhi, `ory_Orya` Odia, `mar_Deva` Marathi, `hin_Deva` Hindi)** | Parallel / MT benchmark | Devanagari, Odia | FLORES-200: CC BY-SA 4.0; **NLLB-200: CC BY-NC 4.0** | `available_verified` | Chhattisgarhi (`hne_Deva`) is directly supported in NLLB-200! Crucial licensing note below. |
| **AI4Bharat IndicTrans2 / Sangraha / Samanantar** | Parallel & monolingual Indic corpora + NMT | Devanagari, Odia | **IndicTrans2: MIT License**; check individual dataset cards | `available_verified` | Commercial-friendly MIT-licensed pivot model for `any <-> Hindi/English/Odia/Marathi`. |
| **OPUS (`bible-uedin`, etc.)** | Verse-aligned multilingual corpora | Mixed | Source-dependent | `to_fetch` | Enables aligning eBible `hlb` verses with English, Hindi, Odia, Marathi, Chhattisgarhi. |

---

## 3. Model & Licensing Feasibility

| Component | Recommended Model | License | Commercial Use? | Role in Architecture |
|---|---|---|---|---|
| **Pivot (`any <-> Hindi / English / Odia / Marathi`)** | **AI4Bharat IndicTrans2** | **MIT** | Yes | Preferred pivot for Indian/English pairs (permissive license). |
| **Pivot (`any <-> Hindi / English` + `hne_Deva -> hlb` transfer)** | **Meta NLLB-200 distilled (600M)** | **CC BY-NC 4.0** | **No** (Non-commercial only) | Strongest open base for adding `hlb_Deva` token + LoRA fine-tuning and testing `hne_Deva -> hlb_Deva` transfer learning. |
| **Sentence Alignment** | **LaBSE** (`sentence-transformers/LaBSE`) | **Apache 2.0** | Yes | Cross-lingual parallel sentence alignment during data pipeline ingestion. |
| **Offline / Zero-GPU Fallback** | **TM + Lexicon + Rule Engine** | **MIT** (this repo) | Yes | Deterministic, transparent fallback when neural models are not installed or confidence is low. |

> **Important License Warning:** Because NLLB-200 weights are **CC BY-NC 4.0**, any fine-tuned LoRA adapter trained on NLLB-200 inherits non-commercial restrictions. If you require commercial deployment, use **IndicTrans2 (MIT)** as the base model or train a dedicated commercial-friendly checkpoint.

---

## 4. Technical Risks & Mitigations

1. **Language-ID Confusion (Halbi vs. Chhattisgarhi vs. Hindi vs. Odia):**
   - *Risk:* Automated web crawling mixes Chhattisgarhi, Hindi, or Bastar-flavored regional Hindi with Halbi.
   - *Mitigation:* `data_pipeline.lid` combines diagnostic Halbi markers (e.g., plural `-मन/-मॅन`, locative `-मा/-मॅ`, past tense `गेलो/गेली/गेला`, pronouns `मी/हुन/एन`, classifier `-ठन`) with character-script features, and outputs a **manual verification sample** for ambiguous sentences.
2. **Domain Shift (Bible vs. Everyday Speech):**
   - *Risk:* Verse-aligned New Testament corpora bias neural outputs toward formal/religious register.
   - *Mitigation:* Keep corpus domain tags (`religious`, `conversational`, `folk`, `elicited`, `synthetic`), prioritize community-contributed conversational sentences for the dev/test split, and label back-translated data as `synthetic=true`.
3. **Silent Hallucination of Low-Resource Words:**
   - *Risk:* NMT models confidently emit Hindi/Chhattisgarhi words disguised as Halbi.
   - *Mitigation:* Every `TranslationResult` returns `confidence` (`0.0–1.0`), `alternatives`, and explicit `warnings` (e.g., `oov_tokens`, `fallback_to_lexicon`, `unverified_seed_lexicon`, `neural_model_unavailable`).
4. **Dialect & Script Fragmentation:**
   - *Risk:* Bastar (Devanagari), Kanker (Chhattisgarhi-influenced Devanagari), and Koraput (Odia script & Odia lexical influence) differ in orthography and vocabulary.
   - *Mitigation:* Explicit `script` (`devanagari`, `odia`, `latin`) and `dialect` (`bastar`, `kanker`, `koraput`) parameters on the public API, lossless-oriented Devanagari ↔ Odia ↔ Latin transliterator, and dialect-tagged lexicon rows.
5. **Local Environment Constraints:**
   - Current workspace runs **Python 3.11.9** without `torch`/`transformers`/`pytest` pre-installed.
   - Therefore, core `halbi_translate` has **zero mandatory heavy ML dependencies**; ML training, alignment, OCR, and test extras are cleanly declared in `pyproject.toml`.

---

## 5. Phased Implementation Plan & Folder Structure

```text
Halbi/
├── pyproject.toml                  # Typed Python 3.10+ package, extras: [ml], [data], [dev]
├── LICENSE                         # MIT license for package code
├── README.md                       # Usage, API, CLI, architecture, quickstart
├── FEASIBILITY.md                  # This report
├── MODEL_CARD.md                   # Model details, licenses, limits, risks
├── DATASET_CARD.md                 # Data sources, licenses, credit, split policy
├── EVALUATION.md                   # Honest metrics framework & current measured status
├── SOURCES.csv                     # Master registry of every data source & license
├── halbi_translate/
│   ├── __init__.py                 # Public API: translate, detect_language, supported_languages, ...
│   ├── api.py                      # Sync, batch, and async translation orchestration
│   ├── types.py                    # TranslationResult, LanguageInfo, TranslationOptions
│   ├── config.py                   # Default paths, dialects, scripts, model names
│   ├── scripts.py                  # Devanagari <-> Odia <-> Latin converter & normalization
│   ├── lid.py                      # Language identification (hlb vs hne vs hi vs or vs mr vs en)
│   ├── lexicon.py                  # Loader & lookup for structured lexicon/ data
│   ├── rules.py                    # Morphology, postpositions, SOV reordering, dialect rules
│   ├── tm.py                       # Translation Memory (exact + fuzzy Levenshtein/SequenceMatcher)
│   ├── backends/
│   │   ├── base.py                 # Backend protocol
│   │   ├── neural.py               # Pivot NLLB-200 / IndicTrans2 + LoRA Halbi adapter backend
│   │   └── hybrid.py               # Fallback orchestration & confidence scoring
│   └── cli.py                      # CLI (`halbi-translate` / `python -m halbi_translate`)
├── lexicon/                        # Structured starter lexicon (marked verified=false)
│   ├── phonology_alphabet.json     # Vowels, consonants, Devanagari/Odia/Latin mapping
│   ├── grammar_notes.md            # Verb morphology, pronouns, postpositions, SOV notes
│   ├── pronouns.json               # Personal, demonstrative, reflexive, interrogative
│   ├── postpositions.json          # Case markers and spatial/temporal postpositions
│   ├── verbs_conjugation.json      # Core verbs with tense/aspect/number/gender tables
│   ├── core_vocabulary.csv         # Categorized vocabulary (numbers, kinship, body, colors, etc.)
│   ├── phrases_dialogues.csv       # Conversational phrases & short dialogues
│   └── SCHEMA.md                   # Schema & native-speaker verification status rules
├── data_pipeline/                  # Reproducible ingestion & QA pipeline
│   ├── __init__.py
│   ├── schema.py                   # Contribution CSV/JSON schema & validator
│   ├── sources.py                  # SOURCES.csv loader & compliance checks
│   ├── crawl.py                    # Robots.txt-aware fetcher
│   ├── extract.py                  # HTML / PDF / OCR (Devanagari + Odia) extractors
│   ├── clean.py                    # Unicode normalization, script hygiene, quality filters
│   ├── dedupe.py                   # Exact + normalized hash deduplication
│   ├── align.py                    # LaBSE cross-lingual sentence alignment wrapper
│   ├── split.py                    # Leakage-free train/dev/test splitter (synthetic tagged)
│   └── pipeline.py                 # End-to-end orchestrator + LID manual review sampler
├── train/                          # Model training scripts (NLLB-200 + LoRA, hne->hlb transfer)
│   ├── prepare_nllb_tokenizer.py   # Register `hlb_Deva` language token in tokenizer
│   ├── train_lora.py               # Fine-tune NLLB-200-distilled-600M + LoRA (hi->hlb, hne->hlb)
│   └── backtranslate.py            # Synthetic data generation with explicit `synthetic=true` tag
├── eval/                           # Honest evaluation suite
│   ├── evaluate.py                 # chrF++, BLEU, lexical coverage, dialect breakdown
│   └── test_set_template.csv       # Schema for 500+ native-speaker-reviewed test set
├── review/                         # Human-in-the-loop review workflow
│   ├── workflow.py                 # Export outputs -> review CSV, import corrections -> TM/train
│   └── README.md
└── tests/                          # Unit & integration tests
    ├── test_api.py
    ├── test_scripts.py
    ├── test_lid.py
    ├── test_tm_and_rules.py
    ├── test_lexicon.py
    ├── test_data_pipeline.py
    └── test_review.py
```
