-- 152 SBC 스토리지 자동 수집 + 원클릭 필요 점수(2026-12-30 사용자 지시 「자동으로 읽어줘」).
-- 왜: fut.gg가 GG Club에 SBC 스토리지 화면을 열었다(종전엔 경로가 없어 화면에서 손으로 등록 · migration 095).
--   gg_player_id = 카드 한 장의 고유 번호(같은 선수 중복본을 가른다) · synced_at = 마지막으로 목록에서 본 날.
--   score_requirement = 원클릭 SBC가 요구하는 점수(카드 점수는 player_card_items.grading_score).
ALTER TABLE fut_sbc_storage ADD COLUMN gg_player_id TEXT;
ALTER TABLE fut_sbc_storage ADD COLUMN synced_at TEXT;
ALTER TABLE fc_sbc_challenges ADD COLUMN score_requirement INTEGER;
