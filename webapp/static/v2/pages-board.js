/* XBROKER2 2C: "Đề xuất nhận được" - the poster's board for one cross-broker request.
 *   GET  /api/xbroker/<request>/board                 -> items[], contacts[], counts, request{state,days_left}
 *   POST /api/xbroker/<request>/shortlist|skip        { proposed_id, on }
 *   POST /api/xbroker/<request>/confirm               { proposed_ids }  -> opens the contact of every broker owning one
 *   POST /api/xbroker/<request>/close
 * Every rule lives on the server (db.xbroker_confirm); this file only draws. The server sends the street WITHOUT the
 * house number until the contact is open, so nothing here hides anything. Compare cards reuse the offer-compare classes
 * of the renter comparison (offers.css); their data builder is bound to the renter page closure, so the rows are drawn here. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var esc = UI.esc, I = UI.ICON;
  var FURN = { full: 'Đầy đủ', partial: 'Cơ bản', basic: 'Cơ bản', none: 'Trống' };
  var PETS = { allowed: 'Cho phép', ask: 'Hỏi chủ', negotiable: 'Hỏi chủ', not_allowed: 'Không' };

  function money(v) { return v ? UI.fmtPrice(v) : ''; }
  function bestIds(items, key, low) {
    var vals = items.map(function (i) { return i[key]; }).filter(function (v) { return v != null; });
    if (vals.length < 2) return {};
    var best = low ? Math.min.apply(null, vals) : Math.max.apply(null, vals), out = {};
    items.forEach(function (i) { if (i[key] === best) out[i.id] = true; });
    return out;
  }

  App.route('/xbroker/board/:id', 'TrueNest', function (ctx) {
    var id = ctx.params.id, data = null, view = 'list', busy = false, handle = null;
    ctx.el.innerHTML = UI.tnPage('Đề xuất nhận được', '<div data-body style="padding-top:12px"></div>');
    var body = ctx.el.querySelector('[data-body]');

    function picked() {
      return data ? data.items.filter(function (i) { return i.shortlisted && !i.confirmed && !i.rented; }) : [];
    }
    function photo(it) {
      return UI.listingPhoto({ id: it.id, photos: it.photo ? [{ web_url: it.photo, thumbnail: it.photo }] : [], photo_count: 0, quality_score: 0 }, 'tn-ph', { key: it.rented ? 'urgent' : 'open', label: '' }, true);
    }
    function place(it) {
      var line = [it.street, it.ward, it.district].filter(Boolean).join(', ');
      return line ? '<span class="tn-pk__f">' + I.pin(12) + esc(line) + '</span>' : '';
    }
    function card(it, canAct) {
      var who = 'Môi giới ' + it.label, tag = '';
      if (it.rented) tag = UI.pill('Đã thuê', 'urgent', 'alert');
      else if (it.confirmed) tag = UI.pill('Đã xác nhận', 'open', 'check');
      var acts = '';
      if (canAct && !it.rented && !it.confirmed) {
        acts = '<span class="xb-acts"><button type="button" class="tn-tb" data-short="' + esc(it.id) + '" aria-pressed="' + (it.shortlisted ? 'true' : 'false') + '">' +
          (it.shortlisted ? I.check(14) + ' Đã shortlist' : 'Shortlist') + '</button><button type="button" class="tn-tb xb-quiet" data-skip="' + esc(it.id) + '" aria-pressed="' + (it.skipped ? 'true' : 'false') + '">' +
          (it.skipped ? 'Đã bỏ qua' : 'Bỏ qua') + '</button></span>';
      }
      return '<article class="tn-card tn-pk xb-card' + (it.rented || it.skipped ? ' is-dim' : '') + '" data-xb-item="' + esc(it.id) + '"' + (it.rented ? ' data-rented' : '') + '>' +
        '<div class="tn-pk__main tn-pk__main--pad">' + photo(it) + '<span class="tn-pk__b">' +
        (it.price ? '<span class="tn-price">' + esc(it.price) + ' <small>/tháng</small></span>' : '<span class="tn-price tn-price--none">Chưa có giá</span>') +
        '<span class="tn-pk__t">' + esc(it.title) + '</span>' + place(it) +
        '<span class="tn-pk__m">' + (it.score != null ? '<b>Phù hợp ' + Math.round(it.score) + '</b>' : '') + '<span class="tn-hint">' + esc(it.confirmed ? '' : who) + '</span>' + tag + '</span>' + acts +
        '</span></div></article>';
    }
    function contactRows(d) {
      return '<div class="tn-rows">' + d.contacts.map(function (c) {
        var sub = ['Môi giới ' + c.label, c.username ? '@' + c.username : ''].filter(Boolean).join(' · ');
        return UI.row({ avatar: c.name || 'Môi giới', label: c.name || 'Môi giới ' + c.label, sub: (c.phone ? c.phone + ' · ' : '') + sub, pill: c.phone ? UI.callBtn(c.phone, c.name) : '' });
      }).join('') + '</div>';
    }
    function head(d) {
      var r = d.request, c = d.counts, open = d.contacts.length > 0;
      var line = c.proposed + ' căn từ ' + c.brokers + ' môi giới · ' + (open ? 'đã mở liên hệ' : 'liên hệ chưa mở');
      var left = r.state === 'open' ? 'Yêu cầu còn mở ' + r.days_left + ' ngày hoặc tới khi ' + UI.address() + ' đóng.' : (r.state === 'expired' ? 'Yêu cầu đã hết 7 ngày, chỉ xem được.' : 'Yêu cầu đã đóng, chỉ xem được.');
      return '<div class="tn-card tn-id"><div class="tn-id__top">' + UI.tile('link', 'blue', 44, 24) + '<div class="tn-id__t"><b>' + esc(r.client_name || 'Khách') + '</b><span class="tn-hint">' + esc(line) + '</span></div></div>' +
        UI.note('lock', open ? 'Số điện thoại hiện với môi giới của căn đã xác nhận; số nhà không hiện. Căn đã xác nhận không rút lại được.' + (r.state === 'open' ? '' : ' ' + left) : 'Tên và số điện thoại môi giới chỉ hiện sau khi ' + UI.address() + ' xác nhận (số nhà không hiện). ' + left) + '</div>';
    }
    function listView(d) {
      var canAct = d.can_act, h = head(d);
      if (!d.items.length) return h + UI.emptyState('building', 'Chưa ai đề xuất', 'Em báo ' + UI.address() + ' ngay khi có môi giới gửi căn.');
      var yes = d.items.filter(function (i) { return i.confirmed; }), rest = d.items.filter(function (i) { return !i.confirmed; });
      if (yes.length) {
        h += UI.sec(yes.length + ' căn đã xác nhận · ' + d.contacts.length + ' môi giới') + contactRows(d) + '<div class="tn-list">' + yes.map(function (i) { return card(i, canAct); }).join('') + '</div>';
        if (rest.length) h += UI.sec('Chưa xác nhận');
      }
      if (rest.length) h += '<div class="tn-list" data-xb-list>' + rest.map(function (i) { return card(i, canAct); }).join('') + '</div>';
      if (canAct) h += '<button type="button" class="tn-btn tn-btn--danger tn-btn--wide" style="margin-top:14px" data-close>Đóng yêu cầu</button>';
      return h;
    }
    function crow(kind, label, value, best) {
      var icons = { price: 'tag', fit: 'check', size: 'area', rooms: 'bed', deposit: 'lock', furn: 'sofa', pets: 'paw', avail: 'calendar', area: 'pin' };
      return '<div class="offer-compare__row" data-row="' + kind + '"' + (best ? ' data-best' : '') + '>' + I[icons[kind]](18) + '<span class="offer-compare__value"><small data-row-label>' + esc(label) +
        '</small><strong data-row-value>' + esc(value || '—') + '</strong></span>' + (best ? I.check(15) : '') + '</div>';
    }
    function compareView(d) {
      var list = picked();
      if (list.length < 2) return UI.emptyState('grid', 'Chọn ít nhất 2 căn để so sánh', 'Quay lại và shortlist thêm căn. Xác nhận 1 căn vẫn được từ màn danh sách.',
        '<button type="button" class="tn-btn" data-back>Quay lại</button>');
      var cheap = bestIds(list, 'price_vnd', true), fit = bestIds(list, 'score', false);
      return '<div class="offer-compare" data-compare-scroll><div class="offer-compare__table">' + list.map(function (it) {
        var rows = crow('price', 'Giá', it.price ? it.price + '/tháng' : '', cheap[it.id]) + crow('fit', 'Hợp', it.score != null ? String(Math.round(it.score)) : '', fit[it.id]) +
          crow('size', 'Diện tích', it.area_m2 ? it.area_m2 + ' m²' : '') + crow('rooms', 'Phòng', [it.bedroom_label, it.bathrooms != null ? it.bathrooms + 'WC' : ''].filter(Boolean).join(' · ')) +
          crow('deposit', 'Cọc', it.deposit_months != null ? it.deposit_months + ' tháng' : '') + crow('furn', 'Nội thất', FURN[it.furnishing]) + crow('pets', 'Thú cưng', PETS[it.pet_policy]) +
          crow('avail', 'Trống', it.availability && it.availability.label) + crow('area', 'Khu', [it.street, it.district].filter(Boolean).join(', '));
        return '<article class="offer-compare__card" data-compare-col="' + esc(it.id) + '"><div class="offer-compare__head">' +
          (it.photo ? '<img class="offer-compare__photo" src="' + esc(it.photo) + '" alt="' + esc(it.title) + '">' : '<span class="offer-compare__photo offer-photo--empty" role="img" aria-label="Chưa có ảnh">' + I.image(30) + '</span>') +
          '<span class="offer-compare__price"><strong>' + esc(it.price || '') + '</strong></span><span class="offer-compare__title"><strong>' + esc(it.title) + '</strong><small>' + I.user(14) + 'Môi giới ' + esc(it.label) + '</small></span></div>' +
          '<div class="offer-compare__rows">' + rows + '</div></article>';
      }).join('') + '</div></div><p class="offer-best-legend">' + I.check(14) + '<span>Giá thuê thấp hơn và điểm phù hợp cao hơn được làm nổi bật. Số nhà vẫn được ẩn. Khi xác nhận, thông tin liên hệ của môi giới các căn này sẽ được mở.</span></p>';
    }
    function paint() { return view === 'compare' ? compareView(data) : listView(data); }

    function fail(e) {
      busy = false; PF.haptic.error(); App.refreshChrome();
      var k = e && e.data && e.data.kind;
      UI.toast(UI.errorText(e));
      if (k === 'listing_rented' || k === 'not_proposed' || k === 'closed' || k === 'expired') { view = 'list'; handle.reload(); }
    }
    function mark(what, lid, on) {
      if (busy) return;
      busy = true; PF.haptic.select();
      var call = what === 'short' ? API.xbShortlist : API.xbSkip;
      call(id, lid, on).then(function () { busy = false; handle.reload(true); }, fail);
    }
    function confirm() {
      var list = picked(); if (busy || !list.length) return;
      PF.confirm('Xác nhận ' + list.length + ' căn? Liên hệ với môi giới của các căn này sẽ được mở và không rút lại được.', function (ok) {
        if (!ok || busy) return;
        busy = true; App.refreshChrome(); PF.haptic.tap();
        API.xbConfirm(id, list.map(function (i) { return i.id; })).then(function () {
          busy = false; view = 'list'; PF.haptic.success(); UI.toast('Đã mở liên hệ'); handle.reload();
        }, fail);
      });
    }
    function closeRequest() {
      PF.confirm('Đóng yêu cầu này? Các môi giới khác sẽ nhận một dòng thông báo.', function (ok) {
        if (!ok || busy) return;
        busy = true; API.xbClose(id).then(function () { busy = false; PF.haptic.success(); UI.toast('Đã đóng yêu cầu'); handle.reload(); }, fail);
      });
    }

    handle = UI.load(body, function () { return API.xbBoard(id); }, function (d) { data = d; return paint(); },
      { what: 'đề xuất nhận được', notFound: 'xbroker', onData: function () { App.refreshChrome(); }, onError: function () { data = null; App.refreshChrome(); } });

    body.addEventListener('click', function (e) {
      var s = e.target.closest('[data-short]'), k = e.target.closest('[data-skip]');
      if (s) { mark('short', s.getAttribute('data-short'), s.getAttribute('aria-pressed') !== 'true'); return; }
      if (k) { mark('skip', k.getAttribute('data-skip'), k.getAttribute('aria-pressed') !== 'true'); return; }
      if (e.target.closest('[data-back]')) { view = 'list'; body.innerHTML = paint(); App.refreshChrome(); return; }
      if (e.target.closest('[data-close]')) closeRequest();
    });
    return {
      buttons: function () {
        if (!data || !data.can_act) return {};
        var n = picked().length;
        if (view === 'compare') return n ? { main: { text: 'Xác nhận ' + n + ' căn', onClick: confirm, disabled: busy, loading: busy }, secondary: { text: 'Quay lại', onClick: function () { view = 'list'; body.innerHTML = paint(); App.refreshChrome(); } } } : {};
        if (n >= 2) return { main: { text: 'So sánh ' + n + ' căn', onClick: function () { view = 'compare'; body.innerHTML = paint(); App.refreshChrome(); } }, secondary: { text: 'Xác nhận ' + n + ' căn', onClick: confirm, disabled: busy } };
        if (n === 1) return { main: { text: 'Xác nhận 1 căn', onClick: confirm, disabled: busy, loading: busy } };
        return {};
      }
    };
  });
})(window);
