# OpenMausBot 本地更改集合与补丁台账 (Local Patchset Ledger)

> 本台账为唯一人工维护的权威变更台账，由后勤部门「拓维」（OpenMausBot 拓展开发专员）持续维护，统一记录我们在官方 OpenMausBot 之上维护的全部本地修复、界面增强、定制补丁、归档文件与回退入口。
>
> - **当前基准版本**：OpenMausBot `v0.1.181`（commit `4556df2`）
> - **机器可读清单**：[openmausbot-patches/manifest.json](openmausbot-patches/manifest.json)
> - **维护规范与脚本目录**：[openmausbot-patches/README.md](openmausbot-patches/README.md) · [RELEASE_PROMOTION_SOP.md](openmausbot-patches/docs/RELEASE_PROMOTION_SOP.md) · [apply-patches.sh](openmausbot-patches/scripts/apply-patches.sh) · [build-release-candidate.sh](openmausbot-patches/scripts/build-release-candidate.sh) · [promote-desktop.py](openmausbot-patches/scripts/promote-desktop.py) · [build-local-update.sh](openmausbot-patches/scripts/build-local-update.sh) · [apply-local-update.py](openmausbot-patches/scripts/apply-local-update.py) · [auto-update-watcher.py](openmausbot-patches/scripts/auto-update-watcher.py) · [rebuild-sandbox.sh](openmausbot-patches/scripts/rebuild-sandbox.sh) · [seed-sandbox-data.mjs](openmausbot-patches/scripts/seed-sandbox-data.mjs)
> - **当前本机正式版（`/Applications/OpenMausBot.app`）已装补丁**：`PATCH-001`–`032`（`CDHash=fa07c35e7ff4a7b57b3df5225360e3e97508568e`，由 `auto-update-watcher.py` 于 2026-11-29 04:28 闲时自动原子实装）
> - **最新免重签本地热更新包（不触动 `.app`、不重签）**：`openmausbot-patches/updates/v0.1.181-hotupdate-063/`（`patchLevel=63`，由 12 份正交专题补丁 `TOPIC-01`–`TOPIC-12` 从纯净基线 `4556df2` 零死重构建，涵盖 `PATCH-001`–`063` 全部有效变更，含 35 文件瘦身服务端包与全量 `serverFilesSha256` 校验）
> - **最新深度签名桌面候选 `.app`（含 `PATCH-031` 拍平多窗口 Electron 壳 + `PATCH-001`–`032` 全量能力）**：`openmausbot-patches/releases/v0.1.181-patchset-001-032/`（已由监控脚本自动装机）
> - **长期隔离测试版沙盒（免重构热更新模式，可与正式版并行运行）**：[openmausbot-sandbox/README.md](openmausbot-sandbox/README.md) · 源码目录 `openmausbot-sandbox/sandbox-src/`（当前 `HEAD=1c0d133`，已加载 `PATCH-001`–`047` / `TOPIC-01`–`11`，Vite HMR `15199` + 直跑 TS 后端 `18799`）
> - **官方 `0.1.181` 备份位置（已迁移固化并严格验签，`TeamIdentifier=993D98NH4J`，`CDHash=d2021f8eb8c39b431474308477bd054a8348821e`）**：`openmausbot-patches/official/OpenMausBot-0.1.181-official.app`
> - **历史线性补丁归档（`0001`–`0044`，完整保留只读溯源）**：`openmausbot-patches/archive/linear-0001-0044/`（与当前 11 份正交专题补丁 `TOPIC-01`–`11` 经 Git 树哈希 `9fe068e304df9255e7bd333fb623c207cd552204` 逐字节等价验证）

---

## 补丁总览 (Patchset Overview)

| 编号 | 补丁名称 / 标识 | 类别 | 涉及模块 / 路径 | 上游 PR / 来源 | 状态 | 补丁文件 | 变基 / 退役策略 |
|---|---|---|---|---|---|---|---|
| `PATCH-001` | Antigravity CLI 55 KB MCP 工具预算修复（Gemini #7578） | Bugfix / 上游向后移植 | `server/drivers/*`, `server/routes/own-mcp-http*`, `server/tool-list-budget.ts`, `server/advertised-schema.ts` 等 22 文件 | [PR #7578](https://github.com/milind-soni/OpenMausBot/pull/7578) (`09a4d73c`) | 已应用 (`applied`) | `openmausbot-patches/patches/0001-antigravity-cli-tool-budget-7578.v0.1.181.patch` | 官方发布含 `#7578` 的版本后恢复官方版升级并退役本补丁 |
| `PATCH-002` | 右侧栏文件夹目录浏览与文件打开/编辑（基础 IDE MVP） | Feature / 界面与工程拓展 | `server/workspace-explorer.ts`, `server/routes/workspace-explorer.ts`, `server/request-auth.ts`, `server/index.ts`, `src/components/WorkspaceExplorer.tsx`, `src/components/ComputerFilesPane.tsx`, `src/lib/computer-panel-view.ts` 等 15 文件 | 内部需求（王亦梁，参考 Codex Desktop） | 已应用 (`applied`) | `openmausbot-patches/patches/0002-right-sidebar-workspace-explorer.patch` | 独立补丁队列维护；官方大版本升级时在新 tag 上 `rebase` 验证，若官方推出同等能力经确认后退役 |
| `PATCH-003` | Antigravity CLI 全会话工具预算扩展（纳管本机电脑/容器/连接器/门控与远程代理） | Bugfix / 本地根治加固 | `server/tool-list-budget.ts`, `server/drivers/own-mcp-session-budget.ts`, `server/mcp-tool-schema.ts`, `server/mcp-bridge.ts`, `server/connector-proxy.ts`, `server/mcp-gate.ts`, `server/mcp-remote-proxy.ts` 等 13 文件 | 内部根治（王亦梁，基于 `PATCH-001` 实测缺口） | 已应用 (`applied`) | `openmausbot-patches/patches/0003-antigravity-full-session-tool-budget.patch` | 依赖 `PATCH-001`；若上游将本机电脑/连接器与严格 schema 扁平化纳入 55 KB 预算后核对退役，否则随新版重基保留 |
| `PATCH-004` | 右侧栏 IDE 灵活布局与可调分栏（默认内容左·目录右、左/右/上/下切换与一键对调） | Feature / 界面体验增强 | `src/lib/workspace-explorer.ts`, `src/components/WorkspaceExplorer.tsx`, `src/components/ComputerFilesPane.tsx` 等 5 文件 | 内部需求（王亦梁，基于隔离沙盒实测反馈） | 已应用 (`applied`) | `openmausbot-patches/patches/0004-workspace-explorer-flexible-layout.patch` | 依赖 `PATCH-002`；若上游提供同等可自定义 IDE 布局能力后随 `PATCH-002` 核对退役 |
| `PATCH-005` | 右侧栏 IDE 现代化视觉升级（2×2 示意图、皮肤自校准文件图标、缩进参考线、面包屑与 Zed 状态栏） | Feature / 界面视觉升级 | `src/components/WorkspaceExplorer.tsx`, `src/components/ComputerFilesPane.tsx` 等 2 文件 | 内部需求（王亦梁，升级 IDE 现代风格并切为沙盒免重构热更新） | 已应用 (`applied`) | `openmausbot-patches/patches/0005-workspace-explorer-modern-ui.patch` | 依赖 `PATCH-002` 与 `PATCH-004`；随前序补丁统一评估退役 |
| `PATCH-006` | 右侧栏 IDE 极简扁平去框优化（参考 Cursor 界面，取消嵌套圆角卡片、胶囊标签与多组按钮边框） | Feature / 界面视觉精简 | `src/components/WorkspaceExplorer.tsx`, `src/components/ComputerFilesPane.tsx` 等 2 文件 | 内部需求（王亦梁，对照 Cursor 界面精简杂乱圆角框） | 已应用 (`applied`) | `openmausbot-patches/patches/0006-workspace-explorer-cursor-flat-ui.patch` | 依赖 `PATCH-002`、`PATCH-004`、`PATCH-005`；随前序补丁统一评估退役 |
| `PATCH-007` | 统一文件点击直达右侧栏文件视图（弃用旧预览入口，支持跨目录自动切根打开） | Feature / 文件交互收口 | `src/lib/workspace-explorer-open.ts`, `src/components/HtmlFilePreview.tsx`, `src/components/TableFilePreview.tsx`, `src/components/ChatMarkdown.tsx`, `src/components/AttachmentPreview.tsx`, `src/components/AttachmentGallery.tsx`, `src/components/bot-panel/LibraryTab.tsx`, `src/components/ComputerPanel.tsx`, `src/components/ComputerFilesPane.tsx`, `src/components/WorkspaceExplorer.tsx` 等 12 文件 | 内部需求（王亦梁，基于已安装 `001–006` 正式版局部收口） | 已应用 (`applied`) | `openmausbot-patches/patches/0007-workspace-explorer-unified-file-open.patch` | 依赖 `PATCH-002`、`PATCH-004`、`PATCH-005`、`PATCH-006`；随前序右侧栏 IDE 补丁统一评估退役 |
| `PATCH-008` | 本地免重签热更新加载器（`~/.openmausbot/local-updates/` 版本隔离与 SHA-256 校验） | Infra / 更新机制演进 | `scripts/desktop-server-entry.mjs`, `scripts/desktop-server-entry.test.ts`（配套 `build-local-update.sh` / `apply-local-update.py`） | 内部需求（王亦梁，避免每次局部更新重新签名导致权限重置） | 已应用 (`applied`) | `openmausbot-patches/patches/0008-local-hot-update-loader.patch` | 按 `OMB_APP_VERSION` 自动隔离，官方升级新版自动跳过旧热更新包 |
| `PATCH-009` | 对话历史滚动防跳动修复（可视行以上异步高度变化补偿、`settleScroll` 不抢向下滚动、历史分页转圈帧保锚） | Bugfix / 对话体验修复 | `src/lib/transcript-follow.ts`, `src/hooks/use-transcript-viewport.ts`, `src/hooks/use-transcript-viewport.test.ts` | 内部问题反馈（王亦梁，滑动对话历史偶发突然跳动） | 就绪待热更新 (`ready`，已并入 `v0.1.181-hotupdate-010-011`) | `openmausbot-patches/patches/0009-chat-scroll-jump-stabilization.patch` | 若上游修复对话历史滚动锚定与 `settleScroll` 抢占后退役 |
| `PATCH-010` | 右侧栏 IDE `⌘L`（`Ctrl+L`）将选中内容加入对话并自动聚焦输入框 | Feature / IDE 与对话联动 | `src/lib/drafts.ts`, `src/lib/workspace-explorer-selection.ts`, `src/components/Composer.tsx`, `src/components/WorkspaceExplorer.tsx` 等 6 文件 | 内部需求（王亦梁，IDE 选区一键引用进对话） | 就绪待热更新 (`ready`，免重签热更新包 `v0.1.181-hotupdate-010-011`) | `openmausbot-patches/patches/0010-workspace-explorer-cmd-l-add-to-chat.patch` | 随右侧栏 IDE 系列补丁维护，上游具备同等能力后核验退役 |
| `PATCH-011` | 扁平化机器人可折叠分组标签页 + 修复 `main` 等会话误切出标签页退回单页问题 | Feature & Bugfix / 标签页架构升级 | `src/components/thread-tab-groups.ts`, `src/components/HeaderThreadTabs.tsx`, `src/styles.css` 等 5 文件 | 内部需求（王亦梁，标签页按机器人分组折叠并扁平化） | 已热更新生效 (`applied`，由 `PATCH-013` 进一步解耦) | `openmausbot-patches/patches/0011-flat-bot-grouped-thread-tabs.patch` | 若上游官方支持机器人分组扁平标签页并修复 `main` 切出问题后退役 |
| `PATCH-012` | 对话历史滚动防回跳底部加固（macOS 悬浮滚动条/非滚轮上滑立即解绑 + 阻断零增量触控板与收缩误锁底） | Bugfix / 对话滚动根治 | `src/hooks/use-transcript-viewport.ts`, `src/hooks/use-transcript-viewport.test.ts` | 内部实测反馈（王亦梁，滑动仍易跳回最近一条消息） | 就绪待热更新 (`ready`，纯 UI 热更新 `v0.1.181-hotupdate-012-014`) | `openmausbot-patches/patches/0012-chat-scroll-release-on-upward-scroll.patch` | 随 `PATCH-009` 统一对照上游滚动修复评估退役 |
| `PATCH-013` | 标签页真正逻辑扁平化与状态解耦（去特殊对象，纯布尔选中态 + 不变拓扑序 + 独立每机器人展开布尔） | Refactor & UX / 标签页正交解耦 | `src/components/thread-tab-groups.ts`, `src/components/HeaderThreadTabs.tsx` 等 4 文件 | 内部实测反馈（王亦梁，点击其他机器人标签触发全局重排） | 就绪待热更新 (`ready`，纯 UI 热更新 `v0.1.181-hotupdate-012-014`) | `openmausbot-patches/patches/0013-flat-tabs-selection-decoupled.patch` | 随 `PATCH-011` 统一评估退役 |
| `PATCH-014` | 收件箱对话直跳标签页 + 标签栏统一分页视图（无独立收件箱侧栏状态，支持 `⌥+点击` 分屏与左右互换） | Feature & UX / 收件箱与分屏统一 | `src/lib/room-feed.ts`, `src/components/inbox/InboxPanel.tsx`, `src/components/inbox/InboxActive.tsx`, `src/state/store.tsx`, `src/components/HeaderThreadTabs.tsx`, `src/components/ForkPanel.tsx`, `src/styles.css` 等 10 文件 | 内部需求（王亦梁，收件箱直跳标签页并支持统一分页视图） | 已热更新 (`applied`，由 `PATCH-015` 修复崩溃与补充右键菜单) | `openmausbot-patches/patches/0014-inbox-direct-tabs-and-split-view.patch` | 随 `PATCH-011` / `PATCH-013` 统一评估退役 |
| `PATCH-015` | 修复分屏点击报错、消除标签条横向滑动卡顿/截断、新增右键标签页分页菜单 | Bugfix & UX / 标签页稳定性与右键菜单 | `src/components/HeaderThreadTabs.tsx`, `src/components/thread-tab-motion.ts`, `src/styles.css`, `src/components/HeaderThreadTabs.dom.test.ts` | 内部实测反馈（王亦梁，标签页滑动卡顿、点击分页报错、右键分页） | 就绪待热更新 (`ready`，纯 UI 热更新 `v0.1.181-hotupdate-015`) | `openmausbot-patches/patches/0015-tabs-smooth-scroll-split-fix-and-context-menu.patch` | 随标签页系列补丁统一评估退役 |
| `PATCH-016` | 根治对话滑动期间围绕用户/Agent 消息展开与收起状态的抖动和跳转 | Bugfix / 对话滚动与折叠稳定性 | `src/lib/transcript-expansion.ts`, `src/lib/transcript-follow.ts`, `src/lib/activity-runs.ts`, `src/hooks/use-transcript-viewport.ts`, `src/components/ChatView.tsx`, `src/components/GroupView.tsx`, `src/components/RoomTextMessage.tsx`, `src/components/TurnNarrationRun.tsx`, `src/components/ActivityRun.tsx`, `src/components/ToolActivity.tsx`, `src/components/AttachmentGallery.tsx` 等 14 文件 | 内部实测反馈（王亦梁，滑动仍出现以消息展开/收起为核心的抖动与跳转） | 已并入 `PATCH-017` 架构简化 (`ready`) | `openmausbot-patches/patches/0016-transcript-expand-collapse-scroll-stability.patch` | 随 `PATCH-009` / `PATCH-012` / `PATCH-017` 统一评估退役 |
| `PATCH-017` | 历史会话滚动与展开/折叠链条架构简化（子元素真实盒测高 + 原生 CSS 滚动锚定 + 拆除 JS 重写与重叠窗口步进） | Refactor & Bugfix / 对话滚动架构简化 | `src/lib/transcript-follow.ts`, `src/hooks/use-transcript-viewport.ts`, `src/components/ChatView.tsx`, `src/components/GroupView.tsx`, `src/components/TurnNarrationRun.tsx`, `src/components/ActivityRun.tsx` 等 8 文件 | 内部架构简化要求（王亦梁，用清晰逻辑简化历史展开/折叠与滚动链条让其自然运行） | 已热更新生效 (`ready`) | `openmausbot-patches/patches/0017-simplify-transcript-scroll-and-native-anchoring.patch` | 随对话滚动系列补丁统一评估退役 |
| `PATCH-018` | 分页标准化：统一标签栏双标签页平等并排工作区 + 取消收件箱独立单页对话设计 | Feature & Refactor / 双标签页分屏标准化 | `src/components/SplitTabWorkspace.tsx`, `src/components/HeaderThreadTabs.tsx`, `src/components/ChatView.tsx`, `src/components/ChatMoreMenu.tsx`, `src/components/HandoffExchange.tsx`, `src/components/thread-cycle.ts`, `src/components/inbox/*`, `src/state/fork-panel.ts`, `src/state/store.tsx`, `src/state/new-chat.ts`, `src/App.tsx`, `src/styles.css` 等 18 文件 | 内部需求（王亦梁，将分页直接变成当前标签页项的并排双标签页呈示，取消原收件箱独立单页对话设计） | 已热更新生效 (`ready`) | `openmausbot-patches/patches/0018-standardized-dual-tab-split-workspace.patch` | 随标签页系列补丁统一评估退役 |
| `PATCH-019` | 右侧栏文件 IDE 目录树自动展开并滚动定位到当前文件（Auto-Reveal） | Feature / IDE 体验增强 | `src/lib/workspace-explorer.ts`, `src/components/WorkspaceExplorer.tsx`, `src/components/WorkspaceExplorer.test.ts` | 内部需求（王亦梁，文件 IDE 视图时目录视图同步展开定位到对应文件） | 已热更新生效 (`ready`，纯 UI 热更新 `v0.1.181-hotupdate-019`) | `openmausbot-patches/patches/0019-workspace-explorer-auto-reveal-in-tree.patch` | 随右侧栏 IDE 系列补丁统一评估退役 |
| `PATCH-020` | 分屏工作区双栏各自保有独立标签条（左分页 + 侧边页双独立 `HeaderThreadTabs`） | Feature & Refactor / 侧边页独立标签条 | `src/components/SplitTabWorkspace.tsx`, `src/components/HeaderThreadTabs.tsx`, `src/components/thread-tab-groups.ts`, `src/components/ChatView.tsx`, `src/components/thread-cycle.ts`, `src/state/fork-panel.ts`, `src/state/store.tsx`, `src/styles.css` 等 11 文件 | 内部实测反馈（王亦梁，侧边页应保有自己的独立标签条） | 已并入 `v0.1.181-hotupdate-021` (`ready`) | `openmausbot-patches/patches/0020-split-pane-independent-tab-strips.patch` | 随 `PATCH-018` 与标签页系列补丁统一评估退役 |
| `PATCH-021` | 取消对话列表底部跟底锁定特殊状态，仅保留普通直达底部按钮 | Refactor & UX / 消除特殊跟底态 | `src/hooks/use-transcript-viewport.ts`, `src/hooks/use-transcript-viewport.test.ts`, `src/components/ChatView.tsx`, `src/components/GroupView.tsx` | 内部需求（王亦梁，取消拉到底部的特殊跟底状态，只留普通点击下拉到底部按钮） | 已热更新生效 (`ready`，纯 UI 热更新 `v0.1.181-hotupdate-021`) | `openmausbot-patches/patches/0021-remove-sticky-bottom-follow-mode.patch` | 随对话滚动系列补丁统一评估退役 |
| `PATCH-022` | 对话视口稳定三不变式：真实块盒 + 逻辑原子 Turn + 上下文压缩持久化与点击原位钉锚 | Feature & Bugfix / 视口稳定算法 | `src/lib/transcript-stability.ts`, `src/lib/activity-runs.ts`, `src/components/DigestChip.tsx`, `src/components/ToolActivity.tsx`, `src/components/ActivityRun.tsx`, `src/components/TurnNarrationRun.tsx`, `src/components/ChatView.tsx`, `src/components/GroupView.tsx`, `src/styles.css` 等 11 文件 | 内部实测反馈（王亦梁，要求以更优雅的算法解决上下文展开与压缩中的滑动不稳定） | 已热更新生效 (`ready`，纯 UI 热更新 `v0.1.181-hotupdate-022`) | `openmausbot-patches/patches/0022-transcript-atomic-boxes-and-click-pin-anchor.patch` | 随对话滚动系列补丁统一评估退役 |
| `PATCH-023` | 右侧栏 IDE 线程打开状态有界 LRU 记忆（支持最近 24 个线程恢复标签/目录/模式/草稿，切线程保留 Files 视图） | Feature / IDE 线程状态记忆 | `src/lib/workspace-explorer-thread-state.ts`, `src/lib/workspace-explorer-thread-state.test.ts`, `src/components/WorkspaceExplorer.tsx`, `src/components/WorkspaceExplorer.test.ts`, `src/components/ComputerFilesPane.tsx`, `src/components/ComputerPanel.tsx` | 内部需求（王亦梁，补丁 2 增强：希望 IDE 页面能够记忆一定数量线程的打开状态） | 已热更新生效 (`ready`，纯 UI 热更新 `v0.1.181-hotupdate-023`) | `openmausbot-patches/patches/0023-workspace-explorer-thread-state-memory.patch` | 随右侧栏 IDE 系列补丁（`PATCH-002`）统一评估退役 |
| `PATCH-024` | 对话商空间 $M/\!\sim$ 优先折叠与原子视口窗口化（T2：先求商再切片，单遍 $O(N)$ 折叠 + $O(1)$ 成员反查） | Feature & Refactor / 拓扑窗口化 | `src/lib/transcript-quotient.ts`, `src/lib/transcript-quotient.test.ts`, `src/lib/activity-runs.ts`, `src/state/live-reply.ts`, `src/hooks/use-transcript-viewport.ts`, `src/hooks/use-transcript-viewport.test.ts`, `src/components/ChatView.tsx`, `src/components/GroupView.tsx` | 内部需求（王亦梁，确认落地前端商空间窗口化方案 T2） | 已热更新生效 (`ready`，纯 UI 热更新 `v0.1.181-hotupdate-024`) | `openmausbot-patches/patches/0024-quotient-space-transcript-windowing.patch` | 随对话滚动与折叠系列补丁统一评估退役 |
| `PATCH-025` | Antigravity CLI `session/resume` 进程重启修复（防 MCP/系统变更时复用进程叠加双份哈希服务导致工具预算翻倍丢弃） | Bugfix / 服务端驱动根治 | `server/drivers/acp/core.ts`, `server/drivers/antigravity.ts`, `server/drivers/antigravity-native-cli.test.ts` | 内部问题排查（王亦梁，Nimbus 再次丢失建线程/协作工具的实证根因修复） | 已并入 `v0.1.181-hotupdate-026` (`ready`) | `openmausbot-patches/patches/0025-antigravity-cli-restart-before-resume.patch` | 若上游官方为原生 `agy acp` 开启 `restartOnMcpChange` 或原生 CLI 修复 `session/resume` 重复挂载后核验退役 |
| `PATCH-026` | 服务端原子回合排空与无损热重载（保护正在运行线程跑完当前上下文原子动作后，由桌面壳 `serverSupervisor` 1 秒无感拉起新服务端） | Infra / 无损热更新机制 | `server/local-update-drain.ts`, `server/local-update-drain.test.ts`, `server/routes/local-update.ts`, `server/admission.ts`, `server/request-auth.ts`, `server/routes/channels.ts`, `server/index.ts`, `src/components/LocalUpdateBanner.tsx`, `src/App.tsx` | 内部架构要求（王亦梁，避免热更新重启打断运行中线程的原子上下文动作） | 已并入 `v0.1.181-hotupdate-027` (`ready`) | `openmausbot-patches/patches/0026-atomic-turn-drain-and-reload.patch` | 随 `PATCH-008` 本地热更新基础设施统一评估退役 |
| `PATCH-027` | Antigravity 长生成防误杀与周期心跳修复（按进程 PID 日志与活跃 CPU 续期上限 30m + 3 分钟进展心跳 + 长文件分段写入约束） | Bugfix / 驱动稳定性与可观测性 | `server/drivers/acp/quiet-status.ts`, `server/drivers/acp/quiet-watch.ts`, `server/drivers/acp/quiet-status.test.ts`, `server/drivers/acp/core.ts`, `server/drivers/antigravity.ts`, `server/system-prompt.ts` | 内部问题排查（王亦梁，政枢在「科学布尔什维与历史唯物主义主线」两次 11–15 分钟无反应根治） | 已热更新生效 (`ready`，已并入 `v0.1.181-hotupdate-028`) | `openmausbot-patches/patches/0027-antigravity-long-generation-silence-resilience.patch` | 若上游支持 Antigravity 流式 `tool_call` 参数或同等级活跃续期与心跳机制后核验退役 |
| `PATCH-028` | 房间主页与房间会话解耦、房间平等进入顶部标签页、统一侧边分页展开与房间 IDE 全功能打通 | Feature & Refactor / 房间交互与 IDE 统一架构 | `src/lib/room-home.ts`, `src/lib/room-feed.ts`, `src/lib/workspace-explorer-open.ts`, `src/state/fork-panel.ts`, `src/state/read-visible.ts`, `src/state/store.tsx`, `src/components/thread-tab-groups.ts`, `src/components/HeaderThreadTabs.tsx`, `src/components/RoomHeader.tsx`, `src/components/RoomFilesPanel.tsx`, `src/components/room-feed/RoomFeedView.tsx`, `src/components/GroupView.tsx`, `src/components/SplitTabWorkspace.tsx`, `src/components/WorkspaceExplorer.tsx`, `src/App.tsx` 等 17 文件 | 内部需求（王亦梁，要求房间主页与会话页解耦、点击具体线程侧边分页展开、IDE 正常使用、房间与机器人平等进入顶部标签页） | 已并入 `v0.1.181-hotupdate-029` (`ready`) | `openmausbot-patches/patches/0028-room-decoupled-pages-tabs-split-and-ide.patch` | 随标签页（`PATCH-018`/`020`）与右侧栏 IDE（`PATCH-002`）系列补丁统一评估退役 |
| `PATCH-029` | 窗口渲染器卡顿根治（分屏右栏分页加载、GPU 合成与观察者风暴清除、标签分组惰性投影与选择器隔离、房间订阅收窄、IDE 零分配行号与 16 MB 缓存封顶） | Bugfix & Perf / 渲染器性能根治 | `src/state/message-history.ts`, `src/state/fork-panel.ts`, `src/components/SplitTabWorkspace.tsx`, `src/components/ForkPanel.tsx`, `src/components/thread-tab-groups.ts`, `src/components/HeaderThreadTabs.tsx`, `src/components/ChatMarkdown.tsx`, `src/components/GroupView.tsx`, `src/components/RoomHeader.tsx`, `src/components/RoomFilesPanel.tsx`, `src/components/room-feed/use-room-threads.ts`, `src/components/WorkspaceExplorer.tsx`, `src/lib/workspace-explorer-thread-state.ts`, `src/components/renderer-perf.test.ts` 共 14 文件 | 内部性能排查（王亦梁反馈窗口响应严重变慢，经精简实证定位五维热源后落地 P0+P1 根治） | 已并入 `v0.1.181-hotupdate-030` (`ready`) | `openmausbot-patches/patches/0029-renderer-perf-split-paging-tabs-and-ide.patch` | 若上游官方在分屏分页加载、标签分组惰性投影、Mermaid 监听与房间状态隔离达到同等水准后核验退役 |
| `PATCH-030` | IDE 交互与上下滑动卡顿专项根治（切断全局 Store 广播、拆除双层嵌套滚动、长 Markdown/Shiki 分块与目录树叶节点 `content-visibility: auto`、编辑态行号 GPU `translate3d` 帧同步） | Bugfix & Perf / IDE 滚动流畅度根治 | `src/components/ComputerPanel.tsx`, `src/components/ComputerFilesPane.tsx`, `src/components/CodeBlock.tsx`, `src/components/WorkspaceExplorer.tsx`, `src/styles.css`, `src/components/renderer-perf.test.ts` 共 6 文件 | 内部实测反馈（王亦梁，IDE 交互尤其是上下滑动卡顿感重） | 就绪已热更新 (`ready`，纯 UI 热更新 `v0.1.181-hotupdate-030`，`⌘R` 立即生效) | `openmausbot-patches/patches/0030-ide-scroll-and-interaction-perf.patch` | 随右侧栏 IDE（`PATCH-002`）与前端性能系列补丁统一评估退役 |
| `PATCH-031` | 拍平对等多窗口工作区（取消主/子窗层级、独立渲染进程多窗、BroadcastChannel 动态领导选举、窗口级 `sessionStorage` 隔离与 SSE 帧过滤、顶栏/右键/菜单 `⌘⌥N` 开新窗） | Feature & Refactor / 拍平多窗口架构 | `electron/main.mjs`, `electron/menu.mjs`, `electron/preload.cjs`, `src/types/ogb.d.ts`, `src/lib/window-peers.ts`, `src/lib/window-peers.test.ts`, `src/lib/last-conversation.ts`, `src/lib/workspace-explorer-thread-state.ts`, `src/hooks/use-remembered-side-panel.ts`, `src/components/SplitTabWorkspace.tsx`, `src/components/thread-tab-groups.ts`, `src/components/HeaderThreadTabs.tsx`, `src/state/store.tsx`, `src/App.tsx` 共 14 文件 | 内部需求（王亦梁，批准方案 B 并要求取消主/子窗关系直接拍平） | 候选版就绪待装 (`ready`，已打包至 `v0.1.181-patchset-001-032` 签名候选 `.app`) | `openmausbot-patches/patches/0031-flat-peer-multi-window.patch` | 若上游官方提供同等拍平多窗口工作区与状态隔离后核验退役 |
| `PATCH-032` | IDE Markdown 公式预览深度优化（裸 LaTeX 数学环境、` ```math ` 代码块、引用/表格公式保形、行内公式自然基线去嵌套滚动、KaTeX 预热、公式字号调节与点击复制 LaTeX 源码） | Feature & Polish / IDE 数学公式体验 | `src/lib/markdown-stream-blocks.ts`, `src/components/ChatMarkdown.tsx`, `src/components/ChatMarkdown.test.ts`, `src/components/WorkspaceExplorer.tsx`, `src/components/WorkspaceExplorer.test.ts`, `src/styles.css` 共 6 文件 | 内部需求（王亦梁，让 IDE 的 md 预览视图支持对公式的进一步优化） | 已热更新生效并合入候选版 (`ready`，`⌘R` 立即生效，同时打入 `v0.1.181-patchset-001-032`) | `openmausbot-patches/patches/0032-ide-markdown-math-preview.patch` | 随右侧栏 IDE（`PATCH-002`）与 Markdown 公式渲染能力统一评估退役 |
| `PATCH-033` | 修复房间分屏/侧栏对话较早消息无法加载 + 新增单遍词法级 LaTeX 全量渲染引擎与 IDE 公式完整性诊断仪 | Bugfix & Feature / 房间历史分页修复 + LaTeX 全渲染新功能 | `src/lib/latex-markdown.ts`, `src/lib/markdown-stream-blocks.ts`, `src/components/ChatMarkdown.tsx`, `src/components/ChatMarkdown.test.ts`, `src/components/WorkspaceExplorer.tsx`, `src/components/WorkspaceExplorer.test.ts`, `src/components/GroupView.tsx`, `src/components/ChatView.tsx`, `src/hooks/use-transcript-viewport.ts`, `src/state/message-history.ts`, `src/state/message-history.test.ts`, `src/state/store.tsx` 共 12 文件 | 内部实测反馈（王亦梁，房间较早消息加载不出来 + 要求新增确保 LaTeX 充分渲染的新功能） | 已并入正交专题 `TOPIC-01`/`04` (`archived`) | `archive/linear-0001-0044/0033-room-earlier-pagination-and-full-latex-engine.patch` | 若上游修复分屏共享线程游标分页并内置同等级单遍 LaTeX 渲染与体检能力后核验退役 |
| `PATCH-034` | Markdown 标题锚点与预览内联导航跳转（`markdown-anchors`） | Feature / 文档导航体验 | `src/lib/markdown-anchors.ts`, `src/components/ChatMarkdown.tsx`, `src/styles.css` 等 | 内部需求 | 已并入正交专题 `TOPIC-01` (`archived`) | `archive/linear-0001-0044/0034-markdown-heading-anchors-and-navigation.patch` | 随 Markdown/LaTeX 专题统一评估退役 |
| `PATCH-035` | 块级公式去卡片边框极简样式精简 | Polish / 公式视觉收敛 | `src/styles.css` | 内部实测反馈 | 已并入正交专题 `TOPIC-01` (`archived`) | `archive/linear-0001-0044/0035-katex-display-borderless-clean.patch` | 已在 `TOPIC-01` 合并消去历史折返 |
| `PATCH-036` | 右侧栏 IDE 大文件渲染性能与列表结构优化 | Perf / IDE 渲染提速 | `src/components/WorkspaceExplorer.tsx`, `src/components/ComputerFilesPane.tsx` | 内部性能治理 | 已并入正交专题 `TOPIC-02` (`archived`) | `archive/linear-0001-0044/0036-workspace-explorer-large-file-perf.patch` | 已在 `TOPIC-02` 合并消去 1,516 行折返 |
| `PATCH-037` | 撤回 7 处隐式自动弹出右侧分屏触发器，恢复纯显式按钮分屏 | UX / 分屏触发收敛 | `src/components/ChatView.tsx`, `src/components/GroupView.tsx`, `src/components/SplitTabWorkspace.tsx` 等 | 内部实测反馈 | 已并入正交专题 `TOPIC-03`/`04` (`archived`) | `archive/linear-0001-0044/0037-remove-implicit-auto-split-triggers.patch` | 已在 `TOPIC-03` 彻底剔除被撤回死 hunk |
| `PATCH-038` | 六大支柱零模型折损提速与自动技能语境化重构（18 锚点前缀切分、SWR 连接器、影子池、中文流式零暂扣与并发车道） | Perf & Infra / 六大支柱提速 | `server/drivers/*`, `server/checkpoints.ts`, `server/skill-review.ts`, `server/connector-proxy.ts`, `src/state/live-reply.ts` 等 | 内部提速专项（王亦梁，严排流形符号） | 已并入正交专题 `TOPIC-05`/`07`/`08` (`archived`) | `archive/linear-0001-0044/0038-six-pillar-speed-opt-and-contextual-skills.patch` | 随对应正交专题持续维护 |
| `PATCH-039` | 只读线程快照、规范化 `threadsById` 与窗口级线程选择恢复 | Refactor / 前端状态收敛 | `server/thread-snapshot.ts`, `src/state/store.tsx`, `src/hooks/use-transcript-viewport.ts` 等 | 内部架构收敛 | 已并入正交专题 `TOPIC-04` (`archived`) | `archive/linear-0001-0044/0039-thread-snapshots-and-window-local-selection.patch` | 随 `TOPIC-04` 统一维护 |
| `PATCH-040` | 前端会话外壳与商空间引擎统一至单 Agent `ChatView` 基座 | Refactor / 会话外壳统一 | `src/state/conversation-quotient.ts`, `src/components/SplitTabWorkspace.tsx`, `src/state/store.tsx` 等 | 内部架构收敛 | 已并入正交专题 `TOPIC-04` (`archived`) | `archive/linear-0001-0044/0040-unified-conversation-shell-and-quotient-engine.patch` | 随 `TOPIC-04` 统一维护 |
| `PATCH-041` | 后端代数和类型会话内核（`conversation-kernel`）与房间在场保活对齐 | Refactor & Bugfix / 会话内核 | `server/conversation-kernel.ts`, `server/routes/threads.ts`, `server/routes/channels.ts`, `server/index.ts` 等 10 文件 | 内部后端统一收口 | 已并入正交专题 `TOPIC-04`/`11` (`archived`) | `archive/linear-0001-0044/0041-backend-algebraic-conversation-kernel.patch` | 随 `TOPIC-04` 统一维护 |
| `PATCH-042` | L0–L3 共享上下文几何域隔离、L3 瞬时叶撤销、房间热会话重置与多成员流式气泡隔离 | Feature & Bugfix / 上下文拓扑 | `server/context-domain.ts`, `server/recall.ts`, `server/recent-work.ts`, `server/drivers/prompt-split.ts`, `server/host/room-sessions.ts`, `src/state/live-reply.ts` 等 14 文件 | 内部需求（王亦梁，L0–L3 几何上下文拓扑） | 已并入正交专题 `TOPIC-04`/`07`/`09`/`10` (`archived`) | `archive/linear-0001-0044/0042-context-sheaf-domain-isolation-and-l3-clearance.patch` | 随 `TOPIC-09`/`10` 统一维护 |
| `PATCH-043` | L2→L1→L0 几何记忆升格与模型语义整理提升机制（确定性辅助 + 模型语义裁决） | Feature / 记忆提升闭环 | `server/memory-promotion.ts`, `server/memory-upkeep.ts`, `server/memory-capture.ts`, `server/memory-organize.ts`, `server/team-memory*.ts` 等 10 文件 | 内部需求（王亦梁，记忆确定性辅助+模型提升闭环） | 已并入正交专题 `TOPIC-10`/`11` (`archived`) | `archive/linear-0001-0044/0043-memory-geometric-promotion-and-semantic-lifting.patch` | 随 `TOPIC-10` 统一维护 |
| `PATCH-044` | 全量审计安全隔离与运行态加固（伞仓穿透修复、Ad-hoc 官方更新守卫、热更 Fail-Closed 全量脚本验签、L0 门禁全闭合、池级无损 `repack`、空闲池收紧与打包去死文件） | Security & Perf / 审计加固 | `server/context-domain.ts`, `electron/updater.mjs`, `scripts/desktop-server-entry.mjs`, `scripts/bundle-server.mjs`, `server/local-update-drain.ts`, `server/memory-upkeep.ts`, `server/memory-forget.ts`, `server/checkpoints.ts`, `server/recall.ts`, `server/drivers/session-idle.ts`, `server/drivers/prompt-split.ts`, `server/team-memory.ts`, `server/workspace-explorer.ts`, `server/index.ts` 等 19 文件 | 精简全量 43 补丁与运行态只读审计（`docs/22`） | 已并入 11 份正交专题补丁 (`applied`，`patchLevel=44`) | `archive/linear-0001-0044/0044-security-isolation-and-runtime-hardening.patch` | 随 11 份正交专题补丁统一维护 |
| `PATCH-045` | 房间并行车道打通、核心协作与自动化工具预算优先保底、本机共享项目文件协作传参放行与重复调用拦截器去误报 | Bugfix & Runtime / 协作与并发根治 | `server/host/room-jobs.ts`, `server/tool-list-budget.ts`, `server/drivers/own-mcp-session-budget.ts`, `server/message-file.ts`, `server/bot-attachment.ts`, `server/host/loop-guard.ts`, `server/index.ts` 等 11 文件 | 2026-11-30 30 分钟执行轨迹实测与全量 11 专题意图审查 | 已并入正交专题 `TOPIC-05`/`07`/`11` (`applied`，`patchLevel=45`) | `patches/0005-*`, `0007-*`, `0011-*` | 随对应正交专题持续维护并纳入 `patch-intents.json` 生效验收 |
| `PATCH-046` | 加速降本组合优化（>8KB 工具结果头尾裁剪与宿主机 `read_file` 行范围、只读巡检/短查询轻量档路由、12 文件源码/形式附件放行与空参清洗、`session/resume` 去重追加系统提示词） | Perf & Bugfix / 加速降本 | `server/drivers/agents-result.ts`, `server/host/read-file.ts`, `server/host/fast-model-route.ts`, `server/bot-attachment.ts`, `server/drivers/acp/session-system.ts` 等 22 文件 | 2026-11-30 历史用量与上下文窗口基准实验（王亦梁批准 2–5 项） | 已并入正交专题 `TOPIC-05`/`07`/`11` (`applied`，`patchLevel=46`) | `patches/0005-*`, `0007-*`, `0011-*` | 随对应正交专题持续维护 |
| `PATCH-047` | 修复 ACP 会话重建（`contract` / `reset` / `reestablish`）误吊销新回合 `X-OMB-Session-Handle` 导致 HTTP 401 与全量 `agents`/`browser`/`data` 工具丢失 | Bugfix / 严重运行时故障根治 | `server/drivers/acp/core.ts`, `server/drivers/acp/turn-state.ts`, `server/drivers/acp-session-reuse.test.ts` 共 3 文件 | 2026-11-30 实测反馈（MausBot 反复报跨机器人派发通道断开，`unknown tool: "mcp_agents_*"`） | 已并入正交专题 `TOPIC-07` (`applied`，`patchLevel=47`，热更包 `v0.1.181-hotupdate-047`) | `patches/0007-prompt-prefix-split-and-session-pool.patch` | 随 `TOPIC-07` 持续维护，并在 5–6 轮限时巡检中验收零 401 丢工具 |

### 正交专题补丁当前活跃清单（`TOPIC-01`–`TOPIC-11`，`patchLevel=47`，零死重）

> 于 2026-11-30 将上述 44 份线性补丁（含 `5,553` 行被后续覆盖/撤回的历史折返）基于 `4556df2` 正交重整为 11 份零冲突专题补丁，经验证 `git apply` 11 份专题补丁与重放原 44 份线性补丁产出**逐字节一致的 Git 树哈希 `9fe068e304df9255e7bd333fb623c207cd552204`**（233 文件，`+33,041 / -2,429`）。

| 专题编号 | 补丁文件 | 文件数 | 涵盖线性补丁 | 核心职责 |
|---|---|---:|---|---|
| `TOPIC-01` | `patches/0001-ui-theme-typography-and-katex.patch` | 11 | `001,032..035` | UI 主题、排版、KaTeX 公式与 Markdown/预览增强 |
| `TOPIC-02` | `patches/0002-workspace-explorer-and-file-panes.patch` | 20 | `002,004..007,010,019,023,029,030,036,044` | 右侧栏工作区文件树、基础 IDE 编辑器与敏感目录阻断 |
| `TOPIC-03` | `patches/0003-split-tabs-and-navigation.patch` | 28 | `011,013..015,018,020,027,028,031,037` | 顶部标签页、分组栏、右侧分屏面板与房间解耦导航 |
| `TOPIC-04` | `patches/0004-conversation-kernel-and-quotient-viewport.patch` | 63 | `009,012,016,017,021,022,024,025,038..042` | 后端会话内核、有界商视口引擎、中英文流式与多 Bot 气泡隔离 |
| `TOPIC-05` | `patches/0005-agent-runtime-resilience-and-tool-budget.patch` | 42 | `001,003,038` | 跨引擎工具预算与 Schema 净化、SWR 连接器、并发车道与自愈 |
| `TOPIC-06` | `patches/0006-local-hotupdate-drain-and-integrity.patch` | 6 | `008,026,044` | 本地零重签热更新、原子排空、Fail-Closed 全量验签与包体瘦身 |
| `TOPIC-07` | `patches/0007-prompt-prefix-split-and-session-pool.patch` | 42 | `038,042,044` | 前缀缓存 18 锚点切分、L3 清零、技能语境化与温热引擎池限流 |
| `TOPIC-08` | `patches/0008-shadow-checkpoints-shared-pool.patch` | 2 | `038,044` | 影子 Git 共享对象池、池级无损跨包 `repack` 与多仓伞根拒止 |
| `TOPIC-09` | `patches/0009-context-domain-sheaf-and-scoped-recall.patch` | 4 | `042,044` | L0–L3 几何支撑域、伞仓隔离、双通道词边界话题门禁与跨域坐标退化 |
| `TOPIC-10` | `patches/0010-memory-hierarchy-and-singleton-governance.patch` | 10 | `042,043,044` | L2→L1→L0 几何记忆升格、模型语义整理、L0 门禁全闭合与团队记忆取代 |
| `TOPIC-11` | `patches/0011-desktop-packaging-and-wiring-integration.patch` | 5 | `001,008,026,038,040,042..044` | Electron 桌面壳、Ad-hoc 官方自动更新守卫与服务端总接线 |

---

## 补丁详细记录 (Patch Details)

### PATCH-001: Antigravity CLI 工具预算修复（Gemini #7578）
- **记录时间**：2026-11-26
- **补丁分类**：上游修复向后移植（`upstream-backport`）
- **基准版本**：`v0.1.181`（commit `4556df2`）
- **上游来源**：`milind-soni/OpenMausBot` [PR #7578](https://github.com/milind-soni/OpenMausBot/pull/7578)，commit `09a4d73cb8f659c0fb9fd4d9b9a9ff2f6df9636a`（合入于 `v0.1.181` 之后的 `main`）
- **问题描述与改动摘要**：
  - 原生 Antigravity CLI（`agy acp` 1.5.x）在会话 MCP 工具定义总字节数超过约 58.7–60.6 KB 时会按体积从大到小静默丢弃工具（导致 `coordinate_bots`、`create_bot` 等工具丢失）。
  - 本补丁在 `v0.1.181` 上完整向后移植 `#7578`（含 `server/drivers/agents-mcp-env.ts` 1 处 `v0.1.181` 适配，共 22 个文件，+3618 / -17），为 OpenMausBot 自有 MCP 服务分配 55,000 字节共享预算并执行 advertised schema 紧凑化与渐进描述裁剪。
- **归档文件与校验**：
  - `v0.1.181` 可直接干净应用补丁：`openmausbot-patches/patches/0001-antigravity-cli-tool-budget-7578.v0.1.181.patch`（SHA-256: `6e09e04db8fdee54e4ec2737033fc9f069cf17c82e6f0b210e0d5383c23ef4ef`）
  - 上游原始 PR 补丁留存：`openmausbot-patches/records/0001-gemini-7578/gemini-7578.upstream.patch`（SHA-256: `67624133fd11bd40c310e26b7337aa6dfbf5513aaae46c4ee668d7a32d696334`）
  - 验收元数据与回退脚本：`openmausbot-patches/records/0001-gemini-7578/verified-candidate.json`、`openmausbot-patches/records/0001-gemini-7578/安装与恢复.md`、`openmausbot-patches/records/0001-gemini-7578/backup-and-rollback-index.md`、`openmausbot-patches/scripts/swap-desktop.py`
- **验证状态**：
  - 已通过：115 项针对性测试、隔离后端启动冒烟、隔离安装/恢复演练与深度签名校验（ad-hoc CDHash: `5be3023ba12183a63a65885d0b856e551c946d53`）、纯净 `v0.1.181` `git apply --check` 通过。
  - 未验证：未在真实 Google 登录团队中端到端创建测试机器人；换用本机 ad-hoc 签名后 macOS 可能要求重授隐私权限。
- **退役与清理规则**：
  1. 官方发布高于 `v0.1.181` 的版本后，确认官方源码已包含 commit `09a4d73cb8f659c0fb9fd4d9b9a9ff2f6df9636a` 或 `server/drivers/own-mcp-session-budget.ts`。
  2. 用 `⌘Q` 彻底退出 OpenMausBot，运行原备份目录中的 `恢复官方版并打开.command`（校验原开发者 `TeamIdentifier=993D98NH4J` 并原子换回官方 `0.1.181`）。
  3. 在官方版内通过应用内更新升级至新版。
  4. 将本台账及 `openmausbot-patches/manifest.json` 中 `PATCH-001` 状态更新为 `retired`，保留历史 patch 与记录归档备查，并将 `PATCH-002` 等后续补丁在新版本上重基验证。

---

### PATCH-002: 右侧栏文件夹目录浏览与文件打开/编辑（基础 IDE MVP）
- **记录时间**：2026-11-26
- **需求发起**：王亦梁
- **补丁分类**：本地拓展功能（`local-extension`）
- **基准版本**：`v0.1.181`（commit `4556df2`）
- **状态**：`ready`（已完成调研设计、独立分支 MVP 实现、构建与自动化测试；**尚未覆盖运行中的 `/Applications/OpenMausBot.app`**）
- **设计文档与补丁归档**：
  - 调研与架构设计文档：`openmausbot-patches/docs/0002-right-sidebar-workspace-explorer-design.md`
  - 独立补丁文件：`openmausbot-patches/patches/0002-right-sidebar-workspace-explorer.patch`（SHA-256: `3067fdaa84c8ac584dc5e127289fd0dc901796a940bc28e4cf4260179479e48c`，15 文件，+3163 / -61）
  - 隔离开发分支：`/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/02ffc725-003e-4be4-bcbe-ca8607572762/openmausbot-dev`（分支 `feat/right-sidebar-workspace-explorer`，commit `4adc8ac`）
  - 隔离叠加候选包（`PATCH-001 + PATCH-002`，未安装覆盖）：`/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/02ffc725-003e-4be4-bcbe-ca8607572762/desktop-stacked/OpenMausBot-0.1.181-patchset-001-002.app`（ad-hoc 深度签名校验通过，CDHash: `2a02bfae362001dfe8b41a35252ac7eff8791c9e`）
- **改动摘要**：
  - **后端安全目录与文件 API**：新增 `server/workspace-explorer.ts` 与 `server/routes/workspace-explorer.ts`（经 `ROUTES.push` 挂载于 `server/index.ts`，并纳入 `server/request-auth.ts` 桌面能力令牌保护），提供 `/api/workspace-explorer/{tree,file,raw}` 与 `PUT /api/workspace-explorer/file`。内置 `ownerOrAdmin` 鉴权、托管/云多租户环境禁用、`DATA_DIR` 默认拒绝白名单（仅允许 `workspaces/` 与 `task-workspaces/`）、大小写不敏感路径规范化与 `realpath + containedBy` 防路径穿越/symlink 逃逸、父目录与文件 symlink 禁写、写盘保留原权限位（如 `0o600` / `0o755`）、`.openmausbot-secrets` 与系统敏感目录防护、严格有界 1 MB 文本与 10 MB 图片读取、二进制检测、`O_NOFOLLOW` 校验与 `mtimeMs` 乐观锁原子保存。
  - **右侧栏自适应 IDE 视图**：在 `src/lib/computer-panel-view.ts` 中为 Advanced 与 Simple 模式统一开放 `Files` 标签；新增 `src/lib/workspace-explorer.ts` 与 `src/components/WorkspaceExplorer.tsx` 并集成于 `src/components/ComputerFilesPane.tsx`：支持原生文件夹选择（`window.ogb.pickFolder`）与路径输入回退、最近目录/回到工作目录、懒加载树与快速筛选、点文件开关（刷新与切换均清理子目录缓存）、多文件标签栏（同名目录后缀消歧、未保存关闭/切换/重载确认、中键关闭）、宽幅（`>= 560px`）与窄幅智能切换、Shiki 语法高亮、Markdown 渲染预览、认证 Blob 图片与实时草稿 SVG 预览、带行号/行列状态栏与撤销栈保留的轻量编辑器（`Cmd/Ctrl+S` 保存且保留保存中继续输入的草稿）、以及「在此聊天中更改」文件一键在右侧栏打开。
- **验证状态**：
  - 已通过：独立安全与交互审查（全部 P0/P1/主要 P2 已闭环修复）；`pnpm build`、`tsc -p packages/phone-protocol/tsconfig.json`、`pnpm build:server`、`pnpm i18n:check`、`oxlint --deny-warnings` 全部通过；`PATCH-001 + PATCH-002` 叠加测试 15 个套件共 **274 项测试**全部通过；官方 `smoke-packaged-server.mjs` 全部 9 项检查通过；隔离后端 HTTP 全流程冒烟通过（含 `loopbackMutationToken` 403 门禁、`.openmausbot-secrets` / `DATA_DIR` 403、`0o600` 权限保留、`409` 冲突）；候选 `.app` 深度签名校验（`codesign --verify --deep --strict`）与包内 UI+Server 启动冒烟通过。
  - 未验证：尚未覆盖替换运行中的 `/Applications/OpenMausBot.app`，也未在 Electron 实机窗口中做人工 GUI 点击与栏宽拖拽验收（内置浏览器因安全边界禁止访问 `127.0.0.1` 回环服务）。

---

### PATCH-003: Antigravity CLI 全会话工具预算扩展（纳管本机电脑/容器/连接器/门控与远程代理）
- **记录时间**：2026-11-26
- **需求发起**：王亦梁（排查 Otto `#你现在是这个部门的首席数学家…` 对话再次丢失跨机器人发起聊天能力后批准根治）
- **补丁分类**：本地根治修复（`local-bugfix`，叠加在 `PATCH-001` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`）
- **状态**：`ready`（已完成隔离实现、独立安全与可靠性审查并闭环修复 4 项 P1 与全部可落地 P2、`PATCH-001 + PATCH-002 + PATCH-003` 纯净叠加验证，并已装入长期隔离测试版 `openmausbot-sandbox/OpenMausBot-Sandbox.app`；**尚未覆盖运行中的 `/Applications/OpenMausBot.app`**）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0003-antigravity-full-session-tool-budget.patch`（SHA-256: `e04f4e6dfe7907b162c8c33f9c4ca912ad03e63e3c04fd18539275ac3f17d661`，13 文件，+711 / -45）
  - 隔离开发分支：`/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/365a1f97-6370-496b-a4a8-dd6b67dbd0c8/openmausbot-patch3`（分支 `fix/antigravity-full-session-tool-budget`，commit `da49bab`）
  - 长期隔离测试版沙盒包（`PATCH-001 + PATCH-002 + PATCH-003`，未覆盖正式版）：`/Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/OpenMausBot-Sandbox.app`（ad-hoc 深度签名校验通过，CDHash: `57cadb8ef96b9fd93da56b0ceee37cf233c47fb4`）
- **问题描述与改动摘要**：
  - **问题根因**：`PATCH-001`（`#7578`）仅将自有 HTTP 路径模块（`agents` / `browser` / `data` / 云端 `computer`）纳入 55 KB 预算，漏算了走独立本地桥接进程的本机电脑控制（`local-computer-proxy.ts`，62 项定义实测 **143,800 B**）、Local VM / VPS 容器代理（`container-mcp.ts` / `vps-container-mcp.ts`）、已连接应用代理（`connector-proxy.ts`，2.7–23.3 KB）以及门控/远程代理（`mcp-gate.ts` / `mcp-remote-proxy.ts`）。开启本机电脑后总工具定义暴涨至 **~201–221.6 KB**，重新击穿 Antigravity CLI 实测约 **58.3–59 KB** 的静默丢弃线，导致 `coordinate_bots`（`1,188–1,256 B`）等大体积协作定义再次被静默裁掉。
  - **核心改动**：
    1. 在 `server/tool-list-budget.ts` 新增 `listShare:<bytes>:tight` 紧凑份额档位与严格合规的 `withFlattenedSchemas`（组合根规范化为 `type: "object"`、递归 `$ref`/`anyOf`/`oneOf`/`allOf`/`const`/`enum` 类型推断、所有 `array` 强制保留有效 `items`、过滤悬空 `required` 与空 `enum`），常规会话继续保持与 `PATCH-001` 完全一致的 `listShare:<bytes>`（零回归），仅在多模块超限时平滑降级至 `:tight` 扁平化与下探至 `TIGHT_TOOL_DESCRIPTION_FLOOR = 48`。
    2. 在 `server/mcp-tool-schema.ts`、`server/mcp-bridge.ts`（自动覆盖 `local-computer-proxy` / `container-mcp` / `vps-container-mcp`）、`server/connector-proxy.ts`（保持 `rememberSchemas` 完整上游 schema 供参数适配，仅压缩对外列表）、`server/mcp-gate.ts`（先剥离传给子进程的 `listShare` 并执行 `toolScope` 过滤，再对保留工具按份额压缩）与 `server/mcp-remote-proxy.ts` 统一接入 `OMB_TOOL_SCHEMA_PROFILE=listShare:...`。
    3. 在 `server/drivers/own-mcp-session-budget.ts` 纳入本机电脑、Local VM/VPS 容器、连接器与门控/远程代理（并解析 `mcp-gate` 的 `OMB_GATE_UPSTREAM` 以防止 `turn.toolScope` 会话误判），与自有模块共享 55,000 B 会话预算。
- **验证状态**：
  - 已通过：独立安全与可靠性审查（4 项 P1 与全部可落地 P2 已闭环加固）；163 项 Otto 真实 5 模块全量实景模拟从 **221,570 B 压缩至 54,893 B**（0 项被裁、0 项严格 schema 报错）；`PATCH-001 + PATCH-002 + PATCH-003` 纯净 `v0.1.181` 零冲突叠加；`pnpm build`、`tsc -p packages/phone-protocol/tsconfig.json`、`pnpm build:server`、`pnpm i18n:check`、`oxlint --deny-warnings` 全部通过；核心预算/代理/叠加测试套件全部通过（`PATCH-003` 7 套件 164 项 + 定向 `local-computer-proxy`/`mcp-remote-proxy` 3 项 + 叠加 12 套件 181 项）；官方 `smoke-packaged-server.mjs` 9/9 通过；长期隔离沙盒 `OpenMausBot-Sandbox.app` 深度签名校验、打包内 `local-computer-proxy.js` `:tight` 压缩冒烟与隔离后端 HTTP 7/7 门禁冒烟全部通过。
  - 未验证：尚未覆盖 `/Applications/OpenMausBot.app`，也尚未在真实 Google 登录的桌面窗口会话中端到端重跑 Otto 对话（可直接通过长期隔离测试版 `openmausbot-sandbox/启动隔离测试版.command` 实机体验）。

---

### PATCH-004: 右侧栏 IDE 灵活布局与可调分栏（默认内容左·目录右）
- **记录时间**：2026-11-26
- **需求发起**：王亦梁（试用隔离测试版后反馈右侧栏 IDE 灵活性不足、默认目录在左隔开了对话与文件内容，并要求沙盒预置基础测试数据）
- **补丁分类**：本地拓展增强（`local-extension`，叠加在 `PATCH-002` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-002`）
- **状态**：`ready`（已完成隔离实现、独立 UX/无障碍审查并闭环修复 4 项 P1 与 6 项 P2、四补丁纯净叠加验证、长期隔离测试版重建与预置测试数据填充；**尚未覆盖运行中的 `/Applications/OpenMausBot.app`**）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0004-workspace-explorer-flexible-layout.patch`（SHA-256: `76978d7dd485ab767290aa049973ba4ccdb424ede1afd18b65971bbb5e242a10`，5 文件，+972 / -101）
  - 隔离开发分支：`/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/365a1f97-6370-496b-a4a8-dd6b67dbd0c8/openmausbot-patch4`（分支 `feat/workspace-explorer-flexible-layout`，commit `1887f99`）
  - 长期隔离测试版沙盒包（`PATCH-001 + PATCH-002 + PATCH-003 + PATCH-004`，未覆盖正式版）：`/Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/OpenMausBot-Sandbox.app`（ad-hoc 深度签名校验通过，CDHash: `981c1c800e702ee84254bd8fda399c1d5a020760`）
  - 隔离沙盒基础测试数据脚本与一键入口：`openmausbot-patches/scripts/seed-sandbox-data.mjs`、`openmausbot-sandbox/填充测试数据.command`（并集成至 `openmausbot-sandbox/重置隔离测试数据.command`）
- **改动摘要**：
  1. **默认布局重构为「内容在左 · 目录在右（`tree-right`）」**：使屏幕从左到右自然形成「对话流 → 文件内容/编辑器 → 目录树」，消除目录树横亘在对话与代码之间的视线隔断，并按语义 DOM 顺序渲染保障键盘 Tab 流一致。
  2. **4 种自由布局 + 工具栏一键对调**：支持 `tree-right`（内容左·目录右，默认）、`tree-left`（目录左·内容右）、`tree-top`（目录上·内容下）、`tree-bottom`（内容上·目录下）；其中上下布局即使在默认 `400px` 窄侧栏下也可同时分屏浏览目录与满宽内容；工具栏新增一键对调按钮（`⇄` / `⇅`）与方向感知的目录树开关图标。
  3. **可拖拽与键盘无障碍分栏调节**：目录与内容之间新增 `role="separator"` 拖拽分割线（水平/垂直分轴记忆于 `localStorage`，自动扣减 6px 手柄并保证编辑区最小可读空间，支持方向键/`Home`/`End` 调节、双击重置当前轴、菜单一键重置双轴）。
  4. **独立审查加固闭环（4 P1 + 6 P2）**：布局弹窗改为锚定工具栏右边缘防止 `360–400px` 窄栏裁切；窄栏由上下切回左右布局时保留当前打开的编辑器；切换默认工作目录时同步重置目录树可见状态；补齐 `role="menu"` 键盘方向键导航与 `Escape` 焦点回退；使用 `containerWidthRef` 消除拖拽/挂载期陈旧闭包并增加 `pointerId` 多指针防护；`ComputerFilesPane` 折叠偏好改为按 `botId:threadId` 同步派生，切换线程自动重置。
  5. **隔离测试版基础数据体系**：新增 `seed-sandbox-data.mjs` 与 `填充测试数据.command`，在严格保留用户沙盒配置/登录的前提下，为沙盒预置 3 个机器人（`MausBot` + `工坊测试员` + `架构助手`）、20 个多类型示例文件（Markdown、TS/TSX、同名消歧 `index.ts`、Python、SQL、CSS、JSON、可执行 `0755` Shell、SVG、PNG、CSV、点文件、二进制保护样本）以及含文件链接与「在此聊天中更改」摘要的演练对话线程。
- **验证状态**：
  - 已通过：独立 UX/无障碍审查（4 P1 + 6 P2 全部修复）；`PATCH-004` 前端 5 套件 **84/84** 全过；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与 `pnpm i18n:check` 全过；纯净 `v0.1.181` 叠加 `0001 + 0002 + 0003 + 0004` 零冲突干净应用；叠加测试 12 完整套件 + 3 项代理定向复核全过；`pnpm build`、`pnpm build:server`、官方 `smoke-packaged-server.mjs` 9/9 通过；长期隔离沙盒 `OpenMausBot-Sandbox.app` 深度签名校验（CDHash `981c1c800e702ee84254bd8fda399c1d5a020760`）与打包内 HTTP 7/7 门禁冒烟全过。
  - 未验证：尚未覆盖 `/Applications/OpenMausBot.app`，也尚未在真实 Electron 桌面窗口中进行人工鼠标拖拽分割线与各布局实机视觉验收（可直接双击 `openmausbot-sandbox/启动隔离测试版.command` 体验）。

---

### PATCH-005: 右侧栏 IDE 现代化视觉升级 + 隔离测试版免重构热更新工作流
- **记录时间**：2026-11-26
- **需求发起**：王亦梁（要求隔离测试版不要每次重打整包，并将 IDE 风格进一步现代化）
- **补丁分类**：本地视觉增强（`local-extension`，叠加在 `PATCH-002 + PATCH-004` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-002` + `PATCH-004`）
- **状态**：`ready`（已在长期热更新沙盒 `openmausbot-sandbox/sandbox-src` 实时生效，未覆盖运行中的 `/Applications/OpenMausBot.app`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0005-workspace-explorer-modern-ui.patch`（SHA-256: `86647253a5613b8e6640a84e2152400a051ffddb255fcab36c8f714f2d965561`，2 文件，+469 / -272）
  - 隔离热更新源码目录：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `34cbe77`）
- **改动摘要**：
  1. **免重构热更新隔离沙盒**：`启动隔离测试版.command` 切换为直跑 `server/dev-server.ts`（`18799`）+ Vite HMR（`15199`，133ms 就绪）+ 非打包 Electron（独立 `sandbox-userdata` 单实例锁，`electron/main.mjs` 仅在非打包模式读取 `OMB_PORT`），改 UI 毫秒级热更新、不再每次复制重签 `.app`；`rebuild-sandbox.sh` 保留为按需打静态包的入口。
  2. **现代 IDE 界面重构**：顶部工具栏采用 Linear/Zed 风格胶囊分组（窄栏 `<430px` 自动将「选目录」折叠为图标释放路径空间）；布局菜单升级为 **2×2 可视化布局示意图卡片**（左侧灰条标出对话流位置，高亮内容区与目录区并支持四向键盘导航）；目录树新增竖向缩进参考线、激活指示条与按语言分类的皮肤自校准文件图标（`--identity-*`）；标签栏升级为带图标的胶囊标签与触屏友好关闭按钮；内容顶栏升级为文件名优先防截断路径面包屑与分段式「预览 / 源码 / 编辑」控制器；编辑器升级为 Zed 风格状态栏（含 `<kbd>⌘S</kbd>` 键帽、行号缓存、切换标签重置光标与滚动、底边距补偿横向滚动条），消除 `CodeBlock` 双边框。
  3. **独立视觉与无障碍审查加固（7 P1 + 5 P2 全修复）**：适配全部 13 套明暗皮肤（修复浅色皮肤对比度、Atelier/Lagoon/Linen 菜单聚焦与悬停可见性、非法 `py-0.2` 间距、2×2 菜单左右方向键与双边框问题）。
- **验证状态**：
  - 已通过：独立视觉与皮肤对比度审查（7 P1 + 5 P2 全部修复）；6 个前端测试套件 **90/90** 全过（含 `touch-actions.test.ts`）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与 `pnpm i18n:check` 全过；`0005` 在 `0001+0002+0003+0004` 叠加树 `git apply --check` 零冲突通过；免重构热更新双服务（`dev-server.ts` + Vite 代理）冒烟返回 `HTTP 200`。
  - 未验证：尚未覆盖 `/Applications/OpenMausBot.app`，未重建静态 `.app`（按要求切为热更新模式），尚未在真实桌面窗内目视检查全部明暗皮肤视觉细节。

---

### PATCH-006: 右侧栏 IDE 极简扁平去框优化（Cursor 风格）
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（对照 Cursor 界面反馈 IDE 内圆角框过多显杂乱，要求取消多余嵌套框）
- **补丁分类**：本地视觉精简（`local-extension`，叠加在 `PATCH-005` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-002` + `PATCH-004` + `PATCH-005`）
- **状态**：`ready`（已在长期热更新沙盒 `openmausbot-sandbox/sandbox-src` 实时热更新生效，未覆盖运行中的 `/Applications/OpenMausBot.app`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0006-workspace-explorer-cursor-flat-ui.patch`（SHA-256: `c8fb74ad600b85f0c36ee1a091b913cbe9648724e46ab383be3bf2dd561605d5`，2 文件，+94 / -102）
  - 隔离热更新源码目录：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `0b9ae4a`）
- **改动摘要**：
  1. **内容画布彻底去框**：移除 Markdown 预览的 `rounded-2xl border` 大圆角卡片、文本编辑器的 `rounded-xl border` 外框、源码查看 `CodeBlock` 外框与图片/二进制占位卡片框，改为直接平铺于整幅编辑器画布，与 Cursor 文档阅读与编辑视觉一致。
  2. **标签栏与面包屑栏扁平化**：将圆角胶囊标签改为 Cursor 风格通栏平贴标签（`border-r` 细分隔线，去阴影与外环）；移除文件大小标签框与「预览 / 源码 / 编辑」外层胶囊边框及粗焦点环，改为轻底色无框行内模式按钮，并修复根目录单段文件名的面包屑 `max-w-[65%]` 过度截断。
  3. **顶部栏、目录树与底栏去框**：移除顶部路径栏、布局按钮组、工具按钮组的三组外框（合并为单条细底线顶栏 + 幽灵按钮 + 细竖线分隔）；目录树筛选框改为无框平贴输入，目录树选中项改为整行柔和底色（去掉圆角框与内描边）；底栏计数与「更改默认目录」按钮改为无框幽灵样式。
- **验证状态**：
  - 已通过：前端与触控测试 3 套件 **51/51** 全过；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与 `pnpm i18n:check` 全过；纯净 `v0.1.181` 叠加 `0001..0006` 零冲突干净应用；实时热更新沙盒实机页面截图目视验收通过；已通过 `v0.1.181-patchset-001-006` 正式候选包安装至 `/Applications/OpenMausBot.app`（`CDHash=65143887be57f17f4fbeadceae32e489ed2e7c2a`）。

---

### PATCH-007: 统一文件点击直达右侧栏文件视图（弃用旧预览入口）
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求点击文件直接用现已安装的右侧栏文件功能打开，弃用原本独立的文件预览视图入口）
- **补丁分类**：本地交互增强（`local-extension`，叠加在 `PATCH-006` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`006`）
- **状态**：`ready`（已完成开发、全量回归测试与纯净候选包 `v0.1.181-patchset-001-007` 构建；待用户退出后双击 `安装本候选版.command` 替换正式版）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0007-workspace-explorer-unified-file-open.patch`（SHA-256: `f47d03c1f21063693206db79e385a505d88aa4b7fc6b0fa64a686cef3ee595db`，12 文件，+825 / -134）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `13c0e5e`）
- **改动摘要**：
  1. **统一文件点击直达右侧栏文件视图**：新增 `src/lib/workspace-explorer-open.ts`，建立模块级文件打开请求总线（`requestExplorerFile` / `useExplorerFileRequest`，10 秒 TTL 防陈旧跳转）与路径规范化/类型判定；接入 `HtmlFilePreview`（`useHtmlPreview`）、`TableFilePreview`、`ChatMarkdown`（`LocalFileLink`）、`AttachmentPreview`、`AttachmentGallery`、`LibraryTab` 与 `ComputerFilesPane`。在本地一对一机器人对话中，点击 Markdown / HTML / CSV / TSV / 代码 / 文本 / 配置 / LaTeX / Lean / 图片等本地文件链接、附件芯片、资料库条目或「在此聊天中更改」列表，一律自动展开右侧栏并切至「文件」标签直接打开，同时关闭旧预览面板；移除「在此聊天中更改」中多余的重复眼睛按钮。
  2. **弃用旧文件预览入口并保留必要边界**：普通文件不再弹出旧 `FilePreviewPanel` / `TableDialog`；保留 `WhatChangedButton` 的变更对比视图（`kind === "changes"`）、下载副本按钮，以及群聊/远程模式/无宿主机原路径的纯上传内部副本（`~/.openmausbot/attachments/`）安全回退。
  3. **跨目录自动切根打开与未保存保护**：增强 `WorkspaceExplorer` 的外部打开逻辑，当点击的文件位于当前浏览目录之外时，自动拆分其父目录与文件名并切根打开（若当前编辑标签有未保存草稿，先弹出未保存确认，确认后再切根并直接打开目标文件；支持重复点击同一文件通过 `requestedFileNonce` 重新聚焦）。
- **验证状态**：
  - 已通过：11 套前端回归与集成测试 **296/296** 全过（含新增 `workspace-explorer-open.test.ts` 8 项、`WorkspaceExplorer.test.ts` 跨目录切根与未保存拦截、`ComputerPanel.simple.test.ts` 40 项、`FilePreviewPanel.dom.test.ts` 9 项、`ChatMarkdown.test.ts` 156 项等）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与 `pnpm i18n:check` 全过；随 `v0.1.181-patchset-001-008` 正式候选包一并验收。

---

### PATCH-008: 本地免重签热更新加载器（Local Runtime Hot-Update Loader）
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求后续局部更新不再每次重新签名 `.app`，改为标准更新机制）
- **补丁分类**：本地基础设施（`local-infrastructure`）
- **基准版本**：`v0.1.181`（commit `4556df2`）
- **状态**：`ready`（已随 `v0.1.181-patchset-001-008` 一次性打包；安装后 `/Applications/OpenMausBot.app` 本体与 `CDHash` 长期冻结，不再重签）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0008-local-hot-update-loader.patch`（SHA-256: `72cc70b13095875017188e62595e53771f45a44c7ec9e9fad1c7a5767764cd94`，2 文件，+272 / -35）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `8ab85f3`）
  - 热更新打包与安装工具链：`openmausbot-patches/scripts/build-local-update.sh`、`openmausbot-patches/scripts/apply-local-update.py`
- **改动摘要**：
  1. **启动期受控热更新加载**：在 `scripts/desktop-server-entry.mjs`（即正式包内的 `Resources/server/desktop-entry.mjs`）启动时检查 `~/.openmausbot/local-updates/active.json`：严格校验 `schemaVersion === 1`、`baseVersion === OMB_APP_VERSION`（防官方升级新版冲突）、`realpath` 严格限定在 `local-updates/bundles/` 内、以及 `ui/index.html` 与 `server/index.js` 的 SHA-256 一致性；优先指向稳定符号链接 `local-updates/current-ui` 以支持纯前端热更新 `⌘R` 免重启生效；若加载失败自动回退 `.app` 内置 `./index.js`。
  2. **零重签增量更新工具链**：新增 `build-local-update.sh`（从纯净基线构建轻量 `ui/` + `server/` 更新包，不复制不重签 `.app`）与 `apply-local-update.py`（原子写入 `active.json` 与 `current-ui` 符号链接，支持 `apply` / 1 秒 `rollback` / `clear` 回内置版 / `status`）。
- **验证状态**：
  - 已通过：`scripts/desktop-server-entry.test.ts` 5/5 全过（含版本隔离、SHA-256 篡改拒绝、目录逃逸拦截与 `current-ui` 符号链接解析）；`apply-local-update.py` 隔离目录 `apply -> upgrade -> rollback -> clear` 全流程演练通过；`oxlint --deny-warnings` 0 warnings / 0 errors；已随 `v0.1.181-patchset-001-008` 安装至 `/Applications/OpenMausBot.app`（`CDHash=eb7027abb88dc16499b293d41aae8431ceb3e68a`）。

---

### PATCH-009: 对话历史滚动防跳动修复
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（反馈滑动对话历史时偶发突然跳动）
- **补丁分类**：本地问题修复（`local-bugfix`，首个通过 `PATCH-008` 免重签热更新交付的补丁）
- **基准版本**：`v0.1.181`（commit `4556df2`）
- **状态**：`ready`（已产出免重签热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-009/`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0009-chat-scroll-jump-stabilization.patch`（SHA-256: `5f8302385c6f8b844d1247aa1e1d0b959fac71c4e81e312fd64bf278b1b887a7`，3 文件，+216 / -22）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `422ca8c`）
- **问题描述与改动摘要**：
  1. **可视行以上异步布局增长补偿**：对话滚动容器禁用了浏览器原生 `[overflow-anchor:none]`，浏览历史时上方图片加载改变宽高比、Mermaid 渲染 SVG、Shiki 代码高亮或开关/拖拽右侧栏导致文本换行增高，原逻辑未补偿 `scrollTop` 导致内容骤然下跳。改为跟踪当前可视行 `contentTop`，在 `ResizeObserver` 回调中仅对可视行以上产生的高度增量做精准 `scrollTop` 补偿（下方新内容增长零干扰）。
  2. **`settleScroll` 不再抢夺用户向下滚动**：切换回有历史阅读记忆的对话后，原 `settleScroll` 仅在向上滚（`deltaY < 0`）时取消，用户立刻向下滚轮/触控板惯性滑动/拖滚动条/按 `PageDown` 时会被连续多帧强行拉回原位。改为在任何用户滚动手势及滚动位置偏离上次写入值时立刻终止。
  3. **修复 `loadOlderMessages` 转圈帧提前消费锚点**：拉取更早历史期间 `olderPending` 变为 `true` 的渲染帧不再提前清空 `anchor`，保留到历史消息实际合入时精准复位。
  4. **首帧补齐历史改用行锚点**：`firstFrame` 切回完整窗口时改为按可视行 `contentTop` 补偿，避免被下方增长牵扯跳动。
- **验证状态**：
  - 已通过：5 套对话滚动与窗口测试 **100/100** 全过（含新增 3 项针对性回归用例）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与免重签热更新纯净基线打包全流程通过。

---

### PATCH-010: 右侧栏 IDE `⌘L` 选区加入对话
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求 IDE 页面支持 `⌘L` 将选中内容直接添加到当前对话）
- **补丁分类**：本地拓展功能（`local-extension`，叠加在 `PATCH-002` + `PATCH-007` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2`）
- **状态**：`ready`（已产出免重签热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-010-011/`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0010-workspace-explorer-cmd-l-add-to-chat.patch`（SHA-256: `aee896187c210b67c3edafe58e93d6b34a807e11f2fd4d9f139882a9d47b62f8`，6 文件，+434 / -1）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `5ff2ec7`）
- **改动摘要**：
  1. **全模式选区提取与精确行号引用**：新增 `src/lib/workspace-explorer-selection.ts`，支持编辑模式（`<textarea>` 选区与折叠光标当前行）、源码高亮模式与 Markdown 预览模式（窗口 DOM 选区唯一匹配反推精确 1-based 行号），自动根据内容动态计算反引号围栏长度防止嵌套代码块断裂，无选区时直接引用文件路径。
  2. **快捷键 + 按钮 + 自动聚焦对话输入框**：在 `src/lib/drafts.ts` 与 `src/components/Composer.tsx` 新增轻量焦点订阅通道（`requestComposerFocus` / `subscribeComposerFocus`）；在 `WorkspaceExplorer.tsx` 接入 `⌘L` / `Ctrl+L` 快捷键、顶栏保选区「加入对话」按钮（`onMouseDown` 阻止清除 DOM 选区）及编辑状态栏 `⌘L` 提示，按下后即时追加到当前机器人当前线程草稿并将光标聚焦至输入框尾部。
- **验证状态**：
  - 已通过：`workspace-explorer-selection.test.ts`（7/7）、`WorkspaceExplorer.test.ts`（7/7）、`drafts.test.ts`（25/25）共 39 项全过；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与免重签热更新纯净基线打包全流程通过。

---

### PATCH-011: 扁平化机器人可折叠分组标签页 + 修复 `main` 切出标签页
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求标签页按机器人作为可展开/收起的分组、逻辑更扁平化，并修复选中 `main` 等会话时自动切出标签页退回单页对话的嵌套问题）
- **补丁分类**：本地拓展与交互修复（`local-extension`）
- **基准版本**：`v0.1.181`（commit `4556df2`）
- **状态**：`ready`（已产出免重签热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-010-011/`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0011-flat-bot-grouped-thread-tabs.patch`（SHA-256: `a1bde330378ff5b76658a1bca8ae1e8aeffb943088c06cd15b4477148438b47c`，5 文件，+934 / -105）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `174ea45`）
- **问题根因与改动摘要**：
  1. **根治 `main` 切出标签页**：原 `useThreadTabsShown` 仅在单机器人线程数 `> 1` 时显示标签栏，且交接/例行/已关闭线程仅在当前选中时入列；点击 `main` 导致前序标签消失、数量降为 1 进而卸载整个标签栏退回单页模式。现开启 `threadTabs` 后始终保持在标签页模式（含单线程 `main`），并在 `sessionStorage` 记住本会话打开过的非自有线程直到手动点 `×` 关闭（关闭非自有标签仅移出标签条，不改动服务端归档状态）。
  2. **扁平化机器人可折叠分组**：新增 `src/components/thread-tab-groups.ts` 并重构 `src/components/HeaderThreadTabs.tsx`，将每个机器人渲染为同一扁平 `tablist` 内的可展开/收起分组胶囊（展开/收起状态持久化至 `localStorage`；收起态显示标签计数与运行/待确认/未读状态点；展开态下任意机器人的任意线程均可一键扁平直达切换；非当前机器人分组支持悬停 `×` 移出标签条与行内 `+` 新建会话；Electron 无边框顶栏补充 `-webkit-app-region: no-drag` 确保所有分组按钮可点）。
  3. **零回归兼容**：保留 `thread-tabs.ts` 原导出，未开启 `threadTabs` 时 `ChatHeadPill` / `ThreadSwitcherPill` 行为完全不变。
- **验证状态**：
  - 已通过：5 套标签页与顶栏回归测试 **31/31** 全过（`HeaderThreadTabs.dom.test.ts` 11、`thread-tab-groups.test.ts` 3、`thread-tabs.test.ts` 7、`ChatHeadPill.test.ts` 4、`ThreadSwitcherPill.dom.test.ts` 6）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与免重签热更新纯净基线打包全流程通过。

---

### PATCH-012: 对话历史滚动防回跳底部加固
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（实测反馈滑动历史时仍易突然跳转到最近一条消息）
- **补丁分类**：本地问题修复（`local-bugfix`，叠加在 `PATCH-009` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-009`）
- **状态**：`ready`（已产出免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-012-013/`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0012-chat-scroll-release-on-upward-scroll.patch`（SHA-256: `d39cb0759e7b297dd074e1c71672d32eac06f15527b1da5f75a2f73767c8b0f4`，2 文件，+88 / -13）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `53deed6`）
- **根因与改动摘要**：
  1. **macOS 悬浮滚动条与非滚轮上滑立即解绑跟随**：macOS 默认悬浮滚动条位于 `clientWidth` 内部（原 `offsetX >= clientWidth` 恒为假），且 `onScroll` 遇到向上滚动时原状态机在 `following` 态静默忽略 `leftEnd`，导致用户上滑后 `followRef` 仍为 `true`，下一次任意 resize/新消息/状态变化就会立刻把视口拉回最底部。现 `onPointerDown` 放宽至末端 18px 悬浮滚动条区，并在 `onScroll` 检测到 `moved < -1 && !atLiveEnd` 时立即解绑底部跟随。
  2. **阻断零增量触控板与非向下滚动误重新锁底**：`onWheel` 跳过 `deltaY === 0`（水平漂移/手势起止噪声），仅在 `deltaY > 0 && nearEnd()` 时恢复跟随；`onTouchMove` 仅在明确下划且触底时恢复；`onScroll` 仅在真实向下滚动（`moved > 0 && movingDown`）触底时触发 `reachedEnd`，防止布局收缩或程序微调误将用户锁回底部。
  3. **可靠中断残留平滑滚动动画**：引入 `smoothScrollingRef` 追踪进行中的平滑滚动，脱离底部跟随时立即以瞬时 `scrollTo({ top: el.scrollTop })` 刹停。
- **验证状态**：
  - 已通过：5 套滚动回归测试 **102/102** 全过（含新增 macOS 悬浮滚动条上滑与 `deltaY=0` 触控板噪声回归用例）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与纯净基线热更新打包全过。

---

### PATCH-013: 标签页逻辑扁平化与纯布尔选择态解耦
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（指出扁平化核心是逻辑扁平化、不设立特权对象、仅以布尔选中解耦，点击其他机器人对话不应重排全局标签页）
- **补丁分类**：本地架构重构与交互优化（`local-extension`，叠加在 `PATCH-011` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-011`）
- **状态**：`ready`（已产出免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-012-013/`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0013-flat-tabs-selection-decoupled.patch`（SHA-256: `58645a3b52e7c589dfec297da1687aa889d867d64c169bc4e6d304c02253f39a`，4 文件，+240 / -284）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `9f7bafa`）
- **改动摘要**：
  1. **取消特权「当前机器人」特殊对象**：将标签条拆分为三层正交状态——固定规范拓扑序（按 `allBots` 顺序，点击任何机器人或会话永不重排、永不置顶、永不因活跃度重算截断）、每机器人独立布尔展开态（`omb-thread-tab-groups-expanded`，仅在点击该分组开关时翻转，切会话不牵连其他分组）、纯布尔选中态（`hasSelectedTab` 与 `selected`，仅驱动高亮与滑动底条）。
  2. **全分组同构渲染**：所有机器人分组采用完全一致的组件结构（头像资料钮 + 名称/计数/箭头展开布尔钮 + 悬停/触控隐藏钮 + 展开态平铺标签与行内 `+` 钮），净减 44 行分支代码。
- **验证状态**：
  - 已通过：6 套标签页与触控测试 **37/37** 全过（含新增跨机器人点击顺序与展开布尔完全不变性测试）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与纯净基线热更新打包全过。

---

### PATCH-014: 收件箱直跳标签页与统一分页视图
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求收件箱打开的对话直接跳转到标签页中，并支持分页/分屏视图，不再单独给独立状态）
- **补丁分类**：本地交互统一与分屏增强（`local-extension`，叠加在 `PATCH-011` + `PATCH-013` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-011` + `PATCH-013`）
- **状态**：`ready`（已产出免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-012-014/`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0014-inbox-direct-tabs-and-split-view.patch`（SHA-256: `a1929bf28fc317b68c69fb700dcde5153d58155be87e3bd5c206530c93599f09`，10 文件，+150 / -14）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `9052998`）
- **改动摘要**：
  1. **收件箱对话直跳标签页**：开启 `threadTabs` 时，`openThreadBeside` 对机器人会话返回 `false`，`InboxPanel` 中点击任何非阻塞待审批的机器人对话行（以及置顶、进行中、已完成、通知与「在对话中打开」）一律直接跳入顶栏标签页并定位消息，不再单独弹出抽屉或滞留在收件箱阅读态。
  2. **标签栏统一驱动分页/分屏视图（零独立状态模型）**：在 `store.tsx` 中开启 `threadTabs` 时切换左侧主标签页不再清空右侧分屏槽位；在 `HeaderThreadTabs.tsx` 顶栏新增一键「分页视图」开关（`Columns2`）与任意标签页 **`⌥+点击`** 分屏打开/关闭能力，右侧分屏中的标签页在同一扁平标签条上以纯布尔态 `data-tab-split` 高亮标识，分屏顶栏新增一键左右视图互换按钮（`ArrowLeftRight`），兼容 brand-new `main` 单线程分屏打开。
- **验证状态**：
  - 已通过：7 套收件箱/分屏/标签页与触控测试 **66/66** 全过；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与纯净基线热更新打包全过。

---

### PATCH-015: 标签页横向滑动丝滑修复 + 分屏崩溃修复 + 右键标签页分页菜单
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（实测反馈标签页左右滑动卡顿且只能滑一小块、点击分页按钮报错，并明确分页应支持右键标签页触发）
- **补丁分类**：本地稳定性修复与交互补齐（`local-bugfix`，叠加在 `PATCH-013` + `PATCH-014` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-011`–`014`）
- **状态**：`ready`（已产出免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-015/`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0015-tabs-smooth-scroll-split-fix-and-context-menu.patch`（SHA-256: `c1f0bdd35ece3c37b0d815261752d3b9feebf13036bcedef1f50e4442218ad7e`，4 文件，+207 / -21）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `59c8371`）
- **根因与改动摘要**：
  1. **修复点击分页报错**：`HeaderThreadTabs.tsx` 在 `useStoreSelector` 内返回了新分配对象 `{ botId, threadId }`，打开分页使 `forkPanel` 非空后触发 React 19 `useSyncExternalStore` 快照引用不稳定循环报错；改为直接订阅稳定引用 `state.forkPanel` 并在外部派生，且在单测内置快照引用稳定性守卫防止复发。
  2. **彻底消除标签条左右滑动卡顿与截断**：
     - 为 `[data-thread-tabs]` 与 `[role="tablist"]` 显式加 `-webkit-app-region: no-drag !important`，避免 Electron 顶栏拖拽区在标签间隙/分隔线处截断触控板滑动；
     - 为 `useSlidingIndicator` 传入显式 `layoutKey` 依赖并仅观察容器与活动标签（消除滚动期无依赖 `useLayoutEffect` 每帧重建全量 `ResizeObserver` 导致的布局抖动）；
     - 边缘渐隐测量改为 `requestAnimationFrame` 节流且值不变跳过更新；`.thread-tab` 改为 `shrink-0`，滚动容器增加 `overscroll-x-contain`，原生横向触控板直走合成线程不拦截。
  3. **新增标签页右键分页菜单**：右键点击任意标签页通过 Portal 弹出浮动菜单，支持 **「在右侧分页打开 / 关闭右侧分页」**、**「左右视图互换」**、重命名与关闭标签页（同时保留 `⌥+点击` 与顶栏分屏开关）。
- **验证状态**：
  - 已通过：4 套标签页与触控测试 **29/29** 全过（含新增右键菜单与 `useStoreSelector` 引用稳定性门禁）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与纯净基线热更新打包全过。

---

### PATCH-016: 对话滑动期间用户/Agent 消息展开与收起抖动和跳转根治
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（实测反馈滑动对话历史仍会出现以用户/Agent 消息的展开/收起状态为核心的抖动和跳转）
- **补丁分类**：本地对话滚动与折叠稳定性修复（`local-bugfix`，叠加在 `PATCH-009` + `PATCH-012` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`015`）
- **状态**：`ready`（已产出免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-016/`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0016-transcript-expand-collapse-scroll-stability.patch`（SHA-256: `bc7029bacc70460f2845b265ea3c6a478f0606706646e0355538d623a1d435e1`，14 文件，+380 / -63）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `c643b39`）
- **根因与改动摘要**：
  1. **修正顶部跨视口消息与折叠芯片的 `ResizeObserver` 锚点（消除点击展开/收起反向跳转）**：原 `viewportAnchor` 复用 `rowsInView`（其 `rank` 优先选中视口内**第二行** `box.top >= view.top` 而非顶部跨视口首行，且 `TurnNarrationRun`/`ActivityRun` 缺少锚点标记），导致长用户消息或 `Worked for` 折叠芯片在视口顶部展开/收起时，锚定的下一行发生 `±600px` 偏移并被 `onTranscriptResize` 反向顶推 `scrollTop` 跳飞。现新增 `topVisibleAnchor` / `anchorContentTop` 按 DOM 顺位锁定最顶可见行或顶层折叠芯片（`data-fold-id`），且主锚点卸载时不误降级到下方行，严格保证仅补偿**视口上方**的异步高度变化，视口内展开/收起 `delta === 0` 零跳转。
  2. **按完整对话历史计算回合折叠与规范 Run 键（消除滑动过窗口边界时的自发炸开/重折）**：原 `groupTranscript(windowedMessages)` 与 `roomTurnFolds(windowedMessages)` 仅基于当前 120–240 行窗口切片计算折叠，一旦上滑导致某回合的终结回复滑出窗口底边，该回合的 `Worked for` 工具步或房间 Agent 叙述气泡会瞬间从折叠态**炸开**为数十条独立行，下滑回来又瞬间**坍缩**重折。现改为基于完整分支 `transcript` 计算回合折叠、工时与规范 `run:${firstStepId}` 键，跨窗口步进全程拓扑与高度零突变。
  3. **跨窗口卸载持久化展开/收起状态**：新增有界 LRU 模块 `src/lib/transcript-expansion.ts`（600 条上限），挂载首帧同步读取，在 `Bubble`（长用户消息/跨机器人长请求/源码视图）、`RoomTextMessage`、`TurnNarrationRun`、`ActivityRun`、`ToolActivity` 与 `AttachmentGallery` 中持久保持展开/收起状态，滚动滑出再滑回不再静默重置坍缩。
  4. **收敛历史用户消息入场位移动画**：`ChatView` 仅对新发送的 `optimistic-*` 用户消息启用 `animate-msg-in`（`translateY(4px)`），避免历史用户消息随窗口滚动挂载时触发 4px 视觉与包围盒抖动。
- **验证状态**：
  - 已通过：15 套对话/滚动/折叠测试 **160/160** 全过（含新增顶部跨视口消息展开收起零跳转、顶层 `data-fold-id` 芯片零跳转、窗口切底不炸开回合与规范 Run 键、以及展开态持久化单测）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与纯净基线热更新打包全过。

---

### PATCH-017: 历史会话滚动与展开/折叠链条架构简化（自然运行）
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求用更清晰简洁的逻辑和框架简化历史会话展开/折叠与滚动互动链条，让浏览器自然运行）
- **补丁分类**：本地对话滚动架构简化与根治（`local-bugfix`，叠加在 `PATCH-009` + `PATCH-012` + `PATCH-016` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`016`）
- **状态**：`ready`（已产出免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-017/`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0017-simplify-transcript-scroll-and-native-anchoring.patch`（SHA-256: `8f59a15e03e001f86452936cdd92d12ebc4d522173bb24cdb9e343a2adf35a97`，8 文件，+164 / -250，**净减 86 行**）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `35d9f37`）
- **根因与架构简化摘要**：
  1. **修复 `rowBox()` 对折叠消息测高完全失真的底层缺陷**：原 `rowBox()` 在 `display: contents` 行上调用 `Range.selectNodeContents(row).getBoundingClientRect()`，Chromium 中 `Range` 会无视 `max-h-40 overflow-hidden`（折叠长用户消息）与 `max-h-64 overflow-auto`（工具输出），返回数千像素的未裁剪文本高度，直接破坏 `firstRowEndingBelow` 二分查找与所有视口行定位。现改为直接聚合子元素 `getBoundingClientRect()`，严格尊重 CSS 裁剪盒、保持单调有序且零 `Range` 分配。
  2. **恢复浏览器原生 CSS 滚动锚定，拆除与触控板打架的 JS `ResizeObserver` 重写**：阅读历史（`!following`）时对 `scrollRef` 开启原生 `overflow-anchor: auto`（仅在跟底 `following` 时设为 `overflow-anchor: none`，并对顶部哨兵/加载转圈/底部输入状态标记 `[overflow-anchor:none]`）；彻底删除 `onTranscriptResize` 中的 JS `viewportAnchor` 改写，使异步高度变化与消息展开/收起由 Chromium 合成器同帧原子完成，不再滞后一帧改写 `scrollTop` 或打断 macOS 触控板惯性。
  3. **简化历史窗口步进并杜绝上下触发区重叠抖动**：删除随 `startIndex` 变更反复重连触发级联翻页的 `IntersectionObserver`；去掉 `stepWindow` 的 `startTransition` 多帧延迟；将边缘触发带收敛为最大 600px 且不超过可滚行程 25%（杜绝折叠工具步多时上下触发区重叠导致每滑一下就拆装 DOM）；窗口步进锚定改用幂等视觉偏移差 `actualVisualTop - held.visualTop`（原生 CSS 锚定已生效时 `drift === 0`，JS 零写入 `scrollTop`）。
- **验证状态**：
  - 已通过：13 套对话/滚动/折叠回归测试 **129/129** 全过（含 `rowBox` 折叠子元素盒测高、阅读历史 `ResizeObserver` 零改写 `scrollTop`、短折叠窗口中段滚动零步进回归用例）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与纯净基线热更新打包全过。

---

### PATCH-018: 分页标准化（统一标签栏双标签页并排工作区 + 取消收件箱独立单页对话设计）
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求将分页直接标准化为当前标签页项的并排呈示，支持两个标签页平等同时存在，并取消原本独立从收件箱打开的单独对话页设计）
- **补丁分类**：本地核心交互架构升级（`local-extension`，叠加在 `PATCH-011` / `PATCH-013` / `PATCH-014` / `PATCH-015` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`017`）
- **状态**：`ready`（已产出并直接激活免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-018/`，窗口内按 `⌘R` 即刻生效）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0018-standardized-dual-tab-split-workspace.patch`（SHA-256: `e18932f760bf84e505452539b5058a277a9ac887944a3dc43815ffc0ac18fc69`，18 文件，+1341 / -185）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `994943b`）
- **改动摘要**：
  1. **标准化双标签页并排工作区（`SplitTabWorkspace`）**：启用 `threadTabs` 且打开第二个机器人标签页时，不再使用旧版收件箱窄侧栏抽屉 `ForkPanel`（消除双顶栏、窄 440px 侧栏及与右侧 Files/Settings 面板的强互斥）；改为在主聊天区渲染**单条横跨左右双栏的统一标签栏** + **左右完全平等对等、可拖拽与键盘调节比例（默认 50/50、28%–72% 持久化、双击复原）的双栏 `ChatView`**，左右两栏共享简洁一致的 38px 扁平窗格栏（顶部聚焦指示条、机器人资料钮、会话标题、紧凑模型选择器、置顶/分享/菜单、左右互换与关闭当前分页钮）。
  2. **双标签同时存在与正交聚焦态（`splitActivePane`）**：在 `HeaderThreadTabs` 中同时高亮并标注左右两个已打开标签（`PanelLeft` / `PanelRight` 标识与高对比伴随标签底色，滑动底条实时跟随当前聚焦窗格）；点击已打开的左/右标签仅聚焦对应窗格不重复开页，点击第三标签自动载入当前聚焦窗格；右键标签菜单支持显式「在左侧分页打开 / 在右侧分页打开 / 关闭左侧分页（平滑晋升右栏） / 关闭右侧分页 / 左右视图互换」及完整键盘导航；右侧窗格完整支持消息编辑乐观更新、队列插队同步与快捷键切换。
  3. **彻底取消收件箱独立单页对话设计**：启用 `threadTabs` 后，点击收件箱中任意带源会话条目（含待确认 `needs-you`、回复类消息、快捷回复、置顶/进行中/已完成会话）一律直跳统一标签栏或当前聚焦分页（非聊天视图下自动切回聊天视图并去重），不再落入旧版收件箱独立单页对话阅读态或独立侧边抽屉。
- **验证状态**：
  - 已通过：独立 UX/状态/视觉与无障碍审查（全部 4 项 P0、5 项 P1 及核心 P2 均闭环修复）；12 套核心回归测试 **339/339** 全过（含新增 `SplitTabWorkspace.dom.test.ts`、双标签交互与右键菜单、右栏设置/删 bot/编辑乐观更新及收件箱直跳用例）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck`、`pnpm i18n:check` 与纯净 `v0.1.181` 全量 18 补丁重放热更新打包全过。

---

### PATCH-019: 右侧栏文件 IDE 目录树自动展开定位到当前文件（Auto-Reveal）
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求在文件 IDE 视图时，目录树视图同步自动展开并定位到当前打开的文件）
- **补丁分类**：本地 IDE 体验增强（`local-extension`，叠加在 `PATCH-002` + `PATCH-007` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`018`）
- **状态**：`ready`（已产出并直接激活免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-019/`，窗口内按 `⌘R` 即刻生效）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0019-workspace-explorer-auto-reveal-in-tree.patch`（SHA-256: `3a81725ba465d987c572d612078331bc13fe66bb1679ed6cc39bfdc7b605de3b`，3 文件，+198 / -2）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `57b4181`）
- **改动摘要**：
  1. **祖先目录链自动展开与并发懒加载**：在 `src/lib/workspace-explorer.ts` 新增 `ancestorDirectoriesOf(relPath)`；在 `WorkspaceExplorer.tsx` 中监听 `activeTabPath`、`showTreePane` 与 `revealNonce`，无论是从对话链接/变更列表外部打开深层文件、切换或再次点击文件标签、还是在窄栏模式下切回目录树，均自动并发拉取并展开缺失的全部祖先目录（若目标含点目录/点文件自动开启隐藏文件显示，外部打开时自动清空旧筛选条件）。
  2. **自动高亮并滚动定位（不与人工操作打架）**：当目标文件节点渲染完成后自动执行 `scrollIntoView({ block: "nearest", inline: "nearest" })`；通过 `lastScrolledRevealKeyRef` 保证每次切换/显式点击仅定位一次，不干预用户后续手动折叠文件夹或自由滚动目录树。
- **验证状态**：
  - 已通过：5 套文件 IDE 与触控回归测试 **69/69** 全过（含深层嵌套文件外部打开自动展开、跨目录切标签自动重新展开与滚动定位用例）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与纯净 `v0.1.181` 全量 19 补丁重放热更新打包全过。

---

### PATCH-020: 分屏工作区左右双栏各自保有独立标签条
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（实测 `PATCH-018` 后指出：侧边页应保有自己的独立标签条，而非两栏共享一条全局顶部标签栏）
- **补丁分类**：本地核心交互重构（`local-extension`，叠加在 `PATCH-018` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`019`）
- **状态**：`ready`（已产出并直接激活免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-020/`，窗口内按 `⌘R` 即刻生效）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0020-split-pane-independent-tab-strips.patch`（SHA-256: `f364b77a766170afe31413cca5a85c27e679c56a3c5ee107f6acc78ea74b64ae`，11 文件，+556 / -558）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `8847b90`）
- **改动摘要**：
  1. **左右双栏各自拥有独立 `HeaderThreadTabs`（`pane="left"` / `pane="right"`）**：移除 `SplitTabWorkspace` 中横跨两栏的单一全局顶栏与 `ChatView` 里的简化面包屑栏；改为左右两栏各自顶部独立挂载一套完整的 `data-chathead-tabs` 标签栏与控制区（各自独立的机器人分组展开/隐藏持久化键、横向滚动条、滑动激活底条与右键菜单），切标签加载期间侧边页标签条持久常驻零闪烁。
  2. **严格按栏路由与完全独立生命周期**：点击左栏标签条只切左分页、点击侧边页标签条只切侧边页，不再受跨栏焦点猜测影响；移除左右查看同一会话时误关侧边页的耦合逻辑，允许两栏完全独立切换或对照阅读同一长会话，并在另一栏已打开的标签上以细微图标标示。
  3. **分屏顶栏视觉收口**：左栏保留左上卡片圆角、右侧与分割线平齐；侧边页左侧与分割线平齐、保留右上卡片圆角（有 Files/Settings 侧栏时自动收敛），并以顶部 2px 强调条标示当前聚焦窗格。
- **验证状态**：
  - 已通过：8 套分屏/标签页/收件箱/IDE 回归测试 **63/63** 全过（含双栏独立 `HeaderThreadTabs` 挂载、加载期常驻、左右栏独立路由/展开态与右键菜单用例）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与纯净 `v0.1.181` 全量重放热更新打包全过。

---

### PATCH-021: 取消对话列表底部跟底锁定特殊状态，仅保留普通直达底部按钮
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求取消对话框拉到底部时进入的“最新对话锁定跟底”特殊状态，只保留一个普通点击下拉到底部的按钮）
- **补丁分类**：本地交互精简（`local-extension`，叠加在 `PATCH-017` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`020`）
- **状态**：`ready`（已产出并直接激活免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-021/`，合并包含 `PATCH-020` 与 `PATCH-021`，窗口内按 `⌘R` 即刻生效）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0021-remove-sticky-bottom-follow-mode.patch`（SHA-256: `ea8104d6711d62959beb396a22e13e532a68267e030c9a3aa7ab8ca992aa4a22`，4 文件，+209 / -334，**净减 125 行**）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `870e4cb`）
- **改动摘要**：
  1. **彻底移除粘滞跟底（`following`）特殊模式**：删除 `use-transcript-viewport.ts` 中的 `TranscriptFollow` 锁定状态机、`followBottomGrowth` 尺寸监听自动拉底以及新消息/流式输出时自动把 `scrollTop` 强拉到底部的逻辑；`ChatView` 与 `GroupView` 始终保留原生 CSS `overflow-anchor: auto`。
  2. **普通直达底部按钮（非状态切换）**：`atEnd` 降级为纯几何观察值（仅决定是否显示 `↓` 按钮与未读分隔线淡出），点击按钮后只执行一次常规滚动到底部（若历史窗口被截断则同步回到尾部窗口），不会进入或锁定任何特殊模式；用户中途手动反向滚动立即中止平滑滚动。
  3. **保留必要的一次性落位**：首次打开无记忆位置的对话以及用户刚发送新消息时，各自执行一次性滚到底部落位，之后完全交还自由滚动。
- **验证状态**：
  - 已通过：8 套滚动/窗口/未读分隔/分屏标签回归测试 **87/87** 全过；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与纯净 `v0.1.181` 全量 21 补丁重放热更新打包全过。

---

### PATCH-022: 对话视口稳定三不变式（真实块盒 + 逻辑原子 Turn + 点击原位钉锚）
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求用更优雅的算法解决上下文展开与压缩期间的视图滑动不稳定）
- **补丁分类**：本地核心稳定性算法（`local-extension`，叠加在 `PATCH-017` + `PATCH-021` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`021`）
- **状态**：`ready`（已产出并直接激活免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-022/`，窗口内按 `⌘R` 即刻生效）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0022-transcript-atomic-boxes-and-click-pin-anchor.patch`（SHA-256: `eab4e279a20974c6db6198447c6e84cfaa6b6ba39c24a817bc10c2d4aa3fe1b4`，12 文件，+377 / -93）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `dbf96da`）
- **改动摘要**：
  1. **真实块盒 `.transcript-row` 与规范 `data-mid`**：移除 `ChatView` 与 `GroupView` 顶层消息行及 `TurnNarrationRun` / `ActivityRun` 外层的 `display: contents`，改用无堆叠上下文裁剪副作用的真实块盒 `.transcript-row`（保留全部悬浮菜单/表情气泡正常显示），并给折叠态 Turn/Run 挂载首个真实消息 `data-mid`，消除 Chromium `ScrollAnchor` 无盒丢锚与 `rowsInView` 盲区。
  2. **逻辑原子 Turn 发射**：重构 `activity-runs.ts` 的 `groupTranscript`，已结束 Turn 在当前窗口内首个可见步骤处即按 `turnId` 去重原子发射，彻底消灭窗口半截切分 Turn 时整段消失再突现的剧烈高度跳变。
  3. **上下文压缩持久化 + 点击原位钉锚不变式（`src/lib/transcript-stability.ts`）**：`CompactionChip`、`ToolActivity`、`ActivityRun`、`TurnNarrationRun`、长用户消息与 webhook `<details>` 统一升级为受控持久化 `useAnchoredToggle`（内部可变正文标记 `[overflow-anchor:none]`，点击前后在 `useLayoutEffect` 中同步补偿 `scrollTop += Δ`，确保按钮/标题像素位置 0 偏移，且长消息顶部已滚出视口时自动钉底保留按钮在鼠标下）。
- **验证状态**：
  - 已通过：7 套视口稳定/分组/滚动/分屏回归测试 **111/111** 全过（含新增 `transcript-stability.test.ts` 与半截 Turn 原子发射用例）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 与纯净 `v0.1.181` 全量 22 补丁重放热更新打包全过。

---

### PATCH-023: 右侧栏 IDE 线程打开状态有界 LRU 记忆（PATCH-002 增强）
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求补丁 2 的 IDE 页面能够记忆一定数量线程的打开状态）
- **补丁分类**：本地 IDE 体验增强（`local-extension`，叠加在 `PATCH-002` / `PATCH-004` / `PATCH-007` / `PATCH-019` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`022`）
- **状态**：`ready`（已产出并直接激活免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-023/`，窗口内按 `⌘R` 即刻生效）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0023-workspace-explorer-thread-state-memory.patch`（SHA-256: `93531e9a952ec68cdede57d2e7ca5f7cb6ec9dab1b05f01bb3c506713b9d0d15`，6 文件，+1067 / -53）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `195d729`）
- **改动摘要**：
  1. **双层有界 LRU 线程记忆引擎（`src/lib/workspace-explorer-thread-state.ts`）**：默认记忆最近 **24 个活跃线程**（`MAX_EXPLORER_THREAD_STATES = 24`）的 IDE 打开状态；未打开任何文件/目录或未改根目录的空白线程不写入也不淘汰已记忆线程，主动关闭某线程全部标签并折叠目录后自动清理其记录。
  2. **会话内零延迟缓存 + 跨重载持久化**：会话内通过按存储实例隔离的 `WeakMap` 内存 LRU 瞬时恢复已加载文件、未保存编辑草稿（`dirty`/`draft`）、光标行列与目录树滚动位；同步持久化至 `localStorage`（`omb-explorer-thread-states-v1`，带损坏 JSON 容错与配额紧张渐进淘汰），按 `⌘R` 重载或重启后自动恢复打开标签、当前标签、预览/源码/编辑模式、展开目录链、隐藏文件开关、目录树显隐与线程独立自定义根目录，并对当前标签与展开目录按需懒加载。
  3. **线程切换体验修复**：`ComputerFilesPane` 改按 `botId:threadId` 挂载 `WorkspaceExplorer`（同时保留原位 `threadId` 切换支持与 `useLayoutEffect` 首帧宽度测量消除宽屏切换闪烁）；修复 `ComputerPanel` 切换同机器人不同线程时把右侧栏从 `Files` 视图强行踢回 `Screen` 的问题（仅当同线程切换电脑运行目标时才自动切回 `Screen`/`Browser`）。
- **验证状态**：
  - 已通过：5 套 IDE 与触控回归测试 **78/78** 全过（含新增 LRU 淘汰/配额裁剪/草稿留存/重载恢复/原位切换用例）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck`、`pnpm i18n:check` 与纯净 `v0.1.181` 全量 23 补丁重放热更新打包全过。

---

### PATCH-024: 对话商空间优先折叠与原子视口窗口化（T2）
- **记录时间**：2026-11-27
- **需求发起**：王亦梁（要求落地前端商空间优先折叠与窗口化方案 T2）
- **补丁分类**：本地核心拓扑窗口架构（`local-extension`，叠加在 `PATCH-017` / `PATCH-021` / `PATCH-022` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`023`）
- **状态**：`ready`（已产出并直接激活免重签纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-024/`，窗口内按 `⌘R` 即刻生效）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0024-quotient-space-transcript-windowing.patch`（SHA-256: `e604c3a53322db0635fc6ffec61f85ff8dea495702dc5090df5b7793fb6de3a5`，8 文件，+550 / -90）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `d6d94c9`）
- **改动摘要**：
  1. **商空间 $Q = M / \!\sim$ 优先窗口化（`src/lib/transcript-quotient.ts`）**：在 `ChatView`（单聊）与 `GroupView`（房间）进入 `useTranscriptViewport` 之前，先在全量分支上完成已结算 `TurnFold`、连续 `ActivityRun` 与房间工作笔记 `roomTurnFolds` 的等价类归约，产出不可分原子商节点数组 `Q`。视口窗口化直接对 `Q` 切片，从拓扑根源保证：（a）任意窗口切片天然拓扑闭合，永不跨边界撕裂折叠块或使步数统计在滚动时跳变；（b）含数十上百步工具调用的折叠回合只占 1 个商槽位，根治工具密集对话的窗口饥饿与频繁翻窗。
  2. **单遍 $O(N)$ 折叠与 $O(1)$ 双向映射**：将 `activity-runs.ts` 的 `settledTurnFolds` 与 `turnDurations` 由 $O(N^2)$ 优化为单遍 $O(N)$；在 `use-transcript-viewport.ts` 中新增 `ViewportRow`（`memberIds` + `anchorId`）及 $O(1)$ `rowIndexById` 映射，确保搜索跳转内部折叠步骤、跨重载从折叠行 `anchorId` 恢复位置、文本选区保活、前插分页触发首部 `ActivityRun` 合并时的边界识别以及离开会话裁剪 `trimHeldMessages(keepFromId)` 全部精确保拓扑。
  3. **流式尾部无抖动组合（`useLiveTailRows`）**：在 `src/state/live-reply.ts` 新增 `useLiveTailRows`，流式输出期间保持历史商块引用不变，历史消息列表零重渲染。
- **验证状态**：
  - 已通过：10 套商空间/分组/视口/流式稳定回归测试 **151/151** 全过（含新增 `transcript-quotient.test.ts` 与 `use-transcript-viewport.test.ts` 商块聚焦/合并前插/卸载裁剪用例）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck`、`pnpm i18n:check` 与纯净 `v0.1.181` 全量 24 补丁重放热更新打包全过。

---

### PATCH-025: Antigravity CLI `session/resume` 进程重启防双份 MCP 叠加修复
- **记录时间**：2026-11-28
- **需求发起**：王亦梁（排查 Nimbus 在 Antigravity CLI 下再次无法开线程/协作的真实根因后批准落地）
- **补丁分类**：本地根治修复（`local-bugfix`，叠加在 `PATCH-001` 与 `PATCH-003` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`024`）
- **状态**：`ready`（已产出并激活免重签热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-025/`；含服务端驱动改动，需按 `⌘Q` 彻底退出后重开 OpenMausBot 生效，零 `.app` 修改与零重签）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0025-antigravity-cli-restart-before-resume.patch`（SHA-256: `4e0187723e9bb05db86d30b0bb31ed007177307959218396aaee8dacb5164a80`，3 文件，+63 / -5）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `abd538a`）
- **根因与改动摘要**：
  1. **实证根因**：原生 `agy acp` 复用常驻子进程并在 `sessionKey`（系统提示/MCP 配置）变化时执行 `session/resume`，因为每轮 HTTP MCP 携带新令牌请求头，原生 CLI 不会卸载旧服务器，而是将原 `agents`/`data`/`composio` 与新哈希副本 `agents_<8hex>`/`data_<8hex>`/`composio_<8hex>` 同时挂载，使 Nimbus 总工具定义从 `51,608 B` 翻倍至 `103,216 B`，触发 CLI ~59–60 KB 预算静默丢弃全部 `>= 1,024 B` 工具（含 `start_thread`、`manage_room`、`coordinate_bots`、`propose_team_setup`、`trigger`），且旧副本调用报 `unauthorized`。
  2. **核心修复（`server/drivers/acp/core.ts` & `server/drivers/antigravity.ts`）**：将 `AcpSupport.restartOnMcpChange` 泛化为 `boolean | ((init: unknown) => boolean)`，在活跃会话因 `sessionKey` 变化需 `session/resume` 重建时，若条件为真则先退出并拉起新子进程，再以同一 `sessionId` 恢复历史上下文；在 `antigravity.ts` 设为 `antigravityCliTakesHttpMcp`，仅针对原生 `agy acp` 生效（冷启仅 ~60 ms，且 `sessionKey` 未变时继续保持 0 ms `session live`），不影响旧版慢速 Python 桥接。
  3. **回归锁定（`server/drivers/antigravity-native-cli.test.ts`）**：新增三轮会话回归用例，验证同配置第二轮零重启复用进程、MCP/系统变更第三轮先重启进程再按原 `sessionId` 执行 `session/resume`。
- **验证状态**：
  - 已通过：4 套 Antigravity/ACP/预算测试 **160/160** 全过；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 通过；纯净 `v0.1.181` 全量 25 补丁重放热更新打包、激活与 `.app` 签名未变动核验通过。
  - 待用户实机验证：按 `⌘Q` 彻底退出重开 OpenMausBot 后，验证 Nimbus 跨多轮会话恢复下 `coordinate_bots` / `start_thread` / `manage_room` 持续稳定可用。

---

### PATCH-026: 服务端原子回合排空与无损热重载
- **记录时间**：2026-11-28
- **需求发起**：王亦梁（要求保护正在运行的线程，至少在一轮上下文原子动作完整的意义上不因热更新重载被强行中断）
- **补丁分类**：本地热更新基础设施（`local-infrastructure`，叠加在 `PATCH-008` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`025`）
- **状态**：`ready`（已产出并安全落盘免重签热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-026/`，未中断当前运行中线程；待当前活跃轮次自然空闲后重开一次激活，此后所有服务端热更新均支持免 `⌘Q` 原子回合排空无损重载）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0026-atomic-turn-drain-and-reload.patch`（SHA-256: `178fe8470b876d0912fc5bcbe027abb9dd3e984238edbe2d03dd64e360ffb448`，9 文件，+1278 / -10）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `4cfb39e`）
  - 配套脚本增强：`openmausbot-patches/scripts/apply-local-update.py`（新增 `drain-reload` 与 `apply --drain-reload`）与 `build-local-update.sh`（生成 `安全排空并重载热更新.command`）
- **改动摘要**：
  1. **原子回合排空状态机（`server/local-update-drain.ts`）**：启动时捕获运行中热更新版本号与入口 SHA-256，按与 `desktop-server-entry.mjs` 一致的 containment + SHA-256 规则实时校验 `active.json`，精确区分待生效服务端更新与纯 UI 更新；进入排空态后持续追踪单聊、房间与例行任务的活跃原子回合，绝不打断任何运行中轮次；待全部活跃回合归零并经 300 ms 落盘宽限二次复核后干净退出，由桌面壳内置 `serverSupervisor` 在 1 秒内无感拉起新版服务端。
  2. **队列持久化保底门禁（`server/admission.ts` / `server/routes/channels.ts` / `server/index.ts`）**：排空期间所有新到达的单聊、房间、自启线程与事故消息全部通过现有持久化队列落盘 `messages.db`（新服务端拉起后自动 `drainQueuedSends()` / `drainQueuedChannelSends()` 接续执行），后台协作/例行派发平滑顺延；支持 `cancelDrain()` 随时取消并立即恢复派发。
  3. **双重入口与权限保护（`server/routes/local-update.ts` / `server/request-auth.ts` / `src/components/LocalUpdateBanner.tsx`）**：新增受 `ownerOrAdmin` 与 `loopbackMutationToken` 保护的 `/api/local-update/{status,drain-reload,cancel-drain}`（Hosted/Cloud 禁用），桌面端自动浮现轻量状态卡展示正在执行原子回合的线程名单并提供「等本轮完成后无损重载 / 取消排空 / 刷新界面生效」一键按钮，同时支持命令行 `apply-local-update.py --drain-reload` 实时观测排空进度。
- **验证状态**：
  - 已通过：5 套回归测试 **124/124** 全过（含新增 `local-update-drain.test.ts` 6 项核心用例：服务端/纯 UI 指纹区分与防篡改、双活跃回合全程不中断至归零后 300ms 宽限单次重启、取消排空立即恢复队列、信号文件防过期/防循环、准入队列门禁、权限路由门禁）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 通过；纯净 `v0.1.181` 全量 26 补丁重放构建与落盘验证通过。

---

### PATCH-027: Antigravity 长生成静默防误杀、进展心跳与长文件分段写入修复
- **记录时间**：2026-11-28
- **需求发起**：王亦梁（排查政枢在「科学布尔什维与历史唯物主义主线」两次 11–15 分钟无反应根因并要求修复）
- **补丁分类**：本地根治修复（`local-bugfix`，叠加在 `PATCH-025` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`026`）
- **状态**：`ready`（已产出并安全落盘免重签热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-027/`，未中断当前在跑线程，空闲监控已更新目标至 `hotupdate-027` 自动等待空闲后无损切换）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0027-antigravity-long-generation-silence-resilience.patch`（SHA-256: `c2fc48873af197108ec2afd15a1a76cd1d0b8506c9309c3d76157540f151314d`，6 文件，+273 / -20）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `0f57823`）
- **实证根因与改动摘要**：
  1. **实证根因**：原生 `agy acp` 在模型生成 `write_file` 工具调用 JSON 参数时不流式下发任何 ACP 帧，须等整份数万字节内容解码完毕才一次性发出 `usage_update` + `tool_call`（实测 12 小时内 `gemini-4-carbon-high` 单次 48K–65K token `write_file` 静默耗时 7–11 分钟，如 `303a4f8a` 642.6s 落盘 48.9 KB、`d07b1e8e` 637.9s）。政枢在第一次 10.5 分钟静默时因界面自 67s 起永久静音被误判卡死并取消；第二次即使 3 个子代理持续工作至 `01:21:10`，仍因 Antigravity 未接入日志/活跃 CPU 续期而在精准 15.0 分钟被 `prompt-stall` 一刀切强杀整棵级联树。
  2. **按进程日志与活跃 CPU 有界续期（`server/drivers/acp/quiet-status.ts` / `quiet-watch.ts` / `core.ts` / `antigravity.ts`）**：为 Antigravity 接入精确按 `child.pid` 绑定的 `acp-server-*-<pid>.log` 解析（识别子代理工具确认/完成/安全监控与新 SSE 请求，严格忽略 6 分钟例行 `fetchAvailableModels`/`loadCodeAssist` 缓存刷新），并结合进程树活跃 CPU 阈值（`isWaitingModelActive`），在确认进程活跃且总静默时间低于 30 分钟硬上限（`activeSilenceCapMs`）时自动续期 `idleTimer`；真正假死的半开连接（0 CPU + 0 业务日志）仍按 15 分钟干净回收。
  3. **3 分钟周期进展心跳与长文件分段写入约束（`server/drivers/acp/quiet-watch.ts` / `server/system-prompt.ts`）**：长静默期间每 3 分钟刷新一次可读进展心跳（明确区分活跃解码/子代理运行与普通等待），并在系统运行规范中增补长文件（> ~250 行 / ~12 KB）分段 `write_file` + `Append: true` 约束，从源头消除 10 分钟黑盒与单点全损风险。
- **验证状态**：
  - 已通过：5 套 Antigravity/ACP 回归测试 **230/230** 全过（含新增 4 组 `PATCH-027` 专项用例）；`oxlint --deny-warnings` 0 warnings / 0 errors；`pnpm typecheck` 通过；纯净 `v0.1.181` 全量 27 补丁重放打包与静默落盘通过。


---

### PATCH-028: 房间主页与房间会话解耦、房间平等进入顶部标签页、统一侧边分页与房间 IDE 打通
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（要求把房间本身页面与房间会话页面做成解耦的两类页面、点击具体线程用统一分页机制在侧边展开、IDE 功能正常使用、且房间与机器人作为同等单位进入顶部标签页）
- **补丁分类**：本地拓展与架构统一（`local-extension`，叠加在 `PATCH-002` / `007` / `010` / `018` / `020` / `023` 之上）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`027`）
- **状态**：`ready`（纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-028/` 已纯净 28 补丁重放构建并安全激活，`⌘R` 刷新界面即刻生效，零服务端重启、零中断运行中线程）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0028-room-decoupled-pages-tabs-split-and-ide.patch`（SHA-256: `92cf4ccd4cdc768ba0bc3ea922c2238229abf945c68a3744a24690b63d0da1bf`，17 文件，+1783 / -288）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `6db843f`）
- **改动摘要**：
  1. **房间主页与具体会话页彻底解耦（`src/lib/room-home.ts` / `src/state/store.tsx` / `src/lib/room-feed.ts` / `src/state/read-visible.ts`）**：引入合成页面标识 `ROOM_HOME_THREAD_ID = "__room_home__"` 与 `roomViewByGroup`，将「房间主页（`RoomFeedView`：房间信息概览、公告、工作目录、成员与会话列表/发起新会话）」与「具体会话页（`GroupView`）」拆为两类正交可独立导航的页面；支持在左右任意分页中独立打开房间主页或房间会话，并屏蔽对 `__room_home__` 的误读上报与无意义历史拉取。
  2. **房间作为与机器人平等的一等顶部标签单位（`src/components/thread-tab-groups.ts` / `src/components/HeaderThreadTabs.tsx` / `src/components/RoomHeader.tsx`）**：将所有可见机器人与所有房间按不变规范序并列渲染为同构可折叠分组胶囊（各自独立每分栏展开/收起布尔、红/绿/黄状态点、隐藏按钮与双栏独立存储），房间分组下依次陈列「房间主页」固定标签与各房间会话标签（支持 `+` 新建房间会话、双击重命名、`✕` 归档撤销、右键分页菜单与 `⌥+点击` 分屏）。
  3. **统一双分页侧边展开（`src/state/fork-panel.ts` / `src/components/SplitTabWorkspace.tsx` / `src/components/room-feed/RoomFeedView.tsx` / `src/components/GroupView.tsx` / `src/App.tsx`）**：取消旧 `isBotTabSplit` 仅限机器人的限制，点击房间主页中的任意具体会话行直接经统一 `SplitTabWorkspace` 在侧边展开（保留左侧房间主页，右侧自带独立顶部标签条与拖拽调宽分隔线），并全面支持「机器人↔机器人」「房间主页↔房间会话」「房间会话↔机器人」「房间↔房间」全组合并排与左右视图互换。
  4. **房间右侧栏 IDE 全能力打通（`src/components/RoomFilesPanel.tsx` / `src/components/WorkspaceExplorer.tsx` / `src/lib/workspace-explorer-open.ts`）**：为房间顶栏与分屏顶栏接入「文件与 IDE」开关并新增可拖拽调宽的 `RoomFilesPanel`，复用 `WorkspaceExplorer`（按 `pinnedCwd → group.cwd → 成员 cwd → 宿主主目录` 自动定根），完整支持按房间线程独立 LRU 记忆（`PATCH-023`）、房间消息内点击本地文件直达右侧 IDE（`PATCH-007`）以及 `⌘L` 选中代码直接插入对应房间会话/主页输入框（`PATCH-010`）。
- **验证状态**：
  - 已通过：13 套前端/状态/触控/房间回归测试 **112/112** 全过（含新增 `room-decoupled-tabs-ide.dom.test.ts` 4 项与 `SplitTabWorkspace.dom.test.ts` 房间分屏用例）；`pnpm typecheck`、`pnpm i18n:check`、`oxlint --deny-warnings`（17 文件 0 warnings / 0 errors）全过；纯净 `v0.1.181` 全量 28 补丁重放热更新打包、激活与 `.app` 原签名未动核验通过。

---

### PATCH-029: 窗口渲染器卡顿 P0+P1 根治（分屏分页、GPU/观察者风暴清除、标签惰性投影、房间隔离、IDE 降噪封顶）
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（实测窗口响应速度严重变慢，委派精简完成五维渲染器性能实证诊断后批准 P0+P1 立即落地）
- **补丁分类**：本地前端性能根治（`local-bugfix`，叠加在 `PATCH-002` / `018` / `020` / `023` / `028` 之上，纯 UI 零后端变更）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`028`）
- **状态**：`ready`（纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-029/` 已纯净 29 补丁重放构建并安全激活，`⌘R` 刷新界面即刻生效，零服务端重启、零中断运行中线程）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0029-renderer-perf-split-paging-tabs-and-ide.patch`（SHA-256: `1e2bcbe2e26f1960858c2ce822efbf612a55851e341b1bbf878b7294ce4c3fd7`，14 文件，+606 / -100）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `9b8ff73`）
- **实证根因与改动摘要**：
  1. **P0-1 分屏右栏历史改单页加载与按需翻页（`src/state/message-history.ts` / `src/state/fork-panel.ts` / `src/components/SplitTabWorkspace.tsx` / `src/components/ForkPanel.tsx`）**：新增 `loadThreadTail(limit = 80)` 替代分屏右栏对 `loadFullThread` 的无界全量分页拉取，在 `ForkPanelState` 中透传 `hasMore` 并为 `reduceOlderMessages` / `loadOlderPage` / `shownThread` 补全 `forkPanel` 向上翻页通道，同步 `memo(SplitPaneHeader)`，彻底消除打开长历史侧边页时的数秒卡死与内存激增。
  2. **P0-2 消除 GPU 合成层与 DOM 观察风暴（`src/components/HeaderThreadTabs.tsx` / `src/components/ChatMarkdown.tsx`）**：将顶栏标签呼吸灯 `animate-pulse`（60fps 持续合成）替换为 1.6s 阶梯 `animate-status-pulse`；顶栏与房间胶囊内全部 `<BotAvatar>` 显式关闭 `animated={false} trackPointer={false}`（消除数十个全局 `pointermove` 监听与 CSS 动画层）；`ChatMarkdown` Mermaid 皮肤监听改用模块级单 `MutationObserver` + `useSyncExternalStore`（严禁 `subtree: true`），杜绝每次 DOM 变更触发所有图表回调。
  3. **P0-3 顶栏标签分组惰性投影与细粒度选择器（`src/components/thread-tab-groups.ts` / `src/components/HeaderThreadTabs.tsx`）**：未展开分组不再构造全量标签数组，改为 `tabs: []` + $O(|T|)$ 计数（`countBotGroupTabs` / `countRoomGroupTabs`）与单次预建 `botById` 映射的 `roomHasLiveAttentionFast`；分屏候选按钮改用早停惰性查找 `findSplitCandidate`；`HeaderThreadTabs` 接入结构相等比较器（`sameTabBarBots` / `sameTabBarGroups`）与 `memo(FlatGroupedStrip)`，屏蔽流式消息/无关状态推送对双顶栏的无意义全量重排。
  4. **P1-1 房间视图状态隔离与列表节流（`src/components/GroupView.tsx` / `src/components/RoomHeader.tsx` / `src/components/RoomFilesPanel.tsx` / `src/components/room-feed/use-room-threads.ts`）**：`GroupView`、`RoomHeader`、`RoomFilesPanel` 全部接入 `memo` + 窄 `useStoreSelector` / `useStoreDispatch` + `useActiveLocale()`，阻断无关机器人流式更新引发整棵房间组件树级联重渲；`use-room-threads.ts` 的 `SETTLE_MS` 由 `400ms` 放宽至 `2000ms`，降低后台房间列表高频请求。
  5. **P1-2 IDE 编辑与缓存降噪封顶（`src/components/WorkspaceExplorer.tsx` / `src/lib/workspace-explorer-thread-state.ts`）**：移出 `cursorPos` 持久化依赖并按持久化结构 JSON 去重（打字与移动光标全程 0 次 `localStorage` 写盘，结构变更仍即时落盘）；行号与光标行列改用零分配扫描函数；编辑器行号槽由最多 20,000 个独立 `<div>` 压减为单个 `whitespace-pre` 文本节点；内存级线程状态缓存增加 `16 MB` 字符总上限，按 LRU 自动驱逐旧线程的干净文件正文并严格保留未保存草稿。
- **验证状态**：
  - 已通过：13 套前端/性能/房间/标签/IDE/Markdown 回归测试 **230/230** 全过（含新增 `renderer-perf.test.ts` 3 项、`GroupView.render-count.test.ts` 与 `WorkspaceExplorer.test.ts` 9 项）；`pnpm typecheck`、`pnpm i18n:check`、`oxlint --deny-warnings`（14 文件 0 warnings / 0 errors）全过；纯净 `v0.1.181` 全量 29 补丁重放热更新打包、激活与 `.app` 原签名未动核验通过。

---

### PATCH-030: 右侧栏 IDE 交互与上下滑动卡顿专项根治
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（实测 IDE 交互尤其是上下滑动卡顿感重，同时评估多窗口方案）
- **补丁分类**：本地前端性能根治（`local-bugfix`，叠加在 `PATCH-002` / `028` / `029` 之上，纯 UI 零后端变更）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`029`）
- **状态**：`ready`（纯 UI 热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-030/` 已纯净 30 补丁重放构建并安全激活，`⌘R` 刷新界面即刻生效，零服务端重启、零中断运行中线程）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0030-ide-scroll-and-interaction-perf.patch`（SHA-256: `8c65d0930cdfb3dc9827ca68d7ad96d1eaa62f09b4a1b88b4028124e31450ebb`，6 文件，+264 / -117）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `7beebb5`）
- **实证根因与改动摘要**：
  1. **切断全局 Store 广播对 IDE 的级联重渲（`ComputerFilesPane.tsx` / `WorkspaceExplorer.tsx` / `CodeBlock.tsx` / `ComputerPanel.tsx`）**：`ComputerFilesPane` 去除全量 `useStore()` 改用 `useStoreDispatch()` + 定制 `memo` 比较器，`recentChangedFiles` 改 `useMemo` 并向 `memo(WorkspaceExplorer)` 透传引用稳定的 `{ id, threadId }`；`CodeBlock` 接入 `memo`；`ComputerPanel` 顶栏指示点 `animate-pulse` 替换为 1.6s 阶梯 `animate-status-pulse`。
  2. **拆除编辑态与代码浏览态双层嵌套滚动容器（`WorkspaceExplorer.tsx` / `CodeBlock.tsx`）**：编辑态内容外壳改为 `overflow-hidden`（仅由 `<textarea>` 独占滚动且配不透明 `bg-app` 与 `overscroll-contain`）；代码浏览态为 `CodeBlock` 传入 `embedded` 取消内层 `overflow-x-auto`/`overflow-hidden`，由外层单滚动面统一承接 X/Y 滚动，消除 macOS 触控板主线程滚动链协商。
  3. **长文档与目录树按需绘制（`styles.css` / `CodeBlock.tsx` / `WorkspaceExplorer.tsx`）**：为 IDE Markdown 预览块、目录树叶节点（`data-explorer-tree-leaf`）及长 Shiki 高亮输出（新增 `chunkShikiHtml` 每 60 行封装 `.shiki-chunk`）启用 `content-visibility: auto` 与 `contain: layout paint style`；非缓存 Shiki 高亮改走 `requestIdleCallback` 让出滚动帧。
  4. **目录树隔离与编辑态行号 GPU 帧同步（`WorkspaceExplorer.tsx`）**：目录树列表改独立 `useMemo`（打字/移动光标零重算）并移除逐行 `transition-colors` 防止滑过鼠标触发数十个 CSS 过渡；编辑态行号槽改为 `rAF` 合并的 GPU `translate3d(0, -scrollTop px, 0)`，消除 `onScroll` 同步回写 `scrollTop` 引发的布局回流。
- **验证状态**：
  - 已通过：6 套 IDE/Markdown/CodeBlock/性能回归测试 **216/216** 全过；`pnpm typecheck`、`pnpm i18n:check`、`oxlint --deny-warnings`（5 文件 0 warnings / 0 errors）全过；纯净 `v0.1.181` 全量 30 补丁重放热更新打包、激活与 `.app` 原签名未动核验通过。

---

### PATCH-031: 拍平对等多窗口工作区架构
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（要求支持将任意会话在完整新窗口打开，批准方案 B 减负优化并明确取消主/子窗层级直接拍平）
- **补丁分类**：本地核心架构拓展（`local-extension`，叠加在 `PATCH-008` / `018` / `020` / `028` / `029` / `030` 之上；涉及 `electron/main.mjs` + `menu.mjs` + `preload.cjs`，需一次性升级 `.app`）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`030`）
- **状态**：`ready`（已纯净 31 补丁重放构建深度签名候选版 `.app`，含安装前自动备份、上一版回退与官方原版双层回退入口；**未直接覆盖正在运行的 `/Applications/OpenMausBot.app`**）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0031-flat-peer-multi-window.patch`（SHA-256: `ae2849dec8d1b277e7ccb1cf55f001abd13579ca66133cd1309e9a63bd51cb5e`，14 文件，+772 / -74）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `228e4b9`）
- **改动摘要**：
  1. **桌面壳彻底拍平为对等窗口池（`electron/main.mjs` / `electron/menu.mjs` / `electron/preload.cjs`）**：以 `workspaceWindows` 集合替代硬编码主窗单例，每个窗口注入独立 `--omb-window-id`、开启 `backgroundThrottling: true` 并自动错位排布；任意窗口聚焦或关闭均动态流转活跃指针与浏览器视图归属（关闭第一个窗口不影响其余窗口完整能力），皮肤背景同步至全部窗口；新增受 `localOnly` 保护的 `window:open-workspace` IPC 与「文件 → 新建窗口（`⌘⌥N`）」。
  2. **动态对等领导者选举与减负（`src/lib/window-peers.ts` / `src/App.tsx` / `src/state/store.tsx` / `src/lib/workspace-explorer-thread-state.ts`）**：所有打开窗口通过 `BroadcastChannel` 实时互认并动态选举唯一后台同步领导者（无主/子窗层级，领导窗口关闭后存活窗口毫秒级接棒）；非领导窗口跳过重复的收件箱/成员/公告/应用轮询，被遮挡隐藏 30s 自动裁剪干净 IDE 正文缓存（保留未保存草稿）；多窗模式下各窗 SSE 入口仅对本窗可见线程追加完整消息正文并防重复语音播报。
  3. **窗口级对称状态隔离（`src/lib/last-conversation.ts` / `src/hooks/use-remembered-side-panel.ts` / `src/components/SplitTabWorkspace.tsx` / `src/components/thread-tab-groups.ts`）**：当前会话、右侧栏展开态、分屏比例与顶部标签展开/隐藏态改为 `sessionStorage` 优先 + `localStorage` 默认继承，各窗按 `⌘R` 独立保持状态、互不串台。
  4. **交互入口与直达目标会话（`src/components/HeaderThreadTabs.tsx` / `src/App.tsx`）**：顶栏新增一键新建窗口按钮，任意非草稿标签页（机器人会话/房间主页/房间会话）右键菜单新增 **「在新窗口中打开」**，新窗启动水合后直达对应会话。
- **验证状态**：
  - 已通过：`pnpm test:electron` 全套 Electron 主进程/菜单/安全测试全过；10 套前端/多窗回归测试 **63/63** 全过（含新增 `window-peers.test.ts` 3 项动态选举/关闭接棒/状态隔离/目标解析用例）；`node --check`、`pnpm typecheck`、`pnpm i18n:check`、`oxlint --deny-warnings` 全过；纯净 32 补丁重放构建候选 `.app`、重打包 `app.asar`、深度签名校验与隔离 HTTP 安全冒烟全过。

---

### PATCH-032: IDE Markdown 公式预览深度优化
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（要求让 IDE 的 Markdown 预览视图支持对数学公式的进一步优化）
- **补丁分类**：本地 IDE 排版与公式体验升级（`local-extension`，叠加在 `PATCH-002` / `030` 之上，纯 UI 零后端变更）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`031`）
- **状态**：`ready`（已激活纯 UI 热更新 `v0.1.181-hotupdate-032` 按 `⌘R` 即刻生效，同时完整打入 `v0.1.181-patchset-001-032` 签名候选 `.app`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0032-ide-markdown-math-preview.patch`（SHA-256: `1e731a2d3f4ab442c2714bd2e0af4881640fe1c157dab721a1eed6fff174bdb3`，6 文件，+218 / -12）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `67f4352`）
- **改动摘要**：
  1. **完整 LaTeX 语法覆盖与防毁版（`src/lib/markdown-stream-blocks.ts` / `src/components/ChatMarkdown.tsx`）**：新增自动识别裸顶层 `\begin{align|align*|equation|equation*|gather|gather*|multline|multline*|CD}...\end{...}` 数学环境与 ` ```math ` 围栏块（保留 ` ```tex ` / ` ```latex ` 源码高亮）；修复引用块内 `> $$...$$` 丢失 `> ` 前缀以及 GFM 表格行内 `| $$...$$ |` 展开换行毁表的问题（表格内单行 `$$...$$` 自动转为 `$\displaystyle ...$`）；为 `rehype-katex` 配置 `strict: false, throwOnError: false` 消除中文 `\text{...}` 警告并优雅降级异常公式。
  2. **IDE 数学阅读排版与滚滑提速（`src/styles.css` / `src/components/WorkspaceExplorer.tsx`）**：在 IDE 预览容器内覆盖行内公式样式，去掉每条行内公式的嵌套 `overflow-x: auto` 与 `vertical-align: middle`（恢复中英文与公式自然基线对齐、不再裁切上下标/分式、彻底消灭长数学文档内数百个微型嵌套滚动盒）；块级公式升级为居中柔和公式卡（超宽平滑横滚、宽屏阅读宽度拓宽至 `880px`）。
  3. **零闪屏预热 + 字号缩放 + 一键复制 LaTeX（`src/components/WorkspaceExplorer.tsx`）**：打开 `.md` 文件时并行预加载 `ensureChatKatex()` 消除原始源码闪屏；预览栏新增持久化公式字号切换钮（`Σ 95% / 105% / 115% / 125%`）；点击任意块级公式直接从 `<annotation encoding="application/x-tex">` 复制原始 LaTeX 源码并给出即时提示。
- **验证状态**：
  - 已通过：4 套 Markdown/公式/IDE 回归测试 **192/192** 全过（含新增裸 LaTeX 环境/` ```math `/引用块/表格公式端到端用例）；`pnpm typecheck`、`pnpm i18n:check`、`oxlint --deny-warnings` 全过；纯净 32 补丁重放热更新与签名候选 `.app` 构建全过。


---

### PATCH-033: 房间较早消息分页修复 + 单遍词法级 LaTeX 全量渲染引擎与 IDE 公式完整性诊断仪
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（实测房间对话较早消息加载不出来；同时要求不是零碎优化，而是提供确保 Markdown 中 LaTeX 公式充分渲染的专用新功能）
- **补丁分类**：本地根治修复 + 新功能拓展（`local-extension`，叠加在 `PATCH-028` / `029` / `032` 之上，纯 UI 零后端变更）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`032`）
- **状态**：`ready`（纯 UI 热更新 `openmausbot-patches/updates/v0.1.181-hotupdate-033/` 经纯净 33 补丁重放构建并由 `auto-update-watcher.py` 自动激活，`⌘R` 立即生效，零服务端重启、零中断运行中线程）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0033-room-earlier-pagination-and-full-latex-engine.patch`（SHA-256: `659881b7531f70ba0b2e24a95a9c7268b8392e7f70c7ad4bb4329ee5f296f9bc`，12 文件，+1377 / -192）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `8d39841`）
- **实证根因与改动摘要**：
  1. **根治房间对话较早消息加载不出来（`message-history.ts` / `store.tsx` / `use-transcript-viewport.ts` / `GroupView.tsx` / `ChatView.tsx`）**：
     - **实证根因**：从房间主页点开房间活跃线程时，右侧分屏（`forkPanel`）只拉取最新 80 条消息，而后台主 `groups` 状态仍持有同 `threadId` 的最新 200 条消息；旧 `loadOlderPage` 无条件优先取 `owner.messages[0].id`（第 1857 条）作为 `before` 游标，导致 `reduceOlderMessages` 校验 `forkPanel.messages[0].id === action.before` 恒失败并静默丢弃整页较早消息，造成无论怎么上滑都永远卡死在最新 80 条。
     - **修复方案**：为 `loadOlderMessages` / `olderMessages` 增加显式 `target?: "primary" | "fork"` 与独立 `olderLoadKey` 防冲突锁；分屏/侧栏视口严格按 `forkPanel.messages[0].id` 翻页且不受主栏 `transcriptGeneration` 误拦截；房间对话顶部同时保留上滑自动加载与可点击「加载较早的消息」按钮，解决短视口或拖滚动条时无法触发翻页的问题。
  2. **新增单遍词法级 LaTeX 全量渲染引擎（`src/lib/latex-markdown.ts` / `ChatMarkdown.tsx` / `markdown-stream-blocks.ts`）**：
     - **实证根因（对本机 75 篇真实科学 Markdown 文档 7,953 处公式实测）**：旧多遍全局正则在遇到列表内连续单行缩进 `$$...$$`（如 `13-上下文...md` / `04-当代统计...md`）时，将上一条公式的闭合 `$$` 误匹配为下一条公式的起始 `$$`，导致整段正文被吞入公式块并泄漏 `OMB_DISP_*` 占位符（实测 12 处 KaTeX 报错、40+ 处公式裸露未渲染）；同时 GFM 表格内包含 `|` 或 `\|` 的公式（如 `$O_\alpha|_{L_{\alpha\beta}}$`、`$O(\|E\|)$`）会被 GFM 表格切列撕碎。
     - **引擎重构**：改写为严格从左到右单遍状态机扫描器（`scanAndNormalizeMath`），原子消费 `$$...$$` / `\[...\]` / `\(...\)` / 28 种裸顶层 AMS/LaTeX 数学环境（保留列表缩进与引用前缀、自动将 `eqnarray`/`multline`/`flalign`/`subequations` 转为 KaTeX 兼容环境、自动剥离并收割文档级 `\newcommand`/`\renewcommand`/`\DeclareMathOperator` 宏定义进入 KaTeX `macros`、内置范畴论/学术常用宏兜底）；GFM 表格行内公式自动保护 `\|`→`\Vert` 与 `|`→`\vert` 彻底消除表格撕裂；全量模式支持带内空格 `$ x + y $` 与可选渲染 ` ```tex ` / ` ```latex ` 块。
  3. **新增 IDE Markdown 专用「LaTeX 全渲染引擎 & 公式完整性体检」功能（`WorkspaceExplorer.tsx`）**：
     - IDE Markdown 预览栏新增实时 `LaTeX ✓ N` / `LaTeX ! K` 徽章与可展开控制台面板，默认开启「全量容错渲染」，实时统计全篇块级/行内公式与自定义宏数量，提供「渲染 tex/latex 代码块」开关；一旦文档中存在真实 LaTeX 语法错误或未闭合定界符，直接列出精确行号、报错信息与公式片段并支持一键「定位编辑」跳到编辑行。
- **验证状态**：
  - 已通过：7 套核心回归测试 **243/243** 全过（含新增分屏共享线程翻页单测、连续列表 `$$...$$` / GFM 表格 `|` 与 `\|` / `fullLatex` 文档宏与审计单测）；71 篇真实科学 Markdown 文档共 **7,953 处公式实测 0 处 KaTeX 报错、0 处未渲染、0 处审计误报**；`pnpm typecheck`、`pnpm i18n:check`、`oxlint --deny-warnings`（9 文件 0 warnings / 0 errors）全过；纯净 33 补丁重放热更新打包与自动更新监控激活验证通过。


---

### PATCH-034: Markdown 引用角标与页内锚点直跳（消除外部浏览器/设备连接绕路）
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（反馈在 Markdown 文档中点击引用角标每次都要绕行设备连接页，要求消除绕路）
- **补丁分类**：本地根治修复 + 体验升级（`local-extension`，叠加在 `PATCH-032` / `033` 之上，纯 UI 零后端变更）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`033`）
- **状态**：`ready`（纯 UI 热更新 `openmausbot-patches/updates/v0.1.181-hotupdate-034/` 经纯净 34 补丁重放构建并由 `auto-update-watcher.py` 自动激活，`⌘R` 立即生效，零服务端重启、零中断运行中线程）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0034-markdown-in-page-footnote-anchors.patch`（SHA-256: `dd9dd7e45f86e3f1567a2695f4182666a8c72023503092ded6d02d2b9db0e6d9`，4 文件，+641 / -12）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `4ce0b49`）
- **实证根因与改动摘要**：
  1. **实证根因**：`ChatMarkdown.tsx` 的 `MarkdownLink` 将所有非 `http(s)://` 链接（包括 GFM 脚注角标 `#user-content-fn-...`、回跳 `#user-content-fnref-...` 及 `#章节` 锚点）统一渲染为 `target="_blank"` 且丢弃了 `id`、`data-footnote-ref`、`data-footnote-backref`；点击后 Electron `setWindowOpenHandler` 将 `http://127.0.0.1:8799/#...` 交给 `shell.openExternal`，导致弹起系统浏览器进入本地设备连接/配对页。
  2. **页内双向直跳与作用域隔离（`src/lib/markdown-anchors.ts` / `src/components/ChatMarkdown.tsx`）**：
     - 拦截全部 `#` 片段链接，移除 `target="_blank"` 并在左键、修饰键点击与中键（`auxclick`）均阻止默认外部导航；安全透传 `user-content-*` 脚注 ID、`data-footnote-ref`/`backref`、`aria-*` 及 `sr-only` 的 `footnote-label`；
     - 目标查找严格限定在当前 `.chat-md` 容器内（避免多消息与 IDE 预览同屏时同名 `[^1]` 串跳），同时兼容中文/百分号编码脚注、多次重复引用回跳（`-2`/`-3`）、NFD 组合符与 GitHub 风格标题 slug（含同名标题 `-1`/`-2`）；
     - 滚动到位后自动转移键盘焦点（非原生可聚焦节点临时挂 `tabindex="-1"` 并在失焦后回收）、短暂高亮落点、针对 `content-visibility: auto` 长预览执行落地校准，并在悬停/聚焦角标时实时预览对应脚注正文。
  3. **主题对比度与触控校准（`src/styles.css`）**：使用 `--color-accent-text` 与 `--color-focus` 确保全部 15 套深/浅皮肤通过 WCAG AA 对比度与清晰焦点环，加宽脚注序号左内边距防两位数裁切，并为粗指针触控设备扩展可点击区域。
- **验证状态**：
  - 已通过：9 套回归测试 **294/294** 全过（含新增 `src/lib/markdown-anchors.test.ts` 5 项 DOM/交互/隔离/焦点单测）；15 套皮肤对比度校验全过；`pnpm typecheck`、`pnpm i18n:check`、`oxlint --deny-warnings` 全过；独立安全/UX/视觉复核 P0/P1 全部清零；纯净 34 补丁重放热更新构建与 `auto-update-watcher.py` 自动激活防重复验证通过。


---

### PATCH-035: 取消 IDE Markdown 块级 LaTeX 公式方框样式，恢复无边框自然嵌文排版
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（反馈当前块级 LaTeX 公式带方框不美观，要求取消方框使其自然直接嵌入正文排版）
- **补丁分类**：本地 IDE 排版视觉精修（`local-extension`，叠加在 `PATCH-032` 之上，纯 CSS 零后端变更）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`034`）
- **状态**：`ready`（纯 UI 热更新 `openmausbot-patches/updates/v0.1.181-hotupdate-035/` 经纯净 35 补丁重放构建并由 `auto-update-watcher.py` 自动激活，`⌘R` 立即生效，零服务端重启、零中断运行中线程）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0035-borderless-inline-latex-display.patch`（SHA-256: `c12758ec634f8e87eebbeda1365083b4ac61d145cbc7c3d38246f48df47061e7`，1 文件，+7 / -12）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `957194e`）
- **改动摘要**：
  - 移除 `src/styles.css` 中 `[data-testid="explorer-markdown-preview"] .chat-md .katex-display` 与 `[data-markdown-file] .chat-md .katex-display` 的卡片背景底色、1px 边框、圆角及悬停框线，改为纯透明无边框与紧凑学术行距（`margin: 0.75rem 0; padding: 0.15rem 0`），让块级公式无缝融入正文；同时保留超宽公式横滚、字号缩放调节与点击复制 LaTeX 源码能力。
- **验证状态**：
  - 已通过：`touch-actions.test.ts`（6/6）、15 套皮肤对比度校验全过；纯净 35 补丁重放全量门禁与热更新构建、`auto-update-watcher.py` 自动激活及防重复复检全部通过。


---

### PATCH-036: 打开 IDE 窗口全链路 CPU 与内存减负
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（实测打开 IDE 的窗口仍明显资源吃紧；实时进程采样抓到 4 个 Renderer 合计 2.64 GB RSS，单窗峰值冲至 1.45 GB、CPU 持续 32%–75%）
- **补丁分类**：本地核心性能与内存治理（`local-extension`，叠加在 `PATCH-029` / `030` / `031` / `033` 之上，纯 UI 零后端变更）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`035`）
- **状态**：`ready`（纯 UI 热更新 `openmausbot-patches/updates/v0.1.181-hotupdate-036/` 经纯净 36 补丁重放构建并由 `auto-update-watcher.py` 自动激活，`⌘R` 立即生效，零服务端重启、零中断运行中线程）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0036-ide-window-cpu-memory-reduction.patch`（SHA-256: `833dd1357620aaaa5ec42b0b42fb282a9965f42277a48a9e703ac1aba14a3c7c`，11 文件，+328 / -66）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `8348b39`）
- **实测瓶颈与改动摘要**：
  1. **切断流式输出触发的 IDE 右侧栏重绘与全文正则扫描风暴（`ComputerFilesPane.tsx` / `RoomFilesPanel.tsx` / `ComputerPanel.tsx`）**：
     - `ComputerFilesPane` 仅在最近文件抽屉展开且存在变更文件时才执行 `sharedFileReferences` 全对话正则提取，并在 `bot.busy` 期间仅末尾消息纯文本流式增长时跳过重绘（回合结束自动一次刷新）；
     - `RoomFilesPanel` 定制 `memo` 比较器仅关注房间元信息与当前线程 `pinnedCwd`，彻底免疫房间流式消息高频刷新；
     - `ComputerPanel` 在切至 `files`（IDE）视图时立即退订 `listenLiveFrames` 实时屏幕帧并跳过例程排序/运行态扫描。
  2. **消除同步双遍 KaTeX 渲染与大型 Markdown 树常驻内存泄漏（`WorkspaceExplorer.tsx` / `ChatMarkdown.tsx` / `latex-markdown.ts` / `markdown-render-cache.ts`）**：
     - IDE 预览传入 `cacheable={false}`，关闭或切换大型公式 `.md` 标签时 React/KaTeX 节点树立刻可被 GC 回收，不再常驻全局 `markdownCache` / `normalizedCache` 或驱逐聊天气泡缓存；
     - `markdown-render-cache.ts` 对含 KaTeX 的缓存条目按 `240 B/char`（4 倍权重）计费并设 40,000 字符上限，防止公式树低估导致百兆堆膨胀；
     - IDE 公式完整性体检改为收起时 `requestIdleCallback` 空闲延迟执行（面板展开时同步即时执行）、`auditMarkdownLatex` 切为 `output: "html"` 减半临时分配、增加 8 项 64 位哈希 LRU 缓存并清除状态对整篇文本的强引用。
  3. **压低 IDE 标签/跨线程内存占用与后台窗口自动瘦身（`WorkspaceExplorer.tsx` / `workspace-explorer-thread-state.ts` / `CodeBlock.tsx` / `App.tsx`）**：
     - 跨线程实时缓存上限从 16M 字符（32 MB UTF-16）收紧至 4M 字符（8 MB UTF-16），且 `openTabs` 超出 4 个/1.5M 字符非活跃干净标签时自动裁剪最旧正文（保留未保存草稿、标签条不变、点回即刻重载）；
     - 非编辑态跳过 `editorLineCount` / 2 万行号字符串生成、`ResizeObserver` 尺寸去重、`<CodeBlock key={activeTab.path}>` 防止跨标签残留高亮、预览容器加 `contain: layout style`；
     - 窗口后台隐藏超时（多窗 30s / 单窗 120s，含启动即隐藏场景）同步回收 IDE 干净正文、Markdown/KaTeX/Mermaid 缓存与 Shiki 高亮缓存。
- **验证状态**：
  - 已通过：10 套回归测试 **256/256** 全过（含新增数学缓存计费与上限单测）；`pnpm typecheck`、`pnpm i18n:check`、`oxlint --deny-warnings`（11 文件 0 warnings / 0 errors）全过；独立代码安全/边界复核 P0/P1 全部清零；纯净 36 补丁重放构建与 `auto-update-watcher.py` 自动激活及防重复复检通过。


---

### PATCH-037: 移除所有默认/自动打开分屏（`openForkPanel`）入口
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（要求把所有默认打开分窗/分屏的设置全部去掉）
- **补丁分类**：本地交互行为定制（`local-extension`，叠加在 `PATCH-014` / `018` / `028` 之上，纯 UI 零后端变更）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`036`）
- **状态**：`ready`（纯 UI 热更新 `openmausbot-patches/updates/v0.1.181-hotupdate-037/` 经纯净 37 补丁重放构建并由 `auto-update-watcher.py` 自动激活，`⌘R` 立即生效，零服务端重启、零中断运行中线程）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0037-disable-auto-split-pane-defaults.patch`（SHA-256: `32df5d50b99b763c14457ced14c68524bc27b7411165b57028378ae5ee31d119`，11 文件，+85 / -111）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `cd99b64`）
- **改动摘要**：
  - 去掉全部 7 处隐式/默认打开右侧分屏的逻辑，统一改为默认在主栏直接切换会话：
    1. **房间主页点击话题**（`RoomFeedView.tsx`）与 **房间主页发新话题**（`start-thread.ts`）；
    2. **房间线程切换拦截器 / 日历跳转 / 收件箱旁开**（`room-feed.ts`：`feedThreadAction`、`openRoomThreadThen`、`openThreadBeside`）；
    3. **通知、话题链接与移交芯片跳转**（`thread-navigation.ts`：`openThread`、`openRoomThread`）；
    4. **侧栏关注/置顶与收件箱列表跳转**（`SidebarBotActivity.tsx`：`attentionJump`、`attentionJumpAction`）；
    5. **消息分叉创建与分叉芯片点击**（`fork-panel.ts`、`ForkMessage.tsx`）。
  - 显式手动分屏入口（顶栏分屏按钮、标签右键「在右侧分屏打开」、`Alt+点击`）保持可用。
- **验证状态**：
  - 已通过：10 套导航/分屏/房间/收件箱测试 **117/117** 全过；`pnpm typecheck`、`pnpm i18n:check`、`oxlint --deny-warnings` 全过；纯净 37 补丁重放构建与 `auto-update-watcher.py` 自动激活防重复验证通过。


---

### PATCH-038: 六大支柱核心运行时提速补丁集（纯净版，不含流形插件）
- **记录时间**：2026-11-29
- **需求发起**：陵（由 @Nimbus 统筹 Wave 1–2 五路并行研发，拓维执行线上补丁集纯净移植与无损预装）
- **补丁分类**：本地核心性能优化（`local-extension`，叠加在 `PATCH-001`–`037` 之上，覆盖 `ui/` + `server/`，**严格不含 `PATCH-003/004/005` 流形插件**）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`037`）
- **状态**：`ready`（热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-038/` 经干净基线 38 补丁零冲突重放构建，含前端静态包无损预装 + 服务端由 `PATCH-026` / `auto-update-watcher.py` 全员空闲排空自动接管）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0038-core-runtime-perf-six-pillars.patch`（SHA-256: `503ebca333f9829c73518f3159c870ffce6bd30d97bd6f9e390cc3bdd46542d1`，61 文件，+6037 / -816，纯净度扫描 0 插件符号命中）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `ed279ff`）
- **改动摘要**：
  1. **支柱一 · 握手与连接器去阻塞（`connector-proxy.ts` / `composio.ts` / `own-mcp-http.ts` / `browser-engine.ts`）**：`connector-proxy` 升级为编程态零等待 SWR + stdio 有界探测（`coldDiscoveryMs: 1500, initializeTimeoutMs: 400`），`NO_CONNECTED_APPS` 与热缓存均 `<1 ms` 零网络直返；`composio.ts` 引入后台单飞 SWR 预热；`own-mcp-http.ts` 默认开启 loopback URL 形态（仅 `OMB_OWN_MCP_HTTP=0` 回落 stdio）。
  2. **支柱二 · ACP 跨轮温热复用、复合槽隔离与批量工具原语（`acp/core.ts` / `antigravity.ts` / `turn-mcp.ts` / `routes/own-mcp-http.ts` / `agents-catalog.ts` / `agents-call.ts` / `agents-tools-schema.ts`）**：引入 `X-OMB-Session-Handle` 会话稳定句柄与纯拓扑键 `mcpTopologyKey`，保留 `PATCH-025` 真实拓扑变更重启门控的同时彻底消除每轮令牌轮换导致的冷重启；引入 `acpSessionSlotKey(threadId, botId, cwd, audience)` 与 `PER_MEMBER_WARM_ENGINES` 按驱动独立保活，`ACP_PROMPT_RE_ANCHOR_TURNS = 0`；新增 `attach_file.paths`、`close_thread.thread_ids`、`session_search.queries`、`list_room_targets.include_threads` 并压缩 `close_thread` 描述使满载工具列表严格 `<= 56,000 B`。
  3. **支柱三 · 分叶级系统提示缓存、增量水位压缩与局部语境技能（`prompt-split.ts` / `delta-context.ts` / `system-prompt.ts` / `bot-folder.ts` / `peer-delivery.ts` / `room-transcript.ts` / `skill-review.ts` / `skills-library.ts` / `skill-library.ts` / `skill-fit.ts` / `native-skills.ts`）**：`prompt-split` 对 `volatile` 按叶指纹做精细增量下发；`delta-context` 引入 `ranges` 连续区间压缩防止 200-id 溢出清零会话；`system-prompt` 去重双份 `SIGN_IN_PROMPT`、过滤 superseded 记忆并注入精简 DAG 批处理指引；房间/委派转录剥离过渡寒暄；重构 `skill-review` v2、`context_scope` 拉回挂载、双语 8 字符词干与宿主信封剥离（注：`skills/*/manifest.json` 在热更包中不覆盖 `.app/Contents/Resources/skills`，宿主侧 `stripBundledSkillEnvelopes` + `\b` 词边界已实时生效）。
  4. **支柱四 · 房间并发车道与只读并发 consult（`runtime.ts` / `room-member-lock.ts` / `room-queue.ts` / `room-sessions.ts` / `room-context.ts`）**：同一房间不同成员显式多路委派及有界只读 consult 允许并行，不相互阻塞且按驱动安全隔离单槽引擎。
  5. **支柱五 · 影子 Git 共享对象池与后台任务保护（`checkpoints.ts` / `side-jobs.ts` / `memory-upkeep.ts`）**：同目录多 Bot 通过 `checkpoints/_pools/<cwdHash>/objects` alternates 共享对象池，支持只读 consult 跳过扫树、跳过 `> 5 MB` 二进制及 WAL/SHM/jsonl/.lake 排除；`side-jobs` 默认并发收紧至 1 并在前台活跃或可用内存 `< 1.5 GiB` 时禁止退化启动重型 ACP 子进程。
  6. **支柱六 · 前端中文流式零暂扣与后台窗降频（`live-reply.ts` / `app-store.ts` / `chat-snapshot.ts` / `turn-status.ts` / `mascot-clock.ts` / `TurnPresence.tsx` / `CursorAvatar.tsx` / `LiveCallBar.tsx` / `RoomQueueList.tsx` / `live-events.ts`）**：无空格中文逐字立即上屏（保留 ASCII 疑似凭证尾窗遮蔽），失焦/隐藏窗口按 800ms 合并帧，`SNAPSHOT_TAIL` 收紧至 4。
- **验证状态**：
  - 已通过：21 套核心单测 **723/723** + `touch-actions.test.ts` **6/6**、`pnpm typecheck`、`pnpm i18n:check`、`oxlint --deny-warnings`（55 文件 0 warnings / 0 errors）、`pnpm build`、`pnpm build:server` 与 `smoke-packaged-server.mjs`（9/9）全过。


---

### PATCH-039: 只读线程快照、归一化线程缓存、窗口本地线程指针与多窗口历史丢失根治
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（要求统一房间与单 Agent 会话构造并根治切换窗口导致部分历史加载不出；经绘境、Koda、枢接、合契四路对抗性审查收敛后落地）
- **补丁分类**：全栈状态架构统一与多窗口历史修复（`local-extension`，覆盖 `ui/` + `server/`，不含任何 `PATCH-003/004/005` 流形插件与 Electron 壳改动）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`038`）
- **状态**：`ready`（已并入热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-041/`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0039-readonly-thread-snapshot-and-multiwindow-history.patch`（SHA-256: `aecd9ad26c4aa768128734cae70063b4d5e3b5c519193428489680734334b11e`，20 文件，+1512 / -77）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `9ed2d7a`）
- **改动摘要**：
  1. **后端只读线程快照与线程级路由加固**：新增 `GET /api/threads/:threadId/snapshot`（校验真实归属与 Team Cloud 权限窄化、兼容 `group.dm`、支持 `?foreground=1` 内存态 `sawThread` 温热保活零写盘零广播）及 `GET /api/bots?openThreads=...`；补全房间线程级 `pinnedMessageId`（`PATCH /api/groups/:id/tasks/:threadId`）、成员压缩 `threadId`、`PATCH /api/bots/:id/model` 的 `threadId`、`POST /api/groups/:id/read` 脏检查与去重广播，以及 `thread-maps.ts` 30 分钟只读浏览保活。
  2. **前端归一化状态与窗口本地指针**：新增 `src/state/thread-store.ts`（`threadsById` 归一化缓存、严格边界重叠对账 `reconcileThreadMessages` 防历史空洞与分支断链、线程级 `currentTaskGroup` 投影），配合 `window-peers.ts` 的 `openmausbot.activeThreads.v1` 窗口隔离持久化，重连 `hydrate` 与跨窗 `groupPatched` 不再打回或劫持本窗当前线程。
  3. **多窗口丢帧自愈与短视口补满**：扩展 `shownInWindow` 覆盖 `switchingTo` 与分屏，丢帧/孤立 `threadActive` 标为 `staleThreads` 并由 `held-tails.ts` 响应式订阅器在窗口唤醒/切回/选中时自动补拉；`held-tails.ts` 增加 `snapshotEpoch` 消除重连重试预算死锁；`chat-snapshot.ts` 预读 `peekWindowOpenTarget()` 并纳入房间；`use-transcript-viewport.ts` 增加带 2 次熔断与首屏贴底保护的短视口自动补拉。
- **验证状态**：
  - 已通过：`thread-snapshot.test.ts`（2/2）、`thread-store.test.ts`（8/8）、`chat-snapshot.test.ts`（6/6）、`message-history.test.ts`（7/7）、`window-peers.test.ts`（3/3）、`thread-maps.test.ts`（1/1）、`pnpm typecheck` 与 `oxlint --deny-warnings` 0 告警。


---

### PATCH-040: 以单 Agent `ChatView` 为基底统一前端 `ConversationShell`、商图引擎与线程级房间投影
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（要求以更成熟的单 Agent 会话实现为基底统一房间与单 Agent 前端构造）
- **补丁分类**：前端视图统一重构（`local-extension`，零单 Agent 额外开销）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`039`）
- **状态**：`ready`（已并入热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-041/`）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0040-unified-conversation-shell-and-quotient.patch`（SHA-256: `e172da74dd0cb4baa36fa33e613f94749ea9876684c630d9693fb931509afe22`，7 文件，+491 / -208）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `66b896d`）
- **改动摘要**：
  1. 抽出统一 `src/components/ConversationShell.tsx`，基于单 Agent `ChatView` 的成熟布局（`overscroll-y-contain` 滚动容器、玻璃顶栏、搜索条、错误/提示条、固定登录卡槽、`TranscriptAnnouncer`、统一底栏直达底部按钮与选区引用栏），`ChatView` 与 `GroupView` 共用同一外壳，同时保留房间主页解耦、`bare` 旁贴模式、`GroupCallOverlay`、`RoomSetup` 与 `RoomTextMessage` 浅比隔离。
  2. 在 `src/lib/transcript-quotient.ts` 统一 `buildConversationQuotient`、`flattenConversationQuotientMessages` 与 `conversationBlockRests`（`direct` 零开销直通、`room` 完整保留 `roomTurnFolds` 与活动折叠）。
  3. `GroupView`、`SplitTabWorkspace` 与 `ForkPanel` 全面切换至对称的 `currentTaskGroup`，彻底隔离同房间多话题之间的置顶消息、上下文用量与运行态。
- **验证状态**：
  - 已通过：`conversation-quotient.test.ts`（2/2）、`pnpm typecheck`、`oxlint --deny-warnings`（0 告警）与生产 `pnpm build`。


---

### PATCH-041: 后端代数和类型会话内核（`conversation-kernel`）与房间在场保活对齐
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（后端统一收口，严格吸收枢接/Koda/合契对抗审查裁定）
- **补丁分类**：后端内核收束与保活修复（`local-extension`，严格保留单/多成员运行语义隔离与 `PATCH-026`/`PATCH-038` 全部不变量）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`040`）
- **状态**：`ready`（已并入热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-041/`，由 `auto-update-watcher.py` 闲时排空自动接管）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0041-backend-algebraic-conversation-kernel.patch`（SHA-256: `3e52c942abdc4b882f285dc11f5b356ffe82fa09a792e59bdd2770de7b5c66b7`，10 文件，+276 / -64）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `ac50f41`）
- **改动摘要**：
  1. 新增 `server/conversation-kernel.ts`，定义显式代数和类型 `ConversationThreadRef`（`kind: "direct" | "room"`，绝不以 `members.length === 1` 误判 1 人房间为直聊）、单一归属解析器 `resolveConversationThread`（完整兼容 `group.dm` 并防空 ID 污染 `ThreadCache`）与共享发送信封预检 `validateSendBodyEnvelope` / `parseValidatedThreadId`。
  2. 接入 `server/routes/threads.ts`、`server/routes/channels.ts` 与 `server/routes/bot-messages.ts`，保留单聊 `admit("direct-busy")`/`beginTurn` 与房间 `admit("room")`/`runClaimedGroupMemberTurn` 的核心运行语义与 `PATCH-038` 前缀缓存守恒。
  3. 修复 `server/index.ts` 中 `sawChat` 仅限单 Agent 的盲区与 `channels.ts` 切房间线程漏调 `sawThread`，使房间线程完整接入 `PATCH-038` 温热引擎保活。
- **验证状态**：
  - 已通过：`conversation-kernel.test.ts`（3/3）、`room-sessions.test.ts`（114/114）、`delta-context.test.ts`、`pnpm typecheck`、`oxlint --deny-warnings`、`pnpm build:server`、`smoke-packaged-server.mjs`（9/9）与干净基线 41 补丁全量重放构建 `v0.1.181-hotupdate-041`。

---

### PATCH-042: L0–L3 共享上下文几何域隔离、L3 瞬时叶撤销、房间热会话重置与多成员流式气泡隔离
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（按几何构造区分共享上下文的全局与局部性质，同步修复 `PATCH-038` 分叶撤销与房间并发边界，并约束存量数据）
- **补丁分类**：上下文内核与并发隔离修复（`local-extension`，零流形插件符号、零破坏稳定前缀缓存）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`041`）
- **状态**：`ready`（已并入热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-042/`，由 `auto-update-watcher.py` 闲时排空自动接管）
- **归档文件与校验**：
  - 独立补丁文件：`openmausbot-patches/patches/0042-context-sheaf-domain-isolation-and-l3-clearance.patch`（SHA-256: `9be237abb5de2fbef85ff6d272897add7e08d230e8f974a680c010e6460494e2`，14 文件，+799 / -34）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `d3b1a32`）
  - 设计规格：`openmausbot-plugins/docs/21-共享上下文全局与局部层截面重构及存量治理规范.md`
- **改动摘要**：
  1. 新增 `server/context-domain.ts` 与 `Coordinator.lineageRoots`，以四元组 `(groupId, projectRoot, botProjectKey, lineageRoots)` 刻画线程几何支撑域，过滤公共目录与多仓聚合目录，显式隔离不同 `BotProject`，并打通分叉链与 `runtime.db` 派工血缘。
  2. `server/memory-topics.ts` 解析 `scope: global | [...]`，`server/recall.ts` 在 `topicPassages` 与 `memoryPassages` 双通道统一挂载 `topicScopeAllows` 堵死 FTS 绕过漏洞，并对无 `scope` 旧专题设置泛化词门槛；`server/index.ts` 将 `auto-recall` 会话召回限定于同域线程。
  3. `server/recent-work.ts` 区分同域（保留简明进展）与跨域（仅渲染无正文 `[other domain]` 目录坐标行）。
  4. `server/drivers/prompt-split.ts` 实现 L3 瞬时叶（含 `skill-instructions` 与 `:*`）退场单次撤销声明、仅 `recent` 变动时的轻量索引头及次轮零抖动水位推进。
  5. `server/host/room-sessions.ts` 对齐 `antigravityAgent` 的 `expensive` 保活期，在 `PER_MEMBER_WARM_ENGINES` 的 `start`/`legacy` 显式带 `sessionReset: true`，并收紧 `matchFlight` 优先按 `botId`/精确 `turnId` 匹配且拒绝多未绑定并发抢占；`src/state/live-reply.ts` 在 `content.delta`/`turn.started`/`isTurnEnd` 三处实现多成员流式气泡隔离；`server/team-memory.ts` 与 `server/routes/team-context.ts` 新增跨 `key` `supersede` 接口。
- **验证状态**：
  - 已通过：10 套测试（254/254）+ 变基后交叉回归（39/39，含 `context-scope.test.ts` 与 `conversation-kernel.test.ts`）、`pnpm typecheck`、`oxlint --deny-warnings`、`pnpm i18n:check`、`pnpm build`、`pnpm build:server` 及纯净基线 42 补丁重放构建 `v0.1.181-hotupdate-042`。

---

### PATCH-043: L2→L1→L0 几何记忆升格与模型语义整理提升机制（确定性辅助 + 模型语义裁决）
- **记录时间**：2026-11-29
- **需求发起**：王亦梁（要求补齐「确定性计算辅助 + 模型语义判断」的向上提升与整理闭环）
- **补丁分类**：记忆维护与几何提升内核（`local-extension`，零流形插件符号、零破坏前缀缓存）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`042`）
- **状态**：`archived`（已并入正交专题 `TOPIC-10`/`11`）
- **归档文件与校验**：
  - 历史线性补丁文件：`openmausbot-patches/archive/linear-0001-0044/0043-memory-geometric-promotion-and-semantic-lifting.patch`（SHA-256: `28fedd3592ed6e0263aec58aca34becff1b44df5c50f65cf964c1bea33877f1c`，10 文件，+1195 / -49）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `16f8ee2`）
  - 设计规格：`openmausbot-plugins/docs/21-共享上下文全局与局部层截面重构及存量治理规范.md`（§2.3）
- **改动摘要**：
  1. 新增 `server/memory-promotion.ts`：实现确定性支撑域推导 `deriveScopeFromDomain`、泛词别名清洗 `sanitizeTopicAliases`、逐分钟流水拦截 `isEphemeralTelemetryLine`、L1→L0 全局 `About me` 门禁 `evaluateGlobalAboutMeGate`、L2 多纤维重叠预聚类 `findOverlapGluingCandidates`、无 `scope:` 专题扫描 `findTopicsNeedingScope`、跨 `key` 团队记忆查重 `findSimilarTeamMemory` 与模型语义裁决 `promotionPrompt` / `parsePromotions`。
  2. `server/memory-topics.ts` 扩展 `mergeTopicText` 自动写入/合并 `scope:`，新增 `updateTopicFrontmatter` 保专题正文逐字节不变；`memory-capture.ts`、`memory-organize.ts` 与 `memory-upkeep.ts` 贯通域提示、流水沉降每日日志、L0 门禁自动降级保全本地 `MEMORY.md` 以及 `promote(botId)` 语义提升阶段（零候选短路零成本）。
  3. `server/team-memory.ts`、`server/team-memory-requests.ts` 与 `server/index.ts` 新增跨 `key` `supersedes` 与 `similarExisting` 查重提示（保持上游 MCP 工具定义字节零膨胀）。
- **验证状态**：
  - 已通过：7 套测试（144/144，含新增 `memory-promotion.test.ts` 7/7）、`pnpm typecheck`、`oxlint --deny-warnings`、`pnpm i18n:check` 及纯净基线 43 补丁重放构建 `v0.1.181-hotupdate-043`。

---

### PATCH-044: 全量审计安全隔离、热更 Fail-Closed 验签、池级无损 `repack` 与 44→11 正交压缩收口
- **记录时间**：2026-11-30
- **需求发起**：王亦梁（响应精简全量 43 补丁与运行态只读审计报告 `docs/22-精简-全量43补丁与运行态冗余及漏洞扫描报告.md`，要求全量落地 P0/P1/P2 修复、磁盘瘦身与 44→11 补丁正交压缩）
- **补丁分类**：安全隔离加固、运行态瘦身与补丁治理（`local-extension`，`patchLevel=44`）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`043`）
- **状态**：`applied`（已与 `PATCH-001`–`043` 共同正交收敛为 11 份专题补丁 `TOPIC-01`–`11`，并打包为 `v0.1.181-hotupdate-044`）
- **归档文件与校验**：
  - 历史线性补丁文件：`openmausbot-patches/archive/linear-0001-0044/0044-security-isolation-and-runtime-hardening.patch`（SHA-256: `701b9e8a934b9ba87940d5b29b5ec0f8af2966efd9c1dece779dd6d8b9db60ee`，20 文件，+567 / -72）
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `f5be1ce`）
  - 审计来源：`openmausbot-plugins/docs/22-精简-全量43补丁与运行态冗余及漏洞扫描报告.md`
- **改动摘要**：
  1. **[P0-1] 伞仓支撑域穿透根治**：`server/context-domain.ts` 导出支持 2 层嵌套多仓检测的 `isMultiRepoContainer`（不因父仓自带 `.git` 短路），`normalizeProjectRoot` 在向上寻根每一步先拦截多仓伞根，`domainsIntersect` 收紧为叶级 `projectRoot` 精确相等。
  2. **[P0-2] Ad-hoc 官方自动更新守卫**：`electron/updater.mjs` 检测到 `OMB_DISABLE_AUTO_UPDATER=1`、`local-updates/active.json`、`local-patchset.json` 或 macOS `Signature=adhoc` 时自动跳过 `electron-updater`（消除每小时重下全量包与 Squirrel 验签报错）。
  3. **[P0-3] 热更 Fail-Closed 验签与包体瘦身**：`scripts/desktop-server-entry.mjs` 与 `server/local-update-drain.ts` 改为 Fail-Closed 强制非空 64 位 SHA-256，全量校验 `serverFilesSha256` 覆盖全部 27+ 服务端代理/工作线程脚本，并透传 `OMB_LOCAL_UPDATE_SERVER_SHA256` 消除启动期二次 `18 MB` 重算；`scripts/bundle-server.mjs` 剥离 `2,094` 个未引用 `tsc` 中间文件（`dist-server` 降至 40 文件 / `39 MB`）。
  4. **[P0-4] 全局 L0 `About me` 门禁全闭合**：`server/memory-upkeep.ts`（`runDream`）与 `server/memory-forget.ts`（`botMemoryUpdate(action="prefer")`）统一接入 `evaluateGlobalAboutMeGate`（未达跨领域门禁自动降级写入本 Bot `MEMORY.md`，`runDream` 补写 `scope:` 与流水过滤）。
  5. **[P1-1/3/4/5 & P2-2] 运行态与脚本加固**：`server/checkpoints.ts` 新增拒止多仓伞根与 100% 无损 `repackPoolObjects`（基于全 `.idx` 对象并集 `git pack-objects`，绝不误删任何 Bot 活对象）；`server/index.ts` 与 `prompt-split.ts` 接线启动与周期清理废弃/无 `leaves` 回执；`server/recall.ts` 对短 ASCII 范围标签改用词边界匹配；`server/drivers/session-idle.ts` 收紧 `IDLE_ENGINES_MOST` 至 `8`、内存压力阈值提至 `4 GiB`；`TeamMemory.update()` 冲突统一抛 `TeamMemoryConflict`（409）；`workspace-explorer.ts` 扩展 `blockedRoots`（`Keychains`、`Cookies`、`.kube`、`.config/gh`、`.netrc`）；`apply-local-update.py` / `auto-update-watcher.py` 写入回滚阻断清单防 60s 覆盖、热更包自动保留最近 3 份、`patchLevel` 单调排序与 Tier-2 90s 启动健康轮询；`build-local-update.sh` / `build-release-candidate.sh` 升级为动态测试搜集门禁。
  6. **正交压缩与母本固化**：官方 `OpenMausBot-0.1.181-official.app` 迁出固化至 `openmausbot-patches/official/`；44 份线性补丁正交压缩为 11 份专题补丁（`TOPIC-01`–`11`），剔除 `5,553` 行历史折返并完成逐字节 Git 树等价校验。

---

### PATCH-045: 房间并行车道打通、Antigravity 工具预算优先底线、共享宿主文件协作传参与重复调用去误报
- **记录时间**：2026-11-30
- **需求发起**：王亦梁（基于 30 分钟运行轨迹回放中发现的房间退化串行与队友协作 17.4% 报错率，要求优先修复并发与工具丢失/协作边界）
- **补丁分类**：运行态并发与协作可靠性修复（`local-extension`，`patchLevel=45`，已合入 `TOPIC-05`/`07`/`11`）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`044`）
- **状态**：`applied`（已打包 `v0.1.181-hotupdate-045` 并于 `2026-11-30 03:11` 静默激活运行）
- **源码提交**：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `1cd72a1`，11 文件，+149 / -15）
- **改动摘要**：
  1. 打通房间内/房外多 Bot 并行车道并消灭首单锁房（`room-jobs.ts`、`index.ts`）。
  2. 为 `agents` 核心协作与自动化工具在 Antigravity 55 KB 工具预算中设立优先配额底线（`tool-list-budget.ts`、`own-mcp-session-budget.ts`）。
  3. 放行本机同宿主非敏感共享项目文件的 `coordinate_bots` `files` 传参（保持隐藏与系统目录 403 阻断，`message-file.ts`、`bot-attachment.ts`、`index.ts`）。
  4. 消除 `loop-guard.ts` 对截断 `File ...` 与无参 `Run ...` 的重复误报。
- **验证状态**：`oxlint --deny-warnings` 0 warnings（234 文件）、`pnpm typecheck` 0 errors、`pnpm i18n:check` 通过、68/68 vitest 套件 883/883 全过、`smoke-packaged-server.mjs` 9/9 通过。

---

### PATCH-046: 零损加速降本组合包（2–5 项：8KB 头尾裁剪、只读巡检轻量路由、12 文件源码协作放行与 session/resume 去重）
- **记录时间**：2026-11-30
- **需求发起**：王亦梁（基于 986 次历史 Gemini 用量账单拆解与四档高概念/形式复杂度并行对照实验结论，要求落地加速省成本 2–5 项，并恢复 30 分钟 Agent 主动语义巡检）
- **补丁分类**：运行态加速降本与协议鲁棒性增强（`local-extension`，`patchLevel=46`，已正交合入 `TOPIC-05`/`07`/`11`）
- **基准版本**：`v0.1.181`（commit `4556df2` + `PATCH-001`–`045`）
- **状态**：`ready`（已产出零重签热更新包 `openmausbot-patches/updates/v0.1.181-hotupdate-046/`，待 `auto-update-watcher.py` 在全线程空闲时静默排空激活）
- **归档与校验**：
  - 源码提交：`openmausbot-sandbox/sandbox-src/`（分支 `sandbox/live`，commit `c6f7ef2`，22 文件，+370 / -102）
  - 专题补丁更新：`TOPIC-05`（58 文件）、`TOPIC-07`（42 文件，SHA-256 `5d1c019eda77…`）、`TOPIC-11`（5 文件）；11 专题从 `4556df2` 全量重放 Git Tree SHA 100% 匹配（`c0ff9858e48ad50e88aa5a9466b6005aaa3b7565`）
  - 设计意图登记：`openmausbot-patches/patch-intents.json`（`v0.1.181-hotupdate-046` 4 项验收意图）
- **改动摘要**：
  1. **[第 2 项 · 超大工具输出外置裁剪]**：`server/drivers/agents-result.ts` 将外置裁剪阈值由 `24,000` 降至 `8,000` 字符，并改为 **4,500 头 + 1,500 尾结构化预览**（带总字符/行数与 `tool_result_read` 精确偏移指针，首轮即见尾部报错/汇总）；`server/host-file-tools.ts` 为宿主机 `read_file` 新增 `start_line`/`end_line` 行范围参数与 `>24,000` 字符头尾自动预览，避免单次读大文件灌入数 MB 未缓存上下文。
  2. **[第 3 项 · 纯检索/巡检轻量档路由，主脑零降档]**：`server/turn-route.ts` 与 `server/index.ts` 新增严格保守的 `isMechanicalLightweightTask` 分类器，仅将纯只读定时巡检（`patrol_routine`）与短事实位置查询（`lookup_consult`）路由至同厂商高速轻量档（失败经 `QuickModelFallback` 透明回退主模型），同时强黑名单锁定所有数学/形式/架构/改码/深度语义任务 100% 留在旗舰主模型；并扩充中文简短应答 `ACK` 识别。
  3. **[第 4 项 · 压串行步数与消除高频报错返工]**：直击 05:57 告警中 40% `coordinate_bots` 失败根因——将 `HANDOFF_FILES_PER_MESSAGE` 与 `coordinate_bots.files` `maxItems` 由 `5` 提至 `12`（`handoff-files.ts`、`agents-call.ts`、`agents-catalog.ts` 及全部工具表金标）；`message-file.ts` 放行 `.lean`/`.py`/`.rs`/`.ts`/`.tsx`/`.js`/`.yaml`/`.toml`/`.sql`/`.tex`/`.log`/`.patch`/`.diff`/`.go`/`.c`/`.cpp`/`.java` 等非可执行纯文本源码与形式文件（按 `text/plain` 安全存储，`.sh`/`.html`/`.svg` 等可执行/活跃脚本维持 415 阻断）；`agents-blank-arguments.ts` 扩充空白可选字段与空数组清洗。
  4. **[第 5 项 · 压平热变前缀与根除系统提示词重复注入]**：`server/drivers/acp/session-system.ts` 与 `core.ts` 新增 `sessionSystemForResume`，在 `session/resume` / `session/load` 恢复持久会话且稳定系统提示词 SHA-256 未变时不再重复发送 `_meta.antigravity.systemPrompt.append`（消除重启/池回收后 36 KB 系统提示词双倍追加）；`prompt-split.ts` 归一化 `recent` 叶内 `today`/`yesterday` 跨日时间戳以消除零实质变化的热变抖动，并将无 `leaves` 旧格式回执清理周期由 24h 收紧至 1h；`system-prompt.ts` 在稳态批处理指令中补充长文落盘、聊天不复述规范。
- **验证状态**：
  - 已通过：10 套定向专项单测（含新增 `agents-result` 头尾裁剪、`host-files` 行范围与自动预览、`turn-route` 轻量路由与旗舰保护、`message-file` 源码放行/脚本阻断、`prompt-split-leaves` `sessionSystemForResume` 去重与跨日防抖）；纯净基线重放 `oxlint --deny-warnings` 0 warnings（243 文件）、`pnpm typecheck` 0 errors、`pnpm i18n:check` 16 语言有效、68/68 vitest 套件 **884/884** 全过、`pnpm build` & `pnpm build:server` 成功、`smoke-packaged-server.mjs` **9/9** 通过。

---

### PATCH-048: 房间电脑入口与完整面板统一
- **记录时间**：2026-12-01
- **需求**：房间右上角使用普通对话的电脑图标，打开后功能一致。
- **状态**：`applied`，2026-12-01 03:46:15（上海时间）已自动排空激活；2026-12-01 03:47:03 回读 active/running 均为 048，UI 与 35 份服务端脚本 SHA-256 一致，应用签名不变。
- **实现**：房间统一复用 `ComputerPanel` 并可选成员，保留 group 所有权的文件/IDE；服务端只读电脑投影支持成员所属房间线程，拒绝无关成员与私聊 grant 穿透；Auto 预览遵循房间语义。
- **归档**：合入 `TOPIC-02` / `TOPIC-03` / `TOPIC-11`；独立源码提交 `77345ea0d1f4b2b01edf14bf01e6ac617fb848dd`，未合并其他线程的 Electron 未提交改动。
- **验证**：相关 8 套 97/97、干净基线发布门禁 70 套 895/895、类型/国际化/lint、前后端构建及打包启动检查通过；隔离 HTTP 状态、控制与权限拒绝检查通过；深色/浅色/390px 窄屏确认。全仓尝试的 18 个服务端失败与普通电脑页签原有失败均在 047 基线复现，不宣称全仓无失败。
- **交付**：`openmausbot-patches/updates/v0.1.181-hotupdate-048/`，沿用上一版 047 回退；未替换或重签正式 `.app`。
- **验收记录**：[/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/ac5c6289-4d57-4217-82dd-db6a99b0985b/room-update-048.md](/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/ac5c6289-4d57-4217-82dd-db6a99b0985b/room-update-048.md)。

---

### PATCH-049: 带行号文本链接复用 IDE 打开
- **记录时间**：2026-12-01
- **状态**：`applied`，2026-12-01 04:25 由现有自动更新监控激活，回读版本与校验值一致；当前窗口 ⌘R 加载，服务端未重启。
- **实现**：共用路径解析支持 `:行号` 与 `:行号:列号`，普通会话和房间复用原有 IDE；未新建面板。
- **验证**：200 项相关测试、类型/国际化/lint、隔离服务健康检查、独立只读审查；干净基线发布 Test Files  70 passed (70), Tests  897 passed (897)；前后端构建与打包启动检查通过。全部 35 个服务端脚本与 048 一致，无需重启。
- **归档**：TOPIC-02，源码提交 `982bfc2c0d40f73d8433745fca3a7cb638a715b4`，补丁修改前备份 `/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/ac5c6289-4d57-4217-82dd-db6a99b0985b/patch-049-previous`。
- **记录**：/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/ac5c6289-4d57-4217-82dd-db6a99b0985b/link-update-049.md。正式应用未修改或重签。

---

### PATCH-050: IDE 工作目录祖先导航恢复（已生效）
- **状态**：`applied`，北京时间2026-12-01 04:54:03经既有空闲监控生效；激活和运行服务端均为050，UI与35服务端脚本及应用CDHash校验通过。
- **实现**：目录导航允许经DATA_DIR根，仅列workspaces/task-workspaces真实目录，内容读写/raw限制不变；复用普通/房间IDE自动展开、滚动、选中。
- **验证**：相关41项，干净基线发布71套901项，类型/国际化/lint、构建及打包启动检查、UI及35服务端脚本SHA校验通过。
- **门禁**：合契assignment e40c4450-7c69-4edb-a56d-5821343ca703因账户额度耗尽失败，0工具调用，不构成验收。原生独立审查无阻塞但不替代指定门禁。
- **候选与证据**：/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/ac5c6289-4d57-4217-82dd-db6a99b0985b/tree-release-staging/openmausbot-patches/updates/v0.1.181-hotupdate-050；/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/ac5c6289-4d57-4217-82dd-db6a99b0985b/tree-update-050.md。
- **最终审核**：2026-12-01 用户明确授权“你直接审核就行了”；拓维复核源码树、所有专题补丁、包内35服务端脚本及UI校验值，批准发布；源码提交 `9da3b438875f2d6d4ab808ae6d93b6e9d9f68286`。

- **运行证据**：/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/ac5c6289-4d57-4217-82dd-db6a99b0985b/tree-live-verification.json。一次未带登录态的线上目录请求返回403，未声称线上接口通过；此前隔离HTTP/真实组件验证通过。未新增巡检自动化。


---

### PATCH-051: 多同僚高并发下窗口渲染器主线程满载与内存膨胀根治（纯前端热更新，已生效）
- **记录时间**：2026-12-01
- **需求**：解决多同僚并发流式写入且开启右侧电脑/IDE 面板时单窗口渲染进程高 CPU（80%–143.4%）与内存线性暴涨（688 MB → 1,530 MB / 7 min）引发的交互严重卡顿。
- **状态**：`applied`，北京时间 `2026-12-01 23:57:54` 经既有自动更新监控完成纯前端无重启生效；回读 `active.json` 为 `v0.1.181-hotupdate-051`（`uiIndexSha256=107d13cb0569…`），全部 35 份服务端脚本与 `050` 100% 一致（`serverEntrySha256=75c2f5dac143…`），服务端未重启、未中断任何活跃线程，正式应用签名不变（`CDHash=fa07c35e7ff4a7b57b3df5225360e3e97508568e`）；当前窗口按 `⌘R` 即刻加载。
- **实现**：
  1. `src/state/store.tsx` / `src/state/message-history.ts`：`backgroundThreadEvents` 仅在真实切页窗口（`switchingRoom || awaitingThreadSnapshot || switchingTo`）缓冲；不可见对话的中间态 `activity` 补丁合并进 `staleThreads` 而不再克隆长消息数组或抢占 `mascotMotion`，切回对话时由既有 `followHeldTails` 自动对账恢复，终态 `tool?.ok` 与 `text` 仍正常更新侧栏徽标与预览；
  2. `src/components/ComputerPanel.tsx` / `src/components/RoomComputerPanel.tsx` / `src/components/lazy-screens.tsx` / `src/App.tsx`：`ComputerPanel` 移除全量 `useStore()` 改为 8 窄切片 `useStoreSelector(..., sameFields)` + `pureScreen` 包装，`RoomComputerPanel` 窄选房间成员并复用 `lazy-screens.tsx` 的 `ComputerPanel`（兼消除 300ms `React.lazy` 挂起），`App.tsx` 稳定回调引用；
  3. `src/components/Sidebar.tsx` / `SidebarTiles.tsx` / `PinnedCircleThreads.tsx`：非选中后台工作同僚收敛连续 60fps SVG `<mask>` `animated` 循环，保留 `working` 表情、在线工作点与阶段文案；
  4. `src/state/live-reply.ts` / `src/state/turn-status.ts`：无订阅者后台流式分片跳过空转 `requestAnimationFrame` 调度，底层状态表照常更新。
- **门禁与验证**：
  - 独立门禁：合契（assignment `77b54bfc-de12-4cb7-a67b-305b966344ba`，8 工具调用全成功）只读核验 5 项验收标准并实跑 5 套 71 项测试，结论 **PASS**；
  - 干净基线发布门禁（`build-local-update.sh v0.1.181-hotupdate-051`）：11 专题从 `4556df2` 重放 Tree SHA 100% 匹配（`c5522ed6058e90daf52c2f6039799ab74016c284`），`oxlint --deny-warnings` 255 文件 0 warnings、`pnpm typecheck` 0 errors、`pnpm i18n:check` 16 语言有效、72 套 **905/905** 全过、前后端构建与打包服务端冒烟（9/9）全过。
- **归档与证据**：合入 `TOPIC-02` / `TOPIC-03` / `TOPIC-04`；源码提交 `cedbfd8da205c14c16728f3c58a63c55f12aeb56` + 测试适配 `b5033f7281173a4ddad0c8aa6c56ad477069c6e6`；修改前备份 `/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/57a86698-f430-494d-813d-a95a6675fec4/patch-051-previous`；交付包 `openmausbot-patches/updates/v0.1.181-hotupdate-051/`；说明与记录 `/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/57a86698-f430-494d-813d-a95a6675fec4/patch-051-renderer-perf.md`。


---

### PATCH-052: 本地桌面镜像降频、收件箱去全量序列化比对与烹饪胶囊回流修复（纯前端热更新，已生效）
- **记录时间**：2026-12-02
- **需求**：根治同时展开「屏幕 → 这台电脑」「收件箱」与工作态「烹饪中…」胶囊时的持续高 CPU / GPU / `WindowServer` 占用。
- **状态**：`applied`，北京时间 `2026-12-02 00:54` 经既有自动更新监控自动完成纯前端无重启生效；回读 `active.json` 与线上首页校验值均为 `v0.1.181-hotupdate-052`（`uiIndexSha256=7389e9141ef5…`），全部 35 份服务端脚本与 `050`/`051` 100% 一致（`serverEntrySha256=75c2f5dac143…`），服务端未重启、未中断任何线程，正式应用签名不变（`CDHash=fa07c35e7ff4a7b57b3df5225360e3e97508568e`）。
- **实现**：
  1. `src/components/ComputerPanel.tsx`：本地桌面截屏预览增加 `inFlight` 防重入锁与 `!isWindowActive()` 失焦跳过，轮询周期由 `3s / 30s` 放宽为 `15s / 60s`（首次挂载首帧立即可见）；
  2. `src/components/lazy-screens.tsx`、`src/components/inbox/InboxPanel.tsx`、`src/components/inbox/InboxActive.tsx`：`InboxPanel` 接入 `pureScreen` 屏障隔离 `App` 重绘，以零分配标量比较器 `sameAttentionThreads` / `sameOpenThread` 替换 `sameJson` 全量序列化比对；
  3. `src/components/skill-burger/BurgerPill.tsx`：`useLayoutEffect` 补齐 `[]` 依赖数组并去重 `setWidth`，仅在挂载时建立一次 `ResizeObserver`，消除每次渲染重建监听与强制 `scrollWidth` 回流。
- **门禁与验证**：
  - 独立门禁：合契（assignment `3d2d6c40-1ea1-4783-8b0d-a76af2c44a8b`，5 工具调用全成功）核验 4 项验收标准并实跑 7 套 114 项测试，结论 **PASS**；
  - 干净基线发布门禁（`build-local-update.sh v0.1.181-hotupdate-052`）：`oxlint --deny-warnings` 256 文件 0 warnings、`pnpm typecheck`、`pnpm i18n:check`（16 语言）、72 套 **906/906** 回归测试、前后端构建与打包服务端冒烟（9/9）全过。
- **归档与证据**：合入 `TOPIC-02` / `TOPIC-03` / `TOPIC-04`；源码提交 `94fe7e3354c1d84dc27a4277bcc0c529dd822171`（Tree `1f846ce8e68210833c9ac32fe83ef8ed49071ba1`）；修改前备份 `/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/57a86698-f430-494d-813d-a95a6675fec4/patch-052-previous`；交付包 `openmausbot-patches/updates/v0.1.181-hotupdate-052/`；记录文档 `/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/57a86698-f430-494d-813d-a95a6675fec4/patch-052-renderer-perf.md`。

### PATCH-053（2026-12-02 · `v0.1.181-hotupdate-053` · 纯前端无重启热更新）
- **归属正交专题**：`TOPIC-03`（新增 `src/components/ThreadRefs.tsx`、`src/components/ObjectAvatar.tsx`、`packages/phone-protocol/src/open-bot-avatar/dom/clock.ts`，更新 `src/lib/drafts.ts`）、`TOPIC-04`（新增 `src/components/MentionTextarea.tsx`，更新 `src/components/Composer.tsx`、`src/state/thread-store.ts`、`src/components/multi-bot-perf-051.test.ts`）
- **根因定位（Koda + 绘境 + 枢接联合排查）**：实机新窗口虽已加载 `052`，渲染主线程仍占 `77.3% CPU / 1.15 GB RSS`、GPU `31.8%`、`WindowServer` `48.2%`（服务端仅 `4.1%–6.0%`、日志无报错）；输入体感卡顿直接来自每按键双重强制同步回流（`MentionTextarea`）与同步 `localStorage` JSON 读写（`drafts.ts`），叠加 `ThreadRefsProvider` 根级全扫、`ObjectAvatar`/头像时钟隐藏不停帧、`threadsById` 永不驱逐。
- **核心改动（0 服务端改动）**：
  1. `MentionTextarea.tsx`：缓存行高与 16 项镜像排版样式（仅挂载/`className`/宽度变化时调用 `getComputedStyle`），正向打字快路径跳过每键 `height="auto"` 双重强制同步回流；
  2. `drafts.ts`：`omb-draft-send-ids` 增加按 `Store` 实例 `WeakMap` + 原始串比对缓存，空项 `markDraftEdited` 0 I/O 短路；
  3. `Composer.tsx`：`pendingApprovals` 包入 `useMemo`；
  4. `ThreadRefs.tsx`：`ThreadRefsProvider` 改用 `useStoreSelector` 按 `currentBotId` + 线程签名比对；
  5. `ObjectAvatar.tsx` & `packages/phone-protocol/src/open-bot-avatar/dom/clock.ts`：补齐 9 项 `useEffect` 依赖并加入 `document.hidden` / `visibilitychange` 停帧守卫；
  6. `thread-store.ts`：`syncThreadsFromOwners` 增加 `MAX_INACTIVE_THREAD_BUCKETS = 24` 非活跃历史桶有界驱逐。
- **门禁与构建证据**：
  - 隔离仓提交：`f97313fca6b776b6114d2f3b0225a1e126431bb4`（Tree SHA `582341461597e337f0e6bfa8b4ddd90935acd223`）
  - 合契门禁：`PASS`（assignment `03bfd15e-e271-4862-bfdb-2e27d4f8a3d5`，独立复验 10 套件 108/108 tests + 0 服务端改动 + 专题零重叠）
  - 干净基线构建：`v0.1.181-hotupdate-053` 通过全量 lint/typecheck/i18n/Vitest 与 packaged server 冒烟
  - 在线指纹：`uiIndexSha256 = 17ccae849422791955a1e71e390cfe4751a30bf6b3085b1deb563fdd26654949`（`http://127.0.0.1:8799/` 实测一致），`serverEntrySha256 = 75c2f5dac143d207fef6d0c57e46bf99d9d2e633ad69c22a8696d6aa50c658ac`（35/35 服务端文件 100% 不变），`/Applications/OpenMausBot.app` CDHash 保持 `fa07c35e7ff4a7b57b3df5225360e3e97508568e` 未触碰
  - 设计与验收记录：[patch-053-typing-perf.md](file:///Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/57a86698-f430-494d-813d-a95a6675fec4/patch-053-typing-perf.md)

### PATCH-054（2026-12-03 · `v0.1.181-hotupdate-054` · 四支柱整体框架级性能重构，含服务端视图作用域 SSE）
- **归属正交专题**：`TOPIC-01`（`ChatMarkdown.tsx`、`CodeBlock.tsx`、`markdown-render-cache.ts`、`styles.css`）、`TOPIC-03`（`runtime-scheduler.ts/.test.ts`、`store-slices.ts/.test.ts`、`App.tsx`、`Sidebar.tsx`、`SidebarThreadRow.tsx`、`SidebarTiles.tsx`、`HeaderThreadTabs.*`、`RoomFeedView.tsx`、`WindowFrameBar.tsx`、`AccountMenu.tsx`、`WorkingIndicator.tsx`、`notice-dialogs.ts`、`drafts.ts`、`clock.ts`、`mount.ts`、`scripts/check-store-usage.mjs`）、`TOPIC-04`（`virtual-transcript.ts/.test.ts`、`ChatView.tsx`、`Composer.tsx`、`ConversationShell.tsx`、`HandoffExchange.tsx`、`MentionTextarea.tsx`、`TurnPresence.tsx`、`composer-dock.ts`、`live-events.ts`、`store.tsx`、`event-view-scope.test.ts`、`chat-width.test.ts`）、`TOPIC-11`（`server/sse-view-scope.ts/.test.ts`、`server/index.ts`）。11 份专题补丁总计 285 文件零交集。
- **架构重构四大支柱（绘境 + 枢接 + Koda 并行落地，合契终审）**：
  1. **Phase 1 统一调度底座与输入区物理隔离（绘境）**：新增 `src/lib/runtime-scheduler.ts`（窗口活动度状态机 `focused-typing`/`focused-idle`/`unfocused`/`hidden`、共享轮询总线 `subscribePolling`、250ms 防抖/`requestIdleCallback` 异步存储落盘队列、32MB 总预算 `MemoryGovernor`）；`useComposerDockPad` 改写容器 CSS 变量 `--composer-dock-pad`/`--composer-dock-box` 并加 `contain: layout style` 隔离；头像时钟加入失焦/隐藏暂停与等待态 `setTimeout` 休眠，非 hex 样式 1s 缓存；`.transcript-row` 增加 `content-visibility: auto; contain-intrinsic-size: auto 88px`。
  2. **Phase 2 状态核分片与根组件去耦合（枢接）**：新增 `src/state/store-slices.ts`（`useShellLayout`/`useActiveOwner`/`useForkPanelOwner`/`useUnreadSummary`/`useNeedsYouVersion`/`useSidebarBots`/`useSidebarGroups` 等值等价投影）；`src/App.tsx` 与 `src/components/Sidebar.tsx` 彻底清零全量 `useStore()`（0 处）；新增 `scripts/check-store-usage.mjs` 架构门禁锁定核心入口 0 处与全局上限。
  3. **Phase 3 动态高度虚拟列表（绘境）**：新增 `src/lib/virtual-transcript.ts` 并在 `ChatView.tsx` `MessagesList` 接入视口动态高度虚拟化（`<= 30` 条或零高度测试环境直通；长对话仅挂载视口上下 `800px` 缓冲区，共享单 `ResizeObserver` 缓存真实行高，强制保活 `atTail` 尾部 2 项及 `editingId`/`unreadDividerId`）。
  4. **Phase 4 前后端视图作用域 SSE 双通道（Koda + 枢接）**：服务端新增 `server/sse-view-scope.ts` 与 `POST /api/events/scope`（`GET /api/events` `hello` 返回 `clientId`，对已注册 `ViewScope` 连接按 `activeThreadIds`/`watchingComputerBotIds` 精准投递 `screen`/`runtime`/`message`/`message.patch`/`thread`，未注册时 `scope === null` 100% 向后兼容全量推送）；前端 `live-events.ts` + `store.tsx` 同步窗口兴趣集（去重防抖、断线重连自动重放、旧服务端静默降级），并通过 `bot`/`group` 摘要变化标脏后台线程确保切回自动补拉不漏消息。
- **门禁与构建证据**：
  - 隔离仓提交：`a334c73a61d11dcead12f6935935c726c43db961`（Tree SHA `3a1e5dc671399be4652aed06177a397654e3fca0`）
  - 合契最终门禁：`PASS`（assignment `b0fa7eba-824d-439f-a1f9-b6aa14639adf`，全部 5 项架构不变量 + `check-store-usage.mjs` + 8 套核心测试 50/50 独立复验通过，0 未上线流形插件代码）
  - 干净基线构建：`v0.1.181-hotupdate-054` 全量通过（11 正交补丁无冲突合入、`oxlint` 0 警、`typecheck` 0 错、`i18n:check` 16 语言、Vite 前端构建、服务端构建与 9 项打包服务端独立冒烟全绿）
  - 构建指纹：`uiIndexSha256 = 8735535825d662b922a4455a3d71dcb7e03c998ccc9a2b01a0147d880058620a`，`serverEntrySha256 = b453d0a749993034177dd6d14d9ce06924f6ebe6c9ef70cfce1792ebd31cd6d1`；`/Applications/OpenMausBot.app` 原签名未触碰；修改前备份位于 `patch-054-previous/`
  - 生效方式：因含服务端视图作用域 SSE 升级，已交付至 `openmausbot-patches/updates/v0.1.181-hotupdate-054/`，由 `auto-update-watcher.py` 在全线程空闲时自动安全排空并重载生效（不打断运行中线程）
  - 架构设计文档：[architecture-perf-overhaul.md](file:///Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/57a86698-f430-494d-813d-a95a6675fec4/architecture-perf-overhaul.md)、[phase4-server-view-scoped-sse.md](file:///Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/57a86698-f430-494d-813d-a95a6675fec4/phase4-server-view-scoped-sse.md)

### PATCH-055（2026-12-03 · `v0.1.181-hotupdate-055` · 纯前端无重启热更新 · 修复对话右键菜单被层叠上下文遮挡）
- **归属正交专题**：`TOPIC-01`（`src/styles.css`）、`TOPIC-03`（`src/components/room-feed/RoomFeedView.tsx`）、`TOPIC-04`（`src/components/ConversationShell.tsx`）。
- **根因**：`PATCH-054` 在 `.transcript-row` 引入 `content-visibility: auto`（隐式启用 `contain: layout style paint` 造成溢出裁剪与独立层叠上下文），并在 `ConversationShell.tsx` / `RoomFeedView.tsx` 的 `composerDockRef` 引入 `contain: "layout style"`（成为后代 `position: fixed` 菜单包含块并锁在 `z-[2]`），导致对话区右键菜单被遮挡/裁切；因 Phase 3 动态高度虚拟化与 CSS 变量隔离已生效，移除这 3 处属性无性能回退且恢复菜单正常层叠。
- **验证与构建**：隔离仓提交 `3f0354d`（0 服务端改动）；`typecheck`、`oxlint`、`chat-width.test.ts`（15/15）、`composer-dock.test.ts`（6/6）及干净基线 `v0.1.181-hotupdate-055` 全量构建与打包自检全绿。

### PATCH-056（2026-12-03 · `v0.1.181-hotupdate-056` · 房间内多 Thread 并行运作与每线程状态严格隔离）
- **归属正交专题**：`TOPIC-04`（`packages/phone-protocol/src/wire.ts`、`src/state/store.tsx`、`src/state/thread-store.ts`、`src/state/thread-store.test.ts`、`src/components/Composer.tsx`、`src/components/GroupView.tsx`、`src/components/GroupView.live-reply.test.ts`）、`TOPIC-05`（`server/room-member-lock.ts`、`server/store.ts`、`server/outbound-hold.ts`、`server/routes/bot-messages.ts`、`server/host/room-jobs.ts`、`server/host/room-jobs.test.ts`、`server/room-queue.ts`、`server/room-queue.test.ts`、`server/room-queue.e2e.test.ts`、`server/testing/room-handoff-agent.ts`）、`TOPIC-09`（`server/context-domain.ts`、`server/context-domain.test.ts`）、`TOPIC-11`（`server/index.ts`、`server/room-parallel-threads.test.ts`）。11 份专题补丁总计 293 文件零交集。
- **核心能力与根因改造（拓维 + 枢接 + 绘境协同实现，合契独立终审）**：
  1. **后端按房间线程活跃度隔离与有界多槽写锁（Slice A）**：`RoomMemberLock` 写租约升级为有界多槽 `Map<botId, Set<threadId>>`（默认单槽语义向后兼容）；`Store` 新增 `roomThreadActivities: Map<botId, Map<threadId, BotActivity>>` 及 `setRoomThreadActivity` / `roomThreadBusy` / `activeRoomThreads`，单条房间 thread 结束仅释放自身 `(botId, threadId)` 绝不误清兄弟线程 `busy` 状态；`botAtThreadCapacity` 统一计入 1:1、活跃房间线程与预占槽位，取消 `canAdmitDirectTurn`、`unattendedDispatchState`、`coordinator.host.busy`、`besideBusy`、`goalState` 与 `teamBoard.botFree` 对活跃房间回合的跨线程连坐拦截，保持同一具体 `threadId` 内部单写者与能力代际安全。
  2. **房间协同派工全入口纤维化、忙车道分叉与支撑域溯源（Slice B）**：`room-jobs.ts` 在 `parallelRoomJobs` 开启时全入口（含跨线程 `group_id` 单发、忙目标）走 `roomLane` 并行车道（`notify` 除外），`openLane` 通过 `isLaneBusy` 检测忙车道并自动新建兄弟 `roomLane` 并行承载；消除单任务空队列 `one at a time` 假提示；`context-domain.ts` 通过 `openedBy.roomLane` 溯源继承父房间 `groupId` / `roomName` 及 `effectiveCwd`；`room-handoff-agent.ts` 对齐回环 HTTP MCP 代理协议。
  3. **前端分屏与多标签多 Thread 状态隔离（Slice C）**：`GroupTask` 增补 `turnStartedAt?: number | null`；`thread-store.ts` 与 `Composer.tsx` 改用显式 `!== undefined` 判定，根治空闲子话题 `busyBotId: null` 穿透回退至主话题 `group.busyBotId` 的串台问题；`GroupView.tsx` 说话人、等待呼吸点与视口锚定绑定至 `threadSpeaker` / `threadWorking`；后台并行话题收到消息增补或修订自动标脏非活动 `threadsById` 桶。
- **门禁与构建证据**：
  - 隔离仓提交：`44fb9ccb9d6bd144d01926d2df7f9b6eac2262fc`（Tree SHA `494794d324a2d66926f2b0a9b3373cdbc1c92596`）
  - 合契独立门禁：`PASS`（assignment `cc593fc2-9588-4528-ae24-81778eeae77d`，逐项契约核验 + `check-store-usage.mjs` + 7 套核心单测与端到端套件 42/42 独立实跑通过，0 未上线流形插件代码）
  - 干净基线构建：`v0.1.181-hotupdate-056` 全量通过（11 正交补丁无冲突合入、`oxlint` 285 文件 0 警、`typecheck` 0 错、`i18n:check` 16 语言、Vitest 81 套 967 项 全绿、Vite 前端构建、服务端打包与 9 项独立冒烟全过）
  - 构建指纹：`uiIndexSha256 = 885ed11c685a8798bcf631eb0987b618068132459e1a67f4daacaafa12c7b9e8`，`serverEntrySha256 = fe9231bf9110342e6de176e67cc0f9f921a47ad460e85fca970221d35b3bf6f7`（35 份服务端脚本 SHA-256 全量封存）；`/Applications/OpenMausBot.app` 原签名未触碰（`CDHash=fa07c35e7ff4a7b57b3df5225360e3e97508568e`）
  - 生效方式：因含服务端与前端协同变更，已交付至 `openmausbot-patches/updates/v0.1.181-hotupdate-056/` 并同步远端仓，由 `auto-update-watcher.py` 在全线程空闲时自动安全排空并重载生效（不打断任何运行中线程）
  - 修改前备份：`/Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/21449501-d5b1-4240-9815-c6a55ce3619a/patch-056-previous`
  - 架构设计文档：[patch-056-room-parallel-threads.md](file:///Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/21449501-d5b1-4240-9815-c6a55ce3619a/patch-056-room-parallel-threads.md)

### PATCH-057（2026-12-04 · `v0.1.181-hotupdate-057` · 纯前端无重启热更新 · IDE 页面 MD 图谱与内嵌图片单独阅览）
- **归属正交专题**：`TOPIC-01`（`src/components/ChatMarkdown.tsx`）、`TOPIC-02`（新增 `src/components/MarkdownMediaViewer.tsx`、`src/components/MarkdownMediaViewer.test.ts`，更新 `src/components/WorkspaceExplorer.tsx`、`src/lib/workspace-explorer.ts`、`src/components/WorkspaceExplorer.test.ts`、`src/components/WorkspaceExplorer.navigation.test.ts`）。11 份专题补丁总计 295 文件零交集。
- **核心能力（绘境落地，0 服务端改动）**：
  1. **顶层单独阅览弹窗（`MarkdownMediaViewer`）**：经 `createPortal(..., document.body)` 挂载 `z-[90]`，支持 `25% ~ 500%` 缩放（滚轮、`+`/`-`、`100%`、`适应`、双击切换）、左键拖拽平移、`←`/`→` 键盘与按钮在整篇文档所有图谱/图片间翻页、`Esc`/点遮罩关闭、画布底色切换（主题/浅色/深色/棋盘格）；Mermaid 支持源码查看/复制/导出 `.svg`，图片支持原图下载。
  2. **工作区相对路径图片安全解析**：`WorkspaceExplorer` 预览 `.md` 时通过 `MarkdownMediaContext` 拦截相对路径及工作区内图片，防 `..` 越界后经 `fetchExplorerRawBlob` 安全加载并自动管理 `URL.revokeObjectURL`。
  3. **双入口触发**：点击 MD 中的 Mermaid 图谱（含工具栏单独阅览按钮）或任意内嵌图片直接定位打开；IDE 预览顶栏同步新增 `图谱/图片 (N)` 快捷画廊按钮；对话页零侵入。
- **验证与构建**：隔离仓 `ide-md-viewer-057-src` 提交 `5bbc62d`（基于 `PATCH-056` 干净基线）；`typecheck`、`oxlint`、`i18n:check` 及 4 套关联单测（179/179）全绿；`v0.1.181-hotupdate-057` 干净基线全量构建与打包自检全绿，修改前备份留存于 `patch-057-previous/`。

### PATCH-058（2026-12-04 · `v0.1.181-hotupdate-058` · 纯前端无重启热更新 · 修复单独阅览弹窗 Mermaid SVG 0×0 坍缩白屏与 ID 冲突）
- **归属正交专题**：`TOPIC-02`（`src/components/MarkdownMediaViewer.tsx`）。
- **根因**：Mermaid 渲染的 `<svg>` 自带 `width="100%"` 且缺少显式像素高，在弹窗 flex + `[&_svg]:w-auto [&_svg]:h-auto` 容器下坍缩为 `0×0`（浅色主题画布下直接呈现白屏），同时直接复制 `svgEl.outerHTML` 与背后文档中的 `<svg id>` / `<style>` / `<marker>` 产生全局 DOM ID 冲突。
- **修复**：新增 `prepareViewerSvg` 解析 `viewBox` 写入显式像素宽高并在 `fit`/`manual` 模式下按 `aspectRatio` 与视口上限渲染，同时重写全部 SVG `id` 与 `#id`/`url(#...)` 引用消除全局冲突，并补齐图片加载失败兜底提示；0 服务端改动，`v0.1.181-hotupdate-058` 干净基线全量构建与打包自检全绿。

### PATCH-059（2026-12-07 · 随 `v0.1.181-hotupdate-060` 合并打包激活 · 前端卡顿实证根治与零宽订阅/房间虚拟化/GPU 减负）
- **归属正交专题**：`TOPIC-01`、`TOPIC-02`、`TOPIC-03`、`TOPIC-04`（共 42 个前端/测试/脚本文件，`0` 处服务端与 Electron 改动；正交专题与 `TOPIC-05..12` 保持零文件交集）。
- **实证根因与核心修复（枢接 Slice A + 绘境 Slice B，合契独立门禁 `PASS`）**：
  1. **根部与常驻 26 模块全量去 `useStore()` 广播（Slice A）**：重构 `use-read-shown-chat.ts`、`use-usage-snapshot.ts`、`app-load.ts`、`TaskPicker.tsx`（关闭态零跨 Bot 扫描）及 22 个侧栏/提示/预览/引导外围模块至窄 `useStoreSelector`/`useStoreDispatch`/`useStoreRef`；`store.tsx` 新增 `shareUnchangedTasks`/`samePlainValue` 结构共享与 `withTaskWrites` 无写短路、收窄 `syncScope`；`scripts/check-store-usage.mjs` 扩充 `CORE_ZERO_FILES` 至 29 项并新增 `App.tsx`/`Sidebar.tsx` 静态本地导入闭包传递零泄漏门禁（上限收紧至 `210/153`）。
  2. **房间视口虚拟化、IDE 观察者去重与 GPU 减负（Slice B）**：`GroupView.tsx` 接入 `useVirtualTranscript`（保活未读分割线与定位消息）并收窄 `RoomToolChip` 为单 Bot 订阅；`WorkspaceExplorer.tsx` 引入轻量 `countMarkdownMedia` + `120ms` 防抖消除长公式文档 `MutationObserver` 序列化风暴；`ChatMarkdown.tsx` 扩充 `LATEX_AUDIT_CACHE_MAX` 至 `24`；`ComputerFilesPane.tsx` 收敛尾部有界扫描（240 条）与 `effectiveTaskCwd` 比较；`ComputerPanel.tsx` 4 处轮询补齐 `document.hidden` 守卫；`src/styles.css` 移除 Aurora 滚动区气泡 `backdrop-filter` 并为 IDE Markdown 预览子块增加 `content-visibility: auto`；`ChatView`/`GroupView`/`TurnPresence` 接入失焦停帧与双头像动画去重。
  3. **附带基础设施修复**：补齐 `openmausbot-patches/scripts/auto-update-watcher.py` 中 `execute_decision(..., patches_root: Path = PATCHES_ROOT)` 参数消除 `NameError`；固化 `build-local-update.sh` 环境变量净化与 `60s` 测试超时。
- **验证与上线状态**：
  - 隔离仓 `perf-059-src` 提交 `d035ec6`（Tree SHA `9a8713df`）：`oxlint --deny-warnings`、`pnpm typecheck`、`i18n:check`、`check-store-usage.mjs` 与 29 套核心前端测试（376 项）全绿，合契独立复验 `PASS`；
  - 修改前备份留存于 `patch-059-backup-058/`；架构与实证文档见 [patch-059-frontend-perf.md](file:///Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/b4e16215-57b3-46a2-b750-661ee6b24f56/patch-059-frontend-perf.md)；
  - 因 `v0.1.181-hotupdate-059` 构建期间并发并入 `TOPIC-12`（`PATCH-060`），`PATCH-059` 已随 `v0.1.181-hotupdate-060` 一次性完成纯净基线全量构建、激活并同步至远端仓（中断残留空目录 `updates/v0.1.181-hotupdate-059` 已清理）。

### PATCH-061（2026-12-07 · `v0.1.181-hotupdate-061` · 全栈架构系统性重构 Wave 1：合成止血、状态核分片、超大视图拆解、SSE 实体增量、存储异步化与冷启动并行化）
- **归属正交专题**：`TOPIC-01`（T1 合成与动画止血）、`TOPIC-02`（T2 `WorkspaceExplorer` + T3 `ComputerPanel` 模块化拆解）、`TOPIC-03`（T5 侧栏 8 子组件清零）、`TOPIC-04`（T4 状态核按频道/实体键分片 + `mascotMotion` 外置 + T5 14 类内联卡片清零 + T6 SSE 增量帧与 `/api/bootstrap`）、`TOPIC-05`（T7 持久化批量合并与 SQLite 只读 Worker）、`TOPIC-06`（T8 `desktop-server-entry.mjs` 并行异步验签）、`TOPIC-11`（T8 Electron 并行启动 + 异步 `codesign` + T6 广播接线）。12 份正交专题共 394 个文件严格零交集，纯净 `4556df2` 重放树哈希 `1aaa4732ad7f5b5c3a7df75c3f96aff88d8f212a` 逐字节一致。
- **8 路并行研发与合契双批独立门禁（全绿 PASS）**：
  1. **T1（绘境 · 合成与动画止血）**：默认移除 `.glass-bar::before` 与 Aurora 残留面板/输入框 `backdrop-filter`（保留 `[data-glass-blur="on"]` 开关）及 `background-attachment: fixed`，清理 `halloween-bat` 非合成 Paint 动画；`mascot-clock.ts` 新增滚动与失焦停帧，非选中头像降频至 10–12fps。
  2. **T2（绘境 · `WorkspaceExplorer` 拆解）**：3,260 行拆至 1,473 行 + `src/components/workspace-explorer/` 下 7 个 `React.memo` 隔离模块，消除 `filter`/`cursorPos`/`draggingSplit` 跨面板重渲染瀑布。
  3. **T3（绘境 + 拓维 · `ComputerPanel` 拆解与除误订阅）**：1,844 行拆至 `src/components/computer-panel/` 下 13 个子模块，解除顶层对 `routines`/`routineRuns` 误订阅并补齐隔离单测。
  4. **T4（枢接 · 状态核分片与 `mascotMotion` 外置）**：新增 `src/state/mascot-motion.ts` 彻底移出主 Store；`app-store.ts` 升级按领域频道与实体键分片通知（实测 90 次无关 dispatch 期间目标 selector 调用增量 = `0`）；分屏双实例 `HeaderThreadTabs` 共享投影扫描。
  5. **T5（枢接 · 22 组件清零 `useStore()`）**：Sidebar 8 个常驻子组件 + 14 类消息/输入区内联卡片彻底清零 32 处 `useStore()`，`check-store-usage.mjs` 生产上限锁定收紧至 `178/131`（54 个核心入口 `0` 泄漏）。
  6. **T6（Koda · SSE 实体增量帧与轻量 `/api/bootstrap`）**：新增 `entity-patch-frames.ts`（`bot.status`/`task.meta`/房间 `tasksPartial`、`summarizeBot` 体积缩减 >90%）、`GET /api/bootstrap` & `GET /api/bots?summary=1`、收拢 `server/index.ts` 旁路全量广播并修复 `ReplayBuffer` 3 倍计费。
  7. **T7（Koda · 持久化异步合并与 SQLite 只读 Worker）**：放开 `groups.json` `"later"` 合并窗口与浅层快照替代全量 `structuredClone`；移除 `writeFollowups()` 动态 `PRAGMA synchronous = FULL` 锁表抖动，新增 `message-read-worker.ts` 异步只读查询通道。
  8. **T8（Koda · Electron 冷启动并行化与异步验签）**：`desktop-server-entry.mjs` 35+ 脚本 `Promise.all` 并发异步 Fail-Closed 验签；`updater.mjs` 移除同步 `execFileSync("codesign")` 改为异步缓存并保留 `PATCH-044` 守卫；`main.mjs` 并发化缓存清理、凭据加固与云/组织入口恢复。
- **备份与文档**：修改前 `060` 补丁集完整备份留存于 `patch-061-backup-060/`；系统性调查与重构方案见 [openmausbot-systematic-refactor-plan.md](file:///Users/wangyiliang/.openmausbot/task-workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/b4e16215-57b3-46a2-b750-661ee6b24f56/openmausbot-systematic-refactor-plan.md)。

### PATCH-062（2026-12-08 · `v0.1.181-hotupdate-062` · Wave 2：长上下文压缩边界屏障、服务端按需瘦身、活跃线程高水位裁剪、商空间增量缓存与视口防移位修复）
- **归属正交专题**：`TOPIC-01`（`src/styles.css` 根视口 `overflow: clip` 防移位）、`TOPIC-03`（`src/App.tsx` 外层 `overflow-hidden` 与根滚动归零守卫）、`TOPIC-04`（W2-A..D 长上下文服务端瘦身、压缩屏障、高水位裁剪、商空间增量缓存与有界交接/导出）。12 份正交专题共 404 个文件严格零交集，纯净 `4556df2` 重放树哈希 `d5e3e444ead0bd05db80b499d949bcda6958aef7` 逐字节一致。
- **4 路并行改造 + 视口修复 + 合契独立门禁（PASS）**：
  1. **W2-A（Koda · 服务端消息页瘦身与 `/tool` 完整详情）**：`server/host/message-pages.ts` 收紧 `TOOL_OUTPUT_PREVIEW = 600`、新增 `TOOL_INPUT_PREVIEW = 512` 与 `TOOL_COMM_OUTPUT_PREVIEW = 2_000` 并标记 `clipped: true`，保留 `relay` 完整语义，消除 `limit=undefined` 无界裸吐；`server/routes/threads.ts` 的 `GET /api/threads/:threadId/messages/:messageId/tool` 返回 `{ output, input }` 保持向后兼容。实机 `messages.db` Top 4 超长线程最新 200 行单页负载较旧版压降 **21.7%–43.2%**（较原始压降 **42.3%–67.6%**）。
  2. **W2-B（枢接 · 压缩屏障、打开态高水位裁剪与商空间尾部增量缓存）**：`src/hooks/use-transcript-viewport.ts` 触达 `isCompaction` 停止自动 `loadOlderMessages` 并提供 `loadBeforeCompaction()`（切线程自动重置）；`src/state/message-history.ts` 新增 `SHOWN_THREAD_MAX_ROWS = 600` 底部滞回裁剪至 400（保护 `activeLeafId`/`pinnedMessageId` 与视口零跳动）；`src/lib/transcript-quotient.ts` 引入首消息引用 `WeakMap` 尾部增量缓存（与全量等价）。
  3. **W2-C（绘境 · 按需工具详情与压缩前显式按钮）**：`src/components/ToolActivity.tsx` 仅在展开 `clipped` 步骤时请求完整 `{ output, input }`；`ChatView.tsx` 与 `GroupView.tsx` 在 `stoppedAtCompaction` 时渲染 `data-testid="load-before-compaction"` 按钮。
  4. **W2-D（绘境 · 淘汰无界 `loadFullThread()`）**：`src/components/HandoffExchange.tsx` 改为尾部有界加载（120）+ 按需前置翻页；`src/lib/conversation-transcript.ts` 导出上限 5 页（1000 条）并在顶部标注截断提示。
  5. **前端整页上移修复（拓维）**：`src/styles.css` 锁定 `html, body, #root` 为 `overflow: hidden; overflow: clip; overscroll-behavior: none;`，`src/App.tsx` 外层容器锁定 `overflow-hidden` 并绑定根视口 `scroll` 归零守卫，杜绝 `scrollIntoView()`/`focus()` 引发整页上移与底部空白。
- **备份**：修改前 `061` 补丁集完整备份留存于 `patch-062-backup-061/`。

---

### PATCH-063（2026-12-09 · `v0.1.181-hotupdate-063` · 双端正交补丁集全量合流：主窗口卡片 `overflow-clip` 四层防裁切 + 宿主技能默认全关白名单 / `section-templates.json` 动态模板 / 自动提炼强制 `staged.json` 与零专名纯净门禁）
- **归属正交专题**：在远端 `v0.1.181-hotupdate-062`（`TOPIC-01`..`TOPIC-12` 共 404 文件，树哈希 `d5e3e444ead0bd05db80b499d949bcda6958aef7`）基础上，无损三方合入本机分支自 `PATCH-056` 以来的全部 3 项提交（原本地分支提交 `93f3702`、`91afedb`、`441e2e0`），增量落入 `TOPIC-03`（83 文件，`SHA-256 = 0e469ccdab1e1f01...`）、`TOPIC-07`（54 文件，`SHA-256 = 410f829f0632c05d...`）、`TOPIC-10`（10 文件，`SHA-256 = 8d11a0ba71b986f8...`）与 `TOPIC-11`（13 文件，`SHA-256 = 099b178d43865691...`），其余 8 份专题补丁（`TOPIC-01`、`02`、`04`、`05`、`06`、`08`、`09`、`12`）与远端 `062` 保持逐字节一致。12 份正交专题补丁总计 **420 个文件严格两两零交集**，纯净基线 `4556df2` 重放树哈希与合并提交 `6489ba5`（Tree SHA `971ca7b8f7b61f3018d759d700a92dffa2ccec2d`）逐字节一致。
- **合入的三大核心能力与双端融合细节**：
  1. **主窗口四栏防上移裁切四层闭环（`TOPIC-03`，与远端 `PATCH-062` 根视口守卫融合）**：
     - 保留远端 `PATCH-062` 在 `src/styles.css`（`html, body, #root` `overflow: clip`）与 `src/App.tsx` 的 `resetRootScroll` 根视口归零守卫，同时将 `src/App.tsx` 中 `[data-look="app"]`、`[data-window-card]` 及内外两层弹性行由仍具编程滚动能力的 `overflow-hidden` 升级为 `overflow-clip`，从 CSS 引擎层彻底锁死 `[data-window-card].scrollTop = 0` 且完整保留 `12px` 三圆角裁剪。
     - 为 `GlassScrollFrame.tsx`（`fade=true`）、`SidebarSectionHeader.tsx`、`Sidebar.tsx`（`BotThreadList`）、`inbox/InboxPanel.tsx` 与 `room-feed/RoomFeedView.tsx` 补齐内层 `relative` / `overflow-clip` 包含块，防止折叠分组或列表内 `.sr-only`（`position: absolute; top: auto`）穿透底栏撑高祖先 `scrollHeight`。
     - 将 `HeaderThreadTabs.tsx`（仅更新横向 `scrollLeft`，无损融合 `PATCH-061` T4 共享标签投影）、`lib/focus-message.ts`（仅滚动外围 `.glass-scroller`）与 `SidebarThreadRow.tsx`（经 `scrollParent` 局部揭示）收敛为容器内局部滚动，并附 `App.window-card-clip.test.ts` 回归套件。
  2. **新建/无状态 Bot 导入技能默认全关白名单与 `skill-state/section-templates.json` 动态数据驱动（`TOPIC-07`）**：
     - `server/imported-skills.ts` 扩展可选 `allow?: string[]`：存量 `imported-skills.json`（无 `allow` 字段）100% 保持原语义；新建或无状态 Bot 默认退化为 `{ off: [], on: {}, listed: [], allow: [] }`（Fail-Closed 默认 0 项，同步封堵引擎原生目录直读旁路）。
     - 运行时通过 `readFileNoFollow`（禁符号链接、上限 `256 KB`）+ Zod Schema + `Object.hasOwn` 按需读取 `DATA_DIR/skill-state/section-templates.json` 动态解析部门与岗位初始白名单，覆盖 `routes/bots-create.ts`、`new-bot-defaults.ts`、`team-setup-requests.ts` 与 `host/skills-library.ts`，宿主源码零团队/部门/岗位字面量硬编码。
  3. **自动技能提炼前置静态门禁、强制 `staged.json` 待审与记忆 L0 门禁通用化（`TOPIC-07` + `TOPIC-10` + `TOPIC-11`）**：
     - `shared/skill-md.ts`、`server/skills.ts`、`server/skill-review.ts` 新增 `validateAutoLearnedSkillFiles`（`SKILL.md <= 2,560B` UTF-8 字节上限 + `SKILL.md` 及 `references/*.md` 禁 `/Users/<username>/` 硬编码绝对路径）；`server/index.ts`（`TOPIC-11`，与 `PATCH-061` T6 实体增量广播无损合流）切断 `createSkillReview.apply` 后台静默直写分支，强制所有 `learn:automatic review` 产出一律写入 `staged.json` 待审队列。
     - `server/memory-promotion.ts`（`TOPIC-10`）移除 `LOCAL_ROLE_OR_PROJECT_RE` / `GLOBAL_L0_SIGNAL_RE` 中具体专名硬编码，收敛为纯通用单角色/单仓库结构信号加 `deriveScopeFromDomain` 动态支撑域拦截。
  4. **构建流水线跨机兼容合并**：`scripts/build-local-update.sh` 融合远端环境变量净化、`--testTimeout=60000`、失败包自动清理与本机 `~/.local/node-v24/bin` 自动挂载及新增单测注册。
- **净室门禁与构建指纹**：`v0.1.181-hotupdate-063`（`builtAt = 2026-12-09T10:19:27.083Z`，`uiIndexSha256 = f638455357bcee0a549c315ff3d13c69633ff0da546969571453b32af3f4e13c`，`serverEntrySha256 = ba6c7b085257fb925ddeefd39ccf95016c51bf5cf9da1edf4c12f9aacca1b85e`，35 份服务端脚本 SHA-256 全量封存；`check-store-usage.mjs` 178/178 且 54 核心入口 0 泄漏，`oxlint` 392 文件 0 警，`typecheck` 0 错，`i18n:check` 16 语言，打包冒烟 9/9 通过）。
