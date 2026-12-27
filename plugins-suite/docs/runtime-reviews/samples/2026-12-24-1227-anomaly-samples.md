# Agent 主动语义回查样本包（2026-12-24 12:27 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-088` / 真实用户消息：`0` 条 / 机械告警：`2` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `204` 次活动记录；真实工具报错 `0` 次；`Same call repeated` 告警 `3` 次；模型静默等待 >60s `3` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `0` 次（成功 `0` / 失败 `0`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `0` 个，其中**零并发重叠（纯串行）**房间 `0` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- 本窗口无真实工具报错记录。

### 3.4 重复循环告警与效率离群点

- 重复告警 `×1`：`Same call repeated 5× — edit: File crates/ai3d-art-material/src/excavator/calibration.rs —`
- 重复告警 `×1`：`Same call repeated 5× — shell: export HOST_HOME="$(eval echo ~$(id -un))" export RUSTUP_HO`
- 重复告警 `×1`：`Same call repeated 5× — edit: File crates/ai3d-art-material/src/excavator/mod.rs — it may `
- 模型慢等待 `[12-24 12:01:35]` (`65910525-4…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 71 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-24 12:18:20]` (`65910525-4…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 66 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-24 12:27:04]` (`65910525-4…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 67 s, but its request is still open. Its model provider 

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
