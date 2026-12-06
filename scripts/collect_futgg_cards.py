#!/usr/bin/env python3
"""관리 선수의 FC 카드 버전 수집 — fut.gg all-versions API (2026-09-14 신설).

왜 (사용자 지시 2026-09-14 「관리중인 선수들의 FC27 새 카드가 나오면 그 카드 정보도 확인할 수 있게」):
  `player_game_stats`는 **base(기본) 카드 = 능력치 정본**만 담는다. 시즌이 열리면 같은 선수에게
  TOTW·이벤트 카드가 계속 붙는데, 그건 능력치 정본이 아니라 **별도 아이템**이다.
  `/api/fut/players/v2/all-versions/{basePlayerEaId}/`가 한 응답에 그 선수의 **전 버전·전 카드**를
  6대 스탯·34속성·PlayStyles(+)·Role+/++·스킬무브·약발까지 붙여서 준다(curl 200, 브라우저 불필요).

⚠️ 희귀도 이름(`rarityName`)만 이 응답에 없다 — 목록 API `/api/fut/players/v2/{game}/?ea_ids=…`에서
   따로 받아 채운다(한 번에 여러 id 조회 가능).
⛔ **Role+/++는 raw id로만 적재한다** — FC27 역할 카탈로그(`/api/fut/roles/`)가 09-18 전까지 미공개라
   id→이름을 발명할 수 없다(docs/21 ②). 카탈로그가 열리면 이름 해석은 그때 붙인다.
⚠️ base eaId는 `player_game_stats`의 FC27 `card_image_url`(`27-{eaId}`)에서 회수한다 — 그 값이
   오염되면 남의 카드를 긁어온다(09-14 다트로↔웨슬리 포파나 실증) ⇒ 응답의 `basePlayerEaId`와
   우리 id가 다르면 적재하지 않고 보고한다.

사용:
    .venv/bin/python scripts/collect_futgg_cards.py --dry-run
    .venv/bin/python scripts/collect_futgg_cards.py --games 27
    .venv/bin/python scripts/collect_futgg_cards.py --games 26 27 --team AVL
"""
import argparse
import datetime as dt
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DB = ROOT / "db" / "tactics.db"

from scripts.collect_futgg_history import (  # noqa: E402  같은 소스·같은 라벨 매핑을 재사용한다
    API, ATTR_MAP, FOOT, GK_ATTRS, OUTFIELD_DROP, POS, accelerate_label, get,
)
from core.db import connect as connect_db  # noqa: E402  ⭐ DB 연결 정본(대기·작성 중 표시)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", nargs="*", default=["27"], help="적재할 게임 버전(기본 27)")
    ap.add_argument("--team", nargs="*", default=[], help="regime team_code로 대상 한정")
    ap.add_argument("--pulled", default=dt.date.today().isoformat())
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    con = connect_db(DB)
    con.row_factory = sqlite3.Row
    playstyle = {x["eaId"]: x["name"] for x in get(f"{API}/playstyles/")["data"]}

    # 대상: 현 스쿼드 전원 × FC27 base 카드에서 회수한 eaId
    q = """SELECT DISTINCT g.player_id, g.name_kr, g.card_image_url
           FROM player_game_stats g
           JOIN squad_entries se ON se.player_id=g.player_id
           JOIN regimes r ON r.id=se.regime_id
           WHERE g.game_version='FC27' AND g.card_image_url LIKE '%/27-%'"""
    if a.team:
        q += " AND r.team_code IN (%s)" % ",".join("?" * len(a.team))
    targets = {}
    for r in con.execute(q, a.team):
        m = re.search(r"/27-(\d+)\.", r["card_image_url"])
        if m:
            targets[int(m.group(1))] = (r["player_id"], r["name_kr"])
    # ⭐ 2026-09-17 폴백(사용자 지시 「게임카드 없는 선수들은 모두 모으고」): FC27 game_stats에 카드 URL이 없는 스쿼드 선수는
    #    이름 검색 API로 base eaId를 찾는다. ⛔ 남자(gender==1)·이름 토큰 교차·**유일 일치**일 때만 받는다(obs#616 로렌 제임스 사고).
    q2 = """SELECT DISTINCT p.id, COALESCE(p.name_kr, p.name) kr, p.name en
            FROM squad_entries se JOIN regimes r ON r.id=se.regime_id AND r.end IS NULL
            JOIN players p ON p.id=se.player_id
            WHERE p.id NOT IN (SELECT player_id FROM player_game_stats WHERE game_version='FC27' AND card_image_url LIKE '%/27-%')"""
    if a.team:
        q2 += " AND r.team_code IN (%s)" % ",".join("?" * len(a.team))
    unresolved = []
    for r in con.execute(q2, a.team):
        toks = [t for t in re.split(r"[\s\-]+", (r["en"] or "").lower()) if len(t) > 2]
        hit = {}
        for tok in (toks[-1:] or toks):
            for it in (get(f"{API}/players/v2/27/?name={tok}") or {}).get("data", []):
                if it.get("gender") != 1:
                    continue
                full = f"{it.get('firstName','')} {it.get('lastName','')} {it.get('commonName') or ''}".lower()
                if all(t in full for t in toks):
                    hit[it.get("basePlayerEaId")] = it.get("commonName") or it.get("lastName")
        if len(hit) == 1:
            ea = next(iter(hit)); targets[ea] = (r["id"], r["kr"])
            print(f"  검색 폴백: {r['kr']} → base {ea} ({hit[ea]})")
        else:
            unresolved.append((r["kr"], r["en"], list(hit.values())[:4]))
    if unresolved:
        print("  ⚠️ 검색 폴백 미해결(유일 일치 아님):", unresolved)
    if not a.team:      # 팀 한정 실행이 아니면 **내 구단 보유분**도 함께 본다(2026-09-19 사용자 지시)
        for r in con.execute("""SELECT DISTINCT c.base_ea_id, COALESCE(c.name_kr, f.name) kr, c.player_id
                                FROM fut_club_players f JOIN player_card_items c ON c.ea_item_id=f.ea_item_id
                                WHERE f.status='owned' AND c.base_ea_id IS NOT NULL"""):
            targets.setdefault(r["base_ea_id"], (r["player_id"], r["kr"]))
        # 우리 카드 표에 없는 보유 선수는 **아이템 id를 base 후보로** 넣는다 — 대부분 base 카드다.
        # ⚠️ 특별 카드면 all-versions 응답의 basePlayerEaId가 달라 기존 mismatch 가드가 걸러낸다(적재하지 않고 보고).
        #
        # ⛔⛔ **「행이 없는 것」만 보면 안 된다 — 「행은 있는데 빈 것」이 더 많다**(2026-09-25 실측).
        #    `fut_club_sync.py`가 싱크 때 **스텁 행**을 만든다(source에 「카드 페이지 미수집」).
        #    그 행은 `base_ea_id`가 NULL이라 위 쿼리에도 안 걸리고, 행이 있으니 여기서도 빠졌다.
        #    ⇒ 보유 132장 중 **44장이 포지션·클럽·리그·국적이 통째로 빈 채**로 남아 있었다.
        #    결과: 그 카드는 **어느 칸에도 못 서고(무조건 자리 안 맞음) 케미 기여도 0**이라
        #    SBC 판정이 조용히 나빠졌다 — 「데이터가 없다」가 아니라 「해가 없다」로 나타나 눈치채기 어렵다.
        for r in con.execute("""SELECT f.ea_item_id, f.name FROM fut_club_players f
                                LEFT JOIN player_card_items i ON i.ea_item_id=f.ea_item_id
                                WHERE f.status='owned' AND f.ea_item_id IS NOT NULL
                                  AND (i.ea_item_id IS NULL OR COALESCE(TRIM(i.positions),'')='')"""):
            targets.setdefault(r["ea_item_id"], (None, r["name"]))
    print(f"대상 {len(targets)}명 · 게임 {a.games}")

    cur = con.cursor()
    rows, mismatch = [], []
    jobs = []
    for ea, (pid, kr) in sorted(targets.items(), key=lambda x: x[1][1]):
        d = get(f"{API}/players/v2/all-versions/{ea}/")
        jobs += [(ea, pid, kr, it) for it in (d or {}).get("data", [])]
    # ⛔⛔ **all-versions도 아이템을 빠뜨린다 — 보유 카드는 상세 API로 보충한다**(2026-10-29 실증).
    #    Jauregizar 「Destined for Glory」 85(27-67388468)가 base 279604의 all-versions 응답에 없어서,
    #    싱크가 만든 스텁 행이 **한 달 동안 카드 이미지·포지션 없이** 남았다(화면은 「85 Jauregizar」 빈 카드).
    #    `/player-item-definitions/{g}/{ea}/`에는 멀쩡히 있다 — 9-23 목록 API 누락과 같은 꼴이라 구조로 막는다.
    #    ⇒ 보유 중인데 이번 응답에 안 나온 빈 카드만 낱개로 묻고, **보충 건수를 보고한다**(조용히 비워 두지 않는다).
    if not a.team:
        seen = {it.get("eaId") for *_, it in jobs}
        supplemented = []
        for gv in a.games:
            for r in con.execute("""SELECT f.ea_item_id, COALESCE(i.name_kr, f.name) kr, i.player_id
                                    FROM fut_club_players f
                                    LEFT JOIN player_card_items i ON i.ea_item_id=f.ea_item_id AND i.game_version=?
                                    WHERE f.status='owned' AND f.ea_item_id IS NOT NULL
                                      AND (i.ea_item_id IS NULL OR i.card_image_url IS NULL
                                           OR COALESCE(TRIM(i.positions),'')='')""", (f"FC{gv}",)):
                if r["ea_item_id"] in seen:
                    continue
                o = (get(f"{API}/player-item-definitions/{gv}/{r['ea_item_id']}/") or {}).get("data") or {}
                if o.get("eaId") != r["ea_item_id"] or not o.get("basePlayerEaId"):
                    continue
                jobs.append((o["basePlayerEaId"], r["player_id"], r["kr"], {**o, "game": str(o.get("game") or gv)}))
                supplemented.append(r["kr"])
        if supplemented:
            print(f"  ↪️ all-versions 미응답 보유 카드 {len(supplemented)}장 → 상세 API로 보충: " + " · ".join(supplemented))
    for ea, pid, kr, it in jobs:
        if str(it.get("game")) not in a.games:
            continue
        if it.get("basePlayerEaId") != ea:
            mismatch.append((kr, ea, it.get("eaId"), it.get("basePlayerEaId")))
            continue
        gk = it.get("position") == 0
        attrs = {ATTR_MAP[k]: it[k] for k in ATTR_MAP if it.get(k) is not None}
        attrs = {k: v for k, v in attrs.items() if (k in GK_ATTRS if gk else k not in OUTFIELD_DROP)}
        ps = [playstyle.get(i, f"PS#{i}") for i in it.get("playstyles") or []] + \
             [playstyle.get(i, f"PS#{i}") + "+" for i in it.get("playstylesPlus") or []]
        positions = "/".join([POS.get(it.get("position"), str(it.get("position")))] +
                             [POS.get(i, str(i)) for i in it.get("alternativePositionIds") or []])
        six = ([it.get("gkFaceDiving"), it.get("gkFaceHandling"), it.get("gkFaceKicking"),
                it.get("gkFaceReflexes"), it.get("gkFaceSpeed"), it.get("gkFacePositioning")] if gk else
               [it.get("facePace"), it.get("faceShooting"), it.get("facePassing"),
                it.get("faceDribbling"), it.get("faceDefending"), it.get("facePhysicality")])
        rows.append(dict(
            game_version=f"FC{it['game']}", ea_item_id=it["eaId"], base_ea_id=ea,
            is_base=1 if it["eaId"] == ea else 0, player_id=pid, name_kr=kr,
            rarity_ea_id=it.get("rarityEaId"), rarity_name=None,
            released_at=(it.get("createdAt") or "")[:10] or None, club=None,
            positions=positions, best_pos=positions.split("/")[0] if positions else None,
            ovr=it.get("overall"), pac=six[0], sho=six[1], pas=six[2], dri=six[3], def_=six[4], phy=six[5],
            attrs=json.dumps(attrs, ensure_ascii=False) if attrs else None,
            playstyles=", ".join(ps) or None,
            roles_plus=json.dumps(it.get("rolesPlus") or []),
            roles_plus_plus=json.dumps(it.get("rolesPlusPlus") or []),
            skill_moves=it.get("skillMoves"), weak_foot=it.get("weakFoot"),
            height_cm=it.get("height"), weight_kg=it.get("weight"), birthdate=it.get("dateOfBirth"),
            # ⚠️ 겉모습 축이다(migration 066) — 성능 판단에 쓰지 않는다.
            #    False를 0으로 남기려면 원값의 None 여부를 먼저 본다(결손과 「제네릭 확인」은 다른 사실이다).
            is_real_face=None if it.get("isRealFace") is None else int(it["isRealFace"]),
            accelerate=accelerate_label(it.get("accelerateType")), preferred_foot=FOOT.get(it.get("foot")),
            # 이미지: 목록 API cardImageUrl이 우선이고, 없으면 정의의 cardImagePath로 만든다(2026-09-17 — 20장이 NULL이었다)
            card_image_url=("https://game-assets.fut.gg/cdn-cgi/image/quality=85,format=auto,width=300/" + it["cardImagePath"])
                           if it.get("cardImagePath") else None,
            futgg_url=it.get("url"),
            acquisition=None, is_special=None, first_seen=a.pulled,   # 획득 경로·특별카드 여부는 아래 목록 API에서 채운다
            nation=None, league=None, chem_extra=None, is_icon=None, is_hero=None,  # 케미스트리 원료도 목록 API에서(044)
            simple_card_url=None, render_url=None,                                    # 합성용 자산(049)
            source=f"fut.gg /api/fut/players/v2/all-versions/{ea}/ ({a.pulled} 수집, collect_futgg_cards.py)",
            confidence="HIGH — EA 확정 아이템 정의. ⛔ Role+/++는 카탈로그 미공개라 raw id 목록이다(docs/21 ②).",
        ))

    # 희귀도 이름·클럽·카드 이미지는 목록 API에서(버전별로 묶어 한 번에)
    for gv in {r["game_version"] for r in rows}:
        ids = [r["ea_item_id"] for r in rows if r["game_version"] == gv]
        meta = {}
        for i in range(0, len(ids), 40):
            lst = get(f"{API}/players/v2/{gv[2:]}/?ea_ids=" + ",".join(map(str, ids[i:i + 40])))
            for x in (lst or {}).get("data", []):
                meta[x.get("eaId")] = x
        for r in rows:
            if r["game_version"] != gv:
                continue
            m = meta.get(r["ea_item_id"], {})
            r["rarity_name"] = m.get("rarityName")
            # ⭐ 획득 경로 — SBC/목표가 아니면 팩·이적시장이다(2026-09-19).
            #    ⚠️ 목록 API 응답이 없는 아이템은 NULL로 남긴다 — 「미조회」와 「팩」을 구분해야 한다.
            if r["ea_item_id"] in meta:
                r["acquisition"] = "SBC" if m.get("isSbc") else "Objective" if m.get("isObjective") else "Pack/Market"
                r["is_special"] = 1 if m.get("isSpecial") else 0
            r["club"] = (m.get("club") or {}).get("name")
            # ⭐ 케미스트리 원료 — 아이콘·히어로의 추가 기여는 규칙을 우리가 쓰지 않고 fut.gg 값을 그대로 담는다(migration 044).
            r["nation"] = (m.get("nation") or {}).get("name")
            r["league"] = (m.get("league") or {}).get("name")
            r["chem_extra"] = json.dumps({"club": m.get("extraClubChemistry") or 0,
                                          "league": m.get("extraLeagueChemistry") or 0,
                                          "nation": m.get("extraNationChemistry") or 0})
            r["is_icon"] = 1 if m.get("isIcon") else 0
            r["is_hero"] = 1 if m.get("isHero") else 0
            # ⭐ 히어로 카드는 fut.gg가 club을 null로 준다 — GG Club 싱크 행과 같은 「HERO」로 적는다
            #    (2026-11-22 Šašić 손보충 · 12-05 Sturridge 재발 → 불변규칙 13으로 구조화 · G23 오탐 방지).
            if r["is_hero"] and not r["club"]:
                r["club"] = "HERO"
            #    아이콘도 같다 — GG Club 행 표기는 「ICON」(2026-12-06 Lampard Base Icon · G23 4→5 초과).
            if r["is_icon"] and not r["club"]:
                r["club"] = "ICON"
            r["card_image_url"] = m.get("cardImageUrl") or r["card_image_url"]
            # 합성용 자산(migration 049) — 심플 카드에는 6대 스탯·이름이 없어 우리가 직접 그릴 수 있다.
            r["simple_card_url"] = m.get("simpleCardImageUrl")
            r["render_url"] = m.get("imageUrl")

        # ⛔⛔ **목록 API가 일부 아이템을 빠뜨린다 — 상세 API로 보충한다**(2026-09-23 실증).
        #    `/players/v2/{g}/?ea_ids=…`(대량 조회)가 응답을 안 주면 club·league·nation이 통째로 NULL이 되고,
        #    화면에서는 그 선수가 **리그·팀 필터에서 사라진다**(보가르드가 빌라 필터에 안 나왔다).
        #    ⚠️ fut.gg는 주고 있었다 — `/player-item-definitions/{g}/{ea}/`에는 멀쩡히 들어 있다.
        #    ⇒ 빠진 것만 낱개로 다시 묻고, **보충 건수를 보고한다**(조용히 NULL로 두지 않는다 · obs#132).
        need = [r for r in rows if r["game_version"] == gv and not r.get("club") and not r.get("league")]
        filled = 0
        for r in need:
            d = get(f"{API}/player-item-definitions/{gv[2:]}/{r['ea_item_id']}/")
            o = (d or {}).get("data") or d or {}
            if not o:
                continue
            r["club"] = (o.get("club") or {}).get("name") or r.get("club")
            r["nation"] = (o.get("nation") or {}).get("name") or r.get("nation")
            r["league"] = (o.get("league") or {}).get("name") or r.get("league")
            if r.get("club") or r.get("league"):
                filled += 1
        if need:
            print(f"  ↪️ 목록 API 미응답 {len(need)}장 → 상세 API로 {filled}장 보충"
                  + (f" · ⚠️ {len(need) - filled}장은 상세에도 없다" if filled < len(need) else ""))

    known = {x[0] for x in con.execute("SELECT ea_item_id FROM player_card_items WHERE game_version IN (%s)"
                                       % ",".join(f"'FC{g}'" for g in a.games))}
    fresh = [r for r in rows if r["ea_item_id"] not in known]
    # ⭐ 「처음 본 카드」와 「새로 나온 카드」는 다르다 — 대상 명단을 넓히면 옛 카드도 처음 보인다.
    #    알림은 **발매일 기준 14일 이내**만 신규 발매로 올리고, 나머지는 수집 확장으로 따로 적는다.
    cutoff = (dt.date.fromisoformat(a.pulled) - dt.timedelta(days=14)).isoformat()
    released = [r for r in fresh if (r["released_at"] or "")[:10] >= cutoff]
    backfill = [r for r in fresh if r not in released]
    promo = [r for r in rows if not r["is_base"]]
    print(f"\n수집 {len(rows)}장 (base {len(rows)-len(promo)} · 프로모 {len(promo)})")
    for r in sorted(promo, key=lambda x: (-x["ovr"] or 0)):
        print(f"  {r['game_version']} {r['name_kr']:<14} OVR {r['ovr']:<3} {r['rarity_name'] or '?':<32} {r['released_at']}")
    HOW = {"SBC": "SBC(스쿼드 빌딩 챌린지)", "Objective": "목표(Objectives)", "Pack/Market": "팩 또는 이적시장"}
    if released:
        print(f"\n⭐ 신규 발매 카드 {len(released)}장 (발매 {cutoff} 이후):")
        for r in sorted(released, key=lambda x: -(x["ovr"] or 0)):
            print(f"   {r['name_kr']:<14} OVR {r['ovr']:<3} {r['rarity_name'] or '?':<26} "
                  f"{HOW.get(r['acquisition'], '획득 경로 미조회')} · 발매 {r['released_at']}")
    else:
        print("\n신규 발매 카드 없음(이번 회차)")
    if backfill:
        print(f"수집 범위 확장으로 처음 담긴 기존 카드 {len(backfill)}장 — 알림 대상 아님")
    if mismatch:
        print("⛔ basePlayerEaId 불일치 — 적재하지 않음(카드 URL 오염 의심):")
        for m in mismatch:
            print("   ", m)
    if a.dry_run:
        return

    cols = list(rows[0]) if rows else []
    # 채움 전용 upsert — 이미 있는 값은 덮지 않고 **빈 칸만** 메운다(사람 손·이전 수집을 덮지 않는다).
    sql = ("INSERT INTO player_card_items(%s) VALUES(%s) ON CONFLICT(game_version, ea_item_id) DO UPDATE SET "
           "card_image_url=COALESCE(player_card_items.card_image_url, excluded.card_image_url), "
           "acquisition=COALESCE(excluded.acquisition, player_card_items.acquisition), "
           "is_special=COALESCE(excluded.is_special, player_card_items.is_special), "
           "first_seen=COALESCE(player_card_items.first_seen, excluded.first_seen), "
           "club=COALESCE(excluded.club, player_card_items.club), "
           "nation=COALESCE(excluded.nation, player_card_items.nation), "
           "league=COALESCE(excluded.league, player_card_items.league), "
           "chem_extra=COALESCE(excluded.chem_extra, player_card_items.chem_extra), "
           "is_icon=COALESCE(excluded.is_icon, player_card_items.is_icon), "
           "is_hero=COALESCE(excluded.is_hero, player_card_items.is_hero), "
           "height_cm=COALESCE(excluded.height_cm, player_card_items.height_cm), "
           "weight_kg=COALESCE(excluded.weight_kg, player_card_items.weight_kg), "
           "birthdate=COALESCE(excluded.birthdate, player_card_items.birthdate), "
           "is_real_face=COALESCE(excluded.is_real_face, player_card_items.is_real_face), "
           "simple_card_url=COALESCE(excluded.simple_card_url, player_card_items.simple_card_url), "
           "render_url=COALESCE(excluded.render_url, player_card_items.render_url), "
           # ⛔⛔ **포지션이 여기 빠져 있었다**(2026-09-25). 싱크가 만든 스텁 행은 club·league·nation은
           #    나중에 채워졌는데 positions만 계속 빈 채였다 — SET 목록에 없으니 영영 안 채워진다.
           #    결과: 보유 132장 중 44장이 **어느 칸에도 못 서고**(자리 안 맞음 확정) SBC 판정이 나빠졌다.
           #    ⚠️ `NULLIF(TRIM(...),'')`을 쓴다 — 빈 문자열은 NULL이 아니라 COALESCE가 그냥 통과시킨다
           #    (migration 062에서 똑같이 당했다: 빈 라벨이 COALESCE를 통과해 화면에 빈 칸이 떴다).
           "positions=COALESCE(NULLIF(TRIM(player_card_items.positions),''), excluded.positions), "
           "best_pos=COALESCE(NULLIF(TRIM(player_card_items.best_pos),''), excluded.best_pos), "
           "base_ea_id=COALESCE(player_card_items.base_ea_id, excluded.base_ea_id)"
           % (",".join("def" if c == "def_" else c for c in cols), ",".join(f":{c}" for c in cols)))
    # ⭐ **포지션은 현재값으로 갱신하고 바뀐 사실은 이력에 남긴다**(2026-10-20 · migration 110).
    #    위 upsert는 포지션을 「비었을 때만 채움」이라 출시일 값이 굳었다 — EA가 대체 포지션을 늘린 맥긴(+CM·LW)이
    #    DB에서 RM/LM/CAM/RW로 남아 진화 요구조건 판정이 틀렸다. ⛔ 순서만 다른 것은 같은 사실이라 건드리지 않는다.
    changed = []
    for r in rows:
        old = con.execute("SELECT positions FROM player_card_items WHERE game_version=? AND ea_item_id=?",
                          (r["game_version"], r["ea_item_id"])).fetchone()
        o, n = ((old[0] or "").strip() if old else ""), (r["positions"] or "")
        if not o or not n:
            continue                                   # 신규·빈 칸은 위 upsert가 채운다
        if o.split("/")[0] == n.split("/")[0] and set(o.split("/")) == set(n.split("/")):
            continue
        cur.execute("""INSERT INTO card_position_changes(game_version, ea_item_id, positions_before, positions_after, observed, source)
                       VALUES(?,?,?,?,?,?) ON CONFLICT(game_version, ea_item_id, observed) DO NOTHING""",
                    (r["game_version"], r["ea_item_id"], o, n, a.pulled, r["source"]))
        cur.execute("UPDATE player_card_items SET positions=?, best_pos=? WHERE game_version=? AND ea_item_id=?",
                    (n, n.split("/")[0], r["game_version"], r["ea_item_id"]))
        changed.append(f"{r['name_kr']} {o} → {n}")
    if changed:
        print(f"🔀 포지션 변경 {len(changed)}장(이력 card_position_changes): " + " · ".join(changed))
    before = con.execute("SELECT COUNT(*) FROM player_card_items").fetchone()[0]
    for r in rows:
        cur.execute(sql, r)
    con.commit()
    after = con.execute("SELECT COUNT(*) FROM player_card_items").fetchone()[0]
    print(f"\n적재 신규 {after-before}행 (기존 {before} → {after})")
    print("다음: python3 scripts/gates.py && python3 scripts/export.py && scripts/db_dump.sh")


if __name__ == "__main__":
    main()
