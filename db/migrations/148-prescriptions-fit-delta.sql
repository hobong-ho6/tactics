-- 148 시즌 처방(prescriptions)에 역할 2위·격차 열 추가 (2026-12-09 · 선수 평가 재집계 ③ 갈래)
--
-- 왜: 역할 판정 정본은 core.role_stats.rank_slot(히트맵 0.6 + 경기 스탯 0.4 합산)이고,
--     경기 처방(match_player_prescriptions)은 이미 fit_delta·alt_role 열로 1·2위 격차를 정형으로 담는다.
--     시즌 실측 처방(kind='measured')은 그 열이 없어 2위·Δ를 rationale 산문에 묻을 수밖에 없었다(CLAUDE.md DoD 위반).
-- 의미(경기 처방과 같다):
--   fit_sim   = 1위 역할의 커널 적합(종전 그대로)
--   fit_delta = 합산 점수 1위 − 2위 (Δ ≤ .05 = 무결정 구간 · docs/30 7단계)
--   alt_role  = 2위 'role_id/focus'
-- ⛔ 기존 행 값은 바꾸지 않는다 — 열만 추가(NULL = 미산출). 채우는 것은 scripts/refresh_measured_roles.py.
ALTER TABLE prescriptions ADD COLUMN fit_delta REAL;
ALTER TABLE prescriptions ADD COLUMN alt_role TEXT;

INSERT INTO _migration_log(run_at, v1_path, note) VALUES(date('now','localtime'), '148-prescriptions-fit-delta',
  'prescriptions.fit_delta·alt_role 신설 — 시즌 실측 처방의 역할 2위·합산 격차(core.role_stats.rank_slot)를 정형으로');
