# bayjf-skills

Michael（BayJF）的 Agent Skills 仓库：自建 / 定制的 skills 在这里做版本管理并推送到 GitHub。

本机所有 agent 统一从 `~/.agents/skills` 发现 skill；本仓的自建 skill 实体通过 symlink 挂到该目录（唯一实体在本仓，不保留复制副本）。本机 skill 管理约定见 `bayjf` 仓库的 `docs/SKILL-CONVENTION.md`。

## 目录结构

```text
skills/
└── mycodes-git-audit/
    ├── SKILL.md
    └── scripts/collect.py
```

## 当前 skills

| Skill | 用途 |
|---|---|
| `mycodes-git-audit` | 核实 `/Users/jiangfeng/000mycodes` 下非测试仓库的 git 健康度、开放 PR 与 GitHub Actions，输出固定样式核查表 |

本仓只放自建 skill；第三方 skill 不复制入库，来源与维护方式见 [`THIRD_PARTY_SKILLS.md`](./THIRD_PARTY_SKILLS.md)。

## 本机接入

```bash
ln -s ~/000mycodes/bayjf-skills/skills/<skill-name> ~/.agents/skills/<skill-name>
```

需要让不直接读 `~/.agents/skills` 的 app（Claude Code、Trae CN、豆包工作等）也能加载时，再在该 app 的 skills 目录建指向 `~/.agents/skills/<skill-name>` 的 symlink。

## 新增 skill

1. 在 `skills/<skill-name>/` 下新建 `SKILL.md`，frontmatter 的 `name` 与目录名一致（小写字母、数字、连字符）。
2. 在 `~/.agents/skills/<skill-name>` 建 symlink 指向本仓对应目录。
3. 提交并推送。