# 系统架构

## 1. 设计原则

KDS 的架构围绕三条原则展开：

1. **出处即知识**：任何实体或关系若没有指向至少一条已登记文献的 `sources` 字段，S4 核验闸会将其剔除。这条不变量在代码层面强制执行。
2. **配置即领域**：换一个史论专题，只需改 `config/` 下的三份声明文件，不碰流水线代码。
3. **AI 只提案，人来裁决**：S2 的 LLM 抽取与 S3 的共现候选都打上低置信度标记，必须经 S4 阈值过滤并进入 `review_queue.md` 由人工确认。

## 2. 分层

```
┌─────────────────────────────────────────┐
│  表示层   cli.py                          │  ← 命令行 / 未来可接 Web UI
├─────────────────────────────────────────┤
│  编排层   pipeline.py (Pipeline.run)      │  ← 六阶段调用顺序、严格模式
├─────────────────────────────────────────┤
│  阶段层   stages/{ingest,extract,link,    │
│                  verify,export,report}.py │  ← 每个阶段一个纯函数
├─────────────────────────────────────────┤
│  模型层   models.py (Source/Entity/       │
│                 Relation/KnowledgeBase)   │
├─────────────────────────────────────────┤
│  配置层   config.py + config/*.json       │  ← 领域词表、阈值、边界
└─────────────────────────────────────────┘
```

每一层只依赖下层，阶段函数是纯函数（接收 `KnowledgeBase`，返回修改后的 `KnowledgeBase`），因此可以单独测试、单独替换。

## 3. 阶段详解

### S1 采集与预处理 (`ingest.py`)

- 读入 JSON / CSV 文献记录，自动识别顶层数组或 `sources`/`records`/`items` 包装。
- 字段别名兼容：`lang`→`language`、`repo`/`place`→`venue`、`topic`→`tags` 等，适应异构书目。
- 按 `config.pipeline.boundary` 执行筛选：必填字段检查、排除标签、归一化去重。
- 产出：`kb.sources`，并记 `report.dropped["ingest"]`。

### S2 知识元抽取 (`extract.py`)

两种模式：

- **声明式**（默认）：从 `entities.json` 读入人工或上游整理好的实体，完全离线。
- **AI 辅助**：注入一个可调用对象 `llm(text, config) -> [entity dicts]`，从文献自由文本中提案实体。所有提案默认 `confidence=0.6`，进入 S4 等待裁决。

未知类型、重复 ID 会被记录，不直接丢弃（留给 S4 统一处理）。

### S3 关系构建 (`link.py`)

- 读入声明关系，验证头尾实体存在、关系类型合法、非自环、非重复。
- 兼容 `evidence`→`sources`、`rel_label`→`label`，以及中文置信度（高/中/低 → 1.0/0.7/0.4）。
- 可选 `--cooccurrence`：把共享 ≥2 个出处的实体对补成低置信度（0.35）互文候选，供人工判断。

### S4 核验与去噪 (`verify.py`) — 强制闸门

按顺序执行：

1. **出处校验**：`require_provenance` 开启时，剔除 `sources` 为空或指向不存在文献的实体/关系。
2. **置信度阈值**：`confidence_floor`（默认 0.5）过滤 AI 提案与共现候选。
3. **类型校验**：复查实体/关系类型是否在词表内。
4. **同名消歧**：仅在**同类型内**按归一化标签/别名合并，避免把概念「画法几何」与作品《画法几何》错误合并。
5. **自环剔除**：`head == tail` 的关系直接丢弃。
6. **孤儿检测**：无关系相连的实体保留但列入警告，交人工判定。

所有剔除与合并写入 `report.dropped`，生成 `review_queue.md`。

### S5 导出 (`export.py`)

- `knowledge_base.json`：完整 KB，含审计记录。
- `entities.csv` / `relations.csv`：表格视图。
- `graph.graphml`：标准图格式，Gephi/Cytoscape 可直接打开。
- `review_queue.md`：人工核验队列。

### S6 统计与分析 (`report.py`)

- 有 `networkx` 时：连通分量、覆盖率、平均度、密度、直径、平均聚类系数、度中心性 Top12、中介中心性、贪心模块度社群。
- 无 `networkx` 时：内置实现退化版指标（连通分量、平均度、度中心性），保证零依赖可运行。
- 额外产出跨期传播矩阵（按实体 `period` 统计关系方向），用于发现跨时期知识流动主通道。

## 4. 数据流

```
sources.json ─┐
entities.json ┼→ [S1→S2→S3→S4] → KnowledgeBase → [S5→S6] → output/
relations.json┘                      │
                                     └→ review_queue.md → 人工裁决 → 回到 entities/relations
```

人工核验不是流水线外的动作，而是闭环的一部分：`review_queue.md` 中的条目被确认后，回写声明文件，重跑流水线即得到修正后的知识库。

## 5. 可扩展性

- **换实体/关系体系**：改 `config/*.json`。
- **接真实 LLM**：实现 `llm(text, config)` 可调用对象注入 `Pipeline(root, llm=...)`。
- **加新导出格式**：在 `export.py` 的 `formats` 分派中加一个分支。
- **加新核验规则**：在 `verify.py` 中加一个检查步骤，剔除原因自动进审计记录。
