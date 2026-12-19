# Dataset Card — `halbi_translate`

## Summary
All external and community sources are tracked in [SOURCES.csv](SOURCES.csv) with explicit URL, license, dialect, script, and ingestion status.

## Primary Verified Open Sources
1. **eBible.org Halbi New Testament (`hlb`, 2023)** — *The Word for the World International & Mehra Bhasha Samiti, Betul (M.P.)*. Licensed under **CC BY-SA 4.0**. Domain is religious; requires adaptation and separate conversational dev/test sets.
2. **Linguistic Survey of India, Vol. VII (G. A. Grierson, 1905)** — Public domain (Internet Archive / DLI). Historical grammar sketch and specimens; 1905 orthography requires modernization.
3. **Glottolog (`halb1244`) & OLAC (`hlb`)** — Open metadata and citation catalogs.
4. **Related Languages (Transfer Learning):** FLORES-200 (`hne_Deva`, `ory_Orya`, `mar_Deva`, `hin_Deva` — CC BY-SA 4.0), AI4Bharat IndicCorp/Sangraha/Samanantar (check individual dataset cards), OPUS `bible-uedin`.

## Bundled Seed Lexicon
- Files in `lexicon/` (`core_vocabulary.csv`, `phrases_dialogues.csv`, `pronouns.json`, `postpositions.json`, `verbs_conjugation.json`, `phonology_alphabet.json`, `grammar_notes.md`) are **unverified starter resources** (`verified: false`).
- Scaling targets (2,000+ core words, 500+ phrases/dialogues) require active native-speaker contributions validated via `data_pipeline/schema.py`.

## Split & Leakage Policy
- `data_pipeline/split.py` groups by normalized source text so duplicates cannot cross `train`/`dev`/`test`.
- Back-translated / synthetic pairs are tagged `synthetic: true` and strictly isolated in `train`.

## Community Credit & Consent
- Native Halbi speakers and local organizations contributing via `data_pipeline/schema.py` retain attribution in `contributor_id` / `reviewer_id` and must opt in to an open license (e.g., CC BY-SA 4.0).
- Copyrighted or unlicensed sources (e.g., AIR broadcasts without written license) are explicitly marked `blocked_license` in `SOURCES.csv`.
