"""End-to-end data pipeline orchestrator with LID manual verification sampling."""

from __future__ import annotations

import json
import random
from collections.abc import Iterable
from pathlib import Path

from halbi_translate.lid import detect_language_detailed

from .clean import clean_sentence, passes_quality_filter
from .dedupe import deduplicate_pairs
from .split import split_dataset


def run_cleaning_pipeline(
    raw_records: Iterable[dict[str, object]],
    *,
    output_dir: str | Path,
    dev_ratio: float = 0.1,
    test_ratio: float = 0.1,
    lid_review_sample_size: int = 50,
    seed: int = 42,
) -> dict[str, int]:
    """Clean, quality-filter, LID-flag, deduplicate, and split parallel records."""
    cleaned: list[dict[str, object]] = []
    rejected = 0
    ambiguous_lid_pool: list[dict[str, object]] = []

    for rec in raw_records:
        src = clean_sentence(str(rec.get("source_text", "")))
        tgt = clean_sentence(str(rec.get("target_text", "")))
        ok, _ = passes_quality_filter(src, tgt)
        if not ok:
            rejected += 1
            continue

        item = dict(rec)
        item["source_text"] = src
        item["target_text"] = tgt

        # Check language ID on Halbi side to flag Chhattisgarhi/Hindi/Odia contamination.
        hlb_text = tgt if str(item.get("target_lang", "")).lower() in ("hlb", "halbi") else src
        lid = detect_language_detailed(hlb_text)
        item["lid_pred"] = lid.language
        item["lid_confidence"] = lid.confidence
        item["lid_ambiguous"] = lid.ambiguous
        if lid.ambiguous or lid.language != "hlb":
            ambiguous_lid_pool.append(item)

        cleaned.append(item)

    deduped = deduplicate_pairs(cleaned)
    splits = split_dataset(deduped, dev_ratio=dev_ratio, test_ratio=test_ratio, seed=seed)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    for split_name, rows in splits.items():
        path = out / f"{split_name}.jsonl"
        with path.open("w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Export a manual verification sample for borderline Halbi vs hne/hi/or sentences.
    rng = random.Random(seed)
    sample = rng.sample(ambiguous_lid_pool, min(lid_review_sample_size, len(ambiguous_lid_pool)))
    sample_path = out / "lid_manual_verification_sample.jsonl"
    with sample_path.open("w", encoding="utf-8") as fh:
        for row in sample:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    return {
        "kept_after_filter": len(cleaned),
        "rejected": rejected,
        "deduped": len(deduped),
        "train": len(splits["train"]),
        "dev": len(splits["dev"]),
        "test": len(splits["test"]),
        "lid_review_sample": len(sample),
    }
