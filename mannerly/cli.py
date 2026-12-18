"""mannerly — command line entry point.

    mannerly find      search fresh, unclaimed issues
    mannerly precheck  is anyone already on these issues?
    mannerly policy    what do this repository's rules allow an AI agent to do?
    mannerly recheck   last duplicate check right before opening a PR
    mannerly inbox     open PRs with new human reviews or comments
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

from . import gh, policy, precheck

ITEM = re.compile(r"^([\w.-]+/[\w.-]+)#(\d+)$")
BOT = re.compile(r"bot\b|\[bot\]|cla|coderabbit|codecov|vercel|netlify|github-actions|dependabot|sonarcloud|changeset|copilot|sourcery|gemini-code-assist|greptile|cursor|qodo|deepsource|socket-security|renovate", re.I)


# ---------------------------------------------------------------- config
def load_config(path: str | None) -> dict:
    cands = [path] if path else [
        "mannerly.json",
        os.path.join(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")), "mannerly", "config.json"),
    ]
    for c in cands:
        if c and Path(c).is_file():
            cfg = json.loads(Path(c).read_text())
            cfg["_dir"] = str(Path(c).resolve().parent)
            return cfg
    if path:
        sys.exit(f"config not found: {path}")
    return {}


def skip_repos(cfg: dict) -> dict[str, str]:
    """{owner/repo (lowercase): reason} from the configured skip file."""
    f = cfg.get("skip_repos_file")
    if not f:
        return {}
    p = Path(f) if os.path.isabs(f) else Path(cfg.get("_dir", ".")) / f
    out = {}
    if p.is_file():
        for line in p.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            repo, _, why = line.partition(" ")
            out[repo.lower()] = why.strip(" #—-") or "listed in skip file"
    return out


def me(cfg: dict) -> set[str]:
    return set(cfg.get("accounts") or ([cfg["gh_user"]] if cfg.get("gh_user") else []))


def read_items(args) -> list[str]:
    raw = args.items or [l for l in sys.stdin.read().split() if l]
    return [x for x in raw if ITEM.match(x)]


# ---------------------------------------------------------------- find
def cmd_find(args, cfg, env):
    s = cfg.get("search", {})
    labels = args.label or s.get("labels") or ["bug"]
    days = args.days or s.get("created_days", 14)
    lo, hi = args.stars or s.get("stars", [500, 100000])
    langs = args.language or s.get("languages") or [None]
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    skip = skip_repos(cfg)
    seen = set()
    q = ("query($q:String!){search(query:$q,type:ISSUE,first:100){nodes{... on Issue{number title createdAt "
         "comments{totalCount} repository{nameWithOwner stargazerCount isArchived}}}}}")
    for label in labels:
        for lang in langs:
            query = f'is:issue is:open no:assignee label:"{label}" created:>={since} archived:false -linked:pr'
            if lang:
                query += f" language:{lang}"
            nodes = (gh.graphql(q, env, q=query).get("search") or {}).get("nodes") or []
            for n in nodes:
                if not n:
                    continue
                r = n["repository"]
                key = f'{r["nameWithOwner"]}#{n["number"]}'
                if key in seen or r["isArchived"] or not lo <= r["stargazerCount"] <= hi:
                    continue
                if r["nameWithOwner"].lower() in skip:
                    continue
                seen.add(key)
                print(f'{key}\t{r["stargazerCount"]}★\t{n["comments"]["totalCount"]}c\t{n["title"][:80]}')


# ---------------------------------------------------------------- precheck / recheck
def _check(items, cfg, env, why: bool, recheck: bool = False):
    who = me(cfg)
    skip = skip_repos(cfg)
    req = {k.lower(): v for k, v in (cfg.get("require_label") or {}).items()}
    issues = precheck.fetch(items, env)
    ok = 0
    for x in items:
        repo = x.split("#")[0].lower()
        reason = None
        if repo in skip:
            reason = f"repository skipped: {skip[repo]}"
        elif issues.get(x) is None:
            reason = "could not load issue"
        else:
            reason = precheck.judge(issues[x], who, req.get(repo))
            if not reason:
                reason = precheck.mentioned_by_open_pr(x, env, who)
        if reason:
            if why or recheck:
                print(f"SKIP {x} — {reason}", file=sys.stderr)
            continue
        ok += 1
        iss = issues[x]
        last = " | ".join(f'{(c.get("author") or {}).get("login")}: {(c.get("body") or "")[:70]!r}'
                          for c in iss["comments"]["nodes"][-2:])
        print(f'{x}\tc{iss["comments"]["totalCount"]}\t{last}' if not recheck else f"CLEAR {x}")
    return ok


def cmd_precheck(args, cfg, env):
    _check(read_items(args), cfg, env, args.why)


def cmd_recheck(args, cfg, env):
    items = read_items(args)
    ok = _check(items, cfg, env, True, recheck=True)
    sys.exit(0 if ok == len(items) else 1)


# ---------------------------------------------------------------- policy
def gather_docs(repo: str | None, path: str | None, env) -> dict[str, str]:
    docs = {}
    for f in policy.POLICY_FILES:
        if path:
            p = Path(path) / f
            text = p.read_text(errors="replace") if p.is_file() else None
        else:
            text = gh.file_text(repo, f, env)
        if text:
            docs[f] = text
    if not path:
        try:
            names = gh._run(["api", f"repos/{repo}/contents/.github/PULL_REQUEST_TEMPLATE",
                             "--jq", ".[].path"], env, retries=1).split()
        except gh.GhError:
            names = []
        for n in names:
            if n.lower().endswith(".md") and n not in docs:
                text = gh.file_text(repo, n, env)
                if text:
                    docs[n] = text
    if path:
        tdir = Path(path) / ".github" / "PULL_REQUEST_TEMPLATE"
        if tdir.is_dir():
            for p in sorted(tdir.glob("*.md")):
                docs.setdefault(str(p.relative_to(path)), p.read_text(errors="replace"))
    return docs


def cmd_policy(args, cfg, env):
    targets = args.repos or ([None] if args.path else [])
    if not targets:
        sys.exit("give owner/repo or --path DIR")
    worst = 0
    for repo in targets:
        docs = gather_docs(repo, args.path, env)
        rep = policy.classify(docs)
        name = repo or args.path
        if args.json:
            print(json.dumps({"repo": name, "files": sorted(docs), **rep.as_dict()}))
        else:
            print(f"{name}: {rep.verdict}  (read {len(docs)} file(s))")
            for f in rep.findings:
                print(f"  [{f.verdict}] {f.rule}: {f.summary}\n      {f.source}: {f.evidence}")
        worst = max(worst, {policy.SKIP: 2, policy.HUMAN: 1}.get(rep.verdict, 0))
    sys.exit(worst)


# ---------------------------------------------------------------- inbox
def cmd_inbox(args, cfg, env):
    since = args.since or (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    users = args.user or sorted(me(cfg))
    if not users:
        sys.exit("set accounts in the config or pass --user")
    q = ("query($q:String!,$c:String){search(query:$q,type:ISSUE,first:50,after:$c){pageInfo{hasNextPage endCursor} "
         "nodes{... on PullRequest{repository{nameWithOwner} number url reviewDecision updatedAt "
         "comments(last:5){nodes{author{__typename login} createdAt body}} "
         "reviews(last:5){nodes{author{__typename login} state submittedAt body}}}}}}")
    for u in users:
        uenv = gh.env_for(u) if len(users) > 1 else env
        cursor = None
        while True:
            kw = {"q": f"is:pr is:open author:{u} -user:{u}"}
            if cursor:
                kw["c"] = cursor
            s = gh.graphql(q, uenv, **kw).get("search") or {}
            for p in s.get("nodes") or []:
                if not p or p["updatedAt"] <= since:
                    continue
                notes = [n for n in p["comments"]["nodes"] + p["reviews"]["nodes"]
                         if (n.get("author") or {}).get("login") not in (u, None)
                         and (n.get("author") or {}).get("__typename") != "Bot"
                         and not BOT.search((n.get("author") or {}).get("login", ""))
                         and (n.get("createdAt") or n.get("submittedAt") or "") > since]
                if not notes and p["reviewDecision"] != "CHANGES_REQUESTED":
                    continue
                print(f'{p["url"]}  {p["reviewDecision"] or "-"}')
                for n in notes:
                    body = re.sub(r"\s+", " ", n.get("body") or n.get("state") or "")[:200]
                    print(f'    {n["author"]["login"]}: {body}')
            pi = s.get("pageInfo") or {}
            if not pi.get("hasNextPage"):
                break
            cursor = pi["endCursor"]


# ---------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(prog="mannerly", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", help="path to mannerly.json")
    sub = ap.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("find", help="search fresh, unassigned issues without linked PRs")
    f.add_argument("--label", action="append")
    f.add_argument("--language", action="append")
    f.add_argument("--days", type=int, help="created within N days")
    f.add_argument("--stars", type=int, nargs=2, metavar=("MIN", "MAX"))
    f.set_defaults(fn=cmd_find)

    p = sub.add_parser("precheck", help="filter owner/repo#n items nobody else is working on")
    p.add_argument("items", nargs="*")
    p.add_argument("--why", action="store_true", help="print skip reasons to stderr")
    p.set_defaults(fn=cmd_precheck)

    r = sub.add_parser("recheck", help="final duplicate check right before opening a PR (exit 1 = stop)")
    r.add_argument("items", nargs="*")
    r.set_defaults(fn=cmd_recheck)

    pol = sub.add_parser("policy", help="classify a repository's AI/contribution rules (exit 2 = skip, 1 = needs a human)")
    pol.add_argument("repos", nargs="*", metavar="owner/repo")
    pol.add_argument("--path", help="read files from a local checkout instead of the API")
    pol.add_argument("--json", action="store_true")
    pol.set_defaults(fn=cmd_policy)

    i = sub.add_parser("inbox", help="open PRs with new human comments/reviews")
    i.add_argument("--since", help="ISO time, default 2 days ago")
    i.add_argument("--user", action="append")
    i.set_defaults(fn=cmd_inbox)

    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    env = gh.env_for(cfg.get("gh_user"))
    try:
        args.fn(args, cfg, env)
    except gh.GhError as e:
        sys.exit(f"gh: {e}")


if __name__ == "__main__":
    main()
