---
name: mycodes-git-audit
description: 核实 /Users/jiangfeng/000mycodes 下所有非测试仓库的 git 健康度并生成固定样式的核查表：未提交变更、未推送 commit、与远端同步、是否已合入 origin/main、开放 PR 及其 CI、GitHub Actions 最新运行与报错。当用户要求“核实 000mycodes 的仓库 / 检查所有仓库 git 情况 / 全量巡检 / 列个表（仓库、分支、未提交、未推送、同步、已合并 main、开放 PR、PR 状态）”或询问其中任一项时使用。
---

# 000mycodes Git 全仓巡检

## 环境前提

- 仓根目录 `/Users/jiangfeng/000mycodes` 只在本机 Mac（设备 `client:1044603:2117010759880075`）上。若当前环境没有该目录，先切到该设备再执行。
- 依赖：`git`、已登录 `bayernjf` 的 `gh`、`python3`（仅标准库）。
- 只读巡检：允许 `git fetch --prune origin` 更新远端引用；**不得** commit、push、pull、merge 或修改任何仓库，除非用户另有明确指令。

## 步骤

1. 运行收集脚本（默认输出 Markdown 报告，约 25 秒）：

   ```bash
   python3 "<本 Skill 目录>/scripts/collect.py"
   ```

   - 自动枚举根目录下带 `.git` 的子目录，并按 `bayjf/docs/TEST_REPOS.md` 排除测试仓（当前为 `git-e2e-test`、`pr-helper-git-sync-test`）。
   - 需要原始字段时加 `--json`；`--root` 可换根目录；`--days N` 调整 Actions 异常回看窗口（默认 7 天）。
2. 直接以脚本输出的 Markdown 作为报告主体（表格样式已固化，不要改列名/列序），可按用户当下措辞在开头补一句结论。
3. 回复末尾按用户约定附：**信心指数（1–10）** 和来源说明（“来源：本轮 collect.py 实测输出，核对时间 …”）。若脚本输出里有“⚠️ 采集异常”，照实转述，不得省略或猜测。

## 固定表格样式

- 表头固定：`仓库 | 分支 | 未提交 | 未推送 | 同步 | 已合并 main | 开放 PR | PR CI`（数字列右对齐）。
- 只列“有情况”的仓库；完全干净（未提交=0、未推送=0、与远端同步、已合入 main、无开放 PR）的仓不占表行，在表后一句“其余 N 个仓库完全干净：…”列出。
- 取值约定：
  - 未提交：工作区变更文件数（`git status --porcelain`，含未跟踪）；未推送：`@{u}..HEAD` commit 数；无上游写 `—`。
  - 同步：本地 HEAD 与 `origin/<branch>` 一致（ahead=0 且 behind=0）为 ✅，否则 ❌。
  - 已合并 main：`git diff --quiet origin/main HEAD` 通过为 ✅，否则 `❌（+N）`，N 为 HEAD 领先 `origin/main` 的 commit 数；无 `origin/main` 写 `—`。
  - 开放 PR：无写 `无`，有则写 `#123`（多个用 `、` 连接）。
  - PR CI：无 PR 写 `—`；有 PR 时，所有检查通过（SUCCESS/SKIPPED/NEUTRAL）且非 draft 且 `mergeStateStatus=CLEAN` 为 ✅，否则 ❌。失败 check 名、PR 链接写在表后“开放 PR”段。
- 排序：按待办量——未推送数降序 → 领先 main 数降序 → 仓库名升序。
- 表下用斜体一行写口径（脚本已生成）。
- 表后依次（有内容才写）：`### 未推送 commit`（每仓列 `短 sha + 标题`）、`### 开放 PR`、`### GitHub Actions`。

## 判定口径

- 有情况 = 未提交 > 0 或 未推送 > 0 或 同步 ❌（含无上游）或 未合并 main 或 有开放 PR。
- Actions：有 workflow 的仓看最新一次 run；非 success 的逐条列 run 名字 / 结论 / 分支与短 sha / 时间 / 链接。近 N 天出现过失败或取消、但已被后续 success 覆盖的，单列一行汇总。无 workflow 的仓列名字。
- 数据必须来自本轮运行；不得复用历史结果。若某仓 `git fetch` 或 `gh` 调用失败，在末尾“⚠️ 采集异常”注明，不臆测补值。