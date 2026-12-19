# Halbi Lexicon Schema & Verification Policy

Every file inside `lexicon/` distinguishes between **unverified starter entries** and **native-speaker-verified entries**.

## Verification Rules
- `verified` MUST be `false` for all AI-compiled, literature-derived, or draft entries.
- `verified` may ONLY be set to `true` after review by at least one fluent native Halbi speaker (with `reviewer_id` and `review_date` recorded in the `review/` workflow).
- Dialect tags: `bastar` (default), `kanker`, `koraput`.

## `core_vocabulary.csv` Columns
| Column | Description |
|---|---|
| `id` | Unique entry ID (e.g., `num_001`, `kin_001`) |
| `category` | Semantic category (`number`, `day`, `month`, `kinship`, `body`, `color`, `greeting`, `pronoun`, `question`, `postposition`, `verb`, `noun`, `adjective`, `adverb`, `nature`, `food`, `time`) |
| `english` | English gloss |
| `hindi` | Hindi equivalent (Devanagari) |
| `halbi_deva` | Halbi headword in Devanagari |
| `halbi_odia` | Halbi headword in Odia script (generated or native-reviewed) |
| `halbi_latin` | Phonetic Latin romanization |
| `pos` | Part of speech (`NOUN`, `VERB`, `PRON`, `ADJ`, `ADV`, `NUM`, `ADP`, `INTJ`, `PART`, `CONJ`) |
| `dialect` | Dialect applicability (`bastar`, `kanker`, `koraput`, or `common`) |
| `verified` | `true` or `false` (ONLY `true` after native-speaker review) |
| `source` | Provenance reference (e.g., `seed_grammar_ref`, `grierson_lsi_1905`, `community`) |
| `notes` | Optional usage or dialect notes |

## `phrases_dialogues.csv` Columns
`id,category,context,english,hindi,halbi_deva,halbi_latin,dialect,verified,source,notes`

## Scaling Targets
This repository ships with a clean, validated **seed lexicon** marked `verified=false`.
Target milestones for community expansion via `data_pipeline/schema.py` validator:
- **Core vocabulary:** 2,000+ native-speaker-verified entries
- **Phrases & dialogues:** 500+ native-speaker-verified entries
- **Dialect coverage:** Bastar + Kanker + Koraput variants
