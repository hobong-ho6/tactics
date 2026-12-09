#!/usr/bin/env python3
"""2026-12-09 — FC27 시스템 정본 갱신(부모 세션 하위 갈래 ① · 사용자 지시 「FC27 업데이트 … 전반적으로 모두 갱신」).
출처: ⑴ Steam 고정글 「FC 27 - Gameplay Developer Q&A Recap - December」(12-01 · Discord 게임플레이 Q&A 18문답 정리)
      ⑵ EA Pitch Notes v1.3.0 키 구간 문구(#119가 「수치 미공개」로 적은 것의 정정)
      ⑶ FUT.GG 4-2-3-1 Wide 사용 분포(커뮤니티 사용 통계 — 효과 근거 아님 · D)
INSERT만(불변규칙 2 — #119·#112·#123은 고치지 않고 새 행으로 정정·보강) · title로 중복 검사."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from core.db import connect  # noqa: E402

TODAY = "2026-12-09"
QA = ("https://steamcommunity.com/app/4080220/discussions/0/565926827512682398/ "
      "(「FC 27 - Gameplay Developer Q&A Recap - December」 · 작성자 EA_Vendcera(EA 커뮤니티 매니저) · 2026-12-01 게시 · "
      "공식 Discord 게임플레이 Q&A 정리 18문답 · 2026-12-09 직접 열람)")
QA_CONF = "A (EA 1차 — EA 커뮤니티 매니저가 개발자 답변을 정리한 공식 전사 · 2026-12-09 직접 열람) · 단일 공식 정리"
PN13 = "https://www.ea.com/games/ea-sports-fc/fc-27/news/update-v1-3-pitch-notes (Title Update v1.3.0 Pitch Notes · 2026-11-25 · 2026-12-09 재열람)"

ROWS = [
 dict(game_version="FC27", area="positioning",
  title="12월 Q&A — CDM 라인 추종 수정(#118)의 실제 상황 = 전환 때 수비 라인이 CDM을 앞질렀다",
  change=("TU v1.3.0 「CDM이 팀과 함께 늦게 올라오던 버그 수정」(#118)이 **어떤 상황이었는지** EA가 처음 풀어 설명했다(Q7). "
          "**전환 국면**(예: 공을 상대 진영으로 걷어낸 직후)에 **수비 라인이 CDM보다 빨리 올라와 미드필드에서 CDM을 앞지르고**, "
          "그 결과 **CDM이 수비 라인 뒤에 처지던** 경우가 있었다 → 위치 선정 로직을 조정해 이를 막았다. "
          "역할·포커스별 차이는 언급 없음(#118의 「CDM 공통 수정」 판단 유지)."),
  evidence=("「in transition (e.g. clearing the ball into your opponent's half), sometimes the defensive line would push up faster than the CDMs "
            "and could overtake them in the midfield, leading to the CDMs falling behind the back line.」"
            "(전환 상황 — 예: 공을 상대 진영으로 걷어낼 때 — 에서 수비 라인이 CDM보다 빨리 올라와 미드필드에서 CDM을 앞지를 수 있었고, 그 결과 CDM이 백라인 뒤로 처졌다.) · "
            "「We adjusted some positioning logic to help prevent this from happening.」(이런 일이 생기지 않도록 일부 위치 선정 로직을 조정했다.)"),
  impact=("⑴ 수정 범위가 **「전환 직후 라인을 올리는 순간」**으로 좁혀졌다 — 지공 수비 중 3선 높이나 역할 동작은 바뀐 게 아니다(추론). "
          "⑵ 아스톤 빌라 3선(RDM 홀딩/수비 · LDM 딥라잉/로밍)의 11-26 이전 인게임 관찰 중 「클리어 직후 3선이 백라인 뒤로 처짐」 장면만 패치 전 기준선으로 분리하면 된다. "
          "⑶ 정본 변경 사유 아님 — 역할·포커스 선택에 주는 직접 정보 없음."),
  source=QA + " · 원 패치 문구는 #118", confidence=QA_CONF + " · 인게임 효과 미실측", recorded=TODAY),

 dict(game_version="FC27", area="attributes",
  title="정정(#119) — 키 큰 선수 드리블 상향은 181cm 이상 전량 · 171~181cm 점진 · 171cm 이하 무변화",
  change=("#119는 「수치(몇 cm부터인지)는 밝히지 않았다」고 적었으나 **틀렸다** — v1.3.0 Pitch Notes 본문에 키 구간이 있다. "
          "왼쪽 스틱 드리블 반응·첫 터치 트래핑·개인기 민첩성 상향은 ⑴ **181cm 이상 = 전량** ⑵ **171~181cm = 섞인(점진) 적용** ⑶ **171cm 이하 = 영향 없음**. "
          "구간 안의 보간 곡선(선형 여부)은 미공개. 몸싸움 쪽(작은 선수가 큰 상대를 덜 밀어냄)은 구간을 밝히지 않았다(「significantly taller」(훨씬 더 큰)만). "
          "플랫폼 표기 충돌(#119 · Pitch Notes 스위치 2 포함 ↔ TU 노트 PC·PS5·XBS 한정)은 그대로 남는다."),
  evidence=("「181 cm and taller: Players in this range receive the full increase to dribbling, trapping, and skill move agility.」"
            "(181cm 이상: 이 구간 선수는 드리블·트래핑·개인기 민첩성 상향을 전부 받는다.) · "
            "「171 cm to 181 cm: Players between these heights will experience a blended, gradual version of these improvements.」"
            "(171~181cm: 이 키 사이 선수는 이 개선을 섞인, 점진적인 형태로 받는다.) · "
            "「171 cm or less: Players in this range are unaffected by these changes.」(171cm 이하: 이 구간 선수는 이 변경의 영향을 받지 않는다.)"),
  impact=("아스톤 빌라 FC27 카드 키(player_game_stats 최신값): 3선 **고레츠카 189 · 카마라 184 · 보가르드 183 · 오나나 195 = 전량** / **고메스 176 = 점진(대략 중간)** · "
          "2선 맥긴 178·베일리 178·왓킨스 180 = 점진(상한 근처) · 부엔디아 172·마첸 172 = 거의 없음. "
          "⇒ 3선 후보 중 **고메스만 상향 폭이 작다** — 3선 드리블·탈압박 비교에서 패치 전후 격차가 고레츠카·카마라 쪽으로 벌어졌을 수 있다(추론 · 효과 크기 미공개 · 미실측)."),
  source=PN13 + " · 2차 확인 unplayed.gg(2026-12-04 갱신 · 같은 EA 문구 전재라 교차검증 아님)",
  confidence="A (EA 1차 Pitch Notes 본문 직접 확인 · 2026-12-09) · 보간 곡선·효과 크기 미공개 · 인게임 미실측 · #119의 「수치 미공개」는 열람 누락(정정)",
  recorded=TODAY),

 dict(game_version="FC27", area="positioning",
  title="12월 Q&A — 공격수 침투는 공격 위치 선정 속성 + 역할 + 빌드업 스타일이 정한다 · CPU도 같은 AI",
  change=("사용자 팀 공격수가 침투를 잘 안 한다는 질문(Q8)에 EA가 **침투 결정 입력을 처음 나열**했다: "
          "⑴ **공격 위치 선정(Attack Positioning) 속성** ⑵ **역할** ⑶ **팀 빌드업 스타일** — 여기에 **스쿼드 안 다른 공격수들의 같은 세 요소와 그들의 위치**가 서로 영향을 준다. "
          "최근 타이틀 업데이트에서 비효율적 침투 사례를 일부 고쳤고 계속 손보는 중. "
          "⑷ **CPU 팀도 사용자 팀과 같은 방식**이다 — CPU가 직접 조종하는 선수는 한 명뿐이고 나머지 동료는 사용자 팀과 같은 AI를 쓴다. "
          "속성 문턱·가중치는 밝히지 않았다(FIFA 23의 「85 이상 분리 침투」(gsc #96)가 FC27에 남았는지는 여전히 미확인)."),
  evidence=("「Attacker runs depend on the attack positioning attribute, roles, and build up style, and then this gets impacted by the same factors for each attacker in your squad and where they are on the pitch.」"
            "(공격수 침투는 공격 위치 선정 속성·역할·빌드업 스타일에 달려 있고, 다시 스쿼드의 다른 공격수 각각의 같은 요소와 그들이 피치 어디에 있는지에 영향을 받는다.) · "
            "「the CPU AI is controlled the same way a human team is, where there is only one CPU controlled player at a time」"
            "(CPU AI는 사람 팀과 같은 방식으로 조종되며, 한 번에 CPU가 조종하는 선수는 한 명뿐이다)"),
  impact=("⑴ **역할 판정에 공격 위치 선정을 넣는 근거가 A로 올라왔다**(FC27 · 정성적) — 2선·최전방 역할 처방에서 Att. Positioning을 보조 지표로 쓸 수 있다. 가중치는 없음. "
          "⑵ 빌드업 스타일이 침투에 들어간다 — 우리 정본 Balanced 빌드업을 바꾸면 역할이 같아도 침투가 달라질 수 있다(추론). "
          "⑶ 「공격수끼리 서로 영향」 — 같은 역할 두 명을 겹쳐 세울 때 침투가 상쇄될 수 있다는 커뮤니티 통설(D)과 방향은 맞지만 EA는 구체 동작을 말하지 않았다."),
  source=QA, confidence=QA_CONF + " · 정성 서술(문턱·가중치 없음) · 인게임 미실측", recorded=TODAY),

 dict(game_version="FC27", area="playstyles",
  title="12월 Q&A — Press Proven은 조깅 속도 드리블 중 상시 작동 · 아이콘 점멸과 무관",
  change=("「Press Proven+는 공을 받을 때만 수동적으로 발동하고 드리블 중엔 못 쓰냐」는 질문(Q9)에 EA가 **조깅 속도로 드리블하는 동안 항상 작동한다**고 확인했다 — "
          "**PlayStyle 아이콘이 깜박일 때만이 아니다.** #112의 미확인 항목 중 「발동 시점」 하나가 풀렸다: 받을 때 한정이 아니라 조깅 드리블 전 구간. "
          "R1 근접 드리블·스틱 반 기울이기 포함 여부는 여전히 답이 없다(질문자가 묻지 않음). 「Off-Balance Dribbling과 합쳐 달라」는 요청엔 답하지 않았다."),
  evidence=("「We can confirm that Press Proven is active whenever you are dribbling at jog speed, not only when the playstyle icon flashes.」"
            "(Press Proven은 플레이스타일 아이콘이 깜박일 때만이 아니라 조깅 속도로 드리블하는 동안 언제나 작동한다는 것을 확인한다.)"),
  impact=("⑴ **아이콘 점멸 횟수로 Press Proven 효과를 세면 과소평가한다** — 경기 영상·인게임 관찰에서 「아이콘이 몇 번 떴나」를 근거로 쓰지 않는다. "
          "⑵ 3선·2선 탈압박 처방(조깅 드리블로 버티는 선수)에서 Press Proven 가치 판단은 #112 + 이 행 기준."),
  source=QA, confidence=QA_CONF + " · 효과 크기 미공개 · 미실측", recorded=TODAY),

 dict(game_version="FC27", area="engine",
  title="12월 Q&A — 수동 수비 방침 · 자동 태클 조건 · 선수 전환↔세컨드 프레스 연동 · 스태미나 검토",
  change=("Q5·Q6 답변 묶음. ⑴ **수동 수비 설계 방침**: 사용자가 조종하는 선수가 AI 동료보다 **훨씬 강하게** 수비하도록 해 직접 수비를 유도한다. "
          "⑵ **자동 태클**은 공이 공격수에게서 떨어졌을 때(예: 무거운 터치) 나가도록 설계 — **잘 통제된 드리블에는 나가지 않는 것이 의도**다(v1.3.0 쉴드 버그 수정 #121 ⑷는 예외 상황 수정). "
          "⑶ **선수 전환** 불일치를 인정·조사 중이며, **다음 선수 전환과 세컨드 프레스(secondary contain, R1)가 서로 연결**돼 있어 고치기 어렵다고 밝혔다 — L1/LB·오른쪽 스틱 전환 모두 조사. "
          "⑷ **스태미나**: 낮은 스태미나에서도 최고 속도·가속이 유지된다는 지적에 「팀 내부에서 여러 번 논의 중」이나 **약속 없음**(밸런스·반응성 영향이 커서 신중). "
          "⑸ 시즌 모드 선발/벤치 버그는 최신 TU에서 수정 확인."),
  evidence=("「Part of the vision for manual defending is for user controlled players to be much stronger in defense than AI controlled players」"
            "(수동 수비 비전의 일부는 사용자가 조종하는 선수가 AI가 조종하는 선수보다 수비에서 훨씬 강한 것이다) · "
            "「autotackles should not launch against a well-controlled dribble.」(자동 태클은 잘 통제된 드리블에는 나가지 않아야 한다.) · "
            "「the relationship between next player switching and secondary contain, which is part of what makes this a difficult problem to solve.」"
            "(다음 선수 전환과 세컨드 컨테인 사이의 관계가 이 문제를 풀기 어렵게 만드는 부분이다.) · "
            "「While we can't make a promise about stamina right now」(지금 스태미나에 대해 약속할 수는 없지만)"),
  impact=("⑴ **AI 동료(3선 포함)의 수비는 설계상 사용자 조종보다 약하다** — 3선 역할(홀딩/수비)의 「자동으로 막아 준다」 기대치를 낮게 잡는 근거(A · 정성). 역할 비교 시 AI 상태 동작과 사용자 조종 동작을 섞지 않는다. "
          "⑵ 스태미나 페널티 부재는 현행 유지 — 고속 공격수를 수비 가담에 끌어 쓰는 사용 패턴이 당분간 유효(추론). "
          "⑶ 정본 변경 사유 아님."),
  source=QA, confidence=QA_CONF + " · ⑶⑷는 「조사·논의 중」 — 변경 미확정", recorded=TODAY),

 dict(game_version="FC27", area="engine",
  title="12월 Q&A — 가로채기 축소(#121) 대가로 스루·드리븐 패스가 쉬워졌다 · 피네스 슛 가치 상승 주장",
  change=("Q4·Q13·Q16·Q17 답변 묶음 — v1.3.0 변경의 **의도와 부작용을 EA가 직접 설명**했다. "
          "⑴ 가로채기가 너무 강해 패스 플레이(특히 스루패스)를 살리려고 **낮은 능력치 가로채기를 줄였다**(#121의 목적) — 그 결과 **긴 패스 유형(드리븐·스루)이 성공시키기 쉬워졌음을 인정**하고 균형을 지켜본다. "
          "⑵ 스루패스는 「수동 조준」 설계 방향을 지키는 대신 가로채기 쪽을 조정했다. "
          "⑶ v1.3.0 GK 니어포스트 위치 조정(#120)이 다른 슛 유형 대응에도 영향을 줘 **피네스·크로스 방향 슛이 더 유효해졌을 것**이라고 주장(EA 의견 · 측정 공개 없음). "
          "⑷ Enforcer PlayStyle·로우 드리븐 슛 불만은 「모니터링」만 — 조정 약속 없음. 드리블 피로·연속 회전 제한은 내부 논의 중, 단기적으로 작은 선수를 약화하지 않겠다."),
  evidence=("「we also recognized that interceptions were too effective and could be toned down to make passing play feel better (especially through balls).」"
            "(가로채기가 너무 효과적이었고, 패스 플레이, 특히 스루패스가 낫게 느껴지도록 낮출 수 있다고 판단했다.) · "
            "「this does make certain longer range pass types easier to pull off.」(이것이 일부 긴 거리 패스 유형을 성공시키기 쉽게 만드는 것은 맞다.) · "
            "「Other shot types like finesse shots and different shots across the goal should be more viable now given this change.」"
            "(이 변경으로 피네스 슛이나 골문을 가로지르는 다른 슛 같은 유형이 이제 더 유효할 것이다.)"),
  impact=("⑴ 3선 처방: 가로채기 능력치 낮은 3선은 패스 길 차단이 약해졌고(#121), 상대의 스루·드리븐 전진 패스는 쉬워졌다 — **3선 가로채기 수치의 가치가 패치 전보다 올랐다**(추론). 현 빌라 3선 후보는 가로채기 75~87로 「낮은 능력치」 예시(약 50)보다 높다. "
          "⑵ 우리 빌드업(Balanced)에서 LDM 딥라잉의 전진 패스(드리븐·스루)가 덜 끊길 수 있다(추론 · 미실측). "
          "⑶ 피네스 가치 상승은 EA 주장(A이나 측정 없음) — 슈팅 처방에 바로 쓰지 않는다."),
  source=QA, confidence=QA_CONF + " · ⑶은 EA 주장(측정 미공개) · ⑷는 모니터링 표명", recorded=TODAY),

 dict(game_version="FC27", area="positioning",
  title="12월 Q&A — 풀백 위치 추가 조정은 「앞으로 몇 주 안」 · 전술 저장 버그 일부 사용자 지속",
  change=("⑴ v1.2.0 이후 풀백 위치 피드백을 받아 **추가 조정을 적극 작업 중이며 「앞으로 몇 주 안」 인게임에 반영**될 것(Q18) — #123(「다음 TU 예정 · 일정 미공개」)에 **시점 범위**가 붙었다. "
          "2026-12-09 기준 v1.3.0 다음 TU(1.4.0) 공지·패치노트는 EA 뉴스 색인·Steam 뉴스 어디에도 없다. "
          "⑵ 팀 전술(특히 포메이션) 저장 버그(#102 수정)가 **일부 사용자에게 여전히 재현**돼 원인을 조사 중(Q1)."),
  evidence=("「We are actively working on further adjustments that you can expect to see in game in the coming weeks.」"
            "(추가 조정을 적극 작업 중이며 앞으로 몇 주 안에 게임에서 볼 수 있을 것이다.) · "
            "「some users are still experiencing issues with Tactics following the latest Title Update」(최신 타이틀 업데이트 뒤에도 일부 사용자가 전술 문제를 계속 겪고 있다)"),
  impact=("⑴ 풀백·라인 높이(정본 52) 판단은 **다음 TU 배포 뒤로 미룬다**(#123 유지 · 12월 중하순 배포 가능성 — 추론). "
          "⑵ 인게임 전술 코드 대조(club-sync의 정본 대비 n/11)에서 불일치가 나오면 **저장 버그 가능성**을 먼저 의심한다(사용자 조작 여부 확인 전)."),
  source=QA + " · 다음 TU 부재 확인: https://www.ea.com/games/ea-sports-fc/fc-27/news · Steam 뉴스 API(appid 4080220 · 2026-12-09)",
  confidence=QA_CONF + " · 「coming weeks」(앞으로 몇 주)는 일정 약속이 아니라 범위 표명 · TU 1.4.0 부재는 A(부재 · 2026-12-09)", recorded=TODAY),

 dict(game_version="FC27", area="tactics",
  title="커뮤니티 사용 분포 — 4-2-3-1 Wide 3선은 딥라잉/빌드업 33% · 홀딩/수비 32% · 라인 60",
  change=("FUT.GG 전술 사용 통계(4-2-3-1 Wide · 2026-12-09 열람 · 날짜 표기 없음): RDM·LDM 합산 역할 사용 비율 — "
          "**딥라잉 플레이메이커/빌드업 33%(프로 33%)** · **홀딩/수비 32%(프로 33%)** · 딥라잉/수비 13%(13%) · 홀딩/볼 위닝 6%(13%). **로밍 포커스는 상위 4위 밖**. "
          "팀 전술: 빌드업 Balanced 49%(프로 62%) · 수비 방식 Balanced 62%(프로 50%) · High 30%(38%) · **라인 높이 60**(커뮤니티·프로 공통). 포메이션 점유 커뮤니티 3%(7위) · 프로 2%. "
          "참고(4-3-3 Holding 단일 CDM): 홀딩/수비 69%(프로 71%). "
          "⚠️ **사용 비율은 효과 근거가 아니다**(인기·관성 · 메타 영상 영향). "
          "TU v1.3.0 이후 3선 역할 체감은 한·영·스·독·일·포 6개 언어로 훑었으나 **역할별 통제 비교·체감 글 0건** — 패치노트 요약 기사와 가이드 추천뿐이었다(스페인어 El Rincón de Chava: 단일 3선은 「Pivote Organizador Defensivo」(수비형 조율 피벗) 또는 「Contención Recuperador」(볼 탈취형 홀딩) 권장 · 영어 가이드 다수: 2볼란치 = 딥라잉/수비 + 홀딩/수비)."),
  evidence=("FUT.GG 4-2-3-1 Wide 페이지 표: 「Deep-Lying Playmaker · Build-Up 33%」(딥라잉 플레이메이커 · 빌드업 33%) · 「Holding · Defend 32%」(홀딩 · 수비 32%) · "
            "4-3-3 Holding: 「Holding · Defend 69%」(홀딩 · 수비 69%) · El Rincón de Chava(스페인어 · 패치 뒤 갱신) 「Pivote Organizador Defensivo」(수비형 조율 피벗)"),
  impact=("⑴ 빌라 정본(RDM 홀딩/수비 · LDM 딥라잉/**로밍** · 라인 52)은 **RDM은 다수 선택과 같고, LDM 포커스(로밍)와 라인(52 vs 60)은 다수와 다르다** — 다르다는 것 자체는 변경 근거가 아니다(실측 히트맵+경기 스탯 기반 정본). "
          "⑵ 3선 역할 검토(메모리 dm-role-pairing-ongoing-review)의 커뮤니티 축은 여전히 **통제 실측 0** — 체감 수집은 다음 패치 감시 월요일 회차로 이월."),
  source=("https://www.fut.gg/tactics/4-2-3-1-wide/ · https://www.fut.gg/tactics/4-3-3-holding/ (2026-12-09 열람) · "
          "https://elrincondechava.com/guia-de-tacticas-fc-27-aprende-a-disenar-las-mejores-tacticas-personalizadas/ · "
          "https://www.mmogah.com/news/fc-27/fc-27-best-4-2-3-1-tiki-taka-tactics · "
          "다국어 검색(한·영·스·독·일·포 · 2026-12-09) — 에펨코리아·Reddit 본문 체감 글 미발견"),
  confidence=("D — 커뮤니티 사용 통계(효과가 아니라 선택 빈도 · 표본·실력대·날짜 미표기) + 가이드 추천. 통제 실측 0. "
              "다국어: 한·영·스·독·일·포 — 패치 뒤 3선 역할 체감 글은 어느 언어에도 없었다(사유: 결과가 패치노트 요약 기사로 채워짐 · Reddit·X·EA 포럼 본문 미열람)."),
  recorded=TODAY),
]

con = connect()
for r in ROWS:
    if con.execute("select 1 from game_system_changes where title=?", (r["title"],)).fetchone():
        print("이미 있음 — 건너뜀:", r["title"][:40]); continue
    cols = ",".join(r); q = ",".join("?" * len(r))
    cur = con.execute(f"insert into game_system_changes({cols}) values({q})", tuple(r.values()))
    print("inserted id", cur.lastrowid, r["title"][:50])
con.commit()
