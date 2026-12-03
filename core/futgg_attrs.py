"""fut.gg 속성 필드 → 한글 라벨 **정본** (2026-09-23 신설).

왜 (사용자 질문 「프리킥 스탯은 fut.gg에서 안 준다는 거지?」에서 드러남):
  같은 표가 **네 파일에 복제**돼 있었고 그중 하나만 키가 틀렸다 —
  `collect_ggclub.py`만 `attributeFreeKickAccuracy`를 찾았는데 fut.gg의 실제 필드는 **`attributeFkAccuracy`**다
  (나머지 셋은 맞았다). 그래서 **GG Club 수집만 「프리킥 정확도」를 100% 흘렸고**, 6대 스탯 PAS가
  보유 89명 전원에서 2~4 낮게 계산됐다(구성식이 없는 값을 0으로 셌다).
  ⛔ fut.gg가 안 주는 게 아니라 **우리가 잘못된 이름으로 찾고 있었다.**

⇒ 표는 여기 하나만 둔다(불변규칙 13 ② 단일 정본). 복제하면 또 한 곳만 틀린다.
⚠️ 한글 라벨은 `player_game_stats.attrs`·`player_card_items.attrs`와 **같은 키**여야 한다 —
   여기를 바꾸면 버전 간 비교·6대 스탯 구성식(`fc_face_stats.attr`)이 통째로 어긋난다.
"""

import math

# 필드 30종(필드플레이어 29 + 체형 관련 없음) + GK 5종.
ATTR_KR = {
    "attributeAcceleration": "가속", "attributeSprintSpeed": "질주 속도",
    "attributePositioning": "공격 위치 선정", "attributeFinishing": "결정력", "attributeShotPower": "슈팅력",
    "attributeLongShots": "중거리슛", "attributeVolleys": "발리 슛", "attributePenalties": "페널티킥",
    "attributeVision": "시야", "attributeCrossing": "크로스",
    # ⛔ `attributeFreeKickAccuracy`가 아니다 — 2026-09-23에 그 오타로 89명의 PAS가 틀어졌다.
    "attributeFkAccuracy": "프리킥 정확도",
    "attributeShortPassing": "짧은 패스", "attributeLongPassing": "긴 패스", "attributeCurve": "커브",
    "attributeAgility": "민첩성", "attributeBalance": "균형 감각", "attributeReactions": "반응력",
    "attributeBallControl": "볼컨트롤", "attributeDribbling": "드리블", "attributeComposure": "침착",
    "attributeInterceptions": "차단력", "attributeHeadingAccuracy": "헤딩 정확도",
    "attributeDefensiveAwareness": "수비 위치 선정", "attributeStandingTackle": "스탠딩 태클",
    "attributeSlidingTackle": "슬라이딩 태클", "attributeJumping": "점프", "attributeStamina": "체력",
    "attributeStrength": "힘", "attributeAggression": "공격성",
    "attributeGkDiving": "다이빙", "attributeGkHandling": "핸들링", "attributeGkKicking": "킥",
    "attributeGkPositioning": "포지셔닝", "attributeGkReflexes": "반사신경",
}

# 필드플레이어가 반드시 다 채워져야 하는 29속성 — 수집기가 **누락을 조용히 넘기지 않게** 대조한다.
FIELD_ATTRS = frozenset(v for k, v in ATTR_KR.items() if not k.startswith("attributeGk"))


def parse_attrs(obj, *, want=None):
    """fut.gg 응답 한 건에서 한글 라벨 dict를 만들고, **빠진 속성을 함께 돌려준다.**

    ⛔ 결손을 조용히 버리지 않는다(obs#132) — 호출측이 건수를 보고할 수 있어야 한다.
    반환: (attrs, missing) · `want`가 None이면 필드플레이어 29속성을 기준으로 본다.
    """
    attrs = {kr: obj[k] for k, kr in ATTR_KR.items() if obj.get(k) is not None}
    need = set(want if want is not None else FIELD_ATTRS)
    return attrs, sorted(need - set(attrs))


# ── 진화 보상 적용 · 6대 스탯 환산 (2026-09-26 신설) ────────────────────────────
#
# ⛔⛔ **왜 서버로 옮겼나** — 「현재 카드」가 원장에 **두 벌**로 있었고 한 벌만 갱신됐다.
#    `fut_club_players`의 `current_ovr`/`current_six`는 `evolve`가 올리는데 `current_attrs`는
#    **아무도 안 올렸다**. 화면은 before를 `current_six`에서, after를 `current_attrs`에서 가져와
#    계산하므로 두 벌이 갈리는 순간 **after가 before보다 낮게** 나온다.
#    실증(2026-09-26 마조 빛나는 스트라이커): `current_ovr`=73인데 `current_attrs`는 인쇄값
#    (가속 65·질주 74)이라 1단계 기록이 PAC 75→**70**, SHO 73→**69**로 적혔다.
#    진화가 스탯을 내리는 일은 없다 — 조용히 틀린 값이라 화면만 봐선 알 수 없었다.
# ⇒ 불변규칙 13 ①: 「화면이 계산해 보내고 서버가 받아 적는」 구조를 없앤다.
#    서버가 `current_attrs`에서 직접 계산해 **세 값을 한꺼번에** 갱신하면 갈릴 수가 없다.
# ⚠️ 라벨 표는 위 ATTR_KR과 **다른 키 체계**다(fut.gg 수집 필드 ≠ 진화 카탈로그 필드) — 그래서 따로 둔다.

EVO_ATTR_KR = {
    "acceleration": "가속", "sprint_speed": "질주 속도", "positioning": "공격 위치 선정",
    "finishing": "결정력", "shot_power": "슈팅력", "long_shots": "중거리슛", "volleys": "발리 슛",
    "penalties": "페널티킥", "vision": "시야", "crossing": "크로스", "fk_accuracy": "프리킥 정확도",
    "short_passing": "짧은 패스", "long_passing": "긴 패스", "curve": "커브", "agility": "민첩성",
    "balance": "균형 감각", "reactions": "반응력", "ball_control": "볼컨트롤", "dribbling": "드리블",
    "composure": "침착", "interceptions": "차단력", "heading_accuracy": "헤딩 정확도",
    # ⛔⛔ **같은 속성을 EA가 두 이름으로 준다**(2026-09-26 실측). 카탈로그에는 `attribute_defensive_awareness`로
    #    오는데 우리 표에는 `def_awareness`만 있었다 ⇒ **수비 위치 선정 상승이 통째로 무시**됐다
    #    (진화 소개·풀백의 갈림길·미드필드 광채 3종). G26은 py↔js를 보는데 **양쪽이 똑같이 빠져** 못 잡았다.
    #    ⇒ G29가 「카탈로그 키 ⊆ 우리 표」를 검사한다 — 새 키가 조용히 무시될 수 없게.
    "def_awareness": "수비 위치 선정", "defensive_awareness": "수비 위치 선정",
    "standing_tackle": "스탠딩 태클", "sliding_tackle": "슬라이딩 태클",
    "jumping": "점프", "stamina": "체력", "strength": "힘", "aggression": "공격성",
    # GK 4속성 — 2026-10-02 「Trust the Keeper」(2531)에서 처음 등장(G29). 라벨은 위 ATTR_KR GK와 같다.
    "gk_diving": "다이빙", "gk_handling": "핸들링", "gk_kicking": "킥", "gk_reflexes": "반사신경",
}


# ⭐ **29속성이 아닌 보상들** — 일부러 여기서 적용하지 않는다(각자 다른 컬럼이 정본이다).
#    ⛔ 「모르는 키」와 구분해 둔다. 종전엔 `attribute_`로 시작하지 않으면 전부 조용히 넘겨서,
#       EA가 새 종류를 추가해도 **아무 일도 일어나지 않았다**(face_passing·face_defending 실증).
NON_ATTR_OK = {
    "overall",        # apply_upgrades가 콜백으로 돌려준다
    "play_style",     # fut_club_players.current_playstyles
    "play_style_plus",  # 같은 칸에 「이름+」로 — fut_club.py evolve가 기록한다(2026-10-22 Glue or Genius·Clinical or Technical?에서 일반 카드로 번짐)
    "role_plus", "role_plus_plus",   # current_roles_plus(_plus)
    "skill_moves", "weak_foot",      # player_card_items 쪽 축 — 29속성에 없다
    "rarity_id",      # 카드 겉모습(희귀도) 변경 — 스탯 효과 없음(2026-10-10 Future Stars Academy I 4단계에서 처음 등장)
    "cosmetic",       # 배지·이펙트 등 꾸미기 아이템(값=에셋 id) — 스탯 효과 없음(2026-10-16 Arrow Spin·Season 1 Badge 등 10종에서 처음 등장)
    "alternative_positions",  # 보조 포지션 추가(값=EA 포지션 id · 3=RB · 7=LB) — 스탯 효과 없음 · current_positions(migration 140)
                              # 2026-11-26 Switchback Dynamo(2692)에서 처음 등장. 포지션은 fut_club.py evolve와 클럽 싱크가 기록한다.
}


# ⭐⭐ **코스메틱(꾸미기) 보상 키 — 정본**(2026-10-16 사용자 지적 「이거 다 코스메틱 진화 같은데?」).
#    ⛔ 종전엔 수집기(`collect_futgg_evolutions.py`)가 {"rarity_id"}만, 화면(`evorules.js`)은 「보상 없음」만 코스메틱으로 봐서
#       10-16에 처음 나온 `cosmetic` 키(Arrow Spin·Prism Lights·배지 등)를 **양쪽 다 놓쳤다** — 같은 판정이 두 벌이었다.
#    ⇒ 여기 한 곳에 두고 수집기는 import, 화면은 export(`cosmetic_keys`)로 받는다(불변규칙 13 ②).
#    진화의 **모든 보상 키가 이 집합 안**이면 코스메틱 진화다(스탯·PlayStyle·역할 효과 0).
COSMETIC_UPGRADES = frozenset({"rarity_id", "cosmetic"})


# ⭐⭐ **6대 스탯을 직접 올리는 보상**(2026-10-02 사용자 지시 「(나)로 고쳐줘」).
#    Midfield Polish(face_passing·face_defending) · Trust the Keeper(gk_face_positioning) ·
#    Frontline Flair(face_pace·face_shooting·face_dribbling) — 세 진화로 번져 「등록만」으로 둘 수 없게 됐다.
#    규칙: 그 스탯을 상한까지 `d = min(현재+value, maxValue) − 현재`만큼 올리고, **구성 속성 전부에 +d**.
#    ⭐ 근거(등급 B): fut.gg 경로 계산 결과(`player_evolutions` 2026-10-02 · 2532·2493)와 **6대 스탯 105/106 일치**.
#    ⚠️ 속성 단위로는 근사다 — fut.gg는 d를 속성마다 고르게 나누지 않는다(같은 표본에서 속성 단위 일치 61/110).
#       6대 스탯이 맞는 것이 이 규칙의 보증 범위다. 표에 없는 face 키는 「모르는 키」로 남겨 G29가 막는다.
FACE_UPGRADE = {
    "face_pace": "PAC", "face_shooting": "SHO", "face_passing": "PAS",
    "face_dribbling": "DRI", "face_defending": "DEF",
    "face_physicality": "PHY",   # 2026-12-03 G29 — 2026-12-03 저녁 카탈로그에 새로 나온 키(PHY 직접 보상)
    "gk_face_positioning": "POS",
}


def apply_upgrades(attrs, upgrades, face_rows=None, *, is_gk=False):
    """진화 보상 한 묶음을 29속성 dict에 **제자리 적용**하고 OVR 상승분을 돌려준다.

    ⭐ 상한(`maxValue`) 규칙: 이미 상한 이상이면 **그대로 둔다**. 내리지 않는다.
       (표기 +10이 캡에 걸려 실제 +0이 되는 일이 흔하다 — 런북 「추천할 때」 ②)
    ⭐ 6대 스탯 직접 보상(FACE_UPGRADE)은 `face_rows`(fc_face_stats)가 있어야 적용한다 —
       없으면 「모르는 키」로 돌려준다(조용히 넘기지 않는다).
    반환: (ovr_delta_fn, unknown) · ovr은 호출측이 현재 OVR을 알아야 캡을 적용할 수 있어 콜백으로 준다.
    """
    unknown, ovr_ups = [], []
    for u in upgrades or []:
        key = str(u.get("upgrade") or "")
        if key == "overall":
            ovr_ups.append((u.get("value") or 0, u.get("maxValue")))
            continue
        if key in FACE_UPGRADE:
            abbr = FACE_UPGRADE[key]
            gk_face = key.startswith("gk_")
            if face_rows is None or gk_face is not bool(is_gk):
                unknown.append(key)
                continue
            cur = face_of(attrs, face_rows, is_gk=is_gk).get(abbr)
            if cur is None:
                continue
            cap = u.get("maxValue")
            d = (min(cur + (u.get("value") or 0), cap) if cap is not None else cur + (u.get("value") or 0)) - cur
            if d <= 0:
                continue
            for r in face_rows:
                if r["abbr"] == abbr and bool(r["is_gk"]) is bool(is_gk) and attrs.get(r["attr"]) is not None:
                    attrs[r["attr"]] = min(99, attrs[r["attr"]] + d)
            continue
        if not key.startswith("attribute_"):
            # ⛔ 모르는 종류는 **조용히 넘기지 않는다** — 호출부가 멈추거나 사용자에게 물어야 한다.
            if key not in NON_ATTR_OK:
                unknown.append(key)
            continue
        kr = EVO_ATTR_KR.get(key[len("attribute_"):])
        if kr is None:
            unknown.append(key)
            continue
        if attrs.get(kr) is None:
            continue
        cap, cur = u.get("maxValue"), attrs[kr]
        if cap is not None and cur >= cap:
            continue
        attrs[kr] = min(cur + (u.get("value") or 0), cap) if cap is not None else cur + (u.get("value") or 0)

    def bump(ovr):
        for val, cap in ovr_ups:
            if cap is not None and ovr >= cap:
                continue
            ovr = min(ovr + val, cap) if cap is not None else ovr + val
        return ovr

    return bump, unknown


def face_of(attrs, face_rows, *, is_gk=False):
    """29속성 → 6대 스탯. 구성식 정본은 `fc_face_stats`다.

    ⛔ 결손 속성을 0으로 세지 않는다(obs#132) — 가중을 남은 속성에 정규화한다.
       전부 결손이면 0이 아니라 **None(모름)** 이다.

    ⛔⛔ **끝맺음은 `site/assets/clubviz.js`의 `faceOf`와 한 글자도 다르면 안 된다**(2026-09-26 실측).
       처음엔 여기만 파이썬 `round()`를 썼는데 그건 **은행가 반올림**(74.5 → 74)이라
       JS의 `floor(v + 0.501)`(→ 75)과 갈린다. 보유 193명 중 **20명**이 1씩 달랐고,
       대조해 보니 **JS 쪽이 EA 실측과 일치**했다 — 즉 틀린 건 이쪽이었다.
       ⚠️ 그 20명을 처음엔 「EA와 우리 구성식의 반올림 차이」로 **잘못 진단**해 G25 허용 오차의
          근거로 삼았다. 실제로는 **우리 두 구현이 갈린 것**이었다. 게이트가 자기 버그를 덮을 뻔했다.
       ⇒ 99 상한·floor(v+0.501)·None까지 JS와 동일하게 맞춘다. 고칠 일이 생기면 **두 곳을 같이** 고친다.
    """
    w = {}
    for r in face_rows:
        if bool(r["is_gk"]) is bool(is_gk):
            w.setdefault(r["abbr"], {})[r["attr"]] = r["weight"]
    out = {}
    for abbr, ws in w.items():
        have = {k: v for k, v in ws.items() if attrs.get(k) is not None}
        tot = sum(have.values())
        if not tot:
            out[abbr] = None                     # 전부 결손이면 0이 아니라 「모름」이다
            continue
        out[abbr] = min(99, math.floor(sum(attrs[k] * v for k, v in have.items()) / tot + 0.501))
    return out
