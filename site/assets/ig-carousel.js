/* 인스타그램식 캐러셀 뷰어 (2026-12-08 사용자 지시 「실제 인스타 처럼 넘기면서 볼수 있게 … 크게 봤을 땐 옆으로 넘기면서 보는 기능도 없어」)
   쓰는 곳: 경기 분석 화면 「경기 해설 캐러셀」(match-report.html) · 캐러셀 갤러리(scripts/social_cards.py가 만드는 gallery.html).
   mountIgCarousel(el, {slides:[url…], caption, title, sub, reel, anims:[{src,label}]})
   - 피드: 가로 스와이프(scroll-snap) · ‹ › 버튼 · 점 · n/N · 키보드 ←/→(포커스 시) · 썸네일 줄로 바로 이동
   - 크게 보기: 카드를 누르면 화면 가득 — 스와이프 · ‹ › · ←/→ · Esc/배경 클릭으로 닫기
   - 영상(릴스 · 흐름 그래프 · 형태 변화)은 캐러셀 **위**에 먼저 — 누르면 화면 가득 자동 재생 · ‹ ›로 다음 영상
     (2026-12-08 사용자 「릴스를 위쪽으로 … 눌렀을 때 화면이 커지면서 자동 재생 … 이 3개를 먼저보고 캐러셀을 보는게」)
   src가 .mp4면 영상, 아니면 그림(GIF)으로 띄운다. */
const CSS = `
.igc{max-width:540px;margin:6px auto 0;background:#fff;border:1px solid #dbdbdb;border-radius:10px;overflow:hidden;color:#111;font-family:-apple-system,"Apple SD Gothic Neo",sans-serif}
.igc-h{display:flex;align-items:center;gap:10px;padding:10px 12px}
.igc-av{width:32px;height:32px;border-radius:50%;background:linear-gradient(45deg,#b8336a,#2f63c9);color:#fff;font-weight:700;font-size:12px;display:flex;align-items:center;justify-content:center}
.igc-n{font-weight:700;font-size:14px}.igc-s{font-size:12px;color:#737373}
.igc-w{position:relative;background:#0f1220;aspect-ratio:4/5}
.igc-t{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;height:100%;outline:none}
.igc-t::-webkit-scrollbar{display:none}
.igc-t img{flex:0 0 100%;width:100%;height:100%;object-fit:contain;scroll-snap-align:center;cursor:zoom-in;user-select:none;-webkit-user-drag:none}
.igc-b{position:absolute;top:50%;transform:translateY(-50%);width:32px;height:32px;border-radius:50%;border:0;background:rgba(255,255,255,.9);color:#111;font-size:20px;line-height:30px;cursor:pointer;box-shadow:0 1px 4px rgba(0,0,0,.3);padding:0}
.igc-b[hidden]{display:none}.igc-p{left:10px}.igc-x{right:10px}
.igc-c{position:absolute;top:12px;right:12px;background:rgba(18,18,18,.7);color:#fff;font-size:12px;padding:3px 9px;border-radius:12px}
.igc-d{display:flex;justify-content:center;gap:4px;padding:10px 0 4px;flex-wrap:wrap}
.igc-d i{width:6px;height:6px;border-radius:50%;background:#c7c7c7;cursor:pointer}.igc-d i.on{background:#0095f6}
.igc-cap{padding:4px 14px 12px;font-size:14px;line-height:1.5;white-space:pre-line}
.igc-cap b{margin-right:6px}.igc-more{color:#737373;cursor:pointer;border:0;background:none;padding:0;font-size:14px}
.igc-th{display:flex;gap:6px;overflow-x:auto;padding:8px 12px 12px;border-top:1px solid #efefef}
.igc-th img{height:72px;aspect-ratio:4/5;object-fit:cover;border-radius:4px;opacity:.55;cursor:pointer;border:2px solid transparent}
.igc-th img.on{opacity:1;border-color:#0095f6}
.igc-m{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;padding:0 12px 12px}
.igc-mt{position:relative;cursor:zoom-in;border-radius:8px;overflow:hidden;background:#0f1220;aspect-ratio:4/5}
.igc-mt video,.igc-mt img{width:100%;height:100%;object-fit:cover;display:block;pointer-events:none}
.igc-mt b{position:absolute;left:0;right:0;bottom:0;padding:16px 8px 6px;background:linear-gradient(transparent,rgba(0,0,0,.75));color:#fff;font-size:12px;font-weight:600}
.igc-mt i{position:absolute;top:6px;right:8px;color:#fff;font-style:normal;font-size:14px;text-shadow:0 1px 3px #000}
.igc-mh{padding:0 12px 6px;font-size:12px;color:#737373}
.igc-lb video,.igc-lb .igc-one{height:min(90vh,calc(92vw*1.25));aspect-ratio:4/5;max-width:92vw;object-fit:contain;background:#000;border-radius:6px}
.igc-lbl{position:fixed;top:18px;left:0;right:0;text-align:center;color:#fff;font-size:14px}
.igc-lb{position:fixed;inset:0;z-index:9999;background:rgba(0,0,0,.92);display:flex;align-items:center;justify-content:center}
.igc-lb .igc-w{height:min(94vh,calc(96vw*1.25));aspect-ratio:4/5;background:transparent}
.igc-lb .igc-t img{cursor:default}
.igc-lb .igc-b{width:44px;height:44px;font-size:26px;line-height:42px}
.igc-lb .igc-p{left:-60px}.igc-lb .igc-x{right:-60px}
@media (max-width:1100px){.igc-lb .igc-p{left:6px}.igc-lb .igc-x{right:6px}}
.igc-close{position:fixed;top:14px;right:18px;font-size:30px;color:#fff;background:none;border:0;cursor:pointer}
`;
let styled = false;
const h = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };

/* 스와이프 트랙 + 버튼 + 카운터 — 피드와 크게 보기가 같은 부품을 쓴다 */
function track(slides, start, onChange, onClick) {
  const w = h('div', 'igc-w'), t = h('div', 'igc-t'), prev = h('button', 'igc-b igc-p', '‹'), next = h('button', 'igc-b igc-x', '›'), cnt = h('span', 'igc-c');
  t.tabIndex = 0;
  prev.setAttribute('aria-label', '이전 카드'); next.setAttribute('aria-label', '다음 카드');
  slides.forEach((src, i) => { const im = h('img'); im.src = src; im.alt = `카드 ${i + 1}/${slides.length}`; im.loading = i < 2 ? 'eager' : 'lazy'; im.draggable = false; if (onClick) im.onclick = () => onClick(i); t.append(im); });
  w.append(t, prev, next, cnt);
  let cur = -1, lock = null, timer = 0;          // lock = 버튼·키로 움직이는 중의 목표 카드(부드러운 스크롤 도중 위치로 되돌아가지 않게)
  const set = i => { if (i === cur) return; cur = i; cnt.textContent = `${i + 1}/${slides.length}`; prev.hidden = i === 0; next.hidden = i === slides.length - 1; onChange && onChange(i); };
  const go = (i, smooth = true) => { i = Math.max(0, Math.min(slides.length - 1, i)); lock = i; clearTimeout(timer); timer = setTimeout(() => { lock = null; }, 600);
    t.scrollTo({ left: i * t.clientWidth, behavior: smooth ? 'smooth' : 'instant' }); set(i); };
  t.addEventListener('scroll', () => { if (lock !== null) return; const i = Math.round(t.scrollLeft / Math.max(1, t.clientWidth)); if (i !== cur) set(i); }, { passive: true });
  t.addEventListener('scrollend', () => { lock = null; });
  prev.onclick = e => { e.stopPropagation(); go(cur - 1); }; next.onclick = e => { e.stopPropagation(); go(cur + 1); };
  t.addEventListener('keydown', e => { if (e.key === 'ArrowRight') { go(cur + 1); e.preventDefault(); } if (e.key === 'ArrowLeft') { go(cur - 1); e.preventDefault(); } });
  requestAnimationFrame(() => go(start, false));
  return { el: w, go, get cur() { return cur; }, focus: () => t.focus() };
}

function lightbox(slides, start, onClose) {
  const lb = h('div', 'igc-lb'), close = h('button', 'igc-close', '×');
  close.setAttribute('aria-label', '닫기');
  const tr = track(slides, start);
  lb.append(tr.el, close);
  const done = () => { document.removeEventListener('keydown', key); lb.remove(); document.body.style.overflow = ''; onClose(tr.cur); };
  const key = e => { if (e.key === 'Escape') done(); if (e.key === 'ArrowRight') tr.go(tr.cur + 1); if (e.key === 'ArrowLeft') tr.go(tr.cur - 1); };
  close.onclick = done; lb.onclick = e => { if (e.target === lb) done(); };
  document.addEventListener('keydown', key);
  document.body.style.overflow = 'hidden';
  document.body.append(lb);
}

const isVid = src => /\.mp4($|\?)/.test(src);
function mediaBox(items, start) {
  const lb = h('div', 'igc-lb'), close = h('button', 'igc-close', '×'), lbl = h('div', 'igc-lbl');
  const prev = h('button', 'igc-b igc-p', '‹'), next = h('button', 'igc-b igc-x', '›');
  prev.style.position = next.style.position = 'fixed'; prev.style.left = '16px'; next.style.right = '16px';
  close.setAttribute('aria-label', '닫기'); prev.setAttribute('aria-label', '이전 영상'); next.setAttribute('aria-label', '다음 영상');
  let cur = 0, media = null;
  const show = i => {
    cur = (i + items.length) % items.length; const it = items[cur];
    const m = isVid(it.src) ? Object.assign(h('video'), { src: it.src, autoplay: true, muted: true, loop: true, playsInline: true, controls: true })
                            : Object.assign(h('img', 'igc-one'), { src: it.src, alt: it.label });
    if (media) media.replaceWith(m); else lb.append(m);
    media = m; if (m.play) m.play().catch(() => {});
    lbl.textContent = `${it.label} · ${cur + 1}/${items.length}`;
    prev.hidden = next.hidden = items.length < 2;
  };
  const done = () => { document.removeEventListener('keydown', key); lb.remove(); document.body.style.overflow = ''; };
  const key = e => { if (e.key === 'Escape') done(); if (e.key === 'ArrowRight') show(cur + 1); if (e.key === 'ArrowLeft') show(cur - 1); };
  close.onclick = done; lb.onclick = e => { if (e.target === lb) done(); };
  prev.onclick = e => { e.stopPropagation(); show(cur - 1); }; next.onclick = e => { e.stopPropagation(); show(cur + 1); };
  lb.append(lbl, prev, next, close);
  document.addEventListener('keydown', key);
  document.body.style.overflow = 'hidden';
  document.body.append(lb);
  show(start);
}

export function mountIgCarousel(el, o) {
  if (!styled) { document.head.append(h('style', null, CSS)); styled = true; }
  const box = h('div', 'igc'), slides = o.slides;
  box.append(h('div', 'igc-h', `<div class="igc-av">TL</div><div><div class="igc-n">${o.title || 'tactics 매치 해설'}</div><div class="igc-s">${o.sub || ''}</div></div>`));
  const media = [...(o.reel ? [{ src: o.reel, label: '릴스' }] : []), ...(o.anims || [])];
  if (media.length) {                       // 영상 먼저 — 캐러셀보다 위
    box.append(h('div', 'igc-mh', '먼저 보기 · 누르면 크게 자동 재생'));
    const m = h('div', 'igc-m');
    media.forEach((it, i) => {
      const t = h('div', 'igc-mt');
      t.append(isVid(it.src) ? Object.assign(h('video'), { src: it.src, autoplay: true, muted: true, loop: true, playsInline: true, preload: 'metadata' })
                             : Object.assign(h('img'), { src: it.src, alt: it.label }), h('i', null, '▶'), h('b', null, it.label));
      t.onclick = () => mediaBox(media, i);
      m.append(t);
    });
    box.append(m);
  }
  const dots = h('div', 'igc-d'), thumbs = h('div', 'igc-th');
  const sync = i => {
    dots.querySelectorAll('i').forEach((d, k) => d.classList.toggle('on', k === i));
    thumbs.querySelectorAll('img').forEach((t, k) => { t.classList.toggle('on', k === i); if (k === i) t.scrollIntoView({ block: 'nearest', inline: 'nearest' }); });
  };
  const tr = track(slides, 0, sync, i => lightbox(slides, i, j => tr.go(j, false)));
  box.append(tr.el);
  slides.forEach((s, i) => { const d = h('i'); d.title = `${i + 1}`; d.onclick = () => tr.go(i); dots.append(d);
    const t = h('img'); t.src = s; t.loading = 'lazy'; t.alt = `썸네일 ${i + 1}`; t.onclick = () => tr.go(i); thumbs.append(t); });
  box.append(dots);
  if (o.caption) {
    const lines = o.caption.trim().split('\n'), short = lines.slice(0, 2).join('\n');
    const cap = h('div', 'igc-cap'), more = h('button', 'igc-more', '… 더 보기');
    const body = h('span'); body.textContent = short;
    cap.append(h('b', null, 'tactics'), body);
    if (lines.length > 2) { cap.append(document.createTextNode(' '), more); more.onclick = () => { body.textContent = o.caption.trim(); more.remove(); }; }
    box.append(cap);
  }
  box.append(thumbs);
  el.replaceChildren(box);
  return tr;
}
