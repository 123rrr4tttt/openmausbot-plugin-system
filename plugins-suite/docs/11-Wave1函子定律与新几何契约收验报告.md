# 11 · Wave 1 函子定律与 `theory-geometry/1` 新几何契约收验报告

- **收验日期**：2026-11-27 18:35（Asia/Shanghai）
- **收验专员**：合契（OpenMausBot 插件契约与补丁收验专员）
- **依据文件**：
  - 派工正本：[`docs/08-Wave1工作组并行推进派工单.md`](./08-Wave1工作组并行推进派工单.md)
  - 架构基线：[`docs/01-OpenMausBot核心演进与函子化插件体系架构.md`](./01-OpenMausBot核心演进与函子化插件体系架构.md)
  - 新几何数据正本（只读引用）：[`theory-geometry-store.json`](../../信息系统/插件/信息处理核/研究资料/数学与哲学/数学导读/theory-geometry-store.json)（SHA-256: `82047fc939e14940a6f9b995ed40dab3207db787b6d49d5e0af1f3830138dc44`）
  - 新增契约见证测试：[`tests/test_theory_geometry_contract.py`](../tests/test_theory_geometry_contract.py)（SHA-256: `78e7b439c56118976f75c89591631ddfc7de55ca94d73f6d8f4ddf95823cfe5b`）

---

## 一、总验收结论

1. **四站点契约与 `math-tutor` 新版几何复形（`theory-geometry/1`）：通过（零错误）**。
   - `math-tutor`、`ipc-dev`、`omb-evolution`、`omb-host-src` 全部通过 `probe-site --site <site> check` 与 `probe_site.server.dispatch_command` 只读 `probe.check`，退出码均为 `0`。
   - 新版 `math-tutor`（`25` 节点、`54` 基础边、`16` 文档、`25` 个 `doctrine_nodes`、`35` 条 `G1–G6` 本原 1-态射、`8` 个二阶方块 `SQ-01..SQ-08`）通过 `probe.geometry.check / show / decompose / path`，`structural_errors=[]`、`broken_anchors=[]`、`base_edge_drift_advisories=[]`、`unverified_morita_bridges=[]`。
2. **函子化插件 L1–L5 定律见证测试：通过（13/13 全部 OK）**。
   - `python3.11 -m unittest discover -s tests -v` 执行 `tests/test_probe_plugin.py`（5 项）与 `tests/test_theory_geometry_contract.py`（8 项），共 **13 项测试全部通过**，耗时 `1.133s`，退出码 `0`。
3. **概念架构工作台目录核验（`concept_workbench`）：通过（5/5 全部 OK）**。
   - `check --root . --catalog catalog.py` 返回 `clean: true, issues: []`；`verify --root . --catalog catalog.py` 执行 5 项见证与结构校验全部通过，耗时 `0.005s`。
4. **未验证与跨专员衔接边界（诚实声明）**：
   - 本次收验时刻，仓库内仅写入合契名下两份独占文件，未触碰 `/Applications/OpenMausBot.app`、未修改 `omb_plugins/probe/plugin.py`（SHA-256 `6313df12a79410cee8cc48aa6352c9f65c32d605841a4aa7eace31916b3eaf81`）或 `ui-suite/`。
   - 并行专员名下的 `PATCHSET_LEDGER.md`、`openmausbot-src/server/mcp-tool-schema-plugin.test.ts`、`openmausbot-src/server/plugin-context.ts`、`omb_plugins/probe/daemon.py` 与 `plugin.py` 的 `probe_geometry_*` 工具增量扩展在本报告落盘时尚未出现在工作区，因此**宿主 TS 单测与 `plugin.py` 几何工具导出包装尚未在本次运行中覆盖**，须待对应专员落盘后执行联调补测。

---

## 二、四站点 `probe-site check` 与 `math-tutor` 新几何实测证据

### 2.1 四站点基准 `probe.check` 实测汇总

执行命令：`for s in math-tutor ipc-dev omb-evolution omb-host-src; do probe-site --site "$s" check; done`（与 `TestFourSitesLiveContracts.test_four_sites_probe_check_zero_errors` 同步验证）：

| 站点 | 探测模式 / Schema | 实测规模与挂载状态 | 退出码 / 结果 |
| :--- | :--- | :--- | :--- |
| `math-tutor` | `fibration` / `universal-tree/1` | `25` 节点、`54` 边、`16` 文档；`context_sheaf=PartialCoverage (4/25)`；`diagnostic_solidity=(L1:9/25, L2:0/25, L3:0/25, L4:0/25)`；`theory_geometry=(1-cells:35, squares:8)` | `0` / `OK` |
| `ipc-dev` | `fibration` / `relative-development-tree/1` | `91` 节点、`196` 边、`82` 文档（未挂载 `theory_geometry` sidecar，零干扰兼容） | `0` / `OK` |
| `omb-evolution` | `fibration` / `probe-site/1` | `6` 节点、`8` 边、`3` 文档；`context_sheaf=PartialCoverage (4/6)`（`open_world=true, adopted=false`） | `0` / `OK` |
| `omb-host-src` | `cover` / `probe-site/1` | `6` 局部邻域、`3` 覆盖族、`21` 已核验源码种子、`0` 过期观察；调用 `probe.geometry.check` 精确抛出 `not_a_fibration_site` | `0` / `OK` |

### 2.2 `math-tutor` · `theory-geometry/1` 几何引擎细项实测

执行命令：`probe-site --site math-tutor geometry check --json` 及 `probe.geometry.show / decompose / path`：

1. **1-态射与 2-胞腔统计**：
   - `doctrine_nodes_count = 25`、`morphisms_count = 35`、`pushout_squares_count = 8`（`SQ-01-INFTY-TOPOS` 至 `SQ-08-LEAN-COMPILATION`）；
   - 六类本原算子分布：`G1: 5`、`G2: 5`、`G3: 3`、`G4: 2`、`G5: 16`、`G6: 4`；
   - 二阶相容律分布：`strict_commuting: 1`、`invertible_mate: 4`、`lax_cofiber_gap: 3`、`oplax_cofiber_gap: 0`、`obstruction_open: 0`；
   - 带标签底边覆盖率：`tagged_manifest_edge_coverage = 18/18 (100.0%)`；
   - 核验状态：`ok: true`、`strict_ok: true`、`structural_errors: []`、`broken_anchors: []`、`base_edge_drift_advisories: []`、`unverified_morita_bridges: []`；
   - 边界标记：`open_world: true`、`truncation_level: 0`、`adopted: false`。
2. **正交拆解与诊断耦合路径（`decompose` / `path`）**：
   - `probe.geometry.decompose(target="M6.3", depth="L2")`：无环迭代推出分解树（`SQ-08-LEAN-COMPILATION` 等多阶段阶段表 `stages >= 2`），`diagnostic_solidity_available = true`；`stop_at_solid=True` 在 `F0.4 @ L1` 处正确识别稳固前沿（`F0.1` 等已固节点）；
   - `probe.geometry.path(target="M5.1", depth="L2")` 与 `target="M6.3"`：均运行在 `mode = "diagnostic_coupled"`，`theory_geometry_coupling` 报告 `35` 条 1-态射与 `8` 个方块，`open_world = true`、`truncation_level = 0`、`adopted = false`。
3. **只读快照与前端数据一致性**：
   - `build_probe_plugin_spec().ui_snapshot_builder(None)` 返回全部 4 站点只读快照，所有站点均携带 `open_world=True, adopted=False`；
   - [`ui-suite/live-data.json`](../ui-suite/live-data.json)（SHA-256: `c890d3274293077b60c6af44de0dfd49b0443c4ceeae46d5a98c957efe112dc0`）中 `math-tutor` 节点数 `25`、边数 `54`，`theory_geometry_detail` 含 `25` 个 `doctrine_nodes`、`35` 条 `morphisms`、`8` 个 `pushout_squares`，且 `open_world=True, truncation_level=0, adopted=False`。

---

## 三、函子定律（L1–L5）自动化见证矩阵

所有变更与负例测试均在 `TemporaryDirectory` 隔离站点 `iso-geom` 中执行，对真实注册站点零写入：

| 定律 | 测试用例 | 核验内容与实测判据 | 状态 |
| :--- | :--- | :--- | :--- |
| **L1** 恒等与语境增量幂等律 | `test_context_delta_idempotence`<br>`test_l1_context_delta_sha256_watermark_idempotence` | 同 `(site, active_target, view, focus)` 且 `last_seen_sha256` 一致时折叠为紧凑单行标记（`unchanged=True`），不改清单字节；切换目标或修改清单 SHA-256 立即重放完整受控块（`<= max_context_chars`） | **PASS** |
| **L2** 有序复合非交换律 | `test_mutate_then_observe_non_commutativity`<br>`test_l2_ordered_composition_and_staleness_conflict` | `observe -> mutate -> observe` 前后节点状态与 `revision_sha256` 严格相异；旧 `expected_sha256` 写入触发 `staleness_conflict`（`manifest_sha256_mismatch`）且零写盘；`put_morphism` 前后 `geometry.check/show` 可见态射数 `4 -> 5` | **PASS** |
| **L3** 只读门禁与失败原子律 | `test_readonly_and_invalid_mutation_atomicity`<br>`test_l3_readonly_effect_isolation_and_failure_atomicity` | `read_only=True` 拒绝全部 `MUTATE` 工具（`authority_declined`）并拒绝 `probe.geometry.init / put_morphism / put_square`（`read_only_server`）；成环方块触发 `cyclic_pushout_square`、成环依赖触发 `domain_rejection`，manifest 与 geometry store SHA-256 100% 不变 | **PASS** |
| **L4** 跨引擎 Schema 零丢失保持律 | `test_provider_safe_schema_completeness`<br>`test_l4_cross_engine_schema_sanitization_on_theory_geometry_payloads` | `F_Tool.list_tools()` 导出工具嵌套 Schema 含 0 个严格引擎敌对关键字（`additionalProperties / maxItems / minItems / maxLength / minLength / pattern / $schema`）；对 `theory-geometry/1` 深层嵌套参数执行 `sanitize_schema_for_providers` 下沉为 `Constraints:` 契约说明，同时 `validate_against_full_schema` 仍精确拦截未知字段、超长字符串与超限数组 | **PASS** |
| **L5** 开放世界与未采用态诚实标记律 | `test_open_world_and_live_registered_sites`<br>`test_l5_open_world_and_adoption_flags_preserved` | `F_Tool` 全观测/变更结果、`F_Context` 元数据与文本头、`F_UI`（`UiSurfaceManifest` + 4 站点实时快照）及 `probe.geometry.check / show / decompose / path` 全部严格保持 `open_world=True, adopted=False`（几何层另保持 `truncation_level=0`） | **PASS** |

---

## 四、实测命令与工作台校验原始日志摘要

1. **全量单元测试**：
   - 命令：`/Users/wangyiliang/.local/bin/python3.11 -m unittest discover -s tests -v`
   - 结果：`Ran 13 tests in 1.133s — OK`（退出码 `0`）。
2. **概念架构工作台（`concept_workbench`）目录一致性与验证**：
   - 命令：`PYTHONPATH="/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench:/Users/wangyiliang/Desktop/functorial-kit/python" /Users/wangyiliang/.local/bin/python3.11 -m concept_workbench.cli check --root . --catalog catalog.py`
   - 结果：`{"command": "contributions check", "clean": true, "issues": [], "changed_paths": []}`（退出码 `0`）。
   - 命令：`... -m concept_workbench.cli verify --root . --catalog catalog.py`
   - 结果：`Ran 5 tests in 0.005s — OK`（含 `strips-hostile-keywords-and-retains-constraints`、`lists-eight-derived-probe-tools`、`laws-L1-to-L5-end-to-end`、`kit.structure:catalog`、`report-completed`）。

---

## 五、Wave 1 下一步联调门禁建议

1. 待 **@拓维** 落盘 `PATCHSET_LEDGER.md` 与 `openmausbot-src/server/mcp-tool-schema-plugin.test.ts`、**@枢接** 在 `omb_plugins/probe/plugin.py` 与 `openmausbot-src/server/plugin-context.ts` 合入 `probe.geometry.*` 工具及 `PATCH-004` 宿主通道、**@Koda** 落盘 `omb_plugins/probe/daemon.py`、**@绘境** 落盘前端 TSX 组件后，由合契补充执行：
   - TypeScript / Node 侧 `mcp-tool-schema-plugin.test.ts` 与 `plugin-context.ts` 回归；
   - `plugin.py` 新增工具的 `concept_workbench sync/check/verify` 与 L3/L4 复测；
   - OpenMausUI 宿主组件 A19.1–A19.6 交互与恢复验收。
