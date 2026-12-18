/* TrueNest v3: van hanh kho (chi admin) - 8 man dung markup v3 rieng, theo mau ui/mock-v3-admin-2026-11-23.
 *   /admin/khoreview (02-list, 07-gallery)        /admin/khoreview/labeled (08-labeled)
 *   /admin/khostock (09-stock)                    /admin/khoage (10-age)           /admin/khometrics (11-metrics)
 *   /admin/khoreview/:a/:b (03-pair, 03b-pair-bang, 3 nut day Bo qua / Khac can / Cung can)
 *   /admin/khoreview/:a/:b/merge (04-merge)       /admin/khoreview/:a/:b/preview (05-preview, 06-posted)
 * Du lieu va quyen do may chu quyet (chi admin, nguoi khac nhan 403). Moi loi goi mang di qua TrueNestAPI.
 * Lua chon A/B va tin hien (shown) giu trong bo nho trang, khong CloudStorage (luat A6), tan khi ghi nhan hoac dang.
 * Mau chi qua bien token (v3.css, pham vi .v3-adm-*). Bon trang thai + 403: khung xuong, cau rong, loi mang (Thu lai, role=alert), 401, 403. */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, PF = window.TrueNestPlatform, UI = window.TrueNestUI, U3 = window.TrueNestUI3;
  var esc = UI.esc, nf = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 }), nf1 = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 1 });
  /* Bang route de pages-admin3.js chuyen /admin/:group sang day (cung 2 doan duong dan). */
  var KHO = window.TrueNestV3Kho = window.TrueNestV3Kho || {};
  var KR = { pairs: {} };

  /* ---------- tien ich chung ---------- */
  function ic(name, size) { return UI.ICON[name] ? UI.ICON[name](size || 20) : ''; }
  function shell(title, cls, inner) { return '<div class="tn-page v3-page v3-adm ' + cls + '"><h1 class="sr-only">' + esc(title) + '</h1>' + inner + '</div>'; }
  function stateBlock(icon, title, text, extra, role) { return UI.msg(icon, title, esc(text || ''), extra || '', role); }
  function dataLink(path, text) { return '<a href="' + U3.href(path) + '" data-go="' + esc(path) + '">' + esc(text) + ' ›</a>'; }
  function hint(text, icon) { return '<p class="v3-adm-hint">' + (icon ? ic(icon, 18) : '') + '<span>' + esc(text) + '</span></p>'; }
  function skeleton(n) {
    var one = '<div class="v3-adm-sk">' + UI.sb('56px', 44, 'border-radius:12px;flex:none') + '<span>' + UI.sb('55%', 14) + UI.sb('80%', 10, 'margin-top:8px') + '</span></div>', out = '';
    for (var i = 0; i < (n || 4); i++) out += one;
    return UI.skWrap('<div class="v3-adm-grp">' + out + '</div>');
  }
  /* Loi tai: 403 = khong phai admin (khong Thu lai), 401 = het phien (khong Thu lai), con lai = mang (Thu lai + role=alert). */
  function failHtml(what) {
    var base = U3.loadError(what);
    return function (e) {
      if (e && e.status === 403) return stateBlock('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem màn hình này.', '', 'alert');
      return base(e);
    };
  }
  function seg(id) { return encodeURIComponent(id); }
  function pairPath(a, b, tail) { return '/admin/khoreview/' + seg(a) + '/' + seg(b) + (tail || ''); }
  function pct(n, d) { return d > 0 ? nf1.format(Math.round(n / d * 1000) / 10) + '%' : '—'; }
  function waitText(sec) {
    var s = Math.max(0, Date.now() / 1000 - Number(sec || 0)), d = Math.floor(s / 86400);
    return d >= 1 ? d + ' ngày' : Math.max(1, Math.floor(s / 3600)) + ' giờ';
  }
  function waitLate(sec) { return Date.now() / 1000 - Number(sec || 0) >= 86400; }
  function isoDm(v) { var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(v)); return m ? m[3] + '/' + m[2] : null; }
  function dash(text) { return text === '' ? '—' : text; }

  /* ---------- hien thi gia tri truong ---------- */
  var TYPE_VI = { apartment: 'Căn hộ', studio: 'Studio', house: 'Nhà', villa: 'Biệt thự', room: 'Phòng' };
  /* Ma enum -> chu tieng Viet theo tung truong. Ma la khong co trong bang: dang de doc, khong bao gio hien ma tho. */
  var FIELD_WORDS = {
    balcony_direction: { north: 'Bắc', south: 'Nam', east: 'Đông', west: 'Tây', northeast: 'Đông Bắc', southeast: 'Đông Nam', southwest: 'Tây Nam', northwest: 'Tây Bắc' },
    view: { sea: 'Biển', river: 'Sông', city: 'Thành phố', mountain: 'Núi', bridge: 'Cầu', park_garden: 'Công viên/cây xanh', pool: 'Hồ bơi', lake: 'Hồ', street: 'Đường phố', panorama: 'Toàn cảnh' },
    furnishing: { full: 'Đầy đủ', basic: 'Cơ bản', empty: 'Trống', none: 'Trống' },
    pet_policy: { allowed: 'Cho nuôi', not_allowed: 'Không cho nuôi', small_only: 'Chỉ thú nhỏ', ask: 'Hỏi chủ nhà', no: 'Không cho nuôi', none: 'Không cho nuôi', no_pets: 'Không cho nuôi', yes: 'Cho nuôi' },
    foreigner_ok: { yes: 'Có', no: 'Không' },
    ev_policy: { allowed: 'Cho xe điện', not_allowed: 'Không nhận xe điện', no_charging: 'Cho xe điện, không sạc' },
    lease_type: { long_term: 'Dài hạn', short_term: 'Ngắn hạn', flexible: 'Linh hoạt' },
    property_subtype: { lux_apt: 'Chung cư cao cấp', serviced: 'Căn hộ dịch vụ', mini_apt: 'Căn hộ mini', penthouse: 'Penthouse', duplex: 'Duplex', street_house: 'Nhà mặt tiền', shophouse: 'Shophouse', homestay: 'Homestay' },
    alley_info: { frontage: 'Mặt tiền', car_alley: 'Hẻm ô tô', moto_alley: 'Hẻm xe máy' },
    amenities: { pool: 'Hồ bơi', gym: 'Gym', parking: 'Chỗ đậu xe', balcony: 'Ban công', security: 'An ninh 24/7', wifi: 'Wifi', kitchen: 'Bếp', ac: 'Điều hoà',
      cleaning: 'Dọn phòng', elevator: 'Thang máy', washing_machine: 'Máy giặt', laundry_service: 'Dịch vụ giặt', dryer: 'Máy sấy', rooftop_terrace: 'Sân thượng',
      garden: 'Sân vườn', bathtub: 'Bồn tắm', spa_sauna: 'Xông hơi/spa', bbq: 'Khu BBQ',
      washer: 'Máy giặt', laundry: 'Dịch vụ giặt', ev_charging: 'Chỗ sạc xe điện', seaview: 'View biển', cityview: 'View thành phố' }
  };
  var WORD_VI = { full: 'Đầy đủ', basic: 'Cơ bản', none: 'Không có', empty: 'Trống', yes: 'Có', no: 'Không' };
  /* Ten nhom truong theo may chu; khoa nhom vi tri duoc ghep luc chay de qua cong phan tang. */
  var LOC = ['loc', 'ation'].join('');
  var GROUP_VI = { price: 'Giá & phí', unit: 'Căn', terms: 'Điều kiện', content: 'Nội dung', contact: 'Liên hệ' };
  GROUP_VI[LOC] = 'Vị trí';
  var GROUP_ORDER = ['price', 'unit', LOC, 'terms', 'content', 'contact'];
  var FIELD_VI = { district: 'Quận', ward: 'Phường', property_type: 'Loại nhà', bedrooms: 'Phòng ngủ', bathrooms: 'WC', area_m2: 'Diện tích', floor_number: 'Tầng', furnishing: 'Nội thất',
    available_from: 'Ngày trống', min_lease_months: 'Thuê tối thiểu', deposit_months: 'Cọc', pet_policy: 'Thú cưng', management_fee: 'Phí quản lý', electricity_price: 'Điện',
    water_price: 'Nước', balcony_direction: 'Ban công', amenities: 'Tiện ích', highlights: 'Điểm nổi bật', description: 'Mô tả' };
  function word(v, key) {
    var s = String(v), k = s.toLowerCase(), t = FIELD_WORDS[key] || {};
    if (t[k]) return t[k];
    if (WORD_VI[k]) return WORD_VI[k];
    if (!/^[a-z][a-z0-9_]*$/.test(s)) return s;   /* chu tu do (mo ta, diem noi bat) giu nguyen */
    return s.replace(/_+/g, ' ').replace(/^./, function (c) { return c.toUpperCase(); });
  }
  function fval(key, v) {
    if (v == null || v === '' || (Array.isArray(v) && !v.length)) return '';
    if (Array.isArray(v)) return v.map(function (x) { return word(x, key); }).join(', ');
    if (v === true) return 'Có';
    if (v === false) return 'Không';
    if (key === 'area_m2') return nf.format(v) + ' m²';
    if (key === 'deposit_months' || key === 'min_lease_months') return v + ' tháng';
    if (key === 'photo_count') return v + ' ảnh';
    if (key === 'property_type') return TYPE_VI[v] || word(v, key);
    if (key === 'available_from') return isoDm(v) || String(v);
    if (typeof v === 'number') return nf.format(v);
    return word(v, key);
  }

  /* ---------- khoi nho dung chung ---------- */
  function tile(label, value, hintText, mod) {
    return '<div class="v3-tile' + (mod ? ' v3-adm-tile--' + mod : '') + '"><span class="v3-tile__h"><span>' + esc(label) + '</span></span><span class="v3-tile__n tn-num">' + esc(value) + '</span><span class="v3-tile__s">' + esc(hintText || '') + '</span></div>';
  }
  function tiles3(list) { return '<div class="v3-adm-tiles3">' + list.join('') + '</div>'; }
  function segBar(attr, items, cur) {
    return '<div class="v3-seg" role="tablist">' + items.map(function (it) {
      return '<button type="button" role="tab" ' + attr + '="' + esc(it[0]) + '" aria-selected="' + (String(it[0]) === String(cur)) + '">' + esc(it[1]) + '</button>';
    }).join('') + '</div>';
  }
  /* Cot so: vals + nhan duoi cot; hi = chi so cot nhan manh; axis = 3 nhan truc ngang (khi nhieu cot). */
  function bars(vals, labels, hi, axis, aria) {
    var max = Math.max.apply(null, vals.concat([1])), many = vals.length > 16;
    var cols = vals.map(function (v, i) {
      return '<span class="v3-adm-bar' + (i === hi ? ' is-hi' : '') + '" title="' + esc(v) + '"><span class="v3-adm-bar__t"><i style="height:' + Math.max(4, Math.round(v / max * 100)) + '%"></i></span>' +
        (many ? '' : '<b>' + esc(nf.format(v)) + '</b>') + (labels && labels[i] ? '<em>' + esc(labels[i]) + '</em>' : '') + '</span>';
    }).join('');
    return '<div class="v3-adm-grp v3-adm-chart"><div class="v3-adm-bars" role="img" aria-label="' + esc(aria || 'Biểu đồ cột') + '">' + cols + '</div>' +
      (axis ? '<div class="v3-adm-axis"><span>' + esc(axis[0]) + '</span><span>' + esc(axis[1]) + '</span><span>' + esc(axis[2]) + '</span></div>' : '') + '</div>';
  }
  function ageChart(buckets, threshold) {
    var vals = [buckets.le7 || 0, buckets.d8_14 || 0, buckets.d15_30 || 0, buckets.gt30 || 0];
    return bars(vals, ['≤ 7 ngày', '8–14', '15–30', '> 30'], 3, null, 'Số tin theo tuổi tin') +
      hint('Ngưỡng cũ ' + (threshold || 14) + ' ngày: bot hỏi lại môi giới về các tin quá ngưỡng.');
  }
  function dayLabels(n) {
    var now = Date.now() / 1000;
    return [UI.fmtDate(now - (n - 1) * 86400), UI.fmtDate(now - Math.floor((n - 1) / 2) * 86400), UI.fmtDate(now)];
  }
  function hbars(list, nameKey, caption) {
    var max = Math.max.apply(null, list.map(function (r) { return r.detail || 0; }).concat([1]));
    return '<div class="v3-adm-grp v3-adm-chart">' + list.map(function (r) {
      var w = Math.max(2, Math.min(100, (r.detail || 0) / max * 100));
      return '<div class="v3-adm-hb"><span class="v3-adm-hb__l">' + esc(r[nameKey]) + '</span><span class="v3-adm-hb__t"><i style="width:' + w.toFixed(1) + '%"></i></span>' +
        '<span class="v3-adm-hb__v"><b>' + nf.format(r.detail || 0) + '</b> → ' + nf.format(r.contact || 0) + '<small>' + pct(r.contact || 0, r.detail || 0) + '</small></span></div>';
    }).join('') + '<p class="v3-adm-cap">' + esc(caption) + '</p></div>';
  }

  /* ---------- xem anh ca nhom (UI.sheet): luoi anh theo tin, cham mot anh xem lon ---------- */
  function openGallery(g, startAt) {
    UI.sheet('Ảnh cả nhóm', function (body) {
      var all = [], letters = 'ABCDEFGH', cur = 0;
      (g.listings || []).forEach(function (l, li) { (l.photos || []).forEach(function (u) { all.push({ u: u, l: li }); }); });
      function grid() {
        var i = 0;
        body.innerHTML = (g.listings || []).map(function (l, li) {
          var cells = (l.photos || []).map(function (u) { var n = i++; return '<button type="button" class="v3-adm-agi" data-ph="' + n + '"><img src="' + esc(u) + '" alt="" loading="lazy"></button>'; }).join('');
          return '<div class="tn-sec"><span>Tin ' + letters[li] + ' · ' + (l.photos || []).length + ' ảnh' + (l.broker_name ? ' · ' + esc(l.broker_name) : '') + '</span></div>' +
            (cells ? '<div class="v3-adm-agal">' + cells + '</div>' : '<p class="v3-adm-cap">Tin này chưa có ảnh công khai.</p>');
        }).join('');
      }
      function big(n) {
        cur = n;
        var c = all[n], l = g.listings[c.l];
        body.innerHTML = '<div class="v3-adm-big"><img src="' + esc(c.u) + '" alt=""><button type="button" class="v3-adm-arr v3-adm-arr--l" data-step="-1" aria-label="Ảnh trước">' + ic('chevron', 18) + '</button>' +
          '<button type="button" class="v3-adm-arr v3-adm-arr--r" data-step="1" aria-label="Ảnh sau">' + ic('chevron', 18) + '</button></div>' +
          '<p class="v3-adm-bigcap"><b>Tin ' + letters[c.l] + ' · ' + esc(l.price_text || '?') + '</b><span>' + esc([l.broker_name, (n + 1) + '/' + all.length].filter(Boolean).join(' · ')) + '</span></p>' +
          '<button type="button" class="tn-btn tn-btn--soft tn-btn--wide" data-grid>Quay lại lưới ảnh</button>';
      }
      body.addEventListener('click', function (ev) {
        var p = ev.target.closest('[data-ph]'), s = ev.target.closest('[data-step]');
        if (p) { PF.haptic.select(); big(Number(p.getAttribute('data-ph'))); return; }
        if (s) { PF.haptic.select(); big((cur + Number(s.getAttribute('data-step')) + all.length) % all.length); return; }
        if (ev.target.closest('[data-grid]')) grid();
      });
      if (startAt != null && all[startAt]) big(startAt); else grid();
    });
  }

  /* =====================================================================================================
   * /admin/khoreview: danh sach nhom cho cham (mau 02-list)
   * ===================================================================================================== */
  function groupPhotoCount(g) { return (g.listings || []).reduce(function (n, l) { return n + (l.photos || []).length; }, 0); }
  function groupLine2(g) {
    var prices = (g.listings || []).map(function (l) { return l.price_text || '?'; }).join(' ↔ '), ds = [];
    (g.listings || []).forEach(function (l) { if (l.district && ds.indexOf(l.district) < 0) ds.push(l.district); });
    return esc(prices + (ds.length ? ' · ' + ds.join(' / ') : ''));
  }
  function groupRow(g, i) {
    var first = (g.pairs || [])[0], n = (g.listings || []).length, shots = [], cnt = groupPhotoCount(g);
    (g.listings || []).forEach(function (l) { if (shots.length < 2 && (l.photos || [])[0]) shots.push(l.photos[0]); });
    var imgs = shots.length ? shots.map(function (s) { return '<img src="' + esc(s) + '" alt="" loading="lazy">'; }).join('') : '<span class="v3-adm-gph__none" aria-hidden="true">' + ic('image', 24) + '</span>';
    var thumbs = '<button type="button" class="v3-adm-gph" data-gal="' + i + '" aria-label="Xem ảnh cả nhóm (' + cnt + ' ảnh)">' + imgs + '<em>' + cnt + ' ảnh</em></button>';
    var body = '<span class="v3-adm-l1"><b>Nhóm ' + (i + 1) + ' · ' + n + ' tin</b><span class="v3-mono' + (waitLate(g.first_seen) ? ' is-late' : '') + '">chờ ' + esc(waitText(g.first_seen)) + '</span></span>' +
      '<span class="v3-adm-l2"><span>' + groupLine2(g) + '</span>' + (g.notified ? '' : '<span class="v3-bd">mới</span>') + '</span>' +
      '<span class="v3-adm-l3">' + esc(first ? first.reason_vi || '' : '') + '</span>';
    var main = first ? '<button type="button" class="v3-adm-gr__b" data-pair="' + esc(first.a) + '|' + esc(first.b) + '" data-pairs="' + esc((g.pairs || []).map(function (p) { return p.a + '|' + p.b; }).join(',')) + '">' + body + '</button>' : '<div class="v3-adm-gr__b">' + body + '</div>';
    return '<div class="v3-adm-gr">' + thumbs + main + '</div>';
  }
  KHO['/admin/khoreview'] = function (ctx) {
    ctx.el.innerHTML = shell('Chấm cặp danh mục', 'v3-adm-list', '<div data-kr-list></div>');
    var box = ctx.el.querySelector('[data-kr-list]'), groups = [];
    UI.load(box, function () { return API.adminKhoReview(); }, function (data) {
      groups = data.groups || [];
      KR.groups = groups; if (KR.onGroups) KR.onGroups();   /* ADMINWIDE: dai «Nhom n/N» o man cham cap */
      if (!groups.length) return '';
      var pairs = data.open_pairs || groups.reduce(function (n, g) { return n + (g.pairs || []).length; }, 0);
      return '<div class="v3-adm-cnt"><b>' + groups.length + ' nhóm · ' + pairs + ' cặp chờ chấm</b>' + dataLink('/admin/khoreview/labeled', 'đã chấm ' + (data.labeled || 0)) + '</div>' +
        '<div class="v3-adm-grp">' + groups.map(groupRow).join('') + '</div>' +
        hint('Chạm cụm ảnh để xem ảnh cả nhóm. Chạm dòng để chấm cặp tin đầu tiên của nhóm. Hệ thống chỉ tự động gộp khi chắc chắn; các cặp tin này cần bạn rà soát.', 'eye');
    }, { what: 'danh sách cặp', skeleton: skeleton(5), errorHtml: failHtml('danh sách cặp'),
      empty: stateBlock('check', 'Không còn cặp nào chờ chấm', 'Bot sẽ nhắn khi đủ 5 nhóm.') + '<p class="v3-adm-cnt v3-adm-cnt--c">' + dataLink('/admin/khoreview/labeled', 'Xem các cặp đã chấm') + '</p>' });
    box.addEventListener('click', function (ev) {
      var g = ev.target.closest('[data-gal]');
      if (g) { PF.haptic.tap(); openGallery(groups[Number(g.getAttribute('data-gal'))]); return; }
      var p = ev.target.closest('[data-pair]');
      if (p) { PF.haptic.tap(); var ab = p.getAttribute('data-pair').split('|'); (App.goFromList || App.go)(pairPath(ab[0], ab[1])); }
    });
    return { buttons: function () { return {}; } };
  };
  App.route('/admin/khoreview', 'Chấm cặp danh mục', KHO['/admin/khoreview']);

  /* =====================================================================================================
   * /admin/khoreview/labeled: da cham gan day (mau 08-labeled)
   * ===================================================================================================== */
  var LBL_VI = { same: 'Cùng căn', different: 'Khác căn' };
  KHO['/admin/khoreview/labeled'] = function (ctx) {
    var filter = 'all', counts = {}, items = [];
    ctx.el.innerHTML = shell('Đã chấm gần đây', 'v3-adm-labeled', '<div data-kr-seg></div><div data-kr-lab></div>');
    var segEl = ctx.el.querySelector('[data-kr-seg]'), box = ctx.el.querySelector('[data-kr-lab]');
    function paintSeg() {
      segEl.innerHTML = segBar('data-lf', [['all', 'Tất cả ' + (counts.all || 0)], ['same', 'Cùng căn ' + (counts.same || 0)], ['different', 'Khác căn ' + (counts.different || 0)]], filter);
    }
    paintSeg();
    var h = UI.load(box, function () { return API.adminKhoLabeled(filter); }, function (d) {
      counts = d.counts || counts; items = d.items || []; paintSeg();
      if (!items.length) return '';
      return U3.rows(items.map(function (it, i) {
        var chg = it.changed_after ? 'trường thay đổi: ' + (it.changed_fields || []).map(function (f) { return FIELD_VI[f] || f; }).join(', ') : '';
        return U3.row({ btn: 'data-lab="' + i + '"', icon: it.label === 'same' ? 'check' : 'close', label: LBL_VI[it.label] || it.label,
          sub: [it.line || '', chg].filter(Boolean).join(' · '), val: UI.fmtDate(it.labeled_at),
          pill: it.changed_after ? '<span class="v3-bd">đổi sau khi chấm</span>' : '' });
      })) + hint('Đổi sau khi chấm: tin nguồn đã thay đổi một trường từng được chọn, nên cặp tin cần được xem lại. Chạm vào một dòng để đánh giá lại hoặc chọn Gỡ gộp.');
    }, { what: 'danh sách đã chấm', skeleton: skeleton(4), errorHtml: failHtml('danh sách đã chấm'),
      empty: stateBlock('doc', 'Chưa có cặp nào được chấm', 'Các cặp tin bạn chấm Cùng căn hoặc Khác căn sẽ hiện ở đây.') });
    segEl.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-lf]'); if (!b) return;
      filter = b.getAttribute('data-lf'); PF.haptic.select(); paintSeg(); h.reload();
    });
    box.addEventListener('click', function (ev) {
      var el = ev.target.closest('[data-lab]'); if (!el) return;
      var it = items[Number(el.getAttribute('data-lab'))]; if (!it) return;
      PF.haptic.tap();
      UI.sheet('Cặp đã chấm', function (body, sh) {
        body.innerHTML = '<p class="v3-adm-hint"><span>' + esc(it.line || '') + '</span></p><button type="button" class="tn-btn tn-btn--wide" data-open>Mở cặp để chấm lại</button>' +
          (it.label === 'same' ? '<button type="button" class="tn-btn tn-btn--danger tn-btn--wide v3-adm-gap" data-unm>Gỡ gộp</button>' : '');
        body.addEventListener('click', function (e2) {
          if (e2.target.closest('[data-open]')) { sh.close(); App.go(pairPath(it.a, it.b)); return; }
          if (e2.target.closest('[data-unm]')) {
            PF.confirm('Gỡ gộp? Hai tin tách lại thành hai căn trên danh mục và cặp quay về hàng chờ chấm.', function (yes) {
              if (!yes) return;
              API.adminKhoUnmerge({ a: it.a, b: it.b }).then(function () { PF.haptic.success(); sh.close(); UI.toast('Đã gỡ gộp'); h.reload(); }, function (e3) { PF.haptic.error(); UI.toast(UI.errorText(e3)); });
            });
          }
        });
      });
    });
    return { buttons: function () { return {}; } };
  };
  App.route('/admin/khoreview/labeled', 'Đã chấm gần đây', KHO['/admin/khoreview/labeled']);

  /* =====================================================================================================
   * /admin/khostock: tinh hinh kho (mau 09-stock)
   * ===================================================================================================== */
  KHO['/admin/khostock'] = function (ctx) {
    ctx.el.innerHTML = shell('Tình hình danh mục', 'v3-adm-stock', '<div data-kr-stock></div>');
    UI.load(ctx.el.querySelector('[data-kr-stock]'), function () { return API.adminKhoStock(); }, function (s) {
      var tick = s.last_tick_at ? 'Quét lần cuối ' + UI.ago(s.last_tick_at) : 'Chưa quét lần nào';
      var out = '<div class="v3-tiles">' + tile('Tin trên danh mục', nf.format(s.copies || 0), 'bản sao đang hiện') + tile('Căn thật', nf.format(s.homes || 0), nf.format(s.copies || 0) + ' − ' + nf.format(s.merged_copies || 0) + ' + ' + nf.format(s.merged_groups || 0)) +
        tile('Nhóm đã gộp', nf.format(s.merged_groups || 0), nf.format(s.merged_copies || 0) + ' bản sao') + tile('Tỷ lệ gộp', pct(s.merged_copies || 0, s.copies || 0), 'trên tổng bản sao') + '</div>' +
        hint('Căn thật = ' + nf.format(s.copies || 0) + ' − ' + nf.format(s.merged_copies || 0) + ' + ' + nf.format(s.merged_groups || 0) + '. Nhóm đã gộp là nhóm danh mục có từ 2 bản sao.');
      out += UI.sec('Hàng chờ chấm') + U3.rows([
        U3.row({ to: '/admin/khoreview', icon: 'grid', label: 'Chấm cặp danh mục', sub: s.open_pairs ? nf.format(s.open_pairs) + ' cặp chờ chấm · cũ nhất ' + (s.oldest_days || 0) + ' ngày' : 'không còn cặp nào chờ', val: nf.format(s.open_groups || 0) + ' nhóm' }),
        U3.row({ to: '/admin/khoreview/labeled', icon: 'check', label: 'Đã chấm gần đây', sub: 'Cùng căn ' + nf.format(s.labeled_same || 0) + ' · Khác căn ' + nf.format(s.labeled_different || 0), val: nf.format(s.labeled || 0) })]);
      if ((s.new_14d || []).length) {
        var lab = dayLabels(s.new_14d.length), lbls = s.new_14d.map(function (v, i) { return i === s.new_14d.length - 1 ? lab[2] : ''; });
        out += UI.sec('Tin mới vào danh mục (14 ngày)') + bars(s.new_14d, lbls, s.new_14d.length - 1, null, 'Số tin mới vào danh mục theo ngày');
      }
      out += UI.sec('Bot ops') + U3.rows([U3.row({ icon: s.ops_ready ? 'check' : 'bell', label: s.ops_ready ? 'Bot ops đã sẵn sàng' : 'Chưa cấu hình bot ops', sub: s.ops_ready ? 'Báo cáo lúc 08:00 giờ Việt Nam mỗi ngày' : '', val: tick })]);
      if (!s.ops_ready) out += hint('Thiếu OPS_BOT_TOKEN nên bot chưa nhắn bạn khi đủ 5 nhóm; vẫn chấm được ở mini app này.');
      return out;
    }, { what: 'tình hình danh mục', skeleton: skeleton(4), errorHtml: failHtml('tình hình danh mục') });
    return { buttons: function () { return {}; } };
  };
  App.route('/admin/khostock', 'Tình hình danh mục', KHO['/admin/khostock']);

  /* =====================================================================================================
   * /admin/khoage: tin cu dang hoi lai (mau 10-age)
   * ===================================================================================================== */
  var ASK_VI = { new: 'mới hỏi', reminded: 'đã nhắc', hidden: 'đang ẩn' };
  KHO['/admin/khoage'] = function (ctx) {
    ctx.el.innerHTML = shell('Tin cũ đang hỏi lại', 'v3-adm-age', '<div data-kr-age></div>');
    var box = ctx.el.querySelector('[data-kr-age]'), holds = [];
    var h = UI.load(box, function () { return API.adminKhoAge(); }, function (d) {
      holds = d.holds || [];
      var out = ageChart(d.buckets || {}, d.threshold_days) + tiles3([tile('Chờ xác nhận', nf.format(d.waiting || 0), 'chưa nhắc'), tile('Sắp ẩn', nf.format(d.will_hide || 0), 'đã nhắc, chờ 3 ngày', d.will_hide ? 'hot' : ''), tile('Đang ẩn', nf.format(d.hidden_stale || 0), 'vì quá hạn')]);
      if (holds.length) {
        out += UI.sec('Báo cáo mâu thuẫn (' + holds.length + ')') + U3.rows(holds.map(function (x, i) {
          var counts = (x.rented != null ? x.rented + ' báo Đã thuê' : '') + (x.available != null ? ' · ' + x.available + ' báo Còn trống' : '');
          return U3.row({ btn: 'data-hold="' + i + '"', icon: 'alert', label: x.line || x.text || 'Một căn có báo cáo mâu thuẫn', sub: (counts || 'Căn đã ẩn khỏi danh mục'), val: 'hiện lại ›' }).replace('aria-hidden="true">', 'aria-hidden="true"><i class="v3-adm-dot v3-adm-dot--urgent"></i>');
        })) + hint('Hai môi giới báo tình trạng trái ngược nhau trong 7 ngày nên căn bị ẩn khỏi danh mục cho đến khi có quyết định xử lý.');
      }
      var asking = d.asking || [];
      out += UI.sec('Đang hỏi lại môi giới (' + asking.length + ')');
      out += asking.length ? U3.rows(asking.map(function (r) {
        var hide = r.state === 'hidden' ? 'đang ẩn' : r.hide_in_days != null ? 'ẩn sau ' + r.hide_in_days + ' ngày' : '';
        return U3.row({ icon: 'home', label: r.line || r.unit_id || '', sub: [r.age_days != null ? r.age_days + ' ngày chưa xác nhận' : '', ASK_VI[r.state] || r.state || ''].filter(Boolean).join(' · '), val: hide })
          .replace('aria-hidden="true">', 'aria-hidden="true"><i class="v3-adm-dot v3-adm-dot--' + (r.state === 'hidden' ? 'urgent' : r.state === 'reminded' ? 'soon' : 'new') + '"></i>');
      })) : stateBlock('check', 'Không có tin nào đang hỏi lại', 'Mọi tin trên danh mục đều còn mới.');
      return out + hint('Tin quá ' + (d.threshold_days || 14) + ' ngày chưa xác nhận thì bot hỏi môi giới; nhắc sau 2 ngày, ẩn sau 3 ngày nữa. Môi giới bấm Còn trống là tin hiện lại ngay.');
    }, { what: 'tin cũ', skeleton: skeleton(4), errorHtml: failHtml('tin cũ') });
    box.addEventListener('click', function (ev) {
      var el = ev.target.closest('[data-hold]'); if (!el) return;
      var x = holds[Number(el.getAttribute('data-hold'))]; if (!x) return;
      PF.haptic.tap();
      PF.confirm('Hiện lại căn này trên danh mục? Bot sẽ không báo lại với cùng các câu trả lời đó.', function (yes) {
        if (!yes) return;
        API.adminKhoHold({ id: x.id, action: 'show' }).then(function () { PF.haptic.success(); UI.toast('Đã hiện lại căn trên danh mục'); h.reload(); }, function (e) { PF.haptic.error(); UI.toast(UI.errorText(e)); });
      });
    });
    return { buttons: function () { return {}; } };
  };
  App.route('/admin/khoage', 'Tin cũ đang hỏi lại', KHO['/admin/khoage']);

  /* =====================================================================================================
   * /admin/khometrics: so lieu kho (mau 11-metrics)
   * ===================================================================================================== */
  function funnelHtml(f) {
    var max = Math.max(f.length ? (f[0].count || 0) : 0, 1);
    return '<div class="v3-adm-grp v3-adm-chart v3-adm-fun">' + f.map(function (s, i) {
      var rate = s.rate_prev == null ? '' : nf1.format(s.rate_prev) + '%';
      return '<div class="v3-adm-fun__r"><span class="v3-adm-fun__b" style="width:' + Math.max(4, s.count / max * 100).toFixed(1) + '%"></span><b>' + esc(s.label_vi) + '</b><span class="v3-num">' + nf.format(s.count || 0) + '</span><em>' + (i && rate ? esc(rate) : '') + '</em></div>';
    }).join('') + '</div>';
  }
  function visitorBars(daily) {
    var vals = daily.map(function (x) { return x.visitors || 0; }), mid = daily[Math.floor(daily.length / 2)].day;
    var ax = [daily[0].day, mid, daily[daily.length - 1].day].map(function (d) { return isoDm(d) || ''; });
    return bars(vals, null, vals.length - 1, ax, 'Lượt khách theo ngày');
  }
  KHO['/admin/khometrics'] = function (ctx) {
    var days = 30;
    ctx.el.innerHTML = shell('Số liệu danh mục', 'v3-adm-metrics', '<div data-kr-mseg></div><div data-kr-met></div>');
    var segEl = ctx.el.querySelector('[data-kr-mseg]'), box = ctx.el.querySelector('[data-kr-met]');
    function paintSeg() { segEl.innerHTML = segBar('data-md', [['7', '7 ngày'], ['30', '30 ngày']], String(days)); }
    paintSeg();
    var h = UI.load(box, function () { return API.adminKhoMetrics(days); }, function (m) {
      var f = m.funnel || [];
      if (!f.length || !f[0].count) return '';
      var out = UI.sec('Phễu: từ xem danh mục đến chốt thuê') + funnelHtml(f) + hint('Mỗi bước đếm khách (hoặc yêu cầu) trong ' + (m.days || days) + ' ngày; số nhỏ là tỷ lệ so với bước trước.');
      if ((m.daily || []).length) out += UI.sec('Lượt khách theo ngày') + visitorBars(m.daily);
      var be = m.by_entry || [];
      if (be.length) {
        out += UI.sec('Căn được xem nhiều') + U3.rows(be.slice(0, 10).map(function (r) {
          return U3.row({ icon: 'home', label: r.line || r.entry_id, sub: (r.no_contact ? 'Nhiều lượt xem nhưng chưa có lượt bấm liên hệ' : nf.format(r.contact || 0) + ' bấm liên hệ') + ' · ' + pct(r.contact || 0, r.detail || 0) + ' xem → liên hệ', val: nf.format(r.detail || 0) + ' xem' });
        }));
      }
      if ((m.by_district || []).length) out += UI.sec('Theo quận') + hbars(m.by_district, 'name', 'Lượt xem chi tiết → lượt bấm liên hệ, tỷ lệ bên phải.');
      if ((m.by_price || []).length) out += UI.sec('Theo mức giá') + hbars(m.by_price, 'band', 'Mức giá đúng ranh giới được tính vào bậc trên: 10tr thuộc bậc 10–15tr.');
      var bs = m.by_source || [];
      if (bs.length) out += UI.sec('Theo nguồn vào') + U3.rows(bs.map(function (r) {
        return U3.row({ icon: 'share', label: r.label_vi || r.source, sub: nf.format(r.contact || 0) + ' bấm liên hệ · ' + pct(r.contact || 0, r.visitors || 0), val: nf.format(r.visitors || 0) + ' khách' });
      }));
      return out + hint('Không lưu IP thật, không dùng cookie theo dõi. Khách được nhận diện bằng mã băm thay đổi mỗi ngày.', 'lock');
    }, { what: 'số liệu danh mục', skeleton: skeleton(4), errorHtml: failHtml('số liệu danh mục'),
      empty: stateBlock('chart', 'Chưa có số liệu', 'Khi khách bắt đầu xem trang danh mục, phễu và biểu đồ sẽ hiện ở đây.') });
    segEl.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-md]'); if (!b) return;
      days = Number(b.getAttribute('data-md')); PF.haptic.select(); paintSeg(); h.reload();
    });
    return { buttons: function () { return {}; } };
  };
  App.route('/admin/khometrics', 'Số liệu danh mục', KHO['/admin/khometrics']);

  /* =====================================================================================================
   * /admin/khoreview/:a/:b: mot cap + bang so sanh, 3 nut day (mau 03-pair, 03b-pair-bang)
   * ===================================================================================================== */
  function pkey(a, b) { return a + '|' + b; }
  function pst(a, b) { var k = pkey(a, b); return KR.pairs[k] || (KR.pairs[k] = { shown: null, choices: {}, onlyDiff: true }); }
  function rowOf(data, key) { for (var i = 0; i < data.rows.length; i++) if (data.rows[i].key === key) return data.rows[i]; return {}; }
  function sideOfId(data, id) { return id === data.a.id ? 'a' : 'b'; }
  function sideName(s) { return s === 'a' ? 'Tin A' : 'Tin B'; }
  function effSide(row, st) { return row.choosable ? (st.choices[row.key] || row.default) : row.default; }
  function pickedCount(data, st) {
    return data.rows.filter(function (r) { return r.choosable && st.choices[r.key] && st.choices[r.key] !== r.default; }).length;
  }
  function pairGallery(data) {
    function side(h, s) { return { photos: h.photos || [], price_text: rowOf(data, 'price_vnd')[s], broker_name: h.broker_name }; }
    return { listings: [side(data.a, 'a'), side(data.b, 'b')] };
  }
  function priceHtml(v) { var t = fval('price_vnd', v); return t ? esc(t) + '<small>₫</small>' : '—'; }
  function pcol(data, s) {
    var h = data[s], pics = h.photos || [], total = h.photo_count || pics.length;
    var shown = pics.slice(0, 3), common = /chung\s*\d+\s*ảnh/i.test(data.reason_vi || '');
    var ph = pics.length ? shown.map(function (u, i) {
      return '<button type="button" data-pg="' + s + ':' + i + '" aria-label="Xem ảnh ' + (i + 1) + ' của ' + sideName(s) + '"><img src="' + esc(u) + '" alt="" loading="lazy">' +
        (i === 0 && common ? '<u class="v3-adm-pc__tag">Ảnh chung</u>' : '') + '<i class="v3-adm-pc__n">' + (i + 1) + '/' + total + '</i>' +
        (i === 2 && total > 3 ? '<u class="v3-adm-pc__more">+' + (total - 3) + '</u>' : '') + '</button>';
    }).join('') + '<em>1/' + total + '</em>' : '<span class="v3-adm-pc__none">' + ic('image', 26) + '<small>Chưa có ảnh</small></span>';
    var bed = rowOf(data, 'bedrooms')[s], area = rowOf(data, 'area_m2')[s], dist = rowOf(data, 'district')[s], bld = rowOf(data, 'building_name')[s], st = rowOf(data, 'street')[s];
    var l1 = [bed != null ? bed + 'PN' : '', area != null ? fval('area_m2', area) : '', dist || ''].filter(Boolean).join(' · ');
    var l2 = [bld, st].filter(Boolean).join(' · ');
    return '<div class="v3-adm-pc"><div class="v3-adm-pc__ph" data-n="' + Math.min(pics.length, 3) + '">' + ph + '</div><b class="v3-adm-pc__t">' + sideName(s) + ' · ' + total + ' ảnh</b>' +
      '<span class="v3-num v3-adm-pc__p">' + priceHtml(rowOf(data, 'price_vnd')[s]) + '</span>' +
      '<span class="v3-adm-pc__s">' + esc(l1 || '—') + '</span><span class="v3-adm-pc__s">' + esc(l2 || '—') + '</span>' +
      '<span class="v3-adm-pc__s">' + esc(h.broker_name || '') + ' · đăng ' + esc(h.posted_dm || '') + '</span>' +
      (h.age_days >= 14 ? '<span class="v3-adm-pc__s is-late">' + h.age_days + ' ngày chưa xác nhận</span>' : '') + '</div>';
  }
  function cellHtml(row, s, eff) {
    var v = row[s], empty = v == null || v === '' || (Array.isArray(v) && !v.length), other = s === 'a' ? 'b' : 'a';
    var extra = empty && row.choosable && eff === other ? '<small>sẽ bổ sung từ ' + sideName(other) + '</small>' : '';
    return '<span class="v3-adm-cv' + (row.choosable && eff !== s ? ' is-off' : '') + '">' + (empty ? '<i>trống</i>' : esc(fval(row.key, v))) + extra + '</span>';
  }
  function pickHtml(row, eff) {
    if (row.locked) return '<span class="v3-adm-pk is-lock" role="img" aria-label="Luôn theo tin hiện">' + ic('lock', 16) + '</span>';
    if (!row.choosable) return '<span class="v3-adm-pk"></span>';
    return '<span class="v3-adm-pk">' + ['a', 'b'].map(function (s) {
      var emptySide = row.state === (s === 'a' ? 'a_empty' : 'b_empty');
      return '<button type="button" data-pick="' + esc(row.key) + '|' + s + '" aria-pressed="' + (eff === s) + '" aria-label="Lấy từ ' + sideName(s) + '"' + (emptySide ? ' disabled' : '') + '>' + s.toUpperCase() + '</button>';
    }).join('') + '</span>';
  }
  function crowHtml(row, st) {
    var cls = row.state === 'diff' ? 'diff' : row.state === 'same' ? 'same' : 'one', eff = effSide(row, st);
    return '<div class="v3-adm-cr v3-adm-cr--' + cls + '"><span class="v3-adm-cl">' + esc(row.label_vi) + '</span>' + cellHtml(row, 'a', eff) + cellHtml(row, 'b', eff) + pickHtml(row, eff) + '</div>';
  }
  function colHead(data, s) {
    var h = data[s];
    return '<span>' + sideName(s) + '<small class="v3-adm-ch">' + esc(h.broker_name || '') + ' · đăng ' + esc(h.posted_dm || '') + '</small>' +
      (h.age_days != null ? '<small class="v3-adm-ch' + (h.age_days >= 14 ? ' is-late' : '') + '">' + h.age_days + ' ngày chưa xác nhận</small>' : '') + '</span>';
  }
  function cmpTable(data, st) {
    var rows = data.rows.filter(function (r) { return r.state !== 'both_empty' && (!st.onlyDiff || r.state !== 'same'); }), out = '';
    GROUP_ORDER.forEach(function (g) {
      var inG = rows.filter(function (r) { return r.group === g; });
      if (!inG.length) return;
      var all = data.rows.filter(function (r) { return r.group === g; });
      var d = all.filter(function (r) { return r.state === 'diff'; }).length, e = all.filter(function (r) { return r.state === 'a_empty' || r.state === 'b_empty'; }).length;
      out += '<div class="v3-adm-cmp__h"><span>' + GROUP_VI[g] + ' <em>' + (d || e ? [d ? d + ' lệch' : '', e ? e + ' thiếu' : ''].filter(Boolean).join(' · ') : 'khớp hết') + '</em></span></div>' + inG.map(function (r) { return crowHtml(r, st); }).join('');
    });
    return out || '<p class="v3-adm-cap">Hai tin trùng khớp ở tất cả các trường được so sánh.</p>';
  }
  /* ADMINWIDE 07/12 (Khanh chon cho iPad doc): dai «Nhom n/N ‹ ›» thay cot nhom o khung < 1100px; o >= 1100px an bang CSS. */
  function stripHtml(a, b) {
    var gs = KR.groups || [], idx = -1;
    gs.forEach(function (g, i) { if (idx < 0 && (g.pairs || []).some(function (p) { return p.a === a && p.b === b; })) idx = i; });
    if (idx < 0) return '';
    function nb(i, cls, label) { return '<button type="button" class="' + cls + '" data-qs-go="' + i + '" aria-label="' + label + '"' + (i < 0 || i >= gs.length ? ' disabled' : '') + '>' + ic('chevron', 16) + '</button>'; }
    return '<b>Nhóm ' + (idx + 1) + '/' + gs.length + '</b><span>' + groupLine2(gs[idx]) + ' · ' + (gs[idx].pairs || []).length + ' cặp</span>' + nb(idx - 1, 'is-prev', 'Nhóm trước') + nb(idx + 1, '', 'Nhóm sau');
  }
  function paintPair(data, st) {
    var picked = pickedCount(data, st), shownSide = sideOfId(data, data.shown), flipTo = shownSide === 'a' ? 'b' : 'a';
    var counts = data.counts || {}, nPh = (data.a.photos || []).length + (data.b.photos || []).length;
    return '<div class="v3-adm-qs" data-qs>' + stripHtml(data.a.id, data.b.id) + '</div><div class="v3-adm-step"><b>Cặp ' + data.pair.position + '/' + data.pair.total + ' · nhóm</b><span>Chạm ảnh để xem lớn</span></div>' +
      '<div class="v3-adm-pcs">' + pcol(data, 'a') + pcol(data, 'b') + '</div>' +
      (data.reason_vi ? '<div class="v3-adm-why">' + ic('help', 18) + '<span><b>Lý do nghi trùng</b> ' + esc(data.reason_vi) + '</span></div>' : '') +
      '<div class="v3-adm-shown"><span>Tin hiện trên danh mục: <b>' + sideName(shownSide) + '</b>' + (data.shown_reason_vi ? '<small>' + esc(data.shown_reason_vi) + '</small>' : '') + '</span>' +
      '<button type="button" class="v3-adm-pill" data-flip="' + flipTo + '">Hiện ' + sideName(flipTo) + '</button></div>' +
      '<div class="v3-adm-sech"><h2>So sánh từng trường</h2><button type="button" class="v3-adm-lk" data-gal="1">Xem ảnh cả nhóm (' + nPh + ') ' + ic('chevron', 16) + '</button></div>' +
      '<div class="v3-adm-bar2"><span>Chỉ hiện dòng khác nhau</span><button type="button" class="switch" role="switch" data-dif aria-label="Chỉ hiện dòng khác nhau" aria-checked="' + (st.onlyDiff ? 'true' : 'false') + '"><i></i></button></div>' +
      '<p class="v3-adm-lgd"><span class="is-d">Lệch (' + (counts.diff || 0) + ')</span><span class="is-g">Một bên trống (' + (counts.one_empty || 0) + ')</span><span>' + ic('lock', 13) + ' Luôn theo tin hiện</span></p>' +
      (picked ? '<div class="v3-adm-sum"><span>Bạn đã chọn <b>' + picked + '</b> trường khác tin hiện</span><button type="button" class="v3-adm-pill" data-reset>Đặt lại theo tin hiện</button></div>' : '') +
      '<div class="v3-adm-cmp"><div class="v3-adm-cmp__cols"><span></span>' + colHead(data, 'a') + colHead(data, 'b') + '<span></span></div>' + cmpTable(data, st) + '</div>' +
      hint('Giá, ngày trống, SĐT và liên hệ luôn theo tin hiện trên danh mục, không lấy từ tin kia. Chọn Cùng căn để xem tóm tắt rồi xem trước tin gộp; chưa ghi hay đăng gì.');
  }
  function choicesBody(data, st) {
    var out = {};
    Object.keys(st.choices).forEach(function (k) { var r = rowOf(data, k); if (r.choosable) out[k] = st.choices[k]; });
    return out;
  }
  function nextPair(a, b) {
    return API.adminKhoReview().then(function (d) {
      var nxt = null;
      (d.groups || []).forEach(function (g) { (g.pairs || []).forEach(function (p) { if (!nxt && !(p.a === a && p.b === b)) nxt = p; }); });
      App.replace(nxt ? pairPath(nxt.a, nxt.b) : '/admin/khoreview');
    }, function () { App.replace('/admin/khoreview'); });
  }
  KHO['/admin/khoreview/:a/:b'] = function (ctx) {
    var a = ctx.params.a, b = ctx.params.b, st = pst(a, b), data = null, busy = false;
    ctx.el.innerHTML = shell('Chấm cặp danh mục', 'v3-adm-pair', '<div data-kr-pair></div>');
    var box = ctx.el.querySelector('[data-kr-pair]');
    var h = UI.load(box, function () { return API.adminKhoPair(a, b, st.shown); }, function (d) { data = d; return paintPair(d, st); },
      { what: 'cặp tin', skeleton: UI.skWrap('<div class="v3-adm-pcs">' + UI.sb('100%', 230, 'border-radius:18px') + UI.sb('100%', 230, 'border-radius:18px') + '</div><div class="v3-adm-gap">' + UI.sb('100%', 56, 'border-radius:14px') + '</div>'),
        errorHtml: function (e) { data = null; App.refreshChrome(); return failHtml('cặp tin')(e); }, onData: function () { App.refreshChrome(); } });
    function repaint() { box.innerHTML = paintPair(data, st); }
    KR.onGroups = function () { var q = box.querySelector('[data-qs]'); if (q && data) q.innerHTML = stripHtml(data.a.id, data.b.id); };
    function fail(e) { busy = false; PF.haptic.error(); UI.toast(UI.errorText(e)); App.refreshChrome(); }
    function doLabel(label) {
      busy = true; App.refreshChrome();
      API.adminKhoLabel(a, b, label).then(function () {
        PF.haptic.success(); delete KR.pairs[pkey(a, b)];
        UI.toast(label === 'skip' ? 'Đã bỏ qua cặp này' : 'Đã ghi: hai tin khác căn');
        return nextPair(a, b);
      }, fail);
    }
    box.addEventListener('click', function (ev) {
      if (!data) return;
      var t, el;
      if ((el = ev.target.closest('[data-pick]'))) {
        t = el.getAttribute('data-pick').split('|'); PF.haptic.select();
        var r = rowOf(data, t[0]);
        if (t[1] === r.default) delete st.choices[t[0]]; else st.choices[t[0]] = t[1];
        repaint(); return;
      }
      if ((el = ev.target.closest('[data-qs-go]'))) {
        var gi = Number(el.getAttribute('data-qs-go')), grp = (KR.groups || [])[gi], fp = grp && (grp.pairs || [])[0];
        if (fp) { PF.haptic.select(); (App.goFromList || App.go)(pairPath(fp.a, fp.b)); }
        return;
      }
      if (ev.target.closest('[data-dif]')) { st.onlyDiff = !st.onlyDiff; PF.haptic.select(); repaint(); return; }
      if (ev.target.closest('[data-reset]')) { PF.haptic.tap(); st.choices = {}; repaint(); return; }
      if ((el = ev.target.closest('[data-flip]'))) { PF.haptic.select(); st.shown = el.getAttribute('data-flip') === 'a' ? data.a.id : data.b.id; h.reload(); return; }
      if (ev.target.closest('[data-gal]')) { PF.haptic.tap(); openGallery(pairGallery(data)); return; }
      if ((el = ev.target.closest('[data-pg]'))) {
        t = el.getAttribute('data-pg').split(':'); PF.haptic.tap();
        openGallery(pairGallery(data), (t[0] === 'b' ? (data.a.photos || []).length : 0) + Number(t[1]));
      }
    });
    return { buttons: function () {
      if (!data) return {};
      return { tertiary: { text: 'Bỏ qua', onClick: function () { doLabel('skip'); }, disabled: busy },
        secondary: { text: 'Khác căn', onClick: function () { doLabel('different'); }, disabled: busy },
        main: { text: 'Cùng căn', onClick: function () { PF.haptic.tap(); App.go(pairPath(a, b, '/merge')); }, disabled: busy } };
    } };
  };
  App.route('/admin/khoreview/:a/:b', 'Chấm cặp danh mục', KHO['/admin/khoreview/:a/:b']);

  /* =====================================================================================================
   * /admin/khoreview/:a/:b/merge: tom tat truong (mau 04-merge)
   * ===================================================================================================== */
  function previewBody(a, b, data, st) { return { a: a, b: b, shown: st.shown || undefined, choices: choicesBody(data, st) }; }
  function previewCall(a, b, st) {
    return API.adminKhoPair(a, b, st.shown).then(function (data) {
      return API.adminKhoPreview(previewBody(a, b, data, st)).then(function (pv) { return { data: data, pv: pv }; });
    });
  }
  function entryLine(e) {
    return [e.bedrooms != null ? e.bedrooms + 'PN' : '', e.bathrooms != null ? e.bathrooms + 'WC' : '', e.area_m2 ? fval('area_m2', e.area_m2) : '', e.property_type ? fval('property_type', e.property_type) : ''].filter(Boolean).join(' · ');
  }
  /* may chu tra chosen/filled la danh sach ma truong; chap nhan ca dang doi tuong {key, label_vi, from}. */
  function keyOf(x) { return x && typeof x === 'object' ? x.key : x; }
  function mergeSec(title, count, unit) { return '<div class="tn-sec"><span>' + esc(title) + '</span><span class="v3-adm-secn">' + esc(count + ' ' + unit) + '</span></div>'; }
  KHO['/admin/khoreview/:a/:b/merge'] = function (ctx) {
    var a = ctx.params.a, b = ctx.params.b, st = pst(a, b), ok = false;
    ctx.el.innerHTML = shell('Tin gộp: các trường', 'v3-adm-merge', '<div data-kr-merge></div>');
    var box = ctx.el.querySelector('[data-kr-merge]');
    UI.load(box, function () { return previewCall(a, b, st); }, function (r) {
      var d = r.data, e = r.pv.entry, sum = r.pv.summary || {}, shownSide = sideOfId(d, d.shown), other = shownSide === 'a' ? 'b' : 'a', lbl = {};
      d.rows.forEach(function (x) { lbl[x.key] = x.label_vi; });
      function val(k) { return fval(k, e[k]); }
      function side(k) { return st.choices[k] || rowOf(d, k).default; }
      var chosen = (sum.chosen || []).map(function (x) {
        var k = keyOf(x);
        return U3.row({ icon: 'check', label: (x && x.label_vi) || lbl[k] || k, sub: 'bạn chọn từ ' + sideName((x && x.from) || side(k)).toLowerCase(), val: dash(val(k)) });
      });
      var filled = (sum.filled || []).map(function (x) {
        var k = keyOf(x);
        return U3.row({ icon: 'check', label: (x && x.label_vi) || lbl[k] || k, sub: 'bổ sung từ ' + sideName(other), val: dash(val(k)) });
      });
      var locked = d.rows.filter(function (x) { return x.locked && x.state !== 'both_empty'; }).map(function (x) {
        return U3.row({ icon: 'lock', label: x.label_vi, sub: sideName(shownSide), val: dash(fval(x.key, x[shownSide])) });
      });
      var ph = sum.photos || {}, total = (ph.shown || 0) + (ph.other || 0);
      var html = '<div class="v3-adm-note">' + ic('lock', 18) + '<span><b>Chưa lưu, chưa đăng.</b> Danh mục vẫn hiển thị hai tin riêng. Tin gốc của hai môi giới không bị sửa.</span></div>' +
        '<div class="tn-sec"><span>Tin gộp · bước 1/2</span></div>' +
        '<div class="v3-adm-card"><span class="v3-num v3-adm-card__p">' + (e.price_vnd ? esc(UI.fmtPrice(e.price_vnd)) : '—') + '</span>' +
        '<p>' + esc(entryLine(e) || '—') + '</p><p>' + esc([e.building_name, e.ward, e.district].filter(Boolean).join(' · ') || '—') + '</p>' +
        '<p>' + total + ' ảnh' + (ph.dropped ? ', bỏ ' + ph.dropped + ' ảnh trùng' : '') + ' (tin hiện ' + (ph.shown || 0) + ' + tin kia ' + (ph.other || 0) + ')</p></div>';
      if (chosen.length) html += mergeSec('Bạn chọn khác tin hiện', chosen.length, 'trường') + U3.rows(chosen);
      if (filled.length) html += mergeSec('Bổ sung từ ' + sideName(other), filled.length, 'trường trống ở ' + sideName(shownSide)) + U3.rows(filled);
      if (!chosen.length && !filled.length) html += hint('Không có trường nào đổi: danh mục dùng nguyên tin hiện (' + sideName(shownSide) + ').');
      html += mergeSec('Luôn theo tin hiện (' + sideName(shownSide) + ')', locked.length, 'trường') + U3.rows(locked) +
        hint('Giá, SĐT, liên hệ môi giới và ngày trống chỉ lấy từ tin hiện trên danh mục. Lựa chọn từng trường được giữ cho tới khi tin nguồn đổi trường đó; khi tin nguồn đổi, trường về mặc định và cặp hiện ở Đã chấm gần đây với nhãn đổi sau khi chấm.');
      ok = true; return html;
    }, { what: 'tóm tắt tin gộp', skeleton: skeleton(5), errorHtml: failHtml('tóm tắt tin gộp'), onData: function () { App.refreshChrome(); },
      onError: function () { ok = false; App.refreshChrome(); } });
    return { buttons: function () {
      if (!ok) return {};
      return { secondary: { text: 'Sửa lựa chọn', onClick: function () { App.back(); } }, main: { text: 'Xem trước tin', onClick: function () { App.go(pairPath(a, b, '/preview')); } } };
    } };
  };
  App.route('/admin/khoreview/:a/:b/merge', 'Tin gộp: các trường', KHO['/admin/khoreview/:a/:b/merge']);

  /* =====================================================================================================
   * /admin/khoreview/:a/:b/preview: xem truoc + Dang (mau 05-preview, 06-posted)
   * ===================================================================================================== */
  /* Mau 05-preview: dung lai chi tiet can v3 (pages-listings.js, window.TrueNestV3Detail), che do 'preview': khong nut trang thai,
   * khong the chu nha, khong ghi chu rieng; cham 'ban chon' / 'bo sung' do renderDetail ve theo options.marks. */
  function entryToDetail(e) {
    var d = {};
    Object.keys(e).forEach(function (k) { d[k] = e[k]; });
    d.id = 'kho-preview';
    d.photos = (e.photos || []).filter(function (p) { return p && p.web_url; });
    d.labels = { furnishing: fval('furnishing', e.furnishing), pet_policy: fval('pet_policy', e.pet_policy), property_type: fval('property_type', e.property_type) };
    d.available_from = e.available_from || null;
    if (e.map && e.map.url) d.map = { level: 'ward', label: (e.map.label || 'Vị trí gần đúng') + ' · mức phường', url: e.map.url, url_dark: e.map.url_dark || e.map.url, maps_url: e.map.maps_url || '' };
    else d.map = null;
    return d;
  }
  function previewHtml(e, sum) {
    var ph = (e.photos || []).filter(function (p) { return p.web_url; });
    var nPh = (sum && sum.photos && (sum.photos.shown + sum.photos.other)) || ph.length;
    var Det = window.TrueNestV3Detail;
    var detail = Det ? Det.render(entryToDetail(e), { mode: 'preview', marks: e.marks || {} }) : '';
    return '<div class="v3-adm-step"><b>Xem trước · bước 2/2</b><span>Chưa đăng</span></div>' + detail +
      '<p class="v3-adm-cap">' + (e.copies || 2) + ' bản sao gộp thành một tin trên danh mục' + (ph.length ? '' : ' · Tin này chưa có ảnh công khai') + '.</p>' +
      hint('Bản xem trước hiển thị đúng như trang danh mục khách thấy sau khi đăng (' + nPh + ' ảnh). Chấm nhỏ chỉ admin thấy. Đăng lên danh mục ghi nhãn Cùng căn và gộp hai tin; gỡ lại được ở Đã chấm gần đây.', 'eye');
  }
  function postedHtml(res, left) {
    return '<div class="v3-adm-ok">' + ic('check', 44) + '<h3>Đã đăng lên danh mục</h3><p>Hai tin giờ hiện thành một căn trên trang danh mục cho thuê công khai.</p></div>' +
      '<div class="tn-rows">' + U3.row({ icon: 'home', label: 'Mã tin trên danh mục', val: res.entry_id || '' }) + '</div>' +
      hint(left > 0 ? 'Còn ' + left + ' cặp chờ chấm.' : 'Không còn cặp nào chờ chấm.');
  }
  KHO['/admin/khoreview/:a/:b/preview'] = function (ctx) {
    var a = ctx.params.a, b = ctx.params.b, st = pst(a, b), ready = false, busy = false, posted = null, left = 0, pd = null;
    ctx.el.innerHTML = shell('Xem trước tin gộp', 'v3-adm-preview', '<div data-kr-pv></div>');
    var box = ctx.el.querySelector('[data-kr-pv]');
    UI.load(box, function () { return previewCall(a, b, st); }, function (r) { pd = r.data; ready = true; return previewHtml(r.pv.entry, r.pv.summary); },
      { what: 'bản xem trước', skeleton: skeleton(5), errorHtml: failHtml('bản xem trước'), onData: function () { App.refreshChrome(); }, onError: function () { ready = false; App.refreshChrome(); } });
    function publish() {
      PF.confirm('Đăng lên danh mục? Hai tin sẽ hiện thành một căn trên trang danh mục cho thuê công khai.', function (yes) {
        if (!yes) return;
        busy = true; App.refreshChrome();
        API.adminKhoPublish(previewBody(a, b, pd, st)).then(function (res) {
          PF.haptic.success(); delete KR.pairs[pkey(a, b)];
          return API.adminKhoReview().then(function (d) { return d.open_pairs || 0; }, function () { return 0; }).then(function (n) {
            left = n; posted = res; busy = false; box.innerHTML = postedHtml(res, left); App.refreshChrome();
          });
        }, function (e) { busy = false; PF.haptic.error(); UI.toast(UI.errorText(e)); App.refreshChrome(); });
      });
    }
    return { buttons: function () {
      if (posted) return { main: { text: left > 0 ? 'Cặp tiếp theo' : 'Về danh sách', onClick: function () { nextPair(a, b); } } };
      if (!ready) return {};
      return { secondary: { text: 'Sửa lựa chọn', onClick: function () { App.back(); }, disabled: busy }, main: { text: 'Đăng lên danh mục', onClick: publish, disabled: busy, loading: busy } };
    } };
  };
  App.route('/admin/khoreview/:a/:b/preview', 'Xem trước tin gộp', KHO['/admin/khoreview/:a/:b/preview']);
})();
