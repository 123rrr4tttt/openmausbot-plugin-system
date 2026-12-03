# OpenMausBot 核心演进与函子化插件补丁台账（`PATCHSET_LEDGER.md`）

> **台账定位**：本文件为 `openmausbot-plugins` 工程（OpenMausBot 核心构架重构与函子化插件体系）的权威补丁与合入台账，由后勤部门 **拓维**（OpenMausBot 核心演进与拓展架构负责人）统一维护。
>
> - **更新日期**：2026-11-28（Asia/Shanghai · Wave 2.1 收口更新）
> - **工程正本目录**：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins`
> - **沙箱上游源码基线**：`openmausbot-src/`（上游 `main` commit `c011448`，已由工作台 `typescript.observation.v1` 完成 247 源文件 / 414 声明 / 341 模块引用边静态扫描，注册为开覆盖探测站点 **`omb-host-src`**，清单 [`omb-host-src-manifest.json`](omb-host-src-manifest.json)）
> - **本机桌面正式版 `v0.1.181` 实装台账对照**：`/Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/PATCHSET_LEDGER.md`（当前本机 `/Applications/OpenMausBot.app` 已装 `v0.1.181` 补丁集 `001–006`，`CDHash=65143887be57f17f4fbeadceae32e489ed2e7c2a`；官方 `0.1.181` 原始备份保持原样未触碰）
> - **安全红线**：所有插件与构架补丁开发、验证仅在隔离沙箱源码目录 `openmausbot-src/` 与 `openmausbot-sandbox/` 中执行；**严禁直接修改运行中的 `/Applications/OpenMausBot.app`、用户数据目录 `~/.openmausbot`、官方 `0.1.181` 备份及只读数学几何原稿 `theory-geometry-store.json`**。

---

## 一、补丁总览与双轨编号映射（`PATCH-001` ～ `PATCH-005`）

本工程架构轨（`openmausbot-plugins`）登记 `PATCH-001`～`PATCH-005` 五大核心补丁族；为避免与本机桌面 `v0.1.181` 实装补丁队列（`0001`–`0007`）发生编号歧义，下表明确给出双轨映射与上游吸收状态：

| 架构补丁编号 | 补丁名称与核心目标 | 对应开覆盖族（`omb-host-src`） | 涉及核心模块 / 写面 | 本机 `v0.1.181` 桌面补丁集对照 | 当前状态（`openmausbot-src @ c011448`） | 责任专员 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`PATCH-001`** | **Antigravity CLI 55 KB 会话工具预算修复（Gemini `#7578` + 全会话代理纳管）** | 预算前置底座 | `server/tool-list-budget.ts`, `server/drivers/own-mcp-session-budget.ts`, `server/drivers/session-tool-budget.ts`, `server/tool-list-share.ts`, `server/mcp-bridge.ts`, `server/connector-proxy.ts`, `server/mcp-gate.ts`, `server/mcp-remote-proxy.ts` | 对应桌面 `PATCH-001`（`#7578` 向后移植）+ 桌面 `PATCH-003`（全会话 55 KB + `:tight` 扁平化） | 上游 `c011448` 已内置 `#7578` 及 `session-tool-budget` 核心（`session-tool-budget.test.ts` 11/11、 `tool-list-share.test.ts` 7/7 通过）；合流升级时需核对 `:tight` 与 `local-computer-proxy` 增量差异 | 拓维 |
| **`PATCH-002`** | **右侧栏文件夹目录浏览、基础 IDE 与统一文件视图家族** | 工作区拓展底座 | `server/workspace-explorer.ts`, `server/routes/workspace-explorer.ts`, `server/request-auth.ts`, `server/index.ts`, `src/components/WorkspaceExplorer.tsx`, `src/components/ComputerFilesPane.tsx`, `src/lib/workspace-explorer-open.ts` 等 | 对应桌面 `PATCH-002`（MVP）+ `004`（可调分栏）+ `005`（现代视觉）+ `006`（Cursor 去框）+ `007`（统一文件点击直达） | 桌面 `v0.1.181` 侧已验收归档（`001–006` 已实装，`007` 候选包就绪）；待上游升版时作为独立右侧栏 IDE 补丁族重基，与 `PATCH-005` 的 `PlacesRail` 入口零冲突协同 | 拓维 |
| **`PATCH-003`** | **跨引擎工具 Schema 完备净化层（严格引擎零静默丢弃 + 服务端完整校验保留）** | **`C_PATCH003_SCHEMA`**（`L_SCHEMA_GATE` $\cup$ `L_MCP_HOST`） | `server/mcp-tool-schema.ts`、`server/mcp-tool-schema-plugin.test.ts`、`server/tool-schema-profile.ts`、`server/mcp-schema-validator.ts`、`server/mcp-registry.ts`、`server/mcp-gate.ts`、`server/mcp-bot-servers.ts` | 架构轨独立隔离封板（暂不合入桌面正式版） | **`isolated-verified`（Wave 2 封板就绪）**：`L_SCHEMA_GATE` + `L_MCP_HOST` 五段管线全绿（Vitest 31/31 + 网关 37/37 + 注册表 39/39 通过） | 拓维（主控）<br/>枢接（`L_MCP_HOST` 联调） |
| **`PATCH-004`** | **通用可组合 `pluginContexts` 回合语境注入链与 SHA-256 水位幂等折叠** | **`C_PATCH004_CONTEXT`**（`L_MCP_HOST` $\cup$ `L_CONTEXT_PIPE` $\cup$ `L_COMPOSER_PILL`） | `shared/plugin-context.ts`、`server/plugin-context.ts`、`server/data-context.ts`、`shared/data-context.ts`、`server/delta-context.ts`、`server/routes/bot-messages.ts` 及两处交集核 | 架构轨独立隔离封板（暂不合入桌面正式版） | **`isolated-verified`（Wave 2 封板就绪）**：全链路 `pluginContexts` 水位折叠与 `dataContext` 100% 向后兼容（后端 14 套件 285/285 通过） | 枢接（内核/守护）<br/>拓维（合入审定） |
| **`PATCH-005`** | **OpenMausUI `PlacesRail` 可插拔工作面宿主槽（`PluginSurfaceSlot`）、`Active Context Pill` 与单源流形纯内核** | **`C_PATCH005_SURFACE`**（`L_COMPOSER_PILL` $\cup$ `L_PLACES_RAIL` $\cup$ `L_CHAT_APPS` $\cup$ `L_MANIFOLD_KERNEL`） | `shared/probe-manifold/*.ts`（单源纯内核 `v2.1.0`）、`src/components/ProbeManifoldDrawer.tsx`、`src/components/PluginContextPill.tsx`、`src/components/PlacesRail.tsx`、`src/components/ChromeRail.tsx`、`src/components/PluginsPanel.tsx`、`shared/data-surface.ts` 及 `L_COMPOSER_PILL` | 架构轨独立隔离封板（暂不合入桌面正式版） | **`isolated-verified`（Wave 2.1 增量封板就绪）**：单源内核 `v2.1.0` 接入 `readingDensity=1.00` 标准阅读基线、二维测度守恒扩容、度数/簇重整化与屏幕空间防叠字视距（Vitest 28 套件 457/457 + Python 28/28 + 实机 DOM 0 叠字） | 精简（单源内核）<br/>绘境（前端）<br/>观象（视觉）<br/>合契（收验） |

---

## 二、逐项补丁详细技术登记（`PATCH-001` ～ `PATCH-005`）

### `PATCH-001`：Antigravity CLI 55 KB 会话工具预算修复（Gemini `#7578` 与全会话代理纳管）
- **问题根因**：原生 Antigravity CLI（`agy acp` 1.5.x）对全会话所有 MCP 服务的工具定义总字节设有约 `58.7–60.6 KB` 静默截断线，超限后按工具体积从大到小丢弃（直接丢失 `coordinate_bots`、`trigger` 等高阶协作工具）。
- **核心边界**：
  - 在 `v0.1.181` 上：由 `0001-antigravity-cli-tool-budget-7578.v0.1.181.patch`（`#7578` 向后移植）与 `0003-antigravity-full-session-tool-budget.patch`（纳管 `local-computer-proxy` / `container-mcp` / `vps-container-mcp` / `connector-proxy` / `mcp-gate` / `mcp-remote-proxy` 与 `:tight` 扁平化）共同构成，已通过 163 项 Otto 实景模拟（`221,570 B → 54,893 B`）。
  - 在 `openmausbot-src/`（`c011448`）上：上游已原生合入 `server/tool-list-budget.ts`、`server/tool-list-share.ts` 与 `server/drivers/session-tool-budget.ts`（`ANTIGRAVITY_CLI_TOOL_BUDGET = 55_000`）。本轮核验 `tool-list-share.test.ts`（7/7）与 `session-tool-budget.test.ts`（11/11）全部通过。
- **退役与重放判据**：每次同步上游新 tag 时，检查上游是否已将本地电脑控制代理与全部插件 MCP 服务统一纳入 55 KB 共享预算；若仍有遗漏模块，则仅重放缺失代理的 `:tight` 增量补丁。

### `PATCH-002`：右侧栏文件夹目录浏览与基础 IDE 能力家族
- **问题根因**：原生 OpenMausUI 缺少面向研发项目的常驻目录树、多标签代码/Markdown 预览编辑与对话内文件链接直达能力。
- **安全与工程不变量**：
  1. `DATA_DIR` 严格执行**默认拒绝白名单**（仅允许 `workspaces/` 与 `task-workspaces/`），阻断内部密钥、配置与 `.backups/` 读取；
  2. 写盘保留原文件权限位（`0o600` / `0o755`），对目标文件及父目录拒绝 symlink 写入，保持 `loopbackMutationToken` 与 `mtimeMs` 乐观锁防覆盖；
  3. 界面遵循 Cursor 风格极简扁平去框规范（适配全部明暗皮肤），默认 `tree-right`（内容左·目录右），点击文件直达右侧栏文件视图。
- **与插件体系关系**：`PATCH-002` 与 `PATCH-005` 共存于右侧栏工作区，分别承担「文件系统与源码编辑」与「函子化插件工作面（如 Probe 拓扑流形）」，不得互相破坏 `PlacesRail` 导航状态与 `touch-actions.test.ts` 触控无障碍门禁。

### `PATCH-003`（`C_PATCH003_SCHEMA`）：跨引擎工具 Schema 完备净化层
- **定位与覆盖邻域**：`L_SCHEMA_GATE` + `L_MCP_HOST`（与 `PATCH-004` 相交于 `L_MCP_HOST`）。
- **核心改动（Wave 1 已在沙箱 `openmausbot-src/server/mcp-tool-schema.ts` 落盘）**：
  1. 新增导出 `PROVIDER_HOSTILE_SCHEMA_KEYWORDS`：`additionalProperties`、`maxItems`、`minItems`、`maxLength`、`minLength`、`pattern`、`$schema`；
  2. 新增导出无损净化器 `sanitizeSchemaForStrictProviders(schema)`：
     - 先经 `providerSafeInputSchema` 将顶层组合子（`anyOf / oneOf / allOf / not`）归一化为纯净 `type: "object"`；
     - 递归遍历所有嵌套层级（`properties`、数组 `items`、`$defs`/`definitions`、组合子分支），**严格区分 Schema 关键字与领域属性名（`SCHEMA_MAPS`）及字面值集合（`VALUES`：`enum / const / default / examples`）**，防止把同名业务字段（如参数名为 `pattern` 或 `maxLength`）误删；
     - 将剥离的约束以紧凑契约附注 `[Constraints: ...]` 下沉至对应字段的 `description`（含 `additionalProperties: false → strictly no unknown fields` 及对象型 `additionalProperties` 的紧凑类型摘要），不修改原输入对象，且满足严格幂等性；
  3. 在 `fitToolList(tools, profile, log)` 中为严格引擎 `profile.id === "gemini"` 接入前置净化与后置防回注清理 `stripHostileKeywordsOnly`（防止 `tool-schema-profile.ts` 在 `loosened / minimal` 降级路径中通过 `placeholder` / `topLevelOnly` 重新注入 `additionalProperties: true`），同时保持 `moonshot` 路径及原有全部 24 项 `mcp-tool-schema.test.ts` 零回归；
  4. 服务端入口继续基于未删减原权威 Schema 编译 `serverToolValidator`（Ajv `check === "full"`），确保模型侧 100% 挂载可见、服务端 100% 严格拦截越界调用。
- **文件与校验摘要（2026-11-27 实测）**：
  - `openmausbot-src/server/mcp-tool-schema.ts`：
    - 上游基线 SHA-256：`9e6eea6184299c717d465cf51d6b6f5479b695bcf07a6a672508445b938ceb8a`
    - Wave 1 净化后 SHA-256：`3d11e061aa1188025d8d87e42d64b70560583c09b3e8401f9e33cb216496508a`
  - `openmausbot-src/server/mcp-tool-schema-plugin.test.ts`（新建，覆盖函子插件与 `theory-geometry/1` 25 节点 / 35 条 `G1–G6` / 8 个二阶方块 `SQ-01..SQ-08` 复杂嵌套参数）：
    - SHA-256：`38521ba2a8d7e8df971766f5a72e5ac1a662a9c7f344da147727bb94d32c79dc`
  - 关联只读基准文件（本轮未改动）：
    - `openmausbot-src/server/tool-schema-profile.ts`（`1a07aa13dfaea18a485bf0a5b1badff31104bde14f6819d1e3fb8720b84d6bbd`）
    - `openmausbot-src/server/mcp-schema-validator.ts`（`8239a19de26ecf90aff690001cc23b1b9bc95d4dc7181722024c44c72718f968`）

### `PATCH-004`（`C_PATCH004_CONTEXT`）：通用可组合 `pluginContexts` 回合语境注入链
- **定位与覆盖邻域**：`L_MCP_HOST` + `L_CONTEXT_PIPE` + `L_COMPOSER_PILL`（左交 `PATCH-003` 于 `L_MCP_HOST`，右交 `PATCH-005` 于 `L_COMPOSER_PILL`）。
- **核心设计**：
  1. 独立新增 `openmausbot-src/server/plugin-context.ts`（由枢接实现），定义版本化插件上下文信封 `PluginContextEnvelope`（`format`、`pluginId`、`targetKey`、`revisionSha256`、`unchanged`、`promptBlock`、`openWorld: true`、`adopted: false`）与 SHA-256 水位幂等折叠核（函子定律 L1）；
  2. 将 `L_CONTEXT_PIPE` 中的硬编码 `DataContext` 泛化为 `pluginContexts: Record<string, VersionedEnvelope>`，并将既有 DuckDB 卡片 `dataContext` 保留为 `pluginContexts["omb.data"]` 的无损向后兼容投影；
  3. 对齐 `math-tutor` 升级后的 `theory-geometry/1`（25 `doctrine_nodes`、54 基础边、35 条 `G1–G6` 1-态射、8 个二阶方块 `SQ-01..SQ-08`），在 `F_Context` 中按预算（≤ 3200 字符）注入焦点节点的 `doctrine_family`、`truncation_regime`、关联 `G1–G6` 态射与二阶方块相容律/反例障碍。
- **基准文件 SHA-256（`c011448`）**：
  - `server/data-context.ts`：`4c4458e3d45aa541bc6ca307b7d29ed93d7a11234aa2c984a42bd144a9aeb91f`
  - `server/delta-context.ts`：`38d5d03e98862540266de4298744d235c922121d4e305faab4ae342ee1d8dd72`
  - `server/context-budget.ts`：`dd6e9c9ee0d3aa517e67850d1febaf3d7fd04fb757e9f39fb7148aa6f9a5f6a9`
  - `server/routes/bot-messages.ts`：`eaef75a8bf6dfc0a172001fb52bf060a2d3e7c54271d4d6daaa4d4c4f1b6dc26`
  - `shared/data-context.ts`：`cfd95731f8ba36e8fbadbff263c5bab061b0ab02e9d4972a51fa38e1e866b4e0`

### `PATCH-005`（`C_PATCH005_SURFACE`）：OpenMausUI `PlacesRail` 插件工作面槽与 `Active Context Pill`
- **定位与覆盖邻域**：`L_COMPOSER_PILL` + `L_PLACES_RAIL` + `L_CHAT_APPS`（与 `PATCH-004` 相交于 `L_COMPOSER_PILL`）。
- **核心设计**：
  1. 在 `src/components/` 新增独立组件 `ProbeManifoldDrawer.tsx` 与 `PluginContextPill.tsx`（由绘境依据观象的去方框化连续拓扑流形规范实现），支持 `theory-geometry/1` 二阶方块膜面（`strict_commuting ≃`、`invertible_mate ⇒✓`、`lax_cofiber_gap ⇒Δ`）与 `G1–G6` 1-态射渲染；
  2. 在 `PlacesRail.tsx`（`RAIL_SHOWN` / `shownPlaces`）增设声明式 `PluginSurfaceSlot`，并与 `server/chat-apps.ts` / `chat-apps-mcp.ts` 共享同一套只读快照流与审批写保护（严守 A19.1–A19.6 与 `open_world: true, adopted: false` 诚实边界律 L5）。
- **基准文件 SHA-256（`c011448`）**：
  - `src/components/PlacesRail.tsx`：`cbbf28e69c60e2dd07dfa5b955d9b65a71cb46360fb1638c6e3ed43e0a3e3492`
  - `src/components/ChromeRail.tsx`：`c75e68864c45f47d00cd83e424c0892d3c272426ac959c6af66f4defc71bc6b1`
  - `src/components/PluginsPanel.tsx`：`b70409a85bb6fd15230b120492415cba752ab0f9731d635ab43fa5b9a0a241ac`
  - `shared/data-surface.ts`：`906c95f2350b847963a872f1cfacce227cb25a295f6ba03697ebd3a4faa08fa6`
  - `server/chat-apps.ts`：`eb2d7f1fcb08ebdfa59da6856cc5d74230249ed62b5ad2b29df35ccdd37f0771`
  - `server/chat-apps-mcp.ts`：`1c6529854332c652cc52729dba649eb6cc78d94b1ea951ea6fa8c1750dc89089`
  - `shared/app.ts`：`fa3d65a726951c4765a2120e586848d7a5c24aeb48ed09ea179f9f6f60bedd2c`

---

## 三、两处源码 Čech 交集核（`L_MCP_HOST`、`L_COMPOSER_PILL`）冲突隔离与合入规范

根据 `omb-host-src` 静态扫描构建的 Čech 开覆盖神经图，三项核心插件构架补丁并非完全离散，而是精确相交于两处 1-单形交集核。**任何越界直接修改交集核文件或颠倒合入顺序的行为，均会导致补丁冲突或函子定律退化。**

```mermaid
flowchart LR
  C3["C_PATCH003_SCHEMA<br/>L_SCHEMA_GATE"] -->|"∩ 第一交集核"| K1["L_MCP_HOST<br/>mcp-registry / mcp-gate / mcp-bot-servers"]
  K1 -->|"工具表与审批边界"| C4["C_PATCH004_CONTEXT<br/>L_CONTEXT_PIPE"]
  C4 -->|"∩ 第二交集核"| K2["L_COMPOSER_PILL<br/>Composer / ComposerAttachments / DataResultChip"]
  K2 -->|"语境胶囊与IME安全"| C5["C_PATCH005_SURFACE<br/>L_PLACES_RAIL + L_CHAT_APPS"]
```

### 3.1 第一交集核：`L_MCP_HOST`（`C_PATCH003_SCHEMA` $\cap$ `C_PATCH004_CONTEXT`）

- **锁定文件与 `c011448` 基线 SHA-256**：
  - `server/mcp-registry.ts`（`f530d37de0d126eb796b2af07daab02b0ef21ff951aef5151a0d908a705e4b5a`）
  - `server/mcp-gate.ts`（`218d8b6f9fceb6287c3d5377b320ee0c2cae01e89583a08360bc6284951f9e81`）
  - `server/mcp-bot-servers.ts`（`256b0f809449d87ccc909aedfca23795f53e45985229d4d7429a439d87501946`）
- **核心耦合风险**：
  1. 若在 `mcp-gate.ts` 中先对上游工具做预算压缩/Schema 净化，再执行 `toolScope` 与只读审批过滤，会导致被过滤工具挤占预算或误放行 `MUTATE` 工具（违背定律 L3）；
  2. 若把净化后的 Schema 误传给 `serverToolValidator`，将丢失 `maxLength / maxItems / pattern / additionalProperties: false` 服务端校验（违背定律 L4）；
  3. 函子插件注册（`PATCH-004`）与跨引擎净化（`PATCH-003`）同时修改 `mcp-registry.ts` 易产生文本与语义双冲突。
- **冲突隔离与强制合入规范**：
  1. **严格单向依赖与合入序**：先合入 `PATCH-003` 在 `L_SCHEMA_GATE` 冻结的纯函数出口（`sanitizeSchemaForStrictProviders`、`fitToolList`、`createToolListNormalizer`），`PATCH-004` 仅通过导入调用接入 `L_MCP_HOST`，严禁在 `PATCH-004` 中分叉或覆写 `mcp-tool-schema.ts`；
  2. **不可违背的运行态五段管线顺序**：
     `[1. 插件与 MCP 注册发现]` $\to$ `[2. 剥离传给子进程的 listShare 并执行审批级别 / toolScope 权限过滤]` $\to$ `[3. 使用未删减原权威 Full Schema 编译 serverToolValidator 留存服务端]` $\to$ `[4. 面向严格引擎执行 sanitizeSchemaForStrictProviders + fitToolList]` $\to$ `[5. 执行会话级 55 KB listShare 预算拟合]`；
  3. **Wave 1 并发期写面隔离**：Wave 1 阶段严禁并行修改 `L_MCP_HOST` 三文件；`PATCH-003` 仅落盘 `mcp-tool-schema.ts` + `mcp-tool-schema-plugin.test.ts`，`PATCH-004` 仅落盘独立模块 `server/plugin-context.ts`，待双方单测全绿后由拓维在 Wave 2 统一执行 `L_MCP_HOST` 接线合入与冲突仲裁。
- **合入前强制验收项**：`mcp-tool-schema.test.ts`、`mcp-tool-schema-plugin.test.ts`、`mcp-schema-validator.test.ts`、`tool-list-share.test.ts`、`session-tool-budget.test.ts` 与只读 `MUTATE` 拒绝测试全部零失败。

### 3.2 第二交集核：`L_COMPOSER_PILL`（`C_PATCH004_CONTEXT` $\cap$ `C_PATCH005_SURFACE`）

- **锁定文件与 `c011448` 基线 SHA-256**：
  - `src/components/Composer.tsx`（`15fb11b6cd339060fc2aea4e2148d4193b7cc2a3d8e5cf6055b9e2b194a82f8b`）
  - `src/components/ComposerAttachments.tsx`（`456e759ce99ff9dd9d488e70f6e971834a4cdb2d89f79e6faddacad2fedf8525`）
  - `src/components/DataResultChip.tsx`（`0a939dbbdf0083eeebe65530925eff58b39e58585361376ed18650010c46e977`）
- **核心耦合风险**：
  1. 前端选中的事务节点胶囊与后端 `POST /api/bots/:botId/messages` 载荷结构失配，导致上下文丢失或破坏既有 `dataContext`（DuckDB 卡片）；
  2. 在 `Composer.tsx` 中引入新的交互元素时，极易破坏中文/日文输入法 IME 组合态保护（`isComposing || keyCode === 229` 期间按 Enter 误发送，违背 A19.2）；
  3. 切换对话线程或切换机器人时若未清理胶囊状态，会导致跨会话语境串台（违背 A19.3）。
- **冲突隔离与强制合入规范**：
  1. **契约冻结先行**：`PATCH-004` 先冻结 `shared/` 侧 `PluginContextEnvelope` 与请求体 `pluginContexts` 类型定义（并将 `dataContext` 保持为向后兼容别名），`PATCH-005` 的独立组件 `PluginContextPill.tsx` 严格面向该契约编程；
  2. **薄挂载原则**：`Composer.tsx` 与 `ComposerAttachments.tsx` 仅做最小化槽位挂载（与 `DataResultChip` 同构），所有 Probe 节点摘要渲染、展开预览、解绑按钮逻辑一律收敛在 `PluginContextPill.tsx` 内，严禁把插件业务逻辑写入 `Composer.tsx`；
  3. **Wave 1 并发期写面隔离**：Wave 1 阶段严禁并行修改 `L_COMPOSER_PILL` 三文件；绘境仅落盘 `ProbeManifoldDrawer.tsx`、`PluginContextPill.tsx` 与 `docs/10`，待 `PATCH-004` 后端路由与 `PATCH-005` 组件各自通过类型检查后，由拓维统一执行 `L_COMPOSER_PILL` 薄挂载合入。
- **合入前强制验收项**：既有 `DataResultChip` 零回归、IME 组合态 Enter 防误触测试、Escape 关闭预览不丢草稿、切线程自动重置胶囊状态、`touch-actions.test.ts` 与全皮肤对比度核验通过。

---

## 四、上游 OpenMausBot 升级与补丁重放标准操作规程（Upgrade & Replay SOP）

当官方 `milind-soni/OpenMausBot` 发布新版本时，严格按以下 **7 阶段规程**执行变基、冲突隔离与验证，禁止在脏沙箱目录直接打包上线：

### 阶段 1：上游快照与 `omb-host-src` 漂移静态扫描
1. 在干净隔离目录拉取上游目标 tag（如 `v0.1.xxx` 或新 `main` commit），保留原 `v0.1.181` 官方备份绝对不动；
2. 使用概念架构工作台 `tooling/typescript-native` 重扫新源码树，生成新版 `typescript-observation.json` 并比对 `omb-host-src-manifest.json` 中 6 个 `Local`（特别是 `L_MCP_HOST` 与 `L_COMPOSER_PILL`）的 `seed_hashes` 漂移清单。

### 阶段 2：补丁退役与吸收审计
- 逐一检查 `PATCH-001`～`PATCH-005`：
  - 若上游已原生完整包含某补丁能力并通过对应契约测试，在本台账中将其标记为 `retired` 并保留历史 `.patch` 归档；
  - 若上游仅部分吸收（如 `c011448` 吸收了 `#7578` 主体但未含严格引擎关键字下沉），则裁剪保留最小增量补丁。

### 阶段 3：按拓扑依赖序在纯净基线上重放补丁队列
严禁跳过依赖顺序，必须按如下拓扑序逐一执行 `git apply --check` 与 `git apply`：
1. **`PATCH-001`**（55 KB 会话工具预算底座，如上游未完全吸收）
2. **`PATCH-002`**（右侧栏 IDE 家族：`0002 → 0004 → 0005 → 0006 → 0007`）
3. **`PATCH-003`**（先 `L_SCHEMA_GATE`：`mcp-tool-schema.ts` + 单测；再按 §3.1 接缝入 `L_MCP_HOST`）
4. **`PATCH-004`**（先 `L_CONTEXT_PIPE`：`plugin-context.ts` + 路由兼容；再接 `L_MCP_HOST` 与 `shared/` 契约）
5. **`PATCH-005`**（先 `L_PLACES_RAIL` / `L_CHAT_APPS` 与独立 TSX 组件；最后按 §3.2 薄挂载入 `L_COMPOSER_PILL`）

### 阶段 4：两处 Čech 交集核冲突仲裁
- 若 `L_MCP_HOST` 或 `L_COMPOSER_PILL` 出现三方合并冲突，严禁凭直觉盲目接受单侧变更：
  - `L_MCP_HOST` 冲突以「权限先于预算、Full Schema 留存服务端、Strict Sanitize 面向模型」五段管线不变量为唯一仲裁基准；
  - `L_COMPOSER_PILL` 冲突以「`dataContext` 向后兼容 + IME 组合态安全 + 切线程重置」为唯一仲裁基准。

### 阶段 5：全量自动化门禁验证矩阵
在完成重放的纯净工作树中执行以下全部门禁（任一失败即阻断升版）：
1. **TypeScript / Vitest 核心与插件净化套件**：
   - `vitest run server/mcp-tool-schema.test.ts server/mcp-tool-schema-plugin.test.ts server/mcp-schema-validator.test.ts server/tool-list-share.test.ts server/drivers/session-tool-budget.test.ts`
   - UI 变更叠加 `touch-actions.test.ts` 及 `WorkspaceExplorer` / `Composer` 回归测试；
2. **静态质量与构建门禁**：
   - `oxlint --deny-warnings`（0 warnings / 0 errors）
   - `pnpm typecheck` & `pnpm i18n:check`
   - `pnpm build` & `pnpm build:server` & `smoke-packaged-server.mjs`；
3. **Python 函子定律与四站点新几何契约门禁**（由合契主验）：
   - `python3 -m unittest discover -s tests -p 'test_*.py' -v`（覆盖 L1–L5 定律与 `math-tutor` 25 节点 / 35 条 `G1–G6` / 8 个二阶方块 `SQ-01..SQ-08`）；
   - `~/.local/bin/probe-site check` 覆盖 `math-tutor`、`ipc-dev`、`omb-evolution`、`omb-host-src` 四站点零错误。

### 阶段 6：隔离沙盒 Live HMR 实机验证
- 将验证后的补丁合入长期隔离热更新沙盒 `openmausbot-sandbox/sandbox-src/`（独立端口 `18799` / Vite `15199` / 独立 `sandbox-data/` 与 `sandbox-userdata/logs/`），启动 `启动隔离测试版.command` 验证 `/api/health`、`HTTP 200`、Antigravity / 多引擎工具零丢失挂载、Probe 拓扑画布六皮肤呈现与 `Active Context Pill` 交互。

### 阶段 7：桌面正式版受控发布与双层回退（仅在用户明确要求安装时触发）
- 严格执行六阶段 Release Promotion SOP（见 `openmausbot-patches/docs/RELEASE_PROMOTION_SOP.md`）：
  1. 绝不直接打包 `sandbox-src/`，必须由纯净上游基线重放 `.patch` 清单产出候选 `.app` 并通过 `codesign --verify --deep --strict` 与隔离 HTTP 冒烟；
  2. 用户 `⌘Q` 退出后确认零进程占用，只读 `0700` 快照 `~/.openmausbot` 核心配置与已落盘 `messages.db`；
  3. 同卷 `renamex_np(..., RENAME_SWAP)` 原子替换，同时永久保留 **Tier-1（APFS 上一工作版）** 与 **Tier-2（官方原始 `0.1.181` 备份）** 一键回退入口，并记录新 `CDHash`。

---

## 五、Wave 1 实测验收记录（2026-11-27 · 拓维名下交付）

| 验证项 | 执行命令 / 范围 | 实测结果 | 备注 |
| :--- | :--- | :--- | :--- |
| 跨引擎 Schema 净化回归（原有） | `vitest run server/mcp-tool-schema.test.ts` | **PASS（24/24）** | `providerSafeInputSchema`、`createToolListNormalizer`、`moonshot`、分页 `ownTools` 零回归 |
| 函子插件与 `theory-geometry/1` 净化专项 | `vitest run server/mcp-tool-schema-plugin.test.ts` | **PASS（7/7）** | 覆盖 `G1–G6` 1-态射、`SQ-01..SQ-08`（`pushout / lurie_tensor / iterated_pushout`）、递归剥离 7 类关键字、属性名与字面值保护、幂等与不可变性、`gemini` 零静默丢弃（含 `cliDrops` 模拟）、`serverToolValidator` 全量 Ajv 严格校验保留 |
| 服务端 Ajv 校验器回归 | `vitest run server/mcp-schema-validator.test.ts` | **PASS（6/6）** | Draft-07 / Draft-2020-12 严格编译全绿 |
| 预算分摊与全会话丢弃防线 | `vitest run server/tool-list-share.test.ts server/drivers/session-tool-budget.test.ts` | **PASS（7/7 + 11/11）** | `fitToolList` 接入 `gemini` 净化后，全会话 55 KB 预算与 `cliDrops` 零回归 |
| 静态 Lint 门禁 | `oxlint --deny-warnings server/mcp-tool-schema.ts server/mcp-tool-schema-plugin.test.ts` | **PASS（0 warnings, 0 errors）** | 19ms 通过 |
| 运行态隔离核查 | `/Applications/OpenMausBot.app`、`~/.openmausbot`、`theory-geometry-store.json` | **未触碰（INTACT）** | 仅写入拓维独占三文件，未覆写其他专员文件 |

---

## 六、Wave 2 全案收口与独立隔离版本封板记录（2026-11-28 · `isolated-verified`）

> **封板策略（用户裁定）**：本轮 `PATCH-003`～`PATCH-005`、两处 Čech 交集核（`L_MCP_HOST`、`L_COMPOSER_PILL`）及零依赖单源纯内核 `openmausbot-src/shared/probe-manifold/` **暂不直接更新或合入本机正式运行的 `/Applications/OpenMausBot.app`**，完整保留在 `/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins` 作为独立隔离版本（状态标定：`isolated-verified`）。

### 6.1 核心单源纯内核与双端视图封板指纹
- **单源纯计算内核** `openmausbot-src/shared/probe-manifold/{contracts,oklch,physics,geometry,index}.ts` + `ui-suite/probe-manifold-kernel.js`：
  - 源码复合同源指纹（`@source-sha256`）：`1535904e5d0a9595483eec436e3403e774da3bbc0485412c17ed7734f6c62804`
- **React 宿主抽屉与语境胶囊**（重复算法清零，`9+1` 两级正交面板，`D-01..D-05` 漂移清零）：
  - `openmausbot-src/src/components/ProbeManifoldDrawer.tsx`（`4,512` 行，较峰值净减 `-37.1%`）：`f4292f4cc8858d803ef0aa3e04b61fad252a02f5e4b9a6516288da6820216ebc`
  - `openmausbot-src/src/components/PluginContextPill.tsx`（`658` 行）：`7e766042e445b2bbed4c0afdd895efdfcd58811deea8515173f76de0988cbd65`
- **独立拓扑工作台**：
  - `ui-suite/index.html`（`3,661` 行，净减 `-1,150` 行）：`d063e80ea72da48691dc2ace1eb7023de09e74ccaccaf1d231a2338e8901c9a1`
  - `omb-host-src-manifest.json`（21 种子全量重观测，`stale_observations: []`）：`3c39d0752a43c5065207bbd7ee44eb708dea57ae88def97ac96673176ef9787f`
- **隔离补丁归档包**（存于 `patches/`，已通过 `git apply --check --reverse` 校验）：
  - `patches/01-openmausbot-tracked-wave2-isolated.patch`（15 个跟踪文件变更）
  - `patches/02-openmausbot-untracked-wave2-isolated.tar.gz`（新增单源内核、插件上下文、前端组件与联调测试）
  - 校验清单：`patches/SHA256SUMS.txt`

### 6.2 Wave 2 全栈封板门禁总表（详见 [`docs/15-Wave2全案收口与单源内核同源门禁验收报告.md`](docs/15-Wave2全案收口与单源内核同源门禁验收报告.md)）
- **`omb-evolution` 推进度**：`W0-SPEC` ～ `W2-WITNESS-GATE` **6/6（100.0%）全部 `complete`**；
- **四注册站点 `probe-site check`**：`math-tutor`、`ipc-dev`、`omb-evolution`、`omb-host-src` 全部 `ok: true`、`0` 陈旧观测；
- **Python 契约/守护/同源门禁测试**：**27/27 PASS**；**概念架构工作台 `verify`**：**6/6 PASS**；
- **OpenMausBot TypeScript + Oxlint + Vitest**：三套 `tsconfig` **0 错误**、`oxlint --deny-warnings` **0 告警**、核心 **23 套件 420/420 用例 PASS**；
- **独立工作台 DOM/SVG 冒烟（`smoke2b.mjs`）**：`index.html` 与双内联离线包 `Probe-Topological-Studio.html` **83/83 PASS**。

---

## 七、Wave 2.1 增量封板记录：基数归一化力场与恒定阅读密度（2026-11-28 · `isolated-verified`）

> **迭代目标**：解决大基数流形（如 `ipc-dev` 全空间 $N=91, M=196, d_{\max}=13$）二维测度坍缩、高度数枢纽压穿软斥力及全局缩小失读问题，确立以 **`readingDensity = 1.00`** 为人类标准阅读基线的双端单源参数与屏幕空间显著度防叠字体系（规范详见 [`docs/16-基数归一化力场与恒定阅读密度参数系统规范.md`](docs/16-基数归一化力场与恒定阅读密度参数系统规范.md)）。

### 7.1 Wave 2.1 终版产物与 SHA-256 指纹

| 产物 | 路径 | 字节数 | SHA-256 指纹 |
| :--- | :--- | :---: | :--- |
| 单源纯内核源码复合指纹 | `openmausbot-src/shared/probe-manifold/*.ts`（`v2.1.0`） | — | `27b655c2d927f23220d216abd5f01be4e1d78c860edeef8d15b7ec3d6941d5ca` |
| 零依赖浏览器 IIFE 包 | `ui-suite/probe-manifold-kernel.js` | `142,478` | `35f6995997ad225b00bb288595131b327d3671f1edbb61f5a83c92ba0c900deb` |
| React 宿主工作面抽屉 | `openmausbot-src/src/components/ProbeManifoldDrawer.tsx` | `206,278` | `a4d2587374d1a6895c7cf3cd369eb411323f610f9be1ae252fc6050da7f98ecb` |
| React 语境胶囊 | `openmausbot-src/src/components/PluginContextPill.tsx` | `24,176` | `7e766042e445b2bbed4c0afdd895efdfcd58811deea8515173f76de0988cbd65` |
| 前端宿主接线测试 | `openmausbot-src/src/components/plugin-surface-wiring.test.ts` | `35,563` | `53cf5f5dc3c729778425ba0ec4fdfbcff52e1ab6967f26d461eeb892d3e958c4` |
| 独立拓扑工作台 HTML | `ui-suite/index.html` | `204,882` | `3f99972da6b6d51b789ab4e7378a7bc1bdf3bd32be798f8f4090b03666c7ae10` |
| 四站点快照束 | `ui-suite/live-data.json` | `555,946` | `1707c274eb960b94cad2a7932486d94fdd74ebd3b39b20c3efd7f1ae6980864a` |
| 终版双内联离线包 | `ui-suite/Probe-Topological-Studio.html` | `903,346` | `11d40d7b13a486e08e6f14529ef76b264b4fa791448420be1cdc300b0dfc13ae` |
| 宿主开覆盖观测清单 | `omb-host-src-manifest.json`（`7` 邻域 / `28` 种子） | `10,422` | `f3e2b6d2a59e7a91ef4814d2d558752886c45afaafd56e7629bfeeecc628fa36` |
| 隔离跟踪补丁（15 文件） | `patches/01-openmausbot-tracked-wave21-isolated.patch` | `89,767` | `d389a30106b108d1a746b1a9fa1b2011d56f3f0069b7292dd6707902633ed55a` |
| 隔离新增源码归档包 | `patches/02-openmausbot-untracked-wave21-isolated.tar.gz` | `142,892` | `a7fb26cfa65abf6c6be24790eb6e0f74166d2e428b21d75492862130d6a894b4` |
| 归档校验清单 | `patches/SHA256SUMS.txt` | `225` | `a32b4df772c6b2440c0b24bedb4b3e69c95a9b44ef722ff3e393f6737e861500` |

### 7.2 Wave 2.1 全栈收验结论（合契第 4 棒实跑）
- **四站点重观测与 0 陈旧**：`omb-host-src` 增补 `L_MANIFOLD_KERNEL`（5 种子）并扩充 `L_PLACES_RAIL`（纳入 `ProbeManifoldDrawer.tsx`、`PluginContextPill.tsx`），`probe-site check --site omb-host-src --json` 返回 `ok: true, locals: 7, covers: 3, seeds_verified: 28, stale_observations: []`；`math-tutor`、`ipc-dev`、`omb-evolution` 全部 `ok: true`。
- **同源与自动化测试**：`build_probe_manifold_kernel.mjs --check` 返回 `OK`；Python 契约与双端同源门禁 **28/28 PASS**；概念架构工作台 `verify` **6/6 PASS**；三套 `tsconfig` **0 错误**、`oxlint --deny-warnings`（28 文件）**0 告警**；核心 Vitest **28 套件 457/457 PASS**（含 `manifold-kernel.test.ts` 9/9 跨 `N=6/25/91` 恒定密度与 0 碰撞门禁、`plugin-surface-wiring.test.ts` 8/8）。
- **独立工作台实机 DOM 校验**：`ui-suite/index.html`（HTTP）与离线双内联 `Probe-Topological-Studio.html` 实测 `ipc-dev` `ALL`（91 节点）初载 `auto → 阅读视距`（`88%`, `91/91` 可见, `有效 φ=0.117`, **0 真实 DOM 叠字**）、`全局全览`（`21%`, `22/91` 骨干, `×2.55` 字号补偿, `69` 圆环, **0 真实 DOM 叠字**）、悬停圆环节点即时恢复全称、`阅读密度` `0.60 / 1.45` 及双击复位 `1.00` 均正常。
- **补丁可重放性与隔离边界**：`git -C openmausbot-src apply --check --reverse ../patches/01-openmausbot-tracked-wave21-isolated.patch` 与 `shasum -a 256 -c` 均通过；正式 `/Applications/OpenMausBot.app` 与 `~/.openmausbot` 全程未触碰。
