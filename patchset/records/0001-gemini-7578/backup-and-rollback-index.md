# 0001 Gemini #7578 备份与回退索引

- **原官方 `0.1.181` 备份目录（保持原样未移动/未删除）**：
  - `/Users/wangyiliang/.openmausbot/task-workspaces/5b0e6230-55c3-4c7d-b3bf-9e9b32786214/7382df2c-f131-4385-8f07-a02935053c53/desktop-gemini/OpenMausBot-0.1.181-official.app`
- **已验证临时版候选包**：
  - `/Users/wangyiliang/.openmausbot/task-workspaces/5b0e6230-55c3-4c7d-b3bf-9e9b32786214/7382df2c-f131-4385-8f07-a02935053c53/desktop-gemini/OpenMausBot-0.1.181-gemini.app`
- **一键安装 / 一键恢复入口**：
  - 安装：`desktop-gemini/安装 Gemini 修复.command`
  - 恢复官方版：`desktop-gemini/恢复官方版并打开.command`
- **安全校验参数**：
  - 官方签发者 TeamIdentifier：`993D98NH4J`（Bundle ID：`com.openmausbot.app`，版本：`0.1.181`）
  - 临时修复版 ad-hoc 签名 CDHash：`5be3023ba12183a63a65885d0b856e551c946d53`
  - 替换机制：原子目录交换（`renamex_np` with `RENAME_SWAP`），且前置校验 OpenMausBot 已彻底退出。
