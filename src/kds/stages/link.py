"""Stage S3 - Relation construction.

Reads declared relations, validates head/tail against the entity pool and
the relation vocabulary, then (optionally) adds co-occurrence candidates.
Co-occurrence edges are marked low-confidence so S4 can drop them unless
corroborated.
"""

from __future__ import annotations

import json
import os
from collections import defaultdict
from typing import Any, Dict, List, Tuple

from ..models import KnowledgeBase, Relation

# Human-friendly confidence labels -> numeric floor used by S4.
_CONF_LABELS = {"高": 1.0, "中": 0.7, "低": 0.4, "high": 1.0,
               "medium": 0.7, "low": 0.4}


def _coerce_conf(value) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    return _CONF_LABELS.get(str(value).strip(), 0.7)


def _read_relations(path: str) -> List[Dict[str, Any]]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        for key in ("relations", "edges", "links", "items"):
            if key in data and isinstance(data[key], list):
                return data[key]
        return [data]
    return data


def link(kb: KnowledgeBase, cfg, relations_path: str,
         add_cooccurrence: bool = False,
         cooc_rel: str = "INTERTEXT") -> KnowledgeBase:
    ids = kb.entity_ids()
    src_ids = kb.source_ids()
    raw: List[Dict[str, Any]] = []
    if relations_path and os.path.exists(relations_path):
        raw = _read_relations(relations_path)

    relations: List[Relation] = []
    violations: List[str] = []
    seen: set = set()

    for d in raw:
        r = Relation(
            head=str(d.get("head", d.get("source", ""))),
            rel=d.get("rel", d.get("type", "")),
            tail=str(d.get("tail", d.get("target", ""))),
            sources=list(d.get("sources") or d.get("evidence", [])),
            label=d.get("label", d.get("rel_label", "")),
            confidence=_coerce_conf(d.get("confidence", 1.0)),
        )
        if r.head not in ids or r.tail not in ids:
            violations.append(f"dangling:{r.head}-{r.rel}->{r.tail}")
            continue
        if r.rel not in cfg.relation_codes():
            violations.append(f"unknown-rel:{r.rel}")
            continue
        if r.head == r.tail:
            violations.append(f"self-loop:{r.head}")
            continue
        key = (r.head, r.rel, r.tail)
        if key in seen:
            violations.append(f"duplicate:{r.head}-{r.rel}->{r.tail}")
            continue
        seen.add(key)
        relations.append(r)

    # Co-occurrence proposals (weak by design): entities sharing >=2 sources.
    if add_cooccurrence:
        by_source: Dict[str, List[str]] = defaultdict(list)
        for e in kb.entities:
            for s in e.sources:
                by_source[s].append(e.id)
        pairs: Dict[Tuple[str, str], int] = defaultdict(int)
        for members in by_source.values():
            members = sorted(set(members))
            for i in range(len(members)):
                for j in range(i + 1, len(members)):
                    pairs[(members[i], members[j])] += 1
        existing = {(r.head, r.tail) for r in relations}
        for (a, b), n in pairs.items():
            if n >= 2 and (a, b) not in existing and (b, a) not in existing:
                relations.append(Relation(
                    head=a, rel=cooc_rel, tail=b,
                    sources=[], label="自动共现候选", confidence=0.35,
                ))
                existing.add((a, b))

    kb.relations = relations
    kb.report.stage_counts["link_in"] = len(raw)
    kb.report.stage_counts["link_out"] = len(relations)
    kb.report.dropped["link"] = violations
    return kb
