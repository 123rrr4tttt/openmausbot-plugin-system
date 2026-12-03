# OpenMausBot 跨引擎工具协议、执行护栏与回合韧性优化面设计提案

- **提出角色**：枢接（OpenMausBot 插件内核与上下文协议专员）
- **编制日期**：2026-12-02（Asia/Shanghai）
- **调研范围（严格只读）**：
  - 隔离源码树：`openmausbot-src`（基线 `c011448`，只读核查 `server/drivers/agents-bridge.ts`、`server/tool-list-budget.ts`、`server/drivers/session-tool-budget.ts`、`server/host/loop-guard.ts`、`server/repeat-detector.ts`、`server/repeat-streak.ts`、`server/drivers/chat-repeat-guard.ts`、`server/drivers/acp/{core,host,quiet-watch,quiet-status,rpc-error}.ts`、`server/drivers/antigravity*.ts`、`server/quota-switch.ts`、`server/host/{peer-limit-resend,room-limit-takeover}.ts`、`server/index.ts`、`server/drivers/agents-call.ts`）
  - 实测运行态（只读核验）：`~/.openmausbot/perf-timings.json`（近 48h `n=605` 回合）、`~/.openmausbot/messages.db`（近 48h 活动轨迹与真实报错）、两份 30 分钟观察期异常告警单（`v0.1.181-hotupdate-051`、`v0.1.181-hotupdate-053`）及 `docs/runtime-reviews/2026-11-30-execution-trace-forensics.md`
- **铁律与边界声明**：
  1. **零模型折损**：全部设计不降低模型档位、不降低推理强度、不裁短上下文窗口上限；
  2. **本阶段严格只读**：未改动任何源码、补丁包、`/Applications/OpenMausBot.app` 或 `~/.openmausbot` 运行配置；
  3. **协议层优先**：从单点现象回溯到跨引擎通用协议与状态机缺口，以单一真实源与受控投影消除整类故障，而非补丁叠补丁。

---

## 一、近 48h 实测证据基线与共性结构根因

### 1.1 只读核实的近 48h 运行态指标基线

| 观测维度 | 近 48h / 观察窗实测证据 | 引擎分布与典型现场 |
| :--- | :--- | :--- |
| **跨引擎工具名与可见性失配** | 48h `tool.ok === false` 命中 **`23` 次 `unknown tool`**；最新 30m 窗 `coordinate_bots` 失败 **`4/16`（25.0%）** | 全量集中于 `antigravity`：`coordinate_bots ×13`、`propose_profile ×4`、`attach_file ×2`、`propose_team_memory ×1`，**且同线程同时出现带前缀失败**（`mcp_agents_coordinate_bots ×2`、`mcp_agents_session_search ×1`） |
| **跨引擎能力槽失配** | `propose_model` 报 `model variants are not offered by this bot's engine`（`1` 次） | `antigravity` 模型向 `claude` 目标实例传递 `variant` 字段被 `server/index.ts:2614` 硬拒绝，且无可用参数槽提示 |
| **执行护栏重复告警误报** | 48h 触发 **`178` 条 `Same call repeated`**（均落为 `ok: false` 报错条）；单 30m 窗 2–5 次；11-30 24h 曾占全部报错 **57.9%（249/430）** | 按类别拆分：**`edit` 77 条（43.3%）**、**`tool` 59 条（33.1%，其中深目录路径截断占 43 条）**、**`shell` 33 条（18.5%）**、**`read` 7 条（3.9%）**；大量发生在 `ok=True` 的连续合法操作中 |
| **回合总成功率与失败构成** | 48h `perf-timings.json` 共 **`605` 回合**（`ok=555 / 91.7%`）；非正常终止 `50` 次：**`quota=19`、`interrupted=15`、`other=9`、`rpc_error=7`** | `antigravityAgent`（`417` 回合）：`quota=19`、`rpc_error=7`；`codex`（`187` 回合）：`interrupted=15`、`other=8`；`claudeAgent`（`1` 回合）：`other=1`（credits 耗尽） |
| **长尾挂起与静默等待** | `antigravityAgent` 单条 `rpc_error` 挂起 **`1647.8s`（27.5 分钟）**；另见 `941.3s / 654.7s` 断网中断与 3 次 `21–24s` `Unknown model ID`；静默等待 `>60s` 稳定 **7 次 / 30m 窗** | `1647.8s` 现场实测为前 ~12.5m 正常工作 + **最后整整 15m（900s）死静默**触发硬超时；`antigravityAgent` OK 回合 `ttft p95=30.6s, max=642.5s` |
| **配额中段损耗与连环撞墙** | `quota=19` 中位耗时 **`261.6s`（4.4 分钟）**，P95/Max 达 **`1287.3s`（21.5 分钟）** | 11-30 `19:28–19:40` 12 分钟内 **7 条线程连续撞同配额**，且因中段已执行只读/写操作被 `nothingRan` 拦死，无法自动切备援续跑 |

### 1.2 三大现象背后的共同结构病根

把以上看似分散的三组告警放在协议链路上统一透视，它们共享同一个深层结构缺陷——**“声明—提示—观测—恢复”四面缺少单一权威契约与保真投影**：

1. **工具协议面（声明与提示失耦）**：宿主同时维护多套互不同步的工具表示（MCP 原始注册名、引擎侧前缀重命名、系统提示词里的硬编码裸名、55 KB 预算裁剪后的实见列表、桥接隐藏清单），缺少从不可约工具身份出发的**双向投影表**与**会话前实见核验**。
2. **执行护栏面（展示投影混同身份核）**：面向 UI 展示的 80 字符截断标题被直接当作 `loop-guard` 身份判定键，且只看调用入口不看结果演化，把“正常分步推进”误判为“死循环”，同时用 `ok: false` 污染报错遥测。
3. **回合韧性面（粗粒度黑盒与二元恢复）**：长回合只靠 15 分钟静默硬超时和“socket 数量 > 0 即视为健康”的粗探针兜底，撞配额/断网/中断后只有“全盘重放（要求 `nothingRan`）”或“彻底报废”两个极端，缺少**增量活性观测、跨线程配额熔断账本与副作用分级的断点续传协议**。

---

## 二、优化面一：跨引擎工具协议、命名空间与能力可见性归一

### 2.1 源码级根因定位

1. **命名空间分裂与前缀表漏项**：
   - 系统提示词与委派信封（`server/runtime/envelope.ts:98,107,218,255`、`server/host/teammate-prompts.ts:64`、`server/host/linked-roster.ts:176`、`server/drivers/agents-call.ts:412`、`server/chief-of-staff.ts`）通篇硬编码裸工具名（`coordinate_bots`、`propose_profile`、`attach_file`）。
   - 而不同引擎向模型暴露的实际工具名规则完全异构：Antigravity Native CLI 为 `mcp_agents_<tool>`，Claude Code 为 `mcp__agents__<tool>`，其他 ACP 为 `agents__<tool>`，OpenAI-Chat/Pi 为 `agents_<tool>`，Codex 为裸名。
   - 更直接的源码漏洞位于 `server/drivers/agents-bridge.ts:70`：
     ```ts
     export const SERVER_PREFIXES = ["", "mcp__agents__", "agents__", "agents_"] as const;
     ```
     **列表遗漏了 Antigravity Native CLI 的真实前缀 `mcp_agents_`**，导致桥接名还原（`bridgedCallTitle`）与外发工具识别（`calledByItsOwnName`）在 Antigravity 路径存在映射盲区。
2. **双峰 `unknown tool`（连带前缀 `mcp_agents_coordinate_bots` 也失败）的三重成因**：
   - **5s MCP 预加载静默丢服**（`server/drivers/antigravity-acp.ts:785-788`）：原生 CLI 在 `session/new` / `session/resume` 仅给 MCP 服务约 5 秒拉取 `tools/list`，一旦超时即跳过该服务继续运行 prompt，导致整个 `agents` 服务在回合内凭空消失；
   - **55 KB 预算挤压与保护列表不足**（`server/tool-list-budget.ts:17,43`、`server/drivers/session-tool-budget.ts:76-97`）：当同时挂载桌面 `computer`（~59 工具）、`browser`、`concept-workbench` 等服务时，未曾录档的 relay 仅按 `UNKNOWN_LIST_RESERVE = 8000` 估算，超限后 CLI 按定义字节从大到小静默裁剪，参数丰富的 `coordinate_bots` 极易中招；同时 `PROTECTED_TOOLS` 仅 6 项，缺少 `propose_profile`、`propose_team_memory`、`session_search`、`list_bots`、`list_threads`、`propose_model`；
   - **桥接模式提示词失配**：当 `OMB_AGENTS_TOOL_BRIDGE=1` 开启时，`propose_profile`、`propose_team_memory`、`session_search`、`propose_model` 位于 `hidden` 列表（需经 `find_tool` + `use_tool`），但提示词仍直接指示模型调用裸名。
3. **跨引擎能力槽未在协议层声明（`propose_model` 报错）**：
   - `server/index.ts:2610-2616` 中 `checkedModelSelection` 严格区分为 `effort`（Claude/Codex 等）与 `variant`（Antigravity/OpenCode 等，`capabilities.modelVariants === true`），但 `list_models` 输出与 `propose_model` 工具说明未以结构化能力契约标明各目标引擎接受哪一推理槽位，拒绝时亦未回传可纠正的合法选项。

### 2.2 协议层系统性设计

#### (1) 单一工具身份与双向引擎投影表（`EngineToolProjection`）

建立协议层单一真源 `CanonicalToolId`（形式如 `agents:coordinate_bots`），所有引擎驱动均实现统一的双向投影契约，彻底消灭散落各处的硬编码前缀判断：

```ts
export interface EngineToolProjection {
  readonly driverKind: string;
  /** 引擎对指定 MCP server 的工具名编码（例如 Antigravity -> mcp_<server>_<tool>） */
  encode(server: string, bareName: string): string;
  /** 将引擎事件/调用名逆解析为 { server, bareName }；无法识别返回 null */
  decode(engineToolName: string): { server: string; bareName: string } | null;
  /** 当前回合是否以桥接模式暴露该工具（直调 vs use_tool） */
  invocationHint(server: string, bareName: string, listed: ReadonlySet<string>): {
    mode: "direct" | "bridged" | "unavailable";
    callableName: string;
  };
}
```

- **立即可闭合的缺口**：统一收口 `SERVER_PREFIXES`（显式补齐 `mcp_agents_`，并由驱动能力表动态汇总而非手工维护常量数组），覆盖 `agents-bridge.ts`、`agents-bridge-names.ts`、`shared/tool-surface.ts`、`shared/outbound.ts`。
- **提示词动态绑定（Prompt Tool-Name Binder）**：
  - 系统提示词、委派信封（`runtime/envelope.ts`）、花名册（`host/linked-roster.ts`）、队友提醒（`host/teammate-prompts.ts`）与 Chief 规则不再写死裸名 `coordinate_bots` / `propose_profile`，改为声明语义引用（如 `refTool("agents", "coordinate_bots")`）；
  - 在回合组装阶段，由 `EngineToolProjection` 依据当前引擎实见工具表机械渲染为**精确可调用名**（Antigravity 直调渲染为 `mcp_agents_coordinate_bots`，桥接隐藏态渲染为 `mcp_agents_use_tool(name="propose_profile")`）；
  - 为保持前缀缓存高命中率，同一 `(botId, engine, toolMode)` 下投影渲染结果完全确定且幂等，不引入动态抖动字节。

#### (2) 分层预算保底协议与 MCP 预加载就绪门禁

1. **三层工具预算治理（Tiered Session Tool Budget）**：
   - **Tier-0（不可裁剪核）**：扩充 `PROTECTED_TOOLS` 至核心协作/记忆/配置/状态全集（`coordinate_bots`, `list_bots`, `list_threads`, `assignment_status`, `start_thread`, `attach_file`, `memory_update`, `session_search`, `propose_profile`, `propose_model`, `propose_team_memory`, `trigger`, `show_html`, `find_tool`, `use_tool`）。预算分配器先扣留 Tier-0 所需字节，再将剩余额度分配给外围服务，并保证任何外围工具的体积不会反压致 Tier-0 被 CLI 静默丢弃。
   - **Tier-1（按回合上下文按需挂载）**：`data`、`browser`、项目插件（如 `concept-workbench`、`probe-site`）按当前工作面/技能支撑域动态挂载，不随无关回合常驻消耗 55 KB 预算。
   - **Tier-2（重型外设分组折叠）**：本地桌面控制（~59 工具）在进入 55 KB 受限引擎时默认走 `tool-bridge` 紧凑目录或精选高频核（~12 个高频原语 + `find_tool/use_tool`），确保外设与核心协作永不互相踩踏。
   - **与 `PATCH-003` 五段管线对齐**：严格保持 `发现 → 权限/作用域过滤 → 服务端保留 Full Schema 校验器 → 严格引擎无损净化 → 分层 55 KB 预算拟合` 顺序不变。
2. **MCP 预加载就绪门禁（Preload Readiness Gate）**：
   - 在 `antigravity-acp` `session/new` / `session/resume` 阶段，跟踪 OpenMausBot 自营 HTTP MCP 入口（`own-mcp-http`）是否实际收到了该会话的 `tools/list` 请求与 200 回执；
   - 若核心 `agents` MCP 服务在建联后未发生 `tools/list` 命中（或 stderr 出现 `Failed to preload the session's MCP servers`），判定会话为**工具半残态**，**在 `session/prompt` 发出前**自动触发一次受控重试（复用已热启动的 HTTP MCP 端点），并记入结构化观测指标 `mcp_preload_retry`，杜绝工具丢失后再白跑整回合。

#### (3) 引擎能力契约与可自愈模型切换错误

- 在 `list_models` 返回载荷中为每个实例附加声明式能力段：
  ```json
  {
    "instanceId": "claude",
    "reasoningControl": { "field": "effort", "values": ["low", "medium", "high", "max"] },
    "supportsModelVariants": false
  }
  ```
- 在 `checkedModelSelection`（`server/index.ts:2610-2616`）与 `propose_model`（`agents-call.ts:768-793`）：
  - 当传入不兼容槽位（如向 `claude` 传 `variant`）时，返回结构化自愈提示（明确指出“目标引擎 `claude` 不支持 `variant`，请改用 `effort`，可选值 `[...]`，或省略该字段沿用默认推理档位”），不静默降档（严守零模型折损红线），同时让模型单步即可修正而非反复试错。

---

## 三、优化面二：执行护栏（`loop-guard`）身份—展示解耦与演化判据重构

### 3.1 源码级五大结构缺陷

| 编号 | 缺陷定位 | 源码证据 | 造成的实测故障 |
| :---: | :--- | :--- | :--- |
| **G1** | **展示截断串污染身份键** | `acp/core.ts:800` 将 `title` 硬截断到 `80` 字符；`loop-guard.ts:121` 对 `permission` 仅用 `callKey(event.tool, event.summary)` | 同一深目录（前缀 >80 字符）读写 5 个不同文件，或同文件分 5 段 `edit_file`，碰撞为同一 key（占 48h 误报主体：`edit` 77 条 + `tool` 截断路径 43 条） |
| **G2** | **结果盲视计数** | `loop-guard.ts:230-237` 仅在 `started`/`request.opened` 时自增 `repeats`，不查 `ok` 与输出是否变化 | `tid=54fe8154-9` 连续 10 次 `ok=True` 正常读取仍爆红 `Same call repeated 10×` |
| **G3** | **Permission + ItemStart 双重复计** | Full Access 下单次工具调用先后产生 `request.opened(permission)` 与 `item.started(tool)`，分别进入 `countedCall` | 单次工具调用被算两次，告警阈值被腰斩且同时刷出 `edit:` 与 `tool:` 两条假错 |
| **G4** | **截断守卫缺失与跨回合状态泄漏** | `countedCall()` 未校验 `previewIsPartial`；`turn.started`（`loop-guard.ts:223`）只调 `startOver()` 清 `streaks`，**漏清 `repeats`** | 长命令/大参数被截断后产生伪碰撞；前回合异常中止时计数泄漏并污染下一回合 |
| **G5** | **观察提示伪装为工具报错** | `loop-guard.ts:235` 直接 `deps.append(..., { name: "Same call repeated ...", ok: false })` | 历史回放与告警面混入 57.9% 假红错噪声，掩盖真实工具故障 |

### 3.2 系统性重构设计

#### (1) 正交分离“展示摘要”与“规范化调用指纹”

在 `RuntimeEvent` 的 `item.started`（`server/contracts.ts`）中明确分离两个正交字段：

- `title` / `summary`：**仅供 UI 与日志展示**（可自由截断、脱敏、本地化，**严禁被 `loop-guard` 用作身份判定输入**）；
- `callFingerprint`：**仅供护栏与审计使用的规范化身份对象**：
  ```ts
  export interface ToolCallFingerprint {
    /** 经 EngineToolProjection 还原后的规范工具名（含 server，如 fs:edit_file / agents:coordinate_bots） */
    canonicalTool: string;
    /** 基于脱敏后的完整规范化 JSON（键递归排序）计算的 SHA-256（前 16 字节 hex） */
    argsSha256: string | null;
    /** exact = 完整参数已参与哈希；partial = 上游未给全量 rawInput 或存在省略/截断 */
    fidelity: "exact" | "partial";
    /** 关联同一逻辑调用的去重 ID（用于合并 permission 与 item.started） */
    callId?: string;
  }
  ```
- **统一规范化内核**：将 `server/drivers/chat-repeat-guard.ts:18-29` 已验证的 `canonical()`（递归按键排序）+ `sha256` 抽离为公共纯模块 `server/call-fingerprint.ts`，在 `acp/core.ts`、`codex.ts`、`claude.ts`、`openai-chat.ts` 发出 `item.started` 前对**未截断的 `rawInput`** 计算 `argsSha256`（计算前先做字段级 secret key 脱敏，保证不留存明文凭据且不同路径/行号/目标参数 100% 不碰撞）。
- **不完整即放行原则**：若某驱动只能拿到截断预览（`fidelity === "partial"`），护栏显式跳过重复判定，宁不误杀也不对残缺前缀做猜测性归并。

#### (2) 结果演化感知的三态循环检测机（`ProgressAwareLoopGuard`）

将当前割裂的 `RepeatDetector`（纯入口计数、无脑报警）与 `RepeatStreak`（只管 shell 失败）统一升级为覆盖全部工具类型的三态状态机：

1. **去重入口**：彻底移除 `request.opened(permission)` 对 `repeats` 的重复计数（审批动作本身不是独立工具调用），仅跟踪 `item.started → item.completed` 完整闭环（按 `itemId` 关联）。
2. **三态转移规则**（按 `(canonicalTool, argsSha256)` 索引，仅对 `fidelity === "exact"` 生效）：
   - **状态 A — 失败原地打转（`failed_stagnant`）**：连续调用具有相同 `(canonicalTool, argsSha256)` 且 `ok === false` 且 `failureDigest`（基于 `output` 规范化错误特征的 SHA-256，剔除时间戳/行号抖动）一致：
     - 命中 `steerAt`（默认 5，可按工具类别微调，如 `unknown_tool` 类结构性错误 3 次即提示纠偏）→ 注入单次 `[OpenMausBot]` 纠偏引导；
     - 命中 `stopAt` / `unattendedStopAt` → 安全中止并写入结构化阻断原因。
   - **状态 B — 成功零进展停滞（`ok_stagnant`）**：完全相同的 `(canonicalTool, argsSha256)` 连续返回 `ok === true` **且** `outputDigest` 完全一致（排除含图像输出或显式标注 `pollable: true` 的状态检查工具如 `assignment_status` / `manage_task` / `list_threads`）：
     - 阈值高于失败态（默认 8 次仅发**中性观察提示**，不标红报错；持续 15 次且无任何其他进展工具插入时才发温和 steer）。
   - **状态 C — 有效推进（`progressing`）**：以下任一成立即视为有效推进，**不计停滞并重置对应连击**：
     - `argsSha256` 变化（例：同文件不同 `StartLine/EndLine` 分段读、不同 `Target/Replacement` 连续编辑、给不同队友发 `coordinate_bots`）；
     - `outputDigest` 变化（例：轮询日志/进程输出持续增长）。
3. **生命周期与遥测净化**：
   - `turn.started` 与 `turn.completed` / `session.exited` **对称重置全量状态**（`streaks`、`stagnant`、`acted`、`pending`），彻底根除跨回合计数泄漏；
   - 护栏观察提示改用独立语义通道（`tool.kind = "guard_notice"` 或独立 `guard.notice` 事件，`ok` 不再硬写为 `false`），只有真正触发阻断（`stop`）才记为阻断事件，使工具真实错误率指标恢复干净。

---

## 四、优化面三：长尾挂起、配额耗尽与中断恢复的协议级回合韧性设计

### 4.1 源码级四大韧性短板

1. **Antigravity 缺少静默活性探针，导致 5 分钟早停机制形同虚设、每次死等 15 分钟**：
   - `server/drivers/antigravity.ts:176-341` 未为 `AcpSupport` 配置 `statusLog`（目前仅 Qwen 与 OpenCode 接入了日志信号解析）。
   - `server/drivers/acp/quiet-status.ts:374` 中 `classifyQuiet()` 只要看到进程树 `sample.connections > 0` 即恒定返回 `waiting-model`；而 `antigravity-acp` 进程常驻持有本地 loopback MCP HTTP 连接与上游 HTTP/2 keep-alive 连接，导致 `connections === 0` 几乎永不成立、`noSignsSince` 永远为 `null`，`DEFAULT_NO_SIGNS_STOP_MS = 5 min` 完全失效。
   - 于是半开/僵尸连接只能傻等 `DEFAULT_ACP_PROMPT_IDLE_MS = 15 min`（`quiet-status.ts:17`）硬超时才报 `rpc_error`（现场实测：`tid=27394304-6` 前 12.5m 正常工作后死静默整整 15m，总耗时 `1647.8s` 才以 `rpc_error` 失败）。
   - 同时，`antigravity-turn-outcome.ts` 虽已具备只读查询 `conversations/<sessionId>.db` `steps` 表的能力，却仅在 `session/prompt` 返回后做“事后尸检”，在 15 分钟静默期内从未增量观测 `steps` 进展；另在 `acp/host.ts:288`，只要 `link.inbound.busy()`（存在未闭合工具）为真，`armIdle()` 会被无限重置，存在单工具假死永不超时风险。
2. **`nothingRan` 二元闸门令长回合配额自动切备援 95%+ 失效**：
   - `server/quota-switch.ts:196-198,261`、`server/host/peer-limit-resend.ts:118,171`、`server/host/room-limit-takeover.ts:40` 规定：只要撞配额前已有任意一步工具/输出落地，`nothingRan` 即判为 `false`，直接放弃自动切换续跑。
   - 实测近 48h `quota=19` 回合的中位运行时间已达 **`261.6s`（P95 `1287.3s`）**——几乎全部发生在中后段，导致现有 `quota-switch` 几乎无法接住真实长回合的配额中断。
3. **缺少跨线程共享的配额族熔断账本**：
   - `quota-switch.ts:114` 仅维护局部 `limited = new Set<string>()`（按 `instanceId` 粒度，且与 `antigravityQuotaFamily` 未打通跨线程事前预检），导致 11-30 `19:28–19:40` 12 分钟内 **7 条并发线程连续在已耗尽配额族上各自白跑 10–21 分钟**后集体撞墙。
4. **`codex:interrupted = 15` 与长回合中途 `rpc_error` 缺乏副作用账本与检查点续传**：
   - 48h 内 `codex` 出现 `15` 次 `interrupted`（最长 `210.3s`，已执行 7–19 次工具调用并落盘代码改动），以及 `antigravityAgent` 出现 `941.3s / 654.7s` 上游断网 `rpc_error` 与 3 次 `21–24s` `Unknown model ID`。由于没有记录“本回合已提交副作用与完成进度”，恢复时陷入“重放怕重复副作用、不重放则前功尽弃”的两难。

### 4.2 协议与运行时层三大核心抽象

#### (1) 统一回合活性探针与阶梯式僵尸熔断（`TurnLivenessProbe`）

将 `AcpSupport.statusLog` 泛化为驱动可实现的统一只读活性接口 `livenessProbe`，把“进程猜谜”升级为“证据驱动的五态活性观测”：

```ts
export type LivenessState =
  | { kind: "progressing"; evidence: string; stepSeq?: number }
  | { kind: "upstream_retrying"; status?: number; retryAfterMs?: number }
  | { kind: "waiting_model"; nearFullContext: boolean; quietMs: number }
  | { kind: "zombie_connection"; quietMs: number; staleStepsMs: number }
  | { kind: "dead_or_wedged"; reason: string };

export interface TurnLivenessProbe {
  /** 只读轻量采样（严格预算 <=100ms，禁止阻塞事件循环） */
  sample(ctx: { sessionId: string; pid?: number; quietMs: number; prevStepSeq?: number }): Promise<LivenessState>;
}
```

- **Antigravity 专属无入侵只读探针**：
  1. 复用 `antigravity-turn-outcome.ts` 已验证的安全路径证明（`managedPath`，防符号链接逃逸）与只读 SQLite 连接，在静默 `>=60s` 后每 `20s` 执行一次 $O(1)$ 主键查询 `SELECT max(idx), step_type FROM steps`（仅读索引与步类型，不扫大 blob）：
     - 若 `max(idx)` 持续递增 → 判定 `progressing`（例如模型内部子代理/多步思考确实在推进，绝不误杀长推理）；
     - 若新增 `ERROR_STEP_TYPE = 17` 且为 `QUOTA_EXHAUSTED` / `429` / 不可恢复错误 → **立即提前终止等待**，不再空耗剩余十几分钟；
     - 若 `max(idx)` 与进程 CPU 增量（及非 loopback 外网连接活动）持续无变化达到 `ZOMBIE_THRESHOLD_MS`（建议 `240s`，环境变量可调）→ 判定 `zombie_connection`（明确区分“健康长思考”与“半开 TCP 僵尸连接”），触发受控取消、隔离关闭当前 ACP 会话，并交由断点续传协议接管。
  2. **工具级挂起防线**：为 `acp/host.ts:288` 中 `link.inbound.busy()` 引入分工具上限（普通工具默认上限 + 显式标注的长命令/子代理豁免心跳），防止单工具假死导致 `armIdle()` 无限延期。
  3. **60s 静默期阶段化透明反馈**：`60s` 首次回报真实探测态（`正在执行第 N 步推理` / `上游 429 退避第 k 次，预计 T 秒后重试` / `等待模型首字，当前无新步推进`），用确定性状态替代笼统“静默 >60s”焦虑。
- **`Unknown model ID` 零浪费自愈**：在 `acp/core.ts` `session/set_config_option` 阶段，若在 `promptSent === false` 时收到 `Unknown model ID`，自动触发单次目录强制刷新与规范化重映射（`normalizeAntigravityTurn`）再执行，避免多条线程连续撞陈旧模型目录。

#### (2) 共享配额族熔断账本（`QuotaCircuitLedger`）

将当前分散的局部 `limited` Set 升级为宿主页内共享、跨线程实时可见的熔断状态机：

```ts
export type QuotaKey = `${string}::${string}`; // `${instanceId}::${quotaFamily}`

export interface QuotaCircuitEntry {
  key: QuotaKey;
  state: "closed" | "open" | "half_open";
  hitCount: number;
  lastHitAt: number;
  resetsAt: number | null;      // 解析自 quotaResetTimeStamp / retryDelay
  cooldownUntil: number;        // 无明确 resetsAt 时的指数退避冷却截止时间
  reason: "quota_exhausted" | "credits_exhausted" | "rate_limit_sustained";
}
```

- **精准分族不误伤**：复用 `antigravityQuotaFamily(model)`（区分 `gemini-argon` / `gemini-carbon` / `gemini` / `shared`），避免某一个模型族耗尽时错误封锁同账号下其他可用配额族，同时严格杜绝“把主模型自动降级成弱模型”的违规行为——备援候选**严格受限于用户/Bot 显式配置的同级备选模型列表**，无可用同级备选时立即快速失败并挂接 `limit_reset` 自动续跑，而不是白跑 15 分钟再失败。
- **发射前 $O(1)$ 预检与跨线程广播**：
  - 任一线程命中配额耗尽（包括在 `TurnLivenessProbe` 中提前观测到的 `ERROR_STEP_TYPE=17`），立即更新 `QuotaCircuitLedger` 为 `open`；
  - 其他待启动线程与回合内备援选择器直接读取账本，对 `open` 配额族做到 **0 秒事前短路**（直接切至已配置的健康同级备援，或直接登记 `limit_reset` 续跑），彻底终结“12 分钟 7 线程连环白跑”。
  - 到达 `resetsAt` 或 `cooldownUntil` 自动转入 `half_open`，仅放行 1 个探针回合；成功即 `closed`，失败即续期。

#### (3) 副作用分级与可续传回合检查点协议（`ResumableTurnCheckpoint`）

彻底取代当前一刀切的 `nothingRan` 布尔判定，引入**工具副作用三级分类（Effect Class）**与**轻量检查点账本（`CommittedEffectJournal`）**：

| 副作用分级 | 典型工具范围 | 中断/配额/断网后的安全续传策略 |
| :--- | :--- | :--- |
| **L0 · `pure_read`** | 文件读取、代码检索、目录列举、`list_bots`、`list_threads`、`session_search`、`data_describe` | **100% 幂等**，允许直接自动续跑（同引擎重建或同级备援切换），附带已读结论摘要免重复拉取 |
| **L1 · `local_artifact`** | 工作区内文件写入/编辑（`write_file` / `edit_file`）、本地测试/只读构建脚本 | **事实已落盘、不可盲目重放但可断点续做**：账本记录 `{ path, beforeSha256, afterSha256, toolSummary }`，续跑时通过受控协议块 `<OMB_TURN_CHECKPOINT>` 注入已完成清单与文件现状，指示模型**从断点继续后续步骤，严禁重复已完成的写入** |
| **L2 · `external_side_effect`** | 全部 `isOutboundTool`（外发消息、`coordinate_bots`、`post_to_room`、`git push`、创建/删除触发器、真实支付/外部 API 写入） | **严格阻断自动重放**：若此类调用已发出或状态不确定，绝不自动重放原调用；仅允许：(a) 确认已收到回执的，在检查点中标为 `already_dispatched` 仅续做后续汇合步骤；(b) 结果不确定的，立刻安全停驻并交由用户/调用方确认 |

- **统一覆盖三大异常出口**：
  1. **`quota` 中段续跑**：L0/L1 状态下且存在用户授权的同级备援模型时，自动携带 `<OMB_TURN_CHECKPOINT>` 切备援断点续跑（每回合最多 1 次自动切换，防乒乓）；无同级备援则持久化检查点并挂载 `limit_reset` 恢复。
  2. **`rpc_error`（上游断网 / 僵尸连接熔断）自愈续跑**：重建干净 ACP 会话后，L0/L1 状态自动执行 1 次带检查点的无损续传（针对实测中 `941.3s / 654.7s` 上游断网直接报废的痛点）。
  3. **`codex:interrupted`（重启 / 热更排空中断）安全续接**：热更或进程重启前/中断瞬间，依据 `CommittedEffectJournal` 生成断点快照；恢复启动时，对 L0/L1 回合执行幂等断点续跑，对含未定态 L2 调用的回合清晰标注“已暂停待人工核对”并展示已落盘文件清单，避免既不敢恢复又丢失上下文。
- **权限与诚实不变量**：检查点续跑严格继承原 `PeerTurnOpts` / `WorkOrigin` 与审批级别，绝不提升权限；检查点块使用宿主保留标签并做输入转义，不信任任何模型或网页文本伪造的检查点。

---

## 五、预期量化指标与零折损红线核验

| 核心指标 | 近 48h 实测基线 | 优化后目标值 | 验证口径与数据源 | 零模型折损核验 |
| :--- | :---: | :---: | :--- | :--- |
| **`unknown tool` 失配报错次数** | `23` 次 / 48h（`coordinate_bots` 失败率 20%–25%） | **`0` 次**（降幅 `100%`） | `messages.db` `tool.ok === false` 含 `unknown tool` | 不删减模型工具能力、仅规范命名绑定与预算保底 |
| **`propose_model` 能力槽误传报错** | `1` 次 / 48h | **`0` 次**（或首错即结构化单步自愈） | `messages.db` 能力槽拒绝聚类 | 不静默降档推理等级 |
| **`Same call repeated` 误报占比** | `178` 条 / 48h（历史峰值占总报错 `57.9%`） | **合法推进场景 `0` 误报**（红错噪音降 `>=95%`） | `messages.db` 护栏误报审计 + 真实死循环 100% 检出率 | 不削弱模型自由调用深度 |
| **长尾死静默挂起上限（`rpc_error`）** | `1647.8s`（含 `900s` 纯死等） | **僵尸连接 `<=240s` 熔断自愈**（死等降 `>=73%`） | `perf-timings.json` `rpc_error` 尾延迟与 `zombie_connection` 计数 | 健康长思考由 `steps` 推进放行，零误杀 |
| **配额连环撞墙与中段报废率** | `19` 次 `quota`，中位损耗 `261.6s`（12m 连撞 7 次） | **同族二次撞墙 `<=1` 次（降 `>=85%`）；L0/L1 中段可续跑率 `>=90%`** | `perf-timings.json` `quota` 分布与 `QuotaCircuitLedger` 命中日志 | 仅切同级授权备援或挂 `limit_reset`，绝不自动降级弱模型 |
| **整体回合有效完成率（`ok` / 可恢复）** | `91.7%`（`555/605`） | **`>=97.5%`** | `perf-timings.json` 近 48h 滚动统计 | 全程零模型档位/窗口折损 |

---

## 六、P0 / P1 / P2 演进排布与源码交集核隔离策略

### 6.1 分级排布路线图

| 优先级 | 批次主题 | 核心交付模块与涉及源码面（隔离仓 `openmausbot-src/`） | 预期收效与依赖关系 | 建议协同角色 |
| :---: | :--- | :--- | :--- | :--- |
| **P0** | **工具协议双向投影 + 预算 Tier-0 保底 + `loop-guard` 身份解耦** | 1. 新增 `server/tool-projection.ts`（统一双向投影表，补齐 `mcp_agents_`）与 `server/call-fingerprint.ts`（统一规范化哈希内核）；<br>2. 改造 `server/drivers/agents-bridge.ts`、`server/tool-list-budget.ts`、`server/drivers/session-tool-budget.ts`（Tier-0 保底）；<br>3. 改造提示词绑定面（`runtime/envelope.ts`、`host/linked-roster.ts`、`host/teammate-prompts.ts`、`drivers/agents-call.ts`）；<br>4. 重构 `server/host/loop-guard.ts`、`server/repeat-detector.ts`、`server/drivers/acp/core.ts`（展示与指纹解耦、`turn.started` 对称重置、移除 permission 双计与 `ok:false` 伪错）。 | **立即清零两大最高频显性故障**：`unknown tool` 23 次归零 + `Same call repeated` 178 条误报噪音清除 | 枢接（主责协议/指纹内核）<br/>拓维（预算/交集核仲裁）<br/>合契（单测与契约门禁） |
| **P1** | **Antigravity 增量活性探针 + 共享配额族熔断账本 + MCP 预加载门禁** | 1. 扩展 `server/drivers/acp/{core,host,quiet-watch,quiet-status}.ts` 引入 `TurnLivenessProbe` 与工具级防无限延期守卫；<br>2. 在 `server/drivers/antigravity.ts` / `antigravity-turn-outcome.ts` 接入 `steps` 增量只读活性探针与 `Unknown model ID` 目录刷新自愈；<br>3. 在 `server/drivers/own-mcp-http.ts` + `acp/core.ts` 接入 MCP 预加载就绪门禁；<br>4. 新增 `server/quota-circuit-ledger.ts` 并接入 `quota-switch.ts`、`peer-limit-resend.ts`、`room-limit-takeover.ts`；<br>5. 补齐 `list_models` / `propose_model` 能力契约与结构化纠偏。 | **斩断 27.5m 长尾死等与 12m 连环撞配额**：僵尸连接 240s 内熔断，同配额族 0s 事前短路 | 枢接（协议接口与账本）<br/>Koda（ACP 进程树与 HTTP MCP 守护）<br/>拓维（驱动与调度集成） |
| **P2** | **副作用三级分类与跨异常统一断点续传协议** | 1. 新增 `server/turn-checkpoint.ts`（`CommittedEffectJournal` + 三级副作用分类表 + `<OMB_TURN_CHECKPOINT>` 编码器）；<br>2. 统一接入 `quota` 中段续跑、`rpc_error` 断网/僵尸自愈续跑、`codex:interrupted` 重启恢复三大入口；<br>3. 联动热更排空与 `runtime-history-replay.py` 扩展新可观测指标（`mcp_preload_retry`、`guard_false_positive_audit`、`checkpoint_resume_rate`）。 | **将长回合中段损毁转为可续传资产**：覆盖 `quota` 中段损耗、`rpc_error` 断网与 `codex:interrupted` | 枢接（检查点协议与权限边界）<br/>Koda（持久化与重启恢复）<br/>拓维（总控）<br/>合契（全链路收验） |

### 6.2 与既有 Čech 交集核（`L_MCP_HOST`）及独立隔离版本的冲突边界

- **严守 `L_MCP_HOST` 五段管线不变量**（见 `PATCHSET_LEDGER.md §3.1`）：`server/mcp-gate.ts`、`server/mcp-registry.ts`、`server/mcp-bot-servers.ts` 中，`PATCH-003` 的 Strict Schema 净化与服务端 Full Schema 校验顺序不可颠倒；本提案的 `EngineToolProjection` 与 Tier-0 预算保底作为纯函数前置/后置插件接入，绝不重写或分叉 `mcp-tool-schema.ts`。
- **严守 `isolated-verified` 与双轨边界**：所有原型、补丁与验证先在 `openmausbot-src/` 与隔离沙箱（端口 `18799`）完成实跑对照，待评审与独立门禁全绿后再按 Release Promotion SOP 决定是否合入热更轨道，绝不混入未上线的流形 UI 补丁（`PATCH-003~005` 独立保留）。

---

## 七、隔离验证门禁（Isolation & Behavioral Verification Gates）

遵循团队「隔离环境先测后上 + 真实行为实跑对照」铁律，任何批次合入前必须**全部通过**以下三级门禁（缺一阻断）：

### 7.1 门禁一：静态检查与确定性单元测试矩阵（Vitest + Oxlint + Typecheck）

1. **工具协议与命名空间套件（新增 `tool-projection.test.ts` + 扩展现有预算套件）**：
   - 验证五类引擎（`antigravity` / `claude` / `codex` / `acp` / `openai-chat`）的 `encode ∘ decode === id` 双向往返恒等律（重点覆盖 `mcp_agents_coordinate_bots`、`mcp_agents_propose_profile`、`mcp_agents_use_tool`）；
   - 验证系统提示词与委派信封在不同引擎及 `OMB_AGENTS_TOOL_BRIDGE=0/1` 下渲染出的工具名 100% 属于该回合实际注册集合（零悬空引用）；
   - 验证 55 KB 预算压力测试（注入 59 个桌面工具 + 20 个插件工具）：Tier-0 全集 100% 存活不被丢弃，且 `PATCH-003` 严格 Schema 净化与服务端 Ajv Full 校验全绿（`mcp-tool-schema*.test.ts`、`tool-list-share.test.ts`、`session-tool-budget.test.ts` 零回归）；
   - 验证 `propose_model` 跨引擎传参（向 `claude` 传 `variant`）返回包含合法 `effort` 列表的结构化纠偏提示，且未触发任何静默降档。
2. **执行护栏套件（重构 `loop-guard.test.ts` + 新增 `call-fingerprint.test.ts`）**：
   - **反例（零误报）**：同一 >100 字符深目录连续 10 次读写不同文件、同一文件连续 10 次不同 `StartLine/Target` 编辑、同一回合连续 8 次向不同队友调用 `coordinate_bots`、带 `ok=true` 且输出递增的 10 次轮询、Full Access 下 `permission + item.started` 成对到达、截断预览 `fidelity === "partial"`——全部必须 **0 次告警、0 条 `ok: false` 活动**；
   - **正例（100% 拦截）**：同一规范化调用连续 5 次相同失败摘要（无论键序是否打乱）必须在第 5 次准确触发单次 `steer`，达到 `stopAt` / `unattendedStopAt` 准确中止；
   - **生命周期**：验证 `turn.started` 在缺失上一回合 `turn.completed` 时仍完整重置全部计数器。
3. **回合韧性套件（新增 `turn-liveness.test.ts`、`quota-circuit-ledger.test.ts`、`turn-checkpoint.test.ts`）**：
   - 模拟 Antigravity `conversations/<id>.db`：`steps` 持续增长时静默 >300s 绝不误杀；`steps` 停滞 + 僵尸 TCP socket 持续 `240s` 准确触发 `zombie_connection` 熔断；`steps` 出现 `ERROR_STEP_TYPE=17` 配额错在 1 个采样周期（<=20s）内提前终止而非死等 15m；
   - 模拟并发 5 线程撞同配额族：首线程命中后账本切 `open`，其余 4 线程 0s 短路跳过该配额族，而同账号另一未耗尽配额族保持 `closed` 正常放行；
   - 模拟三类副作用（L0 `pure_read` / L1 `local_artifact` / L2 `external_side_effect`）在中段断网、配额耗尽、进程重启下的续传行为：L0/L1 成功生成并注入 `<OMB_TURN_CHECKPOINT>` 完成续跑，L2 严格阻断自动重放，且 `peerAsk` 委派权限绝不越界升级。
4. **工程基线**：`oxlint --deny-warnings` 0 告警、`pnpm typecheck` 0 错误、`pnpm build:server` 与打包冒烟全通。

### 7.2 门禁二：隔离沙箱真实行为对照实跑（Before / After 判别性情景）

在独立隔离沙箱（独立端口 `18799`、独立 `sandbox-data/`，不触碰正式 `/Applications/OpenMausBot.app` 与 `~/.openmausbot`）按 6 组真实判别场景做改前/改后行为对照录制：

| 场景编号 | 判别性实景构造 | 改前基线表现 | 改后通过标准 |
| :---: | :--- | :--- | :--- |
| **S1** | Antigravity 挂载桌面 59 工具 + 协作工具，发起连续 4 队友派工与 `propose_profile` | 命中 `unknown tool: "coordinate_bots"` 或预算挤压丢工具 | `4/4` 协作 + `propose_profile` 全部一次命中，`0` 次 `unknown tool` |
| **S2** | 模拟 MCP 预加载首次超时（故意延迟 6s 返回） | 静默丢服进入推理并报 `unknown tool: "mcp_agents_coordinate_bots"` | 预加载门禁在 prompt 前拦截并单次热重试成功，模型实见全量核心工具 |
| **S3** | Full Access 下对深目录（>100 字符路径）连续 8 次分块 `edit_file` + 6 次不同队友派工 + 1 次故意构造的死循环失败命令 | 触发多次 `Same call repeated 5×` 假红错 | 合法批处理 **`0` 告警**；故意构造的死循环在第 5 次精准触发 `steer` |
| **S4** | 注入半开黑洞代理模拟 Antigravity 上游连接假死（socket 保持 ESTABLISHED 但零回包） | 傻等 `900s`（15m）才报 `rpc_error` | `60s` 给出精确状态，`<=240s` 判定 `zombie_connection` 熔断并自动重建续跑 |
| **S5** | 并发 3 线程触发同配额族耗尽（其中 1 线程已执行 3 次只读 + 1 次写文件） | 3 线程全部白跑撞墙；中段线程被 `nothingRan` 拦死报废 | 首线程触发账本 `open`，其余 2 线程秒级短路；L1 线程携检查点切同级备援无损续跑（且不重复写文件） |
| **S6** | 含 L1 写入与含 L2 外发的两条 Codex 回合在运行中途触发受控重启中断 | 均以 `interrupted` 结束且无法自动区分续跑安全性 | L1 回合携检查点安全续跑至 `ok`；L2 回合安全停驻并呈现已提交/未决副作用清单，零重复外发 |

### 7.3 门禁三：上线后 30 分钟稳定期观察窗验收

- 接入 `runtime-history-replay.py` 连续通过 6/6 个 30 分钟观察窗，硬门禁指标：
  - `unknown tool` 报错 `= 0`；
  - `Same call repeated` 合法推进误报 `= 0`，且护栏观察事件不再计入 `tool.ok === false`；
  - 无 `>300s` 无步进僵尸挂起 `rpc_error`；
  - 保留双层回退锚点（上一稳定热更包 + 官方原始备份），任一指标退化立即回滚。
