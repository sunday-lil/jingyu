# 静屿 · DESIGN.md

> 版本：v2.8.2（2027-01-01） · 面向人、设计师与 AI 编码助手的设计契约
> 代码事实来源：`frontend/src/assets/styles/main.css`、`frontend/tailwind.config.js` 与下列组件的 scoped CSS。文档与实现冲突时以代码为准，并立即修正本文件。

---

## 1. 设计命题：雾海编辑风 / Tidal Editorial

静屿不是 SaaS 仪表盘，也不是通用 AI 落地页。它是一座放在雾海上的私人小岛，视觉应当像一本**留有呼吸的东方杂志**：

- **纸**：暖白、微颗粒、低对比纸面，而不是纯白玻璃或彩色渐变。
- **墨**：深墨绿-black 作为主行动与收束色，承担高级感和秩序。
- **苔**：青苔墨绿是唯一主强调色，用于行动、链接、焦点和当前态。
- **金**：旧金只做编号、细线、小面积装饰；不承担大段正文。
- **留白与节奏**：用细发丝线、编号、章节和大小对比建立层级；不靠堆阴影和再加一层圆角白卡。
- **东方而不古风**：宋体大字、印章字标、竖排小注、潮汐同心圆；不画祥云、不堆毛笔字、不做土味国潮。

**一句话验收**：截图缩成缩略图时仍能一眼认出是静屿——墨绿主卡、宋体大字、细金线、暖白纸面；而不是“套了模板的 AI 网站”。

### 参考来源与取舍

本轮参考了以下**设计原则**，不是复制它们的源码或皮肤：

| 参考 | 借用的原则 | 明确不做的 |
|---|---|---|
| [Component Gallery](https://component.gallery/) | 按组件角色对比设计系统，先确定交互状态与语义 | 不照搬任何大厂组件皮肤 |
| [Kage](https://kage.design/) | 编辑式构图、节奏、留白、局部高光 | 不复制第三方页面，不堆动效 |
| [Designsystemet](https://designsystemet.no/) | 设计令牌、可访问性状态、组件治理 | 不采用挪威政府视觉风格，不引入 React 依赖 |
| [Astryx](https://github.com/meta/astryx) / [shadcn/ui](https://ui.shadcn.com/docs) | 源码归项目、人和 AI 共用组件契约、`llms.txt`/显式规范 | 静屿是 Vue 3，不迁移 React，不为“AI 友好”重写框架 |
| [DESIGN.md 格式](https://www.designmd.co/)（Google Stitch 公开草案） | 用纯文本固定颜色、字体、间距与使用规则 | 不抄 Apple/Linear 等品牌 token，避免版权与风格失真 |
| [awesome-tested-design-skills](https://github.com/komako-workshop/awesome-tested-design-skills) | 用前后对比和规则约束减少模板感 | 不批量安装 Skills，不把社区对比当独立认证 |

> 本轮**没有引入新的 UI 运行时依赖**；仍为 Vue 3 + 现有 Tailwind 3.4 + 原生 scoped CSS。只借鉴原则，所有模板、样式、图形均为项目自有实现。

---

## 2. 颜色令牌

全部定义在 `frontend/src/assets/styles/main.css` 的 `:root`，Tailwind 的 `mist / ink / accent` 与其同步。

| 角色 | 变量 | 值 | 用法 |
|---|---|---|---|
| 纸面底 | `--color-bg-primary` | `#F6F2EA` | 页面底色、暖白光感 |
| 深纸 | `--color-bg-deep` | `#EFE9DE` | 分区、低对比底 |
| 卡片纸 | `--color-bg-card` | `#FFFCF6` | 抬起的纸面 |
| 主文字（墨） | `--color-text-primary` | `#24281F` | 标题、正文主色 |
| 次文字 | `--color-text-secondary` | `#4B4D3D` | 说明、图标 |
| 弱文字 | `--color-text-muted` | `#67624F` | 辅助信息；仍满足 4.5:1 |
| 发丝线 | `--color-line` / `--color-border` | `#D8CFBC` / `rgba(80,74,56,.14)` | 分隔线、卡片边 |
| 强边线 | `--color-border-strong` | `rgba(80,74,56,.26)` | 按钮、聚焦可交互边界 |
| 苔绿强调 | `--color-accent` | `#3E5C4B` | 主按钮、active、链接、波形 |
| 深苔 | `--color-accent-dark` | `#2C4537` | hover / 强调文字 |
| 苔绿柔光 | `--color-accent-soft` | `rgba(62,92,75,.10)` | active 背景、focus ring |
| 旧金 | `--color-gold` | `#82683A` | 编号、细线、kicker；在纸面 ≥ 4.7:1，不用作大段正文 |
| 深墨 | `--color-ink` | `#1D241C` | 主行动卡、深色横幅底 |
| 深底金字 | — | `#D8C6A0` / `#F7F3E9` | 深墨底上的装饰与正文，对比度 ≥ 5.5 |

**色彩规则**

1. 暖白底上不再使用旧的浅木色 `#B8A590 / #8B7B5E` 作为正文强调；它们对比度不足，现仅保留在历史文档与局部内联过渡中。
2. 五音色只作为**低饱和底色**出现：`#C9A792`（宫/土）、`#D4BE9E`（商/金）、`#9DB39A`（角/木）、`#CC9DA4`（徵/火）、`#96A9B6`（羽/水）、`#B2A7B9`（西洋）。使用时用 `color-mix(in srgb, var(--card-color) 66%, #FFFCF6)` 淡化，不能整块高饱和铺满。
3. 禁止大面积渐变和全站毛玻璃；渐变只用于主行动卡/深色横幅的纸面厚度，且角度固定 `120deg–150deg`。

---

## 3. 字体与节奏

| 用途 | 字体 | 规格 |
|---|---|---|
| 正文/UI | `var(--font-sans)`：PingFang SC / Microsoft YaHei 等系统无衬线 | 15px / 1.7；小字 ≥ 11px，不低对比 |
| 标题/宋体 | `var(--font-serif)`：`Songti SC, STSong, Noto Serif SC, SimSun, serif` | hero `clamp(88px, 11.6vw, 150px)`；章节 `clamp(30px, 3vw, 42px)`；卡片标题 17–22px |
| 拉丁/数字 | `var(--font-latin)`：Times New Roman / Georgia / 宋体 | 编号、时间、罗马数字，允许斜体与等宽数字 |
| 眉题/kicker | 无衬线或拉丁 | 9.5–11px，全大写，`letter-spacing: .22em–.30em`；仅做章节/辅助标签，不承担唯一关键信息 |

- **纯系统字体，零网络字体请求**。不要把 Google Fonts 加回来。
- Hero 大标题两字「静」「屿」并排，`屿` 用苔绿；大标题下方必须保留一句品牌诗「潮声不止，心安自屿。」
- 不在正文使用 `font-style: italic` 的中文（合成斜体难看）；斜体仅用于拉丁编号。

**间距/圆角/阴影**

| 令牌 | 值 | 说明 |
|---|---|---|
| `--radius-sm / md / lg / xl` | 6 / 10 / 16 / 24px | 卡片 14–18px；深色横幅 22–24px |
| `--shadow-sm` | `0 1px 2px … , 0 6px 16px -10px …` | 纸面默认，极轻 |
| `--shadow-md` | `0 2px 4px …, 0 18px 40px -24px …` | hover / 抬升 |
| `--shadow-lg / --shadow-float` | 大范围负扩散阴影 | 只用于 Hero、播放器、深色横幅 |
| 页面宽 | `1240px` | 桌面内边距 32px；平板 22px；手机 16px |
| 正文章节间距 | 桌面 `76–96px`，手机 `44–58px` | 用留白分组，不额外套容器 |

---

## 4. 组件契约

### 4.1 首页 `/`（`HomeView.vue` + `IslandFlipbook.vue`）

1. **品牌标题**：`IslandFlipbook` 顶部只放「静屿」一个 `h1`（宋体 clamp 64–112px，第二字用 accent 色），**标题上方不放任何小字、不给标题画方框**；标题下方保留品牌诗「潮声不止，心安自屿。」。全页唯一 `h1`。不再出现「五音·手记·呼吸」「向下散步」、kicker 或 01/02/03 编号。
2. **对开页（介绍 / 3D 浮岛）**：`.island-book__spread` 左页介绍文案（「为心，留一处留白。」+ 两行说明），右页 `HeroScene` 3D 浮岛；桌面 `0.85fr / 1.15fr` 左右分栏、发丝线分隔，平板/手机改为上下堆叠（文案在上、场景在下）。场景高度 440 / 380 / 320px。两块内容互不重叠。
3. **登录/注册板块**：仅未登录显示，位于品牌页之后、岛上指南之前；左一句引导，右「登录静屿」（ghost）+「注册 / 开启小岛」（primary）。登录后不再渲染。
4. **岛上指南**：一册纸面账本，消费 `islandGuide.js` 的 `PROFILE_GUIDE_SECTIONS`（`GUIDE_SECTIONS` 六模块 + 「我的」，共 7 项；v2.8.1 起含「我的」，v2.8.2 修正首页只渲染 6 项），顺序身心调理 → 琴音疗心 → 日记海岸 → 情绪日历 → 落叶花坊 → 屿上花田 → 我的；每行旧金编号 + 标题/描述 + 圆形 chevron；`button` 必须 `width:100%; text-align:left;`，`aria-expanded` 正确；展开后显示说明与 ≥44px 的直达链接。快捷键 `guideShortcuts` 不重复列其它模块：身心调理仅保留本模块入口，琴音疗心只列「先听一首 `/music/gong`」「西洋曲谱 `/music/western`」。
5. **功能板块**：七张卡与指南、全局导航同序；图标用 `JyIcon` 线稿（sun / listen / write / mood / shop / flower / badge），**不用单字或 emoji 代替**；卡片含标题、一行说明与奖励/玩法行。

**motion**：首页已无 GSAP 时间轴；章节标题用 IntersectionObserver 做字距 0.3em→0.08em 与上移 24px 入场（`.reveal-title`，reduced-motion 直接显示）。`.reveal-title` 初始态**只做 `letter-spacing` 与 `translateY`，不设 `opacity:0`**（v2.8.2 修正：脚本或观察器异常时标题仍可读）。卡片 hover 抬升 ≤5px，`prefers-reduced-motion` 关闭。新增动画不得设置永久 `opacity:0` 初始态。

### 4.2 全局导航（`AppLayout.vue`）

- **桌面 ≥1025px**：吸顶纸色顶栏，品牌为墨绿方印「静」+ 宋体「静屿」+ 拉丁 `Jingyu`；七个文字链接无图标，顺序固定为身心调理 → 琴音疗心 → 日记海岸 → 情绪日历 → 落叶花坊 → 屿上花田 → 我的（与首页功能板块、岛上指南一致），hover 显示短下划线，当前项 `is-active + aria-current="page"`。登录态右侧为线性铃铛、露水胶囊、离开；游客为「登录」「开启小岛」。
- **平板 769–1024px**：紧凑导航，只保留字标和短标签，不能挤出横向滚动。
- **手机 ≤768px**：固定纸面顶栏（52px，方印 + 字标）；底部浮起纸面胶囊 tabbar（距左右 12px、底 10px），固定五项「首页｜听曲｜日记｜心情｜更多」，每项 ≥48px；Active 用苔绿柔光 + 深苔文字。「更多」打开底部手账抽屉（两列四项，带 hint，顺序身心调理 → 落叶花坊 → 屿上花田 → 我的，v2.8.2 对齐全站顺序），焦点由 JS 管阱，Esc 关闭并归还到按钮。手机顶栏在播放器隐藏时的小播放按钮使用 `JyIcon`（play/pause）+ 截断曲名，不用 `▶/⏸` 字符。
- 顶栏/底栏的**交互图形用 SVG 或单色字标**，不再使用彩色 emoji。
- 预留高度：手机 `.main-content` 顶部 52px、底部 92px+safe-area；有播放器时底部 166px+safe-area。修改 tabbar 高度必须同步更新这些值并跑 smoke。

### 4.3 全局播放器（`GlobalPlayer.vue`）

- 悬浮纸面胶囊，桌面 `bottom:18px`、`max-width:880px`；手机 `bottom: calc(90px + env(safe-area-inset-bottom))`，必须在浮动 tabbar 之上，不重叠。
- 主按钮为苔绿实心圆（44px），上一首/下一首为单色 `‹ ›`，设置 `⋯`、关闭 `×`，均为真实按钮并带 `aria-label`。
- T1（2026-12-30）：普通控制按钮在桌面和手机的最小宽高统一为 44px；展开面板按钮最小高度 44px。保持图标字号、排列顺序、播放器定位与播放逻辑不变。
- 曲名宋体 15px；状态小字 muted；进度条用苔绿细线；面板沿用纸面分隔线。
- **唯一播放器**（v2.8.2 对齐）：曲目详情 `/music/:yin` 与西洋曲谱 `/music/western` 不再渲染第二套内联底部播放器，全部由 `GlobalPlayer` 承担（`MusicListView` 同）。两页曲目行是 `role="button" tabindex="0"`，Enter/Space 触发播放并带 `aria-label="播放 曲名"`；占位曲目（`playable === false`）标 `aria-disabled="true"` + `.is-disabled`，点击只提示「音频准备中」。
- 播放态/进度/关闭逻辑不得因样式改动而变化；`b_ui_smoke.py` 断言真实 `audio.paused`、手机播放器在 tabbar 上方。

### 4.4 琴音页 `/music`（`MusicListView.vue`）

1. **页首**：`kicker = JINGYU · SOUND ATLAS`，宋体大标题「琴音疗愈」（v2.8.1 起取代「以音，安顿此刻。」）+ 一句专业精简说明「以古琴五音为线索，选择适合当下状态的声音；用于放松与日常自我照料，不替代医疗建议。」+ 右侧「六」数字旁注；≤360px 隐藏旁注避免标题挤成三行。
2. **声音地图**：六张 `router-link.yin-card`（五音 + 西洋曲谱），不再用 `div@click`；每张有关键盘焦点、`href`。卡面：顶部编号 + 五行标签，右侧大字水印（宫/商/角/徵/羽/西），底部标题/描述/「入此音 ↗」。
3. **AI 辅助**：仍在 `.yin-grid` 之后；纸面横条 + 左侧旧金细线；输入框 `aria-label` 保留；桌面左右双列，平板/手机上下堆叠。与网格间距必须 ≥24px。
4. **身心调理**：深墨绿横幅 + 旧金 kicker + 米白按钮；不是原来的浅绿渐变卡。

### 4.5 其余页面功能位（v2.8.2 对齐）

1. **个人页 `/profile`**：头部「编辑」「通知」按钮与头像编辑角标用 `JyIcon`（edit / notification），不用 `✎` 或单字；露水/落叶资源卡用 `water` / `leaf`；「岛上足迹」6 张统计卡均为 `button.stat-card`（`write` / `mood` / `listen` / `flower` / `notification` / `badge`，28px）；「前往各处」6 个快捷入口与全站同序（身心调理 → 琴音疗心 → 日记海岸 → 情绪日历 → 落叶花坊 → 屿上花田）；「静屿使用指南」7 项，图标映射 `养→sun、琴→listen、记→write、心→mood、坊→shop、田→flower、我→badge`（与首页、导航一致）。
2. **通知中心 `/notifications`**：类型图标用 `JyIcon`（鼓励 `flower`、时光胶囊 `capsule`、系统 `notification`），每条为 `role="button" tabindex="0"` 可键盘打开。
3. **身心调理 `/music/therapy`**：结果卡图标用 `JyIcon`（`listen` / `sun` / `shop`，44px 圆容器），播放按钮用 `play` / `pause` 线稿图标 + 文案（正在播放 / 音频准备中 / 播放），不再用 emoji 或 `⏸▶`；打卡/预约成功只以文字 + 印章反馈，不拼 `✅`。
4. **时光胶囊 `/diary/capsule`**：页头「写一颗胶囊」（`write`）、「回收站」（`trash`）用 `JyIcon`；封存成功提示为纯文字「时光胶囊已封存，到期后会提醒你开启」。
5. **落叶花坊 `/shop`**：露水/落叶资源条、筛选 tab、商品成本位用 `JyIcon`（`water` / `leaf`），不再用 💧🍂；页面顺序为 PageHeader → 能量卡与资源条 → 花坊规则 → 资源筛选 → 商品分组。
6. **认证页**：找回密码与登录/注册共用全局 `.form-input`（8px 圆角、min-height 46px），页面内不再写覆盖圆角/内边距的 scoped `.form-input`。

---

## 5. 可访问性与状态

认证页卡头使用 36×36px 苔绿方印「静」（3px 圆角、18px 宋体、米白字）；404 使用 48×48px 方印「屿」（22px 宋体）。装饰方印标记 aria-hidden，不使用浮动动画。身心调理 h1 只保留文字，不改变结果卡内容。

- 所有可交互必须有可见 `:focus-visible`（苔绿 2px + offset 3px）；静音/禁用态不能只靠颜色区分。
- 可点击卡片优先使用 `<router-link>` / `<button>`；禁止给普通 `div` 增加 `@click` 而不提供键盘语义。v2.8.2 已把个人页统计卡统一为 `button.stat-card`（原 2 张 `div@click`）、通知项 `li` 补 `role="button" tabindex="0"` + Enter/Space、曲目行改 `role="button"`。
- 触控目标 ≥44×44 CSS px（底栏单项 ≥48px）。文字对比：正文/辅助文字 ≥4.5:1；大字 ≥3:1；旧金 `#82683A` 在纸面 4.7:1，深底旧金 `#D8C6A0` ≥5.5:1。
- 图标装饰统一 `aria-hidden="true"`；仅图标的控件必须 `aria-label`。
- 全站 `prefers-reduced-motion` 已统一降级：动画时长 0.01ms、关闭 hover 位移与滚动提示。
- 不能用 `overflow: hidden` 掩盖真实的横向溢出；必须在 320/390/768/769/1024/1280/1440 实测 `scrollWidth <= innerWidth`。

---

## 6. AI 改动流程（必须遵守）

1. 先读本文件、`frontend/src/assets/styles/main.css` 与目标组件的 scoped CSS；不要凭空发明另一套颜色/圆角。
2. 新样式优先用变量和 `.kicker / .section-title / .btn / .card` 原语；确有局部差异再写 scoped CSS。
3. 修改导航/首页/琴音页后至少运行：
   - `cd frontend && npm run build`
   - `python tests/e2e/b_ui_smoke.py`（导航、首页、触控、间距、播放器、琴音卡）
   - `python tests/e2e/b_player_smoke.py` / `b_player_deep_smoke.py`（涉及播放器时）
   - 全量 `python -m pytest -q tests`、其余 smoke 见 `README §7` / CI。
4. 同步更新 `DESIGN.md`（若设计令牌或组件契约变化）与 CHANGELOG/PROJECT_STATE；在同一个 commit 提交并推送。
5. 通过真实浏览器截图/布局度量核查：不能只凭“构建通过”宣称视觉完成。

---

## 7. 反模式清单（看到就改）

- ❌ 每个区域都套一个圆角 24px 的白色毛玻璃大卡，导致页面像组件库演示页。
- ❌ 彩色 emoji 作为导航/播放器/首屏主图的视觉中心（内容文案里的语义 emoji 可暂时保留，如日记提交按钮的既有标签）。
- ❌ 大量使用 `linear-gradient` 粉蓝紫、霓虹光晕、发光描边——静屿的“高级”是墨绿、纸面、留白和克制。
- ❌ 宋体只用于装饰而不承担标题；标题仍用粗黑体 + 极小字距。
- ❌ 新加一个浮层/按钮却忘记手机安全区和 tabbar 占位，导致被底栏或播放器盖住。
- ❌ 用第三方品牌 token 直接当静屿 token；`DESIGN.md` 可以引用方法，不能引用别人的品牌身份。

---

## 8. 变更记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v2.7.3 | 2026-12-26 | 首版 DESIGN.md：雾海编辑风令牌、全局导航/播放器、首页与琴音页契约、可访问性与 AI 改动流程。 |
| v2.8.0 | 2026-12-31 | 新增「潮汐手账」升级契约 §9：昼夜令牌、潮汐过场、印章反馈、线稿图标、Hero 昼夜/视差、琴音音染、页面收口与未测项边界。 |
| v2.8.1 | 2027-01-01 | 重写 §4.1 首页契约（品牌对开页 → 登录/注册 → 岛上指南 → 功能板块）、§4.2 导航顺序、§4.4 琴音页标题；线稿图标改为已接入；补记日记本/时光胶囊分家、树种扩充与昵称禁 emoji。 |
| v2.8.2 | 2027-01-01 | UI 对齐契约：首页指南 7 项含「我的」、`.reveal-title` 不设 `opacity:0`、抽屉顺序、唯一播放器与曲目行键盘语义、个人页统计卡 `button.stat-card` 与快捷入口同序、新增 §4.5 其余页面功能位图标；删除 EmojiIcon/twemoji/@iconify 依赖（`@vueuse/motion` 保留）。 |


---

## 9. 「潮汐手账」升级契约（v2.8.0）

- **时段令牌**：`--tide-dawn-wash rgba(236,214,196,.35)`、`--tide-day-wash rgba(246,242,234,0)`、`--tide-dusk-wash rgba(214,176,130,.28)`、`--tide-night-wash rgba(36,48,56,.55)`、`--ease-tide cubic-bezier(.65,0,.35,1)`、`--dur-tide 720ms`；`useIslandTime()` 本地时间 6–10 晨、10–17 昼、17–20 暮、其余夜，5 分钟刷新，支持 `?phase=` 测试覆盖；根 `AppLayout` 带 `data-phase`，CSS 映射 `--phase-wash`。
- **潮汐过场**：主内容层 z-index 40，播放器 z70 不受影响；360ms 覆盖 + 360ms 收回，中点切页并聚焦新 h1（`tabindex=-1`、`preventScroll`）；reduced-motion 即时切换且不渲染遮罩。
- **印章反馈**：`useSeal().stamp(text)` 全局单实例；`SealStamp` 右下（播放器/手机底栏上方），苔绿方印 `#3E5C4B`、米白 28px 宋体、−3°；出现 420ms scale1.35→1 / rotate−6→−3，停留 1.4s；reduced-motion 无过渡。已接入日记存、心情记、种花种。
- **线稿图标**：`JyIcon.vue` 24×24、stroke currentColor、1.5px、圆角端点，30 枚清单见 `paths.js`；已接入全局导航、手机底栏、播放器、首页功能板块与指南、个人页统计/资源/指南、通知、身心调理结果卡、胶囊页头按钮、花坊资源条/筛选/成本、曲目列表禁用态以外的所有功能位。依赖状态（v2.8.2）：`EmojiIcon.vue`、`twemoji-icons.js`、`scripts/extract_twemoji.mjs` 已删除，`@iconify-json/twemoji` 与 `@iconify/vue` 已从 `package.json`/锁文件移除；`@vueuse/motion` **保留**（`main.js` 仍注册 `MotionPlugin`，模板未使用 `v-motion`，是否移除需单独跑构建与过渡验证后再定）。内容文案里的语义 emoji（心情表情、头像、花朵阶段、写作页发布选项标签）保留。
- **首页 Hero**：昼夜雾/光颜色 3 秒插值、夜间桌面与手机均启用 4 盏暖黄点光（负责人 2026-12-31 拍板手机端对齐）、前 600px 桌面相机视差与字标上移淡出；手机关闭视差。三张入口卡桌面 `2fr 1fr`（听占左列两行），平板/手机回退；三章 72px 旧金 0.18 水印、IntersectionObserver 字距 0.3em→0.08em。
- **琴音音染**：详情页顶部 240px radial-gradient 使用 `YIN_INFO` 低饱和色；播放时透明度随 AudioVisualizer 只读 `energy` 呼吸，停止/暂停回落。
- **页面收口**：日记时间轴发丝线；心情月历低饱和色块与纯 SVG 月度折线；商店竖版标本卡；个人页横版名片（40px 数字）；认证桌面左剪影右表单；胶囊开启折角展开。
- **夜间全站覆盖**：`.app-shell[data-phase="night"]` 在纸面底色混入 9% `--tide-night-wash`，覆盖全部内容页；卡片与文字保持原纸面配色，避免低对比；Hero 与花田另有自身时段氛围。P3 已落地：N1 `.btn:disabled`/`[aria-busy]`、N2 `EmptyState.vue`（日记列表试点）、N3 字号令牌 `--text-xs..--text-xl`、N4 `PageHeader.vue`（调理/花坊/花田/心情四页接入，T8 作废）、N5 `.ui-skeleton`（通知/日记加载态）；N6 大文件拆分暂缓，需独立结构重构与逐像素对比。
- **验收基线与未完成项**：见 `docs/UI_IMPLEMENTATION_STATUS.md`；未测项（Lighthouse、低端机 fps、实体设备）不得写成通过。
- **v2.8.1 首页与日记收尾**：首页按 §4.1 重排；日记海岸区分「日记本」（`kind=note`，`GET /api/diary/mine?kind=note`）与「时光胶囊」（`kind=capsule`，`GET /api/diary/capsule?timed_only=true`），旧历史数据不删除；落叶花坊新增枫树、柳树、桂树（14 花种 / 31 件商品），花坊规则位于商品列表之前（能量卡之后）；昵称不接受 emoji（注册页与个人页提示 + 后端统一校验）。
- **v2.8.2 UI 对齐（详见 §4.5）**：首页「岛上指南」改为渲染 `PROFILE_GUIDE_SECTIONS`（7 项，补回「我的」），删掉琴音疗心快捷入口里重复的「身心调理」；`.reveal-title` 去掉 `opacity:0`；个人页头部按钮/头像角标改 `JyIcon`、6 张统计卡统一 `button.stat-card`、快捷入口按全站顺序重排、指南图标映射与首页一致（身心调理=`sun`）；手机「更多」抽屉顺序对齐；通知/调理结果卡/胶囊页头/花坊资源与成本位改 `JyIcon`；曲目详情与西洋页删除重复内联播放器、曲目行补键盘语义；找回密码页删除覆盖全局 `.form-input` 的 scoped 样式。
