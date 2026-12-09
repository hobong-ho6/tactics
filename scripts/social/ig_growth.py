#!/usr/bin/env python3
"""인스타그램 @astonvillainfc27 성장 스냅샷 (2026-12-08 사용자 지시 — 성장 현황 추적).

왜: 스냅샷을 날짜별로 쌓고 직전 스냅샷 대비 증감을 사람 손으로 빼지 않게(불변규칙 13 ④).
    원장은 추가만 하는 JSONL(불변규칙 2) · 표(md)는 매번 원장에서 다시 그린다 — 표를 손편집하지 않는다.

읽기만: 값은 브라우저 패널(로그인된 세션)의 프로필 · 프로페셔널 대시보드 · 게시물 「인사이트 보기」에서 옮긴다.
        게시·댓글·팔로우·설정 변경은 하지 않는다. 인사이트가 「--」(아직 집계 전)면 null로 적는다.

사용:
    python3 scripts/social/ig_growth.py add snap.json   # 원장에 한 줄 추가 + 표 다시 그림
    python3 scripts/social/ig_growth.py render          # 표만 다시 그림
snap.json 모양:
    {"at": "2026-12-08T22:57+0900",
     "account": {"followers": 1, "following": 0, "posts": 2,
                 "views_30d": 0, "reached_30d": 0, "interactions_30d": 0, "profile_visits_30d": 0},
     "posts": [{"code": "DgrbRsFEwqq", "kind": "carousel-en", "match": "2026-12-05-avl-crystal-palace",
                "posted": "2026-12-08", "views": null, "reach": null, "likes": 0, "comments": 0,
                "saves": 0, "shares": 0, "profile_visits": null, "follows": 0}]}
    kind = carousel-en(영문 캐러셀) · quick(영문 빠른판) · reel(릴스)
           · story(경기 이야기 캐러셀) · setup(FC27 세팅 캐러셀) · trial-reel(트라이얼 릴스) — 성장 계획 reports/social/growth-plan.md
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "reports/social/instagram-growth.jsonl"
OUT = ROOT / "reports/social/instagram-growth.md"
KIND_KO = {"carousel-en": "영문 캐러셀", "quick": "빠른판", "reel": "릴스",
           "story": "경기 이야기 캐러셀", "setup": "FC27 세팅 캐러셀", "trial-reel": "트라이얼 릴스"}
ACC = [("followers", "팔로워"), ("following", "팔로잉"), ("posts", "게시물"),
       ("views_30d", "조회(30일)"), ("reached_30d", "조회한 계정(30일)"),
       ("interactions_30d", "반응(30일)"), ("profile_visits_30d", "프로필 방문(30일)"),
       ("nonfollower_pct_30d", "비팔로워 조회%(30일)")]
POST = [("views", "조회"), ("reach", "조회한 계정"), ("likes", "좋아요"), ("comments", "댓글"),
        ("saves", "저장"), ("shares", "공유"), ("profile_visits", "프로필 방문"), ("follows", "팔로우"),
        ("nonfollower_pct", "비팔로워%"), ("share_rate", "공유율%"), ("skip_rate", "건너뛰기율%")]
# 비율 3종(2026-12-09 알고리즘 분석 — 추천 확장은 개수보다 비율 · reports/social/algorithm-analysis-2026-12-09.md):
#   인사이트에 보이면 % 숫자로, 없으면 null. 비팔로워% ≈ 0이면 추천 자격 문제 · 낮으면 첫 2초 문제.


def cell(cur, prev):
    if cur is None:
        return "–"
    if prev is None:
        return str(cur)
    d = round(cur - prev, 1)
    return f"{cur} ({d:+g})" if d else f"{cur} (±0)"


def render():
    snaps = [json.loads(l) for l in LEDGER.read_text().splitlines() if l.strip()]
    L = ["# 인스타그램 @astonvillainfc27 성장 추적", "",
         "> 자동 생성 — 손으로 고치지 않는다. 원장 `instagram-growth.jsonl` · 생성 `scripts/social/ig_growth.py`.",
         "> 괄호 = 직전 스냅샷 대비 증감 · `–` = 인스타가 아직 집계 전(「--」 표시).", ""]
    last = snaps[-1]
    L += [f"## 최신 스냅샷 · {last['at']}", "",
          "| 게시물 | 종류 | 경기 | 게시일 | " + " | ".join(k for _, k in POST) + " |",
          "|---|---|---|---|" + "---|" * len(POST)]
    prev_posts = {}
    for s in snaps[:-1]:
        for p in s["posts"]:
            prev_posts[p["code"]] = p
    for p in last["posts"]:
        pp = prev_posts.get(p["code"], {})
        L.append(f"| [{p['code']}](https://www.instagram.com/p/{p['code']}/) | {KIND_KO.get(p['kind'], p['kind'])} "
                 f"| {p.get('match', '')} | {p.get('posted', '')} | "
                 + " | ".join(cell(p.get(k), pp.get(k)) for k, _ in POST) + " |")
    L += ["", "## 계정 추이", "",
          "| 시각 | " + " | ".join(k for _, k in ACC) + " | 메모 |",
          "|---|" + "---|" * len(ACC) + "---|"]
    prev = {}
    for s in snaps:
        a = s["account"]
        L.append(f"| {s['at']} | " + " | ".join(cell(a.get(k), prev.get(k)) for k, _ in ACC)
                 + f" | {s.get('note', '')} |")
        prev = a
    OUT.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["add"]:
        snap = json.loads(Path(sys.argv[2]).read_text())
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with LEDGER.open("a") as f:
            f.write(json.dumps(snap, ensure_ascii=False) + "\n")
    elif sys.argv[1:2] != ["render"]:
        sys.exit(__doc__)
    render()
    print(OUT.read_text())
