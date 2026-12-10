/* TrueNest v3 N5: Công cụ (/tools), Bài đăng sẵn (/tools/marketing), Mẫu tin nhắn (/tools/templates), Chi tiết mẫu (/tools/templates/:key).
 * Dữ liệu, ngữ cảnh điền (khách / căn), luật Sao chép / Gửi qua Telegram / Xóa mẫu / đổi ngôn ngữ vi-en, hộp chọn ngữ cảnh: chép đúng từ v2
 * (GET /api/templates, GET /api/posts, POST /api/template/<key>/delete). Luật điền chỗ cần điền nằm ở máy chủ.
 * Chỉ đổi giao diện sang v3. Tên tệp là pages-tools3.js (không trùng pages-tools.js của v2). Dữ liệu chỉ qua TrueNestAPI. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, F = window.TrueNestForms, I = UI.ICON, esc = UI.esc;
  /* BROKER-EN lượt 2 (Khanh duyệt 09/12): Bài đăng sẵn, danh sách Mẫu tin nhắn và chi tiết mẫu. Chữ qua T()/TN(); thân mẫu có sẵn ở danh sách lấy bản Anh từ máy chủ (?lang=en). */
  var T = UI.T || function (s, o) { return o ? String(s).replace(/\{(\w+)\}/g, function (m, k) { return k in o ? String(o[k]) : m; }) : String(s); };
  var TN = UI.TN || function (s, n, o) { return T(s, Object.assign({ n: n }, o || {})); };
  var TK = UI.TK || function (vi, key, o) { return T(vi, o); };
  var EN = !!(UI.lang && UI.lang() === 'en');
  /* Tên mẫu có sẵn: khoá «tên|template» (một số tên trùng chữ với câu khác); mẫu tự đặt giữ nguyên. */
  function tplName(it) { var t = it.title || it.name; return it.builtin ? TK(t, t + '|template') : t; }

  /* ---------- tiện ích ---------- */
  var BLANK_RE = /\[[^\[\]]+\]/g;
  function blanksOf(text) {
    var out = [], found = String(text || '').match(BLANK_RE) || [];
    found.forEach(function (b) { if (out.indexOf(b) < 0) out.push(b); });
    return out;
  }
  /** Thoát HTML rồi tô nền các [chỗ cần điền] (dấu ngoặc vuông không bị thoát nên khớp được sau esc). */
  function hl(text) { return esc(text).replace(BLANK_RE, function (m) { return '<mark class="v3-mk">' + m + '</mark>'; }); }
  function detailPath(key) { return '/tools/templates/' + encodeURIComponent(key); }
  function blankPill(text) {
    var n = blanksOf(text).length;
    return n ? UI.pill(TN('Còn {n} chỗ cần điền', n), 'rented') : UI.pill(T('Sẵn sàng gửi'), 'open', 'check');
  }
  function clean(s) { return (!s || s === '—' || s === '-') ? '' : String(s); }
  function goLink(path, label, cls) { return '<a class="' + (cls || 'tn-btn tn-btn--soft') + '" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' + label + '</a>'; }
  function copyDone(ok, text) {
    if (ok) {
      PF.haptic.success();
      var n = blanksOf(text).length;
      UI.toast(n ? TN('Đã sao chép. Còn {n} chỗ cần điền.', n) : T('Đã sao chép'));
    } else {
      PF.haptic.error();
      UI.toast(T('Không sao chép tự động được. Nhấn giữ vào chữ để sao chép.'));
    }
  }
  function sameCtx(a, b) { return a.client_id === b.client_id && a.listing_id === b.listing_id; }
  function plainSkeleton(n) {
    var one = '<div class="v3-cl v3-cl--sk">' + UI.sb('44px', 44, 'border-radius:12px;flex:none') + '<span class="v3-cl__b">' + UI.sb('50%', 16) + UI.sb('78%', 12, 'margin-top:4px') + '</span></div>', out = '';
    for (var i = 0; i < n; i++) out += one;
    return UI.skWrap('<div class="tn-rows v3-grp">' + out + '</div>');
  }

  /* ---------- thanh ngữ cảnh: "Điền cho: Khách X · 2PN Sơn Trà 12tr" ---------- */
  function ctxRow(c, st) {
    var cl = c && c.client, li = c && c.listing, o = { btn: 'data-ctx', chev: true };
    if (!c && (st.client_id || st.listing_id)) {
      o.icon = 'user'; o.acc = 'blue';
      o.label = T('Điền cho: khách hoặc căn đã chọn');
      o.sub = T('Chưa tải được. Bấm Thử lại ở dưới.');
    } else if (cl) {
      o.avatar = cl.name || T('Khách');
      o.label = T('Điền cho: {name}', { name: (cl.name || T('Khách')) + (li ? ' · ' + UI.reqText(li.label) : '') });
      o.sub = li ? (c.listing_source === 'last_viewed' ? T('Căn khách xem gần nhất') : TK('Căn đã chọn', 'Căn đã chọn|fill')) : T('Khách chưa xem căn nào. Giá, khu vực, số phòng để [ ]');
    } else if (li) {
      o.icon = 'building'; o.acc = 'orange';
      o.label = T('Điền cho: {name}', { name: UI.reqText(li.label) });
      o.sub = T('Chưa chọn khách. Tên khách để [ ]');
    } else if (st.client_id) {
      o.icon = 'alert'; o.acc = 'red';
      o.label = T('Không tìm thấy khách này');
      o.sub = T('Chỗ cần điền sẽ để [ ]. Bấm để chọn lại.');
    } else {
      o.icon = 'user'; o.acc = 'blue';
      o.label = T('Chưa chọn khách');
      o.sub = T('Chỗ cần điền sẽ để [ ]. Bấm để chọn khách hoặc căn.');
    }
    return U3.row(o);
  }

  /* ---------- bảng chọn khách / căn (từ dưới lên) ---------- */
  function pickContext(st, done) {
    UI.sheet(T('Điền cho'), function (body, sh) {
      var tab = 'client', seq = 0, timer = null;
      function tabs() {
        return '<div class="v3-wrap" role="tablist">' +
          UI.chip(T('Khách'), { on: tab === 'client', attrs: 'role="tab" aria-selected="' + (tab === 'client') + '" data-tab="client"' }) +
          UI.chip(T('Căn'), { on: tab === 'listing', attrs: 'role="tab" aria-selected="' + (tab === 'listing') + '" data-tab="listing"' }) + '</div>';
      }
      function paintClients(pane) {
        UI.load(pane, function () { return API.clients(); }, function (data) {
          var cs = data.clients || [];
          if (!cs.length) return '';
          var h = st.client_id ? U3.row({ btn: 'data-pc=""', icon: 'close', danger: true, label: T('Không chọn khách'), sub: T('Tên khách để [ ]') }) : '';
          h += cs.map(function (c) {
            return U3.row({ btn: 'data-pc="' + esc(c.id) + '" data-pn="' + esc(c.name || '') + '"', avatar: c.name || T('Khách'), label: c.name || T('Khách'), sub: UI.reqText(clean(c.req_summary)),
              pill: c.id === st.client_id ? UI.pill(T('Đang chọn'), 'soon') : '' });
          }).join('');
          return UI.rows([h]);
        }, {
          what: T('danh sách khách'), skeleton: UI.skRows(4, 'av'), errorHtml: U3.loadError(T('danh sách khách')),
          empty: UI.emptyState('users', T('Chưa có khách nào'), T('Thêm khách trước, rồi quay lại chọn.'), goLink('/clients/new', I.plus(16) + esc(T('Thêm khách')), 'tn-btn'))
        });
      }
      function paintListings(pane) {
        pane.innerHTML = '<label class="tn-search">' + I.search(18) + '<input type="search" placeholder="' + esc(T('Tìm theo tên, khu vực…')) + '" aria-label="' + esc(T('Tìm căn')) + '" autocomplete="off" data-q></label><div data-res class="v3-gap"></div>';
        var res = pane.querySelector('[data-res]'), q = pane.querySelector('[data-q]');
        function run() {
          var my = ++seq;
          res.innerHTML = UI.skRows(3, 'tile');
          API.listings({ q: q.value.trim(), limit: 30 }).then(function (r) {
            if (my !== seq) return;
            var items = (r.items || []).filter(function (l) { return l.status !== 'deleted'; });
            var h = st.listing_id ? UI.rows([U3.row({ btn: 'data-pl=""', icon: 'close', danger: true, label: T('Không chọn căn'), sub: T('Dùng căn khách xem gần nhất') })]) : '';
            /* LISTPICK 07/12: dòng căn của Quản lý căn (ảnh, 3 hàng chữ, giá, trạng thái); chạm một dòng = chọn căn đó. */
            h += items.length ? '<div class="v3-lst">' + items.map(function (l) {
              return window.TrueNestV3Rows.pick(l, l.id === st.listing_id, false).replace(' data-pick="', ' data-pl="');
            }).join('') + '</div>' : '';
            res.innerHTML = items.length || h ? h : UI.emptyState('building', q.value.trim() ? T('Không có căn nào khớp') : T('Chưa có căn nào'), q.value.trim() ? T('Thử đổi từ khoá.') : T('Thêm căn trước, rồi quay lại chọn.'));
          }, function (e) {
            if (my !== seq) return;
            res.innerHTML = U3.fix(UI.errorState(e, T('danh sách căn')));
          });
        }
        q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(run, 300); });
        res.addEventListener('click', function (ev) { if (ev.target.closest('[data-retry]')) { ev.stopPropagation(); PF.haptic.tap(); run(); } });
        run();
      }
      function paint() {
        body.innerHTML = tabs() + '<div data-pane></div>';
        var pane = body.querySelector('[data-pane]');
        if (tab === 'client') paintClients(pane); else paintListings(pane);
      }
      body.addEventListener('click', function (ev) {
        var tb = ev.target.closest('[data-tab]');
        if (tb) { PF.haptic.select(); tab = tb.getAttribute('data-tab'); paint(); return; }
        var pc = ev.target.closest('[data-pc]');
        if (pc) { PF.haptic.select(); st.client_id = pc.getAttribute('data-pc'); st.listing_id = ''; sh.close(); done(); return; }
        var pl = ev.target.closest('[data-pl]');
        if (pl) { PF.haptic.select(); st.listing_id = pl.getAttribute('data-pl'); sh.close(); done(); }
      });
      paint();
    });
  }

  /* ---------------------------------------------------------------- /tools (đã bỏ trang, TOOLSREGROUP 23/11; V3CUT bước 0, 27/11)
   * Link cũ / tin bot còn trỏ /tools (có thể kèm ?x=...): v3 không còn trang này và không nạp v2/pages-tools.js nữa.
   * Bí danh ở lớp điều hướng: /tools -> /listings (Quản lý căn), thay thế lịch sử, không đăng ký route nào.
   * /tools/marketing, /tools/templates... không bị đụng. */
  function legacyTools(path) { return /^\/tools(\?|$)/.test(String(path || '')) ? '/listings' : path; }
  ['go', 'replace'].forEach(function (name) {
    var raw = App[name];
    App[name] = function (path, query) { return raw.call(App, legacyTools(path), legacyTools(path) === path ? query : undefined); };
  });
  var rawStart = App.start;
  App.start = function (hostEl) {
    var r = rawStart.call(App, hostEl);
    if (/^\/tools$/.test(App.current())) App.replace('/listings');   /* mở thẳng /v3/tools (path đã tách ?query) */
    return r;
  };

  /* ---------------------------------------------------------------- /tools/marketing */
  var LANG_TAG = { vi: 'VI', en: 'EN', ko: 'KO', zh: 'ZH', ru: 'RU' };
  function postCard(p) {
    var path = '/listings/' + encodeURIComponent(p.listing_id), langs = p.langs || [];
    var photo = UI.listingPhoto({ id: p.listing_id, photos: p.cover ? [{ id: 'cover', web_url: p.cover, thumbnail: p.cover }] : [], photo_count: 0 }, 'tn-ph', UI.listingStatus({ status: p.status, confirmed_at: p.confirmed_at }), true);
    var price = UI.fmtPrice(p.price_vnd) || clean(p.price);
    var tags = langs.length ? '<span class="tn-pp__langs">' + langs.map(function (l, i) { return '<span class="tn-tg' + (i === 0 ? ' tn-tg--hl' : '') + '">' + esc(LANG_TAG[l] || String(l).toUpperCase()) + '</span>'; }).join('') + '</span>'
      : '<span class="tn-pp__langs"><span class="tn-tg tn-tg--warn">' + esc(T('Chưa có bài')) + '</span></span>';
    var prev = p.vi_text ? '<span class="v3-pp__prev">' + esc(p.vi_text) + '</span>' : '';
    var act = p.vi_text ? '<button type="button" class="tn-btn tn-btn--soft" data-copy="' + esc(p.listing_id) + '">' + I.link(16) + esc(T('Sao chép bài tiếng Việt')) + '</button>' : '';   /* chưa có bài: chạm cả thẻ mở màn Bài đăng để tạo */
    return '<article class="tn-card tn-sh tn-pp v3-pp"><a class="tn-pk__main" href="' + U3.href(path + '/post') + '" data-go="' + esc(path) + '/post">' + photo +
      '<span class="tn-pk__b">' + (price ? '<span class="tn-price">' + esc(price) + ' <small>' + esc(T('/tháng')) + '</small></span>' : '<span class="tn-price tn-price--none">' + esc(T('Chưa có giá')) + '</span>') +
      '<span class="tn-pk__t">' + esc(UI.titleText(clean(p.title)) || T('Căn chưa có tiêu đề')) + '</span>' +
      (p.district ? '<span class="tn-pk__f">' + I.pin(12) + esc(p.district) + '</span>' : '') + tags + '</span></a>' + prev +
      (act ? '<div class="tn-sh__act tn-sh__act--1">' + act + '</div>' : '') + '</article>';
  }
  function postSkeleton() {
    var one = '<div class="tn-card tn-sh tn-pp"><div class="tn-pk__main">' + UI.sb('88px', 88, 'border-radius:10px;flex:none') + '<span class="tn-pk__b">' + UI.sb('40%', 20) + UI.sb('80%', 14) + UI.sb('50%', 12) + '</span></div>' + UI.sb('100%', 36) + '</div>';
    return UI.skWrap('<div class="tn-list">' + one + one + one + '</div>');
  }
  App.route('/tools/marketing', T('Bài đăng sẵn'), function (ctx) {
    var items = [], filter = 'all', body;
    ctx.el.innerHTML = U3.page(T('Bài đăng sẵn'), '<div data-body></div>');
    body = ctx.el.querySelector('[data-body]');
    function view() {
      var withText = items.filter(function (p) { return p.vi_text; }).length;
      var chips = [['all', T('Tất cả'), items.length], ['has', T('Đã có bài'), withText], ['none', T('Chưa có bài'), items.length - withText]];
      var shown = items.filter(function (p) { return filter === 'all' || (filter === 'has' ? !!p.vi_text : !p.vi_text); });
      return '<div class="v3-seg" role="tablist" aria-label="' + esc(T('Lọc bài đăng')) + '">' + chips.map(function (c) {
        return '<button type="button" role="tab" data-filter="' + c[0] + '" aria-selected="' + (filter === c[0] ? 'true' : 'false') + '">' + c[1] + ' ' + c[2] + '</button>';
      }).join('') + '</div>' +
        '<div class="v3-count"><span><b>' + TN('{n} căn', shown.length) + '</b>' + esc(' · ' + T('{n} đã có bài tiếng Việt', { n: withText })) + '</span></div>' +
        '<div class="tn-list">' + shown.map(postCard).join('') + '</div>';
    }
    UI.load(body, function () { return API.posts(); }, function (d) {
      items = d.items || [];
      if (!items.length) return '';
      return view();
    }, {
      what: T('bài đăng sẵn'), skeleton: postSkeleton(), errorHtml: U3.loadError(T('bài đăng sẵn')),
      empty: UI.emptyState('image', T('Chưa có căn nào để lên bài'), UI.addressText('Bài đăng chỉ có cho các căn đang cho thuê của __ADDRESS__. Thêm căn, rồi tạo bài đăng cho căn đó.'),
        goLink('/listings', esc(T('Mở danh sách căn')), 'tn-btn'))
    });
    ctx.el.addEventListener('click', function (ev) {
      var fl = ev.target.closest('[data-filter]');
      if (fl) { PF.haptic.select(); filter = fl.getAttribute('data-filter'); body.innerHTML = view(); return; }
      var cp = ev.target.closest('[data-copy]'); if (!cp) return;
      var it = items.filter(function (x) { return x.listing_id === cp.getAttribute('data-copy'); })[0];
      if (!it || !it.vi_text) return;
      PF.haptic.tap();
      PF.copyText(it.vi_text).then(function (ok) {
        if (ok) { PF.haptic.success(); UI.toast(T('Đã sao chép bài đăng')); }
        else { PF.haptic.error(); UI.toast(T('Không sao chép tự động được. Mở bài đăng rồi nhấn giữ vào chữ để sao chép.')); }
      });
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- /tools/templates */
  function listRow(it) {
    // Khanh 08/11: giữ nút Sao chép trên từng dòng như một ngoại lệ đã duyệt.
    return '<div class="tn-rowx v3-tp">' +
      '<a class="tn-row" href="' + U3.href(detailPath(it.key)) + '" data-open="' + esc(it.key) + '">' + UI.tile('doc', it.builtin ? 'orange' : 'teal', 36, 20) +
      '<span class="tn-row__lb"><b>' + esc(tplName(it)) + '</b><span class="tn-row__sub v3-tp__prev">' + hl(it.filled) + '</span>' +
      '<span class="v3-tp__pill">' + blankPill(it.filled) + '</span></span></a>' +
      '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm v3-tp__copy" data-copy="' + esc(it.key) + '" aria-label="' + esc(T('Sao chép mẫu {name}', { name: tplName(it) })) + '">' + esc(T('Sao chép')) + '</button></div>';
  }
  App.route('/tools/templates', T('Mẫu tin nhắn'), function (ctx) {
    var pre = F.take(ctx.path), q = ctx.query || {};
    var st = { client_id: pre.client_id || q.client || '', listing_id: pre.listing_id || q.listing || '' };
    var data = null, loader;
    ctx.el.innerHTML = U3.page(T('Mẫu tin nhắn'), '<div data-body></div>');
    loader = UI.load(ctx.el.querySelector('[data-body]'), function () { return API.templates(st.client_id, st.listing_id, EN ? 'en' : undefined); }, function (d) {
      var items = d.items || [], mine = items.filter(function (x) { return !x.builtin; }), builtin = items.filter(function (x) { return x.builtin; });
      var lim = d.limits || {}, full = lim.custom_max && lim.custom_count >= lim.custom_max;
      var h = '<div class="tn-rows v3-grp">' + ctxRow(d.context, st) + '</div>';
      /* V3FIX 27/11 (mẫu T3: nút + thấy ngay khung đầu): lối Thêm mẫu ở đầu nhóm đầu tiên, không phải cuộn qua 8 mẫu có sẵn. */
      h += UI.sec(T('Mẫu có sẵn'), '<span class="tn-sec__n">' + builtin.length + '</span>' + (full ? '' : ' ' + U3.secLink('/tools/templates/new', T('+ Thêm mẫu')))) + '<div class="tn-rows v3-grp">' + builtin.map(listRow).join('') + '</div>';
      h += UI.sec(UI.addressText('Mẫu của __ADDRESS__'), '<span class="tn-sec__n">' + mine.length + '</span>');
      if (mine.length) h += '<div class="tn-rows v3-grp">' + mine.map(listRow).join('') + '</div>';
      else h += '<div class="tn-card">' + UI.note('doc', UI.addressText('__ADDRESS__ chưa có mẫu riêng. Mẫu riêng giúp gửi nhanh câu __ADDRESS__ hay dùng.')) + '</div>';   /* DUPBTN 07/12: nút + Thêm mẫu ở đầu nhóm đầu đã đủ, bỏ nút trùng trong khối rỗng. */
      if (mine.length && !full) h += '<p class="v3-gap">' + goLink('/tools/templates/new', I.plus(16) + esc(T('Thêm mẫu')), 'tn-btn tn-btn--soft tn-btn--sm') + '</p>';
      if (full) h += '<p class="tn-hint v3-gap">' + esc(T('Đã đủ {n} mẫu riêng. Xóa bớt một mẫu để thêm mẫu mới.', { n: lim.custom_max })) + '</p>';
      return h;
    }, {
      what: T('danh sách mẫu'), skeleton: plainSkeleton(4), errorHtml: U3.loadError(T('danh sách mẫu')),
      onData: function (d) { data = d; }
    });
    ctx.el.addEventListener('click', function (ev) {
      var cp = ev.target.closest('[data-copy]');
      if (cp) {
        var key = cp.getAttribute('data-copy'), it = ((data && data.items) || []).filter(function (x) { return x.key === key; })[0];
        if (!it) return;
        PF.haptic.tap();
        PF.copyText(it.filled).then(function (ok) { copyDone(ok, it.filled); });
        return;
      }
      var op = ev.target.closest('[data-open]');
      if (op) {
        ev.preventDefault();
        PF.haptic.select();
        F.open(detailPath(op.getAttribute('data-open')), { client_id: st.client_id, listing_id: st.listing_id });
        return;
      }
      if (ev.target.closest('[data-ctx]')) {
        PF.haptic.tap();
        pickContext(st, function () { loader.reload(); });
      }
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- /tools/templates/:key */
  App.route('/tools/templates/:key', 'TrueNest', function (ctx) {
    var key = ctx.params.key;
    var pre = F.take(ctx.path);
    var st = { client_id: pre.client_id || '', listing_id: pre.listing_id || '' };
    var item = null, data = null, ta = null, edited = false, loader;
    /* Chưa chọn khách mà app tiếng Anh: hỏi máy chủ bản English (Khanh 09/12); có khách thì theo ngôn ngữ khách (picked = null). */
    function defaultPick() { return EN && !st.client_id ? 'en' : null; }
    var picked = defaultPick(), manual = false, switching = false;   /* lựa chọn tay: chỉ nhớ trong màn đang mở */
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-detail"><h1 class="sr-only">' + esc(T('Chi tiết mẫu')) + '</h1><div data-body></div></div>';

    function missing() { return U3.fix(UI.notFoundState('templates')); }
    function fit() { if (!ta) return; ta.style.height = 'auto'; ta.style.height = Math.max(ta.scrollHeight, 72) + 'px'; }
    function backdrop() {
      var bd = ctx.el.querySelector('[data-bd]'); if (!bd || !ta) return;
      bd.innerHTML = hl(ta.value) + (/\n$/.test(ta.value) ? ' ' : '');
    }
    function blankInfo() {
      var box = ctx.el.querySelector('[data-blanks]'); if (!box || !ta) return;
      var b = blanksOf(ta.value);
      box.innerHTML = b.length
        ? '<b class="v3-tt__st v3-tt__st--todo">' + esc(TN('Còn {n} chỗ cần điền', b.length)) + '</b><span class="v3-mkl">' + b.map(function (x) { return '<mark class="v3-mk">' + esc(x) + '</mark>'; }).join(' ') + '</span><div class="tn-hint">' + esc(T('Sửa thẳng trong ô trên. Thay đổi ở đây không lưu vào mẫu.')) + '</div>'
        : '<b class="v3-tt__st">' + esc(T('Sẵn sàng gửi')) + '</b><span class="tn-hint v3-mkl">' + esc(T('Không còn chỗ cần điền.')) + '</span>';
    }
    /* Tên ngôn ngữ trong ghi chú: tiếng Anh dịch (Vietnamese, Korean, Chinese, Russian); thanh chọn ngôn ngữ giữ «Tiếng Việt / English». */
    function lname(code) {
      if (code === 'vi') return TK('Tiếng Việt', 'Tiếng Việt|lang');
      if (code === 'en') return TK('English', 'English|lang');
      if (code === 'ko') return T('tiếng Hàn');
      if (code === 'zh') return T('tiếng Trung');
      if (code === 'ru') return T('tiếng Nga');
      return code;
    }
    function hasSwitch() { var l = item.langs || []; return l.indexOf('vi') >= 0 && l.indexOf('en') >= 0; }
    function langNote(d) {
      var c = d.context || {}, cl = c.client ? c.client.language : null;
      if (!manual && !c.client && picked === 'en' && item.lang === 'en') return { html: esc(T('Chưa chọn khách, mặc định {lang}', { lang: lname('en') })) };
      if (c.lang_requested) {
        if (item.lang === c.default_lang) return { html: esc(T('Đã chọn tay')), manual: true };
        return { html: esc(cl ? T('Đã chọn tay · khách dùng {lang}', { lang: lname(cl) }) : T('Đã chọn tay')) + ' · <button type="button" data-lang-reset>' + esc(T('Đặt lại theo khách')) + '</button>', manual: true };
      }
      if (!c.client) return { html: esc(T('Chưa chọn khách, mặc định tiếng Việt')) };
      if (!cl) return { html: esc(T('Khách chưa có ngôn ngữ, mặc định tiếng Việt')) };
      if (cl === 'vi' || cl === 'en') return { html: esc(T('Theo ngôn ngữ của khách ({lang})', { lang: lname(cl) })) };
      return { html: esc(T('Theo ngôn ngữ của khách ({lang} → English)', { lang: lname(cl) })) };
    }
    function langBar() {
      if (!hasSwitch()) return '';
      return '<div class="v3-seg tn-langbar" role="group" aria-label="' + esc(T('Ngôn ngữ tin nhắn')) + '">' +
        ['vi', 'en'].map(function (l) { return '<button type="button" data-lang="' + l + '" aria-pressed="' + (item.lang === l) + '" aria-selected="' + (item.lang === l) + '">' + (l === 'vi' ? 'Tiếng Việt' : 'English') + '</button>'; }).join('') + '</div>';
    }
    function langNoteHtml(d) {
      if (!hasSwitch()) return '';
      var n = langNote(d);
      return '<p class="tn-langnote' + (n.manual ? ' is-manual' : '') + '" data-lang-note>' + n.html + '</p>';
    }
    function render(d) {
      data = d;
      item = (d.items || []).filter(function (x) { return x.key === key; })[0] || null;
      if (!item) return missing();
      edited = false;
      ctx.setTitle('TrueNest');
      var h = '<div class="tn-template-head"><h1 class="v3-h1">' + esc(item.builtin ? tplName(item) : (item.title || item.name)) + '</h1>' +
        UI.pill(item.builtin ? T('Có sẵn') : UI.addressText(TK('Mẫu của __ADDRESS__', 'Mẫu của __ADDRESS__|one')), item.builtin ? 'soon' : 'open') + '</div>';
      h += langBar();
      h += '<div class="tn-rows v3-grp v3-gap">' + ctxRow(d.context, st) + '</div>';
      h += '<div class="tn-card v3-gap v3-tt"><div class="v3-tt__wrap">' +
        '<div data-bd aria-hidden="true" class="v3-tt__bd"></div>' +
        '<textarea data-text aria-label="' + esc(T('Nội dung tin nhắn đã điền')) + '" spellcheck="false" class="v3-tt__ta">' + esc(item.filled) + '</textarea></div></div>' +
        '<div data-blanks class="v3-tt__bl"></div>' + langNoteHtml(d);
      h += '<details class="v3-disc v3-gap v3-tt__src"><summary>' + UI.ICON.doc(18) + esc(T('Nội dung gốc')) + '</summary><div class="v3-tt__srcb">' +
        esc(item.content).replace(/\{[^{}]+\}/g, function (m) { return '<mark class="v3-mk v3-mk--var">' + m + '</mark>'; }) + '</div></details>';
      if (item.builtin) {
        h += UI.sec(T('Tùy chỉnh')) + '<div class="tn-rows v3-grp"><button type="button" class="tn-row" data-template-copy>' +
          UI.tile('pencil', 'blue', 30) + '<span class="tn-row__lb">' + esc(T('Sửa mẫu')) + '</span><span class="tn-row__chev">›</span></button></div>';
      } else {
        h += UI.sec(UI.addressText(TK('Mẫu của __ADDRESS__', 'Mẫu của __ADDRESS__|one'))) + '<div class="tn-rows v3-grp">' +
          U3.row({ to: '/tools/templates/' + encodeURIComponent(item.key) + '/edit', icon: 'pencil', label: T('Sửa mẫu') }) +
          '<button type="button" class="tn-row" data-delete>' + UI.tile('close', 'red', 30) + '<span class="tn-row__lb v3-bad">' + esc(T('Xóa mẫu')) + '</span></button></div>';
      }
      return h + '<div class="v3-pad"></div>';
    }
    function bind() {
      ta = ctx.el.querySelector('[data-text]');
      if (!ta) return;
      ta.addEventListener('input', function () { edited = true; fit(); backdrop(); blankInfo(); });
      fit(); backdrop(); blankInfo();
    }
    loader = UI.load(ctx.el.querySelector('[data-body]'), function () { return API.templates(st.client_id, st.listing_id, picked); }, render, {
      what: T('mẫu'), skeleton: U3.clientSkeleton(3, false),
      onData: function () { bind(); App.refreshChrome(); },
      onError: function () { item = null; ta = null; App.refreshChrome(); },
      canRefresh: function () { return !edited; },
      errorHtml: function (e) {
        if (e && e.status === 401) return U3.fix(UI.errorState(e, T('mẫu')));
        return '<div class="tn-rows v3-grp">' + ctxRow(null, st) + '</div>' + U3.fix(UI.errorState(e, T('mẫu'), 'templates'));
      }
    });

    function failToast(e) { PF.haptic.error(); UI.toast(UI.errorText(e)); }
    /** Đổi ngôn ngữ tin: to = 'vi' | 'en' | null (đặt lại theo khách). Lỗi thì giữ nguyên câu cũ. */
    function switchLang(to) {
      if (switching || !item) return;
      if (to !== null && to === item.lang) return;
      function lock(on) {
        Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-lang],[data-lang-reset]'), function (b) { b.disabled = on; });
        var bd = ctx.el.querySelector('[data-body]');
        if (bd) { if (on) bd.setAttribute('aria-busy', 'true'); else bd.removeAttribute('aria-busy'); }
      }
      function go() {
        PF.haptic.select();
        switching = true; lock(true);
        API.templates(st.client_id, st.listing_id, to).then(function (d) {
          switching = false; manual = to !== null; picked = to === null ? defaultPick() : to; lock(false);
          var bd = ctx.el.querySelector('[data-body]');
          if (bd) bd.innerHTML = U3.fix(render(d));
          bind(); App.refreshChrome();
        }, function (e) {
          switching = false; lock(false);
          if (e && e.status === 401) {
            item = null; ta = null;
            var bd = ctx.el.querySelector('[data-body]');
            if (bd) bd.innerHTML = U3.fix(UI.errorState(e, T('mẫu')));
            App.refreshChrome(); return;
          }
          failToast(e);
        });
      }
      if (!edited) { go(); return; }
      PF.confirm(UI.addressText('Đổi ngôn ngữ sẽ bỏ phần __ADDRESS__ đã sửa trong ô. Tiếp tục?'), function (ok) { if (ok) go(); });
    }
    function copyNow() {
      if (!ta) return;
      PF.haptic.tap();
      var text = ta.value;
      PF.copyText(text).then(function (ok) {
        if (!ok) { try { ta.focus(); ta.setSelectionRange(0, text.length); } catch (e) { /* bỏ qua */ } }
        copyDone(ok, text);
      });
    }
    function shareNow() { if (ta) { PF.haptic.tap(); PF.openTelegramShare('', ta.value); } }
    function removeNow() {
      PF.haptic.tap();
      PF.confirm(T('Xóa mẫu này? Việc này không hoàn tác được.'), function (ok) {
        if (!ok) return;
        function gone() { PF.haptic.success(); UI.toast(T('Đã xóa mẫu')); App.back(); }
        API.deleteTemplate(item.key).then(gone, function (e) {
          if (e && e.status === 404) { gone(); return; }   // đã mất ở máy khác: coi như đã xoá
          failToast(e);
        });
      });
    }
    ctx.el.addEventListener('click', function (ev) {
      if (ev.target.closest('[data-template-copy]') && item && item.builtin) {
        PF.haptic.tap();
        F.open('/tools/templates/new', { name: T('{name} (bản sao)', { name: EN && item.builtin ? tplName(item) : (item.name || item.title || 'Mẫu') }), content: item.content || '' });
        return;
      }
      if (ev.target.closest('[data-delete]')) { removeNow(); return; }
      var lb = ev.target.closest('[data-lang]');
      if (lb) { switchLang(lb.getAttribute('data-lang')); return; }
      if (ev.target.closest('[data-lang-reset]')) { switchLang(null); return; }
      if (ev.target.closest('[data-ctx]')) {
        PF.haptic.tap();
        var prev = { client_id: st.client_id, listing_id: st.listing_id }, prevPicked = picked, prevManual = manual;
        pickContext(st, function () {
          if (sameCtx(prev, st)) return;
          if (prev.client_id !== st.client_id) { picked = defaultPick(); manual = false; }   /* lựa chọn tay gắn với khách; đổi căn thì giữ */
          if (!edited) { loader.reload(); return; }
          PF.confirm(UI.addressText('Điền lại sẽ bỏ phần __ADDRESS__ đã sửa trong ô. Tiếp tục?'), function (ok) {
            if (ok) loader.reload(); else { st.client_id = prev.client_id; st.listing_id = prev.listing_id; picked = prevPicked; manual = prevManual; }
          });
        });
      }
    });
    return {
      buttons: function () {
        if (!item || !ta) return {};
        var spec = { main: { text: T('Sao chép tin'), onClick: copyNow } };
        if (PF.canShareText()) spec.secondary = { text: T('Gửi qua Telegram'), onClick: shareNow };
        return spec;
      }
    };
  });
})();
