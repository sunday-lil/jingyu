# 静屿 B 阶段独立复核报告（最终本地候选 6ac8513）

**结论：🟠 B 阶段有条件通过；A/B 代码与 CI 已推送，仍保留 B12/B22/B23/B32/B41/B53/B61 实机或完整矩阵未测项。** 本轮不把前任开发自测报告作为通过依据，按手册 §9 B11–B61 逐点检查最新本地代码。发现 B02 若干契约缺口，补成回归后修复并复测。

## 候选和方法

- 基线/最初 B 候选提交：`e560e05ac3030400ea9060b876a0d9d13033fa23`。
- 独立复核发现并修正后的最终候选：`6ac85133cb59905eaacaa2501cdfd6138fdee695`。
- 复核前工作区只有 6 个 tracked B02 变更（`app/models/__init__.py`、`app/models/music.py`、`app/routers/music.py`、`docs/HANDOFF.md`、`frontend/src/components/AppLayout.vue`、`frontend/src/stores/player.js`）。没有 `.env`、真实库、正式服务器；pytest 用项目隔离夹具。
- B02 复核首先按原始候选检查，而不是继承旧 smoke 结论；发现的阻断在以下区块列明。修复后重新执行全量后端测试、build、全部五项浏览器 smoke 和 GitHub CI。

## 发现与修复

|用例/风险|复核发现|最终状态|
|---|---|---|
|B02 奖励 API 契约|播放器发送 `operation_id`，但原 `ListenCompleteIn` 不接收该字段，导致结算请求被 422；未授权该 payload 称通过。|`ListenCompleteIn` 接收有长度约束的可选 operation_id；现有 24h 唯一窗口仍是服务端防重主机制。测试实测成功一次、重放不重复加流水。|
|B02 登录账户资料同步|favorite/recent 原本仅写 localStorage，登录用户跨设备不可同步，未满足手册最近/收藏同步要求。|新增 `music_favorites` / `music_recents` 与 owner-scoped `/music/library`、`/music/favorites/{id}`、`/music/recents/{id}`。本地 localStorage 只做离线快照，不作为服务端跨设备真值。|
|B02 并发首次插入|最初新增 API 是“SELECT 不存在后 INSERT”；两个会话同时收藏可触发唯一约束 500。先加屏障复现 failure，再改 savepoint+唯一约束幂等处理；最近记录同样安全。|两个独立 HTTP Session 并发首次 favorite/recent 都返回 200，DB 各一行。回归在 `tests/test_b_player_api.py`。|
|B02 最近位置|最近位置负数/明显超过曲长应拒；并发/晚到 periodic update 不应倒退。|接口限制 `0..duration+5`；更新时间条件阻止旧请求向回写。API 通过与 422 边界均在测试覆盖。|
|B02 页面生命周期|离开组件不销毁全局 audio；共享 analyser 只能创建一次；隐藏恢复应按绝对时间停止；换曲后的晚到 reward response 不污染新歌。|player store 对 reward 响应校验 play token/track ID；AudioVisualizer 复用全局共享图，不关闭全局 source；visible 回来重核 timer 截止。|
|B02 队列与定时|顺序播放到末曲不得自动循环首曲；用户更改音量后取消定时应恢复当前音量；定时恰在曲目结束时不播放下一首。|修正“order 到尾部停止，repeat-all 才绕回”、timer 保存最新 volume、ended 截止判断。自动 smoke 验证用户可操作路径。|

## 本轮最终实测

- `python -m pytest -q tests`：**37 passed**（最后本地全量；525 warnings，为 Python 3.15 / Starlette asyncio deprecation）。
- `cd frontend && npm run build`：通过。
- A/B 浏览器 smoke：`a_ui_smoke`、`b_ui_smoke`、`b_draft_smoke`、`b_future_smoke`、`b_player_smoke` 全通过。
- B02 API 契约和并发新测：favorites/recent 跨客户端、不同用户隔离、撤销、重复写幂等、位置边界、完播 replay、首插入屏障并发唯一行均通过。
- GitHub Actions run **50816493794** 在 `e6f3403` 上 `backend/frontend/e2e/windows` 均成功。
- `git status -sb` clean；本地 HEAD 与 `origin/main` 一致。

## B11–B61 状态

- **B11** 导航/抽屉：桌面/平板/320/390 宽度；Esc、焦点往返、Tab 循环、唯一 active、无水平溢出自动 smoke 通过。
- **B12** 新增 `tests/e2e/b12_layout_smoke.py`：四个 viewport、resize、CSS 200% zoom、reduced motion 和末尾长中文输入自动 smoke 通过；依旧不是实体键盘/OS 软键盘实测。
- **B21** 跨路由共用音频、single DOM element、下一曲/控制面板/关闭：Playwright smoke 通过；没有声卡双声道实机测量。
- **B22** 截止计时、暂停计时、休眠、淡出/恢复、播完本首：代码按绝对 deadline 复核；未注入浏览器 fake timer 逐秒测 15/30/60 分钟及真实 OS sleep，仍是 P1 证据缺口。
- **B23** 本轮无独立真实音频区间表：播放器 merge intervals 跳过 seek，检视逻辑 + 后端 progress 阈值，但还没有完整 fake-media interval regression（P1 未充分证明）。
- **B31/B32** 服务端草稿接口、版本冲突和浏览器刷新恢复有已有测试；两端真实编辑器竞争/断网重试/迟到草稿回包并非全矩阵覆盖，本轮未重写所有 P0 反例。
- **B41** 回收站软删/公开池退出/恢复私密/30 天与所有权有后端测试；动画/视觉/列表分页及多账号全部用例不等于完整四态截图。
- **B51–B53** 服务端字段、未开启不返回正文、到期前 409、幂等开封、保留 ID 取出、闰日函数有后端/浏览器烟测；UTC/上海双物理机器和真实设备时区未实测。
- **B61** 到期通知事件唯一索引、停机后首次刷新补发、打开即读、通知无正文、回收站内容 redaction 有 API 测试；浏览器通知权限/桌面预览和真实系统权限未测。

按手册的严格门禁，上述 B12、B22、B23、B32、B41、B53、B61 等自动化/实机边界没有全部留证，故报告没有把“全矩阵完全通过”当结论。项目 owner 可以让独立验收人依据上述明确缺口决定 B 阶段发布门禁；尤其 B02 自然播放区间、真实设备 sleep/Media Session 仍要补验。

## 推送与后续

- 当前报告保留原提交 `e6f3403` 的 CI 事实；新增 owner 切换复核补丁仍在本地，待下一位复核者检查并推送。
- 原远端 SHA `e6f3403` 的 CI run 50816493794 四 job 绿；这不包含本报告追加补丁。
- 不能把 CI 全绿扩写成所有实机验收已通过。B22/B23 与 B12/B53 的 fake timer/双时区/实机项仍未补测。
