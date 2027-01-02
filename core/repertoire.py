"""선수별 소화 가능 역할표 — 정본 (2027-01-03 신설).

왜(사용자 지시 2027-01-03 「각 선수별 소화할 수 있는 역할을 정리하면 그에 맞춰 스쿼드를 조합할 수도 있을 것」 ·
「포지션의 다양성과 같은 포지션을 맡더라도 역할을 다양하게 수행하는 것을 모두 고려」):
  감독이 누구를 어느 자리에 세웠는가는 의도의 1차 근거다. 그래서 자리는 **감독이 세운 선발 자리**
  (`match_player_prescriptions.pos_label` · starter=1)로 묶는다 — 평균 위치로 추정한 `pos_class`가 아니다
  (잭슨은 ST 선발인데 평균 위치 때문에 9경기가 왼쪽 미드로 집계됐다 · reports/research/2027-01-03-emery-intent-vs-role-method.md §1.5).

두 축:
  · 자리 다양성 — 선발한 자리 수(`pos_type`)
  · 역할 다양성 — 같은 자리에서 경기별 1위 역할의 분포(`role_mix`) · 격차가 뚜렷한 경기에서 2번 이상 나온 다른 역할(`alts`)

역할 판정은 `core.role_stats.rank_slot`(히트맵 0.6 + 경기 스탯 0.4)만 쓴다 — 여기서 다시 구현하지 않는다.
저장하지 않는다: export가 부를 때마다 DB에서 계산한다(경기 수집 뒤 낡을 수 없게).
"""
from collections import Counter, defaultdict

from core.aggregate import aggregate_rows, club_official_sql
from core.role_stats import MIN_MIN, rank_slot

__all__ = ["build", "DECIDED", "LOW_POSS", "CONF"]

DECIDED = 0.05      # 1·2위 격차가 이보다 커야 「뚜렷한 경기」 — docs/30 7단계의 무결정 경계와 같은 값
LOW_POSS = 45.0     # 팀 점유 이 값 이하 = 저점유 경기(상황형 판정)
MIN_HP = 15         # 히트포인트 하한(core.classify.MIN_HIT_POINTS와 같은 규약)
CONF = ((8, "높음"), (4, "중간"), (2, "낮음"))   # 그 자리 판정 경기 수 → 확신
GROUPS = (("수비형 미드(좌·우)", ("LDM", "RDM")), ("2선(좌·중·우)", ("LM", "CAM", "RM")),
          ("풀백(좌·우)", ("LB", "RB")), ("센터백(좌·우)", ("LCB", "RCB")))


def _key(d):
    return f"{d['role']}/{d['focus']}"


def _season_top(kernel, ref, con, regime_id, pos, rows):
    agg = aggregate_rows([(r["cells"], r["rating"], r["minutes"], r["avg_x"], r["avg_y"]) for r in rows])
    return rank_slot(kernel, ref, con, regime_id, pos, agg["map25"], rows)


def build(con, regime_id, team_code, season, game_version, kernel, ref):
    """→ dict(n_matches, slots=[pos…], players=[…], by_slot={pos: […]}, combos=[…]) · 선발 기록이 없으면 None.
    con은 row_factory 무관(열 이름으로 다시 묶는다)."""
    comp_sql, comp_args = club_official_sql()
    comp_sql = comp_sql.replace("competition", "pm.competition").replace("team_code NOT", "pm.team_code NOT")
    cur = con.execute(f"""
        SELECT DISTINCT mp.pos_label AS _pos, COALESCE(p.name_kr, p.name) AS _name, m.possession AS _poss,
               m.result AS _result, pm.*
        FROM match_player_prescriptions mp
        JOIN match_reports r ON r.id = mp.report_id
        JOIN matches m ON m.id = r.match_id
        JOIN player_matches pm ON pm.match_id = r.match_id AND pm.player_id = mp.player_id
        JOIN players p ON p.id = mp.player_id
        WHERE r.regime_id = ? AND r.team_code = ? AND pm.team_code = ? AND pm.season = ? AND mp.starter = 1
          AND {comp_sql}
        ORDER BY pm.date""", (regime_id, team_code, team_code, season, *comp_args))
    names = [c[0] for c in cur.description]
    recs = [dict(zip(names, t)) for t in cur.fetchall()]
    if not recs:
        return None
    slot_rows = con.execute(
        "SELECT pos, slot_type FROM slots WHERE regime_id=? AND is_canon=1 ORDER BY sort_order", (regime_id,)).fetchall()
    slot_type = dict(slot_rows)
    canon = {r[0]: f"{r[1]}/{r[2]}" for r in con.execute(
        "SELECT c.pos, c.role_id, c.focus FROM slot_canon_roles c JOIN slots s ON s.regime_id=c.regime_id "
        "AND s.formation=c.formation AND s.pos=c.pos AND s.is_canon=1 WHERE c.regime_id=? AND c.game_version=?",
        (regime_id, game_version))}

    groups = defaultdict(list)
    for r in recs:
        groups[(r["player_id"], r["_pos"])].append(r)

    by_player = defaultdict(list)
    for (pid, pos), rs in groups.items():
        e = dict(player_id=pid, label=rs[0]["_name"], pos=pos, starts=len(rs),
                 minutes=sum(r["minutes"] or 0 for r in rs), canon=canon.get(pos), top=None)
        rated = [r["rating"] for r in rs if r["rating"]]
        e["rating"] = round(sum(rated) / len(rated), 2) if rated else None
        ok = [r for r in rs if (r["minutes"] or 0) >= MIN_MIN and (r["hit_points"] or 0) >= MIN_HP and r["cells"]]
        e["n"] = len(ok)
        e["confidence"] = next((lab for n, lab in CONF if len(ok) >= n), "자리만 확인")
        if pos in slot_type and slot_type[pos] != "GK" and len(ok) >= 2:
            rk = _season_top(kernel, ref, con, regime_id, pos, ok)
            e.update(top=_key(rk[0]), score=round(rk[0]["score"], 3), delta=round(rk[0]["score"] - rk[1]["score"], 3),
                     second=_key(rk[1]), map25=aggregate_rows(
                         [(r["cells"], r["rating"], r["minutes"], r["avg_x"], r["avg_y"]) for r in ok])["map25"])
            if e["canon"]:
                cs = next((d["score"] for d in rk if _key(d) == e["canon"]), None)
                e["canon_gap"] = None if cs is None else round(rk[0]["score"] - cs, 3)
            # 역할 다양성 — 경기마다 따로 판정
            mix, dec = Counter(), Counter()
            for r in ok:
                one = rank_slot(kernel, ref, con, regime_id, pos, r["map25"], [r])
                mix[one[0]["role"]] += 1
                if one[0]["score"] - one[1]["score"] > DECIDED:
                    dec[_key(one[0])] += 1
            e["role_mix"] = mix.most_common()
            e["decided"] = dec.most_common()
            e["alts"] = [k for k, n in dec.most_common() if k != e["top"] and n >= 2]
            # 상황형 — 저점유 경기와 그 밖 경기의 시즌 1위가 다르다
            lo = [r for r in ok if r["_poss"] is not None and r["_poss"] <= LOW_POSS]
            hi = [r for r in ok if r["_poss"] is not None and r["_poss"] > LOW_POSS]
            if len(lo) >= 2 and len(hi) >= 2:
                tl = _key(_season_top(kernel, ref, con, regime_id, pos, lo)[0])
                th = _key(_season_top(kernel, ref, con, regime_id, pos, hi)[0])
                e["by_possession"] = dict(low=tl, low_n=len(lo), high=th, high_n=len(hi), differs=tl != th)
        by_player[pid].append(e)

    players = []
    for pid, es in by_player.items():
        es.sort(key=lambda e: -e["starts"])
        field = [e for e in es if slot_type.get(e["pos"]) != "GK"]
        if not field:
            continue
        real = sum(1 for e in field if e["starts"] >= 2)
        players.append(dict(player_id=pid, label=es[0]["label"], starts=sum(e["starts"] for e in field),
                            n_pos=len(field), pos_type="다자리형" if real >= 2 else "한자리형",
                            emergency=len(field) - real if real < 2 else 0, slots=field))
    players.sort(key=lambda p: -p["starts"])

    by_slot = {}
    for pos, st in slot_rows:
        if st == "GK":
            continue
        cands = sorted((e for es in by_player.values() for e in es if e["pos"] == pos), key=lambda e: -e["starts"])
        by_slot[pos] = [dict(player_id=e["player_id"], label=e["label"], starts=e["starts"], top=e.get("top"),
                             delta=e.get("delta"), confidence=e["confidence"]) for e in cands]

    # 실제로 같이 선 조합 — 경기별 선발 자리표
    xi, res = defaultdict(dict), {}
    for r in recs:
        xi[r["match_id"]][r["_pos"]] = r["_name"]
        res[r["match_id"]] = (r["_result"], r["venue"])
    gf = dict(con.execute("""SELECT match_id, SUM(side='v') - SUM(side!='v') FROM match_events
                             WHERE kind IN ('goal','own_goal','penalty_goal') GROUP BY match_id"""))
    combos = []
    for title, labs in GROUPS:
        c = defaultdict(lambda: [0, 0, 0])
        for mid, d in xi.items():
            if all(lab in d for lab in labs):
                diff = gf.get(mid, 0) or 0
                c[tuple(d[lab] for lab in labs)][0 if diff > 0 else 1 if diff == 0 else 2] += 1
        rows = sorted(c.items(), key=lambda kv: -sum(kv[1]))
        combos.append(dict(title=title, slots=list(labs),
                           rows=[dict(players=list(k), n=sum(v), w=v[0], d=v[1], l=v[2]) for k, v in rows if sum(v) >= 2]))
    return dict(n_matches=len(xi), season=season, game_version=game_version, decided=DECIDED, low_poss=LOW_POSS,
                slots=[p for p, st in slot_rows if st != "GK"], canon=canon, players=players, by_slot=by_slot, combos=combos)
