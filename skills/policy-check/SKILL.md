---
name: policy-check
description: Read an open-source repository's CONTRIBUTING, AGENTS.md, AI_POLICY and PR templates and classify what an AI agent may do there (skip / needs a human / ok with notes such as AI disclosure, CLA, DCO, ECA). Use before contributing to any repository, or when asked "can I use AI to contribute to X", "what are X's contribution rules", or "check the AI policy of owner/repo".
---

# Policy check

```bash
${CLAUDE_PLUGIN_ROOT}/bin/mannerly policy owner/repo [owner/repo ...]
${CLAUDE_PLUGIN_ROOT}/bin/mannerly policy --path ./local-checkout
${CLAUDE_PLUGIN_ROOT}/bin/mannerly policy --json owner/repo
```

Exit code: `2` skip, `1` needs a human step, `0` ok / ok with notes.

Every finding comes with the file and the sentence that triggered it. Read those sentences (and the surrounding section)
before acting; pattern matching can miss a rule written in an unusual way or link to a policy page elsewhere.
If a file links to an external AI policy page, open it too.

Report to the user in a few lines: verdict, each rule with its evidence, and what that means for this contribution.
The rule catalogue with explanations is in `${CLAUDE_PLUGIN_ROOT}/docs/RULES.md`.

When the verdict is `skip`, suggest adding the repository to the user's skip file with the reason.
