# Qoder CN 发布 Runbook（比赛提交用）

> 目标：在 **2026-11-30 18:00** 前，把 `site/` 发布到 Qoder Sites，拿到公网 URL，
> 并在天池论坛发作品帖。本文只写可执行步骤；具体 CLI 子命令以本机
> `qoder --help` / `qoder sites --help` 为准（官方文档站在本机被代理 TUN
> 解析到 `198.18.x` fake-IP，无法直接抓取）。

## 发布状态（2026-11-28 已上线）

| 项 | 值 |
|---|---|
| 公网地址 | https://studyhack-review-studio-5dgujzq4080.qoder.zone |
| 访问策略 | `public`（发布时为 `private`，随后单独改的） |
| actionId | `d7e42619-9afa-4ce3-abc6-407348a0e7e2` |
| siteId | `01a2215a-a080-79a3-92dc-e546e81e4235` |
| 发布参数 | `projectRoot` = 仓库根，`webDirectory` = `site`，`spa` = false |
| 本地描述文件 | `.StudyHack Review Studio.qoder.site`（已加入 `.gitignore`） |

已验收：隔离浏览器上下文（无 Cookie、未登录）可打开；`#/`、`#/today`、`#/engineering`、`#/about`
均可切换；三个题包页 200 且公式渲染正常；390×844 无横向溢出；控制台无 JS 报错。
**未做**：真机蜂窝网络实测，需作者本人补一次。

下面第 1–3 节是最初写的路径探测与 CLI 安装预案。实际发布没有装 CLI，走的是 Qoder 内置的
Sites MCP 工具（`qoder_sites`：`get_context` → `prepare_site` → `publish_site` →
`get_site_access` / `update_access_policy`）。保留这几节是为了下次换机器时仍能照做。

## 0. 本机事实（2026-11-27 核实）

| 项 | 值 |
|---|---|
| OS / 架构 | Windows 11 Pro，`PROCESSOR_ARCHITECTURE=AMD64`（受支持） |
| Node / npm | `v24.12.0` / `11.6.2`（满足 Node ≥ 20.18.1） |
| Qoder CN | 桌面版已安装（`%LOCALAPPDATA%\Programs\Qoder CN`） |
| `qoder` CLI | **不在 PATH** |
| 远端仓库 | `zkw90274-dot/StudyHack-Review-Studio`（公开，`main`） |

## 1. 先确认 Qoder CN 有没有 Sites 入口（10 分钟）

1. 打开 Qoder CN，登录。
2. 在侧栏 / 命令面板搜索 **Sites**、**发布**、**Deploy**。
3. 若有：直接用 IDE 的 Sites 流程发布一个 hello 页面，记下公网 URL。
4. 若没有：安装 Qoder CLI（下一步）。

> 这一步必须先做：Sites 的托管限制会决定 `site/` 是单页还是多页；
> 不要等页面做完才发现发布入口不可用。

## 2. 安装 Qoder CLI（仅当 IDE 没有 Sites 入口）

官方安装页（任选其一，按你的网络可访问的域名）：

- `https://docs.qoder.cn/cli/installation`
- `https://docs.qoder.com/zh/cli/installation`

方式二选一：

- **官方安装脚本**（以安装页为准）
- **npm**：搜索结果显示包名为 `@qoder-ai/qodercli`；安装前先确认官方页面上的包名与版本，不要凭记忆执行。

安装后验证：

```bash
qoder --version
qoder --help
```

> 若 `qoder` 仍不在 PATH：检查 npm 全局前缀 `C:\Users\wwwzk\AppData\Roaming\npm` 是否在 PATH；
> 或使用安装脚本给出的绝对路径。
> 登录需要在终端里完成（会打开浏览器），必须由你本人操作。

## 3. 发布 hello 站（关键路径冒烟）

1. 建一个空目录 `qoder-hello/`，放一个 `index.html`（内容随意）。
2. 用 Qoder CN 的 Sites 流程或 CLI 发布。
3. 用手机（不要只用本机浏览器）打开公网 URL。
4. 截图：发布成功页、公网 URL、手机打开页。

**只有这一步通过，才继续做演示站。** 失败则记录报错原文，先解决发布链路。

## 4. 构建并发布演示站

在仓库根执行：

```bash
.venv/Scripts/python.exe scripts/build_demo_site.py --now 2026-11-27T21:00:00+08:00
.venv/Scripts/python.exe scripts/verify_demo_site.py
```

产物：

```text
site/
├── index.html
├── assets/tex-svg.js
├── data/demo.json
├── manifest.json
└── packs/demo-sampling.html
    packs/demo-aliasing.html
    packs/demo-reconstruction.html
```

发布参数（已实测）：

- `projectRoot` 保持**仓库根**，`webDirectory` 填 `site`。
- `webDirectory` 不能是 `.`；也不要把 `projectRoot` 选成 `site/`，那样还得再套一层 `dist/`。
- 多文件与子目录是原生支持的（单文件上限 50 MiB、总量 450 MiB、扫描 1 万文件）。本项目 10 个文件、最大 2.2 MB，不需要"单文件托管"兜底方案。
- 新站默认 `private`，发布成功后再单独把访问策略改成 `public`；顺序做反会拿到一个匿名打不开的地址。
- 站点地址以 `prepare_site` / `publish_site` 返回的 `host` 为准，不要预设域名形态。

发布后检查：

- 公网 URL 打开是落地页（目录索引已关闭，`/packs/` 会回落到落地页而不是列目录）
- `#/today` 能翻牌、自评、显示下次复习
- `packs/*.html` 能打开，公式渲染正常
- 手机 390×844 无横向滚动
- 控制台无 404 / JS 报错（Sites 会向响应注入一段 watermark 脚本，属正常）

## 5. 留痕（作品帖需要）

按顺序截图并归档到 `docs/competition/evidence/`（本地，不提交真实课程内容）：

1. Qoder CN 中创建/打开项目的界面
2. Sites 发布成功界面
3. 公网 URL 手机首屏
4. 五步演示的 5 张截图
5. `--check` 输出截图
6. `pytest` 全绿截图（1573 passed, 8 skipped）
7. 作品帖发布成功页

作品帖里如实写分工：

> 复习引擎抽离、样课数据与构建脚本在 Claude Code 中完成；演示站整合、
> Qoder Sites 发布与线上验收在 Qoder CN 中完成。

## 6. 常见故障

| 现象 | 处理 |
|---|---|
| 官方文档打不开 / 解析到 198.18.x | 代理 TUN 劫持；按全局规则给 `qoder.cn` / `qoder.com` 加直连，或临时关闭 TUN |
| `qoder` 不在 PATH | 检查 npm 全局前缀与 PATH；或用安装脚本的绝对路径 |
| 发布后是目录列表 | 站点根目录指错；应指向 `site/`，入口 `index.html` |
| 页面 404 但本机正常 | 大小写/相对路径；Sites 区分大小写，确认 `packs/`、`assets/` 路径 |
| 手机排版溢出 | 检查 390×844 视口；`verify_demo_site.py --playwright` 会报横向溢出 |
| 公网页面空白 | 看控制台是否 CSP/脚本 404；MathJax 缺失不应导致空白 |

## 7. 提交前 30 分钟清单

- [ ] 公网 URL 手机可打开
- [ ] 五步演示 ≤3 分钟
- [ ] 离线题包链接可打开
- [ ] 作品帖六段齐全（用途 / 五步 / Qoder 过程 / 链接）
- [ ] 仓库链接可访问（私有库需给评委访问方式，或临时公开）
- [ ] 截图与视频已上传
- [ ] 18:00 前发帖
