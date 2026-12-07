"""Core data models for KDS.

Every distilled fact is traceable to at least one source. This is the
single most important invariant of the whole system: no provenance, no
knowledge element.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Set


@dataclass
class Source:
    """A bibliographic / documentary source (level-1 input)."""

    id: str
    title: str
    author: str = ""
    year: Optional[int] = None
    language: str = ""
    kind: str = ""          # e.g. T1 primary, T2 teaching doc, T4 secondary
    primary: bool = True
    period: str = ""
    venue: str = ""         # repository / database / publisher
    tags: List[str] = field(default_factory=list)
    verified: bool = False
    note: str = ""

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Source":
        # Accept common field aliases so heterogeneous bibliographies can be
        # ingested without pre-normalisation.
        language = d.get("language") or d.get("lang", "")
        kind = d.get("kind") or d.get("type", "")
        venue = (d.get("venue") or d.get("location")
                 or d.get("repo") or d.get("place", ""))
        tags = d.get("tags") or d.get("topics") or d.get("topic", [])
        callno = d.get("callno", "")
        note = d.get("note", "")
        if callno:
            note = f"{note} | 馆藏号: {callno}".strip(" |")
        return cls(
            id=str(d.get("id", "")),
            title=d.get("title") or d.get("title_zh", ""),
            author=d.get("author") or d.get("author_zh", ""),
            year=d.get("year"),
            language=language,
            kind=kind,
            primary=bool(d.get("primary", True)),
            period=d.get("period", ""),
            venue=venue,
            tags=list(tags),
            verified=bool(d.get("verified", False)),
            note=note,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id, "title": self.title, "author": self.author,
            "year": self.year, "language": self.language, "kind": self.kind,
            "primary": self.primary, "period": self.period, "venue": self.venue,
            "tags": self.tags, "verified": self.verified, "note": self.note,
        }


@dataclass
class Entity:
    """A distilled knowledge element (node in the graph)."""

    id: str
    label: str
    type: str                       # PER / CON / OBJ / INS / ... (config-driven)
    label_orig: str = ""
    period: str = ""
    desc: str = ""
    sources: List[str] = field(default_factory=list)   # source IDs
    confidence: float = 1.0
    aliases: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id, "label": self.label, "label_orig": self.label_orig,
            "type": self.type, "period": self.period, "desc": self.desc,
            "sources": self.sources, "confidence": self.confidence,
            "aliases": self.aliases,
        }


@dataclass
class Relation:
    """A typed, evidenced edge between two entities."""

    head: str
    rel: str                        # INHERIT / PROPOSE / CITE / ... (config-driven)
    tail: str
    sources: List[str] = field(default_factory=list)
    label: str = ""
    confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "head": self.head, "rel": self.rel, "tail": self.tail,
            "sources": self.sources, "label": self.label,
            "confidence": self.confidence,
        }


@dataclass
class DistillationReport:
    """Machine-readable audit trail of one distillation run."""

    stage_counts: Dict[str, int] = field(default_factory=dict)
    dropped: Dict[str, List[str]] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stage_counts": self.stage_counts,
            "dropped": self.dropped,
            "warnings": self.warnings,
            "metrics": self.metrics,
        }


@dataclass
class KnowledgeBase:
    """The distilled product: sources + entities + relations + audit."""

    sources: List[Source] = field(default_factory=list)
    entities: List[Entity] = field(default_factory=list)
    relations: List[Relation] = field(default_factory=list)
    report: DistillationReport = field(default_factory=DistillationReport)

    # -- lookups -------------------------------------------------------
    def source_ids(self) -> Set[str]:
        return {s.id for s in self.sources}

    def entity_ids(self) -> Set[str]:
        return {e.id for e in self.entities}

    def entity_map(self) -> Dict[str, Entity]:
        return {e.id: e for e in self.entities}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "meta": {
                "sources": len(self.sources),
                "entities": len(self.entities),
                "relations": len(self.relations),
            },
            "sources": [s.to_dict() for s in self.sources],
            "entities": [e.to_dict() for e in self.entities],
            "relations": [r.to_dict() for r in self.relations],
            "report": self.report.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "KnowledgeBase":
        kb = cls()
        kb.sources = [Source.from_dict(x) for x in d.get("sources", [])]
        kb.entities = [
            Entity(
                id=str(x["id"]), label=x.get("label", ""),
                type=x.get("type", "CON"), label_orig=x.get("label_orig", ""),
                period=x.get("period", ""), desc=x.get("desc", ""),
                sources=list(x.get("sources", [])),
                confidence=float(x.get("confidence", 1.0)),
                aliases=list(x.get("aliases", [])),
            )
            for x in d.get("entities", [])
        ]
        kb.relations = [
            Relation(
                head=x["head"], rel=x["rel"], tail=x["tail"],
                sources=list(x.get("sources", [])),
                label=x.get("label", ""),
                confidence=float(x.get("confidence", 1.0)),
            )
            for x in d.get("relations", [])
        ]
        kb.report = DistillationReport(
            stage_counts=d.get("report", {}).get("stage_counts", {}),
            dropped=d.get("report", {}).get("dropped", {}),
            warnings=list(d.get("report", {}).get("warnings", [])),
            metrics=d.get("report", {}).get("metrics", {}),
        )
        return kb
