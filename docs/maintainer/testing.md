# 测试、隔离与验收

> 返回：[维护者索引](../../README.dev.md)。路径均相对独立项目根目录。

## 隔离规则

- 写入测试设置 `DEEPTUTOR_REVIEW_HOME` 到临时目录；它直接指定 review 根。`STUDYHACK_HOME` 只在没有该变量时提供独立项目根，回退 review 根为 `<STUDYHACK_HOME>/workspace/review`，两者不应混用。
- `DEEPTUTOR_HOME` 只隔离外部核心/测试运行时，不控制独立 review 或 KB 路径。测试若需知识库，设置 `STUDYHACK_KB_ROOT`（或隔离的 `DEEPTUTOR_KB_ROOT`）；未设置时根为 `<home>/knowledge_bases`。
- 真实复习库、知识库、日志、密钥和回滚附件不进入测试仓库。
- 可选核心集成测试在对应外部模块缺失时明确 skip，不把核心包装成运行依赖。
- LLM 客户端和章节协调器使用本地假 HTTP 响应/临时知识库测试，不调用真实模型。
- 源树测试会前置 `src`；交付验收必须另跑普通 wheel 安装后的命令。

## 测试分层

```bash
# 源树回归（editable install；不要求已安装 wheel 与源树一致）
python -m pytest -q --ignore=tests/test_installed_source.py

# MCP 工具、资源、结构化输出和错误语义
python -m pytest -q tests/test_mcp_server.py tests/test_stage_b4.py

# 独立生成适配器（无网络）
python -m pytest -q tests/test_generate.py

# 安装脚本的依赖隔离门禁
python -m pytest -q tests/test_install_guard.py

# Skill 文档同步检查
python scripts/sync_skill_doc.py --check
```

`examples/demo/smoke.py` 在临时 home 中通过 stdio 启动**已安装模块**
`deeptutor.review.mcp_server`，检查 20 个工具、题包、今日队列、提示、自评、揭示和
两个 MCP 资源。它不访问真实学习数据，也不执行控制台 `deeptutor-review-mcp --check`；
后者是独立的安装/能力自检，两者不能互相替代。

## MCP 版本矩阵

分别在独立环境中安装并运行聚焦测试：

```bash
python -m pip install ".[test]" "mcp==1.30.0"
python -m pytest -q tests/test_mcp_server.py tests/test_stage_b4.py
python examples/demo/smoke.py
```

```bash
python -m pip install ".[test]" "mcp==2.3.0"
python -m pytest -q tests/test_mcp_server.py tests/test_stage_b4.py
python examples/demo/smoke.py
```

两条分支覆盖不同的注册 API、异常类、模型字段和输入校验责任。不要只保留其中
一条分支的测试。

## 普通 wheel 全量验收

先构建并检查 wheel，再使用**新的普通 wheel 安装环境**，不要在 editable 环境里把
`pip install .` 当作交付验收：

```bash
python -m pip wheel . --no-deps -w dist
python scripts/install-review.py dist/deeptutor_review-1.7.3-8-py3-none-any.whl --dry-run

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

最后的全量 suite 包含 `tests/test_installed_source.py`，核对安装产物与源树字节；
stdio smoke 验证已安装模块，`--check` 验证控制台入口与能力。`tests/conftest.py`
为行为测试前置源树，因此不能只用 suite 代替 wheel 一致性检查和真实 stdio smoke。

检查 wheel 内容时至少确认：

- 本地 `core`、`learning`、`services`、`agents`、`book` 模块。
- `deeptutor/review/templates/*`、`skill/SKILL.md`、`py.typed`。
- `deeptutor/modules/manifests/review.json`。
- `entry_points.txt` 中的 `deeptutor-review-mcp`。
- `Requires-Dist` 不含 `deeptutor`、`deeptutor-mastery` 等外部核心发行包。

## 设计约束

- 三档映射固定为 `again → incorrect/0.0`、`hard → correct/0.55`、`good → correct/1.0`。
- `content_hash` 只覆盖内容，不覆盖派生的 `quality` 报告。
- 导出是确定性纯函数；CSP 为 `default-src 'none'`，不执行内容中的字符串。
- 导出页无外部资源；活书插图内联为静态 SVG。
- 导出上限 8 MB；单图上限 600,000 字节。
- `review_events` 追加写；每概念事件上限 10,000 条。
- 修改工具面、Schema 或数据库迁移时，先补兼容行为测试。

## 维护脚本隔离

- `scripts/audit_provenance.py` 必须显式传 `--home <隔离快照目录>` 与
  `--spec <pack-id>`；数据库以 SQLite `mode=ro` 打开。需要来源复核时再传
  `--kb-root <隔离知识库副本>`。不要指向真实 review 库或真实 KB。
- `scripts/build-book-figures.py` 先用 `--review-home <隔离 review 目录>` 和
  `--out <隔离输出文件>`，可加 `--dry-run` 完整预演。`books.json` 与
  `book-sections.json` 是部署输入；其中的 `html` 相对路径按仓库根解析，隔离测试
  应使用临时目录中的绝对路径。该脚本只写指定索引，不写 review 数据库。
- `scripts/update_spec_schema.py` 不读取 review 数据；它刻意从 `src` 导入模型并
  写仓库根的 `spec_schema.json`。仅在 `ReviewSpec` 改变后运行并检查该产物差异，
  不要为普通测试或审计重生成它。

其余写入测试沿用上述临时目录；真实复习库、知识库、日志、密钥和回滚附件不进入
测试仓库，可选核心集成测试在对应外部模块缺失时明确 skip。
