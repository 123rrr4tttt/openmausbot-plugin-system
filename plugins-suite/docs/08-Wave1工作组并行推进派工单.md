# 08 · Wave 1 工作组并行推进派工单（对齐 `theory-geometry/1` 新几何与源码覆盖隔离）

> **工程正本目录**：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins`
> **OpenMausBot 沙箱源码目录**：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src`
> **最新变更告警（全组必读）**：用户刚升级了教学树站点 **`math-tutor`** 与 `probe-site` 几何引擎——新增 **`theory-geometry/1` 学说理论几何复形**（`math-tutor` 现为 **25 节点、54 边、16 文档、35 条 `G1–G6` 本原几何 1-态射、8 个二阶融合/张量方块 `SQ-01..SQ-08`**），并在 `probe_site.server.dispatch_command` 中新增：
> - 只读观测：`probe.geometry.check`、`probe.geometry.show`、`probe.geometry.decompose`、`probe.geometry.path`
> - 受控变更：`probe.geometry.init`、`probe.geometry.put_morphism`、`probe.geometry.put_square`
>
> `theory-geometry-store.json` 路径：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/研究资料/数学与哲学/数学导读/theory-geometry-store.json`（只读引用，严禁篡改原稿数据！）。

---

## 一、六专员严格互斥文件所有权（防并发覆盖踩踏）

每位成员**只允许创建或编辑自己名下的独占文件**，严禁跨界覆写他人名下文件，亦严禁触碰 `/Applications/OpenMausBot.app` 或其他同僚私有工作区：

| 专员 | 独占写入文件范围（Disjoint Write Scope） | 具体交付任务与验收判据（Done When） |
| :--- | :--- | :--- |
| **@枢接**<br>插件内核与上下文协议 | 1. `omb_plugins/probe/plugin.py`<br>2. `catalog.py`<br>3. `openmausbot-src/server/plugin-context.ts`（新建） | 1. 在 `omb_plugins/probe/plugin.py` 接入 `theory-geometry/1`：拓展函子化工具支持 `probe.geometry.show / decompose / path / check / put_morphism / put_square`；在 `F_Context` 回合语境中附带目标节点的 `doctrine_family`、`truncation_regime`、关联 `G1–G6` 1-态射与二阶方块 `SQ-*` 相容律/障碍不变量；在 `_build_ui_snapshot` 中将完整 `theory_geometry`（`doctrine_nodes`、`morphisms`、`pushout_squares`）导出供 UI 渲染；<br>2. 更新 `catalog.py` 通过 `concept_workbench check/verify`；<br>3. 在 `openmausbot-src/server/plugin-context.ts` 实现通用插件回合语境信封与 SHA-256 水位幂等折叠模块（`PATCH-004` 核）。 |
| **@Koda**<br>后端与守护服务 | 1. `omb_plugins/probe/daemon.py`（新建）<br>2. `tests/test_probe_daemon.py`（新建）<br>3. 导出刷新 `ui-suite/live-data.json`（在枢接或直接读取 `theory_geometry` 后生成包含 25 节点 + 35 条 G1–G6 + 8 个二阶方块的最新快照） | 1. 实现轻量本地 HTTP 守护服务 `omb_plugins/probe/daemon.py`（支持 `/api/probe/snapshot` 实时汇聚四站点含 `theory-geometry/1` 数据、`/api/probe/geometry` 调用 `decompose/path/show`、`/api/probe/progress` 受控写回，异常或只读模式下自动降级）；<br>2. 编写并通过 `tests/test_probe_daemon.py`；确保 `ui-suite/live-data.json` 已刷新包含 `math-tutor` 最新 25 节点与 8 个二阶方块数据。 |
| **@观象**<br>拓扑视觉主设<br>（Antigravity Opus 5.5） | 1. `ui-suite/index.html`<br>2. `ui-suite/Probe-Topological-Studio.html`<br>3. `docs/09-学说几何二阶方块与流形力场设计规范.md`（新建） | 1. 严守「去方框化 + 去正交网格锁死 + OpenMaus 六套原生皮肤」三大铁律，升级连续拓扑流形引擎以原生表达 **`theory-geometry/1` 二阶几何复形**：<br>  - **二阶方块膜面（2-Cell Membranes）**：在连续力场中加入二阶方块菱形张力（使 `base -> wings -> apex` 及多翼张量方块 `SQ-01..SQ-08` 在非网格平面中自然舒展为几何二阶胞腔），以柔和半透明曲面填充区分 `strict_commuting`（严格交换 `≃`）、`invertible_mate`（可逆伴侣/BC `⇒✓`）与 `lax_cofiber_gap`（松弛余纤维障碍 `⇒Δ`）；<br>  - **`G1–G6` 本原几何算子与截断阶标记**：区分 `G1` 解截断提升、`G2` 左正合层化伴随对（`⊣`）、`G3/G4`、`G5` 融合翼等 1-态射视觉语法及顶点 `0-截断 / ∞-非截断 / 稳定` 环标；右侧无框编辑流展示学说族、二阶相容律与反例障碍（`CE-*`）；<br>2. 重新生成自包含 `ui-suite/Probe-Topological-Studio.html` 并落盘 `docs/09` 规范。 |
| **@绘境**<br>前端工程与宿主集成 | 1. `openmausbot-src/src/components/ProbeManifoldDrawer.tsx`（新建）<br>2. `openmausbot-src/src/components/PluginContextPill.tsx`（新建）<br>3. `docs/10-OpenMausUI前端组件与宿主桥接线说明.md`（新建） | 1. 按 OpenMaus 原生设计令牌与 `观象` 的去框连续流形规范，在 `openmausbot-src/src/components/` 实现原生 React/TSX 组件 `ProbeManifoldDrawer.tsx`（支持读取守护端点或快照、渲染 0-胞腔/1-态射/2-胞腔方块膜面与 Čech 凸包）与 `PluginContextPill.tsx`（对齐 `DataResultChip.tsx` 与 `Composer.tsx` 的 IME 安全保护）；<br>2. 通过 TypeScript 语法/类型自检并落盘接线说明 `docs/10`。 |
| **@拓维**<br>核心演进与补丁统筹 | 1. `PATCHSET_LEDGER.md`（仓库根目录新建或更新）<br>2. `openmausbot-src/server/mcp-tool-schema-plugin.test.ts`（新建）<br>3. `openmausbot-src/server/mcp-tool-schema.ts`（仅沙箱内 `PATCH-003` 完善与校核） | 1. 统筹核查沙箱 `openmausbot-src/server/mcp-tool-schema.ts` 的跨引擎 Schema 净化器（`PATCH-003`），补充针对函子插件与 `theory-geometry` 嵌套参数的单元测试 `mcp-tool-schema-plugin.test.ts`；<br>2. 在项目根目录建立/更新权威补丁台账 `PATCHSET_LEDGER.md`，完整登记 `PATCH-001` 至 `PATCH-005` 的目标文件、交集核（`L_MCP_HOST`、`L_COMPOSER_PILL`）冲突隔离策略与上游升级重放步骤。 |
| **@合契**<br>契约见证与收验 | 1. `tests/test_theory_geometry_contract.py`（新建）<br>2. `docs/11-Wave1函子定律与新几何契约收验报告.md`（新建） | 1. 编写独立契约与定律见证测试 `tests/test_theory_geometry_contract.py`：实测校验 `math-tutor`（25 节点、35 条 G1–G6、8 个二阶方块 `SQ-01..SQ-08`）、`ipc-dev`、`omb-evolution`、`omb-host-src` 四站点通过 `probe-site check` 零错误，验证函子插件 `F_Tool / F_Context / F_UI` 的 L1–L5 定律（尤其 SHA-256 水位幂等性与 `open_world=true, adopted=false` 保持律）；<br>2. 运行单元测试与概念构架工作台校验，出具 `docs/11` 收验报告。 |
