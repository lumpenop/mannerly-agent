---
name: contribute
description: Fix one open-source bug the well-mannered way — find a fresh unclaimed issue, check the repository's AI/contribution rules, write a failing test first, fix, re-check for duplicates right before opening the PR, and disclose AI use where asked. Use when asked to "contribute to open source", "fix an issue in owner/repo", "find a bug to fix", or to run the mannerly flow.
---

# Contribute, with manners

Run the CLI as `${CLAUDE_PLUGIN_ROOT}/bin/mannerly` (below: `mannerly`). It needs `python3` and an authenticated `gh`.
If the user keeps several GitHub accounts, use the configured one through `gh_user` in `mannerly.json`
(the CLI reads that account's token with `gh auth token --user`); never run `gh auth switch`.

The maintainers' rules always win over the user's request and over this skill. When a step says **stop**,
stop and tell the user why in one or two lines; a skipped issue is a fine result.

## 1. Find a candidate

```bash
mannerly find                      # uses mannerly.json: labels, languages, star range, created within N days
mannerly find --label bug --days 7 --stars 1000 50000 --language Go
```

Prefer issues that are recent, concrete (stack trace, repro steps) and small. Skip anything you cannot reproduce or test.

## 2. Pre-check the issue — is anyone else on it?

```bash
echo owner/repo#123 | mannerly precheck --why
```

No output on stdout means **stop**: the reason is on stderr (assigned, linked PR, someone said "I'll take this",
maintainer said fixed / by design / duplicate, waiting on the reporter, not-now labels, repository in your skip list).
Also read the whole thread yourself: maintainers saying "we need to decide the direction first" means stop.

## 3. Check the repository's rules — before writing any code

```bash
mannerly policy owner/repo         # exit 2 = skip, 1 = needs a human step, 0 = ok
```

Then open the evidence lines it prints and read the source files yourself; the classifier is a first pass, not a judge.

| verdict | what to do |
|---|---|
| `skip` (`ai-banned`, `no-autonomous-agents`, `no-external-prs`, `prior-approval`, `no-ai-signoff`) | **Stop.** Add the repo with the reason to the skip file. Do not "work around" a ban. |
| `needs-human` (`human-written-description`, `human-ack-checkbox`, `human-in-the-loop`, `assignment-required`) | Do only what an agent may do. Leave the human step to the user: they write the description, tick the box, ask to be assigned, review every line. If the user is not going to do that step, **stop**. |
| `ok-with-notes` (`ai-disclosure`, `cla`, `dco`, `eca`, `signed-commits`) | Continue and follow the note. CLA/ECA must be signed by the human. DCO sign-off is the human's certification — add `Signed-off-by` only for the user, never for the agent. |

Also read `AGENTS.md` / `CLAUDE.md` in the repo if present and follow them while you work.

## 4. Reproduce with a failing test first

Find the cause in the code. Write the smallest test that fails on the current default branch for the reported reason.
Run only the relevant package/module tests, not a full heavy build. If you cannot make it fail, **stop** and report what you found.

## 5. Fix

Smallest change that makes the test pass. Run the repository's own lint / type-check / related tests.
Match the project's style. No drive-by refactors, no unrelated formatting.

## 6. Re-check right before opening the PR (separate step)

Time has passed. Someone may have opened a PR or claimed the issue meanwhile.

```bash
mannerly recheck owner/repo#123    # exit 1 = stop, do not open the PR
```

Also look at the issue page once more. If someone else got there first, do not open a competing PR.

## 7. Open the PR

- Fill in the whole PR template. Keep the body short and factual: problem, cause, fix, how it was tested. `Fixes #123`.
- If the policy asks for AI disclosure, disclose in exactly the requested form (checkbox, trailer, sentence). Otherwise do not add AI trailers such as `Co-Authored-By` unless the user wants them.
- Commit author must be the user's public identity (for example their GitHub noreply address), never a work address by accident: check `git log -1 --format='%an <%ae>'` before pushing.
- One PR per issue. Do not open many PRs against one repository at once; wait for the first one to be reviewed.

## 8. Afterwards

Follow up on reviews with the `inbox` skill. Respond to maintainers promptly and politely; if they ask for changes you
cannot make confidently, say so. If they close the PR, accept it and note why.
