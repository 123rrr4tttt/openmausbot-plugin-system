# Agent 主动语义回查样本包（2026-12-27 13:41 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-088` / 真实用户消息：`6` 条 / 机械告警：`6` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `708` 次活动记录；真实工具报错 `16` 次；`Same call repeated` 告警 `3` 次；模型静默等待 >60s `0` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `18` 次（成功 `12` / 失败 `6`）；房间内被迫串行排队 `0` 次，打开并行车道 `6` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `2` 个，其中**零并发重叠（纯串行）**房间 `2` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `1` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×9` `[File <PATH>] file does not exist`
- `×6` `[Run coordinate_bots] unknown tool: "coordinate_bots" — check spelling`
- `×1` `[error: Antigravity needs a Google account — choose Sign]`

### 3.2 队友协作（`coordinate_bots`）失败根因聚类与最近现场

- `×6` unknown tool: "coordinate_bots" — check spelling
  - `[12-27 13:22:51]` (`648e2fc9-7…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[12-27 13:31:22]` (`7ae9c953-f…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[12-27 13:31:22]` (`7ae9c953-f…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[12-27 13:31:22]` (`7ae9c953-f…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[12-27 13:31:22]` (`7ae9c953-f…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[12-27 13:31:22]` (`7ae9c953-f…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **OpenMausBot 核心演进与函子插件/#帮我看一下openmaus官方更新的内容如何，值** (`7ae9c953-f…`): 发言成员 `Koda, Nimbus, 合契, 枢接, 绘境` / `6` 段发言 / **串行(0重叠)**
- **Mindustry 模组与游戏改造开发/#模组全局问题，单位和建筑的数值相差太大，我加了模** (`648e2fc9-7…`): 发言成员 `游铸, 造趣` / `3` 段发言 / **串行(0重叠)**
- 长排队：`[12-27 13:19]` **Mindustry 模组与游戏改造开发/#模组全局问题，单位和建筑的数值相差太大，我加了模** · `造趣` 等待 `901.2s` 后执行 `182.7s` (`completed`)

### 3.4 重复循环告警与效率离群点

- 重复告警 `×1`：`Same call repeated 5× — shell: MCP Tool coordinate_bots — it may be stuck`
- 重复告警 `×1`：`Same call repeated 5× — shell: SCRATCH="<PATH> — it may be stuck`
- 重复告警 `×1`：`Same call repeated 10× — shell: SCRATCH="<PATH> — it may be stuck`
- 超长运行任务 `[12-27 13:31]` **拓维** (`work_thread`): 运行 `666.1s` (`running`)
- 超长运行任务 `[12-27 13:23]` **游铸** (`work_thread`): 运行 `676.8s` (`completed`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
