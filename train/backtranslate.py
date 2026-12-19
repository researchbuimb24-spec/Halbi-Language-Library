"""Generate explicitly labeled synthetic (back-translated) Halbi training pairs.

All outputs are stamped with ``"synthetic": true`` so ``data_pipeline.split``
strictly isolates them inside ``train`` and NEVER leaks them into ``dev`` or ``test``.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from halbi_translate import translate


def backtranslate_to_jsonl(
    monolingual_sentences: Iterable[str],
    *,
    source_lang: str,
    target_lang: str,
    output_path: str | Path,
    dialect: str = "bastar",
    min_confidence: float = 0.65,
) -> int:
    """Write synthetic pairs above ``min_confidence`` to JSONL with ``synthetic=True``."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    kept = 0
    with out.open("w", encoding="utf-8") as fh:
        for sent in monolingual_sentences:
            res = translate(sent, source=source_lang, target=target_lang, dialect=dialect)
            if res.confidence < min_confidence:
                continue
            record = {
                "source_lang": target_lang,
                "source_text": res.text,
                "target_lang": source_lang,
                "target_text": sent.strip(),
                "dialect": dialect,
                "script": res.script,
                "domain": "synthetic_backtranslation",
                "synthetic": True,
                "verified": False,
                "confidence": res.confidence,
            }
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            kept += 1
    return kept
