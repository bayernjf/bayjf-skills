# 第三方 Skills 清单

> 维护本机 `~/.agents/skills` 中**来自第三方**的 skill，记录上游地址、本机条目与安装/更新方式。
> 本仓 `skills/` 只放自建 skill；第三方 skill 不复制入库，只在此登记。
> 最后核对：2026-12-26（本机 `~/.agents/skills` 实测 53 个条目：第三方 51 个 + 自有/自建 2 个）。
> 所有 GitHub 仓库 2026-12-26 经 `gh api repos/<owner>/<repo>` 实测存在且未 archived。

## 汇总

| 来源 | 上游地址 | 本机 skill | 数量 | 安装 / 更新方式 |
|---|---|---|---:|---|
| Leonxlnx/taste-skill | <https://github.com/Leonxlnx/taste-skill> | 见下方 1.1 | 13 | `npx skills` 安装；`~/.agents/.skill-lock.json` 登记 `sourceUrl=https://github.com/Leonxlnx/taste-skill.git` |
| nextlevelbuilder/ui-ux-pro-max-skill | <https://github.com/nextlevelbuilder/ui-ux-pro-max-skill> | `ui-ux-pro-max`、`design`、`design-system`、`ui-styling`、`banner-design`、`brand`、`slides` | 7 | 对应上游 `.claude/skills/` 下 7 个同名 skill；可用 `uipro`（npm `ui-ux-pro-max-cli`，`uipro init --ai universal`）或手工对照上游更新 |
| vercel-labs/skills | <https://github.com/vercel-labs/skills> | `find-skills` | 1 | `npx skills` 安装；同一份 `~/.agents/.skill-lock.json` 登记 |
| zarazhangrui/follow-builders | <https://github.com/zarazhangrui/follow-builders> | `follow-builders` | 1 | 该目录本身是 git clone（origin `git@github.com:zarazhangrui/follow-builders.git`），`git pull` 更新；上游自动更新 feeds |
| volcengine/ark-cli | <https://github.com/volcengine/ark-cli>（npm `@volcengine/ark-cli`） | `arkcli-*`（24 个，见 1.2） | 24 | 由 `arkcli +connect` 安装并管理（记录在 `~/.agents/skills/.arkcli-managed-skills.json`）；升级 `arkcli` 后重跑 `arkcli +connect` |
| douyin-open-cli（抖音开放平台） | 安装源 <https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli>；平台 <https://open.douyin.com> | `douyin-open-cli` | 1 | 由 `douyin-open-cli install.sh` 管理：二进制 `~/.local/bin/douyin-open-cli`，安装记录 `~/.local/bin/.douyin-open-cli-install` 与 skill 内 `.douyin-open-cli-managed` |
| Orca 应用内置 | <https://github.com/stablyai/orca> | `orca-cli`、`orca-computer-use`、`orchestration` | 3 | 随 Orca 桌面端同步（`/Applications/Orca.app`，bundle `com.stablyai.orca` v1.4.320）；`~/.agents/.orca-skill-digests/` 记录摘要 |
| CuaDriver 应用内置 | <https://github.com/trycua/cua>；文档 <https://cua.ai/docs/cua-driver/> | `cua-driver` | 1 | `~/.agents/skills/cua-driver` 是指向 `/Applications/CuaDriver.app/Contents/Resources/Skills/cua-driver` 的 symlink（bundle `com.trycua.driver` v0.2.0）；随应用更新 |

### 1.1 taste-skill 本机映射

| 本机 skill | 上游 skillPath |
|---|---|
| `stitch-design-taste` | `skills/stitch-skill/SKILL.md` |
| `redesign-existing-projects` | `skills/redesign-skill/SKILL.md` |
| `minimalist-ui` | `skills/minimalist-skill/SKILL.md` |
| `industrial-brutalist-ui` | `skills/brutalist-skill/SKILL.md` |
| `imagegen-frontend-web` | `skills/imagegen-frontend-web/SKILL.md` |
| `imagegen-frontend-mobile` | `skills/imagegen-frontend-mobile/SKILL.md` |
| `image-to-code` | `skills/image-to-code-skill/SKILL.md` |
| `high-end-visual-design` | `skills/soft-skill/SKILL.md` |
| `gpt-taste` | `skills/gpt-tasteskill/SKILL.md` |
| `full-output-enforcement` | `skills/output-skill/SKILL.md` |
| `design-taste-frontend-v1` | `skills/taste-skill-v1/SKILL.md` |
| `design-taste-frontend` | `skills/taste-skill/SKILL.md` |
| `brandkit` | `skills/brandkit/SKILL.md` |

（`find-skills` 的 `skillPath` 为 `skills/find-skills/SKILL.md`，来自 vercel-labs/skills。）

### 1.2 arkcli 系列（24）

`arkcli-agent`、`arkcli-api-explorer`、`arkcli-auth`、`arkcli-billing`、`arkcli-chat`、`arkcli-code-example`、`arkcli-config`、`arkcli-connect`、`arkcli-custommodel`、`arkcli-deploy`、`arkcli-doctor`、`arkcli-gen`、`arkcli-helper`、`arkcli-infer-endpoint`、`arkcli-models`、`arkcli-onboard`、`arkcli-plans`、`arkcli-pricing`、`arkcli-profile`、`arkcli-resources`、`arkcli-shared`、`arkcli-train-finetune`、`arkcli-understand`、`arkcli-usage`。

本机记录：`~/.agents/skills/.arkcli-managed-skills.json`（`owner=arkcli`，`product=arkcli-volc`）；CLI 位于 `/opt/homebrew/bin/arkcli` → `@volcengine/ark-cli`（2026-12-26 本机 v1.0.8，提示可升 1.0.49）。

## 2. 非第三方（自有 / 自建，仅对照用）

| Skill | 位置 / 地址 | 说明 |
|---|---|---|
| `mycodes-git-audit` | 本仓 `skills/mycodes-git-audit/` | 自建；`~/.agents/skills/mycodes-git-audit` 为指向本仓的 symlink |
| `work-learn` | <https://github.com/bayernjf/work-learn> | BayJF 自有项目 `work-learn` 配套的 skill（Work Learn MCP），非第三方 |

## 3. 维护规则

1. 新增第三方 skill 时，先确认上游地址，再在本文件「汇总」表登记：来源、地址、本机 skill 名、数量、安装/更新方式；有本机安装记录文件的（如 `.skill-lock.json`、`.arkcli-managed-skills.json`）一并写明。
2. 不要将第三方 skill 复制进本仓 `skills/`；本仓只维护自建 skill。
3. 升级优先走原安装渠道（`npx skills` / `uipro` / `arkcli +connect` / `git pull` / 应用更新 / 重跑 `install.sh`），不要手工改第三方 skill 文件。
4. 卸载时删除 `~/.agents/skills/<name>` 及各 app 目录的对应 symlink，并从本文件移除条目。
5. 上游仓库失效、改名或 archived 时，在备注中记录日期与替代地址；改完更新「最后核对」日期。