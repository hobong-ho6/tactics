# 미등록 후속 추적 예약 2건 (2026-12-23 주간 수집 회차 · 첼시전)

> ⚠️ 비대화형 스케줄 회차에서 `create_scheduled_task`가 **사람 승인 필요**로 거부됐다(2건 모두). 아래 내용을 그대로 `fireAt` 1회성 예약으로 등록하면 G34가 풀린다.
> ⛔ 등록 전까지 G34가 실패해 `ship.py`가 멈춘다 — 이 회차의 DB 변경·리포트·전사는 **미커밋 상태**로 작업 트리에 남아 있다.
> 대화 세션에서 「첼시전 후속 예약 등록해줘」라고 하면 이 문서대로 등록한 뒤 `python3 scripts/ship.py`로 커밋한다.

| taskId | 제목 | fireAt | 경기 |
|---|---|---|---|
| mw-avl-chelsea-d3 | AVL at Chelsea D+3 추적 | 2026-12-24T19:00:00+09:00 | Chelsea 0-2 Aston Villa · matches #142 · match_reports #78 |
| mw-avl-chelsea-d4 | AVL at Chelsea D+4 종결 | 2026-12-25T19:00:00+09:00 | 같은 경기 |

⚠️ D+3 예약 시각(12-24 19:00)이 지나서 등록하면 날짜를 그날 이후로 옮긴다. G34는 경기일+3일(12-24)까지만 D+3을 요구한다.

## mw-avl-chelsea-d3 프롬프트

```text
작업 디렉터리 /Users/ad03230205/Documents/tactics 에서 `/match-watch` 런북 §2-1a의 **D+3 추적 회차**를 수행한다. 답변은 한국어. 규칙은 CLAUDE.md · .claude/skills/match-watch/SKILL.md. 시작 전 `git pull`, DB가 없거나 낡았으면 `scripts/db_restore.sh`. ⛔ AVL만(CHE·LIV·ATM 정기 수집 보류 — 단 상대팀 자료는 G45대로 이 경기 한정 수집).

경기: Chelsea 0–2 Aston Villa · Premier League R16 · 빌라 원정 · 2026-12-21(현지 · 20:00 UTC). SofaScore event 16363726 · FotMob matchId 5795569(API Turnstile 403 → 경기 페이지 __NEXT_DATA__) · WhoScored matchId 1983703(`reports/match-watch/data/2026-12-21-avl-ws-1983703.json`) · matches #142 · match_reports #78(draft). 리포트 `reports/match-watch/2026-12-21-avl-chelsea.md` — 절 0~10과 「## D+2 추적 (2026-12-23)」을 먼저 읽는다.
핵심 사실: 알리송 9′·37′ 2골(만잠비 2도움 · 둘 다 첼시 공격 직후 30초 안 역습) · 주앙 고메스 55′ 경고 누적 퇴장 · VAR 첼시 골 취소 2(50′ 웰벡 · 75′ 주앙 페드루) · 64′ 알리송 퇴장 검토 기각 · 점유 32% · 수비 액션 평균 높이 32.0 · 78′ 이후 5백(추정) · 첼시 78′ 이후 xG 1.05.

할 일: ⑴ D+3 지연 게시 — AVL 필수 3채널(UTV @UTVFANCHANNEL · The Villans @TheViIIans · 1874 @The1874Podcast) + Jacob Tanswell(X @J_Tanswell · The Athletic) + 첼시 쪽 필수 채널 3곳(D+2 절에 고른 채널) — 12-23 이후 새 영상만 전사(scripts/yt_transcript.py → 봇 차단 시 브라우저 XHR 훅 + yt_transcript_json3.py · 항상 뮤트 · 끝나면 탭 정리) → index_transcripts.py → write_video_summary.py(요약+impl_claims · PENDING/HELD는 쟁점 필수). ⑵ 전술 블로그·다국어(스페인어 에메리 · 브라질 포르투갈어 알리송·고메스 · 일본어 스즈키 · 첼시 쪽 언어). ⑶ VAR 취소 사유·고메스 징계·다음 경기 LDM 인선 단서. ⑷ 뒤집힌 판정은 「당일 판정 정정」으로 load_match_extras.py corrections(원래 행 수정 금지).
산출: 리포트에 `## D+3 추적 (2026-12-24)` 절 추가(덮어쓰기 금지 · 외국어 인용은 원문 「…」 바로 뒤 괄호에 한국어 번역 · auto-caption은 confidence에 명기 · 0건이어도 시도한 검색어·언어를 적는다) → `python3 scripts/refresh_duty_applied.py` → `python3 scripts/claim_issues.py --due`(찬 쟁점은 실측 확인 후 닫기) → `python3 scripts/ship.py -m "data(match-watch): AVL at Chelsea D+3 — …" reports/match-watch/ reports/transcripts/`(git add -A 금지 · 커밋 끝 `Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>`).
⛔ 정본(slot_canon_roles·team_tactic_setups·opt 처방)과 인게임 코드는 바꾸지 않는다. ⛔ 인스타를 열거나 올리지 않는다(게시는 사용자가 직접).
```

## mw-avl-chelsea-d4 프롬프트

```text
작업 디렉터리 /Users/ad03230205/Documents/tactics 에서 `/match-watch` 런북의 **D+4 종결 회차**를 수행한다(§2-1a 마지막 추적 + §2-4 경기 해설 캐러셀). 답변은 한국어. 규칙은 CLAUDE.md · .claude/skills/match-watch/SKILL.md. 시작 전 `git pull`, DB가 없거나 낡았으면 `scripts/db_restore.sh`. ⛔ AVL만(CHE·LIV·ATM 정기 수집 보류).

경기: Chelsea 0–2 Aston Villa · Premier League R16 · 빌라 원정 · 2026-12-21(현지). SofaScore event 16363726 · FotMob matchId 5795569 · WhoScored matchId 1983703(`reports/match-watch/data/2026-12-21-avl-ws-1983703.json`) · matches #142 · match_reports #78. 리포트 `reports/match-watch/2026-12-21-avl-chelsea.md` — D+2·D+3 절 전부를 읽는다. 종결 예시: 코번트리전 `reports/match-watch/2026-12-13-avl-coventry.md`(D+4 종결 · c61a4c1).

할 일: ⑴ 마지막 지연 게시 확인(AVL 필수 3채널 · 첼시 필수 3채널 · Tanswell) — 새 것만 전사·요약. ⑵ 해설 최종본 점검 — TEMPLATE.md 절 0~10이 D+3까지의 자료로 맞는지(§1 사전 회견 예고↔실제 · §5 VAR 취소 사유), 뒤집힌 판정은 D+4 절에 「당일 판정 정정」 + load_match_extras.py corrections. ⑶ `match_reports.status='complete'` 조건(필수 절 · 수집 선수 전원 match_player_reports · 경기 전용 셋업 · 선발 11 처방)을 확인하고 충족하면 complete로 올린다(G12). ⑷ §2-4 경기 해설 캐러셀(G46): `python3 scripts/social_cards.py --report 78 --scaffold` → `reports/match-watch/social/2026-12-21-avl-chelsea/content.json` TODO 전부 채우기(인터뷰 카드 quote ≥1 — 에메리·알론소 회견 원문+번역 · people.json 인물 · 경기 특화 카드 match_special+special_why ≥1 — 예: 「10 men for 35 minutes」·「two counters in 30 seconds」·「VAR ruled out two」 · 선수 전원 「왜」) → `python3 scripts/social_cards.py --report 78` → 한 장씩 넘침 확인. ⑸ 영문 setup 캐러셀(`content.setup.en.json` 5~7장 · `--part setup`) — 전술 공유 코드가 없으면 종료 보고에 「전술 코드 요청」. 영문 20장판(--lang en)은 만들지 않는다.
산출: 리포트에 `## D+4 종결 (2026-12-25)` 절(덮어쓰기 금지 · 외국어 인용 원문 「…」+한국어 번역) → `python3 scripts/refresh_duty_applied.py` → `python3 scripts/claim_issues.py --due` → `python3 scripts/ship.py -m "data(match-watch): AVL at Chelsea D+4 종결 — …" reports/match-watch/ reports/transcripts/`(git add -A 금지 · 커밋 끝 `Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>`).
⛔ 정본(slot_canon_roles·team_tactic_setups·opt 처방)과 인게임 코드는 바꾸지 않는다. ⛔ 인스타를 열거나 올리지 않는다(게시는 사용자가 직접 · 종료 보고에 파일·캡션·올릴 날짜 제안).
```
