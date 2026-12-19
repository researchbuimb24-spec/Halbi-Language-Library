"""Loader and compliance helpers for ``SOURCES.csv``."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from halbi_translate.config import PROJECT_ROOT

DEFAULT_SOURCES_CSV = PROJECT_ROOT / "SOURCES.csv"


@dataclass(frozen=True, slots=True)
class DataSource:
    """Single row from ``SOURCES.csv``."""

    source_id: str
    name: str
    language: str
    url: str
    license: str
    estimated_size: str
    dialect: str
    script: str
    status: str
    notes: str = ""

    @property
    def is_permissive_for_ingestion(self) -> bool:
        """Return True only when status/license allow automated collection."""
        blocked_statuses = {"blocked_license", "manual_review", "no_active_edition"}
        return self.status not in blocked_statuses


def load_sources(path: str | Path | None = None) -> list[DataSource]:
    """Load all registered sources from ``SOURCES.csv``."""
    p = Path(path) if path else DEFAULT_SOURCES_CSV
    rows: list[DataSource] = []
    with p.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            rows.append(
                DataSource(
                    source_id=row.get("source_id", ""),
                    name=row.get("name", ""),
                    language=row.get("language", ""),
                    url=row.get("url", ""),
                    license=row.get("license", ""),
                    estimated_size=row.get("estimated_size", ""),
                    dialect=row.get("dialect", ""),
                    script=row.get("script", ""),
                    status=row.get("status", ""),
                    notes=row.get("notes", ""),
                )
            )
    return rows
