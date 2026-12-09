# 인스타 알고리즘 — 해시태그 없이 추천을 타는 법 (2026-12-09)

> 결론: **해시태그는 이제 「검색 꼬리표」일 뿐이다.** 추천은 ⑴ 계정이 추천 자격이 있는지 → ⑵ 비팔로워 소수에게 시험 노출 → ⑶ 그들의 **시청 시간 · 공유(DM 보내기) · 저장 비율**로 더 넓힐지 정하는 구조다.
> 이 계정이 당길 수 있는 지렛대는 셋 — **① 공유·저장하고 싶은 카드(특히 FC27 전술 공유 코드)** · **② 첫 2초에 결론** · **③ 검색어(이름·소개·캡션 첫 줄·화면 글자)**.
> 근거 표기: **공식**(모세리·인스타 도움말 — 대부분 2차 보도 경유) · **제3자**(분석 업체 데이터) · **통설**(검증 안 됨).

## 1. 추천이 돌아가는 순서

| 단계 | 무엇이 결정하나 | 근거 | 이 계정 지금 |
|---|---|---|---|
| ⑴ 자격 | 계정 상태(Account Status)의 「추천 가능」 여부 · 공개 계정 · 릴스 3분 이하 · 최근 30일 게시물 대부분이 **원본**(2026-04-30부터 캐러셀 포함) · 반복 게시 · 규정 위반 프로필 | 공식 | ⚠️ **12-09 정지·복구 이력** — 앱에서 계정 상태 확인 필요(아래 §4 ①) |
| ⑵ 시험 노출 | 작은 계정의 공개 게시물도 비팔로워 일부에게 먼저 보여 반응을 본다 | 공식(2026-09 모세리 「작은 크리에이터」 원칙) | 팔로워 1명이라도 게시물마다 기회가 있다 |
| ⑶ 확장 | 시청 시간 · 좋아요/도달 · **공유/도달**(비팔로워 확장에 조금 더 중요) · 개수보다 **비율** | 공식(2025-01 · 2026-10 「DM 보내기가 댓글보다 중요」) | 기준선 없음 — 스냅샷으로 쌓는 중 |
| (보조) | 최신성 · 원본 가중 · 사용자 관심 주제(「Your Algorithm」 주제 목록) | 공식 / 주제 분류 방식은 비공개 | 축구·전술·FC 주제로 분류되게 일관성 유지 |

⚠️ 「인스타 도달의 점점 더 많은 부분이 추천에서 온다」(모세리 2026-10) — 팔로워 피드보다 **비팔로워 추천**이 성장의 본선이다.

## 2. 해시태그가 하던 일은 어디로 갔나

| 예전 | 지금 | 근거 |
|---|---|---|
| 해시태그로 탐색 노출 | 해시태그 5개 상한 · 「도달을 늘리지 않는다」 · 검색용 | 공식(2025-12) |
| 해시태그 검색 | **인스타 검색은 이름·사용자명·소개·캡션 문장·해시태그·장소를 본다** — 이름 칸 가중이 가장 크다 | 공식(크리에이터 안내 2차 보도) |
| — | **구글 검색 노출**: 2025-07-10부터 프로페셔널 계정 공개 게시물(캐러셀·릴스 포함)이 구글에 색인 · 캡션·대체 텍스트·소개를 읽는다 | 공식(2차 보도) |
| — | 「Your Algorithm」: 사용자가 릴스·탐색 탭에서 보고 싶은 주제를 고른다 → 콘텐츠가 **어떤 주제로 분류되느냐**가 중요해졌다 | 공식(분류 방식 비공개) |

⇒ 해시태그 대신 **문장 속 검색어**와 **주제 일관성**이 발견 경로다.

## 3. 이 계정이 당길 지렛대 (우선순위)

| # | 지렛대 | 왜 먹히나 | 구체안 | 근거 |
|---|---|---|---|---|
| 1 | **공유·저장 유발 카드** | 공유/도달이 비팔로워 확장의 핵심 비율 | ⭐ **FC27 전술 공유 코드**를 세팅 캐러셀 첫 장·캡션에 — 「Emery's PSG block — tactic code: XXXX」. 게임에서 바로 불러올 수 있는 코드는 친구에게 보낼 이유가 확실하다(FC27은 전술 공유 코드를 지원 · docs/20) | 공식(신호) + 통설(효과) |
| 2 | **첫 2초 결론** | 시청 시간 · 건너뛰기율(첫 3초 이탈) | 릴스 첫 장면 = 숫자 하나 + 결론(「0 shots on target for 88 minutes」) · 표지 글자는 크게 | 공식(건너뛰기율 지표) · 기준치는 통설 |
| 3 | **검색어 배치** | 인스타·구글 검색 둘 다 문장을 읽는다 | 이름 칸 「Villa Tactics · FC27」 → **「Aston Villa Tactics · EA FC27」** 검토 · 소개 첫 줄에 「Aston Villa tactics → EA FC27 setups」 · 캡션 첫 줄에 「Aston Villa vs PSG tactics」 · 게시 시 **대체 텍스트** 입력 · 릴스 화면 글자에도 같은 말 | 공식(검색이 읽는 칸) |
| 4 | **최신성** | 경기 직후 검색·관심이 정점 | 경기 다음 날 오전(영국 시간 기준 아침~점심 = 한국 16~21시) 첫 게시 | 공식(최신성) · 시간대는 통설 |
| 5 | **형식 섞기** | 작은 계정은 릴스가 비팔로워 도달에 유리, 캐러셀은 저장·참여에 유리(데이터가 엇갈림) | 지금 v2(빠른판 캐러셀 → 9:16 릴스 → 세팅 캐러셀) 유지 · 릴스 30~60초 판도 한 번 시험 | 제3자(Buffer·Socialinsider — 서로 다름) |
| 6 | **사람 사이 배포** | 알고리즘 밖에서 첫 반응을 만든다 → 시험 노출 성적이 오른다 | 빌라 팬 계정·FC 전술 크리에이터와 **협업 게시(Collab)** 제안 · 큰 빌라 계정 경기 게시물에 의미 있는 댓글 · Threads 동시 게시 · r/AstonVilla·r/EASportsFC는 규칙 확인 뒤 | 공식(협업 권장) · 효과 수치 없음 |
| 7 | **주제 일관성** | 주제 분류가 흔들리면 엉뚱한 사람에게 시험 노출 | 게시물 전부 「빌라 전술 → FC27」 한 주제 · 다른 소재(일반 FUT 팩 등) 섞지 않기 | 통설 |

### 하지 말 것
| 항목 | 이유 | 근거 |
|---|---|---|
| 자동 게시 · 짧은 간격 연속 게시 | 12-09 정지 실증 · 반복 게시는 추천 자격을 잃는 사유 | 실증 + 공식 |
| 중계 화면·구단 사진·남의 영상 | 최근 30일 대부분이 비원본이면 비팔로워 추천 제외 | 공식(2026-04-30) |
| 같은 영상 재업로드 · 같은 영상 트라이얼 반복 | 유사 중복 억제 | 공식(2026-10) |
| 해시태그 30개식 나열 · 「follow for follow」 | 도달 효과 없음 · 스팸 신호 | 공식 / 통설 |
| 참여 품앗이·구매 | 반응 비율을 왜곡하고 계정 위험 | 통설 |

## 4. 이번 주 할 일

| # | 할 일 | 누가 |
|---|---|---|
| ① | 앱 → 프로필 → 메뉴 → **계정 상태(Account Status)** 에서 「추천 가능」인지 확인 — 정지 이력 뒤라 가장 먼저 | 사용자 |
| ② | 이름 칸 · 소개 첫 줄에 검색어(「Aston Villa Tactics」 · 「EA FC27」) — 이름은 바꿀 수 있는 횟수 제한이 있으니 한 번에 정한다 | 사용자(제가 문구 후보 준비 가능) |
| ③ | PSG 세팅 캐러셀(12-11)에 **FC27 전술 공유 코드** 카드 추가 — 게임에서 Emery식 전술을 저장해 코드를 받아 주면 카드·캡션에 넣는다 | 사용자(코드) · 세션(카드) |
| ④ | 게시할 때 고급 설정 → **대체 텍스트**에 한 줄(「Aston Villa vs PSG tactics: deep 4-4-2 block, EA FC27 setup」) | 사용자 · 문구는 세션이 캡션과 함께 준비 |
| ⑤ | 스냅샷에 **공유율 · 건너뛰기율 · 비팔로워 비중**이 보이면 함께 적도록 추적 확장 | 세션 |

## 5. 판정 기준 (2주 뒤 12-22)

| 지표 | 뜻 | 나쁘면 |
|---|---|---|
| 비팔로워 비중 ≈ 0% | 추천 자격 문제 | 계정 상태 확인 · 원본성 점검 |
| 비팔로워 있으나 조회 수십 | 시험 노출에서 탈락 | 첫 2초 · 표지 문구 |
| 조회 괜찮은데 팔로우 0 | 프로필이 설득 못 함 | 이름·소개·고정 게시물 |
| 저장·공유 0 | 「보낼 이유」 없음 | 전술 코드 · 체크리스트형 카드 |

## 출처
- 해시태그 상한: [Digital Trends](https://www.digitaltrends.com/social-media/instagram-now-limits-you-to-five-hashtags-per-post/) · [Creator Lane](https://creatorlanehq.com/blog/instagram-5-hashtag-limit-2026)
- 순위 신호·작은 크리에이터·트라이얼 릴스: [Dataslayer](https://www.dataslayer.ai/blog/instagram-algorithm-2025-complete-guide-for-marketers) · [Postey](https://postey.ai/blog/instagram-algorithm-2026) · [Zoomsphere](https://www.zoomsphere.com/blog/instagram-algorithm-2026-what-actually-gets-reach) · [Creator Lane — Mosseri vs measured](https://creatorlanehq.com/blog/instagram-algorithm-2026-mosseri-vs-measured)
- 추천 자격·계정 상태·원본 규칙·지표: [owlstat](https://owlstat.io/blog/instagram-shadowban/) · [more.you](https://more.you/blog/instagram-ranking-signals/) · [intellicoach](https://intellicoach.ai/blog/instagram-not-eligible-for-recommendations-non-followers)
- 검색·구글 색인: [Toptal](https://www.toptal.com/creator/post/instagram-seo) · [Lamplight](https://lamplightcreatives.com/captions-vs-hashtags-instagram-2026/) · [Organics Growth](https://www.organicsgrowth.com/post/instagram-seo-how-to-get-found-on-instagram-and-google)
- Your Algorithm: [Hypebeast](https://hypebeast.com/2025/12/instagram-launches-your-algorithm-controls-for-reels) · [Digital Trends](https://www.digitaltrends.com/social-media/you-can-now-choose-the-kind-of-content-you-see-on-instagram-reels/)
- 릴스 vs 캐러셀 데이터: [Buffer](https://buffer.com/resources/instagram-algorithms/) · [Contentdrips](https://contentdrips.com/blog/2026/06/instagram-reels-vs-carousels-2026-guide/) · [Perroly](https://www.perroly.com/blog/instagram-organic-2026-what-works)
