"""Stage S4 - Verification & denoising (the human-in-the-loop gate).

This stage is deliberately strict. It enforces the core invariant of KDS:

    every knowledge element must carry traceable provenance.

Checks performed:
  1. provenance        - drop entities/relations with empty or invalid sources
  2. confidence floor  - drop low-confidence proposals (configurable)
  3. type/vocab        - re-check vocabularies after any LLM-assisted stage
  4. alias dedup       - merge entities that share a normalised alias/label
  5. orphan entities   - flag entities with no relations (kept, but reported)

A human reviewer is expected to inspect ``report.dropped`` and the
``review_queue`` output produced by the export stage before publishing.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from typing import Dict, List

from ..models import KnowledgeBase


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", (s or "")).lower()
    return re.sub(r"[\s\W_]+", "", s)


def verify(kb: KnowledgeBase, cfg) -> KnowledgeBase:
    policy = cfg.pipeline.get("verification", {})
    floor = float(policy.get("confidence_floor", 0.5))
    require_provenance = bool(policy.get("require_provenance", True))
    src_ids = kb.source_ids()

    # 1-3 entity filtering
    kept_entities = []
    dropped_e: List[str] = []
    for e in kb.entities:
        if require_provenance:
            valid = [s for s in e.sources if s in src_ids]
            if not valid:
                dropped_e.append(f"{e.id}:no-provenance")
                continue
            e.sources = valid
        if e.confidence < floor:
            dropped_e.append(f"{e.id}:low-confidence:{e.confidence}")
            continue
        if e.type not in cfg.entity_codes():
            dropped_e.append(f"{e.id}:bad-type")
            continue
        kept_entities.append(e)

    # 4 alias-based dedup (merge later entity into earlier one).
    #    Scope: same entity type only, so a concept "画法几何" (C18) and a
    #    work 《画法几何》 (O20) stay distinct - cross-type homonyms are
    #    legitimate in domain knowledge graphs and must not be collapsed.
    by_alias: Dict[tuple, object] = {}
    merged: List[str] = []
    final_entities = []
    for e in kept_entities:
        keys = [(e.type, _norm(e.label))] + [(e.type, _norm(a)) for a in e.aliases]
        target = None
        for k in keys:
            if k[1] and k in by_alias:
                target = by_alias[k]
                break
        if target is None:
            final_entities.append(e)
            for k in keys:
                if k[1]:
                    by_alias[k] = e
        else:
            merged.append(f"{e.id}->{target.id}")
            for s in e.sources:
                if s not in target.sources:
                    target.sources.append(s)
            for a in e.aliases:
                if a not in target.aliases:
                    target.aliases.append(a)

    id_map = {e.id: e.id for e in kept_entities}
    for m in merged:
        old, new = m.split("->")
        id_map[old] = new

    # relation filtering with remapped ids
    kept_rels = []
    dropped_r: List[str] = []
    ent_ids = {e.id for e in final_entities}
    for r in kb.relations:
        r.head, r.tail = id_map.get(r.head, r.head), id_map.get(r.tail, r.tail)
        if r.head not in ent_ids or r.tail not in ent_ids:
            dropped_r.append(f"{r.head}-{r.rel}->{r.tail}:dangling")
            continue
        if r.rel not in cfg.relation_codes():
            dropped_r.append(f"{r.head}-{r.rel}->{r.tail}:bad-rel")
            continue
        if r.confidence < floor:
            dropped_r.append(f"{r.head}-{r.rel}->{r.tail}:low-confidence")
            continue
        if require_provenance:
            valid = [s for s in r.sources if s in src_ids]
            if not valid:
                dropped_r.append(f"{r.head}-{r.rel}->{r.tail}:no-provenance")
                continue
            r.sources = valid
        kept_rels.append(r)

    # 5 orphan report
    connected = set()
    for r in kept_rels:
        connected.add(r.head)
        connected.add(r.tail)
    orphans = sorted(ent_ids - connected)

    kb.entities = final_entities
    kb.relations = kept_rels
    kb.report.stage_counts["verify_entities_out"] = len(final_entities)
    kb.report.stage_counts["verify_relations_out"] = len(kept_rels)
    kb.report.dropped["verify_entities"] = dropped_e
    kb.report.dropped["verify_relations"] = dropped_r
    kb.report.dropped["merged_aliases"] = merged
    kb.report.warnings.append(f"孤立知识元 {len(orphans)} 个（已保留，待人工判定）")
    kb.report.metrics["orphans"] = orphans
    return kb
