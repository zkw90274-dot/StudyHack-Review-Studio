# 比赛演示站数据契约（构建脚本 ↔ 前端模板）

> 本文件是 `scripts/build_demo_site.py` 与 `scripts/templates/demo_index.html` 之间唯一的接口约定。
> 任何一方改字段，必须先改这里。

## 1. 产物

```text
site/
├── index.html                 # 单页 + hash 路由
├── assets/tex-svg.js          # 本地 MathJax（构建脚本复制）
├── data/demo.json             # 同一份数据的独立文件，便于验收
├── manifest.json              # 引擎/样课/生成时间
└── packs/<spec_id>.html        # 真实引擎导出的题包页
```

## 2. 模板占位符

`scripts/templates/demo_index.html` 只允许两个占位符：

| 占位符 | 替换为 |
|---|---|
| `{{DEMO_JSON}}` | 完整 JSON（`ensure_ascii=False`；`</script>` 需转义） |
| `{{GENERATED_AT}}` | 人类可读生成时间，如 `2026-11-27 21:00` |

JSON 嵌入方式：

```html
<script id="demo-data" type="application/json">{{DEMO_JSON}}</script>
```

前端用 `JSON.parse(document.getElementById('demo-data').textContent)` 读取。

## 3. JSON 结构

```json
{
  "generated_at": "2026-11-27T21:00:00+08:00",
  "engine": {
    "name": "deeptutor-review",
    "version": "1.7.3",
    "tools": 20,
    "tests": "1573 passed, 8 skipped",
    "check": "core deeptutor    : 1.7.3 (standalone)\n...",
    "tool_names": ["review_specs", "review_due", "..."],
    "mcp_config": "{\n  \"mcpServers\": {\n    \"studyhack-review\": {\n      \"command\": \"studyhack-review-mcp\"\n    }\n  }\n}"
  },
  "today": {
    "date": "2026-11-27",
    "budget": 6,
    "estimated_minutes": 8,
    "pack_count": 3,
    "concept_count": 6,
    "items": [],
    "weak_concepts": []
  },
  "packs": [
    {
      "id": "demo-sampling",
      "title": "抽样与重建 · 采样定理",
      "items": 6,
      "file": "packs/demo-sampling.html",
      "due": 2,
      "new": 4
    }
  ]
}
```

### 3.1 `today.items[]`

```json
{
  "id": "demo-sampling-q001",
  "spec_id": "demo-sampling",
  "pack_title": "抽样与重建 · 采样定理",
  "kind": "single_choice",
  "stem": "题干，数学公式用 $...$",
  "options": [{"label": "A", "text": "选项"}],
  "answer": {"choice_index": 1, "text": "", "value": null, "tolerance": 0.0},
  "explanation": "解析；必须包含正确答案文本",
  "difficulty": "medium",
  "concept": {"id": "c-...", "name": "概念名", "knowledge_type": "concept"},
  "source": {"title": "自编样课 · 采样定理", "ref": "demo-sample#sampling-1"},
  "next_review": {
    "again": {"date": "2026-11-28", "interval_days": 0.5, "label": "明天"},
    "hard":  {"date": "2026-12-01", "interval_days": 4.0, "label": "3 天后"},
    "good":  {"date": "2026-12-05", "interval_days": 8.0, "label": "8 天后"}
  }
}
```

约定：

- `kind` ∈ `single_choice`、`short_answer`、`numeric`、`flashcard`。
- `single_choice`：`options` 非空，`answer.choice_index` 为 0 基下标。
- `numeric`：`options=[]`，用 `answer.value` 与 `answer.tolerance`。
- `short_answer` / `flashcard`：`options=[]`，用 `answer.text`。
- `next_review` 三档必须齐全；日期为 `YYYY-MM-DD`，`interval_days` 为浮点，`label` 为中文人读文案。
- `weak_concepts[]`：`{"id","name","score","spec_id"}`，按 `score` 降序，最多 5 条。

## 4. 前端约束

- 路由：`#/`（落地）、`#/today`（今日）、`#/engineering`（工程证据）、`#/about`（关于）。
- 无外部网络：不加载 CDN、外链字体、分析脚本；MathJax 仅用本地 `assets/tex-svg.js`，加载失败时保留原始 `$...$` 可读。
- 今日页：一次一题；答案默认隐藏；点「显示答案」后出现三档自评；评分后显示该档 `next_review.label + date`，再进入下一题。
- 评分写入 `localStorage`，键为 `studyhack-demo:v1:<item.id>`，值为 `{"rating":"good","at":1690000000000}`；刷新后恢复。
- 完成页：good / hard / again 计数 + 弱项列表 + 「重新开始」（清空本演示的 localStorage）+ 题包链接。
- 移动端：390×844 可用；按钮最小 44px；不横向滚动。
- 可访问性：所有交互可用键盘；`aria-live` 播报进度与下次复习；对比度达标。
- 首屏：落地页不依赖 MathJax；今日页首次进入再按需加载/排版。

## 5. 文件归属

| 文件 | 归属 |
|---|---|
| `docs/competition/demo-contract.md` | 主会话 |
| `scripts/build_demo_site.py` | 主会话 |
| `src/deeptutor/review/demo_content.py` | 内容子代理 |
| `scripts/templates/demo_index.html` | 前端子代理 |
| `docs/competition/forum-post.md`、`acceptance.md`、`README.md` | 文档子代理 |
| `site/**` | 构建脚本生成，不手改 |
