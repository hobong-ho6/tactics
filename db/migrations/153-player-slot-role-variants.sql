-- 153 선수별 역할 변형(2027-01-03 사용자 결정 「권고대로 우선진행」 — 검토 리포트 reports/research/2027-01-03-emery-intent-vs-role-method.md 권고 ②).
-- 왜: 자리 정본(slot_canon_roles)은 「그 자리의 기본 역할」 하나뿐이라, 같은 자리에 서도 선수에 따라 역할이 뚜렷이 다른 경우
--   (맥긴 CAM = 하프 윙어 · 만잠비 CAM = 플레이메이커)를 담을 곳이 없었다. 선발 처방은 게이트가 정본과 같게 강제한다.
-- 무엇: 「칸 기본 + 선수별 변형」. 여기 등록된 (체제·포메이션·자리·버전·선수) 조합만 선발 처방이 정본 대신 이 역할을 쓴다.
--   ⛔ slot_canon_roles · team_tactic_setups는 건드리지 않는다. 게이트 예외는 이 표의 행과 역할·포커스까지 정확히 같을 때만이다.
CREATE TABLE player_slot_role_variants(
  regime_id    INTEGER NOT NULL REFERENCES regimes(id),
  formation    TEXT NOT NULL,
  pos          TEXT NOT NULL,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  player_id    INTEGER NOT NULL REFERENCES players(id),
  role_id      TEXT NOT NULL,
  focus        TEXT NOT NULL,
  rationale    TEXT NOT NULL,       -- 왜 이 선수만 다른가(실측 수치 · 의도 근거 유무)
  source       TEXT NOT NULL,
  confidence   TEXT NOT NULL,
  created      TEXT NOT NULL,
  PRIMARY KEY(regime_id, formation, pos, game_version, player_id),
  FOREIGN KEY(regime_id, formation, pos, game_version)
    REFERENCES slot_canon_roles(regime_id, formation, pos, game_version),
  FOREIGN KEY(game_version, role_id, focus) REFERENCES game_role_focus(game_version, role_id, focus)
);
