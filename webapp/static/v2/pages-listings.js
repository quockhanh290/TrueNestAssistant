/* TrueNest v2 - "Căn hộ": danh sách (tìm, lọc, thẻ có Gọi / Chia sẻ / Đặt lịch) và chi tiết căn.
 * Dựng bằng thành phần dùng chung của ui2.js theo UI/mock3-listings-2026-10-17.html (thẻ căn, chip, lưới thông số, vòng điểm).
 * Trường dùng (GET /api/listings, listing_summary):
 *   id, title, price_vnd, bedrooms, bedroom_label, area_m2, bathrooms, district, ward, street, status, photo_count, photos,
 *   available_from, min_lease_months, furnishing, pet_friendly,
 *   has_post, created_at, updated_at, confirmed_at, quality_score, amenities, highlights; status_counts ở gốc phản hồi.
 * Chi tiết (GET /api/listing/<id>) thêm: phone, address, furnishing, available_from, deposit_months, min_lease_months,
 *   electricity_price, water_price, management_fee, floor_number, view, pet_friendly, quality_missing.
 * Bộ lọc, ô tìm và vị trí cuộn được giữ khi vào chi tiết rồi quay lại vì router giữ nguyên DOM của trang.
 */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, I = UI.ICON, esc = UI.esc;

  var PAGE = 100;               // server giới hạn tối đa 100 căn / lượt
  /* Bộ lọc tình trạng do máy chủ định nghĩa (db.search_listings): active = submitted + uncertain + active; waiting = draft + pending_info; rented. */
  var STATUS_LABEL = { active: 'Còn trống', waiting: 'Chờ bổ sung', rented: 'Đã thuê' };
  var BED_LABEL = { studio: 'Studio', '1': '1PN', '2': '2PN', '3+': '3PN trở lên' };

  var cleanLabel = UI.cleanLabel, titleOf = UI.listingTitle;

  /* Scheme is the platform layer's data-scheme output; map rendering never reads Telegram directly. */
  function mapImageUrl(map) {
    return document.documentElement.getAttribute('data-scheme') === 'dark' ? map.url_dark : map.url;
  }

  function syncMapImages() {
    var dark = document.documentElement.getAttribute('data-scheme') === 'dark';
    document.querySelectorAll('.tn-map img[data-map-url-light]').forEach(function (img) {
      var next = img.getAttribute(dark ? 'data-map-url-dark' : 'data-map-url-light');
      if (next && img.getAttribute('src') !== next) img.setAttribute('src', next);
    });
  }
  if (typeof MutationObserver !== 'undefined') {
    new MutationObserver(syncMapImages).observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme'] });
  }

  /* ---------- hành động dùng chung (thẻ + chi tiết) ---------- */
  /** Đặt lịch xem: mở form đặt lịch với căn này điền sẵn (form chọn khách, ngày, giờ). */
  function bookSheet(id, title) { window.TrueNestForms.open('/viewings/new', { listing_ids: [id], listing_labels: title }); }

  /* ---------- đổi trạng thái / xác nhận còn trống (PUT /api/listing/<id>/status, POST /api/listing/<id>/refresh) ----------
   * Luật nằm ở máy chủ (db/listing_rules.py); màn chỉ gửi và đọc lại kết quả. Lỗi hiện ngay trong hộp, không chỉ toast. */
  var STATUS_CHOICES = [
    { s: 'submitted', label: 'Còn trống', icon: 'check' },
    { s: 'negotiating', label: 'Đang thương lượng', icon: 'clock' },
    { s: 'deposited', label: 'Đã cọc', icon: 'card' },
    { s: 'rented', label: 'Đã thuê', icon: 'houseCheck' },
    { s: 'uncertain', label: 'Chưa chắc còn trống', icon: 'help' }
  ];
  var AVAILABLE = ['submitted', 'uncertain', 'active'];   // = db.listing_rules.AVAILABLE_LISTING_STATUSES
  /** Lỗi của lệnh đổi trạng thái / xác nhận -> câu cho người dùng (ưu tiên error_vi của máy chủ). */
  function mutateError(e) {
    return UI.errorText(e);
  }
  /* DUPEXP 21/11: nhãn "Có thể trùng căn ..." (khoá possible_duplicate của máy chủ); màu qua lớp trạng thái của tokens. */
  function dupChip(pd) {
    return '<span class="tn-st tn-st--soon">' + esc(pd.label_vi || 'Có thể trùng căn khác') + '</span>';
  }
  function dupLine(d) {
    if (!d.possible_duplicate) return '';
    var act = d.possible_duplicate.action;   // máy chủ quyết nút nào
    return '<div class="tn-dn">' + dupChip(d.possible_duplicate) +
      (act === 'canxem' ?' <button type="button" class="tn-btn tn-btn--text" data-act="dup-cx">Xem ở Cần xem</button>' : '') +
      (act === 'compare' ?' <button type="button" class="tn-btn tn-btn--text" data-act="dup-cx">So sánh</button>' : '') + '</div>';
  }

  /** Hộp "Trạng thái tin" cho một căn. l: { id, status }. onDone() gọi sau khi máy chủ đã nhận thay đổi. */
  function statusSheet(l, onDone) {
    var cur = l.status, busy = false;
    UI.sheet('Trạng thái tin', function (body, sh) {
      var list = [];
      if (AVAILABLE.indexOf(cur) >= 0) list.push(UI.row({ btn: 'data-do="refresh"', icon: 'refresh', label: 'Xác nhận còn trống', sub: 'Báo tin vẫn còn trống để tin không bị coi là cũ' }));
      STATUS_CHOICES.forEach(function (c) {
        if (c.s === cur || (c.s === 'submitted' && AVAILABLE.indexOf(cur) >= 0 && cur !== 'uncertain')) return;
        list.push(UI.row({ btn: 'data-do="status" data-s="' + c.s + '"', icon: c.icon, label: c.label }));
      });
      list.push(UI.row({ btn: 'data-do="status" data-s="deleted"', icon: 'close', danger: true, label: 'Xóa tin', sub: 'Tin biến khỏi danh sách' }));
      body.innerHTML = '<p class="form-error" role="alert" data-err hidden></p>' + UI.rows(list);
      var err = body.querySelector('[data-err]');
      function fail(e) { busy = false; PF.haptic.error(); err.textContent = mutateError(e); err.hidden = false; }
      function ok(msg) { busy = false; PF.haptic.success(); sh.close(); UI.toast(msg); if (onDone) onDone(); }
      function run(act, s) {
        if (busy) return; busy = true; err.hidden = true;
        if (act === 'refresh') {
          API.refreshListing(l.id, 'available').then(function (r) { ok(r && r.warning_vi && r.velocity_flagged ? r.warning_vi : 'Đã xác nhận còn trống'); }, fail);
        } else {
          API.setListingStatus(l.id, s).then(function (r) {
            if (r && r.offer_deal) {
              busy = false; PF.haptic.success();
              body.innerHTML = '<p class="tn-hint">Đã chuyển sang trạng thái Đã cho thuê.</p><button type="button" class="tn-btn tn-btn--primary" data-deal-offer>Ghi nhận giao dịch cho căn này ›</button>';
              return;
            }
            ok(s === 'deleted' ? 'Đã xóa tin' : 'Đã đổi trạng thái');
          }, fail);
        }
      }
      body.addEventListener('click', function (ev) {
        if (ev.target.closest('[data-deal-offer]')) {
          sh.close(); if (onDone) onDone();
          window.TrueNestForms.open('/deals/new', { listing_id: l.id });
          return;
        }
        var b = ev.target.closest('[data-do]'); if (!b) return;
        PF.haptic.tap();
        var act = b.getAttribute('data-do'), s = b.getAttribute('data-s');
        if (s === 'deleted') PF.confirm('Xóa tin này? Tin sẽ biến khỏi danh sách.', function (yes) { if (yes) run(act, s); });
        else run(act, s);
      });
    });
  }

  /* ---------- danh sách (theo UI/mock3-listings-2026-10-17.html) ---------- */
  var QUICK = [
    { k: 'status', v: 'active', label: 'Còn trống' },
    { k: 'pet', v: '1', label: 'Nuôi thú cưng' },
    { k: 'status', v: 'rented', label: 'Đã thuê' }
  ];

  App.route('/listings', 'Căn hộ', function (ctx) {
    var el = ctx.el;
    var batchIds = String((ctx.query || {}).ids || '').split(',').map(function (id) { return id.trim(); }).filter(Boolean).slice(0, 20);
    var state = { q: '', status: '', bedrooms: '', district: '', minPrice: '', maxPrice: '', pet: false, ids: batchIds.join(','), batchCount: batchIds.length };
    var items = [], total = 0, loading = false, seq = 0, districts = {};
    var selectMode = false, selected = [], sendMax = 5, selectToast = '', sendableIds = null, sendMeta = {}, includeStale = false, staleIds = {}, staleCount = 0, sendEmptyTitle = '';
    /* Trạng thái tập gửi được: 'loading' | 'ready' | 'error' (sendErr giữ lỗi để hiện khối lỗi / hết phiên 401). */
    var sendLoad = 'loading', sendErr = null;

    el.innerHTML =
      '<div class="tn-page">' +
      '<h1 class="sr-only">Danh sách căn</h1>' +
      '<nav class="tn-seg" role="tablist"><span aria-selected="true">Danh sách căn</span>' +
      '<a href="/v2/shares" data-go="/shares">Trang chia sẻ</a>' +
      '<a href="/v2/tools/marketing" data-go="/tools/marketing">Bài đăng</a></nav>' +
      '<div class="tn-sb"><label class="tn-search">' + I.search(18) +
      '<input type="search" id="search" aria-label="Tìm theo tên hoặc khu vực" placeholder="Tìm theo tên, khu vực…" autocomplete="off" enterkeyhint="search"></label>' +
      '<button type="button" class="tn-sq" id="filter-btn" aria-label="Bộ lọc">' + I.sliders(20) + '<span class="tn-sq__n" id="filter-badge" hidden></span></button>' +
      '</div>' +
      '<div class="tn-chips" id="chips"></div>' +
      '<div class="tn-cnt"><span id="l-sum"></span><div><button type="button" class="tn-tb tn-select-start" data-select-start>Chọn để gửi</button><a class="tn-tb" href="/v2/listings/new" data-go="/listings/new" hidden>' + I.plus(16) + 'Thêm căn</a></div></div>' +
      '<div id="listings-list" aria-live="polite"></div><div class="tn-foot" id="l-foot"></div></div>';
    var $ = function (id) { return el.querySelector('#' + id); };
    var listEl = $('listings-list'), chipsEl = $('chips'), badgeEl = $('filter-badge'), filterBtn = $('filter-btn'), searchEl = $('search'), footEl = $('l-foot');
    var selectStart = el.querySelector('[data-select-start]');
    function enterSelect(ids) {
      if (sendLoad === 'error') loadSendable();
      selectMode = true; selected = ids || []; selectStart.hidden = true; render(); App.refreshChrome();
    }
    function leaveSelect() {
      if (!selectMode) return false;
      selectMode = false; selected = []; selectStart.hidden = false; render(); App.refreshChrome(); return true;
    }
    el.addEventListener('click', function (e) { if (e.target.closest('[data-select-start]')) enterSelect([]); });
    /* Nạp tập căn gửi được. includeStale = công tắc "Hiện cả căn cũ" (mặc định TẮT từ 10/11: máy chủ ẩn căn cũ; stale_count/stale_ids của máy chủ cho biết có căn cũ để hiện công tắc). staleIds nhớ mọi căn cũ đã thấy để tắt công tắc thì ẩn ngay tại chỗ. */
    function loadSendable() {
      if (sendLoad === 'error') { sendLoad = 'loading'; sendErr = null; if (selectMode) render(); }
      return API.sendListings(undefined, includeStale).then(function (d) {
        sendMax = d.max_listings || sendMax; sendableIds = {}; sendMeta = {};
        (d.items || []).forEach(function (x) {
          sendableIds[String(x.id)] = true;
          sendMeta[String(x.id)] = { same_building_label: x.same_building_label || '', stale: !!x.stale, age_days: x.age_days };
          if (x.stale) staleIds[String(x.id)] = true;
        });
        (d.stale_ids || []).forEach(function (id) { staleIds[String(id)] = true; });
        staleCount = Number(d.stale_count) || 0;
        sendEmptyTitle = d.empty_state === 'all_stale' ? (d.empty_title || '') : '';
        sendLoad = 'ready'; sendErr = null;
        if (selectMode) { render(); App.refreshChrome(); }
      }, function (e) {
        /* Lỗi lần nạp đầu: khối lỗi (+ Thử lại, trừ 401) và vẫn ở chế độ chọn để còn nút Huỷ. Lỗi khi đổi công tắc: giữ tập cũ, chỉ báo. */
        if (sendLoad === 'ready') { if (selectMode) UI.toast(UI.errorText(e)); return; }
        sendLoad = 'error'; sendErr = e;
        if (selectMode) { render(); App.refreshChrome(); }
      });
    }
    loadSendable();

    function activeChips() {
      var c = [];
      if (state.status) c.push({ key: 'status', label: STATUS_LABEL[state.status] || state.status });
      if (state.bedrooms) c.push({ key: 'bedrooms', label: BED_LABEL[state.bedrooms] || state.bedrooms });
      if (state.district) c.push({ key: 'district', label: state.district });
      if (state.minPrice || state.maxPrice) {
        var lo = state.minPrice, hi = state.maxPrice;
        c.push({ key: 'price', label: lo && hi ? lo + ' – ' + hi + ' tr/tháng' : lo ? 'Từ ' + lo + ' tr/tháng' : 'Đến ' + hi + ' tr/tháng' });
      }
      if (state.pet) c.push({ key: 'pet', label: 'Nuôi thú cưng' });
      return c;
    }
    var groupCounts = null;
    function renderChips() {
      var chips = activeChips(), h = '';
      if (state.ids) {
        h += UI.chip('Đang xem ' + state.batchCount + ' căn được gửi', { on: true }) +
          UI.chip('Bỏ lọc', { attrs: 'id="ids-clear" aria-label="Bỏ lọc danh sách căn được gửi"' });
      }
      chips.forEach(function (c) {
        h += UI.chip(c.label, { on: true, x: true, attrs: 'data-k="' + c.key + '" aria-label="Bỏ lọc ' + esc(c.label) + '"' });
      });
      QUICK.forEach(function (q) {
        var on = q.k === 'pet' ? state.pet : state.status === q.v;
        var gc = q.k === 'status' && groupCounts ? groupCounts[q.v] : null;
        var hint = gc != null && gc !== '' ? String(gc) : '';
        if (!on) h += UI.chip(q.label, { hint: hint, attrs: 'data-q="' + q.k + '" data-v="' + q.v + '" aria-label="Lọc ' + esc(q.label) + '"' });
      });
      if (chips.length > 1) h += '<button type="button" class="tn-chip" id="chips-clear">Xóa tất cả</button>';
      chipsEl.innerHTML = h;
      badgeEl.hidden = chips.length === 0;
      badgeEl.textContent = chips.length;
      filterBtn.setAttribute('aria-label', chips.length ? 'Bộ lọc, ' + chips.length + ' đang chọn' : 'Bộ lọc');
    }
    function setCount() {
      var sum = $('l-sum'), filtered = !!state.ids || activeChips().length > 0 || state.q.trim();
      var addBtn = el.querySelector('.tn-cnt [data-go="/listings/new"]');
      if (selectMode) {
        /* Chế độ chọn: chỉ khi danh sách gửi được đã sẵn sàng mới đếm theo nó; còn lại ẩn cả hai chỗ đếm (đếm sai số còn tệ hơn không đếm). */
        var n = 0;
        if (sendLoad === 'ready' && sendableIds) items.forEach(function (l) {
          var id = String(l.id);
          if (sendableIds[id] && (includeStale || !staleIds[id])) n++;
        });
        sum.innerHTML = n ? '<b>' + n + ' căn gửi được</b>' : '';
        addBtn.hidden = true;
        footEl.innerHTML = n ? 'Hiển thị ' + n + ' / ' + n + ' căn gửi được' : '';
        return;
      }
      sum.innerHTML = total ? '<b>' + total + ' căn</b>' + (filtered ? ' khớp bộ lọc' : '') : '';
      addBtn.hidden = total === 0;
      footEl.innerHTML = items.length ? 'Hiển thị ' + items.length + ' / ' + total + ' căn' : '';
    }
    function clearKey(k) {
      if (k === 'price') { state.minPrice = ''; state.maxPrice = ''; } else if (k === 'pet') state.pet = false; else state[k] = '';
    }
    chipsEl.addEventListener('click', function (e) {
      var b = e.target.closest('.tn-chip'); if (!b) return;
      PF.haptic.select();
      if (b.id === 'ids-clear') {
        state.ids = ''; state.batchCount = 0;
        PF.clearQuery('ids');
        renderChips(); reload();
        return;
      }
      if (b.id === 'chips-clear') {
        state.status = state.bedrooms = state.district = state.minPrice = state.maxPrice = ''; state.pet = false;
      } else if (b.hasAttribute('data-q')) {
        if (b.getAttribute('data-q') === 'pet') state.pet = true; else state.status = b.getAttribute('data-v');
      } else clearKey(b.getAttribute('data-k'));
      reload();
    });

    function openFilters() {
      PF.haptic.tap();
      UI.sheet('Bộ lọc', function (body, sh) {
        var draft = { status: state.status, bedrooms: state.bedrooms, district: state.district, pet: state.pet };
        function seg(label, field, options) {
          var h = '<div class="field"><span class="field__label">' + label + '</span><div class="seg" data-f="' + field + '">';
          h += '<button type="button" data-v="" aria-pressed="false">Tất cả</button>';
          options.forEach(function (o) { h += '<button type="button" data-v="' + esc(o[0]) + '" aria-pressed="false">' + esc(o[1]) + '</button>'; });
          return h + '</div></div>';
        }
        var dOpts = Object.keys(districts).sort().map(function (d) { return [d, d]; });
        if (state.district && !districts[state.district]) dOpts.push([state.district, state.district]);
        body.innerHTML =
          seg('Tình trạng', 'status', [['active', 'Còn trống'], ['waiting', 'Chờ bổ sung'], ['rented', 'Đã thuê']]) +
          seg('Phòng ngủ', 'bedrooms', [['studio', 'Studio'], ['1', '1PN'], ['2', '2PN'], ['3+', '3PN+']]) +
          (dOpts.length ? seg('Khu vực', 'district', dOpts) : '') +
          '<div class="field"><span class="field__label">Giá thuê (triệu/tháng)</span><div class="range">' +
          '<input type="number" id="f-min" inputmode="decimal" min="0" step="0.5" placeholder="Từ" aria-label="Giá từ, triệu mỗi tháng" value="' + esc(state.minPrice) + '"> – ' +
          '<input type="number" id="f-max" inputmode="decimal" min="0" step="0.5" placeholder="Đến" aria-label="Giá đến, triệu mỗi tháng" value="' + esc(state.maxPrice) + '"></div></div>' +
          '<div class="field"><span class="field__label">Khác</span><div class="seg"><button type="button" id="f-pet" aria-pressed="' + state.pet + '">Nuôi thú cưng</button></div></div>' +
          '<div class="sheet__actions"><button type="button" class="btn" id="f-reset">Xóa bộ lọc</button><button type="button" class="btn btn--primary" id="f-apply">Áp dụng</button></div>';
        function paint() {
          body.querySelectorAll('.seg[data-f]').forEach(function (g) {
            var cur = draft[g.getAttribute('data-f')];
            g.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === cur)); });
          });
          body.querySelector('#f-pet').setAttribute('aria-pressed', String(draft.pet));
        }
        paint();
        body.addEventListener('click', function (e) {
          var b = e.target.closest('button'); if (!b) return;
          var g = b.closest('.seg[data-f]');
          if (g) { draft[g.getAttribute('data-f')] = b.getAttribute('data-v'); PF.haptic.select(); paint(); }
          else if (b.id === 'f-pet') { draft.pet = !draft.pet; PF.haptic.select(); paint(); }
          else if (b.id === 'f-reset') { draft = { status: '', bedrooms: '', district: '', pet: false }; body.querySelector('#f-min').value = ''; body.querySelector('#f-max').value = ''; paint(); }
          else if (b.id === 'f-apply') {
            state.status = draft.status; state.bedrooms = draft.bedrooms; state.district = draft.district; state.pet = draft.pet;
            state.minPrice = body.querySelector('#f-min').value.trim(); state.maxPrice = body.querySelector('#f-max').value.trim();
            sh.close(); reload();
          }
        });
      });
    }
    filterBtn.addEventListener('click', openFilters);

    function params(offset) {
      return {
        q: state.q.trim(), status: state.status, bedrooms: state.bedrooms, district: state.district,
        min_price: state.minPrice ? Number(state.minPrice) * 1e6 : '', max_price: state.maxPrice ? Number(state.maxPrice) * 1e6 : '',
        pet_friendly: state.pet ? 'true' : '', ids: state.ids, limit: PAGE, offset: offset || 0
      };
    }
    function render() {
      renderChips();
      if (!items.length) {
        var filtered = !!state.ids || activeChips().length > 0 || state.q.trim();
        listEl.__tnHtml = null;
        listEl.innerHTML = filtered
          ? UI.emptyState('search', 'Không có căn nào khớp', 'Thử bỏ bớt bộ lọc hoặc đổi từ khoá.')
          : UI.emptyState('building', 'Chưa có căn nào', 'Nhập căn đầu tiên tại đây, rồi gửi ảnh qua bot.',
            '<a class="tn-btn" href="/v2/listings/new" data-go="/listings/new">' + I.plus(16) + 'Thêm căn</a>');
      } else if (selectMode && sendLoad !== 'ready') {
        var head0 = '<div class="tn-card tn-select-head"><b>Đã chọn <span data-select-count>0</span>/' + sendMax + '</b><button type="button" class="tn-btn tn-btn--text" data-select-cancel>Hủy</button></div>';
        listEl.__tnHtml = null;
        listEl.innerHTML = head0 + (sendLoad === 'error' ? UI.errorState(sendErr, 'danh sách căn gửi được') : UI.rowSkeleton(6));
      } else if (selectMode && !Object.keys(sendableIds || {}).length) {
        listEl.__tnHtml = null;
        listEl.innerHTML = '<div class="tn-card tn-select-head"><b>Đã chọn <span data-select-count>0</span>/' + sendMax + '</b><button type="button" class="tn-btn tn-btn--text" data-select-cancel>Hủy</button></div>' +
          (staleCount ? UI.staleToggle(includeStale, staleCount) : '') +
          UI.emptyState('send', sendEmptyTitle || 'Chưa có căn nào gửi được', sendEmptyTitle ? 'Bật công tắc để xem các căn cũ.' : 'Chỉ căn đang đăng mới gửi được cho khách.');
      } else {
        /* The inventory endpoint is newest-first; picker mode keeps the
         * established creation-order sequence used by multi-send. */
        var visibleItems = selectMode ? items.slice().reverse() : items;
        var cards = visibleItems.map(function (l) {
          if (!selectMode) return UI.listingRow(l, l.possible_duplicate ? { left3: dupChip(l.possible_duplicate) } : undefined);
          if (!includeStale && staleIds[String(l.id)]) return '';
          var bad = sendableIds ? !sendableIds[String(l.id)] : false;
          var checked = selected.indexOf(String(l.id)) >= 0;
          var meta = sendMeta[String(l.id)] || {};
          return UI.listingRow(l, { pick: checked, disabled: bad, left3: (meta.same_building_label || meta.stale) ? [meta.same_building_label ? esc(meta.same_building_label) : '', UI.staleBadge(meta)].filter(Boolean).join(' ') : undefined });
        }).join('');
        var changed = UI.setHtml(listEl, (selectMode ? '<div class="tn-card tn-select-head"><b>Đã chọn <span data-select-count>' + selected.length + '</span>/' + sendMax + '</b><button type="button" class="tn-btn tn-btn--text" data-select-cancel>Hủy</button></div>' + (staleCount ? UI.staleToggle(includeStale, staleCount) : '') : '') + '<div class="tn-grp">' + cards + '</div>' +
          (items.length < total ? '<button type="button" class="tn-more" data-more>Xem thêm (' + (total - items.length) + ' căn)</button>' : ''));
        if (changed) UI.scheduleListingAmenities(listEl);
      }
      setCount();
    }
    function absorb(data) {
      groupCounts = data.status_group_counts || null;
      (data.items || []).forEach(function (l) { if (l.district) districts[l.district] = 1; });
      if (state.ids) state.batchCount = Number(data.total) || 0;
      renderChips();
    }

    function reload(quiet) {
      var my = ++seq;
      var oldCount = items.length, scrollY = window.pageYOffset || 0;
      if (!quiet) { if (el.classList) el.classList.remove('tn-lst-err'); renderChips(); items = []; total = 0; setCount(); listEl.__tnHtml = null; listEl.innerHTML = UI.rowSkeleton(6); }
      loading = true;
      function fetchPage(offset, all, first) {
        return API.listings(params(offset)).then(function (data) {
          all = all.concat(data.items || []);
          var count = Number(data.total); if (!isFinite(count)) count = all.length;
          /* A quiet refresh preserves however many pages the user had opened. */
          if (quiet && all.length < Math.min(oldCount, count) && (data.items || []).length) return fetchPage(all.length, all, false);
          return { items: all, total: count, data: first || data };
        });
      }
      return fetchPage(0, [], null).then(function (result) {
        if (my !== seq) return;
        items = result.items; total = result.total;
        absorb(result.data); loading = false; render(); if (quiet) window.scrollTo(0, scrollY);
      }, function (e) {
        if (my !== seq) return;
        loading = false;
        if (quiet) { UI.toast(UI.errorText(e)); throw e; }
        items = []; total = 0; setCount(); if (el.classList) el.classList.add('tn-lst-err'); listEl.__tnHtml = null; listEl.innerHTML = UI.errorState(e, 'danh sách căn'); throw e;
      });
    }
    function loadMore() {
      if (loading) return; loading = true;
      var my = seq;
      API.listings(params(items.length)).then(function (data) {
        if (my !== seq) return;
        items = items.concat(data.items || []); absorb(data); loading = false; render();
      }, function (e) { loading = false; UI.toast(UI.errorText(e)); });
    }

    function updatePickUI(id) {
      var ring = listEl.querySelector('[data-pick="' + id + '"]');
      if (ring) {
        var checked = selected.indexOf(id) >= 0;
        ring.setAttribute('aria-pressed', checked ? 'true' : 'false');
        ring.classList.toggle('tn-sel--on', checked);
        var dot = ring.querySelector('i');
        if (dot) dot.innerHTML = checked ? I.check(14) : '';
      }
      var count = listEl.querySelector('[data-select-count]');
      if (count) count.textContent = selected.length;
    }
    function togglePick(id, ring) {
      if (!ring || ring.getAttribute('aria-disabled') === 'true') return;
      var scrollY = window.pageYOffset || 0;
      var pos = selected.indexOf(id);
      if (pos >= 0) selected.splice(pos, 1);
      else if (selected.length >= sendMax) {
        selectToast = 'Tối đa ' + sendMax + ' căn; bỏ chọn một căn trước';
        UI.toast(selectToast); PF.haptic.error(); return;
      } else selected.push(id);
      PF.haptic.select(); updatePickUI(id); App.refreshChrome(); window.scrollTo(0, scrollY);
    }
    listEl.addEventListener('click', function (e) {
      if (!selectMode) return;
      var card = e.target.closest('.tn-cr'); if (!card) return;
      e.preventDefault(); e.stopPropagation();
      var id = String(card.getAttribute('data-id'));
      togglePick(id, card.querySelector('[data-pick]'));
    }, true);
    listEl.addEventListener('click', function (e) {
      if (e.target.closest('[data-retry]')) { PF.haptic.tap(); return selectMode && sendLoad === 'error' ? loadSendable() : reload(); }
      if (e.target.closest('[data-more]')) return loadMore();
      if (e.target.closest('[data-select-cancel]')) { leaveSelect(); return; }
      var st = e.target.closest('[data-stale]');
      if (st) {
        PF.haptic.select(); includeStale = st.getAttribute('data-stale') === '1';
        if (!includeStale) selected = selected.filter(function (k) { return !staleIds[k]; });   /* căn cũ bị ẩn thì bỏ khỏi lựa chọn; các căn còn lại giữ nguyên */
        render(); App.refreshChrome(); loadSendable();
      }
    });

    var timer = null;
    searchEl.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(function () { state.q = searchEl.value; reload(); }, 300);
    });
    searchEl.addEventListener('keydown', function (e) { if (e.key === 'Enter') { clearTimeout(timer); state.q = searchEl.value; reload(); searchEl.blur(); } });

    var fresh = UI.watch(el, reload);
    fresh.reload(false);
    return { buttons: function () {
      if (!selectMode || sendLoad !== 'ready' || !selected.length) return {};
      return { main: { text: 'Tiếp (' + selected.length + ')', onClick: function () {
        App.go('/send/clients', { ids: selected.join(',') });
      } } };
    }, onBack: leaveSelect };
  });

  /* ---------- sửa giá ngay trên chi tiết căn ----------
   * Một ô + nút Lưu trong bảng. Gửi PUT /api/listing/<id> {fields:{price_vnd}}: cùng đường máy chủ với form Sửa
   * (listing_rules.edit_listing_field như bot), nhận 13tr / 12.5tr / 12500000. Lỗi tiếng Việt của máy chủ hiện dưới ô. */
  function priceSheet(l, onDone) {
    var busy = false;
    UI.sheet('Giá thuê', function (body, sh) {
      var cur = fmtFullMoney(l.price_vnd);
      body.innerHTML = '<div class="field"><label class="field__label" for="price-in">Giá thuê mỗi tháng (đồng)</label>' +
        '<input id="price-in" type="text" inputmode="decimal" autocomplete="off" placeholder="Ví dụ 13tr hoặc 12,5tr" aria-describedby="price-err" value=""' + '>' +
        (cur ? '<p class="tn-hint">Giá hiện tại: ' + esc(cur) + '</p>' : '') + '</div>' +
        '<p class="form-error" id="price-err" role="alert" data-err hidden></p>' +
        '<div class="sheet__actions"><button type="button" class="btn btn--primary" data-price-save>Lưu</button></div>';
      var input = body.querySelector('#price-in'), err = body.querySelector('[data-err]'), btn = body.querySelector('[data-price-save]');
      function fail(text) { err.textContent = text; err.hidden = false; input.setAttribute('aria-invalid', 'true'); }
      function save() {
        if (busy) return;
        var raw = input.value.trim();
        err.hidden = true; input.removeAttribute('aria-invalid');
        if (!raw) { PF.haptic.error(); fail('Nhập giá thuê trước khi lưu.'); return; }
        busy = true; btn.disabled = true; btn.textContent = 'Đang lưu…';
        API.updateListing(l.id, { price_vnd: window.TrueNestForms.moneyParse(raw).value }).then(function () {
          busy = false; PF.haptic.success(); sh.close(); UI.toast('Đã cập nhật giá thuê'); if (onDone) onDone();
        }, function (e) {
          busy = false; btn.disabled = false; btn.textContent = 'Lưu'; PF.haptic.error();
          fail(e && e.status === 401 ? UI.sessionExpiredText(e) : UI.errorText(e));
        });
      }
      btn.addEventListener('click', function () { PF.haptic.tap(); save(); });
      input.addEventListener('keydown', function (ev) { if (ev.key === 'Enter') { ev.preventDefault(); save(); } });
    });
  }

  /* ---------- chi tiết căn ---------- */
  /** Nhãn đơn vị điện/nước lấy từ bảng mã chung (máy chủ trả sẵn trong d.labels, nguồn data/listing_codes.json). */
  function unitLabel(d, field) { return String(d && d.labels && d.labels[field] || '').trim(); }
  /** Giá kèm đơn vị: "đ/kWh" thay chữ đ (3.500đ/kWh); nhãn khác ("Theo người") ghép sau dấu chấm giữa. */
  function money(v, unit) {
    if (v == null || v === '') return unit || '';
    var n = Number(v), big = isFinite(n) && n >= 1000, base = big ? n.toLocaleString('vi-VN') : String(v);
    if (!unit) return big ? base + 'đ' : base;
    if (unit.charAt(0) === 'đ') return base + unit;
    return (big ? base + 'đ' : base) + ' · ' + unit;
  }
  function fmtIso(v) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(v || ''));
    return m ? m[3] + '/' + m[2] + '/' + m[1] : (v ? String(v) : '');
  }
  function detailSkeleton() {
    return '<div role="status" aria-label="Đang tải"><div class="tn-detail__hero">' + UI.sb('100%', 166, 'border-radius:14px') + '</div>' +
      '<div class="tn-dh">' + UI.sb('40%', 36) + UI.sb('75%', 18, 'margin-top:6px') + UI.sb('55%', 22, 'margin-top:8px') + UI.sb('70%', 16, 'margin-top:4px') + '</div>' +
      '<div class="tn-facts">' + [1, 2, 3, 4].map(function () { return '<div class="tn-fact">' + UI.sb('20px', 20) + UI.sb('55%', 15, 'margin-top:4px') + UI.sb('70%', 12, 'margin-top:2px') + '</div>'; }).join('') + '</div></div>';
  }

  /* A deliberately separate route so public detail can later reuse the pure
   * renderDetail(data, options) function with broker-only parts switched off. */
  App.route('/listings/:id/clients', 'Khách phù hợp với căn', function (ctx) {
    var id = ctx.params.id, el = ctx.el;
    el.innerHTML = '<div class="tn-page"><div id="lc-match"></div></div>';
    UI.load(el.querySelector('#lc-match'), function () { return API.listingClients(id); }, function (d) {
      var items = d.items || [];
      if (!items.length) return UI.emptyState('users', 'Chưa có khách phù hợp', 'Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách hơn.',
        '<a class="tn-btn tn-btn--soft" href="/v2/listings/' + encodeURIComponent(id) + '/edit" data-go="/listings/' + encodeURIComponent(id) + '/edit">Sửa căn</a>');
      return UI.sec('Khách phù hợp với căn này', '<span class="tn-sec__n">' + (d.count == null ? items.length : d.count) + ' khách</span>') + UI.rows(items.map(function (c) {
        var notes = [c.fit_note, c.pet_note_text || c.pet_note, c.over_budget_note].filter(Boolean);
        return UI.row({ to: '/clients/' + encodeURIComponent(c.id), avatar: c.name || 'Khách', label: c.name || 'Khách', sub: [c.urgency === 'urgent' ? 'Gấp' : '', c.match_score != null ? 'Khớp ' + c.match_score + '%' : ''].concat(notes).filter(Boolean).join(' · ') });
      }));
    }, { what: 'khách phù hợp', notFound: 'listings', skeleton: UI.skWrap(UI.skRows(3, 'av')) });
    return {};
  });

  function detailValue(d, field, value, label) {
    var row = (d.quality_rows || []).filter(function (x) { return x.field === field; })[0];
    if (value !== null && value !== undefined && value !== '') return { value: String(value), missing: false };
    return row ? { value: 'Chưa có', missing: true, points: Math.max(0, Number(row.max) - Number(row.earned)), label: label || row.label } : null;
  }
  function detailTip(x) { return x && x.missing ? ' data-tip="Thêm ' + esc(x.label) + ' để tăng điểm chất lượng tin (+' + x.points + ' điểm)"' : ''; }
  function qualitySheetHtml(rows, score, recommended) {
    var more = (recommended || []).map(function (rec) {
      var q = (rows || []).filter(function (x) { return x.field === rec.field; })[0] || {};
      return UI.row({ icon: 'alert', label: rec.label, sub: q.reason || 'Bổ sung thông tin này', val: q.max != null ? '+' + (Number(q.max) - Number(q.earned || 0)) : '' });
    });
    var moreHtml = more.length ? UI.sec('Nên thêm') + UI.rows(more) : '';
    return moreHtml + UI.rows((rows || []).map(function (r) {
      return UI.row({ icon: r.ok ? 'check' : 'alert', label: r.label,
        sub: r.ok ? 'Đã đủ' : r.reason, val: r.earned + '/' + r.max });
    })) + '<div class="tn-score-total">Tổng điểm <b>' + Math.round(Number(score) || 0) + '/100</b></div>';
  }
  function fmtFullMoney(v) { return v === null || v === undefined || v === '' ? '' : UI.fmtMoney(v) + '/tháng'; }
  function fmtDirection(v) { return ({ north:'Bắc', northeast:'Đông Bắc', east:'Đông', southeast:'Đông Nam', south:'Nam', southwest:'Tây Nam', west:'Tây', northwest:'Tây Bắc' })[v] || v || ''; }
  function fmtType(v) { return ({ apartment:'Căn hộ', studio:'Studio', house:'Nhà', villa:'Biệt thự', room:'Phòng' })[v] || v || ''; }
  function addressLine(d) {
    function key(value) {
      return cleanLabel(value).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, ' ').trim();
    }
    var address = cleanLabel(d.address), addressKey = key(address), seen = {}, out = [];
    if (address) { out.push(address); seen[addressKey] = true; }
    [d.ward, d.district].forEach(function (value) {
      value = cleanLabel(value); var valueKey = key(value);
      if (!valueKey || seen[valueKey]) return;
      if (addressKey && (' ' + addressKey + ' ').indexOf(' ' + valueKey + ' ') >= 0) { seen[valueKey] = true; return; }
      seen[valueKey] = true; out.push(value);
    });
    return out.join(', ');
  }
  function marketLine(m) {
    if (!m || !m.label_vi) return '';
    var pct = Number(m.vs_median_pct) || 0, cls = Math.abs(pct) < 0.5 ? 'tn-mk--flat' : (pct < 0 ? 'tn-mk--good' : 'tn-mk--high'), t = String(m.label_vi);
    return '<span class="tn-mk ' + cls + '">' + I.chart(14) + '<span>' + esc(t.charAt(0).toUpperCase() + t.slice(1)) + '</span><span class="tn-mk__src">' + esc(m.source_label_vi || '') + '</span></span>';
  }
  /** Dòng hoạt động: số lần gửi, lượt xem trang, lịch hẹn (từ máy chủ: db.listing_rules.listing_activity). Cả ba là 0 thì ẩn. */
  function activityBlock(a) {
    if (!a) return '';
    var sent = Number(a.sent_count) || 0, views = Number(a.page_views) || 0, vw = Number(a.viewing_count) || 0;
    if (!sent && !views && !vw) return '';
    return '<div class="tn-card tn-activity">Đã gửi ' + sent + ' lần · ' + views + ' lượt xem trang · ' + vw + ' lịch hẹn</div>';
  }
  function renderDetail(d, options) {
    options = options || { mode: 'broker' };
    var id = String(d.id), st = UI.listingStatus(d), score = Math.round(Number(d.quality_score) || 0);
    var scoreKey = score >= 80 ? 'open' : score >= 50 ? 'soon' : 'urgent';
    var gallery = UI.listingGallery(d, 'tn-hero', st, true);
    var h = '<div class="tn-detail" data-detail-id="' + esc(d.id) + '"><div class="tn-detail__hero">' + gallery +
      (options.mode === 'broker' ? '<button type="button" class="tn-ai-pill tn-s-' + scoreKey + '" data-act="quality"><i></i>Điểm AI ' + score + '</button>' : '') + '</div>';
    var missing = d.missing_required || [];
    h += '<div class="tn-dh"><div class="tn-dp"><span class="tn-num">' + esc(d.price || UI.fmtPrice(d.price_vnd) || 'Chưa có giá') + '</span><small>/tháng</small><button type="button" class="tn-pill' + (st.key === 'open' ? '' : ' tn-pill--soon') + ' tn-s-' + st.key + '" data-act="status">' + esc(st.label) + '</button></div>' +
      '<h1 class="tn-dn">' + esc(addressLine(d) || UI.listingTitle(d)) + '</h1>' + marketLine(d.market) + dupLine(d) + '</div>';
    var specs = [
      ['bed','Phòng ngủ', 'bedrooms', d.bedrooms != null ? d.bedrooms : cleanLabel(d.bedroom_label)], ['bath','Phòng tắm','bathrooms', d.bathrooms != null ? d.bathrooms : ''], ['area','Diện tích','area_m2', d.area_m2 != null ? d.area_m2 + ' m²' : ''], ['sofa','Nội thất','furnishing', d.labels && d.labels.furnishing || '']
    ];
    var pt = String(d.property_type || '').toLowerCase();
    specs = specs.map(function (x) { var v = detailValue(d, x[2], x[3], x[1]); return v ? { icon:x[0], label:x[1], field:x[2], value:v.missing ? 'Chưa rõ' : v.value, missing:v.missing, tip:detailTip(v) } : { icon:x[0], label:x[1], field:x[2], value:'Chưa rõ', missing:true, tip:'' }; });
    h += '<div class="tn-facts">' + specs.map(function (x) { var tag = x.missing && options.mode === 'broker' ? 'button' : 'div'; return '<' + tag + (tag === 'button' ? ' type="button"' : '') + ' class="tn-fact' + (x.missing ? ' is-missing' : '') + '" data-field="' + esc(x.field) + '" data-icon="' + esc(x.icon) + '"' + (x.missing && options.mode === 'broker' ? ' data-edit-field="' + esc(x.field) + '"' : '') + x.tip + '>' + I[x.icon](20) + '<b>' + esc(x.value) + '</b><span>' + esc(x.label) + '</span></' + tag + '>'; }).join('') + '</div>';
    if (options.mode === 'broker') {
      var landlordRow = d.landlord_phone ? '<div class="tn-r"><span class="tn-r__t"><span class="tn-c-l">Chủ nhà</span><span class="tn-mono tn-c-n">' + esc(d.landlord_phone) + '</span></span><button type="button" class="tn-call" data-call="' + esc(d.landlord_phone) + '" aria-label="Gọi chủ nhà"><i>' + I.phone(18) + '</i></button></div>' : '<button type="button" class="tn-r" data-edit-field="landlord_phone"><span class="tn-r__t">Chủ nhà · Chưa có</span></button>';
      var ownLabel = d.phone_is_own && d.phone_own_label_vi ? '<span class="tn-own">' + esc(d.phone_own_label_vi) + '</span>' : '';
      var postRow = d.phone ? '<div class="tn-r"><span class="tn-r__t"><span class="tn-c-l">Số điện thoại trong tin</span><span class="tn-mono tn-c-n">' + esc(d.phone) + '</span>' + ownLabel + '</span><button type="button" class="tn-call tn-call--q" data-call="' + esc(d.phone) + '" aria-label="Gọi số điện thoại trong tin"><i>' + I.phone(18) + '</i></button></div>' : '<button type="button" class="tn-r" data-edit-field="primary_phone"><span class="tn-r__t">Số điện thoại trong tin · Chưa có</span></button>';
      h += '<div class="tn-grp tn-detail-contact">' + landlordRow + postRow + '</div>';
      var firstMissing = missing[0], lack = firstMissing ? '<span class="tn-lack" data-edit-field="' + esc(firstMissing.field) + '">' + I.alert(14) + 'Thiếu ' + missing.length + ' mục</span>' : '';
      var langs = { vi:'Tiếng Việt', en:'English', ko:'한국어', zh:'中文', ru:'Русский' };
      h += '<div class="tn-grp tn-detail-work"><a class="tn-r" href="/v2/listings/' + id + '/clients" data-go="/listings/' + id + '/clients">' + I.users(22) + '<span class="tn-r__t"><b>Khách phù hợp với căn này</b><small data-match-names></small></span><span class="tn-r__v" data-match-count>…</span>' + I.chevron(16) + '</a>' +
        '<a class="tn-r" href="/v2/listings/' + id + '/edit" data-go="/listings/' + id + '/edit">' + I.pencil(22) + '<span class="tn-r__t"><b>Sửa thông tin</b></span>' + lack + I.chevron(16) + '</a>' +
        (d.photos_deep_link && Number(d.photo_count) === 0 ? '<a class="tn-photo-link" href="#" data-photo-link="' + esc(d.photos_deep_link) + '">Thêm ảnh qua bot</a>' : '') +
        '<a class="tn-r" href="/v2/listings/' + id + '/post" data-go="/listings/' + id + '/post">' + I.doc(22) + '<span class="tn-r__t"><b>Bài đăng</b></span>' + ((d.post_langs || []).length ? '<span class="tn-r__v">' + esc(d.post_langs.map(function (x) { return langs[x] || x; }).join(', ')) + '</span>' : '') + I.chevron(16) + '</a>' +
        '<button type="button" class="tn-r tn-r--act" data-copy-link>' + I.link(22) + '<span class="tn-r__t"><b>Sao chép link</b><small>Dán vào Zalo, WhatsApp</small></span></button></div>';
      var actBlock = activityBlock(d.activity);
      h += UI.sec('Hoạt động').replace('<div class="tn-sec"', '<div data-act-sec' + (actBlock ? '' : ' hidden') + ' class="tn-sec"').replace('tn-sec', 'tn-sec tn-sec--gap') + actBlock + '<div data-bookings hidden><div data-bk></div></div>';
    }
    if (d.map) {
      var mapRoad = String(d.address || '').replace(/^\s*\d+[A-Za-z]?[-/]?\d*\s+/, '');
      var mapLabel = d.map.label + (mapRoad ? ' · ' + mapRoad : '');
      h += '<section class="tn-card tn-map" data-map-level="' + esc(d.map.level) + '"><a class="tn-map__media" href="' + esc(d.map.maps_url) + '" target="_blank" rel="noopener noreferrer"><img src="' + esc(mapImageUrl(d.map)) + '" data-map-url-light="' + esc(d.map.url) + '" data-map-url-dark="' + esc(d.map.url_dark) + '" alt="' + esc(d.map.label) + '" onerror="this.closest(\'.tn-map\').remove()"><span class="tn-map__chip">' + UI.ICON.pin(16) + esc(mapLabel) + '</span></a><a class="tn-map__link" href="' + esc(d.map.maps_url) + '" target="_blank" rel="noopener noreferrer">' + UI.ICON.pin(22) + '<b>Mở Google Maps</b><span class="tn-map__chev">' + UI.ICON.chevron(16) + '</span></a></section>';
    }
    if ((d.amenities || []).length) h += UI.sec('Tiện ích') + '<div class="tn-card tn-tagbox tn-tagbox--amenities">' + d.amenities.map(function (x) { var auto = (d.amenities_auto || []).indexOf(x) >= 0; return '<span class="tn-am"' + (auto ? ' data-auto="1"' : '') + '>' + UI.amenityIcon(x) + esc(x) + '</span>'; }).join('') + '</div>' + ((d.amenities_auto || []).length ? '<p class="tn-hint tn-am-note">Các mục có viền nét đứt do em tự đọc từ tin. Nếu chưa đúng, anh/chị có thể gỡ trong phần Sửa thông tin.</p>' : '');
    if ((d.highlights || []).length) h += UI.sec('Điểm nổi bật') + '<div class="tn-card tn-tagbox tn-tagbox--highlights">' + d.highlights.map(function (x) { return '<span class="tn-tg tn-tg--hl">' + esc(x) + '</span>'; }).join('') + '</div>';
    function r(icon, label, field, value) {
      var v = detailValue(d, field, value, label); if (!v) return '';
      var add = v.missing && options.mode === 'broker';
      if (field === 'price_vnd' && !v.missing && options.mode === 'broker')   /* chạm hàng Giá mở bảng nhập giá mới (cùng đường PUT /api/listing/<id> như form Sửa) */
        return UI.row({ btn:'data-price-edit', icon:icon, label:label, val:v.value, attrs:' data-field="price_vnd" data-icon="' + esc(icon) + '"' });
      return UI.row({ btn:add ? 'data-edit-path="/listings/' + id + '/edit" data-edit-field="' + esc(field) + '"' : '', icon:icon, label:label,
        val:v.missing ? (add ? '+ Chưa có' : 'Chưa có') : v.value, valAttrs:add ? ' data-missing="true"' : '',
        attrs:' data-field="' + esc(field) + '" data-icon="' + esc(icon) + '"' });
    }
    var area = UI.areaLabel(d), areaV = detailValue(d, 'ward', area, 'Khu vực');
    var posRows = r('pin','Địa chỉ','street',d.address) + (d.house_number ? r('pin','Số nhà','house_number',d.house_number) : '') + r('map','Khu vực','ward',area) + r('building','Tòa nhà','building_name',d.building_name) + r('door','Căn số','unit_number',d.unit_number) + r('home','Loại nhà','property_type',d.labels && d.labels.property_type || fmtType(d.property_type)) + r('compass','Hướng ban công','balcony_direction',fmtDirection(d.balcony_direction)) + r('eye','View','view',(d.view_labels || []).join(', ')) +
      (pt === 'apartment' || pt === 'studio' ? r('stairs','Tầng','floor_number',d.floor_number != null ? d.floor_number : '') : '') +
      (pt === 'house' || pt === 'villa' ? r('pin','Hẻm/mặt tiền','alley_info',d.alley_label || d.alley_info || '') + r('stairs','Số tầng nhà','house_floors',d.house_floors != null ? d.house_floors + ' tầng' : '') : '');
    if (d.map_hint) posRows += '<p class="tn-map-hint">' + esc(d.map_hint.text) + '</p>';
    var terms = r('wallet','Giá thuê','price_vnd',fmtFullMoney(d.price_vnd)) + r('calendar','Có thể vào ở từ','available_from',(d.availability && d.availability.label) || fmtIso(d.available_from)) + r('clock','Thuê tối thiểu','min_lease_months',d.min_lease_months ? d.min_lease_months + ' tháng' : '') + r('paw','Nuôi thú cưng','pet_policy',d.labels && d.labels.pet_policy || '') + r('lock','Tiền cọc','deposit_months',d.deposit_months ? d.deposit_months + ' tháng' : '');
    function cost(icon, label, field, value) {
      var v = detailValue(d, field, value, label) || { value:'Chưa có', missing:true };
      var add = v.missing && options.mode === 'broker';
      return UI.row({ btn:add ? 'data-edit-path="/listings/' + id + '/edit" data-edit-field="' + esc(field) + '"' : '', icon:icon, label:label,
        val:v.missing ? (add ? '+ Chưa có' : 'Chưa có') : v.value, valAttrs:add ? ' data-missing="true"' : '',
        attrs:' data-field="' + esc(field) + '" data-icon="' + esc(icon) + '"' });
    }
    var costRows = [cost('bolt','Điện','electricity_price',money(d.electricity_price, unitLabel(d, 'electricity_unit'))), cost('droplet','Nước','water_price',money(d.water_price, unitLabel(d, 'water_unit'))), cost('receipt','Phí quản lý','management_fee',money(d.management_fee))];
    h += UI.sec('Thông tin thêm') + (posRows ? '<div class="tn-subhead">Vị trí</div>' + UI.rows([posRows]) : '') + (terms ? '<div class="tn-subhead">Điều kiện thuê</div>' + UI.rows([terms]) : '') + (costRows.length ? '<div class="tn-subhead">Chi phí hằng tháng</div>' + UI.rows(costRows) : '');
    var descView = d.description_view || { kind: cleanLabel(d.description) ? 'description' : 'none', text: d.description || '', confirmed: true };
    var desc = { missing: descView.kind === 'none', value: descView.text || '' };
    var descAdd = desc.missing && options.mode === 'broker', descTag = descAdd ? 'button' : 'div';
    var descNote = descView.kind === 'post' ? '<div class="tn-hint">Đây là bài đăng đã lưu</div>' :
      (descView.kind === 'description' && descView.confirmed === false ? '<div class="tn-hint" data-desc-unconfirmed>Khách chưa thấy mô tả này. Mở Sửa, bấm Cho khách thấy.</div>' : '');
    h += UI.sec('Mô tả') + '<' + descTag + ' class="tn-card tn-description' + (desc.missing ? (descAdd ? ' tn-description--add' : ' is-missing') : '') + '" data-desc-kind="' + esc(descView.kind) + '"' +
      (descAdd ? ' type="button" data-edit-path="/listings/' + id + '/edit" data-edit-field="description" data-field="description"' : '') +
      '><div data-desc>' + esc(desc.missing ? (descAdd ? '+ Chưa có' : 'Chưa có') : desc.value) + '</div>' + descNote + '<button type="button" data-more hidden>Xem thêm</button></' + descTag + '>';
    if (options.mode === 'broker' && cleanLabel(d.private_note)) h += UI.sec('Ghi chú riêng') + '<div class="tn-private">' + I.lock(16) + '<div><b>Chỉ môi giới xem được</b><span>' + esc(d.private_note) + '</span></div></div>';
    return h + '</div>';
  }

  App.route('/listings/:id', 'TrueNest', function (ctx) {
    var id = ctx.params.id, el = ctx.el, listing = null, busy = false, copyBusy = false, viewer = null;
    el.innerHTML = '<div class="tn-page"><div id="d-body" style="padding-top:12px"></div></div>';
    var body = el.querySelector('#d-body');
    UI.bindCalls(body);

    function share() {
      if (!listing || busy) return;
      App.go('/send/clients', { ids: String(id) });
    }
    function book() { if (listing) bookSheet(id, titleOf(listing)); }

    function bindGalleryCounters(root) {
      Array.prototype.slice.call(root.querySelectorAll('.tn-gallery__track')).forEach(function (track) {
        var count = track.parentNode.querySelector('.tn-gallery__count');
        if (!count) return;
        function update() {
          var total = track.children.length, width = track.clientWidth || 1;
          count.textContent = (Math.min(total, Math.max(1, Math.round(track.scrollLeft / width) + 1))) + '/' + total;
        }
        track.addEventListener('scroll', update, { passive: true }); update();
      });
    }

    function openViewer() {
      if (!listing || viewer) return;
      viewer = document.createElement('div');
      viewer.className = 'tn-viewer'; viewer.setAttribute('role', 'dialog'); viewer.setAttribute('aria-modal', 'true'); viewer.setAttribute('aria-label', 'Xem ảnh căn');
      viewer.innerHTML = UI.listingGallery(listing, 'tn-viewer__gallery', UI.listingStatus(listing), true);
      document.body.appendChild(viewer);
      bindGalleryCounters(viewer);
      PF.setBack(closeViewer);
      var startX = 0, startY = 0, moved = false;
      viewer.addEventListener('pointerdown', function (e) { startX = e.clientX; startY = e.clientY; moved = false; });
      viewer.addEventListener('pointermove', function (e) { if (Math.abs(e.clientX - startX) > 8 || Math.abs(e.clientY - startY) > 8) moved = true; });
      viewer.addEventListener('click', function () { if (!moved) closeViewer(); });
    }
    function closeViewer() {
      if (!viewer) return;
      if (viewer.parentNode) viewer.parentNode.removeChild(viewer);
      viewer = null; App.refreshChrome();
    }

    function render(data) {
      return renderDetail(data[0], { mode: 'broker', tier: data[1].tier });
    }
    var activeTip = null, tipTrigger = null;
    function closeTip() {
      if (activeTip && activeTip.parentNode) activeTip.parentNode.removeChild(activeTip);
      activeTip = null; tipTrigger = null;
    }
    function openTip(trigger) {
      if (tipTrigger === trigger) { closeTip(); return; }
      closeTip();
      var pop = document.createElement('span'), rect = trigger.getBoundingClientRect();
      pop.className = 'tn-tip'; pop.textContent = trigger.getAttribute('data-tip');
      pop.style.position = 'fixed'; pop.style.visibility = 'hidden'; pop.style.left = '8px'; pop.style.top = '8px';
      body.appendChild(pop);
      var width = pop.offsetWidth || 240, height = pop.offsetHeight || 40;
      var left = Math.max(8, Math.min((window.innerWidth || 390) - width - 8,
                                      rect.left + rect.width / 2 - width / 2));
      var top = rect.bottom + 6;
      if (top + height > (window.innerHeight || 844) - 8) top = Math.max(8, rect.top - height - 6);
      pop.style.left = Math.round(left) + 'px'; pop.style.top = Math.round(top) + 'px'; pop.style.visibility = '';
      activeTip = pop; tipTrigger = trigger;
    }
    function onTipKey(e) { if (e.key === 'Escape') closeTip(); }
    if (window.addEventListener) window.addEventListener('scroll', closeTip, true);
    if (typeof document !== 'undefined' && document.addEventListener) document.addEventListener('keydown', onTipKey);
    body.addEventListener('click', function (e) {
      if (activeTip && !activeTip.contains(e.target) && !e.target.closest('[data-tip]')) closeTip();
      var copy = e.target.closest('[data-copy-link]');
      if (copy) {
        if (copyBusy) return;
        copyBusy = true; PF.haptic.tap();
        API.listingLink(id).then(function (r) {
          return PF.copyText(r.url).then(function (ok) {
            copyBusy = false;
            if (ok) { PF.haptic.success(); UI.toast('Đã chép link'); return; }
            PF.haptic.error();
            UI.sheet('Link của căn', function (box) {
              box.innerHTML = '<textarea class="tn-input tn-input--link" readonly rows="2" data-copy-link-url>' + esc(r.url) + '</textarea><p class="tn-hint">Nhấn giữ để sao chép</p>';
              var input = box.querySelector('[data-copy-link-url]');
              input.addEventListener('focus', function () { input.select(); }); input.style.height = 'auto'; input.style.height = input.scrollHeight + 'px'; input.focus(); input.select();
            });
          });
        }, function (err) { copyBusy = false; if (err && err.code === 'avail_cancelled') return; PF.haptic.error(); UI.toast(UI.errorText(err)); });
        return;
      }
      if (e.target.closest('[data-price-edit]') && listing) { PF.haptic.tap(); priceSheet(listing, function () { handle.reload(); }); return; }
      var edit = e.target.closest('[data-edit-field]');
      if (edit) {
        e.preventDefault(); e.stopPropagation(); PF.haptic.select();
        var field = edit.getAttribute('data-edit-field');
        var editPath = '/listings/' + String(id) + '/edit';
        App.go(editPath, { field: field });
        try {
          var editQuery = ['field=' + encodeURIComponent(field)];
          ['demo', 'broker_id'].forEach(function (key) { var value = PF.query(key); if (value) editQuery.push(key + '=' + encodeURIComponent(value)); });
          window.history.replaceState(window.history.state, '', '/v2' + editPath + '?' + editQuery.join('&'));
        } catch (err) { /* route đã mở; URL phụ thuộc nền tảng nếu History API không có */ }
        return;
      }
      var dup = e.target.closest('[data-act="dup-cx"]');
      if (dup && listing) { App.go('/canxem/draft/' + encodeURIComponent(listing.id)); return; }
      var quality = e.target.closest('[data-act="quality"]');
      if (quality && listing) {
        UI.sheet('Vì sao ' + Math.round(Number(listing.quality_score) || 0) + '/100', function (sheet) {
          sheet.innerHTML = qualitySheetHtml(listing.quality_rows, listing.quality_score, listing.recommended);
        }); return;
      }
      var thumb = e.target.closest('[data-thumb]');
      if (thumb) { var track = body.querySelector('.tn-gallery__track'); if (track) track.scrollTo({ left: Number(thumb.getAttribute('data-thumb')) * track.clientWidth, behavior: 'smooth' }); return; }
      var collapse = e.target.closest('[data-collapse]');
      if (collapse) { var cb = body.querySelector('[data-body="' + collapse.getAttribute('data-collapse') + '"]'); if (cb) { cb.hidden = !cb.hidden; collapse.classList.toggle('is-open', !cb.hidden); } return; }
      var more = e.target.closest('[data-more]');
      if (more) { var box = more.closest('.tn-description'); box.classList.toggle('is-open'); more.textContent = box.classList.contains('is-open') ? 'Thu gọn' : 'Xem thêm'; return; }
      var tip = e.target.closest('[data-tip]');
      if (tip) { openTip(tip); return; }
      if (listing && e.target.closest('[data-gallery]') && (listing.photos || []).some(function (entry) { return entry && entry.web_url; })) { openViewer(); return; }
      var sb = e.target.closest('[data-act="status"]');
      if (sb && listing) {
        PF.haptic.tap();
        statusSheet({ id: id, status: listing.status }, function () {
          API.listing(id).then(function (d) {
            if (d.status === 'deleted') { App.back(); return; }
            handle.reload();
          }, function (e) {
            /* STAGEFIX (Khanh 16/11): a deleted home answers 404; go back instead of a
               "not found" page that still shows Gửi cho khách / Hẹn xem. */
            if (e && e.status === 404) { App.back(); return; }
            handle.reload();
          });
        });
        return;
      }
    }, { notFound: 'listings' });
    function bookingRows(r) {
      var list = r.items || [];
      if (!list.length) return '';
      return UI.rows(list.map(function (b) {
        var sub = [];
        if (b.preferred_date) sub.push('muốn xem ' + b.preferred_date);
        if (b.created_at) sub.push('đặt ' + UI.fmtDate(b.created_at));
        if (b.note) sub.push(b.note);
        return UI.row({
          avatar: b.name || 'Khách', label: b.name || 'Khách', sub: sub.join(' · '),
          pill: b.phone ? '<button type="button" class="tn-ibtn" data-call="' + esc(b.phone) + '" aria-label="Gọi ' + esc(b.name || 'khách') + '">' + I.phone(20) + '</button>' : ''
        });
      }));
    }
    var handle = UI.load(body, function () {
      return Promise.all([API.listing(id), API.profile ? API.profile() : Promise.resolve({ tier: 'pro' })]);
    }, render, { what: 'căn này', notFound: 'listings', skeleton: detailSkeleton(), onError: function () {
        /* no home on screen -> no bottom buttons for it */
        listing = null; App.refreshChrome();
      }, onData: function (data) {
        var d = data[0], tier = data[1].tier;
        listing = d; ctx.setTitle('TrueNest'); App.refreshChrome();
        bindGalleryCounters(body);
        var desc = body.querySelector('.tn-description [data-desc]'), more = body.querySelector('.tn-description [data-more]');
        if (desc && more && desc.scrollHeight > desc.clientHeight) more.hidden = false;
        API.listingClients(id).then(function (matches) {
          var row = body.querySelector('[data-match-count]');
          if (row) row.textContent = (matches.count == null ? (matches.items || []).length : matches.count) + ' khách';
          var names = body.querySelector('[data-match-names]');
          if (names) names.textContent = (matches.items || []).slice(0, 2).map(function (x) { return (x.name || 'Khách') + (x.match_score != null ? ' hợp ' + Math.round(Number(x.match_score)) : ''); }).join(' · '); // display-only
        }, function () {
          /* Không giữ dấu chờ khi endpoint bị từ chối gói hoặc lỗi mạng. */
          var row = body.querySelector('[data-match-count]');
          if (row) row.remove();
        });
        var bk = body.querySelector('[data-bk]'), bookingBlock = body.querySelector('[data-bookings]'); if (!bk || !bookingBlock) return;
        UI.bindCalls(bk);
        API.shareBookings().then(function (r) {
          var items = (r.items || []).filter(function (b) { return b.listing_id === d.id; });
          if (!items.length) return;
          bookingBlock.hidden = false;
          var actSec = body.querySelector('[data-act-sec]'); if (actSec) actSec.hidden = false;
          bk.innerHTML = UI.sec('Khách đặt xem qua link', '<span class="tn-sec__n">' + items.length + ' lượt</span>') + bookingRows({ items: items });
        }, function () { bookingBlock.hidden = true; });
      } });
    return {
      buttons: function () {
        if (!listing) return {};
        return {
          main: { text: 'Gửi cho khách', onClick: share, disabled: busy, loading: busy },
          secondary: { text: 'Hẹn xem', onClick: book }
        };
      },
      onHide: function () { closeTip(); closeViewer(); },
      destroy: function () { closeTip(); closeViewer(); if (window.removeEventListener) window.removeEventListener('scroll', closeTip, true); if (typeof document !== 'undefined' && document.removeEventListener) document.removeEventListener('keydown', onTipKey); }
    };
  });
})();
