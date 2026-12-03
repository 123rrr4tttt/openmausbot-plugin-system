# Wave 2.2 全栈综合审核报告与分阶段执行方案：极简现代界面 × 后端提效减负

- **统筹汇总**：Nimbus
- **四路只读专审来源**（2026-11-30，全程严格只读，未触碰 `/Applications/OpenMausBot.app` 与 `~/.openmausbot`）：
  - 视觉极简与工作流：[wave22-audit-guanxiang.md](runtime-reviews/wave22-audit-guanxiang.md)（@观象）
  - 前端工程与流畅度：[wave22-audit-huijing.md](runtime-reviews/wave22-audit-huijing.md)（@绘境）
  - 后端守护与运行时：[wave22-audit-koda.md](runtime-reviews/wave22-audit-koda.md)（@Koda）
  - 内核效能与载荷减法：[wave22-audit-jingjian.md](runtime-reviews/wave22-audit-jingjian.md)（@精简）
- **封板边界**：继续严守独立隔离版本 `isolated-verified`（`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins`）。

---

## 一、核心诊断结论

Wave 2.1 已解决跨基数零叠字与去方框化基础问题，但四路实测交叉暴露出**三大结构性失衡**：

1. **界面过度暴露开发者/数学视角，日常任务缺直达入口**：Drawer 默认首屏露出 ~20 个控件/徽标，调参浮层堆砌 31 个控件；10 种微碎字号（67/80 ≤ 11.5px）；`Θ₁·9+1`、`φ=`、`α=`、`ΔE≥`、`L1–L4 open_world`、`幂等折叠`、`#sha7` 等内部术语直出 UI（`index.html` 45 处、Drawer 27 处）；用户高频需求（找待办/瓶颈、点击打开关联文件、点击跳转依赖、跨站快速搜索）均无直达路径。
2. **后端空闲耗资源、传输冗重，却把重计算全甩给前端**：`daemon.py` 无客户端时仍每 0.35s 轮询全站并同步原子重写 ~1.46 MB 磁盘（`live-data.json` 556 KB + 离线 HTML 903 KB）；快照中含 **32.7%（173.8 KB）完全双写/零消费死字段**（如 `theory_geometry` 与 `theory_geometry_detail` 100% 双写 48.9 KB、`specification` 57.3 KB）与 **30.5%（162.2 KB）可懒加载详情**；HTTP 无 `ETag/304`、无 `gzip`、只读缓存仍做 `copy.deepcopy`；SSE `site_updated` 广播百 KB 全量快照；`mcp_entry.py` 逐条 RPC 重建 spec/toolset。
3. **前端主线程同步扛重计算 + 整树重渲染风暴**：`PlacesRail.tsx:592` 的 `key` 含 `state.target` 导致切换节点即销毁重建整个 4,898 行抽屉；`rAF` 每帧 `setSimTick`、Pan/Zoom 高频 `setView`、Hover 与无防抖搜索均触发全树重渲染；`physics.ts` 中 Verlet 每 substep 双次全量力评估浪费 50% 算力，`needsDensityContinuation` 使非 1.0 密度首屏耗时在 `ipc-dev` ($N=91$) 飙至 **1,078.5 ms**（$N=400$ 达 **18.89 s**）；`probe-manifold-kernel.js` 未压缩（142.5 KB）且调参浮层 `backdrop-filter: blur(14px)` 叠在动画 SVG 上持续消耗 GPU。

---

## 二、去重归并后的改造清单（P0 / P1 / P2）

### P0 · 立即止血：性能提效、载荷瘦身与界面减噪

| 编号 | 维度 | 核心改造项与精准定位 | 负责 | 量化收益 |
| :--- | :--- | :--- | :---: | :--- |
| **P0-1** | 后端减负 | `daemon.py` 无 SSE/HTTP 客户端时轮询指数退避至 5–10s；`auto_bundle` 改为按需/尾沿防抖异步写入 | @Koda | 空闲态 CPU → **~0%**，消除无效 1.46 MB 磁盘写 |
| **P0-2** | 后端瘦身 | `plugin.py:1120-1121` 消除 `theory_geometry` 双写 + 白名单剔除零消费死字段（`specification`/`evidence`/`current`/`progress_log` 等）+ 紧凑 JSON | @Koda | 快照立减 **173.8 KB (-32.7%)**，离线包同步瘦身 |
| **P0-3** | 后端传输 | `daemon.py` 基于 `revision_sha256` 支持强 `ETag/304` + `Accept-Encoding: gzip` + 只读缓存去 `copy.deepcopy`；`mcp_entry.py` 进程级缓存 `spec/toolset` + 紧凑 JSON | @Koda | 556 KB 传输 → **< 60 KB (gzip) / 0 B (304)**；MCP 降耗 **30–50%** |
| **P0-4** | 内核提速 | `physics.ts:1465-1503` Verlet 复用上步加速度（消双次力评估）；`physics.ts:1374-1422` 消 `needsDensityContinuation` 二次全图退火；`build_probe_manifold_kernel.mjs:64` 默认 `--minify` | @精简 | 单帧 Verlet **-50%**；`ipc-dev` 非基线布局 **1,078→~210 ms (-80%)**；内核 **142.5→68.9 KB (-51.6%)** |
| **P0-5** | 前端止血 | 移除 `PlacesRail.tsx:592` `key` 中的 `state.target`；Pan/Zoom 改 `ref` 直驱 `<g transform>`（手势结束再算 `labelVisibility`）；切断 `rAF` 顶层 `setSimTick`；拆 `React.memo` 子树 + `useDeferredValue(search)`；去调参浮层 `backdrop-filter: blur(14px)` | @绘境 | 消除切节点销毁重建与整树重渲染风暴，释放每帧 GPU 模糊开销 |
| **P0-6** | 界面极简 | 顶栏 11 项 → **6 项**（站点+完成度 \| 搜索、详情、`…`、全屏、关闭），透镜条清空右侧开关（图层/重新布局/显示设置/复制链接入 `…` 菜单）；撤下全部数学/工程内部术语（滑杆改结果命名），全部诊断读数与细项 10 滑杆收归 `?dev=1` 开发者模式；关联文件与依赖改为可点击 | @观象 / @绘境 | 默认可见控件 ~20 → **~11**；调参首屏 31 → **≤9**；消除界面术语门槛 |

### P1 · 用户工作流升级、后端反向赋能与架构治理

| 编号 | 维度 | 核心改造项 | 负责 | 量化收益 |
| :--- | :--- | :--- | :---: | :--- |
| **P1-1** | 后端赋能 | 新增 `GET /api/probe/summary`（<5 KB）、`?site=`/`?since=` 增量拉取、`GET /api/probe/node-detail` 懒加载大文本（`references`/`scope`/`done_when`/`deliverable` 162 KB）；SSE `site_updated` 仅推 `<1 KB` 摘要；后端预计算 `attention`（阻塞/陈旧/前沿排序队列）与 `/api/probe/search` 轻量索引 | @Koda | 在线首屏快照降至 **~195 KB (-64.9%)**，冷启动传输降 **>95%**；前端零重复推算待办 |
| **P1-2** | 核心工作流 | 新增首位「待处理」透镜 + 详情面板空态「概览」（完成度 + 阻塞/陈旧/进行中可点列表 + `J/K` 跳转）；新增 **⌘K 命令面板**（跨站搜节点/文件/命令并居中定位）；统一双端 SSE 重连（有限退避 + `visibilitychange` 恢复）；字号收敛为 3 级（12/13/15px）+ 留白分节；输入框胶囊精简为「图标 + 标题 + × + 异常彩点」 | @观象 / @绘境 | 核心工作流（查瓶颈、跳文件、跨站定位、入对话）全链路 1–2 步直达 |
| **P1-3** | 架构去重 | 拆解 4,898 行 `ProbeManifoldDrawer.tsx` 为 7 个 ≤350 行职责模块；将参数规格表与文案/同步常量上移 `contracts.ts` 单源导出，消除双端 ~240 行重复；收敛内核 33 个零生产消费者导出（删 `GLYPH_ASPECT_ETA`） | @绘境 / @精简 | 单文件 ≤350 行，消除双端漂移与公共 API 噪音 |
| **P1-4** | 大基数算法 | `physics.ts` 短程截断 + $N>120$ 空间均匀网格 + 预计算平铺数组/零分配缓冲；`geometry.ts` 消 `solveArcSplines` 重复算膜、`computeCausalCones` 邻接表化与标签防碰撞分桶缓存 | @精简 | $N=400$ 首屏布局 **18.9 s → ~450 ms (-97.6%)**，单帧 Verlet **-87%** |

### P2 · 终极流畅度与细节打磨

| 编号 | 维度 | 核心改造项 | 负责 | 量化收益 |
| :--- | :--- | :--- | :---: | :--- |
| **P2-1** | 零首帧计算 | 后端快照附带按 `revision_sha256` 校验的基线平衡坐标缓存 `layout_cache` 与文件引用元数据（`exists/mtime`），前端命中直接热启动 | @Koda / @绘境 | 首屏物理阻塞归零，开屏即稳定无抖动 |
| **P2-2** | 视觉与扩展 | 图例业务优先 + `?` 悬浮卡；非状态着色时叠加陈旧/阻塞外圈点；`plugin-context.ts` 多插件 `unchanged` 合并单行；>150 节点边/膜层 `<canvas>` 混合渲染或 WebWorker 异步力场 | @观象 / @Koda / @绘境 | 视觉语义不丢失、大基数上限进一步拉高 |

---

## 三、端到端量化收益总览

| 指标 | 当前基线 | Phase A（P0 提效）后 | Phase A + B（全量 P0+P1）后 |
| :--- | ---: | ---: | ---: |
| 守护进程空闲态 CPU / 磁盘写 | 0.35s 轮询 / 1.46 MB 同步写 | **~0% CPU / 按需落盘** | **~0% CPU / 按需落盘** |
| 在线首屏快照传输体积 | 555.9 KB（无压缩） | **< 60 KB (gzip) / 0 B (304)** | **~195 KB 原文 / < 25 KB (gzip)** |
| `probe-manifold-kernel.js` 体积 | 142.5 KB | **68.9 KB (-51.6%)** | **~62 KB (-56%)** |
| `ipc-dev` ($N=91$) 非基线首屏布局 | 1,078.5 ms | **~210 ms (-80%)** | **~85 ms (-92%)**（P2 缓存命中 **0 ms**） |
| `synth-400` ($N=400$) 非基线布局 | 18,893.9 ms | **~2,400 ms (-87%)** | **~450 ms (-97.6%)** |
| 默认界面可见控件 / 调参首屏控件 | ~20 项 / 31 项 | ~20 项 / 31 项 | **~11 项 / ≤ 9 项（顶栏 6 项）** |

---

## 四、推荐分阶段执行与门禁节奏

为确保零回归且最快见到体感提升，建议按以下 **3 个可独立验收的波次** 推进（继续严守 `isolated-verified` 边界与数学不变量：动量守恒 $\|\sum F_v\| < 10^{-15}$、Galois 伴随 $\pi\circ\iota=\mathrm{id}$、Law L5、零叠字与跨度误差 `<3%`）：

1. **Phase A · 无痛止血与后端/内核提速（对应 P0-1 ~ P0-5）**：
   - 不改 UI 选择器与交互契约，**@Koda**（后端减负瘦身）、**@精简**（Verlet 砍半 + 消二次退火 + `--minify`）、**@绘境**（`PlacesRail` key 修复 + Pan/Zoom `ref` 直驱 + 切 `rAF` 整树重绘 + 去 `backdrop-filter`）三路并发落地，**@合契**回归验证全部 28 套件 Vitest + 28 项 Python 单测。
2. **Phase B · 极简现代界面与后端反向赋能（对应 P0-6 + P1-1 ~ P1-3）**：
   - **@Koda** 先落盘 `summary` / `?site=` / `node-detail` / `attention` / `search` 契约；
   - **@观象** 与 **@绘境** 双端同步实施顶栏 6 项收敛、去术语与 `?dev=1` 开发者模式、「待处理」透镜 + 空态概览 + ⌘K + 可点文件/依赖、精简胶囊及 `ProbeManifoldDrawer.tsx` 模块拆解；**@精简**同步上移参数/文案单源至 `contracts.ts`。
3. **Phase C · 大基数算法、预计算坐标与隔离封板（对应 P1-4 + P2 + 收验）**：
   - **@精简**落地均匀空间网格与 `geometry.ts` 热点去重；**@Koda** + **@绘境**接入 `layout_cache` 零延迟热启动；
   - **@合契**适配 `?dev=1` 冒烟前置条件，完成跨基数零叠字/FPS 实机验收并刷新 `omb-host-src`、`PATCHSET_LEDGER.md`、`patches/` 与离线双内联包。
