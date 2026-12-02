{
const $ = (s, el = document) => el.querySelector(s);
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const SITE = 'https://achpr.au.int';
let L = null, MAP = null;
const state = { q: '', f: { ty: new Set(), c: new Set(), s: new Set(), m: new Set(), th: new Set(), tp: new Set(), y: new Set(), l: new Set(), v: new Set(), src: new Set() }, shown: 40, ttab: 'tp', also: false, tsrc: 'all', inv: { k: new Set(), st: new Set(), q: '' } };
const topicsOf = (d) => state.tsrc === 'o' ? (d.tp || []) : state.tsrc === 'f' ? (d.tn || []) : [...(d.tp || []), ...(d.tn || [])];
const statesOf = (d) => state.also ? [...(d.c || []), ...(d.ca || [])] : (d.c || []);
const fmtDate = (d) => { if (!d) return ''; const [y, m, dd] = d.split('-'); return dd ? new Date(Date.UTC(+y, +m - 1, +dd)).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }) : y; };
const num = (n) => n.toLocaleString('en-GB');
const href = (u) => /^https?:/.test(u || '') ? u : SITE + (u || '');
const flag = (a2, cls = 'flag') => a2 ? `<img class="${cls}" src="/flags/${esc(a2)}.svg" alt="" loading="lazy">` : '';
const TODAY = new Date().toISOString().slice(0, 10);
const norm = (s) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');

function docRow(d) {
  const ty = L.types[d.ty];
  const cs = (d.c || []).map((a) => `<a class="cty" href="#c-${a}">${flag(a, 'mini')} ${esc(L.countries[a]?.n || a)}</a>`).join(' ')
    + (state.also ? (d.ca || []).map((a) => `<a class="cty also" href="#c-${a}" title="Also concerns this state">${flag(a, 'mini')} also ${esc(L.countries[a]?.n || a)}</a>`).join(' ') : '');
  const ss = (d.s || []).map((i) => `<a href="#s-${i}">${esc(L.sessions[i].n)}</a>`).join(', ');
  const ms = (d.m || []).map((i) => `<a href="#m-${i}">${esc(L.mechs[i].short || L.mechs[i].n)}</a>`).join(', ');
  const ths = (d.th || []).map((i) => `<a class="tag th" href="#h-${i}">${esc(L.themes[i].n)}</a>`).join('');
  const tps = (state.tsrc !== 'f' ? (d.tp || []).map((i) => `<a class="tag of" href="#t-${i}" title="Tag applied by the Commission">${esc(L.topics[i].n)}</a>`) : []).concat(state.tsrc !== 'o' ? (d.tn || []).map((i) => `<a class="tag nw" href="#t-${i}" title="Topic found in the full text by this index">${esc(L.topics[i].n)}</a>`) : []).join('');
  const pdfs = (d.p || []).slice(0, 4).map(([p, lab]) => `<a class="pdf" href="${esc(href(p))}" target="_blank" rel="noopener">PDF${lab ? ' · ' + esc(lab) : ''}</a>`).join('');
  const page = d.src === 'dl' ? 'Digital Library page' : 'ACHPR page';
  return `<article class="entry"><time>${d.dy != null ? `${d.dy || 'Year unclear'}<small class="dnote">${d.dy ? 'Year from the ' + (d.dyw.startsWith('resolution') ? 'resolution number' : 'session that adopted it') : 'The site date is earlier than the report itself'}. Site date: ${esc(fmtDate(d.d))}</small>` : esc(fmtDate(d.d))}${(d.d || '') > TODAY ? '<small class="dnote up">Upcoming</small>' : ''}</time><div>
  <h4><a href="${esc(href(d.u))}" target="_blank" rel="noopener">${esc(d.t)}</a></h4>
  <div class="meta"><a class="tag ty" href="#y-${d.ty}">${esc(ty.n)}</a>${d.src === 'dl' ? '<span class="tag dl" title="Not on achpr.au.int; published in the ACHPR Digital Library">ACHPR Digital Library</span>' : ''}${d.o ? `<span class="tag oc">${esc(d.o)}</span>` : ''}${cs}${ss ? `<span>${ss}</span>` : ''}${ms ? `<span>${ms}</span>` : ''}</div>
  ${ths || tps ? `<div class="meta" style="margin-top:6px">${ths}${tps}</div>` : ''}
  ${d.ex ? `<p>${esc(d.ex)}</p>` : ''}
  <div class="links">${d.h ? `<a class="pdf view" href="${esc(d.h)}" target="_blank" rel="noopener">View online</a>` : ''}${pdfs}<a href="${esc(href(d.u))}" target="_blank" rel="noopener">${page}</a>${d.dl ? `<a href="https://achpr-library.uwazi.io/en/entity/${esc(d.dl)}" target="_blank" rel="noopener">Digital Library</a>` : ''}</div></div></article>`;
}

function grouped(docs, limitPer = 12, key = 'ty') {
  const g = {};
  docs.forEach((d) => (g[d[key]] ||= []).push(d));
  return Object.entries(g).sort((a, b) => b[1].length - a[1].length).map(([k, arr]) => {
    arr.sort((a, b) => (b.d || '').localeCompare(a.d || ''));
    return `<section><div class="sec-h"><h3>${esc(L.types[k].n)} <span class="note">(${num(arr.length)})</span></h3>${arr.length > limitPer ? `<a href="#" data-more="${k}">Show all in Super search</a>` : ''}</div>${arr.slice(0, limitPer).map(docRow).join('')}</section>`;
  }).join('') || '<div class="empty">No documents in the record for this entry.</div>';
}

function typeBars(docs) {
  const g = {}; docs.forEach((d) => (g[d.ty] = (g[d.ty] || 0) + 1));
  const arr = Object.entries(g).sort((a, b) => b[1] - a[1]); const max = arr[0]?.[1] || 1;
  return `<div class="bars">${arr.map(([k, n]) => `<div class="r"><span>${esc(L.types[k].n)}</span><i style="width:${(n / max) * 100}%"></i><span>${num(n)}</span></div>`).join('')}</div>`;
}

function mapSvg(highlight) {
  const counts = {}; L.docs.forEach((d) => (d.c || []).forEach((a) => (counts[a] = (counts[a] || 0) + 1)));
  const lv = (n) => !n ? 0 : n < 10 ? 1 : n < 30 ? 2 : n < 80 ? 3 : 4;
  const paths = Object.entries(MAP).map(([a2, o]) => `<path d="${o.d}" data-a="${a2}" data-l="${lv(counts[a2])}" class="${o.isl ? 'isl ' : ''}${highlight === a2 ? 'hi keep' : ''}" tabindex="0" role="link" aria-label="${esc(L.countries[a2]?.n || a2)}: ${counts[a2] || 0} documents"></path>`).join('');
  const LBL = { CV: ['below', 'start'], ST: ['left', 'end'], KM: ['above', 'middle'], MU: ['below', 'middle'], SC: ['above', 'middle'] };
  const isl = Object.entries(MAP).filter(([, o]) => o.isl).map(([a2, o]) => { const [x, y] = o.isl; const bx = o.box || [x - 12, y - 12, x + 12, y + 12]; const nm = L.countries[a2]?.n || a2; const short = { ST: 'São Tomé', CV: 'Cabo Verde' }[a2] || nm;
    const [pos, anchor] = LBL[a2] || ['below', 'middle']; const tx = pos === 'left' ? bx[0] - 6 : anchor === 'start' ? bx[0] : x; const ty = pos === 'below' ? bx[3] + 16 : pos === 'left' ? y + 5 : bx[1] - 7;
    const r = Math.max(bx[2] - bx[0], bx[3] - bx[1]) / 2 + 8;
    return `<circle class="hit" cx="${x}" cy="${y}" r="${r}" data-hit="${a2}" aria-hidden="true"></circle><text class="isl-l" x="${tx}" y="${ty}" text-anchor="${anchor}">${esc(short)}</text>`; }).join('');
  const islPaths = paths.split('</path>').filter((p) => / class="isl/.test(p)).map((p) => p + '</path>').join('');
  const mainPaths = paths.split('</path>').filter((p) => p && !/ class="isl/.test(p)).map((p) => p + '</path>').join('');
  return { svg: `<svg viewBox="0 0 800 800" role="group" aria-label="Map of Africa: select a state">${mainPaths}${isl}${islPaths}</svg>`, counts };
}
function wireMap(box, counts) {
  const tip = document.createElement('div'); tip.className = 'tip'; box.appendChild(tip);
  box.querySelectorAll('[data-a]').forEach((p) => {
    const a = p.dataset.a;
    const openState = () => go('c-' + a);
    p.addEventListener('click', openState); p.addEventListener('keydown', (e) => { if (e.key === 'Enter') openState(); });
    p.addEventListener('mousemove', (e) => { const r = box.getBoundingClientRect(); tip.textContent = `${L.countries[a]?.n || a} · ${num(counts[a] || 0)} documents`; tip.style.left = e.clientX - r.left + 'px'; tip.style.top = e.clientY - r.top + 'px'; tip.style.opacity = 1; });
    p.addEventListener('mouseleave', () => (tip.style.opacity = 0));
  });
  box.querySelectorAll('circle.hit').forEach((c) => {
    const p = box.querySelector(`path[data-a="${c.dataset.hit}"]`); if (!p) return;
    c.addEventListener('click', () => p.dispatchEvent(new MouseEvent('click')));
    c.addEventListener('mouseenter', () => p.classList.add('hi'));
    c.addEventListener('mousemove', (e) => p.dispatchEvent(new MouseEvent('mousemove', { clientX: e.clientX, clientY: e.clientY })));
    c.addEventListener('mouseleave', () => { if (!p.classList.contains('keep')) p.classList.remove('hi'); p.dispatchEvent(new MouseEvent('mouseleave')); });
  });
}

function home() {
  const { svg, counts } = mapSvg();
  const latest = [...L.docs].filter((d) => (d.d || '') <= TODAY).sort((a, b) => (b.d || '').localeCompare(a.d || '')).slice(0, 6);
  const tyCount = {}; L.docs.forEach((d) => (tyCount[d.ty] = (tyCount[d.ty] || 0) + 1));
  const miss = (L.inv || []).filter((r) => r[5] === 'Missing').length;
  const topT = L.topics.map((t, i) => [t, i]).filter(([t]) => t.cnt).sort((a, b) => b[0].cnt - a[0].cnt).slice(0, 14);
  const R = STD.recs, MS = STD.ms.slice().sort((x, y) => x[0] - y[0]);
  Object.assign(sstate, { key: 'home', q: '', y: null }); ['a', 'ty', 's', 'std'].forEach((k) => sstate[k].clear());
  const byTh = L.themes.map((t, i) => [t, i, R.filter((r) => r[8].includes(i)).length, MS.filter((m) => m[3].includes(i))]).filter((x) => x[2] >= 10).sort((p, q) => q[2] - p[2]);
  const states = new Set(R.flatMap((r) => r[5])).size;
  return `<section class="band hero"><div class="wrap herogrid">
  <div>
   <div class="eyebrow">African Commission on Human and Peoples' Rights</div>
   <h1>Leading with human rights standards for the continent.</h1>
   <p class="lede">Since 1987 the African Commission has set out, in its own words, what the African Charter asks of states. Here are the ${MS.length} standards it adopted and the ${num(R.length)} recommendations it addressed to governments, the African Union and others, read from the full text of its work.</p>
   <form class="search" id="hs"><input type="search" id="hq" placeholder="Super search: death penalty, Ogiek, internet shutdowns" aria-label="Super search"><button class="ssbtn">Search</button></form>
   <div class="stats"><div class="stat"><b>${MS.length}</b><span>standards adopted</span></div><div class="stat"><b>${num(R.length)}</b><span>recommendations</span></div><div class="stat"><b>${num(states)}</b><span>states addressed by name</span></div><div class="stat"><b>${num(L.docs.length)}</b><span>documents in the record</span></div></div>
  </div>
  <div class="glass mapbox" id="map">${svg}<div class="legend"><span>Fewer</span><i style="background:#2a6a40"></i><i style="background:#3a8f56"></i><i style="background:#5db67a"></i><i style="background:#9be0b0"></i><span>More documents about the state · click one</span></div></div>
  </div></section>
  <section class="band"><div class="wrap">
   <div class="card tlcard"><div class="sec-h" style="margin-top:0"><div><div class="eyebrow dk">Standard setting, ${Math.min(...R.map((r) => r[10]).filter(Boolean))} to today</div><h2 style="margin:0">How the standards grew</h2></div><a href="#standards">All the standards</a></div>
   <p class="note" style="margin-top:0">Bars: recommendations made each year, by kind of document. Line: the running total. Gold markers: the year each guideline, general comment, declaration or set of principles was adopted.</p>
   ${timeline(R, MS, { cum: true })}
   <details class="msd2"><summary>The ${MS.length} standards, year by year</summary>${msList(MS).replace(/<div class="sec-h">.*?<\/div>/, '')}</details></div>
   <div class="sec-h"><h2>Discover the standards by domain</h2><a href="#standards">Standard setting</a></div>
   <div class="grid dom">${byTh.map(([t, i, n, ms]) => `<a class="tile domt" href="#sh-${i}"><div><b>${esc(t.n)}</b><span>${num(n)} recommendations${ms.length ? ` · ${ms.length} standard${ms.length > 1 ? 's' : ''}` : ''}</span>${ms.length ? `<small>${ms.slice(0, 2).map((m) => `${m[0]} ${esc(m[1].length > 46 ? m[1].slice(0, 46) + '…' : m[1])}`).join('<br>')}</small>` : ''}</div></a>`).join('')}</div>
   <div class="stdgrid" style="margin-top:28px"><div class="card"><div class="sec-h" style="margin-top:0"><h3>The texts it relies on most</h3><span class="note">Dots: citations per year. Diamond: year adopted</span></div>${stdRows(R, MS).replace(/<button class="stdr/g, '<div class="stdr').replace(/<\/button>/g, '</div>')}</div>
   <div class="card"><div class="sec-h" style="margin-top:0"><h3>To whom it speaks</h3></div>${(() => { const ac = {}; R.forEach((r) => r[4].forEach((x) => (ac[x] = (ac[x] || 0) + 1))); const named = R.filter((r) => r[5].length).length; const rows = [['A named state', named], ...Object.keys(ac).map((x) => [STD.addr[x], ac[x]]).sort((p, q) => q[1] - p[1])]; const mx = Math.max(...rows.map((r) => r[1])); return `<div class="hb">${rows.map(([n, v]) => `<div><span>${esc(n)}</span><i style="width:${(v / mx) * 100}%"></i><b>${num(v)}</b></div>`).join('')}</div><p class="note">One recommendation can be addressed to several.</p>`; })()}</div></div>
  </div></section>
  <section class="band paper"><div class="wrap">
   <div class="sec-h"><div><div class="eyebrow dk">The documentation</div><h2 style="margin:0">Discover the record behind the standards</h2></div><a href="#explore">Super search</a></div>
   <div class="chips" style="margin-bottom:18px">${Object.entries(tyCount).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([k, n]) => `<a class="chip" href="#y-${k}">${esc(L.types[k].n)} <em>${num(n)}</em></a>`).join('')}</div>
   <div class="sec-h"><h3>Browse by topic</h3><a href="#topics">All topics and themes</a></div>
   <div class="chips">${topT.map(([t, i]) => `<a class="tag ${t.o ? 'of' : 'nw'}" style="font-size:14px;padding:6px 14px" href="#t-${i}">${esc(t.n)} <em style="font-style:normal;font-weight:500">${num(t.cnt)}</em></a>`).join('')}</div>
   <div class="sec-h"><h3>Special mechanisms</h3><a href="#mechanisms">All mechanisms</a></div>
   <div class="grid">${L.mechs.map((m, i) => `<a class="tile" href="#m-${i}"><div><b>${esc(m.n)}</b><span>${num(m.cnt || 0)} documents</span></div></a>`).join('')}</div>
   <div class="sec-h"><h3>Sessions through time</h3><a href="#sessions">All sessions</a></div>
   <div class="timeline">${L.sessions.filter((s) => s.cnt).sort((a, b) => (a.sort || 0) - (b.sort || 0)).map((s) => `<a href="#s-${s.i}" title="${esc(s.n)}: ${s.cnt} documents" style="height:${Math.max(6, Math.min(100, Math.sqrt(s.cnt) * 9))}%"></a>`).join('')}</div>
   <p class="note">Each bar is a session; its height reflects the number of documents linked to it.</p>
  </div></section>
  <section class="band"><div class="wrap">
   <div class="card" style="display:flex;gap:20px;align-items:center;flex-wrap:wrap;justify-content:space-between;background:var(--goldbg);border-color:color-mix(in srgb,var(--gold) 40%,transparent)"><div style="flex:1 1 420px"><h3 style="margin:0 0 6px">What should be here, and is not</h3><p style="margin:0;color:var(--mute)">The activity reports list every communication, mission and state report. ${num(miss)} of the ${num((L.inv || []).length)} items they mention have no document online.</p></div><a class="btn" href="#inventory">Open the inventory</a></div>
   <div class="sec-h"><h2>Latest in the record</h2><a href="#explore">Super search</a></div>${latest.map(docRow).join('')}</div></section>`;
}

function facetCounts(docs, key) {
  const c = {};
  docs.forEach((d) => { valsOf(d, key).forEach((x) => (c[x] = (c[x] || 0) + 1)); });
  return c;
}
const FACETS = [['ty', 'Document type'], ['c', 'State'], ['th', 'Theme'], ['tp', 'Topic'], ['s', 'Session'], ['m', 'Special mechanism'], ['v', 'Hosted in'], ['y', 'Year'], ['l', 'Language'], ['src', 'Source']];
function valsOf(d, k) { if (k === 'src') return [d.src || 'site']; return k === 'ty' ? [String(d.ty)] : k === 'y' ? [d.dy != null ? (d.dy ? String(d.dy) : '') : (d.d || '').slice(0, 4)].filter(Boolean) : k === 'c' ? statesOf(d) : k === 'tp' ? topicsOf(d) : (d[k] || []); }
const label = (k, v) => k === 'ty' ? L.types[v].n : k === 'c' ? L.countries[v]?.n || v : k === 's' ? L.sessions[v].n : k === 'm' ? L.mechs[v].n : k === 'tp' ? L.topics[v].n : k === 'th' ? L.themes[v].n : k === 'l' ? (L.langs[v] || v) : k === 'v' ? (L.countries[v]?.n || v) : k === 'src' ? (v === 'dl' ? 'ACHPR Digital Library' : 'achpr.au.int') : v;
function match(d, skip) {
  for (const [k] of FACETS) {
    if (k === skip) continue; const S = state.f[k]; if (!S.size) continue;
    const v = valsOf(d, k).map(String);
    if (!v.some((x) => S.has(x))) return false;
  }
  if (state.q) { const toks = norm(state.q).split(/\s+/).filter(Boolean); const hay = d._s || (d._s = norm(d.t + ' ' + (d.ex || '') + ' ' + (d.o || ''))); if (!toks.every((t) => hay.includes(t))) return false; }
  return true;
}
function toggles() {
  return `<div class="bar" style="margin:0;gap:14px"><button class="switch" role="switch" aria-checked="${state.also}" data-also><i></i>Also-concerns states</button>
  <div class="seg" role="radiogroup" aria-label="Topic source">${[['all', 'All topics'], ['o', 'Commission tags'], ['f', 'Found in text']].map(([k, n]) => `<button role="radio" aria-checked="${state.tsrc === k}" class="${state.tsrc === k ? 'on' : ''}" data-tsrc="${k}">${n}</button>`).join('')}</div></div>`;
}
const KEY = `<div class="key"><span><span class="tag of">Topic</span> tagged by the Commission</span><span><span class="tag nw">Topic</span> found in the full text by this index</span><span><span class="tag th">Theme</span> broad theme</span></div>`;
function explore() {
  return `<section class="band sshead"><div class="wrap"><div class="eyebrow">Super search</div><h1>Search everything from here.</h1><p class="lede">Every resolution, decision, state report, mission, statement and mechanism report in the record, with filters for state, theme, topic, session, mechanism, year and language.</p></div></section><section class="band"><div class="wrap explore"><aside class="facets" id="facets"></aside><div>
  <form class="search" id="es"><input type="search" id="eq" placeholder="Search titles and summaries: Ogiek, death penalty, internet shutdowns" aria-label="Search everything" value="${esc(state.q)}"><button class="ssbtn">Search</button></form>
  <div class="bar" style="justify-content:space-between"><span class="count" id="cnt"></span><span id="tg"></span></div><div class="bar"><span class="note" id="sel"></span></div><div id="res"></div></div></div></section>`;
}
function renderExplore() {
  const res = L.docs.filter((d) => match(d)).sort((a, b) => (b.d || '').localeCompare(a.d || ''));
  $('#tg').innerHTML = toggles();
  $('#cnt').textContent = `${num(res.length)} ${res.length === 1 ? 'entry' : 'entries'}`;
  const on = FACETS.flatMap(([k]) => [...state.f[k]].map((v) => `<button class="chip on" data-k="${k}" data-v="${esc(v)}">${esc(label(k, v))} ✕</button>`));
  $('#sel').innerHTML = on.length ? on.join(' ') + ' <button class="chip" id="clr">Clear all</button>' : '';
  $('#res').innerHTML = res.slice(0, state.shown).map(docRow).join('') + (res.length > state.shown ? `<button class="more btn ghost" id="more">Show ${Math.min(40, res.length - state.shown)} more</button>` : '') || '<div class="empty">Nothing matches. Try removing a filter.</div>';
  $('#facets').innerHTML = FACETS.map(([k, n]) => {
    const c = facetCounts(L.docs.filter((d) => match(d, k)), k);
    let arr = Object.entries(c);
    arr.sort(k === 'y' ? (a, b) => b[0].localeCompare(a[0]) : (a, b) => b[1] - a[1]);
    if (!arr.length) return '';
    return `<details class="facet" ${state.f[k].size || ['ty', 'c', 'th'].includes(k) ? 'open' : ''}><summary>${n}</summary><div class="opts">${arr.map(([v, cnt]) => `<button class="opt ${state.f[k].has(v) ? 'on' : ''}" aria-pressed="${state.f[k].has(v)}" data-k="${k}" data-v="${esc(v)}"><span>${k === 'c' || k === 'v' ? flag(v, 'mini') + ' ' : ''}${k === 'tp' ? `<i class="dot ${L.topics[v].o ? 'of' : 'nw'}"></i>` : ''}${esc(label(k, v))}</span><em>${num(cnt)}</em></button>`).join('')}</div></details>`;
  }).join('');
}
function bindExplore() {
  renderExplore();
  $('#es').addEventListener('submit', (e) => { e.preventDefault(); state.q = $('#eq').value.trim(); state.shown = 40; renderExplore(); });
  $('#eq').addEventListener('input', () => { state.q = $('#eq').value.trim(); state.shown = 40; renderExplore(); });
  $('#app').addEventListener('click', onExploreClick);
}
function onExploreClick(e) {
  const b = e.target.closest('[data-k]');
  if (b) { const S = state.f[b.dataset.k]; S.has(b.dataset.v) ? S.delete(b.dataset.v) : S.add(b.dataset.v); state.shown = 40; renderExplore(); return; }
  if (e.target.id === 'clr') { FACETS.forEach(([k]) => state.f[k].clear()); state.q = ''; $('#eq').value = ''; renderExplore(); }
  if (e.target.id === 'more') { state.shown += 40; renderExplore(); }
}
function goExplore(k, v, ty) { FACETS.forEach(([x]) => state.f[x].clear()); state.q = ''; if (k) state.f[k].add(String(v)); if (ty != null) state.f.ty.add(String(ty)); state.shown = 40; go('explore'); }

function head(crumb, title, sub, extra = '', fl = '') {
  return `<section class="band pagehead"><div class="wrap">${fl}<div style="flex:1 1 420px"><div class="crumbs">${crumb}</div><h1>${esc(title)}</h1>${sub}${extra}</div></div></section>`;
}
function countryPage(a2) {
  const c = L.countries[a2]; if (!c) return notFound();
  const main = L.docs.filter((d) => (d.c || []).includes(a2)), also = L.docs.filter((d) => (d.ca || []).includes(a2));
  const docs = state.also ? main.concat(also) : main;
  const hosted = L.sessions.filter((s) => s.place === a2);
  const yrs = docs.map((d) => (d.d || '').slice(0, 4)).filter(Boolean).sort();
  const { svg } = mapSvg(a2);
  const kv = `<div class="kv"><div><b>${num(main.length)}</b><span>documents about ${esc(c.n)}</span></div>${also.length ? `<div><b>${num(also.length)}</b><span>where it is a secondary state</span></div>` : ''}${yrs.length ? `<div><b>${yrs[0]}–${yrs.at(-1)}</b><span>span of the record</span></div>` : ''}<div><b>${num(hosted.length)}</b><span>sessions hosted</span></div></div>`;
  return head(`<a href="#countries">States</a>`, c.n, c.full && c.full !== c.n ? `<p>${esc(c.full)}</p>` : '', kv, flag(a2, 'flag big')) +
  `<section class="band"><div class="wrap herogrid"><div>${also.length ? `<div class="card" style="padding:14px 18px"><button class="switch" role="switch" aria-checked="${state.also}" data-also><i></i>Include the ${num(also.length)} ${also.length === 1 ? 'document' : 'documents'} where ${esc(c.n)} is a secondary state</button><p class="note" style="margin:4px 0 0">For example a neighbour hosting refugees, a co-respondent mentioned in a decision, or a state named in another state's case.</p></div>` : ''}<div class="sec-h"><h3>What the record holds</h3><a href="#" data-goc="${a2}">Filter in Super search</a></div>${typeBars(docs)}
  <p class="note" style="margin-top:18px">Source page: <a href="${esc(SITE + (c.u || '/en/states'))}" target="_blank" rel="noopener">${esc(c.n)} on achpr.au.int</a></p></div>
  <div class="card mapbox" style="max-width:460px;justify-self:end;width:100%">${svg}</div></div></section>
  <section class="band" style="padding-top:0"><div class="wrap">${grouped(docs)}</div></section>${hostSection(a2)}`;
}
function hostSection(a2) {
  const c = L.countries[a2];
  const hosted = L.sessions.filter((s) => s.place === a2).sort((a, b) => (a.sort || 0) - (b.sort || 0));
  const hs = new Set(hosted.map((s) => s.i));
  const sessDocs = L.docs.filter((d) => (d.s || []).some((i) => hs.has(i)));
  const vdocs = L.docs.filter((d) => (d.v || []).includes(a2) && !(d.s || []).some((i) => hs.has(i)));
  if (!hosted.length && !vdocs.length) return '';
  const g = {}; vdocs.forEach((d) => (g[d.ty] ||= []).push(d));
  const seat = a2 === 'GM' ? `<p class="lede">Banjul is the seat of the Commission's secretariat. Most of its ordinary sessions, and countless meetings of its mechanisms, have taken place here.</p>` : '';
  return `<section class="band host"><div class="wrap">
  <h2>Hosted in ${esc(c.n)}</h2>${seat}
  <p class="lede" style="margin-top:0">${esc(c.n)} welcomed ${hosted.length ? `${num(hosted.length)} ${hosted.length === 1 ? 'session' : 'sessions'} of the Commission` : ''}${hosted.length && vdocs.length ? ' and ' : ''}${vdocs.length ? `the meetings, workshops and events behind ${num(vdocs.length)} more ${vdocs.length === 1 ? 'document' : 'documents'}` : ''}. This is a record of that hospitality. These documents were adopted or discussed on its soil and are not necessarily about ${esc(c.n)}, so they are kept apart from the list above.</p>
  ${hosted.length ? `<div class="sec-h"><h3>Sessions held here</h3>${sessDocs.length ? `<span class="note">${num(sessDocs.length)} linked documents</span>` : ''}</div><div class="grid">${hosted.map((s) => `<a class="tile" href="#s-${s.i}"><div><b>${esc(s.n)}</b><span>${[s.date, s.where, s.cnt ? num(s.cnt) + ' documents' : ''].filter(Boolean).map(esc).join(' · ')}</span></div></a>`).join('')}</div>` : ''}
  ${vdocs.length ? `<div class="sec-h"><h3>Other meetings and events held here</h3><a href="#" data-gov="${a2}">See them in Super search</a></div>${Object.entries(g).sort((a, b) => b[1].length - a[1].length).map(([k, arr]) => `<details class="grp"><summary>${esc(L.types[k].n)} <span class="note" style="margin-left:8px">${num(arr.length)}</span></summary>${arr.sort((a, b) => (b.d || '').localeCompare(a.d || '')).slice(0, 30).map(docRow).join('')}${arr.length > 30 ? `<p class="note">And ${num(arr.length - 30)} more in Explore.</p>` : ''}</details>`).join('')}` : ''}
  </div></section>`;
}
function sessionPage(i) {
  const s = L.sessions[i]; if (!s) return notFound();
  const docs = L.docs.filter((d) => (d.s || []).includes(+i));
  const sub = [s.date, s.place ? (L.countries[s.place]?.n || s.place) : s.virtual ? 'Held online' : '', s.where].filter(Boolean).map(esc).join(' · ');
  return head(`<a href="#sessions">Sessions</a>`, s.n, sub ? `<p>${sub}</p>` : '', `<div class="kv"><div><b>${num(docs.length)}</b><span>documents linked</span></div></div>`, s.place ? flag(s.place, 'flag big') : '') +
  `<section class="band"><div class="wrap">${s.about ? `<p class="lede">${esc(s.about)}</p>` : ''}<p class="note">Source: <a href="${esc(SITE + s.u)}" target="_blank" rel="noopener">${esc(s.n)} on achpr.au.int</a></p>${grouped(docs)}</div></section>`;
}
function mechPage(i) {
  const m = L.mechs[i]; if (!m) return notFound();
  const docs = L.docs.filter((d) => (d.m || []).includes(+i));
  return head(`<a href="#mechanisms">Special mechanisms</a>`, m.n, '', `<div class="kv"><div><b>${num(docs.length)}</b><span>documents in the record</span></div></div>`) +
  `<section class="band"><div class="wrap herogrid"><div>${m.about ? (m.about.trim() + (/[.!?)"”]$/.test(m.about.trim()) ? '' : '…')).split('\n').map((p) => `<p>${esc(p)}</p>`).join('') : '<p class="note">The Commission\'s site gives no description for this mechanism.</p>'}<p class="note">Source: <a href="${esc(SITE + (m.u || '/en/special-mechanisms'))}" target="_blank" rel="noopener">achpr.au.int</a></p></div><div><div class="sec-h"><h3>Its documents by type</h3></div>${typeBars(docs)}</div></div></section>
  <section class="band" style="padding-top:0"><div class="wrap">${grouped(docs)}</div></section>`;
}
function topicPage(i) {
  const t = L.topics[i]; if (!t) return notFound();
  const docs = L.docs.filter((d) => topicsOf(d).includes(+i));
  const src = t.o && t.f ? 'A topic the Commission uses, extended by this index to documents whose full text deals with it.' : t.o ? 'A topic tag the Commission uses.' : 'A topic found in the full text by this index. The Commission does not use it as a tag.';
  return head(`<a href="#topics">Topics</a>`, t.n, `<p>${src}</p>`, `<div class="kv">${t.o ? `<div><b>${num(t.o)}</b><span>tagged by the Commission</span></div>` : ""}${t.f ? `<div><b>${num(t.f)}</b><span>${t.o ? "added from the full text" : "found in the full text"}</span></div>` : ""}</div>`) + `<section class="band"><div class="wrap"><div class="bar" style="justify-content:space-between">${KEY}${toggles()}</div>${grouped(docs)}</div></section>`;
}
function typePage(k) {
  const t = L.types[k]; if (!t) return notFound();
  const docs = L.docs.filter((d) => d.ty === +k).sort((a, b) => (b.d || '').localeCompare(a.d || ''));
  return head(`<a href="#explore">Super search</a>`, t.n, '', `<div class="kv"><div><b>${num(docs.length)}</b><span>entries</span></div></div>`) + `<section class="band"><div class="wrap"><p><a class="btn" href="#" data-goty="${k}">Filter these in Super search</a></p>${docs.slice(0, 60).map(docRow).join('')}</div></section>`;
}
function countriesPage() {
  const counts = {}; L.docs.forEach((d) => (d.c || []).forEach((a) => (counts[a] = (counts[a] || 0) + 1)));
  const af = Object.keys(MAP).sort((a, b) => L.countries[a].n.localeCompare(L.countries[b].n));
  const { svg, counts: c2 } = mapSvg();
  return head('', 'Member states', `<p>The ${Object.keys(MAP).length} member states of the African Union, with every document in the record that names them. All of them except Morocco are parties to the African Charter.</p>`) +
  `<section class="band"><div class="wrap herogrid"><div class="grid">${af.map((a) => `<a class="tile" href="#c-${a}">${flag(a)}<div><b>${esc(L.countries[a].n)}</b><span>${num(counts[a] || 0)} documents</span></div></a>`).join('')}</div><div class="card mapbox" id="map">${svg}</div></div></section>`;
}
function sessionsPage() {
  const ss = L.sessions.map((s, i) => s).filter((s) => s.cnt || s.date).sort((a, b) => (b.sort || 0) - (a.sort || 0));
  const kinds = ['Ordinary', 'Extraordinary'];
  return head('', 'Sessions', '<p>The Commission meets in ordinary and extraordinary sessions, where it adopts resolutions, decides communications and examines state reports.</p>') +
  `<section class="band"><div class="wrap">${kinds.map((k) => `<div class="sec-h"><h2>${k} sessions</h2></div><div class="grid">${ss.filter((s) => s.kind === k).map((s) => `<a class="tile" href="#s-${s.i}">${s.place ? flag(s.place) : ''}<div><b>${esc(s.n)}</b><span>${[s.date, s.virtual ? 'online' : '', s.cnt ? num(s.cnt) + ' documents' : ''].filter(Boolean).map(esc).join(' · ')}</span></div></a>`).join('')}</div>`).join('')}
  ${ss.filter((s) => !kinds.includes(s.kind)).length ? `<div class="sec-h"><h2>Other</h2></div><div class="grid">${ss.filter((s) => !kinds.includes(s.kind)).map((s) => `<a class="tile" href="#s-${s.i}"><div><b>${esc(s.n)}</b><span>${num(s.cnt || 0)} documents</span></div></a>`).join('')}</div>` : ''}</div></section>`;
}
function mechsPage() {
  return head('', 'Special mechanisms', '<p>Special rapporteurs, working groups and committees established by the Commission to work on specific themes.</p>') +
  `<section class="band"><div class="wrap grid">${L.mechs.map((m, i) => `<a class="tile" href="#m-${i}"><div><b>${esc(m.n)}</b><span>${num(m.cnt || 0)} documents</span></div></a>`).join('')}</div></section>`;
}
function topicsPage() {
  const tab = state.ttab;
  const ths = L.themes.map((t, i) => [t, i]).filter(([t]) => t.cnt).sort((a, b) => b[0].cnt - a[0].cnt);
  const ts = L.topics.map((t, i) => [t, i]).filter(([t]) => state.tsrc === 'o' ? t.o : state.tsrc === 'f' ? t.f : t.cnt).sort((a, b) => b[0].cnt - a[0].cnt);
  const tagged = L.docs.filter((d) => d.th).length;
  const cnt = (t) => state.tsrc === 'o' ? t.o : state.tsrc === 'f' ? t.f : t.cnt;
  const body = tab === 'th'
    ? `<p class="lede">${ths.length} broad themes drawn from the African Charter and the mandates of the special mechanisms, assigned from the full text of each document and page. They cover ${num(tagged)} of ${num(L.docs.length)} entries; one entry can carry several.</p><div class="grid">${ths.map(([t, i]) => `<a class="tile" href="#h-${i}"><div><b>${esc(t.n)}</b><span>${num(t.cnt)} documents</span></div></a>`).join('')}</div>`
    : `<p class="lede">The Commission's own topic tags, without the catch-alls such as "Charter" or "Right", merged with topics this index found by reading every document in full. Gold marks a topic the Commission uses; a dashed green border marks one it does not.</p>
      <div class="bar" style="justify-content:space-between;margin-bottom:18px">${KEY}${toggles()}</div>
      <div class="grid">${ts.map(([t, i]) => `<a class="tile ${t.o ? '' : 'new'}" href="#t-${i}"><div><b><i class="dot ${t.o ? 'of' : 'nw'}" style="width:9px;height:9px;border-radius:50%;display:inline-block;margin-right:8px;${t.o ? 'background:var(--gold)' : 'border:1.5px dashed var(--g2)'}"></i>${esc(t.n)}</b><span>${num(cnt(t))} documents${state.tsrc === 'all' && t.o && t.f ? ` · ${num(t.o)} tagged, ${num(t.f)} found` : ''}</span></div></a>`).join('')}</div>`;
  return head('', 'Topics and themes', '<p>Two ways into the record by subject: precise topics, and broad themes.</p>') +
  `<section class="band"><div class="wrap"><div class="seg" role="tablist" style="margin-bottom:22px"><button class="${tab === 'tp' ? 'on' : ''}" role="tab" aria-selected="${tab === 'tp'}" data-ttab="tp">Topics</button><button class="${tab === 'th' ? 'on' : ''}" role="tab" aria-selected="${tab === 'th'}" data-ttab="th">Themes</button></div>${body}</div></section>`;
}
function themePage(i) {
  const t = L.themes[i]; if (!t) return notFound();
  const docs = L.docs.filter((d) => (d.th || []).includes(+i));
  return head(`<a href="#topics">Topics</a> · Themes`, t.n, '<p>A broad theme assigned by this index from the full text and the special mechanism behind each document.</p>', `<div class="kv"><div><b>${num(docs.length)}</b><span>documents</span></div></div><p style="margin-top:16px"><a class="btn gold" href="#sh-${i}">What the Commission recommended on this theme</a></p>`) + `<section class="band"><div class="wrap">${grouped(docs)}</div></section>`;
}
function aboutPage() {
  return head('', 'About African Standards', '<p>A thank-you to the African Commission, in the form of an index of its work.</p>') +
  `<section class="band"><div class="wrap" style="max-width:820px">
  <p>The African Commission on Human and Peoples' Rights was inaugurated on 2 November 1987 in Addis Ababa and has its secretariat in Banjul, The Gambia. For nearly four decades it has promoted and protected the rights set out in the African Charter: examining state reports, deciding individual communications, sending missions, adopting resolutions and building a body of soft law through its special mechanisms.</p>
  <p>This site gathers what the Commission has published on <a href="https://achpr.au.int/en">achpr.au.int</a> into one register you can search and browse by state, session, special mechanism, topic and type. Titles, dates, summaries and links come from the Commission's site, and every entry points back to the original page or PDF.</p>
  <h3>How it was made</h3>
  <p>The public pages of achpr.au.int were read on ${esc(L.meta.built)}, and so was the text of every document: the page itself and every PDF to its last page, with scanned PDFs put through text recognition. The country, topic and theme tags were set from the page and the opening pages of each PDF, then checked by hand on samples; a test on the full texts changed few tags and made more of them worse than better, so those tags were kept. The <a href="#standards">standard-setting section</a> reads every document to the end. Sessions, special mechanisms and outcomes come from the Commission's own listings.</p>
  <h3>Which states a document concerns</h3>
  <p>The Commission's country tags were checked against the text. A state is listed when the document is about it: it is named in the title, it is the respondent in a communication, or it dominates the text. The country where a session or meeting took place is not counted, so a resolution adopted in Banjul is not filed under The Gambia unless it is about The Gambia. Continental instruments such as the Charter and its protocols carry no country. Cases cited as precedent inside a decision are ignored.</p>
  <p>Where a second state plays a real part, for instance a neighbour that hosts refugees from the main state, it is listed as an "also concerns" state. These are hidden by default and shown with the toggle, in italics.</p>
  <h3>Where a document was discussed</h3>
  <p>The state that hosted a session, meeting or workshop is recorded separately as its venue, read from the "held in" or "meeting at its session in" phrase near the top of the text. Each country page closes with a "Hosted in" section: a tribute to the sessions and meetings held on its soil. Datelines such as "Banjul, The Gambia" at the head of a press release do not count as a venue.</p>
  <h3>The ACHPR Digital Library</h3>
  <p>The Commission also publishes a curated <a href="https://achpr-library.uwazi.io/" target="_blank" rel="noopener">Digital Library</a>, built on Uwazi with HURIDOCS. Its ${num((L.meta.dl || {}).total || 1132)} entries were compared one by one with this record. ${num(L.docs.filter((d) => d.src === 'dl').length)} documents that are not on achpr.au.int were added from it, marked with a blue "ACHPR Digital Library" tag, and many existing entries gained a PDF, a session or an outcome from it.</p>
  <h3>Topics and themes</h3>
  <p>Topics merge two sources. Gold topics are tags the Commission uses, kept as published, minus catch-alls such as "Charter", "Right" or "Announcements" that apply to almost everything. Topics with a dashed green border were found by this index in the full text, such as COVID-19, internet shutdowns, child marriage or the Tigray conflict. A toggle shows one source or both. Themes are a broader layer of ${L.themes.length} subjects drawn from the Charter and the mechanisms' mandates.</p>
  <h3>How the data was checked</h3>
  <p>Every recommendation in the standard-setting section was checked by script against the full text of its source document: each one appears there word for word, apart from repaired line breaks and broken ligatures in a few badly converted PDFs. Duplicates that appear in more than one document are shown once. A recommendation that cites a text which did not yet exist was traced back to its document's date; where the date on achpr.au.int was wrong (for example a 2018 concluding observation dated 1998), the year was taken from the resolution number or the session that adopted it, and the entry says so next to the site's own date. The adoption year of each of the ${STD.ms.length} standards was checked in the documents themselves; ${STD.ms.filter((m) => !m[6]).length} of them show the year given on achpr.au.int because no document states it. Session dates were checked against how the documents cite them, and two were corrected. Country tags were checked against the text of every document.</p>
  <h3>Who made this</h3>
  <p>Daniel D'Esposito made this site in November 2026, in support of the African Commission. He's happy to hand it over to the ACHPR at any time, with its data and full source code. Until then it's in the public domain: the code is under the Unlicense and the data under CC0, so anyone may reuse it for any purpose. The source is on <a href="https://github.com/funkyfreedom/africanstandards">GitHub</a>, and the full text of every document behind it is in a second public repository, <a href="https://github.com/funkyfreedom/achpr-sources">achpr-sources</a>, also in the public domain (CC0). Corrections and questions: <a href="/contact/">contact page</a>.</p>
  <h3>Inventory</h3>
  <p>The <a href="#inventory">inventory</a> compares what the activity reports say the Commission did with what is published online, and can be downloaded as a spreadsheet.</p>
  <h3>What is in the record</h3>${typeBars(L.docs)}
  <p class="note">The reading was done by software and checked by hand on a sample; some tags will be wrong. Corrections are welcome. The authoritative version of every document is the one on the Commission's site.</p></div></section>`;
}
function gapsPage() {
  const g = L.gaps || []; const nodes = g.filter((u) => u.includes('/node/')), terms = g.filter((u) => !u.includes('/node/'));
  const list = (arr) => `<div class="chips">${arr.map((u) => `<a class="chip" href="${esc(SITE + u)}" target="_blank" rel="noopener">${esc(u.replace('/en/', ''))}</a>`).join('')}</div>`;
  return head('<a href="#about">About</a>', 'Gaps in the crawl', `<p>${num(g.length)} addresses on achpr.au.int could not be read when this index was built, even after several retries.</p>`) +
  `<section class="band"><div class="wrap" style="max-width:900px"><p>The crawler visited every numbered page of the Commission's site. The addresses below returned an error instead of a page. Most are probably numbers that were deleted or never published, but this has not been checked one by one, so some documents may be missing from the record.</p>
  <div class="sec-h"><h3>Document pages <span class="note">(${num(nodes.length)})</span></h3></div>${list(nodes)}
  <div class="sec-h"><h3>Taxonomy pages <span class="note">(${num(terms.length)})</span></h3></div>${list(terms)}
  <p>A second attempt to read these addresses was made on ${esc(L.meta.built)}, but achpr.au.int now turns away automated visitors, so it could not be completed. ${num(L.docs.filter((d) => d.src === 'dl' && L.types[d.ty].n === 'Decisions on Communications').length)} decisions on communications that are not on the site were found in the Commission's own Digital Library instead, and are now in the record.</p>
  <p class="note" style="margin-top:20px">Also left out on purpose: videos, photos, commissioner profiles and the NGO and NHRI directories.</p></div></section>`;
}
const INV_ST = { 'Missing': 'miss', 'In the ACHPR Digital Library': 'dlk', 'In the library': 'ok', 'Only a press release or statement': 'part', 'No decision text expected': 'na' };
function invRows() {
  const I = state.inv, toks = norm(I.q).split(/\s+/).filter(Boolean);
  return (L.inv || []).filter((r) => (!I.k.size || I.k.has(r[0])) && (!I.st.size || I.st.has(r[5])) && (!toks.length || toks.every((t) => norm(r.slice(0, 4).join(' ') + ' ' + (L.countries[r[8]]?.n || '')).includes(t))));
}
function inventoryPage() {
  const all = L.inv || [], kinds = [...new Set(all.map((r) => r[0]))], sts = Object.keys(INV_ST);
  const by = {}; all.forEach((r) => { (by[r[0]] ||= {}); by[r[0]][r[5]] = (by[r[0]][r[5]] || 0) + 1; });
  const miss = all.filter((r) => r[5] === 'Missing').length;
  return head('<a href="#about">About</a>', 'Inventory of missing documents', `<p>The Commission's activity reports to the African Union list every communication it decided, every mission it undertook and every state report it examined. This page checks that list against what is actually published on achpr.au.int and in the Commission's Digital Library.</p>`,
    `<div class="kv"><div><b>${num(all.length)}</b><span>items in the inventory</span></div><div><b>${num(miss)}</b><span>with no document online</span></div></div>`) +
  `<section class="band"><div class="wrap">
  <div class="sumgrid">${kinds.map((k) => `<div class="sum"><h4>${esc(k)}s</h4>${sts.filter((s) => by[k][s]).map((s) => `<div><span class="st ${INV_ST[s]}">${esc(s)}</span><b>${num(by[k][s])}</b></div>`).join('')}</div>`).join('')}</div>
  <div class="card" style="margin:8px 0 22px;padding:16px 20px"><p style="margin:0 0 6px"><b>How to read it.</b> "Missing" means the activity report names the item but no matching decision, report or resolution could be found on the Commission's site or in the <a href="https://achpr-library.uwazi.io/" target="_blank" rel="noopener">ACHPR Digital Library</a>. "In the ACHPR Digital Library" means it is not on achpr.au.int but the Commission's Digital Library, built with HURIDOCS, holds it; those rows link there. Some may sit under a different title, or be published only inside an activity report. Each row links to the activity reports that mention it, so it can be checked.</p>
  <p class="note" style="margin:0">The reports from 2009 onwards were read most closely; older reports list items less consistently. Resolutions are checked against the numbered series (1 to ${Math.max(...L.docs.filter((d) => L.types[d.ty].n === 'Adopted Resolutions').flatMap((d) => [...d.t.matchAll(/Res\.?\s*(\d{1,3})/gi)].map((m) => +m[1])))}). The outcome shown for communications is the heading the item appears under in the report.</p></div>
  <div class="bar" style="justify-content:space-between"><div class="chips" id="ik">${kinds.map((k) => `<button class="chip ${state.inv.k.has(k) ? 'on' : ''}" data-ik="${esc(k)}">${esc(k)}s</button>`).join('')}</div>
  <div class="bar" style="margin:0"><button class="btn gold" id="icsv">Download this list (CSV)</button><button class="btn ghost" id="icsvall">Full inventory (CSV)</button></div></div>
  <div class="bar"><div class="chips">${sts.map((s) => `<button class="chip ${state.inv.st.has(s) ? 'on' : ''}" data-ist="${esc(s)}">${esc(s)}</button>`).join('')}</div></div>
  <form class="search" id="isf" style="max-width:640px"><input type="search" id="iq" placeholder="Filter by number, name or state" aria-label="Filter the inventory" value="${esc(state.inv.q)}"></form>
  <div class="bar"><span class="count" id="icnt"></span></div><div class="inv" id="ires"></div></div></section>`;
}
function renderInv() {
  const rows = invRows();
  $('#icnt').textContent = `${num(rows.length)} ${rows.length === 1 ? 'item' : 'items'}`;
  $('#ires').innerHTML = rows.slice(0, 300).map(([k, ref, t, det, yr, st, u, src, c]) => `<div class="invr"><div><span class="ref">${esc(ref || '')}</span><div class="k">${esc(k)}${yr ? ' · ' + yr : ''}</div></div>
    <div>${c ? `<a href="#c-${esc(c)}" title="${esc(L.countries[c]?.n || c)}">${flag(c)}</a>` : ''}</div>
    <div><b>${u ? `<a href="${esc(href(u))}" target="_blank" rel="noopener">${esc(t)}</a>` : esc(t)}</b>${det && det !== t ? `<div class="note">${esc(det.length > 220 ? det.slice(0, 220) + '…' : det)}</div>` : ''}
    ${src.length ? `<div class="links">${src.slice(0, 3).map((p) => `<a href="${esc(SITE + p)}" target="_blank" rel="noopener">${esc((p.match(/(\d+(?:st|nd|rd|th)[^/]*?)activity-report/) || [])[1]?.replace(/-/g, ' ').replace(/\s+$/, '') || 'Activity report')} activity report</a>`).join('')}</div>` : ''}</div>
    <span class="st ${INV_ST[st] || 'na'}">${esc(st)}</span></div>`).join('') + (rows.length > 300 ? `<p class="note">Showing the first 300. Download the CSV for all ${num(rows.length)}.</p>` : '') || '<div class="empty">Nothing matches.</div>';
}
let DL = null; try { window.claude?.use?.('downloads').then((d) => (DL = d)).catch(() => {}); } catch (e) {}
async function saveFile(filename, text) {
  if (DL) { try { await DL.save({ filename, data: text }); return; } catch (e) { if (e && /declin|cancel/i.test(String(e.code || e.message))) return; } }
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: 'text/csv' })); a.download = filename; document.body.appendChild(a); a.click(); a.remove();
}
function invCsv(all) {
  const q = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const lines = [['Kind', 'Reference', 'Title or subject', 'Listed under', 'Year in activity report', 'Status', 'State', 'Link in the library', 'Activity reports'].map(q).join(',')]
    .concat((all ? (L.inv || []) : invRows()).map(([k, ref, t, det, yr, st, u, src, c]) => [k, ref, t, det, yr, st, L.countries[c]?.n || c || '', u ? href(u) : '', src.map((p) => SITE + p).join(' ; ')].map(q).join(',')));
  saveFile(all ? 'achpr-inventory-full.csv' : 'achpr-inventory-filtered.csv', '\ufeff' + lines.join('\r\n'));
}
function bindInv() {
  renderInv();
  $('#iq').addEventListener('input', () => { state.inv.q = $('#iq').value; renderInv(); });
  $('#isf').addEventListener('submit', (e) => e.preventDefault());
  $('#icsv').addEventListener('click', () => invCsv(false)); $('#icsvall').addEventListener('click', () => invCsv(true));
  $('#app').querySelectorAll('[data-ik],[data-ist]').forEach((b) => b.addEventListener('click', () => { const S = b.dataset.ik ? state.inv.k : state.inv.st, v = b.dataset.ik || b.dataset.ist; S.has(v) ? S.delete(v) : S.add(v); b.classList.toggle('on', S.has(v)); renderInv(); }));
}
// ---------------- Standard setting ----------------
const SG = [['Resolutions', ['Adopted Resolutions'], '#0e6a31'], ['Concluding observations', ['Concluding Observations'], '#e0ae2a'], ['Decisions on communications', ['Decisions on Communications'], '#36a05f'], ['Missions', ['Mission Reports'], '#9a700a'], ['Mechanisms and soft law', ['Special Mechanisms Reports', 'Soft Law', 'Study', 'Intersession Activity Reports', 'Working Documents', 'Reports', 'Publications'], '#7cc095'], ['Press releases and statements', ['Press Releases', 'Statements'], '#b7c9bb']];
let SGI = null;
const sstate = { key: '', a: new Set(), ty: new Set(), s: new Set(), std: new Set(), y: null, q: '', shown: 30 };
function needStd() {
  if (window.STD) return true;
  if (!document.getElementById('stdjs')) { const sc = document.createElement('script'); sc.id = 'stdjs'; sc.src = '/standards.js'; sc.onload = () => route(); sc.onerror = () => { $('#app').innerHTML = '<section class="band"><div class="wrap empty">The standard-setting data could not be loaded.</div></section>'; }; document.head.appendChild(sc); }
  return false;
}
const stdLoading = () => `<section class="band"><div class="wrap empty">Opening the recommendations…</div></section>`;
function sgOf(ti) { if (!SGI) { SGI = {}; SG.forEach(([, ts], g) => ts.forEach((t) => (SGI[STD.types.indexOf(t)] = g))); } return SGI[ti] ?? 4; }
function shortStd(n) { return n.replace(/\s*\((?:[^()]|\([^)]*\))*\)\s*$/, '') || n; }
function recsFor(kind, i) { return STD.recs.filter((r) => kind === 'th' ? r[8].includes(+i) : kind === 'tp' ? r[9].includes(+i) : true); }
function msFor(kind, i) {
  if (kind === 'all') return STD.ms;
  if (kind === 'th') return STD.ms.filter((m) => m[3].includes(+i));
  const n = norm(L.topics[i]?.n || ''); return STD.ms.filter((m) => n && norm(m[1] + ' ' + L.docs[m[2]].t).includes(n));
}
function applyF(R) {
  const S = sstate, toks = norm(S.q).split(/\s+/).filter(Boolean);
  return R.filter((r) => (!S.a.size || r[4].some((a) => S.a.has(a)) || (S.a.has(-1) && r[5].length)) && (!S.ty.size || S.ty.has(sgOf(r[3]))) && (!S.s.size || r[5].some((c) => S.s.has(c))) && (!S.std.size || r[6].some((x) => S.std.has(x))) && (S.y == null || r[10] === S.y) && (!toks.length || toks.every((t) => norm(r[1] + ' ' + r[2] + ' ' + L.docs[r[0]].t).includes(t))));
}
function timeline(R, MS, opts = {}) {
  const ys = R.map((r) => r[10]).filter(Boolean); const y0 = 1988, y1 = Math.max(2026, ...ys);
  const n = y1 - y0 + 1, W = 1000, padL = 34, padR = 8, cw = (W - padL - padR) / n, H = 190, top = 46, base = top + H;
  const by = {}; R.forEach((r) => { if (!r[10]) return; (by[r[10]] ||= Array(SG.length).fill(0))[sgOf(r[3])]++; });
  const max = Math.max(1, ...Object.values(by).map((a) => a.reduce((x, y) => x + y, 0)));
  const step = max > 400 ? 200 : max > 200 ? 100 : max > 80 ? 40 : max > 40 ? 20 : max > 16 ? 10 : 5;
  const x = (y) => padL + (y - y0) * cw;
  let g = '';
  for (let v = step; v <= max; v += step) { const yy = base - (v / max) * H; g += `<line x1="${padL}" x2="${W - padR}" y1="${yy}" y2="${yy}" class="gl"/><text x="${padL - 6}" y="${yy + 4}" class="ax" text-anchor="end">${v}</text>`; }
  for (let y = y0; y <= y1; y++) {
    const a = by[y]; if (a) { let acc = 0; a.forEach((v, gi) => { if (!v) return; const h = (v / max) * H; g += `<rect x="${x(y) + 1.5}" y="${base - acc - h}" width="${cw - 3}" height="${h}" fill="${SG[gi][2]}" rx="1.5"><title>${y}: ${v} ${SG[gi][0].toLowerCase()}</title></rect>`; acc += h; });
      g += `<rect x="${x(y)}" y="${top}" width="${cw}" height="${H}" fill="transparent" class="yhit${sstate.y === y ? ' on' : ''}" data-sy="${y}"><title>${y}: ${a.reduce((p, q) => p + q, 0)} recommendations. Click to show only this year.</title></rect>`; }
    if ((y - y0) % (n > 30 ? 4 : 2) === 0 || y === y1) g += `<text x="${x(y) + cw / 2}" y="${base + 16}" class="ax" text-anchor="middle">${y}</text>`;
  }
  if (sstate.y) g += `<rect x="${x(sstate.y)}" y="${top}" width="${cw}" height="${H}" class="ysel"/>`;
  if (opts.cum) { let acc = 0; const tot = Object.values(by).reduce((p, a) => p + a.reduce((u, v) => u + v, 0), 0) || 1; const pts = []; for (let y = y0; y <= y1; y++) { acc += (by[y] || []).reduce((u, v) => u + v, 0); pts.push(`${x(y) + cw / 2},${base - (acc / tot) * H}`); }
    g += `<polyline points="${pts.join(' ')}" class="cum"/><text x="${W - padR - 4}" y="${top - 6}" class="cuml" text-anchor="end">running total: ${num(tot)}</text>`; }
  const lanes = {}; MS.forEach((m, j) => { const k = m[0]; lanes[k] = (lanes[k] || 0) + 1; const lv = lanes[k] - 1; const cx = x(m[0]) + cw / 2, cy = 30 - lv * 0;
    g += `<line x1="${cx}" x2="${cx}" y1="${cy}" y2="${base}" class="msl"/><g class="msd" data-ms="${j}"><rect x="${cx - 7}" y="${cy - 7 - lv * 16}" width="14" height="14" transform="rotate(45 ${cx} ${cy - lv * 16})"/><text x="${cx}" y="${cy + 4 - lv * 16}" text-anchor="middle">${j + 1}</text><title>${m[0]}: ${esc(m[1])}</title></g>`; });
  const maxLane = Math.max(1, ...Object.values(lanes));
  const vbTop = -Math.max(0, (maxLane - 1) * 16);
  const yrs = Object.keys(by).map(Number).sort((p, q) => p - q);
  const table = `<details class="tlt"><summary>Show the figures as a table</summary><div class="tblw"><table><caption class="sr">Recommendations per year by kind of document</caption><thead><tr><th scope="col">Year</th>${SG.map(([n]) => `<th scope="col">${n}</th>`).join('')}<th scope="col">Total</th><th scope="col">Standards adopted</th></tr></thead><tbody>${yrs.map((y) => `<tr><th scope="row">${y}</th>${by[y].map((v) => `<td>${v || ''}</td>`).join('')}<td><b>${by[y].reduce((p, q) => p + q, 0)}</b></td><td>${MS.filter((m) => m[0] === y).map((m) => esc(m[1])).join('; ')}</td></tr>`).join('')}</tbody></table></div></details>`;
  return `<div class="tlwrap" tabindex="0" role="region" aria-label="Timeline of recommendations, scrolls sideways on small screens"><svg class="tl" viewBox="0 ${vbTop} ${W} ${base + 26 - vbTop}" role="img" aria-label="Chart: recommendations per year from ${y0} to ${y1}, with gold markers for the ${MS.length} standards adopted. The figures are in the table below the chart.">${g}</svg></div><p class="note swipe" aria-hidden="true">Swipe the chart sideways to see every year.</p>
  <div class="legend">${SG.map(([n, , c], gi) => `<button class="lg ${sstate.ty.has(gi) ? 'on' : ''}" data-sty="${gi}"><i style="background:${c}"></i>${n}</button>`).join('')}<span class="lg"><i class="dia"></i>Standard adopted</span></div>${table}`;
}
function stdRows(R, MS) {
  const c = {}, first = {}, per = {};
  R.forEach((r) => r[6].forEach((s) => { c[s] = (c[s] || 0) + 1; if (r[10]) { first[s] = Math.min(first[s] || 9999, r[10]); ((per[s] ||= {})[r[10]] = (per[s][r[10]] || 0) + 1); } }));
  const rows = Object.keys(c).map(Number).sort((a, b) => c[b] - c[a]).slice(0, 14);
  if (!rows.length) return '<p class="note">No recommendation in this set names a treaty or soft-law text.</p>';
  const y0 = 1988, y1 = 2026, W = 300;
  const adopt = {}; STD.ms.forEach((m) => m[4].forEach((s) => (adopt[s] = Math.min(adopt[s] || 9999, m[0]))));
  return `<div class="stdt">${rows.map((s) => { const p = per[s] || {}; const mx = Math.max(1, ...Object.values(p));
    const ticks = Object.entries(p).map(([y, v]) => `<circle cx="${((y - y0) / (y1 - y0)) * (W - 8) + 4}" cy="11" r="${1.6 + 4.4 * Math.sqrt(v / mx)}"/>`).join('');
    const ad = adopt[s] ? `<rect class="ad" x="${((adopt[s] - y0) / (y1 - y0)) * (W - 8) + 1}" y="4" width="6" height="6" transform="rotate(45 ${((adopt[s] - y0) / (y1 - y0)) * (W - 8) + 4} 7)"/>` : '';
    return `<button class="stdr ${sstate.std.has(s) ? 'on' : ''}" data-sstd="${s}"><span class="nm">${esc(shortStd(STD.std[s]))}</span><span class="ct">${num(c[s])}</span><span class="fy">${first[s] ? 'first cited ' + first[s] : ''}</span><svg viewBox="0 0 ${W} 22" class="strip">${ad}${ticks}</svg></button>`; }).join('')}
    <div class="stdr axisrow"><span></span><span></span><span></span><span class="axl"><span>1988</span><span>2007</span><span>2026</span></span></div></div>`;
}
function chipsBlock(R) {
  const ac = {}, sc = {}; R.forEach((r) => { r[4].forEach((a) => (ac[a] = (ac[a] || 0) + 1)); r[5].forEach((c) => (sc[c] = (sc[c] || 0) + 1)); });
  const named = R.filter((r) => r[5].length).length;
  const A = Object.keys(ac).map(Number).sort((a, b) => ac[b] - ac[a]);
  const C = Object.keys(sc).sort((a, b) => sc[b] - sc[a]).slice(0, 24);
  if (!A.length && !named) return `<div class="sec-h" style="margin-top:0"><h3>To whom</h3></div><p class="note">The text of these recommendations does not name who they are addressed to.</p>`;
  return `<div class="sec-h" style="margin-top:0"><h3>To whom</h3><span class="note">One recommendation can be addressed to several</span></div>
  <div class="chips">${named ? `<button class="chip ${sstate.a.has(-1) ? 'on' : ''}" data-sa="-1">A named state <em>${num(named)}</em></button>` : ''}${A.map((a) => `<button class="chip ${sstate.a.has(a) ? 'on' : ''}" data-sa="${a}">${esc(STD.addr[a])} <em>${num(ac[a])}</em></button>`).join('')}</div>
  ${C.length ? `<div class="sec-h"><h3>States named most often</h3></div><div class="chips">${C.map((c) => `<button class="chip ${sstate.s.has(c) ? 'on' : ''}" data-ss="${c}">${flag(c, 'mini')} ${esc(L.countries[c]?.n || c)} <em>${num(sc[c])}</em></button>`).join('')}</div>` : ''}`;
}
function recItem(r) {
  const d = L.docs[r[0]];
  const st = r[5].map((c) => `<a class="cty" href="#c-${c}">${flag(c, 'mini')} ${esc(L.countries[c]?.n || c)}</a>`).join(' ');
  const ad = r[4].map((a) => `<span class="tag ad">${esc(STD.addr[a])}</span>`).join('');
  const sd = r[6].map((s) => `<span class="tag sd">${esc(shortStd(STD.std[s]))}</span>`).join('') + (r[7].length ? `<span class="tag sd">Charter art. ${r[7].slice(0, 6).join(', ')}</span>` : '');
  const t = r[1].replace(/ … /, ' … ');
  const parts = t.split(' … ');
  const body = parts.length > 1 ? `<span class="lead">${esc(parts[0])}</span> ${esc(parts.slice(1).join(' … '))}` : esc(t);
  return `<article class="rec"><div class="rmeta"><span class="sw" style="background:${SG[sgOf(r[3])][2]}"></span>${esc(STD.types[r[3]])}${r[10] ? ' · ' + r[10] : ''}${r[2] ? ' · ' + esc(r[2]) : ''}</div>
  <p>${body}</p><div class="rtags">${st}${ad}${sd}</div>
  <a class="src" href="${esc(href(d.u))}" target="_blank" rel="noopener">${esc(d.t.length > 150 ? d.t.slice(0, 150) + '…' : d.t)}</a></article>`;
}
function msList(MS) {
  if (!MS.length) return '';
  return `<div class="sec-h"><h3>Standards adopted</h3><span class="note">The numbers match the gold markers on the timeline</span></div>${MS.some((m) => !m[6]) ? '<p class="note" style="margin:-6px 0 10px">* Year as published on achpr.au.int: no document in the record states when it was adopted.</p>' : ''}<ol class="msl2">${MS.map((m, j) => `<li><span class="n">${j + 1}</span><span class="y">${m[0]}${m[6] ? '' : '<sup title="Year as published on achpr.au.int; no document states the adoption year">*</sup>'}</span><a href="${esc(href(L.docs[m[2]].u))}" target="_blank" rel="noopener">${esc(m[1])}</a></li>`).join('')}</ol>`;
}
function stdPage(kind, i) {
  if (!needStd()) return stdLoading();
  const key = kind + i; if (sstate.key !== key) { Object.assign(sstate, { key, q: '', y: null, shown: 30 }); ['a', 'ty', 's', 'std'].forEach((k) => sstate[k].clear()); }
  const name = kind === 'th' ? L.themes[i]?.n : L.topics[i]?.n; if (!name) return notFound();
  const R = recsFor(kind, i), MS = msFor(kind, i).slice().sort((a, b) => a[0] - b[0]);
  const docs = new Set(R.map((r) => r[0])).size, ys = R.map((r) => r[10]).filter(Boolean);
  const crumb = `<a href="#standards">Standard setting</a>${kind === 'tp' ? ' · Topics' : ''}`;
  const sub = `<p>What the Commission has recommended on ${esc(name.toLowerCase().startsWith('the ') ? name : name.charAt(0).toLowerCase() + name.slice(1))}, to whom, and on the basis of which texts, read from the full text of its resolutions, concluding observations, decisions, mission and mechanism reports and soft law.</p>`;
  const kv = `<div class="kv"><div><b>${num(R.length)}</b><span>recommendations</span></div><div><b>${num(docs)}</b><span>documents</span></div><div><b>${MS.length}</b><span>standards adopted</span></div>${ys.length ? `<div><b>${Math.min(...ys)}</b><span>earliest</span></div>` : ''}</div>`;
  return head(crumb, name, sub, kv) + `<section class="band"><div class="wrap">
  <div class="card tlcard"><div class="sec-h" style="margin-top:0"><h2>How the standard took shape</h2><span class="note">Bars: recommendations per year, by kind of document. Gold markers: the year the Commission adopted a guideline, general comment, declaration or set of principles on this subject.</span></div><div id="stl">${timeline(applyF(R), MS)}${msList(MS)}</div></div>
  <div class="stdgrid"><div class="card"><div class="sec-h" style="margin-top:0"><h3>Texts the recommendations rely on</h3><span class="note">Dots: citations per year. Diamond: year of adoption</span></div><div id="sst">${stdRows(applyF(R), MS)}</div></div>
  <div class="card" id="sch">${chipsBlock(R)}</div></div>
  <div class="sec-h"><h2>The recommendations</h2>${kind === 'th' ? `<a class="btn ghost" href="#h-${i}">All documents on this theme</a>` : `<a class="btn ghost" href="#t-${i}">All documents on this topic</a>`}</div>
  <form class="search" id="ssf" style="max-width:640px"><input type="search" id="ssq" placeholder="Search these recommendations" aria-label="Search these recommendations" value="${esc(sstate.q)}"></form>
  <div class="bar"><span class="count" id="scnt"></span><button class="btn ghost" id="sclr" hidden>Clear filters</button><button class="btn gold" id="scsv">Download (CSV)</button></div>
  <div id="sres"></div></div></section>`;
}
function renderStd() {
  const [, kind, i] = ('#' + curKey()).match(/^#s([hp])-(\d+)$/) || []; if (!kind) return;
  const K = kind === 'h' ? 'th' : 'tp'; const R = recsFor(K, i), F = applyF(R), MS = msFor(K, i).slice().sort((a, b) => a[0] - b[0]);
  $('#stl').innerHTML = timeline(F, MS) + msList(MS); document.querySelectorAll('.tlwrap').forEach((w) => (w.scrollLeft = w.scrollWidth)); $('#sst').innerHTML = stdRows(F, MS);
  const S = sstate, any = S.a.size || S.ty.size || S.s.size || S.std.size || S.y != null || S.q;
  $('#sclr').hidden = !any;
  $('#scnt').textContent = `${num(F.length)} ${F.length === 1 ? 'recommendation' : 'recommendations'}${any ? ' match the filters' : ''}${S.y ? ' in ' + S.y : ''}`;
  const sorted = F.slice().sort((a, b) => (b[10] || 0) - (a[10] || 0));
  $('#sres').innerHTML = (sorted.slice(0, S.shown).map(recItem).join('') || '<div class="empty">Nothing matches.</div>') + (sorted.length > S.shown ? `<p style="text-align:center"><button class="btn ghost" id="smore">Show ${Math.min(30, sorted.length - S.shown)} more</button></p>` : '');
  const mo = $('#smore'); if (mo) mo.addEventListener('click', () => { S.shown += 30; renderStd(); });
  $('#app').querySelectorAll('[data-sa],[data-ss]').forEach((b) => { const on = b.dataset.sa != null ? S.a.has(+b.dataset.sa) : S.s.has(b.dataset.ss); b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); });
  $('#app').querySelectorAll('[data-sty],[data-sstd]').forEach((b) => b.setAttribute('aria-pressed', String(b.classList.contains('on'))));
}
function bindStd() {
  if (!window.STD || !$('#sres')) return;
  renderStd();
  $('#ssq').addEventListener('input', () => { sstate.q = $('#ssq').value; sstate.shown = 30; renderStd(); });
  $('#ssf').addEventListener('submit', (e) => e.preventDefault());
  $('#sclr').addEventListener('click', () => { ['a', 'ty', 's', 'std'].forEach((k) => sstate[k].clear()); sstate.y = null; sstate.q = ''; $('#ssq').value = ''; renderStd(); });
  $('#scsv').addEventListener('click', () => {
    const [, kind, i] = ('#' + curKey()).match(/^#s([hp])-(\d+)$/); const F = applyF(recsFor(kind === 'h' ? 'th' : 'tp', i));
    const q = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const lines = [['Year', 'Kind of document', 'Recommendation', 'Heading', 'Addressed to', 'States named', 'Texts cited', 'Charter articles', 'Document', 'Link'].map(q).join(',')].concat(F.map((r) => [r[10] || '', STD.types[r[3]], r[1], r[2], r[4].map((a) => STD.addr[a]).join('; '), r[5].map((c) => L.countries[c]?.n || c).join('; '), r[6].map((s) => STD.std[s]).join('; '), r[7].join(', '), L.docs[r[0]].t, href(L.docs[r[0]].u)].map(q).join(',')));
    saveFile('achpr-recommendations-' + norm(kind === 'h' ? L.themes[i].n : L.topics[i].n).replace(/\W+/g, '-') + '.csv', '﻿' + lines.join('\r\n'));
  });
  $('#app').addEventListener('click', stdClick);
}
function stdClick(e) {
  const b = e.target.closest('[data-sa],[data-ss],[data-sty],[data-sstd],[data-sy]'); if (!b) return; e.preventDefault();
  const S = sstate, tg = (set, v) => (set.has(v) ? set.delete(v) : set.add(v));
  if (b.dataset.sa != null) tg(S.a, +b.dataset.sa); else if (b.dataset.ss) tg(S.s, b.dataset.ss); else if (b.dataset.sty != null) tg(S.ty, +b.dataset.sty); else if (b.dataset.sstd != null) tg(S.std, +b.dataset.sstd); else if (b.dataset.sy) S.y = S.y === +b.dataset.sy ? null : +b.dataset.sy;
  S.shown = 30; renderStd();
}
function standardsPage() {
  if (!needStd()) return stdLoading();
  Object.assign(sstate, { key: 'all', q: '', y: null }); ['a', 'ty', 's', 'std'].forEach((k) => sstate[k].clear());
  const R = STD.recs, docs = new Set(R.map((r) => r[0])).size;
  const byTh = L.themes.map((t, i) => [t, i, R.filter((r) => r[8].includes(i)).length, STD.ms.filter((m) => m[3].includes(i)).length]).filter((x) => x[2] >= 10).sort((a, b) => b[2] - a[2]);
  const tpc = {}; R.forEach((r) => r[9].forEach((t) => (tpc[t] = (tpc[t] || 0) + 1)));
  const tps = Object.keys(tpc).map(Number).filter((t) => tpc[t] >= 15).sort((a, b) => tpc[b] - tpc[a]).slice(0, 48);
  const sub = `<p>Over almost forty years the Commission has told states, the African Union and others what the African Charter requires of them. This section gathers those recommendations from the full text of its documents, sorts them by subject, and shows when each body of standards took written form.</p>`;
  const kv = `<div class="kv"><div><b>${num(R.length)}</b><span>recommendations</span></div><div><b>${num(docs)}</b><span>documents</span></div><div><b>${STD.ms.length}</b><span>standards adopted since ${Math.min(...STD.ms.map((m) => m[0]))}</span></div></div>`;
  return head('', 'Standard setting', sub, kv) + `<section class="band"><div class="wrap">
  <div class="card tlcard"><div class="sec-h" style="margin-top:0"><h2>Four decades of standards</h2><span class="note">Bars: recommendations per year across all subjects. Gold markers: guidelines, general comments, declarations and principles adopted by the Commission.</span></div>${timeline(R, STD.ms.slice().sort((a, b) => a[0] - b[0]))}${msList(STD.ms.slice().sort((a, b) => a[0] - b[0]))}</div>
  <div class="sec-h"><h2>By theme</h2><span class="note">Each page shows what was recommended, to whom, and on which texts</span></div>
  <div class="grid">${byTh.map(([t, i, n, m]) => `<a class="tile" href="#sh-${i}"><div><b>${esc(t.n)}</b><span>${num(n)} recommendations${m ? ` · ${m} standard${m > 1 ? 's' : ''} adopted` : ''}</span></div></a>`).join('')}</div>
  <div class="sec-h"><h2>By topic</h2><span class="note">Narrower subjects with at least 15 recommendations</span></div>
  <div class="grid">${tps.map((t) => `<a class="tile ${L.topics[t].o ? '' : 'new'}" href="#sp-${t}"><div><b>${esc(L.topics[t].n)}</b><span>${num(tpc[t])} recommendations</span></div></a>`).join('')}</div>
  <div class="card" style="margin-top:40px;max-width:900px"><h3>How this was built</h3>
  <p>Every PDF in the record was read to the last page, with scanned documents put through text recognition. In each resolution, press release and statement, the operative paragraphs were kept: those that open with "calls on", "urges", "requests", "recommends", "encourages", "appeals to", "condemns" and similar. In concluding observations, decisions, mission and mechanism reports, studies and soft law, the recommendations or operative section was located and split into its numbered paragraphs and sub-items.</p>
  <p>Each recommendation is filed under the themes and topics its own wording deals with, and under its document's themes when its wording alone is too short to tell. The addressee is read from the words after the verb ("urges the Government of Kenya", "calls on States Parties", "requests the AU Peace and Security Council"). The texts relied on are the named treaties, protocols, guidelines and general comments, plus the Charter articles cited.</p>
  <p>The adoption years of the ${STD.ms.length} standards were checked one by one, because the dates on achpr.au.int are often upload dates. Recommendation years are the dates of their documents as published.</p>
  <p class="note">This is software reading, checked by hand on samples. Expect some misfiled or partial items, and some recommendations missed where a document is badly scanned or set out in an unusual way. Each item links to its source, which is authoritative. Concluding observations from the early years whose text is not online are absent.</p></div>
  </div></section>`;
}


function missingPage() {
  const inv = L.inv || [], miss = inv.filter((r) => r[5] === 'Missing'), part = inv.filter((r) => r[5] === 'Only a press release or statement');
  const G = L.dgap || { nodoc: [], unread: [] }, gaps = L.gaps || [];
  const kinds = [...new Set(miss.map((r) => r[0]))];
  const total = miss.length + part.length + G.nodoc.length + G.unread.length;
  const arLinks = (src) => src.length ? `<div class="links">${src.slice(0, 3).map((p) => `<a href="${esc(SITE + p)}" target="_blank" rel="noopener">${esc((p.match(/(\d+(?:st|nd|rd|th)[^/]*?)activity-report/) || [])[1]?.replace(/-/g, ' ').replace(/\s+$/, '') || 'Activity report')} activity report</a>`).join('')}</div>` : '';
  const invRow = ([k, ref, t, det, yr, st, u, src, c]) => `<div class="gr"><span class="ref">${esc(ref || '')}</span><span>${c ? flag(c, 'mini') : ''}</span><div><b>${esc(t || det || ref)}</b>${det && det !== t ? `<div class="note">${esc(det.length > 160 ? det.slice(0, 160) + '…' : det)}</div>` : ''}${arLinks(src)}</div><span class="note">${yr || ''}</span></div>`;
  const docLine = (k) => { const d = L.docs[k]; return `<div class="gr"><span class="ref">${esc(L.types[d.ty].n.replace(/s$/, ''))}</span><span>${(d.c || [])[0] ? flag(d.c[0], 'mini') : ''}</span><div><b><a href="${esc(href(d.u))}" target="_blank" rel="noopener">${esc(d.t)}</a></b></div><span class="note">${esc((d.d || '').slice(0, 4))}</span></div>`; };
  const byType = {}; G.nodoc.forEach((k) => (byType[L.types[L.docs[k].ty].n] ||= []).push(k));
  const types = Object.keys(byType).sort((a, b) => byType[b].length - byType[a].length);
  return head('<a href="#about">About</a>', 'Documentation gaps', `<p>What the record should hold and does not: documents the Commission's own activity reports say exist, pages on achpr.au.int with nothing attached, and files that cannot be read. Prepared for the Commission's archive, so each item can be looked for.</p>`,
    `<div class="kv"><div><b>${num(total)}</b><span>items to look for</span></div><div><b>${num(miss.length)}</b><span>named in activity reports, not online</span></div><div><b>${num(G.nodoc.length)}</b><span>pages with no document attached</span></div></div>`) +
  `<section class="band"><div class="wrap">
  <div class="card" style="display:flex;gap:20px;align-items:center;flex-wrap:wrap;justify-content:space-between;background:var(--goldbg);border-color:color-mix(in srgb,var(--gold) 40%,transparent)"><div style="flex:1 1 460px"><h3 style="margin:0 0 6px">For the Commission's archive</h3><p style="margin:0;color:var(--mute)">Every item below was looked for on achpr.au.int and in the ACHPR Digital Library and not found. Some may exist on paper, in the secretariat's files or under another title. The full list downloads as one spreadsheet.</p></div><button class="btn" id="gcsv">Download the full list (CSV)</button></div>
  <div class="sec-h"><h2>1. Named in the activity reports, not online <span class="note">(${num(miss.length)})</span></h2><a href="#inventory">Open the inventory</a></div>
  <p class="note">The activity reports to the African Union list each communication decided, mission undertaken, state report examined and resolution adopted. These are the ones with no matching document anywhere online. Each links to the activity reports that mention it.</p>
  ${kinds.map((k) => { const rows = miss.filter((r) => r[0] === k); return `<details class="gd" ${rows.length < 40 ? 'open' : ''}><summary><h3>${esc(k)}s <span class="note">(${num(rows.length)})</span></h3></summary>${rows.map(invRow).join('')}</details>`; }).join('')}
  ${part.length ? `<details class="gd"><summary><h3>Missions known only from a press release or statement <span class="note">(${num(part.length)})</span></h3></summary><p class="note">A press release or statement about the mission is online, but not the mission report itself.</p>${part.map(invRow).join('')}</details>` : ''}
  <div class="sec-h"><h2>2. Pages on achpr.au.int with no document attached <span class="note">(${num(G.nodoc.length)})</span></h2></div>
  <p class="note">The Commission's site has a page for each of these, with a title and date, but no PDF and no text. When the site was read on ${esc(L.meta.built)}, nothing else was found on the page.</p>
  ${types.map((t) => `<details class="gd"><summary><h3>${esc(t)} <span class="note">(${num(byType[t].length)})</span></h3></summary>${byType[t].sort((a, b) => (L.docs[a].d || '').localeCompare(L.docs[b].d || '')).map(docLine).join('')}</details>`).join('')}
  <div class="sec-h"><h2>3. Files online that cannot be read <span class="note">(${num(G.unread.length)})</span></h2></div>
  <p class="note">The file is there but contains no readable text, even after text recognition. A clean copy would be needed.</p>
  ${G.unread.map(docLine).join('')}
  <div class="sec-h"><h2>4. Addresses that returned an error <span class="note">(${num(gaps.length)})</span></h2><a href="#gaps">See the addresses</a></div>
  <p class="note">Numbered pages of achpr.au.int that gave an error instead of a page. Most are probably deleted or never published numbers; they have not been checked one by one.</p>
  </div></section>`;
}
function bindMissing() {
  const b = $('#gcsv'); if (!b) return;
  b.addEventListener('click', () => {
    const q = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const rows = [['Gap', 'Kind', 'Reference', 'Title', 'Detail', 'Year', 'State', 'Link', 'Activity reports'].map(q).join(',')];
    (L.inv || []).filter((r) => r[5] === 'Missing' || r[5] === 'Only a press release or statement').forEach(([k, ref, t, det, yr, st, u, src, c]) => rows.push([st === 'Missing' ? 'Named in activity reports, not online' : 'Only a press release or statement online', k, ref, t, det, yr, L.countries[c]?.n || c || '', u ? href(u) : '', src.map((p) => SITE + p).join(' ; ')].map(q).join(',')));
    const G = L.dgap || { nodoc: [], unread: [] };
    G.nodoc.forEach((k) => { const d = L.docs[k]; rows.push(['Page with no document attached', L.types[d.ty].n, '', d.t, '', (d.d || '').slice(0, 4), (d.c || []).map((c) => L.countries[c]?.n || c).join('; '), href(d.u), ''].map(q).join(',')); });
    G.unread.forEach((k) => { const d = L.docs[k]; rows.push(['File cannot be read', L.types[d.ty].n, '', d.t, '', (d.d || '').slice(0, 4), (d.c || []).map((c) => L.countries[c]?.n || c).join('; '), href(d.u), ''].map(q).join(',')); });
    (L.gaps || []).forEach((u) => rows.push(['Address returned an error', '', '', '', '', '', '', SITE + u, ''].map(q).join(',')));
    saveFile('achpr-documentation-gaps.csv', '﻿' + rows.join('\r\n'));
  });
}
function notFound() { return `<section class="band"><div class="wrap empty">This entry is not in the record. <a href="/">Back to the start</a></div></section>`; }

// ---- real paths: every view has its own address (/states/kenya/), and its own saved HTML page
const SITE_URL = 'https://africanstandards.org';
const slug = (x) => String(x || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/['’]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'item';
let K2P = {}, P2K = {};
function buildPaths() {
  K2P = { home: '/', explore: '/explore/', countries: '/states/', sessions: '/sessions/', mechanisms: '/mechanisms/', topics: '/topics/', standards: '/standards/', about: '/about/', gaps: '/gaps/', inventory: '/inventory/', missing: '/missing/' };
  const add = (pre, base, list) => { const used = new Set(); list.forEach(([id, name]) => { let s = slug(name), t = s, n = 2; while (used.has(t)) t = `${s}-${n++}`; used.add(t); K2P[`${pre}-${id}`] = `${base}${t}/`; }); };
  add('c', '/states/', Object.entries(L.countries).map(([k, v]) => [k, v.n]));
  add('s', '/sessions/', L.sessions.map((x, i) => [i, x.n]));
  add('m', '/mechanisms/', L.mechs.map((x, i) => [i, x.short || x.n]));
  add('t', '/topics/', L.topics.map((x, i) => [i, x.n]));
  add('h', '/themes/', L.themes.map((x, i) => [i, x.n]));
  add('y', '/types/', L.types.map((x, i) => [i, x.n]));
  add('sh', '/standards/', L.themes.map((x, i) => [i, x.n]));
  add('sp', '/standards/topics/', L.topics.map((x, i) => [i, x.n]));
  P2K = Object.fromEntries(Object.entries(K2P).map(([k, p]) => [p, k]));
}
function curKey() {
  let p = location.pathname.replace(/index\.html$/, ''); if (!p.endsWith('/')) p += '/';
  return P2K[p] || 'notfound';
}
function go(k) { const p = K2P[k] || '/'; if (location.pathname !== p || location.hash) history.pushState(null, '', p); route(); }
function linkify(root) { root.querySelectorAll('a[href^="#"]').forEach((a) => { const k = a.getAttribute('href').slice(1); if (K2P[k]) { a.setAttribute('href', K2P[k]); a.dataset.k = k; } }); }
function setMeta(h) {
  const url = SITE_URL + (K2P[h] || location.pathname);
  const set = (sel, attr, v) => { const el = document.head.querySelector(sel); if (el) el.setAttribute(attr, v); };
  set('link[rel="canonical"]', 'href', url); set('meta[property="og:url"]', 'content', url);
  if (h === 'home') return;
  const h1 = $('#app h1'), t = h === 'explore' ? 'Super search' : h1 ? h1.textContent.trim() : 'African Standards';
  const clean = (x) => (x || '').replace(/\s+/g, ' ').trim();
  const sub = [...document.querySelectorAll('#app .pagehead p')].map((x) => clean(x.textContent)).find((x) => x.length > 12);
  const kv = [...document.querySelectorAll('#app .pagehead .kv > div')].map((x) => clean(`${x.querySelector('b')?.textContent} ${x.querySelector('span')?.textContent}`));
  const lede = clean($('#app .lede')?.textContent);
  const tt = t.replace(/[.!?]+$/, ''), body = [sub, kv.join(', ')].filter(Boolean).join('. ');
  let d = body ? `${tt}: ${body}.` : `${tt}.`;
  if (lede && d.length < 110) d += ' ' + lede;
  if (d.length < 70) d += " From the record of the African Commission on Human and Peoples' Rights.";
  d = d.replace(/\.\./g, '.').replace(/:\s*\.$/, '.');
  if (d.length > 160) d = d.slice(0, 157).replace(/[\s,.;:]+\S*$/, '') + '…';
  set('meta[name="description"]', 'content', d); set('meta[property="og:description"]', 'content', d); set('meta[name="twitter:description"]', 'content', d);
  set('meta[property="og:title"]', 'content', `${t} · African Standards`); set('meta[name="twitter:title"]', 'content', `${t} · African Standards`);
}
function route() {
  const h = curKey();
  $('#app').removeEventListener('click', onExploreClick); $('#app').removeEventListener('click', stdClick);
  document.querySelectorAll('#nav a').forEach((a) => a.classList.toggle('on', a.dataset.k === h.split('-')[0] || (h.startsWith('c-') && a.dataset.k === 'countries') || (h.startsWith('s-') && a.dataset.k === 'sessions') || (h.startsWith('m-') && a.dataset.k === 'mechanisms') || ((h.startsWith('t-') || h.startsWith('h-')) && a.dataset.k === 'topics') || (/^s[hp]-/.test(h) && a.dataset.k === 'standards') || ((h === 'gaps' || h === 'missing') && a.dataset.k === 'about')));
  const m = h.match(/^([a-z]+)-([A-Za-z0-9]+)$/);
  let html;
  if (h === 'explore') html = explore();
  else if (h === 'countries') html = countriesPage();
  else if (h === 'sessions') html = sessionsPage();
  else if (h === 'mechanisms') html = mechsPage();
  else if (h === 'topics') html = topicsPage();
  else if (h === 'about') html = aboutPage();
  else if (h === 'gaps') html = gapsPage();
  else if (h === 'inventory') html = inventoryPage();
  else if (h === 'missing') html = missingPage();
  else if (h === 'standards') html = standardsPage();
  else if (m && m[1] === 'sh') html = stdPage('th', m[2]);
  else if (m && m[1] === 'sp') html = stdPage('tp', m[2]);
  else if (m && m[1] === 'c') html = countryPage(m[2]);
  else if (m && m[1] === 's') html = sessionPage(m[2]);
  else if (m && m[1] === 'm') html = mechPage(m[2]);
  else if (m && m[1] === 't') html = topicPage(m[2]);
  else if (m && m[1] === 'h') html = themePage(m[2]);
  else if (m && m[1] === 'y') html = typePage(m[2]);
  else if (h === 'notfound') html = notFound();
  else html = home();
  $('#app').innerHTML = html;
  linkify($('#app'));
  setMeta(h);
  window.scrollTo(0, 0);
  document.querySelectorAll('#nav a').forEach((a) => a.classList.contains('on') ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  const h1 = $('#app h1'); document.title = (h === 'home' || !h1 ? 'African Standards: human rights standards of the African Commission' : (h === 'explore' ? 'Super search' : h1.textContent.trim()) + ' · African Standards');
  if (route.ready && h1) { h1.setAttribute('tabindex', '-1'); h1.focus({ preventScroll: true }); } route.ready = true;
  document.querySelectorAll('.tlwrap').forEach((w) => (w.scrollLeft = w.scrollWidth));
  $('#nav').classList.remove('open'); $('#menu').setAttribute('aria-expanded', 'false');
  if (h === 'explore') bindExplore();
  if (h === 'inventory') bindInv();
  if (h === 'missing') bindMissing();
  if (/^s[hp]-/.test(h)) bindStd();
  const mb = $('#app .mapbox'); if (mb) wireMap(mb, mapSvg().counts);
  const hs = $('#hs'); if (hs) hs.addEventListener('submit', (e) => { e.preventDefault(); const q = $('#hq').value.trim(); goExplore(); state.q = q; route(); });
}
document.addEventListener('click', (e) => {
  const tb = e.target.closest('[data-ttab]'); if (tb) { state.ttab = tb.dataset.ttab; route(); return; }
  const rerender = () => { if (curKey() === 'explore') { renderExplore(); } else { const y = scrollY; route(); scrollTo(0, y); } };
  const al = e.target.closest('[data-also]'); if (al) { state.also = !state.also; rerender(); return; }
  const ts = e.target.closest('[data-tsrc]'); if (ts) { state.tsrc = ts.dataset.tsrc; state.f.tp.clear(); rerender(); return; }
  const a = e.target.closest('[data-more],[data-goc],[data-goty],[data-gov]'); if (!a) return; e.preventDefault();
  if (a.dataset.gov) return goExplore('v', a.dataset.gov);
  const h = curKey(); const m = h.match(/^([a-z]+)-([A-Za-z0-9]+)$/);
  if (a.dataset.goc) return goExplore('c', a.dataset.goc);
  if (a.dataset.goty) return goExplore(null, null, a.dataset.goty);
  const key = { c: 'c', s: 's', m: 'm', t: 'tp', h: 'th' }[m?.[1]];
  goExplore(key, m?.[2], a.dataset.more);
});
window.addEventListener('popstate', route);
window.addEventListener('hashchange', () => { const k = location.hash.slice(1); if (K2P[k]) { history.replaceState(null, '', K2P[k]); route(); } });
document.addEventListener('click', (e) => {
  if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  const a = e.target.closest('a[data-k]'); if (!a || a.closest('[data-more],[data-goc],[data-goty],[data-gov]')) return;
  e.preventDefault(); go(a.dataset.k);
}, true);
$('#menu').addEventListener('click', () => { const o = $('#nav').classList.toggle('open'); $('#menu').setAttribute('aria-expanded', String(o)); });
$('#skip').addEventListener('click', (e) => { e.preventDefault(); const t = $('#app h1') || $('#app'); t.setAttribute('tabindex', '-1'); t.focus(); });
Promise.all([window.LIB || fetch('/library.json').then((r) => r.json()), window.AFRICA_MAP || fetch('/africa.json').then((r) => r.json())]).then(([lib, map]) => {
  L = lib; MAP = map;
  buildPaths(); linkify(document);
  const lk = location.hash.slice(1); if (K2P[lk] && (location.pathname === '/' || location.pathname === '/index.html')) history.replaceState(null, '', K2P[lk]);
  window.AS = { go, K2P, curKey };
  $('#built').textContent = `Index built on ${L.meta.built} from ${num(L.docs.length)} entries on achpr.au.int.`;
  route();
}).catch(() => { $('#app').innerHTML = '<div class="empty">The record could not be loaded. Please reload the page.</div>'; });
}
