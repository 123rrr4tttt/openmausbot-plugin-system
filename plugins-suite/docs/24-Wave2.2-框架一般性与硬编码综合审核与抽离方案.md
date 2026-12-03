# Wave 2.2 专项综合审核报告：框架一般性、硬编码清查与去耦合演进方案

- **统筹汇总**：Nimbus（综合 `@拓维` 宿主架构、`@枢接` 后端内核与协议、`@精简` 计算内核与双端 UI 三路严格只读审核）
- **审核时间**：2026-11-30（Asia/Shanghai）
- **审核边界**：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins`（严格只读，零源码改动，未触碰本机 `/Applications/OpenMausBot.app` 与 `~/.openmausbot`）
- **关联文档**：
  - 界面极简与后端提效综合方案：[23-Wave2.2-极简现代界面与后端提效综合审核与执行方案.md](./23-Wave2.2-极简现代界面与后端提效综合审核与执行方案.md)
  - 分项审核证据：[拓维（宿主与扩展边界）](./runtime-reviews/wave22-generality-tuowei.md) · [枢接（后端内核与协议）](./runtime-reviews/wave22-generality-shujie.md) · [精简（计算内核与双端 UI）](./runtime-reviews/wave22-generality-jingjian.md)

---

## 一、总体裁定：底层引擎通用、上层外壳单插件化、领域内容四层焊死

三路交叉只读审计给出一致结论：**当前系统并非没有通用底座，而是将「通用能力」与「Probe + 数学学说几何具体内容」混写在了宿主接线、传输层、协议信封与渲染壳之中**。

1. **已具备跨领域普遍性的底座（无需推翻）**
   - **元模型与工具门禁**：`omb_plugins/core/plugin_functor.py`（仅 `PluginResult` 顶层残留 `open_world`/`adopted`）、宿主五段式 MCP 门禁与 Schema 净化（`server/mcp-tool-schema.ts`、`server/mcp-gate.ts`）、多插件上下文注册表与水位折叠引擎（`PluginContextRegistry`、`PluginContextWatermarks`）。
   - **纯数学与几何引擎**：Velocity Verlet 力学、OKLCH 感知调色、凹膜/1D 弧样条几何及屏幕空间防碰撞标签预算算法本身无领域绑定。
2. **破坏框架一般性的四大结构性问题**
   - **单插件伪装成宿主框架，且存在两处主干断路**：当前若接入**第二个异构领域插件**（如代码依赖图或工单状态机），必须修改 `openmausbot-src/` 宿主源码 **12 个文件、24 处位置**；同时暴露两处因测试 Mock 漏检的真实断路：`src/state/store.tsx` 发送/编辑消息时未序列化 `action.pluginContexts` 导致静默丢弃；`server/index.ts` 的 `startTurn` 仍调用旧 `promptWithDataContext`（`guarded` 与编辑路径丢失插件上下文），且生产代码中 `mountBotFunctorialPlugins` 调用数为 `0`、缺失 `/api/plugins/:id/*` 代理路由，迫使抽屉先触发 `/api/probe` 404 再跨源裸连硬编码端口 `17790`（`CORS: *`）。
   - **本机绝对路径与具体站点魔数锁死**：目标 Python 模块 `os.environ` 命中数为 `0`，存在 **7 处 `/Users/wangyiliang/...` 硬编码**（含位于 `core/` 的 `workbench_shape.py` 顶层无条件导入外部仓库）；双端 UI 硬编码 `"math-tutor"`、`"omb-host-src"`、`"L_MCP_HOST"`、`"ipc-dev" → "view:P0"` 与 `^PATCH-\d+` 标题正则；`catalog.py:381-412` 编译见证锁死本机实时 `math-tutor` 计数（`25 / 35 / 8 / M5.1 / SQ-04-MIN-3FF`）及固定 `8` 工具数。
   - **特定领域本体跨四层双写镜像**：`theory-geometry/1`（`doctrine_family`、`truncation_regime`、`G1`–`G6`、`SQ-*`、`lax_cofiber_gap`、`obstruction_invariant`、Morita 桥）与 `open_world`/`adopted` 同步焊死在 Python Sidecar 监听、8 个 MCP 工具 Schema、`F_Context`/`F_UI` 快照、宿主 TS（`server/plugin-context.ts` 内嵌 342 行、`shared/plugin-context.ts`、`PluginContextPill.tsx`）、流形内核及双端详情面板中；`.functorial/contributions.json` 的 `sketches` 为空，宿主未消费清单而是手工双写。
   - **陌生通用图谱实测失效 + 样本过拟合阈值**：将标准 DAG（`nodes: [{id, label, group, metrics}]` + `edges: [{source, target, kind}]`）零改动喂入现役 `probe-manifold-kernel.js`，实测**全部边静默丢失（`edgeCount=0`）、标题全空**，并被误贴 `分叉汇流流形 · 语境粘合域`；另含 `N > 28 / 30 / 36`、12/15 字符截断等贴合现有 4 站点的经验阈值。

> **顺带检出契约缺陷**：`omb_plugins/probe/plugin.py:750` 处理器读取 `args.get("note")`，但 `additionalProperties: False` 的 Schema（`L1440-1491`）未声明 `note`，传入即被门禁拒收；且描述 `completed` 与清单 `complete` 存在词汇漂移。

---

## 二、全栈硬编码去重分级矩阵

| 类别 | 核心命中位置（精确定位） | 写死内容与实际危害 | 定性 | 优先级 |
| :--- | :--- | :--- | :---: | :---: |
| **主干断路** | `openmausbot-src/src/state/store.tsx:663-671, 2339-2342`<br>`openmausbot-src/server/index.ts:7424-7565` | `POST /messages` 漏序列化 `pluginContexts`；`startTurn` 仅调 `promptWithDataContext`；零调用 `mountBotFunctorialPlugins`；缺 `/api/plugins/:id/*` 代理 | 硬编码违例（断路） | **P0** |
| **本机路径** | `omb_plugins/core/workbench_shape.py:20-48`<br>`omb_plugins/probe/plugin.py:30-34`、`catalog.py:16-25`<br>`probe-manifest.json:367`、`omb-host-src-manifest.json:266`<br>`scripts/build_probe_manifold_kernel.mjs:47-52` | 7 处 `/Users/wangyiliang/...` 绝对路径（0 环境变量覆盖）；`core/` 顶层无条件导入外部仓库；构建器扫描 `/tmp/omb-*` | 硬编码违例 | **P0** |
| **站点/计数特判** | `PlacesRail.tsx:430, 469`、`PluginsPanel.tsx:121`<br>`ProbeManifoldDrawer.tsx:980, 2692-2694, 3052`<br>`ui-suite/index.html:1126, 1136, 2882, 3804-3807`<br>`catalog.py:114, 381-412` | 写死 `"math-tutor"` / `"omb-host-src"` / `"L_MCP_HOST"` / `"ipc-dev"→"view:P0"` / `^PATCH-\d+`；编译见证绑死实时站点 `25/35/8` 与固定 `8` 工具 | 硬编码违例 | **P0** |
| **输入模型与业务正则** | `shared/probe-manifold/physics.ts:117, 302, 696, 810, 879, 955`<br>`shared/probe-manifold/contracts.ts:429, 1104-1109` | 仅认 `title` 与 `from/to` 致标准 DAG 丢边；内嵌 `/^模块\s*\S+/`、`/CE-\d+/g`、`${seedCount}锚`、`N>30` 制式硬判与 6 状态枚举 | 硬编码违例 | **P0** |
| **单插件宿主壳** | `PlacesRail.tsx:512-604`、`PluginsPanel.tsx:114-126`<br>`PluginContextPill.tsx:24-658`、`DataResultChip.tsx:9-70`<br>`server/mcp-registry.ts:634-672`、`shared/data-surface.ts:6-55`<br>`omb_plugins/probe/{mcp_entry.py, daemon.py}` | 宿主 12 文件写死 `omb.probe`、固定 `17790` 端口与单线程单胶囊；缺少通用 `omb_plugins/host/` MCP 桥与 HTTP/SSE 宿主 | 应抽离为通用宿主 | **P1** |
| **领域本体四层焊死** | `omb_plugins/probe/plugin.py:84-140, 220-705, 879-1127, 1135-1543`<br>`openmausbot-src/server/plugin-context.ts:85-92, 375-761`<br>`shared/plugin-context.ts:10-93`、`shared/probe-manifold/*`<br>`ProbeManifoldDrawer.tsx` & `ui-suite/index.html` 详情模板 | `G1`–`G6`、`SQ-*`、`doctrine_family`、`open_world`/`adopted`、4 项固定着色维度与 `done_when` 详情模板跨前后端双写 | 应下沉至 Facet / Pack | **P1–P2** |
| **样本过拟合阈值** | `physics.ts:111-115`、`geometry.ts:238, 1235, 1360, 1367`<br>`contracts.ts:558-561` | 依赖 `N>28 / N>36` 与 12/15 字符截断；8 位小数拟合常数；6 个零散尺度常数（16/18/26/28/30） | 应改无量纲/像素判据 | **P2** |
| **合理默认兜底** | `plugin_functor.py` 预算/Schema 净化、`mcp-tool-schema.ts`、`mcp-gate.ts`、`registries/*`、仓库自身实例数据 | 安全预算（4 KB/12 KB/55 KB）、严格引擎 7 类 Schema 降级、`127.0.0.1` 回环默认与仓库自身站点清单 | 合理保留 | — |

---

## 三、目标解耦架构：单一清单驱动、三层物理分离

```mermaid
flowchart LR
  subgraph L0["通用底座（零具体领域词 · 零特定站点名）"]
    CORE_PY["omb_plugins/core + host<br/>PluginContributionSpec · Registry · MCP/HTTP 宿主"]
    CORE_HOST["OpenMausBot 通用宿主<br/>PluginHostLoader · PluginSurfaceRegistry<br/>多插件胶囊栏 · /api/plugins/:id/* 鉴权代理"]
    CORE_MATH["GraphManifoldCore<br/>GenericGraph · 力学/OKLCH/几何/屏幕防碰撞"]
  end

  subgraph L1["声明式契约桥（机械派生 · 零手工双写）"]
    MAN["plugin.manifest.json<br/>(omb.plugin-manifest.v1)"]
    ENV["通用信封<br/>omb.plugin-context.v1（含可选 traits）<br/>omb.plugin.snapshot.v2（core + facets）"]
  end

  subgraph L2["独立插件与领域包（新增插件唯一写面）"]
    PROBE["plugins/omb-probe/<br/>SiteBackendPort · ProbeDomainPack<br/>SiteFacetAdapter（theory-geometry / context-sheaf / solidity）"]
    OTHER["任意新插件（如 omb.depgraph / omb.tickets）<br/>宿主源码零改动直接接入"]
  end

  PROBE --> MAN --> CORE_HOST
  OTHER --> MAN
  CORE_PY --> ENV --> CORE_HOST
  CORE_MATH --> PROBE
  CORE_MATH --> OTHER
```

核心解耦边界：
1. **宿主与插件解耦**：由 `PluginContributionSpec` 机械导出 `plugin.manifest.json`，宿主启动期通过 `PluginHostLoader` 自动挂载 MCP 工具、上下文适配器、侧栏工作面与 `/api/plugins/:id/*` 动态端口（`--port 0` + 内部 Bearer Token）鉴权代理；`open_world`/`adopted` 退为插件级可选 `traits`，`PluginSurfaceOpenState` 用通用 `scope: Record<string, string>` 替代 `site: string`。
2. **容器与领域解耦**：`omb_plugins/probe/` 通过 `SiteBackendPort` 隔离 `probe_site` 静态直连，将 `theory-geometry/1`、`context-sheaf/1`、`diagnostic-solidity` 降级为可插拔 `SiteFacetAdapter`；流形核拆分为纯 `GraphManifoldCore` 与 `ProbeDomainPack`，前端详情面板改为消费声明式 `sections` / `badges`，着色维度升级为开放分类/连续 `metrics`。

---

## 四、与 `docs/23` 合并后的 Wave 2.2 统一执行波次（避免重复施工）

为避免在界面精简、性能优化与去硬编码之间反复改动同一批文件，建议将 `docs/23` 与本报告合并为三波连续推进（全程严守 `isolated-verified`，不触碰 `/Applications/OpenMausBot.app`）：

1. **Phase A · 止血提速 + 硬编码清零 + 断路修复（零破坏性，先拿最大收益）**
   - **宿主断路与路径清零**（`@拓维` / `@枢接`）：补齐 `store.tsx` 请求体 `pluginContexts` 与 `server/index.ts` 的 `promptWithPluginContexts`；新增统一路径解析清零 7 处 `/Users/wangyiliang/...`；将 `workbench_shape.py` 移出 `core/`；解除 `catalog.py` 实时站点 `25/35/8` 魔数锁死并修复 `note` Schema 漂移；清除双端 UI 的 `"math-tutor"` / `"ipc-dev"` / `"omb-host-src"` / `"L_MCP_HOST"` / `^PATCH-\d+` 特判。
   - **后端减负与内核/前端止血**（`@Koda` / `@精简` / `@绘境`）：落地 `daemon.py` 空闲退避与按需落盘、删 `theory_geometry` 双写与 32.7% 死字段、强 `ETag/304` + `gzip` + 零拷贝 + MCP 单例缓存；内核 Verlet 算力砍半、消二次退火、`--minify`、入口 `normalizeGraphInput()` 兼容标准 DAG（去业务正则）；修复 `PlacesRail` key 重建、Pan/Zoom `ref` 直驱与 `rAF` 整树重绘。
2. **Phase B · 极简现代界面 + 通用插件宿主落地（达成「增插件零改宿主」）**
   - **通用宿主与清单派生**（`@拓维` / `@枢接` / `@Koda`）：落地 `plugin.manifest.json` 导出、`omb_plugins/host/{registry,mcp_server,http_daemon}.py`、宿主 `PluginHostLoader` / `PluginSurfaceRegistry` / 多插件 `(threadId, pluginId)` 胶囊栏 / 通用 `PluginResultChip` 及 `/api/plugins/:id/*` 动态端口鉴权代理。
   - **极简现代工作流与声明式渲染**（`@观象` / `@绘境`）：落地顶栏 6 项收敛、去术语与 `?dev=1` 开发者模式、「待处理」透镜 + 空态概览 + ⌘K 命令面板 + 可点击文件/依赖、胶囊精简、4,898 行 Drawer 模块拆解及 Schema 声明式详情面板。
   - **一般性硬门禁**（`@合契`）：新增「第二异构插件（极简工单/依赖图）宿主零改动门禁测试」与陌生标准 DAG 零改动渲染测试。
3. **Phase C · 领域本体下沉 Facet / Pack + 大基数热启动 + 封板收验**
   - **彻底分层**（`@枢接` / `@精简`）：落地 `SiteBackendPort` 与可插拔 `SiteFacetAdapter`；流形核物理拆分为 `GraphManifoldCore` + `ProbeDomainPack`（开放动态着色、像素截断与纯屏幕可读相机判据、大基数均匀网格与后端 `layout_cache` 热启动）；对齐根目录 `sketches.json` 与 `.functorial/contributions.json`。
   - **封板收验**（`@合契`）：适配 `?dev=1` 冒烟，全量验证 Vitest、Python 契约、`omb-host-src` 0 陈旧观测与 `patches/` 隔离归档，保持 `isolated-verified` 封板闭环。
