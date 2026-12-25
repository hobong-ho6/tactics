# 2026-12-21 AVL at Chelsea — 0-2

> 수집일 2026-12-23 · SofaScore event `16363726` · Premier League R16 · 원정(스탬퍼드 브리지 · 20:00 UTC) · 포메이션 빌라 4-2-3-1 / 첼시 4-2-3-1 · FotMob `5795569` · WhoScored `1983703` · `match_reports` #78 · 상태 **complete**(2026-12-25 D+4 종결)

## 0. 한눈에

- **한 문장**: 공을 32%만 갖고 깊게 앉은 빌라가 첼시 공격을 끊은 뒤 30초 안에 두 번 찔러 0-2를 만들었고, 55′ 주앙 고메스 퇴장 뒤 35분을 4-4-1 → 5백으로 버텼다 — VAR가 첼시 골 두 개를 지운 덕도 봤다.
- **결정적 장면 3개**
  1. **8:03 → 8:34 (0-1)** — 네투 슈팅을 캐시가 막고 31초 만에 알리송 헤더(스즈키 스로 → 마트센 → 잭슨·맥긴 → 만잠비 크로스).
  2. **35:47 → 36:17 (0-2)** — 첼시 코너를 걷어낸 30초 뒤 잭슨 롱 전환 → 만잠비 돌파·컷백 → 알리송.
  3. **55′ 고메스 경고 누적 퇴장** → 78′ 이후 첼시 슈팅 9개·xG 1.05(경기 xG의 4분의 3)를 5백으로 견딤 · 75′ 주앙 페드루 골 VAR 취소.
- **게임 구현 결론**: 경기 전용 **Counter / Balanced / 라인 48 · 4-2-3-1 Wide(비보유 4-4-1-1)** — 코번트리전과 같은 「내주고 찌르기」 축. 시즌 정본 유지(판정 **추가 관찰**) · 10명 국면은 **5백 수세 프리셋** 후보로 기록.

## 1. 두 감독의 의도 — 계획

| | 빌라 (에메리) | 첼시 (알론소) |
|---|---|---|
| 사전 회견에서 밝힌 것 | 부상 기간 「More or less, Goretzka is three or four weeks and Lindelöf two weeks, more or less.」(고레츠카 3~4주, 린델뢰프 약 2주) · 알리송 경쟁 「Why? Because other players are performing well, like Mbaye.」(음바예 같은 다른 선수도 잘하고 있기 때문이다) | 카이세도 「now he's feeling better and he will be okay.」(지금은 나아졌고 괜찮을 것이다) · 주앙 페드루 「I am optimistic.」(낙관한다) · 콜윌·네투 경고 누적 위험 「sometimes it's difficult to control.」(통제가 어려울 때가 있다) |
| 예고 ↔ 실제 | **일치** — 고레츠카·린델뢰프 결장 → 카마라·고메스 피벗 · 하우드-벨리스 RCB · 알리송 선발 | **부분 일치** — 콜윌·네투 선발 · 주앙 페드루는 벤치 → 62′ 투입 · 팔머 감기로 벤치(Sky) → 62′ 투입 |
| 선발·형태로 드러난 계획 | 4-2-3-1 — 코번트리전 선발에서 고레츠카·린델뢰프(부상) 대신 주앙 고메스 LDM · 하우드-벨리스 RCB · 캐시 RB · 파우 토레스 LCB. 알리송 RM 첫 PL 선발 | 4-2-3-1 — 카이세도·라비아 피벗 · 이스테방–로저스–네투 2선 · 웰벡 원톱. 풀백 둘(귀스토·차바리아)을 높게 |
| 상대를 어떻게 공략하려 했나 | 공을 내주고 첼시 풀백 뒤를 역습으로 — 왼쪽 만잠비·마트센이 출구 | 점유(68%)로 빌라를 가두고 양 측면 크로스(40회) |

- **하프타임 지시(퇴장 전)**: 맥긴 「At half-time, the manager said we have to defend in the second half.」(하프타임에 감독이 후반엔 수비해야 한다고 말했다 · Sky) — 0-2 리드 뒤 후반 수세는 **퇴장 이전의 계획**이었다. 에메리도 하프타임에 경고 누적 위험을 짚었다: 「We were speaking at half-time about it, especially about the second yellow card for some players like John McGinn」(하프타임에 맥긴 같은 선수의 두 번째 경고 위험을 얘기했다).

## 2. 두 팀의 구조 — 무엇을 하는 팀이었나

| 국면 | 빌라 | 첼시 | 맞물림 — 누가 이겼나 |
|---|---|---|---|
| 점유·빌드업 | 공을 거의 갖지 않음 — 점유 32% · 패스 274 · 롱볼 49(성공 17) · 스즈키 롱볼 22 | 4-2-3-1로 순환 — 패스 566 · 카이세도 79/84 · 라비아 50/50 · 파이널 서드 진입 63 | 첼시 — 하지만 박스 안 질이 낮았다(크로스 성공 6/40) |
| 비점유·압박 | 깊은 블록 — 수비 액션 평균 높이(def_x) **32.0** · PPDA 11.1(15–37′에만 7.4·4.3으로 앞에서 눌렀다) · 클리어 36 · 슈팅 블록 7 | 높게 — 수비 액션 평균 높이(def_x) 43.1 · PPDA 5.9 | **빌라** — 첼시 빅찬스 3 중 득점 0(VAR 취소 2 제외) |
| 전환·rest-defense | 끊고 30초 안 골 2(Opta FastBreak 2) | 공을 잃은 뒤 풀백 뒤가 비어 2실점 | **빌라** |
| 세트피스 | 코너 0 · 세트피스 xG 0.00 | 코너 8 · 세트피스 xG 0.17 · 35:47 코너가 오히려 두 번째 실점의 출발점 | 빌라(실점 0 · 역습 1) |

- **형태**: 빌라 보유 4-2-3-1 / 비보유 4-4-1-1(맥긴이 잭슨 뒤) → 55′ 4-4-1 → 78′ 중앙 수비 3명 → 88′ 5백(추정) · 첼시 보유 2-3-5에 가까운 4-2-3-1(풀백 전진) / 비보유 4-4-2.
- **숫자(양 팀)**: 점유 32 : 68 · xG 1.42 : 1.40(오픈플레이 1.42 : 1.23 · 세트피스 0.00 : 0.17) · xGOT 1.81 : 1.23 · 슈팅 9 : 19 · 박스 터치 17 : 45 · 크로스 3 : 40 · 공중볼 17/24 : 7/24 · 수비 액션 평균 높이(def_x) 32.0 : 43.1 · PPDA 11.1 : 5.9.

## 3. 경기 흐름 — 구간별 이야기

| 구간 | 무슨 일이 있었나 | 빌라 지표 | 첼시 지표 |
|---|---|---|---|
| 0–9′ | 첼시가 공을 잡고 빌라는 내려섰다. 첫 공격(8:03 네투 슈팅) 직후 역습으로 선제골 | 수비 액션 평균 높이(def_x) 44.7 · 슈팅 3(xG 0.35) | 슈팅 1(xG 0.10) |
| 9–37′ | 빌라가 오히려 앞에서 눌렀다(PPDA 7.4 → 4.3) · 21′ 맥긴·36′ 스즈키 경고 | 수비 액션 평균 높이(def_x) 35.8 → 24.4 · xG 0.61 | 슈팅 4(xG 0.12) · PPDA 5.1 |
| 37–55′ | 0-2 뒤 빌라가 더 내려섰다 · 42′ 고메스 첫 경고 · 50′ 웰벡 골 VAR 취소 | 수비 액션 평균 높이(def_x) 29.1 · PPDA 28.0 | 슈팅 3(xG 0.11) |
| 55–62′ | **고메스 퇴장** — 4-4-1. 빌라 수비 액션 평균 높이(def_x) 14.4까지 | 패스 거의 없음 | 수비 액션 평균 높이(def_x) 64.7 · PPDA 2.5 |
| 62–78′ | 첼시 팔머·주앙 페드루 투입 · 64′ 알리송 퇴장 검토 기각 · 73′ 음바예 · 75′ 주앙 페드루 골 VAR 취소 | 슈팅 1(xG 0.29) | PPDA 1.4 · 슈팅 2 |
| 78–95′ | 밍스·부엔디아(78′), 완비사카·바클리(88′)로 5백 잠그기 | 수비 액션 평균 높이(def_x) 23.8 · 슈팅 1 | **슈팅 9 · xG 1.05** |

- **흐름이 꺾인 순간**: 두 번 — 55′ 퇴장(빌라 공 소유가 사실상 끝남 · 후반 점유 28%)과 78′(첼시가 박스 앞에 자리 잡고 크로스·세컨드 볼로 xG를 쌓기 시작). SofaScore 모멘텀은 20′ 이후 끝까지 첼시 쪽(20–45′ −31.7 · 79–90′ −27.2).

## 4. 득점 장면 해설 (빌라)

**① 9′ 알리송 헤더 (만잠비 도움) — 끊고 31초**
- 시작: 8:03 첼시 역습(이스테방 → 로저스 → 네투 슈팅)을 **캐시가 몸으로 막음**(WS OutfielderBlock) → 8:08 스즈키가 잡음.
- 전개: 8:15 스즈키가 **곧바로 왼쪽 마트센에게 스로** → 8:21 마트센이 33 → 62까지 전진 패스 → 잭슨 돌파 실패 뒤 다시 잡아 8:29 맥긴 → 왼쪽 바이라인 만잠비.
- 결정적 순간: 8:32 만잠비 왼발 크로스 → 8:33 먼 포스트 알리송이 차바리아와 공중 경합에서 이겨 헤더.
- 왜: **설계** — 첼시가 공격에 사람을 쏟은 직후 왼쪽 뒷공간(귀스토가 올라간 첼시 오른쪽)을 노린 빠른 재개. 스즈키의 즉시 스로가 첼시 재정비 시간을 지웠다.

**② 37′ 알리송 왼발 (만잠비 도움) — 코너 걷어내고 30초**
- 시작: 35:47 네투 코너 → 카마라 헤더 클리어 → 차바리아 중거리 빗나감 → 마트센 클리어 → 잭슨 태클로 차바리아 공 잃음(35:54).
- 전개: 36:01 카이세도 패스 실패 → 36:05 카마라가 오른쪽으로 → 36:07 잭슨이 줍고 36:09 **오른쪽에서 왼쪽으로 롱 전환**(Chipped · 길이 약 74).
- 결정적 순간: 36:14 만잠비가 복귀한 이스테방을 제치고 36:15 컷백 → 36:17 박스 중앙 알리송 왼발.
- 왜: **설계 + 상대 rest-defense 부재** — 코너에 센터백까지 올린 첼시의 뒤가 비었고, 잭슨의 대각 전환이 한 번에 반대편을 열었다.

## 5. 실점 장면 해설

실점 없음. 대신 **취소된 첼시 골 2개와 위험 장면**:
- 50′ 웰벡 골 — VAR 취소(SofaScore varDecision · confirmed=false). 취소 사유는 D+2 수집에서도 1차 출처 미확인 — D+3로.
- 75′ 주앙 페드루 골 — VAR 취소(같은 출처). 10명 상태 · 62′ 교체 투입 13분 뒤.
- 78′ 이후 첼시 슈팅 9개 · xG 1.05 — 크로스·세컨드 볼 누적. 스즈키 선방 5 · 공중볼 처리 3 · 빌라 슈팅 블록 7.
- 구조 판단: **실점에 가까운 장면이 모두 10명 이후 박스 안에서** 나왔다 — 블록 자체보다 수적 열세가 원인. 전반 11명 구간 첼시 xG는 0.33(FotMob 전반).

## 6. 전술 변화 — 수와 응수

| 분 | 누가 무엇을 바꿨나 | 의도(정황) | 상대의 응수 | 효과(전후 지표) |
|---|---|---|---|---|
| 55′ | 고메스 퇴장 → 빌라 4-4-1(맥긴이 카마라 옆) | 강제 | 첼시 즉시 전진(수비 액션 평균 높이(def_x) 64.7 · PPDA 2.5) | 빌라 수비 액션 평균 높이(def_x) 14.4 · 공 소유 소멸 |
| 62′ | 첼시 팔머·주앙 페드루 ↔ 라비아·귀스토 | 공격수 추가 · 피벗 하나로 | — | 첼시 62–78′ 슈팅 2(xG 0.05) — 즉효 없음 |
| 73′ | 음바예 ↔ 알리송(경고 1) | 에메리 「When we needed Ibra's speed」(음바예의 스피드가 필요했을 때) — 역습 출구 · 경고 관리는 기자 해석 | — | — |
| 78′ | 밍스 ↔ 캐시 · 부엔디아 ↔ 만잠비 | 에메리 「Especially when we needed some headed clearances when they were crossing a lot.」(상대가 크로스를 많이 올릴 때 헤더 클리어가 필요했다) — 중앙 수비 3명(밍스 가운데 · WS 추정) | 80′ 바르코 ↔ 차바리아(왼쪽 공격 보강) | 첼시 78–95′ 슈팅 9 · xG 1.05 · 실점 0 |
| 88′ | 완비사카 ↔ 잭슨 · 바클리 ↔ 맥긴 | 에메리 「Ross Barkley outside, Aaron Wan-Bissaka helping at fullback on the side.」(바클리는 바깥, 완비사카는 측면 풀백을 도왔다) — 5백(WS 추정 · 평점 기사는 음바예 「almost as a false nine」(거의 가짜 9번)) | — | 빌라 88′ 이후 볼 손실 감소 · 실점 0 |

## 7. 핵심 맞대결

| 짝 | 빌라 | 첼시 | 결과 |
|---|---|---|---|
| 만잠비 vs 귀스토·이스테방(빌라 왼쪽 = 첼시 오른쪽) | 2도움 · 키패스 2 · 볼 운반 전진 3 | 귀스토 볼 손실 12 · 평점 5.9 · 이스테방 볼 손실 21 | **만잠비** — 두 골 모두 이 쪽에서 |
| 알리송 vs 차바리아(먼 포스트) | 2골 · 볼 터치 14 · xG 0.88 | 차바리아 키패스 3 · 볼 손실 12 · 9′ 헤더 경합 패배 | **알리송** |
| 빌라 센터백 vs 첼시 크로스 | 하우드-벨리스 클리어 5 · 파우 클리어 7 · 공중볼 17/24(팀) | 네투·로저스 크로스 9씩 · 이스테방 8 | **빌라** — 크로스 성공 6/40 |
| 잭슨 vs 아체암퐁·콜윌 | 키패스 3 · 37′ 롱 전환 · 스프린트 20 | 아체암퐁 공중볼 2/8 | 잭슨(득점 없이 연결로) |

## 8. 선수 — 빌라 전원 · 상대 전원

| 빌라 선수 | 위치·실제 역할 | 분/평점·핵심 스탯 | 한 줄 평 | FC 역할/포커스(합산 1위 · Δ) |
|---|---|---|---|---|
| 스즈키 | GK | 90 · 8.5 · 선방 5 · 막은 골 +1.23 · 공중볼 처리 3 | 9′ 골의 첫 스로 | gk_goalkeeper/Defend · Δ0.035 무결정 |
| 캐시 | RB | 78 · 6.8 · 블록 1(8:03) · 클리어 3 | 선제골의 출발점 | fb_wingback/Balanced · Δ0.072(정본과 같음) |
| 하우드-벨리스 | RCB | 90 · 7.3 · 패스 29/32 · 라인 브레이킹 14 · 클리어 5 | 박스 처리 · 빌드업 출발 | cb_bpd/Build-Up · Δ0.005 무결정 |
| 파우 토레스 | LCB | 90 · 7.6 · 클리어 7 · 태클 3 · 경합 5/6 | 수비진 최다 클리어 | cb_bpd/Aggressive · Δ0.059 |
| 마트센 | LB | 90 · 7.9 · 블록 3 · 라인 브레이킹 20 | 9′ 골 전진 패스 | fb_fullback/Versatile · Δ0.046 무결정 |
| 카마라 | RDM | 90 · 6.9 · 패스 20/22 · 경합 6/10 | 10명 뒤 혼자 6번 | dm_holding/Defend · Δ0.083(정본과 같음) |
| 주앙 고메스 | LDM | 55 · 6.0 · 태클 4 · 파울 5 · **경고 누적 퇴장** | 경기를 10명으로 만든 장면 | dm_holding/Defend · Δ0.008 무결정 |
| 알리송 | RM | 73 · 8.1 · **2골** · 볼 터치 14 | 먼 포스트·박스 중앙 마무리 | wm_insidefwd/Attack · Δ0.070 |
| 맥긴 | CAM | 88 · 6.9 · 패스 14/20 · 경고 | 잭슨 뒤 첫 수비 → 10명 뒤 중앙 미드 | cam_playmaker/Roaming · Δ0.040 무결정(정본과 같음) |
| 만잠비 | LM | 78 · 8.3 · **2도움** · 키패스 2 · 태클 3 | 두 골의 설계자 | wm_widemid/Defend · Δ0.067 |
| 잭슨 | ST | 88 · 7.2 · 키패스 3 · 스프린트 20 | 37′ 롱 전환 | st_false9/Build-Up · Δ0.091 |
| 음바예 | RM(73′~) | 17 · 6.4 · 태클 1 | 오른쪽 수비 | wm_widemid/Defend(스탯 미사용) |
| 부엔디아 | LM(78′~) | 12 · 6.7 · 공중볼 3/4 · 55′ 이후 수비 액션 팀 최다 9 | 왼쪽 수비 | wm_wideplm/Attack(스탯 미사용) |
| 밍스 | CB(78′~) | 12 · 6.9 · 클리어 5 | 중앙 수비 3명의 가운데(추정) | cb_wideback/Defend(스탯 미사용) |
| 바클리 | CM(88′~) | 13 · 6.7 | 카마라 옆 | cam_playmaker/Build-Up(표본 극소) |
| 완비사카 | RB(88′~) | 13 · 7.0 · 태클 2 · 클리어 2 | 5백 오른쪽 끝(추정) | fb_fullback/Defend(스탯 미사용) |

| 첼시 선수 | 위치·실제 역할 | 분/평점·핵심 스탯 | 한 줄 평(빌라에 무엇을 했나) |
|---|---|---|---|
| E. 마르티네스 | GK | 90 · 6.6 · 선방 1 | 2실점 모두 근거리 마무리 |
| 귀스토 | RB | 62 · 5.9 · 볼 손실 12 | 높게 선 뒤가 37′ 실점 통로 |
| 아체암퐁 | RCB | 90 · 6.6 · 패스 62/63 · 공중볼 2/8 | 빌라 롱볼 경합에서 밀림 |
| 콜윌 | LCB | 90 · 6.2 · 패스 61/68 · 경고 | 37′ 박스 중앙 알리송 놓침 |
| 차바리아 | LB | 80 · 6.3 · 키패스 3 · 볼 손실 12 | 9′ 먼 포스트 경합 패배 |
| 카이세도 | RDM | 90 · 7.6 · 패스 79/84 · 리커버리 9 | 순환 축 · 36:01 패스 실패가 2실점 고리 |
| 라비아 | LDM | 62 · 7.4 · 패스 50/50 | 62′ 공격수 추가로 교체 |
| 이스테방 | RW | 90 · 6.9 · 볼 운반 전진 9 · 볼 손실 21 | 36:14 만잠비 돌파 허용 |
| 로저스 | CAM | 90 · 6.7 · 볼 손실 27 · 크로스 9 | 8:01 슈팅 어시스트 · 손실 최다 |
| 네투 | LW | 90 · 7.1 · 키패스 3 · 볼 운반 전진 10 | 두 실점 모두 그의 슈팅·코너 직후 |
| 웰벡 | ST | 90 · 6.5 · 볼 터치 11 | 50′ 골 VAR 취소 · 고립 |
| 팔머 | 교체 62′ | 28 · 7.0 · 패스 24/27 | 들어온 뒤 공격 중심 |
| 주앙 페드루 | 교체 62′ | 28 · 6.3 · 볼 손실 10 | 75′ 골 VAR 취소 |
| 바르코 | 교체 80′ | 10 · 6.3 · xG 0.29 | 90+7′ 경고 |

## 9. 게임 구현 결론 — 어떻게 · 왜

- 판정: **추가 관찰** (시즌 정본 #46 Balanced/Balanced/52 유지 · 단일 경기)
- **어떻게(경기 전용 · MATCH ONLY)**: 4-2-3-1 Wide · 빌드업 **Counter** · 수비 접근 **Balanced** · 라인 **48** · 비보유 4-4-1-1.
  선발 11: GK 스즈키 gk_goalkeeper/Defend · RB 캐시 fb_wingback/Balanced · RCB 하우드-벨리스 cb_bpd/Build-Up · LCB 파우 cb_bpd/Aggressive · LB 마트센 fb_fullback/Versatile · RDM 카마라 dm_holding/Defend · LDM 고메스 dm_holding/Defend · RM 알리송 wm_insidefwd/Attack · CAM 맥긴 cam_playmaker/Roaming · LM 만잠비 wm_widemid/Defend · ST 잭슨 st_false9/Build-Up.
- **왜**
  - §2·§3 수비 액션 평균 높이(def_x) 32.0(시즌 최저권 · 코번트리전 33.6) → 라인 48. 규칙(core.team_settings)은 PPDA 11.1에서 55~62를 냈지만 그 PPDA는 15–37′ 압박 구간이 끌어내린 값이다(DIVERGE · 라인 슬라이더 ↔ 수비 액션 높이 대응은 **등급 D**).
  - §4 두 골 모두 첼시 공격 직후 30초 안 → 빌드업 **Counter**(점유 32% · 롱볼 비율 17.9%가 규칙상 Counter와 같다).
  - §7 만잠비가 왼쪽에서 수비 두 겹 + 공격 출구 → LM wm_widemid/Defend(합산 1위 · 시즌 정본 인사이드 포워드와 다름 · 보유 그리드 1위는 인사이드 포워드 Balanced — 정본 유지).
  - §6 10명 국면: 4-4-1 → 5백. **5백 수세 프리셋**(라인 낮게 · 수비 접근 Drop-back 계열)을 시험 후보로 둔다 — 쟁점 #16(리드·수세 시 하강 형태)에 이 경기를 표본으로 더한다.
- **시즌 정본 변경 없음** — 무결정 Δ 5자리(GK·RCB·LB·LDM·CAM) · 단일 경기.
- **다음 경기에서 다시 볼 것**: ⑴ 고메스 출전 정지 → LDM 인선(바클리? 만잠비 피벗?) ⑵ 깊은 블록 + Counter가 두 경기 연속 통했다 — 세 번째 경기(압박하는 상위 팀)에서도 ⑶ 알리송 RM 첫 PL 선발 2골 — 쟁점 #14 표본 ⑷ GK 합산 1위 gk_goalkeeper/Defend(정본 볼 플레잉) — 선방 경기라 역할 판정 근거로 약함.

## 10. 근거·출처·한계

- **실측**: SofaScore `/api/v1/event/16363726/{statistics,incidents,shotmap,lineups,graph}` + 선수 히트맵·평균 위치(collect_event.py · 2026-12-23 15시 KST) · FotMob 5795569 경기 페이지 내장 데이터(API는 Turnstile 403) · WhoScored matchCentreData 1983703(scope=full · 1,514건 · `reports/match-watch/data/2026-12-21-avl-ws-1983703.json`).
- **DB 행**: `matches` #142 · `player_matches` 16 · `match_opp_players` 14 · `team_match_stats` 1 · `match_events` 20 · `match_period_stats` 2 · `match_shots` 28 · `match_momentum` 92 · `match_set_pieces` 22 · `match_phase_metrics` 94 · `match_reports` #78 · `match_game_setups` 1 · `match_player_prescriptions` 16 · `match_player_reports` 16.
- **한계**: 10명 이후 형태(5백)는 WS 이벤트 평균 위치 추정 — 구간 표본 5~14건. VAR 취소 사유는 SofaScore에 없다(서사 수집으로 확인). FotMob 선수 상태 수집(collect_fotmob_players)은 이번 회차 403 — 부상 정보 갱신 없음.

## D+2 추적 (2026-12-23) — 첫 수집 회차

> 이 경기는 D+2에 처음 수집했다(12-21 주간 회차는 킥오프 전 · D+1 회차 없음). 서사 수집은 서브에이전트(읽기 전용) · 영상 3편은 전사 원문 기준(auto-caption).

### 경기 후 회견 — 양 팀

- **에메리 — 고메스 퇴장**: 「The second yellow card [for Joao Gomes], for me it was not fair for him.」(두 번째 경고는 그에게 부당했다 · BBC) · 「I told him in the dressing room sorry, because this second yellow was not fair for him.」(라커룸에서 사과했다, 두 번째 경고는 부당했다 · Goal 재인용).
- **에메리 — 10명 운영**: 「And then with one player on a red card it got much more difficult, but the response was fantastic.」(한 명 퇴장 뒤 훨씬 어려워졌지만 반응이 훌륭했다 · NBC) — 교체 의도는 §6 표.
- **에메리 — 알리송**: 「He needs experience and he is getting confidence and good numbers so quickly」(경험이 필요하지만 빠르게 자신감과 기록을 얻고 있다) · 64′ 퇴장 검토에 「It was so much for a red card in those actions. He didn't deserve it.」(그 행위로 퇴장은 과했다, 받을 만하지 않았다).
- **알론소**: 「It was a soft situation we conceded the first one.」(첫 실점은 허술한 상황이었다) · 「Villa got the lead. They feel comfortable in this situation.」(빌라는 리드를 잡으면 이 상황을 편안해한다) · 「We kept trying to break them down, but we missed the last part.」(계속 뚫으려 했지만 마지막을 놓쳤다 · Sky).
- **콜윌(첼시)**: 「the second one from a counter-attack from a corner, that one hurts」(두 번째 골은 우리 코너 뒤 역습이었고 그게 아팠다) — §4 ② 이벤트 판정과 **일치**.
- **스즈키**(구단 SNS → 스포니치): 「今回の結果にはとても満足している。」(이번 결과에 매우 만족한다).

### 영상 — 빌라 필수 3채널(전사·요약 · 구현 주장 16행)

| 채널 | 제목 | 게시 | 핵심 |
|---|---|---|---|
| 1874 | Battle of the Bridge: Jacob Tanswell On How Aston Villa Conquered Chelsea | 12-22 | Tanswell 「Villa just looked like the bully in that first half」(전반 빌라는 골목대장처럼 보였다 · [06:08]) · 고메스 「his temperature is 10 all the time」(그의 온도는 늘 10이다 · [17:19]) · 파우 토레스 이적 후 최고 경기 |
| UTV | HOW ALYSSON DESTROYED CHELSEA WITH 14 TOUCHES ALL GAME | 12-22 | 「Unai Emery shifted Kamara back to the Kamara position」(에메리가 카마라를 원래 자리로 되돌렸다 · [02:43]) · 「Jackson can drop deeper, these two can run on beyond those players」(잭슨이 내려오면 이 둘이 그 너머로 뛴다 · [16:29]) |
| The Villans | How Aston Villa 2.0 Look Every Bit An Unai Emery Team | 12-22 | 「10 men, lock up shop. Mings with the headers」(10명, 문 걸어 잠그기. 밍스는 헤더 · [06:41]) — 에메리의 「headed clearances」 발언과 같은 방향 |

- 판정: 새 쟁점 1(맥긴 CAM 포커스 Roaming vs Build-Up · Δ0.040 무결정) · HELD 13행은 기존 쟁점(#1·#4·#5·#14·#16·#19·#20·#21·#23·#24·#29·#49·#59)에 표본 추가 · NA 2 · 정본 변경 0.
- 건너뜀(프리뷰·워치얼롱·잡담): UTV 프리뷰·축제 기간 예측·El Transferico · 1874 David Reed 프리뷰 · The Villans 2편. 라이브 리액션(UTV `2WySdUzmae0` · 1874 `3felo-os4D0`)은 D+3에서 판단.

### 상대(첼시) 필수 채널 — 고른 3곳과 이유

- **CHELSEA FAN TV**(최대 팬 채널 · 팬캠 다수) · **Rory Jennings**(최대 첼시 팬 논객) · **Football from Above**(첼시 관점 전술 분석 — 「Xabi Alonso's Tactics Were Brilliant, But Not the Result」 12-22 `N8bnmLrCaW8`).
- 이번 회차는 목록만(설명란 기준 · 14편) — 전사는 D+3(YouTube 429로 개별 페이지 접근이 막혔다).

### 전술 글 · 다국어

- **FootballHacking**(12-22): 「Villa retained Jackson as an advanced outlet」(빌라는 잭슨을 전방 출구로 남겨뒀다) · 하프별 xG 1.03/0.33 → 0.39/1.06(FotMob과 같다).
- **SI 평점**: 이스테방은 만잠비·마트센 사이에서 「effectively had to beat two left backs」(사실상 레프트백 둘을 넘어야 했다) — §7 만잠비 수비 두 겹과 **일치**.
- **텔레그래프**: 막판 「stacking two lines behind the ball」(공 뒤에 두 줄을 쌓았다) — 5백 추정과 **부분 일치**(두 줄은 5-4-0/5-3-1 모두 가능).
- **포르투갈어** Trivela 「A expulsão de João Gomes no início da etapa complementar fez o Chelsea se lançar ao ataque」(후반 초 고메스 퇴장으로 첼시가 공격에 몸을 던졌다) · **일본어** FOOTBALL ZONE 「2度のゴール取り消しに助けられながら守備陣が奮闘」(두 번의 골 취소에 도움을 받으며 수비진이 분투했다) · **독일어** kicker 「Dank des doppelten Vorlagengebers Manzambi」(도움 2개의 만잠비 덕에) · **프랑스어(스위스)** watson.ch 「Le Genevois a délivré deux nouvelles passes décisives」(제네바 출신이 도움 2개를 더 올렸다).
- 공백: 스페인어 에메리 1차 인터뷰(Marca·AS·Relevo 검색 0건 — 영어 번역 복제뿐) · 알리송·고메스 본인 포르투갈어 인터뷰 · 카마라 프랑스어 · 마트센 네덜란드어(미검색).

### 미수행 · 한계

- Jacob Tanswell X 직접 열람 실패(로그인) · The Athletic 본문 유료 · 첼시 공식 기사 로그인 리다이렉트 · VAR 취소 사유 1차 출처 없음 · 고메스 징계 경기 수 보도 갈림(1경기 vs 2경기 — 미검증).
- 매체 수치 충돌: Goal 전술판 xG 1.61/1.30 · 점유 72%(FootballHacking)는 FotMob·SofaScore 동시 스냅샷과 달라 채택하지 않았다.

### 출처

빌라 공식 [사전 회견](https://www.avfc.co.uk/news/2026/december/18/prematch-emery-looks-ahead-to-blues-battle/) · [에메리 사후](https://www.avfc.co.uk/news/2026/december/21/postmatch-interview-unai-emery-post-chelsea) · [Sky 리포트](https://www.skysports.com/football/chelsea-vs-aston-villa/report/559598) · [BBC(AOL 재게시)](https://www.aol.co.uk/articles/chelsea-0-2-aston-villa-083123000.html) · [NBC 라이브](https://www.nbcsports.com/soccer/live/chelsea-vs-aston%20villa-live-updates-score-goals-highlights-stats-2026-december-21) · [Sports Mole 알론소 사전](https://www.sportsmole.co.uk/football/chelsea/news/we-will-have-a-word-alonso-admits-concern-over-chelsea-duos-availability_611376.html) · [FootballHacking](https://www.footballhacking.com/p/chelsea-aston-villa-tactical-analysis-premier-league-2627) · [Trivela](https://trivela.com.br/inglaterra/premier-league/alysson-castiga-chelsea-villa-estevao-joao-pedro-ofusca/) · [FOOTBALL ZONE](https://www.football-zone.net/archives/691832) · [kicker](https://www.kicker.de/chelsea-gegen-villa-2026-premier-league-5213424/spielbericht) · [watson.ch](https://watson.ch/fr/sport/football/395603777-manzambi-brille-face-a-chelsea) · 영상 `XjqMPi22VBk` · `M7TySMZrrBQ` · `22MTcJ-6NK0`.

## D+3 추적 (2026-12-24)

**결론: 당일 판정이 뒤집힌 것은 없다(정정 0건). 비어 있던 칸 셋을 채웠다.**

| 열려 있던 것 | D+3 답 | 확실한 정도 |
|---|---|---|
| VAR 취소 사유(§5) | **두 골 모두 오프사이드** — 47:52 네투 → 웰벡 · 73:44 차바리아 → 주앙 페드루 | 높음 — WhoScored 오프사이드 이벤트와 NBC·ESPN 브라질 일치. 리그 공식 설명은 못 찾음 |
| 고메스 징계(D+2에서 1경기 vs 2경기) | **2경기 정지 유력** — 리즈(12-26)·리버풀(12-30) 결장, 본머스(1-2) 복귀. 8월 브라이턴전에 이은 시즌 두 번째 퇴장이라 1경기가 더해진다 | 중간~높음 — RotoWire·Trivela·The False 9 일치, Read Aston Villa만 1경기. 구단·FA 공식 발표 미확인 |
| 다음 경기 LDM | **바클리 예상**(카마라 옆) · 예비안은 맥긴 하강, 보가르드 | 낮음 — RotoWire·The False 9·UTV의 예상일 뿐, 에메리 발언 없음 |

### 당일 판정과 대조

- **78′ 이후 5백(추정) → 유지, 근거 보강.** 독립 서술 3건이 같은 방향이다.
  - 1874: 밍스가 「in the centre of a of a back three」(백3의 가운데 · [24:08])에서 뛰었고, 팀은 「a back five at times」(때때로 백5 · [26:41])였다.
  - Goal: 78′ 밍스 투입으로 백5가 됐고 이것이 「effectively killed the game」(사실상 경기를 끝냈다).
  - Football Overthinker(12-22): 「a 5-3-1 formation」(5-3-1 대형).
  - 실측: 78′ 이후 WS 수비 액션 평균 위치(앞뒤, 좌우 · 0~100 · 좌우 0 = 빌라 오른쪽)는 밍스 (10, 46) · 파우 (24, 69) · 하우드-벨리스 (9, 34) · 완비사카 (13, 15). 각 3~8건이라 표본은 작다.
- **좌측 두 겹 수비 → 상대 쪽에서도 확인.** CHELSEA FAN TV 팬캠은 이스테방에 대해 「When he gets the ball, double him up.」(그가 공을 잡으면 두 명이 붙는다 · [09:44])이 에메리의 계획이었다고 본다.
- **크로스 유도 → 보강.** 첼시 크로스 40회 중 22회가 55′ 이후다(WS). 브라질 채널은 10명 빌라를 「Duas linhas baixas e compactas」(낮고 촘촘한 두 줄 · [03:33])로 설명한다.

### 영상과 실측이 부딪힌 곳 — 실측 채택

| 주장(Football from Above) | 실측 | 처리 |
|---|---|---|
| 이스테방이 중앙에서 「completely free」(완전히 자유로웠다 · [02:04]) | 전반 볼 소유 이벤트 27건 중 중앙 3분의 1 **0건** · 오른쪽 하프스페이스 8건 | 중앙 서술은 채택하지 않음 |
| 전반 중반부터 「abandoned their high press」(높은 압박을 접었다 · [03:34]) | 수비 액션 평균 높이(def_x)는 35.8 → 24.4로 하락, PPDA는 7.4 → 4.3으로 더 강해짐 | 부분 일치 — 쟁점 #17 |
| 차바리아가 올라오면 알리송이 따라가 5-2-3 [02:34] | 알리송 전반 수비 액션 3건 · 수비 액션 평균 높이(def_x) 70 | 이벤트로는 지지되지 않음 — 쟁점 #14 |

### 영상 — 새로 전사·요약한 8편(구현 주장 11행 전부 유지·감시 · 주장 없음 2편)

| 채널 | 제목 | 게시 | 핵심 |
|---|---|---|---|
| UTV | ASTON VILLA BEAT 12 MAN CHELSEA | 12-22 | 카마라 「back to screening the defense」(다시 수비 앞을 가린다 · [13:10]) · 고메스 5.5점 |
| 1874 | Aston Villa stick it to Martinez & Rogers | 12-22 | 고메스는 「not stable enough」(충분히 안정적이지 않다 · [19:34]) · 바클리 선호 |
| UTV | ASTON VILLA v LEEDS UNITED 프리뷰 | 12-23 | LDM은 「it has to be Barkley, right?」(바클리여야 하지 않나 · [28:10]) — 다음 경기 자료라 이 경기에는 묶지 않음 |
| Football from Above(첼시) | Xabi Alonso's Tactics Were Brilliant | 12-22 | 첼시 3-2-5의 중원 수적 우위 · 빌라 압박 구조 변화 |
| Rory Jennings(첼시) | CHELSEA LOSE TO ASTON VILLA! | 12-22 | 알론소가 폭을 넓히지 않고 「packing the area」(박스만 채웠다 · [25:09]) |
| CHELSEA FAN TV(첼시) | Estevao Needs Patience! | 12-22 | 이스테방 두 명 수비 · 귀스토 역할 혼란 |
| Raio-X Tático(포르투갈어) | Brasileiro decide, Chelsea perde com um a mais | 12-23 | 풀백 뒤 직접 공격 · 두 줄 수비 |
| ピッチの答え(일본어) | なぜ10人のヴィラはチェルシーを完封できたのか？ | 12-22 | 추가시간 연속 선방 간격 「わずか0.8秒ほど」(불과 0.8초 정도 · [00:00]) |

- 전부 전사 원문 기준이며 영상 자체는 보지 않았다(auto-caption — 오인식 가능).
- The Villans는 12-22 이후 새 영상이 없다.

### 글 · 다국어

- **Goal 전술판**: 맥긴·만잠비를 「narrow attacking midfielders」(좁게 선 공격형 미드필더)로 보고, 전환 때 카이세도·라비아를 수적으로 눌렀다고 설명한다. 차바리아를 오른쪽 풀백으로 적는 등 오류가 있어 세부 위치는 채택하지 않았다.
- **Jacob Tanswell**: 12-23 Yahoo(Dan Bardell 글)에 만잠비 평가 「His ceiling is so high」(그의 한계는 아주 높다)만 새로 나왔다.
- **스페인어**: Goal España·ysscores만 나왔고 영어 인터뷰의 번역으로 보인다 — 새 정보 0건.
- **포르투갈어**: ESPN 브라질·Trivela가 오프사이드와 2경기 정지를 전한다. 알리송·고메스 본인 인터뷰는 0건.
- **일본어**: sakanowa는 스즈키 평가가 FotMob 7.4와 Football Insider 5점으로 갈렸다고 정리하고, 첼시 세트피스 코치가 코너에서 스즈키를 에워싸는 대책을 썼다고 전한다.
- **프랑스어(스위스)**: RTS·Le Matin은 만잠비가 리그 도움 1위(7개)라고 전한다. 경기 후 인터뷰는 0건. **네덜란드어**: 마트센 반응 0건.

### 게임 구현 · 다음에 볼 것

- 판정은 **추가 관찰** 그대로다. 시즌 정본과 경기 전용 설정은 바꾸지 않았다.
- 5백 수세 프리셋 후보는 근거가 늘었지만 10명 상황이라, 11명 리드 때의 하강 형태(쟁점 #16)와 나눠서 센다.
- 12-26 리즈전에서 볼 것: 실제 LDM 선발(쟁점 #50) · 카마라의 수비 앞 위치 유지(쟁점 #19).

### 미수행 · 시도한 검색

- **Tanswell X**: 열람 실패(HTTP 402). **The Athletic**: 이 경기 새 글을 검색에서 찾지 못했다.
- **첼시 공식 리포트**: 로그인 리다이렉트. **에메리 리즈전 사전 회견**: 12-24 검색 시점에 없음.
- 첼시 채널은 1편씩만 전사했다. CHELSEA FAN TV의 1시간 토론(`-2shXmo_a88`)과 Rory Jennings의 알론소 평가(`ZIgeLVbpMdM`)는 전사하지 않았다.
- 검색어: 영어(전술 분석 · VAR 취소 사유 · 고메스 정지 · Emery Leeds 회견) · 스페인어(análisis táctico · declaraciones Emery) · 포르투갈어(Alysson entrevista · João Gomes suspenso) · 일본어(鈴木彩艶 採点 分析) · 프랑스어(Manzambi interview) · 네덜란드어(Maatsen reactie). 독일어는 새로 검색하지 않았다(D+2에서 kicker 확인).

### 출처

[NBC 라이브](https://www.nbcsports.com/soccer/live/chelsea-vs-aston%20villa-live-updates-score-goals-highlights-stats-2026-december-21) · [ESPN 브라질](https://www.espn.com.br/futebol/premier-league/artigo/_/id/17666444/aston-villa-vence-chelsea-na-premier-league-com-brilho-alysson-ofusca-estevao) · [RotoWire 정지](https://www.rotowire.com/soccer/headlines/joao-gomes-news-receives-two-match-suspension-555039) · [RotoWire 리즈전](https://www.rotowire.com/soccer/article/aston-villa-vs-leeds-prediction-predicted-lineups-team-news-152949) · [The False 9](https://thefalse9.com/2026/12/joao-gomes-red-card-ban-leeds-liverpool-aston-villa-chelsea-21-december.html) · [Read Aston Villa](https://readastonvilla.com/2026/12/22/joao-gomes-aston-villa-red-card-suspension/) · [Trivela](https://trivela.com.br/inglaterra/chelsea-aston-villa-emery-critica-expulsao-injusta-joao-gomes-vitoria/) · [Goal 전술판](https://www.goal.com/en-us/news/chelsea-aston-villa-tactics-board-alysson-double/blt242808e4cff301a8) · [Football Overthinker](https://footballoverthinker.substack.com/p/how-to-win-with-10-men) · [Yahoo](https://sports.yahoo.com/soccer/articles/jacob-tanswell-johan-manzambis-frightening-194939381.html) · [Goal España](https://goal.com/es/noticias/este-es-mi-dia-de-navidad-unai-emery-pide-perdon-a-joao-gomes-por-su-airada-reaccion-en-la-banda-durante-la-victoria-ante-el-chelsea/blt4510e4cd561e6a73) · [sakanowa](https://sakanowa.jp/topics/115613) · [RTS](https://www.rts.ch/articles/2026/article/johan-manzambi-devient-le-meilleur-passeur-de-premier-league-29456285.html) · 영상 `2WySdUzmae0` · `3felo-os4D0` · `uwJQGlMFdjU` · `N8bnmLrCaW8` · `-YzGLAOBH48` · `k_HkLp2SeoM` · `ZE3dz-AtoSk` · `BN_LQjpIl-k`. RotoWire·Trivela·Read Aston Villa·RTS·Goal España는 검색 발췌로만 확인했다.

## D+4 종결 (2026-12-25)

**결론: 게임 구현 판정(추가 관찰)은 그대로다. 당일 서술 두 곳을 정정하고, 빠져 있던 첼시의 전반 변화 하나를 채웠다.**

| 항목 | 판정 |
|---|---|
| 게임 구현 | **유지** — 시즌 정본 변경 없음 · 경기 전용 Counter/Balanced/48 |
| 당일 판정 정정 | **2건**(아래) — 둘 다 「언제 위험했나」에 관한 서술 |
| 리포트 상태 | draft → **complete** — 필수 절 0~10 · 선수 리포트 16명 · 경기 전용 셋업 · 선발 11 처방 · 상대 쪽 영상 확인 |

### 당일 판정 정정

| 당일 서술 | 실제 | 근거 |
|---|---|---|
| §0·§3 「78′부터 첼시가 xG를 쌓기 시작했다」 | **87′부터다.** 55′~87′ 첼시 슈팅은 3개, xG 합계 0.09(오프사이드로 취소된 73:44 골 제외). 78′ 이후 xG 1.05 중 0.92가 두 장면이다 | SofaScore 슈팅 · 시각은 WhoScored |
| §5 「실점에 가까운 장면이 모두 10명 이후」 | **아니다.** 웰벡의 취소된 골은 47:52로, 퇴장(54:45) 전 11명일 때 나왔다 | WhoScored 오프사이드 이벤트 |

위험했던 두 장면:

1. **87:03 바르코(xG 0.29)** — 스즈키 롱킥을 콜윌이 끊은 지 14초 뒤. 완비사카·바클리 투입(87:42·87:52) **전**이다.
2. **91:02~91:16 연속 슈팅 4개(xG 합계 0.63)** — 이스테방 블록 → 팔머 선방 → 웰벡 선방 → 네투 빗나감. 5백으로 바꾼 **뒤**다.

- 따라서 「5백이 버텼다」보다 **「4-4-1과 중앙 수비 3명이 32분을 막았고, 5백 뒤에는 스즈키가 막았다」**가 더 정확하다.
- 5백 수세 프리셋은 시험 후보로 남기되 근거를 낮춰 잡는다.
- 이 경기에는 가설 판정 행이 없어 정정은 관찰 기록(obs#1247)으로 남겼다.

### 새로 채운 것

- **첼시의 전반 변화(§6에 없던 것)**: 0-2 뒤 알론소가 이스테방과 네투의 좌우를 잠깐 바꿨다. 36~42′ 이스테방은 왼쪽에서도 공을 만져 40:38에 그쪽에서 슈팅했고, 네투는 오른쪽에서 만졌다. 후반에는 원래 자리였다.
  - 알론소: 「especially at the end of the first half when when they switch」(특히 전반 막판 둘이 자리를 바꿨을 때 · 12-23 회견 · auto-caption)
- **크로스는 알론소의 계획이었다**: 「Even against 10 men, we knew that it was going to be really important that we will have to uh to to create crosses」(10명을 상대하더라도 크로스를 만들어야 한다는 걸 알고 있었다 · 첼시 공식 채널 · auto-caption). 40회 중 6회만 닿았다.
- **실점 진단**: 「We are conceding from not so difficult and so not so dangerous situations」(어렵지도 위험하지도 않은 상황에서 실점하고 있다 · 12-23 회견 · auto-caption).
- **맥긴**: Tanswell은 맥긴이 공과 떨어진 곳에서도 라비아를 계속 건드렸다고 본다 — 「McGinn was just pushing him」(맥긴이 계속 그를 밀어붙였다 · Bardell 기사 12-23).

### 지연 게시 확인

| 채널 | 새 업로드 | 처리 |
|---|---|---|
| 1874 | 리즈전 프리뷰(12-24) · 성탄 인사 | 프리뷰에 첼시전 회고가 있어 전사·요약 |
| UTV | 리즈전 분석(25:49) | 첼시전은 세트피스 한 줄뿐 — 적재 안 함 |
| The Villans | 리즈전 프리뷰(14:13) | 첼시전은 맥긴이 카마라 옆으로 내려왔다는 한 줄뿐 — 적재 안 함(자막이 일본어 번역본으로만 잡힘) |
| Chelsea FC(공식) | 알론소 경기 직후(12-21) · 코번트리전 사전 회견(12-23) | 앞 회차 미수집분 — 전사·요약 |
| Rory Jennings | 「Is Xabi Alonso Actually Good?」(12-22) | D+3에 미룬 영상 — 전사·요약 |
| CHELSEA FAN TV | 다음 날 패널(12-22 · 1:03:31) | D+3에 미룬 영상 — 전사·요약(앞 27분 전문, 나머지는 빌라전 대목만 읽음) |
| Football from Above | 없음 | — |
| Tanswell | The Athletic 새 글은 검색에 없음 | Bardell 기사 경유 인용만 |

### 자료와 실측이 부딪힌 곳 — 실측 채택

| 주장 | 실측 |
|---|---|
| CHELSEA FAN TV 「between minutes 41 and 92, we generated zero XG」(41분부터 92분까지 우리는 xG를 하나도 만들지 못했다 · auto-caption) | 41~89분 첼시 슈팅 7개 · xG 0.50(SofaScore) |
| 1874: 고메스가 「has been told to stick closer to Kamara against Chelsea」(첼시전에서 카마라에게 더 붙으라는 주문을 받았다 · auto-caption) | 0~36′ 볼 터치 평균 좌우 위치가 카마라 44 · 고메스 78로 떨어져 있다. 공 없는 간격은 이벤트로 알 수 없다 — 쟁점 #20 |
| Tribuna: 10명 빌라는 끝까지 4-4-1 | 78′ 밍스 투입 뒤 중앙 수비 3명(추정) — 매체 서술 3건과도 다르다 |

- Tribuna(12-24)의 「높은 풀백 뒤가 비었고, 답은 크로스뿐이었다」는 이 리포트 §2·§4와 같은 방향이다. 첼시 크로스를 41회로 적어 우리 값(40회)과 1회 다르다.
- Last Word on Sports(12-22)는 두 실점을 E. 마르티네스와 콜윌의 개인 실수로 본다. §4의 구조 설명과 함께 둔다.

### 해설 최종본 점검

| 절 | 판정 |
|---|---|
| 0 · 3 · 5 | 위 정정 2건을 함께 읽는다. §5의 VAR 사유는 D+3에서 채웠다(둘 다 오프사이드) |
| 1 | 맞음 — 예고 ↔ 실제: 빌라 일치 · 첼시 부분 일치 |
| 2 · 4 · 7 · 8 | 맞음 |
| 6 | 이스테방·네투 자리 교환을 더한다 |
| 9 | 유지 — 5백 프리셋 근거만 낮춘다 |

### 다음 경기(12-26 리즈 홈)로 넘기는 것

1. 고메스 자리 — 바클리 예상이 많지만 에메리 발언은 없다(쟁점 #50).
2. 고레츠카는 며칠 안에 팀 훈련 합류 예상, 린델뢰프는 리즈전 결장(에메리 12-24 회견 · SportsJOE 전달).
3. 뒤를 덜 비우는 팀에게도 Counter가 통하나.

### 캐러셀

- 한국어판: 경기 특화 2장(10명의 수비 · VAR 취소 2골) · 인터뷰 2장(에메리 · 알론소) · 선수 16명 「왜」.
- 영문 세팅판(`setup/`): 6장. 첼시전 전용 전술 코드가 없어 기본 코드 `iX6kp&NaeCXi`에서 바꾸는 방식으로 썼다.
- 알론소 사진: Wikimedia Commons 「Los Caminos del fútbol. Xabi Alonso (39666778464) (cropped).jpg」 · DONOSTIA KULTURA · CC BY-SA 2.0.
- 영문 20장판은 만들지 않았고 인스타는 열지 않았다.

### 미수행 · 한계

- Tanswell X는 이번에 열지 않았다(D+3에서 HTTP 402). The Athletic 분석 기사와 고메스 정지의 구단·FA 공식 발표는 끝내 확보하지 못했다.
- 이번 회차 새 검색은 영어만 했다. 스페인어·포르투갈어·일본어·프랑스어·네덜란드어는 D+3, 독일어는 D+2에서 확인했다.
- 영상은 전사만 읽었다. 78′ 이후 형태는 이벤트 위치 추정이다.

### 출처

[Tribuna](https://tribuna.com/en/blogs/why-chelsea-cant-convert-a-man-advantage/) · [Yahoo — Tanswell의 맥긴 평](https://sports.yahoo.com/soccer/articles/jacob-tanswell-john-mcginn-set-173148092.html) · [Last Word on Sports](https://lastwordonsports.com/football/2026/12/22/chelsea-vs-aston-villa-2-reasons-loss/) · [SportsJOE](https://www.sportsjoe.ie/football/unai-emery-villa-park-367995) · [빌라 공식 리즈전 사전 회견](https://www.avfc.co.uk/news/2026/december/24/prematch-emery-on-boxing-day-bout-against-leeds/) · 영상 `AZZ38j2r0Gg` · `X7lyWABa-iw` · `mCLV7DTh9cE` · `ZIgeLVbpMdM` · `-2shXmo_a88`
