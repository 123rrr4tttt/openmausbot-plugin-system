# Agent 主动语义回查样本包（2026-12-04 17:07 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-058` / 真实用户消息：`2` 条 / 机械告警：`10` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `395` 次活动记录；真实工具报错 `11` 次；`Same call repeated` 告警 `1` 次；模型静默等待 >60s `8` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `16` 次（成功 `13` / 失败 `3`）；房间内被迫串行排队 `0` 次，打开并行车道 `2` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `2` 个，其中**零并发重叠（纯串行）**房间 `2` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×2` `[Run coordinate_bots] unknown tool: "coordinate_bots" — check spelling`
- `×2` `[Run mcp_agents_assignment_status] Assignment <UUID> can't be read here: it was handed off from a room or by anothe`
- `×1` `[Run mcp_agents_propose_team_memory] propose_team_memory was not run: detail takes at most 600 characters (it has 662`
- `×1` `[File <PATH>] file does not exist`
- `×1` `[File <PATH>] invalid ByteOffset: offset 184000 is beyond the content length (177444 bytes) of`
- `×1` `[Run mcp_concept-workbench_cwb_exp_check] { "exit_code": 1, "stdout": "", "stderr": "concept-workbench: EXP_ERROR: path es`
- `×1` `[Run mcp_concept-workbench_cwb_exp_catalog] { "exit_code": 2, "stdout": "", "stderr": "concept-workbench: CATALOG_ITEM_NOT_F`
- `×1` `[Run mcp_agents_coordinate_bots] No bot with id or name "<UUID>" — call list_bots and copy the exact id from the`
- `×1` `[Run mcp_concept-workbench_cwb_exp_check] { "exit_code": 1, "stdout": "", "stderr": "concept-workbench: EXP_ERROR: diction`

### 3.2 队友协作（`coordinate_bots`）失败根因聚类与最近现场

- `×2` unknown tool: "coordinate_bots" — check spelling
- `×1` No bot with id or name "<UUID>" — call list_bots and copy the exact id from the result. You can
  - `[12-04 16:51:39]` (`ead953cc-f…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[12-04 16:51:39]` (`ead953cc-f…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[12-04 16:53:46]` (`610db64c-8…`) `Run mcp_agents_coordinate_bots` -> No bot with id or name "6bc40a19-1108-4841-8491-94b61f9380e8" — call list_bots and copy the exact id from the result. You can reach: 探微 (id b36a2cfc-da54-40ef-9221-8ad1a8

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **610db64c-8d2** (`610db64c-8…`): 发言成员 `MausBot, Otto, 矩尺, 验契` / `4` 段发言 / **串行(0重叠)**
- **ead953cc-f40** (`ead953cc-f…`): 发言成员 `MausBot, 筑核, 统领` / `3` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×1`：`Same call repeated 5× — edit: File 团队Agent协同/prototype_v02/projector_v02.py — it may be st`
- 模型慢等待 `[12-04 16:58:32]` (`89f2ffd6-e…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 74 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-04 16:59:16]` (`9892d8c7-9…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 63 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-04 17:02:02]` (`89f2ffd6-e…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 62 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-04 17:03:06]` (`95b33d59-6…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 66 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-04 17:07:32]` (`89f2ffd6-e…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 63 s, but its request is still open. Its model provider 
- 超长运行任务 `[12-04 16:53]` **验契** (`standing_thread`): 运行 `642.1s` (`completed`)
- 超长运行任务 `[12-04 16:52]` **构枢** (`work_thread`): 运行 `937.2s` (`running`)
- 超长运行任务 `[12-04 16:50]` **Otto** (`standing_thread`): 运行 `1026.0s` (`running`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
