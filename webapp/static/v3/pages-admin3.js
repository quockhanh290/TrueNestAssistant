/* TrueNest v3: quan tri chung (chi admin) - 5 man dung markup v3 rieng, theo mau ui/mock-v3-admin-2026-11-23.
 *   /admin (01-hub)   /admin/log (13-log)   /admin/reviews (14-reviews)   /admin/reviews/:broker (14b-review-one)
 *   /admin/:group (12-group, 12b-group-sheet): nhom cau hinh broker | renter | money | system; duong 2 doan cua kho
 *   (/admin/khoreview, /admin/khostock, ...) chuyen sang bang window.TrueNestV3Kho do pages-admin-kho3.js xuat.
 * Du lieu va quyen do may chu quyet (chi admin, nguoi khac nhan 403). Moi loi goi mang di qua TrueNestAPI.
 * Lenh ghi: API.putAdminSetting, API.resetAdminSetting, API.setTestTier (cung than goi nhu ban cu). Dong cau hinh mang data-akey=<key>.
 * Mau chi qua bien token (v3.css, pham vi .v3-adm-*). Bon trang thai + 403: khung xuong, cau rong, loi mang (Thu lai, role=alert), 401, 403. */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, PF = window.TrueNestPlatform, UI = window.TrueNestUI, U3 = window.TrueNestUI3;
  var T = UI.T || function (x) { return x; };
  var esc = UI.esc, nf = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 }), nf1 = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 1 });

  /* ADMINMENU (Khanh 04/12): 13 nhom trong 8 muc. Khoa nao nam nhom nao do db/settings.py MENU_OF (truong "menu"); o day chi la nhan, icon va thu tu. */
  var MENU = [
    { sec: 'Khi có sự cố', ids: ['switch'] },
    { sec: 'Tiền', ids: ['money', 'pay'] },
    { sec: 'Môi giới và khách', ids: ['broker', 'renter', 'match', 'quiet'] },
    { sec: 'Kho', ids: ['kho', 'avail'] },
    { sec: 'Cầu Zalo/WA', ids: ['bridge'] },
    { sec: 'Giới hạn', ids: ['spam'] },
    { sec: 'AI', ids: ['aibudget', 'aiuse'] },
    { sec: 'Hệ thống', ids: ['system'] }
  ];
  var GROUP = {
    switch: { label: 'Công tắc khẩn cấp', icon: 'zap', sub: 'Bật/tắt nhanh khi có sự cố' },
    money: { label: 'Tiền & gói', icon: 'wallet', sub: 'Giá Premium, dùng thử, phí khách hàng TrueNest' },
    pay: { label: 'Thanh toán & khuyến mãi', icon: 'card', sub: 'Tài khoản nhận phí, thưởng giới thiệu' },
    broker: { label: 'Môi giới', icon: 'users', sub: 'Gửi nhóm, tin đăng mỗi giờ' },
    renter: { label: 'Khách thuê', icon: 'user', sub: 'Tin nhắn, hạn và số lần yêu cầu' },
    match: { label: 'Ghép khách với môi giới', icon: 'swap', sub: 'Mời môi giới, ưu tiên, đánh giá' },
    quiet: { label: 'Giờ yên lặng', icon: 'moon', sub: 'Giờ bot không nhắn' },
    kho: { label: 'Danh mục cho thuê công khai', icon: 'building', sub: 'Chấm cặp, tình hình, tin cũ, số liệu' },
    /* AVAIL L1 (Khanh 10/12): nhan A17 + goi y A18 duyet nguyen van (db/availability_text.py) */
    avail: { label: 'Căn còn trống', icon: 'home', sub: 'Lan trạng thái giữa các tin cùng căn của môi giới khác lên kho TrueNest (≥ ảnh chung, giá gần nhau). Không đổi tin riêng của môi giới.' },
    bridge: { label: 'Cầu Zalo và WhatsApp', icon: 'link', sub: 'Ghép tài khoản Zalo phụ' },
    spam: { label: 'Chống spam & giới hạn', icon: 'shield', sub: 'Giới hạn ảnh, nhắc việc, tin lạc đề' },
    aibudget: { label: 'AI: ngân sách', icon: 'cpuCoin', sub: 'Chi phí AI tối đa mỗi ngày' },
    aiuse: { label: 'AI: lượt dùng', icon: 'cpuClock', sub: 'Số lượt AI tối đa mỗi ngày' },
    system: { label: 'Nhật ký thay đổi', icon: 'book', sub: 'Ai đã thay đổi gì và khi nào' },
    tiers: { label: 'Bảng tính năng theo gói', icon: 'crown', sub: 'Mỗi tính năng cần gói Miễn phí hay Premium' }   /* khong nam tren hub: mo tu dong Bảng tính năng theo gói cua Tiền & gói */
  };
  function menuOf(it) { return it.menu || it.group; }
  function navRows(gid, data) {
    if (gid === 'money') return [U3.row({ to: '/admin/tiers', icon: 'crown', label: 'Bảng tính năng theo gói', sub: 'Mỗi tính năng cần Miễn phí hay Premium' })];
    if (gid === 'match') return [
      U3.row({ to: '/admin/reviews', icon: 'users', label: 'Đánh giá môi giới', sub: 'Khách chấm sau buổi xem, chỉ nội bộ' }),
      U3.row({ to: '/admin/timeline', icon: 'clock', label: 'Dòng thời gian', sub: 'Các bước tương tác giữa khách và môi giới, tìm dấu hiệu chốt giao dịch bên ngoài' })];
    if (gid === 'bridge') return [U3.row({ to: '/admin/zalo', icon: 'smartphone', label: 'Cầu Zalo', sub: 'Quét mã QR để ghép tài khoản Zalo phụ' })];
    if (gid === 'system') {
      var last = ((data && data.audit) || [])[0], n = ((data && data.audit) || []).length;
      return [U3.row({ to: '/admin/log', icon: 'clock', label: 'Nhật ký thay đổi', sub: last ? 'Lần thay đổi gần nhất ' + auditLine(last, flat(data)).when : 'Chưa có thay đổi nào', val: n ? String(n) : '' })];
    }
    return [];
  }
  var ROW_ICON = {
    BROADCAST_DAILY_LIMIT: 'share', BROADCAST_WEEKLY_LIMIT: 'share', BROADCAST_COOLDOWN_HOURS: 'timer',
    LISTING_RATE_FREE_PER_HOUR: 'doc', LISTING_RATE_PREMIUM_PER_HOUR: 'doc', SEND_MAX_LISTINGS: 'listPlus', REMIND_DAILY_CAP: 'bell',
    RENTER_QUIET_START: 'moon', RENTER_QUIET_END: 'moon', RENTER_FIRST_NOTICE_MINUTES: 'bell', RENTER_NOTICE_GAP_MINUTES: 'bell',
    RENTER_NO_OFFER_INVITE_MINUTES: 'mailPlus', RENTER_STOCK_INVITE_MIN_OFFERS: 'mailPlus', RENTER_STOCK_INVITE_LATE_HOURS: 'mailPlus', RENTER_REQUEST_DAYS: 'calendar', RENTER_REQUESTS_PER_WEEK: 'clipboard', RENTER_EDITS_MAX: 'pencil',
    LEAD_BROKERS_PER_ROUND: 'users', LEAD_PRIORITY_MIN_QUALITY: 'target', LEAD_PRIORITY_WINDOW_MINUTES: 'timer',
    TRUENEST_FEE_ENABLED: 'circleDollar', TRUENEST_FEE_RATE: 'percent', TRUENEST_FEE_FLOOR_VND: 'circleDollar', TRUENEST_FEE_CAP_VND: 'circleDollar', TRUENEST_FEE_ON_RENT: 'circleDollar', TRUENEST_FEE_SHORT_LEASE_MONTHS: 'calendarClock', TRUENEST_FEE_ROUND_VND: 'circleDollar', TRUENEST_FEE_MAX_SHARE: 'percent', TRUENEST_FEE_WINDOW_DAYS: 'calendarClock', PAYMENT_BANK: 'landmark', PAYMENT_MOMO: 'smartphone',
    PILOT_MODE: 'flask', PAYMENT_SAFE_MODE: 'shield', PREMIUM_PRICE_VND: 'crown', PERSONAL_TRIAL_DAYS: 'calendarPlus',
    SPONSOR_ENABLED: 'wallet', SPONSOR_PRICE_VND: 'circleDollar', SPONSOR_MIN_TOPUP_VND: 'wallet',
    TRANSLATION_ENABLED: 'languages', LISTING_AI: 'scanText', REPLY_AI: 'messageCircle', REPLY_AI_DAILY_CAP: 'gauge', REPLY_AI_GLOBAL_DAILY_CAP: 'globe', DESC_AI: 'pencil', DESC_AI_DAILY_CAP: 'gauge',
    DEBTGATE_ENABLED: 'lock', DEBT_GRACE_DAYS: 'calendarClock', BRIDGE_ZALO_ENABLED: 'link', BRIDGE_WA_ENABLED: 'link'
  };
  var APPLY_NOTE = {
    TRUENEST_FEE_ENABLED: 'Áp dụng cho giao dịch được ghi nhận từ bây giờ.',
    TRUENEST_FEE_RATE: 'Số mới áp dụng sau 7 ngày kể từ lúc lưu. Deal đã ghi giữ % cũ.',
    TRUENEST_FEE_FLOOR_VND: 'Giá trị mới áp dụng sau 7 ngày kể từ lúc lưu. Giao dịch đã ghi nhận giữ nguyên giá trị cũ.',
    TRUENEST_FEE_CAP_VND: 'Giá trị mới áp dụng sau 7 ngày kể từ lúc lưu. Giao dịch đã ghi nhận giữ nguyên giá trị cũ.',
    TRUENEST_FEE_WINDOW_DAYS: 'Số mới áp dụng sau 7 ngày kể từ lúc lưu.',
    TRUENEST_FEE_ON_RENT: 'Áp dụng sau 7 ngày; mọi môi giới phải đồng ý lại Điều khoản. Giao dịch đã ghi nhận giữ nguyên cách tính cũ.',
    TRUENEST_FEE_SHORT_LEASE_MONTHS: 'Giá trị mới áp dụng sau 7 ngày kể từ lúc lưu. Giao dịch đã ghi nhận giữ nguyên giá trị cũ.',
    TRUENEST_FEE_ROUND_VND: 'Giá trị mới áp dụng sau 7 ngày kể từ lúc lưu. Giao dịch đã ghi nhận giữ nguyên giá trị cũ.',
    TRUENEST_FEE_MAX_SHARE: 'Giá trị mới áp dụng sau 7 ngày kể từ lúc lưu. Giao dịch đã ghi nhận giữ nguyên giá trị cũ.',
    PREMIUM_PRICE_VND: 'Giá trị mới áp dụng sau 7 ngày kể từ lúc lưu, chỉ áp dụng cho lượt mua hoặc gia hạn mới; người đang có Premium giữ nguyên thời hạn đã thanh toán.',
    DEBT_GRACE_DAYS: 'Số mới áp dụng sau 7 ngày kể từ lúc lưu.',
    PAYMENT_BANK: 'Môi giới thấy thông tin này khi chuyển phí.',
    PAYMENT_MOMO: 'Môi giới thấy thông tin này khi chuyển phí.'
  };
  var SAVED ='Đã lưu. Bot dùng giá trị mới trong vài giây.';
  var TIERS = { free: 'Miễn phí', premium: 'Premium' };
  var REVIEW_TAG = { on_time: 'Đúng giờ', as_described: 'Căn đúng như mô tả', helpful: 'Nhiệt tình, trả lời rõ', no_pressure: 'Không ép',
    late: 'Đến muộn / vội', not_as_described: 'Căn khác mô tả', pushy_deposit: 'Ép đặt cọc', extra_fees: 'Đòi thêm phí' };
  var REVIEW_DAYS = [['30', '30 ngày'], ['90', '90 ngày'], ['all', 'Tất cả']];

  /* ---------- tien ich chung ---------- */
  function ic(name, size) { return UI.ICON[name] ? UI.ICON[name](size || 20) : ''; }
  function shell(title, cls, inner) { return '<div class="tn-page v3-page v3-adm ' + cls + '"><h1 class="sr-only">' + esc(title) + '</h1>' + inner + '</div>'; }
  function stateBlock(icon, title, text, extra, role) { return UI.msg(icon, title, esc(text || ''), extra || '', role); }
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
  function soft(p) { return p.then(function (v) { return { ok: true, v: v }; }, function (e) { return { ok: false, e: e }; }); }
  function pct(n, d) { return d > 0 ? nf1.format(Math.round(n / d * 1000) / 10) + '%' : '—'; }
  function waitText(sec) {
    var s = Math.max(0, Date.now() / 1000 - Number(sec || 0)), d = Math.floor(s / 86400);
    return d >= 1 ? d + ' ngày' : Math.max(1, Math.floor(s / 3600)) + ' giờ';
  }
  function isoDm(v) { var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(v)); return m ? m[3] + '/' + m[2] : null; }
  function tile(label, value, hintText, mod) {
    return '<div class="v3-tile' + (mod ? ' v3-adm-tile--' + mod : '') + '"><span class="v3-tile__h"><span>' + esc(label) + '</span></span><span class="v3-tile__n tn-num">' + esc(value) + '</span><span class="v3-tile__s">' + esc(hintText || '') + '</span></div>';
  }
  function segBar(attr, items, cur) {
    return '<div class="v3-seg" role="tablist">' + items.map(function (it) {
      return '<button type="button" role="tab" ' + attr + '="' + esc(it[0]) + '" aria-selected="' + (String(it[0]) === String(cur)) + '">' + esc(it[1]) + '</button>';
    }).join('') + '</div>';
  }
  function bars(vals, labels, hi, aria) {
    var max = Math.max.apply(null, vals.concat([1]));
    var cols = vals.map(function (v, i) {
      return '<span class="v3-adm-bar' + (i === hi ? ' is-hi' : '') + '" title="' + esc(v) + '"><span class="v3-adm-bar__t"><i style="height:' + Math.max(4, Math.round(v / max * 100)) + '%"></i></span>' +
        '<b>' + esc(nf.format(v)) + '</b>' + (labels && labels[i] ? '<em>' + esc(labels[i]) + '</em>' : '') + '</span>';
    }).join('');
    return '<div class="v3-adm-grp v3-adm-chart"><div class="v3-adm-bars" role="img" aria-label="' + esc(aria || 'Biểu đồ cột') + '">' + cols + '</div></div>';
  }

  /* ---------- hien thi gia tri cau hinh ---------- */
  function fmtVal(it, v) {
    if (v === null || v === undefined) return '—';
    if (it.type === 'bool') return v ? 'Đang bật' : 'Đang tắt';
    if (it.type === 'text') return v === '' ? 'Chưa đặt' : String(v);
    if (it.type === 'time') return String(v);
    var n = Math.round(Number(v) * (it.scale || 1) * 100) / 100, s = nf.format(n);
    return !it.unit_vi ? s : it.unit_vi === '%' ? s + '%' : s + ' ' + it.unit_vi;
  }
  function flat(data) {
    var out = {};
    (data.groups || []).forEach(function (g) { g.items.forEach(function (it) { if (!it.menu) it.menu = it.group || g.id; out[it.key] = it; }); });
    return out;
  }
  function isChanged(it) { return it.source === 'db' && it.key !== 'PILOT_MODE'; }
  /* ADMINBROKERS lượt 3: giá trị chữ dài (link mời nhóm...) xuống hàng phụ dưới nhãn để nhãn nằm gọn một dòng ở 390–430px. */
  var LONG_TEXT = 16;
  function valRow(it) {
    var v = fmtVal(it, it.value), tag = isChanged(it) ? ' · đã đổi' : '';
    if (it.type === 'text' && v.length > LONG_TEXT) return U3.row({ btn: 'data-akey="' + esc(it.key) + '"', icon: ROW_ICON[it.key] || 'settings', label: it.label_vi, sub: v + tag, attrs: ' data-long-val' });
    return U3.row({ btn: 'data-akey="' + esc(it.key) + '"', icon: ROW_ICON[it.key] || 'settings', label: it.label_vi, val: v + tag });
  }
  function whenText(at) { return UI.fmtDateTime(at) || ''; }
  function auditLine(a, items) {
    var it = items[a.key] || { label_vi: a.key, type: 'text', scale: 1, unit_vi: '' };
    var oldT = fmtVal(it, a.old_value), newT = a.new_value === null ? 'mặc định' : fmtVal(it, a.new_value);
    return { label: it.label_vi, change: oldT + ' → ' + newT, when: whenText(a.at), source: a.source };
  }
  function isEmptySettings(data) { return !(data.groups || []).some(function (g) { return g.items.length; }); }
  var EMPTY_SETTINGS = function () { return stateBlock('doc', 'Chưa có cài đặt nào được đăng ký', 'Máy chủ chưa đăng ký khóa cấu hình nào.'); };

  /* =====================================================================================================
   * /admin: trang chinh quan tri (mau 01-hub)
   * ===================================================================================================== */
  function workRows(r) {
    var rv = r.review.ok ? r.review.v : null, st = r.stock.ok ? r.stock.v : null, ag = r.age.ok ? r.age.v : null;
    var groups = rv ? (rv.groups || []) : [], pairs = rv ? (rv.open_pairs || groups.reduce(function (n, g) { return n + (g.pairs || []).length; }, 0)) : 0;
    var met = r.metrics && r.metrics.ok ? r.metrics.v : null, metSub = 'Phễu từ xem danh mục đến chốt thuê';
    if (met && met.funnel && met.funnel.length >= 7) metSub = met.days + ' ngày: ' + nf.format(met.funnel[0].count) + ' khách xem · ' + nf.format(met.funnel[6].count) + ' chốt thuê';
    var oldest = groups.reduce(function (m, g) { return m == null || g.first_seen < m ? g.first_seen : m; }, null);
    var subReview = !rv ? 'Hàng chờ cặp tin trùng' : groups.length ? nf.format(pairs) + ' cặp chờ chấm · cũ nhất ' + waitText(oldest) : 'Không còn cặp nào chờ chấm';
    return U3.rows([
      U3.row({ to: '/admin/khoreview', icon: 'grid', label: 'Chấm cặp danh mục', sub: subReview, val: groups.length ? groups.length + ' nhóm' : '' }),
      U3.row({ to: '/admin/khostock', icon: 'home', label: 'Tình hình danh mục', sub: st ? nf.format(st.merged_copies || 0) + ' tin nằm trong nhóm đã gộp' : 'Số tin, nhóm đã gộp, tuổi tin', val: st ? nf.format(st.copies || 0) + ' tin' : '' }),
      U3.row({ to: '/admin/khoage', icon: 'clock', label: 'Tin cũ đang hỏi lại', sub: ag ? 'Quá ' + (ag.threshold_days || 14) + ' ngày chưa xác nhận' : 'Tin quá ngưỡng, bot hỏi lại môi giới', val: ag ? nf.format(ag.waiting || 0) : '' }),
      U3.row({ to: '/admin/khometrics', icon: 'chart', label: 'Số liệu danh mục', sub: metSub })
    ]) + (groups.length && groups.length < 5 ? hint('Còn ' + (5 - groups.length) + ' nhóm nữa là bot thông báo cho bạn (đủ 5 nhóm, hoặc có trường hợp chờ quá 3 ngày).', 'bell')
      : groups.length ? hint('Đã đủ 5 nhóm chờ chấm: bot ops đã thông báo cho bạn.', 'bell') : '');
  }
  function ageBlock(a) {
    var vals = [a.buckets && a.buckets.le7 || 0, a.buckets && a.buckets.d8_14 || 0, a.buckets && a.buckets.d15_30 || 0, a.buckets && a.buckets.gt30 || 0];
    return UI.sec('Tuổi tin trên danh mục', U3.secLink('/admin/khoage', 'Xem tin cũ')) +
      bars(vals, ['≤ 7 ngày', '8–14', '15–30', '> 30'], 3, 'Số tin theo tuổi tin') +
      '<div class="v3-adm-tiles3">' + tile('Chờ MG xác nhận', nf.format(a.waiting || 0)) + tile('Sẽ ẩn trong 3 ngày', nf.format(a.will_hide || 0), '', a.will_hide ? 'hot' : '') + tile('Ẩn vì báo Đã cho thuê', nf.format(a.held_30d || 0)) + '</div>';
  }
  /* OPSLOG 06/12 (mau 11-quan-tri): dong «Nhat ky van hanh» o nhom «Viec can lam», so su kien dang mo + gio moi nhat. */
  function opsRow(res) {
    var d = res && res.ok ? res.v : null, n = d ? Number(d.open_count) || 0 : 0, top = d && d.items && d.items[0];
    var p2 = function (x) { return (x < 10 ? '0' : '') + x; }, t = top ? new Date((Number(top.at) + 7 * 3600) * 1000) : null;
    var sub = !d ? 'Lỗi và cảnh báo của hệ thống' : n ? nf.format(n) + ' sự kiện đang mở' + (t ? ' · mới nhất ' + p2(t.getUTCHours()) + ':' + p2(t.getUTCMinutes()) : '') : 'Không có sự kiện đang mở';
    return UI.sec('Việc cần làm') + U3.rows([U3.row({ to: '/admin/ops', icon: 'clock', label: 'Nhật ký vận hành', sub: sub, val: n ? nf.format(n) : '' })]);
  }
  /* RENEWCARD 13/12: the card shows only when the renter said «Ở tiếp» and the broker said «Khách không gia hạn»; tap = the pair's timeline. */
  function renewalCard(res) {
    if (!res) return '';
    if (!res.ok) {
      if (res.e && (res.e.status === 401 || res.e.status === 403)) return '';
      return UI.sec(T('Cần xem')) + hint(T('Chưa tải được cảnh báo gia hạn. Mở lại trang để thử lại.'), 'alert');
    }
    var items = (res.v && res.v.items) || [];
    if (!items.length) return '';
    var dm = function (ts) { var d = new Date((Number(ts) + 7 * 3600) * 1000), p = function (x) { return (x < 10 ? '0' : '') + x; }; return p(d.getUTCDate()) + '/' + p(d.getUTCMonth() + 1); };
    return UI.sec(T('Cần xem')) + U3.rows(items.slice(0, 5).map(function (m) {
      return U3.row({ to: '/admin/timeline/' + encodeURIComponent(m.request_id) + '/' + encodeURIComponent(m.broker_id), icon: 'alert',
        label: T('Lệch gia hạn') + ': ' + (m.renter_name || T('Khách')) + ' · ' + (m.broker_name || ''),
        sub: T('Khách báo ở tiếp, môi giới báo không gia hạn') + (m.home_label ? ' · ' + m.home_label : ''), val: m.mismatch_at ? dm(m.mismatch_at) : '' });
    })) + (items.length > 5 ? hint(T('Còn {n} cặp lệch nữa.').replace('{n}', items.length - 5)) : '');
  }
  App.route('/admin', 'Quản trị', function (ctx) {
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-adm v3-adm-hub"><h1 class="v3-h1">Quản trị</h1><p class="v3-adm-sub">Chỉ Khanh thấy trang này</p><div data-adm-hub></div></div>';
    UI.load(ctx.el.querySelector('[data-adm-hub]'), function () {
      return Promise.all([API.adminSettings(), soft(API.adminKhoReview()), soft(API.adminKhoStock()), soft(API.adminKhoAge()), soft(API.adminKhoMetrics(30)),
        soft(API.adminOps({ tab: 'open', limit: 1 })), soft(API.adminRenewalMismatches())]).then(function (a) {
        return { settings: a[0], review: a[1], stock: a[2], age: a[3], metrics: a[4], ops: a[5], renew: a[6] };
      });
    }, function (r) {
      var data = r.settings, items = flat(data);
      var bugCounts = window.TrueNestPilotBugCounts || {}, newBugs = Number(bugCounts.new) || 0;
      var brokerList = UI.sec('Môi giới') + U3.rows([U3.row({ to: '/admin/brokers', icon: 'users', label: 'Danh sách môi giới' }),   /* ADMINBROKERS 05/12 */
        U3.row({ to: '/admin/pilot', icon: 'check', label: 'Nhóm thử nghiệm', sub: 'Tiến độ thực hiện các việc cần thử của từng môi giới' }),
        U3.row({ to: '/admin/support', icon: 'alert', label: 'Yêu cầu hỗ trợ môi giới', val: newBugs ? newBugs + ' mới' : '' })]);   /* PILOTBUG 06/12 -> HOTRO 07/12 */
      var cfg = renewalCard(r.renew) + opsRow(r.ops) + brokerList + (isEmptySettings(data) ? EMPTY_SETTINGS() : MENU.map(function (m) {
        return UI.sec(m.sec) + U3.rows(m.ids.map(function (id) {
          var g = GROUP[id], n = Object.keys(items).filter(function (k) { return menuOf(items[k]) === id && isChanged(items[k]); }).length;
          var waiting = id === 'kho' && r.review.ok ? (r.review.v.groups || []).length : 0;   /* so nhom cap tin cho cham: kho chi nam o nhom nay */
          return U3.row({ to: '/admin/' + id, icon: g.icon, label: g.label, sub: g.sub, val: waiting ? waiting + ' nhóm chờ chấm' : (n ? n + ' đã đổi' : '') });
        }));
      }).join('') + hint('Bot và mini app dùng giá trị mới trong vài giây, không cần khởi động lại. Token, khoá API và ID chat vẫn ở tệp .env.'));
      return cfg;
    }, { what: 'trang quản trị', skeleton: skeleton(5), errorHtml: failHtml('trang quản trị') });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================================================
   * /admin/log: nhat ky thay doi (mau 13-log)
   * ===================================================================================================== */
  App.route('/admin/log', 'Nhật ký thay đổi', function (ctx) {
    ctx.el.innerHTML = shell('Nhật ký thay đổi', 'v3-adm-log', '<div data-adm-log></div>');
    UI.load(ctx.el.querySelector('[data-adm-log]'), function () { return API.adminSettings(); }, function (data) {
      var items = flat(data), audit = data.audit || [];
      if (!audit.length) return '';
      return U3.rows(audit.map(function (a) {
        var l = auditLine(a, items);
        return U3.row({ plain: true, label: l.label, sub: l.change, val: l.when + (l.source === 'bot' ? ' · lệnh bot' : '') });
      }));
    }, { what: 'nhật ký', skeleton: skeleton(4), errorHtml: failHtml('nhật ký'),
      empty: stateBlock('clock', 'Chưa có thay đổi nào', 'Mỗi lần thay đổi cấu hình sẽ được ghi lại ở đây.') });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================================================
   * /admin/reviews va /admin/reviews/:broker: danh gia moi gioi (mau 14-reviews, 14b-review-one)
   * ===================================================================================================== */
  function tagText(list) {
    return (list || []).map(function (t) { return (REVIEW_TAG[t.tag] || t.tag) + ' ×' + t.n; }).join(', ');
  }
  function starText(avg) { return avg == null ? '—' : String(avg.toFixed(1)).replace('.', ',') + '★'; }
  function reviewRow(b) {
    var lines = [];
    if (b.bad_tags && b.bad_tags.length) lines.push('Chưa tốt: ' + tagText(b.bad_tags));
    if (b.good_tags && b.good_tags.length) lines.push('Tốt: ' + tagText(b.good_tags));
    if (b.moved) lines.push('Môi giới hủy/dời lịch: ' + b.moved);
    if (b.skipped) lines.push('Bỏ qua: ' + b.skipped);
    return U3.row({ to: '/admin/reviews/' + encodeURIComponent(b.broker_id), avatar: b.name || 'MG', label: (b.name || 'Môi giới') + (b.test_account ? ' · tài khoản thử' : ''),
      sub: lines.join(' · ') || 'Chưa có nhãn đánh giá', val: starText(b.avg) + ' · ' + b.n });
  }
  App.route('/admin/reviews', 'Đánh giá môi giới', function (ctx) {
    var days = '90';
    ctx.el.innerHTML = shell('Đánh giá môi giới', 'v3-adm-rev', '<div data-adm-rseg></div><div data-adm-rev></div>');
    var segEl = ctx.el.querySelector('[data-adm-rseg]'), box = ctx.el.querySelector('[data-adm-rev]');
    function paintSeg() { segEl.innerHTML = segBar('data-rd', REVIEW_DAYS, days); }
    paintSeg();
    var h = UI.load(box, function () { return API.adminReviews(days); }, function (data) {
      var list = data.brokers || [];
      if (!list.length) return '';
      var enough = list.filter(function (b) { return b.enough; }), few = list.filter(function (b) { return !b.enough; });
      return (enough.length ? UI.sec('Từ 3 đánh giá') + U3.rows(enough.map(reviewRow)) : '') +
        (few.length ? UI.sec('Chưa đủ dữ liệu') + U3.rows(few.map(reviewRow)) : '') +
        hint('Chỉ để Khanh xem. Chưa ảnh hưởng xếp hạng hay ghép căn.');
    }, { what: 'đánh giá', skeleton: skeleton(4), errorHtml: failHtml('đánh giá'),
      empty: stateBlock('doc', 'Chưa có đánh giá nào', 'Đánh giá của khách sau buổi xem sẽ hiển thị ở đây. Môi giới không thấy các đánh giá này.') });
    segEl.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-rd]'); if (!b) return;
      days = b.getAttribute('data-rd'); PF.haptic.select(); paintSeg(); h.reload();
    });
    return { buttons: function () { return {}; } };
  });

  App.route('/admin/reviews/:broker', function (data) { return data || 'Đánh giá môi giới'; }, function (ctx) {
    ctx.el.innerHTML = shell('Đánh giá môi giới', 'v3-adm-revone', '<div data-adm-one></div>');
    UI.load(ctx.el.querySelector('[data-adm-one]'), function () { return API.adminReview(ctx.params.broker, '90'); }, function (data) {
      if (ctx.setTitle && data.name) ctx.setTitle(data.name);
      var list = data.reviews || [];
      var head = '<h2 class="sr-only">' + esc(data.name || 'Môi giới') + '</h2><div class="v3-tiles">' + tile('Điểm trung bình', starText(data.avg), '90 ngày') + tile('Đánh giá', nf.format(data.n || 0), 'có chấm sao') + '</div>';
      var tl = U3.rows([U3.row({ to: '/admin/timeline/broker/' + encodeURIComponent(ctx.params.broker), icon: 'clock', label: 'Dòng thời gian', sub: 'Từng bước giữa môi giới này và khách' })]);
      if (!list.length) return head + tl + stateBlock('doc', 'Chưa có đánh giá nào', 'Chưa có khách nào đánh giá môi giới này trong 90 ngày qua.');
      return head + tl + UI.sec('Khách đã đánh giá') + U3.rows(list.map(function (r) {
        var tags = (r.tags || []).map(function (t) { return REVIEW_TAG[t] || t; }).join(' · ');
        var homes = r.homes_seen ? 'đã xem ' + r.homes_seen + ' căn' : '';
        return U3.row({ plain: true, label: tags || 'Không chọn nhãn đánh giá', sub: [whenText(r.slot_at || r.created_at), homes].filter(Boolean).join(' · '), val: r.stars == null ? 'Bỏ qua' : r.stars + '★' });
      }));
    }, { what: 'đánh giá', skeleton: skeleton(4), errorHtml: failHtml('đánh giá') });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================================================
   * /admin/zalo: ghep cau Zalo bang ma QR (ZALOQR, docs/design/zaloqr-2026-11-23.md Q4). Man moi, chua co mau.
   * Goi qua API.adminZaloQr (GET /api/admin/zalo/qr) va API.adminZaloPair (POST /api/admin/zalo/pair), ham o v2/api2.js.
   * Ma QR chi nam trong bo nho trang (bien cuc bo), khong luu o dau ca; hoi lai moi 2 giay chi khi dang ghep, dung khi roi man.
   * ===================================================================================================== */
  App.route('/admin/zalo', 'Cầu Zalo', function (ctx) {
    ctx.el.innerHTML = shell('Cầu Zalo', 'v3-adm-zalo', '<div data-adm-zalo></div>');
    var box = ctx.el.querySelector('[data-adm-zalo]'), status = null, busy = false, timer = null, h = null;
    function stopPoll() { if (timer) { clearInterval(timer); timer = null; } }
    function startPoll() {
      if (timer) return;
      timer = setInterval(function () { if (h) h.reloadQuietly().catch(function () {}); }, 2000);
    }
    function sync() {
      if (status === 'pairing') startPoll(); else stopPoll();
      App.refreshChrome();
    }
    /* ADMINWIDE-FIX 09/12: ở khổ rộng nút nằm dưới chữ (CSS ẩn nút này ở khổ hẹp và ẩn nút đầu trang ở khổ rộng). */
    function zaloAct(label) { return '<button type="button" class="tn-btn tn-btn--soft v3-adm-zalo-act" data-zalo-act>' + esc(label) + '</button>'; }
    function render(d) {
      status = d.status;
      if (status === 'paired') return stateBlock('userCheck', 'Đã kết nối', 'Cầu Zalo đang nhận tin từ tài khoản Zalo phụ.');
      if (status === 'offline') return stateBlock('smartphone', 'Cầu Zalo chưa chạy', 'Không kết nối được với dịch vụ cầu Zalo. Kiểm tra dịch vụ trên máy chủ rồi thử lại.', zaloAct('Thử lại'));
      if (status === 'pairing') {
        if (!d.qr_png_b64) return stateBlock('scanText', 'Đang tạo mã…', 'Mã QR sẽ hiển thị ở đây trong vài giây.');
        return '<div class="v3-adm-qr" style="text-align:center;padding:16px 0">' +
          '<img alt="Mã QR ghép Zalo" width="240" height="240" style="max-width:100%;padding:12px;border-radius:12px;background:var(--b-on-primary);box-sizing:content-box" src="data:image/png;base64,' + esc(d.qr_png_b64) + '">' +
          '<p class="v3-adm-sub">Hết hạn sau ' + nf.format(d.expires_in_s || 0) + ' giây</p></div>' +
          hint('Mở Zalo trên điện thoại đang dùng tài khoản phụ › Quét mã.', 'smartphone');
      }
      return stateBlock('smartphone', status === 'failed' ? 'Chưa ghép được' : 'Chưa kết nối', status === 'failed' ? 'Mã hết lượt sử dụng hoặc đăng nhập thất bại. Bấm Tạo mã QR để thử lại.' : 'Bấm Tạo mã QR rồi quét bằng Zalo trên điện thoại đang dùng tài khoản phụ.', zaloAct('Tạo mã QR'));
    }
    h = UI.load(box, function () { return API.adminZaloQr(); }, render, {
      what: 'cầu Zalo', skeleton: skeleton(2), errorHtml: failHtml('cầu Zalo'),
      onData: sync, onError: function () { status = null; stopPoll(); App.refreshChrome(); }
    });
    function create() {
      if (busy) return;
      busy = true; PF.haptic.tap(); App.refreshChrome();
      API.adminZaloPair().then(function () { PF.haptic.success(); }, function (e) { PF.haptic.error(); UI.toast('Chưa tạo được mã QR. ' + UI.errorText(e)); })
        .then(function () { busy = false; return h.reloadQuietly().catch(function () {}); })
        .then(function () { busy = false; App.refreshChrome(); });
    }
    function retry() { PF.haptic.tap(); h.reload().catch(function () {}); }
    box.addEventListener('click', function (ev) {
      if (!ev.target.closest('[data-zalo-act]')) return;
      if (status === 'offline') retry(); else create();
    });
    return {
      buttons: function () {
        if (status === 'unpaired' || status === 'failed') return { main: { text: 'Tạo mã QR', loading: busy, onClick: create } };
        if (status === 'offline') return { main: { text: 'Thử lại', onClick: retry } };
        return {};
      },
      onShow: function () { sync(); },
      onHide: stopPoll,
      destroy: stopPoll
    };
  });

  /* =====================================================================================================
   * /admin/:group: mot nhom cau hinh (mau 12-group) + to sua gia tri (12b-group-sheet) + to Goi test
   * ===================================================================================================== */
  /* TERMSYNC (Khanh 08/12): bon so tien cua Dieu khoan doi thi cho 7 ngay roi moi ap dung; terms = data.terms_check
     {money_keys, delay_days, next_effective_text (dd/mm), pending: {effective_text, changes, changes_text} | null}.
     Cau xac nhan va khoi «Thay doi tu» la cau moi, cho Khanh duyet nguyen van. */
  function termsPendingNote(terms) {
    if (!terms || !terms.pending) return '';
    return 'Thay đổi từ ' + terms.pending.effective_text + ': ' + terms.pending.changes_text + '. Chưa áp dụng: Điều khoản, landing, bot và cách tính phí vẫn theo số cũ tới ngày đó.';
  }
  function termsAsk(it, next, terms) {
    if (!terms || (terms.money_keys || []).indexOf(it.key) < 0) return null;
    if (next === it.value) return 'Giữ ' + it.label_vi + ' ở ' + fmtVal(it, next) + '? Thay đổi đang chờ cho mục này sẽ bị hủy.';
    return 'Đổi ' + it.label_vi + ' từ ' + fmtVal(it, it.value) + ' thành ' + fmtVal(it, next) + '? Số mới áp dụng từ ' +
      terms.next_effective_text + ' (sau ' + terms.delay_days + ' ngày) và môi giới được báo để đồng ý lại.';
  }
  function openEditor(it, items, done, terms) {
    PF.haptic.tap();
    UI.sheet(it.label_vi, function (body, sh) {
      var pick = it.value, canReset = isChanged(it), numeric = it.type === 'int' || it.type === 'float';
      var h = '<p class="v3-adm-help">' + esc(it.help_vi || '') + (APPLY_NOTE[it.key] ? ' ' + esc(APPLY_NOTE[it.key]) : '') + '</p>';
      if (it.type === 'bool') {
        h += '<div class="v3-seg v3-adm-bool" role="radiogroup">' +
          '<button type="button" role="radio" data-bool="true" aria-checked="' + (!!pick) + '">Bật</button>' +
          '<button type="button" role="radio" data-bool="false" aria-checked="' + (!pick) + '">Tắt</button></div>';
      } else {
        var shown = it.type === 'text' || it.type === 'time' ? it.value : Math.round(Number(it.value) * (it.scale || 1) * 1e6) / 1e6;
        h += '<label class="v3-adm-fld"><span class="v3-adm-fld__l">Giá trị</span><span class="v3-adm-inp"><input type="' + (it.type === 'time' ? 'time' : 'text') + '"' + (numeric ? ' inputmode="decimal"' : '') +
          ' value="' + esc(shown == null ? '' : shown) + '"' + (it.type === 'text' ? ' maxlength="' + (it.max_len || 200) + '"' : '') + ' data-input>' +
          (numeric && it.unit_vi ? '<em>' + esc(it.unit_vi) + '</em>' : '') + '</span></label>';
      }
      var range = '';
      if (numeric && it.min != null && it.max != null) {
        var sc = it.scale || 1;
        range = 'Từ ' + nf.format(it.min * sc) + ' đến ' + nf.format(it.max * sc) + (it.unit_vi === '%' ? '%' : '') + ' · ';
      }
      h += '<p class="v3-adm-meta">' + esc(range + 'Mặc định ' + fmtVal(it, it.default) + (canReset ? ' · hiện đang dùng giá trị đã thay đổi' : '')) + '</p>' +
        '<p class="v3-adm-err" data-err role="alert" hidden></p>' +
        '<div class="v3-adm-rowbtn">' + (canReset ? '<button type="button" class="tn-btn tn-btn--soft" data-reset>Về mặc định</button>' : '') +
        '<button type="button" class="tn-btn" data-save>Lưu</button></div>';
      body.innerHTML = h;
      var err = body.querySelector('[data-err]'), save = body.querySelector('[data-save]'), input = body.querySelector('[data-input]');
      function fail(text) { err.textContent = text; err.hidden = false; PF.haptic.error(); }
      function readValue() {
        if (it.type === 'bool') return { ok: true, value: !!pick };
        var raw = input.value;
        if (it.type === 'time') return /^([01]\d|2[0-3]):[0-5]\d$/.test(raw) ? { ok: true, value: raw } : { ok: false, text: 'Nhập giờ dạng HH:MM.' };
        if (it.type === 'text') return { ok: true, value: raw.trim() };
        var n = Number(String(raw).replace(/\s/g, '').replace(',', '.'));
        if (!raw.trim() || !isFinite(n)) return { ok: false, text: 'Nhập một số.' };
        if (it.type === 'int' && n !== Math.floor(n)) return { ok: false, text: 'Nhập số nguyên.' };
        var sc2 = it.scale || 1, v = Math.round(n / sc2 * 1e6) / 1e6;
        if ((it.min != null && v < it.min) || (it.max != null && v > it.max)) {
          return { ok: false, text: 'Giá trị phải từ ' + nf.format(it.min * sc2) + ' đến ' + nf.format(it.max * sc2) + (it.unit_vi === '%' ? '%' : '') + '.' };
        }
        return { ok: true, value: v };
      }
      /* RENTWAIT 13/12: mo bot khach cho tat ca (che do 3) luon hoi lai, ghi so nguoi se nhan tin bao mo; bam xac nhan
         moi gui (notify_waitlist). Cau hoi la cau moi, cho Khanh duyet. */
      function rentwaitAsk(next) {
        if (it.key !== 'RENTERGATE_MODE' || next !== 3) return null;
        var n = Number(it.rentwait_pending) || 0;
        return 'Mở bot khách cho tất cả? ' + nf.format(n) + ' người từng bị chặn sẽ nhận tin báo TrueNest đã mở, mỗi người một lần (tin rơi vào 23:00–06:00 thì gửi lúc 06:00).';
      }
      function confirmText(next) {
        if (it.key === 'TRUENEST_FEE_ENABLED') return next ? 'Bật thu phí khách TrueNest? Giao dịch ghi từ bây giờ bị tính ' + fmtVal(items.TRUENEST_FEE_RATE, items.TRUENEST_FEE_RATE.value) + ' hoa hồng, và môi giới nhận tin báo ngay.' : 'Tắt thu phí khách TrueNest? Giao dịch mới không tính phí; nợ cũ tạm không nhắc, không chặn.';
        if (it.key === 'PILOT_MODE') return next ? 'Bật chế độ dùng thử? Mọi môi giới dùng như Premium.' : 'Kết thúc giai đoạn thử nghiệm? Các giao dịch đã ghi vẫn được miễn phí giới thiệu.';
        /* PAYSAFE: hai câu chép nguyên văn db/paysafe_text.py ADMIN_CONFIRM_ON_VI / ADMIN_CONFIRM_OFF_VI (test so). */
        if (it.key === 'PAYMENT_SAFE_MODE') return next ? 'Bật chế độ an toàn? Bot và mini app sẽ ẩn giá và chuyển khoản của gói Premium.' : 'Tắt chế độ an toàn? Bot và mini app hiện lại giá và chuyển khoản như cũ.';
        if (it.key === 'SPONSOR_ENABLED') return next ? 'Bật căn tài trợ? Môi giới sẽ nạp được credit quảng cáo.' : 'Tắt căn tài trợ? Màn nạp credit sẽ ẩn; số dư của môi giới giữ nguyên.';
        return termsAsk(it, next, terms) || 'Đổi ' + it.label_vi + ' từ ' + fmtVal(it, it.value) + ' thành ' + fmtVal(it, next) + '? ' + (APPLY_NOTE[it.key] || 'Có hiệu lực ngay.');
      }
      function send(call) {
        save.disabled = true; err.hidden = true;
        call().then(function () { PF.haptic.success(); sh.close(); UI.toast(terms && (terms.money_keys || []).indexOf(it.key) >= 0 ? 'Đã lưu. Số mới áp dụng từ ' + terms.next_effective_text + '.' : SAVED); done(); }, function (e) { save.disabled = false; fail(UI.errorText(e)); });
      }
      function run(call, ask) {
        if (it.money) PF.confirm(ask, function (ok) { if (ok) send(call); });
        else send(call);
      }
      body.addEventListener('click', function (ev) {
        var b = ev.target.closest('[data-bool]');
        if (b) {
          PF.haptic.select(); pick = b.getAttribute('data-bool') === 'true';
          body.querySelectorAll('[data-bool]').forEach(function (x) { x.setAttribute('aria-checked', String(x === b)); });
          return;
        }
        if (ev.target.closest('[data-save]')) {
          PF.haptic.tap();
          var r = readValue(); if (!r.ok) { fail(r.text); return; }
          if (r.value === it.value && !(terms && terms.pending && (terms.money_keys || []).indexOf(it.key) >= 0)) { sh.close(); return; }
          var openAsk = rentwaitAsk(r.value);
          if (openAsk) {
            PF.confirm(openAsk, function (ok) { if (ok) send(function () { return API.putAdminSetting(it.key, r.value, { notify_waitlist: true }); }); });
            return;
          }
          run(function () { return API.putAdminSetting(it.key, r.value); }, confirmText(r.value));
          return;
        }
        if (ev.target.closest('[data-reset]')) {
          PF.haptic.tap();
          run(function () { return API.resetAdminSetting(it.key); }, termsAsk(it, it.default, terms) || 'Đưa ' + it.label_vi + ' về mặc định (' + fmtVal(it, it.default) + ')? ' + (APPLY_NOTE[it.key] || 'Có hiệu lực ngay.'));
        }
      });
    });
  }

  /* Goi test cua chinh admin (cot brokers.tier, khong phai cau hinh chung): dat trong nhom Tien. */
  function openTestTier(done) {
    PF.haptic.tap();
    UI.sheet('Gói test', function (body, sh) {
      body.innerHTML = '<p class="v3-adm-help">Chọn gói để thử trên tài khoản của ' + esc(UI.address()) + '. Chỉ đổi gói của riêng tài khoản này.</p>' +
        '<div class="v3-adm-rowbtn"><button type="button" class="tn-btn tn-btn--soft" data-tier="free">Miễn phí</button><button type="button" class="tn-btn" data-tier="premium">Premium</button></div>';
      body.addEventListener('click', function (ev) {
        var choice = ev.target.closest('[data-tier]'); if (!choice) return;
        choice.disabled = true; PF.haptic.tap();
        API.setTestTier(choice.getAttribute('data-tier')).then(function (res) {
          PF.haptic.success(); sh.close(); done();
          UI.toast(res.tier === 'free' ? 'Đã chuyển sang gói Miễn phí (thử nghiệm).' : 'Đã chuyển sang gói ' + (TIERS[res.tier] || res.tier) + ' (test) đến ' + UI.fmtDate(res.expires_at) + '.');
        }, function (e) { choice.disabled = false; PF.haptic.error(); UI.toast(UI.errorText(e)); });
      });
    });
  }

  function groupScreen(ctx) {
    var gid = ctx.params.group, data = null, tier = null, loader, kex = null;
    ctx.el.innerHTML = shell('Cấu hình', 'v3-adm-group', '<div data-adm-group></div>');
    var box = ctx.el.querySelector('[data-adm-group]');
    function loadAll() {
      var p = API.adminSettings();
      if (gid === 'kho') {                  /* viec cua kho: so cho cham, tinh hinh, tin cu, so lieu; loi o day khong lam hong trang */
        return Promise.all([p, soft(API.adminKhoReview()), soft(API.adminKhoStock()), soft(API.adminKhoAge()), soft(API.adminKhoMetrics(30))]).then(function (a) {
          kex = { review: a[1], stock: a[2], age: a[3], metrics: a[4] }; return a[0];
        });
      }
      if (gid !== 'money') return p;
      return p.then(function (d) {          /* goi test cua rieng admin: loi o day khong lam hong trang */
        return API.profile().then(function (pr) { tier = pr && pr.tier || 'free'; return d; }, function () { tier = null; return d; });
      });
    }
    loader = UI.load(box, loadAll, function (d) {
      data = d;
      var g = GROUP[gid], all = flat(d);
      if (!g) return stateBlock('doc', 'Không có nhóm này', 'Quay lại và chọn một nhóm cấu hình.');
      if (ctx.setTitle) ctx.setTitle(g.label);
      var mine = Object.keys(all).map(function (k) { return all[k]; }).filter(function (x) { return menuOf(x) === gid; });
      var nav = navRows(gid, d);
      if (!mine.length && !nav.length && !kex) return EMPTY_SETTINGS();
      var sponsor = mine.filter(function (it) { return it.key === 'SPONSOR_ENABLED' || it.key === 'SPONSOR_PRICE_VND' || it.key === 'SPONSOR_MIN_TOPUP_VND'; });
      var ordinary = mine.filter(function (it) { return sponsor.indexOf(it) < 0; });
      var list = ordinary.map(valRow).concat(nav);
      var sh = d.pilot_fee_shadow;   /* COMMREC 29/11: phi le ra phai tra cua deal luc dung thu, chi de thong ke */
      if (gid === 'pay' && sh) list.push(U3.row({ icon: 'wallet', label: 'Phí lẽ ra phải trả (dùng thử)', sub: sh.deals ? sh.deals + ' giao dịch khách TrueNest' : 'Chưa có giao dịch nào', val: UI.fmtMoney(sh.total_vnd) }));
      if (gid === 'money' && tier) list.push(U3.row({ btn: 'data-test-tier', icon: 'userCheck', label: 'Gói test', val: TIERS[tier] || tier }));
      var tc = d.terms_check, hasMoney = tc && mine.some(function (it) { return (tc.money_keys || []).indexOf(it.key) >= 0; }),
        warn = hasMoney && tc.pending ? hint(termsPendingNote(tc)) : '';
      var groups = gid === 'money'
        ? UI.sec('Thanh toán') + U3.rows(list) + (sponsor.length ? UI.sec('Căn tài trợ') + U3.rows(sponsor.map(valRow)) : '')
        : UI.sec(g.sub) + U3.rows(list);
      return '<h2 class="sr-only">' + esc(g.label) + '</h2>' + (warn ? '<div class="v3-adm-terms" role="status">' + warn + '</div>' : '') + groups + (kex ? UI.sec('Việc của danh mục') + workRows(kex) + (kex.age.ok ? ageBlock(kex.age.v) : '') : '') + (mine.length ? hint('Chạm một dòng để sửa. Thay đổi cấu hình được ghi vào Nhật ký thay đổi; thời điểm có hiệu lực tùy theo mục cấu hình.') : '');
    }, { what: 'cấu hình', skeleton: skeleton(5), errorHtml: failHtml('cấu hình') });
    box.addEventListener('click', function (ev) {
      if (ev.target.closest('[data-test-tier]')) { openTestTier(function () { loader.reloadQuietly().catch(function () {}); }); return; }
      var b = ev.target.closest('[data-akey]'); if (!b || !data) return;
      var it = flat(data)[b.getAttribute('data-akey')]; if (!it) return;
      openEditor(it, flat(data), function () { loader.reloadQuietly().catch(function () {}); }, data.terms_check);
    });
    return { buttons: function () { return {}; } };
  }
  /* Duong /admin/<kho...> do pages-admin-kho3.js dang ky: neu chung nap sau thi route nhom nay thang truoc, nen chuyen sang bang cua kho. */
  var KHO_TITLE = { khoreview: 'Chấm cặp danh mục', khostock: 'Tình hình danh mục', khoage: 'Tin cũ đang hỏi lại', khometrics: 'Số liệu danh mục' }, groupTitle = 'Cấu hình';
  /* Tieu de la ham: router.js chi doi chu khi tieu de la ham (setTitle(data) tra ve data). */
  App.route('/admin/:group', function (data) { return data || groupTitle; }, function (ctx) {
    var kho = window.TrueNestV3Kho && window.TrueNestV3Kho['/admin/' + ctx.params.group];
    groupTitle = KHO_TITLE[ctx.params.group] || (GROUP[ctx.params.group] && GROUP[ctx.params.group].label) || 'Cấu hình';
    if (kho) return kho(ctx);
    return groupScreen(ctx);
  });
})();
