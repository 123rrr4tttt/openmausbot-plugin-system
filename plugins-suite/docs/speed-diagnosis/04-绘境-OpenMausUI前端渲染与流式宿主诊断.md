# 04 · OpenMausUI 前端渲染、流式帧同步与宿主集成诊断（Lane 4 · 绘境）

- **排查专员**：绘境（OpenMausUI 前端工程与宿主集成专员 · 后勤）
- **排查时间**：2026-11-29 19:16–19:26（Asia/Shanghai，UTC+08:00）
- **排查范围**：本机线上真实运行的 `/Applications/OpenMausBot.app`（`v0.1.181-patchset-001-032` 宿主 `app.asar` + 当前激活热更新前端包 `~/.openmausbot/local-updates/bundles/v0.1.181-hotupdate-037/ui`）、对照源码树 `openmausbot-src/{src,electron}/` 及 `~/.openmausbot/{launch-timings.json,messages.db,events/}` 只读遥测
- **红线遵守声明**：全程 **100% 只读实证**；`messages.db` 均以 `file:...?mode=ro` 只读 URI 访问；零修改 `/Applications/OpenMausBot.app`、`openmausbot-src/` 或 `~/.openmausbot/` 下任何业务文件；零重启或干扰任何在途进程；零摘录 `config.json` 任何密钥或凭据。

---

## 一、执行摘要与核心发现分级总表

### 1.1 一句话前端与宿主诊断结论

OpenMausUI 前端并非造成单轮 `4.7–17.5` 分钟客观挂钟耗时的决定性根源（单轮挂钟由模型推理 `82.39%` 与工具往返 `17.60%` 主导），**但前端与桌面宿主层存在四项已被实测锁定的「多窗口全量状态复制 × 流式无 rAF 聚帧与中文空格截断假死 × 房间/壳层顶层 `useStore()` 级联重绘 × 常驻高频 SVG/毛玻璃合成与首屏重水合」交互与资源放大器**：
- 在**系统资源面**，5 个并发工作区窗口 `Renderer(w-1..w-5)` + `GPU` 进程累计消耗 **`152.2` CPU 分钟（系同周期 Node 后端进程 `10.4` CPU 分钟的 `14.6×`）**、驻留物理内存 **`3.61 GiB` RSS**（宿主全族 `4.43 GiB`），前台活跃窗口 `w-3` 实时持续占用 **`35.1%–50.3%` CPU**（叠加 GPU `17.7%` 达半核以上），直接将 24 GB M4 整机可用物理内存压至 `467 MB` 并加剧 `10.20 GB` 内存压缩；
- 在**主观速度体感面**，`liveReplyText()` 按英文空格 `" "` 扣留末尾未完词的设计，导致无空格的中文长句在流式生成期间被整段扣留（实测 `16,161` 段无空格连续中文 `P50 = 48` 字、`P90 = 152` 字、`P99 = 338` 字），把本应平滑吐字的流式反馈异化为**「界面假死数秒 → 整段百字突兀蹦出」**的严重卡顿体感；
- 与此同时，此前怀疑的 **Shiki 代码高亮、Mermaid 重排、内嵌应用 `AppFrame`、`PlacesRail` 与 `WorkspaceExplorer` 后台轮询** 经实测均已精准排雷（属 `【体感错觉/次要因素】`）。

### 1.2 核心发现与排雷分级总表（F1–F8）

| 编号 | 前端与宿主排查项 | 真实代码与线上产物定位 | 核心实测定量证据（样本量与分位数） | 证据等级 |
| :-: | :--- | :--- | :--- | :---: |
| **F1** | **5 个并发工作区窗口（`w-1..w-5`）全量状态复制 + 常驻 SVG `rAF`/毛玻璃合成吃掉 `3.61 GiB` 与 `14.6×` 后端 CPU** | `app.asar` `electron/main.mjs:1989-2022`；`mascot-clock.ts:58-85`；`CursorAvatar.tsx:137-212`；`TurnPresence.tsx:47-55`；`GlassScrollFrame.tsx:95` | 实机同时存活 **5 个 `Renderer(w-1..w-5)`**（各载入 `2.75 MB` 主包 + 独立 SSE `/api/events` + 全套 `AppState`），RSS 达 **`3,550.2 MiB`**（`w-2` `1,063 MiB`、`w-4` `871 MiB`、`w-3` `738 MiB`）+ `GPU` `144.2 MiB`；累计 CPU 达 **`152.2 min`**（Node 后端仅 `10.4 min`），前台 `w-3` 实时 **`35.1%–50.3%` CPU** | **`【实测已证实】`** |
| **F2** | **流式 `liveReplyText` 按英文空格扣留末尾词引发中文“假死—蹦段” + 流式双通道缺失 `rAF` 聚帧** | `src/state/live-reply.ts:54-63, 83-106, 182-186`；`turn-status.ts:45-84`；`live-events.ts:144-154` | `messages.db` 实测无空格/换行连续段（`>=30` 字）达 **`16,161` 段**，长度 **`P50 = 48`、`P90 = 152`、`P99 = 338`、`Max = 1,368` 字**；近期 439 轮 `28,678` 个 `assistant_text` delta 帧中 **`27.0%`（`7,735` 帧）不含空格或换行**（触发同步重读但文字零推进），且每帧无 `rAF` 同步重跑全串 `redactSecretsInText` 与 `splitMarkdownBlocks` | **`【实测已证实】`** |
| **F3** | **`GroupView` 未 `memo` 且与 `App` 壳层裸调 `useStore()`（全仓 71 处），致跨 Bot 事件触发房间全树级联重绘** | `src/App.tsx:108`；`src/components/GroupView.tsx:325-326`；`LiveCallBar.tsx:87`；`store.tsx:2028-2033, 3250` | 33 位 Bot / 6 房间并发下，任一后台 Bot 的 `botPatched`、`messageAdded` 或 `session.model-variants`（439 轮共 `1,738` 次）均更新 `StoreContext`，击穿选择器隔离并强制 `Shell` 与当前打开的 `GroupView` 同步重渲染 | **`【实测已证实】`** |
| **F4** | **`messages.db` 中 `91.23%` 为工具 `activity` 行，淹没分页配额并触发长会话多重 $O(N)$ 全数组扫描** | `ChatView.tsx:594, 613, 756-760`；`GroupView.tsx:148-183`；`message-history.ts:8, 63-92`；`store.tsx:1867` | 全库 `37,585` 行中 **`activity` 占 `34,289` 行（`91.23%`） / `54.32 MiB`（`91.48%`）**，`text` 仅 `2,376` 行（`6.32%`）；大线程达 `5,943` 行（`365a1f97`）与 `3,559` 行（房间 `938d1907`），`35.0%` 线程超 120 行窗口；每步工具帧在活跃线程触发 5–6 重 $O(N)$ 派生与 `PeerMessagesContext` 引用失效 | **`【实测已证实】`**（单帧毫秒耗时属 **`【高度疑似待压测】`**） |
| **F5** | **首屏/断连重水合 10 路并发请求与 `3.57 MiB` 初始消息快照拉高主线程长任务尾延迟至 `19.42 s`** | `launch-timings.json`；`chat-snapshot.ts:21-37`；`store.tsx:2853-2974`；`App.tsx:110-113, 296` | 18 次启动 `windowShown` `P50 = 1.40 s`，但在 `33 Bots / 179 Threads` 规模下 `lastLongTaskEnd` 达 **`19.42 s`**（全量 `P90 = 19.41 s`）；单次 `/api/bots?messages=200&tail=20` 仅消息负载即达 **`3.57 MiB`**（5 窗口合计解析近 `18 MiB`） | **`【实测已证实】`** |
| **F6** | **`WorkspaceExplorer`（线上补丁新增）静态打入 `2.75 MB` 主包 + 展开超大目录时逐项串行 `realpath/stat`** | `hotupdate-037/ui/assets/App-Fw4p7D4R.js`（`2,748.9 KiB`）；`server/index.js:34416+`（`listExplorerDirectory`） | 实测前端**无 `setInterval` 轮询**，文档诊断已走 `requestIdleCallback(2500ms)`（未打开时零 I/O）；但组件未进 `lazy-screens.tsx` 致 5 窗口重复解析 `2.75 MB` 主包，且服务端单层目录逐文件串行 `await realpath + stat` | **未打开：`【体感错觉/次要因素】`**；**主包膨胀：`【实测已证实】`**；**大目录展开：`【高度疑似待压测】`** |
| **F7** | **Markdown / Shiki 代码高亮 / Mermaid 图表重排 / KaTeX 公式渲染卡顿假说** | `ChatMarkdown.tsx:40-44, 553, 832-891`；`CodeBlock.tsx:14-27, 163-235`；`transcript-window.ts:1-32` | 已实装 120 行滑窗（首帧 20 行）、流式已完成块缓存、`useNearScreen` 视口懒高亮与 `100k` 字符熔断；全库仅 **`26` 个代码块、`2` 张 Mermaid、`43` 条公式消息**（仅无图长表格流式尾块 `fromMarkdown` 双重解析有微弱开销） | **`【体感错觉/次要因素】`** |
| **F8** | **`PlacesRail`、隔离仓 `ProbeManifoldDrawer`、`PluginsPanel` 与对话内嵌应用宿主 `AppFrame`** | `PlacesRail.tsx:538-717`；`PluginsPanel.tsx:171, 248-253`；`app/AppFrame.tsx:56-132` | `PlacesRail` 走独立 IPC 事件驱动零轮询；函子插件抽屉未上线且 `:17790` 已停机；`PluginsPanel` 仅在 OAuth 授权中短时轮询；全库 `kind="app"` 仅 **`1` 条**、`widget` **`3` 条** | **`【体感错觉/次要因素】`** |

---

## 二、线上前端真实运行基线核查（`hotupdate-037` vs `openmausbot-src`）

### 2.1 线上静态包与热更新链精确对齐（`【实测已证实】`）

核查 `~/.openmausbot/local-updates/{active.json,auto-update-state.json,reload-status.json,current-ui}` 与 `/Applications/OpenMausBot.app/Contents/Resources/`：
1. **桌面宿主壳层**：`/Applications/OpenMausBot.app` 为 `v0.1.181-patchset-001-032`（`app.asar` 构建于 `2026-11-29 03:41 CST`，内含多工作区窗口管理 `electron/main.mjs`）。
2. **当前激活前端静态包**：在本次专题启动期间（`2026-11-29 18:47:14 CST`），`active.json` 与 `current-ui` 软链已自动推进至 **`v0.1.181-hotupdate-037`**（累计重放桌面补丁 `PATCH-001`～`PATCH-037`；其中 `hotupdate-027..037` 服务端入口 SHA-256 恒为 `84b8a53b...`，`PATCH-028`～`PATCH-037` 全部为纯前端 UI 热更新）。
3. **产物规模对比**：应用包内置 `ui/assets/App-ClfyttFD.js` 为 `2,726.4 KiB`，当前激活 `hotupdate-037/ui/assets/App-Fw4p7D4R.js` 增至 **`2,748.9 KiB`**（另含 `elk` `1,442.0 KiB`、`styles` `1,175.2 KiB`、`DataPanel` `1,118.9 KiB` 等共 **300 个静态文件 / `27.15 MiB`**）。隔离演进仓 `openmausbot-plugins/openmausbot-src/src/` 中的函子插件组件（`ProbeManifoldDrawer.tsx`、`PluginContextPill.tsx`）与 `docs/16-T1` 确认**均未进入线上前端包**。

### 2.2 OpenMausBot 宿主与渲染进程族实机采样（`【实测已证实】`）

于 `2026-11-29 19:24 CST`（距 `04:35` 启动运行 `14h 49m`）只读采样宿主全部核心进程：

| 进程角色（窗口标识） | PID | 驻留内存 RSS | 实时 `%CPU` | 累计 CPU 时间 | 存活时长 | 负载归因说明 |
| :--- | :-: | :-: | :-: | :-: | :-: | :--- |
| **`Renderer (w-3)` · 当前活跃主窗** | `91489` | **`737.7–1,140 MiB`** | **`35.1%–50.3%`** | `13m 45.8s` | `03h 14m` | 多忙碌 Bot 常驻 SVG `rAF` 动画 + 毛玻璃合成 + 实时 SSE 流重绘 |
| **`Renderer (w-2)` · 对等工作区窗** | `89510` | **`1,063.2 MiB`** | `0.1%` | **`23m 57.3s`** | `03h 16m` | 独立持有全套 `AppState`、大会话缓存与独立 `/api/events` SSE 流 |
| **`Renderer (w-4)` · 对等工作区窗** | `95463` | **`871.1 MiB`** | `0.1%` | **`15m 22.5s`** | `03h 11m` | 同上，未最小化时同步消费后台帧并维持缓存 |
| **`Renderer (w-1)` · 首开工作区窗** | `8553` | `459.6 MiB` | `0.6%` | **`66m 53.7s`** | `14h 49m` | 自清晨启动常驻至今，累计消耗超 **1.1 小时**主线程 CPU |
| **`Renderer (w-5)` · 新开工作区窗** | `11029` | `418.5 MiB` | `1.6%` | `0m 26.7s` | `00h 26m` | 仅打开 26 分钟即驻留 `418.5 MiB` 基线内存 |
| **`GPU Process` · 图形光栅合成** | `8432` | `144.2 MiB` | **`17.7%`** | **`31m 45.3s`** | `14h 49m` | 承接各窗口 SVG 变形、流光 Shimmer 与 `glass-bar` 模糊合成 |
| **`NodeServer` · 后端 Utility 服务** | `8438` | `382.0 MiB` | `1.8%` | `10m 24.3s` | `14h 49m` | 承载全部 723 轮调度、SQLite 与 5 路 SSE 广播，CPU 仅为前端 **1/14.6** |
| **`Main` + `Network` + `CUA`** | `8429`等 | `460.6 MiB` | `0.4%` | `13m 16.1s` | `14h 49m` | Electron 主进程（`360.8 MiB`）、网络与内嵌 CUA 守护 |
| **宿主进程族合计（不含 ACP）** | **10 进程** | **`4,537.0 MiB` (`4.43 GiB`)** | **`~56%–71%`** | **`175m 51.6s`** | — | **仅 5 个渲染器即占 `3.47 GiB` RSS 与 `120.4 min` CPU** |

---

## 三、流式状态合并、组件重渲染范围与中文“假死—蹦段”实证

### 3.1 双轨流式管线解剖：Store 有 `rAF` 聚帧，但实时流式文本与状态通道绕过了聚帧（`【实测已证实】`）

对照 `src/state/app-store.ts`、`src/lib/live-events.ts`、`src/state/live-reply.ts` 与 `src/state/turn-status.ts`（线上 `App-Fw4p7D4R.js` 行为一致）：
1. **Store 主队列已具备 `rAF` 聚帧**：`app-store.ts:9-22, 58-105` 的 `enqueueFrame` 通过 `nextPaint`（前台 `requestAnimationFrame` + 隐藏窗口 `HIDDEN_WINDOW_FALLBACK_MS = 100 ms` 定时器兜底）将同一渲染帧内的多条 `ServerFrame`（`message`、`message.patch`、`bot`、`group` 等）合并为单次 `notify()`。
2. **流式旁路通道零节流直通**：在 `live-events.ts:144-154`（`tapLiveFrame`）中，每收到一条 `kind === "runtime"` 的 SSE 帧，**在进入 `store.enqueueFrame` 之前**即同步调用 `noteTurnEvent(frame.event)`（`turn-status.ts:45-84`）与 `noteLiveReplyEvent(frame.event)`（`live-reply.ts:83-116`）。这两处均直接遍历 `listeners` 触发 `useSyncExternalStore` 订阅更新，**全程无 `requestAnimationFrame` 合并**。
3. **真实 SSE 运行时帧量级（`~/.openmausbot/events/*.ndjson` 近期 120 份文件 / 439 轮实测）**：
   - 共捕获 `content.delta` **`45,065` 帧**（其中 `assistant_text` `28,678` 帧、隐藏思考 `reasoning_text` `16,387` 帧）、`item.completed` `14,787` 帧、`item.started` `13,681` 帧、`request.opened/resolved` 各 `10,850` 帧、`thread.token-usage.updated` `5,354` 帧、`session.model-variants` `1,738` 帧；
   - 单轮 `assistant_text` delta 帧数 **`P50 = 90` 帧、`P90 = 383` 帧、`Max = 4,020` 帧**（单帧长度 `P50 = 43` 字符、`P90 = 68` 字符）。
   - 值得肯定的是，`live-reply.ts:317-350` 的 `liveRowShapes` + `useLiveTranscriptLayout` 将列表布局与气泡正文解耦，使每次 delta 到达时**仅重渲染正在流式输出的单个 `Bubble` / `RoomTextMessage` 与 `TextSpeakerLabel`**（而非重绘全部 120 条历史气泡）；但该活跃气泡在每帧同步执行全文 `redactSecretsInText(text)`（`live-reply.ts:185`）与 `splitMarkdownBlocks(text)`（`ChatMarkdown.tsx:880`），在长回复（`>10 KB`）末段形成 $O(M \cdot L)$ 累积扫描开销。

### 3.2 重大体感慢因发现：`liveReplyText` 按英文空格扣留词尾导致中文段落“假死—蹦段”（`【实测已证实】`）

在 `src/state/live-reply.ts:181-186` 中，为避免流式输出半截 API 密钥被短暂显示，代码按英文单词边界截断展示文本：
```ts
// openmausbot-src/src/state/live-reply.ts:182-186
export function liveReplyText(item: Pick<LiveReplyItem, "text" | "done">): string {
  const end = item.done ? item.text.length : Math.max(item.text.lastIndexOf(" "), item.text.lastIndexOf("\n")) + 1;
  const text = item.text.slice(0, end);
  return isClientCancellation(text) ? "" : redactSecretsInText(text);
}
```
- **中文场景下的严重退化**：英文平均每 5–6 个字符即出现空格 `" "`，而中文自然段内字词相连、中文标点（`，。；：、（）「」`）后均无 ASCII 空格！
- **全库实测数据支撑**：
  1. 扫描 `messages.db` 全量 `2,376` 条文本消息，不含 ASCII 空格与换行的连续文本段（`>= 30` 字符）多达 **`16,161` 段**，段长分位数为 **`P50 = 48` 字、`P90 = 152` 字、`P99 = 338` 字、`Max = 1,368` 字**；
  2. 在近期 `28,678` 个 `assistant_text` delta 帧中，高达 **`27.0%`（`7,735` 帧）完全不含空格或换行**——此时 `put()`（`live-reply.ts:54-63`）因 `item.text` 变动照常唤醒 React 订阅器空转重读，但 `liveReplyText()` 返回值纹丝不动；直至数秒后模型输出换行符、英文代码空格或 `item.completed`，积压的 50～300 余汉字才在单帧内瞬间倾泻而出，造成极强的**「界面卡死不动 → 整段突然蹦字」**体感放大！

### 3.3 顶层裸 `useStore()` 残留击穿选择器隔离（`GroupView` 与 `App` 壳层，`【实测已证实】`）

尽管 `src/state/store-select.ts:31` 提供了细粒度 `useStoreSelector`，且单聊 `ChatView.tsx:727-729` 已用 `memo` + `useStoreSelector(..., sameFields)` 隔离，但全仓非测试源码仍残留 **71 处裸 `useStore()` 调用**（订阅 `StoreContext`，任一全局状态引用变化即无条件重绘）：
- **关键重灾区**：① `src/App.tsx:108`（根组件 `Shell`）；② **`src/components/GroupView.tsx:325-326`（协作房间主视图既未包裹 `memo`，又在顶层直接解构 `const { state, dispatch } = useStore()`）**；③ 常驻挂载于 `ChatView.tsx:1151` 的 `LiveCallBar.tsx:87`、房间头部的 `RoomQueueList.tsx:9`、对话内 `ThreadChip.tsx:14`、`AppMessage.tsx:60` 与 `WidgetMessage.tsx:57`。
- **并发放大效应**：33 位 Bot 与 6 个房间并发工作时，后台任一 Bot 的 `botPatched`、`messageAdded`、`messagePatched`、`bot.queued` 乃至 `store.tsx:2028-2033` `runtimeFrameAction` 转发的 `session.model-variants`（439 轮达 `1,738` 次），都会改变顶层 `state` 引用，迫使前台正在浏览的房间 `GroupView` 伴随每次后台事件做全组件级重算。

---

## 四、长对话 DOM 规模、`91.2%` 工具活动行膨胀与 Markdown / 高亮 / Mermaid 实证

### 4.1 滑窗虚拟化与折叠块现状核实（防止误判）

审阅 `src/lib/transcript-window.ts:1-32, 103-130`、`src/hooks/use-transcript-viewport.ts:194-227` 与 `src/components/ActivityRun.tsx:18-56`：
- **有界 DOM 窗口已生效**：会话视口并非全量裸绘，而是限制常驻挂载 `TRANSCRIPT_WINDOW_SIZE = 120` 行（向上滚动阅读时上限 `TRANSCRIPT_WINDOW_MAX = 240` 行，单步扩展 `20` 行）；切换会话首帧仅挂载最新 `FIRST_FRAME_ROWS = 20` 行，待 `afterPaint` 后通过 `startTransition(fillNow)` 异步补齐窗口其余行；
- **折叠工具链不挂载子 DOM**：`ActivityRun.tsx:42-56` 在默认折叠态（`!open`）仅渲染单行摘要 `<button>`，不把内部几十个工具芯片挂载进真实 DOM（仅在 `ChatView.tsx:630` / `GroupView.tsx:219` 父级预先构造了轻量的 React Element 数组）。

### 4.2 真实瓶颈：`91.23%` 工具 `activity` 行淹没分页配额并触发长会话多重 $O(N)$ 扫描（`【实测已证实】`）

以 `mode=ro` 全量统计 `~/.openmausbot/messages.db`（共 **177 个线程、`37,585` 行消息、JSON 总负载 `59.38 MiB`**）：

| 维度 / 消息类型 | 数量 / 占比 | JSON 体积 / 占比 | 线程分布分位数与头部极值 |
| :--- | :---: | :---: | :--- |
| **`kind = "activity"`（工具与进度）** | **`34,289`（`91.23%`）** | **`54.32 MiB`（`91.48%`）** | 单线程行数：`P50 = 92`、`P90 = 374`、`P95 = 575`、`P99 = 1,480`、**`Max = 5,943`** |
| **`kind = "text"`（用户与 Bot 正文）** | `2,376`（`6.32%`） | `3.15 MiB`（`5.30%`） | 单线程 JSON：`P50 = 130.1 KiB`、`P90 = 680.6 KiB`、`P99 = 3.18 MiB`、**`Max = 9.78 MiB`** |
| **`digest` / `options` / `widget` / `app`** | `729 / 187 / 3 / 1` | `1.90 MiB`（`3.22%`） | 超 120 行窗口线程：**`62` 个（`35.0%`）**；Top 2：`365a1f97`（`5,943` 行）、房间 `938d1907`（`3,559` 行） |

由此引发两项结构性退化：
1. **有效文本视野被工具行稀释 10 倍以上**：切线程 `SWITCH_MESSAGE_COUNT = 80`（`store.tsx:1867`）、分页 `MESSAGE_PAGE_SIZE = 200`（`message-history.ts:8`）与视口 `120` 行均按**未折叠原始行**计数。在平均 `58.7` 次工具调用/轮的重度研发线程中，**80～200 行的单页配额仅能容纳 1～3 轮对话正文**，用户稍向上回看即频繁触发 `loadOlderPage` 网络分页与 `holdRow`（`use-transcript-viewport.ts:133-137`）同步 `scrollHeight/offsetTop` 强制回流测量。
2. **前台长会话全数组 $O(N)$ 重复扫描**：`capHeldInBackground`（`message-history.ts:78-92`）仅裁剪后台未显示会话（阈值 `800` 行），前台盯屏会话随流式无限增长；每轮 50～120 次工具 `messageAdded` / `messagePatched` 到达时，`ChatView.tsx:756-760`（`visibleMessages`、`chatActivityMessages`、`transcriptLookups`、`useLiveToolIds`）与 `GroupView.tsx:148-183`（`roomTurnFolds`、`groupActivityRuns`、`new Map(transcript.map(...))`）对数千行全数组反复做 5～6 遍线性遍历，且 `<PeerMessagesContext value={transcript}>`（`ChatView.tsx:613`）因每次数组引用更新穿透 `memo`（单帧精确毫秒毛刺标定为 `【高度疑似待压测】`）。

### 4.3 Markdown、代码高亮（Shiki）与 Mermaid 重排定量排雷（`【体感错觉/次要因素】`）

- **缓存与懒渲染防线完备**：`ChatMarkdown.tsx:832-891` 对已完成消息及流式消息中已闭合的前序块启用 `markdownCache` 与 `normalizedCache`（上限 240 条），未闭合代码块直接走 `OPEN_FENCE_KEY` 纯 `<pre>` 免 AST 解析；`CodeBlock.tsx:163-235` 通过 `useNearScreen` 仅在滚入视口附近时异步调用 Shiki，流式 `open` 态不着色，且设 `HIGHLIGHT_MAX_CHARS = 100,000` 熔断与 `200 条 / 4 MiB` 缓存；`MermaidDiagram`（`ChatMarkdown.tsx:40-44, 244-284, 678`）仅在围栏闭合后异步渲染并缓存 50 张 SVG。
- **真实数据稀缺性**：全库 `2,376` 条文本消息中，`>10 KB` 长回复仅 `17` 条，代码块总计仅 **`26` 个**，Mermaid 图表总计仅 **`2` 张**，数学公式消息 **`43` 条**，表格消息 **`123` 条**（仅无图消息每次 `normalizeMathDelimiters` 在 `ChatMarkdown.tsx:553` 额外跑一次 `fromMarkdown` AST 扫描对长表格流式尾块有轻微开销）。因此代码高亮与 Mermaid 重排**绝非当前总体慢的原因**。

---

## 五、SSE 事件流、首屏/切线程水合与多窗口/右侧栏宿主阻塞实证

### 5.1 五窗口多实例倍增 + 常驻高频 SVG/毛玻璃合成（`【实测已证实 · 前端头号资源慢因】`）

1. **多工作区窗口 `N` 倍状态与 SSE 复制**：`app.asar` `electron/main.mjs:1989-2022` 通过 `createWindow({ peer: true })` 创建 `w-1..w-5` 对等 `BrowserWindow` 并收入 `workspaceWindows`。每个窗口独立加载 `2.75 MB` 主包、独立维护 33 Bots + 6 Rooms 全量内存副本并独立打开 `/api/events?window=1&frames=thread` SSE 流——服务端每产生一帧流式 delta 或状态更新，需向 **5 条连接重复序列化推送**；且 macOS 下未被完全遮挡的非焦点窗口 `document.visibilityState` 仍为 `"visible"`（即便隐藏，`app-store.ts:7-11` 仍以 `100ms` 定时器持续冲刷后台帧队列）。
2. **多忙碌 Bot 下常驻 `rAF` SVG 变形与毛玻璃合成**：当多个 Bot 处于长达 `4.7–17.5` 分钟的 `working/thinking` 回合时，侧栏与聊天区的活跃吉祥物通过 `mascot-clock.ts:58-85` 与 `CursorAvatar.tsx:137-212` 持续运行 `requestAnimationFrame` 循环，逐帧直接调用 `path.setAttribute('d' | 'stroke' | 'opacity', ...)` 修改 SVG 几何，叠加 `TurnPresence.tsx:47-55` 无限 CSS Shimmer 流光与 `GlassScrollFrame.tsx:95` 顶底 `glass-bar` 背景模糊合成，直接解释了前台 `Renderer(w-3)` 在零打字交互时仍高达 **`35.1%–50.3%` CPU**、`GPU` 进程 **`17.7%` CPU** 及 5 渲染器合计 **`3.47 GiB` RSS** 的实测现象。

### 5.2 首屏水合长任务尾延迟 `19.42 s` 与切线程延迟核查（`【实测已证实】`）

- **首屏与重连水合**：`launch-timings.json`（N=18）显示首窗绘制极快（剔除钥匙串等待后 `windowShown` `P50 = 1.40 s`、`firstPaint = 1.43 s`），但随团队扩至 `33 Bots / 179 Threads`，`11-29 04:35` 启动的渲染器 `lastLongTaskEnd` 拉长至 **`19,416 ms`（`19.42 s`，全量 `P90 = 19.41 s`）**。核查 `lazy-screens.tsx:132-133` 确认本地 `127.0.0.1` 已跳过懒屏幕预拉取；真实长任务源于 `store.tsx:2853-2974` + `chat-snapshot.ts:21-37` + `App.tsx:110-113, 296` 并发发起的 **10 路初始化请求**，其中仅 `/api/bots?messages=200&tail=20` 初始消息 JSON 即达 **`3.57 MiB`**（解析反序列化数千条 `activity` 对象并触发多轮全树重绘，且每次新开 `w-2..w-5` 窗口或 SSE 失步触发 `onSnapshotRequired` 均完整重跑一遍）。
- **日常切线程**：`store.tsx:2725, 2772` 切换单聊/房间线程调用 `POST .../tasks/:threadId?messages=80`，结合 Lane 2 实测本地 HTTP `1.22 ms` 与 SQLite `0.25 ms`，单次切换水合耗时在数十毫秒内，属 `【体感错觉/次要因素】`。

### 5.3 右侧栏与内嵌宿主逐项实证（`WorkspaceExplorer` / `PlacesRail` / `PluginsPanel` / `AppFrame`）

1. **`WorkspaceExplorer`（线上 `PATCH-002` + `PATCH-028..037` 实装）**：
   - 核查线上 `hotupdate-037/ui/assets/App-Fw4p7D4R.js` 与 `server/index.js:34416+`（`listExplorerDirectory`）：前端**不存在 `setInterval` 定时轮询**，仅在用户展开目录或打开文件时按需请求 `/api/workspace-explorer/{tree,file,raw}`，且自动过滤 `node_modules/.git/dist/build/target/__pycache__`，Markdown/LaTeX 预览校验亦放入 `requestIdleCallback(..., { timeout: 2500 })`（`400ms` 降级兜底）。故**未打开工作区浏览器时零轮询阻塞**（`【体感错觉/次要因素】`）。
   - **两处实存退化**：① `WorkspaceExplorer` 连同完整编辑器/LaTeX 渲染链**未纳入 `lazy-screens.tsx` 分包**，直接打入首屏 `App-Fw4p7D4R.js`（`2,748.9 KiB`），被 5 个窗口重复解析驻留（`【实测已证实】`）；② 服务端 `listExplorerDirectory` 对单目录内每个子项逐一串行 `await realpath + await stat`，展开数千文件的实验产物目录时存在瞬时 I/O 延迟（`【高度疑似待压测】`）。
2. **`PlacesRail`、`PluginsPanel` 与内嵌应用 `AppFrame`（`【体感错觉/次要因素】`）**：
   - `PlacesRail.tsx:608-717` 运行于独立 `ChromeRail` 视图（`rail.html`），纯 IPC 事件驱动，零轮询；隔离仓 `ProbeManifoldDrawer` 未上线且 `:17790` 已停机。
   - `PluginsPanel.tsx:171, 248-253` 为按需懒加载组件，仅在 OAuth 连接进行中短时轮询，关闭即清理（唯 `App.tsx:296` 在每次 `state.connected` 置真时自动执行 `preloadConnectedApps` 略添重连开销）。
   - `app/AppFrame.tsx:56-132` 具备 `ResizeObserver` `150ms` 防抖且全库仅 **`1` 条 `app`、`3` 条 `widget`** 消息，无主线程阻塞。

---

## 六、与线上补丁集/`docs/16-T1` 覆盖对照及前端高 ROI 优化清单

### 6.1 既有补丁与 `docs/16-T1` 覆盖边界核对

| 实测问题项 | 线上 `PATCH-001..037` 关系 | `docs/16-T1`（含绘境 `T1` 草案及未来 `T2`）覆盖状态 |
| :--- | :--- | :--- |
| **F1 · 5 窗口状态/SSE 复制 + 常驻 SVG `rAF` 高 CPU/内存** | 桌面多窗口特性**引入了 5× 复制面** | **未覆盖**（`16-T1` 聚焦服务端上下文与协议桥，未涉及多渲染器共享连接与吉祥物后台降帧） |
| **F2 · `liveReplyText` 中文无空格截断假死 + 流式无 `rAF`** | 未涉及 | **部分覆盖**（绘境草案已设计 `t1.delta` `180ms` 聚帧，但**未覆盖 `liveReplyText` CJK 空格截断 Bug** 与 `live-reply/turn-status` 本身 `rAF` 合并） |
| **F3 · `GroupView` 缺 `memo` + 71 处裸 `useStore()` 级联重绘** | 未涉及 | **部分覆盖**（`16-T1` 减少整颗 `WireBot/WireGroup` 广播，但未清理前端 `GroupView.tsx:326` 裸 `useStore()`） |
| **F4 · `91.23%` 工具 `activity` 行稀释分页与 $O(N)$ 全数组扫描** | 未涉及 | **规划于 `T1 + T2`**（`16-T1` $L_{\mathrm{struct}}$ 凝缩服务端工具轨迹；绘境草案预留 `T2` 商空间窗口投影 `TranscriptQuotientHints`） |
| **F5/F6 · 首屏 `3.57 MiB` 重水合 + `WorkspaceExplorer` 主包膨胀** | `PATCH-002/028..037` **推高了主包体积** | **未覆盖**（属纯前端分包与首屏渐进水合范畴） |

### 6.2 面向 Lane 5（精简）的前端/宿主分级优化建议（按 ROI 排序）

1. **【P0 · 短期立即可改 · 零架构风险 / 极高体感收益】修复 `liveReplyText` CJK 流式卡滞并补齐 `live-reply` + `turn-status` 单帧 `rAF` 合并**：
   - 在 `src/state/live-reply.ts:182-186` 中，仅对尾部疑似密钥前缀（如连续 ASCII Token `[A-Za-z0-9_-]{8,}$`）延后至分隔符，**对 CJK 汉字与中文标点立即释放显示**，并对未变前缀缓存脱敏结果；同时将 `live-reply.ts:62` 与 `turn-status.ts:40` 的 `listener()` 通知收敛至 `requestAnimationFrame`（每 `16.7ms` 最多重绘 1 次），彻底消除中文流式“假死—蹦段”。
2. **【P0 · 短期立即可改】为 `GroupView` 补齐 `memo` 并替换 `GroupView` / `LiveCallBar` / `RoomQueueList` 顶层裸 `useStore()` 为 `useStoreSelector`**：
   - 改动 `< 40` 行即可斩断 33 位后台 Bot 状态跳变对当前房间视图的无差别全树重渲染。
3. **【P1 · 短期高资源收益】多工作区窗口失焦降载与忙碌吉祥物动画节流**：
   - 对非焦点（`!document.hasFocus()`）的对等窗口暂停 `mascot-clock.ts` SVG `rAF` 变形、暂停 CSS `thinking-shimmer`，并将非焦点窗口 `app-store` 帧冲刷周期从 `100ms` 放宽至 `500–1000ms`；将前台侧栏非选中忙碌 Bot 头像帧率限制在 `12–15 fps`（预计可立降前台渲染器 `30%+` 常驻 CPU 与 GPU 负载）。
4. **【P1 · 短期分包减重】将 `WorkspaceExplorer` 及其 Markdown/LaTeX 预览器迁入 `lazy-screens.tsx` 动态分包，服务端目录枚举改为受限并发 `Promise.all`**：
   - 直接削减每个窗口首屏同步解析主包体积，降低多窗口 V8 堆内存基线。
5. **【P2 · 中期协同 `16-T1 / T2`】消息快照与分页按「有效对话轮 / 折叠工具束」计量 + 前台超长会话增量索引**：
   - 首屏 `/api/bots` 对非打开线程仅传最后 1 条预览摘要（将 `3.57 MiB` 快照砍至 `< 400 KiB`，压平 `19.42 s` 启动长任务尾延迟），并在 `T2` 商空间层将连续 `activity` 行折叠为单个索引单元后再计入 `120` 行视口与 `80` 行切页预算。

---

## 七、只读合规核验与待后续隔离压测项

- **只读与安全核验**：全程未对 `/Applications/OpenMausBot.app`、`openmausbot-src/` 或 `~/.openmausbot/` 执行任何写操作；SQLite 全程采用 `mode=ro`；未重启或干扰任何运行中进程；零凭据输出。
- **待隔离沙箱压测精化项**：① 在 `5,943` 行超大线程（`365a1f97`）与 `3,559` 行大房间（`938d1907`）上注入 Chromium Performance Trace，实测单次 `messageAdded` 下 5–6 重 $O(N)$ 数组派生的精确毫秒耗时分布；② 在千文件级工作区目录实测 `WorkspaceExplorer` 串行 `realpath + stat` 的 P95 响应延迟。
