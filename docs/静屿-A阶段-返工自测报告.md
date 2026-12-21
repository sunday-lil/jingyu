# 静屿 A 阶段返工（v2.6.8）自测报告

**基线**：`fc68b5a`（v2.6.6）
**上一候选**：`65b2644`（v2.6.7，第一次独立验收 18 通过 / 19 失败 / 1 未测）
**R04 返工提交**：`cc25dd20d3785de9f3b9164b58ea0c5301342ecb`
**测试补充**：`6279982 test(a-stage): cover per-badge reward response`
**范围**：只修 R04 窗口释放并新增每枚徽章 leaves 字段回归测试；未替独立验收者清理其它本地差异。M03 人工听感未执行；B 阶段未开始。
**原则**：第一次独立验收及本地第三轮复验记录均保留；本报告是具体返工开发自测，不是独立验收结论。

## R04 复现与修复

**修复前独立反例**：同一上海自然日先插入 20 条 `listen_music` 正向流水，目标曲不存在旧窗口，余额为 0。请求目标曲完播后 HTTP 200 / `granted=false`，但新建 `MusicListenReward` 行留在库中，目标曲无奖励流水、余额不变。随后同曲 24h 内会被错误拒发。

**最小修复**：额度拒发分支用 `release_music_window(user_id, music_id, granted_at=now)`，附时间比较条件，只删除本请求刚写的窗口，再提交窗口释放；窗口若已被其它事务推进，不删除新窗口。新增隔离 pytest：确认拒发后使用新 Session 查询 claim=0、目标流水=0、余额=0；将上海业务时钟推进到次日，同曲可获得奖励，claim=1、流水=1、余额=1。

## 本次实际命令

```text
python -m pytest -q tests/test_a_rework.py::test_music_limit_does_not_reserve_window_without_reward -x
→ 修复前失败（claim 行实际为 1，预期 0）；修复后通过

python -m pytest -q tests/test_a_backend.py tests/test_start.py tests/test_a_rework.py
→ 23 passed（最终完整一轮；含 R04 窗口回滚及徽章叶片字段测试）

cd frontend && npm run build
→ built successfully

python tests/e2e/a_ui_smoke.py
→ UI_SMOKE_OK errs= []
```

在 `6279982` 后，新增 `test_music_limit_does_not_reserve_window_without_reward`：修复前独立库稳定失败（claim=1），修复后通过并确认次日可领；另新增 `test_badge_response_contains_each_badges_own_leaf_reward`，造 29 篇合成日记触发第 30 篇首次徽章，断言返回项含 `leaves=20`。最终全套为 **23 passed**。

## 当前边界

1. 本报告不声称全 A 阶段重新通过。第一次和第三轮报告里的失败/未测项仍照旧；本次只对 R04 和徽章 JSON 字段覆盖新断言。
2. `app/services/energy_service.py` 已为每枚新徽章添加 `leaves` 数值；日记/心情 toast 改读该字段。该字段回归已在本轮通过。
3. 本地 `main` 比 `origin/main` ahead 2（`cc25dd2`、`6279982`），当前**未推送**。测试库独立，正式库/服务器未操作。
4. Python 3.15 的 FastAPI/Starlette 依赖报告 286 个 deprecated `asyncio.iscoroutinefunction` warnings；不影响当前测试退出码，但不称为零警告。
5. 原方案制定者仍须独立验收：以本地 `6279982` + 当前未提交补丁为候选，重跑额度拒发/次日重领、普通超额 20 项、并发窗口和徽章显示；通过前不推送。M03 仍须另行逐曲核听或按所有者约定签认。B 阶段冻结。
