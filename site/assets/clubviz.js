/* 내 구단 시각화 — FC 인게임 스쿼드 화면 재현 (2026-09-20, 사용자 지시 「fc27 게임처럼 시각화해줘」).
   ⛔ **계산하지 않는다.** EA 싱크 실측(카드 아트·OVR·케미 스타일·개인 케미)과 인게임 전술(migration 054)을
      그대로 배치할 뿐이다 — 이 화면에서 추천·순위를 만들지 않는다(그건 다른 탭의 일이다).
   ⭐ 카드 아트에는 **OVR·포지션·이름이 이미 인쇄돼 있다** — 덮어쓰지 않는다(2026-09-18 실증: 금속 질감 위에
      다시 쓰면 확대할 때 자국이 남는다). 진화로 값이 달라진 카드만 **카드 밖에 배지**로 현재 OVR을 알린다.
   ⭐ 배치는 fut.gg 슬롯 순서 규약을 따른다(f4231a: 0 GK · 1 RB · 2 CB · 3 CB · 4 LB · 5 CDM · 6 CDM ·
      7 RM · 8 LM · 9 CAM · 10 ST, **우→좌**). */
import { PLAYSTYLES, psLookup, psCanon } from './playstyle-icons.js';
export { PLAYSTYLES, psLookup, psCanon };   // 화면들이 같은 사전을 쓰도록 재수출(설명·아이콘 중복 방지) · 조회는 psLookup 한 곳(2026-10-22)
import { repaintEvoCard, replateCard, rarityLevel } from './evocard.js?v=20261029-ovrband';
import { duelRow, duelTile } from './duel.js?v=20270102-duel';
import { activeLog } from './evorules.js?v=20261024';   // 「지금 카드에 걸린 진화」 정본(제거·무효 제외 · migration 123)

const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/* 4-2-3-1 (2) 좌표 — x: 0(좌)~100(우) · y: 0(우리 골문)~100(상대 골문). 슬롯 순서는 위 규약대로 우→좌.
   ⚠️⚠️ **겹침 규칙**(2026-09-20, 브라우저에서 사각형 교차를 실제로 재서 고침 — 추정으로 하지 말 것):
   카드 한 장은 폭 = 피치 폭의 `--fccard`, 높이 ≈ 피치 높이의 `ar×fccard×1.545 + 3%`다
   (카드 아트가 3:4보다 세로로 길고 아래 pill이 붙는다). 따라서 두 슬롯은 다음 중 **하나 이상**을
   만족해야 겹치지 않는다:  · |Δy| ≥ 카드높이%   또는   · |Δx| ≥ --fccard
   ⭐ 2026-09-21: 카드를 16% → **17.5%**로 키웠다(사용자 지시 「주발·포지션이 잘 안 보인다」).
   카드 높이%가 24 → 26으로 늘어 좌표를 다시 풀었다 — CB·CDM을 x 32/68로 벌려 CAM·GK와 18 띄우고,
   같은 열에 서는 CB↔CDM은 Δy 27로, CAM↔ST는 Δy 27로 잡았다. 좌표를 바꾸면 이 부등식을 다시 검산한다. */
const SPOTS = [
  { x: 50, y: 4 },   // 0 GK
  { x: 88, y: 28 },  // 1 RB
  { x: 68, y: 23 },  // 2 CB(우)
  { x: 32, y: 23 },  // 3 CB(좌)
  { x: 12, y: 28 },  // 4 LB
  { x: 68, y: 50 },  // 5 CDM(우)
  { x: 32, y: 50 },  // 6 CDM(좌)
  { x: 88, y: 72 },  // 7 RM
  { x: 12, y: 72 },  // 8 LM
  { x: 50, y: 70 },  // 9 CAM
  { x: 50, y: 97 },  // 10 ST
];

const chemPips = n => `<span class="fc-pips">${[0, 1, 2].map(i =>
  `<i class="${i < (n ?? 0) ? 'on' : ''}"></i>`).join('')}</span>`;

/* 카드 한 장 — 아트가 있으면 아트, 없으면 대체 타일.
   ⭐ 이름을 카드 밖에 다시 쓰지 않는다(2026-09-20). 아트에 이미 인쇄돼 있어 중복이고, 그 한 줄 때문에
      카드 높이가 늘어 슬롯이 겹쳤다. 아트가 없는 대체 타일에만 이름을 넣는다. */
/* 레어도 판 자산 — 화면이 한 번 등록하면 카드 그리기가 쓴다(export의 `rarity_assets`).
   ⛔ 여기서 URL을 만들지 않는다. 없으면 판 교체를 **안 한다**(원본이 그대로 남는다). */
let PLATES = {};
export function setRarityAssets(rows){
  PLATES = {};
  for (const r of rows || []) (PLATES[r.rarity_ea_id] ??= {})[r.level] = r.image_url;
}
function plateAttrs(p){
  const from = rarityLevel(p.card_ovr), to = rarityLevel(p.current_ovr);
  const m = PLATES[p.rarity_ea_id];
  if (!m || from == null || to == null || from === to || !m[from] || !m[to]) return '';
  return ` data-plate-from="${esc(m[from])}" data-plate-to="${esc(m[to])}"`;
}

/* 진화 카드 아트를 다시 그리게 하는 속성 — `card()`와 카드 비교가 **같은 함수**를 쓴다
   (2026-09-29 사용자 지시 「카드 비교할 때 진화 전 카드를 보여줄 필요 없이 현재 상태를 보여주도록」).
   ⛔ 화면마다 따로 적으면 한쪽만 진화 전 아트로 남는다(그게 이번 사고다). 렌더 뒤 `paintEvoCards()`가 소비한다. */
function evoArtAttrs(p) {
  const evolved = p.card_ovr != null && p.current_ovr != null && p.card_ovr !== p.current_ovr;
  return evolved
    ? `crossorigin="anonymous" data-evo-ovr="${p.current_ovr}" data-evo-six="${esc(JSON.stringify(parse(p.current_six) || {}))}"`
      /* ⭐ 등급이 바뀌었으면 **판(카드 틀)도 갈아 끼운다**(2026-09-27 사용자 지시
         「진화해서 금카가 된 건 금카로 카드 이미지도 바꿔줘」). 인쇄 OVR의 판 → 현재 OVR의 판.
         ⛔ 판 URL은 화면이 만들지 않는다 — export가 내보낸 `rarity_assets`에서 온다. */
      + plateAttrs(p)
    : 'loading="lazy"';
}

/* ⭐⭐ 보유 카드의 **지금 모습 합성**(2026-11-20 사용자 지시 「내 구단의 카드들 현재 얼티밋팀의 코스메틱 적용한 카드로
   업데이트해줘 맥긴의 경우는 카드이미지도 없어」 · migration 138).
   fut.gg GG Club 화면과 같은 방식이다(실측): **레어도 판 + 선수 렌더 + 글자(현재 OVR·포지션·이름·6대 스탯) + 로고**.
   ⇒ 코스메틱 진화(판 교체)·진화 OVR·이미지 결손이 한 번에 맞는다. 덧칠(repaint/replate)이 필요 없다.
   좌표·글자 크기는 fut.gg 카드 요소의 카드 대비 %를 그대로 옮겼다(2026-11-20 측정 · CSS `.fcx`).
   ⛔ 재료(`card_art`)가 없으면 null — 호출측은 종전 완성 이미지로 물러선다. */
export function cardArt(p, cls = '', posFallback = '') {
  const a = parse(p?.card_art);
  if (!a || !a.frames || !a.render) return null;
  const lv = (rarityLevel(p.current_ovr) ?? 3) - 1;      // ⛔ 등급 경계 정본 = evocard.js rarityLevel
  const six = parse(p.current_six) || {};
  const keys = 'DIV' in six ? ['DIV', 'HAN', 'KIC', 'REF', 'SPD', 'POS'] : ['PAC', 'SHO', 'PAS', 'DRI', 'DEF', 'PHY'];
  const KEY_LABEL = { SPD: 'SPE' };                      // fut.gg·EA 카드 표기
  const col = (a.text || [])[lv], line = (a.line || [])[lv];
  const pos = String(a.pos || p.positions || p.best_pos || posFallback || '').split(/[,/]/)[0].trim();   // 카드엔 주 포지션 하나만 인쇄된다
  const logo = (u, alt) => u ? `<img src="${esc(u)}" alt="${alt}" loading="lazy">` : '';
  /* PlayStyle+ 배지(2026-11-20 사용자 지시 「플레이스타일+ 붙은것도 카드에 표시해줘」) — fut.gg 카드와 같은 모양·자리:
     카드 왼쪽 오각 배지(fut.gg보다 2배 크게 · 사용자 지시), 속은 판 선색 · 테두리와 아이콘은 글자색. 여러 개면 위로 쌓는다(카드당 최대 3 · FC27). */
  const plus = String(p.current_playstyles || p.playstyles || '').split(',')   // club 행 = current_playstyles · club.state 행 = playstyles(같은 값)
   .map(x => x.trim()).filter(x => /\+$/.test(x)).slice(0, 3);
  const psp = plus.map((nm, i) => {
    const d = psLookup(nm), base = psCanon(nm).replace(/\s*\+$/, '');
    return `<span class="fcx-ps" style="top:${(46.5 - i * 17.5).toFixed(1)}%" title="${esc(base)}+">
      <svg viewBox="0 0 256 256" aria-hidden="true"><path d="M12.813,104.953L68.157,21.862H188.143l55.045,83.091L128,235.138Z"/></svg>
      ${d?.icon ? `<i style="-webkit-mask-image:url('${esc(d.icon)}');mask-image:url('${esc(d.icon)}')"></i>` : ''}</span>`;
  }).join('');
  return `<div class="fcx${a.dyn ? ' dyn' : ''} ${cls}" style="${col ? `--fcx-ink:#${esc(col)};` : ''}${line ? `--fcx-line:#${esc(line)}` : ''}"
      title="${esc(a.rarity || '')}">
    <img class="fcx-frame" src="${esc(a.frames[lv] || a.frames[2])}" alt="" loading="lazy">
    <img class="fcx-render" src="${esc(a.render)}" alt="${esc(p.name || '')} 카드" loading="lazy">
    <div class="fcx-ovr">${p.current_ovr ?? ''}</div><div class="fcx-pos">${esc(pos)}</div>
    <div class="fcx-name">${esc(a.name || p.name_fut || p.name || '')}</div>
    <div class="fcx-six">${keys.map(k => `<div><span>${KEY_LABEL[k] || k}</span><b>${six[k] ?? ''}</b></div>`).join('')}</div>
    <div class="fcx-logos">${logo(a.nation, '국가')}${logo(a.league, '리그')}${logo(a.club, '클럽')}</div>
    ${psp}
  </div>`;
}

function card(p, role, posName, { bench = false } = {}) {
  if (!p) return `<div class="fc-card empty${bench ? ' bench' : ''}">
      <div class="fc-art ph">비어 있음</div><div class="fc-tag">${esc(posName ?? '')}</div></div>`;
  const evolved = p.card_ovr != null && p.current_ovr != null && p.card_ovr !== p.current_ovr;
  /* ⭐ 진화 카드는 **아트에 인쇄된 OVR·스탯을 현재 값으로 다시 그린다**(2026-09-21 사용자 지시
     「진화가 적용된 오버롤을 카드에 직접 보여줘」). 배지만으로는 작아서 읽히지 않았다.
     ⚠️ getImageData를 쓰므로 `crossorigin`이 필요하고, 그리기는 이미지 로드 뒤라 `paintEvoCards()`가
     나중에 캔버스로 바꿔 끼운다. 실패하면 원본 <img>가 그대로 남는다(빈 칸이 되지 않는다). */
  /* ⚠️ 진화 카드는 loading="lazy"를 쓰지 않는다(2026-09-21 실측): 화면 밖 카드는 로드가 미뤄져
     naturalWidth가 0이고, 그러면 다시 그리기가 영영 실행되지 않아 **인쇄된 옛 OVR이 그대로 남는다**.
     진화 카드는 스쿼드에 몇 장뿐이라 즉시 로드해도 부담이 없다. */
  const art = cardArt(p, 'fc-art', posName) || (p.card_image_url
    ? `<img class="fc-art" src="${esc(p.card_image_url)}" alt="${esc(p.name)} 카드" ${evoArtAttrs(p)}>`
    : `<div class="fc-art ph"><b>${p.current_ovr ?? ''}</b><span>${esc(p.name)}</span></div>`);
  const chem = p.chem_style_ea
    ? `<span class="fc-chem"><img src="assets/chemstyles/${p.chem_style_ea}.png" alt="케미 스타일" loading="lazy"></span>`
    : '';
  /* ⚠️ 역할명은 pill에 넣지 않는다(2026-09-20 실측): 카드 폭이 피치의 16%라 「Advanced Forward」가
     「Advanc…」로 잘렸고, 안 잘리게 pill을 넓히면 옆 카드와 겹친다. 역할·포커스는 **사이드 패널**과
     툴팁에 온전히 있다 — 잘린 글자를 보여주느니 안 보여주는 편이 낫다. fut.gg도 카드 밑엔 포지션만 둔다. */
  /* ⚠️ EVO 배지를 카드 아트 **위에 얹으면 안 된다**(2026-09-21 사용자 지적 「evo 뱃지가 다 잘려서 나옴」).
     fut.gg 카드 이미지는 위아래에 투명 여백이 있어 top:4%가 그림 밖이고, 거기 뜬 배지는 이웃 슬롯에
     가려 잘린다. 카드 **아래 pill 줄**로 내리면 항상 온전히 보이고 잘릴 자리가 없다. */
  /* ⭐ 배지는 「EVO 80」이 아니라 **인쇄값▸현재값**으로 쓴다(2026-09-21 사용자 지적
     「어떤 의미인지도 모르겠어」). 「EVO 80」은 기준이 빠져 80이 무엇 대비인지 알 수 없었다 —
     `78▸80`이면 카드에 찍힌 78이 진화로 80이 됐다는 사실이 숫자만으로 전달된다. */
  const tag = `<div class="fc-tag">${posName ? `<b>${esc(posName)}</b>` : ''}` +
    (evolved ? `<span class="fc-evo" title="카드에 인쇄된 OVR ${p.card_ovr} → 진화 적용 후 현재 ${p.current_ovr}">${p.card_ovr}▸${p.current_ovr}</span>` : '') +
    `${chemPips(p.chem_points)}</div>`;
  return `<div class="fc-card${bench ? ' bench' : ''}" data-p="${esc(p.player_id ?? '')}" tabindex="0"
       title="${esc(p.name)} · OVR ${p.current_ovr ?? '-'}${evolved ? ` (카드 인쇄 ${p.card_ovr})` : ''}${role ? ` · ${role.role_name}/${role.focus}` : ''}">
    <div class="fc-artwrap">${art}${chem}</div>
    ${tag}
  </div>`;
}

/* ── 2단 레이아웃: 좌측 피치+벤치 / 우측 sticky 상세 패널.
   레이아웃 근거(2026-09-20, 사용자 지시 「fut.gg나 다른 사이트 참고해서 최적의 UX」): fut.gg Squad Builder를
   직접 열어 확인한 구성을 따랐다 — ⑴ 피치와 사이드 패널의 **2단**, ⑵ 카드가 피치 폭의 약 1/5로 **크다**,
   ⑶ 포지션은 카드 **아래 pill**. 종전에는 피치가 `aspect-ratio:3/4` + 본문 전체 폭이라 높이가 1,600px까지
   늘어 한 화면에 카드 한 장만 들어왔다 — 폭을 제한하고 카드를 %로 키워 11명이 한 화면에 들어온다.
   rows = [{player, role, posName}] 11개(슬롯 순서). */
export function fcPitch(xi, bench, meta = {}) {
  /* ⭐ 좌표는 포메이션에서 받을 수 있다(meta.spots · 2026-10-04 — 저장 처방 스쿼드가 4-4-2 (2)라서).
     없으면 종전 4-2-3-1 고정 좌표 — EA 활성 스쿼드 화면은 그대로다. */
  const SP = meta.spots || SPOTS;
  const spots = xi.map((r, i) => {
    const s = SP[i] || { x: 50, y: 50 };
    return `<div class="fc-slot" style="left:${s.x}%;bottom:${s.y}%">${card(r.player, r.role, r.posName)}</div>`;
  }).join('');
  const benchCards = bench.map(r =>
    card(r.player, null, r.player?.positions?.split(',')[0] ?? '', { bench: true })).join('');
  return `
  <div class="fc-wrap">
    <div class="fc-layout">
      <div class="fc-main">
        <div class="fc-pitch">
          <div class="fc-lines" aria-hidden="true"></div>
          ${spots}
        </div>
        <div class="fc-bench"><h4>교체 <small>${bench.length}명</small></h4><div class="fc-benchrow">${benchCards}</div></div>
        <p class="fc-note">카드 아트에 인쇄된 OVR·포지션·이름은 <b>건드리지 않는다</b> —
          진화로 값이 달라진 카드에만 <span class="fc-evo inline">78▸80</span> 배지를 붙인다
          (<b>카드에 찍힌 OVR ▸ 진화 적용 후 현재 OVR</b>). 배지가 없으면 인쇄값이 곧 현재값이다.</p>
      </div>
      <aside class="fc-side" id="fcside">${fcSideEmpty(meta, xi)}</aside>
    </div>
  </div>`;
}

/* ⭐⭐ **카드 그리드 + 사이드패널** (2026-09-23 사용자 지시
   「선수별 진화 패스에서 리스트로 보여지는 건 선수 카드이고, 카드를 눌렀을 때 사이드 패널로
    지금 보여지는 진화 관련 정보가 나오도록」).
   ⛔ 카드 렌더러를 여기 다시 짜지 않는다 — `fcPitch`와 **같은 `card()`**를 쓴다.
      두 벌이 되면 한쪽만 고쳐져 같은 카드가 탭마다 다르게 보인다(docs/70 「현재 상태」 사고).
   ⚠️ 렌더 뒤 `paintEvoCards()`를 불러야 진화 카드의 인쇄값이 현재 값으로 바뀐다(fcPitch와 같다).
   `rows`: [{ player, posName, badge, tone }] — badge는 카드 밑에 붙는 한 줄(상태 요약). */
/* ⭐ 카드 목록 정렬 — **오버롤 / 포지션**(2026-10-24 사용자 지시 「선수 카드 목록을 보여주는 모든 화면에서 정렬 필터」).
   카드 목록은 전부 fcCardGrid가 그리므로 정렬도 여기 한 곳이다. 선택은 화면 공통으로 기억한다(localStorage card_sort).
   ⚠️ rows를 **제자리에서** 정렬한다 — 호출부가 `cells[i]`로 타일과 행을 잇기 때문이다(순서가 갈리면 엉뚱한 카드가 열린다).
   포지션 순서는 뒤에서 앞으로(GK → 수비 → 미드 → 공격) · 같은 포지션 안에서는 오버롤 높은 순. */
const POS_ORDER = ['GK', 'RB', 'RWB', 'CB', 'LB', 'LWB', 'CDM', 'CM', 'RM', 'LM', 'CAM', 'RW', 'LW', 'CF', 'ST'];
export const cardSortMode = () => { try { return localStorage.getItem('card_sort') === 'pos' ? 'pos' : 'ovr'; } catch { return 'ovr'; } };
const ovrOfRow = r => Number(r.player?.current_ovr ?? r.player?.ovr ?? 0);
const posOfRow = r => { const x = String(r.posName || r.player?.positions || '').split(/[\/,]/)[0].trim();
  const i = POS_ORDER.indexOf(x); return i < 0 ? 99 : i; };
export function sortCardRows(rows, mode = cardSortMode()) {
  return rows.sort((a, b) => mode === 'pos'
    ? (posOfRow(a) - posOfRow(b) || ovrOfRow(b) - ovrOfRow(a))
    : (ovrOfRow(b) - ovrOfRow(a) || posOfRow(a) - posOfRow(b)));
}
/* 정렬 막대를 누르면 저장하고 호출부가 준 rerender()로 다시 그린다 */
export function bindCardSort(root, rerender) {
  root?.querySelectorAll('[data-cardsort]').forEach(b => b.addEventListener('click', () => {
    try { localStorage.setItem('card_sort', b.dataset.cardsort); } catch {}
    rerender();
  }));
}
export function fcCardGrid(rows, { sideId = 'fcside', side = '' } = {}) {
  const mode = cardSortMode();
  sortCardRows(rows, mode);
  const bar = `<div class="fc-sortbar"><span class="dim">정렬</span>${[['ovr', '오버롤'], ['pos', '포지션']].map(([k, l]) =>
    `<button type="button" data-cardsort="${k}" class="${mode === k ? 'on' : ''}" aria-pressed="${mode === k}">${l}</button>`).join('')}</div>`;
  const tiles = rows.map(r => `<div class="fc-gcell${r.tone ? ' t-' + r.tone : ''}" data-gp="${r.player?.player_id ?? ''}">
      ${card(r.player, null, r.posName ?? (r.player?.positions?.split(',')[0] ?? ''), { bench: true })}
      ${r.badge ? `<div class="fc-gbadge">${r.badge}</div>` : ''}</div>`).join('');
  return `<div class="fc-wrap fc-gridwrap"><div class="fc-layout">
      <div class="fc-main">${bar}<div class="fc-grid">${tiles}</div></div>
      <aside class="fc-side" id="${sideId}">${side}</aside>
    </div></div>`;
}

/* 진화 카드 아트를 현재 값으로 다시 그린다. fcPitch/벤치를 렌더한 **뒤에** 부른다.
   ⛔ 여기서 값을 만들지 않는다 — `data-evo-*`에 실어둔 원장 값을 그대로 그린다. */
export function paintEvoCards(root = document) {
  const SIXK = ['PAC', 'SHO', 'PAS', 'DRI', 'DEF', 'PHY'];
  const GKK = ['DIV', 'HAN', 'KIC', 'REF', 'SPD', 'POS'];
  root.querySelectorAll('img[data-evo-ovr]').forEach(im => {
    if (im.dataset.evoPaint) return;      // 이미 그리는 중(자동 감시와 수동 호출이 겹칠 때)
    im.dataset.evoPaint = '1';
    const cls = im.className;             // ⭐ 비교 카드도 같은 그리기를 쓴다 — 원래 클래스를 그대로 잇는다
    const go = async () => {
      const six = parse(im.getAttribute('data-evo-six')) || {};
      const keys = six.DIV != null ? GKK : SIXK;
      /* ⭐ **판을 먼저 갈아 끼우고** 그 위에 숫자를 다시 쓴다(2026-09-27) — 순서가 반대면
         새 판이 방금 쓴 숫자를 덮는다. 판 교체가 실패하면 원본으로 숫자만 다시 쓴다. */
      let src = im;
      const pf = im.getAttribute('data-plate-from'), pt = im.getAttribute('data-plate-to');
      if (pf && pt){
        const re = await replateCard(im, pf, pt);
        if (re){ src = re; }                 // 캔버스도 repaintEvoCard가 그대로 먹는다
      }
      const cv = repaintEvoCard(src, {
        ovr: Number(im.getAttribute('data-evo-ovr')),
        six: keys.map(k => [k, six[k] ?? null]),
      });
      if (!cv){ if (src !== im){ src.className = cls; im.replaceWith(src); } return; }
      cv.className = cls;
      im.replaceWith(cv);
    };
    if (im.complete && im.naturalWidth) go();
    else im.addEventListener('load', go, { once: true });
  });
}

/* ⭐⭐ **진화 카드는 화면에 들어오는 순간 자동으로 다시 그린다**(2026-10-06 사용자 지적 「카드가 업데이트 안 되고 예전 카드가 나온다」).
   ⛔ 종전엔 화면마다 렌더 뒤에 paintEvoCards()를 **직접 불러야** 했고, 카드 상세(cardDetail)는 진화 속성 자체가 없었다
      — 알리송(실버 70 → 83)이 상세 패널에서 인쇄된 옛 카드로 나왔다. 부르는 걸 잊는 구조를 없앤다(불변규칙 13 ①). */
if (typeof document !== 'undefined' && typeof MutationObserver !== 'undefined' && !window.__evoCardObs){
  window.__evoCardObs = new MutationObserver(ms => {
    for (const m of ms) for (const n of m.addedNodes){
      if (n.nodeType !== 1) continue;
      if (n.matches?.('img[data-evo-ovr]')) paintEvoCards(n.parentNode || document);
      else if (n.querySelector?.('img[data-evo-ovr]')) paintEvoCards(n);
    }
  });
  const start = () => window.__evoCardObs.observe(document.body, { childList: true, subtree: true });
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start, { once: true });
}

/* 가로 스크롤 영역을 마우스로 끌어서 민다(2026-09-20 사용자 지시 「교체영역 드래그로 스크롤」).
   ⚠️ 드래그가 끝날 때 click이 뒤따라 발생해 **카드 상세가 잘못 열린다** — 5px 넘게 움직였으면
   다음 click 한 번을 캡처 단계에서 삼킨다(그냥 클릭했을 때는 그대로 열려야 한다). */
export function enableDragScroll(el) {
  if (!el) return;
  let down = false, sx = 0, sl = 0, moved = 0;
  /* ⛔ `setPointerCapture`를 쓰면 안 된다(2026-09-21 사용자 지적 「교체 영역 카드를 눌러도 프로필이
     안 나온다」): 포인터가 컨테이너에 잡혀 pointerup이 카드가 아닌 컨테이너에서 끝나고, 브라우저가
     click을 **공통 조상에서** 발생시켜 카드의 click 핸들러가 영영 불리지 않는다.
     캡처 대신 window에 move/up을 달면 드래그도 되고 클릭도 산다. */
  el.addEventListener('pointerdown', e => {
    if (e.button !== 0) return;
    down = true; moved = 0; sx = e.clientX; sl = el.scrollLeft;
    el.classList.add('drag');
  });
  const move = e => {
    if (!down) return;
    const dx = e.clientX - sx;
    moved = Math.max(moved, Math.abs(dx));
    if (moved > 3) el.scrollLeft = sl - dx;   // 손떨림으로 스크롤이 튀지 않게 문턱을 둔다
  };
  const up = () => {
    if (!down) return;
    down = false; el.classList.remove('drag');
    /* 실제로 끌었을 때만 뒤따르는 click 한 번을 삼킨다. 단순 클릭(움직임 5px 이하)은 그대로 통과한다. */
    if (moved > 5) el.addEventListener('click',
      ev => { ev.stopPropagation(); ev.preventDefault(); }, { capture: true, once: true });
  };
  window.addEventListener('pointermove', move);
  window.addEventListener('pointerup', up);
  window.addEventListener('pointercancel', up);
}


/* 도움말 툴팁 — body에 띄운다. CSS ::after는 overflow:auto 컨테이너(사이드 패널)에서 잘린다.
   ⭐ 위임 방식이라 나중에 그려지는 요소에도 자동으로 붙는다(한 번만 호출하면 된다). */
export function enableHelpTips() {
  if (window.__helpTipOn) return;
  window.__helpTipOn = true;
  const tip = document.createElement('div');
  tip.className = 'helptip'; tip.hidden = true;
  document.body.appendChild(tip);
  const show = h => {
    tip.textContent = h.getAttribute('data-tip') || '';
    tip.hidden = false;
    const r = h.getBoundingClientRect();
    const w = Math.min(340, window.innerWidth - 24);
    tip.style.width = w + 'px';
    tip.style.left = Math.max(8, Math.min(r.left, window.innerWidth - w - 12)) + 'px';
    const below = r.bottom + 8;
    tip.style.top = (below + 160 > window.innerHeight ? Math.max(8, r.top - 8 - tip.offsetHeight) : below) + 'px';
  };
  document.addEventListener('pointerover', e => {
    const h = e.target.closest && e.target.closest('.fc-help[data-tip]');
    if (h) show(h);
  });
  document.addEventListener('pointerout', e => {
    if (e.target.closest && e.target.closest('.fc-help')) tip.hidden = true;
  });
  document.addEventListener('focusin', e => {
    const h = e.target.closest && e.target.closest('.fc-help[data-tip]');
    if (h) show(h);
  });
  document.addEventListener('focusout', () => { tip.hidden = true; });
}


/* ── 카드 비교 (2026-09-22 사용자 요청 「카드를 비교하는 기능도 추가」) ──────────────────
   두 카드를 나란히 놓고 **인게임 실전값**으로 견준다(실측 29속성 + 케미 부스트).
   ⛔ 여기서도 계산을 만들지 않는다 — 상세 패널과 **같은 규칙**으로 값을 뽑아 차이만 표시한다.
   ⚠️ 한쪽에만 있는 속성(GK↔필드)은 비교하지 않는다. */

/* ── 에메리 기준 우열 판정 (2026-09-22 사용자 요청 「같은 포지션끼리면 누가 더 나은지 + 근거」) ──
   ⛔ 새 기준을 발명하지 않는다 — **정본 슬롯 역할**(slot_canon_roles, 에메리 재현)의
      핵심 속성 가중(game_role_key_attrs)으로 두 카드를 같은 자로 잰다.
   ⚠️ 포지션이 겹치지 않으면 **판정하지 않는다** — 다른 자리의 선수를 한 잣대로 줄 세우면 틀린다.
   ⚠️ 적합도 차가 작으면 **「구분되지 않는다」**고 말한다(프로젝트 규약: 노이즈를 확정으로 승격시키지 않는다).
   ⛔ 케미는 빼고 **진화만 반영한 카드 자체 값**으로 잰다(비교 전체와 같은 기준). */
const CANON_FOR = { GK:['GK'], CB:['RCB','LCB'], RB:['RB'], LB:['LB'], RWB:['RB'], LWB:['LB'],
  CDM:['RDM','LDM'], CM:['RDM','LDM','CAM'], CAM:['CAM'], CF:['ST','CAM'],
  RM:['RM'], LM:['LM'], RW:['RM'], LW:['LM'], ST:['ST'] };

/* 이 자리가 무엇을 요구하는가 — 역할 설명이 있으면 쓰고, 없으면 가중 상위 속성으로 대신 말한다.
   ⛔ 설명을 지어내지 않는다 — 원장(game_role_focus.movement_kr)에 있으면 그것, 없으면 속성 나열이다. */
function roleDesc(c, ctx) {
  const f = (ctx.focus_rows || []).find(x => x.role_id === c.role_id && x.focus === c.focus);
  if (f && f.movement_kr) return String(f.movement_kr).replace(/\*\*/g, '').slice(0, 110);
  const w = {}; for (const r of (ctx.key_attrs || [])) if (r.role_id === c.role_id) w[r.attr] = r.weight;
  const top = Object.entries(w).sort((x, y) => y[1] - x[1]).slice(0, 4).map(x => x[0]);
  return top.length ? `핵심 속성: ${top.join(' · ')}` : '';
}

/* PlayStyle ↔ 속성 연결 (2026-09-22 사용자 제안 「포지션별로 패스가 중요하면 PlayStyle도 가중을」).
   ⛔⛔ **점수에는 넣지 않는다.** PlayStyle이 「적합도 몇 점어치인가」는 EA도 커뮤니티도 답한 적이 없고,
        내가 임의 계수를 만들면 근거 없는 가중이 숫자로 포장된다(불변규칙 12).
   ⇒ 대신 **「그 역할이 보는 속성을 건드리는 PlayStyle인가」**만 표시한다. 그건 EA의 PlayStyle 정의에서
      바로 읽히는 사실이라 지어낼 여지가 적다.
   ⚠️ 그래도 이 연결표 자체는 **판단값(MEDIUM)**이다 — EA 정의 문구(fut.gg /api/fut/playstyles/)를
      우리 29속성 어휘로 옮긴 것이고, EA가 "이 PS는 이 속성을 쓴다"고 명시한 게 아니다. */
export const PS_ATTRS = {   // ⭐ 화면들이 같은 연결표를 쓰도록 내보낸다(2026-09-22)
  'Incisive Pass': ['짧은 패스', '긴 패스', '커브', '시야'],
  'Pinged Pass': ['긴 패스'], 'Whipped Pass': ['크로스'], 'Tiki Taka': ['짧은 패스'],
  'Long Ball Pass': ['긴 패스'], 'Trivela': ['커브'],
  'First Touch': ['볼컨트롤'], 'Technical': ['드리블', '민첩성'], 'Trickster': ['드리블'],
  'Flair': ['드리블'], 'Press Proven': ['힘'], 'Rapid': ['질주 속도', '가속'],
  'Quick Step': ['가속'], 'Explosive Sprint': ['가속'],
  'Finesse Shot': ['커브', '결정력'], 'Power Shot': ['슈팅력'], 'Low Driven Shot': ['슈팅력', '결정력'],
  'Chip Shot': ['결정력'], 'Dead Ball': ['프리킥 정확도', '커브'], 'Power Header': ['헤딩 정확도'],
  'Precision Header': ['헤딩 정확도'], 'Game Changer': ['결정력'], 'Aerial': ['헤딩 정확도', '점프'],
  'Aerial Fortress': ['헤딩 정확도', '점프'], 'Bruiser': ['힘'], 'Enforcer': ['힘', '공격성'],
  'Jockey': ['수비 위치 선정', '차단력'], 'Block': ['차단력'], 'Intercept': ['차단력'],
  'Anticipate': ['수비 위치 선정', '스탠딩 태클'], 'Slide Tackle': ['슬라이딩 태클'],
  'Relentless': ['체력'], 'Acrobatic': ['민첩성'],
};

/* ⭐ FC27에서 **효과가 축소·제거된** PlayStyle — EA 1차(Gameplay Deep Dive) verbatim으로 확정된 것만.
   정본은 `game_system_changes` #13·#22(등급 A)와 docs/22 §6이다. 여기 목록을 늘리려면 그쪽에 행이 먼저 있어야 한다.
   ⚠️ 「없어졌다」가 아니라 「같은 슬롯값이 전년보다 싸졌다」는 뜻이라 tie-break에서 **반 표**로 센다. */
export const PS_FC27_CUT = {   // ⭐ 갈림길 판정에서도 쓴다(2026-09-22)
  'Rapid': '드리블 속도 보너스 축소 — EA 「가속 스탯이 더 중요해진다」',
  'Quick Step': '가속 보너스 축소 — EA 「가속 스탯이 더 중요해진다」',
  'Low Driven Shot': '슛 속도 부스트 제거(정확도만 잔존)',
  'Pinged Pass': '수신자 트랩 오차 감소 효과 제거 — 패스 속도 효과만 남음',
  'Tiki Taka': '애니 속도 보너스·수신자 트랩 오차 감소 제거',
  'Jockey': '보유자 보너스↓(비보유자 기본 조키 가속↑)',
};

const TIE_TIP = '스탯 적합도 차이가 1.0 미만이라 스탯으로는 우열을 못 정한 자리다(그 정도는 EA 값의 노이즈 폭). '
  + '이 구간에서는 아래 PlayStyle 표가 판정하는데, 그 표까지 같아서 남은 기준이 없다는 뜻이다. '
  + '「둘이 비슷하다」가 아니라 「이 잣대로는 못 가른다」로 읽을 것 — 케미·폼·상대는 애초에 이 점수에 없다.';

function emeryVerdict(a, b, ctx) {
  const canon = ctx.canon_roles || [], keyAttrs = ctx.key_attrs || [];
  if (!canon.length || !keyAttrs.length) return '';
  const pa = String(a.positions || '').split('/').map(x => x.trim()).filter(Boolean);
  const pb = String(b.positions || '').split('/').map(x => x.trim()).filter(Boolean);
  const common = pa.filter(x => pb.includes(x));
  if (!common.length) return `<div class="cmp-verdict none"><b>자리 비교 없음</b>
    <span class="dim">— 두 카드가 함께 설 수 있는 포지션이 없다(${esc(pa.join('/'))} ↔ ${esc(pb.join('/'))}).
    다른 자리의 선수를 한 잣대로 줄 세우면 틀린다.</span></div>`;
  /* 공통 포지션 중 **정본 슬롯이 있는 것**만 쓴다. */
  const cands = [];
  for (const pos of common) for (const cp of (CANON_FOR[pos] || [pos])) {
    const c = canon.find(x => x.pos === cp);
    if (c && !cands.some(x => x.pos === c.pos)) cands.push({ ...c, from: pos });
  }
  if (!cands.length) return '';
  const W = {}; for (const r of keyAttrs) (W[r.role_id] ??= {})[r.attr] = r.weight;
  const A = parse(a.current_attrs) || parse(a.attrs) || {};
  const B = parse(b.current_attrs) || parse(b.attrs) || {};
  const fit = (at, w) => { const den = Object.values(w).reduce((t, v) => t + v * 99, 0);
    return den ? Object.entries(w).reduce((t, [k, v]) => t + v * (at[k] ?? 0), 0) / den * 100 : 0; };
  /* ⭐ 그 역할의 **숙련(Role+/++)** 보유 여부 — 스탯과 다른 축이라 점수에 섞지 않고 따로 적는다.
     canon의 role_id(cam_playmaker)를 게임 표기(Playmaker)로 옮겨 role_map과 맞춘다. */
  /* game_roles.name_en은 비어 있다(2026-09-22 실측). FC27 role_map 이름과
     전 역할을 명시 매핑한다. 접미를 임의로 풀면 cm_dlp→"dlp"처럼 조용한 거짓 「숙련 없음」이 된다. */
  const ROLE_EN = {
    cam_classic10:'Classic 10', cam_halfwinger:'Half-Winger', cam_playmaker:'Playmaker', cam_shadow:'Shadow Striker',
    cb_bpd:'Ball-Playing Defender', cb_defender:'Defender', cb_stopper:'Stopper', cb_wideback:'Wide Back',
    cm_b2b:'Box-To-Box', cm_dlp:'Deep-Lying Playmaker', cm_halfwinger:'Half-Winger',
    cm_holding:'Holding', cm_playmaker:'Playmaker',
    dm_boxcrasher:'Box Crasher', dm_centrehalf:'Centre-Half', dm_dlp:'Deep-Lying Playmaker',
    dm_holding:'Holding', dm_widehalf:'Wide Half',
    fb_att_wb:'Attacking Wingback', fb_falseback:'Falseback', fb_fullback:'Fullback',
    fb_inverted:'Inverted Wingback', fb_wingback:'Wingback',
    gk_ballplaying:'Ball Playing Keeper', gk_goalkeeper:'Goalkeeper', gk_sweeper:'Sweeper Keeper',
    st_advanced:'Advanced Forward', st_false9:'False 9', st_poacher:'Poacher', st_target:'Target Forward',
    w_insidefwd:'Inside Forward', w_wideplm:'Wide Playmaker', w_winger:'Winger',
    wm_insidefwd:'Inside Forward', wm_widemid:'Wide Midfielder', wm_wideplm:'Wide Playmaker', wm_winger:'Winger'
  };
  const enName = rid => (ctx.roles || []).find(r => r.role_id === rid)?.name_en || ROLE_EN[rid] || '';
  const eaPos = pos => ({ LCB:'CB', RCB:'CB', CCB:'CB', LDM:'CDM', RDM:'CDM',
    LCM:'CM', RCM:'CM', LAM:'CAM', RAM:'CAM' })[pos] || pos;
  const roleMastery = (c, pos, rid) => {
    const want = enName(rid).toLowerCase().replace(/[^a-z0-9]/g, '');
    if (!want) return '?';                      // 이름을 못 옮겼다 — 「없음」과 구분한다
    let seen = false, unresolved = false;
    for (const kind of ['plusplus', 'plus']) {
      const ids = parse(kind === 'plus' ? c.current_roles_plus : c.current_roles_plus_plus);
      if (!Array.isArray(ids)) continue;
      seen = true;
      const hit = ids.some(id => {
        const r = (ctx.role_map || []).find(x => x.game_version === 'FC27'
          && Number(x.ea_id) === Number(id) && x.kind === kind);
        if (!r) { unresolved = true; return false; }
        return r.position_name === eaPos(pos) && r.name.toLowerCase().replace(/[^a-z0-9]/g, '') === want;
      });
      if (hit) return kind === 'plusplus' ? 'Role++' : 'Role+';
    }
    return !seen || unresolved ? '?' : null;
  };
  const rows = cands.map(c => {
    const w = W[c.role_id] || {};
    const fa = fit(A, w), fb = fit(B, w), d = fa - fb;
    const ma = roleMastery(a, c.pos, c.role_id), mb = roleMastery(b, c.pos, c.role_id);
    /* 이 역할이 보는 속성을 건드리는 PlayStyle만 추린다(점수 아님 — 위 PS_ATTRS 주석 참조). */
    const hot = new Set(Object.entries(w).filter(([, v]) => v >= 2).map(([k]) => k));
    const psHit = c2 => String(c2.current_playstyles || '').split(',').map(x => x.trim()).filter(Boolean)
      .map(nm => ({ nm: nm.replace(/\s*\+$/, ''), plus: /\+$/.test(nm) }))
      .filter(x => (PS_ATTRS[x.nm] || []).some(at => hot.has(at)))
      .map(x => ({ ...x, hits: (PS_ATTRS[x.nm] || []).filter(at => hot.has(at)),
                   cut: PS_FC27_CUT[x.nm] || null }));
    const pha = psHit(a), phb = psHit(b);
    /* PlayStyle 표 — **반 표/한 표만 세고 크기는 세지 않는다**(아래 PS_TIP 주석 참조). */
    const votes = arr => arr.reduce((t, x) => t + (x.cut ? .5 : 1), 0);
    /* ⚠️ PS+는 **표를 더하지 않는다** — FC27이 PS↔PS+ 격차를 좁혔다고 EA가 명시했다(「선수의 타고난
       속성에 더 큰 비중이 실린다」). 칩에 +만 붙여 보여준다. */
    const va = votes(pha), vb = votes(phb);
    /* ⭐ 근거는 **가중이 걸린 속성 전부**를 보여준다(2026-09-22 사용자 지적
       「캐시는 체력만 높은데 우위인 게 이상하다」) — 상위 3개만 띄우니 합이 왜 그렇게 나오는지
       설명되지 않았다. 각 항목의 **가중·값·기여 차이**를 모두 적어 합계가 눈으로 따라가지게 한다. */
    const why = Object.entries(w).sort((x, y) => y[1] - x[1])
      .map(([k, wt]) => { const va = A[k] ?? 0, vb = B[k] ?? 0;
        return { k, wt, va, vb, gap: va - vb, contrib: wt * (va - vb) }; });
    return { c, fa, fb, d, why, ma, mb, pha, phb, va, vb };
  }).sort((x, y) => Math.abs(y.d) - Math.abs(x.d));
  /* 칩 하나 = 한 표. FC27에서 깎인 것은 **½** 표시를 달고 그 이유를 툴팁에 적는다. */
  const psCell = (arr, cls, v) => arr.length
    ? `${arr.map(x => `<span class="chip ${cls}${x.cut ? ' cut' : ''}" title="${esc(x.hits.join(' · '))}${
         x.cut ? ` — FC27 ½표: ${esc(x.cut)}` : ''}">${esc(x.nm)}${x.plus ? '+' : ''}${x.cut ? ' ½' : ''}</span>`).join(' ')}
       <b class="cmp-votes">${v % 1 ? v.toFixed(1) : v}표</b>`
    : '<span class="dim">없음 <b class="cmp-votes">0표</b></span>';
  const body = rows.map(r => {
    /* ⭐⭐ 2층 판정 (2026-09-22 사용자 지시 「플레이스타일까지 고려해 누가 더 적합한지 기준을 세우자」).
       ⑴ **스탯이 주(主)다** — Δ≥1.0이면 스탯이 결정하고 PlayStyle은 표시만 한다.
       ⑵ Δ<1.0(실측 무결정)일 때만 **PlayStyle이 tie-break 권한**을 갖는다.
       왜 이 모양인가:
       · EA는 PlayStyle이 원 스탯과 어떻게 결합되는지(곱셈/임계/독립) **한 번도 명시한 적이 없다**
         (리포트 §3.2 · 부재 증거 A). ⇒ 「PS = 적합도 몇 점」을 만들면 근거 없는 수가 판단을 가장한다(불변규칙 12).
       · 반면 **순서 정보는 EA 1차로 있다**: FC27은 PS 보너스를 깎고 속성 비중을 올렸고(「Our goal … refine the
         balance between PlayStyles and Attributes」 A), Intercept는 **PS 없는 고스탯 선수만 골라 상향**해
         두 축이 같은 결과값에 합산됨을 드러냈다. ⇒ **같은 방향을 보지만, PS가 스탯 차이를 뒤집을 만큼은 아니다.**
       · 「주 축이 못 가르는 구간에서만 보조 축이 판정한다」는 이 저장소의 기존 규약이다
         (docs/30 7단계 — 커널 Δ≤.05에서 영상이 tie-break 권한을 갖는다). 같은 모양을 그대로 쓴다.
       ⚠️ 반 표(FC27 축소분)는 **판단값**이다 — 어느 PS가 깎였는지는 A등급이지만 「그래서 반값」은 내 배분이다. */
    const statTie = Math.abs(r.d) < 1.0;
    const psGap = r.va - r.vb;
    const byPs = statTie && Math.abs(psGap) >= 1;
    const tie = statTie && !byPs;
    const d2 = byPs ? psGap : r.d;
    const winner = d2 > 0 ? a.name : b.name;
    const side = d2 > 0 ? 'dA' : 'dB';
    const nA = r.why.filter(x => x.gap > 0).length, nB = r.why.filter(x => x.gap < 0).length;
    /* ⚠️ 비중 열을 오른쪽 끝에 두면 **오른쪽 선수의 값처럼 읽힌다**(2026-09-22 사용자 지적).
       비중은 어느 선수의 것도 아니라 **그 역할이 그 속성을 얼마나 보는가**이므로 가운데 속성명에 붙인다. */
    const top = `<table class="tbl cmp-wtbl"><thead><tr>
        <th>${esc(a.name)}</th><th>이 역할이 보는 속성 <small>(● = 역할 비중)</small></th><th>${esc(b.name)}</th></tr></thead><tbody>
      ${r.why.map(x => `<tr>
        <td class="cmp-a ${x.gap > 0 ? 'win' : x.gap < 0 ? 'lose' : ''}">${x.va}</td>
        <td class="cmp-k">${esc(x.k)} <i class="cmp-w">${'●'.repeat(Math.round(x.wt))}</i></td>
        <td class="cmp-b ${x.gap < 0 ? 'win' : x.gap > 0 ? 'lose' : ''}">${x.vb}</td></tr>`).join('')}
      </tbody></table>
      <p class="dim" style="font-size:11px;margin:4px 0 0">항목 우위 <b class="wA">${nA}</b> ↔ <b class="wB">${nB}</b> —
        ⚠️ <b>항목 수가 아니라 비중(●)을 곱한 합</b>이 적합도다. 비중 큰 한 칸이 작은 여러 칸을 뒤집을 수 있다.</p>`;
    return `<div class="cmp-vrow">
      <div class="cmp-vhead"><b>${esc(r.c.pos)}</b>
        <span class="dim">${esc(ctx.role_kr?.[r.c.role_id] || r.c.role_id)} / ${esc(r.c.focus)}</span>
        <span class="dim" style="flex-basis:100%;font-size:11px">${esc(roleDesc(r.c, ctx))}</span>
        ${tie ? `<span class="chip dim fc-help" tabindex="0" data-tip="${esc(TIE_TIP)}">구분되지 않음<i>?</i></span>`
              : `<span class="cmp-d ${side} mid">${esc(winner)} 우위<i>${byPs ? 'PlayStyle이 가름' : '스탯이 가름'}</i></span>`}</div>
      <div class="cmp-vfit"><span class="cmp-a">${r.fa.toFixed(1)}</span>
        <span class="cmp-k">적합도<i>스탯 기준</i></span><span class="cmp-b">${r.fb.toFixed(1)}</span></div>
      ${top ? `<div class="cmp-vwhy">${top}</div>` : ''}
      <div class="cmp-vfit" style="font-size:12px;margin-top:8px">
        <span class="cmp-a">${r.ma === '?' ? '<span class="dim">확인 불가</span>'
          : r.ma ? `<span class="chip wA">${r.ma}</span>` : '<span class="dim">숙련 없음</span>'}</span>
        <span class="cmp-k">이 역할 숙련<i>점수에 안 들어감</i></span>
        <span class="cmp-b">${r.mb === '?' ? '<span class="dim">확인 불가</span>'
          : r.mb ? `<span class="chip wB">${r.mb}</span>` : '<span class="dim">숙련 없음</span>'}</span></div>
      <div class="cmp-vfit" style="font-size:12px;margin-top:6px;align-items:start">
        <span class="cmp-a">${psCell(r.pha, 'wA', r.va)}</span>
        <span class="cmp-k">이 역할에 걸리는 PlayStyle<i>${statTie ? '이 자리는 여기서 갈린다' : '스탯이 이미 갈랐다 — 참고'}</i></span>
        <span class="cmp-b">${psCell(r.phb, 'wB', r.vb)}</span></div></div>`;
  }).join('');
  return `<h4>에메리 전술 기준 — 어느 쪽이 나은가</h4>
    <div class="cmp-verdict">${body}
    <p class="dim" style="font-size:11px;margin:8px 0 0">
      <b>판단 기준 — 2층이다.</b><br>
      <b>1층 스탯(주).</b> 적합도 = Σ(역할 핵심 속성 가중 × 속성값) ÷ 만점. 가중은 <b>정본 슬롯 역할</b>(에메리 재현)의
      것을 그대로 쓴다 — 여기서 새 기준을 만들지 않는다. <b>차이가 1.0 이상이면 이 층이 결정한다.</b><br>
      <b>2층 PlayStyle(동점 깨기).</b> 스탯 차이가 1.0 미만이면 노이즈라 우열을 못 정한다. 그때만
      <b>그 역할이 보는 속성(●● 이상)을 건드리는 PlayStyle</b>을 세어 <b>표 차이가 1표 이상이면</b> 그쪽을 택한다.
      FC27에서 EA가 효과를 깎은 것(래피드·퀵스텝·로드리븐·핑드패스·티키타카·자키)은 <b>½표</b>다.<br>
      ⭐ <b>왜 PlayStyle을 점수에 직접 더하지 않나</b> — EA는 PlayStyle이 원 스탯과 어떻게 결합되는지
      (곱셈·임계값·독립 판정) <b>한 번도 밝힌 적이 없다</b>. 대신 <b>순서</b>는 1차 자료로 확인된다: FC27은 PS 보너스를
      깎고 속성 비중을 올렸고(「refine the balance between PlayStyles and Attributes」 — 「플레이스타일과 스탯 사이의
      균형을 다듬는다」), 인터셉트는 <b>PS 없는 고스탯 선수만 골라 상향</b>해 두 축이 같은 결과에 합쳐짐을 드러냈다.
      ⇒ <b>같은 방향을 보되 스탯 차이를 뒤집지는 못한다</b> — 그래서 동점 구간에만 권한을 준다
      (커널 Δ≤.05에서 영상이 판정하는 기존 규약과 같은 모양).<br>
      ⚠️ ½표 배분과 PlayStyle↔속성 연결표는 <b>판단값</b>이다(어느 PS가 깎였는지까지는 EA 1차). 칩에 마우스를 올리면 근거가 나온다.<br>
      ⛔ <b>역할 숙련은 어느 층에도 넣지 않았다</b> — FC27이 스페셜 카드에 Role++를 일괄로 줘서 변별력이 없다.
      ⛔ 케미는 빼고 <b>진화만 반영한</b> 카드 자체 값이며, <b>이 카드가 그 자리에 얼마나 맞나</b>일 뿐
      경기력·폼·상대는 담지 않는다.</p></div>`;
}

/* 비교 담기 칸 — **지금 무엇이 담겼는지**를 이름만으로 알기 어려웠다(2026-09-22 사용자 지시
   「비교담기를 한 경우 지금 담겨져 있는 선수 정보를 확인할 수 있도록」).
   ⇒ 카드 아트·OVR·포지션·신체까지 담은 칸 2개를 항상 그린다 — 빈 칸도 자리를 잡아
     「하나 더 담으면 열린다」가 문장이 아니라 **모양으로** 보이게.
   ⭐ 진화 카드는 **아트도 현재 상태로 다시 그린다**(2026-09-29 사용자 지시) — 「진화 전 N」 병기는 뺐다. */
export function cmpSlots(picked) {
  const slot = (c, i) => c ? `<div class="cmp-slot fill s${i}">
      ${cardArt(c) || (c.card_image_url ? `<img src="${esc(c.card_image_url)}" alt="" ${evoArtAttrs(c)}>` : '<div class="cmp-slot-ph"></div>')}
      <div class="cmp-slot-t"><b>${esc(c.name)}</b>
        <span>OVR <b>${c.current_ovr ?? '-'}</b></span>
        <span class="dim">${esc(c.positions || '')}</span>
        ${physLine(c) ? `<span class="dim">${physLine(c)}</span>` : ''}</div>
      <button class="cmp-x" data-cmpdrop="${c.id}" title="이 카드를 비교에서 뺀다">×</button></div>`
    : `<div class="cmp-slot empty"><span class="dim">비어 있음<i>카드를 눌러 「비교에 담기」</i></span></div>`;
  return `<div class="cmp-slots">${slot(picked[0], 'A')}<span class="cmp-vs">vs</span>${slot(picked[1], 'B')}</div>`;
}

export function compareCards(a, b, ctx = {}) {
  if (!a || !b) return '';
  /* ⛔ 비교 기준은 **케미 제외 · 진화 반영**이다(2026-09-22 사용자 지시).
     `current_attrs`가 곧 그 값이다 — EA가 주는 카드 속성은 진화가 반영돼 있고 케미는 빠져 있다.
     케미를 섞으면 「카드 자체의 우열」이 아니라 「지금 붙인 스타일까지 낀 값」이 돼 비교가 흐려진다. */
  const A = parse(a.current_attrs) || parse(a.attrs) || {};
  const B = parse(b.current_attrs) || parse(b.attrs) || {};
  const sixA = parse(a.current_six) || {}, sixB = parse(b.current_six) || {};
  const head = (c, side) => `<div class="cmp-card ${side}">
      ${cardArt(c) || (c.card_image_url ? `<img src="${esc(c.card_image_url)}" alt="" ${evoArtAttrs(c)}>` : '')}
      <b>${esc(c.name)}</b>
      <span class="dim">OVR ${c.current_ovr ?? '-'}</span>
      <span class="dim">${esc(c.positions || '')}</span>
      ${physLine(c) ? `<span class="dim">${physLine(c)}</span>` : ''}</div>`;
  /* ⭐ 차이를 **크고 색으로** 드러낸다(2026-09-22 사용자 지시).
     좌우 색은 경기 분석과 같은 규약을 쓴다 — 왼쪽 --viz-us(주황) · 오른쪽 --viz-them(파랑).
     막대는 차이 20에서 꽉 찬다(2027-01-02 줄다리기 막대 · duel.js). */
  const row = (k, va, vb, big) => duelRow(esc(k), va, vb, { scale: 20, cls: big ? 'big' : '' });
  const sixRows = SIX.filter(k => sixA[k] != null || sixB[k] != null)
    .map(k => row(k, sixA[k], sixB[k], true)).join('');
  const keys = Object.keys(A).filter(k => B[k] != null);
  /* 위 6대 스탯 표와 **같은 기준**(fc_face_stats)으로 묶는다 — 어느 칸이 어느 face를 움직이는지
     한눈에 잇기 위해서다. 그룹 머리에 그 face의 실제 값도 같이 걸어 둔다. */
  const isGk = String(a.positions || '').includes('GK');
  const sum = (o, ks) => (ks.length && ks.every(k => o[k] != null) ? ks.reduce((t, k) => t + Number(o[k]), 0) : null);
  const groups = groupByFace(keys, ctx.face_stats, isGk);
  /* 합계는 카드에 찍히는 스탯에 들어가는 속성만 센다(필드 29종) — 필드 선수의 GK 속성 5개는 뺀다.
     ⛔ GK와 필드 선수는 속성 구성이 달라 합을 비교하지 않는다. */
  const sameKind = isGk === String(b.positions || '').includes('GK');
  const faceKeys = (ctx.face_stats || []).filter(r => !!r.is_gk === isGk).map(r => r.attr).filter((k, i, l) => l.indexOf(k) === i);
  const sixKeys = isGk ? ['DIV', 'HAN', 'KIC', 'REF', 'SPD', 'POS'] : SIX;
  const attrRows = groups.map(gp => {
    return (gp.abbr === '기타' ? '<tr class="cmp-grp"><td></td><td class="cmp-k">기타</td><td></td></tr>'
      : duelRow(`${esc(gp.abbr)}${SIX_KR[gp.abbr] ? ` <small>${SIX_KR[gp.abbr]}</small>` : ''} 합`, sum(A, gp.keys), sum(B, gp.keys), { scale: 60, cls: 'cmp-grp' }))
      + gp.keys.map(k => row(k, A[k], B[k])).join('');
  }).join('');
  /* PlayStyle — 상세 패널과 같은 아이콘을 쓴다. 상대에게 없는 것만 초록으로 띄운다. */
  const psList = (c, other) => {
    const list = String(c.current_playstyles || '').split(',').map(x => x.trim()).filter(Boolean);
    if (!list.length) return '<span class="dim">없음</span>';
    return list.map(nm => {
      const plus = /\+$/.test(nm), base = psCanon(nm).replace(/\s*\+$/, '');
      const d = psLookup(nm);
      const uniq = !other.map(psCanon).includes(psCanon(nm));
      return `<span class="fc-ps${plus ? ' plus' : ''}${uniq ? ' uniq' : ''}" title="${esc(base)}">
        ${d?.icon ? `<img src="${esc(d.icon)}" alt="" loading="lazy">` : ''}${esc(base)}${plus ? '<i>+</i>' : ''}</span>`;
    }).join('');
  };
  const pa = String(a.current_playstyles || '').split(',').map(x => x.trim());
  const pb = String(b.current_playstyles || '').split(',').map(x => x.trim());
  /* 역할 숙련 — raw id를 role_map으로 풀고 포지션을 붙인다(상세 패널과 같은 규칙). */
  const roles = (c, kind) => {
    const arr = parse(kind === 'plus' ? c.current_roles_plus : c.current_roles_plus_plus);
    if (!Array.isArray(arr)) return '<span class="dim">미수집</span>';
    if (!arr.length) return '<span class="dim">없음</span>';
    return arr.map(id => {
      const r = (ctx.role_map || []).find(x => x.game_version === 'FC27'
        && Number(x.ea_id) === Number(id) && x.kind === kind);
      return `<span class="chip">${r ? esc(r.position_name + ' ' + r.name) : '#' + id}</span>`;
    }).join(' ');
  };
  const winKeys = sameKind && faceKeys.length ? faceKeys : keys;      // 필드 29종 · GK 8종 — 합계와 같은 범위로 센다
  const winA = winKeys.filter(k => A[k] > B[k]).length, winB = winKeys.filter(k => B[k] > A[k]).length;
  const star = (c, k, max) => num(c[k]) == null ? '—'
    : `<span class="fc-star">${'★'.repeat(num(c[k]))}</span><span class="fc-star off">${'★'.repeat(Math.max(0, max - num(c[k])))}</span>`;
  return `<div class="fc-cmp">
    <div class="cmp-head">${head(a, 'sA')}<span class="cmp-vs">vs</span>${head(b, 'sB')}</div>
    <p class="dim" style="font-size:11.5px;margin:8px 0">세부 ${winKeys.length}종 기준 <b>${esc(a.name)} ${winA}개</b> ·
      <b>${esc(b.name)} ${winB}개</b> 우위. ⛔ <b>케미는 빼고 진화만 반영한</b> 카드 자체 값이다.</p>
    ${sameKind ? duelTile('인게임 스탯 합', `세부 ${faceKeys.length}종`, sum(A, faceKeys), sum(B, faceKeys))
      + duelTile('총 스탯 합', `${sixKeys[0]}~${sixKeys[5]} 6종`, sum(sixA, sixKeys), sum(sixB, sixKeys)) : ''}
    <table class="tbl cmp-tbl"><tbody>${sixRows}</tbody></table>

    <h4>PlayStyle</h4>
    <p class="dim" style="font-size:11.5px;margin:2px 0 8px">초록 = <b>상대에게 없는 것</b> · <b>+</b> = PlayStyle+.
      ⛔ 차이 표시일 뿐 <b>가산점이 아니다</b> — PlayStyle을 세는 곳은 역할 비교의 「이 역할에 걸리는 PlayStyle」뿐이다.</p>
    <div class="cmp-two"><div class="fc-pslist">${psList(a, pb)}</div><div class="fc-pslist">${psList(b, pa)}</div></div>

    <h4>역할 숙련</h4>
    <div class="cmp-two">
      <div><div class="dim cmp-lab">Role++</div>${roles(a, 'plusplus')}<div class="dim cmp-lab">Role+</div>${roles(a, 'plus')}</div>
      <div><div class="dim cmp-lab">Role++</div>${roles(b, 'plusplus')}<div class="dim cmp-lab">Role+</div>${roles(b, 'plus')}</div>
    </div>

    <h4>스킬 · 주발 · 가속</h4>
    <table class="tbl cmp-tbl"><tbody>
      <tr><td class="cmp-a">${star(a, 'skill_moves', 5)}</td><td class="cmp-k">스킬무브</td><td class="cmp-b">${star(b, 'skill_moves', 5)}</td></tr>
      <tr><td class="cmp-a">${star(a, 'weak_foot', 5)}</td><td class="cmp-k">약발</td><td class="cmp-b">${star(b, 'weak_foot', 5)}</td></tr>
      <tr><td class="cmp-a">${esc(a.preferred_foot || '—')}</td><td class="cmp-k">주발</td><td class="cmp-b">${esc(b.preferred_foot || '—')}</td></tr>
      <tr><td class="cmp-a">${esc(a.accelerate || '—')}</td><td class="cmp-k">AcceleRATE</td><td class="cmp-b">${esc(b.accelerate || '—')}</td></tr>
    </tbody></table>

    <h4>체격</h4>
    <table class="tbl cmp-tbl"><tbody>
      ${row('키(cm)', a.height_cm, b.height_cm)}
      ${row('몸무게(kg)', a.weight_kg, b.weight_kg)}
    </tbody></table>
    <p class="dim" style="font-size:11px;margin:4px 0 0">⚠️ 키·몸무게는 <b>높다고 유리한 값이 아니다</b> —
      경합·속도에서 반대로 작동할 수 있어 색(초록)은 「큰 쪽」을 표시할 뿐이다.
      키는 AcceleRATE 판정에 관여한다(EA 1차).</p>

    ${emeryVerdict(a, b, ctx)}

    <h4>상세 스탯 <small class="dim">29속성</small></h4>
    <table class="tbl cmp-tbl"><tbody>${attrRows}</tbody></table>
  </div>`;
}

/* 아무 카드도 고르지 않았을 때의 사이드 패널 — 빈 칸으로 두지 않고 **팀 설정 + 11칸 역할**을 보여준다.
   카드 pill에서 뺀 역할·포커스가 여기 온전히 들어간다(잘림 없이). */
export function fcSideEmpty(meta = {}, xi = []) {
  const rows = xi.filter(r => r.role).map(r => `<tr>
      <td><b>${esc(r.role.position_name)}</b></td>
      <td>${r.player ? esc(r.player.name) : '<span class="dim">—</span>'}</td>
      <td>${esc(r.role.role_name)}<br><small class="dim">${esc(r.role.focus)}</small></td></tr>`).join('');
  return `<div class="fc-sidebox">
    <h4 style="margin:0 0 8px">팀 설정 <small class="dim">${esc(meta.side_label ?? '인게임 실측')}</small></h4>
    <div class="fc-kv"><span>포메이션</span><b>${esc(meta.formation ?? '-')}</b></div>
    <div class="fc-kv"><span>빌드업</span><b>${esc(meta.build_up_style ?? '-')}</b></div>
    <div class="fc-kv"><span>수비 접근</span><b>${esc(meta.defensive_approach ?? '-')}</b></div>
    <div class="fc-kv"><span>라인 높이</span><b>${meta.line_height ?? '-'}${meta.is_custom_def ? ' <small class="dim">커스텀</small>' : ''}</b></div>
    <div class="fc-kv"><span>팀 케미</span><b class="${(meta.chemistry ?? 0) >= 33 ? 'up' : ''}">${meta.chemistry ?? '-'}/33</b></div>
    <p class="dim" style="font-size:12px;margin:10px 0 8px">카드를 누르면 <b>진화·현재 스탯·상세 스탯·적용 케미·프로필</b>이 여기 열린다.</p>
    ${rows ? `<h4 style="margin:12px 0 6px">11칸 역할 · 포커스</h4>
      <table class="tbl fc-roletbl"><tbody>${rows}</tbody></table>` : ''}
  </div>`;
}


/* ── 카드 상세 패널 (2026-09-20, 사용자 지시 「전술·진화 상태·현재 카드 스탯·상세 스탯·적용 케미·선수 프로필을
      모두 확인할 수 있도록」) ─────────────────────────────────────────────────────────────
   ⛔ 여기서도 계산하지 않는다. 단 **케미 감쇠**만은 게임 규칙이라 적용해 보여준다(3점=full · 2점=2/3 · 1점=1/3).
   ⚠️ 29속성(`attrs`)은 **기준 카드**의 값이다 — 진화한 카드는 상승분이 빠져 있어 6대 스탯과 어긋난다.
      숨기지 않고 **어긋난다는 사실을 함께 적는다**(결손을 0으로 만들지 않는다). */
const SIX = ['PAC', 'SHO', 'PAS', 'DRI', 'DEF', 'PHY'];
const SIX_KR = { PAC: '속도', SHO: '슛', PAS: '패스', DRI: '드리블', DEF: '수비', PHY: '피지컬' };
const num = v => (v == null || v === '' ? null : Number(v));
const parse = j => { try { return typeof j === 'string' ? JSON.parse(j) : (j || null); } catch { return null; } };

function sixRow(cur, base) {
  return `<table class="tbl"><thead><tr><th>스탯</th>${SIX.map(k => `<th>${k}</th>`).join('')}</tr></thead>
    <tbody><tr><td class="dim">현재</td>${SIX.map(k => `<td><b>${cur?.[k] ?? '—'}</b></td>`).join('')}</tr>
    ${base ? `<tr><td class="dim">기준 카드</td>${SIX.map(k => {
      const d = num(cur?.[k]) != null && num(base?.[k]) != null ? num(cur[k]) - num(base[k]) : null;
      return `<td>${base?.[k] ?? '—'}${d ? ` <small class="${d > 0 ? 'up' : 'dim'}">${d > 0 ? '+' : ''}${d}</small>` : ''}</td>`;
    }).join('')}</tr>` : ''}</tbody></table>`;
}

/* 케미 스타일 부스트 — 개인 케미 점수만큼 감쇠해 보여준다. */
function chemBlock(p, styles) {
  const st = (styles || []).find(s => s.ea_id === p.chem_style_ea);
  if (!st) return '<p class="dim">케미 스타일 정보 없음</p>';
  /* `boosts`는 **속성→값 객체**다(배열이 아니다 — 2026-09-20 확인). 배열 형태도 들어올 수 있어 둘 다 받는다. */
  const raw0 = parse(st.boosts) || {};
  const pairs = Array.isArray(raw0)
    ? raw0.map(b => [b.attr ?? b.attribute ?? '', num(b.value) ?? 0])
    : Object.entries(raw0).map(([k, v]) => [k, num(v) ?? 0]);
  const cp = p.chem_points ?? 0;
  const scale = cp >= 3 ? 1 : cp === 2 ? 2 / 3 : cp === 1 ? 1 / 3 : 0;
  /* ⭐ 실제 적용값은 **이 패널에서 가장 중요한 숫자**다(2026-09-20 사용자 지시 「눈에 잘 띄지 않으니 색조정」).
     본문 색(--up)을 그대로 쓰면 스타일 표기값과 구분이 안 된다 — 초록 배경 pill로 띄운다. */
  /* ⚠️ 「표기」와 「적용」을 늘 두 열로 보이면 **개인 케미 3점에서는 항상 같은 값**이라 의미 없는 중복이다
     (2026-09-21 사용자 지적). 감쇠가 실제로 걸릴 때(1~2점)만 두 열로 가르고, 그 밖에는 한 열로 합친다. */
  const damped = scale !== 1;
  const sorted = pairs.sort((a, b) => b[1] - a[1]);
  const rows = sorted.map(([attr, raw]) => {
    const eff = Math.round(raw * scale);
    return `<tr><td>${esc(attr)}</td>` +
      (damped ? `<td class="dim">+${raw}</td>` : '') +
      `<td><span class="fc-boost${eff > 0 ? '' : ' zero'}">${eff > 0 ? '+' + eff : '0'}</span></td></tr>`;
  }).join('');
  return `<div class="fc-chemhead">
      <img src="assets/chemstyles/${st.ea_id}.png" alt=""><b>${esc(st.name)}</b>
      <span class="chip ${cp >= 3 ? 'ok' : 'dim'}">개인 케미 ${cp}/3</span></div>
    ${cp === 0 ? '<p class="dim" style="margin:4px 0">⚠️ 개인 케미 0이라 <b>부스트가 전혀 적용되지 않는다</b>(붙여둬도 효과 0).</p>' : ''}
    <table class="tbl fc-chemtbl"><thead><tr><th>속성</th>${damped ? '<th>표기</th>' : ''}<th>적용</th></tr></thead>
      <tbody>${rows}</tbody></table>
    ${damped
      ? `<p class="dim" style="font-size:11.5px;margin:4px 0 0">개인 케미 ${cp}/3이라 스타일 표기값의 <b>${cp === 2 ? '2/3' : '1/3'}</b>만 들어간다 — 왼쪽이 표기, 오른쪽이 실제.</p>`
      : `<p class="dim" style="font-size:11.5px;margin:4px 0 0">개인 케미 3/3이라 <b>표기값이 그대로 전부 적용된다</b>(감쇠 없음).</p>`}`;
}

/* PlayStyle — 이름만 쓰지 않고 아이콘을 붙인다(2026-09-20 사용자 지시 「플레이스타일도 아이콘으로」).
   아이콘·설명은 `assets/playstyle-icons.js`(fut.gg /api/fut/playstyles/ 원문)를 그대로 쓴다.
   ⚠️ 이름이 사전에 없으면 **아이콘 없이 이름만** 남긴다 — 빈 칸으로 만들지 않는다. */
function psBlock(csv) {
  if (!csv) return '';
  const items = String(csv).split(',').map(s => s.trim()).filter(Boolean).map(nm => {
    /* ⭐ PlayStyle+는 **이름 끝 `+`**로 표현된다(2026-09-20 확인 — `Dead Ball+`).
       사전은 `+` 없는 이름으로 키가 잡혀 있어, 떼고 조회하지 않으면 아이콘이 통째로 빠진다. */
    const plus = /\+$/.test(nm);
    const base = psCanon(nm).replace(/\s*\+$/, '');
    const d = psLookup(nm);
    const tip = d ? (plus ? (d.plus || d.base) : d.base) || '' : base;
    return `<span class="fc-ps${plus ? ' plus' : ''}" title="${esc(base)}${plus ? '+' : ''} — ${esc(tip)}">
      ${d?.icon ? `<img src="${esc(d.icon)}" alt="" loading="lazy">` : ''}${esc(base)}${plus ? '<i>+</i>' : ''}</span>`;
  }).join('');
  return `<h4>PlayStyle</h4><div class="fc-pslist">${items}</div>`;
}

/* 「회」 = **밟은 단계 수**다(2026-09-21 사용자 결정 — 읽는 쪽 모델에 맞췄다. 4단계 완주 = 4회).
   ⚠️ **소진 판정은 다른 축**이다: 그건 「그 진화를 몇 번 적용했나」라서 1단계 기록만 센다
   (evolutions.html의 consumedMap). 여기 숫자를 소진 계산에 가져다 쓰면 반복형 잔여가 틀린다.
   ⛔ `evo_count`가 원장과 어긋나면 **원장(유효 로그 행 수)을 믿는다** — 스크립트가 +1 하는 값이라
   과거 재계산·중복 기록의 흔적이 남을 수 있다. */
function evoCountLabel(p, log) {
  const mine = (log || []).filter(l => l.club_player_id === p.id && activeLog(l));
  const n = mine.length || p.evo_count || 0;
  return `<small class="dim">${n}회 <span title="「회」는 밟은 단계 수다(4단계 완주 = 4회)">(단계)</span></small>`;
}

/* ⭐ 진화 상태 표 — 행을 누르면 **그 단계에서 무엇이 올랐는지** 펼친다(2026-10-24 사용자 지시).
   ⛔ 값을 지어내지 않는다 — 세부 속성은 evolvedAttrs와 같은 재구성(기준 카드 + 카탈로그 단계 보상 + applyEvoLevel 상한)을
      **단계마다 전/후 스냅샷**으로 떠서 실제 상승분만 적는다. 갈림길인데 어느 가지였는지 기록이 없으면 「가지 미기록」으로 두고
      가지별 보상을 나열한다. OVR·6대는 원장 기록, PlayStyle·Role+는 직전 기록과의 차이다. */
/* 마감돼 현재 카탈로그에 없는 진화의 단계 보상(export log_levels) — 화면이 한 번 넣어 준다(setRarityAssets와 같은 방식) */
let EVO_LEVELS = {}, PS_NAMES = {}, POS_NAMES = {};
/* posNames — EA 포지션 id → 약칭(export `pos_names` · 정본 scripts/collect_futgg_history.POS) · 포지션 추가 보상 라벨용(migration 140) */
export function setEvoLevels(m, psNames, posNames) { EVO_LEVELS = m || {}; PS_NAMES = psNames || {}; POS_NAMES = posNames || {}; }
const upText = u => String(u.upgrade || '').startsWith('play_style')
  ? `${String(u.upgrade) === 'play_style_plus' ? 'PlayStyle+' : 'PlayStyle'} ${PS_NAMES[String(u.value)] || '#' + u.value}`
  : String(u.upgrade) === 'alternative_positions'
  ? `새 포지션 ${POS_NAMES[String(u.value)] || '#' + u.value}`
  : `${upLabel(u)} +${u.value}${u.maxValue != null ? ` (^${u.maxValue})` : ''}`;
const UP_KR = { overall: 'OVR', skill_moves: '개인기', weak_foot: '약발', play_style: 'PlayStyle', play_style_plus: 'PlayStyle+',
                role_plus: 'Role+', role_plus_plus: 'Role++', rarity_id: '카드 디자인', alternative_positions: '새 포지션' };
function upLabel(u) {
  const k = String(u.upgrade || '');
  if (k.startsWith('attribute_')) return ATTR_KR[k.slice(10)] || k.slice(10);
  return FACE_UPGRADE[k] || UP_KR[k] || k;
}
function evoBlock(p, ctx) {
  const log = ctx.log || [];
  const mine = log.filter(l => l.club_player_id === p.id)
    .sort((a, b) => (a.applied_at || '').localeCompare(b.applied_at || '') || a.id - b.id);
  if (!mine.length) return '<p class="dim">적용한 진화 없음.</p>';
  const cat = {}; for (const c of (ctx.catalog || [])) cat[c.evo_id] = c;
  const roleName = id => (ctx.role_map || []).find(r => +r.ea_id === +id)?.name || `#${id}`;
  const base = parse(p.attrs);
  const at = base ? { ...base } : null;
  let prevPS = null, prevRP = null;
  const rows = mine.map(l => {
    const state = l.is_void ? '<span class="dim">무효</span>'
      : l.removed_at ? `<span class="dim">제거 ${esc(l.removed_at)}</span>`
      : l.completed_at ? `완료 <small class="dim">${esc(l.completed_at)}</small>`
      : '<b class="up">진행 중</b>';
    const lv = (parse(cat[l.evo_id]?.levels) || parse(EVO_LEVELS[l.evo_id]) || []).find(x => Number(x.idx) === Number(l.level));
    const det = [];
    /* ① 세부 속성 — 걸린 진화만 사슬에 얹는다(무효·제거는 카드에 없다) */
    if (activeLog(l) && at && lv) {
      const before = { ...at };
      const r = applyEvoLevel(at, lv);
      if (r.ok) {
        const ch = Object.keys(at).filter(k => at[k] !== before[k]).map(k => `${esc(k)} ${before[k]}→<b class="up">${at[k]}</b>`);
        const capped = (lv.upgrades || []).filter(u => String(u.upgrade).startsWith('attribute_'))
          .map(u => ATTR_KR[String(u.upgrade).slice(10)]).filter(k => k && before[k] != null && at[k] === before[k]);
        det.push(`<div><b>세부 속성</b> ${ch.join(' · ') || '<span class="dim">변화 없음</span>'}${capped.length
          ? ` <small class="dim">· 상한에 걸려 0: ${capped.map(esc).join(', ')}</small>` : ''}</div>`);
      } else {
        /* 가지 기록은 없지만 이 단계에서 새로 얻은 PlayStyle이 **한 가지에만** 있으면 그 가지로 보인다(추정 — 확정이 아니다) */
        const psNow = parse(l.playstyles_after), opts = (lv.upgradeOptions || []).map(o => Array.isArray(o) ? o : (o.upgrades || []));
        const gained = Array.isArray(psNow) && prevPS ? psNow.filter(x => !prevPS.includes(x)) : [];
        const hit = opts.map(us => us.some(u => String(u.upgrade).startsWith('play_style') && gained.includes(PS_NAMES[String(u.value)])));
        const guess = hit.filter(Boolean).length === 1 ? hit.indexOf(true) : -1;
        det.push(`<div><b>세부 속성</b> <span class="dim">${esc(r.reason)} — 어느 가지였는지 기록이 없다. 가지별 보상:</span>${
          opts.map((us, i) => `<div class="${i === guess ? '' : 'dim'}" style="margin-left:8px">${i + 1}) ${us.map(u => esc(upText(u))).join(' · ')}${
            i === guess ? ' <b class="up">← 새로 얻은 PlayStyle로 보아 이 가지(추정)</b>' : ''}</div>`).join('')}</div>`);
      }
    } else if (!lv) det.push('<div class="dim">카탈로그에 이 단계 보상이 없다(마감·코스메틱) — 세부 속성을 재구성할 수 없다.</div>');
    /* ② 속성 밖 보상(OVR·개인기·약발·Role·디자인) — 카탈로그 원문 */
    const other = (lv?.upgrades || []).filter(u => !String(u.upgrade).startsWith('attribute_') && !String(u.upgrade).startsWith('play_style'));
    if (other.length) det.push(`<div><b>그 밖의 보상</b> ${other.map(u => String(u.upgrade).startsWith('role_')
      ? `${esc(upLabel(u))} ${esc(roleName(u.value))}` : esc(upText(u))).join(' · ')}</div>`);
    /* ③ OVR·6대 — 원장 기록 */
    const s0 = parse(l.six_before), s1 = parse(l.six_after);
    const sixCh = s0 && s1 ? Object.keys(s1).filter(k => s0[k] != null && s1[k] !== s0[k]).map(k => `${k} ${s0[k]}→<b class="up">${s1[k]}</b>`) : [];
    det.push(`<div><b>OVR</b> ${l.ovr_before ?? '—'} → ${l.ovr_after ?? '—'}${sixCh.length ? ` · <b>6대</b> ${sixCh.join(' · ')}` : ''}</div>`);
    /* ④ PlayStyle·Role+ — 직전 기록과의 차이(기록이 없으면 모른다) */
    const ps = parse(l.playstyles_after), rp = parse(l.roles_plus_after);
    if (Array.isArray(ps)) {
      const gain = prevPS ? ps.filter(x => !prevPS.includes(x)) : null;
      det.push(`<div><b>PlayStyle</b> ${gain ? (gain.length ? gain.map(x => `<b class="up">+ ${esc(x)}</b>`).join(' · ') : '<span class="dim">새로 얻은 것 없음</span>')
        : `<span class="dim">적용 후 ${esc(ps.join(', ') || '없음')} (직전 기록이 없어 무엇이 새것인지 모른다)</span>`}</div>`);
      if (activeLog(l)) prevPS = ps;
    }
    if (Array.isArray(rp) && rp.length) {
      const gain = prevRP ? rp.filter(x => !prevRP.includes(x)) : null;
      if (gain?.length) det.push(`<div><b>Role+</b> ${gain.map(x => `<b class="up">+ ${esc(roleName(x))}</b>`).join(' · ')}</div>`);
      if (activeLog(l)) prevRP = rp;
    }
    if (l.notes) det.push(`<div class="dim">메모: ${esc(l.notes)}</div>`);
    return `<tr class="evorow"${l.is_void || l.removed_at ? ' style="opacity:.5"' : ''} title="눌러서 이 단계에서 오른 것 보기"><td>${esc(l.evo_name)} <small class="dim">▸</small></td><td>${l.level ?? '-'}</td>
        <td>${state}</td><td class="dim">${l.ovr_before ?? '-'} → ${l.ovr_after ?? '-'}</td></tr>
      <tr class="evodet" hidden><td colspan="4">${det.join('')}</td></tr>`;
  });
  return `<table class="tbl evotbl"><thead><tr><th>진화</th><th>단계</th><th>상태</th><th>OVR</th></tr></thead><tbody>${rows.join('')}</tbody></table>
    <small class="dim">행을 누르면 그 단계에서 오른 것이 펼쳐진다 — 세부 속성은 기준 카드에 카탈로그 보상을 상한 규칙대로 얹은 <b>재구성</b>이다(EA는 단계별 속성을 공개하지 않는다).</small>`;
}
/* 진화 상태 표 펼치기 — 화면마다 다시 그려지므로 문서에 한 번만 건다 */
if (typeof document !== 'undefined' && !document.__evoRowBound) {
  document.__evoRowBound = true;
  document.addEventListener('click', e => {
    const tr = e.target.closest?.('tr.evorow'); if (!tr) return;
    const d = tr.nextElementSibling;
    if (d?.classList.contains('evodet')) { d.hidden = !d.hidden; tr.classList.toggle('open', !d.hidden); }
  });
}

/* ⭐⭐ 진화 상승분을 **재구성**한다(2026-09-22 사용자 지시 「진화한 내역을 아니 진화 스탯을 알 수 있지 않아?」).
   EA는 진화 후 개별 속성을 공개하지 않지만, 우리는 ⑴ 기준 카드 29속성 ⑵ 밟은 진화·단계 기록
   ⑶ 카탈로그의 단계별 보상(속성·증가치·상한)을 갖고 있다 ⇒ 순서대로 캡을 씌워 더하면 복원된다.
   ⛔ 추정을 실측처럼 보이게 하지 않는다 — 재구성한 6대 스탯이 **EA 실측(current_six)과 일치하는지
      대조**해서, 맞으면 「검증됨」, 어긋나면 그 사실을 적고 기준 카드 값을 함께 남긴다.
   ⛔ 사용자가 고른 분기(upgradeOptions)가 있는 단계는 **무엇을 골랐는지 데이터에 없다** — 건너뛰고 알린다. */
/* ⭐⭐ **진화 상한 규칙 — 이 프로젝트에서 이 함수 하나만 안다**
   (2026-09-22, 사용자 지적 「각 메뉴가 개별적으로 업데이트되는가 — 동일한 상태를 갖도록」).
   같은 규칙을 화면마다 다시 짜면 **메뉴마다 다른 숫자**가 나온다. 적용 대상이 무엇이든 여기로 들어온다.
   ⛔ 상한을 이미 넘은 속성은 **그대로 둔다** — `Math.min(현재+증가, 상한)`이면 값이 **깎인다**
      (실증: 체력 82에 「+5(^76)」을 적용하면 76으로 내려갔다). 상한은 「여기까지만 올린다」는 뜻이다.
   ⚠️ 분기(`upgradeOptions`)가 2개 이상인 단계는 **적용하지 않는다** — 무엇을 골랐는지 모르면 추정이 된다.
      호출측이 `skipped`를 받아 화면에 밝힌다. */
/* ⭐ OVR 상한 규칙 — 속성과 **같은 규칙**인데 `applyEvoLevel`이 속성만 다뤄서
   호출부가 각자 `Math.min(ovr + v, cap)`을 적고 있었다(2026-09-26 검수: evolutions.html에 3벌).
   ⇒ 여기 하나만 둔다. 이미 상한 이상이면 **그대로 둔다** — 내리지 않는다. */
export function evoOvr(ovr, upgrades) {
  for (const u of (upgrades || [])) {
    if (u.upgrade !== 'overall') continue;
    const cap = u.maxValue;
    if (cap != null && ovr >= cap) continue;
    ovr = cap != null ? Math.min(ovr + u.value, cap) : ovr + u.value;
  }
  return ovr;
}
/* ⭐⭐ 6대 스탯 직접 보상(2026-10-02) — 정본 규칙은 core/futgg_attrs.py `FACE_UPGRADE`·`apply_upgrades`.
   그 스탯을 상한까지 d만큼 올리고 구성 속성 전부에 +d(fut.gg 경로 결과와 6대 105/106 일치 · 등급 B).
   ⛔ 표는 파이썬과 한 글자도 다르면 안 된다(G26이 대조한다). faceRows가 없으면 적용하지 않는다. */
export const FACE_UPGRADE = {
  face_pace:'PAC', face_shooting:'SHO', face_passing:'PAS',
  face_dribbling:'DRI', face_defending:'DEF',
  face_physicality:'PHY',
  gk_face_positioning:'POS',
};
export function applyEvoLevel(at, lv, faceRows = null, isGk = false) {
  if ((lv.upgradeOptions || []).length > 1) return { ok: false, reason: '분기 선택 미기록' };
  for (const u of (lv.upgrades || [])) {
    const fk = FACE_UPGRADE[String(u.upgrade || '')];
    if (fk) {
      if (!faceRows || String(u.upgrade).startsWith('gk_') !== !!isGk) continue;
      const cur = faceOf(at, faceRows, isGk)[fk];
      if (cur == null) continue;
      const cap = u.maxValue;
      const d = (cap != null ? Math.min(cur + u.value, cap) : cur + u.value) - cur;
      if (d <= 0) continue;
      for (const r of faceRows)
        if (r.abbr === fk && !!r.is_gk === !!isGk && at[r.attr] != null) at[r.attr] = Math.min(99, at[r.attr] + d);
      continue;
    }
    const key = ATTR_KR[String(u.upgrade || '').replace(/^attribute_/, '')];
    if (!key || at[key] == null) continue;
    const cap = u.maxValue;
    at[key] = (cap != null && at[key] >= cap) ? at[key]
            : (cap != null ? Math.min(at[key] + u.value, cap) : at[key] + u.value);
  }
  return { ok: true };
}
/* 29속성 → 6대 스탯. 화면들이 각자 계산하지 않도록 내보낸다(구성식은 fc_face_stats가 정본). */
export function faceOf(at, faceRows, isGk = false) {
  const w = {};
  for (const r of faceRows || []) if (!!r.is_gk === !!isGk) (w[r.abbr] ??= {})[r.attr] = r.weight;
  const out = {};
  for (const k of Object.keys(w)) {
    /* ⛔⛔ **결손 속성을 0으로 세지 않는다**(2026-09-23 실측 · obs#132).
       GG Club의 current_attrs는 28속성만 주고 「프리킥 정확도」가 늘 빠진다. 0으로 세면
       PAS가 2~4 낮게 나온다 — 조용히 틀린 값이라 화면에서는 알아챌 수 없었다(89명 전원).
       ⇒ 정본 해법은 export가 기준 카드에서 메우는 것이고, 여기는 **그래도 남은 결손**의 안전망이다:
         빠진 항목은 빼고 **남은 가중으로 정규화**한다. 근사지만 0보다 훨씬 가깝다. */
    const parts = Object.entries(w[k]).filter(([a]) => at[a] != null);
    const tot = parts.reduce((t, [, wt]) => t + wt, 0);
    if (!tot) { out[k] = null; continue; }                 // 전부 결손이면 0이 아니라 「모름」이다
    const v = parts.reduce((t, [a, wt]) => t + wt * at[a], 0) / tot;
    out[k] = Math.min(99, Math.floor(v + 0.501));
  }
  return out;
}

function evolvedAttrs(p, ctx) {
  const base = parse(p.attrs);
  if (!base) return null;
  const log = (ctx.log || []).filter(l => l.club_player_id === p.id && activeLog(l))
    .sort((a, b) => (a.applied_at || '').localeCompare(b.applied_at || '') || a.id - b.id);
  if (!log.length) return null;
  const cat = {}; for (const c of (ctx.catalog || [])) cat[c.evo_id] = c;
  const at = { ...base }; const applied = []; const skipped = [];
  for (const l of log) {
    const lv = (parse(cat[l.evo_id]?.levels) || []).find(x => Number(x.idx) === Number(l.level));
    if (!lv) { skipped.push(`${l.evo_name} ${l.level}단계(카탈로그 없음)`); continue; }
    const r = applyEvoLevel(at, lv);          // ⭐ 상한 규칙은 applyEvoLevel 하나만 안다
    if (!r.ok) { skipped.push(`${l.evo_name} ${l.level}단계(${r.reason})`); continue; }
    applied.push(`${l.evo_name} ${l.level}단계`);
  }
  return { at, base, applied, skipped };
}

/* EA 속성 키(영문 snake) → 우리 29속성 한글 키. 카탈로그 보상과 카드 속성을 잇는 유일한 다리다. */
/* ⭐⭐ **AcceleRATE 분류 — 단일 정본**(2026-09-27 신설 · 2026-11-05 FC27 키 임계 정정). 공식은 docs/20 ⑤.
   ⛔ 이 표를 화면마다 다시 적지 않는다 — 조건이 네 개라 옮겨 적다 틀리기 쉽고,
      실제로 docs/20에는 2차 속성을 `체력`으로 잘못 적었다가 전수 대조로 `힘`으로 정정한 이력이 있다(obs#104).
   ⚠️ 키 임계는 **성별로 다르다** — 남 Explosive ≤183 · Lengthy ≥185(184는 늘 Controlled) /
      여 Explosive ≤164 · Lengthy ≥172. Lengthy 하한은 EA 1차(A · 남 FC26 TU 1.4.0 · 여 FC27 베타 피드백),
      Explosive 상한은 fut.gg 역추정(B · gsc #97). G44가 fut.gg 신호와 100% 일치를 지킨다.
   ⭐ 성별은 **리그로** 판정한다(카드 표에 성별 칸이 없다) — 호출부가 플래그를 빠뜨릴 수 없게 리그를 받는다.
      리그를 모르거나 여자 리그 목록에 없으면 남자 기준이다 — 새 여자 리그가 생기면 G44가 불일치로 잡는다. */
export const WOMEN_LEAGUES = new Set([
  "National Women's Soccer League", 'Google Pixel Frauen-Bundesliga', 'Liga F', 'Barclays Women’s Super League',
  'Liga Portugal Feminino', 'Arkema Première Ligue', 'Nederland Vrouwen Liga', 'Ísland Kvennadeild',
  'Calcio A Femminile', 'Norge Kvinner Liga', "Scottish Women's League",
]);
export function acceleRate(at, heightCm, league = null){
  const ag = at?.['민첩성'], st = at?.['힘'], ac = at?.['가속'];
  if (ag == null || st == null || ac == null || !heightCm) return { type: null, known: false };
  const female = WOMEN_LEAGUES.has(league);
  const hiCut = female ? 164 : 183, loCut = female ? 172 : 185;
  if (ag >= 65 && (ag - st) >= 10 && ac >= 80 && heightCm <= hiCut) return { type: 'Explosive', known: true };
  if (st >= 65 && (st - ag) >= 4 && ac >= 40 && heightCm >= loCut) return { type: 'Lengthy', known: true };
  return { type: 'Controlled', known: true };
}

export const ATTR_KR = {   // ⭐ 화면들이 같은 표를 쓰도록 내보낸다(2026-09-22)
  acceleration:'가속', sprint_speed:'질주 속도', positioning:'공격 위치 선정', finishing:'결정력',
  shot_power:'슈팅력', long_shots:'중거리슛', volleys:'발리 슛', penalties:'페널티킥',
  vision:'시야', crossing:'크로스', fk_accuracy:'프리킥 정확도', short_passing:'짧은 패스',
  long_passing:'긴 패스', curve:'커브', agility:'민첩성', balance:'균형 감각', reactions:'반응력',
  ball_control:'볼컨트롤', dribbling:'드리블', composure:'침착', interceptions:'차단력',
  /* ⛔⛔ EA가 같은 속성을 **두 이름**으로 준다 — 카탈로그는 `attribute_defensive_awareness`다.
     둘 다 없으면 수비 위치 선정 상승이 통째로 무시된다(2026-09-26 실측 · 진화 3종). */
  heading_accuracy:'헤딩 정확도', def_awareness:'수비 위치 선정', defensive_awareness:'수비 위치 선정',
  standing_tackle:'스탠딩 태클',
  sliding_tackle:'슬라이딩 태클', jumping:'점프', stamina:'체력', strength:'힘', aggression:'공격성',
  /* GK 4속성 — 2026-10-02 「Trust the Keeper」에서 처음 등장(G29) */
  gk_diving:'다이빙', gk_handling:'핸들링', gk_kicking:'킥', gk_reflexes:'반사신경',
};

/* ⭐ 한글 라벨 → **fut.gg 표기**(2026-09-23 사용자 지시 「스탯 명칭은 fut.gg와 동일하게」).
   ⛔ DB 키(한글)는 바꾸지 않는다 — `fc_face_stats.attr`·`player_*.attrs`의 **조인 키**라
      바꾸면 900여 행과 구성식·역할 가중이 따라온다. ⇒ **화면에만 병기**한다.
   ⚠️ fut.gg에는 한국어 로케일이 없다(영문만). 그래서 「차단력 ↔ Interceptions」처럼
      우리 번역이 헷갈릴 때 **원문으로 확인**할 수 있게 하는 것이 이 표의 목적이다
      (사용자 질문 「차단력은 인터셉트인가?」 — Interceptions가 맞고, PlayStyle Intercept와는 별개 축이다).
   ⚠️ 표기는 fut.gg가 `totalUpgradesText`에 쓰는 **그 문자열 그대로**다(`Fk Accuracy` 대소문자 포함). */
export const ATTR_EN = {
  '가속':'Acceleration', '질주 속도':'Sprint Speed', '공격 위치 선정':'Positioning', '결정력':'Finishing',
  '슈팅력':'Shot Power', '중거리슛':'Long Shots', '발리 슛':'Volleys', '페널티킥':'Penalties',
  '시야':'Vision', '크로스':'Crossing', '프리킥 정확도':'Fk Accuracy', '짧은 패스':'Short Passing',
  '긴 패스':'Long Passing', '커브':'Curve', '민첩성':'Agility', '균형 감각':'Balance', '반응력':'Reactions',
  '볼컨트롤':'Ball Control', '드리블':'Dribbling', '침착':'Composure', '차단력':'Interceptions',
  '헤딩 정확도':'Heading Accuracy', '수비 위치 선정':'Defensive Awareness', '스탠딩 태클':'Standing Tackle',
  '슬라이딩 태클':'Sliding Tackle', '점프':'Jumping', '체력':'Stamina', '힘':'Strength', '공격성':'Aggression',
  '다이빙':'GK Diving', '핸들링':'GK Handling', '킥':'GK Kicking', '포지셔닝':'GK Positioning', '반사신경':'GK Reflexes',
};
/* 속성 이름 한 칸 — 한글 아래에 fut.gg 원문을 작게 깐다. */
export const attrName = k => `${esc(k)}${ATTR_EN[k] ? `<em class="fc-aen">${esc(ATTR_EN[k])}</em>` : ''}`;

function attrBlock(p, ctx = {}) {
  const a0 = parse(p.attrs);
  /* ⭐⭐ 2026-09-22: GG Club이 **29속성을 EA 실측 그대로** 준다(사용자 질문에서 확인).
     ⇒ 실측이 있으면 그것이 정본이고, 재구성은 **검증용**으로만 쓴다(추정↔실측 대조 = 진화 기록 오류 탐지기).
     실측이 없을 때만(보호 중이거나 미수집) 재구성 추정을 보여주고 그 사실을 적는다. */
  const real = parse(p.current_attrs);
  if (!a0 && !real) return '<p class="dim">상세 스탯 미수집(결손 — 0이 아니다).</p>';
  const stale = p.card_ovr != null && p.current_ovr != null && p.card_ovr !== p.current_ovr;
  const rec = (stale && a0) ? evolvedAttrs(p, ctx) : null;
  const show = real || (rec ? rec.at : a0);
  if (real) {
    /* ⭐ 케미스트리까지 얹어 **인게임에서 실제로 뛰는 값**을 보여준다(2026-09-22 사용자 지시).
       EA가 주는 29속성은 **케미 미반영 카드값**이다 — 개인 케미로 감쇠한 부스트를 더해야 실전값이 된다.
       ⇒ 오른 몫을 둘로 갈라 색으로 구분한다: 진화 = 초록 · 케미 = 주황. */
    const st = (ctx.chem_styles || []).find(x => x.ea_id === p.chem_style_ea);
    const raw = st ? (parse(st.boosts) || {}) : {};
    const cp0 = p.chem_points ?? 0;
    const scale = cp0 >= 3 ? 1 : cp0 === 2 ? 2 / 3 : cp0 === 1 ? 1 / 3 : 0;
    const chemOf = k => Math.round((num(raw[k]) || 0) * scale);
    const one = k => { const v = real[k];
      const evo = a0 && a0[k] != null ? v - a0[k] : 0;
      const ch = chemOf(k);
      const fin = Math.min(99, v + ch);
      return `<div class="fc-attr"><span>${attrName(k)}</span><b>${fin}` +
        (evo ? ` <small class="d-evo" title="진화 상승분">${evo > 0 ? '+' : ''}${evo}</small>` : '') +
        (ch ? ` <small class="d-chem" title="케미 스타일 ${esc(st?.name || '')} (개인 케미 ${cp0}/3)">+${ch}</small>` : '') +
        `</b></div>`; };
    /* 6대 스탯 카테고리로 묶는다 — 기준은 게임 구성식(`fc_face_stats`)이지 내 분류가 아니다.
       ⚠️ 머리의 수는 **바로 아래 칸들로 다시 계산한 값**이다. `current_six`를 그대로 쓰면
          케미가 빠진 카드값이라, 케미까지 얹은 아래 칸들과 어긋나 보인다(루제리 PAC 82 ↔ 가속·질주 88). */
    const fin0 = {}; for (const k of Object.keys(real)) fin0[k] = Math.min(99, real[k] + chemOf(k));
    const six0 = ctx.face_stats ? faceFrom(fin0, ctx.face_stats) : (parse(p.current_six) || {});
    const items0 = groupByFace(Object.keys(real), ctx.face_stats, String(p.positions || '').includes('GK'))
      .map(gp => `<div class="fc-agrp"><div class="fc-agrp-h">${esc(gp.abbr)}${
          SIX_KR[gp.abbr] ? ` ${SIX_KR[gp.abbr]}` : ''}${
          six0[gp.abbr] != null ? `<b>${six0[gp.abbr]}</b>` : ''}</div>
        <div class="fc-attrs">${gp.keys.map(one).join('')}</div></div>`).join('');
    const chemNote = st && scale > 0
      ? ` · <span class="d-chem">주황</span>은 케미 스타일 <b>${esc(st.name)}</b>(개인 케미 ${cp0}/3) 적용분이라 <b>인게임 실전값</b>이다`
      : (p.chem_style_ea ? ' · ⚠️ 개인 케미 0이라 케미 부스트는 <b>적용되지 않는다</b>' : '');
    /* 재구성이 가능하면 실측과 맞춰 본다 — 어긋나면 **진화 단계 기록이 틀린 것**이다. */
    let check = '';
    if (rec) {
      const diff = Object.keys(real).filter(k => rec.at[k] != null && rec.at[k] !== real[k]);
      /* ⚠️ 분기(upgradeOptions)를 건너뛴 단계가 있으면 어긋나는 게 당연하다 — 「기록 의심」이 아니라
         「대조 불가」다. 둘을 섞으면 멀쩡한 기록을 의심하게 된다. */
      check = rec.skipped.length
        ? `<span class="chip dim" title="${esc(rec.skipped.join(' · '))}">대조 불가 — 분기 선택이 기록돼 있지 않은 단계 ${rec.skipped.length}개</span>`
        : diff.length === 0
          ? '<span class="chip ok">진화 기록 검증됨 — 재구성과 실측이 전부 일치</span>'
          : `<span class="chip" style="border-color:var(--warn);color:var(--warn)">⚠️ 진화 기록 의심 — ${diff.length}개 어긋남(${esc(diff.slice(0, 4).join(', '))}${diff.length > 4 ? '…' : ''})</span>`;
    }
    return `<p class="dim" style="margin:0 0 6px;font-size:12px">EA 싱크 <b>실측</b>${stale && a0 ? ` · <span class="d-evo">초록</span>은 기준 카드(OVR ${p.card_ovr}) 대비 진화 상승분` : ''}${chemNote}. ${check}</p>
      ${items0}`;
  }
  /* 재구성 검증 — 복원한 속성으로 6대 스탯을 다시 계산해 EA 실측과 맞춰 본다. */
  let verdict = '';
  if (rec && ctx.face_stats) {
    const cur = parse(p.current_six) || {};
    const calc = faceFrom(rec.at, ctx.face_stats);
    const diff = SIX.filter(k => calc[k] != null && cur[k] != null && calc[k] !== cur[k]);
    verdict = diff.length === 0
      ? `<span class="chip ok">검증됨 — 재구성한 6대 스탯이 EA 실측과 6/6 일치</span>`
      : `<span class="chip" style="border-color:var(--warn);color:var(--warn)">⚠️ ${diff.length}개 불일치(${diff.map(k => `${k} 계산 ${calc[k]} ↔ 실측 ${cur[k]}`).join(' · ')})</span>`;
  }
  const one2 = k => { const v = show[k], d = rec && a0[k] != null ? v - a0[k] : 0;
    return `<div class="fc-attr"><span>${attrName(k)}</span><b>${v}${d ? ` <small class="d-evo">${d > 0 ? '+' : ''}${d}</small>` : ''}</b></div>`; };
  const six1 = ctx.face_stats ? faceFrom(show, ctx.face_stats) : (parse(p.current_six) || {});
  const items = groupByFace(Object.keys(show), ctx.face_stats, String(p.positions || '').includes('GK'))
    .map(gp => `<div class="fc-agrp"><div class="fc-agrp-h">${esc(gp.abbr)}${
        SIX_KR[gp.abbr] ? ` ${SIX_KR[gp.abbr]}` : ''}${
        six1[gp.abbr] != null ? `<b>${six1[gp.abbr]}</b>` : ''}</div>
      <div class="fc-attrs">${gp.keys.map(one2).join('')}</div></div>`).join('');
  const head = !stale ? ''
    : rec && rec.applied.length
      ? `<p class="dim" style="margin:0 0 6px;font-size:12px">⭐ <b>진화 상승분을 반영한 추정치</b>다 —
          기준 카드(OVR ${p.card_ovr}) 29속성에 <b>${esc(rec.applied.join(' · '))}</b>의 보상을 상한까지 얹어 복원했다.
          <b class="up">+n</b>이 그 상승분이다. ${verdict}
          ${rec.skipped.length ? `<br>⛔ 반영하지 못한 단계: ${esc(rec.skipped.join(' · '))} — 그만큼 실제보다 낮게 나온다.` : ''}</p>`
      : `<p class="dim" style="margin:0 0 6px;font-size:12px">⚠️ 이 29속성은 <b>기준 카드(OVR ${p.card_ovr})</b>의 값이라
          <b>진화 상승분이 빠져 있다</b>(카탈로그에서 단계 보상을 찾지 못했다).</p>`;
  return head + items;
}

/* 상세 스탯을 **6대 스탯 카테고리로 묶는다**(2026-09-22 사용자 지시 「상세 스탯도 카테고리가 있어서
   구분할 수 있지 않아? 여기랑 같은 기준으로」 — 위 6대 스탯 표를 가리켰다).
   ⭐ 기준을 새로 만들지 않는다 — **`fc_face_stats`가 곧 그 기준**이다. 게임이 PAC를 계산할 때 쓰는
      구성식 그대로라, 여기서 묶은 카테고리와 위 표의 6대 스탯 값이 **같은 규칙**을 공유한다.
   ⚠️ 어느 face에도 안 걸리는 속성이 있을 수 있다(구성식에 안 들어가는 속성) — 버리지 않고
      「기타」로 모은다. 조용히 사라지면 29속성이 아니게 된다.
   ⚠️ `is_gk` 행은 필드 선수와 어휘가 겹치므로(가속·질주 속도) **카드에 맞는 쪽만** 쓴다. */
function groupByFace(keys, faceRows, isGk) {
  const rows = (faceRows || []).filter(r => !!r.is_gk === !!isGk);
  const order = [], of = {};
  for (const r of rows) { if (!order.includes(r.abbr)) order.push(r.abbr); of[r.attr] ??= r.abbr; }
  const g = new Map(order.map(k => [k, []]));
  const rest = [];
  for (const k of keys) { const f = of[k]; if (g.has(f)) g.get(f).push(k); else rest.push(k); }
  /* ⚠️ 순서는 **카드에 찍힌 순서(SIX)**로 고정한다 — export가 abbr 알파벳순으로 주는 바람에
     DEF가 맨 위로 올라와 위 6대 스탯 표와 줄이 어긋났다(2026-09-22 실측). */
  const rank = k => { const i = SIX.indexOf(k); return i < 0 ? 99 : i; };
  const out = order.filter(k => g.get(k).length).sort((x, y) => rank(x) - rank(y))
    .map(k => ({ abbr: k, keys: g.get(k) }));
  if (rest.length) out.push({ abbr: '기타', keys: rest });
  return out.length ? out : [{ abbr: '', keys }];
}

/* 29속성 → 6대 스탯(fc_face_stats 가중). 게임 반올림과 같게 floor(x+0.501). */
function faceFrom(at, faceRows) {
  const w = {};
  for (const r of faceRows) if (!r.is_gk) (w[r.abbr] ??= {})[r.attr] = r.weight;
  const out = {};
  for (const k of SIX) {
    if (!w[k]) continue;
    const v = Object.entries(w[k]).reduce((t, [a, wt]) => t + wt * (at[a] ?? 0), 0);
    out[k] = Math.min(99, Math.floor(v + 0.501));
  }
  return out;
}

/* 추천 케미 스타일 (2026-09-20 사용자 지시 「적용 케미에 추천 케미도 표시 — fut.gg 스코어와
   에메리 전술 구현에 필요한 케미 **두 가지 정보를 모두**」).
   ⑴ **에메리 기준**: 정본 슬롯 역할 가중 × 실제 상승분(상한 99 반영). 계산은 케미스트리 탭과 동일.
   ⑵ **메타 관습**: 커뮤니티 가이드 합의(fifauteam·nealguides 등). 우리 계산과 **다른 기준**이라 나란히 둔다.
   ⛔ fut.gg의 선수별 케미 등급·커뮤니티 투표율은 **아직 원장에 없다** — 없는 값을 지어내지 않고
      그 사실을 화면에 적는다(결손은 0이 아니다). */
function recoBlock(p, reco, styles) {
  if (!reco) return '';
  if (!reco.ranked?.length) return `<h4>추천 케미스트리</h4>
    <p class="dim">29속성 미수집이라 추천을 계산할 수 없다(결손 — 추천 없음이 아니다).</p>`;
  const nowName = (styles || []).find(s => s.ea_id === p.chem_style_ea)?.name;
  const basisKr = { slot: '정본 슬롯 역할(에메리 재현)', pres: '이 선수의 시즌 처방',
                    auto: `속성 기반 자동 선택 · 적합 ${reco.autoFit}%`, pos: '카드 주 포지션 기본 역할' }[reco.basis];
  /* ⚠️ 1·2위가 같은 점수면 「추천」은 사실상 임의 선택이다 — 프로젝트 규약(실측 무결정)대로 그 사실을 적는다. */
  const tied = reco.ranked.length > 1 && Math.round(reco.ranked[0].score) === Math.round(reco.ranked[1].score);
  const rows = reco.ranked.map((s, i) => {
    const same = nowName && s.name === nowName;
    return `<tr${i ? ' style="opacity:.62"' : ''}>
      <td>${i ? `<span class="dim">차선 ${i}</span>`
        : `<span class="fc-boost${tied ? ' zero' : ''}">${tied ? '동점' : '에메리 추천'}</span>`}</td>
      <td><b>${esc(s.name)}</b>${same ? ' <small class="dim">= 지금</small>' : ''}</td>
      <td style="text-align:right">${Math.round(s.score)}</td></tr>`;
  }).join('');
  /* ⭐ 「에메리 점수」가 무엇인지 표에서 바로 알 수 있어야 한다(2026-09-21 사용자 지시 「툴팁으로 설명」). */
  const SCORE_TIP = '이 자리의 정본 역할(에메리 재현)이 중요하게 보는 속성마다 가중치를 매기고, '
    + '그 케미 스타일이 실제로 올려주는 양(속성 상한 99를 넘는 몫은 버린다)을 곱해 합한 값입니다. '
    + '높을수록 이 역할 수행에 보탬이 큽니다. 절대 단위가 아니라 스타일끼리 비교하는 용도입니다.';
  const head = `<thead><tr><th></th><th>스타일</th>
    <th style="text-align:right"><span class="fc-help" tabindex="0" data-tip="${esc(SCORE_TIP)}">에메리 점수<i>?</i></span></th></tr></thead>`;
  const top = reco.ranked[0];
  const why = (top.top || []).map(x => `${x.a} +${x.gain}`).join(' · ');
  return `<h4>추천 케미스트리 <small class="dim">— 에메리 전술 기준</small></h4>
    <p class="dim" style="font-size:11.5px;margin:0 0 6px">기준 역할 <b>${esc(reco.roleKr || '—')}</b>
      <small>(${esc(basisKr || '')})</small></p>
    <table class="tbl fc-recotbl">${head}<tbody>${rows}</tbody></table>
    ${futggBlock(reco.futgg, nowName)}
    ${tied ? `<p class="dim" style="font-size:11.5px;margin:4px 0 0">⚠️ 상위 스타일이 <b>동점</b>이다 —
      이 역할 기준으로는 구분되지 않는다. 아래 fut.gg 신호(AcceleRATE·투표)나 취향으로 고르면 된다.</p>` : ''}
    <p class="dim" style="font-size:11.5px;margin:6px 0 0">점수 = Σ(역할 가중 × <b>실제 상승분</b>) —
      ${why ? esc(why) : '해당 역할 핵심 속성에 걸리는 상승 없음'}.
      ⚠️ 속성 상한 99라 이미 높은 칸에 붙는 부스트는 낭비로 빠진다.
      ${reco.bench ? '<br>⚠️ 교체 선수는 <b>투입 전까지 개인 케미가 0</b>이라 스타일 효과도 0이다.' : ''}</p>
`;
}

/* fut.gg 신호 (2026-09-21 수집, migration 055) — 우리 계산과 **다른 축**이라 따로 둔다.
   ⚠️⚠️ fut.gg의 스타일 옆 배지는 **케미 등급이 아니다**. 실측으로 확정했다(카마라 전 스타일 C /
   음바페 Sniper·Architect만 C) — 그 스타일을 붙였을 때의 **AcceleRATE**다. 「등급」으로 읽으면
   순위를 매기는 값으로 오해한다. 투표율은 **인기이지 정답이 아니다**. */
function futggBlock(fg, nowName) {
  if (!fg || !fg.rows?.length) return `<p class="dim" style="font-size:11.5px;margin:8px 0 0">
    <b>fut.gg 신호</b> — 이 카드는 아직 수집되지 않았다(결손).</p>`;
  const voted = fg.rows.filter(r => r.vote_pct != null).sort((a, b) => b.vote_pct - a.vote_pct).slice(0, 3);
  const bars = voted.map(r => `<div class="fc-vote"><span>${esc(r.style_name)}${r.style_name === nowName ? ' <small class="dim">= 지금</small>' : ''}</span>
      <i><b style="width:${Math.min(100, r.vote_pct)}%"></b></i><em>${r.vote_pct}%</em></div>`).join('');
  /* 현재 붙인 스타일의 AcceleRATE를 먼저 보여준다 — 스타일을 바꾸면 가속 타입이 바뀔 수 있다. */
  const cur = fg.rows.find(r => r.style_name === nowName);
  const byAccel = {};
  for (const r of fg.rows) if (r.accelerate) (byAccel[r.accelerate] ??= []).push(r.style_name);
  /* ⭐ 개수만 세면 「무엇을 붙여야 바뀌는지」를 알 수 없다(2026-09-21 사용자 지적).
     현재와 **다른** 타입을 만드는 스타일을 이름으로 적는다 — 그게 이 표의 유일한 행동 가능 정보다. */
  const curAccel = cur?.accelerate || null;
  const changers = Object.entries(byAccel).filter(([k]) => k !== curAccel)
    .sort((a, b) => b[1].length - a[1].length);
  const accelSummary = Object.entries(byAccel).sort((a, b) => b[1].length - a[1].length)
    .map(([k, v]) => `${k} ${v.length}종`).join(' · ');
  const changeHtml = !curAccel ? ''
    : changers.length
      ? `<div style="margin-top:4px">${changers.map(([k, v]) =>
          `<div class="fc-kv"><span>${esc(k)}로 바뀜</span><b style="font-weight:400;text-align:right;font-size:11.5px">${esc(v.join(', '))}</b></div>`).join('')}</div>`
      : `<p class="dim" style="font-size:11.5px;margin:4px 0 0">어떤 스타일을 붙여도 <b>${esc(curAccel)}</b> 그대로다 — 이 카드는 AcceleRATE가 바뀌지 않는다.</p>`;
  return `<div class="fc-futgg">
    <h4 style="margin:12px 0 6px">fut.gg 신호 <small class="dim">커뮤니티</small></h4>
    ${cur ? `<div class="fc-kv"><span>지금 스타일의 AcceleRATE</span><b>${esc(cur.accelerate || '—')}</b></div>` : ''}
    <div class="fc-kv"><span>스타일별 AcceleRATE</span><b style="font-weight:600">${esc(accelSummary || '—')}</b></div>
    ${changeHtml}
    ${bars ? `<div>${bars}</div>`
           : '<p class="dim" style="font-size:11.5px;margin:6px 0 0">커뮤니티 투표 없음(결손 — 0표라는 뜻이지 비추천이 아니다).</p>'}
    <p class="dim" style="font-size:11.5px;margin:6px 0 0">⚠️ fut.gg 배지는 <b>등급이 아니라 그 스타일을 붙였을 때의 AcceleRATE</b>다(실측 확인).
      투표율은 <b>인기이지 정답이 아니다</b> — 위 역할 점수와 갈리면 역할 점수를 따른다.</p></div>`;
}

/* 스킬무브·약발·주발·AcceleRATE + Role+/++ (2026-09-21 사용자 지시 「스킬과 주발과 역할 정보를 추가해」).
   ⛔ Role+/++는 원장에 **raw ea_id**로 들어 있다(docs/21 ②) — `role_map`으로 이름을 붙이고,
      매핑에 없으면 지어내지 않고 id를 그대로 보여준다(결손을 감추지 않는다). */
/* AcceleRATE 설명 — 값만 보여주면 뭘 뜻하는지 알 수 없다(2026-09-22 사용자 지시).
   ⚠️ 판정식은 EA가 공개한 적이 없다(커뮤니티 데이터마이닝) — **등급을 명시**해 적는다(불변규칙 12). */
const ACCEL_TIP = '가속 곡선의 유형이다. Explosive는 초반 몇 걸음이 빠르고 최고속 유지가 약하며, '
  + 'Lengthy는 출발이 느린 대신 길게 달릴수록 빨라진다. Controlled는 그 중간이다. '
  + '민첩성·밸런스가 힘보다 충분히 높고 가속이 일정 이상이면 Explosive, 반대로 힘이 크게 높으면 Lengthy, '
  + '그 밖에는 Controlled가 된다 — 그래서 케미 스타일로 힘·민첩성이 바뀌면 유형이 갈리기도 한다. '
  + '⚠️ 정확한 임계값은 EA 1차 자료에 없다(커뮤니티 해석, D등급). ⭐ FC27은 유형 간 차이를 줄이고 '
  + '가속·질주 속성 비중을 높였다(EA 1차, HIGH).';

/* 체격 한 줄 — 키·몸무게는 카드 표(player_card_items)에 있다.
   ⛔ 없으면 그 항목을 아예 빼고 쓴다 — 「—」를 나열하면 결손이 값처럼 보인다.
   ⚠️ 나이는 생년에서 계산한다(EA는 카드에 나이를 따로 주지 않는다). */
function physLine(p) {
  const bits = [];
  if (p.height_cm) bits.push(`${p.height_cm}cm`);
  if (p.weight_kg) bits.push(`${p.weight_kg}kg`);
  if (p.birthdate) {
    const d = new Date(p.birthdate);
    if (!isNaN(d)) {
      const n = new Date(); let age = n.getFullYear() - d.getFullYear();
      const m = n.getMonth() - d.getMonth();
      if (m < 0 || (m === 0 && n.getDate() < d.getDate())) age--;
      if (age > 0 && age < 60) bits.push(`${age}세`);
    }
  }
  return bits.join(' · ');
}

const STARS = (n, max = 5) => n == null ? '—'
  : `<span class="fc-star">${'★'.repeat(n)}</span><span class="fc-star off">${'★'.repeat(Math.max(0, max - n))}</span>`;

/* AcceleRATE 설명 — 유형·판정축·성능차를 한 곳에 모은다(2026-09-22 사용자 요청).
   ⭐ EA 1차로 확인된 것은 둘뿐이다(game_system_changes, HIGH):
      ⑴ FC27은 **3종으로 회귀**했고(Explosive/Controlled/Lengthy) **2차 속성은 힘(Strength)**이다.
      ⑵ FC27은 **유형 간 차이를 일부러 줄이고** 가속·질주 속성 비중을 높였다(여성 Lengthy 키 하한 172cm).
   ⛔ 구체 임계값과 구간별 속도 곡선은 **EA가 공개한 적이 없다** — 커뮤니티 해석(D등급)이고
      우리 원장에도 **통제 실측(C등급)·데이터마이닝(B등급)이 0건**이다(리서치 §한계, 재조사 10월 중순).
      ⇒ 처방 근거로 쓰지 않는다. */
function accelTable(p) {
  const at = parse(p.current_attrs) || parse(p.attrs) || {};
  const ag = at['민첩성'], st = at['힘'], ac = at['가속'];
  const gap = (ag != null && st != null) ? ag - st : null;
  const ROWS = [
    ['Explosive',  '민첩성 > 힘',  '초반 몇 걸음이 가장 빠르다. 최고속 유지는 약해 길게 달리면 따라잡힌다.'],
    ['Controlled', '민첩성 ≈ 힘',  '출발과 최고속이 고르다. 어느 쪽에도 크게 유리하거나 불리하지 않다.'],
    ['Lengthy',    '힘 > 민첩성',  '출발이 무겁지만 길게 달릴수록 빨라진다. 긴 공간 경합에 강하다.'],
  ];
  const cur = String(p.accelerate || '');
  return `<details class="fc-acc"><summary>AcceleRATE — 유형 차이와 판정 축</summary>
    <p class="dim" style="font-size:11.5px;margin:6px 0">이 카드: 민첩 <b>${ag ?? '—'}</b> · 힘 <b>${st ?? '—'}</b>
      ${gap != null ? `(민첩−힘 <b>${gap > 0 ? '+' : ''}${gap}</b>)` : ''} · 가속 <b>${ac ?? '—'}</b></p>
    <table class="tbl"><thead><tr><th>유형</th><th>판정 축</th><th>달리기 특성</th></tr></thead><tbody>
    ${ROWS.map(r => `<tr${cur && r[0] === cur ? ' style="background:rgba(94,232,138,.10)"' : ''}>
      <td><b>${r[0]}</b></td><td>${r[1]}</td><td class="dim">${r[2]}</td></tr>`).join('')}
    </tbody></table>
    <p class="dim" style="font-size:11.5px;margin:7px 0 0">
      ⭐ <b>EA 1차로 확인된 것</b>(HIGH): FC27은 <b>3종으로 회귀</b>했고 <b>2차 속성은 힘</b>이다 ·
      FC27은 <b>유형 간 차이를 일부러 줄이고</b> 가속·질주 속성 비중을 높였다(키도 관여 — 여성 Lengthy 하한 172cm).<br>
      ⛔ <b>구간별 속도 수치·정확한 임계값은 공개된 적이 없다.</b> 우리 원장에도 통제 실측·데이터마이닝이
      <b>0건</b>이라(FC27 출시 전 리서치) 「몇 m에서 몇 초」류를 말할 근거가 없다 — <b>재조사 10월 중순</b>.
      ⚠️ 몸무게가 판정에 들어간다는 근거는 찾지 못했다.<br>
      ⭐ 케미 스타일로 민첩·힘이 바뀌면 유형이 갈릴 수 있다 — 위 「fut.gg 신호」의 스타일별 AcceleRATE가 그 결과다.</p></details>`;
}

function traitRow(p, roleMap) {
  /* id 공간은 kind마다 갈린다(plus 1–49 · plusplus 101–149) — kind까지 맞춰 찾는다. */
  const names = (ids, kind) => {
    const arr = parse(ids); if (!Array.isArray(arr) || !arr.length) return [];
    /* ⚠️ 이름만 쓰면 **같은 이름이 중복으로 보인다** — 역할명은 포지션마다 별도 id다
       (16=CDM Deep-Lying Playmaker · 20=CM Deep-Lying Playmaker). 포지션을 앞에 붙여 구분한다. */
    return arr.map(id => {
      const r = (roleMap || []).find(x => x.ea_id === id && x.kind === kind);
      return r ? `${r.position_name} ${r.name}` : `#${id}`;
    });
  };
  const pp = names(p.current_roles_plus_plus, 'plusplus'), pl = names(p.current_roles_plus, 'plus');
  const foot = p.preferred_foot ? String(p.preferred_foot).replace('오른쪽', '오른발').replace('왼쪽', '왼발') : null;
  /* ⭐ 수행 가능 포지션과 그 포지션에서 고를 수 있는 역할(2026-09-21 사용자 지시 「선수의 역할이 없어
     수행할 수 있는 포지션과 역할도 추가」). Role+/++가 비어 있어도 **고를 수 있는 역할은 존재한다** —
     숙련(+)이 없을 뿐이다. 보유한 숙련은 굵게 표시해 구분한다. */
  const owned = new Set([...pp, ...pl]);
  const posRoles = String(p.positions || '').split('/').map(x => x.trim()).filter(Boolean).map(pos => {
    const list = (roleMap || []).filter(r => r.kind === 'plus' && r.position_name === pos);
    if (!list.length) return `<div class="fc-kv"><span>${esc(pos)}</span><b class="dim">역할 목록 미수집</b></div>`;
    const names = list.map(r => owned.has(`${r.position_name} ${r.name}`)
      ? `<b class="up">${esc(r.name)}+</b>` : esc(r.name)).join(', ');
    return `<div class="fc-kv"><span>${esc(pos)}</span><b style="font-weight:400;text-align:right">${names}</b></div>`;
  }).join('');
  return `<h4>수행 가능 포지션 · 역할</h4>
    ${posRoles || '<p class="dim">카드 포지션 미수집.</p>'}
    <p class="dim" style="font-size:11.5px;margin:4px 0 0">그 포지션에서 <b>고를 수 있는 역할 전부</b>다.
      <b class="up">굵은 초록+</b>는 이 카드가 <b>숙련(Role+/++)</b>을 가진 역할 — 없다고 못 쓰는 건 아니고 보너스가 없을 뿐이다.</p>
    <h4>스킬 · 주발 · 역할 숙련</h4>
    <div class="fc-kv"><span>스킬무브</span><b>${STARS(num(p.skill_moves))}</b></div>
    <div class="fc-kv"><span>약발</span><b>${STARS(num(p.weak_foot))}</b></div>
    <div class="fc-kv"><span>주발</span><b>${esc(foot || '—')}</b></div>
    <div class="fc-kv"><span class="fc-help" tabindex="0" data-tip="${esc(ACCEL_TIP)}">AcceleRATE<i>?</i></span><b>${esc(p.accelerate || '—')}</b></div>
    ${accelTable(p)}
    <div class="fc-kv"><span>Role++</span><b>${pp.length ? esc(pp.join(', ')) : '<span class="dim">없음</span>'}</b></div>
    <div class="fc-kv"><span>Role+</span><b>${pl.length ? esc(pl.join(', ')) : '<span class="dim">없음</span>'}</b></div>`;
}


/* 보유 카드의 자산 상태·경기 기록 칩 — 정본은 `fut_club_player_stats` + `fut_club_players`(migration 061).
   ⛔ 여기서 계산하지 않는다. EA가 준 값을 그대로 보인다. */
function clubMeta(st) {
  if (!st) return '';
  const chips = [];
  if (st.is_untradeable) chips.push('<span class="chip">거래 불가</span>');
  if (st.is_captain) chips.push('<span class="chip">주장</span>');
  if (st.kit_number != null) chips.push(`<span class="chip dim">등번호 ${st.kit_number}</span>`);
  if (st.games_played != null) {
    const ga = st.ga != null ? ` · 경기당 공포 ${Number(st.ga).toFixed(2)}` : '';
    chips.push(`<span class="chip" title="내 구단에서 이 카드로 뛴 기록 — EA 실측 (${esc(st.pulled || '')} 싱크)">`
      + `${st.games_played}경기 ${st.goals ?? 0}골 ${st.assists ?? 0}도움${ga}</span>`);
    if (st.yellow_cards || st.red_cards)
      chips.push(`<span class="chip dim">경고 ${st.yellow_cards ?? 0}${st.red_cards ? ` · 퇴장 ${st.red_cards}` : ''}</span>`);
    if (st.lifetime_games_played != null && st.lifetime_games_played !== st.games_played)
      chips.push(`<span class="chip dim" title="카드 일생 누적 — 이적시장을 거쳐 왔다는 뜻">`
        + `일생 ${st.lifetime_games_played}경기 ${st.lifetime_goals ?? 0}골</span>`);
  }
  return chips.length ? `<div class="fc-dchips" style="margin-top:4px">${chips.join('')}</div>` : '';
}

export function cardDetail(p, ctx = {}) {
  if (!p) return '';
  const cur = parse(p.current_six), base = parse(p.card_six) || null;
  const role = ctx.role;
  const prof = p.player_id
    ? `<a class="act" href="player.html?id=${p.player_id}">선수 프로필 열기 ↗</a>`
    : `<span class="chip dim">⚠️ 우리 DB에 등재되지 않은 선수 — 프로필 없음</span>`;
  return `<div class="fc-detail">
    <div class="fc-dhead">
      ${cardArt(p, 'fc-dart') || `<img class="fc-dart" src="${esc(p.card_image_url || '')}" alt="" ${evoArtAttrs(p)}>`}
      <div class="fc-dinfo">
        <h3>${esc(p.name)}</h3>
        <div class="fc-dovr"><b>${p.current_ovr ?? '-'}</b><span>OVR</span>
          ${p.card_ovr !== p.current_ovr ? `<em class="up">진화 전 ${p.card_ovr}</em>` : ''}</div>
        <div class="fc-dmeta">${esc(p.positions || '')} · ${esc(p.club || '')}<br>${esc(p.league || '')} · ${esc(p.nation || '')}
          ${physLine(p) ? `<br>${physLine(p)}` : ''}</div>
        <div class="fc-dsix">${SIX.map(k => `<span><i>${k}</i><b>${cur?.[k] ?? '—'}</b></span>`).join('')}</div>
        <div class="fc-dchips">
          ${p.chem_style_ea ? `<span class="chip">케미 ${p.chem_points ?? 0}/3</span>` : ''}
          ${/* ⚠️ 호출측이 횟수를 알고 있으면 그걸 쓴다(2026-09-22 사용자 지적 「진화 0회는 잘못된 정보」).
                 진화 경로 카드는 `p.id`(보유 행 id)가 없는 **가상 카드**라 로그로 셀 수 없었다. */''}
          <span class="chip">진화 ${ctx.evo_runs != null ? ctx.evo_runs
            : (ctx.log || []).filter(l => l.club_player_id === p.id && activeLog(l)).length}회</span>
          ${num(p.skill_moves) ? `<span class="chip">스킬 ${num(p.skill_moves)}★</span>` : ''}
          ${num(p.weak_foot) ? `<span class="chip">약발 ${num(p.weak_foot)}★</span>` : ''}
          ${p.accelerate ? `<span class="chip dim">${esc(p.accelerate)}</span>` : ''}
          ${/* 리얼페이스 — fut.gg `isRealFace` 실측(migration 066 · 2026-09-25 사용자 요청).
                ⛔ **결손과 0을 구분한다**: 안 받은 카드는 칸을 아예 만들지 않고(obs#132 규약),
                   0은 「제네릭 얼굴로 확인됐다」는 사실이라 그대로 적는다.
                ⚠️ 겉모습 축이다 — 역할·진화·구매 순위 어디에도 쓰지 않는다. */''}
          ${p.is_real_face == null ? ''
            : `<span class="chip dim" title="fut.gg isRealFace 실측 — 겉모습 축이라 성능과 무관하다">${
                 p.is_real_face ? '리얼페이스' : '제네릭 얼굴'}</span>`}
        </div>
        ${/* ⭐⭐ 자산·경기 기록 — GG Club 보유행의 **EA 실측**(migration 061).
              ⛔ 값이 없으면 칸을 만들지 않는다 — 「0경기」와 「안 받았다」는 다르다(obs#132). */''}
        ${clubMeta(ctx.stats)}
        <div style="margin-top:8px">${prof}</div>
      </div>
    </div>
    ${/* ⚠️ `position_name`이 비면 **빈 버튼**이 남는다 — 값이 있을 때만 칸을 만든다(2026-09-22). */''}
    ${role ? `<h4>이 자리의 전술</h4><div class="plist">${role.position_name ? `<button disabled>${esc(role.position_name)}</button>` : ''}
      <button disabled>역할 <b>${esc(role.role_name)}</b></button><button disabled>포커스 <b>${esc(role.focus)}</b></button></div>
      ${ctx.team ? `<div class="plist" style="margin-top:4px"><button disabled>빌드업 ${esc(ctx.team.build_up_style)}</button>
      <button disabled>수비 ${esc(ctx.team.defensive_approach)}</button><button disabled>라인 ${ctx.team.line_height}</button></div>` : ''}`
      /* ⭐ 처방이 없으면 **조용히 빼지 않는다**(2026-09-22 사용자 질문 「이 영역이 있는 선수와 없는 선수의 차이가 뭐야?」).
         빠진 이유가 화면에 없으면 「이 선수는 전술이 없다」로 오독된다 — 결손과 0은 다르다(obs#132). */
      : (ctx.no_role_note ? `<h4>이 자리의 전술</h4><p class="dim" style="font-size:12px;margin:0">
          ${esc(ctx.no_role_note)}</p>` : '')}
    <h4>상세 스탯</h4>${attrBlock(p, ctx)}
    ${traitRow(p, ctx.role_map)}
    <h4>현재 카드 스탯</h4>${sixRow(cur, base)}
    ${psBlock(p.current_playstyles)}
    <h4>진화 상태 ${evoCountLabel(p, ctx.log)}</h4>${evoBlock(p, ctx)}
    <h4>적용된 케미스트리</h4>${chemBlock(p, ctx.chem_styles)}
    ${recoBlock(p, ctx.reco, ctx.chem_styles)}

  </div>`;
}

