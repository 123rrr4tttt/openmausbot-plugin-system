# 0002 · 右侧栏文件夹目录浏览与文件打开（基础 IDE 能力）调研与设计方案

- **补丁编号**：`0002-right-sidebar-workspace-explorer`
- **基准版本**：OpenMausBot `v0.1.181`（commit `4556df2`）
- **需求来源**：用户（王亦梁）首个拓展需求——「让现在的右侧栏能够选择显示文件夹目录并且能够打开一定的文件，也就是一个基本的 IDE 功能，可参考 Codex Desktop 现在的做法」
- **状态**：设计与 MVP 原型实现阶段（独立分支验证，未覆盖 `/Applications/OpenMausBot.app`）

---

## 1. OpenMausBot 现有右侧栏与文件架构调研

### 1.1 右侧栏容器（`ComputerPanel`）
- **位置**：`src/components/ComputerPanel.tsx`（由 `src/App.tsx` 在主聊天区 `<main>` 右侧渲染）
- **拖拽宽度调节**：`src/components/computer-panel-resize.ts`
  - 默认宽度 `400px`，最小 `360px`，最大可展开至占满主窗口除去聊天区最小宽度 `360px` 外的全部空间，持久化于 `localStorage("omb-computer-panel-width")`。
- **标签体系**：`src/components/computer-panel-tabs.ts` 与 `src/lib/computer-panel-view.ts`
  - 已存在 `files` 标签（图标 `FolderOpen`，文案键 `computer.tab.files`），但当前仅在 **Simple 模式**（`advanced === false`）可见：
    - Simple：`["computer", ...android, "browser", "data", "files"]`
    - Advanced：`["computer", "routines", ...android, "browser", "data"]`（**缺失 `files` 标签**）
- **侧栏互斥规则**：`FilePreviewPanel` 在聊天中点击附件时独占右侧槽位，与 `ComputerPanel` 互斥；而直接在 `ComputerPanel` 的 `files` 标签中内置目录树 + 文件查看/编辑器，可与 Screen / Browser / Data 同级无缝切换，同时保留右侧拖拽伸缩能力。

### 1.2 现有 `ComputerFilesPane` 能力现状
- **位置**：`src/components/ComputerFilesPane.tsx`
- 目前仅提供两张静态卡片：
  1. **工作文件夹卡片**：只展示当前对话/机器人的 `cwd` 路径，以及跳转至机器人设置页修改 `cwd` 的按钮；无法直接浏览目录结构，也不能临时切换浏览其他本地文件夹。
  2. **在此聊天中更改（Changed in this chat）**：从对话消息的 `digest.files` 提取最近 20 个变更文件路径。若某文件未在机器人回复中被显式链接或附加，仅标为「未共享（Not shared）」，无法打开查看。

### 1.3 可复用的既有基础设施
- **Electron 原生能力**（`electron/preload.cjs` & `electron/main.mjs`）：
  - `window.ogb.pickFolder(current)` → `ipcMain.handle("desktop:pick-folder")`（已实现原生目录选择器，支持 `openDirectory` / `createDirectory`）
  - `window.ogb.openFolder(folderPath)` → `ipcMain.handle("desktop:open-folder")`（在 Finder 中打开目录）
  - `window.ogb.revealInFolder(filePath)` → `ipcMain.handle("desktop:reveal-file")`（在 Finder 中定位文件）
- **前端渲染与高亮组件**：
  - `src/components/CodeBlock.tsx`：基于 `shiki/core` + 按需语言加载，支持 40+ 编程语言的明暗双主题高亮（自带 100KB 高亮安全阈值防止主线程卡顿）。
  - `src/components/ChatMarkdown.tsx`：完整 Markdown + GFM + KaTeX + Mermaid 渲染。
  - `src/lib/code-block.ts`：语言映射与行数统计。
- **后端路由与安全架构**：
  - `server/routes/README.md` 规范：新 HTTP 路由必须以独立模块 `server/routes/<name>.ts` 导出 `createXRoutes(deps): RouteHandler` 并在 `server/index.ts` 通过 `ROUTES.push(...)` 注册（禁止向 `server/index.ts` 增加 `if` 分支，遵循 `index-route-ratchet.test.ts`）。
  - `server/request-auth.ts`：`ownerOrAdmin(auth)` 严格区分本机桌面 owner / 管理员会话 vs `service`-trust loopback（bot shell）与团队普通成员/访客。
  - `server/secret-folder.ts`：`inSecretFolder()` 禁止暴露 `.openmausbot-secrets`。
  - `server/atomic.ts`：`writeFileAtomic()` 保证写盘原子性。

---

## 2. Codex Desktop 对照分析与布局优化

| 维度 | Codex Desktop 做法 | 社区高频痛点 | OpenMausBot 右侧栏适配方案 |
| --- | --- | --- | --- |
| 整体布局 | 左（项目/线程）+ 中（对话流）+ 右（文件树与审阅面板） | 三栏并排在笔记本屏幕上右侧过窄 | 复用 `ComputerPanel` 可拖拽伸缩能力（360px ~ 占满剩余空间），在 Simple 与 Advanced 模式下统一开放 `Files` 标签 |
| 目录树与预览关系 | 右侧栏同时塞入文件树 + 打开文件预览 | 窄宽度下文件名截断、代码区过窄，用户呼吁「隐藏树/仅树」切换 | **自适应双模式**：宽幅（`>= 580px`）支持「左树（220px）+ 右查看/编辑器」并排分栏；窄幅自动折叠/切换为「目录树」或「打开文件」视图，并提供顶部一键「折叠/展开目录树」按钮 |
| 文件夹选择 | 锚定当前项目/worktree，支持 `Cmd+O` 切换 | 切目录有时与对话执行目录耦合 | 右侧栏支持通过原生选择器（`window.ogb.pickFolder`）或路径输入自由选择浏览根目录（按 `botId` 记忆），默认自动跟随当前对话/机器人 `cwd`，并保留「回到工作目录」与「最近目录」快捷切换，**不误改机器人执行 `cwd`** |
| 文件打开与编辑 | 多标签/已打开文件列表 + 代码/Diff 查看 | 仅窄栏预览不够像轻量 IDE | 支持**多文件标签栏（Tabs）**、未保存圆点提示、代码语法高亮、Markdown 渲染/源码切换、图片直出预览，以及**轻量编辑与 `Cmd/Ctrl+S` 原子保存** |
| 对话变更关联 | 突出展示本轮/当前线程改动过的文件 | 纯目录树难一眼看到 Agent 刚改了啥 | 在目录树底部保留可折叠的「在此聊天中更改（Changed in this chat）」区，兼容现有测试并支持直接点击工作区内文件打开 |

---

## 3. 详细功能范围与分期规划

### 3.1 MVP（本补丁 `0002` 交付范围）
1. **右侧栏入口统一**：
   - `computerPanelTabs` 在 `advanced` 与 `simple` 模式下均展示 `files` 标签（置于末尾，兼顾既有快捷键与键盘导航）。
2. **目录选择与管理**：
   - 显示当前浏览根目录（默认解析顺序：用户在右侧栏自选的该 bot 目录 → 当前线程 `task.cwd` → 机器人 `bot.cwd` → 机器人默认私有工作目录）。
   - 提供「选择文件夹」（桌面端调 `window.ogb.pickFolder`，Web/无桥接环境降级为内联路径输入框）、「刷新」、「回到工作目录」、「在 Finder 打开」以及最近浏览目录快速切换。
3. **懒加载树形目录浏览**：
   - 点击文件夹按需调用后端接口加载子项（目录优先、自然字母排序），支持展开/折叠、当前树内文件名快速过滤、显示/隐藏点文件（`.` 开头，默认隐藏但可一键切换）。
   - 单目录条目数上限（默认 500 项，超出提示已截断），对 `node_modules` / `.git` / `dist` 等噪声目录视觉淡化但允许按需展开。
4. **多标签文件打开与分类预览**：
   - 支持打开多个文件 Tab、切换、关闭（含未保存修改确认提示）。
   - **代码与文本文件**：根据扩展名映射 Shiki 语言，默认提供带行号与一键复制/自动折行的语法高亮只读视图；支持点击「编辑」切入纯文本代码编辑模式，支持 `Cmd/Ctrl+S` 保存、还原修改、脏状态指示。
   - **Markdown 文件（`.md` / `.markdown` / `.mdx`）**：支持「渲染预览 / 源码 / 编辑」三态切换（复用 `ChatMarkdown`）。
   - **图片文件（`.png` / `.jpg` / `.jpeg` / `.gif` / `.webp` / `.bmp` / `.ico` / `.avif`）**：通过受控二进制端点直出预览（显示尺寸/体积元数据；`.svg` 默认按文本源码查看并提供安全 `<img>` 预览，防止内联脚本执行）。
   - **大文件与二进制文件保护**：
     - 文本读取/编辑上限：`1 MB`（`1_048_576` 字节），超过时返回结构化 `too_large` 状态与文件大小，拒绝整文件读入内存导致 UI 卡死；
     - 图片预览上限：`10 MB`（`10_485_760` 字节）；
     - 二进制检测：读取前 8 KB 样本检测 NUL 字节（`0x00`）或高比例不可打印控制字符，识别为二进制后返回 `binary` 状态并提示使用系统应用打开（Finder 定位）。
5. **保留既有能力**：
   - 保留原有「在此聊天中更改」区块（兼容 `ComputerFilesPane.test.ts` 的全部断言，包括未共享文件提示与共享附件下载/CSV 预览）。

### 3.2 后续二期增强规划（Phase 2，后续独立补丁迭代）
- 集成 CodeMirror 6 多语言编辑体验（行号、语法着色编辑、搜索替换 `Cmd+F`）。
- 文件新建 / 重命名 / 删除与目录监听（`fs.watch` 自动增量刷新）。
- Git 状态角标（M / A / ?）与单文件 Diff 查看（对齐 Codex Desktop 审阅能力）。
- 全局文件名模糊快搜（`Cmd+P` Quick Open）。

---

## 4. 后端 HTTP API 契约与安全边界

新增独立路由模块 `server/routes/workspace-explorer.ts`，核心文件系统逻辑抽离至 `server/workspace-explorer.ts`（便于单测覆盖），通过 `ROUTES.push(createWorkspaceExplorerRoutes(...))` 挂载于 `server/index.ts`。

### 4.1 端点设计
所有端点前缀为 `/api/workspace-explorer/`，均使用 `POST` 或带明确查询参数的 `GET`（避免敏感路径泄漏在代理日志，且写操作为 `PUT`）：

1. **`GET /api/workspace-explorer/tree`**
   - 参数：`root`（可选，绝对路径；缺省时需传 `botId` + 可选 `threadId` 由服务端解析默认工作区）、`path`（相对 `root` 的子目录路径，默认 `""`）、`showHidden`（`"1"` / `"0"`，默认 `"0"`）
   - 响应：`200 JSON`
     ```json
     {
       "root": "/abs/canonical/root",
       "path": "src/components",
       "entries": [
         { "name": "data", "path": "src/components/data", "kind": "dir", "hidden": false },
         { "name": "App.tsx", "path": "src/components/App.tsx", "kind": "file", "size": 12450, "mtimeMs": 1764137000000, "ext": ".tsx", "hidden": false }
       ],
       "truncated": false
     }
     ```
2. **`GET /api/workspace-explorer/file`**
   - 参数：`root`、`path`（相对 `root` 的文件路径）
   - 响应：`200 JSON`
     - 文本文件：`{ "kind": "text", "root": "...", "path": "...", "name": "...", "size": 1234, "mtimeMs": 1764137000000, "ext": ".ts", "content": "...", "editable": true }`
     - 图片文件：`{ "kind": "image", "root": "...", "path": "...", "name": "...", "size": 45678, "mtimeMs": ..., "mime": "image/png", "rawUrl": "/api/workspace-explorer/raw?root=...&path=..." }`
     - 二进制文件：`{ "kind": "binary", "root": "...", "path": "...", "name": "...", "size": 98765, "mtimeMs": ..., "mime": "application/octet-stream" }`
     - 超大文件：`{ "kind": "too_large", "root": "...", "path": "...", "name": "...", "size": 5242880, "limitBytes": 1048576, "mtimeMs": ... }`
3. **`GET /api/workspace-explorer/raw`**
   - 参数：`root`、`path`（仅允许白名单安全图片 MIME 类型，限制 `<= 10 MB`，附加 `X-Content-Type-Options: nosniff`、`Content-Security-Policy: default-src 'none'; sandbox`、`Cache-Control: no-store`）
4. **`PUT /api/workspace-explorer/file`**
   - 请求体：`{ "root": string, "path": string, "content": string, "expectedMtimeMs"?: number }`
   - 校验文本 UTF-8 字节长度 `<= 1 MB`、目标必须是已存在的常规文件（非目录、非 symlink 逃逸）、若提供 `expectedMtimeMs` 且磁盘文件已被外部修改（误差 `> 1ms`）则返回 `409 Conflict` 防止覆盖外部改动。
   - 使用 `writeFileAtomic` 原地原子写盘，返回 `{ "ok": true, "size": number, "mtimeMs": number }`。

### 4.2 安全边界清单（纵深防御）
1. **调用方鉴权**：
   - 强制 `ownerOrAdmin(ctx.auth)`：拒绝 `service`-trust loopback（防止 bot shell 借此接口越权读写任意文件）、拒绝非管理员会话与访客。
   - 托管多租户环境（`hostedWorkspace` / `cloudHome`）默认禁用任意目录浏览（返回 `403`），避免租户越界；仅在本地桌面/个人自托管模式下启用。
   - 在 `server/request-auth.ts` 的 `mutatingPublicRoute` 中纳入 `GET /api/workspace-explorer/`，确保桌面端私有 loopback 能力令牌（`loopbackMutationToken`）保护所有读取请求，防止本机其他浏览器页面跨站读取用户本地文件。
2. **目录与路径隔离**：
   - 根目录校验：拒绝文件系统根 `/`（及 Windows 盘符根 `C:\`）、`/etc`、`/private/etc`、`~/.ssh`、`~/.gnupg`、`~/.aws` 及 OpenMausBot 数据目录敏感配置（`config.json`、`vault` 等）。
   - 子路径校验：拒绝空字节 `\0`、绝对路径、路径穿越段 `..`；每次操作均使用 `realpath()` 验证最终真实路径满足 `containedBy(canonicalRoot, canonicalTarget)`（彻底阻断 symlink 逃逸）。
   - 敏感目录拦截：复用 `inSecretFolder()`，无论列出、读取还是写入均拒绝 `.openmausbot-secrets`。
3. **TOCTOU 与写盘保护**：
   - 读取打开使用 `O_RDONLY | O_NOFOLLOW | O_NONBLOCK`，打开后 `fstat()` 验证 `isFile()` 并二次比对 `realpath()` 与 `dev/ino`。
   - 写入前校验 `lstat()` 非符号链接、`realpath()` 仍在 `canonicalRoot` 内、乐观锁 `expectedMtimeMs` 校验，采用 `writeFileAtomic` 写盘。

---

## 5. 修改文件清单与补丁纳管方式

### 后端
- `server/workspace-explorer.ts`（新增）：路径安全校验、根目录解析、目录树列举、文本/图片/二进制分类读取、乐观锁原子保存。
- `server/workspace-explorer.test.ts`（新增）：覆盖路径穿越、symlink 逃逸、`.openmausbot-secrets` 拒绝、敏感目录拒绝、二进制检测、大文件保护、乐观锁冲突与正常读写。
- `server/routes/workspace-explorer.ts`（新增）：HTTP 路由适配层（`createWorkspaceExplorerRoutes`）。
- `server/routes/workspace-explorer.test.ts`（新增）：鉴权（拒绝 `service`-trust loopback、拒绝非 admin、拒绝 hosted 模式）、HTTP 状态码与响应头测试。
- `server/request-auth.ts`（微调 2 行）：将 `/api/workspace-explorer/` 纳入 `mutatingPublicRoute` 保护，防止无桌面能力令牌的本地页面读取。
- `server/index.ts`（微调 2 行）：引入并 `ROUTES.push(createWorkspaceExplorerRoutes(...))`。

### 前端
- `src/lib/computer-panel-view.ts`（微调）：`advanced` 模式 tab 列表补充 `"files"`。
- `src/lib/computer-panel-view.test.ts` & `src/components/ComputerPanel.tabs.test.ts`（同步更新断言）。
- `src/lib/workspace-explorer.ts`（新增）：前端 API 客户端、扩展名→Shiki 语言映射、最近浏览目录与 per-bot 根目录本地存储工具。
- `src/components/WorkspaceExplorer.tsx`（新增）：右侧栏 IDE 工作区主组件（目录选择器 + 面包屑 + 树形懒加载列表 + 过滤与点文件开关 + 多文件标签栏 + 代码高亮/Markdown/图片预览 + 内置轻量文本编辑器与 `Cmd/Ctrl+S` 保存 + 窄/宽自适应分栏切换）。
- `src/components/ComputerFilesPane.tsx`（增强）：集成 `WorkspaceExplorer` 为主视图，并将原有「在此聊天中更改」保留为可折叠/并存区，确保 100% 向后兼容既有测试。
- `src/components/WorkspaceExplorer.test.ts`（新增）：组件渲染、目录展开、打开文本/Markdown/图片/二进制/大文件、编辑与保存交互测试。
- `src/locales/en.json` & `src/locales/zh.json`（及按需补齐文案键或保持 fallback 安全）。

### 补丁纳管
- 全部改动在独立分支 `feat/right-sidebar-workspace-explorer` 上完成验证后，导出为独立补丁文件：
  `openmausbot-patches/patches/0002-right-sidebar-workspace-explorer.patch`
- 同步登记至 `openmausbot-patches/manifest.json`（状态：`ready`，标记未安装至 `/Applications/OpenMausBot.app`，待用户审阅确认后再与 `0001` 一并打包安装）与 `openmausbot-patches/CHANGELOG.md`。
