# Agent 主动语义回查样本包（2026-12-04 15:36 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-058` / 真实用户消息：`4` 条 / 机械告警：`8` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `336` 次活动记录；真实工具报错 `12` 次；`Same call repeated` 告警 `1` 次；模型静默等待 >60s `4` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `6` 次（成功 `6` / 失败 `0`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `1` 个，其中**零并发重叠（纯串行）**房间 `1` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×2` `[tmpdir=$(mktemp -d) && printf 'Reply with exact JSON {"] { "output": "Command was terminated by signal or canceled.\n\nCommand output:\n{`
- `×2` `[Run mcp_computer_verify_state] verify_state: invalid arguments: unknown field `kind`, expected `window` or `ele`
- `×2` `[Run mcp_computer_verify_state] verify_state: invalid arguments: unknown field `title_contains`, expected `exist`
- `×1` `[Run mcp_browser_agent_browser_open] Navigation failed: net::ERR_SOCKS_CONNECTION_FAILED The page tried to reach "127`
- `×1` `[Run mcp_computer_zoom] No screenshot of window 680 in this session: it has not been read yet. Call get_`
- `×1` `[File <PATH>] file does not exist`
- `×1` `[Run mcp_computer_page] Page text extraction failed: This window's page content is not readable: its acc`
- `×1` `[Run mcp_computer_run_script] run_script: ERROR (exception) at line 1: TypeError: not a function after 1 ms an`
- `×1` `[Run mcp_computer_run_script] run_script: ERROR (exception) at line 2, call 1 (click): click failed: element_t`

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **95b33d59-6e4** (`95b33d59-6…`): 发言成员 `Otto, 试筹` / `2` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×1`：`Same call repeated 5× — edit: File src/hundred_doc_online.rs — it may be stuck`
- 模型慢等待 `[12-04 15:09:29]` (`c544b61d-4…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 73 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-04 15:19:51]` (`95b33d59-6…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 68 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-04 15:22:06]` (`95b33d59-6…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 70 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-04 15:28:08]` (`663e80ec-4…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 69 s, but its request is still open. Its model provider 
- 超长运行任务 `[12-04 15:22]` **验契** (`standing_thread`): 运行 `855.1s` (`running`)
- 超长运行任务 `[12-04 15:22]` **筑核** (`standing_thread`): 运行 `856.1s` (`running`)
- 超长运行任务 `[12-04 15:12]` **拓维** (`standing_thread`): 运行 `723.2s` (`completed`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
