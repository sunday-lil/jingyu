# 静屿 · UI 改进方案（执行团队版）

> 日期：2026-12-30 · 上位契约：DESIGN.md（原则冲突时以它为准）
> 事实来源：main.css、tailwind.config.js、AppLayout.vue、GlobalPlayer.vue、MusicListView.vue、HomeView.vue
> 本文只列「要改什么、改成什么、怎么验收」。没写的一律不改。

## 0. 执行规则（先读）

1. 你是执行者，不是重新设计师：不新增颜色、字体、依赖、组件库；不改路由、接口、播放逻辑、信息架构。
2. 一次只做一个任务（T1、T2……），一个任务一个 commit，commit 前必须通过 §4 的验收。
3. 颜色、圆角、阴影一律引用 main.css 的 CSS 变量；本文给出的数值是唯一允许值。
4. 改前端必须 `cd frontend && npm run build`，并在 320 / 390 / 768 / 769 / 1024 / 1280 / 1440 七个宽度实测无横向滚动。
5. 同一 commit 内同步 CHANGELOG 与受影响文档，遵守 AGENTS.md（Conventional Commits、push、核验远端 SHA）。
6. 遇到本文没覆盖的情况：停手，列出问题，不要自行发挥。

## 1. 现状诊断（均来自代码实测）

整体视觉（纸、墨、苔、金，宋体标题）已经成型，方向正确，不需要换风格。问题集中在「细节没收口」：

| 编号 | 问题 | 位置 | 影响 |
|---|---|---|---|
| D1 | 播放器按钮命中区 36px（手机 40px），低于 44px | GlobalPlayer.vue `.global-player__control` | 触控误点，违反 DESIGN.md §5 |
| D2 | 页首/卡头仍有彩色 emoji：身心调理 h1 含 🌿（🧘 在结果卡图标位，归 T9），登录/注册/找回密码 `.auth-card__icon`，404 `.not-found__icon` | TherapyView、LoginView、RegisterView、ForgotPasswordView、NotFoundView | 与「单色字标」风格割裂 |
| D3 | Tailwind 五音色仍是高饱和旧值（`#E8B8A8` 等），与 DESIGN.md 低饱和色板冲突 | tailwind.config.js | 新代码误用会破坏纸面质感 |
| D4 | 输入框圆角不一：`.form-input` 6px，琴音页输入 8px | main.css、MusicListView.vue | 表单观感不统一 |
| D5 | 可点击元素缺键盘语义：个人页头像是 `div@click`，播放器进度条是 `div@click` | ProfileView.vue、GlobalPlayer.vue | 键盘/读屏用户无法操作 |
| D6 | 手机顶栏「离开/登录」按钮高 32px，桌面用户区按钮 34px | AppLayout.vue | 命中区偏小 |
| D7 | `--surface-mist` 已定义但全站零引用（`--grain` 由 AmbientBackground.vue 使用，不属死代码） | main.css | 死代码 |
| D8 | 二级页面页首骨架不统一（各页自写 header 数值） | Therapy / Shop / Garden / Mood 等 | 页面之间节奏不一致 |
| D9 | 内容页功能位 emoji 较多：MoodCalendarView 29 处、ProfileView 30 处、GardenView 20 处 | 对应视图 | 风格不一，需分批清理 |

## 2. 任务清单（按顺序执行，一次一个，一个 commit）

### P1（必须做）

**T1 播放器触控命中区（D1）**
- 文件：`frontend/src/components/GlobalPlayer.vue`
- 改：`.global-player__control` 的 `min-width/min-height` 由 36px 改为 44px；手机断点内 40px 改为 44px；展开面板 `.global-player__row .btn` 的 `min-height` 由 34px 改为 44px。主按钮保持 44px。
- 不改：图标字号、颜色、元素顺序、任何播放逻辑。
- 验收：桌面 880px 宽度下一行不换行、不溢出；手机播放器仍在底栏上方不重叠；`b_player_smoke.py`、`b_player_deep_smoke.py`、`b_ui_smoke.py` 通过。
- commit：`fix(frontend): enlarge player touch targets to 44px`

**T2 去掉页首与卡头的彩色 emoji（D2）**
- 文件：`TherapyView.vue`、`LoginView.vue`、`RegisterView.vue`、`ForgotPasswordView.vue`、`NotFoundView.vue`
- 改：Therapy 的 h1（约第 142 行，现为 `🌿 身心调理`）去掉 🌿，只保留文字「身心调理」；约第 200 行结果卡 `.result-card__icon` 的 🧘 属功能位，留给 T9，本任务不动。三个登录页的 `.auth-card__icon` 改为方印：36×36、`border-radius: 3px`、`background: var(--color-accent)`、`color: #F7F3E9`、宋体 18px、内容「静」、居中、`aria-hidden`。404 的 `.not-found__icon` 同样方印，尺寸 48×48、字号 22px、内容「屿」。
- 不改：文案、路由、表单逻辑。
- 验收：上述 5 个文件的页首与卡头位无 emoji（TherapyView 结果卡的 🧘 留给 T9，不在本任务范围）；三个登录页与 404 在七个宽度无溢出；`a_ui_smoke.py` 通过。
- commit：`style(frontend): replace emoji headers with seal glyphs`

**T3 冻结 Tailwind 旧五音色（D3）**
- 文件：`frontend/tailwind.config.js`
- 先执行：`grep -rn "gong\|shang\|jue\|zhi\|yu" frontend/src --include=*.vue`，列出真实使用 Tailwind 色名的位置（如 `bg-gong`）。2026-12-30 实测 `.vue` 内零引用，故本任务只改配置值。
- 改：`gong/shang/jue/zhi/yu` 的值改为 `#C9A792 / #D4BE9E / #9DB39A / #CC9DA4 / #96A9B6`。
- 验收：若有引用，截图对比受影响页面，仅允许变淡，不得变布局；无引用则只改值。
- commit：`style(frontend): align tailwind five-tone colors with design`

**T4 补齐键盘语义（D5）**
- 文件：`frontend/src/views/profile/ProfileView.vue`（头像现为 `div.profile-hero__avatar`，约第 251 行，`@click=openEditModal`）、`frontend/src/components/GlobalPlayer.vue`（进度条现为 `div.global-player__progress`，约第 44 行，`@click=seek`）
- 改：个人页头像由 `div@click` 改为 `button type=button`，加 `aria-label` 为「修改头像和昵称」，样式重置（`padding:0; border:none; background:none; border-radius:50%`），外观不变。播放器进度条加 `role=slider`、`tabindex=0`、`aria-label` 为「播放进度」、`aria-valuemin=0`、`aria-valuemax=100`、`aria-valuenow` 取 `Math.round(player.progress*100)`；`@keydown` 左右方向键调用 `player.seekRatio`，每次 ±0.05。
- 不改：点击行为与视觉。
- 验收：Tab 可聚焦到两处且焦点环可见；Enter/方向键可用；`b_player_deep_smoke.py` 通过。
- commit：`fix(frontend): add keyboard semantics to avatar and progress bar`

**T5 手机顶栏小按钮命中区（D6）**
- 文件：`AppLayout.vue`（仅 `@media (max-width: 768px)` 内）
- 改：`.mobile-topbar__logout/__login` 的 `min-height` 32px→44px；`.mobile-topbar__bell` 宽高 32px→44px。顶栏高度保持 52px。
- 验收：320px 宽度顶栏不换行、不横向溢出（登录态与游客态都测）；顶栏高度仍为 52px。
- commit：`fix(frontend): enlarge mobile topbar touch targets`

### P2（P1 全部完成后再做）

**T6 输入框统一（D4）**：`main.css` 的 `.form-input`（约第 258 行，现为 `var(--radius-sm)`）`border-radius` 直接改为 `8px` 字面值（不要改 `--radius-sm` 本身），并加 `min-height: 46px`。验收：登录、注册、日记写作页输入框无错位。commit：`style(frontend): unify input radius and height`

**T7 清理未使用变量（D7）**：`--grain` 被 `AmbientBackground.vue` 使用，**不得删除**；只删除全站零引用的 `--surface-mist`（`main.css` 第 42 行起的整条声明，含续行直到分号）。删前再 grep 一次确认零引用。commit：`chore(frontend): drop unused paper tokens`

**T8 页首骨架对齐（D8）**：对 `TherapyView`、`ShopView`、`GardenView`、`MoodCalendarView` 的页首只改数值：`padding: 30px 0 34px; margin-bottom: 30px; border-bottom: 1px solid var(--color-border-strong)`；标题宋体 500、`font-size: clamp(38px,5vw,62px)`（手机 35px）、`line-height: 1.16`、`letter-spacing: .08em`。不改 DOM 结构与文案。一页一个 commit。

**T9 内容页功能位 emoji 清理（D9）**：顺序 GardenView → ProfileView → MoodCalendarView，一页一个 commit。只替换按钮、标题、卡头等「功能图标位」，替换物为宋体单字或 `aria-hidden` 的线稿 SVG（`stroke: currentColor; stroke-width: 1.5`）；用户内容与情绪标签里的 emoji 保留。

<!-- SECTION:TASKS_END -->

## 3. 提交顺序与依赖

1. 顺序固定：T1 → T2 → T3 → T4 → T5 → T6 → T7 → T8 → T9。P1（T1–T5）全部完成并推送后，才允许开始 P2。
2. 每个任务独立 commit、独立 push；不得把多个任务合并成一个 commit，也不得把运维脚本（scripts/linux、start.py）改动混进 UI commit。
3. T8、T9 按页面拆分，一页一个 commit，commit scope 统一用 `frontend`。
4. 任何任务验收失败：回退本任务改动，把失败现象写进汇报，不要带着失败继续下一个任务。

## 4. 验收清单（每个任务提交前逐项自检，并在汇报里贴结果）

**构建与测试**
- [ ] `cd frontend && npm run build` 通过，`static/dist/` 已更新，无新增 warning
- [ ] `python tests/e2e/b_ui_smoke.py` 通过
- [ ] 涉及播放器（T1、T4）：`python tests/e2e/b_player_smoke.py`、`python tests/e2e/b_player_deep_smoke.py` 通过
- [ ] 涉及布局（T2、T5、T6、T8）：`python tests/e2e/b12_layout_smoke.py` 通过
- [ ] `python -m pytest -q tests` 全绿
- [ ] 浏览器控制台 0 error、0 pageerror

**布局断言（320 / 390 / 768 / 769 / 1024 / 1280 / 1440 七个宽度逐一实测）**
- [ ] `document.documentElement.scrollWidth <= window.innerWidth`，无横向滚动
- [ ] 手机（≤768px）：顶栏高度 52px；底栏固定五项（首页｜听曲｜日记｜心情｜更多），每项高度 ≥48px
- [ ] 手机有播放器时：播放器在底栏上方，二者不重叠；主内容底部占位仍为 `calc(166px + env(safe-area-inset-bottom))`
- [ ] 首页与琴音页卡片互不重叠；首页 h1 仍只有一个

**可访问性**
- [ ] 本任务涉及的按钮、图标控件命中区 ≥44×44 CSS px
- [ ] Tab 键可到达本任务涉及的所有控件，焦点环可见（2px 苔绿）
- [ ] 装饰图形有 `aria-hidden="true"`；仅图标的控件有 `aria-label`
- [ ] 未移除任何 `:focus-visible`、`prefers-reduced-motion`、`aria-*`

**一致性**
- [ ] 未新增十六进制色值（本文 T2、T3 给出的值除外）；未新增网络字体或 npm 依赖
- [ ] 顶栏、底栏、播放器、h1、按钮中不出现彩色 emoji
- [ ] 圆角只用 4 / 6 / 8 / 10 / 16 / 18 / 22 / 28px 与 999px，阴影只用 main.css 的 `--shadow-*`

**提交与文档**
- [ ] commit message 符合 Conventional Commits（≤50 字符、小写开头、无句号）
- [ ] 同一 commit 已更新 `docs/CHANGELOG.md` 与受影响文档；若改了设计令牌或组件契约，同步 `DESIGN.md`
- [ ] `git push origin main` 成功，`git ls-remote origin refs/heads/main` 与本地 `git rev-parse HEAD` 一致

<!-- SECTION:ACCEPTANCE_END -->

<!-- SECTION:FORBIDDEN -->

## 5. 禁止事项（红线，违反即回退本任务）

1. 不得新增或改动颜色（T2、T3 给定值除外）、字体、npm 依赖、网络字体、组件库、图标库。
2. 不得改动路由、接口、store、播放逻辑、信息架构、文案（T2 明确指定的除外）。
3. 不得删除或弱化任何 `:focus-visible`、`prefers-reduced-motion`、`aria-*`。
4. 不得改 `--radius-*`、`--shadow-*`、`--color-*` 变量本身，只能引用；改变量会全站联动。
5. 不得用 `overflow: hidden` 掩盖横向溢出；不得改手机顶栏 52px、底栏五项及其高度、主内容占位高度。
6. 不得删除 `--grain`（`AmbientBackground.vue` 正在使用）。
7. 不得合并任务、跳序，P1 未全部推送前不得开始 P2；不得把 scripts/linux、start.py、deploy.ps1 的改动混入 UI commit。
8. 不得手改 `static/dist/`，只能由 `npm run build` 生成；不得 `git push --force`；不得跳过任何一项 smoke。
9. 不得顺手重构、格式化无关代码、重命名 class、调整 DOM 结构（T2、T4 指定的除外）。
10. 文档与代码不符时：停手，以代码为准，写进汇报，不自行扩大范围。

## 6. 每个任务的汇报格式（缺一项视为未完成）

- 任务编号与 commit SHA（本地与远端一致的证明）
- 第 4 节验收清单逐项结果（通过/不通过，不得省略）
- 七个宽度的 scrollWidth 与 innerWidth 实测值
- 改动前后截图各一张（受影响页面，手机与桌面各一）
- 与本文的任何偏差及原因；没有则写「无偏差」

## 7. 前任遗留与已核对事项（2026-12-30 以代码实测）

| 项 | 前任写法 | 实测结论 | 处理 |
|---|---|---|---|
| T2 Therapy h1 | 含 🧘 | 实为 `🌿 身心调理`；🧘 在结果卡图标位 | 已改 T2 |
| T3 Tailwind 五音色 | 先 grep 引用 | `.vue` 内零引用 | 只改配置值 |
| T4 头像路径 | `ProfileView.vue` | 实为 `views/profile/ProfileView.vue` | 已改 T4 |
| T7 `--grain` | 无引用可删 | `AmbientBackground.vue` 在用 | 只删 `--surface-mist` |
| T6 `.form-input` 圆角 | 6px | 实为 `var(--radius-sm)` | 改字面值 8px |
| 历史 | 曾有 UI_EXECUTION_SPEC.md | 已在 8a8f657 删除 | 本文取代，勿恢复 |

## 8. 新增改进建议（P3，须负责人逐条批准后才可执行）

> §1–§7 是收口前任方案；本节是新增建议。执行者不得自行开工：每条建议必须由负责人在汇报里标注「批准」后才能做。依据均来自 2026-12-30 代码实测。

| 编号 | 实测依据 | 建议 | 预期收益 |
|---|---|---|---|
| N1 | `main.css` 只有 `.btn`、`.btn--primary`、`.btn--ghost` 三个类（约 223–241 行），没有禁用态与加载态 | 在 `main.css` 增加 `.btn:disabled`（opacity .5、cursor not-allowed）与 `.btn[aria-busy=true]`（pointer-events none）；只用现有变量 | 提交类按钮防重复点击，全站状态一致 |
| N2 | 9 个视图各自手写空态（DiaryList、Trash、Garden、Shop、MoodCalendar、MusicDetail、MusicWestern、Notifications、Profile） | 新建 `components/EmptyState.vue`：宋体单字方印 + 宋体标题 + 一句说明 + 可选按钮插槽；先在 DiaryListView 试点，一页一个 commit | 空态观感统一，后续改一处即可 |
| N3 | 字号字面值 15 种以上，12/13/14px 合计出现 171 次，无字号令牌 | 在 `:root` 只新增 `--text-xs:11px; --text-sm:13px; --text-base:15px; --text-md:17px; --text-lg:22px; --text-xl:28px`；不改任何现有字面值；新代码必须引用变量，旧代码仅在改到时顺带替换 | 阻止字号继续发散，零视觉风险 |
| N4 | T8 要把同一组页首数值手抄进 4 个页面，之后仍会漂移 | 新建 `components/PageHeader.vue`（kicker + h1 + 副句，数值取自 T8）；批准 N4 则 T8 作废，改为一页一个 commit 接入 | 页首只有一份样式来源 |
| N5 | 加载态散落在 15 个视图，各写各的 | 在 `main.css` 增加 `.skeleton`：背景 `var(--color-bg-deep)`、圆角 10px、`prefers-reduced-motion` 下无动画；先替换 DiaryListView 与 NotificationsView | 加载观感统一，避免空白闪烁 |
| N6 | HomeView 1290 行、MoodCalendarView 1236 行、GardenView 890 行 | 只拆分子组件，不改样式、不改文案；必须前后截图逐像素对比；排在 N1–N5 全部完成之后 | 降低后续改动冲突，非紧急 |

**建议顺序**：N1 → N2 → N3 → N4 → N5 → N6。每条独立 commit、独立 push，验收仍按 §4 与 §6。

**待负责人拍板（执行者不得自行决定）**

1. 是否需要「危险操作」按钮（如删除、清空）？这需要新增一个警示色，现有令牌里没有，故 N1 暂未包含。
2. N4 是否批准？批准后 T8 作废。
3. N6 是否值得做？它收益最低，风险最高。

<!-- SECTION:FORBIDDEN_END -->

