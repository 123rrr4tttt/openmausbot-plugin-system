# Wave 2.2 审核 · 视觉极简现代化与用户工作流（观象）

- 日期：2026-11-30 18:10（China time）
- 性质：**严格只读**。未改源码、未改打包产物、未触碰 `/Applications/OpenMausBot.app`。
- 审阅对象（行数为审阅时实测）：
  - [ui-suite/index.html](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html)（3,833 行）
  - [ProbeManifoldDrawer.tsx](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx)（4,898 行）
  - [PluginContextPill.tsx](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/PluginContextPill.tsx)（658 行）
  - [PluginsPanel.tsx](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/PluginsPanel.tsx)（856 行）
- 方法：静态源码盘点（grep 计数 + 关键段逐行阅读）。**未做**浏览器实机截图走查，下文的“首屏观感”结论来自模板结构推断。

## 1. 总判断

去方框化、非网格力场、皮肤令牌三条铁律已基本落实（抽屉顶栏/透镜条/检视器均为无卡片排版，`box-shadow` 在抽屉中为 0）。当前主要问题已不在“框”，而在**语言与控件密度**：

1. **默认视口暴露了开发者视角**：顶栏 + 透镜条在首屏同时露出 9–12 个可点控件，其中约一半（松弛力场、调参、膜面、G 算子、辅助边、语境层、释放锚定、图例、皮肤切换）属于调试或展示项。
2. **数学/工程内部术语直出 UI**：`Θ₁ · 9+1`、`φ=`、`ΔE≥`、`α=`、`Čech 交集神经`、`L1–L4 稳固度诊断纤维（open_world=true · adopted=false）`、`幂等折叠`、`#sha7` 等出现在用户可见文字中（统计：index.html 45 处、Drawer 27 处术语命中）。
3. **核心任务没有直达入口**：用户最常做的“看瓶颈/待办、打开关联文件、跳到节点”目前都只能靠在画布上目视寻找；没有待办队列、没有可点击的文件链接、搜索只做过滤不做定位。
4. **后端可以替前端多做事**：前端在每次热同步后拉取整包快照（`live-data.json` 约 556 KB），并在客户端自行推算“陈旧/前沿”。这些都可以下沉成后端的增量与预计算，前端反而更轻。

## 2. 控件与元素盘点（实测）

| 指标 | index.html | Drawer.tsx | Pill.tsx | PluginsPanel.tsx |
|---|---:|---:|---:|---:|
| `<button>` 出现次数 | 31 | 29 | 4 | 11 |
| range 滑杆（模板） | 1（按 spec 展开 9+10） | 1（同上） | 0 | 0 |
| `<select>` | 2 | 2 | 0 | 0 |
| border 声明 | 67 | 30 | 4 | 2 |
| box-shadow | 4 | 0 | 0 | 0 |
| 数学/内部术语命中 | 45 | 27 | 0（但有 SHA/幂等文案） | 0 |
| `useState` | — | 40 | — | — |

**首屏常驻控件（Drawer 默认态）**：站点 select、regime 标签、热同步徽标、筛选框、阅读视距/全局全览（2）、松弛、调参、刷新、展开检视、全屏、关闭 → 顶栏 **11 项**；透镜条右侧再加辅助边、膜面(n)、G 算子、语境层、释放锚点 **最多 5 项**；画布底部图例 + 缩放 3 键。合计默认可见交互/徽标 **约 20 项**。

**调参浮层**：5 预设 + 9 主滑杆 + 4 颜色模式 + 10 细项滑杆 + 直链/重置/关闭 = **31 个控件**，另有 `演化 α=`、`ΔE≥`、`φ=…零叠字` 三个实时数值读数。

**字号离散度**：Drawer 共用 10 种字号（9 / 9.5 / 10 / 10.5 / 11 / 11.5 / 12 / 12.5 / 13 / 14 px），其中 ≤11.5px 占 67/80；`font-mono` 57 处。index.html 同样有 12 种字号。层级靠“小一号 + 灰一档”区分，导致整体偏碎、偏小。

## 3. 视觉噪音与术语（逐处）

| # | 位置 | 现状 | 问题 | 建议 |
|---|---|---|---|---|
| N1 | Drawer [L2827](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L2827)、[L4174](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L4174)、[L4191](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L4191) | `Θ₁ · 9+1`、“9+1 正交调参面板” | 内部设计编号直出 | 标题只写“显示”；编号留在代码注释与 docs |
| N2 | Drawer [L2646](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L2628-L2653)；index [L2477-L2480](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L2477-L2480) | `φ=0.30 · 37/52 零叠字`、`有效 φ`、`目标 φ` | 诊断读数 | 改为“显示 37/52 个标题”，φ 只进开发者模式 |
| N3 | Drawer [L4265-L4267](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L4265-L4267)、[L4301](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L4301) | `演化 α=0.12 / 已休眠 0%CPU`、`ΔE≥` | 性能/色彩学读数 | 删除；需要时进开发者模式 |
| N4 | Drawer [L4258-L4298](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L4258-L4298) | “Ⅰ 力场与几何 / Ⅱ 悉数与聚光 / Ⅲ 色差与反差”+ 3 条分割线 | 罗马数字分组 + 分割线 = 冗余层级 | 去分割线，组名改“布局 / 细节 / 颜色” |
| N5 | index [L895-L918](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L895-L918) | 滑杆名“算子刚度、簇胞内聚、弧膜张力、悉数度、前沿聚光、锥外退晕、色差跨度”；hint 内含 `κ T_op T_law Procrustes OKLCH tanh` | 用户无法从名字预期效果 | 用结果命名：“紧凑度、分组聚拢、线条弯曲、细节量、突出当前进度、非焦点淡化、颜色区分度、对比度” |
| N6 | 透镜条图例 index [L2586-L2591](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L2586-L2591)；Drawer [L4404-L4464](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L4404-L4464) | `开覆盖凸包 / Čech 交集神经 / τ≤0 0-截断 / Sp 稳定 / ⇒Δ 松弛缺口 / U_i` | 图例本身需要图例 | 主图例只保留“依赖 / 被依赖 / 冲突 / 陈旧”；数学图例收入“?”悬浮卡 |
| N7 | index [L2569](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L2569) | 顶栏 `n 学说 · n G · n SQ` | 首屏计数徽章 | 删除；改为单个进度“18/24 完成” |
| N8 | Drawer 检视器 [L4769](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L4769)；index [L2694](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L2694) | `L1–L4 稳固度诊断纤维（open_world=true · adopted=false）` | 原始字段名 | 标题“验证深度”，四段条保留，字段名进 tooltip |
| N9 | Pill [L486-L512](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/PluginContextPill.tsx#L486-L512) | 胶囊内依次：图标、`site:target`、标题、`· 学说族`、`⚠Δ`、`✓幂等折叠` 或 `#sha7`、箭头，再加 3 个圆形按钮 | 一个输入框上方的胶囊塞了 7 段信息 | 只留“图标 + 标题（无标题时用 target）+ ×”；学说族/SHA 进展开预览；⚠ 保留但改为单个彩点 |
| N10 | index [L2760-L2763](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L2757-L2767) | 语境预览含“SHA-256 折叠态”复选框（模拟开关） | 测试开关进入用户界面 | 移入开发者模式 |
| N11 | 文案 | “松弛力场”“释放锚定/锚点”“语境域/语境层”（两端用词不一致）、“展开检视/显示详情”（同一功能两种叫法） | 双端术语漂移 | 统一为“重新布局”“取消固定”“上下文”“详情” |
| N12 | 字号/等宽 | 10 种字号、57 处 mono | 碎、小 | 收敛为 3 级：12（辅助）/ 13（正文）/ 15（标题）；mono 只用于 ID 与路径 |
| N13 | 边框 | 顶栏、透镜条、调参浮层、检视器、检视器分节各有 `border-*`；index 67 处 border 声明 | 分割线叠加形成隐性网格 | 顶栏与透镜条合并后只保留 1 条 hairline；检视器分节改用留白（16–20px）代替 border-b |

## 4. 控件收敛与渐进披露

### 4.1 分类

| 控件 | 现位置 | 类别 | 处置 |
|---|---|---|---|
| 站点切换 | 顶栏左 | 高频 | 保留，合并进“⌘K 跳转”也可达 |
| 搜索 | 顶栏右 | 高频 | 保留，升级为“搜索 + 定位”（见 §5） |
| 详情面板开关 | 顶栏右 | 高频 | 保留，改为图标；选中节点时自动打开 |
| 阅读视距 / 全局全览 | 顶栏右（文字双按钮） | 中频 | 并入缩放区：`− 100% +` 旁加一个“适配全部”图标；默认 auto 不必露出模式名 |
| 关闭 / 全屏 | 顶栏右 | 宿主级 | 保留图标 |
| 刷新快照 | 顶栏右 | 低频（热同步已在线时无用） | 仅在“离线/只读”状态出现 |
| 热同步徽标 | 顶栏左 | 状态 | 在线时不显示；只在离线/降级时显示一个琥珀点 + tooltip |
| 松弛力场 | 顶栏右 | 调试 | 收入“…”菜单（重新布局） |
| 调参 | 顶栏右 | 低频 | 收入“…”菜单 → “显示设置”；`;` 快捷键保留 |
| 皮肤切换（index） | 顶栏右 | 宿主级 | 删除：宿主 OpenMaus 已有主题设置，独立 Studio 下才保留在“…”菜单 |
| 辅助边 / 膜面 / G 算子 / 语境层 | 透镜条右 | 展示层开关 | 合并为“…”菜单中的“图层”子菜单（多选），默认按站点类型给出合理值 |
| 释放锚点 | 透镜条右 | 条件出现 | 保留条件出现，但改为画布左下的轻提示“3 个节点已固定 · 取消”，不占透镜条 |
| 图例按钮（index） | 透镜条右 | 低频 | 合并到画布右下“?” |
| 预设 5 档 | 调参浮层 | 中频 | 提升为浮层唯一首屏内容：舒展 / 均衡 / 紧凑 / 聚焦 / 全显 |
| 9 主滑杆 | 调参浮层 | 低频 | 默认只露 3 根：密度、细节量、非焦点淡化；其余 6 根进“更多” |
| 4 颜色模式 | 调参浮层 | 中频 | 保留为一行分段控件，标签改“状态 / 层级 / 分组 / 距离” |
| 10 细项滑杆 | 调参“细项微调” | 调试 | 仅开发者模式（`?dev=1` 或设置开关）可见 |
| 直链复制 / 重置 | 调参浮层头 | 低频 | 保留，但直链移入“…”菜单（“复制当前视图链接”） |

### 4.2 收敛结果（Drawer 默认态）

- 顶栏：`站点 ▾ · 18/24 完成` ｜ `搜索…` `详情` `…` `⤢` `×` → **6 项**（原 11）。
- 透镜条：只剩透镜 tab（下划线），右侧无按钮 → **0 个开关**（原最多 5）。
- 画布：右下 `− 100% + ⊡ ?`；左下仅在有固定节点时出现一行提示。
- 调参浮层首屏：5 预设 + 颜色分段 + 3 滑杆 = **9 个控件**（原 31）。
- 默认可见控件总数：约 20 → **约 11**。

### 4.3 开发者模式

引入单一开关（URL `?dev=1` 或设置项），统一承载：φ/α/ΔE 读数、细项 10 滑杆、SHA-256 折叠模拟、`theory-geometry/1` 原始字段、数学图例全集、松弛力场。这样测试（冒烟 83 项中的 data-probe-* 选择器）仍可通过 dev 模式命中，用户态保持干净。**需同步修改冒烟测试的前置条件**，由实施方（绘境/巧匠）评估。

## 5. 用户核心任务链路

| 任务 | 现链路 | 摩擦 | 改法 |
|---|---|---|---|
| T1 看清全貌与瓶颈 | 打开 → 画布自动布局 → 用户肉眼找红/琥珀点 | 没有“哪里卡住”的列表；完成度只在 fibration 站点顶栏小字出现（index [L2568](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L2568)） | 详情面板空选中态改为**概览**：完成度环 + “阻塞 n / 陈旧 n / 进行中 n”三行可点列表 |
| T2 定位待办 / 陈旧项 | stale 仅体现为节点颜色（index [L1903-L1969](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L1903-L1969)；Drawer [L2299-L2307](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L2299-L2307)、[L3113-L3162](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L3113-L3162)） | 无列表、无排序、无“下一项”；色彩编码切换后陈旧信号甚至会被覆盖 | 增加透镜“待处理”（第一个 tab），并在概览列表里按“阻塞下游数”排序；`J/K` 在待处理项间跳转 |
| T3 查看关联文件 / 依赖 | 详情里“关联原稿截面”是 mono 纯文本（index [L2715-L2719](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L2715-L2719)），依赖只列前 5 条 ID（[L2709-L2712](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L2709-L2712)） | 不能点开文件、不能复制路径、依赖 ID 不能点跳 | 路径变为可点链接（宿主内用 OpenMaus 文件预览，Studio 内复制路径）；依赖行可点跳转并显示标题而不是 ID；超出 5 条给“显示全部” |
| T4 快速切站点 / 搜索定位 | 站点 select + 搜索框只做过滤重绘（index [L2957-L2961](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L2957-L2961)；Drawer [L2763](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L2763)） | 搜不到结果列表，Enter 不聚焦；跨站点搜不到 | **⌘K 命令面板**：一个输入框同时搜站点、节点（跨站点）、文件路径和命令（重新布局、切换图层）；Enter 跳转并居中选中 |
| T5 把节点带进对话 | 选中 → “设为焦点” → 胶囊出现在输入框上方 | 胶囊信息过载（N9）；index 内嵌输入条与宿主输入条两套 | 胶囊精简；详情头部按钮改名“在对话中引用” |

**需要反转的“为展示数学概念而牺牲实用性”的设计**：

1. 色彩编码默认按“状态”是对的，但“截断阶次 / 学说族 / 测地势”与状态平级展示，用户切走后丢失进度信号 → 非状态编码下，陈旧/阻塞仍以节点外圈小点叠加显示。
2. 图例优先解释几何（凸包、神经、膜面）而非业务含义（依赖、冲突、陈旧）→ 反转顺序。
3. 透镜条先给“全部 / view:P0 …”等结构视角，没有“待处理”业务视角 → 增加并置首。
4. 详情面板首块是“范围界定/完成判据”，学说几何、L1–L4 纤维随后 → 顺序改为：状态 + 下一步 → 依赖（可点）→ 关联文件（可点）→ 完成判据 → 备注 →（折叠）学说几何与验证深度。

## 6. 后端：更多工作增益，而非资源负担

| # | 现状（证据） | 负担 | 后端增益方案 |
|---|---|---|---|
| B1 | 热同步 `hello` 发现任意站点 SHA 变化即 `pullSnapshot()` 拉整包（index [L3570-L3600](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L3570-L3600)）；离线回退 `live-data.json` 约 556 KB | 一处改动 → 全量下载 + 全量重算布局 | `/api/probe/snapshot?since=<sha-map>` 只返回变化站点；支持 ETag/304 与 gzip |
| B2 | 陈旧/前沿/阻塞由前端遍历 `check.stale_observations` 与边集自行推算（见 T2 行号） | 每次渲染重复计算，且两端实现各一份 | daemon 预计算 `attention`：`[{site,id,kind:stale|blocked|frontier, blocks_downstream:n, since}]`，随 SSE 推送；前端只展示 |
| B3 | Drawer SSE 失败后无限重连，退避上限 20 s（Drawer [L1430-L1545](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L1430-L1545)）；index 版上限 4 次（[L3561](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L3561)） | daemon 不在时宿主每 20 s 一次无效连接；两端策略不一致 | 统一为“有限次 + 窗口重新获得焦点/可见时再试”（`visibilitychange`） |
| B4 | 力场 rAF 循环已有 auto-sleep（Drawer [L1265-L1286](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L1265-L1286)）——良好 | 冷启动时仍在前端从零求解 | daemon 在快照中附带上次收敛坐标（按站点 SHA 缓存），前端热启动，首帧即稳定、无抖动 |
| B5 | 调参浮层 `backdrop-filter: blur(14px)`（Drawer [L4179](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/openmausbot-src/src/components/ProbeManifoldDrawer.tsx#L4177-L4181)；index [L668-L669](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L668-L669)）叠在持续重绘的 SVG 上 | 力场演化期间每帧重算模糊，GPU 占用高 | 改为不透明 `--color-panel` 背景（同样现代，零成本） |
| B6 | 搜索每次按键都 `renderCanvas` 全量重绘（index [L2959-L2961](file:///Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/ui-suite/index.html#L2957-L2961)） | 大站点打字卡顿 | 前端 80–120 ms 防抖；跨站点搜索交给 daemon 的轻量索引（`/api/probe/search?q=`），与 ⌘K 共用 |
| B7 | 文件引用只给路径字符串 | 用户得自己去找文件 | daemon 解析为 `{path, exists, mtime, heading_anchor}`，前端据此显示“已删除/近期修改”并可直接打开 |

## 7. 优先级清单

### P0（直接影响“简洁”与“能用”，建议本波完成）

1. 顶栏收敛到 6 项，透镜条清空开关，图层/松弛/调参/直链收入“…”菜单（§4.1、§4.2）。
2. 用户可见文本去术语：N1、N2、N3、N7、N8、N9、N10 全部移出用户态；滑杆改结果命名（N5）。
3. 引入开发者模式开关承载所有诊断读数与细项滑杆，并同步调整冒烟测试前置条件（§4.3）。
4. 关联文件与依赖改为可点击（T3）。
5. 去掉调参浮层 `backdrop-filter`（B5）。

### P1（工作流增益）

1. “待处理”透镜 + 详情面板空选中态概览（T1、T2），后端提供 `attention` 预计算（B2）。
2. ⌘K 命令面板：跨站点节点/文件/命令（T4、B6）。
3. 增量快照 + ETag/gzip（B1）；SSE 重连策略统一（B3）。
4. 字号收敛为 3 级、mono 仅限 ID/路径（N12）；分割线改留白（N13）。
5. 胶囊精简（N9）与“在对话中引用”命名统一（N11、T5）。

### P2（打磨）

1. 收敛坐标缓存热启动（B4）。
2. 图例改为业务优先 + “?” 悬浮卡（N6、反转 2）。
3. 非状态色彩编码下叠加陈旧/阻塞外圈点（反转 1）。
4. 文件引用元数据（B7）。
5. index.html 与 Drawer 双实现文案/策略对齐的自动检查（一份文案字典 + 一份同步策略常量，从 `shared/probe-manifold/` 导出）。

## 8. 重排方案（Drawer，宽 760px）

```
┌ 顶栏 42px（单条 hairline）────────────────────────────────────────┐
│ ◎ omb-evolution ▾   18/24 完成          [搜索 ⌘K]  详情  …  ⤢  × │
├ 透镜 30px（仅下划线 tab，无右侧按钮）──────────────────────────────┤
│ 待处理 3   全部   P0   P1                                         │
├──────────────────────────────────────────┬─────────────────────────┤
│                                          │ 详情（296px，留白分节） │
│          连续力场画布（无网格）           │ 未选中：概览            │
│                                          │  ◔ 75%                  │
│                                          │  阻塞 1 · 陈旧 2 · 进行 3│
│                                          │ 选中：状态 + 下一步      │
│ 3 个节点已固定 · 取消        − 100% + ⊡ ? │  依赖 / 文件（可点）     │
└──────────────────────────────────────────┴─────────────────────────┘
“…” 菜单：重新布局 · 图层 ▸ · 显示设置 (;) · 复制视图链接 · 开发者模式
```

（上图仅示意分区，不代表实现使用方框或网格；画布内仍为测地弧 + 凸包包络。）

## 9. 未验证与风险

- 未在浏览器内实机渲染核对首屏截图；控件计数基于模板静态分析，条件渲染项按“最多出现”计。
- B1/B2/B6/B7 需要 daemon 端改动，接口形态需拓维/枢接确认；本报告只给出需求侧形态。
- 开发者模式会影响现有 83 项冒烟与 420 项 Vitest 中依赖默认可见 `data-probe-*` 选择器的用例，需实施方评估改动面。
- 本审核未覆盖 `Probe-Topological-Studio.html` 离线内联版（应与 index.html 同步处理）。
