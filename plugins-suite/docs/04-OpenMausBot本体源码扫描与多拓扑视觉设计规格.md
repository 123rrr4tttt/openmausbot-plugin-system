# OpenMausBot 本体源码工作台扫描与多拓扑内生视觉设计规格

- **生成时间**：2026-11-27 16:57（Asia/Shanghai）
- **协同角色**：拓维（核心重构总控）、观象（新建 · 拓扑视觉与信息界面设计师）、绘境（OpenMausUI TSX 工程与宿主集成）、枢接（服务端契约与语境通道）、合契（定律与 A19 验收）
- **源码与扫描正本**：
  - OpenMausBot 上游 TypeScript/React 源码基线：[`openmausbot-src/`](../openmausbot-src/)
  - 工作台 TypeScript 静态观察报告（S1）：[`openmausbot-src/typescript-observation.json`](../openmausbot-src/typescript-observation.json)
  - 工作台 `materials` 校验报告：[`docs/openmausbot-materials-report.json`](openmausbot-materials-report.json)
  - 已注册 OpenMausBot 源码开覆盖探测站点：**`omb-host-src`**（[`omb-host-src-manifest.json`](../omb-host-src-manifest.json)，`probe_kind: "cover"`）

---

## 一、OpenMausBot 本体源码工作台扫描结果（`typescript.observation.v1`）

使用概念架构工作台 `tooling/typescript-native`（TypeScript `5.9.3` 静态解析器，零执行、带精确字节/行列跨度与源码 SHA-256 快照）及 `concept_workbench materials`（`diagnostics: 0`）对 OpenMausBot 本体源码进行扫描：

- **总体规模**：共解析锁链内 **247** 个 `.ts / .tsx` 源文件，提取 **414** 条声明（其中导出公共声明 **170** 条）与 **341** 条模块引用关系（`import / export` 精确解析）。
- **六大核心修改邻域（已建模为 `omb-host-src` 站点的 6 个 `Local` 邻域与 3 个相交 `Cover`）**：

| 邻域 ID | 所属补丁覆盖族 | 扫描锁定的精确源文件与关键导出符号（含源码行号） | 架构修改边界 |
| --- | --- | --- | --- |
| `L_SCHEMA_GATE` | `C_PATCH003_SCHEMA` | `server/mcp-tool-schema.ts`（`providerSafeInputSchema` L45, `fitToolList` L107, `createToolListNormalizer` L147）<br/>`server/tool-schema-profile.ts`（`ToolSchemaProfile` L7, `toolSchemaProfileFor` L52, `SchemaFit` L270）<br/>`server/mcp-schema-validator.ts`（`serverToolValidator` L82, `lenientToolValidator` L177） | 扩展严格引擎 Schema 净化 profile，剥离 `maxItems / maxLength / additionalProperties` 至描述契约，保留 `serverToolValidator` 完整入参拦截 |
| `L_MCP_HOST` | `C_PATCH003_SCHEMA` $\cap$ `C_PATCH004_CONTEXT` | `server/mcp-registry.ts`（`StoredStdioMcpServer` L22, `StoredMcpServer` L66）<br/>`server/mcp-gate.ts` · `server/mcp-bot-servers.ts`（`botFolderUse` L41, `keepInBotFolder` L100） | **第一交集核**：连接净化后工具列表与函子化插件注册表、审批级别读写门禁 |
| `L_CONTEXT_PIPE` | `C_PATCH004_CONTEXT` | `server/data-context.ts`（`parseDataContext` L15）<br/>`shared/data-context.ts`（`DataContext` L8, `dataContextPrompt` L35, `promptWithDataContext` L42）<br/>`server/delta-context.ts`（`HandedState` L37, `isContextMessage` L33）<br/>`server/context-budget.ts`（`compactBudget` L21） · `server/routes/bot-messages.ts`（`createBotMessageRoutes` L173） | 将硬编码 `DataContext` 泛化为 `PluginContextEnvelope` 映射表，沿 `HandedState` 维护 `(target, sha256)` 增量幂等水位 |
| `L_COMPOSER_PILL` | `C_PATCH004_CONTEXT` $\cap$ `C_PATCH005_SURFACE` | `src/components/Composer.tsx`（`Composer` L115）<br/>`src/components/ComposerAttachments.tsx`（`ComposerAttachments` L23）<br/>`src/components/DataResultChip.tsx`（`DataResultChip` L7） | **第二交集核**：沿 `DataResultChip` 同构扩展通用 `ActivePluginContextChip`，衔接侧栏焦点绑定与消息发送请求体，保持 `Composer.ime` 输入法保护 |
| `L_PLACES_RAIL` | `C_PATCH005_SURFACE` | `src/components/PlacesRail.tsx`（`RAIL_SHOWN` L30, `shownPlaces` L69, `matchingPlaces` L76）<br/>`src/components/ChromeRail.tsx`（`ChromeRail` L12）<br/>`src/components/PluginsPanel.tsx`（`PluginsPanel` L112） · `shared/data-surface.ts` | 在 `RAIL_SHOWN` / `shownPlaces` 增加声明式插件工作面入口，挂载全画幅拓扑画布套件 |
| `L_CHAT_APPS` | `C_PATCH005_SURFACE` | `server/chat-apps.ts`（`bundlePage` L67, `createAppCard` L106）<br/>`server/chat-apps-mcp.ts`（`APP_WRITE_DECLINED` L32, `botApproval` L125） · `shared/app.ts` | 对话内联拓扑卡片与右侧栏 `PlacesRail` 共享同一只读快照流与审批写保护 |

---

## 二、内生拓扑驱动的视觉设计体系（由「观象」主导设计）

彻底摒弃“左侧卡片列表 + 右侧表单”的平庸后台模板，建立 **「全画幅可平移缩放矢量画布 + 悬浮毛玻璃 HUD + 站点内生拓扑自适应引擎（`Probe Topological Studio`）」**。系统自动识别每个站点的数学与拓扑不变量，切换为四种原生几何视图：

```mermaid
flowchart LR
  S["输入任意 Probe 站点快照"] --> D{"拓扑不变量识别器<br/>detectRegime(site)"}
  D -->|"probe_kind = cover / localization<br/>(如 omb-host-src)"| R1["模态 I：Čech 开覆盖与交集神经超图<br/>无伪造有向边 · 覆盖包络 + U_i∩U_j 交集透镜 + SHA 光环"]
  D -->|"kind = knowledge + sheaf + solidity<br/>(如 math-tutor)"| R2["模态 II：分层知识纤维丛视图<br/>M0A–M6 概念层泳道 + ≠ 防混对立弧 + 语境层包络 + L1–L4 稳固度塔"]
  D -->|"大规模 relative-development-tree<br/>(如 91 节点 ipc-dev)"| R3["模态 III：拉回视界切片与双向因果锥星图<br/>reused_inputs 虚线基底带 ──▶ Kahn 分级推进核 + 传递闭包聚光"]
  D -->|"工程波次 fibration<br/>(如 omb-evolution)"| R4["模态 IV：波次管线与语境粘合复形<br/>Wave 并行泳道 + 可执行前沿脉冲环 + 跨补丁粘合包络"]
```

### 四种内生拓扑视图的几何编码细节

1. **模态 I · Čech 开覆盖与交集神经超图（`omb-host-src` 源码覆盖站点）**：
   - 尊重非纤维化站点“不预设 DAG 图结构”的数学前提，**绝不绘制伪造箭头**；
   - 将每个补丁覆盖（`C_PATCH003`、`C_PATCH004`、`C_PATCH005`）渲染为半透明几何开集包络，共享源码邻域（如 `L_MCP_HOST`、`L_COMPOSER_PILL`）按覆盖重心自动落入两包络的交集区域，并以金色虚线绘制 **Čech 神经 1-单形（`∩: L_MCP_HOST`）**，直观暴露补丁间的耦合接缝与冲突风险点。
2. **模态 II · 分层知识纤维丛 + 伴随层与稳固度塔（`math-tutor` 21 节点站点）**：
   - 基底按 `M0A → M0B → M1..M6` 八道概念层展开，采用重心排序消减边交叉；
   - 五类态射分型绘制：`requires` 实线三次贝塞尔曲线、`precedes / extends` 靛紫主干曲线、`enhances` 翠绿点划线，以及专门针对防混红线的 **`contrasts` 琥珀色虚线对立弧 + 中点 `≠` 徽章**；
   - 基底下方叠合 `CTX-*` 伴随语境层包络，每个节点右上角内嵌 **4 阶竖向稳固度微柱（`L1 · L2 · L3 · L4`）**，一眼看清哪一层直观已稳（绿）、哪一层定义摇晃（黄）或未测（灰）。
3. **模态 III · 拉回视界切片与双向因果锥星图（`ipc-dev` 91 节点 / 196 边站点）**：
   - 顶栏悬浮视界透镜支持一键切换 `P0`、`NEXT`、`P15`、`lean`、`workbench`、`model-production` 及 `全空间 (91 节点)`；
   - 在任意局部视界下，左列单独辟出金色虚线框 **`BASE · reused_inputs 复用基底边界`**，向右拉回进入按精确拓扑秩排列的内部推进核；
   - 鼠标悬停或点击任一节点即刻触发**双向传递闭包因果锥聚光**：自动点亮全部上游前置链（青蓝）与下游影响链（紫罗兰），其余无关支路退暗至 13% 不透明度，彻底解决大图毛球遮挡问题。
4. **模态 IV · 波次管线与语境粘合复形（`omb-evolution` 工程推进站点）**：
   - 按 `Wave 0 → Wave 1 → Wave 2` 展开并行工程泳道，无阻塞可执行前沿节点外圈呈现呼吸脉冲环（`⚡FRONTIER`），并叠合跨内核与 UI 的语境粘合包络。
