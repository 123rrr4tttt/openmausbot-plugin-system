# 技能与工具体系优化 × `openmausbot-patches` 现行补丁基线只读对齐报告

- **编制角色**：合契（OpenMausBot 插件契约与补丁收验专员）
- **编制日期**：2026-12-02 03:35（Asia/Shanghai）
- **工作边界**：100% 严格只读核查与契约对齐（未修改任何源码、补丁包、`/Applications/OpenMausBot.app` 或 `~/.openmausbot/` 线上配置）
- **核查依据（只读）**：
  - `openmausbot-patches/manifest.json`、`patch-intents.json`、`docs/RUNTIME_REPLAY_REVIEW_SOP.md`
  - `~/.openmausbot/local-updates/active.json`、`reload-status.json`、`topic-audit-queue.json`
  - 枢接工具协议取证报告：`2026-12-02-optimization-design-shujie.md`
  - 甄技技能治理提案：`2026-12-02-技能治理与行为优化面设计提案.md`

---

## 一、核心定论（Answer First）

1. **线上运行态与台账存在三层脱节**：
   - `reload-status.json` 显示当前线上实际运行为 **`v0.1.181-hotupdate-052`**，`active.json` 已指向 **`v0.1.181-hotupdate-053`**（待排空重载生效）；
   - `topic-audit-queue.json` 仍停留在 **`v0.1.181-hotupdate-043`**（`updatedAt: 2026-11-30T02:47:55+08:00`），且 `stagedRelease` 仍残留 `v0.1.181-hotupdate-045`；
   - `patch-intents.json` 的 `releaseDeltas` 缺失 **`hotupdate-045 ~ 053`** 的增量意图登记，导致 `045 ~ 053` 缺乏机器可校验的设计意图基线。
2. **技能与工具侧现存补丁（`045 ~ 053`）分化明显**：
   - **已生效且稳态**：`TOPIC-07`（`hotupdate-038 / 046` 私有技能 `<=2.5KB` 瘦身、`parseSkillContextScope` 运行态拉回、内置技能信封防挟持清零）；
   - **已部署但未达设计意图 / 存在契约缺口**：`TOPIC-05`（`hotupdate-045 / 046`）虽已合入，但因 `SERVER_PREFIXES` 遗漏 `mcp_agents_`、5s MCP 预加载超时丢服、`PROTECTED_TOOLS` 仅 6 项、以及 `loop-guard` 80 字符截断哈希误报，导致近 48h 仍出现 23 次 `unknown tool` 与 178 条 `Same call repeated` 假红错；
   - **新暴露的宿主/协议缺口**：`skill-review` v2 因 `skillReviewSteps=100` 空转且代码层直写绕过隔离门禁、13/46 Bot 缺失白名单模板自动继承、`propose_model` 跨引擎推理槽位（`effort` vs `variant`）无结构化声明。
3. **本轮技能与工具体系优化全部可精准挂回 `TOPIC-05`、`TOPIC-07`、`TOPIC-10`、`TOPIC-11`**，无需另起炉灶，且必须补齐 `patch-intents.json` 强登记、`topic-audit-queue` 推进校验与「正反例路由 + 隔离沙箱真实行为对照」三道门禁。

---

## 二、现状复盘：`hotupdate-045 ~ 053` 技能与工具相关补丁核查

> 注：按任务边界，本节仅核查涉及工具协议、工具预算/结果裁剪、执行护栏、`skill-review` 与技能白名单加载的改动；`hotupdate-048 ~ 053` 中纯 UI/文件树/分屏/视口/宿主内存项（`TOPIC-02/03/04`）不在此展开。

| 补丁批次 | 关联专题 | 涉及技能/工具内容 | 当前状态 | 核查结论与根因 |
| :--- | :--- | :--- | :--- | :--- |
| **`hotupdate-045` / `046`** | `TOPIC-05` | 跨引擎工具预算、核心协作工具保底、循环守卫去误报 | **已合入运行态，但未完全达标（`needs_fix`）** | 1. `agents-bridge.ts` `SERVER_PREFIXES` 遗漏 `mcp_agents_`，导致 Antigravity 路径双向映射盲区；<br>2. `PROTECTED_TOOLS` 仅 6 项，55 KB 预算下挂载桌面 59 工具仍挤压 `coordinate_bots` 等核心工具；<br>3. `loop-guard` 仍以 80 字符截断 `title`/`summary` 为键且 `permission + item.started` 双计，48h 产生 178 条误报。 |
| **`hotupdate-045` / `046` / `047`** | `TOPIC-07` | 技能语境化、`parseSkillContextScope`、前缀缓存 18 锚点 | **部分生效（私有技能稳态达标，自动提炼与白名单存在断层）** | 1. 26 项私有技能 `<=2,560 B`、内置技能误注入 `0` 次、`context_scope` 已在役；<br>2. `skill-review` v2 因 `skillReviewSteps=100` 3 天 0 触发，且源码层仍直写生效、不支持双文件写回；<br>3. 13 位新/调岗 Bot 无白名单模板自动继承，且 10 项旧直目录影子文件未清理。 |
| **`hotupdate-048`** | `TOPIC-11` | 桌面壳集成与服务端总接线 | **已生效** | 仅承担接线，未覆盖新增的 `skill-review` `stageOnly` 与部门白名单模板接线。 |
| **`hotupdate-049 ~ 053`** | `TOPIC-02/03/04` | 前端文件树、分屏导航、视口与并发降载 | **无技能/工具协议改动** | `052` 在役、`053` 已写入 `active.json` 待排空重载；与本轮技能/工具契约无直接冲突，但 `topic-audit-queue.json` 未随 `045~053` 推进。 |

### 应清理/退役的旧逻辑清单
1. **`loop-guard` 截断展示串键与 `ok: false` 伪错**：废弃 `callKey(event.tool, event.summary)`（80 字符截断），废弃 `request.opened(permission)` 对 `repeats` 的重复计数，废弃将观察提示写为 `ok: false` 工具报错。
2. **硬编码裸工具名与手工前缀数组**：退役 `agents-bridge.ts` 中手工维护的 `SERVER_PREFIXES` 常量数组及提示词/信封中的裸名硬编码，统一收口到双向投影表。
3. **`skill-review` 直写通道与单文件限制**：退役自动提炼触发后直接调用 `applyOwnStagedSkill` 覆写现役技能的直写路径，退役仅支持单文件 `SKILL.md` 的写入 Schema。
4. **旧直目录影子文件**：清理已迁移至 `.revisions/<storageRevision>` 的 10 项 `workspaces/<botId>/skills/<name>/SKILL.md` 遗留旧壳。

---

## 三、精准挂回 `TOPIC-01 ~ TOPIC-11` 映射表

本轮**技能与工具体系优化**全部挂回现有正交专题，不新增 `TOPIC-12+`：

| 优化条目 | 挂回专题 | 涉及文件边界（隔离仓 `openmausbot-src/`） | 与现存补丁的依赖 / 冲突关系 |
| :--- | :---: | :--- | :--- |
| **1. 跨引擎 `mcp_agents_` 命名投影（`EngineToolProjection` + Prompt Binder）** | **`TOPIC-05`** | 新增 `server/tool-projection.ts`；改造 `server/drivers/agents-bridge.ts`、`agents-bridge-names.ts`、`shared/tool-surface.ts`、`shared/outbound.ts`、`runtime/envelope.ts`、`host/linked-roster.ts`、`host/teammate-prompts.ts`、`drivers/agents-call.ts` | **依赖 `PATCH-003`**：严守 `L_MCP_HOST` 五段管线顺序，不重写/分叉 `mcp-tool-schema.ts`。无跨专题冲突。 |
| **2. 55 KB 预算 Tier-0 保底与 MCP 预加载就绪门禁** | **`TOPIC-05`** | `server/tool-list-budget.ts`、`server/drivers/session-tool-budget.ts`、`server/drivers/antigravity-acp.ts`、`server/drivers/own-mcp-http.ts` | **增强 `PATCH-003 / 038 / 045`**：在 Strict Schema 净化后、CLI 裁剪前执行 Tier-0 扣留；在 `session/prompt` 前拦截半残 MCP 会话。 |
| **3. `propose_model` 跨引擎能力契约与结构化自愈** | **`TOPIC-05`** | `server/index.ts`（`checkedModelSelection`）、`server/drivers/agents-call.ts`（`list_models` / `propose_model`） | **无冲突**：补齐 `effort` vs `variant` 声明与纠偏提示，严守零静默降档红线。 |
| **4. 执行护栏 SHA-256 指纹与三态演化（`ProgressAwareLoopGuard`）** | **`TOPIC-05`** | 新增 `server/call-fingerprint.ts`；重构 `server/host/loop-guard.ts`、`server/repeat-detector.ts`、`server/drivers/acp/core.ts`、`server/contracts.ts` | **替代 `PATCH-045` 局部修补**：彻底解耦展示 `title` 与规范化 `callFingerprint`，`turn.started` 对称清零。 |
| **5. `skill-review` 强制 `stageOnly` 双文件写回与信号驱动阈值** | **`TOPIC-07`** | `server/index.ts`（`stageSkillWrite` / `skill-review` 回调）、`~/.openmausbot/config.json`（`skillReviewSteps` 软下限） | **修正 `TOPIC-07` 现行实现**：保留 `parseSkillContextScope`（`052` 在役），补齐双文件写回（`SKILL.md <=2.5KB` + `references/`）与 `staged.json` 强制暂存。 |
| **6. 建 Bot / 换部门自动继承部门默认白名单模板** | **`TOPIC-07`**<br>（接线归 `TOPIC-11`） | `server/index.ts`（Bot 创建/部门变更路由）、新增/读取 `department-skill-templates.json` | **与 `TOPIC-07` 技能治理闭环协同**：消除 13 位新/调岗 Bot 裸奔 64 项导入技能的制度漏洞。 |
| **7. `memory_update` 原子擦除规范化（禁止 `~~` 残留）** | **`TOPIC-10`** | `server/drivers/agents-call.ts`（`memory_update` 工具实现） | **增强 `PATCH-042 / 043`**：与 `T10-MEMORY-HYGIENE` 设计意图完全对齐。 |

*(注：`TOPIC-01` UI 排版、`TOPIC-02` 文件树 IDE、`TOPIC-03` 分屏导航、`TOPIC-04` 视口引擎、`TOPIC-06` 热更排空、`TOPIC-08` 影子 Git 池、`TOPIC-09` 上下文支撑域在本轮技能与工具优化中均保持正交不动。)*

---

## 四、补丁流水线最小门禁补齐要求

针对后续工具与技能补丁落地，建议在现有 `RUNTIME_REPLAY_REVIEW_SOP.md` 基础上补齐以下三项硬门禁（缺一不可）：

1. **`patch-intents.json` 强登记门禁**：
   - 任何涉及 `TOPIC-05` / `TOPIC-07` / `TOPIC-10` / `TOPIC-11` 的热更包构建前，必须在 `patch-intents.json` 的 `releaseDeltas` 中登记对应 `hotupdate-054+` 的增量 `designIntents` 与可机检 `check` 标识；未登记禁止通过 `build-local-update.sh` 签发。
2. **`topic-audit-queue.json` 同步推进校验**：
   - 每次热更排空生效后（`reload-status.json.runningReleaseId` 变更），收验脚本须校验 `topic-audit-queue.json` 的 `runningReleaseId` 已同步推进至当前运行版本，并将受影响专题（如 `TOPIC-05`、`TOPIC-07`）状态重置为 `active_watch` 重新起算浸泡时间，消除当前停留在 `043` 的台账漂移。
3. **「正反例路由 + 隔离沙箱真实行为对照」嵌入式收验门禁**：
   - **静态与单测**：`oxlint --deny-warnings` 0 告警、`pnpm typecheck` 0 错误、新增 `tool-projection.test.ts` / `call-fingerprint.test.ts` / `loop-guard.test.ts`（正例 100% 拦截 + 反例 0 误报）全绿；
   - **隔离沙箱实跑对照（端口 `18799`，独立 `sandbox-data/`）**：
     - **工具侧**：Antigravity 挂载 59 桌面工具下连续调用 `coordinate_bots` / `propose_profile` 零 `unknown tool`；深目录（>100 字符）分块 `edit_file` 零 `Same call repeated` 误报；故意死循环第 5 次准确 `steer`；
     - **技能侧**：13 位 Bot 白名单零噪音误挂；工作台单模态任务技能读取 `<= 8 KB`；`skill-review` 触发后严格落入 `staged.json`（现役 `skills.json` 零直写）且自动产出 `SKILL.md <= 2.5KB` + `references/`。
