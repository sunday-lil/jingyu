# 静屿 A 阶段返工（v2.6.8）自测报告

**基线**：`fc68b5a`（v2.6.6）  
**上一候选**：`65b2644`（v2.6.7，第一次独立验收 18 通过 / 19 失败 / 1 未测）  
**返工候选**：`753dad7856b01ba2c864eea6bd262685ce6a51be`
**范围**：只做 A 阶段 8 个 P0 + 11 个 P1 的返工；M03 人工听感核听仍未执行；B 阶段未开始。  
**原则**：第一次独立验收报告和台账原样保留在 `review/A-65b2644/`；本报告是返工开发自测，不是独立验收结论。

## 修复对照

|编号|返工内容|回归证据|
|---|---|---|
|J05|`operation_id` 绑定正文、心情、可见性；同号异内容返回 409；编辑器提交快照，请求中继续输入不被清空；响应丢失后同号重试不会假成功|`tests/test_a_rework.py::test_diary_operation_conflict_and_trim_before_limit`；浏览器提交中编辑快照实测|
|J07|`AppLayout` 监听 `userStore.userId`，切号先清未读及请求序号，再拉新账号未读；旧账号迟到响应丢弃|浏览器复测：旧账号未读 1，切到无通知账号后徽标不存在|
|R03|新增可注入 `timeutil`；能量流水、心情、日记、花田、八段锦等新写入显式使用 UTC 时钟；业务日按 Asia/Shanghai；八段锦跨日恢复|`test_water_has_ledger_and_therapy_cross_day_resets`、20 项 pytest|
|R04|音乐 24h 冷却改成严格 `created_at > cutoff`，并用 `music_listen_rewards` 唯一窗口行原子占用；UTC 时间可注入|`test_music_rolling_window_uses_same_injected_clock`|
|R08|同曲奖励先占窗口再发奖；并发同曲只允许一笔，失败回滚窗口|`test_music_concurrent_window_grants_once`|
|G01|浇水成功同事务写入 `EnergyRecord(source=water, amount=-1)`，与余额/成长一起提交|`test_water_has_ledger_and_therapy_cross_day_resets`|
|O03|PID 元数据保存真实 OS 创建时间与可执行路径；校验要求 PID、创建时间、路径全部匹配，缺一不可|`test_pid_identity_checks_real_creation_time`；本机真实 `start/restart/stop` smoke|
|Q02|测试夹具遇到显式外部 `QI_DATABASE_URL` 直接抛出错误，不静默覆盖；默认才使用随机临时库|`test_test_fixture_rejects_explicit_non_temp_database`|
|J04|日记内容在长度约束前先 trim；前端不截断 5001 字，显示字数并提示精简|`test_diary_operation_conflict_and_trim_before_limit`；前端构建通过|
|J08/J09|日记/胶囊分页目标页成功后才更新游标；第二页失败重试仍请求 page=2；胶囊每页 20；后端排序增加 id DESC|浏览器复测：失败重试最终加载 53/53（含公开测试瓶），无跳页|
|P02|拾瓶切换时重置旧 AI 加载态；`requestSeq` 丢弃旧请求的 loading/finally，旧提示不污染新瓶|浏览器复测：旧灵感请求被新拾取淘汰后，新瓶不卡加载|
|P03|留言前端按 Unicode 码点校验 200 字，去掉 UTF-16 `maxlength` 截断；失败保留原文|代码与浏览器 smoke；后端内容同样 trim/校验|
|P05|留言请求返回 404 时清掉已收回瓶子、显示重新拾取状态，发送按钮不再对旧卡片可用|浏览器复测：404 后卡片数量 0，提示“漂流瓶不存在”|
|R07|GET `/diary/pick/random` 纯只读；正文展示后调用 `POST /api/diary/{id}/picked` 才记录不同瓶子与徽章|`test_pick_get_is_read_only_and_confirm_is_idempotent`|
|R09|用户增加 `resource_version`；奖励响应新增 `reward` 与 `resource_version`；每枚新徽章带自身 `leaves` 奖励；前端按版本拒绝旧余额回包|`test_mood...`/`test_diary...` 断言；前端构建通过|
|M01|全不可播时西洋页提供直达 `/music/gong` 的入口；占位曲不进入播放/推荐/结算|`tests/e2e/a_ui_smoke.py`；第二轮 Edge 复测 6 个禁用项 + 直达入口|
|M02|音乐播放只在 `audio.play()` 成功后置暂停按钮；`@error` 和拒绝 Promise 显示失败提示并恢复按钮|浏览器复测：拒绝播放后按钮为 ▶、有提示、`audio.paused=true`|
|Q03|CI 增加 Windows pytest 任务和 Playwright Chromium 浏览器任务；桌面/移动 smoke 脚本支持非 Edge CI 通道|`.github/workflows/ci.yml`；本轮本地执行结果见下|

## 本轮自测命令

```text
python -m pytest -q tests/test_a_backend.py tests/test_start.py tests/test_a_rework.py
21 passed（临时 SQLite；不接触 data/healing.db）

cd frontend && npm run build
built successfully

python tests/e2e/a_ui_smoke.py
UI_SMOKE_OK errs= []

python tests/e2e/a_ui_smoke.py + 第二轮人工隔离浏览器复测
J07 旧未读切号清零；J09 分页重试最终全部加载；P02 切瓶后无残留加载；
P05 收回后旧卡消失；M02 播放拒绝恢复 ▶；M01 直达入口存在；pageerror=0
```

## 尚未完成（不能宣称独立验收通过）

- M03：16 首真实音频头中尾人工核听、许可和听感记录未执行，保持「未测」。
- 独立验收人仍需按《静屿-产品重构与交互验收手册》第 9–10 节复核本候选；本报告只做返工自测，不代替独立验收。
- 真实用户/正式服务器未触碰；Windows GPU、真机 iOS/Android、双物理主机时区仍待独立实机测试。
- B 阶段暂不开始。

## 迁移与回退

新增 `music_listen_rewards` 表、`users.resource_version` 字段（`init_db()` 自动建表；旧 users 自动补列）。独立验收用旧基线模型创建旧结构库后，候选迁移运行两次：52 篇、正文校验和 1326、余额 30/7 不变，曲目/商品稳定 22/28，`integrity_check=ok`、外键异常 0。旧数据不删除、不改正文；升级前仍应先停服务并备份，回退如需恢复旧快照必须先保留新产生的差异。
