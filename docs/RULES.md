# Rule catalogue

Each rule below was met in practice while contributing bug fixes to open-source projects with an AI coding agent.
Projects are not named: the point is the kind of rule, not who wrote it. Every one of them is a reasonable choice
for a maintainer to make, and the harness's job is to notice it *before* anyone's time is spent.

Verdicts: **skip** — don't contribute here with an agent · **needs-human** — a person must do a specific step ·
**ok-with-notes** — continue and follow the note.

| Rule | Verdict | Seen in practice as |
|---|---|---|
| `ai-banned` | skip | "AI-generated contributions are not accepted", a *Generative AI policy* that rejects AI PRs, "no LLM-written code beyond trivial changes". |
| `no-autonomous-agents` | skip | "AI agents must not open PRs or post comments on their own", "AI-only PRs will be closed", "we do not accept PRs fully generated with an LLM unless a maintainer asked". |
| `no-external-prs` | skip | Issues-only for outsiders, "PRs from collaborators only", "we don't monitor PRs here", "community PRs are closed automatically", a "why aren't we accepting PRs?" section, a cleanup period with no new PRs, or GitHub itself refusing to create the PR for non-collaborators. |
| `prior-approval` | skip | A *vouch* system where PRs from un-vouched contributors are closed automatically; PRs only from invited people or people with a previously merged PR. |
| `no-ai-signoff` | skip | DCO projects stating that only a human may add `Signed-off-by` and that an AI agent must never certify the DCO. (Two PRs had to be closed after this rule was missed; it is now checked before any commit.) |
| `human-written-description` | needs-human | "The PR description / TL;DR / motivation must be written by you, in your own words", "commit messages and review replies must not be AI-generated", detection tools that flag generated descriptions. |
| `human-ack-checkbox` | needs-human | A PR template checkbox such as "I understand all of my submitted changes" or "I have read, understood and tested every line of this diff myself", sometimes with exact wording enforced by CI. |
| `human-in-the-loop` | needs-human | "A human must fully understand and be able to explain every change", AGENTS.md telling the agent to stop and show the user the policy first. |
| `agent-no-commit` | needs-human | `CLAUDE.md` / `AGENTS.md` telling the agent never to run `git commit` or `git push`: the person makes the commits. |
| `prompt-disclosure` | needs-human | A PR template asking for the original prompts verbatim or a public link to the AI conversation. Sharing them is the person's call. |
| `assignment-required` | needs-human | "You must be assigned before opening a PR", "PRs without an approved issue are closed", "only the issue author or assignee may open a PR", "open an issue and discuss first", "pick an `accepted` issue and comment `/assign`". |
| `ai-disclosure` | ok-with-notes | A disclosure checkbox, an `Assisted-by:` trailer, a label, or "state which tool you used and how much". |
| `cla` / `eca` | ok-with-notes | The *human* contributor signs the agreement once. |
| `dco` | ok-with-notes | `Signed-off-by` from the human contributor. Combine with `no-ai-signoff`. |
| `signed-commits` | ok-with-notes | GPG/SSH-signed commits required by branch protection. |

## Not in the classifier (judgment calls)

Some reasons to skip a repository are about behaviour, not written rules. `mannerly` leaves these to the skip file:

- Hundreds of open PRs and almost no outside PR merged recently — another PR adds load, not value.
- Recent merges are all from the company's own staff.
- The maintainer asked you to wait until your first PR is merged before sending more.
- Many tiny issues filed by the owner as personal to-dos.
- The project says it will not monitor or review PRs for a while.

## Adding a rule

Add a `Rule` in `mannerly/policy.py` with patterns that match the *prohibiting* sentence (and `unless` patterns for
look-alikes such as "AI-assisted PRs are welcome"), then add positive and negative examples to `tests/test_policy.py`.
