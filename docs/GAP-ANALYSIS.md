# 缺口分析（渐进式披露）

> **怎么读**：G0 看结论，G1 看根因，G2 查清单，G3 读细节与改法，G4 看排序。
> 停在任何一层都能做决定。文中链接相对本文件。
>
> 本文只谈**缺什么、为什么缺、怎么补**；现有能力与不变量见
> [PROJECT-MAP.md](PROJECT-MAP.md)（其 L4 已列交付侧遗留项：wheel 验收、tag、陈旧引用），
> 维护流程见 [README.dev.md](../README.dev.md)。本文的 32 条是**产品与工程能力缺口**，
> 与那批交付项不重叠。

---

## G0 · 30 秒

| 问题 | 答案 |
|---|---|
| 一句话结论 | 复习闭环本身完整，**闭环保不住两头**：教材进不来（只吃 `.md/.txt`），练完回不去（离线自评不回传）；中间的调度参数又基本锁死（`plan` 不可写、分钟预算不生效） |
| 缺口总数 | 32 条：P0 6 条、P1 13 条、P2 13 条。其中 7 条属"字段/函数已存在但无人使用"：`variant_of`、`retry_after_items`、`events_for_spec`、`index_staleness_warning`、`language`、`knowledge_type`/`prerequisites`、`outputSchema`（3/20） |
| 最贵的三件 | ① PDF/PPT → KB 入库 ② `plan.exam_date` / `daily_minutes` 的独立写路径 ③ 离线自评回流 |
| 不做的代价 | 期末冲刺（`sprint`/`final_week`）在 MCP 下永远触发不了；手机/打印练习的评分永远不进调度 |
| 不该做的 | 补 Mastery/日历/看板/Co-Writer 的本地实现——这些按设计是可选适配器，补齐反而破坏独立发行边界 |

---

## G1 · 5 分钟：三条根因

### 根因一：资料入口被切掉了，但文件名约定留下了

独立仓把 DeepTutor 的解析链（docling / markitdown / pymupdf4llm / mineru / tika）留在了仓外，
只保留了它**产出**的文件命名约定（`000_md转换__第一章__…md`）。

后果是一个自相矛盾的入口：

- 章节列表**按文件名**分组，任何后缀都算数 —— [generate.py:498](../src/deeptutor/review/generate.py#L498) 起只判断 `is_file()`；
- 生成时却只读 `.md/.markdown/.txt` —— [coordinator.py:14](../src/deeptutor/agents/question/coordinator.py#L14)，其余后缀直接抛 `chapter has no text/markdown sources`。

所以一个只有 `第1章_绪论.pdf` 的知识库：**章节列得出来，点进去必然失败**。真实知识库里模电 21 个
PDF、高频 33 个 PDF 就停在"列得出来但生成不了"这一格。

### 根因二：题库是"读得进、调不动"

外部数据兼容是这次抽离最成功的部分：把 `workspace/review` 整份复制过来即可读，48 包、`due_overview`
正常。但**写路径只覆盖内容**：

- `ReviewPlan`（`exam_date` / `daily_minutes` / `target_retention`）没有任何工具能改 ——
  [models.py:344](../src/deeptutor/review/models.py#L344) 有字段，20 个工具里没有写入口；
- `plan` 参与 `content_hash`（只排除 `content_hash` 与 `quality`，[models.py:37](../src/deeptutor/review/models.py#L37)），
  已练过的包改 `plan` 会撞上 `SpecHistoryConflict` —— 哈希守卫在 identity 守卫之前触发，
  [storage.py:680](../src/deeptutor/review/storage.py#L680)；
- `review_correct` 能绕过 identity 守卫，但它的 patch 白名单只有
  `stem/options/answer/explanation/difficulty/source_ids`，[service.py:356](../src/deeptutor/review/service.py#L356)。

于是考场冲刺逻辑（[queue.py:64](../src/deeptutor/review/queue.py#L64) 起，`sprint` ≤14 天 ×1.5、
`final_week` ≤3 天 ×2.0）**只能对从没练过的新包生效**——而那恰恰是最不需要冲刺的对象。

### 根因三：预算单位与调度单位不一致

- 队列只认**题数**：硬上限 `MAX_ITEMS=12`、恢复期 `RECOVERY_LIMIT=8`
  （[queue.py:29](../src/deeptutor/review/queue.py#L29)、实际取用见 [queue.py:393](../src/deeptutor/review/queue.py#L393)）；
- 分钟数只是**事后折算**的报告值 —— `estimated_minutes` 按比例反推，
  [queue.py:492](../src/deeptutor/review/queue.py#L492)；
- `review_plan` 的 `daily_minutes`（15–240）排的是"读几篇"的学习日程，不写进 `spec.plan`，两套预算各算各的。

所以"考前把每日预算调大"这件事，在 MCP 侧没有任何一条路径能让它作用于复习队列。

---

## G2 · 缺口清单

### P0 · 缺了这条链路就不成立（6 条）

| # | 缺口 | 证据 |
|---|---|---|
| 1 | 非文本资料无法入库（PDF/PPTX/扫描件） | 生成只认三种后缀 [coordinator.py:14](../src/deeptutor/agents/question/coordinator.py#L14)；依赖里无解析器 [pyproject.toml:22](../pyproject.toml#L22) |
| 2 | 知识库名单不可发现（`kb` 必须凭空说对） | 全仓 `get_knowledge_bases_root()` 只用于拼 `/<name>/raw`，没有对根目录 `iterdir` |
| 3 | `plan.exam_date` / `daily_minutes` / `target_retention` 不可写 | 无工具；改 `plan` 会改 `content_hash` 从而被拒 [storage.py:680](../src/deeptutor/review/storage.py#L680) |
| 4 | 离线页自评不回传 | 模板 0 处 `fetch`/`XHR`，只写 `localStorage` [review.html:396](../src/deeptutor/review/templates/review.html#L396)；无导入工具 |
| 5 | 生成器不产出 `knowledge_type` / `prerequisites`（`coverage` 回退值无害） | `Concept(...)` 只填 6 个字段 [generate.py:1088](../src/deeptutor/review/generate.py#L1088)；前两者落到默认 `concept` 与空表，generate.py 中零赋值 |
| 6 | 生成器错误提示把模型指向不存在的工具 | "Check the knowledge base name with the knowledge-base tools" [agent_tools.py:3175](../src/deeptutor/review/agent_tools.py#L3175)、[3244](../src/deeptutor/review/agent_tools.py#L3244) |

第 5 条的连锁后果值得单独说明：`KnowledgeType` 决定间隔序列（记忆 0/1/3/7/14/30/60、概念 3/7/14/30、
程序 3/7/14、设计 14/28，[scheduler.py:16](../src/deeptutor/learning/scheduler.py#L16)），
而生成包全部落到默认值 `concept`；`prerequisites` 恒空则让导出端的概念图恒为 `None`
（[export.py:426](../src/deeptutor/review/export.py#L426) 的判空）。**即四套间隔体系与概念图，对生成包基本是死代码。**

### P1 · 缺了体验差一截（13 条）

| # | 缺口 | 证据 |
|---|---|---|
| 7 | 长章 60,000 字符静默截断 | [coordinator.py:13](../src/deeptutor/agents/question/coordinator.py#L13)、[47](../src/deeptutor/agents/question/coordinator.py#L47)；`warnings` 里不记 |
| 8 | 无错题本 / 跨包弱项（只能单包、只取前 5） | `review_weakness` 必填 `spec_id` [agent_tools.py:2120](../src/deeptutor/review/agent_tools.py#L2120)；`WEAKNESS_LIMIT=5` |
| 9 | 无事件历史读取：Agent 答不了"我上周哪几题错了" | `events_for_spec` 在存储层存在（[storage.py:1091](../src/deeptutor/review/storage.py#L1091)），20 个工具无一处调用 |
| 10 | `variant_of` 有校验无生产、`retry_after_items` 有上报无消费 | [models.py:161](../src/deeptutor/review/models.py#L161) 只有校验；`retry_after_items` 仅 [correction.py:147](../src/deeptutor/review/correction.py#L147) 与测试 |
| 11 | 会话模式（混合/复习/新题/弱项）MCP 侧不可达 | `build_session_plan` 只在 HTTP `GET /api/review/{id}/session` 暴露 [api.py:579](../src/deeptutor/review/api.py#L579)；`review_session_plan` 是跨包预览，无 `mode` |
| 12 | 无 leech / suspend：反复失败的题只会继续排期 | 调度器只累计 `lapse_count` 并把 `consecutive_wrong` 归零 [scheduler.py:349](../src/deeptutor/learning/scheduler.py#L349)；唯一上限是每概念 10000 事件 |
| 13 | 无题包删除/归档、无事件导出、无备份 | storage 的 `DELETE` 只覆盖 links/anchors/daily_tasks；无 `def delete_spec` |
| 14 | 生成任务是进程内 daemon，崩溃即"长期 running"，且不可取消、不清理历史 job 文件 | `Thread(daemon=True)` [jobs.py:347](../src/deeptutor/review/jobs.py#L347)；`JOB_STALE_SECONDS=3600` [jobs.py:41](../src/deeptutor/review/jobs.py#L41)；`gen-*.json` 只扫不删 |
| 15 | `--check` 不报 KB 可用性、模型变量、TeX 工具链 | [mcp_server.py:299](../src/deeptutor/review/mcp_server.py#L299) 起只报版本/工具数/home/能力开关 |
| 16 | 单包指标无跨包汇总 | `review_metrics` 必填 `spec_id` 且 `days≤365` [agent_tools.py:772](../src/deeptutor/review/agent_tools.py#L772) |
| 17 | `review_attempt` 无 `occurred_at`：补录/离线回流只能记成"现在" | 参数表只有 `elapsed_ms`（[agent_tools.py:1767](../src/deeptutor/review/agent_tools.py#L1767)），事件 `ts` 由服务端取 `time.time()` |
| 18 | `review_today` 不能改题数/时长：学习者说"只练 3 题"做不到 | 参数只有 `spec_id` 与 `include_draft`；分钟/条数只能走 HTTP `GET /session?limit=&minutes=` |
| 19 | MCP 侧无法从 JSON 导入/自定义一个题包 | 只有 HTTP `PUT /api/review/specs/{id}` [api.py:499](../src/deeptutor/review/api.py#L499)；20 个工具里没有建包入口 |

### P2 · 缺了只是少个能力（13 条）

| # | 缺口 | 证据 |
|---|---|---|
| 20 | 只有 HTML 导出，无 Anki `.apkg` / CSV / 事件 JSON 子集 | 全仓无 `apkg`/`anki` 导出 |
| 21 | 三档自评无 Easy 档，`target_retention` 不可调 | `RATING_MAP` 三档 [adapter.py:34](../src/deeptutor/review/adapter.py#L34)；`ReviewPlan.target_retention` 0.7–0.99 但无写入口 |
| 22 | `language="en"` 是死字段：模板与生成都写死中文 | 生成硬编码 `language="zh"` [generate.py:1029](../src/deeptutor/review/generate.py#L1029)；`<html lang="zh-CN">` 与模板内 99 条中文界面文案（约 700 个汉字） |
| 23 | `index_staleness_warning` 在独立仓为死代码 | 需要 `<kb>/metadata.json:last_indexed_at` [generate.py:268](../src/deeptutor/review/generate.py#L268)，本包从不写 |
| 24 | 未用 MCP prompts / elicitation / progress 通知 | 全仓 grep 零命中；`outputSchema` 仅覆盖 3 个工具 [mcp_output.py:32](../src/deeptutor/review/mcp_output.py#L32) |
| 25 | 无 token/成本计量，网络失败只按异常类名重试一次 | [jobs.py:628](../src/deeptutor/review/jobs.py#L628) 起的 `_NETWORK_ERROR_NAMES`；无 usage 统计 |
| 26 | 无 CI、无 lint/类型配置、无 CHANGELOG、无 release tag | 无 `.github/`；`pyproject.toml` 无 ruff/mypy 段；`git tag` 为空 |
| 27 | 活书三件输入（`books.json` / `book-sections.json` / `book-figures.json`）无人生产 | 只有 `skills/interactive-study-book-svg/SKILL.md` 规范；缺则插图块整体消失 |
| 28 | 活书插图路径相对 checkout，跨机器失效 | 实测：只复制 review home → `review_book_figures` 返回 `None` |
| 29 | 网页端无认证（设计如此，需部署侧兜底） | `/ui` 只读 [api.py:489](../src/deeptutor/review/api.py#L489)；无 `Depends` |
| 30 | 计划排到"章"，不排到知识点 | `plan_service` 以章节为工作单元 |
| 31 | Mermaid 未实现；未做跨浏览器真机验证 | [content-features.md:12](maintainer/content-features.md#L12) 自陈 |
| 32 | 无 `PRAGMA integrity_check`，也无维护 CLI（备份/校验/压缩） | 全仓零命中；打开库只做版本迁移 [storage.py:298](../src/deeptutor/review/storage.py#L298) |

---

## G3 · 细节与改法（三个 P0 方向 + 三条连锁项）

### 1 · 资料入库：先补"转换"，再谈"检索"

最小闭环（不做分块、不做向量检索也能用）：

1. 新增可选依赖 `pymupdf4llm`（纯 Python，无外部进程）与 `markitdown`（PPTX/DOCX）；
   二者都只在 `review_kb_import` 调用时 import，保持默认安装体积不变。
2. 新增工具 `review_kb_import(kb, paths|glob, dest_prefix)`：把 `raw/` 下的 PDF/PPTX 转成
   `第N章_<原标题>.md`，与 [generate.py:461](../src/deeptutor/review/generate.py#L461) 的
   `_chapter_marker` 约定对齐，产出即可被现有章节列表识别。
3. 转换失败**逐文件**记录到返回的 `failures`，不要整体 500——一个扫描件失败不该阻塞同章其余文件。
4. 顺带补 `list_kbs()`（或 `review_generate(kb=null)` 返回名单），消灭 P0 第 6 条指向空工具的提示。

验收：造一个"只有 PDF"的 KB → `review_kb_import` → `review_generate` 章节列表 → 生成成功入库。

### 2 · 计划可写：给 `plan` 一条独立写路径

`plan` 是调度参数，不是学习内容，本不该进 `content_hash`。两种改法，建议第二种：

- **A（改哈希）**：把 `plan` 加入 `_HASH_EXCLUDE`。改动最小，但会让所有旧包的 `content_hash` 变化一次，
  等于对每个包做一次内容改写，与"既有题包格式不动"的兼容面冲突。
- **B（加豁免）**：新增 `ReviewService.update_plan(spec_id, *, exam_date=…, daily_minutes=…, target_retention=…)`，
  内部走 `put_spec(..., allow_nonidentity_content_change=True)`（该参数已存在并被
  [service.py:381](../src/deeptutor/review/service.py#L381) 使用），再放一个 `review_plan_settings` 工具
  或给 `review_plan` 加 `action="settings"`。哈希仍会变，但守卫认"identity 未变"而放行。

无论哪种，都要**先补行为测试**：改 `plan` 后既有 `review_events` 仍可回放、`scheduled_interval_days`
按新 `target_retention` 重算、`review_today` 的 `exam.mode` 立刻变化。

### 3 · 自评回流：让打印页/手机练习进调度

导出页已经算好每题的 `answer_index` 与更正选项，只差回传：

1. 页面加"导出我的自评"按钮：把 `localStorage` 里的 `{item_id: 1|2|3}` 序列化成 JSON 下载
   （仍是纯静态、无 `fetch`，符合 CSP 与离线不变量）。
2. 新增工具 `review_import_ratings(spec_id, session_id?, payload)`：按 `item_id` 匹配，
   经既有 `attempt()` 走同一事件追加路径；用 `submission_id = hash(spec_id+item_id+rating)` 保证重复导入幂等。
3. 冲突策略要显式：若该题在当前会话已有更新的 `again` 事件，导入以**不覆盖**为准并回报 `skipped`——
   事件只追加，不修改。
4. 导入必须能带时间：payload 里每项记 `answered_at`，`attempt()` 需要接受一个可选 `occurred_at`
   （否则补录的评分全部落在导入时刻，间隔序列整体偏移）。这是 P1 第 17 条的直接消费方。

### 连锁项 1 · 让 `knowledge_type` / `prerequisites` 有生产方

生成提示词里已有 `difficulty` 与 `concept_name`，加两个字段的成本很低：

- `knowledge_type`：让模型在四类里选一，缺省 `concept`，服务端用白名单校验；
- `prerequisites`：只允许引用**本包内**已出现的 concept 名，服务端做一次闭包校验（防环），
  不合格就丢弃并 `_warn`。

做完这两条，四套间隔序列与概念图才会真正生效；否则导出页的"概念图"区在生成包上永远是空的。

### 连锁项 2 · 让分钟预算真的约束队列

在 `build_today` 的选题循环里增加分钟累加，先抽 due 再抽 new，`estimated_minutes` 改为真实累加值
而不是比例反推（当前 [queue.py:492](../src/deeptutor/review/queue.py#L492)）。

两层预算要分清：**题数上限恒为 `MAX_ITEMS=12`**（不变量，不随计划变）；**分钟预算可取
`plan.daily_minutes` 与考题模式缩放后的值**。二者取先到者，意味着完成 `plan` 写路径后
调大 `daily_minutes` 只会放宽分钟，题数仍封顶 12。
这一步做完，`sprint`/`final_week` 的 ×1.5/×2.0 才真正影响队列（今天它们只影响报告里的数字）。

### 连锁项 3 · 让 60k 截断可见

`_source_text` 返回 `(text, truncated_files: list[str])`，由 `generate_spec_from_kb` 并入
`warnings`（该列表已存在并透传到工具返回与 `quality`）。一行日志 + 一个 warning，
比事后怀疑"为什么后半章没出题"便宜得多。

---

## G4 · 排序与建议

### 按性价比排序

| 序 | 事项 | 理由 | 估算 |
|---|---|---|---|
| 1 | 计划可写（P0 第 3 条） | 唯一"已有功能但永远触发不了"的项，改动局限在服务层 | 半天 + 测试 |
| 2 | 自评回流（P0 第 4 条） | 让离线导出从"只读海报"变成闭环的一半 | 1 天 |
| 3 | 截断可见 + 死提示修正（P1 第 7 条、P0 第 6 条） | 纯告警与文案，零风险 | 1 小时 |
| 4 | `knowledge_type`/`prerequisites` 生产（P0 第 5 条，连锁项 1） | 解锁调度器与概念图 | 1–2 天 + 门禁调整 |
| 5 | 分钟预算生效（连锁项 2） | 让考场加成有意义 | 1 天 + 队列回归 |
| 6 | 资料入库（P0 第 1、2 条） | 价值最高但面最大：新依赖、新工具、新验收 | 3–5 天 |

### 明确不做

- **不**在独立仓补 Mastery / 日历 / 看板 / Co-Writer 的本地实现。它们是可选适配器，
  缺失时的 `ok:false` / `skipped` 是有意设计（[maintainer-notes.md:68](maintainer-notes.md#L68)）。
- **不**为通过某个可选集成测试而把核心模块复制进发行包。
- **不**改哈希语义去"修"A 方案那种全量重算——除非同时接受一次全库 `content_hash` 变更。

---

## 附录 A · 本次复核过、判定**不是**缺口的方向

写在这里，避免以后重复论证：

| 候选方向 | 为什么不算缺口 |
|---|---|
| MCP `sampling` | 已被规范弃用（2027-07 移除），不实现是对的 |
| 服务端判分 | 三档自评是产品不变量，`grade_answer` 只作参考且不改评分（[service.py:161](../src/deeptutor/review/service.py#L161)） |
| 题包内容哈希守卫太严 | 严在设计：防止历史事件指向已消失的 concept/item。P0 第 3 条的 B 方案给 `plan` 开豁免即可，不必放松内容守卫 |
| 导出页安全 | `default-src 'none'`、无外部资源、`_safe_json` 转义 `</script>`、整树导出管理文件校验——都已到位 |
| 会话并发 | `open_session` 用 `BEGIN IMMEDIATE` + 进程内锁双保险（[storage.py:1422](../src/deeptutor/review/storage.py#L1422)），不是缺口 |
| 作答幂等 | `submission_id` 不一致即拒（[service.py:894](../src/deeptutor/review/service.py#L894)），已具备 |
| 提示泄漏 | 两层提示都过 `_hint_leaks` 校验，且揭示有 20 次/会话上限（[capabilities.py:46](../src/deeptutor/review/capabilities.py#L46)） |
| 多用户/租户 | 单租户是声明过的边界（[maintainer-notes.md:77](maintainer-notes.md#L77)），不是缺陷 |
| 测试覆盖率门槛 | 80 个测试文件、1569 用例已实测通过；没有覆盖率配置是工程偏好问题，不是功能缺口 |

## 附录 B · 复核方法

- 代码证据：全部结论来自读源码（`src/` 下 72 个模块、约 2.8 万行；`tests/` 下 80 个测试文件），行号均当次核对。
- 行为证据：PDF-only 知识库生成失败、真实题库 48 包可读、`review_book_figures` 跨机器返回 `None`
  三项为隔离目录下实测，未触碰真实复习库。
- 依赖证据：`pyproject.toml` 的 7 个运行依赖全部核对，无隐藏解析器。
- 未做：本轮未跑全量测试或 wheel 验收；本文是分析文档，不改动运行时行为。
