# Wave 2 全案收口与单源内核同源门禁验收报告

- **验收日期**：2026-11-28（Asia/Shanghai）
- **验收责任人**：合契（OpenMausBot 插件契约与补丁收验专员 · 后勤部门）
- **工程正本**：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins`
- **隔离边界声明**：全程封闭于工程正本（`openmausbot-src/`、`omb_plugins/`、`ui-suite/`）内验证，**未修改**本机正式 `/Applications/OpenMausBot.app`、用户目录 `~/.openmausbot` 与只读数学导读原稿；状态定位为独立隔离版本验收通过（`isolated-verified`），交由第 4 棒（@拓维）执行 `PATCHSET_LEDGER.md` 封板与离线包最终重打包。

---

## 一、Step 2A + Step 2B 双端单源切换核验

### 1.1 零依赖单源纯内核与同源指纹门禁（`docs/14` §2–§4.2）
- 源码目录：`openmausbot-src/shared/probe-manifold/`（`contracts.ts`、`oklch.ts`、`physics.ts`、`geometry.ts`、`index.ts`），构建脚本 `scripts/build_probe_manifold_kernel.mjs`，产物 `ui-suite/probe-manifold-kernel.js`（导出 `window.ProbeManifoldKernel`）。
- **复合同源指纹**：`1535904e5d0a9595483eec436e3403e774da3bbc0485412c17ed7734f6c62804`
- `node scripts/build_probe_manifold_kernel.mjs --check` 返回 `OK`，与 `ui-suite/probe-manifold-kernel.js` 首行 `/* @source-sha256: ... */` 及 Python 侧校验式完全一致。

### 1.2 双端视图同源瘦身与 `D-01..D-05` 清零验证

| 视图端 | 文件 | 行数 | SHA-256 | 单源切换与面板收束核验 |
| :--- | :--- | :---: | :--- | :--- |
| React / OpenMausUI | `openmausbot-src/src/components/ProbeManifoldDrawer.tsx` | `4,512`（原 `7,177`，`-37.1%`） | `f4292f4cc8858d803ef0aa3e04b61fad252a02f5e4b9a6516288da6820216ebc` | 直接导入 `../../shared/probe-manifold/index.ts`；`customOffsets` 与重复 `FORCE_LAW` 清零（0 处）；升级为 `9+1` 两级正交面板（`Θ₁ · 9+1` + `▸ 细项微调` + `probe-fine-override-dot`） |
| React / Composer 胶囊 | `openmausbot-src/src/components/PluginContextPill.tsx` | `658` | `7e766042e445b2bbed4c0afdd895efdfcd58811deea8515173f76de0988cbd65` | `formatProbeContextPreview` 委托内核 `formatProbeTurnContext`，复用 `SQUARE_LAW_SPEC` 与相容律字形 |
| 独立工作台 HTML | `ui-suite/index.html` | `3,661` | `d063e80ea72da48691dc2ace1eb7023de09e74ccaccaf1d231a2338e8901c9a1` | 加载 `./probe-manifold-kernel.js`（含 `/probe-manifold-kernel.js` 回退）并委托 `window.ProbeManifoldKernel`；`customOffsets` / `FORCE_LAW` 清零（0 处）；实跑 `smoke2b.mjs` **83/83 PASS** |

---

## 二、`omb-host-src` 局部覆盖重观测与四站点门禁

### 2.1 `omb-host-src` 种子重观测（0 陈旧）
针对 Step 2A/2B 合法变更的四处局部邻域执行最新种子 SHA-256 观测并清理旧版陈旧记录（保留 `L_SCHEMA_GATE` 既有效验），更新 [`omb-host-src-manifest.json`](../omb-host-src-manifest.json)（SHA-256 `3c39d0752a43c5065207bbd7ee44eb708dea57ae88def97ac96673176ef9787f`）：

| 局部邻域 | 覆盖族关系 | 观测状态 | 核验摘要 |
| :--- | :--- | :---: | :--- |
| `L_SCHEMA_GATE` | `C_PATCH003_SCHEMA` | `pass`（既有） | `mcp-tool-schema.ts` / `tool-schema-profile.ts` / `mcp-schema-validator.ts` |
| `L_MCP_HOST` | `C_PATCH003_SCHEMA ∩ C_PATCH004_CONTEXT` | `pass`（新登记） | 五段管线与函子插件挂载（`mcp-registry.ts` / `mcp-gate.ts` / `mcp-bot-servers.ts`） |
| `L_CONTEXT_PIPE` | `C_PATCH004_CONTEXT` | `pass`（已刷新） | `pluginContexts` 与 SHA-256 水位折叠全链路（5 种子） |
| `L_COMPOSER_PILL` | `C_PATCH004_CONTEXT ∩ C_PATCH005_SURFACE` | `pass`（已刷新） | `PluginContextPill` 薄挂载、三层 IME 保护与会话隔离（3 种子） |
| `L_PLACES_RAIL` | `C_PATCH005_SURFACE` | `pass`（已刷新） | `PlacesRail` 声明式插槽与单源内核 `ProbeManifoldDrawer`（4 种子） |

- 执行 `~/.local/bin/probe-site check --site omb-host-src --json`：**`ok: true`, `locals: 6`, `covers: 3`, `seeds_verified: 21`, `stale_observations: []`（0 陈旧）**。
- 其余三站点复核：`math-tutor`（25 节点 / 54 边 / 35 `G1–G6` / 8 `SQ-01..SQ-08`）、`ipc-dev`（91 节点 / 196 边 / 82 文档）及 `omb-evolution` 均返回 `ok: true`。

---

## 三、全栈自动化测试与静态门禁实测矩阵

| 门禁类别 | 实跑命令 / 范围 | 实测结果 | 备注 |
| :--- | :--- | :---: | :--- |
| 内核同源校验 | `node scripts/build_probe_manifold_kernel.mjs --check` | **OK** | `@source-sha256=1535904e5d0a9595483eec436e3403e774da3bbc0485412c17ed7734f6c62804` |
| Python 契约与守护端测试 | `python3.11 -m unittest discover -s tests -p "test_*.py" -v` | **27/27 PASS** | 含 `test_probe_daemon.py`（10）、`test_probe_plugin.py`（5）、`test_theory_geometry_contract.py`（8）及新增 `test_wave2_single_source_gate.py`（4） |
| 工作台结构与定律见证 | `python3.11 -m concept_workbench verify --root . --catalog catalog.py` | **6/6 PASS** | Schema 净化、8 工具导出、L1–L5 定律、`math-tutor` 只读见证、`kit.structure:catalog` 全绿 |
| TypeScript 严格编译 | `tsc -b && tsc -p tsconfig.server.json && tsc -p packages/phone-protocol/tsconfig.json` | **0 错误** | 覆盖前端、服务端与伴侣协议三套配置 |
| Oxlint 严格静态检查 | `oxlint --deny-warnings`（26 个新增/改动 TS/TSX 文件） | **0 告警 / 0 错误** | 96 规则全过（28 ms） |
| 核心 Vitest 套件 | `vitest run`（23 套件：内核、双交集核、Schema 净化、55 KB 预算、IME、Escape、PlacesRail、PluginsPanel、touch-actions、DataResultChip） | **23/23 套件 · 420/420 PASS** | 在 `/tmp/omb-gate-pkg` 完整镜像目录下隔离实跑（含 `manifold-kernel.test.ts` 8/8、`plugin-host-wiring.test.ts` 4/4、`plugin-surface-wiring.test.ts` 6/6、`mcp-gate.test.ts` 37/37、`touch-actions.test.ts` 6/6 等） |
| 独立工作台 DOM/SVG 冒烟 | `node .../smoke2b.mjs ui-suite/index.html` | **83/83 PASS** | 零重复算法、9+1 面板、D-01..D-05 与力场坐标对齐核验通过 |

---

## 四、交棒 @拓维（Step 2C-Seal）的关键运行态提示与待封板项

1. **旧版常驻守护进程阻塞离线包内联（重要发现）**：
   - 经排查，宿主机当前存在一个于 `2026-11-27 21:33:56`（Step 2A 改造前）启动的孤儿进程 **`PID 49403`**（`scripts/serve_probe_hot.py --port 17790`），其内存仍驻留旧版 `daemon.py`；每当清单文件变更时，该进程会在 0.35 s 内以旧版逻辑重写 `ui-suite/Probe-Topological-Studio.html`（未触发 `data-probe-inline-kernel="true"` 内联）。
   - 验证新版 `omb_plugins.probe.daemon.build_standalone_studio_html` 本身可正常完成内核与数据的双内联（产出 `719,399` 字节，`inline_kernel=True`, `ext_script=False`）。
   - **交棒动作**：请 @拓维 在 Step 2C-Seal 刷新终版 `ui-suite/live-data.json` 与 `ui-suite/Probe-Topological-Studio.html` 前，先停止或用新版脚本重启 `PID 49403`，再验证 `Probe-Topological-Studio.html` 含 `data-probe-inline-kernel="true"` 且四站点 `probe-site check` 全绿。
2. **未纳验边界**：按独立隔离版本决议，本轮未将补丁合入本机正式 `/Applications/OpenMausBot.app`，未在真实 Electron 桌面进程内执行打包与 GUI 像素点击回放。
