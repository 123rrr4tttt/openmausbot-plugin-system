# Wave 2.2 专项审核报告：宿主插件框架一般性、硬编码清查与解耦演进方案

- **审核角色**：拓维（OpenMausBot 核心演进与拓展架构负责人）
- **审核时间**：2026-11-30（Asia/Shanghai）
- **审核范围**：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins`（含宿主隔离源码树 `openmausbot-src/`、插件内核 `omb_plugins/`、工作台声明 `functorial-kit.json` / `registries/` / `.functorial/` / `sketches.json` / `catalog.py`、台账 `PATCHSET_LEDGER.md` 及 `ui-suite/`）
- **执行边界**：全程严格只读审核，零源码改动，未触碰 `/Applications/OpenMausBot.app` 与 `~/.openmausbot`。

---

## 一、总体架构裁定：层次边界与一般性现状

对照架构总纲（[01-OpenMausBot核心演进与函子化插件体系架构.md](../01-OpenMausBot核心演进与函子化插件体系架构.md)）对「单一插件构造源 $\to$ 工具面、语境面、界面三向机械派生」的承诺，当前代码库呈现出清晰的**「底层基础设施通用、上层宿主接线单插件化、两处主干链路悬空」**格局：

1. **已具备跨领域普遍性的底座模块（无需推翻）**
   - **Python 插件实现核与静态扫描器**：[plugin_functor.py](../../omb_plugins/core/plugin_functor.py#L29-L493) 定义了领域无关的操作效果分级（`observe | mutate | handoff`）、闭合失败族、`PluginContributionSpec`、`DerivedAgentToolset` 与增量水位上下文派生器，内部零 `probe` 或学说几何硬编码；[workbench_shape.py](../../omb_plugins/core/workbench_shape.py#L61-L424)（除顶层模块搜索路径外）实现了通用的 `omb.plugin-spec.v1` 纯 AST 扫描与定律见证规则。
   - **跨引擎工具 Schema 净化与五段式 MCP 门禁（`PATCH-003` + `L_MCP_HOST`）**：[mcp-tool-schema.ts](../../openmausbot-src/server/mcp-tool-schema.ts#L84-L262)、[mcp-gate.ts](../../openmausbot-src/server/mcp-gate.ts#L232-L472)、[mcp-registry.ts](../../openmausbot-src/server/mcp-registry.ts#L676-L932) 与 [mcp-bot-servers.ts](../../openmausbot-src/server/mcp-bot-servers.ts#L236-L284) 的主体管线按通用 `FunctorialPluginDescriptor` 与 JSON Schema 规则运作。
   - **服务端回合语境注册表与水位折叠引擎（`PATCH-004` 核心类）**：[server/plugin-context.ts](../../openmausbot-src/server/plugin-context.ts#L68-L273) 及 [L719-L1019](../../openmausbot-src/server/plugin-context.ts#L719-L1019) 中的 `PluginContextRegistry`、`PluginContextWatermarks`、`composeTurnPluginContexts` 与 [delta-context.ts](../../openmausbot-src/server/delta-context.ts#L60-L102) 的会话替换失效机制本身支持多插件并发注册与字典序确定性注入。

2. **破坏框架一般性的四类核心病灶（第一门禁限期拆层项）**
   - **单插件硬编码外壳伪装成宿主槽**：宿主仓库 `openmausbot-src/` 的共享契约、默认上下文注册表、`PlacesRail` 面板槽、`PluginsPanel` 管理入口、`PluginContextPill` 语境胶囊与 `DataResultChip` 回执卡片直接写死了 `omb.probe` 唯一插件的 ID、图标、组件和状态结构。**当前若接入第二个异构领域插件（如代码依赖图、文献引用网或工单状态机），必须直接修改宿主源码 12 个文件、共 24 处位置**，无法做到「仅增插件包、宿主零改动」。
   - **特定领域构造越界污染宿主公共协议**：`probe-site/1`（`site`、`probe_kind`、`done_when`）与 `theory-geometry/1`（`doctrine_family`、`truncation_regime`、`G1..G6`、`lax_cofiber_gap`、二阶方块障碍）作为特定插件的领域内容，被直接写进了宿主核心 `shared/plugin-context.ts`、`server/plugin-context.ts`（含 342 行专用解析与渲染器）与 `PluginContextPill.tsx`；连 `open_world` / `adopted` 这对特定知识库边界标记也被强行提升为全体插件（含 DuckDB 表格 `omb.data`）必填的顶层协议属性。
   - **双语言手工双写替代跨边界声明派生，且两处主干接线断路**：根目录 `.functorial/contributions.json` 的 `sketches` 为空，宿主 TypeScript 从未读取 `functorial-kit.json` 或 `registries/*.json`，而是在 TS 侧把 Python 插件的工具表、上下文适配器与面板描述手工重写了一遍；更关键的是，前端 `store.tsx` 发送消息时**静默丢弃了 `action.pluginContexts`**，后端 `server/index.ts` **既未调用 `mountBotFunctorialPlugins` 也未挂载 `/api/probe` 代理路由**，导致前端只能先触发宿主 404 再跨源裸连硬编码端口 `17790`。
   - **本机绝对路径与具体站点特判残留**：Python 框架核与插件入口存在 4 处 `/Users/wangyiliang/...` 硬编码路径，2 份站点清单锁死本机绝对 `roots.default`；宿主 UI 与测试见证多处硬编码 `"math-tutor"`、`"ipc-dev"`（含 `view:P0` 透镜特判）、`"omb-host-src"`（含 `^PATCH-\d+` 标题正则剥离）及线上站点的精确节点数量（`25 / 35 / 8`）。

---

## 二、“单插件伪装成框架”核查：接入第二个新插件的宿主改动测算

假设现在接入第二个完全不同领域的插件（例如 `omb.depgraph` 代码模块依赖图或 `omb.tickets` 工单流转机），在不动 `omb.probe` 的前提下，当前 `openmausbot-src/` 宿主层被迫修改的 **12 个核心文件（24 处硬编码耦合点）** 如下：

```mermaid
flowchart TD
  subgraph HostUI["OpenMausUI 宿主层（被迫改 7 文件）"]
    PR["PlacesRail.tsx<br/>单全局状态 + 固定 Network 图标<br/>硬编码 id===PROBE_SURFACE_ID"]
    PP["PluginsPanel.tsx<br/>硬编码 name==='probe'|'omb.probe'"]
    PCP["PluginContextPill.tsx<br/>100% 绑定 ProbeContextEnvelope<br/>单线程仅存单插件槽位"]
    COMP["Composer.tsx + ComposerAttachments.tsx<br/>变量 probeTurn + 固定单胶囊"]
    DRC["DataResultChip.tsx<br/>硬编码 message.probeResult"]
    ST["src/state/store.tsx<br/>【断路】POST /messages 未序列化 pluginContexts"]
  end

  subgraph HostShared["shared/ 宿主公共契约（被迫改 2 文件）"]
    SPC["shared/plugin-context.ts<br/>内嵌 G1-G6 与 ProbeTheoryGeometry"]
    SDS["shared/data-surface.ts<br/>强制 site:string 与 BUILTIN=[PROBE]"]
  end

  subgraph HostServer["server/ 宿主服务端（被迫改 3 文件）"]
    SRVPC["server/plugin-context.ts<br/>内嵌 342 行 Probe/学说几何解析器<br/>静态注册 createProbePluginContextAdapter"]
    MR["server/mcp-registry.ts<br/>内嵌 PROBE_OBSERVE/MUTATE 与工厂"]
    IDX["server/index.ts<br/>【断路】无插件守护反向代理路由<br/>startTurn 忽略 opts.pluginContexts"]
  end

  COMP --> ST --> IDX
  PCP --> SPC --> SRVPC
  PR --> SDS
  PP --> SDS
  DRC --> SDS
```

### 2.1 宿主侧逐模块耦合与断路明细

1. **左交集核 `L_MCP_HOST`（工具注册与守护挂载）**
   - [server/mcp-registry.ts](../../openmausbot-src/server/mcp-registry.ts#L634-L672)：在通用 `FunctorialPluginDescriptor` 下方直接硬编码导出 `PROBE_OBSERVE_OPERATIONS`、`PROBE_MUTATE_OPERATIONS` 与 `createProbeFunctorialPluginDescriptor`（写死 `pluginId: "omb.probe"`、`serverName: "probe"`、`args: ["-m", "omb_plugins.probe.mcp_entry"]`）。
   - **生产接线悬空**：[server/mcp-bot-servers.ts](../../openmausbot-src/server/mcp-bot-servers.ts#L236-L284) 导出的 `mountBotFunctorialPlugins` 在整个 `openmausbot-src/server/` 生产代码中**调用次数为 0**（仅在测试 [plugin-host-wiring.test.ts](../../openmausbot-src/server/plugin-host-wiring.test.ts#L257-L288) 中调用），宿主并未建立从插件清单目录自动发现并向机器人注入内置函子插件的启动链路。

2. **上下文通道 `L_CONTEXT_PIPE` 与服务端主入口**
   - [shared/plugin-context.ts](../../openmausbot-src/shared/plugin-context.ts#L10-L93)：将 `PROBE_PLUGIN_ID`、`THEORY_GEOMETRY_SCHEMA`、`GEOMETRIC_OPERATORS`（`G1..G6`）及 `ProbePluginContextEnvelope` 直接塞入宿主共享类型文件，并将联合类型写为 `DataPluginContextEnvelope | ProbePluginContextEnvelope | VersionedPluginEnvelope`。
   - [server/plugin-context.ts](../../openmausbot-src/server/plugin-context.ts#L375-L761)：宿主核心模块内嵌了 342 行 `parseTheoryGeometrySummary` 与 `createProbePluginContextAdapter`，并在 `createDefaultPluginContextRegistry()`（[L755-L759](../../openmausbot-src/server/plugin-context.ts#L755-L759)）中静态硬编码注册，无外部插件适配器装载入口。
   - **部分分支断路**：[bot-messages.ts](../../openmausbot-src/server/routes/bot-messages.ts#L324-L335) 仅在普通直发路径将 `pluginBlock` 拼入 `app.context`；而在 `guarded` 转发路径（[L324, L366-L369](../../openmausbot-src/server/routes/bot-messages.ts#L366-L369)）与消息编辑路径（[L612-L622](../../openmausbot-src/server/routes/bot-messages.ts#L612-L622)）中，虽然把 `pluginContexts` 传给了 `startTurn`，但 [server/index.ts](../../openmausbot-src/server/index.ts#L7424-L7565) 的 `startTurn` 仅读取 `opts?.dataContext`（`L7508` 调用旧函数 `promptWithDataContext`，从未调用新增的 `promptWithPluginContexts`），导致这两条路径下所有非 `omb.data` 插件上下文被静默丢弃。

3. **右交集核 `L_COMPOSER_PILL` 与前端状态仓 `store.tsx`（含致命断路）**
   - **前端发送主链路断路**：[Composer.tsx](../../openmausbot-src/src/components/Composer.tsx#L125-L127) 定义了局部交叉类型 `type ComposerSendAction = Extract<Action, { type: "send" }> & { pluginContexts?: PluginContextsMap }` 并在 [L655-L661](../../openmausbot-src/src/components/Composer.tsx#L655-L661) 调用 `dispatch(sendAction)`；然而在真实的全局状态模块 [src/state/store.tsx](../../openmausbot-src/src/state/store.tsx#L663-L671) 中，`Action` 的 `send` 分支根本未声明 `pluginContexts`，且在 [store.tsx](../../openmausbot-src/src/state/store.tsx#L2339-L2342) 构造 `POST /api/bots/${action.botId}/messages` 请求体时只序列化了 `dataContext / pointed / openPage / mode / followUp / mentions`，**完全漏掉了 `action.pluginContexts`**（联调测试 [plugin-surface-wiring.test.ts](../../openmausbot-src/src/components/plugin-surface-wiring.test.ts#L34-L56) 因 Mock 了 `useStore` 而漏检了这一真实断路）。
   - **单插件锁死的胶囊存储与构建器**：[PluginContextPill.tsx](../../openmausbot-src/src/components/PluginContextPill.tsx#L102) 的 `activeContexts` 以 `threadId` 为唯一键（`Record<string, ActivePluginContextRecord>`），同一对话线程最多只能钉住一个插件且类型锁死为 `ProbeContextEnvelope`；`buildTurnPluginContexts`（[L309-L316](../../openmausbot-src/src/components/PluginContextPill.tsx#L309-L316)）硬编码输出 `{ [PROBE_PLUGIN_ID]: probeEnvelope }`；[Composer.tsx](../../openmausbot-src/src/components/Composer.tsx#L621-L624) 变量直接命名为 `probeTurn`，且 `onOpenDrawer`（[L800-L801](../../openmausbot-src/src/components/Composer.tsx#L800-L801)）签名写死 `(site, target)`、未传 `surfaceId`。
   - **对话内回执卡寄生耦合**：[DataResultChip.tsx](../../openmausbot-src/src/components/DataResultChip.tsx#L9-L70) 在 `!message.dataResult` 分支硬编码读取 `message.probeResult`（`ProbeSurfaceReceipt`），按钮文案写死 `Probe`（[L47](../../openmausbot-src/src/components/DataResultChip.tsx#L47)），无通用 `pluginReceipts` 分发机制。

4. **侧栏槽位 `L_PLACES_RAIL`、插件面板与 API 代理端口 `17790`**
   - [PlacesRail.tsx](../../openmausbot-src/src/components/PlacesRail.tsx#L512-L604) 与 [L704](../../openmausbot-src/src/components/PlacesRail.tsx#L704)：`<PlacesRail>` 底部仅渲染单个无参 `<PluginSurfaceTrigger />`（默认 `PROBE_MANIFOLD_SURFACE`，图标写死 `<Network />`）；`PluginSurfaceSlot` 在 [L590-L601](../../openmausbot-src/src/components/PlacesRail.tsx#L590-L601) 硬编码 `descriptor.id === PROBE_SURFACE_ID && <ProbeManifoldDrawer ... />`，新插件即使加入 `BUILTIN_PLUGIN_SURFACES` 也只能打开空白弹窗。
   - [PluginsPanel.tsx](../../openmausbot-src/src/components/PluginsPanel.tsx#L114-L126) 与 [L776-L794](../../openmausbot-src/src/components/PluginsPanel.tsx#L776-L794)：写死 `server.name === "probe" || server.name === "omb.probe"` 判断与 `openProbeSurfaceFromPlugins` 专属入口。
   - **缺失服务端 API 代理与固定端口 `17790` 裸连**：`openmausbot-src/server/` 中不存在任何 `/api/probe/*` 或 `/api/plugins/:id/*` 路由。当抽屉在 OpenMausUI（如 `8799` / `18799` 端口）内打开时，[ProbeManifoldDrawer.tsx](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L853-L912) 的 `resolveProbeDaemonCandidates` 返回 `["/api/probe", "http://127.0.0.1:17790/api/probe"]`——每次请求先在宿主触发一次 `404`，随后降级直连写死的 `127.0.0.1:17790`，并依赖 [daemon.py](../../omb_plugins/probe/daemon.py#L345) 的 `Access-Control-Allow-Origin: *` 跨源放行（绕过了宿主的会话 Cookie / Loopback Token 鉴权体系）。

---

## 三、路径/站点/端口硬编码、领域本体泄漏与声明落差深查

### 3.1 本机绝对路径、特定站点与固定端口硬编码

1. **可执行代码与清单中的本机用户绝对路径（`/Users/wangyiliang/...`）**
   - **框架核心层直接绑死个人桌面路径**：[omb_plugins/core/workbench_shape.py](../../omb_plugins/core/workbench_shape.py#L20-L25) 作为通用 `EntryShape` 底座，在模块导入顶层硬编码 `WB_ROOT = Path("/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench")` 与 `Path("/Users/wangyiliang/Desktop/functorial-kit/python")` 注入 `sys.path`，未提供环境变量覆盖、已安装包发现或同级相对路径解析；换至任意其他开发机或容器环境即在 `import` 阶段崩溃。
   - **插件实现、工作台目录与契约测试同病相怜**：[omb_plugins/probe/plugin.py](../../omb_plugins/probe/plugin.py#L30-L34)、[catalog.py](../../catalog.py#L16-L25) 与 [tests/test_theory_geometry_contract.py](../../tests/test_theory_geometry_contract.py#L24) 重复硬编码上述本机绝对路径。
   - **站点清单根路径锁死本机目录**：[omb-host-src-manifest.json](../../omb-host-src-manifest.json#L266) 将 `roots.default` 写死为 `"/Users/wangyiliang/.../openmausbot-plugins/openmausbot-src"`（本应为相对路径 `"openmausbot-src"`）；[probe-manifest.json](../../probe-manifest.json#L367) 写死为 `"/Users/wangyiliang/.../openmausbot-plugins"`（本应为 `"."`）。
   - **临时构建目录嗅探**：[scripts/build_probe_manifold_kernel.mjs](../../scripts/build_probe_manifold_kernel.mjs#L47-L52) 扫描 `/tmp/omb-release-build.*` 与 `/tmp/omb-hotupdate-build.*` 借用 `esbuild`，把桌面版发布脚本的临时目录命名惯例耦入插件构建器。
   - *注：`openmausbot-src/` 原生代码（如 `server/config.ts`、`server/service-unit.ts`）中出现的 `~/.openmausbot` 与 `/Applications/OpenMausBot.app` 属上游宿主默认数据目录与安装位置约定（支持 `OMB_DATA_DIR` 覆盖），并非插件补丁引入。*

2. **特定站点名（`math-tutor`、`ipc-dev`、`omb-evolution`、`omb-host-src`）与项目特例分支**
   - **宿主默认状态写死 `"math-tutor"`**：[PlacesRail.tsx](../../openmausbot-src/src/components/PlacesRail.tsx#L430) 的 `DEFAULT_SURFACE_STATE`、[L469](../../openmausbot-src/src/components/PlacesRail.tsx#L469) 的 `openPluginSurface` 回退值，以及 [PluginsPanel.tsx](../../openmausbot-src/src/components/PluginsPanel.tsx#L121) 的 `openProbeSurfaceFromPlugins` 均在宿主侧硬编码默认站点 `"math-tutor"`。
   - **抽屉与独立工作台写死具体项目逻辑**：
     - [ProbeManifoldDrawer.tsx](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L980) 默认 `initialSite = "math-tutor"`；
     - [ProbeManifoldDrawer.tsx](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L2692-L2694) 与 [ui-suite/index.html](../../ui-suite/index.html#L2882)（及 [L3807](../../ui-suite/index.html#L3807)）专门针对 `"ipc-dev"` 站点硬编码切换透镜分支：`nextSite === "ipc-dev" && Boolean(...views.P0) ? "view:P0" : "ALL"`；
     - [ProbeManifoldDrawer.tsx](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L3052) 在 Čech 开覆盖包络标题渲染处写死正则 `.replace(/^PATCH-\d+\s*/, "")`，专门为 `omb-host-src` 的补丁命名习惯做字符串裁剪；
     - [ui-suite/index.html](../../ui-suite/index.html#L1126-L1136) 与 [L3804](../../ui-suite/index.html#L3804) 硬编码初始站点 `"omb-host-src"` 与初始锚点 `"L_MCP_HOST"`。
   - **工作台编译见证绑死外部业务仓库实时数据量**：[catalog.py](../../catalog.py#L381-L412) 的 `_live_math_tutor_geometry_witness` 在编译校验插件时直接读取本机外部注册表中的 `math-tutor`，并断言 `doctrine_nodes_count == 25`、`morphisms_count == 35`、`pushout_squares_count == 8`、节点 `"M5.1"` 与方块 `"SQ-04-MIN-3FF"`。一旦 `math-tutor` 正常演进新增第 26 个节点，`openmausbot-plugins` 自身的 `concept-workbench verify` 即告失败（同类实时四站点耦合亦见 [test_theory_geometry_contract.py](../../tests/test_theory_geometry_contract.py#L76-L145) 与 [manifold-kernel.test.ts](../../openmausbot-src/shared/probe-manifold/manifold-kernel.test.ts#L420-L501)）。

3. **固定端口 `17790` 硬编码链**
   - 守护端 [omb_plugins/probe/daemon.py](../../omb_plugins/probe/daemon.py#L51)（`DEFAULT_PROBE_DAEMON_PORT = 17790`）与启动脚本 [scripts/serve_probe_hot.py](../../scripts/serve_probe_hot.py#L2-L42) 固定默认监听 `17790`；
   - 前端 [ProbeManifoldDrawer.tsx](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L853)（`DEFAULT_DAEMON_LOOPBACK`）、[L899-L911](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L899-L911)（origin 特判）、[L1503](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L1503)（`location.port === "17790"` 自动整页刷新）以及 [ui-suite/index.html](../../ui-suite/index.html#L3511-L3512) 同步写死 `17790`，缺乏多实例或第二守护插件并存时的动态端口协商与宿主统一路由机制。

---

### 3.2 领域本体向通用宿主槽的越界泄漏

1. **宿主通用 XML 上下文信封被强加领域属性 `open_world` / `adopted`**
   - 在 [server/plugin-context.ts](../../openmausbot-src/server/plugin-context.ts#L85-L92)、[L192-L214](../../openmausbot-src/server/plugin-context.ts#L192-L214) 中，`PluginContextAdapter.resolveWatermark` 与 `wrapPluginContextTag` 将 `openWorld: boolean` 和 `adopted: boolean` 定为全体插件上下文信封的必填返回值与固定 XML 属性（`<plugin-context ... open_world="true" adopted="false">`）。
   - 这两个标记源自集中形式库与探测站点的采用态边界（定律 L5），对数据分析卡片（`omb.data`，见 [L354-L355](../../openmausbot-src/server/plugin-context.ts#L354-L355)）、工单系统或代码依赖图并无普适语义；同理，[shared/data-surface.ts](../../openmausbot-src/shared/data-surface.ts#L17-L18) 将字面量类型 `openWorld: true; adopted: false` 钉死在通用接口 `PluginSurfaceDescriptor` 上，[PlacesRail.tsx](../../openmausbot-src/src/components/PlacesRail.tsx#L580-L581) 亦将其直接印上宿主通用抽屉容器。

2. **宿主 `shared/` 与 `PluginContextPill.tsx` 直接承载学说几何与层论专用字段**
   - **面板打开状态锁死 `site`**：[shared/data-surface.ts](../../openmausbot-src/shared/data-surface.ts#L21-L28) 的 `PluginSurfaceOpenState` 将 `readonly site: string` 作为顶层必填字段，而非通用的 `scope?: Readonly<Record<string, string>>`。
   - **输入框胶囊直引流形包并硬编码学说几何渲染**：[PluginContextPill.tsx](../../openmausbot-src/src/components/PluginContextPill.tsx#L30-L44) 直接从 `../../shared/probe-manifold/index.ts` 导入 `SQUARE_LAW_SPEC`、`formatProbeTurnContext` 等专属符号；组件内部在 [L406-L407](../../openmausbot-src/src/components/PluginContextPill.tsx#L406-L407)、[L479-L499](../../openmausbot-src/src/components/PluginContextPill.tsx#L479-L499)、[L627-L646](../../openmausbot-src/src/components/PluginContextPill.tsx#L627-L646) 硬编码读取 `active.site`、`active.active_target`、`theory_geometry.doctrineFamily`（「学说族」）、`truncationRegime`（「截断阶」）及 `status === "lax_cofiber_gap"` 告警徽标。
   - **4,794 行 `shared/probe-manifold/` 驻留宿主仓库且混写通用图布局与专用算子**：[shared/probe-manifold/contracts.ts](../../openmausbot-src/shared/probe-manifold/contracts.ts#L65-L176)、[L284-L350](../../openmausbot-src/shared/probe-manifold/contracts.ts#L284-L350)、[L1086-L1112](../../openmausbot-src/shared/probe-manifold/contracts.ts#L1086-L1112) 将通用的二维有向图/超图力场与可读防叠字算法，同 `G1..G6` 算子力表（`OPERATOR_FORCE_TABLE`）、二阶方块交互律（`SQUARE_LAW_SPEC`）、`ContextSheafPatch`、`DiagnosticDepthEntry` 及 `mastered / solid / familiar` 状态枚举绑在同一模块并放入宿主 `openmausbot-src/shared/` 下。

3. **根目录函子化声明文件与实际宿主实现的结构性脱节**
   - [functorial-kit.json](../../functorial-kit.json#L1-L17) 虽将 `omb_plugins/core/*` 划为 `core_paths`、`omb_plugins/probe/*` 划为 `shell_paths`，但同步产物 [.functorial/contributions.json](../../.functorial/contributions.json#L1-L44) 中 `"codecs": {}`、`"vocabularies": {}`、`"sketches": {}` 均为空对象，与 [sketches.json](../../sketches.json#L1-L63) 未形成闭环校验。
   - [sketches.json](../../sketches.json#L4-L23) 在唯一草图 `cell-dual-projection-with-context-sheaf` 中把通用宿主对象 `PluginContributionSpec` 与专用领域对象 `ProbeSiteRef`、`FibrationWorkNode`、`LocalizedNeighborhood` 混写在同一层级，并在 `axes.closed`（[L54](../../sketches.json#L54)）写死 `omb.plugin-context.probe.v1 envelope fields`。
   - [registries/ports.json](../../registries/ports.json#L1-L17) 仅列出 `F_Tool / F_Context / F_UI` 三个裸名称，既未导出跨语言插件清单（`plugin.manifest.json`），也未被 `openmausbot-src/` 消费，导致架构文档与 [PATCHSET_LEDGER.md](../../PATCHSET_LEDGER.md#L64-L89) 所称的「三端同源机械派生」在宿主侧退化为 TS 手工镜像重写。

---

## 四、全量硬编码与越界耦合分类矩阵

| 编号 | 精确位置（文件:行号） | 当前写死内容 / 耦合事实 | 分类定性 | 目标归属与整改方向 |
| :--- | :--- | :--- | :---: | :--- |
| **M-01** | [src/state/store.tsx:663-671](../../openmausbot-src/src/state/store.tsx#L663-L671), [L2339-L2342](../../openmausbot-src/src/state/store.tsx#L2339-L2342), [L2376-L2379](../../openmausbot-src/src/state/store.tsx#L2376-L2379) | `send` / `editMessage` Action 缺失 `pluginContexts` 字段，`POST /messages` 序列化体静默丢弃 `action.pluginContexts` | **硬编码违例**（主链路断路） | 在宿主 `store.tsx` 正式声明并透传 `pluginContexts`，删除 `Composer.tsx:125` 局部类型强转 |
| **M-02** | [server/index.ts:7424](../../openmausbot-src/server/index.ts#L7424), [L7508](../../openmausbot-src/server/index.ts#L7508), [L7564](../../openmausbot-src/server/index.ts#L7564), [L11923-L11938](../../openmausbot-src/server/index.ts#L11923-L11938) | `startTurn` 仅调 `promptWithDataContext` 忽略 `opts.pluginContexts`；服务端缺失 `/api/plugins/:pluginId/*` 鉴权代理且零调用 `mountBotFunctorialPlugins` | **硬编码违例**（主链路断路） | `startTurn` 统一走 `promptWithPluginContexts`；新增宿主鉴权反向代理与启动期插件清单自动挂载 |
| **M-03** | [omb_plugins/core/workbench_shape.py:20-25](../../omb_plugins/core/workbench_shape.py#L20-L25) | 框架核心层硬编码 `/Users/wangyiliang/Desktop/.../concept-architecture-workbench` 与 `.../functorial-kit/python` | **硬编码违例** | 改为已安装包导入优先 $\to$ 环境变量 $\to$ 同级相对路径探测，零本机用户名路径 |
| **M-04** | [omb_plugins/probe/plugin.py:30-34](../../omb_plugins/probe/plugin.py#L30-L34), [catalog.py:16-25](../../catalog.py#L16-L25), [test_theory_geometry_contract.py:24](../../tests/test_theory_geometry_contract.py#L24) | 插件、目录与测试顶层重复硬编码 `/Users/wangyiliang/Desktop/...` 绝对路径 | **硬编码违例** | 统一复用公共路径解析辅助函数（环境变量 + 仓库相对路径回退） |
| **M-05** | [omb-host-src-manifest.json:266](../../omb-host-src-manifest.json#L266), [probe-manifest.json:367](../../probe-manifest.json#L367) | `roots.default` 硬编码 `/Users/wangyiliang/...` 本机绝对路径 | **硬编码违例** | 改为清单所在目录相对路径 `"openmausbot-src"` 与 `"."` |
| **M-06** | [scripts/build_probe_manifold_kernel.mjs:47-52](../../scripts/build_probe_manifold_kernel.mjs#L47-L52) | 遍历 `/tmp/omb-release-build.*` 与 `/tmp/omb-hotupdate-build.*` 查找 `esbuild` | **硬编码违例** | 仅保留项目 `node_modules`、`OMB_NODE_MODULES` 环境变量与标准包解析 |
| **M-07** | [src/components/PlacesRail.tsx:430](../../openmausbot-src/src/components/PlacesRail.tsx#L430), [L469](../../openmausbot-src/src/components/PlacesRail.tsx#L469), [L512-L536](../../openmausbot-src/src/components/PlacesRail.tsx#L512-L536), [L590-L601](../../openmausbot-src/src/components/PlacesRail.tsx#L590-L601), [L704](../../openmausbot-src/src/components/PlacesRail.tsx#L704) | 宿主侧栏默认写死 `PROBE_SURFACE_ID` 与 `site: "math-tutor"`，仅渲染单个 `<Network />` 按钮，且 `PluginSurfaceSlot` 硬编码 `id === PROBE_SURFACE_ID && <ProbeManifoldDrawer />` | **硬编码违例** | 改为遍历 `PluginSurfaceRegistry` 动态渲染入口图标与懒加载面板组件，移除 `"math-tutor"` |
| **M-08** | [src/components/PluginsPanel.tsx:114-126](../../openmausbot-src/src/components/PluginsPanel.tsx#L114-L126), [L776-L794](../../openmausbot-src/src/components/PluginsPanel.tsx#L776-L794) | 硬编码 `server.name === "probe" \|\| "omb.probe"` 与 `site: "math-tutor"` 打开专属工作面 | **硬编码违例** | 按已启用 MCP 服务关联的 `PluginSurfaceDescriptor[]` 通用渲染「打开工作面」入口 |
| **M-09** | [src/components/ProbeManifoldDrawer.tsx:853](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L853), [L899-L912](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L899-L912), [L980](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L980), [L1503](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L1503), [L2692-L2694](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L2692-L2694), [L3052](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L3052) | 写死 `127.0.0.1:17790`、默认 `"math-tutor"`、`"ipc-dev" -> "view:P0"` 透镜特判及 `^PATCH-\d+` 标题剥离正则（[ui-suite/index.html:1126-1136, 2882, 3511-3512, 3804-3807](../../ui-suite/index.html#L1126-L1136) 同构硬编码） | **硬编码违例** | 宿主内统一走同源鉴权代理 URL；初始站点取首个可用站点；默认视图改读清单 `default_view` 字段；删去 `^PATCH-\d+` 特判正则 |
| **M-10** | [catalog.py:381-L412](../../catalog.py#L381-L412), [test_theory_geometry_contract.py:76-145](../../tests/test_theory_geometry_contract.py#L76-L145), [manifold-kernel.test.ts:420-501](../../openmausbot-src/shared/probe-manifold/manifold-kernel.test.ts#L420-L501) | 编译见证与单测直接锁死本机注册的四站点名及 `math-tutor` 实时节点/态射/方块数（`25 / 35 / 8`） | **硬编码违例** | 编译见证改用仓库内置自包含 fixture；外部实时站点巡检拆为可选联调脚本且只验结构不变量、不锁死具体计数 |
| **M-11** | [shared/plugin-context.ts:10-93](../../openmausbot-src/shared/plugin-context.ts#L10-L93) | 宿主共享契约内嵌 `PROBE_PLUGIN_ID`、`G1..G6`、`INTERACTION_LAW_STATUSES`、`ProbeTheoryGeometrySummary` 与 `ProbePluginContextEnvelope` | **应下沉至插件适配层** | `shared/plugin-context.ts` 仅留通用 `VersionedPluginEnvelope` 与 `omb.data` 兼容信封；Probe 与学说几何类型全部迁入 `plugins/omb-probe/` |
| **M-12** | [server/plugin-context.ts:85-92](../../openmausbot-src/server/plugin-context.ts#L85-L92), [L192-L214](../../openmausbot-src/server/plugin-context.ts#L192-L214), [L375-L716](../../openmausbot-src/server/plugin-context.ts#L375-L716), [L755-L761](../../openmausbot-src/server/plugin-context.ts#L755-L761) | 通用 XML 标签强制输出 `open_world/adopted`；宿主文件内嵌 342 行 Probe/学说几何解析渲染器并静态注册 | **应下沉至插件适配层** | 将 `open_world/adopted` 改为可选 `traits` 属性字典；`createProbePluginContextAdapter` 下沉至插件包并通过清单动态注册 |
| **M-13** | [server/mcp-registry.ts:634-672](../../openmausbot-src/server/mcp-registry.ts#L634-L672) | 宿主注册表内嵌 `PROBE_OBSERVE_OPERATIONS`、`PROBE_MUTATE_OPERATIONS` 与 `createProbeFunctorialPluginDescriptor` | **应下沉至插件适配层** | 从 `mcp-registry.ts` 移除 Probe 常量与工厂，改由通用加载器读取插件包 `plugin.manifest.json` 生成 `FunctorialPluginDescriptor` |
| **M-14** | [shared/data-surface.ts:6-55](../../openmausbot-src/shared/data-surface.ts#L6-L55) | `PluginSurfaceDescriptor` 锁死 `openWorld:true / adopted:false`，`PluginSurfaceOpenState` 必填 `site:string`，内嵌 `ProbeSurfaceReceipt` 与 `BUILTIN_PLUGIN_SURFACES` | **应下沉至插件适配层** | 泛化为通用 `PluginSurfaceDescriptor`、`scope?: Record<string, string>` 与 `PluginSurfaceReceipt`；Probe 描述符归入插件包 |
| **M-15** | [src/components/PluginContextPill.tsx:24-76](../../openmausbot-src/src/components/PluginContextPill.tsx#L24-L76), [L102](../../openmausbot-src/src/components/PluginContextPill.tsx#L102), [L237-L658](../../openmausbot-src/src/components/PluginContextPill.tsx#L237-L658), [Composer.tsx:621-624](../../openmausbot-src/src/components/Composer.tsx#L621-L624), [L800-L801](../../openmausbot-src/src/components/Composer.tsx#L800-L801) | 胶囊组件直连 `probe-manifold`，按单线程单插件存储，硬编码渲染 `site:target`、`doctrineFamily` 与 `lax_cofiber_gap` | **应下沉至插件适配层** | 宿主提纯为多插件 `(threadId, pluginId)` 胶囊栏与通用 `PluginPillViewModel`；领域徽标摘要由插件适配器投影提供 |
| **M-16** | [src/components/DataResultChip.tsx:5](../../openmausbot-src/src/components/DataResultChip.tsx#L5), [L9-L59](../../openmausbot-src/src/components/DataResultChip.tsx#L9-L59), [L67-L70](../../openmausbot-src/src/components/DataResultChip.tsx#L67-L70) | 寄生在 `DataResultChip` 上读取 `message.probeResult`，写死 `Probe` 跳转文案与 `site/target` 参数 | **应下沉至插件适配层** | 拆出通用 `PluginResultChip` 消费 `message.pluginReceipts`，按钮文案取插件 `surface.title` 并按 `surfaceId + scope` 跳转 |
| **M-17** | [shared/probe-manifold/*.ts](../../openmausbot-src/shared/probe-manifold/contracts.ts#L1-L350) & [src/components/ProbeManifoldDrawer.tsx](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L1-L245) | 4,794 行流形内核与 4,898 行 Probe 抽屉直接放入宿主 `openmausbot-src/`，且内核混合通用图布局与 `G1..G6`/`SQ-*`/`sheaf` 专用结构 | **应下沉至插件适配层** | 移出宿主仓库核心：拆为独立可复用图流形几何库（`@omb/manifold-layout`）与 `plugins/omb-probe/` 领域视图包 |
| **M-18** | [sketches.json:4-61](../../sketches.json#L4-L61), [.functorial/contributions.json:42](../../.functorial/contributions.json#L42), [registries/ports.json:1-17](../../registries/ports.json#L1-L17) | 单草图混写宿主通用规范与 Probe 领域对象，`.functorial` 中 `sketches` 未同步为空，未导出跨语言插件清单 | **应下沉至插件适配层** | 拆分为宿主端口草图与 `omb.probe` 插件草图，修复 `sync` 导出 `plugin.manifest.json` 供 TS 宿主直接加载 |
| **M-19** | [server/plugin-context.ts:57-64](../../openmausbot-src/server/plugin-context.ts#L57-L64), [L293-L373](../../openmausbot-src/server/plugin-context.ts#L293-L373), [shared/data-context.ts:34-51](../../openmausbot-src/shared/data-context.ts#L34-L51) | 单插件默认 4 KB / 总计 12 KB UTF-8 上下文预算上限，以及内置 `omb.data` 对旧 `dataContext`（100 KB SQL 草稿）的无损向后兼容适配器 | **合理默认兜底** | 保留作为宿主内置安全预算兜底（允许插件清单在总上限内声明更小配额）与存量 `Data` 面板兼容层 |
| **M-20** | [server/mcp-tool-schema.ts:84-262](../../openmausbot-src/server/mcp-tool-schema.ts#L84-L262), [server/mcp-gate.ts:224-472](../../openmausbot-src/server/mcp-gate.ts#L224-L472), [omb_plugins/probe/daemon.py:295-297](../../omb_plugins/probe/daemon.py#L295-L297) | 严格引擎 7 类受限 JSON Schema 关键字下沉、55 KB 会话工具共享预算、`127.0.0.1` 本地回环绑定默认主机（配合 CLI `--port 0` 动态端口能力） | **合理默认兜底** | 保持宿主安全门禁与回环隔离默认行为；仅将守护进程被宿主托管时的默认端口从固定 `17790` 改为 `0`（动态分配） |

---

## 五、一般化演进架构与 P0 / P1 / P2 去硬编码重构方案

### 5.1 目标架构：单一插件清单驱动宿主四通道自动装配

要真正兑现「新增一个全新领域插件（如代码依赖图 `omb.depgraph`、文献引用网 `omb.citations` 或工单状态机 `omb.tickets`），只需新增插件包声明与适配器，OpenMausBot 宿主源码零修改」，必须在 Python/外部插件构造源与 TypeScript 宿主之间补上**跨语言声明式清单 `plugin.manifest.json`（`omb.plugin-manifest.v1`）**，替代当前手工双写：

```mermaid
flowchart LR
  subgraph PluginPkg["独立插件包 plugins/<plugin-id>/（唯一新增写面）"]
    SPEC["PluginContributionSpec<br/>领域对象 · 操作态射 · 定律见证"]
    MAN["plugin.manifest.json<br/>(由 sync 机械导出)"]
    UI_ENTRY["前端面板模块 (lazy chunk)<br/>+ 胶囊摘要投影器"]
    SPEC -->|"机械导出"| MAN
  end

  subgraph HostCore["OpenMausBot 通用宿主底座（零插件名硬编码 · 零改动）"]
    LOADER["PluginHostLoader<br/>扫描已启用插件清单"]
    MCP_PIPE["L_MCP_HOST 五段管线<br/>权限窄化 + Full Schema + 严格净化"]
    CTX_PIPE["PluginContextRegistry<br/>通用 scopeKey + SHA-256 水位 + traits"]
    PROXY["/api/plugins/:pluginId/*<br/>同源鉴权反向代理 + 动态端口握手"]
    SURF_REG["PluginSurfaceRegistry<br/>PlacesRail 多图标槽 + 多插件胶囊栏"]
  end

  MAN --> LOADER
  LOADER --> MCP_PIPE
  LOADER --> CTX_PIPE
  LOADER --> PROXY
  UI_ENTRY --> SURF_REG
  MAN --> SURF_REG
```

在该结构下，宿主四个接合面的契约彻底剥离 Probe 与学说几何专有名词：
1. **工具挂载契约（`mcp` 段）**：由 `plugin.manifest.json` 声明 `serverName`、`command / args`、`readOnlyArg`、`observeOperations`、`mutateOperations`；宿主启动时由通用 `PluginHostLoader` 读取清单并调用 `mountBotFunctorialPlugins` 注入机器人会话。
2. **回合语境契约（`context` 段）**：宿主顶层信封收敛为纯结构字段 `{ format, pluginId, scopeKey, revisionSha256, lastSeenSha256?, draftNote?, promptBlock, traits?: Record<string, string | boolean> }`；`open_world=true` 与 `adopted=false` 作为 `omb.probe` 清单声明的插件级 `traits` 透传到 `<plugin-context>` 扩展属性中，不再强加给 `omb.data` 或其他插件。
3. **工作面与胶囊契约（`surfaces[]` + `PluginPillViewModel`）**：
   - `PluginSurfaceOpenState` 将 `site: string` 替换为通用路由字典 `scope?: Readonly<Record<string, string>>`（对 Probe 即 `{ site, target }`，对工单插件即 `{ board, ticketId }`，对代码依赖图即 `{ repo, module }`）；
   - `PluginContextPillBar` 按复合键 `${threadId}\0${pluginId}` 存储多插件活跃焦点，仅消费标准视图模型 `{ pluginId, surfaceId, icon, badge, title, subtitle?, tone?, draftNote?, revisionSha256, folded, previewText, scope }`；
   - `PluginResultChip` 统一消费 `message.pluginReceipts?: PluginSurfaceReceipt[]`，按 `receipt.surfaceId` 与 `receipt.scope` 打开对应工作面。
4. **守护服务代理契约（`daemon` 段）**：守护进程默认以 `--port 0` 启动并向受控运行时目录写入 `{ port, token, pid }` 握手文件；宿主在 `/api/plugins/:pluginId/*` 校验桌面/会话权限后注入内部 Bearer Token 转发 HTTP 与 SSE 流，彻底根除固定端口 `17790` 与 `Access-Control-Allow-Origin: *`。

---

### 5.2 分阶段去硬编码实施路线（P0 / P1 / P2）

#### P0 · 主干断路修复、本机路径清零与站点特判剥离（立即可做，零破坏性）

1. **打通两处主链路断路（消除“假通真断”）**
   - 在 [src/state/store.tsx](../../openmausbot-src/src/state/store.tsx#L663-L671) 的 `send` / `editMessage` Action 中正式加入 `pluginContexts?: PluginContextsMap`，并在 [L2341](../../openmausbot-src/src/state/store.tsx#L2341) 与 [L2378](../../openmausbot-src/src/state/store.tsx#L2378) 请求体序列化中补齐 `...(action.pluginContexts ? { pluginContexts: action.pluginContexts } : {})`；删除 [Composer.tsx](../../openmausbot-src/src/components/Composer.tsx#L125-L127) 的 `ComposerSendAction` 掩盖定义，并新增不 Mock `store.tsx` 的真实请求体断言测试。
   - 在 [server/index.ts](../../openmausbot-src/server/index.ts#L7424-L7565) 的 `startTurn` 中接入 `promptWithPluginContexts`（修复 `guarded` 与消息编辑分支丢失插件上下文）。
2. **清零全部 `/Users/wangyiliang/...` 硬编码路径**
   - 新增单点路径解析器 `omb_plugins/core/paths.py`（优先直接 `import concept_workbench` / `functorial_kit` $\to$ 读取环境变量 `CONCEPT_WORKBENCH_ROOT` / `FUNCTORIAL_KIT_ROOT` $\to$ 回退同级相对目录 `PROJECT_ROOT.parent / "concept-architecture-workbench"`），替换 [workbench_shape.py:20-25](../../omb_plugins/core/workbench_shape.py#L20-L25)、[plugin.py:30-34](../../omb_plugins/probe/plugin.py#L30-L34)、[catalog.py:16-25](../../catalog.py#L16-L25) 与 [test_theory_geometry_contract.py:24](../../tests/test_theory_geometry_contract.py#L24)。
   - 将 [omb-host-src-manifest.json:266](../../omb-host-src-manifest.json#L266) 与 [probe-manifest.json:367](../../probe-manifest.json#L367) 的 `roots.default` 改为相对路径 `"openmausbot-src"` 与 `"."`；移除 [build_probe_manifold_kernel.mjs:47-52](../../scripts/build_probe_manifold_kernel.mjs#L47-L52) 对 `/tmp/omb-*` 的扫描。
3. **清除具体站点名与补丁名硬编码特判**
   - 删除 [PlacesRail.tsx:430, 469](../../openmausbot-src/src/components/PlacesRail.tsx#L430)、[PluginsPanel.tsx:121](../../openmausbot-src/src/components/PluginsPanel.tsx#L121)、[ProbeManifoldDrawer.tsx:980](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L980) 与 [ui-suite/index.html:1126-1136, 3804](../../ui-suite/index.html#L1126-L1136) 中写死的 `"math-tutor"` / `"omb-host-src"`，统一改为未指定时自动选取当前快照首个已注册作用域。
   - 将 [ProbeManifoldDrawer.tsx:2692-2694](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L2692-L2694) 与 [ui-suite/index.html:2882, 3807](../../ui-suite/index.html#L2882) 的 `nextSite === "ipc-dev"` 特判替换为读取站点清单可选通用字段 `default_view`；删除 [ProbeManifoldDrawer.tsx:3052](../../openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L3052) 的 `.replace(/^PATCH-\d+\s*/, "")`。
   - 将 [catalog.py:381-412](../../catalog.py#L381-L412) 的实时 `math-tutor` 精确计数断言（`25 / 35 / 8`）替换为内置小型自包含 `theory-geometry/1` 测试夹具，解除工作台构建对外部仓库实时内容演进的脆弱锁死。

#### P1 · 宿主槽位全面去领域化与声明式插件注册表落地（达成“增插件零改宿主”）

1. **落地 `omb.plugin-manifest.v1` 导出与宿主动态装载器**
   - 扩展 `omb_plugins/core/plugin_functor.py` 从 `PluginContributionSpec` 一步生成 `plugins/omb-probe/plugin.manifest.json`；
   - 在宿主新增 `server/plugin-loader.ts`，扫描已启用插件清单自动完成 `mountBotFunctorialPlugins` 与 `PluginContextRegistry.register`，同步将 [server/mcp-registry.ts:634-672](../../openmausbot-src/server/mcp-registry.ts#L634-L672)、[shared/plugin-context.ts:10-88](../../openmausbot-src/shared/plugin-context.ts#L10-L88) 及 [server/plugin-context.ts:375-716](../../openmausbot-src/server/plugin-context.ts#L375-L716) 中的全部 Probe / 学说几何代码剥离下沉至 `plugins/omb-probe/`。
2. **重构前端 `PluginSurfaceRegistry`、多插件胶囊栏与通用回执卡**
   - 泛化 [shared/data-surface.ts](../../openmausbot-src/shared/data-surface.ts)（移除 `PROBE_*` 与必填 `site`，`open_world/adopted` 转入可选 `traits`）；
   - [PlacesRail.tsx](../../openmausbot-src/src/components/PlacesRail.tsx) 与 [PluginsPanel.tsx](../../openmausbot-src/src/components/PluginsPanel.tsx) 改为遍历 `PluginSurfaceRegistry` 渲染动态图标（按清单 `icon` 映射）与 `React.lazy` 面板，不再静态引用 `ProbeManifoldDrawer`；
   - [PluginContextPill.tsx](../../openmausbot-src/src/components/PluginContextPill.tsx) 剥离 `probe-manifold` 依赖与学说几何文案，改为多插件 `(threadId, pluginId)` 通用胶囊栏；[DataResultChip.tsx](../../openmausbot-src/src/components/DataResultChip.tsx) 抽离通用 `PluginResultChip`。
3. **新增第二插件零改动门禁测试（Dummy Heterogeneous Plugin Gate）**
   - 在测试套件中构造一个与拓扑/层论毫无关系的极简第二插件夹具（如 `omb.mock-tickets` 工单状态机：含 1 个观察工具、1 个变更工具、`ticketContext.v1` 语境信封与轻量列表面板），验证在不触碰任何宿主源码行的条件下，独立完成工具挂载、多插件并发胶囊注入与侧栏面板切换。

#### P2 · 图流形引擎分层外置、守护动态端口代理与工作台草图收口

1. **拆分并外置 `openmausbot-src/shared/probe-manifold/`**：将纯二维图/超图力场、OKLCH 调色与屏幕空间防叠字视距提炼为领域无关布局包，将 `G1..G6` 算子力表、`SQ-*` 方块律、`context_sheaf` 与 `probe-site/1` 数据契约迁回 `plugins/omb-probe/`，使代码依赖图或文献引用网插件可直接复用底层布局核而不被迫携带学说几何概念。
2. **宿主 `/api/plugins/:pluginId/*` 鉴权代理与动态端口托管**：由 Koda 守护托管模块按需拉起插件子服务（`--port 0` + 随机内部令牌），前端统一请求同源 `/api/plugins/omb.probe/*`，关闭裸端口 `17790` 的 `CORS: *`。
3. **对齐根目录工作台注册表**：将 [sketches.json](../../sketches.json) 拆分为宿主通用函子草图与 `omb.probe` 领域实例草图，并修复 [.functorial/contributions.json](../../.functorial/contributions.json) 的 `sketches` 同步闭环。

---

## 六、审核执行核验与未验证边界声明

- **已完成的只读实证核查**：
  1. 完整逐行审计了 `patches/01-openmausbot-tracked-wave21-isolated.patch` 涉及的全部 15 个宿主跟踪文件及新增模块（`shared/plugin-context.ts`、`server/plugin-context.ts`、`src/components/PluginContextPill.tsx`、`src/components/ProbeManifoldDrawer.tsx`、`shared/probe-manifold/*.ts`），并交叉核对了未在补丁包内的 `src/state/store.tsx` 与 `server/index.ts` 真实接线点；
  2. 全量扫描并逐一定位了 `omb_plugins/`、`functorial-kit.json`、`registries/`、`.functorial/`、`sketches.json`、`catalog.py`、`PATCHSET_LEDGER.md`、`omb-host-src-manifest.json`、`probe-manifest.json`、`scripts/` 与 `ui-suite/index.html` 中的绝对路径、端口号、站点名及领域字段；
  3. 核验工作树状态：除新增本只读报告 `docs/runtime-reviews/wave22-generality-tuowei.md` 外，仓库源码、`patches/`、`/Applications/OpenMausBot.app` 与 `~/.openmausbot` 均保持 100% 未改动。
- **未执行 / 留待后续改造波次验证的边界**：
  - 本次任务为严格只读架构审核，未对上述发现的 `store.tsx` 序列化断路、`server/index.ts` 路由缺失及硬编码项实施代码修改，亦未启动新的守护进程或修改运行态配置；相关重构与「第二异构插件零改宿主门禁测试」需在获批进入实施波次后执行端到端回归验收。
