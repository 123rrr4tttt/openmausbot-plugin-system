# Wave 2.2 后端守护与插件运行时资源减负与性能增益专审报告

- **审核人**：Koda（OpenMausBot 后端与守护服务维护专员）
- **审核范围**：`/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins`（严格只读，未修改任何源码，未触碰 `/Applications/OpenMausBot.app` 与 `~/.openmausbot`）
- **审核对象**：
  - `omb_plugins/probe/daemon.py`（900 行）
  - `omb_plugins/probe/plugin.py`（1,624 行）
  - `omb_plugins/probe/mcp_entry.py`（90 行）
  - `omb_plugins/core/plugin_functor.py`（493 行）、`omb_plugins/core/workbench_shape.py`（424 行）
  - `scripts/serve_probe_hot.py`（108 行）
  - `openmausbot-src/server/plugin-context.ts`（1,019 行）

---

## 一、资源负担与性能瓶颈定位（实证清单）

### 1. [P0] 空闲态高频轮询与无条件全量磁盘写入风暴
- **位置**：`omb_plugins/probe/daemon.py:52, 738-740, 683-707, 814-820`
- **现象与机制**：
  - `DEFAULT_POLL_INTERVAL = 0.35` 秒，`_watch_loop`（`L814-820`）每 0.35 秒唤醒一次执行 `poll_once()`，**无论当前是否有 SSE 客户端连接或近期 HTTP 请求**，均持续遍历所有注册站点执行 `stat`。
  - 当检测到任意站点变更且 `auto_bundle=True`（默认开启）时，`poll_once()`（`L738-740`）调用 `_rebuild_ui_bundle_files`（`L683-707`），全量序列化 `ui-suite/live-data.json`（实测 **543 KB**）与 `Probe-Topological-Studio.html` 并执行两次原子落盘，即使没有任何前端页面打开。

### 2. [P0] 全量 543 KB 传输无 ETag/304、无 gzip，且只读缓存存在 `deepcopy` 开销
- **位置**：`omb_plugins/probe/daemon.py:203, 352-372, 404-409, 561`；`omb_plugins/probe/plugin.py:1594`
- **现象与机制**：
  - `_send_bytes`（`daemon.py:352-368`）硬编码 `Cache-Control: no-store`，未实现 `ETag` / `If-None-Match`（304 Not Modified），也未支持 `Accept-Encoding: gzip`。
  - `/live-data.json`（`daemon.py:404-409`）与 `/api/probe/snapshot`（`daemon.py:174-237`）每次请求均全量 `json.dumps` 序列化 **543 KB** 数据。
  - `snapshot_cache` 命中时仍执行 `copy.deepcopy(cached[1])`（`daemon.py:203, 561`、`plugin.py:1594`），在只读响应路径上对数百 KB 嵌套字典做深拷贝，徒增 CPU 与 GC 压力。

### 3. [P1] `_build_ui_snapshot` 同步多次命令派发与全量详情打包
- **位置**：`omb_plugins/probe/plugin.py:1038-1120`；`omb_plugins/probe/daemon.py:176, 269, 749-780`
- **现象与机制**：
  - `_build_ui_snapshot` 对每个站点同步串行调用多次 `dispatch_command`（`probe.check`、`fibration.summary`、`fibration.plan`、`probe.context.list`、`probe.diagnose.show`、`probe.geometry.show`、`probe.geometry.check`），并将 `nodes`、`edges`、`views`、`targets`、`documents`、`theory_geometry_detail`（含完整 `gstore`）全部打入单份快照，是 `live-data.json` 膨胀至 543 KB 的主因。
  - `handle_probe_http_request` 每次 `GET /api/probe/snapshot`（`daemon.py:176`）和 `POST /api/probe/progress`（`daemon.py:269`）均重新调用 `build_probe_plugin_spec()`，未复用已构建的 `PluginContributionSpec`。
  - SSE `site_updated` 事件（`daemon.py:749-758, 771-780`）直接内嵌完整 `site_snapshot`，单次事件推送体积可达百 KB 级。

### 4. [P1] MCP 入口逐条消息重建 Spec/Toolset 且双份缩进序列化
- **位置**：`omb_plugins/probe/mcp_entry.py:27-28, 55-61`
- **现象与机制**：
  - `handle_rpc_message` 在**每一条** `initialize`、`tools/list`、`tools/call` 请求中都重新执行 `build_probe_plugin_spec()` 与 `derive_agent_tools(spec, read_only=read_only)`，未在进程生命周期内缓存。
  - `tools/call` 返回同时包含 `content[0].text`（`json.dumps(..., indent=2)`）与 `structuredContent`，双份序列化且带缩进空白，增加 stdio 传输与模型上下文开销。

### 5. [P2] 宿主上下文注入层（`plugin-context.ts`）的进一步压榨空间
- **位置**：`openmausbot-src/server/plugin-context.ts:873-1000`
- **现状评估**：已具备 `PluginContextWatermarks` SHA-256 水位折叠与 `4 KB / 12 KB` UTF-8 预算截断，整体设计良好。
- **可优化点**：`unchanged=true` 时（`L942-951`）仍为每个插件输出完整 `<plugin-context ...>` 包裹标签，多插件同时未变更时可合并为单行摘要或省略空上下文。

---

## 二、后端减负与性能增益架构方案（P0 / P1 / P2）

| 优先级 | 改造项 | 核心方案 | 量化预期收益 |
| :--- | :--- | :--- | :--- |
| **P0** | **零成本空闲休眠 + 按需落盘** | 无 SSE 客户端且无近期 HTTP 请求时，`_watch_loop` 退避至 5s–10s（或仅在有客户端时轮询）；`auto_bundle` 改为惰性按需写入。 | 空闲态 CPU 降至 **~0%**，消除无效磁盘写入 |
| **P0** | **ETag/304 + gzip + 只读零拷贝** | 基于各站点 `revision_sha256` 组合生成强 `ETag`（支持 `304`）；启用 `Accept-Encoding: gzip`；只读缓存命中直接返回不可变视图，移除 `copy.deepcopy`。 | 543 KB 传输降至 **< 60 KB**（gzip）或 **0 B**（304） |
| **P1** | **轻量摘要 API + 按需分站点加载** | 新增 `GET /api/probe/summary`（仅返回站点 `revision_sha256`、健康度与计数，**< 5 KB**）；前端开屏先拉摘要，再按需请求 `?site=<name>`；SSE `site_updated` 仅推 `{site, revision_sha256, summary}`。 | 首屏冷启动传输减少 **> 95%**，SSE 推送降至 **< 1 KB** |
| **P1** | **MCP 进程级缓存 + 紧凑 JSON** | `mcp_entry.py` 在 `main()` 启动时缓存 `spec` 与 `toolset`；`tools/call` 移除 `indent=2`。 | 单次 MCP 调用延迟与序列化开销降低 **30%–50%** |
| **P2** | **后端预计算拓扑索引与影响面** | 在 `_site_snapshot_cache` 构建时预计算节点邻接表、拓扑分层锚点与陈旧项影响面（impact closure），前端开屏直接消费。 | 前端开屏布局计算归零，实现 **毫秒级** 渲染与检索 |
