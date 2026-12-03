# Wave 2.2 联合审核报告：跨层删繁就简、内核计算效能与载荷/参数冗余专审

- **审核角色**：精简（优化与简化专员）
- **审核时间**：2026-11-30
- **审核范围**：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins`（严格只读，未修改任何源码，未触碰 `/Applications/OpenMausBot.app`）
- **核心目标**：界面更简洁现代、更好服务用户操作，同时让后端与前端内核带来真实性能增益而非资源负担。

---

## 一、现状基线与实测 Benchmark 总览

### 1.1 代码与产物规模基线

| 资产 | 路径 | 当前规模 | 核心构成与问题摘要 |
| --- | --- | --- | --- |
| 纯内核源码（5 文件） | `openmausbot-src/shared/probe-manifold/{contracts,physics,geometry,oklch,index}.ts` | **4,794 行 / 173.8 KB** | `contracts` 1,112L · `physics` 1,737L · `geometry` 1,435L · `oklch` 499L · `index` 11L；33 个运行时导出在生产代码零引用 |
| 独立打包内核 | `ui-suite/probe-manifold-kernel.js` | **142,478 B**（3,448L，gzip 37.5 KB） | `build_probe_manifold_kernel.mjs:64` 默认 `minify = false`；实测开启 `--minify` 后降至 **68,889 B（-51.6%）** |
| 实时全站快照 | `ui-suite/live-data.json` | **555,946 B**（compact 531,119 B） | 含 **173,808 B（32.7%）** 完全双写/零消费死字段 + **162,157 B（30.5%）** 仅详情抽屉消费的可懒加载字段 |
| 离线工作台单页 | `ui-suite/Probe-Topological-Studio.html` | **903,346 B**（7,283L） | `index.html` 204.9 KB (22.7%) + 内联未压缩内核 142.5 KB (15.8%) + 内联全量 `live-data.json` 556.0 KB (61.5%) |

### 1.2 内核性能实测（Node `vm` 加载现役 `probe-manifold-kernel.js`，只读微基准）

| 场景 | $N$ / $E$ | `solveStaticEquilibrium(260)` ($\rho=1.0$) | `solveStaticEquilibrium(260)` ($\rho=1.4$ 触发延续) | 单帧 `stepVerlet` (active, 3 substeps) | `solveArcSplines` | `computeReadableLabelVisibility` |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `math-tutor`（实测） | 25 / 54 | 37.11 ms | 66.89 ms | 0.75 ms | 2.17 ms | 6.58 ms |
| `ipc-dev`（实测） | 91 / 196 | **264.06 ms** | **1,078.49 ms** | 6.02 ms | 3.63 ms | 0.44 ms |
| `synth-200`（合成） | 200 / 440 | **1,258.42 ms** | **4,920.25 ms** | **27.17 ms**（破 60fps） | 13.46 ms | 0.80 ms |
| `synth-400`（合成） | 400 / 880 | **4,609.32 ms** | **18,893.87 ms**（页面假死） | **105.31 ms**（<10fps） | 18.28 ms | 1.98 ms |

> **关键告警**：当用户选择 `sparse` / `compact` 预设或调整 `readingDensity != 1.0` 时，`physics.ts:1374-1422` 触发 `needsDensityContinuation`，在 260 步静态退火后叠加最多 240 步 3-substep Verlet（最高 **1,440 次**全对 $O(N^2)$ 力评估），导致 `ipc-dev` ($N=91$) 耗时 **1.08 秒**、$N=400$ 高达 **18.89 秒**。

---

## 二、P0 / P1 / P2 优先级优化与减法总清单

### P0（立竿见影：直接消除卡顿、双写浪费与体积膨胀，零语义损失）

1. **P0-1 · 消除 `theory_geometry` 与 `theory_geometry_detail` 整块 100% 双写**
   - **位置**：`omb_plugins/probe/plugin.py:1120-1121`（同一对象 `geom_detail` 同时挂到两个键）。
   - **实测证据**：`live-data.json` 中 `math-tutor` 的 `theory_geometry == theory_geometry_detail` 为 `True`，各占 **48,885 B（9.2%）**。
   - **优化方案**：后端快照仅保留规范键 `theory_geometry_detail`（UI 兼容读取时若遇旧数据再回退 `theory_geometry`），同时在 `daemon.py:695` 使用 `separators=(",", ":")` 紧凑 JSON 序列化。
   - **收益**：`live-data.json` 与 `Probe-Topological-Studio.html` 立减 **73.7 KB**（48.9 KB 双写 + 24.8 KB 空白）。

2. **P0-2 · 裁剪快照中的零消费死字段（后端白名单投影）**
   - **位置**：`omb_plugins/probe/plugin.py:1067-1095`（直接透传 `raw_data.get("nodes", [])` 及全量 `summary` / `diagnostic_solidity_detail` / `context_sheaf_items`）。
   - **实测证据**：对照 `ui-suite/index.html`、`ProbeManifoldDrawer.tsx` 与 `shared/probe-manifold/*.ts` 全量扫描，以下字段在 UI 侧引用数严格为 **0**：
     - `nodes[].specification`（57,278 B）、`nodes[].evidence`（11,135 B）、`nodes[].current`（6,794 B）、`nodes[].progress_log`（6,032 B）、`nodes[].tags/verification/updated_at`（2,214 B）
     - `summary.{blocked, recent_progress, ready_frontier, views}`（24,196 B）
     - `diagnostic_solidity_detail.{recent_sessions, depth_scale, context_patch_depth_coverage}`（7,514 B）
     - `context_sheaf_items.gluings`（5,975 B）、`site.observations`（3,785 B）
   - **收益**：连同 P0-1 共立删 **173,808 B（占 compact 快照 32.7%）**；`ipc-dev` 单站 SSE 推送载荷同步下降 ~35%。

3. **P0-3 · 修复 Velocity Verlet 每 substep 双次全量力评估 + 消除 `needsDensityContinuation` 二次全图退火**
   - **位置**：`physics.ts:1465-1503`（`stepVerlet` 内每个 substep 调了 2 次 `evaluateReducedForces`）与 `physics.ts:1374-1422`（`needsDensityContinuation`）。
   - **根因**：标准 Velocity Verlet 在第一步结束时已算出 $a(t+\Delta t)$ 并存于 `axBuf/ayBuf`，下一 substep 可直接复用上一步加速度，当前写法每次 substep 开头重算导致**整整 50% 算力纯浪费**；且非 1.0 密度先按 1.0 跑 260 步再跑最多 240 步 Verlet，应直接以目标 `scaleGeom` 为初始半径做单阶段退火并配合残差早停。
   - **收益**：`stepVerlet` 帧耗时直接 **-50%**（`ipc-dev` 6.0ms → ~3.0ms）；非 1.0 密度首次布局耗时 **-75%～-80%**（`ipc-dev` 1,078ms → ~200ms；$N=400$ 18.9s → <2.5s）。

4. **P0-4 · `probe-manifold-kernel.js` 默认开启 `--minify` 并在 `daemon.py` 增量复用**
   - **位置**：`scripts/build_probe_manifold_kernel.mjs:64`（`minify = false`）、`omb_plugins/probe/daemon.py:694-707`。
   - **实测收益**：`probe-manifold-kernel.js` 从 **142,478 B → 68,889 B（-51.6%）**；`Probe-Topological-Studio.html` 同步直降 **73.6 KB**。

---

### P1（中长期架构减负：大基数 $O(N^2)$ 降阶、详情按需拉取与参数面收敛）

5. **P1-1 · 排斥势短程截断 + 空间均匀网格（Uniform Grid）与热循环零分配**
   - **位置**：`physics.ts:1065-1081`（$O(N^2)$ 全对排斥，内含 `Math.exp` 与两次 `Math.sqrt`）、`physics.ts:1087-1091`（循环内重复查表与调用 `computeEffectiveBondLambda`）、`physics.ts:398-415`（`accumulateSquareCellForce` 每次力评估都 `new Float64Array(K)` 并 `[...wingIndices].sort`）。
   - **分析**：
     - `stericForceOverD` 中高斯壁垒 $\exp(-d^2/\sigma_W^2)$ 在 $d > 3.5$ 时 $< 1.5\times 10^{-4}$ 可直接跳过 `Math.exp`；$C_S/(d^2+\varepsilon_0)^3$ 在 $d > 4.0$ 时 $< 3.5\times 10^{-4}$；对 $N > 120$ 将短程核/接触壁垒限定在空间网格 $3\times 3$ 邻域（$O(N)$），长程 $C_L$ 尾项用 4 叉树或低频（每 4 步）更新，可将 $N=400$ 单步力计算从 ~17.5 ms 压至 **<2.5 ms（7× 提速）**。
     - 预计算每条边的 `omegaEff`、`lambdaEff` 存为平铺 `Float64Array`，并将 `pins.has(model.ids[i])` 改为 `Uint8Array` 掩码（消除热循环内的 `Set.has` 字符串哈希查询），再预计提速 **15%–25%**。
     - `accumulateSquareCellForce` 复用预分配工作缓冲区，消除每次迭代的 GC 抖动。

6. **P1-2 · `live-data.json` 轻重分离（首屏图骨架 + 节点详情按需拉取）**
   - **位置**：`omb_plugins/probe/daemon.py` 新增 `/api/probe/node-detail?site=...&id=...`，首屏快照剥离大文本详情字段：
     - `nodes[].references`（89,733 B，16.9%）、`nodes[].scope + done_when`（53,673 B，10.1%）、`edges[].deliverable`（18,751 B，3.5%）。
   - **收益**：与 P0-1/P0-2 叠加后，在线首屏快照从 **555.9 KB 降至 ~195 KB（-64.9%）**，前端 `JSON.parse` 与内存驻留同步减负 65%。

7. **P1-3 · UI 参数面瘦身与两端元数据单源化（10+11 参数 → 5 核心 + 折叠高级）**
   - **现状问题**：
     - `contracts.ts` 定义了 **10 个一级参数**（含与 `readingDensity` 双射冗余的 `spatialSpread`）+ **11 个二级覆写参数** + **21 组 50+ 个 URL 深链别名**（`contracts.ts:852-874`），且 **整套参数元数据表（`PRIMARY_SPECS` / `SECONDARY_SPECS` / `COLOR_MODES` / `FOLLOW_CLEAR`）在 `ui-suite/index.html:889-930` 和 `ProbeManifoldDrawer.tsx:274-460` 双写了两份**！
     - 对真实用户而言，`operatorStiffness`（算子刚度）、`clusterCohesion`（簇胞内聚）、`contourTension`（弧膜张力）、`hueSpread`（色差跨度）、`contrastCurve`（明暗反差）以及二级 10 个细调项（`arcTension`/`membraneTension`/`membraneIntensity`/4 个分层不透明度/`chromaScale`/`hueShiftDeg`）大多属于渲染器内部物理/色彩调试旋钮，日常阅读节点拓扑时极少触碰，却占据了 Tuner 浮层绝大部分视觉空间。
   - **收敛建议**：
     - **一级日常面板（5 项）**：`阅读密度 (readingDensity)`、`信息详略 (detailExhaustiveness)`、`前沿聚光 (stratumSpotlight)`、`着色维度 (colorBy)`、`视距模式 (cameraMode: 阅读/全览)`；另保留 3 个语义明确的预设（`均衡`、`精读`、`前沿聚光`，合并 `compact`/`spectrum` 到预设或高级区）。
     - **高级物理与色彩折页**：收拢 `operatorStiffness`、`clusterCohesion`、`contourTension`、`focusDimOpacity`、`hueSpread`、`contrastCurve`；二级 11 项仅保留给内核 API/旧深链兼容，默认不再向普通用户渲染 11 条重复滑块。
     - **单源元数据**：将参数规格表上移到 `contracts.ts` 导出，删除 `index.html` 与 `ProbeManifoldDrawer.tsx` 中约 240 行双写定义。

8. **P1-4 · `geometry.ts` 局部热点去重与算法加速**
   - **位置**：
     - `geometry.ts:424-440`：`solveArcSplines` 内部对每个 `square` 重新调用 `buildSquareMembrane` 计算几何路径 `d/openD`（只为了拿 `centroid` 和 `spanRadius`），而渲染层本身已算过 `buildSquareMembrane`，应直接传入已算结果或仅算质心/半径，避免重复三角函数与字符串拼接。
     - `geometry.ts:508-514`：障碍节点扫描为 $O(M \cdot N)$ 全遍历；加入边包围盒预过滤或空间格网可在 $N=400, M=880$ 时将 35 万次点线投影压至 <1 万次。
     - `geometry.ts:1255`：`computeReadableLabelVisibility` 的 `placedBoxes.some(boxesOverlap)` 为 $O(N^2)$，且在每次 hover 切换时对全图重算 `estimateNodeLabelSemiAxes`（含 `[...rawTitle]` 拆分）；缓存节点 `semiAxes` 并按 $y$ 轴分桶检测，可使 hover 交互零卡顿。
     - `geometry.ts:802-822`：`computeCausalCones` 每次 BFS 使用 `q.shift()` 且内层扫描全量 `links`（$O(N \cdot E)$），改为头指针队列 + 预建邻接表即可降至 $O(N + E)$。

---

### P2（代码洁净度、死代码收敛与守护进程稳态降负）

9. **P2-1 · 收敛内核 33 个零生产消费者导出（减薄公共 API 面）**
   - **实测统计**：`contracts.ts / oklch.ts / physics.ts / geometry.ts` 中有 **33 个** `export const/function` 在所有生产代码（`index.html`、`ProbeManifoldDrawer.tsx`、`PluginContextPill.tsx`、`PlacesRail.tsx`、`server/`）中引用数为 **0**，其中：
     - 纯死常量：`physics.ts:42` `GLYPH_ASPECT_ETA`（连内核内部与测试都仅声明 1 处、无任何使用）。
     - 仅内部辅助（测试也未引用，共 14 个）：`READING_DENSITY_EXPONENT`、`spotlightToStratumOpacities`、`compositeOverBackground`、`oklabDistance`、`isNeutralChromaticParams`、`GLYPH_STERIC_RADIUS_PX`、`STERIC_CS/CW/EPS0/EPS1/SIGMA_W/CL`、`mulberry32`。
     - 仅白盒单测引用（18 个）：如 `stericPotentialScalar`、`stericForceScalar`、`moritaPortPotential`、`computeLaplaceYoungConcavity` 等。
   - **建议**：删除 `GLYPH_ASPECT_ETA`；将 14 个纯内部符号去 `export`（利于 esbuild 内联折叠常量与 dead-code elimination）；白盒单测函数收归内部测试入口或命名空间，不再污染 `window.ProbeManifoldKernel` 公共面。

10. **P2-2 · `daemon.py` 后台 `auto_bundle` 降频与防抖**
    - **位置**：`omb_plugins/probe/daemon.py:683-707, 738-801`。
    - **问题**：只要任一站点或 UI 文件变动，`poll_once` 立即同步重读/重写 556 KB `live-data.json` + 903 KB `Probe-Topological-Studio.html`（合计 ~1.46 MB 磁盘原子写）；而在线访问 `/studio` 本身通过 HTTP 拉取 `/api/probe/ui-bundle` 与 `/probe-manifold-kernel.js`，并不需要每次热更新都同步重建近 1 MB 的离线单文件 HTML。
    - **建议**：在线守护进程默认按需导出离线包（或对离线 HTML 重建加 3–5 秒尾沿防抖 + 异步线程），避免高频编辑期反复阻塞轮询线程与写入大文件。

---

## 三、端到端体积与性能收益测算汇总

| 指标 | 当前基线 | 实施 P0 后 | 实施 P0 + P1 后 |
| --- | ---: | ---: | ---: |
| `probe-manifold-kernel.js` | 142.5 KB | **68.9 KB (-51.6%)** | ~62 KB (-56%) |
| `live-data.json`（在线首屏快照） | 555.9 KB | **357.3 KB (-35.7%)** | **~195.2 KB (-64.9%)** |
| `Probe-Topological-Studio.html`（离线全包） | 903.3 KB | **~631 KB (-30.1%)** | ~560 KB（含离线详情）或 ~460 KB（轻量离线） |
| `ipc-dev` ($N=91$) 非基线密度首屏布局 | 1,078.5 ms | **~210 ms (-80%)** | **~85 ms (-92%)** |
| `synth-400` ($N=400$) 非基线密度首屏布局 | 18,893.9 ms | **~2,400 ms (-87%)** | **~450 ms (-97.6%)** |
| `synth-200` ($N=200$) 单帧 `stepVerlet` | 27.17 ms | **~13.5 ms (-50%)** | **~3.5 ms (-87%)** |
| 前端 Tuner 一级暴露滑块数 | 9 + 1 + 11 二级 | 9 + 1 + 11 | **4 滑块 + 2 切换（高频直达）** |

---

## 四、保持性边界与未核验项说明

- **严守数学与语义不变量（不可简化破坏）**：
  1. `accumulateSquareCellForce` 的精确动量守恒 $\|\sum F_v\| < 10^{-15}$ 与 E(2) 等变性；
  2. `contracts.ts` 的 Galois 伴随收缩 $\pi \circ \iota = \mathrm{id}_{\Theta_1}$ 与既有深链/本地存储向后兼容；
  3. `oklch.ts` 的 12 步 sRGB 色域二分与 Procrustes 保序色相展开（零成本 `native` 透传分支保留）；
  4. Law L5（`open_world = true`, `adopted = false`）与 SHA-256 水位线折叠契约。
- **未核验项**：本次为严格只读审核，未执行代码修改后的回归测试（Vitest 420 用例与前端 83 项冒烟）；空间网格与单阶段退火的具体像素布局误差需在实现阶段以 `manifold-kernel.test.ts` 的零叠字率与跨度误差（<3%）门禁实测验收。
