"""케미스트리 규칙 **단일 정본** (2026-09-26 신설).

왜 (사용자 지시 「동일한 기능을 나눠서 여러 군데서 사용하고 있는지 검수해봐」):
  같은 계산이 두 벌이었고 **규칙이 갈려 있었다** — `scripts/sbc_solve.py chem_total`에는 있는
  아이콘·히어로 규칙이 `site/evolutions.html chemOf`에는 **통째로 없었다**.
  ⇒ SBC 탭과 케미스트리 탭이 같은 스쿼드에 다른 점수를 낼 수 있었다(지금은 보유 아이콘·히어로가
    0명이라 값이 같아 보였을 뿐이다 — 한 장 들어오면 그날 조용히 갈린다).

⇒ 파이썬 쪽 계산을 여기로 모으고(불변규칙 4 「집계 로직은 core/만 쓴다」),
  **기준선 표는 export가 화면으로 내보낸다** — 화면이 같은 표를 다시 적지 않게 한다(불변규칙 13 ②).
⚠️ 알고리즘 자체는 언어가 달라 한 벌로 못 만든다. 대신 규칙을 이 파일 주석 하나로 고정하고,
   화면 구현은 여기를 옮긴 것임을 명시한다. 값이 갈리면 G27이 잡는다.
"""
import json

# FC27 케미 기준선 — 2026-09-25 조사에서 FC27 값과 일치 확인(등급 B).
# 화면은 이 표를 `export.py`가 내보낸 `chem_tiers`로 받는다 — 다시 적지 않는다.
CHEM = {"club": [(7, 3), (4, 2), (2, 1)],
        "league": [(8, 3), (5, 2), (3, 1)],
        "nation": [(8, 3), (5, 2), (2, 1)]}


# ⭐ 「자리만 맞으면 케미 3」 레어리티·진화(2026-12-08 사용자 지시 「케미 계산기 고쳐줘」 · 불변규칙 13 — 2회차).
#   1회차 Ultimate Scream 한정 변신(game_system_changes #66)은 「후속 과제」로 적고 끝났고,
#   2회차 「뛰어난 위치 선정」(Positional Excellence · #126)에서 같은 구멍이 다시 났다 —
#   계산기가 아이콘·히어로만 무조건 3으로 세서 이런 카드의 케미를 낮게 잡는다.
#   ⇒ 판정을 `full_chem` 한 칸으로 모은다. 데이터를 만드는 쪽(export·sbc_solve)은 `full_chem_sql()`만 쓰고,
#      계산 쪽(이 파일 · site/assets/chem.js)은 `full_chem` 칸만 본다. 새 레어리티는 아래 표에 이름만 더한다.
#   ⚠️ 링크 기여는 바꾸지 않는다 — 이 카드들이 팀원 링크에 다르게 기여한다는 근거가 없다(EA 미공개).
FULL_CHEM_RARITIES = ("Positional Excellence",)   # 카드 레어리티 이름(fut.gg rarity_name · EA 싱크 card_art.rarity)
FULL_CHEM_EVOS = ("Positional Excellence",)       # 이 진화를 완료한 보유 카드(싱크 전에도 원장으로 안다)


def full_chem_sql(f="f", i="i"):
    """`full_chem`(0/1) SQL 식 — 아이콘·히어로 · 위 레어리티 · 위 진화 완료. f = fut_club_players 별칭(없으면 None),
       i = player_card_items 별칭."""
    q = lambda xs: ", ".join("'" + x.replace("'", "''") + "'" for x in xs)   # noqa: E731
    conds = [f"COALESCE({i}.is_icon,0)=1", f"COALESCE({i}.is_hero,0)=1", f"{i}.rarity_name IN ({q(FULL_CHEM_RARITIES)})"]
    if f:
        conds += [f"json_extract({f}.card_art,'$.rarity') IN ({q(FULL_CHEM_RARITIES)})",
                  f"EXISTS(SELECT 1 FROM v_evo_log_active l WHERE l.club_player_id={f}.id AND l.completed_at IS NOT NULL"
                  f" AND l.evo_name IN ({q(FULL_CHEM_EVOS)}))"]
    return "CASE WHEN " + " OR ".join(conds) + " THEN 1 ELSE 0 END"


def full_chem(p):
    """자리만 맞으면 무조건 3인가 — `full_chem` 칸 우선, 없으면 아이콘·히어로 플래그."""
    return bool(p.get("full_chem") or p.get("is_icon") or p.get("is_hero"))


def extra(p, k):
    """아이콘·히어로의 **추가 링크 기여**. ⛔ 규칙을 우리가 쓰지 않고 fut.gg 값(`chem_extra`)을 쓴다
       (migration 044와 같은 방침) — EA가 버전마다 바꾸기 때문이다.
       ⚠️ 실제로 바뀌었다: FC27 2026-09-14 런치 업데이트로 **아이콘 국적 +2 → +1 · 히어로 리그 +2 → +1**.
          값을 코드에 박았다면 그날 조용히 틀렸을 것이다(근거 등급 B)."""
    try:
        return int((json.loads(p["chem_extra"]) or {}).get(k) or 0) if p.get("chem_extra") else 0
    except Exception:                                    # noqa: BLE001
        return 0


def counts(xi):
    """클럽·리그·국적별 링크 수. ⭐ 아이콘은 **스쿼드의 모든 리그에 +1**씩 얹는다(등급 B · FC27 유지)."""
    cnt = {k: {} for k in CHEM}
    for p in xi:
        for k in CHEM:
            if p[k]:
                cnt[k][p[k]] = cnt[k].get(p[k], 0) + 1 + extra(p, k)
    icons = sum(1 for p in xi if p.get("is_icon"))
    if icons:
        for lg in cnt["league"]:
            cnt["league"][lg] += icons
    return cnt


def per_player(xi):
    """선수별 케미(0~3). ⭐ 아이콘·히어로·`full_chem` 카드는 자리만 맞으면 **무조건 3**이다.

    ⛔ **포지션이 맞아야 카운트에 든다** — 자리 안 맞는 선수는 본인이 0일 뿐 아니라
       **남의 링크에도 기여하지 않는다**(2026-09-25 조사: 「Out of position, they sit at 0
       and do not contribute links to teammates」). 그래서 이건 배치 문제다 —
       **자리가 맞는 선수만 `xi`에 담아 부른다.**
    """
    cnt = counts(xi)

    def tier(n, tb):
        for need, pt in tb:
            if n >= need:
                return pt
        return 0
    return [3 if full_chem(p) else
            min(3, sum(tier(cnt[k][p[k]], CHEM[k]) if p[k] else 0 for k in CHEM)) for p in xi]


def chem_total(xi):
    """팀 케미 합.

    ⚠️⚠️ **감독은 세지 않는다.** 종전 설명 「감독은 국적·리그가 같은 선발에게 +1(1인 1점)」은
       **EA 싱크 실측과 어긋났다**(2026-12-17 · game_system_changes #136 · 등급 C): 포르투갈 감독 아래
       고립된 포르투갈 선수가 국적 3명일 때 1 · 5명일 때 2 — 국적 기준선만으로 설명된다.
       감독이 효과가 없는지 · 국적 인원수에 1명으로 더해지는지는 아직 못 갈랐다.
       ⇒ 「케미 부족」을 **감독으로 메워질 것이라 기대하지 않는다**."""
    return sum(per_player(xi))
