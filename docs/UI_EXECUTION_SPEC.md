# 静屿 · UI 设计执行规范（执行 AI 无偏差手册）

> 版本：v2.7.10（2026-12-30） · 适用对象：按本文件执行 UI 改动的 AI / 开发者
> 上位契约：[DESIGN.md](../DESIGN.md)（设计原则与最高约束，冲突时以 DESIGN.md 为准）
> 代码事实来源：`frontend/src/assets/styles/main.css`、`frontend/tailwind.config.js`、`frontend/src/components/AppLayout.vue`、`frontend/src/components/GlobalPlayer.vue`、`frontend/src/views/**`
> 本文所有数值均从当前代码抽取；改代码前先核对，数值过期以代码为准并立刻回写本文。

---

## 0. 给执行者的硬指令（先读这一节）

1. **你是执行者，不是重新设计师。** 只做本文列出的改动；本文没写的，先停手，把"待决问题"列出来，不许自创风格、自创颜色、自创组件库。
2. **开工前必读顺序**：`DESIGN.md` → 本文 → `frontend/src/assets/styles/main.css` → 目标组件/页面的 `<style scoped>`。
3. **零新依赖**：不得新增 npm 包、图标库、UI 库、字体 CDN、CSS 框架；不得引入 Google Fonts。
4. **一个视觉事实只有一个来源**：颜色/圆角/阴影/缓动一律引用 `main.css` 的 CSS 变量；不得在 scoped CSS 里写新的十六进制色值（下面"特例清单"除外）。
5. **所有页面改动必须自测并过验收清单（§9）**，不许只凭 `npm run build` 通过就宣称完成。
6. **改完必须同步文档**：改动若涉及设计令牌/组件契约，更新 `DESIGN.md` 与本文；同步 `docs/CHANGELOG.md`、`docs/PROJECT_STATE.md`；同一 commit 提交并 push（规则见 `AGENTS.md`）。
7. **优先级**：先做 §10 的 P0/P1，P2 按需；禁止在 P0/P1 未完成时引入新风格实验。

---

## 1. 设计身份（不可偏离）

**雾海编辑风 / Tidal Editorial**：一座放在雾海上的私人小岛，视觉像一本留有呼吸的东方杂志。

- **纸**：暖白、微颗粒、低对比纸面（`#F6F2EA`），不是纯白玻璃卡。
- **墨**：深墨绿-black（`#1D241C`）承担主行动卡、深色横幅、收束。
- **苔**：青苔墨绿（`#3E5C4B`）是唯一主强调色：主按钮、链接、当前态、焦点、波形。
- **金**：旧金（`#82683A` / 深底 `#D8C6A0`）只做编号、细线、kicker、小面积装饰，不承担大段正文。
- **留白与节奏**：发丝线、编号、章节（01/02/03…）、大小对比建立层级；不靠堆阴影、不靠再叠一层圆角白卡。
- **东方而不古风**：宋体大字、印章字标、竖排小注、潮汐同心圆；不画祥云、不堆毛笔字、不做土味国潮。

**缩略图验收**：截图缩到 120×80 仍能一眼认出是静屿——墨绿主卡 + 宋体大字 + 细金线 + 暖白纸面，而不是"套了模板的 AI 网站"。

---

## 2. 设计令牌（唯一真源，来自 `main.css :root`）

### 2.1 颜色

| 角色 | 变量 | 值 | 用在哪 / 禁止用在哪 |
|---|---|---|---|
| 页面底 | `--color-bg-primary` | `#F6F2EA` | html/body 底色 |
| 深纸 | `--color-bg-deep` | `#EFE9DE` | 分区、低对比底 |
| 卡片纸 | `--color-bg-card` | `#FFFCF6` | 抬起的纸面 |
| 悬停纸 | `--color-bg-card-hover` | `#FFFDF9` | 卡片 hover |
| 主文字 | `--color-text-primary` | `#24281F` | 标题、正文 |
| 次文字 | `--color-text-secondary` | `#4B4D3D` | 说明、图标 |
| 弱文字 | `--color-text-muted` | `#67624F` | 辅助信息（纸面上仍 ≥4.5:1） |
| 发丝线 | `--color-border` | `rgba(80,74,56,0.14)` | 分隔线、卡片边 |
| 强边线 | `--color-border-strong` | `rgba(80,74,56,0.26)` | 按钮、输入框、可交互边界 |
| 实线 | `--color-line` | `#D8CFBC` | 分隔实线 |
| 苔绿强调 | `--color-accent` | `#3E5C4B` | 主按钮实心、active、链接、波形、focus |
| 深苔 | `--color-accent-dark` | `#2C4537` | hover、强调文字 |
| 苔绿柔光 | `--color-accent-soft` | `rgba(62,92,75,0.10)` | active 背景、focus ring 底 |
| 苔绿环 | `--color-accent-ring` | `rgba(62,92,75,0.35)` | 卡片 hover 边框 |
| 旧金 | `--color-gold` | `#82683A` | 编号、kicker、细线；不写大段正文 |
| 旧金柔光 | `--color-gold-soft` | `rgba(130,104,58,0.12)` | 旧金底纹 |
| 深墨 | `--color-ink` | `#1D241C` | 主行动卡、深色横幅底、通知徽标底 |

**深底专用色**（只用在深墨/深绿底上，不得挪到纸面）：
- 正文 `#F6F1E6` / 标题 `#FAF6EC` / 按钮面 `#F7F3E9`（深底实心按钮或主按钮文字）
- 装饰金 `#D8C6A0`（≥5.5:1）
- 深底 hover 亮面 `#FFFDF7`（深底米白按钮 hover）
- 主按钮文字 `#FBF8F0`（accent 底上）

**禁止色**：粉蓝紫渐变、霓虹光晕、发光描边、大面积纯白 `#FFFFFF`、旧浅木色 `#B8A590` / `#8B7B5E` 作正文强调。

### 2.2 五音低饱和底色（仅用于琴音卡等"声音标本"）

| 音 | 变量值 | 说明 |
|---|---|---|
| 宫 | `#C9A792` | 土 |
| 商 | `#D4BE9E` | 金 |
| 角 | `#9DB39A` | 木 |
| 徵 | `#CC9DA4` | 火 |
| 羽 | `#96A9B6` | 水 |
| 西洋 | `#B2A7B9` | 曲谱 |

用法（固定）：`--card-color` 设为上表值；卡片背景 = `linear-gradient(150deg, color-mix(in srgb, var(--card-color) 66%, #FFFCF6) 0%, color-mix(in srgb, var(--card-color) 28%, #FFFCF6) 52%, #FFFCF6 100%)`；**禁止整块高饱和铺满**。
⚠️ 偏差：`tailwind.config.js` 里的 `gong/shang/jue/zhi/yu`（`#E8B8A8` 等）是旧的高饱和值，与 DESIGN.md §2 冲突 —— **禁止新增使用**；新增代码只用 §2.2 的低饱和值和 `--card-color`。

### 2.3 字体

```css
--font-sans:  "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Source Han Sans SC", -apple-system, BlinkMacSystemFont, sans-serif;
--font-serif: "Songti SC", "STSong", "Noto Serif SC", "Source Han Serif SC", "SimSun", "Microsoft YaHei", serif;
--font-latin: "Times New Roman", "Georgia", "Songti SC", serif;
```

- **零网络字体**。不得加 `@font-face` 外链、不得引 Google Fonts。
- 正文/UI 用 sans；**标题/卡片标题/引文/曲名用 serif**；拉丁编号/时间/罗马数字用 latin + `font-variant-numeric: tabular-nums`（斜体仅限拉丁编号）。
- **中文禁止 `font-style: italic`**（合成斜体）。
- 基准：`html, body { font-size: 15px; line-height: 1.7; }`。

### 2.4 字号阶梯（只允许取这些档位）

| 档 | 字号 | 字重 | 行高 | 字距 | 用途 |
|---|---|---|---|---|---|
| micro | 9.5–10.5px | 600 | 1.6 | .18–.30em | 英文 kicker、卡面索引、深底装饰 |
| caption | 11–12px | 400 | 1.5–1.8 | .04–.08em | 弱文字、标签、卡片描述、底栏 label（10px） |
| body-sm | 12.5–13.5px | 400 | 1.7–1.95 | .02–.04em | 说明文字、页首副题 |
| body | 14–15px | 400 | 1.7 | .02–.06em | 正文、导航链接（14px）、输入（15px） |
| title-sm | 17–20px | 500–600 | 1.3–1.5 | .06–.12em | 卡片标题、抽屉标题（22）、导航字标（20） |
| title | 21–25px | 500–600 | 1.2–1.4 | .08–.12em | 区块标题（22–25） |
| section | `clamp(30px, 3vw, 42px)` | 500 | 1.12 | .04em | 首页章节标题 `.section-title` |
| page-hero | `clamp(38px, 5vw, 62px)` | 500 | 1.16 | .06–.08em | 琴音页大标题（手机固定 35px，平板 46px） |
| hero | `clamp(88px, 11.6vw, 150px)` | 500 | 1.12 | .04em | 首页「静屿」两字 |

- 字重只用 400 / 500 / 600；不得用 700+ 粗黑体。
- 宋体大字字距 `.04em–.12em`，不得压缩到 0。
- 小字不得低于 9.5px；正文类不得低于 12px（手机 11px 是卡片描述下限）。

### 2.5 间距（基数 4px）

允许档位：4 / 6 / 8 / 10 / 12 / 14 / 16 / 18 / 20 / 22 / 24 / 28 / 32 / 34 / 36 / 40 / 44 / 52 / 60 / 76 / 86 / 96 / 100 px。

| 场景 | 数值 |
|---|---|
| 页面容器 `max-width` | `1240px`，居中 |
| 页面内边距 · 桌面 | `22px 32px 100px` |
| 页面内边距 · 平板 | `18px 22px 88px` |
| 页面内边距 · 手机 | `12px 16px 56px` |
| 顶栏内层 | 桌面 `max-width 1320px; padding 12px 40px`；平板 `10px 22px` |
| 页首块（music-header 基准） | `padding 30px 0 34px; margin-bottom 30px; border-bottom 1px solid var(--color-border-strong)` |
| 首页区块节奏 | 主动作区 `margin 76px 0 86px`；模块区 `margin 0 0 96px` |
| 卡片内边距 | 标准 `22px 24px`；紧凑 `14px`；hero 理念卡 `28px 28px 22px 30px` |
| 栅格间距 | 卡片网格 16px（琴音卡 18px、手机 11px）；两栏分区 52px |

### 2.6 圆角

| 令牌 | 值 | 用在哪 |
|---|---|---|
| `--radius-xs` | 4px | focus 圆角、标签 |
| `--radius-sm` | 6px | 紧凑元素、旧输入框 |
| `--radius-md` | 10px | 抽屉菜单项、普通按钮块 |
| `--radius-lg` | 16px | 标准卡片 |
| `--radius-xl` | 24px | 大容器、抽屉顶角（实际用 28px） |
| 特例 | 琴音卡 `18px`、深色横幅 `22px`、移动抽屉 `28px 28px 0 0`、品牌印章 `3px`、胶囊 `999px` |

统一规则（新代码）：**卡片 16px；琴音卡 18px；深色横幅 22px；输入框 8px；主按钮胶囊 999px（表单内嵌按钮与输入框同高 8px）；品牌印章 3px**。不要出现 12px、20px、14px 之类无来源圆角。

### 2.7 阴影与表面

```css
--surface-paper: linear-gradient(180deg, rgba(255,252,246,.94), rgba(250,246,238,.86));
--shadow-sm:  0 1px 2px rgba(36,40,31,.04), 0 6px 16px -10px rgba(36,40,31,.18);   /* 默认纸面 */
--shadow-md:  0 2px 4px rgba(36,40,31,.05), 0 18px 40px -24px rgba(36,40,31,.3);    /* hover/抬升 */
--shadow-lg:  0 30px 80px -40px rgba(36,40,31,.45);
--shadow-float: 0 20px 60px -30px rgba(20,30,22,.55);                                /* Hero/播放器/浮层 */
```

- `.card`：`background: var(--surface-paper); border: 1px solid var(--color-border); border-radius: var(--radius-lg); box-shadow: var(--shadow-sm)`；`.card--flush` 去掉阴影、用 `--color-bg-card`。
- 局部卡片阴影允许（琴音卡 `0 20px 44px -36px rgba(36,40,31,.4)`，hover `0 30px 56px -30px rgba(36,40,31,.42)`）。
- **禁止**：全站毛玻璃（仅顶栏/底栏/播放器/抽屉遮罩可用 `backdrop-filter`，且只此四处）、霓虹 glow、多层叠阴影。

### 2.8 动效令牌与时长

| 令牌 | 值 |
|---|---|
| `--ease-apple` | `cubic-bezier(0.16, 1, 0.3, 1)` |
| `--ease-soft` | `cubic-bezier(0.22, 1, 0.36, 1)` |
| 页面过渡 | `opacity .4s` + `translateY(10px → 0)`，离开 `translateY(-8px)` |
| 卡片 hover | `translateY(-5px)`，`0.45s var(--ease-apple)` |
| 播放器主按钮 hover | `scale(1.03)` |
| 按钮/链接 hover | `0.25s var(--ease-soft)`；主按钮 `0.3s` |
| 抽屉 | `opacity .3s` + `translateY(100% → 0)` |
| 减少动效 | `@media (prefers-reduced-motion: reduce)` 全局把时长降到 `0.01ms`，由 main.css 统一兜底，不得移除 |

**GSAP/Three.js 规则**：只做入场位移，不得设置永久 `opacity: 0` 初始态；`prefers-reduced-motion` 下关闭倾斜/漂浮/视差。

### 2.9 层叠（z-index）

| 层 | 值 |
|---|---|
| 氛围背景 `AmbientBackground` | `-1`（fixed inset 0） |
| 页面内容 | `1` |
| 顶栏 / 平板导航 / 手机顶栏 / 手机底栏 | `50` |
| 「更多」抽屉遮罩与面板 | `60` |
| 全局播放器 | `70` |

---

## 3. 断点与响应式

| 档 | 宽度 | 导航形态 | 页面内边距 |
|---|---|---|---|
| 手机 | `≤768px` | 52px 固定顶栏 + 底部浮动胶囊 tabbar（5 项） | `12px 16px 56px` |
| 平板 | `769–1024px` | 紧凑顶栏（字标 + 短标签） | `18px 22px 88px` |
| 桌面 | `≥1025px` | 完整顶栏（品牌 + 7 链接 + 用户区） | `22px 32px 100px` |

- 工具类 `.mobile-only / .tablet-only / .desktop-only / .tablet-and-up / .tablet-and-down / .mobile-and-up` 已定义在 main.css，直接用。
- 额外断点：`≤360px` 隐藏琴音页数字旁注（`.music-header__aside`）。
- **禁止用 `overflow: hidden` 掩盖真实横向溢出**；必须在 320 / 390 / 768 / 769 / 1024 / 1280 / 1440 七个宽度实测 `scrollWidth <= innerWidth`。
- **禁止改底部 tabbar 高度而不同步占位**：手机 `.main-content` 必须 `padding-top: 52px; padding-bottom: calc(92px + env(safe-area-inset-bottom))`；有播放器时 `calc(166px + env(safe-area-inset-bottom))`；桌面/平板有播放器时 `padding-bottom: 82px`。

---

## 4. 全局壳层（`AppLayout.vue`，数值为现状契约）

### 4.1 桌面顶栏（≥1025px）
- `position: sticky; top: 0; z-index: 50; background: rgba(246,242,234,.82); backdrop-filter: blur(18px) saturate(120%); border-bottom: 1px solid var(--color-border)`。
- 品牌：方印 `30×30` `border-radius: 3px`、`background: var(--color-accent)`、字 `静` 15px 宋体、`color: #F7F3E9`、内描边 `inset 0 0 0 1px rgba(255,255,255,.18)`，hover 旋转 `-6deg`；字标「静屿」20px 宋体 600 字距 `.24em`；拉丁 `Jingyu` 10px 大写 `.32em` muted，左侧 `1px var(--color-line)` 分隔、padding-left 10。
- 链接（`navItems.slice(1)`，7 个）：`padding: 10px 13px; font-size: 14px; letter-spacing: .06em; color: var(--color-text-secondary)`；hover 变 `--color-text-primary`；下划线 `::after` 1px `--color-accent`，`left/right: 13px; bottom: 4px`，`scaleX(0)`，hover `scaleX(0.6)`，active `scaleX(1)`；active 文字 `--color-accent-dark` + `font-weight: 600` + `aria-current="page"`。
- 用户区（右）：铃铛按钮 `36×36` 圆形、内嵌 19px 线稿 SVG 铃铛、未读徽标（`min-width 17px; height 17px; border-radius 9px; background: var(--color-ink); color: #F7F3E9; font 10px latin; border 1px solid var(--color-bg-primary)`，>99 显示 `99+`）；露水胶囊（`min-height: 34px; padding: 0 12px; border: 1px solid var(--color-border-strong); border-radius: 999px; background: rgba(255,252,246,.6)`，内 7px accent 圆点 + 「露水」11px + 数字 14px latin tabular）；「离开」文本按钮 13px muted，min-height 34。游客：「登录」文本 13px（min-height 34，padding 0 8）、「开启小岛」胶囊（min-height 34; padding 0 16; accent 底；文字 13px）。

### 4.2 平板顶栏（769–1024px）
- 结构：字标 + 紧凑链接（8 项去掉首页的 7 个，短标签 11px，`padding: 6px 8px`，纵向 flex）+ 用户区。
- `background: rgba(246,242,234,.9); backdrop-filter: blur(16px);` 品牌字标 18px 字距 `.2em`；内层 `padding: 10px 22px; gap: 16px`。
- 不得挤出横向滚动；窄平板不显示英文名与露水文字。

### 4.3 手机顶栏（≤768px）
- 固定 `height: 52px`（`padding-top: env(safe-area-inset-top)` 额外叠加）、`padding: 0 18px`、`background: rgba(246,242,234,.88); backdrop-filter: blur(16px) saturate(120%); border-bottom: 1px solid var(--color-border)`。
- 左：方印 `26×26`（字 13px）+「静屿」17px 宋体 600 `.24em`。
- 右：铃铛 `32×32`（徽标 15px）、露水胶囊 min-height 30、离开/登录 12px（登录 600 accent-dark）。
- `fullscreen` 路由（`meta.fullscreen`：写日记专注态等）隐藏顶栏/底栏、主内容占满视口。

### 4.4 手机底部 tabbar（≤768px）
- 固定五项、顺序固定：**首页｜听曲｜日记｜心情｜更多**。前四项是 `<router-link>`；「更多」是 `<button aria-haspopup="dialog" aria-expanded>`。
- 容器：`position: fixed; left: 12px; right: 12px; bottom: 10px; z-index: 50; background: rgba(255,252,246,.93); backdrop-filter: blur(20px) saturate(125%); border: 1px solid var(--color-border-strong); border-radius: 22px; padding: 7px 6px calc(7px + env(safe-area-inset-bottom)); box-shadow: 0 18px 44px -18px rgba(28,34,26,.38), inset 0 1px 0 rgba(255,255,255,.6)`。
- 单项：`flex: 1; min-height: 48px; padding: 4px 6px; border-radius: 15px; flex-direction: column; gap: 2px`；图标是宋体单字（`屿 琴 记 心`、更多用 `✦`），19px 600；label 10px `.08em`；非激活色 `--color-text-muted`；激活 `background: var(--color-accent-soft); color: var(--color-accent-dark)`，图标 `translateY(-1px)`。
- 「更多」抽屉（`v-if` + `<Transition name="drawer">`）：遮罩 `inset: 0; z-index: 60; background: rgba(29,36,28,.42); backdrop-filter: blur(5px)`；面板底部对齐、`width: 100%; max-height: 82dvh; border-radius: 28px 28px 0 0; padding: 10px 20px calc(24px + env(safe-area-inset-bottom)); background: var(--surface-paper), var(--color-bg-primary)`；顶部 grabber `34×3` 圆角 3；标题「更多目的地」22px 宋体 500 `.16em`；关闭按钮 `36×36` 圆形细边；菜单两列（`grid-template-columns: 1fr 1fr; gap: 10px`），每项 `min-height: 76px; padding: 14px; border-radius: var(--radius-md)`，左侧 38px 圆形字标 + 右侧宋体 15px 标题 + 11px hint；激活态 `--color-accent-soft` + `--color-accent` 边框。
- 交互（必须保持）：打开锁 `body overflow: hidden`；打开后焦点进抽屉（关闭按钮）；`Esc` 关闭并把焦点还给「更多」；`Tab` 在抽屉内循环；路由变化自动关闭；点击遮罩关闭。
- 抽屉内四项：我的（岛屿与统计）/ 屿上花田（种下你的花）/ 落叶花坊（落叶换花种）/ 身心调理（古琴 · 八段锦 · 好物）。

### 4.5 全局播放器（`GlobalPlayer.vue`）
- 仅当 `player.current` 存在时渲染，`role="region" aria-label="全站播放器"`。
- 定位：`position: fixed; z-index: 70; left: 50%; transform: translateX(-50%); bottom: 18px; width: min(880px, calc(100vw - 24px)); padding: 10px 16px; border-radius: 26px; background: rgba(255,252,246,.92); border: 1px solid var(--color-border-strong); backdrop-filter: blur(20px) saturate(125%); box-shadow: 0 24px 60px -26px rgba(20,28,20,.55), inset 0 1px 0 rgba(255,255,255,.7)`。
- 手机：`bottom: calc(90px + env(safe-area-inset-bottom))`（必须在浮动 tabbar 之上）、`width: calc(100vw - 20px); padding: 8px 10px; border-radius: 22px`；隐藏进度条与时间。
- 控件：主按钮苔绿实心圆 `44×44`（`#F7F3E9` 图标 15px，hover `scale(1.03)`）；上一首/下一首 `‹ ›` 26px latin；`⋯` 与 `×` 19px muted；其余按钮最小命中 `36×36`（**P1：改为 ≥44，见 §10**）。
- 曲名宋体 15px 600 `.06em` 单行省略；状态 10.5px muted `.08em`；进度条 `width: 120px; height: 3px`，底 `rgba(80,74,56,.15)`，填充 `--color-accent`；时间 11px latin tabular。
- 展开面板：`border-top: 1px solid var(--color-border); margin-top: 10px; padding-top: 12px; display: grid; gap: 10px`，内部 `.btn--ghost` 缩到 `padding: 7px 12px; min-height: 34px; font-size: 12px`。
- **不得改动播放逻辑**（播放态、进度、关闭、定时、收藏、音量）；`b_player_smoke.py` / `b_player_deep_smoke.py` 会断言真实 `audio.paused` 与手机播放器在 tabbar 之上。

---

## 5. 基础组件契约

### 5.1 按钮
| 类 | 规格 |
|---|---|
| `.btn` | `inline-flex; align-items:center; justify-content:center; gap: 8px; padding: 12px 24px; border-radius: 999px; min-height: 44px; font-weight: 500; letter-spacing: .04em; transition: all .3s` |
| `.btn--primary` | 底 `--color-accent`，字 `#FBF8F0`；hover 底 `--color-accent-dark` + `box-shadow: 0 14px 28px -16px rgba(28,56,40,.7)` |
| `.btn--ghost` | 透明底，字 `--color-text-secondary`，`1px solid var(--color-border-strong)`；hover 边框与文字切 `--color-accent` / `--color-accent-dark` |
| 深底米白 CTA（therapy-entry 风格） | `min-height: 44px; padding: 0 20px; border-radius: 999px; background: #F4EEE1; color: #1D241C; font-family: var(--font-serif); font-size: 13.5px; font-weight: 500; letter-spacing: .08em`；hover `#FFFDF7` + `translateY(-2px)` |
| 表单内嵌按钮（`.ai-section__btn`） | `min-height: 46px; padding: 0 20px; border-radius: 8px; background: var(--color-accent); color: #F7F3E9; border: 1px solid var(--color-accent); font-family: var(--font-serif); font-size: 13.5px; font-weight: 500; letter-spacing: .06em`；hover accent-dark + `translateY(-1px)`；disabled `opacity: .55; cursor: not-allowed` |
| 文本链接（`quiet-link` 类） | `min-height: 44px; padding: 0 2px 0 18px; font-size: 13px`；箭头 hover `translate(2px, -2px)` |

- 规则：一张卡片只允许一个主动作；同一屏内 accent 实心按钮 ≤2 个（且必须有主次差异）；无图标按钮不得出现 emoji。
- 触控命中区一律 ≥44×44 CSS px。

### 5.2 卡片
- 标准 `.card`（§2.7）用于内容块；**不要**每个区块都套 `.card`，首页模块卡/琴音卡是自绘纸面卡。
- 琴音卡 `.yin-card`（完整规格见 §6.2）。
- 首页主动作卡 `.quick-action`：`min-height: 148px; padding: 24px; gap: 18px`，圆角 16px；墨绿主卡（`.quick-action--listen`）必须有潮汐同心圆与米白大字 `听`/标题 20px；hover 抬升 ≤5px；disabled `opacity: .72; cursor: wait`。
- 模块卡 `.module-card`：`min-height: 124px; padding: 22px 24px; gap: 18px`；左侧 23px 单字字标（宋体，`m.color` 低饱和底），右侧标题 19px 宋体 + 描述 + 奖励行（`·` 前金色细线）+ 斜体拉丁序号 + 圆形箭头。

### 5.3 输入框
```css
.form-input {
  width: 100%; padding: 12px 16px; background: rgba(255,252,246,.9);
  border: 1px solid var(--color-border); border-radius: 6px; color: var(--color-text-primary);
  transition: all .3s var(--ease-soft);
}
.form-input:focus { outline: none; border-color: var(--color-accent); background: #FFFDF8; box-shadow: 0 0 0 3px var(--color-accent-soft); }
```
- 统一新输入：`border-radius: 8px`（P1 合并，见 §10）、`min-height: 46px`、focus 同款 3px 苔绿柔光环；placeholder 用 `rgba(103,98,79,.7)`。
- label 用 `aria-label` 或 `<label for>`；错误提示用文字 + `role="alert"`，不得只靠红色。

### 5.4 眉题 / 标题 / 编号
- `.kicker`：`inline-flex; align-items:center; gap:10px; font-size:11px; font-weight:600; letter-spacing:.28em; uppercase; color: var(--color-accent)`；`::before` 22×1px 当前色 70%。
- `.section-title`：`font-family: var(--font-serif); font-size: clamp(30px,3vw,42px); font-weight: 500; line-height: 1.12; letter-spacing: .04em`。
- `.display`：宋体 500 / 1.12 / .04em；`.lede`：宋体 17px / 1.9 / `--color-text-secondary`；`.numeral`：latin、tabular、italic、`--color-gold`。
- 编号用旧金斜体拉丁（`01 / 02 / 03`），配 `·` 或细线分隔，不配 emoji。

### 5.5 焦点与状态
- 全局 `:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 3px; border-radius: 4px }`；顶栏/底栏/播放器用 `offset: 2px`。
- 禁用态：`opacity` + `cursor: not-allowed`，不能只变颜色；加载态用文字（`加载中…`）或省略号，不用旋转 spinner 之外的第三方图标。
- 选中文本 `::selection { background: rgba(62,92,75,.2) }`。

### 5.6 提示条 / Toast
- 深色底（`--color-ink` 或 accent-dark）圆角 12px，文字 `#F7F3E9` 12–13px；`role="status"`；播放器 toast 定位在播放器上方（桌面 `bottom: 88px`，手机 `bottom: 154px`）。

---

## 6. 页面级布局规格

### 6.1 首页 `/`（`HomeView.vue`）
**顺序固定：Hero → 01 主动作 → 02 探索目录 → 03 岛上指南 → 未登录收束（仅游客可见）。**

1. **Hero** `.hero`：`min-height: 610px`；背景 `HeroScene`（height 620px）+ 左侧纸色渐隐蒙层 `.hero__veil`；内容网格 `grid-template-columns: minmax(0,1fr) 350px; gap: 40px; padding: 54px 60px 78px`。
   - 眉题行：44px 线稿海icon + `JINGYU —— 心灵渡口` 11px 大写 `.2em` + 右侧「此刻 · {{dayPart}}」。
   - `h1.hero-title` 全页唯一：两字「静」「屿」并排，`font-size: clamp(88px, 11.6vw, 150px)`，`屿` 用 `--color-accent`；**紧接品牌诗「潮声不止，心安自屿。」18px 宋体**（不得删）。
   - 细线徽记行：`max-width: 340px`，两侧 1px 发丝线 + `EST. 2026 · A QUIET ISLAND` 9.5px。
   - 右侧理念卡 `.hero__intro`：`max-width: 350px; padding: 28px 28px 22px 30px`，纸面 + 左侧旧金竖线；kicker 10px、lead 22px 宋体、body 13px、meta 三词 11.5px（五音/手记/呼吸）。
   - 底部胶囊滚动提示：`min-height: 38px; padding: 6px 8px 6px 16px; font-size: 11px`。
2. **01 / Begin 主动作** `.quick-section`：`margin: 76px 0 86px`；标题行右侧 `quiet-link`「我的岛屿 →」；网格 `grid-template-columns: 1.25fr 1fr 1fr; gap: 16px`；三卡固定为：先听（墨绿主卡，点击播放且可回退到 `/music`）、写日记、记下今天心情。文字不超两行，desc 12px，序号 12px 旧金斜体。
3. **02 / Explore 探索目录** `.module-section`：`margin: 0 0 96px`；网格 `grid-template-columns: 1.18fr 1fr; gap: 52px`；第一组「记录与舒缓」（I，记/心/养），第二组「照料这座岛」（II，坊/田）；桌面 `.module-group--2 { transform: translateX(44px) }`，平板/手机归零；组标题 18px 宋体 + 罗马数字 14px 旧金 + hint 11.5px。
4. **03 / Field Notes 岛上指南** `.guide-section`：整份纸面账本；每行 `button.guide-card__head` 必须 `width: 100%; text-align: left`，含旧金编号 + 标题/描述 + 圆形 chevron（展开旋转）；`aria-expanded` 正确；展开区含描述行与直达链接（`.guide-card__action`，min-height ≥44px）。
5. **未登录收束** `.guest-cta`：深墨绿横幅 + 旧金 kicker（`YOUR ISLAND AWAITS`）+ 宋体标题 + 米白主按钮「开启我的岛」+ ghost「已有账号」；不得改成普通白卡。
6. 动效：GSAP 仅入场位移；不得设置永久 `opacity: 0`。

### 6.2 琴音页 `/music`（`MusicListView.vue`，基准页面）
1. 页首 `.music-header`：`display: flex; justify-content: space-between; align-items: flex-end; gap: 32px; padding: 30px 0 34px; margin-bottom: 30px; border-bottom: 1px solid var(--color-border-strong)`；左：kicker `JINGYU · SOUND ATLAS` + `h1`「以音，安顿此刻。」（`clamp(38px,5vw,62px)` 宋体 500 / 1.16 / .08em）+ 副题 13.5px / 1.95；右旁注：数字「六」46px 宋体 accent + 标签 `种声音 / WU YIN · FIVE TONES` 10px latin `.18em` muted，左侧 1px 分隔线。
2. `.yin-grid`：桌面 3 列 × 2 行，`gap: 18px`；平板 2 列（`gap: 16px`）；手机 2 列（`gap: 11px`）；≤360px 隐藏旁注。
3. `.yin-card`（必须是 `<router-link>`，不得用 `div@click`）：
   - `min-height: 252px`（平板 238 / 手机 206）；`padding: 22px 24px 22px`（手机 `15px 14px 16px`）；`border-radius: 18px`（手机 15px）；`overflow: hidden; isolation: isolate`。
   - 背景用 §2.2 公式（`--card-color` 在脚本里按五音设置；西洋卡 `#E7E1E8 → #F3EFEA → #FFFCF6`）；`border: 1px solid rgba(80,74,56,.14)`；`box-shadow: 0 20px 44px -36px rgba(36,40,31,.4)`。
   - `::before` 同心圆环：`right: -70px; top: -90px; width/height: 220px; border-radius: 50%; border: 1px solid rgba(36,40,31,.1); box-shadow: 0 0 0 24px rgba(255,255,255,.12), 0 0 0 48px rgba(255,255,255,.08)`。
   - 顶部行：索引 `01 / GONG` 10.5px latin tabular（斜体序号旧金）+ 五行标签（宋体 11px，`padding: 4px 9px; border-radius: 999px; border: 1px solid rgba(44,69,55,.18); background: rgba(255,252,246,.46)`）。
   - 大字水印（宫/商/角/徵/羽/西）：`position: absolute; right: 20px; top: 46px; font-family: var(--font-serif); font-size: 116px; font-weight: 500; color: rgba(29,36,28,.2)`（西洋 104px）；hover `translate(-4px,-7px)` + `rgba(44,69,55,.34)`。
   - 底部正文：`padding-top: 74px; max-width: 78%`；标题 21px 宋体 600 `.12em`；描述 12.5px / 1.7；「入此音 ↗」12px 宋体 accent-dark + 下边框 hover 出现、箭头 `translate(2px,-2px)`。
   - hover：卡片 `translateY(-5px)`、边框 `--color-accent-ring`、阴影加深；`focus-visible: 2px accent, offset 3px`。
4. 可选 AI 区 `.ai-section`：`margin: 36px 0 52px`；内层两列 `minmax(0,.95fr) minmax(0,1.1fr); gap: 28px; padding: 28px 32px; border-radius: 18px; background: rgba(255,252,246,.76); border: 1px solid var(--color-border-strong)`；左侧 2px 旧金竖线（top/bottom 24px）；kicker 9.5px 金 `.24em`；标题 23px 宋体；副题 12px muted max 42ch；输入 46px + 按钮 46px；平板/手机单列，手机输入行改纵向、按钮 100% 宽。
5. 身心调理入口 `.therapy-entry`：深墨绿横幅 `linear-gradient(120deg, #1D241C 0%, #27372C 62%, #334C3D 100%)`，`border-radius: 22px; padding: 34px 38px`；金色 kicker `BODY & MIND · 身心同调` 9px `.26em` 左上角；标题 25px 宋体米白；描述 12.5px `rgba(246,241,230,.68)`；右侧米白胶囊按钮「去调理 ↗」；右上角金色同心圆装饰；手机纵向堆叠、按钮 100%。

### 6.3 其余页面（统一骨架，逐页对齐琴音页）
所有二级页面必须共用同一**页面骨架**：

```
<div class="{page}-view">            max-width:1240px; margin:0 auto; padding:22px 32px 100px（平板 18 22 88 / 手机 12 16 56）
  <header class="{page}-header">     bottom-border 1px var(--color-border-strong); padding 30px 0 34px; margin-bottom 30px
    <span class="kicker">…</span>    11px accent .28em
    <h1 class="{page}-header__title"> 宋体 500; clamp(38px,5vw,62px)（或该页既有值）；页面唯一 h1
    <p class="{page}-verse|__sub">    13.5px / 1.95 secondary
  </header>
  … 内容区块，间距 24–36px，卡片 16px 圆角
</div>
```

| 路由 | 页面 | 页首标题 | 关键内容（保持现状，不得重构信息架构） |
|---|---|---|---|
| `/music/:yin`、`/music/western` | 琴音详情 / 西洋曲谱 | 曲目/音名主题 | 大字形 + 曲目列表 + 播放按钮；播放走 `playerStore`，不新写 audio |
| `/music/therapy` | 身心调理 | 「身心调理」（**去掉 h1 里的 🧘 前缀**） | 古琴/八段锦/好物分块；深墨绿收束块 |
| `/diary` | 日记海岸 | 「日记海岸」 | 列表 + 写日记入口 + 拾瓶/胶囊/回收站入口 |
| `/diary/write` | 写日记 | 无全局导航干扰（专注态） | 输入区获得焦点时隐藏播放器视觉（`.main-content--fullscreen` 规则） |
| `/diary/pick`、`/diary/capsule`、`/diary/trash` | 拾瓶/时光胶囊/回收站 | 各自标题 | 沿用纸面卡与发丝线 |
| `/calendar` | 情绪日历 | 「情绪日历」 | 月历网格 + 今日记录；单元格 ≥44px 触控 |
| `/garden` | 屿上花田 | 「屿上花田」 | 花田画布 + 浇水/收获动作；Canvas/CSS 动画尊重 reduced-motion |
| `/shop` | 落叶花坊 | 「落叶花坊」 | 露水/落叶余额 + 商品卡（16px 圆角纸面） |
| `/profile` | 我的 | — | hero + 统计卡；头像编辑图标改单色 SVG（**去掉 ✎ / emoji**） |
| `/notifications` | 通知 | 「通知」 | 未读圆点 + 列表分隔线 |
| `/login`、`/register`、`/forgot-password` | 登录/注册/忘记密码 | 宋体标题 | 纸面卡片 + `.form-input`；卡头图标改方印式单色字（**去掉 🧘 等 emoji**） |
| `*`（404） | 未找到 | 宋体标题 | 单色字标 + 「返回首页」胶囊按钮（**去掉 🏝 类 emoji**）；可加回 `/music` 的次要链接 |

---

## 7. 文案与内容调性

- 语气：克制、第二人称、不说教、不喊口号、不堆感叹号；按钮用动词（开启我的岛 / 入此音 / 去调理 / 写日记）。
- 中文标点全角；英文/数字用半角；中英混排两侧不加空格（与现状一致）：`JINGYU · SOUND ATLAS` 用间隔号 `·`。
- 标题层级：每页唯一 `h1`；章节 `h2`；卡片组 `h3`；不得跳级。
- emoji 只允许出现在**内容语义**处（如心情标签），**不得**出现在顶栏、底栏、播放器、h1、按钮、卡片装饰位。
- 装饰符号用单色：`↗ → ← ↑ ↓ · ✦ ‹ › ⋯ ×`。

---

## 8. 可访问性（硬性）

- 触控目标 ≥44×44（底栏单项 ≥48；琴音卡整卡可点）；**当前播放器 36px 按钮是 P1 待修项**。
- 所有可交互必须有可见 `:focus-visible`（2px accent，offset 2–3px），不得 `outline: none` 而无替代。
- 可点击卡片用 `<router-link>` / `<button>`；禁止裸 `div@click`。
- 图标装饰 `aria-hidden="true"`；仅图标控件必须有 `aria-label`；展开类控件有 `aria-expanded`；当前页 `aria-current="page"`；对话框 `role="dialog" aria-modal="true"` + 焦点阱 + Esc。
- 对比度：正文/辅助 ≥4.5:1；大字 ≥3:1；旧金 `#82683A` 在纸面 4.7:1；深底旧金 `#D8C6A0` ≥5.5:1。禁用态不能只靠颜色区分。
- `prefers-reduced-motion` 全站降级不可移除；Three.js/Canvas 动效在减少动效时静止。
- 表单：label 关联、错误 `role="alert"`、loading/disabled 用 `disabled` 属性而非仅样式。

---

## 9. 验收清单（执行者改完逐项自检并贴结果）

**构建与测试**
- [ ] `cd frontend && npm run build` 通过，无 warning 新增（`static/dist/` 成功更新）。
- [ ] `python tests/e2e/b_ui_smoke.py` 通过（导航、首页、触控、间距、播放器、琴音卡）。
- [ ] 涉及播放器时：`python tests/e2e/b_player_smoke.py`、`python tests/e2e/b_player_deep_smoke.py` 通过。
- [ ] 布局：`python tests/e2e/b12_layout_smoke.py` 通过。
- [ ] `python -m pytest -q tests` 全绿；`node tests/test_player_intervals.mjs` 输出 `PLAYER_INTERVALS_OK`（未动播放逻辑可略）。
- [ ] 浏览器控制台 0 error / 0 pageerror。

**视觉与布局断言（七宽度 320 / 390 / 768 / 769 / 1024 / 1280 / 1440）**
- [ ] 每宽度 `document.documentElement.scrollWidth <= window.innerWidth`（无横向滚动）。
- [ ] 首页 hero 两字并排、品牌诗在、右侧理念卡不与标题重叠；琴音卡 0 重叠。
- [ ] 激活导航项 `aria-current="page"` 正确（含子路由映射：`/diary/write → 日记`、`/music/western → 听曲`）。
- [ ] 手机：顶栏 52px、底栏 5 项、每项 ≥48px、点击「更多」抽屉打开、Esc 关闭且焦点回按钮；有播放器时主内容底部占位为 `166px + safe-area`，播放器在底栏上方不重叠。
- [ ] 弹层/浮层不遮挡主要内容（`main-content` 占位公式未被破坏）。
- [ ] 文字对比：抽检 muted 文字、深底文字、旧金编号 ≥4.5:1。
- [ ] 键盘 Tab 走通：顶栏 → 主内容 → 底栏/播放器；焦点环可见。

**文案与一致性**
- [ ] `h1` 每页唯一；无 emoji 出现在顶栏/底栏/播放器/h1/按钮。
- [ ] 无新增十六进制色值（除 §2.1/§2.2 特例）；无新增网络字体请求（Network 面板零外域字体）。
- [ ] 所有新组件引用的圆角/阴影来自 §2.6/§2.7 允许档位。

---

## 10. 当前偏差与改进清单（按优先级执行）

> 这些是从代码里实测出来的偏差；执行时按顺序修，修完在本文勾掉。

### P0（无阻塞项）
当前无阻塞发布的缺陷。不要为了"优化"而重写页面结构。

### P1（必须做，3 项）
1. **播放器触控命中区不足**：`GlobalPlayer.vue` 的 `.global-player__control` 为 `min-width/height: 36px`（手机 40px），低于 44px 下限。修复：按钮视觉不变，命中区改为 `min-width: 44px; min-height: 44px`（手机同样 44），主按钮保持 44；检查桌面 880px 宽度下不换行、不溢出，重跑 `b_player_smoke.py` / `b_player_deep_smoke.py`。
2. **页面头部的彩色 emoji 违反"单色字标"**：`TherapyView.vue` 的 h1 含 `🧘`；`LoginView/RegisterView/ForgotPasswordView` 的 `.auth-card__icon` 含 emoji；`NotFoundView.vue` 的 `.not-found__icon` 含 emoji。修复：h1 只留文字；auth 卡头换成`静` 方印（30×30 accent 底 `#F7F3E9` 宋体）或 1px 圆环 + 单字；404 换成 `屿` 方印或同心圆线稿 SVG（`aria-hidden`）。此改动不动逻辑与路由。
3. **Tailwind 旧五音色与 DESIGN.md 冲突**：`tailwind.config.js` 的 `gong/shang/jue/zhi/yu` 仍是高饱和 `#E8B8A8/#E8C5A8/#A8C5A0/#E8A8B8/#A8B8C5`。先 `grep -rn "gong\|shang\|jue\|zhi\|yu" frontend/src --include=*.vue` 盘点引用；新增代码一律禁用；若引用仅剩极少处，把 config 值改为 §2.2 低饱和色并回归截图。不确定是否影响视觉时只冻结、不批量改。

### P2（建议做，可分批）
4. **输入框圆角统一**：`.form-input` 6px 与 `.ai-section__input` 8px 不一致 → 统一 8px，`min-height: 46px`；同步改 main.css 并回归涉及表单的页面。
5. **圆角/间距 token 收敛**：把 scoped CSS 中散落的 `border-radius: 15/14/12/18px` 收敛到 §2.6 档位（卡片 16、琴音卡 18、横幅 22、抽屉 28）。只做等价替换，不改布局。
6. **页面骨架对齐**：二级页面页首统一成 §6.3 骨架（kicker + 宋体 h1 + 副题 + 底部发丝线）；先改 `TherapyView`、`ShopView`、`GardenView`，逐页截图对比。
7. **`--grain` / `--surface-mist` 未被使用**：二选一——要么在 `body::before` 以 3% 透明度量级叠加纸张颗粒，要么从 `:root` 删除；不得半用不用。
8. **内容区 emoji 清理**：`MoodCalendarView`（29 处）、`ProfileView`（30 处）、`GardenView`（20 处）里，属于"功能图标"位置的 emoji 换单色字标/SVG；属于用户内容/情绪标签的保留。清单以 `docs/` 下执行记录为准。
9. **docs 索引**：在 `docs/README.md` 增加本文条目；`DESIGN.md §6` 增加"执行细则见 UI_EXECUTION_SPEC.md"。

---

## 11. 禁止偏离清单（看到即改回）

- ❌ 新建一套颜色/圆角/阴影，绕开 `main.css` 变量。
- ❌ 引入任何 npm UI/图标/字体依赖、Google Fonts、外部 CDN 样式。
- ❌ 粉蓝紫渐变、霓虹发光、玻璃拟态大卡、彩色 emoji 进顶栏/底栏/播放器/h1/按钮。
- ❌ 每个区块套 24px 圆角白卡，把页面做成组件库演示页。
- ❌ 宋体只做装饰不承担标题；标题改粗黑体 + 负字距。
- ❌ 用 `overflow: hidden` 掩盖横向溢出，或为修溢出缩小字号到 12px 以下。
- ❌ 删除/弱化 `:focus-visible`、`prefers-reduced-motion`、`aria-*`、跳过占位公式。
- ❌ 改播放器逻辑/路由/后端接口来"配合"视觉；UI 任务只动样式与语义标签。
- ❌ 未经同意把页面结构/信息架构重排（首页五段顺序、琴音页四段顺序、底栏五项顺序均为契约）。
- ❌ 把运维脚本（`scripts/linux/*`、`start.py`）与 UI 改动混进同一个 commit。

---

## 12. 执行流程（照着做）

1. 拉最新 `main`；读 `DESIGN.md` + 本文 + `main.css` + 目标组件 CSS。
2. 只挑 §10 里的一项（一次一个 commit），列出将改的文件与预期像素变化。
3. 改代码（优先 CSS 变量与已有原语；scoped CSS 只在必要时写）。
4. 本地 `npm run build` → 起服务 → 浏览器实测受影响页面（含 7 宽度）→ 跑对应 smoke。
5. 勾掉 §9 清单，截图（如有）放 `artifacts/`（gitignored）。
6. 同步文档：`DESIGN.md`（若契约变）、本文（偏差项状态）、`CHANGELOG.md`、`PROJECT_STATE.md`；若版本号变化同步全部文档头。
7. 同一 commit：`style(ui): …` 或 `fix(ui): …`（≤50 字符，小写开头，无句号）→ `git push origin main` → 核验 `git ls-remote origin refs/heads/main` 与本地 `HEAD` 一致。
8. 汇报：改了什么、实测数值、未做的事项及原因。

---

## 13. 变更记录

| 版本 | 日期 | 内容 |
|---|---|---|
| v2.7.10 | 2026-12-30 | 首版执行规范：令牌、断点、壳层/播放器/组件契约、页面规格、可访问性、验收清单、P1/P2 改进清单与禁止偏离项。 |
