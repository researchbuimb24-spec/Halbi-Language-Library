"""Community contribution CSV/JSON schema and validator for Halbi datasets."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from halbi_translate.config import SUPPORTED_DIALECTS, SUPPORTED_SCRIPTS

REQUIRED_FIELDS: tuple[str, ...] = (
    "source_lang",
    "source_text",
    "target_lang",
    "target_text",
    "dialect",
    "script",
    "domain",
    "license",
)

ALLOWED_DOMAINS: frozenset[str] = frozenset(
    {
        "conversational",
        "folk",
        "literary",
        "educational",
        "religious",
        "news",
        "elicited",
        "lexicon_example",
        "other",
    }
)


@dataclass(frozen=True, slots=True)
class ContributionRecord:
    """Validated community-contributed parallel sentence."""

    source_lang: str
    source_text: str
    target_lang: str
    target_text: str
    dialect: str
    script: str
    domain: str
    license: str
    contributor_id: str = ""
    verified: bool = False
    synthetic: bool = False
    notes: str = ""


def _validate_row(row: dict[str, object], index: int) -> tuple[ContributionRecord | None, list[str]]:
    errors: list[str] = []
    for field in REQUIRED_FIELDS:
        val = row.get(field)
        if val is None or str(val).strip() == "":
            errors.append(f"row {index}: missing required field '{field}'")

    dialect = str(row.get("dialect", "")).strip().lower()
    if dialect and dialect not in SUPPORTED_DIALECTS:
        errors.append(f"row {index}: invalid dialect '{dialect}' (expected {SUPPORTED_DIALECTS})")

    script = str(row.get("script", "")).strip().lower()
    if script and script not in SUPPORTED_SCRIPTS:
        errors.append(f"row {index}: invalid script '{script}' (expected {SUPPORTED_SCRIPTS})")

    domain = str(row.get("domain", "")).strip().lower()
    if domain and domain not in ALLOWED_DOMAINS:
        errors.append(f"row {index}: invalid domain '{domain}' (expected {sorted(ALLOWED_DOMAINS)})")

    if errors:
        return None, errors

    verified_raw = str(row.get("verified", "false")).strip().lower()
    synthetic_raw = str(row.get("synthetic", "false")).strip().lower()

    rec = ContributionRecord(
        source_lang=str(row["source_lang"]).strip().lower(),
        source_text=str(row["source_text"]).strip(),
        target_lang=str(row["target_lang"]).strip().lower(),
        target_text=str(row["target_text"]).strip(),
        dialect=dialect,
        script=script,
        domain=domain,
        license=str(row["license"]).strip(),
        contributor_id=str(row.get("contributor_id", "")).strip(),
        verified=verified_raw in ("true", "1", "yes"),
        synthetic=synthetic_raw in ("true", "1", "yes"),
        notes=str(row.get("notes", "")).strip(),
    )
    return rec, []


def validate_contributions_csv(path: str | Path) -> tuple[list[ContributionRecord], list[str]]:
    """Validate a community-contribution CSV file against the Halbi schema."""
    p = Path(path)
    valid: list[ContributionRecord] = []
    errors: list[str] = []
    with p.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for idx, row in enumerate(reader, start=1):
            rec, row_errs = _validate_row(row, idx)
            if rec is not None:
                valid.append(rec)
            errors.extend(row_errs)
    return valid, errors


def validate_contributions_json(path: str | Path) -> tuple[list[ContributionRecord], list[str]]:
    """Validate a JSON array or JSONL file of community contributions."""
    p = Path(path)
    raw = p.read_text(encoding="utf-8").strip()
    items: list[dict[str, object]]
    if not raw:
        return [], ["file is empty"]
    if raw.startswith("["):
        items = json.loads(raw)
    else:
        items = [json.loads(line) for line in raw.splitlines() if line.strip()]

    valid: list[ContributionRecord] = []
    errors: list[str] = []
    for idx, item in enumerate(items, start=1):
        rec, row_errs = _validate_row(item, idx)
        if rec is not None:
            valid.append(rec)
        errors.extend(row_errs)
    return valid, errors
