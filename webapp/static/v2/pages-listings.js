/* TrueNest v2 - "Căn hộ": danh sách (tìm, lọc, thẻ có Gọi / Chia sẻ / Đặt lịch) và chi tiết căn.
 * Dựng bằng thành phần dùng chung của ui2.js theo UI/mock3-listings-2026-10-17.html (thẻ căn, chip, lưới thông số, vòng điểm).
 * Trường dùng (GET /api/listings, listing_summary):
 *   id, title, price_vnd, bedrooms, bedroom_label, area_m2, bathrooms, district, status, photo_count, photo_urls,
 *   has_post, created_at, updated_at, confirmed_at, quality_score, amenities, highlights; status_counts ở gốc phản hồi.
 * Chi tiết (GET /api/listing/<id>) thêm: phone, address, furnishing, available_from, deposit_months, min_lease_months,
 *   electricity_price, water_price, management_fee, floor_number, view, pet_friendly, quality_missing.
 * Bộ lọc, ô tìm và vị trí cuộn được giữ khi vào chi tiết rồi quay lại vì router giữ nguyên DOM của trang.
 */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, I = UI.ICON, esc = UI.esc;

  var PAGE = 100;               // server giới hạn tối đa 100 căn / lượt
  var STATUS_LABEL = { submitted: 'Còn trống', rented: 'Đã thuê' };
  var BED_LABEL = { studio: 'Studio', '1': '1PN', '2': '2PN', '3+': '3PN trở lên' };
  var FURN = { full: 'Đầy đủ', basic: 'Cơ bản', none: 'Trống', fully_furnished: 'Đầy đủ', semi_furnished: 'Cơ bản', unfurnished: 'Trống' };

  var cleanLabel = UI.cleanLabel, titleOf = UI.listingTitle;

  /* ---------- hành động dùng chung (thẻ + chi tiết) ---------- */
  function shareLink(url, text) {
    if (PF.openTelegramShare(url, text)) return;
    if (navigator.share) { navigator.share({ title: text, url: url }).catch(function () {}); }
    else if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(function () { UI.toast('Đã sao chép liên kết'); }, function () { UI.toast(url); });
    } else { UI.toast(url); }
  }
  function shareListing(id, title, done) {
    API.createShare({ listing_ids: [id], title: title }).then(function (r) {
      if (done) done(); PF.haptic.success(); shareLink(r.url, title);
    }, function (er) { if (done) done(); PF.haptic.error(); UI.toast(er.message || 'Không tạo được liên kết chia sẻ'); });
  }
  function callListing(id, done) {
    API.listing(id).then(function (d) {
      if (done) done();
      if (!UI.callPhone(d.phone)) UI.toast('Căn này chưa có số chủ nhà');
    }, function (er) { if (done) done(); UI.toast(er.message || 'Không lấy được số chủ nhà'); });
  }
  function bookSheet(id, title) {
    var head = '<p class="row-card__sub" style="margin-bottom:var(--s-3)">' + esc(title) + '</p>';
    UI.sheet('Đặt lịch xem', function (body, sh) {
      body.innerHTML = head + UI.skeleton(2, 56);
      API.clients().then(function (data) {
        var clients = data.clients || [];
        if (!clients.length) { body.innerHTML = head + UI.msg('users', 'Chưa có khách nào', 'Thêm khách trước khi đặt lịch xem.'); return; }
        body.innerHTML = head +
          '<div class="field"><label for="b-client">Khách</label><select id="b-client">' +
          clients.map(function (c) { return '<option value="' + esc(c.id) + '">' + esc(c.name) + '</option>'; }).join('') + '</select></div>' +
          '<div class="field"><label for="b-when">Thời gian</label><input type="datetime-local" id="b-when"></div>' +
          '<div class="field"><label for="b-note">Ghi chú</label><textarea id="b-note" rows="2"></textarea></div>' +
          '<p class="form-error" id="b-err" role="alert" hidden></p>' +
          '<div class="sheet__actions"><button type="button" class="btn" id="b-cancel">Huỷ</button><button type="button" class="btn btn--primary" id="b-ok">Đặt lịch</button></div>';
        body.querySelector('#b-cancel').addEventListener('click', sh.close);
        body.querySelector('#b-ok').addEventListener('click', function () {
          var sel = body.querySelector('#b-client'), when = body.querySelector('#b-when').value, err = body.querySelector('#b-err'), btn = this;
          var ts = when ? Math.floor(new Date(when).getTime() / 1000) : NaN;
          if (!isFinite(ts)) { err.textContent = 'Chọn thời gian xem.'; err.hidden = false; return; }
          btn.disabled = true; err.hidden = true;
          API.createViewing({
            client_id: sel.value, client_name: sel.options[sel.selectedIndex].text, listing_ids: [id],
            scheduled_at: ts, notes: body.querySelector('#b-note').value.trim()
          }).then(function () { PF.haptic.success(); sh.close(); UI.toast('Đã đặt lịch xem'); },
            function (e) { btn.disabled = false; PF.haptic.error(); err.textContent = e.message || 'Không đặt được lịch.'; err.hidden = false; });
        });
      }, function (e) { body.innerHTML = head + UI.errorState(e, 'danh sách khách'); });
    });
  }

  /* ---------- danh sách (theo UI/mock3-listings-2026-10-17.html) ---------- */
  var QUICK = [
    { k: 'status', v: 'submitted', label: 'Còn trống' },
    { k: 'pet', v: '1', label: 'Pet friendly' },
    { k: 'status', v: 'rented', label: 'Đã thuê' }
  ];

  App.route('/listings', function (ctx) {
    var el = ctx.el;
    var state = { q: '', status: '', bedrooms: '', district: '', minPrice: '', maxPrice: '', pet: false };
    var items = [], total = 0, loading = false, seq = 0, districts = {};

    el.innerHTML =
      '<div class="tn-page">' +
      '<h1 class="sr-only">Căn hộ</h1>' +
      '<div class="tn-sb"><label class="tn-search">' + I.search(18) +
      '<input type="search" id="search" aria-label="Tìm theo tên hoặc khu vực" placeholder="Tìm theo tên, khu vực…" autocomplete="off" enterkeyhint="search"></label>' +
      '<button type="button" class="tn-sq" id="filter-btn" aria-label="Bộ lọc">' + I.sliders(20) + '<span class="tn-sq__n" id="filter-badge" hidden></span></button></div>' +
      '<div class="tn-chips" id="chips"></div>' +
      '<div class="tn-count"><span id="l-sum"></span><a class="tn-btn tn-btn--soft tn-btn--sm" href="/v2/listings/new" data-go="/listings/new">' + I.plus(16) + 'Thêm căn</a></div>' +
      '<div id="listings-list" aria-live="polite"></div><div class="tn-foot" id="l-foot"></div></div>';
    var $ = function (id) { return el.querySelector('#' + id); };
    var listEl = $('listings-list'), chipsEl = $('chips'), badgeEl = $('filter-badge'), filterBtn = $('filter-btn'), searchEl = $('search'), footEl = $('l-foot');

    function activeChips() {
      var c = [];
      if (state.status) c.push({ key: 'status', label: STATUS_LABEL[state.status] || state.status });
      if (state.bedrooms) c.push({ key: 'bedrooms', label: BED_LABEL[state.bedrooms] || state.bedrooms });
      if (state.district) c.push({ key: 'district', label: state.district });
      if (state.minPrice || state.maxPrice) {
        var lo = state.minPrice, hi = state.maxPrice;
        c.push({ key: 'price', label: lo && hi ? lo + ' – ' + hi + ' tr/tháng' : lo ? 'Từ ' + lo + ' tr/tháng' : 'Đến ' + hi + ' tr/tháng' });
      }
      if (state.pet) c.push({ key: 'pet', label: 'Pet friendly' });
      return c;
    }
    function renderChips() {
      var chips = activeChips(), h = '';
      chips.forEach(function (c) {
        h += UI.chip(c.label, { on: true, x: true, attrs: 'data-k="' + c.key + '" aria-label="Bỏ lọc ' + esc(c.label) + '"' });
      });
      QUICK.forEach(function (q) {
        var on = q.k === 'pet' ? state.pet : state.status === q.v;
        if (!on) h += UI.chip(q.label, { attrs: 'data-q="' + q.k + '" data-v="' + q.v + '" aria-label="Lọc ' + esc(q.label) + '"' });
      });
      if (chips.length > 1) h += '<button type="button" class="tn-chip" id="chips-clear">Xoá tất cả</button>';
      chipsEl.innerHTML = h;
      badgeEl.hidden = chips.length === 0;
      badgeEl.textContent = chips.length;
      filterBtn.setAttribute('aria-label', chips.length ? 'Bộ lọc, ' + chips.length + ' đang chọn' : 'Bộ lọc');
    }
    function setCount() {
      var sum = $('l-sum'), filtered = activeChips().length > 0 || state.q.trim();
      sum.innerHTML = total ? '<b>' + total + ' căn</b>' + (filtered ? ' khớp bộ lọc' : '') : '';
      footEl.textContent = items.length ? 'Hiển thị ' + items.length + ' / ' + total + ' căn' : '';
    }
    function clearKey(k) {
      if (k === 'price') { state.minPrice = ''; state.maxPrice = ''; } else if (k === 'pet') state.pet = false; else state[k] = '';
    }
    chipsEl.addEventListener('click', function (e) {
      var b = e.target.closest('.tn-chip'); if (!b) return;
      PF.haptic.select();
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
          seg('Tình trạng', 'status', [['submitted', 'Còn trống'], ['rented', 'Đã thuê']]) +
          seg('Phòng ngủ', 'bedrooms', [['studio', 'Studio'], ['1', '1PN'], ['2', '2PN'], ['3+', '3PN+']]) +
          (dOpts.length ? seg('Khu vực', 'district', dOpts) : '') +
          '<div class="field"><span class="field__label">Giá thuê (triệu/tháng)</span><div class="range">' +
          '<input type="number" id="f-min" inputmode="decimal" min="0" step="0.5" placeholder="Từ" aria-label="Giá từ, triệu mỗi tháng" value="' + esc(state.minPrice) + '"> – ' +
          '<input type="number" id="f-max" inputmode="decimal" min="0" step="0.5" placeholder="Đến" aria-label="Giá đến, triệu mỗi tháng" value="' + esc(state.maxPrice) + '"></div></div>' +
          '<div class="field"><span class="field__label">Khác</span><div class="seg"><button type="button" id="f-pet" aria-pressed="' + state.pet + '">Pet friendly</button></div></div>' +
          '<div class="sheet__actions"><button type="button" class="btn" id="f-reset">Xoá bộ lọc</button><button type="button" class="btn btn--primary" id="f-apply">Áp dụng</button></div>';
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
        pet_friendly: state.pet ? 'true' : '', limit: PAGE, offset: offset || 0
      };
    }
    function render() {
      renderChips();
      if (!items.length) {
        var filtered = activeChips().length > 0 || state.q.trim();
        listEl.innerHTML = filtered
          ? UI.emptyState('search', 'Không có căn nào khớp', 'Thử bỏ bớt bộ lọc hoặc đổi từ khoá.')
          : UI.emptyState('building', 'Chưa có căn nào', 'Thêm căn đầu tiên bằng cách gửi tin cho bot, hoặc nhập trực tiếp tại đây.',
            '<a class="tn-btn" href="/v2/listings/new" data-go="/listings/new">' + I.plus(16) + 'Thêm căn</a>');
      } else {
        listEl.innerHTML = '<div class="tn-list">' + items.map(UI.listingCard).join('') +
          (items.length < total ? '<button type="button" class="tn-more" data-more>Xem thêm (' + (total - items.length) + ' căn)</button>' : '') + '</div>';
      }
      setCount();
    }
    function absorb(data) { (data.items || []).forEach(function (l) { if (l.district) districts[l.district] = 1; }); }

    function reload() {
      var my = ++seq;
      renderChips(); items = []; total = 0; setCount();
      listEl.innerHTML = UI.listingSkeleton(3);
      loading = true;
      return API.listings(params(0)).then(function (data) {
        if (my !== seq) return;
        items = data.items || []; total = Number(data.total); if (!isFinite(total)) total = items.length;
        absorb(data); loading = false; render();
      }, function (e) {
        if (my !== seq) return;
        loading = false; items = []; total = 0; setCount();
        listEl.innerHTML = UI.errorState(e, 'danh sách căn');
      });
    }
    function loadMore() {
      if (loading) return; loading = true;
      var my = seq;
      API.listings(params(items.length)).then(function (data) {
        if (my !== seq) return;
        items = items.concat(data.items || []); absorb(data); loading = false; render();
      }, function (e) { loading = false; UI.toast(e.message || 'Không tải thêm được'); });
    }

    listEl.addEventListener('click', function (e) {
      if (e.target.closest('[data-retry]')) { PF.haptic.tap(); return reload(); }
      if (e.target.closest('[data-more]')) return loadMore();
      var btn = e.target.closest('[data-act]'); if (!btn) return;
      var card = btn.closest('.tn-lc'), id = card.getAttribute('data-id'), title = card.getAttribute('data-title');
      PF.haptic.tap();
      var act = btn.getAttribute('data-act');
      var done = function () { btn.disabled = false; };
      if (act === 'call') { btn.disabled = true; callListing(id, done); }
      else if (act === 'share') { btn.disabled = true; shareListing(id, title, done); }
      else if (act === 'book') bookSheet(id, title);
    });

    var timer = null;
    searchEl.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(function () { state.q = searchEl.value; reload(); }, 300);
    });
    searchEl.addEventListener('keydown', function (e) { if (e.key === 'Enter') { clearTimeout(timer); state.q = searchEl.value; reload(); searchEl.blur(); } });

    reload();
    return { buttons: function () { return {}; } };
  });

  /* ---------- chi tiết căn ---------- */
  function money(v) {
    if (v == null || v === '') return '';
    var n = Number(v);
    return isFinite(n) && n >= 1000 ? n.toLocaleString('vi-VN') + 'đ' : String(v);
  }
  function fmtIso(v) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(v || ''));
    return m ? m[3] + '/' + m[2] + '/' + m[1] : (v ? String(v) : '');
  }
  function detailSkeleton() {
    return '<div role="status" aria-label="Đang tải">' + UI.sb('100%', 190, 'border-radius:14px') +
      '<div class="tn-dhead">' + UI.sb('40%', 30) + UI.sb('75%', 22, 'margin-top:6px') + UI.sb('55%', 14, 'margin-top:6px') + '</div>' +
      '<div class="tn-rows" style="margin-top:14px"><div class="tn-row">' + UI.sb('30px', 30, 'border-radius:9px') + '<span class="tn-row__lb">' + UI.sb('35%', 14) + UI.sb('50%', 12, 'margin-top:6px') + '</span></div></div>' +
      '<div class="tn-spec" style="margin-top:14px">' + [1, 2, 3].map(function () { return '<div class="tn-spec__it">' + UI.sb('28px', 28, 'border-radius:9px') + UI.sb('60%', 12) + UI.sb('80%', 16) + '</div>'; }).join('') + '</div></div>';
  }

  App.route('/listings/:id', function (ctx) {
    var id = ctx.params.id, el = ctx.el, listing = null, busy = false;
    el.innerHTML = '<div class="tn-page"><div id="d-body" style="padding-top:12px"></div></div>';
    var body = el.querySelector('#d-body');

    function share() {
      if (!listing || busy) return;
      busy = true; App.refreshChrome();
      shareListing(id, titleOf(listing), function () { busy = false; App.refreshChrome(); });
    }
    function book() { if (listing) bookSheet(id, titleOf(listing)); }

    function render(d) {
      var st = UI.listingStatus(d), title = titleOf(d), price = UI.fmtPrice(d.price_vnd), eid = encodeURIComponent(id);
      var when = d.updated_at ? 'Cập nhật ' + UI.ago(d.updated_at) : (d.created_at ? 'Đăng ' + UI.ago(d.created_at) : '');
      var where = [d.address, d.district].filter(Boolean).join(', ');
      var furn = FURN[d.furnishing] || (d.furnishing ? String(d.furnishing) : '');
      var score = Math.round(Number(d.quality_score) || 0);

      var h = UI.listingPhoto(d, 'tn-hero', st);
      h += '<div class="tn-dhead">' + (price ? '<div class="tn-price">' + esc(price) + ' <small>/tháng</small></div>' : '<div class="tn-price tn-price--none">Chưa có giá</div>') +
        '<h1>' + esc(title) + '</h1>' + (where ? '<div class="tn-addr">' + I.pin(13) + '<span>' + esc(where) + '</span></div>' : '') +
        '<div class="tn-meta">' + UI.pill(st.label, st.key) + (when ? '<span>' + esc(when) + '</span>' : '') + '</div></div>';

      /* liên hệ chủ nhà: số hiện rõ, chọn/sao chép được; nút Gọi nằm cùng dòng */
      h += '<div class="tn-rows" style="margin-top:14px">' + UI.row({
        icon: 'phone', acc: 'green', label: 'Chủ nhà', sub: d.phone || 'Chưa có số điện thoại',
        pill: d.phone ? '<button type="button" class="tn-btn tn-btn--soft" data-tile="call" aria-label="Gọi chủ nhà">' + I.phone(16) + 'Gọi</button>' : ''
      }) + '</div>';

      var specs = [
        ['bed', 'blue', 'Phòng ngủ', cleanLabel(d.bedroom_label)],
        ['bath', 'teal', 'Phòng tắm', d.bathrooms ? d.bathrooms + ' WC' : ''],
        ['area', 'purple', 'Diện tích', d.area_m2 ? d.area_m2 + ' m²' : ''],
        ['sofa', 'orange', 'Nội thất', furn],
        ['stairs', 'green', 'Tầng', d.floor_number ? String(d.floor_number) : ''],
        ['eye', 'red', 'View', d.view ? String(d.view) : '']
      ].filter(function (x) { return x[3]; }).slice(0, 6).map(function (x) { return { icon: x[0], acc: x[1], label: x[2], value: x[3] }; });
      if (specs.length) h += UI.sec('Thông số') + UI.specGrid(specs);

      var terms = [
        ['calendar', 'blue', 'Ngày trống', fmtIso(d.available_from)],
        ['card', 'green', 'Đặt cọc', d.deposit_months ? d.deposit_months + ' tháng' : ''],
        ['clock', 'purple', 'Thuê tối thiểu', d.min_lease_months ? d.min_lease_months + ' tháng' : ''],
        ['wrench', 'orange', 'Giá điện', money(d.electricity_price)],
        ['waves', 'teal', 'Giá nước', money(d.water_price)],
        ['building', 'blue', 'Phí quản lý', money(d.management_fee)],
        ['tag', 'red', 'Thú cưng', d.pet_friendly === true ? 'Được' : d.pet_friendly === false ? 'Không' : '']
      ].filter(function (x) { return x[3]; });
      if (terms.length) h += UI.sec('Điều kiện thuê') + UI.rows(terms.map(function (x) { return UI.row({ icon: x[0], acc: x[1], label: x[2], val: x[3] }); }));

      var tags = [];
      (d.highlights || []).forEach(function (x, i) { tags.push('<span class="tn-tg tn-tg--hl">' + esc(x) + '</span>'); });
      (d.amenities || []).forEach(function (x) { tags.push('<span class="tn-tg">' + esc(x) + '</span>'); });
      if (tags.length) h += UI.sec('Điểm nổi bật và tiện ích') + '<div class="tn-card tn-tagbox">' + tags.join('') + '</div>';

      var miss = (d.quality_missing || []).slice(0, 3).join(', ');
      var scoreKey = score >= 80 ? 'open' : score >= 50 ? 'soon' : 'urgent';
      h += UI.sec('Chất lượng tin') + '<div class="tn-card tn-chart tn-chart--row">' +
        UI.donut({ segs: [{ key: scoreKey, v: score }, { key: 'rest', v: Math.max(100 - score, 0) }], center: score, centerLabel: '/100', aria: 'Điểm chất lượng tin ' + score + ' trên 100' }) +
        '<div class="tn-legend"><b>' + (miss ? 'Còn thiếu' : 'Tin đã đầy đủ') + '</b>' + (miss ? '<span class="tn-hint">' + esc(miss) + '</span>' : '') + '</div></div>';

      h += UI.sec('Bài đăng') + UI.rows([UI.row({ to: '/listings/' + eid + '/post', icon: 'doc', acc: 'blue', label: 'Bài đăng cho khách', val: d.has_post ? 'Đã có' : 'Chưa có' })]);
      h += UI.sec('Khách đặt xem qua trang chia sẻ') + '<div data-bk></div>';
      return h;
    }
    body.addEventListener('click', function (e) {
      var t = e.target.closest('[data-tile]');
      if (t) {
        PF.haptic.tap();
        if (listing && listing.phone) { if (!UI.callPhone(listing.phone)) UI.toast('Không mở được ứng dụng gọi điện'); }
        else { t.disabled = true; callListing(id, function () { t.disabled = false; }); }
      }
    });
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
    UI.load(body, function () { return API.listing(id); }, render,
      { what: 'căn này', skeleton: detailSkeleton(), onData: function (d) {
        listing = d; App.refreshChrome();
        var bk = body.querySelector('[data-bk]'); if (!bk) return;
        UI.bindCalls(bk);
        UI.load(bk, function () {
          return API.shareBookings().then(function (r) { return { items: (r.items || []).filter(function (b) { return b.listing_id === d.id; }) }; });
        }, bookingRows, {
          what: 'khách đặt xem', skeleton: '<div class="tn-rows" role="status" aria-label="Đang tải"><div class="tn-row">' + UI.sb('36px', 36, 'border-radius:50%') + '<span class="tn-row__lb">' + UI.sb('45%', 14) + UI.sb('70%', 12, 'margin-top:6px') + '</span></div></div>',
          empty: '<div class="tn-card">' + UI.note('calendar', 'Chưa có khách đặt xem căn này. Khi khách đặt lịch từ trang chia sẻ có căn này, họ hiện ở đây.') + '</div>'
        });
      } });
    return {
      buttons: function () {
        if (!listing) return {};
        return {
          main: { text: 'Gửi cho khách', onClick: share, disabled: busy, loading: busy },
          secondary: { text: 'Đặt lịch xem', onClick: book }
        };
      }
    };
  });
})();
