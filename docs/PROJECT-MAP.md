# 项目地图（渐进式披露）

> **怎么读**：L0 → L1 → L2 → L3 → L4 逐层深入。每层自成一体，停在任何一层都能正常做事；
> 需要细节时再往下，不要一次读完。文中路径均相对仓库根。
>
> 本文只做**导航与现状快照**，不复述 [README.md](../README.md) 的用法、[README.dev.md](../README.dev.md)
> 的维护流程和 [docs/maintainer/](maintainer/) 的设计细节。

---

## L0 · 30 秒

| 问题 | 答案 |
|---|---|
| 这是什么 | 一个可独立安装的**课程复习 MCP 服务器**：Agent 出题/记录，学习者自评，服务端管间隔重复调度与离线导出 |
| 发行身份 | Python 包 `deeptutor-review==1.7.3`（wheel build tag 8），命令 `deeptutor-review-mcp`，20 个 MCP 工具，SQLite schema v9 |
| 依赖边界 | 运行时不依赖 DeepTutor 核心；保留 `deeptutor` 顶层包名只为兼容既有题包 |
| 当前状态 | `main` 已公开，与 origin 同步；比赛演示站已上线并公开访问：https://studyhack-review-studio-5dgujzq4080.qoder.zone；源树测试 1573 通过 / 8 跳过（含 4 个比赛样课测试）；console `--check`、stdio smoke、`accept_all.py` 5/5 全通 |
| 一条命令验证 | `.venv/Scripts/python.exe examples/demo/smoke.py`（离线、不接模型、不碰真实数据） |
| 下一步该干什么 | 比赛侧论坛帖已通过天池复核：https://tianchi.aliyun.com/forum/post/1113089；线上 14 张图全部加载、0 裂图，占位符 0 处，三处叙事新版已确认。Network 同源截图与提交回执已补齐；剩余可选收尾仅为五步计时秒数。工程侧见 L4 的「未完成 / 风险清单」与「建议的下一步」 |

---

## L1 · 5 分钟：闭环、工具分区、目录职责

### 唯一的产品闭环

```text
知识库章节 --review_generate--> 质量门禁 --> 题包入库
                                              |
                        review_specs / review_due  <-- 读
                                              |
                                        review_today（答案隐藏）
                                              |
                        学习者说 会了/费劲/不会 --> review_attempt
                                              |
                                  SRS 调度 + 事件追加 + weakness
                                              |
                                 review_export_link / review_export_tree
```

三条不能破的规则：**评分权归学习者**（服务端从不判分）、**答案默认隐藏**（`review_today` 不下发）、
**事件只追加**（调度状态由事件回放派生）。

### 20 个工具按职责分 6 组

| 组 | 工具 | 何时用 |
|---|---|---|
| 读与练 | `review_specs` `review_due` `review_today` `review_hint` `review_attempt` `review_reveal` `review_session` `review_weakness` | 日常复习主链路 |
| 生成 | `review_generate`（异步 job） | 从 KB 章节造新包，唯一花钱的工具 |
| 质控 | `review_quality` `review_quality_decision` `review_correct` | 来源证据、人工 verify/reject、单题修订 |
| 计划 | `review_plan` `review_session_plan` | 多周学习计划、跨包预算预览 |
| 导出 | `review_export_link`（在线） `review_export_tree`（离线整树） `review_book_figures` | 打印页与分类导出 |
| 集成 | `review_link` `review_artifact_status` `review_metrics` | Mastery 绑定、活书指纹比对、校准指标 |

定义集中在一处：[agent_tools.py:341](../src/deeptutor/review/agent_tools.py#L341) 起，20 个 `BaseTool` 子类；
注册表在 [mcp_server.py:97](../src/deeptutor/review/mcp_server.py#L97)（`TOOL_CLASSES`）——MCP schema 与工具定义同源，不存在第二份手写 schema。

### 目录职责（只记这 9 行）

| 路径 | 职责 |
|---|---|
| `src/deeptutor/review/` | 全部复习逻辑：服务、存储、队列、门禁、导出、MCP 适配 |
| `src/deeptutor/learning/` | 内置间隔重复调度器与模型（不依赖核心） |
| `src/deeptutor/services/` | 独立路径解析 + OpenAI 兼容 LLM 客户端 |
| `src/deeptutor/agents/question/` | 本地知识库章节读取与生成协调 |
| `src/deeptutor/api/` | 可选最小 FastAPI 应用（无认证，仅回环） |
| `tests/` | 80 个测试文件；`conftest.py` 强制前置 `src` |
| `scripts/` | 安装守卫、验收、审计、配图索引等维护入口；`build_demo_site.py` / `verify_demo_site.py` 是比赛演示站入口 |
| `site/` | 比赛演示站的构建产物（gitignore，不入库；由 `scripts/build_demo_site.py` 生成） |
| `docs/` | 本文件所在层：协议、部署、测试约束、比赛材料（`competition/`）、本文 |

---

## L2 · 30 分钟：五层架构与关键文件指针

```text
入口层   mcp_server.py(stdio/HTTP)  api/main.py(FastAPI)  mcp_resources.py(2 个资源)
   |                |                        |
工具层   agent_tools.py(20 tools)  capabilities.py(能力开关)
   |                |
服务层   service.py(ReviewService)  queue.py  plan_service.py  jobs.py
   |                |                          |
领域层   adapter.py → learning/scheduler.py   qa.py  export.py  generate.py
   |                                            |
数据层   storage.py(SQLite v9)  models.py(ReviewSpec + content_hash)
```

| 你想改的东西 | 打开这里 |
|---|---|
| 新增/修改工具参数 | [agent_tools.py](../src/deeptutor/review/agent_tools.py)（改完跑 `scripts/update_spec_schema.py` 仅当 `ReviewSpec` 变了） |
| 今日队列选什么题 | [queue.py:198 `build_today`](../src/deeptutor/review/queue.py#L198)；硬上限 `MAX_ITEMS=12`、恢复模式 `RECOVERY_LIMIT=8`（[queue.py:29](../src/deeptutor/review/queue.py#L29)） |
| 复习间隔算法 | [learning/scheduler.py:147 `SpacedRepetitionScheduler`](../src/deeptutor/learning/scheduler.py#L147)；三档映射在 [adapter.py:85 `apply_rating`](../src/deeptutor/review/adapter.py#L85) |
| 状态怎么读 | [core_state.py:228 `states_for_spec`](../src/deeptutor/review/core_state.py#L228)（核心优先、回退本地回放） |
| 弱项排序 | [queue.py:81 `weakness_score`](../src/deeptutor/review/queue.py#L81) |
| 入库门禁 | [qa.py:593 `run_gates`](../src/deeptutor/review/qa.py#L593) |
| 单页导出 | [export.py:699 `build_html`](../src/deeptutor/review/export.py#L699) + 模板 [templates/review.html](../src/deeptutor/review/templates/review.html) |
| 整树导出 | [export_tree.py:316 `export_tree`](../src/deeptutor/review/export_tree.py#L316) |
| 章节识别（第N章/讲/chN/实验N） | [generate.py:461 `infer_chapters`](../src/deeptutor/review/generate.py#L461) |
| 异步生成 job | [jobs.py:296 `start_generation_job`](../src/deeptutor/review/jobs.py#L296) |
| 数据库表与迁移 | [storage.py:33 `SCHEMA_VERSION=9`](../src/deeptutor/review/storage.py#L33) |
| 能力开关（只读/禁生成/导出根） | [capabilities.py:61 `current`](../src/deeptutor/review/capabilities.py#L61)，CLI 参数在 [mcp_server.py:717 `main`](../src/deeptutor/review/mcp_server.py#L717) |

### 一次 `review_today` 的调用链（照着这条线读代码最快）

`ReviewTodayTool.run` → `ReviewService.today`（[service.py:518](../src/deeptutor/review/service.py#L518)，开/复用 session）
→ `states_for_spec`（核心或本地回放） → `queue.build_today`（选 due/new/repeat、限 12、算 weakness）
→ 返回白名单字段（**不含 answer/explanation/study_table**）。

---

## L3 · 深读：不变量、数据、门禁、降级

### 7 条不变量（违反即回归）

1. 工具名 / JSON Schema / 结构化输出同源，不出现第二份 schema。
2. `review_events` 追加写；`review_state` 只是带 CAS 的物化视图，读路径仍回放。
3. 任何评分都来自学习者原话：`again→0.0`、`hard→0.55`、`good→1.0`。
4. 导出是 `(spec, state, now, options)` 的纯函数；`default-src 'none'`，无外部资源，图内联 SVG。
5. 生成的 HTML 是构建产物，只改生成器/模板/源数据。
6. `content_hash` 只覆盖内容，不覆盖 `quality` 派生报告；空字段剔除。
7. MCP 1.30（lowlevel 装饰器 + camelCase + `McpError`）与 2.3（`add_request_handler` + snake_case + `MCPError`）两条分支必须同时通过。

### 数据库全景（v9）

| 表组 | 表 | 要点 |
|---|---|---|
| 题包 | `review_specs` `review_artifacts` `review_anchors` `review_revisions` | 指纹、章节锚点、修订 |
| 学习 | `review_events` `review_state` `review_sessions` `review_views` | 事件不可 UPDATE/DELETE（触发器）；每概念上限 10000 |
| 提示与揭示 | `review_hint_events` `review_reveals` | 提示账本、揭示审计（默认每会话 20 次） |
| 质控 | `review_quality` `review_quality_decisions` | 自动评估 + 追加式人工决定 |
| 计划 | `review_plans` `review_daily_tasks` `review_notes` | 日历/看板是派生面 |
| 集成 | `review_links` `review_projection_queue` | Mastery 绑定与重试队列 |

迁移只能向前：旧包打开新库直接报 `schema N is newer than this package`。

### 质量状态机

`legacy`（v6 前旧包，可排期带警告）→ 自动评估 → `draft`（证据不足，默认不排期）
或 `verified`（可排期/导出）；人工 `reject` 立即停排期与导出；`reset` 回到自动评估。
人工闸门只追加记录，不改题包内容、`content_hash` 和学习事件。

### 可选集成一律降级，不报错

| 能力 | 缺失时行为 |
|---|---|
| Mastery 投影 | `mastery_projection.status = skipped/invalid_linkage/failed`，**作答仍成功**，状态回退 `state_source="review"` |
| 日历 / 看板 / Co-Writer | 计划本地保留，镜像返回不可用 |
| 网页导出链接 | 仍返回相对 `url`；改用 `review_export_tree` 或 `review://spec/{id}/export` |
| TikZ 渲染 | 缺 `xelatex`/`pdftocairo` 时显示可见占位并写入 `quality.warnings` |
| 活书插图 | 无 `book-figures.json` 时该块不出现，其余照常 |

资源上限：请求体 2 MB、`ReviewSpec` 1.5 MB、导出 8 MB、单图 600,000 字节——单用户安全阀，不是多租户配额。

---

## L4 · 当前进度与风险（截至 2026-11-28 实测）

### 实测结果（本次会话实跑，非引用旧结论）

| 项目 | 结果 |
|---|---|
| `pytest --ignore=tests/test_installed_source.py` | **1573 passed, 8 skipped**（含 4 个比赛样课测试），97.6 秒 |
| `deeptutor-review-mcp --check` | 20 tools、module gate ok、skill 存在、ready |
| `examples/demo/smoke.py` | stdio 链路 OK：3 题队列、hint→hard→reveal、两资源可读 |
| `scripts/accept_all.py` | **5/5 PASS**（phase05 / async generation / agent bridge / golden check / golden export） |
| `scripts/verify_demo_site.py` | `static: OK (3 packs, 6 today items)` |
| 工具链探测 | `xelatex` `pdftocairo` `pdftotext` `pdftohtml` 本机都在，TikZ 与门禁可实跑 |
| 仓库状态 | `main` 公开可见，与 origin 同步，工作树干净；无 release tag |

8 个 skip 全部是**可选集成或环境条件**，不是缺陷：
Mastery 投影（2）、Calendar（1）、任务板（1）、Co-Writer（1）、发布 tag 守卫（1，开发仓专用）、
真实题库提示（1，需 `DEEPTUTOR_REAL_SPEC_IDS`）、实验目录（1，仅开发 checkout）。

### 比赛演示（2026-11-28 已交付）

| 项 | 值 |
|---|---|
| 公网地址 | https://studyhack-review-studio-5dgujzq4080.qoder.zone |
| 托管 | Qoder Sites；`projectRoot` = 仓库根，`webDirectory` = `site`，`spa` = false |
| 访问策略 | `public`（发布时为 `private`，随后单独放开） |
| 构建入口 | `scripts/build_demo_site.py` → `site/`（已 gitignore，不入库） |
| 已验证 | 未登录隔离上下文 200；`#/`、`#/today`、`#/engineering`、`#/about` 可切换；三个题包页 200 且公式渲染；390×844 无横向溢出；控制台无 JS 报错；真机蜂窝 5G 可打开（作者实测）；Network 禁用缓存刷新后仅 2 条同源 200 请求（截图 09）；7 张主流程截图（01–07）与 Qoder 会话/部署证据已接入论坛帖；天池终稿已生成，10 张图上传图床、12 处引用预览通过；提交回执已保存 |
| 未验证 | 五步计时具体秒数（作者实测 ≤3 分钟通过，未记录数值） |

演示站的定位是**静态切片**：队列与三档日期由真实 `ReviewService` 在构建期算好，
评分只写 `localStorage`，不回传调度器。这条边界在
[docs/competition/demo-contract.md](competition/demo-contract.md) 和论坛帖里都写明。

### 未完成 / 风险清单

| 级别 | 事项 | 说明 |
|---|---|---|
| 已解决（比赛） | 证据位 | 7 张截图（01–07）与 Qoder 会话/部署证据已接入论坛帖；01/02/07 为真机蜂窝，03–06 为 390×844 模拟器视口 |
| 已解决（比赛） | 天池终稿与图片 | `forum-post-tianchi-final.md` 可直接粘贴；10 张图已上传天池图床，12 处引用在编辑器预览中全部加载 |
| 已解决（比赛） | Network 同源证据 | `screenshots/09-network.png` 已保存；禁用缓存刷新后仅文档与 `assets/tex-svg.js` 两条同源 200 请求，无第三方资源 |
| 已解决（比赛） | 提交回执 | `screenshots/tianchi-post-receipt.png` 已保存；页面显示发布时间 2026-11-28 23:05:58 |
| 低（比赛） | 五步计时秒数未记录 | 作者实测 ≤3 分钟通过，但验收表 D2/§7 的秒数空着；补一个数值即可 |
| 中 | **未做全新 wheel 环境验收** | 现有 `.venv` 是**普通 wheel 安装**（`direct_url.json` 指向 `dist/*.whl`），三份关键文件与 `src` 哈希一致；但 `README.dev.md` 要求的 `.wheel-venv` 全量流程尚未跑，属“待复核”而非“已通过” |
| 低 | 无 release tag | `__version__.py` 注释约定 `v1.7.3` tag，尚未打 |
| 低 | 文档陈旧引用 | `scripts/accept_agent_bridge.py:10`、`tests/test_agent_tools.py:6` 指向 `docs/maintainer-notes.md §5`，该文档已无编号章节 |
| 低 | 已知功能缺口（文档自陈） | Mermaid 未实现；未做跨浏览器真机验证（[content-features.md:11](maintainer/content-features.md#L11)） |
| 信息 | 单租户 | 一个实例服务一个学习者；多用户接入前需 per-spec 所有权与配额 |
| 信息 | 计划排到“章” | 不排到知识点 |

功能性缺口（PDF/PPT 入库、离线评分回传、`plan` 不可写等 32 条）不在本文件重复，
见 [GAP-ANALYSIS.md](GAP-ANALYSIS.md)。

### 建议的下一步（按性价比排序）

1. 比赛收口：论坛帖已通过复核，Network 截图与提交回执已补齐；如需进一步闭环，记录五步计时秒数（D2/§7），按
   [competition/acceptance.md](competition/acceptance.md) 逐项打勾。
2. 建 `.wheel-venv` 跑一遍完整交付验收（`pip check` → `--check` → smoke → 全量 suite），把上面第一条中风险变成“已通过”。
3. 修掉两处 `§5` 陈旧引用（纯文档，一分钟）。
4. 打 `v1.7.3` tag（与 `__version__.py` 约定对齐）。
5. 若要用活书能力，先确认部署侧 `books.json` / `book-sections.json` / `book-figures.json` 三份输入在位。

---

## 附录 A · 命令速查

```bash
# 源树回归
.venv/Scripts/python.exe -m pytest -q --ignore=tests/test_installed_source.py
# 安装自检 / stdio 冒烟 / 全量验收
.venv/Scripts/python.exe -m deeptutor.review.mcp_server --check
.venv/Scripts/python.exe examples/demo/smoke.py
.venv/Scripts/python.exe scripts/accept_all.py
# 文档同步（改 SKILL.md 后必跑）
.venv/Scripts/python.exe scripts/sync_skill_doc.py --check
# 比赛演示站：构建 → 静态自检
.venv/Scripts/python.exe scripts/build_demo_site.py --now 2026-11-27T21:00:00+08:00
.venv/Scripts/python.exe scripts/verify_demo_site.py
# 构建 wheel
.venv/Scripts/python.exe -m pip wheel . --no-deps -w dist
```

演示数据只写 `DEEPTUTOR_REVIEW_HOME` 指向的隔离目录；真实复习库默认在
`~/.deeptutor-review/workspace/review`（本机当前不存在，说明未污染）。

## 附录 B · 文档索引（按问题选文档）

| 你的问题 | 读这份 |
|---|---|
| 怎么装、怎么接 Agent、20 个工具各干什么 | [README.md](../README.md) |
| 我要改代码，先看目录与开发流程 | [README.dev.md](../README.dev.md) |
| Agent 的调用协议、话术规则、硬性禁令 | [docs/skill/SKILL.md](skill/SKILL.md)（与包内副本逐字一致） |
| 架构不变量、打包检查、已知限制 | [docs/maintainer-notes.md](maintainer-notes.md) |
| 端点、鉴权、能力开关、数据位置、资源上限 | [docs/maintainer/mcp-deployment.md](maintainer/mcp-deployment.md) |
| 测试隔离、MCP 双版本矩阵、wheel 验收 | [docs/maintainer/testing.md](maintainer/testing.md) |
| 图/滑块/对照表/符号表/多子图等渲染特性 | [docs/maintainer/content-features.md](maintainer/content-features.md) |
| Mastery 投影、状态来源、Book 导入、弱项公式 | [docs/maintainer/core-state.md](maintainer/core-state.md) |
| 活书 SVG 插图怎么做 | [skills/interactive-study-book-svg/SKILL.md](../skills/interactive-study-book-svg/SKILL.md) |
| 比赛怎么验收、截图清单、失败预案 | [docs/competition/acceptance.md](competition/acceptance.md) |
| 论坛帖正文（可提交版） | [docs/competition/forum-post.md](competition/forum-post.md) |
| 天池可直接粘贴版（图片已上传图床） | [docs/competition/forum-post-tianchi-final.md](competition/forum-post-tianchi-final.md) |
| 演示站该有的样子与边界 | [docs/competition/demo-contract.md](competition/demo-contract.md) |
| 怎么发布到 Qoder Sites、发布参数与实测结果 | [docs/competition/qoder-runbook.md](competition/qoder-runbook.md) |
| 还缺什么能力、先补哪个 | [docs/GAP-ANALYSIS.md](GAP-ANALYSIS.md) |
| 数据格式 | [spec_schema.json](../spec_schema.json) |
