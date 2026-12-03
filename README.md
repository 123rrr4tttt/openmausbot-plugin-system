# OpenMausBot Plugin & Hot-Update Distribution System

私有分层托管仓库，用于持续同步 OpenMausBot 补丁台账、函子插件源码与最新热更新产物，支持 Mac mini 等多设备秒级拉取与无损追更。

## 仓库分层结构

- `patchset/`：轻量权威补丁源（`manifest.json`、`patch-intents.json`、`PATCHSET_LEDGER.md`、`patches/`、`scripts/`、`docs/`、`records/`），严格排除 `official/`、`releases/`、`updates/` 等 GB 级历史二进制目录。
- `plugins-suite/`：函子化插件体系源码、契约、文档、测试与 Probe UI 套件，严格排除 `openmausbot-src/` 与 `node_modules/`。
- `scripts/`：跨设备发布、拉取、校验与安全扫描脚本：
  - `publish-remote.sh`：幂等同步权威源、执行 `secret-scan.py` 门禁并发布/更新 GitHub Release。
  - `pull-and-apply.sh`：增量检查远端 `latest-manifest.json` 与本机 `active.json`，校验 SHA-256 后调用 `apply-local-update.py` 无损激活（兼容任意 `$HOME`）。
  - `install-from-remote.sh`：新设备一键引导脚本。
  - `secret-scan.py`：推送前密钥/凭证/大文件拦截门禁。
- `release-index.json`：最新已验收热更新版本的轻量索引指针。
- **GitHub Releases**：分发最新已验收热更新包（`<releaseId>.tar.gz` + `SHA256SUMS` + `latest-manifest.json`），不修改/不重签 `/Applications/OpenMausBot.app`。

## 新设备（如 Mac mini）一键快速拉取

前置条件：本机已安装 `/Applications/OpenMausBot.app`（对应基线版本）、`gh`（已 `gh auth login` 登录 `123rrr4tttt`）、`git` 与 `python3`。

### 1. 首次接入（克隆并应用最新热更新）

```bash
gh repo clone 123rrr4tttt/openmausbot-plugin-system ~/.openmausbot/plugin-system -- --depth 1 && \
  ~/.openmausbot/plugin-system/scripts/pull-and-apply.sh
```

若想先演练校验（不写入 `~/.openmausbot`）：

```bash
~/.openmausbot/plugin-system/scripts/pull-and-apply.sh --dry-run
```

### 2. 后续手动一键追更

```bash
~/.openmausbot/plugin-system/scripts/install-from-remote.sh
```

### 3. 开启可选后台定时自动追更（默认每 30 分钟增量检查一次）

```bash
~/.openmausbot/plugin-system/scripts/pull-and-apply.sh --install-agent 1800
```

关闭定时追更：

```bash
~/.openmausbot/plugin-system/scripts/pull-and-apply.sh --uninstall-agent
```

## 主机持续发布到远端

- 手动一键幂等发布当前生效热更新：
  ```bash
  ~/.openmausbot/workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b/openmausbot-patches/scripts/publish-remote.sh
  ```
- 构建热更新时直接联动远端发布：
  ```bash
  OMB_AUTO_PUBLISH_REMOTE=1 ./scripts/build-local-update.sh <release-id>
  ```
- `auto-update-watcher.py` 在本机热更新验收激活成功后，会自动触发幂等远端同步（以 `publishedRemoteReleases` 状态去重，不阻塞本机重载）。
