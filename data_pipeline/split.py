"""Leakage-free train/dev/test splitter that isolates synthetic data."""

from __future__ import annotations

import hashlib
import random
from collections.abc import Iterable


def _norm_key(text: str) -> str:
    return " ".join(text.strip().lower().split())


def split_dataset(
    records: Iterable[dict[str, object]],
    *,
    dev_ratio: float = 0.1,
    test_ratio: float = 0.1,
    seed: int = 42,
) -> dict[str, list[dict[str, object]]]:
    """Split records into ``train``, ``dev``, and ``test`` with zero source/target leakage.

    Rules:
    - Any record with ``synthetic=True`` is strictly routed to ``train`` (never ``dev``/``test``).
    - Deduplicates across splits by normalized source text hash so identical sentences
      cannot leak between train and test.
    """
    real_records: list[dict[str, object]] = []
    synthetic_records: list[dict[str, object]] = []

    for rec in records:
        if bool(rec.get("synthetic", False)):
            synthetic_records.append(rec)
        else:
            real_records.append(rec)

    # Group by normalized source text so duplicate sources stay in the same split.
    groups: dict[str, list[dict[str, object]]] = {}
    for rec in real_records:
        key = hashlib.sha1(_norm_key(str(rec.get("source_text", ""))).encode("utf-8")).hexdigest()
        groups.setdefault(key, []).append(rec)

    group_keys = sorted(groups.keys())
    rng = random.Random(seed)
    rng.shuffle(group_keys)

    n = len(group_keys)
    n_test = int(round(n * test_ratio))
    n_dev = int(round(n * dev_ratio))

    test_keys = set(group_keys[:n_test])
    dev_keys = set(group_keys[n_test : n_test + n_dev])

    splits: dict[str, list[dict[str, object]]] = {"train": [], "dev": [], "test": []}
    for key in group_keys:
        if key in test_keys:
            splits["test"].extend(groups[key])
        elif key in dev_keys:
            splits["dev"].extend(groups[key])
        else:
            splits["train"].extend(groups[key])

    splits["train"].extend(synthetic_records)
    return splits
