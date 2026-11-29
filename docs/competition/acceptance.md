# 比赛验收清单（2026 Qoder 高校创造力大赛）

> 目标：在 2026-11-30 18:00 前，用可复现的证据证明：公网演示可用、五步可在 3 分钟内走完、站点零外部依赖、题包来自真实引擎、工程证据可查、论坛帖完整。
>
> 关联：[demo-contract.md](demo-contract.md) · [forum-post.md](forum-post.md) · [forum-post-tianchi-final.md](forum-post-tianchi-final.md)（可直接粘贴） · [PROJECT-MAP.md](../PROJECT-MAP.md) · [GAP-ANALYSIS.md](../GAP-ANALYSIS.md)

## 0. 时间冻结点

| 时间 | 动作 | 负责人 |
|---|---|---|
| 11-27 ~ 11-28 | 构建 `site/`，部署 Qoder Sites，拿到公网 URL | 作者 |
| 11-29 18:00 | 内容与代码冻结；之后只修阻断问题 | 作者 |
| 11-30 12:00 | 公网 + 真机蜂窝网络复验；截图定稿 | 作者 |
| 11-30 17:00 | 提交论坛帖与材料；保存提交回执 | 作者 |
| 11-30 18:00 | 大赛截止 | — |

留 1 小时缓冲，不把提交压到 18:00。

> **交付基线（2026-11-28）**：线上版本 https://studyhack-review-studio-5dgujzq4080.qoder.zone 是唯一交付基线；本地 `site/` 仅供重建参考，与线上可能存在差异，不得用于覆盖当前部署。页脚生成时间为提交前冻结的快照时间。

## 1. 大赛 DoD

| # | 项 | 判定标准 | 证据 | 状态 |
|---|---|---|---|---|
| D1 | 公网可访问 | Qoder Sites URL 在未登录窗口返回 200；手机蜂窝网络可打开；无登录/邀请码 | URL + 截图 01 | [x] 未登录 200 + 真机蜂窝 5G 已验（作者实测，截图 01/02/07） |
| D2 | 五步 ≤3 分钟 | 从落地页到打印预览 ≤180 秒；五步无死路 | 秒表记录 + 截图 01–05 | [~] 作者复测与预期相近，约 3 分钟；精确秒数未提供 |
| D3 | 零外部依赖 | 无 CDN、外链字体、分析脚本；Network 面板全部同源；题包页单文件可离线打开 | Network 截图 + 离线打开记录 | [x] 截图 09 已核：禁用缓存刷新后仅 2 条同源 200 请求；题包离线打开由作者实测 |
| D4 | 真实引擎产物 | `site/manifest.json` 的 engine 为 `deeptutor-review 1.7.3`、tools 20；题包页由 `ReviewService.export()` 生成；无手写假题包 | manifest + 构建日志 + 抽查 pack HTML | [x] manifest 已核 |
| D5 | 工程证据 | `--check` 输出、1573 passed / 8 skipped、20 工具、SQLite v9 可在工程页/仓库复核 | 截图 06 + 仓库链接 | [x] 数据已验，截图 06 已接 |
| D6 | 论坛帖 | 六节齐全：自我介绍 / 作品是什么 / 为什么做 / 五步使用 / 技术与 Qoder 开发过程 / 链接与证据 | 论坛帖链接 + 线上复核 | [x] 已通过复核；1–6 节齐全，线上 14 张图全部加载、0 裂图，占位符 0 处，三处叙事新版已确认 |

任一项失败 = 不提交，先修复。

## 2. 自动 / 半自动 smoke

### 2.1 本地起站

```bash
python scripts/build_demo_site.py
python -m http.server 8765 --directory site
```

`http.server` 会阻塞，放在另一个终端；验收完按 Ctrl+C。默认构建输出 `site/`，隔离数据在 `demo-home/`。构建失败时先修构建脚本或样课，**不要手改 `site/`**。

### 2.2 检查表

| # | 检查 | 方法 | 通过标准 |
|---|---|---|---|
| A1 | 今日队列非空 | 打开 `#/today`；或运行下方 A1 命令 | 6 题，进度 1/6 |
| A2 | 首题答案隐藏 | 检查页面可见文本与 DOM | 答案、解析不可见 |
| A3 | 揭示可用 | 点“显示答案” | 答案与解析出现；三档自评按钮出现 |
| A4 | 自评写入 | 点“会了”；DevTools → Application → Local Storage | 键 `studyhack-demo:v1:<id>`，值含 `"rating":"good"` |
| A5 | 刷新后恢复 | F5 | 已评分题目的状态与计数恢复，不丢失 |
| A6 | 下次复习日期 | 对比 `site/data/demo.json` 的 `next_review.good` | 页面日期/文案一致；无 `NaN`、`undefined` |
| A7 | 完成页 | 做完 6 题 | good + hard + again = 6；弱项 ≤5；“重新开始”只清 demo 键 |
| A8 | 题包链接 200 | 运行 A8 命令 | 200（首次）；页面含题干 |
| A9 | 无控制台错误 | DevTools → Console | 无 error；允许 MathJax 的 info/warning；无失败请求 |
| A10 | 无第三方请求 | DevTools → Network，Disable cache，刷新 | 全部同源；无 CDN、外链字体、分析脚本 |
| A11 | 题包离线 | 保存 pack HTML；断网；用 `file://` 打开 | 题干/选项/解析可读；公式渲染或保留可读的 `$...$` |
| A12 | 390×844 | DevTools 设备工具栏，iPhone 12/13/14 尺寸 | `scrollWidth <= innerWidth`；按钮 ≥44px；无横向滚动 |
| A13 | 工程页真实 | 打开 `#/engineering`；读 `site/manifest.json` | 版本 1.7.3、20 工具、1573/8、`--check` 文本存在 |
| A14 | 无真实数据 | 检查 `site/`；读 `data/demo.json` | 无 `review.sqlite3`；无真实课程名、个人信息、API key |

A1 命令：

```bash
python -I -c "import json; d=json.load(open('site/data/demo.json', encoding='utf-8')); print(len(d['today']['items']), len(d['packs']))"
```

期望输出 `6 3`。

A8 命令（先列出 pack 文件，再逐个检查）：

```bash
python -I -c "import json; print([p['file'] for p in json.load(open('site/data/demo.json', encoding='utf-8'))['packs']])"
curl -s -o /dev/null -w "%{http_code}\n" "http://127.0.0.1:8765/packs/<spec_id>.html"
```

期望 `200`。公网复验把 `127.0.0.1:8765` 换成 Qoder Sites 的 URL。

A4/A7 的浏览器控制台检查：

```js
Object.keys(localStorage).filter(k => k.startsWith('studyhack-demo:v1:'))
```

A12 的浏览器控制台检查：

```js
document.documentElement.scrollWidth <= window.innerWidth
```

## 3. 手机人工验收 + 截图

### 3.1 设备与网络

- 390×844 视口（DevTools）+ 一台真机（iOS Safari 或 Android Chrome）。
- 真机用蜂窝网络，不用校园 Wi-Fi；关闭代理/VPN，避免“本机通、公网不通”的假绿。
- 未登录、无痕窗口；不安装任何证书或插件。

### 3.2 手工清单

- [x] 首屏 3 秒内看到今日数字，不依赖 MathJax。（作者真机 + 390×844 实测）
- [x] 五步全程拇指可完成；按钮 ≥44px；不误触。（作者真机实测）
- [x] 揭示前看不到答案；揭示后解析可读，公式渲染或保留 `$...$` 回退。（截图 02/03）
- [x] 在不同题上分别试三档自评，日期文案合理；刷新后状态保留。（作者实测 + 自动化复验）
- [x] 完成页计数/弱项可见；“重新开始”只清演示数据。（截图 04）
- [x] 题包页可打开；打印预览不截断公式、选项或解析。（截图 05）
- [x] 保存题包到本地，飞行模式打开，内容可读。（作者实测）
- [x] 无横向滚动；横屏不崩（可选）。（390×844 与真机实测）
- [x] 真机蜂窝网络下 URL 可打开；无混合内容警告。（作者 5G 实测）

### 3.3 必需截图

| 编号 | 内容 | 要求 |
|---|---|---|
| 01 | 落地页 | 今天 6 题 / 3 个题包 / 约 8 分钟 |
| 02 | 首题 | 答案与解析隐藏 |
| 03 | 揭示 + 自评 | 三档按钮 + 下次复习日期 |
| 04 | 完成页 | 三档计数 + 弱项概念 |
| 05 | 题包打印 | 单文件题包页 + 打印预览 |
| 06 | 工程页 | 版本 / 20 工具 / 测试 / `--check` |
| 07 | 手机 390×844 | 五步之一或完成页，无横向滚动 |
| 08 | Qoder 证据 | 会话截图与部署记录（建议） |
| 09 | Network 同源证据 | 禁用缓存刷新；仅同源请求；无第三方资源 |

截图建议放在 `docs/competition/screenshots/`，文件名与编号一致。上传前确认不含个人信息、API key、真实课程材料。

## 4. 提交清单（11-30 18:00）

- [x] 天池实名与阿里云大学生认证已完成。（作者确认）
- [x] 公网 URL 已填入 `README.md` 顶部和 `forum-post.md` 第 4、6 节。
- [x] URL 在无痕窗口 + 手机蜂窝网络均返回 200；不是 `localhost` 或内网 IP。（无痕/未登录上下文已验证 200，真机蜂窝 5G 作者实测）
- [~] 五步计时 ≤3 分钟；作者复测与预期相近，约 3 分钟，精确秒数未提供。
- [x] 论坛帖已提交天池并通过复核；六节齐全，线上 14 张图全部加载、0 裂图，占位符 0 处，三处叙事新版已确认。
- [x] GitHub 仓库可访问（公开，或给评委邀请）；README 顶部有比赛段。（已转 public，匿名访问 200）
- [x] Qoder 证据位全部替换：会话截图 1–3、部署记录（actionId/siteId）、修复 commit `ce87487`。
- [x] `site/manifest.json` 与 `--check` 输出一致；测试数 1573/8。（2026-11-28 复核：1573 passed / 8 skipped、20 工具、`--check` 脱敏）
- [x] 天池终稿 `forum-post-tianchi-final.md` 已生成；10 张图片已上传天池图床，正文 12 处引用在编辑器预览中全部加载，无「待填/待补」。
- [x] 视频（可选）：不提交。
- [x] 提交回执截图已保存：`screenshots/tianchi-post-receipt.png`；帖子发布时间 2026-11-28 23:05:58。
- [x] 提交后冻结 URL（2026-11-28）：公网演示与帖子链接已核；如必须重新部署，重跑第 2 节 smoke 并更新帖子。

建议 17:00 前提交，留 1 小时处理验证码、审核或网络问题。

## 5. 明确不做（not in scope）

| 项 | 为什么不做 | 现在怎么处理 |
|---|---|---|
| 真实 48 包 / 270 题迁移或上传 | 真实课程材料与学习记录不适合公开；体积、隐私、版权都不合适 | 演示用自编样课；真实库留在本机 |
| PDF/PPT 入库 | 解析链留在 DeepTutor 仓外；当前只支持 `.md` / `.markdown` / `.txt`；是缺口分析的 P0 | 演示不生成；论坛帖明确写限制 |
| 概念粒度细化 | 演示样课只做少量概念标注，未对真实课程做细粒度概念拆分与前置关系 | 不宣称细粒度掌握度；弱项按现有概念 |
| 包改名（`deeptutor` → `studyhack`） | `deeptutor` 顶层命名空间承载既有题包兼容；改名会破坏数据与工具兼容 | 只新增 `studyhack-review-mcp` 命令别名；包名不变 |

同一批边界：不做自动判分（评分权归学习者）、不做多租户/云同步（单租户、单机）、不做离线评分回传（已知 P0，演示只写 `localStorage`）。这些都不在比赛演示的交付范围内，不在论坛帖里说成已完成。

## 6. 失败预案

| 症状 | 先做什么 | 不要做什么 |
|---|---|---|
| `build_demo_site.py` 失败 | 看 traceback；确认样课、模板、依赖；修构建脚本后重跑 | 不手改 `site/`；不把旧产物当新构建 |
| Qoder Sites 部署失败 | 保留构建日志；重试；查静态路径与大小写；联系主办方 | 不临时换托管而不说明 |
| 公网 URL 404/空白 | 查 `index.html` 是否在根；查相对路径；查文件名大小写 | 不用 `localhost` 截图冒充公网 |
| 公式不渲染 | 确认 `assets/tex-svg.js` 同源可加载；接受原始 `$...$` 回退 | 不引 CDN 救急（违反零外部依赖） |
| 五步超 3 分钟 | 删动画、缩短文案、减少解释 | 不删步骤或跳过自评 |
| 手机排版崩 | 先修 390×844；查横向滚动源 | 不靠缩小字体硬塞 |
| 时间不够 | 保五步、工程页、论坛帖；视频可放弃 | 不提交未验证的 URL |

## 7. 验收记录

| 日期 | 验收人 | URL | 五步秒数 | 结果 | 备注 |
|---|---|---|---|---|---|
| 2026-11-28 | 助手（自动化） | https://studyhack-review-studio-5dgujzq4080.qoder.zone | 未计时 | 发布 + 静态/路由通过 | 未登录隔离上下文 200；`#/today` 揭示→自评→`localStorage` 写入正常；三题包页 200 且公式渲染；390×844 无横向溢出；控制台无 JS 报错（题包页有 6 条缺 id/name 的无障碍提示）。真机蜂窝与五步计时未做。 |
| 2026-11-28 | 作者（真机 + 模拟器） | 同上 | 通过（未记数值） | 真机蜂窝 5G 可打开；五步走完；7 截图定稿；论坛帖提交天池（后续通过复核） | 01/02/07 为真机蜂窝，03–06 为 390×844 模拟器视口（Playwright + 系统 Chrome 自截）；帖子 https://tianchi.aliyun.com/forum/post/1113089 |
| 2026-11-28 | 助手（自动化） | 天池新建帖编辑页 | — | 终稿图片复验通过 | `forum-post-tianchi-final.md` 已载入空白编辑页；10 个天池图床 URL 均返回 200 `image/jpeg`，12 处图片引用全部加载；未点击发布。 |
| 2026-11-28 | 线上复核 | https://tianchi.aliyun.com/forum/post/1113089 | — | 已通过复核 | 14 张图全部加载、0 裂图；占位符 0 处；1–6 节齐全；三处叙事新版确认；控制台 4 个错误均来自天池自身，无图片 401 或资源失败。 |
| 2026-11-28 | 发布回执 | https://tianchi.aliyun.com/forum/post/1113089 | 约 3 分钟（作者复测） | 回执截图已保存 | `screenshots/tianchi-post-receipt.png`；页面显示发布时间 2026-11-28 23:05:58；五步精确秒数未提供。 |
| 2026-11-28 | 助手（自动化） | https://studyhack-review-studio-5dgujzq4080.qoder.zone/#/today | — | Network 同源复验通过 | `screenshots/09-network.png`；DevTools Network 禁用缓存并刷新，仅文档与 `assets/tex-svg.js` 两条同源 200 请求，无第三方请求。 |

签名/日期：____________________
