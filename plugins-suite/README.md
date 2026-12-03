# OpenMausBot 核心演进与函子化插件工程（`openmausbot-plugins`）

> **项目定位**：承载 OpenMausBot 核心构架演进、基于概念架构工作台（`concept-architecture-workbench`）函子化编程方法论的新一代插件体系宿主协议，以及首批内建开发与事务组织工具插件（首发：**`omb-plugin-probe` 事务工作组织套件**）。
> **核心统筹**：拓维（后勤部门 · OpenMausBot 核心演进与拓展架构负责人）
> **联合编组**：枢接（插件内核与上下文协议）、绘境（OpenMausUI 可视化套件）、合契（函子契约与补丁收验）、Koda（后端与守护服务维护）；跨部门协同：铸器、巧匠（工具开发部门）、Otto、验契（概念/形式/数学/哲学研发部门）。

---

## 目录结构

| 路径 | 职责与权威边界 |
| --- | --- |
| [`docs/01-OpenMausBot核心演进与函子化插件体系架构.md`](docs/01-OpenMausBot核心演进与函子化插件体系架构.md) | 总体架构正本：核心构架改造（`PATCH-003`～`PATCH-005`）、函子化插件元模型 $\mathcal D \to (F_{\mathrm{Tool}}, F_{\mathrm{Context}}, F_{\mathrm{UI}})$、团队职责矩阵与波次路线图 |
| [`docs/02-Probe事务工作插件规格与三端接口契约.md`](docs/02-Probe事务工作插件规格与三端接口契约.md) | 首发插件规格正本：`probe-site` 四层事务能力映射、Agent 工具集契约、`probeContext.v1` 动态上下文协议与 OpenMausUI 可视化套件规范 |
| [`functorial-kit.json`](functorial-kit.json) / [`sketches.json`](sketches.json) | 遵循概念架构工作台规范的函子化组件路径声明与定律草图台账 |
| [`omb_plugins/core/plugin_functor.py`](omb_plugins/core/plugin_functor.py) | 函子化插件核心定义与三向同源机械派生器（工具 Schema 跨引擎安全导出、Turn 增量语境信封、UI 面板投影清单） |
| [`omb_plugins/probe/`](omb_plugins/probe/) | `omb-plugin-probe` 原型实现：单一权威声明、`probe-site` 原服务适配器、MCP 工具服务端、`probeContext.v1` 构造器与 UI 只读快照导出器 |
| [`probe-manifest.json`](probe-manifest.json) | 本工程自身的 `probe-site/1 (fibration)` 事务工作树清单（注册名：`omb-evolution`） |
| [`ui-suite/`](ui-suite/) | OpenMausUI `Probe 事务工作套件` 交互式可视化前端组件包（兼容 `PlacesRail` 侧栏挂载与对话内嵌卡片） |
| [`tests/`](tests/) | 函子保持定律见证测试（恒等/空增量保持、写后读非交换因果序、只读门禁原子性、跨引擎 Schema 零违禁关键字、真实 `probe-site` 联调） |

## 快速验证命令

```sh
# 1. 运行函子化插件定律见证与真实 probe-site 联调测试
python3 -m unittest discover -s tests -p 'test_*.py' -v

# 2. 校验本工程自身的 Probe 事务工作站点
~/.local/bin/probe-site check --site omb-evolution
~/.local/bin/probe-site fibration summary --site omb-evolution
```
