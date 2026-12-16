# PATCH-072：Electron 主进程「停服维护钩子」与轨道 2 不停窗状态热重载交付说明

## 1. 背景与解决的核心问题

此前 OpenMausBot 本地双轨道自动更新体系（`com.openmausbot.local-auto-updater` / `auto-update-watcher.py`）中：
- **轨道 1（代码热更新）**：已支持 `drain-reload`（服务端原子回合排空后退出，Electron 主进程原位拉起新服务端，不关闭桌面窗体）；
- **轨道 2（跨机状态/会话合入，如 `apply-book-threads-sync.py` 等 SQLite `messages.db` + `bots.json` + `groups.json` 合入）**：为规避运行中后端子进程持有的 SQLite WAL 与内存态 JSON 覆盖竞争，原先采取整包 `SIGTERM` 退出并调用 `open -a /Applications/OpenMausBot.app` 重开的策略，导致每次同步状态都会关闭并重开整个桌面应用窗口。

**PATCH-072** 在 Electron 主进程 `serverSupervisor` 子进程退出与拉起之间的受控间隙内引入「停服维护窗口」（Offline Maintenance Window），将轨道 2 默认切换至**窗体零关闭、后端排空停服、原位执行白名单维护、失败原子回滚、后端原位重拉起、前端自动重连刷新**的闭环通道。

---

## 2. 架构设计与状态机链路

```mermaid
sequenceDiagram
    participant W as auto-update-watcher.py
    participant S1 as 旧后端子进程 (utilityProcess)
    participant E as Electron 主进程 (窗口常驻不关)
    participant M as 白名单维护脚本 (OMB_OFFLINE_MAINTENANCE=1)
    participant S2 as 新后端子进程 (utilityProcess)
    participant R as 桌面渲染窗口 (BrowserWindow)

    W->>W: 连续 3×3s 全线程空闲确认 + desktop-supervisor.json 能力探测
    W->>S1: 原子写入 maintenance-request.json + reload-request.json (action=maintenance)
    S1->>S1: local-update-drain 拦截新回合入队，等待在途原子回合归零 + 300ms 落盘宽限
    S1->>E: gracefulShutdown(0) 释放 SQLite/WAL 与子进程租约后退出
    E->>E: serverSupervisor 捕获子进程退出 (窗口保持打开，不计入崩溃退避预算)
    E->>E: 消费单次请求、校验 8 道安全白名单与载荷 SHA-256、创建 APFS CoW 原子快照
    E->>M: spawn(shell=false) 执行维护脚本 (带超时 SIGTERM/SIGKILL 保护)
    alt 维护成功且 JSON/SQLite 结构自检通过
        M-->>E: exit 0，落盘 maintenance-results/<requestId>.json (succeeded)
    else 非零退出 / 超时 / JSON 或 SQLite 头损坏
        M-->>E: 异常捕获，从 APFS CoW 快照原子回滚全部状态文件并清理派生 WAL/SHM
    end
    E->>S2: 无论维护成功或回滚，均原位 fork 拉起后端子进程并轮询健康检查
    S2-->>E: /api/health 就绪，刷新 desktop-supervisor.json
    E->>R: IPC 发送 server:reloaded -> preload 派发 omb:server-reloaded
    R->>S2: live-events 零退避重连 /api/events (即使窗口处于后台) -> hydrate() 原位刷新会话与消息
```

### 核心改动模块
1. **Electron 主进程停服维护执行器（`electron/offline-maintenance.mjs`）**
   - `writeDesktopSupervisorBeacon` / `clearDesktopSupervisorBeacon`：在 `<OMB_DATA_DIR>/local-updates/desktop-supervisor.json` 公布当前运行中 Electron 主进程 PID、监听端口与 `"offline-maintenance-v1"` 能力标识；退出时按 PID 精确清理。
   - `runPendingOfflineMaintenance`：在子进程完全退出且 `.openmausbot-server-child/openmausbot-server.lease` 无存活持有者时，原位执行受控维护动作。
2. **Electron 子进程监管器扩展（`electron/server-supervisor.mjs` & `electron/main.mjs` & `electron/preload.cjs`）**
   - `createServerSupervisor` 新增 `hasPendingMaintenance` 与 `beforeRestart` 钩子：检测到待执行维护请求时使用 `50ms` 快速切换窗口替代 `1000ms` 崩溃退避，且不消耗崩溃重试配额；`beforeRestart` 任何异常均被捕获隔离，绝不阻断后续 `restart()` 拉起后端。
   - `onReady(proc)` 在新后端通过健康检查后向所有本地工作区窗口发送 `server:reloaded` IPC，`preload.cjs` 仅在 `isLocalPage` 下派发 `omb:server-reloaded` 与 `omb:retry-live-events`。
3. **服务端原子回合排空信号扩展（`server/local-update-drain.ts`）**
   - `reload-request.json` 新增 `action: "maintenance"` 分支：即使无代码热更包待切换（`pendingServerReload === false`），只要存在合法的 `maintenance-request.json`，即可进入原子回合排空保护并在活跃回合归零后优雅停服移交主进程。
4. **前端静默即时重连与无闪烁水合（`src/lib/live-events.ts` & `src/components/LocalUpdateBanner.tsx`）**
   - `openLiveEvents` 监听 `omb:server-reloaded`：重置退避计数并立即重连 `/api/events`（即使窗口当前处于失焦/后台隐藏态亦立即完成一次快照水合 `hydrate()`，切回窗口即见新状态）；纯状态维护不触发整页 `window.location.reload()`，避免白屏闪烁与草稿丢失。
5. **自动更新守护与跨机同步脚本对接（`auto-update-watcher.py` & `/Users/Shared/mesh/bin/*`）**
   - 轨道 2 默认策略升级为 `drain-maintenance-reload`；当检测到运行中桌面端具备 `"offline-maintenance-v1"` 信标时，历史遗留的 `"graceful-quit-apply-relaunch"` 清单也会自动平滑升级走不停窗通道，仅在显式指定 `"full-app-restart"` 或升级前旧版壳层下才回退整包重开。
   - `apply-book-threads-sync.py`、`apply-mindustry-threads-merge.py`、`mesh-fix-task-cwds.py` 的运行态守卫精确区分「后端服务子进程存活」与「仅 Electron 窗口壳常驻（`OMB_OFFLINE_MAINTENANCE=1` 且无活跃子租约）」，既允许停服维护窗口内免 `--force` 安全合入，又继续拦截日常手动误跑。

---

## 3. 安全白名单、校验与失败回滚约束（8 道防线）

| 序号 | 防线维度 | 约束细则 |
| --- | --- | --- |
| 1 | **禁 Shell 注入** | 强制 `spawn(..., { shell: false })`，`applyCommand` 必须为 1..32 项纯净字符串数组（禁空串、`\0`、`\r`、`\n`），首项必须为绝对路径。 |
| 2 | **解释器内联代码禁令** | 若首项为解释器（仅允许白名单内的系统/CLT/Homebrew `python3` 与 `/bin/bash`），第二项必须是不以 `-` 开头的脚本绝对路径，硬性阻断 `python3 -c`、`python3 -m`、`bash -c` 等任意代码注入。 |
| 3 | **受控目录 `realpath` 围栏** | 脚本经 `realpathSync` 解析软链后必须为常规文件，且严格位于受信根目录内：`<OMB_DATA_DIR>/local-updates/state-updates/`、`<OMB_DATA_DIR>/workspaces/*/openmausbot-patches/scripts/` 或 `/Users/Shared/mesh/bin`。 |
| 4 | **POSIX 属主与写权限门禁** | 脚本及其父目录属主必须为当前用户 UID 或 `root(0)`，且严禁全局可写（`(mode & 0o002) === 0`），防止公共可写目录投毒。 |
| 5 | **单次消费与时效防重放** | 执行前将 `maintenance-request.json` 原子改名并在 `finally` 删除（单次消费绝不死循环）；校验 `requestedAt` 时效（默认 `<= 10min`）与 `payloadSha256`（64 位十六进制 SHA-256 严格一致）。 |
| 6 | **子进程零句柄争用校验** | 仅在 `serverSupervisor` 子进程退出后执行，且二次核验 `.openmausbot-server-child/openmausbot-server.lease` 无存活 PID，确保零 SQLite/JSON 并发写冲突。 |
| 7 | **APFS CoW 原子快照与自检回滚** | 执行前对 `messages.db`（含 `-wal`/`-shm`）、`bots.json`、`groups.json`、`routines.json`、`app-triggers.json`、`default-bot.json` 做 `COPYFILE_FICLONE` 写时复制快照；若非零退出、超时、JSON 解析失败或 SQLite 16 字节文件头损坏，立即原子回滚全部文件并清理新增脏 `-wal`/`-shm`。 |
| 8 | **超时保护与后端必拉起兜底** | 默认 `60s`（上限 `180s`）超时后先发 `SIGTERM`、宽限 `2s` 后 `SIGKILL` 并回滚；`serverSupervisor` 对维护钩子做异常隔离，无论维护成功、拒绝或回滚，均无条件继续原位拉起后端服务。 |


---

## 4. 补丁构建产物与校验指纹

- **沙盒分支与提交**：`openmausbot-sandbox/sandbox-src` 分支 `sandbox/live` commit `77541b9`（叠栈于 `PATCH-071` `62051b5` 之上，零文件冲突），纯净基线 `v0.1.181`（`4556df2`）重放 13 份正交专题补丁（453 文件，两两零交集）Git 树哈希逐字节一致：`a24cb7c94189b48afa5a402988dc5c6acf8c667c`。
- **更新的正交专题补丁**：
  - `TOPIC-04`（`patches/0004-conversation-kernel-and-quotient-viewport.patch`，113 文件，`SHA-256 = 89b85f631bfaa158f3ca86a67fd3ac829b659496595b96dcd3cad41a3f1a340d`）
  - `TOPIC-06`（`patches/0006-local-hotupdate-drain-and-integrity.patch`，6 文件，`SHA-256 = b43c3bf16b27ec7cc006ec539a725246b16e5c1dc0f1f3faad1a11b392390525`）
  - `TOPIC-11`（`patches/0011-desktop-packaging-and-wiring-integration.patch`，17 文件，`SHA-256 = c0b10469c7046c235dec2a31a7f5d3e06b363360bc1ddb2eaf2333910c04db5a`）
- **轨道 1 免重签热更新包**：`openmausbot-patches/updates/v0.1.181-hotupdate-072/`
  - `uiIndexSha256`：`019f674005654cdfd793c128e1e74db1c1595256d4d9837fdf4062658b35d088`
  - `serverEntrySha256`：`85991221b62def9f6abf13aea06ef07c6e888927993482ab2db767ea06b96ea1`（35 份服务端脚本 SHA-256 完整封存）
- **深度签名桌面候选 `.app`（含 `app.asar` 主进程停服维护钩子）**：`openmausbot-patches/releases/v0.1.181-patchset-072/OpenMausBot-candidate.app`
  - `CDHash`：`d9adee9917a4c59f226e59a5690b8fdeec7925fa`（`codesign --verify --deep --strict` 通过，允许自当前线上 `fa07c35e7ff4a7b57b3df5225360e3e97508568e` 平滑原子升级）
  - 官方不可变备份核验：`openmausbot-patches/official/OpenMausBot-0.1.181-official.app`（`TeamIdentifier=993D98NH4J`，`CDHash=d2021f8eb8c39b431474308477bd054a8348821e`）
  - 修改前完整快照备份：`openmausbot-sandbox/pre-072-backup/`

---

## 5. 全链路验证与真实桌面窗口不关闭端到端模拟结果

### 5.1 单元、契约与净室打包门禁
1. **专项复核套件（`openmausbot-sandbox/review072.sh`，共 92 项测试 100% 通过）**：
   - Python `test_auto_update_watcher.py`：**23/23 通过**（覆盖 `drain-maintenance-reload` 默认通道、旧策略自动升级、白名单/内联标志/全局可写拦截、失败回滚防死循环）；
   - Electron `node:test`（`offline-maintenance` + `server-supervisor` + `app-version-preload` + `clipboard-ipc`）：**42/42 通过**；
   - Vitest（`server/local-update-drain.test.ts` 7 项 + `src/lib/live-events.test.ts` 20 项）：**27/27 通过**。
2. **净室全量门禁（`build-local-update.sh` & `build-release-candidate.sh`）**：
   - `oxlint --deny-warnings`（425 文件 0 警告 0 错误）、`pnpm typecheck`（0 错误）、`pnpm i18n:check`（16 语言对齐）；
   - 净室 Vitest 回归：**104 套 1,209/1,209 全部通过**（候选包套件 77 套 628/628 + 全量 Electron 主进程测试通过）；
   - `smoke-packaged-server.mjs`（9/9 通过）、敏感路径阻断冒烟（`config.json` 与 `local-updates` 严格返回 HTTP `403`）、`secret-scan.py`（隐私与本机硬编码用户名扫描 0 违规）。

### 5.2 真实 Electron 渲染窗口 + 后端子进程 + 守护脚本端到端模拟验证（`verify-e2e-track2-inplace.mjs`）
在独立临时数据目录与后台隐藏 `BrowserWindow`（`show: false`，零抢占用户前台焦点）下加载 `v0.1.181-patchset-072/OpenMausBot-candidate.app/Contents/Resources` 真实打包前后端与 `auto-update-watcher.py`，实跑正向合入与反向故障回滚两轮完整闭环：
- **正向跨机状态合入（`e2e-track2-sync-072`）**：
  - `Electron Main PID` 全程恒为 `84352`，`BrowserWindow ID = 1`，**`windowClosedCount = 0`**，**`windowDestroyed = false`**，**`spaSessionPreservedWithoutPageReload = true`**（零关窗、零整页白屏刷新）；
  - 旧后端子进程 `PID = 84358` 原子排空后 `code=0` 退出 → 主进程 50ms 进入停服维护窗口 → `34ms` 完成 `messages.db` + `bots.json` 合入与结构自检 → 原位拉起新后端 `PID = 85051`；
  - 主进程发出 `server:reloaded` IPC → 隐藏态渲染窗口立即触发 `omb:server-reloaded` → 自动重连 `/api/events` 并自动执行 React `hydrate()` → **新合入会话（`rendererTaskCount: 2`）及当前会话新合入消息（`domRenderedActiveThreadMsg: true`）直接在存活 React DOM 中原位水合可见**。
- **反向故障注入与原子回滚（`e2e-track2-bad-071`）**：
  - 注入故意写坏 `bots.json` 并以 `exit 3` 退出的故障脚本 → 主进程自动从 APFS CoW 快照原子回滚 `bots.json` 与 `messages.db`（`rolledBack = true`），**窗口依然零关闭（`windowClosedCount = 0`）**，并无条件原位拉起新后端 `PID = 85510` 恢复服务，前一轮已合入会话与消息 100% 完好保留。

---

## 6. 升级生效生命周期确认（仅需唯一一次 `.app` 升级重启）

- 由于本次新增的「停服维护钩子」（`electron/offline-maintenance.mjs`、`electron/server-supervisor.mjs`、`electron/main.mjs`、`electron/preload.cjs`）位于 Electron 主进程与预加载层（封装于 `/Applications/OpenMausBot.app/Contents/Resources/app.asar` 内），当前正在运行的旧版桌面壳（`PATCH-032`，`CDHash = fa07c35e...`）内存态尚未装载该主进程钩子。
- 因此：**仅在 `com.openmausbot.local-auto-updater` 检测到全线程连续 `3×3s` 空闲、将本机桌面包一次性原子升级至 `v0.1.181-patchset-072`（`CDHash = d9adee99...`）并同步预置 `active.json -> v0.1.181-hotupdate-072` 时，会执行唯一一次必要的 App 重启**。
- 此次一次性升级完成后，运行中的桌面主进程即常驻发布 `"offline-maintenance-v1"` 信标；**此后所有日常轨道 1（前端/服务端代码热更新）与轨道 2（跨机状态/会话 SQLite+JSON 合入）均走窗体不关闭的原位排空热重载通道，不再关闭或重开 `OpenMausBot.app`**（仅未来再次修改 Electron 主进程/原生壳本身时才需走整包升级兜底）。

---

## 7. 合契独立契约与安全门禁审查回执

- **审查专员**：合契（OpenMausBot 插件契约与补丁收验专员 · assignment `4e81424d-2d2b-4842-a9c5-5b9e3cbd6585`）
- **审查结论**：**PASS（通过）**（14 次只读核验调用全绿，`review072.sh` 92/92 测试实跑通过：Python 23/23、Electron `node:test` 42/42、Vitest 27/27；8 道安全白名单与防注入、APFS CoW 原子快照回滚与主进程必拉起、`preload.cjs` `isLocalPage` 隔离边界、13 份正交补丁 453 文件零交集、候选包深度验签 `CODESIGN_OK` 及新增/修改源码零本机用户名硬编码双扫描全部通过）。
