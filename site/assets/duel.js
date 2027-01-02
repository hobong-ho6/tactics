/* 줄다리기 비교 막대(2027-01-02 사용자 지시 「선수 비교에서도 그래프랑 시각화 효과 다 적용해줘」).
   카드 비교(clubviz.js compareCards)와 실측 비교(realcompare.js)가 함께 쓴다 — 가운데 항목명에서 이긴 쪽으로 막대가 자라고 차이 숫자가 붙는다.
   ⛔ 모르는 값(null)은 0으로 세지 않는다 — 한쪽이 없으면 막대도 차이도 그리지 않는다. */
const num = v => (v == null || v === '' || Number.isNaN(Number(v)) ? null : Number(v));
/* lower: 낮을수록 좋은 값 · scale: 막대가 꽉 차는 차이(없으면 둘 중 큰 값 대비 비율) · full: [왼, 오] 길이를 직접 준다(0~1, 백분위용) */
export function duelRow(labelHtml, va, vb, { fmt = v => v ?? '—', dfmt = v => v, lower = false, scale = null, full = null, cls = '' } = {}) {
  const a = num(va), b = num(vb);
  if (va == null && vb == null) return '';
  const raw = a == null || b == null ? 0 : a - b, d = lower ? -raw : raw, mag = Math.abs(raw);
  const w = full || (() => { const r = mag / (scale ?? (Math.max(Math.abs(a ?? 0), Math.abs(b ?? 0)) || 1)); return [d > 0 ? r : 0, d < 0 ? r : 0]; })();
  const cell = (side, v, win, lose, r) => `<td class="cmp-${side} ${win ? 'win' : lose ? 'lose' : ''}"><div class="duel"><span>${fmt(v)}</span>
    <span class="duel-t">${r > 0 ? `<i style="width:${(Math.max(.03, Math.min(1, r)) * 100).toFixed(1)}%"></i>` : ''}${win ? `<b>+${dfmt(mag)}</b>` : ''}</span></div></td>`;
  return `<tr class="${cls}">${cell('a', va, d > 0, d < 0, w[0])}<td class="cmp-k">${labelHtml}</td>${cell('b', vb, d < 0, d > 0, w[1])}</tr>`;
}
/* 맨 위 요약 타일 — 양쪽 값과 차이를 크게. */
export function duelTile(label, sub, va, vb, { fmt = v => v ?? '—', dfmt = v => v } = {}) {
  const a = num(va), b = num(vb), d = a == null || b == null ? null : a - b;
  return `<div class="duel-tile"><b class="${d < 0 ? 'dim' : ''}">${fmt(va)}</b><span>${label} <small class="dim">${sub}</small><br>${d == null ? '<small class="dim">한쪽 값 없음</small>'
    : d === 0 ? '<small class="dim">같음</small>' : d > 0 ? `<b class="wA">◀ +${dfmt(d)}</b>` : `<b class="wB">+${dfmt(-d)} ▶</b>`}</span><b class="${d > 0 ? 'dim' : ''}">${fmt(vb)}</b></div>`;
}
