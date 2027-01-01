# 静屿 · 文档地图

> 当前版本：**v2.8.2**（2027-01-01）
> 本目录只放过程文档；根目录保留 [README.md](../README.md)（产品首页 + 开发者速查）、[AGENTS.md](../AGENTS.md)（工作规则）、[DESIGN.md](../DESIGN.md)（人/AI 共用视觉契约）与 [deploy.ps1](../deploy.ps1)（Windows Server 一键部署脚本），其余为代码 / 配置 / 启动脚本。

## 一、按角色读

| 你是 | 先读 | 再读 |
|---|---|---|
| 第一次访问项目 | [README.md](../README.md) | — |
| 接手的 AI / 新开发者 | [HANDOFF.md](HANDOFF.md) | [ARCHITECTURE.md](ARCHITECTURE.md) → [DEVELOPMENT.md](DEVELOPMENT.md) |
| 想知道「现在能不能跑」 | [PROJECT_STATE.md](PROJECT_STATE.md) | [DEPLOYMENT.md](DEPLOYMENT.md) |
| 要改代码 | [AGENTS.md](../AGENTS.md) + [DEVELOPMENT.md](DEVELOPMENT.md) | [HANDOFF §6 已知坑](HANDOFF.md) |
| 要部署 | [DEPLOYMENT.md](DEPLOYMENT.md) | [.env.example](../.env.example) |
| 只想看某版本改了什么 | [CHANGELOG.md](CHANGELOG.md) | — |
| 想接真实音频 | [曲目清单.md](曲目清单.md) | [ARCHITECTURE §9.5](ARCHITECTURE.md) |

## 二、每份文档的职责（避免重复）

| 文档 | 只负责 | 不负责 |
|---|---|---|
| [README.md](../README.md) | 产品介绍、快速启动、模块一览、开发者速查、关键文件表 | 版本历史、详细踩坑、完整部署步骤 |
| [DESIGN.md](../DESIGN.md) | v2.8.0–v2.8.2「雾海编辑风 / 潮汐手账」设计令牌、字体、导航/首页/音律/播放器/其余页面功能位/时段/过场/印章契约、AI 改 UI 流程 | 版本流水账、部署步骤、后端 API |
| [UI_IMPLEMENTATION_STATUS.md](UI_IMPLEMENTATION_STATUS.md) | v2.8.0–v2.8.2 UI 改造逐项状态、验收证据、已知偏差与对齐/清理记录 | 设计原则（→ DESIGN.md）、版本流水账 |
| [UI_PLAN_MASTER.md](UI_PLAN_MASTER.md) | 合并后的唯一 UI 执行入口：T1–T9、U1–U15、P3、验收命令与文档职责 | 详细历史提案（→ UI_DESIGN_PLAN / UI_UPGRADE_PLAN） |
| [deploy.ps1](../deploy.ps1) | Windows Server 一键部署/更新脚本：检查安装 Git/Python/Node、克隆仓库、建 venv、生成 `.env`、构建、启动与 HTTP 验证 | Linux/systemd、HTTPS 反代配置、业务代码 |
| [HANDOFF.md](HANDOFF.md) | 接手上下文、技术栈、项目结构、关键决策、已知坑、改动指南 | 逐版本流水账（→ CHANGELOG） |
| [PROJECT_STATE.md](PROJECT_STATE.md) | 当前状态快照、模块矩阵、数据快照、已知问题、TODO | 历史变更详情（→ CHANGELOG） |
| [静屿-A阶段-自测报告.md](静屿-A阶段-自测报告.md) | v2.6.7 开发自测范围、通过项、未测项、迁移与回退 | 独立验收结论（待独立验收人填写） |
| [静屿-A阶段-返工自测报告.md](静屿-A阶段-返工自测报告.md) | v2.6.8 对第一次独立验收 19 项失败的返工自测记录 | 第二轮独立验收结论（待验证） |
| [静屿-B阶段-自测报告.md](静屿-B阶段-自测报告.md) | B01–B06 开发自测、后续 v2.7.2 首页层级复核结果与未测实体设备边界 | 代替独立复核报告或实机验收结论 |
| [B阶段独立复核报告](../review/B-local-e6f3403/B阶段独立复核报告.md) | B 阶段独立复核发现、修正与有条件通过的范围 | 声称全矩阵/实体设备无条件通过 |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 为什么这样分层、数据流、鉴权、AI、后台、安全的架构解释 | 操作步骤（→ DEVELOPMENT / DEPLOYMENT） |
| [DEVELOPMENT.md](DEVELOPMENT.md) | 开发铁律、前端开发模式、常见改动流程、踩坑复现与修法 | 产品介绍、部署上线 |
| [DEPLOYMENT.md](DEPLOYMENT.md) | 宝塔 / systemd / nohup 部署、Nginx、HTTPS、备份、验证 | 功能设计、版本历史 |
| [CHANGELOG.md](CHANGELOG.md) | **全部版本变更历史**（v2.2.2 → v2.8.2） | 当前状态、操作指南 |
| [曲目清单.md](曲目清单.md) | 22 首曲目清单、音频放置方式、当前接入状态 | 音频架构决策（→ ARCHITECTURE） |
| [HOME_REDESIGN_PROPOSAL.md](HOME_REDESIGN_PROPOSAL.md) | 首页重构设计提案（第一期已落地；v2.7.1–v2.7.3 已重整入口层级与视觉系统，小岛等级第二期仍待拍板） | 已上线功能说明 |
| [静屿-产品重构与交互验收手册.md](静屿-产品重构与交互验收手册.md) | 交接版 1.0 的验收边界与 B11–B61 清单（历史基线文档） | 当前版本状态或实体设备已通过证明 |
| [AGENTS.md](../AGENTS.md) | AI/自动化开发者的硬性工作规则（自测、文档、推送） | 技术细节 |

## 三、事实优先级

1. **代码**是唯一事实来源；文档与代码冲突时，以代码为准并立即修文档。
2. **CHANGELOG** 是历史事实；其他文档只保留「当前仍有效」的信息。
3. 版本号以 [app/main.py](../app/main.py) `FastAPI(version=...)` 为准（当前 `2.8.2`）。

## 四、维护规则

- 改代码必须自测，并在**同一个 commit** 更新受影响的文档；完成后用 `gh` 推送到 `origin/main`。详见 [AGENTS.md](../AGENTS.md) 与 [HANDOFF §12](HANDOFF.md)。改前台 UI 前先读 [DESIGN.md](../DESIGN.md)，不要另起一套视觉语言。
- 新增文档前先问：能否并入现有文档？只有「独立主题 + 长期维护」才新建文件。
- 历史版本信息只写进 [CHANGELOG.md](CHANGELOG.md)，不要再往 README / HANDOFF / PROJECT_STATE / ARCHITECTURE / DEPLOYMENT / DEVELOPMENT 顶部堆版本块。
- 提交前跑一次 Markdown 相对链接检查；链接一律写「从本文件出发」的相对路径。
