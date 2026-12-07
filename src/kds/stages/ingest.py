"""Stage S1 - Ingest & preprocess.

Reads source records from JSON/CSV, normalises fields, removes duplicates
and applies the configured screening boundary (what counts as relevant).
"""

from __future__ import annotations

import csv
import json
import os
import re
from typing import Any, Dict, List, Tuple

from ..models import KnowledgeBase, Source


def _read_records(path: str) -> List[Dict[str, Any]]:
    if path.lower().endswith(".csv"):
        with open(path, encoding="utf-8-sig", newline="") as fh:
            return list(csv.DictReader(fh))
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        for key in ("sources", "records", "items", "data"):
            if key in data and isinstance(data[key], list):
                return data[key]
        return [data]
    return data


def _normalise_text(s: str) -> str:
    s = re.sub(r"\s+", " ", (s or "").strip())
    return s


def ingest(kb: KnowledgeBase, cfg, sources_path: str) -> KnowledgeBase:
    """Populate ``kb.sources`` from a file, with de-duplication."""
    records = _read_records(sources_path)
    seen: set = set()
    kept: List[Source] = []
    dropped_keys: List[str] = []

    # screening boundary from config (optional)
    boundary = cfg.pipeline.get("boundary", {})
    required = boundary.get("required_fields", ["title"])
    exclude_tags = set(boundary.get("exclude_tags", []))

    for rec in records:
        src = Source.from_dict(rec)
        src.title = _normalise_text(src.title)
        src.author = _normalise_text(src.author)
        if not all(getattr(src, f, None) for f in required):
            dropped_keys.append(f"{src.id}:missing-required")
            continue
        if exclude_tags and (set(src.tags) & exclude_tags):
            dropped_keys.append(f"{src.id}:excluded-tag")
            continue
        key = re.sub(r"[^a-z0-9\u4e00-\u9fff]", "",
                     (src.title.lower() + "|" + src.author.lower()))
        if key in seen:
            dropped_keys.append(f"{src.id}:duplicate")
            continue
        seen.add(key)
        kept.append(src)

    kb.sources = kept
    kb.report.stage_counts["ingest_in"] = len(records)
    kb.report.stage_counts["ingest_out"] = len(kept)
    kb.report.dropped["ingest"] = dropped_keys
    return kb
