# Agent 主动语义回查样本包（2026-12-19 13:39 UTC+08:00 · 窗口 自补丁生效起截断（原请求 30 分钟 -> 生效后 19 分钟））

- **线上版本**：`v0.1.181-hotupdate-082` / 真实用户消息：`9` 条 / 机械告警：`7` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- `×1` Unknown model ID: gemini-4-carbon (session/set_config_option). No tool calls wer
- `×1` Google Gemini (Antigravity) stopped with an error. Before it stopped it made 13 

- `[12-19 13:29]` **Otto** (`outside`, `11.8s`): Unknown model ID: gemini-4-carbon (session/set_config_option). No tool calls were seen before it stopped.
- `[12-19 13:27]` **矩尺** (`person`, `221.1s`): Google Gemini (Antigravity) stopped with an error. Before it stopped it made 13 tool calls: shell ×13. Its last message, quoted: "⚠ agent executor error: generating and executing: 

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `838` 次活动记录；真实工具报错 `19` 次；`Same call repeated` 告警 `6` 次；模型静默等待 >60s `10` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `17` 次（成功 `15` / 失败 `2`）；房间内被迫串行排队 `0` 次，打开并行车道 `7` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `1` 个，其中**零并发重叠（纯串行）**房间 `0` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `1` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×5` `[MCP Tool start_thread] @Otto has no folder named "<PATH>" — it has no folders; leave folder out`
- `×5` `[MCP Tool start_thread] report_back works only from your own conversation, not a room. Leave it out; the`
- `×1` `[MCP Tool coordinate_bots] files: <PATH>: files in hidden folders or in the app's own data can't be attache`
- `×1` `[File <PATH>] invalid ByteOffset: offset 46080 is beyond the content length (16097 bytes) of l`
- `×1` `[File <PATH>] file does not exist`
- `×1` `[Run coordinate_bots] unknown tool: "coordinate_bots" — check spelling`
- `×1` `[error: Unknown model ID: gemini-4-carbon (session/set_c]`
- `×1` `[error: Google Gemini (Antigravity) stopped with an erro]`
- `×1` `[矩尺：失败：Google Gemini (Antigravity) stopped with an error]`
- `×1` `[python3 - <<'PY' import glob, json, os base = os.path.e] { "output": "Command was terminated by signal or canceled.\n\nNo output from the`
- `×1` `[File <PATH>] permission check failed for read_file "<PATH>": Permission denied for read_file(`

### 3.2 队友协作（`coordinate_bots`）失败根因聚类与最近现场

- `×1` files: <PATH>: files in hidden folders or in the app's own data can't be attached. Nothing was 
- `×1` unknown tool: "coordinate_bots" — check spelling
  - `[12-19 13:27:38]` (`a8270c6d-d…`) `MCP Tool coordinate_bots` -> files: /Users/wangyiliang/.openmausbot/task-workspaces/5b0e6230-55c3-4c7d-b3bf-9e9b32786214/d8b663c4-1b56-4471-bef5-3d585ebaa2cc/02-审查与验收要求-层次边界与推演秩序门禁.md: files in hidde
  - `[12-19 13:29:13]` (`50f8c330-6…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **高阶爆炸力学/#我们单开一个经典物理中的爆炸力学的改造的文件夹** (`a8270c6d-d…`): 发言成员 `Otto, 望远, 格物, 溯源, 矩尺, 砺石, 验契` / `9` 段发言 / **并行(1次重叠)**
- 长排队：`[12-19 13:21]` **高阶爆炸力学/#我们单开一个经典物理中的爆炸力学的改造的文件夹** · `Otto` 等待 `1108.6s` 后执行 `9.8s` (`running`)

### 3.4 重复循环告警与效率离群点

- 重复告警 `×1`：`Same call repeated 5× — shell: MCP Tool start_thread — it may be stuck`
- 重复告警 `×1`：`Same call repeated 5× — shell: MCP Tool coordinate_bots — it may be stuck`
- 重复告警 `×1`：`Same call repeated 10× — shell: MCP Tool start_thread — it may be stuck`
- 重复告警 `×1`：`Same call repeated 5× — tool: Run manage_subagents — it may be stuck`
- 重复告警 `×1`：`Same call repeated 10× — tool: Run manage_subagents — it may be stuck`
- 模型慢等待 `[12-19 13:32:53]` (`95b33d59-6…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 73 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-19 13:34:38]` (`95b33d59-6…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 64 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-19 13:36:31]` (`da2d1d34-f…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 63 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-19 13:36:51]` (`a0330ffd-5…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 61 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-19 13:37:36]` (`9826f23d-3…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 61 s, but its request is still open. Its model provider 
- 超长运行任务 `[12-19 13:27]` **望远** (`work_thread`): 运行 `719.5s` (`completed`)
- 超长运行任务 `[12-19 13:21]` **Otto** (`standing_thread`): 运行 `973.9s` (`completed`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
