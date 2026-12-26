# AGENTS.md — bayjf-skills

Michael（BayJF）的 Agent Skills 仓库（不参与 Tier）。自建 / 定制的 skill 实体放在
`skills/<skill-name>/`，本机各 agent 通过 `~/.agents/skills/<skill-name>` symlink 发现和执行。

## 先读

1. `README.md`：目录结构、本机接入命令与新增 skill 步骤。
2. `THIRD_PARTY_SKILLS.md`：第三方 skill 来源与维护规则。
3. 全局规范（本地 `../bayjf/docs/`；远程兜底读 GitHub）：
   - Git / 提交：[GIT-CONVENTION.md](https://github.com/bayernjf/bayjf/blob/dev/docs/GIT-CONVENTION.md)
   - 本地 skill 管理：[SKILL-CONVENTION.md](https://github.com/bayernjf/bayjf/blob/dev/docs/SKILL-CONVENTION.md)

## 硬约束

- `skills/` 只放自建 / 定制 skill；第三方 skill 不复制入库，只在 `THIRD_PARTY_SKILLS.md` 登记来源地址。
- 新增 / 修改自建 skill：实体在 `skills/<name>/`（`SKILL.md` frontmatter 的 `name` 与目录名一致），并在本机建 / 保留 `~/.agents/skills/<name>` → 本仓 `skills/<name>` 的 symlink。
- 不提交 `.DS_Store`、`__pycache__/`、`*.pyc` 等生成物。
- 改动后同步更新 `README.md` 的「当前 skills」/ 目录结构或 `THIRD_PARTY_SKILLS.md`，必要时更新「最后核对」日期。

## Git

遵循 `../bayjf/docs/GIT-CONVENTION.md`（远程 / CI 兜底读 [GitHub](https://github.com/bayernjf/bayjf/blob/dev/docs/GIT-CONVENTION.md)）：

- 只有 `dev` 与 `main` 两个长期分支；`main` 纯生产，禁止直接 commit / push，只通过 `dev → main` PR 合入；`dev` 为日常开发分支，可直接提交推送。
- 提交信息用英文 Conventional Commits，subject ≤ 50 字符，每个提交带 body；一个提交只处理一个独立目的；不加 AI co-author。
- push 前执行 `git pull --rebase origin <当前分支>`。
- 保留已有未提交改动，不使用破坏性 reset / checkout；遇到冲突停下来交给 owner，不自动解决。
- 临时分支（`feature/*`、`fix/*`、`chore/sync-*`）合完即删，最终只保留 `dev`、`main`。

## 验证

- 文档改动：`git diff --check`。
- 改 `skills/*/scripts/*.py`：`python3 -m py_compile <file>`；改 `SKILL.md`：核对 frontmatter `name` 与目录名一致。
- 改 symlink / 接入方式：实测 `~/.agents/skills/<name>` 指向本仓 `skills/<name>` 且可读到 `SKILL.md`。