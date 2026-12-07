# 演示案例：设计图学知识库（DG-KB）

本目录提供一套**真实、可运行**的输入数据，演示 KDS 如何把设计史论资料蒸馏成知识网络。

## 专题

**文艺复兴透视论 → 画法几何 → 包豪斯基础课程：设计图学的建构与演变**

## 数据

| 文件 | 内容 |
|---|---|
| `data/sources.json` | 68 条文献元数据（一手 45 / 二手 23），含语种、年代、馆藏、主题标签 |
| `data/entities.json` | 239 个知识元（人物 80 / 概念 72 / 作品 60 / 机构 27） |
| `data/relations.json` | 425 条声明关系（9 类） |
| `data/graph_full.json` | 蒸馏前的完整图（备查） |

## 运行

```bash
PYTHONPATH=src python -m kds.cli run \
  --root . \
  --sources examples/design-graphology/data/sources.json \
  --entities examples/design-graphology/data/entities.json \
  --relations examples/design-graphology/data/relations.json \
  --out output/demo
```

## 蒸馏结果

- 文献 **68** 条
- 知识元 **239** 个
- 关系 **424** 条
- 连通分量 4，最大分量覆盖率 98.74%，平均度 3.498

> 输入声明 425 条关系，S4 核验闸剔除 1 条自环
> （`P40 阿尔伯斯 INHERIT 阿尔伯斯`）——原始数据自身的逻辑瑕疵被自动发现。

## 知识发现示例

1. **隐性师承链**：视觉金字塔 → 截景构图 → 画法几何 → 构造练习 → 基础课程
2. **跨期传播主通道**：P1→P2、P2→P5、P4→P7、P6→P7
3. **中心节点**：概念节点（画法几何、基础课程、构造练习）的中介中心性高于明星人物
4. **研究盲区**：18 世纪（P3）节点稀疏；技术同源关系仅 7 条，提示光学装置链条尚未系统梳理

完整报告见 `docs/report.md`（原 DG-KB 项目），本系统负责可复现的蒸馏过程。
