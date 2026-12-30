#!/usr/bin/env python3
"""보유 카드로 SBC를 달성할 수 있는지 판정하고, 되면 스쿼드를 짜 준다
   (2026-09-25 신설, 사용자 지시 「지금 가지고 있는 선수들로 SBC 달성할수 있는지 확인하고
    가능하다면 달성할수있는 스쿼드를 짜줘」).

⛔⛔ **못 읽은 조건은 「달성 가능」으로 세지 않는다.** fut.gg는 조건을 사람이 읽는 문장으로만 주므로
   (`fc_sbc_challenges.requirements_text`) 파싱이 전부다. 모르는 문장이 하나라도 있으면 그 챌린지는
   **판정 불가**로 분류하고 그 문장을 찍는다 — 조용히 무시하면 「된다」는 거짓 보고가 된다.

⚠️ 근거 등급(CLAUDE.md 불변규칙 12):
   · 조건 문장·보상·마감 = **A**(fut.gg가 EA 정의를 노출)
   · 카드 등급(Bronze/Silver/Gold) = **D** — EA가 표로 공개한 적 없고 OVR 구간(≤64/65–74/75+)은 통설이다.
     ⭐ 다만 특수 카드는 OVR과 무관하게 골드로 본다(`is_special`).
   · 팀 레이팅 산식 = **D** — EA 비공개. 커뮤니티 통용식(평균 + 초과분/인원)을 쓴다.
   · 케미스트리 = 화면(`site/evolutions.html`)과 **같은 FC27 기준선**을 쓴다(클럽 2/4/7 · 리그 3/5/8 · 국적 2/5/8).

사용:
    .venv/bin/python scripts/sbc_solve.py
    .venv/bin/python scripts/sbc_solve.py --set 19          # 한 세트만
    .venv/bin/python scripts/sbc_solve.py --tries 800       # 탐색 횟수
"""
import argparse
import json
import math
import random
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DB = ROOT / "db" / "tactics.db"

TIER = {"Bronze": 0, "Silver": 1, "Gold": 2}
# ⭐⭐ 케미 규칙은 `core/chem.py`가 정본이다(2026-09-26) — 여기서 다시 적지 않는다.
#    종전엔 이 파일과 화면에 두 벌이 있었고 **아이콘·히어로 규칙이 화면에만 빠져** 있었다.
from core.chem import CHEM, chem_total, per_player, extra as _extra, full_chem_sql   # noqa: E402,F401
from core.db import connect as connect_db  # noqa: E402  ⭐ DB 연결 정본(대기·작성 중 표시)
# ⛔⛔ **포메이션은 DB가 정본이다**(migration 070 · fut.gg 번들에서 받은 FC27 29종).
#    종전엔 4종을 여기 박아 썼다 — SBC는 챌린지마다 포메이션이 고정이라 목록이 모자라면 기록조차 못 한다.
#    ⭐ 칸 자격은 `gen`(번들의 generalPositionSlots · 등급 A)으로 본다 — 그 칸에 설 수 있는 카드 포지션이다.
FORMS = {}          # name → [{i,uniq,gen,label,x,y}] · main()이 DB에서 채운다
GEN_POS = {0: "GK", 2: "RWB", 3: "RB", 5: "CB", 7: "LB", 8: "LWB", 10: "CDM", 12: "RM",
           14: "CM", 16: "LM", 18: "CAM", 21: "CF", 23: "RW", 25: "ST", 27: "LW"}
# 카드 포지션 → 그 칸에 설 수 있는가. ⛔ **카드에 적힌 포지션만** 인정한다 — 근사 칸 없음.
#    종전엔 「RW↔RM·LWB↔LB·CF↔ST는 EA가 같은 칸으로 취급한다」(등급 D 통설)는 표를 썼는데,
#    2026-10-05 사용자 인게임 실측: Zalazar(CAM/CM/RW)를 RM에 넣은 해법이 「RM 포지션이 없다」로 틀렸다.
#    같은 통설에서 나온 나머지 짝도 근거가 없어 함께 뺐다(실측 > 서사 · 불변규칙 3).
NEAR = {}


# ⛔ 배치 국소탐색의 무작위 — **고정 시드**다. 같은 입력에 같은 배치가 나와야 판정이 재현된다.
PLACE_RNG = random.Random(11)


def slot_accepts(gen_id):
    base = GEN_POS.get(gen_id)
    return NEAR.get(base, {base}) if base else set()


def positions_of(p):
    return {x.strip() for x in str(p.get("positions") or p.get("best_pos") or "").split("/") if x.strip()}


def place(xi, form, pin=None):
    """11명을 포메이션 슬롯에 배치.

    ⛔⛔ **종전엔 탐욕법이었다**(맞는 칸부터 채우고 남으면 아무 데나) — 2026-09-25 사용자 지시
       「최적 배치로 고치자」에 따라 바꿨다. 탐욕은 먼저 집은 사람이 다른 칸의 유일한 후보를 뺏어
       **자리 안 맞음이 실제보다 많이 나왔고**, 케미가 낮게 잡혀 챌린지가 「못 찾음」으로 떨어졌다.

    지금 하는 것 — 두 단계:
      ⑴ **최대 이분 매칭**(증가 경로)으로 «자리 맞는 사람 수»를 최대화한다. 여기는 최적이 보장된다.
      ⑵ 그 인원을 유지하면서 **쌍 교환으로 케미를 올린다**.
    ⚠️ ⑵가 필요한 이유: 케미는 «자리 맞는 사람들» 사이의 클럽·리그·국적 **개수**로 정해져서
       매칭 하나가 정해도 조합에 따라 달라진다. 자리 맞는 인원이 같아도 누가 어디 서느냐로 갈린다.

    ⛔⛔ **목적함수는 케미다 — 자리 맞는 인원이 아니다**(2026-09-25 실측으로 정정).
       처음엔 «인원 우선, 케미는 동점 처리»로 짰다가 Silver Upgrade의 케미가 **9 → 2로 떨어졌다**.
       「자리 맞는 사람을 늘리면 손해 볼 게 없다」고 본 게 틀렸다 — 최대 매칭끼리는 **포함 관계가 아니라서**
       인원이 같거나 늘어도 **맞는 사람이 통째로 바뀐다**. 같은 클럽 4명이 맞던 자리가
       제각각인 5명으로 갈리면 케미는 내려간다. ⇒ 케미를 먼저 보고 인원은 동점일 때만 본다.
    ⚠️ 국소 탐색이라 전역 최적은 보장하지 않는다 — 그래서 **여러 출발점**에서 돌려 가장 좋은 것을 쓴다."""
    slots = FORMS[form]
    n, m = len(slots), len(xi)
    fitok = [[bool(positions_of(p) & slot_accepts(s["gen"])) for p in xi] for s in slots]

    # ⭐ **고정 칸**(migration 073) — SBC가 박아 둔 카드는 그 자리에서 움직일 수 없다.
    #    먼저 자리에 앉히고, 매칭·교환에서 **통째로 뺀다**(건드리면 인게임과 다른 배치가 된다).
    pin = pin or {}
    lock_slot, lock_pl = set(), set()
    at = [-1] * n          # 칸 i에 선 선수 인덱스
    for i, s in enumerate(slots):
        j = pin.get(s["label"])
        if j is not None and 0 <= j < m:
            at[i] = j
            lock_slot.add(i); lock_pl.add(j)

    # ⑴ 최대 이분 매칭 — 칸 ← 선수. 쾨니그식 증가 경로(11×11이라 단순 구현으로 충분하다).
    def aug(i, seen):
        for j in range(m):
            if j in lock_pl or not fitok[i][j] or j in seen:
                continue
            seen.add(j)
            if all(at[k] != j for k in range(n)) or aug(next(k for k in range(n) if at[k] == j), seen):
                at[i] = j
                return True
        return False
    for i in range(n):
        if i not in lock_slot:
            aug(i, set())

    # 남은 칸은 남은 선수로 채운다(자리 안 맞음 = 케미 0).
    used = {j for j in at if j >= 0}
    rest = [j for j in range(m) if j not in used]
    for i in range(n):
        if at[i] < 0 and rest:
            at[i] = rest.pop(0)


    # ⑵ 쌍 교환으로 **케미**를 올린다(동점이면 자리 맞는 인원이 많은 쪽).
    def score(assign):
        f = [xi[assign[i]] for i in range(n) if assign[i] >= 0 and fitok[i][assign[i]]]
        return (chem_total(f), len(f))

    def climb(assign):
        cur = score(assign)
        improved = True
        while improved:
            improved = False
            for i in range(n):
                for k in range(i + 1, n):
                    if assign[i] < 0 or assign[k] < 0 or i in lock_slot or k in lock_slot:
                        continue          # ⛔ 고정 칸은 바꾸지 않는다
                    assign[i], assign[k] = assign[k], assign[i]
                    s = score(assign)
                    if s > cur:
                        cur, improved = s, True
                    else:
                        assign[i], assign[k] = assign[k], assign[i]
        return cur, assign

    # ⚠️ 출발점을 여럿 둔다 — 최대 매칭 하나에서만 오르면 그 봉우리에 갇힌다(위 주석의 실측이 그 경우다).
    #    ⛔ 무작위는 `PLACE_RNG` 고정 시드다 — 같은 입력에 같은 배치가 나와야 결과가 재현된다.
    best = climb(list(at))
    for _ in range(12):
        cand = list(at)
        # ⛔ 섞을 때도 **고정 칸은 제자리**다 — 자유 칸끼리만 섞는다.
        free_i = [i for i in range(n) if i not in lock_slot]
        vals = [cand[i] for i in free_i]
        PLACE_RNG.shuffle(vals)
        for i, v in zip(free_i, vals):
            cand[i] = v
        s, aa = climb(cand)
        if s > best[0]:
            best = (s, aa)
    at = best[1]
    return [(slots[i]["label"], slots[i]["x"], slots[i]["y"],
             xi[at[i]] if at[i] >= 0 else None,
             at[i] >= 0 and fitok[i][at[i]],
             # ⭐ 이 칸에 설 수 있는 포지션 — 자리가 안 맞을 때 **무엇을 사야 하는지**의 답이다.
             sorted(slot_accepts(slots[i]["gen"]))) for i in range(n)]


def pin_of(xi):
    """«칸 이름 → xi 인덱스» — SBC가 박아 둔 카드를 그 자리에 고정한다(migration 073).

    ⭐ 고정 카드는 **11명 스쿼드의 일부로 그대로 흘려보낸다** — 그래야 조건 검사·케미·구매 제안·
       대체 후보가 특별 취급 없이 동작한다. 여기서 보는 건 `fixed` 표시뿐이다.
    ⛔ 고정 카드는 내 보유분이 아니다(SBC가 준다) — 풀에 없고, 팔 수도 바꿀 수도 없다."""
    return {p["slot"]: i for i, p in enumerate(xi) if p.get("fixed") and p.get("slot")}


def form_base(form):
    """파생 포메이션 키(「3-4-3|LM,RM」) → 원래 이름. 해법 JSON·출력은 원래 이름을 쓴다."""
    return str(form or "").split("|")[0] or form


def form_blocked(form):
    return [x for x in str(form or "").split("|")[1].split(",") if x] if "|" in str(form or "") else []


def best_placement(xi, form):
    """배치. ⛔⛔ **기록된 포메이션으로만 배치한다**(2026-09-25 · 2026-09-28 강화).
       인게임 SBC는 챌린지마다 포메이션이 고정인데 EA·fut.gg가 그 값을 주지 않는다
       (`fc_sbc_formations` = 사용자 기록). 종전엔 기록이 없으면 흔한 6종 중 케미 최대를 골라
       **추정 해법**을 냈다 — 자리·케미가 인게임과 달라 쓸 수 없는 답이었다(사용자 지시
       「포메이션 없이 계산하는 건 의미없어」). ⇒ 추정 경로를 없앴다. 기록이 없으면 main()이
       탐색 전에 `need_form`으로 빼므로 여기까지 오지 않는다."""
    pin = pin_of(xi)
    pl = place(xi, form, pin)
    return chem_total([p for _n, _x, _y, p, fit, _w in pl if p and fit]), form, pl


def tier_of(p):
    """카드 등급. ⚠️ 등급 D — EA 공개표가 없다. 특수 카드는 OVR과 무관하게 골드."""
    if p["is_special"]:
        return 2
    return 2 if p["ovr"] >= 75 else 1 if p["ovr"] >= 65 else 0


def team_rating(ovrs):
    """팀 레이팅. ⚠️ 등급 D — EA 산식 비공개. 커뮤니티 통용식(평균 + 평균 초과분의 평균)."""
    if not ovrs:
        return 0
    avg = sum(ovrs) / len(ovrs)
    return math.floor(avg + sum(max(0, o - avg) for o in ovrs) / len(ovrs))



# ── 조건 파싱 ────────────────────────────────────────────────────────────────
# ⛔ 새 문장은 여기 추가한다. 못 읽으면 판정 불가로 떨어뜨린다(조용히 넘기지 않는다).
PATS = [
    (r"^Number of players: (\d+)$",                          lambda m: ("size", int(m[1]))),
    (r"^Player quality: Min\. (Bronze|Silver|Gold)$",         lambda m: ("qual_min", TIER[m[1]])),
    (r"^Exactly (Bronze|Silver|Gold) Players$",               lambda m: ("qual_exact", TIER[m[1]])),
    (r"^Player OVR: Max\. (\d+)$",                            lambda m: ("ovr_max", int(m[1]))),
    (r"^Player OVR: Min\. (\d+)$",                            lambda m: ("ovr_min", int(m[1]))),
    (r"^Player OVR: (\d+)[–-](\d+)$",                         lambda m: ("ovr_range", (int(m[1]), int(m[2])))),
    (r"^Min\. (\d+) Players: (Bronze|Silver|Gold)$",          lambda m: ("min_tier", (int(m[1]), TIER[m[2]]))),
    (r"^Min\. (\d+) player with minimum OVR of (\d+)$",       lambda m: ("min_n_ovr_ge", (int(m[1]), int(m[2])))),
    (r"^Min\. (\d+) player with maximum OVR of (\d+)$",       lambda m: ("min_n_ovr_le", (int(m[1]), int(m[2])))),
    (r"^Min\. (\d+) Players from: (.+)$",                     lambda m: ("min_from", (int(m[1]), [x.strip() for x in m[2].split(" OR ")]))),
    (r"^(Min|Max)\. (\d+) Players from the same (Club|League|Nation)$",
                                                              lambda m: ("same", (m[1], int(m[2]), m[3].lower()))),
    (r"^(Min|Max|Exact)\.? (Clubs|Leagues|Nationalities) in Squad: (\d+)$",
                                                              lambda m: ("distinct", (m[1], m[2], int(m[3])))),
    (r"^(Min|Max)\. Team Rating: (\d+)$",                     lambda m: ("rating", (m[1], int(m[2])))),
    (r"^Min\. Squad Total Chemistry Points: (\d+)$",          lambda m: ("chem", int(m[1]))),
    # ⭐ `League: X`는 **제출 카드 전원이 그 리그**라는 1인 조건이다(2026-09-25 확인 — fut.gg 설명
    #    「Submit Player Items from Premier League.」). 스쿼드 전체 조건이 아니다.
    # ⛔ 「League: Min. 3 players from …」(2026-09-30 표기 · 최소 N명)를 여기서 집으면 안 된다 — 순서상 이 줄이 먼저라
    #    「리그 이름이 'Min. 3 players from Premier League'인 카드만」으로 읽혀 통과 카드 0장 → 거짓 불가가 났다
    #    (2026-10-09 Marquee Matchups 68·69 실측). Min./Max.로 시작하는 문장은 아래 min_from 규칙이 읽는다.
    (r"^League: (?!Min\.|Max\.)(.+)$",                       lambda m: ("league_is", m[1].strip())),
    # ⭐⭐ **FC27 2026-09-30 표기**(fut.gg가 조건 문장을 통째로 바꿨다 — 그날 12개 챌린지가 전부 `unparsed`).
    #    같은 챌린지의 09-29 ↔ 09-30 원문을 1:1로 맞춰 **기존 kind로 정규화**한다 — 판정 로직은 건드리지 않는다.
    #    예) 48번 「Min. 2 Players from the same League」 → 「Same league: Min. 2 players」
    #        「Min. Nationalities in Squad: 3」 → 「Nations: Min. 3」 · 「Exactly Gold Players」 → 「Quality: Gold only」
    (r"^Players: (\d+)$",                                     lambda m: ("size", int(m[1]))),
    (r"^Quality: Min\. (Bronze|Silver|Gold)$",                lambda m: ("qual_min", TIER[m[1]])),
    (r"^Quality: (Bronze|Silver|Gold) only$",                 lambda m: ("qual_exact", TIER[m[1]])),
    (r"^Quality: Min\. (\d+) (Bronze|Silver|Gold) players?$", lambda m: ("min_tier", (int(m[1]), TIER[m[2]]))),
    # ⚠️ fut.gg는 상한도 「Rating: Min. N」으로 찍는다 — 수집기(collect_futgg_sbc.requirements_of)가 조건 코드로 바로잡아 적재한다(2026-12-30).
    (r"^Rating: Min\. (\d+)$",                                lambda m: ("ovr_min", int(m[1]))),
    (r"^Rating: Max\. (\d+)$",                                lambda m: ("ovr_max", int(m[1]))),
    (r"^Rating: (\d+) to (\d+)$",                             lambda m: ("ovr_range", (int(m[1]), int(m[2])))),
    (r"^Rating: Min\. (\d+) players? rated (\d+)\+$",         lambda m: ("min_n_ovr_ge", (int(m[1]), int(m[2])))),
    (r"^Rating: Min\. (\d+) players? rated (\d+) or lower$",  lambda m: ("min_n_ovr_le", (int(m[1]), int(m[2])))),
    (r"^(?:Nation|League|Club): Min\. (\d+) players? from (.+)$",
                                                              lambda m: ("min_from", (int(m[1]), [x.strip() for x in re.split(r" or | OR ", m[2])]))),
    (r"^Same (club|league|nation): (Min|Max)\. (\d+) players?$",
                                                              lambda m: ("same", (m[2], int(m[3]), m[1]))),
    (r"^(Clubs|Leagues|Nations): (Min\.|Max\.|Exactly) (\d+)$",
                                                              lambda m: ("distinct", ({"Min.": "Min", "Max.": "Max", "Exactly": "Exact"}[m[2]],
                                                                                      {"Nations": "Nationalities"}.get(m[1], m[1]), int(m[3])))),
    (r"^Team rating: (Min|Max)\. (\d+)$",                     lambda m: ("rating", (m[1], int(m[2])))),
    (r"^Chemistry: Min\. (\d+)$",                             lambda m: ("chem", int(m[1]))),
    # ⭐ 카드 종류 조건(2026-11-27 사용자 지시 「Rarity 조건 읽게 고쳐줘」 · 10x 82+ Upgrade가 unparsed였다).
    #    종류 이름은 `player_card_items.rarity_name`(fut.gg 표기)과 **대소문자 무시 일치**로 센다 — 별칭 없음.
    #    종류를 모르는 카드(구매 후보 자리표시 등)는 세지 않는다 — 모르면 「된다」로 세지 않는다.
    (r"^Rarity: Min\. (\d+) (.+?) players?$",                  lambda m: ("min_rarity", (int(m[1]), m[2].strip()))),
]
FIELD = {"Clubs": "club", "Leagues": "league", "Nationalities": "nation"}


def parse(reqs):
    out, bad = [], []
    for t in reqs:
        for pat, fn in PATS:
            m = re.match(pat, t.strip())
            if m:
                out.append((fn(m), t))
                break
        else:
            bad.append(t)
    return out, bad


def per_player_ok(p, conds):
    for (kind, v), _ in conds:
        if kind == "qual_min" and tier_of(p) < v: return False
        if kind == "qual_exact" and tier_of(p) != v: return False
        if kind == "ovr_max" and p["ovr"] > v: return False
        if kind == "ovr_min" and p["ovr"] < v: return False
        if kind == "ovr_range" and not (v[0] <= p["ovr"] <= v[1]): return False
        if kind == "league_is" and p["league"] != v: return False
    return True


def cost1(xi, kind, v):
    """조건 하나의 **위반 크기**. 0이면 충족. ⛔ 「맞았나/틀렸나」만 세면 국소 탐색에 기울기가 없다
       (2026-09-25 실측: 「Min. 11 Players: Silver」를 실버 24장을 갖고도 못 찾았다 — 거짓 불가였다)."""
    n = len(xi)
    if kind in ("qual_min", "qual_exact", "ovr_max", "ovr_min", "ovr_range", "league_is"):
        return sum(0 if per_player_ok(p, [((kind, v), "")]) else 1 for p in xi)
    if kind == "size":
        return abs(n - v)
    if kind == "min_tier":
        return max(0, v[0] - sum(1 for p in xi if tier_of(p) == v[1]))
    if kind == "min_n_ovr_ge":
        return max(0, v[0] - sum(1 for p in xi if p["ovr"] >= v[1]))
    if kind == "min_n_ovr_le":
        return max(0, v[0] - sum(1 for p in xi if p["ovr"] <= v[1]))
    if kind == "min_from":
        return max(0, v[0] - sum(1 for p in xi if p["nation"] in v[1] or p["league"] in v[1] or p["club"] in v[1]))
    if kind == "same":
        mode, k, f = v
        cnt = {}
        for p in xi:
            if p[f]:
                cnt[p[f]] = cnt.get(p[f], 0) + 1
        mx = max(cnt.values(), default=0)
        return max(0, k - mx) if mode == "Min" else max(0, mx - k)
    if kind == "distinct":
        mode, fld, k = v
        d = len({p[FIELD[fld]] for p in xi if p[FIELD[fld]]})
        return max(0, k - d) if mode == "Min" else max(0, d - k) if mode == "Max" else abs(d - k)
    if kind == "rating":
        r = team_rating([p["ovr"] for p in xi])
        return max(0, v[1] - r) if v[0] == "Min" else max(0, r - v[1])
    if kind == "chem":
        return max(0, v - chem_total(xi))
    if kind == "min_rarity":
        return max(0, v[0] - sum(1 for p in xi if (p.get("rarity") or "").lower() == v[1].lower()))
    return 0


GK_RULE = "스쿼드에 골키퍼 정확히 1명(EA 규칙 · 조건 문장에 없지만 없으면 제출 자체가 안 된다 · GK 칸이 막힌 포메이션은 0명)"


def gk_cost(xi):
    """⛔⛔ **EA는 GK 슬롯을 골키퍼로만 채울 수 있다.** 조건 문장에는 안 나오지만 없으면 제출이 불가하다.
       (2026-09-25 실측: 배치를 붙이고 나서야 「Norway v Portugal」 해에 GK가 없다는 게 드러났다 —
        그 전까지는 11명만 맞으면 된다고 보고 있었다.)
       ⛔ **GK 칸이 막힌 포메이션은 골키퍼 0명이다**(2026-11-02 Pumpkin Seeds — 막힌 칸 CB·CB·GK).
       종전엔 늘 1명을 요구해 골키퍼를 필드 칸에 세웠고(케미 0) 해를 못 찾았다."""
    slots = FORMS.get(CUR_FORM[0])
    need = 1 if slots is None or any(s["label"] == "GK" for s in slots) else 0
    n = sum(1 for p in xi if "GK" in positions_of(p))
    return abs(n - need)


DUP_RULE = "같은 선수는 한 스쿼드에 한 장만(EA 규칙 · 보유 카드와 스토리지 사본이 겹치면 제출이 안 된다)"


def dup_cost(xi):
    """⛔ **같은 선수가 두 칸에 서면 제출이 안 된다**(2026-10-05 실측: Destined for Glory Challenge 3에
       Naomie Feller가 보유 카드와 SBC 스토리지 사본으로 두 번 들어갔다 — id가 달라 `id` 중복 검사를 지나쳤다).
       ⇒ 카드 id가 아니라 **선수(base_ea_id)**로 센다. 탐색·내리기·대체 후보가 전부 `check()`를 거치므로 여기 하나로 막힌다."""
    who = [p.get("who") or p.get("ea_item_id") or ("id", p["id"]) for p in xi]
    return len(who) - len(set(who))


def check(xi, conds):
    """못 맞춘 조건 문장 + 총 위반 크기."""
    fail, cost = [], 0
    g = gk_cost(xi)
    if g:
        fail.append(GK_RULE)
        cost += g
    d = dup_cost(xi)
    if d:
        fail.append(DUP_RULE)
        cost += d
    for (kind, v), text in conds:
        c = cost1(xi, kind, v)
        cost += c
        if c:
            fail.append(text)
    return fail, cost


def breakdown(xi, conds, chem=None):
    """조건 **전부**를 충족/미충족으로 갈라 돌려준다(2026-09-25 사용자 지시
       「만족한 조건과 불만족한 조건을 알려주고 어떤 조건을 사야 하는지 표시해줘」).

    ⛔ `check()`는 **못 맞춘 것만** 준다 — 그러면 「어디까지는 됐나」를 화면이 말할 수 없다.
    ⭐ `gap`은 `cost1`의 위반 크기 그대로다. 인원 축 조건에서는 그 값이 곧
       **「몇 명을 더 사야 하는가」**라서 구매 표시의 근거가 된다(등급 C — 우리 계산).
    ⚠️ 그룹 축(같은 클럽 Min 3 등)의 gap도 인원이지만 **아무 카드나로는 안 풀린다** —
       그건 `group_hints()`가 문장으로 짚는다."""
    out = [{"text": GK_RULE, "ok": not gk_cost(xi), "gap": gk_cost(xi), "kind": "gk"}]
    for (kind, v), text in conds:
        # ⛔⛔ 케미는 **배치 반영값으로 판정한다**(2026-09-25). 탐색용 `chem_total`은 포지션을 무시한
        #    **상한**이라, 그대로 쓰면 머리말엔 「케미 7」이 찍히는데 체크리스트는 「✅ Min. 18」이 된다
        #    (실측: Norway v Portugal). 화면 두 곳이 서로 다른 말을 하는 것 자체가 버그다.
        c = max(0, v - chem) if (kind == "chem" and chem is not None) else cost1(xi, kind, v)
        out.append({"text": text, "ok": not c, "gap": c, "kind": kind})
    return out


def buy_specs(xi, pl, conds, pool, cheap=False):
    """⭐⭐ **무엇을 사면 제출 가능해지는가** — 칸별로 «포지션 + 클럽/리그/국적 + 등급»까지 찍는다
       (2026-09-25 사용자 지시 「어느 국적, 또는 어느 리그, 어느 팀의 어떤 포지션을 사야 제출 가능한지를
        알려줘야지」). 종전엔 「이 칸엔 CB가 설 수 있다」만 적어서 **사도 될지 알 수 없었다**.

    어떻게: 칸마다 «가상의 카드»를 세워 보고 **남은 위반이 얼마나 줄어드는지**로 고른다.
      · 후보 클럽·국적은 **지금 스쿼드에 이미 있는 값**만 쓴다 — 케미는 같은 값이 모여야 붙으므로
        스쿼드에 없는 클럽을 사면 그 카드 케미는 대개 0이다(혼자짜리).
      · 클럽을 고르면 리그는 따라온다(한 클럽은 한 리그다) — 그래서 (클럽, 리그) 쌍으로 다룬다.
      · 한 칸을 정하면 반영하고 다음 칸을 고른다(탐욕) — 케미는 모일수록 붙으므로 순서가 붙는다.
      · **자리 안 맞는 칸을 먼저** 본다(어차피 케미 0이라 바꿔도 잃을 게 없다). 그걸로 안 닫히면
        자리 맞는 칸까지 후보로 넣는다 — 「Max. 클럽 종류 4」처럼 **멀쩡히 선 사람을 바꿔야** 풀리는
        조건이 있기 때문이다.

    ⛔⛔ **목표는 케미가 아니라 「남은 위반 전체」다**(2026-09-25 실측으로 정정).
       처음엔 케미만 보고, 케미 외 조건이 하나라도 실패하면 후보를 통째로 기각했다. 그래서
       **Madrid Dreams가 제안 0건**이 됐다 — 못 맞추고 있던 조건이 `Max. Clubs in Squad: 4`라
       어떤 후보를 넣어도 그 실패가 남아 전부 탈락한 것이다. 「이미 깨져 있던 조건」과
       「내가 깬 조건」을 구분하지 못한 게 원인이라, 지금은 **위반 크기의 증감**으로 본다.

    ⚠️ OVR은 **바뀌는 사람의 OVR 근처**로 적는다 — 팀 레이팅 조건을 흔들지 않기 위해서다.
    ⚠️ 등급 C(우리 계산)다. 시세는 모른다(fut.gg가 FC27 시세를 아직 주지 않는다) — **가격은 적지 않는다**.
    ⛔ 지금 위반이 없으면 빈 목록을 돌려준다 — 살 필요가 없다."""
    fit = [p for _n, _x, _y, p, ok, _w in pl if p and ok]
    base_fail, base_cost = check(xi, conds)
    if not base_cost:
        return []
    # 칸 정보: (칸이름, 설 수 있는 포지션, 지금 선 사람, 자리 맞나) — 자리 안 맞는 칸이 먼저다.
    # ⛔ 고정 칸은 뺀다 — 그 자리는 살 수도 바꿀 수도 없다(migration 073).
    miss = sorted([(nm, want, p, ok) for nm, _x, _y, p, ok, want in pl if p and not p.get("fixed")],
                  key=lambda t: t[3])
    # 후보 축 — 스쿼드에 이미 있는 (클럽, 리그)·국적.
    # ⛔⛔ 리그는 **스쿼드 본인의 값**에서 가져온다. 보유 풀 전체를 클럽 **이름**으로 뒤지면
    #    남녀 동명 구단이 섞인다(2026-09-25 실측: Bayern München → 「Frauen-Bundesliga」,
    #    Ajax → 「Nederland Vrouwen Liga」로 붙었다). 이름 조인 금지는 불변규칙 6과 같은 이유다.
    lg_of = {p["club"]: p["league"] for p in xi if p["club"] and p["league"]}
    clubs = sorted({p["club"] for p in xi if p["club"]}, key=lambda c: -sum(1 for p in xi if p["club"] == c))
    nats = sorted({p["nation"] for p in xi if p["nation"]}, key=lambda c: -sum(1 for p in xi if p["nation"] == c))
    qual = [t for (k, v), t in conds if k in ("qual_min", "qual_exact", "ovr_max", "ovr_min", "ovr_range", "league_is")]

    # ⚠️ 케미 판정은 **배치 반영값**이어야 한다(포지션 무시 상한을 쓰면 화면과 말이 갈린다).
    #    가상 카드는 그 칸에 서는 포지션으로 만들었으니 「자리 맞는 집합」에 그대로 더하면 된다.
    def cost_of(squad, fitset):
        c = gk_cost(squad)
        for (kind, v), _t in conds:
            c += max(0, v - chem_total(fitset)) if kind == "chem" else cost1(squad, kind, v)
        return c

    # ⭐⭐ **실재하는 카드만 후보로 쓴다**(2026-10-27 사용자 지적 「슬로베니아 국적의 맨유 CB가 없으면 다른 조합을
    #    추천해야 하는 거 아니야? 실제 구매해서 완성 가능한 카드를 추천해야지」). 종전엔 (클럽 × 국적) 조합으로
    #    가상의 카드를 세워 고른 뒤 시장 후보를 **나중에** 찾아서, 존재하지 않는 카드(Man Utd·Slovenia·CB)를 처방했다.
    #    ⇒ 스쿼드에 있는 리그마다 fut.gg 시장 목록에서 그 칸 포지션의 카드를 받아 **그 카드 자체**로 위반 감소를 잰다.
    #    클럽이 스쿼드에 없어도 리그·국적 링크로 케미가 붙으므로 리그 안의 다른 클럽도 후보다.
    #    ⚠️ fut.gg 조회가 실패한 리그는 종전 가상 카드로 물러서고 `verified: False`로 표시한다(화면이 「미확인」으로 쓴다).
    floor = QUAL_FLOOR.get(_qual_tier(conds))
    lg_ids = {p["league"]: p.get("league_ea_id") for p in xi if p.get("league") and p.get("league_ea_id")}
    # ⭐⭐ **「N명 이상 ○○ 출신」 조건이 이름을 박은 클럽·리그도 후보 리그에 넣는다**(2026-11-06 사용자 지적
    #    「어느자리에 누굴 사야하는지가 안나와있네」 — Club Brugge v RSC Anderlecht가 처방 0건).
    #    종전엔 스쿼드에 이미 있는 리그만 시장을 뒤져서, 스쿼드에 없는 구단(벨기에 1부)을 요구하는 조건은 **후보가 아예 안 떴다**.
    #    ⛔ 이름 → 리그 id는 **보유 풀의 카드 행**(클럽·리그 id가 한 카드에 같이 적힌 것)으로만 푼다 — 남녀 동명 구단이 섞이면
    #       두 리그 모두 후보에 넣고, 실제로 위반이 주는지는 아래 cost_of가 판정한다(이름 조인으로 결론을 내지 않는다).
    for (kind, v), _t in conds:
        if kind != "min_from":
            continue
        for p in pool:
            if p.get("league_ea_id") and (p.get("club") in v[1] or p.get("league") in v[1]):
                lg_ids.setdefault(p["league"], p["league_ea_id"])
        for lg, lid in _league_ids_for(v[1]).items():
            lg_ids.setdefault(lg, lid)

    def candidates(want, old):
        cs, failed = [], False
        for lg, lid in lg_ids.items():
            cards = market_cards(lid, want, floor)
            if cards is None:
                failed = True
                continue
            cs += [dict(c, id=old["id"]) for c in cards if per_player_ok(c, conds)]
        if failed or not lg_ids:
            cs += [{"id": old["id"], "name": "(살 카드)", "club": cb, "league": lg_of.get(cb), "nation": na,
                    "ovr": old["ovr"], "is_special": old["is_special"], "positions": "/".join(want),
                    "best_pos": None, "verified": False} for cb in clubs for na in nats]
        return cs

    out, cur_xi, cur_fit = [], list(xi), list(fit)
    cost = cost_of(cur_xi, cur_fit)
    for nm, want, old, was_fit in miss:
        if not cost:
            break
        best = None
        # ⛔ 이미 스쿼드에 선 **선수**(base_ea_id)는 다시 살 수 없다 — 같은 선수 두 장은 제출 불가(dup_cost와 같은 축).
        #    2026-10-27 실측: RCB Thiaw를 둔 채 LCB에 Thiaw를 또 추천했다.
        taken = {p.get("who") or p.get("ea_item_id") for p in cur_xi if p["id"] != old["id"]}
        for synth in candidates(want, old):
            if synth.get("who") in taken:
                continue
            nxi = [synth if p["id"] == old["id"] else p for p in cur_xi]
            nfit = [p for p in cur_fit if p["id"] != old["id"]] + [synth]
            c2 = cost_of(nxi, nfit)
            if c2 >= cost:                           # ⛔ 줄지 않으면 제안이 아니다(같아도 안 산다)
                continue
            # 같은 감소면 ① 최근 수집 시세가 싼 카드(시세 모름은 뒤로) ② OVR이 바뀌는 사람에 가까운 카드(팀 레이팅을 덜 흔든다)
            #    ⭐ `cheap`(2026-11-06 사용자 「카드까지 아껴서 좀 더 많이 사도 되니」): 같은 감소면 **OVR 낮은 카드**부터 — 브론즈·실버가 골드보다 대개 싸다.
            key = ((c2, synth["ovr"], last_price(synth.get("ea"))) if cheap
                   else (c2, last_price(synth.get("ea")), abs(synth["ovr"] - old["ovr"])))
            if best is None or key < best[0]:
                best = (key, synth, nxi, nfit)
        if not best:
            continue
        (c2, price, _d), synth, cur_xi, cur_fit = best
        out.append({"slot": nm, "pos": want, "club": synth["club"], "league": synth["league"], "nation": synth["nation"],
                    "ovr": synth["ovr"], "replaces": old["name"], "was_fit": bool(was_fit),
                    "gain": cost - c2, "chem_after": chem_total(cur_fit),
                    "left": c2, "quality": qual, "verified": synth.get("verified", True),
                    "card": {"ea": synth["ea"], "name": synth["name"],
                             "price": price if price < 10 ** 9 else None} if synth.get("ea") else None})
        cost = c2
    # ⭐ 다 사도 안 닫히면 그 사실을 마지막 줄에 남긴다 — 「사면 된다」로 읽히면 안 된다.
    if out and cost:
        out[-1]["still"] = [t for t in check(cur_xi, conds)[0]]
    return out


def alternatives(xi, pl, conds, pool, limit=20):
    """⭐ 칸마다 **바꿔 넣어도 여전히 되는 보유 카드**를 찾는다(2026-09-25 사용자 지시
       「스쿼드 구성원 중에 대체선수가 가능한 경우는 sbc 해당 선수 포지션에 대체선수들도 목록을 보여줘」).

    왜 필요한가: 해법이 한 벌만 나오면 **아끼고 싶은 카드가 거기 끼어 있을 때** 손댈 수가 없다.
      제출하면 카드는 영구히 사라지므로 「이 자리는 저 카드로도 된다」가 실제 의사결정이다.

    무엇을 「된다」로 보나 — **바꾼 뒤 스쿼드 전체가 그대로 통과**해야 한다:
      ⑴ 그 칸에 설 수 있는 포지션일 것(아니면 케미 0이 되어 대개 케미 조건이 깨진다)
      ⑵ 1인 조건(등급·OVR·리그) 통과
      ⑶ `check()` 전항 통과 + **배치 반영 케미** 재검증
    ⛔ 「포지션만 같으면 대체」로 적지 않는다 — 클럽·리그·국적이 달라 케미가 깨지는 경우가 흔하다.
       실제로 넣어 보고 통과한 것만 목록에 넣는다(등급 C — 우리 계산).
    ⭐ 정렬은 해법과 같은 `spend_key`(특수 → 등급 → **거래불가 먼저** → OVR 낮은 순)다(2026-09-28 사용자 지시
       「대체 카드 목록도 거래불가 먼저 보이게 해줘」). 같은 값이면 덜 아까운 카드를 내는 게 낫다(가치 축은 우리가 모른다 —
       fut.gg가 FC27 시세를 주지 않는다. 그래서 「싼 순」이 아니라 「낮은 순」이라고 적는다).
    ⚠️ 한도를 8 → 20으로 올렸다(2026-09-26): OVR 낮은 순이라 **높은 카드가 잘려 나가** 「내 Kelly(86)는
       왜 안 보이나」가 됐다. 화면이 카드 그림으로 가로 스크롤해 그리므로 20장도 읽을 수 있다."""
    out, in_squad = {}, {p["id"] for p in xi}
    cands = [p for p in pool if p["id"] not in in_squad and per_player_ok(p, conds)]
    for nm, _x, _y, old, _ok, want in pl:
        if not old or old.get("fixed"):
            continue                     # ⛔ SBC가 박아 둔 카드는 바꿀 수 없다(migration 073)
        wset = set(want)
        alt = []
        for c in cands:
            if not (positions_of(c) & wset):
                continue
            trial = [c if p["id"] == old["id"] else p for p in xi]
            fail, _cost = check(trial, conds)
            if fail:
                continue
            okch, info = chem_ok(trial, conds)
            if not okch:
                continue
            alt.append((spend_key(c), {"id": c["id"], "name": c["name"], "ovr": c["ovr"], "club": c["club"],
                        "league": c["league"], "nation": c["nation"], "card": c["card_image_url"],
                        "untradeable": c["is_untradeable"], "chem": info[0] if info else None}))
        if alt:
            alt = [r for _k, r in sorted(alt, key=lambda t: t[0])]
            out[nm] = {"of": old["name"], "n": len(alt), "list": alt[:limit]}
    return out


FORM_OF = {}          # challenge_ea_id → 기록된 포메이션. main()이 채운다
CUR_FORM = [None]     # 지금 푸는 챌린지의 포메이션(없으면 None)


def chem_ok(xi, conds):
    """⛔⛔ 탐색용 `chem_total`은 **포지션을 무시**해서 실제보다 높게 나온다(상한).
       ⇒ 해를 찾으면 **배치까지 해서** 케미 조건을 다시 본다. 통과해야 진짜 해다.
       (2026-09-25: 종전엔 이 검증이 없어 「케미 26」 같은 값이 배치하면 안 나올 수 있었다.)"""
    need = [v for (k, v), _ in conds if k == "chem"]
    if not need:
        return True, None
    ch, form, pl = best_placement(xi, CUR_FORM[0])
    return ch >= max(need), (ch, form, pl)


def spend_key(p):
    """**아까운 정도**(2026-09-28 사용자 지시 「가급적이면 등급이나 오버롤이 낮은 카드를 먼저 사용」).
       작을수록 먼저 낸다: 특수 카드 → 등급(브론즈<실버<골드) → 거래 가능 → OVR 순으로 비싸다고 본다.
       ⭐ 같은 등급 안에서는 **거래불가를 먼저** 낸다(2026-09-28 사용자 지시 「거래불가 카드 먼저 쓰게 넣어줘」) —
          팔 수 있는 카드는 코인으로 바꿀 수 있어 더 아깝다. ⚠️ 등급을 넘지는 않는다(거래불가 골드 < 거래 가능 브론즈로 두지 않는다).
       ⚠️ 등급 구간은 통설(등급 D · tier_of 주석). 시세는 보지 않는다 — 보유 카드 시세는 대부분 비어 있다."""
    # ⭐ 스토리지 카드가 맨 앞이다(2026-10-02) — SBC 말고는 쓸 데가 없는 카드라 가장 덜 아깝다.
    return (int(not p.get("storage")), int(bool(p["is_special"])), tier_of(p), int(not p["is_untradeable"]), p["ovr"] or 0)


ONECLICK_MAX = 20      # 한 번에 낼 장수 상한 — EA 제한은 미확인 · fut.gg 해법기가 내는 가장 긴 조합이 20장이다(2026-12-30)


def oneclick_note(need, cards):
    """원클릭 SBC — **스토리지 카드만으로** 필요 점수를 채운다(2026-12-30 사용자 지시 「보관함도 … 해법에 쓰게」).
    점수 합이 필요치를 가장 적게 넘는 조합(같으면 장수가 적은 쪽). 클럽 카드는 섞지 않는다 — 무엇을 아낄지는 사용자 판단이다."""
    if not need:
        return "필요 점수 미상"
    cards = [p for p in cards if p.get("storage") and p.get("score")]
    best = {0: ()}                                         # 점수 합 → 가장 적은 장수의 조합
    for p in cards:
        for s, c in list(best.items()):
            t = s + p["score"]
            if s < need and len(c) < ONECLICK_MAX and (t not in best or len(best[t]) > len(c) + 1):
                best[t] = c + (p,)
    hit = min((s for s in best if s >= need), default=None)
    if hit is None:
        return f"필요 {need:,}점 — 스토리지 {ONECLICK_MAX}장 이내로는 부족(최대 {max(best):,}점)"
    by = {}
    for p in best[hit]:
        by[p["ovr"]] = by.get(p["ovr"], 0) + 1
    return (f"필요 {need:,}점 — 📦 스토리지 {len(best[hit])}장으로 {hit:,}점: "
            + " · ".join(f"{o} {n}장" for o, n in sorted(by.items(), reverse=True)))


def cheapen(xi, cands, conds, n_fixed):
    """찾은 해를 **덜 아까운 카드로 한 자리씩 바꿔** 내려간다 — 조건·배치 케미가 그대로 통과할 때만 받는다.
       탐색(solve)은 「통과하는 첫 11명」을 돌려주므로 여기서 쓸데없이 높은 카드를 걷어낸다.
       ⚠️ 한 자리씩 바꾸는 탐욕 하강이라 전역 최소는 아니다(두 장을 동시에 바꿔야 풀리는 경우는 못 본다)."""
    ids = {q["id"] for q in xi}
    order = sorted((c for c in cands), key=spend_key)
    for _pass in range(3):
        moved = False
        # 가장 아까운 자리부터 본다
        for i in sorted(range(n_fixed, len(xi)), key=lambda j: spend_key(xi[j]), reverse=True):
            cur = spend_key(xi[i])
            for alt in order:
                if spend_key(alt) >= cur:
                    break
                if alt["id"] in ids:
                    continue
                trial = xi[:i] + [alt] + xi[i + 1:]
                _f, c2 = check(trial, conds)
                if c2 or not chem_ok(trial, conds)[0]:
                    continue
                ids.discard(xi[i]["id"]); ids.add(alt["id"])
                xi, moved = trial, True
                break
        if not moved:
            break
    # ⭐ 두 장 동시 교체 — 케미로 묶인 두 자리를 **같은 클럽/리그/국적의 싼 두 장**으로 바꿔야 내려가는 경우가 있다.
    #    무작위로 시도하되 받는 조건은 같다(조건·배치 케미 통과 + 합계가 줄 때만).
    rng = random.Random(len(xi) * 7919 + sum(q["id"] for q in xi))
    total = lambda x: tuple(map(sum, zip(*(spend_key(p) for p in x[n_fixed:]))))   # noqa: E731
    cheap = order[:max(22, len(order) // 2)]
    for _ in range(1500):
        if len(xi) - n_fixed < 2:
            break
        i, j = rng.sample(range(n_fixed, len(xi)), 2)
        a_, b_ = rng.sample(cheap, 2)
        if a_["id"] in ids or b_["id"] in ids:
            continue
        trial = list(xi)
        trial[i], trial[j] = a_, b_
        if total(trial) >= total(xi):
            continue
        _f, c2 = check(trial, conds)
        if c2 or not chem_ok(trial, conds)[0]:
            continue
        ids -= {xi[i]["id"], xi[j]["id"]}; ids |= {a_["id"], b_["id"]}
        xi = trial
    return xi


N_OPTS = 3      # 저장하는 해의 수 — 화면에서 골라 완료 처리한다


def solve(pool, conds, size, tries, rng, fixed=()):
    """무작위 재시작 + **위반 크기를 줄이는** 국소 교체.
       ⛔ 못 찾았다고 「불가능」이 아니다 — 최적 보장이 없는 탐색이라 보고에 그렇게 적는다."""
    # ⭐ SBC가 박아 둔 카드는 **내가 고르는 게 아니라 이미 스쿼드에 있다**(migration 073) —
    #    인원에서 빼고 뽑되, 조건 검사·케미에는 항상 함께 넣는다.
    fixed = list(fixed)
    pick = size - len(fixed)
    cands = [p for p in pool if per_player_ok(p, conds)]
    if pick <= 0 or len(cands) < pick:
        return None, cands, None
    best, found = None, []
    KEEP = 30                       # 모을 해의 수 — 많을수록 덜 아까운 해를 찾지만 느려진다
    # ⭐⭐ **싼 쪽부터 찾는다**(2026-09-28 사용자 지시 「등급이나 오버롤이 낮은 카드를 먼저 사용」).
    #    재시작마다 후보를 덜 아까운 순으로 **좁은 창**에서 뽑고 점점 넓힌다(15% → 100%).
    #    ⛔ 해를 찾고 나서 내리는 것(cheapen)만으로는 안 된다 — 비싼 카드끼리 케미로 묶인 해는
    #       한 장씩 바꾸면 케미가 무너져 못 내려온다(실측: 48번에 89 Ewa Pajor가 남았다).
    ranked = sorted(cands, key=spend_key)
    for t in range(tries):
        # ⚠️ 앞 절반만 창을 넓히고 뒤 절반은 전체로 돈다 — 전부 좁게 돌면 어려운 챌린지를 놓친다(실측: 48번 못 찾음).
        w = min(len(ranked), max(pick * 2, int(len(ranked) * min(1.0, 0.15 + 0.85 * t / max(1, tries // 2)))))
        win = ranked[:w]
        xi = fixed + rng.sample(win, pick)
        fail, cost = check(xi, conds)
        if not cost:
            ok_ch, info = chem_ok(xi, conds)
            if ok_ch:
                found.append(list(xi))
                if len(found) >= KEEP:
                    break
                continue
            # ⛔ 조건표는 통과했는데 **배치하면 케미가 모자란** 경우 — 그 사실을 보고에 남긴다
            #    (2026-09-25: 안 남겨서 「남은 위반 0인데 실패」라는 읽을 수 없는 보고가 나왔다).
            need = max(v for (k, v), _ in conds if k == "chem")
            fail, cost = [f"배치 후 케미 {info[0]} < 필요 {need} ({info[1]} 기준 · 포지션이 맞아야 케미가 붙는다)"], 1
        for _ in range(400):
            i = len(fixed) + rng.randrange(pick)      # ⛔ 고정 카드는 교체 대상이 아니다
            alt = rng.choice(win)
            if any(alt["id"] == q["id"] for q in xi):
                continue
            trial = xi[:i] + [alt] + xi[i + 1:]
            f2, c2 = check(trial, conds)
            if c2 <= cost:                       # 같아도 받는다 — 평지를 건너야 빠져나온다
                xi, fail, cost = trial, f2, c2
            if not cost:
                ok_ch, info = chem_ok(xi, conds)
                if ok_ch:
                    break
                need = max(v for (k, v), _ in conds if k == "chem")
                fail, cost = [f"배치 후 케미 {info[0]} < 필요 {need} ({info[1]} 기준)"], 1
        # ⭐ **가장 가까운 해의 11명을 함께 들고 나간다**(2026-09-25 사용자 지시
        #    「못 풀더라도 현재 스쿼드 기준으로 채울 수 있는 선수들을 채우고」).
        #    종전엔 위반 목록만 남기고 그 11명을 버려서 「무엇까지는 됐나」를 볼 수 없었다.
        if not cost and chem_ok(xi, conds)[0]:
            found.append(list(xi))
            if len(found) >= KEEP:
                break
            continue
        if best is None or cost < best[1]:
            best = (fail, cost, list(xi))
    if found:
        # ⭐ 해를 여러 개 모아 각각 내려 본 뒤 **가장 덜 아까운 것**을 고른다(2026-09-28).
        #    첫 해 하나만 내리면 무작위 탐색이 처음 닿은 곳에 묶인다 — 실측: 48번이 OVR 합 851→900으로 **올랐다**.
        outs = [cheapen(x, cands, conds, len(fixed)) for x in found]
        # ⭐⭐ **해를 3개까지 돌려준다 — 팀 레이팅 낮은 순**(2026-11-02 사용자 지시 「해가 여러 개 나오면 전체 스쿼드
        #    레이팅이 낮은 순으로 3개 정도 제공해주고 내가 그중에서 … 선택해서 완료 처리」). 같은 카드 묶음은 하나로 센다.
        #    첫째가 기본 해법이다(겹침 방지 `taken`·대체 카드·구매 처방은 첫째 기준).
        spend = lambda x: tuple(map(sum, zip(*(spend_key(p) for p in x[len(fixed):]))))   # noqa: E731
        #    ⚠️ 내린 해(outs)끼리는 같은 묶음으로 수렴하기 쉽다(Pumpkin Seeds 30해 → 1묶음) — 내리기 전 해(found)도 후보에 둔다.
        uniq = {}
        for x in outs + found:
            uniq.setdefault(frozenset(p["id"] for p in x), x)
        opts = sorted(uniq.values(), key=lambda x: (team_rating([p["ovr"] for p in x]), spend(x)))[:N_OPTS]
        return opts, cands, None
    return None, cands, best


# ── 구매 후보 (2026-09-25 사용자 지시 「구매해야 하는 포지션은 가격이 저렴한 선수로 제안」) ──
#   ⛔ 시장 전체를 우리가 들고 있지 않다 — `player_card_prices`는 관리 4팀 카드뿐이다.
#      ⇒ fut.gg 목록 API로 **그 챌린지 조건에 맞는 카드**를 받아 `currentDbPrice`로 싼 순으로 고른다.
#   ⚠️ 가격은 fut.gg 집계 시세다(등급 MEDIUM) — 실제 이적시장 호가와 다를 수 있다.
#   ⚠️ 시세 미형성(hasPrice=0)은 **0원이 아니라 모름**이다 — 제안에서 뺀다.
FUTGG = "https://www.fut.gg/api/fut"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)", "Accept": "application/json"}


def _get(url):
    import urllib.request
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)


# ⛔ 그룹 조건(클럽·리그·국적 편중)은 **아무 싼 카드나 사서 풀리지 않는다** — 어느 축을 채워야 하는지가 답이다.
#    카드 목록을 던지면 「이걸 사면 된다」로 오독되므로, 그런 조건은 **문장으로** 짚는다.
GROUP_HINT = {
    ("same", "Min"):  "같은 {f} 선수를 더 확보해야 한다 — 아무 싼 카드나로는 안 풀린다",
    ("same", "Max"):  "한 {f}에 쏠린 인원을 줄여야 한다 — 다른 {f} 카드가 필요하다",
    ("distinct", "Min"): "{f} 종류를 더 늘려야 한다",
    ("distinct", "Max"): "{f} 종류를 줄여야 한다 — 이미 쓰는 {f}에서 더 사 모아야 한다",
    ("distinct", "Exact"): "{f} 종류를 정확히 맞춰야 한다",
}
FIELD_KR = {"club": "클럽", "league": "리그", "nation": "국적",
            "Clubs": "클럽", "Leagues": "리그", "Nationalities": "국적"}


def group_hints(fails, conds):
    """못 맞춘 조건 중 **그룹 축**을 골라 사람이 읽을 조언으로 바꾼다."""
    out = []
    for (kind, v), text in conds:
        if text not in fails:
            continue
        if kind == "same":
            mode, _k, f = v
            out.append((text, GROUP_HINT[("same", mode)].format(f=FIELD_KR.get(f, f))))
        elif kind == "distinct":
            mode, fld, _k = v
            out.append((text, GROUP_HINT[("distinct", mode)].format(f=FIELD_KR.get(fld, fld))))
        elif kind == "chem":
            out.append((text, "케미가 모자란다 — 같은 클럽·리그·국적을 묶어야 오른다"))
        elif kind == "rating":
            out.append((text, "팀 레이팅이 모자란다 — OVR 높은 카드가 필요하다"))
    return out


QUAL_FLOOR = {0: None, 1: 65, 2: 75}      # 등급 하한 → OVR 하한(통설 D — 브론즈 ≤64 · 실버 65–74 · 골드 75+)


def _qual_tier(conds):
    return max([v for (k, v), _ in conds if k == "qual_min"] or [0])


_NATION_ID = {}


def _nation_id(name, pool):
    """국적 이름 → EA id. ⛔ 이름표가 DB에 없다 — 같은 국적의 **보유 카드 정의**(fut.gg)에서 읽어 캐시한다."""
    if not name:
        return None
    if name not in _NATION_ID:
        _NATION_ID[name] = None
        for p in pool:
            if p.get("nation") == name and p.get("ea_item_id"):
                try:
                    d = _get(f"{FUTGG}/player-item-definitions/27/{p['ea_item_id']}/")
                    _NATION_ID[name] = ((d.get("data") or d).get("nationEaId"))
                except Exception:
                    pass
                break
    return _NATION_ID[name]


_MARKET = {}
_PRICE = {}


def _league_ids_for(names):
    """조건이 이름으로 박은 클럽·리그 → {리그 이름: 리그 EA id}. 카드 표(player_card_items)에서 같은 행의 값으로만 잇는다.
       보유 풀에 그 구단 카드가 하나도 없을 때(지금 Club Brugge처럼) 쓰는 경로다."""
    c = connect_db(DB, timeout=120)
    q = ",".join("?" * len(names))
    rows = c.execute(f"""SELECT DISTINCT league, league_ea_id FROM player_card_items
                         WHERE game_version='FC27' AND league_ea_id IS NOT NULL AND (club IN ({q}) OR league IN ({q}))""",
                     (*names, *names)).fetchall()
    c.close()
    return {lg: lid for lg, lid in rows if lg}


def last_price(ea):
    """그 카드의 **가장 최근 수집 시세**(`player_card_prices`) — 없으면 10**9(정렬 뒤로).
       ⚠️ 그날 시세가 아니다 — 서명 가격 API가 막힌 날(Cloudflare)에도 고르는 데 쓰는 보조값이다."""
    if not ea:
        return 10 ** 9
    if ea not in _PRICE:
        c = connect_db(DB, timeout=120)
        r = c.execute("""SELECT price FROM player_card_prices WHERE game_version='FC27' AND ea_item_id=? AND has_price=1
                          ORDER BY pulled DESC LIMIT 1""", (ea,)).fetchone()
        c.close()
        _PRICE[ea] = r[0] if r and r[0] is not None else 10 ** 9
    return _PRICE[ea]


def market_cards(league_ea, want, floor=None, pages=8):
    """한 리그에서 칸 포지션(want)에 설 수 있는 **시장 카드**(fut.gg 목록) — buy_specs의 후보 정본.
       ⛔ SBC·오브젝티브·진화 카드는 살 수 없고, 아이콘·히어로는 케미 규칙이 달라 뺀다.
       조회 실패면 None(빈 목록과 구분한다 — 「없다」와 「모른다」는 다르다)."""
    key = (league_ea, tuple(want), floor)
    if key not in _MARKET:
        pos_id = {v: k for k, v in GEN_POS.items()}
        q = f"sorts=overall&leagues={league_ea}&positions={','.join(str(pos_id[x]) for x in want if x in pos_id)}"
        if floor:
            q += f"&overall__gte={floor}"
        out = []
        try:
            for page in range(1, pages + 1):
                d = _get(f"{FUTGG}/players/v2/27/?{q}&page={page}")
                for x in d.get("data") or []:
                    if x.get("isSbc") or x.get("isObjective") or x.get("isEvolutionPlayerItem") or x.get("isIcon") or x.get("isHero"):
                        continue
                    ps = [x.get("position")] + list(x.get("alternativePositions") or [])
                    if not set(ps) & set(want):
                        continue
                    out.append({"ea": x["eaId"], "who": x.get("basePlayerEaId") or x["eaId"], "name": x.get("commonName") or f"{x.get('firstName','')} {x.get('lastName','')}".strip(),
                                "club": (x.get("club") or {}).get("name"), "league": (x.get("league") or {}).get("name"),
                                "nation": (x.get("nation") or {}).get("name"), "ovr": x.get("overall"),
                                "is_special": bool(x.get("isSpecial")), "positions": "/".join(p for p in ps if p), "best_pos": None})
                if not d.get("next"):
                    break
        except Exception:
            out = None
        _MARKET[key] = out
    return _MARKET[key]


def market_for(spec, pool, qual_floor=None, limit=2):
    """⭐ 칸 처방(buy_specs의 한 줄 — 포지션·클럽/리그·국적·OVR)에 맞는 **실제 시장 카드와 시세**를 붙인다
       (2026-10-09 사용자 지시 「해법 없는 SBC는 적절한 사야 하는 카드로 구성 · 시세도 수집」).
       fut.gg 목록 API는 클럽 필터가 없다(clubs·club·clubIds 전부 무시 — 실측) ⇒ 리그·국적·포지션·OVR로 좁히고
       **클럽은 응답에서 이름으로 거른다**(같은 리그 안이라 남녀 동명 구단 혼선이 없다).
       시세는 서명 가격 API(`collect_futgg_prices.signed_price`)로 받고 `player_card_prices`에 적는다."""
    from scripts.collect_futgg_prices import signed_price, Challenge, RateLimited
    pos_id = {v: k for k, v in GEN_POS.items()}
    q = ["sorts=overall"]
    lg = next((p.get("league_ea_id") for p in pool if p.get("league") == spec.get("league") and p.get("league_ea_id")), None)
    if lg:
        q.append(f"leagues={lg}")
    nid = _nation_id(spec.get("nation"), pool)
    if nid:
        q.append(f"nations={nid}")
    pids = [pos_id[x] for x in (spec.get("pos") or []) if x in pos_id]
    if pids:
        q.append("positions=" + ",".join(map(str, pids)))
    lo = max(qual_floor or 0, (spec.get("ovr") or 0) - 2)
    q.append(f"overall__gte={lo}&overall__lte={(spec.get('ovr') or 99) + 3}")
    try:
        d = _get(f"{FUTGG}/players/v2/27/?" + "&".join(q))
    except Exception:
        return []
    allx = d.get("data") or []
    items = [x for x in allx if not spec.get("club") or ((x.get("club") or {}).get("name") == spec["club"])][:6]
    club_ok = True
    if not items and spec.get("club"):
        # 같은 클럽 카드가 시장 목록에 없으면 **리그·국적만 맞는 카드**로 물러선다(클럽 링크는 잃고 리그·국적 링크는 남는다)
        items, club_ok = allx[:6], False
    out, rows = [], []
    blocked = False
    for x in items:
        cur, why = None, "blocked"
        if not blocked:
            try:
                cur, why = signed_price(27, x["eaId"])
            except (Challenge, RateLimited):
                blocked = True                  # 봇 검사·속도 제한은 우회하지 않는다 — 시세만 비우고 카드는 남긴다(2026-10-27:
                                                #   종전엔 여기서 break해 카드까지 버려 화면이 「목록에 없다」로 오독했다)
        price = (cur or {}).get("price") if why == "ok" else None
        if why == "ok":
            rows.append(("FC27", x["eaId"], None, price, int(price is not None), None, (cur or {}).get("platform") or "ps5",
                         "fut.gg 서명 가격 API (sbc_solve 시장 후보)", "MEDIUM — fut.gg 집계 시세(실제 호가와 다를 수 있다)"))
        out.append({"ea": x["eaId"], "name": x.get("commonName") or f"{x.get('firstName','')} {x.get('lastName','')}".strip(),
                    "ovr": x.get("overall"), "pos": x.get("position"), "club": (x.get("club") or {}).get("name"),
                    "price": price, "club_ok": club_ok})
    if rows:
        import datetime as _dt
        c2 = connect_db(DB, timeout=120)
        c2.executemany("""INSERT INTO player_card_prices(game_version, ea_item_id, player_id, price, has_price, momentum, platform,
                            source, confidence, pulled) VALUES(?,?,?,?,?,?,?,?,?,?)
                          ON CONFLICT(game_version, ea_item_id, platform, pulled) DO UPDATE SET
                            price=excluded.price, has_price=excluded.has_price""",
                       [r + (_dt.date.today().isoformat(),) for r in rows])
        c2.commit(); c2.close()
    out.sort(key=lambda r: r["price"] if r["price"] is not None else 10 ** 9)
    return out[:limit]


def buy_candidates(conds, want, limit=6):
    """조건을 만족하는 **싼 카드**를 fut.gg에서 찾는다. want = 몇 명이 필요한가."""
    q = []
    for (kind, v), _ in conds:
        if kind == "ovr_max": q.append(f"overall__lte={v}")
        elif kind == "ovr_min": q.append(f"overall__gte={v}")
        elif kind == "ovr_range": q.append(f"overall__gte={v[0]}&overall__lte={v[1]}")
        elif kind == "qual_exact" and v == 0: q.append("overall__lte=64")
        elif kind == "qual_exact" and v == 1: q.append("overall__gte=65&overall__lte=74")
        elif kind == "qual_min" and v == 2: q.append("overall__gte=75")
    # ⭐ `sorts=overall`이 **오름차순**이다(2026-09-25 실측: 75,75,75… / `-overall`이면 95,95,94…).
    #    ⛔ 빼면 fut.gg 기본 정렬(인기순으로 보임)이 와서 88~90 아이콘이 「싼 후보」로 찍힌다.
    q.append("sorts=overall")
    try:
        d = _get(f"{FUTGG}/players/v2/27/?" + "&".join(q or ["overall__lte=64"]))
    except Exception as e:
        return [], f"시세 조회 실패({type(e).__name__})"
    ids = [x["eaId"] for x in (d.get("data") or [])][:40]
    if not ids:
        return [], "조건에 맞는 카드를 못 찾았다"
    # ⭐⭐ 시세는 **서명 가격 API**로 받는다(2026-10-09 사용자 지시 「해법 없는 SBC는 사야 하는 카드로 · 시세도 수집」).
    #    ⛔ 종전엔 목록 API의 `hasPrice`·`currentDbPrice`를 읽었는데 **그 두 필드는 항상 false/null이다**
    #       (collect_futgg_prices.py 머리말 · 2026-10-09 재확인) — 「FC27 시세가 아직 없다」는 설명이 붙어
    #       구매 후보가 늘 「시세없음 · OVR 낮은 순」으로 나갔다. 정본 조회는 `collect_futgg_prices.signed_price` 하나다.
    #    ⚠️ 카드당 2요청 · 예산(90/10분)을 쓰므로 **OVR 낮은 순 상위 12장만** 값을 받는다.
    #    ⭐ 받은 값은 `player_card_prices`에 적는다(같은 표·같은 키) — 다음 화면·회차가 재사용한다.
    from scripts.collect_futgg_prices import signed_price, Challenge, RateLimited
    meta = {x["eaId"]: x for x in (d.get("data") or [])}
    out, rows, stop = [], [], None
    for ea in ids[:12]:
        x = meta[ea]
        price = None
        if not stop:
            try:
                cur, why = signed_price(27, ea)
                price = (cur or {}).get("price") if why == "ok" else None
                if why == "ok":
                    rows.append(("FC27", ea, None, price, int(price is not None), None, (cur or {}).get("platform") or "ps5",
                                 "fut.gg 서명 가격 API (sbc_solve --buy)", "MEDIUM — fut.gg 집계 시세(실제 호가와 다를 수 있다)"))
            except (Challenge, RateLimited) as e:
                stop = f"시세 조회 중단({type(e).__name__}) — 봇 검사·속도 제한은 우회하지 않는다"
        out.append({"name": x.get("commonName") or x.get("lastName"), "ovr": x.get("overall"), "ea": ea,
                    "price": price, "nation": (x.get("nation") or {}).get("name"),
                    "league": (x.get("league") or {}).get("name"), "club": (x.get("club") or {}).get("name")})
    if rows:
        import datetime as _dt
        c2 = connect_db(DB, timeout=120)
        c2.executemany("""INSERT INTO player_card_prices(game_version, ea_item_id, player_id, price, has_price, momentum, platform,
                            source, confidence, pulled) VALUES(?,?,?,?,?,?,?,?,?,?)
                          ON CONFLICT(game_version, ea_item_id, platform, pulled) DO UPDATE SET
                            price=excluded.price, has_price=excluded.has_price""",
                       [r + (_dt.date.today().isoformat(),) for r in rows])
        c2.commit(); c2.close()
    priced = [r for r in out if r["price"] is not None]
    if priced:
        out.sort(key=lambda r: r["price"] if r["price"] is not None else 10 ** 9)
        return out[:max(limit, want)], stop
    out.sort(key=lambda r: r["ovr"] or 99)
    return out[:max(limit, want)], (stop or "⚠️ 시세를 하나도 받지 못했다 — OVR 낮은 순으로 대신 보인다(판단값 D)")

LOCK = Path("/tmp/tactics-sbc-solve.lock")
_lock_fh = None


def lock_status():
    """지금 해법 계산이 돌고 있나 — 화면이 「계산 중」을 띄우려고 묻는다(2026-11-06 · serve.py `/api/sbc_status`).
       잠금을 잠깐 잡아 보고 바로 놓는다. 반환: (돌고 있나, 「pid N · 시작 HH:MM:SS」)."""
    import fcntl
    with open(LOCK, "a+") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            fh.seek(0)
            return True, fh.read().strip()
        fcntl.flock(fh, fcntl.LOCK_UN)
        return False, ""


def _lock(if_idle):
    """⛔⛔ **해법 계산은 한 번에 하나만 돈다**(2026-11-06 — 화면 「다시 풀기」를 여러 번 눌러 같은 계산 6개가 동시에 돌았다).
       같은 DB에 동시에 쓰고 CPU를 나눠 모두 느려진다. 부르는 경로(화면 버튼 · 제출 뒤 재계산 · 클럽 싱크)가 여럿이라
       잠금은 **여기 한 곳**에 둔다(불변규칙 13 ①).
       - 기본: 앞 계산이 끝날 때까지 **기다렸다가** 돈다 — 제출·포메이션 입력 뒤라면 앞 계산은 바뀐 데이터를 못 봤다.
       - `--if-idle`(화면 버튼): 돌고 있으면 새로 띄우지 않고 「이미 계산 중」으로 끝낸다(종료 코드 3).
       ⭐ 프로세스가 죽으면 운영체제가 잠금을 푼다(flock) — 남은 잠금 파일 때문에 막히는 일은 없다."""
    global _lock_fh
    import fcntl
    import os
    import time
    _lock_fh = open(LOCK, "a+")
    try:
        fcntl.flock(_lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        _lock_fh.seek(0)
        who = _lock_fh.read().strip() or "?"
        if if_idle:
            print(f"⏳ 이미 SBC 해법을 계산 중이다({who}) — 새로 띄우지 않았다. 끝나면 화면에 새 해법이 반영된다(다시 누르지 않아도 된다).")
            sys.exit(3)
        print(f"⏳ 다른 SBC 해법 계산이 끝나기를 기다린다({who})…", flush=True)
        fcntl.flock(_lock_fh, fcntl.LOCK_EX)
    _lock_fh.seek(0); _lock_fh.truncate()
    _lock_fh.write(f"pid {os.getpid()} · 시작 {time.strftime('%H:%M:%S')}"); _lock_fh.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", default="FC27")
    ap.add_argument("--set", type=int, help="세트 ea_id 하나만")
    # ⛔⛔ **탐색 횟수는 한 곳에만 둔다**(2026-09-25). 종전엔 여기 400 · `fut_club.py`가 500이라
    #    **부르는 경로에 따라 같은 챌린지가 「달성 가능」과 「못 찾음」으로 갈렸다**(실측: Norway v
    #    Portugal이 400에선 못 찾고 500에선 풀렸다). 값을 옮겨 적지 말고 이 기본값을 쓴다.
    ap.add_argument("--tries", type=int, default=6000)   # 2026-11-02 1200→6000 · Pumpkin Seeds(8인·케미 22)를 1200회로는 못 찾았다
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--include-evolved", action="store_true",
                    help="진화 선수도 후보에 넣는다(기본은 제외 — 진화 카드는 팔지 않는다는 규칙)")
    ap.add_argument("--save", action="store_true", help="판정 결과를 fc_sbc_solutions에 적는다(화면이 읽는다)")
    ap.add_argument("--include-squad", action="store_true",
                    help="활성 스쿼드(선발+교체) 선수도 후보에 넣는다. 기본은 **제외**한다 — 쓰고 있는 카드다")
    ap.add_argument("--buy", action="store_true", help="보유분으로 안 되는 챌린지에 **싼 구매 후보**를 붙인다(fut.gg 조회)")
    ap.add_argument("--protect-club", nargs="*", default=["Aston Villa"],
                    help="SBC에 내지 않을 클럽(기본 아스톤 빌라 — 내 팀 축이라 소모하면 안 된다). "
                         "--protect-club 만 쓰면 보호 없음")
    ap.add_argument("--if-idle", action="store_true",
                    help="이미 다른 계산이 돌고 있으면 기다리지 않고 「이미 계산 중」으로 끝낸다(화면 버튼용 · 종료 코드 3)")
    a = ap.parse_args()
    _lock(a.if_idle)
    rng = random.Random(a.seed)

    con = connect_db(DB)
    con.row_factory = sqlite3.Row
    pool = [dict(r) for r in con.execute("""
        SELECT c.id, COALESCE(i.name_kr, c.name) name, COALESCE(c.current_ovr, i.ovr) ovr,
               i.nation, i.league, i.club, i.positions, i.best_pos, i.card_image_url,
               -- ⭐ 아이콘·히어로 케미(2026-09-25) — 규칙을 박지 않고 fut.gg 값을 그대로 쓴다.
               i.chem_extra, COALESCE(i.is_icon,0) is_icon, COALESCE(i.is_hero,0) is_hero,
               """ + full_chem_sql("c", "i") + """ full_chem,
               COALESCE(i.is_special,0) is_special,
               c.is_untradeable, c.ea_item_id, i.base_ea_id who, i.league_ea_id, i.rarity_name rarity
          FROM fut_club_players c LEFT JOIN player_card_items i
            ON i.ea_item_id=c.ea_item_id AND i.game_version=?
         WHERE c.status='owned' AND COALESCE(c.current_ovr, i.ovr) IS NOT NULL
           -- ⛔ 임대 카드는 SBC에 못 낸다(migration 088 · 2026-09-28 사용자 지적 「아자르는 임대카드」).
           --    옵션으로 두지 않는다 — 넣으면 제출이 안 되는 해법이 나올 뿐이다.
           AND COALESCE(c.is_loan, 0) = 0""", (a.game,))]
    n_loan = con.execute("SELECT COUNT(*) FROM fut_club_players WHERE status='owned' AND is_loan=1").fetchone()[0]
    if n_loan:
        print(f"⛔ 임대 카드 {n_loan}장 제외 — SBC에 낼 수 없다")
    # ⭐⭐ **활성 스쿼드는 기본 제외**(2026-09-25 사용자 지시 「내 활성 스쿼드의 선수들은 SBC 구성할 때 제외」).
    #    지금 쓰고 있는 11+12명을 SBC에 넣어 버리면 팀이 무너진다 — 넣고 싶으면 --include-squad.
    squad_ids = {r[0] for r in con.execute(
        "SELECT ea_item_id FROM fut_squad_slots WHERE ea_item_id IS NOT NULL")}
    in_squad = [p for p in pool if p["ea_item_id"] in squad_ids]
    if not a.include_squad:
        pool = [p for p in pool if p["ea_item_id"] not in squad_ids]
        print(f"⛔ 활성 스쿼드 {len(in_squad)}명 제외 — 남은 후보 {len(pool)}장 (넣으려면 --include-squad)")
    # ⭐⭐ **보호 클럽**(2026-09-25 사용자 지시 「아스톤 빌라 선수는 제외하고 재구성」).
    #    ⛔ 빌라는 이 저장소의 주 팀 축이다 — SBC에 내면 감독 재현·처방 대조에 쓰던 카드가 사라진다.
    #       활성 스쿼드 밖이라도 빼는 이유가 그것이다(실측: 빌라 25장 중 활성 밖이 5장).
    if a.protect_club:
        prot = [p for p in pool if p["club"] in a.protect_club]
        pool = [p for p in pool if p["club"] not in a.protect_club]
        print(f"⛔ 보호 클럽 {'·'.join(a.protect_club)} {len(prot)}명 제외 — 남은 후보 {len(pool)}장")
    # ⭐⭐ **진화 선수는 SBC에 내지 않는다**(2026-09-25 사용자 지시 「진화한 선수는 sbc 목록에서 제외해줘」).
    #    ⛔ 새 규칙이 아니라 이미 있던 규칙을 판정에 반영하는 것이다 — 클럽 싱크 런북의
    #       「**진화한 선수는 판매하지 않는다**」와 같은 축이고, 거기서도 EA 목록에서 사라진 진화 선수를
    #       자동 처분하지 않는 근거로 쓰인다. 진화는 되돌릴 수 없고 그 카드에만 붙어 있어 제출하면 사라진다.
    #    ⚠️ `is_void=1`(적용된 적 없음으로 확정된 로그)은 세지 않는다 — 실제로 진화하지 않은 카드다.
    if not a.include_evolved:
        evo = {r[0] for r in con.execute(
            "SELECT DISTINCT club_player_id FROM v_evo_log_active")}
        gone = [p for p in pool if p["id"] in evo]
        pool = [p for p in pool if p["id"] not in evo]
        if gone:
            print(f"🧬 진화 선수 {len(gone)}명 제외({'·'.join(p['name'] for p in gone)}) — 남은 후보 {len(pool)}장")
    # ⭐⭐ **SBC 스토리지 카드**(2026-10-02 사용자 지시 「sbc 해법 찾을 때 내 sbc 스토리지 선수도」 · migration 095).
    #    ⛔ 위 제외(활성 스쿼드·보호 클럽·진화)는 **클럽 카드 기준**이다 — 스토리지에 같은 선수의 중복본이 있어도
    #       그건 팀에서 쓰는 카드가 아니다 ⇒ 제외 단계가 끝난 뒤에 붙인다.
    #    ⭐ id는 **음수**(−스토리지 id)다 — 클럽 원장 id와 섞이지 않게(제출·화면이 이 부호로 가른다).
    stor = [dict(r) for r in con.execute("""
        SELECT -s.id id, COALESCE(i.name_kr, s.name) name, i.ovr, i.nation, i.league, i.club, i.positions, i.best_pos,
               i.card_image_url, i.chem_extra, COALESCE(i.is_icon,0) is_icon, COALESCE(i.is_hero,0) is_hero,
               """ + full_chem_sql(None, "i") + """ full_chem,
               COALESCE(i.is_special,0) is_special, 1 is_untradeable, s.ea_item_id, 1 storage, i.grading_score score, i.base_ea_id who, i.rarity_name rarity
          FROM fut_sbc_storage s JOIN player_card_items i ON i.ea_item_id=s.ea_item_id AND i.game_version=s.game_version
         WHERE s.status='stored' AND s.game_version=? AND i.ovr IS NOT NULL""", (a.game,))]
    if stor:
        pool += stor
        print(f"📦 SBC 스토리지 {len(stor)}장 추가 — 가장 먼저 쓴다(SBC에만 쓸 수 있는 카드)")
    miss = [p["name"] for p in pool if not p["club"] or not p["league"] or not p["nation"]]
    print(f"후보 카드 {len(pool)}장" + (f" · ⚠️ 클럽/리그/국적 결손 {len(miss)}장은 그룹 조건에서 빠진다: "
                                        f"{', '.join(miss[:5])}{' …' if len(miss) > 5 else ''}" if miss else ""))

    q = """SELECT s.name set_name, s.set_ea_id, s.category, s.end_time, s.is_repeatable,
                  ch.challenge_ea_id, ch.name, ch.requirements_text, ch.awards_text, ch.challenge_type, ch.score_requirement
             FROM fc_sbc_challenges ch JOIN fc_sbc_sets s
               ON s.set_ea_id=ch.set_ea_id AND s.pulled=ch.pulled AND s.game_version=ch.game_version
            WHERE ch.game_version=? AND ch.pulled=(SELECT MAX(pulled) FROM fc_sbc_challenges)
              AND s.is_expired=0"""
    args = [a.game]
    if a.set:
        q += " AND s.set_ea_id=?"; args.append(a.set)
    rows = [dict(r) for r in con.execute(q + " ORDER BY s.category, s.name, ch.name", args)]

    # ⭐ 이미 완료한 챌린지는 풀지 않는다(2026-09-25) — 스쿼드를 제안할 이유가 없고 탐색만 낭비다.
    #   ⛔ 「완료」는 EA·fut.gg가 주지 않는 축이라 `fut_sbc_log`(사용자 기록)가 유일한 출처다(migration 068).
    FORMS.update({r[0]: json.loads(r[1]) for r in con.execute(
        "SELECT name, slots FROM fc_formations WHERE game_version=?", (a.game,))})
    if not FORMS:
        raise SystemExit("⛔ 포메이션이 없다 — .venv/bin/python scripts/collect_futgg_formations.py 먼저 돌릴 것")
    print(f"📐 포메이션 {len(FORMS)}종 적재")
    # ⭐ 막힌 칸(migration 124 · 브릭 챌린지) — 그 칸을 뺀 **파생 포메이션**을 FORMS에 등록하고 챌린지가 그걸 쓰게 한다.
    #    키는 「3-4-3|LM,LW,RM,RW」 꼴이고, 해법 JSON에는 form_base·form_blocked로 갈라 적는다(화면은 원래 이름을 본다).
    for ch_id, fname, blk in con.execute(
            "SELECT challenge_ea_id, formation, blocked_slots FROM fc_sbc_formations WHERE game_version=?", (a.game,)):
        blocked = sorted(json.loads(blk)) if blk else []
        if blocked and fname in FORMS:
            unknown = [b for b in blocked if b not in {s["label"] for s in FORMS[fname]}]
            if unknown:
                raise SystemExit(f"⛔ 챌린지 {ch_id} 막힌 칸 {unknown}이 {fname}에 없다 — 칸 이름을 확인할 것")
            key = f"{fname}|{','.join(blocked)}"
            FORMS[key] = [s for s in FORMS[fname] if s["label"] not in blocked]
            FORM_OF[ch_id] = key
        else:
            FORM_OF[ch_id] = fname
    if FORM_OF:
        print(f"📐 포메이션 기록 {len(FORM_OF)}챌린지 — 그 안에서만 배치한다")
    # ⭐ SBC가 박아 두는 고정 카드(migration 073) — 내 보유분이 아니지만 **조건에 그대로 들어간다**.
    FIXED = {}
    for r in con.execute("""SELECT f.challenge_ea_id, f.slot, f.name, f.ovr, f.club, f.league, f.nation, f.positions,
                                   f.is_special, f.ea_item_id, i.base_ea_id who, i.rarity_name rarity
                              FROM fc_sbc_fixed f LEFT JOIN player_card_items i
                                ON i.ea_item_id=f.ea_item_id AND i.game_version=f.game_version
                             WHERE f.game_version=?""", (a.game,)):
        FIXED.setdefault(r["challenge_ea_id"], []).append(
            {"id": -(1000 + len(FIXED)), "name": r["name"], "ovr": r["ovr"], "club": r["club"],
             "league": r["league"], "nation": r["nation"], "positions": r["positions"], "best_pos": None,
             "is_special": r["is_special"], "is_untradeable": None,
             # ⛔ 거래 가능 여부·카드 아트는 **모른다** — fut.gg에 같은 선수 카드가 둘이라
             #    하나를 골라 그리면 화면이 거짓말을 한다. 텍스트로 물러선다(불변규칙 3).
             "card_image_url": None,
             "chem_extra": None, "is_icon": 0, "is_hero": 0, "ea_item_id": r["ea_item_id"], "who": r["who"], "rarity": r["rarity"],
             "fixed": True, "slot": r["slot"]})
    if FIXED:
        print("📌 고정 카드 " + " · ".join(
            f"{c}#{f['slot']} {f['name']}({f['ovr']})" for c, fs in FIXED.items() for f in fs))
    # ⭐ 감춘 챌린지는 풀지 않는다(migration 074) — 화면에 안 보이는 걸 계산할 이유가 없다.
    # ⭐ 화면에서 숨긴 세트(fut_hidden_items · migration 108)도 같이 뺀다 — 안 하는 세트가 카드를 붙잡으면
    #    다른 챌린지가 못 풀린다(2026-10-30 실측: 숨기기 전 3x 79+ Upgrade가 레나토 베이가를 잡아 Villarreal v Espanyol이 미해결).
    hid = {r[0] for r in con.execute(
        "SELECT challenge_ea_id FROM fc_sbc_hidden WHERE game_version=?", (a.game,))}
    hid |= {r[0] for r in con.execute(
        """SELECT DISTINCT c.challenge_ea_id FROM fut_hidden_items h JOIN fc_sbc_challenges c
             ON c.game_version=h.game_version AND c.set_ea_id=h.item_id
           WHERE h.game_version=? AND h.kind='sbc_set'""", (a.game,))}
    if hid:
        rows = [r for r in rows if r["challenge_ea_id"] not in hid]
        print(f"🙈 목록에서 감춘 {len(hid)}챌린지는 판정하지 않는다(사용자 판단 · migration 074)")
    done_ids = {r[0] for r in con.execute(
        "SELECT challenge_ea_id FROM fut_sbc_log WHERE game_version=?", (a.game,))}
    if done_ids:
        rows = [r for r in rows if r["challenge_ea_id"] not in done_ids]
        print(f"🏁 이미 완료한 {len(done_ids)}챌린지는 판정에서 제외 — 남은 {len(rows)}개를 푼다")
    # ⭐ **챌린지별 제외**(migration 071 · 2026-09-25 사용자 지시 「선수를 스쿼드에서 제외하고 재계산」).
    #    ⛔ 전역 제외(활성 스쿼드·보호 클럽)와 축이 다르다 — 「이번 건에는 안 쓴다」는 챌린지마다 다른 판단이다.
    EXCL = {}
    for cid, pid in con.execute(
            "SELECT challenge_ea_id, club_player_id FROM fc_sbc_exclusions WHERE game_version=?", (a.game,)):
        EXCL.setdefault(cid, set()).add(pid)
    if EXCL:
        print(f"🚫 챌린지별 제외 {sum(len(v) for v in EXCL.values())}건 / {len(EXCL)}챌린지")
    ok, no, undec, oneclick, noform = [], [], [], [], []
    # ⭐⭐ **해법끼리 카드를 겹치지 않게 나눠 준다**(2026-10-16 사용자 지적 「sbc 해법 4개에 겹치는 카드가 있어? 하나 제출하면 다시 계산해야 하잖아」).
    #    ⛔ 종전엔 챌린지마다 **같은 풀 전체**로 따로 풀어서 Marquee Matchups 4건 해법 31장 중 10장이 둘 이상에 들어갔다
    #       (Abdelkarim은 4건 전부) — 하나를 내면 나머지 해법이 깨졌다.
    #    ⇒ 앞에서 쓴 카드는 뒤 챌린지 풀에서 뺀다(`taken`). 순서: ⑴ 마감이 빠른 세트부터(곧 사라지는 SBC가 먼저 가져간다)
    #       ⑵ 같은 마감 안에선 1인 조건 통과 카드가 적은 챌린지부터(선택지가 좁은 쪽이 먼저 골라야 전체가 풀릴 확률이 높다 · 판단값).
    #    ⚠️ SBC 고정 카드(FIXED)는 내 카드가 아니라 빼지 않는다. 원클릭은 인원을 몰라 배정하지 않고 통과 수만 센다.
    def _order(r):
        conds0, bad0 = parse(json.loads(r["requirements_text"] or "[]"))
        n = len([p for p in pool if per_player_ok(p, conds0)]) if not bad0 else 10**6
        return (r["end_time"] or "9999", n)
    rows = sorted(rows, key=_order)
    taken = set()
    OPTS = {}          # 챌린지 → 해 목록(팀 레이팅 낮은 순 · 첫째 = 기본 해법)
    for r in rows:
        conds, bad = parse(json.loads(r["requirements_text"] or "[]"))
        if bad:
            undec.append((r, bad)); continue
        ex = (EXCL.get(r["challenge_ea_id"]) or set()) | taken
        pool_c = [p for p in pool if p["id"] not in ex] if ex else pool
        CUR_FORM[0] = FORM_OF.get(r["challenge_ea_id"])
        size = next((v for (k, v), _ in conds if k == "size"), None)
        if size is None:
            # ⛔ 원클릭 챌린지는 **제출 인원을 fut.gg가 주지 않는다** — 11명으로 가정하면 거짓 보고가 된다.
            #    조건은 1인 필터뿐이므로 「몇 장이 조건을 통과하나」만 센다.
            if r["challenge_type"] == "ONE_CLICK_CHALLENGE":
                oneclick.append((r, conds, [p for p in pool_c if per_player_ok(p, conds)]))
                continue
            size = 11
        # ⛔⛔ 포메이션을 모르면 풀지 않는다(2026-09-28 사용자 지시) — 추정 배치는 인게임에서 쓸 수 없다.
        if CUR_FORM[0] not in FORMS:
            noform.append((r, [p for p in pool_c if per_player_ok(p, conds)])); continue
        # ⛔⛔ **11명 미만 + 케미 조건이면 막힌 칸을 알아야 푼다**(2026-10-24 · migration 124 · Spooky Nights).
        #    인원보다 칸이 많으면 계산기가 아무 칸이나 골라 막힌 칸에 카드를 넣는다 — 케미가 칸 배치로 정해지므로 쓸 수 없는 답이 된다.
        #    ⇒ 칸 수 ≠ 인원이면 「막힌 칸 입력 필요」로 뺀다(케미 조건이 없으면 칸이 결과를 바꾸지 않으므로 그대로 푼다).
        if size < 11 and any(k == "chem" for (k, _v), _ in conds) and len(FORMS[CUR_FORM[0]]) != size:
            noform.append((r, [p for p in pool_c if per_player_ok(p, conds)], "blocked")); continue
        opts, cands, best = solve(pool_c, conds, size, a.tries, rng,
                                  fixed=FIXED.get(r['challenge_ea_id'], []))
        xi = opts[0] if opts else None
        if opts:
            OPTS[r["challenge_ea_id"]] = opts
        if xi:
            taken |= {p["id"] for p in xi if not p.get("fixed")}     # 이 해법이 쓴 내 카드 — 뒤 챌린지는 못 쓴다
        (ok if xi else no).append((r, xi, size, cands, conds, best))

    def head(r):
        return f"{r['set_name']} › {r['name']}"
    print(f"\n🧩 해법끼리 카드 겹침 없음 — 배정한 카드 {len(taken)}장(마감 빠른 세트 → 선택지 좁은 챌린지 순)")
    print(f"\n{'='*70}\n■ 달성 가능 {len(ok)} · 불가/못 찾음 {len(no)} · 원클릭 {len(oneclick)} · 판정 불가 {len(undec)} · 포메이션 입력 필요 {len(noform)}\n{'='*70}")
    for r, cs, *why in noform:
        what = "막힌 칸 미기록" if why else "포메이션 미기록"
        print(f"  📐 {head(r)} — {what}이라 풀지 않았다(조건 통과 {len(cs)}장). 화면에서 입력하면 재계산된다")
    if oneclick:
        print("\n── 원클릭 제출(점수제 — SBC마다 따로 계산해 스토리지 카드가 겹칠 수 있다) ──")
        for r, conds, cs in oneclick:
            print(f"  {'✅' if cs else '❌'} {head(r)} — 조건 통과 {len(cs)}장 · {oneclick_note(r['score_requirement'], cs)}")
    for r, xi, size, _c, _cd, _b in ok:
        aw = ", ".join(x["name"] for x in json.loads(r["awards_text"] or "[]")) or "—"
        known = FORM_OF.get(r["challenge_ea_id"])
        ch, form, pl = best_placement(xi, known)
        print(f"\n✅ {head(r)}  [{size}명 · {form_base(form)}{(' · 막힌 칸 ' + ','.join(form_blocked(form))) if form_blocked(form) else ''} · 보상 {aw} · 마감 {(r['end_time'] or '')[:10]}]")
        for nm, _x, _y, p, fit, _w in pl:
            if not p:
                continue
            print(f"     {nm:<4} {p['ovr']:>3} {p['name']:<22} {str(p['club'] or '—')[:18]:<18} "
                  f"{str(p['nation'] or '—')[:14]:<14}{'' if fit else '  ⚠️ 자리 안 맞음(케미 0)'}"
                  + ("  [거래불가]" if p["is_untradeable"] else ""))
        print(f"     └ 팀 레이팅 {team_rating([p['ovr'] for p in xi])} · 케미 {ch} (배치 반영)")
        for k, o in enumerate(OPTS.get(r["challenge_ea_id"], [])[1:], 2):
            print(f"     └ 해 {k}: 팀 레이팅 {team_rating([p['ovr'] for p in o])} · "
                  + ", ".join(f"{p['name']}({p['ovr']})" for p in sorted(o, key=lambda p: -p['ovr'])))
    for r, _x, size, cands, conds, best in no:
        CUR_FORM[0] = FORM_OF.get(r["challenge_ea_id"])
        print(f"\n❌ {head(r)}  [{size}명 필요 · 조건 통과 카드 {len(cands)}장]")
        if a.buy:
            hints = group_hints(set(best[0]) if best else set(), conds)
            for t, h in hints:
                print(f"     └ 🎯 「{t}」 → {h}")
            need = max(0, size - len(cands))
            cb, err = ([], None) if hints else buy_candidates(conds, need or 3)
            if err and not cb:
                print(f"     └ 구매 후보: {err}")
            elif cb:
                if err:
                    print(f"     └ {err}")
                print(f"     └ 💰 구매 후보:")
                for x in cb:
                    pz = f"{x['price']:>8,}코인" if x['price'] is not None else "  시세없음"
                    print(f"         {pz}  {x['ovr']:>3} {str(x['name'])[:20]:<20} "
                          f"{str(x['league'] or '')[:20]:<20} {x['nation'] or ''}")
        if len(cands) < size:
            print(f"     └ ⛔ **불가 확정** — 1인 조건(등급·OVR)을 통과하는 카드가 {len(cands)}장뿐이다.")
        elif best:
            print(f"     └ ⚠️ **못 찾음**(불가 증명 아님) — 가장 가까운 해에서 남은 위반 {best[1]}:")
        # ⭐ **충족/미충족을 둘 다 찍는다**(2026-09-25 사용자 지시) — 못 찾았다는 말만으론
        #    「어디까지는 됐나」를 알 수 없다. 미충족에는 부족분(= 몇 명 더)을 붙인다.
        part = best[2] if best else sorted(cands, key=lambda p: -p["ovr"])[:size]
        if part:
            pch = best_placement(part, FORM_OF.get(r["challenge_ea_id"]))[0]
            for c in breakdown(part, conds, pch):
                print(f"         {'✅' if c['ok'] else '⛔'} {c['text']}"
                      + ("" if c["ok"] else f"  ← {c['gap']}만큼 모자라다"))
    for r, bad in undec:
        print(f"\n⚠️ {head(r)} — 못 읽은 조건 {len(bad)}개(판정 안 함): {' / '.join(bad)}")

    if not a.save:
        print("\n(--save 를 주면 화면이 읽도록 fc_sbc_solutions에 적는다)")
        return
    import datetime as _dt
    today = _dt.date.today().isoformat()
    # ⛔⛔ **저장 직전에 풀이 그대로인지 다시 본다**(2026-10-09 실측 사고). 탐색은 수 분 걸린다 — 그 사이 화면에서
    #    SBC를 제출하면 카드가 'sbc'로 빠지는데, 이 실행은 **제출 전에 읽은 풀**로 푼 해법을 제출 후에 덮어써서
    #    이미 낸 카드가 남은 해법에 들어갔다(제출 화면이 돌린 재계산을 이 실행이 밀어냈다).
    #    ⇒ 해법에 쓴 카드 중 하나라도 지금 'owned'가 아니면 **저장하지 않고 멈춘다**(조용히 덮지 않는다).
    used = {p["id"] for r_ in ok for p in r_[1] if not p.get("storage") and isinstance(p.get("id"), int) and p["id"] > 0}
    if used:
        q = ",".join("?" * len(used))
        gone = [r_[0] for r_ in con.execute(
            f"SELECT name FROM fut_club_players WHERE id IN ({q}) AND status<>'owned'", tuple(used))]
        if gone:
            sys.exit(f"⛔ 실행 중에 보유 상태가 바뀌었다({len(gone)}장: {', '.join(gone[:6])}…) — 이 결과는 낡은 풀로 푼 것이라 "
                     "저장하지 않는다. 다시 실행할 것(python3 scripts/sbc_solve.py --save)")
    acc = con.execute("SELECT id FROM fut_accounts ORDER BY id LIMIT 1").fetchone()
    aid = acc["id"] if acc else None
    src = f"scripts/sbc_solve.py (보유 {len(pool)}장 기준, {today} 판정 · seed {a.seed} · tries {a.tries})"
    conf = ("판정 근거 등급: 조건·보상=A(fut.gg) · 카드 등급(Bronze/Silver/Gold)=D(OVR 구간 통설) · "
            "팀 레이팅 산식=D(EA 비공개·커뮤니티식) · 케미=화면과 같은 FC27 기준선. "
            "⛔ not_found는 불가 증명이 아니다 — 탐색이 최적을 보장하지 않는다.")
    rows = []
    # ⭐ `pos`를 함께 싣는다 — 화면이 **포메이션을 바꿔 미리 그릴** 때 필요하다(2026-09-25 사용자 지시
    #    「포메이션을 선택하면 포메이션이 변경돼야 정확히 고를 수 있어」). 없으면 재배치를 못 한다.
    slim = lambda p: {"id": p["id"], "name": p["name"], "ovr": p["ovr"], "club": p["club"],
                      "league": p["league"], "nation": p["nation"], "untradeable": p["is_untradeable"],
                      "pos": sorted(positions_of(p)), "card": p["card_image_url"],
                      # ⭐ SBC가 박아 둔 카드 — 화면이 ✕를 감추고 「고정」으로 표시한다.
                      **({"fixed": True} if p.get("fixed") else {}),
                      **({"storage": True} if p.get("storage") else {})}
    # ⭐ 선수별 케미를 함께 싣는다(2026-09-28 사용자 지시 「sbc 해법에 … 케미스트리 정보를 보여줘」).
    #    자리가 맞는 선수만 링크에 들고(core/chem.per_player 규약), 안 맞으면 0이다.
    def squad_of(pl):
        fit_ps = [p for _n, _x, _y, p, fit, _w in pl if p and fit]
        pc = {id(p): c for p, c in zip(fit_ps, per_player(fit_ps))}
        return [dict(slim(p), slot=nm, x=x, y=y, fit=fit, want=want, chem=pc.get(id(p), 0))
                for nm, x, y, p, fit, want in pl if p]
    def after_of(pl, buys):
        """⭐ 살 카드를 넣은 **뒤의 스쿼드**(2026-10-27 사용자 지시 「표도 살 카드 기준으로 바꿔줘」) — 화면 「선수 구성」 표가 읽는다.
           살 카드는 그 칸 포지션으로 산 것이라 자리가 맞는다(fit) · 케미는 바뀐 스쿼드로 다시 잰다."""
        if not buys:
            return None
        by = {b["slot"]: b for b in buys}
        rows_ = []
        for nm, x, y, p, fit, want in pl:
            if not p:
                continue
            b = by.get(nm)
            if b:
                p = {"id": 0, "ea": (b["card"] or {}).get("ea"), "name": (b["card"] or {}).get("name") or "(살 카드)",
                     "ovr": b["ovr"], "club": b["club"], "league": b["league"], "nation": b["nation"],
                     "is_untradeable": 0, "card_image_url": None, "positions": "/".join(b["pos"]), "best_pos": None}
                fit = True
            rows_.append((nm, x, y, p, fit, want, bool(b)))
        fit_ps = [p for _n, _x, _y, p, fit, _w, _b in rows_ if fit]
        pc = {id(p): c for p, c in zip(fit_ps, per_player(fit_ps))}
        return [dict(slim(p), slot=nm, x=x, y=y, fit=fit, want=want, chem=pc.get(id(p), 0), **({"buy": True} if bought else {}))
                for nm, x, y, p, fit, want, bought in rows_]
    bad_save = []
    for r, xi, size, cands, _cd, _b in ok:
        known = FORM_OF.get(r["challenge_ea_id"])
        CUR_FORM[0] = known          # ⭐ 아래 check·alternatives가 이 챌린지의 포메이션으로 케미를 잰다
        ch, form, pl = best_placement(xi, known)
        # ⛔⛔ **저장 직전에 다시 검증한다 — 통과 못 하면 ok로 적지 않는다**(2026-09-25 사용자 지적
        #    「노르웨이 대 포르투갈 해법이 문제의 조건을 만족하지 않고 있어」).
        #    탐색이 고른 11명과 **실제로 저장되는 배치**는 다른 단계에서 만들어진다 —
        #    그 사이에 어긋날 여지를 「조심하자」로 막지 않고 여기서 **막는다**(불변규칙 13 ③ 게이트).
        #    ⚠️ 케미는 배치에 의존하므로 `form`을 세워 놓고 재계산한다.
        fail, _c = check(xi, _cd)
        okch, _i = chem_ok(xi, _cd)
        if fail or not okch:
            bad_save.append((r["name"], fail or ["케미 미달"]))
            rows.append((a.game, r["challenge_ea_id"], today, aid, "not_found", None, None, None,
                         len(cands), "저장 직전 재검증 실패: " + " / ".join(fail or ["케미 미달"]), src, conf))
            continue
        # ⭐ 슬롯·좌표를 함께 저장한다 — 화면이 **피치 모양**으로 그린다(2026-09-25 사용자 지시
        #    「포메이션 모습으로 보여줘 · 어떤 포지션의 선수인지도 모르겠어」).
        squad = squad_of(pl)
        # ⭐ 고를 수 있는 해(2026-11-02) — 첫째가 위 기본 해법과 같다. 저장 전 재검증을 둘째·셋째에도 똑같이 건다.
        options = []
        for o in OPTS.get(r["challenge_ea_id"], [xi]):
            och, _of, opl = best_placement(o, known)
            if check(o, _cd)[0] or not chem_ok(o, _cd)[0]:
                continue
            options.append({"players": squad_of(opl), "checks": breakdown(o, _cd, och),
                            "team_rating": team_rating([p["ovr"] for p in o]), "chem": och})
        rows.append((a.game, r["challenge_ea_id"], today, aid, "ok",
                     json.dumps({"formation": form_base(form), "blocked": form_blocked(form), "formation_known": bool(known), "partial": False,
                                 "players": squad, "checks": breakdown(xi, _cd, ch), "options": options,
                                 "buy": buy_specs(xi, pl, _cd, pool),
                                 "alt": alternatives(xi, pl, _cd, pool)}, ensure_ascii=False),
                     team_rating([p["ovr"] for p in xi]), ch, len(cands), None, src, conf))
    # ⭐⭐ **못 풀어도 최선 스쿼드를 남긴다**(2026-09-25 사용자 지시 「못 풀더라도 현재 스쿼드 기준으로
    #    채울 수 있는 선수들을 채우고 / 만족한 조건과 불만족한 조건을 알려주고 / 어떤 조건을 사야 하는지」).
    #    ⛔ 이건 **제출 가능한 답이 아니다** — `partial=True`로 못박고 화면이 해법과 다르게 그린다.
    for r, _x, size, cands, conds, best in no:
        imp = len(cands) < size
        # 부분 스쿼드: 탐색이 닿은 가장 가까운 11명. 인원 자체가 모자라면(impossible) 통과 카드 전부.
        part = best[2] if best else sorted(cands, key=lambda p: -p["ovr"])[:size]
        known = FORM_OF.get(r["challenge_ea_id"])
        CUR_FORM[0] = known
        sj = None
        if part:
            # ⭐⭐ **구매 안을 여러 개 저장한다**(2026-11-06 사용자 지시 「1,2,3번 조합 화면에서 볼수 있게 해줘 해법 여러개인 경우
            #    선택할 수 있도록」). 같은 챌린지라도 ⑴ 내 카드를 얼마나 아끼나 ⑵ 살 카드를 무엇으로 고르나에 따라 처방이 갈린다
            #    (Club Brugge v RSC Anderlecht 실측: 골드 3장 섞인 5~6장 구매 ↔ 브론즈·실버 7장 구매).
            #    축 두 개를 곱한다 — 내 카드 상한(제외 설정 그대로 / OVR 74 이하) × 고르는 기준(OVR 근접 / 싼 카드 우선).
            #    정렬: 구매로 닫히는 안 → 살 장수 적은 순 → 살 카드 OVR 합 낮은 순. 첫째가 기본(화면·제출의 기본값).
            def plan_of(part_, cheap, own_cap):
                ch_, form_, pl_ = best_placement(part_, known)
                buys_ = buy_specs(part_, pl_, conds, pool, cheap=cheap)
                aft_ = after_of(pl_, buys_)
                bk = breakdown(part_, conds, ch_)
                return {"label": f"내 카드 {'OVR ' + str(own_cap) + ' 이하' if own_cap else '제외 설정 그대로'} · "
                                 f"{'싼 카드 우선' if cheap else 'OVR 근접'}",
                        "formation": form_base(form_), "blocked": form_blocked(form_), "players": squad_of(pl_),
                        "chem": ch_, "team_rating": team_rating([p["ovr"] for p in part_]),
                        "after": aft_, "after_rating": team_rating([p["ovr"] for p in aft_]) if aft_ else None,
                        "checks": bk,
                        "buy": [dict(b, market=market_for(b, pool, qual_floor=QUAL_FLOOR.get(_qual_tier(conds)))) for b in buys_],
                        "closed": bool(buys_) and not buys_[-1].get("still") and not buys_[-1].get("left"),
                        "hints": [{"text": t, "how": h} for t, h in
                                  group_hints({c["text"] for c in bk if not c["ok"]}, conds)]}
            parts = [(part, None)]
            if not imp:
                cheap_pool = [p for p in cands if p["ovr"] <= 74]
                o74, _c74, b74 = solve(cheap_pool, conds, size, max(500, a.tries // 3), rng,
                                       fixed=FIXED.get(r['challenge_ea_id'], []))
                p74 = (o74[0] if o74 else (b74[2] if b74 else None))
                if p74 and {p["id"] for p in p74} != {p["id"] for p in part}:
                    parts.append((p74, 74))
            plans, seen = [], set()
            for prt, cap in parts:
                for cheap in (False, True):
                    pn = plan_of(prt, cheap, cap)
                    sig = frozenset(str(x.get("ea") or x.get("id")) + str(x.get("slot")) for x in pn["after"] or pn["players"])
                    if sig in seen:
                        continue
                    seen.add(sig); plans.append(pn)
            plans.sort(key=lambda pn: (not pn["closed"], len(pn["buy"]) or 99, sum(b["ovr"] or 0 for b in pn["buy"])))
            plans = plans[:4]
            top = plans[0]
            ch, form = top["chem"], top["formation"]
            sj = json.dumps({"formation": top["formation"], "blocked": top["blocked"], "formation_known": bool(known), "partial": True,
                             "players": top["players"], "after": top["after"], "after_rating": top["after_rating"],
                             "checks": top["checks"], "buy": top["buy"], "hints": top["hints"],
                             "plans": plans}, ensure_ascii=False)
        rows.append((a.game, r["challenge_ea_id"], today, aid, "impossible" if imp else "not_found",
                     sj, team_rating([p["ovr"] for p in part]) if part else None,
                     ch if part else None, len(cands),
                     (f"1인 조건 통과 카드 {len(cands)}장 < 필요 {size}명" if imp
                      else "남은 위반: " + " / ".join(best[0]) if best else "해를 못 찾았다"), src, conf))
    for r, conds, cs in oneclick:
        rows.append((a.game, r["challenge_ea_id"], today, aid, "oneclick", None, None, None, len(cs),
                     "원클릭 제출 — " + oneclick_note(r["score_requirement"], cs), src, conf))
    for r, cs, *why in noform:
        rows.append((a.game, r["challenge_ea_id"], today, aid, "need_form", None, None, None, len(cs),
                     ("막힌 칸 미기록 — 인원이 11명보다 적고 케미 조건이 있어, 인게임에서 막힌 칸을 입력하기 전에는 풀지 않는다"
                      "(fut_club.py sbc_formation --blocked)") if why else
                     "포메이션 미기록 — 인게임 포메이션을 입력하기 전에는 풀지 않는다(추정 배치는 쓸 수 없다)",
                     src, conf))
    for r, bad in undec:
        rows.append((a.game, r["challenge_ea_id"], today, aid, "unparsed", None, None, None, None,
                     "못 읽은 조건: " + " / ".join(bad), src, conf))
    if bad_save:
        print(f"\n⛔ 저장 직전 재검증에서 탈락 {len(bad_save)}건 — ok로 적지 않았다(not_found로 내린다):")
        for nm, why in bad_save:
            print(f"   · {nm} — {' / '.join(why)}")
    con.executemany("""INSERT INTO fc_sbc_solutions(game_version,challenge_ea_id,pulled,account_id,verdict,
                         squad_json,team_rating,chem_total,pool_size,note,source,confidence)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                       ON CONFLICT(game_version,challenge_ea_id,pulled) DO UPDATE SET
                         verdict=excluded.verdict, squad_json=excluded.squad_json,
                         team_rating=excluded.team_rating, chem_total=excluded.chem_total,
                         pool_size=excluded.pool_size, note=excluded.note, source=excluded.source""", rows)
    con.commit()
    print(f"\n적재 {len(rows)}행 → fc_sbc_solutions ({today})")
    print("다음: python3 scripts/export.py")


if __name__ == "__main__":
    main()
