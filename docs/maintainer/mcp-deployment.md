# MCP、部署与数据

> 本页是 deeptutor-review 维护者文档的拆分页。返回：[维护者索引](../../README.dev.md)
> 文中以 `docs/...`、`src/...` 开头的路径均相对仓库根目录。

## 端点

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/api/review/ui` | 复习包入口页 |
| PUT | `/api/review/specs/{spec_id}` | 校验 + 门禁 + 落盘（同 `content_hash` 幂等） |
| GET | `/api/review/specs` | 列表 |
| GET | `/api/review/specs/{spec_id}` | 元信息 + 门禁结果 |
| POST | `/api/review/{spec_id}/today?session_id=` | 开始或复用会话，返回今日队列并记录题目展示 |
| GET | `/api/review/{spec_id}/today?read_only=true` | 预览今日队列。省略 `read_only` 时，旧版 GET 仍会创建会话并写展示记录，已标记弃用 |
| GET | `/api/review/{spec_id}/weakness?limit=` | 只读薄弱概念排序；不创建 session、不写 views |
| GET | `/api/review/{spec_id}/session?mode=&limit=&minutes=` | 只读 SessionPlan 预览；复用 Today 预算 |
| GET | `/api/review/{spec_id}/metrics` | 校准与会话完成指标 |
| GET | `/api/review/{spec_id}/mappings` | 概念、知识点与题目映射 |
| POST | `/api/review/{spec_id}/attempt` | 作答 + 三档评分（`submission_id` 幂等）；返回 `event_id`、`mastery_projection`、`state_source`、`correction`、`retry` |
| POST | `/api/review/{spec_id}/book-attempt` | Book 答题桥：`is_correct` → `good/again`，走同一投影 |
| POST | `/api/review/{spec_id}/session/complete` | 完成数/正确数/时长（事件统计） |
| GET / POST | `/api/review/{spec_id}/export` | 单文件离线 HTML |
| POST | `/api/review/imports/book` | 真实 Book → ReviewSpec 确定性导入 |

## 外部 MCP 与共享部署

本地 stdio 用法不变：`python -m deeptutor.review.mcp_server`，无需认证，也不需要配置任何变量。

把 HTTP 传输开放给其他机器/其他人时：

- **认证**：设置 `DEEPTUTOR_REVIEW_MCP_TOKEN`，服务会要求每个请求携带
  `Authorization: Bearer <token>`。只有回环 HTTP 允许未设置 token，显式空白值使服务拒绝启动。推荐同时在
  反向代理层做 TLS 与访问控制。
- **可信入口**：默认只信任 loopback；远程部署需显式传
  `--allowed-host <域名>` 和 `--allowed-origin <来源>`，否则 Host/Origin
  校验会返回 421/403。
- **导出链接**：`review_export_link` 返回 `/api/review/{spec_id}/export`。该路由可由可选独立 FastAPI 应用提供，也可由带自己认证/权限的 DeepTutor 宿主提供；链接本身不验证可达性或授权。独立 FastAPI 不捆绑认证，只能绑定回环地址或放在认证反向代理后。设置 `DEEPTUTOR_REVIEW_PUBLIC_BASE_URL`（或 `DEEPTUTOR_PUBLIC_BASE_URL`）后额外返回 `absolute_url`；未设置时只有相对 `url`。没有 Web 宿主时用 `review_export_tree` 或 MCP HTML 资源。
- **整批导出**：`review_export_tree` 默认把库里每个包写成 `<review home>/exports/<科目>/<章>.html` 并重建 `<review home>/exports/index.html`（科目与章名取自包标题 `"<科目> · <章> 复习包"`，文件名做安全化）。其他 `out_dir` 必须位于启动时 `--allow-out-dir` 声明的根下。只替换或删除摘要仍匹配的导出页；写入前检查全部输出目标，任一目标存在未管理文件（包括被改过的旧导出）都会中止**整个导出**并保留全部旧文件，应处理冲突或换新目录。质量门禁失败的题包单独跳过并报告。
  每页会把该章的活书插图内联为静态 SVG（见[内容与渲染特性](content-features.md)）。

示例（Streamable HTTP 默认禁用生成；需要 `review_generate` 时才添加
`--allow-generate`）：

```bash
DEEPTUTOR_REVIEW_MCP_TOKEN='<YOUR_TOKEN_HERE>' \
DEEPTUTOR_REVIEW_PUBLIC_BASE_URL='https://review.example.com' \
python -m deeptutor.review.mcp_server --transport streamable-http \
  --host 127.0.0.1 --port 8767 \
  --allowed-host review.example.com \
  --allowed-origin https://study.example.com
```

### 能力开关

| 启动参数 | 效果 |
|---|---|
| `--no-attempts` | 禁用 `review_attempt`、`review_reveal`、`review_correct`。 |
| `--no-plan` | 禁用 `review_plan`，不删除已存计划。 |
| `--no-generate` | 所有传输都禁用 `review_generate`。 |
| `--no-export-write` | 禁用 `review_export_tree`；`review_export_link` 仍可用。 |
| `--allow-generate` | 在默认关闭生成的 Streamable HTTP 上启用生成；不覆盖 `--no-generate` 或 `--read-only`。 |
| `--allow-out-dir <root>` | 增加默认 `<review home>/exports` 之外的导出根；可重复。 |

`--read-only` 同时关闭作答、计划、生成与导出写入，且 `review_today` 不建会话或记浏览。

当前发布包支持 stdio 与 Streamable HTTP，不捆绑 MCP 商店补丁。
同机自用请走部署级 stdio；**不要把同一个 review 实例同时给多个学习者
使用**——当前服务是单租户的。

## 数据位置

默认：`~/.deeptutor-review/workspace/review/review.sqlite3` 与
`~/.deeptutor-review/workspace/review/review_{id}/spec.json`。路径规则彼此独立：

- `DEEPTUTOR_REVIEW_HOME` 直接指定 review 根，优先于 `STUDYHACK_HOME` 的回退位置。
- 未设置它时，`STUDYHACK_HOME` 指定独立项目根，review 默认位于
  `<STUDYHACK_HOME>/workspace/review`；两者都未设置时项目根为 `~/.deeptutor-review`。
- KB 根依次取 `STUDYHACK_KB_ROOT`、`DEEPTUTOR_KB_ROOT`、`<home>/knowledge_bases`；
  `<home>` 依次为 `STUDYHACK_HOME`、未设置前者时的 `DEEPTUTOR_REVIEW_HOME`、
  `~/.deeptutor-review`。
- `DEEPTUTOR_HOME` 是外部核心/测试专用变量，不控制独立 review 或 KB；测试/验收把
  它与 `DEEPTUTOR_REVIEW_HOME` 一起指向临时目录，避免污染真实工作区或包目录。

- `review_events`：追加写；SQLite 触发器拒绝 UPDATE/DELETE；每概念上限 10,000 条。
- `review_state`：物化视图 + `version` CAS；读路径仍从事件 replay。
- `review_sessions`：会话计时；完成统计只信事件，不信客户端。
- `review_views`：只记“题目何时被展示”，用于多题概念轮换；不参与调度。

## 资源上限（Phase 0.5 / W1 / W2）

- 请求体：2 MB；路由层预读 ASGI body 并计数，`Content-Length` 与 chunked 都覆盖（413）。
- ReviewSpec：1.5 MB；单个字符串 200 KB；单个容器 2000 项。
- 每概念事件：10,000 条，超限返回 409。
- 导出件：8,000,000 字节（W2 含内嵌 MathJax），超限拒绝导出。

这些是单用户本地部署的安全阀，不是多租户配额；多用户接入前仍需 per-spec 所有权与频率限制。
`mastery_path_id` 是调用方声明、核心只校验存在性，不校验归属。单用户/本机部署的
信任模型是“spec 作者 = 数据所有者”；共享工作区或多 path 部署应设置
`DEEPTUTOR_REVIEW_ALLOWED_MASTERY_PATHS` 白名单，否则 spec 可读写任意已存在的
受信 path。linked 状态读取还会把目标 path 的到期/保留视图带回响应。
