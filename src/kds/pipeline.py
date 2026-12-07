"""Pipeline orchestration: wires the six stages into one runnable flow."""

from __future__ import annotations

import json
import os
from typing import Any, Callable, Dict, List, Optional

from .config import Config, load_config
from .models import KnowledgeBase
from .stages import export as st_export
from .stages import extract as st_extract
from .stages import ingest as st_ingest
from .stages import link as st_link
from .stages import report as st_report
from .stages import verify as st_verify


class Pipeline:
    """Configurable knowledge-distillation pipeline.

    Parameters
    ----------
    root:
        Project root containing ``config/`` and (optionally) example data.
    llm:
        Optional callable ``(text, config) -> [entity dicts]``. When given,
        entity extraction can be LLM-assisted; all proposals still pass S4.
    """

    def __init__(self, root: str, llm: Optional[Callable] = None):
        self.root = os.path.abspath(root)
        self.config: Config = load_config(self.root)
        self.llm = llm

    def run(self,
            sources: str,
            entities: Optional[str] = None,
            relations: Optional[str] = None,
            out_dir: Optional[str] = None,
            formats: Optional[List[str]] = None,
            add_cooccurrence: bool = False,
            strict: bool = True) -> KnowledgeBase:
        """Execute the full pipeline and return the distilled KnowledgeBase.

        ``strict=True`` raises on configuration errors; ``False`` records
        them as warnings and continues (useful for exploratory runs).
        """
        problems = self.config.validate()
        if problems and strict:
            raise ValueError("配置错误: " + "; ".join(problems))

        kb = KnowledgeBase()
        kb.report.warnings.extend(problems)

        st_ingest.ingest(kb, self.config, sources)
        st_extract.extract(kb, self.config, entities or "", llm=self.llm)
        st_link.link(kb, self.config, relations or "",
                     add_cooccurrence=add_cooccurrence)
        st_verify.verify(kb, self.config)

        analysis = st_report.analyse(kb)
        kb.report.metrics = analysis

        if out_dir:
            st_export.export(kb, out_dir, formats=formats)
            with open(os.path.join(out_dir, "analysis.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(analysis, fh, ensure_ascii=False, indent=2)

        return kb

    def describe(self) -> str:
        lines = [
            "KDS 知识蒸馏系统",
            f"根目录: {self.root}",
            f"实体类型 ({len(self.config.entity_codes())}): "
            + ", ".join(self.config.entity_codes()),
            f"关系类型 ({len(self.config.relation_codes())}): "
            + ", ".join(self.config.relation_codes()),
            "阶段: " + " -> ".join(
                self.config.pipeline.get("stages",
                                         ["ingest", "extract", "link",
                                          "verify", "export", "report"])),
        ]
        return "\n".join(lines)
