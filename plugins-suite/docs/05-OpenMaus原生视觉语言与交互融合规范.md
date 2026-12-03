# 05 · OpenMaus 原生视觉语言与拓扑交互融合规范

> **对应扫描锚点**：`src/styles.css`（L152–L900 六套原生皮肤令牌）、`src/components/TeamCanvas.tsx`（L32–L545 空间画布手势与卡片解剖）、`src/components/MapComposer.tsx`（L100–L145 画布底部直发输入胶囊）、`src/components/DataResultChip.tsx`（折叠语境芯片）、`shared/app-frame/helper.ts`（`window.mausbot` 宿主桥）、`shared/app-frame/point.ts`（`mausbot/point` 指点引用协议）
> **协同负责人**：观象（拓扑视觉与设计系统对齐） × 绘境（OpenMausUI 前端工程与宿主桥接线） × 拓维（补丁集统筹）

---

## 一、视觉语言对齐：从外部仪表盘回归 OpenMaus 原生皮肤体系

彻底移除独立深蓝霓虹配色、毛玻璃悬浮框与外来控件样式，1:1 继承 OpenMaus 本体设计令牌（CSS Custom Properties）：

1. **六套原生皮肤无缝同构（`[data-skin]`）+ 宿主实时跟随**
   - 内置 OpenMaus 原生六套皮肤：**`Midnight`**（默认深色 `#121212` / `#1084fe`）、**`Daylight`**（浅色 `#fcfcfc` / `#126fd4`）、**`Atelier`**（暖纸白 `#f5f1eb` / `#a05f25`）、**`Foundry`**（暖黑黄铜 `#100e0b` / `#d99a3e`，反色深字 `#1c150c`）、**`Graphite`**（中性炭灰 `#111214` / `#4f75a2`）、**`Meadow`**（品牌浅绿 `#ffffff` / `#1a7a48`）。
   - 当嵌入 OpenMaus 对话或右侧工作栏时，自动读取 `window.mausbot.theme` 与 `ui/notifications/host-context-changed` 下发的 `--color-*` 变量，无需手动切换即可与宿主外框融为一体。
2. **表面层级、字体与圆角阶梯一致化**
   - **表面阶梯**：画布底 `--color-app` → 顶栏/侧栏/分区底 `--color-panel` → 拓扑节点卡 `--color-card` → 悬浮交互态 `--color-raised` / `--color-control` → 内嵌代码槽 `--color-inset`，面板交界统一使用 `0.5px` / `1px` `--color-edge`（`8% ink`）细分割线，取代悬浮毛玻璃块。
   - **画布点阵**：严格复用 `TeamCanvas.tsx` 公式 `radial-gradient(circle, color-mix(in srgb, var(--color-ink-secondary) 18%, transparent) 1px, transparent 1px)`，随视口平移与缩放实时联动（`24 * scale`）。
   - **字体与圆角**：采用 `Geist Variable`（字重 `415`，字距 `+0.012em`）与 `Geist Mono Variable`（`tabular-nums`）；遵循胶囊 `9999px`、控件 `6–8px`、节点卡 `12px`、覆盖/分层容器 `16px`、底部输入胶囊 `22px`、面板边缘 `0px` 的原生圆角阶梯。
   - **拓扑语义色**：使用 OpenMaus 原生 `--identity-blue`、`--identity-purple`、`--identity-teal`、`--identity-orange`、`--color-success`、`--color-warning`、`--color-danger` 表达覆盖包络、因果锥与稳固度塔，确保在深浅全皮肤下均满足 WCAG AA 对比度。

---

## 二、互动逻辑一体化：对齐 `TeamCanvas` + `MapComposer` + `window.mausbot`

| 交互维度 | OpenMaus 本体基准组件 | 拓扑画布一体化实现 |
| :--- | :--- | :--- |
| **触控板平移与捏合缩放** | `TeamCanvas.tsx` (L257–L270) | 双指滚动（普通 `wheel`）直接平滑平移画布；触控板双指捏合或 `⌘/Ctrl + 滚轮` 围绕光标定点缩放；画布空白处支持拖拽平移 |
| **键盘无障碍导航** | `TeamCanvas.tsx` (L419–L431) | 画布聚焦时支持 `← ↑ → ↓` 平移、`+`/`-` 缩放、`0` 一键适配视口、`Escape` 收起弹层或取消临时聚光 |
| **节点与分组直接拖拽排布** | `TeamCanvas.tsx` (L315, L172–L193) | 支持直接按住任意拓扑节点微调空间位置（超过 `5px` 阈值才捕获指针，不干扰单击选中），并通过 `window.mausbot.state` 跨会话持久化排布（支持一键重置） |
| **右下角缩放器** | `TeamCanvas.tsx` (L539–L543) | 原生三段式胶囊 `−` \| `100%`（点击自适应视口） \| `+` |
| **底部居中 `MapComposer` 协同胶囊** | `MapComposer.tsx` + `DataResultChip.tsx` | 底部居中悬浮 `22px` 原生输入胶囊：上方内嵌当前绑定的拓扑焦点芯片（可展开核验 `F_Context` 原文与 SHA-256 幂等折叠态），下方支持输入 `@` 呼出同僚/节点提及菜单，回车通过 `window.mausbot.send()` 直接向宿主对话派发指令并点亮目标卡片边框（`animate-sent-border`） |
| **回合上下文实时静默同步** | `shared/app-frame/helper.ts` + `server/chat-apps.ts` (`withAppContext`) | 切换站点、选中拓扑节点或编辑推进备注时，自动调用 `window.mausbot.setContext()` 将当前拓扑截面写入宿主 `message.app.context`，下一轮对话自动附带该拓扑语境且哈希未变时不重复刷屏 |
| **原生指点引用（Point Mode）兼容** | `shared/app-frame/point.ts` | 所有拓扑节点、开覆盖包络与分层容器均暴露稳定 `#id`、`data-testid` 与可读标题，用户在宿主点击「指点页面元素」即可直接框选任意拓扑结构作为聊天引用芯片 |
