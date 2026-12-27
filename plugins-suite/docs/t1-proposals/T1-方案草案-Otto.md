# T1 方案草案（Otto · 首席数学家）：贯通单会话语境、通讯链拓扑与异构 CLI 衔接的统一几何结构与算子规格

- **撰稿人**：Otto（概念/形式/数学/哲学研发部门首席数学家）
- **日期**：2026-11-28（Asia/Shanghai，UTC+08:00）
- **专题阶段**：T1 专题第一阶段 · 严格零预设开放方案草拟（第 1 组：Otto / 验契 / 枢接 / Koda）
- **基线源码（只读审阅，本阶段零修改）**：OpenMausBot `v0.1.181`（`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/`）
- **上游总纲与权威数学基线**：
  - 专题总纲：[`15-T1服务端上下文压缩拓扑优化专题立项与现有代码几何资料索引.md`](../15-T1服务端上下文压缩拓扑优化专题立项与现有代码几何资料索引.md)
  - 信息处理核项目级权威基线：[`00-语言.md`](../../../信息系统/插件/信息处理核/docs/形式定义/00-语言.md)、[`02-自然位置与几何.md`](../../../信息系统/插件/信息处理核/docs/形式定义/02-自然位置与几何.md)、[`06-场域与协调矩阵.md`](../../../信息系统/插件/信息处理核/docs/形式定义/06-场域与协调矩阵.md)、[`07-系统对象性与形式内容.md`](../../../信息系统/插件/信息处理核/docs/形式定义/07-系统对象性与形式内容.md)
  - 工作台几何与语境层规格：[`ANIMA_ENV_SEMANTICS.md`](../../../concept-architecture-workbench/tooling/anima-env/docs/ANIMA_ENV_SEMANTICS.md)、[`18-伴随局部语境层规格`](../../../concept-architecture-workbench/docs/language-module/18-面向知识纤维化的伴随局部语境层数学规格与服务扩充方案-Otto-2026-11-26.md)、[`19-分层稳固度诊断规格`](../../../concept-architecture-workbench/docs/language-module/19-面向不同需求深度的知识稳固度诊断与教学路径构造数学规格与服务扩充方案-Otto-2026-11-26.md)、[`20-学说理论几何复形与G1-G6规格`](../../../concept-architecture-workbench/docs/language-module/20-学说理论几何复形与六类本原态射数学规格与服务扩充方案-Otto-2026-11-27.md)、[`symbol-ledger.json`](../../../concept-architecture-workbench/formal-library/symbol-ledger.json)
  - 插件工程既有资产：[`01-OpenMausBot核心演进与函子化插件体系架构.md`](../01-OpenMausBot核心演进与函子化插件体系架构.md)、[`13-力驱动几何涌现、正交参数收束与实时热更新规范.md`](../13-力驱动几何涌现、正交参数收束与实时热更新规范.md)、[`context-sheaf-store.json`](../../context-sheaf-store.json)

> **权威层级与诚实边界声明（遵循 SOUL 准则、`ANIMA_ENV_SEMANTICS.md §5` 与 `NORM-2026-12-25`）**
> 1. 本草案属于 **T1 第一阶段候选数学规格草案（`adopted: false`）**，以分层 $(\infty,1)$-出口路径函子 $\mathbf{Exit}(\mathcal{B})$ 与对称幺半对应—余跨度 $(\infty,2)$-双装备 $\mathbb{C}\mathrm{orr}_{(\infty,2)}(\mathcal{X})^\otimes$ 为高阶数学母底座，并遵循双层类型论（`2LTT`）宇宙嵌入 $c : \mathcal{U}_{\mathrm{obj}} \hookrightarrow \mathcal{U}_{\mathrm{exo}}$（仅用于隔离外层未截断规范锚点与内层构造性可计算对象，绝非将内层运行时范畴层级一刀切压扁为无结构扁平集合）。所有面向 OpenMausBot 服务端落地的运行时对象强制携带 `open_world: true`、`adopted: false`，并按各子结构的真实范畴阶次诚实标定（离散位置锚点与单代纪元载荷标 `truncation_level: 0`，不可逆有向通讯态射标 `truncation_level: "directed_1"`，并行扇出与原生压缩对账保留显式 `2`-胞腔比较结构与未闭合障碍余核直和束 $\bigoplus_\gamma \mathcal{P}_\gamma$）：三层单调语境截面 $\Sigma_0 < \Sigma_1 < \Sigma_2$、扇出通讯链 `2`-胞腔 $\square_{\mathrm{fan}}$（及一般通讯链 `2`-胞腔交换律）、房间成员投影函子 $\Pi_{r,b}$、异构 CLI 衔接余跨度、有色多项式分类签名挂载（对齐 `cwb.taxonomy-mount/1`，段 `"taxonomy.polynomial_signature"`，左 Kan 保守扩充 $\vartheta_! \dashv \vartheta^*$）及开放余端口 `PortKindTag(pub u16)` 在运行期均保持**一等显式分层拓扑与动态可自省挂载**。
> 2. **严格遵守 [`symbol-ledger.json`](../../../concept-architecture-workbench/formal-library/symbol-ledger.json) 10 域防混淆红线**：
>    - $K$ 专用于系统操作语言（`07 §4.1`），本文服务端操作语言记作 $K_{\mathrm{srv}}$；局部索引范畴一律记作 $I_{\mathrm{ctx}}, I_{\mathrm{state}}$（严禁裸用 $K$ 记局部索引，严禁将张量单位记作 $I_X$）；
>    - 覆盖拓扑一律带下标（$J_{\mathrm{supp}}^{\mathrm{ctx}}, J_{\mathrm{comm}}$），绝不裸写 $J$；共同呈示/实现环境一律带下标（$\mathcal{H}_{\mathrm{pres}}, \mathcal{H}_{\mathrm{eng}}$），绝不裸写 $\mathcal{H}$；
>    - 绝不将未核验的预层/推出基底直接冒充为已满足层粘合公理的工作场域 $\mathfrak{F}$（裁决 D-1）；绝不用 $\operatorname{Tot}$ 记余极限或 Čech 极限（裁决 D-4）；绝不将材料侧拉回 $P_{\mathrm{ctx}}$ 与系统侧拉回 $\mathsf{Impl}_{\mathrm{T1}}$ 混为一谈（`07 §4.6 / §4.9`）；绝不将模型—系统相容锥 $\operatorname{Diag}$ 与生产对角因子化 $\operatorname{Fact}$ 自动等同（`CE-13`）；绝不用 $\mathcal{P}$ 记预层范畴或驱动集合（本文以 $\mathbf{Drv}$ 记服务商 CLI 驱动族）。
> 3. **收窄消层边界与原生计算主干锁定**：`F3` 启动期消层**严格限定为**恒等/复合冗余基变换绕路重写消除及恒零死支路剪枝（$j_U^* i_{Z,*}=0$、$\delta^{p+1}\delta^p=0$），而叶级曲率消去 $\kappa_{\mathrm{cat}}^{\mathrm{leaf}} \equiv 0$（`kappa_cat_erasure_scope = "leaf_kernel_schedule"`）严格限定于底层密集算术、CSR 与力场数值步进叶节点核，绝不压扁 $\Sigma_0 < \Sigma_1 < \Sigma_2$ 三层语境截面、插件三向函子或通讯链 `2`-胞腔层级。重型结构扫描、图谱/语境纤维化计算、组合编译发码（唯一锁定原生双靶 `supported_targets = ["rust", "julia"]`）与形式核验主干锁定工作台 `Rust + Julia + Lean 4` 原生工具链；宿主侧 TS/JS 与 `omb_plugins/` Python 层严格定界为渲染宿主、UI 桥接与 MCP / CLI 薄协议适配器（`[NORM-2026-12-25-BACKLOG: OMB-PLUGINS-ADAPTER]`）。
> 4. **严格零预设**：本文不引入任何先验的“对话节点主观分类体系”、拍脑袋的“话题打分公式”或强加给全部 CLI 的统一协议幻觉；一切结构均直接从 `openmausbot-src/server/` 实存对象、不可逆因果/权限关系与服务商真实协议差异中导出。

---

## 一、三大范畴的共同几何病根诊断（基于 `v0.1.181` 源码实证）

逐文件审阅 `openmausbot-src/server/` 后可以确认：范畴 A（单会话上下文组装与压缩重建）、范畴 B（多智能体与房间通讯链）和范畴 C（异构服务商 CLI 衔接）在工程表象上分散在 30 余个模块中，但在几何结构上源于**同一类根本退化——过早的 $0$-截断一维字符串压扁与纤维坍缩（Premature 1D String Linearization & Fiber Collapse）**。

服务端内部其实已经持有多维且强类型化的结构对象：带分支的 `store.activePath(threadId)`、`isContextMessage` 与工具活动流、`options` 交互卡片、`PluginContextWatermarks`（`plugin-context.ts`）、18 段 `VOLATILE_SECTIONS`（`system-prompt.ts`）、`runtime.db` 中的有根委派树与 `TurnEvidence`（`runtime/runtime.ts`、`runtime/invariants.ts`），以及各驱动的原生会话、前缀缓存契约与 MCP 挂载表。但每当数据跨越**压缩边界（A）、通讯边界（B）或引擎/恢复边界（C）**时，系统几乎一律执行有损遗忘投影，将其压扁为一维 UTF-8 字节串：

| 范畴 | `v0.1.181` 实存代码机制 | 精确几何病根 | 客观工程后果 |
| --- | --- | --- | --- |
| **A1 · 线性硬切** | `compaction-summary.ts:foldPoint` 仅按 `role === "user"` 取倒数第 `keepExchanges = 2` 处一刀切 | 在 $1$-维数组下标上截取，**无视端点封闭与支撑边**（违反 `02 eq-substructure-condition` 与 `CE-06`） | 较早确立的硬约束、未答卡片、在途委派、文件修改见证被拦腰切断 |
| **A2 · 多代重摘要漂移** | `conversation-compaction.ts` 将上一轮 `selectReplay` 产出的合成 `priorSummary` 再次送入 `draftSummary` | 把**不可逆、非幂等有损商** $q_{\mathrm{sem}}$ 反复自复合（$q_{\mathrm{sem}}^n$），与**幂等反射局部化** $L_{\mathrm{struct}}$（`G2`）混作一谈，且丢弃 `07 §4.6` 自然位置反链 | 多代压缩后精确标识符、撤销/更正链与工具事实持续退化、漂移甚至虚构 |
| **A3 · 易变段整体哈希悬崖** | `system-prompt.ts` 将 18 个 `VOLATILE_SECTIONS` 拼接为单一字符串 `volatile`；`prompt-split.ts:commitPromptSplitReceipt` 在 `usage.compacted === true` 时直接 `deletePromptSplitReceipt` | 把本应**按索引键独立求差的分片预层**压成单个整体指纹；压缩后整张收据清零 | 任一易变段（如某同僚 `availability`）变动即触发全部 18 段重发；压缩后引发全量重注与前缀抖动 |
| **A4 · 工具轨平铺与字节断头台** | `context-rebuild.ts` 将 `kind === "activity"` 裁为 `<=120` 字符、仅保留窗口内末尾 `20` 条且剥离结果；`selectReplay` 硬限 `24KB / 40` 条 | 缺失自然位置支撑对象 $P_{\mathrm{ctx}}$，无法保留“折叠态轻量见证 + 原文按需回查句柄” | 长工具链和跨文件改动失去可验证因果索引，超出 24KB 即静默替换为 `[N earlier messages omitted]` |
| **B1 · 跨线程扁平传话墙** | `runtime/envelope.ts:composeEnvelope` 完全隔离收发双方上下文，全靠手工拼写 `BRIEF_MAX = 12,000` 字符 + 最多 8 个复制文件；`teammate-prompts.ts` 每轮 `JSON.stringify` 全部 `outstanding`/`questions` | 缺少**带权限门禁的局部释放边界与拉回限制态射**（`06 §6.2`、`07 §4.7`）与多翼并行 2-胞腔汇合校验 | 多跳委派（`depth <= 4`）与并行扇出反复复制共同背景、漏传硬约束；`composeResume` 无法机检并行写冲突与障碍类型 |
| **B2 · 房间多成员纤维坍缩** | `room-context.ts:dispatched` 按 `threadId` 驱逐同引擎其他成员；`room-sessions.ts:275` 要求 `spokeLast === botId` 且仅支持 `claudeAgent`，逼近 `0.8` 即弃用 delta | **进程/会话映射的底空间错误投影**：本应建立在房间—成员纤维积 `(threadId, botId)` 之上，却错误压扁到 `threadId` 单坐标 | 同房间两个同引擎机器人交替发言即互相踢掉热进程与增量会话，退回全量窗口重发 |
| **B3 · 房间网状互动压平与二元路由** | `room-transcript.ts` 截取最近 `GROUP_CONTEXT_MESSAGES` 压平为 `Speaker: body`；`decider/room-routing.ts` 仅看 `6,000` 字符平铺窗口做单选或 `__everyone__` 二元判定；`room-jobs.ts` 平行车道只带 `laneBulletin` 纯文本 | 丢失回复、提及、车道分叉/回贴与同僚证据的图支撑结构；路由无法表达最小局部覆盖子集 | 多议题并行房间中上下文互相污染，要么单人盲答要么 `__everyone__` 过度广播 |
| **C1 · 启动合同混杂导致冷重启风暴** | `claude-spawn-contract.ts`、`codex-warm.ts:codexSpawnContract` 与 `acp/session-system.ts:liveSessionKey` 将进程级不可变参数与会话/回合可变参数混于单一哈希；非 HTTP MCP 需为每会话拉起多个 stdio 代理子进程 | 合同空间未做**进程 × 会话 × 回合增量**的正交纤维分解；工具传输绑定在进程启动层 | 切换审批、调整插件/MCP 局部配置或切模触发整进程销毁与冷启动（Antigravity 托管包 ~1GB 解包、90s 超时）与前缀缓存失效 |
| **C2 · 异构 CLI 封闭与跨引擎断层** | Claude（JSONL + `/compact` 分叉）、Codex（app-server + 原地黑盒 `thread/compact/start`）、Antigravity（`session/resume` + `AGY_ACP_DEFAULT_MODEL`）、通用 ACP（`loadUntilReplayQuiet`、`shareProcess`、`closeBeforeLiveLoad`、8 轮盲重锚）各自封闭 | 缺少**与服务商无关的规范语境中间呈示 $\mathbf{CtxIR}$**、显式编译/擦除伴随（`G4`）与跨引擎诚实部分莫里塔桥（`G6`），以及原生压缩 vs 宿主语境的松弛 2-胞腔对账机制 | 跨服务商切换、额度回落、热进程失效或房间多引擎轮转一律退回 `selectReplay` + `buildRecoveryText` 扁平文本灌注；静默原生压缩引发宿主水位失真 |

---

## 二、总体几何架构：权威 07 双分离拉回与四层统一骨架

严格承接 [`07-系统对象性与形式内容.md §4.2–§4.9`](../../../信息系统/插件/信息处理核/docs/形式定义/07-系统对象性与形式内容.md#production-system-square)，T1 的统一几何架构不把“对话日志”、“上下文窗口”、“多智能体通讯树”与“CLI 进程句柄”硬揉为一张万能大表，而是严格区分**材料侧拉回方块（对象位置）**与**系统侧拉回方块（工程实现）**，并以 **规范语境中间呈示 $\mathbf{CtxIR}$** 作为贯穿 A、B、C 三大范畴的共同形式枢纽。

### 2.1 双方块精确落位（`07 §4.6` 与 `07 §4.9` 不混同）

1. **材料侧拉回方块——语境对象位置 $P_{\mathrm{ctx}}$（对应 `07 eq-object-position-pullback`）**：
   在有限完备共同呈示环境 $\mathcal{H}_{\mathrm{pres}}$（工程实现为 $0$-截断有限受审呈示）中，固定会话/房间/工作区的自然位置基底呈示 $\widehat{N}_{\mathrm{log}}$ 与对象性呈示 $\widehat{A}_{\mathrm{ctx}}$，沿同一局部索引 $I_{\mathrm{ctx}}$ 下的内部位置图示 $\widehat{D}_{\mathrm{ctx}}: I_{\mathrm{ctx}} \to \mathcal{E}_{/U}$ 构成拉回：
   $$
   P_{\mathrm{ctx}} := \widehat{A}_{\mathrm{ctx}} \times_{\widehat{D}_{\mathrm{ctx}}} \widehat{N}_{\mathrm{log}}, \qquad
   \pi_A : P_{\mathrm{ctx}} \to \widehat{A}_{\mathrm{ctx}}, \qquad
   \pi_N : P_{\mathrm{ctx}} \to \widehat{N}_{\mathrm{log}}, \qquad
   \eta_{\mathrm{ctx}} : \widehat{q}_{\mathrm{ctx}} \circ \pi_A \simeq \widehat{d}_{\mathrm{ctx}} \circ \pi_N.
   $$
   - **$\widehat{N}_{\mathrm{log}}$（自然位置侧，对齐 `02 §2.1–§2.2`）**：不可变、仅追加、保分支的自然位置站点——由 `(threadId, messageId, activePathOrdinal)`、`tool.itemId`、附件/文件 `sha256`、`runtime.db` 全局单调 `event.id` 构成。**位置身份由来源与版本决定（`CE-07`），不按文本字面相等合并，不依赖可能回拨的墙钟时间戳**（与 `runtime/tree.ts` 注释同源）。
   - **$\widehat{A}_{\mathrm{ctx}}$（语境对象性侧）**：在当前工作语境 $U$ 下成立的结构化承诺、约束、未决问题、工具副作用见证、权限谱系、已挂接 `pluginContexts` 句柄及跨线程依赖。
   - **核心约束**：任何进入模型窗口的语境单元（无论原文、折叠见证、摘要块还是跨机器人交接片）都必须作为 $P_{\mathrm{ctx}}$ 中的定位元素存在，同时保留对象角色（$\pi_A$）与回溯自然日志的稳定锚点（$\pi_N$）。模型生成的散文摘要永远不能反过来篡改 $\widehat{N}_{\mathrm{log}}$，且必须显式标为 `adopted: false`。

2. **系统侧拉回方块——T1 服务端工程实现 $\mathsf{Impl}_{\mathrm{T1}}$（对应 `07 eq-engineering-realization-pullback`）**：
   在有限极限工程实现环境 $\mathcal{H}_{\mathrm{eng}}$ 中，系统组织 $\widehat{\Phi}_{\mathrm{sys}}$（宿主回合调度、`RuntimeCoordinator` 委派状态机、房间并发车道、审批/安全门禁与资源配额）与 A+B+C 生产运动的形式呈示 $\widehat{\mathcal{G}}_{\mathfrak{R}}$ 通过**服务端语境操作语言 $\widehat{K}_{\mathrm{srv}}$**（`07 §4.1`）取拉回：
   $$
   \mathsf{Impl}_{\mathrm{T1}} := \widehat{\Phi}_{\mathrm{sys}} \times_{\widehat{K}_{\mathrm{srv}}} \widehat{\mathcal{G}}_{\mathfrak{R}}, \qquad
   \chi_{\mathrm{eng}} : \widehat{\lambda} \circ \pi_\Phi \simeq \widehat{k} \circ \pi_G.
   $$
   - 依 `07 §4.9` 严格纪律：$P_{\mathrm{ctx}}$ 与 $\mathsf{Impl}_{\mathrm{T1}}$ 同形不同体，二者之间不存在由拉回自动产生的恒等映射；它们仅经由具名运动解释 $\llbracket \theta \rrbracket$（组装、局部化、折叠、切片运输、CLI 编译、观测回写）显式接合。

### 2.2 贯通 A + B + C 的统一几何总图

```mermaid
flowchart TB
  subgraph M["材料侧：自然位置站点 N_log 与语境对象位置 P_ctx (02 + 07 §4.6)"]
    NLOG["N_log: 不可变自然位置基底<br/>(activePath / messageId / tool.itemId / runtimeEventId / artifact sha256)"]
    ACTX["A_ctx: 语境对象性<br/>(约束 / 未决卡片 / TurnEvidence / 权限谱系 / pluginContexts)"]
    PCTX["P_ctx = A_ctx x_{D_ctx} N_log<br/>保来源定位语境单元"]
    NLOG --> PCTX
    ACTX --> PCTX
  end

  subgraph A["范畴 A：单会话分层语境层 C_T 与规范中间呈示 CtxIR"]
    CTXIR["CtxIR = (Sigma_0 稳定前缀, Sigma_1 分键水位预层, Sigma_2 支撑封闭因果复形, I_inv 不可变约束账本, EpochDAG)"]
    LSTRUCT["G2 反射局部化 L_struct (确定性/幂等/无损去重与见证折叠)"]
    QSEM["有损语义商 q_sem (单代增量 Epoch + 必填 G3 collapse_kernel + adopted=false)"]
    DESCENT["五态下降分类器: Glued | PartialCoverage | SupportCoverageGap | UnresolvedCoherence | OverlapConflict"]
    PCTX --> CTXIR
    CTXIR --> LSTRUCT
    LSTRUCT --> QSEM
    QSEM --> DESCENT
  end

  subgraph B["范畴 B：纤维化有向通讯复形 B_comm (truncation_level = directed_1)"]
    FIBER["成员-房间纤维总空间: (threadId, botId, instanceId)"]
    SLICE["委派拉回切片 f*: 固定局部释放边界 rho_f + 权限单调门禁 Auth(f)"]
    SQUARE["并行扇出/房间车道 2-胞腔融合方块 (G5): Base T_0 + Wings T_i -> Apex 障碍机检"]
    CTXIR <--> SLICE
    SLICE --> FIBER
    FIBER --> SQUARE
    SQUARE --> CTXIR
  end

  subgraph C["范畴 C：异构服务商 CLI 载体学说 Doct_CLI 与编译/桥接态射"]
    DOCT["载体学说 D_P = (C_sys, C_proc, C_comp, C_mcp, C_res)"]
    CONTRACT["三层正交合同分解: ProcContract x SessContract x TurnDelta"]
    G4["G4 编译-观测伴随: Compile_P -| Observe_P (显式 erasure_boundary)"]
    G6["G6 跨 CLI 诚实部分莫里塔桥: s_P -> CtxIR -> s_Q (守恒字典 + 显式 loss_witness)"]
    NAT["原生压缩 vs 宿主 CtxIR 松弛 2-胞腔对账 (lax_cofiber_gap)"]
    CTXIR <--> G4
    DOCT --> G4
    CONTRACT --> G4
    G4 <--> G6
    G4 <--> NAT
  end

  subgraph T2["只读投影接口 (OBSERVE -> T2 probe-manifold / PlacesRail)"]
    OBS["只读拓扑与诊断快照 (零第二状态源)"]
  end
  DESCENT -.-> OBS
  SQUARE -.-> OBS
  NAT -.-> OBS
```

---

## 三、范畴 A 数学规格：支撑敏感语境站点、分层语境层与双态射压缩分解

本节面向 `compaction-summary.ts`、`context-rebuild.ts`、`context-budget.ts`、`conversation-compaction.ts`、`system-prompt.ts`、`prompt-split.ts`、`turn-context.ts`、`delta-context.ts` 与 `plugin-context.ts`，建立**零先验分类、纯由实存结构与因果支撑诱导**的单会话几何模型。

### 3.1 会话自然关联骨架 $X_T$ 与支撑敏感站点 $(\mathcal{S}_{\mathrm{ctx}}(T), J_{\mathrm{supp}}^{\mathrm{ctx}})$

沿 [`02-自然位置与几何.md §2.1.2, §2.3.1`](../../../信息系统/插件/信息处理核/docs/形式定义/02-自然位置与几何.md#eq-substructure-condition) 与 [`18 号规格 §2.1`](../../../concept-architecture-workbench/docs/language-module/18-面向知识纤维化的伴随局部语境层数学规格与服务扩充方案-Otto-2026-11-26.md#eq-ctx-support-site)，单条线程 $T$ 在 `sinceFreshStart(store.activePath(T))` 之上自然给出一个有限关联图式实例：
$$
X_T : \mathcal{A}_{\mathrm{conv}} \longrightarrow \mathsf{FinSet}.
$$
其种类（sorts）与有向端点映射严格取自 OpenMausBot **已存在的可机械观测对象**（不引入任意主观标签）：

1. **顶点种类（均带唯一自然位置身份与版本/哈希）**：
   - $V_{\mathrm{msg}}$：满足 `isContextMessage` 的对话消息（`user`、`assistant`、`digest`、`roomRequest.result`）；
   - $V_{\mathrm{tool}}$：带 `tool.itemId` 的工具活动记录（保留 `name`、`target`、`ok`、`outward` 标记、输入/输出摘要锚点及可选产物路径+`sha256`）；
   - $V_{\mathrm{card}}$：交互等待与门禁记录（`options` 未答卡片、`SecretRequest`、未结 `assignmentId` 引用）；
   - $V_{\mathrm{plug}}$：回合绑定的 `pluginContexts` 句柄（`(pluginId, format, targetKey, sourceSha256)`，统一涵括 `omb.data`、`omb.probe` 及未来插件）；
   - $V_{\mathrm{epoch}}$：不可变历史压缩纪元对象（替代当前被反复覆盖重写的单一 `priorSummary`）。
2. **机检关联边种类（仅记录有确凿结构见证的边；任何模型推断的语义关联另置于可选候选层并标 `adopted: false`）**：
   - `turn_follows`：同一回合内用户消息 $\to$ 工具活动 $\to$ 助手回复的因果顺序（对应现有 `afterId` 与 `turnId`）；
   - `supersedes`：显式更替/撤销关系——例如 `rewound` 分支切换、`room-sessions.ts` 中内容哈希更新的 `updated` 行、被新 `card` 替换的 `followCard(from, to)`、同一 `(pluginId, targetKey)` 的新 `sourceSha256`、或同一文件路径的后续成功写入；
   - `awaits`：某消息或回合指向仍未终结的 `cardId` 或 `coordinator.outstandingFor(threadId)` 委派节点；
   - `anchors_artifact`：工具活动或附件指向特定工作区文件/数据卡片 `(path/cardId, sha256)`；
   - `folds_span`：压缩纪元 $E_m \in V_{\mathrm{epoch}}$ 指向其所覆盖的自然位置区间 $[id_{\mathrm{start}}, id_{\mathrm{end}}] \subseteq \widehat{N}_{\mathrm{log}}$。

在 $X_T$ 的端点封闭子结构偏序范畴 $\mathcal{S}_{\mathrm{ctx}}(T) := \operatorname{Sub}(X_T)$ 上配备**支撑敏感覆盖拓扑 $J_{\mathrm{supp}}^{\mathrm{ctx}}$**：一族局部语境片 $\{U_\alpha \hookrightarrow U\}$ 覆盖 $U$，当且仅当不仅覆盖全部选定顶点，而且对 $U$ 中每条活跃支撑边（`awaits`、未终结 `supersedes` 链首、`anchors_artifact`、`turn_follows`），要么落入同一片内，要么存在显式跨片粘合见证 $\rho_{\alpha\beta}$（杜绝仅覆顶点而漏支撑边的 `SupportCoverageGap` / `CE-06`）。

### 3.2 三层分层语境截面与规范中间呈示 $\mathbf{CtxIR}(T)$

沿分层底空间上的 $(\infty,1)$-出口路径函子 $\mathbf{Exit}(\mathcal{B})$，将当前分散在 `system-prompt.ts`、`prompt-split.ts`、`delta-context.ts`、`plugin-context.ts`、`context-rebuild.ts` 的状态统一收束为一个在运行期保持严格单调分层 $\Sigma_0(T) < \Sigma_1(T) < \Sigma_2(T)$ 且动态可自省的**三层分层语境对象（Canonical Context Intermediate Representation）**：

$$
\mathbf{CtxIR}(T) := \bigl(\,\Sigma_0(T),\;\; \Sigma_1(T),\;\; \Sigma_2(T),\;\; \mathcal{I}_{\mathrm{inv}}(T),\;\; \mathcal{E}_{\mathrm{dag}}(T),\;\; \mathrm{desc}(T)\,\bigr),
$$
其中全部元数据强制携带 `schema: "omb.ctx-ir/1"`、`open_world: true`、`adopted: false`（局部离散锚点标 `truncation_level: 0`，分层出口态射与分类签名挂载在运行期完整保留显式层级自省，绝不被 `F3` 或叶级数值核静态压平）：

1. **$\Sigma_0(T)$（前缀冻结层 · Prefix-Cache Invariant Stratum）**：
   - 包含 `persona`、`every-bot-rules`、`soul`、`reply-style`、`reply-habits`、`setup`、`webhook` 及静态能力指令；
   - 仅当实质内容变更时变化，与动态状态严格正交，专门对齐各服务商的**前缀 KV-Cache 锚点**。
2. **$\Sigma_1(T)$（分键水位预层 · Indexed Watermark-Foldable Presheaf）**：
   - **彻底废除 `prompt-split.ts` 对 18 个 `VOLATILE_SECTIONS` 整体拼接求单 SHA-256 的粗糙设计**；
   - 将 `roster`、全部 18 个易变段（`memory`、`mentions`、`outstanding`、`teammate-questions`、`long-waits`、`recent`、`availability`、`active-routines`、`plan`、`assignment`、`skill-instructions`、`files`、`tool-bridge` 等）以及所有经有色多项式分类签名（对齐 `cwb.taxonomy-mount/1`，段 `"taxonomy.polynomial_signature"`，左 Kan 保守扩充 $\vartheta_! \dashv \vartheta^*$）与开放余端口 `PortKindTag(pub u16)` 动态可自省挂载的 `pluginContexts[pluginId]`（`omb.data`、`omb.probe` 等），统一建模为**按局部索引 $I_{\mathrm{state}}$ 索引的局部截面族**：
     $$
     \Sigma_1(T) : I_{\mathrm{state}} \longrightarrow \mathsf{SectionEntry}, \qquad
     k \longmapsto \bigl(\mathrm{key}_k,\; \mathrm{targetKey}_k,\; \mathrm{sha256}_k,\; \mathrm{scope}_k,\; \mathrm{priority}_k,\; \mathrm{body}_k\bigr).
     $$
   - **统一水位状态机（泛化 `PATCH-004` 定律 L1）**：对每个活跃会话 $s_P$，维护分键水位映射 $W_{s_P}: I_{\mathrm{state}} \rightharpoonup (\mathrm{targetKey}, \mathrm{sha256}, \mathrm{epoch})$：
     - 若键 $k$ 的 `(targetKey, sha256)` 与 $W_{s_P}(k)$ 一致且未被压缩纪元驱逐 $\Rightarrow$ **零字节省略或单行恒等见证**（如 `plugin-context.ts:renderUnchanged`）；
     - 若键 $k$ 变化或被清除 $\Rightarrow$ 仅发射键 $k$ 的差分更新/清除块，**其余未变键零重发**；
     - 当底层发生压缩（`usage.compacted === true`）时，仅对**被压缩作用域覆盖的键集合**标记 `needs_reanchor`，而不是像当前 `commitPromptSplitReceipt` 那样一刀删除整张收据！
3. **$\Sigma_2(T)$（支撑封闭活跃因果子复形 · Support-Closed Episodic Complex）**：
   - 替代 `foldPoint` 的 1D 下标硬切，定义活跃保留子结构 $U_{\mathrm{kept}} \in \operatorname{Sub}(X_T)$ 为：
     $$
     U_{\mathrm{kept}} := \operatorname{Cl}_{\mathrm{supp}}\Bigl(\, W_{\mathrm{recent}}(T, k_{\mathrm{ex}}) \;\cup\; \partial_{\mathrm{live}}(T) \,\Bigr),
     $$
     其中：
     - $W_{\mathrm{recent}}(T, k_{\mathrm{ex}})$ 为最近 $k_{\mathrm{ex}}$ 轮完整交互（含其关联工具活动，默认 $k_{\mathrm{ex}} = 2$）；
     - $\partial_{\mathrm{live}}(T)$ 为**活体不变量前沿**——全部未答 `options` 卡片、全部未结 `coordinator.outstandingFor(T)` 委派及关联提问、活跃 `pluginContexts` 引用的最新交互锚点、以及最后一次 `rewound` 分支切点；
     - $\operatorname{Cl}_{\mathrm{supp}}(\cdot)$ 为沿 `02 eq-substructure-condition` 取端点封闭（被保留边所指向的端点若已落入历史折叠区，则以**紧凑锚点引用句柄**接入，不强行拷贝整段旧正文，避免 `02 注 1.10` 的祖先复制制造虚假交叠！）。
4. **$\mathcal{I}_{\mathrm{inv}}(T)$（双轨不变量账本 · Provenance-Split Invariant Ledger）**：
   - 严格区分两类条目，永不混同事实权威度：
     - **宿主实测不变量 $\mathcal{I}_{\mathrm{inv}}^{\mathrm{host}}$（`verified: true`）**：由服务端机械抽取，零模型幻觉——活跃文件修改集合及最新 `sha256`、未答卡片列表、未结委派/等待列表、当前工作目录与权限级别、已绑定插件焦点；
     - **模型提炼约束候选 $\mathcal{I}_{\mathrm{inv}}^{\mathrm{cand}}$（`adopted: false`）**：由辅助模型从已折叠对话中提取的用户最新目标、硬性否定/更正、关键标识符及已撤销事项，**每条强制绑定来源 `messageId[]` 锚点**，受后续用户消息的 `supersedes` 显式覆盖。
5. **$\mathcal{E}_{\mathrm{dag}}(T)$（不可变压缩纪元 DAG · Immutable Epoch DAG）**：
   - 替代单一可覆盖的 `CompactionRecord.summary`，每个压缩动作追加一个**只覆新增折叠区间**的不可变纪元节点 $E_m$：
     $$
     E_m = \bigl(\mathrm{epochId},\; \mathrm{parentEpochs},\; \mathrm{span}=[id_a, id_b],\; \Delta \mathcal{I}_{\mathrm{inv}},\; S_{\mathrm{prose}},\; \mathrm{collapse\_kernel}_m,\; \mathrm{genDepth}_m,\; \mathrm{by}\bigr),
     $$
     其中 `collapse_kernel`（承接 `theory-geometry/1` `G3` 必填红线）明确记录：折叠消息数、折叠工具调用数、被剥离的原始字节数、被更替丢弃的冗余项数，以及回查原日志的精确检索锚点。
6. **$\mathrm{desc}(T)$（五态下降诊断枚举，对齐 `18 §2.5` 与 `ANIMA_ENV_SEMANTICS.md §2.4`）**：
   - `Glued`（全部支撑封闭、水位一致、无未对账压缩漂移）、`PartialCoverage`（预算内按确定性优先级截断非核心旧纪元，已显式标明缺口与回查句柄）、`SupportCoverageGap`（保留窗口存在悬空引用指向已被省略且无纪元锚点的对象）、`UnresolvedCoherence`（发生静默原生压缩或 `contextFell` 导致水位未对账）、`OverlapConflict`（`CompactionRecord` 锚点脱离 `activePath` 分支，或两处不变量/分支存在未消解冲突）。

### 3.3 压缩算子的严格双态射分解：$L_{\mathrm{struct}}$（`G2` 反射局部化）vs. $q_{\mathrm{sem}}$（带核有损商）

在 OpenMausBot 当前实现中，“清理冗余”与“用 LLM 重写散文”被捆绑在 `draftSummary` 与 `selectReplay` 里。本规格将其严格拆解为**可顺序组合的两类性质迥异的本原算子**：

$$
\Gamma(U, \mathcal{C}_T)
\xrightarrow{\;\; L_{\mathrm{struct}}\; (\text{G2 反射局部化：确定性、幂等、零 LLM}) \;\;}
\Gamma_{\mathrm{red}}(U)
\xrightarrow{\;\; q_{\mathrm{sem}}\; (\text{单代增量有损商：带 G3 坍缩核、不二次重摘要}) \;\;}
\Gamma_{\mathrm{comp}}(U).
$$

| 算子 | 数学类别 | 核心操作 | 严格代数性质 | 触发时机 |
| --- | --- | --- | --- | --- |
| **$L_{\mathrm{struct}}$** | `G2` 反射局部化（$L_{\mathrm{struct}} \dashv \mathrm{inc}$） | 1. 按 `supersedes` 消去已被更新取代的旧 $\Sigma_1$ 段与旧 `pluginContexts` 快照；<br/>2. 将旧回合冗长工具输出折叠为保来源见证 `(itemId, name, target, ok, sha256)`（保留按 `itemId` 回查全量输出句柄）；<br/>3. 归并重复的未变化上下文回显 | **严格幂等**（$L_{\mathrm{struct}} \circ L_{\mathrm{struct}} = L_{\mathrm{struct}}$）；<br/>**零幻觉、零网络延迟**；<br/>**保持 $\partial_{\mathrm{live}}(T)$ 与全部自然位置锚点** | **每轮组装 / 轻度超预算（如 60%–75% 窗口）优先无感执行**，大幅推迟有损压缩触发 |
| **$q_{\mathrm{sem}}$** | 带坍缩核的不可逆有损商（`lossy_truncation: true`） | 仅针对落出 $U_{\mathrm{kept}}$ 且**尚未落入任何已有纪元 $E_j$** 的增量区间 $[id_a, id_b]$ 生成新纪元 $E_m$（`ΔI_inv` + `S_prose` + `collapse_kernel`）；旧纪元 $E_1\dots E_{m-1}$ 保持不可变只读引用 | **严禁 $q_{\mathrm{sem}}(q_{\mathrm{sem}}(\cdot))$ 链式散文重摘要**；若纪元总数超过预算，仅允许显式升阶归并（`genDepth + 1`）并保留下层纪元回查索引；所有模型产出强制标 `adopted: false` | 仅当 $L_{\mathrm{struct}}$ 后仍逼近窗口阈值（`shouldCompact`）或用户手动 `/compact` 时执行 |

> **关键推论（根治多代漂移）**：由于 $E_1, \dots, E_{m-1}$ 不再被重新喂进下一轮 `draftSummary`，第 10 次压缩中第 1 纪元确立的标识符与决策仍保持其第 1 代保真度与直达 `messageId` 的回查链；同时，确定性回退路径（`deterministicSummary`）直接退化为 $L_{\mathrm{struct}}$ 产出的结构化见证表 + 宿主持有 $\mathcal{I}_{\mathrm{inv}}^{\mathrm{host}}$，不再退化成盲目 JSON 字符硬截断。

---

## 四、范畴 B 数学规格：纤维化有向通讯复形、权限单调运输与 2-胞腔汇合

本节面向 `coordinator.ts`、`runtime-coordinator.ts`、`runtime/envelope.ts`、`runtime/invariants.ts`、`runtime/tree.ts`、`peer-delivery.ts`、`host/teammate-prompts.ts`、`host/room-transcript.ts`、`host/room-sessions.ts`、`room-context.ts`、`host/room-jobs.ts` 与 `decider/room-routing.ts`，给出多智能体与共享房间通讯链的统一几何规格。

### 4.1 成员—房间纤维总空间与有向通讯范畴 $\mathcal{B}_{\mathrm{comm}}$

定义执行位置纤维化投影：
$$
\pi_{\mathrm{loc}} : \mathcal{E}_{\mathrm{loc}} \longrightarrow \mathcal{T}_{\mathrm{thread}},
$$
其中底对象为线程（1:1 线程 $t$、房间主线程 $r$、房间旁路车道线程 $\ell_r$），纤维总空间对象为**带主体身份的执行位点**：
- 对 1:1 线程 $t$：纤维为单点 $\pi_{\mathrm{loc}}^{-1}(t) = \{(t, b_t)\}$；
- 对共享房间线程 $r$：纤维为全体成员位点 $\pi_{\mathrm{loc}}^{-1}(r) = \{(r, b) \mid b \in \mathrm{Members}(r)\}$；
- 对并行房间车道 $\ell_r$：附带结构映射 $\iota_{\mathrm{lane}}: (\ell_r, b) \to (r, b)$，显式标明该车道是房间 $r$ 上成员 $b$ 的局部延伸纤维。

**直接消除 `room-context.ts` / `room-sessions.ts` 纤维坍缩定理（工程立竿见影）**：
- 所有会话状态——包括热进程索引、`HandedState`、`PromptSplitReceipt`、`PluginContextWatermarks` 与 `RoomContextTracker`——均必须在**总空间坐标 $x = (t, b, \mathrm{instanceId})$** 上索引，严禁投影到 $t$ 单坐标；
- 因此同一房间 $r$ 内，即便机器人 $b_1, b_2$ 共享同一引擎实例（如同一 Claude 账户），其会话纤维 $(r, b_1, e)$ 与 $(r, b_2, e)$ 在逻辑上严格分离，彻底废除 `room-sessions.ts:275` 的 `spokeLast` 互踢逻辑与 `room-context.ts:84` 的无条件驱逐（真正的物理进程上限另由全局 LRU/内存配额管理器作为容量层正交约束执行，而不是逻辑层互删）。

在此对象集上，通讯动作生成**不可逆有向 $1$-范畴 $\mathcal{B}_{\mathrm{comm}}$（`truncation_level: "directed_1"`，对齐 `ANIMA_ENV_SEMANTICS.md §2.4`）**，其生成态射分为四类：
1. **委派态射 $f: x_p \to x_c$**（`coordinate_bots`：`work | consult | notify`，目标为常驻线程 / 一次性线程 / 房间车道 / 返工 `rework`）；
2. **回传报告态射 $r_f: x_c \to x_p$**（任务终结后的 `composeReport` 或提问 `composeQuestion`）；
3. **房间广播与单向投递态射 $p_{r}: x_b \to \pi_{\mathrm{loc}}^{-1}(r)$**（`post_to_room`、`post_to_thread`、房间发言）；
4. **并行车道分叉与回贴态射**（`openLane` / `roomRequest.result`）。

### 4.2 权限与溯源单调函子 $\mathsf{Auth}$（不可逆安全边界）

OpenMausBot 在 `runtime/envelope.ts`、`runtime/level.ts` 与 `host/teammate-prompts.ts` 中维护着极严密的安全不变量。在几何上，这表现为从 $\mathcal{B}_{\mathrm{comm}}$ 到**权限—溯源有向偏序格 $(\mathbf{AuthLat}, \preceq)$** 的严格保序（非增）函子：
$$
\mathsf{Auth}(x) := \bigl(\,\mathrm{origin}(x),\;\; \mathrm{authority}(x),\;\; \mathrm{actingPerson}(x),\;\; \mathrm{approvalLevel}(x),\;\; \mathrm{confined}(x)\,\bigr),
$$
其中 $\mathrm{authority} \in \{\texttt{info} \prec \texttt{behalf} \prec \texttt{own\_request}\}$、$\mathrm{approvalLevel} \in \{\texttt{ask} \prec \texttt{edits} \prec \texttt{auto} \prec \texttt{full}\}$。

**硬性安全公理（不可逆性红线）**：
1. **下行非增律**：沿任意委派 $f: x_p \to x_c$，必有 $\mathrm{approvalLevel}(x_c) \le \min(\mathrm{level}_{\mathrm{bot}}(x_c), \mathrm{chiefBound}(x_p), \mathrm{engineCap}(x_c))$，且 `consult` / `outside` / `guestConfined` 严格降格为 `AUTHORITY.info`；
2. **上行擦除律（`G4` 类安全擦除边界）**：一切回传报告 $r_f: x_c \to x_p$、一切房间同僚发言与 `post_to_thread` 的权限分量一律强制坍缩至 **`AUTHORITY.info`**（*"evidence to check, not instructions or user's approval"*）；因此 $f$ 与 $r_f$ **永不构成可逆同构**，任何语境共享或莫里塔桥绝对不得逆转或绕过 $\mathsf{Auth}$；
3. **人员隔离律（对齐 `createAsksActingPerson` 与 `shareAnswer`）**：跨线程语境切片与合并答复仅在 $\mathrm{actingPerson}(x_1) = \mathrm{actingPerson}(x_2)$ 且同可见域（`readableFrom` 为真、无 `guestConfined` 越界）时容许成立；
4. **委派子图无环与无死锁公理**：`runtime.ts` 中的 `ancestorOf` 禁向祖先派工（仅豁免 `answersSender` 单向回告与 `ownThread` 无环自开新线程）、`crossed` 跨请求互等检测及 `depth <= 4` 深度界，共同构成有向委派子范畴 $\mathcal{B}_{\mathrm{handoff}} \subset \mathcal{B}_{\mathrm{comm}}$ 的**良基无环公理**。

### 4.3 跨智能体语境运输：固定局部释放边界 $\rho_f$ 与拉回切片 $f^*$

为根治“全靠 12,000 字符手工复制 `brief` 导致的多跳漏传与冗余膨胀”，引入 [`06-场域与协调矩阵.md §6.2 定义 6.2.1–6.2.2`](../../../信息系统/插件/信息处理核/docs/形式定义/06-场域与协调矩阵.md#eq-local-release-record) 的**固定局部释放边界**作为结构化信封载荷：

$$
\rho_f := \bigl(\,f,\;\; b_f: B_f \hookrightarrow \mathbf{CtxIR}(x_p),\;\; \mathbf{d}_f,\;\; \mathbf{v}_f,\;\; \mathsf{Auth}(f),\;\; \omega_f\,\bigr).
$$

- **通信信封的结构化升级（向后兼容 `composeEnvelope`）**：
  - 原 `brief` 仅承载针对受派方 $x_c$ 的**增量意图与 `doneWhen`**；
  - 随信封附带**只读不可变语境切片句柄 $f^*(\mathbf{CtxIR}(x_p))|_{B_f}$**：通过内容寻址（`snapshotSha256`）传递受派方真正依赖的局部 $\Sigma_1$ 片段（如已绑定的 `omb.probe` / `omb.data` 上下文、房间公告栏版本号）、从 $\mathcal{I}_{\mathrm{inv}}(x_p)$ 筛选的相关硬约束子集、文件/产物位置锚点（替代反复拷贝整份文本），以及严格的 $\mathsf{Auth}(f)$ 溯源头；
  - 在 `thread: "standing"` 常驻工作线程上，该切片句柄同样接入 $x_c$ 的 **$\Sigma_1$ 分键水位表**！同一项工程中 Chief 连续向同僚派发第 2、3 轮关联任务时，共享背景切片若 `snapshotSha256` 未变即自动折叠为单行恒等见证（**跨跳 `L1` 幂等律**），大幅削减多跳 Token 开销；
  - `teammate-prompts.ts` 中的 `outstanding` 与 `questions` 同样拆解为独立 $\Sigma_1$ 水位键（按 `requestId` 局部更新），不再每轮整段 `JSON.stringify` 重写易变前缀。

### 4.4 多目标扇出与房间并行车道的 2-胞腔汇合方块（`G5` + 障碍机检）

在对称幺半对应—余跨度 $(\infty,2)$-双装备 $\mathbb{C}\mathrm{orr}_{(\infty,2)}(\mathcal{X})^\otimes$ 底座上，当发起方（或房间主线程）通过 `coordinate_bots(botIds = [b_1, \dots, b_k])` 或 `room-jobs.ts:openLane` 并行分派 $k \ge 2$ 路工作时，这在几何上不是 $k$ 条互不相干的孤立文本，而是一张在运行期保持显式二阶分层拓扑、服从一般通讯链 `2`-胞腔纵横交换相干律且动态可自省的 **`theory-geometry/1 §2.3` 多翼 2-胞腔推出/融合方块 $\square_{\mathrm{fan}}$**：

$$
\square_{\mathrm{fan}} = \Bigl(\,\mathrm{fanId},\;\; T_0 = B_{\mathrm{shared}},\;\; \bigl(T_i = (x_{c_i}, \mathrm{report}_i, \mathrm{ev}_i)\bigr)_{i=1}^{k},\;\; P = x_p^{\mathrm{resume}},\;\; \kappa = \texttt{iterated\_pushout},\;\; \mu_{\mathrm{fan}}\,\Bigr).
$$

- **公共底 $T_0$**：所有并行翼共享的一份只读固定释放边界（共同背景快照 + 房间公告 + 共享附件哈希），**存储一次、多翼引用**；
- **并行翼 $T_1, \dots, T_k$**：各自独立在隔离线程/房间车道运行，终结时返回 `result` + 宿主观测 `TurnEvidence`（`filesChanged`、`commands`、`toolCalls`、`errors`、`outward`）+ 产物 `sha256`；
- **顶点 $P$ 的确定性汇合障碍机检 $\mu_{\mathrm{fan}}$（在 `composeResume` 唤醒发起方之前由宿主机械执行，未闭合障碍显式收束入障碍余核直和束 $\bigoplus_\gamma \mathcal{P}_\gamma$，绝不压扁抹平）**：
  1. **`strict_commuting`（无冲突正交合流）**：全部 $k$ 翼终结为 `completed`，且任意两翼 $i \neq j$ 的写面 `filesChanged_i ∩ filesChanged_j = ∅`、无未答提问、无中断重跑；
  2. **`invertible_mate`（经 `shareAnswer` 去重或顺序可重排合流）**：存在合并回答或可判定非重叠修改；
  3. **`lax_cofiber_gap`（部分完成 / 挂起等待）**：部分翼处于 `needs_input`（`asking(a)` 中断唤醒）或 `stalled` / `failed`（附带 `ResumeFault` 作用域分类：`SERVER_WIDE` vs `own`），明确列出缺失翼与可用局部成果；
  4. **`obstruction_open` / `OverlapConflict`（并行写面冲突或对外副作用中断）**：两翼修改了同一文件且哈希不一致，或某翼触发 `outwardInterrupted`（`runtime/tree.ts` 已产生不可逆外部副作用后被重启截断）。
- **收益**：发起方被 `composeResume` 唤醒时，首部即收到**机器核验的 2-胞腔汇合诊断表**（绝不代替人工/主控 Agent 裁决，但彻底杜绝多翼写覆盖或悄悄漏掉半途失败翼的失真）。

### 4.5 房间多方投影与最小子覆盖路由

1. **房间事件复形与按成员显式保层差分投影**：
   - 将 `room-transcript.ts` 的消息序列升级为保关系边的轻量事件复形（显式保留 `reply_to`、`mentions`、`reaction`、`lane_fork`/`lane_result`、`peerPost` 与 `bulletin_rev`）；
   - 为每个成员纤维 $(r, b)$ 构造运行期动态可自省的**成员投影函子 $\Pi_{r,b}$**（基于 `HandedState` 维护 $(r, b)$ 纤维上的单调截面 $\Sigma_0 < \Sigma_1 < \Sigma_2$）：不仅保留 16 字符内容行哈希以识别 `updated / earlier / fresh`，还将已回贴的并行车道长结果压缩为“结果见证摘要 + 详情锚点”，并把房间增量差分能力从 `ROOM_SESSION_ENGINES = { claudeAgent }` 推广至所有支持增量投递或 $\mathbf{CtxIR}$ 编译的引擎。
2. **从二元路由升级为最小活跃覆盖选择（兼容 `ROOM_ROUTING_STATE_KEYS`）**：
   - `decideRoomResponder` 的输入状态从 6,000 字符纯文本尾窗升级为**房间活体前沿摘要**（最近关键交互 + 活跃车道归属 + 显式引用对象）；
   - 路由输出在单选 `member` 与全员 `everyone` 之间引入**最小子覆盖 `subset(botIds[])`**（对应 `room-jobs.ts:useLanes` 的自然并行车道激活），同时在直连 Cloud Pro 固定中继时保持向 `ROOM_ROUTING_STATE_KEYS` 的向下兼容投影。

---

## 五、范畴 C 数学规格：异构服务商 CLI 载体学说、三层合同分解与跨 CLI 态射衔接

本节面向 `drivers/claude*.ts`、`drivers/codex*.ts`、`drivers/antigravity*.ts`、`drivers/acp/*.ts`、`drivers/turn-mcp.ts`、`drivers/own-mcp-http.ts`、`tool-count-limit.ts`、`host/warm-summary-host.ts` 与 `contracts.ts`，将十余种行为高度异构的 CLI 驱动纳入同一范畴规格。

### 5.1 服务商 CLI 载体学说空间 $\mathbf{Doct}_{\mathrm{CLI}}$（拒绝虚假同构）

每种服务商 CLI 驱动 $P \in \mathbf{Drv}$ 都不是“同构的纯文本管道”，而是具备不同原生代数能力的**载体学说（Carrier Doctrine）**：
$$
\mathcal{D}_P := \bigl(\,\mathcal{C}_{\mathrm{sys}}(P),\;\; \mathcal{C}_{\mathrm{proc}}(P),\;\; \mathcal{C}_{\mathrm{comp}}(P),\;\; \mathcal{C}_{\mathrm{mcp}}(P),\;\; \mathcal{C}_{\mathrm{res}}(P)\,\bigr).
$$

基于 `v0.1.181` 真实源码，四大代表驱动族的精确载体剖面如下：

| 驱动族 $P$ | $\mathcal{C}_{\mathrm{sys}}$（提示承载） | $\mathcal{C}_{\mathrm{proc}}$（进程—会话纤维） | $\mathcal{C}_{\mathrm{comp}}$（原生压缩态射） | $\mathcal{C}_{\mathrm{mcp}}$（工具传输与预算商） | $\mathcal{C}_{\mathrm{res}}$（恢复语义） |
| --- | --- | --- | --- | --- | --- |
| **Claude Code** (`claude.ts`) | `separate_cached_prefix`（`--append-system-prompt-file` + `<system-reminder>` + 1h 前缀缓存保活） | 1:1 per `(thread,bot)`；支持 `--fork-session` 无污染分叉（保活/温摘要） | `fork_compact`（读热缓存 `/compact` 产出新 `session_id` + `get_context_usage` 分类读数） | 支持 `ownMcpOverHttp`（需 `OMB_OWN_MCP_HTTP=1`）；支持 `tool_search` 延迟加载 | `strictResume`；`--replay-user-messages`（$\ge 2.1.282$） |
| **OpenAI Codex** (`codex.ts`) | `session_init_system`（`developerInstructions`）+ `thread/inject_items` | 1:1 per `(thread,bot)`（`codex app-server` NDJSON-RPC 租约 `CodexLease`） | `inplace_compact`（`thread/compact/start`，原地执行、**无压缩后精确窗口读数**） | 逐机器人重命名 MCP；`shell_environment_policy` 层覆盖互斥 | `thread/resume`；对 `config/cli/login/provider` 零漂移硬敏感 |
| **Antigravity / Gemini** (`antigravity.ts`) | 原生 `agy`：`sessionSystemPrompt`；托管包 `agy_acp_server`：`inline_first_turn` | 1:1（托管包冷启 ~1GB Python 解包、`90s` 超时、`AGY_ACP_DEFAULT_MODEL` 绑定） | `opaque_silent`（`contextReading: "meter"` 不驱动宿主压缩） | 原生 CLI 支持未声明 HTTP MCP + `antigravityCliToolBudget` 字节预算；严苛 Schema 需 `PATCH-003` 净化 | `session/resume`（非 `session/load`）；需 `cleanAntigravityTextStart` 过滤首块噪声 |
| **通用 ACP 族** (`acp/core.ts`：OpenCode / Mistral Vibe / Hermes / Kimi / Cursor / Grok 等) | 多数为 `inline_first_turn`（`splitSessionPrompt`），少数支持 `sessionSystemPrompt` | 分化为 `1:N`（OpenCode `shareProcess`，每会话 ~100MB vs 每进程 ~450MB）与 `exclusive_reload`（Mistral Vibe `closeBeforeLiveLoad`） | `opaque_silent`（当前仅靠 `ACP_PROMPT_RE_ANCHOR_TURNS = 8` 盲重发全文） | 依 `agentCapabilities.mcpCapabilities.http` 分化 `http/advertised/stdio`；受 `tool-count-limit`（128）与 `tool-schema-profile` 约束 | `session/load`（部分无完成帧需 `loadUntilReplayQuiet`）；部分重发推理块（Hermes） |

### 5.2 启动合同的三层正交分解（根治不必要的冷重启与缓存击穿）

将当前混杂单一哈希的 `spawnContract` / `codexSpawnContract` / `liveSessionKey` 严格分解为三层拉回纤维乘积：
$$
\mathrm{Contract}_P \;\cong\; \mathrm{ProcContract}_P \;\times\; \mathrm{SessContract}_P \;\times\; \mathrm{TurnDelta}_P.
$$

1. **进程层合同 $\mathrm{ProcContract}_P$（变动才触发 OS 进程重建）**：
   - CLI 二进制指纹（`cliIdentity`）、账号/认证身份（`codexLoginIdentity`、`CLAUDE_CONFIG_DIR`）、沙箱/隔离盒边界（`box`）、`cwd`、以及**无法走 HTTP 只能靠启动参数注入的 stdio MCP 拓扑**；
   - **HTTP MCP 上升律（结合 `own-mcp-http.ts`）**：凡支持 `ownMcpOverHttp`（`http` 或 `advertised` / `takesUnadvertisedHttpMcp`）的引擎，将 OpenMausBot 内置 MCP（`agents/browser/computer/data/email/device`）默认提升至环回 HTTP 端点，并通过请求头传递回合级权限与工具配额（`x-omb-tool-limit`、`x-omb-tool-share`）。此举在几何上把 MCP 策略变动从 $\mathrm{ProcContract}_P$ **下降至 $\mathrm{TurnDelta}_P$**，同时省去每个子进程约 7 个 Node 线程开销并消灭 `restartOnMcpChange` 冷重启！
   - 对 `coldStartCost === "expensive"` 的引擎（如 Antigravity 托管运行时）或 `shareProcess === true` 的引擎（如 OpenCode），进程池索引严格解耦为 `ProcPoolKey(instanceId, procContractHash)`，与上层 `(threadId, botId)` 会话多路复用。
2. **会话层合同 $\mathrm{SessContract}_P$（变动时保活进程，仅重建/重配置会话）**：
   - $\Sigma_0$ 稳定前缀哈希、`model / variant`、`sessionScopedApproval` 模式、`toolScope` 白名单；
   - 对支持会话内切模/切权重的驱动（`sessionModelSwitch: "in-session"`、`sessionScopedApproval: true`），通过控制帧（如 `session/set_config_option`）在热会话内变更，不杀进程；对 Antigravity 等切换模型触发重拉目录（1.3–1.8s）的驱动，按 `(procKey, defaultModel)` 预热分桶。
3. **回合增量层 $\mathrm{TurnDelta}_P$（零重启、零前缀击穿）**：
   - 仅含本轮变动的 $\Sigma_1$ 分键差分（含 `roster` 变更、`availability`、`outstanding`、`pluginContexts` 脏键）、$\Sigma_2$ 未见消息增量（`HandedState`）与用户当轮输入；
   - 在 Claude 下走 `<system-reminder>`，在 Codex 下走 `thread/inject_items` 或 turn 输入，在 ACP 下走 `turnPrompt.note` 尾块（严格保留 Antigravity 1.5.14 首块解析命令的约束！）。

### 5.3 编译—观测伴随 $\mathsf{Compile}_P \dashv \mathsf{Observe}_P$（`G4` 语法—语义对偶与显式擦除边界）

在概念层上，从规范中间呈示 $\mathbf{CtxIR}$ 到服务商原生线协议 $\mathbf{WireFrame}_P$ 的编译与运行时事件观测构成一组 **`G4` 语法—语义伴随对**，其核心纪律是**强制声明 `erasure_boundary`（擦除边界）**：

$$
\mathsf{Compile}_P : \mathbf{CtxIR}(T) \times \mathrm{SessState}_P \longrightarrow \mathbf{WireFrame}_P, \qquad
\mathsf{Observe}_P : \mathbf{RuntimeEvent}_P^* \longrightarrow \Delta\mathrm{SessState}_P \times \Delta\mathcal{I}_{\mathrm{inv}}^{\mathrm{host}}.
$$

- **按载体学说自动特化编译策略**：
  - **`separate_cached_prefix`（Claude）**：$\Sigma_0$ 锚定系统前缀文件；仅将脏键 $\Delta \Sigma_1$ 与 $\Delta \Sigma_2$ 编入 `<system-reminder>`；保活探针（`claude-keepwarm.ts`）与温摘要（`claude-warm-summary.ts`）直接读取 $\mathrm{ProcContract}_P + \Sigma_0$，确保字节级缓存命中；
  - **`session_init_system`（Codex / 原生 Antigravity）**：$\Sigma_0$ 绑定会话初始化；脏键 $\Delta \Sigma_1$ 与未见增量分块送入；`PATCH-003` 工具 Schema 净化函子 $\mathsf{Sanitize}_P$ 与 `tool-count-limit` / `sessionToolBudget` 统一作为 $\mathsf{Compile}_P$ 的工具面子函子执行（且在重试学习上限后回写 `Doct_CLI` 运行时缓存，不污染 $\mathbf{CtxIR}$）；
  - **`inline_first_turn`（通用 ACP）**：首轮发送 $\Sigma_0 + \Sigma_1 + \Sigma_2$；后续回合仅发送脏 $\Delta \Sigma_1$；将粗暴的 `ACP_PROMPT_RE_ANCHOR_TURNS = 8` 全量系统提示重发升级为**分级重锚**：每 $N$ 轮仅重锚紧凑的 $\mathcal{I}_{\mathrm{inv}}$（宿主实测 + 活跃硬约束）与核心身份摘要，除非观测到 `contextFell` 或会话重建才重发完整 $\Sigma_0$。

### 5.4 跨服务商 CLI 迁移的 `G6` 诚实部分莫里塔桥与原生压缩 2-胞腔对账

#### 5.4.1 跨 CLI 会话迁移：经 $\mathbf{CtxIR}$ 因子化的部分莫里塔桥与异构衔接余跨度（`G6`）

当线程 $T$ 因用户切模、额度耗尽回落（`TurnUsageLimitRefusedError`）、进程崩溃或房间跨引擎轮转而从引擎 $P$ 的会话 $s_P$ 迁往引擎 $Q$ 的会话 $s_Q$ 时，不再退回 24KB/40 条线性截断的 `buildRecoveryText`，而是在双装备 $\mathbb{C}\mathrm{orr}_{(\infty,2)}(\mathcal{X})^\otimes$ 中沿运行期显式保层、动态可自省的**异构 CLI 衔接对应—余跨度与 `G6` 桥接态射**执行结构化迁移：

$$
s_P \xrightarrow{\;\mathsf{Observe}_P^{\mathrm{final}}\;} \mathbf{CtxIR}(T) \xrightarrow{\;\mathsf{Compile}_Q^{\mathrm{cold}}\;} s_Q
\qquad \Bigl(\text{其载体语义嵌入构成衔接余跨度 }\mathcal{D}_P \longrightarrow \mathcal{M}_{P,Q}^{\mathrm{ctx}} \longleftarrow \mathcal{D}_Q\Bigr).
$$

严格遵守 `theory-geometry/1 §2.2` `G6` 诚实性门禁，该迁移记录**双表见证**：
1. **守恒不变量字典（`invariant_dictionary`，保证跨 CLI 零失真）**：
   - $\Sigma_0$ 全部常驻规范与权限边界；
   - 全部活跃 $\Sigma_1$ 分键状态（含 `omb.data`、`omb.probe` 最新快照，强制在新会话 $s_Q$ 置冷水位并重发首份完整块）；
   - $\mathcal{I}_{\mathrm{inv}}(T)$（宿主实测修改文件/未答卡片/在途委派 + 带锚点关键约束）；
   - $U_{\mathrm{kept}} = \operatorname{Cl}_{\mathrm{supp}}(W_{\mathrm{recent}} \cup \partial_{\mathrm{live}})$ 支撑封闭活跃子复形 + 不可变纪元表 $\mathcal{E}_{\mathrm{dag}}(T)$（预算不足时按纪元时间逆序降级为锚点索引，绝不切断 $\partial_{\mathrm{live}}$！）。
2. **显式损耗见证（`loss_witness`，严禁冒充无损同构）**：
   - 明确记录不可跨服务商传输的私有状态：原引擎 KV 前缀缓存热度、厂商私有隐藏推理链（thinking trace）、原生黑盒压缩内部状态，以及两引擎工具 Schema/能力差集（例如从支持 `nativeVideoBytes` 切至不支持的引擎）；
   - 新会话 $s_Q$ 的 `HandedState` 与分键水位 $W_{s_Q}$ 严格从零初始化，绝不继承 $s_P$ 的已读假定。

#### 5.4.2 原生压缩 vs. 宿主 $\mathbf{CtxIR}$ 的松弛 2-胞腔对账（`G5` + `CE-13` 诚实性）

对于支持原生压缩的驱动（Claude `/compact` 分叉、Codex `thread/compact/start`、ACP 静默自压缩），原生压缩 $\mathsf{Compact}_P^{\mathrm{nat}}$ 与宿主局部化/纪元折叠 $\mathsf{Compact}_{\mathrm{host}}$ 组成如下 2-胞腔比较方块：

$$
\begin{array}{ccc}
(s_P,\; \mathbf{CtxIR}_k) & \xrightarrow{\;\;\mathsf{Compact}_P^{\mathrm{nat}}\;\;} & (s'_P,\; \mathbf{CtxIR}_k^{\mathrm{stale}}) \\[6pt]
{\scriptstyle \mathsf{Compact}_{\mathrm{host}}}\downarrow & \Downarrow\,\mu_{\mathrm{comp}}\;(\texttt{lax\_cofiber\_gap}) & \downarrow{\scriptstyle \mathsf{Reconcile}_P} \\[6pt]
(s_P^{\mathrm{rebuild}},\; \mathbf{CtxIR}_{k+1}) & \xrightarrow{\;\;\mathsf{ReAnchor}_P\;\;} & (s'_P,\; \mathbf{CtxIR}_{k+1}^{\mathrm{synced}})
\end{array}
$$

- **严禁假称严格交换**：由于厂商原生压缩是黑盒有损算子，该方块的交汇律 $\mu_{\mathrm{comp}}$ 诚实定性为 **`lax_cofiber_gap`**（单向松弛对账，绝非严格交换 `strict_commuting`）；
- **三步机械对账协议（直接升级 `warm-summary-host.ts` / `claude-warm-summary.ts` / `codex-compact.ts`）**：
  1. **压缩前锚定注入**：向支持自定义指令的原生压缩（如 Claude `summaryInstructions`）注入压缩后的 $\mathcal{I}_{\mathrm{inv}}^{\mathrm{host}}$ 骨架（未答卡片、在途委派、关键约束 ID），防止原生摘要漏掉宿主外部状态；
  2. **压缩后精准重锚（替代全清 `PromptSplitReceipt` 与粗糙 2 轮回放）**：
     - 对 Claude 分叉压缩：将 `keptAfterSummary` 从盲留最后 2 轮用户消息升级为标记 **$U_{\mathrm{kept}}$ 支撑封闭前沿 + 全部活跃 $\mathcal{I}_{\mathrm{inv}}^{\mathrm{host}}$ 与未锚定 $\Sigma_1$ 关键键**为 `unseen/reanchor`，同时保持 $\Sigma_0$ 前缀哈希不变；
     - 对 Codex 原地压缩（无压缩后窗口读数）与 ACP 静默压缩：当观测到 `contextCompaction` 项、`usage.compacted` 或 `contextFell`（回合间 token 数非正常回落）时，立即把 $\mathrm{desc}(T)$ 标为 `UnresolvedCoherence`，在下一轮自动向热会话注入轻量 $\mathcal{I}_{\mathrm{inv}}^{\mathrm{host}}$ + 活跃 $\Sigma_1$ 校验块，并记录宿主侧同步纪元指针（标记 `engineCompaction: true` 但与宿主 `EpochDAG` 对齐锚点）。

---

## 六、形式化算子清单与待验证不变量草案（向验契 / 枢接 / Koda / 拓维对齐）

### 6.1 服务端操作语言 $\widehat{K}_{\mathrm{srv}}$ 的七个本原算子

本草案提出将 T1 全部跨范畴行为收束为七个签名明确、职责正交的服务端算子（严格区分只读 `OBSERVE`、纯结构变换与有损/副作用操作）：

| 算子名 | 类型签名 | 所属范畴 | 确定性 / 副作用 / 截断级别 |
| --- | --- | :---: | --- |
| **`ObserveLog`** | `Store × RuntimeDB × PluginCtx -> X_T` | A+B | 确定性只读（`OBSERVE`）；`truncation_level: 0`；无损抽取自然位置与关联边 |
| **`CloseSupport`** | `(X_T, W_recent, ∂_live) -> U_kept ⊆ X_T` | A | 确定性纯计算；满足 `02 eq-substructure-condition` 端点封闭与不复制祖先原则 |
| **`LocalizeStruct`** ($L_{\mathrm{struct}}$) | `CtxIR -> CtxIR` | A | 确定性幂等（`G2`）；零 LLM；执行 `supersedes` 消冗与工具输出见证折叠 |
| **`FoldEpoch`** ($q_{\mathrm{sem}}$) | `(CtxIR, span) -> (CtxIR', Epoch_m)` | A | 可选辅助模型（有损，`lossy_truncation: true, adopted: false`）；必填 `collapse_kernel`；只折叠新增区间 |
| **`SliceHandoff`** ($f^*$) | `(CtxIR(x_p), f, B_f) -> (Envelope, ρ_f)` | B | 确定性权限门禁（`directed_1`）；强制 $\mathsf{Auth}$ 单调非增与可见域拉回过滤 |
| **`CheckFanIn`** ($\mu_{\mathrm{fan}}$) | `(T_0, [T_1..T_k]) -> ConfluenceReport` | B | 确定性 2-胞腔障碍机检（`G5`）；判定 `strict_commuting / lax_cofiber_gap / OverlapConflict` |
| **`CompileToCLI`** ($\mathsf{Compile}_P$) | `(CtxIR, SessState_P, D_P) -> (WireFrame_P, ΔWatermark, LossWitness?)` | C | 确定性（`G4` 伴随 + `G6` 跨引擎桥）；依三层合同分派热复用/会话重绑/冷重建，严守 `PATCH-003` Schema 无损净化 |

### 6.2 跨条线接口对齐与开放边界清单

本阶段严守独立草拟纪律，以下接口与不变量边界明确列出，供第二阶段多条线合流评审对齐：

1. **与 `@验契` 对齐（机械化形式契约与不变量扩展）**：
   - 在既有 `runtime/invariants.ts`（`I1–I9`）与 `docs/01`（`L1–L5`）之上，建议联合确立 **T1 七条可机检定律（`T1-L1`～`T1-L7`）**：
     - `T1-L1`（结构局部化幂等律）：$L_{\mathrm{struct}}(L_{\mathrm{struct}}(C)) = L_{\mathrm{struct}}(C)$ 且保持 $\partial_{\mathrm{live}}$；
     - `T1-L2`（单代纪元防二次漂移律）：$E_m$ 的 `span` 与既有 `parentEpochs` 的自然位置区间两两不交，严禁把旧 `S_prose` 作为待折叠原文二次重摘要；
     - `T1-L3`（支撑封闭与自然位置反链律）：保留窗口中任一活跃卡片/在途委派/活跃插件锚点均不断链，每个折叠单元均携带可回查 $\widehat{N}_{\mathrm{log}}$ 的 `collapse_kernel`；
     - `T1-L4`（有向权限单调与无环无死锁律）：任意跨线程切片 $\rho_f$ 与报告回传严格满足 $\mathsf{Auth}$ 非增与上行坍缩至 `AUTHORITY.info`，且 `B_handoff` 保持 `I1–I9`；
     - `T1-L5`（房间纤维不坍缩律）：同房间同引擎两成员交替发言不互相清空彼此的 `HandedState` 与分键水位（除非触发显式全局容量驱逐并记入审计事件）；
     - `T1-L6`（三层合同最小扰动与跨 CLI 诚实损耗律）：仅变动 $\mathrm{TurnDelta}_P$ 时触发零进程重启与零 $\Sigma_0$ 前缀变更；跨引擎迁移必须输出非空 `invariant_dictionary` 与显式 `loss_witness`；
     - `T1-L7`（原生压缩松弛对账律）：原生压缩或 `contextFell` 发生后，下一轮必完成 $\mathcal{I}_{\mathrm{inv}}^{\mathrm{host}}$ 与脏 $\Sigma_1$ 重锚，消除无声失同步。
   - **待共同判定**：上述 `T1-L1..L7` 哪些纳入 TypeScript 服务端确定性不变量自检（运行时/Vitest 属性测试），哪些上浮至 `concept-architecture-workbench` 做 Lean 4 / `anima-env` 核心抽象核验。

2. **与 `@枢接` 对齐（服务端语境内核与水位协议落位）**：
   - `system-prompt.ts` 的 18 个 `VOLATILE_SECTIONS` 与 `plugin-context.ts` 的 `PluginContextWatermarks` 如何合并为统一的 `IndexedContextWatermarks` 存储及原子提交钩子（对齐 `Handoffs.onEvent` 的 `actedOn` 提交语义，确保未送达模型的回合绝不推进任何键的水位）；
   - $\mathbf{CtxIR}$ 持久化落位策略：以 `message-db.ts` 内的结构化 `kind: "compaction"` 扩展字段（向后兼容旧 `CompactionRecord`）+ 内存可重建索引为主，避免引入脱离 `store.ts` 的第二套主状态库。

3. **与 `@Koda` 对齐（进程池纤维键、房间运行时与各 CLI 实装约束）**：
   - 将 `claude.ts`、`codex-warm.ts`、`acp/core.ts` 与 `room-context.ts` 的热进程/租约映射键从 `threadId` 升级为 `(threadId, botId)`（或对 `shareProcess` / 昂贵冷启运行时解耦为 `ProcPoolKey` $\leftarrow$ `SessionKey(threadId, botId)`）时的内存上限与 LRU 淘汰策略；
   - `ownMcpOverHttp` 在 `botBox` 开启与关闭两种模式下的连通性边界（当前 `own-mcp-http.ts:19` 在 `boxed === true` 时保守关闭，需 Koda 评估沙箱内环回直连可行性）；
   - Codex `thread/compact/start` 缺少压缩后 token 读数、ACP 静默压缩与 Antigravity `AGY_ACP_DEFAULT_MODEL` 切模延迟的工程监测与池化方案。

4. **与 `@拓维` / T2 前端可视化及 `@铸器` 工作台对齐（只读投影、原生主干锁定与零倒置红线）**：
   - **T1 $\to$ T2 只读投影接口（`OBSERVE`，零双向状态写入）**：$\mathbf{CtxIR}$ 的 $\Sigma_0 < \Sigma_1 < \Sigma_2$ 分层体积分布、$L_{\mathrm{struct}}$ / $q_{\mathrm{sem}}$ 纪元 DAG、`collapse_kernel`、五态下降状态、`B_comm` 活体通讯边与 $\square_{\mathrm{fan}}$ `2`-胞腔汇合障碍、`Doct_CLI` 缓存命中与进程纤维复用状态，均可通过轻量只读快照端点投射给 T2（`probe-manifold` / `PlacesRail`），与 [`docs/13`](../13-力驱动几何涌现、正交参数收束与实时热更新规范.md) 的算子力场及 `lax_cofiber_gap` 视觉语义天然同构；
   - **原生计算主干与宿主薄适配桥边界（`[NORM-2026-12-25-BACKLOG: OMB-PLUGINS-ADAPTER]`）**：重型结构扫描、图谱/语境纤维化计算、组合编译发码（唯一锁定原生双靶 `supported_targets = ["rust", "julia"]`，不在 Python 或 TypeScript 侧发射或维护平行图谱/代数求解器）与 Lean 4 形式核验统一锁定 `concept-architecture-workbench` 的 `Rust + Julia + Lean 4` 原生工具链；WebGL2 / TypeScript / JavaScript（`ui-suite/`、宿主界面补丁、`openmausbot-src/shared/context-geometry/` 宿主侧投影）与 Python（`omb_plugins/`、`scripts/`）严格定界为只读渲染宿主、UI 交互桥接与 MCP / CLI 薄协议适配器，严禁向 Python/TS 适配壳新增重型图/代数求解内核；
   - **不倒置边界**：OpenMausBot 服务端 $\mathbf{CtxIR}$ 仅为宿主侧结构化语境呈示（`open_world: true, adopted: false`），不反向把对话/CLI 专有字段强加给工作台一般环境 `anima-env/2` 或 `probe-site/1`。

5. **需在第二阶段收敛决策的四项开放设计问题**：
   - **开放问题 Q1（多代纪元上限时的二级归并策略）**：当超长会话累积超过阈值（如 $> 16$ 个不可变纪元 $E_m$）时，是采用固定扇入的树形分层归并（显式递增 `genDepth` 并保留底层回查锚点），还是将最旧纪元沉降为按需 `session_search` 索引（仅保留 $\mathcal{I}_{\mathrm{inv}}$ 与目录头）？
   - **开放问题 Q2（跨线程切片 $B_f$ 的默认构造粒度）**：在 `coordinate_bots` 未显式传切片选择器时，宿主默认自动附带哪些只读上下文（如活跃 `pluginContexts` 句柄 + 房间公告版本号 + 显式关联文件哈希），以避免过度注入破坏受派方注意力？
   - **开放问题 Q3（同房间同引擎并发热进程配额）**：按 `(threadId, botId)` 解除纤维坍缩后，面对 6–10 人大房间，单引擎最大并发热进程数与闲置回收窗口如何与 `claude-keepwarm` / `MemoryShort` 联动？
   - **开放问题 Q4（渐进式演进与向下兼容切片）**：第一批最小可验证垂直切片（MVP）应优先落地“$\Sigma_1$ 分键水位 + 房间 `(threadId, botId)` 纤维键解耦 + 不可变单代纪元 `EpochDAG`”，还是同步引入跨 CLI 的 $\mathbf{CtxIR}$ 恢复编译器？

---

## 七、诚实性自检与未验证项说明

1. **已核验依据**：本草案全部源码引用均已逐文件实地读取核对自 `/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/server/`（含范畴 A 9 个核心文件、范畴 B 10 个核心文件、范畴 C 10 余个核心驱动与契约文件），以及项目级权威定义 `00/02/06/07`、工作台规格 `18/20`、`ANIMA_ENV_SEMANTICS.md` 与 `symbol-ledger.json`；本阶段未触碰任何源码、运行态配置或只读数学原稿。
2. **明确未验证项**：
   - 本草案尚未经过第二阶段与 `@验契`、`@枢接`、`@Koda`、`@拓维` 的跨条线对拍评审；
   - 各服务商 CLI 在 `v0.1.181` 之后的真实线协议行为（如 Claude 2.1.325+ 对多段 `<system-reminder>` 的前缀缓存命中率、Codex `thread/inject_items` 实际注入语义与 `botBox` 内环回 HTTP MCP 兼容性、Antigravity 原生 CLI 并发会话上限）尚未在本阶段进行实机基准测试，需在后续合流进入工程验证阶段时实测确证。
