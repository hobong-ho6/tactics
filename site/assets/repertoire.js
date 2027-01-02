/* 선수별 소화 가능 역할표 (2027-01-03, 사용자 지시 「역할표를 DB·화면으로」).
   ⭐ 계산은 core/repertoire.py 한 곳에서만 한다 — 여기는 teams/{CODE}.json의 `repertoire`를 그리기만 한다(재계산 0).
   읽는 순서(불변규칙 14): 숫자 타일 → 자리 분포 그림 → 선수별 표 → (펼치면) 자리별 후보 · 같이 선 조합.
   색: 회색 기본 + 강조 1색(var(--acc)) · 빨강은 「표본이 얇다」에만 — 색만으로 읽히지 않게 글자를 함께 적는다. */
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;' }[c]));

export function repertoirePanel(rep, K, { miniGrid, pos = '' } = {}){
  if (!rep) return '<p class="dim">이 팀은 이번 시즌 선발 기록이 아직 없어 역할표를 만들지 못했다.</p>';
  const rn = combo => { if (!combo) return '—'; const [r, f] = combo.split('/'); return `${esc(K.roleName[r] ?? r)}/${esc(f ?? '')}`; };
  const rOnly = r => esc(K.roleName[r] ?? r);
  const slots = rep.slots;
  const players = rep.players.filter(p => !pos || p.slots.some(s => s.pos === pos));
  const judged = rep.players.flatMap(p => p.slots).filter(s => s.top);
  const multi = rep.players.filter(p => p.pos_type === '다자리형');
  const single = rep.players.filter(p => p.pos_type !== '다자리형' && p.starts >= 2);
  const swing = judged.filter(s => s.by_possession?.differs);
  const firm = judged.filter(s => s.delta > rep.decided);

  const tile = (n, t, d) => `<div class="rp-tile"><b>${n}</b><span>${t}</span><small class="dim">${d}</small></div>`;
  const tiles = `<div class="rp-tiles">
    ${tile(`${rep.n_matches}경기`, '집계 범위', `${esc(rep.season)} 공식전 선발 · 감독이 세운 자리 기준`)}
    ${tile(`${multi.length}명`, '여러 자리를 맡는 선수', esc(multi.map(p => p.label).join(' · ')) || '없음')}
    ${tile(`${single.length}명`, '한 자리만 맡는 선수', '2경기 이상 선발 · 자리 하나')}
    ${tile(`${firm.length} / ${judged.length}`, '역할이 뚜렷한 선수·자리', `1·2순위 차이가 ${rep.decided}보다 큼 — 나머지는 상황에 따라 갈린다`)}
    ${tile(`${swing.length}곳`, '점유율에 따라 역할이 바뀜', `점유율 ${rep.low_poss}% 이하 경기와 그 밖 경기의 1순위가 다름`)}
  </div>`;

  /* 자리 분포 — 행=선수 · 열=자리 · 칸=선발 수. 진하기 = 횟수(단일색), 숫자를 항상 적는다. */
  const mx = Math.max(1, ...rep.players.flatMap(p => p.slots.map(s => s.starts)));
  const matrix = `<div class="rp-scroll"><table class="rp-mx"><tr><th>선수</th><th>유형</th>${slots.map(s => `<th${s === pos ? ' class="on"' : ''}>${s}</th>`).join('')}<th>선발</th></tr>
    ${players.map(p => `<tr><td><b>${esc(p.label)}</b></td><td class="dim">${p.pos_type === '다자리형' ? `<b class="rp-acc">여러 자리 ${p.n_pos}</b>` : '한 자리'}</td>
      ${slots.map(s => { const c = p.slots.find(x => x.pos === s);
        if (!c) return '<td></td>';
        const a = 0.12 + 0.68 * (c.starts / mx);
        return `<td title="${esc(p.label)} · ${s} 선발 ${c.starts}경기 · ${c.minutes}분${c.top ? ` · ${rn(c.top)}` : ' · 표본 1경기라 역할은 판정하지 않음'}"
          style="background:color-mix(in srgb,var(--acc) ${Math.round(a * 100)}%,transparent)">${c.starts}</td>`; }).join('')}
      <td class="dim">${p.starts}</td></tr>`).join('')}</table></div>`;

  /* 선수별 표 — 자리마다 한 줄. */
  const conf = c => c === '높음' ? '<span class="badge hi">표본 충분</span>' : c === '중간' ? '<span class="badge mid">표본 보통</span>'
    : c === '낮음' ? '<span class="badge dead">표본 얇음</span>' : '<span class="badge own">자리만 확인</span>';
  const rowOf = (p, s, first, span) => {
    const same = s.top && s.top === s.canon;
    const near = s.top && !same && s.canon_gap != null && s.canon_gap <= rep.decided;
    const verdict = !s.top ? '<span class="dim">판정 안 함(1경기)</span>'
      : same ? '같다' : near ? `사실상 같다 <small class="dim">(차이 ${s.canon_gap.toFixed(3)})</small>`
      : `<b class="rp-acc">다르다</b> <small class="dim">(차이 ${s.canon_gap?.toFixed(3) ?? '—'})</small>`;
    const alts = (s.alts ?? []).length ? s.alts.map(rn).join(' · ') : '<span class="dim">—</span>';
    const bp = s.by_possession;
    const poss = !bp ? '<span class="dim">—</span>' : !bp.differs ? '<span class="dim">같다</span>'
      : `<small>낮을 때(${bp.low_n}) ${rn(bp.low)}<br>높을 때(${bp.high_n}) ${rn(bp.high)}</small>`;
    const mix = (s.role_mix ?? []).map(([r, n]) => `${rOnly(r)} ${n}`).join(' · ');
    return `<tr${first ? ' class="rp-first"' : ''}>
      ${first ? `<td rowspan="${span}"><b>${esc(p.label)}</b><br><small class="dim">${p.pos_type === '다자리형' ? `여러 자리(${p.n_pos})` : '한 자리'}${p.emergency ? ` · 1경기 임시 ${p.emergency}` : ''}</small></td>` : ''}
      <td><b>${s.pos}</b></td><td>${s.starts}<small class="dim"> · ${s.minutes}분</small></td>
      <td>${s.top ? `<b>${rn(s.top)}</b><br><small class="dim">${s.delta > rep.decided ? `뚜렷 · 2순위와 ${s.delta.toFixed(3)}` : `경합 · 2순위 ${rn(s.second)}와 ${s.delta.toFixed(3)}`}</small>` : '<span class="dim">—</span>'}</td>
      <td>${verdict}<br><small class="dim">자리 기본: ${rn(s.canon)}</small></td>
      <td><small>${mix || '<span class="dim">—</span>'}</small>${(s.alts ?? []).length ? `<br><small class="dim">뚜렷했던 다른 역할: ${alts}</small>` : ''}</td>
      <td>${poss}</td>
      <td>${s.rating ?? '—'}</td>
      <td>${miniGrid && s.map25 ? miniGrid(s.map25, 44) : ''}</td>
      <td>${conf(s.confidence)}</td></tr>`;
  };
  const table = `<div class="rp-scroll"><table class="rp-tbl"><tr><th>선수</th><th>자리</th><th>선발</th><th>가장 잘 맞는 역할</th><th>자리 기본 역할과</th>
      <th>경기별로 1순위였던 역할(경기 수)</th><th>점유율에 따라</th><th>평점</th><th>움직인 곳</th><th>표본</th></tr>
    ${players.map(p => { const ss = p.slots.filter(s => !pos || s.pos === pos);
      return ss.map((s, i) => rowOf(p, s, i === 0, ss.length)).join(''); }).join('')}</table></div>`;

  /* 자리별 후보 — 스쿼드를 짤 때 거꾸로 찾는 표. */
  const bySlot = `<table class="rp-tbl"><tr><th>자리</th><th>자리 기본 역할</th><th>세울 수 있는 선수 <small class="dim">(선발 수 · 가장 잘 맞는 역할)</small></th></tr>
    ${slots.filter(s => !pos || s === pos).map(s => `<tr><td><b>${s}</b></td><td>${rn(rep.canon[s])}</td>
      <td>${(rep.by_slot[s] ?? []).map(c => `<span class="rp-cand${c.top ? '' : ' thin'}"><b>${esc(c.label)}</b> ${c.starts}${c.top ? ` · ${rn(c.top)}${c.delta > rep.decided ? '' : ' <i>경합</i>'}` : ' · 임시'}</span>`).join(' ')}</td></tr>`).join('')}</table>`;

  const combos = rep.combos.map(g => `<div class="rp-combo"><h4>${esc(g.title)}</h4><table class="rp-tbl">
      <tr><th>${g.slots.join(' · ')}</th><th>같이 선 경기</th><th>승 · 무 · 패</th></tr>
      ${g.rows.map(r => `<tr><td>${r.players.map(esc).join(' · ')}</td><td>${r.n}</td><td>${r.w} · ${r.d} · ${r.l}</td></tr>`).join('')}</table></div>`).join('');

  return `${tiles}
    <h3 class="rp-h">누가 어느 자리에 섰나 <small class="dim">— 칸의 숫자 = 선발 경기 수 · 진할수록 자주</small></h3>${matrix}
    <h3 class="rp-h">선수별로 맡을 수 있는 자리와 역할</h3>${table}
    <p class="dim" style="font-size:12px;margin:6px 0 0">「가장 잘 맞는 역할」은 그 자리에 선발로 선 경기만 모아 움직인 곳(60%)과 경기 스탯(40%)으로 고른 결과다.
      2순위와 차이가 ${rep.decided} 이하면 <b>경합</b> — 그 자리에서는 두 역할을 오갈 수 있다는 뜻으로 읽는다.
      결과로 본 역할이라 <b>감독이 시킨 것과 같다는 보장은 없다</b>(검토 리포트 2027-01-03).</p>
    <details class="rp-det"${pos ? ' open' : ''}><summary>자리별 후보 — 그 자리에 세울 수 있는 선수</summary>${bySlot}</details>
    <details class="rp-det"><summary>같이 선 조합과 성적 — 수비형 미드 · 2선 · 풀백 · 센터백</summary><div class="rp-combos">${combos}</div>
      <p class="dim" style="font-size:12px">2경기 이상 같이 선발로 선 조합만 적는다. 성적은 상대·일정이 섞여 있어 조합의 우열로 읽지 않는다.</p></details>`;
}
