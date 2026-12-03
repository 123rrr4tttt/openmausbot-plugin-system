# 首发插件规格：`omb-plugin-probe`（Probe 事务工作组织套件）

- **插件标识**：`omb.probe`（版本 `0.1.0`，协议格式族 `omb.plugin.probe.v1`）
- **底层权威事实源**：概念架构工作台 [`tooling/probe-site`](../../concept-architecture-workbench/tooling/probe-site/README.md)（`~/.local/bin/probe-site`，挂载于 `anima-env` 之上，兼容 `probe-site/1`、`context-sheaf/1`、`diagnostic-solidity/1`、`universal-tree/1` 与 `relative-development-tree/1`）
- **三大交付目标**：
  1. **OpenMausBot Agent 工具接口（$F_{\mathrm{Tool}}$）**：让任意机器人在对话或后台任务中原生发现、规划、核查、组织事务工作树与局部材料覆盖；
  2. **OpenMausBot Agent 上下文接口（$F_{\mathrm{Context}}$）**：让用户在 UI 选定的当前事务焦点、完成判据（`done_when`）、前置依赖与伴随语境实时、按预算增量注入当前对话回合；
  3. **OpenMausUI 可视化套件（$F_{\mathrm{UI}}$）**：在右侧栏 `PlacesRail` 与对话内嵌卡片中提供直观的事务拓扑图、局部覆盖监控、语境补丁浏览与交互式事务推进工作台。

---

## 一、领域构造草图（Functorial Sketch of `omb.probe`）

依据《函子化编程基础》，首先明确 `probe` 在事务工作组织场景中的三类结构区分，绝不把信息管理混同于自动执行权限：

1. **事务组织方法（Method）**：
   - 面对尚未定型、无固定先后图的探索性事务，采用**一般探测局部化与覆盖站点（`localization / cover`）**：围绕课题划定局部材料邻域 `locals`（绑定原文档/代码锚点 `seeds`）与多视角对比覆盖 `covers`，通过 SHA-256 追踪材料变动导致的观察过期（`stale_observations`）；
   - 面对具有明确交付关系与验收判据的推进型事务，采用**纤维化特例子服务（`fibration`）**：以节点（`id, title, scope, done_when, status`）与有向依赖边（`requires` + `deliverable`）构成索引基底，以原文档章节角色（`formal / design / impl / test`）构成纤维截面，自动派生可执行前沿（`frontier`）与规格缺口（`gaps`）。
2. **权威信息结构（Information Structure）**：
   - 站点注册表 `~/.local/share/probe-site/registry.json` 与各站点 `manifest.json`（及可选挂载的 `context-sheaf-store.json`、`diagnostic-solidity-store.json`）由 `probe-site` 独占写权限并通过 `save_json_atomic` 原子持久化；
   - OpenMausBot 插件宿主、上下文构造器与 OpenMausUI 套件均只持有**带 `manifest_sha256` 基准的只读投影或待提交草稿**。
3. **显式变更边界（Execution Boundary）**：
   - 全部 8 个对外能力严格二分：**4 个纯只读观察原语**（任何审批模式下均可安全调用）+ **4 个显式状态变更原语**（仅在 Full Access 或用户显式确认意图时放行，且强制经 `probe-site` 执行 DAG 无环、引用存在性与 SHA-256 原子校验）。

---

## 二、Agent 工具接口契约（$F_{\mathrm{Tool}}$：8 个同源派生工具）

所有工具均由 [`omb_plugins/probe/plugin.py`](../omb_plugins/probe/plugin.py) 中的单一 `PROBE_PLUGIN_SPEC` 自动派生，参数 Schema 经跨引擎净化保证在 Gemini / Claude / Codex 全系列模型下零丢失挂载：

| 工具名 | 效果级别 | 映射 `probe-site` 原能力 | 核心职责与返回结构 |
| --- | --- | --- | --- |
| `probe_sites_overview` | `OBSERVE` (`readOnly`) | `probe.list` + `probe.check` + `fibration.summary` / `probe.describe` | 列出本机全部已注册事务站点；指定 `site` 时返回站点类型、节点/邻域统计、完成率、前沿节点与健康核验结果 |
| `probe_work_plan` | `OBSERVE` (`readOnly`) | `fibration.plan` + `fibration.gaps` + `fibration.render` | 计算指定事务站点（或目标子图、指定深度 `depth`）的依赖感知推进计划、当前可执行前沿、阻塞链、规格缺口与 Mermaid 拓扑源码 |
| `probe_work_inspect` | `OBSERVE` (`readOnly`) | `probe.read` + `fibration.show` + `fibration.package` | 按 `local / source / catalog / manuscript / citations` 五种零拷贝视图读取指定事务节点或局部邻域/覆盖族的 `scope`、`done_when`、前置依赖包与原文档切片 |
| `probe_context_resolve` | `OBSERVE` (`readOnly`) | `probe.context.resolve / list / check` + `probe.diagnose.show / plan_probes` | 解析节点或局部邻域的 $k$-跳伴随语境补丁（`context-sheaf/1`）、粘合相容性及稳固度诊断状态（`diagnostic-solidity/1`） |
| `probe_site_bootstrap` | `MUTATE` | `init` + `register` | 为新专项事务初始化 `fibration` 或 `localization / cover` 清单并注册为具名站点 |
| `probe_fibration_organize` | `MUTATE` | `fibration.node.add / update` + `fibration.edge.add / remove` + `fibration.link` | 在纤维化事务站点中新增或修订事务节点、增删带 `deliverable` 契约的依赖边、绑定原文档章节 |
| `probe_progress_record` | `MUTATE` | `fibration.progress` + `fibration.sync` | 记录某事务节点的状态变更、校验结论、下一步焦点与证据列表，支持原子同步回目标 Markdown 看板区块 |
| `probe_local_organize` | `MUTATE` | `probe.local.add` + `probe.cover.add` + `probe.observe.record` + `probe.context.put / glue` | 在局部化站点中维护工作邻域、多视角覆盖族、SHA-256 绑定观察记录，或写入/粘合伴随语境补丁 |

---

## 三、Agent 动态上下文接口契约（$F_{\mathrm{Context}}$：`probeContext.v1`）

### 3.1 前端随消息提交的轻量选择句柄

当用户在 OpenMausUI 的 `Probe` 面板中点击 **「绑定到当前对话」** 或选中某个事务节点并发消息时，`POST /api/bots/:botId/messages` 请求体携带如下严格类型化句柄（不含正文冗余拷贝）：

```json
{
  "format": "omb.plugin-context.probe.v1",
  "site": "omb-evolution",
  "active_target": "W1-PROBE-CTX",
  "view": "local",
  "focus": "pluginContexts",
  "last_seen_sha256": null,
  "draft_note": "准备先对齐 delta-context.js 的水位折叠逻辑"
}
```

### 3.2 服务端注入回合提示词的结构化截面与增量守卫

服务端 `ProbeContextProvider` 根据句柄实时调取 `probe-site` 计算当前 `manifest_sha256`：

1. **首次绑定或底层清单/目标已更新时**（`last_seen_sha256 != manifest_sha256`）：生成紧凑有界（硬上限 `3200` 字符）的结构化块：
   - **事务身份头**：`[Active Probe Work Context · site=omb-evolution · kind=fibration · sha256=8f3c...]`；
   - **焦点事务契约**：目标节点 ID、标题、当前状态、`Scope`、明确的完成判据 `Done When`；
   - **依赖与前沿态势**：直接前置节点及交付物状态、当前全站可执行前沿列表、是否存在过期引用告警；
   - **原稿定位与伴随语境**：关联文档路径与章节锚点、1 跳 `context_sheaf` 关键补丁摘要，以及用户在面板中暂存的 `draft_note`（显式标为未提交草稿）。
2. **连续对话且站点哈希与焦点均未变化时**（`last_seen_sha256 == manifest_sha256`）：依据定律 **L1（恒等与语境幂等律）**，仅输出单行见证：
   - `[Active Probe Work Context unchanged · site=omb-evolution · target=W1-PROBE-CTX · sha256=8f3c...]`。

---

## 四、OpenMausUI 可视化套件规范（$F_{\mathrm{UI}}$：`Probe Work Suite`）

严格遵循《桌面插件统一视图规范》（v0.13）“按操作对象 → 用户动作 → 原能力执行 → 结果反馈设计，不从后端字段机械堆砌表单”的原则，提供一套同时适配 **右侧栏 `PlacesRail` 常驻面板** 与 **对话内联交互卡片** 的可视化套件：

### 4.1 界面分区与核心交互流

1. **顶栏：事务站点导航与新鲜度基准栏**
   - 站点下拉切换（实时读取注册表：`omb-evolution` / `ipc-dev` / `math-tutor` 等）；
   - 模式标识徽章（`Fibration 事务依赖树` vs `Localization 局部覆盖站点`）、节点完成度胶囊（如 `1/6 已完成 · 2 进行中 · 3 待启动`）与 `SHA-256` 校验绿灯/过期黄灯。
2. **主视图区（三态切换，保留滚动与选中焦点）**
   - **Tab 1 · 事务拓扑与推进前沿（Topology & Plan）**：
     - 顶部展示「当前推荐推进前沿（Ready Frontier）」快捷卡片；
     - 主体渲染交互式分层有向图（SVG / Mermaid 几何布局）：节点按状态区分视觉语义（不依赖纯颜色：附状态图标与文字标签），点击任一节点高亮其上游前置链与下游影响链；
   - **Tab 2 · 局部邻域与原稿切片（Locals & Source Slices）**：
     - 针对 `localization/cover` 站点展示 `locals` 种子锚点、`covers` 覆盖组合与 `stale_observations` 过期核查；针对 `fibration` 站点展示选中节点绑定的 `formal / design / impl / test` 原文档零拷贝预览；
   - **Tab 3 · 伴随语境层与稳固度（Context Sheaf & Solidity）**：
     - 展示站点挂载的 `context-sheaf/1` 补丁卡片、粘合边与下降检查状态，以及 `diagnostic-solidity/1` 深度覆盖矩阵（原样呈现 `open_world: true, adopted: false` 边界标记）。
3. **详情抽屉与对话联动栏（Inspector & Turn Context Bar）**
   - 展示当前选中事务的完整 `Scope`、`Done When`、前置交付物列表与历史进度流水（`progress_log`）；
   - **「设为当前对话事务焦点」按钮**：一键生成并激活 `probeContext.v1` 语境胶囊，实时可展开预览即将注入 Agent 的精确上下文文本；
   - **「登记推进进展」折叠抽屉**：支持填写阶段摘要、检查结论与证据锚点并生成显式变更命令（失败或冲突时完整保留草稿输入，绝不清空）。

### 4.2 A19 通用验证对齐矩阵

| 检查标识 | 在 `Probe Work Suite` 中的落实设计 |
| --- | --- |
| **A19.1 可用呈现** | 适配宽屏双栏与右侧窄栏（`360px–520px`）自动折叠切换，长 `done_when` 与原稿摘要自然换行可滚动，浅深色主题自适应 |
| **A19.2 互动安全** | 中文输入法组合（IME composition）期间按 Enter 不误触提交；Escape 关闭浮层不丢草稿 |
| **A19.3 反馈与恢复** | 切换站点或节点时核对请求基准，防止迟到异步响应串写详情；只读拒绝或校验报错就近呈现并保留草稿 |
| **A19.4 业务效果** | 切换视图、高亮路径、预览语境均为纯本地呈现，不写文件；仅显式提交进度/节点动作才经 `probe-site` 原子落盘并读回新 SHA-256 |
| **A19.6 来源与阅读** | 每个节点与语境补丁均精确展示原仓库根与文件路径锚点，无锚点处如实标注范围，不伪造链接 |
