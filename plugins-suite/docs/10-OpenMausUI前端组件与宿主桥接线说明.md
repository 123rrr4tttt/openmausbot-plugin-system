# 10 · OpenMausUI 前端组件与宿主桥接线说明

- **负责专员**：绘境（OpenMausUI 前端工程与宿主集成专员 · 后勤部门）
- **协同对齐**：观象（去方框连续流形与二阶方块视觉语法）、枢接（`F_Context` / `openmausbot-src/server/plugin-context.ts`）、Koda（`omb_plugins/probe/daemon.py` 与 `live-data.json`）、拓维（`PATCHSET_LEDGER.md` 统筹）
- **Wave 1 独占落盘文件**：
  1. [`openmausbot-src/src/components/ProbeManifoldDrawer.tsx`](../openmausbot-src/src/components/ProbeManifoldDrawer.tsx)
  2. [`openmausbot-src/src/components/PluginContextPill.tsx`](../openmausbot-src/src/components/PluginContextPill.tsx)
  3. [`docs/10-OpenMausUI前端组件与宿主桥接线说明.md`](10-OpenMausUI前端组件与宿主桥接线说明.md)

---

## 一、设计约束与严格边界落盘摘要

1. **只读投影红线（零第二事实源）**：
   - 前端组件不直接改写任何站点 `manifest.json` 或只读几何原稿 `theory-geometry-store.json`；所有拓扑坐标、语境预览与未提交草稿均以 `manifest_sha256` 为基准在客户端内存中派生。
   - 仅当用户显式展开「登记推进进展」并点击「提交写回」时，才携带 `expected_sha256` 乐观并发守卫调用守护端 `/api/probe/progress`；当守护端离线或处于只读模式时，自动平滑降级为静态快照投影并完整保留用户输入草稿。
2. **去方框化（`docs/06`）与去正交网格锁死（`docs/07`）**：
   - **零弱几何方框**：撤除常态节点 `<rect>` 卡片外框、撤除列泳道矩形笼框、撤除检视栏 `.sheet-card` 盒状边框；0-胞腔统一以圆环锚点（`r = 5.2px–6.5px`）配合 `--color-app` 描边护航的无框排版呈现，右侧检视栏完全采用留白与 `1px var(--color-edge)` 细线分隔的开放编辑流。
   - **零笛卡尔网格**：撤除 `26px × 26px` 正交背景点阵与整数行列坐标公式，内置确定性连续测地势 $\tau(v) \in [0,1]$ 黄金角极坐标扇面初值与 280 步各向异性力场求解器（`solveFibrationManifold`）及 Čech 超图双部松弛求解器（`solveCechManifold`）。
3. **OpenMaus 六套原生皮肤 1:1 继承（`docs/05`）**：
   - 全部表面、文字、焦点环与拓扑语义色均使用 `openmausbot-src/src/styles.css` 原生令牌（`--color-app`、`--color-panel`、`--color-control`、`--color-inset`、`--color-edge`、`--color-hairline`、`--color-ink`、`--color-ink-secondary`、`--color-ink-tertiary`、`--color-accent`、`--color-accent-text`、`--color-accent-ink`、`--identity-blue/purple/teal/orange`、`--color-success/warning/danger`），在 `Midnight`、`Daylight`、`Atelier`、`Foundry`（反色黄铜深字 `--color-accent-ink: #1c150c`）、`Graphite`、`Lagoon / Linen / Dusk / Meadow` 下无缝自适应且不硬编码孤立色值。
4. **高阶显式保层动态自省与薄渲染宿主定位（`[NORM-2026-12-25-BACKLOG: OMB-PLUGINS-ADAPTER]`）**：
   - 在分层 $(\infty,1)$-出口路径函子 $\mathbf{Exit}(\mathcal{B})$ 与对称幺半对应—余跨度 $(\infty,2)$-双装备 $\mathbb{C}\mathrm{orr}_{(\infty,2)}(\mathcal{X})^\otimes$ 底座上，WebGL2 / SVG / React TS 前端（`ProbeManifoldDrawer.tsx`、`PluginContextPill.tsx` 及 `ui-suite/`）严格定界为高阶学说几何、力场流形与分层截面的**只读渲染宿主与交互桥接壳**：运行期完整保留 `truncation_regime`、单调语境截面阶次（$\Sigma_0 < \Sigma_1 < \Sigma_2$）、有色多项式分类签名（对齐 `cwb.taxonomy-mount/1`，段 `"taxonomy.polynomial_signature"`，左 Kan 保守扩充 $\vartheta_! \dashv \vartheta^*$）、开放余端口 `PortKindTag(pub u16)` 与未闭合障碍余核直和束 $\bigoplus_\gamma \mathcal{P}_\gamma$ 的动态可自省元数据，绝不在 TS 侧承担形式归约、下降判定或重型几何/代数求解发码。
   - 双层类型论宇宙嵌入 $c : \mathcal{U}_{\mathrm{obj}} \hookrightarrow \mathcal{U}_{\mathrm{exo}}$ 仅隔离外层未截断规范锚点与内层构造性可计算对象；`F3` 启动期消层严格限定为恒等/复合冗余基变换绕路消除及恒零死支路剪枝（$j_U^* i_{Z,*}=0$、$\delta^{p+1}\delta^p=0$），而 $\kappa_{\mathrm{cat}}^{\mathrm{leaf}} \equiv 0$（`kappa_cat_erasure_scope = "leaf_kernel_schedule"`）严格限定于客户端连续力场数值松弛步进（`solveFibrationManifold` / `solveCechManifold`）叶节点核，绝不压扁 0/1/2-胞腔分层或伴随语境拓扑。
   - 重型结构扫描、图谱/语境纤维化计算、组合编译发码（唯一锁定原生双靶 `supported_targets = ["rust", "julia"]`）与形式核验主干归属概念架构工作台 `Rust + Julia + Lean 4` 原生工具链；前端 TS/JS 组件与 `omb_plugins/probe/daemon.py` Python 守护薄桥统一对齐 `[NORM-2026-12-25-BACKLOG: OMB-PLUGINS-ADAPTER]`，重计算统一下沉至工作台原生 Rust 守护服务。

---

## 二、`theory-geometry/1` 新几何复形的前端工程映射

针对 `math-tutor` 最新升级的 **25 个学说节点、54 条基础边、35 条 `G1–G6` 本原几何 1-态射、8 个二阶融合/张量方块 `SQ-01..SQ-08`**，`ProbeManifoldDrawer.tsx` 与 `PluginContextPill.tsx` 在不压扁任何高阶胞腔与分类签名的前提下，完成了四层显式保层几何渲染与动态自省映射：

| 拓扑维数 / 构造层 | 数据源字段（`theory_geometry_detail`） | 前端几何求解与 SVG 渲染实现 |
| :--- | :--- | :--- |
| **0-胞腔学说节点与截断阶环标**<br>（25 节点） | `doctrine_nodes[id]`：`doctrine_family`、`truncation_regime`、`classical_prototype` | `classifyTruncationBadge` 将 17 种细分 `truncation_regime` 归纳为四类几何环标：**`0`**（0-截断可计算/集合 Hom 实线环）、**`∞`**（∞-非截断虚线相干光环）、**`Σ`**（稳定/双范畴可对偶双环）、**`±`**（依值/2LTT/多轴分阶段点划环），并与节点上方 `L1–L4` 4 阶稳固度微柱并列排布（兼容 `diagnostic_solidity_detail.nodes` 数组与 `node_profiles` 字典两种快照形态）。 |
| **1-胞腔本原几何算子测地弧**<br>（35 条 `G1–G6`） | `morphisms[]`：`operator` (`G1..G6`)、`geometric_kind`、`directionality`、`bridge_scope` | 1. **平行态射双边形自动分道**：针对同源同宿平行算子对（如 `F0.3 → F0.5` 的 `G1 + G5`、`F0.6 → M5.3` 的 `G2 + G5`），按无序点对分桶计算 `centeredLane * 34px` 法向曲率偏移，展开为清晰可辨的几何双边形（Bigon）；<br>2. **节点内双呈示莫里塔花瓣环（Intra-node `G6`）**：针对 `source === target` 的 4 条双呈示等价桥（`M3.2`、`F0.6`、`F0.8`、`M5.1`），在顶点右上象限绘制三次贝塞尔闭合花瓣环并标注 `G6≃`；<br>3. **算子分型编码**：`G1↑`（解截断提升）、`G2⊣`（左正合层化反射局部化）、`G3Σ`（稳定化/半可加/模律点划弧）、`G4⊣`（语法—语义伴随双节虚线）、`G5⊔`（融合翼态射）、`G6≃`（莫里塔桥）。 |
| **2-胞腔二阶方块膜面与力场张力**<br>（`SQ-01..SQ-08`） | `pushout_squares[]`：`amalgamation_kind` (`pushout` / `lurie_tensor` / `iterated_pushout`)、`base`、`wings`、`apex`、`interaction_law` | 1. **力场菱形/多翼扇面张力**：在 `solveFibrationManifold` 第 `(c)` 项加入二阶胞腔张力——对双翼方块施加对角线中点平衡力与法向展翼斥力（目标展宽 `132px`），防止膜面退化共线；对无底多翼张量方块（`SQ-06-CONT-OBS-6FF`：`base: null`，四翼 `M5.1, F0.6, F0.7, F0.8 → M5.3`）施加汇聚锥张力與凸包样条闭合；<br>2. **三种二阶相容律曲面视觉区分（色盲友好双编码）**：<br>  - `strict_commuting`（`SQ-01`）：柔和翠绿填充 + 实线描边 + **`≃`**；<br>  - `invertible_mate`（`SQ-02, SQ-04, SQ-05, SQ-08`）：青蓝填充 + 均匀虚线描边 + **`⇒✓`**（配 `⊔ / ⊗ / ⊔²` 融合符）；<br>  - `lax_cofiber_gap`（`SQ-03, SQ-06, SQ-07`）：琥珀警示填充 + 长短缺口点划边（`7 4 2 4`）+ **`⇒Δ`**；点击膜面在右侧无框编辑流展开完整比较方向与 `obstruction_invariant`（含 `CE-*` 反例障碍）。 |
| **2-维开覆盖与伴随语境凸包** | `covers`（`omb-host-src`）、`context_sheaf_items.patches`、`reused_inputs` | `buildSmoothConvexHullPath` 对成员点集 12 等分椭圆采样求凸包，并以中点二次贝塞尔样条（`Q`）闭合为光滑有机开集包络，`omb-host-src` 交集核（`L_MCP_HOST`、`L_COMPOSER_PILL`）经双部力场自然落入覆盖鞍点且不绘制任何伪造有向箭头。 |

---

## 三、OpenMausUI 宿主桥接线定位与接线规约

基于 `openmausbot-src/typescript-observation.json`（`typescript.observation.v1`）锁定的宿主模块边界，并遵循 `[NORM-2026-12-25-BACKLOG: OMB-PLUGINS-ADAPTER]` 薄渲染宿主与 MCP / HTTP 薄协议桥接契约（前端仅传递分层自省句柄与 `source_sha256` 水位，不在 TS 或 Python 适配壳内新增图谱/代数求解内核），Wave 2 合入宿主时仅需在以下 4 个既有锚点执行最小声明式挂载：

```mermaid
flowchart LR
  PR["PlacesRail.tsx / App.tsx<br/>右侧工作面开关"] -->|"展开 state.probeOpen"| PMD["ProbeManifoldDrawer.tsx<br/>连续流形与二阶方块画布"]
  PMD -->|"GET /api/probe/snapshot<br/>离线自动回退 live-data.json"| DM["omb_plugins/probe/daemon.py<br/>(@Koda 本地守护端点)"]
  PMD -->|"pinPluginContext(threadId, ...)"| PCP["PluginContextPill.tsx<br/>IME 安全语境胶囊 + 水位仓库"]
  PCP -->|"pluginContextForSend()"| CMP["Composer.tsx (L624-L630)<br/>POST /api/bots/:id/messages"]
  CMP -->|"pluginContexts[]"| SRV["server/plugin-context.ts<br/>(@枢接 SHA-256 水位幂等折叠)"]
```

### 3.1 交集核 `L_COMPOSER_PILL`：接入 `Composer.tsx`

- **扫描锚点**：[`Composer.tsx`](../openmausbot-src/src/components/Composer.tsx#L752-L756)（`PointedChips` 渲染行）与 [`Composer.tsx`](../openmausbot-src/src/components/Composer.tsx#L624-L632)（单聊 `dispatch({ type: "send", ... })` 分支），对标 [`shared/data-context.ts`](../openmausbot-src/shared/data-context.ts#L26-L31) 的 `dataContextFor`。
- **最小接线点**：
  1. **胶囊渲染槽（L752 紧邻 `PointedChips`）**：
     ```tsx
     <PointedChips threadId={threadId} />
     <PluginContextPill
       threadId={threadId}
       botId={bot?.id}
       onOpenDrawer={(site, target) =>
         dispatch({ type: "toggleProbeManifold", open: true, site, target })
       }
     />
     ```
  2. **发送载荷组装与成功水位推进（L624–L632）**：
     ```tsx
     const activeProbeCtx = useActivePluginContext(threadId);
     // 在 send() 内：
     const probeTurn =
       effectiveChannelMode === "goal"
         ? undefined
         : pluginContextForSend(body, activeProbeCtx, bot ? { botId: bot.id, threadId } : undefined);

     dispatch({
       type: "send",
       botId: bot.id,
       text: body,
       // 与 dataContext 同级附带 pluginContexts，绝不污染用户消息正文：
       ...(probeTurn ? { pluginContexts: [probeTurn.envelope] } : {}),
       onSuccess: () => {
         probeTurn?.commitWaterline();
       },
       onError: () => {
         points?.restore();
         restoreDraft(sentDraft);
         // 发送失败不调用 commitWaterline()，自动保留未折叠状态与草稿备注
       },
     });
     ```

### 3.2 右侧工作栏 `L_PLACES_RAIL` / `App.tsx` / `ComputerPanel.tsx`：挂载 `ProbeManifoldDrawer.tsx`

- **扫描锚点**：
  - 独立右侧抽屉挂载点：[`App.tsx`](../openmausbot-src/src/App.tsx#L515-L517)（与 `<InspectorPanel key={bot.threadId} bot={bot} />` 同级，共享 `animate-panel-in` 与双侧栏自适应布局）；
  - 工作台内嵌面板挂载点：[`ComputerPanel.tsx`](../openmausbot-src/src/components/ComputerPanel.tsx#L1288-L1293)（与 `<DataPanel />` 平级作为 `"probe"` 视图分支）；
  - 崩溃隔离边界登记：[`crash-area.ts`](../openmausbot-src/src/lib/crash-area.ts#L7-L10) 追加 `"ProbeManifoldDrawer"` 与 `"PluginContextPill"`。
- **最小挂载代码（`App.tsx` L516 后）**：
  ```tsx
  {!remoteClient && state.probeManifoldOpen && (
    <ProbeManifoldDrawer
      key={`probe:${group?.threadId ?? bot?.threadId ?? "global"}`}
      threadId={group?.threadId ?? bot?.threadId ?? ""}
      botId={bot?.id}
      initialSite={state.probeRequested?.site ?? "math-tutor"}
      initialTarget={state.probeRequested?.target}
      onClose={() => dispatch({ type: "toggleProbeManifold", open: false })}
    />
  )}
  ```

### 3.3 对话内嵌卡片桥 `L_CHAT_APPS`：复用 `embedded` 模式与原生指点协议

- 当在对话消息流或 `show_html` 内嵌宿主中渲染时，传入 `mode="embedded"` 即可切换为 `560px` 定高内联画布；
- 组件内所有拓扑实体均暴露稳定 DOM 标识以原生兼容 [`shared/app-frame/point.ts`](../openmausbot-src/shared/app-frame/point.ts)：
  - 0-胞腔顶点与源码邻域：`#node-<id>`、`data-testid="node-<id>"`、`data-manifold-node="<id>"`
  - 1-胞腔本原几何态射：`#morphism-<id>`、`data-testid="morphism-<id>"`、`data-operator="G1..G6"`
  - 2-胞腔二阶方块膜面：`#square-<id>`、`data-testid="square-<id>"`、`data-square-status="strict_commuting | invertible_mate | lax_cofiber_gap"`
  - Čech 开覆盖与伴随语境层：`#cover-<id>`、`#sheaf-<id>`

---

## 四、A19 桌面插件统一视图规范（A19.1–A19.6）工程自检表

| 规范条款 | 工程实现落点 |
| :--- | :--- |
| **A19.1 可用呈现** | 抽屉支持窄栏（一键收起右侧检视流释放全幅画布）与全屏切换；所有拓扑状态同时具备色彩、线型与数学符号（`≃` / `⇒✓` / `⇒Δ` / `G1↑..G6≃` / `0·∞·Σ·±`）三重编码，深浅全皮肤自适应。 |
| **A19.2 互动安全（IME 保护）** | `isImeComposingEvent` 同时拦截 `event.isComposing === true`、WebKit 中文候选确认 `keyCode === 229` 及 `compositionstart/end` 微任务窗口；组合态期间按 `Enter` / `Escape` 均调用 `stopPropagation()` 防止外泄至 `Composer` 误发消息，且非组合态按 `Escape` 仅收起弹层、完整保留 `draft_note`。 |
| **A19.3 反馈与恢复** | `ProbeManifoldDrawer` 使用单调递增 `requestSeqRef` + `AbortController` 校核异步快照基准，杜绝慢响应串写新站点；守护端点离线自动回退只读快照；进度写回失败时 `progressSummary` 绝不清空。 |
| **A19.4 业务效果与幂等水位** | 浏览、透镜切换、力场松弛、节点拖拽与草稿编辑均为纯客户端操作，零磁盘副作用；`pluginContextForSend` 对齐定律 **L1**（`last_seen_sha256 === manifest_sha256` 且无新草稿时折叠为单行见证）与定律 **L5**（原样保持 `open_world=true, adopted=false`）。 |
| **A19.6 来源与真实锚点** | 检视流直接读取快照中的 `seeds[].target`、`doctrine_nodes`、`formal_anchors` 与 `obstruction_invariant`，无锚点处如实显示 `—`，零伪造链接或伪造有向边。 |
