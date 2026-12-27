# Script Skill Burgers（PR #8736）定向回移 `v0.1.181` 内核勘察与契约对齐方案

- **调研日期**：2026-12-27（Asia/Shanghai）
- **负责专员**：枢接（OpenMausBot 插件内核与上下文协议专员 · 后勤）
- **任务范围**：只读勘察与方案输出（零线上源码/补丁修改，待 `拓维` 定锚专题编号与写边界后实施）
- **上游目标**：`milind-soni/OpenMausBot` PR `#8736`（*Script Skill Burgers, on by default*，合入版本 `v0.1.198`，merge commit `8dc33b5f14c1d7e09ac42a9c2deb027832a2dda8`，base `f72c0581f2ba3f580129ae3d10eb51da5e3b2ff2`，head `2cab84a82398d8f833113631cae6eab93904d018`，`+1234 / -79`，21 文件）
- **回移基线**：`v0.1.181`（commit `4556df2`）+ 现行 14 专题正交补丁集（`TOPIC-01` ~ `TOPIC-14`，`patchLevel: 87`，`~/.openmausbot/remote-sync/openmausbot-plugin-system/patchset/`）

---

## 一、核心结论摘要（Answer First）

1. **底座已就绪，适合最小化定向回移**：实测 `v0.1.181`（`4556df2`）**已内置完整的 Saved Skill Burgers 底座**（`server/skill-burger/` 38 文件 + `server/drivers/agents-workflow-tool.ts` 101 行，且 `agents-workflow-tool.ts` 与 PR `#8736` 基线零行差异），`enabledSkillFile`、`argEnv`、`StepExecutors`、`RunEnvelope` 全部就位，**无需顺带回移 `v0.1.181 → v0.1.198` 之间的 18 个中间录制/桌面编排文件**（如 `desk.ts`、`computer-step.ts` 等）。
2. **存在 3 处直接文件重叠 + 3 处必须显式适配的硬漂移/打包断层**：
   - **与现行补丁集直接重叠（3 文件）**：`server/index.ts`（`TOPIC-11`，行号漂移但修改点无逻辑冲突）、`server/drivers/agents-catalog-goldens/full.tools-list.json` 与 `profiles.json`（`TOPIC-07`，需统一再生 5 份 catalog golden；`run_workflow` 描述仅增 `+65 B`，在 `±2%` 预算容差内）。
   - **硬编译断层（`v0.1.181` API 漂移）**：`v0.1.181` 的 `StepExecutors.browser` 签名为 `{ url: string; signal: AbortSignal }`（**无 `where` 字段**），PR `#8736` 的 `script/run.ts` 传入 `{ url, where, signal }`，裸移必在 `tsc` 失败，须定向适配。
   - **运行时打包与热更断层**：`scripts/bundle-server.mjs` 使用 esbuild `bundle: true` 将 `psychoscript@0.12.0` + `acorn` 内联进 `dist-server/index.js`，**天然兼容零重签热更新**（前提是先在 `sandbox-src` 刷新 `node_modules`）；但现有 `build-local-update.sh` 与 `desktop-server-entry.mjs` **仅同步 `ui/` 与 `server/`，不携带 `skills/` 也不覆写 `OMB_SKILLS_DIR`**，若不扩展热更包对 `skills/` 的挂载，`skills/script-burgers/` 在零重签热更下对线上进程不可见。
3. **存在 6 项必须前置封堵的安全、权限与技能治理对齐缺口**：
   - `enabledSkillFile` 绕过 `TOPIC-07` 的 `context_scope` 拉回与隔离边；
   - `resolveBotSkills` 允许共享库/导入技能携带 `references/script.md` 被直接执行；
   - 非 Full Access / 只读模式下 `step.shell` 与 `step.file` 无运行时写拦截（直接穿透只读守卫）；
   - `skill-review` 自动提炼白名单未禁用 `references/script.md` 保留名；
   - `script/run.ts` 未钳制 `options.timeoutMs` 上限、`ask.ai.prompt` 缺少数据隔离、`executors.ts` 未对 `step.shell.cwd` 做防逃逸校验、`skill.ts` 未校验 `references/` 目录本身是否为符号链接；
   - `skills/script-burgers/manifest.json` 触发词过宽（`"loop over"`、`"automate this"`、`"for each item"` 等），须按甄技四道门禁收窄并回放校验。

---

## 二、PR `#8736` 精确文件清单与核心执行机制拆解

### 2.1 上游 PR `#8736` 完整 21 文件清单

| # | 文件路径 | 变更 | 行数 | 职责说明 | 回移分类 |
| :-: | :--- | :---: | :---: | :--- | :--- |
| 1 | `NOTICE` | M | `+6/-0` | 补充 `psychoscript` 与 `acorn` MIT 许可声明 | 直接移植 |
| 2 | `package.json` | M | `+1/-0` | 新增精确锁版本依赖 `"psychoscript": "0.12.0"` | 直接移植（需同步更新 `sandbox-src/node_modules`） |
| 3 | `pnpm-lock.yaml` | M | `+23/-0` | 锁定 `psychoscript@0.12.0` 及唯一依赖 `acorn` | 按 `v0.1.181` 锁文件重新生成 |
| 4 | `third_party/psychoscript/psychoscript-LICENSE.txt` | A | `+21/-0` | psychoscript MIT 许可证正本 | 直接新增 |
| 5 | `third_party/psychoscript/acorn-LICENSE.txt` | A | `+21/-0` | acorn MIT 许可证正本 | 直接新增 |
| 6 | `server/drivers/agents-workflow-tool.ts` | M | `+1/-1` | `run_workflow` 描述末尾追加 script skill 指引（`+65 B`） | 直接移植（`v0.1.181` 零漂移） |
| 7 | `server/drivers/agents-catalog-goldens/full.tools-list.json` | M | `+1/-1` | 更新 `run_workflow` 描述快照 | **重基再生**（与 `TOPIC-07` 重叠） |
| 8 | `server/drivers/agents-catalog-goldens/profiles.json` | M | `+72/-72` | 全量 profile 的 `bytes`（+65 B）与 `sha256` 更新 | **重基再生**（与 `TOPIC-07` 重叠，且需联动 `bridged.*`） |
| 9 | `server/index.ts` | M | `+3/-3` | 导入 `enabledSkillFile`、`readScriptSkill`，向 `createSkillBurgerRuns` 注入 `scripts` 查找器 | **重基适配**（与 `TOPIC-11` 同文件，建议增强 `context_scope`/权限校验） |
| 10 | `server/skill-burger/runs.ts` | M | `+22/-2` | 新增 `ScriptLookup`、`createScriptRuns`、`createScriptBurgers`，接入 `/run` 与 `/resume` | **上下文适配**（移除 `v0.1.198` `desk` 上下文） |
| 11 | `server/skill-burger/script/skill.ts` | A | `+33/-0` | 读取 `references/script.md` 并提取唯一 ```` ```js ```` 块与 `sha256` | 新增 + 补强父目录 `lstat` 符号链接检查 |
| 12 | `server/skill-burger/script/run.ts` | A | `+287/-0` | `psychoscript` VM 运行时、`step.*`/`ask.*` 绑定、日志记录、快照暂停与跨版本重放熔断 | **新增 + 适配**（修复 `browser` 签名、钳制 `timeoutMs`、接入权限守卫） |
| 13 | `server/skill-burger/script/burger.ts` | A | `+122/-0` | 桥接 `RunEnvelope`、聊天步骤活动行、`ask.decide` 选项校验、错误脱敏截断 | 直接新增（可选加强 `ask` prompt 长度/边界保护） |
| 14 | `server/skill-burger/script/state.ts` | A | `+108/-0` | HMAC-SHA256 封印持久化、take-once 原子消费、单 Bot 隔离与 24h TTL 清理 | 直接新增 |
| 15 | `server/skill-burger/script/README.md` | A | `+68/-0` | 设计与安全不变量说明 | 直接新增 |
| 16 | `server/skill-burger/script/fake-executors.ts` | A | `+35/-0` | 单测用假执行器 | 适配 `v0.1.181` `StepExecutors`（`browser` 字段） |
| 17 | `server/skill-burger/script/resume-child.ts` | A | `+13/-0` | 跨进程 resume 测试子进程入口 | 直接新增 |
| 18 | `server/skill-burger/script/run.test.ts` | A | `+170/-0` | 暂停/跨进程恢复/并发/重放漂移/封闭性/限额/取消 10 项核心测试 | 适配后直接纳入 `build-local-update.sh` 回归套件 |
| 19 | `server/skill-burger/script/burger.test.ts` | A | `+134/-0` | 脚本提取、HMAC 封印与 take-once、`/run`+`/resume` 端到端 6 项测试 | 适配后直接纳入 `build-local-update.sh` 回归套件 |
| 20 | `skills/script-burgers/SKILL.md` | A | `+71/-0` | 教导 Bot 编写与调用脚本技能的内置技能文档（`4,292 B`） | **治理适配**（补安全编码规范与热更分发策略） |
| 21 | `skills/script-burgers/manifest.json` | A | `+22/-0` | 内置技能元数据与 12 条 `triggerTerms` | **治理适配**（收窄高碰撞触发词 + 补精准中文词） |

### 2.2 核心执行机制五环节拆解

1. **脚本发现与优先序（`runs.ts` + `script/skill.ts` + `server/index.ts`）**
   - 当 Bot 调用 `run_workflow({ name, args })` → `POST /api/internal/skill-burgers/run`：
     - 先查录制型 `findWorkflowSkill(turn.botId, name, deps.root)`；**同名时录制型始终胜出**。
     - 未命中时调用 `deps.scripts?.(turn.botId, name)`：在 `server/index.ts` 中通过 `enabledSkillFile(bot.id, name, skillsLibraryEnabled(cfg) ? bot.assignedSkills ?? [] : undefined)` 定位启用技能的 `SKILL.md`，再交 `readScriptSkill(file)` 读取同目录 `references/script.md`。
     - `readScriptSkill` 检查 `lstatSync(path).isFile()` 且 `size <= 32 KiB`，用正则 `/^```(?:js|javascript)[ \t]*\r?\n([\s\S]*?)\r?\n```[ \t]*$/gm` 提取代码块；代码块数量 `!== 1` 或内容为空均返回 `{ error }`（HTTP 422）。
2. **按名调用与活动行/信封协议（`script/burger.ts` + `agents-workflow-tool.ts`）**
   - 零新增 MCP 工具，完全复用 `run_workflow`（`name`/`args` 启动，`resume`/`response` 恢复）与 `RunEnvelope`（`protocolVersion: 1`）。
   - 每步通过 `turn.publish` 发出 `item.started` / `item.completed`（`itemId = burger-<run>-<step>#<n>`，带 `[RUN_STEP_MARK]: run` 防止被前端再次识别为可录制新 burger）。
   - 输出解析对字符串类 `{...}` / `[...]` 自动 `JSON.parse`；所有错误消息经 `redactSecretsInText` 脱敏并截断至 `400` 字符，`requiresInput.input` 脱敏并截断至 `8,000` 字符。
3. **判断停顿点与原子暂停/恢复（`script/run.ts` + `script/burger.ts`）**
   - **副作用隔离**：`step.{shell,app,browser,file}` 包装为非幂等 `Host.fn(..., { type: "async" })`；`ask.{ai,decide}` 包装为 `Host.durableFn<AskData>`。
   - **无半截副作用冻结**：首个未决 `ask.*` 触发 `setTimeout(..., 0)` 排程 `saveWhenWaiting`，循环调用 `program.suspend({ maxBytes: 4 MiB })`。只要仍有 `step.*` 在途，`psychoscript` 抛出带 `running.length > 0` 的 `SuspendError`，每 `5 ms` 重试直至在途副作用全部结束再落盘；若 `running.length === 0`（如超 4 MiB 或含不可序列化对象），直接中止返回 `SaveFailed`。
   - **并行 ask 与 `decide` 守卫**：`Promise.all` 同时挂起多个 `ask` 时全部写入 `waiting[]`，每次向外暴露 `waiting[0]`；恢复 `ask.decide` 时做大小写不敏感精确匹配，答非所选时**保留并刷新 `run` 落盘**，返回带原 `resumeToken` 的错误促使重答。
4. **安全隔离、限额与防篡改存储（`script/run.ts` + `script/state.ts`）**
   - **封闭 VM**：`psychoscript@0.12.0` 解释执行，无 `fetch`、`fs`、`process`、`require`、定时器与 `eval`；全局仅注入 `args`、`step.*`、`ask.*`。
   - **四重运行限额**：单步 `60 s`（默认 `SCRIPT_STEP_TIMEOUT_MS`）、累计活跃时间 `15 min`（暂停等待不计入）、单步输出 `512 KiB`、暂停快照 `4 MiB`；HTTP 响应 `close` / 取消回合通过 `AbortController` 立即中止。
   - **HMAC 封印 + Take-Once 原子消费**：状态文件存于 `DATA_DIR/skill-burger-scripts/<uuid>.run`（目录 `0700`、文件 `0600`），由同目录 `seal.key`（32B 随机密钥）对完整 JSON（含 `bytes`、`journal`、`args`、`botId`、`source`）做 `HMAC-SHA256` 并用 `timingSafeEqual` 校验；`take(id, botId)` 校验 UUID 格式、HMAC、归属 `botId` 与 `24 h` TTL 后通过 `renameSync → read → rmSync` 实现并发安全的一次性消费。
5. **跨版本日志重放与漂移熔断（`Replay` + `replayScript`）**
   - 每次 `step.*` / `ask.*` 调用按 `slot = <stepId>#<count>`（计数器存于 `run.metadata.counts` 随快照持久化）与 `asked = sha256([kind, options]).slice(0, 32)` 写入 `journal`。
   - 升级 `psychoscript` 导致 `resumeScript` 抛出 `SnapshotError` 时，自动转入 `replayScript` 用当时保存的 `run.source` 从头执行，逐槽核验 `entry.asked === asked` 并直接回放结果（含曾被脚本 `try/catch` 捕获的失败）；若因时钟/随机数等产生路径或参数漂移，抛出 `ReplayDiverged` 立即停机，确保零重复副作用。

---

## 三、对照 `v0.1.181` 现行补丁集的冲突矩阵与漂移分析

### 3.1 与 14 专题正交补丁集（`TOPIC-01` ~ `TOPIC-14`）重叠明细

经对 `~/.openmausbot/remote-sync/openmausbot-plugin-system/patchset/patches/0001~0014*.patch` 全量扫描，21 个上游文件中**仅 3 个文件存在直接重叠**（`package.json`、`pnpm-lock.yaml`、`NOTICE`、`server/skill-burger/*`、`server/drivers/agents-workflow-tool.ts`、`skills/script-burgers/*` 在现有 14 专题中均未被修改）：

| 文件路径 | 重叠专题补丁 | 重叠特征与冲突等级 | 处理方式 |
| :--- | :--- | :--- | :--- |
| `server/index.ts` | `TOPIC-11` (`0011-desktop-packaging-and-wiring-integration.patch`, 111 hunks) | **低冲突（行号漂移，语义无交集）**：PR `#8736` 修改点对应 `v0.1.181` L385（`skills.ts` 导入）与 L11927（`createSkillBurgerRuns` 接线）。`0011` 未改这两处，但此前 hunk 使 L11927 漂移约 `+785` 行 | 在应用 `TOPIC-01~14` 后的基线树上重基插入；同步按 §4 接入 `context_scope` 与权限校验 |
| `server/drivers/agents-catalog-goldens/full.tools-list.json` | `TOPIC-07` (`0007-prompt-prefix-split-and-session-pool.patch`, 9 hunks) | **中冲突（同文件异块 + 联动刷新）**：`0007` 改了批量工具原语（未改 `run_workflow`），PR `#8736` 仅改 `run_workflow.description`（`+65 B`） | 在 `TOPIC-07` 之上重跑 `UPDATE_AGENTS_CATALOG_GOLDENS=1`，同步更新 `bridged.tools-list.json`、`bridged.profiles.json`、`antigravity-cli.tools-list.json` |
| `server/drivers/agents-catalog-goldens/profiles.json` | `TOPIC-07` (`0007`, 33 hunks) | **中冲突（同位 `bytes`/`sha256` 必冲）**：所有含 `run_workflow` 的 profile `bytes` 均 `+65 B` 且 `sha256` 重算 | 随 golden 再生统一更新；实测 `+65 B` 远低于 `agents-catalog-wire.test.ts` `±2%`（约 `1,280 B`）预算容差，且须复跑 `server/tool-list-budget.test.ts` 验证 `ANTIGRAVITY_CLI_TOOL_BUDGET = 55,000 B` 拟合通过 |

### 3.2 `v0.1.181 → v0.1.198` 上游漂移导致的 4 处必改硬断层

| # | 断层位置 | `v0.1.181`（`4556df2`）现状 | PR `#8736`（`v0.1.198`）假设 | 裸移后果 | 最小化适配方案 |
| :-: | :--- | :--- | :--- | :--- | :--- |
| **D1** | `server/skill-burger/script/run.ts` vs `runner.ts` / `executors.ts` | `StepExecutors.browser` 签名为 `(input: { url: string; signal: AbortSignal })`，固定走本地 `/api/internal/browser/mcp` | `run.ts` L180 传入 `deps.exec.browser({ url, where: input.where === "vm" ? "vm" : "browser", signal })` | **`tsc` 编译报错**（多余属性 `where`） | 若不引入云机浏览器分流：在 `run.ts` 中对 `input.where === "vm"` 显式返回 `{ ok: false, error: "browser step on vm is not available on this baseline" }`，否则调用 `deps.exec.browser({ url, signal })`；同步适配 `fake-executors.ts` |
| **D2** | `server/skill-burger/runs.ts` | 156 行，无 `desk` 字段与 `action` 事件回调 | 166 行，`runDeps` 含 `desk` 上下文 | `git apply` 第 2 hunk 上下文不匹配 | 按 `v0.1.181` `runs.ts` 重写 3 处插入点（`script/*` 完全不依赖 `desk`） |
| **D3** | 热更新分发链路（`build-local-update.sh` + `desktop-server-entry.mjs`） | 热更新仅打包并验签 `ui/` + `server/`；运行态 `OMB_SKILLS_DIR` 仍指向 `.app/Contents/Resources/skills/`（只读、零重签不可改） | 默认整包构建包含 `skills/script-burgers/` | **零重签热更后线上找不到 `script-burgers` 内置技能**，`run_workflow` 描述中的 `"see script-burgers"` 悬空 | 见 §5 决策点 #1：推荐扩展热更新包可选 `skills/` 子目录（带 SHA-256 验签）并在 `desktop-server-entry.mjs` 覆写 `OMB_SKILLS_DIR`（可同时释放 `openmausbot-docs` / `data-dashboards` 两份内置 `manifest.json` 净化收益） |
| **D4** | 离线/CoW 构建依赖（`build-local-update.sh`） | 通过 APFS CoW 直接复制 `$SANDBOX_SRC/node_modules`，构建过程不执行 `pnpm install` | `package.json` 新增 `psychoscript@0.12.0` | `tsc` / `bundle-server.mjs` 报找不到模块 `psychoscript` | `scripts/bundle-server.mjs` 实测启用 `bundle: true`（会将 `psychoscript` + `acorn` 内联进 `dist-server/index.js`，**无需动线上 `.app/node_modules`**）；仅需在 `sandbox-src` 执行一次 `pnpm install` 安装依赖并纳入 `package.json` / `pnpm-lock.yaml` |

> **正向核实**：`v0.1.181` 的 `server/skills.ts` 已导出 `enabledSkillFile`（签名与 PR `#8736` 一致）；`server/skill-burger/runner.ts` 已导出 `argEnv`、`ExecResult`、`StepExecutors`（`shell`/`app`/`file` 三项签名完全一致）、`RunEnvelope`；`server/drivers/agents-workflow-tool.ts` 与 PR `#8736` 基线 0 行差异。

---

## 四、与现有技能治理体系的契约对齐与安全/注入风险评估

现行线上基线（`TOPIC-07` + `TOPIC-11` + `0079` 技能治理台账）已确立四项核心治理不变量：① 主入口 `SKILL.md <= 2,500 B` 纯方法核与 `references/` 局部语境分离；② 运行时 `context_scope`（`cwd_prefixes`/`rooms`/`task_modes`/`contrasts`）拉回过滤；③ `skill-review` 自动提炼必经审批卡（`appendSkillRequestCard`）与硬门禁 `validateAutoLearnedSkillFiles`；④ 甄技四道隔离沙箱门禁（防挟持负例、按需正例、端到端真实行动轨迹、运行态纯洁度回读）。

对照 PR `#8736` 逐行审计，识别出 **6 项必须前置对齐的治理与安全风险**：

### 4.1 六大安全、权限与治理风险矩阵

| 风险 ID | 等级 | 触发位置与根因（已源码核实） | 危害后果 | 契约对齐与加固方案 |
| :-: | :-: | :--- | :--- | :--- |
| **R1 · `context_scope` 拉回绕过** | **高** | `server/index.ts` 中 `scripts` 查找仅调用 `enabledSkillFile(bot.id, name, assignedSkills)`，**未传 `turnContext` 也未校验 `matchesSkillContextScope`** | 已被 `TOPIC-07` 通过 `cwd_prefixes`/`rooms`/`contrasts` 隔离在当前回合之外的脚本技能，仍可被按名直接调用执行 | 扩展 `ScriptLookup` 签名为 `(botId, name, threadId)`，在 `server/index.ts` 调用 `skillsHost.resolveTurnContext(...)` 校验 `parseSkillContextScope` + `matchesSkillContextScope`，不匹配时返回明确 422 语境拒止提示 |
| **R2 · 共享库/导入技能成为未审脚本执行面** | **高** | `enabledSkillFiles` 通过 `resolveBotSkills` 同时解析 **private 私有技能 + library 共享库技能**；导入扫描 `scanSkillText` 仅覆盖 prompt 文本模式，未审查 JS 逻辑与 `step.shell` 构造 | 外部导入或共享库中混入 `references/script.md` 时，无需逐 Bot 人工审批卡即可被 `run_workflow` 执行 | **默认仅允许 `private` 私有技能（`manifest[name]` 命中且哈希自洽）执行脚本**；共享库/导入技能需显式开关或经甄技沙箱审计签名后才放行（见决策点 #2） |
| **R3 · 非 Full Access / 只读模式下 `MUTATE` 权限穿透** | **高** | 核实 `v0.1.181` `executors.ts` 与 `server/index.ts`：`step.shell` 直接 `spawnCli("/bin/sh", ["-c", command], { box }, "bot")`，`step.file` 直接 `writeFileSync`；`skillBurgerRuns.routesFor` **未校验当前 Bot/线程的 `approvalLevel`**（上游仅依赖写技能时曾过审批卡，且 Full Access 下 `appliesDirectly` 免卡片直接生效） | 在非 Full Access（`ask`/只读）模式或降权委派线程中调用脚本，其 `step.shell` 与 `step.file` 会绕过运行时写守卫直接修改磁盘或执行命令，违反「非 Full Access/只读严禁任何 MUTATE」红线 | 在 `runs.ts` / `script/run.ts` 接入当前回合权限级别：`read-only` 模式下直接拒止脚本启动（或拦截 `step.shell`/`step.file` 与写类 `step.app`）；`ask`/非本人直接指令（如跨 Bot 委派）下限制脚本写副作用或强制人工确认 |
| **R4 · `skill-review` 自动提炼路径可写出 `references/script.md`** | **中** | `TOPIC-07` 中 `server/skill-review.ts` 的 `SAFE_REFERENCE_PATH = /^references\/[a-z0-9][a-z0-9._-]{0,63}\.md$/i` **匹配 `references/script.md`**。虽 `TOPIC-11` 已将其收归为需审批卡，但自动复盘不应产出可执行脚本 | 后台自动复盘可能借 `references/script.md` 提议未授权可执行代码，模糊「经验沉淀」与「程序编写」边界 | 在 `server/skill-review.ts` 的 `parseReviewReferences` 中显式拒绝保留路径 `references/script.md`（大小写不敏感）；同时确认 `stageSkillWrite` 的 `validateAutoLearnedSkillFiles` 仅作用于 `isAutomaticReviewSkillSource`，**不会误伤人工 `skill_manage` 编写的脚本** |
| **R5 · 运行时参数与注入微缺口（4 处具体代码瑕疵）** | **中** | ① `script/run.ts` L122：`Number(options.timeoutMs) \|\| stepTimeout` **无上限钳制**，脚本传超大 `timeoutMs` 可绕过 60s 单步超时；<br>② `script/run.ts` + `executors.ts`：`step.shell` 走 `/bin/sh -c` 字符串拼接，且 `runInBox` 的 `resolvePath(context.cwd, input.cwd)` **未禁止 `cwd` 逃逸出 `context.cwd`**（与 `step.file` 的 `realpathSync` 禁逃逸不一致）；<br>③ `script/burger.ts`：`ask.ai.prompt` 由脚本自由拼接且无数据边界包裹，若脚本将外部邮件/网页正文拼入 `prompt` 而非 `input`，将造成间接 Prompt 注入；<br>④ `script/skill.ts`：`lstatSync` 仅检查 `references/script.md`，未检查父目录 `references/` 本身是否为符号链接 | 单步超时失效、工作目录逃逸、间接 shell/prompt 注入、符号链接目录绕过 | ① 钳制 `timeoutMs`：`Math.min(Math.max(1_000, Number(options.timeoutMs) \|\| stepTimeout), SCRIPT_STEP_TIMEOUT_MS)`；<br>② 在 `run.ts` 的 `step.shell` 入口对 `input.cwd` 做 `realpathSync` 含于 `context.cwd` 校验；<br>③ 对 `ask.ai.prompt` 施加上限截断（如 `2,000` 字符）并经 `redactSecretsInText`，在 `script-burgers` 文档强制要求外部数据一律放 `input`（绝不拼进 `prompt` 或 `command`）；<br>④ `skill.ts` 先用 `lstatSync` 确认 `references/` 为真实目录（非 symlink）再读 `script.md` |
| **R6 · `skills/script-burgers` 触发词污染与四道门禁对齐** | **中** | 上游 `skills/script-burgers/manifest.json` 含 12 条宽泛英文词，包括 `"loop over"`、`"automate this"`、`"for each item"`、`"for each message"`、`"for each row"`、`"skill burger"`；每次误注将凭空灌入 `4,292 B` `SKILL.md` | 在代码重构、数据处理、文档批处理或讨论 Skill Burger 架构的日常回合频繁误注，重演 `openmausbot-docs` / `data-dashboards` 治理前的上下文膨胀 | ① 收窄 `triggerTerms`（剔除过宽词 `"loop over"`、`"for each item"`、`"for each row"`、`"automate this"` 等，保留明确意图短语并补精确中文触发词如 `"脚本技能汉堡"`、`"写成脚本技能"`、`"保存为脚本技能"`）；<br>② 将 `skills/script-burgers/SKILL.md` 精简对齐方法/内容分离（正文聚焦 API 契约、安全编码守则——禁用字符串拼命令/外部数据放 `input`/无 `/Users/<name>/` 路径——尽量压缩至 `<= 2.5 KB` 或拆示例到 `references/`）；<br>③ 交甄技走齐四道沙箱门禁再放行 |

### 4.2 与「甄技」四道隔离沙箱门禁的对接方案

回移合入候选热更新前，须与 `甄技` 联跑四道验收门禁（延续 `06-甄技-技能语境化重构与白名单门禁收验.md` 标准）：

1. **门禁一 · 防挟持负例回放**：将净化后的 `skills/script-burgers/manifest.json` 投入现行 884 真实历史回合回放语料 + 新增 5 组近似负例（含 `"loop over array"`、`"for each item in list"`、`"讨论 Skill Burger 补丁"`、`"批量自动化巡检讨论"`、跨 Bot 委派信封），要求误触发 `0/5` 且历史语料误注 `< 0.5%`。
2. **门禁二 · 按需命中正例与单测回归**：中英文正例（如 `"write a script burger for unread emails"`、`"把这个重复流程写成脚本技能"`、`"save this as a script skill"`）100% 精准挂载；既有 `skill-library.test.ts`、`skill-contextualization.test.ts`、`agents-catalog-wire.test.ts`、`agents-bridge-wire.test.ts`、`tool-list-budget.test.ts` 全绿。
3. **门禁三 · 端到端真实轨迹实跑**：在隔离沙箱用 `skill_manage` 写入含 `context_scope` + `references/script.md` 的测试技能，实跑完整多步轨迹：
   - 正常路径：`run_workflow` 启动 → `step.file` / `step.shell` → `ask.decide` 暂停（验证 `.run` HMAC 封印文件落盘）→ 非法选项被拒且 `resumeToken` 保持有效 → 合法选项恢复完成且前序步骤零重复；
   - 安全红线路径：跨 `context_scope` 拒止、导入库脚本拦截（如采用默认策略）、只读/非 Full Access 下 `step.shell`/`step.file` 拒止、篡改 `.run` 字节拒止、跨 `botId` 偷渡恢复拒止、篡改时钟漂移触发 `ReplayDiverged` 熔断、超时与 4 MiB 快照超限终止。
4. **门禁四 · 运行态纯洁度与热更链路回读**：核验 `build-local-update.sh` 产出的 `dist-server/index.js` 已内联 `psychoscript`（无 `node_modules` 运行期外部依赖）、`skills/script-burgers`（按决策点 #1）在线上进程可实际加载、无新增遗留未清理测试状态。

---

## 五、最小化移植改动清单与关键决策点

### 5.1 最小化移植分层与专题落位建议（供 `拓维` 定锚）

鉴于现行 14 专题采用严格正交拓扑（`OVERLAPS = 0`），建议 **新建独立专题 `TOPIC-15`（`0015-script-skill-burgers.patch`）** 承载零重叠新增与核心实现，并按正交边界将 3 处既有文件更新分别收口或以 `TOPIC-15` 依赖 `TOPIC-07` + `TOPIC-11` 方式线性叠加（具体以 `拓维` 正交台账规程为准）：

| 层次 | 涉及文件 | 改动摘要 | 归属建议 |
| :--- | :--- | :--- | :--- |
| **L1 · 依赖与许可** | `package.json`, `pnpm-lock.yaml`, `NOTICE`, `third_party/psychoscript/{psychoscript,acorn}-LICENSE.txt` | 引入 `psychoscript@0.12.0`（MIT），同步在 `sandbox-src` 刷新 `node_modules` | `TOPIC-15`（新增，0 重叠） |
| **L2 · 脚本执行内核** | `server/skill-burger/script/{skill,run,burger,state,fake-executors,resume-child}.ts`, `README.md`, `{run,burger}.test.ts` | 移植上游 10 文件 + 落地 **D1**（`browser` 签名适配）与 **R5**（`timeoutMs` 钳制、`cwd` 防逃逸、`references/` symlink 校验、`ask.prompt` 脱敏截断）+ **R3**（只读/非 Full Access 写拦截） | `TOPIC-15`（新增，0 重叠） |
| **L3 · Burger 路由与宿主接线** | `server/skill-burger/runs.ts`, `server/index.ts`, `server/skill-review.ts` | ① `runs.ts` 按 `v0.1.181` 上下文接入 `ScriptLookup` 与 `/run`、`/resume`；<br>② `server/index.ts` 注入带 `context_scope`（**R1**）+ `private` 源限制（**R2**）+ 权限级别传递（**R3**）的 `scripts` 回调；<br>③ `server/skill-review.ts` 禁写 `references/script.md`（**R4**） | `runs.ts` 归 `TOPIC-15`；`server/index.ts` 与 `TOPIC-11` 重基协调；`skill-review.ts` 与 `TOPIC-07` 重基协调 |
| **L4 · 工具定义与 Golden** | `server/drivers/agents-workflow-tool.ts`, `server/drivers/agents-catalog-goldens/{full.tools-list,profiles,bridged.tools-list,bridged.profiles,antigravity-cli.tools-list}.json` | 更新 `run_workflow` 描述（`+65 B`），在 `TOPIC-07` 之上统一再生全套 5 份 golden 并通过 `agents-catalog-wire.test.ts` / `agents-bridge-wire.test.ts` / `tool-list-budget.test.ts` | `agents-workflow-tool.ts` 归 `TOPIC-15`；goldens 归 `TOPIC-07` 或由 `TOPIC-15` 依赖 `TOPIC-07` 更新 |
| **L5 · 内置引导技能与热更分发** | `skills/script-burgers/{SKILL.md,manifest.json}` + （若选方案 1A）`patchset/scripts/build-local-update.sh`, `scripts/desktop-server-entry.mjs`, `patchset/scripts/apply-local-update.py` | 净化 `triggerTerms` 与 `SKILL.md` 安全编码约束（**R6**），并落实热更 `skills/` 分发机制（**D3**） | `skills/script-burgers/*` 归 `TOPIC-15`；热更脚本调整归 `TOPIC-06` / 独立运维脚本变更 |
| **L6 · 门禁测试登记** | `patchset/scripts/build-local-update.sh`（`TEST_FILES` 列表） | 显式纳入 `server/skill-burger/script/run.test.ts`、`burger.test.ts` 与新增安全/语境化回归单测（`skill-burger-script-security.test.ts`） | 随 `TOPIC-15` 登记 |

### 5.2 待 `拓维` / `陵` 拍板的 5 项关键决策点

| # | 决策议题 | 可选方案 | 推荐默认（枢接建议） |
| :-: | :--- | :--- | :--- |
| **1** | **零重签热更新如何分发 `skills/script-burgers/`（D3）** | **A.** 扩展 `build-local-update.sh` 与 `desktop-server-entry.mjs` 支持可选 `skills/` 目录（带全量文件 SHA-256 验签）并在热更启动时覆写 `OMB_SKILLS_DIR`；<br>**B.** 暂不改热更器，将 `script-burgers` 先作为内置回退文案或通过 `skills-library` 投放，待下次整包发版再合入 `.app/Resources/skills/` | **选 A**（一次性彻底打通内置技能热更，同时让此前 `TOPIC-07` 已完成的 `openmausbot-docs` / `data-dashboards` 两份净化 `manifest.json` 在零重签热更下真正生效） |
| **2** | **是否允许共享库 / `imported-skills` 携带并执行 `references/script.md`（R2）** | **A.** 默认仅允许本 Bot 已审 `private` 技能执行脚本，共享库/导入技能直接拒绝（返明确提示）；<br>**B.** 允许共享库中带显式 `scriptVerified: true` 本地审核标记的技能执行 | **选 A 起步**，后续确有团队共享脚本需求再增量引入 B 的审核签名机制 |
| **3** | **非 Full Access / 只读模式下脚本执行策略（R3）** | **A.** 只读/非 Full Access 模式下直接拦截 `step.shell`、`step.file` 与写类 `step.app`（仅允许纯只读 `step.app` / `step.browser` / `ask.*`）；<br>**B.** 非 Full Access 模式直接禁止运行含 `step.shell`/`step.file` 的脚本，要求切回 Full Access 或由人工审批 | **选 A**（严格守住「非 Full Access / 只读模式零持久化改动」红线，同时不误伤纯只读抓取汇总脚本） |
| **4** | **`step.browser` 的 `where: "vm"` 参数兼容策略（D1）** | **A.** 在 `v0.1.181` 上最小化适配：不改 `executors.ts`，`where === "vm"` 时返回明确错误提示，本地 `browser` 正常工作；<br>**B.** 额外从 `v0.1.198` 顺带摘移 `executors.ts` 的云机浏览器路由与 `StepExecutors.browser` 扩展签名 | **选 A**（保持 `v0.1.181` 现有 `executors.ts` 零侵入，避免连带拉入 `desk` / `computer-step` 链条） |
| **5** | **`skills/script-burgers/SKILL.md` 体积形态（R6）** | **A.** 精简至 `<= 2.5 KB` 方法核（含安全编码铁律与最精简 API 表）+ 将长示例拆至 `references/examples.md`；<br>**B.** 保留上游 `4.3 KB` 单文件（因属按需触发的内置技能，非 `auto-learned`），仅净化 `manifest.json` 触发词并补入安全守则 | **选 A**（与全队 `<= 2.5 KB` 语境化规范高度一致，按需挂载时也能少占 `~1.8 KB` 窗口） |

---

## 六、本波勘察已验证项与未验证边界

- **已源码级核实**：
  - 上游 PR `#8736` 全部 21 个文件的完整元信息、diff 与核心实现（`skill.ts`、`run.ts`、`burger.ts`、`state.ts`、`runs.ts`、`server/index.ts`、`agents-workflow-tool.ts`、`skills/script-burgers/*`）；
  - `v0.1.181`（`4556df2`）真实基线文件（`server/skill-burger/{runs,runner,executors,turn-host,routes}.ts`、`server/drivers/agents-workflow-tool.ts`、`server/skills.ts`、`server/index.ts`、`scripts/bundle-server.mjs`、`package.json`、`NOTICE`）；
  - 现行 14 专题正交补丁集（`~/.openmausbot/remote-sync/openmausbot-plugin-system/patchset/patches/0001~0014*.patch`、`manifest.json`、`records/0079-*`、`scripts/build-local-update.sh`）的全量文件重叠与 hunk 交叉比对；
  - 现行技能语境化治理标准与四道沙箱门禁验收规范（`docs/20`、`docs/speed-diagnosis/06-甄技`）。
- **尚未在运行时实测（须待定锚实施阶段验证）**：
  - 未执行 `pnpm install psychoscript@0.12.0`、`esbuild` 打包产物实测（确认 `psychoscript` + `acorn` 在 `scripts/bundle-server.mjs` 的 `minifySyntax`/`lineLimit: 500` 及 Electron Node 运行时无 CJS/ESM 动态加载兼容问题）；
  - 未在隔离沙箱实跑 `run.test.ts` / `burger.test.ts` 及再生后的 `agents-catalog-wire.test.ts` / `tool-list-budget.test.ts`；
  - 未执行 `skills/script-burgers/manifest.json` 在 884 真实回合回放语料上的误注率实测（待确定触发词清单后联同 `甄技` 执行）。
