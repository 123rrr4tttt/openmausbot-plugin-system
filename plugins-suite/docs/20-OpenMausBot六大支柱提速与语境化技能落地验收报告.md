# 20 · OpenMausBot 六大支柱系统提速与语境化技能落地验收报告

- **实施与收验时间**：2026-11-29 20:25–21:50（Asia/Shanghai，UTC+08:00）
- **总协调**：Nimbus（后勤幕僚长）
- **并行实施与门禁专员**：拓维（Lane C 核心复用/并发车道/批量原语 + Wave 2 `PATCH-038` 纯净热更构建）、枢接（Lane B 分叶水位/语境化提炼算子/内容降噪）、Koda（Lane A 握手去阻塞/共享检查点/后台退让）、绘境（Lane D 双语流式零延迟渲染/多窗休眠/选择器隔离）、甄技（Lane E 33 同僚部门技能白名单与 24 项私有技能语境化主从拆解）
- **严格守界**：**0 模型/推理档位下调**、**0 上下文窗口硬上限裁切**、**0 未批准流形工作台插件（`PATCH-003/004/005`）混入线上**、**0 在途活跃回合强杀中断**。

---

## 一、上线交付凭证与当前生效状态

| 交付层级 | 标识与校验指纹 | 当前运行态 | 一键可逆回退入口 |
| :--- | :--- | :--- | :--- |
| **线上纯净热更包** | **`v0.1.181-hotupdate-038`**（`PATCH-038`：`503ebca3...`，61 文件，流形插件符号扫描 `0` 命中）<br>• `uiIndexSha256`: `276d31699d246b7bfc52032003d1b149870bcd93c37a6b481969340b58e24946`<br>• `serverEntrySha256`: `9db7bc5f4d2af660e703048e5ee7b2c5063d7566edb6aae19b6ba271d0d32a7b`<br>• `/Applications/OpenMausBot.app` 原签名未动（`CDHash=fa07c35e...`） | • **前端 `current-ui`**：**已原子切换生效**（按 `⌘R` 或新开窗口即加载）<br>• **服务端 `server/`**：**已预装就绪**，`local-auto-updater` 每 60s 巡检排空，待在途活跃回合（如 `政枢`）空闲后经 `PATCH-026` 自动无损热重载 | `python3 ~/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-patches/scripts/apply-local-update.py rollback`（回退至 `v0.1.181-hotupdate-037`） |
| **全队技能治理与配置层** | • 全员静态前缀 `Rules for every bot`（DAG 分波批处理 + 跨仓快路径豁免）<br>• `skillReview.intervalSteps`: `50 → 100`<br>• 33 份 `skill-state/<botId>/imported-skills.json`<br>• 24 项私有技能 `.revisions/` 原子拆解（`SKILL.md <= 2.5 KB` + `references/`） | **已在线上 100% 即时生效** | `app_settings` Undo 卡片 + 甄技备份快照 [`restore.py`](file:///Users/wangyiliang/.openmausbot/workspaces/db907d59-9154-44dd-b3ac-f3a168abbb6b/backups/2026-11-29-speed-opt/restore.py)（含 253 份 SHA-256） |
| **隔离演进仓正本** | `/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/` | 全仓 `pnpm typecheck` 0 错、`oxlint` 0 警告、打包冒烟与四站点 Python 契约（28/28）**100% 全绿** | Git 工作树与 `omb-host-src` 水位追踪 |

---

## 二、六大支柱落地清单与实测定量收益

### 1. 握手协议去阻塞与会话保活复用（支柱一 & 二）
- **根治 `PATCH-025` 按轮重启与盲重锚**：新增会话级稳定句柄 `X-OMB-Session-Handle`（内存热刷每轮凭据/环境/预算）与纯拓扑键 `mcpTopologyKey`，并将健康未压缩会话 `ACP_PROMPT_RE_ANCHOR_TURNS` 置 `0`；实测跨轮保活复用耗时 **`0.100 ms`（`0` 次子进程冷重启）**。
- **连接器 `< 1 ms` SWR 秒回与本地回环默认直连**：非沙盒环境默认开启 `ownMcpHttpEnabled`，`composio.ts` 与 `connector-proxy.ts` 引入进程内 SWR 工具目录缓存及 `NO_CONNECTED_APPS` 零网络短路；冷握手阻塞从 **`1,204.5 ms`（极端 `4,050 ms`）降至 `0.117–0.621 ms`（`-99.95%+`）**。
- **复合纤维槽 $D_0$ 与自适应热池**：ACP 热会话按 `(threadId, botId, cwd, audience)` 隔离，`antigravityAgent` 房间多成员换人发言走 `renderRoomDelta` 增量续接（同时保留 `claudeAgent`/`codex` 单槽 `spokeLast` 安全门控，`114/114` 含 12 组 500 步随机性质测试全绿）；空闲热池上限升至 `16` 槽并配 `<1.5 GiB` 内存自适应收缩与 15 分钟回收器。

### 2. 分叶 SHA-256 水位缓存与内容结构降噪（支柱二 & 六）
- **18 锚点分叶增量发射**：`prompt-split.ts` 按叶子独立追踪 SHA-256 水位，移除 `@mention` 整包重发；4,266 B 样本下纯 `availability` 忙闲跳变下发从 **`4,362 B` 降至 `0 B`（`-100%`）**，单叶变更仅发 **`158 B`（`-96.4%`）**。
- **静态底座与记忆/回执净化**：`buildSystemPrompt` 自动去重双写 `SIGN_IN_PROMPT`（立省 `~2.58 KB`）；`bot-folder.ts` 运行时过滤 `MEMORY.md` 中 `~~...~~ · superseded` 划线废行（磁盘原样保留）；`peer-delivery.ts` 与 `room-transcript.ts` 自动剥离前序进度碎语并抢救文件/哈希锚点；`delta-context.ts` 引入 `HandedState.ranges` 闭区间压缩防超 200 缺口清零。

### 3. 自动提炼技能局部语境化重构与全队白名单治理（支柱六 §7.1）
- **重写 `skill-review.ts` v2 提炼算子**：反转默认至 `"Nothing to save"`，废除 `"broaden When to Use"` 与禁配子文件锁，硬限主 `SKILL.md <= 2,500` 字符并解锁 `ReviewChange.references`，强制语境方差检验、DAG 批处理与快路径旁路豁免。
- **宿主 `context_scope` 拉回挂载与双语匹配**：`skills-library.ts` 实现 `cwd_prefixes / rooms / task_modes / contrasts / activation` 拉回过滤；`skill-library.ts` 先剥离宿主安全信封再做 `\b` 词边界匹配（884 真实回合回放：`openmausbot-docs` 误注 `-99.2%`，`data-dashboards` 误注 `-92.2%`）；`skill-fit.ts` 补齐汉字 `2-gram` 与 8 字符词干。
- **存量技能治理实效**：33 位同僚部门导入白名单使每轮软链校验从 **`2,079` 降至 `90`（`-95.7%`）**；24 项超限私有技能主入口从 **`180.3 KB` 压至 `54.8 KB`（`-69.6%`）**。

### 4. 影子 Git 共享对象池、后台退让、并发车道与批量原语（支柱三 & 五）
- **影子 Git 1x 共享池与净树快跳**：`checkpoints.ts` 建立 `_pools/<cwdHash>/objects` 硬链共享池，排除 `.lake/`、`release/`、`*-wal` 及 `>5 MiB` 二进制；第 2 个同目录 Bot 初始化耗时 **`-50.8%`（私有对象仅 `380 B`，去重 `99.6%`）**，只读 `consult` 快照 **`0.81 ms`（`-99.8%`）**。
- **前台优先退让**：`side-jobs.ts`（并发收紧为 `1`）与 `memory-upkeep.ts` 在前台有活跃轮次或可用+非活跃内存 `< 1.5 GiB` 时禁止派生重型 `generateMemoryText` 子进程并自动推迟维护。
- **房间并行车道 + 咨询并发槽 + 批量工具原语**：`runtime.ts` 与 `room-member-lock.ts` 支持房间多成员并行派工车道与忙碌 Bot 最多 `2` 个并发只读 `consult` 槽位；`agents-catalog.ts` 与 `agents-call.ts` 为 `session_search`（`queries[]`）、`attach_file`（`paths[]`）、`close_thread`（`thread_ids[]`）、`list_room_targets`（`include_threads`）提供单次并发批量执行（满载 72 工具列表拟合严格 `<= 56,000 B`）。

### 5. 双语流式零延迟渲染与多窗口休眠（支柱四）
- **中文首字零暂扣**：`live-reply.ts` 遇汉字、全角标点与中文语境短词零延迟释放上屏（暂扣字符数 **`0`**），仅暂扣尾部疑似未闭合 ASCII 密钥，并以增量前缀缓存将脱敏复杂度从 $O(M\cdot L)$ 降至 $O(L)$；叠加单帧 `rAF` 聚帧、失焦窗口暂停吉祥物/流光动画、`GroupView` 细粒度选择器重绘隔离及非打开会话 `SNAPSHOT_TAIL = 4` 首屏瘦身（前端 37 套件 `317/317` 全绿）。

---

## 三、关联文档索引
- 诊断总报告：[18-OpenMausBot总体运行速度慢全链路实证诊断报告.md](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/docs/18-OpenMausBot总体运行速度慢全链路实证诊断报告.md)
- 优化设计总方案（v3）：[19-OpenMausBot零模型折损纯框架与缓存系统性优化总方案.md](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/docs/19-OpenMausBot零模型折损纯框架与缓存系统性优化总方案.md)
- 技能语境化与白名单收验台账：[06-甄技-技能语境化重构与白名单门禁收验.md](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/docs/speed-diagnosis/06-甄技-技能语境化重构与白名单门禁收验.md)
