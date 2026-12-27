# 16 · T1 服务端上下文、通讯链几何与异构服务商 CLI 衔接统一收敛总方案（10 条线盲审合流定稿草案）

- **统筹收敛**：Nimbus（后勤部门幕僚长）
- **定稿时间**：2026-11-28（Asia/Shanghai，UTC+08:00）
- **协同房间**：`OpenMausBot 核心演进与函子插件`（`22e3e5bc-9622-4f24-806d-f4fa4190e606`）
- **前置立项总纲**：[`15-T1服务端上下文压缩拓扑优化专题立项与现有代码几何资料索引.md`](15-T1服务端上下文压缩拓扑优化专题立项与现有代码几何资料索引.md)
- **合流输入源（第一阶段 10 份零预设盲审独立草案，存放于 [`docs/t1-proposals/`](t1-proposals/)）**：
  1. **Otto（首席数学家）**：[`T1-方案草案-Otto.md`](t1-proposals/T1-方案草案-Otto.md)（60.7 KB · 统一双拉回几何结构、$\mathbf{CtxIR}$ 与七算子规格 $\widehat{K}_{\mathrm{srv}}$）
  2. **验契（代码形式化与验证工程师）**：[`T1-方案草案-验契.md`](t1-proposals/T1-方案草案-验契.md)（52.5 KB · 9 条源码最小反例 `CE-T1-01..09`、18 条形式化定律 `T1-A1..C6` 与 `I1–I18` 不变量门禁）
  3. **枢接（插件内核与上下文协议专员）**：[`T1-方案草案-枢接.md`](t1-proposals/T1-方案草案-枢接.md)（52.2 KB · 分层提示词阶梯、统一水位账本、封存纪元与跨线程截面拉回协议）
  4. **Koda（后端与守护服务维护专员）**：[`T1-方案草案-Koda.md`](t1-proposals/T1-方案草案-Koda.md)（53.1 KB · 房间无互踢多路复用、三级启动契约、默认回环 HTTP MCP 桥、原生压缩同步与出站保活监控）
  5. **精简（优化与简化专员 · 理论与工具深度锚定版）**：[`T1-方案草案-精简.md`](t1-proposals/T1-方案草案-精简.md)（66.8 KB · 常驻相对商 $\mathcal{D}[W_{\mathrm{res}}^{-1}]$、句柄复用 $\operatorname{Eval}_{\mathrm{ref}}$、区间重建商、共同契约 $K_0$ 接缝降阶、四栏比较纤维纪律，以及直连 `optimization_spec.py` / `dev-run-monitor` / `math_compiler.rs`）
  6. **铸器（工具架构与转化负责人）**：[`T1-方案草案-铸器.md`](t1-proposals/T1-方案草案-铸器.md)（43.1 KB · 工具轨迹纤维 `TraceAtom`、写遮蔽商 $q_{\mathrm{shadow}}$、产物锚点账本、`UniversalToolBridge`、三层低延迟纯内核转化架构与 Lean 过门清单）
  7. **巧匠（工作台实现与收验工程师）**：[`T1-方案草案-巧匠.md`](t1-proposals/T1-方案草案-巧匠.md)（47.4 KB · 12 处退化归因、11 类零侵入脱敏探针 `P-A/B/C/X`、`T1-Bench` 三层 16 用例评测集与 `Phase 0→4` 渐进路线）
  8. **观象（拓扑视觉与信息界面设计师）**：[`T1-方案草案-观象.md`](t1-proposals/T1-方案草案-观象.md)（37.0 KB · 会话语境复形、分层折叠树反链覆盖、服务商方言图卡与 `probe-manifold` 零转译可观测几何）
  9. **绘境（OpenMausUI 前端工程与宿主集成专员）**：[`T1-方案草案-绘境.md`](t1-proposals/T1-方案草案-绘境.md)（43.4 KB · $X_M / F_{\mathrm{Wire}} / F_{\mathrm{UI}}$ 三层正交协议桥、`180ms` 单调 `rev` 的 `t1.delta` 流式聚帧、`omb-runtime` 虚拟站点及面向 T2 的非侵入 `TranscriptQuotientHints`）
  10. **合契（插件契约与补丁收验专员）**：[`T1-方案草案-合契.md`](t1-proposals/T1-方案草案-合契.md)（35.0 KB · `CompactionTopologyV1` / `ProviderCursorEnvelopeV1` / `runtime.db` 旁路表向下兼容持久化、崩溃确定性回退与 `PATCH-006..008` 台账门禁）
- **隔离边界与安全红线**：本总方案为架构与契约设计正本（第一阶段收口对 `openmausbot-src/`、`ui-suite/`、`/Applications/OpenMausBot.app`、`~/.openmausbot`、`信息处理核/` 与 `concept-architecture-workbench/` 均保持 **100% 零修改**）；后续代码实施严格限定于隔离版本沙箱（`isolated-verified`），待 Wave 2 Step 2C 封板锁定新基线 SHA-256 且核心逻辑通过 Lean 4 过门后按波次推进。

---

## 一、盲审合流核心发现：十条线在零预设下的高度结构同构

在完全清除先验框架并严守盲审隔离的前提下，10 位跨部门专员直接审阅 OpenMausBot `v0.1.181` 服务端近 30 个源码模块与项目既有几何/精简理论资产后，独立得出了**高度一致的共同病根诊断**：

> **OpenMausBot 服务端三大范畴（A 单会话上下文、B 多智能体与房间通讯链、C 各服务商 CLI 驱动）的 Token 膨胀、多代失忆、房间冷重启乒乓风暴与跨 CLI 断层，并非三个孤立问题，而是「过早的一维字符串压扁 + 异频状态单哈希捆绑 + 基空间 `threadId` 与成员纤维 `(threadId, botId)` 混同 + 数据面代理子进程重复物化」在三个切面上的同源投射。**

### 1.1 源码级九大可复现缺陷与反例锚定表（综合全员审计与验契 `CE-T1-01..09`）

| 缺陷锚点 | 范畴 | `v0.1.181` 真实源码病灶 | 结构与精简理论定性 |
| :--- | :---: | :--- | :--- |
| **`CE-T1-01`** | A | `conversation-compaction.ts:89-93` 将上代 `priorSummary` 经 `selectReplay` 包装再送入 `compaction-summary.ts:23-81` 双重 `JSON.stringify` 重摘要并按 `6,000B` 掐腰截断；`foldPoint` 按倒数第 2 条 `user` 线性盲切 | 对 0-截断有损商 $q_{\mathrm{sem}}$ 做非幂等迭代 $q_{\mathrm{sem}}^g$，无视端点封闭与支撑边（违背 `02` 子结构条件与 `CE-01/06`），代数失真深度达 $\Theta(g)$ |
| **`CE-T1-02`** | A | `delta-context.ts:146-147` 在离散 `ids.length > HANDED_MAX_IDS (200)` 时直接返回裸 `{ ids: [] }`，一并抹除 `session / config / effort / through` | 稀疏集溢出退化为整张状态清零，诱发无征兆会话断连与全量重灌雪崩 |
| **`CE-T1-03`** | A×C | `system-prompt.ts:49-50` 将 18 个异频段捆绑单一 `volatile` 哈希（且 `SIGN_IN_PROMPT` 2.1KB 双写）；`prompt-split.ts:126` 遇 `usage.compacted` 整份删收据，而内存 `PluginContextWatermarks` 与 `statelessClientHit` 在同 `sessionId` 原生压缩后未联动重锚 | 违反呈示环境句柄复用条件与三水位纪元原子联动律：同僚 `availability` 20B 跳变重发 20KB 静态记忆，原生压缩后却可能悬空发射 `unchanged="true"` |
| **`CE-T1-04`** | A | `context-rebuild.ts:69-146, 180-238` 硬限 `24KB / 40条`，工具调用仅留窗口末尾 `20` 条 `<=120` 字符单行且丢弃结果与前后文件哈希，也不进入 `summaryPrompt` | 出现位置（Occurrence）与资源锚点（Artifact）混同且缺失写遮蔽商归约，早期修改文件与不可逆 `outward` 动作被后续只读调用挤出视野 |
| **`CE-T1-05`** | B | `runtime/invariants.ts`（`I1–I9`）未覆盖跨跳 `origin` 不可提权、`level.ts` 权限格单调折算，以及 `roomLane + standing + ownThread + busyElsewhere` 复合等待图全局无环性；`joinAnswer` 采用 `1,000ms` 轮询 SQLite | 控制面缺少全局阻塞有向图 $G_{\mathrm{block}}$ 无环门禁与事件驱动唤醒 |
| **`CE-T1-06`** | B | `runtime/envelope.ts` 靠手工复制 `12KB` 扁平 `brief`（扇出 $K$ 倍复制）、每封重贴 `1.4KB` 静态规则、回执外层再套冗余 `JSON.stringify`、`FILES_SHOWN=8` 截断、`teammate-prompts.ts` 每轮重复序列化 `outstanding`，且多翼 `composeResume` 无写冲突检出 | 违背 `02 注 1.10` 禁止复制祖先制造虚假交叠、`03 §3.9` 批内环境索引 $E_J = J \times_B E$ 与 `20` 号规格 `G5` 2-胞腔汇合相干检验 |
| **`CE-T1-07`** | B×C | `room-sessions.ts:12, 275, 305` 仅放行 `claudeAgent` 且绑死 `spokeLast === true`；`room-context.ts:84-99` 与 `claude.ts` / `codex-warm.ts` / `acp/core.ts` 均以单一 `threadId` 建热槽，同引擎成员 A→B→A 交替发言增量命中率 **严格为 `0%`** 且互相杀进程、清空前端告警 | 纤维坍缩：将房间—成员纤维总空间 $(r, b, \mathrm{instanceId})$ 错误压扁到基空间 $r$ 单坐标（违背 `CE-03` 完整接口 $D_0$ 拉回） |
| **`CE-T1-08`** | C | `turn-context.ts:26` 在 `Engine A → B → A` 往返时因 `lastInstanceId !== instanceId` 假阳性强判 `fresh=true` 自毁 `A` 的热缓存；`claude-warm-summary.ts:42` 丢弃 `/compact` 生成的 `frame.result`；`codex-compact.ts` 压缩后置空 `usage.context`；`acp/core.ts:289` 每 8 轮盲重发提示词；`context-budget.ts:16` 屏蔽 ACP `"meter"` | 宿主—CLI 缺少统一能力剖面、三级启动契约分解与原生压缩松弛 2-胞腔对账协议 |
| **`CE-T1-09`** | C | `own-mcp-http.ts:19` 默认关闭（每会话派生 5–8 个 Node stdio 代理进程 / ~40 线程，含 `claude-keepwarm` 保活 fork）；非 Claude 引擎全量急切挂载 ~134 个工具 Schema（~78KB），Antigravity 5s 预加载易超时丢工具，`tool-count-limit` 内存学习表重启丢失引发首轮 400 重试；跨 CLI 切换退回扁平 `buildRecoveryText` | 跨进程碎片接力绕路 $W_{\mathrm{res}}$ 未沿常驻相对商 $\mathcal{D}[W_{\mathrm{res}}^{-1}]$ 内联缩并；缺少跨服务器因子化延迟工具目录与带 `erasure_boundary` 的 `G6` 迁移桥 |

---

## 二、统一形式与精简架构基座：双拉回、共同契约 $K_0$ 与防误删红线

### 2.1 双拉回分离与共同呈示契约 $K_0 = \mathbf{CtxIR}$ 接缝降阶

严格承接信息处理核权威 [`07-系统对象性与形式内容.md §4.6 / §4.9`](../../信息系统/插件/信息处理核/docs/形式定义/07-系统对象性与形式内容.md) 与 [`形式/03-结构注册与系统几何.md §3.9.8`](../../信息系统/插件/信息处理核/development/relative-update/形式/03-结构注册与系统几何.md)：

1. **材料侧拉回（语境对象位置 $P_{\mathrm{ctx}} = \widehat{A}_{\mathrm{ctx}} \times_{\widehat{D}_{\mathrm{ctx}}} \widehat{N}_{\mathrm{log}}$）**：
   - `messages.db`、`runtime.db` 与工作区文件 `(path, sha256)` 构成**唯一权威、只追加不可变的自然位置基底 $\widehat{N}_{\mathrm{log}}$**；
   - 一切压缩脊柱、纪元摘要、通讯边界切片、跨 CLI 胶囊与 UI 流形快照均为 $\widehat{N}_{\mathrm{log}}$ 上的**非权威只读派生呈示（`NonAuthoritative<Projection>`）**，强制携带 **`open_world: true`、`adopted: false`** 并按各分量真实范畴阶次诚实标注（离散锚点 `truncation_level: 0`、有向不可逆通讯边 `"directed_1"`、并行汇合与原生压缩对账保留显式 `2`-胞腔比较结构与未闭合障碍余核直和束 $\bigoplus_\gamma \mathcal{P}_\gamma$），绝不覆写原消息 ID 或伪造总体采用。
2. **系统侧拉回、高阶显式保层与共同呈示契约 $K_0$ 分解（消灭 $m \times n$ 接缝爆炸而不压扁范畴层级）**：
   - 在分层 $(\infty,1)$-出口路径函子 $\mathbf{Exit}(\mathcal{B})$ 与对称幺半对应—余跨度 $(\infty,2)$-双装备 $\mathbb{C}\mathrm{orr}_{(\infty,2)}(\mathcal{X})^\otimes$ 底座上，将 $m=3$ 类生产源（单聊长程历史、房间多成员场域、多智能体委派树）与 $n=4$ 类驱动族（Claude、Codex、Antigravity、通用 ACP 族）之间的 $m \cdot n$ 处分裂/重锚/恢复手写胶水，统一经唯一规范中间呈示 **`omb.ctx-ir/1`（$\mathbf{CtxIR}$，即共同契约对象 $K_0$）** 因子分解为 $f_{ij} \simeq \mathsf{Compile}_{C_j} \circ \mathsf{Observe}_{P_i}$，使跨层维护接缝负担严格收敛至 $K_{\mathrm{seam}} \le m + n + h$；
   - 三层单调语境截面 $\Sigma_0 < \Sigma_1 < \Sigma_2$（下文账本序亦记作 $\Sigma_0 \prec \Sigma_1 \prec \Sigma_2$）、扇出通讯链 `2`-胞腔 $\square_{\mathrm{fan}}$（及一般通讯链 `2`-胞腔交换律）、房间成员投影函子 $\Pi_{r,b}$、异构 CLI 衔接余跨度、有色多项式分类签名挂载（对齐 `cwb.taxonomy-mount/1`，段 `"taxonomy.polynomial_signature"`，左 Kan 保守扩充 $\vartheta_! \dashv \vartheta^*$）及开放余端口 `PortKindTag(pub u16)` 在运行期保持**一等显式分层拓扑与动态可自省挂载**；双层类型论宇宙嵌入 $c : \mathcal{U}_{\mathrm{obj}} \hookrightarrow \mathcal{U}_{\mathrm{exo}}$ 仅隔离外层未截断规范锚点与内层构造性可计算对象，绝不对异类运行期范畴角色施加一刀切静态消层压平。
3. **全局记号隔离（对齐 `symbol-ledger.json`）**：
   - 操作语言专记为 $\widehat{K}_{\mathrm{srv}}$；分键水位与局部索引记作 $I_{\mathrm{state}}, I_{\mathrm{ctx}}$；覆盖拓扑一律带显式下标（$J_{\mathrm{supp}}^{\mathrm{ctx}}, J_{\mathrm{comm}}$）；环境记作 $\mathcal{H}_{\mathrm{pres}}, \mathcal{H}_{\mathrm{eng}}$；严禁裸写 $K, J, \mathcal{H}$，严禁占用 $\operatorname{Tot}$、$\mathfrak{F}$ 或 $\mathcal{P}$。

```mermaid
flowchart TB
  subgraph Auth["唯一权威自然位置基底 N_log (02 + 07 §4.6 · 只追加不可变)"]
    MDB["messages.db / activePath<br/>消息 ID · 分支树 · 原始工具项"]
    RDB["runtime.db<br/>assignments(v1) + context_gluings + room_member_leases"]
    CAS["工作区文件 stat+sha256 · probe-site · DuckDB"]
  end

  subgraph K0["共同呈示契约 K_0 : 规范语境中间层 CtxIR (open_world=true, truncation_level=0, adopted=false)"]
    STRATA["三层单调截面: Sigma_0 冻结核 < Sigma_1 有类型叶子水位预层 < Sigma_2 瞬态差集"]
    COMP["双态射压缩: G2 幂等局部化 L_struct (写遮蔽商 q_shadow + ArtifactAnchorLedger)<br/>+ 单代封存纪元树 EpochTree (双轨脊柱 I_inv + 必填 G3 collapse_kernel)"]
    COMM["范畴 B 通讯态射: 复合纤维键 D_0=(instance,thread,bot,audience)<br/>+ 批内环境索引 E_J = J x_B E + G5 2-胞腔扇入汇合核验"]
    WM["统一原子水位与句柄账本 WatermarkLedger<br/>Eval_ref(h_B, e_t) + 区间重建商 |Q|=|A|+|B|-|I| + actedOn 两阶段提交"]
  end

  subgraph CatC["范畴 C : 异构服务商 CLI 载体投影与常驻相对商网关"]
    SPLIT["三级启动契约: Key_proc < Key_sess < Key_turn (消除冷重启与 A->B->A 假阳性自毁)"]
    HTTP["常驻相对商 D[W_res^-1] : routes/own-mcp-http.ts 进程内联门控 + UniversalToolBridge"]
    BRIDGE["G4 编译⊣观测伴随 + G6 跨 CLI 便携胶囊 PCC/v1 (守恒字典 + erasure_boundary) + 原生压缩松弛对账"]
  end

  subgraph ReadOnly["非侵入只读可观测与评测面 (零第二状态源)"]
    WIRE["最小正交宿主桥: <=512B 可选句柄 + 180ms 单调 rev t1.delta + T2 TranscriptQuotientHints"]
    BENCH["现成工具链直连: optimization_spec.py (benchmark.json) + dev-run-monitor (agent-monitor-snapshot/1)"]
  end

  MDB & RDB & CAS --> K0
  K0 --> SPLIT & HTTP & BRIDGE
  K0 -.->|"只读投影 OBSERVE"| WIRE & BENCH
```

### 2.2 精简重构必须死守的八条保持性构造分离红线（`P' ∈ Adm_b(P)`）

依《20-框架优化原理与构造方法》「保持性先于成本排序」及信息核 `CE-01`～`CE-14` 审查纪律，任何精简减法严禁跨越以下边界：
1. **`CE-01`（0-截断禁冒充原史）**：摘要与脊柱恒标 `lossy_truncation: true, adopted: false`，绝不替代唯一原文引用选择器 $\operatorname{resolve}(r, \sigma)$；
2. **`CE-03 / CE-05`（完整接口 $D_0$ 拉回）**：房间会话、进程共享与水位必须按完整复合键 $D_0 = (\mathrm{instanceId}, \mathrm{threadId}, \mathrm{botId}, \mathrm{boxAudienceKey})$ 隔离，严禁跨 `botId` 或跨沙箱受众混用凭据、环境变量或会话状态；
3. **`CE-06`（非平凡冲突显式暴露）**：并行回执或分支出现写面交叠与结论互斥时，必须保留 `DescentStatus = "OverlapConflict"`，严禁由摘要模型润色抹平；
4. **`CE-07`（保见证跨度复合 `chosen_span_comp`）**：多跳委派链与回执围栏必须完整保留逐跳 `[From <who> · <authority>]` 溯源见证，禁止按字面去重抹除独立核验身份；
5. **`CE-08`（非局部算子 `is_local = false` 禁下推）**：全窗口预算不等式 $U_{\mathrm{total}} \le \tau W_{\mathrm{model}}$、跨服务总工具数硬上限（如 128 上限）与房间全局子集路由均属非局部算子，严禁拆散下推为各局部盲截；
6. **`CE-09`（$\coprod$ 局部读出与 $\prod$ 整体汇合分立）**：扇出子任务单条到达（$\coprod$）与全批次汇合（$\prod$ `slicePiBounded`）严格区分，且 `0` 子任务空支撑必须标 `vacuous_empty_support`；
7. **`CE-13`（旁路维护槽位 $H_0$ 隔离）**：后台温摘要与压缩中间态独立驻留旁路槽位，失败或中断绝不污染主消息流；
8. **`CE-14`（未知与障碍禁当零）**：未上报的缓存细分 Token、超时未回执、截断工具输出与失配游标一律保持显式 `unknown / RecordGap / unbound_environment`，严禁填 `0` 或空串。

---

## 三、跨条线六处细微张力的统一收敛裁决（Architecture Arbitrations）

为消除 10 份独立草案在命名、落盘位置与边界策略上的分叉，本总方案作出如下 **6 项明确收敛裁决**：

| 议题 | 各独立草案分歧点 | 统一收敛裁决（定版规范） |
| :--- | :--- | :--- |
| **裁决 1：持久化存储拓扑** | Koda 提及可选独立 `context-spine.db`；合契/Otto/枢接/观象主张不引入脱离现有双库的第三套状态库 | **零新增第三数据库文件**：① 单会话压缩结构作为加性可选字段 `WireMessage.compaction.topology`（`CompactionTopologyV1`）随 `messages.db` 同库落盘，天然与分支 `rewind` 原子对齐；② 跨线程粘合与房间成员租约作为两张幂等 WAL 旁路表（`context_gluings`、`room_member_leases`）置于现有 `runtime.db`（随 `RuntimeStore.prune` 级联清理，不改 `assignmentSchema` v1）；③ 驱动游标信封扩展于 `TaskRecord.resumeCursors`（`ProviderCursorEnvelopeV1`，严禁入 `DEFERRABLE_FIELDS`，严守 **先写事实表、后写指针**）。 |
| **裁决 2：`HandedState` 200 上限溢出机制** | 巧匠提出连续区间集（Interval Set）；合契/验契提出保留现有结构并加 `overflowed: true` | **区间压缩与溢出安全保护合一**：在 `HandedState` 中引入有序不交区间列表 `ranges?: [string, string][]` 将连续送达消息压为 $O(1)$ 区间对，仅乱序补洞占用稀疏 `ids[]`；万一稀疏空洞仍超 `HANDED_MAX_IDS`，**保留全部 `session / config / effort / epoch` 元数据并置 `overflowed: true`** 触发受控重锚，彻底废除返回裸 `{ ids: [] }` 的灾难性清零。 |
| **裁决 3：提示词分层模型** | 精简/Otto 提三层（`L0/L1/L2`）；枢接/巧匠提四层（`S0..S3`）；观象提五层线性序（`Φ0..Φ4`） | **账本三层 × 渲染五段**：状态机与水位账本固定为最简三层 $\Sigma_0$（进程与前缀冻结核）$\prec \Sigma_1$（有类型叶子 SHA-256 水位预层，含 `frame` 与 `working_set` 两类半衰期标签）$\prec \Sigma_2$（瞬态回合差集）；向支持前缀缓存的模型线性序列化时，严格按 `Φ0(Σ0) → Φ1(Σ1.frame) → Φ2(已封存纪元节点) → Φ3(活跃不变量脊柱钉轨) → Φ4(Σ1.working_set 变更补丁 + Σ2 尾窗与当轮消息)` 保序发射，使两次压缩间前四段字节级稳定。 |
| **裁决 4：五态枚举职责正交化** | `18` 号规格语境粘合五态 vs 合契针对原生游标可信度的五态存在同名风险 | **双字段正交命名**：① 语境覆盖、装配与扇入粘合统一使用标准 `ContextDescentStatus`（`OverlapConflict > UnresolvedCoherence > SupportCoverageGap > PartialCoverage > Glued`）；② 驱动游标与读数认识论可信度独立命名为 `CursorTrustLevel`（`verified_exact | verified_reanchored | degraded_excerpt | uncertain_native | broken_stale`）。 |
| **裁决 5：遥测探针与基准监控工具边界** | 巧匠设计 `t1-probes.ts` + `T1-Bench` 16 用例；精简要求零重造直连 `optimization_spec.py` + `dev-run-monitor` | **采集在宿主、评估与受控中止复用现成工具链**：宿主侧仅落地巧匠设计的零明文脱敏环形采集点（`server/perf/t1-probes.ts`，生产默认 `ring` `< 1ms/turn`）；评测规格与矩阵生成 **100% 采用 `信息处理核/scripts/experiments/optimization_spec.py`（`engineering-optimization/1` `benchmark.json` 承载 S1–S4 用例与四栏参照）**，实跑受控监控通过 `OMB_MONITOR_RUN_DIR` 旁路导出 `agent-monitor-snapshot/1` **零改动直连 `~/.local/bin/dev-run-monitor`**，绝不写第二套评测框架。 |
| **裁决 6：房间自然发言路由协议边界** | 精简/Otto/铸器建议稀疏子集路由 $S \subseteq \mathrm{Members}$；观象/枢接提示 Cloud Pro 固定五键契约 | **双模式兼容**：走远端 Cloud Pro 决策中继时，100% 保持 `ROOM_ROUTING_STATE_KEYS` 五键与单返回值契约零改动（仅在 `recent_messages` 行文本内注入 `<=240` 字符的活跃车道/未结截面归属提示，且保护 `new_message` 与 `replyTo` 不被挤出窗口）；走本地/自托管路由模型时，启用有界稀疏子集输出 `responders: BotId[]`（$1 \le |S| \le 3$，仅显式全员指令才触发 `__everyone__`）。 |

---

## 四、三大范畴统一技术规格详解（A × B × C 贯通设计）

### 4.1 范畴 A：有类型叶子水位代数、句柄复用 $\operatorname{Eval}_{\mathrm{ref}}$ 与双态射非退化压缩

1. **$\Sigma_0 \prec \Sigma_1 \prec \Sigma_2$ 分项水位与环境句柄复用（根除 `CE-T1-03`）**：
   - **$\Sigma_0$ 纯化与去重**：将 `SIGN_IN_PROMPT`（~2.1 KB）合并为单次 `surface-sign-in` 区段；将误置于 `VOLATILE_SECTIONS` 的准静态区段（`teammate-HowTo`、`skill-catalog`、`custom-mcp`、`about`、`team-memory`）及 `envelope.ts` 每封重复的 `1.4 KB` 静态权限规则迁入 $\Sigma_0$；
   - **$\Sigma_1$ 有类型叶子 DAG $K(m_k)$**：`roster`、`memory`、`files`、`skill-instructions`、`assignment`、`triggers`、`waits` 与全部 `pluginContexts`（`omb.data`、`omb.probe` 等，扩充可选 `renderDelta` 细粒度字段差集）逐项计算规范 SHA-256，并记录每个完整基座块的 `fullAnchorMsgId`；
   - **剥离高频跨纤维污染**：`date` 在 $\Sigma_1$ 固定为日粒度 `YYYY-MM-DD`；实时跳变的跨同僚 `availability` 从每轮系统提示词剥离（按需由 `list_bots` 拉取），房间 `turn.mentionTurn` 不再连坐清空未变叶子；
   - **统一会话纪元元组 $\mathcal{E} = (\mathrm{sessionScopeKey}, \mathrm{sessionId}, \mathrm{compactionEpoch}, \mathrm{procContractSha})$ 与两阶段提交**：仅在观测到真实远端行动事件（`actedOn(event) === true`）后原子前移水位；当 `fullAnchorMsgId` 被压缩裁剪出窗或发生原生原地压缩时，仅对受影响键置 `needsReAnchor = true`（保留未受影响的 $\Sigma_0$ 稳定前缀收据！）。
2. **双态射压缩内核：$L_{\mathrm{struct}}$（`G2` 幂等无损局部化）+ $q_{\mathrm{sem}}$（单代封存纪元折叠树）**：
   - **第一阶段 $L_{\mathrm{struct}}$（零 LLM、亚毫秒级、严格幂等 $L_{\mathrm{struct}}^2 = L_{\mathrm{struct}}$）**：
     - 扫描带 `tool.itemId` 的工具活动生成结构化 **`TraceAtom`**（复用现有安全分类器标定 `observe | mutate | outward | control`）；
     - 执行**写遮蔽商归约 $q_{\mathrm{shadow}}$（规则 `Q1–Q4`）**：同一资源早于最新成功 `mutate` 的历史 `observe` 折叠为计数；每个修改资源保留最新 `mutate` 及 `shaAfter`；保留未消解 `failed`；**全部不可逆外部动作 `outward` 永久保活于 `OutwardLedger`**（绝不被 `20` 行上限挤出，`CE-T1-04`）；
     - 生成确定性 **`ArtifactAnchorLedger`**，通过惰性 `stat` 快门（`mtimeMs + size` 命中免哈希）实时标注工作区文件相对于会话记忆的 `Glued | SupportCoverageGap | OverlapConflict` 状态。
   - **第二阶段 $q_{\mathrm{sem}}$（仅当 $L_{\mathrm{struct}}$ 后仍达窗口阈值时触发，代数深度受控、根治 `CE-T1-01`）**：
     - **支撑闭合切分 `causalFoldPoint`**：计算 $U_{\mathrm{kept}} = \operatorname{Cl}_{\mathrm{supp}}(W_{\mathrm{recent}} \cup \partial_{\mathrm{live}})$，确保在途委派、未答审批卡、未闭环报错修复与跨窗引用基座不被拦腰斩断；
     - **禁止重摘要既有摘要**：输入严格限定为上次 `foldedThroughId` 之后的新增原始消息切片（清除双重 `JSON.stringify` 转义），产出一个冻结不可变的 **`SealedEpochCell`**（当同层冻结节点数 $> 4$ 时，仅按 $b=4$ 分支因子做 $O(\log_4 N)$ 层间树归并，原下层节点保留供按需 `G1` 回展），并同步更新**双轨不变量脊柱 $\mathcal{I}_{\mathrm{inv}}$**（宿主实测事实 `verified: true` $\oplus$ 模型提炼约束候选 `adopted: false`，含 `G1 fission_locus` 替代链标记已取消/已更正旧目标，以及 `G3` 必填 `collapse_kernel`）。
3. **全前缀统一预算与区间重建商校验**：
   - 恢复接纳 ACP `"meter"` 读数，建立全前缀预算方程 $U_{\Sigma_0} + U_{\mathrm{tools}} + U_{\Sigma_1} + U_{\mathrm{history}} + R_{\mathrm{out}} \le \tau W_{\mathrm{model}}$，将重建配额从固定 `24KB` 升级为剩余窗口自适应比例钳制（`24KB–96KB`），在折叠树上选取「脊柱钉轨常驻 + 右侧原文尾窗 + 左侧折叠反链」；发射前执行 $O(1)$ 区间重建商校验 $|Q|=|A|+|B|-|I|$（单射防重放、满射防漏读）。

---

### 4.2 范畴 B：复合纤维键房间复用、批内环境索引 $E_J = J \times_B E$ 与 `G5` 2-胞腔合流

1. **解除房间同引擎互踢与全引擎差集泛化（根治 `CE-T1-07`）**：
   - 将 `room-sessions.ts`、`room-context.ts`、`claude.ts`、`codex-warm.ts`、`acp/core.ts`、`session-idle.ts`、`cache-keepwarm.ts` 的会话与水位主键统一提升为复合接口键 **`D_0 = (instanceId, threadId, botId, boxAudienceKey)`**；
   - **删除 `spokeLast` 销毁门禁与 `RoomContextTracker.dispatched` 同引擎驱逐逻辑**，将成员会话游标与行哈希映射持久化入 `runtime.db` 的 `room_member_leases`：
     - **ACP / Antigravity 原生 CLI**：解锁 `AcpHost` 单进程多会话（`shareProcess`），同房多成员共享同一常驻进程内的独立 `sessionId`，**0 进程重启**；
     - **Codex CLI**：解锁单 `codex app-server` 连接承载多 `(threadId, botId) -> nativeThreadId` 映射，按回合切换 `threadId` 参数，**0 进程重启**；
     - **Claude Code CLI**：按房间有界热池 $K_{\mathrm{hot}} = 2\text{–}3$ + 全局内存配额做 LRU 驻留；热槽让渡仅标 `lease_state = "engine_evicted"` 释放子进程而**完整保留磁盘 `sessionId` 与行哈希水位**，下轮经 `--resume <sessionId>` 直接投递增量差集并命中服务端 Prompt Cache；
   - 将房间增量差集推广至全体满足 `strictResume` 且具备可靠行动观测证据 $\mathsf{O}_d$ 的引擎；逼近 `NEAR_COMPACTION = 0.8` 时切换为「`RoomSharedSpine` + 成员局部差集」而非退回无状态全窗重灌；在房间分发路径补齐按 `(threadId, botId, pluginId)` 隔离的 `pluginContexts` 接线。
2. **受限释放跨度 `context_gluings`、批内环境索引与 `G5` 2-胞腔扇入核验（根治 `CE-T1-05 / 06`）**：
   - **控制面安全强化（`I1–I18`）**：在 `runtime/invariants.ts` 补齐跨跳 `origin` 非升级律、权限格单调收缩律、`personOnly` 问题禁止机器代答硬校验，以及覆盖 `await ∪ busy ∪ lane_join` 的全局阻塞有向图 $G_{\mathrm{block}}$ 无环检测；用内存 `settlementWaiters` 事件直唤醒替代 `joinAnswer` 的 `1,000ms` 轮询；
   - **批内环境索引 $E_J = J \times_B E$ 与跨跳水位幂等**：$1 \to K$ 扇出派工的公共背景与只读附件采用内容寻址单份落盘（APFS `clonefile` / 只读硬链引用），消除 $K$ 倍物理复制；跨跳通过 `context_gluings` 传递受发起方 `readableFrom` 约束的只读边界截面句柄（含 `omb.probe` / `omb.data` 水位与硬约束锚点，强制标注 `AUTHORITY.info`），在 `standing` 常驻线程上多次往返自动命中 SHA-256 水位折叠；父会话 `outstanding` 按 `sharedRequest` 归组并纳入水位差集；`composeReport` 以脱敏唯一随机围栏替代外层冗余 `JSON.stringify`（保留完整 `[From ...]` 见证链，省 15%–25% 汇报 Token）；
   - **`G5` 2-胞腔扇入汇合机检（`CheckFanIn`）**：在 `composeResume` 唤醒父节点前，对并行翼集合 $(T_1 \dots T_k)$ 的 `TurnEvidence` / `TraceDelta` 执行确定性交叠核验（调用 `slicePiBounded` 三态守卫），自动在唤醒头置顶注入 `strict_commuting | invertible_mate | lax_cofiber_gap | obstruction_open(OverlapConflict)` 结构化摘要（并发写同一文件或产物缺失 100% 显式拦截告警）。

---

### 4.3 范畴 C：三级启动契约、常驻相对商 HTTP MCP 网关、`UniversalToolBridge` 与跨 CLI 胶囊

1. **8 轴 Fail-Closed 驱动能力剖面与三级启动契约分解（根治 `CE-T1-08`）**：
   - 所有 CLI 驱动导出统一只读声明式 `DriverCapabilityProfile`（缺失位默认保守 Fail-Closed，随实测 CLI 版本探针自动降级未知 flag）；
   - 将启动契约拆分为规范化键序无关哈希三元组 $\mathsf{Key}_{\mathrm{proc}} \prec \mathsf{Key}_{\mathrm{sess}} \prec \mathsf{Key}_{\mathrm{turn}}$：切 `effort`、切审批档位、花名册/插件水位变化下沉至 $\mathsf{Key}_{\mathrm{turn}}$（零杀进程、零断前缀缓存）；Antigravity 模型表按二进制 `stamp` 缓存落盘，解耦 `AGY_ACP_DEFAULT_MODEL` 冷重启；
   - **修复 `turn-context.ts:26` 往返假阳性**：当会话经历 `Engine A → Engine B → Engine A` 切回时，只要 `ProviderCursorEnvelopeV1` 核验 `A` 的 `spawnContractSha256` 未变，即保留 `A` 的原生热会话并仅通过 `unseenMessages` 补投 `B` 轮期间的增量消息与锚点差集，不再自毁 `A` 的长上下文缓存！
2. **常驻相对商 $\mathcal{D}[W_{\mathrm{res}}^{-1}]$ 内联 HTTP MCP 网关与因子化延迟工具目录（根治 `CE-T1-09` 前半）**：
   - **消灭每会话 5–8 个 Node 代理子进程**：在宿主 `routes/own-mcp-http.ts` 进程内直接绑定轮次能力 Bearer Token 执行 `toolScope` 白名单、`resultBudget` 截断及 `L_MCP_HOST` 函子插件路由（严守 `PATCHSET_LEDGER.md` §3.1 不可违背的五段管线顺序：权限过滤先于预算，未删减权威 Schema 留存 `serverToolValidator`）；打通 `botBox` `/api/internal/mcp/*` 50ms 握手自检（不通自动无感回退 stdio），对 Claude（含 `keepwarm` 保活 fork）、Codex、Antigravity 原生 CLI 与支持 HTTP 的 ACP 引擎默认开启；
   - **跨引擎统一 `UniversalToolBridge` 与预算持久化**：将 `tool-count-limit.ts` 学习上限落盘持久化（消除重启首轮必撞 400 重试）；对非原生 ToolSearch 且受预算约束的引擎默认开启两级目录——**Tier 0 核心常驻直连**（控制面保护工具 + **全部 `isOutboundTool` 原名直列，严守 `calledByItsOwnName` 安全红线** + 当前活跃 `pluginContexts` 焦点工具）+ **Tier 1/2 跨服务器 `find_tool / use_tool` 延迟展开**（冷启 Schema 从 ~134 工具 / ~78KB 压降至 ~22 工具 / <20KB，工具顺序按缓存稳定键固定，并用 SHA-256 组合键替代全量 `JSON.stringify(tools)`）。
3. **跨 CLI `G6` 便携语境胶囊（`PCC/v1`）、原生压缩松弛 2-胞腔对账与协议防重放（根治 `CE-T1-09` 后半）**：
   - **协议进度标尺防重复外部副作用（`T1-C2`）**：强制追踪 `Idle → SessionOpenSent → SessionOpened → PromptDispatched → FirstEventObserved → Completed`；凡进入 `PromptDispatched` 后的中断/超时一律判 `after-accept | unknown`，严禁静默重放重复触发外部写操作；
   - **跨 CLI 迁移桥**：引擎切换或崩溃恢复统一由 $\mathbf{CtxIR}$ 派生 `PCC/v1` 按目标 `DriverCapabilityProfile` 原生通道编译（如 Antigravity 严守首块命令保护、无完成帧 ACP 走 `session/new` 一次性灌入绕过 `loadUntilReplayQuiet` 盲等），生成带 `invariant_dictionary` 与显式 `erasure_boundary` 的 `MigrationReceipt`；
   - **原生压缩单写者 CAS 与松弛对账（`lax_cofiber_gap`）**：宿主压缩与原生压缩共用单写者 CAS 租约；`claude-warm-summary.ts` 提取并落盘 `/compact` 返回的 `frame.result` 摘要阴影；`codex-compact.ts` 回读压缩后 `tokenUsage` 水位；ACP 启用输入上下文骤降（`>25%`）检测替代每 8 轮盲刷；辅以 `EgressLivenessMonitor` 区分本地长工具执行与出站代理半开死锁。

---

### 4.4 宿主协议桥、`t1.delta` 流式聚帧与 T1↔T2 商空间非侵入契约

1. **三层正交分离与向后兼容扩展（`packages/phone-protocol`）**：
   - 100% 保留 `WireMessage`、`WireTask`、`WireGroup` 存量必填字段及 `TaskWireProjectionIsExact` / `GroupWireProjectionIsExact` 编译期断言零破坏；
   - 内联可选句柄严格限制在 `<= 512 B`（`WireMessage.compaction.topology`、`WireTask.contextLedger`、`WireTask.cliSession`、`WireGroup.memberContext.sessionState` 显影 `displaced_by_peer` 消除告警闪退假象、`WireGroup.activeSquares` 支撑无框 `RoomLaneStrip`）；默认平静模式仅呈现自然语言提示，绝不向普通聊天流暴露底层协议词。
2. **`180ms` `t1.delta` 流式聚帧与 `omb-runtime` 单源流形复用**：
   - `ServerFrame` 仅新增单条 `kind: "t1.delta"`（按 `180ms` 节流合并、终态立即冲刷、客户端按单调 `rev` 防慢 HTTP 乱序倒灌）；
   - 新增只读端点 `GET /api/t1/manifold` 将当前会话/房间的语境原子、纪元树、通讯 2-胞腔方块与 CLI 截面图卡同构映射为兼容 `ProbeSiteSnapshot` 的虚拟站点 `omb-runtime`，**零新造渲染内核**直接驱动 `shared/probe-manifold/`（抽屉关闭态 0 请求 / 0 CPU，打开态以 `alpha = 0.38` 热启动平滑形变）。
3. **面向 `@拓维` T2 前端商空间窗口化的纯声明式契约（`TranscriptQuotientHints`）**：
   - T1 **绝不从 `WireMessagePage.messages` 数组中删改已被服务端折叠的历史消息**；仅导出纯客户端 $O(N)$ 派生函数 `deriveTranscriptQuotientHints(messages)`（提供不动点锚点集 `pinnedAnchorIds` + 等价类区间边界 `equivalenceSpans`），保障 T2 局部逆像展开 $q^{-1}([m])$、全文搜索回跳、引用定位、向上分页及中文输入法组合态（A19.2）100% 零回归。

---

## 五、单源低延迟内核、Lean 4 过门与现成基准/监控工具链闭环

### 5.1 单源零依赖纯内核架构（复刻 `shared/probe-manifold/` 范式，零临时图胶水）

- **回归 `2LTT` 本义的收窄启动期消层**：双层类型论宇宙嵌入 $c : \mathcal{U}_{\mathrm{obj}} \hookrightarrow \mathcal{U}_{\mathrm{exo}}$ 仅隔离外层未截断规范锚点与内层构造性可计算对象。`concept_workbench::math_compiler`（`EliminationRewriter::from_exact_registry`，`binding_mode == "exact_equation_proof"`）中的 `F3` 启动期消层**严格限定为**恒等/复合冗余基变换绕路重写消除（`id_base_change_elim`、`base_change_comp_fuse`）及恒零死支路剪枝（$j_U^* i_{Z,*}=0$、$\delta^{p+1}\delta^p=0$），而叶级曲率消去 $\kappa_{\mathrm{cat}}^{\mathrm{leaf}} \equiv 0$（`kappa_cat_erasure_scope = "leaf_kernel_schedule"`）严格限定于底层密集算术、CSR 与力场数值步进叶节点核，不在对话热路径做动态图重写，更绝不压扁 $\Sigma_0 < \Sigma_1 < \Sigma_2$ 三层语境截面、插件三向函子或通讯链 `2`-胞腔层级；
- **原生 `Rust + Julia + Lean 4` 计算主干与宿主侧薄投影适配桥（`[NORM-2026-12-25-BACKLOG: OMB-PLUGINS-ADAPTER]`）**：重型结构扫描、图谱/语境纤维化计算、组合编译发码（规范发码唯一锁定双靶 `supported_targets = ["rust", "julia"]`，不在 Python 或 TypeScript 侧发射或维护平行图谱/代数求解器）与形式核验主干统一锁定概念架构工作台原生工具链；`openmausbot-src/shared/context-geometry/`（连同 `ui-suite/`、宿主界面补丁及 `omb_plugins/`、`scripts/` Python 层）严格定位为**宿主侧薄投影与 MCP / CLI 协议适配器**——仅承载轻量信封/水位/区间元数据编解码与面向工作台原生 Rust 守护服务/内核（承载 `reindexSlice / slicePullback / slicePiBounded / chosenSpanComp / intervalRebuildQuotient / traceShadowQuotient / checkFanInSquare` 权威运算）的 IPC / HTTP / N-API 薄调用桥接，并通过 `context-geometry-golden-vectors.json` 锁死宿主薄适配投影契约与 Rust 权威服务输出逐字节一致，严禁向 Python/TS 适配壳新增重型图/代数求解内核。

### 5.2 四道刚性准入与收验门禁（L-Gate × P-Gate × E-Gate × 台账门禁）

1. **L-Gate（Lean 4 编译过门，提请 `@矩尺` + `@Otto` 核验，无 `sorryAx`、无未声明公理）**：
   - **`L-Gate-1`（写遮蔽商归约与非交换因果律）**：证明 $q_{\mathrm{shadow}}$（`Q1–Q4`）保持每资源终态 `mutate`、未消解 `failed` 与全部 `outward` 锚点，且严格区分 `mutate ∘ observe ≠ observe ∘ mutate`；
   - **`L-Gate-2`（五态下降半格与 2-胞腔写冲突零假阴性）**：证明 `ContextDescentStatus` 半格交换/结合/幂等律，且并行翼非空写集交叠 $W_i \cap W_j \neq \emptyset$ 必导出 `OverlapConflict`；
   - **`L-Gate-3`（区间重建商双射判据与单代纪元核守恒）**：证明 $|Q|=|A|+|B|-|I|$ 下 $\kappa$ 单/满射充要条件，及结构化压缩不改变活跃硬约束偏序、不使 `cancelled/superseded` 需求复活；
   - **`L-Gate-4`（联合水位与环境句柄状态机零静默丢消息）**：证明在 `accept / replace / compact / abort / evict` 五类事件交错下，未被 `actedOn` 确认的消息与失效基座锚点绝不被标为已送达；
   - **`L-Gate-5`（单调工具目录投影终止性与外发显名安全律）**：证明有限预算求解有限步终止、保持预算单调性，且 100% 保留 `isOutboundTool` 原名直列与 `required` 参数键。
2. **P-Gate（机械不变量与属性测试门禁，由 `@验契` + `@合契` 执掌）**：
   - 运行时 `checkCompositeInvariants`（`I1–I18`）+ `verifyAssemblyReceipt`；
   - 固定种子属性测试覆盖 `L1–L5` 与 `T1-A1..C6`（含截断后二次逃逸防 `[From` / `</plugin-context>` 闭合注入 `T1-A6`），以及 `CE-T1-01..09` 九条黄金回归负例集。
3. **E-Gate（实跑基准与受控监控门禁，由 `@精简` + `@巧匠` + `@验成` 执掌，零重复造轮子）**：
   - 落盘 `verification/t1-context-comm-cli-01/benchmark.json`（`engineering-optimization/1`），由 `信息处理核/scripts/experiments/optimization_spec.py check / matrix` 驱动 `T1-Bench` S1–S4（Tier-1 Mock 确定性层 / Tier-2 脱敏轨迹回放层 / Tier-3 真实 Claude·Codex·Antigravity·OpenCode 金丝雀实跑层），严格分列「同期对照 / 同身份合格历史最小值（首跑标 `unknown`） / 附出处估计参照 / 工程目标」四栏；
   - 实跑全程通过 `OMB_MONITOR_RUN_DIR` 导出 `control/launch.json`、`control/task-submitted.json` 与 `control/host-snapshot.json`（`agent-monitor-snapshot/1`），挂载 `~/.local/bin/dev-run-monitor --watch --enforce` 执行预热单列 `warmup_seconds`、区间并集 `duration_union_seconds`、`unknown` vs `0` 有效性守卫、三维度同维一票 `stop_groups` 及归属核验安全 `SIGTERM`。

---

## 六、分波次无冲突实施路线与补丁台账排期（对接 `@拓维`）

严格遵循 `PATCHSET_LEDGER.md` Čech 写面隔离规范：**在当前 Wave 2 Step 2C 全量封板并重扫 `omb-host-src-manifest.json` 锁定新基线 SHA-256 之前，不解锁 `openmausbot-src/` 业务写面**；封板后按以下四步可独立回退的波次推进（全程由细粒度 Feature Flag 门控，保留在隔离版本 `openmausbot-plugins` 内验证）：

| 波次 / 补丁号 | 主题与核心写面 | 前置准入条件 | 主责与协同编组 | 核心验收判据 |
| :--- | :--- | :--- | :--- | :--- |
| **Phase 0**<br>（前置基线与过门） | 1. 建立 `verification/t1-context-comm-cli-01/benchmark.json` + `OMB_MONITOR_RUN_DIR` 快照导出器 + `server/perf/t1-probes.ts` 只读探针，实测冻结 `v0.1.181` 同期对照基线；<br>2. 完成 `L-Gate-1..5` Lean 4 编译过门与 `context-geometry-golden-vectors.json` 冻结 | Wave 2 Step 2C 封板完成 | 精简 + 巧匠（基准/监控）<br>矩尺 + Otto + 验契（Lean 过门与黄金向量） | `optimization_spec.py check` 通过；探针开销 `<1ms/turn`；5 项 Lean 定理 `0 sorryAx` 过门 |
| **`PATCH-006`**<br>（Phase 1 · 高杠杆纯减法与速赢止血） | 1. 落盘宿主侧薄协议投影适配层 `shared/context-geometry/`（对齐 `[NORM-2026-12-25-BACKLOG: OMB-PLUGINS-ADAPTER]`，重型纤维化与下降核验桥接至工作台原生 Rust 守护服务）；<br>2. `system-prompt.ts` + `prompt-split.ts`：$\Sigma_0/\Sigma_1/\Sigma_2$ 有类型叶子分项水位、去重 `SIGN_IN_PROMPT`、剥离 `availability`、`unbound_environment` 条件重锚、修复 `turn-context.ts:26` `A→B→A` 假阳性自毁；<br>3. 解除房间 `spokeLast` 互踢，切复合键 `D_0`（解锁 ACP `shareProcess`、Codex 单连接多线程、Claude $K_{\mathrm{hot}}$-LRU）；<br>4. `routes/own-mcp-http.ts` 内联 `toolScope` 门控（含 `botBox` 自检）、默认开启 HTTP MCP、`UniversalToolBridge` 与 `tool-count-limit` 持久化 | Phase 0 基线冻结 + `L-Gate-1/4/5` 过门 | Koda + 枢接 + 铸器 + 精简（实现）<br>合契 + 验契（门禁） | 房间双同引擎交替重启 `= 0`、增量命中率 `>= 90%`；HTTP 模式自有 MCP 代理子进程 `= 0`；冷启 Schema `<= 20KB`、400 重试 `= 0`；既有 Vitest 全绿 |
| **`PATCH-007`**<br>（Phase 2 · 非退化纪元压缩与通讯 2-胞腔） | 1. 范畴 A 双态射压缩（$L_{\mathrm{struct}}$ `TraceAtom`/`ArtifactAnchorLedger` + 单代封存纪元折叠树 `CompactionTopologyV1` + 区间重建商 $|Q|=|A|+|B|-|I|$ + 全前缀自适应预算 + `HandedState` 区间集与防清零）；<br>2. 范畴 B `runtime.db` 旁路表 `context_gluings` + `room_member_leases`、批内环境索引 $E_J=J\times_B E$、去外层 `JSON.stringify` 围栏回执、`CheckFanIn` 2-胞腔冲突核验与 `I1–I18` 不变量检查器 | `L-Gate-2/3` 过门 + `PATCH-006` 收验通过 | 枢接 + Koda + 铸器（实现）<br>验契 + 合契 + 巧匠（收验） | 3 代压缩预埋 10 项硬约束/路径锚点召回 `10/10`；并发写冲突检出率 `100%`；崩溃/磁盘满故障注入回滚字节 SHA-256 100% 一致 |
| **`PATCH-008`**<br>（Phase 3 · 跨 CLI 胶囊桥、宿主流同步与 T2 对接） | 1. 范畴 C `ProviderCursorEnvelopeV1`、`PCC/v1` 跨 CLI 迁移桥（`MigrationReceipt`）、Claude `/compact` 摘要阴影回填、Codex 压缩水位回读、无完成帧 ACP `session/new` 快照直灌与 `EgressLivenessMonitor`；<br>2. `packages/phone-protocol` 可选契约扩展、`180ms` 单调 `rev` `t1.delta` 聚帧、`CompactionChip 2.0` / `RoomLaneStrip` / `omb-runtime` 流形映射及向 T2 导出 `deriveTranscriptQuotientHints` | `PATCH-007` 收验通过 + 与 `@拓维` 完成 T1↔T2 签名会签 | Koda + 绘境 + 观象 + 枢接（实现）<br>拓维 + 合契 + 验成（Tier-3 实跑封板） | `S3-1` 四跳跨 CLI 接力金丝雀约束保真 `>= 90%`；A19 中文 IME 与滚动锚点零回归；`dev-run-monitor` 3 轮独立配对实跑通过并沉淀首份合格历史记录 |

---

## 七、提请拍板事项（供陵审阅裁决）

全案架构已完成 10 条线闭合统一，绝大多数参数已取安全可逆默认值（全量保留在 `openmausbot-plugins` 隔离版本、Feature Flag 一键回退、零新增第三数据库、Cloud Pro 路由五键零破坏）。进入下一阶段前仅确认两项推进节奏：

1. **是否批准按本统一收敛总方案进入 Phase 0（只读基线冻结 + `L-Gate-1..5` Lean 4 过门派工）？**
   - Phase 0 不触碰 `openmausbot-src/` 正在收尾 Wave 2 Step 2C 的任何交集核文件，现在即可由 `@矩尺` + `@Otto` + `@验契` 并行启动 5 项核心纯逻辑命题的 Lean 4 过门，并由 `@精简` + `@巧匠` 初始化 `verification/t1-context-comm-cli-01/benchmark.json` 与监控快照夹具。
2. **房间 Claude 热进程池默认并发上限 $K_{\mathrm{hot}}$**：
   - Codex 与 ACP/Antigravity 已通过单守护进程多会话实现零额外进程开销；仅 Claude Code 因 `stream-json` 单进程单会话限制需驻留独立子进程，总方案默认取 **每活跃房间 $K_{\mathrm{hot}} = 3$（配合全局内存空闲上限 LRU 自动落盘释放，保留 `--resume` 游标）**，是否沿用该默认值？
