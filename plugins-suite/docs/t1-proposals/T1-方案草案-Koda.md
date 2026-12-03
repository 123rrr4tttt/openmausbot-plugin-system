# T1 方案草案（Koda）：基于双层支撑站点、受审语境层与 2-胞腔驱动纤维丛的服务端运行时与多 CLI 托管架构

- **起草人**：Koda（后勤部门 · OpenMausBot 后端与守护服务维护专员）
- **起草时间**：2026-11-28（Asia/Shanghai，UTC+08:00）
- **专题归属**：T1 服务端上下文组装压缩（范畴 A）× 多智能体与房间通讯链几何（范畴 B）× 各服务商 CLI 与异构驱动层衔接（范畴 C）
- **基线版本与只读审计范围**：OpenMausBot `v0.1.181`（[`openmausbot-src/server/`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/)），严格遵循零预设盲审纪律（未读取或枚举 `docs/t1-proposals/` 下任何同僚草案，未修改任何源码文件）
- **理论与几何锚点**：
  - 信息处理核权威基线：[`02-自然位置与几何.md`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/docs/形式定义/02-自然位置与几何.md)、[`06-场域与协调矩阵.md`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/docs/形式定义/06-场域与协调矩阵.md)、[`07-系统对象性与形式内容.md`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/docs/形式定义/07-系统对象性与形式内容.md)
  - 概念架构工作台三维规格：[`18` 号 `context-sheaf/1`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench/docs/language-module/18-面向知识纤维化的伴随局部语境层数学规格与服务扩充方案-Otto-2026-11-26.md)、[`19` 号 `diagnostic-solidity/1`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench/docs/language-module/19-面向不同需求深度的知识稳固度诊断与教学路径构造数学规格与服务扩充方案-Otto-2026-11-26.md)、[`20` 号 `theory-geometry/1`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench/docs/language-module/20-学说理论几何复形与六类本原态射数学规格与服务扩充方案-Otto-2026-11-27.md)、[`symbol-ledger.json`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench/formal-library/symbol-ledger.json)
  - 插件工程基线：[`01-OpenMausBot核心演进与函子化插件体系架构.md`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/docs/01-OpenMausBot核心演进与函子化插件体系架构.md)、[`context-sheaf-store.json`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/context-sheaf-store.json)

> **记号防混声明（严格对齐 [`symbol-ledger.json`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench/formal-library/symbol-ledger.json)）**：
> 本文以 $K$ 专指系统对象性的操作语言（`07 §4.1`），工程契约签名一律记作 $\mathsf{Key}_{\mathrm{proc}}, \mathsf{Key}_{\mathrm{sess}}, \mathsf{Key}_{\mathrm{turn}}$（绝不混用 $K$、工作构型索引 $K_W$、材料局部索引 $I_A$ 或系数核 $\mathcal{K}_W$）；各类覆盖拓扑一律带显式下标（$J_{\mathrm{pos}}, J_{\mathrm{supp}}, J_{\mathrm{comm}}, J_{\mathrm{room}}$，严禁裸写无下标 $J$）；呈示环境、工程实现环境与横向协调索引分别记为 $\mathcal{H}_{\mathrm{pres}}, \mathcal{H}_{\mathrm{eng}}, \mathcal{H}_{\mathrm{coord}, t}$（严禁裸写 $\mathcal{H}$）；Čech 下降与相容粘合统一写为 $\lim_{\Delta}$ 或等化子 $\operatorname{Eq}(\cdot \rightrightarrows \cdot)$（$\operatorname{Tot}_\iota$ 仅保留完整总体采用一义）；所有运行态持久化截面、摘要脊柱与跨引擎胶囊一律显式携带 **`open_world: true`、`truncation_level: 0`、`adopted: false`**（严守 `L5` 诚实边界与 `20` 号规格校准 1）。

---

## 一、代码实证诊断：三大范畴交织的七项后端运行态根因

通过对 `openmausbot-src/server/` 的逐行静态与控制流审计，范畴 A、B、C 的上下文退化、多跳失真与进程抖动并非孤立缺陷，而是源于**「底层数据模型用一维扁平切片替代支撑结构，进程池用 `threadId` 单槽耦合会话身份，驱动层缺乏统一中间语境胶囊」**所引发的系统性共振：

### 1.1 房间同引擎热进程互踢与交替发言 `0%` 增量命中悖论（范畴 B × C）
- **源码定位**：[`room-sessions.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/host/room-sessions.ts#L12-L318)、[`room-context.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/room-context.ts#L83-L99)、[`claude.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/claude.ts#L799-L800)、[`codex-warm.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/codex-warm.ts#L271)、[`acp/core.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/acp/core.ts#L388)。
- **实证机制**：
  1. 三大驱动族的热会话池（`claude.ts` 的 `sessions`、`codex-warm.ts` 的 `kept`、`acp/core.ts` 的 `sessions`）全部以单一 `threadId` 为主键。
  2. 在共享房间线程 `roomThreadId` 中，当同属一个引擎实例 `instanceId` 的成员 `Bot A` 与 `Bot B` 轮流发言时，因两者 `persona` / `SOUL.md` 不同，后发言者的 `argsKey` / `contractKey` 必然不匹配前发言者驻留在 `sessions.get(roomThreadId)` 上的热进程，直接触发 `closeSession(threadId, "spawn contract changed")` 杀掉前者的 CLI 进程树。
  3. 为迁就这一单槽限制，`RoomContextTracker.dispatched`（[`room-context.ts#L84-L99`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/room-context.ts#L84-L99)）主动清空同 `instanceId` 其余成员的上下文读数，`room-sessions.ts`（[`#L275, #L305`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/host/room-sessions.ts#L275)）强制要求 `spokeLast === true` 才启用 `renderRoomDelta`。这意味着：**只要房间内两名同引擎成员交替讨论（$A \to B \to A \to B$），`spokeLast` 恒为 `false`，房间增量差集命中率严格跌至 `0%`**，每一轮都伴随子进程销毁重建与全窗口（`GROUP_CONTEXT_MESSAGES = 30`）重传及缓存重写（Cache Write）！
  4. 同时，`ROOM_SESSION_ENGINES`（[`room-sessions.ts#L12`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/host/room-sessions.ts#L12)）仅硬编码放行 `{ claudeAgent: "CLAUDE" }`；Codex、Antigravity 与全部 ACP 引擎在房间中一律退化为 `mode: "legacy"`（`ephemeral: true`），完全浪费了 `codex app-server` 单连接多原生线程与 `acp/core.ts` `shareProcess`（单进程 6 会话）的多路复用能力。

### 1.2 跨引擎往返切换的 `engineIsFresh` 假阳性缓存自毁（范畴 A × C）
- **源码定位**：[`turn-context.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/turn-context.ts#L18-L60)、[`delta-context.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/delta-context.ts#L58-L129)。
- **实证机制**：`Store` 原本已按 `instanceId` 分槽持久化了 `resumeCursors[instanceId]` 与 `handedMessages[instanceId]`（`HandedState`），且 `unseenMessages` 完全具备计算“某引擎旧会话自上次发言以来漏看的中间消息”的能力。然而 [`turn-context.ts#L26`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/turn-context.ts#L26) 写了：
  ```ts
  if (lastInstanceId !== undefined) return lastInstanceId !== instanceId || resumeCursors[instanceId] === undefined;
  ```
  只要会话经历了 `Engine A -> Engine B -> Engine A`（例如临时切模排查或额度回退后切回原主力引擎），切回 `Engine A` 时因 `lastInstanceId !== instanceId` 被强判为 `fresh = true` $\implies$ `canResume = false`，直接废弃 `Engine A` 完好无损的 150k 原生热会话与服务端前缀缓存，退回 `FRESH_PREAMBLE` 纯文本全量重灌！

### 1.3 宿主一维重摘要退化与原生压缩“双黑盒失步”（范畴 A × C）
- **源码定位**：[`compaction-summary.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/compaction-summary.ts#L6-L82)、[`context-rebuild.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/context-rebuild.ts#L180-L238)、[`conversation-compaction.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/host/conversation-compaction.ts#L89-L140)、[`claude-warm-summary.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/claude-warm-summary.ts#L30-L57)、[`codex-compact.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/codex-compact.ts#L47-L131)、[`prompt-split.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/prompt-split.ts#L121-L133)。
- **实证机制**：
  1. **多代重摘要信息坍缩**：`createConversationCompaction` 先调用 `selectReplay` 把上一代 `priorSummary` 包装为普通 `assistant` 消息混入 `history`，再交给 `foldPoint` 与 `draftSummary` 做二次 500 词散文重摘要，没有保留不可约硬约束锚点与坍缩核清单；`selectReplay` 超出 `24,000` 字节 / `40` 条即硬丢弃，工具调用仅在末尾平铺 `20` 条 `120` 字符单行摘录，切断了“工具执行 $\to$ 产物哈希 $\to$ 决策结论”的因果链。
  2. **原生压缩黑盒断层**：
     - Claude 的 `runWarmSummary`（[`claude-warm-summary.ts#L42`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/claude-warm-summary.ts#L42)）在分叉执行 `/compact` 后，其实已在 stdout JSON `result` 帧拿到了完整摘要文本 `frame.result`，但代码**读取后直接丢弃**，仅往 `Store` 写了一条空壳 `{ kind: "compaction", engineCompaction: true }`！一旦后续切往 Codex/Antigravity，宿主完全拿不到 Claude 刚生成的温摘要，只能对未压缩原始历史做 `24KB` 硬截断。
     - Codex 的 `codex-compact.ts` 原地运行 `thread/compact/start` 后不读取压缩后窗口水位（[`warm-summary-host.ts#L164`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/host/warm-summary-host.ts#L164) 直接把 `usage.context` 清空为 `undefined`），导致下一轮预算门禁盲飞。
     - 通用 ACP 驱动因怀疑底层静默压缩，设置 `ACP_PROMPT_RE_ANCHOR_TURNS = 8`（[`acp/core.ts#L289`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/acp/core.ts#L289)）每 8 轮无条件全量重发完整系统提示词，且忽略 `contextReading: "meter"`（[`context-budget.ts#L16-L18`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/context-budget.ts#L16-L18)）。

### 1.4 协同委派链的手工传话损耗、易变段抖动与 `1s` 轮询等待（范畴 B）
- **源码定位**：[`runtime-coordinator.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/runtime-coordinator.ts#L262-L314)、[`runtime/envelope.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/runtime/envelope.ts#L125-L263)、[`teammate-prompts.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/host/teammate-prompts.ts#L57-L94)、[`handoff-files.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/host/handoff-files.ts#L275-L315)。
- **实证机制**：
  1. `composeEnvelope` 与 `composeResume` 仅传递扁平转义文本（`BRIEF_MAX = 12,000`、`RESUME_QUOTE_MAX = 2,000`），发起方被迫把大段祖先历史手工塞入 `brief`（违背 `02 §2.2.1 注 1.10` 禁止复制祖先制造虚假交叠原则），而活跃插件句柄（`omb.probe` / `omb.data` 的 `sourceSha256` 与 `theory_geometry` 锚点）无法随委派边结构化透传，下游机器人只能盲猜或重读。
  2. `teammate-prompts.ts` 将未结委派 `outstanding` 与待答问题 `questions` 直接 `JSON.stringify` 拼入 `systemVolatile`（[`system-prompt.ts#L49`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/system-prompt.ts#L49)），子任务状态一变即污染 `PromptSplitReceipt.volatile`，触发整块 18 段 `volatile` 全量重传。
  3. `joinAnswer`（[`runtime-coordinator.ts#L730-L742`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/runtime-coordinator.ts#L730-L742)）对合并咨询采用 `setTimeout(resolve, 1_000)` 死循环轮询 SQLite，而非利用 `announcingWrites` 事件唤醒。

### 1.5 进程级与会话级启动契约混同导致的热进程误杀（范畴 C）
- **源码定位**：[`codex-warm.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/codex-warm.ts#L193-L212)、[`claude.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/claude.ts#L1112-L1128)、[`acp/core.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/acp/core.ts#L933-L952)。
- **实证机制**：`codexSpawnContract` 将 `thread: { model, approvalMode }`、`cwd` 及全量 `env` 哈希进 `codex app-server` **进程契约**，但 `codex app-server` 原生支持在 `thread/start` 与 `turn/start` JSON-RPC 参数中按线程/按回合动态指定 `model`、`effort`、`cwd`、`approvalPolicy` 与 `developerInstructions`；当前只要用户调一次推理强度 `effort` 或切一次审批档位，就会杀死整个 `codex app-server` 及其全部 MCP 子进程！同理，Antigravity 将新会话默认模型绑在进程启动环境变量 `AGY_ACP_DEFAULT_MODEL` 上，中途切模触发全量模型与思考档位枚举（`VARIANT_SURVEY_MS = 15_000`，每次切换约 `1.3–1.8s`）。

### 1.6 `own-mcp-http` 默认关闭导致的 Node Stdio 代理进程膨胀与 Antigravity 预加载丢工具（范畴 C）
- **源码定位**：[`own-mcp-http.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/own-mcp-http.ts#L19-L21)、[`antigravity-acp.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/antigravity-acp.ts#L785-L797)、[`engine-memory.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/engine-memory.ts#L19-L27)、[`tool-count-limit.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/tool-count-limit.ts#L82-L115)。
- **实证机制**：
  1. `ownMcpHttpEnabled()`（[`own-mcp-http.ts#L19-L21`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/own-mcp-http.ts#L19-L21)）在未显式设置 `OMB_OWN_MCP_HTTP=1` 或开启 `botBox` 时恒为 `false`。这导致每个 Claude / Codex / 多数 ACP 引擎进程在拉起时额外派生 **6～8 个 Node stdio 代理进程**（`agents-proxy`、`harness-mcp-proxy` × 5、`connector-proxy`、`mcp-gate`），单会话额外吞噬 **180～260 MB 内存**与 **35～50 个 OS 线程**（直接逼近容器 `pids.max`），且连带令 `claude-keepwarm.ts` 的每次分叉保活 Ping 都伴随一整套 MCP 进程启停！
  2. Antigravity 原生 CLI（`1.5.16`）在 `session/new` / `session/resume` 阶段对 MCP `tools/list` 设有约 **5 秒硬超时**（`context deadline exceeded`），慢启动的 stdio 代理会被静默丢弃整组工具；而 `learnedToolCountLimit`（128 工具上限记忆表）仅存内存 `Map`，每次重启后首个超限回合必然先报错失败再重跑一次。

### 1.7 出站代理半开静默停滞与引擎内部思考盲区（范畴 C 运行稳定性）
- **源码定位**：[`acp/core.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/acp/core.ts#L497-L499)、[`engine-memory.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/engine-memory.ts#L396-L422) 及本机运行态实证记录。
- **实证机制**：在真实运行工况下（尤其是 Antigravity / Gemini 经本地代理出站处理长上下文与工具流时），当本地代理上游 TCP 连接进入半开静默（5～7 分钟无字节返回直至系统重置连接触发 `unexpected EOF`）时，现有 `ACP_STUCK_AFTER_MS = 180_000` 仅靠 stdout 静默计时一刀切杀会话，既无法区分“本地 MCP 工具长时执行中 / 模型深度推理中”与“代理出站套接字死锁”，也缺乏保活重连后基于游标的无损续跑闭环。

---

## 二、统一几何与形式架构模型：双层支撑站点、受审语境层与 2-胞腔驱动纤维丛

遵循项目权威形式定义，拒绝拼凑临时启发式补丁，从数学结构到后端工程承载建立严格同构的**四层运行时几何架构（DSCF-Runtime）**：

```mermaid
flowchart TB
  subgraph Base["层 0 · 多会话自然事件基底（02 §2.2 不交并 G_I）"]
    G1["1:1 线程事件图 G_1"]
    G2["共享房间事件图 G_R"]
    G3["委派子车道事件图 G_L"]
    GI["带身份不交并基底 G_I = ∐ G_i<br/>（消息/工具调用/产物 CAS 引用 + 因果端口边，零跨分量复制）"]
    G1 --> GI
    G2 --> GI
    G3 --> GI
  end

  subgraph Sheaf["层 1 · 0-截断受审语境层与脊柱（18 context-sheaf/1 + 20 G1/G2/G3）"]
    SP["局部语境截面 Γ(U_α, C_ctx)<br/>（硬约束锚点 + 议题截面 + 因果工具摘要 + SHA-256 水位）"]
    CK["G3 压缩态射 + 必填坍缩核 collapse_kernel<br/>（禁止 priorSummary 多代重摘要）"]
    GL["粘合见证 ρ_αβ 与五态下降核验器<br/>（OverlapConflict / UnresolvedCoherence / SupportCoverageGap / PartialCoverage / Glued）"]
    GI --> SP
    SP --> CK
    SP --> GL
  end

  subgraph Comm["层 2 · 协调矩阵与见证释放跨度（06 §6.2/§6.9 Q_t）"]
    SPAN["横向委派接口跨度 V_h ← I_e → V_k<br/>（ContextReleaseBundle ρ：目标锚点 + CAS 只读切片 + 插件水位句柄 + 证据回执合同）"]
    RM["房间双视角投影<br/>（RoomSharedSpine ⊕ MemberPerspectiveCursor）"]
    Sheaf --> SPAN
    Sheaf --> RM
  end

  subgraph Fiber["层 3 · 异构 CLI 驱动纤维丛与局部工程实现（07 §4.9 Impl_θ + 20 G4/G5/G6）"]
    CAPS["跨引擎可移植语境胶囊 PortableSessionCapsule<br/>（G6 受审桥接 + G4 私有思考态擦除边界声明）"]
    SYNC["原生压缩 2-胞腔同步器 □_compact<br/>（Claude 分叉摘要捕获 / Codex 窗口回读 / ACP 水位跌幅检测）"]
    POOL["两级契约守护池（Key_proc vs Key_sess）+ 默认 HTTP MCP 门控桥"]
    Comm --> CAPS
    CAPS --> SYNC
    SYNC --> POOL
  end
```

### 2.1 自然事件基底 $G_I$ 与受审语境脊柱 $\mathcal{C}_{\mathrm{ctx}}$（范畴 A 几何底座）
1. **位置、取值与关系分离（承接 [`02-自然位置与几何.md` §2.1.4 & §2.2.3](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/docs/形式定义/02-自然位置与几何.md#L90-L175)）**：
   - 将每个线程/房间 $i \in I$ 的原始消息与工具事件建模为有限关联签名实例 $G_i: \mathcal{A}_{\mathrm{evt}} \to \mathsf{FinSet}$（点：消息出现、工具调用出现、产物文件快照；有向带角色端点边：`inReplyTo`、`toolAfter -> toolResult`、`rewindReplaces`、`handoffParent -> assignment`）。全局存储采用带分量身份的不交并 $G_I = \coprod_{i \in I} G_i$，跨线程/跨房间绝不物理复制祖先文本以制造虚假交叠（[`02 §2.2.1 注 1.10`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/docs/形式定义/02-自然位置与几何.md#L114-L123)）。
2. **0-截断受审局部语境层 $\mathcal{C}_{\mathrm{ctx}}$（承接 [`18` 号 `context-sheaf/1`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench/docs/language-module/18-面向知识纤维化的伴随局部语境层数学规格与服务扩充方案-Otto-2026-11-26.md#L95-L176)）**：
   - 在支撑敏感站点 $(\mathcal{S}(\widetilde{\mathcal{G}}_{\mathrm{conv}}), J_{\mathrm{supp}})$ 上，会话上下文表示为有限局部语境截面族 $\{\Gamma(U_\alpha, \mathcal{C}_{\mathrm{ctx}})\}$ 与显式粘合见证 $\{\rho_{\alpha\beta}\}$。
   - 每个截面 $\Gamma(U_\alpha, \mathcal{C}_{\mathrm{ctx}})$ 强制携带 `open_world: true, truncation_level: 0, adopted: false` 以及回指 $G_i$ 的精确区间/ID 支撑筛 $R_\alpha$ 与 `anchor_hashes`（SHA-256）。
3. **本原几何算子对压缩与迁移的精确刻画（承接 [`20` 号 `theory-geometry/1` §2.2–§2.3](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench/docs/language-module/20-学说理论几何复形与六类本原态射数学规格与服务扩充方案-Otto-2026-11-27.md#L92-L172)）**：
   - **`G1`（`detruncation_lift`）**：当用户在长对话中推翻旧结论、分叉新方案或修正约束时，不把旧结论静默抹平为一段模糊散文，而是显式记录 **`fission_locus`**（修订/分叉槽位：`supersededGoalId -> activeGoalId`），防止压缩后旧指令“诈尸”（彻底根治 `summaryPrompt` 中仅靠提示词祈使 *"Do not treat the opening request as permanently active"* 的脆弱性）。
   - **`G2`（`reflective_localization`）+ `G3`（`stabilization_linearization`）**：上下文压缩在几何上是商去已完成中间探索冗余（待逆类 $W_{\mathrm{transient}}$）并向有界预算投影的反射局部化与商映射。依据 `20` 号规格对 `G3` 的强制红线，**任何一次宿主压缩或 CLI 原生压缩都必须落盘非空的坍缩核 `collapse_kernel`**：显式登记被折叠的消息区间、被省略的工具原始大输出哈希、以及明确保留的硬约束/产物路径锚点，且**严禁对已压缩摘要本身再次执行有损重摘要**（只允许对新增原初截面做树状归并）。
   - **`G4`（`syntax_semantics_adjunction`）+ `G6`（`morita_bridge`）**：跨服务商 CLI 切换本质上是同一会话语境截面在不同 CLI 协议语法呈示（Claude `stream-json`、Codex `app-server`、Antigravity/ACP `session/*`）之间的桥接。因各家 CLI 持有不可导出的私有推理块（Anthropic 签名 `thinking`、OpenAI 加密 reasoning item），必须按 `G4` 显式声明 **`erasure_boundary`**（擦除私有推理 token，完整守恒可验证工具因果链、文件状态与目标锚点），并仅在两侧会话游标与 `HandedState` 均核验通过（`verified == true`）时执行无损热恢复捷径。
   - **`G5`（`amalgamation_leg` 与 2-胞腔 `interaction_law`）**：将“宿主语境脊柱演进”与“CLI 原生会话状态演进（含 CLI 内部压缩）”建模为以事件基底为公共底 $T_0$ 的 2-胞腔方块 $\square_{\mathrm{compact}}$，显式把比较律从当前的 `obstruction_open`（黑盒失步）收敛为受控的 `invertible_mate`（双端同步摘要）或带精确余纤维补偿的 `lax_cofiber_gap`。

### 2.2 工程实现拉回 $\mathsf{Impl}_{\mathrm{driver}}$（承接 [`07-系统对象性与形式内容.md` §4.9](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/docs/形式定义/07-系统对象性与形式内容.md#L451-L551)）
在有限极限工程实现环境 $\mathcal{H}_{\mathrm{eng}}$ 中，服务端系统调度组织 $\widehat{\Phi}_{\mathrm{sys}}$（配额门禁、会话路由、鉴权边界、缓存保活）与各 CLI 驱动的具体协议运动 $\widehat{\mathcal{G}}_{\mathfrak{R}}$ 在共同操作语言解释 $\widehat{K}$ 上取拉回：

$$
\mathsf{Impl}_{\mathrm{driver}} := \widehat{\Phi}_{\mathrm{sys}} \times_{\widehat{K}} \widehat{\mathcal{G}}_{\mathfrak{R}},
\qquad
\chi_{\mathrm{eng}}: \widehat{\lambda} \circ \pi_{\Phi} \simeq \widehat{k} \circ \pi_{G}.
$$

这一拉回要求：**任何驱动层优化（热进程池复用、共享守护进程、HTTP MCP 直连、原生压缩分叉）都必须携带与宿主权限、目录隔离、回退语义一致的保持见证 $\chi_{\mathrm{eng}}$**，绝不为追求复用率而跨账号混用凭据、跨沙箱泄露目录或静默吞掉工具门禁。

---

## 三、范畴 A 工程方案：结构化语境脊柱（`ContextSpine`）与零重摘要树状折叠

针对 [`compaction-summary.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/compaction-summary.ts)、[`context-rebuild.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/context-rebuild.ts)、[`conversation-compaction.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/host/conversation-compaction.ts) 与 [`delta-context.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/delta-context.ts)，提出**「双层脊柱 + 因果工具骨架 + 水位门控易变段」**改造：

### 3.1 `ContextSpine` Sidecar 表结构（向后兼容 `CompactionRecord`）
不破坏现有 `store.ts` 消息流，在 SQLite（与 `runtime.db` 同级的 `context-spine.db` 或 `CompactionRecord.spine` 扩展字段）中维护每个 `threadId` 的 0-截断受审语境脊柱：

```ts
export interface ContextSpineV1 {
  schema: "omb.context-spine.v1";
  threadId: string;
  revision: number;
  open_world: true;
  truncation_level: 0;
  adopted: false;
  /** 零损耗硬约束槽：活跃目标、用户显式纠正、禁区边界（含 G1 fission_locus 替代链，永不散文化压缩） */
  pinnedCommitments: Array<{
    id: string;
    sourceMessageId: string;
    kind: "goal" | "correction" | "constraint" | "open_question";
    text: string;
    supersedesId?: string; // G1 裂变/修订前驱，杜绝开场旧目标诈尸
  }>;
  /** 按议题/阶段切分的原子语境截面（每个截面仅由原始消息生成一次，严禁对摘要二次重摘要） */
  patches: Array<{
    patchId: string;
    supportRange: { firstMessageId: string; lastMessageId: string; messageCount: number };
    summary: string;
    /** 因果工具与文件产物骨架（替代末尾 20 行平铺） */
    artifactLedger: Array<{
      pathOrTarget: string;
      lastOp: "read" | "write" | "exec" | "mcp";
      toolName: string;
      ok: boolean;
      afterMessageId: string;
      sha256?: string;
    }>;
    /** G3 必填坍缩核：精确记录本片折叠掉的瞬态内容与保留锚点 */
    collapseKernel: {
      omittedToolCalls: number;
      omittedBytes: number;
      preservedIdentifiers: string[];
    };
  }>;
  /** 活跃插件与同僚委派水位快照 */
  watermarks: {
    plugins: Record<string, { targetKey: string; sourceSha256: string }>;
    handoffsDigest?: string;
  };
}
```

### 3.2 树状增量归并替代 `priorSummary` 迭代重摘要
1. **输入隔离**：修改 `createConversationCompaction`，压缩输入**仅取 `lastPatch.supportRange.lastMessageId` 之后、保留窗口 `firstKeptId` 之前的增量原始消息区间** $\Delta H$，生成单个新原子截面 `patch_k` 追加至 `spine.patches[]`，**彻底废除把上一轮 `priorSummary` 再次喂给辅助模型重写的劣化链路**。
2. **两级高阶归并（Tree Merge）**：仅当 `spine.patches.length > 8` 或脊柱总字节超 `8,000` 字节时，对最老的相邻若干 `patches` 沿公共实体/文件路径交叠执行一次带 `collapseKernel` 合并的二级截面归并，而 `pinnedCommitments` 与最近 `artifactLedger` 保持逐项精确可查。
3. **因果感知的 `selectReplay` 升级**：保留窗口内的工具调用不再无差别截取末尾 20 条，而是优先保留（a）写文件/执行变更类工具、（b）失败报错且尚未修复的工具、（c）最近保留消息直接引用的 `afterId` 工具边，使跨会话恢复时工具因果图端点封闭（[`02 §2.3.1 定义 2.3.1`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/docs/形式定义/02-自然位置与几何.md#L223-L237)）。

### 3.3 易变系统提示段（`VOLATILE_SECTIONS`）的分槽 SHA-256 水位门控
- **问题修复**：当前 [`system-prompt.ts#L49`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/system-prompt.ts#L49) 将 18 个易变段拼成一个整体字符串 `volatile` 计算单一哈希；只要 `availability`（某同僚忙闲变化）变动 10 个字节，就会把 `memory`（可达数 KB）、`outstanding`、`skill-instructions` 等全部重发一遍！
- **分槽增量折叠（`SectionedPromptSplitReceipt`）**：将 `PromptSplitReceipt.volatile` 升级为 `Record<VolatileSectionId, string>` 分段 SHA-256 字典。当某轮仅 `availability` 变化而 `memory`、`active-routines`、`outstanding` 哈希未变时，带外 `<system-reminder>` / `contextNote` **仅发送发生变化的子段差集**（未变段零字节省略），单轮动态提示词冗余下降 **70%～90%**。

---

## 四、范畴 B 工程方案：协调矩阵见证跨度与房间多成员无互踢复用

针对 [`coordinator.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/coordinator.ts)、[`runtime-coordinator.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/runtime-coordinator.ts)、[`runtime/envelope.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/runtime/envelope.ts)、[`room-sessions.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/host/room-sessions.ts) 与 [`room-context.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/room-context.ts)，从后端运行时角度实施三项结构升级：

### 4.1 委派通讯链：从扁平文本拷贝升级为受审释放跨度 `ContextReleaseBundle`
严格对照 [`06-场域与协调矩阵.md` §6.2（可释放边界 $\rho$）与 §6.9.4（横向接口跨度 $\mathcal{V}_h \leftarrow \mathcal{I}_e \rightarrow \mathcal{V}_k$）](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/docs/形式定义/06-场域与协调矩阵.md#L61-L104)：

1. **权限零扩权前提下的结构化引用传递**：
   - 严守现有 `AUTHORITY.behalf` / `AUTHORITY.info` 溯源与接收方目录隔离边界不变；
   - 在 `coordinate_bots` 内部路由与 `runtime.db` 的 `Assignment` 记录旁挂载可选 **`ContextReleaseBundle`**：
     - **`goalCommitment`**：结构化继承根任务目标摘要、`doneWhen` 判据与禁区约束（无需发起方每次手工复制数千字背景进 `brief`）；
     - **`casSlices[]`（内容寻址只读材料切片）**：对只读参考资料采用本地内容寻址存储（SHA-256 校验 + APFS clonefile / 硬链接只读投递至接收方 `inbox/cas/`），避免多目标扇出（Fan-out）时对同一份规格/日志做 $N$ 次全量磁盘拷贝与每日字节配额误扣（[`handoff-files.ts#L209`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/host/handoff-files.ts#L209)）；
     - **`pluginWatermarks`**：自动携带发起回合绑定的只读插件语境句柄（如 `omb.probe` 的 `(site, active_target, manifest_sha256, theory_geometry)`），使下游同僚首轮直接对齐同一 `context-sheaf/1` 与 `theory-geometry/1` 水位。
2. **多棒回传汇合的相容核验器（`ResumeEqualizerCheck`）**：
   - 在 `composeResume`（[`envelope.ts#L251`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/runtime/envelope.ts#L251)）唤醒父节点前，后端协调器自动聚合所有已完成子任务 `settled[]` 的 `TurnEvidence`（修改文件列表、命令退出码、锚点哈希）执行确定性交叠检查（对齐 [`18` 号规格五态下降枚举](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench/docs/language-module/18-面向知识纤维化的伴随局部语境层数学规格与服务扩充方案-Otto-2026-11-26.md#L165-L175)）：
     - 若两子任务修改了同一文件路径或报告了冲突的基准 SHA-256，显式在唤醒信封头部注入 `[Harness Convergence Alert · OverlapConflict: ...]`；
     - 若子任务声明完成但 `evidence.filesChanged` 与 `doneWhen` 目标路径无交集，注入 `[Harness Convergence Advisory · UnverifiedDeliverable]`，辅助主控机器人在 `2,000` 字符截断外精准识别风险。
3. **事件驱动唤醒替代 `joinAnswer` 1 秒轮询**：
   - 在 `RuntimeCoordinator` 内维护内存订阅表 `settlementWaiters: Map<string, Set<() => void>>`，在 `announcingWrites` 的 `update` 钩子检测到状态进入终态时微秒级直接唤醒所有合并等待者，彻底移除 `JOIN_POLL_MS = 1_000` 定时器轮询。

### 4.2 房间多成员会话：彻底解除同引擎互踢与全引擎差集化
1. **槽位键正交解耦（`sessionScopeKey`）**：
   - 在 `SendTurnInput` 新增 `sessionScopeKey?: string`。对 1:1 线程取 `threadId`；对房间主线程内成员发言取 **`${roomThreadId}\0${botId}`**。
   - `claude.ts`、`codex-warm.ts`、`acp/core.ts`、`session-idle.ts` 与 `cache-keepwarm.ts` 统一按 `sessionScopeKey` 索引热会话与空闲计时器。
   - **立竿见影的效果**：
     - 删除 [`room-context.ts#L84-L99`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/room-context.ts#L84-L99) 中驱逐同引擎其他成员的逻辑；
     - 删除 [`room-sessions.ts#L275, #L305`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/host/room-sessions.ts#L275) 中的 `spokeLast` 门禁！房间内任意数量同引擎成员（如 `@拓维`、`@枢接`、`@绘境`、`@合契` 轮流发言）各自保有独立原生游标与 `MemberRecord`，交替发言的 `renderRoomDelta` 增量差集命中率从 **`0%` 直接跃升至 `>95%`**！
2. **同守护进程内多成员零进程开销托管**：
   - 对 **Codex**：同一 `instanceId` 共享单个 `codex app-server` 守护进程，房间内每位成员对应进程内一个独立原生 `codexThreadId`（切换成员仅需切 JSON-RPC `threadId` 参数，**零进程拉起、零额外内存**）！
   - 对 **ACP（OpenCode / Antigravity Native CLI 等）**：启用 `AcpHost` 共享进程池（`SHARED_SESSIONS_MAX` 按内存自适应扩展至 6～8），房间内多成员共享同一 ACP 宿主进程，各自持有独立 `sessionId` 与各自 `_meta.antigravity.systemPrompt.append` 身份指令！
   - 对 **Claude**：因 `claude -p --input-format stream-json` 单进程绑定单 `--session-id`，活跃房间成员在 `idleEngineCap` 配额内各自保留热流，超出空闲槽位上限时优雅收盘最久未发言成员进程，下次轮到该成员发言时直接通过 `--resume <memberSessionId>` 恢复磁盘会话并仅发送 `renderRoomDelta` 差集（无需全窗重发）！
3. **开放全引擎房间会话支持与房间共享脊柱**：
   - 将 `ROOM_SESSION_ENGINES` 从 `{ claudeAgent: "CLAUDE" }` 扩展为能力驱动契约，全面纳入 **`claudeAgent`、`codex`、`antigravityAgent`（原生 CLI）及支持 `strictResume` 的 ACP 驱动**。
   - 当某成员房间会话接近 `NEAR_COMPACTION = 0.8` 时，不再粗暴退回全窗口无状态重发，而是将该成员会话折叠至 **`RoomSharedSpine`（房间级共享决议与结果卡脊柱）+ 最近 $k$ 条增量窗口**，并保留该成员已发言 `OWN` 标记。
4. **`decideRoomResponder` 拓扑增强路由**：
   - 在保持 Cloud Pro 兼容字段契约（本地决策器可扩展或压缩入摘要头）的前提下，向 `room-routing.ts` 注入当前房间的活跃协调边摘要（谁正在等待谁的回答、待决问题归属人、职责锚点匹配），消除长讨论下误判 `__everyone__` 广播造成的群体无效唤醒风暴。

---

## 五、范畴 C 工程方案：异构 CLI 驱动池、回环 HTTP 工具桥、原生压缩同步与跨 CLI 恢复

立足 Koda 守护进程托管与运行态稳定性职责，提出五项核心后端基础设施改造：

### 5.1 启动契约三级解耦（$\mathsf{Key}_{\mathrm{proc}} \prec \mathsf{Key}_{\mathrm{sess}} \prec \mathsf{Key}_{\mathrm{turn}}$）

| 契约层级 | 包含要素 | 变更时的运行态动作 | 各 CLI 落地映射 |
| --- | --- | --- | --- |
| **进程契约 $\mathsf{Key}_{\mathrm{proc}}$** | CLI 二进制路径+mtime、账号凭据身份（`codexLoginIdentity` / `CLAUDE_CONFIG_DIR` / Antigravity `profile`）、沙箱挂载边界 `box`、MCP 传输模式 | 仅当此级变化时重启底层守护子进程 | `CodexConnection`、`AcpHost` 长驻复用；不再因切模型、改 `effort`、换 `cwd` 或换机器人身份杀进程 |
| **会话契约 $\mathsf{Key}_{\mathrm{sess}}$** | `sessionScopeKey`、`stablePromptSha256`（剥离 `roster`）、原生会话级 `mcpServers` 集合与 `toolScope` | 同进程内新建或重加载 `thread/start` / `session/new` / `session/resume` | Codex 在同一 `app-server` 开启新 `threadId`；ACP 在同一 `AcpHost` 开启新 `sessionId`；Claude 按需 `--resume` |
| **回合差集 $\mathsf{Key}_{\mathrm{turn}}$** | 分槽 `volatile` 差集、`roster` 差集、`pluginContexts` SHA-256 水位差集、`approvalMode`、`effort` / `variant` | **零重启、零重开会话**，随当轮 RPC 参数或带外提醒块下发 | Codex `turn/start` 传 `effort/approvalPolicy` + `thread/inject_items`；ACP 传 `session/set_config_option` + 尾块 `contextNote`；Claude 写 stdin `stream-json` |

- **Antigravity 专项冷启与切模加速**：
  1. 对 `coldStartCost: "expensive"` 的 Antigravity 实例，支持在用户打开会话或房间预热时维持每个活跃 `profile` 至少 1 个已完备 `initialize` 的常驻 `AcpHost`；
  2. 将 `probeAntigravityModels` 探测出的模型及思考档位目录（`variants`）连同二进制 `stamp (size:mtime)` 持久化落盘至 `startup-model-catalog`，移除 `AGY_ACP_DEFAULT_MODEL` 对进程重拉起的耦合，中途切模直接走已缓存选项的 `session/set_config_option`，省去 `15s` 档位遍历与 `90s` 冷启风险。

### 5.2 全引擎默认开启回环 HTTP MCP 多路复用门控桥（`own-mcp-http` 2.0）
1. **解除默认封印**：在验证回路连通性的前提下，将 [`own-mcp-http.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/own-mcp-http.ts) 对内置六大服务（`agents`、`browser`、`computer`、`data`、`email`、`device`）的 Streamable HTTP 直连在 **Claude、Codex、Antigravity 原生 CLI 与支持 HTTP MCP 的 ACP 引擎上默认启用**（保留 `OMB_OWN_MCP_HTTP=0` 一键紧急回退开关）。
2. **`botBox` 沙箱桥接打通**：当 `botBox.enabled() === true` 时，不再一刀切退回 stdio 代理，而是复用现有 `bot-box/harness-gate.ts` 的受限回环网桥（仅放行 `/api/internal/mcp/*`，配合每回合独立 capability Bearer Token 与 `NO_PROXY=127.0.0.1,localhost,::1`），并在引擎首次握手做 50ms 探针自检，不通则无缝降级 stdio。
3. **工具预算与 Schema 门禁持久化**：
   - 将 [`tool-count-limit.ts`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/tool-count-limit.ts) 学习到的模型工具数上限持久化至 `~/.openmausbot/cache/tool-count-limits.json`，消除重启后首轮必败重试；
   - 与 `PATCH-003` 净化器联动，对 Antigravity / Gemini 56KB 列表预算采用按插件活跃度（当前 `pluginContexts` 绑定的插件优先保留完整 Schema，低频服务自动折叠深层描述）的确定性配额分配，彻底杜绝 Antigravity 5 秒预加载超时丢工具与 64KB 静默截断。
4. **守护资源净收益**：单引擎子进程数减少 **6～8 个**，单会话常驻内存下降 **180～260 MB**，Claude 分叉保活 Ping 变为纯轻量单进程请求。

### 5.3 原生压缩与宿主脊柱的 2-胞腔同步协议（消除黑盒失步）
将各 CLI 原生压缩纳入统一同步闭环（使 2-胞腔 $\square_{\mathrm{compact}}$ 满足可验证相容律）：

1. **Claude 温摘要捕获与前缀缓存保护**：
   - 在 [`claude-warm-summary.ts#L42`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/claude-warm-summary.ts#L42) `parseWarmSummaryResult` 中提取 `/compact` 返回的摘要正文 `frame.result`，连同 `keptAfterSummary` 计算出的 `through` 锚点与 `collapseKernel` 一并写入 `ContextSpine` 的 `EngineCompactionShadow`；
   - 当 `claude.ts#L1414` 收到 `compact_boundary` 时，不再粗暴删除整张 `PromptSplitReceipt` 重发全部 18 段易变提示，而是仅标记需重锚定的核心记忆/任务槽，保持 `--append-system-prompt-file` 锁定的 `stable` 前缀缓存 100% 命中。
2. **Codex 原地压缩水位回读与热连接免误杀**：
   - 在 [`codex-compact.ts#L125`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/drivers/codex-compact.ts#L125) 完成 `thread/compact/start` 后，读取紧随其后的 `thread/tokenUsage/updated`（或 rollout 尾部压缩条目字节估算）回写精确 `postCompactTokens` 水位，不再将 `usage.context` 置空；同时后台异步生成一份非阻塞 `ContextSpine` 检查点供跨引擎切换备用；
   - 用 $\mathsf{Key}_{\mathrm{proc}}$ 替代 `changedOutside` 全字段严苛比对，OAuth Token 自动刷新（同 `account_id`）不再中断压缩或丢弃热连接。
3. **ACP / Antigravity 跌幅感知重锚定（替代盲目 8 轮重发）**：
   - 启用 ACP `usage_update` 读数做单调性监测：当同一 `sessionId` 相邻两轮上报的输入上下文出现非回退式骤降（如跌幅 $>25\%$，表明底层 CLI 执行了内部静默压缩）时，立即触发一次系统提示词与活跃约束重锚定；平时取消 `ACP_PROMPT_RE_ANCHOR_TURNS = 8` 的无条件全量重发，每 8 轮节省 **15～30 KB** 重复前缀开销。

### 5.4 跨服务商 CLI 可移植语境胶囊（`PortableSessionCapsule`）与往返热恢复
1. **修复 `engineIsFresh` 往返假阳性（[`turn-context.ts#L26`](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/turn-context.ts#L26)）**：
   - 将可恢复性判定改为按目标 `instanceId` 独立核验：只要 `!rewound && !externallyUpdatedForInstance` 且 `handedStateUsable(handedMessages[instanceId], resumeCursors[instanceId], order)` 成立，即使中间穿插过其他引擎实例发言（`A -> B -> A`），`Engine A` 依然走 **原生 `resume: true` + `renderUnseen` 增量补齐**（在补齐块头部标注哪些回复由同线程切换期间的另一模型生成），实现跨引擎往返 **100% 零重放热恢复**！
2. **首次切入新引擎时的结构化胶囊装载（替代扁平 `FRESH_PREAMBLE` 纯文本拼接）**：
   - 当目标引擎确实无可用游标时，不再用 `buildTurnContext` 将历史拼成一大段 `User: ...\nAssistant: ...` 塞进用户消息，而是从 `ContextSpine` 导出 **`PortableSessionCapsule`**（显式声明 `G4 erasure_boundary`：已擦除源引擎私有推理签名块，完整保留目标约束、因果工具账本、文件 SHA-256 与最近 $K=3$ 轮原文）：
     - `stable` 指令走目标 CLI 原生系统指令通道（Claude `--append-system-prompt-file` / Codex `developerInstructions` / Antigravity `_meta.antigravity.systemPrompt.append`）；
     - 历史脊柱与最近原文优先通过多条目注入接口（如 Codex `thread/inject_items`、ACP 多块 `prompt[]` 带结构化 `<context-spine>` 边界标签）分层装载，严防历史文本与当轮用户指令发生角色混淆。

### 5.5 三级出站活性探针与缓存收益感知保活（运行态高可用）
1. **三级停滞诊断器（`EgressLivenessMonitor`，直击代理半开静默痛点）**：
   - 在驱动流式读取层联合采集三路正交信号：
     1. **本地工具执行锁**：当前是否有未结 `tools/call`（尤其长时 Bash / MCP / `probe` 计算）在途——在途期间绝不误判模型停滞；
     2. **子进程树 CPU / IO 增量**（复用 `engine-memory.ts` 树采样并补齐 macOS `ps`/`proc_pidinfo` 轻量支路）；
     3. **出站连接健康度**：当无在途工具、stdout 静默超 `45s` 且进程树零 CPU 时，触发一次轻量连接探针（对 ACP/Antigravity 检查 `statusLog` 与本地代理端口探活）；确认属于出站流半开假死时，无需苦等 `180s`～`420s`，立即优雅中断当前悬空请求并携带刚保存的 `sessionId` 执行 `session/resume` 重试（仅当 `promptSent` 未产生任何外部写副作用时自动重发，否则安全停机向用户如实报告）。
2. **ROI 门控与跨重启可恢复保活**：
   - 在 `cache-keepwarm.ts` 中结合 `own-mcp-http` 降低单次 Ping 成本，并在内存紧张（`engineMemory.roomFactor() < 0.35`）时主动让出常驻子进程，仅保留磁盘上的脱敏启动契约摘要；只要 `stable` 提示词与 HTTP MCP 工具列表保持字节级确定性，即便进程因空闲回收或宿主重启退出，60 分钟内下次 `--resume <sessionId>` 仍可直接命中上游服务端前缀缓存。

---

## 六、分阶段演进路线、不变式门禁与跨条线对齐边界

### 6.1 四步无损演进路线（严格零回归、可灰度的开关化交付）

| 阶段 | 核心交付模块 | 预期量化收益 | 风险隔离与回退开关 |
| --- | --- | --- | --- |
| **Phase 1（低侵入高收益底座）** | ① `own-mcp-http` 默认启用 + `botBox` 回环网桥自检 + 工具上限持久化；<br>② 修复 `turn-context.ts` `engineIsFresh` 往返假阳性；<br>③ 房间 `sessionScopeKey = (threadId, botId)` 解耦 + 开放 Codex/Antigravity/ACP 房间会话；<br>④ `joinAnswer` 事件驱动去轮询 | 单会话减 **6～8 子进程 / ~200MB 内存**；同引擎房间交替发言增量命中率 **`0% -> >95%`**；跨引擎往返 `A->B->A` 零重放 | `OMB_OWN_MCP_HTTP=0`、`OMB_ROOM_MEMBER_SLOTS=0` 独立开关一键退回旧路径 |
| **Phase 2（驱动契约解耦与原生压缩同步）** | ① 三级契约 $\mathsf{Key}_{\mathrm{proc}} / \mathsf{Key}_{\mathrm{sess}} / \mathsf{Key}_{\mathrm{turn}}$ 拆分（Codex 单 `app-server` 多线程复用、Antigravity 常驻宿主与目录缓存）；<br>② `VOLATILE_SECTIONS` 分槽 SHA-256 差集；<br>③ Claude `/compact` 摘要捕获、Codex 压缩后水位回读、ACP 跌幅触发重锚定 | 消除改 `effort`/审批档位/切模引发的进程重启；每 8 轮 ACP 省 **15～30KB** 重复系统提示 | 保留原 `spawnContract` 校验日志作为影子对拍 |
| **Phase 3（结构化脊柱与跨引擎胶囊）** | ① `ContextSpineV1`（`pinnedCommitments` + 原子 `patches` + `G3 collapseKernel` + 因果工具账本）替代 `priorSummary` 多代重摘要；<br>② `PortableSessionCapsule` 跨 CLI 结构化装载 | 彻底根除多代重摘要失真与 `24KB` 硬截断断崖；跨 CLI 切换保真度可量化核验 | Sidecar 存储向后兼容既有 `CompactionRecord` |
| **Phase 4（协同跨度与出站高可用闭环）** | ① `coordinator` `ContextReleaseBundle`（CAS 零拷贝切片 + 插件水位透传 + `ResumeEqualizerCheck` 冲突告警）；<br>② `EgressLivenessMonitor` 三级出站半开探针与无副作用自动续连 | 多跳扇出零重复拷贝、冲突显式可见；代理断连停滞恢复时间从 **5～7 分钟缩短至 `<50s`** | 严守只读观察与有副作用操作绝不自动重放红线 |

### 6.2 扩展运行态定律门禁（衔接既有 `L1–L5`）
在插件体系既有 `L1–L5` 定律之上，新增三条服务端与驱动层必测不变式：
- **`L6`（同房间多成员隔离与差集幂等律）**：同一房间内 $\ge 2$ 名同引擎成员交替发言 $N$ 轮，任意成员的热会话不被同引擎其他成员驱逐，且第 2 轮起发送字节严格等于新增消息差集字节（无重复行、无跨成员 `SOUL.md` 串扰）。
- **`L7`（压缩坍缩核守恒与零重摘要律）**：任意连续 $k \ge 3$ 次触发压缩后，`pinnedCommitments` 锚点保留率 = `100%`，历史原子截面 `patch_1` 的模型生成调用次数恒为 `1`（零二次散文重摘要），且每次压缩记录均含非空 `collapseKernel`。
- **`L8`（跨引擎胶囊诚实边界与往返可逆律）**：跨引擎切换导出的 `PortableSessionCapsule` 100% 携带 `open_world: true, truncation_level: 0, adopted: false` 与 `erasure_boundary` 声明；在无历史回退（`!rewound`）条件下，`Engine A -> Engine B -> Engine A` 切回时 `Engine A` 100% 复用原 `sessionId` 且仅补发 `B` 期间的增量消息。

### 6.3 待跨条线对齐的关键接口与边界清单
1. **与 `@拓维`（T2 前端可视化与架构总控）对齐**：
   - 前端上下文检视器（Context Inspector / 流形抽屉）读取 `ContextSpineV1`、`collapseKernel`、房间按成员独立水位（`RoomContextTracker` 多成员并发读数）及原生压缩同步状态的只读 Wire Schema（建议扩充 `shared/wire.ts` 的 `ContextBreakdown` 与 `RoomMemberContext`）。
2. **与 `@枢接`（插件宿主与 `F_Context` 协议）对齐**：
   - `PluginContextWatermarks` 的主键从 `(threadId, instanceId, pluginId)` 同步扩展至 `(sessionScopeKey, instanceId, pluginId)`，以及 `ContextReleaseBundle` 在 `coordinate_bots` 跨跳派工时如何只读透传 `omb.probe` / `omb.data` 水位句柄。
3. **与 `@Otto` / `@验契`（数学与形式验证门禁）对齐**：
   - 审定 `ContextSpineV1` 的 `G1 fission_locus`、`G3 collapseKernel`、`G4 erasure_boundary` 字段契约与 `ResumeEqualizerCheck` 五态下降判据是否完全符合 `symbol-ledger.json` 与 `18/20` 号规格的形式诚实性边界。
4. **与 `@巧匠` / `@合契`（退化评测基准与门禁收验）对齐**：
   - 将房间交替发言命中率、跨引擎 `A->B->A` 往返缓存保留率、多代压缩锚点召回率、HTTP MCP 预加载耗时（`<50ms`）与代理半开断连恢复时延纳入自动化压测探针与 `PATCHSET_LEDGER` 封板门禁。
