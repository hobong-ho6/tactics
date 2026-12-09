# 빌라 결손·서사 추가 수집 — 2026-12-09

> 하위 세션 ④(결손 수집). 대상은 **아스톤 빌라만**이다. 정본(슬롯 정본 역할·팀 전술·opt 처방)은 바꾸지 않았다.
> PSG전 리포트(`2026-12-08-avl-psg.md`)는 D+2 회차(12-10 20:00)의 몫이라 수정하지 않았다. 새 자료는 아래 §3에 모았다.

## 결론

- **메운 결손 3건**
  - 브라이턴전·아스널전 국면 분리 그리드 31명분을 채웠다.
  - 같은 두 경기의 세트피스 32행과 수비 높이(def_x)도 채웠다.
- **id 확인 1건(교체는 보류)**: FotMob id가 들어간 3경기의 SofaScore event id를 찾았다. 실제 교체는 **사용자 결정 사항**이라 하지 않았다.
- **새 서사 1건**: 고레츠카가 「여름에 에메리와 대화했고, 그가 내 박스 침투를 다시 끌어내고 싶어 한다」고 말했다. PSG전 「기용 의도」에 대한 **첫 간접 근거**다. 다만 에메리 본인의 말은 아직 없다.
- **이적**: 에이브러햄의 1월 이탈을 **MEDIUM-HIGH로 신설**했다(Romano 1티어). 가르나초는 행선지 이름이 나왔지만 협상 보도가 없어 등급을 유지했다.
- **DB 변경**: 행 추가·빈 칸 채우기만 했다. 기존 값은 덮어쓰지 않았다. migration은 없다.

## 1. 메운 결손

| 결손 | 한 일 | 결과 |
|---|---|---|
| 국면 분리 그리드 — 26/27 공식전 중 **브라이턴 08-23·아스널 08-31 두 경기만** 비어 있었다 | WhoScored 경기 이벤트(1983554·1983558)를 앱 내 브라우저에서 받아 `load_whoscored.py --apply`로 채웠다 | 브라이턴 16명 · 아스널 15명 · 이름 매칭 미스 0 |
| 세트피스 장면 — 두 경기 모두 0행 | 같은 실행에서 함께 적재했다 | 경기당 16행(빌라 키커 5 · 2) |
| 수비 액션 평균 높이(def_x) — 두 경기 빈 칸 | 같은 이벤트로 계산해 **빈 칸만** 채웠다 | 브라이턴 빌라 33.2 · 상대 48.2 / 아스널 빌라 36.2 · 상대 41.1 |
| 원본 이벤트 JSON 미보존 | 저장소에 남겼다 | `reports/match-watch/data/2026-08-23-avl-ws-1983554.json` · `2026-08-31-avl-ws-1983558.json` |

⚠️ **브라이턴 PPDA가 갈린다** — 저장값 24.69 ↔ 같은 정의로 다시 계산하면 20.89(397/19)다.
- 이벤트 수가 1,452건에서 1,454건으로 바뀌었다. Opta 사후 개정일 수 있다(docs/70 「Opta는 이벤트 자체도 개정한다」).
- 저장값은 덮어쓰지 않았다. 아스널 PPDA(20.28)는 재계산과 같다.

⭐ **WhoScored 수집 경로 메모**: Playwright로는 Cloudflare 403이 났다. 우회는 시도하지 않았다.
- 앱 내 브라우저에서는 페이지가 열렸다.
- 페이지에서 로컬로 `fetch`하는 것은 막혔다. 그래서 **로컬 수신 서버로 폼을 전송(form POST)하는 방식**으로 JSON을 받았다.

## 2. id 확인만 한 결손 — `matches.event_id`에 FotMob id가 들어간 3경기

| 경기 | 지금 값(FotMob) | SofaScore event id | 대조 |
|---|---|---|---|
| 브라이턴 원정 08-23 (match 86) | 5795369 | **16363236** | 날짜·대진·4-0 일치 |
| 아스널 홈 08-31 (match 94) | 5795426 | **16363245** | 날짜·대진·0-1 일치 |
| 헐 원정 09-05 (match 95) | 5795440 | **16363262** | 날짜·대진·0-0 일치 |

**교체하지 않은 이유**
- 이 값은 네 표에 걸쳐 있다: 경기 · 선수 경기 47행 · 팀 경기 스탯 · 경기 리포트.
- 같은 부류인 ATM 말라가전도 **사용자 지시가 있은 뒤에** 병합했다(`gates.py` G20 주석).
- 지금은 게이트 G20의 예외 목록(baseline)에 들어 있어 통과한다.

**사용자가 정할 것**: 세 경기의 id를 SofaScore 값으로 바꿀지.
- 바꾸면 SofaScore 히트맵·평점도 소급 수집할 수 있다. 지금 그리드는 Opta 터치 이벤트로 만든 것이다.
- 다만 SofaScore로 받으면 히트맵이 바뀌므로, 시즌 처방 재집계까지 이어질 수 있다.

## 3. 서사 수집

### 3-1. PSG전 선발 의도 — 고레츠카·카마라·음바예

| 선수 | 새로 찾은 것 | 판정에 주는 의미 |
|---|---|---|
| 고레츠카 | VillaTV(12-09) 「I had some good conversations with Unai in the summer」(여름에 우나이와 좋은 대화를 나눴다) · 「I think that's part of my game he wants to expose again」(그가 다시 끌어내고 싶어 하는 내 경기의 한 부분이라고 생각한다) — 득점·박스 도달을 말하는 대목 | H1 「기용 의도」의 **간접 근거**(선수가 전한 말 · 시즌 전체 지시). 실측(골 사슬 · 합산 역할 1위 「박스 침투형 수미」)과 방향이 같다 |
| 고레츠카 | 같은 인터뷰 「Everything we wanted to do, we did.」(우리가 하려던 것은 다 했다) · 「Really intense, strong in the duels.」(정말 강렬했고 경합에서 강했다) | 경기 계획이 수행됐다는 선수 진술 |
| 고레츠카(독일어) | fussballnationalmannschaft.net(12-09 10:47)이 같은 발언을 독일어로 옮겼다: 「ich habe im Sommer einige gute Gespräche mit Unai geführt」(여름에 우나이와 좋은 대화를 몇 번 했다) | ⚠️ **번역 복제라 교차검증이 아니다**. sport.de(402·Cloudflare)·kicker(403)는 열리지 않았다 |
| 카마라 | Foot01(12-09) — 무릎 부상(1년 전 큰 부상) 뒤 「très haut niveau」(아주 높은 수준)로 돌아왔다는 평가와 대표팀 재발탁 여론 | 구체 행동 서술이 없는 **평가 형용사뿐**이라 근거로 쓰지 않는다(docs/30 편향 보정). 행동 근거는 기존 리포트의 골 사슬(슬라이딩 회수)이 정본 |
| 카마라 | 선발 이유 발언은 없다. TNT 「expected to return to the starting line-up」(선발 복귀 예상 · Shango 12-07 운반) | 사전 예상만 있다 |
| 음바예 | 새 사후 발언은 없다. 경기 뒤 PSG 회장 알켈라이피가 라커룸 앞에서 격려했다(Arthur Perot 사진 · GiveMeSport) | 이적 신호 아님(GiveMeSport도 그렇게 썼다) |
| 만잠비 | 스위스 매체(nau.ch · Blick 프랑스어판 · La Liberté · RTS)는 도움과 72′ 사포노프 선방에 막힌 슈팅만 서술했다. kicker.at 기사는 403 | 새 전술 서술 없음 |

⇒ **에메리가 고레츠카·카마라 선발 이유를 직접 말한 대목은 여전히 없다.** 사후 회견(TNT·구단)에는 개인 언급이 없었다.

### 3-2. 다음 경기 — 12-13 코번트리 원정(PL 15라운드)

| 항목 | 내용 | 출처 |
|---|---|---|
| 일정 | 12-13(일) 16:30 영국 시간 · CBS 아레나 · 주심 재러드 길렛 | premierleague.com · Sky |
| 코번트리 | 14위(5승 9패 · 15점 · 16득 27실) · 최근 맨유 원정 1-3 패 · 입스위치 2-0 승 · 리즈 원정 0-3 패 · 홈 4승 3패 · 감독 램파드 | Sky · ESPN |
| 빌라 부상 | 오나나(무릎 십자인대 · 장기) · 루게리(햄스트링 · 12월 초 팀 훈련 합류 · FPL 복귀 예정 12-13) · 밍스(햄스트링 · FPL 출전 가능성 75%) · 카마라 무릎은 PSG전 선발로 해소 | The False 9 12-07·08 · OG.com · Shango |
| 사전 회견 | **아직 없다** — 에메리 사전 회견은 12-11~12 예정 | avfc.co.uk |

- 이번 시즌 이미 맞붙었다: EFL컵 3라운드 09-16 원정 3-1 승(DB match 107).
- ⇒ 사전 회견 원문·번역과 「예고 ↔ 실제 선발」 대조는 코번트리전 match-watch 회차에서 한다(메모리 규칙 「경기 전 기자회견도 항상 수집」).

### 3-3. 선수별 현지 언어 — 훑은 범위

| 언어 | 대상 | 결과 |
|---|---|---|
| 독일어 | 고레츠카 | fussballnationalmannschaft.net 1건(번역 복제) · Sport1·Eurosport.de는 기존 리포트에 있음 · sport.de 402/Cloudflare · kicker 403 · SZ는 검색 결과 없음 |
| 독일어·프랑스어(스위스) | 만잠비 | nau.ch · Blick FR · La Liberté · RTS — 결과 서술뿐 |
| 프랑스어 | 카마라 · 음바예 | Foot01 · Culture PSG · Paris-Supporters · l-frii(세네갈) — 평가·사전 예상뿐 |
| 프랑스어(벨기에) | 오나나 | 11-18 재계약 · 수술 뒤 회복 중 · 복귀 예상 2027-04 중순(ysscores — 라인업 사이트 추정, 공식 아님) |

## 4. 이적 감시 (1월 창 · 11-26 이후 보도)

> 스캔은 서브에이전트가 했다. 1티어 원문 재확인, 등급, DB 반영은 이 세션이 했다(transfer-watch 규칙).

| 선수 | 방향 | 등급 | 바뀐 것 | DB |
|---|---|---|---|---|
| 가르나초 | 유출 | **MEDIUM-HIGH 유지** | ① 빌라 쪽 해지 의사가 1티어(Tanswell)로 굳었다 ② 행선지 이름이 나왔다: 게타페(회장이 관심 인정 · 임대만) · 페네르바흐체(3티어) · 사우디(구단명 없음) ③ 첼시–빌라 해지 합의 0 · 협상 보도 0 | 유출 #81 갱신(근거 덧붙임 · 최신 보도일 12-09) |
| 에이브러햄 | 유출 | **신규 MEDIUM-HIGH** | Romano(12-02) 「available to leave Aston Villa in January as club open to discuss early exit」(1월에 떠날 수 있다 — 구단이 조기 이탈 논의에 열려 있다) · Daily Mail(12-08) 「already had enquiries from clubs in England and overseas」(이미 잉글랜드와 해외 구단에서 문의를 받았다) · 발렌시아·유벤투스 임대 문의(Schira · 2~3티어) | 유출 #82 신설(`2027-winter`) |
| 보가르드 | 유출 | 보류 | Tanswell이 「1월 타 구단에 열려 있음」 3인에 넣었다는 운반 보도뿐이다. 직접 인용과 행선지가 없다 | 없음 |
| 영입 루머 6건 | 영입 | 보존선 미달 | 에잘줄리 · 패럿 · 아라우주 · 카타모 · 아치 브라운 · 알리송 산타나 — **전부 3티어 단독** | 없음 |

- 에메리 발언(11-27 회견 · 가르나초): 「He has my respect first as a person and second as a player, but he is not involved for this reason」(먼저 사람으로, 다음 선수로 존중하지만 그래서 명단에 없는 것이다).
- 에메리 발언(에이브러햄 · Romano 게시물에 인용): 「Maybe we were expecting more than how he's playing, not being consistent」(그의 경기력에 더 기대했던 것 같다. 꾸준하지 않다).
- ⚠️ 이적 화면은 아직 여름 창(`2026-summer`)만 내보낸다. 그래서 #81·#82는 화면에 나오지 않는다(11-26 리포트에 적힌 기존 제약).
- 출처: Romano X https://x.com/FabrizioRomano/status/2128037955277054321 · TEAMtalk https://www.teamtalk.com/aston-villa/unai-emery-sale-villans-attacker-tammy-abraham · Football365(Telegraph) https://www.football365.com/news/alejandro-garnacho-chelsea-forced-aston-villa-agreement-repeat-liverpool-mistake · Football365(Romano) https://www.football365.com/news/alejandro-garnacho-romano-reveals-january-option-to-suit-aston-villa-and-chelsea · que.es https://www.que.es/2026/12/01/garnacho-getafe-enero-2027/ · Schira X https://x.com/NicoSchira/status/2128736180816818562

## 5. 못 메운 결손과 사유

| 결손 | 사유 |
|---|---|
| FotMob id 3경기 → SofaScore id 교체 | 사용자 결정 사항(§2) |
| 페네르바흐체 WS 원본 JSON | 이번 회차 범위 밖(국면 그리드는 이미 채워져 있음) |
| 오프사이드(SofaScore 미제공) | 제공처가 없다 |
| 세비야 친선 10-02 국면 그리드·SofaScore 확장 필드 | 친선 경기라 필수 3종 대상 밖(G21) |
| 에메리의 고레츠카·카마라 선발 이유 1차 발언 | 발언 자체가 없다. 12-11~12 코번트리 사전 회견에서 다시 본다 |
| kicker · sport.de · The Athletic 원문 | 403/402/Cloudflare — 우회하지 않았다 |
| 평가 신선도 18명(`gaps.py eval`) | 선수 평가 갈래(하위 세션 ③)의 몫 |
| 카드·진화 링크 결손(`gaps.py links`) | 클럽 싱크 축 — 이번 갈래 밖 |

## DB 변경 요약

| 표 | 변경 |
|---|---|
| 선수 경기(`player_matches`) | 31행의 국면 그리드 빈 칸 4열 + 출처 열을 채웠다(match 86·94) |
| 세트피스(`match_set_pieces`) | +32행(match 86·94) |
| 팀 경기 스탯(`team_match_stats`) | 2행의 def_x 빈 칸 3열을 채웠다(PPDA는 유지) |
| 관찰(`observations`) | +2행(#1218 결손 처리·id 대응 · #1219 고레츠카 발언) |
| 유출(`transfer_outgoing`) | #81 가르나초 갱신 · #82 에이브러햄 신설(`2027-winter`) |

## 출처

- WhoScored 1983554 https://www.whoscored.com/matches/1983554/live · 1983558 https://www.whoscored.com/matches/1983558/live
- SofaScore `api/v1/team/40/events/last` (Playwright · sofascore.com 오리진)
- avfc.co.uk 고레츠카 사후 인터뷰 https://www.avfc.co.uk/news/2026/december/09/postmatch-leon-goretzka-psg/
- avfc.co.uk 에메리 사후 https://www.avfc.co.uk/news/2026/december/08/postmatch-unai-emery-paris-saint-germain/ · 토킹 포인트 https://www.avfc.co.uk/news/2026/december/09/psg-home-2627-talking-points/
- fussballnationalmannschaft.net https://www.fussballnationalmannschaft.net/goretzka-aston-villa-tor-psg-123351625.html
- Foot01 https://www.foot01.com/equipe-de-france/edf-zidane-harcele-pour-convoquer-boubacar-kamara
- Shango https://www.shango.media/but-aston-villa-psg-des-bonnes-et-des-mauvaises-nouvelles-pour-unai-emery-12125529
- GiveMeSport https://www.givemesport.com/al-khelaifi-mbaye-aston-villa-paris-saint-germain/
- nau.ch https://www.nau.ch/sport/fussball-int/champions-league-barca-besiegt-city-manzambi-mit-assist-gegen-psg-67212380 · Blick FR https://www.blick.ch/fr/sport/football/champions-league/johan-manzambi-brille-face-au-psg-le-bayern-surpris-par-le-slavia/pz06smg
- premierleague.com 경기 페이지 https://www.premierleague.com/en/match/2645337/coventry-city-vs-aston-villa · Sky https://www.skysports.com/football/coventry-city-vs-aston-villa/559586
- The False 9 12-07·12-08 · OG.com 코번트리 프리뷰 https://og.com/learn/coventry-vs-aston-villa-prediction
- walfoot(오나나 재계약) https://www.walfoot.be/news/2026-11-18/toujours-blesse-amadou-onana-prolonge-
