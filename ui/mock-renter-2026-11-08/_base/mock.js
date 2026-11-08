/* Mock runtime. Local only. Query: ?theme=light|dark &state=ok|loading|empty|error|expired &lang=en|vi|both */
(function () {
  var q = new URLSearchParams(location.search), de = document.documentElement;
  var theme = q.get('theme') === 'dark' ? 'dark' : 'light';
  var st = ['ok', 'loading', 'empty', 'error', 'expired'].indexOf(q.get('state')) >= 0 ? q.get('state') : 'ok';
  var lang = ['en', 'vi', 'both'].indexOf(q.get('lang')) >= 0 ? q.get('lang') : 'en';
  de.setAttribute('data-theme', theme); de.setAttribute('data-st', st); de.setAttribute('data-lang', lang);
  var view = q.get('view'); if (view) de.setAttribute('data-view', view);
  var M = window.MOCK || {};
  var L = (M.listings || []).reduce(function (a, l) { a[l.id] = l; return a; }, {});
  var lang2 = lang === 'vi' ? 'vi' : 'en';
  var fmt = {
    vnd: function (n) { return Number(n).toLocaleString('en-US'); },
    mil: function (n) { return (Math.round(Number(n) / 100000) / 10).toString().replace(/\.0$/, '') + 'M'; },
    date: function (ts) { return new Date(ts * 1000).toLocaleDateString(lang2 === 'vi' ? 'vi-VN' : 'en-GB', { weekday: 'short', day: '2-digit', month: '2-digit', timeZone: 'Asia/Ho_Chi_Minh' }); },
    time: function (ts) { return new Date(ts * 1000).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Ho_Chi_Minh' }); }
  };
  function icon(name, cls) { return '<svg class="ic ' + (cls || '') + '" aria-hidden="true"><use href="#i-' + name + '"/></svg>'; }
  /* bilingual helper: bi('Hello','Xin chao') => spans */
  function bi(en, vi) { return '<span data-en>' + en + '</span><span data-vi>' + vi + '</span>'; }
  function sub(root) { return (root || document).querySelectorAll('[data-bind]'); }
  window.MockUI = { fmt: fmt, icon: icon, bi: bi, listings: L, theme: theme, state: st, lang: lang,
    pick: function (id) { return L[id]; },
    mapPair: function () { return '<img class="map-light" src="../_base/img/map-light.png" alt=""><img class="map-dark" src="../_base/img/map-dark.png" alt="">'; } };
  document.title = (document.title || 'mock') ;
})();
