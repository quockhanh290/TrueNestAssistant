/* TrueNest v2 - tiện ích giao diện dùng chung (định dạng, biểu tượng, hộp thoại, thông báo, bốn trạng thái).
 * Không gọi API, không đụng nền tảng (việc của platform.js).
 */
(function (root) {
  'use strict';
  var doc = root.document;

  var PF = function () { return root.TrueNestPlatform; };

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (m) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m];
    });
  }

  /** 12500000 -> "12,5 tr"; 28000000 -> "28 tr"; rỗng -> "" */
  function fmtPrice(vnd) {
    var n = Number(vnd);
    if (!isFinite(n) || n <= 0) return '';
    var tr = n / 1e6;
    var s = (Math.round(tr * 10) / 10).toString().replace('.', ',');
    return s + ' tr';
  }
  function fmtMoney(vnd) {
    var n = Number(vnd);
    if (!isFinite(n)) return '0 tr';
    var s = (Math.round(n / 1e5) / 10).toString().replace('.', ',');
    return s + ' tr';
  }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  /* Lịch xem tính theo giờ Việt Nam (UTC+7) dù máy người xem ở múi giờ nào. */
  function vn(sec) { return new Date((Number(sec) + 7 * 3600) * 1000); }
  /** epoch giây -> "15/11 14:30" */
  function fmtDateTime(sec) {
    var n = Number(sec); if (!isFinite(n) || n <= 0) return '';
    var d = vn(n);
    return pad(d.getUTCDate()) + '/' + pad(d.getUTCMonth() + 1) + ' ' + pad(d.getUTCHours()) + ':' + pad(d.getUTCMinutes());
  }
  function fmtDate(sec) {
    var n = Number(sec); if (!isFinite(n) || n <= 0) return '';
    var d = vn(n);
    return pad(d.getUTCDate()) + '/' + pad(d.getUTCMonth() + 1);
  }
  /** epoch giây -> "2026-10-17" theo ngày Việt Nam (dùng để gom lịch theo ngày). */
  function dayKey(sec) { var d = vn(sec); return d.getUTCFullYear() + '-' + pad(d.getUTCMonth() + 1) + '-' + pad(d.getUTCDate()); }
  /** epoch giây -> thứ trong tuần theo giờ Việt Nam (0 = Chủ nhật). */
  function dayOfWeek(sec) { return vn(sec).getUTCDay(); }
  var DOW = ['Chủ nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'];
  /** "2026-10-17" -> "Thứ Bảy, 17/10" (chuỗi ngày do máy chủ tính theo giờ Việt Nam, không dùng đồng hồ máy). */
  function fmtDay(iso) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || '')); if (!m) return '';
    var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
    return DOW[d.getUTCDay()] + ', ' + m[3] + '/' + m[2];
  }
  /** epoch giây -> "hôm nay" / "3 ngày trước" */
  function ago(sec) {
    var n = Number(sec); if (!isFinite(n) || n <= 0) return '';
    var days = Math.floor((Date.now() / 1000 - n) / 86400);
    if (days <= 0) return 'hôm nay';
    if (days < 60) return days + ' ngày trước';
    return Math.floor(days / 30) + ' tháng trước';
  }

  function svg(inner, size, extra) {
    return '<svg width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"' + (extra || '') + '>' + inner + '</svg>';
  }
  /* Đường nét lấy từ mẫu UI/Main.dc.html (bộ biểu tượng Lucide) */
  var P = {
    building: '<path d="M6 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18Z"></path><path d="M6 12H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"></path><path d="M18 9h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-2"></path><path d="M10 6h4"></path><path d="M10 10h4"></path><path d="M10 14h4"></path><path d="M10 18h4"></path>',
    users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M22 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path>',
    calendar: '<rect width="18" height="18" x="3" y="4" rx="2" ry="2"></rect><line x1="16" x2="16" y1="2" y2="6"></line><line x1="8" x2="8" y1="2" y2="6"></line><line x1="3" x2="21" y1="10" y2="10"></line>',
    calendarPlus: '<rect width="18" height="18" x="3" y="4" rx="2" ry="2"></rect><line x1="16" x2="16" y1="2" y2="6"></line><line x1="8" x2="8" y1="2" y2="6"></line><line x1="3" x2="21" y1="10" y2="10"></line><line x1="12" x2="12" y1="13" y2="19"></line><line x1="9" x2="15" y1="16" y2="16"></line>',
    wallet: '<rect width="20" height="12" x="2" y="6" rx="2"></rect><circle cx="12" cy="12" r="2"></circle><path d="M6 12h.01M18 12h.01"></path>',
    back: '<path d="m12 19-7-7 7-7"></path><path d="M19 12H5"></path>',
    close: '<path d="M18 6 6 18"></path><path d="m6 6 12 12"></path>',
    search: '<circle cx="11" cy="11" r="8"></circle><path d="m21 21-4.3-4.3"></path>',
    sliders: '<line x1="21" x2="14" y1="4" y2="4"></line><line x1="10" x2="3" y1="4" y2="4"></line><line x1="21" x2="12" y1="12" y2="12"></line><line x1="8" x2="3" y1="12" y2="12"></line><line x1="21" x2="16" y1="20" y2="20"></line><line x1="12" x2="3" y1="20" y2="20"></line><line x1="14" x2="14" y1="2" y2="6"></line><line x1="8" x2="8" y1="10" y2="14"></line><line x1="16" x2="16" y1="18" y2="22"></line>',
    plus: '<path d="M5 12h14"></path><path d="M12 5v14"></path>',
    image: '<rect width="18" height="18" x="3" y="3" rx="2" ry="2"></rect><circle cx="9" cy="9" r="2"></circle><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"></path>',
    pin: '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"></path><circle cx="12" cy="10" r="3"></circle>',
    bed: '<path d="M2 4v16"></path><path d="M2 8h18a2 2 0 0 1 2 2v10"></path><path d="M2 17h20"></path><path d="M6 8v9"></path>',
    bath: '<path d="M9 6 6.5 3.5a1.5 1.5 0 0 0-1-1C4.7 2.5 4 3.2 4 4v2"></path><path d="M2 12h20"></path><path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"></path>',
    ruler: '<path d="M21.3 8.7 8.7 21.3c-1 1-2.5 1-3.4 0l-2.6-2.6c-1-1-1-2.5 0-3.4L15.3 2.7c1-1 2.5-1 3.4 0l2.6 2.6c1 1 1 2.5 0 3.4Z"></path><path d="m14.5 3.5 2 2"></path><path d="m11.5 6.5 2 2"></path><path d="m8.5 9.5 2 2"></path><path d="m5.5 12.5 2 2"></path>',
    wifi: '<path d="M5 12.55a11 11 0 0 1 14.08 0"></path><path d="M1.42 9a16 16 0 0 1 21.16 0"></path><path d="M8.53 16.11a6 6 0 0 1 6.95 0"></path><line x1="12" x2="12.01" y1="20" y2="20"></line>',
    waves: '<path d="M2 6c.6.5 1.2 1 2.5 1C7 7 7 5 9.5 5c2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"></path><path d="M2 12c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"></path><path d="M2 18c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"></path>',
    dumbbell: '<path d="m6.5 6.5 11 11"></path><path d="m21 21-1-1"></path><path d="m3 3 1 1"></path><path d="m18 22 4-4"></path><path d="m2 6 4-4"></path>',
    tag: '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"></path><circle cx="7.5" cy="7.5" r=".5"></circle>',
    phone: '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"></path>',
    share: '<path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"></path><polyline points="16 6 12 2 8 6"></polyline><line x1="12" x2="12" y1="2" y2="15"></line>',
    refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"></path><path d="M21 3v5h-5"></path><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"></path><path d="M8 16H3v5"></path>',
    chevron: '<path d="m9 18 6-6-6-6"></path>',
    lock: '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path>',
    link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path>',
    wrench: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94z"></path>',
    user: '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle>',
    userPlus: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M19 8v6"></path><path d="M16 11h6"></path>',
    help: '<circle cx="12" cy="12" r="10"></circle><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"></path><path d="M12 17h.01"></path>',
    doc: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><path d="M14 2v6h6"></path><path d="M8 13h8"></path><path d="M8 17h5"></path>',
    check: '<path d="M20 6 9 17l-5-5"></path>',
    alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"></path><path d="M12 9v4"></path><path d="M12 17h.01"></path>',
    area: '<path d="M4 9V4h5M20 15v5h-5M4 4l6 6M20 20l-6-6"></path>',
    camera: '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3z"></path><circle cx="12" cy="13" r="3.5"></circle>',
    nodes: '<circle cx="6" cy="12" r="2.5"></circle><circle cx="18" cy="6" r="2.5"></circle><circle cx="18" cy="18" r="2.5"></circle><path d="M8.2 10.8l7.6-3.6M8.2 13.2l7.6 3.6"></path>',
    grid: '<rect x="4" y="4" width="7" height="7" rx="1.5"></rect><rect x="13" y="4" width="7" height="7" rx="1.5"></rect><rect x="4" y="13" width="7" height="7" rx="1.5"></rect><rect x="13" y="13" width="7" height="7" rx="1.5"></rect>',
    card: '<rect x="3" y="6" width="18" height="14" rx="2"></rect><path d="M3 10h18M16 15h2"></path>',
    sofa: '<path d="M20 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3"></path><path d="M2 11v5a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a2 2 0 0 0-4 0v2H6v-2a2 2 0 0 0-4 0Z"></path><path d="M4 18v2M20 18v2"></path>',
    stairs: '<path d="M3 21h4v-4h4v-4h4V9h4V5"></path>',
    eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"></path><circle cx="12" cy="12" r="3"></circle>',
    clock: '<circle cx="12" cy="12" r="9"></circle><path d="M12 7v5l3 2"></path>',
    bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"></path><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"></path>',
    chart: '<path d="M4 20V10"></path><path d="M10 20V4"></path><path d="M16 20v-7"></path><path d="M22 20V7"></path><path d="M2 20h21"></path>',
    settings: '<circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-2.12 2.12-.06-.06a1.7 1.7 0 0 0-1.88-.34 1.7 1.7 0 0 0-1.03 1.56V20.3h-3v-.08A1.7 1.7 0 0 0 10.68 18.66a1.7 1.7 0 0 0-1.88.34l-.06.06-2.12-2.12.06-.06A1.7 1.7 0 0 0 7.02 15a1.7 1.7 0 0 0-1.56-1.03H5.4v-3h.06A1.7 1.7 0 0 0 7.02 9.94 1.7 1.7 0 0 0 6.68 8.06L6.62 8l2.12-2.12.06.06a1.7 1.7 0 0 0 1.88.34 1.7 1.7 0 0 0 1.03-1.56V4.7h3v.08a1.7 1.7 0 0 0 1.03 1.56 1.7 1.7 0 0 0 1.88-.34l.06-.06L19.8 8l-.06.06a1.7 1.7 0 0 0-.34 1.88 1.7 1.7 0 0 0 1.56 1.03h.08v3h-.08A1.7 1.7 0 0 0 19.4 15Z"></path>'
  };
  var ICON = {};
  Object.keys(P).forEach(function (k) {
    ICON[k] = function (size, extra) { return svg(P[k], size || 16, extra); };
  });
  ICON.imageThin = function () { return svg(P.image, 30).replace('stroke-width="2"', 'stroke-width="1.75"'); };

  /** Giữ chữ ký cũ: 'ok' = báo thành công, còn lại = chạm nút. Rung thật nằm ở platform.js. */
  function haptic(kind) {
    var h = PF().haptic;
    if (kind === 'ok') h.success(); else if (kind === 'select') h.select(); else if (kind === 'err') h.error(); else h.tap();
  }

  var toastTimer = null;
  function toast(msg) {
    var el = doc.getElementById('toast');
    if (!el) { el = doc.createElement('div'); el.id = 'toast'; el.className = 'toast'; el.setAttribute('role', 'status'); doc.body.appendChild(el); }
    el.textContent = msg; el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.hidden = true; }, 3200);
  }

  /** Mở hộp thoại dưới. build(contentEl, api) điền nội dung. Trả về { close }. */
  function sheet(title, build) {
    var scrim = doc.createElement('div');
    scrim.className = 'scrim';
    var box = doc.createElement('div');
    box.className = 'sheet'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', title);
    box.innerHTML = '<div class="sheet__head"><h2>' + esc(title) + '</h2><button type="button" class="icon-btn" aria-label="Đóng">' + ICON.close(18) + '</button></div><div class="sheet__body"></div>';
    scrim.appendChild(box); doc.body.appendChild(scrim);
    var prevFocus = doc.activeElement;
    PF().lockSwipe(true);
    function close() {
      PF().lockSwipe(false);
      doc.removeEventListener('keydown', onKey);
      if (scrim.parentNode) scrim.parentNode.removeChild(scrim);
      if (prevFocus && prevFocus.focus) { try { prevFocus.focus(); } catch (e) { /* bỏ qua */ } }
    }
    function onKey(e) { if (e.key === 'Escape') close(); }
    doc.addEventListener('keydown', onKey);
    scrim.addEventListener('click', function (e) { if (e.target === scrim) close(); });
    box.querySelector('.icon-btn').addEventListener('click', close);
    var api = { close: close, box: box };
    build(box.querySelector('.sheet__body'), api);
    var first = box.querySelector('input,select,button.btn');
    if (first) { try { first.focus(); } catch (e) { /* bỏ qua */ } }
    return api;
  }

  function pageOf(el) {
    while (el && !(el.tagName === 'SECTION' && (' ' + el.className + ' ').indexOf(' view ') >= 0)) el = el.parentNode;
    return el;
  }
  function version() { return root.TrueNestAPI && root.TrueNestAPI.writeVersion ? root.TrueNestAPI.writeVersion() : 0; }
  /** Register a display loader with its mounted router page.  `reload(true)`
   * must retain current content; the router only calls it after a write. */
  function watch(el, reload, canRefresh) {
    var page = pageOf(el), seen = -1;
    var entry = {
      reload: function (quiet) {
        var started = version();
        return Promise.resolve(reload(!!quiet)).then(function () { seen = started; }, function () {});
      },
      stale: function () { return seen < version(); },
      reloadIfStale: function () {
        if (entry.stale() && (!canRefresh || canRefresh())) return entry.reload(true);
      }
    };
    if (page) (page.__tnLoaders || (page.__tnLoaders = [])).push(entry);
    return entry;
  }
  function reloadStale(page) {
    (page && page.__tnLoaders || []).forEach(function (entry) { entry.reloadIfStale(); });
  }

  /** Tải dữ liệu vào el với đủ bốn trạng thái. loader() -> Promise; render(data) -> html ('' = rỗng).
   *  opts: { what, skeletonN, skeletonH, empty (html), onData(data) }. Bấm [data-retry] trong el thì tải lại. */
  function load(el, loader, render, opts) {
    opts = opts || {};
    var seq = 0;
    function run(quiet) {
      var my = ++seq;
      var scrollY = root.pageYOffset || 0;
      if (!quiet) el.innerHTML = opts.skeleton || skeleton(opts.skeletonN || 3, opts.skeletonH);
      return loader().then(function (data) {
        if (my !== seq) return;
        var html = render(data);
        el.innerHTML = html || opts.empty || '';
        if (quiet) root.scrollTo(0, scrollY);
        if (opts.onData) opts.onData(data);
      }, function (e) {
        if (my !== seq) return;
        if (quiet) { toast(e.message || 'Không tải được. Kiểm tra mạng rồi thử lại.'); throw e; }
        el.innerHTML = opts.errorHtml ? opts.errorHtml(e) : errorState(e, opts.what);
        if (opts.onError) opts.onError(e);
        throw e;
      });
    }
    var fresh = watch(el, run, opts.canRefresh);
    el.addEventListener('click', function (ev) { if (ev.target.closest('[data-retry]')) { ev.stopPropagation(); haptic(); fresh.reload(false); } });
    fresh.reload(false);
    return { reload: function () { return fresh.reload(false); }, reloadQuietly: function () { return fresh.reload(true); }, reloadIfStale: fresh.reloadIfStale };
  }

  /** Bấm [data-call] trong el thì gọi số (một lần cho mỗi el). */
  function bindCalls(el) {
    el.addEventListener('click', function (e) {
      var b = e.target.closest('[data-call]'); if (!b) return;
      PF().haptic.tap();
      if (!callPhone(b.getAttribute('data-call'))) toast('Không có số điện thoại');
    });
  }

  function callPhone(phone) { return PF().openTel(phone); }

  /* ---------- bốn trạng thái: tải / rỗng / lỗi mạng / hết phiên (401) ---------- */
  function skeleton(n, h) {
    var out = '';
    for (var i = 0; i < (n || 3); i++) out += '<div class="skel"' + (h ? ' style="height:' + h + 'px"' : '') + '></div>';
    return '<div class="skels" role="status" aria-label="Đang tải">' + out + '</div>';
  }
  function msg(iconName, title, text, actionHtml, role) {
    return '<div class="msg"' + (role ? ' role="' + role + '"' : '') + '>' + ICON[iconName](40) + '<h3>' + esc(title) + '</h3>' +
      (text ? '<p>' + text + '</p>' : '') + (actionHtml || '') + '</div>';
  }
  /** Lỗi tải: 401 thì hướng dẫn mở lại từ bot, KHÔNG có nút Thử lại (initData cố định nên gọi lại vẫn 401). */
  function errorState(e, what) {
    if (e && e.status === 401) {
      var demoHint = PF().authMode() === 'none'
        ? 'Mở ứng dụng từ bot @truenest_bot, hoặc thêm ?demo=1&broker_id=… vào địa chỉ khi thử trên máy.'
        : 'Đóng ứng dụng bằng nút X ở góc trên, rồi mở lại từ bot @truenest_bot.';
      return msg('lock', 'Phiên đã hết hạn', esc(demoHint), '', 'alert');
    }
    if (isTier(e)) return tierPrompt(e);
    if (e && e.status === 404) return msg('search', 'Không tìm thấy', 'Mục này không còn hoặc không thuộc tài khoản của bạn.', '', 'alert');
    return msg('alert', 'Không tải được ' + (what || 'dữ liệu'), 'Kiểm tra kết nối mạng rồi thử lại. Dữ liệu của bạn không bị mất.',
      '<button type="button" class="add add--quiet" data-retry>' + ICON.refresh(16) + 'Thử lại</button>', 'alert');
  }
  function emptyState(iconName, title, text, actionHtml) { return msg(iconName, title, esc(text || ''), actionHtml); }

  /** Máy chủ từ chối vì gói chưa đủ: 403 { error:'tier_required', error_vi, required_tier } (bài đăng đa ngôn ngữ trả 400 cùng mã). */
  function isTier(e) { return !!e && e.code === 'tier_required'; }
  var TIER_NAME = { pro: 'Pro', max: 'Max' };
  /** Khối mời nâng cấp: câu của máy chủ (error_vi) nguyên văn, kèm nút sang Nâng cấp gói. */
  function tierPrompt(e) {
    var d = (e && e.data) || {}, need = TIER_NAME[d.required_tier] || '';
    return msg('lock', need ? 'Cần gói ' + need : 'Cần nâng cấp gói', esc(d.error_vi || e.message || 'Tính năng này cần gói cao hơn.'),
      '<a class="tn-btn" href="/v2/profile/upgrade" data-go="/profile/upgrade">' + ICON.tag(16) + 'Xem các gói</a>', 'alert');
  }

  /* ===================================================================================================
   * Thành phần dùng chung theo mẫu 3 (UI/mock3-*.html). Chỉ dựng HTML; màu đi qua var() ở app2.css.
   * Bộ 6 màu nhấn: blue, orange, purple, red, green, teal (tokens.css).
   * ================================================================================================= */
  var ACCS = ['blue', 'orange', 'purple', 'red', 'green', 'teal'];
  function hashStr(s) {
    var h = 0; s = String(s == null ? '' : s);
    for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
    return h;
  }
  /** Màu nhấn chọn cố định theo chuỗi (cùng tên luôn cùng màu). Trả về tên: 'blue'... */
  function accOf(seed) { return ACCS[hashStr(seed) % ACCS.length]; }

  /** Ảnh đại diện chữ cái đầu của tên gọi (từ cuối của họ tên: "Thu Hà" -> "H"). */
  function avatar(name, size) {
    var words = String(name || '').trim().split(/\s+/), last = words[words.length - 1] || '?';
    var ch = (Array.from(last)[0] || '?').toUpperCase();
    return '<span class="tn-avatar" style="--acc:var(--acc-' + accOf(name) + ');--sz:' + (size || 40) + 'px" aria-hidden="true">' + esc(ch) + '</span>';
  }
  /** Ô icon nền màu. */
  function tile(icon, acc, size, iconSize) {
    size = size || 30;
    return '<span class="tn-tile" style="--acc:var(--acc-' + (acc || 'blue') + ');--sz:' + size + 'px" aria-hidden="true">' + ICON[icon](iconSize || Math.round(size * 0.6)) + '</span>';
  }
  /** Nhãn trạng thái. key: open | soon | rented | urgent. */
  function pill(label, key, icon) {
    return '<span class="tn-pill tn-s-' + key + '">' + (icon ? ICON[icon](12) : '') + esc(label) + '</span>';
  }
  /** Đầu mục. rightHtml: thường là secLink(). */
  function sec(title, rightHtml) { return '<div class="tn-sec"><span>' + esc(title) + '</span>' + (rightHtml || '') + '</div>'; }
  function secLink(path, label) { return '<a href="/v2' + path + '" data-go="' + esc(path) + '">' + esc(label) + ' ›</a>'; }

  /** Một dòng trong cụm. Icon của dòng luôn là nét đơn sắc; ô màu chỉ dành cho thẻ/stat/avatar. */
  function row(o) {
    var lead = '', cls = 'tn-row';
    if (o.time) { lead = '<span class="tn-tm"><b>' + esc(o.time.t) + '</b><i>' + esc(o.time.s) + '</i></span>'; cls += ' tn-row--time tn-row--plain'; }
    else if (o.avatar) { lead = avatar(o.avatar, 36); cls += ' tn-row--av'; }
    else if (o.icon) { lead = '<span class="tn-row__icon' + (o.action ? ' is-action' : '') + '" aria-hidden="true">' + (ICON[o.icon] ? ICON[o.icon](23) : '') + '</span>'; cls += ' tn-row--icon'; }
    else cls += ' tn-row--plain';
    if (o.plain && cls.indexOf('--plain') < 0) cls += ' tn-row--plain';
    var inner = lead + '<span class="tn-row__lb">' + esc(o.label) + (o.sub ? '<span class="tn-row__sub">' + esc(o.sub) + '</span>' : '') + '</span>' +
      (o.pill || '') +
      (o.badge ? '<span class="tn-badge" aria-label="' + esc(o.badge) + ' đang chờ">' + esc(o.badge) + '</span>' : '') +
      (o.val != null && o.val !== '' ? '<span class="tn-row__val">' + esc(o.val) + '</span>' : '') +
      ((o.to || o.btn || o.chev) ? '<span class="tn-row__chev">' + ICON.chevron(16) + '</span>' : '');
    if (o.to) return '<a class="' + cls + '" href="/v2' + o.to + '" data-go="' + esc(o.to) + '">' + inner + '</a>';
    if (o.btn) return '<button type="button" class="' + cls + '" ' + o.btn + '>' + inner + '</button>';
    return '<div class="' + cls + '">' + inner + '</div>';
  }
  function rows(list) { return '<div class="tn-rows">' + list.join('') + '</div>'; }
  /** Dòng điều hướng cấp một của hub. */
  function navRow(o) { o = o || {}; o.nav = true; var h = row(o); return h.replace('tn-row', 'tn-row tn-row--nav'); }

  /** Ô số liệu lớn. o: { to, icon, acc, label, value, hint } */
  function statTile(o) {
    var inner = '<div class="tn-nh">' + tile(o.icon, o.acc, 28, 16) + '<span>' + esc(o.label) + '</span></div><div class="tn-num tn-big">' + esc(o.value) + '</div><div class="tn-hint">' + esc(o.hint || '') + '</div>';
    return o.to ? '<a class="tn-card tn-nt" href="/v2' + o.to + '" data-go="' + esc(o.to) + '">' + inner + '</a>' : '<div class="tn-card tn-nt">' + inner + '</div>';
  }
  /** Lối tắt. o: { to, icon, acc, label } */
  function shortcut(o) {
    return '<a class="tn-card tn-sc" href="/v2' + o.to + '" data-go="' + esc(o.to) + '">' + tile(o.icon, o.acc, 40, 22) + '<span>' + esc(o.label) + '</span></a>';
  }
  /** Lưới thông số có icon. items: [{ icon, acc, label, value }] */
  function specGrid(items) {
    return '<div class="tn-spec">' + items.map(function (x) {
      return '<div class="tn-spec__it">' + tile(x.icon, x.acc, 28, 16) + '<span>' + esc(x.label) + '</span><b>' + esc(x.value) + '</b></div>';
    }).join('') + '</div>';
  }
  /** Chip. o: { on, x(bool: có dấu x), attrs } */
  function chip(label, o) {
    o = o || {};
    return '<button type="button" class="tn-chip' + (o.on ? ' is-on' : '') + '" ' + (o.attrs || '') + '>' + esc(label) + (o.hint ? '<small class="tn-chip__hint">' + esc(o.hint) + '</small>' : '') + (o.x ? ' ' + ICON.close(14) : '') + '</button>';
  }

  /* ---------- biểu đồ nhỏ (SVG nội tuyến) ---------- */
  /** Vòng tròn chia phần. o: { segs:[{key:'open'|'soon'|'rented'|'urgent', v, label}], center, centerLabel, aria } */
  function donut(o) {
    var C = 2 * Math.PI * 34, total = 0, shown = 0, off = 0, arcs = '';
    o.segs.forEach(function (s) { total += s.v; if (s.v > 0) shown++; });
    if (total <= 0) arcs = '<circle class="tn-arc tn-arc--track" cx="44" cy="44" r="34"/>';
    else o.segs.forEach(function (s) {
      if (s.v <= 0) return;
      var len = s.v / total * C, vis = Math.max(len - (shown > 1 ? 2 : 0), 0.5);
      arcs += '<circle class="tn-arc tn-arc--' + s.key + '" cx="44" cy="44" r="34" stroke-dasharray="' + vis.toFixed(2) + ' ' + (C - vis).toFixed(2) + '" stroke-dashoffset="' + (-off).toFixed(2) + '"/>';
      off += len;
    });
    return '<svg width="88" height="88" viewBox="0 0 88 88" role="img" aria-label="' + esc(o.aria || '') + '"><g transform="rotate(-90 44 44)">' + arcs + '</g>' +
      '<text x="44" y="46" text-anchor="middle" class="tn-dn">' + esc(o.center) + '</text><text x="44" y="60" text-anchor="middle" class="tn-axl">' + esc(o.centerLabel || '') + '</text></svg>';
  }
  function legend(segs) {
    return '<div class="tn-legend">' + segs.map(function (s) {
      return '<div class="tn-lg tn-s-' + s.key + '"><i class="tn-dot"></i>' + esc(s.label) + '<b>' + esc(s.v) + '</b></div>';
    }).join('') + '</div>';
  }
  /** Cột đứng. data: [{ label, value, cur, text (nhãn số, mặc định = value), err (tháng lỗi: cột nét đứt + nhãn "lỗi") }] (tối đa 7 cột) */
  function bars(data, aria) {
    var max = 0, out = '';
    data.forEach(function (d) { if (!d.err && d.value > max) max = d.value; });
    data.forEach(function (d, i) {
      var x = 14 + i * 40, h = (!d.err && max > 0 && d.value > 0) ? Math.max(6, Math.round(d.value / max * 56)) : 2, y = 70 - h;
      if (d.err) {
        out += '<rect class="tn-bar is-err" x="' + x + '" y="40" width="24" height="30" rx="5"/>' +
          '<text x="' + (x + 12) + '" y="36" text-anchor="middle" class="tn-axv">lỗi</text>';
      } else {
        out += '<rect class="tn-bar' + (d.cur ? ' is-cur' : '') + '" x="' + x + '" y="' + y + '" width="24" height="' + h + '" rx="5"/>' +
          (d.value > 0 ? '<text x="' + (x + 12) + '" y="' + (y - 4) + '" text-anchor="middle" class="tn-axv">' + esc(d.text != null ? d.text : d.value) + '</text>' : '');
      }
      out += '<text x="' + (x + 12) + '" y="86" text-anchor="middle" class="tn-axl">' + esc(d.label) + '</text>';
    });
    return '<svg class="tn-bars" viewBox="0 0 292 92" width="100%" role="img" aria-label="' + esc(aria || '') + '">' + out + '</svg>';
  }

  /* ---------- ảnh căn: ảnh thật nếu API trả, nếu không thì tranh minh hoạ mẫu 3 ---------- */
  function illus(seed) {
    var sx = 78 + hashStr(seed) % 14;
    return '<svg class="tn-pic" viewBox="0 0 124 112" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><rect class="tn-sky" width="124" height="112"/><circle class="tn-sun" cx="' + sx + '" cy="22" r="10"/>' +
      '<rect class="tn-b3" x="6" y="52" width="26" height="60"/><rect class="tn-b2" x="68" y="38" width="30" height="74"/><rect class="tn-b1" x="30" y="26" width="42" height="86" rx="2"/><rect class="tn-b3" x="96" y="60" width="24" height="52"/>' +
      '<g class="tn-wn"><rect x="37" y="34" width="8" height="8"/><rect x="51" y="34" width="8" height="8"/><rect x="37" y="50" width="8" height="8"/><rect x="51" y="50" width="8" height="8"/><rect x="37" y="66" width="8" height="8"/><rect x="51" y="66" width="8" height="8"/><rect x="75" y="46" width="7" height="7"/><rect x="86" y="46" width="7" height="7"/><rect x="75" y="62" width="7" height="7"/><rect x="86" y="62" width="7" height="7"/></g><rect class="tn-gr" y="102" width="124" height="10"/></svg>';
  }
  function accPair(seed) {
    var h = hashStr(seed);
    return '--a:var(--acc-' + ACCS[h % 6] + ');--b:var(--acc-' + ACCS[(h + 2 + (h >> 3) % 3) % 6] + ')';
  }
  /** Khối ảnh: cls 'tn-ph' (thẻ) hoặc 'tn-hero' (chi tiết). */
  function listingPhoto(l, cls, st, noBadge) {
    var first = (l.photo_urls || [])[0] || '', photos = Number(l.photo_count) || 0;
    return '<div class="' + cls + ' tn-s-' + st.key + '" style="' + accPair(l.id) + '">' + illus(l.id) +
      (first ? '<img src="' + esc(first) + '" alt="" loading="lazy" onerror="this.remove()">' : '') +
      (photos ? '<span class="tn-ph__pc">' + ICON.camera(11) + photos + '</span>' : '') +
      (noBadge ? '' : '<span class="tn-ph__stat">' + esc(st.label) + '</span>') + '</div>';
  }

  function listingGallery(l, cls, st, noBadge) {
    var photos = (l.photo_urls || []).filter(function (url) { return !!url; });
    if (!photos.length) return listingPhoto(l, cls + ' tn-gallery--empty', st, noBadge);
    var many = photos.length > 1;
    var imgs = photos.map(function (url, i) {
      return '<img src="' + esc(url) + '" alt="Ảnh ' + (i + 1) + '"' + (i ? ' loading="lazy"' : '') + ' onerror="this.remove()">';
    }).join('');
    return '<div class="' + cls + ' tn-gallery tn-s-' + st.key + (many ? '' : ' tn-gallery--single') + '" style="' + accPair(l.id) + '" data-gallery aria-label="Ảnh căn, ' + photos.length + ' ảnh">' +
      '<div class="tn-gallery__track">' + imgs + '</div>' +
      (many ? '<span class="tn-gallery__count" aria-live="polite">1/' + photos.length + '</span>' : '') +
      (noBadge ? '' : '<span class="tn-ph__stat">' + esc(st.label) + '</span>') + '</div>';
  }

  /* ---------- trạng thái và tiêu đề của căn ---------- */
  var STALE_DAYS = 7;   // = utils.FRESHNESS_WINDOW_DAYS ở máy chủ (GET /api/today trả cùng số này trong stale_listings.window_days)
  function cleanLabel(s) { return (!s || s === '—' || s === '-') ? '' : String(s); }
  /** Bỏ đúng cụm emoji đầu nhãn do API thêm để trình bày, còn chữ máy chủ gửi giữ nguyên. */
  function stripLeadingEmoji(s) {
    var label = cleanLabel(s);
    /* Emoji có thể là một cụm (cờ, skin tone, ZWJ) và có variation selector. Chỉ bỏ khi sau cụm có khoảng trắng. */
    return label.replace(/^(?:(?:\p{Emoji_Presentation}|\p{Extended_Pictographic}\uFE0F?|\p{Emoji}\uFE0F)(?:\p{Emoji_Modifier}|\uFE0F|\u20E3|\u200D(?:\p{Emoji_Presentation}|\p{Extended_Pictographic}\uFE0F?|\p{Emoji}\uFE0F))*)\s+/u, '');
  }
  function listingTitle(l) {
    var br = cleanLabel(l.bedroom_label);
    return cleanLabel(l.title) || [br, l.district].filter(Boolean).join(' ') || 'Chưa có tiêu đề';
  }
  /** Đưa trạng thái máy chủ về bốn nhóm của mẫu 3. Trả { key, label, quiet, days (số ngày chưa xác nhận) }.
   *  "Sắp trống" của mẫu 3 chưa có trạng thái tương ứng trong API (xem báo cáo): chưa dùng. */
  var STALE_STATUSES = ['draft', 'pending_info', 'submitted', 'uncertain'];   // = utils.PROFILE_ACTIVE_STATUSES: đúng tập mà số "Cần làm mới" ở trang chính đếm
  function listingStatus(l) {
    var code = l.status, conf = Number(l.confirmed_at || l.updated_at || l.created_at) || 0;
    var ageDays = conf ? (Date.now() / 1000 - conf) / 86400 : Infinity;   // so sánh chính xác như máy chủ (conf < now - 7 ngày), không làm tròn xuống
    var days = isFinite(ageDays) ? Math.floor(ageDays) : 0;
    if (STALE_STATUSES.indexOf(code) >= 0 && ageDays > STALE_DAYS) return { key: 'urgent', label: 'Cần cập nhật', quiet: false, days: days };
    if (code === 'rented') return { key: 'rented', label: 'Đã thuê', quiet: true, days: days };
    if (code === 'contracted') return { key: 'rented', label: 'Đã ký HĐ', quiet: true, days: days };
    if (code === 'expired') return { key: 'rented', label: 'Hết hạn', quiet: true, days: days };
    if (code === 'negotiating') return { key: 'soon', label: 'Đang thương lượng', quiet: false, days: days };
    if (code === 'deposited') return { key: 'soon', label: 'Đã cọc', quiet: false, days: days };
    if (code === 'uncertain') return { key: 'soon', label: 'Chưa xác nhận', quiet: false, days: days };   // máy chủ vẫn tính là còn trống (AVAILABLE_LISTING_STATUSES)
    if (code === 'draft' || code === 'pending_info') return { key: 'soon', label: 'Bổ sung', quiet: false, days: days };
    if (code === 'submitted' || code === 'active') return { key: 'open', label: code === 'active' ? 'Đang đăng' : 'Còn trống', quiet: false, days: days };
    return { key: 'soon', label: 'Chưa rõ', quiet: false, days: days };
  }

  /** Thẻ căn (danh sách). Nút hành động mang data-act = call | share | book; vùng trên là liên kết data-go tới chi tiết. */
  function listingCard(l) {
    var st = listingStatus(l), title = listingTitle(l), price = fmtPrice(l.price_vnd), id = encodeURIComponent(l.id);
    var photos = Number(l.photo_count) || 0, score = Math.round(Number(l.quality_score) || 0);
    var br = cleanLabel(l.bedroom_label), wc = l.bathrooms ? l.bathrooms + ' WC' : '', area = l.area_m2 ? l.area_m2 + ' m²' : '';
    var where = l.district && title.indexOf(l.district) < 0 ? l.district : '';
    var tags = [];
    if (!st.quiet) {
      if (photos < 3) tags.push(['warn', 'Cần thêm ảnh']);
      if (score < 50) tags.push(['warn', 'Tin còn thiếu']);
    }
    (l.highlights || []).forEach(function (x, i) { tags.push([i === 0 ? 'hl' : '', x]); });
    (l.amenities || []).forEach(function (x) { tags.push(['', x]); });
    var h = '<article class="tn-lc tn-s-' + st.key + (st.quiet ? ' is-dim' : '') + (st.key === 'urgent' ? ' is-urg' : '') + '" data-id="' + esc(l.id) + '" data-title="' + esc(title) + '">';
    h += '<a class="tn-lc__top" href="/v2/listings/' + esc(id) + '" data-go="/listings/' + esc(id) + '" aria-label="Mở chi tiết ' + esc(title) + '">' + listingPhoto(l, 'tn-ph', st);
    h += '<div class="tn-lc__info">' + (price ? '<div class="tn-price">' + esc(price) + ' <small>/tháng</small></div>' : '<div class="tn-price tn-price--none">Chưa có giá</div>') +
      '<h2>' + esc(title) + '</h2>';
    if (where) h += '<div class="tn-addr">' + ICON.pin(12) + '<span>' + esc(where) + '</span></div>';
    if (br || wc || area) {
      h += '<div class="tn-specs">' + (br ? '<span>' + ICON.bed(13) + esc(br) + '</span>' : '') + (wc ? '<span>' + ICON.bath(13) + esc(wc) + '</span>' : '') + (area ? '<span>' + ICON.area(13) + esc(area) + '</span>' : '') + '</div>';
    }
    h += '</div></a>';
    if (tags.length) {
      h += '<div class="tn-tags">' + tags.slice(0, 3).map(function (t) { return '<span class="tn-tg' + (t[0] ? ' tn-tg--' + t[0] : '') + '">' + esc(t[1]) + '</span>'; }).join('') +
        (tags.length > 3 ? '<span class="tn-tg" aria-label="Còn ' + (tags.length - 3) + ' mục">+' + (tags.length - 3) + '</span>' : '') + '</div>';
    }
    if (st.key === 'urgent') h += '<div class="tn-warnrow">' + ICON.alert(14) + 'Giá và tình trạng chưa xác nhận ' + st.days + ' ngày</div>';
    var foot, fIcon = 'calendar';
    if (st.key === 'urgent') { foot = 'Chưa xác nhận lại'; fIcon = 'refresh'; }
    else if (st.key === 'rented') foot = st.label;
    else if (st.key === 'soon') foot = (l.status === 'negotiating' || l.status === 'deposited') ? st.label : 'Tin chưa hoàn tất';
    else foot = 'Xác nhận ' + (ago(l.confirmed_at || l.updated_at) || 'gần đây');
    h += '<div class="tn-lc__fo"><button type="button" class="tn-av tn-av--btn" data-act="status" aria-label="Đổi trạng thái: ' + esc(st.label) + '. ' + esc(title) + '">' + ICON[fIcon](14) + '<b>' + esc(foot) + '</b>' + ICON.chevron(14) + '</button><div class="tn-acts">' +
      '<button type="button" class="tn-ibtn" data-act="call" aria-label="Gọi chủ nhà ' + esc(title) + '">' + ICON.phone(20) + '</button>' +
      '<button type="button" class="tn-ibtn" data-act="share" aria-label="Chia sẻ ' + esc(title) + '">' + ICON.nodes(20) + '</button>' +
      '<button type="button" class="tn-ibtn tn-ibtn--mute" data-act="book" aria-label="Đặt lịch xem ' + esc(title) + '">' + ICON.calendarPlus(20) + '</button></div></div></article>';
    return h;
  }

  /* ---------- khung xương cùng bố cục (trạng thái đang tải) ---------- */
  function sb(w, h, extra) { return '<div class="tn-skb" style="width:' + w + ';height:' + h + 'px;' + (extra || '') + '"></div>'; }
  function listingSkeleton(n) {
    var one = '<div class="tn-skc"><div class="tn-skc__top"><div class="tn-skc__ph tn-skb"></div><div class="tn-skc__ln">' + sb('55%', 22) + sb('85%', 16) + sb('65%', 14) + sb('75%', 12, 'margin-top:auto') + '</div></div><div class="tn-skc__fo"></div></div>';
    var out = ''; for (var i = 0; i < (n || 3); i++) out += one;
    return '<div class="tn-list" role="status" aria-label="Đang tải">' + out + '</div>';
  }

  /* ---------- trạng thái gọn trong một khối (trang chính): đang tải / rỗng / lỗi mạng / hết phiên ---------- */
  function note(iconName, text, retry) {
    return '<div class="tn-note">' + ICON[iconName](18) + '<span>' + text + '</span>' + (retry ? '<button type="button" data-retry>Thử lại</button>' : '') + '</div>';
  }
  /** Khối lỗi gọn trong thẻ: 401 -> hướng dẫn mở lại từ bot (không có Thử lại); 404 -> chưa có dữ liệu; còn lại -> Thử lại. */
  function blockError(e) {
    if (e && e.status === 401) return '<div class="tn-card" role="alert">' + note('lock', 'Phiên đã hết hạn. Đóng ứng dụng bằng nút X rồi mở lại từ bot @truenest_bot.') + '</div>';
    if (isTier(e)) return '<div class="tn-card" role="alert">' + note('lock', esc((e.data && e.data.error_vi) || 'Tính năng này cần gói cao hơn.') + ' <a href="/v2/profile/upgrade" data-go="/profile/upgrade" style="color:var(--c-accent)">Xem các gói ›</a>') + '</div>';
    if (e && e.status === 404) return '<div class="tn-card">' + note('alert', 'Chưa có dữ liệu') + '</div>';
    return '<div class="tn-card" role="alert">' + note('alert', 'Không tải được. Kiểm tra mạng rồi thử lại.', true) + '</div>';
  }


  /** Kiểu lỗi để so hai khối của cùng một màn: '401' (hết phiên), 'tier' (cần nâng gói), 'net' (mạng / máy chủ). */
  function failKind(e) { return e && e.status === 401 ? '401' : isTier(e) ? 'tier' : e && e.status === 404 ? '404' : 'net'; }
  /** Màn có hai khối tải riêng (firstEl trên, zoneEl dưới): khi CẢ HAI lỗi cùng kiểu thì chỉ khối trên hiện lỗi, vùng dưới (đầu mục + khối) ẩn.
   *  Lỗi khác kiểu thì mỗi khối giữ lỗi của mình. Thử lại ở khối trên tải lại cả khối dưới (khi nó đang lỗi). 401 không có nút thử lại.
   *  Trả { a(opts), b(opts), onRetry(fn) }: bọc opts của UI.load cho khối trên (a) và dưới (b). */
  function failLink(firstEl, zoneEl) {
    var f = { a: null, b: null }, reloadB = null;
    function sync() { zoneEl.style.display = f.a && f.b && failKind(f.a) === failKind(f.b) ? 'none' : ''; }
    firstEl.addEventListener('click', function (ev) { if (ev.target.closest('[data-retry]') && f.b && reloadB) reloadB(); }, true);
    function wrap(side, o) {
      var d = o.onData, er = o.onError;
      o.onData = function (x) { f[side] = null; sync(); if (d) d(x); };
      o.onError = function (e) { f[side] = e; sync(); if (er) er(e); };
      return o;
    }
    return { a: function (o) { return wrap('a', o); }, b: function (o) { return wrap('b', o); }, onRetry: function (fn) { reloadB = fn; } };
  }

  /* ===================================================================================================
   * Thành phần bổ sung cho các màn con (vòng 2): khung trang, dòng có nút riêng, khung xương, tiện ích nhỏ.
   * ================================================================================================= */
  /** Khung trang con: tiêu đề chỉ cho trình đọc màn hình (thanh đầu do Telegram vẽ), nội dung nằm trong .tn-page. */
  function tnPage(title, inner) { return '<div class="tn-page"><h1 class="sr-only">' + esc(title) + '</h1>' + inner + '</div>'; }
  /** Dòng đếm đầu danh sách: left là HTML (số liệu in đậm), right là HTML (nút). */
  function countLine(left, right) { return '<div class="tn-count"><span>' + left + '</span>' + (right || '') + '</div>'; }
  /** Nút mềm dẫn tới trang khác. */
  function softLink(path, icon, label) {
    return '<a class="tn-btn tn-btn--soft tn-btn--sm" href="/v2' + path + '" data-go="' + esc(path) + '">' + (icon ? ICON[icon](16) : '') + esc(label) + '</a>';
  }
  /** Dòng vừa dẫn tới trang chi tiết vừa có nút hành động riêng (không lồng nút trong liên kết). o như row() (cần to); act: HTML nút. */
  function rowAct(o, act) {
    return '<div class="tn-rowx">' + row(o) + (act || '') + '</div>';
  }
  /** Nút gọi dạng icon; bindCalls bắt [data-call]. */
  function callBtn(phone, name) {
    return phone ? '<button type="button" class="tn-ibtn" data-call="' + esc(phone) + '" aria-label="Gọi ' + esc(name || 'khách') + '">' + ICON.phone(20) + '</button>' : '';
  }
  /** Ô tròn có số thứ tự (bước hướng dẫn). */
  function numTile(n, acc) { return '<span class="tn-tile" style="--acc:var(--acc-' + (acc || 'blue') + ');--sz:30px;font-weight:700" aria-hidden="true">' + esc(n) + '</span>'; }
  /** Thanh tiến độ nhỏ 0..100. */
  function meter(pct, label) {
    var v = Math.max(0, Math.min(100, Math.round(Number(pct) || 0)));
    return '<span class="tn-meter" role="img" aria-label="' + esc(label || '') + ' ' + v + '%"><i style="width:' + v + '%"></i></span>';
  }
  /** epoch giây -> { t: "14:30", s: "15/11" } cho dòng có cột giờ. */
  function splitDT(sec) {
    var p = fmtDateTime(sec).split(' ');
    return { t: p[1] || '', s: p[0] || '' };
  }
  /** Danh sách khách đặt xem từ trang chia sẻ (GET /api/share-bookings): ảnh đại diện, tên, căn, ngày muốn xem, nút gọi [data-call]. */
  function bookingRows(items, opts) {
    opts = opts || {};
    if (!(items || []).length) return '';
    return rows(items.map(function (b) {
      var sub = [];
      if (!opts.hideListing && b.listing_title && b.listing_title !== '—') sub.push(b.listing_title);
      if (b.preferred_date) sub.push('muốn xem ' + b.preferred_date);
      if (b.created_at) sub.push('đặt ' + fmtDate(b.created_at));
      if (b.note) sub.push(b.note);
      return row({ avatar: b.name || 'Khách', label: b.name || 'Khách', sub: sub.join(' · '), pill: callBtn(b.phone, b.name) });
    }));
  }
  /** Cột lịch xem 7 ngày tới (thẻ có tiêu đề). list: viewings[] của GET /api/viewings. */
  var WD = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'];
  function weekBars(list) {
    var nowSec = Date.now() / 1000, keys = [], data = [], total = 0;
    for (var i = 0; i < 7; i++) {
      var sec = nowSec + i * 86400;
      keys.push(dayKey(sec));
      data.push({ label: i === 0 ? 'Nay' : WD[dayOfWeek(sec)], value: 0, cur: i === 0 });
    }
    (list || []).forEach(function (v) {
      var k = keys.indexOf(dayKey(Number(v.scheduled_at)));
      if (k >= 0) { data[k].value++; total++; }
    });
    var h = '<div class="tn-card tn-chart"><div class="tn-chart__hd"><b>Lịch xem 7 ngày tới</b><span class="tn-hint">' + total + ' buổi sắp tới</span></div>';
    if (!total) return h + note('calendar', 'Chưa có buổi xem nào trong 7 ngày tới.') + '</div>';
    return h + bars(data, 'Số buổi xem sắp tới mỗi ngày trong 7 ngày tới, tổng ' + total) + '</div>';
  }

  /* ---------- khung xương cùng bố cục cho các màn con ---------- */
  function skTiles(n) {
    var one = '<div class="tn-card tn-nt"><div class="tn-nh">' + sb('28px', 28, 'border-radius:9px') + sb('60%', 12) + '</div>' + sb('30%', 30) + sb('70%', 12) + '</div>', out = '';
    for (var i = 0; i < (n || 3); i++) out += one;
    return '<div class="tn-tiles' + (n === 2 ? ' tn-tiles--2' : '') + '">' + out + '</div>';
  }
  /** kind: 'av' (ảnh đại diện tròn), 'time' (cột giờ), 'tile' (ô icon). */
  function skRows(n, kind) {
    var out = '', lead = kind === 'time' ? sb('46px', 30) : kind === 'tile' ? sb('30px', 30, 'border-radius:9px') : sb('36px', 36, 'border-radius:50%');
    for (var i = 0; i < (n || 3); i++) out += '<div class="tn-row' + (kind === 'time' ? ' tn-row--time tn-row--plain' : kind === 'tile' ? '' : ' tn-row--av') + '">' + lead + '<span class="tn-row__lb">' + sb('50%', 14) + sb('72%', 12, 'margin-top:6px') + '</span></div>';
    return '<div class="tn-rows">' + out + '</div>';
  }
  function skCard(h) { return '<div class="tn-card tn-skcard">' + sb('45%', 16) + sb('85%', 12, 'margin-top:10px') + sb('100%', h || 60, 'margin-top:12px') + '</div>'; }
  /** Gói khung xương thành vùng trạng thái "đang tải" (đọc được bằng trình đọc màn hình). */
  function skWrap(inner) { return '<div role="status" aria-label="Đang tải">' + inner + '</div>'; }

  root.TrueNestUI = {
    esc: esc, isTier: isTier, tierPrompt: tierPrompt,
    fmtPrice: fmtPrice, fmtMoney: fmtMoney, fmtDateTime: fmtDateTime, fmtDate: fmtDate, fmtDay: fmtDay, ago: ago, dayKey: dayKey, dayOfWeek: dayOfWeek,
    ICON: ICON, haptic: haptic, toast: toast, sheet: sheet, callPhone: callPhone, bindCalls: bindCalls,
    skeleton: skeleton, load: load, watch: watch, reloadStale: reloadStale, msg: msg, errorState: errorState, emptyState: emptyState,
    accOf: accOf, avatar: avatar, tile: tile, pill: pill, sec: sec, secLink: secLink, row: row, navRow: navRow, rows: rows, statTile: statTile, shortcut: shortcut,
    specGrid: specGrid, chip: chip, donut: donut, legend: legend, bars: bars, illus: illus, accPair: accPair, listingPhoto: listingPhoto, listingGallery: listingGallery,
    cleanLabel: cleanLabel, stripLeadingEmoji: stripLeadingEmoji, listingTitle: listingTitle, listingStatus: listingStatus, listingCard: listingCard, STALE_DAYS: STALE_DAYS,
    sb: sb, listingSkeleton: listingSkeleton, note: note, blockError: blockError, failKind: failKind, failLink: failLink,
    tnPage: tnPage, countLine: countLine, softLink: softLink, rowAct: rowAct, callBtn: callBtn, numTile: numTile, meter: meter, splitDT: splitDT,
    bookingRows: bookingRows, weekBars: weekBars, skTiles: skTiles, skRows: skRows, skCard: skCard, skWrap: skWrap
  };
})(window);
