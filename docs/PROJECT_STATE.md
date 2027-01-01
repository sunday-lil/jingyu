# 项目现状快照

> 当前版本：**v2.8.2**（2027-01-01）
> 本文件只回答「现在是什么状态、能不能跑、还剩什么问题」。版本历史见 [CHANGELOG.md](CHANGELOG.md)。

## 1. 总体状态

| 维度 | 状态 | 说明 |
|---|---|---|
| 可运行 | ✅ | `python start.py`（生产模式，FastAPI :5000）；`python start.py --dev`（Vite :5000 + FastAPI :5001）；Windows Server 可用根目录 [deploy.ps1](../deploy.ps1) 一键安装/更新/启动 |
| 前端构建 | ✅ | `static/dist/` 已构建；改 `frontend/src/` 后必须重新 `npm run build` |
| 后端 | ✅ | FastAPI + SQLAlchemy + SQLite；路由在 `app/routers/`、复用逻辑在 `app/services/` |
| 数据库 | ✅ | SQLite；18 张 ORM 表，`create_all` + `_migrate_legacy_columns()`；真实库为用户数据，pytest 禁止连接 |
| 前端 | ✅ | Vue 3 SPA，18 个命名页面路由（含首页）+ `/corner` 兼容重定向 + catch-all 404；19 个 Vue 视图 |
| AI（可选） | ✅ | 3 个可选场景；未配置 key 优雅降级；树洞对话已移除 |
| 身心调理 | ✅ | 问题输入 → 曲 / 八段锦 / 香囊 / 手串 / 食疗；八段锦跟练打卡 +1 露水/日 |
| 音乐 | ✅ | 唯一全局 player/store/controller；服务端收藏/最近记录；16 首古典可用，6 首西洋占位 |
| 日记 | ✅ | note/bottle/capsule 状态；日记本（kind=note）与时光胶囊（kind=capsule + timed_only）分列表；服务端草稿 revision；30 天回收站；时光胶囊未开启不返回正文 |
| 通知 | ✅ | 事件+对象+轮次唯一；时光胶囊到期通知可重放补发，通知不含封存正文 |
| 商品 | 🟡 橱窗 | 好物展示 + 预约/外链；**未接支付、库存、发货** |
| 后台 | ✅ | `/admin/login`（Jinja2 SSR，6 个页面 + 13 个 API） |
| 测试 | ✅ | 42 项隔离 pytest（含 `test_c_home_rework.py`）+ 11 个 Playwright 浏览器 smoke（v2.8.2 增加 7 模块/7 指南/抽屉四项顺序断言并修正假登录）+ 播放区间 Node 单测；CI backend/frontend/e2e/windows 四 job |
| 入口 IA | ✅ | v2.8.1：首页 = 品牌对开页（介绍 / 3D 浮岛）→ 登录/注册 → 岛上指南 → 七张功能板块卡；v2.8.2 指南补回「我的」共 7 项，与导航/板块同序（身心调理第一、琴音疗心第二）；B01 全局导航仍保留全部现有路由 |
| UI 视觉 | ✅ | v2.7.3「雾海编辑风」+ v2.8.0「潮汐手账」+ v2.8.2 对齐：昼夜令牌、印章反馈、潮汐过场、Hero 昼夜/视差、首页拼贴、琴音音染、日记/心情/花田/个人页/认证页改造；v2.8.2 按 DESIGN.md 补齐首页指南 7 项、个人页/抽屉顺序、唯一全局播放器、功能位 `JyIcon` 并删除 EmojiIcon/twemoji/@iconify 依赖；[DESIGN.md](../DESIGN.md) 为视觉契约，[UI_IMPLEMENTATION_STATUS.md](UI_IMPLEMENTATION_STATUS.md) 记录逐项状态与未测边界 |
| Windows 部署 | ✅ | 根目录 [deploy.ps1](../deploy.ps1)：自动装 Git/Python/Node，首次生成随机 `.env` 秘密，保留已有 `.env`/数据库，更新时强制 `npm ci` + 重建 dist；v2.7.4 |
| Ubuntu 自动运维 | ✅ | [scripts/linux](../scripts/linux/)：后端按服务器指南由 `start.py` 管理（PID/日志/status）；`jingyu-auto-update.timer` 每 8 小时轮询 main，仅 GitHub Actions `ci` success 才部署；v2.8.0 起部署顺序：备份 → `git reset --hard origin/main` → `python start.py stop` → 重新编译（`requirements.txt` 变化时 pip install；`frontend/` 变化时 npm ci；每次 `npm run build`）→ `chown www:www` → `python start.py start`/`status` → 健康检查失败回滚；`jingyu-backup.timer` 每日 03:30 备份 data/.env/cert/nginx 14 份 |
| HTTPS | ❌ | 本地 HTTP；生产需 Nginx + Let's Encrypt |

> **本地复验（v2.7.3 视觉 / v2.7.4 部署脚本 / v2.7.5 锁文件修复 / v2.7.6–2.7.9 Ubuntu 自动运维）**：Python 3.15.2 / Node 26.13.1；隔离 SQLite `pytest -q tests` **38 passed / 538 warnings**；`npm run build` 通过；A、B01、B03、B05、B02、B02 deep、B12 共 **7 项 Playwright smoke** 全部通过；`node tests/test_player_intervals.mjs` 输出 `PLAYER_INTERVALS_OK`；`compileall` 通过。另做 320/390/768/769/1024/1280/1440 七宽度布局审计：0 横向溢出、首页/琴音卡 0 重叠、页面 0 console/page error，预览图见 `artifacts/site-previews-2026-12-26/`（gitignored）。GitHub Actions run **51935397613**（提交 `41db037`）backend/frontend/e2e/windows 四项 job 全成功。v2.7.4 新增 `deploy.ps1`（PowerShell 5.1 解析 0 error，临时目录两轮 clone/venv/pip/随机 `.env`/npm ci/build 均成功，重建后 `.env` 哈希不变）。v2.7.5 修复服务器 npm 12 EALLOWREMOTE：`frontend/package-lock.json` 235 个 `resolved` 由 npmmirror 全部切回 `https://registry.npmjs.org`、integrity 未变；本机以 `npm ci --registry=https://registry.npmjs.org --allow-remote=none`（模拟 npm 12 严格策略）干净安装成功（188 packages，退出码 0，`node_modules/.bin/vite` 存在），随后 `npm run build` 成功。`deploy.ps1` 已固定 `--registry=https://registry.npmjs.org`。v2.7.7 在 Ubuntu 24.04 生产服务器完成首次真实自动更新：`jingyu-auto-update.timer` 在 CI 成功（run 52075146558）后自动将 `1bc5d1b` 快进到 `c6c84c9`，备份、重启、健康检查成功（日志 `SUCCESS: deployed c6c84c9`）；随后发现 oneshot updater 的 cgroup 会连带杀掉其子进程 uvicorn，已将后端迁移为独立 `jingyu.service`（User=www, Restart=always），自动更新改用 `systemctl restart jingyu.service`；迁移后 `jingyu.service active`，本地 API 与公网 HTTPS 均 200。随后 v2.7.7 推送（`cff1bb4`）在 CI run `52076201117` 成功后，由 `jingyu-auto-update.timer` 于 15:47 自动完成 `c6c84c9 -> cff1bb4`，日志 `SUCCESS: deployed cff1bb4`；独立 `jingyu.service`（www）active，本地/公网 HTTPS 均 200。v2.7.6 已通过 SSH 在 Ubuntu 24.04 生产服务器安装并启用 `jingyu-auto-update.timer`（5 分钟）与 `jingyu-backup.timer`（每日 03:30），完成只读盘点：当前提交 `1bc5d1b`、Uvicorn `start.py fg --prod` 运行、127.0.0.1:5000 与公网 HTTPS 均 200、证书有效至 2027-01-02、磁盘 22%、内存 1.9G+1.9G swap。已把 `.env` 权限从 664 收紧为 600、`QI_DEBUG=true` 改为 `false`（备份 `.env`）并重启验证；手工运行自动更新输出 `up-to-date at 1bc5d1b`（exit 0），手工运行备份生成私有归档（data/healing.db + .env + 证书 + Nginx 配置）并校验包内条目。自动更新脚本的 CI 门控、拉取、备份、构建、健康检查、回滚逻辑通过 `bash -n` 与服务器安装；真实自动更新流程已通过 `c6c84c9` 验证。首次安装时发现 systemd(root) 的 Git `safe.directory` 与 ubuntu 用户不同，已通过 installer 写入系统级 `/etc/gitconfig` 并在脚本内再次确保。未做实体设备矩阵。v2.7.8 按用户《服务器 AI 全权托管指南》纠正实现：停用并移除自建的 `jingyu.service`，后端改回指南的 `start.py` 管理（当前 PID 114671，`start.py status` 显示运行中）；自动更新脚本重新按指南加载宝塔环境、`git fetch --all` + `git reset --hard origin/main`、按需 `pip install`、前端变化时 `NODE_OPTIONS=--max-old-space-size=1536 npm ci --registry=https://registry.npmjs.org` + `npm run build`、`chown -R www:www /www/wwwroot`、`python start.py restart` + `python start.py status`，并用 `KillMode=process` 防止 systemd 停止 updater 时误杀 start.py 子进程。切回后 `/api/music` 本地与公网均 200。v2.7.9 按用户要求将自动更新 timer 由每 5 分钟改为每 8 小时（OnUnitActiveSec=8h、AccuracySec=1min），已更新服务器 unit 并 daemon-reload/restart timer：下次触发 2026-12-28 00:17:01 CST（约 8 小时）；备份 timer 保持每日 03:30；本地/公网仍 200，后端仍由 `start.py` 管理。测试使用随机临时数据库和独立端口，不读写真实库；未做实体设备矩阵。
> **v2.8.1 首页信息架构收尾**：`npm run build` 通过；`pytest -q` **42 passed**（新增 `tests/test_c_home_rework.py`：注册/改昵称拒绝 emoji、日记本与时光胶囊列表分家、三种新树种入库、花坊规则在页面顶部）；`b_ui_smoke`（首页结构：唯一 h1「静屿」、标题上方无小字、介绍与 3D 不重叠、功能卡顺序身心调理→琴音疗心、卡片为 SVG 图标）、`a_ui_smoke`、`b_future_smoke`、`b_draft_smoke`、`b12_layout_smoke`、`ui_seal_headers`、`ui_upgrade_pages`、`ui_tide_transition`、`b_player_smoke`、`b_player_deep_smoke`、`ui_player_targets`（7 宽度，改从 `/music/gong` 起播）通过；`node tests/test_ui_foundations.mjs`、`node tests/test_player_intervals.mjs` 通过。Playwright 真机截图人工核查首页桌面/手机、日记本、写作页、时光胶囊、花坊、琴音页、个人页。

> **v2.8.2 UI 对齐与清理**：`npm run build` 通过；`pytest -q` **42 passed**；`node tests/test_ui_foundations.mjs`、`node tests/test_player_intervals.mjs`、`compileall` 通过；`b_ui_smoke`（7 模块顺序、7 项指南顺序、手机抽屉四项顺序、唯一 h1 等）、`a_ui_smoke`、`b_draft_smoke`、`b_future_smoke`、`b12_layout_smoke`、`ui_seal_headers`(35)、`ui_upgrade_pages`(36，改为浏览器上下文内注册)、`ui_tide_transition`、`b_player_smoke`、`b_player_deep_smoke`、`ui_player_targets`(7 宽度) 全部通过；人工核查首页游客/登录态、个人页、找回密码、曲目详情、调理结果、花坊、通知、手机抽屉/首页，console/pageerror 为空。依赖：删除 `@iconify-json/twemoji`、`@iconify/vue` 与 EmojiIcon/twemoji 资产，保留 `@vueuse/motion`。生产：核查线上 25b4e38 落后、timer/备份正常，推送后由 `jingyu-auto-update` 部署。

## 2. 模块矩阵

| 模块 | 路由 | 前端视图 | 后端 | 状态 |
|---|---|---|---|---|
| 首页 | `/` | [HomeView.vue](../frontend/src/views/HomeView.vue) | SPA fallback | ✅ |
| 琴音疗心 | `/music`、`/music/western`、`/music/:yin` | `views/music/MusicListView / MusicWesternView / MusicDetailView` | [music.py](../app/routers/music.py) | ✅ 全站单播放器；16 首用户确认可用，6 首西洋音频有意占位 |
| 身心调理 | `/music/therapy` | [TherapyView.vue](../frontend/src/views/music/TherapyView.vue) | [therapy.py](../app/routers/therapy.py) / [therapy_service.py](../app/services/therapy_service.py) | ✅ 推荐 + 八段锦打卡 + B 站跟练视频 + 好物橱窗 |
| 日记海岸 | `/diary`、`/diary/write`、`/diary/pick`、`/diary/capsule`、`/diary/trash` | `views/diary/*` | [diary.py](../app/routers/diary.py) | ✅ 日记本 / 漂流瓶 / 时光胶囊 + 服务端草稿 + 回收站 |
| 情绪日历 | `/calendar` | [MoodCalendarView.vue](../frontend/src/views/mood/MoodCalendarView.vue) | [mood.py](../app/routers/mood.py) | ✅ 一天多条 + 罗素环 + 今日可删 |
| 落叶花坊 | `/shop` | [ShopView.vue](../frontend/src/views/garden/ShopView.vue) | [garden.py](../app/routers/garden.py) / [energy.py](../app/routers/energy.py) | ✅ 31 件商品（14 花种 / 12 装扮 / 5 徽章） |
| 屿上花田 | `/garden` | [GardenView.vue](../frontend/src/views/garden/GardenView.vue) | [flower_service.py](../app/services/flower_service.py) | ✅ 5 阶段生长 |
| 我的 | `/profile` | [ProfileView.vue](../frontend/src/views/profile/ProfileView.vue) | [profile.py](../app/routers/profile.py) | ✅ 头像/昵称/统计 |
| 通知 | `/notifications` | [NotificationsView.vue](../frontend/src/views/notification/NotificationsView.vue) | [notification.py](../app/routers/notification.py) | ✅ 60s 轮询未读 |
| 登录/注册/找回 | `/login`、`/register`、`/forgot-password` | `views/auth/*` | [auth.py](../app/routers/auth.py) | ✅ cookie session + 恢复码重置 |
| 后台 | `/admin/*` | `templates/admin/*` | [admin.py](../app/routers/admin.py) / [admin_pages.py](../app/routers/admin_pages.py) | ✅ 秘密入口 |

## 3. 数据与状态边界

- 当前工程模型定义 **18 张 ORM 表**；本地真实 `data/healing.db` 不在此处盘点行数，也不作为测试库。
- 用户库：`data/healing.db`；自动化测试必须使用 `tests/conftest.py` 创建的隔离临时 SQLite。
- 种子：`SEED_MUSIC` 22 首、`DEFAULT_SHOP_ITEMS` 31 件；重复启动按 title/name 幂等补齐。
- 6 首西洋曲无音源，静音占位是预期状态，不得报告为已获得音源或可播放。

## 4. 已知问题（按优先级）

1. **6 首西洋曲仍是静音占位**：每个 5338 字节（ID3 + 静音帧），播放无声。需要真实音频；用户同名覆盖 `static/audio/tracks/{曲名}.mp3` 后重启即可自动校准时长。
2. **商品未接支付/发货**：当前只有橱窗 + 预约意向，不产生订单；购买赠露水也尚未实现（等真正交易闭环后再定）。
3. **八段锦未接视频验证**：当前是跟练打卡（每天一次 +1 露水）+ 内嵌 B 站演示视频，没有用户视频上传/审核/防作弊。
4. **B 阶段实体设备矩阵未完结**：B12 真实 OS 软键盘/输入法/横屏，B22 实机休眠/锁屏 Media Session，B23 fake-media 细密跳播区间，B32 双端/断网冲突，B53 双物理时区、B61 系统通知权限/桌面预览仍需要按手册补证。
5. **AI 依赖外部模型**：NVIDIA NIM 模型可能下架；换模型需同时改 `.env` 与 [app/config.py](../app/config.py)。
6. **健康/食品合规**：香囊、手串、食疗目前只做展示与预约；真正售卖前需资质、标签、过敏原、售后与广告合规。
7. **音频来源**：16 首古典古筝由项目所有者口述确认可用；授权凭证未在仓库逐曲归档。6 首西洋曲为占位。

## 5. 待办（建议顺序）

### P0

- [ ] 补 6 首西洋曲真实音频（或明确下架该板块）
- [x] 添加隔离 pytest、迁移/权限/能量/B 阶段回归和多 viewport E2E；尚未覆盖实体设备完整矩阵
- [ ] 给八段锦打卡补一个 7 日徽章（可选，当前只有露水）

### P1

- [ ] 商品接入真实购买/预约通知（需主体资质、支付、发货、售后）
- [ ] 八段锦视频上传 + 审核/防作弊（需存储与隐私策略）
- [x] 首页按常用意图→功能分组→指南内直达重整；小岛等级系统仍未实现
- [ ] 生产部署加 HTTPS + 备份定时任务

### P2

- [ ] 漂流瓶 WebSocket 实时漂动
- [ ] 审计日志
- [ ] PWA / 离线
- [ ] 多语言 i18n

## 6. 文档与规则

- 文档职责边界见 [docs/README.md](README.md)。
- 工作规则（自测 + 同 commit 更新文档 + gh 推送）见 [AGENTS.md](../AGENTS.md)；完整铁律见 [HANDOFF §12](HANDOFF.md)。
- 本文件不记录逐版本变更；历史请查 [CHANGELOG.md](CHANGELOG.md)。
