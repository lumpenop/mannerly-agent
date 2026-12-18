# mannerly-agent

**Your AI agent contributes to open source — with manners. It reads each project's rules before writing code.**

[한국어](README.ko.md)

`mannerly-agent` is a Claude Code plugin (three skills + a small CLI) for fixing real bugs in other people's projects with an
AI agent — without being the reason maintainers write anti-AI policies. Before any code is written it checks whether
someone is already on the issue and what the repository allows an agent to do. Its main piece is a **policy checker**
that reads `CONTRIBUTING`, `AGENTS.md`, `AI_POLICY` and PR templates and tells you, with the exact sentence as
evidence, whether to skip, involve a human, or continue with notes (AI disclosure, CLA, DCO, ECA, signed commits).

```
$ mannerly policy some-org/some-repo
some-org/some-repo: needs-human  (read 3 file(s))
  [needs-human] human-written-description: The PR description / messages must be written by a person, not generated.
      CONTRIBUTING.md: Bug reports, pull request descriptions, and comments must be written by a human, not by AI.
  [ok-with-notes] dco: Commits need a DCO Signed-off-by line from the human contributor.
      CONTRIBUTING.md: All commits must be signed off (git commit -s).
```

## The flow

1. **Find** fresh issues by label, language, star range and creation date — unassigned, no linked PR, skip list applied.
2. **Pre-check** each issue: linked or cross-referenced PRs, "I'll take this" comments, assignees, not-now labels,
   maintainers saying fixed / by design / duplicate, maintainers waiting on the reporter, open PRs mentioning `#n`.
3. **Policy check** the repository: AI bans, no autonomous agents, no AI-only PRs, human-written descriptions,
   human acknowledgement checkboxes, no AI `Signed-off-by`, assignment or prior approval required, no external PRs,
   CLA / DCO / ECA / signed-commit requirements, AI disclosure.
4. **Failing test first**, then the smallest fix, then the project's own lint and related tests.
5. **Re-check for duplicates right before opening the PR** — a separate step, because time has passed.
6. **Disclose AI use** in exactly the form the project asks for.
7. **Inbox**: open PRs with new human reviews or comments, bots filtered out.

## Install

As a Claude Code plugin:

```
/plugin marketplace add lumpenop/mannerly-agent
/plugin install mannerly-agent@mannerly-agent
```

Then ask Claude to "contribute to an open-source bug the mannerly way", or call the skills directly:
`contribute`, `policy-check`, `inbox`.

As a CLI only (needs `python3` ≥ 3.10 and an authenticated [`gh`](https://cli.github.com/); no other dependencies):

```bash
npx github:lumpenop/mannerly-agent policy owner/repo
# or
git clone https://github.com/lumpenop/mannerly-agent && ./mannerly-agent/bin/mannerly --help
```

## Quick start

```bash
cp examples/mannerly.json mannerly.json          # set gh_user / accounts, labels, star range
cp examples/skip_repos.txt skip_repos.txt        # your own skip list grows here

mannerly find --label bug --days 7               # candidates
echo owner/repo#123 | mannerly precheck --why    # anyone already on it?
mannerly policy owner/repo                       # exit 2 = skip, 1 = needs a human, 0 = ok
# ... failing test, fix, project tests ...
mannerly recheck owner/repo#123                  # exit 1 = someone got there first, don't open the PR
mannerly inbox --since 2026-01-01T00:00:00Z      # reviews waiting for you
```

With several GitHub accounts, set `gh_user`: the CLI uses that account's token (`gh auth token --user`) and never
switches your active account.

## Principles of a well-mannered agent

- **No spam.** One issue, one PR, one clear reason. Don't flood a repository with PRs; wait for the first to be reviewed.
  Zero PRs on a given day is a fine outcome.
- **Maintainers' rules come first** — before the user's request and before this harness. A ban is not something to
  work around. If the classifier and the document disagree, the document wins.
- **A human is responsible.** The person behind the account signs agreements, certifies the DCO, answers for every line,
  and writes what the project wants written by a person. The agent never signs off on their behalf.
- **Don't race anyone.** Claimed, assigned or already-fixed issues are left alone, and the duplicate check is repeated
  right before the PR.
- **Prove it.** A test that fails before the fix and passes after, run with the project's own tooling.
- **Be honest.** Disclose AI use where asked; describe what was and wasn't verified.

The rules the checker knows, and the real situations behind them (without naming projects), are in
[docs/RULES.md](docs/RULES.md).

## Track record (public data only)

Built while contributing bug fixes from the GitHub account [@lumpenop](https://github.com/lumpenop). Counts from
GitHub search on 2026-12-18, PRs to repositories the account does not own, created since 2026-12-01:

| | count |
|---|---|
| PRs opened | 98 |
| merged | 14 |
| still open | 79 |
| closed without merge | 5 |

Reproduce it yourself:

```bash
gh search prs --author lumpenop --created ">=2026-12-01" --limit 200 --json state,repository \
  --jq '[.[]|select(.repository.nameWithOwner|startswith("lumpenop/")|not)]|group_by(.state)|map({(.[0].state):length})|add'
# {"closed":5,"merged":14,"open":79}
```

Several of the closed ones are why the `no-ai-signoff` and `prior-approval` rules exist. The skip list that grew out of
this work became the rule catalogue.

## Development

```bash
python3 -m unittest discover -s tests -t .
```

Policy rules live in `mannerly/policy.py` (pure functions, no network) and the issue pre-check in
`mannerly/precheck.py`. Contributions welcome — including from people using AI tools, as long as a human reviews and
understands the change.

## License

MIT
