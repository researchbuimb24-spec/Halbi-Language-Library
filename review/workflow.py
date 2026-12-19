"""Export model outputs for native-speaker review and import corrections into TM."""

from __future__ import annotations

import csv
from collections.abc import Sequence
from pathlib import Path

from halbi_translate import TranslationMemory, translate

REVIEW_COLUMNS: tuple[str, ...] = (
    "id",
    "source_lang",
    "source_text",
    "target_lang",
    "dialect",
    "script",
    "model_output",
    "confidence",
    "warnings",
    "corrected_text",
    "adequacy_1_to_5",
    "fluency_1_to_5",
    "reviewer_id",
    "verified",
    "notes",
)


def export_for_review(
    texts: Sequence[str],
    output_csv: str | Path,
    *,
    source_lang: str = "auto",
    target_lang: str = "halbi",
    script: str = "devanagari",
    dialect: str = "bastar",
) -> Path:
    """Translate ``texts`` and write a review spreadsheet CSV for native speakers."""
    out = Path(output_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=REVIEW_COLUMNS)
        writer.writeheader()
        for idx, text in enumerate(texts, start=1):
            res = translate(text, source=source_lang, target=target_lang, script=script, dialect=dialect)
            writer.writerow(
                {
                    "id": f"rev_{idx:04d}",
                    "source_lang": res.source_lang,
                    "source_text": text,
                    "target_lang": res.target_lang,
                    "dialect": res.dialect,
                    "script": res.script,
                    "model_output": res.text,
                    "confidence": res.confidence,
                    "warnings": ";".join(res.warnings),
                    "corrected_text": "",
                    "adequacy_1_to_5": "",
                    "fluency_1_to_5": "",
                    "reviewer_id": "",
                    "verified": "false",
                    "notes": "",
                }
            )
    return out


def import_corrections_to_tm(
    reviewed_csv: str | Path,
    tm: TranslationMemory | None = None,
    *,
    save_path: str | Path | None = None,
) -> tuple[TranslationMemory, int]:
    """Import native-speaker corrections (``verified=true``) into Translation Memory."""
    memory = tm or TranslationMemory()
    imported = 0
    with Path(reviewed_csv).open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            is_verified = row.get("verified", "false").strip().lower() in ("true", "1", "yes")
            corrected = row.get("corrected_text", "").strip()
            if not is_verified or not corrected:
                continue
            memory.add(
                source_text=row["source_text"],
                target_text=corrected,
                source_lang=row["source_lang"],
                target_lang=row["target_lang"],
                dialect=row.get("dialect", "bastar"),
                verified=True,
                origin=f"review:{row.get('reviewer_id', 'unknown')}",
            )
            imported += 1
    if save_path is not None:
        memory.save(save_path)
    return memory, imported
