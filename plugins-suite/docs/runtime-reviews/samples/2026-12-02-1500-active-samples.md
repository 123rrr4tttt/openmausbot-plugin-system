# Agent 主动语义回查样本包（2026-12-02 15:00 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-053` / 真实用户消息：`7` 条 / 机械告警：`6` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- `×1` Session/new timed out. No tool calls were seen before it stopped.

- `[12-02 14:30]` **造趣** (`person`, `183.4s`): Session/new timed out. No tool calls were seen before it stopped.

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `1774` 次活动记录；真实工具报错 `15` 次；`Same call repeated` 告警 `8` 次；模型静默等待 >60s `9` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `20` 次（成功 `19` / 失败 `1`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `2` 个，其中**零并发重叠（纯串行）**房间 `2` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×10` `[File <PATH>] file does not exist`
- `×2` `[error: session/new timed out]`
- `×2` `[File <PATH>] invalid arguments: - additional properties 'toolSummary' not allowed`
- `×1` `[Run mcp_agents_coordinate_bots] files: <PATH>: 01_xdoc_expansion.im2 is not a supported attachment type. Support`

### 3.2 队友协作（`coordinate_bots`）失败根因聚类与最近现场

- `×1` files: <PATH>: 01_xdoc_expansion.im2 is not a supported attachment type. Supported: images (png
  - `[12-02 14:47:01]` (`95b33d59-6…`) `Run mcp_agents_coordinate_bots` -> files: /Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/development/verification/corpus-100-bench-v1/step2-im2-base/results/sample_ext_im2/01_xdoc_expansion.im2

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **176fcea6-326** (`176fcea6-3…`): 发言成员 `试玩, 造趣` / `4` 段发言 / **串行(0重叠)**
- **95b33d59-6e4** (`95b33d59-6…`): 发言成员 `Otto, 接榫, 试筹` / `4` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×7`：`Same call repeated 5× — tool: File <PATH> — it may be stuck`
- 重复告警 `×1`：`Same call repeated 5× — shell: cd <PATH> — it may be stuck`
- 模型慢等待 `[12-02 14:54:36]` (`54266791-1…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 68 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 14:55:19]` (`bc61aaa6-f…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 65 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 14:55:51]` (`54120021-9…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 67 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 14:57:51]` (`54266791-1…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 74 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 14:59:51]` (`54266791-1…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 64 s, but its request is still open. Its model provider 
- 超长运行任务 `[12-02 14:46]` **绘藏** (`work_thread`): 运行 `820.4s` (`running`)
- 超长运行任务 `[12-02 14:46]` **绘藏** (`work_thread`): 运行 `821.9s` (`running`)
- 超长运行任务 `[12-02 14:46]` **绘藏** (`work_thread`): 运行 `823.2s` (`running`)
- 超长运行任务 `[12-02 14:41]` **绘藏** (`work_thread`): 运行 `1113.4s` (`running`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
