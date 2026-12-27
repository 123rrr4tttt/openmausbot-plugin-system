# OpenMausBot 核心演进与函子化插件工作区规范（`openmausbot-plugins`）

## 全局显式保层与纯原生计算主干边界（`NORM-2026-12-25` 打标）

1. **显式保层协议与纯原生计算主干对齐**：
   - 插件函子模型 $\mathcal{D} \to (F_{\mathrm{Tool}}, F_{\mathrm{Context}}, F_{\mathrm{UI}})$、事务工作树纤维化及分类签名在运行时保留显式分层结构与可自省能力，不套用一刀切静态消层压平。
   - 依据全局规范 `NORM-2026-12-25`，重型扫描、图谱/语境纤维化计算与形式核验主干统一依托 `Rust + Julia + Lean 4` 原生工具链；TS / JS（`ui-suite/`、宿主界面补丁）与 Python 仅承担宿主 UI 呈示、MCP 薄协议桥接与轻量 Schema 导出壳。
2. **存量待收归打标（`[NORM-2026-12-25-BACKLOG: OMB-PLUGINS-ADAPTER]`）**：
   - 仓内 `omb_plugins/` 与 `scripts/` 现有 Python 原型适配层在此打标：严禁向其塞入重型图/代数计算内核，后续插件正式化开发时将重计算下沉至工作台原生 Rust 守护服务，仅保留最薄宿主协议胶水。
