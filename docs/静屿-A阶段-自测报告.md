# 静屿 A 阶段（v2.6.7）开发自测报告

**基线**：`fc68b5a`（v2.6.6）  
**候选提交**：`f18f5748496c6bf9d686c9338a241cc03fbfaded`
**阶段边界**：只完成 A01–A08 的止损与交互修复；B 阶段（全站播放器、服务端草稿、真正未来信、回收站）未开始，不冒充完成。  
**数据声明**：后端测试强制使用临时 SQLite（`tests/conftest.py` 断言不是 `data/healing.db`）；浏览器 smoke 自建临时库和独立端口；未登录或操作正式服务器，未覆盖正式数据库。

## 1. 工单完成情况

|工单|实现|主要文件|当前自测|
|---|---|---|---|
|A01 可见性与删除|普通写作默认「仅自己可见」，公开漂流瓶必须二次确认；私密可保存；胶囊不再显示误导性的「取出」，改为明确「永久删除」且文案说明不可恢复；日记列表同步删除文案|`DiaryWriteView.vue`、`DiaryListView.vue`、`CapsuleView.vue`、`schemas/diary.py`|J01/J02/J03 通过；J04 仅后端边界通过，UI 全场景未测|
|A02 内容连续性|401 改为 SPA 事件原地跳登录，不再整页重载；保留 `mode` 与同账号内存草稿，登录后恢复；`safeNext` 只允许站内路径；日记/胶囊列表增加分批加载、总数、失败保留和重试|`api/index.js`、`main.js`、`stores/diaryDraft.js`、`utils/safeNext.js`、`DiaryWriteView.vue`、`DiaryListView.vue`、`CapsuleView.vue`|J06 通过；J07 未测；J08/J09 后续补测（分页服务端接口可用）|
|A03 拾瓶|拾瓶请求递增序号隔离；旧响应不写新瓶；发送中禁止换瓶；失败保留文字；默认本地通用提示，AI 仅在用户点击后按心情标签请求，不上送正文|`PickBottleView.vue`、`routers/diary.py`|P01 通过；P02–P05 中的异步乱序/上限/四态未完整执行，保留为未测|
|A04 奖励与日期|新增 `timeutil`：UTC 持久化、Asia/Shanghai 自然日；每日额度按上海自然日 UTC 边界；同曲 24h 用 UTC；第七日奖励 `reward_claims` 按连续段去重；单条/批量共用结算；拾瓶徽章按 `diary_picks` 去重；日记创建支持 `operation_id` 幂等；返回 `granted_energy`|`timeutil.py`、`energy_service.py`、`mood_service.py`、`routers/mood.py`、`routers/music.py`、`models/energy.py`、`models/diary.py`、`routers/diary.py`|R01/R03 通过；R07 独立记录测试通过；R02/R04/R05/R06/R08/R09 未完整执行|
|A05 花田|读路径只派生枯萎，不依赖 GET commit；浇水/拾叶使用条件余额 UPDATE + `version` 乐观锁；新增 `user_flowers.version` 自动迁移|`flower_service.py`、`models/garden.py`、`database.py`|G01 并发浇水通过；G02 读派生/拾叶通过；G03/G04 未完整执行|
|A06 音频|曲目 API 增加 `playable`；静音占位/缺失音频返回 false；西洋/详情页禁用占位曲；上一首/下一首跳过不可播；调理推荐只选可播曲；结算拒绝占位|`music_service.py`、`routers/music.py`、`therapy_service.py`、`MusicWesternView.vue`、`MusicDetailView.vue`、`schemas/music.py`|M01 通过（浏览器+API 预留）；M02/M03 未测（真实设备/人工核听）|
|A07 停服|`start.py` 写 `*.pid.json` 身份元数据；无法确认 PID 归属拒绝终止；终止命令失败/仍存活保留 PID 并返回失败；restart 失败中止；保留 GBK 解码修复|`start.py`、`tests/test_start.py`|O01 实机 start+stop 通过；O02/O03 单元测试通过；O04 未测|
|A08 测试基线|独立临时数据库 pytest 套件；启动脚本单元测试；Playwright Edge smoke；CI 增加后端回归和前端构建任务|`tests/`、`.github/workflows/ci.yml`|13 项 pytest 通过；UI smoke 通过；Q02/Q03 通过；Q01/Q04 未完整执行|

## 2. 实际执行命令与结果

```text
python -m pytest -q tests/test_a_backend.py tests/test_start.py
-> 13 passed（临时 SQLite，未触碰真实库）

cd frontend && npm run build
-> built successfully

python tests/e2e/a_ui_smoke.py
-> UI_SMOKE_OK errs= []

python start.py restart / stop / status
-> PID 14264 启动成功，stop 输出 [OK] 已全部停止，status 未运行
```

浏览器 smoke 覆盖：默认私密写作并保存、公开二次确认取消后改私密、胶囊永久删除文案与取消保留、西洋占位曲不可播放、401 后同账号恢复胶囊草稿、拾瓶不自动调用 AI。无 pageerror。

## 3. 数据迁移与回退

新增表：`reward_claims`、`diary_picks`；新增列：`diaries.operation_id`、`user_flowers.version`。`init_db()` 自动建表；`_migrate_legacy_columns()` 对旧库补列并建立 `diary.operation_id` 唯一索引。旧数据不删除、不改正文；旧 `is_public=false` 仍可读并在胶囊入口展示（A 阶段暂不区分普通私密与未来信，B05 再拆）。

升级前建议（只在正式发布时执行，需要另行授权）：

1. 停服务并备份 `data/healing.db`（含完整停止写入后的 WAL/SHM）。
2. 启动候选，检查 `pragma integrity_check` 和 `pragma foreign_key_check`。
3. 以合成旧库演练两次启动，确认不重复种子、不重复发奖。
4. 回退时停止新版本并恢复升级前快照；若已产生新数据，先保留差异，不直接用旧快照覆盖。

## 4. 未完成/未测（必须交独立验收）

这些条目没有虚报为通过：

- J04 UI 5000/5001 输入、中文输入法、emoji 边界；J07 跨账号残留；J08/J09 分页第 51 篇和第二页失败重试。
- P02 乱序 A/B 响应、P03 发送中换瓶、P04 第 11 条鼓励、P05 空池/断网/目标收回四态。
- R02 第 14 天/断签重连续、R04 0.899/0.900 精确认定、R05 全来源上限、R06 同曲跨日、R08 并发奖励、R09 旧回包乱序。
- G02 七次浇水阈值、G03 故障回滚、G04 并发兑换。
- M02 断网/拒绝播放错误恢复、M03 16 首真实音频头中尾核听与许可记录。
- O04 开发模式一个进程成功一个失败。
- Q01 空库与合成旧库双跑、Q04 全路由矩阵。

独立验收人必须按《静屿-产品重构与交互验收手册》第 9–10 节自行复跑；本报告只填写「开发自测」，不填写独立验收结论。B 阶段暂不开始。
