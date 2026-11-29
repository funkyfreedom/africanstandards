/* Caselaw library: search and facets over /caselaw/library.json. Filters live in the address (?s=Kenya&th=fair-trial). */
(function () {
  'use strict';
  var list = document.getElementById('cl-list'), facets = document.getElementById('clf'), count = document.getElementById('clcount'), q = document.getElementById('clq');
  if (!list) return;
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var F = { s: 'State', dec: 'Decade', o: 'Outcome', th: 'Theme', a: 'Charter article cited', f: 'Violation found of article', sort: 'Order' };
  var st = {}, shown = 60, data, themes;
  var params = new URLSearchParams(location.search);
  Object.keys(F).forEach(function (k) { if (params.get(k)) st[k] = params.get(k); });
  if (params.get('q')) q.value = params.get('q');

  fetch('/caselaw/library.json').then(function (r) { return r.json(); }).then(function (j) {
    data = j.d; themes = j.themes;
    data.forEach(function (d) { d.dec = d.y ? (Math.floor(+d.y / 10) * 10) + 's' : ''; d.hay = (d.t + ' ' + d.n.join(' ') + ' ' + d.s + ' ' + d.y).toLowerCase(); });
    buildFacets(); render();
  });

  function vals(k) {
    var c = {};
    data.forEach(function (d) {
      var v = d[k]; (Array.isArray(v) ? v : [v]).forEach(function (x) { if (x !== '' && x != null) c[x] = (c[x] || 0) + 1; });
    });
    var ks = Object.keys(c);
    if (k === 'a' || k === 'f') ks.sort(function (a, b) { return a - b; });
    else if (k === 'dec') ks.sort().reverse();
    else ks.sort(function (a, b) { return c[b] - c[a] || String(a).localeCompare(b); });
    return ks.map(function (x) { return [x, c[x]]; });
  }
  function label(k, v) { return k === 'th' ? themes[v] || v : (k === 'a' || k === 'f') ? 'Article ' + v : v; }
  function buildFacets() {
    var h = '';
    ['s', 'dec', 'o', 'th', 'a', 'f'].forEach(function (k) {
      h += '<label>' + F[k] + '<select data-f="' + k + '"><option value="">All</option>' + vals(k).map(function (x) {
        return '<option value="' + esc(x[0]) + '"' + (st[k] === String(x[0]) ? ' selected' : '') + '>' + esc(label(k, x[0])) + ' (' + x[1] + ')</option>';
      }).join('') + '</select></label>';
    });
    h += '<label>' + F.sort + '<select data-f="sort"><option value="">Newest first</option><option value="old"' + (st.sort === 'old' ? ' selected' : '') + '>Oldest first</option><option value="cited"' + (st.sort === 'cited' ? ' selected' : '') + '>Most cited first</option></select></label>';
    facets.innerHTML = h; facets.hidden = false;
    facets.addEventListener('change', function (e) { var k = e.target.dataset.f; if (!k) return; if (e.target.value) st[k] = e.target.value; else delete st[k]; shown = 60; render(); });
    q.addEventListener('input', function () { shown = 60; render(); });
  }
  function match(d) {
    var qq = q.value.trim().toLowerCase();
    if (qq && qq.split(/\s+/).some(function (w) { return d.hay.indexOf(w) < 0; })) return false;
    return Object.keys(st).every(function (k) {
      if (k === 'sort') return true;
      var v = d[k]; return Array.isArray(v) ? v.map(String).indexOf(st[k]) >= 0 : String(v) === st[k];
    });
  }
  function render() {
    var r = data.filter(match);
    if (st.sort === 'cited') r.sort(function (a, b) { return b.c - a.c; });
    else if (st.sort === 'old') r.sort(function (a, b) { return a.y - b.y; });
    else r.sort(function (a, b) { return b.y - a.y; });
    count.textContent = r.length + ' decision' + (r.length === 1 ? '' : 's') + (Object.keys(st).filter(function (k) { return k !== 'sort'; }).length || q.value ? ' match' + (r.length === 1 ? 'es' : '') : '');
    list.innerHTML = r.slice(0, shown).map(function (d) {
      var m = [d.n.length ? 'Communication ' + d.n.join(', ') : '', d.s, d.y, d.o.join(', ')].filter(Boolean).map(esc).join(' · ');
      return '<li class="dc"><a href="' + d.u + '"><b>' + esc(d.t) + '</b></a><span class="m">' + m + '</span>' + (d.c ? '<span class="cb">Cited by ' + d.c + '</span>' : '') + '</li>';
    }).join('');
    var more = document.getElementById('clmore');
    if (r.length > shown) {
      if (!more) { more = document.createElement('button'); more.id = 'clmore'; more.type = 'button'; more.className = 'btn ghost'; list.after(more); more.addEventListener('click', function () { shown += 60; render(); }); }
      more.textContent = 'Show more (' + (r.length - shown) + ' left)'; more.hidden = false;
    } else if (more) more.hidden = true;
    var p = new URLSearchParams(); Object.keys(st).forEach(function (k) { p.set(k, st[k]); }); if (q.value.trim()) p.set('q', q.value.trim());
    history.replaceState(null, '', location.pathname + (p.toString() ? '?' + p + '#lib' : ''));
  }
})();
