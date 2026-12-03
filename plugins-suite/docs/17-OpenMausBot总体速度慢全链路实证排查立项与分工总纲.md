# 17 · OpenMausBot 总体运行速度慢全链路实证排查立项与分工总纲

- **立项时间**：2026-11-29 18:26（Asia/Shanghai，UTC+08:00）
- **协同房间与专题线程**：房间 `OpenMausBot 核心演进与函子插件`（`22e3e5bc-9622-4f24-806d-f4fa4190e606`）· 专题线程 **`#OpenMausBot 总体速度慢根因排查`**（`9a3d87c9-64f9-43b4-8d68-9db3d56fde33`）
- **牵头统筹**：Nimbus（后勤首席）
- **联合排查编制**：拓维、Koda、枢接（协同后勤甄技、司巡）、绘境、精简

---

## 一、问题背景与客观运行基线（零预设实证原则）

用户反馈当前在 OpenMausBot 上开展日常研发与多智能体协同工作的**总体体感与实际速度偏慢**。本专题在正式动手优化前开展全链路只读实证诊断，严格区分**当前线上真实运行态**与**隔离沙箱演进态**：

1. **当前线上真实运行基线（本次排查对象）**：
   - 桌面应用：`/Applications/OpenMausBot.app`（`v0.1.181`，已装桌面补丁集 `001–006`，未合入隔离仓 `PATCH-003..005`，亦未实施 `docs/16-T1` 设计稿）。
   - 线上服务端与前端产物路径：
     - 服务端运行时：`/Applications/OpenMausBot.app/Contents/Resources/server/`（含 `index.js`、`server/`、`drivers/`、`mcp-gate.js`、`connector-proxy.js`、`local-computer-proxy.js` 等）
     - 前端静态包：`/Applications/OpenMausBot.app/Contents/Resources/ui/`
     - 对照可读源码树：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/`（注：其中 `PATCH-003..005` 改动仅在隔离树，核查线上行为须以 `/Applications/OpenMausBot.app` 实装代码与 `~/.openmausbot/` 真实遥测为准）。
2. **本机权威一手遥测与状态数据源（严禁修改，仅限只读分析）**：
   - `~/.openmausbot/perf-timings.json`：含 `ring`（最近 711 轮真实回合级耗时、引擎、队列阻塞原因 `queueWhy`、重试退避 `retries/backoffMs`、工具调用明细 `tools`）与 `day`（16 个小时桶的阶段分解 `phases`、`setup`、`slow`、`limits`、`failovers`）。
   - `~/.openmausbot/launch-timings.json`：含 18 次启动采样（`spans`、`children`、`net`、`parts`）。
   - `~/.openmausbot/prompt-split/`：247 份提示词动静切分收据（`stable`、`volatile`、`turnsSinceFull`、`lastUsed`、`peakUsed`）。
   - `~/.openmausbot/messages.db`（约 112 MB + WAL，只读 URI `mode=ro` 打开）与 `~/.openmausbot/runtime.db`（约 6.2 MB + WAL，`assignments` / `assignment_events` 委派流转时间戳）。
   - `~/.openmausbot/bots.json`（278 KB，全团队 Bot 模型、推理档位、技能与工具挂载配置）、`checkpoints/`（每轮影子 Git 快照）、`providers/`、`imported-skills/`、`skill-state/`。
   - **脱敏铁律**：若检查 `~/.openmausbot/config.json` 的实例结构或开关，**绝对禁止输出、摘录或落盘任何 API Key、Token 或凭据字段**。

---

## 二、安全红线与证据分级纪律

1. **100% 只读诊断，严禁动线或干扰在途业务**：
   - 当前 `政枢`、`统领`、`铸器`、`精简` 等正在运行业务线程。**严禁修改 `/Applications/OpenMausBot.app`、`openmausbot-src/` 业务源码及 `~/.openmausbot/` 下任何文件**；严禁重启服务、杀进程或对 SQLite 发起写事务（统一使用 `sqlite3 "file:...?mode=ro"` 或只读连接）。
2. **证据三档强制标定**：
   - 每一项慢因结论必须附带**真实代码位置（文件+行号/函数）**、**遥测/日志统计（样本量 N、P50/P90/P99/均值/占比）**或**实机配置/进程快照**，并显式标注证据等级：
     - `【实测已证实】`：有真实遥测时间戳、SQLite 记录、进程/磁盘实测数据直接支撑；
     - `【高度疑似待压测】`：源码路径与触发条件已确证，但缺细粒度探针拆分，需后续隔离压测精化；
     - `【体感错觉/次要因素】`：实测耗时占比极低，或属流式节流/状态展示造成的感知放大。
3. **既有理论与基准工具复用索引（供优化与账本条线锚定）**：
   - 精简与相对更新规格：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/development/`（区分刚性组合下界与负载依赖期望收益，守护不变量核）
   - 标准化工程评测规格：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/scripts/experiments/optimization_spec.py`（`engineering-optimization/1`）
   - 运行态受控监控快照：`~/.local/bin/dev-run-monitor`（`agent-monitor-snapshot/1`）
   - 既有架构草案对照：`docs/15-T1...md` 与 `docs/16-T1...md`（核查哪些实测瓶颈已被 T1 覆盖、哪些属于 T1 之外的新发现或短期低垂果实）。

---

## 三、并行分工矩阵与独立子报告落盘路径

所有独立实证子报告统一写入目录：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/docs/speed-diagnosis/`（该目录仅存放本次诊断 Markdown 文档）：

| 车道 | 负责专员 | 实证排查范围与核心量化指标 | 落盘子报告路径 |
| :--- | :--- | :--- | :--- |
| **Lane 1** | **拓维** | 核心运行时架构层：会话/轮次调度队列、ACP/Provider 子进程冷启动与复用率（Claude / Antigravity / Codex 等）、房间同引擎热进程互踢与多 Bot 并发锁、历史上下文加载与序列化、实装补丁集 `001–006` 潜在同步开销、全员 Bot 默认模型与高推理档位（High effort / Opus / Neon / Carbon）分布对吞吐与排队的影响 | `docs/speed-diagnosis/01-拓维-核心架构与模型调度诊断.md` |
| **Lane 2** | **Koda** | 后端与守护服务运行时：全量统计 `perf-timings.json`（711 轮 + 16 小时桶）与 `launch-timings.json`，拆解 setup / TTFT / 模型流式耗时 / 工具往返耗时 / 队列等待 `queueWhy` / 限流重试退避 `backoffMs`；实测 MCP Server 与 stdio 代理链拉起及调用延迟、`messages.db`（112MB）/`runtime.db` SQLite WAL 锁与 FTS 开销、`checkpoints/` 影子快照 I/O、本地守护进程状态 | `docs/speed-diagnosis/02-Koda-后端运行时与守护服务延迟实测.md` |
| **Lane 3** | **枢接** | 插件内核与上下文协议：排查每轮前后同步钩子（hook / context assembly / memory upkeep / checkpoint）、记忆检索召回耗时、分析 `prompt-split/` 247 份收据的动静切分命中率与 `peakUsed`、量化系统提示词 + 技能清单 + MCP Tool Schema 总字节/Token 膨胀对每轮 Prefill 与 TTFT 的推高效应 | `docs/speed-diagnosis/03-枢接-插件钩子与上下文协议体积诊断.md` |
| **Lane 3B** | **甄技** | 技能治理协查：盘点 `bots.json`、`imported-skills/`、`skill-state/`、`skills-library/` 与内置技能触发挂载机制，量化各主力 Bot 每轮常驻注入技能数/字节体积、重复冗余挂载、入口挟持或导致多轮绕路的技能结构问题 | `docs/speed-diagnosis/03b-甄技-技能挂载冗余与提示词膨胀核查.md` |
| **Lane 3C** | **司巡** | 本机资源与存储协查：只读采样当前 CPU / 内存压力 / Swap 交换、OpenMausBot 及各 CLI/MCP 子进程树数量与驻留内存、`~/.openmausbot/` 各子目录体积分布（`messages.db`、`checkpoints/`、`task-workspaces/`、`providers/`、`attachments/`）及磁盘 I/O 拖慢风险 | `docs/speed-diagnosis/03c-司巡-本机资源进程与存储膨胀巡检.md` |
| **Lane 4** | **绘境** | OpenMausUI 前端与宿主集成：审查线上 `Contents/Resources/ui` 与 `openmausbot-src/src/`，排查流式输出高频状态更新与重渲染、长对话消息树/Markdown/代码高亮/Mermaid 重排卡顿、SSE/WebSocket 帧缓冲与首屏历史加载延迟、右侧栏（`WorkspaceExplorer` / `PlacesRail` / `PluginsPanel`）轮询或主线程阻塞 | `docs/speed-diagnosis/04-绘境-OpenMausUI前端渲染与流式宿主诊断.md` |
| **Lane 5** | **精简** | 端到端耗时账本与 ROI 优化矩阵：基于 `perf-timings.json`、`launch-timings.json`、`messages.db`、`runtime.db`、`prompt-split/` 及已落盘同僚子报告，建立六维端到端耗时账本（①模型 TTFT/生成 vs ②工具与 MCP 往返 vs ③后端调度与冷启动 vs ④插件/上下文装配 vs ⑤前端渲染 vs ⑥协同派工串行绕路），锚定 `optimization_spec.py` 与 `dev-run-monitor` 产出 Top 根因矩阵及按 ROI 排序的「短期立即可改 vs 中长期架构优化」分级路线 | `docs/speed-diagnosis/05-精简-端到端耗时账本与ROI优化矩阵.md` |
