# UI 改造执行状态（v2.8.1「潮汐手账」+ 首页信息架构收尾）

## 依据
- 执行依据：[UI_DESIGN_PLAN.md](UI_DESIGN_PLAN.md)（T1–T9）与 [UI_UPGRADE_PLAN.md](UI_UPGRADE_PLAN.md)（U1–U15）。
- 合并入口：[UI_PLAN_MASTER.md](UI_PLAN_MASTER.md)。原两份文件保留兼容，不再分别维护。
- T1（72e0d77）、T2（c343594）已单独提交；T3 起按用户要求统一在一个 commit 收尾。
- 图像/图标稿审批、依赖移除与 P3 建议保留审批关口，执行中未擅自删除依赖。

## 基础修补
| 任务 | 状态 | 证据/说明 |
|---|---|---|
| T1 播放器 44px | 完成 | 普通/手机 44px，面板 44px；专项七宽度通过 |
| T2 方印页首 | 完成 | 认证三页/404 方印；改前 `72e0d77` 重建对照，35 项通过 |
| T3 Tailwind 五音色 | 完成 | 改为 DESIGN.md 低饱和色；源码无旧色名引用 |
| T4 键盘语义 | 完成 | 头像 button 可用 Enter 打开；进度条 slider 左右键 ±5% |
| T5 手机顶栏触控 | 完成 | 铃铛 44px、登录/离开 44px；320/390/768 实测 |
| T6 输入框统一 | 完成 | `.form-input` 8px 圆角、min-height 46px；各页 scoped 样式仍可能覆盖，未逐页改写 |
| T7 清理未使用变量 | 完成 | 删除 `--surface-mist`，保留 `--grain` |
| T8 页首骨架对齐 | 完成 | 调理/花坊/花田/心情页首间距与标题规格 |
| T9 功能位 emoji | 大部分完成 | 花田、个人页、指南、通知、胶囊、回收站、心情日历功能位已替换；头像、花朵阶段等语义图形保留；部分结果卡与表单按钮 emoji 未清理 |

## 升级任务
| 任务 | 状态 | 说明 |
|---|---|---|
| U1 时段令牌 | 完成 | `useIslandTime.js` 5 分钟刷新、`?phase=` 测试覆盖、`data-phase`、四时段令牌；边界单测通过 |
| U2 线稿图标集 | 组件与审批稿完成 | 30 个 24×24 1.5px 线稿，`JyIcon.vue`+`paths.js`，设计稿 `artifacts/ui-upgrade/U2/icon-sheet.svg`；按文档未接入页面，等待负责人确认 |
| U3 印章反馈 | 完成 | `useSeal` 单实例；`SealStamp` 支持 reduced-motion；已接入日记「存」、心情「记」、种花「种」；生命周期单测通过 |
| U4 潮汐过场 | 完成 | 点击落点/键盘中心、中点换页、h1 焦点、历史、刷新、reduced-motion、播放不中断；专项通过 |
| U5 导航与播放器 | 部分完成 | 顶栏滚动收紧 56px、滑动短线、手机圆点、播放三竖线/长标题滚动已实现；图标替换待 U2 审批 |
| U6 Hero 昼夜/视差 | 完成（基础） | 四时段雾/光/天空色调 3 秒插值、桌面点光与滚动视差、手机仅天色变化；未做低端设备专项 fps 测量 |
| U7 首页编辑化 | 完成 | 听卡 2 列、另两张叠放；三章 72px 旧金水印；IntersectionObserver 字距 0.3em→0.08em + 上移 24px |
| U8 琴音音染 | 完成 | 详情页 240px radial-gradient 音染；AudioVisualizer 只读 expose energy，播放时透明度呼吸 |
| U9 日记落笔 | 完成 | 聚焦时周边 0.4 透明；保存盖章「存」；列表改手账时间轴与键盘可操作行 |
| U10 心情潮位 | 完成（基础） | 月历低饱和色块、打卡盖章「记」、纯 SVG 月度折线；原 emoji 仍用于图例/环状图之外语义位 |
| U11 花田生长 | 完成 | 商店花种兑换盖章「种」；浇水到花苞/盛开时盖章并触发卡片 0.8s GSAP 生长；`FlowerField.growFromNow()` 使用独立 `growStart/growDuration=0.8s`，不再复用 1.5s 初始绽放曲线；3D 花田按 phase 调光；商店标本卡样式 |
| U12 岛主名片 | 部分完成 | 横版名片、方印头像、露水/落叶/徽章 40px 数字；个人页 EmojiIcon 功能位清零；JyIcon 替换与删除依赖未做（待审批）。徽章数由 myItems 统计 |
| U13 认证分栏 | 完成 | 登录/注册/找回密码桌面左剪影+诗句右表单，手机单栏方印；密码显隐改为「显示/隐藏」文字，不再使用 emoji |
| U14 其余页面收口 | 基本完成 | 通知/拾瓶/胶囊/回收站页首规格统一、功能位 emoji 清理、胶囊开启折角展开动画；新增全局 `.ui-skeleton` 用于通知与日记列表加载态。N2/N4/N5 共享组件未新建（按方案属待批准），各页仍用自有类 |
| U15 全站回归 | 部分完成 | 8 个既有/新增 e2e smoke 通过；`ui_upgrade_pages.py` 18 页×2 宽度=36 项通过并截图；38 pytest；对比度手工计算全部 ≥4.5:1；Lighthouse ≥90% 未执行，低端机 fps 未实测 |

## 已知偏差与限制
- U2 图标稿已审核通过并接入全局导航、手机底栏、播放器、个人页指南；EmojiIcon/twemoji/@vueuse/motion 依赖删除仍待单独批准。
- U5/U12 的 JyIcon 接入已完成；删除旧依赖仍待批准。
- P3 N1–N5 已完成；N6 大组件拆分未执行，单独排期。
- U6 未做帧率测量；U15 未跑 Lighthouse 与实体移动设备；3D 效果在无 WebGL 环境走 SVG 降级。
- U14 已完成 N2/N4/N5：EmptyState 日记试点、PageHeader 四页接入、ui-skeleton 通知/日记加载态；N6 大组件拆分仍单独排期。

## 负责人批准后的追加（2026-12-31）
- U2 图标稿与删除 EmojiIcon/twemoji/@vueuse/motion 依赖：负责人表示再商量，暂不执行。
- P3 通过：N1 `.btn:disabled` / `.btn[aria-busy]`；N2 `EmptyState.vue` 日记列表试点；N3 `--text-xs/sm/md/base/lg/xl` 令牌；N4 `PageHeader.vue` 接入调理/花坊/花田/心情四页（T8 由共享组件取代）；N5 `.ui-skeleton` 接入通知与日记加载态。N6 大组件拆分未执行（收益低、需逐像素回归，单独排期）。
- 默认取舍更新：手机端 Hero 夜间也启用 4 盏暖黄点光（与桌面一致）；夜间氛围覆盖全站内容页（`.app-shell[data-phase="night"]` 底色混入 9% 夜雾，卡片与文字保持纸面配色）；手机端滚动视差仍关闭以保留性能。
- 回归：生产构建通过；`b_ui_smoke`、`b_player_smoke`、`ui_seal_headers`(35)、`ui_tide_transition`、`ui_upgrade_pages`(36)、`test_ui_foundations`、38 pytest 全部通过。

## v2.8.1 首页信息架构收尾（2027-01-01）

按甲方原始清单逐项落地，全部在同一个 commit：

| 需求 | 结果 | 证据 |
|---|---|---|
| 「静屿」大标题上方小字去掉、不加方框 | 完成 | `IslandFlipbook.vue` 标题区只有 `h1` + 标题下品牌诗；`b_ui_smoke` 断言 `.island-book__header > *` 为 1 |
| 「五音·手记·呼吸」「向下散步」去掉 | 完成 | 源码与构建产物已无这两处文案 |
| 介绍文字与动态图互不遮挡 | 完成 | 对开页左右分栏（平板/手机上下堆叠）；`b_ui_smoke` 断言两页 bounding box 不重叠 |
| 不分区「现在想做什么/继续探索/岛上指南」，改为先登录注册→指南→功能板块 | 完成 | `HomeView.vue` 模板仅四块；未登录才渲染登录/注册板块 |
| 功能板块用图标/emoji 代替单字 | 完成 | 七张卡 `module-card__glyph svg` 数量 = 卡片数量 |
| 用「琴音疗愈」代替「以音，安顿此刻」，介绍专业精简 | 完成 | `MusicListView.vue` h1 + 一句专业说明 |
| 身心调理在前、琴音疗心在后 | 完成 | 首页 `modules`、`islandGuide.js`、`AppLayout.navItems` 三处同序；`b_ui_smoke` 断言前两项 |
| 日记海岸「仅自己可见」独立为日记本板块，可随时回看 | 完成 | 写作页三项：保存到日记本 / 放入漂流瓶 / 埋进时光胶囊；`/diary/mine?kind=note`；列表页本册标题 + 提示 |
| 时光胶囊按指定日期提醒开启 | 完成 | `kind=capsule` + `unlock_at`，`/diary/capsule?timed_only=true`；到期 `future_due` 通知复检通过 |
| 落叶花坊规则挪到最上边、增加树种 | 完成 | 规则区位于商品列表之前；新增枫树/柳树/桂树，共 14 花种 / 31 件商品 |
| 「我的」岛上足迹标题用图标，去掉使用指南下方板块 | 完成 | 个人页统计卡换 `JyIcon`；恢复「静屿使用指南」，删除其下花朵板块 |
| 昵称不允许 emoji，注册页备注 | 完成 | `app/utils/nickname.py` + `frontend/src/utils/nickname.js`；注册页/个人页提示；`test_c_home_rework.py` |

自测：`npm run build` 通过；`pytest -q` 42 passed；`b_ui_smoke`、`a_ui_smoke`、`b_future_smoke`、`b_draft_smoke`、`b12_layout_smoke`、`ui_seal_headers`、`ui_upgrade_pages`、`ui_tide_transition`、`b_player_smoke`、`b_player_deep_smoke`、`ui_player_targets`（7 宽度，改从 `/music/gong` 起播）通过；`node tests/test_ui_foundations.mjs`、`node tests/test_player_intervals.mjs` 通过；桌面/手机截图人工核查。未测项仍是 Lighthouse、低端机 fps、实体设备。

## 性能优化（2026-12-31）
- 实测线上首页 1440px 约 26fps：隐藏 Hero canvas 后升至约 49fps、reduced-motion 约 180fps，确认 Hero 3D 是主要瓶颈。
- HeroScene：新增自适应内部分辨率（按 1 秒帧率在 0.55–1.0 间调整像素比，CSS 尺寸/构图/光照/后处理不变）+ IntersectionObserver 离屏暂停。
- AmbientBackground：Canvas 粒子与 Three 粒子循环限到 30fps，按时间步长补偿粒子/鼠标速度，保持视觉节奏。
- 优化后本机复测：1440px 约 79.6fps、390px 约 166.7fps，无 pageerror；`b_ui_smoke`、`ui_upgrade_pages`(36)、`ui_tide_transition` 通过；截图 `artifacts/ui-upgrade/U15/perf-after-*.png`。
- 构建环境：本机直接 `npm run build` 会因 esbuild 删除系统 Temp 临时文件被拒；使用 `TEMP/TMP/TMPDIR=artifacts/build-temp` 构建成功，未改系统权限、依赖或构建配置。
