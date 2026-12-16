/* TrueNest v3 N4: lớp form dùng chung cho các trang form v3 (khách, lịch xem, hoa hồng, hồ sơ, mẫu tin nhắn).
 * Không viết lại luật nhập liệu: dựng trên bộ form v2 (forms.js) vì Khanh quyết 23/11 giữ y dữ liệu và luật v2;
 * luật tiền (moneyParse / moneyCommit / moneyFormatInput) vẫn là của v2 và chạy bên trong khung form đó.
 * Phần thêm của v3: khung trang `v3-page`, dòng "Có thay đổi chưa lưu" cho form sửa, liên kết đi qua PF.href,
 * và các hàm dùng chung giữa các trang form (hằng, danh mục, kiểm khách/căn điền sẵn).
 * Không gán đè đối tượng dùng chung của v2; không gọi mạng ngoài TrueNestAPI; màu chỉ qua token (v3.css). */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, PF = window.TrueNestPlatform, F = window.TrueNestForms, U3 = window.TrueNestUI3;
  var DIRTY_LINE = 'Có thay đổi chưa lưu. Đóng app sẽ hỏi lại.';

  /* ---------------------------------------------------------------- hằng và danh mục */
  var DISTRICTS = (function () {   // meta tn-districts do máy chủ đặt; [] khi vắng
    try {
      var meta = window.document.querySelector('meta[name="tn-districts"]');
      var list = meta ? JSON.parse(meta.getAttribute('content') || '[]') : [];
      return Array.isArray(list) ? list : [];
    } catch (e) { return []; }
  })();
  var CLIENT_BEDS = [['studio', 'Studio'], ['1', '1PN'], ['2', '2PN'], ['3', '3PN'], ['4+', '4PN+']].map(function (x) { return [x[0], x[0] === '4+' && window.TrueNestUI.T ? window.TrueNestUI.T('{n}PN+', { n: 4 }) : (window.TrueNestUI.bed || String)(x[1])]; });   /* BROKER-EN 4b: «4PN+» -> en «4+ beds» */
  var LISTING_CODES = window.TrueNestListingCodes || {};
  var listingCodesRequest = null;
  var AREA_OPTIONS = { districts: DISTRICTS, wards: [] };
  var areaOptionsRequest = null;

  function loadListingCodes() {
    if (Object.keys(LISTING_CODES).length) return Promise.resolve(LISTING_CODES);
    if (!listingCodesRequest) listingCodesRequest = API.listingCodes().then(function (fields) {
      LISTING_CODES = fields || {}; window.TrueNestListingCodes = LISTING_CODES; return LISTING_CODES;
    }, function (e) { listingCodesRequest = null; throw e; });
    return listingCodesRequest;
  }
  function loadAreaOptions() {
    if (AREA_OPTIONS.wards.length) return Promise.resolve(AREA_OPTIONS);
    if (!areaOptionsRequest) areaOptionsRequest = API.areaOptions().then(function (data) {
      AREA_OPTIONS = data && Array.isArray(data.wards) ? data : { districts: DISTRICTS, wards: [] };
      return AREA_OPTIONS;
    }, function (e) { areaOptionsRequest = null; throw e; });
    return areaOptionsRequest;
  }
  /** Danh mục phường/xã: lỗi mạng không làm hỏng form (chỉ mất gợi ý); 401 thì báo hết phiên qua onReady.session. */
  function loadAreaOptionsForForm(onReady) {
    return loadAreaOptions().catch(function (e) {
      if (e && e.status === 401) return Promise.reject(e);
      AREA_OPTIONS = { districts: DISTRICTS, wards: [] };
      return AREA_OPTIONS;
    }).then(function (data) {
      if (onReady) { try { onReady(data); } catch (e) { /* danh mục không được làm hỏng form */ } }
      return data;
    }).catch(function (e) {
      if (e && e.status === 401 && onReady && onReady.session) onReady.session(e);
      return null;
    });
  }
  function codeOptions(field) {
    var table = LISTING_CODES[field] || {};
    return Object.keys(table).map(function (code) { return [code, (table[code] && table[code].vi) || code]; });
  }
  var ANY_AREA = '__any_area';   // AREACHIPS2: giá trị chip loại trừ «Khu nào cũng được»; không bao giờ gửi lên máy chủ
  function districtOpts(extra) {
    var l = DISTRICTS.slice(); if (extra && l.indexOf(extra) < 0) l.push(extra);
    return l.map(function (d) { return [d, d]; });
  }
  function wardOpts(values) {
    var district = values && values.district;
    /* AREACHIPS 16/12: form Sua khach chon nhieu quan (accepted_areas): phuong chi hien khi dung 1 quan; nhieu quan thi khong co phuong (khop cach bot: khu danh sach thi district/ward rong). */
    if (!district && values && Array.isArray(values.accepted_areas) && values.accepted_areas.length) {
      /* AREACHIPS2: «Khu nào cũng được» (ANY_AREA) = không giới hạn quận, cũng không có phường. */
      if (values.accepted_areas.length > 1 || values.accepted_areas[0] === ANY_AREA) return [];
      district = values.accepted_areas[0];
    }
    return AREA_OPTIONS.wards.filter(function (w) { return !district || (w.districts || []).indexOf(district) >= 0; })
      .map(function (w) { return [w.name, w.label || w.name]; });
  }

  /* ---------------------------------------------------------------- tiện ích giá trị */
  function today() { return UI.dayKey(Date.now() / 1000); }   // ngày theo giờ Việt Nam
  function s(v) { return v == null ? '' : String(v); }
  function num(v) { var t = String(v).trim().replace(',', '.'); var n = Number(t); return t !== '' && isFinite(n) ? n : String(v).trim(); }
  function money(v) { return F.moneyParse(v).value; }

  /** Tên căn trang trước truyền sang (listing_labels) gắn vào id đã chọn để chip hiện tên. */
  function preLabels(pre) {
    var o = {}, ids = pre.listing_ids || [];
    if (typeof pre.listing_labels === 'string') { if (ids[0]) o[ids[0]] = pre.listing_labels; }
    else if (pre.listing_labels) o = pre.listing_labels;
    return o;
  }
  /** Khách/căn điền sẵn từ trang trước hoặc từ query: kiểm còn tồn tại và thuộc tài khoản (404 thì bỏ + ghi chú). */
  function validateRoutePrefill(pre, needListing) {
    var notes = [], jobs = [];
    if (pre.client_id) jobs.push(API.client(pre.client_id).then(function (c) {
      pre.client_label = c.name || pre.client_label || '';
    }, function (e) {
      if (e.status === 404) { pre.client_id = ''; pre.client_label = ''; notes.push('Không tìm thấy khách hoặc khách không thuộc tài khoản này.'); return; }
      throw e;
    }));
    var lid = needListing ? (pre.listing_id || (pre.listing_ids && pre.listing_ids[0])) : '';
    if (lid) jobs.push(API.listing(lid).then(function (l) {
      pre.listing_id = lid; pre.listing_ids = [lid]; pre.listing_labels = UI.listingTitle(l);
    }, function (e) {
      if (e.status === 404) { pre.listing_id = ''; pre.listing_ids = []; pre.listing_labels = ''; notes.push('Không tìm thấy căn hoặc căn không thuộc tài khoản này.'); return; }
      throw e;
    }));
    return Promise.all(jobs).then(function () { return { note: notes.join(' '), pre: pre }; });
  }

  /* ---------------------------------------------------------------- khung form v3 */
  /** Mọi HTML ghi vào một phần tử đi qua U3.fix: href cũ do khung form bản trước tự viết (liên kết "Về danh sách", ...) thành đường v3. */
  function frame(h) { return String(h).replace('class="tn-page tn-form"', 'class="tn-page v3-page v3-form tn-form"'); }
  function fixHostHtml(host) {
    if (!host) return;
    var d = null, o = host;
    while (o && !d) { d = Object.getOwnPropertyDescriptor(o, 'innerHTML'); o = Object.getPrototypeOf(o); }
    if (d && d.set && d.get) {
      Object.defineProperty(host, 'innerHTML', { configurable: true, get: function () { return d.get.call(host); },
        set: function (v) { d.set.call(host, frame(U3.fix(v))); } });
    } else if (d && 'value' in d) {
      var cur = d.value;
      Object.defineProperty(host, 'innerHTML', { configurable: true, get: function () { return cur; }, set: function (v) { cur = frame(U3.fix(v)); } });
    }
  }

  /** Khung form v3. Giữ nguyên ctx.el làm vùng form (khung form v2 tự vẽ vào đó); m.el là nơi mọi trang form
   *  gắn sự kiện và tìm phần tử. HTML ghi vào vùng form đi qua U3.fix. */
  function mount(ctx) {
    fixHostHtml(ctx.el);
    return { el: ctx.el, path: ctx.path, query: ctx.query, params: ctx.params, setTitle: ctx.setTitle, outer: ctx.el };
  }

  /** Liên kết có data-go trong vùng form đi qua PF.href (v2 tự viết sẵn href cũ ở vài chỗ). */
  function watchLinks(host) {
    if (!window.MutationObserver || !host || !host.querySelectorAll) return null;
    function fix() {
      var links = host.querySelectorAll('a[data-go]');
      Array.prototype.forEach.call(links, function (a) {
        var want = PF.href(a.getAttribute('data-go') || '/');
        if (a.getAttribute('href') !== want) a.setAttribute('href', want);
      });
    }
    var obs = new window.MutationObserver(fix);
    try { obs.observe(host, { childList: true, subtree: true }); } catch (e) { return null; }
    fix();
    return obs;
  }

  /* ---------------------------------------------------------------- N4 polish (23/11): form F4-F8 theo mau v3
   * Bo form v2 (forms.js) giu nguyen; day chi doi lop trinh bay sau moi lan ve: tieu de nhom vao trong the, dau * thay chu bat buoc,
   * hau to tien, chip v3. Khong doi gia tri, validate hay su kien cua v2. Idempotent (goi lai khong doi them). */
  var MONEY_UNIT_TEXT = { budget_min: 'đ/tháng', budget_max: 'đ/tháng', commission_amount: 'đ' };
  function polish(body) {
    if (!body || !body.querySelectorAll) return;
    var doc = window.document;
    var root = body.closest ? body.closest('.v3-form') : null;
    if (root) root.classList.add('v3-pol');
    Array.prototype.forEach.call(body.querySelectorAll('.tn-sec'), function (sec) {
      var card = sec.nextElementSibling;
      if (card && (card.classList.contains('tn-fg') || card.classList.contains('tn-card')) && !card.querySelector(':scope > .v3-fg__t')) {
        var t = doc.createElement('div');
        t.className = 'v3-fg__t'; t.textContent = sec.textContent.trim();
        card.insertBefore(t, card.firstChild);
        sec.parentNode.removeChild(sec);
      }
    });
    Array.prototype.forEach.call(body.querySelectorAll('.tn-fr__lb em'), function (em) {
      var lb = em.parentNode;
      if ((em.hasAttribute('data-req') || /^bắt buộc$/i.test(em.textContent.trim())) && !lb.querySelector('.v3-req')) {   /* BROKER-EN 3b: nhan biet bang thuoc tinh, khong so chu */
        var star = doc.createElement('span');
        star.className = 'v3-req'; star.textContent = '*'; star.setAttribute('title', (UI.T ? UI.T('Bắt buộc') : 'Bắt buộc'));
        lb.insertBefore(star, em);
      }
      lb.removeChild(em);
    });
    Array.prototype.forEach.call(body.querySelectorAll('.tn-money-unit'), function (box) {
      var input = box.querySelector('input[data-money]');
      if (!input || box.querySelector('.v3-unit')) return;
      var u = doc.createElement('span');
      u.className = 'v3-unit'; u.textContent = input.name === 'commission_amount' && UI.TK ? UI.TK('đ', 'đ|unit') : (UI.T ? UI.T : String)(MONEY_UNIT_TEXT[input.name] || 'đ');
      box.appendChild(u);
      var wrap = doc.createElement('div');
      wrap.className = 'v3-money';
      box.parentNode.insertBefore(wrap, box);
      wrap.appendChild(box);
      Array.prototype.slice.call(box.querySelectorAll('[data-money-unit]')).forEach(function (b) { wrap.appendChild(b); });
    });
    Array.prototype.forEach.call(body.querySelectorAll('.seg button[data-v], [data-none], [data-money-unit]'), function (b) { b.classList.add('v3-chip'); });
    /* Bo chon ngay tu ve doc max tu input: dat lich xem toi da +1 nam, vao o tu / ngay don vao +2 nam (may chu tra too_far). */
    var PK_YEARS = { date: 1, available_from: 2, move_in_date: 2 };
    Array.prototype.forEach.call(body.querySelectorAll('input[type="date"]'), function (inp) {
      var yrs = PK_YEARS[inp.name];
      if (yrs && !inp.getAttribute('max')) inp.setAttribute('max', U3.addYears(today(), yrs));
    });
    U3.nativeDateTime(body);
    if (UI.lang && UI.lang() === 'en') Array.prototype.forEach.call(body.querySelectorAll('input[name="available_from"]'), enDateValue);
  }
  /* BROKER-EN 3b (Khanh duyet 08/12): o "Vao o tu" ban Anh hien "25 Dec 2026" thay "Thu 5, 25/12". */
  var MON_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function enDateValue(input) {
    var wrap = input.parentNode, out = wrap && wrap.querySelector ? wrap.querySelector('.v3-dtp__value') : null;
    if (!out) return;
    function show() {
      var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(input.value || '');
      if (m) out.textContent = String(+m[3]) + ' ' + MON_EN[+m[2] - 1] + ' ' + m[1];
    }
    show();
    if (!wrap.hasAttribute('data-en-date')) { wrap.setAttribute('data-en-date', '1'); input.addEventListener('input', show); input.addEventListener('change', show); }
  }

  /** Dựng một form: cfg như TrueNestForms.create (v2) cộng
   *    dirtyLine: true  -> hiện dòng "Có thay đổi chưa lưu. Đóng app sẽ hỏi lại." khi khác giá trị đầu (form sửa).
   *  Trả về đối tượng trang cho router (buttons, onShow, onHide, destroy, confirmLeave, ...). */
  function create(m, cfg) {
    var snap = null, apiRef = null, observer = null;
    var userAfterPaint = cfg.afterPaint, userRenderDone = cfg.renderDone, userDoneButtons = cfg.doneButtons;
    function lineEl() {
      var body = m.el.querySelector('[data-body]');
      return body ? body.querySelector('[data-v3-dirty]') : null;
    }
    function setLine(on) {
      if (!cfg.dirtyLine) return;
      var line = lineEl(); if (!line) return;
      line.textContent = on ? (UI.T ? UI.T(DIRTY_LINE) : DIRTY_LINE) : '';   /* BROKER-EN 3b: hang cap module dich luc ve */
      line.hidden = !on;
    }
    function refreshDirty() {
      if (!apiRef || snap === null) return;
      setLine(JSON.stringify(apiRef.values()) !== snap);
    }
    var cfg2 = Object.assign({}, cfg, {
      afterPaint: function (body, api) {
        apiRef = api;
        if (cfg.dirtyLine && body && body.insertAdjacentHTML && String(body.innerHTML || '').indexOf('data-v3-dirty') < 0) {
          body.insertAdjacentHTML('afterbegin', '<div class="v3-dirty" data-v3-dirty role="status" hidden></div>');
        }
        if (snap === null) snap = JSON.stringify(api.values());
        refreshDirty();
        if (userAfterPaint) userAfterPaint(body, api);
        if (cfg.polish) polish(body);
      },
      renderDone: function (res, api) { setLine(false); return userRenderDone(res, api); }
    });
    if (userDoneButtons) cfg2.doneButtons = function (res, api) {
      var wrapped = Object.assign({}, api, { reset: function () { snap = null; setLine(false); api.reset(); } });
      return userDoneButtons(res, wrapped);
    };
    var page = F.create(m, window.TrueNestV3ListPick && cfg.listingPicker !== false ? window.TrueNestV3ListPick.attach(cfg2) : cfg2);
    fixHostHtml(m.el.querySelector('[data-body]')); fixHostHtml(m.el.querySelector('[data-banner]'));
    ['input', 'change', 'click'].forEach(function (t) { m.el.addEventListener(t, refreshDirty); });
    observer = watchLinks(m.el);
    return {
      host: m.el,
      values: page.values, set: page.set,
      buttons: function () {
        var b = page.buttons();
        if (!b.main) setLine(false);
        return b;
      },
      onShow: page.onShow, onHide: page.onHide,
      destroy: function () { if (observer) { try { observer.disconnect(); } catch (e) { /* bỏ qua */ } } page.destroy(); },
      refresh: page.refresh, refreshField: page.refreshField, setSessionError: page.setSessionError,
      confirmLeave: page.confirmLeave
    };
  }

  /** Hộp cảnh báo trong nội dung (dùng cho Lưu ý của máy chủ ở màn xong). */
  function noticeBox(text) {
    return text ? '<div class="tn-banner tn-banner--warn" role="status">' + UI.ICON.alert(20) + '<div class="tn-banner__t"><b>' + UI.esc(UI.T ? UI.T('Lưu ý') : 'Lưu ý') + '</b>' + UI.esc(text) + '</div></div>' : '';
  }
  function goLink(path, label, cls) {
    return '<a class="' + (cls || 'tn-btn tn-btn--soft') + '" href="' + U3.href(path) + '" data-go="' + UI.esc(path) + '">' + label + '</a>';
  }

  /* QA3 Q15a/Q15c/Q7g (Khanh 23/11): o thoi han thue = chip 6/12/24 thang + o go so; mot ham kiem dung chung cho F7 va form sua giao dich.
   * leaseError(raw): '' khi trong hoac so nguyen 1-60; con lai tra cau loi. leaseValue(raw): so nguyen hoac null khi trong. */
  var LEASE_ERR = 'Thời hạn thuê từ 1 đến 60 tháng';
  function leaseError(raw) {
    var t = String(raw == null ? '' : raw).trim(), msg = UI.T ? UI.T(LEASE_ERR) : LEASE_ERR;
    if (!t) return '';
    if (!/^[0-9]+$/.test(t)) return msg;
    var n = parseInt(t, 10);
    return n >= 1 && n <= 60 ? '' : msg;
  }
  function leaseValue(raw) { var t = String(raw == null ? '' : raw).trim(); return t ? parseInt(t, 10) : null; }
  /* Gan chip vao hang [data-row="lease_months"]: cham chip dien so vao o; chip bat khi o = 6/12/24. */
  function leaseChips(body) {
    var row = body && body.querySelector('[data-row="lease_months"]'); if (!row || row.querySelector('[data-chips="lease_months"]')) return;
    var input = row.querySelector('input[name="lease_months"]'); if (!input) return;
    input.setAttribute('inputmode', 'numeric');
    var wrap = document.createElement('div');
    wrap.className = 'v3-lease'; wrap.setAttribute('data-chips', 'lease_months');
    wrap.innerHTML = [6, 12, 24].map(function (n) { return '<button type="button" class="v3-chip" data-v="' + n + '" aria-pressed="false">' + (UI.T ? UI.T('{n} tháng', { n: n }) : n + ' tháng') + '</button>'; }).join('');
    input.parentNode.insertBefore(wrap, input);
    function sync() { var v = String(input.value || '').trim(); [].forEach.call(wrap.querySelectorAll('[data-v]'), function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-v') === v ? 'true' : 'false'); }); }
    wrap.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('[data-v]') : e.target; if (!b || !b.getAttribute('data-v')) return; e.stopPropagation();   /* forms.js v2 cung bat [data-chips] button va se dao gia tri ve trong khi cham lai cung so */
      input.value = b.getAttribute('data-v');
      input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true }));
      if (PF && PF.haptic) PF.haptic.select();
      sync();
    });
    input.addEventListener('input', sync);
    sync();
  }

  window.TrueNestForms3 = {
    leaseError: leaseError, leaseValue: leaseValue, leaseChips: leaseChips, LEASE_ERR: LEASE_ERR,
    mount: mount, create: create, DIRTY_LINE: DIRTY_LINE,
    DISTRICTS: DISTRICTS, CLIENT_BEDS: CLIENT_BEDS,
    loadListingCodes: loadListingCodes, loadAreaOptionsForForm: loadAreaOptionsForForm, codeOptions: codeOptions,
    districtOpts: districtOpts, wardOpts: wardOpts, ANY_AREA: ANY_AREA,
    today: today, s: s, num: num, money: money, preLabels: preLabels, validateRoutePrefill: validateRoutePrefill,
    noticeBox: noticeBox, goLink: goLink
  };
})();
