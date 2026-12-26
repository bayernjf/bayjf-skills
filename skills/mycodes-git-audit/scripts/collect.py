#!/usr/bin/env python3
"""Collect git / PR / Actions health for every non-test repo under 000mycodes.

Modes:
  default        print a ready-to-use Markdown report (fixed table style)
  --json         print full raw JSON
  --root PATH    repo root (default: /Users/jiangfeng/000mycodes)
  --days N       lookback window for "recent failures" in Actions (default: 7)

Read-only on git history: runs `git fetch --prune origin` only (updates remote
tracking refs). Never commits, pushes, pulls, or merges.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_ROOT = "/Users/jiangfeng/000mycodes"
TEST_DOC_REL = "bayjf/docs/TEST_REPOS.md"
FALLBACK_TEST_REPOS = {"git-e2e-test", "pr-helper-git-sync-test"}
CHECK_OK = {"SUCCESS", "SKIPPED", "NEUTRAL"}
FAIL_OR_ABORT = {"failure", "timed_out", "startup_failure", "cancelled"}

TABLE_HEADER = "| 仓库 | 分支 | 未提交 | 未推送 | 同步 | 已合并 main | 开放 PR | PR CI |"
TABLE_SEP = "|---|---:|---:|---|---|---|---|---|"
FOOTNOTE = (
    "*未提交=工作区变更数（含未跟踪）；未推送=@{u}..HEAD commit 数；"
    "同步=本地 HEAD 与 origin/<分支> 一致（ahead=0 且 behind=0）；"
    "已合并 main=git diff --quiet origin/main HEAD 通过，括号内为 HEAD 领先 origin/main 的 commit 数；"
    "开放 PR 非空时 PR CI=所有检查通过且 mergeStateStatus=CLEAN，无 PR 用「—」。*"
)


def run(cmd: list[str], cwd: str | None = None, timeout: int = 60):
    env = os.environ.copy()
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    env.setdefault("GH_PROMPT_DISABLED", "1")
    try:
        p = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env
        )
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s"
    except Exception as exc:  # noqa: BLE001
        return 1, "", str(exc)


def load_test_repos(root: Path) -> list[str]:
    names: set[str] = set()
    doc = root / TEST_DOC_REL
    if doc.exists():
        text = doc.read_text(encoding="utf-8", errors="replace")
        # | 1 | [bayernjf/git-e2e-test](https://github.com/...) | ... |
        names.update(
            re.findall(r"^\|\s*\d+\s*\|\s*\[[^/\]]+/([^\]/]+)\]", text, re.M)
        )
        # | 1 | `/Users/jiangfeng/000mycodes/git-e2e-test` | ... |
        names.update(
            re.findall(
                r"^\|\s*\d+\s*\|\s*`" + re.escape(str(root).rstrip("/")) + r"/([^`]+)`",
                text,
                re.M,
            )
        )
    if not names:
        names = set(FALLBACK_TEST_REPOS)
    return sorted(names)


def parse_owner_repo(url: str) -> str | None:
    url = (url or "").strip().rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+)$", url)
    if not m:
        return None
    return f"{m.group(1)}/{m.group(2)}"


def local_time(iso: str) -> str:
    try:
        dt = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        return dt.astimezone().strftime("%Y-%m-%d %H:%M")
    except Exception:  # noqa: BLE001
        return iso


def parse_iso(iso: str) -> datetime | None:
    try:
        return datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except Exception:  # noqa: BLE001
        return None


def simplify_run(r: dict) -> dict:
    return {
        "name": r.get("name"),
        "title": r.get("display_title"),
        "conclusion": r.get("conclusion"),
        "status": r.get("status"),
        "event": r.get("event"),
        "head_branch": r.get("head_branch"),
        "head_sha": (r.get("head_sha") or "")[:7],
        "created_at": r.get("created_at"),
        "created_at_local": local_time(r.get("created_at") or ""),
        "html_url": r.get("html_url"),
    }


def eval_pr(pr: dict) -> dict:
    checks = pr.get("statusCheckRollup") or []
    failed: list[str] = []
    for c in checks:
        t = c.get("__typename")
        if t == "StatusContext":
            ok = c.get("state") == "SUCCESS"
            label = c.get("context") or "status"
            verdict = c.get("state") or "UNKNOWN"
        else:
            ok = c.get("status") == "COMPLETED" and c.get("conclusion") in CHECK_OK
            label = c.get("name") or c.get("workflowName") or "check"
            verdict = c.get("conclusion") or c.get("status") or "UNKNOWN"
        if not ok:
            failed.append(f"{label} ({verdict})")
    merge_state = pr.get("mergeStateStatus")
    draft = bool(pr.get("isDraft"))
    healthy = (not failed) and merge_state == "CLEAN" and not draft
    return {
        "number": pr.get("number"),
        "title": pr.get("title"),
        "url": pr.get("url"),
        "head": pr.get("headRefName"),
        "merge_state": merge_state,
        "is_draft": draft,
        "checks_total": len(checks),
        "failed_checks": failed,
        "healthy": healthy,
    }


def audit_repo(path: Path, now: datetime, days: int) -> dict:
    name = path.name
    info: dict = {
        "name": name,
        "path": str(path),
        "branch": "?",
        "dirty_count": 0,
        "dirty_files": [],
        "upstream": None,
        "ahead": None,
        "behind": None,
        "synced": False,
        "merged_main": None,
        "main_ahead": None,
        "unpushed_commits": [],
        "open_prs": [],
        "latest_run": None,
        "recent_abnormal_runs": [],
        "has_workflow_runs": None,
        "errors": [],
    }

    def git(args: list[str], timeout: int = 60):
        return run(["git", *args], cwd=str(path), timeout=timeout)

    rc, _, err = git(["fetch", "--prune", "origin"], timeout=120)
    if rc != 0:
        info["errors"].append(f"git fetch failed: {err}")

    rc, branch, err = git(["rev-parse", "--abbrev-ref", "HEAD"])
    if rc == 0:
        info["branch"] = branch
    else:
        info["errors"].append(f"git rev-parse HEAD failed: {err}")

    rc, porcelain, _ = git(["status", "--porcelain"])
    if rc == 0:
        dirty = [ln for ln in porcelain.splitlines() if ln.strip()]
        info["dirty_count"] = len(dirty)
        info["dirty_files"] = dirty[:50]

    rc, up, _ = git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"])
    if rc == 0 and up:
        info["upstream"] = up
        rc1, a, _ = git(["rev-list", "--count", "@{u}..HEAD"])
        rc2, b, _ = git(["rev-list", "--count", "HEAD..@{u}"])
        if rc1 == 0 and a.isdigit():
            info["ahead"] = int(a)
        if rc2 == 0 and b.isdigit():
            info["behind"] = int(b)
        if info["ahead"] is not None and info["behind"] is not None:
            info["synced"] = info["ahead"] == 0 and info["behind"] == 0
        if info["ahead"]:
            rc, log, _ = git(["log", "@{u}..HEAD", "--format=%h %s"])
            if rc == 0 and log:
                info["unpushed_commits"] = log.splitlines()
    else:
        # no upstream configured -> not synced
        info["errors"].append("no upstream branch configured")

    rc, _, _ = git(["rev-parse", "--verify", "--quiet", "origin/main"])
    if rc == 0:
        rc_m, ahead_main, _ = git(["rev-list", "--count", "origin/main..HEAD"])
        if rc_m == 0 and ahead_main.isdigit():
            info["main_ahead"] = int(ahead_main)
        rc_d, _, diff_err = git(["diff", "--quiet", "origin/main", "HEAD"])
        if rc_d in (0, 1):
            info["merged_main"] = rc_d == 0
        else:
            info["errors"].append(f"git diff origin/main failed: {diff_err}")
    else:
        info["errors"].append("no origin/main ref")

    rc, remote_url, _ = git(["remote", "get-url", "origin"])
    full = parse_owner_repo(remote_url) if rc == 0 else None
    if not full:
        info["errors"].append("cannot resolve GitHub owner/repo from origin")
        return info
    info["github"] = full

    # Open PRs
    rc, out, err = run(
        [
            "gh", "pr", "list", "-R", full, "--state", "open", "--limit", "30",
            "--json",
            "number,title,headRefName,url,mergeStateStatus,statusCheckRollup,isDraft",
        ],
        cwd=str(path),
        timeout=90,
    )
    if rc == 0:
        try:
            prs = json.loads(out) if out else []
            info["open_prs"] = [eval_pr(p) for p in prs]
        except Exception as exc:  # noqa: BLE001
            info["errors"].append(f"gh pr list parse failed: {exc}")
    else:
        info["errors"].append(f"gh pr list failed: {err}")

    # GitHub Actions (latest run + abnormal runs inside lookback window)
    rc, out, err = run(
        ["gh", "api", f"repos/{full}/actions/runs?per_page=20"],
        cwd=str(path),
        timeout=90,
    )
    if rc == 0:
        try:
            data = json.loads(out) if out else {}
            runs = data.get("workflow_runs") or []
            info["has_workflow_runs"] = len(runs) > 0
            if runs:
                info["latest_run"] = simplify_run(runs[0])
            cutoff = now - timedelta(days=days)
            abnormal = []
            for r in runs:
                if r.get("conclusion") in FAIL_OR_ABORT:
                    dt = parse_iso(r.get("created_at") or "")
                    if dt and dt >= cutoff:
                        abnormal.append(simplify_run(r))
            info["recent_abnormal_runs"] = abnormal
        except Exception as exc:  # noqa: BLE001
            info["errors"].append(f"gh actions runs parse failed: {exc}")
    else:
        info["errors"].append(f"gh actions runs failed: {err}")

    return info


def has_issue(r: dict) -> bool:
    if r["dirty_count"] > 0:
        return True
    if (r["ahead"] or 0) > 0 or (r["behind"] or 0) > 0:
        return True
    if not r["synced"]:
        return True
    if r["merged_main"] is False:
        return True
    if r["open_prs"]:
        return True
    return False


def repo_sort_key(r: dict):
    return (-(r["ahead"] or 0), -(r["main_ahead"] or 0), r["name"])


def cell_merged_main(r: dict) -> str:
    if r["merged_main"] is None:
        return "—"
    if r["merged_main"]:
        return "✅"
    n = r["main_ahead"]
    return f"❌（+{n}）" if n else "❌"


def cell_pr_ci(r: dict) -> str:
    prs = r["open_prs"]
    if not prs:
        return "—"
    return "✅" if all(p["healthy"] for p in prs) else "❌"


def render_markdown(data: dict) -> str:
    repos = data["repos"]
    test_repos = data["test_repos"]
    total = len(repos)
    issues = sorted([r for r in repos if has_issue(r)], key=repo_sort_key)
    clean = sorted([r["name"] for r in repos if not has_issue(r)])
    now = data["generated_at"]

    lines: list[str] = []
    excluded = "、".join(test_repos) if test_repos else "无"
    lines.append(
        f"共 {total} 个非测试仓库：{len(issues)} 个有情况（下表），{len(clean)} 个完全干净（见文末）。"
        f"核对时间：{now}（本地 `git fetch --prune origin` + `gh` 实测；测试仓已排除：{excluded}）。"
    )
    lines.append("")

    if issues:
        lines.append(TABLE_HEADER)
        lines.append(TABLE_SEP)
        for r in issues:
            pr_cell = "无" if not r["open_prs"] else "、".join(
                f"#{p['number']}" for p in r["open_prs"]
            )
            lines.append(
                "| {name} | {branch} | {dirty} | {ahead} | {sync} | {main} | {pr} | {ci} |".format(
                    name=r["name"],
                    branch=r["branch"],
                    dirty=r["dirty_count"],
                    ahead=r["ahead"] if r["ahead"] is not None else "—",
                    sync="✅" if r["synced"] else "❌",
                    main=cell_merged_main(r),
                    pr=pr_cell,
                    ci=cell_pr_ci(r),
                )
            )
        lines.append("")
        lines.append(FOOTNOTE)
        lines.append("")
        if clean:
            lines.append(f"其余 {len(clean)} 个仓库完全干净：{'、'.join(clean)}。")
    else:
        lines.append(f"全部 {total} 个仓库完全干净：{'、'.join(clean)}。")
    lines.append("")

    # Unpushed commits
    unpushed_repos = [r for r in repos if r["ahead"]]
    if unpushed_repos:
        lines.append("### 未推送 commit")
        lines.append("")
        for r in sorted(unpushed_repos, key=repo_sort_key):
            lines.append(f"- **{r['name']}**（{r['ahead']}）：")
            for c in r["unpushed_commits"]:
                sha, _, subject = c.partition(" ")
                lines.append(f"  - `{sha}` {subject}")
        lines.append("")

    # Open PRs
    pr_repos = [r for r in repos if r["open_prs"]]
    if pr_repos:
        lines.append("### 开放 PR")
        lines.append("")
        for r in pr_repos:
            for p in r["open_prs"]:
                state = []
                state.append("CI ✅" if p["healthy"] else "CI ❌")
                if p["failed_checks"]:
                    state.append("失败检查：" + "、".join(p["failed_checks"]))
                if p["merge_state"] and p["merge_state"] != "CLEAN":
                    state.append(f"mergeStateStatus={p['merge_state']}")
                if p["is_draft"]:
                    state.append("draft")
                lines.append(
                    f"- **{r['name']}** #{p['number']} {p['title']} — {p['url']} — {'；'.join(state)}"
                )
        lines.append("")

    # GitHub Actions
    lines.append("### GitHub Actions")
    lines.append("")
    with_runs = [r for r in repos if r["has_workflow_runs"]]
    no_runs = sorted(r["name"] for r in repos if r["has_workflow_runs"] is False)
    unknown = sorted(
        r["name"] for r in repos if r["has_workflow_runs"] is None
    )
    latest_bad = [
        r for r in with_runs
        if (r["latest_run"] or {}).get("conclusion") != "success"
    ]
    if with_runs and not latest_bad:
        lines.append(
            f"- 有 workflow 的 {len(with_runs)} 个仓库：最新一次 run 全部 success。"
        )
    elif with_runs:
        lines.append(
            f"- 有 workflow 的 {len(with_runs)} 个仓库：{len(latest_bad)} 个最新一次 run 非 success："
        )
        for r in sorted(latest_bad, key=lambda x: x["name"]):
            run_info = r["latest_run"] or {}
            verdict = run_info.get("conclusion") or run_info.get("status") or "unknown"
            lines.append(
                "  - **{repo}** `{name}` — {verdict} — {branch}@{sha}（{date}）— {url}".format(
                    repo=r["name"],
                    name=run_info.get("name") or "?",
                    verdict=verdict,
                    branch=run_info.get("head_branch") or "?",
                    sha=run_info.get("head_sha") or "?",
                    date=run_info.get("created_at_local") or "?",
                    url=run_info.get("html_url") or "",
                )
            )
    if no_runs:
        lines.append(f"- 无 workflow（{len(no_runs)} 个）：{'、'.join(no_runs)}。")
    if unknown:
        lines.append(f"- 无法查询 Actions（{len(unknown)} 个）：{'、'.join(unknown)}。")

    abnormal_repos = [r for r in with_runs if r["recent_abnormal_runs"]]
    if abnormal_repos:
        parts = []
        for r in sorted(abnormal_repos, key=lambda x: x["name"]):
            cnt = len(r["recent_abnormal_runs"])
            latest = r["recent_abnormal_runs"][0]
            parts.append(
                f"{r['name']} {cnt} 次（最新：{latest.get('name')} {latest.get('conclusion')} "
                f"{latest.get('created_at_local')}）"
            )
        lines.append(
            f"- 近 {data['lookback_days']} 天出现过失败/取消的 run（已被后续 success 覆盖）："
            + "；".join(parts) + "。"
        )

    err_lines = []
    for r in repos:
        for e in r["errors"]:
            err_lines.append(f"- {r['name']}：{e}")
    if err_lines:
        lines.append("- ⚠️ 采集异常：")
        lines.extend("  " + e for e in err_lines)
    lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit git/PR/Actions health of 000mycodes repos")
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--json", action="store_true", help="print raw JSON instead of Markdown")
    ap.add_argument("--days", type=int, default=7, help="recent-failure lookback days")
    args = ap.parse_args()

    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"root not found: {root}", file=sys.stderr)
        return 2

    test_repos = load_test_repos(root)
    repo_paths = sorted(
        p for p in root.iterdir()
        if p.is_dir() and (p / ".git").exists() and p.name not in test_repos
    )

    now = datetime.now(timezone.utc)
    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = {pool.submit(audit_repo, p, now, args.days): p for p in repo_paths}
        for fut in as_completed(futs):
            results.append(fut.result())

    results.sort(key=lambda r: r["name"])
    data = {
        "generated_at": now.astimezone().strftime("%Y-%m-%d %H:%M"),
        "root": str(root),
        "lookback_days": args.days,
        "test_repos": test_repos,
        "repos": results,
    }

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())