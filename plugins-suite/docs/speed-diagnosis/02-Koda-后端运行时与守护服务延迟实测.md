# 02 · 后端运行时与守护服务延迟实测报告（Lane 2 · Koda）

- **排查专员**：Koda（OpenMausBot 后端与守护服务维护专员 · 后勤）
- **排查时间**：2026-11-29 18:41–18:56（Asia/Shanghai，UTC+08:00）
- **排查对象**：本机线上真实运行的 `/Applications/OpenMausBot.app`（`v0.1.181-patchset-001-032` 宿主 + 运行中服务端 `v0.1.181-hotupdate-032`，与当前激活 `hotupdate-036` 共享同一服务端 SHA-256 `84b8a53b...`）及 `~/.openmausbot/` 一手权威遥测
- **安全与只读声明**：全程 **100% 只读实证**；所有 SQLite 数据库均通过 `file:...?mode=ro` 只读 URI 访问，Git 影子库探查均带 `--no-optional-locks`；零修改 `/Applications/OpenMausBot.app`、`openmausbot-src/` 或 `~/.openmausbot/` 业务文件；零杀进程或重启服务；零摘录任何密钥或凭据。

---

## 一、执行摘要与核心发现分级总表

### 1.1 一句话后端诊断结论

从后端运行时、MCP 代理链、SQLite 存储、影子快照到本机守护与网络出口的全链路实测表明：**后端本地基础设施本身（Loopback HTTP `1.22 ms`、SQLite 常规读 `P50 = 0.25 ms`、本地守护进程零幽灵抢占）并非吞吐瓶颈；真正拖慢后端交互与长任务稳定性的，是五项已被实测锁定的「跨网同步阻塞 × 进程重复派生 × 未排除大目录全量快照 × 代理链路静默挂死」叠加效应**：

| 编号 | 后端实测慢因 / 排雷项 | 核心实测定量证据（样本量与分位数） | 证据等级 |
| :-: | :--- | :--- | :---: |
| **B1** | **`connector-proxy.js` 每次冷会话阻塞 `4.05 s`（解释冷握手 `P50 = 5.30 s` 的 76%）** | 10/10 存活 `antigravity acp` 均派生 `connector-proxy.js`；其向 `/api/internal/connectors/mcp` 转发远端 Composio 发现请求时，固定经历 `initialize` `1,000 ms` + `tools/list` `3,000 ms` 超时退回兜底列表（沙箱复现实测 **`4,050.3 ms`**），叠加 `PATCH-025` 高冷握手率（87.1%），每轮白等 >4 秒 | **`【实测已证实】`** |
| **B2** | **MCP 单次调用存在 `~1.0–1.4 s` 地板延迟（Antigravity `sir_flash_lite` 远端安全模型同步拦截）** | 全量 `events/*.ndjson`（N = 18,692 次工具调用）中，`builtin:update_steps` `P50 = 6.0 ms`、`file_ops` `P50 = 11.0 ms`，而走本地 `1.22 ms` HTTP 的 `mcp:agents`（N=1,691）**`P50 = 1,245.0 ms`、`P90 = 2,193.0 ms`**；实测因 `agy` 将一切 MCP 工具判为 `unsupported_tool` 并经 `7892` 代理同步调用云端 `sir_flash_lite` 审查（单次 `+1.05~1.12 s`） | **`【实测已证实】`** |
| **B3** | **`checkpoints/` 影子 Git 占 `setup.total` 的 `92.76%`（P50 `1.13 s`、Max `73.67 s`、磁盘冗余 `10.52 GiB`）** | `setup.checkpoint`（N=351）累计 `611.23 s`；`EXCLUDES` 漏排 `.bin`/`.jsonl`/`.sqlite-wal`/`.stdout`/`.pdf`/无后缀二进制，致《信息处理核》单库追踪 **55,980 文件 / 2.93 GiB** 且按 `botId` 重复克隆 **10 份（9.31 GiB）**，首轮打包耗 **73.61–73.67 s**，后续每轮 `ls-files` + `caseRenamed` + `git add -A` 耗 **1.3–8.9 s** | **`【实测已证实】`** |
| **B4** | **外层 `retries=0` 掩盖的底层网络停滞与 `rpc_error` 废功（损失 `14,083 s ≈ 3.91 h` + 442 次模型等待告警）** | `perf-timings.json` 外层 `retries=0`，但 `stop=rpc_error`（22 轮）白耗 **`11,942.9 s`**（含 7 轮 Gemini 静默 15 分钟看门狗强杀 `~6,300 s`、8 次 `oauth2.googleapis.com:443` 经樱花云 `7892` 代理重试耗尽），`exit_before_result`（16 轮）白耗 **`2,140.4 s`**（含 `codex` 9 次死于本地 `cc-switch` 代理） | **`【实测已证实】`** |
| **B5** | **`local-computer-proxy.js -> cua-driver` 三级跳进程链与 `codex/claude` 未开 `OWN_MCP_HTTP`** | 每个挂载桌面的 `agy acp` 额外常驻 2 个子进程（`Helper` `~53 MB` + `cua-driver mcp` `~11 MB`）并每步回调 `/api/internal/computer/journal`；`OMB_OWN_MCP_HTTP` 默认关闭致非 ACP 引擎全走 stdio 代理进程 | **`【实测已证实】`** |
| **B6** | **破案 Lane 1 移交的 9 例 `dispatch` 纯等待尖峰（`13.81 s–58.46 s`）：实为 `channel-queue` 同线程追问排队误标** | 逐笔比对 `messages.db` 毫秒级时间戳证实：9/9 例全系上一轮未结束时用户发出追问，前轮 `bot/digest` 落库后 **`68 ms–1.2 s`** 新轮即刻启动；因 `turn-timings.js:200,253` 先删 `live` 后入库排空消息，将 `behind-turn` 误标为 `dispatch` | **`【实测已证实】`** |
| **B7** | **SQLite `messages.db`（117 MiB + 4.56 MiB WAL）/ `runtime.db`（6.38 MiB + 4.01 MiB WAL）锁争用与 FTS5 开销** | 只读实测 177 个线程 SQL 拉取 `P50 = 0.25 ms`、FTS5 检索 `0.02–2.16 ms`、`runtime.db` 活委派查询 `P50 = 0.09 ms`；仅超大线程（5,943 行 / 9.78 MiB）冷加载同步 `JSON.parse` 耗 `34.2 ms`、`writeFollowups` 切 `synchronous=FULL` 有微秒～毫秒级同步刷盘 | **`【体感错觉/次要因素】`**（超大线程冷解析属 **`【高度疑似待压测】`**） |
| **B8** | **本地开发守护服务（`probe-site` / `math-service` / `17790` 工作台）与桌面启动耗时** | `probe-site`、`math-service`、`anima-env` 及 `127.0.0.1:17790` 当前均处于停机态（**0 进程、0 资源占用**）；桌面常规热启动 `windowShown` `P50 = 1.40 s`，仅 3 次 macOS Keychain 授权阻塞（`9.4–24.0 s`）与大线程首屏渲染长任务（`19.42 s`）拉高尾部 | **`【体感错觉/次要因素】`** |

---

## 二、`perf-timings.json` 与 `launch-timings.json` 全量遥测拆解

### 2.1 `perf-timings.json` 全量 723 轮按引擎与按阶段分位数总表（`【实测已证实】`）

截至采样时刻（`2026-11-29 18:45:26 CST`），`~/.openmausbot/perf-timings.json` 的 `ring` 缓冲区共记录 **N = 723 轮**（时间跨度 `2026-11-24 18:06:25` 至 `2026-11-29 18:45:26 CST`，累计回合内墙钟总时长 **`294,378.95 s` = `81.77 小时`**）。经核对 `server/perf/turn-timings.js:22-24, 135-145`，回合互斥分解恒满足 `ms.total = ms.model + ms.tool + ms.person + ms.resource + ms.retry`（本次全量样本中 `resource = 0`、`retry = 0`），而 `ms.handshake` 与 `ms.ttft` 为内嵌于首段 `ms.model` 的里程碑偏移，`ms.queue` 为 `turn.started` 之前的独立前置等待：

| 引擎切面 / 阶段指标 | 有效轮次 N（`>0` 轮次） | 累计耗时（s） | 占对应 `total` 比 | 均值（s） | P50（s） | P90（s） | P99（s） | Max（s） |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **全引擎汇总 · `ms.total`** | 723（723） | **294,378.95** | **100.00%** | 407.16 | **237.17** | **995.25** | 2,157.19 | 3,735.30 |
| ├─ `ms.model`（模型思考+生成） | 723（723） | **242,547.79** | **82.39%** | 335.47 | **179.13** | **839.02** | 1,949.13 | 2,646.05 |
| ├─ `ms.tool`（有工具轮口径 / 全量口径） | 647 / 723 | **51,824.08** | **17.60%** | 80.10 / 71.68 | **18.73 / 14.77** | 239.39 / 231.51 | 732.41 / 698.20 | 1,847.59 |
| ├─ `ms.person`（权限/卡片等待） | 520 / 723 | 7.08 | 0.002% | 0.01 | 0.01 | 0.03 | 0.07 | 0.11 |
| ├─ *内嵌里程碑* `ms.handshake` | 697（639） | 3,275.03 | *1.11%* | 4.70 | **4.95** | **7.82** | 26.69 | **95.31** |
| ├─ *内嵌里程碑* `ms.ttft` | 681（681） | 12,156.76 | *4.13%* | 17.85 | **13.40** | **25.91** | 105.80 | 360.75 |
| └─ *前置独立* `ms.queue`（有记录 / 全量） | 351 / 723 | 642.34 | *(0.22%)* | 1.83 / 0.89 | **0.13 / 0.00** | 1.96 / 1.31 | **53.46 / 20.25** | **73.79** |
| **`antigravityAgent` · `ms.total`** | **649（649）** | **289,482.62** | **100.00%** | **446.04** | **284.23** | **1,036.10** | **2,230.58** | **3,735.30** |
| ├─ `ms.model` | 649（649） | 238,393.49 | **82.35%** | 367.32 | **232.33** | 866.83 | 1,965.38 | 2,646.05 |
| ├─ `ms.tool`（有工具轮 / 全量） | 588 / 649 | 51,082.04 | **17.65%** | 86.87 / 78.71 | **22.80 / 17.89** | 248.40 / 238.65 | 771.08 / 731.33 | 1,847.59 |
| ├─ *内嵌* `ms.handshake` | 632（574） | 3,233.69 | *1.12%* | 5.12 | **5.30** | **7.99** | 26.70 | 95.31 |
| ├─ *内嵌* `ms.ttft` | 620（620） | 11,040.21 | *3.81%* | 17.81 | **13.88** | **26.89** | 102.95 | 170.69 |
| └─ *前置* `ms.queue`（有记录） | 294（294） | 561.92 | *(0.19%)* | 1.91 | 0.17 | 2.02 | **52.47** | 58.50 |
| **`codex` · `ms.total`** | **73（73）** | **4,891.43** | **100.00%** | **67.01** | **32.87** | **144.50** | **437.03** | **437.54** |
| ├─ `ms.model` | 73（73） | 4,149.39 | **84.83%** | 56.84 | **31.51** | 136.72 | 274.52 | 437.52 |
| ├─ `ms.tool`（有工具轮 / 全量） | 59 / 73 | 742.04 | **15.17%** | 12.58 / 10.16 | **0.10 / 0.07** | 11.00 / 6.84 | 265.87 / 251.32 | 326.17 |
| ├─ *内嵌* `ms.handshake` | 64（64） | 36.98 | *0.76%* | 0.58 | **0.44** | **1.02** | 1.21 | 1.22 |
| ├─ *内嵌* `ms.ttft` | 61（61） | 1,116.56 | *22.83%* | 18.30 | **10.45** | **16.05** | 194.38 | 360.75 |
| └─ *前置* `ms.queue`（有记录） | 56（56） | 80.12 | *(1.64%)* | 1.43 | 0.07 | 0.12 | 34.52 | **73.79** |
| **`claudeAgent` · `ms.total`** | 1（1） | 4.91 | 100.00% | 4.91 | 4.91 | 4.91 | 4.91 | 4.91 |

- **异常终止损耗（非 `ok` 轮次共 47 轮，占 6.5%，白白吞噬 `14,393.6 s ≈ 4.00 小时`）**：
  - `rpc_error` **22 轮**（100% 发生在 `antigravityAgent`），累计耗费 **`11,942.9 s`（3.32 小时）**；
  - `exit_before_result` **16 轮**（`codex` 9 轮、`antigravityAgent` 7 轮），累计耗费 **`2,140.4 s`（35.7 分钟）**；
  - `interrupted` **7 轮**（`299.1 s`）、`auth_required` **1 轮**（`6.3 s`）、`other` **1 轮**（`claudeAgent` 余额不足，`4.9 s`）。

### 2.2 `setup` 前置准备链路 15 子项拆解与 `queueWhy` 队列尖峰破案（`【实测已证实】`）

全量 723 轮中共有 **618 轮**携带 `setup` 计时（`server/perf/setup-steps.js:14-44`，仅记录 `>= 1 ms` 的子项；房间广播等非直通路径无独立 `setup`），累计 `setup.total = 658.96 s`：

| `setup` 子阶段 | 出现轮数 N | 累计耗时（s） | **占 `setup.total` 比** | 均值（s） | P50（s） | P90（s） | P99（s） | Max（s） |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`setup.total`（全部准备链路）** | 618 | **658.96** | **100.00%** | 1.07 | 0.21 | 2.03 | 7.26 | **73.76** |
| **`setup.checkpoint`（项目影子快照）** | **351** | **611.23** | **92.76%** | **1.74** | **1.13** | **2.53** | **8.53** | **73.67** |
| `setup.workspace`（工作区与技能目录） | 618 | 9.06 | 1.38% | 0.01 | 0.01 | 0.02 | 0.04 | 0.08 |
| `setup.sync`（其余同步片段） | 618 | 8.49 | 1.29% | 0.01 | 0.01 | 0.04 | 0.10 | 0.20 |
| `setup.browser`（内置浏览器准备） | 332 | 8.40 | 1.27% | 0.03 | 0.00 | 0.06 | 0.41 | 0.75 |
| `setup.prompt`（系统提示词拼装） | 618 | 8.12 | 1.23% | 0.01 | 0.01 | 0.02 | 0.05 | 0.08 |
| `setup.apps`（已连接应用列表拉取） | 205 | 6.42 | 0.97% | 0.03 | 0.00 | 0.00 | **1.43** | **3.00** |
| `setup.handoff` / `localVm` / `context` / `mcp` / `compact` 等 8 项 | 15–578 | 7.24 | 1.10% | ≤0.05 | ≤0.02 | ≤0.18 | ≤0.20 | 0.20 |

- **`queueWhy` 分布与 9 例 `pure_q > 10 s`（`13.81 s–58.46 s`）`dispatch` 尖峰真因破案（`【实测已证实】`）**：
  - 723 轮中 `queueWhy` 仅出现 `dispatch`（351 轮，占 48.5%，累计 `642.34 s`）与 `null`（372 轮，主要为 Bot 委派或自动化触发，`turn-timings.js:24, 250` 的 `PERSON_MESSAGE` 过滤掉了非真人消息），`retries > 0` 与 `backoffMs > 0` 均为 **0**。
  - 针对 Lane 1（拓维）留待排查的 **扣除 `setup.total` 后仍有 `13.81 s–58.46 s` 纯等待的 9 例 `dispatch` 尖峰**（如 `turn=e92cf6d3` `58.46 s`、`29628718` `55.85 s`、`fc1e51b4` `54.54 s`、`37e23c78` `51.18 s`、`8ffcb246` `41.59 s`），只读核查 `messages.db` 同线程毫秒级时序后 **100% 破案**：
    - 全部 9 例均发生在**用户在同线程上一轮运行途中追加发送新消息**（由 `server/channel-queue.js` 暂存 `chat_followups`）；
    - 例如 `turn=e92cf6d3`（线程 `a06fad42`）：用户在 `15:34:43.266` 发送追问时上一轮 `34b2d00a` 正在执行，直至 `15:35:41.626` 上一轮写入 `bot/digest` 结束，`15:35:41.632` 队列排空写入追问消息，`15:35:41.769`（仅隔 **`137 ms`**）新轮次即启动；又如 `turn=8ffcb246`（线程 `365a1f97`）：上一轮 `0d8e3522` 于 `18:19:30.688` 结束，`18:19:30.698` 追问入库，**`68 ms`** 后（`18:19:30.766`）新轮即启动；
    - **埋点误标源码根因**：`server/perf/turn-timings.js:199-201` 在上一轮 `turn.completed` 时立即执行 `live.delete(event.threadId)`；紧接着 `channel-queue` 排空追问并调用 `noteMessage()`（L243–254）时，用原始发送时间 `message.at` 计算等待起点，但此时 `live.has(threadId)` **已变为 `false`**，导致 `waiting.behind = false`，在 L108 `waiting.behind ? "behind-turn" : "dispatch"` 中被全部误标为 `"dispatch"`！即服务端实际调度延迟仅 **`68–200 ms`**，并非内存准入卡死。

### 2.3 `perf-timings.json` `day` 16 个小时桶全量解码（`【实测已证实】`）

按 `server/perf/day-ledger.js:9-18` 与 `phases.js:13-17` 对数桶边界解码最近 24 小时内的 **16 个活跃小时桶**（`2026-11-28 22:00` 至 `2026-11-29 18:00 CST`）：

- **24 小时汇总**：共完成 **113 轮**（`failed = 0`、`failovers = 0`、`limits = {}`、`retries = 0`），其中活跃耗时 `> 1 分钟` 达 **100 轮（88.5%）**、`> 5 分钟` 达 **62 轮（54.9%）**、`> 15 分钟` 达 **20 轮（17.7%）**！
- **峰值时段特征**：`11-29 02:00–03:00`（36 轮，工具调用 1,142 次）与 `11-29 16:00–18:00`（37 轮，工具调用 1,496 次，`total` P50 达 `450–1,200 s`、Max `2,574.7 s`）期间，每个活跃小时桶的 `handshake` 桶分位 P50 均锁定在 **`5.00 s–7.95 s`**、`ttft` P50 锁定在 **`15.0 s–20.0 s`**，与 `ring` 精确分位数完全吻合。

### 2.4 `launch-timings.json` 18 次桌面启动全阶段分位数（`【实测已证实】`）

解析 `~/.openmausbot/launch-timings.json` 全部 **18 次启动**（`2026-11-24 18:04` 至 `2026-11-29 04:35 CST`，涵盖 Bot 数从 1 增至 33、线程数从 1 增至 179）：

| 启动阶段指标（单位：s） | 全量（N=18）均值 / P50 / P90 / Max | `v0.1.181`（N=13）P50 / P90 / Max | 冷启动 `cold=true`（N=5）P50 / Max | 剔除钥匙串阻塞（N=15）P50 / P90 |
| :--- | :---: | :---: | :---: | :---: |
| `ms.codeStart`（主进程入口） | 2.05 / **0.40** / 4.72 / 12.53 | **0.21** / 3.11 / 3.74 | 1.17 / 12.53 | **0.21** / 4.96 |
| `spans.keychain`（钥匙串读取） | 2.42 / **0.04** / **9.48** / **24.02** | **0.04** / **9.54** / **24.02** | 0.05 / 0.10 | **0.03** / 0.05 |
| `spans.serverBoot`（Node 服务引导） | 0.80 / **0.50** / 1.27 / 4.37 | **0.48** / 0.69 / 2.12 | 0.71 / 2.12 | **0.48** / 1.63 |
| `ms.serverReady`（后端就绪） | 6.10 / **1.76** / 15.17 / 27.58 | **1.29** / 14.01 / 27.58 | 2.54 / 17.58 | **1.13** / 8.93 |
| `ms.windowShown`（首窗显示） | 6.42 / **2.13** / 15.47 / 27.84 | **1.55** / 14.26 / 27.84 | 2.80 / 18.01 | **1.40** / 9.18 |
| `ms.chatDrawn`（会话绘制完成） | 7.23 / **3.12** / 16.57 / 28.49 | **2.61** / 14.66 / 28.49 | 5.93 / 19.35 | **1.92** / 9.98 |
| `ms.lastLongTaskEnd`（主线程长任务结束） | 8.43 / **4.42** / **19.41** / 28.49 | **3.12** / **18.49** / 28.49 | **9.09** / **19.42** | **2.80** / **16.77** |

- **启动慢点归因**：① 常规无弹窗启动极快（`serverBoot` P50 仅 `0.48 s`，`windowShown` P50 仅 `1.40 s`）；② 3 次 >13s 的异常慢启动（`14.14 s`、`14.78 s`、`28.49 s`）100% 由 `spans.keychain` 等待 macOS Keychain 响应（`9.44 s`、`9.56 s`、`24.02 s`）所致；③ 随规模扩至 33 Bots / 179 Threads，最新一次启动（`11-29 04:35`）虽 `windowShown = 1.40 s`，但渲染器 `lastLongTaskEnd` 拖至 **`19.42 s`**，且服务端启动期派生了 **35 个探测子进程**（`other` 7 次 `5.11 s`、`codex` 4 次 `3.62 s`、`which` 3 次 `0.76 s`、`ps` 18 次 `0.72 s`）。

---

## 三、MCP Server 与 stdio / HTTP 代理进程链全链路实测

### 3.1 线上 MCP 挂载拓扑与进程树实况（`【实测已证实】`）

审阅线上 `server/drivers/turn-mcp.js`（L14–118）、`server/drivers/own-mcp-http.js`（L14–78）、`server/routes/own-mcp-http.js`（L32–126）、`server/composio.js`（L136–231）、`connector-proxy.js`（L33, L109–134）与 `local-computer-proxy.js`（L117–190），结合 `config.json`（`mcpServers` 中配置的 `figma`、`storybook`、`mrw`、`computer-use`、`buzz`、`node_repl` 共 **6 个外部自定义 MCP 全部处于 `enabled: false`**）及实时进程树采样，当前各引擎真实挂载路径如下：

1. **`antigravityAgent`（半 HTTP + 半 stdio 混合态）**：
   - `server/drivers/antigravity.js:167-169` 配置 `ownMcpOverHttp: "advertised", takesUnadvertisedHttpMcp: antigravityCliTakesHttpMcp`；在 `turn-mcp.js:79-100` 中，仅匹配 `agents-proxy` 与 `harness-mcp-proxy`（`browser`、`data`、`email`、`device`）的服务被转换为直连本地 `http://127.0.0.1:8799/api/internal/mcp/{kind}`（实测本地 Loopback HTTP 延迟仅 **`1.22 ms`**）。
   - **两处漏网的常驻 stdio 代理子进程链（每个活跃 `antigravity acp` 必挂 1～3 个子进程）**：
     - **`composio` 代理链**：`composio.js:153-169` 固定挂载 `OpenMausBot Helper .../connector-proxy.js`（`L83` 正则未包含 `connector-proxy`），本机采样 **10/10（100%）** 存活的 `antigravity acp` 实例均挂有 1 个 `connector-proxy.js` 子进程（单进程常驻 RSS **`55.6–56.7 MB`**，合计 ~`560 MB`）。
     - **`computer` 三级跳代理链**：挂载宿主机桌面时使用 `local-computer-proxy.js`（而非 `harness-mcp-proxy computer`），派生 `OpenMausBot Helper --experimental-strip-types local-computer-proxy.js`（RSS **`52.1–53.3 MB`**）→ 再派生 `cua-driver mcp --embedded --socket /var/folders/.../cua-omb-8429.sock`（RSS **`11.3 MB`**）→ 经 Unix Socket 桥接主守护 `cua-driver serve --embedded`（PID `8439`，RSS `33.6 MB`），且每次 `tools/call` 前后还需向 `http://127.0.0.1:8799/api/internal/computer/...` 发起同步门控校验（`createGateInterceptor`，L123–125）与日志回传（`createJournalTap`，L118–120，超时 1s）。
2. **`codex` 与 `claudeAgent`（全 stdio 态）**：
   - `server/drivers/own-mcp-http.js:14-19` 中 `OWN_MCP_HTTP_ENV = "OMB_OWN_MCP_HTTP"` 默认未开启（`ownMcpHttpEnabled` 返回 `false`），因此非 ACP 引擎对 `agents`、`browser`、`data` 等自有服务仍全量派生 Node stdio 代理（或经 `mcp-gate.js` 再包一层进程）。

### 3.2 关键根因发现一：`connector-proxy.js` 每次冷会话确定性超时 `4.05 s`（`【实测已证实】`）

- **源码级超时链路锁定**：
  1. `composio.js:159, 171-212` 将 `OMB_CONNECTOR_UPSTREAM_URL` 指向本地 `http://127.0.0.1:8799/api/internal/connectors/mcp`，后者在 `relayMcp()` 中经本机代理（`127.0.0.1:7892`）向远端 Composio 服务（`broker.url/v1/mcp` 或 `backend.composio.dev`）发起 HTTPS POST（实测仅对 `https://backend.composio.dev/` 发空 `HEAD` 即耗时 **`1,611.9 ms`**）。
  2. 在 `connector-proxy.js:109, 126-130` 中定义了两段硬编码同步阻塞预算：
     - 收到 MCP `initialize` 时（L129）：`await relay(message, INITIALIZE_RELAY_TIMEOUT_MS)`，其中 **`INITIALIZE_RELAY_TIMEOUT_MS = 1_000`（1.0 秒）**，超时吞掉异常后返回本地握手响应；
     - 紧接着收到 MCP `tools/list` 时（L126–129）：`deadline = Date.now() + TOOLS_LIST_BUDGET_MS`（**`TOOLS_LIST_BUDGET_MS = 3_000` = 3.0 秒**，最多重试 2 次、间隔 `500 ms`），超时后降级返回带提示语 `"(The connected-apps service did not answer when this session started; if a call fails, try it again shortly.)"`（L33）的 4 个兜底元工具 `DISCOVERY_FALLBACK_TOOLS`！
- **只读隔离基准实测对照**：

| MCP 代理探针场景（本机 Apple M4 实测） | 实测耗时（均值 / P50） | 结果与证据说明 |
| :--- | :---: | :--- |
| `OpenMausBot Helper`（`ELECTRON_RUN_AS_NODE=1 -e ""`）纯冷拉起 | `47.9 ms` / **`48.0 ms`** | Node 子进程基础派生底噪极低 |
| `OpenMausBot Helper --experimental-strip-types -e ""` 冷拉起 | `46.0 ms` / **`45.9 ms`** | TS 类型剥离标志无显著启动惩罚 |
| `connector-proxy.js`（无远端 `UPSTREAM`，纯本地 `init` + `tools/list`） | `48.9 ms` / **`48.5 ms`** | 本地 JSON-RPC 序列化与 Schema 裁剪极快 |
| **`connector-proxy.js`（远端静默未响应，复现线上真实路径）** | **`4,050.3 ms`**（`init` `1,047.6 ms` + `list` `3,002.6 ms`） | **100% 复现线上会话真实注入的 `did not answer when this session started` 兜底工具声明** |

- **对首字延迟（`ms.handshake`）的放大效应**：
  - 本次排查会话自身挂载的 `composio` 工具描述末尾即带有该精确兜底文案，证实线上每次冷启动 `antigravity acp` 均实打实撞上这 **`4.05 s`** 超时（加上 `agy acp` 自身初始化 ~`1.1 s`，精确吻合 `perf-timings.json` 中 `antigravityAgent` `ms.handshake` **`P50 = 5.30 s`**，而无此阻塞或长驻 app-server 的 `codex` `ms.handshake` P50 仅 **`0.44 s`**）；
  - 结合 Lane 1 证实的 `PATCH-025` 将全量冷握手率推高至 **82.9%～87.1%**，哪怕用户**未连接任何邮箱或第三方应用**（`No mailbox is connected`），几乎每一轮对话开头都要为 `connector-proxy.js` 白白空等 **4 秒以上**！

### 3.3 关键根因发现二：单次 MCP 调用 `~1.0–1.4 s` 地板延迟（`【实测已证实】`）

在 `perf-timings.json` 中，`turn-timings.js` 将绝大多数工具归入粗粒度 `kind = "tool"`（17,956 次）。为精确定位 MCP 与原生工具的真实往返开销，只读全量解析 `~/.openmausbot/events/*.ndjson`（173 个事件流文件，精确配对 `item.started` → `item.completed` 的 `createdAt` 时间戳，共 **N = 18,692 次工具调用**，累计工具墙钟 `113,647.0 s`）：

| 工具/MCP 类别（`events/*.ndjson` 实测） | 调用次数 N（占比） | 失败次数 | 累计耗时（s） | 均值 | **P50** | **P90** | **P99** | Max |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `builtin:file_ops`（读写编辑文件） | 10,917（58.4%） | 345 | 62,809.2 s | 5,753 ms | **`11.0 ms`** | 1,628 ms | 161.9 s | 1,102.0 s |
| `builtin:shell_cmd` / `shell_or_other` | 4,854（26.0%） | 88 | 43,576.6 s | 8,977 ms | **`1,580 ms`** | 16,420 ms | 148.5 s | 1,818.1 s |
| **`mcp:agents`（本地 HTTP `127.0.0.1:8799`）** | **1,691（9.0%）** | **174** | **2,813.1 s** | **1,664 ms** | **`1,245.0 ms`** | **`2,193.0 ms`** | **8.21 s** | **17.78 s** |
| `builtin:update_steps` | 683（3.7%） | 0 | 7.0 s | 10.3 ms | **`6.0 ms`** | 28.0 ms | 59.7 ms | 0.08 s |
| `builtin:manage_task` | 347（1.9%） | 14 | 50.5 s | 145 ms | **`9.0 ms`** | 386 ms | 1.61 s | 2.15 s |
| **`mcp:browser`（本地 HTTP `agent-browser`）** | **95（0.5%）** | 8 | 357.8 s | 3,766 ms | **`1,110.0 ms`** | 5,757 ms | 34.70 s | 105.16 s |
| `builtin:search_web` | 45（0.2%） | 8 | 3,554.2 s | 78,981 ms | **`59,368 ms`** | 163.6 s | 200.3 s | 205.21 s |
| **`mcp:computer`（`local-computer-proxy`）** | **7（0.04%）** | 2 | 10.5 s | 1,505 ms | **`1,143.0 ms`** | 2,298 ms | 2.68 s | 2.72 s |

- **反常现象穿透（为什么查本地内存/SQLite 仅需 `< 2 ms` 的 `mcp_agents_*` 工具，单次调用 P50 全部超过 `1,000 ms`？）**：
  - 细分高频 `mcp:agents` 工具：`mcp_agents_session_search`（N=488）`P50 = 1,028.0 ms`（而直接查 `messages_fts` 仅 `0.04–2.16 ms`！）、`mcp_agents_trigger_info`（N=96）`P50 = 1,063.5 ms`、`mcp_agents_list_rooms`（N=61）`P50 = 1,094.0 ms`、`mcp_agents_list_threads`（N=126）`P50 = 1,187.5 ms`、`mcp_agents_coordinate_bots`（N=203）`P50 = 1,448.0 ms`；
  - 核查 OpenMausBot 侧权限审批事件 `request.opened → request.resolved`（N = 13,580）：在 Full Access 下均值仅 **`0.59 ms`**（`P50 = 1.0 ms`、`P99 = 2.0 ms`），排除宿主侧门控延迟；
  - **真因锁定**：`antigravity` 二进制内置工具安全监控器（`agy_tool_safety`）对内置工具（如 `update_steps`、`read_file`）在 `~15 µs` 内判定 `allowed_tool` 并跳过二次审查（故 `P50 = 6–11 ms`）；但对**所有外部 MCP 工具**一律判定 `triggered=true, reason="unsupported_tool: mcp_*"`，进而经本机 `7892` 代理向 Google 云端同步请求 **`sir_flash_lite` 安全审查小模型**（单次往返耗时 **`1.05–1.15 s`**），通过后才向 `127.0.0.1:8799` 发出实际 HTTP MCP 请求！这意味着在 Antigravity 下每拆碎一次 MCP 调用，就硬性叠加 `~1.1 s` 跨洋审查税。

---

## 四、SQLite（`messages.db` / `runtime.db`）与 `checkpoints/` 影子快照 I/O 实测

### 4.1 `messages.db` 与 `runtime.db` 只读结构、WAL 状态与查询基准（`mode=ro`）

通过 `sqlite3.connect("file:...?mode=ro", uri=True)` 对线上三座 SQLite 库做零写入体检与基准测试：

| 数据库文件 | 主库体积 | `-wal` 体积 | `page_size × page_count`（`freelist`） | 核心表行数与触发器 | 实测只读查询延迟（本机 M4） |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **`messages.db`** | **117.04 MiB** | **4.56 MiB** | `4096 × 30,050`（`0`） | `messages`: **37,149 行**（`json` `58.30 MiB`、`text` `2.55 MiB`、`search_text` `3.23 MiB`）；`messages_fts`: 37,149 行；`memory_files`/`memory_fts`: 144 行；`command_receipts`: 1,007 行；6 个同步 FTS5 触发器 | • 全量 177 线程逐一拉取：`mean = 0.62 ms`，**`P50 = 0.25 ms`**，`P90 = 1.07 ms`，`Max = 17.69 ms`<br>• 线程排序部分索引查询：**`P50 = 0.10 ms`**<br>• `messages_fts` 全文检索：**`0.02 ms–2.16 ms`**<br>• 最大线程 `365a1f97`（5,943 行 / `9.78 MiB`）：SQL `11.7 ms` + 同步 `JSON.parse` **`34.2 ms`**（合计 `45.9 ms`） |
| **`runtime.db`** | **6.38 MiB** | **4.01 MiB** | `4096 × 1,638`（`2`） | `assignments`: **646 行**；`assignment_events`: **3,457 行**；`inbox`: **229 行**；14 个索引（含 `assignments_live` 部分索引） | • 活跃非终态委派查询：**`P50 = 0.09 ms`**（`Max = 0.25 ms`）<br>• 全表 646 行拉取 + `JSON.parse`：**`P50 = 15.84 ms`** |
| **`bursts.db`** | 0.03 MiB | 0.04 MiB | `4096 × 7`（`0`） | `bursts`: 0 行 | 空库零负载 |

- **SQLite 锁争用与同步开销评估（`【体感错觉/次要因素】`，局部 `【高度疑似待压测】`）**：
  1. **零锁冲突实证**：扫描全量 `~/Library/Logs/OpenMausBot/server.log`（3,414 行），**`SQLITE_BUSY` / `database is locked` 出现次数为 `0`**；历史仅有的 8 行 `ERR_SQLITE_ERROR: unable to open database file` 全部发生于 `2026-11-25 18:46 CST` 本机磁盘写满事故窗口（与 `memory/后端维护.md` 记录一致），近 4 天运行完全零报错。
  2. **同步写入与 FTS5 触发器机制审查**：`server/message-db.js:4, 40-42, 127-130, 179` 与 `server/runtime/store.js:4, 210-212` 均在服务端主线程使用同步 `node:sqlite`（`DatabaseSync`，`journal_mode = WAL`、`synchronous = NORMAL`、`wal_autocheckpoint = 1000`）。流式 `content.delta` 期间仅推内存/SSE 而不写库，仅在工具活动或消息落定（`appendMessage` / `updateMessage`）时触发 `UPSERT_MESSAGE` 同步维护 `cjkSearchText`（`cjk-search.js:17-19, 74-83`）与 `messages_fts` 虚表，单条耗时亚毫秒级；唯二需留意的细节是：① `writeFollowups()`（`message-db.js:195-212`）每次入队/结算追问时在主线程临时执行 `PRAGMA synchronous = FULL` 强制 `fsync`；② WAL 文件常驻在 ~`4.0–4.6 MiB`（约 1,000 页阈值附近自动被动 checkpoint，因长连接持有读快照偶尔延后截断，但不影响读速）；③ 超大线程（`365a1f97` `9.78 MiB`、`938d1907` `7.58 MiB`）在 `ThreadCache` 10 分钟逐出后冷读 `readThread()`（`message-db.js:314-318`）会在主线程产生约 `35–50 ms` 同步阻塞（标为 `【高度疑似待压测】`）。

### 4.2 `checkpoints/` 影子 Git 快照 `73.67 s` 尖峰与 `10.52 GiB` 膨胀根因实证（`【实测已证实】`）

`perf-timings.json` 证实 `setup.checkpoint` 独占整个回合前置准备耗时的 **92.76%**（N=351，合计 `611.23 s`，P50 = `1.13 s`，P90 = `2.53 s`，P99 = `8.53 s`，Max = **`73.67 s`**）。结合 `server/checkpoints.js` 源码逐行审计与 `git --no-optional-locks ls-tree` 只读剖析 `~/.openmausbot/checkpoints/`（共 **35 个影子仓库，总计 `10.52 GiB`**），锁定**三重叠加病灶**：

1. **病灶一：按 `(botId, sha256(cwd)[:16])` 隔离建库导致同一大工程被 10 位 Bot 各自全量克隆 10 份（`checkpoints.js:183-186`）**
   - `shadowDir(botId, cwd)` 将影子库置于 `checkpoints/<botId>/<cwdHash>`，未按 `cwdHash` 共享 Git `objects/pack`。
   - 实测指向 `/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核`（`hash = 40c9824aa4def06a`）的 **10 位 Bot**（Otto、明径、砺石、矩尺、望远、验契、Sage、溯源、探微、铸器）各自生成了一份 **`948.9–955.2 MiB`** 的独立影子库，**仅此一个目录就吃掉 `9,531.1 MiB`（`9.31 GiB`，占全部 `checkpoints/` 的 88.5%）**！同理《04-科学布尔什维》（`5606cba452ca5835`）被 5 位 Bot 重复打包 5 份（`460.6 MiB`）。
2. **病灶二：`EXCLUDES` 黑名单漏排海量实验产物、二进制与 SQLite WAL 日志（`checkpoints.js:24-104`）**
   - 对 `40c9824aa4def06a` 执行只读 `ls-tree -r -l HEAD` 实测：单库竟追踪了 **`55,980` 个文件、原始体积达 `2,996.0 MiB`（`2.93 GiB`）**，`.git/index` 单文件高达 **`11.29 MiB`**！
   - 未被 `EXCLUDES` 拦截的前六大膨胀源：
     - **无扩展名编译产物 `(noext)`**（如 `release/` 二进制）：451 个文件，**`801.2 MiB`**；
     - **实验输出 `.json`**（主要在 `examples/` `1,515.5 MiB` 与 `development/` `1,303.3 MiB`）：**37,816 个文件**，**`728.4 MiB`**；
     - **`.bin` 大二进制文件**：1 个文件，**`669.8 MiB`**；
     - **`.jsonl` 数据流水**：1,170 个文件，**`363.9 MiB`**；
     - **`.sqlite-wal` 数据库日志**：90 个文件，**`152.6 MiB`**（`checkpoints.js:97-99` 排除了 `*.sqlite` / `*.db`，却**漏写了 `*.sqlite-wal`、`*.sqlite-shm`、`*.db-wal`、`*.db-shm`**！）；
     - **`.stdout` / `.pdf`**：`113.1 MiB` + `18.3 MiB`（《科学布尔什维》中 20 个 `.pdf` 亦占 `95.4 MiB`/份）。
3. **病灶三：每轮前置同步跑 5+ 次全树扫描与 macOS 全目录大小写重命名遍历，且回合收尾再跑一遍（`checkpoints.js:475, 497-577, 895-933`）**
   - **首轮 `73.67 s` 尖峰机制**：当任一新 Bot 首次在该大目录发言时（`unread = true`，`L575`），`git add -A` 启用 `core.bigFileThreshold=1` 将 `2.93 GiB` / `55,980` 文件当场流式压缩进 `937 MiB` packfile，直接造成 **铸器 Max = `73.67 s`**、**Sage Max = `73.61 s`（拉出全库最高 `ms.queue = 73.79 s`）**！
   - **后续每轮 `1.3–8.9 s` 固定税机制**：即便无文件修改，在该目录工作的每位 Bot 每轮 `setup.checkpoint`（Otto N=86 `P50 = 1.32 s / Max = 8.87 s`、明径 N=57 `P50 = 1.37 s / Max = 7.02 s`、验契 `P90 = 4.96 s`）都必须同步串行等待：① `prepare()`（L475）并发拉起 4 个 `git` 子进程，其中 `git ls-files --stage -z` 通过管道向 Node 吐出 55,980 条索引记录；② `indexNeedsRebuild()`（L543–565）在 macOS 上每次调用 `caseRenamed()`（L497–540），对全部父目录执行 `fs.readdir()` 并对 55,980 个文件名做 NFC/小写集合比对；③ `stageWorkTree()`（L576）执行 `git add -A` 对 5.6 万文件逐一 `lstat()` 校验 `11.29 MiB` index；④ 回合结束生成摘要时，`diffWorkingTree()`（L895–933）还会把上述整套流程**再重跑一遍**！

---

## 五、本机守护服务运行态与网络代理重试/停滞实测

### 5.1 本地开发与工具守护服务运行态盘点（`【实测已证实】`）

对本机 TCP 监听表（`lsof -iTCP -sTCP:LISTEN -nP`）、全系统进程树与本地端口连通性执行只读巡检：

| 服务 / 守护进程类别 | 监听端点 / PID | 当前运行状态与资源占用 | 实测响应延迟与对 OpenMausBot 的影响 | 证据等级 |
| :--- | :--- | :--- | :--- | :---: |
| **OpenMausBot 主服务（Node Utility）** | `127.0.0.1:8799` & `:8800`（PID `8438`） | 在线运行 `14h15m`，RSS `345.3 MiB` | TCP `0.09–2.06 ms`，HTTP `200` **`1.22 ms`**；本地宿主吞吐健康 | **`【体感错觉/次要因素】`** |
| **CUA 桌面自动化主守护** | Unix Socket `cua-omb-8429.sock`（PID `8439`） | 在线运行 `14h15m`，CPU `0.0%`，RSS `33.6 MiB` | 常驻开销极低；仅每个 `agy acp` 重复挂载 `cua-driver mcp` 桥进程有轻微内存冗余 | **`【体感错觉/次要因素】`** |
| **项目自定义守护（`probe-site` / `math-service` / `anima-env` / `:17790` 工作台）** | `127.0.0.1:17790/studio` 等 | **全部停机（`Connection refused`，0 进程）** | 当前无任何残留后台守护抢占 CPU/RAM 或拖慢主循环 | **`【体感错觉/次要因素】`** |
| **外部 Codex 周边常驻代理群** | `codex app-server` (`:4222`), `cc-switch` (`:15721/15722`), `codex-bridge` (`:4000`), `codex-webui` (`:8172`) 等 | 共 9 个常驻进程，合计 RSS `< 110 MiB`，CPU `< 0.2%` | 虽不占 CPU，但 **`cc-switch-official` 曾导致 OpenMausBot 内 `codex` 引擎 9 次 `exited 1 before turn/completed`**（占 `exit_before_result` 的 56%） | **`【实测已证实】`** |
| **系统全局网络代理（樱花云 `SakuraCore`）** | `127.0.0.1:7892`（HTTP/HTTPS/SOCKS 全开，PID `1339` `root`，RSS `83.3 MiB`）+ `gpt-ball`（PID `2392`） | `scutil --proxy` 确认 `127.* / localhost` 已入 `ExceptionsList`，外网流量全走 `:7892` | 本地握手 `0.08 ms`；经 `:7892` 探测 `gemini.google.com` `HEAD` **`841.2 ms`**、`oauth2.googleapis.com` **`768.6 ms`**、`backend.composio.dev` **`1,611.9 ms`** | **`【实测已证实】`** |

### 5.2 穿透外层 `retries = 0` 假象：底层静默等待、OAuth 断连与 15 分钟看门狗废功（`【实测已证实】`）

`perf-timings.json` 中 `retries = 0, backoffMs = 0` **仅代表 OpenMausBot 宿主外层未收到 `turn.retrying` 事件**，绝不等于底层网络零故障。结合 `events/*.ndjson` 全量扫描（遵循 `model-provider-stall-diagnosis` 规程按事件类型分离统计）：

1. **模型静默等待告警（`runtime.notice: "Google Gemini (Antigravity) is waiting on its model..."`）高频触发 442 次**：
   - 按日分布：`11-24`（12 次）→ `11-25`（38 次）→ `11-26`（84 次）→ `11-27`（**116 次**）→ `11-28`（76 次）→ `11-29`（截至 18:52 已达 **116 次**）。
   - 该提示虽包含大量 `high`/`xhigh` 长思考轮次的正常静默计时，但也混合了经 `:7892` 代理访问上游流式接口时的连接半开停滞。
2. **22 轮 `rpc_error`（白耗 `11,942.9 s = 3.32 小时`）与 40 条 `runtime.error` 的精确归因**：
   - **7 次 15 分钟静默硬超时强杀**：`Google Gemini (Antigravity) sent nothing for 15 min with no tool running, so the turn was stopped`——单此一项即让用户与委派上游白等 **`7 × 900 s = 6,300 s`（105 分钟）**（注：线上 `PATCH-027` 已通过日志活跃度宽限缓解长生成误杀，`11-29` 当日 `runtime.error` 已降至 **0 条**）；
   - **8 次 Google OAuth2 刷新重试耗尽**：`HTTPSConnectionPool(host='oauth2.googleapis.com', port=443): Max retries exceeded`——直接印证经 `127.0.0.1:7892` 出站的瞬时抖动会导致 Antigravity 子进程内部重试耗尽并抛出 `rpc_error`，而此类内部重试不向宿主上报 `turn.retrying`，故在 `perf-timings.json` 中呈现为 `retries = 0` 下的超长 `ms.model` 或直接失败；
   - **4 次 `exited 2 before the prompt result` + 1 次 `session/new timed out`**（对应 `ms.handshake` Max = **`95.31 s`**，撞上 `ANTIGRAVITY_SESSION_SETUP_TIMEOUT_MS = 90_000`）。

---

## 六、与既有补丁集（`PATCH-001..036`）及 `docs/16-T1` 草案的覆盖关系对照

对照线上已装补丁（`PATCH-001..036`）、架构总案 [`docs/16-T1服务端上下文、通讯链几何与异构CLI衔接统一收敛总方案.md`](../16-T1服务端上下文、通讯链几何与异构CLI衔接统一收敛总方案.md) 及 Koda 前置草案 [`docs/t1-proposals/T1-方案草案-Koda.md`](../t1-proposals/T1-方案草案-Koda.md)：

| 后端实测根因 | 耗时 / 资源冲击 | 既有补丁（`001..036`）关系 | `docs/16-T1` 覆盖关系 | Koda 建议分级处置路径（供 Lane 5 精简汇总 ROI） |
| :--- | :--- | :--- | :--- | :--- |
| **B1 · `connector-proxy.js` 冷握手固定超时 `4.05 s`** | 每次冷会话白等 `4.05 s`（占 `hs` P50 的 **76%**），随 `PATCH-025` 在 87.1% 轮次触发 | **未被修复，反而被 `PATCH-025` 每轮重启显著放大** | **部分覆盖**（`16-T1 §4.3 / CE-T1-09` 提出 `own-mcp-http` 内联，但未点名 `composio` 远端发现超时） | **【P0 立即可改 · 极高 ROI】**：① 对未连接任何第三方应用的安装（`USABLE_APPS.length === 0`）或后台缓存未就绪时，直接零等待毫秒级返回本地 `DISCOVERY_FALLBACK_TOOLS`，改由宿主后台异步探活刷新；② 将 `connector-proxy` 一并纳入本地 HTTP 端点并从 `PATCH-025` 按轮变 token 重启条件中解耦，立削冷握手 **~4.0 s/轮** |
| **B2 · Antigravity 对一切 MCP 调用同步跑云端 `sir_flash_lite`（`+1.1 s/次`）** | 1,793 次 MCP 调用每次平添 `~1.05–1.15 s` 跨洋 RTT | 未涉及 | **间接缓解、未直击根因**（`16-T1` 减少冗余轮询，但未消除 `agy` 对 MCP 的 `unsupported_tool` 拦截） | **【P1 短期工具纪律 + 中期桥接优化】**：提示词严禁碎步高频调 `session_search` / `list_*`（优先单次批量或读本地只读状态）；核查 `agy acp` 配置/启动参数是否支持对 `127.0.0.1` 受控自有 MCP 豁免云端 `sir_flash_lite` 二次审查 |
| **B3 · `checkpoints/` 漏排大文件 + 按 `botId` 10 倍重复克隆 + 每轮全树扫描** | 占 `setup.total` **92.76%**（P50 `1.13 s`、Max `73.67 s`），吃掉 **`10.52 GiB`** 磁盘（总盘已达 84% 水位） | 未涉及 | **未覆盖**（`16-T1` 聚焦上下文压缩与通讯链，未纳入 `checkpoints.js`） | **【P0 立即可改 · 高 ROI】**：① 在 `EXCLUDES` 补齐 `*.sqlite-wal`、`*.sqlite-shm`、`*.db-wal`、`*.db-shm`、`*.bin`、`*.jsonl`、`*.stdout`、`*.pdf`、`.lake/`、`release/` 及无后缀大二进制（或设单文件上限如 `>5 MB` 免入快照）；② 按 `cwdHash` 共享底层 Git 对象池（各 `botId` 仅分立 `GIT_INDEX_FILE` 与 `refs/omb-bot/<botId>`），立省 **~9 GiB** 磁盘并消除新 Bot 74s 首轮冻结；③ 只读咨询轮次（`consult` / 无写工具）跳过前置与后置 `stageWorkTree` |
| **B4 · 代理出口抖动致 OAuth 失败与 15m 静默超时（`rpc_error` 3.32h）** | 22 轮 `rpc_error` + `codex` 9 轮死于 `cc-switch` | **`PATCH-027` 已有效缓解长思考误杀**（11-29 当日 `runtime.error` 为 0） | **部分覆盖**（`T1-Koda` 提出出站保活监控） | **【P1 守护治理】**：保持 `PATCH-027`；排查修正 `codex` 对无效 `cc-switch-official` 的引用；在 `turn-timings.js` 补齐对驱动底层重试/OAuth 断连的透传计数 |
| **B5 · `local-computer-proxy` 三级跳 & `OMB_OWN_MCP_HTTP` 默认关** | 多余常驻 Helper 进程（~`65 MB`/会话） | `PATCH-001/003` 已做预算裁剪（`setup.mcp` P90 `0.03 s`） | **完全覆盖**（`16-T1 CE-T1-09` 常驻相对商 HTTP 网关） | **【P2 中期随 T1 落地】**：开启桌面端 `OMB_OWN_MCP_HTTP=1` 并将 `local-computer` 纳入宿主单常驻桥 |
| **B6 · `turn-timings.js` 将同线程追问等待误标为 `dispatch`** | 混淆可观测性（实测调度仅 `68–200 ms`） | 未涉及 | **未覆盖** | **【P2 埋点修正】**：`channel-queue` 入队追问时即调用 `noteMessage` 记录 `behind: true`，避免排空时误记为 `dispatch` |

---

## 七、合规复核与未验证边界声明

1. **只读与安全红线复核**：
   - 全程未修改 `/Applications/OpenMausBot.app`、`openmausbot-src/` 及 `~/.openmausbot/` 下任何文件；
   - `messages.db`、`runtime.db`、`bursts.db` 100% 采用 `file:...?mode=ro` URI 打开，零写锁、零 WAL 变动；`checkpoints/` 100% 采用 `git --no-optional-locks` 只读检视；
   - 未重启、暂停或向任何运行中业务进程（政枢、统领、铸器、拓维等）发送信号；未输出 `config.json` 或环境变量中的任何密钥、Token 或私有 URL。
2. **明确区分「已证实」与「待后续隔离压测」的边界**：
   - **已实测证实**：`perf-timings.json`（723 轮 + 16 小时桶）与 `launch-timings.json`（18 次启动）全部分位数、`connector-proxy.js` `4.05 s` 超时阻塞机制与沙箱复现、`mcp:*` 单次调用 `1.1–1.4 s` 延迟分布、`checkpoints/` 55,980 文件 / 10 份克隆根因、SQLite `mode=ro` 亚毫秒读性能、9 例 `dispatch` 队列尖峰时序真相及本机守护服务零抢占状态。
   - **留待优化阶段隔离压测验证**：① 超大线程（`365a1f97` `9.78 MiB`）在并发负载下 `ThreadCache` 冷逐出重加载对主事件循环尾延迟的毛刺幅度；② 在隔离沙箱中剥离 `connector-proxy` 同步发现阻塞并收紧 `checkpoints` `EXCLUDES` 后，`antigravityAgent` 真实端到端 `ms.handshake`（预期 `5.30 s → ~1.1 s`）与 `setup.checkpoint`（预期 `1.32 s → <0.08 s`）的实跑收益（待接入 `optimization_spec.py` 与 `dev-run-monitor` 验证）。
