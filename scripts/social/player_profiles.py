#!/usr/bin/env python3
"""내 빌라 스쿼드 선수 프로필 게시물 뼈대 생성 (2026-12-09 사용자 「다른 선수들 프로필도 같은 방식으로」).

같은 방식 = 마조·헤밍스 프로필(reports/social/posts/2026-12-14-evo-madjo · 2026-12-17-evo-hemmings):
  표지 → 카드(clubcard_auto) → 세부 스탯(attrs_auto · 포지션별 묶음) → PlayStyle FC27 효과(근거 등급) → 진화 경로(evo_auto) → 실제 시즌.
숫자는 DB에서만 — 이 스크립트는 content.en.json을 쓰고 렌더는 social_cards.py --post가 한다.
PlayStyle 효과 문장의 정본은 아래 PS(출처: game_system_changes FC27 #13·#22·#50·#52·#56·#60·#76·#82·#114·#124·#130) — 없는 것은 D로 적는다.

사용:
    python3 scripts/social/player_profiles.py            # 스쿼드 전원(이미 손으로 만든 마조·헤밍스 제외) → reports/social/posts/profiles/<성>/
    python3 scripts/social/player_profiles.py Jackson    # 한 명
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from core import DB                       # noqa: E402
from core.db import connect as connect_db  # noqa: E402

POSTS = ROOT / "reports/social/posts"
OUT = POSTS / "profiles"   # 일정 전 임시 자리 — 날짜가 정해지면 posts/<게시일>-profile-<성>/으로 옮긴다(README 일정표)
SEASON, TEAM = "2026-27", "AVL"
SKIP = {30, 31}   # fut_club_players.id — 마조·헤밍스는 손으로 만든 정본 게시물이 있다
FOOT = "Unofficial fan account — not affiliated with Aston Villa FC or EA SPORTS."
NOTE_SRC = "A = EA pitch notes / Q&A (FC27) · B = game data / community · D = no FC27 source found"

PS = {   # 이름: (한 줄 요약, 등급, 설명)
    "Finesse Shot": ("Scales with his stats", "A", "Spin and speed now depend on the player's attributes."),
    "Low Driven Shot": ("Accuracy only now", "A", "FC27 removed the shot-speed bonus — power comes from shooting stats."),
    "Quick Step": ("Smaller burst", "A", "FC27 trimmed the acceleration bonus."),
    "Rapid": ("Smaller dribble-speed bonus", "A", "Trimmed in FC27 — the pace stat does more of the work."),
    "Technical": ("Smaller gap to Technical+", "A", "FC27 narrowed the difference between the two."),
    "Intercept": ("Longer reach", "A", "FC27 boosted reach and keeping the ball after an interception."),
    "Pinged Pass": ("Receiver bonus removed", "A", "No longer cleans up the teammate's first touch."),
    "Tiki Taka": ("Receiver & speed bonus removed", "A", "Lost its receiver bonus and animation speed boost in FC27."),
    "Incisive Pass": ("Receiver bonus removed", "B", "Community write-ups; EA's text no longer mentions the receiver."),
    "Jockey": ("Retuned", "A", "Faster jockey movement, smaller bonus."),
    "Precision Header": ("Headers: accuracy & power", "A", "EA: 'greatly increased accuracy and power' — bonus retuned in FC27."),
    "Press Proven": ("Always on at jogging dribble", "A", "EA December Q&A — not only when the icon flashes."),
    "Bruiser": ("Best side by side", "A", "Shoulder challenges work best level with the opponent; Bruiser+ extra slightly cut."),
    "Inventive": ("Fancy & trivela pass accuracy", "A", "Accuracy only."),
    "Enforcer": ("Shoulder duels & shielding on the ball", "A", "Not part of FC27's PlayStyle rebalance."),
    "Aerial Fortress": ("Defensive aerial duels", "A", "EA's text covers defending in the air — not scoring headers."),
    "Footwork": ("Low shots", "B", "Game text: better against low-trajectory shots."),
    "Deflector": ("Safer parries", "B", "Game text: parries shots into safer areas."),
    "Cross Claimer": ("Comes for crosses", "B", "Game text: faster off the line for crosses, punches in contested balls."),
}
DEFAULT_PS = ("No FC27 change found", "D", "Not in EA's FC27 notes; effect size not published.")

ATTR = {   # 포지션 묶음 → (제목, [(한국어 키, 영어)])
    "GK": [("Shot stopping", [("반사신경", "Reflexes"), ("다이빙", "Diving"), ("포지셔닝", "Positioning")]),
           ("Hands & feet", [("핸들링", "Handling"), ("킥", "Kicking")]),
           ("Reactions", [("반응력", "Reactions"), ("침착", "Composure")])],
    "CB": [("Defending", [("차단력", "Interceptions"), ("수비 위치 선정", "Def. awareness"), ("스탠딩 태클", "Stand tackle")]),
           ("In the air", [("헤딩 정확도", "Heading"), ("점프", "Jumping"), ("힘", "Strength")]),
           ("Pace", [("가속", "Acceleration"), ("질주 속도", "Sprint")]),
           ("On the ball", [("짧은 패스", "Short pass"), ("긴 패스", "Long pass"), ("침착", "Composure")])],
    "FB": [("Pace", [("가속", "Acceleration"), ("질주 속도", "Sprint"), ("민첩성", "Agility")]),
           ("Defending", [("차단력", "Interceptions"), ("수비 위치 선정", "Def. awareness"), ("스탠딩 태클", "Stand tackle")]),
           ("Going forward", [("크로스", "Crossing"), ("짧은 패스", "Short pass"), ("드리블", "Dribbling")]),
           ("Engine", [("체력", "Stamina"), ("힘", "Strength")])],
    "MID": [("Defending", [("차단력", "Interceptions"), ("수비 위치 선정", "Def. awareness"), ("스탠딩 태클", "Stand tackle")]),
            ("Passing", [("짧은 패스", "Short pass"), ("긴 패스", "Long pass"), ("시야", "Vision")]),
            ("Engine", [("체력", "Stamina"), ("힘", "Strength"), ("공격성", "Aggression")]),
            ("On the ball", [("볼컨트롤", "Ball control"), ("침착", "Composure"), ("드리블", "Dribbling")]),
            ("Shooting", [("중거리슛", "Long shots"), ("슈팅력", "Shot power")])],
    "WIDE": [("Pace", [("가속", "Acceleration"), ("질주 속도", "Sprint"), ("민첩성", "Agility")]),
             ("On the ball", [("드리블", "Dribbling"), ("볼컨트롤", "Ball control"), ("침착", "Composure")]),
             ("Creating", [("시야", "Vision"), ("짧은 패스", "Short pass"), ("크로스", "Crossing")]),
             ("Shooting", [("결정력", "Finishing"), ("중거리슛", "Long shots"), ("커브", "Curve")])],
    "ST": [("Pace", [("가속", "Acceleration"), ("질주 속도", "Sprint"), ("민첩성", "Agility")]),
           ("Finishing", [("결정력", "Finishing"), ("슈팅력", "Shot power"), ("공격 위치 선정", "Positioning")]),
           ("Body", [("힘", "Strength"), ("점프", "Jumping"), ("균형 감각", "Balance")]),
           ("On the ball", [("볼컨트롤", "Ball control"), ("드리블", "Dribbling"), ("침착", "Composure")])],
}
POS_WORD = {"GK": "goalkeeper", "CB": "centre-back", "FB": "full-back", "MID": "midfielder", "WIDE": "attacking midfielder", "ST": "striker"}
CARD_POS = {"LDM": "CDM", "RDM": "CDM", "LCB": "CB", "RCB": "CB", "LCM": "CM", "RCM": "CM", "LAM": "CAM", "RAM": "CAM", "LS": "ST", "RS": "ST", "CF": "ST"}


def group(pos):
    p = pos.split("/")[0]
    return {"GK": "GK", "CB": "CB", "RB": "FB", "LB": "FB", "RWB": "FB", "LWB": "FB", "CDM": "MID", "CM": "MID", "ST": "ST"}.get(p, "WIDE")


def evo_since(con, cid):
    """연속된 마지막 진화 사슬의 시작일 — 기록이 처음 OVR로 되돌아간 경우(리셋) 앞 사슬을 버린다."""
    evos = []
    for name, ob, oa, at in con.execute("SELECT evo_name, ovr_before, ovr_after, applied_at FROM v_evo_log WHERE club_player_id=? ORDER BY applied_at, id", (cid,)):
        if not evos or evos[-1]["name"] != name:
            evos.append(dict(name=name, ob=ob, oa=oa, at=at))
        evos[-1]["oa"] = oa
    if not evos:
        return None, []
    k = len(evos) - 1
    while k > 0 and evos[k]["ob"] == evos[k - 1]["oa"]:
        k -= 1
    return evos[k]["at"], evos[k:]


def build(con, cid):
    (name, pname, yob, nat, pid, ovr, poss, ps, sm, wf, evo_n, attrs_j, base, rarity) = con.execute(
        """SELECT c.name, p.name, p.birth_year, p.nationality, c.player_id, c.current_ovr, c.current_positions, c.current_playstyles,
                  c.current_skill_moves, c.current_weak_foot, c.evo_count, c.current_attrs, i.ovr, i.rarity_name
             FROM fut_club_players c JOIN players p ON p.id=c.player_id LEFT JOIN player_card_items i ON i.ea_item_id=c.ea_item_id
            WHERE c.id=?""", (cid,)).fetchone()
    full = pname or name
    last = full.split()[-1]
    g = group(poss)
    attrs = json.loads(attrs_j or "{}")
    groups = [[h, [[k, en] for k, en in keys if k in attrs]] for h, keys in ATTR[g]]
    groups = [x for x in groups if x[1]][:5]
    best = sorted(((attrs[k], en) for _, keys in groups for k, en in keys), reverse=True)[:3]
    apps, st, mins, gl, ast, rt, tk = con.execute(
        """SELECT COUNT(*), COALESCE(SUM(started),0), COALESCE(SUM(minutes),0), COALESCE(SUM(goals),0), COALESCE(SUM(assists),0),
                  ROUND(AVG(rating),2), COALESCE(SUM(tackles),0) FROM player_matches WHERE player_id=? AND team_code=? AND season=?""",
        (pid, TEAM, SEASON)).fetchone()
    roles = con.execute("""SELECT g.name_en, mp.focus, COUNT(*) n FROM match_player_prescriptions mp JOIN match_reports r ON r.id=mp.report_id
                            LEFT JOIN game_roles g ON g.role_id=mp.role_id AND g.game_version='FC27'
                           WHERE mp.player_id=? AND r.season=? GROUP BY 1 ORDER BY n DESC""", (pid, SEASON)).fetchall()
    n_an = sum(r[2] for r in roles)
    posc = con.execute("""SELECT mp.pos_label, COUNT(*) n FROM match_player_prescriptions mp JOIN match_reports r ON r.id=mp.report_id
                           WHERE mp.player_id=? AND r.season=? GROUP BY 1 ORDER BY n DESC""", (pid, SEASON)).fetchall()
    since, evos = evo_since(con, cid)
    if evos and (evos[0]["ob"] != base or evos[-1]["oa"] != ovr or evos[0]["ob"] == evos[-1]["oa"]):
        evos = []   # 기본 카드 OVR에서 시작해 지금 카드 OVR로 끝나는 사슬만 싣는다 — 원장 리셋·진행 중·불일치(단계별 스탯 증감이 틀어진다)와
                    # OVR 변화 없는 사슬(Roles++만)은 진화 경로 카드를 싣지 않는다
    pls = [x.strip() for x in (ps or "").split(",") if x.strip()]
    pls = sorted(pls, key=lambda x: (not x.endswith("+"), PS.get(x.rstrip("+"), DEFAULT_PS)[1]))

    cards = [{"type": "cover", "kicker": "Player profile · Aston Villa",
              "title": f"Meet <span class=\"y\">{full}</span>", "sub": f"Born {yob} · {nat} · {POS_WORD[g]} in our all-Villa EA FC27 squad.",
              "tiles": [{"l": "Our card", "n": f"<span class=\"y\">{ovr}</span>", "d": f"{poss.split('/')[0]} · " + (f"from a{'n' * (str(base)[0] == '8' or base in (11, 18))} {base} base" if evo_n and base != ovr else rarity)},
                        {"l": f"Villa {SEASON}", "n": str(gl if g in ("ST", "WIDE") else st if apps else 0),
                         "d": (f"goals in {apps} apps" if g in ("ST", "WIDE") else f"starts in {apps} apps") if apps else "no apps in our data yet"}],
              "next": "Swipe → <span class=\"y\">the card · key stats · PlayStyles" + (" · evo path" if evos else "") + " · real " + last + "</span>"},
             {"type": "clubcard_auto", "cid": cid, "name": last, "kicker": "The card", "title": f"{ovr} {poss.split('/')[0]},<br><span class=\"y\">{sm}★ / {wf}★</span>",
              "notes": [{"head": "Best stats", "body": " · ".join(f"{en} {v}" for v, en in best)}]},
             {"type": "attrs_auto", "cid": cid, "kicker": "Key stats", "title": f"What {last}<br><span class=\"y\">does best</span>", "groups": groups}]
    rows = []
    for x in pls[:4]:
        v, tag, why = PS.get(x.rstrip("+"), DEFAULT_PS)
        rows.append({"k": x, "v": v, "tag": tag, "why": why})
    cards.append({"type": "rows", "kicker": "PlayStyles · what they do in FC27", "title": f"{len(pls)} PlayStyles,<br>read <span class=\"y\">honestly</span>",
                  "rows": rows, "note": ("Also: " + ", ".join(pls[4:])) if pls[4:] else None,
                  "src": NOTE_SRC + " · PlayStyles are a ~5–10% boost (EA design target)"})
    if evos:
        skip = [e["name"] for e in evos if e["ob"] == e["oa"]] if len(evos) > 5 else []
        shown = [e for e in evos if e["name"] not in skip]
        cards.append({"type": "evo_auto", "cid": cid, "since": since, "skip": skip, "kicker": "Evo path",
                      "title": f"{evos[0]['ob']} → {evos[-1]['oa']}<br>in <span class=\"y\">{len(shown)} evo{'s' if len(shown) > 1 else ''}</span>",
                      "note": (f"Plus {', '.join(skip)} (no OVR change). " if skip else "")
                              + (f"Base card {base}; our log shows earlier evos before this path. " if evos[0]["ob"] != base else "")
                              + "Evos rotate weekly — check what's live in-game."})
    real = []
    if apps:
        real.append({"k": f"Villa {SEASON}", "v": f"{apps} apps · {st} starts · {mins:,} min",
                     "why": f"{gl} goal{'s' * (gl != 1)}, {ast} assist{'s' * (ast != 1)}" + (f", {tk} tackle{'s' * (tk != 1)}" if g in ("CB", "FB", "MID") else "") + (f" · average rating {rt}" if rt else "") + "."})
    else:
        real.append({"k": f"Villa {SEASON}", "v": "No minutes in our data yet", "why": "A card pick for now — we'll update when he plays."})
    if roles:
        r0 = roles[0]
        real.append({"k": "Our FC27 role pick", "v": f"{r0[0]}" + (f" / {r0[1]}" if r0[1] else ""),
                     "why": f"His top role in {r0[2]} of {n_an} analysed games — our analysis from real data, not EA."})
    if posc:
        p0 = posc[0][0]
        cp = [q for q in poss.split("/")]
        real.append({"k": "Real position", "v": p0, "why": f"{p0} in {posc[0][1]} of our match analyses"
                     + (f" — his card ({poss}) has no {CARD_POS.get(p0, p0)}." if CARD_POS.get(p0, p0) not in cp else " — matches his card.")})
    cards.append({"type": "rows", "kicker": f"The real {last}", "title": f"{last} at Villa,<br><span class=\"y\">{SEASON}</span>", "rows": real,
                  "src": "Real: SofaScore match data in our database · role pick: our match analysis"})
    tag = re.sub(r"[^A-Za-z]", "", last.encode("ascii", "ignore").decode()) or "Villa"
    cap = (f"Meet Aston Villa's {full} in EA FC27 — {ovr} {poss.split('/')[0]}"
           + (f", {evos[0]['ob']} → {evos[-1]['oa']} through evos" if evos else "") + "\n\n"
           + f"Best stats: {', '.join(f'{en} {v}' for v, en in best)}.\n"
           + (f"PlayStyles: {', '.join(pls[:4])} — each read against EA's FC27 changes.\n" if pls else "")
           + (f"Real Villa {SEASON}: {apps} apps, {gl} goal{'s' * (gl != 1)}, {ast} assist{'s' * (ast != 1)}.\n" if apps else "")
           + "\nCard: our club (fut.gg) · Real: SofaScore · FC27 changes: EA pitch notes\n" + FOOT
           + f"\n\n#AstonVilla #AVFC #EAFC27 #UltimateTeam #{tag}")
    return last, {"header": "<b>VILLA TACTICS</b> · EA FC27 · Player profile", "brand": "@astonvillainfc27",
                  "_how": f"python3 scripts/social/player_profiles.py {last} → python3 scripts/social_cards.py --post reports/social/posts/profiles/<폴더>",
                  "cards": cards, "reels": {"a": list(range(1, len(cards) + 1))},   # 릴스 우선(2026-12-10) — 카드 전부 3.5초씩 ≤ 21초
                  "alt": f"Aston Villa {POS_WORD[g]} {full} player profile in EA FC27: {ovr} card, key stats, PlayStyles"
                         + (", evolution path" if evos else "") + f" and real {SEASON} stats",
                  "caption": cap}


def main():
    con = connect_db(DB)
    want = [a.lower() for a in sys.argv[1:]]
    ids = [r[0] for r in con.execute("""SELECT c.id FROM fut_squad_slots s JOIN fut_club_players c ON c.account_id=s.account_id AND c.ea_item_id=s.ea_item_id
                                         WHERE s.account_id=1 AND c.player_id IS NOT NULL ORDER BY s.grp DESC, s.idx""")]
    for cid in ids:
        if cid in SKIP:
            continue
        last, c = build(con, cid)
        slug = re.sub(r"[^a-z]+", "-", last.lower().encode("ascii", "ignore").decode()).strip("-")
        if want and slug not in want and last.lower() not in want:
            continue
        d = next(iter(sorted(POSTS.glob(f"*-profile-{slug}"))), OUT / slug)   # 일정에 넣은 뒤엔 날짜 폴더(posts/<게시일>-profile-<성>/)를 그대로 갱신
        d.mkdir(parents=True, exist_ok=True)
        (d / "content.en.json").write_text(json.dumps(c, ensure_ascii=False, indent=1))
        print(d.relative_to(ROOT))


if __name__ == "__main__":
    main()
