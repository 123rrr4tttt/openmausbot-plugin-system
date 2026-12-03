# Agent 主动语义回查样本包（2026-11-30 08:58 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-045` / 真实用户消息：`0` 条 / 机械告警：`4` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `251` 次活动记录；真实工具报错 `1` 次；`Same call repeated` 告警 `4` 次；模型静默等待 >60s `0` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `0` 次（成功 `0` / 失败 `0`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `1` 个，其中**零并发重叠（纯串行）**房间 `1` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×1` `["site:arxiv.org \"exodromy\" OR \"stratified\" \"infini] no summary returned from GenerateContent`

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **信息系统与信息处理核主线开发/#你以后写报告专门给出一份外部视角报告，就是这个系** (`938d1907-6…`): 发言成员 `筑核, 统领` / `2` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×1`：`Same call repeated 20× — edit: File 信息系统/插件/信息处理核/src/wave2_eval_gates.rs — it may be stuc`
- 重复告警 `×1`：`Same call repeated 5× — shell: cd <PATH> && INFORMATION_DSL… — it may be stuck`
- 重复告警 `×1`：`Same call repeated 5× — tool: cd <PATH> && INFORMATION_DSL — it may be stuck`
- 重复告警 `×1`：`Same call repeated 5× — tool: Run manage_task — it may be stuck`

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
