-- 145 관전 가설 판정 회차에 D4 허용 (2026-12-09 · 팰리스전 D+4 종결 회차)
--
-- 왜: 경기 후 추적은 D+1~D+3이 기본이라 round CHECK가 D0~D3만 받았다. 사용자 지시로 팰리스전 추적을
--     D+4(마지막)까지 연장했고, 그 회차의 최종 재판정을 새 행(supersedes_id)으로 남길 칸이 없었다.
--     원래 행을 고치지 않는다는 규칙(불변규칙 2) 때문에 D4 판정을 D3 행에 덮어쓸 수도 없다 ⇒ CHECK만 넓힌다.
-- 방법: SQLite는 CHECK를 ALTER로 못 바꾼다 → 같은 열·같은 순서로 새 표를 만들어 옮긴다(행 id 보존).

PRAGMA foreign_keys=OFF;
CREATE TABLE match_hypotheses_new (
  id INTEGER PRIMARY KEY,
  report_id INTEGER NOT NULL REFERENCES match_reports(id),
  seq INTEGER NOT NULL,                 -- 리포트 대조표의 행 번호
  tag TEXT,                             -- Q1·H1·N1 등 관전 메모의 표지(없으면 NULL)
  round TEXT NOT NULL CHECK (round IN ('D0','D1','D2','D3','D4')),   -- 판정한 회차(D0 = 경기 당일·첫 수집 · D4 = 연장 종결 회차 · migration 145)
  claim TEXT NOT NULL,                  -- 사용자 의견(원문 요약)
  measured TEXT NOT NULL,               -- 실측 결과
  evidence TEXT,                        -- 근거 원천(WS·SS·FM·K·기사 …)
  verdict TEXT NOT NULL CHECK (verdict IN ('match','partial','mismatch','undecided','pending')),
  verdict_note TEXT,                    -- 판정 칸의 단서(「위치는 일치 · 관여는 적음」 등)
  supersedes_id INTEGER REFERENCES match_hypotheses(id),
  obs_id INTEGER,
  source TEXT NOT NULL,
  confidence TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE (report_id, seq, round)
);
INSERT INTO match_hypotheses_new SELECT * FROM match_hypotheses;
DROP TABLE match_hypotheses;
ALTER TABLE match_hypotheses_new RENAME TO match_hypotheses;
PRAGMA foreign_keys=ON;
