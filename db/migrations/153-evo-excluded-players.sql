-- 153 진화 대상에서 뺀 선수(2026-12-30 사용자 지시 「보가르드랑 가르나초는 진화 대상에서 제외야」).
-- 왜: 사용자 판단이라 수집 행(player_evolutions·fc_evolution_eligibility)에 달면 다음 회차에 사라진다 — 숨김 표(108)에 종류만 더한다.
-- kind 'evo_player' = players.id. export가 그 선수의 경로·적용 가능 목록을 내보내지 않는다(적용 이력은 그대로).
BEGIN;
CREATE TABLE fut_hidden_items_new (
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  kind TEXT NOT NULL CHECK (kind IN ('evo', 'sbc_set', 'evo_player')),
  item_id INTEGER NOT NULL,
  reason TEXT,
  hidden_at TEXT NOT NULL,
  source TEXT NOT NULL,
  UNIQUE (game_version, kind, item_id)
);
INSERT INTO fut_hidden_items_new SELECT * FROM fut_hidden_items;
DROP TABLE fut_hidden_items;
ALTER TABLE fut_hidden_items_new RENAME TO fut_hidden_items;
INSERT INTO _migration_log (run_at, v1_path, note) VALUES
 ('2026-12-30', '153-evo-excluded-players', 'fut_hidden_items kind에 evo_player 추가 — 사용자 지시 2026-12-30 「보가르드랑 가르나초는 진화 대상에서 제외야」');
COMMIT;
