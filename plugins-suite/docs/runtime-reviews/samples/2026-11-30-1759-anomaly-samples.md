# Agent 主动语义回查样本包（2026-11-30 17:59 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-047` / 真实用户消息：`12` 条 / 机械告警：`6` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- `[11-30 17:32]` (`bf7a2eb8-389…` · `correction`)
  - 用户后续反馈：丢了卢卡奇与晚期卢卡奇

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `762` 次活动记录；真实工具报错 `16` 次；`Same call repeated` 告警 `3` 次；模型静默等待 >60s `8` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `39` 次（成功 `32` / 失败 `7`）；房间内被迫串行排队 `0` 次，打开并行车道 `1` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `6` 个，其中**零并发重叠（纯串行）**房间 `5` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×5` `[Run coordinate_bots] unknown tool: "coordinate_bots" — check spelling`
- `×2` `[File <PATH>] target content not found in the file; the Target must exactly match existing fil`
- `×1` `[Run mcp_agents_coordinate_bots] This agent already completed your assignment. Do not send acknowledgements or ap`
- `×1` `[Run mcp_agents_wait_until] A wait needs the person's own request in this chat or a verified continuation of`
- `×1` `[Run mcp_agents_coordinate_bots] files: <PATH>: files in hidden folders or in the app's own data can't be attache`
- `×1` `[PYTHONDONTWRITEBYTECODE=1 PATH="$PWD/.tools/experiments]`
- `×1` `[巧匠：已取消：Stopped with the request it was for]`
- `×1` `[铸器：已取消：47 项既有回归测试已全部通过，现已交由「巧匠」开展 9 类广义环境/脱敏/逃逸/生命周期对抗测]`
- `×1` `[铸器：已取消：Stopped with the request it was for]`
- `×1` `[Run mcp_agents_session_search] session_search needs a query (a few content words) or a since span, for example`
- `×1` `[Run mcp_agents_session_search] Reading a message needs both thread_id and message_id, copied from a session_sea`

### 3.2 队友协作（`coordinate_bots`）失败根因聚类与最近现场

- `×5` unknown tool: "coordinate_bots" — check spelling
- `×1` This agent already completed your assignment. Do not send acknowledgements or approvals as new 
- `×1` files: <PATH>: files in hidden folders or in the app's own data can't be attached. Nothing was 
  - `[11-30 17:34:29]` (`ba78731d-e…`) `Run mcp_agents_coordinate_bots` -> This agent already completed your assignment. Do not send acknowledgements or approvals as new work. Finish with your decision; results return automatically. Only use rew
  - `[11-30 17:48:35]` (`bf7a2eb8-3…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[11-30 17:48:35]` (`bf7a2eb8-3…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[11-30 17:48:35]` (`bf7a2eb8-3…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[11-30 17:48:35]` (`bf7a2eb8-3…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[11-30 17:49:04]` (`bf7a2eb8-3…`) `Run mcp_agents_coordinate_bots` -> files: /Users/wangyiliang/.openmausbot/task-workspaces/5b0e6230-55c3-4c7d-b3bf-9e9b32786214/d8b663c4-1b56-4471-bef5-3d585ebaa2cc/01-写作与工作要求-形式内容分离与生产概念统一.md: files in hid
  - `[11-30 17:51:40]` (`a44172e8-d…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **ba78731d-e64** (`ba78731d-e…`): 发言成员 `MausBot, Nimbus, Otto` / `7` 段发言 / **串行(0重叠)**
- **e06b27d7-94e** (`e06b27d7-9…`): 发言成员 `MausBot, 构枢, 铸器` / `5` 段发言 / **并行(1次重叠)**
- **7b80cc25-2df** (`7b80cc25-2…`): 发言成员 `MausBot, 巧匠, 铸器` / `4` 段发言 / **串行(0重叠)**
- **bf7a2eb8-389** (`bf7a2eb8-3…`): 发言成员 `MausBot, Otto, 政枢, 疾行` / `4` 段发言 / **串行(0重叠)**
- **a44172e8-d84** (`a44172e8-d…`): 发言成员 `MausBot, 接榫` / `2` 段发言 / **串行(0重叠)**
- **信息系统与信息处理核主线开发/#你以后写报告专门给出一份外部视角报告，就是这个系** (`938d1907-6…`): 发言成员 `筑核, 统领` / `2` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×1`：`Same call repeated 5× — edit: File concept_workbench/experiments/state_machine.py — it may`
- 重复告警 `×1`：`Same call repeated 10× — edit: File concept_workbench/experiments/state_machine.py — it ma`
- 重复告警 `×1`：`Same call repeated 5× — edit: File concept_workbench/experiments/__init__.py — it may be s`
- 模型慢等待 `[11-30 17:51:11]` (`1b98acae-0…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 62 s, but its request is still open. Its model provider 
- 模型慢等待 `[11-30 17:52:59]` (`15111d35-6…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 69 s, but its request is still open. Its model provider 
- 模型慢等待 `[11-30 17:56:03]` (`03b97013-4…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 70 s, but its request is still open. Its model provider 
- 模型慢等待 `[11-30 17:57:37]` (`1f0be7a7-7…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 71 s, but its request is still open. Its model provider 
- 模型慢等待 `[11-30 17:59:26]` (`1b98acae-0…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 72 s, but its request is still open. Its model provider 
- 超长运行任务 `[11-30 17:49]` **Otto** (`work_thread`): 运行 `630.2s` (`completed`)
- 超长运行任务 `[11-30 17:49]` **构枢** (`work_thread`): 运行 `655.3s` (`running`)
- 超长运行任务 `[11-30 17:38]` **铸器** (`standing_thread`): 运行 `667.7s` (`cancelled`)
- 超长运行任务 `[11-30 17:38]` **MausBot** (`standing_thread`): 运行 `716.5s` (`cancelled`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- `[11-30 17:49]` **疾行** / `MEMORY.md`：Durable notes this bot keeps between tasks. The first 200 lines | load at the start of every session — keep this file short and curated. | Longer notes belong in memory/<topic>.md files, read on demand.
