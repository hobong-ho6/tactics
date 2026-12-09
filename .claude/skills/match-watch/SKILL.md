---
name: match-watch
description: 시즌 중 정기 경기 수집 — 3팀(AVL·CHE·LIV)의 선수 실측·팀 스탯을 적재하고, 경기별 전술·선수 심층 리포트와 FC 구현 판단까지 발행. 매주 또는 경기 다음날 /match-watch로 실행. 슈퍼컵·컵대회 포함.
---

# 주간 경기 수집 파이프라인 (v2 · 3팀)

작업 디렉터리: 저장소 루트(PC마다 절대경로가 다름). DB `db/tactics.db`. 규칙: CLAUDE.md·docs/00.

## 0. 선행 게이트
`python3 scripts/gates.py` 통과 확인. 실패 시 수집 중단하고 원인부터.

## 0-1. ⭐⭐ 선수 상태 갱신 — 매 주간 회차 (2026-10-16 사용자 지적 「선수 메뉴에 부상이나 정보들이 다 옛날거야」)
`player_status`(부상·출전 정지·계약 만료)와 FotMob 시즌 지표·시장가는 **이 단계 말고는 갱신하는 곳이 없다** —
수집기는 있었지만 어느 루틴에도 걸려 있지 않아 09-22 이후 3주간 멈춰 있었다(선수 화면이 옛 부상을 그대로 보였다).
```
for t in AVL CHE LIV ATM; do .venv/bin/python scripts/collect_fotmob_players.py --team $t; done
```
- 경기 수집(§2)보다 **먼저** 돈다 — 부상·출전 정지가 그 주 결장 사유(§2-1 가용성)의 입력이다.
- ⚠️ 집계 사이트는 해소된 부상을 늦게 내린다 — 화면이 「기록 모순」(부상 기록 이후 출전)을 따로 띄운다. 덮지 않는다.

## 1. 라운드 확인 (팀 루프: AVL → CHE → LIV)
- `SELECT code, sofascore_id FROM teams` (AVL 40 · CHE 38 · LIV 44).
- 브라우저를 sofascore.com/robots.txt 오리진에 띄우고 `/api/v1/team/<id>/events/last/0`으로
  직전 경기(들) event_id 확보.
- ⭐⭐ **적재 여부는 `matches`로 판정한다 — `player_matches.event_id`로 대조하지 않는다**
  (2026-09-18 신설, **G20이 막는다**):
  ```sql
  SELECT id, event_id FROM matches WHERE team_code=? AND date=?;   -- 행이 있으면 적재됨 → 건너뛴다
  ```
  `matches`에는 `UNIQUE(team_code, date, opponent, competition)`가 있어 **경기 1개 = 1행**이 보장되지만,
  `player_matches.event_id`는 **제공사마다 값이 갈린다**(SofaScore event id / FotMob −matchId).
  ⛔ **실증(2026-09-18)**: event_id로 대조하던 탓에 ATM 08-19 말라가전이 「미적재」로 보여 재수집됐고,
  같은 경기가 **5868012(16명) / 16421055(3명)** 두 event로 쪼개졌다. 두 쪽 선수가 겹치지 않아
  **G13 ⑵ `(player_id, match_id)` 검사를 통과**했다 — 조용히 갈린 것이다.
  ⚠️ 날짜는 현지 킥오프 기준이라 UTC 변환에서 하루 밀릴 수 있다 — `date` 일치가 안 잡히면 ±1일을 확인한다.

## 2. 선수 실측 수집
- 라인업 API로 **출전 선수 전원** → `core.sofascore.js_collect()` 스니펫으로 일괄 수집
  → `parse_collected()` → `player_matches` INSERT (source·confidence 필수).
- ⭐⭐ **경기마다 필수 3종 — 빠지면 G21이 막는다**(2026-10-22 신설 · 경기 데이터 결손 검토: 같은 호출인데 회차마다 범위가 달라
  FotMob 경기별 스탯은 1경기, WS 보유 x는 1경기뿐이었다). ⑴ SofaScore 확장 필드는 `core.sofascore.STAT_FIELDS`(롱볼·크로스·공중·
  ⭐ 실측 운반 `carries_ss`·GK 스위핑 `runs_out`)가 어휘 정본이라 `collect_event.py`가 그대로 받는다 — 옛 행 소급은
  `scripts/backfill_ss_stats.py --team AVL --match N`. ⑵ FotMob 경기별 선수 스탯(상대 박스 터치·라인 브레이킹·파이널서드 패스·PL은 피지컬):
  `.venv/bin/python scripts/load_fotmob_match.py --team AVL --resolve`(페이지 안 fetch · 키는 `collect_fotmob_players.LABELS` 사전).
  ⚠️ FotMob 경기 응답에 **운반(Carries)은 없다**(2026-10-22 확인 · UCL·PL 모두) — 실측 운반은 SofaScore 몫. ⑶ WhoScored 이벤트 JSON을
  `reports/match-watch/data/<날짜>-<팀>-ws-<matchId>.json`으로 보존(§2-2a) → `load_ws_player_extras.py`(수신 귀속·운반 추정). 모멘텀은
  `scripts/load_momentum.py --team AVL --match N --propose`(SofaScore graph · migration 120 · 흐름 3묶음 경계 **제안**).
- ⛔ **`event_id` 부호 규약**: SofaScore 수집은 event id 그대로(양수), **FotMob 수집은 `−matchId`**(음수).
  양수 공간은 SofaScore 전용이다 — FotMob matchId를 양수로 넣으면 경기 동일성이 깨진다(G20 ⑵).
- 45분 미만 교체 출전도 스탯·역할 리포트에는 포함한다. 단 대표 히트맵·시즌 처방 집계는 기존 기준
  (**45분+ · hit_points 15+**)을 통과한 행만 쓴다. 짧은 표본을 0이나 결손으로 바꾸지 않는다.
- 신입 선수는 `players`에 승격(sofascore_id 컬럼) 후 적재.
- ⭐ **신규 선수는 영상·서사 분석 필수** (docs/30 「영상·서사 소스 절차」): 스카우트 리포트
  수집 → player_duties 가설 기록 → 실측 교차검증 → obs 판정. CHE/LIV 포함 전 팀 공통.
- **pos_class 분류 필수**: `core.classify.pos_class(avg_x, avg_y, lineup_pos)` —
  lineup_pos(G/D/M/F)만으로는 포지션-순수 집계가 안 된다 (2026-08-11 방법론 보강).
- **스코어 국면**: 같은 오리진에서 `/api/v1/event/<eid>/incidents`로 득점 시각을 받아
  stats_json에 `phase_lead/level/trail` 분(分)을 기록 — @lead/@trail 분리 집계의 원료.
- ⭐ **국면 분리 그리드 필수**(2026-09-08 신설 · docs/30 「국면 분리 그리드」): WhoScored `matchCentreData.events`를 받아
  출전 선수 전원에 `core.whoscored.phase_cells(events, wsPlayerId)` → `cells_poss/cells_def/map25_poss/map25_def/phase_source`.
  ⛔ 브라우저 JS로 계산하지 않는다 — 이벤트 JSON을 파이썬에 넘긴다(불변규칙 4). 같은 이벤트로 §3의 PPDA·def_x도 낸다.
  ⭐ `load_whoscored.py --apply`는 같은 이벤트의 qualifier로 **세트피스(코너·FK·PK 키커/타깃)**도 `match_set_pieces`에 넣는다(migration 117 · 2026-10-22) —
  축약 전사본(qualifier 없음)이면 0행이라 **scope=full JSON을 `reports/match-watch/data/`에 남긴다**(§2-2a).

## 2-1. ⭐ 서사 수집 — 매 회차 의무 (2026-08-12 신설, 사용자 지시)

**실측만 모으면 절반이다.** 히트맵·스탯이 담는 것은 요구역할의 **36%**뿐이고(obs#121),
관계·타이밍·온더볼은 영상·서사에서만 온다. 정본 규칙은 **docs/30 「정기 수집 규칙」**.

- **대상**: ⓐ 그 라운드 **45분+ 출전 선수 전원**(신규만이 아니다) ⓑ **감독 3인**.
- ⭐ **`reports/match-watch/notes/`에 그 경기 메모(사용자 관전·확인 요청)가 있으면 먼저 읽고**, 가설은 실측으로 판정하고 질문은 리포트에서 답을 닫는다(못 찾으면 「미확인 + 훑은 출처」).
- **소스 4종을 매 회차 확인**하고, 빠뜨린 종류는 리포트에 **"미수행 + 사유"** 를 적는다:
  **유튜브 전술 분석** · **전술 블로그**(TFA·BTL·Spielverlagerung·Coaches' Voice) ·
  **기사**(클럽 전담 기자) · **본인 발언**(기자회견·인터뷰 — 1차 자료라 가장 세다).
- ⭐ **AVL 회차는 UTV | Aston Villa Fan Channel(`@UTVFANCHANNEL`)·The Villans(`@TheViIIans`)·1874 : The Aston Villa Channel(`@The1874Podcast`, 토크/팟캐스트 — 기자 출연분은 1차 발언 원출처) 세 채널을(Jacob Horsfall은 2026-10-29 제외 — 채널 404)
  항상 포함한다**(2026-09-07 사용자 지시, 정본 docs/30 「AVL 필수 채널 4곳」). 최신 목록을 조회하고
  해당 경기·선수 영상은 전사(`scripts/yt_transcript.py` 또는 봇 차단 시 `scripts/yt_transcript_json3.py`)까지 확보한다.
  ⛔ 브라우저로 자막을 잡을 때 **소리는 필요 없다 — 항상 뮤트**(플레이어 mute()+자동재생 끄기 → 포착 즉시 정지 → 탭 닫기 · 절차는 json3 스크립트 머리말 · 2026-10-20 사용자 지시).
  ⭐⭐ **경기 사이의 분석 영상은 「채널 스윕」이 맡는다**(2026-10-20 사용자 지시 · 10-20 대조에서 UTV 최근 30편 중 16편 미수집):
  월요일 주간 회차(예약 `match-watch-weekly`)가 세 채널의 지난 7일 업로드 중 **분석 영상**(전술·선수·데이터·영입 평가)을
  경기와 무관하게 전사·요약한다 — 프리뷰·Q&A·잡담은 건너뛰고 건수만 보고. 절차 정본은 그 예약 프롬프트의 「채널 스윕」 절.
- ⭐⭐ **AVL 회차는 Jacob Tanswell(The Athletic 빌라 담당)을 반드시 조회한다**(2026-09-13 사용자 지시, 정본 docs/30 「AVL 필수 기자 1인」).
  **X `@J_Tanswell` 최근 트윗부터** 훑을 것 — 회견 직후 **에메리 발언 verbatim**(교체·명단 제외 사유)이 기사보다 먼저, 더 상세히 올라온다.
  실증(09-12 포레스트전): 잭슨 HT 교체가 주심 경고에 따른 강제였다는 것, 아브라함의 비침투 때문에 윙어를 동반 투입했다는 것,
  하우드-벨리스 제외가 PL 명단 인원 제한이었다는 것 — **셋 다 Tanswell X에만** 있었다. 건너뛰면 리포트에 「미수행 + 사유」를 남긴다.
- ⭐⭐ **다국어로 훑는다**(불변규칙 10 · 정본 docs/30 「다국어 검색 규칙」). 영어로 끝내지 않는다:
  ⑴ **선수** — 모국어 + 거쳐온 리그의 언어. ⑵ **감독** — 모국어 + 이전 부임국 언어
  (에메리=**스페인어**, 알론소=**스페인어·독일어**(레버쿠젠), 이라올라=**스페인어**).
  ⑶ **상대팀 관점** — 상대국 매체가 우리 팀 구조를 더 정확히 서술하는 경우가 많다.
  현지 전술 매체를 우선하라: 獨 `spielverlagerung.de` · 伊 `assoanalisti.it` · 브라질 `Trivela`.
  ⚠️ 자국 매체의 우호 편향 보정 — **형용사보다 구체 행동 서술**을 채택한다.
- **서브에이전트에 위임한다**(팀당 1개 병렬). 프롬프트에 반드시:
  ① 오늘 날짜 ② 읽기·검색 전용(DB 쓰기·git 금지) ③ **DB 선조회 먼저**(이미 아는 것 반복 금지)
  ④ **발행일·체제 검증**(에메리=비야레알/아스날 · 알론소=레버쿠젠 · 이라올라=본머스/라요 자료가
     대량으로 돈다 — 현 팀 결론처럼 쓰면 안 된다) ⑤ **조회하지 않은 것을 쓰지 마라**
     (근거 없는 'PlayStyles 트릭스터' 허위 기재 사고 전례) ⑥ 영상은 채널·제목·**게시일**·URL 필수이고
     내용을 직접 못 봤으면 **"설명·자막·요약 기사 기준"** 명기.
- **산출**: 선수 → `player_duties` · 감독 → `manager_profiles`(11축) · 판정/충돌 → `observations`.
  게임 설정 함의가 나오면 `team_tactic_setups`·처방에 반영(단 **커널 Δ 산출 전 처방 변경 금지**).
- ⚠️ **위치 주장은 실측이 이긴다.** 서사가 실측과 어긋나면 충돌을 기록하고 실측을 채택한다.
- ⭐⭐ **전사를 확보했으면 그 회차에 요약까지 쓴다**(2026-09-15 신설, 사용자 지시 「UTV·The Villans 주요 내용을 우리 페이지에서 보게」):
  전사 수집 후 `python3 scripts/index_transcripts.py`를 돌려 `match_videos`에 메타·경기 귀속을 채우고,
  ⭐ 종류·경기 귀속을 **사람이 고칠 때는 DB가 아니라 `reports/transcripts/_video_overrides.json`**(`{id: {kind?, report_id?(null=떼기), why, date}}`)에 적는다 — 색인이 규칙보다 이 파일을 우선한다(10-28 · DB에서 고친 kind는 다음 색인에 지워졌다).
  그 경기 영상은 **`summary`(3~5문장)와 `key_points`(줄바꿈 구분)를 직접 작성**한다 — 경기 화면 「이 경기 영상 분석」 패널이 그걸 읽는다.
  ⛔ **인용은 원문 「…」 + 한국어 번역 병기**(불변규칙 11)이고, 전사 기반이므로 confidence에 **auto-caption**을 명기한다.
  ⛔ **하프 표기는 전반/후반/하프타임** — 제공사 코드 1H/2H·HT를 문장에 쓰지 않는다(2026-10-26 사용자 「1H 2H가 뭐야?」 · G41이 DB 전 열·match-watch md를 막는다 · 변환은 `core.half_terms.conv()`/`conv_md()`).
  ⛔ **높이·폭은 숫자로, 라벨을 붙여 싣는다**(2026-11-01 사용자 「높이나 폭을 숫자로 보여주는건 좋은디 앞으로도 수집해줘」 · **G43**이 막는다 · 정본 `core/report_numbers.py`) — 좌표 괄호 앞에 「WS 볼 소유 평균 위치(앞뒤, 좌우 · 0~100 · 좌우 0 = 빌라 오른쪽)」·「SS 평균 위치」처럼 무엇의 좌표인지 적고, 보유 요약(`tac_possession`/`key_points`)에 1개 이상 둔다. 수비 높이는 「수비 액션 평균 높이(def_x)」, 좌표 약칭은 「이름(약칭)」 — 「높이(ax)」·「오른쪽 기준 폭(ay)」·「왼쪽 기준 폭(툴x)」·「볼 소유 평균 높이(poss_x)」 등(표 정본 `core.report_numbers.NAMES`)으로 쓴다 — DB 텍스트는 `core.report_numbers.conv()`, md는 `conv_md()`로 바꿔 넣는다(G43이 리포트 표 5개 텍스트 전 열과 match-watch md를 검사). 패스 연결은 「A→B N회」. SofaScore가 평균 위치를 안 주는 경기는 confidence에 「평균 위치 미제공」.
  ⚠️ 인물명은 실측과 교차검증한다(docs/30 오인식 대조표 — 「Matty Cash ↔ Maatsen」이 실제로 재발했다).
  ⛔⛔ **「핵심 몇 편만」 요약하고 나머지를 백로그로 넘기지 않는다**(2026-10-20 사용자 지시 「전사 수집 완료되면 바로 요약 생성하도록」 —
  뉴캐슬전 40편 중 5편만 요약돼 화면이 「미작성」으로 덮였다). 순서: 전사 → `index_transcripts.py` → **새로 귀속된 전 편**
  요약(10편 안팎 묶음으로 서브에이전트에 나눠 JSON 작성 → 메인이 검수) → `write_video_summary.py` → ship.
  **G17이 막는다** — `match_videos.id > 342`(2026-10-20 이후 색인분) 중 경기 귀속 + 전사 있음 + 요약 없음이 1편이라도 있으면 실패.
  내용이 없는 영상(하이라이트·잡담)도 「핵심 없음」 한 줄 요약 + `{"axis":"none"}`으로 닫는다 — 비워 두지 않는다.
- ⭐⭐ **회차 마무리에 반영 판정을 닫는다**(2026-09-14 신설, **G16이 막는다**):
  실측·처방 갱신이 끝나면 `python3 scripts/refresh_duty_applied.py`를 돌리고,
  남은 `CONFLICT`를 **그 회차에 판정한다**(`APPLIED`/`HELD`/`REJECTED` + 사유).
  ⛔ `HELD`는 **재판정 조건**을 반드시 적는다 — 조건 없는 유지는 사실상 방치다.
  판정 기준 5단계(스쿼드 밖 → 층 → 표본 → 기하 → 커널 Δ)는 docs/30 「영상·서사 소스 절차」 6단계가 정본.
- ⭐⭐⭐ **요약을 쓴 영상은 같은 회차에 「구현 주장」까지 행으로 남긴다**
  (2026-09-15 신설, 사용자 승인 「요약 규약도 바꿔줘」. 정본 docs/30 **8단계** · **G17이 막는다**):
  ```bash
  .venv/bin/python scripts/write_video_summary.py /tmp/batch.json   # summary+key_points+impl_claims 동시
  ```
  JSON에 `impl_claims`를 넣는다 — `axis`(role/focus/team_axis/instruction/limit/**none**) ·
  대상(`player`/`team_code` + `role_id`·`focus`·`field`·`value`) · `quote`(원문+번역) ·
  `verdict`(APPLIED/HELD/REJECTED/PENDING/NA) · `verdict_note`.
  ⛔ **주장이 없는 영상도 `{"axis":"none"}` 한 행을 넣는다** — 안 넣으면 「주장 없음」과 「미작성」이 구분되지 않는다.
  ⭐⭐ **PENDING(판정 대기)은 판정 쟁점에 묶어야 들어간다**(2026-10-21 · migration 114 · 사용자 「판정대기는 언제 판정완료되는거야?」 — 산문 조건만 두면 아무도 닫지 않아 165건이 쌓였다). `python3 scripts/claim_issues.py`로 열린 쟁점을 보고 같은 판정 조건이면 `"issue_id": N`, 새 조건이면 `"issue": {…}`(트리거 `matches`·`player_starts`·`date`). 트리거가 차면 `claim_issues.py --due`에 뜨고 `--close <id> --verdict … --note "실측"`로 **묶인 주장이 한 번에 닫힌다**. 찬 뒤 7일 넘게 열려 있으면 G39가 막는다 — **회차 마무리에 `--due`를 반드시 돈다**. ⭐ **HELD(화면 「유지」)도 감시 쟁점에 묶는다**(migration 115 · 사용자 「보류 판정도 이후에 업데이트 되는거야?」) — HELD 주장은 열린 감시 쟁점의 `issue_id` 또는 `issue` spec(트리거 = 재판정 조건)이 필수이고, 트리거가 차면 「재판정할 차례」로 다시 뜬다.
  ⛔⛔ **team_axis·instruction·limit 주장은 `field_kr`·`value_kr`(한국어) 필수**(2026-10-20 · migration 112 · 불변규칙 11 —
  영어 자유 문구 `defensive_shape_first_half: wide mids drop back six`가 화면에 그대로 찍혔다). 없으면 `write_video_summary.py`가
  적재를 거부하고 G17이 「한국어 결손」으로 막는다. 선수 이름은 `players.name_kr`. 영어 `field`·`value`는 원문으로 그대로 둔다(화면 툴팁).
  ⛔ `role_id`·`focus`는 **우리 어휘만**(G17이 `game_roles`·`game_role_focus`와 대조한다).
  ⭐ **주장을 넣기 전에 docs/30 7단계 「축별 결정권 표」를 먼저 본다** — Δ>.05 구간의 역할 주장은
  넣자마자 `REJECTED`가 되고(실측 우선 구간), **Δ≤.05 구간에서는 영상이 tie-break 권한을 갖는다**.
  압박·마킹·국면전환·**팀 설정 3축**은 실측이 값을 갖지 않으므로 **영상이 1차 소스**다.
- ⭐⭐ **Δ≤.05는 「실측 무결정」으로 명시한다**(2026-09-15 신설, obs#763. 처방 184행 중 **46%가 이 구간**):
  커널 1·2위 격차가 .05 이하면 처방 `rationale`에 **「실측 무결정 Δ0.0xx」와 2위 후보를 함께 적고**,
  영상·회견 근거가 있으면 그것이 판정한다. ⛔ **1위를 조용히 채택하지 않는다** — EA 노이즈를 확정으로 승격시키는 것이다.

## 2-1a. ⭐⭐ 경기 후 3일 추적 — 매 경기 의무 (2026-08-23 신설, 사용자 지시)

**경기 당일 한 번 훑는 것으로는 전술 분석을 구조적으로 놓친다.** 유튜브 전술 분석·전술 블로그·
스카우팅 리포트는 **경기 당일이 아니라 D+1~D+3에 게시된다**(당일에 나오는 것은 하이라이트와
리포트 기사뿐이다). 즉 수집 회차를 경기 직후 한 번으로 끝내면 §2-1의 4종 중 **가장 밀도 높은 두 종을
항상 빈손으로 넘긴다.**

- **기간**: 경기일 기준 **D+1 · D+2 · D+3 — 최소 3일**. 3일을 채우기 전에 닫지 않는다.
- **범위**: **그 경기 한정**이다. 시즌 전반 서사가 아니라 **이 경기에서 무엇을 했는가**를 다룬 자료만
  이 추적의 대상이다(시즌 축은 §2-1이 담당한다).
- **대상**: 그 경기 **45분+ 출전 선수**와 **양 팀 감독**. ⭐ **상대팀 관점 자료를 반드시 포함**한다 —
  상대 팬·분석 채널이 우리 팀의 구조적 약점을 더 정확히 서술하는 경우가 많다.
- **소스**: §2-1의 4종을 그대로 쓰되 **유튜브 전술 분석과 전술 블로그에 가중치를 둔다**(이 둘이 지연 게시된다).
  다국어 규칙(불변규칙 10)·발행일 검증·「채널·제목·게시일·URL + 직접 시청/자막/요약 중 무엇인지」 명기는 동일하다.
- ⭐⭐ **감독 경기 후 기자회견(양 팀)은 별도 검색 대상이다 — D+1~D+3 전술 분석과 묶어 지나치지 말 것**
  (2026-09-02 신설, 사용자 지시). 하이라이트·요약 기사에 요약 인용된 한두 문장으로 끝내지 말고,
  **원문 전체(가능하면 회견 전사)에서 선수 평가·전술적 의도가 담긴 대목을 찾는다** — 특정 선수의
  선발·기용·서열에 대한 코멘트, 부상·적응·경쟁 구도 언급, 전술 설계 자체 평가(성공/실패 자체 진단) 등.
  **원문을 인용할 때는 반드시 한국어 번역을 함께 적는다**(원문 「…」 바로 뒤 괄호로 번역).
  단문 하나만 보고 판단하지 말 것 — 같은 회견 안에서도 다른 대목(예: 전체 방향성 발언)과
  묶어 읽어야 오독하지 않는다(2026-09-02 아브라함/바클리 건에서 확인: 검색 요약본이 원문을
  다른 어조로 재구성한 사례가 있었다 — WebFetch로 1차 소스를 직접 재확인할 것).
- ⭐⭐ **경기 전 기자회견(양 팀 사전 회견)도 매 경기 수집한다**(2026-12-06 사용자 지시 「경기 수집할 때 경기전 컨퍼런스 인터뷰도 항상 수집해줘」).
  경기 후 회견과 **같은 기준**이다 — 요약 기사 한두 줄로 끝내지 않고 원문 전체(빌라 공식 「prematch」 뉴스 · 클럽 채널 영상 전사 ·
  BBC/Sky 회견 기사 · Jacob Tanswell verbatim)에서 ⑴ 선발·로테이션 예고 ⑵ 부상·복귀·컨디션 ⑶ 상대 분석·전술 의도
  ⑷ 직전 경기 진단(직전 경기 리포트에도 반영) 대목을 찾아 **원문 「…」+한국어 번역**으로 리포트 `## 경기 전 회견` 절에 적는다.
  ⭐ 사전 회견은 **경기 1~2일 전에 나온다** — 수집 회차(경기 다음 날)에서는 이미 지난 자료이니 **경기일 기준 −2일 이후** 게시물을 찾는다.
  예고(「X는 선발 예정」)는 실제 선발과 대조해 리포트에 일치/불일치로 남긴다. 상대 감독 사전 회견도 같다. 없으면 시도한 검색어·언어를 적는다.
- **실행 방법**: 수집 회차를 닫을 때 **D+1·D+2·D+3 후속 실행을 직접 예약**한다
  (`mcp__scheduled-tasks__create_scheduled_task`, `fireAt` 1회성 3건). ⛔ **G34가 막는다**(2026-10-12 — 주간 실행이 3경기 예약을 빠뜨린 사고):
  초안 리포트의 남은 D+N마다 「## D+N 추적」 절이나, **리포트 파일명과 「D+N」을 함께 담은** 예약 프롬프트가 있어야 커밋된다. 프롬프트는 자기완결형이어야 하고
  **경기 식별값(날짜·상대·FotMob/WhoScored matchId)과 리포트 파일 경로**를 반드시 담는다 —
  후속 세션은 이 대화를 기억하지 못한다.
- **산출 위치**: 같은 리포트 파일에 **`## D+N 추적 (YYYY-MM-DD)` 절을 추가**한다. **덮어쓰지 않는다.**
  선수 서사는 `player_duties`의 해당 행에 **추가**하고, 판정·충돌은 `observations`에 남긴다.
- ⚠️ **「0건」도 유효한 결과다.** 새 자료가 없으면 **어떤 검색어를 어느 언어로 시도했는지**를 적는다 —
  다음 회차가 같은 검색을 반복하지 않는다.
- ⚠️ **뒤늦게 나온 분석이 당일 판정을 뒤집을 수 있다.** 뒤집히면 당일 절을 **수정하지 말고**
  D+N 절에 「당일 판정 정정」으로 적고 `observations`에 정정 obs를 만든다(불변규칙 2·3).

## 2-2. ⭐ 경기별 심층 리포트 — 매 경기 의무

수집한 경기마다 [`reports/match-watch/TEMPLATE.md`](../../../reports/match-watch/TEMPLATE.md)를 복사해
`reports/match-watch/YYYY-MM-DD-TEAM-opponent.md`를 만들고, 같은 내용을
`match_reports` + `match_player_reports`에 구조화한다. **리포트가 없으면 그 경기 수집은 미완료다.**

⭐⭐ **리포트는 「데이터 나열」이 아니라 「경기 해설」이다**(2026-12-08 사용자 지시 「감독의 의도 전술적 특징, 경기의 흐름,
득점 상황, 실점 상황, 전술의 변화 등을 내게 해설해주는 방식으로 … 최종적으로는 이러한 해설을 바탕으로 게임상에서 어떻게
구현해야하는지 왜 이렇게 해야하는지 까지 결론」). 절 구성 정본은 TEMPLATE.md다:

0. 한눈에 — 한 문장 · 결정적 장면 3개 · 게임 구현 결론 한 줄.
1. 두 감독의 의도 — 사전 회견·선발에서 읽은 **양 팀** 계획, 예고 ↔ 실제.
2. 두 팀의 구조 — 국면(점유·비점유·전환·세트피스)마다 빌라 · 상대 · **누가 이겼나**를 나란히.
3. 경기 흐름 — 구간별 이야기 + 그 구간의 양 팀 지표(`match_phase_metrics` side v/o).
4. 득점 장면 해설 — 시작 → 전개 → 결정적 순간 → 왜 들어갔나(설계인가 · 상대 실수인가).
5. 실점 장면 해설 — 상대가 노린 것 → 끊긴 곳 → 빠진 것 → 구조 문제인가 개인 실수인가.
6. 전술 변화 — 수와 응수(누가 언제 무엇을 바꿨고 상대가 어떻게 받았나 · 전후 효과).
7. 핵심 맞대결 — 빌라 선수 vs 상대 선수를 같은 지표로.
8. 선수 — **빌라 전원 + 상대 전원**(`match_player_reports` · `match_opp_players`). 미수집 값은 `미수집`(0으로 만들지 않는다).
9. 게임 구현 결론 — **어떻게**(경기 전용 팀 설정 · 선발 11 역할·포커스) + **왜**(앞 절의 어느 장면·지표 때문인지 한 줄씩 잇는다).
   판정은 `유지 / 추가 관찰 / 시험 프리셋 / 정본 변경` 중 하나. 단일 경기·커널 Δ≤.05는 정본 처방 변경 근거로 쓰지 않는다.
   ⭐⭐ **「이 스탯/역할/설정이 무엇을 한다」를 근거로 쓸 때는 등급을 밝힌다**(불변규칙 12) —
   정본은 `game_system_changes`(웹: 게임 시스템 → 시스템 분석)와 docs/22 §2.1이고, **기각된 통설은 쓰지 않는다.**
   ⚠️ FC26 사실을 FC27 판정에 전용하면 그렇다고 적는다 — EA가 실제로 바꾼 전례가 있다
   (FC27에서 핑드 패스·티키타카의 **리시버 트랩 오차 감소가 제거**됐다 ⇒ 「패서를 좋게 만들어 리시버를 덮는」 처방은 폐기).
   또한 **그 경기만 재현하는** `match_game_setups` 1행과 `match_player_prescriptions` 선발 11행을 만든다.
   팀 포메이션·빌드업·수비 접근·라인 높이와 각 선수의 위치·역할·포커스·단일 경기 fit을 기록한다.
   `match_only=1`이며 시즌 `team_tactic_setups`·`prescriptions`·`slot_canon_roles`를 덮어쓰지 않는다.
10. 근거·출처·한계 — 끝으로 모은다(SofaScore 엔드포인트 · 영상/전술 글/기사/감독 발언 URL · 미수행 사유).

쓰는 법: 각 절은 **이야기 → 그걸 증명하는 숫자** 순서다(숫자만 있는 문단 금지). 그림이 말을 줄이면 그림을 쓴다 —
**대화에서 경기를 설명할 때는 위젯**(형태 도식 · 구간 흐름 그래프 · 5×5 히트맵 · 장면 도식)을, 리포트에는 같은 내용을 표·도식 텍스트로 남긴다.
영상 장면은 「채널 · 분초」로 가리킨다. 사용자에게 경기를 보고할 때도 이 순서(한눈에 → 의도 → 구조 → 흐름 → 득점·실점 → 변화 → 결론)로 말한다.

`match_reports.status='complete'`는 위 필수 섹션, 수집 선수 전원의 `match_player_reports`, 경기 전용 팀 설정과
선발 11명 역할·포커스가 모두 있을 때만 쓴다.
초안은 `draft`로 둔다. **`경기 분석` 메뉴는 초안도 노출하되 `[초안]` 표시와 배지로 구분한다**
(2026-08-16 사용자 결정 — 그 전에는 완료본만 노출했다). 초안은 "원천 수치·출전 선수는 실제 수집분이지만
**경기 전용 프리셋이 없는** 경기"라는 뜻이고, 화면이 그 사유를 함께 안내한다.
⚠️ 자료가 얕다고 `complete`로 올리지 말 것 — 단일 경기 fit 없이 역할을 채우면 과대 표시가 된다.
G12가 누락·원문 경로·UI 연결을 검사한다(초안도 선수 행이 0이면 실패).

### 2-2a. ⭐ 경기 분석 화면용 정형 축 — 요약·구간 흐름·가설 판정 (2026-10-20 · migration 109 · G37)

사용자 지시 「경기 흐름·선수 포인트·관전 메모 가설 판정·부상을 경기 분석에서 **항상** 제공」. 리포트 원문에만 두면
화면에 안 나온다 — 같은 회차에 DB 행으로 올린다(부상은 `collect_fotmob_players.py`의 `player_status`를 export가 붙이므로 따로 할 일 없음).
1. **구간 지표**: WhoScored matchCentreData를 JSON으로 받아 두고
   `.venv/bin/python scripts/match_phase_metrics.py --report N --events <json> --team-id <우리> --opp-id <상대> --cuts <득점·교체 분>`.
   ⭐ 그 `<json>`은 **`reports/match-watch/data/<날짜>-<팀>-ws-<matchId>.json`으로 저장소에 남긴다**(2026-10-22 실증 — 바이킹전 D+1이 브라우저에서
   축약 전사만 하고 파일을 안 남겨 GK 배급 비중(`gk_long_share`)을 뒤에 계산할 수 없었다 · 상대 선수 이름은 들어 있어도 좌표·타입이 원료라 보존).
   계산은 `core.whoscored.segment_metrics`(def_x·PPDA·자기 진영 패스 성공률·**GK 롱패스 비중 `gk_long_share`**, 양 팀)만 쓴다 —
   GK는 matchCentreData `home/away.players`로 알아내므로 events 배열만 넘기면 스크립트가 멈춘다(2026-10-22 · G37 ⑹이 AVL 리포트 ≥10-22에 side='v' 1행을 요구).
   WS JSON을 못 받은 경기는 SofaScore `/event/<eid>/player/<pid>/statistics`(totalLongBalls/totalPass · 브라우저 same-origin fetch)로 경기 전체 1행을 `phase_metrics`로 넣고 출처에 적는다.
   그 밖에 경기마다 대상이 다른 지표는 아래 JSON의 `phase_metrics`로 넣는다(지표 목록 정본 `core.whoscored.PHASE_METRICS`).
2. **요약·가설 판정**: 리포트 「요약」 불릿과 「사용자 의견 대조표」를 JSON 한 장으로 만들어
   `.venv/bin/python scripts/load_match_extras.py --json <file> --dry-run` → 실제 적재. 형식은 스크립트 머리 주석.
   판정 값: match(일치) · partial(부분 일치) · mismatch(불일치) · undecided(판정 불가) · pending(D+N 대기).
2b. **전술 분석 4칸**(migration 111): 같은 JSON에 `"tactics"`(tac_possession·tac_defense·tac_transition 불릿 · strengths·weaknesses 배열 ·
   opp_disruption · impl_verdict = 유지|추가 관찰|시험 프리셋|정본 변경 · recheck_items 배열) · `"changes"`(경기 중 변화 단계 seq·minute·minute_to·title·detail) ·
   `"prescriptions"`(선발 pos_label별 fit_delta·alt_role = 커널 1·2위 격차와 2위 후보)를 넣는다. ⛔ 리포트 산문을 화면이 자르지 않는다 — 처음부터 나눠 적는다.
3. **D+N 재판정은 새 행이다** — 「당일 판정 정정」을 적을 때 같은 JSON의 `corrections`에 `{"seq", "round": "D2", …}`로 넣으면
   스크립트가 원래 행을 `supersedes_id`로 잇는다(원래 행은 고치지 않는다 · 불변규칙 2). 요약(`key_points`)은 현재 판정 기준으로 갱신한다.
- **게이트 G37**: 관전 메모가 있는 경기는 판정 ≥1행, report_date ≥ 2026-10-14인 **아스톤 빌라·첼시** 리포트는 요약 + 구간 지표 ≥1행 + 전술 4칸(3단·결론·변화 단계·선발 fit_delta)이 없으면 커밋이 막힌다(2026-10-20 사용자 결정 — CHE·ATM·LIV 수집 잠정 보류 · ⭐ 2026-11-04 사용자 지시 「첼시쪽 경기만 수집해서 전술 분석하고 게임 구현 진행 아스톤 빌라처럼」으로 **CHE만 해제** · `G37_TEAMS = ("AVL", "CHE")` · ATM·LIV는 계속 보류). G8+(opt 선발 정본 정합)·선발 자동 산출도 2026-11-04부터 AVL·CHE(범위 정본 `core.opt_starters.TEAMS` · CHE 시즌 정본 optimal 4-2-3-1 Wide). ⛔ 단 **첼시 정기 수집은 하지 않는다**(사용자 「첼시 정기 수집은 하지 않고 정본 후보는 반영」 · 예약 `match-watch-weekly`는 빌라만).

## 2-3. ⭐⭐ 상대 팀도 같은 수준으로 — 매 경기 의무 (2026-12-08 사용자 지시 · migration 141 · G45)

사용자 지시 「상대편 팀에 대한 지표와 데이터, 영상분석을 동일한 수준으로 수집해서 함께 비교해줘 빌라것만 보니 경기 분석이 반쪽인것같아」.
적용: 팰리스전(12-05)부터 · 지난 경기 소급 없음(사용자 결정). G45가 AVL 리포트 report_date ≥ 2026-12-08을 막는다.

| 축 | 빌라 | 상대 — 같은 호출로 |
|---|---|---|
| 선수 실측 | `collect_event.py <eid> <우리 side>` → player_matches | `collect_event.py <eid> <상대 side> --out /tmp/opp.json` → `load_opp_players.py --report N --json /tmp/opp.json` |
| FotMob 선수 스탯 | `load_fotmob_match.py` | 같은 응답의 상대 쪽 → `load_match_extras.py` `"opp_players": [{"sofascore_id", "fotmob": {..}}]` |
| 팀 합계 | `team_match_stats` *_v | *_o 전부 — ⭐ `cross_att_o`·`cross_acc_o`·`duelpct_o`(141 신설)까지 |
| 구간 지표 | `match_phase_metrics` side v | side o(이미 양쪽) |
| 전술 4칸 | `"tactics"` | `"opp_tactics"`(opp_tac_possession·opp_tac_defense·opp_tac_transition·opp_strengths·opp_weaknesses) |
| 선수 분석 | `match_player_reports` | `"opp_players"` tactical_role·analysis |
| 영상 | 필수 3채널 전수 | ⭐ **상대 필수 채널 3곳**을 경기마다 고른다(그 클럽 팬 채널 2 + 전술 분석 1 · 없으면 현지어 매체) — 경기일 이후 업로드 **전수**(제목으로 거르지 않음) · `match_videos.side='o'`(빌라 채널 'v' · 방송·리그 'n') · 고른 채널과 이유를 리포트 §10에 적는다 |
| 회견 | 사전·사후 원문 | 같은 깊이(요약 기사 한두 줄로 끝내지 않는다) · 상대 모국어 매체(불변규칙 10) |

- ⛔ 상대 선수는 `players`에 넣지 않는다(팀 축 혼합 금지 · 불변규칙 7) — SofaScore id로 `match_opp_players`에만.
- ⛔ 비교는 **같은 출처·같은 정의**끼리만 한다(SofaScore 대 SofaScore · WS 대 WS).
- 리포트 §2·§3·§7은 양 팀 나란히 쓴다(TEMPLATE.md).

## 2-4. ⭐⭐ 경기 해설 캐러셀 — 종결 회차(D+4)가 만든다 (2026-12-08 사용자 지시 · G46)

사용자 지시: 「이 내용을 좀더 시각화하거나 인스타그램 피드 같은걸로 사람들에게 잘 전달하기 위한 컨텐츠」 ·
「PSG전부터 경기마다 자동으로」 · 「게임 구현 시 선수들의 역할과 왜 그렇게 설정했는지」 · 「히트맵이나 패스맵도 … 그 데이터를 해설」 ·
「기본적인 템플릿이나 구성은 가져가더라도 해당 경기마다 좀 더 보완하거나 제공할 컨텐츠가 있다면 경기에 맞게 제공」.

| 단계 | 명령 · 할 일 |
|---|---|
| ① 뼈대 | `python3 scripts/social_cards.py --report <id> --scaffold` → `reports/match-watch/social/<리포트 파일명>/content.json` |
| ② 채우기 | TODO 전부 — 해설 문장은 §2-2 경기 해설 최종본에서 줄여 쓴다(숫자는 리포트·DB와 같아야 한다) |
| ③ 렌더 | `python3 scripts/social_cards.py --report <id>` → 카드 PNG · 형태/흐름 애니(GIF·MP4) · 릴스 · gallery.html · caption.md |
| ④ 확인 | 카드를 한 장씩 넘기며 넘침·겹침을 본다 — 사이트 경기 분석 화면 「경기 해설 캐러셀」(launch.json `site-nocache` · 인스타식 뷰어 `site/assets/ig-carousel.js`) |
| ⑤ 영문판 | `content.en.json`을 한국어판에서 추려 쓰고 `python3 scripts/social_cards.py --report <id> --lang en` → `<리포트 파일명>/en/`(카드 PNG · 릴스 · caption.md) — 아래 「영문판」 |
| ⓪ 빠른판(D+1) | ⭐ **경기 다음 날 수집 회차가 먼저 만든다**(2026-12-08 사용자 「계정 키우기 1번 진행」 — 관심은 경기 뒤 하루이틀이 가장 높다). `content.quick.en.json`(영문 **8장 이하** · 표지 · 한눈에 · 실점 · 전술 변화(형태) · 득점 · FC27 설정 · 선수 역할 그림(`pitch_only`) · 프리셋) → `python3 scripts/social_cards.py --report <id> --quick` → `<리포트 파일명>/quick/`(카드 · 릴스 · caption.md). 인터뷰·경기 특화·선수 「왜」는 요구하지 않는다(D+4 심층판 몫). 카드 머리에 심층판 번호(「6 ·」)를 붙이지 않고 표지 「Swipe →」는 빠른판 카드만 · 캡션 끝에 「Full breakdown later this week」. 예시: 팰리스전 `content.quick.en.json` |
| ⓪-b 나눠 올리기 | ⭐ **영문 인스타는 경기당 2~3개 · 하루 1개**(2026-12-09 v2 — 계정 정지 뒤) — 아래 「인스타 나눠 올리기」. ⑤ 영문판(20장 한 게시물)은 만들지 않는다 |
| ⑥ 게시 | ⛔⛔ **게시는 사용자가 직접 한다**(휴대폰 앱 권장 · 2026-12-09 — 앱 안 브라우저 자동 게시 직후 계정 정지 · 재발 시 영구 비활성화 위험). 예약 회차·대화 세션 모두 브라우저로 올리지 않는다 — 렌더까지 하고 종료 보고에 「인스타 게시 대기: 파일 · 캡션 · **올릴 날짜 제안**(하루 1개)」 |

- **숫자는 스크립트가 채운다**: 선수 역할(경기 처방 ↔ 시즌 슬롯 정본 · 판정 같음/무결정/다름) · 흐름 그래프(구간 수비 높이) · 팀 히트맵·패스맵(전반/후반 · WhoScored JSON → `core.whoscored.team_touch_cells`·`pass_network`).
- **세션이 쓰는 것**: 모든 카드의 제목·해설 · 선수별 「왜」(경기 처방에 있는 선수 **전원** — 정본 근거 + 이 경기 장면·숫자) · 히트맵/패스맵 해설 notes · 팀 설정 rows(무엇을 왜 · 근거 등급) · 교체/전환 프리셋.
- ⛔ 렌더 거부 조건(구조로 막는다): TODO 잔존 · 「왜」가 빈 선수 · `roles_auto` 카드 없음 · **경기 특화 카드(`match_special` + `special_why`) 0장** · **인터뷰 카드(`quote`) 0장 · 인물이 people.json에 없음 · 인용에 번역(ko)·원문(orig) 중 하나 없음**.
- ⭐ **인터뷰 카드**(2026-12-08 사용자 지시 「인터뷰 전문 내용들을 실제 감독 얼굴등을 일러스트처럼 넣어서 좀더 몰입」): `{"type":"quote","person":"emery","kicker","when","auto_caption","quotes":[{"ko","orig"}],"ctx","src"}`.
  양 팀 감독(필요하면 선수) 경기 전·후 발언을 그 장면 카드 바로 뒤에 둔다(예: 실점 카드 뒤 감독의 첫 반응 · 득점 뒤 상대 감독의 눈). `ctx`는 말과 장면·숫자를 잇는 한 줄.
  인물 얼굴(2026-12-08 사용자 「실제 사진을 사용하거나 해서」): **재사용이 허락된 사진(Wikimedia Commons CC BY·CC BY-SA)**을 `scripts/social/stylize_photo.py`로 일러스트풍 가공해
  `scripts/social/photos/<id>.jpg` + people.json `photo`·`photo_credit`(촬영자·라이선스 — 카드에 표기 · 없으면 렌더 거부)·`photo_source`·`photo_crop`. 보도·구단 사진은 쓰지 않는다.
  ⭐ 내려받기는 **상시 허락**(2026-12-08 사용자 「내려받기는 허락없이 항상 허락으로」) — 범위: Wikimedia Commons의 재사용 허락(CC BY·CC BY-SA·퍼블릭 도메인) 인물 사진을 캐러셀 얼굴용으로. 묻지 말고 받아 가공하고, 받은 파일(파일명·촬영자·라이선스)을 종료 보고에 적는다. 그 밖의 내려받기(다른 사이트·실행 파일 등)는 여기 해당하지 않는다.
  자유 사진이 없는 인물(예: 프랑크)은 그림 그대로. 현재 사진: 에메리·음바예. 릴스에서는 인터뷰 카드가 5초(읽을 시간).
- ⭐ **경기 특화 카드는 매 경기 다르다** — 기본 구성(표지 → 한눈에 → 계획 → 실점 → 히트맵·패스맵 양 팀 → 전술 변화 → 흐름 → 전후 → 득점 → 팀 설정 → 선수 역할 → 프리셋 → 다음 경기)을 복사만 하지 말고,
  이 경기만의 이야기를 1장 이상 더한다. 예: 결정적 교체(팰리스전 「교체 3명 = 3골」) · 상대 스타 선수 대응 · 신입·복귀 선수 · 세트피스 루틴 · 감독 회견 핵심 발언 · 특정 선수 히트맵.
  카드 종류는 `scripts/social/template.html` R 표 아무것이나 쓴다 — 새 종류가 필요하면 템플릿에 추가한다. 카드 수 상한은 없다(사용자: 「카드는 좀 더 많아도 돼」).
- 그림은 자체 도식만(중계 화면·구단 로고·선수 사진 금지). 외국어 인용은 원문 「…」+번역.
- ⭐⭐ **경기 특화 카드 메뉴**(2026-12-08 · 지난 5경기 캐러셀(맨유 4-4 · 선덜랜드 0-0 · 갈라타사라이 0-1 · 입스위치 2-2 · 에버턴 2-1)을 만들며 모은 것 — 사용자 「여기서 배운 내용을 다음 경기부터 인스타용에 반영」).
  경기를 보고 **아래 신호가 있으면 그 카드를 고른다**(한국어판 · 영문판 공통 · 빠른판 열은 D+1 8장에 넣을 우선순위). 지금 템플릿 카드 종류로 다 된다.

  | 신호(이 경기에 이게 있으면) | 카드 | 종류 | 영문 제목 예 | 빠른판 |
  |---|---|---|---|---|
  | 막판 실점·득점 · 교체 직후 골 | **결정적 장면 초 단위 타임라인**(투입 → 첫 터치 → 골 · 롱킥 상실 → 1분 뒤 실점) | list/events | 「54 seconds」 · 「The last 6 minutes」 | ⭐ 1순위 |
  | xG와 결과가 어긋남(이기고도 xG 열세 · 지배하고도 무승부) | **놓친 빅찬스 + 상대 GK 선방** / 무득점이면 **결정적 기회 맵**(슈팅 위치 → 골문 화살 + xG) | events · list | 「Why didn't they win?」 | ⭐ |
  | 매체·팬 해석이 엇갈림 | **통설 vs 실측** — 주장을 구간 숫자로 판정 | rows | 「Myth vs data」 | ⭐ |
  | 교체가 결과를 바꿈(어느 쪽이든) | **양 벤치 교체 임팩트**(골·실점 사슬의 고리마다 교체 선수인가) | list | 「The bench decided it」 | ⭐ |
  | 상대가 대인 마크 · 특정 짝 싸움 | **핵심 1대1 짝**(누가 누구를 · 결과 숫자) | rows | 「Who marked who」 | |
  | 예상 밖 선발·복귀 | **깜짝 선발 조명**(사전 예상 → 볼 보유 시 → 비보유 시) | rows | 「Nobody saw this coming」 | |
  | 같은 실패가 반복(리드 막판 실점 · 세트피스 실점 · 후반 하락) | **시즌 반복 패턴**(경기들을 한 장에 · 시즌 하프별 순위) | list | 「Fourth time this season」 | |
  | 상대 감독 회견이 계획을 말함 | **상대 감독 인용 + 그걸 증명하는 수비 지표 한 줄**(인터뷰 카드 ctx) | quote | — | |
  | 상대 감독 사전 예고가 맞음/틀림 | **예고 vs 실제**(사전 회견 ↔ 구간 지표) | rows | 「He said it before kick-off」 | |
  | 감독 말과 숫자가 어긋남 | **팩트체크**(「더 밀어붙였다」 ↔ PPDA) | rows | 「Fact check」 | |
  | 사용자 관전 메모가 있음 | **관전 가설 채점표**(일치·부분·불일치) | rows | 「Our live calls, graded」 | |

  ⛔ 인스타(영문판·빠른판)에서 빼는 것: 다음 경기 결과 대조(시의성 없음) · 매체 충돌 판정 과정(사이트용) · 긴 팬 패널 인용 · 루머성 화제(명단 제외 등).
  ⚠️ 상대 선수 얼굴은 쓰지 않는다(자유 라이선스 확보가 어렵다) — 상대 GK·스타 카드는 이름·숫자·도식으로.
  ⭐⭐ **자동 카드 6종**(2026-12-08 신설 · 사용자 「새 카드 종류 후보들도 만들어줘」) — 숫자는 스크립트가 DB·WS에서 채우고 세션은 `kicker`·`title`·`notes`(선택 · `[{head, body}]`)만 쓴다. 한국어판·영문판·빠른판 공통.

  | type | 재료 | 그리는 것 | 언제 쓰나 | 옵션 |
  |---|---|---|---|---|
  | `shotmap_auto` | match_shots(SofaScore) | 양 팀 슈팅 위치(원 = xG · 채움 = 골) + 팀 합계 + 가장 큰 기회 3 | xG와 결과가 어긋남 · 무득점 · 「어디서 찼나」 | `label_top`(기본 3) · `cards`(옆 카드 직접) |
  | `timeline_auto` | match_events(골·교체) | 리드/동점/열세 띠 + 골(스코어) + 빌라 교체 · 리드·동점·열세 분 타일 | 리드를 잃음 · 역전 · 「몇 분을 앞섰나」 | — |
  | `segbars_auto` | match_shots + 구간 | 구간마다 양 팀 10분당 xG 막대 + 구간 xG·슈팅 수 | 교체·전술 변화의 효과 | `cuts`(기본 = 0·45 + 빌라 교체 분, 6분 안은 합침) |
  | `xgmix_auto` | match_shots.situation | 오픈 플레이 / 세트피스 / PK 쌓은 막대 + 세트피스·PK 비중 % | 「킥으로 만든 경기」 · 세트피스 실점 | — |
  | `momentum_auto` | match_momentum(SofaScore) | 분당 흐름 막대(빌라 위 · 상대 아래) + 골 · 빌라 교체 | 흐름이 언제 넘어갔나 | `subs: false`(교체 표시 끔) |
  | `playermove_auto` | WS JSON(`ws_json`) · `core.whoscored.segment_positions` | 고른 선수들의 구간별 평균 볼 관여 위치 ①→②→③ | 자리 이동이 핵심인 선수(역할 판정 · 깜짝 선발) | `players`(WS 이름 일부 · 필수) · `team`(v/o) · `cuts` · `min_events`(기본 3) |

  ⚠️ 한국어판은 상대 팀 이름에 `content.opp_ko`(예: 「팰리스」)를 쓴다 — 없으면 「상대」. 상대 선수 이름은 SofaScore 영문 그대로다.
  ⚠️ SofaScore 슛맵 xG는 FotMob xG와 조금 다르다 — 같은 카드 안에서 섞지 않는다(카드 주석에 출처가 찍힌다).
  ⭐ 빠른판 추천: `timeline_auto`(1순위 · 결과 서사가 한 장) · `shotmap_auto` · `momentum_auto`.
- ⭐⭐ **영문판 = 인스타용 두 번째 벌**(2026-12-08 사용자 「컨텐츠는 2벌 — 내가 보는 한국어와 인스타용 영문」·「게시물 한개로」·「정본과 같음 이런거 빼줘」).
  한국어판(사이트·PC용)은 그대로 두고 `content.en.json`을 따로 쓴다. 완성 예시: `reports/match-watch/social/2026-12-05-avl-crystal-palace/content.en.json`.
  - **카드 20장 이하**(인스타 한 게시물 상한 — 넘으면 렌더 거부). 한국어판에서 추린다: 표지 · 한눈에 · 계획 · 실점 · 인터뷰 · 히트맵/패스맵 · 전술 변화 · 흐름 · 전후 · 득점 · 경기 특화 · 팀 설정 · 선수 역할 · 프리셋.
  - 선수 역할은 `roles_auto`에 `"pitch_only": true`(한눈에 그림만 · 「왜」 줄은 생략) + 핵심 선수 3~4명은 rows 카드로.
  - 정본 판정 태그(정본과 같음·무결정·다름)는 영문판에 나오지 않는다(템플릿이 뺀다) — 문장에도 쓰지 않는다. 역할명은 EA 영문명(`game_roles.name_en`), 선수는 영문 성.
  - 인용은 원문(`orig`)만 — 번역 병기는 한국어판의 규칙이다. 사진 인물은 people.json `photo_credit_en`이 있어야 렌더된다(없으면 거부 · 팰리스전 한국어 출처 줄 사고).
  - 캡션(`caption.md`)은 영문 2,200자 · 해시태그 **5개 이하**(렌더가 막는다). 카드 넘침은 한국어판과 같은 방식으로 한 장씩 본다(영문은 글이 길어 넘치기 쉽다).
  - **인스타 게시 절차 = 사용자가 직접**(2026-12-09 v2): 세션은 파일 경로 · 캡션 본문(`caption.md`에서 제목·「>」 줄 뺀 것) · 확인 목록(캐러셀 자르기 **4:5** — 기본 1:1이면 잘린다 · 릴스 원본 9:16 · 카드 순서 · 해시태그 5개)만 건넨다. 게시 뒤 프로필 확인도 사용자에게 맡긴다(자동 접속을 늘리지 않는다).
- ⭐⭐ **인스타 나눠 올리기**(2026-12-08 사용자 「계정 성장 전략 … 그렇게 고쳐줘」 · 계획·목표 `reports/social/growth-plan.md` · 성장 추적 `reports/social/instagram-growth.md` 예약 `ig-growth-snapshot`).
  왜: 작은 계정의 공개 게시물은 게시물 단위로 비팔로워에게 시험 노출된다 → 게시물 수 = 기회 수 · 가장 저장할 만한 FC27 세팅이 20장 끝에 묻혔다 · 4:5 81초 릴스는 릴스 탭에 맞지 않는다.

  | 순서 | 회차 | `--part` · 파일 | 상한 · 필수 | 내용 |
  |---|---|---|---|---|
  ⭐ **v2(2026-12-09 계정 정지 뒤)**: 경기당 **2~3개 · 하루 1개** — 경기 다음 날 빠른판 → 그다음 날 9:16 릴스 → 그다음 날 세팅. story는 **선택**(다음 경기 게시와 겹치지 않고 사용자가 원할 때만) · 트라이얼 릴스(`content.reels` b·c…)는 첫 1~2주 보류. 다음 경기 빠른판이 나오면 앞 경기 남은 게시보다 먼저.

  | 게시 날 | 만드는 회차 | `--part` · 파일 | 상한 · 필수 | 내용 |
  |---|---|---|---|---|
  | 경기 다음 날 · 그다음 날 | 수집 회차(FT+2~3시간) | `quick` · `content.quick.en.json` | 8장 · 역할 그림 | 빠른판 캐러셀 → 다음 날 **9:16 릴스 `reel-9x16-a.mp4`**(자동 · 표지 + 형태·흐름 애니 ≈13초) |
  | (선택) | 사용자 요청 시 | `story` · `content.story.en.json` | 10장 · 경기 특화 ≥1 · 인터뷰 ≥1 | 표지 · 한눈에 · 계획 · 실점 · 인터뷰 · 히트맵/패스맵 · 전술 변화 · 흐름 · 득점 · 특화 (FC27 카드 없음) |
  | 릴스 다음 날 | D+3 회차 | `setup` · `content.setup.en.json` | 10장(5~7 권장) · `roles_auto` | 표지 「How to build … in FC27」 · 팀 설정 rows · 역할 그림 · 핵심 역할 rows · 프리셋 |

  - 렌더: `python3 scripts/social_cards.py --report <id> --part story|setup` (`--quick` = `--part quick`) → `<리포트 파일명>/<part>/`. 영문 산출(quick·story·setup·en)마다 9:16 릴스가 함께 나온다.
  - `content.reels`(선택): `{"a": [1, "anim-shape", "anim-flow"], "b": [7, "anim-flow"]}` — 숫자 = 카드 번호(3.5초 · 인터뷰 5초) · 문자열 = 애니 · **30초 넘으면 렌더 거부** · 결과 `reel-9x16-<이름>.mp4`.
  - ⛔ 영문 캡션 해시태그 **5개 이하**(인스타 상한 2025-12 — 넘으면 렌더 거부)
  - ⭐⭐ **추천 신호 규칙**(2026-12-09 v3 · 계획 `reports/social/growth-plan.md` 맨 위 · 근거 `reports/social/algorithm-analysis-2026-12-09.md` — 「해시태그로는 못 키운다」): 영문 산출은 렌더가 막는다 —
    ① 캡션 **첫 줄에 「Aston Villa」**(예: 「Aston Villa vs PSG tactics: …」 — 검색은 문장을 읽는다) ② **`content.alt`** 대체 텍스트 한 줄(「Aston Villa」 포함) → `caption.md` 끝 「> 대체 텍스트」
    ③ setup은 **`content.tactic_code`**(FC27 전술 공유 코드 — 사용자가 게임에서 저장해 준다)를 카드와 캡션 양쪽에 · 없으면 경고만 나오니 종료 보고에 「전술 코드 요청」을 적는다 ④ 릴스 캡션은 `caption-reel.md`가 자동(「last cards」 줄 → 「full cards in the carousel post」).
    판단 규칙: 표지 = 숫자 하나 + 결론(첫 2초) · 주제는 「빌라 전술 → FC27」 하나.
  - 릴스 캡션은 캐러셀 캡션에서 「👉 last cards: …」 줄을 「👉 full cards in the carousel post.」로 바꾼다(릴스엔 넘길 카드가 없다). 게시는 사용자가 직접(위 ⑥).
- 산출 폴더 전체를 ship 경로에 넣는다(`reports/match-watch/` 하위라 기존 ship 경로에 포함된다). 정본(slot_canon_roles 등)은 바꾸지 않는다.

## 3. 팀 스탯
`/api/v1/event/<eid>/statistics` → `team_match_stats` + `matches` 행 추가.
CHE·LIV는 이것이 알론소·이라올라 **체제 첫 실측**이다 — 25/26 데이터와 섞지 말 것(규칙 7).

### ⭐ 타임라인·하프별 수치는 정형 행으로 (2026-09-18 신설 · migration 040)
`/api/v1/event/<eid>/incidents`의 득점·교체·카드(+GK 교체·VAR)를 **`match_events`**(minute·side·kind·player_id·assist·스코어)에,
FotMob matchDetails 하프별 점유·xG·슈팅과 WhoScored 하프별 PPDA를 **`match_period_stats`**(1H/2H)에 넣는다 — 경기 분석 화면의
타임라인·하프 비교·팀 대조 차트(`site/assets/matchviz.js`)가 이 두 표를 그린다. 산문(tactical_changes)에만 적으면 화면이 그릴 수 없다.
⭐ **슛 단위도 정형으로**(migration 041 `match_shots`): SofaScore `/event/<eid>/shotmap`(xg·xgot·좌표·결과·상황). ⚠️ **컵·친선은 SofaScore가 슛 xG를 주지 않는다** → FotMob matchDetails `content.shotmap.shots`로 대체(제공사 `provider` 명기 — 한 경기 안에서 혼합 금지). xG 레이스·슛 맵이 이 표를 그린다.

### ⭐⭐ 이벤트 수집은 `pulled`·`scope`를 함께 적는다 (2026-09-20 신설 · obs#883 · 정본 docs/30)
⛔ **Opta는 xG뿐 아니라 이벤트 자체도 사후 개정한다** — 같은 경기를 다시 받으면 좌표·타입이 재분류돼 값이 이동한다(스퍼스전 실증: 양방향 차분 60건/44건 · def_x 30.6→30.9).
⇒ `player_matches.phase_source`에 **`pulled=YYYY-MM-DD · scope=<full|whitelist16>`**, `team_match_stats.source` 끝에 **` · events: matchId=… pulled=… scope=…`** 를 넣는다.
⭐ **가능하면 `scope=full`로 받아라**(16종 화이트리스트로 받으면 Save·교체·카드·코너가 아예 없다 — 그 스냅샷으로 **「카드가 없다」류를 판정하면 안 된다**).
⛔ 재수집으로 값이 달라져도 **리포트가 인용한 값을 조용히 덮지 않는다** — D+N 절에 「수치 정정」으로 적고 obs를 남긴다(§2-1a).

### ⭐ PPDA·라인 프록시는 매 경기 필수 (2026-09-08 신설)
`ppda_v/o`(+`ppda_num/den`, `ppda_method`=`core.whoscored.PPDA_METHOD`)와 `def_x_v/o`(+`def_x_method`)를 **같은 WhoScored 이벤트**에서
`core.whoscored.ppda/def_x`로 계산해 채운다. 2026-09-08 점검에서 PPDA는 70경기 중 14경기, 라인 높이 실측은 0이었다 — 팀 설정
3축(빌드업·수비접근·라인)을 실측으로 정할 수 없었던 원인이다.

### ⭐ 경기 프리셋 팀 설정은 규칙과 대조한다 — `rule_note` 필수 (G15)
`match_game_setups`를 쓸 때 `core.team_settings.suggest(점유, passes_v, long_att_v, ppda_v)`를 먼저 돌리고
`compare()` 결과가 비면 `rule_note='RULE'`, 다르면 `'DIVERGE: <사유>'`(예: 점유 74% PPDA 인플레·감독 발언), 스탯이 없으면 `'NO-STATS: …'`.
규칙 정본은 docs/20 「팀 설정 매핑 규칙」. 규칙보다 판단이 옳다고 보면 그대로 기록하되 **사유를 남긴다** — 게이트는 사유만 본다.

### ⛔⛔ xG 계열은 **한 회차에 같은 스냅샷으로** 수집한다 (2026-08-25 신설)

`xg_v`·`xg_o`·`xg_op_v`·`xg_op_o`는 **반드시 같은 실행에서 함께 채운다.** 나중에 일부만 보충하면
**Opta 사후 xG 개정** 때문에 스냅샷이 섞이고 값이 모순된다.

- **실증(obs#337)**: CHE 풀럼전 `xg_v`는 경기 직후 **1.70**인데 이틀 뒤 오픈플레이를 채우려 재수집하니
  전체가 **2.24**(Δ+0.54)였다. 오픈플레이 1.96을 그대로 넣으면 **오픈플레이 > 전체**가 되어
  세트피스 xG가 **−0.26**이라는 불가능한 값이 나온다.
- **게이트**: G12 `xg_openplay_violations`가 `xg_op > xg`를 잡는다. ⚠️ 단 **부등식을 깨는 심한 경우만** 잡는다 —
  같은 날 AVL 행은 Δ−0.02로 조용히 0.02 틀렸고 게이트를 통과했다. **게이트를 믿지 말고 같이 수집할 것.**
- **FotMob matchDetails 한 번에 다 있다**: `Expected goals (xG)` · `xG open play` · `xG set play` ·
  `xG non-penalty` · `xG on target (xGOT)` · `Blocked shots`. 한 응답에서 전부 뽑아 쓴다.
- ⭐ **정합 검증법**: `xg − xg_op`가 세트피스+PK 몫이어야 한다. PK 개수 × ~0.79와 대조하면 검산이 된다
  (ATM 비야레알전: 3.60 − 2.02 = 1.58, PK 2개 ≈ 1.58).
  ⚠️ **단 이 검산은 두 값이 같은 스냅샷일 때만 유효하다** — 하필 이 비야레알전 행이 `xg_o`(SofaScore)와
  `xg_op_o`(FotMob)가 갈린 혼합 행이었다(아래). **검산 통과가 스냅샷 동일성을 증명하지 않는다.**
- `blocked_v/blocked_o`는 xG와 무관한 카운트라 나중에 보충해도 안전하다.
- ⚠️ **이미 저장된 `xg_v`를 덮어쓰지 말 것** — 리포트 본문이 인용한 값이다. 개정값을 쓰려면
  `draft` 상태에서 원문·obs 인용까지 같이 갱신하고, `complete`면 사용자 판단을 받는다.

#### ⭐ `xg_source`를 **반드시 함께 채운다** (2026-09-06 신설 · migration 025)

제공사마다 xG 절대값이 다르다(실측: ATM 아틀레틱전 FotMob 1.02–1.41 vs SofaScore 0.86–1.35).
provenance가 산문에만 있으면 **여러 경기를 가로질러 집계할 때 조용히 섞인다** — 2026-09-06 축 검정에서
실제로 발현했다(obs#461·#465).

| 값 | 의미 |
|---|---|
| `FotMob` | xG 4종을 FotMob 한 응답에서 동시 수집 (**정상 경로**) |
| `SofaScore` | SofaScore statistics 한 응답에서 수집 |
| `Media:<매체>` | 경기 스탯 API가 아니라 기사에서 보충 |
| `MIXED: …` | ⚠️ 한 스냅샷에서 오지 않았다. 어느 필드가 어디서 왔는지 뒤에 적는다. **교차 경기 집계에서 제외** |
| `UNKNOWN` | 귀속 특정 불가 (결손이지 0이 아니다) |

- **게이트**: G12 `xg_source_missing`(값이 있는데 원천이 비면 실패) +
  `xg_source_mixed`(**현재 3행에서 늘어나면 실패**). 부등식 검사가 못 잡는 부류를 여기서 막는다.
- 여러 경기를 집계할 때는 **`WHERE xg_source='FotMob'`처럼 제공사를 고정**한다.
- 알려진 MIXED 3행(값은 덮어쓰지 않았다 — 사용자 판단 대기):
  ATM 08-19 말라가 · ATM 08-23 비야레알(제공사까지 다르다) · LIV 08-23 뉴캐슬.

## 4. 집계·적합 갱신
- 표본이 2경기 이상 쌓인 선수는 `core.aggregate.player_aggregate`(포지션-순수)로
  `prescriptions` kind='measured'(26/27 시즌 행 — 25/26 행을 덮지 않는다, 추가만) 갱신.
- 적합은 `core.kernel.Kernel(core.game_version.live_on(con, 경기일)).best_fit_slot()`. 노이즈 구간(Δ≤.05)은 인선 변경 금지.
- ⭐⭐ **역할 1·2위·Δ는 `core.role_stats.rank_slot(kernel, Reference(con), con, regime_id, pos, map25, 경기 행들)`로 잰다**
  (2026-11-22 사용자 지시 — 히트맵 0.6 + 경기 스탯 0.4 합산). 경기 처방의 `fit_sim`은 커널 값을 그대로 두고,
  `fit_delta`·`alt_role`과 1위 역할은 합산 점수로 정한다. rationale에 `커널 k · 스탯 s · 합산` 세 값을 적는다. 정본 docs/30 7단계 ⭐.
  ⛔ 버전을 `'FC26'`처럼 박지 않는다 — `match_game_setups`·`match_player_prescriptions`의 game_version도 같은 함수 값이다
  (2026-10-22: FC27 출시 뒤 경기 11건이 FC26으로 적혀 G40 신설 · `core/game_version.py`).
- 경기별 판정을 직전 완료 리포트와 비교해 `유지/변화`를 적는다. 같은 변화가 누적되면 observation으로
  승격하고, 실제 처방 변경은 표본·서사·커널 적합이 함께 지지할 때만 한다.

## 4-1. ⭐⭐ 선수 평가 갱신 — 4단 트리거 (2026-09-13 신설, 사용자 논의)

**⛔ 달력 주기로 돌리지 않는다.** 실측: 09-11에 83명을 일괄 갱신했는데 **09-12 한 라운드만으로 29명이 1경기 뒤처졌다.**
월 단위 주기는 그 사이 4~6경기를 방치하고, 매 경기 전수 재작성은 비용이 감당되지 않는다(98명 갱신 1회 = 배경 에이전트 다수).

⭐ **평가는 한 덩어리가 아니다 — 필드마다 반감기가 다르므로 층을 갈라 건드린다.**

| 트리거 | 언제 | 무엇을 | 비용 |
|---|---|---|---|
| **T1 경기 직후** | 매 수집 회차 (= 이 런북 안) | **표본 정형 컬럼만** — `scripts/refresh_eval_samples.py --apply` | 스크립트 1회 |
| **T2 임계 도달** | ⑴ 표본이 **3경기·90분**을 처음 넘음(판정 개시선) ⑵ measured 슬롯 argmax가 바뀜 ⑶ `fit_sim` Δ>0.05 | **서술층 재작성**(traits·strengths·stat_eval·fit_*) | 해당 선수만 |
| **T3 이벤트** | 이적 확정(in/out) · 장기 부상 · 감독 회견의 서열 변화 · 게임 버전 드롭 | 해당 선수 전면 재검토 | 건별 |
| **T4 월 1회 점검** | 매월 | **전수 재작성이 아니라 결손·모순 스캔만** — 갱신 대상 목록만 뽑는다 | 쿼리 |

- ⛔ **`overall`(등급)은 T1에서 절대 건드리지 않는다.** 매 경기 흔들면 등급이 신호가 아니라 노이즈가 된다.
  등급 변경은 T2·T3에서만, 그것도 표본·서사·커널이 **함께** 지지할 때다(4절 처방 변경 규칙과 같은 기준).
- ⛔ **`updated`는 「판단을 다시 내린 날」이다** — T1의 수치 재계산으로 올리지 않는다(스크립트도 건드리지 않는다).
- ⭐ **표본 수치를 산문에 묻지 않는다**(CLAUDE.md DoD). `sample_season/n/minutes/avg_rating/as_of` 정형 컬럼이 정본이고,
  산문에는 **역할·판단**만 쓴다. 이 분리 덕에 T1이 자동화된다 — 종전엔 경기 하나만 늘어도 산문을 다시 써야 했다.
- 화면은 `updated` 이후 치른 공식전 수를 세어 **「N경기 전 기준」 배지**를 띄운다(player.html). 주기가 무엇이든 읽는 쪽이 신선도를 즉시 안다.

**T4 점검**(갱신 대상 뽑기) — 2026-09-23 스크립트화:
```bash
python3 scripts/gaps.py eval
```
⛔ 쿼리를 옮겨 적지 않는다. 조건이 하나만 빠져도 「갱신 대상 없음」이라는 **틀린 안심**을 준다.

## 5. 완료 절차 (매 실행)
`python3 scripts/refresh_eval_samples.py --apply`(**T1 — 4-1절**) → **슬롯 정본·팀 설정·선발 처방을 바꿨으면** `python3 scripts/tactic_changes.py --reason "obs#… 사유"`(**G19가 막는다** — 리포트 「전술 갱신 히스토리」의 원천, 2026-09-18) → ```bash
python3 scripts/ship.py -m "data(match-watch): <라운드 요약>" reports/match-watch/
```
(게이트 → export → dump → 명시 스테이징 → 커밋 → 푸시. 2026-09-23 스크립트화)
⭐ **`manager_profiles` 갱신 판정 필수**(2026-09-08 신설): 완료 리포트마다 영향받은 axis(formation·pressing·buildup·situational·
rest_defense·set_pieces·role_demands·implementation)에 **덧붙임**(`content || '\n\n[날짜 …]'`, `updated` 갱신)하거나,
갱신할 것이 없으면 종료 보고에 「profile 갱신 불필요 — 사유」를 적는다. 2026-09-08 점검에서 48행 전부 08-11~08-21 상태로
공식전 13경기가 반영되지 않았고 CHE·LIV 프로필에 「공식전 0경기」 문구가 그대로 남아 있었다.
종료 보고: 팀별 수집 경기 수 / 신규 선수 / 완료 리포트 / 집계·처방 변경 행 / **profile 갱신 axis** / G1~G15 상태.

## 특별 회차
- **2026-08-12 슈퍼컵(AVL)**: 시즌 첫 실측 — obs#134~136(우측 와이드 선발) 검증을 §2와 함께 수행,
  결과를 observations에 기록.
