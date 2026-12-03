# OpenMausBot 双节奏自适应运行历史回放与补丁稳定期审查规范（SOP）

- **维护责任人**：拓维（OpenMausBot 核心演进与拓展架构负责人）
- **协同复核**：按需呼叫「精简」（冗余/性能深度扫描）或「合契」（契约/补丁收验门禁）
- **后台守护进程**：macOS LaunchAgent `com.openmausbot.runtime-replay-watcher`（每 **30 分钟**零模型开销自动轮询一次）
- **确定性采集与状态机脚本**：`openmausbot-patches/scripts/runtime-history-replay.py`（严格只读用户数据与数据库，零凭据输出）
- **补丁设计意图契约注册表**：`openmausbot-patches/patch-intents.json`（每个热更版本声明自身增量补丁的设计意图与验收检查项）
- **状态与日志**：`~/.openmausbot/local-updates/patch-stability-state.json` · `~/.openmausbot/local-updates/runtime-replay-watcher.log`
- **报告归档目录**：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/docs/runtime-reviews/`

---

## 零、审查基准铁律（生效节点起点 × 设计意图第一参照）

1. **严格从补丁生效节点起算**：每一次回放与 30 分钟稳定期审查默认将起点硬截断至当前运行版本的生效启动时刻（`reload-status.json.bootedAt`，兜底 `active.json.appliedAt`），**绝不把生效前的旧版报错或排队混入新补丁账单**（如需跨版本对比，必须显式传 `--allow-pre-effective`）。
2. **以本补丁设计意图为第一参照**：自动读取 `patch-intents.json` 中该版本声明的增量设计意图，逐项给出 `PASS / FAIL / UNEXERCISED` 与生效后实测证据；**仅本补丁设计意图未达成或生效后 P0 异常会阻断稳定期毕业**。
3. **清晰剥离「未设计覆盖项」**：补丁未曾设计覆盖的运行问题（以及更早历史补丁尚未落地的意图）独立归入「既有补丁意图对照」与「未设计覆盖项（新补丁候选）」两栏，照实暴露供 Agent 与发起人立项，但绝不误归咎为当前补丁的退化。

---

## 一、双节奏自适应调度状态机

| 运行阶段 | 触发条件 | 轮询节奏 | 退出 / 切换条件 |
| :--- | :--- | :---: | :--- |
| **1. 新补丁稳定期观察（`stabilizing`）** | 检测到 `active.json` 的 `releaseId` 或 `serverEntrySha256` 变更（单次新补丁上线） | **每 30 分钟**（增量回放最近 30 分钟） | 连续 **6 个** 30 分钟窗口零 P0/P1 告警（共 **3 小时**）→ 自动写验收报告并毕业为 `stable` |
| **2. 密集补丁加严观察（`stabilizing · denseBurst`）** | 24 小时内连续激活 **≥ 2 个**不同版本补丁 | **每 30 分钟**（增量回放最近 30 分钟） | 连续 **8 个** 30 分钟窗口零 P0/P1 告警（共 **4 小时**）→ 自动毕业为 `stable` |
| **3. 异常重置与即时告警** | 任一 30 分钟窗口检出 P0/P1 回归（异常重启中断、派工连续失败、工具丢失信号、`updater.log` 新增报错、记忆卫生回退、空闲引擎 > 8 或总 RSS > 5.5 GB） | **保持每 30 分钟**，清零连续达标计数 | 立即生成 `YYYY-MM-DD-HHMM-anomaly-<releaseId>.md` 并推送去重桌面通知，直至修复并重新连续达标 |
| **4. 常态稳定期（`stable`）** | 已毕业且无新补丁上线 | 30 分钟快速空转（`< 20 ms`）；仅在 **每周一、周四 21:00（北京时间）** 跑一次 4 日全量回放 | 任何新补丁上线即秒级自动切回「每 30 分钟稳定期观察」 |

---

## 二、常用运维命令

```bash
# 查看当前守护状态与稳定期计数
python3 /Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-patches/scripts/runtime-history-replay.py status

# 手动触发一次 30 分钟观察窗口核验
python3 /Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-patches/scripts/runtime-history-replay.py tick --verbose

# 手动跑一次全量 4 天运行历史深度回放并落盘
python3 /Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-patches/scripts/runtime-history-replay.py --days 4 --write-report auto

# 手动跑一次全量 11 专题补丁设计意图与退出门槛审查（TOPIC-01..TOPIC-11）
python3 /Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-patches/scripts/runtime-history-replay.py audit-all --write-report auto

# 暂停 / 卸载 30 分钟后台守护
python3 /Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-patches/scripts/runtime-history-replay.py uninstall-agent
```

---

## 三、机械哨兵 × Agent 主动语义回查双层联动

机械监控只负责**零成本守红线 + 抽提真实样本包 + 精准按需唤醒**，真正的隐性退化识别与补丁判断由 **Agent（拓维）主动回查**完成：

1. **30 分钟执行轨迹实测与真实语义样本自动打包（`--export-samples`，严格脱敏）**：
   - **真实工具调用报错聚类**（直读 `messages.db` 的 `json` 负载，分离真实报错与 `Same call repeated` 重复告警误报，并捕获未知工具/工具预算丢失）；
   - **队友协作（`coordinate_bots`）健康度剖析**（总调用、失败率、`files` 路径被拒、`rework` 拦截、未知工具名及房间内被迫串行计数）；
   - **房间并发 vs. 设计预期实测**（逐房间统计多 Bot 实际重叠度、零重叠纯串行房间数、`room jobs run one at a time` 提示与 >30s 长排队记录）；
   - **效率离群点与慢等待**（模型静默等待 >60s、单次任务运行 >10min、长排队任务）；
   - 跨 Bot 派工失败聚类、用户纠错/连续追问微轨迹，以及窗口内新增/改动记忆文件审查。
2. **三种自动唤醒 Agent 主动回查的时机（安静空窗不浪费模型）**：
   - **新补丁/密集补丁 30 分钟活跃窗口**：只要这 30 分钟内有真实用户交互或异常信号，立刻生成样本包并唤醒「拓维」亲自读轨迹查隐性副作用；若 0 交互且 0 异常则机械过关不烧模型；
   - **稳定期毕业终审**：连续清洁达标前，自动汇总整个 3–4 小时观察期样本并唤醒「拓维」做语义终审签字；
   - **常态稳态双周深度复盘（周一/周四 21:00）**：自动打包近 4 天样本唤醒「拓维」挖掘跨线程痛点、新补丁候选与可退役旧补丁。
3. **接通自动唤醒的官方方式（任选其一）**：
   - **方式 A（推荐，事件驱动全自动零空转）**：在 OpenMausBot「拓维」设置的 `Advanced → Access → Bot API` 开启 Bot API，将密钥存入 `~/.openmausbot/local-updates/replay-bot-api.key`（`chmod 600`），并在 `~/.openmausbot/local-updates/replay-agent-wakeup.json` 写入：
     ```json
     {
       "enabled": true,
       "mode": "bot_api",
       "url": "http://127.0.0.1:8800/hooks/api/bots/536d3607-1320-48ee-8b94-92bd0b69a61b/messages",
       "bearerKeyFile": "~/.openmausbot/local-updates/replay-bot-api.key"
     }
     ```
     （或在终端执行一次 `openmausbot login` 后将 `mode` 设为 `"cli"`、`bot` 设为 `"拓维"`）。
   - **方式 B（原生 OpenMausBot Automations）**：在 OpenMausBot 的 Automations 中建一条「周一/周四 21:00」常态审查自动化，指令运行 `runtime-history-replay.py --days 4 --write-report auto --export-samples` 并由拓维亲自读样本包写结论。

## 四、Agent 主动语义回查的三栏判别原则

当异常告警单、活跃观察窗口或周一/周四全量回放样本生成后，由拓维对照 `PATCHSET_LEDGER.md` 与 `manifest.json` 补全报告第四节结论（按需请「精简」做定向只读复核）：
1. **已有本地补丁带来的副作用、退化或漏洞（最高优先级）**：结合 `appliedAt` 前后日志与真实对话语义轨迹确认归因，P0 级立即立项修或回滚。
2. **跨线程重复出现的真实痛点（新补丁候选）**：仅对跨 ≥ 2 线程复现或触及核心工具/数据安全的痛点立项，过滤一次性偶发噪音。
3. **上游已内置或长期无收益的旧补丁（精简/退役）**：随官方新版逐专题评估退役，保持 11 专题正交集合精简可控。


---

## 五、全补丁集审核序列与退出门槛（TOPIC-01～TOPIC-11）

支持通过 `audit-all` 一次性对全部 11 份正交专题补丁（各自从自身生效版本启动时刻起算）执行设计意图验收，并由四道硬门槛自动管理「退出高频审核序列」：

| 队列状态 | 含义 | 退出 / 流转门槛 |
| :--- | :--- | :--- |
| **`needs_fix`** | 设计意图实测未达成（如 `TOPIC-05` 房间串行/工具预算） | 驻留待修，直至新修复补丁生效并重新达标 |
| **`pending_activation`** | 已构建的新热更包触及该专题，尚未排空激活 | 待新热更包生效后自动切入 `active_watch` 并重新起算浸泡 |
| **`active_watch`** | 已生效且当前零 `FAIL`，正在积累浸泡与真实使用覆盖 | 同时满足 **① 0 `FAIL`**、**② 普通专题 ≥24h / 核心基建专题 ≥72h 稳定运行**、**③ 生效后 ≥3 条真实用户交互**、**④ 无待激活改动且 SHA 一致** → 自动毕业进入 `graduated` |
| **`graduated`** | 已达全部门槛，**退出高频审核序列** | 仅保留零成本静默护栏；一旦发生 **专题 SHA 变更 / 上游基准升级 / 命中归属域 P0/P1 退化**，自动重新入队 |
