---
name: inbox
description: List the user's open pull requests in other people's repositories that have new human comments, reviews or requested changes, so nothing a maintainer asked goes unanswered. Use when asked "any reviews on my PRs?", "check my PR inbox", or as the last step of the mannerly flow.
---

# Review inbox

```bash
${CLAUDE_PLUGIN_ROOT}/bin/mannerly inbox                       # last 2 days, accounts from mannerly.json
${CLAUDE_PLUGIN_ROOT}/bin/mannerly inbox --since 2026-01-01T00:00:00Z --user some-login
```

Bots (CI, CLA, coverage, preview deploys, review bots) are filtered out. For each PR listed:

1. Read the full comment or review on GitHub, not just the excerpt.
2. Requested changes: make them in the PR branch, run the related tests, push, reply briefly with what changed.
3. Questions: answer factually. If the project requires replies to be written by a person, draft the reply for the user instead of posting it.
4. If a maintainer prefers a different approach or closes the PR, thank them and move on. Never argue or re-open.
