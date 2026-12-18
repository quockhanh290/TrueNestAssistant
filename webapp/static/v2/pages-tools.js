/* TrueNest v2 - Công cụ và Mẫu tin nhắn (docs/design/templates-marketing-2026-10-18.md mục 2, 6, 7 lượt 3).
 *   /tools                          Công cụ: hai dòng (Mẫu tin nhắn, Bài đăng sẵn)                            GET /api/templates (chỉ để đếm)
 *   /tools/marketing                Bài đăng sẵn: thẻ căn có ảnh + ngôn ngữ đã có + Sao chép bài tiếng Việt   GET /api/posts
 *   /tools/templates                Danh sách mẫu: thanh ngữ cảnh, mẫu có sẵn, mẫu của bạn, nút Sao chép trên từng dòng
 *   /tools/templates/new            Thêm mẫu (MainButton "Lưu mẫu")                                           POST /api/templates
 *   /tools/templates/:key           Chi tiết mẫu: ô chữ lớn đã điền (sửa tay không lưu), MainButton "Sao chép tin"
 *   /tools/templates/:id/edit       Sửa mẫu riêng                                                            PUT /api/template/<id>; xoá: POST /api/template/<id>/delete
 * Luật điền chỗ cần điền nằm hoàn toàn ở máy chủ (templates_core.py); trang này chỉ vẽ lại kết quả `filled` và tô các [chỗ cần điền].
 * Đăng ký "new" TRƯỚC ":key" để /tools/templates/new không bị hiểu là một khoá mẫu.
 * Không gọi fetch, không đọc đối tượng nền tảng hay địa chỉ trang: API qua api2.js, nút gốc/rung/sao chép qua platform.js.
 */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, F = window.TrueNestForms, I = UI.ICON, esc = UI.esc;
  var doc = window.document;

  /* Tăng sau mỗi lần thêm/sửa/xoá để các trang đang nằm dưới trong ngăn xếp tự tải lại khi hiện lại. */

  /* ---------- tiện ích ---------- */
  var BLANK_RE = /\[[^\[\]]+\]/g;
  var MARK = 'background:color-mix(in srgb,var(--st-urgent) 22%,transparent);border-radius:4px;color:inherit';
  function blanksOf(text) {
    var out = [], found = String(text || '').match(BLANK_RE) || [];
    found.forEach(function (b) { if (out.indexOf(b) < 0) out.push(b); });
    return out;
  }
  /** Thoát HTML rồi tô nền các [chỗ cần điền] (dấu ngoặc vuông không bị thoát nên khớp được sau esc). */
  function hl(text) { return esc(text).replace(BLANK_RE, function (m) { return '<mark style="' + MARK + '">' + m + '</mark>'; }); }
  var LOOK = {
    chao: ['userPlus', 'blue'], baogia: ['wallet', 'green'], hen: ['calendar', 'purple'], thuongluong: ['users', 'teal'],
    sauxem: ['eye', 'purple'], chot: ['lock', 'green'], dathue: ['building', 'orange'], imlang: ['clock', 'blue']
  };
  function look(it) { return LOOK[it.key] || ['doc', it.builtin ? 'orange' : UI.accOf(it.key)]; }
  function detailPath(key) { return '/tools/templates/' + encodeURIComponent(key); }
  function blankPill(text) {
    var n = blanksOf(text).length;
    return n ? UI.pill('Còn ' + n + ' chỗ cần điền', 'rented') : UI.pill('Sẵn sàng gửi', 'open', 'check');
  }
  function clean(s) { return (!s || s === '—' || s === '-') ? '' : String(s); }
  function copyDone(ok, text) {
    if (ok) {
      PF.haptic.success();
      var n = blanksOf(text).length;
      UI.toast(n ? 'Đã sao chép. Còn ' + n + ' chỗ cần điền.' : 'Đã sao chép');
    } else {
      PF.haptic.error();
      UI.toast('Không sao chép tự động được. Nhấn giữ vào chữ để sao chép.');
    }
  }
  function sameCtx(a, b) { return a.client_id === b.client_id && a.listing_id === b.listing_id; }

  /* ---------- thanh ngữ cảnh: "Điền cho: Khách X · 2PN Sơn Trà 12tr" ---------- */
  function ctxRow(c, st) {
    var cl = c && c.client, li = c && c.listing, o = { btn: 'data-ctx', chev: true };
    if (!c && (st.client_id || st.listing_id)) {
      o.icon = 'user'; o.acc = 'blue';
      o.label = 'Điền cho: khách hoặc căn đã chọn';
      o.sub = 'Chưa tải được. Bấm Thử lại ở dưới.';
    } else if (cl) {
      o.avatar = cl.name || 'Khách';
      o.label = 'Điền cho: ' + (cl.name || 'Khách') + (li ? ' · ' + li.label : '');
      o.sub = li ? (c.listing_source === 'last_viewed' ? 'Căn khách xem gần nhất' : 'Căn đã chọn') : 'Khách chưa xem căn nào. Giá, khu vực, số phòng để [ ]';
    } else if (li) {
      o.icon = 'building'; o.acc = 'orange';
      o.label = 'Điền cho: ' + li.label;
      o.sub = 'Chưa chọn khách. Tên khách để [ ]';
    } else if (st.client_id) {
      o.icon = 'alert'; o.acc = 'red';
      o.label = 'Không tìm thấy khách này';
      o.sub = 'Chỗ cần điền sẽ để [ ]. Bấm để chọn lại.';
    } else {
      o.icon = 'user'; o.acc = 'blue';
      o.label = 'Chưa chọn khách';
      o.sub = 'Chỗ cần điền sẽ để [ ]. Bấm để chọn khách hoặc căn.';
    }
    return UI.row(o);
  }
  function ctxSkeleton() { return UI.skRows(1, 'av'); }

  /* ---------- bảng chọn khách / căn (từ dưới lên) ---------- */
  function pickContext(st, done) {
    UI.sheet('Điền cho', function (body, sh) {
      var tab = 'client', seq = 0, timer = null;
      function tabs() {
        return '<div style="display:flex;gap:8px;margin-bottom:12px" role="tablist">' +
          UI.chip('Khách', { on: tab === 'client', attrs: 'role="tab" aria-selected="' + (tab === 'client') + '" data-tab="client"' }) +
          UI.chip('Căn', { on: tab === 'listing', attrs: 'role="tab" aria-selected="' + (tab === 'listing') + '" data-tab="listing"' }) + '</div>';
      }
      function paintClients(pane) {
        UI.load(pane, function () { return API.clients(); }, function (data) {
          var cs = data.clients || [];
          if (!cs.length) return '';
          var h = st.client_id ? UI.row({ btn: 'data-pc=""', icon: 'close', danger: true, label: 'Không chọn khách', sub: 'Tên khách để [ ]' }) : '';
          h += cs.map(function (c) {
            return UI.row({ btn: 'data-pc="' + esc(c.id) + '" data-pn="' + esc(c.name || '') + '"', avatar: c.name || 'Khách', label: c.name || 'Khách', sub: clean(c.req_summary),
              pill: c.id === st.client_id ? UI.pill('Đang chọn', 'soon') : '' });
          }).join('');
          return UI.rows([h]);
        }, {
          what: 'danh sách khách', skeleton: UI.skRows(4, 'av'),
          empty: UI.emptyState('users', 'Chưa có khách nào', 'Thêm khách trước, rồi quay lại chọn.', '<a class="tn-btn" href="/v2/clients/new" data-go="/clients/new">' + I.plus(16) + 'Thêm khách</a>')
        });
      }
      function paintListings(pane) {
        pane.innerHTML = '<label class="tn-search">' + I.search(18) + '<input type="search" placeholder="Tìm theo tên, khu vực…" aria-label="Tìm căn" autocomplete="off" data-q></label><div data-res style="margin-top:10px"></div>';
        var res = pane.querySelector('[data-res]'), q = pane.querySelector('[data-q]');
        function run() {
          var my = ++seq;
          res.innerHTML = UI.skRows(3, 'tile');
          API.listings({ q: q.value.trim(), limit: 30 }).then(function (r) {
            if (my !== seq) return;
            var items = (r.items || []).filter(function (l) { return l.status !== 'deleted'; });
            var h = st.listing_id ? UI.row({ btn: 'data-pl=""', icon: 'close', danger: true, label: 'Không chọn căn', sub: 'Dùng căn khách xem gần nhất' }) : '';
            h += items.map(function (l) {
              var sub = [UI.fmtPrice(l.price_vnd) ? UI.fmtPrice(l.price_vnd) + '/tháng' : '', l.district || ''].filter(Boolean).join(' · ');
              return UI.row({ btn: 'data-pl="' + esc(l.id) + '"', icon: 'building', label: UI.listingTitle(l), sub: sub, pill: l.id === st.listing_id ? UI.pill('Đang chọn', 'soon') : '' });
            }).join('');
            res.innerHTML = items.length || h ? UI.rows([h]) : UI.emptyState('building', q.value.trim() ? 'Không có căn nào khớp' : 'Chưa có căn nào', q.value.trim() ? 'Thử đổi từ khóa.' : 'Thêm căn trước, rồi quay lại chọn.');
          }, function (e) {
            if (my !== seq) return;
            res.innerHTML = UI.errorState(e, 'danh sách căn');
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
        var t = ev.target.closest('[data-tab]');
        if (t) { PF.haptic.select(); tab = t.getAttribute('data-tab'); paint(); return; }
        var pc = ev.target.closest('[data-pc]');
        if (pc) { PF.haptic.select(); st.client_id = pc.getAttribute('data-pc'); st.listing_id = ''; sh.close(); done(); return; }
        var pl = ev.target.closest('[data-pl]');
        if (pl) { PF.haptic.select(); st.listing_id = pl.getAttribute('data-pl'); sh.close(); done(); }
      });
      paint();
    });
  }

  /* =====================================================================
   * Công cụ
   * ===================================================================== */
  function toolRows(counts) {
    return UI.rows([
      UI.row({ to: '/tools/templates', icon: 'doc', label: 'Mẫu tin nhắn', sub: counts || 'Mẫu tin nhắn thường gửi cho khách, tự điền thông tin khách và căn' }),
      UI.row({ to: '/tools/marketing', icon: 'image', label: 'Bài đăng sẵn', sub: 'Bài đăng của các căn đang cho thuê, sao chép để đăng vào nhóm' })
    ]);
  }
  App.route('/tools', 'Công cụ', function (ctx) {
    var data = null, loader;
    ctx.el.innerHTML = UI.tnPage('Công cụ', '<div data-body style="padding-top:12px"></div>');
    loader = UI.load(ctx.el.querySelector('[data-body]'), function () { return API.templates(); }, function (d) {
      var items = d.items || [], builtin = items.filter(function (x) { return x.builtin; }).length;
      return toolRows(builtin + ' mẫu có sẵn · ' + (items.length - builtin) + ' mẫu riêng');
    }, {
      what: 'công cụ', skeleton: UI.skWrap(UI.skRows(2, 'tile')),
      onData: function (d) { data = d; },
      /* Lỗi mạng: vẫn hiện hai dòng, chỉ bỏ con số. 401: trạng thái hết phiên như các màn khác. */
      errorHtml: function (e) {
        if (e && e.status === 401) return UI.errorState(e, 'công cụ');
        return toolRows('') + '<div class="tn-card" style="margin-top:12px" role="alert">' + UI.note('alert', UI.errorText(e), true) + '</div>';
      }
    });
    return {
      buttons: function () { return {}; },
      onShow: function () {}
    };
  });

  /* =====================================================================
   * Bài đăng sẵn (GET /api/posts) - thay dòng "Bộ marketing / Sắp có"
   *   items[]: listing_id, title, price (chữ "12 tr"), price_vnd, district, cover (ảnh công khai hoặc null), status, langs[] (vi trước), vi_text, confirmed_at.
   *   Chạm thẻ -> màn Bài đăng của căn (/listings/:id/post, tạo / sửa / sao chép từng ngôn ngữ). Nút Sao chép lấy vi_text.
   *   Không có MainButton (danh sách); đủ bốn trạng thái qua UI.load.
   * ===================================================================== */
  var LANG_TAG = { vi: 'VI', en: 'EN', ko: 'KO', zh: 'ZH', ru: 'RU' };
  function postCard(p) {
    var path = '/listings/' + encodeURIComponent(p.listing_id), langs = p.langs || [];
    var photo = UI.listingPhoto({ id: p.listing_id, photos: p.cover ? [{ id: 'cover', web_url: p.cover, thumbnail: p.cover }] : [], photo_count: 0 }, 'tn-ph', UI.listingStatus({ status: p.status, confirmed_at: p.confirmed_at }), true);
    var price = UI.fmtPrice(p.price_vnd) || clean(p.price);
    var tags = langs.length ? '<span class="tn-pp__langs">' + langs.map(function (l, i) { return '<span class="tn-tg' + (i === 0 ? ' tn-tg--hl' : '') + '">' + esc(LANG_TAG[l] || String(l).toUpperCase()) + '</span>'; }).join('') + '</span>'
      : '<span class="tn-pp__langs"><span class="tn-tg tn-tg--warn">Chưa có bài</span></span>';
    var prev = p.vi_text ? '<span class="tn-row__sub" style="display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:13px;line-height:18px;white-space:normal">' + esc(p.vi_text) + '</span>' : '';
    var act = p.vi_text
      ? '<button type="button" class="tn-btn tn-btn--soft" data-copy="' + esc(p.listing_id) + '">' + I.link(16) + 'Sao chép bài tiếng Việt</button>'
      : '';   /* chưa có bài: không hàng nút; chạm cả thẻ mở màn Bài đăng để tạo (luật dòng không hàng nút) */
    return '<article class="tn-card tn-sh tn-pp"><a class="tn-pk__main" href="/v2' + path + '/post" data-go="' + path + '/post">' + photo +
      '<span class="tn-pk__b">' + (price ? '<span class="tn-price">' + esc(price) + ' <small>/tháng</small></span>' : '<span class="tn-price tn-price--none">Chưa có giá</span>') +
      '<span class="tn-pk__t">' + esc(clean(p.title) || 'Căn chưa có tiêu đề') + '</span>' +
      (p.district ? '<span class="tn-pk__f">' + I.pin(12) + esc(p.district) + '</span>' : '') + tags + '</span></a>' + prev +
      (act ? '<div class="tn-sh__act tn-sh__act--1">' + act + '</div>' : '') + '</article>';
  }
  function postSkeleton() {
    var one = '<div class="tn-card tn-sh tn-pp"><div class="tn-pk__main">' + UI.sb('88px', 88, 'border-radius:10px;flex:none') + '<span class="tn-pk__b">' + UI.sb('40%', 20) + UI.sb('80%', 14) + UI.sb('50%', 12) + '</span></div>' + UI.sb('100%', 36) + '</div>';
    return UI.skWrap('<div class="tn-list">' + one + one + one + '</div>');
  }
  App.route('/tools/marketing', 'Bài đăng sẵn', function (ctx) {
    var items = [];
    ctx.el.innerHTML = UI.tnPage('Bài đăng sẵn', '<div data-body style="padding-top:12px"></div>');
    UI.load(ctx.el.querySelector('[data-body]'), function () { return API.posts(); }, function (d) {
      items = d.items || [];
      if (!items.length) return '';
      var withText = items.filter(function (p) { return p.vi_text; }).length;
      return UI.countLine('<b>' + items.length + ' căn</b> · ' + withText + ' đã có bài tiếng Việt') +
        '<div class="tn-list">' + items.map(postCard).join('') + '</div>';
    }, {
      what: 'bài đăng sẵn', skeleton: postSkeleton(),
      /* Không lẫn lỗi tải với danh sách rỗng; 401 giữ đúng màn hết phiên của UI chung. */
      errorHtml: function (e) {
        var kind = UI.failKind(e);
        return kind === '401' ? UI.errorState(e, 'bài đăng sẵn') : UI.errorState(e, 'bài đăng sẵn');
      },
      empty: UI.emptyState('image', 'Chưa có căn nào để lên bài', `Bài đăng chỉ có cho các căn đang cho thuê của ${UI.address()}. Thêm căn, rồi tạo bài đăng cho căn đó.`,
        '<a class="tn-btn" href="/v2/listings" data-go="/listings">Mở danh sách căn</a>')
    });
    ctx.el.addEventListener('click', function (ev) {
      var cp = ev.target.closest('[data-copy]'); if (!cp) return;
      var it = items.filter(function (x) { return x.listing_id === cp.getAttribute('data-copy'); })[0];
      if (!it || !it.vi_text) return;
      PF.haptic.tap();
      PF.copyText(it.vi_text).then(function (ok) {
        if (ok) { PF.haptic.success(); UI.toast('Đã sao chép bài đăng'); }
        else { PF.haptic.error(); UI.toast('Không sao chép tự động được. Mở bài đăng rồi nhấn giữ vào chữ để sao chép.'); }
      });
    });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================
   * Danh sách mẫu
   * ===================================================================== */
  function listRow(it) {
    var lk = look(it), prev = 'display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:13px;line-height:18px;margin-top:2px';
    // Khanh 08/11: giữ nút Sao chép trên từng dòng như một ngoại lệ đã duyệt.
    return '<div class="tn-rowx">' +
      '<a class="tn-row" href="/v2' + detailPath(it.key) + '" data-open="' + esc(it.key) + '">' + UI.tile(lk[0], lk[1], 36, 20) +
      '<span class="tn-row__lb"><b style="font-weight:600">' + esc(it.title || it.name) + '</b><span class="tn-row__sub" style="' + prev + '">' + hl(it.filled) + '</span>' +
      '<span style="display:block;margin-top:6px">' + blankPill(it.filled) + '</span></span></a>' +
      '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-copy="' + esc(it.key) + '" style="flex:none;margin-right:12px" aria-label="Sao chép mẫu ' + esc(it.title || it.name) + '">Sao chép</button></div>';
  }
  function listSkeleton() {
    var one = '<div class="tn-row">' + UI.sb('36px', 36, 'border-radius:9px;flex:none') + '<span class="tn-row__lb">' + UI.sb('45%', 14) + UI.sb('92%', 12, 'margin-top:8px') + UI.sb('70%', 12, 'margin-top:6px') + UI.sb('30%', 16, 'margin-top:8px;border-radius:999px') + '</span></div>';
    return UI.skWrap(UI.rows([ctxSkeleton()]) + '<div style="height:14px"></div>' + UI.rows([one + one + one + one]));
  }

  App.route('/tools/templates', 'Mẫu tin nhắn', function (ctx) {
    var pre = F.take(ctx.path), q = ctx.query || {};
    var st = { client_id: pre.client_id || q.client || '', listing_id: pre.listing_id || q.listing || '' };
    var data = null, loader;
    ctx.el.innerHTML = UI.tnPage('Mẫu tin nhắn', '<div data-body style="padding-top:12px"></div>');
    loader = UI.load(ctx.el.querySelector('[data-body]'), function () { return API.templates(st.client_id, st.listing_id); }, function (d) {
      var items = d.items || [], mine = items.filter(function (x) { return !x.builtin; }), builtin = items.filter(function (x) { return x.builtin; });
      var lim = d.limits || {}, full = lim.custom_max && lim.custom_count >= lim.custom_max;
      var h = UI.rows([ctxRow(d.context, st)]);
      h += UI.sec('Mẫu có sẵn', '<span class="tn-sec__n">' + builtin.length + '</span>') + UI.rows([builtin.map(listRow).join('')]);
      h += UI.sec(`Mẫu của ${UI.address()}`, '<span class="tn-sec__n">' + mine.length + '</span>');
      if (mine.length) h += UI.rows([mine.map(listRow).join('')]);
      else h += '<div class="tn-card">' + UI.note('doc', UI.addressText('__ADDRESS__ chưa có mẫu riêng. Mẫu riêng giúp gửi nhanh câu __ADDRESS__ hay dùng.')) + (full ? '' : '<div style="padding:0 12px 12px">' + UI.softLink('/tools/templates/new', 'plus', 'Thêm mẫu') + '</div>') + '</div>';
      if (mine.length && !full) h += '<p style="margin:12px 4px 0">' + UI.softLink('/tools/templates/new', 'plus', 'Thêm mẫu') + '</p>';
      if (full) h += '<p class="tn-hint" style="margin:10px 4px 0">Đã đạt giới hạn ' + esc(lim.custom_max) + ' mẫu riêng. Xóa một mẫu để thêm mẫu mới.</p>';
      return h;
    }, {
      what: 'danh sách mẫu', skeleton: listSkeleton(),
      onData: function (d) { data = d; },
      errorHtml: function (e) {
        if (e && e.status === 401) return UI.errorState(e, 'danh sách mẫu');
        return UI.errorState(e, 'danh sách mẫu');
      }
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
    return {
      buttons: function () { return {}; },
      onShow: function () {}
    };
  });

  /* =====================================================================
   * Thêm mẫu / Sửa mẫu
   * ===================================================================== */
  var PLACEHOLDERS = [['Tên khách', '{client_name}'], [`Tên ${UI.address()}`, '{broker_name}'], ['Số phòng', '{bedrooms}'], ['Khu vực', '{district}'], ['Giá', '{price}'], ['Giờ', '{time}'], ['Ngày', '{date}']];
  var LABEL_OF = {};
  PLACEHOLDERS.forEach(function (p) { LABEL_OF[p[1]] = p[0]; });
  var NAME_MAX = 60, CONTENT_MAX = 2000;

  /** Xem trước: chỉ tô màu chỗ cần điền ({client_name} -> "Tên khách"), không điền thật (luật điền chỉ có ở máy chủ). */
  function previewHtml(text) {
    if (!String(text || '').trim()) return '<span class="tn-hint">Nội dung mẫu sẽ hiện ở đây.</span>';
    var bad = [];
    var html = esc(text).replace(/\{([^{}]+)\}/g, function (m) {
      if (LABEL_OF[m]) return '<mark style="background:var(--c-accent-soft);color:var(--c-accent-text);border-radius:4px;padding:0 3px">' + esc(LABEL_OF[m]) + '</mark>';
      if (bad.indexOf(m) < 0) bad.push(m);
      return '<mark style="background:var(--c-bad-soft);color:var(--c-bad);border-radius:4px;padding:0 3px">' + m + '</mark>';
    });
    return '<div style="white-space:pre-wrap;overflow-wrap:anywhere">' + html + '</div>' +
      (bad.length ? '<p style="margin:8px 0 0;color:var(--c-bad);font-size:13px;line-height:18px">Chỗ cần điền lạ: ' + esc(bad.join(', ')) + '. Mẫu có chỗ cần điền lạ sẽ không lưu được.</p>' : '');
  }
  function counter(len, max) { return len.toLocaleString('vi-VN') + '/' + max.toLocaleString('vi-VN'); }

  function formSections() {
    return [{ fields: [
      { name: 'name', label: 'Tên mẫu', type: 'text', required: true, maxlength: NAME_MAX, placeholder: 'Ví dụ: Nhắc lịch xem nhà' },
      { name: 'content', label: 'Nội dung', type: 'textarea', required: true, rows: 7, placeholder: `Viết câu ${UI.address()} hay gửi. Bấm nhãn bên dưới để chèn chỗ cần điền như tên khách, giá, giờ hẹn.` }
    ] }];
  }
  function formFooter() {
    return UI.sec('Chèn chỗ cần điền') + '<div class="tn-card" style="padding:12px"><div style="display:flex;flex-wrap:wrap;gap:8px" data-ins-list>' +
      PLACEHOLDERS.map(function (p) { return UI.chip(p[0], { attrs: 'data-ins="' + p[1] + '" aria-label="Chèn ' + p[0] + '" style="background:var(--c-chip-bg);color:var(--c-accent)"' }); }).join('') +
      '</div><p class="tn-hint" style="margin:10px 0 0">Bấm nhãn để chèn vào vị trí con trỏ. Khi dùng, nhãn được thay bằng thông tin thật của khách và căn.</p></div>' +
      UI.sec('Xem trước') + '<div class="tn-card tn-text" data-preview></div>' +
      '<p class="tn-hint" style="margin:8px 4px 0">Chỉ tô màu các chỗ cần điền. Câu điền thật xem ở trang chi tiết sau khi lưu.</p>';
  }
  function formAfterPaint(root) {
    var ta = root.querySelector('textarea[name="content"]'), nm = root.querySelector('input[name="name"]');
    var prev = root.querySelector('[data-preview]'), chips = root.querySelector('[data-ins-list]');
    if (!ta || !nm) return;
    var caret = null;
    function hint(name, len, max) {
      var h = root.querySelector('[data-hint="' + name + '"]'); if (!h) return;
      h.textContent = counter(len, max); h.hidden = false; h.style.color = len > max ? 'var(--c-bad)' : '';
    }
    function sync() { hint('name', nm.value.length, NAME_MAX); hint('content', ta.value.length, CONTENT_MAX); if (prev) prev.innerHTML = previewHtml(ta.value); }
    function mark() { caret = [ta.selectionStart, ta.selectionEnd]; }
    ['input', 'keyup', 'click', 'focus', 'select', 'blur'].forEach(function (n) { ta.addEventListener(n, mark); });
    ta.addEventListener('input', sync); nm.addEventListener('input', sync);
    if (chips) {
      chips.addEventListener('mousedown', function (e) { if (e.target.closest('[data-ins]')) e.preventDefault(); });   // giữ con trỏ trong ô nội dung
      chips.addEventListener('click', function (e) {
        var b = e.target.closest('[data-ins]'); if (!b) return;
        var tag = b.getAttribute('data-ins'), v = ta.value, at = caret || [v.length, v.length];
        ta.value = v.slice(0, at[0]) + tag + v.slice(at[1]);
        var pos = at[0] + tag.length; caret = [pos, pos];
        PF.haptic.select();
        ta.dispatchEvent(new window.Event('input', { bubbles: true }));   // forms.js nhận giá trị mới + trạng thái "chưa lưu"
        try { ta.focus(); ta.setSelectionRange(pos, pos); } catch (err) { /* bỏ qua */ }
      });
    }
    sync();
  }
  function formValidate(values) {
    var errs = {};
    if (String(values.name || '').length > NAME_MAX) errs.name = 'Tối đa ' + NAME_MAX + ' ký tự';
    if (String(values.content || '').length > CONTENT_MAX) errs.content = 'Tối đa 2.000 ký tự';
    return errs;
  }
  function savedCard(res) { return F.doneCard('check', 'green', 'Đã lưu mẫu', esc((res.item && res.item.title) || 'Mẫu')); }
  /** Lỗi của máy chủ ở dạng câu tiếng Việt cho từng ô (forms.js chưa biết các lý do too_long, unknown_placeholder). Trả true = đã xử lý. */
  function saveConflict(e, api) {
    var d = (e && e.data) || {};
    if (e.status === 409 && e.code === 'limit_reached') { api.banner('bad', 'Đã đủ số mẫu riêng', UI.errorText(e)); return true; }
    if (e.status !== 400 || e.code !== 'bad_field') return false;
    var list = (d.fields && d.fields.length) ? d.fields : [{ field: d.field, reason: d.reason }], shown = 0;
    list.forEach(function (it) {
      var row = fieldRow(it.field), box = fieldErr(it.field);
      if (!row || !box) return;
      var text = it.reason === 'required' ? 'Bắt buộc nhập'
        : it.reason === 'too_long' ? (it.field === 'name' ? 'Tối đa ' + NAME_MAX + ' ký tự' : 'Tối đa 2.000 ký tự')
        : it.reason === 'unknown_placeholder' ? 'Chỗ cần điền lạ: ' + ((d.values || []).join(', ') || 'không nhận ra') + '. Dùng nhãn bên dưới để chèn chỗ cần điền.'
        : UI.errorText(e);
      row.classList.add('is-bad'); box.innerHTML = '<span>' + esc(text) + '</span>'; box.hidden = false; shown++;
    });
    if (!shown) return false;
    api.banner('bad', shown > 1 ? 'Có ' + shown + ' ô cần sửa' : 'Có 1 ô cần sửa', 'Sửa các ô màu đỏ rồi bấm lại Lưu mẫu.');
    return true;
  }
  function fieldRow(name) { return doc.querySelector('[data-row="' + name + '"]'); }
  function fieldErr(name) { return doc.querySelector('[data-err="' + name + '"]'); }

  App.route('/tools/templates/new', 'Thêm mẫu', function (ctx) {
    return F.create(ctx, {
      title: 'Thêm mẫu', mainText: 'Lưu mẫu', what: 'form thêm mẫu', requireChange: true,
      sections: formSections(), footer: formFooter, afterPaint: formAfterPaint, validate: formValidate, onConflict: saveConflict,
      values: { name: '', content: '' },
      build: function (v) { return { name: String(v.name).trim(), content: String(v.content).trim() }; },
      send: function (body, key) { return API.createTemplate(body, key); },
      renderDone: savedCard,
      afterDone: function (res) {
        UI.toast('Đã lưu mẫu');
        App.replace(detailPath(res.item.key));
      },
      doneButtons: function (res) { return { main: { text: 'Xem mẫu', onClick: function () { App.replace(detailPath(res.item.key)); } } }; }
    });
  });

  App.route('/tools/templates/:id/edit', 'Sửa mẫu', function (ctx) {
    var id = ctx.params.id;
    return F.create(ctx, {
      title: 'Sửa mẫu', mainText: 'Lưu mẫu', what: 'mẫu', notFound: 'templates', requireChange: true, showChanged: true,
      sections: formSections(), footer: formFooter, afterPaint: formAfterPaint, validate: formValidate, onConflict: saveConflict,
      load: function () {
        return API.templates().then(function (d) {
          var it = (d.items || []).filter(function (x) { return x.key === id && !x.builtin; })[0];
          if (!it) throw new API.ApiError(404, 'not_found', 'Mẫu này không còn nữa.');
          return { sub: it.title, values: { name: it.name, content: it.content } };
        });
      },
      build: function (v, changed) {
        var out = {}; changed.forEach(function (n) { out[n] = String(v[n]).trim(); });
        return out;
      },
      send: function (body) { return API.updateTemplate(id, body); },
      renderDone: savedCard,
      afterDone: function () { UI.toast('Đã lưu mẫu'); App.back(); },
      doneButtons: function () { return { main: { text: 'Xong', onClick: function () { App.back(); } } }; }
    });
  });

  /* =====================================================================
   * Chi tiết mẫu
   * ===================================================================== */
  var AREA = 'box-sizing:border-box;margin:0;padding:12px 14px;font:var(--t-input);white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word;border:0;width:100%';
  App.route('/tools/templates/:key', 'TrueNest', function (ctx) {
    var key = ctx.params.key;
    var pre = F.take(ctx.path);
    var st = { client_id: pre.client_id || '', listing_id: pre.listing_id || '' };
    var item = null, data = null, ta = null, edited = false, loader;
    var picked = null, switching = false;   /* lựa chọn tay: chỉ nhớ trong màn đang mở */
    ctx.el.innerHTML = UI.tnPage('Chi tiết mẫu', '<div data-body style="padding-top:12px"></div>');

    function missing() { return UI.notFoundState('templates'); }
    function fit() { if (!ta) return; ta.style.height = 'auto'; ta.style.height = Math.max(ta.scrollHeight, 72) + 'px'; }
    function backdrop() {
      var bd = ctx.el.querySelector('[data-bd]'); if (!bd || !ta) return;
      bd.innerHTML = hl(ta.value) + (/\n$/.test(ta.value) ? ' ' : '');
    }
    function blankInfo() {
      var box = ctx.el.querySelector('[data-blanks]'); if (!box || !ta) return;
      var b = blanksOf(ta.value);
      box.innerHTML = b.length
        ? UI.pill('Còn ' + b.length + ' chỗ cần điền', 'urgent', 'alert') + '<span style="margin-left:8px;font-size:13px;line-height:18px">' + b.map(function (x) { return '<mark style="' + MARK + ';padding:0 3px">' + esc(x) + '</mark>'; }).join(' ') + '</span><div class="tn-hint" style="margin-top:6px">Chỉnh sửa trực tiếp trong ô phía trên. Thay đổi tại đây không được lưu vào mẫu.</div>'
        : UI.pill('Sẵn sàng gửi', 'open', 'check') + '<span class="tn-hint" style="margin-left:8px">Không còn chỗ cần điền.</span>';
    }
    var LNAME = { vi: 'Tiếng Việt', en: 'English', ko: 'tiếng Hàn', zh: 'tiếng Trung', ru: 'tiếng Nga' };
    function hasSwitch() { var l = item.langs || []; return l.indexOf('vi') >= 0 && l.indexOf('en') >= 0; }
    function langNote(d) {
      var c = d.context || {}, cl = c.client ? c.client.language : null;
      if (c.lang_requested) {
        if (item.lang === c.default_lang) return { html: 'Đã chọn tay', manual: true };
        return { html: 'Đã chọn tay' + (cl ? ' · khách dùng ' + esc(LNAME[cl] || cl) : '') + ' · <button type="button" data-lang-reset>Dùng lại ngôn ngữ mặc định theo khách</button>', manual: true };
      }
      if (!c.client) return { html: 'Chưa chọn khách, mặc định tiếng Việt' };
      if (!cl) return { html: 'Khách chưa có ngôn ngữ, mặc định tiếng Việt' };
      if (cl === 'vi' || cl === 'en') return { html: 'Theo ngôn ngữ của khách (' + LNAME[cl] + ')' };
      return { html: 'Theo ngôn ngữ của khách (' + LNAME[cl] + ' → English)' };
    }
    function langBar() {
      if (!hasSwitch()) return '';
      return '<div class="tn-langbar"><span>Ngôn ngữ tin nhắn</span><span class="tn-langchips" role="group" aria-label="Ngôn ngữ tin nhắn">' +
        ['vi', 'en'].map(function (l) { return '<button type="button" data-lang="' + l + '" aria-pressed="' + (item.lang === l) + '">' + l.toUpperCase() + '</button>'; }).join('') +
        '</span></div>';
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
      var h = '<div class="tn-template-head"><h1>' + esc(item.title || item.name) + '</h1>' +
        UI.pill(item.builtin ? 'Có sẵn' : `Mẫu của ${UI.address()}`, item.builtin ? 'soon' : 'open') + '</div>';
      h += '<div style="margin-top:12px">' + UI.rows([ctxRow(d.context, st)]) + '</div>';
      h += '<div class="tn-card" style="margin-top:12px">' + langBar() + '<div style="position:relative">' +
        '<div data-bd aria-hidden="true" style="' + AREA + ';position:absolute;top:0;left:0;right:0;bottom:0;color:transparent;pointer-events:none"></div>' +
        '<textarea data-text aria-label="Nội dung tin nhắn đã điền" spellcheck="false" style="' + AREA + ';position:relative;display:block;min-height:72px;resize:none;overflow:hidden;background:transparent;color:var(--c-text);outline:none">' + esc(item.filled) + '</textarea></div>' +
        '<div data-blanks style="padding:10px 14px 12px;border-top:1px solid var(--c-border);display:flex;flex-wrap:wrap;align-items:center"></div></div>' + langNoteHtml(d);
      h += '<details style="margin-top:12px" class="tn-card"><summary style="padding:12px 14px;font-size:14px;line-height:20px;color:var(--c-accent);cursor:pointer;user-select:none">Nội dung gốc</summary>' +
        '<div style="padding:0 14px 12px;font-size:13px;line-height:18px;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--c-text-3)">' +
        esc(item.content).replace(/\{[^{}]+\}/g, function (m) { return '<mark style="background:var(--c-accent-soft);color:var(--c-accent-text);border-radius:4px;padding:0 3px">' + m + '</mark>'; }) +
        '</div></details>';
      if (!item.builtin) {
        h += UI.sec(`Mẫu của ${UI.address()}`) + '<div class="tn-rows">' +
          UI.row({ to: '/tools/templates/' + encodeURIComponent(item.key) + '/edit', icon: 'pencil', label: 'Sửa mẫu' }) +
          '<button type="button" class="tn-row" data-delete>' + UI.tile('close', 'red', 30) + '<span class="tn-row__lb" style="color:var(--c-bad)">Xóa mẫu</span></button></div>';
      }
      return h + '<div style="height:24px"></div>';
    }
    function bind() {
      ta = ctx.el.querySelector('[data-text]');
      if (!ta) return;
      ta.addEventListener('input', function () { edited = true; fit(); backdrop(); blankInfo(); });
      fit(); backdrop(); blankInfo();
    }
    loader = UI.load(ctx.el.querySelector('[data-body]'), function () { return API.templates(st.client_id, st.listing_id, picked); }, render, {
      what: 'mẫu',
      skeleton: UI.skWrap(UI.skCard(40) + '<div style="height:12px"></div>' + UI.skRows(1, 'av') + '<div style="height:12px"></div>' + UI.skCard(150)),
      onData: function () { bind(); App.refreshChrome(); },
      onError: function () { item = null; ta = null; App.refreshChrome(); },
      canRefresh: function () { return !edited; },
      errorHtml: function (e) {
        if (e && e.status === 401) return UI.errorState(e, 'mẫu');
        return UI.rows([ctxRow(null, st)]) + UI.errorState(e, 'mẫu', 'templates');
      }
    });

    function failToast(e) { PF.haptic.error(); UI.toast(UI.errorText(e)); }
    /** Đổi ngôn ngữ tin: to = 'vi' | 'en' | null (đặt lại theo khách). Lỗi thì giữ nguyên câu cũ. */
    function switchLang(to) {
      if (switching || !item) return;
      if (to !== null && to === item.lang) return;
      function lock(on) {
        Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-lang],[data-lang-reset]'), function (b) { b.disabled = on; });
        var body = ctx.el.querySelector('[data-body]');
        if (body) { if (on) body.setAttribute('aria-busy', 'true'); else body.removeAttribute('aria-busy'); }
      }
      function go() {
        PF.haptic.select();
        switching = true; lock(true);
        API.templates(st.client_id, st.listing_id, to).then(function (d) {
          switching = false; picked = to; lock(false);
          var body = ctx.el.querySelector('[data-body]');
          if (body) body.innerHTML = render(d);
          bind(); App.refreshChrome();
        }, function (e) {
          switching = false; lock(false);
          if (e && e.status === 401) {
            item = null; ta = null;
            var body = ctx.el.querySelector('[data-body]');
            if (body) body.innerHTML = UI.errorState(e, 'mẫu');
            App.refreshChrome(); return;
          }
          failToast(e);
        });
      }
      if (!edited) { go(); return; }
      PF.confirm(`Đổi ngôn ngữ sẽ bỏ phần ${UI.address()} đã sửa trong ô. Tiếp tục?`, function (ok) { if (ok) go(); });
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
      PF.confirm('Xóa mẫu này? Việc này không hoàn tác được.', function (ok) {
        if (!ok) return;
        function gone() { PF.haptic.success(); UI.toast('Đã xóa mẫu'); App.back(); }
        API.deleteTemplate(item.key).then(gone, function (e) {
          if (e && e.status === 404) { gone(); return; }   // đã mất ở máy khác: coi như đã xoá
          failToast(e);
        });
      });
    }
    ctx.el.addEventListener('click', function (ev) {
      if (ev.target.closest('[data-delete]')) { removeNow(); return; }
      var lb = ev.target.closest('[data-lang]');
      if (lb) { switchLang(lb.getAttribute('data-lang')); return; }
      if (ev.target.closest('[data-lang-reset]')) { switchLang(null); return; }
      if (ev.target.closest('[data-ctx]')) {
        PF.haptic.tap();
        var prev = { client_id: st.client_id, listing_id: st.listing_id }, prevPicked = picked;
        pickContext(st, function () {
          if (sameCtx(prev, st)) return;
          if (prev.client_id !== st.client_id) picked = null;   /* lựa chọn tay gắn với khách; đổi căn thì giữ */
          if (!edited) { loader.reload(); return; }
          PF.confirm(`Điền lại sẽ bỏ phần ${UI.address()} đã sửa trong ô. Tiếp tục?`, function (ok) {
            if (ok) loader.reload(); else { st.client_id = prev.client_id; st.listing_id = prev.listing_id; picked = prevPicked; }
          });
        });
      }
    });
    return {
      buttons: function () {
        if (!item || !ta) return {};
        var spec = { main: { text: 'Sao chép tin', onClick: copyNow } };
        if (PF.canShareText()) spec.secondary = { text: 'Gửi qua Telegram', onClick: shareNow };
        return spec;
      },
      onShow: function () {}
    };
  });
})();
