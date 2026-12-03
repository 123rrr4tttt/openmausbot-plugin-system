# Wave 2.2 框架一般性与硬编码专项审核报告（后端插件内核、上下文协议与数据模型）

- **审核人**：枢接（OpenMausBot 插件内核与上下文协议专员）
- **审核时间**：2026-11-30
- **审核方式**：严格只读源码审查（未修改任何代码，未触碰 `/Applications/OpenMausBot.app` 与 `~/.openmausbot`）
- **审核目标仓库**：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins`
- **审视清单**：
  - `omb_plugins/__init__.py`、`omb_plugins/core/__init__.py`、`omb_plugins/core/plugin_functor.py`（493 行）、`omb_plugins/core/workbench_shape.py`（424 行）
  - `omb_plugins/probe/__init__.py`、`omb_plugins/probe/plugin.py`（1,624 行）、`omb_plugins/probe/daemon.py`（900 行）、`omb_plugins/probe/mcp_entry.py`（90 行）
  - `catalog.py`（450 行）、`probe-manifest.json`、`omb-host-src-manifest.json`、`context-sheaf-store.json`、`sketches.json`、`functorial-kit.json`、`registries/failures.json`、`registries/ports.json`
  - 跨层接口对照（只读参照）：`openmausbot-src/server/plugin-context.ts`

---

## 审核总评与核心结论

**总体判定：当前后端体系呈「核心函子元模型较纯、装配/传输/领域三层严重单插件化与具体内容硬编码」的架构失衡状态。** 若引入第二个非 Probe 插件（例如通用任务看板、代码审计插件或知识检索插件），现有后端**除 `plugin_functor.py` 外几乎无法直接复用**，且在换机、换目录或外部具体站点数据变更时会直接导入失败或验收崩断。

| 架构层次 | 关键文件 | 一般性判定 | 核心病灶摘要 |
| :--- | :--- | :--- | :--- |
| **元模型层** | `omb_plugins/core/plugin_functor.py` | **基本纯粹（轻微领域渗漏）** | 无反向依赖 `probe`/外部工具；仅在 `PluginResult` 顶层残留 `open_world`/`adopted` 认识论字段，及固定 UI 表面格式名。 |
| **工作台装配层** | `omb_plugins/core/workbench_shape.py`、`catalog.py` | **严重硬编码违例** | 放在 `core/` 内却顶层强绑 `/Users/wangyiliang/...` 本机绝对路径与 `concept_workbench`/`functorial_kit`；`catalog.py` 写死实时站点 `math-tutor` 的 `25/35/8/M5.1/SQ-04-MIN-3FF` 魔数断言。 |
| **宿主传输层** | `omb_plugins/probe/mcp_entry.py`、`omb_plugins/probe/daemon.py` | **缺少通用宿主层（单插件硬写）** | 仓库无通用 MCP 桥与 HTTP/SSE 宿主；`mcp_entry.py` 与 `daemon.py` 全路径写死 `omb.probe`、`/api/probe/*`、`probe-manifold-kernel.js` 且穿透调用 `probe.plugin` 私有函数。 |
| **领域插件与协议层** | `omb_plugins/probe/plugin.py`、`sketches.json` | **领域本体四层焊死** | 把通用工作/图谱容器（Probe）与特定数学子领域（`theory-geometry/1`：学说、`G1`–`G6`、2-cell 推出方块、Morita 桥、`pedagogical_templates`）焊死在 Sidecar 监听、8 个 MCP 工具 Schema、`F_Context` 与 `F_UI` 快照中。 |
| **配置与数据清单** | `probe-manifest.json`、`omb-host-src-manifest.json`、`context-sheaf-store.json`、`registries/*` | **实例数据与框架配置混置** | 两份 manifest 写死本机绝对 `roots.default`；`functorial-kit.json` 遗漏 `daemon.py` 且把本机强耦合桥接归为 `core_paths`；`registries/*` 本身较通用。 |

---

## 一、`core` 与 `probe` 的真实边界核查

### 1.1 `omb_plugins/core/plugin_functor.py`：纯度高，但存在 3 处隐性领域假设
经逐行审查（`L1–493`），`plugin_functor.py` **没有**任何对 `omb_plugins.probe`、`concept_workbench`、`probe_site` 或具体站点名的 `import` 或引用，仅使用 Python 标准库，严格兑现了单一权威源（`PluginContributionSpec`）到 `F_Tool` / `F_Context` / `F_UI` 的机械派生。但仍有三处值得收口的一般性瑕疵：
1. **顶层结果信封携带特定认识论标志**（`plugin_functor.py:76-77, 86-87`）：`PluginResult` 硬编码了 `open_world: bool = True` 与 `adopted: bool = False`。这是 Probe / 概念架构工作台的特定认知语义（Law L5），并非所有 OpenMausBot 插件（如日历、CI、文档索引、数据库插件）都具备的通用属性，应移入泛型 `extensions: Mapping[str, Any]` 或由具体插件写入 `data`/元数据。
2. **UI 表面投影与上下文协议的轻量耦合**（`plugin_functor.py:121, 149, 449-451, 483, 486`）：`derive_ui_surface_manifest` 写死 `format="omb.plugin.ui-surface.v1"` 与 `rail_id=spec.plugin_id.replace(".", "-")`，且 `PluginContributionSpec` 把 `ui_snapshot_builder` 签名限死为 `Callable[[Optional[str]], ...]`（隐含「单字符串筛选参数 = `site`」的 Probe 习惯）；`derive_turn_context`（`L448-451`）把未变更折叠标记格式写死为英文固定模板。
3. **工具 Schema 净化与注解策略**（`plugin_functor.py:153-163, 370-376`）：`PROVIDER_HOSTILE_SCHEMA_KEYWORDS` 是跨严格模型引擎的通用契约（合理）；但 `list_tools()` 在 `L373, L375` 将所有操作硬编码为 `destructiveHint: False`、`openWorldHint: True`，未在 `OperationSpec` 上开放声明位，使未来破坏性操作（如删除/重置）或闭世界本地操作无法如实表达。

### 1.2 `omb_plugins/core/workbench_shape.py`：名义在 `core/`，实为外部工具强耦合适配器
- **本机绝对路径与 `sys.path` 污染**（`omb_plugins/core/workbench_shape.py:20-29`）：在模块导入期直接构造 `WB_ROOT = Path("/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench")` 与 `Path("/Users/wangyiliang/Desktop/functorial-kit/python")`，并直接插入 `sys.path`，**未读取任何环境变量或配置文件**。
- **顶层无条件导入外部仓库私有包**（`omb_plugins/core/workbench_shape.py:31-48`）：直接导入 `concept_workbench` 与 `functorial_kit`。一旦在无工作台源码的机器或标准 OpenMausBot 插件运行时环境中加载该模块，将立即抛出 `ModuleNotFoundError`。
- **固定元工程标识**（`omb_plugins/core/workbench_shape.py:61, 63-72, 414`）：`OMB_PLUGIN_FAILURES` 定义了比 `FailureCategory` 多出 1 项的 `PLUGIN_SPEC_INVALID`（`L70`），且 `EntryShape` 写死 `owner="omb-plugins"`（`L414`）。虽然它未反向依赖 `omb_plugins.probe`，但把「外部校验工作台适配器」放入 `omb_plugins/core/` 破坏了核心包零外部依赖的边界。

### 1.3 `mcp_entry.py` 与 `daemon.py`：通用宿主缺位，均被写死为 `probe` 专用服务
1. **`omb_plugins/probe/mcp_entry.py`（90 行）**：
   - `L14, L27-28` 直接 `from omb_plugins.probe.plugin import build_probe_plugin_spec` 并在每次 RPC 调用中硬编码实例化单个 Probe 插件；`L73` CLI 描述写死为 Probe 专用。
   - **关键事实**：除 `L14, L27` 两行外，整个 JSON-RPC 2.0 `initialize` / `tools/list` / `tools/call` 分发逻辑（`L17-86`）**完全只依赖 `PluginContributionSpec` 和 `DerivedAgentToolset`**，原本就是通用插件 MCP 桥，却被锁死在 `omb_plugins/probe/` 下，无法通过 `--plugin <id>` 或多插件组合暴露任意 `PluginContributionSpec`。
2. **`omb_plugins/probe/daemon.py`（900 行）**：
   - **完全不是通用插件守护进程**：
     - 路由全部硬编码为 Probe 专属路径：`/api/probe/health`（`L167`）、`/api/probe/snapshot`（`L174`）、`/api/probe/geometry`（`L247`）、`/api/probe/progress`（`L268, L526`）、`/api/probe/events`（`L497`）、`/studio`（`L488`）、`/probe-manifold-kernel.js`（`L55, L491`）、`/live-data.json`（`L494`）。
     - **越界穿透 `probe.plugin` 私有实现与底层 CLI**：`L38-49` 直接导入了 4 个下划线私有函数（`_compute_site_revision_sha256`、`_file_stat_pair`、`_resolve_site_path`、`_resolve_site_watched_files`）以及 `probe_site` 的 `dispatch_command`、`load_registry`、`load_site_manifest`，绕过了 `PluginContributionSpec` 边界。
     - **直接在 HTTP 路由中硬编码数学几何查询命令**：`L247-266` 在 `/api/probe/geometry` 手写白名单 `("check", "show", "decompose", "path")`、拼装 `f"probe.geometry.{op}"` 及字段集合 `("target", "node", "morphism", "square", "operator", "from_node", "to_node", "depth")`。
     - **写死前端 Studio 产物耦合细节**：`L55, L61-71, L110-146, L694-707` 硬编码内联变量名 `window.__PROBE_STUDIO_INLINE_DATA__`、共享核文件名 `probe-manifold-kernel.js`、独立 HTML 输出文件名 `Probe-Topological-Studio.html`，且 `L875` 注释直接写死 `"Write fresh 4-site snapshot bundle"`。

---

## 二、具体站点、本机路径、外部工具与默认配置硬编码核查

### 2.1 本机绝对路径硬编码（7 处命中，0 处支持环境变量覆盖）
全范围扫描确认：**所有目标 Python 模块中 `os.environ` / `os.getenv` 命中数为 0**，全部外部路径均以个人本机路径硬写：
1. `omb_plugins/core/workbench_shape.py:20`：`WB_ROOT = Path("/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench")`
2. `omb_plugins/core/workbench_shape.py:24`：`Path("/Users/wangyiliang/Desktop/functorial-kit/python")`
3. `omb_plugins/probe/plugin.py:30-34`：`WORKBENCH_ROOT = Path("/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench")` 并拼接 `tooling/probe-site`、`tooling/anima-env` 注入 `sys.path`
4. `catalog.py:16` 与 `catalog.py:21`：与 `workbench_shape.py` 重复写死完全相同的两条 `/Users/wangyiliang/...` 路径
5. `probe-manifest.json:367`：`"roots": { "default": "/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins" }`
6. `omb-host-src-manifest.json:266`：`"roots": { "default": "/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src" }`

### 2.2 具体站点、魔数与实时环境依赖硬编码
1. **`catalog.py:381-412, 430-434`（严重硬编码违例）**：
   - `_live_math_tutor_geometry_witness` 直接读取本机全局注册表中的实时站点 `"math-tutor"`，并写死了该站点某历史时刻的精确实体规模与业务内容：
     - `doctrine_nodes_count != 25`、`morphisms_count != 35`、`pushout_squares_count != 8`（`L394, L410`）
     - 具体节点 ID `"M5.1"`（`L398`）
     - 具体学说标识 `"minimal-three-functor-fragment"` 与方块 ID `"SQ-04-MIN-3FF"`（`L402`）
   - 风险：一旦 `math-tutor` 站点自然演化（例如新增第 26 个学说节点或第 9 个方块），整个插件仓库的 `concept-workbench verify` 会直接红灯；而在无 `math-tutor` 注册的环境里，`L387-388` 直接 `return` 导致静默跳过。
2. **`catalog.py:114`（固定工具数量魔数）**：`_mcp_rpc_witness` 写死 `if len(tools) != 8:`，任何向插件新增或拆分工具的演进都会触发脆弱断言。
3. **`catalog.py:258-318`（测试夹具携带高耦合数学具体内容）**：虽然运行在 `TemporaryDirectory` 内，但构造了 `G1`/`G2`/`G5`、`left_exact_sheafification`、`Beck-Chevalley mate compatibility`、`p_! q^* => g^* f_!`、`SQ-01-DEMO` 等高度特定的数学理论几何数据，验证了 Probe 对 `theory-geometry/1` 的深度绑定。
4. **`omb_plugins/probe/plugin.py:1135`（工具描述中泄露本机具体站点名）**：`site` 参数说明中直接列举 `(e.g. 'omb-evolution', 'ipc-dev', 'math-tutor')`。虽然仅为描述字符串，但会把本机具体项目名带入所有 Agent 的工具定义提示词中。
5. **具体站点数据文件与元工程配置审视**：
   - `probe-manifest.json`（`omb-evolution` 自身推进台账）、`omb-host-src-manifest.json`（OpenMausBot 本体源码覆盖站点）、`context-sheaf-store.json`（`omb-evolution` 伴随语境层）均属于**本仓库自身的实例数据**，其中出现 `W0-SPEC`、`L_MCP_HOST`、`omb-evolution` 等属于合理内容；但其根目录摆放方式与框架源码混在一起，且两份 manifest 写死了本机绝对 `roots.default`（应改为相对路径 `"."` 与 `"openmausbot-src"`）。
   - `functorial-kit.json:3-11` 将强耦合本机路径的 `omb_plugins/core/workbench_shape.py` 归入 `core_paths`，且遗漏了 `omb_plugins/probe/daemon.py`（未纳入 `shell_paths`）。
   - `sketches.json:4-61` 作为仓库级 sketch，未拆分「通用插件框架 sketch」与「Probe 插件实例 sketch」，直接写死了 8 个 `probe_*` 操作名与 `omb.plugin-context.probe.v1`。
   - `registries/failures.json` 与 `registries/ports.json` 仅包含抽象失败族名与 `F_Tool` / `F_Context` / `F_UI` / `PythonProjectInvoker` 端口名，**无具体业务硬编码**。

### 2.3 外部工具紧耦合（零适配器隔离）
`omb_plugins/probe/plugin.py:36-49` 直接静态导入了 `anima_env` 与 `probe_site` 的 9 个具体内部子模块：
- `anima_env.errors.AnimaError`
- `probe_site.context_sheaf.resolve_store_path`
- `probe_site.diagnostic_solidity.resolve_diagnostic_store_path`
- `probe_site.env_mount.{is_fibration_site, mount_site_env}`
- `probe_site.fibration.mutate.init_fibration_site`
- `probe_site.fibration.schema.load_site_manifest`
- `probe_site.localization.init_localization_site`
- `probe_site.registry.{load_registry, register_site, resolve_site}`
- `probe_site.server.dispatch_command`
- `probe_site.theory_geometry.{GEOMETRIC_OPERATORS, load_geometry_store, resolve_geometry_store_path}`

这种直连方式使 `omb_plugins/probe` 既无法通过标准 Python 包依赖（`pyproject.toml` / entry points）独立安装，也无法在不加载真实工作台源码树的情况下替换后端存储或执行隔离单测。

---

## 三、快照、上下文协议与 MCP 工具 Schema 的领域耦合分析

这是本轮审核发现的**最深层架构硬编码**：系统原本有两层完全不同的抽象——
- **外层（通用工作组织容器）**：由站点清单、节点/依赖图或局部/覆盖族、进度日志与证据锚点构成的通用结构化事务模型（Probe）；
- **内层（特定数学子领域本体）**：`theory-geometry/1`（学说节点 `doctrine_family`、`truncation_regime`、`classical_prototype`、固定 6 个几何算子 `G1`–`G6`、2-cell 推出方块 `SQ-*`、`interaction_law`、`obstruction_invariant`、Morita 桥、`pedagogical_templates`）以及 `diagnostic_solidity`（`L1`–`L4` 深度）。

当前 `omb_plugins/probe/plugin.py` 将这两层在 **4 个关键通道上彻底焊死**：

### 3.1 Sidecar 监听与复合版本哈希通道硬编码
- `omb_plugins/probe/plugin.py:84-140`（`_resolve_site_watched_files`）硬编码且**只认识**三个具名 sidecar 字段：`theory_geometry`（`L96, 105-115`）、`context_sheaf`（`L97, 117-126`）、`diagnostic_solidity`（`L98, 128-137`），并硬编码判断 `if has_geom_cfg and fibration`、`if has_diag_cfg and fibration`。
- **后果**：任何站点若挂载新的声明式扩展层（如 `proof_obligation`、`test_matrix`、`adr_decisions`），无法通过声明式 sidecar 注册表自动纳入复合 SHA-256 水位与热更新监控，必须修改插件内核源码。

### 3.2 MCP 工具 Schema 与处理器被具体领域本体侵入
1. **固定 6 算子与子领域枚举写死在通用工具参数中**：
   - `probe_work_inspect`（`L1251, L1263-1277`）与 `probe_context_resolve`（`L1308-1340`）硬编码 `geometry_operator` 枚举 `["G1", "G2", "G3", "G4", "G5", "G6"]`、`geometry_action` 枚举、ID 前缀语义 `GM-*`/`SQ-*`；`view` 枚举写死 `["local", "source", "catalog", "manuscript", "citations", "geometry"]`（其中 `manuscript`/`citations`/`geometry` 偏向数学/学术论文场景）。
   - `probe_work_plan`（`L347-423, L1196-1226`）在通用工作规划工具里混入 `depth`（`L1`–`L4`）、`stop_at_solid`、`enable_bridge_shortcuts`（注明 `G6 Morita bridges`）、`geometry_action`。
   - `probe_site_bootstrap`（`L1365-1374`）写死 `probe_kind` 枚举 `["fibration", "localization", "cover"]` 与 `fibration_kind` 枚举 `["development", "knowledge"]`。
   - `probe_fibration_organize`（`L689-700, L1413-1425`）把 `geometry_init` / `geometry_put_morphism` / `geometry_put_square` 混入纤维化图谱编辑工具，并为此编写专用适配分支 `_normalize_geometry_mutation_payload`（`L252-273`）。
2. **顺带发现的 Schema—Handler 漂移实证**：
   - `probe_progress_record` 处理器在 `plugin.py:750` 读取 `"note": args.get("note") or ""`，但同文件 `L1440-1491` 的 `input_schema` 声明了 `"additionalProperties": False` 却**未定义 `note` 属性**——调用方一旦传入 `note` 会被 `validate_against_full_schema` 拦截为 `unknown_field_rejected`。
   - `plugin.py:1454` 工具描述写示例状态 `in_progress, completed, blocked, mastered`（其中 `mastered` 属教学领域词），而 `probe-manifest.json:6-10` 实际状态策略为 `planned / baseline / in_progress / complete`（`completed` vs `complete` 存在词汇漂移）。

### 3.3 `F_Context` 回合动态语境注入硬编码领域语法
- `omb_plugins/probe/plugin.py:220-249`（`_summarize_morphism_cue`）：用 6 段 `if op == "G1" ... "G6":` 硬编码每个数学算子的专属字段提取（`lossy_truncation_counterexamples`、`truncation_locus`、`adjunction_pattern`、`collapse_counterexamples`、`linearization_stage`、`syntax_node`、`semantics_node`、`wing_role`、`square_id`、`bridge_scope`）。
- `omb_plugins/probe/plugin.py:879-998`（`_build_turn_context`）：在通用回合上下文拼接器中直接写死 `doctrine_family`、`truncation_regime`、`classical_prototype`、`incoming/intra_node/outgoing_morphisms`、`pushout_squares_as_apex/wing/base`、`amalgamation_kind`、`interaction_law.status`、`obstruction_invariant`、`GEOMETRIC_OPERATORS` 排序以及固定 `truncation_level: 0`（`L971, L996`）。
- **跨层印证（宿主侧参照）**：只读比对 `openmausbot-src/server/plugin-context.ts:378-546` 可见，宿主侧的内置 `probeContext` 适配器也同步手写了同一套 `doctrine_family` / `truncation_regime` / `classical_prototype` / `G1..G6` / `squares` / `obstruction_invariant` 校验与提示词模板，形成了**跨 Python 与 TypeScript 的双端领域硬编码镜像**。

### 3.4 `F_UI` 快照结构硬编码与冗余挂载
- `omb_plugins/probe/plugin.py:1038-1127`（`_build_ui_snapshot`）：按 `fibration` vs 非 `fibration` 二分支写死快照字段，并硬编码拼装 `context_sheaf_items`（`L1091`）、`diagnostic_solidity_detail`（`L1093`）、`theory_geometry_detail`（`L1106-1121`，含 `pedagogical_templates`、`morphisms_count`、`pushout_squares_count`、`truncation_level: 0`）。
- **冗余细节**：`L1120-1121` 将完全相同的 `geom_detail` 对象同时挂载到 `entry["theory_geometry_detail"]` 和 `entry["theory_geometry"]` 两个键下，既无通用 `facets` 槽位抽象，也成倍放大了快照序列化体积。

---

## 四、硬编码分类矩阵（精确位置与定性清单）

分类口径：
- **`硬编码违例`**：破坏跨机移植性、跨插件复用性或正常数据演化，必须消除；
- **`应下沉至领域适配器`**：属于有效业务能力，但错放在通用内核、宿主路由、顶层工具 Schema 或主上下文协议中，应通过声明式 Facet / Adapter 接口下沉隔离；
- **`合理默认兜底`**：已参数化或属于当前协议族最小通用约定，保留为可覆盖默认值即可。

| 编号 | 精确位置（文件:行号） | 硬编码内容摘要 | 分类定性 | 优先级 | 建议归属与处理 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **G-01** | `omb_plugins/core/workbench_shape.py:20-29` | 绝对路径 `/Users/wangyiliang/.../concept-architecture-workbench` 与 `/Users/wangyiliang/Desktop/functorial-kit/python` 直接注入 `sys.path` | **硬编码违例** | **P0** | 改由 `OMB_WORKBENCH_ROOT` / `FUNCTORIAL_KIT_PATH` 或标准包依赖解析；移出 `core/` |
| **G-02** | `omb_plugins/core/workbench_shape.py:31-48` | `core/` 模块顶层无条件导入外部 `concept_workbench` / `functorial_kit` | **硬编码违例** | **P0** | 迁至独立包 `omb_plugins/workbench/`（可选 extras 依赖），保证 `omb_plugins.core` 零外部依赖 |
| **G-03** | `omb_plugins/probe/plugin.py:30-34` | 绝对路径 `WORKBENCH_ROOT = Path("/Users/wangyiliang/...")` 并向 `sys.path` 注入 `tooling/probe-site`、`tooling/anima-env` | **硬编码违例** | **P0** | 通过配置/环境变量 `PROBE_SITE_ROOT` 或 Python 包依赖加载，并收口进 `ProbeSiteBackend` 适配器 |
| **G-04** | `catalog.py:16-25` | 重复硬编码与 `workbench_shape.py` 相同的 2 条 `/Users/wangyiliang/...` 绝对路径 | **硬编码违例** | **P0** | 复用统一的路径/依赖解析器，移除个人绝对路径 |
| **G-05** | `catalog.py:381-412, 430-434` | `_live_math_tutor_geometry_witness` 绑死本机实时站点 `math-tutor` 及魔数 `25 / 35 / 8 / M5.1 / minimal-three-functor-fragment / SQ-04-MIN-3FF` | **硬编码违例** | **P0** | 从框架 `catalog.py` 移除实时外部站点魔数断言；改为自包含 fixture 见证，实时巡检移至独立脚本 |
| **G-06** | `probe-manifest.json:367`<br>`omb-host-src-manifest.json:266` | `roots.default` 写死 `/Users/wangyiliang/Desktop/科学/项目/.../openmausbot-plugins[/openmausbot-src]` | **硬编码违例** | **P0** | 改为相对于 manifest 所在目录的相对路径 `"."` 与 `"openmausbot-src"` |
| **G-07** | `catalog.py:114` | `_mcp_rpc_witness` 写死工具数量 `len(tools) != 8` | **硬编码违例** | **P0** | 改为断言 `len(tools) == len(spec.operations)` 与工具名集合一致（单源派生校验） |
| **G-08** | `omb_plugins/probe/plugin.py:750, 1440-1491` | `probe_progress_record` 处理器读 `args.get("note")`，但 `additionalProperties: False` 的 Schema 漏写 `note`；且描述 `completed` 与清单 `complete` 漂移 | **硬编码违例** | **P0** | 补齐 Schema 定义或由单一 TypedDict/Dataclass 声明式生成 Schema 与解析器 |
| **G-09** | `omb_plugins/probe/mcp_entry.py:14, 27-28, 73` | Stdio MCP 入口硬编码导入并实例化 `build_probe_plugin_spec()`，缺失通用多插件 MCP 桥 | **硬编码违例** | **P1** | 抽离 `omb_plugins/host/mcp_server.py` 接收任意 `PluginRegistry` / `PluginContributionSpec`；`probe/mcp_entry.py` 退化为薄包装 |
| **G-10** | `omb_plugins/probe/daemon.py:38-49, 167, 174, 247-282, 488-527` | 守护进程硬编码 `/api/probe/*` 路由、`/api/probe/geometry` 业务命令与 4 个 `probe.plugin` 私有函数，缺失通用插件 HTTP/SSE 宿主 | **硬编码违例** | **P1** | 抽离通用 `omb_plugins/host/http_daemon.py`（`/api/plugins/<id>/{health,snapshot,invoke,events}`），由插件声明式注册扩展路由与快照源 |
| **G-11** | `omb_plugins/probe/daemon.py:55, 61-72, 110-146, 694-707, 875` | 写死 `probe-manifold-kernel.js`、`window.__PROBE_STUDIO_INLINE_DATA__`、`Probe-Topological-Studio.html` 与 `"4-site"` 注释 | **应下沉至领域适配器** | **P1** | 下沉至 `ProbeUiBundler`（作为插件 `UiAssetProvider` 扩展），不进入通用宿主 |
| **G-12** | `omb_plugins/probe/plugin.py:36-49` | 顶层直接静态导入 `probe_site` 9 个子模块与 `anima_env.errors`，无后端抽象协议 | **应下沉至领域适配器** | **P1** | 定义 `ProbeBackendProtocol` 接口，将 `probe_site` 直连实现收敛到 `omb_plugins/probe/adapters/probe_site_backend.py` |
| **G-13** | `omb_plugins/probe/plugin.py:53, 84-140` | `THEORY_GEOMETRY_SCHEMA` 与 `_resolve_site_watched_files` 写死 3 个具名 sidecar（`theory_geometry` / `context_sheaf` / `diagnostic_solidity`） | **应下沉至领域适配器** | **P2** | 抽离通用 `SiteFacetAdapter` 注册机制，由各 Facet 声明自己的 manifest 键名与监听文件解析器 |
| **G-14** | `omb_plugins/probe/plugin.py:220-273, 314-423, 448-616, 689-705` | 6 个几何算子 `G1`–`G6` 的 `if` 分支、`geometry_put_morphism/square` 归一化、`decompose/path/Morita` 逻辑焊死在主插件处理器 | **应下沉至领域适配器** | **P2** | 拆出独立 `omb_plugins/probe/facets/theory_geometry.py`，通过 Facet 扩展点向主插件注册命令与提示摘要 |
| **G-15** | `omb_plugins/probe/plugin.py:879-998` | `F_Context` 回合注入器写死 `doctrine_family`、`truncation_regime`、`classical_prototype`、`G1`–`G6`、`pushout_squares`、`obstruction_invariant`、`truncation_level: 0` | **应下沉至领域适配器** | **P2** | 通用 `F_Context` 只负责站点进度/焦点节点基础片段与预算控制，其余段由已挂载 Facet 按优先级贡献 `ContextFragment` |
| **G-16** | `omb_plugins/probe/plugin.py:1038-1127` | `F_UI` 快照写死 `theory_geometry_detail`、`pedagogical_templates`、`diagnostic_solidity_detail`，且 `L1120-1121` 双份冗余挂载 | **应下沉至领域适配器** | **P2** | 快照改为通用 `{core, facets: {facet_id: payload}}` 结构，移除双份冗余键，由各 Facet 负责自身快照投影 |
| **G-17** | `omb_plugins/probe/plugin.py:1135, 1158-1426, 1520-1543` | 8 个 MCP 工具 Schema 写死本机站点示例名、`G1..G6` 枚举、`manuscript/citations/geometry` 视图、`domain_objects` 含 `DoctrineTheoryNode`/`PushoutSquare2Cell`、`ui_tabs` 写死中文标签 | **应下沉至领域适配器** | **P2** | 核心 Probe 工具与 Facet 工具分层注册（或动态组合枚举）；描述示例改为中性词；UI 标签外置可本地化元数据 |
| **G-18** | `omb_plugins/core/plugin_functor.py:76-77, 86-87, 148, 373-375` | `PluginResult` 顶层写死 `open_world`/`adopted`；`ui_snapshot_builder` 签名写死单 `Optional[str]`；`annotations` 写死 `destructiveHint=False, openWorldHint=True` | **应下沉至领域适配器** | **P2** | `PluginResult` 改为通用 `extensions: Mapping[str, Any]`；`ui_snapshot_builder` 接受通用 `Mapping[str, Any]` 查询参数；`OperationSpec` 增补可选注解提示字段 |
| **G-19** | `sketches.json:4-61`<br>`functorial-kit.json:3-11` | `sketches.json` 混写通用框架与 `omb.probe` 8 工具特例；`functorial-kit.json` 遗漏 `daemon.py` 且把 `workbench_shape.py` 划入 `core_paths` | **应下沉至领域适配器** | **P1** | 拆分框架级 sketch 与插件级 sketch；更新 `functorial-kit.json` 准确映射 `core / host / probe / workbench` 分层 |
| **G-20** | `openmausbot-src/server/plugin-context.ts:378-546`（跨层参照） | 宿主侧内置适配器对称硬编码 `doctrine_family`、`G1..G6`、`squares`、`obstruction_invariant` | **应下沉至领域适配器** | **P2** | 宿主仅验证通用 `omb.plugin-context.v1` 信封（`format/plugin_id/target_key/revision_sha256/prompt_block`），领域子字段退回插件适配器自管 |
| **G-21** | `omb_plugins/core/plugin_functor.py:149, 153-163, 483, 486` | `max_context_chars=3200`、`PROVIDER_HOSTILE_SCHEMA_KEYWORDS`、`omb.plugin.ui-surface.v1`、`rail_id` 默认派生规则 | **合理默认兜底** | — | 保留为通用协议基线默认值，允许 `PluginContributionSpec` 显式覆写 |
| **G-22** | `omb_plugins/probe/daemon.py:51-54, 296, 828` | `DEFAULT_PROBE_DAEMON_PORT=17790`、`DEFAULT_POLL_INTERVAL=0.35`、`DEFAULT_KEEPALIVE_INTERVAL=15.0`、`host="127.0.0.1"`、`DEFAULT_UI_SUITE_DIR` | **合理默认兜底** | — | 构造参数已可注入；补充从环境变量读取默认值即可（注：空闲轮询频次性能问题见 Koda 报告） |
| **G-23** | `registries/failures.json:1-15`<br>`registries/ports.json:1-17` | 声明 `omb.plugin` 失败族与 `F_Tool` / `F_Context` / `F_UI` / `PythonProjectInvoker` 通用端口 | **合理默认兜底** | — | 保持现状；仅需同步 `FailureCategory` 与 `PLUGIN_SPEC_INVALID` 分类边界文档 |
| **G-24** | `context-sheaf-store.json`、`probe-manifest.json`（除 L367）、`omb-host-src-manifest.json`（除 L266） | `omb-evolution` 与 `omb-host-src` 的具体节点、覆盖与伴随语境数据 | **合理默认兜底** | — | 属本仓库自身实例数据，后续建议归拢至 `sites/` 或 `.probe/` 子目录以与框架源码分离 |

---

## 五、一般化抽离与演进方案（P0 / P1 / P2）

### 5.1 演进路线总览

#### P0：立即可行的去硬编码止血（零破坏性变更，1 个迭代闭环）
1. **消除全部本机绝对路径**：
   - 新增 `omb_plugins/config.py`（统一路径解析器）：优先读环境变量（`OMB_WORKBENCH_ROOT`、`OMB_FUNCTORIAL_KIT_PATH`、`OMB_PROBE_SITE_ROOT`），其次尝试已安装的 Python 包（`importlib.util.find_spec`），最后按相对工作区探测，**严禁在源码中保留 `/Users/...` 字面量**。
   - 将 `probe-manifest.json:367` 与 `omb-host-src-manifest.json:266` 的 `roots.default` 改为相对路径 `"."` 与 `"openmausbot-src"`。
2. **清理 `core/` 边界与 `catalog.py` 魔数见证**：
   - 将 `omb_plugins/core/workbench_shape.py` 迁出至 `omb_plugins/workbench/entry_shape.py`（`core/` 仅保留纯标准库元模型），并更新 `functorial-kit.json`。
   - 从 `catalog.py` 移除 `_live_math_tutor_geometry_witness`（`L381-412`）对本机实时站点 `25/35/8/M5.1/SQ-04-MIN-3FF` 的硬编码断言；将其转为独立运维脚本 `scripts/verify_live_sites.py`（按注册表动态检查结构不变量而非写死节点个数）。
   - 将 `catalog.py:114` 的 `len(tools) != 8` 改为对照 `spec.operations` 的集合一致性校验；修复 `probe_progress_record` 的 `note` Schema 漏声明与 `complete`/`completed` 描述漂移。

#### P1：抽离通用插件宿主层（让第二个插件零改造直接接入）
1. **建立通用 `PluginRegistry` 与宿主传输层 `omb_plugins/host/`**：
   - `omb_plugins/host/registry.py`：支持显式注册与 Python `importlib.metadata.entry_points(group="omb.plugins")` 自动发现任意插件。
   - `omb_plugins/host/mcp_server.py`：把 `omb_plugins/probe/mcp_entry.py` 的通用 JSON-RPC 2.0 引擎提炼为宿主级 `PluginMcpServer(specs, read_only=...)`，支持进程级 Spec/Toolset 缓存与多插件命名空间路由。
   - `omb_plugins/host/http_daemon.py`：把 `daemon.py` 中的 ThreadingHTTPServer、CORS、SSE 广播、文件 `stat` 快门与增量缓存抽离为通用宿主骨架，暴露统一规范路由：
     - `GET  /api/plugins`（已挂载插件列表与 `UiSurfaceManifest`）
     - `GET  /api/plugins/{plugin_id}/health`
     - `GET  /api/plugins/{plugin_id}/snapshot`（透传通用 query dict）
     - `POST /api/plugins/{plugin_id}/tools/{tool_name}`（经 `DerivedAgentToolset.invoke` 统一执行读写门禁与 Schema 校验，替代手写的 `/api/probe/progress` 与 `/api/probe/geometry`）
     - `GET  /api/plugins/{plugin_id}/events`（通用 SSE 通道）
     - 插件可选注册 `StaticSurfaceBundle`（将 `probe-manifold-kernel.js`、`Probe-Topological-Studio.html`、`/studio` 收归 Probe 自身适配器，而非写死在通用守护进程内）。
   - 保留 `/api/probe/*` 作为向后兼容的薄别名层（仅在 Probe 插件启用时由其注册），实现零回归平滑过渡。
2. **解耦外部 `probe_site` 静态直连**：
   - 在 `omb_plugins/probe/ports.py` 定义 `SiteBackendPort(Protocol)`，将 `probe_site.*` 与 `anima_env.*` 的 9 处 import 收敛至 `omb_plugins/probe/adapters/probe_site_adapter.py`，同时自然支持内存/Mock 后端用于快速单元测试。

#### P2：协议与领域本体解耦（将 `theory-geometry/1` 等降级为可插拔 Facet）
1. **净化 `omb_plugins/core/plugin_functor.py` 通用契约**：
   - `PluginResult` 移除顶层硬编码的 `open_world` / `adopted`，改为 `extensions: Mapping[str, Any] = field(default_factory=dict)`（Probe 通过 `extensions={"open_world": True, "adopted": False}` 继续完整表达 Law L5，且可在 `to_dict()` 按兼容策略投影）。
   - `OperationSpec` 增加可选 `destructive: bool = False`、`open_world_hint: bool = True`、`idempotent: Optional[bool] = None`，不再写死工具注解。
   - `PluginContributionSpec.ui_snapshot_builder` 签名泛化为 `Callable[[Mapping[str, Any]], Union[Dict[str, Any], PluginFailure]]`，不再隐含单一 `site_filter: Optional[str]`。
2. **在 `omb_plugins/probe/` 引入声明式 `SiteFacetAdapter` 扩展体系**：
   - **Probe 通用图谱内核**仅关心：站点清单、节点/边或局部/覆盖、进度与证据、文档锚点、复合版本哈希。
   - **`theory-geometry/1`、`context-sheaf/1`、`diagnostic-solidity`** 均作为可注册的 `SiteFacetAdapter` 挂载，分别贡献：
     1. `resolve_watched_files(manifest, roots)` → 自动纳入通用复合 `revision_sha256`；
     2. `operations()` → 动态并入 `PluginContributionSpec.operations`（由 `F_Tool` 机械派生，消除 `probe_fibration_organize` 塞入 `geometry_*` 的缝合怪）；
     3. `build_context_fragment(site_ctx, target, budget)` → 按预算槽位拼接至 `F_Context`；
     4. `build_ui_facet(manifest, roots)` → 挂载到通用快照 `entry["facets"][facet_id]`，彻底消除 `theory_geometry_detail` / `theory_geometry` 硬编码与双份冗余。
3. **跨层协议对齐（与宿主 `openmausbot-src/server/plugin-context.ts` 协同）**：
   - 宿主侧 `pluginContexts` 仅校验与折叠通用信封（`format`, `plugin_id`, `target_key`, `revision_sha256`, `prompt_block`, `metadata`），不再在 OpenMausBot 宿主源码里硬编码 `doctrine_family`、`G1..G6` 或 `SQ-*` 字段。

---

### 5.2 目标通用接口与声明式契约边界草图

#### 1. 通用插件宿主与元模型接口（`omb_plugins/core/` + `omb_plugins/host/`）
```python
from typing import Any, Mapping, Optional, Protocol, Sequence, Tuple, Union

class WatchedResourceProvider(Protocol):
    """插件可选实现的变更监听接口，供通用 HTTP/SSE 宿主驱动 stat 快门与热推。"""
    def list_resource_keys(self) -> Sequence[str]: ...
    def watched_paths(self, resource_key: str) -> Sequence[Tuple[str, Path]]: ...
    def compute_revision(self, resource_key: str) -> str: ...

class UiAssetProvider(Protocol):
    """插件可选实现的静态前端资产与离线打包接口（承载 Studio HTML/JS，不污染宿主）。"""
    def static_root(self) -> Path: ...
    def routes(self) -> Mapping[str, str]: ...          # e.g. {"/studio": "index.html"}
    def build_offline_bundle(self, snapshot: Mapping[str, Any]) -> Mapping[str, str]: ...

@dataclass(frozen=True)
class PluginContributionSpec:
    plugin_id: str
    version: str
    title: str
    rail_icon: str
    context_format: str
    domain_objects: Tuple[str, ...]
    operations: Tuple[OperationSpec, ...]
    ui_tabs: Tuple[Dict[str, str], ...]
    context_builder: Callable[[Mapping[str, Any], int], Union[Tuple[str, str, Dict[str, Any]], PluginFailure]]
    ui_snapshot_builder: Callable[[Mapping[str, Any]], Union[Dict[str, Any], PluginFailure]]
    watched_resources: Optional[WatchedResourceProvider] = None
    ui_assets: Optional[UiAssetProvider] = None
    surface_format: str = "omb.plugin.ui-surface.v1"
    max_context_chars: int = 3200
```

#### 2. Probe 领域内可插拔 Facet 接口（`omb_plugins/probe/facets/base.py`）
```python
class SiteFacetAdapter(Protocol):
    facet_id: str                                       # e.g. "theory-geometry/1", "context-sheaf/1"
    manifest_key: str                                   # e.g. "theory_geometry", "context_sheaf"

    def applies_to(self, manifest: Mapping[str, Any]) -> bool: ...
    def watched_files(self, manifest: Mapping[str, Any], roots: Mapping[str, Path]) -> Sequence[Tuple[str, Path]]: ...
    def operations(self, backend: SiteBackendPort) -> Sequence[OperationSpec]: ...
    def build_context_fragment(
        self, manifest: Mapping[str, Any], mpath: Path, target: Optional[str], budget_chars: int
    ) -> Optional[Tuple[str, Mapping[str, Any]]]: ...
    def build_ui_projection(
        self, manifest: Mapping[str, Any], mpath: Path, roots: Mapping[str, Path]
    ) -> Optional[Mapping[str, Any]]: ...
```

#### 3. 声明式通用数据契约边界（JSON Envelope）
- **通用快照信封（`omb.plugin.snapshot.v2`）**：
  ```json
  {
    "format": "omb.plugin.snapshot.v2",
    "plugin_id": "<plugin_id>",
    "resources": {
      "<resource_key>": {
        "revision_sha256": "<composite_sha256>",
        "core": { "...plugin core projection..." },
        "facets": {
          "<facet_id>": { "...declarative facet projection..." }
        },
        "extensions": { "open_world": true, "adopted": false }
      }
    }
  }
  ```
- **通用回合上下文信封（`omb.plugin-context.v1`，宿主只认外层，插件/Facet 负责内部摘要）**：
  ```json
  {
    "format": "omb.plugin-context.v1",
    "plugin_id": "<plugin_id>",
    "target_key": "<plugin-defined stable key>",
    "revision_sha256": "<sha256>",
    "unchanged": false,
    "prompt_block": "<bounded markdown/text block assembled by plugin + facets>",
    "metadata": {
      "facets": { "<facet_id>": { "...structured facet metadata..." } },
      "extensions": {}
    }
  }
  ```

---

## 六、已核验与未核验范围说明

- **已逐行只读核验**：`omb_plugins/__init__.py`、`omb_plugins/core/__init__.py`、`omb_plugins/core/plugin_functor.py`、`omb_plugins/core/workbench_shape.py`、`omb_plugins/probe/__init__.py`、`omb_plugins/probe/plugin.py`、`omb_plugins/probe/daemon.py`、`omb_plugins/probe/mcp_entry.py`、`catalog.py`、`probe-manifest.json`、`omb-host-src-manifest.json`、`context-sheaf-store.json`、`sketches.json`、`functorial-kit.json`、`registries/failures.json`、`registries/ports.json`，以及跨层参照检索 `openmausbot-src/server/plugin-context.ts`。
- **未核验范围（本次刻意排除）**：
  - 未触碰 `/Applications/OpenMausBot.app`、本机 `~/.openmausbot` 运行态配置与数据库；
  - 未执行任何代码修改、测试重写或守护进程重启；
  - 前端 `ui-suite/` 与 `shared/probe-manifold/` 源码的领域硬编码不在本专属范围（由前端/视觉专员另行审核）；外部仓库 `concept-architecture-workbench/tooling/probe-site` 内部实现亦不在本仓库只读范围内。
