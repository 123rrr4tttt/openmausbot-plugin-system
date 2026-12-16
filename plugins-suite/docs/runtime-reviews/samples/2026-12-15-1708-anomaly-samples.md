# Agent 主动语义回查样本包（2026-12-15 17:08 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-066` / 真实用户消息：`2` 条 / 机械告警：`4` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- `×5` This Google Gemini (Antigravity) account has reached its usage limit, which rese
- `×2` Google Gemini (Antigravity) is at its usage limit.

- `[12-15 16:47]` **快码** (`person`, `337.3s`): This Google Gemini (Antigravity) account has reached its usage limit, which resets Dec 20, 11:12 AM (Asia/Shanghai). Until then, switch this bot to another AI. Before it stopped it
- `[12-15 16:47]` **筑核** (`person`, `244.7s`): This Google Gemini (Antigravity) account has reached its usage limit, which resets Dec 20, 11:12 AM (Asia/Shanghai). Until then, switch this bot to another AI. Before it stopped it
- `[12-15 16:47]` **筑核** (`person`, `9.3s`): This Google Gemini (Antigravity) account has reached its usage limit, which resets Dec 20, 11:12 AM (Asia/Shanghai). Until then, switch this bot to another AI. No tool calls were s
- `[12-15 16:47]` **筑核** (`person`, `286.5s`): This Google Gemini (Antigravity) account has reached its usage limit, which resets Dec 20, 11:12 AM (Asia/Shanghai). Until then, switch this bot to another AI. Before it stopped it
- `[12-15 16:47]` **筑核** (`person`, `45.4s`): This Google Gemini (Antigravity) account has reached its usage limit, which resets Dec 20, 11:12 AM (Asia/Shanghai). Until then, switch this bot to another AI. Before it stopped it
- `[12-15 16:44]` **统领** (`person`, `537.0s`): Google Gemini (Antigravity) is at its usage limit.
- `[12-15 16:43]` **统领** (`person`, `495.7s`): Google Gemini (Antigravity) is at its usage limit.

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `454` 次活动记录；真实工具报错 `17` 次；`Same call repeated` 告警 `1` 次；模型静默等待 >60s `1` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `24` 次（成功 `21` / 失败 `3`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `2` 个，其中**零并发重叠（纯串行）**房间 `0` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×5` `[error: This Google Gemini (Antigravity) account has rea]`
- `×4` `[筑核：失败：This Google Gemini (Antigravity) account has reac]`
- `×2` `[MCP Tool coordinate_bots] You have already opened 5 threads this turn, which is the limit. Do not retry —`
- `×2` `[error: Google Gemini (Antigravity) is at its usage limi]`
- `×1` `[统领：已取消：为优先回答你，停止了已运行 45 分钟的步骤]`
- `×1` `[MCP Tool coordinate_bots] coordinate_bots was not run: title takes at most 80 characters (it has 83). Fix`
- `×1` `[快码：失败：This Google Gemini (Antigravity) account has reac]`
- `×1` `[统领：失败：Google Gemini (Antigravity) is at its usage limit]`

### 3.2 队友协作（`coordinate_bots`）失败根因聚类与最近现场

- `×2` You have already opened 5 threads this turn, which is the limit. Do not retry — finish your tur
- `×1` coordinate_bots was not run: title takes at most 80 characters (it has 83). Fix these and call 
  - `[12-15 16:47:02]` (`d35ff300-0…`) `MCP Tool coordinate_bots` -> coordinate_bots was not run: title takes at most 80 characters (it has 83). Fix these and call it again.
  - `[12-15 16:47:03]` (`d35ff300-0…`) `MCP Tool coordinate_bots` -> You have already opened 5 threads this turn, which is the limit. Do not retry — finish your turn and tell the person which threads you still wanted to open, so they can o
  - `[12-15 16:47:03]` (`d35ff300-0…`) `MCP Tool coordinate_bots` -> You have already opened 5 threads this turn, which is the limit. Do not retry — finish your turn and tell the person which threads you still wanted to open, so they can o

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **d35ff300-07e** (`d35ff300-0…`): 发言成员 `MausBot, 快码, 接榫, 筑核, 统领` / `7` 段发言 / **并行(2次重叠)**
- **30b989e8-473** (`30b989e8-4…`): 发言成员 `MausBot, 统领` / `3` 段发言 / **并行(1次重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×1`：`Same call repeated 5× — shell: MCP Tool coordinate_bots — it may be stuck`
- 模型慢等待 `[12-15 16:46:59]` (`d35ff300-0…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 70 s, but its request is still open. Its model provider 
- 超长运行任务 `[12-15 16:54]` **MausBot** (`standing_thread`): 运行 `888.5s` (`running`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
