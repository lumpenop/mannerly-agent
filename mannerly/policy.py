"""Classify a repository's contribution rules from its own documents.

Pure functions only: no network. Feed it the text of CONTRIBUTING.md,
AGENTS.md, AI_POLICY.md, PR templates, CODE_OF_CONDUCT, README, ... and it
returns which rules apply and the exact line that triggered each one, so a
human can check the evidence.

Every rule here comes from a real situation where an AI-assisted pull request
was the wrong thing to send. See docs/RULES.md for the catalogue.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Verdicts, from most to least restrictive.
SKIP = "skip"              # do not contribute with an AI agent here
HUMAN = "needs-human"      # a person must do a step the agent may not do
NOTE = "ok-with-notes"     # fine, but follow the listed requirement
OK = "ok"

_ORDER = {SKIP: 0, HUMAN: 1, NOTE: 2, OK: 3}


@dataclass(frozen=True)
class Rule:
    id: str
    verdict: str
    summary: str
    patterns: tuple[str, ...]
    # If any of these match the same line, the line does not count
    # (e.g. "AI-assisted PRs are welcome").
    unless: tuple[str, ...] = ()


AI = r"(?:\bAI\b|\bA\.I\.|\bLLMs?\b|large language models?|generative ai|gen-?ai|chatgpt|copilot|claude|codex|machine[- ]generated|ai[- ](?:generated|written|authored|assisted|tools?|agents?))"
NEG = r"(?:not|never|no|don'?t|do not|must not|may not|cannot|can'?t|won'?t|will not|prohibited|forbidden|banned|disallowed|not (?:be )?(?:accepted|allowed|permitted|welcome))"
PR = r"(?:pull requests?|\bPRs?\b|contributions?|patches|submissions?|changes)"
DESC = r"(?:descriptions?|summar(?:y|ies)|body|motivation|tl;?dr|explanations?|(?:commit|pr) messages?|comments?|replies|responses|discussions?|interactions?)"

RULES: tuple[Rule, ...] = (
    Rule(
        "ai-banned", SKIP,
        "AI-generated contributions are not accepted at all.",
        (
            rf"{AI}[^.\n]{{0,60}}{PR}[^.\n]{{0,40}}{NEG}",
            rf"{NEG}[^.\n]{{0,40}}(?:accept|allow|permit|welcome|merge|review)[^.\n]{{0,40}}{AI}[^.\n]{{0,40}}{PR}",
            rf"{NEG}[^.\n]{{0,20}}(?:use|submit|send)[^.\n]{{0,30}}{AI}[^.\n]{{0,30}}(?:to (?:write|generate|create|produce) (?:code|{PR}))",
            rf"{PR}[^.\n]{{0,40}}(?:generated|written|created|produced) (?:by|with|using) {AI}[^.\n]{{0,40}}(?:will be|are) (?:closed|rejected|not accepted|declined)",
            rf"{NEG}[^.\n]{{0,20}}(?:accept|allow|permit|welcome|merge|review)[^.\n]{{0,20}}{PR}[^.\n]{{0,20}}(?:generated|written|created|made|produced) (?:by|with|using) {AI}",
            r"\bno (?:ai|llm)[- ](?:generated )?(?:code|contributions?|prs?|pull requests?)\b",
            r"\bai[- ]free (?:project|zone|contributions?)\b",
        ),
        unless=(r"(?:is|are) (?:welcome|fine|ok(?:ay)?|allowed|permitted|accepted)\b(?![^.\n]*\bonly\b)",
                rf"{DESC}", r"autonom|without (?:human|a person)|agents?\b"),
    ),
    Rule(
        "no-autonomous-agents", SKIP,
        "Agents may not open PRs or post on their own; AI-only PRs are rejected.",
        (
            r"autonomous(?:ly)?[^.\n]{0,60}(?:agents?|bots?|ai|pull requests?|prs?|contributions?)",
            r"(?:agents?|bots?)[^.\n]{0,20}" + NEG + r"[^.\n]{0,30}(?:open|submit|create|post|send)[^.\n]{0,30}(?:pull requests?|prs?|issues?|comments?)",
            r"(?:agents?|bots?)[^.\n]{0,40}(?:open|submit|create|post|send)[^.\n]{0,30}(?:pull requests?|prs?|issues?|comments?)[^.\n]{0,30}" + NEG,
            rf"{NEG}[^.\n]{{0,30}}(?:ai|llm|agent)[- ]only[^.\n]{{0,20}}{PR}",
            rf"(?:ai|llm|agent)[- ]only {PR}[^.\n]{{0,40}}{NEG}",
            rf"{PR}[^.\n]{{0,40}}(?:entirely|fully|solely|wholly|completely) (?:generated|written|created) (?:by|with|using|via) (?:an? )?{AI}",
            rf"{NEG}[^.\n]{{0,20}}(?:accept|allow|welcome|take)[^.\n]{{0,20}}{PR} (?:from|by|opened by|submitted by) (?:ai |llm |coding |autonomous )?(?:agents?|bots?)",
            r"without (?:a )?(?:meaningful )?human (?:review|involvement|oversight|in the loop)",
        ),
        unless=(r"(?:is|are) (?:welcome|fine|allowed)\b",),
    ),
    Rule(
        "no-external-prs", SKIP,
        "Pull requests are limited to maintainers/collaborators, or not accepted right now.",
        (
            r"(?:do not|don'?t|does not|doesn'?t|not currently|no longer|are not|aren'?t) (?:currently )?(?:accept(?:ing)?|take|taking|review(?:ing)?) (?:external |outside |unsolicited |third[- ]party |community )?(?:pull requests?|prs|code contributions?|contributions)",
            r"(?:pull requests?|prs)[^.\n]{0,40}(?:only|restricted|limited) (?:from|to) (?:maintainers|collaborators|team members|members|invited)",
            r"only (?:maintainers|collaborators|team members|core members)[^.\n]{0,30}(?:can|may) (?:open|submit|create) (?:pull requests?|prs)",
            r"(?:issues?|bug reports?)[- ]only\b[^.\n]{0,40}(?:external|outside|contributors)",
            r"we (?:do not|don'?t) monitor (?:pull requests?|prs)",
            r"(?:community|external|outside|third[- ]party|unsolicited|contributor) (?:pull requests?|prs)[^.\n]{0,40}(?:closed|rejected) automatically",
            r"why (?:are(?:n'?t| not) we|we(?:'re| are) not|don'?t we|do we not|we don'?t) (?:accept(?:ing)?|tak(?:e|ing)|merg(?:e|ing))[^.\n]{0,20}(?:pull requests?|prs|contributions)",
        ),
        unless=(AI,),
    ),
    Rule(
        "prior-approval", SKIP,
        "Only pre-approved (vouched / invited / previously merged) contributors may open PRs; others are closed automatically.",
        (
            r"vouch(?:ed)?\b[^.\n]{0,80}(?:pull requests?|prs|contribut)",
            r"(?:pull requests?|prs)[^.\n]{0,60}(?:only|restricted|limited)[^.\n]{0,40}(?:invited|previously merged|prior merged|existing contributors)",
            r"(?:pull requests?|prs) from (?:non-|un)(?:approved|vouched|invited)[^.\n]{0,40}(?:closed|rejected)",
        ),
    ),
    Rule(
        "no-ai-signoff", SKIP,
        "Only a human may add Signed-off-by / certify the DCO; an agent may not sign off.",
        (
            rf"{AI}[^.\n]{{0,80}}(?:signed-off-by|sign[- ]off|dco|certif)",
            rf"(?:signed-off-by|sign[- ]off|dco)[^.\n]{{0,80}}(?:only (?:a )?humans?|must be (?:a )?(?:human|person)|{AI}[^.\n]{{0,20}}{NEG}|{NEG}[^.\n]{{0,30}}{AI})",
        ),
    ),
    Rule(
        "human-written-description", HUMAN,
        "The PR description / messages must be written by a person, not generated.",
        (
            rf"{DESC}[^.\n]{{0,80}}(?:(?:written|authored|composed) (?:by (?:a |the )?(?:human|you|yourself|contributor)|yourself|personally)|in your own words|by hand)",
            rf"{NEG}[^.\n]{{0,30}}(?:use|let)[^.\n]{{0,20}}{AI}[^.\n]{{0,40}}(?:write|generate|draft|author)[^.\n]{{0,30}}{DESC}",
            rf"{AI}[- ](?:generated|written)[^.\n]{{0,20}}{DESC}[^.\n]{{0,40}}{NEG}",
            rf"{DESC}[^.\n]{{0,40}}{NEG}[^.\n]{{0,30}}(?:be )?(?:generated|written|drafted) (?:by|with|using) {AI}",
            rf"{AI}[^.\n]{{0,40}}{NEG}[^.\n]{{0,30}}(?:write|generate|draft|be used for)[^.\n]{{0,30}}{DESC}",
        ),
    ),
    Rule(
        "human-ack-checkbox", HUMAN,
        "The PR template requires a person to tick a box confirming they understand/reviewed every change.",
        (
            r"-\s*\[\s*[ xX]?\s*\][^\n]{0,30}\bI\b[^\n]{0,40}(?:understand|understood|reviewed|tested|can explain|take (?:full )?responsibility)[^\n]{0,60}(?:changes?|code|lines?|diff|contribution)",
            r"-\s*\[\s*[ xX]?\s*\][^\n]{0,40}(?:human|person)[^\n]{0,40}(?:reviewed|wrote|verified)",
            r"-\s*\[\s*[ xX]?\s*\][^\n]{0,80}(?:reviewed|written|edited|verified)[^\n]{0,30}by a (?:human|person)",
        ),
    ),
    Rule(
        "human-in-the-loop", HUMAN,
        "A person must fully understand, review and be able to explain every change.",
        (
            r"human[- ]in[- ]the[- ]loop",
            r"(?:stop|pause) and (?:show|ask|tell|confirm with) (?:them|the user|the human)",
            r"(?:must|should|need to) (?:fully )?understand (?:all|every|each)[^.]{0,30}(?:code|changes?|lines?)",
            r"(?:can'?t|cannot|unable to) explain[^.]{0,80}(?:do not|don'?t) (?:contribute|submit|open)",
            r"(?:reviewed|edited|verified) by a (?:human|person) before (?:submission|submitting|opening)",
        ),
    ),
    Rule(
        "agent-no-commit", HUMAN,
        "The repository's agent instructions forbid the agent from committing (or pushing); a person makes the commits.",
        (
            r"(?:never|do not|don'?t|must not|should not|shouldn'?t|may not|cannot|is not allowed to)[^.\n]{0,15}(?:run |use |create |make )?`?git (?:commit|push)",
            r"(?:claude|the agent|agents?|ai|assistants?|llms?|copilot|codex)[^.\n]{0,30}(?:must|should|may|can)(?: not|n'?t)[^.\n]{0,15}(?:create |make |run |do )?(?:git )?commit(?:s|ting)?\b(?! (?:generated|build|lock|secret|\.env|dist|vendor))",
            r"(?:only|the) (?:humans?|maintainers?|users?|developers?) (?:make|makes|create|creates|do|does)[^.\n]{0,10}(?:all )?(?:the )?commits",
        ),
    ),
    Rule(
        "prompt-disclosure", HUMAN,
        "The PR must include the original prompts and/or a public link to the AI conversation; the person decides whether to share them.",
        (
            r"(?:original|full|exact|complete|raw)[^.\n]{0,15}prompts?\b[^.\n]{0,60}(?:verbatim|paste|include|share|link|attach)",
            r"\b(?:paste|include|share|attach|provide)d?\b[^.\n]{0,20}\b(?:the|all|your|any) (?:original |full |exact |complete |ai |llm )?prompts?\b",
            r"(?:public |shareable )?link[^.\n]{0,20}(?:to )?(?:the |your )?(?:ai |llm |chat )?(?:conversation|chat|transcript|session)",
            r"(?:conversation|chat|session) (?:log|transcript|history)[^.\n]{0,30}(?:must|should|please|required)",
        ),
    ),
    Rule(
        "assignment-required", HUMAN,
        "An issue must be assigned/approved (or discussed) before a PR is opened.",
        (
            r"(?:must|should|need to|needs to|have to) be assigned",
            r"(?:wait|ask) (?:to be|until you(?:'re| are)) assigned",
            r"(?:comment|type|use|write)[^.\n]{0,10}`?/(?:assign|take|claim)\b",
            r"(?:have|get) (?:it|the issue|an issue) assigned to you",
            r"(?:only|must) (?:work on|pick|choose|take)[^.\n]{0,30}(?:issues?)[^.\n]{0,30}(?:labell?ed|marked|tagged) [`\"']?(?:accepted|approved|triaged|help wanted|ready)",
            r"(?:pull requests?|prs)[^.\n]{0,60}(?:without|not linked to)[^.\n]{0,30}(?:an? )?(?:assigned|approved|accepted|triaged) issue[^.\n]{0,40}(?:closed|rejected|not (?:be )?(?:accepted|reviewed))",
            r"(?:comment|ask)[^.\n]{0,40}(?:to (?:claim|be assigned)|for (?:an )?assignment)",
            r"(?:open|file|create) an issue (?:first|before)[^.\n]{0,60}(?:pull request|pr\b|contribut)",
            r"(?:discuss|discussion)[^.\n]{0,40}before (?:opening|submitting|sending|starting) (?:a |any )?(?:pull request|pr\b)",
            r"(?:approval|approved|green light|sign-?off) from (?:a )?maintainers?[^.\n]{0,40}before",
        ),
    ),
    Rule(
        "ai-disclosure", NOTE,
        "AI use must be disclosed (a checkbox, trailer, label or sentence).",
        (
            rf"(?:disclose|disclosure|declare|mention|state|indicate|note)[^.\n]{{0,60}}{AI}",
            rf"{AI}[^.\n]{{0,60}}(?:must|should|need to|please) (?:be )?(?:disclos(?:e|ed)|declared?|mention(?:ed)?|noted?)",
            r"\b(?:assisted|generated|co-authored)-by:\s",
            r"-\s*\[\s*[ xX]?\s*\][^\n]{0,60}(?:ai|llm|copilot|claude|chatgpt)",
        ),
    ),
    Rule(
        "cla", NOTE,
        "A Contributor License Agreement must be signed (by the human contributor).",
        (r"contributor license agreement", r"\bCLA\b(?![- ]?(?:bot)?\s*(?:not|isn'?t) required)", r"cla-assistant|cla\.developers\.google|easycla"),
    ),
    Rule(
        "dco", NOTE,
        "Commits need a DCO Signed-off-by line from the human contributor.",
        (r"developer certificate of origin", r"\bDCO\b", r"signed-off-by", r"git commit -s\b|--signoff"),
    ),
    Rule(
        "eca", NOTE,
        "An Eclipse Contributor Agreement is required.",
        (r"eclipse contributor agreement", r"\bECA\b"),
    ),
    Rule(
        "signed-commits", NOTE,
        "Commits must be cryptographically signed (GPG/SSH).",
        (r"(?:commits?|you) must be (?:gpg[- ]|cryptographically )?signed\b(?![- ]off)", r"signed commits? (?:are|is) required", r"require[sd]? (?:gpg[- ]|verified )?signed commits"),
    ),
)

RULES_BY_ID = {r.id: r for r in RULES}
_COMPILED = [
    (r, [re.compile(p, re.I) for p in r.patterns], [re.compile(u, re.I) for u in r.unless])
    for r in RULES
]


@dataclass
class Finding:
    rule: str
    verdict: str
    summary: str
    source: str
    evidence: str


@dataclass
class Report:
    verdict: str = OK
    findings: list[Finding] = field(default_factory=list)

    @property
    def rules(self) -> set[str]:
        return {f.rule for f in self.findings}

    def as_dict(self) -> dict:
        return {
            "verdict": self.verdict,
            "rules": sorted(self.rules),
            "findings": [f.__dict__ for f in self.findings],
        }


_BLOCK_START = re.compile(r"^(?:[-*+]\s|\d+[.)]\s|#|>|\||```)")
_CHECKBOX = re.compile(r"^[-*+]\s*\[\s*[ xX]?\s*\]")


def _chunks(text: str):
    """Yield sentences. Hard-wrapped markdown lines are joined back into
    paragraphs / list items first; checkbox lines stay whole."""
    blocks: list[str] = []
    cur: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            if cur:
                blocks.append(" ".join(cur))
            cur = []
            continue
        if _BLOCK_START.match(line) and cur:
            blocks.append(" ".join(cur))
            cur = []
        cur.append(line)
    if cur:
        blocks.append(" ".join(cur))
    for b in blocks:
        if _CHECKBOX.match(b):
            yield b
            continue
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z*_(\[])", b):
            s = s.strip()
            if s:
                yield s


def classify(docs: dict[str, str] | str) -> Report:
    """Classify rules found in ``docs`` ({path: text} or a single text)."""
    if isinstance(docs, str):
        docs = {"<text>": docs}
    report = Report()
    seen: set[tuple[str, str]] = set()
    for source, text in docs.items():
        for line in _chunks(text or ""):
            for rule, pats, unless in _COMPILED:
                if (rule.id, source) in seen:
                    continue
                if any(p.search(line) for p in pats) and not any(u.search(line) for u in unless):
                    seen.add((rule.id, source))
                    report.findings.append(
                        Finding(rule.id, rule.verdict, rule.summary, source, line[:240])
                    )
    # A ban on AI sign-off only matters if sign-off is required at all; keep it,
    # it is still a hard stop for an agent that would otherwise add the trailer.
    if report.findings:
        report.verdict = min((f.verdict for f in report.findings), key=_ORDER.__getitem__)
    return report


# Files worth reading, in order. Missing ones are skipped.
POLICY_FILES = (
    "AI_POLICY.md", ".github/AI_POLICY.md", "AI-POLICY.md", "docs/AI_POLICY.md",
    "CONTRIBUTING.md", ".github/CONTRIBUTING.md", "docs/CONTRIBUTING.md", "docs/contributing.md",
    "CONTRIBUTING.rst", "CONTRIBUTING", "docs/source/contributing.rst",
    "AGENTS.md", ".github/AGENTS.md", "CLAUDE.md", ".github/CLAUDE.md", ".claude/CLAUDE.md",
    ".github/copilot-instructions.md",
    ".github/PULL_REQUEST_TEMPLATE.md", ".github/pull_request_template.md",
    "PULL_REQUEST_TEMPLATE.md", "docs/pull_request_template.md",
    ".github/PULL_REQUEST_TEMPLATE/pull_request_template.md",
    "README.md",
)
