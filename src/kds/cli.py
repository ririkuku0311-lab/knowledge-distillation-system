"""Command-line interface for KDS.

    kds describe
    kds run --sources examples/design-graphology/data/sources.json \
            --entities examples/design-graphology/data/entities.json \
            --relations examples/design-graphology/data/relations.json \
            --out output/demo
    kds run ... --cooccurrence
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__
from .pipeline import Pipeline


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="kds", description="KDS 知识蒸馏系统：文献 → 知识元 → 关系 → 图谱")
    p.add_argument("--version", action="version", version=f"KDS {__version__}")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("describe", help="显示当前配置（实体/关系类型、阶段）")

    run = sub.add_parser("run", help="运行完整蒸馏流水线")
    run.add_argument("--root", default=os.getcwd(), help="项目根目录")
    run.add_argument("--sources", required=True, help="文献记录 JSON/CSV")
    run.add_argument("--entities", default="", help="知识元声明 JSON")
    run.add_argument("--relations", default="", help="关系声明 JSON")
    run.add_argument("--out", default="", help="输出目录")
    run.add_argument("--cooccurrence", action="store_true",
                     help="补充共现关系候选（低置信，需人工核验）")
    run.add_argument("--json", action="store_true",
                     help="将运行结果摘要打印为 JSON")
    run.add_argument("--no-strict", action="store_true",
                     help="配置错误时继续（记为警告）")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "describe":
        print(Pipeline(os.getcwd()).describe())
        return 0
    if args.cmd == "run":
        pipe = Pipeline(args.root)
        kb = pipe.run(
            sources=args.sources,
            entities=args.entities or None,
            relations=args.relations or None,
            out_dir=args.out or None,
            add_cooccurrence=args.cooccurrence,
            strict=not args.no_strict,
        )
        if args.json:
            print(json.dumps(kb.report.to_dict(), ensure_ascii=False, indent=2))
        else:
            m = kb.report.metrics
            net = m.get("network", {})
            print("蒸馏完成")
            print(f"  文献 {len(kb.sources)} | 知识元 {len(kb.entities)} "
                  f"| 关系 {len(kb.relations)}")
            print(f"  连通分量 {net.get('components', '-')} "
                  f"| 覆盖率 {net.get('coverage', '-')} "
                  f"| 平均度 {net.get('avg_degree', '-')}")
            if args.out:
                print(f"  输出目录: {os.path.abspath(args.out)}")
        return 0
    build_parser().print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
