#!/usr/bin/env python3
"""회귀 게이트 — v2의 정본성 보증. DB 쓰기 스크립트는 시작 시 이걸 통과해야 한다.

게이트 (docs/20 게이트 표의 v2 이관):
  G1. 커널 정합 — 역할 37 / 조합 85 / 변형 217 (Kernel 로드 시 assert)
  G2. 인코딩 회귀 — player_matches 전 그리드 cells→map25 재인코딩 대조
  G3. 커널 앵커 — 저장 그리드로 기준 적합값 재현:
        캐시 measured:season RM(x=85, WM)  .835 wm_widemid/Support   (독립 앵커)
        Jackson ST(x=50, ST, 28경기)       .724 st_false9/Attack
        만잠비 CAM(x=50, CAM)              .861 cam_halfwinger/Balanced
        가르나초 LM(x=14, WM)              .771 wm_winger/Attack
        알리송 RM(x=85, WM)                .833 wm_widemid/Build-Up
        하지무사 RM(x=85, WM)              .821 wm_winger/Attack — 그리드 상수
          (DB에서 삭제된 행 — docs/20에 박힌 사본이 유일본, 커널 자체의 앵커)
  G4. 집계 공식 — 만잠비 대표팀 12경기 재집계가 저장 map25와 일치
  G5. JS 커널 동치 — 브라우저용 커널이 파이썬 앵커와 같은 값
  G6. DB 참조 정합 — PRAGMA foreign_key_check 결과 0건
  G8. 공통 후보 풀 — 슬롯 내 선수 중복 0, 도달 불가 squad 행 0, 활성 이적 실측 누락 0
  G9. 프리뷰 최신성 — 로컬 서버 no-store + JSON 요청 캐시 우회가 유지되는지 검사
  G10. 영상 레퍼런스 — duties 출처 결손 0 + 선수 화면의 기본 닫힘 details 유지
  G11. 현재 스쿼드 표시 — 확정 이탈·이적 후보·DEAD가 현재 선수 화면에 재노출되지 않음
  G12. 경기 리포트 — 완료본 필수 섹션·선수 전원·원문 파일·히트맵 메뉴가 모두 연결됨
       + draft 포함 모든 리포트가 선수 행을 최소 1개 갖는다(빈 피치 회귀 방지)
       + 경기 전용 FC 팀 설정·선발 11명 역할/포커스가 시즌 정본과 분리돼 있음
  G13. 조용한 이중화 — 동일인 2-id / 이중 기록 / match 링크 결손 / team_code↔대회 성격 불일치
       (2026-09-01 신설. **FK가 성립해서 G6가 원리적으로 못 잡는 부류**만 모았다 — obs#374.
        검사식 정본은 g13_checks()이고, 회귀 테스트 scripts/test_g13_regression.py가 이를 공유한다.)
  G14. 원장 정정 규약 — 불변규칙 2(추가만·재작성 금지)를 **행 단위로 강제**한다. 3항:
       ⑴ 원장재작성   보호 테이블의 기존 텍스트 필드가 **prefix를 보존하지 않고** 바뀌었다(또는 행 삭제).
       ⑵ 구중복       한 필드 안에서 한글 명사구가 인접 반복됐다(편집 사고의 지문).
       ⑶ claim↔evidence모순  같은 obs 행의 claim/evidence가 공유 명사구 뒤에서 극성이 반대다.
       (2026-09-08 신설. **G1~G13 전항 통과 상태에서 obs#503이 제자리 덮어써진 사고**가 계기다 — obs#517.
        기존 게이트는 전부 구조·수치 층이고 「행 내부 자연어」·「행의 편집 이력」은 사각지대였다.
        ⭐ 불변식은 「변경 금지」가 아니라 **「prefix 보존(덧붙임만)」**이다 — 정당한 덧붙임을 오탐하지 않는다.
        ⑵⑶은 **델타 검사**다: HEAD 이후 새로 생기거나 바뀐 obs 행만 본다. 보존해야 하는 과거 결함
        (obs#503)이 영구 실패를 만들지 않게 한다. 검사식 정본은 g14_checks(),
        회귀 테스트 scripts/test_g14_regression.py가 공유한다.
        ⚠️ 정당한 재작성이 필요하면 `G14_ALLOW_REWRITE=observations:503,...`로 행을 지정해 통과시킨다.)

  G20. event_id 공간 정합 — 양수 event_id는 SofaScore 전용(FotMob은 −matchId). 2항: 정본불일치 / FotMob침범.
       (2026-09-18 신설. ATM 08-19 말라가전이 두 event_id로 쪼개진 것을 주간 회차가 발견했다 — G13 사각지대.
        검사식·baseline·근거는 G20_BASELINE_* 상수 주석이 정본. 재발 방지의 본체는 match-watch §1 스킵 판정이다.)

사용: python3 scripts/gates.py                      (전체)
      python3 scripts/test_g13_regression.py        (G13 회귀 — 결함 합성 주입)
      python3 scripts/test_g14_regression.py        (G14 회귀 — 결함 합성 주입)
      python3 scripts/gates.py --g14-backtest 30    (G14 ⑴ 역검증: 최근 N커밋)
      from scripts.gates import run                 (프로그램 내 호출)
"""
import difflib
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import DB, ROOT
from core.aggregate import player_aggregate
from core.encode import regression_check
from core.kernel import Kernel
from core.db import connect as connect_db  # noqa: E402  ⭐ DB 연결 정본(대기·작성 중 표시)

HADJ_MOUSSA = "312691114X000140002400001"   # docs/20 게이트 표의 사본 (DB에 원본 없음)

ANCHORS = [
    # (라벨, 그리드 조회 SQL, params, x, slot_type, 기대 role, focus, sim)
    ("캐시 RM(measured:season)",
     "SELECT map25 FROM prescriptions p JOIN players pl ON pl.id=p.player_id "
     "WHERE pl.name='Matty Cash' AND p.kind='measured:season'", (), 85, "WM",
     "wm_widemid", "Support", 0.835),
    ("Jackson ST",
     "SELECT map25 FROM transfer_targets WHERE name='Nicolas Jackson' AND slot='ST'", (),
     50, "ST", "st_false9", "Attack", 0.724),
    ("만잠비 CAM",
     "SELECT map25 FROM transfer_targets WHERE name='Johan Manzambi' AND slot='CAM'", (),
     50, "CAM", "cam_halfwinger", "Balanced", 0.861),
    ("가르나초 LM",
     "SELECT map25 FROM transfer_targets WHERE name='Alejandro Garnacho' AND slot='LM'", (),
     14, "WM", "wm_winger", "Attack", 0.771),
    ("알리송 RM",
     "SELECT map25 FROM transfer_targets WHERE name='Alysson' AND slot='RM'", (),
     85, "WM", "wm_widemid", "Build-Up", 0.833),
    ("하지무사 RM(상수)", None, HADJ_MOUSSA, 85, "WM", "wm_winger", "Attack", 0.821),
]


G14_ROOT = Path(__file__).resolve().parent.parent

# 테이블 → prefix 보존을 요구하는 텍스트 필드.
#
# ⛔ 대상을 좁힌 근거(git 히스토리 실측, 2026-09-08) — 넓히면 정상 작업이 막힌다:
#   observations      재작성 8 / 커밋 160        → **강한 규약. 대상.**
#   player_duties     덧붙임 375 · 재작성 207(대부분 v1 i18n·스키마 이관) → **대상(전방 검사만).**
#   transfer_targets  69커밋 중 66이 편집(등급 갱신이 정상 작업)         → 대상 아님.
#   prescriptions / match_reports  fit 재산출·draft→complete가 정상       → 대상 아님.
G14_PROTECTED = {
    "observations": ["claim", "evidence", "source", "confidence"],
    "player_duties": ["duties", "execution", "adherence", "game_role_implication",
                      "source", "confidence", "sample_note"],
}

# ⑵⑶ 자연어 검사는 observations에만 적용한다(claim/evidence 쌍 구조가 있는 유일한 테이블).
G14_NEG = re.compile(r"(없다|없었다|없음|아니다|불가|0건|0장|0회|부재)")
G14_POS = re.compile(r"(있다|있었다|가용|가능|1장|1건|뿐이다|존재한다)")
G14_HAN = re.compile(r"[가-힣]")


# G20 — 양수 event_id 공간은 SofaScore 전용이다. 2026-09-18 신설(주간 회차에서 발견).
#
# 규약: SofaScore 수집은 `event_id = event id`(양수), FotMob 수집은 **`event_id = −matchId`**(음수).
# 음수 규약이 있는 이유가 바로 이것이다 — 두 제공사의 id가 같은 컬럼에서 섞이면 경기 동일성이 깨진다.
# ⭐ 실증(2026-09-18): 정규전 6경기가 **FotMob matchId를 양수 그대로** 넣어 SofaScore 공간을 침범했고,
#    ATM 08-19 말라가전이 실제로 **5868012(16명) / 16421055(3명)** 두 event로 쪼개졌다.
#    G13은 `(player_id, match_id)`로 검사하는데 두 쪽의 선수가 겹치지 않아 통과했다(G13 사각지대).
# ⚠️ 재발을 막는 본체는 게이트가 아니라 **수집 스킵 판정**이다(match-watch §1 — `matches` 기준 대조).
#    이 게이트는 그 판정이 뚫렸을 때 커밋 전에 잡는 안전망이다.
#
# 검사 2항 — 두 항이 잡는 대상이 다르다(둘 다 필요하다):
#   ⑴ 정본불일치  pm.event_id > 0 인데 자기 match_id가 가리키는 matches.event_id와 다르다.
#                 → 경기 정본 id를 matches가 이미 들고 있는데 선수 행만 낡은 id에 머문 부류(ATM 말라가형).
#   ⑵ FotMob침범  source가 「FotMob … matchId=N」을 적시하는데 event_id == N 이다(−N이어야 한다).
#                 → matches까지 같은 잘못된 id로 적재돼 ⑴이 못 보는 부류(AVL/CHE/LIV 정규전 5경기).
#
# ⛔ 아래 baseline은 **닫힌 과거 목록**이다 — 게이트 신설 시점에 이미 존재하던 9경기 중 남은 8경기.
#    불변규칙 2에 따라 되돌려 덮어쓰지 않고 예외로 명시한다(정정 경위는 obs 참조).
#    ⭐ 새 위반은 baseline에 추가하지 말고 **수집을 고쳐라** — 여기에 줄이 늘면 규약이 죽는다.
#    ✅ 2026-09-18 해소: ATM 08-19 말라가전 `(5868012, 85)` 제거 — 사용자 지시로 event를
#       16421055(= matches.event_id 정본)로 **병합**했다(player_matches 16 + team_match_stats 1
#       + match_reports 1 = 18행, 3테이블 동시). 맞지 않는 예외를 남기면 baseline이 썩는다(obs#832).
G20_BASELINE_STALE = {(16284994, 82), (16311585, 70), (16489297, 72)}
#    ✅ 2026-12-09 해소: AVL 브라이턴·아스널·헐 3경기 `5795369·5795426·5795440` 제거 — 사용자 지시로 SofaScore id
#       16363236·16363245·16363262로 교체(matches 3 + player_matches 47 + team_match_stats 3 + match_reports 3 · obs#1220).
G20_BASELINE_FOTMOB = {5795371, 5795372}
G20_FOTMOB_RE = re.compile(r"FotMob[^/]*?matchId=(\d+)")


def _g14_sh(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=G14_ROOT)
    return r.stdout


def g14_baseline(commit="HEAD"):
    """`commit` 시점 dump를 메모리 DB로 적재한다 — 이것이 「직전 정본」이다.

    ⭐ dump 텍스트를 직접 비교하지 않고 sqlite에 태워 필드로 비교한다.
       .dump가 특수문자 행을 unistr(...)로 직렬화하므로 텍스트 대조는 형식 차이로 오탐이 난다.
    """
    schema = _g14_sh(f"git show {commit}:db/dump/schema.sql")
    if not schema.strip():
        return None
    con = sqlite3.connect(":memory:")
    con.executescript(schema)
    for table in G14_PROTECTED:
        data = _g14_sh(f"git show {commit}:db/dump/{table}.sql")
        if data.strip():
            con.executescript(data)
    return con


def g14_strip_noise(t):
    """수사적 반복이 정당한 구역을 제거한다 — 이 필터가 ⑵의 오탐 0을 만든다.

    「」 안은 verbatim 인용이라 「Duro, duro, duro」·「혹독하고 혹독하고」 같은 반복이 정상이다.
    코드·URL·마크다운 표 문법도 반복 패턴을 정상적으로 갖는다.
    """
    t = re.sub(r"「[^」]*」", " ", t)
    t = re.sub(r"`[^`]*`", " ", t)
    t = re.sub(r"https?://\S+|\S+\.(?:com|eus|es|ng|io|md|uk)\S*", " ", t)
    t = re.sub(r"[|\-]{3,}", " ", t)
    return t


def g14_dup_phrase(text):
    """한글 명사구 인접 반복(X + 짧은 연결 + X)."""
    out = []
    for m in re.finditer(r"([가-힣][가-힣 ]{5,25}?)([가-힣]{0,2} ?)\1", g14_strip_noise(text)):
        unit = m.group(1)
        if len(unit.strip()) >= 6:
            out.append(unit.strip())
    return out


def g14_clash(claim, evid, minblk=8, win=14):
    """claim·evidence의 공유 명사구 뒤 극성이 반대인 지점."""
    out = []
    sm = difflib.SequenceMatcher(None, claim, evid, autojunk=False)
    for i, j, n in sm.get_matching_blocks():
        if n < minblk:
            continue
        blk = claim[i:i + n]
        if len(G14_HAN.findall(blk)) < 4:
            continue
        ta, tb = claim[i + n:i + n + win], evid[j + n:j + n + win]
        if (G14_NEG.search(ta) and G14_POS.search(tb)) or (G14_POS.search(ta) and G14_NEG.search(tb)):
            out.append((blk.strip()[-24:], ta.strip(), tb.strip()))
    return out


from core.quote_ko import only_translation_inserts  # noqa: E402  G14 ⑴ 번역 삽입 허용 · G42


def g14_checks(con, base):
    """{키: 위반 리스트} — **읽기 전용**. base가 None이면 ⑴을 건너뛴다(첫 커밋 등)."""
    out = {"append_rewrite": [], "dup_phrase": [], "claim_evid_clash": []}

    # ⑴ prefix 비보존 재작성 + 행 삭제
    allow = {s.strip() for s in os.environ.get("G14_ALLOW_REWRITE", "").split(",") if s.strip()}
    if base is not None:
        for table, fields in G14_PROTECTED.items():
            cols = ", ".join(["id"] + fields)
            try:
                old = {r[0]: r[1:] for r in base.execute(f"SELECT {cols} FROM {table}")}
                new = {r[0]: r[1:] for r in con.execute(f"SELECT {cols} FROM {table}")}
            except sqlite3.Error:
                continue
            # ⚠️ 빈 baseline 가드 — 2026-09-08에 실제로 물린 함정이다.
            #    구 커밋은 dump가 data/dump/에 있어 `git show HEAD:db/dump/...`가 빈 문자열을
            #    돌려주고, 그러면 old={}가 되어 **모든 재작성이 조용히 통과**한다(거짓 ✅).
            #    baseline이 비었는데 현재는 행이 있으면 「검사 불가」를 위반으로 올린다.
            if not old and new:
                out["append_rewrite"].append(
                    (table, 0, "(baseline 적재 실패 — 검사 불가)", "", ""))
                continue
            for rid, ovals in old.items():
                key = f"{table}:{rid}"
                if key in allow:
                    continue
                if rid not in new:
                    out["append_rewrite"].append((table, rid, "(행 삭제)", "", ""))
                    continue
                for fld, o, n in zip(fields, ovals, new[rid]):
                    if o == n:
                        continue
                    if o is None:                     # NULL → 값: 결손 채움이므로 허용
                        continue
                    if n is not None and n.startswith(o):
                        continue                      # 덧붙임(prefix 보존) → 정상
                    if only_translation_inserts(o, n):
                        continue                      # 「」 바로 뒤 한글 번역 괄호 삽입만(불변규칙 11 · core.quote_ko) → 정상
                    out["append_rewrite"].append(
                        (table, rid, fld, (o or "")[:60], (n or "")[:60]))

    # ⑵⑶ observations 자연어 층 — ⭐ **델타 검사다**(전수 아님).
    #    전수로 두면 obs#503처럼 「불변규칙 2 때문에 일부러 고치지 않기로 한 행」이 영구 실패를 만든다.
    #    (obs#503의 중복·모순은 obs#517이 정정 기록으로 닫았고, 행 자체는 보존한다 — 재작성 금지.)
    #    ⇒ **HEAD 이후 새로 생기거나 텍스트가 바뀐 행만** 본다. 결함을 「도입 시점」에 잡는 것이 목적이다.
    try:
        rows = con.execute("SELECT id, claim, evidence, source, confidence "
                           "FROM observations").fetchall()
    except sqlite3.Error:
        rows = []
    if base is not None:
        try:
            prev = {r[0]: r[1:] for r in base.execute(
                "SELECT id, claim, evidence, source, confidence FROM observations")}
        except sqlite3.Error:
            prev = {}
        # 「」 뒤 번역 괄호 삽입만 바뀐 행은 델타에서 뺀다 — 보존 중인 과거 결함(obs#503 등)이 번역 일괄 삽입으로 재적발되지 않게
        rows = [r for r in rows if prev.get(r[0]) != tuple(r[1:])
                and not (r[0] in prev and all(only_translation_inserts(o, n) for o, n in zip(prev[r[0]], r[1:])))]
    for rid, c, e, s, cf in rows:
        for fld, txt in (("claim", c), ("evidence", e), ("source", s), ("confidence", cf)):
            if not txt:
                continue
            for unit in g14_dup_phrase(txt):
                out["dup_phrase"].append((rid, fld, unit))
        if c and e:
            for blk, ta, tb in g14_clash(c, e):
                out["claim_evid_clash"].append((rid, blk, ta, tb))
    return out


G14_LABELS = {
    "append_rewrite": "원장재작성",
    "dup_phrase": "구중복",
    "claim_evid_clash": "claim↔evidence모순",
}


def g13_checks(con):
    """G13 「조용한 이중화」 4항을 실행해 {키: 위반행 리스트}를 돌려준다 — **읽기 전용**.

    run()과 scripts/test_g13_regression.py가 **같은 SQL을 공유**하도록 분리했다.
    회귀 테스트가 SQL을 복사해 가면 게이트를 고쳤을 때 테스트가 낡은 식을 검사하게 된다.

    넷 다 FK가 성립해서 G6(foreign_key_check)가 원리적으로 못 잡는 부류다.
    2026-09-01에 손으로 세다 각각 실물 결함을 발견해 게이트화했다(obs#368·#370·#372·#373·#374).
    """
    out = {}

    # ⑴ 동일인 2-id — 같은 선수가 players에 두 행으로 존재하는 것.
    #    실증: 에수구가 103/140 두 id로 있었고 **참조가 갈려** CHE 유출 행(140)이 실측 출전(103)과
    #    이어지지 않았다. 두 id가 모두 존재하므로 foreign_key_check는 통과한다(G6 사각지대).
    #    외부 소스 id가 겹치면 동일인이다 — fotmob_id/sofascore_id를 열쇠로 쓴다.
    out["dup_person"] = con.execute("""
        SELECT 'fotmob_id', fotmob_id, GROUP_CONCAT(id) FROM players
         WHERE fotmob_id IS NOT NULL GROUP BY fotmob_id HAVING COUNT(*) > 1
        UNION ALL
        SELECT 'sofascore_id', sofascore_id, GROUP_CONCAT(id) FROM players
         WHERE sofascore_id IS NOT NULL GROUP BY sofascore_id HAVING COUNT(*) > 1""").fetchall()

    # ⑵ 이중 기록 — 같은 출전이 SofaScore·FotMob 두 소스로 각각 적재된 것.
    #    UNIQUE(player_id, event_id)는 event_id가 다르므로 막지 못한다(FotMob은 −matchId 규약).
    #    실증: 2026-09-01에 전수를 세니 런북이 적어 온 「21쌍」이 아니라 **77쌍**이었고,
    #    행 수 기반 질의가 프리시즌 6경기에서 이중 계상되고 있었다.
    out["dup_appearance"] = con.execute("""
        SELECT player_id, match_id FROM player_matches
         WHERE match_id IS NOT NULL GROUP BY player_id, match_id HAVING COUNT(*) > 1""").fetchall()

    # ⑶ match 링크 결손 — ⑵의 사각지대를 메우는 짝이다.
    #    match_id가 한쪽만 NULL이면 ⑵의 (player_id, match_id) 키로 짝이 잡히지 않는다.
    #    실제로 잭슨 08-05 1쌍이 그렇게 숨어 있었고, 링크를 봉합하고 나서야 드러났다.
    #    ⚠️ 2026-09-12: matches는 「우리 팀 한쪽」 행이므로 team_code까지 맞춰 조인한다 — 상대편 선수의 같은 event 행
    #    (예: 조나단 데이비드 JUV, 첼시-유벤투스 친선 16284982)은 링크 대상이 아니다(obs#618 team_code 규약).
    out["orphan_match_link"] = con.execute("""
        SELECT pm.id FROM player_matches pm JOIN matches m ON m.event_id = pm.event_id AND m.team_code = pm.team_code
         WHERE pm.match_id IS NULL""").fetchall()

    # ⑷ team_code ↔ 대회 성격 정합 — team_code는 스키마상 「그 경기에서 소속」이다.
    #    실증: 수집기가 「수집 시점 현 소속」을 찍어 바르콜라의 Ligue 1 경기가 LIV,
    #    완비사카의 DR콩고 WC예선이 AVL이었다(클럽 333행 + 대표팀 406행).
    #    ⭐ 코드 목록을 하드코딩하지 않는다 — **한 코드가 클럽 대회와 대표팀 대회에 동시에
    #    쓰이면 위반**이라는 불변식으로 잡는다(클럽은 WC예선을 뛰지 않고 대표팀은 리그를 뛰지 않는다).
    #    새 코드가 늘어도 자기유지되고, 정리 전 DB에서 AVL·CHE·LIV 3건을 실제로 잡는다.
    #    ⚠️ 한계: 어떤 코드가 **오직 잘못된 쪽에만** 쓰이면 섞이지 않아 통과한다.
    #    ⚠️ 「FIFA Club World Cup」은 클럽 대회인데 '%World Cup%'에 걸리므로 반드시 제외한다.
    out["mixed_team_code"] = con.execute("""
        WITH cls AS (
          SELECT team_code,
                 CASE WHEN competition NOT LIKE '%Club World Cup%'
                       -- 2026-09-20 확장: 클럽 유스팀이 뛰는 **클럽 대회**가 '%U21%'에 걸려 NT로 오분류됐다
                       -- (AVL U21의 EFL Trophy·U21 Premier League 2). 연령별 '대표팀' 대회만 NT여야 한다.
                       AND competition NOT LIKE '%EFL Trophy%'
                       AND competition NOT LIKE '%Premier League 2%'
                       AND competition NOT LIKE '%Premier League International Cup%' AND (
                        competition LIKE '%World Cup Qual%'  OR competition LIKE '%FIFA World Cup%'
                     OR competition LIKE '%Africa Cup%'      OR competition LIKE '%Nations League%'
                     OR competition LIKE '%International Friendly%'
                     -- 2026-09-12 확장(obs#618): 본선·연령별 대표팀 대회가 CLUB으로 분류돼 CZE·FRA·NED가 거짓 혼입으로 잡혔다.
                     OR competition = 'EURO'                 OR competition LIKE '%U21%'
                     OR competition LIKE '%U19%'             OR competition LIKE '%European Championship%'
                     OR competition LIKE '%U-20%'            OR competition LIKE '%U18%'
                     OR competition LIKE '%U17%'             OR competition LIKE '%U-17%'
                     OR competition LIKE '%Euro%Qual%'       OR competition LIKE '%Copa America%'
                     OR competition LIKE '%Championship Qual%'
                     OR competition LIKE '%Asian Cup%'       OR competition LIKE '%Gold Cup%')
                      THEN 'NT' ELSE 'CLUB' END AS kind
            FROM player_matches
           WHERE team_code IS NOT NULL AND competition IS NOT NULL)
        SELECT team_code, GROUP_CONCAT(DISTINCT kind) FROM cls
         GROUP BY team_code HAVING COUNT(DISTINCT kind) > 1""").fetchall()

    # ⑸ 클럽 코드 ↔ 리그 정합 — ⑷보다 강하다. ⑷는 「한 코드가 CLUB·NT 양쪽에 쓰이면」만 잡는데,
    #    ⭐ 2026-09-01에 **AVL이 분데스리가·리그1·세리에A·챔피언십에 동시 출현**하는 107행이 발견됐다.
    #    ⑷는 이걸 못 잡는다(AVL이 클럽 대회에만 쓰여 CLUB/NT가 섞이지 않는다) — 명시했던 한계가 실제로 발현했다.
    #    원인: 09-01 1차 정리가 `transfer_targets` **CONFIRMED만** 스캔해서
    #    ⓐ유출 선수(로저스) ⓑ임대 나간 선수(네델코비치·일링-주니어) ⓒ아직 HIGH인 영입 후보(하우드-벨리스)
    #    ⓓ유스·이전 클럽(마조)을 통째로 놓쳤다.
    #    불변식: **한 클럽 코드는 서로 다른 나라의 1부 리그에 동시에 나올 수 없다.**
    #    코드 목록도 리그 소속도 하드코딩하지 않는다 — 리그 이름 집합만 쓰고 「2개 이상」을 위반으로 본다.
    out["club_league_conflict"] = con.execute("""
        SELECT team_code, GROUP_CONCAT(DISTINCT competition) FROM player_matches
         WHERE team_code IS NOT NULL
           AND competition IN ('Premier League','LaLiga','Bundesliga','Serie A','Ligue 1',
                               'Championship','Eredivisie','Primeira Liga','Süper Lig')
         GROUP BY team_code HAVING COUNT(DISTINCT competition) > 1""").fetchall()

    return out


G13_LABELS = {
    "dup_person": "동일인2id",
    "dup_appearance": "이중기록",
    "orphan_match_link": "match링크결손",
    "mixed_team_code": "team_code대회불일치",
    "club_league_conflict": "클럽코드리그충돌",
}



# ── G8 확장 · G15 — 2026-09-08 점검 후속(사용자 지시 5·2번). 검사식은 여기가 정본이다. ──
import re as _re
# prescriptions.kind 허용 어휘. pos_class(obs#527)와 같은 병(자유 어휘 60종)을 구조로 고정한다 —
# 기존 값을 바꾸지 않고 **형태**만 묶는다. 새 접두를 만들려면 여기와 docs/00을 함께 고친다.
KIND_RE = _re.compile(
    r"^((fc26:)?opt:[A-Z]{2,3}(-deprecated)?"
    r"|measured(:[A-Za-z0-9/_-]+)*(@(dom|tight))?"
    r"|optimal(:[A-Za-z0-9/_-]+)?(-deprecated)?"
    r"|role(:[A-Za-z0-9/_-]+)?"
    r"|projected(:[A-Za-z0-9/_-]+)?(-deprecated)?"
    r"|match:[A-Z]{3}-[0-9]+-[0-9]+)$")
G8X_LABELS = {"kind_vocab": "kind어휘이탈", "opt_pos_orphan": "opt슬롯없음",
              "opt_role_group": "opt역할군불일치", "opt_xi": "opt선발≠11/단일포메이션",
              "opt_canon_mismatch": "opt선발≠슬롯정본", "opt_injured_starter": "opt선발장기부상"}


def g8_prescription_checks(con):
    """게임 처방(prescriptions)이 그 체제의 slots 정본에 **입력 가능한 값**인지.
    docs/00 「slot_type과 fit_role의 역할군은 반드시 일치해야 한다 (게이트 미보유)」를 게이트화했다.
    2026-09-08 실물: CHE 선발 12명(3-4-2-1 + 5-4-1 RB) · CHE LDM/RDM 4행(슬롯 없음) · kind 60종."""
    out = {k: [] for k in G8X_LABELS}
    out["kind_vocab"] = [k for (k,) in con.execute("SELECT DISTINCT kind FROM prescriptions")
                         if not KIND_RE.match(k)]
    out["opt_pos_orphan"] = con.execute("""
        SELECT p.id, p.regime_id, p.pos_label FROM prescriptions p
        WHERE (p.kind LIKE 'opt:%' OR p.kind LIKE 'fc26:opt:%') AND p.kind NOT LIKE '%-deprecated'
          AND NOT EXISTS (SELECT 1 FROM slots s WHERE s.regime_id=p.regime_id AND s.pos=p.pos_label)
        """).fetchall()
    out["opt_role_group"] = con.execute("""
        SELECT p.id, p.regime_id, p.pos_label, p.role_id FROM prescriptions p
        JOIN game_roles gr ON gr.role_id=p.role_id AND gr.game_version=COALESCE(p.game_version,'FC26')
        WHERE (p.kind LIKE 'opt:%' OR p.kind LIKE 'fc26:opt:%') AND p.kind NOT LIKE '%-deprecated'
          AND NOT EXISTS (SELECT 1 FROM slots s WHERE s.regime_id=p.regime_id AND s.pos=p.pos_label
                            AND s.slot_type=gr.position_type)""").fetchall()
    # 선발은 체제·버전당 정확히 11명이고, 11명의 pos가 **한 포메이션**의 슬롯에 전부 들어가야 한다.
    for rid, gv in con.execute("""SELECT DISTINCT regime_id, COALESCE(game_version,'FC26')
                                  FROM prescriptions WHERE (kind LIKE 'opt:%' OR kind LIKE 'fc26:opt:%') AND starter=1"""):
        poss = [r[0] for r in con.execute("""SELECT pos_label FROM prescriptions
            WHERE regime_id=? AND COALESCE(game_version,'FC26')=? AND (kind LIKE 'opt:%' OR kind LIKE 'fc26:opt:%')
              AND kind NOT LIKE '%-deprecated' AND starter=1""", (rid, gv))]
        fits = [f for (f,) in con.execute("SELECT DISTINCT formation FROM slots WHERE regime_id=?", (rid,))
                if set(poss) <= {p for (p,) in con.execute(
                    "SELECT pos FROM slots WHERE regime_id=? AND formation=?", (rid, f))}]
        if len(poss) != 11 or len(set(poss)) != 11 or not fits:
            out["opt_xi"].append((rid, gv, len(poss), fits))
    # ⭐ 2026-10-22 확장(obs#1120) — 선발 처방 층이 **낡은 채로** 통과했다: FC26→FC27 승계가 7~9월 선발을 그대로 옮겨
    #   11칸 중 7칸이 slot_canon_roles와 역할/포커스가 달랐고(GK·LCB·RB·LM·CAM·RM·ST) 4칸은 장기 부상자·이적 후보였다.
    #   역할군만 보던 검사로는 못 잡는다 ⇒ ⑴ 현행 버전 opt 선발은 그 칸의 slot_canon_roles(같은 버전·체제)와 역할/포커스가
    #   같아야 한다(정본 행이 없는 칸은 건너뜀) ⑵ 선발은 player_status 최신 스냅샷이 장기 부상이면 안 된다.
    #   「장기」는 데이터에 명시 필드가 없어 보수적으로 둔다 — 복귀 예상(detail 「Month YYYY」)이 이번 달 뒤이거나,
    #   부상일(as_of) 21일 경과 뒤 최신 스냅샷(7일 내)이 여전히 injury.
    #   ⚠️ 범위는 G37과 같이 **AVL만**(2026-10-20 사용자 결정 — CHE·LIV·ATM 수집 잠정 보류 · 그 팀들의 선발층은 보류 해제 때 손본다).
    #   ⭐ 2026-11-04 CHE 편입(사용자 「정본 후보는 반영」) — 범위 정본은 core.opt_starters.TEAMS 하나다(선발 산출과 같은 범위).
    #      정본 대조는 시즌 정본 포메이션(core.opt_starters.canon_formation) 칸만 — 포메이션이 둘인 체제에서 칸 이름이 겹친다.
    from core.game_version import current as _cur, opt_sql as _opt
    gv_now = _cur(con)
    from core.opt_starters import TEAMS as G8X_TEAMS, canon_formation as _cform
    _rids = [r for (r,) in con.execute(f"SELECT id FROM regimes WHERE team_code IN ({','.join('?'*len(G8X_TEAMS))})", G8X_TEAMS)]
    if gv_now and _rids:
        _in = ",".join(str(int(r)) for r in _rids)
        con.execute("CREATE TEMP TABLE IF NOT EXISTS _cf37(regime_id INTEGER, formation TEXT)")
        con.execute("DELETE FROM _cf37")
        con.executemany("INSERT INTO _cf37 VALUES(?,?)", [(r, _cform(con, r, gv_now)) for r in _rids])
        out["opt_canon_mismatch"] = con.execute(f"""
            SELECT p.id, p.regime_id, p.pos_label, p.role_id||'/'||p.focus,
                   (SELECT group_concat(c.role_id||'/'||c.focus) FROM slot_canon_roles c
                     WHERE c.regime_id=p.regime_id AND c.pos=p.pos_label AND c.game_version=p.game_version
                       AND c.formation=cf.formation)
            FROM prescriptions p JOIN _cf37 cf ON cf.regime_id=p.regime_id
            WHERE {_opt('p.kind')} AND p.kind NOT LIKE '%-deprecated' AND p.starter=1 AND p.game_version=? AND p.regime_id IN ({_in})
              AND EXISTS (SELECT 1 FROM slot_canon_roles c WHERE c.regime_id=p.regime_id AND c.pos=p.pos_label
                            AND c.game_version=p.game_version AND c.formation=cf.formation)
              AND NOT EXISTS (SELECT 1 FROM slot_canon_roles c WHERE c.regime_id=p.regime_id AND c.pos=p.pos_label
                            AND c.game_version=p.game_version AND c.formation=cf.formation
                            AND c.role_id=p.role_id AND c.focus=p.focus
                            -- 2027-01-03(migration 153): 그 선수·자리에 등록된 변형이 있으면 **그 변형이 요구값**이다(정본 대신).
                            --   예외를 넓히지 않는다 — 변형 행이 있는 선수는 변형과, 없는 선수는 정본과 정확히 같아야 한다.
                            AND NOT EXISTS (SELECT 1 FROM player_slot_role_variants v WHERE v.regime_id=p.regime_id
                                  AND v.formation=cf.formation AND v.pos=p.pos_label AND v.game_version=p.game_version
                                  AND v.player_id=p.player_id))
              AND NOT EXISTS (SELECT 1 FROM player_slot_role_variants v WHERE v.regime_id=p.regime_id
                            AND v.formation=cf.formation AND v.pos=p.pos_label AND v.game_version=p.game_version
                            AND v.player_id=p.player_id AND v.role_id=p.role_id AND v.focus=p.focus)""",
            (gv_now,)).fetchall()
        # 장기 부상 판정은 core.opt_starters.long_term_injured 하나다 — 선발 자동 산출(export)과 같은 기준(obs#1148)
        from core.opt_starters import long_term_injured as _ltj
        hurt = _ltj(con)
        for pid, pname, pos in con.execute(f"""
            SELECT p.player_id, COALESCE(pl.name_kr, pl.name), p.pos_label
            FROM prescriptions p JOIN players pl ON pl.id=p.player_id
            WHERE {_opt('p.kind')} AND p.kind NOT LIKE '%-deprecated' AND p.starter=1 AND p.game_version=? AND p.regime_id IN ({_in})""", (gv_now,)):
            if pid in hurt:
                out["opt_injured_starter"].append((pid, pname, pos, *hurt[pid]))
    return out


def g12_role_group_orphans(con):
    """경기 프리셋(match_player_prescriptions)의 역할이 그 슬롯의 역할군 밖이면 게임에 입력할 수 없다.
    2026-09-08 실물 6행 — 교체 투입 자리표시 cm_b2b가 RCB·LM·ST·LAM·RM에 박혀 있었다."""
    return con.execute("""
        SELECT mpp.report_id, mpp.pos_label, mpp.role_id
        FROM match_player_prescriptions mpp JOIN match_reports mr ON mr.id=mpp.report_id
        JOIN game_roles gr ON gr.role_id=mpp.role_id AND gr.game_version=mpp.game_version
        WHERE NOT EXISTS (SELECT 1 FROM slots s WHERE s.regime_id=mr.regime_id
                            AND s.pos=mpp.pos_label AND s.slot_type=gr.position_type)""").fetchall()


G15_LABELS = {"note_missing": "rule_note결손", "undeclared_diverge": "미신고편차",
              "false_nostats": "거짓NO-STATS"}


def g15_checks(con):
    """팀 설정 3축 규칙(core.team_settings) 준수 — 「규칙과 같거나, 다르면 사유가 있다」.
    규칙 자체는 사전 등록(docs/20)이며 여기서는 기록과 규칙의 **차이가 신고됐는지**만 본다."""
    from core.team_settings import suggest, compare
    out = {k: [] for k in G15_LABELS}
    for rid, status, bu, da, lh, note, poss, ppda, passes, long_att in con.execute("""
        SELECT mgs.report_id, mr.status, mgs.build_up_style, mgs.defensive_approach, mgs.line_height,
               mgs.rule_note,
               (SELECT MAX(possession) FROM player_matches pm
                 WHERE pm.event_id=mr.event_id AND pm.team_code=mr.team_code),
               ts.ppda_v, ts.passes_v, ts.long_att_v
        FROM match_game_setups mgs JOIN match_reports mr ON mr.id=mgs.report_id
        LEFT JOIN team_match_stats ts ON ts.event_id=mr.event_id AND ts.team_code=mr.team_code"""):
        if not note or not note.strip():
            if status == "complete":
                out["note_missing"].append(rid)
            continue
        sug = suggest(poss, passes, long_att, ppda)
        diff = compare(sug, bu, da, lh)
        if diff and not note.startswith("DIVERGE"):
            out["undeclared_diverge"].append((rid, diff))
        if note.startswith("NO-STATS") and sug["build_up_style"] and sug["defensive_approach"]:
            out["false_nostats"].append(rid)
    return out


def run(db_path=None, verbose=True):
    db_path = db_path or DB
    # G33 — ⛔ DB가 git의 dump보다 낡았는가(2026-10-12 · .db 추적 중단과 함께 신설).
    #   git은 dump만 나른다 — pull로 남의 dump가 들어왔는데 DB가 옛것이면, 그 위에 쓰고 dump하는 순간
    #   남의 데이터를 지운다. ⚠️ 없는 DB에 connect하면 빈 DB가 생기므로 **연결 전에** 본다.
    if db_path == DB:
        import subprocess as _sp      # ⚠️ run() 안에 지역 import subprocess가 있어 전역 이름을 쓸 수 없다
        r = _sp.run([str(ROOT / "scripts" / "db_stamp.sh"), "check"], capture_output=True, text=True)
        if r.returncode:
            print(r.stdout.strip())
            sys.exit("G33 DB ↔ dump 회차 불일치 ⛔")
        if verbose:
            print("G33 DB ↔ dump 회차 일치 ✅")
    con = connect_db(db_path)
    fails = []

    # G1 — Kernel 로드가 정합 assert를 겸한다. ⭐ 2026-10-22: FC26만 보던 것을 **현행 버전까지** 본다(구현 검토 §1.4 —
    #   FC27 커널은 익스포트만 되고 어느 게이트도 안 봤다). 정본은 core/game_version.current — 버전 문자열을 새로 박지 않는다.
    from core.game_version import current as _cur_gv1
    _gvs = ["FC26"] + [g for g in [_cur_gv1(con)] if g and g != "FC26"]
    kernels = {gv: Kernel(gv, db_path) for gv in _gvs}
    k = kernels["FC26"]
    if verbose:
        print(f"G1 커널 정합({' · '.join(_gvs)}): 37/85/217 ✅")

    # G2
    bad, total = regression_check(con)
    if verbose:
        print(f"G2 인코딩 회귀: {total}행 중 불일치 {len(bad)} {'✅' if not bad else '⛔ ' + str(bad[:5])}")
    if bad:
        fails.append("G2")

    # G3 — 앵커 6항. ⭐ 현행 버전 커널도 같은 앵커·같은 기대값으로 본다(FC27 역할표는 FC26과 전항 일치 승계라
    #   수치가 같아야 한다 — 「같다」를 검사하지 않으면 승계가 깨져도 모른다).
    for gv3, k3 in kernels.items():
        for label, sql, params, x, st, wr, wf, ws in ANCHORS:
            if sql is None:
                m25 = params
            else:
                row = con.execute(sql, params).fetchone()
                if not row or not row[0]:
                    if verbose and gv3 == "FC26":
                        print(f"G3 {label}: ⚠️ 행 없음 — 건너뜀 (보존정책 삭제 가능)")
                    continue
                m25 = row[0]
            r, f, s = k3.best_fit(m25, x, st)
            ok = r == wr and f == wf and abs(s - ws) < 0.001
            if verbose:
                print(f"G3[{gv3}] {label}: {r}/{f} {s:.3f} {'✅' if ok else f'⛔ 기대 {wr}/{wf} {ws}'}")
            if not ok:
                fails.append(f"G3:{gv3}:{label}")

    # G4 — 집계 공식 재현 (만잠비 대표팀 12경기 → prescriptions measured:national)
    manz = con.execute("SELECT id FROM players WHERE name='Johan Manzambi'").fetchone()
    if manz:
        stored = con.execute(
            "SELECT map25 FROM prescriptions WHERE player_id=? AND kind='measured:national'",
            (manz[0],)).fetchone()
        agg = player_aggregate(manz[0],
                               "competition IN ('FIFA World Cup','World Cup Qual. UEFA',"
                               "'International Friendly')", db_path=db_path)
        ok = stored and agg and agg["map25"] == stored[0] and agg["n"] == 12
        if verbose:
            print(f"G4 집계 재현(만잠비 national n={agg['n'] if agg else '?'}): "
                  f"{'✅' if ok else '⛔ 저장 ' + str(stored[0] if stored else None) + ' vs 재집계 ' + str(agg['map25'] if agg else None)}")
        if not ok:
            fails.append("G4")

    # G5 — JS 커널 동치 (site/assets/kernel.js가 파이썬과 같은 값을 내는가)
    #      node + 익스포트된 kernels/FC26.json으로 앵커 재계산. node/JSON 부재 시 건너뜀.
    import subprocess
    for gv5 in _gvs:                                   # ⭐ 2026-10-22: 현행 버전 JSON도 본다(종전 FC26.json만)
      kern_json = Path(__file__).resolve().parent.parent / "site" / "data" / "kernels" / f"{gv5}.json"
      if kern_json.exists():
        cases = []   # (map25, x, slot_type, 기대 sim)
        for label, sql, params, x, st, wr, wf, ws in ANCHORS:
            con2 = connect_db(db_path)
            m25 = params if sql is None else (con2.execute(sql, params).fetchone() or [None])[0]
            con2.close()
            if m25:
                cases.append((m25, x, st, ws))
        js = (
            "import { Kernel } from " + json_str(kernel_js_uri()) + ";\n"
            "import { readFileSync } from 'fs';\n"
            "const K = new Kernel(JSON.parse(readFileSync(" + json_str(str(kern_json)) + ", 'utf8')));\n"
            "const cases = " + json_str(cases) + ";\n"
            "for (const [m25, x, st, ws] of cases) {\n"
            "  const r = K.bestFit(m25, x, st);\n"
            "  if (Math.abs(r.sim - ws) >= 0.001) { console.log('MISMATCH', r.sim, ws); process.exit(1); }\n"
            "}\nconsole.log('OK', cases.length);\n")
        try:
            p = subprocess.run(["node", "--input-type=module", "-e", js],
                               capture_output=True, text=True, timeout=30)
            ok5 = p.returncode == 0
            if verbose:
                print(f"G5[{gv5}] JS 커널 동치({len(cases)}앵커): {'✅ ' + p.stdout.strip() if ok5 else '⛔ ' + p.stdout + p.stderr}")
            if not ok5:
                fails.append(f"G5:{gv5}")
        except FileNotFoundError:
            if verbose:
                print("G5 JS 커널 동치: ⚠️ node 없음 — 건너뜀")
            break
      elif verbose:
        print(f"G5 JS 커널 동치: ⚠️ kernels/{gv5}.json 미익스포트 — 건너뜀")

    # G6 — SQLite는 연결별 foreign_keys 설정에 따라 고아 FK 삽입을 허용할 수 있다.
    #      읽기 전용 검사인 foreign_key_check는 설정과 무관하게 전체 고아 행을 찾는다.
    fk_bad = con.execute("PRAGMA foreign_key_check").fetchall()
    if verbose:
        print(f"G6 DB 참조 정합: 고아 FK {len(fk_bad)}건 "
              f"{'✅' if not fk_bad else '⛔ ' + str(fk_bad[:5])}")
    if fk_bad:
        fails.append("G6")

    # G7 — v1 appearances 기능 스탯이 v2 player_matches 위치 행과 병합됐는지 확인한다.
    #      migrate_v1.py의 옛 UPDATE가 이 필드들을 빼먹어 obs#132 보정 142행이 유실됐다.
    app_anchor = con.execute("""SELECT pm.duels_won,pm.tackles,pm.interceptions,
                                       json_extract(pm.stats_json,'$.passes_total')
                                FROM player_matches pm JOIN players p ON p.id=pm.player_id
                                WHERE p.name='Boubacar Kamara' AND pm.event_id=14025276""").fetchone()
    ok7 = app_anchor == (14, 6, 4, 93)
    if verbose:
        print(f"G7 appearances 병합 앵커: {app_anchor} "
              f"{'✅' if ok7 else '⛔ 기대 (14, 6, 4, 93)'}")
    if not ok7:
        fails.append("G7")

    # G8 — 모든 선수 목록 화면의 정본인 v_slot_candidates 정합.
    #      CONFIRMED target + 승격 squad가 같은 슬롯에 이중 노출되거나,
    #      현재 슬롯 유형이 없는 squad 행이 유령 후보로 남는 것을 막는다.
    dup_candidates = con.execute("""
        SELECT regime_id,formation,pos,COALESCE(player_id,-1),COUNT(*)
        FROM v_slot_candidates
        GROUP BY regime_id,formation,pos,COALESCE(player_id,-1)
        HAVING COUNT(*)>1""").fetchall()
    unreachable_squad = con.execute("""
        SELECT se.id
        FROM squad_entries se
        WHERE NOT EXISTS (
          SELECT 1 FROM slots sl
          WHERE sl.regime_id=se.regime_id AND sl.slot_type=se.slot_type
        )""").fetchall()
    uncovered_targets = con.execute("""
        SELECT tt.id
        FROM transfer_targets tt
        JOIN regimes r ON r.team_code=tt.team_code AND r.end IS NULL
        WHERE tt.map25 IS NOT NULL
          AND tt.likelihood!='OWNED' AND tt.likelihood NOT LIKE 'DEAD%'
          AND NOT EXISTS (
            SELECT 1 FROM v_slot_candidates vc
            WHERE vc.regime_id=r.id
              AND vc.pos=(CASE tt.slot WHEN 'LW' THEN 'LM' WHEN 'RW' THEN 'RM' ELSE tt.slot END)
              AND (vc.player_id=tt.player_id OR
                   (tt.player_id IS NULL AND vc.name_en=tt.name))
          )""").fetchall()
    ok8 = not dup_candidates and not unreachable_squad and not uncovered_targets
    if verbose:
        detail = (f"중복 {len(dup_candidates)} · 도달불가 {len(unreachable_squad)} · "
                  f"이적누락 {len(uncovered_targets)}")
        print(f"G8 공통 슬롯 후보 풀: {detail} {'✅' if ok8 else '⛔'}")
    if not ok8:
        fails.append("G8")

    # G8 확장 — 게임 처방이 slots 정본에 입력 가능한가(docs/00 「게이트 미보유」 항목의 게이트화, 2026-09-08).
    g8x = g8_prescription_checks(con)
    ok8x = not any(g8x.values())
    if verbose:
        summary = " · ".join(f"{G8X_LABELS[k]} {len(v)}" for k, v in g8x.items())
        detail = "" if ok8x else " ⛔ " + str({k: v[:3] for k, v in g8x.items() if v})
        print(f"G8+ 게임 처방 정합: {summary} {'✅' if ok8x else detail}")
    if not ok8x:
        fails.append("G8+")

    # G9 — 생성 JSON과 UI가 어긋나는 캐시 회귀를 정적 검사한다.
    root = Path(__file__).resolve().parent.parent
    serve_py = (root / "scripts" / "serve.py").read_text()
    data_js = (root / "site" / "assets" / "data.js").read_text()
    # ⚠️ launch.json의 heatmap 인라인 핸들러는 HTML/JS에 no-store를 보내지 않는다(그 파일 상단 주석).
    # 그래서 assets/*.js를 고쳐도 브라우저가 옛 사본을 계속 쓴다 — 2026-08-25에 실제로 발생했다:
    # decodeMap 방어를 넣었는데 캐시된 구 kernel.js가 예외를 던져 히트맵이 계속 비었다.
    # 공유 모듈(kernel.js·pitch.js)을 임포트할 때는 ?v= 캐시 무효화 쿼리를 달아 이를 막는다.
    versioned_js = ("kernel.js", "pitch.js")
    stale_js_imports = [
        f"{html.name}:{mod}"
        for html in sorted((root / "site").glob("*.html"))
        for mod in versioned_js
        if f"./assets/{mod}'" in html.read_text()
    ]
    ok9 = (
        'Cache-Control", "no-store' in serve_py
        and "cache: 'no-store'" in data_js
        and "searchParams.set('_', Date.now()" in data_js
        and "scripts/serve.py" in (root / "scripts" / "serve.sh").read_text()
        and not stale_js_imports
    )
    if verbose:
        print(f"G9 프리뷰 최신성: 서버·JSON 캐시 우회 · 무버전 JS 임포트 "
              f"{len(stale_js_imports)} {'✅' if ok9 else '⛔'}")
        if stale_js_imports:
            print(f"   ⛔ ?v= 없는 공유 모듈 임포트: {', '.join(stale_js_imports)}")
    if not ok9:
        fails.append("G9")

    # G10 — 영상·스카우트 결론은 원문/내부 근거를 접힌 상태로 추적할 수 있어야 한다.
    missing_duty_sources = con.execute("""
        SELECT id FROM player_duties
        WHERE source IS NULL OR trim(source)=''""").fetchall()
    missing_current_duties = con.execute("""
        SELECT r.team_code,p.id
        FROM squad_entries se
        JOIN regimes r ON r.id=se.regime_id AND r.end IS NULL
        JOIN players p ON p.id=se.player_id
        LEFT JOIN player_duties pd ON pd.regime_id=r.id AND pd.player_id=p.id
        WHERE NOT EXISTS (
          SELECT 1 FROM transfer_outgoing o
          WHERE o.team_code=r.team_code AND o.player_id=p.id AND o.likelihood='CONFIRMED'
        )
        GROUP BY r.team_code,p.id HAVING COUNT(pd.id)=0""").fetchall()
    missing_duty_provenance = con.execute("""
        SELECT id FROM player_duties
        WHERE sample_scope IS NULL OR trim(sample_scope)=''
           OR sample_note IS NULL OR trim(sample_note)=''""").fetchall()
    current_source_rows = con.execute("""
        SELECT r.team_code,p.id,group_concat(pd.source,' ')
        FROM squad_entries se
        JOIN regimes r ON r.id=se.regime_id AND r.end IS NULL
        JOIN players p ON p.id=se.player_id
        JOIN player_duties pd ON pd.regime_id=r.id AND pd.player_id=p.id
        WHERE NOT EXISTS (
          SELECT 1 FROM transfer_outgoing o
          WHERE o.team_code=r.team_code AND o.player_id=p.id AND o.likelihood='CONFIRMED'
        )
        GROUP BY r.team_code,p.id""").fetchall()
    ref_re = re.compile(
        r"https?://|www\.|(?:[a-z0-9-]+\.)+[a-z]{2,}/|obs#\d+|reports/[\w./-]+\.md|"
        r"SofaScore(?: API)? event\s+\d+", re.I)
    current_without_reference = [row[:2] for row in current_source_rows if not ref_re.search(row[2] or '')]
    player_html = (root / "site" / "player.html").read_text()
    ok10 = (
        not missing_duty_sources
        and not missing_current_duties
        and not missing_duty_provenance
        and not current_without_reference
        and '<details class="refs">' in player_html
        and 'references(d.source)' in player_html
        and 'analysisWindow(d)' in player_html
        and '<details class="refs" open' not in player_html
    )
    if verbose:
        print(f"G10 영상 레퍼런스: 출처 결손 {len(missing_duty_sources)} · 현재 분석 누락 "
              f"{len(missing_current_duties)} · 표본 메타 누락 {len(missing_duty_provenance)} · "
              f"현재 클릭근거 누락 {len(current_without_reference)} · 기본 닫힘 "
              f"{'✅' if ok10 else '⛔'}")
    if not ok10:
        fails.append("G10")

    # G11 — 이력은 DB에 보존하되 현재 선수 화면과 이적 화면의 노출 범위를 분리한다.
    # ⚠️ formation을 GROUP BY에 넣는다(2026-08-16). 한 regime에 포메이션이 하나뿐일 때는
    #    (regime,pos,player)로 충분했으나, AVL에 4-4-2가 추가되면서 같은 선수가 두 포메이션의
    #    같은 pos 후보로 정상적으로 잡힌다. 막아야 하는 것은 "같은 포메이션의 같은 칸에 두 번"이다.
    #    G8의 dup_candidates도 formation을 포함해 묶는다 — 두 게이트의 기준을 맞춘다.
    visible_dup = con.execute("""
        SELECT vc.regime_id,vc.formation,vc.pos,vc.player_id,COUNT(*)
        FROM v_slot_candidates vc
        WHERE vc.source_kind='squad'
          AND NOT EXISTS (
            SELECT 1 FROM transfer_outgoing o
            WHERE o.team_code=vc.team_code AND o.player_id=vc.player_id
              AND o.likelihood='CONFIRMED'
          )
        GROUP BY vc.regime_id,vc.formation,vc.pos,vc.player_id
        HAVING COUNT(*)>1""").fetchall()
    sancho_departed = con.execute("""
        SELECT 1 FROM transfer_outgoing
        WHERE team_code='AVL' AND player_id=15 AND likelihood='CONFIRMED'""").fetchone()
    departed_starters = con.execute("""
        SELECT pr.regime_id,pr.pos_label,pr.player_id
        FROM prescriptions pr JOIN regimes r ON r.id=pr.regime_id
        WHERE (pr.kind LIKE 'opt:%' OR pr.kind LIKE 'fc26:opt:%') AND pr.starter=1
          AND EXISTS (
            SELECT 1 FROM transfer_outgoing o
            WHERE o.team_code=r.team_code AND o.player_id=pr.player_id
              AND o.likelihood='CONFIRMED'
          )""").fetchall()
    compare_html = (root / "site" / "compare.html").read_text()
    transfer_html = (root / "site" / "transfer.html").read_text()
    report_html = (root / "site" / "report.html").read_text()
    ok11 = (
        not visible_dup and bool(sancho_departed)
        and "includeTransfers: false" in compare_html
        and "includeDeparted = false" in data_js
        and "visible(T.targets)" in transfer_html
        and "visible(T.outgoing)" in transfer_html
        and (not departed_starters or (
            "departedStarterPositions" in report_html
            and "인선 공백 — 기존 선발 이탈" in report_html
        ))
    )
    if verbose:
        print(f"G11 현재 스쿼드 표시: 중복 {len(visible_dup)} · 산초 이탈 원장 "
              f"{'있음' if sancho_departed else '없음'} · 이탈 선발 공백 {len(departed_starters)} · "
              f"DEAD 숨김 {'✅' if ok11 else '⛔'}")
    if not ok11:
        fails.append("G11")

    # G12 — 수집된 경기 수치만 있고 해석·선수 역할·게임 반영 판단이 빠지는 회귀를 막는다.
    incomplete_reports = con.execute("""
        SELECT id FROM match_reports
        WHERE status='complete' AND (
          trim(title)='' OR trim(tactical_description)='' OR trim(tactical_features)=''
          OR trim(tactical_changes)='' OR trim(game_implications)=''
          OR trim(report_path)='' OR trim(source)='' OR trim(confidence)=''
        )""").fetchall()
    uncovered_report_players = con.execute("""
        SELECT mr.id,pm.player_id
        FROM match_reports mr
        JOIN player_matches pm ON pm.event_id=mr.event_id AND pm.team_code=mr.team_code
        LEFT JOIN match_player_reports mpr
          ON mpr.report_id=mr.id AND mpr.player_id=pm.player_id
        WHERE mr.status='complete' AND pm.minutes>0 AND mpr.player_id IS NULL""").fetchall()
    report_paths = con.execute("""
        SELECT id,report_path FROM match_reports WHERE status='complete'""").fetchall()
    missing_report_files = [rid for rid, path in report_paths if not (root / path).is_file()]
    missing_match_presets = con.execute("""
        SELECT mr.id
        FROM match_reports mr LEFT JOIN match_game_setups mgs ON mgs.report_id=mr.id
        WHERE mr.status='complete' AND (mgs.report_id IS NULL OR mgs.match_only!=1)
        UNION
        SELECT mr.id
        FROM match_reports mr LEFT JOIN match_player_prescriptions mpp
          ON mpp.report_id=mr.id AND mpp.starter=1
        WHERE mr.status='complete'
        GROUP BY mr.id HAVING COUNT(mpp.player_id)!=11""").fetchall()
    uncovered_match_prescriptions = con.execute("""
        SELECT mr.id,pm.player_id
        FROM match_reports mr
        JOIN player_matches pm ON pm.event_id=mr.event_id AND pm.team_code=mr.team_code
        LEFT JOIN match_player_prescriptions mpp
          ON mpp.report_id=mr.id AND mpp.player_id=pm.player_id
        WHERE mr.status='complete' AND pm.minutes>0 AND mpp.player_id IS NULL""").fetchall()
    # 경기 프리셋의 pos_label이 그 팀 slots 정본에 없으면 재현 피치의 x/y가 NULL이 되고
    # 선수 칩 11개가 전부 같은 자리에 겹쳐 그려진다(2026-08-25 실제 발생 — AVL 브라이턴전).
    # 두 경로로 깨졌다: ⑴ formation 문자열이 slots와 불일치 ⑵ pos_label 자체가 그 팀에 없음
    # (CHE 3-4-2-1에 LDM·RDM은 존재하지 않는다 — 그 팀엔 LCM·RCM이다, 불변규칙 7).
    # export는 ⑴을 기하 폴백으로 흡수하지만 ⑵는 흡수할 수 없다 — 여기서 잡는다.
    # 오픈플레이 xG는 전체 xG를 넘을 수 없다(전체 = 오픈플레이 + 세트피스 + PK, 모두 비음수).
    # 2026-08-25에 실제로 위반이 생겼다: xg_v는 경기 직후 수집분인데 xg_op_v를 나중에 채워
    # 스냅샷이 섞였고(CHE 풀럼전 1.96 > 1.70), 세트피스 xG가 -0.26이 됐다.
    # 밀도 검사와 달리 이 불변식은 임계값이 임의적이지 않아 게이트로 세울 수 있다.
    xg_openplay_violations = con.execute("""
        SELECT event_id, team_code FROM team_match_stats
        WHERE (xg_op_v IS NOT NULL AND xg_v IS NOT NULL AND xg_op_v > xg_v + 1e-9)
           OR (xg_op_o IS NOT NULL AND xg_o IS NOT NULL AND xg_op_o > xg_o + 1e-9)""").fetchall()
    # xG 값이 있으면 그 값이 어느 제공사·어느 스냅샷에서 왔는지 반드시 적혀 있어야 한다
    # (migration 025). 제공사별 절대값이 달라 provenance 없이 여러 경기를 집계하면 조용히 섞인다 —
    # 2026-09-06 축 검정에서 실제로 발현했다(obs#461·#463). 부등식 검사(위)는 이걸 잡지 못한다:
    # ATM 비야레알전은 xg_v가 SofaScore이고 xg_op_v가 FotMob인데 부등식은 깨지 않아 통과했다.
    xg_source_missing = con.execute("""
        SELECT event_id, team_code FROM team_match_stats
        WHERE xg_v IS NOT NULL AND (xg_source IS NULL OR trim(xg_source)='')""").fetchall()
    # 'MIXED:'는 이미 알려진 레거시 결함이라 실패시키지 않는다(값을 덮어쓰지 않기로 했다).
    # 대신 개수를 고정해 **새로 늘어나면 실패**시킨다 — 이게 드리프트를 막는 지점이다.
    xg_source_mixed = con.execute("""
        SELECT event_id, team_code FROM team_match_stats
        WHERE xg_source LIKE 'MIXED:%'""").fetchall()
    XG_MIXED_EXPECTED = 3   # ATM 말라가 · ATM 비야레알 · LIV 뉴캐슬 (2026-09-06 전수 분류)
    orphan_preset_roles = g12_role_group_orphans(con)
    orphan_preset_slots = con.execute("""
        SELECT mpp.report_id,mpp.pos_label
        FROM match_player_prescriptions mpp
        JOIN match_reports mr ON mr.id=mpp.report_id
        WHERE NOT EXISTS (SELECT 1 FROM slots s
                          WHERE s.regime_id=mr.regime_id AND s.pos=mpp.pos_label)""").fetchall()
    # draft라도 선수 행이 통째로 비면 경기 화면의 실측 평균위치·히트맵이 빈 피치가 된다.
    # core/export.py는 match_reports.players를 match_player_reports에서만 채우므로
    # (players 소스가 단일하다) 이 표가 비면 UI에서 조용히 사라진다 — obs#216의 회귀.
    # complete는 위에서 전원 커버를 따로 보므로, 여기서는 "비어 있지 않을 것"만 본다.
    playerless_reports = con.execute("""
        SELECT mr.id FROM match_reports mr
        WHERE EXISTS (SELECT 1 FROM player_matches pm
                      WHERE pm.event_id=mr.event_id AND pm.team_code=mr.team_code)
          AND NOT EXISTS (SELECT 1 FROM match_player_reports mpr
                          WHERE mpr.report_id=mr.id)""").fetchall()
    heatmap_html = (root / "site" / "heatmap.html").read_text()
    match_report_html = (root / "site" / "match-report.html").read_text()
    export_py = (root / "core" / "export.py").read_text()
    ok12 = (
        not incomplete_reports and not uncovered_report_players and not missing_report_files
        and not missing_match_presets and not uncovered_match_prescriptions
        and not playerless_reports and not orphan_preset_slots and not orphan_preset_roles
        and not xg_openplay_violations
        and not xg_source_missing
        and len(xg_source_mixed) <= XG_MIXED_EXPECTED
        and '대표 실측(시즌·유효 표본)' in heatmap_html
        # A(실측) 패널은 슬롯 좌표가 아니라 선수의 실제 평균 위치에 칩을 찍어야 한다.
        # 이 세 줄이 함께 있어야 export의 avg_positions가 화면까지 도달한다.
        and 'td.avg_positions' in heatmap_html
        and 'const toolPos' in heatmap_html
        and '"avg_positions": avg_positions' in export_py
        and 'id="matchReportSel"' in match_report_html
        and 'id="teamStats"' in match_report_html
        and 'id="matchPitch"' in match_report_html
        and 'playerStats(p)' in match_report_html
        and 'MATCH ONLY' in match_report_html
        and 'renderGamePreset(r)' in match_report_html
        and 'id="heatView"' in match_report_html
        # 경기 분석 메뉴는 초안도 노출하되 상태를 구분해야 한다(2026-08-16 결정).
        # 이 두 문자열이 사라지면 초안이 다시 안 보이거나, 보이되 완료본과 구별되지 않는다.
        and 'const isDraft' in match_report_html
        and '[초안]' in match_report_html
        and 'id="presetView"' in match_report_html
        and 'replaced_player_id' in match_report_html
        # 메뉴 항목은 [파일, 이름, 설명] 3칸이다(2026-11-04 메뉴 개편) — 닫는 괄호 없이 앞 두 칸만 본다.
        and "['match-report.html', '경기 분석'" in data_js
        and '"match_reports": match_reports' in export_py
    )
    if verbose:
        print(f"G12 경기 리포트: 불완전 {len(incomplete_reports)} · 선수행0 "
              f"{len(playerless_reports)} · 선수누락 "
              f"{len(uncovered_report_players)} · 원문누락 {len(missing_report_files)} · "
              f"경기프리셋누락 {len(missing_match_presets)} · 선수처방누락 {len(uncovered_match_prescriptions)} · "
              f"슬롯없는프리셋 {len(orphan_preset_slots)} · 역할군밖프리셋 {len(orphan_preset_roles)} · 오픈플레이xG모순 {len(xg_openplay_violations)} · "
              f"xG원천결손 {len(xg_source_missing)} · xG스냅샷혼합 {len(xg_source_mixed)}/{XG_MIXED_EXPECTED} "
              f"{'✅' if ok12 else '⛔'}")
    if not ok12:
        fails.append("G12")

    # G13 — 「조용한 이중화」. 검사식은 g13_checks()가 정본이다(회귀 테스트와 공유).
    g13 = g13_checks(con)
    ok13 = not any(g13.values())
    if verbose:
        summary = " · ".join(f"{G13_LABELS[k]} {len(v)}" for k, v in g13.items())
        detail = "" if ok13 else " ⛔ " + str({k: v[:3] for k, v in g13.items() if v})
        print(f"G13 조용한 이중화: {summary} {'✅' if ok13 else detail}")
    if not ok13:
        fails.append("G13")

    # G14 — 「원장 정정 규약」. 검사식은 g14_checks()가 정본이다(회귀 테스트와 공유).
    #   baseline은 HEAD의 db/dump다 — 이 게이트는 export→dump 前에 돌므로 「직전 커밋 정본」과 대조된다.
    g14_base = g14_baseline("HEAD")
    g14 = g14_checks(con, g14_base)
    if g14_base is not None:
        g14_base.close()
    ok14 = not any(g14.values())
    if verbose:
        summary = " · ".join(f"{G14_LABELS[k]} {len(g14[k])}" for k in G14_LABELS)
        detail = "" if ok14 else " ⛔ " + str({k: v[:3] for k, v in g14.items() if v})
        print(f"G14 원장 정정 규약: {summary} {'✅' if ok14 else detail}")
        if not ok14:
            print("    ⚠️ 정정은 새 obs 행으로 한다(불변규칙 2). 정당한 재작성이면 "
                  "G14_ALLOW_REWRITE=<table>:<id>,... 로 지정해 통과시킨다.")
    if not ok14:
        fails.append("G14")

    # G15 — 팀 설정 규칙 준수(core.team_settings · docs/20 「팀 설정 매핑 규칙」). 2026-09-08 신설.
    #   백필 결과 19행 중 규칙 일치 1 · 편차 14 · 스탯 결손 4 — 즉 지금까지의 설정값은 대부분 산문 판단이었다.
    #   이 게이트는 값을 강제하지 않고 **편차 신고**(rule_note 'DIVERGE: 사유')를 강제한다.
    g15 = g15_checks(con)
    ok15 = not any(g15.values())
    if verbose:
        summary = " · ".join(f"{G15_LABELS[k]} {len(v)}" for k, v in g15.items())
        detail = "" if ok15 else " ⛔ " + str({k: v[:3] for k, v in g15.items() if v})
        print(f"G15 팀 설정 규칙: {summary} {'✅' if ok15 else detail}")
    if not ok15:
        fails.append("G15")

    # G16 — 분석이 처방에 닿았는지를 행마다 기록한다. 2026-09-14 신설(사용자 지시
    #       「데이터만 수집하는 건 아무 의미 없다」). 수집은 두꺼운데 반영 경로가 산문뿐이라
    #       「검토하고 유지했다」와 「아무도 보지 않았다」가 구분되지 않았다(obs#738·#740).
    #       ⛔ 여기서 막는 것은 **판정 결손**이지 판정 내용이 아니다 — CONFLICT는 정상 상태(사람 판정 대기)이고
    #          목록으로 보이기만 하면 된다. 어휘를 벗어난 값은 오타이므로 막는다.
    G16_OK = ("MATCH", "CONFLICT", "NO_RX", "PROSE", "APPLIED", "HELD", "REJECTED")
    g16_missing = con.execute("""SELECT id FROM player_duties
                                 WHERE applied_status IS NULL OR trim(applied_status)=''""").fetchall()
    g16_bad = con.execute("SELECT id, applied_status FROM player_duties WHERE applied_status NOT IN (%s)"
                          % ",".join("?" * len(G16_OK)), G16_OK).fetchall()
    g16_nonote = con.execute("""SELECT id FROM player_duties
                                WHERE applied_status IN ('REJECTED','APPLIED','HELD')
                                  AND (applied_note IS NULL OR trim(applied_note)='')""").fetchall()
    conflicts = con.execute("SELECT COUNT(*) FROM player_duties WHERE applied_status='CONFLICT'").fetchone()[0]
    ok16 = not (g16_missing or g16_bad or g16_nonote)
    if verbose:
        detail = f"❌ 판정결손 {len(g16_missing)} · 어휘이탈 {len(g16_bad)} · 사람판정 사유결손 {len(g16_nonote)}"
        print(f"G16 분석 반영 추적: 판정결손 {len(g16_missing)} · 어휘이탈 {len(g16_bad)} · "
              f"사람판정 사유결손 {len(g16_nonote)} · (미해결 CONFLICT {conflicts}건) {'✅' if ok16 else detail}")
    if not ok16:
        fails.append("G16")

    # G17 — 영상 요약을 「구현 어휘」로 남겼는지. 2026-09-15 신설(사용자 승인 「요약 규약도 바꿔줘」,
    #       근거 obs#762·763: 요약 101편 중 역할 코드 8편·팀 설정 3축 0편이라 기계 대조가 불가능했다).
    #       ⛔ 여기서 막는 것은 **정합성**이다 — 어휘 이탈·판정 결손·`none`에 값이 붙은 모순.
    #          **미작성 백로그는 실패가 아니다**(G16의 CONFLICT와 같은 취급 — 건수만 보여준다).
    #          요약 없는 영상에 claims를 요구하지 않는다(요약이 선행 조건).
    G17_AXIS = ("role", "focus", "team_axis", "instruction", "limit", "none")
    G17_VERDICT = ("APPLIED", "HELD", "REJECTED", "PENDING", "NA")
    g17_axis = con.execute("SELECT id, axis FROM video_impl_claims WHERE axis NOT IN (%s)"
                           % ",".join("?" * len(G17_AXIS)), G17_AXIS).fetchall()
    g17_verdict = con.execute("SELECT id, verdict FROM video_impl_claims WHERE verdict NOT IN (%s)"
                              % ",".join("?" * len(G17_VERDICT)), G17_VERDICT).fetchall()
    # HELD·REJECTED는 사유·재판정 조건 필수(docs/30 8단계)
    g17_nonote = con.execute("""SELECT id FROM video_impl_claims
                                WHERE verdict IN ('HELD','REJECTED')
                                  AND (verdict_note IS NULL OR trim(verdict_note)='')""").fetchall()
    # `none`은 「읽었고 주장 없음」이라 대상 칼럼이 비어 있어야 한다 — 값이 붙으면 축을 잘못 골랐다
    g17_none_bad = con.execute("""SELECT id FROM video_impl_claims WHERE axis='none'
                                    AND (player_id IS NOT NULL OR role_id IS NOT NULL
                                         OR focus IS NOT NULL OR field IS NOT NULL
                                         OR value IS NOT NULL OR verdict<>'NA')""").fetchall()
    # 축마다 최소 대상이 있어야 한다(발명 방지의 반대편 — 빈 주장 방지)
    g17_empty = con.execute("""SELECT id, axis FROM video_impl_claims WHERE
                                 (axis='role'        AND (player_id IS NULL OR role_id IS NULL))
                              OR (axis='focus'       AND (player_id IS NULL OR focus IS NULL))
                              OR (axis='team_axis'   AND (team_code IS NULL OR field IS NULL OR value IS NULL))
                              OR (axis='instruction' AND (field IS NULL OR value IS NULL))
                              OR (axis='limit'       AND field IS NULL)""").fetchall()
    # ⛔ 역할·포커스 어휘는 게임 카탈로그에서 받는다(자유 문자열 금지) — 없는 코드는 오타다
    #    (09-15 PROSE 정리에서 `cm_regista`·`dm_anchor`처럼 우리에 없는 코드를 산문에 적은 이력이 나왔다)
    known_roles = {r[0] for r in con.execute("SELECT DISTINCT role_id FROM game_roles")}
    known_focus = {r[0] for r in con.execute("SELECT DISTINCT focus FROM game_role_focus")}
    g17_role_vocab = [(i, r) for i, r in con.execute(
        "SELECT id, role_id FROM video_impl_claims WHERE role_id IS NOT NULL") if r not in known_roles]
    g17_role_vocab += [(i, f) for i, f in con.execute(
        "SELECT id, focus FROM video_impl_claims WHERE focus IS NOT NULL") if f not in known_focus]
    # 고아 video_id(match_videos에 없는 영상의 주장)
    g17_orphan = con.execute("""SELECT c.id FROM video_impl_claims c
                                WHERE NOT EXISTS(SELECT 1 FROM match_videos v
                                                 WHERE v.video_id=c.video_id)""").fetchall()
    g17_todo = con.execute("""SELECT COUNT(*) FROM match_videos v
                              WHERE v.summary IS NOT NULL
                                AND NOT EXISTS(SELECT 1 FROM video_impl_claims c
                                               WHERE c.video_id=v.video_id)""").fetchone()[0]
    g17_pending = con.execute("SELECT COUNT(*) FROM video_impl_claims WHERE verdict='PENDING'").fetchone()[0]
    # ⛔⛔ **전사를 받았으면 같은 회차에 요약까지**(2026-10-20 사용자 지시 「전사 수집 완료되면 바로 요약 생성하도록 바꿔」).
    #    런북(SKILL.md 「전사를 확보했으면 그 회차에 요약까지 쓴다」)으로는 지켜지지 않았다 — 뉴캐슬전(#56) 40편 중 5편만
    #    요약됐다. 두 번째 확인이라 문서가 아니라 게이트로 막는다(불변규칙 13).
    #    범위: id > G17_SUMMARY_FROM(2026-10-20 시점 최댓값)인 **새 행**만 — 그 전 백로그는 건수만 보여준다.
    #    게시일·파일 시각으로 자르지 않는다(게시일은 비고, 파일 시각은 클론마다 바뀐다). 경기 귀속 + 전사가 있는 행만 본다.
    G17_SUMMARY_FROM = 342
    g17_nosum_new = [r[0] for r in con.execute(
        """SELECT video_id FROM match_videos WHERE id > ? AND report_id IS NOT NULL
             AND transcript_path IS NOT NULL AND (summary IS NULL OR trim(summary)='')""",
        (G17_SUMMARY_FROM,))]
    g17_backlog = con.execute(
        """SELECT COUNT(*) FROM match_videos WHERE id <= ? AND report_id IS NOT NULL
             AND transcript_path IS NOT NULL AND summary IS NULL""", (G17_SUMMARY_FROM,)).fetchone()[0]
    # ⑤ 자유 문구 축(team_axis·instruction·limit)은 한국어 칸 필수(2026-10-20 · migration 112 · 불변규칙 11) —
    #   영어 field·value(defensive_shape_first_half …)가 화면에 그대로 찍혔다. write_video_summary.py가 적재도 거부한다.
    g17_nokr = [r[0] for r in con.execute(
        """SELECT id FROM video_impl_claims WHERE axis IN ('team_axis','instruction','limit')
             AND (field_kr IS NULL OR trim(field_kr)='' OR
                  (value IS NOT NULL AND trim(value)!='' AND (value_kr IS NULL OR trim(value_kr)='')))""")]
    # ⑥ 40자를 넘는 한국어 전문은 헤드라인(≤40)+요점(1~5) 필수(2026-10-20 · migration 113 · 기준 정본 core/claims.py)
    from core.claims import problems as _claim_problems
    g17_nohead = [r[0] for r in con.execute(
        "SELECT id, axis, value_kr, headline_kr, points_kr FROM video_impl_claims")
        if _claim_problems(r[1], r[2], r[3], r[4])]
    ok17 = not (g17_axis or g17_verdict or g17_nonote or g17_none_bad
                or g17_empty or g17_role_vocab or g17_orphan or g17_nosum_new or g17_nokr or g17_nohead)
    if verbose:
        detail = (f"❌ axis이탈 {len(g17_axis)} · verdict이탈 {len(g17_verdict)} · 사유결손 {len(g17_nonote)} · "
                  f"none모순 {len(g17_none_bad)} · 빈주장 {len(g17_empty)} · 역할어휘 {len(g17_role_vocab)} · "
                  f"고아 {len(g17_orphan)} · 한국어 결손 {len(g17_nokr)} · 헤드라인 결손 {len(g17_nohead)} · 전사 후 요약 누락 {len(g17_nosum_new)}"
                  + (f" ({', '.join(g17_nosum_new[:8])}{' …' if len(g17_nosum_new) > 8 else ''})"
                     " → write_video_summary.py로 요약+impl_claims를 넣을 것" if g17_nosum_new else ""))
        print(f"G17 영상 구현 주장: axis이탈 {len(g17_axis)} · verdict이탈 {len(g17_verdict)} · "
              f"사유결손 {len(g17_nonote)} · none모순 {len(g17_none_bad)} · 빈주장 {len(g17_empty)} · "
              f"역할어휘 {len(g17_role_vocab)} · 고아 {len(g17_orphan)} · 한국어 결손 {len(g17_nokr)} · 새 전사 요약 누락 {len(g17_nosum_new)} · "
              f"(claims 미작성 {g17_todo}편 · PENDING {g17_pending}건 · 10-20 이전 요약 백로그 {g17_backlog}편) "
              f"{'✅' if ok17 else detail}")
    if not ok17:
        fails.append("G17")

    # G39 — 판정 대기(PENDING) 주장이 **닫히는 구조**에 있는지. 2026-10-21 신설(migration 114 · 사용자 「판정대기는 언제
    #       판정완료되는거야?」 → 「이 구조를 만들자」). PENDING 165건의 판정 조건이 산문에만 있어 아무도 닫지 않았다.
    #       ① PENDING은 쟁점에 묶여 있어야 한다 ② 쟁점이 닫혔는데 PENDING으로 남은 주장은 모순 ③ 열린 쟁점에 대기 주장이
    #       하나도 없으면 빈 쟁점 ④ ⛔ 트리거가 찬 뒤 7일(core.claim_issues.GRACE_DAYS)이 지나도 열려 있으면 기한 초과.
    #       트리거 판정 정본은 core/claim_issues.py(보류 팀 쟁점은 ④ 제외).
    from core.claim_issues import overdue as _ci_overdue, progress as _ci_progress
    #       ⑤ 2026-10-21 확장(migration 115 · 사용자 「보류 판정도 이후에 업데이트 되는거야?」): HELD(정본 유지)도 감시 쟁점에
    #          묶여야 한다 — 재판정 조건을 트리거로 둔다. 쟁점 단계별로 묶이는 판정: decide=PENDING · watch=HELD.
    g39_unlinked = [r[0] for r in con.execute(
        "SELECT id FROM video_impl_claims WHERE verdict IN ('PENDING','HELD') AND issue_id IS NULL")]
    g39_closed_pending = [r[0] for r in con.execute(
        """SELECT c.id FROM video_impl_claims c JOIN claim_issues i ON i.id=c.issue_id
           WHERE (c.verdict='PENDING' AND (i.status='closed' OR i.phase='watch'))
              OR (c.verdict='HELD' AND i.status='open' AND i.phase='decide')""")]
    g39_empty = [r[0] for r in con.execute(
        """SELECT i.id FROM claim_issues i WHERE i.status='open' AND NOT EXISTS(
             SELECT 1 FROM video_impl_claims c WHERE c.issue_id=i.id
               AND c.verdict = CASE i.phase WHEN 'watch' THEN 'HELD' ELSE 'PENDING' END)""")]
    _ci_prev_rf = con.row_factory
    con.row_factory = sqlite3.Row
    _ci_open = con.execute("SELECT * FROM claim_issues WHERE status='open'").fetchall()
    g39_overdue = [r["id"] for r in _ci_open if _ci_overdue(con, r)]
    g39_due = [r["id"] for r in _ci_open if _ci_progress(con, r)["due"]]
    con.row_factory = _ci_prev_rf
    ok39 = not (g39_unlinked or g39_closed_pending or g39_empty or g39_overdue)
    if verbose:
        print(f"G39 판정 쟁점: 열린 {len(_ci_open)} · (재)판정할 차례 {len(g39_due)} · 쟁점 없는 PENDING·HELD {len(g39_unlinked)} · "
              f"단계 모순 {len(g39_closed_pending)} · 빈 쟁점 {len(g39_empty)} · 기한 초과 {len(g39_overdue)} "
              + ("✅" if ok39 else "❌ " + (f"기한 초과 쟁점 {g39_overdue} → python3 scripts/claim_issues.py --due 후 --close · " if g39_overdue else "")
                 + (f"쟁점 없는 PENDING·HELD {g39_unlinked[:8]} → claim_issues.py --attach · " if g39_unlinked else "")
                 + (f"빈 쟁점 {g39_empty} · " if g39_empty else "") + (f"모순 {g39_closed_pending[:8]}" if g39_closed_pending else "")))
    if not ok39:
        fails.append("G39")

    # G18 — `measured` 집계가 규칙대로 만들어졌는지. 2026-09-15 신설(할 일 22, obs#772·773).
    #       계기: 헤밍스 #470이 스스로 「포지션-순수(LM) 6경기」라 적고도 `pos_class=LDM` 경기를 포함했다.
    #       ⛔ 여기서 막는 것은 **규칙 위반**이지 오염 여부가 아니다 — 오염이 전부 결함은 아니기 때문이다
    #          (슬롯 어휘 차이 `RDM`↔`RCM` · false9가 CAM으로 분류되는 현상 · 진짜 위치 불일치가 섞여 있다).
    #          ⇒ 사람이 판정을 끝낸 행은 rationale에 **`[표본판정`** 표식을 남기고, 게이트는 그것을 존중한다.
    #       ⛔⛔ **친선·대표팀을 제외한다** — `core.aggregate`는 대회를 거르지 않고 호출부가 걸어야 하는데,
    #          지금까지는 친선의 `pos_class`가 대부분 NULL이라 **우연히** 빠지고 있었다(obs#773).
    #    ⛔⛔ 2026-10-02: 대회 이름 목록을 여기 두지 않는다 — 대표팀이 'FIFA World Cup'만 빠져 네이션스리그·AFCON 예선이
    #       클럽 집계에 섞였다(완비사카 #493·루제리 #507). 정의는 core.aggregate.club_official_sql() 하나다(migration 096).
    from core.aggregate import club_official_sql as _club_sql
    comp_sql, G18_EX = _club_sql()
    G18_OK = {"GK": ("GK",), "LB": ("LB",), "RB": ("RB",), "LCB": ("LCB",), "RCB": ("RCB",),
              "CCB": ("CCB", "CB"), "LDM": ("LDM",), "RDM": ("RDM",), "CDM": ("CDM",),
              "LCM": ("LCM",), "RCM": ("RCM",), "CAM": ("CAM",),
              "LM": ("LM", "LAM"), "RM": ("RM", "RAM"), "ST": ("ST",), "LST": ("LST",),
              "RST": ("RST",), "LAM": ("LAM",), "RAM": ("RAM",), "LW": ("LW",), "RW": ("RW",),
              "CM": ("CM",)}
    g18_bad, g18_thin, g18_done, g18_unk, g18_masked = [], [], 0, [], []
    # ⛔ `player_aggregate`는 모듈 최상단에서 이미 임포트돼 있다(G4가 쓴다) — 지역 임포트로 가리지 말 것.
    rows18 = [dict(zip(("id", "player_id", "pos_label", "map25", "rationale"), x)) for x in con.execute(
        "SELECT id, player_id, pos_label, map25, rationale FROM prescriptions "
        "WHERE kind='measured' AND map25 IS NOT NULL AND season='2026-27' "
        "AND game_version=(SELECT code FROM game_versions WHERE released<=date('now') ORDER BY released DESC LIMIT 1)"
        ).fetchall()]   # ⭐ 현행 버전 행만(2026-10-22 FC27 승계 · 옛 버전 행은 갱신되지 않는다)
    for r18 in rows18:
        adj = "[표본판정" in (r18["rationale"] or "")
        allow = G18_OK.get((r18["pos_label"] or "").strip())
        if not allow:
            (g18_unk if not adj else []).append(r18["id"])
            continue
        ph18 = ",".join("?" * len(allow))
        agg18 = player_aggregate(
            r18["player_id"],
            where=f"season='2026-27' AND minutes>=45 AND {comp_sql} AND pos_class IN ({ph18})",
            params=(*G18_EX, *allow))
        if adj:
            g18_done += 1
            # ⭐⭐ **표식이 「친선 혼입」을 가리지 않게 한다**(2026-09-15 실증 — obs#783).
            #    `[표본판정` 표식은 **공식전 필터가 생기기 전에** 붙었고, 그 뒤 재집계 때
            #    G18이 표식 행을 건너뛰어 **5행의 친선 혼입이 검사되지 않았다**.
            #    ⇒ 표식 행도 **「친선 포함으로는 재현되는데 공식전만으로는 안 되는」 경우**를 따로 센다.
            #    ⛔ 실패로 세지 않는다(어휘 불일치·혼합 유지가 정당한 통과라서) — **건수로 보고**한다.
            agg_all = player_aggregate(
                r18["player_id"],
                where=f"season='2026-27' AND minutes>=45 AND pos_class IN ({ph18})",
                params=allow)
            if agg_all and agg_all["map25"] == r18["map25"] and (
                    not agg18 or agg18["map25"] != r18["map25"]):
                g18_masked.append(r18["id"])
        elif not agg18:
            g18_thin.append(r18["id"])
        elif agg18["map25"] != r18["map25"]:
            g18_bad.append(r18["id"])
    ok18 = not (g18_bad or g18_thin or g18_unk)
    if verbose:
        detail = f"❌ 재집계 불일치 {g18_bad} · 표본미달 {g18_thin} · pos_label어휘밖 {g18_unk}"
        print(f"G18 표본 집계 정합: 재집계 불일치 {len(g18_bad)} · 표본미달 {len(g18_thin)} · "
              f"pos_label어휘밖 {len(g18_unk)} · (⊘사람판정 {g18_done}행 · "
              f"⚠️친선의존 {len(g18_masked)}{('건 ' + str(g18_masked)) if g18_masked else '건'}) "
              f"{'✅' if ok18 else detail}")
    if not ok18:
        fails.append("G18")

    # G19 — 시즌 전술 「설정 층」 변경은 사유와 함께 로그에 남아야 한다. 2026-09-18 신설(migration 039, 사용자 질문
    #       「개별 경기를 분석하면서 리포트의 시즌 전술이 업데이트되고 있는 거지? 갱신일과 왜 변화되었는지 히스토리를」).
    #       core/tactic_state.state()가 편 현재 상태 ↔ tactic_change_log를 시간순으로 재생한 마지막 상태가 다르면 실패.
    #       ⇒ slot_canon_roles·team_tactic_setups·starter 처방을 바꿨으면 같은 회차에 `scripts/tactic_changes.py --reason "…"`.
    from core.tactic_state import state as _tstate
    g19_cur = _tstate(con)
    g19_log = {}
    for r19 in con.execute("SELECT layer, regime_id, key, after FROM tactic_change_log ORDER BY changed_at, id"):
        k19 = (r19[0], r19[1], r19[2])
        if r19[3] is None:
            g19_log.pop(k19, None)
        else:
            g19_log[k19] = r19[3]
    g19_bad = [k for k in set(g19_cur) | set(g19_log) if g19_cur.get(k) != g19_log.get(k)]
    ok19 = not g19_bad
    if verbose:
        print(f"G19 전술 설정 변경 로그: 미기록 변경 {len(g19_bad)} · (로그 {len(g19_log)}키) "
              f"{'✅' if ok19 else '❌ ' + str(sorted(g19_bad, key=str)[:6]) + ' → scripts/tactic_changes.py --reason'}")
    if not ok19:
        fails.append("G19")

    # G20 — 양수 event_id 공간은 SofaScore 전용(정의·근거는 모듈 상단 상수 주석).
    g20_stale = [(r[0], r[1]) for r in con.execute("""
        SELECT DISTINCT pm.event_id, m.id FROM player_matches pm JOIN matches m ON m.id = pm.match_id
         WHERE pm.event_id > 0 AND m.event_id IS NOT NULL AND m.event_id > 0
           AND pm.event_id <> m.event_id""")]
    g20_stale = [k for k in g20_stale if k not in G20_BASELINE_STALE]
    g20_fotmob = sorted({
        eid for eid, src in con.execute(
            "SELECT DISTINCT event_id, source FROM player_matches "
            " WHERE event_id > 0 AND source IS NOT NULL")
        if any(int(n) == eid for n in G20_FOTMOB_RE.findall(src))
        and eid not in G20_BASELINE_FOTMOB})
    ok20 = not (g20_stale or g20_fotmob)
    if verbose:
        detail = f"❌ 정본불일치 {g20_stale[:4]} · FotMob침범 {g20_fotmob[:4]} → 수집 스킵 판정을 matches 기준으로 볼 것"
        print(f"G20 event_id 공간 정합: 정본불일치 {len(g20_stale)} · FotMob침범 {len(g20_fotmob)} · "
              f"(baseline {len(G20_BASELINE_STALE) + len(G20_BASELINE_FOTMOB)}경기 제외) "
              f"{'✅' if ok20 else detail}")
    if not ok20:
        fails.append("G20")

    # G21 — ⛔⛔ **중단된 수집이 「최신 회차」로 굳지 않게 한다.** 2026-09-23 신설(사용자 지적
    #   「Midfield Glow Up은 보가르드가 할 수 있는데 적용 가능 0명」 → 「이제 재발하지 않나?」).
    #   무엇이 터졌나: 진화 경로 수집이 ATM 11명에서 끊겼는데 export가 그 회차를 최신으로 채택해
    #   **나머지 42명의 경로가 0건**이 됐다. 화면엔 오류가 아니라 「경로 없음」이라는 그럴듯한 사실로 보인다.
    #   ⇒ export 쿼리를 하나씩 고치는 것으로는 부족하다(같은 부류의 스냅샷 테이블이 여럿이다) —
    #     **최신 회차가 직전 회차보다 크게 쪼그라들면 여기서 막는다.**
    #   ⚠️ 정당하게 줄어드는 경우가 있다(진화 마감·카드 처분). 그래서 **절반 미만**일 때만 실패로 본다.
    #   ⚠️ 회차가 1개뿐이면 비교 대상이 없다 — 통과시킨다(첫 수집을 막으면 안 된다).
    #    ⚠️ `fut_tactic_roles`는 **사람이 RSC 페이지 본문을 읽어** 11칸을 적는다(club-sync §3-3) —
    #       중간에 끊기면 슬롯이 조용히 빠진다. 다른 미감시 표들은 1~37행짜리 단발 수집이라 제외했다.
    #    ⚠️ `player_card_prices`는 2026-09-29에 뺐다 — 시세는 **회차를 나눠 받는 게 정상 동작**이 됐고
    #       (collect_futgg_prices.py 기본 = 예산 한 번), export가 카드별 최신을 읽어 부분 회차가 화면을 비우지 않는다.
    #       남겨 두면 부분 회차마다 이 게이트가 export·ship을 막는다(「항상 막힌다」의 한 원인이었다).
    #    ⚠️ `futgg_chem_signals`도 2026-10-20에 같은 이유로 뺐다 — 케미 신호 수집이 예산 30장 증분이 됐고
    #       (collect_futgg_chem.py 기본 · 전수는 --all) export가 카드별 최신 관측을 읽는다.
    G21_TABLES = ["player_evolutions", "fc_evolutions", "fc_evolution_eligibility",
                  "fc_objective_tasks",
                  "fut_tactic_roles"]
    # ⛔ 1회성 예외 — 정당한 감소만, 사유와 함께. 새 줄을 늘리기 전에 수집이 끊긴 게 아닌지 먼저 본다.
    #   player_evolutions 10-19=2302(724 base) → 10-20=97(27 base): 10-19 사용자 지시로 진화 수집을
    #   「조건 통과 빌라 카드」로 좁힌 뒤 첫 전체 회차(대상 28명 · 조회 실패 0). 10-21부터는 10-20과 비교된다.
    G21_EXEMPT = {("player_evolutions", "2026-10-19", "2026-10-20")}
    g21_bad = []
    for t in G21_TABLES:
        try:
            if t == "player_evolutions":
                # ⭐ 「바뀐 행만 저장」(migration 099) — 회차별 행 수가 아니라 **그 회차에 관측된 행 수**로 센다
                #    (pulled ≤ 회차 ≤ last_seen). 안 그러면 변화 없는 회차가 0행처럼 보여 매번 막힌다.
                days = [d for (d,) in con.execute(f"SELECT DISTINCT last_seen FROM {t} "
                                                  "ORDER BY last_seen DESC LIMIT 2")]
                hist = [(d, con.execute(f"SELECT COUNT(*) FROM {t} WHERE ? BETWEEN pulled AND last_seen",
                                        (d,)).fetchone()[0]) for d in days]
            else:
                hist = con.execute(f"SELECT pulled, COUNT(*) FROM {t} GROUP BY pulled "
                                   "ORDER BY pulled DESC LIMIT 2").fetchall()
        except sqlite3.OperationalError:
            continue                      # 아직 없는 표는 건너뛴다
        if len(hist) < 2:
            continue
        (p_now, n_now), (p_prev, n_prev) = hist
        if (t, p_prev, p_now) in G21_EXEMPT:
            continue
        if n_prev and n_now * 2 < n_prev:
            g21_bad.append(f"{t} {p_prev}={n_prev} → {p_now}={n_now}")
    # ⭐ 2026-10-22 확장 — **현행 게임 버전의 선수 카드 축이 출시 후 한 번도 재수집되지 않으면 막는다.**
    #    왜: FC27 `player_game_stats`가 전부 09-10(출시 전 공개판)이었고 PlayStyle 24/122·Role+ 0/122였다(FC27 구현 검토 §2.1).
    #    출시 후 fut.gg 라이브판은 키·몸무게·PlayStyle 이름까지 달랐다(38건 충돌). 수집 보류 팀(CHE·LIV·ATM · 10-20 사용자 결정)은 제외.
    try:
        from core.game_version import current as _gv_current  # noqa: E402
        gv_now = _gv_current(con)
        rel = con.execute("SELECT released FROM game_versions WHERE code=?", (gv_now,)).fetchone()
        G21_CARD_TEAMS = ["AVL"]              # 수집 보류 해제 시 여기에 팀을 더한다(HANDOFF 「수집 범위」)
        if rel and rel[0]:
            for tc in G21_CARD_TEAMS:
                fresh = con.execute("""SELECT COUNT(*) FROM player_game_stats g
                                       JOIN squad_entries se ON se.player_id=g.player_id
                                       JOIN regimes r ON r.id=se.regime_id
                                       WHERE r.team_code=? AND g.game_version=? AND g.roster_date>=?""",
                                    (tc, gv_now, rel[0])).fetchone()[0]
                if not fresh:
                    g21_bad.append(f"player_game_stats {gv_now} {tc}: 출시({rel[0]}) 후 스냅샷 0행 → "
                                   f"collect_futgg_history.py --team {tc} --games {gv_now[2:]} --roster-date <오늘>")
    except Exception as _e:                       # noqa: BLE001  game_version 모듈·표가 없으면 건너뛴다
        pass
    # ⭐ 2026-10-22 확장 ② — **경기 수집 회차마다 범위가 달라지지 않게 한다**(경기 데이터 결손 검토 §0·§5 #4).
    #    실물: FotMob 경기별 선수 스탯(상대 박스 터치·라인 브레이킹)은 브라이튼전 1경기, WS 보유 x는 브뤼허전 1경기뿐이었다 —
    #    같은 제공사 같은 호출인데 런북에 「필수」가 없어 회차마다 빠졌다. 이제 AVL 공식전(report_date ≥ 2026-10-14)의 45분+ 선수행에
    #    ⑴ SofaScore 확장 키(core.sofascore.STAT_FIELDS_EXT 중 대표 3) ⑵ FotMob 경기별 키(touches_opp_box 등) ⑶ WS 이벤트 JSON 파일
    #    (`reports/match-watch/data/*-ws-<matchId>.json`) ⑷ WS 수신 귀속 키(recv_* · report_date ≥ 2026-10-17)가 없으면 막는다.
    #    보류 팀(CHE·LIV·ATM)은 G21_CARD_TEAMS와 같은 목록으로 제외. 소급: scripts/backfill_ss_stats.py · load_fotmob_match.py · load_ws_player_extras.py.
    try:
        import glob as _glob21
        G21_MATCH_TEAMS = ["AVL"]
        G21_SS_KEYS = ["long_att", "carries_ss", "aerials_won"]          # STAT_FIELDS_EXT 대표(롱볼·실측 운반·공중)
        G21_FM_KEYS = ["fm_match_id"]                                   # GK는 Attack 절이 없어 touches_opp_box가 비는 게 정상
        G21_RECV_KEYS = ["recv_n", "recv_x_mean", "recv_deep_n", "recv_prog_n", "recv_through_n"]
        for tc in G21_MATCH_TEAMS:
            for mid, date, opp, rdate, path in con.execute(
                    """SELECT m.id, m.date, m.opponent, r.report_date, r.report_path FROM matches m
                       JOIN match_reports r ON r.match_id=m.id
                       WHERE m.team_code=? AND r.report_date>='2026-10-14' AND m.competition NOT LIKE '%Friendly%'""", (tc,)):
                def _missing(keys):
                    return con.execute(
                        "SELECT COUNT(*) FROM player_matches pm WHERE pm.match_id=? AND pm.minutes>=45 AND ("
                        + " OR ".join(f"json_extract(pm.stats_json,'$.{k}') IS NULL" for k in keys) + ")", (mid,)).fetchone()[0]
                n_ss, n_fm = _missing(G21_SS_KEYS), _missing(G21_FM_KEYS)
                if n_ss:
                    g21_bad.append(f"#{mid} {date} {opp}: SofaScore 확장 키 결손 {n_ss}행 → backfill_ss_stats.py --match {mid}")
                if n_fm:
                    g21_bad.append(f"#{mid} {date} {opp}: FotMob 경기별 키 결손 {n_fm}행 → load_fotmob_match.py --resolve")
                ws_files = _glob21.glob(str(ROOT / "reports" / "match-watch" / "data" / f"{date}-{tc.lower()}-ws-*.json"))
                # WS JSON 보존 규칙은 10-22에 생겼고 앱 브라우저로만 받을 수 있다(headless는 Cloudflare) — 10-17 이후 경기부터 요구.
                #   #119 페네르바흐체(2029163)는 미보존 상태로 남아 있다(HANDOFF 열린 결손).
                if rdate < "2026-10-17":
                    continue
                if not ws_files:
                    g21_bad.append(f"#{mid} {date} {opp}: WS 이벤트 JSON 미보존 → reports/match-watch/data/{date}-{tc.lower()}-ws-<matchId>.json(앱 브라우저)")
                else:
                    n_rv = _missing(G21_RECV_KEYS)
                    if n_rv:
                        g21_bad.append(f"#{mid} {date} {opp}: WS 수신 귀속 키(recv_*) 결손 {n_rv}행 → load_ws_player_extras.py")
    except Exception as _e:                       # noqa: BLE001  표·컬럼이 없으면 건너뛴다(첫 수집을 막지 않는다)
        pass
    ok21 = not g21_bad
    if verbose:
        detail = ("❌ " + " · ".join(g21_bad[:3])
                  + " → 그 회차 수집이 중단됐을 수 있다. 다시 완주시키거나, "
                    "정말 줄어든 것이면 사유를 적고 baseline에 넣을 것")
        print(f"G21 수집 회차 완결성: 최신 회차가 직전의 절반 미만인 표 {len(g21_bad)} "
              f"· (감시 {len(G21_TABLES)}표) {'✅' if ok21 else detail}")
    if not ok21:
        fails.append("G21")

    # G22 — ⛔⛔ **화면 코드의 정적 검사.** 2026-09-23 신설(사용자 지시 「코드레벨이나 스크립트로
    #   수행할 수 있는 것들은 전환해줘 — 더 이상 반복적인 실수가 일어나지 않고 토큰도 줄이도록」).
    #   여기 모은 셋은 전부 **docs/70에 적어 뒀는데도 다시 터진** 것들이다. 주석·런북은 읽어야 지켜지고,
    #   읽는 것은 사람(세션)이라 확률이 1이 아니다. ⇒ 읽지 않아도 막히게 한다.
    g22 = []
    site = root / "site"

    # ⑴ 템플릿 리터럴 안 주석의 백틱 — 2026-09-21 두 번, 09-22 한 번. **세 번 재발.**
    #    검사기(`check_css_literals.py`)는 진작 있었는데 **아무도 부르지 않아** 매번 손으로 돌렸다.
    try:
        sys.path.insert(0, str(root / "scripts"))
        import check_css_literals as _ccl
        bad_css = _ccl.scan() if hasattr(_ccl, "scan") else []
    except Exception as e:                       # 검사기 자체가 깨졌으면 그것도 실패다
        bad_css = [f"검사기 오류: {e}"]
    if bad_css:
        g22.append(f"CSS 리터럴 백틱 {len(bad_css)}건")

    # ⑵ **공용 규칙을 화면이 다시 짜는 것.** 2026-09-22 실측: 진화 소진·프리미엄 판정이
    #    `evolutions.html` 안의 지역 함수라 `player.html`이 그 규칙을 모른 채 **74건**을 추천했다.
    #    ⇒ 규칙의 지문(fingerprint)이 정본 모듈 밖에서 나오면 실패. 규칙이 필요하면 모듈을 import한다.
    RULE_FINGERPRINTS = {
        "Premium Season Pass": "site/assets/evorules.js",   # 프리미엄 판정
        "repeatabilityCount": "scripts/",                   # 반복 횟수 해석(수집기 전용)
    }
    for token, owner in RULE_FINGERPRINTS.items():
        for f in sorted(site.glob("*.html")) + sorted((site / "assets").glob("*.js")):
            rel = f.relative_to(root).as_posix()
            if rel.startswith(owner) or owner.startswith(rel):
                continue
            if token in f.read_text():
                g22.append(f"{rel}: 「{token}」 규칙을 {owner} 밖에서 다시 짠다")

    # ⑵-2 **적재 후 어휘를 화면이 그대로 쓰지 않는다.** 2026-09-27 실증:
    #    `collect_ggclub.py`가 EA의 `FIELD`/`SUBSTITUTE`를 **`XI`/`BENCH`로 바꿔** 적재하는데
    #    화면 네 곳 중 **케미스트리 탭만 옛 이름**을 써서 「지금 쓰는 스쿼드」가 **항상 빈 배열**이었다.
    #    ⇒ 그 자리에 「보유 최적」 제안만 남아 **본머스 케파가 빌라 GK로** 보였다(사용자 지적).
    #    ⛔ 증상이 고약하다 — 에러가 없고 **다른 그럴듯한 화면**이 나온다.
    STALE_VOCAB = {"'FIELD'": "squad_slots.grp는 'XI'다", "'SUBSTITUTE'": "squad_slots.grp는 'BENCH'다"}
    for f in sorted(site.glob("*.html")) + sorted((site / "assets").glob("*.js")):
        txt = f.read_text()
        for tok, why in STALE_VOCAB.items():
            if tok in txt:
                g22.append(f"{f.relative_to(root).as_posix()}: 적재 전 어휘 {tok} — {why}")

    # ⑵-2b ⛔ **화면이 커널 버전을 문자열로 박지 않는다.** 2026-10-22 실증(구현 검토 §1.4): 처방은 FC27인데
    #    squad/compare/heatmap/game/evolutions 다섯 화면이 `loadKernels('FC26')`을 박아 두고 있었다 — 값이 같아 보여
    #    아무도 몰랐다(core/game_version.py 머리말이 금지한 바로 그 형태). ⇒ 현행 버전은 `currentGameVersion()`(data.js ·
    #    index.json의 game_versions.released)에서 받는다. 특정 버전을 일부러 가리키는 호출은 `loadKernels(gv)` 변수로.
    #    규칙: **현행이 아닌 버전** 리터럴은 위반 — 단 같은 파일이 현행 버전 리터럴도 부르면 「버전 비교」(player.html K26↔K27)라 허용.
    #    버전이 바뀌면(FC28) 옛 리터럴이 저절로 위반이 된다 — 그게 이 검사의 목적이다.
    from core.game_version import current as _cur22
    _gv22 = _cur22(con)
    for f in sorted(site.glob("*.html")) + sorted((site / "assets").glob("*.js")):
        if f.name == "data.js":
            continue
        _lits = set(re.findall(r"loadKernels\(\s*'(FC\d\d)'\s*\)", f.read_text()))
        _stale = sorted(_lits - {_gv22})
        if _stale and _gv22 not in _lits:
            g22.append(f"{f.relative_to(root).as_posix()}: loadKernels('{_stale[0]}') — 현행({_gv22}) 아닌 버전 리터럴. "
                       f"currentGameVersion()/loadCurrentKernels()를 쓸 것(버전 비교면 현행 리터럴을 함께)")

    # ⑵-3 **「현재 스탯」을 인쇄 카드에서 읽지 않는다.** 2026-09-27 실증(사용자 지적):
    #    역할 적합·케미 스타일 추천이 **다섯 곳 모두** `p.attrs`(카드에 인쇄된 값)를 먹고 있었다.
    #    마조는 진화로 80이 됐는데 **인쇄 65 스탯으로 추천**을 받았다.
    #    ⇒ 고르는 규칙은 `nowAttrs()` 하나다(EA 실측 우선 · 없으면 인쇄값). 직접 전달을 막는다.
    for f in sorted(site.glob("*.html")) + sorted((site / "assets").glob("*.js")):
        for m in re.finditer(r"\b(styleRank|bestRoleFor|roleFit)\(\s*([A-Za-z_$][\w$]*)\.attrs\b", f.read_text()):
            g22.append(f"{f.relative_to(root).as_posix()}: {m.group(1)}({m.group(2)}.attrs …) — 인쇄 카드 스탯이다. nowAttrs()를 쓸 것")
    # ⑵-3b **「지금 걸린 진화」를 화면이 각자 판정하지 않는다.** 2026-10-24(migration 123 진화 제거):
    #    `!l.is_void`로 세던 곳이 다섯 군데였고, 제거(removed_at)를 넣자 다섯 곳을 다 고쳐야 했다.
    #    ⇒ 판정은 evorules.js `activeLog`(카드) · `logState`(표시) 하나다. 소진은 evoRules가 센다.
    for f in sorted(site.glob("*.html")) + sorted((site / "assets").glob("*.js")):
        if f.name == "evorules.js":
            continue
        if re.search(r"!\s*\w+\.is_void\b", f.read_text()):
            g22.append(f"{f.relative_to(root).as_posix()}: `!x.is_void`로 진화를 직접 거른다 — evorules.js activeLog()를 쓸 것(제거 진화가 빠진다)")

    # ⑵-4 ⛔⛔ **화면 스크립트의 문법을 실제로 검사한다.** 2026-09-27 신설
    #    백틱 사고는 docs/70의 대표 반복 사고인데 **오늘 또 났다** — 템플릿 리터럴을 닫는 백틱을
    #    빠뜨려 `renderNow()`가 통째로 죽었고, `nowtac` 영역이 **빈 채로** 배포될 뻔했다.
    #    ⛔ 증상이 고약하다 — export도 게이트도 통과하고 **화면 한 구역만 조용히 사라진다**.
    #    ⇒ `node --check`로 **진짜 파서**에게 물어본다. 사람의 눈·주석으로 막지 않는다.
    #    ⚠️ node가 없으면 **검사를 건너뛰되 그 사실을 남긴다**(조용히 통과시키지 않는다).
    import shutil as _sh
    import subprocess as _sp2
    import tempfile as _tf2
    if not _sh.which("node"):
        g22.append("node가 없어 화면 스크립트 문법 검사를 못 했다 — 설치하거나 사유를 적을 것")
    else:
        targets = []
        for f in sorted(site.glob("*.html")):
            for m in re.findall(r'<script type="module">(.*?)</script>', f.read_text(), re.S):
                targets.append((f, m))
        for f in sorted((site / "assets").glob("*.js")):
            targets.append((f, f.read_text()))
        for f, code in targets:
            with _tf2.NamedTemporaryFile("w", suffix=".mjs", delete=False) as fh:
                fh.write(code); tmp = fh.name
            r = _sp2.run(["node", "--check", tmp], capture_output=True, text=True)
            Path(tmp).unlink(missing_ok=True)
            if r.returncode != 0:
                first = (r.stderr or "").strip().splitlines()
                msg = next((x for x in first if "Error" in x), first[0] if first else "?")
                g22.append(f"{f.relative_to(root).as_posix()}: 문법 오류 — {msg.strip()[:90]}")

    # ⑶ `observations.id` 하드코딩 — 동시 세션과 충돌한다(docs/70). 쓰기 스크립트에서만 잡는다.
    #    ⚠️ `test_*.py`는 **결함을 합성 주입해 게이트가 잡는지 보는** 스크립트다 — 고정 id가 목적이라 뺀다.
    obs_hard = [f.relative_to(root).as_posix()
                for f in sorted((root / "scripts").glob("*.py"))
                if not f.name.startswith("test_")
                and re.search(r"INSERT INTO observations[^;]*VALUES\s*\(\s*\d+", f.read_text(), re.I | re.S)]
    if obs_hard:
        g22.append(f"observations.id 하드코딩: {', '.join(obs_hard)}")

    # ⑷ **fut.gg 속성 이름표를 복제하지 않는다.** 2026-09-23 실증: 같은 표가 네 파일에 있었고
    #    **한 곳만** `attributeFreeKickAccuracy`(오타 · 실제는 `attributeFkAccuracy`)라
    #    GG Club 수집만 「프리킥 정확도」를 100% 흘렸다 → 6대 스탯 PAS가 89명 전원에서 2~4 낮았다.
    #    ⇒ 정본은 `core/futgg_attrs.py` 하나다. 다른 파일에 표를 다시 적으면 여기서 막는다.
    #    ⚠️ 검사기 자신은 제외한다 — 설명 문구에 필드명을 적어야 해서 스스로를 잡는다.
    for f in sorted((root / "scripts").glob("*.py")):
        if f.name == "gates.py":
            continue
        txt = f.read_text()
        if "attributeAcceleration" in txt and "attributeSprintSpeed" in txt:
            g22.append(f"{f.relative_to(root).as_posix()}: fut.gg 속성 표를 다시 적었다 "
                       f"— core/futgg_attrs.py 를 import 할 것")

    ok22 = not g22
    if verbose:
        print(f"G22 화면 코드 정적 검사: 위반 {len(g22)} "
              + ("✅" if ok22 else "❌ " + " · ".join(g22[:3])))
    if not ok22:
        fails.append("G22")

    # G23 — ⛔⛔ **수집 결손이 늘어나면 막는다.** 2026-09-23 신설(사용자 지시 「또 같은 패턴이면
    #   재발하지 않도록 수정해」). 하루에 **세 번** 같은 부류가 터졌다:
    #     ⑴ 「프리킥 정확도」가 GG Club 수집에서 100% 빠졌다(필드명 오타) → PAS가 89명 전원 2~4 낮았다.
    #     ⑵ 진화 경로가 부분 수집으로 42명 사라졌다(G21이 막게 됐다).
    #     ⑶ 카드의 league·club이 40장 비어 보가르드가 **리그·팀 필터에서 사라졌다**(목록 API 미응답).
    #   공통점: **소스는 주는데 우리가 흘렸고, 화면에는 「없음」으로 그럴듯하게 나타났다.**
    #   ⇒ 필수 필드의 결손 **건수**를 매번 세고, **baseline보다 늘면 실패**한다.
    #   ⚠️ 0을 요구하지 않는다 — 관리 4팀 밖 카드처럼 정당한 결손이 있다. 늘어나는 것만 잡는다.
    #   ⚠️ baseline을 올릴 때는 **왜 늘었는지 사유를 여기 적는다** — 조용히 올리면 게이트가 무의미해진다.
    G23_BASE = {                                   # (표, 필드): 허용 결손 수 (2026-09-23 실측 기준)
        ("player_card_items", "league"): 11,       # 여성/하위리그 카드 일부 — 상세 API에도 없다
        ("player_card_items", "club"): 4,
        ("player_card_items", "nation"): 11,
        ("game_system_changes", "title"): 0,       # 2026-11-04 migration 130 — 시스템 분석 화면 한 줄 제목(새 행은 제목과 함께 넣는다)
    }
    g23 = []
    for (tbl, col), base in G23_BASE.items():
        try:
            n = con.execute(f"SELECT COUNT(*) FROM {tbl} WHERE game_version='FC27' AND {col} IS NULL").fetchone()[0]
        except sqlite3.OperationalError:
            continue
        if n > base:
            g23.append(f"{tbl}.{col} {n} > 기준 {base}")
    # 29속성 — GG Club이 한 필드라도 흘리면 6대 스탯이 조용히 틀어진다(⑴의 재발 감시).
    try:
        thin = con.execute("""SELECT COUNT(*) FROM fut_club_players
                               WHERE status='owned' AND current_attrs IS NOT NULL
                                 AND current_attrs NOT LIKE '%프리킥 정확도%'""").fetchone()[0]
        if thin:
            g23.append(f"fut_club_players.current_attrs 프리킥 결손 {thin}명 (fut.gg 필드명 확인)")
    except sqlite3.OperationalError:
        pass
    # ⭐ 2026-10-22 확장 — 스코어 국면 분(phase_lead/level/trail)이 **공식전**에 빠지면 막는다.
    #    왜: 회차마다 세션 JS로 따로 넣다가 09-12·10-15 수집이 빠뜨려 공식전 5경기(08-31·09-08·09-19·10-10·10-14)가
    #    0행이었고 @lead/@trail 분리 집계 표본이 반토막 났다(FC27 구현 검토 §2.1). 이제 core.phase_minutes가 단일 정본이고
    #    load_sofascore_json.py가 수집 시 채우며, 결손은 scripts/backfill_phase_minutes.py로 보충한다. 친선전·v1 승계(08-12 전)는 제외.
    try:
        n_ph = con.execute("""SELECT COUNT(*) FROM player_matches pm JOIN matches m ON m.id=pm.match_id
                               WHERE m.date >= '2026-08-12' AND m.competition NOT LIKE '%Friendly%'
                                 AND pm.minutes IS NOT NULL
                                 AND json_extract(pm.stats_json,'$.phase_lead') IS NULL""").fetchone()[0]
        if n_ph:
            g23.append(f"player_matches 공식전 국면 분(phase_*) 결손 {n_ph}행 → scripts/backfill_phase_minutes.py")
    except sqlite3.OperationalError:
        pass
    ok23 = not g23
    if verbose:
        print(f"G23 수집 필드 결손: 기준 초과 {len(g23)} "
              + ("✅" if ok23 else "❌ " + " · ".join(g23[:3]) + " → 수집기가 흘리는지 원본 응답을 직접 확인할 것"))
    if not ok23:
        fails.append("G23")

    # G24 — ⛔⛔ **정본 포메이션이 모호하거나, 그 포메이션에 빈 칸이 있으면 막는다.** 2026-09-25 신설
    #   (사용자 지시 「정본 표시를 DB에 두고 통일」 · migration 063).
    #   왜: 화면 7곳이 포메이션을 **배열 순서**로 골라서, ATM은 실측 정본(4-1-4-1)이 아닌 3-4-2-1이
    #   그려졌고 **LAM·RAM 후보 0명 + FB 5명·DM 4명이 통째로 사라졌다**. 조용히 사라져 아무도 몰랐다.
    #   ⇒ 세 가지를 막는다:
    #     ⑴ regime당 정본 포메이션이 **정확히 1개**인가(0개면 화면이 옛 폴백으로 되돌아간다)
    #     ⑵ 정본 슬롯 11칸에 **후보 0명인 칸**이 있는가(있으면 그 자리는 화면에서 비어 보인다)
    #     ⑶ `squad_entries.slot_type`이 정본 포메이션의 어느 슬롯과도 안 맞아 **선수가 사라지는가**
    #   ⭐ 2026-09-25 CHE 7행을 정리해(migration 064) **기준선이 0이 됐다** — 이제 한 건만 생겨도 막힌다.
    #      ⛔ 여기에 숫자를 다시 올려 통과시키지 말 것. 새로 걸리면 그 선수의 자리를 정하는 게 답이다.
    G24_LOST_BASE = {}                  # 팀별 허용치. 비어 있음 = 0건만 허용
    g24, g24_note = [], []
    try:
        for rid, code in con.execute("SELECT id, team_code FROM regimes"):
            n = con.execute("SELECT COUNT(DISTINCT formation) FROM slots WHERE regime_id=? AND is_canon=1",
                            (rid,)).fetchone()[0]
            if n != 1:
                g24.append(f"{code} 정본 포메이션 {n}개(1이어야 한다)")
                continue
            empty = [r[0] for r in con.execute(
                """SELECT sl.pos FROM slots sl WHERE sl.regime_id=? AND sl.is_canon=1
                    AND NOT EXISTS (SELECT 1 FROM squad_entries se
                                     WHERE se.regime_id=sl.regime_id AND se.slot_type=sl.slot_type
                                       AND (se.pos_only IS NULL OR se.pos_only=sl.pos))""", (rid,))]
            if empty:
                g24.append(f"{code} 후보 0명 슬롯 {','.join(empty)}")
            lost = con.execute(
                """SELECT COUNT(DISTINCT se.player_id) FROM squad_entries se
                    WHERE se.regime_id=? AND se.slot_type NOT IN
                          (SELECT slot_type FROM slots WHERE regime_id=se.regime_id AND is_canon=1)""",
                (rid,)).fetchone()[0]
            # ⚠️ ⑶은 **기준선 초과만** 막는다(G23과 같은 방식). 지금 있는 것은 해소하려면
            #    「이 선수가 이 포메이션의 어느 자리냐」를 정해야 하는데 그건 사람 판단이다.
            #    ⇒ 값을 적어 두고 **늘어나는 것만** 막는다. 건수는 매 회차 눈에 띄게 찍는다.
            # ⑷ ⛔ **정본 포메이션에 없는 자리로 묶인 행**(pos_only) — 후보에서 조용히 빠진다(2026-10-04 · 같은 날 두 번:
            #    ATM 4-1-4-1→4-4-2 전환 뒤 ST 4명(pos_only=ST)·DM 4명(pos_only=CDM)이 LST·LDM 후보에서 사라졌다 · 불변규칙 13 ③).
            orphan = [r[0] for r in con.execute(
                """SELECT p.name FROM squad_entries se JOIN players p ON p.id=se.player_id
                    WHERE se.regime_id=? AND se.pos_only IS NOT NULL
                      AND se.pos_only NOT IN (SELECT pos FROM slots WHERE regime_id=se.regime_id AND is_canon=1)""", (rid,))]
            if orphan:
                g24.append(f"{code} 정본에 없는 자리(pos_only)에 묶여 후보에서 빠지는 행 {len(orphan)}: {', '.join(orphan[:5])}")
            # ⑸ ⛔ **정본 표시 포메이션 = 현행 버전 시즌 정본(optimal) 포메이션**(2026-11-04 · migration 131 · 사용자 「첼시 팀전술은 여전히 3421인데?」).
            #    정본 포메이션이 두 곳(slots.is_canon · team_tactic_setups optimal)에 있어, CHE optimal을 4-2-3-1로 바꾼 뒤에도
            #    is_canon이 3-4-2-1에 남아 팀 전술 화면이 두 포메이션을 섞어 그렸다. optimal 행이 있는 팀만 본다.
            opt = con.execute(
                """SELECT t.formation FROM team_tactic_setups t
                    WHERE t.regime_id=? AND t.kind='optimal'
                      AND t.game_version=(SELECT code FROM game_versions WHERE released<=date('now') ORDER BY released DESC LIMIT 1)
                    ORDER BY t.id DESC LIMIT 1""", (rid,)).fetchone()
            canon_f = con.execute("SELECT formation FROM slots WHERE regime_id=? AND is_canon=1 LIMIT 1", (rid,)).fetchone()
            if opt and canon_f and opt[0] != canon_f[0]:
                g24.append(f"{code} 정본 표시 포메이션 {canon_f[0]} ≠ 시즌 정본(optimal) {opt[0]} — slots.is_canon을 옮길 것")
            base = G24_LOST_BASE.get(code, 0)
            if lost > base:
                g24.append(f"{code} 정본에 없는 slot_type이라 화면에서 사라지는 선수 {lost}명(기준 {base})")
            elif lost:
                g24_note.append(f"{code} {lost}명 숨김(기준선 내)")
    except sqlite3.OperationalError as e:
        g24.append(f"조회 실패({e}) — migration 063이 적용됐는지 확인")
    ok24 = not g24
    if verbose:
        print(f"G24 정본 포메이션 정합: 문제 {len(g24)} "
              + ("✅" if ok24 else "❌ " + " · ".join(g24[:4]))
              + (f" · ⚠️ {' · '.join(g24_note)}" if g24_note else ""))
    if not ok24:
        fails.append("G24")

    # G25 — ⛔⛔ **「현재 카드」 두 벌이 갈리면 막는다.** 2026-09-26 신설
    #   `fut_club_players`에는 같은 사실이 두 벌 있다: `current_six`(6대)와 `current_attrs`(29속성).
    #   ⑴ 실증(마조 빛나는 스트라이커): `evolve`가 six만 올리고 attrs를 안 올려서, 화면이
    #      before를 six에서 after를 attrs에서 가져와 **진화 기록에 스탯이 내려가 있었다**
    #      (PAC 75→70). 조용히 틀린 값이라 화면만 봐선 알 수 없었다.
    #   ⑵ `evolve`·`complete`는 고쳤지만(081·082) **다음에 쓰는 사람이 또 한 벌만 올릴 수 있다.**
    #      ⇒ 개별 명령이 아니라 **원장 상태 자체**를 본다. 누가 쓰든 갈리면 커밋이 막힌다.
    #   ⚠️⚠️ **허용 오차를 처음엔 2로 뒀는데 그 근거가 틀렸다**(2026-09-26 당일 정정).
    #      「EA와 우리 구성식의 반올림 차이」라고 적었지만, 실제로는 **우리 두 구현이 갈린 것**이었다 —
    #      `core/futgg_attrs.face_of`만 파이썬 `round()`(은행가 반올림)를 써서 JS의 `floor(v+0.501)`과
    #      1씩 어긋났고(20명), 대조해 보니 **JS 쪽이 EA와 일치**했다. 즉 게이트의 느슨한 기준이
    #      **자기 버그를 덮고 있었다.** ⇒ 파이썬을 JS에 맞추고 기준을 1로 조인다.
    #   ⛔ **남은 차이는 기준을 늘려 덮지 않는다** — 아래 `G25_KNOWN`에 사유와 함께 이름을 적는다.
    #      값이 달라지면 게이트가 다시 운다(조용히 넘어가지 않는다).
    G25_TOL = 1
    #   스즈키 GK SPD: 원장(EA GG Club) 58 ↔ 우리 계산 56. **2026-09-26 조사로 사유가 밝혀졌다.**
    #     ⑴ 구성식은 **옳다** — 보유 GK 20명 중 **19명이 정확히 일치**한다(0.6/0.4 · floor(v+0.501)).
    #     ⑵ 케미 스타일도 아니다 — EA가 준 six는 **부스트가 안 들어간** 값이다
    #        (Shield를 얹으면 KIC 76→82여야 하는데 EA도 76이다).
    #     ⑶ **fut.gg 카드 정의는 56**이다(`player_card_items.def` = GK SPD). 즉 fut.gg ↔ GG Club API가
    #        **이 카드 한 장에서만** 갈린다 — 우리 계산은 fut.gg와 일치한다.
    #   ⇒ 구성식을 건드리지 않는다(19/20이 반증이다). 한 장짜리 출처 충돌로 기록하고 다음 싱크에 다시 본다.
    #   ⛔ 다른 칸으로 번지면 게이트가 잡는다.
    #   에밀리 램지 GK SPD(2026-10-02 · 둘째 사례): 원장(EA) 39 ↔ 우리 계산 41. EA 응답 **안에서** 갈린다 —
    #     같은 응답이 가속 46·질주 33을 주는데 `gkFaceSpeed`는 39다(0.6/0.4면 41). 보유 GK 26명 중 24명은 ±1 일치.
    #     ⚠️ 이 카드는 Trust the Keeper **진행 중**(1/2 · 1단계에 가속 +10)이다 — EA가 진행 중 카드의 face를
    #        늦게 갱신하는지는 미확인(근거 없음). 2단계 완주 뒤 싱크에서 다시 본다.
    #   ⚠️ GK SPD 출처 충돌이 **두 번째**다(불변규칙 13) — 구조 해법은 EA의 GK SPD 산정 규칙을 알아야 해서 보류.
    #   ⭐ 같은 날 완주(사용자 보고) → 현재 카드를 완주 계산값으로 닫아 예외에서 뺐다. 다음 EA 싱크가 39로 다시 주면 여기서 다시 운다.
    G25_KNOWN = {("Suzuki", "SPD")}
    g25 = []
    try:
        import json as _json
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from core.futgg_attrs import face_of as _face
        # ⚠️ 이 파일의 커서는 row_factory가 없어 **튜플**을 준다 — dict로 바꿔 넘긴다.
        frows = [dict(abbr=a, attr=t, weight=w, is_gk=g)
                 for a, t, w, g in con.execute("SELECT abbr, attr, weight, is_gk FROM fc_face_stats")]
        # ⛔⛔ **GK 여부는 `current_six`의 키로 판정한다**(2026-09-27 정정).
        #    종전엔 `player_card_items.positions`를 봤는데 **새로 들어온 카드는 그 표에 없어서**
        #    GK를 필드로 계산했다(테어 슈테겐). 더 나쁜 건 그 반대 경우다 —
        #    six가 GK 키인데 필드로 계산하면 **겹치는 칸이 0이라 게이트가 조용히 통과한다**(사각).
        #    ⇒ 대조하는 값 자체(`current_six`)에서 판정하면 어느 쪽도 빠져나갈 수 없다.
        _GK6 = {"DIV", "HAN", "KIC", "REF", "SPD", "POS"}
        for cid, nm, attrs, six_s in con.execute("""SELECT c.id, c.name, c.current_attrs, c.current_six
                                  FROM fut_club_players c
                                 WHERE c.status='owned' AND c.current_attrs IS NOT NULL
                                   AND c.current_six IS NOT NULL"""):
            six = _json.loads(six_s)
            calc = _face(_json.loads(attrs), frows, is_gk=bool(set(six) & _GK6))
            # ⛔ 겹치는 칸이 하나도 없으면 **통과가 아니라 결함**이다(키 체계가 어긋났다는 뜻).
            if not (set(six) & set(calc)):
                g25.append(f"{nm}(id {cid}) 6대 키가 계산과 겹치지 않는다: 원장 {sorted(six)} ↔ 계산 {sorted(calc)}")
                continue
            off = {k: (six[k], calc[k]) for k in six
                   if calc.get(k) is not None and abs(six[k] - calc[k]) > G25_TOL
                   and (nm, k) not in G25_KNOWN}
            if off:
                g25.append(f"{nm}(id {cid}) {off}")
    except Exception as e:                                   # noqa: BLE001
        g25.append(f"조회 실패({e}) — migration 082·core/futgg_attrs.py가 있는지 확인")
    ok25 = not g25
    if verbose:
        print(f"G25 현재 카드 6대↔29속성 정합: 어긋남 {len(g25)}명 "
              + ("✅" if ok25 else "❌ " + " · ".join(g25[:3])))
    if not ok25:
        fails.append("G25")

    # G26 — ⛔ **같은 표가 파이썬·JS 두 벌로 있는 곳이 갈리면 막는다.** 2026-09-26 신설
    #   진화 보상의 `attribute_*` → 한글 라벨 표는 `core/futgg_attrs.EVO_ATTR_KR`(서버 계산용)과
    #   `site/assets/clubviz.js ATTR_KR`(화면용)에 **두 벌** 있다. 언어가 달라 import로 합칠 수 없다.
    #   ⛔ 그러면 ③게이트다(불변규칙 13) — 한쪽만 고치는 순간 커밋이 막힌다.
    #   ⚠️ 실증 자산: 같은 종류의 오타 하나(`attributeFreeKickAccuracy`)로 보유 89명의 PAS가 틀어진 적이 있다.
    g26 = []
    try:
        import re as _re
        from core.futgg_attrs import EVO_ATTR_KR as _PY
        _js = (Path(__file__).resolve().parent.parent / "site" / "assets" / "clubviz.js").read_text()
        _blk = _js[_js.index("export const ATTR_KR"):]
        _blk = _blk[:_blk.index("};")]
        _JS = dict(_re.findall(r"(\w+)\s*:\s*'([^']+)'", _blk))
        for k in sorted(set(_PY) | set(_JS)):
            if _PY.get(k) != _JS.get(k):
                g26.append(f"{k}: py={_PY.get(k)!r} js={_JS.get(k)!r}")
        # 6대 스탯 직접 보상 표도 두 벌이다(2026-10-02) — 같은 방식으로 대조한다.
        from core.futgg_attrs import FACE_UPGRADE as _PYF
        _fb = _js[_js.index("export const FACE_UPGRADE"):]
        _fb = _fb[:_fb.index("};")]
        _JSF = dict(_re.findall(r"(\w+)\s*:\s*'([^']+)'", _fb))
        for k in sorted(set(_PYF) | set(_JSF)):
            if _PYF.get(k) != _JSF.get(k):
                g26.append(f"FACE {k}: py={_PYF.get(k)!r} js={_JSF.get(k)!r}")
    except Exception as e:                                   # noqa: BLE001
        g26.append(f"조회 실패({e})")
    ok26 = not g26
    if verbose:
        print(f"G26 속성 라벨표 파이썬↔JS 정합: 어긋남 {len(g26)} "
              + ("✅" if ok26 else "❌ " + " · ".join(g26[:4])))
    if not ok26:
        fails.append("G26")

    # G27 — ⛔⛔ **케미 계산 두 벌을 같은 입력에 돌려 결과를 대조한다.** 2026-09-26 신설
    #   언어가 달라 한 벌로 못 만든다(`core/chem.py` ↔ `site/assets/chem.js`).
    #   ⛔ 그렇다고 주석으로 묶어 두면 ⑤문서 수준이라 또 갈린다 — 실제로 한 번 갈렸고
    #      **화면에만 아이콘·히어로 규칙이 없어 같은 XI에 19점**이 달랐다(2026-09-26 실측).
    #   ⇒ node로 JS 모듈을 **그대로 불러** 파이썬과 대조한다. 한쪽만 고치면 여기서 막힌다.
    #   ⭐ 입력은 실제 보유 카드에서 뽑고, **아이콘·히어로·chem_extra를 일부러 주입**한다 —
    #      지금 보유가 0명인 축이야말로 조용히 갈리는 자리다(그래서 처음에 못 잡았다).
    g27 = []
    try:
        import json as _json
        import random as _rnd
        import subprocess as _sp
        import tempfile as _tf
        from core.chem import CHEM as _CHEM, chem_total as _pychem
        _root = Path(__file__).resolve().parent.parent
        _pl = [dict(club=c, league=lg, nation=na, chem_extra=ce, is_icon=0, is_hero=0)
               for c, lg, na, ce in con.execute(
                   """SELECT i.club, i.league, i.nation, i.chem_extra FROM fut_club_players p
                        JOIN player_card_items i ON i.ea_item_id=p.ea_item_id
                       WHERE p.status='owned'""")]
        if len(_pl) < 11:
            raise RuntimeError(f"보유 카드가 {len(_pl)}장이라 대조 표본을 못 만든다")
        _r = _rnd.Random(27)
        cases = []
        # ⭐ 세 번째 수 = `full_chem` 카드(뛰어난 위치 선정 등 · 2026-12-08) — 보유 0장인 축을 일부러 주입한다.
        for n_icon, n_hero, n_full in [(0, 0, 0), (1, 0, 0), (0, 2, 0), (3, 0, 0), (2, 2, 0), (11, 0, 0),
                                       (0, 0, 1), (0, 0, 3), (1, 1, 2)]:
            for _ in range(6):
                xi = [dict(x) for x in _r.sample(_pl, 11)]
                for k in range(n_icon):
                    xi[k]["is_icon"] = 1
                for k in range(n_icon, min(11, n_icon + n_hero)):
                    xi[k]["is_hero"] = 1
                for k in range(n_icon + n_hero, min(11, n_icon + n_hero + n_full)):
                    xi[k]["full_chem"] = 1
                cases.append(xi)
        # ⚠️ node ESM은 절대 경로가 아니라 **file:// URL**을 요구한다.
        _mod = _json.dumps((_root / "site" / "assets" / "chem.js").as_uri())
        js = "\n".join([
            "import { chemOf } from " + _mod + ";",
            "const { cases, tiers } = JSON.parse(process.argv[2]);",
            "console.log(JSON.stringify(cases.map(xi => chemOf(xi, tiers).total)));",
        ])
        with _tf.NamedTemporaryFile("w", suffix=".mjs", delete=False) as fh:
            fh.write(js)
            _path = fh.name
        out = _sp.run(["node", _path, _json.dumps({"cases": cases, "tiers": _CHEM})],
                      capture_output=True, text=True, cwd=_root)
        Path(_path).unlink(missing_ok=True)
        if out.returncode != 0:
            raise RuntimeError(f"node 실행 실패: {(out.stderr or '')[-300:]}")
        jsv = _json.loads(out.stdout)
        pyv = [_pychem(xi) for xi in cases]
        for k, (a_, b_) in enumerate(zip(pyv, jsv)):
            if a_ != b_:
                n_i = sum(1 for x in cases[k] if x["is_icon"])
                n_h = sum(1 for x in cases[k] if x["is_hero"])
                n_f = sum(1 for x in cases[k] if x.get("full_chem"))
                g27.append(f"case{k}(아이콘 {n_i}·히어로 {n_h}·full_chem {n_f}) py={a_} js={b_}")
    except FileNotFoundError:
        g27.append("node를 찾지 못했다 — 두 구현을 대조할 수 없다(설치하거나 사유를 적을 것)")
    except Exception as e:                                   # noqa: BLE001
        g27.append(f"대조 실패({e})")
    ok27 = not g27
    if verbose:
        print(f"G27 케미 계산 파이썬↔JS 정합: 어긋남 {len(g27)} "
              + ("✅" if ok27 else "❌ " + " · ".join(g27[:3])))
    if not ok27:
        fails.append("G27")

    # G28 — ⛔ **화면이 인용하는 외국어 과제에 한국어 번역이 없으면 막는다.** 2026-09-26 신설
    #   불변규칙 11(외국어 인용은 언제나 번역 병기)은 지금까지 **세션의 기억**에 걸려 있었다 —
    #   런북이 「그 회차에 손으로 채운다」고 적어 뒀을 뿐이라, 읽지 않으면 그냥 안 채워진다(⑤문서 수준).
    #   ⇒ ③게이트로 올린다. 진화 카드가 실제로 띄우는 과제만 본다.
    #   ⭐ **모든 과제를 요구하지 않는다** — 인용하지 않는 문장까지 번역을 강제하면 오탐이 쌓여
    #      게이트가 무시당한다(2026-09-26 확인: 최신 회차 166건 중 참조되는 것은 7건뿐이고 전부 번역돼 있다).
    g28 = []
    try:
        for grp, task in con.execute("""
                WITH cur AS (SELECT * FROM fc_objective_tasks
                              WHERE pulled=(SELECT MAX(pulled) FROM fc_objective_tasks)),
                     evo AS (SELECT DISTINCT unlock_text u FROM fc_evolutions
                              WHERE pulled=(SELECT MAX(pulled) FROM fc_evolutions)
                                AND unlock_text IS NOT NULL AND unlock_text<>''
                                AND unlock_text NOT LIKE 'Unlocked by%')
                SELECT c.group_name, c.task_name FROM evo e JOIN cur c
                       ON (c.task_name=e.u OR c.group_name=e.u)
                 WHERE c.task_text IS NOT NULL AND TRIM(c.task_text)<>''
                   AND (c.task_text_kr IS NULL OR TRIM(c.task_text_kr)='')"""):
            g28.append(f"{grp} / {task}")
    except sqlite3.OperationalError as e:
        g28.append(f"조회 실패({e}) — migration 059가 적용됐는지 확인")
    ok28 = not g28
    if verbose:
        print(f"G28 인용 과제 한국어 병기: 번역 결손 {len(g28)} "
              + ("✅" if ok28 else "❌ " + " · ".join(g28[:4])))
    if not ok28:
        fails.append("G28")

    # G29 — ⛔⛔ **진화 카탈로그의 보상 키가 우리 표에 다 있는가.** 2026-09-26 신설
    #   G26은 파이썬↔JS를 대조하는데, **양쪽이 똑같이 빠지면 못 잡는다.** 실제로 그랬다:
    #   EA가 같은 속성을 `attribute_defensive_awareness`로도 주는데 두 표에 `def_awareness`만 있어
    #   **수비 위치 선정 상승이 통째로 무시**됐다(진화 소개·풀백의 갈림길·미드필드 광채 3종).
    #   증상이 고약하다 — 계산이 **조용히 낮게** 나올 뿐 아무도 오류를 안 낸다.
    #   ⇒ 기준을 우리 표끼리가 아니라 **EA 카탈로그**에 둔다. 새 종류가 생기면 여기서 막힌다.
    #   ⚠️ (2026-09-26 당시 · 아래 10-02로 대체) `face_passing`/`face_defending`은 **6대 스탯을 직접 올리는 보상**이라 29속성 모델로
    #      표현할 수 없다. 지금은 `Midfield Polish [SP+ 1]` 한 종만 쓰고 프리미엄 미구매라 영향이 없다.
    #      ⛔ 덮지 않고 아래에 이름으로 적어 둔다 — 다른 진화로 번지면 이 목록을 갱신하며 다시 판단한다.
    #   ⭐ 2026-10-02: 6대 스탯 직접 보상이 세 진화로 번져(Midfield Polish·Trust the Keeper·Frontline Flair)
    #      `core/futgg_attrs.FACE_UPGRADE`로 **계산에 넣었다** — 면제 목록은 비웠다. 새 face 키는 여기서 막힌다.
    G29_KNOWN = set()
    g29 = []
    try:
        import json as _json
        from core.futgg_attrs import EVO_ATTR_KR as _K, NON_ATTR_OK as _OK, FACE_UPGRADE as _FU
        seen = set()
        # ⭐ 2026-10-18: 스타 퍼포머 전용(요구조건 Rarity=Star Performer)은 화면이 통째로 뺀다(evorules.js starOnlyIds) —
        #    보상을 계산할 일이 없으니 대상에서 뺀다. 그들의 `play_style_plus`가 다른 진화에 번지면 여기서 다시 막힌다.
        for (lv, rq) in con.execute("""SELECT levels, requirements_text FROM fc_evolutions
                                     WHERE pulled=(SELECT MAX(pulled) FROM fc_evolutions)
                                       AND levels IS NOT NULL"""):
            if any(q.get("label") == "Rarity" and str(q.get("value") or "").strip().lower() == "star performer"
                   for q in (_json.loads(rq or "[]") or [])):
                continue
            for L in _json.loads(lv):
                srcs = [L.get("upgrades") or []]
                for o in (L.get("upgradeOptions") or []):
                    srcs.append(o if isinstance(o, list) else (o.get("upgrades") or []))
                for src in srcs:
                    for u in src:
                        seen.add(str(u.get("upgrade") or ""))
        for k in sorted(seen):
            if k in _OK or k in G29_KNOWN or k in _FU:
                continue
            if k.startswith("attribute_") and k[len("attribute_"):] in _K:
                continue
            g29.append(k)
    except Exception as e:                                   # noqa: BLE001
        g29.append(f"조회 실패({e})")
    ok29 = not g29
    if verbose:
        print(f"G29 카탈로그 보상 키 ⊆ 우리 표: 모르는 키 {len(g29)} "
              + ("✅" if ok29 else "❌ " + " · ".join(g29[:5])))
    if not ok29:
        fails.append("G29")

    # G30 — ⛔⛔ **모르는 값을 조용한 기본값으로 적지 않았는가.** 2026-09-27 신설
    #   2026-09-27 감사에서 같은 유형이 세 곳에서 나왔다: 시세가 실패를 `platform="console"`로,
    #   진화 목록이 실패를 `html=""`로, 케미가 모르는 배지를 NULL로 적고 있었다.
    #   ⚠️ 공통점은 **틀린 값이 아니라 「그럴듯한 값」**이라는 것이다 — 「미형성」·「목록 0종」·「결손」은
    #      전부 정상으로 읽혀서 아무도 오류를 안 냈다. 보고만으로는 두 회차씩 묻혔다(실증).
    #   ⇒ 수집기가 모르는 값을 만나면 `?<원문>`으로 남기기로 했고, **여기서 커밋을 막는다.**
    #      ⛔ 이 게이트를 끄지 말고 어휘표를 갱신할 것(수집기의 ACCEL 등).
    g30 = []
    try:
        for (v, n) in con.execute("""SELECT accelerate, COUNT(*) FROM futgg_chem_signals
                                      WHERE accelerate LIKE '?%' GROUP BY accelerate"""):
            g30.append(f"futgg_chem_signals.accelerate={v}({n}행)")
        # 시세: 성공 응답의 platform은 항상 실제 값이다. `console`은 옛 버그가 지어내던 값이라
        # 다시 나타나면 회귀다(2026-09-27에 유령 행 369개를 지웠다).
        for (n,) in con.execute("""SELECT COUNT(*) FROM player_card_prices
                                    WHERE platform='console' AND price IS NULL"""):
            if n:
                g30.append(f"player_card_prices.platform=console·price NULL({n}행 — 실패를 관측으로 적던 회귀)")
    except Exception as e:                                   # noqa: BLE001
        g30.append(f"조회 실패({e})")
    ok30 = not g30
    if verbose:
        print(f"G30 모르는 값의 조용한 기본값: 위반 {len(g30)} "
              + ("✅" if ok30 else "❌ " + " · ".join(g30[:4])))
    if not ok30:
        fails.append("G30")

    # G31 — ⛔⛔ **포지션 OVR 산정식 두 벌을 같은 입력에 돌려 대조한다.** 2026-10-02 신설(migration 091)
    #   `core/position_ovr.py` ↔ `site/assets/posovr.js`. 언어가 달라 한 벌로 못 만든다 — G27(케미)과 같은 이유·같은 방식.
    #   ⭐ 입력은 실제 보유 카드 29속성 × **모든 포지션**(근사 그룹 포함)이고, 속성 하나를 지운 결손 사례도 넣는다
    #      (결손을 0으로 세면 한쪽만 숫자를 낸다 — 둘 다 None이어야 한다).
    g31 = []
    try:
        import json as _json
        import subprocess as _sp
        import tempfile as _tf
        from core import position_ovr as _po
        _root = Path(__file__).resolve().parent.parent
        _W = _po.load(con, "FC27")
        if not _W:
            raise RuntimeError("fc_position_ovr_weights가 비었다 — fit_position_ovr.py --save")
        _att = [_json.loads(a) for (a,) in con.execute(
            "SELECT current_attrs FROM fut_club_players WHERE status='owned' AND current_attrs IS NOT NULL LIMIT 40")]
        cases = [(a, p) for a in _att for p in _po.GROUP]
        if _att:
            _miss = dict(_att[0])
            _miss.pop("반응력", None)
            cases += [(_miss, p) for p in _po.GROUP]
        py = [_po.raw(a, p, _W) for a, p in cases]
        _mod = _json.dumps((_root / "site" / "assets" / "posovr.js").as_uri())
        js = "\n".join([
            "import { posOvrRaw } from " + _mod + ";",
            "const { cases, model } = JSON.parse(process.argv[2]);",
            "console.log(JSON.stringify(cases.map(([a, p]) => posOvrRaw(a, p, model))));",
        ])
        with _tf.NamedTemporaryFile("w", suffix=".mjs", delete=False) as fh:
            fh.write(js)
            _path = fh.name
        out = _sp.run(["node", _path, _json.dumps({"cases": cases, "model": {"groups": _po.GROUP, "weights": _W}},
                                                  ensure_ascii=False)],
                      capture_output=True, text=True, cwd=_root)
        Path(_path).unlink(missing_ok=True)
        if out.returncode != 0:
            raise RuntimeError(out.stderr.strip()[:200])
        jsv = _json.loads(out.stdout)
        for (a, p), x, y in zip(cases, py, jsv):
            if (x is None) != (y is None) or (x is not None and abs(x - y) > 1e-9):
                g31.append(f"{p}: py {x} ↔ js {y}")
    except Exception as e:                                   # noqa: BLE001
        g31.append(f"대조 실패({e})")
    ok31 = not g31
    if verbose:
        print(f"G31 포지션 OVR 산정식 파이썬↔JS 정합: 어긋남 {len(g31)} "
              + ("✅" if ok31 else "❌ " + " · ".join(g31[:4])))
    if not ok31:
        fails.append("G31")

    # G32 — ⛔⛔ **진화 로그는 뷰(v_evo_log · v_evo_log_open)로만 읽는다.** 2026-10-10 신설(migration 105)
    #   무효(is_void) 행을 「진행 중」으로 집는 사고가 두 번 났다(fut_club.py complete · fut_club_sync.py 완주 추정).
    #   읽는 곳마다 `is_void` 조건을 적던 구조라 빠뜨리면 터졌다 ⇒ 원본 표를 SELECT하는 코드를 막는다.
    #   ⭐ 쓰기(INSERT·UPDATE·DELETE)는 원본 표에 그대로 한다. 무효 행까지 꼭 읽어야 하면 그 줄에 「G32 허용」과 사유를 적는다.
    g32 = []
    _root32 = Path(__file__).resolve().parent.parent
    for _f in sorted([*(_root32 / "scripts").glob("*.py"), *(_root32 / "core").glob("*.py")]):
        for _i, _ln in enumerate(_f.read_text(encoding="utf-8").splitlines(), 1):
            if (re.search(r"\bFROM\s+fut_evolution_log\b", _ln) and "G32 허용" not in _ln
                    and not re.search(r"\bDELETE\s+FROM\s+fut_evolution_log\b", _ln)):
                g32.append(f"{_f.relative_to(_root32)}:{_i}")
    ok32 = not g32
    if verbose:
        print(f"G32 진화 로그 원본 표 직접 읽기: {len(g32)} "
              + ("✅" if ok32 else "❌ v_evo_log/v_evo_log_open을 쓸 것 — " + " · ".join(g32[:4])))
    if not ok32:
        fails.append("G32")

    # G34 — ⛔ **경기 후 3일 추적(D+1~D+3) 예약이 빠진 경기를 막는다.** 2026-10-12 신설
    #   주간 match-watch(10-12)가 CHE·LIV·ATM 3경기를 적재하고 런북 §2-1a 「D+N 예약」을 건너뛰었다 —
    #   D+1·D+2가 조용히 사라졌다(사용자 지시 「지금 게이트로 구조 고쳐줘」).
    #   ⇒ 초안 리포트마다 **오늘 이후 남은 D+N**은 ⑴ 리포트에 「## D+N 추적」 절이 이미 있거나
    #      ⑵ 예약 작업(SKILL.md)이 리포트 파일명과 「D+N」을 함께 담고 있어야 한다.
    #   ⚠️ 예약 폴더는 이 PC에만 있다 — 폴더가 없으면(다른 PC) 경고만 하고 건너뛴다.
    import datetime as _dt34, re as _re34
    _tasks34 = Path.home() / ".claude" / "scheduled-tasks"
    g34 = []
    if _tasks34.is_dir():
        _skills34 = [p.read_text(encoding="utf-8", errors="ignore") for p in _tasks34.glob("*/SKILL.md")]
        _today34 = _dt34.date.today()
        _root34 = Path(__file__).resolve().parent.parent
        for _rid, _path, _date in con.execute(
                "SELECT r.id, r.report_path, m.date FROM match_reports r JOIN matches m ON m.id = r.match_id "
                "WHERE r.status = 'draft' AND m.date >= ?", ((_today34 - _dt34.timedelta(days=3)).isoformat(),)):
            _md = (_root34 / _path).read_text(encoding="utf-8") if (_root34 / _path).exists() else ""
            _name = Path(_path).name
            for _n in (1, 2, 3):
                if _dt34.date.fromisoformat(_date) + _dt34.timedelta(days=_n) < _today34:
                    continue                                   # 지난 날은 되돌릴 수 없다 — 남은 날만 본다
                if f"## D+{_n} 추적" in _md:
                    continue
                # 다른 PC 예약: 리포트가 예약 id(`mw-…-d{N}`)를 명시하면 인정한다 — 예약 폴더는 PC마다 따로다(2026-11-30)
                if _re34.search(rf"`mw-[a-z0-9-]+-d{_n}`", _md):
                    continue
                if not any(_name in s and f"D+{_n}" in s for s in _skills34):
                    g34.append(f"#{_rid} {_name} D+{_n}")
        ok34 = not g34
        if verbose:
            print(f"G34 경기 후 추적 예약 누락: {len(g34)} "
                  + ("✅" if ok34 else "❌ mcp__scheduled-tasks로 예약할 것(런북 §2-1a) — " + " · ".join(g34[:6])))
        if not ok34:
            fails.append("G34")
    elif verbose:
        print("G34 경기 후 추적 예약: ⚠️ 예약 폴더 없음(다른 PC) — 건너뜀")

    # G35 — ⛔ **진화 요구조건 문구가 화면 판정표(TREQ)에 다 있는가.** 2026-10-19 신설
    #   TREQ는 「8종으로 닫혀 있다」(09-26 전수 확인)였는데 Zoomaestro(2602)가 `Defending`·`Skill Moves`를 들고 왔다.
    #   모르는 문구는 「❔ 판정 불가」가 되고 그건 진화 시작을 막지 않는다 — DEF 77 보가르드가 「DEF Max. 74」 진화에
    #   「걸 수 있음」으로 떴다(조용히 틀린 값). ⇒ 카탈로그 문구 ⊆ TREQ 키 ∪ 판정 불가로 **명시한** 문구.
    #   판정 불가 목록은 화면 상태에 값이 없는 것만: Born After(생일 미수출) · Rarity(EA 희귀도 이름 매핑 결손 · Star Performer 전용은 starOnlyIds가 숨김).
    import re as _re35, json as _json35
    G35_UNJUDGED = {"Born After", "Rarity"}
    _html35 = (Path(__file__).resolve().parent.parent / "site" / "evolutions.html").read_text(encoding="utf-8")
    _m35 = _re35.search(r"const TREQ = \{(.*?)\n\};", _html35, _re35.S)
    _treq35 = set(_re35.findall(r"^\s*'([^']+)'\s*:", _m35.group(1), _re35.M)) if _m35 else set()
    _labels35 = set()
    for (_rq,) in con.execute("SELECT requirements_text FROM fc_evolutions "
                              "WHERE pulled=(SELECT MAX(pulled) FROM fc_evolutions)"):
        _labels35 |= {q.get("label") for q in (_json35.loads(_rq or "[]") or [])}
    g35 = sorted(l for l in _labels35 if l and l not in _treq35 and l not in G35_UNJUDGED)
    if not _treq35:
        g35 = ["TREQ 블록을 evolutions.html에서 못 찾음"]
    if verbose:
        print(f"G35 진화 요구조건 문구 ⊆ 화면 판정표: 모르는 문구 {len(g35)} "
              + ("✅" if not g35 else "❌ site/evolutions.html TREQ에 판정을 추가할 것 — " + " · ".join(g35)))
    if g35:
        fails.append("G35")
    # G35 ⑵ — ⛔ **PlayStyle 이름 어휘**(2026-10-22 · migration 121 · FC27 시스템 검토 §4 「어휘 드리프트」).
    #   EA 공식 이름(1v1 Close Down · Gamechanger)과 fut.gg·저장 행의 옛 이름(Rush Out · Game Changer)이 섞여 있었다.
    #   정본 ∪ 별칭(core/playstyles.vocab) 밖의 이름이 현행 버전 카드 데이터(fut_club_players.current_playstyles ·
    #   player_game_stats.playstyles 현행 버전)에 있으면 실패 — 새 이름이 생기면 fc_playstyle_ids/fc_playstyle_aliases에 먼저 넣는다.
    try:
        from core.playstyles import vocab as _ps_vocab, split_list as _ps_split, split_plus as _ps_plus
        _gv35 = gv_now if "gv_now" in dir() else None
        if not _gv35:
            from core.game_version import current as _gv_cur35
            _gv35 = _gv_cur35(con)
        _voc35 = _ps_vocab(con, _gv35)
        _bad35 = {}
        for (s,) in con.execute("SELECT current_playstyles FROM fut_club_players WHERE current_playstyles IS NOT NULL"):
            for nm in _ps_split(s):
                b, _ = _ps_plus(nm)
                if b not in _voc35:
                    _bad35[b] = _bad35.get(b, 0) + 1
        for (s,) in con.execute("SELECT playstyles FROM player_game_stats WHERE game_version=? AND playstyles IS NOT NULL", (_gv35,)):
            for nm in _ps_split(s):
                b, _ = _ps_plus(nm)
                if b not in _voc35:
                    _bad35[b] = _bad35.get(b, 0) + 1
        if verbose:
            print(f"G35 ⑵ PlayStyle 어휘({_gv35} 정본 {len(_voc35)}=36+별칭): 모르는 이름 {len(_bad35)} "
                  + ("✅" if not _bad35 else "❌ fc_playstyle_ids/fc_playstyle_aliases에 먼저 넣을 것 — "
                     + " · ".join(f"{k}×{v}" for k, v in sorted(_bad35.items()))))
        if _bad35:
            fails.append("G35")
    except Exception as _e35:                                # 표가 없는 옛 DB(migration 121 이전)는 건너뛴다
        if verbose:
            print(f"G35 ⑵ PlayStyle 어휘: ⚠️ 건너뜀({_e35})")

    # G36 — ⛔ **메인 DB에 `sqlite3.connect`를 직접 쓰지 않는다.** 2026-10-19 신설(사용자 「대기·순번제」)
    #   직접 열면 ⑴ 기본 5초 만에 「database is locked」로 넘어지고 ⑵ 「작성 중」 표시가 안 남아 ship.py가
    #   그 세션을 기다리지 못한다(반쯤 쓴 상태로 게이트·커밋). 정본은 core/db.connect 하나다.
    #   예외: core/db.py 자신 · `:memory:` · v1 동결 아카이브(migrate_v1.py · avl_analysis.db).
    _root36 = Path(__file__).resolve().parent.parent
    g36 = []
    for _f in sorted(list((_root36 / "scripts").glob("*.py")) + list((_root36 / "core").glob("*.py"))):
        if (_f.parent.name, _f.name) in (("core", "db.py"), ("scripts", "migrate_v1.py")):
            continue
        for _n, _l in enumerate(_f.read_text(encoding="utf-8", errors="ignore").split("\n"), 1):
            if "sqlite3.connect(" in _l and ":memory:" not in _l and "avl_analysis.db" not in _l \
                    and not _l.lstrip().startswith("#"):
                g36.append(f"{_f.relative_to(_root36)}:{_n}")
    if verbose:
        print(f"G36 DB 직접 연결(sqlite3.connect) 금지: {len(g36)} "
              + ("✅" if not g36 else "❌ core.db.connect로 바꿀 것 — " + " · ".join(g36[:6])))
    if g36:
        fails.append("G36")

    # G37 — ⛔ **경기 분석 화면의 가설 판정·구간 흐름·요약이 비지 않게.** 2026-10-20 신설(migration 109 ·
    #   사용자 지시 「경기 흐름·선수 포인트·관전 메모 가설 판정·부상을 경기 분석에서 항상 제공」).
    #   런북에 「적재하자」고 적는 것만으로는 세션이 안 읽으면 빈다(불변규칙 13) — 커밋을 막는다.
    #   ⑴ reports/match-watch/notes/에 메모가 있는 경기 → match_hypotheses ≥1 (메모 stem이 리포트 stem으로 시작)
    #   ⑵ report_date ≥ G37_FROM인 **G37_TEAMS** 리포트 → key_points 비어 있지 않음 + match_phase_metrics ≥1
    #      (2026-10-20 사용자 결정 「10-14부터 · 아스톤 빌라 기준으로만 우선 · CHE·ATM·LIV는 백필하지 않고 수집 잠정 보류」)
    #      ⭐ 2026-11-04 CHE 편입(사용자 「첼시쪽 경기만 수집해서 전술 분석하고 게임 구현 진행 아스톤 빌라처럼」 · ATM·LIV는 계속 보류)
    #   ⑶ match_phase_metrics.metric ⊆ core.whoscored.PHASE_METRICS(화면 라벨 정본)
    #   ⑷ 같은 대상 리포트 → tac_possession·impl_verdict + match_tactical_changes ≥1 + 선발(GK 제외) fit_delta 전원(migration 111)
    #   ⑹ report_date ≥ 2026-10-22 AVL 리포트 → match_phase_metrics side='v' metric='gk_long_share' ≥1(아래)
    from core.whoscored import PHASE_METRICS as _PM37
    G37_FROM, G37_TEAMS = "2026-10-14", ("AVL", "CHE")
    _root37 = Path(__file__).resolve().parent.parent
    _rep37 = con.execute("SELECT id, report_path, report_date, key_points, team_code, tac_possession, impl_verdict FROM match_reports").fetchall()
    _chg37 = {r for (r,) in con.execute("SELECT DISTINCT report_id FROM match_tactical_changes")}
    _nodelta37 = {r for (r,) in con.execute("""SELECT DISTINCT report_id FROM match_player_prescriptions
                                               WHERE starter=1 AND fit_delta IS NULL AND pos_label!='GK'""")}
    _hyp37 = {r for (r,) in con.execute("SELECT DISTINCT report_id FROM match_hypotheses")}
    # ⑸ 보유·비보유 실축 형태 정형(migration 116 · 2026-10-22) — 「보유 3-2-5 / 비보유 4-4-2」가 산문에만 있던 것
    _shape37 = {r for (r,) in con.execute("""SELECT report_id FROM match_game_setups
                                            WHERE shape_in_possession IS NOT NULL AND shape_out_possession IS NOT NULL""")}
    _pm37 = {r for (r,) in con.execute("SELECT DISTINCT report_id FROM match_phase_metrics")}
    # ⑹ GK 배급 비중(gk_long_share · 2026-10-22 구현 검토 §2.3 #8) — PHASE_METRICS에 정의만 있고 미적재였다.
    #    report_date ≥ G37_GK_FROM AVL 리포트는 side='v' gk_long_share ≥1행(WS JSON이면 segment_metrics · 없으면 SS 선수 스탯 1행).
    G37_GK_FROM = "2026-10-22"
    _gk37 = {r for (r,) in con.execute("SELECT DISTINCT report_id FROM match_phase_metrics WHERE side='v' AND metric='gk_long_share'")}
    g37 = []
    for _note in sorted((_root37 / "reports" / "match-watch" / "notes").glob("*.md")):
        _hit = [r for r in _rep37 if r[1] and _note.stem.startswith(Path(r[1]).stem)]
        if _hit and not any(r[0] in _hyp37 for r in _hit):
            g37.append(f"#{_hit[0][0]} 관전 메모({_note.name}) 판정 0행")
    for _id, _p, _d, _kp, _tc, _tp, _iv in _rep37:
        if (_d or "") >= G37_FROM and _tc in G37_TEAMS:
            if not (_kp or "").strip():
                g37.append(f"#{_id} key_points 비어 있음")
            if _id not in _pm37:
                g37.append(f"#{_id} 구간 지표 0행")
            # ⑷ 전술 분석 4칸 정형(migration 111 · 사용자 지시 「전술 분석도 시각화해서 잘 보이게」)
            if not (_tp or "").strip() or not _iv:
                g37.append(f"#{_id} 전술 3단·구현 결론 미작성")
            if _id not in _chg37:
                g37.append(f"#{_id} 경기 중 변화 단계 0행")
            if _id in _nodelta37:
                g37.append(f"#{_id} 선발 처방 fit_delta 결손")
            if _id not in _shape37:
                g37.append(f"#{_id} 보유/비보유 형태(shape_in/out_possession) 미기록")
            if (_d or "") >= G37_GK_FROM and _id not in _gk37:
                g37.append(f"#{_id} GK 배급 비중(gk_long_share · side=v) 0행")
    g37 += [f"모르는 구간 지표 {m}" for (m,) in con.execute("SELECT DISTINCT metric FROM match_phase_metrics")
            if m not in _PM37]
    if verbose:
        print(f"G37 경기 분석 가설·흐름·요약: 결손 {len(g37)} "
              + ("✅" if not g37 else "❌ scripts/load_match_extras.py · match_phase_metrics.py로 채울 것 — " + " · ".join(g37[:6])))
    if g37:
        fails.append("G37")

    # G38 — ⛔ **점선 밑줄 + 툴팁은 glossary.js glTip() 하나에서만.** 2026-10-20 신설(사용자 지적
    #   「툴팁이 있는 것처럼 나오는데 툴팁 안 나옴」 — labels.js `span.hz`가 title만 달아 사파리 계열에서 안 떴다).
    #   site/ 안에서 `class="hz"` 또는 glossary.js 밖의 `<abbr`을 만들면 실패한다(불변규칙 13 ① 구조 제거).
    _root38 = Path(__file__).resolve().parent.parent / "site"
    g38 = []
    for _f in sorted(list(_root38.glob("*.html")) + list((_root38 / "assets").glob("*.js"))):
        if _f.name == "glossary.js":
            continue
        for _n, _l in enumerate(_f.read_text(encoding="utf-8", errors="ignore").split("\n"), 1):
            if 'class="hz"' in _l or "<abbr" in _l:
                g38.append(f"{_f.relative_to(_root38.parent)}:{_n}")
    if verbose:
        print(f"G38 밑줄 툴팁 단일 경로(glTip): 위반 {len(g38)} "
              + ("✅" if not g38 else "❌ glossary.js glTip()으로 바꿀 것 — " + " · ".join(g38[:6])))
    if g38:
        fails.append("G38")

    # G40 — ⛔ **게임 버전은 경기 날짜와 `game_versions`가 정한다.** 2026-10-22 신설(사용자 지적 「FC27용으로 패치도
    #   분석하고 그랬는데 안 바뀌어 있다니」 — FC27 출시(09-25) 뒤 경기 11건이 FC26으로 적혔고 FC27 역할표가 0행이었다.
    #   원인은 코드 곳곳의 'FC26' 하드코딩). 정본은 core/game_version.py. 2항:
    #   ⑴ 버전어긋남  경기 세팅·경기 선수 처방의 game_version ≠ 그 경기 날짜에 살아 있던 버전
    #   ⑵ 현행결손    현행 버전 행이 0인 버전 축 표(역할·포커스·변형·시즌 정본·전술 파라미터)
    from core.game_version import live_on as _live_on, current as _cur_gv
    _gv_now = _cur_gv(con)
    g40_mis = [f"#{rid}({d} {gv}→{_live_on(con, d)})" for rid, d, gv in con.execute(
        """SELECT r.id, m.date, x.game_version FROM match_reports r JOIN matches m ON m.id=r.match_id
           JOIN (SELECT report_id, game_version FROM match_game_setups
                 UNION SELECT report_id, game_version FROM match_player_prescriptions) x ON x.report_id=r.id""")
        if _live_on(con, d) and _live_on(con, d) != gv]
    g40_gap = [t for t in ("game_roles", "game_role_focus", "game_role_variants", "slot_canon_roles", "game_tactic_params",
                           "prescriptions", "reproduction_limits", "team_tactic_setups")
               if not con.execute(f"SELECT 1 FROM {t} WHERE game_version=? LIMIT 1", (_gv_now,)).fetchone()]
    if verbose:
        print(f"G40 게임 버전 정합(현행 {_gv_now}): 버전어긋남 {len(g40_mis)} · 현행결손 {len(g40_gap)} "
              + ("✅" if not (g40_mis or g40_gap) else
                 "❌ core/game_version.live_on(경기일)로 적을 것 · 새 버전이면 migrate_fc27.py 같은 승계를 먼저 — "
                 + " · ".join(g40_mis[:6] + g40_gap)))
    if g40_mis or g40_gap:
        fails.append("G40")

    # G41 — ⛔ **하프 표기는 한국어(전반/후반/하프타임)로 쓴다.** 2026-10-26 신설(사용자 「1H 2H가 뭐야?」 → 「기존 리포트도
    #   한국어로」 · 기존 322건(DB 41열)·md 26파일 일괄 정리). 규칙 정본은 core/half_terms.py — 「」 원문·영어 원문·코드 표는 제외.
    #   DB 텍스트 전 열 + reports/match-watch/**/*.md에서 conv()가 바꿀 것이 0이어야 한다.
    from core.half_terms import db_violations as _ht_db, conv_md as _ht_md
    g41 = [f"{t}.{c}#{rid}" for t, c, rid in _ht_db(con)]
    _root41 = Path(__file__).resolve().parent.parent / "reports" / "match-watch"
    g41 += [str(_f.relative_to(_root41.parent.parent)) for _f in sorted(_root41.rglob("*.md"))
            if (_t := _f.read_text(encoding="utf-8", errors="ignore")) != _ht_md(_t)]
    if verbose:
        print(f"G41 하프 표기 한국어(1H/2H/HT 금지): 위반 {len(g41)} "
              + ("✅" if not g41 else "❌ core.half_terms.conv()/conv_md()로 바꿔 넣을 것 — " + " · ".join(g41[:6])))
    if g41:
        fails.append("G41")

    # G42 — ⛔ **외국어 인용은 바로 뒤 괄호에 한국어 번역**(불변규칙 11 · 2026-09-13 사용자 지시). 2026-10-28 신설 —
    #   지시 6주 뒤에도 obs·직무·감독 프로필에 미번역 인용 1,048건(383행)이 남아 있었다(「조심하자」 실패 · 불변규칙 13).
    #   백로그를 일괄 번역한 뒤 **전수 검사**로 둔다(G41과 같은 방식). 판정 정본은 core/quote_ko.py.
    #   G14 ⑴은 「」 바로 뒤 한글 괄호 삽입만 있는 변경을 재작성으로 보지 않는다(같은 모듈).
    from core.quote_ko import db_violations as _qk_db
    g42 = _qk_db(con)
    if verbose:
        print(f"G42 외국어 인용 한국어 병기: 위반 {len(g42)} "
              + ("✅" if not g42 else "❌ 원문 「…」 바로 뒤에 (한국어 번역)을 붙일 것 — " + " · ".join(g42[:6])))
    if g42:
        fails.append("G42")

    # G43 — ⛔ **리포트 숫자에 「무엇의 숫자인지」를 붙인다 · 높이·폭 좌표를 계속 싣는다**(2026-11-01 사용자 「괄호안에 숫자는 뭐야」 →
    #   「다른 경기 리포트도 같은 식으로 고쳐줘 그리고 높이나 폭을 숫자로 보여주는건 좋은디 앞으로도 수집해줘」).
    #   요약으로 옮기며 라벨이 빠진 좌표 2경기·코드명 def_x 21곳을 고친 뒤 신설. 판정 정본은 core/report_numbers.py.
    from core.report_numbers import db_violations as _rn_db, md_violations as _rn_md
    g43 = [f"{k} {why}" for k, why in _rn_db(con)]
    _root43 = Path(__file__).resolve().parent.parent / "reports" / "match-watch"
    g43 += [f"{_f.relative_to(_root43.parent.parent)} def_x·ax·ay 이름 없음" for _f in _rn_md(_root43)]
    if verbose:
        print(f"G43 리포트 높이·폭 좌표 라벨·수집: 위반 {len(g43)} "
              + ("✅" if not g43 else "❌ 좌표 앞에 「WS 볼 소유 평균 위치(앞뒤, 좌우 · 0~100 · 좌우 0 = 빌라 오른쪽)」식 라벨 · def_x·ax·ay는 core.report_numbers.conv()/conv_md() — " + " · ".join(g43[:6])))
    if g43:
        fails.append("G43")

    # G44 — ⛔ **AcceleRATE 정본(clubviz.js acceleRate)이 fut.gg 신호와 100% 일치해야 한다.** 2026-11-05 신설 —
    #   FC26 출시판 키 임계(남 182/183 · 여 162/164)를 FC27에 그대로 쓰다 보유 카드 71건이 어긋났다(gsc #97).
    #   카드×케미 스타일(최신 관측) 전부를 node로 정본 함수에 넣어 본다. 성별 판정도 정본(WOMEN_LEAGUES)에 맡긴다.
    #   ⚠️ 어긋나면 임계를 손으로 맞추기 전에 ⑴ 새 여자 리그인지 ⑵ EA가 임계를 바꿨는지(패치노트) 먼저 본다.
    g44 = []
    try:
        import json as _json
        import subprocess as _sp
        import tempfile as _tf
        _root44 = Path(__file__).resolve().parent.parent
        _boost = {n: _json.loads(b) for n, b in con.execute(
            "SELECT name, boosts FROM fc_chemistry_styles WHERE game_version='FC27'")}
        _cases = []
        for ea, sty, acc, attrs, h, lg in con.execute("""
                SELECT s.ea_item_id, s.style_name, s.accelerate, c.attrs, c.height_cm, c.league
                  FROM futgg_chem_signals s JOIN player_card_items c
                    ON c.ea_item_id=s.ea_item_id AND c.game_version='FC27'
                 WHERE s.accelerate IN ('Explosive','Controlled','Lengthy') AND c.attrs IS NOT NULL AND c.height_cm
                   AND s.last_seen=(SELECT MAX(last_seen) FROM futgg_chem_signals t
                                     WHERE t.ea_item_id=s.ea_item_id AND t.style_name=s.style_name)"""):
            at = _json.loads(attrs)
            if sty not in _boost or any(at.get(k) is None for k in ("민첩성", "힘", "가속")):
                continue
            for k, v in _boost[sty].items():
                if k in at:
                    at[k] = min(99, at[k] + v)
            _cases.append([ea, sty, acc, {k: at[k] for k in ("민첩성", "힘", "가속")}, h, lg])
        if len(_cases) < 1000:
            raise RuntimeError(f"대조 표본이 {len(_cases)}건뿐이다")
        js = "\n".join([
            "import { acceleRate } from " + _json.dumps((_root44 / "site" / "assets" / "clubviz.js").as_uri()) + ";",
            "import { readFileSync } from 'node:fs';",
            "const cs = JSON.parse(readFileSync(process.argv[2], 'utf8'));",
            "console.log(JSON.stringify(cs.map(c => acceleRate(c[3], c[4], c[5]).type)));",
        ])
        with _tf.NamedTemporaryFile("w", suffix=".mjs", delete=False) as fh:
            fh.write(js)
            _p44 = fh.name
        with _tf.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            _json.dump(_cases, fh)
            _d44 = fh.name
        out = _sp.run(["node", _p44, _d44], capture_output=True, text=True, cwd=_root44)
        Path(_p44).unlink(missing_ok=True)
        Path(_d44).unlink(missing_ok=True)
        if out.returncode != 0:
            raise RuntimeError(f"node 실행 실패: {(out.stderr or '')[-300:]}")
        for c, t in zip(_cases, _json.loads(out.stdout)):
            if t != c[2]:
                g44.append(f"{c[0]}/{c[1]}(키 {c[4]} · {c[5] or '리그?'}) 정본={t} fut.gg={c[2]}")
        _n44 = len(_cases)
    except FileNotFoundError:
        g44.append("node를 찾지 못했다 — 정본 함수를 돌릴 수 없다")
        _n44 = 0
    except Exception as e:                                   # noqa: BLE001
        g44.append(f"대조 실패({e})")
        _n44 = 0
    if verbose:
        print(f"G44 AcceleRATE 정본 ↔ fut.gg 신호({_n44}건): 어긋남 {len(g44)} "
              + ("✅" if not g44 else "❌ docs/20 ⑤ · 새 여자 리그면 clubviz.js WOMEN_LEAGUES에 추가 — " + " · ".join(g44[:4])))
    if g44:
        fails.append("G44")

    # G45 — ⛔ **상대 팀도 빌라와 같은 수준으로 수집한다**(2026-12-08 사용자 지시 「빌라것만 보니 경기 분석이 반쪽」 · migration 141).
    #   AVL 리포트(report_date ≥ 2026-12-08 = PSG전부터 · 팰리스전은 D+3·D+4 예약이 채운다 · 소급 없음)는
    #   ⑴ 상대 출전 선수 ≥11행(load_opp_players.py) ⑵ 상대 전술 3칸(점유·비점유·전환) ⑶ 팀 합계 상대 크로스·경합 승률
    #   ⑷ complete면 상대 쪽 영상(match_videos.side='o') ≥1이 있어야 한다.
    g45 = []
    for rid, rdate, st, op_pos, op_def, op_tr in con.execute("""
            SELECT id, report_date, status, opp_tac_possession, opp_tac_defense, opp_tac_transition
              FROM match_reports WHERE team_code='AVL' AND report_date >= '2026-12-08'"""):
        miss = []
        n_op = con.execute("SELECT COUNT(*) FROM match_opp_players WHERE report_id=?", (rid,)).fetchone()[0]
        if n_op < 11:
            miss.append(f"상대 선수 {n_op}명")
        if not (op_pos and op_def and op_tr):
            miss.append("상대 전술 3칸")
        ts = con.execute("""SELECT t.cross_att_o, t.duelpct_o FROM team_match_stats t JOIN match_reports r
                              ON r.event_id=t.event_id AND t.team_code='AVL' WHERE r.id=?""", (rid,)).fetchone()
        if not ts or ts[0] is None or ts[1] is None:
            miss.append("팀 합계 상대 크로스·경합%")
        if st == "complete" and not con.execute(
                "SELECT 1 FROM match_videos WHERE report_id=? AND side='o'", (rid,)).fetchone():
            miss.append("상대 쪽 영상 0편")
        if miss:
            g45.append(f"#{rid}({rdate}) " + "·".join(miss))
    if verbose:
        print(f"G45 상대 팀 동일 수준 수집(AVL ≥12-08): 위반 {len(g45)} "
              + ("✅" if not g45 else "❌ match-watch §2-3 — load_opp_players.py · load_match_extras.py opp_tactics · " + " · ".join(g45[:4])))
    if g45:
        fails.append("G45")

    # G46 — ⭐ **경기 해설 캐러셀**(2026-12-08 사용자 지시 「PSG전부터 경기마다 자동으로」 · match-watch §2-4).
    #   AVL 리포트(report_date ≥ 2026-12-08)가 complete면 reports/match-watch/social/<리포트 파일명>/에
    #   content.json(경기 특화 카드 ≥1 · 선수 「왜」) + slide-01.png가 있어야 한다. 렌더는 scripts/social_cards.py.
    g46 = []
    for rid, rdate, rpath in con.execute("""SELECT id, report_date, report_path FROM match_reports
                                               WHERE team_code='AVL' AND report_date >= '2026-12-08' AND status='complete'"""):
        sd = ROOT / "reports/match-watch/social" / Path(rpath or f"report-{rid}").stem
        cj = sd / "content.json"
        if not cj.exists() or not (sd / "slide-01.png").exists():
            g46.append(f"#{rid}({rdate}) 캐러셀 없음")
            continue
        cards = json.loads(cj.read_text()).get("cards", [])
        if not any(c.get("match_special") and c.get("special_why") for c in cards):
            g46.append(f"#{rid}({rdate}) 경기 특화 카드 0장")
    if verbose:
        print(f"G46 경기 해설 캐러셀(AVL ≥12-08 complete): 위반 {len(g46)} "
              + ("✅" if not g46 else "❌ match-watch §2-4 — scripts/social_cards.py · " + " · ".join(g46[:4])))
    if g46:
        fails.append("G46")

    con.close()
    if verbose:
        print("✅ 게이트 전항 통과" if not fails else f"⛔ 실패: {fails}")
    return not fails


def json_str(v):
    import json as _json
    return _json.dumps(v, ensure_ascii=False)


def kernel_js_uri():
    return (Path(__file__).resolve().parent.parent / "site" / "assets" / "kernel.js").as_uri()


def g14_backtest(n):
    """최근 N커밋에 대해 G14 ⑴을 역검증한다(각 커밋을 그 부모와 대조) — 오탐률 확인용."""
    commits = _g14_sh(f"git log --format=%h -n {n}").split()
    print(f"G14 역검증: 최근 {len(commits)}커밋 (⑴ 원장재작성만)\n")
    flagged = 0
    for c in commits:
        cur, par = g14_baseline(c), g14_baseline(c + "^")
        if cur is None or par is None:
            continue
        hits = g14_checks(cur, par)["append_rewrite"]
        cur.close(); par.close()
        if hits:
            flagged += 1
            subj = _g14_sh(f"git log -1 --format=%s {c}").strip()[:56]
            print(f"  ❌ {c} 재작성 {len(hits):3d}  {subj}")
            for t, rid, fld, _o, _n in hits[:3]:
                print(f"        {t}#{rid}.{fld}")
    print(f"\n적발 커밋 {flagged} / {len(commits)}")


if __name__ == "__main__":
    if "--g14-backtest" in sys.argv:
        i = sys.argv.index("--g14-backtest")
        g14_backtest(int(sys.argv[i + 1]) if len(sys.argv) > i + 1 else 30)
        sys.exit(0)
    sys.exit(0 if run() else 1)
