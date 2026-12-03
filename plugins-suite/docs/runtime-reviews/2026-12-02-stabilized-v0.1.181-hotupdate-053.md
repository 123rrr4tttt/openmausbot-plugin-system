# OpenMausBot 新补丁通过稳定期验收报告（2026-12-02 17:00 UTC+08:00）

- **补丁生效起点**：`2026-12-02 11:59:36 UTC+08:00`（来源：`reload-status.bootedAt`；`位于生效节点之后`）
- **回放窗口**：`30 分钟`（自 `2026-12-02 16:30:55 UTC+08:00` 至 `2026-12-02 17:00 UTC+08:00`）
- **线上激活 / 运行版本**：`v0.1.181-hotupdate-053` / `v0.1.181-hotupdate-053`（最新构建包：`v0.1.181-hotupdate-053`，`patchLevel=53`，专题数：`11`）
- **本版增量补丁与设计摘要**：`(未声明)` — 未在 patch-intents.json 中声明该版本的专属设计意图
- **门禁与提示数**：`3` 项（阻断级本版意图/P0：`0` 项）
- **稳定期状态机**：已连续通过 6/6 个 30 分钟零告警观察窗口（共观察 27 轮 · 密集补丁加严模式），进入稳定期并触发 Agent 终审语义复核。

## 一、本次补丁设计意图对照验收（自生效节点起 · 第一参照）

- 当前运行版本尚未在 `patch-intents.json` 登记专属设计意图契约。

### 1.1 既有已合入补丁设计意图对照（非本次补丁新增，独立归属）

- **[FAIL]** `PATCH-038 / TOPIC-05` · 房间多成员并行车道（不因单通道锁死导致串行排队）：多Bot房间=1（零重叠纯串行=1），one-at-a-time=0次，房间长排队>30s=0次
- **[PASS]** `PATCH-003 / PATCH-038 / TOPIC-05` · 跨引擎工具预算与核心能力可见性：生效后 unknown tool 丢失报错=0 次
- **[PASS]** `PATCH-008 / PATCH-026 / TOPIC-06` · 本地补丁完整性与热更激活一致：全部完好且零异常中断

### 1.2 补丁未设计覆盖的运行问题（不归咎于当前补丁，列为新补丁候选）

- `[P2]` 模型静默等待 >60s 共 7 次 — *属上游模型响应时延/网络抖动，非当前补丁设计变更点。*
- `[P1]` 当前版本生效后 updater.log 新增 5 条报错 — *属当前版本未设计修复项（已由下一版 PATCH-044 覆盖）。*

### 1.3 汇总告警清单

- `[P2 · cumulative_intent]` [既有补丁意图未达成 · PATCH-038 / TOPIC-05] 房间多成员并行车道（不因单通道锁死导致串行排队）：多Bot房间=1（零重叠纯串行=1），one-at-a-time=0次，房间长排队>30s=0次
- `[P2 · uncovered_runtime]` [未设计覆盖项] 模型静默等待 >60s 共 7 次
- `[P2 · uncovered_runtime]` [未设计覆盖项] 当前版本生效后 updater.log 新增 5 条报错

## 二、运行历史回放统计（messages.db & runtime.db）

- 窗口消息总量：`316` 条，覆盖活跃线程：`7` 条，SQLite 碎片页：`54`
- 失败通知/中断计数：`{"activity_error": 2}`
- 跨线程错误与摩擦信号分布（命中条数 / 涉及线程数）：
  - `timeout_or_stall`: `8` 次（跨 `2` 条线程）
- 窗口内跨 Bot 派工状态分布：`{"completed": 4, "running": 1}`

### 执行轨迹实测（工具报错 · 队友协作 · 房间并发 · 效率瓶颈）

- 工具调用活动 `271` 次：真实工具报错 `2` 次，`Same call repeated` 重复告警 `0` 次，模型等待 >60s `7` 次
- 队友协作（`coordinate_bots`）：总 `2` 次（成功 `2` / 失败 `0`），房间串行排队 `0` 次，打开并行车道 `0` 次
- 房间并发实测：多 Bot 房间 `1` 个（零重叠纯串行 `1` 个），`one-at-a-time` 队列提示 `0` 次，房间长排队 >30s `0` 次
  - 高频真实报错 `×1`：`[Run mcp_agents_attach_file] files in hidden folders or in the app's own data can't be attached`
  - 高频真实报错 `×1`：`[Run mcp_agents_session_search] Reading a message needs both thread_id and message_id, copied from a session_sea`

## 三、补丁副作用、记忆卫生与资源水位核查

- **日志面**：`updater.log` 总报错 `51`（当前热更激活后新增 `5`）；自动更新守护近 200 行报错 `0`；回滚阻断列表：`[]`
- **记忆与上下文卫生**：全局 `About me` `4` 行；含删除线 `MEMORY.md` 的 Bot `1` 个；专题笔记 `5` 篇（缺 `scope:` `0` 篇）；团队记忆 `accepted` `61` 条
- **磁盘与内存水位**：`~/.openmausbot` 总占 `35679 MB`（`checkpoints/` `2168 MB`，`local-updates/` `201 MB` / `3` 份包）；`prompt-split/` 共 `297` 份（无 `leaves` 旧格式 `0` 份）；常驻进程总 RSS `4121.8 MB`（`antigravity-acp` `4` 个 / `1295.6 MB`）
- **多包或大体积影子池**：`[{"pool": "1aeb25e26d2e1be3", "packs": 2, "sizeMB": 12}, {"pool": "40c9824aa4def06a", "packs": 2, "sizeMB": 1011}, {"pool": "7065b2a9af17655c", "packs": 7, "sizeMB": 58}, {"pool": "a8a0d622f547dba7", "packs": 3, "sizeMB": 8}]`

## 四、审查结论槽位（由拓维结合具体证据填写）

1. **确认为已有补丁引入的副作用/退化（优先修）**：
2. **跨线程重复出现的痛点（建议立项新补丁）**：
3. **上游已覆盖或长期无收益的旧补丁（建议精简/退役）**：
