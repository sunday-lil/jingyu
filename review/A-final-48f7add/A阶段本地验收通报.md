# 静屿 A 阶段本地验收通报（48f7add 快照）

**结论：🟢 本地代码验收通过，可以推送；推送后四项 CI 在 `cbd4421` 全绿即可进入 B 阶段。** 这是基于本地实际代码的独立复验，不把开发者自测或上一轮已失败结论直接当通过。正式服务器仍未触碰。

## 本轮验收对象

- 仓库：`C:\Users\dog51\Desktop\webwrold`
- 本地 `HEAD`：`cbd442148cf5f8865f7b25c9939f95b8884b6d06`；已推送，`origin/main` 与本地一致（包含 R04 修复、徽章字段回归、返工报告三个提交）
- 验收快照：从本地工作区复制 165 个受跟踪源码/测试/静态文件到 `tmp/accept-final/clean/`；未复制 `.env`、`data/`、真实数据库或上传内容。清单 SHA-256：`48f7addce36e68e5f2f06ca434bde7b322eac2d74f3b2f8b0374be4d18e41cd7`
- 当前工作区没有业务代码未提交修改；只有验收 `review/` 材料和交接文件未跟踪。本轮没有修改业务代码；独立复验通过后按用户要求推送了已有三个提交，没有操作正式服务器。

## 关键返修项的独立复验

前一轮本地验收的 **R04 P0 失败**是唯一代码阻断：当同日已有 20 条听曲流水时，目标曲返回 `granted=false`，但 `MusicListenReward` 仍留下 1 行，导致未发奖却占用窗口。

本轮在新快照上重新复现并验证修复：

| 复验 | 独立实测 | 结论 |
|---|---|---|
| R04 同日额度满 | 目标曲返回 200 / `granted=false` / `今日露水已达上限`；**claims=0、target records=0、余额=0** | 通过，修复前问题不再复现 |
| R04 次日重试 | 推进上海业务日至次日，同一曲 `granted=true`，claims=1、目标流水=1、余额=1 | 通过 |
| R04 过期旧窗口 + 当日满额 | 旧窗口存在但超过 24h，额度已满后请求仍为 claims=0、records=0 | 通过 |
| R04 24h 边界 | +0 发、+86399 拒、+86400 发、+86401 拒 | 通过 |
| R08 同曲并发 | 两个独立会话在 `claim_music_window` 入口屏障；仅一方 `granted=true`，claims=1、流水=1、余额=1 | 通过 |
| 徽章返回字段 | 触发“琴音知音/日记达人”时 `new_badges[].leaves` 为真实奖励值（实测 10/20）；前端 toast 读取每枚奖励 | 通过 |
| G01 浇水流水 | 两次成功浇水对应两条 `water=-1` 流水，余额与阶段一致 | 通过 |
| R07 拾瓶 | GET 后 `DiaryPick=0`；显式 POST picked 后 1；重复 POST 仍 1 | 通过 |
| R03 跟练跨日 | 上海午夜前后两个请求均 200（同一自然日重复仍拒绝） | 通过（单场景） |

R04 的修复点位于 `app/routers/music.py` 的额度拒发分支：调用 `release_music_window(user, music_id, now)` 后提交，仅释放时间戳匹配的本次窗口；不删除其他请求已推进的窗口。

## 其它本轮实测/继承结果

- 隔离副本 `python -m pytest -q tests`：**23 passed**（临时 SQLite；`pytest.txt`）
- `npm ci`、`npm run build`：退出码 0（`codes.json`、`build.txt`）
- `tests/e2e/a_ui_smoke.py`：`UI_SMOKE_OK errs=[]`
- 修正隔离观察脚本后复跑其余业务：R01/R02/R05/R06/R09、P04、G02/G03/G04、M01、Q01 迁移与备份；结果见 `check2.log` / `checks.json`：
  - 每日来源额度：checkin 5、write_diary 10、encourage 10、listen_music 20、baduanjin 1；超额请求被拒绝/截断；
  - R06 同曲重复不凑不同曲徽章；满足 10 首不同有效曲后只发一次“琴音知音”；
  - P04 第 11 条鼓励仍创建、通知仍产生，但不发第 11 点露水；
  - G02 花期阈值与 168h/168h+1s 枯萎；G03/G04 并发拾叶/兑换与回滚；
  - M01：16 首经典可播，6 首西洋占位均为 `playable=false`，完播请求返回 400；
  - Q01：旧结构库两次初始化/迁移后旧正文、余额与完整性保持不变，种子 22 曲/28 商品不重复，完整性 `ok`、外键异常空。
- 真实浏览器（Edge，390×844 与 1440×900）本轮复跑：
  - 未读徽标从源账号 1 切换至新账号 0；
  - 分页第 2 页请求失败后重试仍请求第 2 页，随后加载到 53/53（52 私密 + 1 公开）；
  - P02 延迟旧 AI 请求切瓶后新瓶 loading=0、按钮可用、无旧文案；
  - P05 目标收回后旧卡片/发送按钮清除；
  - M02 `play()` 拒绝后按钮恢复 ▶、显示错误提示、`audio.paused=true`，两视口无 pageerror。
- 其余未改动项继承第二轮独立验收证据（37 项通过）及 gpt-astra 的交接记录；没有把旧结论冒充本轮新跑。

## M03 音频

所有者已明确确认：

- 16 首古典古筝曲目可以播放/使用；
- 6 首西洋曲目没有音源，当前是刻意静音占位文件，不应当作播放器故障。

因此 M03 按**所有者确认/上线授权**接受，占位曲继续标记 `playable=false`。此前未完成的是逐曲人工头中尾听感表和版权来源归档；本轮没有伪造这些记录。若团队按手册第 9 节原文要求逐曲留表，应在上线后补档，不阻塞本次本地代码验收。

## CI / 推送前置

本地 `.github/workflows/ci.yml` 的两个 pytest 任务现已包含：

```text
tests/test_a_backend.py tests/test_start.py tests/test_a_rework.py
```

本地隔离快照已验证后端测试、前端锁定安装与构建、浏览器 smoke 均通过。随后按要求推送 `cbd4421`，GitHub Actions run **50732892278** 已完成且该 SHA 的四个 job 全部成功：`backend=success`、`frontend=success`、`e2e=success`、`windows=success`。远端 `origin/main` 与本地 `HEAD` 均为 `cbd4421`。

## 最终判定

| 类别 | 结果 |
|---|---|
| R04 P0 返修 | ✅ 独立复测通过 |
| R08 并发、R07 拾瓶、G01 流水、R03 跨日 | ✅ 通过 |
| 其余 A 阶段 P0/P1（继承第二轮独立结果 + 本轮回归） | ✅ 通过 |
| M03 人工逐曲听感表 | ⚠️ 所有者已确认可用；逐曲表未留档（上线后补） |
| 本地构建/浏览器/测试 | ✅ 通过 |
| 远端 CI（`cbd4421`） | ✅ run 50732892278：backend/frontend/e2e/windows 全 success |
| 正式服务器/真实数据库 | 未操作 |

**最终放行：本地验收通过，三个提交已推送，远端 `cbd4421` 四项 CI 全绿，可以进入 B 阶段。** M03 按所有者确认留档；本轮报告是验收通报，不替代正式部署审批。

## 证据文件

- [snapshot.json](snapshot.json)：165 个快照文件哈希及 SHA-256 身份
- [audit_api.json](audit_api.json)：J05/R04/R08/R03/R07/G01 独立接口结果
- [audit_cap.log](audit_cap.log) / [cap_extra.json](cap_extra.json)：额度耗尽、次日重领、过期窗口复验
- [browser_audit.log](browser_audit.log) / [audit_browser.json](audit_browser.json)：两视口浏览器反例
- [check2.log](check2.log) / [checks.json](checks.json)：R01/R02/R05/R06/R09/P04/G02/G03/G04/M01/Q01 观察记录
- [pytest.txt](pytest.txt)、[build.txt](build.txt)、[smoke.txt](smoke.txt)、[codes.json](codes.json)
- 独立观察脚本：`audit_api.py`、`audit_cap.py`、`audit_cap_extra.py`、`browser_audit.py`、`check2.py`
- 旧验收材料保持不变：`review/A-65b2644/`、`review/A-rework2/`、`review/A-local-3c872603/`
