# UI 改造执行状态

## 范围与顺序

执行依据：[UI_DESIGN_PLAN.md](UI_DESIGN_PLAN.md) 与 [UI_UPGRADE_PLAN.md](UI_UPGRADE_PLAN.md)。
先完成 T1–T5，再推进后续任务；保留方案内图标设计稿、依赖删除和 P3 建议的审批关口。

## T1：代码与专项回归通过

- 修改文件：[GlobalPlayer.vue](../frontend/src/components/GlobalPlayer.vue)。
- 普通控制按钮最小宽高：36px → 44px。
- 手机控制按钮最小宽高：40px → 44px。
- 展开面板按钮最小高度：34px → 44px。
- 未修改播放逻辑、控件顺序、图标字号。
- `git diff --check`：通过。
- `python -m pytest -q tests`：38 passed，538 warnings，22.41 秒；警告来自依赖弃用提示。此结果只证明隔离后端回归通过，不代表 UI 验收完成。
- `node tests/test_player_intervals.mjs`：输出 `PLAYER_INTERVALS_OK`，退出码 0。
- 用户在本机将本次构建的 TEMP/TMP/TMPDIR 指向 `artifacts/build-temp` 后，生产构建成功：226 modules、2.36 秒、`BUILD_EXIT_CODE=0`。
- 随后在当前工作区实跑 `b_player_smoke.py`、`b_player_deep_smoke.py`、`b_ui_smoke.py`：全部通过，退出码 0。
- `b12_layout_smoke.py`：通过；属于模拟视口与 CSS zoom，不代表实体软键盘验证。
- `ui_player_targets.py`：320/390/768/769/1024/1280/1440 七宽度的 scrollWidth 均等于 innerWidth，控制按钮宽高均 ≥44px，面板按钮高 ≥44px，无控制按钮换行、无播放器/底栏重叠、无 pageerror。
- 390/1440 截图及 measurements.json 保存在 `artifacts/ui-upgrade/T1/`。before-css-fixture 是隔离页面注入旧尺寸 CSS 的对比夹具，并非改动前保存的历史截图；已查看手机 after 截图。
- 已提交并推送 `72e0d77`，本地与远端 SHA 一致；生产自动部署结果未核验。

## 构建环境记录（已找到可用办法）

执行 `npm run build --prefix frontend` 两次，均失败于 esbuild 删除 Windows 临时文件，错误为 `Access is denied`。第二次涉及：

```text
C:\Users\dog51\AppData\Local\Temp\esbuild-65fa8acefce3379bedc6fa0d39785e9091559c5094d6c65342d13efe7e7f538c
```

后续权限诊断未发现工具可修复的权限缺失，没有修改任何 Windows 权限。小文本转换正常，大文本转换复现临时文件删除错误。用户在本机把本次构建的 TEMP/TMP/TMPDIR 指向项目内 `artifacts/build-temp` 后构建成功；结束后恢复环境变量。无需改依赖、系统 Node 或构建配置。根因尚未最终确定，不能写成已证明 ACL 缺失。

本次浏览器回归使用用户成功构建后的产物。后续构建继续使用经过验证的项目内临时目录，仅对构建进程生效。

## T2：代码与七宽度专项检查通过

- 三个认证页面卡头替换为 36×36 的「静」方印，404 替换为 48×48 的「屿」方印，添加 aria-hidden；身心调理 h1 移除叶子 emoji。
- 保留表单逻辑、路由和结果卡 emoji；未扩大替换范围。
- 进程级项目内临时目录构建成功（2.88 秒）；A UI、B UI、B12 布局回归通过；pytest 38 passed / 538 warnings。
- `ui_seal_headers.py` 的五页×七宽度共 35 项检查通过，截图与测量在 `artifacts/ui-upgrade/T2/after/`。另从 `72e0d77` 重建改前五页并通过 35 项检查，对照图在 `before-72e0d77/`；已查看手机登录页改前及改后截图。最新源码与构建已恢复并复验通过。
- 下一步提交 T2，再进入 T3；生产部署结果单独核验。

## 其余任务

T3–T9、U1–U15：未实施。P3 与方案中明确要求批准的事项：未代替负责人批准。
