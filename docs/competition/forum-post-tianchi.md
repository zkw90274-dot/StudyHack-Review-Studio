# StudyHack Review Studio：Agent 出题，你自评，一张纸也能复习

> 2026 Qoder 高校创造力大赛 · StudyHack 学习科研赛道
> 作者：一名电子信息方向的本科生（独立开发）
> 仓库：https://github.com/zkw90274-dot/StudyHack-Review-Studio
> 公网演示：https://studyhack-review-studio-5dgujzq4080.qoder.zone

## 1. 自我介绍

我是一名电子信息方向的本科生。这个项目不是从“再做一个刷题 App”开始的，而是从我自己的复习数据开始的：48 个题包、270 道题，真正留下的自评只有 16 次。题并不缺，缺的是一条我愿意反复走的复习路径。

我负责需求、样课、验收，以及在 Qoder CN 里做演示站的整合与部署；引擎抽离、测试和演示构建脚本在 Claude Code 中完成。这个分工在 5.3 节写清楚，不把两边的工作混在一起。

## 2. 作品是什么

> **一句话**：Agent 出题，你自评，引擎管调度；同一份题包既能被 MCP 调用，也能打印/离线打开。

**项目用途**：把课程材料变成可自评、可调度、可导出的间隔复习包。学习者在 Claude Desktop、Cursor、DSH 等 MCP 客户端里说“今天复习什么”，Agent 调 `review_today` 取回答案隐藏的队列，逐题提问；学习者说“不会 / 费劲 / 会了”，Agent 调 `review_attempt` 记录，服务端用内置的间隔重复调度（SRS）算下次复习时间。同一份题包还能导出成单文件 HTML，打印或离线打开。

它只做四件事：

- **出题**：从知识库章节生成题包，入库前过质量门禁。
- **复习**：按间隔重复给今日队列，答案和解析不提前下发。
- **记录**：只记录学习者自己的三档自评：`again` / `hard` / `good`。
- **看结果**：弱项、下次复习预测，以及可打印/离线打开的导出页。

技术上，它是一个独立 MCP 服务器：20 个工具，stdio / Streamable HTTP，SQLite schema v9，运行时不依赖 DeepTutor 核心。它脱胎于 DeepTutor 的复习模块，现已抽离为独立发行；保留 `deeptutor` 顶层命名空间只为兼容既有题包，不是运行时依赖。

它**不是**：

- 不是自动判分器。服务端从不根据回答内容判分，评分权归学习者。
- 不是多租户 SaaS。单租户、单机，状态都在一个本机目录。
- 不是内容平台。不提供题库下载，真实课程材料不随项目发布。

## 3. 为什么做

先看一组我自己的数字：**48 个题包、270 道题，只有 16 次自评**。不是题不好，是复习死在了入口。

三个具体的断点：

1. **入口在另一个应用里。** 复习要打开独立网页/App，找到题包，开始，答题，自评；而我的学习已经发生在 Agent 对话里。每次切换都是一次放弃的机会。
2. **材料进不来。** 独立仓只吃 `.md` / `.markdown` / `.txt`；真实知识库里模电 21 个 PDF、高频 33 个 PDF 的章节，列得出来，点进去生成必然失败（`chapter has no text/markdown sources`）。新题包造不出来，旧题包越刷越旧。
3. **练完回不去。** 打印/离线练习的评分留在纸上，调度器看不到；下次仍然按旧状态排期。离线是好事，但离线成了数据孤岛。这是缺口分析里明确记录的 P0，不假装已经解决。

所以方向不是“再加一个刷题界面”，而是把复习拆成两个可组合的东西：

- **Agent-native**：复习入口就是对话。Agent 负责提问、记录、解释结果；学习者只负责自评。
- **Offline-first**：题包是一个可带走的单文件 HTML。没网、没账号、没后端也能练；评分回传仍是已知缺口，演示站不把它说成已解决。

这两个方向合起来，才是“同一份题包既能被 MCP 调用，也能打印/离线打开”。演示站是这条产品逻辑的静态切片，不是另一套实现。

## 4. 五步使用

公网演示：https://studyhack-review-studio-5dgujzq4080.qoder.zone 。不需要登录、安装或 API key。

| 步 | 操作 | 预期看到 | 目标用时 |
|---|---|---|---|
| 1 | 打开公网 URL | 今天 6 题 / 3 个题包 / 约 8 分钟 | 10 秒 |
| 2 | 点“开始今天的复习” | 第 1 题，答案和解析默认隐藏 | 15 秒 |
| 3 | 点“显示答案”，自评 不会 / 费劲 / 会了 | 解析展开；显示该档的下次复习日期（如“3 天后”，日期以页面为准） | 40 秒 |
| 4 | 做完剩余 5 题 | 完成页：good / hard / again 计数 + 最弱概念 | 90 秒 |
| 5 | 点题包链接，打开单文件 HTML，浏览器打印 | 可打印/离线保存的题包页 | 25 秒 |

连续点击、不逐题细读，五步约 3 分钟；引擎按真实学习节奏估计约 8 分钟。

演示的边界：这是**静态快照**。评分只写浏览器 `localStorage`（键 `studyhack-demo:v1:<item.id>`），刷新恢复，但不会回传真实调度器；“下次复习日期”是构建时用真实调度器预计算的，不是前端自己算的。真实课程材料和 48 包题库不在演示站里。

## 5. 技术与 Qoder 开发过程

### 5.1 架构：一个窄闭环，三条不变量

```text
MCP 客户端（Claude Desktop / Cursor / DSH）
        |
        | stdio / Streamable HTTP
        v
20 个 MCP 工具（读与练 8 / 生成 1 / 质控 3 / 计划 2 / 导出 3 / 集成 3）
        |
        v
ReviewService
  ├─ queue / scheduler：间隔重复，事件回放派生状态
  ├─ quality gates：来源证据、verify/reject、单题修订
  ├─ export：单文件 HTML / 整树导出 / 活书插图
  └─ storage：SQLite schema v9（review.sqlite3）
```

三条不能破的规则：

- **评分权归学习者**：`review_attempt` 只接受 `again` / `hard` / `good`，服务端不判分。
- **答案默认隐藏**：`review_today` 不下发答案和解析，避免 Agent 提前泄题。
- **事件只追加**：调度状态由事件回放派生，历史不被改写。

题包不是生成完就入库：`review_quality` 给来源匹配与 QA 证据，`review_quality_decision` 是人工闸门（`legacy` / `draft` / `verified` / `rejected`），`review_correct` 保留单题修订历史。导出器会拒绝 QA 未过的题包，也会拒绝包含外部 URL 的页面。所以“离线导出”不是一句口号，是导出路径上的硬检查。

工程底盘：Python 3.11+，MCP SDK 兼容 1.30 与 2.3，发行包 `deeptutor-review==1.7.3`（wheel build tag 8），命令 `deeptutor-review-mcp` 与别名 `studyhack-review-mcp`。源树测试 **1573 passed / 8 skipped**（约 1 分 5 秒）；`--check`、stdio smoke、`accept_all.py` 5/5 全通。内容审计覆盖 **48 specs / 270 items**。

### 5.2 演示站怎么生成

```text
scripts/build_demo_site.py
  -> demo-home/                 隔离的 review home
  -> 自编样课「抽样与重建」      3 个题包 / 18 道题
  -> ReviewService.today()      每包 2 题，共 6 题
  -> ReviewService.export()     真实单文件题包页
  -> 同一调度器预计算           again / hard / good 的下次日期
  -> site/                      index.html + data/demo.json + packs/*.html + manifest.json
```

关键设计：**构建脚本是 builder，不是第二套实现**。它不把 SRS 用 JavaScript 重写一遍，而是让真实的 `ReviewService` 生成队列和导出页，再用同一个调度器把三档自评的下次日期预计算好。静态站只负责展示，不负责调度。演示站按静态托管部署，运行时没有 Python 后端，所以队列和下次日期在构建期算好。

产物是纯静态的：没有 Python 后端、没有 API key、没有 DeepTutor runtime；`site/manifest.json` 记录引擎版本、工具数、测试与 `--check` 快照。构建可复现：`--now` 固定时间，`--site` 指定输出，`--home` 保持隔离。

### 5.3 Qoder 开发过程（诚实分工）

| 阶段 | 谁/什么 | 具体工作 | 证据 |
|---|---|---|---|
| 引擎抽离与测试 | Claude Code（作者驱动） | 从 DeepTutor 复习模块抽离独立发行；20 工具、SQLite v9、SRS、质量门禁、离线导出；1573 passed / 8 skipped | 仓库 `src/`、`tests/`、`docs/PROJECT-MAP.md` |
| 演示构建脚本 | Claude Code（作者驱动） | `scripts/build_demo_site.py`：用真实引擎生成静态站 | 脚本、`site/manifest.json` |
| 演示站整合与部署 | 作者在 Qoder CN | 打开仓库，按 `docs/competition/demo-contract.md` 整合 `site/`；处理静态托管与移动端问题；部署到 Qoder Sites | ![Qoder 会话截图 1（演示站整合，2026-11-27）](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/qoder-session-1-integration.png) |
| 手机验收与修复 | 作者 | 390×844、真机蜂窝网络、打印预览；修复演示模板布局与打印样式（commit `ce87487`） | ![07 手机视口（真机蜂窝）](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/07-mobile.jpg) |
| 论坛帖与验收 | 作者 | 本文、`acceptance.md`、提交材料 | 本文 |

Qoder 侧的工作流：

1. 在 Qoder CN 中打开仓库，先读 `docs/competition/demo-contract.md`，再运行 `python scripts/build_demo_site.py`，检查 `site/` 的四个路由：`#/`、`#/today`、`#/engineering`、`#/about`。
2. 把 `site/` 发布到 Qoder Sites（站点根 = 仓库根，`webDirectory = site`），得到公网地址 https://studyhack-review-studio-5dgujzq4080.qoder.zone ，访问策略改为公开。已核对：未登录隔离上下文可打开、`#/today` 与 `#/engineering` 正常、三个题包页 200、390 宽无横向溢出、控制台无 JS 报错；真机蜂窝网络由作者本人实测。
3. 在 Qoder 会话里处理移动端布局（390 宽首屏收紧）、完成页信息、打印样式（自评按钮隐藏、下次复习行保留、无横向溢出）与 MathJax 按需加载，对应改动 `scripts/templates/demo_index.html`（commit `ce87487`）。
4. 用真机走完五步，按 `docs/competition/acceptance.md` 记录结果；修复后重新部署。

为什么没有说“Qoder 写了整个项目”：引擎抽离、测试和构建脚本是先完成的工程基础，放在 Claude Code 里做；Qoder 负责把它变成可部署、可验收的演示站并上线。把两边混在一起说“Qoder 写了全部”，既不真实，也掩盖了真正需要说明的工程分工。

### 5.4 已知限制（不藏着）

- **单租户、单机**：没有登录、多用户、云同步；状态在一个本机目录。
- **演示站是静态快照**：3 个题包 / 18 道题，今日队列 6 题；评分只写 `localStorage`，不回传调度。静态页的答案在 `data/demo.json` 里、由前端隐藏；MCP 服务端的 `review_today` 才是真正不下发答案。两者边界不同，不混为一谈。
- **生成需要模型**：`review_generate` 需要 OpenAI 兼容模型和 `.md` / `.markdown` / `.txt` 知识库；演示站不生成，只展示已生成的题包。
- **PDF/PPT 入库未解决**：真实知识库里模电 21 个 PDF、高频 33 个 PDF 仍卡在入口；这是缺口分析里的 P0，不在这次演示的范围内。
- **真实题库不发布**：48 包 / 270 题留在本机，演示用自编样课「抽样与重建」。
- **包名未改**：仍是 `deeptutor-review` 和 `deeptutor` 顶层命名空间，只为兼容既有题包；新增 `studyhack-review-mcp` 命令别名，不做包改名。
- **不做自动判分**：评分是学习者的自评，不是模型判分。

## 6. 链接与证据

| 项 | 值 | 状态 |
|---|---|---|
| 公网演示 | https://studyhack-review-studio-5dgujzq4080.qoder.zone | 已发布（公开访问） |
| 代码仓库 | https://github.com/zkw90274-dot/StudyHack-Review-Studio | 已公开（匿名可访问） |
| 引擎 | `deeptutor-review==1.7.3`（wheel build tag 8） | 已验 |
| MCP 工具 | 20 | 已验 |
| SQLite schema | v9 | 已验 |
| 测试 | 1573 passed / 8 skipped（约 1 分 5 秒） | 已验 |
| 内容审计 | 48 specs / 270 items | 已验 |

`--check` 输出（本机实测，路径已脱敏）：

```text
core deeptutor    : 1.7.3 (standalone)
deeptutor-review  : 1.7.3
module gate       : ok
review home       : <本机 review 目录>
mcp tools         : 20
review skill      : <安装目录>/deeptutor/review/skill/SKILL.md (exists=True)
capabilities      : read_only=False attempts=True plan=True generate=True export_write=True
ready: standalone review runtime is enabled
```

截图清单：

| 编号 | 内容 | 证据 |
|---|---|---|
| 01 | 落地页：今天 6 题 / 3 个题包 / 约 8 分钟 | ![01 落地页（真机蜂窝）](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/01-landing.jpg) |
| 02 | 首题：答案与解析隐藏 | ![02 首题答案隐藏](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/02-question-hidden.jpg) |
| 03 | 揭示答案 + 三档自评 + 下次复习日期 | ![03 揭示与自评（390×844 模拟器视口）](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/03-reveal-rating.png) |
| 04 | 完成页：三档计数 + 弱项概念 | ![04 完成页（390×844 模拟器视口）](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/04-completion.png) |
| 05 | 单文件题包页 + 打印预览 | ![05 题包打印预览](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/05-pack-print.png) |
| 06 | 工程证据页：版本 / 20 工具 / 测试 / `--check` | ![06 工程页（390×844 模拟器视口）](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/06-engineering.png) |
| 07 | 390×844 手机视口，无横向滚动 | ![07 手机视口（真机蜂窝）](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/07-mobile.jpg) |

Qoder 证据：

- Qoder 会话截图 1（演示站整合，2026-11-27）：![会话截图 1](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/qoder-session-1-integration.png)
- Qoder 会话截图 2（今日页 / 完成页 / 打印样式验收，2026-11-27）：![会话截图 2](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/qoder-session-2-today.png) ![会话截图 3](https://raw.githubusercontent.com/zkw90274-dot/StudyHack-Review-Studio/main/docs/competition/screenshots/qoder-session-3-verify.png)
- Qoder Sites 部署记录：actionId `d7e42619-9afa-4ce3-abc6-407348a0e7e2`、siteId `01a2215a-a080-79a3-92dc-e546e81e4235`、`webDirectory=site`、公开访问
- 修复 diff/commit：`ce87487`（演示模板重构——落地页 / 今日页 / 完成页布局与打印样式，MathJax 按需加载）

如果只能记住一件事：**复习的瓶颈不在算法，在入口。** 把入口放进 Agent，把出口做成一张能打印的纸。