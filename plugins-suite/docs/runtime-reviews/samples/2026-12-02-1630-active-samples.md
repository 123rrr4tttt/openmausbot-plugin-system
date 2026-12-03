# Agent 主动语义回查样本包（2026-12-02 16:30 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-053` / 真实用户消息：`6` 条 / 机械告警：`4` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `1539` 次活动记录；真实工具报错 `8` 次；`Same call repeated` 告警 `4` 次；模型静默等待 >60s `19` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `32` 次（成功 `32` / 失败 `0`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `2` 个，其中**零并发重叠（纯串行）**房间 `1` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×5` `[File <PATH>] file does not exist`
- `×2` `[Run mcp_agents_attach_file] files in hidden folders or in the app's own data can't be attached`
- `×1` `[File projects/fictional-physics/design/全系数值模型与平衡总表.md] target content not found in the file; the Target must exactly match existing fil`

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **176fcea6-326** (`176fcea6-3…`): 发言成员 `工衍, 游铸, 算衡, 绘藏, 试玩, 造趣` / `14` 段发言 / **并行(2次重叠)**
- **95b33d59-6e4** (`95b33d59-6…`): 发言成员 `Otto, 矩尺, 筑核, 试筹` / `7` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×2`：`Same call repeated 5× — edit: File projects/fictional-physics/design/全系数值模型与平衡总表.md — it m`
- 重复告警 `×1`：`Same call repeated 5× — shell: python3 "<PATH> — it may be stuck`
- 重复告警 `×1`：`Same call repeated 5× — shell: python3 <PATH> — it may be stuck`
- 模型慢等待 `[12-02 16:17:21]` (`6b78a32e-9…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 69 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 16:19:25]` (`c8d9cd81-7…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 70 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 16:19:38]` (`7dd97d7f-3…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 74 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 16:20:05]` (`4dc37cb5-b…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 72 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 16:21:08]` (`7dd97d7f-3…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 62 s, but its request is still open. Its model provider 
- 超长运行任务 `[12-02 16:14]` **验契** (`standing_thread`): 运行 `1012.8s` (`running`)
- 超长运行任务 `[12-02 16:13]` **矩尺** (`standing_thread`): 运行 `841.8s` (`completed`)
- 超长运行任务 `[12-02 16:11]` **绘藏** (`work_thread`): 运行 `944.9s` (`completed`)
- 超长运行任务 `[12-02 16:11]` **绘藏** (`work_thread`): 运行 `1160.7s` (`running`)
- 超长运行任务 `[12-02 16:08]` **游铸** (`standing_thread`): 运行 `786.6s` (`completed`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
