# OpenMausBot 定期运行历史回放与补丁审查底单（2026-11-30 02:22 UTC+08:00）

- **补丁生效起点**：`2026-11-30 00:39:28 UTC+08:00`（来源：`reload-status.bootedAt`；`已严格截断至生效节点之后，零混入旧版噪音`）
- **回放窗口**：`自补丁生效起（约 102 分钟）`（自 `2026-11-30 00:39:28 UTC+08:00` 至 `2026-11-30 02:22 UTC+08:00`）
- **线上激活 / 运行版本**：`v0.1.181-hotupdate-043` / `v0.1.181-hotupdate-043`（最新构建包：`v0.1.181-hotupdate-044`，`patchLevel=44`，专题数：`11`）
- **本版增量补丁与设计摘要**：`PATCH-039, PATCH-040, PATCH-041, PATCH-042, PATCH-043` — 有界商视口与多 Bot 气泡隔离、L0–L3 几何支撑域与作用域记忆召回、L2→L1→L0 记忆层次治理与删除线/跨 key 清理
- **门禁与提示数**：`8` 项（阻断级本版意图/P0：`1` 项）

## 一、本次补丁设计意图对照验收（自生效节点起 · 第一参照）

| 补丁 | 设计意图 | 验收结论 | 生效后实测证据 |
| :--- | :--- | :---: | :--- |
| `PATCH-042 / PATCH-043` | 记忆层次卫生（无删除线残留、专题笔记带 scope: 支撑域） | **PASS** | 含删除线 Bot=0，缺 scope: 专题笔记=0/5 |
| `PATCH-042` | L0–L3 支撑域限制映射防跨域串味与重影 | **PASS** | 生效后用户真实串味/跨房间/重影反馈=0 次 |
| `PATCH-039 / PATCH-040 / PATCH-041` | 有界商视口与多 Bot 气泡稳定渲染 | **PASS** | 生效后用户真实视口跳动/白屏/清气泡反馈=0 次 |
| `PATCH-043` | 热更激活后零异常重启中断 | **PASS** | 生效后真实异常重启中断通知=0 次 |

### 1.1 既有已合入补丁设计意图对照（非本次补丁新增，独立归属）

- **[FAIL]** `PATCH-038 / TOPIC-05` · 房间多成员并行车道（不因单通道锁死导致串行排队）：多Bot房间=4（零重叠纯串行=3），one-at-a-time=1次，房间长排队>30s=0次
- **[FAIL]** `PATCH-003 / PATCH-038 / TOPIC-05` · 跨引擎工具预算与核心能力可见性：生效后 unknown tool 丢失报错=2 次
- **[PASS]** `PATCH-008 / PATCH-026 / TOPIC-06` · 本地补丁完整性与热更激活一致：全部完好且零异常中断

### 1.2 补丁未设计覆盖的运行问题（不归咎于当前补丁，列为新补丁候选）

- `[P1]` 队友协作调用失败 5/22 次（主因：files: <PATH>: that file is outside your working folder and was not saved during this turn） — *未在当前生效补丁的设计范围内，建议作为新补丁候选（如 PATCH-045）。*
- `[P2]` Same call repeated 重复告警 26 次（含截断标题误报） — *未在当前生效补丁的设计范围内，建议独立立项修复 loop-guard 参数哈希。*
- `[P2]` 模型静默等待 >60s 共 39 次 — *属上游模型响应时延/网络抖动，非当前补丁设计变更点。*
- `[P1]` 当前版本生效后 updater.log 新增 3 条报错 — *属当前版本未设计修复项（已由下一版 PATCH-044 覆盖）。*
- `[P1]` 常驻进程总 RSS 7580.1 MB，antigravity-acp 8 槽 — *属当前版本未设计收紧项（已由下一版 PATCH-044 收紧至 8 槽 / 4GB 水位）。*

### 1.3 汇总告警清单

- `[P2 · cumulative_intent]` [既有补丁意图未达成 · PATCH-038 / TOPIC-05] 房间多成员并行车道（不因单通道锁死导致串行排队）：多Bot房间=4（零重叠纯串行=3），one-at-a-time=1次，房间长排队>30s=0次
- `[P2 · cumulative_intent]` [既有补丁意图未达成 · PATCH-003 / PATCH-038 / TOPIC-05] 跨引擎工具预算与核心能力可见性：生效后 unknown tool 丢失报错=2 次
- `[P1 · in_scope_intent]` 生效后窗口内跨 Bot 派工失败 5 次
- `[P2 · uncovered_runtime]` [未设计覆盖项] 队友协作调用失败 5/22 次（主因：files: <PATH>: that file is outside your working folder and was not saved during this turn）
- `[P2 · uncovered_runtime]` [未设计覆盖项] Same call repeated 重复告警 26 次（含截断标题误报）
- `[P2 · uncovered_runtime]` [未设计覆盖项] 模型静默等待 >60s 共 39 次
- `[P2 · uncovered_runtime]` [未设计覆盖项] 当前版本生效后 updater.log 新增 3 条报错
- `[P2 · uncovered_runtime]` [未设计覆盖项] 常驻进程总 RSS 7580.1 MB，antigravity-acp 8 槽

## 二、运行历史回放统计（messages.db & runtime.db）

- 窗口消息总量：`2106` 条，覆盖活跃线程：`14` 条，SQLite 碎片页：`0`
- 失败通知/中断计数：`{"activity_error": 31}`
- 跨线程错误与摩擦信号分布（命中条数 / 涉及线程数）：
  - `timeout_or_stall`: `41` 次（跨 `7` 条线程）
  - `tool_missing_or_dropped`: `3` 次（跨 `1` 条线程）
  - `auth_or_permission`: `1` 次（跨 `1` 条线程）
- 窗口内跨 Bot 派工状态分布：`{"cancelled": 1, "completed": 19, "failed": 5, "running": 6, "waiting": 1}`

### 执行轨迹实测（工具报错 · 队友协作 · 房间并发 · 效率瓶颈）

- 工具调用活动 `1946` 次：真实工具报错 `31` 次，`Same call repeated` 重复告警 `26` 次，模型等待 >60s `39` 次
- 队友协作（`coordinate_bots`）：总 `22` 次（成功 `17` / 失败 `5`），房间串行排队 `1` 次，打开并行车道 `0` 次
- 房间并发实测：多 Bot 房间 `4` 个（零重叠纯串行 `3` 个），`one-at-a-time` 队列提示 `1` 次，房间长排队 >30s `0` 次
  - 高频真实报错 `×5`：`[error: Google Gemini (Antigravity) stopped with an erro]`
  - 高频真实报错 `×4`：`[File <PATH>] file does not exist`
  - 高频真实报错 `×4`：`[Run mcp_agents_coordinate_bots] files: <PATH>: that file is outside your working folder and was not saved during`
  - 高频真实报错 `×2`：`[拓维 遇到问题：在对话 #Wave 2：纯净提速热更包构建与零中断排空预装 中 的执行失败了：「Google ]`
  - 高频真实报错 `×2`：`[Run mcp_agents_attach_file] that file is outside your working folder and was not saved during this turn, so`
  - 队友调用失败 `×4`：files: <PATH>: that file is outside your working folder and was not saved during this turn, so 
  - 队友调用失败 `×1`：files: <PATH>: files in hidden folders or in the app's own data can't be attached. Nothing was 

### 近期用户显式反馈/摩擦采样（用于提炼新补丁需求或补丁副作用）

- `[11-30 02:18]` (`365a1f97-637…`): 每一个这个审查都应该从这个补丁生效为节点开始 以这个补丁的设计意图 为这个参考对象除非是这个补丁没有设计的部分
- `[11-30 02:04]` (`365a1f97-637…`): 我让你查得更多是这个直接的这个就是运行过程的就是30分钟窗口内的一些调用啊这个报错呀效率低呀不符合设计预期之类的， 你比如说我遇到的就有这个现在这个房间内还是串行， 然后这个agent调用这个队友还是有一定的问题
- `[11-30 01:54]` (`365a1f97-637…`): 尤其是补丁新加入或者是密集加入的以半小时为窗口轮询直至到稳定期
- `[11-30 01:50]` (`365a1f97-637…`): 组织这个定期的这个运行历史回放或审查 这个工作来让你认清这个我们需要的补丁和一些这个补丁带来的问题
- `[11-30 00:44]` (`365a1f97-637…`): 现在让精简来扫描一下这个当前所有补丁还有这个本身的这个运行中的冗余以及这个可能的漏洞
- `[11-30 00:42]` (`cb4504e7-aaf…`): 现在让精简来扫描一下这个当前所有补丁还有这个本身的这个运行中的冗余以及这个可能的漏洞

## 三、补丁副作用、记忆卫生与资源水位核查

- **日志面**：`updater.log` 总报错 `42`（当前热更激活后新增 `3`）；自动更新守护近 200 行报错 `0`；回滚阻断列表：`[]`
- **记忆与上下文卫生**：全局 `About me` `3` 行；含删除线 `MEMORY.md` 的 Bot `0` 个；专题笔记 `5` 篇（缺 `scope:` `0` 篇）；团队记忆 `accepted` `48` 条
- **磁盘与内存水位**：`~/.openmausbot` 总占 `23423 MB`（`checkpoints/` `1954 MB`，`local-updates/` `176 MB` / `2` 份包）；`prompt-split/` 共 `145` 份（无 `leaves` 旧格式 `99` 份）；常驻进程总 RSS `7580.1 MB`（`antigravity-acp` `8` 个 / `4936.4 MB`）
- **多包或大体积影子池**：`[{"pool": "1aeb25e26d2e1be3", "packs": 2, "sizeMB": 10}, {"pool": "40c9824aa4def06a", "packs": 1, "sizeMB": 930}, {"pool": "7065b2a9af17655c", "packs": 7, "sizeMB": 58}, {"pool": "a8a0d622f547dba7", "packs": 3, "sizeMB": 6}]`

## 四、审查结论槽位（由拓维结合具体证据填写）

1. **确认为已有补丁引入的副作用/退化（优先修）**：
2. **跨线程重复出现的痛点（建议立项新补丁）**：
3. **上游已覆盖或长期无收益的旧补丁（建议精简/退役）**：
