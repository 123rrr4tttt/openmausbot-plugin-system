# Agent 主动语义回查样本包（2026-12-01 04:01 UTC+08:00 · 窗口 自补丁生效起截断（原请求 30 分钟 -> 生效后 15 分钟））

- **线上版本**：`v0.1.181-hotupdate-048` / 真实用户消息：`12` 条 / 机械告警：`1` 项

## 一、跨 Bot 派工失败聚类与明细（runtime.db）

- 本窗口无失败派工。

## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）

- 本窗口无明显用户纠错或连续追问轨迹。

## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常

- **工具调用概览**：共 `148` 次活动记录；真实工具报错 `7` 次；`Same call repeated` 告警 `0` 次；模型静默等待 >60s `0` 次
- **队友协作（`coordinate_bots`）健康度**：总调用 `5` 次（成功 `5` / 失败 `0`）；房间内被迫串行排队 `0` 次，打开并行车道 `0` 次
- **房间实际并发实测**：窗口内多 Bot 活跃房间 `1` 个，其中**零并发重叠（纯串行）**房间 `0` 个；`one-at-a-time` 串行队列提示 `0` 次；房间排队等待 >30s 记录 `0` 条

### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）

- `×2` `[attach_file] { "content": [ { "type": "text", "text": "Attached 0 of 2 files (2 failed):\n- F`
- `×1` `[/bin/zsh -lc "sips -g pixelWidth -g pixelHeight upstrea] { "output": "<PATH> pixelWidth: 32\n pixelHeight: 32\n/usr/bin/swift\nls: projec`
- `×1` `[/bin/zsh -lc 'bash -n projects/slagworks/slagworks.sh &] { "output": "<PATH>:51: error: cannot find symbol\n var wall = y > ridge || (x <`
- `×1` `[/bin/zsh -lc 'bash projects/slagworks/slagworks.sh buil] { "output": "Built <PATH> start: core frit=0, metaglass=0; builder cannot start`
- `×1` `[游铸：已取消：Stopped with the request it was for]`
- `×1` `[/bin/zsh -lc 'N="$HOME/Games/Mindustry-latest-isolated/] { "output": "Compiled from \"Recipe.java\"\npublic class newhorizon.expand.type.`

### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）

- **Mindustry 模组与游戏改造开发/#我的意思是这个就是比如说我们要设计这个单位啊 矿** (`a82677b5-b…`): 发言成员 `游铸, 绘藏, 造趣` / `6` 段发言 / **并行(1次重叠)**

## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）

- 本窗口无记忆文件变更。
