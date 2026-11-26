# 核心状态与掌握投影

> 本页是 deeptutor-review 维护者文档的拆分页。返回：[维护者索引](../../README.dev.md)
> 文中以 `docs/...`、`src/...` 开头的路径均相对仓库根目录。
>
> 本页描述可选 DeepTutor Mastery 适配。独立项目未安装对应模块时，本地复习、
> 调度、弱项分析和离线导出继续使用 Review 自身的事件回放，不要求核心库。

## Mastery 投影（Phase 1 W1）

`ReviewSpec` 可选带 `mastery_path_id`，`Concept` 可选带 `knowledge_point_id`。链路必须
显式配置：有 kp 必须有 path，有 path 至少有一个 kp，同一 spec 内 kp 不重复。
投影把评分写成核心 `AssessmentRecord`，再调用
`deeptutor.learning.assessment.record_assessment`；Review 不直接写掌握库。

| 字段 | 映射 |
|---|---|
| `assessment_type` | `review` |
| `origin_type` / `origin_ref` | `external_import` / spec id |
| `source` | 有 `book_id` → `book`，否则 `import` |
| `result` | `again=incorrect`、`hard=correct`、`good=correct`（`hard` 靠 quality 0.55 区分） |
| `quality` | `0.0 / 0.55 / 1.0` |
| `attempt_id` | `review:{event_id}`（重试幂等） |

attempt 响应的 `mastery_projection.status`：

- `applied`：证据已写入（含重试补齐）；
- `duplicate`：核心已有同一 attempt 的证据；
- `invalid_linkage`：path / knowledge point 不存在或不属于该路径；
- `failed`：投影异常（核心写不被 `wait_for` 取消，避免半提交）；**Review 作答仍成功**；
- `skipped`：未配置 mastery 链路。

`due_date_consistent` 比较 Review 的 `next_due_ts` 与核心
`repetition_states[kp].next_review_at`；retention 不一致时附
`retention_mismatch` 诊断，但不丢弃证据。

## 状态来源（Phase 1 W1b）

- **linked concept**：`ReviewSpec.mastery_path_id` + `Concept.knowledge_point_id`
  都存在且核心 path/kp 可读时，Today / attempt / complete / export 读核心
  `repetition_states`；响应 `state_source="core"`。
- **未链路 concept**：继续 replay `review_events`，`state_source="review"`。
- **核心不可用**：回退本地 replay，`state_source="review"`；`mastery_projection`
  仍给出 `invalid_linkage` / `failed`，不静默。
- 核心已知但未到期的 concept 不再因为“Review 本地没有事件”被当成新内容；
  已到期的 Core 状态会直接进入 Today。
- `scheduled_interval_days` 在 `state_source="core"` 时按核心 `next_due_ts` 重算，
  `predicted_retrievability` 用核心作答前的值；事件原始值保留为 `event_*` 字段。
- 回退原因通过 `state_reason`（Today）或 `state_source_reason`（attempt）暴露：
  `no_linkage`、`core_unavailable`、`core_state_missing_local_history`。
- 多 path 部署可设置 `DEEPTUTOR_REVIEW_ALLOWED_MASTERY_PATHS`（逗号分隔）限制
  spec 可链接的 mastery path；未设置时为本机单用户信任模型。

## Book 导入（Phase 1 W3，部分）

- `POST /api/review/imports/book`：读取 `deeptutor.book.storage.BookStorage` 的
  Book/Page/Block，把 text/quiz/flashcard 转成 ReviewSpec；保留已有的
  `review_item_id` / `knowledge_point_id`，没有则生成稳定 id。
- `POST /api/review/{spec_id}/book-attempt`：Book 只需传 `is_correct`，映射为
  `good/again` 后走同一 Review 事件/投影链路。
- 核心 `quiz_attempt` 已有 mastery 投影，但仅对**携带链路字段的单选题**生效；
  独立项目不捆绑 `QuizGenerator` / `FlashCardsGenerator`。外部核心集成时应先
  核对其是否输出 `review_item_id` / `knowledge_point_id`。

## 薄弱概念（Phase 1 W5 切片）

- linked concept 通过 `core_state._core_tasks()` 读取核心 `ReviewTask`；
  1.7.2 用 `scheduler_for_progress()`，1.7.0 回退默认调度器。
- `weakness = 0.55*(1-predicted_retrievability) + 0.25*lapse_rate + 0.20*overdue_ratio`，
  clamp 到 `[0,1]`，保留 3 位小数。
- `GET /today` 每项带 `weakness`，顶层 `weak_concepts`（最多 5 条）；
  `GET /{spec_id}/weakness?limit=5` 只读，不创建 session、不写 `review_views`。
- 核心 task 的 `priority` / `forgetting_risk` / `reason` 作为 `core_*` 字段附带，
  不替代公式。
- `build_session_plan()` 复用 `build_today(record_views=False)`：
  `mixed` 保持 12 项 / 70:30 / 积压降级；`review` / `new` / `weak` 做池过滤；
  `limit` / `minutes` 只能缩小。`GET /{spec_id}/session` 只读，不创建 session。
- 自测纠正：答错或 `again` 时 `attempt` 返回 `correction`（2–3 个关键点选项，
  由答案/其他题答案/概念名确定性派生）；同会话重测 `good → hard`，`again`
  保持 `again`；repeat 行带 `retry_gap`。导出 HTML 在答错/`again` 时显示
  关键点选择与反馈，打印时隐藏。
- 中断恢复：`review_events` 最后作答 ≥3 天时，Today / SessionPlan 自动切到
  恢复模式：预算 8、只取到期池、按 weakness 降序、不选新内容；响应带
  `recovery.active/days_since_last_review/limit`，不输出积压数量或 streak。
- 阅读态：导出页顶部 `自测 / 速览 / 精读` 开关；速览隐藏选项/评分并显示答案，
  精读额外显示 self-explain。`viewed` 与 `self_explain` 只写本机 localStorage，
  不写 review_events，也不自动记“会”。
- 工具链探测：`render_tools.py` 缓存 `xelatex` / `pdftocairo` / `pdftotext`
  能力对象；缺失/损坏返回原因并降级；Xpdf 版 `pdftotext -v` 的退出码 99 单独兼容。
- TikZ：`FigureSpec.kind="tikz"` + `tikz` 源经 xelatex→pdftocairo 渲染；
  `tikz.py` 拒绝危险 TeX、清洗 SVG 脚本/事件/外链、失败返回可见占位；
  `layout_gate.py` 提供 `pdftotext -bbox` 越界/重叠检测，已接入渲染并进入导出warnings。
