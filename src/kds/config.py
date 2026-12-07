"""Configuration loading and validation.

All vocabularies (entity types, relation types, stages) are declared in
JSON config files, so the same engine can be re-targeted to a different
domain without touching code.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List


DEFAULT_ENTITY_TYPES = [
    {"code": "PER", "name": "人物", "desc": "个体行动者"},
    {"code": "CON", "name": "概念/术语", "desc": "概念、方法、操作"},
    {"code": "OBJ", "name": "作品/器物", "desc": "文本、图版、器物"},
    {"code": "INS", "name": "机构/制度", "desc": "组织、制度、出版装置"},
]

DEFAULT_RELATION_TYPES = [
    {"code": "INHERIT", "name": "师承/继承", "directed": True},
    {"code": "PROPOSE", "name": "提出/阐释", "directed": True},
    {"code": "CITE", "name": "著录/引证", "directed": True},
    {"code": "EVOLVE", "name": "演变/转化", "directed": True},
    {"code": "CRITIQUE", "name": "批评/回应", "directed": True},
    {"code": "HOST", "name": "制度承载", "directed": True},
    {"code": "SHARE_TECH", "name": "技术同源", "directed": False},
    {"code": "MIGRATE", "name": "跨域迁移", "directed": True},
    {"code": "INTERTEXT", "name": "互文对照", "directed": False},
]


@dataclass
class Config:
    entity_types: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    relation_types: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    pipeline: Dict[str, Any] = field(default_factory=dict)
    root: str = ""

    def entity_codes(self) -> List[str]:
        return sorted(self.entity_types)

    def relation_codes(self) -> List[str]:
        return sorted(self.relation_types)

    def validate(self) -> List[str]:
        """Return a list of configuration problems (empty == valid)."""
        errs: List[str] = []
        if not self.entity_types:
            errs.append("no entity types defined")
        if not self.relation_types:
            errs.append("no relation types defined")
        for code, spec in self.relation_types.items():
            if not isinstance(spec, dict):
                errs.append(f"relation type {code} must be an object")
        return errs


def _load_json(path: str) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_config(root: str) -> Config:
    """Load configuration from ``root/config/``.

    Missing files fall back to built-in defaults so the engine runs even
    in a bare checkout. Any existing file overrides the defaults.
    """
    cfg_dir = os.path.join(root, "config")
    ent_path = os.path.join(cfg_dir, "entities.json")
    rel_path = os.path.join(cfg_dir, "relations.json")
    pipe_path = os.path.join(cfg_dir, "pipeline.json")

    ents = (
        _load_json(ent_path).get("entity_types", DEFAULT_ENTITY_TYPES)
        if os.path.exists(ent_path) else DEFAULT_ENTITY_TYPES
    )
    rels = (
        _load_json(rel_path).get("relation_types", DEFAULT_RELATION_TYPES)
        if os.path.exists(rel_path) else DEFAULT_RELATION_TYPES
    )
    pipe = _load_json(pipe_path) if os.path.exists(pipe_path) else {
        "stages": ["ingest", "extract", "link", "verify", "export", "report"]
    }

    return Config(
        entity_types={e["code"]: e for e in ents},
        relation_types={r["code"]: r for r in rels},
        pipeline=pipe,
        root=root,
    )
