# StudyHack Review Studio

> 把课程材料变成**可自评、可调度、可导出**的间隔复习包。
> 独立 MCP 服务器：Agent 负责出题和记录，评分始终由学习者自己给出。
>
> Python 发行包名为 `deeptutor-review`（独立发行，历史命名）；命令为
> `deeptutor-review-mcp`，并提供等价别名 `studyhack-review-mcp`。

[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-stdio%20%7C%20Streamable%20HTTP-6f42c1)](https://modelcontextprotocol.io/)

**20 个工具 · stdio / Streamable HTTP · 无 DeepTutor 核心依赖 · 单租户 · 答案默认隐藏**

---

## StudyHack Review Studio · 2026 Qoder 高校创造力大赛

> 赛道：StudyHack 学习科研 · 决赛：2026-12-15

**一句话**：Agent 出题，你自评，引擎管调度；同一份题包既能被 MCP 调用，也能打印/离线打开。

- **公网演示**：https://studyhack-review-studio-5dgujzq4080.qoder.zone
- **五步演示（≤3 分钟）**：打开看今日 6 题 → 开始（答案隐藏）→ 揭示并自评 → 看完成页与弱项 → 打印单文件题包
- **天池论坛帖**：https://tianchi.aliyun.com/forum/post/1113089
- **论坛稿源稿**：[docs/competition/forum-post.md](docs/competition/forum-post.md)
- **验收清单**：[docs/competition/acceptance.md](docs/competition/acceptance.md)

---

## 它是什么

StudyHack Review Studio 是一个可独立安装的课程复习 MCP 服务器，可以被
Claude Desktop、Cursor、DSH 等 MCP 客户端直接调用。调度、工具协议、SQLite
存储、质量门禁和离线导出都在本项目内，不要求安装 DeepTutor 核心或 Mastery。

它围绕一个很窄的闭环工作：

```text
+--------------------+      +--------------------+      +--------------------+
| 课程知识库章节     | ---> | review_generate    | ---> | 质量门禁           |
+--------------------+      +--------------------+      +--------------------+
                                                                   |
                                                                   v
+--------------------+      +--------------------+      +--------------------+
| 弱项 / 导出        | <--- | 自评 + SRS 调度    | <--- | review_today       |
| weakness / export  |      | again/hard/good    |      | 答案隐藏的今日队列 |
+--------------------+      +--------------------+      +--------------------+
```

设计上只做四件事：

- **出题**：从知识库章节生成题包，入库前过质量门禁。
- **复习**：按间隔重复调度给出今日队列，答案和解析不提前下发。
- **记录**：只记录学习者自己的三档自评：`again` / `hard` / `good`。
- **看结果**：给出弱项、下次复习预测，以及可打印/可离线打开的导出页。

它**不是**自动判分器，也**不是**多租户 SaaS。所有状态都在本机的一个目录里。

## 架构

实线是独立运行所需的本机调用；虚线是可选功能。复习、自评、弱项分析、计划和
离线导出不依赖外部服务。`review_generate` 需要本地文本/Markdown 知识库和
OpenAI 兼容模型配置；`review_export_link` 只在部署了可选独立 FastAPI 或
DeepTutor 认证宿主时返回网页链接；链接是否可达仍取决于实际部署与授权。
日历、看板、笔记和 Mastery 投影在未安装对应 DeepTutor 模块时跳过，不影响本地复习。

```mermaid
flowchart LR
    subgraph clients["MCP 客户端"]
        C1["Claude Desktop / Cursor / DSH"]
    end

    subgraph server["deeptutor-review-mcp"]
        T["stdio / Streamable HTTP"]
        A["20 个 MCP 工具"]
        S["ReviewService"]
        R["内置调度 / 回放 / 质量门禁"]
    end

    subgraph data["本机数据"]
        DB[("review.sqlite3")]
        EX["导出 HTML / 活书索引"]
        KB["文本 / Markdown 知识库"]
    end

    C1 --> T
    T --> A --> S
    S --> R
    S --> DB
    S --> EX
    A -.->|review_generate| KB
    A -.->|OpenAI 兼容 API| LLM["外部模型"]
    A -.->|可选联动| EXT["DeepTutor 网页 / 日历 / 笔记"]
```

## 5 分钟上手

### 1. 安装

在项目目录中创建独立环境并安装：

```bash
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1
# Windows Git Bash
source .venv/Scripts/activate
# macOS / Linux
# source .venv/bin/activate

python -m pip install .
```

安装只拉取 MCP、FastAPI、Pydantic、PyYAML 和 Uvicorn 等运行依赖，不会安装
`deeptutor`、`deeptutor-mastery` 或其他 DeepTutor 模块。

| 版本项 | 值 |
|---|---|
| Python 包 | `deeptutor-review==1.7.3` |
| 命令 | `deeptutor-review-mcp`（等价别名 `studyhack-review-mcp`） |
| MCP 工具 | 20 个 |
| 数据库 schema | v9 |
| MCP SDK | 兼容 1.30 与 2.3 |
| Python | 3.11+ |

> 运行安装使用普通 `pip install .`。开发时可用 `pip install -e ".[test]"`，
> 但交付验收应重新安装普通 wheel。本项目保留 `deeptutor` 顶层命名空间以兼容
> 既有工具与数据格式，**不要与 DeepTutor 核心安装在同一个虚拟环境中**。

### 2. 自检

```bash
deeptutor-review-mcp --check
```

正常输出应包含：

```text
core deeptutor    : 1.7.3 (standalone)
deeptutor-review  : 1.7.3
module gate       : ok
review home       : <本机复习目录>
mcp tools         : 20
review skill      : <安装目录>/deeptutor/review/skill/SKILL.md (exists=True)
capabilities      : read_only=False attempts=True plan=True generate=True export_write=True
ready: standalone review runtime is enabled
```

别名 `studyhack-review-mcp --check` 输出相同；两个命令指向同一入口。

### 3. 不接模型，先跑一个演示

```bash
python examples/demo/seed.py     # 生成 demo-review-home/，里面有一个 3 题演示包
python examples/demo/smoke.py    # 通过 stdio 启动已安装模块，验证工具与资源
```

`smoke.py` 启动已安装的 `deeptutor.review.mcp_server` 模块，检查工具列表、题包、
到期量、今日队列、提示、自评、揭示和 MCP 资源。退出码为 `0` 表示整条 stdio 链路
已打通；这一步不需要模型，也不需要知识库。它与上面的控制台
`deeptutor-review-mcp --check` 是两项独立检查，不能互相替代。

### 4. 连接 Agent

**stdio**（Claude Desktop、Cursor、DSH、Claude Code 等）：

```json
{
  "mcpServers": {
    "deeptutor-review": {
      "command": "deeptutor-review-mcp",
      "args": ["--transport", "stdio"],
      "env": {
        "DEEPTUTOR_REVIEW_HOME": "/absolute/path/to/StudyHack-Review-Studio/demo-review-home"
      }
    }
  }
}
```

Windows 路径记得写成双反斜杠，例如 `D:\\review-home`。
服务器名 `deeptutor-review` 只是示例键名；命令也可换成等价的 `studyhack-review-mcp`。

**Streamable HTTP**（共享机器或反向代理）：

```bash
# macOS / Linux
export DEEPTUTOR_REVIEW_MCP_TOKEN="$(python -c 'import secrets;print(secrets.token_urlsafe(32))')"
deeptutor-review-mcp --transport streamable-http --host 127.0.0.1 --port 8767 --path /mcp
```

```powershell
# Windows PowerShell
$env:DEEPTUTOR_REVIEW_MCP_TOKEN = (python -c "import secrets;print(secrets.token_urlsafe(32))")
deeptutor-review-mcp --transport streamable-http --host 127.0.0.1 --port 8767 --path /mcp
```

端点：`http://127.0.0.1:8767/mcp`，请求头：`Authorization: Bearer <token>`。

- 回环地址允许不设 token；显式设为空字符串则按配置错误处理。
- 非回环地址必须设置 token。
- 放在反向代理后面时，用 `--allowed-host` 和 `--allowed-origin` 传入精确值。
- Streamable HTTP **默认禁用 `review_generate`**；上面的示例只启用复习与导出。
  需要生成时在启动命令加 `--allow-generate`，并确认模型配置与费用边界。

### 能力与写入范围

| 启动参数 | 效果 |
|---|---|
| `--read-only` | 关闭作答、计划、生成与导出写入；`review_today` 不建会话、不记浏览。 |
| `--no-attempts` | 禁用 `review_attempt`、`review_reveal`、`review_correct`。 |
| `--no-plan` | 禁用 `review_plan`，不删除已存计划。 |
| `--no-generate` | 所有传输都禁用 `review_generate`。 |
| `--no-export-write` | 禁用 `review_export_tree`；`review_export_link` 仍可用。 |
| `--allow-generate` | 在默认关闭生成的 Streamable HTTP 上启用生成；不覆盖 `--no-generate` 或 `--read-only`。 |
| `--allow-out-dir <root>` | 增加默认 `<review home>/exports` 之外的导出根；可重复声明多个根。 |

`--read-only` 会用 SQLite 只读模式打开一个**已存在且 schema 当前**的复习库。
需要先单独初始化或迁移数据库，再使用这个参数。MCP 与 in-app agent 工具都受
能力开关约束；DeepTutor 的 REST 路由使用应用自己的认证和权限。

然后对 Agent 说：

> 列出我的复习包，然后测一测我今天到期的那些。

### 配置独立生成模型

`review_generate` 读取本地 Markdown/文本知识库，并通过 OpenAI 兼容的
`chat/completions` 接口生成题包。Review 根与 KB 根分开解析：

- `DEEPTUTOR_REVIEW_HOME` 直接指定 review 根，优先于 `STUDYHACK_HOME` 的回退位置。
- 未设置它时，`STUDYHACK_HOME` 指定独立项目根，review 默认位于
  `<STUDYHACK_HOME>/workspace/review`；两者都未设置时项目根为 `~/.deeptutor-review`。
- KB 根依次取 `STUDYHACK_KB_ROOT`、`DEEPTUTOR_KB_ROOT`、`<home>/knowledge_bases`。
  这里 `<home>` 依次为 `STUDYHACK_HOME`、未设置前者时的 `DEEPTUTOR_REVIEW_HOME`、
  `~/.deeptutor-review`。`DEEPTUTOR_HOME` 只属于外部核心/测试，不控制独立路径。

```bash
export STUDYHACK_LLM_BASE_URL="https://your-provider.example/v1"
export STUDYHACK_LLM_MODEL="your-chat-model"
read -rsp "API key: " STUDYHACK_LLM_API_KEY; echo
export STUDYHACK_LLM_API_KEY
```

密钥只通过环境变量读取，不写入题包或日志。未配置这三项时，复习、调度和导出
仍可使用，只有生成会返回明确的配置错误。不要将真实密钥提交到仓库。

## 比赛演示站（静态快照）

`scripts/build_demo_site.py` 用真实引擎构建比赛演示站：把自编样课「抽样与重建」
（3 个题包 / 18 道题）写入隔离的 `demo-home/`，向 `ReviewService` 取今日队列
（每包 2 题，共 6 题）、导出真实题包页，并用同一调度器预计算三档自评的下次日期，
最后生成 `site/`。

```bash
python scripts/build_demo_site.py
# 可复现构建：固定时间戳
python scripts/build_demo_site.py --now 2026-11-27T21:00:00+08:00
```

产物（契约见 [docs/competition/demo-contract.md](docs/competition/demo-contract.md)）：

| 路径 | 内容 |
|---|---|
| `site/index.html` | 单页演示，hash 路由；一次一题，答案默认隐藏 |
| `site/data/demo.json` | 同一份数据，便于验收比对 |
| `site/packs/<spec_id>.html` | 真实引擎导出的单文件题包页，可直接打印 |
| `site/assets/tex-svg.js` | 本地 MathJax；不加载 CDN |
| `site/manifest.json` | 引擎版本、工具数、测试与 `--check` 快照 |

这是**静态快照**：不启动 Python 后端、不读真实复习库、不需要模型或 API key；
演示评分只写浏览器 `localStorage`，刷新可恢复，但不会回传调度。真实课程材料与
48 包题库不随站点发布。手机与公网验收步骤见
[docs/competition/acceptance.md](docs/competition/acceptance.md)。

## 典型用法

可以直接把这些话交给 Agent：

```text
列出我的复习包，今天该复习哪些？
开始第 7 章的复习，一次一题；不要告诉我答案，等我说「会了 / 费劲 / 不会」。
给我看看这个包里我最弱的五个概念。
把整个复习库导出到默认的 <review home>/exports。
从知识库第 8 章生成 5 道书面题。
给我排一个 3 周复习计划，每天 60 分钟。
```

Agent 的职责是提问、记录和解释结果；**不要让它替你回答，也不要让它替你评分**。
`review_attempt` 只接受学习者自己说出的三档判断。

## 20 个工具

| 工具 | 作用 | 副作用 | 额外依赖 |
|---|---|---|---|
| `review_specs` | 列出题包：标题、题数、概念数、门禁结果 | 无 | 无 |
| `review_due` | 跨包汇总今天到期量、预计分钟、上次复习时间 | 无 | 无 |
| `review_today` | 打开某包今日队列；答案和解析不下发 | 建会话、记浏览 | 无 |
| `review_attempt` | 记录学习者自评，返回掌握度预测与下次复习时间 | 追加事件、改调度 | 无 |
| `review_hint` | 分级提示，传会话 ID 可核对已发放提示数 | 提示账本 | 无 |
| `review_reveal` | 揭示已作答题目的答案、解析和纠错反馈 | 揭示审计 | 无 |
| `review_quality` | 查看来源匹配和 QA，可刷新账本 | 条件写入 | 无 |
| `review_quality_decision` | 人工核验、拒绝或重置题包状态，保留审核记录 | 追加审核记录与状态字段 | 无 |
| `review_correct` | 修订单题，保留作答历史 | 修订记录 | 无 |
| `review_metrics` | 查看完成率、自评校准和客观正确率 | 无 | 无 |
| `review_session` | 查会话状态或结束会话 | 结束时写入 | 无 |
| `review_link` | 查看概念绑定，设置或移除覆盖映射，重试待投影事件 | 绑定和回填时写入 | 核心 Mastery |
| `review_session_plan` | 用统一的时间和题量预算预览跨包复习 | 无 | 只读本机 Mastery 快照 |
| `review_artifact_status` | 检查题包与活书的章节指纹 | 无 | 只读本机 manifest |
| `review_weakness` | 按历史证据排最弱概念 | 无 | 无 |
| `review_export_link` | 返回单包打印页 URL；页面内嵌本章活书插图（静态 SVG） | 无 | 可选独立 FastAPI 或 DeepTutor 认证宿主 |
| `review_export_tree` | 整库导出为 `<subject>/<chapter>.html` + `index.html`，每页内嵌本章活书插图 | 写文件 | 无 |
| `review_book_figures` | 查活书某节有哪些插图 | 无 | 无 |
| `review_generate` | 从知识库一章生成题包，可用 `wait_seconds` 等待结果 | 写题包 | 模型 + 知识库 |
| `review_plan` | 多周学习计划，镜像到日历/看板 | 写计划、日历；确认笔记时写笔记 | 知识库；草拟笔记可能用模型 |

`review_quality`、`review_metrics`、`review_artifact_status` 提供结构化 MCP 输出，并保留一致的 JSON 文本。客户端可读取 `review://book-figures` 获取插图索引，或读取 `review://spec/{spec_id}/export` 获取只读离线 HTML。开始或轮询生成时，`wait_seconds` 可选 `0`–`60` 秒，默认 `0`。等待到期后用同一 `job_id` 继续轮询。

### 质量状态与人工审核

| 状态 | 含义 | 排期 / 导出 |
|---|---|---|
| `legacy` | v6 之前入库的旧包，未做来源核对 | 可排期，带警告 |
| `draft` | 自动来源证据不足 | 默认不排期；显式 `include_draft=true` 或人工 `verify` 后可用 |
| `verified` | 自动证据通过或人工确认 | 可排期、可导出 |
| `rejected` | 人工拒绝 | 停止排期与导出 |

自动评估只提供证据，不替人做决定。`review_quality_decision` 是人工闸门：`verify` 可把 legacy 或 draft 提升为可排期，`reject` 停止使用，`reset` 回到自动评估状态。审核人、时间、备注和每次决定都会追加保存，不修改题包内容、`content_hash` 或学习事件。

### 调用路径

```text
读与练: review_specs -> review_due -> review_today -> review_hint -> review_attempt -> review_reveal -> review_session
生成:   review_generate -> 质量门禁 -> review_specs -> review_today
计划:   review_plan create -> today -> complete -> confirm_note
导出:   review_export_link（在线） / review_export_tree（离线）
```

### 分页与刷新

`review_specs` 和 `review_due` 默认最多返回 50 个题包。把 `limit` 设为
`1..100`，再把返回的 `next_offset` 作为下一次的 `offset`，即可翻页。
`count` 和 `review_due.totals` 覆盖全部匹配题包；`review_due.omitted`
统计整库中无法读取或校验失败的题包，即使设置了 `subject` 也仍是全库口径。
如果两次请求之间题包或复习进度发生变化，从 `offset=0` 重新读取。

### 单题重做

离线复习页在自测模式下，每题都有「重做本题」：只清除该题在本页的选项选择、本地自评、答案展开和评分反馈，方便重新作答；不会修改服务端复习历史。速览、精读和打印模式不显示这个按钮。

### 导出与计划

`review_plan` 的日期使用 `YYYY-MM-DD`。`review_export_tree` 默认写入
`<review home>/exports`；其他 `out_dir` 必须位于启动时 `--allow-out-dir` 声明的根下。
导出前会检查全部输出目标：任一目标路径存在未管理文件（包括被改过的旧导出）都会
中止**整个导出**，在写入前保留全部旧文件。只有校验和仍匹配的导出页会被替换或删除；
质量门禁失败的题包单独跳过并报告。第一次用这个版本导出到旧目录时，建议换一个
新的输出目录。

## 一次复习的调用顺序

```mermaid
sequenceDiagram
    autonumber
    participant U as 学习者
    participant A as Agent
    participant M as MCP Server
    participant S as ReviewService
    participant DB as review.sqlite3

    U->>A: 今天复习什么？
    A->>M: review_due
    M->>S: due_overview()
    S->>DB: 读取题包与事件
    DB-->>S: 到期数据
    S-->>M: totals + next_offset
    M-->>A: JSON

    A->>M: review_today(spec_id)
    M->>S: 开 session + 取队列
    S->>DB: 写 session / views
    M-->>A: 题目（答案隐藏）
    A-->>U: 逐题提问

    U->>A: 会了 / 费劲 / 不会
    A->>M: review_attempt(rating)
    M->>S: 追加事件 + 调度
    S->>DB: 写 event / state
    M-->>A: 下次复习时间
    A-->>U: 反馈并继续
```

## 数据、备份与只读

所有状态都在一个目录里：

```text
<review home>/             # 默认 ~/.deeptutor-review/workspace/review
  review.sqlite3          # 题包、会话、事件、调度状态
  exports/
    index.html
    <subject>/
      <chapter>.html
  drafts/                 # 计划确认后生成的笔记草稿
```

| 环境变量 | 含义 |
|---|---|
| `STUDYHACK_HOME` | 独立项目根目录，默认 `~/.deeptutor-review`；仅在未设置 `DEEPTUTOR_REVIEW_HOME` 时提供默认 review 根 `<STUDYHACK_HOME>/workspace/review` |
| `DEEPTUTOR_REVIEW_HOME` | 直接指定 review 根，优先于 `STUDYHACK_HOME` 的回退位置 |
| `STUDYHACK_KB_ROOT` | KB 根，第一优先级 |
| `DEEPTUTOR_KB_ROOT` | KB 根，第二优先级 |
| `DEEPTUTOR_HOME` | 仅外部 DeepTutor 核心/测试使用，不控制独立 review 或 KB |
| `STUDYHACK_LLM_BASE_URL` | OpenAI 兼容 API 地址，不含 `/chat/completions` |
| `STUDYHACK_LLM_API_KEY` | 模型 API 密钥，只从环境变量读取 |
| `STUDYHACK_LLM_MODEL` | 生成题包使用的模型名 |
| `DEEPTUTOR_REVIEW_CACHE` | 可选的渲染缓存目录 |
| `DEEPTUTOR_REVIEW_MCP_TOKEN` | HTTP 传输的 Bearer token |
| `DEEPTUTOR_REVIEW_MCP_CONTEXT` | 追加到服务器 `instructions` 的 Markdown 文件 |
| `DEEPTUTOR_REVIEW_PUBLIC_BASE_URL` | `review_export_link` 的绝对 URL 前缀（反向代理场景） |

未显式设置 KB 根时使用 `<home>/knowledge_bases`；`<home>` 依次为 `STUDYHACK_HOME`、
未设置前者时的 `DEEPTUTOR_REVIEW_HOME`、`~/.deeptutor-review`。

备份这个目录，就等于备份学习者的全部复习历史。

SQLite 库会在打开时自动向前迁移（当前 schema：`9`）。v6 增加提示账本、揭示审计、质量账本与来源锚点；v7 增加 Mastery 绑定与投影队列；v8 增加题包指纹；v9 增加人工审核字段与追加式审核历史。**新库不会被旧版本静默降级**：旧包打开新库会
直接报 `review database schema N is newer than this package`。跨版本移动工作区前，
先备份 `review.sqlite3`。

## 安全边界

- **评分权归学习者**：Agent 只记录学习者说出的 `again` / `hard` / `good`，不根据
  回答内容自行判分。
- **答案默认隐藏**：`review_today` 不下发答案和解析，避免 Agent 提前泄题。
- **本地优先**：不需要云端账号；默认单租户、单机使用。
- **HTTP 有保护**：非回环地址必须配置 token；代理场景显式设置允许的 Host/Origin。
- **只读模式**：`--read-only` 适合审计和演示；它不会帮你初始化或迁移数据库。
- **入库有门禁**：生成题包在保存前通过质量门禁；失败题包不会静默入库。

## 已知问题与排错

### 生成时接口返回错误

生成走标准 OpenAI 兼容接口。若服务商返回 HTTP 错误，工具会保留状态码和截断后的
错误正文；若响应没有文本 `choices[0].message.content`，会返回空内容错误。
部分 thinking 模型把正文放在推理字段而不是 `content`，此时请改用该服务商支持的
普通对话模型。其余工具不需要模型，不受影响。

### `review_export_link` 打不开

这个工具返回宿主网页路由 `/api/review/{spec_id}/export`。它可由下文的可选独立
FastAPI 应用提供，也可由带认证的 DeepTutor 宿主提供；返回链接不代表宿主已部署、
可达或已授权。需要在线链接时，部署实际宿主并配置
`DEEPTUTOR_REVIEW_PUBLIC_BASE_URL`。没有网页端时，改用 `review_export_tree`，
或直接读取 MCP 资源 `review://spec/{spec_id}/export` 获取离线 HTML。

### `Invalid port ':1]'`

如果报错类似 `[deepseek] Invalid port: ':1]'`，通常是 `NO_PROXY` 里的
`[::1]` 被 HTTP 客户端误解析。启动前清掉它：

```powershell
# Windows PowerShell
$env:NO_PROXY = 'localhost,127.0.0.1'
```

```bash
# macOS / Linux
export NO_PROXY=localhost,127.0.0.1
```

### 其他常见情况

- **Python 版本太低**：需要 3.11+。
- **数据库比包新**：升级 `deeptutor-review`，或恢复与当前包匹配的备份。
- **导出目录已有未管理同名文件或受跟踪页被修改**：整个导出在写入前中止，旧文件保持不变；处理冲突或换新目录。
- **计划日期格式错误**：统一使用 `YYYY-MM-DD`。

## 可选 REST API

本项目自带最小 FastAPI 应用，可另行启动：

```bash
uvicorn deeptutor.api.main:app --host 127.0.0.1 --port 3782
```

它没有捆绑前端、登录系统或权限层，因此只能绑定回环地址，或放在具备认证与访问控制
的反向代理后面。不要把这个无认证 API 直接暴露到局域网/公网；DeepTutor 宿主上的
同名路由则使用宿主自己的认证和权限。主要路由：

- `POST /api/review/{spec_id}/today`：创建会话并取今日队列。
- `GET /api/review/{spec_id}/session`：预览会话。
- `GET /api/review/{spec_id}/today?read_only=true`：只读预览。
- `GET /api/review/{spec_id}/export`：返回可离线保存的复习页。

## 文档导航

| 想看什么 | 去哪里 |
|---|---|
| 项目地图（渐进式披露，从 30 秒到深读） | [docs/PROJECT-MAP.md](docs/PROJECT-MAP.md) |
| 缺口分析与补齐顺序 | [docs/GAP-ANALYSIS.md](docs/GAP-ANALYSIS.md) |
| 比赛验收清单与失败预案 | [docs/competition/acceptance.md](docs/competition/acceptance.md) |
| 比赛论坛帖（可提交版） | [docs/competition/forum-post.md](docs/competition/forum-post.md) |
| 演示站契约与边界 | [docs/competition/demo-contract.md](docs/competition/demo-contract.md) |
| 发布到 Qoder Sites 的步骤与实测结果 | [docs/competition/qoder-runbook.md](docs/competition/qoder-runbook.md) |
| Agent 调用协议与复习流程 | [docs/skill/SKILL.md](docs/skill/SKILL.md) |
| 活书配图 Skill 与导入方法 | [skills/interactive-study-book-svg/SKILL.md](skills/interactive-study-book-svg/SKILL.md) |
| 核心状态与可选投影 | [docs/maintainer/core-state.md](docs/maintainer/core-state.md) |
| MCP、部署与数据 | [docs/maintainer/mcp-deployment.md](docs/maintainer/mcp-deployment.md) |
| 测试与设计约束 | [docs/maintainer/testing.md](docs/maintainer/testing.md) |
| 独立项目维护说明 | [README.dev.md](README.dev.md) |

## 开发与测试

源树 editable 测试与普通 wheel 全量验收分开进行：

```bash
# 源树开发
python -m pip install -e ".[test]"
python -m pytest -q --ignore=tests/test_installed_source.py
python scripts/sync_skill_doc.py --check
python examples/demo/smoke.py
```

测试覆盖 MCP 1.30 与 2.3 的工具、资源和错误兼容分支。editable install 只用于
开发；交付前另建普通 wheel 安装环境，运行不带忽略项的全量 suite、`pip check`、
控制台 `--check` 和已安装模块的 stdio smoke。完整命令见
[README.dev.md](README.dev.md) 与[测试约束](docs/maintainer/testing.md)。安装脚本
`scripts/install-review.py` 会拒绝重新引入 DeepTutor 核心依赖的 wheel。

## License

MIT，见 [LICENSE](LICENSE)。
