# 静屿 B 阶段（v2.7.0）自测报告

**基线**：A 阶段验收通过的 `cbd4421`（本地验收 + GitHub Actions 四项 CI 绿）。
**B 阶段代码复核提交**：`c43a1b5` → `6ac8513` → `711c543`（B02 API/并发/账号切换/播放区间与 B12 模拟布局证据）；本报告在 `5294344` 更新，完整独立复核细目见报告。

**原则**：本报告是开发自测，不是独立验收结论；正式上线仍需另行审批。

> **范围说明**：v2.7.3 是对导航/首页/琴音页/播放器的视觉刷新（非 B 阶段功能变更），完整改动、测试与复验见 [CHANGELOG](CHANGELOG.md)、[PROJECT_STATE](PROJECT_STATE.md) 与根目录 [DESIGN.md](../DESIGN.md)；本报告下方仍保留 B 阶段与 v2.7.2 复核记录。

## v2.7.2 最新复核（2026-12-26，优先于下方历史过程记录）

对 v2.7.1 的首页、指南与琴音页改动进行代码审查和无头浏览器实测，发现并修复以下问题：

| 问题（实证） | 修复 | 回归 |
|---|---|---|
| 指南标题改成 `<button>` 后宽度缩到内容宽（桌面 293px/卡片 760px，手机 276px/卡片 364px），居中且行动触控高度 40px | `width:100%; text-align:left`；内部标签改 phrasing `span`；链接触控区 ≥44px | `b_ui_smoke.py` 四宽度断言标题宽度≈卡片、`aria-expanded=true`、链接高度 ≥44px |
| 琴音页可选 AI 区移到曲库网格之后，实测网格底到 AI 卡片顶间距 0px | `.ai-section` 增加上间距 32px，保留下间距 48px | `b_ui_smoke.py` 量测位置顺序与间距 ≥24px |
| 首页快捷播放创建单曲队列，点全局播放器“下一首”后 `stopAtEnd()` 只改 `playing=false`，真实 `<audio>` 仍 `paused:false` 在播，UI 显示“已暂停” | `stopAtEnd()` 内暂停真实 audio；顺序模式到末尾手动下一首也停止播放 | `b_ui_smoke.py` 实际播放→下一首→断言 `audio.paused===true` 且 UI 已暂停 |
| 无当前曲且 `/api/music` 失败时文案“打开曲库查看可播放曲目”，点击却跳 `/music/gong`；`player.loading` 时快捷按钮文案短暂变成“继续上次播放” | 失败回退统一 `/music`；标签优先 `player.loading/current/playing`，禁用只锁正在加载；AI 输入补 `aria-label` | 失败路由拦截：按钮可用、文案正确、点击到 `/music`；正常播放/暂停/继续仍通过 |
| 首页两项次级动作与指南拾瓶链接未验证真实点击跳转 | 动态 `component :is` 保留 RouterLink；游客由守卫跳登录且带正确 `next` | `b_ui_smoke.py` 实际点击断言 `next=/diary/write`、`/calendar`、`/diary/pick` |

**本地复验（2026-12-26，代码 v2.7.2）**：

- `python -m pytest -q tests` → **38 passed, 538 warnings**（项目隔离临时 SQLite；告警来自 AnyIO/FastAPI/Starlette 的 Python 3.16 deprecation，不是失败）。
- `cd frontend && npm run build` → 成功。
- `python tests/e2e/a_ui_smoke.py` → `UI_SMOKE_OK errs= []`
- `python tests/e2e/b_ui_smoke.py` → `B_UI_SMOKE_OK`
- `python tests/e2e/b_draft_smoke.py` → `B_DRAFT_SMOKE_OK`
- `python tests/e2e/b_future_smoke.py` → `B_FUTURE_SMOKE_OK`
- `python tests/e2e/b_player_smoke.py` → `B_PLAYER_SMOKE_OK`
- `python tests/e2e/b_player_deep_smoke.py` → `B_PLAYER_DEEP_SMOKE_OK`
- `python tests/e2e/b12_layout_smoke.py` → `B12_LAYOUT_SMOKE_OK`（模拟视口+CSS 缩放，**不是**实体键盘验证）
- `node tests/test_player_intervals.mjs` → `PLAYER_INTERVALS_OK`
- `python -m compileall -q app start.py` / `python -m py_compile app/main.py` / `git diff --check` → 通过。
- 文档相对链接检查：23 份 Markdown（README、AGENTS、全部 docs 与 review）相对链接 0 断链。
- GitHub Actions run **51917182229**（提交 `aad3936`）：backend、frontend、e2e、windows 四个 job 全部 `success`。
- 实测始终使用无头 Edge/Chromium + 随机临时 SQLite 与独立端口；未启动或写入正式服务器、真实用户库或真实账号。

**仍保留的限制**：B12 真实软键盘/输入法/横屏、B22 实体设备休眠/Media Session、B23 完整 fake-media 边界、B32 真双端断网竞争、B41 完整视觉矩阵、B53 双物理时区、B61 系统通知权限与桌面预览未完成实机/全矩阵验收；CI 绿和自动化 smoke 不等于全部人工/实机通过。

## 已落地范围

### B01 统一导航
- 导航按 route name 声明，移动底栏固定「首页｜听曲｜日记｜心情｜更多」。
- 更多抽屉含我的、花田、花坊、身心调理；支持焦点进入/归还、Esc、遮罩、路由关闭、Tab 循环、唯一当前项。
- 桌面/平板保留七个业务目的地；首页品牌链接可高亮。
- 证据：`tests/e2e/b_ui_smoke.py`（320/390/768/1440 四宽度）。

### B02 全站单一播放器
- `frontend/src/player/controller.js` 单例创建全局隐藏 `<audio id="jingyu-global-audio">` 与共享 Web Audio 图。
- `frontend/src/stores/player.js` 管理可序列化状态、队列、最近记录、收藏、播放位置、音量、模式、定时、播放区间结算。
- `GlobalPlayer.vue` 常驻应用壳：播放/暂停、上一首/下一首、进度、音量、模式切换、定时 15/30/60 分钟/播完本首、收藏与关闭。
- 琴音详情、西洋曲、身心调理均改为向 store 派发意图，页面离开不销毁音频；可视化复用共享 analyser。
- 播放位置每 15 秒及暂停保存，刷新仅显示“继续上次播放”，不自动出声；退出/切换账号清理个人队列、进度与收藏缓存。
- 定时按真实截止时间计算，暂停也计时，最后 8 秒淡出，取消恢复原始音量，休眠后过期不补播。
- 听曲结算按自然播放区间并集 ≥0.9，快进跳过不累计、回放重叠不重复；失败有限重试，游客不弹登录墙。
- 证据：`tests/e2e/b_player_smoke.py`（单一 audio、跨路由保持播放、下一首、定时 UI、关闭清理）。

### B03 服务端草稿
- 新增 `diary_drafts` 表；列表/创建/版本化更新/丢弃接口；`revision` 乐观锁 409；按用户隔离。
- 草稿保存不发奖励/不涨成就；从草稿提交成功后同事务清理，重放不重复发奖。
- 写作页停输 1.5 秒保存、最长 10 秒合并、单飞写请求、失败显示未同步、刷新显示继续/新建，提交后不复活草稿。
- 证据：`tests/test_b_drafts.py`、`tests/e2e/b_draft_smoke.py`。

### B04 回收站
- `diaries.deleted_at` 轻量迁移；删除改为移入回收站（30 天可恢复）。
- 移入后立即退出公开池，列表/详情/统计/成就/后台同步排除；恢复一律仅自己可见、不发奖。
- `GET /api/diary/trash`、`POST /api/diary/{id}/restore`、`DELETE /api/diary/trash`；过期内容不返回正文。
- 新增 `/diary/trash` 页面、恢复与带确认清空。
- 证据：`tests/test_b_trash.py`。

### B05 未来信
- `diaries` 增加 `kind/title/unlock_at/opened_at/revision` 迁移与旧数据语义回填。
- `POST /api/diary` 支持 `kind/title/unlock_at`；`PATCH /api/diary/{id}` 乐观编辑；`POST /{id}/open` 到期开启；`POST /{id}/extract` 取出为私密。
- 未开启未来信在列表/详情/回收站不返回正文；到期前开启 409 并给解封时间；重复开启幂等。
- 写作页支持 7/30/100 天/一年后/自定义时间；胶囊页显示封存状态、开启与取出。
- 证据：`tests/test_b_future_letters.py`、`tests/e2e/b_future_smoke.py`。

### B06 通知
- `notifications` 增加 `event/object_type/object_id/round` 迁移与唯一约束。
- 未来信到期在通知列表/未读/主动开启时幂等补发；跨停机恢复首次刷新仍只一条；不携带正文。
- 主动开启自动标记对应通知已读；目标回收站/删除时 `available=false` 且显示“内容已不可用”。
- 单条/全部已读返回最新未读数；前端命令事件同步铃铛；隐藏页暂停轮询，回前台刷新。
- 证据：`tests/test_b_notifications.py`。

## 初版验证命令与结果（历史记录）

```text
python -m pytest -q tests
→ 34 passed（隔离临时 SQLite；告警为 FastAPI/Starlette Python 3.16 deprecation）

cd frontend && npm run build
→ built successfully

python tests/e2e/a_ui_smoke.py       → UI_SMOKE_OK errs=[]
python tests/e2e/b_ui_smoke.py       → B_UI_SMOKE_OK
python tests/e2e/b_draft_smoke.py    → B_DRAFT_SMOKE_OK
python tests/e2e/b_future_smoke.py   → B_FUTURE_SMOKE_OK
python tests/e2e/b_player_smoke.py   → B_PLAYER_SMOKE_OK
```

GitHub Actions run **50739553077** 在 `0562174` 上 `backend/frontend/e2e/windows` 四个 job 全部 `success`。

## B02 独立复核补充（历史过程记录）

独立逐项复核发现旧自测有遗漏：收藏/最近记录只保存在 localStorage，不符合“登录用户跨设备同步”；B02 播放器提交了 `operation_id` 但后端 schema 未接受该字段；全新 SPA 页面只靠 localStorage 恢复，没有请求服务端库；定时暂停/用户改音量后的取消恢复语义、过期曲结束后续播及换曲时奖励晚到响应保护需补强。

本轮已在本地补充：
- 音乐最近/收藏两张账号表与 owner-scoped API，positions 限定在曲长范围；favorites 幂等；library 由用户会话读取。
- ListenCompleteIn 接受 operation_id（当前滚动窗口唯一键仍是主去重保障）；播放世代 token 丢弃切曲后旧 reward response。
- 最近位置以 wall-clock 15 秒同步而非曲内 currentTime 的 15 秒差；暂停/关闭同步位置；最近记录有限 20 条。
- 定时修改音量以 store 用户值为基准，淡出结束/取消恢复当前用户音量；可见页恢复时重核绝对截止；自然 ended 发生在定时截止之后不跳下一曲。
- 新增 `tests/test_b_player_api.py` 覆盖跨客户端收藏同步、他人隔离、撤销、位置同步/边界、完播操作号重放仅一次。

复测：完整 pytest **36 passed**；前端生产构建通过；A/B/B03/B05/B02 五个浏览器 smoke 均通过。修正尚未提交/推送，正在准备审查证据与同步 CI。

## 独立复核补充（历史过程记录）

独立复核确认本轮实际工作树原先有 6 个未提交 B02 补丁，不可把旧提交 `e560e05` 的 smoke/CI 直接替代这些本地差异。复核发现收藏/最近列表虽加了服务端表，但没有测试或完整核对跨客户端行为；首次插入存在 `SELECT` 后 `INSERT` 的竞态且未处理唯一约束；播放完播前端传 `operation_id`，后端 schema 不接受该字段；timer/seek/end 与最近位置的回包世代边界需要加强。补充的本地修正包含：

- 后端 `MusicFavorite` / `MusicRecent` 新表、登录用户 library/收藏/最近位置 API；收藏/最近首次插入 race 以唯一约束 + savepoint 处理；最近位置拒绝越过曲长，并按 updated_at 防旧写回退。
- ListenCompleteIn 接受 operation_id；播放奖励回调按 token 与曲目 id 校验晚到响应。
- B02 store 修正全局 audio graph/store 首次 attach 时 store 引用、hidden→visible 定时截止复核、定时暂停/音量修改与结束边界、队列末尾 order 不自动回到第一曲。
- 新增 `tests/test_b_player_api.py`，覆盖跨客户端服务端收藏/最近同步、其他用户隔离、重复收藏、删除收藏、位置越界、完播重放、并发首次收藏与最近记录只落一行。

按本地最新复核工作树复跑：完整 pytest **38 passed**；前端 production build 通过；A/B/B03/B05/B02/B12 六个浏览器 smoke 通过；播放区间 Node 单测 `PLAYER_INTERVALS_OK`。最终复核摘要和 CI 事实见 [独立复核报告](../review/B-local-e6f3403/B阶段独立复核报告.md)；注意该摘要保留未测实机矩阵。

## B 阶段独立复核结论

复核报告见 [B阶段独立复核报告](../review/B-local-e6f3403/B阶段独立复核报告.md)。最终独立复核代码 SHA `711c543` 已推送；随后只更新该报告与状态的 SHA/log 信息到 `5294344`，CI run `51326162792` 四项通过；报告保留 B12/B22/B23/B32/B41/B53/B61 未全矩阵或未实机项，未声称正式发布/所有场景无条件通过。

## 已知限制（不冒充已完成独立验收）

- B 阶段尚未由独立验收人按手册 §9 的 B11–B61 全矩阵逐条签署；本轮是开发实现 + 自动化自测 + CI。
- B02 定时器跨真实设备休眠、真实手机锁屏 Media Session、蓝牙/来电/耳机断开未做实机验证；播放区间与定时目前由 store 逻辑与 smoke 覆盖，未做全量人工听感。
- B05/B06 的跨物理主机时区、真实通知权限/桌面预览未实机验证；服务端时间由 `app.utils.timeutil` 统一 UTC/上海日。
- 现有 SQLite 迁移在旧库上运行前仍应先备份；正式部署与数据覆盖另需审批。
- B 阶段后续如有独立验收意见，按实际报告返工，不因本报告自动视为通过。
