-- 154 선수 임무 기록의 「감독 의도 근거」 열(2027-01-03 사용자 결정 「권고대로 우선진행」 — 검토 리포트 권고 ③).
-- 왜: 역할 1·2순위 차이가 0.05 이하면 「전술 분석」이 판정권을 갖는데(docs/30 7단계), 그 분석이 감독 본인 발언인지
--   분석가 해석인지 결과에서 거꾸로 만든 서술인지 구분하는 칸이 없었다. 결과에서 만든 서술이 판정에 쓰이면 순환이다.
-- 값: manager = 그 자리·임무에 대한 감독 본인 발언이 있다 · manager_partial = 감독 발언이 있으나 임무를 부분만 말한다
--     none_found = 찾아봤으나 감독 발언이 없다(분석가·실측뿐) · NULL = 미분류(확인하지 않았다 — 추측해 채우지 않는다)
ALTER TABLE player_duties ADD COLUMN intent_evidence TEXT
  CHECK(intent_evidence IN ('manager','manager_partial','none_found'));
ALTER TABLE player_duties ADD COLUMN intent_note TEXT;   -- 발언 원문 「…」(번역) · 출처 또는 찾아본 범위
