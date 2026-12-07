# 知识标准与分类体系

## 1. 知识元切分粒度

每个知识元对应一个**可独立标注、可独立引证**的学术实体：

| 类型 | 切分粒度 | 反例（不应作为知识元） |
|---|---|---|
| PER 人物 | 精确到个体 | "某学派学者们"这类集合 |
| CON 概念/术语 | 精确到术语或方法论操作 | 泛化的"风格""影响" |
| OBJ 作品/器物 | 精确到版本或图版集 | 同一文本的不同译本混为一条 |
| INS 机构/制度 | 精确到具体组织或出版装置 | "西方学界"这类模糊集合 |

**判定准则**：若一个单元无法指向至少一条具体文献，就不应成为知识元。

## 2. 著录规范

### 文献（Source）

必填：`id`、`title`。可选但推荐：`author`、`year`、`language`、`kind`、`primary`、`period`、`venue`、`tags`、`verified`、`note`。

字段别名自动兼容：`lang`→`language`、`repo`/`place`/`location`→`venue`、`topic`/`topics`→`tags`、`type`→`kind`、`callno` 并入 `note`。

### 知识元（Entity）

必填：`id`、`label`、`type`、`sources`。可选：`label_orig`、`period`、`desc`、`confidence`、`aliases`。

- `id` 全局唯一，建议带类型前缀（P/C/O/I）。
- `sources` 必须是已登记文献的 ID 列表。
- `confidence` 默认 1.0，AI 提案建议 0.6。

### 关系（Relation）

必填：`head`、`rel`、`tail`。可选：`sources`、`label`、`confidence`。

- 兼容别名：`evidence`→`sources`、`rel_label`→`label`、`type`→`rel`。
- 中文置信度自动映射：高=1.0、中=0.7、低=0.4。

## 3. 实体消歧原则

1. **同名异人**：如两个 `Richard Taylor`，分别给不同 ID，用 `desc` 与 `sources` 区分。
2. **同名异义**：概念与作品同名（如「画法几何」概念 C18 与《画法几何》作品 O20）**保持为不同实体**——S4 的同名合并仅在同类型内进行。
3. **同一人多角色**：统一为一个实体，阶段迁移由关系链（`MIGRATE`/`HOST`）承载，不重复建实体。
4. **归一化**：S4 使用 NFKC 归一化 + 去除标点空白后比对标签/别名。

## 4. 关系类型词表

默认九类（可在 `config/relations.json` 扩展）：

| 代码 | 名称 | 有向 | 语义 |
|---|---|---|---|
| INHERIT | 师承/继承 | 是 | 思想、方法或职位的直接继承 |
| PROPOSE | 提出/阐释 | 是 | 首次提出或系统阐释 |
| CITE | 著录/引证 | 是 | 引用、编纂、出版 |
| EVOLVE | 演变/转化 | 是 | 历时形态转化 |
| CRITIQUE | 批评/回应 | 是 | 质疑、反驳、修正 |
| HOST | 制度承载 | 是 | 机构容纳与支持 |
| SHARE_TECH | 技术同源 | 否 | 共享技术原理但无师承 |
| MIGRATE | 跨域迁移 | 是 | 跨越地理或学科边界 |
| INTERTEXT | 互文对照 | 否 | 文本的平行/对话/互补 |

## 5. 核验标准

| 结论 | 标准 | 处理 |
|---|---|---|
| 高置信 | 一手原文或权威二手明确支持 | 直接入库 |
| 中置信 | 二手研究间接推断 | 入库，标记待核 |
| 低置信 | AI 提案但无直接证据 | 过阈值后进核验队列 |
| 剔除 | 无出处 / 自环 / 低于阈值 / 类型非法 | 记入 `report.dropped`，进核验队列 |

## 6. 审计不变量

每次蒸馏结束后，以下等式必须成立：

```
ingest_in - ingest_dropped = ingest_out
extract_in - extract_dropped = extract_out
link_in - link_dropped = link_out
verify 剔除 + 合并 + 保留 = 上一阶段实体数
```

`review_queue.md` 是人工核验的书面凭证，任何被剔除或合并的条目都可在其中找到原因。
