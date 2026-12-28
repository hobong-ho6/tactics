# HANDOFF — tactics

<!-- 구조 규칙(2026-10-14 v2): 헤더 15줄 안에 착수 조건 · 현재 상태 표 10행 이내 · 다음 할 일은 열린 항목만(항목당 2줄) · 세션 기록 최대 5개 · 목표 10~15KB · 상한 20KB(`wc -c`). 넘치면 지우지 말고 docs/handoff-context.md · docs/decisions.md로 포인터 압축. 절차 정본: .claude/skills/handoff/SKILL.md -->

- **담당자** 김호근 · **갱신** 2026-12-28 · **세션** 선수 평가 갱신(player-eval-full-refresh) · **작업 PC** `AD03230205ui-iMac.local` · **브랜치** main · **WIP** 없음
- **마지막 커밋** = `git log -1`(이 문서를 갱신한 커밋) · 직전 `f6510d64` · **문서 버전** v2 · **분량** 아래 「분량」 줄
- 실축 감독 전술(**AVL/에메리(주) · CHE/알론소 · LIV/이라올라 · ATM/시메오네**)을 실측으로 분해해 FC26·FC27 전술로 재현. 규약 정본 `CLAUDE.md`(불변규칙 1~14) · `docs/00-overview.md`.

> ⛔ **먼저 알 것**
> 1. **명시 스테이징만**(`git add -A` 금지) · DB 변경은 `python3 scripts/ship.py -m "…"` 한 줄 · **하위 세션은 커밋 안 함 — 부모가 `ship.py --collect <id>` 등록 후 모아서 ship · 끝나면 `--collect-end`** · migration 번호는 부모가 배정(최신 **150** — `ls db/migrations`가 정본)
> 2. git엔 `.db`가 없다 — pull 뒤 `scripts/db_restore.sh` · 반복 사고 규칙 정본 [docs/70-lessons.md](docs/70-lessons.md) · **정기 수집은 AVL만**(CHE 1회성 · LIV·ATM 보류 — 메모리 `che-atm-liv-collection-hold`)
> 3. 예약은 **PC마다 따로**(`list_scheduled_tasks`로 확인 · 스케줄 세션 중엔 커밋 보류) · 불변규칙 14(결론 먼저·표/목록·인용 번역/원문 분리) · ⭐ **로컬 사이트는 8125(`site-nocache` · POST `/api/fut/*` 지원)** — 8123은 정적 서버라 SBC 해법·제외 버튼이 **HTTP 501**(12-11 실증)
> 4. 유튜브 자막은 브라우저 XHR 훅 → `yt_transcript_json3.py`(항상 뮤트) · 숨긴 패널 회차는 큰 반환값 → tool-results 파일 · SofaScore는 headless 403·연속 호출 403(레이트 리밋) → 앱 브라우저 fetch

---

## 현재 상태

| 영역 | 상태 | 정본 |
|---|---|---|
| 게이트 | 전항 통과(12-28 주간 회차) | `gates.py` |
| 경기 수집 | **12-26 PL 리즈 홈 2-0** 수집(matches #143 · 리포트 #79 draft · D+1 절 · 빠른판 8장+릴스 9:16 · 게시 대기) — 15초 역습 골 + 자책골 · 60–76분 고비 · 경기 전용 Balanced/Balanced/55 · 정본 유지 · 쟁점 11건 재판정(전부 유지, #82 종결) · 12-28 채널 스윕 보강(UTV 2편 · 리포트 끝 절 · obs#1248) · D+2 완료(12-28 · 영상 14편 · 부엔디아 비보유 위치 정정 obs#1249~1251 · 정본 유지) · **후속 예약** mw-avl-leeds-d3·d4(12-29·30 14시) · 주앙 고메스 징계는 12-30 리버풀전까지 · 직전 12-21 첼시전은 D+4 종결 | `reports/match-watch/` |
| 전술 정본 | AVL optimal #46(4-2-3-1 Wide · Balanced/Balanced/52) 유지 · [12-09 시즌 재판정](reports/research/2026-12-09-avl-season-tactic-review.md): **변경 제안 1건(CAM 맥긴 고정 시 하프 윙어/균형) 사용자 판단 대기** · 보류 3(라인 55 · ST 폴스 나인 · 리드 프리셋) | `team_tactic_setups` · `slot_canon_roles` |
| 상대·벤치마크 팀 | 12-10 **NAP 나폴리(콘테) 24/25 벤치마크**(`41e774c` · regime 8 · `measured:benchmark` 10행) · 12-11 **ROM 로마(가스페리니 · 3-4-2-1 · High 70)** · **MIL 밀란 정본 3-4-2-1 갱신** · **COM 코모(파브레가스 · 4-2-3-1 · Short/High/65)** = migration 149·150(`005d020`) | [로마·밀란](reports/research/2026-12-11-opponent-roma-milan.md) · [코모](reports/research/2026-12-11-opponent-como.md) |
| FUT 구단 | 12-16 저녁 싱크 [전체](`03c891a` · 보유 552장) · 활성 스쿼드 **포르투 「FORTO」 4-2-3-1(2)**(감독 포르투갈 · 사용자가 팔리냐·이나시우 구매 — 다음 싱크 반영) · **감독 케미 +1 없음**(#136 등급 C · `986b0cf`) · 진화 내역은 아래 원장 블록 | `fut_*` · [club-sync](.claude/skills/club-sync/SKILL.md) |
| 소셜(인스타) | 게시는 **사용자가 직접**(자동 게시 직후 정지) · 일정·예비 릴스는 `social/README` · 성장 스냅샷 하루 2~3회 | 메모리 `instagram-user-posts-directly` |
| 게임 시스템 | TU v1.3.1(12-10 · 게임플레이 변경 없음 #135) · `fc27-patch-watch` 매일(iMac) · EA 풀백 위치 「몇 주 안」 수정 예고(#133) | `game.html` 시스템 분석 |
| 선수 평가 | **12-28 증분 갱신** — AVL 21명(만잠비 A · 밍스 B+ · 알리송 B+(사용자 결정) 상향) · CHE 15명(등급 변경 0 · 11~12월 중순 경기 미수집) · LIV·ATM 보류 · 하향 후보 헤밍스 · 고메스 규율 경고 | `player_evaluations` · `gaps.py eval` |
| 이적 감시 | 11-26 AVL만 · 가르나초 1월 이탈 MEDIUM-HIGH(#81 · `2027-winter` 행 화면 미노출) | `reports/transfer-watch/2026-11-26.md` |
| 열린 결손 | 시세 fut.gg Cloudflare 차단(FUTWIZ 대체) · `sbc_solve.py --buy`도 fut.gg Challenge에 막혀 엉뚱한 47 카드 제안 · 6대 스탯 구성식 29일 낡음 · 모레이라 옛 듀티 「inside forward」(UNIQUE 제약으로 미정정) | `gaps.py links` |

<!-- evo-ledger:start -->
**진화 원장 (자동 · 최근 14일 + 진행 중 · 정본 DB `fut_evolution_log` · `ship.py`가 갱신)**

- 2026-12-28 · Leon Goretzka ← Intercept+ 1단계 · OVR 86→86 · 완료 2026-12-28
- 2026-12-27 · Nicolas Jackson ← Sub-Zero Strike 1단계 · OVR 85→85 · 완료 2026-12-27
- 2026-12-27 · 알리송 ← Winter Wind 4단계 · OVR 82→87 · 완료 2026-12-27
- 2026-12-27 · 완비사카 ← RB Roles++ 1단계 · OVR 87→87 · 완료 2026-12-27
- 2026-12-27 · 밍스 ← Frozen Backline III 3단계 · OVR 86→88 · 완료 2026-12-27
- 2026-12-27 · 완비사카 ← Inside the Storm 5단계 · OVR 78→87 · 완료 2026-12-27
- 2026-12-25 · Mbaye ← Relentless [SP 11] 1단계 · OVR 87→87 · 완료 2026-12-25
- 2026-12-25 · Madjo ← Frozen Fury 5단계 · OVR 81→86 · 완료 2026-12-25
- 2026-12-25 · Madjo ← Magnetic Boot 1단계 · OVR 81→81 · 완료 2026-12-25
- 2026-12-25 · Madjo ← ST Roles++ 1단계 · OVR 81→81 · 완료 2026-12-25
- 2026-12-25 · 밍스 ← Frozen Backline II 3단계 · OVR 85→86 · 완료 2026-12-25
- 2026-12-25 · 밍스 ← CB Roles++ 1단계 · OVR 85→85 · 완료 2026-12-25
- 2026-12-24 · 밍스 ← Frozen Backline I 5단계 · OVR 82→85 · 완료 2026-12-24
- 2026-12-24 · Suzuki ← Avalanche 2단계 · OVR 80→86 · 완료 2026-12-24
- 2026-12-23 · Palhinha ← Winter Coat 1단계 · OVR 82→82 · 완료 2026-12-23
- 2026-12-21 · Kamara ← Blizzard Architect 5단계 · OVR 84→87 · 완료 2026-12-21
- 2026-12-21 · Alberto Costa ← Overlap Express 3단계 · OVR 78→84 · 완료 2026-12-22
- 2026-12-21 · 부엔디아 ← Winter Retreat 4단계 · OVR 80→86 · 완료 2026-12-21
- 2026-12-20 · Demba Thiam ← Clean Sheet Lab 2단계 · OVR 72→82 · 완료 2026-12-21
- 2026-12-19 · Hemmings ← Full Overload 5단계 · OVR 83→85 · 완료 2026-12-19
- 2026-12-19 · Hemmings ← High Voltage 3단계 · OVR 82→83 · 완료 2026-12-19
- 2026-12-18 · Hemmings ← Static Charge 4단계 · OVR 81→82 · 완료 2026-12-18
- 2026-12-18 · Mbaye ← RM Roles++ 1단계 · OVR 87→87 · 완료 2026-12-18
- 2026-12-18 · Mbaye ← LM Roles++ 1단계 · OVR 87→87 · 완료 2026-12-18
- 2026-12-18 · Mbaye ← Galvanic Wing 5단계 · OVR 80→87 · 완료 2026-12-18
- 2026-12-17 · Mbaye ← Forked Lightning 4단계 · OVR 76→80 · 완료 2026-12-17
- 2026-12-17 · Fredrik Aursnes ← Flank Festivities 4단계 · OVR 81→85 · 완료 2026-12-25
- 2026-12-15 · Pedro Gonçalves ← Tight-Space Terror 4단계 · OVR 82→85 · 완료 2026-12-15
- 2026-12-15 · João Gomes ← CDM Roles++ 1단계 · OVR 81→81 · 완료 2026-12-15
- 2026-12-15 · Samu ← Heavyweight Finisher [SP 7] 5단계 · OVR 80→84 · 완료 2026-12-15
- 2026-12-14 · Souza ← Wingback Workshop 5단계 · OVR 72→82 · 완료 2026-12-14
- 2026-12-14 · João Gomes ← Midfield Maestro 5단계 · OVR 81→87 · 완료 2026-12-14
<!-- evo-ledger:end -->

**분량**: 이 문서 약 16KB(목표 10~15 · 상한 20 · 목표 초과 1회째) — 12-28 갱신(선수 평가 · 리버풀전 확인 항목 추가).

## 진행 중 작업 (WIP)

없음. `.claude/tmp_*` 3개는 다른 세션 임시 파일 — 커밋하지 않고 둔다.

## 다음 할 일

번호는 v1 체계(경위 원문 [handoff-context 「다음 할 일」](docs/handoff-context.md#다음-할-일)).

**P1**
- [ ] **술레마나 빛나는 사령관(2742 · 01-17 마감)** 5단계 훈련 캠프 진행 중 — 완주 보고 시 `fut_club.py complete`(OVR 73→82)
- [ ] **번개 체인 6종(2744~2749 · 2027-09-30 유효)** — 한 명에 6개 불가 · **음바예: 진화 4개 제거 → 갈래 번개 → 갈바닉 윙(87 · +95)** 권장 · 미드 3종 보류(헤밍스 경로 +27 비권장) · 경로 전문 메모리 `lightning-chain-evo-paths` · 시작 보고 시 제거분과 함께 기록
- [ ] **아우르스네스 측면 축제** 4단계 B안(Tiki Taka+) 권장 · **페드루 케미 3** = 히메네스(피오렌티나) RB + 포르투갈 5명 유지 · #136 가르기: 포르투갈 4명에서 감독 국적만 바꿔 페드루 케미 관찰
- [ ] **세리에 A 스쿼드 코모 4-2-3-1 시험** — 대화 처방: 로보트카 RDM 딥라잉/빌드업 · 라비오 LDM 와이드 하프 · LC CAM 클래식10 · 맥토미니 RAM 하프 윙어/균형 · 풀리식 LAM · 하무스 타깃 · 무너지면 라인 65→58 → 싱크 후 실제 전술 읽어 검토
- [ ] **SBC 남은 3개(12-17 마감 · 제출 여부 미확인)** — 맨시티-첼시(스터리지·보언·엔소·셰르키 제외 상태 해) · 라치오-로마 · 브레멘-레버쿠젠 · 제출 보고 시 `fut_club.py sbc-submit`(다른 조합이면 카드 손 기록)
- [ ] **AVL 정본 변경 제안(CAM 하프 윙어/균형)·보류 3건** 사용자 판단 · 판정 쟁점 HELD 4건(#2·#13·#21·#55) · 11-30 후보 4건(#29·#51·#53·#20)
- [ ] **리버풀전(12-30) 뒤 확인** — CAM 맥긴(플레이메이커 vs 하프 윙어) · RM 알리송(윙어 vs 인사이드 포워드 · B+는 커널 미동반 사용자 결정) · LDM 바클리 강한 압박 시험
- [ ] **가르나초 감시** — 1월 합의 해지·사우디 구단명 보도 시 HIGH
- [ ] **★ FC27 라인 슬라이더 상하한 실측**(30분) → `core/team_settings.py` · **★ FC27 첫 인게임 캡처(T6·T7)** · 세트피스 「인원 추가·제거」 실측
- [ ] **000⑷⑸ FC27 고압박·라인** · **0-5 빌드업 축 괴리** · **0-3b 부상 축** · **4 obs#449** · **5 미결 이적 4건** · **20 풀백 비대칭(obs#768)** · **29 LIV 6번 축** — 원문 handoff-context

**P2**
- [ ] **FotMob 선수 상태 수집 403**(12-21 · 12-28 재발 · `collect_fotmob_players.py` playerData 전원 403) — 부상·출전 정지 화면이 12-14 이후 미갱신 · 브라우저 fetch 경로 필요
- [ ] **나폴리 벤치마크 보강** — 라비오·로프터스치크 실측 미수집(SofaScore 403) · 메냥·라흐마니·부온조르노 자리표시
- [ ] **예약 미복원 2건**(`transfer-watch-daily`·`futgg-prices-daily`) · 시세 수집 복구(FUTWIZ 대체 경로 스크립트화)
- [ ] **0-3c 재검증 이월 5건(obs#792)** · **0-4 선수 축 517행** · **6 아틀레틱 5-4-1** · **6-1 G13 확장** · `measured:season*` 48건 sample_n · **8 obs#353** · **9 경기 전용 처방 재판정** · **30 ATM 백3/백4**
- [ ] **15 claims 미작성·PENDING** · 카드 스텁 AcceleRATE·PlayStyle 채움 · UI 남은 것(얼티밋팀 화면 탭 · `--acc` 대비 · `.num`)

**P3 · 판단 대기**
- [ ] 이적 화면 겨울 창 노출(`export_all(window='2026-summer')` 고정) · LIV·ATM 보류 해제 시 #53·#54·#58~#61
- [ ] CHE 쟁점 #42·#65·#67·#69·#70 · 0-3d AVL 소스 2건 · 역할 숙련도 시각화 · 병렬 중복 실행 가드 · ATM 포메이션 표기 충돌

## 주요 결정 (전문 [docs/decisions.md](docs/decisions.md))

- 12-11 상대 팀 수비 접근 「Aggressive」는 카운터프레스 실측 없으면 쓰지 않고 High로(ROM obs#1231 · COM obs#1237) · 코모 포메이션은 「4-2-3-1」(2선 CAM 3칸 · Wide 아님)
- 12-10 나폴리 24/25를 벤치마크로 등록(`measured:benchmark` · 시즌 2024-25 · FC27) — 피지컬 3미들 전술 참고용
- 12-08 상대 팀 동일 수준 수집(G45) · 경기 해설 캐러셀(G46) · 인스타 게시는 사용자 직접
- 11-26 진화 포지션 보상 B안 · 겨울 이적 행 `window='2027-winter'`
- 11-04 불변규칙 14 · CHE 1회성 · 정본 포메이션 단일화(G24 ⑸) · 3선 선발 자동 산출
- 10-22 FC27 시즌 정본 = `kind='optimal'`(#46) · 10-20 하위 세션 커밋 금지 · 이전 → [docs/decisions.md](docs/decisions.md)

## 최근 세션 기록

- **12-28 · 선수 평가 갱신(예약 수동 실행 · `AD03230205ui-iMac`)**(`6c6d9e0c`·`a0ff7f89`·`d3855e68`) — AVL 21명 · CHE 15명 재작성 · 등급 상향 3(만잠비 A · 밍스 B+ · 알리송 B+) · 전술 정본 변경 0 · `gaps.py eval` 대상 0 · 첼시 11~12월 중순 경기 미수집, LIV·ATM 11월 부상은 미반영
- **12-28 · 스케줄 match-watch-weekly(`AD03230205ui-iMac`)** — 새 경기 없음(다음 12-30 리버풀 홈) · 채널 스윕 신규 분석 2편(UTV 2 · The Villans 0 · 1874 0) · 주장 13행(HELD 11 · REJECTED 2) · 카마라 전진은 후반부터, 만잠비 중앙 이동은 77분 교체 결과(obs#1248) · FotMob 선수 상태 수집 또 전원 403(미갱신)
- **12-21 · 스케줄 match-watch-weekly(`AD03230205ui-iMac`)** — 새 경기 없음(첼시 원정은 당일 밤 킥오프) · 채널 스윕 신규 분석 4편(UTV 2 · 1874 2 · The Villans 0 · 건너뜀 6) · 주장 4행 HELD(#2·#5×2·#59) · `refresh_duty_applied.py`가 폐기 처방(-deprecated)을 대조에서 빼도록 수정 → MIL 옛 백4 분석 4건 HELD · FotMob 선수 상태 수집 전원 403(미갱신)
- **12-14~17 · 부모 세션(대화 · `AD03230205ui-iMac`)**(`954dd06`~`986b0cf`) — 클럽 싱크 · 코번트리 D+3 · 완료 예약 63건 정리 · 측면 축제 → 아우르스네스 · 포르투 포르투갈 케미 설계(팔리냐·이나시우 추천) · 페드루 좁은 공간의 공포 누락 보강 · **감독 케미 +1 정정 #136** · 번개 체인 6종 배분 검토(음바예 권장)
- **12-14 · 스케줄 match-watch-weekly(`AD03230205ui-iMac`)** — 코번트리 0-6 수집(실측·상대 15명·WS 1,512건·구간 87·처방 16·리포트 해설형) · 채널 스윕 신규 2편(+경기 영상 5편) · 판정 쟁점 10건 HELD 재무장(#29 세트피스 트리거 충족 → 사용자 상정) · measured 22행 재집계 · manager_profiles pressing 덧붙임
- 아카이브: 12-10~11 나폴리 벤치마크·로마·밀란·코모 등록(149·150 · `41e774c`·`005d020`) · 12-08~11 PSG전 D+3·팰리스전 D+4·기자 평점(144)·상대 팀 동일 수준 수집(141)·캐러셀 파이프라인 · 12-07 주간 회차(새 경기 없음·스윕 6편) · 11-30 클럽 싱크·마조 Shock & Awe·Enforcer #124·#125 · 11-26 G29 B안(migration 140)·가르나초 MEDIUM-HIGH · 11-24 Codex FC Pro Live · 11-17 주간 match-watch · 11-04~05 UI 전면 개편·CHE 1회성 · 11-02 SBC GK 규칙(128) · 10-29 본머스전 · 10-28 AVL 시즌 검토·G42 · 10-22 FC27 optimal #46 · 10-20 하위 세션 커밋 규칙 · 이전 → [handoff-context](docs/handoff-context.md#최근-작업) · `git log`

## 문서 맵

- 고정 작업 규칙 · 핵심 방법론 · 데이터 수집 결손 · 참고 문서 원문 → [docs/handoff-context.md](docs/handoff-context.md)
- 런북 `.claude/skills/{transfer-watch,match-watch,player-collect,club-sync}/SKILL.md` · DB/export/git docs/40 · 수집 docs/30 · 메커니즘 docs/22 · 인게임 docs/50
- 기록 공백 주의: 다른 세션이 코드만 push하고 HANDOFF를 안 고친 전례가 네 번(09-23 · 10-14 · 10-30~11-01 · 12-08~10) — 착수 시 `git log`를 정본으로
