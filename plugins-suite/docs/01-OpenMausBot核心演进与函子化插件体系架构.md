# OpenMausBot 核心演进与函子化插件体系总体架构

- **状态**：v0.1 架构基线与首期派工正本（2026-11-27，Asia/Shanghai）
- **核心负责**：拓维（`536d3607-1320-48ee-8b94-92bd0b69a61b`）
- **专项编组**：Nimbus（后勤统筹）、枢接（插件宿主与上下文协议）、绘境（OpenMausUI 可视化套件）、合契（契约见证与沙箱门禁）、Koda（后端服务维护）
- **跨部门联席**：铸器、巧匠（概念架构工作台 SDK 与 `probe-site` 原工具侧）；Otto、验契（函子语义与形式验证门禁）
- **方法论依据**：
  - 概念架构工作台 [`functorial-programming-foundations`](../../concept-architecture-workbench/skills/functorial-programming-foundations/SKILL.md) 与 [`functorial-construction`](../../concept-architecture-workbench/skills/functorial-construction/SKILL.md)
  - 信息系统 [`Cell本机Agent对话服务规格.md`](../../信息系统/规范/Cell本机Agent对话服务规格.md)、[`插件间信息协议.md`](../../信息系统/规范/插件间信息协议.md)、[`桌面插件统一视图规范.md`](../../信息系统/规范/桌面插件统一视图规范.md)
- **高阶保层与原生计算主干基线（`NORM-2026-12-25`）**：重型结构扫描、事务图谱与语境纤维化计算、组合编译发码（规范发码唯一锁定双靶 `supported_targets = ["rust", "julia"]`，不在 Python 或 TypeScript 侧发射或维护平行图谱/代数求解器）及形式核验主干统一锁定工作台 `Rust + Julia + Lean 4` 原生工具链；WebGL2 / TypeScript / JavaScript（`ui-suite/`、宿主界面补丁）与 Python（`omb_plugins/`、`scripts/`）严格定界为前端只读渲染宿主、UI 交互桥接与 MCP / CLI 薄协议适配器（`[NORM-2026-12-25-BACKLOG: OMB-PLUGINS-ADAPTER]`，严禁向 Python/TS 适配壳新增重型图/代数求解内核，重计算统一下沉至工作台原生 Rust 守护服务）。

---

## 一、研发编组组织架构与职责边界

围绕「以拓维为核心持续推进 OpenMausBot 核心更新、构架调整与函子化插件接入」的目标，建立**后勤核心研发编组 + 跨部门工作台/形式化联席**的双环协作体制：

```mermaid
flowchart TB
  subgraph Core["后勤部门：OpenMausBot 核心演进与插件专项组"]
    N["Nimbus（后勤首席幕僚）<br/>需求承接 · 跨部门协调 · 里程碑汇总"]
    TW["拓维（核心演进与拓展架构负责人）<br/>沙箱主干统筹 · 核心重构合入 · PATCHSET_LEDGER 台账总控"]
    SJ["枢接（插件内核与上下文协议专员）<br/>Plugin Host · Agent 工具导出 · pluginContexts 注入链"]
    HJ["绘境（OpenMausUI 可视化套件专员）<br/>PlacesRail 插件面板 · 对话内嵌交互卡片 · 统一视图规范落地"]
    HQ["合契（插件契约与补丁收验专员）<br/>函子定律见证 · 权限边界审计 · A19 UI 验收与升级变基门禁"]
    KD["Koda（后端与守护服务维护专员）<br/>本地服务进程托管 · 会话鉴权转发 · 异常恢复与稳定性"]
  end

  subgraph Cross["跨部门联席协同"]
    WB["工具开发部门：铸器 + 巧匠<br/>concept_workbench SDK · functorial-kit · probe-site 原服务"]
    FM["数学/形式研发部门：Otto + 验契<br/>函子构造定律审定 · 形式库/符号台账联动 · 防伪门禁"]
  end

  N --> TW
  TW --> SJ
  TW --> HJ
  TW --> HQ
  TW --> KD
  SJ <--> WB
  HQ <--> FM
```

### 成员职责与工程写面隔离表

| 角色 | 归属部门 | 核心职责与独占写面 | 对接契约 |
| --- | --- | --- | --- |
| **拓维** | 后勤（核心主控） | 统筹 OpenMausBot 沙箱源码仓（`openmausbot-sandbox`）分支管理、核心构架重构评审合入、维护 `PATCHSET_LEDGER.md`（`PATCH-001` 至 `PATCH-005+`）与上游升级变基 | 统一审批各专员补丁入主干，严禁直接覆盖运行中 `/Applications/OpenMausBot.app` |
| **枢接** | 后勤（新建） | 实现 OpenMausBot 插件宿主注册表、跨引擎工具 Schema 净化器、Turn 动态语境注入接口（`pluginContexts`）及 `probe` 插件服务端桥接 | 写面：`omb_plugins/core/`、`omb_plugins/probe/` 及沙箱 `server/plugin-*` |
| **绘境** | 后勤（新建） | 实现 OpenMausUI 右侧栏 `PlacesRail` 可插拔面板槽与 `Probe` 可视化套件（拓扑 DAG、局部邻域覆盖、伴随语境检查器、语境胶囊绑定） | 写面：`ui-suite/` 及沙箱 `ui/` 组件；严守只读投影不建第二状态源 |
| **合契** | 后勤（新建） | 编写并执行函子保持定律自动化测试（`Witnesses`）、只读/写权限隔离验证、UI A19.1–A19.6 互动恢复核验与补丁冲突回归门禁 | 写面：`tests/`、`sketches.json` 见证绑定与收验报告 |
| **Koda** | 后勤（整编） | 本地守护服务（`probe-site serve`、`math-service` 等）按需拉起、健康探针、Bearer/Session 鉴权头隔离与优雅停机保障 | 写面：服务托管脚本与运行态探针配置 |
| **铸器 + 巧匠** | 工具开发 | 维护 `concept-architecture-workbench` 原生 `Rust + Julia + Lean 4` 工具链（`supported_targets = ["rust", "julia"]`）、`functorial-kit`、`Cell`（`cell.protocol.v2`）、有色多项式分类挂载 `cwb.taxonomy-mount/1`、开放余端口 `PortKindTag(pub u16)` 及 `probe-site` 权威服务演进 | 保持工作台原生守护服务作为事务事实与重型纤维化计算唯一权威 owner |
| **Otto + 验契** | 概念/形式/数学/哲学研发 | 把关 $\mathbf{Exit}(\mathcal{B})$ 与 $\mathbb{C}\mathrm{orr}_{(\infty,2)}(\mathcal{X})^\otimes$ 底座上的显式保层语义、恒等与有序复合律、`2LTT` 边界与收窄消层纪律、开放世界诚实标注（`open_world: true, adopted: false`）及集中形式库互操作门禁 | 审定 `sketches.json` 定律分类、保层自省契约与防伪测试 |

---

## 二、OpenMausBot 核心构架诊断与三项底座改造（`PATCH-003`～`PATCH-005`）

通过对本机已安装 OpenMausBot（`v0.1.181`）服务端（`Resources/server/server/`）与前端（`Resources/ui/`）代码的实地审计，定位出支撑新一代插件体系必须先行完成的三项核心构架改造，纳入「拓维」本地更改台账：

### 1. `PATCH-003`：跨模型引擎工具 Schema 完备净化器（修复严格引擎工具静默过滤）
- **现状根因**：当前 `server/mcp-tool-schema.js` 与 `server/tool-schema-profile.js` 仅处理顶层组合子（`anyOf/oneOf/allOf`）及 `moonshot` 的字节/深度上限，未对 Gemini / Antigravity 等严格函数声明解析器不支持的约束关键字（如 `maxItems`、`minItems`、`maxLength`、`minLength`、`additionalProperties: false`）执行归一化下沉。这导致切换到 Gemini 4 Carbon 等模型时，包含数组长度或字符串长度元数据的工具（甚至包括内置的 `coordinate_bots`、`propose_team_setup`、`app_settings`、`mcp_server`、`trigger`）在会话初始化时被底层引擎过滤。
- **核心改造方案**：
  1. 在 `tool-schema-profile.js` 中引入面向全体严格引擎的**无损语义净化变换 $\mathsf{Sanitize}_{\mathrm{provider}}$**：提取字段上的 `maxLength / minLength / maxItems / minItems / pattern / additionalProperties` 约束，自动追加为字段 `description` 尾部紧凑契约附注，并从发往模型侧的 JSON Schema 中剥离不兼容关键字；
  2. 服务端调用入口（`mcp-schema-validator.js` 与插件宿主门禁）继续持有**未经删减的原完整权威 Schema** 执行入参校验，做到“模型侧 100% 挂载可见，服务端 100% 严格校验”。

### 2. `PATCH-004`：从硬编码 `dataContext` 演进为通用可组合 `pluginContexts` 注入链
- **现状根因**：当前 `server/data-context.js`、`routes/bot-messages.js` 与 `server/index.js`（`promptWithDataContext`）将 UI 伴随上下文硬编码为仅接受 DuckDB 卡片 `{ cardId: /^c_\d+$/, draftSql? }`，任何新接入的工作台或插件面板都无法以一等公民身份向 Agent 当前回合注入结构化工作上下文。
- **核心改造方案**：
  1. 新增 `server/plugin-context.js`，定义插件上下文注册协议 `PluginContextAdapter<TState>`：每个已启用插件可注册精确 `format` 校验器、预算上限（默认单插件 ≤ 4 KB，总计受 `context-budget.js` 统管）与增量渲染器；
  2. 将消息体与排队队列（`store.js`、`steer-queue.js`、`index.js`）扩展为支持 `pluginContexts: Record<string, VersionedEnvelope>`，并将原 `dataContext` 保留为 `pluginContexts["omb.data"]` 的完全向后兼容投影；
  3. 联动 `server/delta-context.js`：记录当前线程各插件已投递的 `(active_target, source_sha256)` 水位；若用户在多轮连续追问中未切换 UI 目标且底层文件 SHA-256 未变，仅注入单行恒等见证标记，避免重复拼接数千字上下文。

### 3. `PATCH-005`：OpenMausUI `PlacesRail` 可插拔工作面宿主槽（`PluginSurfaceSlot`）
- **现状根因**：当前 OpenMausUI 右侧栏（`PlacesRail`）静态编译了 `Browser`、`Computer`、`Data`、`Inspector`、`Activity`，而 `PluginsPanel` 仅承担“第三方 SaaS 连接器与外部 MCP 列表配置”，缺少承载本地专业开发/事务工作台套件的一等交互工作面。
- **核心改造方案**：
  1. 在 `PlacesRail` 增设声明式 `PluginSurfaceSlot`：凡声明了 `F_UI` 面板投影的插件，自动在右侧栏生成图标入口，并与对话内嵌卡片（`chat-apps`）共享同一套只读投影数据源与会话鉴权；
  2. 统一实现底栏输入框上方的 **「活跃语境胶囊（Active Context Pill）」**：清晰向用户展示当前已绑定的插件焦点（例如 `Probe · omb-evolution · W1-PROBE-CTX`），支持一键查看注入摘要或一键解除绑定，严守《桌面插件统一视图规范》“范围可见、意图显式”。

---

## 三、以函子化编程为核心的插件体系设计

### 3.1 拒绝“胶水脚本堆砌”：单一权威构造与三向同源派生

遵循概念架构工作台《函子化编程基础》§1–§3 与《Cell 开发规格》§1.2 双能力面分解，并在分层 $(\infty,1)$-出口路径函子 $\mathbf{Exit}(\mathcal{B})$ 与对称幺半对应—余跨度 $(\infty,2)$-双装备 $\mathbb{C}\mathrm{orr}_{(\infty,2)}(\mathcal{X})^\otimes$ 底座上，OpenMausBot 插件不以“手写一份 MCP 脚本 + 手写一段 Prompt 拼接 + 手写一套前端状态库”的方式开发，而是建立从**插件领域构造范畴 $\mathcal D_{\mathrm{plugin}}$** 到 **OpenMausBot 宿主承载结构 $\mathcal I_{\mathrm{OMB}}$** 的显式保层映射：

$$
\mathcal D_{\mathrm{plugin}} \xrightarrow{\quad F \;=\; \langle F_{\mathrm{Tool}},\; F_{\mathrm{Context}},\; F_{\mathrm{UI}} \rangle \quad} \mathcal I_{\mathrm{OMB}}
$$

该插件函子派生模型 $\mathcal{D}_{\mathrm{plugin}} \to (F_{\mathrm{Tool}}, F_{\mathrm{Context}}, F_{\mathrm{UI}})$、事务工作树纤维化、有色多项式分类签名挂载（对齐 `cwb.taxonomy-mount/1`，段 `"taxonomy.polynomial_signature"`，沿左 Kan 保守扩充 $\vartheta_! \dashv \vartheta^*$ 挂载实例分类而不破坏核心公理）以及开放余端口 `PortKindTag(pub u16)` 在运行期均保持**显式分层结构与动态可自省挂载**，绝不套用一刀切静态消层将异类范畴层级压平。

1. **构造源范畴 $\mathcal D_{\mathrm{plugin}}$（作者唯一手写的不可约内核）**：
   - **领域对象（Objects）**：明确每个对象的身份标识规则（`ID` + `revision / source_sha256`）、所属工作树纤维层与唯一事实 owner（例如 `probe-site` 持有站点清单与进度记录，插件层绝不另建影子数据库）；
   - **原语态射与效果分级（Morphisms & Effect Boundary）**：
     - `OBSERVE`（纯只读观察）：零副作用，承诺不改变任何持久化字节，保留分层元数据与余端口签名供运行期动态自省；
     - `MUTATE`（显式状态变更）：必须声明被修改的权威对象、前置修订守卫（`expected_revision`）与原子写入边界；
     - `HANDOFF`（工作交接）：从 UI 选定局部范围发起或续接一次 Agent 对话，作为 $\mathbb{C}\mathrm{orr}_{(\infty,2)}(\mathcal{X})^\otimes$ 中的带见证有向跨度/余跨度衔接；
   - **闭合失败族（Closed Failure Family）**：区分 `domain_rejection`（不变量/引用/无环校验拒绝）、`authority_declined`（只读模式或审批级别拦截）、`staleness_conflict`（基准 SHA-256 失配）与 `transport_unavailable`（底层服务未就绪）；
   - **开放轴、有色多项式分类挂载与开放余端口声明（Axes & Taxonomy Mounts）**：明确哪些维度对实例开放（如新增探测站点、通过 `cwb.taxonomy-mount/1` 的 `"taxonomy.polynomial_signature"` 段执行 $\vartheta_! \dashv \vartheta^*$ 左 Kan 保守扩充挂载新分类，以及通过强类型开放余端口标签 `PortKindTag(pub u16)` 接入异构能力通道），哪些协议字段在当前版本严格闭合（拒绝未知字段，版本演进显式标注 `extension / refinement / loss`）。

2. **机械派生三端实现（Derived Realizations）**：
   - **$F_{\mathrm{Tool}}$（面向 Agent Core 的工具能力面）**：自动从态射表生成经过 `PATCH-003` 净化的工具 Schema、`readOnlyHint` 元数据、开放余端口 `PortKindTag(pub u16)` 路由签名、机器人审批门禁（非 Full Access 自动开启 `read_only=True` 拦截全部 `MUTATE`）以及统一结构化返回信封 `{ ok, status, data, revision, failure? }`；
   - **$F_{\mathrm{Context}}$（面向 Agent Turn 的动态语境面）**：自动从选定的 `OBSERVE` 截面构造器生成受字节预算约束且保留分层阶次与 `"taxonomy.polynomial_signature"` 自省摘要的 `PluginContextEnvelope`，内置基于 `source_sha256` 的增量幂等折叠；
   - **$F_{\mathrm{UI}}$（面向用户的 OpenMausUI 可视化套件面）**：自动从插件声明的只读快照聚合器与显式意图动作表生成 `PlacesRail` 面板配置与内嵌卡片协议，UI 状态变更仅反映本地折叠/筛选偏好，绝不冒充业务写入成功。

3. **`2LTT` 边界、收窄消层与薄协议适配器定位（`[NORM-2026-12-25-BACKLOG: OMB-PLUGINS-ADAPTER]`）**：
   - 双层类型论宇宙嵌入 $c : \mathcal{U}_{\mathrm{obj}} \hookrightarrow \mathcal{U}_{\mathrm{exo}}$ 仅用于隔离外层未截断规范锚点与内层构造性可计算对象；`F3` 启动期消层**严格限定为**恒等/复合冗余基变换绕路重写消除及恒零死支路剪枝（$j_U^* i_{Z,*}=0$、$\delta^{p+1}\delta^p=0$），而叶级曲率消去 $\kappa_{\mathrm{cat}}^{\mathrm{leaf}} \equiv 0$（`kappa_cat_erasure_scope = "leaf_kernel_schedule"`）严格限定于底层密集算术、CSR 稀疏算子与力场数值步进叶节点核，绝不压扁插件三向函子、事务工作树纤维或开放余端口的分层拓扑；
   - 重型图谱扫描、语境纤维化计算、组合编译（`supported_targets = ["rust", "julia"]`）与 Lean 4 形式核验统一归属工作台 `Rust + Julia + Lean 4` 原生主干；`omb_plugins/`、`scripts/`（Python）与 `ui-suite/`、宿主界面补丁（WebGL2 / TypeScript / JavaScript）严格定位为 MCP / CLI 薄协议适配器与前端只读渲染交互宿主（`[NORM-2026-12-25-BACKLOG: OMB-PLUGINS-ADAPTER]`），不在 Python/TS 适配壳内新增重型图谱或代数求解内核。

### 3.2 必须由自动化测试见证的五条函子与协议定律

| 定律编号 | 定律名称 | 精确语义声明 | 见证方式（`tests/`） |
| --- | --- | --- | --- |
| **L1** | **恒等与语境幂等律** | 在同一 `(site, target, focus)` 且底层 `source_sha256` 未变时，连续求值 $F_{\mathrm{Context}}$ 产生恒等增量标记，不重复扩张上下文载荷；空同步不触碰磁盘 mtime/hash | 属性与回归测试 `test_context_delta_idempotence` |
| **L2** | **有序复合与非交换因果律** | 在 $\mathcal D$ 中 `mutate(m)` 后接 `observe(o)` 与 `observe(o)` 后接 `mutate(m)` 具有严格不同的可观察修订哈希与截面内容，$F_{\mathrm{Tool}}$ 严格保持调用顺序，禁止读缓存遮蔽写结果 | 序列测试 `test_mutate_then_observe_non_commutativity` |
| **L3** | **只读投影安全与失败原子律** | 当宿主处于只读门禁（`read_only=True`）或输入违反领域不变量（如未知节点、依赖成环）时，任何 `MUTATE` 态射必返回闭合失败族中的精确分类码，且原清单字节与 SHA-256 100% 不变 | 负例与原子性测试 `test_readonly_and_invalid_mutation_atomicity` |
| **L4** | **跨引擎 Schema 零丢失保持律** | 经 $F_{\mathrm{Tool}}$ 导出的全部工具声明不含任何触发严格引擎静默丢弃的关键字，且服务端验证器仍完整拦截越界参数 | Schema 契约测试 `test_provider_safe_schema_completeness` |
| **L5** | **开放世界与采用态诚实边界律** | 所有从 `probe-site` 投射至上下文与 UI 的语境层/稳固度数据原样保留 `open_world: true` 与 `adopted: false`，UI 候选展示绝不伪装成已采用事实 | 投影保真测试 `test_open_world_and_adoption_flags_preserved` |

---

## 四、分波次实施与协同派工路线

1. **Wave 0（底座与编组就绪 · 当前阶段已启动）**：
   - 完成专项编组组建（拓维、枢接、绘境、合契、Koda）与跨部门协作室建立；
   - 落盘本架构正本、`omb-plugin-probe` 三端契约正本、函子化插件原型内核（`omb_plugins/`）、定律测试套件（`tests/`）、本工程自身的 `omb-evolution` 纤维化事务站点及 OpenMausUI 可视化套件交互原型（`ui-suite/`）。
2. **Wave 1（沙箱核心补丁与三端接线 · 拓维主控 + 枢接/绘境/Koda 并行）**：
   - **拓维 + 枢接**：在 `openmausbot-sandbox` 落地 `PATCH-003`（`tool-schema-profile.js` 全引擎净化器，恢复 Carbon 等模型下 `coordinate_bots` 等全部高阶工具）与 `PATCH-004`（`server/plugin-context.js` + `probe` 插件内置挂载）；
   - **绘境 + Koda**：将 `ui-suite` 正式合入沙箱 `PlacesRail` 侧栏面板与底部 `Active Context Pill`，由 Koda 接通本地 `probe-site serve` 按需守护与鉴权头注入；
   - **铸器 + 巧匠（联席）**：核对 `omb_plugins` 与工作台 `functorial-kit` / `Cell` 暴露目录的一致性，顺手修复 `math-service context read --view catalog` 参数转发小边界。
3. **Wave 2（契约门禁、A19 验收与版本台账入库 · 合契 + 验契 + 拓维）**：
   - **合契 + 验契**：跑通 L1–L5 全部定律见证与《桌面插件统一视图规范》A19.1–A19.6 验收项；
   - **拓维**：更新 `PATCHSET_LEDGER.md`，完成沙箱 Electron 端到端冒烟验证后出具可一键回退的桌面版升级包。
