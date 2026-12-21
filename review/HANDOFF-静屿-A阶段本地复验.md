# 静屿｜A 阶段本地复验中断交接

2026-12-20，用户要求暂停并交接。下一位负责**独立验收本地代码**，不是继续开发。暂不进入 B、不要提交或推送、不要连接服务器、不要启动原项目服务、不要读写真实用户数据库。不要把上次报告的 37/38 直接当结论。

## 1. 验收对象与已完成的工作

- 仓库 `C:\Users\dog51\Desktop\webwrold`，HEAD `753dad7856b01ba2c864eea6bd262685ce6a51be`，功能候选 `0ed13cd`，第一次未通过版本 `65b2644`。用户最新明确指定**按本地工作区验收**，优先于只验 Git 提交。上轮 Luna 在验收时实际改动了代码，混合了本地和提交版结果。不要还原这些改动，也不要把本地结果算给远端。
- 本轮开始时有 8 个已跟踪文件与 HEAD 不同：`app/routers/{music,profile}.py`、`frontend/src/views/diary/DiaryWriteView.vue`、`frontend/src/views/mood/MoodCalendarView.vue`、`frontend/src/views/profile/ProfileView.vue`、`tests/test_a_rework.py`、开发返工报告和 `review/A-rework1/返工自测记录.md`。`review/A-rework2/` 未跟踪。先 `git -c core.quotepath=false status -sb` 对照，若又有改动则重新冻结快照。
- 本轮已用 `tmp/luna-review/setup.py` 从本地逐文件复制 165 个受跟踪的源码、测试和静态文件到 `tmp/luna-review/clean/`，没有复制 `.env`、用户库或上传目录。`prior/` 为 fc68b5a 的 app。`proof/snapshot.json` 是文件哈希清单，清单自身 SHA256 `3c8726037eb8c7b04fd8b44223baa842e360787c69f652cb29f87d53709a9b3c`。可直接复用，**不要在已有目录重复执行 setup.py**。若需重建，复制 setup.py 到另一个全新子目录，从仓库根运行。
- 已确认该副本 `python -m pytest -q tests --disable-warnings --tb=line --show-capture=no` 21 passed、277 warnings，8.43s；`npm --prefix frontend ci`、`npm --prefix frontend run build` 退出码均 0。见 `tmp/luna-review/proof/{codes.json,pytest.txt,install.txt,build.txt}`。以上仅为开发测试重跑，不是独立通过证明。**本轮还没运行独立场景，没填新台账。** 本轮没改业务、没启动后台服务，构建任务已结束。

## 2. 先读资料，核实证据

1. [实施与验收手册](../docs/静屿-产品重构与交互验收手册.md) 第 0、1、3、5、8–11 节，尤其第 9 节 38 个 A 用例。原始[验收台账](../静屿-分批验收台账.xlsx)，保留开发自测 G 列和原公式；对副本填 H–M，N 列公式不要改成常量。处理 Excel 先加载 office 技能。
2. [第一次独立报告](A-65b2644/独立验收与返工.md) 和同目录 Excel、ZIP；[返工自测报告](../docs/静屿-A阶段-返工自测报告.md)、[第二轮报告](A-rework2/第二轮独立验收.md)、同目录 Excel 与 ZIP。第二轮的概览曾手填静态值，必须重新从证据得出结果。其 `final_extra.json` 所见为 `rollback_claim=1,target_record=0`，与报告声称回滚相矛盾。原日志里账号切换测试还清了 localStorage 并重新加载，不能证明 SPA 内切换。CI 绿色是 `50627916178`，不是失败的 `50627627755`。
3. [所有者说明](A-rework2/M03-所有者确认.md)：用户口述古典曲可用，西洋 6 首没有音源、刻意占位。不要把占位本身判故障，也不要把口述扩大成逐首核听或版权文件已归档。M03 人工头中尾听感无逐曲记录则仍未测。`M03-probe.json` 原来就是 0 字节，不作证据。

## 3. 复跑路线（只在隔离副本）

`tmp/luna-review/` 已从首次 ZIP 提取 `check.py extra.py ui.py more.py messages.py switch.py ops.py`。这是旧版观察脚本，运行前审阅并适配，不能照抄结论。用项目 Python 从仓库根执行 `python tmp/luna-review/<脚本>.py`。先确认 check.py 在 import app 前固定临时 SQLite、日志、空 AI key、独立静态目录，所有写入在副本内。不得运行 `tmp/verify267/final_extra.py`：它曾覆盖原仓库第一首 MP3，上轮已还原。旧 `tmp/verify267/report2.py` 预填通过，绝不可用于新报告。

- **R03/R04/R05/R08**：check.py 的 `patch.object(music,'now_utc_naive',...)`、`patch.object(fs,...)` 改为 patch `app.utils.timeutil.now_utc_naive`；R06 不能仅改旧流水时间，新版有窗口表，应推进统一时钟。并发屏障放 `app.routers.music.claim_music_window` 调用处，包装后调用原函数并断言入场两次，不能把屏障放在已有一方被挡掉的 grant_energy，也不能只 patch services 模块未被路由引用的对象。核对同曲两会话仅一笔。另造同日已有 20 点其他曲流水、尚未占窗的目标，尝试领取后用新连接检查窗口、流水，推进上海午夜再领。SQLite 首次 begin_nested 可能独立提交，外层 rollback 不一定撤销，须实测。用例勿把修改 API 返回值当证据。
- **R07/R09**：每次 GET 验证不写，展示后 POST `/{id}/picked` 并检查 10 个不同瓶；旧脚本只在最后 POST。核对单/批心情、兑换、日记、音乐的真实响应和反序应用。当前本地 UI 在写日记和心情徽章提示读 `b.leaves`，但 `app/services/energy_service.py:390–394` 只给 name/image/description；建议造第 30 篇或第七日检查是否出现 `undefined`。`app/routers/music.py` 有两处同名 leaves_balance。以上是线索，勿写成已复现。
- **J05/J07/J08/J09**：more.py 旧脚本在改文 409 和请求中继续编辑后仍等待列表，改为验证留在编辑页、文本保留、再次保存及列表真实结果。另测成功回包后 700ms 跳转间隙继续写或再次点击。switch.py 构造未读 1→0，原地过期重登，不清 storage，不刷新。ui.py 要让 52/51 篇两个列表均加载到末页，第二页失败重试不跳页，并测删除首屏一条后继续加载和末页删除，有无漏项。两视口均测。
- **P/M**：messages.py 收回后发送按钮应消失，旧脚本对已消失按钮调用 is_enabled 会超时，应查 count；ui.py 核对旧 AI 请求延迟、200/201 emoji、真实播放拒绝与缺文件、全占位直达。禁外部网络，使用合成账号。跨模块复跑访客、登录、恢复和 404。
- **G/O/Q**：check.py 复验花期、流水与故障回滚、并发兑换、迁移恢复。ops.py 旧假元数据会让两项都被拒绝，部分停服要用真实本次子进程身份和仅模拟终止结果；不要结束不明 PID。上轮曾遗留 50732，旧 PID 不得直接杀。Q02 用临时哨兵；Q03 核对 `.github/workflows/ci.yml` 两个 pytest 命令仅跑 test_a_backend 和 test_start，未纳入 test_a_rework；不要用云端绿替代本地快照。对照 `git diff --check 65b2644..HEAD` 与本地差异。

## 4. 最终交付

新建 `review/A-local-3c872603/`，不覆盖任何旧报告。逐项注明独立实跑、仅审阅、未测或阻塞，附实测值、脚本、截图、日志、主机环境和快照 ID；不要打包库、账号凭据、原始日志全文。汇总由逐项结果计算，核实 ZIP 索引对应真实文件。按手册第 10 节，任一 P0 失败/未测/证据不足拒绝放行，P1 未闭环退回；独立验收只出结论，不边验边修。用户本次因 API 预算要求暂停，此文件即当前交接点。
