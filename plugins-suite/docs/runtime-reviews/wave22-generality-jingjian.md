# Wave 2.2 框架一般性与硬编码专项审核报告（单源计算内核与双端 UI 渲染层）

- **审核角色**：精简（优化与简化专员）
- **审核时间**：2026-11-30
- **审核范围**：`openmausbot-src/shared/probe-manifold/{contracts,oklch,physics,geometry,index}.ts`、`openmausbot-src/src/components/ProbeManifoldDrawer.tsx`、`ui-suite/index.html`、`scripts/build_probe_manifold_kernel.mjs`（严格只读，未修改任何源码，未触碰 `/Applications/OpenMausBot.app` 与 `~/.openmausbot`）

---

## 一、总体定性结论与陌生通用 DAG 实测

**核心判定**：当前框架在**数学引擎层**（Velocity Verlet 力学、OKLCH 感知色域引擎、拉普拉斯—杨凹膜几何、法向 1D 样条、屏幕空间防碰撞标签预算）具备良好的普适性，但在**契约层、分类器层与双端 UI 层**存在**重度领域硬编码（将“数学学说几何 + Probe 开发进度树”的具体内容写死进了通用流形内核与视图壳）**。

### 陌生通用有向图零改动实测（Node `vm` 加载现役 `probe-manifold-kernel.js`）

| 测试输入 | `nodes` / `edges` 结构 | 实测结果 | 失效原因（精确行号） |
| --- | --- | --- | --- |
| **标准通用 DAG**（`supply-chain-demo`） | `nodes: [{id, label, group, metrics}]`<br>`edges: [{source, target, kind: "feeds"}]` | `edgeCount = 0`，`arcsCount = 0`（**所有边静默丢失**）；`displayTitle = ""`（**所有标题空白**）；被误贴 `分叉汇流流形 · 语境粘合域` | `physics.ts:696, 302` 硬编码只读 `e.from/e.to`；`physics.ts:117` 只读 `node.title`；`contracts.ts:432` 硬编码领域回退标签 |
| **最小适配 DAG**（仅改键名） | `nodes: [{id, title, status: "healthy"\|"degraded"}]`<br>`edges: [{from, to, kind: "streams_to"}]` | 布局与弧线可运行，但 `status` 全部退化为 `planned`（`spotlight` 预设失灵）；`group` 不成簇；`metrics` 无法着色；着色面板仍暴露 `截断阶次 / 学说族` 两个空维度 | `contracts.ts:1104-1109` 硬编码 6 个状态名；`contracts.ts:438` 写死 4 项 `ColorEncodingMode` |

---

## 二、维度一：领域本体与状态/类型枚举硬编码矩阵（`shared/probe-manifold/`）

| 编号 | 位置（文件:行号） | 硬编码内容 | 分类定性 | 抽离方向 |
| --- | --- | --- | --- | --- |
| **G-01** | `contracts.ts:72-73, 284-386` | 写死 6 个范畴几何算子 `G1`–`G6`（`OPERATOR_FORCE_TABLE`、`OPERATOR_GRAMMAR_SPEC` 含中文名 `解截断提升 / 反射局部化·层化 / 稳定化·线性化 / 语法—语义伴随 / 莫里塔换景桥`）与 3 类 2-胞腔相容律 `strict_commuting / invertible_mate / lax_cofiber_gap`（含 `Beck–Chevalley`） | **硬编码违例** | 抽离为泛型 `EdgeStyleSpec` / `CellLawSpec` 注册表；`G1`–`G6` 与方块律下沉至 `ProbeTheoryPack` 预设包 |
| **G-02** | `contracts.ts:402-416` | `classifyTruncationBadge()` 内置高阶范畴专有正则：`bicategorical_right_dualizable`、`lax_monoidal_span_rep`、`segal\|hott`、`poset\|prop_minus1` 及中文文案 `0-截断 · 离散 hom` | **硬编码违例** | 改为通用 `NodeBadgeClassifier` 插件钩子；内核仅消费 `{tier, glyph, ringDash, doubleRing}` 视觉规范 |
| **G-03** | `contracts.ts:418-433` | `detectManifoldRegime()` 硬编码 5 类 Probe 专有制式与 Schema 字面量：`theory-geometry/1`、`relative-development-tree/1`、`site.kind === "knowledge"`、`cech-cover`、`pullback-horizon` | **硬编码违例** | 内核只区分**结构拓扑模式**（`directed-graph` / `hypergraph-cover`），领域制式名由外部 `DomainAdapter` 提供 |
| **G-04** | `contracts.ts:1104-1109`<br>`geometry.ts:1130` | 硬编码业务状态集合：`complete / completed / mastered / solid`（归类已掌握）、`in_progress / familiar`（归类前沿）；其余一切未知状态被强制归入 `planned` | **硬编码违例** | 改为泛型 `node.stratum?: "frontier" \| "active" \| "settled" \| "context"` 或由适配器映射状态 → 显著层级 |
| **G-05** | `contracts.ts:44`<br>`physics.ts:296-305, 717`<br>`geometry.ts:794` | 边类型硬编码 `requires / extends / precedes / enhances / contrasts`，且在因果锥与方向流中特判 `kind !== "contrasts"` | **应抽离为 Schema 配置** | 边结构改为通用属性 `{directed: boolean, weight: number, styleKey?: string}`，`contrasts` 映射为 `directed: false` |
| **G-06** | `contracts.ts:438`<br>`oklch.ts:309-312, 460-494` | `ColorEncodingMode` 写死 `"status" \| "truncation" \| "doctrine" \| "potential"`；`ChromaticPalette` 直接内嵌 `operators(G1..G6)`、`laws`、`truncationByClass/Tier` | **应抽离为 Domain Adapter** | `oklch.ts` 保留纯感知调色盘（`sem` / `categorical` / `continuous(0..1)` / `openSetStyle`）；具体维度映射交由 Adapter |
| **G-07** | `physics.ts:810, 879, 955` | 物理建模内硬编码中文与特定编号正则：`/^模块\s*\S+\s*[：:]\s*/`（标题清洗）、`/CE-\d+/g`（反例障碍计数强化斥力）、`${loc.seedCount}锚`（中文副标后缀） | **硬编码违例** | 彻底移出物理内核：`ceCount` 泛化为 `cell.tensionBoost?: number`，标签清洗与副标格式化交给视图适配器 |
| **G-08** | `contracts.ts:7-9, 212-227`<br>`geometry.ts:826-1001` | `PROBE_CONTEXT_FORMAT`、`extractNodeTheoryGeometryContext`、`formatProbeTurnContext` 将 OpenMausBot Probe 对话上下文格式（含 `open_world / adopted / Doctrine Geometry`）耦合在 `geometry.ts` 中 | **应抽离为 Domain Adapter** | 拆出 `geometry.ts`（使其成为纯 2D 几何库），迁入 `probe-domain-adapter.ts` |
| **G-09** | `physics.ts:117, 302, 696` | 输入模型只接受 `node.title` 与 `edge.from/to`，不支持通用图标准字段 `label` / `source/target` / `group` | **应抽离为 Domain Adapter** | 定义极简 `GenericGraphInput`（`id, label, groups?, stratum?, weight?` + `source, target, directed?, kind?`），并提供 `adaptProbeSiteToGraph()` |

---

## 三、维度二：样本过拟合与魔法常数核查矩阵

| 位置（文件:行号） | 常数 / 公式 | 分类定性 | 核查结论与建议 |
| --- | --- | --- | --- |
| `physics.ts:41-49` | `REFERENCE_BOND_LENGTH_PX = 196`、`STERIC_CS/CW/EPS0/EPS1/SIGMA_W/CL` | **合理尺度无关默认值** | 物理排斥势无量纲核与基准键长，跨 $N$ 稳定；允许通过可选 `PhysicsTuning` 覆写即可 |
| `physics.ts:74-82` | `estimateGlyphUnits`（`cp > 0x2e7f ? 2 : 1`） | **合理尺度无关默认值** | 近似 CJK 全角/ASCII 半角宽度，零 DOM 依赖下兼顾中英文；但对纯拉丁长词略偏宽（`0.55` 系数），可留 `charWidthPx` 配置槽 |
| `physics.ts:111-115, 131-132` | `isDense = nCount > 36`、截断长度 `(isDense ? 12 : 15)`、最小半宽 `72`、固定高 `29/34/35` | **样本过拟合（中危）** | 明显贴合当前 `math-tutor` ($N=25 \le 36$) 与 `ipc-dev` ($N=91 > 36$) 的中文短标题长度；遇英文长标题（如 24 字符）会被粗暴截断，应改为按**像素宽度上限**（`maxLabelWidthPx`）而非字数截断 |
| `contracts.ts:429` | `(site.nodes?.length ?? 0) > 30` 触发 `pullback-horizon` | **硬编码违例 / 样本过拟合** | 仅因 `math-tutor=25`、`ipc-dev=91` 而划在 30；陌生 35 节点图会被错误切进制式 |
| `physics.ts:158-160, 1064, 1132, 1152, 1156, 1248` | `exp(-N/26)`、`1+N/18`、`1+|C|/7`、`1+N/16`、`exp(-N/28)`、`exp(-N/30)` | **合理尺度无关默认值（含轻度经验拟合）** | 本质是平滑渐近重整化（小 $N$ 扇形展开、大 $N$ 趋近 $2\pi$ 与 $1/\sqrt{N}$ 衰减），物理动机合理，但 6 个相近特征尺度（16/18/26/28/30）显得碎片化，建议统一收拢为 2 个无量纲尺度常数 |
| `geometry.ts:238` | `fillScale = sqrt(26000 / area)` | **样本过拟合（低危）** | 依赖 `REFERENCE_BOND_LENGTH_PX = 196` 的像素面积基准（$\approx 0.68 \ell_{\text{ref}}^2$），应改为相对 $\ell_0^2$ 无量纲化 |
| `geometry.ts:1235, 1360, 1367` | `N > 16`、`nodeCount > 36`（`0.88` vs `0.82`）、`overviewScale < 0.70 && nodeCount > 28` | **样本过拟合（中危）** | 相机自动切换 `readable` 应纯由**屏幕空间可读性判据**（如 `overviewScale < minReadableScale` 或 `culledRatio > 0.35`）决定，无需硬编码 `N > 28` / `N > 36` |
| `contracts.ts:558-561` | `DONE_SPOT_A = 2.10307121` 等 8 位小数拟合常数 | **样本过拟合（低危）** | 针对 4 层固定 Probe 状态曲线拟合而来；若改为通用 `stratum` 权重函数，简洁指数 $e^{-2\psi}$ 即可无需 8 位魔法数 |

---

## 四、维度三：双端 UI 渲染层与构建脚本硬编码核查

| 位置（文件:行号） | 硬编码内容 | 分类定性 | 影响与改造方向 |
| --- | --- | --- | --- |
| `ProbeManifoldDrawer.tsx:980, 2692-2694`<br>`ui-suite/index.html:1126, 1136, 2882, 3804, 3807` | **直接写死具体站点名与节点 ID**：默认站点 `"math-tutor"` / `"omb-host-src"`、默认钉选节点 `"L_MCP_HOST"`、以及针对 `"ipc-dev"` 自动切 `"view:P0"` 的特判分支 | **硬编码违例（严重）** | 彻底删除站点/节点/视图名特判；由后端/图谱元数据提供 `default_site`、`default_lens`、`default_focus` |
| `ProbeManifoldDrawer.tsx:4537, 4683-4685, 4762`<br>`ui-suite/index.html:1435-1436, 1523, 2513, 2667-2689` | 详情面板直接写死业务字段模板：`done_when`、`classical_prototype`、`formal_anchors`、`obstruction_invariant`、`diagnostic_solidity_detail.node_profiles[].depths`、`context_sheaf_items.patches`、`reused_inputs` | **硬编码违例** | 详情面板改为 **Schema / Facet 声明式渲染**（读取 `node.sections: [{label, kind: "text"\|"badges"\|"kv"\|"links", value}]`），陌生图谱零改动即可渲染 `metrics` / `attributes` |
| `ui-suite/index.html:1254, 1463, 1495` | `counterexampleRefs()` 硬编码 `/CE-\d+/g` 障碍芯片提取 | **硬编码违例** | 改为通用 `annotations / badges` 字段，由数据源产生 |
| `ProbeManifoldDrawer.tsx:722, 1235-1254`<br>`ui-suite/index.html:1581-1595, 1642` | 透镜筛选器写死 `view:` / `target:` / `cov:` 前缀及 `reused_inputs` 统计文案 | **应抽离为 Schema 配置** | 抽象为通用 `FacetFilter`（任意分组/子图列表 `{id, label, nodeIds, contextIds?}`） |
| `ProbeManifoldDrawer.tsx:274-460`<br>`ui-suite/index.html:889-930` | 两端双写同一套重度领域化中文参数文案（`算子刚度`、`簇胞内聚`、`悉数度`、`前沿聚光`、`截断阶次`、`学说族`、`复用基底`） | **应抽离为 Domain Adapter** | 通用壳使用中性交互术语（`布局密度 / 连线张力 / 分组内聚 / 标签详略 / 焦点突出 / 着色维度`），领域包可按需覆写标签字典 |
| `scripts/build_probe_manifold_kernel.mjs:25-27, 78` | 写死单仓路径与全局名 `window.ProbeManifoldKernel` | **合理默认值（可参数化）** | 支持 CLI `--entry / --out / --global-name` 即可复用为通用内核构建器 |

---

## 五、维度四：P0 / P1 / P2 一般化演进与分层方案

推荐将系统彻底拆分为**三层解耦结构**（保持对现有 Probe 站点 100% 向后兼容）：

1. **Layer 0 · 通用图谱流形内核（`GraphManifoldCore`）**：零领域词、零中文业务文案、零 `G1`–`G6` / `status` / `CE-` 正则；仅处理 `GenericGraph { nodes, edges, groups?, hyperedges?, cells? }`、无量纲物理布局、OKLCH 感知色板、1D 弧样条、凹膜/凸包几何、屏幕空间防碰撞标签与自适应可读相机。
2. **Layer 1 · 声明式通用视图壳（`ManifoldStudioShell`）**：消费 `GenericGraph + VisualTheme + FacetSchema`，支持任意分组透镜、任意动态着色维度（离散分类 / 连续数值 `metrics`）、Schema 驱动详情抽屉与中性交互参数面板。
3. **Layer 2 · Probe / 概念工作台领域预设包（`ProbeDomainPack`）**：完整承接 `adaptProbeSiteToGraph()`、`G1`–`G6` 算子表、`SQUARE_LAW_SPEC`、`classifyTruncationBadge`、`CE-\d+` 障碍解析、`diagnostic_solidity_detail` 深度条、`formatProbeTurnContext` 与中文学术标签字典。

### 分阶段改造路线

- **P0（立即可解耦，消除最严重硬编码违例）**：
  1. 清除 `ProbeManifoldDrawer.tsx` 与 `ui-suite/index.html` 中所有具体站点名/节点名特判（`math-tutor` / `ipc-dev` / `omb-host-src` / `L_MCP_HOST` / `view:P0`），改由元数据 `default_site / default_lens / default_focus` 驱动。
  2. 在 `physics.ts` / `geometry.ts` 入口增加轻量 `normalizeGraphInput()`：兼容 `node.label ?? node.title`、`edge.source ?? edge.from`、`edge.target ?? edge.to`、`node.group` 自动成簇，让陌生标准 DAG **零改动即可正确布局与渲染边/标题**。
  3. 从 `physics.ts` 移除 `/^模块\s*\S+\s*[：:]\s*/`、`/CE-\d+/g`、`${loc.seedCount}锚` 与 `contracts.ts:429` 的 `N > 30` 制式硬判。
- **P1（内核与领域预设包物理分层）**：
  1. 将 `G1`–`G6`、`SQUARE_LAW_SPEC`、`classifyTruncationBadge`、`detectManifoldRegime`、`computeStratifiedNodeOpacity`（6 状态硬编码）及 `formatProbeTurnContext` 迁出通用内核至 `probe-domain-pack.ts`，内核改由泛型 `StyleRegistry` 与 `stratum` 驱动。
  2. `ColorEncodingMode` 升级为开放字符串维度 + 动态 `ColorDimensionSpec`（支持任意 `node.metrics[k]` 连续着色与 `node.group` 分类着色），不再写死 4 个枚举。
  3. 详情面板改为声明式 `sections` / `badges` 渲染，相机自动切换改为纯屏幕可读性判据（去除 `N > 28` / `N > 36` 经验阈值），标题截断改为像素宽度上限。
- **P2（构建器与国际化/主题完善）**：
  1. `build_probe_manifold_kernel.mjs` 参数化入口与全局变量名，支持独立导出纯 `GraphManifoldCore` 与带 `ProbeDomainPack` 的完整包。
  2. 统一两端 UI 参数标签字典为单一配置源，默认使用中性现代交互术语，按领域包按需注入学术/业务别名。

---

## 六、已做核验与未核验项

- **已做**：全量扫描上述 8 个核心文件的硬编码模式并定位精确行号；使用 Node `vm` 加载现役 `ui-suite/probe-manifold-kernel.js` 对标准陌生 DAG 与最小适配 DAG 执行零改动实测；核对所有物理/相机魔法常数的尺度性质。
- **未核验**：本次为严格只读审核，未改动任何代码，未验证拆分为 `GraphManifoldCore + ProbeDomainPack` 后的实际打包体积变化与 420 项 Vitest / 83 项前端冒烟回归结果。
