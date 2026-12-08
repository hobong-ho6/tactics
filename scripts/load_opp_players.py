#!/usr/bin/env python3
"""상대 팀 출전 선수 전원 실측 적재 (2026-12-08 신설 · migration 141 · G45).

왜 (사용자 지시 2026-12-08 「상대편 팀에 대한 지표와 데이터, 영상분석을 동일한 수준으로 수집해서 함께 비교해줘」):
  선수별 실측은 빌라 쪽만 받았다. 수집기는 같다 — `collect_event.py`에 **상대 쪽 side**를 넘기면 상대 출전 선수 전원이 나온다.
  상대 선수는 관리 4팀 `players`에 넣지 않고 경기 단위 표 `match_opp_players`에 SofaScore id로 둔다(불변규칙 7).

사용:
    .venv/bin/python scripts/collect_event.py <event_id> <상대 side: home|away> --out /tmp/opp.json
    .venv/bin/python scripts/load_opp_players.py --report <match_reports.id> --json /tmp/opp.json --dry-run
    .venv/bin/python scripts/load_opp_players.py --report <match_reports.id> --json /tmp/opp.json

⛔ 추가만(불변규칙 2): 이미 있는 (event_id, sofascore_id)를 만나면 멈춘다 — 다시 넣으려면 그 경기 행을 먼저 지운다고 보고한다.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import DB                                   # noqa: E402
from core.db import connect as connect_db             # noqa: E402  ⭐ DB 연결 정본(G36)
from core.sofascore import parse_collected  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=int, required=True)
    ap.add_argument("--json", required=True, help="collect_event.py 출력(상대 side로 수집)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    d = json.loads(Path(a.json).read_text())
    con = connect_db(DB)
    r = con.execute("""SELECT r.event_id, m.opponent FROM match_reports r LEFT JOIN matches m ON m.id=r.match_id
                       WHERE r.id=?""", (a.report,)).fetchone()
    if not r:
        sys.exit(f"⛔ match_reports #{a.report} 없음")
    if r[0] and int(r[0]) != int(d["event_id"]):
        sys.exit(f"⛔ 리포트 event_id {r[0]} ≠ 수집 JSON {d['event_id']}")
    team = d["away"] if d["side"] == "away" else d["home"]
    if r[1] and r[1].split()[0].lower() not in team.lower():
        sys.exit(f"⛔ 리포트 상대 「{r[1]}」 ≠ 수집한 쪽 「{team}」 — side를 반대로 넘겼는지 확인(상대 쪽 side를 넘긴다)")

    rows = parse_collected("\n".join(p["row"] for p in d["players"]))
    src = (f"sofascore.com/api/v1/event/{d['event_id']}/{{lineups,average-positions,player/*/heatmap}} "
           f"— collect_event.py side={d['side']}(상대) · load_opp_players.py")
    n = 0
    for p, row in zip(d["players"], rows):
        if con.execute("SELECT 1 FROM match_opp_players WHERE event_id=? AND sofascore_id=?",
                       (d["event_id"], p["sofascore_id"])).fetchone():
            sys.exit(f"⛔ 이미 적재됨: {p['name']}({p['sofascore_id']}) — 추가만 규약이라 멈춘다")
        vals = (a.report, d["event_id"], team, p["sofascore_id"], p["name"], p.get("shirt"),
                row["started"], row.get("minutes"), row.get("rating"), row["lineup_pos"], row["avg_x"], row["avg_y"],
                row["hit_points"], row["cells"], row["stats_json"], src,
                "HIGH — SofaScore lineups.statistics(빌라 player_matches와 같은 호출·같은 어휘)")
        if not a.dry_run:
            con.execute("""INSERT INTO match_opp_players(report_id,event_id,team_name,sofascore_id,name,shirt,started,minutes,
                           rating,lineup_pos,avg_x,avg_y,hit_points,cells,stats_json,source,confidence)
                           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", vals)
        n += 1
        print(f"  {'선발' if row['started'] else '교체'} {p['name']:<24} {row.get('minutes') or 0:>3}분 "
              f"평점 {row.get('rating') or '-'} · 히트맵 {row['hit_points']}점")
    if not a.dry_run:
        con.commit()
    print(f"{'(dry-run) ' if a.dry_run else ''}{team} 출전 {n}명 → match_opp_players (리포트 #{a.report})")


if __name__ == "__main__":
    main()
