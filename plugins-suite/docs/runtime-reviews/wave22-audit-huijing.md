# Wave 2.2 前端工程体量、渲染性能与交互流畅度联合审核报告（绘境）

- **审核对象**：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins`
- **审核范围**：只读源码审计（未修改源码，未触碰 `/Applications/OpenMausBot.app`）
- **审核时间**：2026-11-30
- **审核人**：绘境（OpenMausUI 前端工程与宿主集成专员）

---

## 1. 资产体量与基数实测盘点

### 1.1 核心前端与共享内核代码体量

| 文件路径 | 行数 | 角色定位 | 核心工程风险 |
| --- | ---: | --- | --- |
| `openmausbot-src/src/components/ProbeManifoldDrawer.tsx` | **4,898** | OpenMausUI 拓扑流形主抽屉 | 8 类职责耦合；193 处 Hooks/SVG 原语；0 处 `React.memo` / `useDeferredValue` |
| `ui-suite/index.html` | **3,833** | 独立热更新工作台（17790） | 内联 787 行 CSS + ~2,980 行原生 JS；与 TSX 端存在大量重复状态与渲染样板 |
| `openmausbot-src/src/components/PluginsPanel.tsx` | 856 | 插件与连接器面板 | 已使用 `useDeferredValue(typed)`（L419），整体结构可控 |
| `openmausbot-src/src/components/PlacesRail.tsx` | 717 | 右侧栏与 `PluginSurfaceSlot` 宿主 | L592 `key` 含 `state.target`，切换目标节点即销毁重建整个抽屉 |
| `openmausbot-src/src/components/PluginContextPill.tsx` | 658 | 对话框上下文药丸 | 与 `ProbeManifoldDrawer` 双向同步草稿，结构轻量 |
| `openmausbot-src/shared/probe-manifold/` | **5,526** | 单源纯数学/物理内核（6 文件） | `physics.ts`（1,737 行）、`geometry.ts`（1,435 行）、`contracts.ts`（1,112 行） |

### 1.2 真实站点数据基数（`ui-suite/live-data.json`，总计 543 KB）

| 站点 | Nodes / Locals | Edges / Covers | Morphisms / Squares | 说明 |
| --- | ---: | ---: | ---: | --- |
| `ipc-dev` | **91** | **196** | 0 / 0 | 当前最大基数有向图，压测主瓶颈 |
| `math-tutor` | 25 | 54 | 35 / 0 | 含高阶算子态射与对偶环 |
| `omb-evolution` | 6 | 8 | 0 / 0 | 轻量事务图 |
| `omb-host-src` | 7 locals | 3 covers | 0 / 0 | Čech 开覆盖超图模式 |

---

## 2. 核心渲染与交互瓶颈定位（基于精确代码行号）

### 2.1 React 全树重渲染风暴（Hover / Pan-Zoom / rAF / 搜索）
1. **rAF 每帧整树重渲染**（`ProbeManifoldDrawer.tsx:1267-1281`）：`stepActiveWorldRef.current` 每帧（16.67ms）调用 `setSimTick((t) => (t + 1) & 0x3fffffff)`（L1275），强制触发整个 4,898 行组件重渲染（顶栏 + Lens 条 + 全量 SVG + 9+1 调参抽屉 + 右侧检视流）。
2. **Hover 触发重算雪崩**（`ProbeManifoldDrawer.tsx:3969-3983`）：每个节点 `<g>` 重复绑定 `onPointerEnter`/`onMouseEnter`/`onFocus` 更新 `hoveredId`，导致 `focusId`（L2147）变化 → 同步重算 `computeCausalCones`（L2256-2259）与 `computeReadableLabelVisibility`（L2295-2372）→ 全量 diff 全部 SVG 图元。
3. **视口平移与缩放卡顿**（`ProbeManifoldDrawer.tsx:1960-1982`, `2031-2036`）：`wheel` 与 `pointermove` 高频调用 `setView(...)` 触发全组件重渲染；且 `view.scale` 是 `labelVisibility`（L2359）的直接依赖，双指缩放每帧触发屏幕空间防碰撞标签重算。
4. **搜索输入无防抖/延迟**（`ProbeManifoldDrawer.tsx:1020`, `1290-1296`）：未采用 `useDeferredValue`（对比 `PluginsPanel.tsx:419`），每次按键同步重建 `worldInput` 并触发 `warmStartReconcile`（L1328）。

### 2.2 主线程同步阻塞（TTI 峰值 & `O(N²)` 力场）
1. **Render 期同步求解 220 步物理平衡**（`ProbeManifoldDrawer.tsx:1302-1359`）：首次打开或切换站点/Lens 时，`activeWorldEntry` 的 `useMemo` 在 React 渲染线程同步执行 `world.solveStaticEquilibrium(220)`（L1309）。
2. **`O(N²)` 立体排斥核开销**（`shared/probe-manifold/physics.ts:982-1165`）：`evaluateReducedForces` 每步遍历全节点对 `i < j`（L1065-1081）+ 全部边（L1087-1121）。在 `ipc-dev`（N=91, E=196）下，220 步静态平衡约执行 `220 × (4,095 + 196) ≈ 94.4 万次` 力对评估；若触发 `needsDensityContinuation`（L1417-1422）追加最多 240 步 `stepVerlet`（每步 1–3 substep，含 2 次力评估），主线程同步阻塞显著拉高 TTI。
3. **宿主侧 `key` 策略放大冷启动成本**（`PlacesRail.tsx:591-593`）：
   ```tsx
   key={`probe-slot:${state.site}:${state.target ?? ""}:${effectiveThreadId}`}
   ```
   `key` 包含 `state.target`，导致用户在对话中点击不同目标节点打开抽屉时，React 直接卸载并重建整个 `ProbeManifoldDrawer`，清空 `worldsRef`（L1071）缓存并重跑网络请求与 220 步同步物理求解。

### 2.3 SVG DOM 膨胀与光栅化压力
- 在 `ipc-dev`（91 节点、196 边）下，单个节点 `<g>`（`ProbeManifoldDrawer.tsx:3955-4161`）平均包含 hit-ellipse、pin-ring、truncation-ring/ticks、核心圆点、ID 文本、4×`microBar` `<rect>`、标题、副标题（7–13 个 SVG 节点）；叠加 196 条边/标签、`dynamicMarkers`（L2195-2208）与膜/包络，总 SVG DOM 约 **1,100–1,600+ 节点**。
- 文本普遍使用 `style={{ paintOrder: "stroke fill", strokeWidth: "5px" }}` 与动态 `color-mix(in srgb, ...)`，在缩放/平移重绘时增加浏览器合成与光栅化负担。

---

## 3. 双端重复实现与巨文件拆解方案

### 3.1 `ProbeManifoldDrawer.tsx`（4,898 行）vs `ui-suite/index.html`（3,833 行）
虽然底层物理与几何算法已统一收归 `shared/probe-manifold/`（5,526 行），但上层仍存在两套独立维护的 UI 状态机与渲染器：
- **重复参数与样式层**：`PRIMARY_SLIDER_SPECS` / `SECONDARY_SLIDER_SPECS`（TSX L274-450）与 `PARAM_SPECS`（HTML L896-921）；两套 `normalizeViewsMap` / `doctrineGrouping` / `shortSquareId` 等辅助函数。
- **HTML 端暴力全量重建**：`ui-suite/index.html` 在 `renderCanvas`（L2024, L2437）与 `renderChrome`（L2555-2671）中高频执行 `el.innerHTML = parts.join("")`，在交互与动画期间全量销毁重建 DOM 节点。

### 3.2 `ProbeManifoldDrawer.tsx` 模块化拆解蓝图（目标：单文件 ≤ 350 行）

| 拆出模块 | 原文件行号范围 | 职责边界 |
| --- | --- | --- |
| `probe-manifold/useProbeDaemon.ts` | L850-976, L1141-1192, L1429-1635 | 快照拉取、请求序列守卫（A19.3）、SSE 断线退避与热更新 |
| `probe-manifold/useManifoldPhysics.ts` | L1071-1076, L1265-1367 | `worldsRef` LRU 管理、rAF 调度、Pin 同步与直接 DOM 坐标更新 |
| `probe-manifold/ManifoldToolbar.tsx` | L2678-2989 | 极简顶栏（站点切换、渐进式搜索、状态指示）与 Lens 下划线条 |
| `probe-manifold/ManifoldCanvas.tsx` | L1956-2145, L2990-4168 | `React.memo` 隔离的 SVG 画布、纯 ref 驱动的 Pan/Zoom 变换 |
| `probe-manifold/ManifoldNode.tsx` & `Edge.tsx` | L3570-4161 | 细粒度 `React.memo` 节点/边组件，隔离 Hover 与 Focus 状态 |
| `probe-manifold/ManifoldTunerDrawer.tsx` | L251-605, L4169-4494 | 9+1 正交调参面板与本地持久化 |
| `probe-manifold/EditorialInspector.tsx` | L2375-2498, L4495-4898 | 右侧开放流检视器、草稿保护（IME/A19.4）与进度提交 |

---

## 4. 前后端职责再平衡（与 @Koda 对齐接口契约建议）

当前 `omb_plugins/probe/daemon.py` 仅承担文件扫描、全量快照打包与全量 SSE 广播，将重计算与索引全压给前端。建议按如下契约将重活交还后端，前端专注 60fps 交互：

| 能力项 | 现状（前端重负） | 建议后端契约（对齐 `@Koda`） | 预期收益 |
| --- | --- | --- | --- |
| **初始平衡坐标预计算** | 前端在 `useMemo` 同步跑 220 步 `solveStaticEquilibrium`（`ipc-dev` 约 94 万次力评估） | 站点快照构建或 `/api/probe/snapshot` 附带 `layout_cache`（基线 `readingDensity=1.0` 下的预计算 `coords` + `revision_sha256` 校验） | 首帧 TTI 消除 100% 同步物理阻塞，实现开箱即用零延迟首帧 |
| **按需站点加载与摘要** | `GET /api/probe/snapshot` 一次拉回全站点 543 KB JSON | 支持 `?site=<name>&summary=1` 轻量模式：首屏仅返回站点列表摘要与当前活跃站点图数据 | 降低冷启动 JSON 解析与内存常驻体积 |
| **SSE 增量 Diff 推送** | `site_updated`（`daemon.py:749-781`）广播完整 `site_snapshot` | 携带 `changed_nodes` / `changed_edges` / `patch` 增量包（或仅推 `revision_sha256` 由前端按需拉取变更集） | 消除热更新时全量 JSON 反序列化与整图重置抖动 |
| **搜索与因果锥预索引** | 前端每次按键遍历全 `nodes`/`locals` 字符串匹配（L2231-2254） | 后端在构建快照时生成轻量 `adjacency` / `search_tokens` 预索引表（或提供 `/api/probe/search`） | 释放前端大基数文本检索与邻接遍历开销 |

---

## 5. 分级改造清单（P0 / P1 / P2）

### P0（立即止血：消除卡顿与 TTI 阻塞）
1. **消除 `PlacesRail.tsx:592` 的 `state.target` 级重建**：将 `key` 改为 `probe-slot:${state.site}:${effectiveThreadId}`，目标切换通过 prop/effect 聚焦而非销毁重建。
2. **切断 rAF / Pan-Zoom 的 React 整树重渲染**：
   - Pan/Zoom 手势期间直接通过 `ref` 更新 `<g transform=...>`，手势结束（`pointerup` / `wheel` 节流尾）再同步 `view` 状态并触发 `labelVisibility` 重算。
   - 物理循环 `stepActiveWorldRef` 采用局部 DOM/节点坐标驱动或独立 `ManifoldCanvas` 子树更新，移除顶层 `setSimTick`。
3. **Hover 与搜索隔离**：将 `ProbeManifoldDrawer` 拆分为 `React.memo` 子组件（画布、顶栏、调参、检视器）；`search` 接入 `useDeferredValue`；移除节点 `<g>` 上冗余的 `onMouseEnter`/`onPointerEnter` 双重绑定，改由画布事件委托或 CSS hover 态处理轻量高亮。
4. **首帧平衡坐标预计算（前后端协同）**：与 `@Koda` 对齐快照 `layout_cache` 契约，前端检测到命中当前 `revision_sha256` 的预计算坐标时跳过 `solveStaticEquilibrium(220)`。

### P1（架构治理与界面简洁化）
1. **拆解 4,898 行 `ProbeManifoldDrawer.tsx`**：按第 3.2 节拆分为 7 个职责单一的 Hooks 与组件，单文件控制在 350 行内。
2. **收拢双端重复逻辑**：逐步将 `ui-suite/index.html` 的纯展示与状态逻辑对齐到共享模块或由 Vite/单包产物统一构建，消除 `ui-suite` 与 `openmausbot-src` 两套调参/渲染样板维护成本。
3. **精简顶栏与渐进式披露**：默认折叠次级图层开关（`showSheaf` / `showSecondaryEdges` / `showSquares` / `showOperators`）与热同步诊断徽章至二级popover，保留「站点、Lens、搜索、调参、检视」核心主路径，让界面更简洁现代。
4. **后端增量 SSE 与按需站点加载**：对齐 `@Koda` 为 `/api/probe/snapshot` 增加 `?site=` 按需加载与 `site_updated` 增量变更负载。

### P2（体验上限与大基数扩展性）
1. **Canvas 混合渲染预研**：当单站点 `nodes > 150` 或 `edges > 300` 时，将静态/半静态边层与膜层下沉至 `<canvas>`，SVG 仅保留交互顶点与焦点层。
2. **WebWorker 异步力场**：将 `ManifoldPhysicsWorld` 迁移至 WebWorker，主线程仅接收 `Float32Array` 坐标缓冲进行 60fps 渲染。
3. **SVG 样式轻量化**：减少高频重绘节点的 `color-mix` 动态计算，改用预计算的 CSS 变量或调色板缓存，降低 Safari/Chromium 光栅化耗时。
