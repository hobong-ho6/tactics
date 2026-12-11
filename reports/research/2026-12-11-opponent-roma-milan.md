# AS 로마(신규) · AC 밀란(갱신) — 26/27 전술 개요 · FC27 구현 · 베스트 11 (2026-12-11)

> 범위: 개요 수준 + DB 등록(migration 149 — ROM 신규 · MIL 11-18 등록분 갱신). 선례: [밀란 11-18](2026-11-18-opponent-milan.md).
> ⚠️ 선수 실측(히트맵)은 수집하지 않아 적합도가 없다(자리표시 그리드).
> 근거 등급(불변규칙 12): **C** = 실측 수치(라인업·순위·PPDA) · **D** = 서술 해석. 칸별 역할은 전부 D다.
> 선수 id·국적·생년·부상 표시: FotMob 팀 스쿼드 페이지(2026-12-11).

**결론**

| 팀 | 감독 | 순위 | FC27 팀 설정 |
|---|---|---|---|
| 로마 | 가스페리니(2년차) | 2위 · 승점 33 | **3-4-2-1 · Balanced · High · 70** |
| 밀란 | 아모림 | 4위 · 승점 33 (2위와 동점) | **3-4-2-1 · Short Passing · Balanced · 58** (백3 복귀) |

**조사 언어**

| 구분 | 내용 |
|---|---|
| 사용 | 이탈리아어(주) · 영어 · 포르투갈어(아모림 모국어 — A Bola·SAPO) |
| 생략 | 가스페리니 모국어 = 이탈리아어라 따로 없음. 스페인어·네덜란드어(술레·디발라·말런 모국어)는 팀 개요 범위라 생략 |
| 주의 | 라인업은 여러 매체가 같은 공식 발표를 옮긴 것이라 교차검증으로 세지 않았다 |

---

## 1. AS 로마 (신규)

### 한눈에 보기

| 항목 | 값 | 등급 |
|---|---|---|
| 감독 | **잔 피에로 가스페리니** — 2025-06-06 공식 선임(계약 2028-06) · 26/27은 2년차 | C |
| 리그 | 14R **2위** · 승점 33 (10승 3무 1패 · 득실 +28) · 1위 라치오 36 | C |
| 최근 흐름 | 리그 5연승 → **볼로냐 0-1 (12-04, 체제 리그 첫 패 · 6명 로테이션 · 말런 PK 실축)** | C |
| 챔피언스리그 | PSG 원정 무 · 스포르팅 0-0 (12-08) · 플레이오프권 경계 | C |
| 다음 경기 | 라치오 더비 12-13 (1위 결정전) · 밀란 2027-01-09 | C |
| 형태 | 3-4-2-1 고정. 빌드업은 4-1-4-1, 최대 공격은 3-2-5 | C(선발 표기)/D |
| PPDA | **8.88 · 리그 3위** (11R) · 9월 말 8.54로 유럽 5대 리그 1위 | C (산출사 상이) |
| **FC27 팀 설정** | **3-4-2-1 · Balanced · High · 70** | C/D |

### 전술 특성

- **압박:** 전방 대인 압박을 걸고 뒤쪽 수적 동수를 감수한다. 상대가 볼을 뒤로 돌리면 그걸 신호로 라인을 끌어올린다.
  - 「accettava, come di consueto, la parità numerica in zona arretrata」(늘 그렇듯 뒤쪽 수적 동수를 받아들였다 · 울티모 우오모 코모전)
  - 파이널 서드 볼 회수 경기당 5.5회 리그 1위 · 하이 턴오버 70 · 압박에서 나온 슈팅 19 (11R · C)
- **라인:** 하프라인 근처까지 올린다. 윙백이 깊이 튀어나가고 키퍼가 뒷공간을 맡는다(D).
- **빌드업:** 키퍼·센터백으로 압박을 끌어낸 뒤 라인을 통과한다. 상대가 내려앉으면 순환하며 하프스페이스로 침투한다(D).
  - 「Il principio fondamentale è quello del sovraccarico di zona」(기본 원리는 지역 과부하다 · 아소아날리스티)
- **공격 패턴:**
  - 원톱의 배후 침투
  - 2선 도착 크로스
  - 하프스페이스 고립
  - 세트피스
  - 왼쪽 웨슬레이가 주 출구, 오른쪽 룰리는 균형형(D)
- **약점:**
  - 라인이 정리되기 전의 역습
  - 중앙이 닫히면 크로스·세트피스에 의존
  - 넓은 공간의 1대1과 라인 뒤 볼
  - 압박 강도가 높아 체력·카드 부담이 큼
  - 「uno stile ad alto rischio e media ricompensa」(고위험·중간 보상의 스타일 · 아소아날리스티)
- **감독 발언 (12-08 스포르팅전 뒤):**
  - 「Dybala e Soulé non possono giocare nella stessa mattonella.」(디발라와 술레는 같은 구역에서 함께 뛸 수 없다 · 둘 다 왼발)
  - 「Anche sui calci piazzati non siamo stati bravi come altre volte.」(세트피스에서도 평소만큼 잘하지 못했다)
  - 「I margini di errore diventano sempre meno.」(실수 여유가 점점 줄어든다)

### FC27 구현안

| 항목 | 값 | 등급 |
|---|---|---|
| 포메이션 | 3-4-2-1 (최근 공식 선발 3경기 모두 같은 표기) | C |
| 빌드업 | Balanced (배후 침투와 내려와 받기를 섞음) | D |
| 수비 접근 | **High** | C |
| 라인 | 70 (High 대역 62~72의 상단) | D |

⚠️ **수비 접근: 초안 Aggressive → High로 바꿈**
- 팀 설정 규칙(core/team_settings)은 Aggressive를 쓰려면 카운터프레스(볼 잃은 직후 회수) 실측을 요구한다. 그 실측이 없다.
- PPDA 8.54~8.88은 다른 산출사 값이고, 규칙상 High(≤8)와 Balanced 상단의 경계다.
- 파이널 서드 회수 리그 1위를 근거로 High를 택했다.

| 칸 | 역할 · 포커스 | 선수 | 메모 |
|---|---|---|---|
| GK | Sweeper Keeper · Balanced | 스빌라르 | 높은 라인의 뒷공간 커버 |
| RCB | Stopper · Aggressive | 발레르디 / 만치니 | 대인으로 앞으로 나가 막음 |
| CCB | Defender · Defend | 은디카 | 커버 |
| LCB | Wide Back · Support | 에르모소 | 측면 전진 · 스포르텔라테는 「가장 치명적인 전술 무기」로 평가 |
| RM | Wide Midfielder · Support | 룰리 / 몰리나 | 균형형 윙백 |
| LM | Winger · Attack | 웨슬레이 (결장 시 몰리나 → Wide Midfielder · Support) | 주 출구 |
| RCM | Deep-Lying Playmaker · Build-Up | 크리스탄테 | 내려와 4-1-4-1을 만듦 |
| LCM | Box-to-Box · Ball-Winning | 코네 | 압박 볼륨 담당 |
| RAM | Half-Winger · Attack | 술레 | 몬차전 2골 · 왼발로 오른쪽 |
| LAM | Playmaker · Roaming | 모라 (대안 디발라 → Classic 10 · Attack) | 최근 선발 고정 |
| ST | Advanced Forward · Attack | 말런 | 배후 침투 · 빌라 출신(1월 임대 → 완전 이적) |

### 결장 · 로테이션

| 구분 | 내용 |
|---|---|
| 결장 | 웨슬레이(근육 · 1월 초) · 렌슈(내전근 2도 · 12월 말) · 펠레그리니(반건양근 · 12월 말) |
| 의문 | 만치니(훈련 중 염좌 · 더비 출전 의문) |
| 로테이션 자원 | 디발라 · 카스트로 · 데 룬 · 피실리 · 쿨리에라키스 · 길라르디 |

**최근 공식 라인업 3경기**

| 날짜 | 경기 | 선발 |
|---|---|---|
| 11-29 | 몬차 4-0 | 스빌라르; 발레르디, 은디카, 에르모소; 룰리, 크리스탄테, 코네, 웨슬레이; 술레, 모라; 말런 |
| 12-04 | 볼로냐 0-1 | 스빌라르; 만치니, 발레르디, 쿨리에라키스; 몰리나, 크리스탄테, 데 룬, 웨슬레이(14′ 룰리); 디발라, 모라; 카스트로 |
| 12-08 | 스포르팅 0-0 | 스빌라르; 발레르디, 은디카, 에르모소; 룰리, 크리스탄테, 코네, 몰리나; 술레, 모라; 말런 |

---

## 2. AC 밀란 (11-18 보고서 갱신)

### 11-18 대비 변경점

| 항목 | 11-18 | 현재 (12-11) | 판정 |
|---|---|---|---|
| 순위 | 11R 4위 · 승점 24 | 14R **4위 · 승점 33**, 2·3위 로마·인테르와 동점 · 10승 3무 1패 · 30득점 14실점 | 갱신 |
| 리그 흐름 | — | 프로시노네 5-1 (11-22) → 칼리아리 1-0 (11-30) → 파르마 1-0 (12-06) · 리그 5연승 | 신규 |
| 유로파리그 | 1승 3패 · 28위 | 올림피아코스 승 + 선덜랜드 3-0 (12-10) → 9점 · 14위 · 플레이오프권 | 갱신 |
| 형태 | 백4 (4-4-1-1) | 11-22까지 4-4-1-1 → **11-30부터 다시 3-4-2-1** | ⚠️ 변경 |
| FC27 포메이션 | 4-2-3-1 Wide | **3-4-2-1** (대안 4-2-3-1 Wide) | ⚠️ 변경 |
| 토모리 | 결장 | 복귀 · 12-06 백3 오른쪽 선발 | 변경 |
| 로프터스치크 | 결장 | 팀 훈련 복귀 단계 (FotMob 「Back in training」) | 진행 중 |
| 가비아 | 결장 | 여전히 결장 (햄스트링 · 1월 초) | 유지 |
| 새 결장 | — | **라비오 1월 초까지** · 질라(무릎 건염 · 의문) | ⚠️ 신규 |
| PPDA | 11.25 · 5위 (9월) | 갱신치를 찾지 못함 | 유지 · 낡은 값 |

### 한눈에 보기

| 항목 | 값 | 등급 |
|---|---|---|
| 감독 | 후벵 아모림 (유지) · 14경기 만에 리그 10승은 구단 최단 (A Bola) | C |
| 순위 | 4위 · 승점 33 · 득실 +16 | C |
| 형태 | 3-4-2-1. 경기마다 백3·백4를 오간다는 보도가 있음 | C/D |
| **FC27 팀 설정** | **3-4-2-1 · Short Passing · Balanced · 58** | D (PPDA는 낡은 C) |

### 전술 특성

- **그대로인 것:**
  - 짧은 빌드업
  - 측면 압박 트랩
  - 오른쪽 모레이라 축
  - 풀리시치가 압박 첫 줄
  - 리드 뒤 라인이 내려가는 약점
- **센터백 역할 재정의:** 파르마전 뒤 아모림의 설명이다. 초반에 문제였던 파블로비치의 전진 드리블을 줄였다.
  - 「I tre difensori sono i tre difensori: il loro compito è difendere le transizioni」(세 수비수는 수비수다, 그들의 일은 전환을 막는 것이다 · MilanNews 12-06)
- **중원 문제:** 라비오를 3선에 세우면 왼쪽 바깥으로 빠져 중앙이 빈다(베르고미 · 올림피아코스전). 2선 침투에서 위력이 크고, 리그 8경기 연속 공격포인트를 기록하다가 다쳤다.
- **라비오 결장 대응** (코리에레 델로 스포르트 12-09 「soluzione iper offensiva」(초공격적 해법)):
  - 공격형: 모드리치·무사 + 풀리시치·모레이라 + 시세 또는 허친슨
  - 3미들: 자샤리 투입
- **감독 발언:** 「stiamo migliorando e arrivano anche risultati」(나아지고 있고 결과도 따라오고 있다 · ANSA 12-10 헤드라인 — 본문 원문은 확인하지 못함)
- **포르투갈어 보도:** A Bola·SAPO는 경기 결과와 기록 중심이었다. 전술 발언 원문은 찾지 못했다.

### FC27 구현안

| 항목 | 값 | 등급 |
|---|---|---|
| 포메이션 | 3-4-2-1 (최근 리그 2경기 + 유로파 1경기) | C |
| 빌드업 | Short Passing (유지) | D |
| 수비 접근 · 라인 | Balanced · 58 (유지) | C(9월 PPDA) · D |

| 칸 | 역할 · 포커스 | 선수 | 메모 |
|---|---|---|---|
| GK | Sweeper Keeper · Build-Up | 메냥 | 유지 |
| RCB | Stopper · Balanced | 토모리 (질라 복귀 시 질라) | |
| CCB | Defender · Defend | 데 빈터 | |
| LCB | Ball-Playing Defender · Defend | 파블로비치 / 디아와라 | 감독 발언대로 전진은 줄임 |
| RM | Winger · Balanced | 모레이라 (허친슨) | 칼리아리전 골대 강타 |
| RCM | Box-to-Box · Ball-Winning | 무사 | 「대체 불가」 평가 (피아네타 밀란) |
| LCM | Deep-Lying Playmaker · Build-Up | 모드리치 / 자샤리 | 자샤리는 선덜랜드전 평점 8.5 |
| LM | Wide Midfielder · Support | 바르테사기 | |
| LAM | Shadow Striker · Attack | 라비오 → 결장 중에는 시세 (Half-Winger · Attack) | |
| RAM | Half-Winger · Balanced | 풀리시치 | |
| ST | Advanced Forward · Attack | 곤살루 하무스 | 선덜랜드전 골 |

### 결장 · 로테이션

| 구분 | 내용 |
|---|---|
| 결장 | 라비오(1월 초) · 살레마커르스(발목 수술 · 1월 중순) · 추쿠에제(고관절 건 · 1월 중순) · 가비아(1월 초) · 질라(무릎 건염 · 의문) |
| 복귀 | 토모리 · 모드리치 · 파블로비치 · 바르테사기 · 로프터스치크(팀 훈련 단계) |
| 로테이션 자원 | 자샤리 · 허친슨 · 시세 · 카마르다(12-10 첫 골) · 테라차노 · 에스투피냔 |
| 다음 일정 | 나폴리 12-12 · 코모 12-18 · 로마 01-09 |

**최근 공식 라인업 3경기**

| 날짜 | 경기 | 형태 | 선발 |
|---|---|---|---|
| 11-22 | 프로시노네 5-1 | 4-4-1-1 | 메냥; 질라, 데 빈터, 디아와라, 바르테사기; 모레이라, 무사, 모드리치, 풀리시치; 라비오; 하무스 |
| 11-30 | 칼리아리 1-0 | 3-4-2-1 | 메냥; 질라, 데 빈터, 디아와라; 허친슨, 자샤리, 무사, 모레이라; 라비오, 풀리시치; 하무스 |
| 12-06 | 파르마 1-0 | 3-4-2-1 | 메냥; 토모리, 데 빈터, 디아와라; 모레이라, 모드리치, 무사, 바르테사기; 라비오, 풀리시치; 하무스 |

---

## 3. 보유 FUT 카드와 겹치는 선수

| 선수 | 팀 | 이 팀에서의 역할 | 현재 상태 |
|---|---|---|---|
| 술레 | 로마 | 오른쪽 공격형 미드(RAM) · 왼발 · 몬차전 2골 | 선발 |
| 곤살루 하무스 | 밀란 | 원톱(ST) · 내려와 받기와 배후 침투 | 선발 |
| 풀리시치 | 밀란 | 공격형 미드(RAM) · 압박 첫 줄 · 득점원 | 선발 |
| 라비오 | 밀란 | 왼쪽 공격형 미드(LAM) · 2선 침투 | 1월 초까지 결장 |
| 디에고 모레이라 | 밀란 | 오른쪽 윙백·윙어(RM) · 왼발 | 선발 |
| 로프터스치크 | 밀란 | 이번 시즌 주전 기록 없음 | 팀 훈련 복귀 단계 |

- 나머지 보유 카드 17장은 두 팀 소속이 아니다.
- 보유 카드 버전의 소속 팀이 실제 팀과 같은지는 확인하지 않았다.

---

## 확인하지 못한 것

- 밀란의 11월 이후 PPDA
- 밀란 올림피아코스전의 정확한 날짜와 라인업
- 로마의 챔피언스리그 리그 페이즈 현재 순위 · PSG전 날짜
- 아모림 선덜랜드전 발언 본문 원문
- 아소아날리스티 로마 분석의 게시일(9월 추정)

## 출처

**로마**
- Sky 볼로냐전 — https://sport.sky.it/calcio/serie-a/partite/2026/giornata-14/bologna-roma/risultato-gol
- CalcioMercato 볼로냐전 — https://www.calciomercato.it/2026/12/04/pagelle-e-tabellino-bologna-roma-1-0-pobega-e-malen-puniscono-gasperini/
- Fantamaster 몬차전 선발 — https://www.fantamaster.it/formazioni-ufficiali-roma-monza-13-giornata-seriea-2026-2027/
- Pazzidifanta 스포르팅전 선발 — https://www.pazzidifanta.com/news/roma-sporting-formazioni-ufficiali-6a-giornata-champions-league-2026-2027-461265
- AS Roma 공식 회견 — https://www.asroma.com/it/notizie/76349/le-parole-di-gasperini-dopo-roma-sporting-cp
- TeleRadioStereo 회견 — https://www.teleradiostereo.it/gasperini-roma-sporting-conferenza-stampa-dybala-soule/
- Voce Giallorossa 압박 지표 — https://www.vocegiallorossa.it/approfondimenti/roma-pressing-primato-recupera-palloni-trequarti-avversaria-286854
- RomaForever PPDA — https://www.romaforever.it/2026/09/27/roma-pressing-migliore-deuropa-gasperini-davanti-anche-al-barcellona/
- Ultimo Uomo 코모전 분석 — https://ultimouomo.com/como-roma-0-0-come-gasperini-ha-neutralizzato-fabregas-analisi-tattica
- Assoanalisti 전술 분석 — https://assoanalisti.it/analisi-tattica-calcio-come-gioca-la-roma-match-analysis-di-gian-piero-gasperini-2026-2027-corso-match-analyst/
- Sportellate PSG전 분석 — https://www.sportellate.it/2026/11/27/psg-roma-analisi-tattica
- Corriere dello Sport 웨슬레이 부상 — https://www.corrieredellosport.it/news/calcio/serie-a/roma/2026/12/04-153044529/infortunio_muscolare_per_wesley_roma_in_emergenza_sulle_fasce_per_champions_e_derby_come_stanno_le_cose
- Diretta 결장자 — https://www.diretta.it/news/calcio-serie-a-serie-a-chi-manca-alla-quindicesima-giornata-tutti-gli-indisponibili-del-weekend/Olh1V5wn/
- Corriere dello Sport 선임(2025-06-06) — https://www.corrieredellosport.it/news/calcio/serie-a/roma/2025/06/06-141192741/gasperini_nuovo_allenatore_della_roma_ufficiale_le_ultime_news_i_retroscena_e_i_dettagli
- FotMob 스쿼드 — https://www.fotmob.com/teams/8686/squad/roma
- 순위표 — https://www.bloooog.it/2026/12/04/serie-a-2026-27-14a-giornata-risultati-classifica-tabellini/

**밀란**
- MilanNews 순위 — https://www.milannews.it/news/classifica-serie-a-aggiornata-milan-roma-inter-33-punti-14-giornata-638497
- MilanNews 파르마전 회견 — https://www.milannews.it/news/amorim-cita-allegri-conferenza-stampa-milan-parma-serie-a-638636
- Pianeta Milan 파르마전 선발 — https://www.pianetamilan.it/partite/formazioni-ufficiali/milan-parma-le-formazioni-ufficiali-amorim-ritrova-modric-tomori-per-gila/
- Pianeta Milan 칼리아리전 선발 — https://www.pianetamilan.it/partite/formazioni-ufficiali/cagliari-milan-formazioni-ufficiali-amorim-allattacco-nonostante-le-assenze/
- Pianeta Milan 베르고미 — https://www.pianetamilan.it/news-milan/ultime-notizie/bergomi-dopo-lolympiacos-la-posizione-di-rabiot-ha-compromesso-il-primo-tempo-del-milan-vi-spiego-perche/
- Sportmediaset 프로시노네전 — https://www.sportmediaset.mediaset.it/calcio/seriea/serie-a-milan-frosinone-5-1-amorim-si-riprende-il-quarto-posto_119306097-202602k.shtml
- Corriere dello Sport 라비오 결장 — https://www.corrieredellosport.it/news/calcio/serie-a/milan/2026/12/09-153168018/milan_senza_rabiot_amorim_valuta_una_soluzione_iper_offensiva
- ANSA 선덜랜드전 — https://www.ansa.it/sito/notizie/sport/calcio/2026/12/10/europa-league-il-milan-batte-il-sunderland-3-0-la-juve-ipoteca-gli-ottavi_5638814f-f28b-4aeb-a0c6-49ded621417b.html
- Fanpage 선덜랜드전 — https://www.fanpage.it/sport/live/milan-sunderland-diretta-live-europa-league-orari-tv-formazioni-e-risultati/
- A Bola 선덜랜드전 — https://www.abola.pt/futebol/jogo/milan-sunderland-11382710/liveblog
- SAPO 경기 기사 — https://sapo.pt/artigo/amorim-fez-de-tudo-para-nao-desperdicar-a-oportunidade-e-e-vice-lider-do-calcio-cronica-6b15e0067663c142d7c693c1
- FotMob 스쿼드 — https://www.fotmob.com/teams/8564/squad/milan
