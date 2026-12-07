# 使用指南

## 环境

- Python 3.8+
- 核心功能零依赖
- 可选：`pip install networkx`（增强网络指标：密度、直径、聚类系数、中介中心性、社群检测）

## 命令行

### 查看配置

```bash
PYTHONPATH=src python -m kds.cli describe
```

### 运行蒸馏

```bash
PYTHONPATH=src python -m kds.cli run \
  --root . \
  --sources <文献JSON或CSV> \
  --entities <知识元JSON> \
  --relations <关系JSON> \
  --out <输出目录> \
  [--cooccurrence] \
  [--json] \
  [--no-strict]
```

参数说明：

| 参数 | 说明 |
|---|---|
| `--root` | 项目根目录，用于定位 `config/` |
| `--sources` | 文献记录（必填） |
| `--entities` | 知识元声明（可省略，此时需注入 LLM） |
| `--relations` | 关系声明（可省略） |
| `--out` | 输出目录（省略则只返回结果不落盘） |
| `--cooccurrence` | 补充共现关系候选（低置信度，需人工核验） |
| `--json` | 以 JSON 打印审计记录 |
| `--no-strict` | 配置错误时仅警告不中断 |

### 运行测试

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

## Python API

```python
from kds.pipeline import Pipeline

pipe = Pipeline("/path/to/project")

kb = pipe.run(
    sources="data/sources.json",
    entities="data/entities.json",
    relations="data/relations.json",
    out_dir="output/run1",
    formats=["json", "csv", "graphml"],
    add_cooccurrence=False,
)

print(len(kb.entities), len(kb.relations))
print(kb.report.metrics["network"])
```

### 注入 LLM 抽取器

```python
def my_llm(text, config):
    # 调用你的模型，返回实体提案列表
    return [
        {"id": "AUTO001", "label": "…", "type": "CON",
         "desc": "…", "sources": ["S001"], "confidence": 0.6}
    ]

pipe = Pipeline("/path/to/project", llm=my_llm)
kb = pipe.run(sources="data/sources.json")  # 不传 entities 即从文献文本提案
```

所有提案仍经过 S4 核验闸：无出处或低于阈值者会被剔除并记入 `review_queue.md`。

## 输入文件格式

### sources.json

支持三种形状：顶层数组、`{"sources": [...]}`、单条对象。

```json
{
  "sources": [
    {"id": "S001", "title": "De pictura", "author": "Alberti",
     "year": 1435, "lang": "la", "type": "T1", "primary": true,
     "period": "P1", "repo": "GallicaBnF", "topic": ["透视"]}
  ]
}
```

### entities.json

```json
[
  {"id": "C01", "label": "视觉金字塔", "type": "CON",
   "period": "P1", "desc": "……", "sources": ["S001"]}
]
```

### relations.json

```json
[
  {"head": "P01", "rel": "INHERIT", "tail": "P02",
   "evidence": ["S001"], "confidence": "高"}
]
```

## 迁移到新专题的检查清单

- [ ] 在 `config/entities.json` 声明实体类型
- [ ] 在 `config/relations.json` 声明关系类型
- [ ] 在 `config/pipeline.json` 设定筛选边界与置信度阈值
- [ ] 准备三份输入 JSON
- [ ] 运行 `kds run --out output/run1`
- [ ] 阅读 `output/run1/review_queue.md`，人工裁决
- [ ] 回写声明文件，重跑
- [ ] 用 `analysis.json` 与 GraphML 做知识发现

## 常见问题

**Q：为什么关系数比输入少？**
A：S4 剔除了自环、悬空引用、无出处或低于置信度阈值的关系。原因见 `review_queue.md`。

**Q：为什么两个同名实体没被合并？**
A：KDS 只在同类型内合并同名实体，避免把概念与作品错误合并。若确需合并，请在声明文件中统一 ID。

**Q：没有 networkx 会怎样？**
A：S6 自动使用内置实现，仍输出连通分量、平均度、度中心性与跨期矩阵，只是不计算密度、直径、聚类系数与社群。
