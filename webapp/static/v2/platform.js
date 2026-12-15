/* TrueNest v2 - lớp bọc nền tảng (tầng 3).
 * Đây là NƠI DUY NHẤT trong giao diện được đọc window.Telegram và location.
 * Mọi tính năng Telegram đi qua isVersionAtLeast và có đường lùi:
 *   - nút Quay lại / Chính / Phụ: nếu không có nút gốc, hàm trả false để lớp giao diện vẽ nút thay trong nội dung;
 *   - haptic, safe-area, đổi theme: ngoài Telegram thì không làm gì (hoặc dùng prefers-color-scheme).
 */
(function (root) {
  'use strict';
  var doc = root.document;
  var T_JS = (root.performance && root.performance.now) ? root.performance.now() : 0;   /* OPENPERF 14/12: luc platform.js chay (ms tu luc dieu huong) */
  /* V3 (23/11/2026): tien to duong dan doc tu <meta name="tn-base">; chi nhan /v2 hoac /v3, thieu hoac sai thi /v2 nhu cu. */
  var BASE = (function () {
    try {
      var m = doc.querySelector('meta[name="tn-base"]');
      var v = m ? String(m.getAttribute('content') || '') : '';
      return v === '/v3' ? v : '/v2';
    } catch (e) { return '/v2'; }
  })();

  function tg() { return (root.Telegram && root.Telegram.WebApp) || null; }
  /* "Trong Telegram" = có initData thật. Trình duyệt thường vẫn nạp telegram-web-app.js nên WebApp tồn tại nhưng rỗng. */
  function inTelegram() { var t = tg(); return !!(t && t.initData); }
  function since(v) {
    var t = tg();
    try { return !!(inTelegram() && t.isVersionAtLeast && t.isVersionAtLeast(v)); } catch (e) { return false; }
  }
  function safe(fn) { try { return fn(); } catch (e) { return undefined; } }

  /* Browser preferences are deliberately isolated here so UI code has no
   * storage dependency (and can run in the mini-app test driver). */
  function prefGet(key) { return safe(function () { return root.localStorage.getItem(key); }) || null; }
  function prefSet(key, value) {
    safe(function () { root.localStorage.setItem(key, value); });
    var c = cloud(key); if (c) safe(function () { c.setItem(key, String(value), function () {}); });
  }
  /* V3: tuy chon giao dien (khoa tn3.*) luu them o CloudStorage khi Telegram >= 6.9; localStorage luon la ban sao/du phong. */
  function cloud(key) {
    if (String(key).indexOf('tn3.') !== 0 || !since('6.9')) return null;
    var t = tg(); return (t && t.CloudStorage) || null;
  }
  /** Keo cac khoa tn3.* tu CloudStorage ve localStorage roi goi cb(); khong co CloudStorage thi goi cb() ngay. */
  function prefLoad(keys, cb) {
    var c = keys.length ? cloud(keys[0]) : null;
    if (!c) { safe(cb); return; }
    safe(function () {
      c.getItems(keys, function (err, vals) {
        if (!err && vals) keys.forEach(function (k) { if (vals[k]) safe(function () { root.localStorage.setItem(k, vals[k]); }); });
        safe(cb);
      });
    });
  }

  /* ---------- URL ---------- */
  var DEV_KEYS = ['demo', 'broker_id'];   // chỉ dùng khi máy chủ bật WEBAPP_DEV=1
  function qs() { try { return new URLSearchParams(root.location.search); } catch (e) { return new URLSearchParams(); } }
  function devSearch() {
    var q = qs(), out = new URLSearchParams();
    DEV_KEYS.forEach(function (k) { if (q.get(k)) out.set(k, q.get(k)); });
    var s = out.toString();
    return s ? '?' + s : '';
  }
  /** Read-only access to the current query string.  Router/pages never read
   * location directly; pass a name to get one value, or omit it for a copy. */
  function query(name) {
    var q = qs();
    if (typeof name === 'string') return q.get(name);
    var out = {};
    q.forEach(function (v, k) { if (!Object.prototype.hasOwnProperty.call(out, k)) out[k] = v; });
    return out;
  }
  function appSearch(p) {
    var q = new URLSearchParams(devSearch().slice(1));
    if (p === '/listings' && query('ids')) q.set('ids', query('ids'));
    if (p === '/viewings/new' || p === '/deals/new') {
      ['client_id', 'listing_id', 'client_label'].forEach(function (k) {
        if (query(k)) q.set(k, query(k));
      });
    }
    var s = q.toString();
    return s ? '?' + s : '';
  }
  /** Đường dẫn trong app, bỏ tiền tố /v2: "/v2/listings/5" -> "/listings/5"; "/v2/" -> "/". */
  function path() {
    var p = root.location.pathname || '/';
    if (p.indexOf(BASE) === 0) p = p.slice(BASE.length);
    if (!p || p.charAt(0) !== '/') p = '/' + p;
    if (p.length > 1 && p.charAt(p.length - 1) === '/') p = p.slice(0, -1);
    return p;
  }
  function href(p) { return BASE + (p === '/' ? '/' : p) + appSearch(p) + (root.location.hash || ''); }
  function histState() { var s = root.history.state; return s && typeof s.i === 'number' ? s : null; }
  function push(p, st) { root.history.pushState(st, '', href(p)); }
  function replace(p, st) { root.history.replaceState(st, '', href(p)); }
  /** Replace the current URL after merging route state into its query string. */
  function replaceQuery(p, values, st) {
    var q = qs();
    Object.keys(values || {}).forEach(function (key) {
      var value = values[key];
      if (value !== undefined && value !== null && value !== '') q.set(key, String(value));
    });
    var s = q.toString();
    root.history.replaceState(st, '', BASE + (p === '/' ? '/' : p) + (s ? '?' + s : '') + (root.location.hash || ''));
  }
  /** Xoá một tham số ở URL đang mở mà không thay đổi mục trong history.
   * Dùng cho bộ lọc tại chỗ: giữ demo/broker_id và các tham số khác, nhưng
   * trang làm mới hoặc PF.href() sau đó không còn kế thừa tham số đã xoá. */
  function clearQuery(name) {
    var q = qs(); q.delete(name);
    var s = q.toString();
    root.history.replaceState(root.history.state, '', BASE + path() + (s ? '?' + s : '') + (root.location.hash || ''));
  }
  function onPop(fn) { root.addEventListener('popstate', function (e) { fn(e.state); }); }
  function historyBack() { root.history.back(); }

  /** start_param chỉ dùng để CHỌN màn mở; quyền sở hữu luôn kiểm ở máy chủ. */
  function startParam() {
    var t = tg();
    var v = inTelegram() && t.initDataUnsafe && t.initDataUnsafe.start_param;
    return typeof v === 'string' ? v : '';
  }

  /* ---------- xác thực (api2.js dùng) ---------- */
  function authMode() {
    if (qs().get('demo') === '1') return 'demo';
    return inTelegram() ? 'telegram' : 'none';
  }
  function authParams() {
    var q = qs();
    if (q.get('demo') === '1') return { demo: '1', broker_id: q.get('broker_id') || '' };
    return null;
  }
  /* K3: ten bot cua moi truong nay, may chu ghi vao <meta name="tn-bot">; rong khi chua cau hinh. */
  function botUsername() {
    try {
      var meta = doc.querySelector('meta[name="tn-bot"]');
      return meta ? String(meta.getAttribute('content') || '').replace(/^@/, '') : '';
    } catch (e) { return ''; }
  }
  function initData() { var t = tg(); return inTelegram() ? t.initData : ''; }
  /* Ngon ngu giao dien khach: lua chon cua khach (Cai dat > Rieng tu > Ngon ngu) > ngon ngu Telegram > tieng Anh.
   * Chi 5 ngon ngu duoc ho tro; ma rong hoac ngoai 5 thi tieng Anh o MOI man (khach chot 16/11). */
  var LANGS = ['vi', 'en', 'ru', 'zh', 'ko'], LANG_PREF = 'renter_lang', LANG_AUTO = 'renter_lang_auto';
  function normLang(code) {
    var value = String(code || '').toLowerCase().split('-')[0].split('_')[0];
    return LANGS.indexOf(value) >= 0 ? value : '';
  }
  function telegramLanguage() {
    var t = tg(), user = inTelegram() && t.initDataUnsafe && t.initDataUnsafe.user;
    return user && typeof user.language_code === 'string' ? normLang(user.language_code) : '';
  }
  function chosenLanguage() { return normLang(prefGet(LANG_PREF)); }
  /* UXFIX 21/11: giua lua chon cua khach va ngon ngu Telegram la ngon ngu bot dang noi voi khach (me.server_lang), de app va bot cung mot ngon ngu. */
  function autoLanguage() { return normLang(prefGet(LANG_AUTO)); }
  function userLanguage() { return chosenLanguage() || autoLanguage() || telegramLanguage() || 'en'; }
  /* LANGFIX2: ghi ngon ngu bot lam "tu dong" khi trung ngon ngu dang dung, khong tai lai (lan sau khong hoi may chu nua). */
  function settleLanguage(code) {
    var value = normLang(code);
    if (value && !chosenLanguage() && !autoLanguage()) prefSet(LANG_AUTO, value);
  }
  /* RENTSPEED 09/12: inPlace = true thi chi ghi 'tu dong', khong tai lai (cong ngon ngu cua api2.js goi luc chua ve gi:
   * moi lenh sau do dung ngon ngu moi). Cac duong khac (man da ve) van tai lai nhu cu. */
  function adoptLanguage(code, inPlace) {
    var value = normLang(code);
    if (!value || chosenLanguage() || value === userLanguage()) return false;
    prefSet(LANG_AUTO, value);
    if (!inPlace) safe(function () { root.location.reload(); });
    return true;
  }
  /* Doi ngon ngu: luu lua chon roi tai lai trang de moi man (ke ca man dang giu trong bo nho) doc lai chu. */
  function setLanguage(code) {
    var value = normLang(code);
    if (!value) return false;
    prefSet(LANG_PREF, value);
    safe(function () { root.location.reload(); });
    return true;
  }
  /* BROKER-EN 03/12: tai lai trang khi moi gioi doi ngon ngu app (tn3.lang) - chi lop boc nay dung location. */
  function reloadPage() { safe(function () { root.location.reload(); }); }

  /* ---------- theme + vùng an toàn ---------- */
  /* Telegram nhận mã hex cho màu thanh đầu/nền/thanh đáy; lấy màu nền cố định của scheme hiện tại từ token. */
  function applyTheme() {
    var t = tg(), el = doc.documentElement, scheme;
    if (root.TrueNestEarly && root.TrueNestEarly.scheme) {
      scheme = root.TrueNestEarly.scheme();   /* platform-early.js: cung mot ham da dat data-scheme luc man cho */
    } else if (inTelegram()) {
      scheme = t.colorScheme === 'light' ? 'light' : 'dark';
    } else {
      scheme = (root.matchMedia && root.matchMedia('(prefers-color-scheme: light)').matches) ? 'light' : 'dark';
    }
    el.setAttribute('data-scheme', scheme);
    if (!inTelegram()) return;
    var bg = root.getComputedStyle(el).getPropertyValue('--c-bg').trim();
    if (since('6.1')) {
      safe(function () { t.setHeaderColor(bg); });
      safe(function () { t.setBackgroundColor(bg); });
    }
    if (since('7.10')) safe(function () { t.setBottomBarColor(bg); });
  }
  /* HEADBRAND2 13/12 (Khanh chon): app KHONG toan man hinh trong Telegram (may tinh, hoac chi expand) -> Telegram tu ve thanh dau co ten bot,
     dai cua app hien thang ten trang, bo logo. fsPending: da goi requestFullscreen, chua co fullscreenChanged/Failed -> chua coi la cua so (tranh nhay). */
  var fsPending = false;
  function isWindowed() { return inTelegram() && !tg().isFullscreen && !fsPending; }
  function applyViewport() {
    var t = tg();
    doc.documentElement.classList.toggle('tg-windowed', isWindowed());
    if (!inTelegram()) return;
    var h = t.viewportStableHeight || t.viewportHeight;
    if (h) doc.documentElement.style.setProperty('--tg-viewport-stable-height', h + 'px');
  }
  var safeAreaListeners = [];
  function onSafeAreaChange(fn) {
    if (typeof fn === 'function') safeAreaListeners.push(fn);
  }
  function applySafeAreas() {
    var t = tg(), el = doc.documentElement;
    if (!inTelegram()) return;
    function set(prefix, inset) {
      ['top', 'right', 'bottom', 'left'].forEach(function (side) {
        var value = inset && inset[side];
        if (typeof value === 'number') el.style.setProperty(prefix + side, value + 'px');
      });
    }
    set('--tg-safe-area-inset-', t.safeAreaInset);
    set('--tg-content-safe-area-inset-', t.contentSafeAreaInset);
    safeAreaListeners.slice().forEach(function (fn) { safe(fn); });
  }

  /* ---------- nút gốc ---------- */
  var cur = { back: null, main: null, secondary: null, settings: null };
  var nativeBack = false;

  function setBack(handler) {
    var t = tg(), b = t && t.BackButton;
    if (b && cur.back) safe(function () { b.offClick(cur.back); });
    cur.back = handler || null;
    if (!since('6.1') || !b) { nativeBack = false; return false; }
    if (handler) { safe(function () { b.onClick(handler); b.show(); }); nativeBack = true; }
    else { safe(function () { b.hide(); }); nativeBack = true; }
    return true;
  }
  function hasNativeBack() { return since('6.1') && !!(tg() && tg().BackButton); }

  function hideButton(kind) {
    var t = tg(); if (!t) return false;
    var need = kind === 'main' ? '6.0' : '7.10';
    var btn = kind === 'main' ? t.MainButton : t.SecondaryButton;
    if (!since(need) || !btn) return false;
    if (cur[kind]) safe(function () { btn.offClick(cur[kind]); });
    cur[kind] = null;
    safe(function () { btn.hideProgress(); });
    safe(function () { btn.hide(); });
    return true;
  }
  /** spec = { main: {text,onClick,disabled,loading}, secondary: {...} } (mỗi khoá có thể thiếu = ẩn nút).
   *  Trả { main: bool, secondary: bool }: true = đã dùng nút gốc, false = giao diện phải vẽ nút thay trong nội dung. */
  function setButtons(spec) {
    hideButton('main');
    hideButton('secondary');
    return { main: false, secondary: false };
  }
  /** SettingsButton (7.0): một nút, dẫn tới Cài đặt, khớp với router và dòng Cài đặt trong nội dung. */
  function setSettings(handler) {
    var t = tg(), b = t && t.SettingsButton;
    if (!since('7.0') || !b) return false;
    if (cur.settings) safe(function () { b.offClick(cur.settings); });
    cur.settings = handler;
    safe(function () { b.onClick(handler); b.show(); });
    return true;
  }

  /* ---------- rung: gom về một chỗ, ngoài Telegram không làm gì ---------- */
  function hf() { var t = tg(); return since('6.1') && t.HapticFeedback ? t.HapticFeedback : null; }
  var haptic = {
    select: function () { var h = hf(); if (h) safe(function () { h.selectionChanged(); }); },
    tap: function () { var h = hf(); if (h) safe(function () { h.impactOccurred('light'); }); },
    success: function () { var h = hf(); if (h) safe(function () { h.notificationOccurred('success'); }); },
    error: function () { var h = hf(); if (h) safe(function () { h.notificationOccurred('error'); }); }
  };

  /* ---------- chống thao tác nhầm ---------- */
  function lockSwipe() {}
  function setClosingConfirm(on) {
    var t = tg();
    if (!since('6.2')) return;
    safe(function () { on ? t.enableClosingConfirmation() : t.disableClosingConfirmation(); });
  }
  function confirm(message, cb) {
    var t = tg();
    if (since('6.2') && t.showConfirm) safe(function () { t.showConfirm(message, function (ok) { cb(!!ok); }); });
    else cb(root.confirm(message));
  }
  /** Hỏi một câu có 2–3 lựa chọn bằng showPopup (Bot API 6.2). Trả false khi không có popup
   *  để giao diện tự hiện câu hỏi trong nội dung. cb(id) — id null khi người dùng đóng hộp. */
  function choose(message, options, cb) {
    var t = tg();
    if (!(since('6.2') && t && t.showPopup)) return false;
    var buttons = options.map(function (o) { return { id: String(o.id), type: o.destructive ? 'destructive' : 'default', text: o.text }; });
    buttons.push({ type: 'cancel' });
    safe(function () { t.showPopup({ message: message, buttons: buttons }, function (id) { cb(id || null); }); });
    return true;
  }
  function canRequestContact() { var t = tg(); return since('6.9') && !!(t && t.requestContact); }
  function requestContact(cb) {
    var t = tg();
    if (!canRequestContact()) return false;
    safe(function () { t.requestContact(function (ok) { if (cb) cb(ok !== false); }); });
    return true;
  }

  /* ---------- liên kết / đóng ---------- */
  function close() { var t = tg(); if (inTelegram()) safe(function () { t.close(); }); }
  /** Hộp chọn chat của Telegram (t.me/share/url). Cần Bot API 6.1 (isVersionAtLeast) và openTelegramLink; thiếu thì trả false để giao diện chỉ còn Sao chép. */
  function canShareText() { var t = tg(); return since('6.1') && !!(t && t.openTelegramLink); }
  function openTelegramShare(url, text) {
    var t = tg();
    if (canShareText()) {
      /* url là tham số bắt buộc của t.me/share/url; gửi chữ thuần thì dùng một khoảng trắng. */
      safe(function () { t.openTelegramLink('https://t.me/share/url?url=' + encodeURIComponent(url || ' ') + '&text=' + encodeURIComponent(text || '')); });
      return true;
    }
    return false;
  }
  /* RENTMAP 08/12: LocationManager chỉ từ Bot API 8.0; máy cũ: canLocate() = false, giao diện ẩn nút. */
  function canLocate() { var t = tg(); return since('8.0') && !!(t && t.LocationManager); }
  function getLocation(cb) {
    var done = false;
    function finish(error, point) { if (!done) { done = true; cb(error, point); } }
    try {
      var lm = tg().LocationManager;
      lm.init(function () {
        lm.getLocation(function (loc) {
          if (loc && typeof loc.latitude === 'number') finish(null, { lat: loc.latitude, lon: loc.longitude });
          else finish(new Error('denied'));
        });
      });
    } catch (e) { finish(e); }
  }
  /* B14 is additive: a no-op/legacy shareMessage stub must stay on the old path. */
  function canSharePrepared() { var t = tg(); return since('8.0') && !!(t && t.shareMessage && t.shareMessage.length >= 1); }
  function sharePrepared(id, cb) {
    var t = tg();
    if (!canSharePrepared() || !id) return false;
    safe(function () { t.shareMessage(id, function (ok) { if (cb) cb(ok === true); }); });
    return true;
  }
  /** Sao chép chữ vào bộ nhớ tạm. Trả Promise<boolean>: true = đã chép; false = thiết bị không cho (giao diện nói "nhấn giữ để sao chép"). */
  function copyText(text) {
    return new Promise(function (resolve) {
      var value = String(text == null ? '' : text);
      function legacy() {
        try {
          var ta = doc.createElement('textarea');
          ta.value = value; ta.setAttribute('readonly', '');
          ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
          doc.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, ta.value.length);
          var ok = !!(doc.execCommand && doc.execCommand('copy'));
          doc.body.removeChild(ta); resolve(ok);
        } catch (e) { resolve(false); }
      }
      var nav = root.navigator;
      if (nav && nav.clipboard && nav.clipboard.writeText) nav.clipboard.writeText(value).then(function () { resolve(true); }, legacy);
      else legacy();
    });
  }
  /** FBSHARE 11/12: chép NGAY, đồng bộ (execCommand), trả true/false liền. Dùng trước khi mở bảng chia sẻ của máy: bảng
   *  che trang nên clipboard.writeText (bất đồng bộ) bị từ chối vì trang mất tiêu điểm, và đường dự phòng chạy sau cũng hỏng. */
  function copyTextNow(text) {
    try {
      var ta = doc.createElement('textarea');
      ta.value = String(text == null ? '' : text); ta.setAttribute('readonly', '');
      ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
      doc.body.appendChild(ta); ta.focus(); ta.select(); ta.setSelectionRange(0, ta.value.length);
      var ok = !!(doc.execCommand && doc.execCommand('copy'));
      doc.body.removeChild(ta);
      return ok;
    } catch (e) { return false; }
  }
  /** COPYLINK2 07/12: chép chữ CHỈ CÓ SAU một lời gọi máy chủ (vd link /s/). PHẢI gọi đồng bộ ngay trong hàm xử lý chạm.
   * WebKit (iOS) chỉ cho ghi bộ nhớ tạm khi lệnh ghi bắt đầu trong lúc chạm; chép trong .then(...) của lời gọi mạng thì
   * writeText lẫn execCommand đều bị từ chối. Nên: mở navigator.clipboard.write([ClipboardItem(promise)]) ngay lúc chạm
   * (trình duyệt chờ promise rồi mới ghi), hỏng thì lùi về copyText sau khi có chữ (Chromium còn 5 giây sau chạm).
   * source: Promise<string> (hoặc chuỗi). Trả Promise<{ ok, text }>; source lỗi thì Promise bị từ chối với chính lỗi đó. */
  function copyLater(source) {
    var textP = Promise.resolve(source).then(function (t) { return String(t == null ? '' : t); });
    var nav = root.navigator, CI = root.ClipboardItem, wrote = null;
    if (nav && nav.clipboard && nav.clipboard.write && CI && root.Blob) {
      try {
        var blobP = textP.then(function (t) { return new root.Blob([t], { type: 'text/plain' }); });
        blobP.catch(function () { /* lỗi nguồn trả qua textP */ });
        wrote = nav.clipboard.write([new CI({ 'text/plain': blobP })]).then(function () { return true; }, function () { return false; });
      } catch (e) { wrote = null; }
    }
    return textP.then(function (t) {
      return Promise.resolve(wrote).then(function (ok) { return ok ? true : copyText(t); })
        .then(function (ok) { return { ok: !!ok, text: t }; });
    });
  }
  /** Mở liên kết t.me (vd deep link bot ?start=photos_<mã căn>). Trong Telegram: openTelegramLink (Bot API 6.1) rồi openLink; ngoài Telegram: tab mới. */
  function openTelegramLink(url) {
    var t = tg(); if (!url) return false;
    if (inTelegram() && t.openTelegramLink && since('6.1')) { safe(function () { t.openTelegramLink(url); }); return true; }
    if (inTelegram() && t.openLink) { safe(function () { t.openLink(url); }); return true; }
    root.open(url, '_blank', 'noopener');
    return true;
  }
  /** SECSCREEN 15/12: mở màn «Sửa hồ sơ» của Telegram (tg://settings/edit) để môi giới bật Chatbot. Trong Telegram: openTelegramLink
   *  (Bot API 6.1) rồi openLink; ngoài Telegram hoặc máy cũ: trả false để màn hiện chỉ dẫn bằng chữ (không có đường mở). */
  function openTelegramSettings() {
    var t = tg(), url = 'tg://settings/edit';
    if (inTelegram() && t.openTelegramLink && since('6.1')) { safe(function () { t.openTelegramLink(url); }); return true; }
    if (inTelegram() && t.openLink) { safe(function () { t.openLink(url); }); return true; }
    return false;
  }
  function openTel(phone) {
    var p = String(phone || '').replace(/[^\d+]/g, '');
    if (!p) return false;
    root.location.href = 'tel:' + p;
    return true;
  }

  /** Đường dẫn tương đối (vd "/s/abc") -> địa chỉ đầy đủ, để sao chép / mở trong trình duyệt. */
  function absUrl(p) { try { return new URL(p, root.location.href).href; } catch (e) { return p; } }
  /** LINKQR (Khanh 28/11): đang chạy trên máy tính? Trong Telegram: platform tdesktop/macos/weba/webk/web/unigram;
   *  ngoài Telegram: màn rộng (≥ 900px) với chuột. Dùng để chỉ hiện mã QR (quét bằng điện thoại) trên máy tính. */
  var DESKTOP_PLATFORMS = { tdesktop: 1, macos: 1, weba: 1, webk: 1, web: 1, unigram: 1 };
  function isDesktop() {
    var t = tg();
    if (inTelegram()) return !!DESKTOP_PLATFORMS[String(t.platform || '').toLowerCase()];
    return !!(root.matchMedia && root.matchMedia('(min-width: 900px) and (pointer: fine)').matches);
  }
  /* khung man lon moi gioi tu 744px (iPad doc, Khanh duyet 07/12); 744-899 menu o thanh day */
  var wideQuery = root.matchMedia ? root.matchMedia('(min-width: 744px)') : null;
  function isWide() { return !!(wideQuery && wideQuery.matches); }
  /* DESKWIN 10/12 (Khanh): máy tính/web không còn tự phóng toàn màn hình, cửa sổ kéo cỡ tùy ý, nên "sắp rộng" không còn
     là giả định theo máy: chỉ rộng khi khung thật >= 744px. Khung đổi qua mốc 744 thì onWideChange (matchMedia change) báo. */
  function willGoWide() { return isWide(); }
  function onWideChange(cb) {
    if (!wideQuery || typeof cb !== 'function') return;
    if (wideQuery.addEventListener) wideQuery.addEventListener('change', cb);
    else if (wideQuery.addListener) wideQuery.addListener(cb);
  }
  function openLink(p) {
    var u = absUrl(p), t = tg();
    if (inTelegram() && t.openLink) { safe(function () { t.openLink(u); }); return; }
    root.open(u, '_blank', 'noopener');
  }

  /** NAMEBAR 11/12: tải một tệp (ảnh có dải tên) về máy. Telegram 8.0+: Telegram.WebApp.downloadFile (Telegram tự hỏi
   *  người dùng); Telegram cũ: openLink (mở trình duyệt, nhấn giữ để lưu); ngoài Telegram: thẻ <a download>.
   *  cb(ok): true khi đã giao cho máy tải, false khi người dùng từ chối hoặc lỗi. */
  function downloadFile(p, name, cb) {
    var u = absUrl(p), t = tg(), done = typeof cb === 'function' ? cb : function () {};
    if (inTelegram()) {
      if (since('8.0') && t.downloadFile) {
        try { t.downloadFile({ url: u, file_name: name || 'truenest.jpg' }, function (accepted) { done(!!accepted); }); }
        catch (e) { done(false); }
        return;
      }
      openLink(u); done(true); return;
    }
    try {
      var a = doc.createElement('a');
      a.href = u; a.download = name || ''; a.rel = 'noopener'; a.style.display = 'none';
      doc.body.appendChild(a); a.click(); doc.body.removeChild(a); done(true);
    } catch (e2) { openLink(u); done(true); }
  }

  /** FBSHARE 11/12: bảng chia sẻ của máy (Web Share API cấp 2) kèm tệp ảnh. canShareFiles(files) = máy nhận đúng các tệp
   *  này (navigator.canShare); không có API (WebView Android của Telegram, Telegram Desktop) thì false để giao diện lùi về
   *  chép chữ + tải ảnh. shareFiles phải gọi ngay trong lúc chạm (tệp đã tải sẵn). cb(result): 'shared' | 'cancel' | 'notallowed' (hết lượt chạm) | 'error'. */
  /** Máy có Web Share kèm tệp không (chưa cần tệp): để giao diện quyết định có tải ảnh hay không. */
  function canShareFilesApi() {
    var nav = root.navigator;
    return !!(nav && typeof nav.share === 'function' && typeof nav.canShare === 'function' && typeof root.File === 'function');
  }
  function canShareFiles(files) {
    var nav = root.navigator;
    if (!files || !files.length || !nav || typeof nav.share !== 'function' || typeof nav.canShare !== 'function') return false;
    try { return !!nav.canShare({ files: files }); } catch (e) { return false; }
  }
  function shareFiles(files, text, cb) {
    var done = typeof cb === 'function' ? cb : function () {};
    if (!canShareFiles(files)) { done('error'); return false; }
    var data = { files: files };
    if (text) data.text = text;
    try {
      root.navigator.share(data).then(function () { done('shared'); }, function (e) { done(e && e.name === 'AbortError' ? 'cancel' : e && e.name === 'NotAllowedError' ? 'notallowed' : 'error'); });
    } catch (e2) { done('error'); }
    return true;
  }

  /** FEEBLOCK: go to another screen of this same app INSIDE the webview (openLink opens the outside browser, which has no
   *  initData). Same origin only; returns false (does nothing) for any other address. Telegram keeps initData in
   *  sessionStorage, so the next page still signs in. */
  function navigateSameOrigin(p) {
    try {
      var u = new URL(p, root.location.href);
      if (u.origin !== root.location.origin) return false;
      root.location.assign(u.href);
      return true;
    } catch (e) { return false; }
  }

  /* DESKWIN 10/12 (Khanh): toàn màn hình chỉ trên điện thoại (ios/android/android_x); máy tính/web (tdesktop, macos, weba,
     webk, web, unigram, unknown...) chỉ expand() để cửa sổ kéo cỡ được. */
  var MOBILE_PLATFORMS = { ios: 1, android: 1, android_x: 1 };
  function wantsFullscreen() {
    var t = tg();
    return since('8.0') && !!MOBILE_PLATFORMS[String(t.platform || '').toLowerCase()];
  }


  /* OPENPERF 14/12: cac moc do thoi gian mo app de api2.js gui ve may chu (mot dong log). Chi so va chuoi ngan, khong du lieu ca nhan.
   * tgsrc: cache (transferSize 0 nhung co noi dung), net (transferSize > 0), opaque (khac goc va khong co Timing-Allow-Origin:
   * trinh duyet giau transferSize nen khong biet; tgd = thoi gian tai de doan). */
  function openPerf() {
    var out = {}, pf = root.performance;
    if (!pf || !pf.getEntriesByType) return out;
    function ms(v) { v = Number(v); return isFinite(v) && v >= 0 ? Math.round(v) : null; }
    safe(function () {
      var nav = pf.getEntriesByType('navigation')[0];
      if (nav) out.html = ms(nav.responseEnd);
    });
    safe(function () {
      var list = pf.getEntriesByType('resource'), cached = 0;
      out.res = list.length;
      list.forEach(function (e) { if (e.transferSize === 0 && e.decodedBodySize > 0) cached += 1; });
      out.cached = cached;
      for (var i = 0; i < list.length; i += 1) {
        if (String(list[i].name).indexOf('telegram-web-app.js') < 0) continue;
        var e = list[i];
        out.tg = ms(e.responseEnd); out.tgd = ms(e.duration);
        out.tgsrc = e.transferSize > 0 ? 'net' : (e.decodedBodySize > 0 ? 'cache' : 'opaque');
        break;
      }
    });
    out.js = ms(T_JS);
    var t = tg();
    if (inTelegram()) {
      out.plat = String(t.platform || 'unknown').toLowerCase().replace(/[^a-z0-9_]/g, '').slice(0, 16) || 'unknown';
      out.ver = String(t.version || '').replace(/[^0-9.]/g, '').slice(0, 8);
    } else { out.plat = 'web'; out.ver = ''; }
    return out;
  }

  var started = false;
  function init() {
    if (started) return; started = true;
    var t = tg();
    if (inTelegram()) {
      /* Telegram vẫn cho thu nhỏ bằng cách kéo thanh tiêu đề; ứng dụng không can thiệp cử chỉ đó. */
      if (since('7.7')) safe(function () { t.disableVerticalSwipes(); });
      safe(function () { t.ready(); });
      if (wantsFullscreen()) { fsPending = true; safe(function () { t.requestFullscreen(); }); }
      else safe(function () { t.expand(); });
      if (t.onEvent) {
        safe(function () { t.onEvent('themeChanged', applyTheme); });
        safe(function () { t.onEvent('viewportChanged', applyViewport); });
        safe(function () { t.onEvent('fullscreenChanged', function () { fsPending = false; applyViewport(); }); });
        safe(function () { t.onEvent('fullscreenChanged', applySafeAreas); });
        safe(function () { t.onEvent('safeAreaChanged', applySafeAreas); });
        safe(function () { t.onEvent('contentSafeAreaChanged', applySafeAreas); });
        safe(function () { t.onEvent('fullscreenFailed', function () { fsPending = false; applyViewport(); t.expand(); }); });
      }
    } else if (root.matchMedia) {
      var mq = root.matchMedia('(prefers-color-scheme: light)');
      var fn = function () { applyTheme(); };
      if (mq.addEventListener) mq.addEventListener('change', fn); else if (mq.addListener) mq.addListener(fn);
    }
    doc.documentElement.classList.toggle('in-telegram', inTelegram());
    applyTheme(); applyViewport(); applySafeAreas();
  }

  root.TrueNestPlatform = {
    init: init, openPerf: openPerf, inTelegram: inTelegram, isWindowed: isWindowed, since: since,
    path: path, query: query, href: href, push: push, replace: replace, replaceQuery: replaceQuery, clearQuery: clearQuery, histState: histState, onPop: onPop, historyBack: historyBack,
    startParam: startParam, botUsername: botUsername, authMode: authMode, authParams: authParams, initData: initData, userLanguage: userLanguage, chosenLanguage: chosenLanguage, autoLanguage: autoLanguage, settleLanguage: settleLanguage, setLanguage: setLanguage, adoptLanguage: adoptLanguage, languages: LANGS,
    prefGet: prefGet, prefSet: prefSet, prefLoad: prefLoad, reloadPage: reloadPage,
    applyTheme: applyTheme, onSafeAreaChange: onSafeAreaChange,
    setBack: setBack, hasNativeBack: hasNativeBack, setButtons: setButtons, setSettings: setSettings,
    haptic: haptic, lockSwipe: lockSwipe, setClosingConfirm: setClosingConfirm, confirm: confirm, choose: choose,
    canRequestContact: canRequestContact, requestContact: requestContact,
    close: close, absUrl: absUrl, openLink: openLink, downloadFile: downloadFile, canShareFilesApi: canShareFilesApi, canShareFiles: canShareFiles, shareFiles: shareFiles, navigateSameOrigin: navigateSameOrigin, isDesktop: isDesktop, isWide: isWide, willGoWide: willGoWide, onWideChange: onWideChange, canShareText: canShareText, openTelegramShare: openTelegramShare, canSharePrepared: canSharePrepared, canLocate: canLocate, getLocation: getLocation, sharePrepared: sharePrepared, copyText: copyText, copyTextNow: copyTextNow, copyLater: copyLater, openTelegramLink: openTelegramLink, openBotLink: openTelegramLink, openTelegramSettings: openTelegramSettings, openTel: openTel
  };
})(window);
