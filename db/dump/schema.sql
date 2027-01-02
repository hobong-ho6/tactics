CREATE TABLE game_versions(
  code TEXT PRIMARY KEY,            -- 'FC26', 'FC27'
  released TEXT,                    -- 발매일 (YYYY-MM-DD, 예정이면 NULL)
  notes TEXT
);
CREATE TABLE teams(
  code TEXT PRIMARY KEY,            -- 'AVL' / 'CHE' / 'LIV'
  name TEXT NOT NULL,               -- 정규 영문 표기 (SofaScore 표기 기준)
  name_kr TEXT,
  sofascore_id INTEGER,             -- SofaScore 팀 id
  fotmob_id INTEGER,                -- Fotmob rumours teamIds (이적 감시용)
  note TEXT
, is_national INTEGER NOT NULL DEFAULT 0);
CREATE TABLE regimes(
  id INTEGER PRIMARY KEY,
  team_code TEXT NOT NULL REFERENCES teams(code),
  manager TEXT NOT NULL,            -- 'Unai Emery'
  manager_kr TEXT,
  start TEXT,                       -- 부임일 (YYYY-MM-DD)
  end TEXT,                         -- NULL = 현직
  is_main INTEGER DEFAULT 0,        -- 1 = 주 분석 대상 (에메리·빌라)
  note TEXT,
  UNIQUE(team_code, manager, start)
);
CREATE TABLE seasons(
  code TEXT PRIMARY KEY,            -- '2025-26'
  label TEXT
);
CREATE TABLE players(
  id INTEGER PRIMARY KEY,
  name TEXT UNIQUE NOT NULL,        -- 정규 영문 표기
  name_kr TEXT,                     -- 툴 표시명 (조인 키로 쓰지 말 것)
  sofascore_id INTEGER,             -- v1에서는 notes 산문에 갇혀 있었다 — 컬럼 승격
  sofifa_id INTEGER,
  birth_year INTEGER,
  primary_position TEXT,
  notes TEXT
, fotmob_id INTEGER, nationality TEXT, understat_id INTEGER, positions_alt TEXT);
CREATE TABLE player_tenures(
  player_id INTEGER NOT NULL REFERENCES players(id),
  season TEXT NOT NULL REFERENCES seasons(code),
  club_code TEXT,                   -- teams.code 또는 외부 클럽명 그대로 (외부는 코드 없음)
  club_name TEXT,                   -- 표시용
  position TEXT, shirt_no INTEGER, minutes INTEGER,
  PRIMARY KEY(player_id, season)
);
CREATE TABLE matches(
  id INTEGER PRIMARY KEY,           -- v1 id 승계
  event_id INTEGER,                 -- SofaScore event id (아는 경우)
  team_code TEXT NOT NULL REFERENCES teams(code),
  season TEXT REFERENCES seasons(code),
  date TEXT, opponent TEXT, competition TEXT,
  venue TEXT,                       -- H / A / N
  result TEXT, is_club INTEGER DEFAULT 1, stage TEXT, possession REAL,
  UNIQUE(team_code, date, opponent, competition)
);
CREATE TABLE player_matches(
  id INTEGER PRIMARY KEY,
  player_id INTEGER NOT NULL REFERENCES players(id),
  event_id INTEGER,                 -- SofaScore event id
  match_id INTEGER REFERENCES matches(id),
  team_code TEXT,                   -- 그 경기에서 소속(클럽/대표팀 구분은 competition으로)
  season TEXT,
  date TEXT, opponent TEXT, venue TEXT, competition TEXT,
  minutes INTEGER, rating REAL, started INTEGER,
  lineup_pos TEXT,                  -- SofaScore lineups position (G/D/M/F)
  pos_class TEXT,                   -- 분류된 슬롯 (v1 승계 — lineup_pos보다 세밀, NULL 가능)
  lineup_order INTEGER, formation TEXT,
  avg_x REAL, avg_y REAL,           -- SofaScore 평균 위치 (x 공격방향, y 낮음=오른쪽)
  possession REAL,                  -- 그 경기 팀 점유율 (@dom/@tight·국면 분리의 원료 — obs#96·#101)
  hit_points INTEGER,               -- 히트맵 포인트 수 (15 미만이면 그리드 무효 — docs/30 ③)
  cells TEXT,                       -- 5×5 원자료 카운트 CSV (무손실 — map25의 소스)
  map25 TEXT,                       -- 인코딩 그리드 (X=최대, round(v/max*10), 9 클램프)
  xg REAL, xa REAL, key_passes INTEGER,
  duels_won INTEGER, duels_lost INTEGER, tackles INTEGER, interceptions INTEGER,
  goals INTEGER, assists INTEGER, touches INTEGER, recoveries INTEGER,
  stats_json TEXT,                  -- 위 컬럼 외 롱테일 (⚠️ 0은 API 키 생략의 확정값 — docs/30 ①)
  role_note TEXT,                   -- v1 appearances.role (서술)
  heat_note TEXT,                   -- v1 appearances.heat_zones + heat_summary (서술)
  source TEXT, confidence TEXT, cells_poss TEXT, cells_def TEXT, map25_poss TEXT, map25_def TEXT, phase_source TEXT,
  UNIQUE(player_id, event_id),
  CHECK(event_id IS NOT NULL OR match_id IS NOT NULL)
);
CREATE TABLE team_match_stats(      -- v1 그대로 (team → team_code만 정규화)
  event_id INTEGER NOT NULL,
  team_code TEXT NOT NULL REFERENCES teams(code),
  date TEXT,
  xg_v REAL, xg_o REAL, shots_v INT, shots_o INT, sot_v INT, sot_o INT,
  bigch_v INT, bigch_o INT, passes_v INT, passes_o INT,
  long_att_v INT, long_acc_v INT, long_att_o INT, long_acc_o INT,
  cross_att_v INT, cross_acc_v INT, corners_v INT, corners_o INT,
  duelpct_v REAL, fouls_v INT, fouls_o INT,
  formation_v TEXT, formation_o TEXT,
  source TEXT, confidence TEXT, ppda_v REAL, ppda_o REAL, ppda_num_v INTEGER, ppda_den_v INTEGER, ppda_num_o INTEGER, ppda_den_o INTEGER, ppda_method TEXT, aerial_won_v INTEGER, aerial_att_v INTEGER, aerial_won_o INTEGER, aerial_att_o INTEGER, dribble_succ_v INTEGER, dribble_att_v INTEGER, dribble_succ_o INTEGER, dribble_att_o INTEGER, tackles_v INTEGER, tackles_o INTEGER, interceptions_v INTEGER, interceptions_o INTEGER, clearances_v INTEGER, clearances_o INTEGER, xg_op_v REAL, xg_op_o REAL, blocked_v INTEGER, blocked_o INTEGER, xg_source TEXT, def_x_v REAL, def_x_o REAL, def_x_method TEXT, cross_att_o INTEGER, cross_acc_o INTEGER, duelpct_o REAL,
  PRIMARY KEY(event_id, team_code)
);
CREATE TABLE player_shot_profile(   -- v1 그대로
  player_id INTEGER PRIMARY KEY REFERENCES players(id),
  window TEXT, events_n INTEGER, shots INTEGER, xg_sum REAL,
  box_n INTEGER, sixyard_n INTEGER, headers INTEGER, goals INTEGER,
  mean_dist REAL, mean_y REAL,
  source TEXT, confidence TEXT
, penalties INTEGER, npxg_sum REAL);
CREATE TABLE streaks(
  id INTEGER PRIMARY KEY, label TEXT UNIQUE, note TEXT,
  season TEXT, team_code TEXT REFERENCES teams(code)
);
CREATE TABLE match_streak(
  match_id INTEGER REFERENCES matches(id),
  streak_id INTEGER REFERENCES streaks(id),
  UNIQUE(match_id, streak_id)
);
CREATE TABLE observations(
  id INTEGER PRIMARY KEY,
  regime_id INTEGER REFERENCES regimes(id),
  season TEXT REFERENCES seasons(code),
  scope TEXT NOT NULL,              -- philosophy/build_up/defence/in_possession/modulation/verdict/reference
  claim TEXT NOT NULL,
  evidence TEXT, source TEXT, confidence TEXT
);
CREATE TABLE manager_profiles(
  regime_id INTEGER NOT NULL REFERENCES regimes(id),
  axis TEXT NOT NULL,
  content TEXT NOT NULL,            -- 확정 결론 (2~5문장)
  evidence TEXT,                    -- obs#/문서 상호참조
  source TEXT, confidence TEXT,
  updated TEXT,                     -- YYYY-MM-DD
  PRIMARY KEY(regime_id, axis)
);
CREATE TABLE player_duties(         -- v1 그대로 (team → regime_id)
  id INTEGER PRIMARY KEY,
  regime_id INTEGER REFERENCES regimes(id),
  season TEXT NOT NULL REFERENCES seasons(code),
  player_id INTEGER NOT NULL REFERENCES players(id),
  position TEXT NOT NULL,
  duties TEXT NOT NULL, execution TEXT, adherence TEXT,
  game_role_implication TEXT,
  source TEXT, confidence TEXT, observed_from TEXT, observed_to TEXT, sample_scope TEXT, sample_note TEXT, applied_status TEXT, applied_note TEXT, intent_evidence TEXT
  CHECK(intent_evidence IN ('manager','manager_partial','none_found')), intent_note TEXT,
  UNIQUE(season, player_id, position)
);
CREATE TABLE game_roles(
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  role_id TEXT NOT NULL,            -- 'wm_insidefwd'
  name TEXT, name_en TEXT,
  position_type TEXT,               -- GK/CB/FB/DM/CM/CAM/WM/W/ST (슬롯 타입 필터의 정본 — obs#141)
  focuses TEXT, identity_kr TEXT, focus_axis_kr TEXT,                     -- JSON array
  PRIMARY KEY(game_version, role_id)
);
CREATE TABLE game_role_focus(       -- 커널 85개 — 모든 적합값의 뿌리 (obs#105). v1 전 컬럼 승계
  game_version TEXT NOT NULL,
  role_id TEXT NOT NULL,
  focus TEXT NOT NULL,
  ea_role_name TEXT,                -- EA/fut.gg 표기 역할명
  description TEXT,                 -- 포커스 1차 정의문 (EA 원문)
  plus TEXT, equal TEXT, negative TEXT,   -- JSON array — 강화/중립/희생 특성
  side_conflict INTEGER DEFAULT 0,  -- 1 = fut.gg 좌/우 변형이 서로 다른 값
  note TEXT, source TEXT,
  kernel25 TEXT, kernel_source TEXT, movement_kr TEXT, scene_attack_kr TEXT, scene_defend_kr TEXT,
  PRIMARY KEY(game_version, role_id, focus)
);
CREATE TABLE game_role_variants(    -- 위치 변형 217개 — placedMap의 실질 본체 (obs#94·#107)
  game_version TEXT NOT NULL,
  role_id TEXT NOT NULL,
  focus TEXT NOT NULL,
  pitch_x INTEGER NOT NULL,         -- 변형 질량중심 x (placedMap이 슬롯 x와 최근접 매칭)
  kernel25 TEXT NOT NULL,
  source TEXT, confidence TEXT,
  PRIMARY KEY(game_version, role_id, focus, pitch_x)
);
CREATE TABLE game_tactic_params(    -- v1 그대로
  game_version TEXT NOT NULL,
  param TEXT NOT NULL, option TEXT NOT NULL, description TEXT,
  UNIQUE(game_version, param, option)
);
CREATE TABLE player_game_stats(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  roster_date TEXT,                 -- sofifa 로스터 갱신일 — 같은 버전 안의 시점 축
  player_id INTEGER REFERENCES players(id),   -- NULL = 외부(영입 후보 등)
  name_kr TEXT NOT NULL,            -- 표시용 (조인 금지)
  sofifa_id INTEGER, sofifa_name TEXT, club TEXT,
  positions TEXT, best_pos TEXT,
  age INTEGER, height_cm INTEGER, value_eur TEXT,
  ovr INTEGER, pot INTEGER,
  pac INTEGER, sho INTEGER, pas INTEGER, dri INTEGER, def INTEGER, phy INTEGER,
  attrs TEXT, playstyles TEXT, traits TEXT,
  role_familiarity TEXT, role_detail TEXT,
  accelerate TEXT, body_type TEXT, preferred_foot TEXT,
  detail_date TEXT, source TEXT, confidence TEXT, nationality TEXT, full_name TEXT, weight_kg INTEGER, card_image_url TEXT,
  UNIQUE(game_version, roster_date, name_kr)
);
CREATE TABLE game_system_changes(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),  -- 변화가 도입된 버전
  area TEXT NOT NULL,               -- roles/tactics/positioning/attributes/playstyles/engine/meta
  change TEXT NOT NULL,             -- 무엇이 바뀌었나
  evidence TEXT,                    -- EA 피치노트 인용·실측 근거
  impact TEXT,                      -- 이 시스템(실측→구현 매핑)에 미치는 영향
  source TEXT, confidence TEXT,
  recorded TEXT                     -- YYYY-MM-DD
, title TEXT);
CREATE TABLE slots(                 -- 오늘(v1) 만든 team_slots의 승계 — regime 슬롯 기하
  regime_id INTEGER NOT NULL REFERENCES regimes(id),
  formation TEXT NOT NULL,          -- '4-2-3-1 Wide' / '3-4-2-1' — 같은 regime의 복수 포메이션 허용
  pos TEXT NOT NULL,                -- GK/LB/LCB/CCB/RCB/RB/LDM/RDM/LM/CAM/RM/ST
  slot_type TEXT NOT NULL,          -- 커널 역할군 (game_roles.position_type과 매칭 — obs#141 필터)
  x INTEGER NOT NULL, y INTEGER NOT NULL,
  sort_order INTEGER NOT NULL,
  source TEXT, confidence TEXT, is_canon INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(regime_id, formation, pos)
);
CREATE TABLE prescriptions(
  id INTEGER PRIMARY KEY,
  player_id INTEGER NOT NULL REFERENCES players(id),
  regime_id INTEGER REFERENCES regimes(id),
  season TEXT REFERENCES seasons(code),
  game_version TEXT REFERENCES game_versions(code),
  kind TEXT NOT NULL,
  pos_label TEXT,
  x INTEGER, y INTEGER,
  role_id TEXT, focus TEXT,
  map25 TEXT,
  fit_sim REAL, sample_n INTEGER, avg_rating REAL, minutes INTEGER,
  rationale TEXT, starter INTEGER DEFAULT 0, grid_club TEXT, fit_delta REAL, alt_role TEXT,                   -- 근거 서술 전용 (값은 위 컬럼으로)
  UNIQUE(player_id, regime_id, season, game_version, kind)
);
CREATE TABLE squad_entries(
  id INTEGER PRIMARY KEY,
  regime_id INTEGER NOT NULL REFERENCES regimes(id),
  player_id INTEGER NOT NULL REFERENCES players(id),
  label TEXT,                       -- 표시용 오버라이드 (예: '아브라함(보유)') — NULL이면 name_kr
  slot_type TEXT NOT NULL,
  lh TEXT NOT NULL,                 -- OWNED/CONFIRMED/…
  map25 TEXT NOT NULL,
  rate_v REAL, rate_basis TEXT, rate_note TEXT,
  fit_role TEXT, fit_focus TEXT, fit_sim REAL,
  source TEXT, confidence TEXT, sort_order INTEGER, grid_club TEXT, grid_caveat TEXT, pos_only TEXT,
  UNIQUE(regime_id, player_id, slot_type)
);
CREATE TABLE team_tactic_setups(    -- v1 그대로 (team → regime_id)
  id INTEGER PRIMARY KEY,
  regime_id INTEGER REFERENCES regimes(id),
  season TEXT NOT NULL REFERENCES seasons(code),
  game_version TEXT NOT NULL,
  kind TEXT NOT NULL,
  formation TEXT, build_up_style TEXT, defensive_approach TEXT, line_height INTEGER,
  tactic_code TEXT, rationale TEXT, confidence TEXT, ingame_formation TEXT,
  UNIQUE(regime_id, season, game_version, kind)
);
CREATE TABLE transfer_targets(
  id INTEGER PRIMARY KEY,
  team_code TEXT NOT NULL REFERENCES teams(code),
  window TEXT NOT NULL,
  name TEXT NOT NULL, name_kr TEXT, short_label TEXT,
  player_id INTEGER REFERENCES players(id),   -- ⭐ 신설: players 승격 시 연결 (v1은 이름만)
  sofascore_id INTEGER, club TEXT, position TEXT,
  slot TEXT NOT NULL,
  likelihood TEXT, last_news_date TEXT,
  map25 TEXT, tool_x REAL, tool_y REAL, sample_n INTEGER, avg_rating REAL,
  opt_role TEXT, opt_focus TEXT, fit_role TEXT, fit_focus TEXT, fit_sim REAL,
  rationale TEXT, source TEXT, confidence TEXT,
  UNIQUE(team_code, window, name, slot)
);
CREATE TABLE transfer_outgoing(
  id INTEGER PRIMARY KEY,
  team_code TEXT NOT NULL REFERENCES teams(code),
  window TEXT NOT NULL,
  player_id INTEGER NOT NULL REFERENCES players(id),
  dest_club TEXT, likelihood TEXT, last_news_date TEXT,
  rationale TEXT, source TEXT, confidence TEXT,
  UNIQUE(team_code, window, player_id)
);
CREATE TABLE transfer_ledger(
  id INTEGER PRIMARY KEY,
  team_code TEXT NOT NULL REFERENCES teams(code),
  window TEXT NOT NULL, kind TEXT NOT NULL, label TEXT NOT NULL,
  amount_m REAL NOT NULL, note TEXT, source TEXT, confidence TEXT, contract_years REAL,
  UNIQUE(team_code, window, kind, label)
);
CREATE TABLE _migration_log(
  run_at TEXT, v1_path TEXT, note TEXT
);
CREATE TABLE fbref_percentiles(
  id INTEGER PRIMARY KEY,
  player_id INTEGER NOT NULL REFERENCES players(id),
  pulled TEXT,                -- 수집일 YYYY-MM-DD
  pos_group TEXT,             -- FBref 비교 포지션군 원문 (예: 'Midfielders')
  period TEXT,                -- 비교 기간·모집단 원문 (예: 'Last 365 days, Big 5 Leagues')
  metric TEXT NOT NULL,       -- FBref 지표명 영문 원문
  metric_kr TEXT,
  per90 TEXT,                 -- 원값 문자열 그대로 (%·소수 혼재하므로 TEXT)
  percentile INTEGER,         -- 0~100
  source TEXT,
  UNIQUE(player_id, metric, period)
);
CREATE TABLE slot_canon_roles(
  regime_id INTEGER NOT NULL REFERENCES regimes(id),
  formation TEXT NOT NULL,
  pos TEXT NOT NULL,                -- slots.pos와 동일 키
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  role_id TEXT NOT NULL,
  focus TEXT NOT NULL,
  rationale TEXT,                   -- 어느 축·obs에서 왔는지
  source TEXT, confidence TEXT,
  updated TEXT,
  PRIMARY KEY(regime_id, formation, pos, game_version),
  FOREIGN KEY(regime_id, formation, pos) REFERENCES slots(regime_id, formation, pos),
  FOREIGN KEY(game_version, role_id) REFERENCES game_roles(game_version, role_id)
);
CREATE TABLE match_reports(
  id INTEGER PRIMARY KEY,
  event_id INTEGER NOT NULL,
  match_id INTEGER REFERENCES matches(id),
  regime_id INTEGER NOT NULL REFERENCES regimes(id),
  team_code TEXT NOT NULL REFERENCES teams(code),
  season TEXT REFERENCES seasons(code),
  report_date TEXT NOT NULL,
  title TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','complete')),
  tactical_description TEXT NOT NULL,
  tactical_features TEXT NOT NULL,
  tactical_changes TEXT NOT NULL,
  game_implications TEXT NOT NULL,
  report_path TEXT NOT NULL,
  source TEXT NOT NULL,
  confidence TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL, overall_assessment TEXT, key_points TEXT, tac_possession TEXT, tac_defense TEXT, tac_transition TEXT, strengths TEXT, weaknesses TEXT, opp_disruption TEXT, impl_verdict TEXT CHECK (impl_verdict IS NULL OR impl_verdict IN ('유지','추가 관찰','시험 프리셋','정본 변경')), recheck_items TEXT, opp_tac_possession TEXT, opp_tac_defense TEXT, opp_tac_transition TEXT, opp_strengths TEXT, opp_weaknesses TEXT,
  UNIQUE(team_code,event_id)
);
CREATE TABLE match_player_reports(
  report_id INTEGER NOT NULL REFERENCES match_reports(id) ON DELETE CASCADE,
  player_id INTEGER NOT NULL REFERENCES players(id),
  position TEXT NOT NULL,
  tactical_role TEXT NOT NULL,
  characteristics TEXT NOT NULL,
  performance TEXT NOT NULL,
  game_implication TEXT NOT NULL,
  source TEXT NOT NULL,
  confidence TEXT NOT NULL,
  PRIMARY KEY(report_id,player_id)
);
CREATE TABLE match_game_setups(
  report_id INTEGER PRIMARY KEY REFERENCES match_reports(id) ON DELETE CASCADE,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  formation TEXT NOT NULL,
  build_up_style TEXT NOT NULL,
  defensive_approach TEXT NOT NULL,
  line_height INTEGER NOT NULL CHECK(line_height BETWEEN 0 AND 100),
  tactic_code TEXT,
  match_only INTEGER NOT NULL DEFAULT 1 CHECK(match_only=1),
  rationale TEXT NOT NULL,
  source TEXT NOT NULL,
  confidence TEXT NOT NULL
, rule_note TEXT, shape_in_possession TEXT, shape_out_possession TEXT);
CREATE TABLE match_player_prescriptions(
  report_id INTEGER NOT NULL REFERENCES match_reports(id) ON DELETE CASCADE,
  player_id INTEGER NOT NULL REFERENCES players(id),
  game_version TEXT NOT NULL,
  pos_label TEXT NOT NULL,
  role_id TEXT NOT NULL,
  focus TEXT NOT NULL,
  fit_sim REAL,
  starter INTEGER NOT NULL DEFAULT 1,
  sort_order INTEGER,
  rationale TEXT NOT NULL,
  source TEXT NOT NULL,
  confidence TEXT NOT NULL, replaced_player_id INTEGER REFERENCES players(id), minute_on INTEGER, fit_delta REAL, alt_role TEXT, fit_sim_poss REAL, fit_sim_def REAL, alt_role_poss TEXT, fit_delta_poss REAL,
  PRIMARY KEY(report_id,player_id),
  FOREIGN KEY(game_version,role_id,focus)
    REFERENCES game_role_focus(game_version,role_id,focus)
);
CREATE TABLE player_market_values(
  id INTEGER PRIMARY KEY,
  player_id INTEGER NOT NULL REFERENCES players(id),
  val_date TEXT NOT NULL,        -- 평가 기준일 (FotMob/scisports 시계열의 date)
  value_eur INTEGER,             -- 중앙 추정값
  lower_eur INTEGER, upper_eur INTEGER,   -- scisports 신뢰구간
  team_name TEXT,                -- 그 시점 소속 (이적 시 값 점프의 원인을 남긴다)
  source TEXT,
  UNIQUE(player_id, val_date)
);
CREATE TABLE player_status(
  id INTEGER PRIMARY KEY,
  player_id INTEGER NOT NULL REFERENCES players(id),
  pulled TEXT NOT NULL,          -- 수집일 (스냅샷이므로 날짜가 정본이다)
  kind TEXT NOT NULL,            -- injury / contract_end
  value TEXT,                    -- injury: 부상명 · contract_end: YYYY-MM-DD
  detail TEXT,                   -- injury: 복귀 예상 표기 원문
  as_of TEXT,                    -- 소스가 밝힌 갱신일 (injuryInformation.lastUpdated)
  source TEXT, confidence TEXT,
  UNIQUE(player_id, pulled, kind)
);
CREATE TABLE understat_player_matches(
  id INTEGER PRIMARY KEY,
  player_id INTEGER NOT NULL REFERENCES players(id),
  us_match_id INTEGER NOT NULL,   -- Understat match id (경기 조인 키)
  season TEXT,                    -- 시작연도 표기 그대로 ('2025' = 25/26)
  match_date TEXT, h_team TEXT, a_team TEXT,
  position TEXT,                  -- Understat 표기 원문 (FW·AMC·Sub 등)
  minutes INTEGER,
  goals INTEGER, assists INTEGER, shots INTEGER, key_passes INTEGER,
  xg REAL, xa REAL, npxg REAL, xg_chain REAL, xg_buildup REAL,
  source TEXT,
  UNIQUE(player_id, us_match_id)
);
CREATE TABLE "player_evaluations"(
  id INTEGER PRIMARY KEY,
  regime_id INTEGER REFERENCES regimes(id),   -- NULL = 아직 우리 선수가 아니다(영입 후보). 불변규칙 7.
  player_id INTEGER NOT NULL REFERENCES players(id),
  overall TEXT NOT NULL,
  traits TEXT,
  strengths TEXT,
  stat_eval TEXT,
  fit_emery TEXT,
  fit_alonso TEXT,
  fit_iraola TEXT,
  source TEXT,
  confidence TEXT,
  updated TEXT, fotmob_eval TEXT, sample_season TEXT, sample_n INTEGER, sample_minutes INTEGER, sample_avg_rating REAL, sample_as_of TEXT,
  UNIQUE(regime_id, player_id)
);
CREATE TABLE player_shirt_numbers (
  id INTEGER PRIMARY KEY,
  player_id INTEGER NOT NULL REFERENCES players(id),
  team_code TEXT NOT NULL,
  season TEXT NOT NULL,
  shirt_number INTEGER,
  source TEXT,
  confidence TEXT,
  UNIQUE(player_id, team_code, season));
CREATE TABLE transfer_summary(
  team_code TEXT NOT NULL REFERENCES teams(code),
  window TEXT NOT NULL,
  summary TEXT NOT NULL,
  source TEXT NOT NULL,
  confidence TEXT NOT NULL,
  updated TEXT NOT NULL,
  PRIMARY KEY(team_code, window)
);
CREATE TABLE reproduction_limits(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  regime_id INTEGER REFERENCES regimes(id),       -- NULL = 전 체제 공통
  axis TEXT NOT NULL,                              -- manager_profiles.axis 어휘 (pressing/buildup/formation/…)
  real_feature TEXT NOT NULL,                      -- 실축에서 관측·요구되는 것
  limitation TEXT NOT NULL,                        -- 게임 설정 축에 왜 없는가
  workaround TEXT,                                 -- 근사 수단(있으면)
  source TEXT NOT NULL, confidence TEXT NOT NULL,
  added TEXT NOT NULL
);
CREATE TABLE ingame_captures(
  id INTEGER PRIMARY KEY,
  captured TEXT NOT NULL,                       -- YYYY-MM-DD
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  regime_id INTEGER REFERENCES regimes(id),
  tactic_code TEXT,                             -- 그 경기에 쓴 FC 공유 코드(12자) — team_tactic_setups.tactic_code와 대조
  report_id INTEGER REFERENCES match_reports(id),  -- 경기 전용 프리셋을 재현한 경우
  player_id INTEGER REFERENCES players(id),
  image_path TEXT NOT NULL,
  attack_dir TEXT NOT NULL,                     -- up/down/left/right (스크린샷 안 공격 방향)
  box TEXT,                                     -- 피치 픽셀 상자 x0,y0,x1,y1
  cells TEXT NOT NULL,                          -- 25칸 가중치 CSV
  map25 TEXT NOT NULL,
  ref_kind TEXT,                                -- 'player:<id>:<kind>' | 'kernel:<role>/<focus>@x<n>'
  ref_map25 TEXT,
  cosine REAL,
  note TEXT, source TEXT NOT NULL, confidence TEXT NOT NULL
);
CREATE TABLE player_card_items(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  ea_item_id INTEGER NOT NULL,      -- fut.gg eaId. 프로모 카드는 base와 다른 id를 받는다
  base_ea_id INTEGER,               -- 그 선수의 base eaId (= player_game_stats 카드 URL의 27-{id})
  is_base INTEGER NOT NULL DEFAULT 0,
  player_id INTEGER REFERENCES players(id),
  name_kr TEXT NOT NULL,            -- 표시용 (조인 금지 — 사람 조인은 player_id)
  rarity_ea_id INTEGER, rarity_name TEXT,     -- 'Rare' / 'Team of the Week' / …
  released_at TEXT,                 -- 아이템 createdAt(EA 공개일) — 시점 축
  club TEXT, positions TEXT, best_pos TEXT,
  ovr INTEGER, pac INTEGER, sho INTEGER, pas INTEGER, dri INTEGER, def INTEGER, phy INTEGER,
  attrs TEXT, playstyles TEXT,      -- attrs는 한글 라벨 JSON(다른 표와 같은 키), playstyles는 '…, …+' 문자열
  roles_plus TEXT, roles_plus_plus TEXT,      -- ⛔ FC27 역할 id는 카탈로그 미공개라 **raw id 목록**으로 둔다
  skill_moves INTEGER, weak_foot INTEGER, accelerate TEXT, preferred_foot TEXT,
  card_image_url TEXT, futgg_url TEXT,
  source TEXT, confidence TEXT, acquisition TEXT, is_special INTEGER, first_seen TEXT, nation TEXT, league TEXT, chem_extra TEXT, is_icon INTEGER, is_hero INTEGER, height_cm INTEGER, weight_kg INTEGER, birthdate TEXT, simple_card_url TEXT, render_url TEXT, is_real_face INTEGER, club_ea_id INTEGER, sibling_club_ea_id INTEGER, league_ea_id INTEGER, grading_score INTEGER,
  UNIQUE(game_version, ea_item_id)
);
CREATE TABLE match_videos(
  id INTEGER PRIMARY KEY,
  video_id TEXT NOT NULL,           -- 유튜브 id (전사 파일명의 앞부분)
  lang TEXT,                        -- 전사 언어 (en/es/pt/…)
  report_id INTEGER REFERENCES match_reports(id) ON DELETE SET NULL,  -- 경기 귀속(없으면 NULL = 시즌·선수 축)
  regime_id INTEGER REFERENCES regimes(id),   -- 팀 축 필터용 (불변규칙 6 — 팀은 team_code/regime로 조인)
  team_code TEXT REFERENCES teams(code),
  channel TEXT NOT NULL,            -- 채널명 (UTV | Aston Villa Fan Channel · The Villans · 1874 …)
  title TEXT,                       -- 영상 제목
  published TEXT,                   -- 게시일. '경' 접미가 붙은 추정치는 published_approx=1
  published_approx INTEGER NOT NULL DEFAULT 0,
  url TEXT,
  transcript_path TEXT,             -- reports/transcripts/{id}.{lang}.md
  kind TEXT,                        -- 경기반응 / 전술분석 / 선수스카우팅 / 감독회견 / 상대팀 / 프리시즌
  summary TEXT,                     -- ⑶ 사람이 쓴 핵심 요약 (NULL = 아직 안 씀)
  key_points TEXT,                  -- ⑶ 줄바꿈 구분 핵심 포인트
  obs_refs TEXT,                    -- ⑵ 이 전사를 인용한 observations id 목록(CSV) — 자동 산출
  source TEXT, confidence TEXT, side TEXT CHECK(side IN ('v','o','n')),
  UNIQUE(video_id, lang)
);
CREATE TABLE video_impl_claims(
  id INTEGER PRIMARY KEY,
  video_id TEXT NOT NULL,           -- match_videos.video_id (lang은 묶지 않는다 — 주장은 언어와 무관)
  axis TEXT NOT NULL,               -- role / focus / team_axis / instruction / limit / none
  player_id INTEGER REFERENCES players(id),
  team_code TEXT REFERENCES teams(code),
  role_id TEXT,                     -- 우리 역할 어휘(kernel role_group의 키) — ⛔ 자유 문자열 금지
  focus TEXT,                       -- Attack / Support / Balanced / Build-Up / Roaming / Ball-Winning / Aggressive …
  field TEXT,                       -- team_axis·instruction·limit에서 무엇을 건드리는가
  value TEXT,                       -- 그 필드의 주장값
  quote TEXT,                       -- ⭐ 전사 원문 인용(불변규칙 11 — 한국어 번역 병기)
  verdict TEXT NOT NULL,            -- APPLIED / HELD / REJECTED / PENDING / NA
  verdict_note TEXT,                -- ⛔ HELD·REJECTED는 사유·재판정 조건 필수(G17)
  source TEXT, confidence TEXT,
  added TEXT NOT NULL DEFAULT (date('now'))
, field_kr TEXT, value_kr TEXT, headline_kr TEXT, points_kr TEXT, issue_id INTEGER REFERENCES claim_issues(id));
CREATE TABLE player_evolutions(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  player_id INTEGER REFERENCES players(id),
  base_ea_id INTEGER NOT NULL,      -- 진화 대상 base 카드(= player_card_items.base_ea_id)
  name_kr TEXT NOT NULL,            -- 표시용 (조인 금지)
  path_key TEXT NOT NULL,           -- 이 경로를 식별하는 evolution id 사슬 '2499' / '2488>2491'
  evolution_ids TEXT NOT NULL,      -- JSON 배열
  evolution_names TEXT NOT NULL,    -- ' → '로 이은 단계 이름
  evolution_urls TEXT,              -- fut.gg 경로 URL(들), 줄바꿈 구분
  steps INTEGER NOT NULL,           -- 단계 수
  coins_cost INTEGER, points_cost INTEGER,
  training_time INTEGER,            -- 초
  is_expired INTEGER NOT NULL DEFAULT 0,
  ovr_before INTEGER, ovr_after INTEGER,
  upgrades TEXT,                    -- 속성 델타 JSON(한글 라벨 — 다른 표와 같은 키)
  six_before TEXT, six_after TEXT,  -- 6대 스탯 JSON(PAC/SHO/PAS/DRI/DEF/PHY, GK는 DIV/HAN/KIC/REF/SPD/POS)
  playstyles_after TEXT,            -- 결과 카드 PlayStyles ('…, …+')
  roles_plus_after TEXT,            -- ⭐ 결과 카드 Role+ raw id JSON (roles 카탈로그 plusEaId로 해석)
  roles_plus_plus_after TEXT,       -- ⭐ 결과 카드 Role++ raw id JSON (plusPlusEaId로 해석)
  source TEXT, confidence TEXT,
  pulled TEXT NOT NULL, path_json TEXT, path_choices TEXT, last_seen TEXT,             -- 수집일 — 진화는 기간제라 시점이 정본이다
  UNIQUE(game_version, base_ea_id, path_key, pulled)
);
CREATE TABLE fc_role_familiarity_map(
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  ea_id INTEGER NOT NULL,           -- plusEaId 또는 plusPlusEaId
  kind TEXT NOT NULL CHECK(kind IN ('plus','plusplus')),
  slug TEXT NOT NULL,               -- 'cm-box-to-box'
  name TEXT NOT NULL,               -- 'Box-To-Box'
  position_name TEXT,               -- 'CM'
  source TEXT, confidence TEXT, pulled TEXT NOT NULL,
  PRIMARY KEY(game_version, ea_id, kind)
);
CREATE TABLE fc_evolutions(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  evo_id INTEGER NOT NULL,              -- fut.gg evolution id (= 034 path_key의 구성 요소)
  name TEXT NOT NULL,
  slug TEXT, url TEXT, description TEXT,
  category TEXT,                        -- categoryName (없으면 NULL)
  unlock_text TEXT,                     -- customUnlockable / sbcName / objectiveGroupName 중 있는 것
  coins_cost INTEGER, points_cost INTEGER, token_cost INTEGER,
  repeatability INTEGER,                -- repeatabilityCount (1=1회, n=반복 가능 횟수)
  is_reward INTEGER NOT NULL DEFAULT 0, -- isRewardEvolution (시즌패스·목표 보상)
  is_gk INTEGER NOT NULL DEFAULT 0,
  is_timed INTEGER NOT NULL DEFAULT 0,
  training_time INTEGER,                -- 초 (훈련 캠프형)
  created_at TEXT, end_time TEXT, end_submission_time TEXT,
  requirements_text TEXT,               -- JSON [{label,value}] — 사람이 읽는 요구조건
  total_upgrades_text TEXT,             -- JSON [{label,value,maxValue}]
  levels TEXT,                          -- JSON 단계별 upgrades·challenges·upgradeOptions (선택형은 options로 갈린다)
  allowed_prior_ids TEXT,               -- JSON — 이 진화 전에 거쳐야/거칠 수 있는 진화 id
  number_of_players INTEGER,            -- fut.gg 집계 적용 가능 선수 수(전체 DB 기준)
  is_expired INTEGER NOT NULL DEFAULT 0,
  source TEXT, confidence TEXT,
  pulled TEXT NOT NULL, carried_from TEXT, name_kr TEXT, description_kr TEXT, levels_kr TEXT, repeat_total_ea INTEGER, ea_evo_id INTEGER, event_token_id INTEGER, do_not_generate INTEGER,                 -- 진화는 기간제 — 시점이 정본
  UNIQUE(game_version, evo_id, pulled)
);
CREATE TABLE fut_accounts(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,            -- 표시명 (예: 'main-ps5')
  platform TEXT,                        -- PS / Xbox / PC
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  notes TEXT,
  created TEXT NOT NULL
, season_pass_level INTEGER, has_premium_pass INTEGER, unlocks_checked TEXT);
CREATE TABLE fut_evolution_log(
  id INTEGER PRIMARY KEY,
  club_player_id INTEGER NOT NULL REFERENCES fut_club_players(id),
  evo_id INTEGER NOT NULL, evo_name TEXT NOT NULL,
  level INTEGER,                              -- 다단계 진화의 단계(1부터)
  applied_at TEXT NOT NULL, completed_at TEXT,
  ovr_before INTEGER, ovr_after INTEGER,
  six_before TEXT, six_after TEXT,            -- JSON
  attrs_delta TEXT,                           -- JSON {한글 라벨: +n}
  playstyles_after TEXT, roles_plus_after TEXT, roles_plus_plus_after TEXT,
  source TEXT, confidence TEXT, notes TEXT
, is_void INTEGER NOT NULL DEFAULT 0, attrs_after TEXT, removed_at TEXT, removed_how TEXT, positions_after TEXT);
CREATE TABLE player_card_prices(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  ea_item_id INTEGER NOT NULL,          -- player_card_items.ea_item_id
  player_id INTEGER REFERENCES players(id),
  price INTEGER,                        -- 코인. NULL = 시세 미형성(hasPrice=0)
  has_price INTEGER NOT NULL DEFAULT 0,
  momentum REAL,                        -- fut.gg momentumPercentage (추세)
  platform TEXT NOT NULL DEFAULT 'console',   -- fut.gg 기본 표시 플랫폼
  source TEXT, confidence TEXT,
  pulled TEXT NOT NULL,
  UNIQUE(game_version, ea_item_id, platform, pulled)
);
CREATE TABLE game_role_key_attrs(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  role_id TEXT NOT NULL,
  attr TEXT NOT NULL,
  weight INTEGER NOT NULL CHECK(weight BETWEEN 1 AND 3),
  source TEXT NOT NULL DEFAULT 'docs/20·22 역할 설명 기반 판단 (2026-09-18)',
  confidence TEXT NOT NULL DEFAULT 'MEDIUM — EA 미공개, 역할 서술에서 판단한 가중',
  UNIQUE(game_version, role_id, attr)
);
CREATE TABLE tactic_change_log(
  id INTEGER PRIMARY KEY,
  regime_id INTEGER NOT NULL REFERENCES regimes(id),
  layer TEXT NOT NULL CHECK(layer IN ('slot_canon','team_setup','starter')),
  key TEXT NOT NULL,                 -- slot_canon: 'formation|pos' · team_setup: 'season|kind' · starter: 'pos_label'
  before TEXT,                       -- NULL = 신설
  after TEXT,                        -- NULL = 삭제
  changed_at TEXT NOT NULL,          -- 날짜(YYYY-MM-DD)
  reason TEXT NOT NULL,              -- 왜 바뀌었나 — obs# 참조 권장
  source TEXT NOT NULL               -- 'git:<hash>' (backfill) 또는 'tactic_changes.py <날짜>'
);
CREATE TABLE match_events(
  id INTEGER PRIMARY KEY,
  match_id INTEGER NOT NULL REFERENCES matches(id),
  minute INTEGER NOT NULL,             -- 90+3 은 93
  added INTEGER,                       -- 추가시간 표기용(3) — minute은 합산값
  side TEXT NOT NULL CHECK(side IN ('v','o')),   -- v=우리 팀(matches.team_code) · o=상대
  kind TEXT NOT NULL CHECK(kind IN ('goal','own_goal','penalty_goal','penalty_miss','sub','yellow','red','gk_change','var')),
  player_id INTEGER REFERENCES players(id),
  player_name TEXT,                    -- 상대 선수 등 미등록자 표시용
  assist_player_id INTEGER REFERENCES players(id),
  assist_name TEXT,
  player_out_id INTEGER REFERENCES players(id),  -- sub: 나간 선수
  player_out_name TEXT,
  score_v INTEGER, score_o INTEGER,    -- 이 이벤트 직후 스코어(득점류만)
  note TEXT,
  source TEXT NOT NULL, confidence TEXT
);
CREATE TABLE match_period_stats(
  id INTEGER PRIMARY KEY,
  match_id INTEGER NOT NULL REFERENCES matches(id),
  period TEXT NOT NULL CHECK(period IN ('1H','2H','ET')),
  possession_v REAL, xg_v REAL, xg_o REAL, shots_v INTEGER, shots_o INTEGER, sot_v INTEGER, sot_o INTEGER,
  ppda_v REAL, ppda_o REAL,
  source TEXT NOT NULL, confidence TEXT,
  UNIQUE(match_id, period)
);
CREATE TABLE match_shots(
  id INTEGER PRIMARY KEY,
  match_id INTEGER NOT NULL REFERENCES matches(id),
  minute INTEGER NOT NULL, added INTEGER,
  side TEXT NOT NULL CHECK(side IN ('v','o')),
  player_id INTEGER REFERENCES players(id), player_name TEXT,
  xg REAL, xgot REAL,
  outcome TEXT,                 -- goal / save / miss / block / post (제공사 어휘를 정규화)
  situation TEXT,               -- regular / corner / set-piece / fast-break / penalty / free-kick (제공사 어휘 그대로)
  body_part TEXT,
  x REAL, y REAL,               -- 제공사 좌표 그대로(SofaScore: 공격 방향 x 0~100, y 0~100 · FotMob: x 0~105, y 0~68) — 화면이 provider별로 변환
  provider TEXT NOT NULL,       -- 'SofaScore' | 'FotMob'
  source TEXT NOT NULL, confidence TEXT
);
CREATE TABLE fc_meta_snapshots(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  pulled TEXT NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('setting','tactic')),
  category TEXT NOT NULL,          -- passing / shooting / defending / switching / camera / control / formation / team_setting
  item TEXT NOT NULL,              -- 설정 이름 또는 포메이션 이름
  value TEXT,                      -- 권장값 또는 사용률 요약
  alternatives TEXT,               -- 갈리는 선택지·수치 범위
  scope TEXT,                      -- competitive / general / pro / community
  priority INTEGER CHECK(priority BETWEEN 1 AND 3),
  rationale TEXT,                  -- 왜 그런가(가능하면 FC27 시스템 변경과 연결)
  source TEXT NOT NULL, confidence TEXT NOT NULL,
  UNIQUE(game_version, pulled, kind, category, item)
);
CREATE TABLE fc_chemistry_styles(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  style_id INTEGER NOT NULL,        -- fut.gg 내부 id(1=Basic … 24=Cat). EA 소모품 id와 다르다
  name TEXT NOT NULL,               -- 'Hawk' · 'Engine' …
  is_gk INTEGER NOT NULL DEFAULT 0,
  boosts TEXT NOT NULL,             -- {"공격 위치 선정": 9, …} — 최대 케미(3) 기준 한글 속성 라벨 JSON
  pulled TEXT NOT NULL,
  source TEXT NOT NULL, confidence TEXT NOT NULL, ea_id INTEGER,
  UNIQUE(game_version, style_id)
);
CREATE TABLE fut_squads(
  account_id INTEGER PRIMARY KEY REFERENCES fut_accounts(id),
  title TEXT, formation_id TEXT,
  manager_nation_id INTEGER, manager_league_id INTEGER,   -- 케미 감독 보너스(+1) 판정에 쓴다
  build_up_style_id INTEGER, defensive_approach_id INTEGER, custom_def_value INTEGER,
  synced_at TEXT NOT NULL, source TEXT NOT NULL
);
CREATE TABLE fut_squad_slots(
  account_id INTEGER NOT NULL REFERENCES fut_accounts(id),
  grp TEXT NOT NULL,            -- FIELD / SUBSTITUTE
  idx INTEGER NOT NULL,         -- 포메이션 슬롯 순서(FIELD 0=GK …)
  ea_item_id INTEGER,
  gg_player_id TEXT,
  synced_at TEXT NOT NULL,
  PRIMARY KEY(account_id, grp, idx)
);
CREATE TABLE fc_face_stats(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  face_key TEXT NOT NULL,        -- facePace / gkFaceDiving …
  abbr TEXT NOT NULL,            -- PAC / DIV …
  is_gk INTEGER NOT NULL DEFAULT 0,
  attr TEXT NOT NULL,            -- 한글 속성 라벨(다른 표와 같은 키)
  weight REAL NOT NULL,
  pulled TEXT NOT NULL, source TEXT NOT NULL, confidence TEXT NOT NULL,
  UNIQUE(game_version, face_key, attr)
);
CREATE TABLE fut_tactics (
  account_id        INTEGER NOT NULL,
  pulled            TEXT    NOT NULL,          -- 우리가 읽은 날
  tactic_code       TEXT,                      -- 인게임 공유 코드
  title             TEXT,
  formation         TEXT,                      -- 화면 표기 그대로(예: 4-2-3-1 (2))
  formation_id      TEXT,
  build_up_style    TEXT,                      -- 화면 표기(예: Balanced)
  defensive_approach TEXT,
  line_height       INTEGER,                   -- 커스텀 수비 접근 값
  is_custom_def     INTEGER DEFAULT 0,
  chemistry         INTEGER,
  squad_name        TEXT,
  last_updated_at   TEXT,                      -- fut.gg가 기록한 마지막 변경 시각(UTC)
  source            TEXT,
  confidence        TEXT, setup_kind TEXT, setup_diff TEXT,
  PRIMARY KEY (account_id, pulled)
);
CREATE TABLE fut_tactic_roles (
  account_id   INTEGER NOT NULL,
  pulled       TEXT    NOT NULL,
  position_id  INTEGER NOT NULL,               -- EA positionUniqueId
  position_name TEXT,                          -- GK/RB/CB/...
  role_ea_id   INTEGER,
  role_name    TEXT,
  focus        TEXT,
  PRIMARY KEY (account_id, pulled, position_id)
);
CREATE TABLE futgg_chem_signals (
  id INTEGER PRIMARY KEY,
  ea_item_id INTEGER NOT NULL,
  pulled TEXT NOT NULL,              -- 수집일 (스냅샷이므로 날짜가 정본)
  style_name TEXT NOT NULL,          -- fut.gg 표기 그대로 (Basic/Sniper/…)
  accelerate TEXT,                   -- 그 스타일 적용 시 AcceleRATE: Controlled/Explosive/Lengthy
  vote_pct REAL,                     -- 커뮤니티 투표 비율(%) · 투표 없으면 NULL
  source TEXT,
  confidence TEXT, last_seen TEXT,
  UNIQUE(ea_item_id, pulled, style_name)
);
CREATE TABLE fc_objective_tasks(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  group_slug TEXT NOT NULL,          -- /objectives/seasonal/82-ones-we-watched-... 의 경로
  group_name TEXT,                   -- 화면 표기 그룹명
  group_category TEXT,               -- seasonal / campaigns / mastery / foundations / fc-pro …
  task_name TEXT NOT NULL,           -- fc_evolutions.unlock_text와 맞추는 키
  task_text TEXT,                    -- 실제 조건 문장(원문)
  task_text_kr TEXT,                 -- 한국어 번역(불변규칙 11)
  reward TEXT,                       -- 이 과제의 보상 표기(예: Evo Unlock)
  source TEXT, confidence TEXT,
  pulled TEXT NOT NULL, task_ea_id INTEGER, reward_sp INTEGER, modes TEXT,
  UNIQUE(game_version, group_slug, task_name, pulled)
);
CREATE TABLE fc_playstyle_ids(
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  ea_id INTEGER NOT NULL,
  name TEXT NOT NULL,
  source TEXT, confidence TEXT, pulled TEXT NOT NULL,
  PRIMARY KEY(game_version, ea_id)
);
CREATE TABLE fc_evolution_eligibility(
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  evo_id       INTEGER NOT NULL,
  player_id    INTEGER NOT NULL REFERENCES players(id),
  ea_item_id   INTEGER NOT NULL,     -- 적용 대상 카드 (base일 수도 특별 카드일 수도 있다)
  is_base      INTEGER,              -- 그 카드가 기본 카드인가 — paths 축이 덮는지와 직결된다
  pulled       TEXT NOT NULL,        -- 진화는 기간제다. 덮지 않고 날짜별로 쌓는다.
  source       TEXT,
  PRIMARY KEY (game_version, evo_id, ea_item_id, pulled)
);
CREATE TABLE fut_evolution_unlocks(
  account_id INTEGER NOT NULL REFERENCES fut_accounts(id),
  evo_id     INTEGER NOT NULL,
  unlocked   INTEGER NOT NULL DEFAULT 1,   -- 1=해금됨 0=명시적으로 아직 아님
  noted      TEXT,                          -- 확인한 날
  note       TEXT,
  PRIMARY KEY (account_id, evo_id)
);
CREATE TABLE fut_club_player_stats(
  club_player_id INTEGER NOT NULL REFERENCES fut_club_players(id),
  pulled         TEXT NOT NULL,             -- 수집일 — 누적값이라 시점이 정본이다
  games_played   INTEGER, goals INTEGER, assists INTEGER,
  yellow_cards   INTEGER, red_cards INTEGER,
  ga             REAL,                      -- fut.gg가 계산해 주는 경기당 공격포인트
  lifetime_games_played INTEGER, lifetime_goals INTEGER, lifetime_assists INTEGER,
  lifetime_yellow_cards INTEGER, lifetime_red_cards INTEGER,
  source TEXT, confidence TEXT,
  PRIMARY KEY(club_player_id, pulled)
);
CREATE TABLE fc_sbc_sets(
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  set_ea_id    INTEGER NOT NULL,
  pulled       TEXT NOT NULL,              -- 수집일 — SBC는 기간제라 시점이 정본이다
  name TEXT NOT NULL, slug TEXT, description TEXT,
  category TEXT,                           -- players / upgrades / challenges / foundations …
  end_time TEXT, is_expired INTEGER NOT NULL DEFAULT 0,
  is_repeatable INTEGER, repeatability_mode TEXT, number_of_repeats INTEGER,
  repeat_refresh_text TEXT,
  challenges_count INTEGER,
  awards_text TEXT,                        -- 세트 보상 표기(JSON)
  url TEXT, source TEXT, confidence TEXT,
  PRIMARY KEY(game_version, set_ea_id, pulled)
);
CREATE TABLE fc_sbc_challenges(
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  set_ea_id       INTEGER NOT NULL,
  challenge_ea_id INTEGER NOT NULL,
  pulled TEXT NOT NULL,
  name TEXT NOT NULL, description TEXT,
  challenge_type TEXT, eligibility_op TEXT,   -- AND / OR — 조건을 어떻게 묶는지
  requirements_text TEXT,                     -- ⭐ fut.gg 원문 배열(JSON) — 판정의 원료
  awards_text TEXT,
  cheapest_price INTEGER,                     -- fut.gg가 계산한 최저 해법 가격(참고용 · 우리 계산 아님)
  source TEXT, confidence TEXT, score_requirement INTEGER,
  PRIMARY KEY(game_version, challenge_ea_id, pulled)
);
CREATE TABLE fut_sbc_log(
  id INTEGER PRIMARY KEY,
  account_id      INTEGER NOT NULL REFERENCES fut_accounts(id),
  game_version    TEXT NOT NULL REFERENCES game_versions(code),
  set_ea_id       INTEGER NOT NULL,
  challenge_ea_id INTEGER NOT NULL,
  completed_at    TEXT,                 -- 사용자가 알려 준 완료일(모르면 보고받은 날)
  squad_note      TEXT,                 -- 어떤 카드로 냈는지(알면) — 카드 소모 추적의 단서
  source TEXT, confidence TEXT, notes TEXT, logged_at TEXT,
  UNIQUE(account_id, game_version, challenge_ea_id)
);
CREATE TABLE fc_sbc_formations(
  game_version    TEXT NOT NULL REFERENCES game_versions(code),
  challenge_ea_id INTEGER NOT NULL,
  formation       TEXT NOT NULL,           -- '4-2-3-1' 같은 표기. FORMS 키와 맞춘다
  source TEXT, confidence TEXT, updated TEXT, blocked_slots TEXT,
  PRIMARY KEY(game_version, challenge_ea_id)
);
CREATE TABLE fc_formations(
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  ea_id   INTEGER NOT NULL,
  name    TEXT NOT NULL,
  slots   TEXT NOT NULL,          -- JSON [{i, uniq, gen, label, x, y}] — x·y는 우리 피치 좌표(%)
  source TEXT, confidence TEXT, pulled TEXT NOT NULL,
  PRIMARY KEY(game_version, ea_id)
);
CREATE TABLE fc_sbc_exclusions(
  game_version    TEXT NOT NULL REFERENCES game_versions(code),
  challenge_ea_id INTEGER NOT NULL,
  club_player_id  INTEGER NOT NULL REFERENCES fut_club_players(id),
  reason          TEXT,
  added           TEXT,
  PRIMARY KEY(game_version, challenge_ea_id, club_player_id)
);
CREATE TABLE "fut_club_players"(
  id INTEGER PRIMARY KEY,
  account_id INTEGER NOT NULL REFERENCES fut_accounts(id),
  player_id INTEGER REFERENCES players(id),   -- 우리 DB 선수면 연결(조인 규칙: player_id)
  ea_item_id INTEGER,                         -- 보유 아이템(카드) id — player_card_items.ea_item_id
  name TEXT NOT NULL,                         -- 표시용
  acquired TEXT, acquired_how TEXT,           -- 입수일·경로(팩/이적시장/보상/SBC)
  -- ⭐ 'sbc' = SBC에 제출해 소모됨(2026-09-26, migration 072). 'sold'(판매)와 구분한다.
  status TEXT NOT NULL DEFAULT 'owned' CHECK(status IN ('owned','sold','discarded','sbc')),
  current_ovr INTEGER, current_six TEXT,      -- 마지막 기록 시점 상태(진화 적용 후 갱신)
  current_playstyles TEXT, current_roles_plus TEXT, current_roles_plus_plus TEXT,
  evo_count INTEGER NOT NULL DEFAULT 0,       -- 적용한 진화 단계 수(로그와 일치해야 한다)
  notes TEXT,
  updated TEXT NOT NULL, chem_style_ea INTEGER, chem_points INTEGER, gg_player_id TEXT, synced_at TEXT, current_attrs TEXT, is_untradeable INTEGER, is_in_active_squad INTEGER, is_captain INTEGER, kit_number INTEGER, number_of_owners INTEGER,
  -- 어느 챌린지에 넣었나(status='sbc'일 때만). 되돌리기와 출처 추적용.
  sbc_challenge_ea_id INTEGER, is_loan INTEGER, loan_games INTEGER, ea_evo_history TEXT, ea_evo_active TEXT, is_on_transfer_list INTEGER, tl_state TEXT, tl_buy_now INTEGER, tl_expires TEXT, tl_last_seen TEXT, card_art TEXT, current_skill_moves INTEGER, current_weak_foot INTEGER, current_positions TEXT,
  UNIQUE(account_id, ea_item_id)
);
CREATE TABLE fc_sbc_fixed(
  game_version    TEXT NOT NULL REFERENCES game_versions(code),
  challenge_ea_id INTEGER NOT NULL,
  slot            TEXT NOT NULL,          -- 그 칸의 표시 이름(RW·LCB…). fc_formations.slots[].label과 같은 표기
  ea_item_id      INTEGER,                -- 확정되면 적는다. 모르면 NULL(아래 카드 사실로 판정한다)
  name            TEXT NOT NULL,
  ovr             INTEGER, club TEXT, league TEXT, nation TEXT, positions TEXT,
  is_special      INTEGER NOT NULL DEFAULT 0,
  source TEXT, confidence TEXT, updated TEXT,
  PRIMARY KEY(game_version, challenge_ea_id, slot)
);
CREATE TABLE fc_sbc_hidden(
  game_version    TEXT NOT NULL REFERENCES game_versions(code),
  challenge_ea_id INTEGER NOT NULL,
  reason          TEXT,
  source TEXT, added TEXT,
  PRIMARY KEY(game_version, challenge_ea_id)
);
CREATE TABLE fc_rarity_assets(
  game_version  TEXT NOT NULL,
  rarity_ea_id  INTEGER NOT NULL,
  rarity_name   TEXT,
  level         INTEGER NOT NULL,        -- 1 브론즈 · 2 실버 · 3 골드
  image_url     TEXT,                    -- 빈 판(large)
  compact_url   TEXT,
  line_color    TEXT,                    -- 테두리/구분선 색 (#RRGGBB 없이 6자리)
  text_color    TEXT,
  dominant_color TEXT,
  is_special    INTEGER DEFAULT 0,
  pulled        TEXT NOT NULL,
  source        TEXT,
  confidence    TEXT,
  PRIMARY KEY(game_version, rarity_ea_id, level, pulled)
);
CREATE TABLE fc_gallery_sets(
  game_version  TEXT NOT NULL,
  set_id        INTEGER NOT NULL,
  category_id   INTEGER, category_name TEXT,
  name          TEXT, slug TEXT, description TEXT,
  required_cards INTEGER,          -- 예: 아스널 20장
  total_tokens  INTEGER,           -- 그 세트가 줄 수 있는 토큰 총량
  club_ea_id    INTEGER, league_ea_id INTEGER, rarity_ea_id INTEGER,
  start_time    TEXT,
  grades_json   TEXT,              -- [{name:'D',threshold:10}, …] — 등급 임계(점수)
  pulled        TEXT NOT NULL,
  source TEXT, confidence TEXT,
  PRIMARY KEY(game_version, set_id, pulled)
);
CREATE TABLE fc_gallery_tiers(
  game_version TEXT NOT NULL,
  set_id       INTEGER NOT NULL,
  grade        TEXT NOT NULL,      -- D·C·B·A·S
  threshold    INTEGER,            -- 그 등급에 필요한 점수
  tokens       INTEGER,            -- 그 등급에서 받는 토큰
  cost         INTEGER,            -- 조합 총 코인 (⚠️ 시세라 회차마다 바뀐다)
  peak_price   INTEGER,            -- 조합에서 가장 비싼 카드
  total_score  INTEGER,
  items_json   TEXT,               -- [{eaId, price}, …]
  pulled       TEXT NOT NULL,
  source TEXT, confidence TEXT,
  PRIMARY KEY(game_version, set_id, grade, pulled)
);
CREATE TABLE "fc_sbc_solutions"(
  game_version    TEXT NOT NULL REFERENCES game_versions(code),
  challenge_ea_id INTEGER NOT NULL,
  pulled          TEXT NOT NULL,          -- 판정일 = 그날의 보유 카드 기준이라는 뜻
  account_id      INTEGER REFERENCES fut_accounts(id),
  verdict         TEXT NOT NULL CHECK(verdict IN ('ok','impossible','not_found','oneclick','unparsed','need_form')),
  squad_json      TEXT,                   -- 찾은 스쿼드(선수 id·이름·OVR·클럽·리그·국적)
  team_rating     INTEGER, chem_total INTEGER,
  pool_size       INTEGER,                -- 1인 조건을 통과한 보유 카드 수
  note            TEXT,                   -- 못 맞춘 조건·못 읽은 문장 등
  source TEXT, confidence TEXT,
  PRIMARY KEY(game_version, challenge_ea_id, pulled)
);
CREATE TABLE fc_position_ovr_weights(
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  pos_group    TEXT NOT NULL,          -- GK·CB·FB·CDM·CM·CAM·WM·WF·ST (포지션→그룹은 core/position_ovr.py)
  attr         TEXT NOT NULL,          -- 29속성 한국어 키(core/futgg_attrs.ATTR_KR 값)
  weight_pct   INTEGER NOT NULL,       -- 정수 %. 그룹 합 = 100
  fitted       TEXT NOT NULL,          -- 적합 회차(날짜)
  sample_n     INTEGER,                -- 그 그룹 표본 수
  test_n       INTEGER,                -- 시험셋(적합에 안 쓴 30%) 수
  test_exact   INTEGER,                -- 시험셋 정확 일치 수
  test_within1 INTEGER,                -- 시험셋 ±1 이내 수
  source TEXT, confidence TEXT,
  PRIMARY KEY(game_version, pos_group, attr, fitted)
);
CREATE TABLE fut_gallery_eval(
  game_version TEXT NOT NULL,
  set_id       INTEGER NOT NULL,
  pulled       TEXT NOT NULL,
  eligible_n   INTEGER,          -- 세트에 넣을 수 있는 보유 카드 수
  required_n   INTEGER,          -- 세트 칸 수
  base_score   INTEGER,          -- 상위 required_n장 아이템 점수 합(태그 보너스 제외 = 하한)
  grade        TEXT,             -- 그 점수로 닿는 최고 등급(D~S) · 없으면 NULL
  next_grade   TEXT, next_gap INTEGER,
  prev_grade   TEXT,             -- 직전 회차의 grade
  card_ids     TEXT,             -- 고른 카드 fut_club_players.id JSON
  supported    INTEGER NOT NULL DEFAULT 1,   -- 0이면 대상 규칙 미상(판정하지 않음)
  source TEXT, confidence TEXT, est_score INTEGER, est_grade TEXT, tag_detail TEXT,
  PRIMARY KEY(game_version, set_id, pulled)
);
CREATE TABLE fut_gallery_completions(
  id           INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL,
  set_id       INTEGER NOT NULL,
  grade        TEXT NOT NULL CHECK(grade IN ('D','C','B','A','S')),
  completed_at TEXT NOT NULL,
  score        INTEGER,          -- 기록 시점 우리 계산(태그 제외 하한) — 인게임 점수와 다를 수 있다
  card_ids     TEXT,             -- 넣은 카드 fut_club_players.id JSON — 우리 제안대로 넣었을 때만(아니면 NULL)
  source TEXT, notes TEXT
);
CREATE TABLE fut_sbc_storage(
  id           INTEGER PRIMARY KEY,
  account_id   INTEGER NOT NULL REFERENCES fut_accounts(id),
  game_version TEXT NOT NULL,
  ea_item_id   INTEGER NOT NULL,            -- player_card_items.ea_item_id (카드 정보는 거기서)
  name         TEXT NOT NULL,
  status       TEXT NOT NULL DEFAULT 'stored' CHECK(status IN ('stored','used','removed')),
  added_at     TEXT NOT NULL,
  used_challenge_ea_id INTEGER, used_at TEXT,
  source TEXT, notes TEXT
, gg_player_id TEXT, synced_at TEXT);
CREATE TABLE fut_gallery_placed(
  id            INTEGER PRIMARY KEY,
  game_version  TEXT NOT NULL,
  set_id        INTEGER NOT NULL,
  captured_at   TEXT NOT NULL,
  slot          INTEGER NOT NULL,          -- 화면 순서(1부터)
  score         INTEGER NOT NULL,          -- 화면의 아이템 점수
  ovr           INTEGER, pos TEXT,         -- 카드 표기(주 포지션)
  nation        TEXT,                      -- 국기 판독(틀릴 수 있다 — 매칭 보조)
  ea_item_id    INTEGER,                   -- 식별되면(원장 또는 player_card_items에서 점수·OVR·포지션·국적이 하나로 맞을 때)
  club_player_id INTEGER,                  -- 우리 원장(fut_club_players.id)과 맞으면
  source TEXT, notes TEXT
);
CREATE TABLE fut_gallery_snapshots(
  id            INTEGER PRIMARY KEY,
  game_version  TEXT NOT NULL,
  set_id        INTEGER NOT NULL,
  captured_at   TEXT NOT NULL,
  placed_n      INTEGER NOT NULL,
  base_score    INTEGER, bonus_score INTEGER, total_score INTEGER,
  grade         TEXT CHECK(grade IN ('D','C','B','A','S')),
  pending       INTEGER NOT NULL DEFAULT 0,  -- 1 = 화면 버튼이 「변경 사항 확인」(확정 전 구성)
  source TEXT, notes TEXT
);
CREATE TABLE fut_planned_squads(
  id           INTEGER PRIMARY KEY,
  account_id   INTEGER NOT NULL REFERENCES fut_accounts(id),
  key          TEXT NOT NULL UNIQUE,      -- 예: atm-second-2026-10-04
  title        TEXT NOT NULL,             -- 화면 칩 이름
  regime_id    INTEGER REFERENCES regimes(id),
  game_version TEXT NOT NULL,
  formation    TEXT NOT NULL,             -- fc_formations.name (예: '4-4-2 (2)')
  setup_kind   TEXT,                      -- team_tactic_setups.kind (같은 regime·season)
  created      TEXT NOT NULL,
  source TEXT, notes TEXT
);
CREATE TABLE fut_planned_squad_slots(
  squad_id       INTEGER NOT NULL REFERENCES fut_planned_squads(id),
  idx            INTEGER NOT NULL,        -- fc_formations.slots 순서(0=GK)
  pos            TEXT NOT NULL,           -- 그 슬롯 라벨(RS·LDM …)
  club_player_id INTEGER NOT NULL REFERENCES fut_club_players(id),
  role_id        TEXT, focus TEXT,        -- 감독 정본 역할(slot_canon_roles에서 옮긴 값)
  PRIMARY KEY(squad_id, idx)
);
CREATE TABLE fc_objective_groups(
  id             INTEGER PRIMARY KEY,
  game_version   TEXT NOT NULL,
  group_ea_id    INTEGER,
  group_slug     TEXT NOT NULL,            -- '<category>/<eaId-slug>' — fc_objective_tasks.group_slug와 같은 키
  group_name     TEXT,
  group_category TEXT,                     -- seasonal · foundations · milestones · campaigns · live-events · mastery · fc-pro
  description    TEXT,
  start_time     TEXT,                     -- UTC ISO (fut.gg startTime)
  end_time       TEXT,                     -- UTC ISO (fut.gg endTime) — NULL이면 상시
  tasks_count    INTEGER,
  group_sp       INTEGER,                  -- 그룹을 **전부** 끝냈을 때 받는 SP(과제별 SP와 별도)
  group_rewards  TEXT,                     -- 그룹 보상 이름 목록(JSON) — 팩·선수·코인 등 SP 외 보상
  source         TEXT,
  confidence     TEXT,
  pulled         TEXT NOT NULL,
  UNIQUE(game_version, group_slug, pulled)
);
CREATE TABLE game_role_groups(
  game_version  TEXT NOT NULL REFERENCES game_versions(code),
  position_type TEXT NOT NULL,             -- game_roles.position_type
  scene_attack_kr TEXT NOT NULL,           -- 이 군의 모든 역할에 같은 장면을 건다(비교 가능하게)
  scene_defend_kr TEXT NOT NULL,
  compare_kr    TEXT,                      -- 군 안 역할 비교 요약
  source TEXT, confidence TEXT,
  PRIMARY KEY(game_version, position_type)
);
CREATE TABLE game_role_evidence(
  id            INTEGER PRIMARY KEY,
  role_id       TEXT NOT NULL,            -- game_roles.role_id (FC26 카탈로그)
  focus         TEXT,                     -- NULL = 역할 전체에 대한 관찰
  claim_kr      TEXT NOT NULL,            -- 무엇을 관찰했다는가(한국어 요약)
  quote_orig    TEXT,                     -- 원문 인용(짧게 · 원어 그대로)
  quote_kr      TEXT,                     -- 한국어 번역
  lang          TEXT,                     -- en·ko·es·de·ja·it·fr·pt …
  source_name   TEXT,                     -- 'Reddit r/EASportsFC' 등
  source_url    TEXT NOT NULL,
  observed_gv   TEXT,                     -- FC25·FC26·FC27·unknown
  observed_date TEXT,
  grade         TEXT NOT NULL CHECK(grade IN ('C','D')),  -- C 통제 실측 · D 일화·의견·가이드
  snippet_only  INTEGER DEFAULT 0,        -- 1 = 검색 요약문만 봄(본문 미확인)
  contradicts_ea INTEGER DEFAULT 0,       -- 1 = EA 설명과 어긋나는 관찰
  notes         TEXT,
  collected     TEXT NOT NULL,
  source        TEXT,                     -- 수집 경로(조사 회차)
  UNIQUE(role_id, focus, source_url, quote_orig)
);
CREATE UNIQUE INDEX uq_squad_entries_regime_player_type
ON squad_entries(regime_id, player_id, slot_type);
CREATE INDEX ix_card_items_player ON player_card_items(player_id, game_version);
CREATE INDEX ix_match_videos_report ON match_videos(report_id);
CREATE INDEX ix_match_videos_team ON match_videos(team_code, published);
CREATE INDEX ix_vic_video ON video_impl_claims(video_id);
CREATE INDEX ix_vic_axis ON video_impl_claims(axis, verdict);
CREATE INDEX ix_vic_player ON video_impl_claims(player_id);
CREATE INDEX ix_player_evolutions_player ON player_evolutions(player_id, game_version);
CREATE INDEX ix_fc_evolutions_gv ON fc_evolutions(game_version, is_expired, end_time);
CREATE INDEX ix_fut_evolution_log_cp ON fut_evolution_log(club_player_id, applied_at);
CREATE INDEX ix_player_card_prices_item ON player_card_prices(game_version, ea_item_id, pulled);
CREATE INDEX ix_tactic_change_log_r ON tactic_change_log(regime_id, changed_at);
CREATE INDEX ix_match_events_m ON match_events(match_id, minute);
CREATE INDEX ix_match_shots_m ON match_shots(match_id, minute);
CREATE INDEX ix_fc_meta_snapshots ON fc_meta_snapshots(game_version, pulled, kind);
CREATE INDEX ix_futgg_chem_item ON futgg_chem_signals(ea_item_id, pulled);
CREATE INDEX ix_obj_task_name ON fc_objective_tasks(task_name);
CREATE INDEX ix_evo_elig_player ON fc_evolution_eligibility(player_id, pulled);
CREATE INDEX ix_fut_club_player_stats_pulled ON fut_club_player_stats(pulled);
CREATE INDEX ix_sbc_ch_set ON fc_sbc_challenges(set_ea_id, pulled);
CREATE INDEX ix_fc_rarity_assets_pulled ON fc_rarity_assets(pulled);
CREATE INDEX ix_fc_gallery_sets_pulled ON fc_gallery_sets(pulled);
CREATE INDEX ix_fc_gallery_tiers_pulled ON fc_gallery_tiers(pulled);
CREATE INDEX ix_gal_comp_set ON fut_gallery_completions(game_version, set_id, completed_at);
CREATE INDEX ix_sbc_storage_status ON fut_sbc_storage(account_id, game_version, status);
CREATE INDEX ix_gal_placed_set ON fut_gallery_placed(game_version, set_id, captured_at);
CREATE INDEX ix_player_evolutions_seen ON player_evolutions(game_version, base_ea_id, last_seen);
CREATE INDEX ix_futgg_chem_seen ON futgg_chem_signals(ea_item_id, style_name, last_seen);
CREATE VIEW v_player_profile AS
SELECT player_id,
       COUNT(*) AS n,
       ROUND(AVG(rating),2) AS avg_rating,
       SUM(minutes) AS minutes,
       ROUND(AVG(xg),3) AS xg_pg, COUNT(xg) AS xg_n,
       ROUND(AVG(xa),3) AS xa_pg, COUNT(xa) AS xa_n,
       ROUND(AVG(key_passes),2) AS kp_pg, COUNT(key_passes) AS kp_n,
       ROUND(AVG(duels_won),2) AS dw_pg, COUNT(duels_won) AS dw_n,
       ROUND(AVG(tackles),2) AS tk_pg, COUNT(tackles) AS tk_n,
       ROUND(AVG(interceptions),2) AS ic_pg, COUNT(interceptions) AS ic_n
FROM player_matches GROUP BY player_id;
CREATE VIEW v_player_season_stats AS
SELECT player_id, season,
       CASE competition
         WHEN 'PL' THEN 'Premier League'
         WHEN 'EL' THEN 'UEFA Europa League'
         WHEN 'CL' THEN 'UEFA Champions League'
         WHEN 'FIFA World Cup' THEN 'World Cup'
         WHEN '' THEN '미분류'
         ELSE COALESCE(competition, '미분류')
       END AS competition,
       COUNT(*)        AS n,
       SUM(started)    AS starts,
       SUM(minutes)    AS minutes,
       SUM(goals)      AS goals,
       SUM(assists)    AS assists,
       ROUND(AVG(rating),2) AS avg_rating,
       COUNT(rating)   AS rating_n
FROM player_matches
GROUP BY player_id, season,
       CASE competition
         WHEN 'PL' THEN 'Premier League'
         WHEN 'EL' THEN 'UEFA Europa League'
         WHEN 'CL' THEN 'UEFA Champions League'
         WHEN 'FIFA World Cup' THEN 'World Cup'
         WHEN '' THEN '미분류'
         ELSE COALESCE(competition, '미분류')
       END;
CREATE VIEW v_ingame_capture_norm AS
WITH c AS (
  SELECT id, tactic_code, player_id, game_version, ref_kind, cosine, note, cells,
         (note LIKE '%조작 오염%') AS controlled,
         -- 자기진영 = 25칸 중 16~25번째(행3·행4) 가중치 합 / 전체
         (SELECT SUM(CAST(value AS REAL)) FROM (
            SELECT value, row_number() OVER () rn FROM json_each('[' || cells || ']')) WHERE rn > 15)
         / (SELECT SUM(CAST(value AS REAL)) FROM json_each('[' || cells || ']')) * 100.0 AS own_pct
  FROM ingame_captures),
m AS (
  SELECT tactic_code, AVG(own_pct) AS team_mean_own, COUNT(*) AS n_players
  FROM c WHERE controlled = 0 AND ref_kind NOT LIKE 'kernel:gk_%' GROUP BY tactic_code)
SELECT c.id, c.tactic_code, c.player_id, c.game_version, c.ref_kind, c.cosine, c.controlled,
       ROUND(c.own_pct, 1) AS own_pct, ROUND(m.team_mean_own, 1) AS team_mean_own,
       ROUND(c.own_pct - m.team_mean_own, 1) AS own_delta, m.n_players
FROM c JOIN m ON m.tactic_code = c.tactic_code;
CREATE VIEW v_kernel_fidelity AS
SELECT game_version,
       substr(ref_kind, 8, instr(ref_kind, '/') - 8)                          AS role_id,
       substr(ref_kind, instr(ref_kind, '/') + 1,
              instr(ref_kind, '@') - instr(ref_kind, '/') - 1)                AS focus,
       COUNT(*) AS n, COUNT(DISTINCT tactic_code) AS n_matches, COUNT(DISTINCT player_id) AS n_players,
       ROUND(AVG(cosine), 2) AS cos_avg, ROUND(MIN(cosine), 2) AS cos_min, ROUND(MAX(cosine), 2) AS cos_max,
       CASE WHEN COUNT(*) >= 3 AND AVG(cosine) >= 0.6 THEN 'HIGH'
            WHEN COUNT(*) >= 3 AND AVG(cosine) >= 0.45 THEN 'MID'
            WHEN COUNT(*) >= 3 THEN 'LOW'
            ELSE 'n<3' END AS fidelity
FROM ingame_captures
WHERE ref_kind LIKE 'kernel:%' AND note NOT LIKE '%조작 오염%'
GROUP BY game_version, role_id, focus;
CREATE VIEW v_slot_candidates AS
SELECT
  r.id AS regime_id,
  r.team_code,
  sl.formation,
  sl.pos,
  sl.slot_type,
  se.player_id,
  COALESCE(NULLIF(TRIM(se.label), ''), p.name_kr, p.name) AS label,
  p.name AS name_en,
  COALESCE(p.name_kr, p.name) AS name_kr,
  'squad' AS source_kind,
  se.lh AS status,
  se.map25,
  se.rate_v AS rating,
  se.rate_basis,
  se.rate_note,
  se.fit_role,
  se.fit_focus,
  se.fit_sim,
  se.source,
  se.confidence,
  se.sort_order,
  se.grid_club,
  se.grid_caveat
FROM squad_entries se
JOIN regimes r ON r.id=se.regime_id
JOIN players p ON p.id=se.player_id
JOIN slots sl ON sl.regime_id=se.regime_id AND sl.slot_type=se.slot_type
-- pos_only: 좌우 쌍 슬롯(FB=LB/RB, CB=LCB/RCB, DM=LDM/RDM, WM=LM/RM)에서 한쪽만
-- 후보로 쓰고 싶을 때 그 pos를 적는다. NULL이면 종전대로 slot_type의 모든 pos에 노출된다.
WHERE (se.pos_only IS NULL OR se.pos_only = sl.pos)

UNION ALL

SELECT
  r.id AS regime_id,
  r.team_code,
  sl.formation,
  sl.pos,
  sl.slot_type,
  COALESCE(tt.player_id, tp.id) AS player_id,
  CASE WHEN tt.likelihood='CONFIRMED'
       THEN COALESCE(tt.short_label, tt.name_kr, tt.name)
       ELSE '영입·' || COALESCE(tt.short_label, tt.name_kr, tt.name) END AS label,
  tt.name AS name_en,
  COALESCE(tt.name_kr, tp.name_kr, tt.short_label, tt.name) AS name_kr,
  'transfer' AS source_kind,
  tt.likelihood AS status,
  tt.map25,
  tt.avg_rating AS rating,
  'transfer' AS rate_basis,
  '표본 ' || COALESCE(tt.sample_n, 0) || '경기 (' || COALESCE(tt.club, '') || ')' AS rate_note,
  tt.fit_role,
  tt.fit_focus,
  tt.fit_sim,
  tt.source,
  tt.confidence,
  10000 + tt.id AS sort_order,
  tt.club AS grid_club,
  CASE WHEN tt.map25 IS NOT NULL THEN '⚠️ 영입 전 현 소속팀 실측' END AS grid_caveat
FROM transfer_targets tt
JOIN regimes r ON r.team_code=tt.team_code AND r.end IS NULL
JOIN slots sl ON sl.regime_id=r.id AND sl.pos=(
  CASE tt.slot WHEN 'LW' THEN 'LM' WHEN 'RW' THEN 'RM' ELSE tt.slot END
)
LEFT JOIN players tp ON tp.id=tt.player_id OR (tt.player_id IS NULL AND tp.name=tt.name)
WHERE tt.map25 IS NOT NULL
  AND tt.likelihood!='OWNED'
  AND tt.likelihood NOT LIKE 'DEAD%'
  AND NOT EXISTS (
    SELECT 1
    FROM squad_entries se2
    WHERE se2.regime_id=r.id
      AND se2.player_id=COALESCE(tt.player_id, tp.id)
      AND se2.slot_type=sl.slot_type
  );
CREATE VIEW v_evo_log AS                       -- 유효 행(무효 제외) = logState ≠ 'void'
  SELECT * FROM fut_evolution_log WHERE COALESCE(is_void, 0) = 0;
CREATE TABLE fut_evo_ea_ack (
  id INTEGER PRIMARY KEY,
  club_player_id INTEGER NOT NULL REFERENCES fut_club_players(id),
  evo_id INTEGER,
  ea_evo_id INTEGER,
  reason TEXT NOT NULL,
  acked_at TEXT NOT NULL,
  source TEXT NOT NULL,
  CHECK ((evo_id IS NULL) <> (ea_evo_id IS NULL)),
  UNIQUE (club_player_id, evo_id, ea_evo_id)
);
CREATE TABLE match_phase_metrics (
  id INTEGER PRIMARY KEY,
  report_id INTEGER NOT NULL REFERENCES match_reports(id),
  side TEXT NOT NULL CHECK (side IN ('v','o')),
  metric TEXT NOT NULL,
  seg_from INTEGER NOT NULL,
  seg_to INTEGER,
  value REAL NOT NULL,
  n INTEGER,                            -- 표본(이벤트 수 등) — 작으면 화면이 흐리게 그린다
  note TEXT,
  source TEXT NOT NULL,
  confidence TEXT NOT NULL,
  UNIQUE (report_id, side, metric, seg_from)
);
CREATE TABLE card_position_changes (
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  ea_item_id INTEGER NOT NULL,
  positions_before TEXT,
  positions_after TEXT NOT NULL,
  observed TEXT NOT NULL,
  source TEXT NOT NULL,
  UNIQUE (game_version, ea_item_id, observed)
);
CREATE TABLE match_tactical_changes (
  id INTEGER PRIMARY KEY,
  report_id INTEGER NOT NULL REFERENCES match_reports(id),
  seq INTEGER NOT NULL,
  minute INTEGER NOT NULL,          -- 단계 시작 분
  minute_to INTEGER,                -- 끝 분(NULL = 다음 단계까지/종료)
  title TEXT NOT NULL,              -- 짧은 제목(「43′ 뉴캐슬 압박 전환」)
  detail TEXT,                      -- 한두 문장
  source TEXT NOT NULL,
  confidence TEXT NOT NULL,
  UNIQUE (report_id, seq)
);
CREATE TABLE claim_issues(
  id INTEGER PRIMARY KEY,
  team_code TEXT NOT NULL REFERENCES teams(code),
  title_kr TEXT NOT NULL,           -- 쟁점 이름 ≤40자(질문의 이름 — 결론이 아니다)
  question_kr TEXT NOT NULL,        -- 무엇을 판정하나
  measure_kr TEXT NOT NULL,         -- 판정에 쓸 실측(표·지표·기준값)
  trigger_kind TEXT NOT NULL CHECK(trigger_kind IN ('matches','player_starts','date')),
  trigger_n INTEGER,                -- matches·player_starts: 몇 경기
  trigger_comp TEXT CHECK(trigger_comp IS NULL OR trigger_comp IN ('league','official')),
  trigger_player_id INTEGER REFERENCES players(id),
  trigger_pos TEXT,                 -- player_starts: pos_class CSV(선택)
  trigger_date TEXT,                -- date: 이 날짜가 지나면
  since TEXT,                       -- matches·player_starts: 이 날짜 **이후** 경기부터 센다
  hold INTEGER NOT NULL DEFAULT 0,  -- 1 = 그 팀 수집 보류 중(CHE·LIV·ATM 2026-10-20~) — G39 기한 검사 제외
  status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','closed')),
  resolution TEXT CHECK(resolution IS NULL OR resolution IN ('APPLIED','HELD','REJECTED')),
  resolution_note TEXT,             -- 판정 근거(실측 수치) — 닫을 때 필수
  closed TEXT,
  source TEXT, confidence TEXT,
  created TEXT NOT NULL DEFAULT (date('now')), phase TEXT NOT NULL DEFAULT 'decide' CHECK(phase IN ('decide','watch')), armed TEXT,
  CHECK(trigger_kind <> 'date' OR trigger_date IS NOT NULL),
  CHECK(trigger_kind = 'date' OR (trigger_n IS NOT NULL AND since IS NOT NULL)),
  CHECK(trigger_kind <> 'player_starts' OR trigger_player_id IS NOT NULL),
  CHECK(status = 'open' OR (resolution IS NOT NULL AND resolution_note IS NOT NULL AND closed IS NOT NULL))
);
CREATE INDEX ix_vic_issue ON video_impl_claims(issue_id);
CREATE TABLE match_set_pieces(
  id INTEGER PRIMARY KEY,
  match_id INTEGER NOT NULL REFERENCES matches(id),
  report_id INTEGER REFERENCES match_reports(id),
  kind TEXT NOT NULL CHECK(kind IN ('corner','fk','pk')),
  minute INTEGER NOT NULL,
  side TEXT NOT NULL CHECK(side IN ('v','o')),
  taker_id INTEGER REFERENCES players(id),     -- NULL = 결손(미등록 선수·출처 없음)
  target_id INTEGER REFERENCES players(id),    -- 첫 수신자(코너·FK) · PK는 NULL
  flank TEXT CHECK(flank IS NULL OR flank IN ('L','R')),
  outcome TEXT,
  note TEXT,
  source TEXT NOT NULL,
  confidence TEXT
);
CREATE INDEX ix_match_set_pieces_m ON match_set_pieces(match_id, minute);
CREATE TABLE fc_playstyle_aliases (
  game_version TEXT NOT NULL,
  alias        TEXT NOT NULL,          -- 저장 행·외부 소스에서 보이는 이름
  canonical    TEXT,                   -- EA 공식 이름. NULL = 이 버전 목록에 없는 이름(FC24~25 잔존)
  source       TEXT NOT NULL,
  note         TEXT,
  added        TEXT NOT NULL,
  PRIMARY KEY (game_version, alias)
);
CREATE TABLE match_momentum(
  id INTEGER PRIMARY KEY,
  match_id INTEGER NOT NULL REFERENCES matches(id),
  minute REAL NOT NULL,
  value INTEGER NOT NULL,
  source TEXT NOT NULL,
  pulled TEXT NOT NULL,
  UNIQUE(match_id, minute, source)
);
CREATE INDEX ix_match_momentum_m ON match_momentum(match_id, minute);
CREATE TABLE fc_evolution_unlock_supplement (
  game_version TEXT NOT NULL,
  evo_id       INTEGER NOT NULL,
  unlock_text  TEXT NOT NULL,          -- fut.gg·EA와 같은 영문 문형(evorules.js가 그 문형으로 판정한다)
  source       TEXT NOT NULL,
  confidence   TEXT NOT NULL,
  is_void      INTEGER NOT NULL DEFAULT 0,
  added        TEXT NOT NULL,
  PRIMARY KEY (game_version, evo_id)
);
CREATE VIEW v_evo_log_active AS                -- 지금 카드에 걸린 진화 = 유효 행 중 제거되지 않은 것
  SELECT * FROM v_evo_log WHERE removed_at IS NULL;
CREATE VIEW v_evo_log_open AS                  -- 진행 중 = 걸려 있고 완료 전
  SELECT * FROM v_evo_log_active WHERE completed_at IS NULL;
CREATE TABLE fut_evo_reservations (
  account_id INTEGER NOT NULL REFERENCES fut_accounts(id),
  evo_id     INTEGER NOT NULL,              -- fc_evolutions.evo_id (fut.gg id)
  player_id  INTEGER NOT NULL REFERENCES players(id),
  noted      TEXT NOT NULL,                 -- 예약한 날
  note       TEXT, cancelled TEXT,
  PRIMARY KEY (account_id, evo_id, player_id)
);
CREATE TABLE fc_chem_style_effects(
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  style_id INTEGER NOT NULL,       -- fc_chemistry_styles.style_id(같은 game_version)
  summary_kr TEXT NOT NULL,        -- 한 줄 정의: 무엇이 나아지나
  basis_kr TEXT NOT NULL,          -- 오르는 속성 → 확인된 작용(등급·버전·gsc #)
  grade TEXT NOT NULL,
  source TEXT NOT NULL, recorded TEXT NOT NULL,
  UNIQUE(game_version, style_id)
);
CREATE TABLE fut_chem_reviews(
  id INTEGER PRIMARY KEY,
  club_player_id INTEGER NOT NULL REFERENCES fut_club_players(id),
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  role_id TEXT NOT NULL,            -- 검토 기준 역할(UT 전술 역할 · 벤치는 투입될 자리)
  style_id INTEGER NOT NULL,        -- 권장 스타일(fc_chemistry_styles.style_id)
  alt_style_id INTEGER,             -- 조건부 대안
  verdict TEXT NOT NULL CHECK(verdict IN ('applied','keep','change')),
  reason_kr TEXT NOT NULL,          -- 한 줄 이유
  report TEXT,                      -- 근거 리포트 경로
  reviewed TEXT NOT NULL
);
CREATE TABLE "fotmob_detail_stats"(
  id INTEGER PRIMARY KEY,
  player_id INTEGER NOT NULL REFERENCES players(id),
  pulled TEXT NOT NULL,
  season TEXT,                 -- '2025/2026'
  league TEXT,                 -- 'Premier League'
  metric_key TEXT NOT NULL,    -- Fotmob localizedTitleId (안정 키)
  metric TEXT,                 -- 영문 표시명 원문
  metric_kr TEXT,
  stat_value TEXT,             -- 합계 원값 (문자열 — %·분수 혼재)
  per90 REAL,
  percentile INTEGER,          -- 같은 리그 동포지션 대비 백분위(합계 기준)
  percentile_per90 INTEGER,    -- 90분당 기준 백분위
  source TEXT,
  UNIQUE(player_id, season, league, metric_key, pulled)
);
CREATE INDEX ix_fotmob_detail_player ON fotmob_detail_stats(player_id, season, league, pulled);
CREATE VIEW v_fotmob_detail_latest AS
SELECT f.* FROM fotmob_detail_stats f
 WHERE f.pulled = (SELECT MAX(g.pulled) FROM fotmob_detail_stats g
                    WHERE g.player_id=f.player_id AND g.season IS f.season AND g.league IS f.league
                      AND g.metric_key=f.metric_key);
CREATE TABLE "fotmob_season_stats"(
  id INTEGER PRIMARY KEY,
  player_id INTEGER NOT NULL REFERENCES players(id),
  pulled TEXT NOT NULL,
  league TEXT,                 -- 'Bundesliga 2025/2026'
  season TEXT,
  metric TEXT NOT NULL,        -- 라벨 원문 ('Goals','xG' 등)
  metric_kr TEXT,
  value TEXT,                  -- 원값 문자열 (%·소수 혼재)
  source TEXT,
  UNIQUE(player_id, league, season, metric, pulled)
);
CREATE TABLE "fotmob_traits"(
  id INTEGER PRIMARY KEY,
  player_id INTEGER NOT NULL REFERENCES players(id),
  pulled TEXT NOT NULL,        -- 수집일
  pos_group TEXT,              -- 비교 모집단 원문 (예: 'Stats compared to other midfielders')
  metric TEXT NOT NULL,        -- Fotmob key (chances_created 등)
  metric_kr TEXT,
  percentile INTEGER,          -- 0~100 (원값 0~1 × 100)
  source TEXT,
  UNIQUE(player_id, metric, pulled)
);
CREATE VIEW v_fotmob_season_latest AS
SELECT f.* FROM fotmob_season_stats f
 WHERE f.pulled = (SELECT MAX(g.pulled) FROM fotmob_season_stats g
                    WHERE g.player_id=f.player_id AND g.league IS f.league AND g.season IS f.season
                      AND g.metric=f.metric);
CREATE VIEW v_fotmob_traits_latest AS
SELECT t.* FROM fotmob_traits t
 WHERE t.pulled = (SELECT MAX(u.pulled) FROM fotmob_traits u
                    WHERE u.player_id=t.player_id AND u.metric=t.metric);
CREATE TABLE fut_club_activity(
  event_id TEXT PRIMARY KEY,
  account_id INTEGER NOT NULL REFERENCES fut_accounts(id),
  type TEXT NOT NULL,              -- evo.completed · signing.bought · signing.reward …
  occurred_at TEXT NOT NULL,       -- UTC ISO(fut.gg 원값)
  date_kind TEXT,                  -- sync = 싱크에서 발견한 시각(상한) · exact = 실제 시각
  payload TEXT NOT NULL,           -- fut.gg payload JSON 원문
  pulled TEXT NOT NULL,
  source TEXT NOT NULL,
  confidence TEXT NOT NULL
);
CREATE INDEX ix_fut_club_activity_type ON fut_club_activity(type, occurred_at);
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
CREATE TABLE fut_evo_verify_ack (
  id INTEGER PRIMARY KEY,
  club_player_id INTEGER NOT NULL REFERENCES fut_club_players(id),
  attrs TEXT NOT NULL,          -- JSON {한글 속성 라벨: 확인한 EA 값}
  reason TEXT NOT NULL,
  acked_at TEXT NOT NULL,
  source TEXT NOT NULL,
  UNIQUE (club_player_id, attrs)
);
CREATE TABLE match_media_ratings(
  id INTEGER PRIMARY KEY,
  match_id INTEGER NOT NULL REFERENCES matches(id),
  player_id INTEGER NOT NULL REFERENCES players(id),
  outlet TEXT NOT NULL,          -- 매체 키(소문자 · 같은 매체는 같은 키)
  outlet_name TEXT NOT NULL,     -- 표시명(필자)
  score REAL NOT NULL,
  scale REAL NOT NULL DEFAULT 10,
  published TEXT,
  url TEXT NOT NULL,
  note TEXT,                     -- 한 줄 평 원문 「…」(번역)
  source TEXT NOT NULL, confidence TEXT NOT NULL,
  UNIQUE(match_id, player_id, outlet)
);
CREATE INDEX ix_media_ratings_player ON match_media_ratings(player_id, match_id);
CREATE TABLE "match_hypotheses" (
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
CREATE TABLE "fut_hidden_items" (
  id INTEGER PRIMARY KEY,
  game_version TEXT NOT NULL REFERENCES game_versions(code),
  kind TEXT NOT NULL CHECK (kind IN ('evo', 'sbc_set')),
  item_id INTEGER NOT NULL,
  reason TEXT,
  hidden_at TEXT NOT NULL,
  source TEXT NOT NULL,
  UNIQUE (game_version, kind, item_id)
);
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
