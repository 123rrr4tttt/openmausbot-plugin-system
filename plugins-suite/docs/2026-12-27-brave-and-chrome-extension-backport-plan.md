# Brave 独立配置（#10856）与 Chrome 扩展接管（v0.1.210）后端移植与安全审查方案

> 日期：2026-12-27  
> 负责人：Koda（OpenMausBot 后端与守护服务维护专员）  
> 状态：只读勘察与方案输出（未修改线上源码与补丁文件）

---

## 一、Step 1：Brave 独立配置（`v0.1.221`，PR `#10856`）直接移植清单

### 1.1 上游变动面与核心机制
- **PR**：`milind-soni/OpenMausBot#10856`（`Browser: bots can browse with Brave`，merge commit `dcae0c03b3342ab7a1ddd755adde29927831a8df`，共 36 个文件）。
- **核心机制**：
  1. **浏览器发现与二进制解析**：`server/browser/chrome/resolve.ts`、`server/browser/chrome/launcher.ts` 增加 Brave 浏览器可执行文件路径探测与独立启动参数。
  2. **独立 Profile 隔离**：`server/browser/chrome/profile.ts`、`server/browser/config.ts`、`server/browser/engines.ts` 为 Brave 分配独立的 user-data-dir / profile，避免与本机用户日常 Brave 或内置 Chrome 冲突。
  3. **配置持久化与生命周期**：`server/routes/config.ts`、`server/host/browser.ts`、`server/host/browser-retirement.ts`（新增，63 行）负责浏览器引擎切换时的旧实例优雅退场与配置落盘。
  4. **后端引擎与站点适配**：`server/browser-engine.ts`（+17/-6）、`server/browser-sites.ts`（+30/-12）、`server/browser/backends.ts`、`server/browser/pane/backend.ts`、`server/browser/service.ts`、`server/index.ts`（+1/-1）。

### 1.2 与现有 `v0.1.181` 补丁集的兼容性核查
经扫描 `/Users/wangyiliang/.openmausbot/remote-sync/openmausbot-plugin-system/patchset/patches/` 全部 14 个补丁，与 `#10856` 存在文件交集的仅两处：
1. `server/browser-engine.ts`（被 `0005-agent-runtime-resilience-and-tool-budget.patch` 修改）：`0005` 仅将 `BUILT_IN_BROWSER_SYSTEM_PROMPT` 拆分为 `BUILT_IN_BROWSER_CORE_PROMPT` + `builtInBrowserSystemPrompt(options)`，与 `#10856` 的 Brave 引擎支持逻辑无语义冲突，手工合并即可。
2. `server/index.ts`（被 `0011-desktop-packaging-and-wiring-integration.patch` 修改）：`#10856` 仅涉及 1 行接线改动，冲突风险极低。

### 1.3 Step 1 后端实施清单
1. **引擎与启动层**：移植 `server/browser/chrome/{resolve.ts, launcher.ts, profile.ts}`、`server/browser/{config.ts, engines.ts, backends.ts, service.ts}` 及 `server/browser/pane/backend.ts`。
2. **宿主与退场层**：新增 `server/host/browser-retirement.ts`，同步更新 `server/host/browser.ts`、`server/browser-sites.ts`、`server/routes/config.ts`、`server/index.ts`。
3. **冲突合并点**：`server/browser-engine.ts` 保留 `0005` 补丁的 `builtInBrowserSystemPrompt` 拆分，合入 `#10856` 的 Brave 引擎分支。
4. **验证**：跑通 `server/browser/brave.e2e.test.ts`、`server/host/browser-retirement.test.ts`、`server/browser/chrome/{launcher,resolve}.test.ts` 及 `server/browser-engine.test.ts`。

---

## 二、Step 2：Chrome 扩展接管（`v0.1.210`，PR `#9163` + `#9164` + `#10154`）架构与安全审查

### 2.1 上游 PR 全貌
Chrome 扩展接管由两组核心 PR 及后续修复组成：
1. **鉴权与设备配对层（PR `#9163`，53 个文件，commit `15d2d6af85dc98a53bb6bbe6d8acd4099c2d84bf`）**：
   - 每个扩展副本持有非密钥的安装标识 `mbx_…`（`shared/session-end.ts`）。
   - 配对路由：`/api/auth/extension-login`（桌面端一键确认，需用户输入扩展端显示的配对码，3 次错误即拒绝，桌面端永不回显配对码）、`/pair/extension`（自托管 PKCE 单击页）、`/api/auth/member-code`、`server/routes/pairing-code.ts`。
   - Electron 侧：`electron/extension-grants.mjs`、`electron/extension-login-host.mjs`、`electron/main.mjs`、`electron/preload.cjs`。
   - 会话吊销与墓碑：`server/sessions.ts`、`server/session-ends.ts`（`installation_removed` 墓碑机制，移除设备后吊销全部会话且拒绝 `renewal` 续期码，直到可信新配对出现）。
2. **浏览器桥接与接管层（PR `#9164`，71 个文件，commit `e1c7d61ccc27c1ad5a47b87aeb751a2f8d05dace`）**：
   - **本地 HTTP/WS 桥接**：`server/routes/extension-link.ts` 暴露 `EXTENSION_LINK_TICKET_PATH`（POST 换取一次性 ticket）与 `EXTENSION_LINK_PATH`（WebSocket 升级）。
   - **引擎与分发**：`server/browser/extension/{engine.ts, dispatch.ts, ops.ts, links.ts, select.ts, fill-login.ts, url-check.ts}`、`server/host/chrome-link.ts`、`server/host/browser-mausbot.ts`、`server/session-tickets.ts`、`shared/browser-link.ts`。
   - **补充修复（PR `#10154`）**：允许用户在自己的 Chrome 中手动输入一次性验证码（`fill-login.ts`、`prompt.ts`）。

### 2.2 本地鉴权与安全边界核验
1. **本地端口暴露与 Origin 校验**：
   - `extension-link.ts` 在 `before` 钩子中强制校验 `req.headers.origin` 必须命中 `extensionOrigins()`（即 `chrome-extension://<id>`）；打包构建默认不信任任何扩展 ID，除非显式配置 `OMB_EXTENSION_IDS`。
   - 复用现有主服务端口的 WebSocket Upgrade 通道（`Upgrades`），不额外暴露未鉴权的独立监听端口。
2. **双层鉴权（Bearer Session + 一次性 Ticket + Installation 绑定）**：
   - 第一步：扩展使用自身 Bearer Session 向 `EXTENSION_LINK_TICKET_PATH` 申请一次性 `extension-link` ticket，校验 `auth.session.installation === body.installation`。
   - 第二步：WebSocket 升级时校验 `auth.via === "ticket"` 且 ticket 绑定的 `installation` 与 session 一致。
3. **权限与已登录会话隐私边界**：
   - **团队/托管隔离**：`placeAllows()` 与 `mayLink(session)` 明确禁止 Team Cloud 和 Hosted Workspace 借用用户本机 Chrome（返回 404 `browser_link_not_here`）。
   - **最小权限原则**：MausBot 扩展会话仅可访问聊天、审批、收件箱与浏览器桥接路由，禁止访问管理员路由、Bot API Key 路由、团队迁入路由或为其他设备签发配对码。
   - **与现有补丁交集**：`server/request-auth.ts`（`0005` 补丁增加了 `/api/account-pools`、`/api/workspace-explorer/`、`/api/local-update/` 的鉴权拦截）、`electron/main.mjs`、`electron/preload.cjs`、`server/index.ts`（`0011` 补丁）需在合入时保留本地扩展鉴权规则。

### 2.3 Step 2 后端实施清单（安全收口后落地）
1. **鉴权与会话基座（基于 `#9163`）**：合入 `shared/{extension-login.ts, session-end.ts, mausbot-protocol.ts}`、`server/session-ends.ts`、`server/sessions.ts`、`server/request-auth.ts`（保留 `0005` 补丁的本地路由保护）及 `server/routes/{extension-login, pair-extension, member-code, pairing-code}.ts`。
2. **Electron 宿主接线**：合入 `electron/{extension-grants.mjs, extension-login-host.mjs}` 并与 `0011` 补丁的 `electron/{main.mjs, preload.cjs}` 合并；确认打包态 `OMB_EXTENSION_IDS` 白名单策略。
3. **浏览器桥接与引擎切换（基于 `#9164` + `#10154`）**：合入 `shared/browser-link.ts`、`server/session-tickets.ts`、`server/routes/extension-link.ts`、`server/browser/extension/*`、`server/host/{chrome-link.ts, browser-mausbot.ts, browser-deps.ts}`，以及 `server/browser/{backends.ts, engines.ts, config.ts}` 中的引擎切换逻辑。
4. **安全与回归验证**：跑通 `extension-login.test.ts`、`pair-extension.test.ts`、`extension-link.test.ts`、`extension.test.ts`、`chrome-link-lending.test.ts`、`link-tickets.test.ts` 与 `extension-grants.node-test.mjs`。
