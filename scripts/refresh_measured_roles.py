#!/usr/bin/env python3
"""시즌 실측 처방(kind='measured') 재집계 + 역할 1·2위·Δ 재판정 (2026-12-09 신설 · 선수 평가 ③ 갈래).

왜:
  `measured` 행은 match-watch §4가 회차마다 갱신해야 하지만, 9~10월 이후 많은 행이 멈춰 있었다
  (`[표본판정` 표식 행은 감사·G18이 건너뛰어 낡아도 드러나지 않는다). 또 역할 판정 정본이
  `core.role_stats.rank_slot`(히트맵 0.6 + 경기 스탯 0.4)으로 바뀐 뒤에도 시즌 행은 커널 단독 1위였다.

무엇을 하나 (현행 게임 버전 · 한 체제 · 한 시즌):
  ⑴ 그 팀 공식전에 뛴 선수마다 정본 포메이션 슬롯별로 포지션-순수 집계(core.aggregate · G18과 같은 조건)
  ⑵ 슬롯마다 rank_slot으로 1·2위·Δ
  ⑶ `measured` 행이 있으면 **그 행의 pos_label 슬롯**으로 표본·map25·역할·fit_sim·fit_delta·alt_role을 갱신
     (pos_label은 바꾸지 않는다 — 주 슬롯 이동은 사람이 판단한다 · 보고만)
     행이 없고 2경기+ 슬롯이 있으면 최다 출전 슬롯으로 새 행을 추가
  ⛔ slot_canon_roles · team_tactic_setups · opt: 처방은 건드리지 않는다(정본은 사용자 결정).
  ⛔ rationale은 덮지 않고 새 구간을 덧붙인다(값은 정형 열 · 산문엔 사용 경기 목록과 판정 근거만).

사용:
  .venv/bin/python scripts/refresh_measured_roles.py               # 드라이런 — 표만 출력
  .venv/bin/python scripts/refresh_measured_roles.py --json out.json
  .venv/bin/python scripts/refresh_measured_roles.py --apply
"""
import argparse
import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import DB                                       # noqa: E402
from core.aggregate import player_aggregate, club_official_sql  # noqa: E402
from core.db import connect as connect_db                 # noqa: E402
from core.game_version import current                     # noqa: E402
from core.kernel import Kernel                            # noqa: E402
from core.role_stats import Reference, rank_slot          # noqa: E402

# pos_label → 허용 pos_class — G18(scripts/gates.py G18_OK)·audit_measured_samples.OK와 같은 좁은 대응.
OK = {"GK": ("GK",), "LB": ("LB",), "RB": ("RB",), "LCB": ("LCB",), "RCB": ("RCB",), "CCB": ("CCB", "CB"),
      "LDM": ("LDM",), "RDM": ("RDM",), "CDM": ("CDM",), "LCM": ("LCM",), "RCM": ("RCM",), "CAM": ("CAM",),
      "LM": ("LM", "LAM"), "RM": ("RM", "RAM"), "ST": ("ST",), "LST": ("LST",), "RST": ("RST",)}
COMP_SQL, COMP_ARGS = club_official_sql()
ABBR = {"Premier League": "PL", "UEFA Champions League": "UCL", "EFL Cup": "EFL", "FA Cup": "FA",
        "UEFA Super Cup": "USC", "UEFA Europa League": "UEL"}


def slot_eval(con, K, ref, rid, season, pid, pos):
    allow = OK[pos]
    ph = ",".join("?" * len(allow))
    # ⭐ G18 재집계와 같은 WHERE(팀 필터 없음) — 그래야 갱신한 map25가 게이트에서 그대로 재현된다.
    where = f"season=? AND minutes>=45 AND {COMP_SQL} AND pos_class IN ({ph})"
    params = (season, *COMP_ARGS, *allow)
    agg = player_aggregate(pid, where=where, params=params)
    if not agg:
        return None
    rows = [dict(r) for r in con.execute(
        f"SELECT * FROM player_matches WHERE player_id=? AND cells IS NOT NULL AND hit_points>=15 AND {where} "
        "ORDER BY date", (pid, *params))]
    rk = rank_slot(K, ref, con, rid, pos, agg["map25"], rows)
    a, b = rk[0], rk[1]
    return dict(pos=pos, n=agg["n"], minutes=agg["minutes"], avg_rating=agg["avg_rating"], map25=agg["map25"],
                used=[f"{r['date']}({ABBR.get(r['competition'], r['competition'])})" for r in rows],
                role=a["role"], focus=a["focus"], kernel=round(a["kernel"], 3),
                stats=None if a["stats"] is None else round(a["stats"], 3), score=round(a["score"], 3),
                alt=f"{b['role']}/{b['focus']}", alt_score=round(b["score"], 3),
                delta=round(a["score"] - b["score"], 3), tags=a["tags"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--team", default="AVL")
    ap.add_argument("--season", default="2026-27")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--json", help="전 슬롯 결과를 JSON으로 저장(리포트 원료)")
    a = ap.parse_args()

    con = connect_db(DB)
    con.row_factory = sqlite3.Row
    gv = current(con)
    rid, = con.execute("SELECT id FROM regimes WHERE team_code=? AND end IS NULL", (a.team,)).fetchone()
    form, = con.execute("SELECT formation FROM slots WHERE regime_id=? AND is_canon=1 LIMIT 1", (rid,)).fetchone()
    slots = [r[0] for r in con.execute("SELECT pos FROM slots WHERE regime_id=? AND formation=? ORDER BY sort_order",
                                       (rid, form))]
    canon = {r[0]: f"{r[1]}/{r[2]}" for r in con.execute(
        "SELECT pos, role_id, focus FROM slot_canon_roles WHERE regime_id=? AND formation=? AND game_version=?",
        (rid, form, gv))}
    K, ref = Kernel(gv), Reference(con)
    pids = [r[0] for r in con.execute(
        f"SELECT player_id FROM player_matches WHERE team_code=? AND season=? AND minutes>0 AND {COMP_SQL} "
        "GROUP BY player_id ORDER BY SUM(minutes) DESC", (a.team, a.season, *COMP_ARGS))]

    today = date.today().isoformat()
    out, ups, ins = [], 0, 0
    for pid in pids:
        nm = con.execute("SELECT COALESCE(name_kr, name) FROM players WHERE id=?", (pid,)).fetchone()[0]
        ev = [e for e in (slot_eval(con, K, ref, rid, a.season, pid, p) for p in slots if p in OK) if e]
        cur = con.execute("SELECT id, pos_label, role_id, focus, fit_sim, sample_n FROM prescriptions "
                          "WHERE player_id=? AND regime_id=? AND season=? AND game_version=? AND kind='measured'",
                          (pid, rid, a.season, gv)).fetchone()
        top = max(ev, key=lambda e: e["minutes"]) if ev else None
        target = None
        if cur and cur["pos_label"] in OK:
            target = next((e for e in ev if e["pos"] == cur["pos_label"]), None)
        elif not cur:
            target = top
        out.append(dict(pid=pid, name=nm, canon=canon, slots=ev,
                        main_pos=top["pos"] if top else None,
                        row=dict(cur) if cur else None, target_pos=target["pos"] if target else None))
        if not target:
            continue
        seg = (f"[{today} 선수 평가 재집계 · scripts/refresh_measured_roles.py] {a.season} 클럽 공식전 포지션-순수"
               f"({target['pos']}) {target['n']}경기 {target['minutes']}분 — 45분+·hp15+ · 역할 = core.role_stats.rank_slot "
               f"합산(커널 {target['kernel']} · 스탯 {target['stats']} · 합산 {target['score']}) · 2위 {target['alt']} "
               f"{target['alt_score']} · Δ {target['delta']}{' (무결정 구간)' if target['delta'] <= 0.05 else ''} · "
               f"정본 {canon.get(target['pos'], '-')} · 사용 경기 {target['n']}건: {' '.join(target['used'])}")
        if a.apply:
            if cur:
                con.execute("""UPDATE prescriptions SET map25=?, role_id=?, focus=?, fit_sim=?, sample_n=?,
                                      avg_rating=?, minutes=?, fit_delta=?, alt_role=?,
                                      rationale=COALESCE(rationale || char(10) || char(10), '') || ?
                               WHERE id=?""",
                            (target["map25"], target["role"], target["focus"], target["kernel"], target["n"],
                             target["avg_rating"], target["minutes"], target["delta"], target["alt"], seg, cur["id"]))
                ups += 1
            else:
                x, y = con.execute("SELECT x, y FROM slots WHERE regime_id=? AND formation=? AND pos=?",
                                   (rid, form, target["pos"])).fetchone()
                con.execute("""INSERT INTO prescriptions(player_id, regime_id, season, game_version, kind, pos_label,
                                      x, y, role_id, focus, map25, fit_sim, sample_n, avg_rating, minutes, rationale,
                                      starter, fit_delta, alt_role)
                               VALUES(?,?,?,?, 'measured', ?,?,?,?,?,?,?,?,?,?,?,0,?,?)""",
                            (pid, rid, a.season, gv, target["pos"], x, y, target["role"], target["focus"],
                             target["map25"], target["kernel"], target["n"], target["avg_rating"], target["minutes"],
                             seg, target["delta"], target["alt"]))
                ins += 1

    for o in out:
        r = o["row"]
        print(f"{o['name']:<10} 행 {('#' + str(r['id']) + ' ' + r['pos_label']) if r else '(없음)':<12} 주 슬롯 {o['main_pos'] or '-'}")
        for e in o["slots"]:
            mark = "◀" if e["pos"] == o["target_pos"] else " "
            print(f"   {mark}{e['pos']:<4} n{e['n']:<3}{e['minutes']:>5}분  1위 {e['role']}/{e['focus']} "
                  f"={e['score']}  2위 {e['alt']} ={e['alt_score']}  Δ{e['delta']}  정본 {canon.get(e['pos'], '-')}")
    if a.json:
        Path(a.json).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.apply:
        con.commit()
        print(f"\n✅ 반영 — 갱신 {ups}행 · 추가 {ins}행 ({gv} · regime {rid} · {a.season})")
    else:
        print("\n드라이런이다. 반영하려면 --apply")


if __name__ == "__main__":
    main()
