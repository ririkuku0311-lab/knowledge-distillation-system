"""Stage S2 - Knowledge element extraction.

Two extraction modes share one interface:

* ``declared``  - entities are explicitly declared in the input file
  (curated / human-authored). This is the default and is fully offline.
* ``assist``    - call an LLM adapter to propose entities from free text.
  The adapter is a pluggable callable; nothing is auto-accepted. Every
  proposed entity carries a confidence score and MUST pass stage S4.

The design keeps AI in a *proposal* role, never an authoritative one.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Callable, Dict, List, Optional

from ..models import Entity, KnowledgeBase

# Optional LLM adapter: may be injected by the caller.
LlmExtractor = Callable[[str, Dict[str, Any]], List[Dict[str, Any]]]


def _entity_from_dict(d: Dict[str, Any], cfg) -> Entity:
    return Entity(
        id=str(d["id"]),
        label=d.get("label", ""),
        type=d.get("type", "CON"),
        label_orig=d.get("label_orig", ""),
        period=d.get("period", ""),
        desc=d.get("desc", ""),
        sources=[s for s in d.get("sources", [])],
        confidence=float(d.get("confidence", 1.0)),
        aliases=list(d.get("aliases", [])),
    )


def _read_entities(path: str) -> List[Dict[str, Any]]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        for key in ("entities", "nodes", "items"):
            if key in data and isinstance(data[key], list):
                return data[key]
        return [data]
    return data


def extract(kb: KnowledgeBase, cfg, entities_path: str,
            llm: Optional[LlmExtractor] = None,
            text_field: str = "note") -> KnowledgeBase:
    """Extract entities from a declared file, optionally LLM-assisted.

    When ``entities_path`` is empty/None and ``llm`` is provided, entities
    are proposed from source ``text_field`` values instead.
    """
    raw: List[Dict[str, Any]] = []
    if entities_path and os.path.exists(entities_path):
        raw = _read_entities(entities_path)

    if not raw and llm is not None:
        for src in kb.sources:
            text = getattr(src, text_field, "") or src.title
            if not text:
                continue
            proposals = llm(text, cfg.pipeline)
            for p in proposals:
                p.setdefault("sources", [src.id])
                p["confidence"] = float(p.get("confidence", 0.6))
                raw.append(p)

    entities: List[Entity] = []
    seen_ids: set = set()
    violations: List[str] = []
    for d in raw:
        e = _entity_from_dict(d, cfg)
        if e.type not in cfg.entity_codes():
            violations.append(f"{e.id}:unknown-type:{e.type}")
        if e.id in seen_ids:
            violations.append(f"{e.id}:duplicate-id")
            continue
        seen_ids.add(e.id)
        entities.append(e)

    kb.entities = entities
    kb.report.stage_counts["extract_in"] = len(raw)
    kb.report.stage_counts["extract_out"] = len(entities)
    kb.report.dropped["extract"] = violations
    return kb
