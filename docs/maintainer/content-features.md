# 内容与渲染特性

> 本页是 deeptutor-review 维护者文档的拆分页。返回：[维护者索引](../../README.dev.md)
> 文中以 `docs/...`、`src/...` 开头的路径均相对仓库根目录。

## 图与滑块（Phase 1 W4 切片）

- `FigureSpec.kind = "plot" | "bar" | "panels" | "tikz"`：plot/bar/panels 由确定性 provider 生成 SVG（plot/bar 为固定 640×360）；tikz 经 xelatex→pdftocairo 渲染并清洗；不支持的类型显示占位并把 warning 写入导出 `quality.warnings`。
- `WidgetSpec.expression`：受限算术 AST（`+ - * / **`、`sin/cos/...`、`pi/e`），服务端预计算 5–101 点（默认 41）；浏览器只读 `values`，不 eval。`slider_plot` 已实现曲线与当前参数标记，`slider_formula` 保留数值读数。
- 导出模板用 `DOMParser` 注入 SVG，移除 `script` / `foreignObject` / `on*`；滑块为原生 range，`aria-live` / `aria-valuetext` / 44px 触控。
- TikZ provider 与 `layout_gate.py`（越界/重叠）和 `font_gate.py`（字号）已接入渲染；门禁问题进入导出 `quality.warnings`，门禁失败或工具缺失不会丢弃已渲染图。未做：Mermaid、跨浏览器真机。
- 回归入口：`tests/test_widget_plot.py`、`tests/test_figures.py`、`tests/test_engineering_figures.py`、`tests/test_tikz.py`、`tests/test_layout_gate.py`、`tests/test_font_gate.py`。

## 活书插图内嵌（复习包）

复习包导出页在末尾追加「本章相关插图」块，把该章活书里的图直接以内联 SVG
打印出来，断网可看；语义、样式与灯/暗色和打印规则都与活书同源。

- 数据来源：复习库目录里的 `book-figures.json`（科目 → 章节 → 图）与部署输入 `book-sections.json`（章节 → 讲 → 小节号/标题/锚点），活书本体由 `books.json` 记录的路径解析。`book-sections.json` 由部署方维护，不是公开包生成的产品；`scripts/build-book-figures.py` 只重建插图索引。
- 章节映射按**本学科**目录按小节号和标题对齐，避免不同书共用小节号（如 2.1）
  时借到别科的图；计划里没有的章节（实验课）不渲染该块。
- `figures.py` 负责清洗：去掉 XML 声明与注释、几何数值保留 2 位小数（约省 29%）、
  每个图的 id 加图级前缀（含 `href="#…"`/`url(#…)`）、剔除
  `script/foreignObject/on*/DOCTYPE/ENTITY` 与外部引用，过大（>600,000 字节）或
  XML 不合法则跳过并把标签记入 `missing`。
- 调色板沿用活书变量（`--fig-ink/…`），以 `style="stroke:var(--fig-accent)"`
  的继承方式生效，因此 token 必须挂在块容器上；暗色、`prefers-color-scheme`
  与打印各有覆盖。
- 单页导出（`/api/review/{id}/export`、MCP 资源、`review_export_link`）用包标题
  自动找图；整树导出（`review_export_tree`）额外给一个相对活书的 `href`，图缺 SVG
  时退化成链接行而不是静默消失。


## 答题骨架与知识卡

生成包会在 section 前插入「符号与单位」callout（来自概念 notes 的 `symbols`，逐条去重、最多 12 条；无 notes 时回退到公式变量），并把 notes 的 `self_check / pitfalls / assumptions` 存为 `Item` 可选字段。它们只在答案解析面板内渲染；`review_today` 的白名单不会暴露这些答题后才可见的内容。空字段从 `content_hash` 剔除，旧包哈希不变。回归见 `tests/test_study_aids.py`、`tests/test_concept_notes.py`、`tests/test_symbols.py`。

## 对比表（P6）

concept notes 现在可以返回可选的 `compare`（2-4 列、1-6 行、单元格不超过 40 字）；校验通过后写成 `Item.study_table` 的 Markdown 表，只在答题后的答案解析里显示「对照表」。单元格里的 `|` 会转成全角 `｜`，换行折叠为空格；空值从 `content_hash` 剔除，旧包哈希不变。`review_today` 白名单不包含 `study_table`，`review_attempt` 与导出才释放。notes 每批最多 2 个概念（扩大后的 schema 在真实链路里 4 个概念即被截断，截断的 JSON 会丢失整批），空回复重试一次；真实链路里曾出现空回包，修复后不再让 study aids/对照表整批消失。

## 表格与代码块（P5）

导出页把说明中的 Markdown 管道表和围栏代码渲染为一等块：表格支持对齐、横向滚动、表头与行分隔（窄屏单元格最小 116px，表格自身滚动而页面不溢出）；代码块等宽、保留空白、不跑 MathJax。生成侧 `_plain_markdown` 保留表格与围栏（不再压成 `cell · cell`），`_clean_text` 只对围栏外文本做数学转义与标识符包裹；G3 跳过围栏代码，代码里的 `$`/`|`/`<` 不会误判。打印时表格行不跨页、代码换行不裁切。

## 多学科章节识别（P4）

`infer_chapters` 原先只认 `第N章` / `实验N`，微机（`第N讲`）、信号（`chN` 课件）整库落到「其他」，`review_generate` 无法按讲生成。现在按 **章 > 实验 > 讲 > 课件** 的优先级识别：`第N讲/第N课/第N次课`、`chN/CHN`；`课程重点/复核报告` 这类文档类型标题、`MC1-1-1` 内部代码与 `第四章` 重述标题会被剔除；同一章同时有 `第1讲` 与真实主题时取第一个非空主题。实测：微机 11 讲、信号 7 讲 + 10 个课件章、DSP 9 章 + 10 讲；高频/电磁场/数电/模电的既有章节名不变。

## 符号表与长期进度（P3）

`symbols.py` 把 notes 的 `symbols` 段落规范化为「符号：含义，单位」逐行列表：只保留以 `$...$` 或裸 ASCII 符号开头的定义，丢掉定义前的说明句，同一符号只保留第一次定义，上限 12 行 / 700 字；解析不到定义时原样返回。生成时写入，导出时对旧包同样生效（不改 `content_hash`）。复习页 hero 新增 `已复习 X / N 个知识点 [· M 个较稳]`；`较稳 = review_count >= 3 且 lapse_count == 0`，不使用 retrievability，避免在作答前暗示遗忘曲线。

## 工程多子图（P1）

`FigureSpec(kind="panels")` 支持 1–4 个共享 x 轴的 panel：`shear` 用 `segments: [[x0, x1, value], …]`，`moment`/`line` 用 `points: [[x, value], …]` 与 `marks`。正蓝负橙、数值同时标注、零线与共享 x 轴网格、`caption` 承载符号约定；空 `panels` 从 `content_hash` 剔除，旧包哈希不变。回归见 `tests/test_engineering_figures.py`。
