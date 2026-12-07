# Agent 主动语义回查样本包（2026-12-04 22:10 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-058` / 真实用户消息：`8` 条 / 机械告警：`7` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `278` 次活动记录；真实工具报错 `3` 次；`Same call repeated` 告警 `1` 次；模型静默等待 >60s `3` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `6` 次（成功 `6` / 失败 `0`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `1` 个，其中**零并发重叠（纯串行）**房间 `1` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×1` `[File development/relative-update/形式/14c-内蕴标记双向伴随、保守单调扩张] invalid line range: StartLine 780 is greater than EndLine 220`
- `×1` `[游铸：已取消：Stopped by user]`
- `×1` `[游铸：已取消：Stopped with the request it was for]`

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **176fcea6-326** (`176fcea6-3…`): 发言成员 `游铸, 造趣` / `4` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×1`：`Same call repeated 5× — shell: /opt/homebrew/bin/python3 - <<'PY' import json, pathlib, co`
- 模型慢等待 `[12-04 22:00:55]` (`b4ac4adf-4…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 61 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-04 22:02:47]` (`95b33d59-6…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 64 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-04 22:07:30]` (`b4ac4adf-4…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 63 s, but its request is still open. Its model provider 
- 超长运行任务 `[12-04 21:52]` **Otto** (`standing_thread`): 运行 `1133.7s` (`running`)
- 超长运行任务 `[12-04 21:48]` **造趣** (`standing_thread`): 运行 `996.0s` (`cancelled`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
