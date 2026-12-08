# Agent 主动语义回查样本包（2026-12-08 12:56 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-061` / 真实用户消息：`6` 条 / 机械告警：`4` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- `×4` Google Gemini (Antigravity) stopped with an error (HTTP 400; Google Gemini (Anti

- `[12-08 12:36]` **造趣** (`person`, `9.8s`): Google Gemini (Antigravity) stopped with an error (HTTP 400; Google Gemini (Antigravity) says: "User location is not supported for the API use"). No tool calls were seen before it 
- `[12-08 12:35]` **Otto** (`outside`, `13.0s`): Google Gemini (Antigravity) stopped with an error (HTTP 400; Google Gemini (Antigravity) says: "User location is not supported for the API use"). No tool calls were seen before it 
- `[12-08 12:35]` **明径** (`person`, `13.5s`): Google Gemini (Antigravity) stopped with an error (HTTP 400; Google Gemini (Antigravity) says: "User location is not supported for the API use"). No tool calls were seen before it 
- `[12-08 12:30]` **Otto** (`outside`, `23.5s`): Google Gemini (Antigravity) stopped with an error (HTTP 400; Google Gemini (Antigravity) says: "User location is not supported for the API use"). No tool calls were seen before it 

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `196` 次活动记录；真实工具报错 `11` 次；`Same call repeated` 告警 `4` 次；模型静默等待 >60s `1` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `0` 次（成功 `0` / 失败 `0`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `0` 个，其中**零并发重叠（纯串行）**房间 `0` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×7` `[error: Google Gemini (Antigravity) stopped with an erro]`
- `×2` `[明径 遇到问题：在对话 #和乐是啥 中 的执行失败了：「Google Gemini (Antigravity)]`
- `×1` `[验契：失败：Google Gemini (Antigravity) stopped with an error]`
- `×1` `[Run mcp_agents_propose_team_memory] propose_team_memory was not run: detail takes at most 600 characters (it has 721`

### 3.4 重复循环告警与效率离群点

- 重复告警 `×2`：`Same call repeated 5× — tool: Run manage_task — it may be stuck`
- 重复告警 `×1`：`Same call repeated 5× — shell: python3 -c ' import re, os p = "<PATH> — it may be stuck`
- 重复告警 `×1`：`Same call repeated 5× — shell: ls -la <PATH> — it may be stuck`
- 模型慢等待 `[12-08 12:40:36]` (`b2581294-7…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 64 s, but its request is still open. Its model provider 
- 超长运行任务 `[12-08 12:36]` **明径** (`standing_thread`): 运行 `945.3s` (`completed`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- `[12-08 12:32]` **刊印** / `MEMORY.md`：Durable notes this bot keeps between tasks. The first 200 lines | load at the start of every session — keep this file short and curated. | Longer notes belong in memory/<topic>.md files, read on demand.
