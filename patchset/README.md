# OpenMausBot 本地更改集合（Patchset & 变更台账）

本目录由后勤部门「拓维（OpenMausBot 拓展开发专员）」长期维护，用于集中管理我们在官方 OpenMausBot 发行版之上叠加的所有本地修复、体验增强与定制拓展补丁。

## 目录结构

```text
workspaces/<botId>/
├── PATCHSET_LEDGER.md                         # 唯一权威人工维护台账（PATCH-001 / PATCH-002 等全量记录）
└── openmausbot-patches/
    ├── README.md                              # 本说明：规范、构建、备份、回退与退役流程
    ├── manifest.json                          # 机器可读的补丁队列与状态索引（基准版本、SHA256、上游追踪、退役条件）
    ├── patches/                               # 按顺序编号的独立补丁文件（git apply / git am 兼容）
    │   ├── 0001-antigravity-cli-tool-budget-7578.v0.1.181.patch
    │   └── 0002-right-sidebar-workspace-explorer.patch
    ├── docs/                                  # 每个拓展功能的设计稿、调研报告与验收说明
    │   └── 0002-right-sidebar-workspace-explorer-design.md
    ├── records/                               # 历史构建验收快照、签名校验元数据与验证脚本
    │   └── 0001-gemini-7578/
    └── scripts/                               # 补丁应用与安全替换/回退脚本归档
        ├── apply-patches.sh
        └── swap-desktop.py
```

## 核心安全红线

1. **禁止原地修改运行中的应用或用户数据**：严禁直接改动正在运行的 `/Applications/OpenMausBot.app` 或 `~/.openmausbot/` 用户数据目录。
2. **隔离研发与验证**：所有补丁研发、类型检查、单测与打包构建必须在独立源码副本和特性分支中进行。
3. **先备份再原子替换**：如需将构建好的桌面版安装至 `/Applications/OpenMausBot.app`，必须先完整备份当前官方签名版本，使用 `codesign --verify --deep --strict` 校验，并通过原子交换脚本（`scripts/swap-desktop.py`）切换；换回官方版后再使用应用内自动更新。
4. **独立补丁与可退役原则**：每个修复或特性必须独立成 patch，并在 `manifest.json` 中写明上游状态与退役条件；一旦官方新版本合入对应修复，立即按退役流程下线旧补丁并重基（rebase）其余定制补丁。

## 补丁应用与验证流程

### 1. 在隔离源码副本上应用全部激活补丁
```bash
./scripts/apply-patches.sh /path/to/clean-openmausbot-source
```
脚本会校验基准 commit/tag，并按 `manifest.json` 中 `status` 为 `applied` 或 `ready`（指定 `--include-ready` 时）的顺序检查（`git apply --check`）并依次应用。

### 2. 标准自测与构建命令（在隔离源码目录中运行）
```bash
pnpm typecheck
pnpm vitest run <targeted-tests>
pnpm build
pnpm build:server
```

### 3. 上游发版后的补丁退役流程
以 `0001-gemini-7578` 为例，当官方发布高于 `v0.1.181` 的新版本时：
1. 检查官方发布日志或目标 tag 的源码树，确认 `server/drivers/own-mcp-session-budget.ts`（或上游 commit `09a4d73cb8f659c0fb9fd4d9b9a9ff2f6df9636a` / PR `#7578`）已包含在官方版本中。
2. 先完全退出 OpenMausBot（`⌘Q`），运行官方备份目录中的 `恢复官方版并打开.command`（由 `swap-desktop.py restore` 验证原开发者 TeamIdentifier `993D98NH4J` 签名并原子换回 `0.1.181` 官方版）。
3. 在官方版内完成常规更新至新版本。
4. 在 `manifest.json` 与 `../PATCHSET_LEDGER.md` 中将对应条目状态更新为 `retired`，记录退役版本号与日期；保留原 patch 文件归档备查。
5. 将其余仍为 `active/ready` 的定制拓展补丁（如 `0002`）在新版本 tag 上重新验证并更新 `baseVersion`。
