# OpenMausBot 隔离版修改实装到正式运行版 · 标准操作规范 (Release Promotion SOP)

> **适用范围**：将已在长期隔离测试沙盒（`openmausbot-sandbox/`）中通过验收的本地补丁集（`PATCH-001`…`PATCH-00N`），安全、可复现、可原子回退地实装到本机运行版 `/Applications/OpenMausBot.app`。  
> **维护负责人**：拓维（OpenMausBot 核心演进与拓展架构负责人 · 后勤）  
> **关联台账**：[PATCHSET_LEDGER.md](../../PATCHSET_LEDGER.md) · [manifest.json](../manifest.json)

---

## 一、核心原则与五条红线

1. **绝不直接打包沙盒源码目录**：`openmausbot-sandbox/sandbox-src/` 含有沙盒专用热更新垫片（如 `OMB_SANDBOX_EMBEDDED_SERVER`、`OMB_PORT`、`CUA_HOST_BUNDLE_ID`、隔离日志路径等）。正式实装**必须**从官方纯净基准 tag（当前 `v0.1.181`，commit `4556df2`）拉出全新临时构建树，严格按 `manifest.json` 顺序与 SHA-256 校验重放已批准补丁。
2. **绝不原地修改正在运行的 `.app`**：严禁向运行中的 `/Applications/OpenMausBot.app/Contents/Resources/` 直接覆盖文件（会导致 macOS 签名失效/进程崩溃/半写入损坏）。必须先在同卷暂存目录完整构建与签名校验，退出主程序后通过 macOS 内核原语 `renamex_np(..., RENAME_SWAP)` **整包原子交换**。
3. **绝不直接触碰正式用户数据目录 `~/.openmausbot`**：实装全程不改写 `~/.openmausbot` 内的聊天库、配置与凭证；切换前仅做只读安全快照用于极端情况下的应急回退。
4. **双层回退保障，永久保留官方纯净包**：
   - **Tier-1（回退上一运行版）**：切换时用 APFS 写时复制（`cp -cR`，几乎零额外空间）保留被换下的上一版 `/Applications/OpenMausBot.app`，秒级退回至刚替换前的定制状态；
   - **Tier-2（恢复官方原签版）**：永久只读保留原开发者签名（`TeamIdentifier=993D98NH4J`）的官方 `0.1.181` 备份，任何时候都能一键恢复官方版以执行应用内自动升级。
5. **变更分级与门禁签发**：所有候选包必须通过静态检查、测试、双端打包、签名深检及隔离启动冒烟，并签发不可篡改的 `verified-candidate.json`（含 `CDHash` 与全部补丁 SHA-256）后，才允许进入人工切换步骤。

---

## 二、标准实装六阶段流程

```mermaid
flowchart LR
  S1["阶段 1: 准入冻结与补丁审计"] --> S2["阶段 2: 纯净基准重放与双端构建"]
  S2 --> S3["阶段 3: 候选包组装、签名与隔离冒烟"]
  S3 --> S4["阶段 4: 退出前数据只读快照"]
  S4 --> S5["阶段 5: ⌘Q 退出 + 原子交换实装"]
  S5 --> S6["阶段 6: 实机验收、观察与台账收口"]
  S6 -.->|"异常触发"| RB["原子回退 (Tier-1 上一版 / Tier-2 官方版)"]
```

### 阶段 1：准入冻结与补丁审计（Pre-Flight Gate）
在启动正式构建前，逐项核对以下条件：
- [ ] **沙盒验收通过**：目标补丁已在 `openmausbot-sandbox/` 完成实机功能与交互验收。
- [ ] **补丁纯净性**：所有待装补丁均已导出为独立 `.patch` 文件，登记于 `manifest.json` 与 `PATCHSET_LEDGER.md`，且每个 `.patch` 的 SHA-256 与清单一致；确认**不含**任何沙盒专用改动（`electron/main.mjs` 沙盒分支、`electron/cua.mjs` 沙盒束 ID 等）。
- [ ] **变更面分级**：
  - **L1（仅前端 UI / 后端 Server）**：仅替换 `Contents/Resources/ui` 与 `Contents/Resources/server`，不动 Electron 主壳与原生驱动；
  - **L2（涉及 Electron 主进程 / preload / 原生依赖）**：需额外核对 `app.asar` 打包产物与桌面主进程启动测试，由「合契」复核安全与契约边界。
- [ ] **目标基线确认**：记录当前 `/Applications/OpenMausBot.app` 的版本号、签名类型与 `CDHash`（当前运行中为 `PATCH-001` 临时签版，`CDHash=5be3023ba12183a63a65885d0b856e551c946d53`），核对官方 `0.1.181` 原始备份存在且通过 `TeamIdentifier=993D98NH4J` 校验。

### 阶段 2：纯净基准重放与隔离构建（Clean Reproducible Build）
在独立临时工作区（如 `openmausbot-patches/releases/<release-id>/build-src/`）执行：
1. 从官方基准 `v0.1.181`（`4556df2`）导出全新干净源码树（确保零残留改动）。
2. 调用 `openmausbot-patches/scripts/apply-patches.sh <build-src> --include-ready`（或指定本次实装的补丁白名单），校验全部补丁 SHA-256 并零冲突顺序应用。
3. 执行全套构建前门禁：
   ```bash
   pnpm exec oxlint --deny-warnings <changed-files>
   pnpm typecheck
   pnpm i18n:check
   pnpm exec vitest run <all-patchset-regression-suites>
   pnpm build
   pnpm build:server
   ```
4. 任何一项报错或告警立即中止，不生成候选包。

### 阶段 3：候选包组装、签名校验与打包后冒烟（Candidate Packaging & Smoke）
在 `openmausbot-patches/releases/<release-id>/` 内生成最终候选包（全程不触碰 `/Applications/OpenMausBot.app` 与 `~/.openmausbot`）：
1. **从官方纯净备份克隆底包**：使用 `cp -cR <official-0.1.181.app> <candidate-staging.app>`，只替换 `Contents/Resources/ui`（来自 `dist/`）与 `Contents/Resources/server`（来自 `dist-server/`）；如为 L2 改动则按官方 Electron 打包流程替换对应资源。
2. **清理扩展属性与深度重签**：
   ```bash
   xattr -cr <candidate.app>
   codesign --force --deep --sign - <candidate.app>
   codesign --verify --deep --strict <candidate.app>
   ```
   > **签名稳定性进阶选项（可选）**：ad-hoc 签名每次构建会产生新 `CDHash`，macOS 隐私授权（辅助功能/屏幕录制）会在每次换包后要求重新勾选。后续如进入高频实装阶段，可在钥匙串建立本机自签代码签名证书（固定名称与 Designated Requirement），换包时可减少 macOS TCC 权限反复失效。
3. **打包后三项隔离冒烟（替换前必须全部通过）**：
   - 官方打包后端冒烟：`smoke-packaged-server.mjs` 9/9 通过；
   - 临时空数据目录启动候选包内 `Contents/Resources/server/index.js`（随机临时端口，清除所有继承 `OMB_*` 变量），校验 `/api/health`、`loopbackMutationToken` 鉴权门禁、PATCH-003 工具预算压测以及 PATCH-002/004/005/006 文件树路由访问控制；
   - 记录候选包 `CDHash`、补丁列表与全部 `.patch` SHA-256，写入 `verified-candidate.json`。

### 阶段 4：切换前用户数据只读安全快照（Pre-Swap Data Safety Net）
在执行应用替换之前（推荐在完全退出运行版后、原子交换前自动执行）：
- 以**只读拷贝**将 `~/.openmausbot` 中的核心状态文件快照至隔离目录（权限严格 `0700` / `0600`，不写入日志、不外泄）：
  - `config.json`、`bots.json`、`default-bot.json`、`routines.json`、`app-triggers.json`
  - `messages.db`（退出主程序后 SQLite WAL 已落盘，确保数据库快照完整一致）
- 快照仅作极端异常下的恢复保险，**绝不**修改 `~/.openmausbot` 原目录。

### 阶段 5：完全退出 + 同卷原子交换实装（Atomic Promotion）
> **为何不能由运行中的机器人自行热覆盖？** 正在运行的 `/Applications/OpenMausBot.app` 及其子进程（包括当前对话依赖的宿主服务）都驻留在该应用包内。必须由用户主动 **⌘Q 完全退出**，再通过独立终端入口完成切换。

由标准化切换脚本（泛化升级版 `promote-desktop.py`，替代仅支持单次 `0001` 的旧 `swap-desktop.py`）执行以下步骤：
1. **零进程强检查**：检查 `ps` 确认无任何进程路径前缀为 `/Applications/OpenMausBot.app/`（若仍在运行，直接拒绝并提示按 `⌘Q` 退出；同时确认关闭中的隔离测试版不冲突）。
2. **三重验签**：
   - 验证官方 `0.1.181` 原始备份完好（`TeamIdentifier=993D98NH4J`）；
   - 验证当前 `/Applications/OpenMausBot.app` 合法（允许为官方原签版，或 `manifest.json` 登记的当前运行 `CDHash`，解决旧脚本无法从 `PATCH-001` 直接升级到 `PATCH-001..006` 的限制）；
   - 验证本次候选包 `CDHash` 与 `verified-candidate.json` 100% 一致且深度验签通过。
3. **同卷暂存 + 保留上一版**：在 `/Applications/.openmausbot-promote-XXXX/` 下用 `cp -cR` 暂存候选包并二次验签。
4. **内核级原子交换**：调用 macOS `renamex_np(staged, "/Applications/OpenMausBot.app", RENAME_SWAP)` 一步完成切换；交换后立即复验 `/Applications/OpenMausBot.app` 的 `CDHash`，若复验失败则立即再次调用 `renamex_np` 自动回滚。
5. **归档上一运行版**：将换下来的旧 `/Applications/OpenMausBot.app` 移入 `releases/<release-id>/previous-app/OpenMausBot-prev.app` 并记录其 `CDHash`，同步生成一键 `回退上一版本.command` 与 `恢复官方版并打开.command`。
6. **启动新版**：自动或提示用户从「应用程序」打开新版 OpenMausBot。

### 阶段 6：实机冒烟验收、观察与台账收口（Post-Swap Verification & Ledger Closure）
打开新版 `/Applications/OpenMausBot.app` 后，按 2 分钟清单逐项验收：
1. **身份确认**：`codesign -dvvv /Applications/OpenMausBot.app` 显示的 `CDHash` 与 `verified-candidate.json` 一致。
2. **数据与历史完整**：原有全部部门、机器人列表、历史对话、内存与设置原样加载无报错。
3. **模型与工具链路**：
   - Antigravity 模型对话正常响应；
   - 开启「这台电脑」时（`PATCH-003`）跨机器人协作工具完整留存、无工具截断。
4. **本次新增功能核验**：例如右侧栏 IDE 目录树浏览、文件预览/编辑保存、4 种布局切换与 Cursor 风格扁平视觉正常。
5. **macOS 隐私权限复核（如需要）**：若因 ad-hoc 签名 `CDHash` 变化导致「这台电脑」提示缺少权限，在「系统设置 → 隐私与安全性」中对 `OpenMausBot` 重新勾选「辅助功能」与「屏幕录制」后重开一次即可。
6. **台账收口**：验收无误后，更新 [PATCHSET_LEDGER.md](../../PATCHSET_LEDGER.md) 与 [manifest.json](../manifest.json)（将已实装补丁状态更新为 `applied`、`installedOnDesktop: true`，记录最新 `desktopActiveCdhash` 与发布目录），保留最近 3 次 `releases/` 快照并清理更早临时暂存。

---

## 三、应急回退路径（10 秒恢复）

若实装后出现启动失败、界面白屏、模型异常或权限阻断：
1. 按 **`⌘Q`** 彻底退出 OpenMausBot（若无响应，在活动监视器或终端结束 `OpenMausBot` 进程）。
2. 二选一双击回退入口：
   - **Tier-1 回退上一运行版**（推荐）：双击 `releases/<release-id>/回退上一版本.command` -> 原子换回替换前那份稳定运行的版本（例如当前的 `PATCH-001` 版）。
   - **Tier-2 恢复官方纯净版**：双击 `恢复官方版并打开.command` -> 校验原开发者签名 `TeamIdentifier=993D98NH4J` 后原子换回官方 `0.1.181`，可用于正常官方自动更新。
3. 如发生极端数据库异常，可再从阶段 4 的只读快照按需恢复 `~/.openmausbot` 配置文件。

---

## 四、针对当前状态需要补齐的标准脚本（落地清单）

当前仓库已有 `apply-patches.sh`、`rebuild-sandbox.sh` 与面向单次 `0001` 的旧 `swap-desktop.py`。要让上述 SOP 成为**今后每次都能一键复用**的标准流水线，只需补齐两个通用脚本：

| 脚本 / 产物 | 职责 | 相比旧脚本的升级点 |
|---|---|---|
| `scripts/build-release-candidate.sh` | 自动执行阶段 1–3：纯净 `v0.1.181` 导出 → `apply-patches.sh` 重放并校验 SHA-256 → 全套测试与双端构建 → 基于官方备份组装候选 `.app` → 深度签名与三项打包冒烟 → 输出 `releases/<id>/verified-candidate.json` 与一键安装/回退 `.command` | 彻底隔离沙盒 dev 垫片；一条命令产出可验签、可追溯的正式候选包 |
| `scripts/promote-desktop.py` | 自动执行阶段 4–5：零进程校验 → `~/.openmausbot` 核心文件只读快照 → 同时兼容「官方版」与「已登记的上一定制版」作为合法当前基线 → `renamex_np` 原子交换 → 保留 `previous-app` 支持 Tier-1 / Tier-2 双层回退 | 解决旧 `swap-desktop.py` 无法从 `PATCH-001` 连续升级到 `PATCH-001..006` 的限制 |
