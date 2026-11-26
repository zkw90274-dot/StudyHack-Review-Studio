# StudyHack Review Studio 维护说明

本项目是从 DeepTutor 复习模块抽离的独立 Python/MCP 项目。20 个工具、SQLite
schema v9、题包格式、调度行为、质量门禁和离线导出保持不变；运行时不要求安装
DeepTutor 核心、Mastery、Books、日历、看板或 Co-Writer。

## 目录

```text
src/deeptutor/review/       工具、服务、存储、生成、导出与 MCP 适配
src/deeptutor/learning/     内置调度与模型
src/deeptutor/core/         本地工具协议
src/deeptutor/services/      独立路径服务与 OpenAI 兼容客户端
src/deeptutor/agents/        本地知识库章节读取与生成协调器
src/deeptutor/api/          可选最小 FastAPI 应用
src/deeptutor/modules/       随 wheel 分发的模块清单
src/deeptutor/book/          题包导入所需的最小书籍模型
tests/                      源树与安装产物回归测试
examples/demo/               隔离数据下的 seed 与真实 stdio smoke
scripts/                    安装、审计、配图索引等维护工具
docs/                       使用协议与维护文档
```

项目保留 `deeptutor` 顶层包名，以兼容既有题包和可选集成。不要把它与公开
DeepTutor 核心安装到同一个虚拟环境。

## 源树开发测试（editable install）

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows Git Bash
# macOS / Linux: source .venv/bin/activate
python -m pip install -e ".[test]"
python -m pytest -q --ignore=tests/test_installed_source.py
python scripts/sync_skill_doc.py --check
python examples/demo/smoke.py
```

这一阶段验证工作树，不要求 wheel 与源树一致。`smoke.py` 通过 stdio 启动当前环境
已安装的 `deeptutor.review.mcp_server` 模块；控制台 `deeptutor-review-mcp --check`
是另一项安装/能力自检，不能代替模块冒烟，也不能被冒烟替代。

所有写入测试都必须设置隔离目录。不要把真实复习库、知识库、API key、日志或回滚
附件放进仓库。

```bash
export DEEPTUTOR_REVIEW_HOME="$(pwd)/.test-data/review"
export DEEPTUTOR_HOME="$(pwd)/.test-data/core"  # 仅外部核心/测试
```

`DEEPTUTOR_REVIEW_HOME` 直接指定 review 根。只有未设置它时，`STUDYHACK_HOME` 才指定
独立项目根并提供默认 review 位置 `<STUDYHACK_HOME>/workspace/review`；两者都未设置时
项目根为 `~/.deeptutor-review`。`DEEPTUTOR_HOME` 不控制独立路径。KB 根依次为
`STUDYHACK_KB_ROOT`、`DEEPTUTOR_KB_ROOT`、`<home>/knowledge_bases`，其中 `<home>` 依次为
`STUDYHACK_HOME`、未设置前者时的 `DEEPTUTOR_REVIEW_HOME`、`~/.deeptutor-review`。

## MCP SDK 兼容

`src/deeptutor/review/mcp_server.py` 与 `mcp_resources.py` 同时支持：

- MCP 1.30 的 lowlevel 装饰器注册、camelCase 模型字段和 `McpError`。
- MCP 2.3 的 `add_request_handler` 注册、snake_case 模型字段和 `MCPError`。

2.3 分支还显式执行工具输入 JSON Schema 校验，并保留文本 JSON 与结构化输出。
修改 MCP 适配后，至少分别在两个 SDK 版本下运行：

```bash
python -m pytest -q tests/test_mcp_server.py tests/test_stage_b4.py
python examples/demo/smoke.py
```

不要只验证源树。源树测试会刻意前置 `src`，不能证明 wheel 含全部模块和资源。

## 构建与普通 wheel 全量验收

先构建并检查 wheel：

```bash
python -m pip wheel . --no-deps -w dist
python scripts/install-review.py dist/deeptutor_review-1.7.3-8-py3-none-any.whl --dry-run
```

再创建新的普通 wheel 安装环境并跑完整验收，不能继续使用 editable 环境：

```bash
python -m venv .wheel-venv
source .wheel-venv/Scripts/activate        # Windows Git Bash
# macOS / Linux: source .wheel-venv/bin/activate
python scripts/install-review.py dist/deeptutor_review-1.7.3-8-py3-none-any.whl
python -m pip install "pytest>=8" pytest-asyncio httpx
python -m pip check
python scripts/sync_skill_doc.py --check
deeptutor-review-mcp --check
python examples/demo/smoke.py
python -m pytest -q
```

全量 suite 包含安装产物与源树的一致性检查；行为测试本身会前置 `src`，所以还要
保留已安装模块的 stdio smoke 和独立控制台 `--check`。验收流程与脚本隔离详见
[测试约束](docs/maintainer/testing.md)。

安装脚本读取 wheel 元数据，拒绝任何重新引入 `deeptutor`、`deeptutor-mastery`
等外部 DeepTutor 发行依赖的包。它不会用 `--no-deps` 跳过独立项目的运行依赖。

wheel 检查至少应包含：

- `deeptutor/review/templates/*`、`deeptutor/review/skill/SKILL.md`、`py.typed`。
- `deeptutor/modules/manifests/review.json`。
- 本地 `core`、`learning`、`services`、`agents`、`book` 运行模块。
- `deeptutor_review-1.7.3.dist-info/entry_points.txt` 中的 `deeptutor-review-mcp`。

## 可选集成边界

- `review_link` 的 Mastery 写入投影需要宿主提供 `deeptutor.learning.storage`，并配套提供 `deeptutor.learning.review_strategy` 与 `deeptutor.services.session`；只有 storage 不足以覆盖按 path 策略调度和会话持久化。这些模块不随独立 wheel 分发。
- `review_session_plan` 可读取额外提供的 Mastery 快照；缺失时只使用本地复习状态。
- `review_plan` 的日历、看板同步和笔记确认需要额外 DeepTutor 服务；缺失时返回
  不可用状态，本地计划仍保留。
- `review_export_link` 的路由可由可选独立 FastAPI 应用或带认证的 DeepTutor 宿主提供。独立 FastAPI 不捆绑认证，只能绑定回环地址或置于认证反向代理后；链接本身不保证宿主可达或已授权。离线导出和 MCP HTML 资源不依赖 Web 宿主。
- `review_generate` 需要本地 `.md` / `.markdown` / `.txt` 知识库，以及
  `STUDYHACK_LLM_BASE_URL`、`STUDYHACK_LLM_API_KEY`、`STUDYHACK_LLM_MODEL`。

这些集成都不是安装依赖。不得为了通过某个可选集成测试而把真实核心模块复制进
独立发行包。

## 修改规则

- 工具名、JSON Schema、数据库迁移和既有题包格式属于兼容面，改动前先补行为测试。
- 新功能先在隔离 `DEEPTUTOR_REVIEW_HOME` 下定义成功、失败和只读行为，再实现。
- 不手改生成的题包或导出 HTML；修生成器、模板或源数据后重建。
- 源树阶段跑聚焦测试与 `--ignore=tests/test_installed_source.py` 的回归；交付阶段必须
  另建普通 wheel 环境，跑全量 suite、`pip check`、`--check` 和真实 stdio smoke。
  可选 FastAPI 改动还需启动服务检查实际路由与认证边界。

更多设计背景见 [维护笔记](docs/maintainer-notes.md)、
[MCP 与部署](docs/maintainer/mcp-deployment.md) 和
[测试约束](docs/maintainer/testing.md)。
