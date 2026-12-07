# Agent 主动语义回查样本包（2026-12-05 13:19 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-058` / 真实用户消息：`7` 条 / 机械告警：`6` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- `×7` Unknown model ID: gemini-4-carbon (session/set_config_option). No tool calls wer

- `[12-05 13:01]` **Otto** (`outside`, `15.1s`): Unknown model ID: gemini-4-carbon (session/set_config_option). No tool calls were seen before it stopped.
- `[12-05 13:01]` **Otto** (`person`, `21.3s`): Unknown model ID: gemini-4-carbon (session/set_config_option). No tool calls were seen before it stopped.
- `[12-05 13:01]` **明径** (`person`, `45.2s`): Unknown model ID: gemini-4-carbon (session/set_config_option). No tool calls were seen before it stopped.
- `[12-05 13:00]` **Otto** (`person`, `45.9s`): Unknown model ID: gemini-4-carbon (session/set_config_option). No tool calls were seen before it stopped.
- `[12-05 12:59]` **Otto** (`person`, `37.9s`): Unknown model ID: gemini-4-carbon (session/set_config_option). No tool calls were seen before it stopped.
- `[12-05 12:54]` **Otto** (`outside`, `42.5s`): Unknown model ID: gemini-4-carbon (session/set_config_option). No tool calls were seen before it stopped.
- `[12-05 12:53]` **明径** (`person`, `43.8s`): Unknown model ID: gemini-4-carbon (session/set_config_option). No tool calls were seen before it stopped.

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `15` 次活动记录；真实工具报错 `9` 次；`Same call repeated` 告警 `0` 次；模型静默等待 >60s `0` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `0` 次（成功 `0` / 失败 `0`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `0` 个，其中**零并发重叠（纯串行）**房间 `0` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×7` `[error: Unknown model ID: gemini-4-carbon (session/set_c]`
- `×2` `[明径 遇到问题：在对话 #和乐是啥 中 的执行失败了：「Unknown model ID: gemini-4-]`

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
