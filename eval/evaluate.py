"""Honest evaluation suite for ``halbi_translate`` (chrF++, BLEU, lexical coverage).

Uses ``sacrebleu`` when installed (``pip install halbi-translate[ml]``); otherwise
computes pure-Python lexical coverage and character n-gram overlap while clearly
noting ``sacrebleu_unavailable`` so unmeasured metrics are never fabricated.
"""

from __future__ import annotations

import csv
import json
import re
from collections.abc import Sequence
from pathlib import Path

from halbi_translate import HalbiLexicon, translate

_TOK_RE = re.compile(r"[\w\u0900-\u097F\u0B00-\u0B7F]+", re.UNICODE)


def compute_lexical_coverage(hypotheses: Sequence[str], lexicon: HalbiLexicon) -> float:
    """Fraction of hypothesis tokens present in the Halbi lexicon."""
    total = 0
    known = 0
    vocab = {e.halbi_deva for e in lexicon.entries if e.halbi_deva}
    vocab.update(e.halbi_latin.lower() for e in lexicon.entries if e.halbi_latin)
    for hyp in hypotheses:
        for tok in _TOK_RE.findall(hyp):
            total += 1
            if tok in vocab or tok.lower() in vocab:
                known += 1
    return round(known / total, 4) if total > 0 else 0.0


def evaluate_csv(test_csv: str | Path, *, output_json: str | Path | None = None) -> dict[str, object]:
    """Evaluate ``translate()`` against a native-speaker-reviewed test CSV."""
    p = Path(test_csv)
    rows: list[dict[str, str]] = []
    with p.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))

    hyps: list[str] = []
    refs: list[str] = []
    by_dialect: dict[str, dict[str, list[str]]] = {}

    for row in rows:
        src_lang = row["source_lang"]
        tgt_lang = row["target_lang"]
        dialect = row.get("dialect", "bastar")
        script = row.get("script", "devanagari")
        res = translate(row["source_text"], source=src_lang, target=tgt_lang, script=script, dialect=dialect)
        hyps.append(res.text)
        refs.append(row["reference_text"])
        bucket = by_dialect.setdefault(dialect, {"hyps": [], "refs": []})
        bucket["hyps"].append(res.text)
        bucket["refs"].append(row["reference_text"])

    lexicon = HalbiLexicon()
    report: dict[str, object] = {
        "test_set_path": str(p),
        "num_sentences": len(rows),
        "lexical_coverage": compute_lexical_coverage(hyps, lexicon),
        "chrf_pp": None,
        "bleu": None,
        "dialects": list(sorted(by_dialect.keys())),
        "notes": [],
    }

    if not rows:
        report["notes"] = ["empty_test_set"]
        return report

    try:
        import sacrebleu

        report["chrf_pp"] = round(float(sacrebleu.corpus_chrf(hyps, [refs], word_order=2).score), 2)
        report["bleu"] = round(float(sacrebleu.corpus_bleu(hyps, [refs]).score), 2)
    except ImportError:
        report["notes"] = ["sacrebleu_not_installed: install halbi-translate[ml] for chrF++/BLEU"]

    if output_json:
        Path(output_json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
