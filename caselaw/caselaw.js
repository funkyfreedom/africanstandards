/* Caselaw pages: citation panel, menu, network highlights. No dependencies. */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };

  // main menu (same behaviour as the rest of the site)
  var menu = $('#menu');
  if (menu) menu.addEventListener('click', function () { var o = $('#nav').classList.toggle('open'); menu.setAttribute('aria-expanded', String(o)); });

  // mark the current section in the caselaw sub-menu
  var path = location.pathname;
  $$('.clnav a').forEach(function (a) {
    var h = a.getAttribute('href');
    if (h === path || (h !== '/caselaw/' && path.indexOf(h) === 0)) a.setAttribute('aria-current', 'page');
  });

  // citation panel
  var dataEl = $('#cldata'), dlg = $('#cpanel');
  if (dataEl && dlg) {
    var P = JSON.parse(dataEl.textContent), opener = null;
    var body = $('#cpbody');
    var show = function (k, btn) {
      var x = P[k]; if (!x) return;
      var h = '';
      if (x.items) {
        x.items.forEach(function (it, i) {
          h += '<h2' + (i === 0 ? ' id="cph"' : '') + '>' + esc(it.h) + '</h2><blockquote>' + esc(it.b) + '</blockquote>' +
            '<p><a class="btn" href="' + esc(it.u) + '" target="_blank" rel="noopener">Open Article page in a new tab ↗</a></p>';
        });
      } else {
        h = '<h2 id="cph">' + esc(x.t) + '</h2><p class="m">' + esc(x.m) + '</p>' +
          (x.l ? '<p><b>' + esc(x.l) + '</b></p>' : '') + (x.b ? '<blockquote>' + esc(x.b) + '</blockquote>' : '') +
          '<p><a class="btn" href="' + esc(x.u) + '" target="_blank" rel="noopener">Open the full decision in a new tab ↗</a></p>';
      }
      body.innerHTML = h;
      opener = btn;
      if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
      var f = body.querySelector('a.btn'); if (f) f.focus();
    };
    document.addEventListener('click', function (e) {
      var b = e.target.closest('button.ct'); if (b) { show(b.dataset.k, b); }
    });
    var close = function () { dlg.close ? dlg.close() : dlg.removeAttribute('open'); };
    $('.cp-x', dlg).addEventListener('click', close);
    dlg.addEventListener('click', function (e) { if (e.target === dlg) close(); });
    dlg.addEventListener('close', function () { if (opener) opener.focus(); });
  }

  // highlight a paragraph opened from a link
  var t = location.hash && document.getElementById(location.hash.slice(1));
  if (t && t.classList.contains('para')) t.classList.add('hl');

  // networks: hover/focus shows the decision and its links; theme filter
  var box = $('#netbox'), nd = $('#netdata');
  if (box && nd) {
    var N = JSON.parse(nd.textContent), svg = $('svg.net', box), tip = $('#ntip');
    var lines = $$('.edges line', svg);
    var on = function (a) {
      var n = a.dataset.n, x = N[n]; if (!x) return;
      a.classList.add('on');
      lines.forEach(function (l) { if (l.dataset.s === n || l.dataset.t === n) l.classList.add('on'); });
      tip.innerHTML = '<b>' + esc(x.t) + '</b><br>' + esc(x.l) + ', ' + esc(x.y) + ' · cited by ' + x.cb + ' · cites ' + x.c;
      tip.classList.add('on');
    };
    var off = function () { $$('a.on', svg).forEach(function (a) { a.classList.remove('on'); }); lines.forEach(function (l) { l.classList.remove('on'); }); tip.classList.remove('on'); };
    $$('.nodes a', svg).forEach(function (a) {
      a.addEventListener('mouseenter', function () { on(a); }); a.addEventListener('mouseleave', off);
      a.addEventListener('focus', function () { on(a); }); a.addEventListener('blur', off);
    });
    var thf = $('#thf');
    if (thf) thf.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-th]'); if (!b) return;
      $$('button', thf).forEach(function (x) { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', String(x === b)); });
      var th = b.dataset.th;
      svg.classList.toggle('dim', !!th);
      $$('.nodes a', svg).forEach(function (a) { a.classList.toggle('th', !!th && (' ' + a.dataset.th + ' ').indexOf(' ' + th + ' ') >= 0); });
    });
  }
})();
