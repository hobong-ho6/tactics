#!/usr/bin/env python3
"""경기 해설 캐러셀 자동 생성 (2026-12-08 사용자 지시).

왜:
  「이 내용을 좀더 시각화하거나 인스타그램 피드 같은걸로 사람들에게 잘 전달하기 위한 컨텐츠」
  「PSG전부터 경기마다 자동으로 만들어줘」 · 「게임 구현 시 선수들의 역할과 왜 그렇게 설정했는지에 대한 내용이 부족해」
  「캐러셀에 전반적인 지표들을 볼 수 있는 히트맵이나 패스맵도 있으면 좋을것 같고 그 데이터를 해설해주면 좋겠어」

나누는 법 — 숫자는 DB가, 해설(왜)은 세션이:
  ⑴ 숫자·역할·히트맵·패스맵·흐름 그래프는 이 스크립트가 DB·WhoScored JSON에서 채운다(손으로 옮겨 적지 않는다).
  ⑵ 해설 문장은 content.json에 세션이 쓴다. **경기 처방(match_player_prescriptions)에 있는 선수 전원의 「왜」가
     없으면 렌더하지 않는다** — 역할 설명이 빠진 카드가 나갈 수 없게(불변규칙 13 ① 구조).

사용:
    python3 scripts/social_cards.py --report 75 --scaffold   # content.json 뼈대(채울 칸은 "TODO")
    python3 scripts/social_cards.py --report 75              # 렌더 → slide-NN.png · anim-*.gif/mp4 · reel-4x5.mp4 · gallery.html · caption.md
    python3 scripts/social_cards.py --report 75 --no-anim    # 정지 카드만(빠름)
    python3 scripts/social_cards.py --report 75 --part story # 인스타 나눠 올리기(quick · story · setup) → <slug>/<part>/ · 9:16 릴스 reel-9x16-<이름>.mp4
산출: reports/match-watch/social/<리포트 파일명>/ · 확인은 사이트 경기 분석 화면 「경기 해설 캐러셀」(site-nocache · 미러 site/social/)
카드 종류는 scripts/social/template.html의 R 표가 정본이다. 자동 카드: roles_auto · heat_auto · pass_auto · chart(데이터 자동).
"""
import argparse
import glob
import base64
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import DB                                    # noqa: E402
from core.db import connect as connect_db              # noqa: E402  DB 연결 정본(G36)
from core.whoscored import pass_network, segment_positions, team_touch_cells  # noqa: E402  집계 정본(불변규칙 4)

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
TEMPLATE = ROOT / "scripts/social/template.html"
LANG = "ko"   # --lang en = 인스타용 영문판(content.en.json → <slug>/en/) · 2026-12-08 사용자 「컨텐츠는 2벌 — 내가 보는 한국어와 인스타용 영문」
EN_MAX_CARDS = 20   # 인스타 캐러셀 한 게시물 상한 — 영문판은 게시물 하나로 올린다
QUICK_MAX_CARDS = 8   # --quick = 경기 다음 날 빠른판(영문 · content.quick.en.json → <slug>/quick/) — 관심이 가장 높을 때 먼저 올린다(2026-12-08 사용자 「1번 진행」)
# --part = 인스타 나눠 올리기(2026-12-08 사용자 「성장 전략 … 그렇게 고쳐줘」 · 계획 reports/social/growth-plan.md):
#   경기당 한 게시물(20장)을 quick(FT+2~3시간 · 릴스와 함께) → story(D+1 경기 이야기) → setup(D+2 FC27 세팅 · 저장용)으로 나눈다.
#   (상한, 경기 특화 카드 필수, 인터뷰 카드 필수, 선수 역할 카드 필수)
PARTS = {"quick": (QUICK_MAX_CARDS, False, False, True),
         "story": (10, True, True, False),
         "setup": (10, False, False, True),
         "player": (8, False, False, False),
         "player2": (8, False, False, False),   # 같은 경기 두 번째 선수 포커스(2026-12-11 「다른 선수나 다른 방식의 컨텐츠도 릴스로」)
         "post": (10, False, False, False)}   # 경기 없는 날 게시물(--post · 2026-12-09 「미리 컨텐츠들 만들어두고 일자별로」) — 시리즈 C 스쿼드 · D 진화 · E 시스템   # 선수 카드 게시물(2026-12-09 「전술과 선수에 포커스」) — playerheat_auto · fccard_auto 필수(아래)
IG_MAX_TAGS = 5   # 인스타 해시태그 상한(2025-12 · 6개 이상이면 게시 안 됨) — 영문판 캡션을 렌더 단계에서 막는다
REEL_DEFAULT = [1, "anim-shape", "anim-flow"]   # 9:16 릴스 기본 = 표지(첫 2초 결론) + 형태·흐름 애니 ≈ 13초
REEL_MAX_SEC = 30
# 알고리즘 분석(2026-12-09 · reports/social/algorithm-analysis-2026-12-09.md) — 해시태그 대신 「문장 속 검색어」가 발견 경로다:
#   인스타 검색·구글 색인은 캡션 문장과 대체 텍스트를 읽는다 ⇒ 영문 캡션 첫 줄에 SEARCH_KW · 대체 텍스트(content.alt) 필수.
SEARCH_KW = "Aston Villa"
POST_HINT = "올리기: 사용자가 휴대폰 앱으로 직접 · 하루 1개 · 한국 16~21시(영국 오전~점심) · 고급 설정 → 대체 텍스트에 아래 alt"
PEOPLE = ROOT / "scripts/social/people.json"   # 인터뷰 카드 인물 일러스트 사양
SITE_MIRROR = Path("/private/tmp/tactics-preview/site/social")
FPS = 12

POS_XY = {"GK": (50, 6), "RB": (86, 28), "RCB": (64, 18), "CB": (50, 18), "LCB": (36, 18), "LB": (14, 28),
          "RWB": (88, 44), "LWB": (12, 44), "RDM": (64, 40), "CDM": (50, 40), "DM": (50, 40), "LDM": (36, 40),
          "RCM": (66, 52), "CM": (50, 52), "LCM": (34, 52), "RM": (86, 64), "LM": (14, 64), "RAM": (74, 66),
          "CAM": (50, 64), "LAM": (26, 66), "RW": (86, 76), "LW": (14, 76), "RF": (66, 82), "LF": (34, 82),
          "ST": (50, 84), "RS": (62, 84), "LS": (38, 84)}
GROUP_TITLES = {"back": ("선수 역할 ① 후방", "골키퍼·센터백·풀백 —<br>왜 이렇게 두나"),
                "mid": ("선수 역할 ② 3선", "더블 피벗 —<br>누가 남고 누가 나가나"),
                "att": ("선수 역할 ③ 2선·최전방", "측면·10번·공격수 —<br>폭은 누가 만드나"),
                "sub": ("선수 역할 ④ 교체", "경기를 바꾼 교체의 역할")}


def group_of(pos, starter):
    if not starter:
        return "sub"
    if pos == "GK" or pos.endswith("B"):
        return "back"
    if "DM" in pos or "CM" in pos:
        return "mid"
    return "att"


def verdict(canon, mrole, mfocus, delta):
    if not canon or not mrole:
        return "none"
    if canon[0] == mrole and (not mfocus or canon[1] == mfocus):
        return "same"
    if delta is not None and delta < 0.05:
        return "nodecide"
    return "diff"


def _plain(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def load_db(con, rid):
    r = con.execute("""SELECT r.report_path, r.regime_id, r.team_code, m.date, m.opponent, m.competition, m.venue, m.result, m.id
                         FROM match_reports r JOIN matches m ON m.id=r.match_id WHERE r.id=?""", (rid,)).fetchone()
    if not r:
        sys.exit(f"⛔ match_reports #{rid} 없음")
    path, regime, team, date, opp, comp, venue, result, mid = r
    # 새 카드 6종(2026-12-08 — 슈팅맵 · 스코어 타임라인 · 구간 막대 · xG 구성 · 모멘텀 · 선수 위치 이동)의 재료
    pn = {i: (n, k) for i, n, k in con.execute("SELECT id, name, name_kr FROM players")}
    def who(pid, pname):
        n, k = pn.get(pid, (pname or "", None))
        return (k if LANG != "en" and k else (n or "").split()[-1]) if n else ""
    shots = [dict(side=sd, min=m + (a or 0), name=who(pid, pnm), xg=xg or 0, xgot=xgot, outcome=oc, sit=(st or "").lower(), x=x, y=y)
             for sd, m, a, pid, pnm, xg, xgot, oc, st, x, y in con.execute(
                 """SELECT side, minute, added, player_id, player_name, xg, xgot, outcome, situation, x, y FROM match_shots
                     WHERE match_id=? AND provider='SofaScore' AND x IS NOT NULL ORDER BY minute""", (mid,))]
    evs = [dict(min=m, side=sd, kind=k, name=who(pid, pnm), out=who(po, pon), sv=sv, so=so)
           for m, sd, k, pid, pnm, po, pon, sv, so in con.execute(
               """SELECT minute, side, kind, player_id, player_name, player_out_id, player_out_name, score_v, score_o FROM match_events
                   WHERE match_id=? AND kind IN ('goal','own_goal','penalty_goal','sub','red') ORDER BY minute, id""", (mid,))]
    mom = con.execute("SELECT minute, value FROM match_momentum WHERE match_id=? ORDER BY minute", (mid,)).fetchall()
    setup = con.execute("""SELECT formation, build_up_style, defensive_approach, line_height, game_version,
                                  shape_in_possession, shape_out_possession FROM match_game_setups WHERE report_id=?""", (rid,)).fetchone()
    if not setup:
        sys.exit(f"⛔ match_game_setups(report {rid}) 없음 — 경기 전용 설정을 먼저 적재한다(G12)")
    formation, gv = setup[0], setup[4]
    rname = {k: v for k, v in con.execute(f"SELECT role_id, {'name_en' if LANG == 'en' else 'name'} FROM game_roles WHERE game_version=?", (gv,))}
    canon = {p: (ro, fo) for p, ro, fo in con.execute(
        "SELECT pos, role_id, focus FROM slot_canon_roles WHERE regime_id=? AND formation=? AND game_version=?",
        (regime, formation, gv))}
    players = []
    for (pid, name, nkr, pos, role, focus, fit, delta, starter, mon) in con.execute(
            """SELECT p.id, p.name, p.name_kr, mp.pos_label, mp.role_id, mp.focus, mp.fit_sim, mp.fit_delta, mp.starter, mp.minute_on
                 FROM match_player_prescriptions mp JOIN players p ON p.id=mp.player_id
                WHERE mp.report_id=? ORDER BY mp.starter DESC, mp.sort_order""", (rid,)):
        c = canon.get(pos)
        players.append(dict(pid=pid, key=name, name=name.split()[-1] if LANG == "en" else (nkr or name), pos=pos, starter=bool(starter), minute_on=mon,
                            canon_role=rname.get(c[0], c[0]) if c else None, canon_focus=c[1] if c else None,
                            match_role=rname.get(role, role), match_focus=focus, fit=fit, delta=delta,
                            verdict=verdict(c, role, focus, delta)))
    segs = con.execute("""SELECT side, seg_from, seg_to, value FROM match_phase_metrics
                           WHERE report_id=? AND metric='def_x' ORDER BY seg_from""", (rid,)).fetchall()
    names_kr = {_plain(n.split()[-1]): k for n, k in con.execute("SELECT name, name_kr FROM players WHERE name_kr IS NOT NULL")}
    # 선수 카드 게시물 재료 — 이 경기 선수 실측(player_matches) · FC27 카드(player_card_items · 숫자만 · EA 카드 그림은 쓰지 않는다)
    pm = {r[0]: dict(zip(("pid", "minutes", "rating", "goals", "assists", "xg", "xa", "key_passes", "touches", "tackles",
                          "interceptions", "recoveries", "duels_won", "duels_lost", "cells_poss"), r))
          for r in con.execute("""SELECT player_id, minutes, rating, goals, assists, xg, xa, key_passes, touches, tackles,
                                         interceptions, recoveries, duels_won, duels_lost, cells_poss FROM player_matches WHERE match_id=?""", (mid,))}
    cards = {}
    for r in con.execute("""SELECT player_id, ea_item_id, is_base, rarity_name, ovr, best_pos, positions, playstyles, skill_moves, weak_foot,
                                   pac, sho, pas, dri, def, phy, acquisition FROM player_card_items
                             WHERE game_version=? AND player_id IS NOT NULL ORDER BY ovr DESC""", (gv,)):
        cards.setdefault(r[0], []).append(dict(zip(("pid", "ea_item_id", "is_base", "rarity", "ovr", "best_pos", "positions", "playstyles",
                                                     "sm", "wf", "pac", "sho", "pas", "dri", "def", "phy", "acq"), r)))
    return dict(path=path, team=team, date=date, opp=opp, comp=comp, venue=venue, result=result, setup=setup,
                players=players, segs=segs, names_kr=names_kr, shots=shots, evs=evs, mom=mom, pm=pm, cards=cards)


def find_player(db, q):
    hit = [p for p in db["players"] if _plain(q) in _plain(p["key"])]
    if len(hit) != 1:
        sys.exit(f"⛔ 선수 {q!r} — 이 경기 처방 선수 중 {len(hit)}명 일치(성 일부로 하나만 맞게)")
    return hit[0]


def player_card(c, db):
    """playerheat_auto / fccard_auto → 템플릿 pheat / fccard. 숫자는 DB에서만(손으로 옮기지 않는다)."""
    p = find_player(db, c["player"])
    en = LANG == "en"
    if c["type"] == "playerheat_auto":
        m = db["pm"].get(p["pid"])
        if not m or not m["cells_poss"]:
            sys.exit(f"⛔ {p['key']} — 이 경기 player_matches 터치 그리드(cells_poss)가 없다")
        f = lambda v, d=0: "–" if v is None else (f"{v:.{d}f}" if d else str(v))
        stats = [("Rating" if en else "평점", f(m["rating"], 1)), ("Goals · Assists" if en else "골 · 도움", f"{m['goals'] or 0} · {m['assists'] or 0}"),
                 ("xG", f(m["xg"], 2)), ("Key passes" if en else "키패스", f(m["key_passes"])),
                 ("Tackles + Int." if en else "태클+가로채기", f((m["tackles"] or 0) + (m["interceptions"] or 0))),
                 ("Duels won" if en else "경합 승", f"{m['duels_won'] or 0}/{(m['duels_won'] or 0) + (m['duels_lost'] or 0)}")]
        return dict(type="pheat", kicker=c.get("kicker", ""), title=c.get("title", ""), name=p["name"], pos=p["pos"], minutes=m["minutes"],
                    role=f"FC27: {p['match_role']}" + (f" · {p['match_focus']}" if p["match_focus"] else ""), fit=p["fit"],
                    cells=[int(x) for x in m["cells_poss"].split(",")], stats=[dict(l=a, n=b) for a, b in stats], notes=c.get("notes"),
                    src=c.get("src", "SofaScore heatmap & stats · role fit = heatmap + match stats" if en else "SofaScore 히트맵·스탯 · 역할 적합도 = 히트맵 + 경기 스탯"))
    cs = db["cards"].get(p["pid"]) or sys.exit(f"⛔ {p['key']} — FC27 카드(player_card_items)가 없다")
    k = next((x for x in cs if x["ea_item_id"] == c.get("ea_item_id")), None) or next((x for x in cs if x["acq"] == "Pack/Market"), cs[0])
    others = [x for x in cs if x is not k]
    return dict(type="fccard", kicker=c.get("kicker", ""), title=c.get("title", ""), name=p["name"], ovr=k["ovr"], pos=k["best_pos"],
                positions=k["positions"], rarity=k["rarity"], sm=k["sm"], wf=k["wf"],
                face=[[a, k[b]] for a, b in (("PAC", "pac"), ("SHO", "sho"), ("PAS", "pas"), ("DRI", "dri"), ("DEF", "def"), ("PHY", "phy")) if k[b] is not None],
                playstyles=[x.strip() for x in (k["playstyles"] or "").split(",") if x.strip()],
                others=" · ".join(f"{x['rarity']} {x['ovr']}" for x in others[:4]) or None, notes=c.get("notes"),
                src=c.get("src", "FC27 card numbers: fut.gg · card drawn by us" if en else "FC27 카드 수치: fut.gg · 카드 그림은 자체 도식"))


def post_card(c):
    """--post 자동 카드(숫자는 DB에서만): clubcard_auto(내 클럽 카드 현재 상태) · evo_auto(진화 경로) · squad_auto(내 스쿼드 세대표)."""
    con = connect_db(DB)
    six = lambda j: json.loads(j) if j else {}
    if c["type"] == "clubcard_auto":
        r = con.execute("""SELECT c.name, p.name, c.current_ovr, c.current_positions, c.current_six, c.current_playstyles, c.current_skill_moves,
                                  c.current_weak_foot, i.ovr, i.rarity_name, c.evo_count FROM fut_club_players c LEFT JOIN players p ON p.id=c.player_id
                             LEFT JOIN player_card_items i ON i.ea_item_id=c.ea_item_id WHERE c.id=?""", (c["cid"],)).fetchone() or sys.exit(f"⛔ 클럽 카드 {c['cid']} 없음")
        f = six(r[4])
        return dict(type="fccard", kicker=c.get("kicker", ""), title=c.get("title", ""), name=c.get("name") or (r[1] or r[0]).split()[-1], ovr=r[2],
                    pos=r[3].split("/")[0], positions=r[3], rarity=f"{r[9]} · evolved" if r[10] else r[9], sm=r[6], wf=r[7],
                    face=[[k, f[k]] for k in ("PAC", "SHO", "PAS", "DRI", "DEF", "PHY") if k in f],
                    playstyles=[x.strip() for x in (r[5] or "").split(",") if x.strip()], others=f"Base card {r[8]} ({r[9]})" if r[10] else None, notes=c.get("notes"),
                    src=c.get("src", "Our club card after evos (fut.gg GG Club sync) · card drawn by us"))
    if c["type"] == "evo_auto":
        base = con.execute("""SELECT i.pac, i.sho, i.pas, i.dri, i.def, i.phy FROM fut_club_players c JOIN player_card_items i ON i.ea_item_id=c.ea_item_id
                               WHERE c.id=?""", (c["cid"],)).fetchone()
        prev_six, prev_ps, evos = dict(zip(("PAC", "SHO", "PAS", "DRI", "DEF", "PHY"), base)), set(), []
        for name, ob, oa, sx, ps in con.execute("""SELECT evo_name, ovr_before, ovr_after, six_after, playstyles_after FROM v_evo_log
                                                    WHERE club_player_id=? AND applied_at>=? ORDER BY applied_at, id""",
                                                 (c["cid"], c.get("since", ""))):
            if not evos or evos[-1]["name"] != name:
                evos.append(dict(name=name, ob=ob, oa=oa, six0=dict(prev_six), six=dict(prev_six), ps0=set(prev_ps), ps=set(prev_ps)))
            e = evos[-1]
            e["oa"] = oa
            if sx:
                e["six"] = prev_six = six(sx)
            if ps:
                e["ps"] = prev_ps = set(json.loads(ps))
        rows = []
        for e in (e for e in evos if e["name"] not in c.get("skip", [])):
            d = [f"{k} +{e['six'][k] - e['six0'].get(k, 0)}" for k in ("PAC", "SHO", "PAS", "DRI", "DEF", "PHY") if e["six"].get(k, 0) - e["six0"].get(k, 0) > 0]
            new = sorted(e["ps"] - e["ps0"])
            why = " · ".join(d) + (f" · new PlayStyles: {', '.join(new)}" if new else "")
            rows.append(dict(k=e["name"], v=f"{e['ob']} → {e['oa']}", why=c.get("why", {}).get(e["name"]) or why or "no face-stat change"))
        return dict(type="rows", kicker=c.get("kicker", ""), title=c.get("title", ""), rows=rows, note=c.get("note"))
    if c["type"] == "squad_auto":
        rows = [dict(k=f"{(pn or n).split()[-1]} <span style='opacity:.6'>· born {yob}</span>", v=f"{b} → {o}", why=f"{pos} · {ev} evo steps" if ev else f"{pos} · no evos")
                for n, pn, yob, o, pos, ev, b in con.execute(
                    """SELECT c.name, p.name, p.birth_year, c.current_ovr, c.current_positions, c.evo_count, i.ovr
                         FROM fut_squad_slots s JOIN fut_club_players c ON c.account_id=s.account_id AND c.ea_item_id=s.ea_item_id
                         JOIN players p ON p.id=c.player_id LEFT JOIN player_card_items i ON i.ea_item_id=c.ea_item_id
                        WHERE s.account_id=? AND p.birth_year>=? ORDER BY p.birth_year DESC, c.current_ovr DESC""",
                    (c.get("account", 1), c.get("born_from", 2000)))]
        a, b = c.get("slice", [0, len(rows)])
        return dict(type="rows", kicker=c.get("kicker", ""), title=c.get("title", ""), rows=rows[a:b], note=c.get("note"))
    if c["type"] == "squadpitch_auto":   # 내 스쿼드 선발 11명 — 슬롯 순서 = 인게임 전술 포지션 순서(fut_tactic_roles 최신)
        acc = c.get("account", 1)
        names = [r[0] for r in con.execute("""SELECT position_name FROM fut_tactic_roles WHERE account_id=? AND pulled=
                                               (SELECT MAX(pulled) FROM fut_tactic_roles WHERE account_id=?) ORDER BY rowid""", (acc, acc))]
        pos, seen = [], {}
        for n in names:   # 같은 이름이 둘이면 먼저 나온 쪽 = 오른쪽(EA 슬롯 순서: RB → CB → CB → LB)
            seen[n] = seen.get(n, 0) + 1
            pos.append({"CB": ("RCB", "LCB"), "CDM": ("RDM", "LDM"), "CM": ("RCM", "LCM"), "ST": ("ST", "LS")}.get(n, (n, n))[seen[n] - 1] if names.count(n) > 1 else n)
        pts = []
        for idx, nm, pn, o, ps in con.execute("""SELECT s.idx, c.name, p.name, c.current_ovr, c.current_playstyles FROM fut_squad_slots s
                                                   JOIN fut_club_players c ON c.account_id=s.account_id AND c.ea_item_id=s.ea_item_id
                                                   LEFT JOIN players p ON p.id=c.player_id WHERE s.account_id=? AND s.grp='XI' ORDER BY s.idx""", (acc,)):
            x, y = POS_XY.get(pos[idx], (50, 50))
            pls = [q.strip() for q in (ps or "").split(",") if q.strip()]
            pts.append(dict(x=x, y=y, short=(pn or nm).split()[-1], role=f"{o} · {pos[idx]}", focus=next((q for q in pls if q.endswith("+")), pls[0] if pls else "")))
        return dict(type="rolepitch", kicker=c.get("kicker", ""), title=c.get("title", ""), players=pts, counts={}, legend={},
                    note=c.get("note", "Under each name = OVR · position / signature PlayStyle (+ = PlayStyle+)"),
                    src=c.get("src", "Our club (fut.gg GG Club sync) · drawn by us"))
    if c["type"] == "attrs_auto":   # 세부 능력치(current_attrs — 한국어 키) 묶음 · 라벨은 content가 영어로
        a = six(con.execute("SELECT current_attrs FROM fut_club_players WHERE id=?", (c["cid"],)).fetchone()[0])
        rows = []
        for head, keys in c["groups"]:
            miss = [k for k, _ in keys if k not in a]
            if miss:
                sys.exit(f"⛔ 클럽 카드 {c['cid']} 세부 능력치에 {miss} 없음")
            rows.append(dict(k=head, v=" · ".join(f"{en} {a[k]}" for k, en in keys), why=c.get("why", {}).get(head, "")))
        return dict(type="rows", kicker=c.get("kicker", ""), title=c.get("title", ""), rows=rows, note=c.get("note"),
                    src=c.get("src", "Our club card's in-game attributes (fut.gg GG Club sync)"))
    sys.exit(f"⛔ 알 수 없는 자동 카드 {c['type']}")


POST_AUTO = ("clubcard_auto", "evo_auto", "squad_auto", "squadpitch_auto", "attrs_auto")


def chart_from_segs(segs, events):
    """def_x 구간(5분 이상 · 열린 끝 구간 포함)을 빌라/상대 두 줄로. events={'against':[분], 'for':[분]}."""
    keep = sorted({(a, b) for s, a, b, _ in segs if b is None or b - a >= 5})
    val = {(s, a, b): v for s, a, b, v in segs}
    labels = [f"{a}–{b}′" if b is not None else f"{a}′~" for a, b in keep]
    bands = []
    for kind in ("against", "for"):
        for mnt in events.get(kind, []):
            idx = [i for i, (a, b) in enumerate(keep) if a <= mnt]          # 생략된 짧은 구간의 사건은 직전 구간에 붙인다
            if idx:
                bands.append(dict(i=idx[-1], kind=kind))
    half = max([i for i, (a, b) in enumerate(keep) if b is not None and b <= 45] or [0])
    return dict(labels=labels, villa=[val.get(("v", a, b)) for a, b in keep], opp=[val.get(("o", a, b)) for a, b in keep],
                bands=bands, divider=dict(after=half, label="Half-time" if LANG == "en" else "하프타임"),
                ylabel="Average defensive-action height (0 = own goal · 100 = opponent goal)" if LANG == "en"
                else "수비 액션 평균 높이(0=자기 골문 · 100=상대 골문)")


def ws_load(path):
    d = json.loads((ROOT / path).read_text())
    return d, d["events"]


def ws_ids(d, team_name):
    for side in ("home", "away"):
        if team_name.lower() in d[side]["name"].lower() or d[side]["name"].lower() in team_name.lower():
            return d[side]["teamId"]
    sys.exit(f"⛔ WS JSON에 「{team_name}」 팀이 없다")


def label(d, pid, ko):
    n = d["playerIdNameDictionary"].get(str(pid), str(pid))
    last = n.split()[-1]
    return ko.get(n) or ko.get(last) or last


SETPIECE = {"corner", "set-piece", "free-kick", "throw-in-set-piece", "fromcorner", "setpiece", "freekick", "throwinsetpiece"}


def match_end(db):
    return max([90] + [e["min"] for e in db["evs"]] + [s["min"] for s in db["shots"]] + [m for m, _ in db["mom"]])


def seg_cuts(content_card, db):
    """기본 구간 = 전반 · 후반을 빌라 교체 시점으로 나눈 것(6분 안에 붙은 교체는 하나로) — 구간 지표 경계를 그대로 쓰면 13구간이 돼 못 읽는다(팰리스전 시험)."""
    if content_card.get("cuts"):
        return content_card["cuts"]
    cuts = [0, 45]
    for m in sorted({e["min"] for e in db["evs"] if e["kind"] == "sub" and e["side"] == "v"}):
        if m - cuts[-1] >= 6 and match_end(db) - m >= 6:
            cuts.append(m)
    return cuts + [match_end(db) + 1]


def seg_label(a, b, end):
    return f"{a}′+" if b > end else f"{a}–{b}′"


def auto_card(c, t, db, d, events, vid, oid, ko):
    """새 카드 6종 — 숫자는 DB·WS에서 스크립트가 채우고, 세션은 제목·해설(notes)만 쓴다."""
    en = LANG == "en"
    base = {k: c[k] for k in ("kicker", "title", "notes", "note") if k in c}
    if t == "shotmap_auto":
        sh = db["shots"]
        if not sh:
            sys.exit("⛔ shotmap_auto — match_shots(SofaScore)가 없다")
        top = sorted(sh, key=lambda s: -s["xg"])[:c.get("label_top", 3)]
        pts = []
        for s in sh:   # SofaScore 슛맵: x = 공격 골라인까지 거리 · y = 좌우(낮음 = 오른쪽) → 빌라는 위로, 상대는 아래로 공격
            x, y = (100 - s["y"], 100 - s["x"]) if s["side"] == "v" else (s["y"], s["x"])
            lab = f"{s['min']}′" if (s in top or s["outcome"] == "goal") else ""
            pts.append(dict(side=s["side"], x=round(x, 1), y=round(y, 1), xg=round(s["xg"], 2), outcome=s["outcome"], lab=lab))
        def tot(side):
            ss = [s for s in sh if s["side"] == side]
            return len(ss), sum(s["xg"] for s in ss), sum(1 for s in ss if s["outcome"] in ("goal", "save")), sum(1 for s in ss if s["outcome"] == "goal")
        cards = []
        for side, nm, cls in (("v", L2("빌라", "Villa"), "v"), ("o", db["opp_short_name"], "p")):
            n, xg, ot, g = tot(side)
            cards.append(dict(who=nm, cls=cls, head=f"{L2('슈팅', 'Shots')} {n} · xG {xg:.2f}", body=f"{L2('유효', 'On target')} {ot} · {L2('골', 'Goals')} {g}"))
        cards.append(dict(pill=L2("가장 큰 기회", "Biggest chances"), head="<br>".join(
            f"{s['min']}′ {s['name']} <span class='m'>{s['xg']:.2f}</span> · {OUTCOME[s['outcome']][1 if en else 0] if s['outcome'] in OUTCOME else s['outcome']}" for s in top)))
        return dict(base, type="shotmap", shots=pts, cards=c.get("cards") or cards,
                    note=c.get("note") or L2("원 크기 = xG · 채운 원 = 골 · 빌라는 위로, 상대는 아래로 공격 · SofaScore 슛맵",
                                             "Circle size = xG · filled = goal · Villa attack up, opponent down · SofaScore shot map"))
    if t == "timeline_auto":
        end = match_end(db)
        goals = [e for e in db["evs"] if e["kind"] in ("goal", "own_goal", "penalty_goal")]
        state, segs, last, sv, so = 0, [], 0, 0, 0
        for g in goals:
            segs.append(dict(a=last, b=g["min"], s=(sv > so) - (sv < so)))
            sv, so, last = g["sv"] if g["sv"] is not None else sv + (g["side"] == "v"), g["so"] if g["so"] is not None else so + (g["side"] == "o"), g["min"]
        segs.append(dict(a=last, b=end, s=(sv > so) - (sv < so)))
        mins = {k: sum(x["b"] - x["a"] for x in segs if x["s"] == k) for k in (1, 0, -1)}
        marks = [dict(min=g["min"], side=g["side"], lab=f"{g['min']}′ {g['name']}", score=f"{g['sv']}–{g['so']}") for g in goals]
        subs = [dict(min=e["min"], side=e["side"], lab=f"{e['min']}′ {e['name']}") for e in db["evs"] if e["kind"] == "sub" and e["side"] == "v"]
        return dict(base, type="timeline", end=end, segs=segs, marks=marks, subs=subs,
                    tiles=[dict(l=L2("리드", "Leading"), n=f"{mins[1]}′"), dict(l=L2("동점", "Level"), n=f"{mins[0]}′"), dict(l=L2("열세", "Trailing"), n=f"{mins[-1]}′")])
    if t == "segbars_auto":
        cuts, end = seg_cuts(c, db), match_end(db)
        bars = []
        for a, b in zip(cuts, cuts[1:]):
            row = dict(lab=seg_label(a, b, end), len=min(b, end) - a)
            for side in ("v", "o"):
                ss = [s for s in db["shots"] if s["side"] == side and a <= s["min"] < b]
                row[side] = dict(n=len(ss), xg=round(sum(s["xg"] for s in ss), 2))
            bars.append(row)
        return dict(base, type="segbars", bars=bars)
    if t == "xgmix_auto":
        def mix(side):
            o = {"open": 0.0, "set": 0.0, "pen": 0.0}
            for s in db["shots"]:
                if s["side"] == side:
                    o["pen" if s["sit"] == "penalty" else "set" if s["sit"] in SETPIECE else "open"] += s["xg"]
            return {k: round(v, 2) for k, v in o.items()}
        return dict(base, type="xgmix", v=mix("v"), o=mix("o"))
    if t == "momentum_auto":
        if not db["mom"]:
            sys.exit("⛔ momentum_auto — match_momentum이 없다")
        sign = 1 if db["venue"] == "H" else -1   # SofaScore 모멘텀: 양수 = 홈
        marks = [dict(min=e["min"], side=e["side"], kind="goal" if e["kind"] != "sub" else "sub", lab=f"{e['min']}′ {e['name']}")
                 for e in db["evs"] if e["kind"] in ("goal", "own_goal", "penalty_goal") or (e["kind"] == "sub" and e["side"] == "v" and c.get("subs", True))]
        return dict(base, type="momentum", pts=[[m, v * sign] for m, v in db["mom"]], end=match_end(db), marks=marks)
    if t == "playermove_auto":
        if not events:
            sys.exit("⛔ playermove_auto에는 content.ws_json이 필요하다")
        cuts, end = seg_cuts(c, db), match_end(db)
        tid = vid if c.get("team", "v") == "v" else oid
        pos = segment_positions(events, tid, cuts)
        names = d["playerIdNameDictionary"]
        lines = []
        for want in c["players"]:
            pid = next((int(p) for p, n in names.items() if want.lower() in n.lower() and int(p) in pos), None)
            if pid is None:
                sys.exit(f"⛔ playermove_auto — WS JSON에 「{want}」(이 팀 볼 관여)가 없다")
            pts = [None if q is None or q[2] < c.get("min_events", 3) else dict(x=round(100 - q[1], 1), y=q[0], n=q[2]) for q in pos[pid]]
            lines.append(dict(name=label(d, pid, ko), pts=pts))
        return dict(base, type="playermove", segs=[seg_label(a, b, end) for a, b in zip(cuts, cuts[1:])], lines=lines,
                    color=V_COLOR if c.get("team", "v") == "v" else P_COLOR)
    return None


def L2(ko, en):
    return en if LANG == "en" else ko


OUTCOME = {"goal": ("골", "goal"), "save": ("선방", "saved"), "miss": ("빗나감", "off target"), "block": ("블록", "blocked"), "post": ("골대", "woodwork")}
V_COLOR, P_COLOR = "#b8336a", "#2f63c9"


NEW_AUTO = ("shotmap_auto", "timeline_auto", "segbars_auto", "xgmix_auto", "momentum_auto", "playermove_auto")


def expand(content, db):
    ws = content.get("ws_json")
    d = events = None
    if ws:
        d, events = ws_load(ws)
        vid = ws_ids(d, "Aston Villa")
        oid = [d[s]["teamId"] for s in ("home", "away") if d[s]["teamId"] != vid][0]
    ko = {} if LANG == "en" else dict(content.get("names_ko", {}))   # 영문판은 WhoScored 이름(성)을 그대로
    cards = []
    for c in content["cards"]:
        t = c["type"]
        if t in POST_AUTO:
            cards.append(post_card(c))
            continue
        if t in ("playerheat_auto", "fccard_auto"):
            cards.append(player_card(c, db))
            continue
        if t in NEW_AUTO:
            cards.append(dict(auto_card(c, t, db, d, events, vid if ws else None, oid if ws else None, ko), **{k: c[k] for k in ("match_special", "special_why") if k in c}))
            continue
        if t == "roles_auto":
            st = [p for p in db["players"] if p["starter"]]
            pts = []
            for p in st:
                x, y = POS_XY.get(p["pos"], (50, 50))
                m = c.get("roles") == "match"   # "match" = 이 경기 처방 역할(세팅 캐러셀 「vs 상대」) · 기본 = 시즌 정본
                pts.append(dict(x=x, y=y, short=p["name"], role=p["match_role"] if m else p["canon_role"] or p["match_role"],
                                focus=p["match_focus"] if m else p["canon_focus"] or p["match_focus"], verdict=p["verdict"]))
            counts = {}
            for p in st:
                counts[p["verdict"]] = counts.get(p["verdict"], 0) + 1
            en = LANG == "en"
            cards.append(dict(type="rolepitch", kicker=c.get("kicker", "FC27 player roles — at a glance" if en else "FC27 선수 역할 — 한눈에"),
                              title=c.get("title", "Season plan roles vs<br>this match's data" if en else "시즌 정본 역할과<br>이 경기 실측 비교"), players=pts, counts=counts,
                              legend={"same": "Top role from match data = plan role", "nodecide": "Top two roles within 0.05 — no call",
                                      "diff": "Data points to another role — one match doesn't change the plan"} if en else
                                     {"same": "실측 1위 역할이 정본과 같다", "nodecide": "1·2위 격차 0.05 미만 — 판정 보류",
                                      "diff": "실측이 다른 역할을 가리킨다 — 한 경기로 정본을 바꾸지 않는다"},
                              src="Role fit = heatmap + match stats · plan = season role plan" if en else "역할 판정 = 히트맵 + 경기 스탯 합산(core/role_stats) · 정본 = 시즌 슬롯 정본"))
            for g in (() if c.get("pitch_only") else ("back", "mid", "att", "sub")):   # pitch_only = 한눈에 카드만(인스타 20장 상한)
                ps = [p for p in db["players"] if group_of(p["pos"], p["starter"]) == g]
                for i in range(0, len(ps), 3):
                    k, ti = c.get("titles", {}).get(g, GROUP_TITLES[g])
                    cards.append(dict(type="roles", kicker=k + (f" ({i // 3 + 1})" if len(ps) > 3 else ""), title=ti,
                                      players=[dict(p, why=content["why"][p["key"]]) for p in ps[i:i + 3]],
                                      note=c.get("notes", {}).get(g) if i + 3 >= len(ps) else None,
                                      src="정본 = 시즌 슬롯 정본 · 이 경기 = 실측 1위 역할(적합도 · 1·2위 격차)"))
        elif t in ("heat_auto", "pass_auto"):
            if not events:
                sys.exit(f"⛔ {t}에는 content.ws_json(WhoScored matchCentreData)이 필요하다")
            tid = vid if c.get("team", "v") == "v" else oid
            halves = []
            for per, lab in ((1, "1st half"), (2, "2nd half")) if LANG == "en" else ((1, "전반"), (2, "후반")):
                if t == "heat_auto":
                    cells, n = team_touch_cells(events, tid, per)
                    halves.append(dict(label=lab, cells=cells, n=n))
                else:
                    net = pass_network(events, tid, per)
                    keep = {p: v for p, v in net["nodes"].items() if v[2] >= c.get("min_events", 10)}
                    nodes = [dict(id=p, x=round(100 - v[1], 1), y=v[0], n=v[2], name=label(d, p, ko)) for p, v in keep.items()]
                    edges = [dict(a=[100 - keep[a][1], keep[a][0]], b=[100 - keep[b][1], keep[b][0]], k=k)
                             for (a, b), k in net["edges"].items() if a in keep and b in keep and k >= c.get("min_pass", 3)]
                    top = sorted(((k, label(d, a, ko), label(d, b, ko)) for (a, b), k in net["edges"].items()), reverse=True)[:3]
                    halves.append(dict(label=lab, nodes=nodes, edges=edges, passes=net["passes"], top=top))
            cards.append(dict(c, type="heat" if t == "heat_auto" else "pass", halves=halves,
                              color="#e05a92" if c.get("team", "v") == "v" else "#5b8cf0",
                              src=c.get("src", ("WhoScored (Opta) events · up = attacking direction · " + ("number = vs busiest cell (X) /10" if t == "heat_auto" else "dot size = ball events · line width = pass links"))
                                        if LANG == "en" else ("WhoScored(Opta) 이벤트 · 위 = 공격 방향 · " + ("숫자 = 최다 칸(X) 대비 /10" if t == "heat_auto" else "점 크기 = 볼 이벤트 · 선 굵기 = 패스 연결")))))
        else:
            cards.append(c)
    return cards


def todo_paths(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from todo_paths(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from todo_paths(v, f"{path}[{i}]")
    elif isinstance(o, str) and "TODO" in o:
        yield path


def scaffold(db, out, rid):
    f = out / "content.json"
    if f.exists():
        sys.exit(f"⛔ {f} 이미 있음 — 덮어쓰지 않는다")
    ws = sorted(glob.glob(str(ROOT / f"reports/match-watch/data/{db['date']}-avl-ws-*.json")))
    ko = {}
    for p in db["players"]:
        ko[p["key"]] = p["name"]
    skel = {
        "_how": "TODO 문자열이 남아 있으면 렌더가 멈춘다. 카드 종류·필드는 scripts/social/template.html R 표 · 팰리스전 content.json이 완성 예시.",
        "brand": "tactics 매치 해설",
        "ws_json": str(Path(ws[0]).relative_to(ROOT)) if ws else "TODO WhoScored matchCentreData JSON 경로",
        "names_ko": ko,
        "chart_events": {"against": ["TODO 실점 분(숫자)"], "for": ["TODO 득점 분(숫자)"]},
        "chart_title": "TODO 흐름 그래프 제목",
        "shapes": {"villa": [["TODO 이름", 50, 6, 50, 6]], "opp": [["TODO 이름", 50, 96, 50, 96]], "opp_hl": [], "villa_hl": [], "opp_back": []},
        "morph": {"kicker": "TODO", "a": "TODO 전반 형태", "b": "TODO 후반 형태", "note": "형태 도식(국면 형태 · 실측 평균 위치 아님)"},
        "why": {p["key"]: f"TODO {p['pos']} {p['name']} — 왜 이 역할인가(정본 근거 + 이 경기 장면·숫자)" for p in db["players"]},
        "cards": [
            {"type": "cover", "kicker": "경기 해설", "title": "TODO", "sub": "TODO", "tiles": [], "next": "TODO"},
            {"type": "facts", "kicker": "한눈에", "title": "TODO", "tiles": [], "items": []},
            {"type": "shape", "kicker": "1 · 두 감독의 계획", "title": "TODO", "t": 0, "cards": []},
            {"type": "events", "kicker": "2 · 실점", "title": "TODO", "arrows": [], "cards": []},
            {"type": "quote", "person": "emery", "kicker": "TODO 언제·어디서 한 말(경기 전/후 회견)", "when": "TODO", "auto_caption": False,
             "quotes": [{"ko": "TODO 한국어 번역", "orig": "TODO 원문"}], "ctx": "TODO 이 말이 가리키는 장면·숫자", "src": "TODO 출처"},
            {"type": "heat_auto", "team": "v", "kicker": "3 · 빌라 히트맵", "title": "TODO", "notes": [{"head": "TODO", "body": "TODO"}]},
            {"type": "pass_auto", "team": "v", "kicker": "4 · 빌라 패스맵", "title": "TODO", "notes": [{"head": "TODO", "body": "TODO"}]},
            {"type": "heat_auto", "team": "o", "kicker": "5 · 상대 히트맵", "title": "TODO", "notes": [{"head": "TODO", "body": "TODO"}]},
            {"type": "pass_auto", "team": "o", "kicker": "6 · 상대 패스맵", "title": "TODO", "min_pass": 2, "notes": [{"head": "TODO", "body": "TODO"}]},
            {"type": "shape", "kicker": "7 · 전술 변화", "title": "TODO", "t": 1, "cards": []},
            {"type": "chart", "kicker": "8 · 경기 흐름", "title": "TODO", "tiles": []},
            {"type": "events", "kicker": "9 · 득점", "title": "TODO", "arrows": [], "cards": []},
            {"type": "quote", "person": "TODO 상대 감독 id(scripts/social/people.json에 없으면 등록)", "kicker": "TODO 상대 감독의 말", "when": "TODO",
             "auto_caption": False, "quotes": [{"ko": "TODO 한국어 번역", "orig": "TODO 원문"}], "ctx": "TODO 이 말이 가리키는 장면·숫자", "src": "TODO 출처"},
            {"type": "rows", "kicker": "10 · FC27 팀 설정", "title": "TODO", "rows": []},
            {"type": "roles_auto"},
            {"type": "rows", "kicker": "FC27 · 교체/전환 프리셋", "title": "TODO", "rows": []},
            {"type": "list", "kicker": "TODO 이 경기 특화", "title": "TODO", "items": [], "match_special": True,
             "special_why": "TODO 왜 이 경기에 이 카드가 필요한가 — 기본 구성에 없는 이 경기만의 이야기(필요하면 여러 장 · 아무 카드 종류나)"},
            {"type": "list", "kicker": "다음 경기", "title": "TODO", "items": [], "note": "TODO"},
        ],
        "caption": "TODO 인스타 캡션(해시태그 포함)",
    }
    f.write_text(json.dumps(skel, ensure_ascii=False, indent=1))
    print(f"✅ 뼈대 → {f.relative_to(ROOT)} — TODO를 채운 뒤 `python3 scripts/social_cards.py --report {rid}`")


def shot(html, out_png, query):
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--window-size=1080,1350", "--virtual-time-budget=1200", f"--screenshot={out_png}",
                    f"{html.as_uri()}?{query}"], check=True, capture_output=True)


def ff(*a):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *a], check=True)


def anim(html, out, name, kind, tmp):
    fr = tmp / kind
    fr.mkdir(parents=True, exist_ok=True)
    seq = ([0.0] * 14 + [k / 24 for k in range(1, 25)] + [1.0] * 22) if kind == "morph" else ([k / 32 for k in range(33)] + [1.0] * 24)
    cache = {}
    for i, t in enumerate(seq, 1):
        p = fr / f"f{i:03d}.png"
        if t in cache:
            shutil.copy(cache[t], p)
        else:
            shot(html, p, f"a={kind}&t={t}")
            cache[t] = p
    ff("-framerate", str(FPS), "-i", str(fr / "f%03d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
       "-movflags", "+faststart", str(out / f"{name}.mp4"))
    ff("-framerate", str(FPS), "-i", str(fr / "f%03d.png"), "-vf",
       "scale=540:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer", "-loop", "0",
       str(out / f"{name}.gif"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=int)
    ap.add_argument("--post", help="경기 없는 날 게시물 폴더(reports/social/posts/<게시일>-<이름>/content.en.json → 같은 폴더) — 시리즈 C·D·E · 게시 일정 reports/social/posts/README.md")
    ap.add_argument("--scaffold", action="store_true")
    ap.add_argument("--no-anim", action="store_true")
    ap.add_argument("--lang", choices=("ko", "en"), default="ko", help="en = 인스타용 영문판(content.en.json → <slug>/en/ · 카드 20장 이하)")
    ap.add_argument("--quick", action="store_true", help="= --part quick")
    ap.add_argument("--part", choices=tuple(PARTS), help="인스타 나눠 올리기(영문 · content.<part>.en.json → <slug>/<part>/) — quick 8장 · story 10장(특화+인터뷰) · setup 10장(역할)")
    a = ap.parse_args()
    part = "post" if a.post else "quick" if a.quick else a.part
    global LANG
    LANG = "en" if part else a.lang
    if not a.post and a.report is None:
        ap.error("--report 또는 --post")

    if a.post:   # 경기 없는 날 게시물 — 경기 재료 없이 같은 게이트·렌더·릴스·캡션을 탄다
        out = (ROOT / a.post).resolve()
        slug = out.name
        db = dict(path=None, players=[], segs=[], result="-", venue="H", opp="", comp="", date=slug[:10], setup=None)
        src = out / "content.en.json"
        if not src.exists():
            sys.exit(f"⛔ {src} 없음")
    else:
        con = connect_db(DB)
        db = load_db(con, a.report)
        con.close()
        slug = Path(db["path"]).stem if db["path"] else f"report-{a.report}"
        out = ROOT / "reports/match-watch/social" / slug
        out.mkdir(parents=True, exist_ok=True)
    if a.scaffold:
        return scaffold(db, out, a.report)

    if a.post:
        pass
    elif part:
        src = out / f"content.{part}.en.json"
        if not src.exists():
            sys.exit(f"⛔ {src.relative_to(ROOT)} 없음 — 영문 {PARTS[part][0]}장 이하로 쓴다(구성: match-watch 런북 §2-4 「인스타 나눠 올리기」)")
        out = out / part
        out.mkdir(exist_ok=True)
    elif LANG == "en":
        src = out / "content.en.json"
        if not src.exists():
            sys.exit(f"⛔ {src.relative_to(ROOT)} 없음 — 한국어판 content.json을 바탕으로 인스타용 영문판을 쓴다(카드 {EN_MAX_CARDS}장 이하 · 인용은 orig만)")
        out = out / "en"
        out.mkdir(exist_ok=True)
    else:
        src = out / "content.json"
    content = json.loads(src.read_text())
    left = list(todo_paths(content))
    need_why = any(c["type"] == "roles_auto" and not c.get("pitch_only") for c in content["cards"])
    miss = [p["key"] for p in db["players"] if need_why and not content.get("why", {}).get(p["key"])]
    if left or miss:
        sys.exit("⛔ 렌더 거부 — " + (f"TODO {len(left)}칸: {', '.join(left[:8])} " if left else "")
                 + (f"· 역할 「왜」 없는 선수 {len(miss)}명: {', '.join(miss)}" if miss else ""))
    cap_max, need_sp, need_q, need_roles = PARTS.get(part, (EN_MAX_CARDS, True, True, True))
    if part and len(content["cards"]) > cap_max:
        sys.exit(f"⛔ {part} 카드 {len(content['cards'])}장 — {cap_max}장 이하로")
    tags = re.findall(r"#\w+", content.get("caption", ""))
    if LANG == "en" and len(tags) > IG_MAX_TAGS:
        sys.exit(f"⛔ 캡션 해시태그 {len(tags)}개 — 인스타 상한 {IG_MAX_TAGS}개(넘으면 게시 안 됨) · 예: #AstonVilla #AVFC #EAFC27 #FC27Tactics + 상대 팀")
    if LANG == "en":
        first = content.get("caption", "").strip().split("\n")[0]
        if SEARCH_KW.lower() not in first.lower():
            sys.exit(f"⛔ 캡션 첫 줄에 「{SEARCH_KW}」가 없다 — 검색은 해시태그가 아니라 문장을 읽는다 · 예: 「Aston Villa vs PSG tactics: …」(첫 줄: {first[:60]!r})")
        if not content.get("alt") or SEARCH_KW.lower() not in content["alt"].lower():
            sys.exit(f"⛔ content.alt(대체 텍스트 한 줄 · 「{SEARCH_KW}」 포함)가 없다 — 예: 「Aston Villa vs PSG tactics: deep 4-4-2 block, EA FC27 setup」")
        if part == "setup":
            code = content.get("tactic_code")
            if not code:
                print("⚠️ FC27 전술 공유 코드(content.tactic_code) 없음 — 저장·공유를 부르는 가장 강한 카드다. 사용자에게 게임에서 저장한 코드를 요청하고 종료 보고에 적는다")
            elif code not in content.get("caption", "") or not any(code in json.dumps(c, ensure_ascii=False) for c in content["cards"]):
                sys.exit(f"⛔ 전술 코드 {code}가 캡션과 카드 양쪽에 있어야 한다(표지나 첫 세팅 카드 · 캡션 첫 단락)")
    if part in ("player", "player2") and not {"playerheat_auto", "fccard_auto"} <= {c["type"] for c in content["cards"]}:
        sys.exit("⛔ 선수 카드 게시물은 playerheat_auto(실경기 터치·숫자·역할)와 fccard_auto(FC27 카드)가 둘 다 있어야 한다 — 전술과 선수를 잇는 게시물")
    if need_roles and not any(c["type"] == "roles_auto" for c in content["cards"]):
        sys.exit("⛔ roles_auto 카드가 없다 — 선수 역할·이유 카드는 빠질 수 없다(2026-12-08 사용자 지시)")
    # ⭐ 경기 특화 카드(2026-12-08 사용자 지시 「기본적인 템플릿이나 구성은 가져가더라도 해당 경기마다 좀 더 보완하거나
    #    제공할 컨텐츠가 있다면 경기에 맞게 제공」) — 기본 구성만 복사한 캐러셀은 렌더하지 않는다.
    sp = [c for c in content["cards"] if c.get("match_special")]
    if need_sp and not sp or not all(c.get("special_why") for c in sp):
        sys.exit("⛔ 경기 특화 카드가 없다 — 이 경기만의 이야기(결정적 선수·장면·상대 특성·이적 신입 등)를 담은 카드에 "
                 "\"match_special\": true와 \"special_why\": \"왜 이 경기에 필요한가\"를 붙여 1장 이상 넣는다")

    # ⭐ 인터뷰 카드(2026-12-08 사용자 지시 「인터뷰 전문 내용들을 실제 감독 얼굴등을 일러스트처럼 넣어서 좀더 몰입」)
    #    인물 = scripts/social/people.json(자체 일러스트 사양 — 사진 없음) · 인용 = 번역 + 원문(불변규칙 11)
    people = json.loads(PEOPLE.read_text())
    for p in people.values():   # 실제 얼굴(재사용 허락 사진 · 일러스트풍 가공)은 data URI로 싣는다 — render.html 위치와 무관하게 열린다
        if isinstance(p, dict) and p.get("photo"):
            ph = PEOPLE.parent / p["photo"]
            if not p.get("photo_credit") or (LANG == "en" and not p.get("photo_credit_en")):
                sys.exit(f"⛔ {ph.name} — 사진에는 photo_credit(촬영자 · 라이선스)이 있어야 한다")
            p["photo_uri"] = "data:image/jpeg;base64," + base64.b64encode(ph.read_bytes()).decode()
    qs = [c for c in content["cards"] if c["type"] == "quote"]
    if not qs and need_q:   # 빠른판·세팅판은 인터뷰를 요구하지 않는다 — 있으면 같은 검사
        sys.exit("⛔ 인터뷰 카드(type quote)가 없다 — 경기 전·후 회견에서 감독(양 팀) 발언을 1장 이상 넣는다")
    for c in qs:
        if c.get("person") not in people:
            sys.exit(f"⛔ 인터뷰 카드 인물 {c.get('person')!r}가 scripts/social/people.json에 없다 — 머리·수염·안경·옷 색을 넣어 등록한다")
        if not c.get("quotes") or not all((LANG == "en" or q.get("ko")) and q.get("orig") for q in c["quotes"]):
            sys.exit(f"⛔ 인터뷰 카드({c.get('person')}) — 인용마다 ko(번역)와 orig(원문)가 둘 다 있어야 한다(불변규칙 11)")

    if a.post:
        data = dict(header=content["header"], brand=content.get("brand"), source=content.get("source", ""), people=people, lang=LANG)
    else:
        data = match_header(db, content, people)
    data["cards"] = expand(content, db)
    if LANG == "en" and len(data["cards"]) > EN_MAX_CARDS:
        sys.exit(f"⛔ 영문판 카드 {len(data['cards'])}장 — 인스타 한 게시물 상한 {EN_MAX_CARDS}장을 넘는다(roles_auto에 pitch_only · 카드 줄이기)")
    html = out / "render.html"
    html.write_text(TEMPLATE.read_text().replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False)))
    render_rest(a, part, slug, out, html, data, content, db)


def match_header(db, content, people):
    vs, os_ = (db["result"] or "-").split("-")[:2] if db["venue"] == "H" else list(reversed((db["result"] or "-").split("-")[:2]))
    # 카드 머리 상대 약칭 — 마지막 단어만 쓰면 「Ipswich Town → TOWN」이 된다(2026-12-08 입스위치전 발견)
    SHORT = {"Manchester United": "MAN UTD", "Manchester City": "MAN CITY", "Paris Saint-Germain": "PSG",
             "Tottenham Hotspur": "SPURS", "Nottingham Forest": "FOREST", "Brighton & Hove Albion": "BRIGHTON"}
    GENERIC = {"FC", "AFC", "CF", "KV", "FK", "Club", "Town", "City", "United", "Albion"}
    words = [w for w in db["opp"].split() if w not in GENERIC] or db["opp"].split()
    opp_short = SHORT.get(db["opp"], words[-1]).upper()
    db["opp_short_name"] = SHORT.get(db["opp"], words[-1]).title() if LANG == "en" else (content.get("opp_ko") or "상대")   # 한국어판은 content.opp_ko(예: 「팰리스」) · 없으면 「상대」
    data = dict(header=f"<b>VILLA {vs}–{os_} {opp_short}</b> · {db['comp']} · {db['date'][5:].replace('-', '.')}",
                brand=content.get("brand"), source=content.get("source", "데이터 WhoScored(Opta) · FotMob · SofaScore"),
                shapes=content.get("shapes"), morph=content.get("morph"), people=people, lang=LANG)
    if db["segs"]:
        data["chart"] = dict(chart_from_segs(db["segs"], content.get("chart_events", {})), title=content.get("chart_title", ""))
    return data


def render_rest(a, part, slug, out, html, data, content, db):
    for old in out.glob("slide-*.png"):
        old.unlink()
    n = len(data["cards"])
    for i in range(1, n + 1):
        shot(html, out / f"slide-{i:02d}.png", f"s={i}")
    print(f"✅ 카드 {n}장 → {out.relative_to(ROOT)}/slide-01..{n:02d}.png")

    vids = []
    if not a.no_anim:
        tmp = Path("/private/tmp/tactics-social-frames") / (slug + (f"-{part}" if part else "-en" if LANG == "en" else ""))
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True, exist_ok=True)
        if data.get("shapes") and data.get("morph"):
            anim(html, out, "anim-shape", "morph", tmp)
            vids.append(("anim-shape", "형태 변화"))
        if data.get("chart"):
            anim(html, out, "anim-flow", "chart", tmp)
            vids.append(("anim-flow", "흐름 그래프"))
        # 릴스: 카드 전부(3.2초 · 인터뷰 5초) · 형태 카드(t=1) 앞에 형태 애니 · 흐름 카드 앞에 흐름 애니
        parts, i = [], 0
        for k, c in enumerate(data["cards"], 1):
            if c["type"] == "shape" and c.get("t") and (out / "anim-shape.mp4").exists():
                parts.append(["-i", str(out / "anim-shape.mp4")])
            if c["type"] == "chart" and (out / "anim-flow.mp4").exists():
                parts.append(["-i", str(out / "anim-flow.mp4")])   # 그려지는 애니 뒤에 카드(숫자 칸 포함)도 이어서 — 영상에 빠지는 카드가 없게(2026-12-08)
            parts.append(["-loop", "1", "-t", "5" if c["type"] == "quote" else "3.2", "-i", str(out / f"slide-{k:02d}.png")])   # 인터뷰는 읽을 시간
        lst = tmp / "list.txt"
        with lst.open("w") as fh:
            for p in parts:
                i += 1
                seg = tmp / f"p{i:02d}.mp4"
                ff(*p, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-vf", "scale=1080:1350,setsar=1", str(seg))
                fh.write(f"file '{seg}'\n")
        ff("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out / "reel-4x5.mp4"))
        print(f"✅ 애니 {len(vids)} · 릴스 reel-4x5.mp4")
        if LANG == "en":   # 인스타 릴스 탭은 9:16 — 4:5 카드를 세로 캔버스 가운데 두고 짧게(첫 2초 = 표지 결론)
            reels = content.get("reels") or {"a": REEL_DEFAULT}   # a = 정규 릴스 · 그 밖의 이름 = 트라이얼 릴스(첫 장만 바꿔 훅 비교)
            # 릴스엔 넘길 장이 없다 — 표지의 「Swipe → …」 줄을 뺀 릴스용 표지(reel-cover.png)를 따로 찍는다(2026-12-10 릴스 비중 확대)
            cover = None
            if data["cards"] and data["cards"][0]["type"] == "cover" and data["cards"][0].get("next"):
                rd = dict(data, cards=[dict(data["cards"][0], next=None)] + data["cards"][1:])
                rh = out / "render-reel.html"
                rh.write_text(TEMPLATE.read_text().replace("/*__DATA__*/null", json.dumps(rd, ensure_ascii=False)))
                cover = out / "reel-cover.png"
                shot(rh, cover, "s=1")
                rh.unlink()
            for name, items in reels.items():
                segs, sec = [], 0.0
                for it in items:
                    if isinstance(it, int):
                        dur = 5 if data["cards"][it - 1]["type"] == "quote" else 3.5
                        segs.append(["-loop", "1", "-t", str(dur), "-i", str(cover if it == 1 and cover else out / f"slide-{it:02d}.png")])
                        sec += dur
                    elif (out / f"{it}.mp4").exists():
                        segs.append(["-i", str(out / f"{it}.mp4")])
                        sec += float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                                     str(out / f"{it}.mp4")], capture_output=True, text=True).stdout)
                if sec > REEL_MAX_SEC:
                    sys.exit(f"⛔ 릴스 {name} {sec:.0f}초 — {REEL_MAX_SEC}초 이하로(content.reels 줄이기)")
                lst = tmp / f"list-916-{name}.txt"
                with lst.open("w") as fh:
                    for j, p in enumerate(segs, 1):
                        seg = tmp / f"v{name}{j:02d}.mp4"
                        ff(*p, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-vf",
                           "scale=1080:1350,setsar=1,pad=1080:1920:0:285:color=0x0f1220", str(seg))
                        fh.write(f"file '{seg}'\n")
                ff("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out / f"reel-9x16-{name}.mp4"))
                print(f"✅ 릴스 9:16 reel-9x16-{name}.mp4 · {sec:.1f}초")

    # 갤러리 = 인스타식 뷰어(site/assets/ig-carousel.js — 경기 분석 화면과 같은 모듈). 사이트 미러의 site/social/<slug>/에서 열린다.
    LBL = {"anim-shape": "Shape change", "anim-flow": "Match flow"} if LANG == "en" else {"anim-shape": "형태 변화", "anim-flow": "흐름 그래프"}
    anims = [dict(src=(p.with_suffix(".mp4") if p.with_suffix(".mp4").exists() else p).name, label=LBL.get(p.stem, p.stem))
             for p in sorted(out.glob("anim-*.gif"))]   # --no-anim이어도 있는 파일은 싣는다 · MP4가 있으면 영상으로(크게 보기 자동 재생)
    opts = dict(slides=[f"slide-{k:02d}.png" for k in range(1, n + 1)], title=content.get("brand") or "tactics 매치 해설",
                sub=f"{db['date']} · {db['opp']}", caption=content.get("caption"),
                reel="reel-4x5.mp4" if (out / "reel-4x5.mp4").exists() else None, anims=anims)
    (out / "gallery.html").write_text(
        "<!doctype html><html lang='ko'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{slug}</title></head><body style='margin:0;background:#fafafa;padding:16px'><div id='m'></div>"
        f"<script type='module'>import {{ mountIgCarousel }} from '{'../../../' if LANG == 'en' else '../../'}assets/ig-carousel.js?v=20261208d';"
        f"mountIgCarousel(document.getElementById('m'), {json.dumps(opts, ensure_ascii=False)});</script></body></html>")
    (out / "caption.md").write_text(f"# 인스타 캡션 — {slug}\n\n{content['caption']}\n\n"
                                    f"> 카드 {n}장(1080×1350) · 릴스 reel-4x5.mp4"
                                    + "".join(f" · {r.name}(9:16)" for r in sorted(out.glob("reel-9x16-*.mp4")))
                                    + " · 그림은 전부 자체 도식(중계 화면·로고·사진 없음)\n"
                                    + (f"> {POST_HINT}\n> 대체 텍스트: {content['alt']}\n" if LANG == "en" else ""))
    if LANG == "en" and any(out.glob("reel-9x16-*.mp4")):   # 릴스엔 넘길 카드가 없다 — 「last cards」 줄을 캐러셀 안내로(12-09 PSG 릴스에서 손으로 고친 것을 구조로)
        # 2026-12-14 3회째(PSG 카마라 · 코번트리): 릴스 우선이라 캐러셀을 안 올리는 날이 많다 — 「캐러셀 참고」로 바꾸지 않는다.
        #   릴스가 마지막 카드까지 담으면 「end of the reel」, 아니면 세팅 예고. 「carousel post」·「Full breakdown later」 줄도 같은 규칙으로.
        last_in = len(content["cards"]) in [x for x in content.get("reels", {}).get("a", []) if isinstance(x, int)]
        cta = "How to set it up in EA FC27 👉 end of the reel." if last_in else "Our EA FC27 setup for this match drops later this week."
        rc, seen = [], False
        for ln in content["caption"].split("\n"):
            low = ln.lower()
            if "last card" in low or "carousel post" in low or low.startswith("full breakdown later"):
                if not seen:
                    rc.append(cta)
                seen = True
                continue
            rc.append(ln)
        rc = "\n".join(rc)
        (out / "caption-reel.md").write_text(f"# 릴스 캡션 — {slug}\n\n{rc}\n\n> {POST_HINT}\n> 대체 텍스트: {content['alt']}\n")

    # 사이트 미러(site-nocache 서버)에 바로 얹는다 — 경기 분석 화면 「경기 해설 캐러셀」이 social/<slug>/를 읽는다(export.py·serve.py도 같은 복사)
    if SITE_MIRROR.parent.is_dir() and not a.post:
        dst = SITE_MIRROR / slug / (part or ("en" if LANG == "en" else ""))
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(out, dst)
        print(f"✅ 사이트 미러 → {dst} · 확인: 경기 분석 화면(site-nocache) 또는 /social/{slug}/gallery.html")


if __name__ == "__main__":
    main()
