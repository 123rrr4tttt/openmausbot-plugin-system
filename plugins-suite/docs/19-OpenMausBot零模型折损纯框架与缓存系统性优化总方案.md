# 19 · OpenMausBot 系统性性能优化总方案（v3：框架协议、前缀缓存、中英文渲染、工具批处理与语境化技能/内容精炼协同版）

- **修订时间**：2026-11-29 20:19（Asia/Shanghai，UTC+08:00 · v3 语境化技能提炼深化定版）
- **核心边界准则（经陵三轮校准确立）**：
  1. **严格排除并后置（不伤底层智力与视野上限）**：**不降低任何 Bot 的默认模型与 `high / xhigh` 推理档位**，**不强行压低模型上下文窗口物理上限或有损砍掉有效历史内容**。
  2. **全面纳入系统推进（框架减负 × 缓存拉升 × 工具批处理 × 局部语境化技能与内容高信噪比）**：在纯程序框架、握手协议、前缀缓存命中率、并发锁、检查点与中英文流式渲染优化的基础上，**全面纳入「工具批处理（单轮并行波次纪律 + 复合批量工具原语）」与「内容及技能结构优化（特别是基于局部语境截面 $\Gamma(U,\mathcal{S})$ 重构自动技能提炼 `skill-review`，防止局部经验异化为限制全局性能的死约束；辅以两级工具桥、回执碎语剥离、`MEMORY.md` 作废划线行过滤与不破缓存的重锚写遮蔽归约）」**。
- **前置实证与衔接文档**：[`18-OpenMausBot总体运行速度慢全链路实证诊断报告.md`](18-OpenMausBot总体运行速度慢全链路实证诊断报告.md)、[`docs/speed-diagnosis/01..05, 03b, 03c`](speed-diagnosis/)、[`16-T1 总方案`](16-T1服务端上下文、通讯链几何与异构CLI衔接统一收敛总方案.md)、[`18-伴随局部语境层规格`](../../../concept-architecture-workbench/docs/language-module/18-面向知识纤维化的伴随局部语境层数学规格与服务扩充方案-Otto-2026-11-26.md) 及 [`PATCHSET_LEDGER.md`](../PATCHSET_LEDGER.md)。

---

## 一、全链路系统架构图：六大协同支柱（框架层 × 工具层 × 内容层）

在不降模型档位的前提下，单轮耗时由 `握手与准备 + (工具往返波次数 × 单波模型推理耗时) + 工具执行耗时` 决定，跨轮协同由 `并发车道宽度` 决定。v1 解决了「握手、缓存、并发与前端卡滞」，**v2 新增的第五、六支柱则直接斩断占全系统 `72.5%` 耗时的「50+ 步串行工具乒乓循环」与推高每步推理翻倍（`+93.6%`）的「无效内容注水膨胀」**：

```mermaid
flowchart TB
  subgraph Frame["程序框架与协议底座 (零额外等待 · 高缓存命中)"]
    P1["支柱一 · 前缀缓存与热会话拉升<br/>稳定MCP句柄 · 房间复合键 D_0 · 分叶SHA-256水位 (首步缓存 0% -> 85%+)"]
    P2["支柱二 · 握手协议与传输去阻塞<br/>connector零等待SWR (-4.05s) · 全引擎内联HTTP MCP"]
    P3["支柱三 · 中英文流式渲染与双语分词<br/>CJK即时释放(消27%假死帧) · rAF合并 · 中文2-gram与信封剥离"]
    P4["支柱四 · 并发车道、共享快照与宿主减负<br/>房间并行车道 · 枢纽只读并发 · 共享Git对象池 · 后台解耦重型ACP · 失焦窗休眠"]
  end
  subgraph ToolContent["工具执行模式与内容结构优化 (少跑冤枉步 · 高信噪比输入)"]
    P5["支柱五 · 工具批处理与复合批量原语<br/>依赖图DAG分波并发纪律 · 批量聚合MCP端点 · 两级工具目录批量加载"]
    P6["支柱六 · 内容级结构精炼与缓存友好去重<br/>技能主从分层(<=2.5KB入口) · 剥离回执过程碎语与MEMORY作废行 · 纪元边界写遮蔽折叠 q_shadow"]
  end
  P1 & P2 --> P5
  P5 <--> P6
  P3 & P4 --> ToolContent
```

---

## 二、支柱一：前缀缓存与热会话命中率系统性拉升（目标：首步缓存 `0% → 85%+`）

1. **会话级稳定 MCP 能力句柄（根治 `PATCH-025` 按轮变鉴权头误杀热进程）**
   - **病灶**：`server/drivers/turn-mcp.js:86-100` 每轮将新 `Bearer ${token}` 与 `AGENTS_ENV_HEADER` 拼入 `mcpServers.headers`，触发 `antigravity.js:170` `restartOnMcpChange` 杀进程冷重启（全量冷握手升至 `87.1%`，271 个新建会话首步缓存命中率 `0.00%`）。
   - **方案**：在 `routes/own-mcp-http.ts` 建立内存级 `SessionMcpHandleRegistry`，`session/new` 时签发会话恒定 `X-OMB-Session-Handle`，每轮在服务端内存 $O(1)$ 热刷回合凭据与环境变量；`acp/core.js` 仅对纯拓扑键 `mcpTopologyKey` 变更有条件重启，使传给子进程的连接配置跨轮 100% 字节恒定。
2. **复合纤维键 $D_0$ 热槽隔离与全引擎房间增量续接（根治房间 `89.3%` 互踢归零）**
   - **病灶**：`acp/core.js:183`、`room-context.js:63-82` 仅按单 `threadId` 保活 1 个进程，`host/room-sessions.js:8` 仅放行 `claudeAgent` 且绑死 `spokeLast === true`；`delta-context.ts:146` 遇 `ids > 200` 直接返回 `{ ids: [] }` 清空会话。
   - **方案**：热槽与切分收据统一升维至 $D_0 = (\mathrm{instanceId}, \mathrm{threadId}, \mathrm{botId}, \mathrm{boxAudienceKey})$；向 `antigravityAgent` 与 `codex` 开放房间按成员会话持久化与 `renderRoomDelta` 增量发言追加；`HandedState` 改用连续消息有序区间集 `ranges: [startId, endId][]` 防溢出清零。
3. **静态前缀规范化排序与 17 段分叶 SHA-256 水位（根治热续接 `84.4%` 整包重发 `volatile`）**
   - **病灶**：`system-prompt.ts:49-50` 将 `memory`、`files` 等低频段与每秒跳变的 `availability` 绑单哈希，且 `session-system.ts:38` 遇 `@mention` 无条件全发，致热会话第 2+ 轮 `84.36%` 重复往历史塞入 `P50 = 9.4 KB`（最高 `47.9 KB`）尾注；`SIGN_IN_PROMPT`（`2,588 B`）双写；`acp/core.js:93` 每 8 轮盲重锚。
   - **方案**：固定工具表与 JSON Schema 键字典序，去重 `SIGN_IN_PROMPT`（净省 `2,588 B`），移除 8 轮盲重锚与 `mentionTurn` 强制全发；将 `VOLATILE_SECTIONS` 拆为有类型叶子 SHA-256 水位账本，仅在单叶内容真变时在当轮尾部追加极小差集，屏蔽无关同僚忙闲切换抖动，并清理 `prompt-split/` 孤儿收据。
4. **内存感知自适应热池（`16–20` 槽）与 `15 分钟` 闲置优雅回收（Idle TTL Reaper）**
   - 替代 `session-idle.js:64` 硬编码上限 `8`，覆盖 13 路活跃并发峰值防缓存误逐出，同时超时优雅回收死进程（保留磁盘 `sessionId` 供秒级 `session/resume`）。

---

## 三、支柱二：握手协议、连接器与 MCP 传输层去阻塞（目标：冷握手 `5.24s → <=1.1s`）

1. **`connector-proxy` 零同步盲等与宿主 SWR 异步发现**：改造 `connector-proxy.ts:125-142` 与 `composio.ts`，当无已激活外部连接或缓存未命中时 **`< 2 ms` 直接返回本地缓存或兜底元工具**（废除 `1s + 3s = 4.05s` 同步超时阻塞），远端刷新全走后台异步单飞，并将 `connector` 迁入宿主本地 HTTP 端点（省去 10+ 个 `56 MB` 子进程）。
2. **全引擎默认内联 Loopback HTTP MCP 网关**：默认开启 `ownMcpHttp`，合入隔离仓 `PATCH-003` 无损 `sanitizeSchemaForStrictProviders`（将约束关键字无损下沉为字段契约附注，100% 保参数说明），收敛 `local-computer-proxy -> cua-driver` 为宿主单常驻桥；保留 `PATCH-027` 活跃看门狗宽限并清理无效外部 `cc-switch` 引用。

---

## 四、支柱三：中英文双语流式渲染与双语分词修复（目标：消除中文“假死—蹦段”）

1. **CJK 感知尾部疑似密钥守卫 + 增量脱敏缓存**：重写 `src/state/live-reply.ts:182-186` `liveReplyText()`——废除按英文空格 `lastIndexOf(" ")` 扣留尾词的设计，仅暂扣末尾疑似 ASCII 密钥前缀（`/[A-Za-z0-9_+=/:-]{8,}$/`），**汉字与全角标点零延迟即时释放上屏**（消除 `27.0%` 零吐字帧与中文 P90 `152` 字假死蹦出），并按稳定前缀偏移缓存脱敏结果。
2. **流式旁路单帧 `rAF` 聚帧**：将 `live-reply.ts:62` 与 `turn-status.ts:40` 的同步监听器通知合并至 `requestAnimationFrame`（每 `16.7 ms` 至多冲刷 1 次）。
3. **双语正交分词器升级与根级 `"skills"` 识别**：升级 `shared/skill-fit.ts:12-19` 支持汉字 `2-gram` 与完整短词提取、拉丁词干扩至 8 字符防 `"Markdown" → "markdo"` 碰撞；在 `native-skills.ts:86` 补入仓库根级 `"skills"` 目录扫描，并在单轮内缓存目录校验结果。

---

## 五、支柱四：无损并发调度、共享检查点、后台解耦与多窗口宿主减负

1. **房间并行派工车道与枢纽 Bot 只读咨询并发槽位解锁**：改造 `room-queue.js`、`room-member-lock.js` 与 `runtime/runtime.js:401-454`——房间内通过 `coordinate_bots` 显式扇出多位不同专员（只读或独立写面）时允许在各自复合键 $D_0$ 热槽上**真正并行运行**（5 专员房间联合任务从 `74m` 串行压至 `~15–18m`）；为忙碌枢纽 Bot（MausBot、Otto、Nimbus、统领）在 1 个主写槽外开启有界只读咨询（`consult`）并发槽位；`joinAnswer` 改内存事件唤醒，并在 `turn-timings.js` 补记 `ms.held` 与校准 `behind-turn`。
2. **影子 Git 检查点跨 Bot 共享对象池与二进制过滤**：改造 `server/checkpoints.js`——同 `cwdHash` 共享 `checkpoints/_pools/<cwdHash>/objects`（每位 Bot 独立保留专属 `index` 与 `refs/omb/<botId>`，回退 100% 无损），在 `EXCLUDES` 补入 `*.sqlite-wal`、`*.db-wal`、`*.bin`、`*.jsonl`、`*.stdout`、`.lake/`、`release/` 及 `>5 MB` 过滤器，纯只读轮免扫，立省 **`~9.3 GiB`** 并消除 `73.7s` 首轮冻结。
3. **后台维护任务（`sideJobs`）与重型 ACP 进程解耦**：将异步 `memory-upkeep` 与 `skill-review` 统一收归直连轻量 HTTP 通道，严禁调用 `generateMemoryText` 拉起完整 `antigravity-acp` 二进制（清除 43.6% 幽灵会话与峰值 `1.5 GB` 内存争抢；前台 33 位 Bot 模型丝毫不变），并设前台活跃自动退让门控。
4. **OpenMausUI 多窗口失焦休眠与选择器隔离**：非焦点窗口（`!document.hasFocus()`）暂停 `mascot-clock` SVG `rAF` 变形与流光合成；`GroupView` 包裹 `React.memo` 并将裸 `useStore()` 换为细粒度 `useStoreSelector`；`WorkspaceExplorer` 迁入 `lazy-screens.tsx` 动态分包 + 并发 `stat`；首屏 `/api/bots` 未激活线程仅传末条预览（`3.57 MiB → <400 KiB`），长会话工具行维护 $O(1)$ `ActivityRunBundle` 增量视口索引。

---

## 六、支柱五（核心新增）：工具批处理纪律、复合批量原语与两级工具桥

> **直击痛点**：实测 `26+ tools` 重度循环轮（均值 **58.7 次串行调用/轮**）占 `37.6%` 轮次却独自吞噬了 **`72.5%`（`206,492 s`）** 的全系统回合总耗时！在不降 `high/xhigh` 档位的前提下，模型每拆碎 1 次串行工具往返，就要多付一次 **`11–21 s` 深度重思考 + `1.1–1.25 s` MCP 云端 `sir_flash_lite` 预检税**。把「50 次单点乒乓」压成「6–10 个高密度并发批次」，是**完全不折损模型推理质量却能立砍 50%+ 墙钟耗时**的最大性能杠杆。

### 6.1 宿主稳定层注入「依赖图分波批处理（DAG Wave Batching）」执行契约
- **源码缺口**：核查线上 `openmausbot-src/server/system-prompt.ts:89-115` 确认，OpenMausBot 宿主 `systemStable` 目前**完全没有跨工具批处理与减少 MCP 碎步往返的统一指导**（仅底层引擎自带泛化英文短句，未知晓 OpenMausBot 的 MCP 预检成本、多文件对账与派工特征）。
- **改造方案（写入 `systemStable` 固定缓存段，一次缓存跨轮零额外成本）**：
  1. **读面同波全并发（Read/Search Fan-Out）**：凡无数据依赖的多文件读取（含文件头部+核心区间）、多目录探查、多关键词检索、房间/成员/线程状态核查，强制在同一回合单批并行发出，严禁「读一个文件→思考 15 秒→再读下一个文件」的串行探路；
  2. **成组计算单命令下沉（Batch Compute Pushdown）**：面对多文件统计、JSON/日志分位数提取、只读 SQLite 联表核验或跨目录哈希校验，优先在单次终端命令内用结构化脚本一次性完成聚合输出，替代数十次碎步单点读取；
  3. **写验链式单波闭环（Batched Edits & Chained Verification）**：同一波次已完成构思的多处独立文件写入/编辑在同一回合并发发出，紧接用 `&&` / `;` 串联单条验证命令一次性完成类型检查、单测与 `git diff` 核验。

### 6.2 宿主 MCP 与工作台「复合批量原语（Compound Batch Primitives）」（协同工具开发部）
- **病灶**：当前 `mcp:agents` 与部分工作台接口仅支持单对象查询（例如开场需串行连调 `list_rooms` + `list_bots` + `list_threads` + `skills_list`，仅云端安全预检就白耗 `4 × 1.25 s = 5.0 s` 及多轮思考）。
- **改造方案**：
  1. **新增聚合只读快照与数组批量参数**：
     - 在 `mcp:agents` 提供单次聚合读取能力（如 `coordination_snapshot` 一次返回可达同僚花名册、所在房间、活跃线程与在途委派状态），并为 `session_search`（支持 `queries: string[]` 批量检索与 `messages: [{thread_id, message_id}]` 批量全文读取）、`attach_file`（支持 `paths: string[]` 批量挂载）、`close_thread`（支持 `thread_ids: string[]` 批量归档）扩充向后兼容的批量参数；
     - 协同工具开发部（铸器、巧匠）在概念架构工作台 CLI / Probe 接口层对齐**切片批查询契约**（单次传入节点 ID 列表或文件路径集，一次返回完整局部截面与检验结果，消灭跨进程碎步调用）。
  2. **派工单批扇出规范**：在同一房间或跨部门派工时，同波次无依赖专员一次性组装发齐（配合支柱四的房间并行车道，消除多次串行派工往返）。

### 6.3 两级按需批量工具桥 `UniversalToolBridge`（协同 `16-T1 §4.3`）
- **病灶**：`server/drivers/agents-bridge-switch.ts:247-289` 对 ACP 与 Codex 100% 拒开工具桥，迫使每轮冷启动急切塞入 **84–165 个工具 Schema（`55–82 KB` / `14k–21k tokens`）**；且挂载桌面控制时触发 `:tight` 扁平化将参数级 `description` 砍为 `0` 字符，导致全库累计 **519 次工具调用因参数盲猜报错重试**（每次报错再浪费一整轮 15–20s 重思考！）。
- **改造方案**：
  - 将工具集划分为 **「常驻高频核（~22 个核心协作/数据/常规工具 + 外发门控工具原名直列）」** 与 **「按需扩展池（60+ 个低频桌面/应用连接器/配置工具，仅列紧凑功能摘要）」**；
  - 提供支持**数组批量拉取**的 `find_tools(queries_or_names: string[])`：当任务确需某组低频工具时，1 次调用批量返回该组**未删减的 100% 完整参数 Schema**。既把每轮静态底座从 `55–82 KB` 压至 `< 20 KB`，又彻底根除因参数说明被剃光引发的报错重试绕路。

---

## 七、支柱六（核心新增）：涉及提示词、技能、交接与历史的内容级结构精炼

> **核心理念**：不强行压低模型上下文窗口上限，而是**清除塞进窗口里的「重复废话、已作废旧条、误触发噪声与巨型未分层技能」**——提高每一个输入 Token 的有效信息密度（Signal-to-Noise Ratio），让会话自然停留在 `<120k tokens` 高速推理甜点区（避免触发 `carbon:high` 从 `10.8s/步` 翻倍至 `21.0s/步` 的长窗 Attention 惩罚），且全程严格保护前缀缓存不被击穿。

### 7.1 自动技能提炼（`skill-review.ts`）的「局部语境截面 $\Gamma(U, \mathcal{S})$」重构规范（根治伪全局约束与性能反噬）

- **源码级四大结构病根（`openmausbot-src/server/skill-review.ts` 实证穿透）**：
  此前 25 项私有技能中 24 项（96%）之所以演变为拖慢性能的「无谓全局约束」（诱发 92 次开场必读往返、单次绕路中位 `32.2s`、跨目录盲查无关路径），并非“自动提炼”思想本身有误，而是现行 `skill-review.ts` 的构造违反了局部语境几何：
  1. **强迫刷变偏置（`L208 & L244`）**：硬编码 `"A review that changes nothing is a missed lesson"`，迫使评审器在普通长对话后强行造规矩；
  2. **非法全局延拓 $\Gamma(U) \rightsquigarrow \Gamma(X)$（`L210 & L222`）**：要求提炼为 `"always-on rules"` 且鼓励 `"broaden When to Use"`，将本仅在特定工程目录/特定重型阶段 $U$ 成立的局部动作，无条件泛化为全工作区 $X$ 常驻生效的刚性教条；
  3. **禁配子文件与只增不减锁（`L167, L227 & L246`）**：硬限 `"there are no support files"` + `"never shorten it"`，`ReviewChange` 无法输出 `references/`，把阶段性绝对路径、具体脚本与通用判准死绑进 `12–25 KB` 巨型单文件；
  4. **无支撑域盲挂与必读挟持（`host/skills-library.ts`）**：缺乏语境域过滤，致使轻量咨询或无关仓库任务也被迫先花一轮读取重技能并套用繁琐串行步骤。

- **五层语境化构造重构方案（对齐《02-自然位置与几何》与《18-伴随局部语境层 `context-sheaf/1`》，协同后勤 `甄技`）**：
  1. **构造一 · 显式支撑域 $U$ 与防混隔离边 `contrasts`（`context_scope` 拉回挂载）**：
     在 `SKILL.md` YAML frontmatter 引入向后兼容的局部支撑域契约：
     ```yaml
     context_scope:
       cwd_prefixes: ["/Users/.../openmausbot-plugins"]   # 物理项目站点支撑域 V_U（仅真正跨项目普适核才留空）
       rooms: ["22e3e5bc-9622-4f24-806d-f4fa4190e606"]    # 可选：限定生效的协作室/工作面
       task_modes: ["architecture-review", "patch-impl"]  # 限定任务规模/模态
       contrasts: ["consult-only", "quick-qa", "other-repo"] # 防混隔离边 E_con：命中任一反例语境立即禁挂！
       activation: "advisory" | "contract"                # advisory 仅作启发参考，免除必读阻塞与强制步骤枷锁
     ```
     宿主每轮拼装提示词时，按当轮真实语境坐标 $x_{\mathrm{turn}} = (\mathrm{cwd}, \mathrm{groupId}, \mathrm{consultMode})$ 执行 $O(1)$ **拉回限制过滤（Pullback Restriction $\iota_{x_{\mathrm{turn}}}^* \mathcal{S}$）**：不在支撑域 $U$ 内或命中 `contrasts` 排除边界的技能**直接不进入当轮提示词索引**，从物理上根除跨项目伪全局约束与入口挟持。
  2. **构造二 · 方法核（`SKILL.md <= 2.5 KB`）与局部语境截面（`references/context-<site>.md`）强制主从分离**：
     扩展 `skill-review.ts:49, 246` `ReviewChange` 结构直接支持 `references?: Array<{ path: string; content: string }>`（对接 `skill_manage` 现成落盘通路）：
     - **主入口 `SKILL.md`（纯方法不变量核）**：硬限 `<= 2.5 KB`，严禁写入具体项目绝对路径、单次命令快照或阶段性清单，仅保留最小进入判准、核心不变量与并行批处理骨架；
     - **局部语境片 `references/context-<site>.md`**：特定仓库（如 `信息处理核`、`concept-architecture-workbench`、`openmausbot-plugins`）的目录锚点与专用工具命令全部下沉至对应局部截面文件，仅在该站点内按需批读。
  3. **构造三 · 重写 `skill-review.ts` 提炼算子三定律（反扩权、保快路径、双向收敛）**：
     - **反转默认态与语境方差检验（替代 `L208, L210, L222`）**：默认返回 `"Nothing to save"`；凡规则依赖特定仓库、特定工具链或重型立项场景，必须收紧写入 `context_scope` 或局部 `references/`，**严禁 `broaden When to Use`，严禁把局部经验升格为全局 `always-on` 约束**；
     - **性能非退化与快路径旁路律（Fast-Path Bypass）**：严禁把单次排查中曲折试探的串行动作固化为必走顺序清规戒律；提炼步骤必须收敛为**最短 DAG 并行批处理范式**，且重流程技能必须显式声明**轻量任务快路径豁免条款**；
     - **解除单调膨胀锁（替代 `L227`）**：允许并要求对既有技能中混入的伪全局约束执行**窄化归位（下沉局部片 + 收紧 `context_scope`）**，同时保护历史独特方法核不被近因覆盖（对齐四维双向互审）。
  4. **构造四 · 完结态轻量触发与「候选暂存（Staging）→ 隔离门禁」准入**：
     仅在任务里程碑完结且系统空闲时经轻量直连 HTTP `helper` 触发（不在在途长线程中途反复刷步失败）；提炼产物先写入 `skill-state/<botId>/candidates/` 候选区，通过**局部性静态扫描（禁主文件硬编码局部路径 + 体积帽）+ 近似负例防挟持路由测试 + 零绕路行为核验**后方可上线。
  5. **构造五 · 存量技能去全局枷锁化与路由净化**：由后勤「甄技」对存量 25 项私有技能执行语境化拆解并收束入共享 `skills-library`，同步落盘部门级 `imported-skills.json` 白名单，并剥离系统安全信封后再做 `\b` 词边界内置技能匹配（彻底根除 `28.2%` 与 `10.6%` 会话的手册误塞）。

### 7.2 房间与跨 Bot 委派通讯链的「内容降噪与共享材料句柄 $\operatorname{Eval}_{\mathrm{ref}}$」
- **实测病灶**：审阅 `server/host/room-transcript.ts:53-55` 与 `server/runtime/envelope.ts` 证实，当前同僚回执 `teammateReportContext` 会把执行过程中的多段中间过渡播报（“正在启动排查…”、“已完成第一步…”）连同外层双重 `JSON.stringify` 转义串一并塞回主控及房间后续所有同僚的上下文窗口；且扇出派工靠手工把 `10 KB` 背景复制 $K$ 份放进 `brief`，每封信封还重复拼贴 `1.4 KB` 静态规则。
- **内容级优化方案**：
  1. **回执过程碎语剥离（Final-Verdict Extraction）**：同僚回合内的中间进度提示仅推前端 UI 流式状态展示，写入跨 Bot 回执信封与房间 `room-transcript` 时**自动剥离前序过程播报段，仅保留最终结论回执正文 + 落盘文档绝对路径与 SHA-256 锚点**，并消除双重 `JSON.stringify` 转义膨胀；
  2. **静态安全规则下沉缓存 + 扇出共享句柄传递**：将跨 Bot 固定权限说明下沉至 `systemStable` 缓存段（每封委派信封仅带 `<120 B` 紧凑溯源标签 `[From @Bot · behalf/info]`，100% 保留安全溯源语义）；主控扇出多专员时统一传递共享立项文档路径 + 章节锚点（$\operatorname{Eval}_{\mathrm{ref}}$），不再复制 $K$ 份长篇背景。

### 7.3 `MEMORY.md` 作废划线行运行时过滤与「前缀缓存友好的纪元边界写遮蔽归约 $q_{\mathrm{shadow}}$」
1. **运行时自动过滤 `MEMORY.md` 已作废划线旧条（零信息损失立瘦身）**：
   - **实测病灶**：`memory_update(action="supersede")` 会将旧条目以 `~~旧内容~~ · superseded YYYY-MM-DD` 保留在 `MEMORY.md` 中（例如当前会话自身的 `MEMORY.md` 6 条记录中有 4 条均为已作废的划线长段，占去约 `75%` 字节却每轮原样塞给模型！）。
   - **方案**：在 `server/bot-folder.ts` 构建运行时提示词读取 `MEMORY.md` 时，**自动过滤已标记 `~~...~~ · superseded` 的作废历史行**（磁盘原文件保留完整演变审计链，提示词内仅注入当前生效条目，100% 零有效信息损失）。
2. **绝不破缓存的「纪元边界写遮蔽归约 $q_{\mathrm{shadow}}$」（`16-T1` 范畴 A 融合）**：
   - **缓存协同纪律**：在存活热会话的连续回合内保持消息序列 **100% 只追加不可变**（严禁每轮回改历史消息导致 `96.7%` Prefix Cache 失效！）；
   - **重锚边界去重**：当会话发生进程重连恢复、跨引擎切换或新建接力截面不得不重新灌入历史（`selectReplay` / `load-replay`）时，对历史工具轨迹执行**零语义损失的写遮蔽归约**：同一 `(filePath, sha256)` 的重复全文读取、或已被后续编辑+新读取覆盖的过期旧文件块，自动折叠为单行精确引用 `[已读/已更新: <path> @ sha256:... · 最新内容见 #msgId，原件留存 messages.db]`，消除数十 KB 无效重复代码块对长窗 Attention 的拖累。

---

## 八、分波次实施编排（Wave F1 → F2 → F3）与量化验收门禁

全程在隔离环境（`openmausbot-plugins` 与热更沙箱）开发验证，绑定 [`optimization_spec.py`](../../../信息系统/插件/信息处理核/scripts/experiments/optimization_spec.py) 与 `~/.local/bin/dev-run-monitor` 四栏门禁：

| 波次 | 涵盖模块（框架 + 缓存 + 渲染 + 工具批处理 + 内容结构） | 责任专员 | 核心门禁指标（实测基线 → 验收目标） |
| :--- | :--- | :---: | :--- |
| **Wave F1 · 握手去阻塞、双语渲染、工具批处理与内容止血包** | • **支柱一 2.1**：会话级稳定 MCP 句柄（根治 `PATCH-025` 误重启）<br>• **支柱二 3.1**：`connector-proxy` 零等待 SWR 返回 + 转本地 HTTP<br>• **支柱三 4.1–4.3**：`liveReplyText` CJK 即时释放 + `rAF` 聚帧 + 中文 `2-gram` 分词 + 扫根级 `"skills"`<br>• **支柱五 6.1**：`systemStable` 注入 DAG 分波工具批处理契约<br>• **支柱六 7.1/7.3a**：剥离系统信封防误注 + 过滤 `MEMORY.md` `superseded` 划线废行 + `skill-review` 提炼算子反全局扩权重写 + 部门技能白名单<br>• **支柱四 5.4a**：`GroupView` `memo` 隔离 + 失焦窗口暂停 SVG `rAF` | Koda<br>拓维<br>绘境<br>甄技<br>枢接<br>合契（收验） | • 冷握手 P50：**`5.24s → <= 1.10s`**；单聊热握手率：**`>= 85%`**<br>• 热续接首步 Prefix Cache 命中率：**`>= 85%`**<br>• 重度研发任务单轮串行工具波次数：**`50+ 步 → <= 12 波`**（单轮模型等待立降 **`45%–60%`**）<br>• 中文流式扣字假死帧：**`27.0% → < 1.0%`**<br>• 信封自激误注率 & `MEMORY` 作废行注入：**`0.0%`**<br>• 前台空闲渲染器 CPU：**`42% → <= 5%`** |
| **Wave F2 · 房间复合键缓存跃升、语境化技能挂载与批量工具包** | • **支柱一 2.2–2.4**：复合键 $D_0$ 房间多成员热会话 + 分叶 SHA-256 水位 + 静态前缀字典序 + 自适应热池与 `15m` Reaper<br>• **支柱二 3.2 & 支柱五 6.2–6.3**：全引擎内联 HTTP MCP（含 `PATCH-003` 无损净化）+ `mcp:agents` 批量聚合原语 + 两级工具目录批量加载<br>• **支柱六 7.1–7.2**：**`context_scope` 局部支撑域拉回挂载 + `skill-review` 支持 `references/` 主从分离与候选暂存门禁** + 存量技能去全局枷锁拆解 + 回执剥离过程碎语与共享句柄<br>• **支柱四 5.2–5.3**：`checkpoints` 共享 Git 对象池与二进制排除 + `sideJobs` 直连 HTTP 解耦重型 ACP | 枢接<br>拓维<br>Koda<br>铸器/巧匠<br>甄技/司巡<br>合契（收验） | • 房间换人发言首步缓存命中率：**`0.0% → >= 80%`**<br>• 跨项目无关技能挂载污染率：**`0.0%`**（主入口 `<= 2.5 KB`）<br>• 热续接 `volatile` 冗余重发：**`9.4 KB → < 300 B`**<br>• 冷启静态工具 Schema 底座：**`55–82 KB → <= 20 KB`**（零参数描述丢失）<br>• `setup.checkpoint` P90：**`2.53s → <= 0.15s`**（释放 **`~9.3 GiB`**）<br>• 后台维护拉起完整 ACP 进程数：**`178 次 → 0 次`** |
| **Wave F3 · 房间/只读并发车道解锁、重锚写遮蔽归约与视口商空间包** | • **支柱四 5.1**：房间多专员并行派工车道 + 枢纽 Bot 有界只读咨询并发槽位 + 事件驱动 `joinAnswer` + `ms.held` 埋点<br>• **支柱六 7.3b**：重锚/恢复边界写遮蔽归约 $q_{\mathrm{shadow}}$（热轮次只追加不破缓存）<br>• **支柱四 5.4b**：`WorkspaceExplorer` 动态分包 + 首屏快照瘦身 + `ActivityRunBundle` $O(1)$ 视口与多窗口共享 SSE | 拓维<br>绘境<br>枢接<br>Koda<br>精简/合契 | • 5 专员房间扇出墙钟跨度：**`74 min` → `~12–16 min`（快 `4.5×+`）**<br>• 枢纽 Bot 只读咨询 `held` 排队 P50：**`18.5 min → < 5 s`**<br>• 启动 `lastLongTaskEnd` P90：**`19.42s → <= 3.5s`**<br>• 全体系常驻内存 RSS：**`8.11 GB → <= 4.2 GB`** |

---

## 九、唯一后置项（暂不动线）

仅将**「降低 33 位 Bot 的模型选型与 `high / xhigh` 推理档位」**及**「强行截断模型最大上下文窗口硬上限 / 有损丢弃有效历史语义」**两项留置后备池，待上述六大支柱三波次落地验收后再行评估。
