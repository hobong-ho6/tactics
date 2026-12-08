-- 141 상대 팀을 빌라와 같은 수준으로 수집한다(2026-12-08 사용자 지시 「상대편 팀에 대한 지표와 데이터, 영상분석을
--     동일한 수준으로 수집해서 함께 비교해줘 빌라것만 보니 경기 분석이 반쪽인것같아」 · 적용 범위: 팰리스전(12-05)부터 · 소급 없음).
--
-- 왜: 팀 합계·구간 지표는 양쪽(v/o)으로 쌓았지만 ⑴ 선수별 실측 ⑵ 전술 4칸 ⑶ 영상은 빌라 쪽만 있었다.
--   상대 선수는 관리 4팀 `players`에 넣지 않는다(팀 축 혼합 금지 · 불변규칙 7) — 경기 단위 표에 SofaScore id로 둔다.
-- 쓰기: scripts/load_opp_players.py(SofaScore 반대편 수집 JSON) · scripts/load_match_extras.py("opp_tactics" · "opp_players").
-- 게이트: G45(report_date ≥ 2026-12-08 AVL 리포트).

CREATE TABLE match_opp_players(
  id INTEGER PRIMARY KEY,
  report_id INTEGER NOT NULL REFERENCES match_reports(id),
  event_id INTEGER NOT NULL,           -- SofaScore event id
  team_name TEXT NOT NULL,             -- 상대 팀 이름(SofaScore 표기)
  sofascore_id INTEGER NOT NULL,       -- 상대 선수 SofaScore id(조인 키 — 이름으로 잇지 않는다)
  name TEXT NOT NULL, shirt INTEGER,
  started INTEGER, minutes INTEGER, rating REAL,
  lineup_pos TEXT, avg_x REAL, avg_y REAL,   -- SofaScore 규약(x 공격 방향 · y 낮음=오른쪽) — player_matches와 같다
  hit_points INTEGER, cells TEXT,            -- 5×5 원자료 카운트 CSV(player_matches.cells와 같은 형식)
  stats_json TEXT,                           -- core.sofascore.STAT_FIELDS 어휘(키 생략 = 0 확정)
  fotmob_json TEXT,                          -- FotMob 경기별 선수 스탯(있으면)
  tactical_role TEXT,                        -- 실제 역할(서술) — 빌라 match_player_reports.tactical_role 대응
  analysis TEXT,                             -- 잘된 점·제약·빌라와의 맞대결
  source TEXT, confidence TEXT,
  UNIQUE(event_id, sofascore_id)
);

ALTER TABLE match_reports ADD COLUMN opp_tac_possession TEXT;
ALTER TABLE match_reports ADD COLUMN opp_tac_defense TEXT;
ALTER TABLE match_reports ADD COLUMN opp_tac_transition TEXT;
ALTER TABLE match_reports ADD COLUMN opp_strengths TEXT;    -- JSON 배열
ALTER TABLE match_reports ADD COLUMN opp_weaknesses TEXT;   -- JSON 배열

ALTER TABLE team_match_stats ADD COLUMN cross_att_o INTEGER;
ALTER TABLE team_match_stats ADD COLUMN cross_acc_o INTEGER;
ALTER TABLE team_match_stats ADD COLUMN duelpct_o REAL;

ALTER TABLE match_videos ADD COLUMN side TEXT CHECK(side IN ('v','o','n'));   -- 채널 관점: v=빌라 · o=상대 · n=중립(방송·리그)

INSERT INTO _migration_log(run_at, v1_path, note) VALUES(date('now','localtime'), '141-opponent-symmetry',
  'match_opp_players 신설 · match_reports opp_tac_* 5칸 · team_match_stats cross_att_o/cross_acc_o/duelpct_o · match_videos.side — 상대 팀 동일 수준 수집(2026-12-08 사용자 지시)');
