"""Stage S5 - Export to multiple downstream formats."""

from __future__ import annotations

import csv
import json
import os
from collections import Counter
from typing import Any, Dict

from ..models import KnowledgeBase


def _write_json(path: str, obj: Any) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def export(kb: KnowledgeBase, out_dir: str, formats=None) -> Dict[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    formats = formats or ["json", "csv", "graphml"]
    written: Dict[str, str] = {}

    if "json" in formats:
        p = os.path.join(out_dir, "knowledge_base.json")
        _write_json(p, kb.to_dict())
        written["json"] = p

    if "csv" in formats:
        ep = os.path.join(out_dir, "entities.csv")
        with open(ep, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "label", "label_orig", "type", "period",
                        "desc", "sources", "confidence"])
            for e in kb.entities:
                w.writerow([e.id, e.label, e.label_orig, e.type, e.period,
                            e.desc, ";".join(e.sources), e.confidence])
        written["entities_csv"] = ep

        rp = os.path.join(out_dir, "relations.csv")
        with open(rp, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["head", "rel", "tail", "sources", "label", "confidence"])
            for r in kb.relations:
                w.writerow([r.head, r.rel, r.tail, ";".join(r.sources),
                            r.label, r.confidence])
        written["relations_csv"] = rp

    if "graphml" in formats:
        p = os.path.join(out_dir, "graph.graphml")
        lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                 '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">',
                 '<key id="label" for="node" attr.name="label" attr.type="string"/>',
                 '<key id="type" for="node" attr.name="type" attr.type="string"/>',
                 '<key id="rel" for="edge" attr.name="rel" attr.type="string"/>',
                 '<graph edgedefault="directed">']
        for e in kb.entities:
            lines.append(f'  <node id="{e.id}">'
                         f'<data key="label">{_esc(e.label)}</data>'
                         f'<data key="type">{e.type}</data></node>')
        for i, r in enumerate(kb.relations):
            lines.append(f'  <edge id="e{i}" source="{r.head}" target="{r.tail}">'
                         f'<data key="rel">{r.rel}</data></edge>')
        lines += ['</graph>', '</graphml>']
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        written["graphml"] = p

    # Human review queue: everything that was dropped or flagged.
    qp = os.path.join(out_dir, "review_queue.md")
    with open(qp, "w", encoding="utf-8") as fh:
        fh.write("# 人工核验队列\n\n")
        for section, items in kb.report.dropped.items():
            fh.write(f"## {section}（{len(items)}）\n\n")
            for it in items:
                fh.write(f"- {it}\n")
            fh.write("\n")
        for w in kb.report.warnings:
            fh.write(f"> {w}\n")
    written["review_queue"] = qp

    return written


def _esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))
