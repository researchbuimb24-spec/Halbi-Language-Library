"""Tests for data_pipeline schema, SOURCES.csv, splitting, cleaning, and review workflow."""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from data_pipeline.clean import passes_quality_filter
from data_pipeline.dedupe import deduplicate_pairs
from data_pipeline.pipeline import run_cleaning_pipeline
from data_pipeline.schema import validate_contributions_csv
from data_pipeline.sources import load_sources
from data_pipeline.split import split_dataset
from review.workflow import export_for_review, import_corrections_to_tm


class TestDataPipelineAndReview(unittest.TestCase):
    def test_sources_csv_loads_and_flags_licenses(self) -> None:
        sources = load_sources()
        self.assertGreaterEqual(len(sources), 10)
        by_id = {s.source_id: s for s in sources}
        self.assertIn("ebible_hlb_nt", by_id)
        self.assertEqual(by_id["ebible_hlb_nt"].license, "CC BY-SA 4.0")
        self.assertFalse(by_id["air_community_radio"].is_permissive_for_ingestion)

    def test_contribution_csv_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "contrib.csv"
            with p.open("w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(
                    fh,
                    fieldnames=[
                        "source_lang", "source_text", "target_lang", "target_text",
                        "dialect", "script", "domain", "license", "verified", "synthetic",
                    ],
                )
                writer.writeheader()
                writer.writerow({
                    "source_lang": "en",
                    "source_text": "Hello friend",
                    "target_lang": "hlb",
                    "target_text": "जोहार संगवारी",
                    "dialect": "bastar",
                    "script": "devanagari",
                    "domain": "conversational",
                    "license": "CC BY-SA 4.0",
                    "verified": "true",
                    "synthetic": "false",
                })
                writer.writerow({
                    "source_lang": "en",
                    "source_text": "Bad row",
                    "target_lang": "hlb",
                    "target_text": "",
                    "dialect": "unknown_dialect",
                    "script": "devanagari",
                    "domain": "bad_domain",
                    "license": "CC BY-SA 4.0",
                })
            valid, errors = validate_contributions_csv(p)
            self.assertEqual(len(valid), 1)
            self.assertTrue(len(errors) >= 2)

    def test_split_isolates_synthetic_and_prevents_leakage(self) -> None:
        rows = [
            {"source_text": f"sentence {i}", "target_text": f"हल्बी {i}", "synthetic": False}
            for i in range(20)
        ]
        # Duplicate source should stay in same split
        rows.append({"source_text": "sentence 0", "target_text": "हल्बी 0 alt", "synthetic": False})
        # Synthetic must strictly go to train
        rows.append({"source_text": "synthetic item", "target_text": "नकली", "synthetic": True})

        splits = split_dataset(rows, dev_ratio=0.2, test_ratio=0.2, seed=7)
        train_src = {r["source_text"] for r in splits["train"]}
        dev_src = {r["source_text"] for r in splits["dev"]}
        test_src = {r["source_text"] for r in splits["test"]}

        self.assertIn("synthetic item", train_src)
        self.assertNotIn("synthetic item", dev_src)
        self.assertNotIn("synthetic item", test_src)
        self.assertEqual(len(train_src & test_src), 0)
        self.assertEqual(len(dev_src & test_src), 0)
        self.assertEqual(len(train_src & dev_src), 0)

    def test_clean_dedupe_and_pipeline(self) -> None:
        ok, _ = passes_quality_filter("hi", "जोहार")
        self.assertTrue(ok)
        ok_bad, reason = passes_quality_filter("a", "b")
        self.assertFalse(ok_bad)
        self.assertEqual(reason, "too_short")

        deduped = deduplicate_pairs([
            {"source_text": "Hello", "target_text": "जोहार"},
            {"source_text": "hello ", "target_text": "जोहार"},
        ])
        self.assertEqual(len(deduped), 1)

        with tempfile.TemporaryDirectory() as tmp:
            summary = run_cleaning_pipeline(
                [
                    {"source_lang": "en", "source_text": f"sent {i}", "target_lang": "hlb", "target_text": f"हुन हाट गेलो {i}"}
                    for i in range(10)
                ],
                output_dir=tmp,
                dev_ratio=0.2,
                test_ratio=0.2,
            )
            self.assertEqual(summary["deduped"], 10)
            self.assertTrue((Path(tmp) / "train.jsonl").exists())
            self.assertTrue((Path(tmp) / "lid_manual_verification_sample.jsonl").exists())

    def test_review_export_and_import_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rev_csv = Path(tmp) / "review.csv"
            export_for_review(["Hello!", "Where is the village?"], rev_csv)
            self.assertTrue(rev_csv.exists())

            with rev_csv.open("r", encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            rows[0]["corrected_text"] = "जोहार जी!"
            rows[0]["verified"] = "true"
            rows[0]["reviewer_id"] = "native_01"
            with rev_csv.open("w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                writer.writerows(rows)

            tm_path = Path(tmp) / "tm.jsonl"
            tm, imported = import_corrections_to_tm(rev_csv, save_path=tm_path)
            self.assertEqual(imported, 1)
            self.assertTrue(tm_path.exists())
            matches = tm.lookup("Hello!", source_lang="en", target_lang="hlb")
            self.assertEqual(matches[0].target_text, "जोहार जी!")


if __name__ == "__main__":
    unittest.main()
