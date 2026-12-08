-- 142 진화 사슬 검산(`evo_detect.py --verify`) 어긋남을 사용자가 「EA 실제 스탯이 정본」으로 확인한 카드(2026-12-08).
--
-- 왜: 마조(#30)·라피키 사이드(#998)는 원장의 진화를 순서대로 이어도 EA 실측과 4속성씩 어긋난다
--   (두 장 모두 헤딩 정확도 +10~11 · 수비 위치 선정 −3~4 · 슬라이딩 태클 −3~4 · 차단력 +1~2 — 같은 무늬).
--   사용자 결정 「이건 현재 실제 스탯 기준이 정본이야」. 카드의 현재값(`current_attrs`)은 이미 EA 실측이므로
--   고칠 값은 없다 — 검산이 매번 ⛔로 다시 보고하는 것만 끈다.
-- 규칙: `attrs`에 **확인한 그 시점의 EA 값**을 적는다. 이후 싱크로 해당 속성이 바뀌거나 새 속성이 어긋나면 다시 ⛔로 보고한다.
CREATE TABLE fut_evo_verify_ack (
  id INTEGER PRIMARY KEY,
  club_player_id INTEGER NOT NULL REFERENCES fut_club_players(id),
  attrs TEXT NOT NULL,          -- JSON {한글 속성 라벨: 확인한 EA 값}
  reason TEXT NOT NULL,
  acked_at TEXT NOT NULL,
  source TEXT NOT NULL,
  UNIQUE (club_player_id, attrs)
);
INSERT INTO fut_evo_verify_ack(club_player_id, attrs, reason, acked_at, source) VALUES
 (30,  '{"차단력": 40, "헤딩 정확도": 99, "수비 위치 선정": 31, "슬라이딩 태클": 29}',
  '원장 사슬 계산(39·88·34·33)과 EA 실측이 어긋남 — EA 실제 스탯이 정본', '2026-12-08', '사용자 「이건 현재 실제 스탯 기준이 정본이야」(2026-12-08)'),
 (998, '{"차단력": 45, "헤딩 정확도": 67, "수비 위치 선정": 29, "슬라이딩 태클": 32}',
  '원장 사슬 계산(43·57·33·35)과 EA 실측이 어긋남 — EA 실제 스탯이 정본', '2026-12-08', '사용자 「이건 현재 실제 스탯 기준이 정본이야」(2026-12-08)');
INSERT INTO _migration_log(run_at, v1_path, note) VALUES(date('now','localtime'), '142-fut-evo-verify-ack',
  'fut_evo_verify_ack 신설 — 진화 사슬 검산 어긋남 중 사용자가 EA 실측을 정본으로 확인한 속성(마조·라피키 사이드 4속성씩)');
