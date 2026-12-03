# 18 · OpenMausBot 总体运行速度慢全链路实证诊断总报告

- **报告时间**：2026-11-29 19:45（Asia/Shanghai，UTC+08:00）
- **协同房间与专题线程**：房间 `OpenMausBot 核心演进与函子插件`（`22e3e5bc-9622-4f24-806d-f4fa4190e606`）· 专题线程 **`#OpenMausBot 总体速度慢根因排查`**（`9a3d87c9-64f9-43b4-8d68-9db3d56fde33`）
- **统筹收敛**：Nimbus（后勤首席）
- **联合实证团队与分项报告正本（存放于 [`docs/speed-diagnosis/`](speed-diagnosis/)）**：
  - **Lane 1 · 拓维（核心架构与模型调度）**：[`01-拓维-核心架构与模型调度诊断.md`](speed-diagnosis/01-拓维-核心架构与模型调度诊断.md)
  - **Lane 2 · Koda（后端运行时与守护服务）**：[`02-Koda-后端运行时与守护服务延迟实测.md`](speed-diagnosis/02-Koda-后端运行时与守护服务延迟实测.md)
  - **Lane 3 · 枢接（插件钩子与上下文协议）**：[`03-枢接-插件钩子与上下文协议体积诊断.md`](speed-diagnosis/03-枢接-插件钩子与上下文协议体积诊断.md)
  - **Lane 3B · 甄技（技能治理与提示词膨胀协查）**：[`03b-甄技-技能挂载冗余与提示词膨胀核查.md`](speed-diagnosis/03b-甄技-技能挂载冗余与提示词膨胀核查.md)
  - **Lane 3C · 司巡（本机硬件、进程与存储协查）**：[`03c-司巡-本机资源进程与存储膨胀巡检.md`](speed-diagnosis/03c-司巡-本机资源进程与存储膨胀巡检.md)
  - **Lane 4 · 绘境（OpenMausUI 前端与宿主集成）**：[`04-绘境-OpenMausUI前端渲染与流式宿主诊断.md`](speed-diagnosis/04-绘境-OpenMausUI前端渲染与流式宿主诊断.md)
  - **Lane 5 · 精简（端到端六维耗时账本与 ROI 矩阵）**：[`05-精简-端到端耗时账本与ROI优化矩阵.md`](speed-diagnosis/05-精简-端到端耗时账本与ROI优化矩阵.md)
- **只读与脱敏合规声明**：全流程 **100% 只读实证**；所有 SQLite 数据库均以 `file:...?mode=ro` 只读 URI 访问，影子 Git 仓库均带 `--no-optional-locks`；零修改 `/Applications/OpenMausBot.app`、`openmausbot-src/` 或 `~/.openmausbot/` 下任何业务文件；零重启或干扰政枢、统领、铸器、明径等在途进程；零输出任何密钥或凭据。

---

## 一、核心结论先行（Executive Verdict）

通过对本机权威运行遥测（`perf-timings.json` 全量 **732 轮 / 83.94 小时**、`launch-timings.json` **18 次启动**、`runtime.db` **650 笔委派 / 403 棵根任务树**、`messages.db` **177 线程 / 37,585 条消息**、`events/*.ndjson` **18,692 次工具调用**、`usage/2026-11.jsonl` **935 条流水**、`prompt-split/` **261 份收据**及 Antigravity **582 个真实会话轨迹**）与线上运行源码的交叉实证，得出以下第一性定论：

> [!IMPORTANT]
> **总体慢并非本地 SQLite 锁争用、磁盘 Swap 颠簸、上游 API 限流退避或本地守护进程抢占所致（上述四项均已实测证伪），而是「高推理档位全局过配 × 自动压缩 0 触发致 200k–529k 肥胖窗口步步收税 × 单轮数十步未批处理串行工具循环 × 单 Bot/房间单车道串行锁队头阻塞」四重乘积效应，叠加「`connector-proxy` 4.05s 冷握手超时 + `PATCH-025`/房间 87%–89% 冷重启 + MCP 逐次云端安全审查税 + 影子 Git 10 倍重复克隆 + 前端中文无空格截断假死与五窗口高内存/CPU 抢占」共同造成的系统性放大。**

1. **刚性物理下界 vs 可消除冗余绕路总切分（`【实测已证实】`）**：
   - **单轮墙钟总账（N = 732 轮，累计 `302,167.14 s = 83.94 h`）**：必要推理与真实工具 I/O 的**刚性物理下界仅占 `~33.8%`（`28.36 h`）**，**配置与架构可消除的冗余绕路高达 `~66.2%`（`55.57 h`）**；当前主力引擎 `antigravityAgent`（占 89.7% 轮次）单轮中位数高达 **`284.2 s`（4.7 分钟）**、P90 达 **`1,036.1 s`（17.3 分钟）**，最近 24h 内 `>1m / >5m / >15m` 的慢轮占比分别达 **`88.5% / 54.9% / 17.7%`**。
   - **跨轮协同总账（`runtime.db` N = 650 笔委派）**：`perf-timings.json` 完全漏记的前置 `held` 挂起在活跃时段命中 **85 笔（13.1%）**，**单次排队 P50 = `18.5 分钟`、P90 = `45.1 分钟`、累计空等 `29.67 小时`**；多委派协同根任务（N=59）墙钟跨度 **P50 = `22.5 分钟`**，多跳级联树（`depth >= 2`）**P50 = `39.6 分钟`、P90 = `197.1 分钟`**（单委派的 **`14.1×`**），可消除的串行持锁与慢翼拖尾占 **`70%–76%`**（本次房内 5 棒排查自身即因 `room-queue.js` 严格单路串行耗时 74 分钟，构成现场实证）。
2. **线上真实运行基线纠偏（`【实测已证实】`）**：
   - 本机并非仅装早期 `001–006` 补丁：`/Applications/OpenMausBot.app` 已于 `2026-11-29 04:27` 升至 `v0.1.181-patchset-001-032`，`~/.openmausbot/local-updates/active.json` 已激活 `v0.1.181-hotupdate-037`（服务端运行 `hotupdate-032`，包含 `PATCH-001/002/003/025/026/027/031`，`028..037` 为纯前端热更）；而隔离演进仓 `openmausbot-plugins/`（函子插件 `PATCH-003..005`）与 [`docs/16-T1`](16-T1服务端上下文、通讯链几何与异构CLI衔接统一收敛总方案.md) 确未上线。正是这一精确基线核验，锁定了线上 **`PATCH-025`（`restartOnMcpChange`）把全量冷握手率从 `60.4%` 推高至 `82.9%–87.1%`** 以及多窗口补丁带来 **5 渲染进程 `3.61 GiB` RSS** 的真实运行态效应。

---

## 二、端到端六维耗时拆解矩阵与跨层乘积律（真实遥测实证）

### 2.1 端到端六维耗时总账矩阵（消除里程碑嵌套重算与排队盲区）

校准 `server/perf/turn-timings.js` 埋点口径（`ms.handshake` 与 `ms.ttft` 内嵌于 `ms.model` 首段；`runtime.db` 的 `held` 挂起独立发生于 `startTurn` 之前）：

| 耗时账本维度 | 权威数据源与统计口径 | 样本量 N | 累计耗时 / 资源量 | 单轮总账占比 | P50（中位数） | P90 | P99 / Max | 刚性下界 : 可消除绕路 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **① 模型 TTFT 与多步生成**<br>*(含内嵌的肥胖上下文税)* | `perf-timings`：`net_ttft` (`3.00%`) + `mod_loop` (`78.21%`) = `ms.model - hs` | 732 轮<br>(`net_ttft` 690) | **`245,408.1 s`**<br>(`68.17 h`) | **`81.22%`**<br>(含 `hs` 为 `82.32%`) | `net_ttft`: **`8.31 s`**<br>`mod_loop`: **`160.0 s`** | `20.84 s`<br>`837.2 s` | `87.1 / 360.5 s`<br>`1934.8 / 2623.7 s` | **`27% : 73%`** |
| **② 工具与 MCP 往返耗时** | `perf-timings` `ms.tool` + `events/*.ndjson` 18,692 次调用 | 656 有调轮<br>(全量 732) | **`52,391.0 s`**<br>(`14.55 h`) | **`17.34%`**<br>(`person` `<0.01%`) | 全量 **`14.93 s`**<br>有调轮 **`18.97 s`** | `232.0 s`<br>`239.5 s` | `696.1 / 1847.6 s`<br>(`mcp:agents` P50 `1.25s`) | **`66% : 34%`** |
| **③ 后端冷握手、通道与废功** | `ms.handshake` + `q_pure` (`queue - setup`)；单列 47 轮异常终止废功 | `hs`: 648<br>`q_pure`: 353<br>失败轮: 47 | `hs`: **`3,332.6 s`**<br>`q_pure`: **`369.1 s`**<br>*废功: `14,420.1 s`* | **`1.22%`**<br>*(首字前占 `36.7%`；废功跨维占 `4.77%`)* | `hs`: **`4.81 s`**<br>(AGY **`5.24 s`**, Codex `0.44 s`) | `hs`: `7.80 s`<br>`q_pure`: `0.07 s` | `hs`: `26.3 / 95.3 s`<br>`q_pure`: `18.2 / 58.5 s` | **`12% : 88%`** |
| **④ 插件钩子、检查点与上下文** | 直接账：`setup.checkpoint` + `setup.other`；间接账：肥胖窗口 + 178 后台 ACP | `setup`: 621<br>`chk`: 351<br>`prompt-split`: 261 | 直接 **`659.1 s`** (`chk` `611.2 s`)<br>*间接推高① `~55.1k s`* | 直接 **`0.22%`**<br>*(间接推高总账 **`~18.2%`**)* | `chk`: **`1.13 s`**<br>`other`: **`0.05 s`**<br>`peakUsed`: **`204.7k tok`** | `chk`: `2.53 s`<br>`other`: `0.12 s`<br>`407.9k tok` | `chk`: `8.53 / 73.67 s`<br>`other`: `0.42 / 3.58 s`<br>`Max 528.9k tok` | **`8% : 92%`** |
| **⑤ 前端渲染、水合与感知滞后** | `launch-timings` (N=18) + 5 渲染窗采样 + `messages.db` 文本帧扫描 | 18 次启动<br>5 渲染窗<br>28,678 文本帧 | 宿主 **`152.2 CPU min`** (`14.6×`后端)<br>**`3.61 GiB` RSS** | 独立于后端墙钟<br>*(主导卡顿体感与整机内存压缩)* | 首窗 **`1.40 s`**<br>水合尾 **`4.42 s`**<br>CJK 扣字 **`48 字`** | 首窗 `9.18 s`<br>水合尾 **`19.41 s`**<br>CJK 扣字 **`152 字`** | 启动 Max `28.49 s`<br>单窗 CPU **`50.3%`**<br>CJK Max **`1,368 字`** | **`15% : 85%`** |
| **⑥ 协同派工串行与排队放大** | `runtime.db`：`assignments` 前置 `held` 等待 + 59 棵多委派树跨度 | 650 笔委派<br>(活跃挂起 85 笔)<br>59 棵协同树 | 活跃空等 **`106,817.6 s`** (`29.67 h`) | **叠加于单轮外**<br>*(多跳放大 **`8.0×–14.1×`**)* | 活跃等待 **`18.5 m`**<br>协同树 **`22.5 m`** | 等待 **`45.1 m`**<br>协同树 **`54.7 m`** | 等待 `58.3 m`<br>多跳树 P90 **`197.1 m`** / Max **`220.7 m`** | **`26% : 74%`** |

### 2.2 跨层正交解耦核心发现：`120k tokens` 断崖翻倍律 × `high` 档步数膨胀律

联立 `perf-timings × usage × bots` 计算单步净模型耗时 $T_{\mathrm{step}} = (\mathrm{ms.model} - \mathrm{ms.handshake}) / (\mathrm{tools} + 1)$，揭示了三条互相乘算的定量规律：
1. **模型与推理档位选型差（`3.6×`）**：同在 `antigravity` 下，`gemini-4-neon:medium` 单轮总耗时 P50 仅 **`94.1 s`**（MausBot 实跑 N=126 P50 仅 **`50.4 s`**；`<120k` 窗口中位 **`6.0 步 × 8.16 s/步`**），而 `neon:high` 升至 **`342.6 s`（`3.64×`）**，`carbon:high` 均值达 **`569.0 s`（P90 `24.9 分钟`）**，`claude-opus-5-5:high` P50 达 **`780.6 s`（13.0 分钟）**；对照 `codex`（N=73）P50 仅 **`32.9 s`**。
2. **`120k tokens` 零压缩肥胖窗口断崖（`+93.6% ～ +128.9%`）**：当会话窗口从 `<120k` 越过 `120k–529k tokens` 时，同一模型同一档位的单步推理耗时急剧跳升——12 位主力使用的 `carbon:high` 单步 $T_{\mathrm{step}}$ 从 **`10.83 s` 直接翻倍至 `20.89–20.97 s`（`+93.6%`）**，Otto `neon:xhigh` 从 **`6.86 s` 升至 `15.70 s`（`+128.9%`）**！
3. **未批处理串行工具步数放大（吞噬 `72.5%–73.5%` 总时长）**：`26+ tools` 的重度循环轮（中位 **`50` 次调用/轮**，房间 `250k+` 桶中位高达 **`60` 步/轮**）占 `antigravityAgent` 轮次的 `37.6%`，却独自吞噬了 **`72.5%`（`206,492 s`）** 的全系统回合时间。

---

## 三、Top 13 实证慢因排序与 8 项排雷定论总表（附证据分级）

### 3.1 Top 13 慢因全链路排序（`【实测已证实】`）

| 排序 | 慢因名称与精确代码 / 配置证据锚点 | 核心实测冲击指标 | 证据等级 | `16-T1` 覆盖态 |
| :-: | :--- | :--- | :---: | :---: |
| **Top 1** | **全员模型与推理档位重度过配**：`~/.openmausbot/bots.json` 中 33/33 全绑 `antigravity`，**27/33（81.8%）设 `high/xhigh`**，且 **12/12 位协调中枢与主力开发（Nimbus/政枢/统领/构枢/Koda/枢接/绘境/精简等）全绑 `gemini-4-carbon:high`** | 主导 **`81.2%`** 单轮模型耗时；`carbon:high` 均值 `569.0s`（P90 `24.9m`），并使调度中枢自身变成慢节点长期占锁 | **`【实测已证实】`** | **未覆盖** |
| **Top 2** | **单轮数十步未批处理串行工具循环**：单轮逐个读文件/搜代码/调 MCP（`perf-timings` `26+ tools` N=241 均 `58.7` 次/轮） | 吞噬全引擎 **`72.5%`（`206.5k s`）** 总时长；每多 1 步串行往返额外付出 `11–21s` 模型再思考 | **`【实测已证实】`** | 部分覆盖（仅降单步体积） |
| **Top 3** | **单 Bot / 房间单车道串行锁致严重前置队头阻塞**：`server/runtime/runtime.js:401-454`、`room-queue.js:34-49`、`room-member-lock.js:2-35` 不分只读咨询与写任务一律全局互斥串行 | `runtime.db` 活跃时段 85 笔委派前置挂起 **P50 `18.5m`、P90 `45.1m`、累计空等 `29.67h`**；多跳协同根任务 P50 达 **`22.5m`–`39.6m`** | **`【实测已证实】`** | 部分覆盖（未开只读并发） |
| **Top 4** | **线上自动压缩 `100%` 瘫痪致上下文飙至 `528.9k tok`**：`server/context-budget.js:15` 硬编码丢弃 ACP `"meter"` 读数 + `1M×0.8` 阈值仅算纯聊天字节 + `side-jobs.js:34` `compaction` 无 `generateText` | `messages.db` 37,585 行中 **`compaction = 0` 条**；`70.9%` 轮次跑在 `150k–529k` 肥胖窗口，单步推理劣化 **`+51%～+129%`**（多耗 `~55.1k s`） | **`【实测已证实】`** | 半覆盖（缺 `140k` 软水位） |
| **Top 5** | **前端流式 `liveReplyText` 英文空格截断致中文“假死—蹦段” + 旁路缺 `rAF`**：`src/state/live-reply.ts:83,182-186` 按 `lastIndexOf(" ")` 扣留末尾词，`live-events.ts:144` 绕过 Store `rAF` | **`27.0%`（`7,735/28,678`）** 正文流式帧界面零吐字；`16,161` 段无空格连续中文 **P50 `48` 字、P90 `152` 字、Max `1,368` 字**扣留数秒后瞬间蹦出 | **`【实测已证实】`** | **未覆盖** |
| **Top 6** | **冷握手双重退化：`connector-proxy` 固定 `4.05s` 超时 × `PATCH-025`/房间互踢致 `87%–89%` 冷重启**：`connector-proxy.js:109,126` 同步等远端 Composio `1s+3s` 超时；`antigravity.js:170` 按轮变 token 杀进程；`acp/core.js:183` & `room-context.js:63` 房间同引擎互踢 | `antigravityAgent` 冷握手率由 `60.4%` 飙至 **`87.1%`**（房间 **`89.3%`**），每次首字前白等 **`P50 = 5.24s`（P90 `8.0–16.7s`）**；271 个新建会话首步缓存命中率 **`0.00%`** | **`【实测已证实】`** | 覆盖房间复用；漏 `connector` 与 `PATCH-025` |
| **Top 7** | **5 个并发工作区窗口全量复制 + 吉祥物 SVG `rAF` 空转 + 后台 178 个静默 ACP 进程挤压内存**：`electron/main.mjs:1989`、`mascot-clock.ts:58`、`side-jobs.js:35 -> acp/core.js:1355`（无轻量 `helper`） | 5 窗+GPU 耗 **`152.2 CPU min`（Node 后端的 `14.6×`）**、前台单窗常驻 **`35%–50%` CPU**；`brain/` **43.6%（254/582）** 为后台一次性会话；63 进程占 `8.11 GB` RSS，24GB 整机仅剩 **`467 MB` Free**（压缩 `10.2 GB`） | **`【实测已证实】`** | **未覆盖** |
| **Top 8** | **冷启固定底噪高达 `40,225 tok` + 热续接 `84.4%` 连坐重发 `volatile`**：`agents-bridge-switch.js:247` 对 ACP/Codex 拒开工具桥（急切挂 `84–165` 工具 / `55–82 KB`）；`system-prompt.js:42` 将 `memory` 与每秒跳变的 `availability` 绑单哈希 | 首轮总输入 P50 `56.2k tok`；`prompt-split/` `84.3%` 卡在 `turnsSinceFull=0`（房间 `938d1907` 泄漏 58 份孤儿收据）；热会话第 2+ 轮 `84.4%` 重复追加 `P50 = 9.4 KB` 尾注堆积进历史 | **`【实测已证实】`** | **完全覆盖**（`16-T1`） |
| **Top 9** | **Antigravity 对每次 MCP 调用叠加 `~1.1s` 云端 `sir_flash_lite` 同步安全审查**：`agy_tool_safety` 将一切 `mcp_*` 判为 `unsupported_tool`，经 `:7892` 调远端小模型后再打本地 `1.22ms` HTTP | 全量 `events/*.ndjson` 中本地 `mcp:agents`（N=1,691）**`P50 = 1,245 ms`、`P90 = 2,193 ms`**（如 `session_search` 查 FTS 仅 `0.1ms` 却耗 `1,028ms`），较原生工具（`6–11ms`）慢 `110×` | **`【实测已证实】`** | **未直接覆盖** |
| **Top 10** | **`checkpoints/` 影子快照漏排二进制/WAL + 跨 Bot 10 倍重复克隆 + 首尾双扫**：`server/checkpoints.js:24-104,183,497-577` 漏排 `*.sqlite-wal`/`.bin`/`.jsonl`/无后缀二进制，按 `(botId, cwdHash)` 隔离建库 | 独占 `setup.total` **`92.76%`**（P50 `1.13s`、P99 `8.53s`、新 Bot 首轮冻结 **`73.67s`**）；《信息处理核》55,980 文件克隆 10 份吃掉 **`9.31 GiB`**；叠加拓维历史任务副本致 `~/.openmausbot` 达 **`55 GB`（磁盘水位 `84%` 逼近警戒线）** | **`【实测已证实】`** | **未覆盖** |
| **Top 11** | **跨 Bot 信封自激误注内置技能全文 + 中文技能词干断路绕路 + 漏扫根级 `skills/`**：`peer-provenance.js:47` `"approval level"` 碰撞 `openmausbot-docs`；房间 `"chart"` 碰撞 `data-dashboards`；`skill-fit.js:13` 滤空双字中文；`native-skills.js:86` 漏 `"skills"` | **28.2% 会话（263 轮）** 被自激塞入 `6.9 KB` 设置文档，**10.6% 会话（75 轮）** 误塞 `9.8 KB` 看板规范（本次排查回执自身即在尾部现场复现双技能同时误注 `+16.7 KB`！）；中文 `skills_list` `87.5%` 空手诱发多步往返（`+30–90s`），工作台技能被迫手工读 100 次 | **`【实测已证实】`** | **未覆盖** |
| **Top 12** | **房间 `GroupView` 缺 `memo` 且全仓 71 处裸调 `useStore()` + `91.23%` 工具行淹没分页 + 首屏 `3.57 MiB` 重水合**：`GroupView.tsx:325`、`App.tsx:108`、`chat-snapshot.ts:21`、`WorkspaceExplorer` 静态打入 `2.75 MB` 主包 | 后台 33 位 Bot 任意状态帧触发当前房间全树重绘；`messages.db` `91.23%` 为 `activity` 行，80 行切页仅容 1–3 轮正文；33 Bots / 179 Threads 启动 `lastLongTaskEnd` 拖至 **`19.42 s`** | **`【实测已证实】`** | 工具折叠归 `T1+T2`，余未覆盖 |
| **Top 13** | **底层代理出口抖动与静默断连废功（穿透外层 `retries=0`）**：经 `:7892` 访问 `oauth2.googleapis.com` 重试耗尽、历史 15m 静默超时与 `codex` 外部 `cc-switch` 退出 | 47 轮异常终止白耗 **`14,420.1 s`（`4.01 h`）**（注：线上 `PATCH-027` 生效后，11-29 当日 `runtime.error` 已压降至 `0`） | **`【实测已证实】`** | `PATCH-027` + `T1` 保活已覆盖 |

### 3.2 已精准排雷项（`【体感错觉/次要因素】`）与待压测微观项（`【高度疑似待压测】`）

- **已 100% 实测证伪排除的 8 项假说（`【体感错觉/次要因素】`，切勿误拆或浪费工时）**：
  1. **上游 API 限流指数退避**：全量 732 轮中 `retries = 0, backoffMs = 0 s`；
  2. **SQLite 锁争用与 FTS5 慢查询**：`messages.db`（117 MiB）177 线程拉取 `P50 = 0.25 ms`、FTS5 `0.02–2.16 ms`、`runtime.db` 活委派 `P50 = 0.09 ms`，近 4 天 `server.log` **零 `SQLITE_BUSY`**；
  3. **物理磁盘 Swap 换页颠簸**：`sysctl vm.swapusage` 实测 **`0.00 MB`**（系纯 RAM 内 `10.2 GB -> 4.7 GB` 内存压缩，无磁盘换页）；
  4. **常规前置同步准备钩子与自动记忆召回**：扣除 `checkpoint` 后的 `setup` 14 子项合计 **`P50 = 48.0 ms`**，前置 `autoRecallPrompt` `< 3 ms`；隔离仓函子插件 `plugin-context.js` 未上线（零开销）；
  5. **「64 项导入技能全文每轮塞爆提示词」**：宿主设有 `4,000 B` 索引帽，33 位 Bot 常驻技能索引均值仅 **`2,611 B`（~653 tok）**；
  6. **Shiki 代码高亮 / Mermaid 重排 / `PlacesRail` / `WorkspaceExplorer` 后台轮询**：视口懒加载完备，全库仅 `26` 个代码块、`2` 张 Mermaid、`1` 个内嵌 `app`，右侧栏零后台定时轮询；
  7. **本地开发守护进程幽灵抢占**：`probe-site`、`math-service`、`anima-env` 及 `:17790` 当前均停机（`0` 进程）；
  8. **桌面补丁 `PATCH-001/002/003/026` 服务端同步开销**：工具预算 `:tight` 计算 `setup.mcp` P90 仅 `0.03 s`，`local-update-drain` 闲置零轮询。
- **源码路径已锁定、留待隔离沙箱补探针精化的 4 项微观毛刺（`【高度疑似待压测】`）**：
  - `S1`：超大线程（`365a1f97` `9.78 MiB`、`938d1907` `7.58 MiB`）10 分钟 `ThreadCache` 逐出后冷读同步 `JSON.parse`（单次实测 `34.2 ms`）在高并发下的事件循环尾延迟；
  - `S2`：前台数千行长会话每步 `messageAdded` 触发的 5–6 遍全数组 $O(N)$ 派生与 `PeerMessagesContext` 引用穿透毫秒分布；
  - `S3`：千文件级实验目录下 `WorkspaceExplorer` 服务端串行 `await realpath + stat` 的 P95 响应延迟；
  - `S4`：`net_ttft` 内嵌的「远端网络 Prefill」与「首步 `high` 档隐藏思考」在流式 `thought` 首包探针下的毫秒级正交切分。

---

## 四、跨车道三处指标表象分歧的穿透裁决

在联合排查中，不同层级初步采样曾出现三处看似矛盾的读数，经源码与毫秒级时间戳穿透后全部闭合：

| 表面矛盾现象 | 穿透后的真实物理机制（统一裁决） |
| :--- | :--- |
| **1. `perf-timings` 显示 49% 轮次 `queueWhy="dispatch"`（9 例高达 `13.8–58.5s`），但总体 `ms.queue` P90 仅 `1.96s`？** | **双层错位**：① 那 9 例 `13.8–58.5s` 尖峰经 `messages.db` 逐笔核对，**100% 是同线程上一轮未完时用户追问排队（`channel-queue`）**，前轮结束后仅 **`68–200 ms`** 新轮即启动，因 `turn-timings.js:200` 先删 `live` 后排空消息误标为 `"dispatch"`；② **真正的跨 Bot 调度排队黑洞（85 笔活跃挂起，P50 `18.5m`、累计 `29.67h`）发生在 `runtime.db` 的 `held` 阶段（`startTurn` 之前），`perf-timings.json` 对此完全失明**。 |
| **2. `setup.mcp` P50 仅 `1.0 ms`，为何 MCP 仍是显著慢因？** | `setup.mcp` 仅统计宿主读取自定义外部 MCP 配置（当前 6 个外部 MCP 全关）；真正的 MCP 延迟藏在两处：① 冷会话启动期 `connector-proxy.js` 对远端 Composio 的 **`4.05 s` 确定性超时阻塞**（占 `ms.handshake` 76%）；② 运行期 Antigravity 对每次 `mcp_*` 调用同步请求云端 `sir_flash_lite` 安全审查带来的 **`~1.1–1.25 s/次` 地板延迟**。 |
| **3. 账单 `usage/2026-11.jsonl` 总缓存命中率高达 `90.6%`，为何首字仍慢且窗口失控？** | `90.6%` 宏观高命中率全由回合内 6,809 个串行工具步（`Step 2..K` P50 `96.74%`）贡献；而在**回合入口（`Turn-1 Step-1`），271/271 个新建会话缓存命中率严格为 `0.00%`**（硬算 `40k–88k` 底座），且因自动压缩 `0` 触发，即便命中 KV Cache，跨 `200k–529k` 肥胖窗口的每步解码与长思考仍慢 **`+51%～+129%`**。 |

---

## 五、按 ROI 排序的分级优化建议路线图（短期立即可改 vs 中长期架构优化）

严格遵循「不直接改线上运行包、先在隔离仓验证门禁、保持核心推理与安全不变量」原则，按投入产出比分为三级推进：

### 5.1 Tier 1 · 短期立即可改（零改宿主源码 · 配置/模型分层/资产治理 · 预期立砍 `45%–55%` 端到端等待）

1. **`P0-1` · 全队 33 位 Bot 模型与推理档位三级重整（最高 ROI）**：
   - **深推理核（仅留 5–6 位 `high/xhigh`）**：Otto（`neon:xhigh`）、构枢、矩尺、验契、砺石；
   - **协调中枢与研发主力（20+ 位由 `carbon:high` / `neon:high` 降为 `gemini-4-neon:medium`）**：**Nimbus、MausBot、政枢、统领、拓维、Koda、枢接、绘境、精简、铸器、巧匠、筑核、接榫、验成** 等（实测单轮中位由 `337–343s` 降至 `50–94s`，同时将枢纽 Bot 持锁时长缩短 `2.6×–3.6×`，连带压降多跳排队 `60%+`）；
   - **巡检/门禁轻量岗（6–7 位设 `gemini-3.8-flash` 或 `hydrogen:medium`）**：司巡、规整、甄技、合契等。
2. **`P0-2` · 为后台 `sideJobs` 配置轻量直连 HTTP `helper` 模型 + 设 `OMB_BACKGROUND_TEXT_MAX=1` + 评估关闭自动 `skillReview`**：
   - 彻底终结 `memory-upkeep` 与 `skill-review` 在回合后静默拉起完整 `antigravity-acp` 二进制进程（立消 43.6% 后台无效会话、释放峰值 `0.8–1.5 GB` 内存并阻断宽泛大技能自动繁殖）。
3. **`P0-3` · 强化单回合并行工具批处理与减少碎步 MCP 轮询纪律**：
   - 将独立文件读取、搜索与校验合并为同回合单批并发调用，避免为查小状态反复碎步调 `mcp_agents_*`（每少绕 10 步即省 `2–3.5 分钟` 模型再思考 + `11s` 云端安全审查税）。
4. **`P0-4` · 部门技能白名单止血 + 内置技能触发词收窄 + 历史任务工作区冷归档**：
   - 落盘 `skill-state/<botId>/imported-skills.json` 关停小红书/社媒等错配导入技能并显式绑定 2–4 项核心技能；收窄 `openmausbot-docs`（删裸词 `"openmausbot"` / `"approval level"`）与 `data-dashboards`（删裸词 `"chart"` / `"a page"` / `"prototype"`）触发词；经用户确认后归档拓维等已结题 `task-workspaces` 重复构建树（立省 **`~20 GB`** 磁盘，将分区水位从 `84%` 告警线压回 `<79%`）。
5. **`P0-5` · 运行时环境变量调优**：开启 `OMB_OWN_MCP_HTTP=1`；配合空闲回收将 `OMB_IDLE_ENGINES_MAX` 调至 `12–16`。

### 5.2 Tier 2 · 短期隔离仓微创止血补丁（各 `< 90` 行，精准补齐 `16-T1` 盲区）

| 补丁编号 | 靶点文件与微创改造内容 | 直击根因 | 预期单项收益 |
| :---: | :--- | :---: | :--- |
| **`P1-1`** | `src/state/live-reply.ts:62,182-186`、`turn-status.ts:40`、`GroupView.tsx:325`：**汉字与中文标点即时释放显示**（仅暂扣尾部疑似 ASCII 密钥）+ 流式通知 `rAF` 合并 + `GroupView` 补 `memo` 与 `useStoreSelector` | Top 5 / Top 12 | **100% 消除中文流式 `3–12s`“假死—蹦段”** 与跨 Bot 房间全树级联重绘 |
| **`P1-2`** | `connector-proxy.js:109,126`、`turn-mcp.js:95`、`acp/core.js:802`：无已连应用或缓存未就绪时**零等待毫秒级返回兜底工具**（转后台探活）；解耦按轮轮换 Token 与结构性 `mcpTopologyKey`，避免误触发 `PATCH-025` 重启 | Top 6 | 冷握手由 **`5.24s` 降至 `~1.1s`**，单聊热复用率恢复 **`> 80%`** |
| **`P1-3`** | `server/checkpoints.js:24-104,183`：`EXCLUDES` 补入 `*.sqlite-wal`、`*.db-wal`、`*.bin`、`*.jsonl`、`*.stdout`、`*.pdf`、`.lake/`、`release/` 及 `>5MB` 大文件；按 `cwdHash` 共享 Git 对象池，只读 `consult` 轮免快照 | Top 10 | 消除新 Bot **`73.7s` 冻结**，常规 `checkpoint` 降至 **`< 0.08s`**，立省 **`~9.3 GiB`** 磁盘 |
| **`P1-4`** | `server/context-budget.js:15,21`：恢复接纳 ACP `"meter"` 读数，并在 `1M×0.8` 外增设 **`140k tokens` 性能软压缩水位**（触发零 LLM 写遮蔽归约或轻量 `helper` 摘要） | Top 4 | 将常态窗口锁在 `<120k` 甜点区，`carbon:high` 单步 `21s → 10.8s`（长轮省 **`2–5 分钟`**） |
| **`P1-5`** | `mascot-clock.ts`、`app-store.ts`、`lazy-screens.tsx`、`chat-snapshot.ts`：非焦点窗口暂停 SVG `rAF` 与流光动画；`WorkspaceExplorer` 懒加载分包；首屏非激活线程仅传末条摘要；补闲置 ACP `15m` Reaper | Top 7 / Top 12 | 前台空闲渲染器 CPU **`42% → <5%`**，释放 **`2.5–3.5 GB` RAM**，压平启动 `19.42s` 尾延迟 |
| **`P1-6`** | `index.js:8323,10421`、`skill-fit.js:13`、`native-skills.js:86`、`turn-timings.js:200`：剥离系统信封后按词边界匹配内置技能；补中文 2-gram 分词；扫描根级 `"skills"`；校准 `held` 与 `behind-turn` 埋点 | Top 11 + 埋点 | 根除信封自激误注、中文技能 `87.5%` 空检绕路与工作台百次手工探路 |

### 5.3 Tier 3 · 中长期架构收敛（合流 `docs/16-T1`、`T2` 与隔离仓函子插件体系）

1. **波次一（`PATCH-006` · 常驻相对商与分叶水位）**：落地共同契约 $\mathbf{CtxIR}$ 与 $\Sigma_0 \prec \Sigma_1 \prec \Sigma_2$ 有类型叶子 SHA-256 水位（根除热续接 `84.4%` `volatile` 滚雪球重发）；落地房间复合纤维键 $D_0 = (\mathrm{instanceId}, \mathrm{threadId}, \mathrm{botId}, \mathrm{boxAudienceKey})$ 与 ACP `shareProcess`（终结房间 `89.3%` 互踢冷重启，首步缓存命中率 `0% → >80%`）；内联 HTTP MCP 门控（融合隔离仓 `PATCH-003..005` `L_MCP_HOST`）并解锁 `UniversalToolBridge`（冷启 MCP Schema `55–82 KB → <20 KB`，恢复完整参数描述）。
2. **波次二（`PATCH-007` · 双态射非退化压缩与枢纽只读并发解锁）**：落地写遮蔽商 $q_{\mathrm{shadow}}$ + 单代封存纪元树 `CompactionTopologyV1`；**在 `runtime.js` 与 `room-member-lock.js` 中为枢纽 Bot 解锁有界只读咨询（`consult`）并发槽位与非冲突房间车道并发**，从根源拔除 18–45 分钟队头阻塞。
3. **波次三（`PATCH-008` + `T2` 前端商空间分页）**：落地跨 CLI 迁移胶囊 `PCC/v1`、出站保活探测、`180ms` `t1.delta` 宿主流聚帧，以及 `T2` `TranscriptQuotientHints`（将 `91.23%` 工具 `activity` 行折叠为商单元后再计入视口与切页配额）。

---

## 六、评测监控契约与未验证边界声明

1. **零重造评测与受控监控接线**：后续进入隔离沙箱实施优化时，统一采用 [`optimization_spec.py`](../../../信息系统/插件/信息处理核/scripts/experiments/optimization_spec.py)（`engineering-optimization/1` 四栏参照表：放行目标 `cold_handshake_p50 <= 1.5s`、`turn_ttft_p50 <= 6.5s`、`turn_total_p50 <= 95s`、`multihop_root_p50 <= 480s`、`checkpoint_p90 <= 200ms`、`cjk_stall_ratio <= 0.01`、`sidejob_acp_spawns == 0`）与 `~/.local/bin/dev-run-monitor`（`agent-monitor-snapshot/1` 三维同维一票受控中止，详见 [`05-精简报告 §5`](speed-diagnosis/05-精简-端到端耗时账本与ROI优化矩阵.md)）。
2. **尚未经本轮实跑验证的边界（What Stays Unverified）**：
   - 本轮严格遵守「100% 只读诊断、不改线上代码与配置」约束，因此 Tier 1～Tier 3 各项改造上线后的**真实净提速组合倍率与模型降档后的跨任务盲测质量等价性**，尚待用户拍板进入实施阶段后在隔离沙箱通过 `optimization_spec.py` 四栏实跑验证；
   - §3.2 所列 `S1–S4` 四项亚秒级/探针内嵌项（超大线程冷 `JSON.parse`、前台长会话每步多重 $O(N)$ 派生、千文件目录串行 `stat`、`net_ttft` 内 Prefill 与首步隐藏思考拆分）尚待在隔离沙箱挂载细粒度探针与 Chromium Trace 复验。
