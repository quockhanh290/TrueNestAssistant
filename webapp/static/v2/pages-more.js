/* TrueNest v2 - các màn xem thêm (chủ yếu CHỈ ĐỌC), mỗi màn có đủ bốn trạng thái qua UI.load:
 * đang tải / rỗng / lỗi mạng (có Thử lại) / hết phiên 401 (không có Thử lại).
 *   /clients/:id/matches     Căn hợp với khách   GET /api/client/<id>/matches   (+ POST /api/share khi bấm Gửi)
 *   /listings/:id/post       Bài đăng            GET /api/post/<id>?lang=       (xem + sao chép; chưa lưu)
 *   /profile/notifications   Cài đặt thông báo   GET + PUT /api/notify/prefs
 *   /profile/upgrade         Nâng cấp gói        GET /api/premium/status + GET /api/trial/<feature>  (chỉ xem)
 *   /xbroker/:id             Đề xuất căn         GET /api/propose/<request_id>  (chỉ xem)
 * Hình dạng dữ liệu lấy từ mã máy chủ (webapp/api.py, webapp/api_clients_deals.py), không từ đặc tả.
 */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, I = UI.ICON, esc = UI.esc;

  function clean(s) { return (!s || s === '—' || s === '-') ? '' : String(s).replace(/^—\s*/, ''); }
  function bedLabel(n) {
    if (n === null || n === undefined || n === '') return '';
    return Number(n) === 0 ? 'Studio' : n + 'PN';
  }
  function head(title, sub) {
    return '<header class="page-head"><h1>' + esc(title) + '</h1></header>' + (sub ? '<p class="row-card__sub page-sub">' + esc(sub) + '</p>' : '');
  }
  function titleOf(l) { return clean(l.title) || [clean(l.bedroom_label), l.district].filter(Boolean).join(' ') || 'Căn chưa có tiêu đề'; }
  function facts(l) {
    var bits = [clean(l.bedroom_label), l.bathrooms ? l.bathrooms + 'WC' : '', l.area_m2 ? l.area_m2 + ' m²' : ''].filter(Boolean);
    return bits.join(' · ');
  }
  function copyText(text, okMsg) {
    var nav = window.navigator;
    if (nav.clipboard && nav.clipboard.writeText) {
      nav.clipboard.writeText(text).then(function () { PF.haptic.success(); UI.toast(okMsg); }, function () { PF.haptic.error(); UI.toast('Không sao chép được'); });
    } else { UI.toast('Thiết bị không cho sao chép tự động'); }
  }
  /* Độ mới của tin: pill chữ theo màu trạng thái (không dùng emoji tròn của API). */
  var FRESH_CLS = { 'Mới': 'pill--good', 'Cần cập nhật': 'pill--warn', 'Cũ': 'pill--warn', 'Rất cũ': 'pill--warn', 'Quá cũ': 'pill--bad' };
  function freshPill(l) {
    if (!l.freshness_label) return '';
    var age = Number(l.age_days);
    return '<span class="pill ' + (FRESH_CLS[l.freshness_label] || '') + '">' + esc(l.freshness_label) + '</span>' +
      (isFinite(age) && l.age_days !== null ? '<span class="pick__age">' + (age < 1 ? 'hôm nay' : Math.floor(age) + ' ngày trước') + '</span>' : '');
  }
  function matchRow(l) {
    var sc = Number(l.match_score);
    if (!isFinite(sc) || l.freshness_label === 'Quá cũ') return '<div class="pick__match">' + freshPill(l) + '</div>';
    var pct = Math.max(0, Math.min(100, Math.round(sc)));
    return '<div class="pick__match"><span class="num">Khớp ' + pct + '</span><span class="meter" aria-hidden="true"><i style="width:' + pct + '%"></i></span>' + freshPill(l) + '</div>';
  }
  function thumb(l) {
    var ph = (l.photo_urls || [])[0];
    return '<span class="pick__img">' + (ph ? '<img src="' + esc(ph) + '" alt="" loading="lazy">' : I.image(24)) + '</span>';
  }
  /** Thẻ căn gọn dùng cho Căn hợp với khách và Đề xuất căn. sel: null = không chọn được. */
  function pickCard(l, sel, extra) {
    var price = UI.fmtPrice(l.price_vnd);
    var href = '/listings/' + encodeURIComponent(l.id);
    var h = '<article class="card pick" data-id="' + esc(l.id) + '">';
    if (sel) h += '<button type="button" class="pick__ring" data-pick="' + esc(l.id) + '" aria-pressed="' + (sel[l.id] ? 'true' : 'false') + '" aria-label="Chọn ' + esc(titleOf(l)) + '"><i>' + I.check(14) + '</i></button>';
    h += '<a class="pick__main' + (sel ? '' : ' pick__main--pad') + '" href="/v2' + href + '" data-go="' + href + '">' + thumb(l) +
      '<span class="pick__body"><span class="card__title">' + esc(titleOf(l)) + '</span>' +
      (price ? '<span class="card__price">' + esc(price) + '/tháng</span>' : '') +
      (facts(l) || l.district ? '<span class="pick__facts">' + esc([facts(l), l.district].filter(Boolean).join(' · ')) + '</span>' : '') +
      matchRow(l) + (extra || '') + '</span></a></article>';
    return h;
  }
  function needChips(c) {
    var chips = [];
    var b = bedLabel(c.bedrooms); if (b) chips.push(b);
    var lo = Number(c.budget_min) || 0, hi = Number(c.budget_max) || 0;
    if (lo && hi) chips.push(UI.fmtPrice(lo).replace(' tr', '') + ' – ' + UI.fmtPrice(hi) + '/tháng');
    else if (hi) chips.push('≤ ' + UI.fmtPrice(hi) + '/tháng');
    else if (lo) chips.push('≥ ' + UI.fmtPrice(lo) + '/tháng');
    if (c.district) chips.push(c.district);
    if (c.property_type) chips.push(c.property_type);
    return chips;
  }
  var CRIT = { bedrooms: 'số phòng ngủ', budget: 'ngân sách', district: 'khu vực', property_type: 'loại nhà' };

  /* =====================================================================
   * Căn hợp với khách
   * ===================================================================== */
  App.route('/clients/:id/matches', function (ctx) {
    var id = ctx.params.id, sel = {}, items = [], clientName = '', includeStale = false, sending = false, handle = null;
    ctx.el.innerHTML = '<div class="content"><div data-head>' + head('Căn hợp với khách') + '</div><div data-body class="stack"></div></div>';
    var headEl = ctx.el.querySelector('[data-head]'), body = ctx.el.querySelector('[data-body]');

    function nSel() { return Object.keys(sel).filter(function (k) { return sel[k]; }).length; }
    function paintSel() {
      Array.prototype.forEach.call(body.querySelectorAll('[data-pick]'), function (b) {
        b.setAttribute('aria-pressed', sel[b.getAttribute('data-pick')] ? 'true' : 'false');
      });
      var all = body.querySelector('[data-all]');
      if (all) all.textContent = nSel() === items.length && items.length ? 'Bỏ chọn tất cả' : 'Chọn tất cả';
      App.refreshChrome();
    }
    function send() {
      if (sending) return;
      var ids = Object.keys(sel).filter(function (k) { return sel[k]; });
      if (!ids.length) return;
      sending = true;
      App.refreshChrome();
      var title = 'Căn cho ' + (clientName || 'khách');
      API.createShare({ listing_ids: ids, title: title, client_id: id }).then(function (r) {
        sending = false;
        App.refreshChrome();
        PF.haptic.success();
        if (!PF.openTelegramShare(r.url, title)) copyText(r.url, 'Đã sao chép liên kết trang chia sẻ');
      }, function (e) {
        sending = false;
        App.refreshChrome();
        PF.haptic.error();
        UI.toast(e.status === 402 ? 'Đã hết lượt thử gửi cho khách. Cần nâng cấp gói.' : (e.message || 'Không tạo được trang chia sẻ'));
      });
    }

    function render(d) {
      var c = d.client || {};
      clientName = c.name || '';
      items = d.items || [];
      sel = {};
      headEl.innerHTML = head('Căn hợp với ' + (c.name || 'khách'));
      var h = '';
      var chips = needChips(c);
      if (chips.length) h += '<div class="chips chips--wrap">' + chips.map(function (x) { return '<span class="chip">' + esc(x) + '</span>'; }).join('') + '</div>';
      else h += '<p class="row-card__sub">Khách này chưa có yêu cầu cụ thể, nên danh sách chỉ xếp theo điểm khớp chung.</p>';
      if (!items.length) {
        h += UI.emptyState('building', 'Chưa có căn khớp', 'Thử nới ngân sách hoặc khu vực của khách. Sửa nhu cầu hiện làm qua bot.');
      } else {
        var limit = 100, total = typeof d.total === 'number' ? d.total : null;
        var count = total !== null && total > items.length ? 'Hiện ' + items.length + ' căn khớp nhất trong ' + total + ' căn' :
          (total === null && items.length === limit ? items.length + '+ căn phù hợp' : items.length + ' căn phù hợp');
        h += '<div class="countbar"><span>' + count + '</span><button type="button" class="linkbtn" data-all>Chọn tất cả</button></div>';
        h += '<div class="list" data-cards>' + items.map(function (l) { return pickCard(l, sel); }).join('') + '</div>';
      }
      var hid = d.hidden || {}, hard = Object.keys(hid.hard || {}).filter(function (k) { return CRIT[k]; }).map(function (k) { return CRIT[k]; });
      var notes = [];
      if (hard.length) notes.push('Đã ẩn các căn không khớp tiêu chí cứng: ' + hard.join(', ') + '.');
      var off = hid.hard && hid.hard.status && Number(hid.hard.status.failed);
      if (off > 0) notes.push(off + ' căn không còn trống (đã thuê hoặc chưa duyệt) bị ẩn.');
      if (Number(hid.stale) > 0) notes.push(hid.stale + ' căn quá cũ (trên 60 ngày chưa xác nhận) đang bị ẩn.');
      if (notes.length) h += '<p class="foot foot--left">' + esc(notes.join(' ')) + '</p>';
      if (Number(hid.stale) > 0 && !includeStale) h += '<button type="button" class="add add--quiet" data-stale>Hiện cả căn cũ</button>';
      return h;
    }
    body.addEventListener('click', function (e) {
      var p = e.target.closest('[data-pick]');
      if (p) { var k = p.getAttribute('data-pick'); PF.haptic.select(); sel[k] = !sel[k]; paintSel(); return; }
      if (e.target.closest('[data-all]')) {
        PF.haptic.select();
        var every = nSel() === items.length;
        items.forEach(function (l) { sel[l.id] = !every; });
        paintSel(); return;
      }
      if (e.target.closest('[data-stale]')) { PF.haptic.tap(); includeStale = true; items = []; sel = {}; App.refreshChrome(); handle.reload(); }
    });
    handle = UI.load(body, function () { return API.clientMatches(id, includeStale); }, render,
      { what: 'danh sách căn hợp', skeletonN: 3, skeletonH: 104, onData: function () { App.refreshChrome(); }, onError: function () { items = []; App.refreshChrome(); } });
    return {
      buttons: function () {
        var n = nSel();
        if (!items.length) return {};
        return { main: { text: n ? 'Gửi ' + n + ' căn đã chọn' : 'Chọn căn để gửi', onClick: send, disabled: !n || sending, loading: sending } };
      }
    };
  });

  /* =====================================================================
   * Bài đăng (xem + sao chép; PUT /api/post/<id> có sẵn ở máy chủ nhưng chưa nối vì màn này chỉ đọc)
   * ===================================================================== */
  var LANGS = [['vi', 'Tiếng Việt'], ['en', 'English'], ['ko', '한국어'], ['zh', '中文'], ['ru', 'Русский']];
  App.route('/listings/:id/post', function (ctx) {
    var id = ctx.params.id, lang = 'vi', langs = [], text = '', handle = null;
    ctx.el.innerHTML = '<div class="content"><div data-head></div><div class="chips chips--scroll noscroll" data-langs role="tablist" aria-label="Ngôn ngữ"></div><div data-body class="stack"></div></div>';
    var headEl = ctx.el.querySelector('[data-head]'), langEl = ctx.el.querySelector('[data-langs]'), body = ctx.el.querySelector('[data-body]');
    headEl.innerHTML = head('Bài đăng');
    API.listing(id).then(function (d) { headEl.innerHTML = head('Bài đăng', titleOf(d)); }, function () { /* tiêu đề phụ, bỏ qua lỗi */ });

    function paintLangs() {
      langEl.innerHTML = LANGS.map(function (l) {
        var has = langs.indexOf(l[0]) >= 0;
        return '<button type="button" class="chip chip--btn" role="tab" data-lang="' + l[0] + '" aria-selected="' + (l[0] === lang) + '" aria-pressed="' + (l[0] === lang) + '">' +
          esc(l[1]) + (has ? '' : '<small class="chip__hint">chưa có</small>') + '</button>';
      }).join('');
    }
    paintLangs();
    langEl.addEventListener('click', function (e) {
      var b = e.target.closest('[data-lang]'); if (!b || b.getAttribute('data-lang') === lang) return;
      PF.haptic.select(); lang = b.getAttribute('data-lang'); text = ''; paintLangs(); App.refreshChrome(); handle.reload();
    });
    function langName() { var f = LANGS.filter(function (l) { return l[0] === lang; })[0]; return f ? f[1] : lang; }

    handle = UI.load(body, function () { return API.post(id, lang); }, function (r) {
      langs = r.langs || [];
      text = r.text || '';
      paintLangs();
      if (!text) {
        return UI.emptyState('doc', 'Chưa có bài ' + langName(),
          'Bài đăng được tạo từ thông tin căn qua bot. Tạo bài trực tiếp trong ứng dụng này chưa có.');
      }
      return '<div class="post-box" tabindex="0">' + esc(text) + '</div>' +
        '<p class="row-card__sub">Bài tạo từ thông tin căn. Sửa và lưu bài hiện làm qua bot.</p>' +
        '<p class="row-card__sub num">' + Array.from(text).length + ' ký tự</p>';
    }, { what: 'bài đăng', skeletonN: 1, skeletonH: 220, onData: function () { App.refreshChrome(); }, onError: function () { text = ''; App.refreshChrome(); } });
    return {
      buttons: function () {
        return text ? { secondary: { text: 'Sao chép', onClick: function () { copyText(text, 'Đã sao chép'); } } } : {};
      }
    };
  });

  /* =====================================================================
   * Cài đặt thông báo (công tắc lưu ngay: PUT /api/notify/prefs {pref, enabled})
   * ===================================================================== */
  var PREF_UI = {
    notify_match: ['users', 'Khi có khách của broker khác khớp căn của bạn'],
    notify_quality: ['alert', 'Khi một tin sắp bị trừ điểm vì quá cũ'],
    notify_trial: ['tag', 'Nhắc trước khi lượt thử miễn phí hết'],
    notify_booking: ['calendar', 'Khi khách đặt lịch qua trang chia sẻ']
  };
  var PREF_LABELS = {
    notify_match: 'Lead phù hợp',
    notify_quality: 'Chất lượng tin',
    notify_trial: 'Lượt dùng thử',
    notify_booking: 'Khách đặt lịch'
  };
  App.route('/profile/notifications', function (ctx) {
    ctx.el.innerHTML = '<div class="content">' + head('Thông báo') + '<div data-body class="stack"></div></div>';
    var body = ctx.el.querySelector('[data-body]');
    UI.load(body, function () { return API.notifyPrefs(); }, function (d) {
      var prefs = d.prefs || [];
      if (!prefs.length) return '';
      return '<div class="group">' + prefs.map(function (p) {
        var meta = PREF_UI[p.key] || ['alert', ''];
        return '<div class="row row--sw" data-row="' + esc(p.key) + '"><span class="ic">' + I[meta[0]](22) + '</span>' +
          '<span class="lb" id="lb-' + esc(p.key) + '">' + esc(PREF_LABELS[p.key] || p.key) + (meta[1] ? '<small>' + esc(meta[1]) + '</small>' : '') + '</span>' +
          '<button type="button" class="switch" role="switch" aria-labelledby="lb-' + esc(p.key) + '" aria-checked="' + (p.enabled ? 'true' : 'false') + '" data-key="' + esc(p.key) + '"><i></i></button></div>';
      }).join('') + '</div><p class="foot foot--left" data-msg role="status">Thông báo gửi qua tin nhắn của bot trong Telegram.</p>';
    }, { what: 'cài đặt thông báo', skeletonN: 4, skeletonH: 56, empty: UI.emptyState('alert', 'Chưa có cài đặt thông báo', 'Máy chủ chưa trả về loại thông báo nào.') });
    var NORMAL = 'Thông báo gửi qua tin nhắn của bot trong Telegram.';
    body.addEventListener('click', function (e) {
      var sw = e.target.closest('.switch'); if (!sw || sw.getAttribute('aria-busy') === 'true') return;
      var msg = body.querySelector('[data-msg]');
      var was = sw.getAttribute('aria-checked') === 'true', now = !was;
      PF.haptic.select();
      sw.setAttribute('aria-checked', String(now)); sw.setAttribute('aria-busy', 'true');
      if (msg) { msg.textContent = NORMAL; msg.classList.remove('is-bad'); }
      API.setNotifyPref(sw.getAttribute('data-key'), now).then(function () {
        sw.removeAttribute('aria-busy'); PF.haptic.success();
      }, function (er) {
        sw.removeAttribute('aria-busy'); sw.setAttribute('aria-checked', String(was)); PF.haptic.error();
        if (msg) { msg.textContent = er && er.status === 401 ? 'Phiên đã hết hạn. Đóng ứng dụng rồi mở lại từ bot.' : 'Chưa lưu được. Thử lại.'; msg.classList.add('is-bad'); }
      });
    });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================
   * Nâng cấp gói (chỉ xem). Gửi yêu cầu: POST /api/premium/request có sẵn nhưng chưa nối (màn chỉ đọc).
   * Quyền lợi chỉ gồm những gì suy ra được từ dữ liệu thật: tính năng nào cần gói nào (GET /api/trial/<feature>).
   * ===================================================================== */
  var TIER = { free: 'Miễn phí', pro: 'Pro', max: 'Max' };
  var RANK = { free: 0, pro: 1, max: 2 };
  var FEATURE = { send2client: 'Gửi trang chia sẻ cho khách không giới hạn', xbroker_match: 'Liên kết broker: trả lời yêu cầu không giới hạn' };
  function vnd(n) { return String(Math.round(Number(n))).replace(/\B(?=(\d{3})+(?!\d))/g, '.') + ' đ'; }
  App.route('/profile/upgrade', function (ctx) {
    ctx.el.innerHTML = '<div class="content">' + head('Nâng cấp gói') + '<div data-body class="stack"></div></div>';
    var body = ctx.el.querySelector('[data-body]');
    UI.load(body, function () {
      return API.premiumStatus().then(function (st) {
        var feats = Object.keys(st.trials || {});
        return Promise.all(feats.map(function (f) {
          return API.trial(f).then(function (t) { return [f, t]; }, function (e) { if (e && e.status === 401) throw e; return [f, null]; });
        })).then(function (pairs) { var req = {}; pairs.forEach(function (p) { if (p[1]) req[p[0]] = p[1].required_tier; }); st.required = req; return st; });
      });
    }, function (st) {
      var cur = st.tier || 'free';
      var h = '';
      h += '<p class="row-card__sub">Gói hiện tại: <b>' + esc(TIER[cur] || cur) + '</b>' + (st.tier_expires_at && cur !== 'free' ? ' · đến ' + esc(UI.fmtDate(st.tier_expires_at)) : '') + '</p>';
      if (st.pending) h += '<p class="notice notice--info">Yêu cầu nâng cấp ' + esc(TIER[st.pending.tier] || st.pending.tier) + ' đang chờ duyệt' + (st.pending.created_at ? ' (gửi ' + esc(UI.fmtDate(st.pending.created_at)) + ')' : '') + '.</p>';
      h += '<div class="stack">' + (st.plans || []).map(function (pl) {
        var lines = Object.keys(st.required || {}).filter(function (f) { return FEATURE[f] && (RANK[st.required[f]] || 99) <= (RANK[pl.tier] || 0); })
          .map(function (f) { return FEATURE[f]; });
        return '<article class="card plan' + (pl.tier === cur ? ' is-cur' : '') + '"><div class="row-card__top"><h2 class="row-card__name">' + esc(TIER[pl.tier] || pl.tier) + '</h2>' +
          (pl.price_vnd ? '<span class="price-lg">' + esc(vnd(pl.price_vnd)) + '<small>/tháng</small></span>' : '<span class="pill">Liên hệ</span>') + '</div>' +
          (lines.length ? '<ul class="ticks">' + lines.map(function (x) { return '<li>' + I.check(16) + '<span>' + esc(x) + '</span></li>'; }).join('') + '</ul>' : '') + '</article>';
      }).join('') + '</div>';
      var tr = Object.keys(st.trials || {}).filter(function (f) { return FEATURE[f]; });
      if (tr.length) {
        h += '<h2 class="section-label">Lượt thử của bạn</h2><div class="group">' + tr.map(function (f) {
          var t = st.trials[f], val = t.remaining === -1 ? 'Không giới hạn' : 'còn ' + t.remaining + '/' + t.limit + ' lượt';
          return '<div class="row row--info"><span class="lb">' + esc(FEATURE[f].replace(' không giới hạn', '').replace(': trả lời yêu cầu', '')) + '</span><span class="val">' + esc(val) + '</span></div>';
        }).join('') + '</div>';
      }
      h += '<p class="foot foot--left">Yêu cầu nâng cấp được duyệt thủ công. Hiện gửi yêu cầu bằng lệnh /premium trong bot; nút gửi ngay trong ứng dụng này chưa nối.</p>';
      return h;
    }, { what: 'thông tin gói', skeletonN: 3, skeletonH: 110 });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================
   * Đề xuất căn cho một yêu cầu liên broker (chỉ xem; nhả chỗ qua POST /api/propose/<id>/release)
   * ===================================================================== */
  App.route('/xbroker/:id', function (ctx) {
    var id = ctx.params.id, releasing = false, handle = null;
    ctx.el.innerHTML = '<div class="content">' + head('Đề xuất căn') + '<div data-body class="stack"></div></div>';
    var body = ctx.el.querySelector('[data-body]');
    UI.load(body, function () { return API.propose(id); }, function (d) {
      var rq = d.request || {}, rr = rq.requirements || {}, now = Date.now() / 1000;
      var h = '';
      var chips = needChips(rr);
      h += '<div class="card row-card"><h2 class="row-card__name">' + esc(rq.summary || 'Yêu cầu từ broker khác') + '</h2>' +
        (chips.length || rq.urgency === 'urgent' ? '<div class="chips chips--wrap">' + chips.map(function (x) { return '<span class="chip">' + esc(x) + '</span>'; }).join('') +
          (rq.urgency === 'urgent' ? '<span class="pill pill--bad">Gấp</span>' : '') + '</div>' : '');
      if (rq.expired) h += '<p class="row-card__sub"><span class="pill pill--bad">Đã hết hạn</span></p>';
      else if (rq.expires_at) {
        var hrs = Math.max(0, Math.round((rq.expires_at - now) / 3600));
        h += '<p class="row-card__sub">Hết hạn sau ' + (hrs >= 48 ? Math.round(hrs / 24) + ' ngày' : hrs + ' giờ') + '</p>';
      }
      if (d.has_slot) h += '<p class="row-card__sub">Bạn đang giữ chỗ trả lời yêu cầu này.</p>';
      else if (!rq.expired) h += '<p class="row-card__sub">Bạn chưa giữ chỗ trả lời yêu cầu này.</p>';
      h += '</div>';
      var cd = Number(d.propose_cooldown_until) || 0;
      if (cd > now) h += '<p class="notice notice--bad">Tạm khoá đề xuất đến ' + esc(UI.fmtDate(cd)) + '.</p>';
      if (d.can_release) h += '<button type="button" class="add add--quiet" data-release ' + (releasing ? 'disabled' : '') + '>Nhả chỗ đã giữ</button>';
      var ls = d.listings || [], done = {};
      (d.already_submitted || []).forEach(function (x) { done[x] = true; });
      if (!ls.length) {
        h += UI.emptyState('building', 'Chưa có căn nào khớp', 'Cập nhật căn hoặc thêm căn mới để đề xuất.',
          '<a class="add" href="/v2/listings" data-go="/listings">Mở Căn hộ</a>');
      } else {
        h += '<div class="countbar"><span>' + ls.length + ' căn khớp</span>' + (d.max_listings ? '<span>Tối đa chọn ' + d.max_listings + ' căn</span>' : '') + '</div>';
        h += '<div class="list">' + ls.slice(0, 30).map(function (l) { return pickCard(l, null, done[l.id] ? '<span class="pill pill--good">Đã gửi</span>' : ''); }).join('') + '</div>';
        if (ls.length > 30) h += '<p class="foot foot--left">Hiện 30 căn khớp nhất trong ' + ls.length + ' căn.</p>';
      }
      var fs = d.failed_summary || {}, hard = Object.keys(fs).filter(function (k) { return CRIT[k]; }).map(function (k) { return CRIT[k]; });
      var notes = [];
      if (hard.length) notes.push('Đã ẩn các căn không khớp tiêu chí cứng: ' + hard.join(', ') + '.');
      var off = fs.status && Number(fs.status.failed);
      if (off > 0) notes.push(off + ' căn không còn trống bị ẩn.');
      if (Number(d.stale_count) > 0) notes.push(d.stale_count + ' căn quá cũ (trên 60 ngày) bị ẩn.');
      if (notes.length) h += '<p class="foot foot--left">' + esc(notes.join(' ')) + '</p>';
      h += '<p class="foot foot--left">Gửi đề xuất hiện làm qua bot; nút gửi trong ứng dụng này chưa nối.</p>';
      return h;
    }, { what: 'đề xuất căn', skeletonN: 3, skeletonH: 104 });
    body.addEventListener('click', function (e) {
      var button = e.target.closest('[data-release]');
      if (!button || releasing) return;
      PF.haptic.tap();
      PF.confirm('Nhả chỗ đã giữ cho broker khác?', function (ok) {
        if (!ok || releasing) return;
        releasing = true;
        button.disabled = true;
        API.releasePropose(id).then(function (r) {
          releasing = false;
          if (r.released) { PF.haptic.success(); UI.toast('Đã nhả chỗ đã giữ'); }
          handle.reload();
        }, function (e) {
          releasing = false;
          PF.haptic.error();
          UI.toast(e.message || 'Không nhả được chỗ đã giữ');
        });
      });
    });
    return { buttons: function () { return {}; } };
  });
})();
