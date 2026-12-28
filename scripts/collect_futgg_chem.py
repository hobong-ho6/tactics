#!/usr/bin/env python3
"""보유 카드의 fut.gg 케미 스타일 신호 수집 (2026-09-21 신설, 사용자 지시).

무엇을 받나 — fut.gg 선수 페이지의 케미 스타일 격자에서 스타일 19종마다:
  ⑴ **AcceleRATE 배지**(C/E/L) — 그 스타일을 붙였을 때의 가속 타입.
     ⚠️ 이것은 「케미 등급」이 아니다(2026-09-21 실측 확정 — migration 055 주석).
  ⑵ **커뮤니티 투표 비율**(%) — 투표가 있는 스타일만. 없으면 NULL(0이 아니다).

⭐ Playwright로 **셸에서 직접** 돈다 — 브라우저 MCP도 에이전트 컨텍스트도 거치지 않는다
   (docs/30: 브라우저→localhost 전송이 ERR_BLOCKED_BY_CLIENT로 막혀 1,285행을 컨텍스트로 나른 전례).
⛔ curl·WebFetch로는 안 된다 — 이 격자는 클라이언트 렌더라 정적 HTML에 없다.
⚠️ fut.gg에 부담을 주지 않도록 페이지마다 쉰다. 로그인은 필요 없다(공개 페이지).

⭐ 증분 수집(2026-10-20) — 기본은 ⑴ 관측이 없는 카드(신규 보유) ⑵ 마지막 관측이 오래된 카드 순으로
   **예산(--budget, 기본 30장)만** 연다. 종전 전수(215장 · 15분 48초)는 98%가 「변화 없음 연장」이었다.
   안 연 카드는 last_seen을 늘리지 않는다(관측하지 않은 것을 관측했다고 쓰지 않는다) — export가 카드별 최신 행을 읽는다.
   오늘 이미 관측한 카드는 건너뛴다. 전수는 --all.

사용:
    .venv/bin/python scripts/collect_futgg_chem.py --dry-run
    .venv/bin/python scripts/collect_futgg_chem.py                # 신규 + 오래된 순 30장
    .venv/bin/python scripts/collect_futgg_chem.py --all          # 보유 전체
    .venv/bin/python scripts/collect_futgg_chem.py --items 236987 227174
"""
import argparse
import datetime as dt
import sqlite3
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DB = ROOT / "db" / "tactics.db"
from core.chem_signals import prev_obs, upsert   # noqa: E402 — 「바뀐 행만 저장」 정본(migration 106)
from core.db import connect as connect_db  # noqa: E402  ⭐ DB 연결 정본(대기·작성 중 표시)

ACCEL = {"C": "Controlled", "E": "Explosive", "L": "Lengthy"}


def accel_of(badge, unknown):
    """배지 → AcceleRATE. ⛔ **모르는 배지를 조용히 NULL로 떨구지 않는다**(2026-09-27 감사).

    종전엔 `ACCEL.get(badge)` 하나라 ⑴ 배지가 없다 ⑵ 처음 보는 배지다 가 **둘 다 NULL**이었다.
    EA가 가속 타입을 늘리면 그 사실이 「결손」으로 둔갑해 아무도 모르게 지나간다
    (시세의 `platform or "console"`과 같은 유형 — 모르는 값을 기본값으로 지어내는 자리).
    ⇒ 없으면 NULL, 아는 배지는 이름, **모르는 배지는 `?<원문>`으로 남긴다**(값을 잃지 않는다).
       ⭐ `?`가 붙은 값은 G30이 커밋을 막는다 — 보고만으로는 묻힌다.
    """
    if not badge:
        return None                       # 배지 없음 — 정상적인 결손이다
    if badge in ACCEL:
        return ACCEL[badge]
    unknown[badge] = unknown.get(badge, 0) + 1
    return f"?{badge}"

# 페이지에서 격자와 투표 목록을 한 번에 뽑는다. 구조는 2026-09-21 실측(div.rounded 타일 + 투표 바).
JS = """() => {
  const out = {tiles: [], votes: [], accel: null};
  const t = document.body.innerText.replace(/\\s+/g, ' ');
  const m = t.match(/AcceleRATE\\s+(\\w+)/);
  out.accel = m ? m[1] : null;
  /* ⚠️ 'Basic' 이름으로 격자를 찾으면 **골키퍼를 통째로 놓친다**(2026-09-21 실증: 11장 전부 GK 실패).
     GK 페이지의 스타일은 `GK Basic · Wall · Glove · Shield · Cat` 5종이다.
     이름이 아니라 **구조**(이름 p + C/E/L 배지)로 타일을 찾는다 — 필드·GK 양쪽에 통한다. */
  const tiles = [...document.querySelectorAll('div.rounded')].filter(d =>
    d.querySelector('p') && d.lastElementChild && /^[CEL]$/.test((d.lastElementChild.textContent || '').trim()));
  if (tiles.length) {
    const grid = tiles[0].parentElement;
    out.tiles = [...grid.children].map(x => {
      const p = x.querySelector('p'), b = x.lastElementChild;
      return [p ? p.textContent.trim() : null, b ? b.textContent.trim() : null];
    }).filter(r => r[0]);
  }
  // 투표 바 — 「이름 … 45%」 행. 퍼센트 span이 있는 행만 센다.
  for (const row of document.querySelectorAll('div.flex.flex-row.items-center.gap-2')) {
    const spans = row.querySelectorAll('span');
    if (spans.length < 3) continue;
    const pct = [...spans].map(s => s.textContent.trim()).find(v => /^\\d+(\\.\\d+)?%$/.test(v));
    if (!pct) continue;
    const name = [...spans].map(s => s.textContent.trim())
      .find(v => v && !/%$/.test(v) && /^[A-Za-z][A-Za-z .'-]*$/.test(v));
    if (name) out.votes.push([name, parseFloat(pct)]);
  }
  return out;
}"""


class Blocked(Exception):
    """fut.gg가 Cloudflare 차단 페이지를 냈다 — 카드 탓이 아니므로 회차를 멈춘다(우회하지 않는다)."""


MAX_FAILS = 3   # 연속 실패 상한 — 차단이 아니어도(경로·구조 변경) 30장 × 대기 시간을 다 쓰지 않는다


def load(pg, url):
    """페이지를 열고 격자·투표가 **다 그려진 뒤** JS 결과를 돌려준다.
    ⭐ 종전엔 고정 2.2초를 기다렸다(카드당 3.4초의 대부분). 격자는 즉시 그려지지만 투표는 별도 응답
       `/api/fut/players/27/<id>/chemistry-style/`(top3ChemistryStyles)을 받은 뒤 그려진다(2026-10-20 실측) —
       그 응답이 말하는 투표 수만큼 화면에 뜰 때까지만 기다린다. 투표 0건 카드는 응답만 받으면 끝이다.
    ⛔ 페이지 자체가 차단(403)이면 그 응답은 영영 오지 않는다 — 기다리기 전에 문서 상태부터 본다(2026-12-28 실측:
       12-24부터 회차마다 30장 × 30초 = 15분을 기다리고 0행)."""
    with pg.expect_response(lambda r: "/chemistry-style/" in r.url, timeout=15_000) as ri:
        doc = pg.goto(url, wait_until="domcontentloaded", timeout=60_000)
        if doc and doc.status in (403, 429, 503) and "cloudflare" in pg.content().lower():
            raise Blocked(f"HTTP {doc.status} 「{pg.title()}」")
    want = len((ri.value.json().get("data") or {}).get("top3ChemistryStyles") or [])
    t0 = time.time()
    while True:
        data = pg.evaluate(JS)
        if data.get("tiles") and len(dict(data.get("votes") or [])) >= want:
            return data
        if time.time() - t0 > 10:
            raise TimeoutError(f"10초 안에 다 그려지지 않았다(격자 {len(data.get('tiles') or [])} · "
                               f"투표 {len(dict(data.get('votes') or []))}/{want})")
        pg.wait_for_timeout(150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", nargs="*", type=int, default=[], help="ea_item_id 한정")
    ap.add_argument("--pulled", default=dt.date.today().isoformat())
    ap.add_argument("--sleep", type=float, default=1.2)
    ap.add_argument("--budget", type=int, default=30, help="한 회차에 열 카드 수(기본 30)")
    ap.add_argument("--all", action="store_true", help="보유 전체를 연다(예산 무시 · 약 15분)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    con = connect_db(DB)
    con.row_factory = sqlite3.Row
    # ⭐ 관측 없는 카드('0000') → 마지막 관측이 오래된 순. ea_item_id 순이면 앞쪽만 영원히 갱신된다(시세 선례).
    q = """SELECT c.ea_item_id, c.name, i.futgg_url,
                  (SELECT MAX(s.last_seen) FROM futgg_chem_signals s WHERE s.ea_item_id = c.ea_item_id) seen
             FROM fut_club_players c
             LEFT JOIN player_card_items i ON i.ea_item_id = c.ea_item_id
            WHERE c.status='owned'
            ORDER BY COALESCE(seen, '0000'), c.ea_item_id"""
    rows = [r for r in con.execute(q)]
    if a.items:
        rows = [r for r in rows if r["ea_item_id"] in a.items]
    todo = [r for r in rows if r["futgg_url"]]
    missing = [r["name"] for r in rows if not r["futgg_url"]]
    print(f"보유 {len(todo)}장 · futgg_url 결손 {len(missing)}장" + (f" ({', '.join(missing)})" if missing else ""))
    if not (a.all or a.items):
        new = sum(1 for r in todo if r["seen"] is None)
        todo = [r for r in todo if r["seen"] != a.pulled][:a.budget]
        print(f"이번 회차 {len(todo)}장(관측 없음 {new}장 우선 · 나머지 오래된 순 · 예산 {a.budget}) — 전수는 --all")
    if a.dry_run:
        return

    from playwright.sync_api import sync_playwright

    ins, skipped, novote, unknown = 0, [], 0, {}
    SRC = f"fut.gg 선수 페이지 케미 스타일 격자 직독 (Playwright, {a.pulled})"
    CONF = ("MEASURED(fut.gg 표기). ⚠️ 배지는 **등급이 아니라 그 스타일 적용 시 AcceleRATE**다 "
            "(2026-09-21 실측 확정: 카마라 전 스타일 C=Controlled · 음바페 대부분 E=Explosive). "
            "⚠️ vote_pct는 **커뮤니티 투표 비율**이고 fut.gg 편집부 추천이 아니다 — 인기이지 정답이 아니다.")

    stat = {"extend": 0, "insert": 0, "same-day": 0}
    fails, stop = 0, None       # 연속 실패 수 · 중단 사유
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page()
        for n, r in enumerate(todo, 1):
            # ⚠️ futgg_url에 절대·상대가 섞여 있다 — 문자열을 붙이면 `https://www.fut.gghttps://…`가 된다(2026-10-20 3장).
            url = urljoin("https://www.fut.gg/", r["futgg_url"])
            try:
                data = load(pg, url)
                fails = 0
            except Blocked as e:
                stop = f"fut.gg가 봇 차단(Cloudflare)을 걸었다 — {e}. 우회하지 않는다 · 다음 회차에 다시 본다"
                break
            except Exception as e:  # 한 장이 실패해도 나머지를 계속 받는다
                skipped.append((r["name"], str(e).splitlines()[0][:160]))
                fails += 1
                if fails >= MAX_FAILS:
                    stop = f"{fails}장 연속 실패 — 차단 페이지는 아니다. API 경로·페이지 구조가 바뀌었는지 볼 것"
                    break
                # ⚠️ 실패한 탭은 chrome-error로 넘어가는 중이라 다음 goto가 「interrupted by another navigation」으로
                #    줄줄이 죽는다(2026-10-20 페리시치·헤이닐두·호프만) — 탭을 새로 연다.
                pg.close()
                pg = br.new_page()
                continue
            tiles = data.get("tiles") or []
            if not tiles:
                skipped.append((r["name"], "격자 없음"))
                continue
            votes = {k: v for k, v in (data.get("votes") or [])}
            if not votes:
                novote += 1
            # ⭐ 네트워크가 끝난 뒤에만 쓰기 잠금을 잡는다 — 카드 하나(19행)를 쓰고 바로 커밋한다.
            #    IMMEDIATE: 읽기 잠금을 쥔 채 쓰기로 올리다 다른 작성자와 교착하는 길을 없앤다(클럽 싱크 병렬 구간).
            con.execute("BEGIN IMMEDIATE")
            prev = prev_obs(con, r["ea_item_id"], a.pulled)
            for style, badge in tiles:
                stat[upsert(con, r["ea_item_id"], a.pulled, style, accel_of(badge, unknown),
                            votes.get(style), SRC, CONF, prev)] += 1
                ins += 1
            print(f"  [{n}/{len(todo)}] {r['name']:<20} 스타일 {len(tiles)} · 투표 {len(votes)} · 현재 {data.get('accel')}")
            con.commit()        # ⭐ 카드마다 커밋(2026-10-15) — 쉬는 동안 잠금을 쥐지 않게(클럽 싱크 병렬 구간)
            time.sleep(a.sleep)
        br.close()
    print(f"\n관측 {ins}행(새 행 {stat['insert']} · 변화 없음 연장 {stat['extend']} · 같은 날 재관측 {stat['same-day']}) "
          f"· 투표 0건 카드 {novote}장 · 실패 {len(skipped)}장")
    if stop:
        print(f"  ⛔ {n}/{len(todo)}장째({r['name']})에서 멈췄다: {stop}. 화면은 카드별 마지막 관측을 그대로 쓴다.")
    for nm, why in skipped:
        print(f"  ⚠️ {nm}: {why}")
    if unknown:
        # ⛔ 모르는 배지는 **새 AcceleRATE 타입일 수 있다** — `?원문`으로 적었고 G30이 커밋을 막는다.
        print("\n⛔ 처음 보는 가속 배지:", ", ".join(f"{k}({v}회)" for k, v in sorted(unknown.items())))
        print("   ⇒ fut.gg 선수 페이지에서 뜻을 확인하고 collect_futgg_chem.py의 ACCEL에 추가할 것.")
        print("   ⚠️ 그때까지 그 행들은 `?<원문>`으로 남는다(값을 잃지 않는다).")


if __name__ == "__main__":
    main()
