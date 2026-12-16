# Agent 主动语义回查样本包（2026-12-11 17:05 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-062` / 真实用户消息：`1` 条 / 机械告警：`4` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- `×3` This Google Gemini (Antigravity) account has reached its usage limit, which rese

- `[12-11 16:44]` **工衍** (`person`, `8.7s`): This Google Gemini (Antigravity) account has reached its usage limit, which resets Dec 13, 11:12 AM (Asia/Shanghai). Until then, switch this bot to another AI. No tool calls were s
- `[12-11 16:44]` **游铸** (`person`, `7.2s`): This Google Gemini (Antigravity) account has reached its usage limit, which resets Dec 13, 11:12 AM (Asia/Shanghai). Until then, switch this bot to another AI. No tool calls were s
- `[12-11 16:44]` **游铸** (`person`, `8.3s`): This Google Gemini (Antigravity) account has reached its usage limit, which resets Dec 13, 11:12 AM (Asia/Shanghai). Until then, switch this bot to another AI. No tool calls were s

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `101` 次活动记录；真实工具报错 `14` 次；`Same call repeated` 告警 `1` 次；模型静默等待 >60s `0` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `6` 次（成功 `6` / 失败 `0`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `1` 个，其中**零并发重叠（纯串行）**房间 `1` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×3` `[error: This Google Gemini (Antigravity) account has rea]`
- `×3` `[MCP Tool propose_team_setup] Invalid input: expected object, received undefined`
- `×2` `[游铸：失败：This Google Gemini (Antigravity) account has reac]`
- `×2` `[MCP Tool propose_team_setup] Invalid discriminator value. Expected 'create' | 'update'`
- `×1` `[error: Your Claude account is out of credits (Claude sa]`
- `×1` `[工衍：失败：This Google Gemini (Antigravity) account has reac]`
- `×1` `[MCP Tool propose_team_setup] Invalid input: expected array, received undefined`
- `×1` `[Run manage_task] cannot kill task "<UUID>/task-116": task is not running (status: DONE)`

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **cd38b57e-3b1** (`cd38b57e-3…`): 发言成员 `工衍, 游铸, 造趣` / `3` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×1`：`Same call repeated 5× — shell: MCP Tool propose_team_setup — it may be stuck`

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
