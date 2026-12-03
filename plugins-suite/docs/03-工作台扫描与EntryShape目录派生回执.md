# 概念架构工作台扫描（`scan / materials`）与 `EntryShape` 目录派生回执

- **核验时间**：2026-11-27 16:38（Asia/Shanghai）
- **问题起因**：初版 Wave 0 基线系直接阅读 `probe_site` 源码手写 `PluginContributionSpec` 与静态台账，未运行概念架构工作台（`concept_workbench 0.7.1`）的 `scan / materials` 静态发现，亦未通过 `EntryShapeRegistry` + `catalog.py` 走 `sync / check / verify` 机械派生注册表。本轮已全量补齐并闭环。

---

## 一、`tooling/probe-site` 原库工作台扫描结果

对 `concept-architecture-workbench/tooling/probe-site` 全部 10 个核心模块执行只读 `python.sync-function.v1` 入口扫描（零模块导入，纯 AST + SHA-256 源码快照定位）：

- **扫描总计**：共识别 **73** 个公开顶层函数，`diagnostics = 0`；
- **内置单参同步形状（`python.sync-function.v1`）直接支持项（17 项）**：
  - 站点初始化与局部描述：`init_fibration_site`、`init_localization_site`、`describe_localization`、`unregister_site`；
  - 纤维化投影与渲染：`progress_summary`、`render_mermaid`、`render_progress_markdown`；
  - 环境与状态加载：`infer_default_root`、`site_probe_kind`、`is_fibration_site`、`mount_site_env`、`load_context_store`、`load_symbol_ledger_file`、`normalize_symbol_bridge`、`check_interleaved_dossier_structure`、`load_diagnostic_store`。
- **内置单参形状不支持项及精确结构原因（56 项）**：
  - `multiple_required_parameters`：**40 项**（如 `dispatch_command(manifest_path, payload, *)`、`validate_localization_site(data, env, roots)`、`read_localization(data, env, roots, *)`）；
  - `multiple_required_parameters, required_keyword_only`：**12 项**（如 `add_local`、`add_cover`、`record_observation` 等带显式关键字契约的原子变更函数）；
  - `no_required_parameters`：**3 项**（如 `probe_home()`、`registry_path()`、`load_registry(*, include_legacy=True)`）；
  - `required_keyword_only`：**1 项**。

**架构结论**：上述扫描证据从语法与契约结构上证明，`probe-site` 的多参命令分发与三端投影不能强塞入单参函数形状 `python.sync-function.v1`，而应按工作台《贡献与验证接口参考》§入口规则，由插件宿主侧注册专门的 **`omb.plugin-spec.v1` `EntryShape`** 承载。

---

## 二、`openmausbot-plugins` 接入工作台 `EntryShape` 与 `catalog.py` 实测回执

已在 [`omb_plugins/core/workbench_shape.py`](../omb_plugins/core/workbench_shape.py) 与 [`catalog.py`](../catalog.py) 完成正式工作台目标接线：

1. **新增并注册 `omb.plugin-spec.v1` 入口形状（支持只读 AST 扫描）**：
   - `shapes --root . --catalog catalog.py` 输出 5 个显式注册形状（含内置 `python.sync-function.v1` 与新增 `omb.plugin-spec.v1`，二者 `scan_supported = true`）；
   - `scan --root . --catalog catalog.py --shape omb.plugin-spec.v1 omb_plugins/probe/plugin.py` 在不导入业务代码的前提下，基于 AST 精准识别 `build_probe_plugin_spec`（`sha256=a4afe871...`，`supported=true`），并准确将非规格工厂函数 `export_ui_bundle_data` 标记为 `return_not_PluginContributionSpec`；
   - `scan --root . --catalog catalog.py --shape python.sync-function.v1` 精准识别 `sanitize_schema_for_providers`、`derive_agent_tools`、`derive_ui_surface_manifest`、`handle_rpc_message` 四项单参态射（`supported=true`）。
2. **`catalog.py` 三项原生贡献组合与机械同步（`sync / check`）**：
   - 通过 `select_python_entry` 与 `select_omb_plugin_entry` 静态选点，编译组合 `omb.core.schema-sanitizer`、`omb.probe.mcp-rpc-entry`、`omb.probe` 三条 `NativeContribution`；
   - 运行 `concept-workbench sync --root . --catalog catalog.py` 机械派生生成 `.functorial/contributions.json`、`registries/ports.json`（含 `F_Tool / F_Context / F_UI / PythonProjectInvoker`）与 `registries/failures.json`（闭合失败族 `omb.plugin`），随后 `concept-workbench check` 返回 `clean: true, issues: []`。
3. **工作台原生验证器（`verify`）全量通过**：
   - `concept-workbench verify --root . --catalog catalog.py` 执行全部 5 项计划（含 Schema 净化见证、MCP 8 工具导出见证、`omb.probe` L1–L5 端到端定律见证与 `kit.structure:catalog`），耗时 `0.005s`，退出码 `0`。
