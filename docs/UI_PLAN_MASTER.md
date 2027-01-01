# 静屿 UI 改造总计划（唯一执行入口）

> 版本：v2.8.2 · 日期：2027-01-01
> 上位契约：[DESIGN.md](../DESIGN.md)。本文合并原 [UI_DESIGN_PLAN.md](UI_DESIGN_PLAN.md)（T1–T9）与 [UI_UPGRADE_PLAN.md](UI_UPGRADE_PLAN.md)（U1–U15），作为后续执行的唯一入口。
> 当前逐项结果：[UI_IMPLEMENTATION_STATUS.md](UI_IMPLEMENTATION_STATUS.md)。

## 1. 执行规则

- 不新增颜色、字体、依赖、组件库；不改路由、接口、播放逻辑和信息架构。
- 所有 CSS 令牌以 `main.css` 为真源；新增组件必须同步 DESIGN.md。
- 每次改动先构建，再跑受影响 smoke；七宽度：320 / 390 / 768 / 769 / 1024 / 1280 / 1440。
- 不用 `overflow:hidden` 掩盖溢出；所有交互命中区 ≥44px，底栏单项 ≥48px。
- 明确要求审批的事项必须先审批：U2 图标稿已通过审核并接入；v2.8.2 已删除无引用的 EmojiIcon/twemoji/@iconify 依赖（`@vueuse/motion` 保留，移除另行验证）；N6 大文件拆分另行排期。
- 线上部署由 CI 门控与服务器 `jingyu-auto-update` 执行，流程为停止服务 → 重新编译 → 启动服务 → 健康检查。

## 2. T 系列：基础收口

| 任务 | 内容 | 当前状态 |
|---|---|---|
| T1 | 播放器按钮/面板触控区 44px | 完成 |
| T2 | 登录/注册/找回/404 方印页首，调理标题去 emoji | 完成 |
| T3 | Tailwind 五音低饱和色 | 完成 |
| T4 | 头像 button、播放进度 slider 键盘语义 | 完成 |
| T5 | 手机顶栏按钮 ≥44px | 完成 |
| T6 | 输入框 8px 圆角、46px 高 | 完成；v2.8.2 清掉找回密码页的覆盖样式 |
| T7 | 删除无引用 `--surface-mist`，保留 `--grain` | 完成 |
| T8 | 四页页首统一 | 已由 PageHeader 统一组件替代 |
| T9 | 功能位单色图形，保留用户内容 emoji | 完成；v2.8.2 补齐调理结果卡/胶囊页头/花坊资源位/手机顶栏，语义内容 emoji 保留 |

## 3. U 系列：潮汐手账

| 任务 | 内容 | 当前状态 |
|---|---|---|
| U1 | 时段服务、data-phase、晨昼暮夜令牌 | 完成 |
| U2 | 30 枚 24×24 单色线稿 JyIcon | 完成：审核通过，已接入全局导航/底栏/播放器/首页/个人页/通知/调理/胶囊/花坊；审核稿留在 `artifacts/ui-upgrade/U2/icon-sheet.svg`；v2.8.2 删除 EmojiIcon/twemoji/@iconify |
| U3 | SealStamp 单实例反馈 | 完成，日记「存」、心情「记」、种花「种」已接入 |
| U4 | 潮汐过场、中点换页、新 h1 聚焦、reduced-motion | 完成 |
| U5 | 导航收紧、活动线、底栏圆点、播放器脉冲/长标题 | 完成；JyIcon 已接入；v2.8.2 对齐抽屉顺序与手机紧凑播放按钮 |
| U6 | Hero 昼夜/桌面视差/夜间点光 | 完成；手机也启用点光，手机视差关闭 |
| U7 | 首页入口拼贴、72px 章节水印、IntersectionObserver 入场 | 完成 |
| U8 | 琴音 240px 音染、能量呼吸 | 完成 |
| U9 | 日记专注态、时间轴、保存印章 | 完成 |
| U10 | 心情色块、SVG 折线、打卡印章 | 完成主体 |
| U11 | 花田 800ms 生长、时段调光、标本卡 | 完成 |
| U12 | 岛主名片、40px 资源数字、功能图标 | 完成；v2.8.2 统计卡统一 `button.stat-card`、快捷入口与指南图标对齐 |
| U13 | 认证桌面左右分栏、手机单栏 | 完成 |
| U14 | 通知/拾瓶/胶囊/回收站/404 收口、加载态、折角动画 | 完成；N2/N4/N5 已落地；v2.8.2 通知项键盘语义与胶囊页头图标 |
| U15 | 全站回归 | 11 个 e2e smoke + 36 项页面检查 + 42 pytest + 2 个 node 单测通过；Lighthouse/低端机 fps/实体设备仍待测 |

## 4. P3 设计系统

- N1：按钮 disabled / aria-busy，已完成。
- N2：`EmptyState.vue`，已在日记列表试点。
- N3：`--text-xs` 至 `--text-xl`，已加入令牌。
- N4：`PageHeader.vue`，已接入四个页首。
- N5：`.ui-skeleton`，已接入通知与日记列表。
- N6：Home/Mood/Garden 大文件拆分，暂缓；需单独逐像素验收，不能混入普通 UI 改动。

## 5. 验收命令

```powershell
$env:TEMP="$PWD/artifacts/build-temp"
$env:TMP="$PWD/artifacts/build-temp"
$env:TMPDIR="$PWD/artifacts/build-temp"
cd frontend; npm run build
cd ..
python tests/e2e/b_ui_smoke.py
python tests/e2e/b_player_smoke.py
python tests/e2e/b_player_deep_smoke.py
python tests/e2e/b12_layout_smoke.py
python tests/e2e/ui_seal_headers.py
python tests/e2e/ui_tide_transition.py
python tests/e2e/ui_player_targets.py
python tests/e2e/ui_upgrade_pages.py
python -m pytest -q tests
node tests/test_ui_foundations.mjs
```

当前已验证（v2.8.2）：构建通过；上述 11 个 e2e 全部通过；页面/视口 36 项通过；pytest 42 passed；`test_ui_foundations`、`test_player_intervals` 通过；性能优化后本机首页约 79.6fps（1440）/166.7fps（390）。未测项：Lighthouse、低端机 fps、实体移动设备。命令里的 `python` 在 Windows 本机可替换为 `py -3.15`（CI 用 `python`）。

## 7. 首页信息架构改造

首页重排已在 v2.8.1 收尾完成：

- **首页结构**：`IslandFlipbook` 品牌对开页（标题「静屿」上方无小字/无方框，左介绍、右 3D 浮岛，互不遮挡）→ 未登录时登录/注册板块 → 岛上指南 → 七张功能板块卡。
- **顺序统一**：首页功能板块、岛上指南、全局导航均为 身心调理 → 琴音疗心 → 日记海岸 → 情绪日历 → 落叶花坊 → 屿上花田 → 我的。
- **图标**：功能卡与个人页统计/资源位改用 `JyIcon`，不再用单字代替名称；v2.8.2 起通知、调理结果卡、胶囊页头、花坊资源/筛选/成本位、手机顶栏紧凑播放按钮也统一为 `JyIcon`，EmojiIcon/twemoji/@iconify 依赖已删除。
- **日记分家**：写作页三选一「保存到日记本 / 放入漂流瓶 / 埋进时光胶囊」；日记本列表 `kind=note`，胶囊页 `timed_only=true`，历史数据保留。
- **花坊**：规则移到商品列表之前（页面顺序为 PageHeader → 能量卡/资源条 → 花坊规则 → 资源筛选 → 商品分组）；新增枫树、柳树、桂树，共 14 花种 / 31 件商品。
- **个人页**：恢复「静屿使用指南」，移除其下的花朵/重复入口板块。
- **昵称**：注册页注明「昵称不能使用 emoji」，前后端统一拒绝 emoji。
- **琴音页**：大标题改「琴音疗愈」，副标题改为专业精简的一句说明。

执行记录与自测结果见 `UI_IMPLEMENTATION_STATUS.md` 的「v2.8.1」「v2.8.2」小节；设计契约同步见 `DESIGN.md` §4.1 / §4.2 / §4.3 / §4.5。v2.8.2 对齐项：首页指南 7 项含「我的」且无重复快捷键、`.reveal-title` 不设 `opacity:0`、个人页统计卡 `button.stat-card`/快捷入口同序/指南图标 `养→sun`、手机抽屉顺序、曲目详情与西洋页移除内联播放器统一 `GlobalPlayer`、曲目行与通知项键盘语义、找回密码输入框统一 `.form-input`。

## 8. 文档维护

- 设计原则与令牌：`DESIGN.md`
- 任务状态与未测边界：`docs/UI_IMPLEMENTATION_STATUS.md`
- 历史：`docs/CHANGELOG.md`
- 项目状态：`docs/PROJECT_STATE.md`
- 运维：`docs/DEPLOYMENT.md`、`docs/DEVELOPMENT.md`
- 本文是合并后的执行入口；原 T/U 文档保留为历史兼容文件，不再分别维护。
