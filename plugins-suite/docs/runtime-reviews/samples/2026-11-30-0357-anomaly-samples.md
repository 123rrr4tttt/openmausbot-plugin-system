# Agent 主动语义回查样本包（2026-11-30 03:57 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-045` / 真实用户消息：`5` 条 / 机械告警：`4` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `338` 次活动记录；真实工具报错 `3` 次；`Same call repeated` 告警 `2` 次；模型静默等待 >60s `11` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `2` 次（成功 `2` / 失败 `0`）；房间内被迫串行排队 `0` 次，打开并行车道 `1` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `1` 个，其中**零并发重叠（纯串行）**房间 `1` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×3` `[File 信息系统/插件/信息处理核/development/体系化理论结构复原方案/05-常驻转换全篇细扫与] target content not found in the file; the Target must exactly match existing fil`

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **信息系统与信息处理核主线开发/#你以后写报告专门给出一份外部视角报告，就是这个系** (`938d1907-6…`): 发言成员 `构枢, 统领, 铸器, 验成` / `6` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×1`：`Same call repeated 5× — shell: node --experimental-strip-types <PATH> — it may be stuck`
- 重复告警 `×1`：`Same call repeated 5× — edit: File 信息系统/插件/信息处理核/development/体系化理论结构复原方案/05-常驻转换全篇细扫与对账演化设`
- 模型慢等待 `[11-30 03:47:10]` (`f4514032-e…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 60 s, but its request is still open. Its model provider 
- 模型慢等待 `[11-30 03:48:10]` (`2558516a-b…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 75 s, but its request is still open. Its model provider 
- 模型慢等待 `[11-30 03:50:10]` (`f4514032-e…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 4 min, but its request is still open. Its model provider
- 模型慢等待 `[11-30 03:50:55]` (`2558516a-b…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 74 s, but its request is still open. Its model provider 
- 模型慢等待 `[11-30 03:52:25]` (`f4514032-e…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 63 s, but its request is still open. Its model provider 
- 超长运行任务 `[11-30 03:41]` **拓维** (`standing_thread`): 运行 `747.0s` (`completed`)
- 超长运行任务 `[11-30 03:40]` **筑核** (`work_thread`): 运行 `1052.1s` (`running`)
- 超长运行任务 `[11-30 03:40]` **构枢** (`work_thread`): 运行 `1007.4s` (`completed`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
