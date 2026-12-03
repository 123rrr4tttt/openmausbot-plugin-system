# Agent 主动语义回查样本包（2026-12-02 17:00 UTC+08:00 · 窗口 30 分钟）

- **线上版本**：`v0.1.181-hotupdate-053` / 真实用户消息：`31` 条 / 机械告警：`3` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- `×1` Session/new timed out. No tool calls were seen before it stopped.

- `[12-02 14:30]` **造趣** (`person`, `183.4s`): Session/new timed out. No tool calls were seen before it stopped.

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- `[12-02 15:07]` (`95b33d59-6e4…` · `correction`)
  - 前序 Bot 回复摘要：[digest] · tools: shell ×6 (from tool previews) · files: changed development/verification/adjoint-operator-basis-r1/upgrade-audit-r1/16-平坦无穷拓扑斯语言下的类型化维护算子与双工有机见
  - 用户后续反馈：感觉也不对呀这他当然这个英语的这个实现是内容标记的一个环节 你也可以让他去维护各个语法算子和参数库之类的

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `5997` 次活动记录；真实工具报错 `50` 次；`Same call repeated` 告警 `35` 次；模型静默等待 >60s `52` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `110` 次（成功 `104` / 失败 `6`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `2` 个，其中**零并发重叠（纯串行）**房间 `1` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×17` `[File <PATH>] file does not exist`
- `×7` `[Run mcp_agents_attach_file] files in hidden folders or in the app's own data can't be attached`
- `×5` `[File development/verification/intrinsic-nlp-duality-r1/] file does not exist`
- `×4` `[Run coordinate_bots] unknown tool: "coordinate_bots" — check spelling`
- `×2` `[error: session/new timed out]`
- `×2` `[File <PATH>] invalid arguments: - additional properties 'toolSummary' not allowed`
- `×2` `[File projects/fictional-physics/design/全系数值模型与平衡总表.md] target content not found in the file; the Target must exactly match existing fil`
- `×1` `[筑核：失败：Interrupted by an OpenMausBot restart after it al]`
- `×1` `[Run mcp_agents_coordinate_bots] files: <PATH>: 01_xdoc_expansion.im2 is not a supported attachment type. Support`
- `×1` `[Run mcp_agents_close_thread] no such thread — call list_threads for the ones you can see`
- `×1` `[File <PATH>] target content not found in the file; the Target must exactly match existing fil`
- `×1` `[Run mcp_agents_coordinate_bots] This agent already completed your assignment. Do not send acknowledgements or ap`

### 3.2 队友协作（`coordinate_bots`）失败根因聚类与最近现场

- `×4` unknown tool: "coordinate_bots" — check spelling
- `×1` files: <PATH>: 01_xdoc_expansion.im2 is not a supported attachment type. Supported: images (png
- `×1` This agent already completed your assignment. Do not send acknowledgements or approvals as new 
  - `[12-02 14:47:01]` (`95b33d59-6…`) `Run mcp_agents_coordinate_bots` -> files: /Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/信息系统/插件/信息处理核/development/verification/corpus-100-bench-v1/step2-im2-base/results/sample_ext_im2/01_xdoc_expansion.im2
  - `[12-02 15:04:46]` (`176fcea6-3…`) `Run mcp_agents_coordinate_bots` -> This agent already completed your assignment. Do not send acknowledgements or approvals as new work. Finish with your decision; results return automatically. Only use rew
  - `[12-02 15:56:40]` (`176fcea6-3…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[12-02 15:56:40]` (`176fcea6-3…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[12-02 15:56:40]` (`176fcea6-3…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling
  - `[12-02 15:56:40]` (`176fcea6-3…`) `Run coordinate_bots` -> unknown tool: "coordinate_bots" — check spelling

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **176fcea6-326** (`176fcea6-3…`): 发言成员 `兵演, 工衍, 构律, 游铸, 算衡, 绘藏, 试玩, 造趣` / `46` 段发言 / **并行(4次重叠)**
- **95b33d59-6e4** (`95b33d59-6…`): 发言成员 `Otto, 接榫, 构枢, 矩尺, 砺石, 筑核, 精简, 试筹, 验契` / `26` 段发言 / **串行(0重叠)**

### 3.4 重复循环告警与效率离群点

- 重复告警 `×12`：`Same call repeated 5× — tool: File <PATH> — it may be stuck`
- 重复告警 `×5`：`Same call repeated 5× — shell: python3 "<PATH> — it may be stuck`
- 重复告警 `×4`：`Same call repeated 5× — shell: python3 <PATH> — it may be stuck`
- 重复告警 `×4`：`Same call repeated 5× — edit: File projects/fictional-physics/design/全系数值模型与平衡总表.md — it m`
- 重复告警 `×2`：`Same call repeated 10× — shell: python3 <PATH> — it may be stuck`
- 模型慢等待 `[12-02 15:13:35]` (`54266791-1…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 74 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 15:15:50]` (`29d6e3dc-e…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 69 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 15:23:28]` (`3752a146-6…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 62 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 15:23:44]` (`27394304-6…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 73 s, but its request is still open. Its model provider 
- 模型慢等待 `[12-02 15:25:56]` (`ff4f2395-8…`): notice: Google Gemini (Antigravity) is waiting on its model: no reply for 68 s, but its request is still open. Its model provider 
- 超长运行任务 `[12-02 16:14]` **验契** (`standing_thread`): 运行 `1522.2s` (`completed`)
- 超长运行任务 `[12-02 16:13]` **矩尺** (`standing_thread`): 运行 `841.8s` (`completed`)
- 超长运行任务 `[12-02 16:11]` **绘藏** (`work_thread`): 运行 `944.9s` (`completed`)
- 超长运行任务 `[12-02 16:11]` **绘藏** (`work_thread`): 运行 `1435.7s` (`completed`)
- 超长运行任务 `[12-02 16:08]` **游铸** (`standing_thread`): 运行 `786.6s` (`completed`)

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
