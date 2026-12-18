"""Is anyone else already on this issue? Is it still worth fixing?

Checks, in order: closed, assignee, linked/closing PRs, cross-referenced open
PRs, labels that mean "not now", required contribution label, someone saying
they will work on it, maintainers saying it is fixed / by design / duplicate,
maintainers waiting on the reporter, and open PRs in the repo that mention the
issue number without linking it.
"""
from __future__ import annotations

import re

from . import gh

BAD_LABEL = re.compile(
    r"pending.?close|duplicate|wont.?fix|invalid|not.?planned|needs?.?(more.?)?info|"
    r"stale|blocked|on.?hold|^internal$|needs.?(design|decision|discussion|triage)|"
    r"waiting.?for|question", re.I)

INTENT = re.compile(
    r"(i'?ll|i will|let me) (take|have) a (look|stab|crack)|"
    r"i'?m (on|working on) (it|this)|working on (a |the )?(fix|pr|this)|"
    r"assign (it|this) to me|can i (work|take)|"
    r"(i'?ll|i will|i can|i'?d like to|happy to|let me) (take|pick) (this|it) (on|up)|"
    r"(happy|glad|willing|plan|going|like|want|able) to (open|submit|send|raise|create|make|put up|file|work on)[^.\n]{0,20}(pr|pull request|fix|patch|this)|"
    r"i'?ll (open|submit|send|raise|create|make|take|work on|put up)|"
    r"(i|we) (would|'d) like to (investigate|look|work|take|fix|tackle|handle|pick)|"
    r"pr (is )?(incoming|coming|on the way|soon|to follow|will follow)|"
    r"before (opening|sending|submitting) (a |the )?(pr|pull request)", re.I)

FIXED = re.compile(
    r"(by design|intended behaviou?r|works as (intended|designed|expected)|not a bug|"
    r"duplicate of #\d+|possible duplicate|(already|was|been|is) (fixed|resolved|addressed)|"
    r"fixed (in|on|by) (main|master|#|the latest|v?\d)|no code change(s)? (is |are )?(needed|required)|"
    r"(can'?t|cannot|unable to) reproduce|in (the )?next release|tracked (in|by) #|"
    r"superseded by|wontfix|won'?t fix|closing (this|as))", re.I)

ASK_INFO = re.compile(
    r"(could|can|would) you (please )?(share|provide|attach|post|upload|send)|"
    r"please (share|provide|attach)|need (more|a) (info|repro|reproduction|sample)|minimal repro", re.I)

EXTERNAL_REVIEW = re.compile(r"go\.dev/cl/\d+|go-review\.googlesource\.com|review\.(opendev|gerrithub)\.|phabricator", re.I)


def judge(issue: dict, me: set[str], require_label: str | None = None) -> str | None:
    """Return a skip reason for an issue node (GraphQL shape), or None if workable."""
    if issue["state"] != "OPEN":
        return "closed"
    if issue["assignees"]["totalCount"]:
        return "has an assignee"
    if issue["closedByPullRequestsReferences"]["totalCount"]:
        return "a PR is linked to close it"
    author = (issue.get("author") or {}).get("login")
    for t in issue["timelineItems"]["nodes"]:
        if t.get("__typename") == "ConnectedEvent":
            return "a PR is connected"
        src = t.get("source") or {}
        if src.get("__typename") == "PullRequest" and (src.get("author") or {}).get("login") not in me:
            if src.get("state") != "CLOSED" or (src.get("author") or {}).get("login") == author:
                return f"referenced by PR #{src.get('number')}"
    labels = [l["name"] for l in issue["labels"]["nodes"]]
    if require_label and require_label.lower() not in {l.lower() for l in labels}:
        return f'repository only accepts outside work on "{require_label}" issues'
    bad = [l for l in labels if BAD_LABEL.search(l)]
    if bad:
        return "label " + ", ".join(bad)
    comments = [c for c in issue["comments"]["nodes"] if (c.get("author") or {}).get("login") not in me]
    for text in [issue.get("body") or ""] + [c.get("body") or "" for c in comments]:
        m = INTENT.search(text)
        if m:
            return f'someone intends to work on it ("{m.group(0)[:40]}")'
    if any(EXTERNAL_REVIEW.search(c.get("body") or "") for c in comments):
        return "a fix is under review elsewhere (Gerrit/Phabricator)"
    for c in comments:
        if (c.get("author") or {}).get("login") == author:
            continue
        m = FIXED.search(c.get("body") or "")
        if m:
            return f'maintainers say it is resolved or not a bug ("{m.group(0)[:40]}")'
    if comments:
        last = comments[-1]
        if (last.get("author") or {}).get("login") != author and ASK_INFO.search(last.get("body") or ""):
            return "waiting on the reporter for more information"
    return None


ISSUE_FIELDS = (
    "state author{login} body title url labels(first:20){nodes{name}} assignees(first:1){totalCount} "
    "closedByPullRequestsReferences(first:5,includeClosedPrs:false){totalCount} "
    "comments(last:10){totalCount nodes{author{login} body createdAt}} "
    "timelineItems(first:50,itemTypes:[CROSS_REFERENCED_EVENT,CONNECTED_EVENT]){nodes{__typename "
    "... on CrossReferencedEvent{source{__typename ... on PullRequest{number state author{login}}}}}}"
)


def fetch(items: list[str], env: dict) -> dict[str, dict | None]:
    """Fetch issues ``owner/repo#n`` in batches of 20."""
    out: dict[str, dict | None] = {}
    for i in range(0, len(items), 20):
        chunk = items[i:i + 20]
        parts = []
        for k, x in enumerate(chunk):
            repo, n = x.split("#")
            o, name = repo.split("/")
            parts.append(f'a{k}:repository(owner:"{o}",name:"{name}"){{issue(number:{int(n)}){{{ISSUE_FIELDS}}}}}')
        try:
            d = gh.graphql("{" + " ".join(parts) + "}", env)
        except gh.GhError:
            d = {}
        for k, x in enumerate(chunk):
            out[x] = ((d.get(f"a{k}") or {}).get("issue"))
    return out


def mentioned_by_open_pr(item: str, env: dict, me: set[str]) -> str | None:
    """Open PRs that mention ``#n`` in title/body without a formal link."""
    repo, n = item.split("#")
    q = "query($q:String!){search(query:$q,type:ISSUE,first:10){nodes{... on PullRequest{number author{login} body title}}}}"
    d = gh.graphql(q, env, q=f"repo:{repo} is:pr is:open {n}")
    rx = re.compile(r"#" + n + r"\b|/issues/" + n + r"\b")
    hits = [str(p["number"]) for p in (d.get("search") or {}).get("nodes") or []
            if p and (p.get("author") or {}).get("login") not in me
            and rx.search((p.get("body") or "") + " " + (p.get("title") or ""))]
    return ("open PR mentions it: #" + ", #".join(hits)) if hits else None
