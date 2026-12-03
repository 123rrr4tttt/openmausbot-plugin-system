# Agent 主动语义回查样本包（2026-11-30 05:57 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-045` / 真实用户消息：`2` 条 / 机械告警：`5` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `725` 次活动记录；真实工具报错 `13` 次；`Same call repeated` 告警 `0` 次；模型静默等待 >60s `8` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `15` 次（成功 `9` / 失败 `6`）；房间内被迫串行排队 `0` 次，打开并行车道 `3` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `1` 个，其中**零并发重叠（纯串行）**房间 `1` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×4` `[File <PATH>] file does not exist`
- `×2` `[Run mcp_agents_coordinate_bots] invalid arguments: - at '/files': maxItems: got 7, want 5`
- `×1` `[REPO="<PATH>] { "output": "" }`
- `×1` `[Run mcp_agents_coordinate_bots] invalid arguments: - at '/files': maxItems: got 9, want 5`
- `×1` `[Run mcp_agents_coordinate_bots] files: <PATH>: LayerA.lean is not a supported attachment type. Supported: images`
- `×1` `[Run mcp_agents_coordinate_bots] files: <PATH>: optimization_spec.py is not a supported attachment type. Supporte`
- `×1` `[Run mcp_agents_coordinate_bots] files: <PATH>: lib.rs is not a supported attachment type. Supported: images (png`
- `×1` `[Run mcp_agents_attach_file] Attached 1 of 2 files (1 failed): - Attached wave2-gate-manifest.json (14648 byt`
- `×1` `[Run manage_task] cannot kill task "<UUID>/task-562": task is not running (status: DONE)`

### 3.2 队友协作（`coordinate_bots`）失败根因聚类与最近现场

- `×2` invalid arguments: - at '/files': maxItems: got 7, want 5
- `×1` invalid arguments: - at '/files': maxItems: got 9, want 5
- `×1` files: <PATH>: LayerA.lean is not a supported attachment type. Supported: images (png, jpg, gif
- `×1` files: <PATH>: optimization_spec.py is not a supported attachment type. Supported: images (png,
- `×1` files: <PATH>: lib.rs is not a supported attachment type. Supported: images (png, jpg, gif, web
  - `[11-30 05:43:06]` (`938d1907-6…`) `Run mcp_agents_coordinate_bots` -> invalid arguments: - at '/files': maxItems: got 7, want 5
  - `[11-30 05:43:06]` (`938d1907-6…`) `Run mcp_agents_coordinate_bots` -> invalid arguments: - at '/files': maxItems: got 7, want 5
  - `[11-30 05:43:06]` (`938d1907-6…`) `Run mcp_agents_coordinate_bots` -> invalid arguments: - at '/files': maxItems: got 9, want 5
  - `[11-30 05:44:23]` (`938d1907-6…`) `Run mcp_agents_coordinate_bots` -> files: /Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench/formal-library/lean-ab-gate/LayerA.lean: LayerA.lean is not a supported attachment type
  - `[11-30 05:44:25]` (`938d1907-6…`) `Run mcp_agents_coordinate_bots` -> files: /Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/scripts/experiments/optimization_spec.py: optimization_spec.py is not a supported attachment type. Suppo
  - `[11-30 05:44:27]` (`938d1907-6…`) `Run mcp_agents_coordinate_bots` -> files: /Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/concept-architecture-workbench/rust/src/lib.rs: lib.rs is not a supported attachment type. Supported: images (png, jpg

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **信息系统与信息处理核主线开发/#你以后写报告专门给出一份外部视角报告，就是这个系** (`938d1907-6…`): 发言成员 `Otto, 巧匠, 接榫, 统领, 铸器, 验契, 验成` / `9` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 模型慢等待 `[11-30 05:50:27]` (`9de83437-f…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 68 s, but its request is still open. Its model provider 
- 模型慢等待 `[11-30 05:52:12]` (`9de83437-f…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 71 s, but its request is still open. Its model provider 
- 模型慢等待 `[11-30 05:52:57]` (`5a01e3c1-4…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 74 s, but its request is still open. Its model provider 
- 模型慢等待 `[11-30 05:53:46]` (`1b3aecdc-1…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 70 s, but its request is still open. Its model provider 
- 模型慢等待 `[11-30 05:56:46]` (`1b3aecdc-1…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 4 min, but its request is still open. Its model provider
- 超长运行任务 `[11-30 05:45]` **精简** (`work_thread`): 运行 `739.6s` (`running`)
- 超长运行任务 `[11-30 05:45]` **矩尺** (`work_thread`): 运行 `740.9s` (`running`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
