/* TrueNest v3: "De xuat nhan duoc" - bang de xuat lien moi gioi, markup v3 rieng theo mau ui/mock-v3-admin-2026-11-23 (17-xboard, 17b-xboard-empty).
 *   /xbroker/board/:id
 *   GET  API.xbBoard(id)                       items[], contacts[], counts, request{state,days_left,client_name}, can_act
 *   POST API.xbShortlist / xbSkip(id, proposed_id, on)   moi lan cham: ghi roi tai lai bang (chon = shortlist)
 *   POST API.xbConfirm(id, proposed_ids)       mo lien he cua moi gioi so huu; khong rut lai duoc nen hoi xac nhan truoc
 *   POST API.xbClose(id)
 * Moi luat do may chu quyet (db.xbroker_confirm); man nay chi ve. May chu gui duong khong kem so nha cho toi khi lien he mo.
 * Nut day: 0 can chon = khong nut; 1 = "Xac nhan 1 can"; >=2 = "So sanh n can" + "Xac nhan n can"; man so sanh = "Xac nhan n can" + "Quay lai".
 * Bon trang thai: khung xuong, cau rong, loi mang (Thu lai, role=alert), 401. Mau chi qua bien token (v3.css, pham vi .v3-xb-*). */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, PF = window.TrueNestPlatform, UI = window.TrueNestUI, U3 = window.TrueNestUI3;
  var esc = UI.esc, I = UI.ICON;
  var FURN = { full: 'Đầy đủ', partial: 'Cơ bản', basic: 'Cơ bản', none: 'Trống' };
  var PETS = { allowed: 'Cho phép', ask: 'Hỏi chủ', negotiable: 'Hỏi chủ', not_allowed: 'Không' };
  var ROW_ICON = { price: 'tag', fit: 'check', size: 'area', rooms: 'bed', deposit: 'lock', furn: 'sofa', pets: 'paw', avail: 'calendar', area: 'pin' };

  function shell(inner) { return '<div class="tn-page v3-page v3-xb"><h1 class="sr-only">Đề xuất nhận được</h1>' + inner + '</div>'; }
  function skeleton() {
    var card = '<div class="v3-xb-card v3-xb-card--sk">' + UI.sb('100%', 110, 'border-radius:12px') + UI.sb('50%', 18, 'margin-top:10px') + UI.sb('80%', 14, 'margin-top:8px') + UI.sb('65%', 12, 'margin-top:8px') + '</div>';
    return UI.skWrap('<div class="v3-xb-head">' + UI.sb('60%', 18) + UI.sb('80%', 13, 'margin-top:8px') + '</div>' + UI.sb('40%', 16, 'margin:16px 4px 8px') + '<div class="v3-xb-grid">' + card + card + card + card + '</div>');
  }
  function bestIds(items, key, low) {
    var vals = items.map(function (i) { return i[key]; }).filter(function (v) { return v != null; });
    if (vals.length < 2) return {};
    var best = low ? Math.min.apply(null, vals) : Math.max.apply(null, vals), out = {};
    items.forEach(function (i) { if (i[key] === best) out[i.id] = true; });
    return out;
  }
  function priceHtml(it) {
    var p = it.price_vnd ? UI.fmtPrice(it.price_vnd) : (it.price || '');
    return p ? '<span class="v3-xb-price tn-num">' + esc(p) + '<small>/tháng</small></span>' : '<span class="v3-xb-price v3-xb-price--none">Chưa có giá</span>';
  }

  App.route('/xbroker/board/:id', 'Đề xuất nhận được', function (ctx) {
    var id = ctx.params.id, data = null, view = 'list', busy = false, handle = null;
    ctx.el.innerHTML = shell('<div data-xb-body></div>');
    var body = ctx.el.querySelector('[data-xb-body]');

    function picked() { return data ? data.items.filter(function (i) { return i.shortlisted && !i.confirmed && !i.rented; }) : []; }
    function photo(it) {
      return '<span class="v3-xb-ph">' + (it.photo ? '<img src="' + esc(it.photo) + '" alt="" loading="lazy">' : '<span class="v3-xb-ph__none" aria-hidden="true">' + I.image(30) + '</span>') + '</span>';
    }
    function spec(it) {
      var bits = [it.bedroom_label, it.area_m2 ? it.area_m2 + ' m²' : '', it.district].filter(Boolean);
      var street = [it.street, it.ward].filter(Boolean).join(', ');
      return [bits.join(' · '), street, it.confirmed ? '' : 'MG ' + it.label].filter(Boolean).join(' · ');
    }
    function card(it, canAct) {
      var tag = '';
      if (it.rented) tag = UI.pill('Đã thuê', 'urgent', 'alert');
      else if (it.confirmed) tag = UI.pill('Đã xác nhận', 'open', 'check');
      else if (it.availability && it.availability.label && it.availability.label !== 'Trống ngay') tag = '<span class="v3-xb-soon">' + esc(it.availability.label) + '</span>';
      var acts = '';
      if (canAct && !it.rented && !it.confirmed) {
        acts = '<span class="v3-xb-acts"><button type="button" class="v3-xb-pill" data-short="' + esc(it.id) + '" aria-label="' + (it.shortlisted ? 'Đã shortlist' : 'Shortlist') + '" aria-pressed="' + (it.shortlisted ? 'true' : 'false') + '">' +
          I.heart(20) + '</button><button type="button" class="v3-xb-pill" data-detail="' + esc(it.id) + '">Chi tiết</button></span>';
      }
      var sel = it.shortlisted && !it.confirmed && !it.rented;
      return '<article class="v3-xb-card' + (sel ? ' is-sel' : '') + (it.rented || it.skipped ? ' is-dim' : '') + '" data-xb-item="' + esc(it.id) + '"' + (it.rented ? ' data-rented' : '') + '>' + photo(it) +
        '<div class="v3-xb-b"><div class="v3-xb-t">' + priceHtml(it) + (it.score != null ? '<span class="v3-xb-fit">Hợp ' + Math.round(it.score) + '</span>' : '') + '</div>' +
        '<b class="v3-xb-name">' + esc(it.title) + '</b><span class="v3-xb-s">' + esc(spec(it)) + '</span>' + (it.softreq_line ? '<span class="v3-xb-s v3-sr-line" data-softreq-line>' + esc(it.softreq_line) + '</span>' : '') + (tag ? '<span class="v3-xb-tag">' + tag + '</span>' : '') + acts + '</div></article>';
    }
    function contactRows(d) {
      return U3.rows(d.contacts.map(function (c) {
        var sub = ['Môi giới ' + c.label, c.username ? '@' + c.username : ''].filter(Boolean).join(' · ');
        return U3.row({ avatar: c.name || 'Môi giới', label: c.name || 'Môi giới ' + c.label, sub: (c.phone ? c.phone + ' · ' : '') + sub, pill: c.phone ? UI.callBtn(c.phone, c.name) : '' });
      }));
    }
    function head(d) {
      var r = d.request, c = d.counts, open = d.contacts.length > 0;
      var line = c.proposed ? c.proposed + ' căn từ ' + c.brokers + ' môi giới · ' + (open ? 'đã mở liên hệ' : 'liên hệ chưa mở') : '0 căn · chưa có môi giới nào gửi';
      var left = r.state === 'open' ? 'còn ' + r.days_left + ' ngày' : (r.state === 'expired' ? 'đã hết hạn' : 'đã đóng');
      var note = open ? 'Số điện thoại hiện với môi giới của căn đã xác nhận; số nhà không hiện. Căn đã xác nhận không rút lại được.'
        : 'Tên và số điện thoại môi giới chỉ hiện sau khi ' + UI.address() + ' xác nhận (số nhà không hiện). Căn đã xác nhận không rút lại được.';
      var info = r.state === 'open' ? '' : ' Yêu cầu ' + (r.state === 'expired' ? 'đã hết 7 ngày' : 'đã đóng') + ', chỉ xem được.';
      return '<div class="v3-xb-head" data-xb-head><span class="v3-xb-head__l1"><b>' + esc(r.client_name || 'Khách') + '</b><span class="v3-xb-head__d">' + esc(left) + '</span></span>' +
        '<span class="v3-xb-head__l2">' + esc(line) + '</span></div>' +
        (c.proposed ? '<p class="v3-xb-note">' + I.lock(16) + '<span>' + esc(note + info) + '</span></p>' : '');
    }
    function listView(d) {
      var canAct = d.can_act, h = head(d);
      if (!d.items.length) return h + UI.emptyState('clock', 'Chưa ai đề xuất', 'Em báo ngay khi có môi giới gửi căn cho yêu cầu này.');
      var yes = d.items.filter(function (i) { return i.confirmed; }), rest = d.items.filter(function (i) { return !i.confirmed; });
      if (yes.length) {
        h += UI.sec(yes.length + ' căn đã xác nhận · ' + d.contacts.length + ' môi giới') + contactRows(d) +
          '<div class="v3-xb-grid">' + yes.map(function (i) { return card(i, canAct); }).join('') + '</div>';
        if (rest.length) h += UI.sec('Chưa xác nhận');
      } else {
        h += UI.sec('Căn được đề xuất · ' + d.items.length);
      }
      if (rest.length) h += '<div class="v3-xb-grid" data-xb-list>' + rest.map(function (i) { return card(i, canAct); }).join('') + '</div>';
      if (canAct) h += '<p class="v3-xb-close"><button type="button" class="tn-btn tn-btn--soft" data-close>Đóng yêu cầu</button></p>';
      return h;
    }
    function crow(kind, label, value, best) {
      return '<div class="v3-xb-cr" data-row="' + kind + '"' + (best ? ' data-best' : '') + '>' + I[ROW_ICON[kind]](18) + '<span class="v3-xb-cr__v"><small data-row-label>' + esc(label) +
        '</small><strong data-row-value>' + esc(value || '—') + '</strong></span>' + (best ? '<span class="v3-xb-cr__ok">' + I.check(15) + '</span>' : '') + '</div>';
    }
    function compareView(d) {
      var list = picked();
      if (list.length < 2) return UI.emptyState('grid', 'Chọn ít nhất 2 căn để so sánh', 'Quay lại và shortlist thêm căn. Xác nhận 1 căn vẫn được từ màn danh sách.',
        '<button type="button" class="tn-btn" data-back>Quay lại</button>');
      var cheap = bestIds(list, 'price_vnd', true), fit = bestIds(list, 'score', false);
      return '<div class="v3-xb-cmp" data-compare-scroll>' + list.map(function (it) {
        var rows = crow('price', 'Giá', it.price_vnd ? UI.fmtPrice(it.price_vnd) + '/tháng' : (it.price ? it.price + '/tháng' : ''), cheap[it.id]) + crow('fit', 'Hợp', it.score != null ? String(Math.round(it.score)) : '', fit[it.id]) +
          crow('size', 'Diện tích', it.area_m2 ? it.area_m2 + ' m²' : '') + crow('rooms', 'Phòng', [it.bedroom_label, it.bathrooms != null ? it.bathrooms + 'WC' : ''].filter(Boolean).join(' · ')) +
          crow('deposit', 'Cọc', it.deposit_months != null ? it.deposit_months + ' tháng' : '') + crow('furn', 'Nội thất', FURN[it.furnishing]) + crow('pets', 'Thú cưng', PETS[it.pet_policy]) +
          crow('avail', 'Trống', it.availability && it.availability.label) + crow('area', 'Khu', [it.street, it.district].filter(Boolean).join(', '));
        return '<article class="v3-xb-col" data-compare-col="' + esc(it.id) + '">' + photo(it) + '<div class="v3-xb-col__h"><b>' + esc(it.title) + '</b><small>' + I.user(14) + ' Môi giới ' + esc(it.label) + '</small></div>' +
          '<div class="v3-xb-col__r">' + rows + '</div></article>';
      }).join('') + '</div><p class="v3-xb-note">' + I.check(14) + '<span>Giá rẻ hơn và điểm hợp cao hơn được tô nhấn. Số nhà vẫn ẩn. Xác nhận sẽ mở liên hệ với môi giới của các căn này.</span></p>';
    }
    function paint() { return view === 'compare' ? compareView(data) : listView(data); }
    function repaint() { body.innerHTML = paint(); App.refreshChrome(); }

    function fail(e) {
      busy = false; PF.haptic.error(); App.refreshChrome();
      var k = e && e.data && e.data.kind;
      UI.toast(UI.errorText(e));
      if (k === 'listing_rented' || k === 'not_proposed' || k === 'closed' || k === 'expired') { view = 'list'; handle.reloadQuietly().catch(function () {}); }
    }
    function mark(what, lid, on) {
      if (busy) return;
      busy = true; PF.haptic.select();
      var call = what === 'short' ? API.xbShortlist : API.xbSkip;
      call(id, lid, on).then(function () { busy = false; handle.reloadQuietly().catch(function () {}); }, fail);
    }
    function openDetail(item) {
      var detail = item.detail || {};
      item.detail = detail;
      detail.id = item.id;
      detail.title = item.title;
      detail.status = item.status;
      detail.street = item.street;
      detail.address = item.street;
      detail.ward = item.ward;
      detail.district = item.district;
      detail.photos = (detail.photos || []).map(function (photo) {
        return typeof photo === 'string' ? { web_url: photo } : photo;
      });
      UI.sheet('Chi tiết', function (host, sheet) {
        sheet.box.className += ' v3-xb-sheet v3-detail';
        var Det = window.TrueNestV3Detail;
        host.innerHTML = (Det ? Det.render(item.detail, { mode: 'preview' }) : '') +
          '<div class="v3-xb-sheet__actions"><button type="button" class="v3-xb-sheet__skip" data-skip="' + esc(item.id) + '">' +
          (item.skipped ? 'Bỏ bỏ qua' : 'Bỏ qua') + '</button><button type="button" class="v3-xb-sheet__short" data-sheet-short="' + esc(item.id) + '" aria-label="' +
          (item.shortlisted ? 'Bỏ shortlist' : 'Shortlist') + '" aria-pressed="' + (item.shortlisted ? 'true' : 'false') + '">' + I.heart(20) + '</button></div>';
        host.addEventListener('click', function (e) {
          var skip = e.target.closest('[data-skip]'), short = e.target.closest('[data-sheet-short]');
          if (skip) { mark('skip', item.id, !item.skipped); sheet.close(); return; }
          if (short) { mark('short', item.id, !item.shortlisted); sheet.close(); }
        });
      });
    }
    function confirmPicked() {
      var list = picked(); if (busy || !list.length) return;
      PF.confirm('Xác nhận ' + list.length + ' căn? Liên hệ với môi giới của các căn này sẽ được mở và không rút lại được.', function (ok) {
        if (!ok || busy) return;
        busy = true; App.refreshChrome(); PF.haptic.tap();
        API.xbConfirm(id, list.map(function (i) { return i.id; })).then(function () {
          busy = false; view = 'list'; PF.haptic.success(); UI.toast('Đã mở liên hệ'); handle.reloadQuietly().catch(function () {});
        }, fail);
      });
    }
    function closeRequest() {
      PF.confirm('Đóng yêu cầu này? Các môi giới khác sẽ nhận một dòng thông báo.', function (ok) {
        if (!ok || busy) return;
        busy = true; App.refreshChrome();
        API.xbClose(id).then(function () { busy = false; PF.haptic.success(); UI.toast('Đã đóng yêu cầu'); handle.reloadQuietly().catch(function () {}); }, fail);
      });
    }

    handle = UI.load(body, function () { return API.xbBoard(id); }, function (d) { data = d; return paint(); },
      { what: 'đề xuất nhận được', skeleton: skeleton(), errorHtml: U3.loadError('đề xuất nhận được', 'xbroker'),
        onData: function () { App.refreshChrome(); }, onError: function () { data = null; App.refreshChrome(); } });

    body.addEventListener('click', function (e) {
      var s = e.target.closest('[data-short]'), detailButton = e.target.closest('[data-detail]');
      if (s) { mark('short', s.getAttribute('data-short'), s.getAttribute('aria-pressed') !== 'true'); return; }
      if (detailButton) {
        var detailId = detailButton.getAttribute('data-detail');
        var item = data && data.items.filter(function (candidate) { return String(candidate.id) === detailId; })[0];
        if (item) openDetail(item);
        return;
      }
      if (e.target.closest('[data-back]')) { view = 'list'; repaint(); return; }
      if (e.target.closest('[data-close]')) closeRequest();
    });
    return {
      buttons: function () {
        if (!data || !data.can_act) return {};
        var n = picked().length;
        if (view === 'compare') return n ? { main: { text: 'Xác nhận ' + n + ' căn', onClick: confirmPicked, disabled: busy, loading: busy }, secondary: { text: 'Quay lại', onClick: function () { view = 'list'; repaint(); } } } : {};
        if (n >= 2) return { main: { text: 'So sánh ' + n + ' căn', onClick: function () { view = 'compare'; repaint(); } }, secondary: { text: 'Xác nhận ' + n + ' căn', onClick: confirmPicked, disabled: busy } };
        if (n === 1) return { main: { text: 'Xác nhận 1 căn', onClick: confirmPicked, disabled: busy, loading: busy } };
        return {};
      }
    };
  });
})();
