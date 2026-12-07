# KDS · 知识蒸馏系统

> **Knowledge Distillation System** — 把文献、档案与原始数据，蒸馏成可核验、可复用、可计算的结构化知识。

![架构](docs/architecture.svg)

KDS 不是一个一次性的脚本，而是一套**配置驱动、可迁移到任意史论专题**的知识蒸馏流水线。它把"从资料到知识"的过程拆成六个可独立运行、可审计的阶段，并把**出处可追溯**写进核心不变量：

> **没有出处的知识元，不是知识。**（No provenance, no knowledge element.）

---

## 核心能力

| 能力 | 说明 |
|---|---|
| **六阶段流水线** | 采集 → 抽取 → 构建 → 核验 → 导出 → 分析，全链路可复现 |
| **配置驱动** | 实体类型、关系类型、筛选边界、置信度阈值全部在 `config/` 中声明，换专题不改代码 |
| **人机协同** | AI 只做"提案"，所有提案必须过 S4 核验闸；人工核验队列自动生成 |
| **多格式导出** | JSON / CSV / GraphML，可直接喂给 Gephi、Cytoscape、NetworkX、D3 |
| **零依赖核心** | 核心用 Python 标准库即可运行；networkx 仅用于增强网络指标 |
| **全链路审计** | 每次蒸馏都产出 `report.dropped` 与 `review_queue.md`，记录剔除了什么、为什么 |

---

## 六阶段架构

```
   ┌──────────┐   ┌──────────┐   ┌──────────┐
   │ S1 采集   │ → │ S2 抽取   │ → │ S3 构建   │
   │ ingest   │   │ extract  │   │ link     │
   │ 去重/边界 │   │ 知识元    │   │ 关系网络  │
   └──────────┘   └────┬─────┘   └────┬─────┘
                        │  AI 提案      │  共现候选
                        ▼              ▼
   ┌──────────┐   ┌──────────┐   ┌──────────┐
   │ S6 分析   │ ← │ S5 导出   │ ← │ S4 核验 ⛔ │
   │ report   │   │ export   │   │ verify   │
   │ 中心性/社群│   │ 多格式    │   │ 出处闸/去噪│
   └──────────┘   └──────────┘   └──────────┘
```

⛔ **S4 是强制闸门**：出处校验、置信度阈值、跨类型同名消歧、自环剔除、共现候选降级都在这里完成。

---

## 快速开始

### 1. 安装

```bash
git clone https://github.com/ririkuku0311-lab/knowledge-distillation-system.git
cd knowledge-distillation-system
pip install -r requirements.txt        # 可选：networkx（增强网络指标）
```

核心功能不装任何依赖也能跑。

### 2. 查看当前配置

```bash
PYTHONPATH=src python -m kds.cli describe
```

### 3. 跑一遍演示案例（设计图学知识库）

```bash
PYTHONPATH=src python -m kds.cli run \
  --root . \
  --sources examples/design-graphology/data/sources.json \
  --entities examples/design-graphology/data/entities.json \
  --relations examples/design-graphology/data/relations.json \
  --out output/demo
```

输出：

```
蒸馏完成
  文献 68 | 知识元 239 | 关系 424
  连通分量 4 | 覆盖率 0.9874 | 平均度 3.498
  输出目录: .../output/demo
```

> 演示案例的源数据声明了 425 条关系；S4 核验正确识别出 1 条自环
> （`P40 阿尔伯斯 INHERIT 阿尔伯斯`）并剔除，最终沉淀 424 条。
> 这正是 KDS 核验闸的价值——**它会发现原始数据自身的逻辑瑕疵**。

### 4. 运行测试

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

---

## 输出物

| 文件 | 内容 |
|---|---|
| `knowledge_base.json` | 蒸馏后的完整知识库（文献 + 知识元 + 关系 + 审计记录） |
| `entities.csv` / `relations.csv` | 表格视图，供 Excel / pandas 使用 |
| `graph.graphml` | 标准图格式，Gephi / Cytoscape 直接打开 |
| `analysis.json` | 网络指标：连通分量、中心性 Top12、社群、跨期传播矩阵 |
| `review_queue.md` | **人工核验队列**：列出所有被剔除/合并/降级的条目及原因 |

---

## 目录结构

```
knowledge-distillation-system/
├── src/kds/
│   ├── models.py          # 数据模型（Source / Entity / Relation / KB）
│   ├── config.py          # 配置加载与校验
│   ├── pipeline.py        # 六阶段编排
│   ├── cli.py             # 命令行入口
│   └── stages/
│       ├── ingest.py      # S1 采集与预处理
│       ├── extract.py     # S2 知识元抽取（声明式 / LLM 辅助）
│       ├── link.py        # S3 关系构建（含共现候选）
│       ├── verify.py      # S4 核验与去噪（强制闸门）
│       ├── export.py      # S5 多格式导出
│       └── report.py      # S6 统计与网络分析
├── config/                # entities.json / relations.json / pipeline.json
├── docs/                  # 架构、方法论、知识标准、使用指南
├── examples/
│   └── design-graphology/ # 演示案例：设计图学知识库（68 文献 / 239 知识元）
├── tests/                 # 单元测试
├── output/                # 运行输出（演示结果）
└── requirements.txt
```

---

## 迁移到你的专题

1. 准备三份 JSON：`sources.json`（文献）、`entities.json`（知识元）、`relations.json`（关系）
2. 在 `config/entities.json` 与 `config/relations.json` 声明你的类型体系
3. 在 `config/pipeline.json` 设定筛选边界与置信度阈值
4. 运行 `kds run`，检查 `review_queue.md`，人工确认后发布

详见 [使用指南](docs/USAGE.md) 与 [知识标准](docs/KNOWLEDGE_STANDARD.md)。

---

## 文档

- [系统架构](docs/ARCHITECTURE.md)
- [知识蒸馏方法论](docs/METHODOLOGY.md)
- [知识标准与分类体系](docs/KNOWLEDGE_STANDARD.md)
- [使用指南](docs/USAGE.md)

---

## 许可

代码采用 MIT；演示案例数据采用 CC BY-NC-SA 4.0。
