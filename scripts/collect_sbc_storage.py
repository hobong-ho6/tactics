#!/usr/bin/env python3
"""SBC 스토리지 수집 — fut.gg GG Club의 스토리지 화면을 원장(fut_sbc_storage)에 맞춘다(2026-12-30 신설).

왜 (사용자 지시 2026-12-30 「fut.gg SBC 보관함도 싱크 때 자동으로 읽어 해법에 쓰게」): 종전엔 화면에서 한 장씩 손으로 등록했다.
⚠️ 공개 클럽 경로(`/api/gg-club/<클럽>/players/`)는 스토리지를 안 준다(2026-12-30 실측 — `is_in_sbc_storage=true`는 404,
   전량 1113장에도 0장). 로그인된 화면에만 있다 ⇒ **브라우저 단계**다. 화면의 카드 링크만 읽고 토큰은 건드리지 않는다.

사용:
    .venv/bin/python scripts/collect_sbc_storage.py --snippet            # 스토리지 탭에서 실행할 JS
    .venv/bin/python scripts/collect_sbc_storage.py --file /tmp/sbc-storage-YYYYMMDD.json
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import DB                                        # noqa: E402
from core.db import connect as connect_db                  # noqa: E402  ⭐ DB 연결 정본

TODAY = dt.date.today().isoformat()
GAME = "FC27"
SNIPPET = r"""(async () => {
  // 카드마다 링크가 둘이다: /players/…/27-<EA 카드 id>/ · /gg-club/<클럽>/players/<보유 번호>/ — 화면 순서가 같다.
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  for (let n = -1, i = 0; i < 20 && n !== document.links.length; i++) { n = document.links.length; scrollTo(0, document.body.scrollHeight); await sleep(500); }
  const cards = []; let ea = null;
  for (const a of document.querySelectorAll('a[href]')) {
    const h = a.getAttribute('href');
    const c = h.match(/^\/players\/.*\/27-(\d+)\/?$/), g = h.match(/^\/gg-club\/[^/]+\/players\/(\d+-\d+)\/?$/);
    if (c) ea = +c[1];
    if (g) { cards.push([ea, g[1]]); ea = null; }
  }
  const total = +(document.body.innerText.match(/Cards\s+(\d+)\s+Item Score/) || [])[1];
  const empty = document.body.innerText.includes('Nothing is in your SBC Storage');
  return JSON.stringify({total, cards, empty});
})()"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snippet", action="store_true")
    ap.add_argument("--file")
    ap.add_argument("--club", default="ho6")
    a = ap.parse_args()
    out = f"/tmp/sbc-storage-{TODAY.replace('-', '')}.json"
    if a.snippet:
        print(f"// 로그인된 https://www.fut.gg/gg-club/{a.club}/sbc-storage/ 탭에서 실행 — 반환 문자열을 그대로 파일에 쓴다")
        print(SNIPPET)
        print(f"\n── 셸 ──\n.venv/bin/python scripts/collect_sbc_storage.py --file {out}")
        return
    if not a.file:
        ap.error("--snippet 또는 --file")

    d = json.loads(Path(a.file).read_text(encoding="utf-8"))
    cards = {gg: ea for ea, gg in d["cards"]}
    # ⛔ 덜 읽은 목록을 넣으면 나머지가 「뺐다」로 적힌다 — 화면의 장수와 정확히 같을 때만 쓴다.
    # 0장은 화면이 「비었다」고 직접 적었을 때만 받는다(2027-01-02 — 44장 전부 클럽으로 옮긴 회차).
    if (not cards and not d.get("empty")) or None in cards.values() or not (len(cards) == len(d["cards"]) == d["total"]):
        sys.exit(f"⛔ 화면은 {d['total']}장인데 {len(cards)}장을 읽었다 — 쓰지 않는다(스토리지 탭이 다 열린 뒤 다시 실행)")

    from scripts.collect_ggclub import API, get
    from scripts.fut_club import _ensure_card
    synced = get(f"{API}/{a.club}/summary/", {"User-Agent": "Mozilla/5.0", "Accept": "application/json",
                                              "Referer": f"https://www.fut.gg/gg-club/{a.club}/"})["data"]["lastDataSyncAt"]
    # EA 데이터의 한국 날짜 — 그날 이후 SBC에 쓴 카드는 목록에 아직 보여도 되살리지 않는다.
    synced_day = dt.datetime.fromisoformat(synced.replace("Z", "+00:00")).astimezone(dt.timezone(dt.timedelta(hours=9))).date().isoformat()

    con = connect_db(DB)
    acc = con.execute("SELECT id FROM fut_accounts ORDER BY id LIMIT 1").fetchone()[0]
    rows = con.execute("SELECT id, ea_item_id, name, status, used_at, gg_player_id FROM fut_sbc_storage "
                       "WHERE account_id=? AND game_version=?", (acc, GAME)).fetchall()
    known = {r[5]: r for r in rows if r[5]}
    manual = [r for r in rows if not r[5] and r[3] == "stored"]        # 화면에서 손으로 등록한 행 — 같은 카드면 이어 준다
    src = f"fut.gg GG Club SBC 스토리지 화면(EA 싱크 {synced}, collect_sbc_storage.py)"
    new = back = 0
    for gg, ea in cards.items():
        r = known.get(gg) or next((m for m in manual if m[1] == ea), None)
        if r is None:
            _ensure_card(con, ea, GAME)
            nm = con.execute("SELECT name_kr FROM player_card_items WHERE game_version=? AND ea_item_id=?", (GAME, ea)).fetchone()[0]
            con.execute("INSERT INTO fut_sbc_storage(account_id, game_version, ea_item_id, name, added_at, source, gg_player_id, synced_at) "
                        "VALUES(?,?,?,?,?,?,?,?)", (acc, GAME, ea, nm, TODAY, src, gg, TODAY))
            new += 1
            continue
        if r in manual:
            manual.remove(r)
        if r[3] == "used" and r[4] >= synced_day:
            continue
        back += r[3] != "stored"
        con.execute("UPDATE fut_sbc_storage SET status='stored', used_challenge_ea_id=NULL, used_at=NULL, gg_player_id=?, synced_at=? "
                    "WHERE id=?", (gg, TODAY, r[0]))
    gone = [r for r in rows if r[3] == "stored" and (r in manual or (r[5] and r[5] not in cards))]
    con.executemany("UPDATE fut_sbc_storage SET status='removed', notes=COALESCE(notes||' · ','')||? WHERE id=?",
                    [(f"{TODAY} 스토리지 목록에 없다(SBC 제출 또는 클럽으로 옮김)", r[0]) for r in gone])
    con.commit()
    n, score, noscore = con.execute(
        "SELECT COUNT(*), SUM(i.grading_score), SUM(i.grading_score IS NULL) FROM fut_sbc_storage s LEFT JOIN player_card_items i "
        "ON i.ea_item_id=s.ea_item_id AND i.game_version=s.game_version WHERE s.status='stored' AND s.game_version=?", (GAME,)).fetchone()
    print(f"📦 SBC 스토리지 {n}장 · {score or 0:,}점 (EA 싱크 {synced}) — 신규 {new} · 복원 {back} · 빠짐 {len(gone)}"
          + (f" · ⚠️ 점수 미상 {noscore}장" if noscore else ""))
    print("다음: .venv/bin/python scripts/sbc_solve.py --save")


if __name__ == "__main__":
    main()
