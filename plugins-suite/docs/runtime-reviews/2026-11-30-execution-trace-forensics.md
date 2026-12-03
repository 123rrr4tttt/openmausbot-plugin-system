# OpenMausBot 30 分钟执行轨迹实测与根因审查报告（2026-11-30）

- **核查时间**：2026-11-30 02:08–02:11（北京时间）
- **线上运行版本**：`v0.1.181-hotupdate-043`（`v0.1.181-hotupdate-044` 已就绪待空闲排空切换）
- **数据来源**：只读剖析 `~/.openmausbot/messages.db`（24h 共 `16,395` 条工具活动记录，`430` 条 `ok=false` 报错行）、`~/.openmausbot/runtime.db`（24h 共 `216` 条派工记录，其中房间任务 `83` 条）与隔离仓 `sandbox-src/server/` 源码。

---

## 一、实测结论总览（对照设计预期）

| 痛点维度 | 实测数据（近 24h / 近 30m） | 与设计预期的偏差 | 根因定位 |
| :--- | :--- | :--- | :--- |
| **1. 房间内仍然串行** | 24h 内 **6 个**多 Bot 活跃房间 **全部 0 并发重叠（100% 串行）**；房间排队等待最长 **`3,874.6 s`（64.6 分钟）**，多次出现 `1,585s / 2,131s / 2,880s` 堵塞 | `PATCH-038` 已在调度内核单测通过多成员并行，但**宿主层未打通**，实跑仍强制单通道串行 | **四层宿主硬串行锁**（见第二节） |
| **2. Agent 调用队友高失败率** | 24h 共 `123` 次队友协作调用，**失败 `23` 次（失败率 `18.7%`）**；最近 30 分钟内 `02:02:47–02:02:51` 连续 **4 次**全部被拒 | 团队本地共享项目文件应能直接协同引用，不应反被附件沙箱拒掉或被重复检测误判卡死 | **4 个直接缺陷**（见第三节） |
| **3. 重复循环告警大规模误报** | 24h 触发 **`249` 次** `Same call repeated 5×/10×` 红色报错条，占全部 `430` 条报错的 **57.9%**（含 `02:03:35` 正常分派多队友误报） | 本用于捕捉死循环，实则因参数截断把不同文件/不同队友误合并成同一次调用 | `loop-guard.ts` 仅哈希截断后 80 字符摘要 |
| **4. 效率与静默等待** | 近 30 分钟出现 **`9` 次**模型静默等待 `>60s`；工具列表超限导致部分协作/自动化工具静默消失（近 30m 命中 **3 次** `unknown tool`） | 重型桌面工具挂载后不应挤掉核心协作与自动化工具 | 桌面 59 个工具占满 Antigravity 工具预算上限 |

---

## 二、问题一深度拆解：为什么房间内依然是串行？

`PATCH-038` 在 [room-parallel-lanes.test.ts](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/room-parallel-lanes.test.ts#L217-L261) 中测通了调度器 `Runtime.canRunAlongside()` 的多成员并行能力，但单测里用了 mock 的 `canStart: () => true`。线上真实宿主 [server/index.ts](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/index.ts) 存在 **四层串联硬锁**，把并行能力彻底挡在门外：

1. **宿主 `busy` 判定一刀切否决同房间并发**（[server/index.ts#L3882-L3888](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/index.ts#L3882-L3888)）：
   ```ts
   if (n.groupId) return Boolean(store.bot(n.botId)?.busy || groupThreadIsWorking(n.groupId, n.threadId));
   ```
   只要房间线程里有**任意 1 个 Bot** 在运行，`groupThreadIsWorking` 即返回 `true`，调度器即使判定 `canRunAlongside = true`，也会被宿主 `canStart` 挡回队列。
2. **`runRoomNode` 与 `groupQueues` 单链串行 + `groupSpeakers` 单槽限制**（[server/index.ts#L3781-L3793](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/index.ts#L3781-L3793)、[server/index.ts#L10413](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/index.ts#L10413)）：
   - 每个房间节点都会 `.then()` 串接到同一个 `groupQueues.get(node.threadId)` Promise 链上；
   - `groupSpeakers` 是 `Map<threadId, Speaker>`（每房间线程只能挂 1 个发言人，后者直接覆盖或被拒）。
3. **房间内人类 `@A @B` 与 Bot 回复 `@A @B` 均为 `for ... await` 串行循环**：
   - 人类一次 `@` 多人（[server/index.ts#L10916-L10946](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/index.ts#L10916-L10946)）：`for (const responder of passes) { await runGroupMemberTurn(...); }`；
   - Bot 回复中 `@` 多名队友（[server/index.ts#L10506-L10532](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/index.ts#L10506-L10532)）：同样是串行 `for ... await`。
4. **并行旁路车道 `useLanes()` 触发条件存在两个死角**（[server/host/room-jobs.ts#L70-L73](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/host/room-jobs.ts#L70-L73)、[server/index.ts#L13664](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/index.ts#L13664)）：
   - **死角 A（单次只派 1 人时首单卡死房间主线程）**：当领队为不同队友写不同任务书而连续分 4 次调用队友协作时，第 1 次调用 `jobs === 1` 且此时尚无其他在跑任务，`useLanes()` 返回 `false` → **第 1 位队友被强行塞进房间串行主线程**（返回 `queued 1 of 1 in this room: room jobs run one at a time`），直接锁死房间主线程 `25–35 分钟`（实测 `11-29 02:35` 铸器卡 `2131s`、`11-29 19:47` Otto 卡导致统领等 `1585s`、`11-29 20:58` 构枢卡导致统领等 `1659s`），直到第 2、3、4 次调用才开出并行独立车道！
   - **死角 B（从房外向房间派多人群组任务）**：`lanes = inRoom > 0 && Boolean(addressedRoom?.here) && ...`，房外派单 `addressedRoom.here === false` 直接退回全员串行（实测 `11-29 18:29:43` 一次性派 5 位同僚全部返回 `queued 1..5 of 5 in this room: room jobs run one at a time`）。

---

## 三、问题二深度拆解：为什么 Agent 调用队友总出问题？

24 小时内 `123` 次队友协作调用失败 `23` 次（`18.7%`），全部有明确现场证据与源码归因：

1. **`files` 参数拒绝项目目录现有文件（`15 / 23` 次，占 65.2%）**：
   - **实况**：`02:02:47–02:02:51`（`tid=3550baf2`）连续 4 次调用铸器/筑核/Otto/验成全军覆没；24h 内另在 `18:04`、`18:24`、`20:29`、`20:56`、`22:21` 反复复现。
   - **报错原文**：`files: /Users/.../00-纯骨架与分层拆解方案.md: that file is outside your working folder and was not saved during this turn, so it can't be attached.`
   - **根因**：[server/index.ts#L13823](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/index.ts#L13823) 与 `saveTurnFile`（[server/index.ts#L11081-L11085](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/index.ts#L11081-L11085)）强行把所有 `files` 复制进 `attachments/`，且只放行 bot 私有工作区目录；偏偏 [server/index.ts#L13843](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/index.ts#L13843) 的提示还主动引导 Agent「传文件请放进 `files` 参数」，形成**提示诱导 + 校验拦杀**的死坑。同时 `files` 上限仅 5 个（`18:04:03` 传 12 个被拒）。
2. **多队友分头派工触发重复循环误报（`02:03:35` 及 24h 内 `249` 次噪声）**：
   - 根因在 [server/host/loop-guard.ts#L120-L126](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/host/loop-guard.ts#L120-L126) 与 [server/repeat-detector.ts#L14-L19](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-sandbox/sandbox-src/server/repeat-detector.ts#L14-L19)：权限事件仅按截断后的 `summary` 计重（例如 `other: Run mcp_agents_coordinate_bots` 或前 80 字符相同的深目录路径），导致给 5 个不同队友发不同任务书、或连续编辑同目录下 5 个不同文件，一律被判为 `Same call repeated 5× — it may be stuck`！
3. **工具名不对齐与重型桌面工具挤占工具预算（`4 / 23` 次 + 近 30m `3` 次工具消失）**：
   - `22:31:05`（`tid=cb4504e7`）连续 4 次因提示词写无前缀名导致 `unknown tool: "coordinate_bots"`；
   - 当挂载桌面操控的 59 个工具时，协作与自动化工具超出 Antigravity 工具列表容量被静默裁剪（`01:51–01:59` 连续 3 次 `unknown tool`）。
4. **同回合续派新阶段任务被误判为「重复致谢」拦截**：
   - `21:24:43`（`tid=e528c2b6`）在 Wave 1 完成后向同一队友派发全新的 Wave 2 构建任务，被拦截：`This agent already completed your assignment... Only use rework=true`。

---

## 四、30 分钟执行轨迹回放升级（已落地）

已升级 [runtime-history-replay.py](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-patches/scripts/runtime-history-replay.py) 与 [RUNTIME_REPLAY_REVIEW_SOP.md](file:///Users/wangyiliang/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-patches/docs/RUNTIME_REPLAY_REVIEW_SOP.md)，补齐此前漏读 `messages.db` `json` 列的盲区，现每个 30 分钟窗口直接实测并告警：
1. **真实工具报错聚类**（精确解析 `tool.ok === false`，分离真实错误与 `Same call repeated` 误报）；
2. **队友协作健康度**（总调用/失败率/`files` 被拒/工具缺失/房间被迫串行次数）；
3. **房间并发 vs. 设计预期实测**（逐房间统计多 Bot 重叠度、零重叠纯串行房间、`one-at-a-time` 队列命中及 `>30s` 房间长排队）；
4. **效率离群点**（模型静默等待 `>60s`、超长运行 `>10m` 与高等待任务）。

---

## 五、建议立项最小闭环修复（`PATCH-045` 候选清单）

| 优先级 | 修复项 | 最小改动点 | 预期收益 |
| :---: | :--- | :--- | :--- |
| **P0** | **打通房间内并行车道（消灭首单锁房与房外退化）** | 1. `room-jobs.ts` `useLanes()`：允许 `parallelRoomJobs` 下房内/房外协作派工直接开独立并行车道（不再等第 2 单才开，消灭首单锁主线程 30 分钟）；<br>2. 人类 `@A @B` / Bot `@A @B` 多人并发派发改走并行车道并在房间汇合回执，消除 `for ... await` 串行堵塞 | 房间多成员任务从 `100% 串行` 转为真并行，消除 25–64 分钟房间排队 |
| **P0** | **修复队友协作 `files` 共享本地项目文件被拒** | 本机同宿主协作（非云端/非跨机 VM）时，允许传递宿主可读的非敏感本地项目绝对路径（保持拒绝 `~/.openmausbot`、`~/.ssh`、凭证等敏感目录），不再强塞 `attachments/` 拒单；同步修正引导文案 | 消除 `65%` 的队友调用失败（24h 15 次拒单归零） |
| **P1** | **修复 `loop-guard` 截断哈希大面积误报** | `loop-guard.ts` + `repeat-detector.ts`：对 `permission` 与 `item.started` 统一纳入真实 `input`（如 `bot_ids`/`Path`/`Target` 哈希），不再仅用截断 80 字符标题判重 | 消除 `57.9%` 的假红错噪声（249 次误报归零），同时保留真死循环拦截 |
| **P1** | **保护核心协作/自动化工具不被桌面 59 工具挤出预算** | 工具注册与裁剪优先级中把 `agents` 核心工具置顶保底，桌面低频工具按需懒加载/分组 | 彻底消除 Antigravity 下协作与自动化工具静默 `unknown tool` |
