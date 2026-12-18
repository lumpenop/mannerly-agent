# mannerly-agent

**AI 에이전트가 매너 있게 오픈소스에 기여하도록: 코드보다 프로젝트 규칙을 먼저 읽습니다.**

[English](README.md)

`mannerly-agent`는 AI 에이전트로 남의 프로젝트에 실제 버그 수정을 기여할 때 쓰는 Claude Code 플러그인(스킬 3개 + 작은 CLI)입니다.
메인테이너가 AI 금지 정책을 쓰게 만드는 원인이 되지 않는 것이 목표입니다. 코드를 쓰기 전에 누가 이미 그 이슈를 맡았는지,
그 저장소가 에이전트에게 무엇을 허용하는지부터 확인합니다. 핵심은 **정책 검사기**입니다. `CONTRIBUTING`, `AGENTS.md`,
`AI_POLICY`, PR 템플릿을 읽고, 근거 문장과 함께 건너뛸지 / 사람이 해야 할 단계가 있는지 / 메모(AI 사용 공개, CLA, DCO,
ECA, 서명 커밋)를 지키며 진행할지 알려 줍니다.

```
$ mannerly policy some-org/some-repo
some-org/some-repo: needs-human  (read 3 file(s))
  [needs-human] human-written-description: The PR description / messages must be written by a person, not generated.
      CONTRIBUTING.md: Bug reports, pull request descriptions, and comments must be written by a human, not by AI.
  [ok-with-notes] dco: Commits need a DCO Signed-off-by line from the human contributor.
      CONTRIBUTING.md: All commits must be signed off (git commit -s).
```

## 흐름

1. **찾기**: 라벨·언어·스타 범위·생성일로 신선한 이슈 검색 — 담당자 없음, 연결 PR 없음, 건너뛸 저장소 목록 적용.
2. **사전검사**: 연결·언급 PR, "제가 할게요" 댓글, 담당자, 보류 라벨, 메인테이너의 "이미 고쳐짐 / 의도된 동작 / 중복" 판정,
   제보자 답변 대기, 이슈 번호를 언급하는 열린 PR.
3. **저장소 정책 검사**: AI 금지, 자율 에이전트 금지, AI 단독 PR 금지, PR 설명 사람 작성, 사람 확인 체크박스,
   AI `Signed-off-by` 금지, 배정·사전 승인 필수, 외부 PR 불가, CLA / DCO / ECA / 서명 커밋, AI 사용 공개.
4. **실패하는 테스트 먼저**, 그다음 최소 수정, 그 저장소의 lint와 관련 테스트.
5. **PR 직전 중복 재확인** — 시간이 지났으니 별도 단계로 다시.
6. **AI 사용 공개**: 저장소가 요구하는 형식 그대로.
7. **인박스**: 열린 PR 중 사람이 남긴 새 리뷰·댓글(봇 제외).

## 설치

Claude Code 플러그인:

```
/plugin marketplace add lumpenop/mannerly-agent
/plugin install mannerly-agent@mannerly-agent
```

그다음 "mannerly 방식으로 오픈소스 버그 하나 고쳐 줘"처럼 요청하거나 `contribute`, `policy-check`, `inbox` 스킬을 바로 씁니다.

CLI만 쓸 때(`python3` 3.10 이상과 로그인된 [`gh`](https://cli.github.com/) 필요, 다른 의존성 없음):

```bash
npx github:lumpenop/mannerly-agent policy owner/repo
# 또는
git clone https://github.com/lumpenop/mannerly-agent && ./mannerly-agent/bin/mannerly --help
```

## 빠른 시작

```bash
cp examples/mannerly.json mannerly.json          # gh_user / accounts, 라벨, 스타 범위
cp examples/skip_repos.txt skip_repos.txt        # 나만의 건너뛸 저장소 목록

mannerly find --label bug --days 7               # 후보
echo owner/repo#123 | mannerly precheck --why    # 이미 누가 하고 있나?
mannerly policy owner/repo                       # 종료 코드 2 = 건너뜀, 1 = 사람 필요, 0 = 진행
# ... 실패 테스트, 수정, 저장소 테스트 ...
mannerly recheck owner/repo#123                  # 1 = 누가 먼저 함, PR 열지 않음
mannerly inbox --since 2026-01-01T00:00:00Z      # 답해야 할 리뷰
```

GitHub 계정이 여러 개면 `gh_user`를 지정하세요. 그 계정 토큰(`gh auth token --user`)만 쓰고 활성 계정은 바꾸지 않습니다.

## 착한 에이전트 원칙

- **스팸 금지.** 이슈 하나에 PR 하나, 분명한 이유 하나. 한 저장소에 PR을 몰아 보내지 않고 첫 PR 리뷰를 기다립니다.
  PR 0개인 날도 괜찮습니다.
- **메인테이너 규칙이 우선.** 사용자 요청보다, 이 하네스보다 먼저입니다. 금지는 우회 대상이 아닙니다.
  분류기와 원문이 다르면 원문이 맞습니다.
- **책임은 사람이.** 계정 뒤의 사람이 약정에 서명하고, DCO를 인증하고, 모든 줄을 설명할 수 있어야 하며,
  사람이 쓰라고 한 글은 사람이 씁니다. 에이전트는 대신 sign-off 하지 않습니다.
- **경쟁하지 않기.** 누가 맡았거나 배정됐거나 이미 고쳐진 이슈는 건드리지 않고, PR 직전에 중복을 다시 확인합니다.
- **증명하기.** 수정 전 실패·수정 후 통과하는 테스트를 저장소 도구로 돌립니다.
- **정직하기.** 요구하면 AI 사용을 공개하고, 검증한 것과 못 한 것을 그대로 씁니다.

검사기가 아는 규칙과 그 배경이 된 실제 상황(프로젝트 이름 없이)은 [docs/RULES.md](docs/RULES.md)에 있습니다.

## 실적 (공개 데이터만)

GitHub 계정 [@lumpenop](https://github.com/lumpenop)으로 버그 수정을 기여하면서 만들었습니다. 2026-12-18 GitHub 검색 기준,
2026-12-01 이후 만든 PR 중 본인 소유가 아닌 저장소 대상:

| | 개수 |
|---|---|
| 연 PR | 98 |
| 병합 | 14 |
| 열려 있음 | 79 |
| 병합 없이 닫힘 | 5 |

직접 확인:

```bash
gh search prs --author lumpenop --created ">=2026-12-01" --limit 200 --json state,repository \
  --jq '[.[]|select(.repository.nameWithOwner|startswith("lumpenop/")|not)]|group_by(.state)|map({(.[0].state):length})|add'
```

닫힌 PR 중 몇 개가 `no-ai-signoff`, `prior-approval` 규칙이 생긴 이유입니다. 작업하며 쌓인 건너뛸 저장소 목록이 규칙 목록이 됐습니다.

## 개발

```bash
python3 -m unittest discover -s tests -t .
```

정책 규칙은 `mannerly/policy.py`(순수 함수, 네트워크 없음), 이슈 사전검사는 `mannerly/precheck.py`에 있습니다.
기여 환영합니다 — AI 도구를 쓰더라도 사람이 변경을 검토하고 이해한다면요.

## 라이선스

MIT
