# 05 · OpenMausBot 端到端六维耗时账本与 ROI 优化矩阵（Lane 5 · 精简）

- **排查专员**：精简（项目开发部门 · 优化与简化专员）
- **排查时间**：2026-11-29 19:31–19:40（Asia/Shanghai，UTC+08:00）
- **所属专题**：房间 `OpenMausBot 核心演进与函子插件` · 专题线程 `#OpenMausBot 总体速度慢根因排查`（立项总纲：[`17-OpenMausBot总体速度慢全链路实证排查立项与分工总纲.md`](../17-OpenMausBot总体速度慢全链路实证排查立项与分工总纲.md)）
- **一手权威遥测与全车道合流证据面**：
  - **本机实时只读遥测快照**：`~/.openmausbot/perf-timings.json`（全量 **N = 732 轮**，累计回合端到端墙钟 **`302,167.14 s` = `83.94 h`**，含立项初刻 712 轮及排查期间新增完结轮次；16 个小时桶）、`launch-timings.json`（**N = 18 次启动**）、`runtime.db`（`mode=ro`，**N = 650 条委派 / 3,501 条事件 / 403 棵完结根任务树**）、`messages.db`（`mode=ro`，**177 线程 / 37,585 行消息**）、`prompt-split/`（**261 份收据**）、`usage/2026-11.jsonl`（**935 条计费与上下文流水**）、`events/*.ndjson`（**18,692 次工具调用**）及 `bots.json`（**33 位 Bot**）。
  - **跨车道交叉核验报告**：Lane 1 拓维 [`01`](01-拓维-核心架构与模型调度诊断.md)、Lane 2 Koda [`02`](02-Koda-后端运行时与守护服务延迟实测.md)、Lane 3 枢接 [`03`](03-枢接-插件钩子与上下文协议体积诊断.md)、Lane 3B 甄技 [`03b`](03b-甄技-技能挂载冗余与提示词膨胀核查.md)、Lane 3C 司巡 [`03c`](03c-司巡-本机资源进程与存储膨胀巡检.md)、Lane 4 绘境 [`04`](04-绘境-OpenMausUI前端渲染与流式宿主诊断.md)。
  - **理论与基准工具锚点**：[`20-框架优化原理与构造方法.md`](../../../信息系统/插件/信息处理核/development/relative-update/现行开发/20-框架优化原理与构造方法.md)、[`工程优化标准流程.md`](../../../信息系统/插件/信息处理核/development/relative-update/现行开发/工程优化标准流程.md)、[`开发监控与阶段收敛.md`](../../../信息系统/插件/信息处理核/development/relative-update/现行开发/开发监控与阶段收敛.md)、[`optimization_spec.py`](../../../信息系统/插件/信息处理核/scripts/experiments/optimization_spec.py)（`engineering-optimization/1`）、`~/.local/bin/dev-run-monitor`（`agent-monitor-snapshot/1`）及 [`16-T1 总方案`](../16-T1服务端上下文、通讯链几何与异构CLI衔接统一收敛总方案.md)。
- **安全与只读声明**：全程 **100% 只读实证**；所有 SQLite 连接严格使用 `file:...?mode=ro` URI；零修改 `/Applications/OpenMausBot.app`、`openmausbot-src/` 或 `~/.openmausbot/` 下任何文件；零重启或干扰任何在途业务进程；零输出任何密钥或凭据。

---

## 一、执行摘要与总账第一性结论（Verdict First）

### 1.1 一句话根因总判定

OpenMausBot 当前干活“总体速度偏慢”，**并非本地数据库、网络吞吐或单一组件退化所致，而是「高推理档位全局偏配 × 零压缩肥胖窗口 KV 步步收税 × 单轮数十步串行工具循环 × 单 Bot/房间串行锁引发的隐性队头阻塞」四重生产形式乘积放大，叠加「冷握手 `connector-proxy` 4 秒超时 + MCP 云端安全审查税 + 影子 Git 全量重复快照 + 前端中文空格截断假死与五窗口高内存/CPU 抢占」四处实现层卡点共同造成的结果**。

### 1.2 刚性物理下界 vs 可消除冗余绕路总切分（`【实测已证实】`）

依据《20-框架优化原理与构造方法》容许实现纤维 $P' \in \operatorname{Adm}_b(P)$ 与成本向量 $c(P)$ 分离准则，在不削弱核心数学/架构深推理质量、不丢失权限安全门禁与溯源见证的前提下，对全系统实测耗时做正交剥离：

1. **单轮执行总账（`perf-timings.json` N = 732 轮，累计 `302,167.14 s = 83.94 h`）**：
   - **刚性物理下界（`~33.8%` · 约 `102,100 s ≈ 28.36 h`）**：匹配任务复杂度选型下的必要模型阅读/推理/生成耗时（`~66.5k s`）、真实编译/测试/脚本/文件 I/O 执行耗时（`~34.8k s`）及热会话微秒级调度与增量快照开销（`~0.8k s`）。
   - **架构与配置可消除的冗余绕路（`~66.2%` · 约 `200,067 s ≈ 55.57 h`）**：其中 ① 模型档位过配与未批处理串行步数膨胀吞噬 **`~109.4k s`（36.2%）**；② 自动压缩 `0` 触发导致的 `>120k–529k` 肥胖上下文 Attention 附加税吞噬 **`~55.1k s`（18.2%）**；③ 工具层的 Antigravity MCP `sir_flash_lite` 跨洋审查税、空检绕路与参数截断报错重试吞噬 **`~17.6k s`（5.8%）**；④ 异常终止废功（`rpc_error` + `exit_before_result`）吞噬 **`14,420.1 s`（4.8%）**；⑤ `PATCH-025` + `connector-proxy` `4.05 s` 冷握手与 `checkpoints` 全树扫描吞噬 **`~3.5k s`（1.2%，100% 集中于交互零输出等待窗口）**。
2. **多智能体跨轮协同总账（`runtime.db` N = 650 条委派 / 59 棵多委派根任务树）**：
   - 活跃时段（排除 `>1h` 隔夜人工挂起）共有 **85 笔委派（13.1%）** 在进入 `perf-timings` 之前发生隐性 `held` 挂起，**累计空等 `106,817.57 s`（`29.67 小时`），P50 = `1,108.1 s`（`18.5 分钟`）、P90 = `2,707.2 s`（`45.1 分钟`）**！
   - 59 棵多委派协同根任务端到端墙钟 **P50 = `1,350.7 s`（`22.5 分钟`）**（其中 10 棵 `depth >= 2` 多跳级联树 **P50 = `2,376.3 s`（`39.6 分钟`）、P90 = `11,825.0 s`（`197.1 分钟`）**），**可消除的串行持锁等待与慢节点拖尾占比高达 `70%–76%`**。
3. **预期净提速目标（Tier 1 短期止血 + Tier 2 微创补丁 + Tier 3 `16-T1` 收敛后）**：
   - **交互首字等待（`setup + handshake + net_ttft`）**：P50 由 **`14.1 s` 压降至 `4.5–6.0 s`（提速 `2.4×–3.1×`）**，且消除中文流式 `3–12 s` 蹦字卡顿；
   - **常规单轮工作耗时（`antigravityAgent` P50）**：由 **`284.2 s`（4.7m）压降至 `75–95 s`（1.3–1.6m，提速 `3.0×–3.8×`）**；
   - **多智能体协同根任务墙钟跨度（P50）**：由 **`22.5 分钟`（多跳 `39.6 分钟`）压降至 `6–8 分钟`（多跳 `10–14 分钟`，提速 `3.0×–3.5×`）**；
   - **宿主机常驻内存与前端 CPU**：5 窗口 + ACP 集群 RSS 由 **`8.11 GB` 压降至 `< 4.2 GB`**，前台空闲渲染器 CPU 由 **`35%–50%` 压降至 `< 5%`**。

---

## 二、端到端六维耗时账本实测拆解与典型任务时间剖面

### 2.1 三平面正交守恒方程（消除重算与遥测盲区）

在建立六维账本前，必须校准线上 `server/perf/turn-timings.js` 的两处结构特性：① `ms.handshake` 与 `ms.ttft` 是内嵌于 `ms.model` 首段的里程碑时间戳（绝不可与 `ms.model` 重复累加）；② `runtime.ts` 在委派获准进入 `startTurn` 之前的 `held` 排队时间（`29.67 h`），以及前端流式扣字滞后、后台 `sideJobs` 进程风暴，均不在 `ms.total` 内。因此用户端到端真实等待墙钟 $T_{\mathrm{E2E}}^{\mathrm{user}}$ 严格服从以下正交分解：

$$
T_{\mathrm{E2E}}^{\mathrm{user}} = \sum_{h=1}^{H} \max_{j \in \mathrm{Wing}_h} \Bigl(
\underbrace{T_{\mathrm{held},j}}_{\text{⑥ 协同锁排队}} +
\underbrace{T_{\mathrm{setup},j}}_{\text{④ 快照与钩子}} +
\underbrace{T_{\mathrm{hs},j} + T_{\mathrm{q\_pure},j}}_{\text{③ 冷握手与通道排队}} +
\underbrace{T_{\mathrm{ttft\_net},j} + T_{\mathrm{mod\_loop},j}}_{\text{① 模型思考吐字 + ④ 肥胖窗口税}} +
\underbrace{T_{\mathrm{tool},j}}_{\text{② 原生工具 + MCP审查税}}
\Bigr) + \underbrace{\Delta T_{\mathrm{UI}}}_{\text{⑤ 水合与流式感知滞后}}
$$

```mermaid
flowchart LR
  subgraph PreTurn["回合前阻塞面 (perf-timings 部分失明)"]
    D6["维度 ⑥ 协同派工串行锁<br/>活跃 held P50=18.5m (累计29.67h)"]
    D4a["维度 ④ 前置装配 setup<br/>checkpoint 占92.8% (P50=1.13s, Max=73.7s)"]
    D3a["维度 ③ 同线程追问排队<br/>q_pure Max=58.5s (调度实仅68-200ms)"]
  end
  subgraph InTurn["单轮执行互斥核 (N=732轮 · 总计301,138.9s = 83.65h)"]
    D3b["维度 ③ 冷启动握手 hs<br/>P50=4.81s (占1.10% · connector超时4.05s)"]
    D1a["维度 ① 净首字 net_ttft<br/>P50=8.31s (占3.00% · 0%缓存Prefill+首思)"]
    D1b["维度 ①×④ 多步推理流 mod_loop<br/>P50=160.0s (占78.21% · high档×肥胖窗×步数)"]
    D2["维度 ② 工具与MCP往返 tool<br/>有调轮P50=19.0s (占17.34% · MCP底噪1.25s)"]
  end
  subgraph HostUI["宿主资源与感知放大面"]
    D5["维度 ⑤ 前端渲染与多窗口<br/>5窗152.2 CPU分(后端14.6x) · 中文27%帧扣字"]
    D4b["维度 ④ 后台 sideJobs 风暴<br/>178个静默ACP进程抢占24GB统一内存"]
  end
  D6 --> D4a --> D3a --> D3b --> D1a --> D1b
  D1b <-->|"均20-56步串行循环"| D2
  D1b --> D5
  D4b -.->|"内存压缩 10.2GB"| InTurn & HostUI
```

### 2.2 端到端六维耗时总账矩阵（`【实测已证实】`）

下表将 **单轮互斥墙钟账（N = 732 轮，端到端 `302,167.14 s`）** 与 **跨轮协同/宿主平面账** 统一对齐，并给出每一维度的刚性下界与可消除绕路比例：

| 账本维度 | 权威数据源与互斥口径 | 触发样本 N | 累计墙钟 / 资源总量 | 单轮总账占比 | P50 | P90 | P99 / Max | 刚性下界 : 可消除绕路 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **① 模型 TTFT 与生成吐字**<br>*(含内嵌于每步的上下文膨胀税)* | `perf-timings`：`net_ttft` (`3.00%`) + `mod_loop` (`78.21%`) = `ms.model - hs` | 732 轮<br>(`net_ttft` 690) | **`245,408.06 s`**<br>(`68.17 h`) | **`81.22%`**<br>(`ms.model` 含 `hs` 为 `82.32%`) | `net_ttft`: **`8.31 s`**<br>`mod_loop`: **`160.00 s`** | `20.84 s`<br>`837.15 s` | `87.13 / 360.45 s`<br>`1934.8 / 2623.7 s` | **`27% : 73%`**<br>(`high`过配+步数循环+`>120k`肥胖窗占大头) |
| **② 工具与 MCP 往返耗时** | `perf-timings` `ms.tool` + `events/*.ndjson` 18,692 次调用细分 | 656 有调轮<br>(全量 732) | **`52,390.98 s`**<br>(`14.55 h`) | **`17.34%`**<br>(`ms.person` `7.28s` `<0.01%`) | 全量 **`14.93 s`**<br>有调轮 **`18.97 s`** | `232.04 s`<br>`239.48 s` | `696.1 / 1847.6 s`<br>(`mcp:agents` P50 `1.25s`) | **`66% : 34%`**<br>(编译/读写刚性；MCP `1.1s` 云审查与失败重试可消) |
| **③ 后端调度、冷握手与废功** | `ms.handshake` + `q_pure` (`queue - setup`)；另单列 47 轮失败废功 | `hs`: 648<br>`q_pure`: 353<br>失败轮: 47 | `hs`: **`3,332.56 s`**<br>`q_pure`: **`369.14 s`**<br>*废功: `14,420.12 s`* | **`1.22%`**<br>*(首字前占 `36.7%`；废功跨维占 `4.77%`)* | `hs`: **`4.81 s`**<br>(AGY **`5.24 s`**, Codex `0.44 s`) | `hs`: `7.80 s`<br>`q_pure`: `0.07 s` | `hs`: `26.3 / 95.3 s`<br>`q_pure`: `18.2 / 58.5 s` | **`12% : 88%`**<br>(`connector` `4.05s`超时 + `PATCH-025` `87.1%`冷重启可消) |
| **④ 插件钩子、快照与上下文装配** | 直接账：`setup.checkpoint` + `setup.other`；间接账：肥胖 Prefill + 178 后台 ACP | `setup`: 621<br>`chk`: 351<br>`prompt-split`: 261 | 直接 **`659.12 s`** (`chk` `611.23 s`)<br>*间接推高①约 `55.1k s`* | 直接 **`0.22%`**<br>*(间接推高总账 **`~18.2%`**)* | `chk`: **`1.13 s`**<br>`other`: **`0.05 s`**<br>`peakUsed`: **`204.7k tok`** | `chk`: `2.53 s`<br>`other`: `0.12 s`<br>`407.9k tok` | `chk`: `8.53 / 73.67 s`<br>`other`: `0.42 / 3.58 s`<br>`Max 528.9k tok` | **`8% : 92%`**<br>(常规钩子 `48ms` 极快；快照克隆、零压缩与后台ACP可消) |
| **⑤ 前端渲染、水合与感知滞后** | `launch-timings` (N=18) + 5 窗口进程采样 + `messages.db` CJK 段扫描 | 18 次启动<br>5 渲染窗<br>28,678 文本帧 | 宿主 **`152.2 CPU min`** (`14.6×`后端)<br>**`3.61 GiB` RSS** | 独立于服务端墙钟<br>*(主导交互卡顿感与整机内存压缩)* | 首窗 **`1.40 s`**<br>水合尾 **`4.42 s`**<br>CJK 扣字 **`48 字`** | 首窗 `9.18 s`<br>水合尾 **`19.41 s`**<br>CJK 扣字 **`152 字`** | 启动 Max `28.49 s`<br>单窗 CPU `50.3%`<br>CJK Max **`1,368 字`** | **`15% : 85%`**<br>(首窗 `1.4s` 为基线；5窗复制、SVG空转与中文扣字可消) |
| **⑥ 多智能体协同串行与排队放大** | `runtime.db`：`assignments` 前置 `held` 等待 + 59 棵多委派树跨度与偏斜 | 650 笔委派<br>(活跃挂起 85 笔)<br>59 棵协同树 | 活跃空等 **`106,817.6 s`** (`29.67 h`)<br>协同树跨度 `118.7k s` | **独立叠加于单轮外**<br>*(多跳总耗时放大 **`8.0×–14.1×`**)* | 活跃等待 **`1,108.1 s`** (`18.5m`)<br>协同树 **`1,350.7 s`** (`22.5m`) | 等待 **`2,707.2 s`** (`45.1m`)<br>协同树 **`3,279.6 s`** (`54.7m`) | 等待 `3,500.4 s`<br>多跳树 P90 **`197.1m`** / Max **`220.7m`** | **`26% : 74%`**<br>(中枢持锁、单Bot禁只读并发与慢翼偏斜可消) |

### 2.3 跨层正交因果解耦：`(模型:档位) × 上下文窗口 × 串行步数` 乘积律（`【实测已证实 · 跨车道合流新发现】`）

将 `perf-timings.json`、`usage/2026-11.jsonl` 与 `bots.json` 按 `turnId` 一一联表，计算扣除握手后的**真实单步模型推理耗时** $T_{\mathrm{step}} = (\mathrm{ms.model} - \mathrm{ms.handshake}) / (\mathrm{tool\_calls} + 1)$，首次把「模型选型」、「上下文膨胀」与「串行步数」三个混杂变量正交剥离：

| 模型 : 推理档位 | 上下文窗口分桶 | 样本轮次 N | 单轮步数 `tools+1` P50 | **单步净模型耗时 `T_step` P50 / 均值** | 该分桶累计净模型耗时 | 正交归因揭示 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`gemini-4-neon : medium`** *(对照基准)* | `< 120k tok` | 33 | **`6.0 步`** | **`8.16 s` / `9.72 s`** | `1,863.9 s` | **甜点基线**：步数精炼且单步仅 ~8s，单轮模型中位 `< 49 s` |
| `gemini-4-neon : medium` | `120k–250k tok` | 23 | `7.0 步` | `12.15 s` / `17.84 s` | `3,923.1 s` | 越过 `120k` 后同模型同档位单步慢 **`+48.9%`** |
| **`gemini-4-neon : high`** | `< 120k tok` | 26 | **`16.5 步`** | `8.17 s` / `11.74 s` | `4,212.2 s` | 轻窗口下单步耗时与 `medium` 持平，但**串行探索步数膨胀 `2.75×`** |
| **`gemini-4-neon : high`** | `250k+ tok` | **94** | **`43.0 步`** | **`10.01 s` / `11.43 s`** | **`42,442.4 s`** | `43 步 × 10s/步` 耦合，单桶吞噬 **11.8 小时** |
| **`gemini-4-neon : xhigh`** *(Otto)* | `< 120k` → `250k+` | 10 → 35 | `8.0` → **`22.0 步`** | **`6.86 s` → `15.70 s` (`+128.9%`)** | `10,937.8 s` | **同一 Bot 纯窗口对照**：零压缩肥胖窗口使单步推理翻倍以上 |
| **`gemini-4-carbon : high`** *(12位主力)* | `< 120k tok` | 19 | `17.0 步` | **`10.83 s` / `12.60 s`** | `4,916.3 s` | 未越过 `120k` 时单步约 11s |
| **`gemini-4-carbon : high`** *(重灾区)* | `120k–250k` / `250k+` | **46 / 74** | **`20.0 / 19.5 步`** | **`20.89 s` / `20.97 s` (`+93.6%`)** | **`66,287.2 s`** | **跨越 `120k` 即触发断崖翻倍（~21s/步）**，仅此两格吞噬 **18.4 小时**！ |
| **`gemini-4-carbon : room`** *(房间)* | `250k+ tok` | 28 | **`60.0 步`** | **`14.86 s` / `16.83 s`** | **`26,136.6 s`** | 房间全窗历史 + 60 步循环，单轮模型中位飙至 **`852.7 s` (14.2m)** |

### 2.4 七类典型任务端到端时间剖面（单轮 vs 多跳协同树，`【实测已证实】`）

| 任务拓扑剖面 | 样本数 N | 工具调用/节点规模 | 前置排队 `held` P50 / P90 | `setup + hs` P50 | `net_ttft` P50 | 模型推理 P50 | 工具执行 P50 | **端到端墙钟 P50 / P90（相对基准倍数）** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **P1 · Codex 对照单轮** | 57 轮 | 低频集成批处理 | — | `0.48 s` | `9.89 s` | `39.2 s` | `0.1 s` | **`41.6 s` / `168.7 s`（`0.78×`）** |
| **P2 · AGY 轻载直聊轮（`0–5 tools`）** | 140 轮 | P50 = `2.0` 次工具 | — | `0.34 s` *(暖)* | `11.31 s` | `46.7 s` | `2.3 s` | **`53.4 s` / `144.6 s`（`1.00×` 单轮基线）** |
| **P3 · AGY 中载研发轮（`6–25 tools`）** | 185 轮 | P50 = `13.0` 次工具 | — | `5.41 s` *(冷)* | `9.89 s` | `174.2 s` | `16.9 s` | **`222.0 s (3.7m)` / `493.7 s`（`4.16×`）** |
| **P4 · AGY 重度循环轮（`26+ tools`）** | **195 轮** | **P50 = `50.0` 次（均 `56.4`）** | — | `6.33 s` *(冷)* | `8.15 s` | **`578.7 s`** | **`111.0 s`** | **`737.2 s (12.3m)` / `1,455.5 s (24.3m)`（`13.8×`）** |
| **P5 · AGY 协作房间轮（`botId=null`）** | 108 轮 | P50 = `24.5` 次（均 `37.3`） | 房间单车道串行 | `5.79 s` *(89%冷)* | `7.61 s` | `365.2 s` | `16.2 s` | **`417.9 s (7.0m)` / `1,304.8 s (21.7m)`（`7.8×`）** |
| **P6 · 单跳单委派任务（`N_assign=1`）** | 344 棵 | `1` 节点 · 深度 `1` | `0.0 s` / `0.0 s` | 同上 | 同上 | — | — | **`168.2 s (2.8m)` / `1,006.3 s (16.8m)`（协同 `1.0×`）** |
| **P7a · 单跳并行扇出树（`d=1, N>=2`）** | 49 棵 | 均 `4.06` 节点（扇入偏斜 P90 `16.8m`） | **`16.8m` / `44.4m`** | 每翼叠加 | 每翼叠加 | — | — | **`1,230.6 s (20.5m)` / `2,942.1 s (49.0m)`（协同 `7.3×`）** |
| **P7b · 多跳串行级联树（`d=2..3`）** | **10 棵** | **均 `8.80` 节点（最深 3 跳）** | **`33.9m` / `51.5m`** | 逐跳累加 | 逐跳累加 | — | — | **`2,376.3 s (39.6m)` / `11,825.0 s (197.1m)`（协同 `14.1×`）** |

---

## 三、形式精简剖析：刚性下界守护与全链路根因/排雷分级总表

### 3.1 生产形式重组与刚性保持红线（锚定《20-框架优化原理与构造方法》）

遵循精简核心纪律「**保持性先于成本排序，生产形式先于局部提速**」：
1. **不可削减的刚性核（严守 `CE-01`～`CE-14`）**：① 核心数学形式化与复杂架构推演（如 Otto、构枢攻坚任务）保留 `high/xhigh` 预算；② 压缩与折叠视图恒标 `lossy_truncation: true, adopted: false`（`CE-01`），绝不覆写 `messages.db` 权威原史；③ 房间会话与句柄复用严守完整接口键 $D_0 = (\mathrm{instanceId}, \mathrm{threadId}, \mathrm{botId}, \mathrm{boxAudienceKey})$（`CE-03`），禁止跨 Bot 混用凭据；④ 多跳回执完整保留 `[From ...]` 溯源见证（`CE-07`）与 `OverlapConflict` 冲突显影（`CE-06`），外发工具 `isOutboundTool` 保持原名直列（`L-Gate-5`）。
2. **必须清剿的四类生产形式与机械绕路**：① 将「全员默认 `carbon/high` 逐点碎步调 50+ 工具」重组为**按认知复杂度分级选型 + 批内并行读取/成组计算**；② 将「单 Bot 不分读写一把互斥死锁 + 房间单键互踢」重组为**只读咨询并发槽位 + 复合键 $D_0$ 常驻共享进程（$\mathcal{D}[W_{\mathrm{res}}^{-1}]$）**；③ 将「零压缩任由窗口涨至 `529k` + `volatile` 17 节连坐重发」重组为**`120k–150k` 性能软水位写遮蔽商归约 $q_{\mathrm{shadow}}$ + $\Sigma_0\prec\Sigma_1\prec\Sigma_2$ 句柄复用 $\operatorname{Eval}_{\mathrm{ref}}$**；④ 清剿 `connector-proxy` 4s 盲等、后台 `memory-upkeep` 派生完整 ACP 进程、`checkpoints` 10 倍重复克隆与前端英文空格截断中文等机械绕路。

### 3.2 全链路 Top 根因与排雷总表（强制三档证据标定）

| 排名 | 所属维度 | 诊断项与源码精准锚点 | 实测定量冲击（分位数 / 累计损耗） | 证据等级 | 线上补丁 / `16-T1` 覆盖关系 |
| :-: | :---: | :--- | :--- | :---: | :--- |
| **R1** | **①×⑥** | **全队 81.8% 设 `high/xhigh` 且 12 位调度/开发主力全绑 `carbon/high`**（`~/.openmausbot/bots.json`） | `carbon/high` 单轮均值 `569.0s`（`neon/medium` 的 `2.61×`，P50 `3.58×`），主导 `81.2%` 模型耗时并拉长中枢持锁时间 | **`【实测已证实】`** | **🆕 未覆盖**（零代码配置头号金矿） |
| **R2** | **①×②** | **单轮 `26+` 次未批处理串行工具循环**（`perf-timings` N=195 直聊 + 房间） | P50 `50` 步/轮，每步重触发 `10–21s` 推理，吞噬直聊成功轮 **`73.5%`（`162.3k s`）** 总时长 | **`【实测已证实】`** | **⚠️ T1 仅降每步体积，未控步数** |
| **R3** | **⑥** | **单 Bot / 房间强串行锁致前置 `held` 队头阻塞**（`runtime.js:401-454`, `room-queue.js:34-49`, `room-member-lock.js:2-35`） | 活跃时段 85 笔委派挂起 **P50 `18.5m`、P90 `45.1m`、累计空等 `29.67h`**；多跳树 P50 放大至 **`39.6m`**（`perf-timings` 漏报） | **`【实测已证实】`** | **⚠️ T1 未放开单 Bot 只读并发槽位** |
| **R4** | **④→①** | **`compactionReading` 丢弃 ACP `"meter"` + `1M` 阈值错位 + `side-jobs` 断路致自动压缩 `0` 触发**（`context-budget.js:15`, `side-jobs.js:34`） | 全库 `compaction = 0`；`70.9%` 轮次跑在 `150k–529k` 窗口，`carbon/high` 单步从 `10.8s` 翻倍至 **`21.0s`**（额外损耗 `~55.1k s`） | **`【实测已证实】`** | **⚠️ T1 需补 `120k–150k` 软压缩水位** |
| **R5** | **⑤** | **流式 `liveReplyText` 按英文空格扣留词尾 + 流式旁路缺 `rAF` 聚帧**（`src/state/live-reply.ts:83,182-186`, `live-events.ts:144`） | `27.0%` 文本流式帧零吐字，连续中文段 P50 `48` 字、P90 `152` 字、Max `1,368` 字被扣留数秒后整段蹦出 | **`【实测已证实】`** | **🆕 未覆盖**（主观卡顿头号放大器） |
| **R6** | **⑤×④** | **5 个对等工作区窗口全量复制状态/SSE + 忙碌吉祥物 SVG `rAF` 空转 + 后台 178 个 `sideJobs` ACP 进程风暴**（`main.mjs:1989`, `mascot-clock.ts:58`, `acp/core.js:1355`） | 5 渲染窗+GPU 耗 **`152.2 CPU min`（后端 `14.6×`）** 与 `3.61 GiB`；`brain/` `43.6%` 为后台一次性 ACP 会话；整机 Free RAM 压至 `467 MB`（压缩 `10.2 GB`） | **`【实测已证实】`** | **🆕 `16-T1` 均未覆盖** |
| **R7** | **③** | **`connector-proxy.js` 冷会话固定超时 `4.05 s` × `PATCH-025` 按轮重启 + 房间同引擎 100% 互踢**（`connector-proxy.js:109,126`, `antigravity.js:170`, `room-sessions.js:8`） | 冷握手率飙至 **`87.1%`**（房间 `89.3%`），每次白等 **`5.24–16.68 s`**（其中 Composio 发现超时独占 `4.05 s`）；新建会话首步缓存命中率 **`0.00%`**（271/271） | **`【实测已证实】`** | **⚠️ T1 覆盖房间复用，未修 `connector` 4s 超时与 `PATCH-025` token 重启** |
| **R8** | **④** | **冷启固定底噪 `40,225 tok`（急切挂载 `55–82 KB` MCP Schema）+ `prompt-split` `84.3%` 卡 `0` + 热续接 `84.4%` 重发 `volatile`**（`agents-bridge-switch.js:247`, `system-prompt.js:42`） | 首轮总输入 P50 `56.2k tok`；热会话第 2+ 轮每次重复塞入 P50 `9.4 KB`（Max `47.9 KB`）尾注；房间 `938d1907` 泄漏 58 份孤儿收据 | **`【实测已证实】`** | **✅ 已被 `16-T1` `CE-T1-03/09` 完整覆盖** |
| **R9** | **②** | **Antigravity 将一切 MCP 判为 `unsupported_tool` 同步调云端 `sir_flash_lite` 安全审查**（`events/*.ndjson` N=1,691） | 本地 `1.22 ms` HTTP 的 `mcp:agents` 单次调用地板延迟 **`P50 = 1,245 ms`、`P90 = 2,193 ms`**（较原生 `6–11 ms` 慢 `110×`） | **`【实测已证实】`** | **🆕 未直接覆盖** |
| **R10** | **④** | **`checkpoints/` 漏排二进制/WAL + 按 `botId` 10 倍重复克隆大仓库 + 每轮首尾双扫**（`server/checkpoints.js:24-104, 183, 497-577`） | 独占 `setup.total` **`92.76%`**（P50 `1.13s`、Max **`73.67s`**）；单项目克隆 10 份吃掉 **`9.31 GiB`**，推高数据卷至 `84%` 水位 | **`【实测已证实】`** | **🆕 未覆盖** |
| **R11** | **③** | **代理出口抖动致 `rpc_error`（22 轮）与 `codex` `cc-switch` 断连（9 轮）废功** | 47 轮非正常终止白耗 **`14,420.1 s`（`4.01 h`）**（含 7 次 15m 静默强杀；`PATCH-027` 上线后 11-29 已压至 0） | **`【实测已证实】`** | **✅ `PATCH-027` + T1 保活已基本覆盖** |
| **R12** | **④×②** | **安全信封 `"approval level"` 自激误注内置技能（28.2% 会话 `+6.9KB`）+ `skill-fit.js` 中文失灵绕路 + 漏扫根级 `skills/`**（`peer-provenance.js:47`, `skill-fit.js:13`, `native-skills.js:86`） | 263 回合误塞手册、75 回合误塞看板（峰值 `+16.7KB`）；中文 `skills_list` `87.5%` 空手诱发额外 2–3 步工具往返（`+30–90s`） | **`【实测已证实】`** | **🆕 未覆盖** |
| **R13** | **⑤** | **`GroupView` 未 `memo` 且全仓 71 处裸 `useStore()` + `91.23%` `activity` 行淹没分页 + 首屏 `3.57 MiB` 水合长任务 `19.42s`**（`GroupView.tsx:325`, `chat-snapshot.ts:21`） | 后台 Bot 任意事件击穿触发房间全树重绘；80 行切页仅含 1–3 轮正文；`WorkspaceExplorer` 静态打入 `2.75 MB` 主包 | **`【实测已证实】`** | **⚠️ 分页折叠归 `T1+T2`，其余未覆盖** |
| **S1–S4** | **②/④/⑤** | ① 超大线程（`9.78 MiB`）10m 冷逐出同步 `JSON.parse`（`34ms`）；② 前台长会话每帧 5–6 遍 $O(N)$ 数组扫描毫秒毛刺；③ 千文件目录 `WorkspaceExplorer` 串行 `realpath+stat`；④ `net_ttft` 内远端 Prefill 与首步隐藏思考毫秒级切分 | 源码触发路径已锁定，待在隔离沙箱补齐细粒度探针与火焰图复验 | **`【高度疑似待压测】`** | 部分随 `T1/T2` 治理 |
| **M1–M7** | **全栈排雷** | ① 上游 API 限流退避（`retries=0, backoffMs=0`）；② SQLite 锁争用与 FTS5（读 `0.25ms`，`0` `SQLITE_BUSY`）；③ 磁盘 Swap 颠簸（`swap=0MB`）；④ 常规同步钩子 `setup.(total-chk)`（P50 `48ms`）与 FTS 自动召回（`<3ms`）；⑤ 64 导入技能塞爆提示词假说（有 `4KB` 帽，均值 `2.6KB`）；⑥ Shiki 高亮（26 块）/ Mermaid（2 张）/ `PlacesRail` 轮询假说；⑦ `probe-site/math-service/:17790` 抢占（均停机）及 `PATCH-001/002/003/026` 热路径开销；⑧ 9 例 `dispatch` `58s` 尖峰（实为同线程追问 `behind-turn` 埋点误标，真实调度 `68–200ms`） | 实测耗时占比 `< 0.1%` 或纯属展示/埋点误判，**严禁在此耗费重构工时或误拆正确性补丁** | **`【体感错觉/次要因素】`** | **已证伪排除** |

---

## 四、按 ROI 排序的分级优化路线图（短期立即可改 vs 中长期架构收敛）

按量化投入产出比 $\mathrm{ROI} = \frac{\text{预期端到端墙钟/体感降幅} \times \text{触发覆盖率}}{\text{改动行级复杂度} \times \text{语义回归风险}}$ 排序。所有代码级变更严格遵循「先在隔离沙箱 `openmausbot-plugins` 完成门禁验证、带开关可逆回退，绝不裸改线上运行包」纪律：

### 4.1 Tier 1 · 短期立即可改：零代码配置 / 模型分层 / 开关与资产治理（最高 ROI，立砍 `45%–55%` 延迟）

| 优先级 | 优化动作与精确靶点 | 覆盖根因 | 预期净收益（墙钟 / 资源） | 改动成本与风险 |
| :-: | :--- | :---: | :--- | :---: |
| **`P0-1`** | **33 位 Bot 三级认知复杂度模型与档位重整**（通过 App/API 更新 `bots.json` `modelSelection`，勿手改竞态）：<br>• **Tier-A 深推理核（保留 `high/xhigh`，仅 5–6 位）**：Otto（`neon/xhigh`）、构枢、矩尺、验契、砺石（`neon/high` 或按需 `carbon/high`）；<br>• **Tier-B 协调中枢与工程实现主力（降为 `gemini-4-neon : medium`，20+ 位）**：**Nimbus、MausBot、政枢、统领、拓维、Koda、枢接、绘境、精简、铸器、巧匠、筑核、接榫、验成** 等（实测 `neon/medium` 单轮 P50 `94.1s` vs `carbon/high` `337.2s`，MausBot 实跑 P50 仅 `50.4s`）；<br>• **Tier-C 巡检/收验/格式门禁（设 `gemini-3.8-flash` 或 `hydrogen:medium`，6–7 位）**：司巡、规整、甄技、合契等。 | **R1 + R3** | 单轮模型耗时立降 **`50%–70%`**；枢纽 Bot 持锁时间缩短 **`2.6×–3.6×`**，连带削减多跳 `held` 排队 **`60%+`** | **零改源码** · 低风险（复杂任务仍可单线程临时升档） |
| **`P0-2`** | **为后台 `sideJobs` 绑定轻量直连 HTTP `helper` 模型并压低并发槽**（`config.json` 配置 `helper` 指向轻量 Flash 端点，设环境变量 `OMB_BACKGROUND_TEXT_MAX=1`） | **R6 (C4)** | **100% 根除** `memory-upkeep` / `skill-review` 静默派生完整 `antigravity-acp` 子进程（省去 43.6% 后台无效会话与峰值 **`0.8–1.5 GB` RAM**） | **零改源码** · 极低风险（配置后重启生效） |
| **`P0-3`** | **并行批处理工具调用纪律与减少碎步 MCP 轮询**（同步至开发/后勤主力常驻准则：单回合独立文件读取、检索与 Shell 校验强制单批并发发出，优先读本地只读状态而非碎步连调 `mcp_agents_*`） | **R2 + R9** | 将重度轮工具步数从 P50 `50` 步压至 **`8–15` 步**，单轮直接省去 `20–35` 次推理往返（**省 `3–8 分钟/轮`**）及每次 `1.1s` MCP 云审查税 | **零改宿主源码** · 零风险 |
| **`P0-4`** | **技能白名单止血 + 内置技能触发词收窄 + 历史任务区冷归档**：<br>① 落盘各部门 `skill-state/<botId>/imported-skills.json` 关停小红书/爬虫等错配技能并显式绑定 2–4 项核心技能；<br>② 隔离验证后收窄 `openmausbot-docs`（删裸词 `"openmausbot"` / `"approval level"`）与 `data-dashboards`（删裸词 `"chart"` / `"a page"` / `"prototype"`）触发词；<br>③ 经用户确认打包归档已结题的 `task-workspaces` 重复构建树（拓维 14GB 等）与 `~/.codex/skills/deeppapernote`（114.6MB）重资产。 | **R12 + 存储告警** | 消灭 **28.2% 会话 `6.9KB` 与 10.6% 会话 `9.8KB`** 自激误注入及 3,960 条软链；即刻释放 **`~20 GB` 磁盘**（分区水位 `84% → ~79%`） | **配置/资产级** · 低风险 |
| **`P0-5`** | **热进程池上限与自有 HTTP MCP 开关调优**：设 `OMB_OWN_MCP_HTTP=1`（消除 Codex/Claude stdio 代理链）；在配合空闲 TTL 回收前提下将 `OMB_IDLE_ENGINES_MAX` 从 `8` 调至 `12–16`（覆盖 13 路并发峰值防频繁热逐出） | **R7 + B5** | 减少跨 Bot 切换时的热进程误逐出与非 ACP 引擎子进程派生 | **环境变量级** · 低风险 |

---

### 4.2 Tier 2 · 短期微创止血补丁：隔离仓小切口定点清除确定性卡点（补齐 `16-T1` 盲区，各 `< 80` 行）

| 优先级 | 微创补丁靶点（建议并入隔离仓紧邻热更波次验证） | 覆盖根因 | 预期净收益 | 复杂度 / 风险 |
| :-: | :--- | :---: | :--- | :---: |
| **`P1-1`** | **前端流式 CJK 即时释放 + `rAF` 聚帧 + `GroupView` 选择器隔离**：<br>• `src/state/live-reply.ts:182-186`：仅对尾部疑似 ASCII 密钥（`/[A-Za-z0-9_-]{8,}$/`）暂扣，**遇汉字与中文标点立即释放显示**，并缓存已脱敏前缀；<br>• `live-reply.ts:62` & `turn-status.ts:40`：通知收敛至单帧 `requestAnimationFrame`；<br>• `GroupView.tsx:325` 包裹 `memo` 并将 `GroupView`/`LiveCallBar`/`RoomQueueList` 裸 `useStore()` 换为 `useStoreSelector`。 | **R5 + R13** | **彻底根除中文流式 `3–12s`“假死—蹦段”体感**；斩断 33 位后台 Bot 状态帧对打开房间的无差别全树重绘 | ~65 行 TS/TSX · 极低风险 |
| **`P1-2`** | **`connector-proxy.js` 零阻塞兜底返回 + `PATCH-025` 会话级稳定 Token 解耦**：<br>• `connector-proxy.js:109,126` & `composio.js`：无已连接应用或远端缓存未就绪时**毫秒级直接返回 `DISCOVERY_FALLBACK_TOOLS`**（转后台异步刷新），废除 `1s + 3s` 同步盲等；<br>• `turn-mcp.js:95` & `acp/core.js:802`：将按轮轮换的 Bearer Token 与结构性 `mcpTopologyKey` 分离，避免每轮无故触发 `PATCH-025` 杀进程重启。 | **R7 (B1)** | 冷握手耗时由 **`P50 5.30 s` 直降至 `~1.1 s`**；单聊后续轮热命中率恢复至 **`> 80%`**（首字再省 `4–12s`） | ~70 行 JS · 低风险（保留拓扑真变时重启） |
| **`P1-3`** | **`checkpoints.js` 排除规则补全 + 跨 `botId` 共享对象池 + 只读轮免快照**：<br>• `server/checkpoints.js:24-104`：补入 `*.sqlite-wal`、`*.sqlite-shm`、`*.db-wal`、`*.bin`、`*.jsonl`、`*.stdout`、`*.pdf`、`.lake/`、`release/` 及 `>5 MB` 大二进制阈值；<br>• `checkpoints.js:183`：按 `cwdHash` 共享底层 Git `objects/pack`（各 `botId` 仅分立 `index` 与 `refs/omb/<botId>`），对 `consult` 只读轮跳过首尾 `stageWorkTree`。 | **R10 (B3)** | 消除新 Bot 首轮 **`73.67 s` 冻结**，常规 `setup.checkpoint` 从 `1.13–8.9s` 压至 **`< 0.08 s`**，立省 **`~9.3 GiB`** 冗余快照 | ~85 行 JS · 低风险（保留每 Bot 独立回退指针） |
| **`P1-4`** | **恢复接纳 ACP `"meter"` 读数并增设 `120k–150k tokens` 性能软压缩水位**：<br>• `server/context-budget.js:15,21`：解除对 `contextReading === "meter"` 的屏蔽；在 `1M × 0.8` 硬上限外增设 **`140k tokens` 延迟最优软水位**（越界即触发零 LLM 写遮蔽折叠或轻量 `helper` 摘要），把常态上下文锁在 `<120k` 甜点区。 | **R4 (C2)** | 消除 `>120k` 窗口带来的 **`+51%～+94%` 每步推理附加税**（`carbon/high` 单步 `21s → 10.8s`，长循环每轮省 **`2–5 分钟`**） | ~55 行 JS · 中低风险（严守 `CE-01` 只读投影） |
| **`P1-5`** | **多工作区窗口失焦动画休眠 + `WorkspaceExplorer` 懒加载分包 + 首屏快照瘦身**：<br>• 非焦点窗口（`!document.hasFocus()`）暂停 `mascot-clock.ts` SVG `rAF` 变形与 `thinking-shimmer`，后台帧冲刷放宽至 `500ms`；<br>• `WorkspaceExplorer` 迁入 `lazy-screens.tsx`；`/api/bots` 首屏对非激活线程仅传末条摘要（`3.57 MiB → < 400 KiB`）；为闲置 `antigravity-acp` 补 `15m` Reaper。 | **R6 + R13** | 前台空闲渲染器 CPU 由 **`35%–50%` 降至 `< 5%`**，5 窗 + ACP 常驻内存释放 **`2.5–3.5 GB`**，消除启动 `19.42s` 长任务尾延迟 | ~90 行 TS/JS · 低风险 |
| **`P1-6`** | **技能匹配剥离系统信封 + `skill-fit.js` CJK Bigram + 根级 `"skills"` 扫描 + 排队埋点校准**：<br>• 剥离 `CONSENT_RULE` 后按词边界匹配内置技能；`skill-fit.js` 增加汉字 2-gram；`native-skills.js:86` 加入 `"skills"`；`turn-timings.js` 补记 `runtime.db` `held` 等待并修正 `channel-queue` `behind-turn` 归类。 | **R12 + B6** | 根除跨 Bot 派工自激误注、终结中文技能检索 `87.5%` 空手绕路与工作台百次手工探路，补齐真实排队可观测性 | ~60 行 JS · 极低风险 |

---

### 4.3 Tier 3 · 中长期架构收敛：对接 `docs/16-T1`（`PATCH-006..008`）、`T2` 与隔离仓函子插件（`PATCH-003..005`）

Tier 1 与 Tier 2 解决配置错配与局部确定性阻塞后，剩余的结构性根因按 [`docs/16-T1`](../16-T1服务端上下文、通讯链几何与异构CLI衔接统一收敛总方案.md) 既定波次推进，并将本次新发现缺口无缝合入：

1. **波次一（`PATCH-006` · 常驻相对商与分叶水位核）**：
   - 落地单源零依赖纯内核 `shared/context-geometry/`（对齐 `math_compiler.rs` 黄金向量）与共同契约 $K_0 = \mathbf{CtxIR}$；
   - 实施 $\Sigma_0 \prec \Sigma_1 \prec \Sigma_2$ 有类型叶子 SHA-256 水位（去重 `SIGN_IN_PROMPT`、剥离实时 `availability`，终结热续接 `84.4%` `volatile` 滚雪球重发）；
   - 实施复合纤维键 $D_0 = (\mathrm{instanceId}, \mathrm{threadId}, \mathrm{botId}, \mathrm{boxAudienceKey})$ 与 ACP `shareProcess` 单进程多会话共享（终结房间 `89.3%` 冷握手互踢，将首步缓存命中率从 `0%` 拉升至 `>80%`）；
   - 内联 `routes/own-mcp-http.ts` 权限门控（**直接融合隔离仓已封板的 `PATCH-003..005` `L_MCP_HOST` 交集核**）并启用 `UniversalToolBridge`（将冷启 MCP Schema 从 `55–82 KB / 84–165 工具` 压至 `< 20 KB / ~22 核心工具`，同时恢复完整参数描述消除 `:tight` 盲猜试错）。
2. **波次二（`PATCH-007` · 双态射非退化压缩与只读并发解锁）**：
   - 落地 $L_{\mathrm{struct}}$（`TraceAtom` + 写遮蔽商 $q_{\mathrm{shadow}}$ + `ArtifactAnchorLedger`）与单代封存纪元折叠树 `CompactionTopologyV1`（配合 `P1-4` 的 `140k` 软水位与区间重建商 $|Q|=|A|+|B|-|I|$ 双射校验）；
   - **增补本次排查锁定的调度架构项**：在 `runtime.js` 与 `room-member-lock.js` 中区分 `mode: "consult"`（纯只读无副作用咨询）与有状态写作业，**允许枢纽 Bot（Otto、Nimbus、统领等）在长写轮期间并发响应有界只读咨询槽位**，配合 `context_gluings` 批内环境索引 $E_J = J \times_B E$ 与 `CheckFanIn` 2-胞腔核验，从根源拔除 18–45 分钟队头死锁。
3. **波次三（`PATCH-008` + `T2` 前端商空间 + 函子工作台合流）**：
   - 落地 `PCC/v1` 跨 CLI 迁移胶囊、`EgressLivenessMonitor` 代理半开检测、`180ms` 单调 `rev` 的 `t1.delta` 宿主流聚帧；
   - 对接 `@拓维` / `@绘境` `T2` `TranscriptQuotientHints`，将 `91.23%` 的工具 `activity` 行折叠为等价类单元后再计入视口与分页配额，根治长线程 $O(N)$ 全数组重复扫描；并在全套门禁通过后按用户决定择机合入隔离仓 `shared/probe-manifold/` 与 `L_COMPOSER_PILL`。

---

## 五、现成基准规格（`optimization_spec.py`）与受控监控（`dev-run-monitor`）锚定契约

严守「零重造评测轮子」原则，后续每一优化波次的验证直接绑定信息处理核现成工具链：

### 5.1 预注册基准规格 `benchmark.json`（`engineering-optimization/1`）坐标与四栏参照表

在隔离仓建立 `verification/speed-opt-01/benchmark.json`，直接由 `python3 .../scripts/experiments/optimization_spec.py check / matrix verification/speed-opt-01` 校验并生成对比矩阵。核心 `gate / goal / observe` 坐标与四栏基线如下（遵循《工程优化标准流程》§3：**首轮优化前同身份合格历史最短耗时显式记为 `unknown`，绝不拿局部理想值冒充历史实绩**）：

| 指标 `id`（`scope`） | `role` / `direction` | 同期对照（本次实测基线） | 同身份历史最短合格值 | 附出处估计参照 | **工程放行目标（`target` / `rule`）** |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `invariant_and_suite_pass` (`safety_gate`) | **`gate`** / `eq` | `1.0`（基线契约成立） | `unknown` | `1.0`（`16-T1` I1–I18 + Vitest 420/420） | **`eq: 1`（硬门禁：任一失真或越权即否决）** |
| `constraint_recall_3epoch` (`quality_gate`) | **`gate`** / `ge` | 无压缩基线 `1.00` | `unknown` | `1.00`（预埋 10 项路径/约束锚点） | **`ge: 1.0`（硬门禁：140k 软压缩零丢锚点）** |
| `cold_handshake_p50_ms` (`dim3_boot`) | **`goal`** / `lower` | **`5,240 ms`**（AGY N=632） | `unknown` | `1,100 ms`（Koda 剥离 `connector` 实测） | **`le: 1,500 ms`（且后续轮热命中率 `>= 80%`）** |
| `turn_ttft_p50_ms` (`dim1_entry`) | **`goal`** / `lower` | **`13,880 ms`**（AGY N=620） | `unknown` | `5,500 ms`（暖握手 + `<60k` 基线 `5.68s`） | **`le: 6,500 ms`（提速 `>= 2.1×`）** |
| `turn_total_p50_s` (`dim1_dim2_turn`) | **`goal`** / `lower` | **`284.23 s`**（AGY N=649） | `unknown` | `94.1 s`（实测 `neon:medium` N=103 中位） | **`le: 95.0 s`（常规研发轮提速 `>= 3.0×`）** |
| `multihop_root_p50_s` (`dim6_teamwork`) | **`goal`** / `lower` | **`1,350.7 s`**（N=59 协同树） | `unknown` | `420.0 s`（中枢降档 + 只读并发模型） | **`le: 480.0 s`（多智能体根任务 `<= 8 min`）** |
| `checkpoint_setup_p90_ms` (`dim4_io`) | **`goal`** / `lower` | **`2,530 ms`**（Max `73,670 ms`） | `unknown` | `80 ms`（共享 pack + 排除大二进制） | **`le: 200 ms`（且首轮 Max `<= 3,000 ms`）** |
| `cjk_stream_stall_ratio` (`dim5_ui`) | **`goal`** / `lower` | **`0.270`**（`7,735 / 28,678` 帧） | `unknown` | `0.005`（仅尾部疑似 ASCII 密钥暂扣） | **`le: 0.01`（消除中文段落扣字假死）** |
| `host_idle_renderer_cpu_pct` (`dim5_host`) | **`goal`** / `lower` | **`42.0%`**（`35.1%–50.3%`） | `unknown` | `3.5%`（失焦休眠 + 吉祥物节流） | **`le: 5.0%`（且全族 RSS `<= 4,300 MB`）** |
| `peak_context_p90_tok` (`dim4_context`) | `observe` / `lower` | **`407,905 tok`** | `unknown` | `145,000 tok`（软压缩水位钳制） | 观测解释每步推理 `T_step` 降幅来源 |
| `sidejob_acp_spawns` (`dim4_bg`) | **`gate`** / `eq` | **`178 次`**（占 `brain/` `43.6%`） | `unknown` | `0 次`（全走 HTTP `helper`） | **`eq: 0`（严禁后台维护拉起完整 ACP）** |

### 5.2 受控运行监控 `~/.local/bin/dev-run-monitor`（`agent-monitor-snapshot/1`）接线规范

实跑压测与金丝雀验证统一配置 `"adapter": "snapshot"`（对齐 [`snapshot_monitor_adapter.py`](../../../信息系统/插件/信息处理核/scripts/experiments/snapshot_monitor_adapter.py) 第 15–33 行契约），由宿主旁路按 `interval = 5s` 原子写出 `control/host-snapshot.json`（含 `schema: "agent-monitor-snapshot/1"`、`run` 绝对路径、`test_identity_fingerprint`、`observed_epoch`、`completed`、`complete_observation`、`delivery_complete`、`metrics`、`metric_validity`、`issues`）：
1. **预热与并发时钟隔离**：进程拉起与任务提交分离（写入 `control/launch.json` 与 `control/task-submitted.json`），冷启动单计入 `warmup_seconds`；多同僚并行扇出同时导出求和 `tool_duration_sum_seconds` 与区间并集 `duration_union_seconds`，严禁把并行翼耗时直接相加冒充端到端墙钟；未上报缓存/阶段读数置 `metric_validity[k] = false`（未知绝不当零）。
2. **三维同维一票受控中止（`stop_groups`，`min_dimensions: 2, hold_seconds: 15`）**：
   - **时间维 `dim_latency`**：单轮 `elapsed_seconds > 600` 或 `handshake_seconds > 15`（记 1 票 `warn`）；
   - **步数循环维 `dim_loop`**：单轮串行工具步 `serial_tool_steps > 35` 或连续同类工具失败 `> 2`（记 1 票 `warn`）；
   - **上下文与进程维 `dim_resource`**：活跃窗口 `context_tokens > 220000` 或后台派生 ACP 进程 `sidejob_acp_count > 0`（记 1 票 `warn`）；
   - 两维及以上同时超标持续 `15 s`（或触及绝对总预算硬上限 / `identity_issue_count > 0`）才由 `monitor_process.py` 在复核 PID、启动时间与完成保护（`completed === true` 优先胜出）后安全发送 `SIGTERM`，保留完整失败/中止原件入账。

---

## 六、只读合规核验与未验证边界声明

1. **只读与脱敏红线核验**：
   - 本次排查全程未创建、修改或删除 `/Applications/OpenMausBot.app`、`openmausbot-src/` 或 `~/.openmausbot/` 下任何文件（仅在指定诊断目录写入本报告 Markdown）；
   - `runtime.db` 与 `messages.db` 100% 通过 `file:...?mode=ro` URI 只读查询；未重启、发信号或干扰政枢、统领、铸器、明径等任何在途业务进程；本报告全文经正则扫描确认零 API Key、Token 或隐私路径泄露。
2. **已证实事实与待隔离压测边界区分**：
   - **已 100% 实测证实**：N=732 轮与 N=650 笔委派的六维互斥总账、`carbon/high` 跨越 `120k` 窗口单步翻倍（`10.8s → 21.0s`）与 `high` 档步数膨胀的正交解耦、七类单轮/多跳任务时间剖面及 Top 13 实证慢因（`R1–R13`）与 8 项排雷定论（`M1–M7`）。
   - **留待进入优化实施波次后隔离压测验证**：① Tier 1 模型分级（`carbon/high → neon/medium`）与工具批处理纪律上线后的同任务盲测质量等价性与真实端到端提速倍数（通过 `optimization_spec.py` 四栏配对复跑确认）；② `S1–S4` 四项亚秒级微观毛刺（超大线程冷 `JSON.parse`、前台数千行 $O(N)$ 派生、千文件目录枚举及 `net_ttft` 内远端 Prefill 与首步隐藏思考毫秒级拆分）在隔离沙箱探针下的精确分布。
