# Agent 主动语义回查样本包（2026-12-24 14:32 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-088` / 真实用户消息：`1` 条 / 机械告警：`4` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `237` 次活动记录；真实工具报错 `3` 次；`Same call repeated` 告警 `0` 次；模型静默等待 >60s `1` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `8` 次（成功 `7` / 失败 `1`）；房间内被迫串行排队 `0` 次，打开并行车道 `2` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `1` 个，其中**零并发重叠（纯串行）**房间 `1` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×2` `[File <PATH>] file does not exist`
- `×1` `[MCP Tool coordinate_bots] files: <PATH>: csc_world_viewer.html is not a supported attachment type. Support`

### 3.2 队友协作（`coordinate_bots`）失败根因聚类与最近现场

- `×1` files: <PATH>: csc_world_viewer.html is not a supported attachment type. Supported: images (png
  - `[12-24 14:05:05]` (`65910525-4…`) `MCP Tool coordinate_bots` -> files: /Users/Shared/mesh/projects/ai-3d-asset-platform/shells/art_material/csc/csc_world_viewer.html: csc_world_viewer.html is not a supported attachment type. Supported

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **AI 驱动 3D 资产生成与管理平台/#现在我还听说了英伟达的 pixel as** (`65910525-4…`): 发言成员 `快码, 统领, 验契, 验成` / `6` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 模型慢等待 `[12-24 14:18:19]` (`65910525-4…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 72 s, but its request is still open. Its model provider 

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
