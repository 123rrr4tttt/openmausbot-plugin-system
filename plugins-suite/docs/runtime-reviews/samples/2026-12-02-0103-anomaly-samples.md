# Agent 主动语义回查样本包（2026-12-02 01:03 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-052` / 真实用户消息：`4` 条 / 机械告警：`7` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `711` 次活动记录；真实工具报错 `7` 次；`Same call repeated` 告警 `5` 次；模型静默等待 >60s `1` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `22` 次（成功 `19` / 失败 `3`）；房间内被迫串行排队 `2` 次，打开并行车道 `2` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `4` 个，其中**零并发重叠（纯串行）**房间 `3` 个；`one-at-a-time` 串行队列提示 `2` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×2` `[File <PATH>] file does not exist`
- `×2` `[Run coordinate_bots] unknown tool: "coordinate_bots" — check spelling`
- `×1` `[Run mcp_agents_attach_file] Attached 0 of 4 files (4 failed): - Failed <PATH>: files in hidden folders or in`
- `×1` `[File development/verification/adjoint-operator-basis-r1] target content not found in the file; the Target must exactly match existing fil`
- `×1` `[Run mcp_agents_coordinate_bots] No bot with id or name "<UUID>" — call list_bots and copy the exact id from the`

### 3.2 队友协作（`coordinate_bots`）失败根因聚类与最近现场

- `×2` unknown tool: "coordinate_bots" — check spelling
- `×1` No bot with id or name "<UUID>" — call list_bots and copy the exact id from the result. You can
  - `[12-02 00:57:25]` (`57a86698-f…`) `Run mcp_agents_coordinate_bots` -> No bot with id or name "27726e8e-4354-42bc-8af9-cf0c17052714" — call list_bots and copy the exact id from the result. You can reach: 甄技 (id db907d59-9154-44dd-b3ac-f3a168
  - `[12-02 01:00:51]` (`176fcea6-3…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[12-02 01:00:51]` (`176fcea6-3…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **Mindustry 模组与游戏改造开发/#New task** (`54fe8154-9…`): 发言成员 `工衍, 构律, 绘藏, 造趣` / `5` 段发言 / **并行(1次重叠)**
- **57a86698-f43** (`57a86698-f…`): 发言成员 `Koda, 合契, 拓维, 绘境` / `5` 段发言 / **串行(0重叠)**
- **176fcea6-326** (`176fcea6-3…`): 发言成员 `构律, 物谱, 绘藏, 造趣` / `5` 段发言 / **串行(0重叠)**
- **95b33d59-6e4** (`95b33d59-6…`): 发言成员 `Otto, 试筹` / `2` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×3`：`Same call repeated 5× — tool: File <PATH> — it may be stuck`
- 重复告警 `×1`：`Same call repeated 10× — tool: Run manage_subagents — it may be stuck`
- 重复告警 `×1`：`Same call repeated 20× — shell: python3 "<PATH> — it may be stuck`
- 模型慢等待 `[12-02 00:37:26]` (`54fe8154-9…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 73 s, but its request is still open. Its model provider 

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
