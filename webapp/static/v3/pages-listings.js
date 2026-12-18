/* TrueNest v3 nhom N2: danh sach can (4 kieu qua <html data-list>, che do Chon de gui) va chi tiet can.
 * Du lieu, luat nghiep vu, loi goi API giu NGUYEN v2 (pages-listings.js): chi doi khung giao dien sang v3.
 * Dang ky truoc cac trang v2 de route v3 thang route cung ten. Mau chi qua token; link qua TrueNestUI3.href. */
(function () {
  'use strict';
  var U3 = window.TrueNestUI3, UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, I = UI.ICON, esc = UI.esc, T = UI.T || function (vi) { return vi; };

  var PAGE = 100;               // server giới hạn tối đa 100 căn / lượt
  /* Bộ lọc tình trạng do máy chủ định nghĩa (db.search_listings): active = submitted + uncertain + active; waiting = draft + pending_info; rented. */
  var STATUS_LABEL = { active: 'Còn trống', waiting: 'Chờ bổ sung', rented: 'Đã thuê' };
  var BED_LABEL = { studio: 'Studio', '1': (window.TrueNestUI.bed || String)('1PN'), '2': (window.TrueNestUI.bed || String)('2PN'), '3+': (window.TrueNestUI.bed || String)((window.TrueNestUI.T || String)('3PN trở lên')) };

  var cleanLabel = UI.cleanLabel, titleOf = UI.listingTitle, TN = UI.TN || function (vi, n) { return vi.replace('{n}', n); };
  var EN_ = UI.lang && UI.lang() === 'en';   /* BROKER-EN: cau may chu da ghep dai tu/so thi dung lai bang khuon khi tieng Anh */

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
  var WAITING = ['draft', 'pending_info'];   // = db.listing_rules.WAITING_LISTING_STATUSES
  /** Lỗi của lệnh đổi trạng thái / xác nhận -> câu cho người dùng (ưu tiên error_vi của máy chủ). */
  function mutateError(e) {
    return UI.errorText(e);
  }
  /* DUPEXP 21/11: nhãn "Có thể trùng căn ..." (khoá possible_duplicate của máy chủ); màu qua lớp trạng thái của tokens. */
  function dupLabel(pd) {
    var base = pd.label_vi || 'Có thể trùng căn khác';
    if (EN_ && pd.old_title && /^Có thể trùng căn /.test(base)) return T('Có thể trùng căn {name}', { name: UI.titleText(pd.old_title) });
    return T(base);
  }
  function dupChip(pd) {
    return '<span class="tn-st tn-st--soon">' + esc(dupLabel(pd)) + '</span>';
  }
  function dupLine(d) {
    if (!d.possible_duplicate) return '';
    var act = d.possible_duplicate.action;   // máy chủ quyết nút nào
    return '<div class="tn-dn">' + dupChip(d.possible_duplicate) +
      (act === 'canxem' ?' <button type="button" class="tn-btn tn-btn--text" data-act="dup-cx">' + esc(T('Xem ở Cần xem')) + '</button>' : '') +
      (act === 'compare' ?' <button type="button" class="tn-btn tn-btn--text" data-act="dup-cx">' + esc(T('So sánh')) + '</button>' : '') + '</div>';
  }

  /** FLOWFIX-D F16: các câu hỏi sau "Đã thuê" (từ db.deal_outcome.after_rented_followup, câu chữ do máy chủ gửi, bot cũng dùng đúng câu này). */
  function rentedFollowup(r) {
    var h = '<p class="tn-hint">' + esc(T('Đã chuyển trạng thái sang Đã thuê.')) + '</p>';
    var vws = r.open_viewings || [];
    if (vws.length) {
      h += '<div class="tn-card"><p><b>' + esc(EN_ ? TN('⚠️ Căn này còn {n} lịch xem sắp tới:', vws.length) : r.viewings_head_vi) + '</b></p>' + vws.map(function (v) {
        return '<div class="tn-fr"><span>' + esc(UI.fmtDateTime(v.scheduled_at) + ' · ' + (v.client_name || T('khách')) + ' (' + T(v.status_label) + ')') +
          '</span> <button type="button" class="tn-btn tn-btn--soft" data-vw-cancel="' + esc(v.id) + '">' + esc(T('Hủy lịch xem')) + '</button></div>';
      }).join('') + '<p class="tn-hint">' + esc(EN_ ? T('Căn đã cho thuê. __ADDRESS__ có muốn hủy các lịch xem này không ạ? Em chưa hủy lịch hay thông báo cho khách.') : r.viewings_ask_vi) + '</p></div>';
    }
    var who = r.ask_renter || [];
    if (who.length) {
      h += '<div class="tn-card"><p>' + esc(EN_ ? T('Có phải khách {names} thuê căn này không ạ?', { names: who.map(function (c) { return c.name || T('khách'); }).join(', ') }) : r.ask_renter_text_vi) + '</p><div class="v3-btns">' + who.map(function (c) {
        return '<button type="button" class="tn-btn tn-btn--soft" data-rb="' + esc(c.request_id) + '">' + esc(c.name ? T('Đúng, khách {name}', { name: c.name }) : T('Đúng, khách')) + '</button>';
      }).join('') + '<button type="button" class="tn-btn tn-btn--soft" data-rb="">' + esc(T('Không, khách khác')) + '</button></div></div>';
    }
    if (r.offer_deal) h += '<button type="button" class="tn-btn tn-btn--primary" data-deal-offer>' + esc(T('Ghi nhận giao dịch')) + '</button>';
    return h;
  }

  /** STATUSROW 16/12: chạm chip «Tình trạng» ở chi tiết căn: cùng API với statusSheet (PUT status / POST refresh); «Đã thuê» có câu hỏi tiếp thì mở hộp với rentedFollowup. Không hộp xác nhận. */
  function statusChipTap(btn, id, listing, reload) {
    var which = btn.getAttribute('data-st-chip'), wrap = btn.closest('[data-status-chips]'), all = wrap ? [].slice.call(wrap.querySelectorAll('[data-st-chip]')) : [btn];
    if (wrap && wrap.getAttribute('aria-busy') === 'true') { UI.toast(T('Đang xử lý…')); return; }
    if (btn.getAttribute('aria-checked') === 'true') return;   /* nửa đang nhô: không đổi gì */
    var sw = wrap && wrap.querySelector('.v3-sw'), prevPos = sw ? sw.getAttribute('data-pos') : null;
    PF.haptic.select();
    if (sw) { sw.setAttribute('data-pos', btn.getAttribute('data-i')); [].forEach.call(sw.querySelectorAll('[role=radio]'), function (x) { x.setAttribute('aria-checked', String(x === btn)); }); }
    if (wrap) wrap.setAttribute('aria-busy', 'true'); all.forEach(function (x) { x.disabled = true; });
    function free() { if (wrap) wrap.removeAttribute('aria-busy'); all.forEach(function (x) { x.disabled = false; }); }
    function bad(e) {
      free(); PF.haptic.error();
      if (sw && prevPos != null) { sw.setAttribute('data-pos', prevPos); [].forEach.call(sw.querySelectorAll('[role=radio]'), function (x) { x.setAttribute('aria-checked', String(x.getAttribute('data-i') === prevPos)); }); } UI.toast(mutateError(e)); }
    if (which === 'refresh') {
      API.refreshListing(id, 'available').then(function (r) { PF.haptic.success(); UI.toast(r && r.warning_vi && r.velocity_flagged ? T(r.warning_vi) : T('Đã xác nhận còn trống')); reload(); }, bad);
      return;
    }
    API.setListingStatus(id, which).then(function (r) {
      PF.haptic.success();
      if (r && (r.offer_deal || (r.ask_renter || []).length || (r.open_viewings || []).length)) { free(); reload(); statusSheet({ id: id, status: which }, reload, r); return; }
      UI.toast(T('Đã đổi trạng thái')); reload();
    }, bad);
  }
  /** Hộp "Trạng thái tin" cho một căn. l: { id, status }. onDone() gọi sau khi máy chủ đã nhận thay đổi. */
  function statusSheet(l, onDone, pre) {
    var cur = l.status, busy = false;
    UI.sheet(T('Trạng thái tin'), function (body, sh) {
      var list = [];
      if (AVAILABLE.indexOf(cur) >= 0) list.push(UI.row({ btn: 'data-do="refresh"', icon: 'refresh', label: T('Xác nhận còn trống'), sub: T('Báo tin vẫn còn trống để tin không bị coi là cũ') }));
      STATUS_CHOICES.forEach(function (c) {
        if (c.s === cur || (c.s === 'submitted' && AVAILABLE.indexOf(cur) >= 0 && cur !== 'uncertain')) return;
        list.push(UI.row({ btn: 'data-do="status" data-s="' + c.s + '"', icon: c.icon, label: T(c.label) }));
      });
      list.push(UI.row({ btn: 'data-do="status" data-s="deleted"', icon: 'close', danger: true, label: T('Xóa tin'), sub: T('Tin biến khỏi danh sách') }));
      body.innerHTML = '<p class="form-error" role="alert" data-err hidden></p>' + (pre ? rentedFollowup(pre) : UI.rows(list));
      var err = body.querySelector('[data-err]');
      var pending = [], rbKey = API.newKey();   /* rbKey: một khoá cho cả lượt trả lời "khách nào thuê" */
      function hold(els) { pending = els; els.forEach(function (x) { x.disabled = true; x.setAttribute('aria-busy', 'true'); }); }
      function unhold() { pending.forEach(function (x) { x.disabled = false; x.removeAttribute('aria-busy'); }); pending = []; }
      function waiting() { if (busy) { UI.toast(T('Đang xử lý…')); return true; } return false; }
      function fail(e) {
        busy = false; unhold(); PF.haptic.error();
        if (!err.isConnected) { UI.toast(mutateError(e)); return; }   /* sau câu hỏi «Đã thuê» ô lỗi cũ đã bị thay */
        err.textContent = mutateError(e); err.hidden = false;
      }
      function ok(msg) { busy = false; pending = []; PF.haptic.success(); sh.close(); UI.toast(msg); if (onDone) onDone(); }
      function run(act, s, b) {
        if (waiting()) return; busy = true; err.hidden = true; if (b) hold([b]);
        if (act === 'refresh') {
          API.refreshListing(l.id, 'available').then(function (r) { ok(r && r.warning_vi && r.velocity_flagged ? T(r.warning_vi) : T('Đã xác nhận còn trống')); }, fail);
        } else {
          API.setListingStatus(l.id, s).then(function (r) {
            if (r && (r.offer_deal || (r.ask_renter || []).length || (r.open_viewings || []).length)) {
              busy = false; pending = []; PF.haptic.success();
              body.innerHTML = rentedFollowup(r);   // FLOWFIX-D F16: cùng câu hỏi với bot (lịch xem còn mở, khách TrueNest thuê, ghi deal)
              if (onDone) onDone();
              return;
            }
            ok(s === 'deleted' ? T('Đã xóa tin') : T('Đã đổi trạng thái'));
          }, fail);
        }
      }
      body.addEventListener('click', function (ev) {
        if (ev.target.closest('[data-deal-offer]')) {
          sh.close(); if (onDone) onDone();
          window.TrueNestForms.open('/deals/new', { listing_id: l.id });
          return;
        }
        var vw = ev.target.closest('[data-vw-cancel]');
        if (vw) {
          if (waiting()) return;
          PF.haptic.tap();
          PF.confirm(T('Hủy lịch xem này? Lịch sẽ chuyển sang Đã hủy.'), function (yes) {
            if (!yes || waiting()) return;
            busy = true; err.hidden = true; hold([vw]);
            API.cancelViewing(vw.getAttribute('data-vw-cancel'), false).then(function () { busy = false; pending = []; PF.haptic.success(); vw.closest('.tn-card').remove(); UI.toast(T('Đã hủy lịch xem')); }, fail);
          });
          return;
        }
        var rb = ev.target.closest('[data-rb]');
        if (rb) {
          if (waiting()) return;
          PF.haptic.tap();
          var card = rb.closest('.tn-card');
          busy = true; err.hidden = true; hold([].slice.call(card.querySelectorAll('[data-rb]')));
          API.answerRentedBy(l.id, rb.getAttribute('data-rb') || null, rbKey).then(function () { busy = false; pending = []; PF.haptic.success(); card.remove(); UI.toast(T('Đã ghi nhận')); }, fail);
          return;
        }
        var b = ev.target.closest('[data-do]'); if (!b) return;
        if (waiting()) return;
        PF.haptic.tap();
        var act = b.getAttribute('data-do'), s = b.getAttribute('data-s');
        if (s === 'deleted') PF.confirm(T('Xóa tin này? Tin sẽ biến khỏi danh sách.'), function (yes) { if (yes) run(act, s, b); });
        else run(act, s, b);
      });
    });
  }

  /* ---------- danh sách v3 (ảnh mẫu 02/05/07-09): kiểu do <html data-list> quyết (theme.js), CSS ở v3.css ---------- */
  var QUICK = [   /* nhan hien qua T() luc ve */
    { k: 'status', v: 'active', label: 'Còn trống' },
    { k: 'flag', v: 'soon', label: 'Sắp trống' },
    { k: 'flag', v: 'attn', label: 'Cần xác nhận' },
    { k: 'status', v: 'rented', label: 'Đã thuê' },
    { k: 'pet', v: '1', label: 'Nuôi thú cưng' }
  ];
  var DOT = { open: 'open', soon: 'soon', rented: 'rented', urgent: 'attn' };
  var viewerId = '';   // id môi giới đang xem (GET /api/profile); dòng căn KHÔNG hiện tên môi giới

  /* Tình trạng dòng căn (Khanh 23/11): Còn trống / Sắp trống / Cần xác nhận (BULKCONFIRM 16/12) / Đã thuê theo availability như v2;
   * "Đang đăng" (trạng thái đăng) KHÔNG dùng; căn nháp vẫn ghi "Bổ sung". */
  function rowState(l, st) {
    if (l.soon === true) return { key: 'soon', dot: 'soon', label: T('Sắp trống') };
    if (l.attn === true) return { key: 'urgent', dot: 'attn', label: T('Cần xác nhận') };
    var label = st.key === 'open' ? (UI.availText(l.availability) || T('Còn trống')) : st.label;
    return { key: st.key, dot: DOT[st.key] || 'soon', label: label };
  }
  function photoCell(l, rs) {
    var entries = Array.isArray(l.photos) ? l.photos : [];
    var photo = entries.filter(function (x) { return x && (x.thumbnail || x.web_url); })[0] || {};
    var src = photo.thumbnail || photo.web_url || '';
    return '<span class="v3-lr__ph" aria-hidden="true"><span class="v3-lr__ph0">' + UI.ICON.camera(22) + '</span>' +
      (src ? '<img src="' + esc(src) + '" alt="" loading="lazy" onerror="this.remove()">' : '') +
      '<i class="v3-dot v3-dot--' + rs.dot + '"></i><b class="v3-phtag v3-phtag--' + rs.dot + '">' + esc(rs.label) + '</b></span>';
  }
  /* PARSEVILLA (Khanh 28/11): villa ghi cả hai số thì "Đất X · Sàn Y m²" (một chữ m² để dòng 390px không cắt),
     chỉ một số thì như cũ. Ô số liệu chi tiết hẹp hơn: nhãn "Đất · Sàn", giá trị "X · Y m²" (bothAreas). */
  function bothAreas(l) {
    var has = function (v) { return v != null && v !== ''; };
    return has(l.land_area_m2) && has(l.floor_area_m2);
  }
  function areaText(l) {
    if (bothAreas(l)) return T('Đất {land} · Sàn {floor} m²', { land: l.land_area_m2, floor: l.floor_area_m2 });
    return l.area_m2 != null && l.area_m2 !== '' ? l.area_m2 + ' m²' : '';
  }
  /* Hàng 2 như v2: icon giường + WC + m², ô trống ẩn hẳn. */
  /* BROKER-EN 08/12 (Khanh): dong danh sach hep -> ban Anh viet tat "5 bd · 5 ba · 520 m²", bo chu Land/Floors; man chi tiet giu "5 beds". Tieng Viet khong doi. */
  /* BUNDLEGROUP 14/12 (Khanh chốt): dòng gộp nhóm hiện thông số «tối thiểu+»: «Studio+ · 1+ WC · 25+ m²». MỘT chỗ gắn «+»: groupSpecLabel;
   * số nhỏ nhất và cờ group.plus do máy chủ tính (db/bundle_groups.spec_min; Studio = 0 nên hiện «Studio+»).
   * «+» ngay sau số (có khoảng trắng trước đơn vị), cả Việt lẫn Anh; không có số (Studio) thì «+» ở cuối. */
  function groupSpecLabel(l, key, text) {
    var g = l && l.group;
    if (!g || !g.plus || !g.plus[key] || !text) return text;
    if (/\d/.test(text)) return text.replace(/(\d+(?:[.,]\d+)?)\s*/, '$1+ ').replace(/\s+$/, '');
    return text + '+';
  }
  function bedRow(l) { return groupSpecLabel(l, 'bed', EN_ ? (UI.bedShort ? UI.bedShort(cleanLabel(l.bedroom_label) ? l.bedroom_label : '') : cleanLabel(l.bedroom_label)) : cleanLabel(l.bedroom_label)); }
  function areaRow(l) { return groupSpecLabel(l, 'area', EN_ && bothAreas(l) ? l.floor_area_m2 + ' m²' : areaText(l)); }   /* Khanh 08/12: nha co ca dat va san -> chi hien so san */
  function specLine(l) {
    var sp = [], bedroom = bedRow(l);
    if (bedroom) sp.push('<span class="v3-sp">' + UI.ICON.bed(13) + esc(bedroom) + '</span>');
    if (l.bathrooms != null && l.bathrooms !== '') sp.push('<span class="v3-sp">' + UI.ICON.bath(13) + esc(groupSpecLabel(l, 'bath', EN_ && UI.bathShort ? UI.bathShort(l.bathrooms) : UI.bath(l.bathrooms))) + '</span>');
    if (areaRow(l)) sp.push('<span class="v3-sp">' + UI.ICON.area(13) + esc(areaRow(l)) + '</span>');
    return sp.join('');
  }
  /* Kiểu Dày: một dòng chữ "2PN · m² · khu" (ẩn ở các kiểu khác bằng CSS). */
  function specText(l, area) {
    return [bedRow(l), areaRow(l), area].filter(Boolean).join(' · ');
  }
  /* Tiện ích: chỉ icon nhỏ cuối hàng 3; UI.scheduleListingAmenities cắt vừa chỗ + "+N". */
  function amenityIcons(l) {
    var labels = (Array.isArray(l.amenities) && l.amenities.filter(Boolean).length ? l.amenities : (Array.isArray(l.amenity_codes) ? l.amenity_codes : [])).filter(Boolean);
    if (!labels.length) return '';
    return '<span class="tn-ln4 v3-am" data-amenities>' + labels.map(function (x) { return '<span data-amenity title="' + esc(T(x)) + '">' + UI.amenityIcon(x, 13) + '</span>'; }).join('') + '<span data-amenity-more hidden></span></span>';
  }
  /* Kiểu Chat: hàng 4 = icon + nhãn tiện ích như v2 (ẩn ở dense/lưới/ảnh bằng CSS); ẩn hẳn khi căn không có tiện ích. */
  function amenityLine(l) {
    var labels = (Array.isArray(l.amenities) && l.amenities.filter(Boolean).length ? l.amenities : (Array.isArray(l.amenity_codes) ? l.amenity_codes : [])).filter(Boolean);
    if (!labels.length) return '';
    return '<span class="tn-ln4 v3-lr__l4" data-amenities>' + labels.map(function (x) { return '<span data-amenity>' + UI.amenityIcon(x, 13) + esc(T(x)) + '</span>'; }).join('') + '<span data-amenity-more hidden></span></span>';
  }
  /* UI độ tươi (11/12): dòng 4 «● xác nhận {n} ngày trước» tô xanh/vàng/đỏ; chữ do máy chủ gửi (fresh.text / text_en). Chỉ có khi máy chủ bật công tắc (khối l.fresh). */
  function freshLine(l) {
    var f = l && l.fresh;
    if (!f || typeof f !== 'object' || !/^(green|yellow|red)$/.test(String(f.level))) return '';
    var txt = EN_ ? (f.text_en || f.text) : f.text;
    if (!txt) return '';
    return '<span class="tn-ln4 v3-lr__l4 v3-fresh" data-testid="fresh-' + esc(String(l.id)) + '" data-level="' + esc(f.level) + '"><i class="v3-fresh__dot" aria-hidden="true"></i><span>' + esc(txt) + '</span></span>';
  }
  /* Ba hàng + cột phải: hàng 1 đường/tên căn; hàng 2 icon giường/WC/m²; hàng 3 "tình trạng · đường, khu" + icon tiện ích. */
  function rowInner(l, st, extra) {
    var rs = rowState(l, st);
    var street = cleanLabel(l.street), area = UI.areaLabel(l), g = l.group, price = UI.fmtPrice(l.price_vnd);
    /* BUNDLEGROUP: «từ {giá thấp nhất trong các loại CÒN TRỐNG}»; mọi loại đã thuê thì không còn giá «từ». */
    if (g) price = g.open_n > 0 && g.from_price_vnd ? T('từ {price}', { price: UI.fmtPrice(g.from_price_vnd) }) : '';
    var title = U3.listingHead(l) || UI.titleText(l.title) || titleOf(l);
    /* Khanh 23/11: không hiện cột ⚠ N ở dòng danh sách; số mục thiếu chỉ ở chi tiết căn (Thiếu N mục). */
    var where = [street && street !== title ? street : '', area].filter(Boolean).join(', ');
    /* Khanh 23/11: KHÔNG hiện tên môi giới ở dòng căn (kể cả căn của môi giới khác). Kiểu Chat: đường, khu ở trái + huy hiệu tình trạng ở phải (CSS đảo thứ tự). */
    var l3 = extra && extra.left3 !== undefined ? extra.left3 : g ? '<span class="v3-st3">' + esc(T('{n} loại · {m} còn trống', { n: g.n, m: g.open_n })) + '</span>' +
      (where ? '<span class="v3-sep"> · </span><span class="v3-where">' + esc(where) + '</span>' : '') :
      '<span class="v3-st3' + (rs.dot === 'attn' ? ' v3-late' : '') + '">' + esc(rs.label) + '</span>' +
      (where ? '<span class="v3-sep"> · </span><span class="v3-where">' + esc(where) + '</span>' : '');
    var age = l.age_days != null && l.age_days !== '' ? '<span class="v3-age v3-num' + (l.attn === true ? ' is-late' : '') + '">' + (Number(l.age_days) < 1 ? esc(T('hôm nay')) : esc(T('{n} ngày', { n: l.age_days }))) + '</span>' : '';
    return photoCell(l, rs) +
      '<span class="v3-lr__b"><span class="v3-lr__l1"><span class="v3-lr__t">' + esc(title) + '</span></span>' +
      '<span class="v3-lr__l2">' + specLine(l) + '</span><span class="v3-lr__spec">' + esc(specText(l, area)) + '</span><span class="v3-lr__l3">' + l3 + (extra && extra.left3 !== undefined ? '' : amenityIcons(l)) + '</span>' + (freshLine(l) || (extra && extra.left3 !== undefined ? '' : amenityLine(l))) + '</span>' +
      '<span class="v3-lr__side"><span class="v3-lr__pr v3-num' + (price ? '' : ' is-none') + '">' + esc(price || (g && !g.open_n ? '' : T('Chưa có giá'))) + '</span>' + age + '</span>';
  }
  /* MISSINGLIST 08/12: nhãn «Thiếu: giá thuê, ảnh» (máy chủ trả item.missing = [{field,label}]); chạm dòng mở ô thiếu đầu tiên. */
  function missingText(l) {
    var m = Array.isArray(l.missing) ? l.missing : [];
    if (!m.length) return '';
    return T('Thiếu: ') + m.map(function (x) { var t = T(String(x.label || x.field || '')); return t.charAt(0).toLowerCase() + t.slice(1); }).join(', ');
  }
  function listRow(l, extra) {
    var st = UI.listingStatus(l), id = String(l.id);
    var mt = missingText(l);
    var left3 = mt ? '<span class="v3-st3 v3-late v3-miss">' + esc(mt) + '</span>' : l.possible_duplicate ? dupChip(l.possible_duplicate) : undefined;
    var to = mt ? '/listings/' + id + '/edit?field=' + encodeURIComponent(l.missing[0].field) : l.group ? '/listings/group/' + encodeURIComponent(l.group.key) + '?ids=' + l.group.ids.map(encodeURIComponent).join(',') : '/listings/' + id;
    return '<a class="v3-lr' + (st.quiet ? ' is-rented' : '') + (l.group ? ' v3-lr--g' : '') + '" data-id="' + esc(id) + '" href="' + U3.href(to) + '" data-go="' + esc(to) + '">' +
      rowInner(l, st, { left3: left3 }) + '</a>';
  }
  function pickRow(l, on, bad, left3) {
    var st = UI.listingStatus(l), id = String(l.id);
    return '<div class="v3-lr v3-lr--pick' + (on ? ' is-on' : '') + (bad ? ' is-bad' : '') + '" role="checkbox" tabindex="0" data-id="' + esc(id) + '" data-pick="' + esc(id) + '" aria-checked="' + on +
      '" aria-pressed="' + on + '" aria-disabled="' + bad + '" aria-label="' + esc(T('Chọn {title}', { title: titleOf(l) })) + '"><i class="v3-ck" aria-hidden="true">' + (on ? I.check(14) : '') + '</i>' + rowInner(l, st, { left3: left3 }) + '</div>';
  }
  /* BUNDLEGROUP: dòng nhóm ở chế độ chọn gửi. Chạm = chọn CẢ NHÓM (các loại gửi được); khi đã chọn, các loại hiện bên dưới để bỏ bớt từng loại. */
  function groupPickRow(l, nOn, bad) {
    var st = UI.listingStatus(l), key = String(l.group.key);
    return '<div class="v3-lr v3-lr--pick v3-lr--grp' + (nOn ? ' is-on' : '') + (bad ? ' is-bad' : '') + '" role="checkbox" tabindex="0" data-pick-group="' + esc(key) + '" aria-checked="' + (nOn > 0) +
      '" aria-pressed="' + (nOn > 0) + '" aria-disabled="' + bad + '" aria-label="' + esc(T('Chọn {title}', { title: titleOf(l) })) + '"><i class="v3-ck" aria-hidden="true">' + (nOn ? I.check(14) : '') + '</i>' + rowInner(l, st, {}) + '</div>';
  }
  function rowSkeleton(n) {
    var one = '<div class="v3-lr v3-lr--sk"><span class="v3-lr__ph tn-skb"></span><span class="v3-lr__b">' + UI.sb('58%', 16) + UI.sb('82%', 12, 'margin-top:4px') + UI.sb('68%', 12, 'margin-top:4px') + '</span></div>';
    var out = ''; for (var i = 0; i < (n || 3); i++) out += one;
    return UI.skWrap('<div class="v3-lst">' + out + '</div>');
  }
  function chip(label, o) {
    o = o || {};
    return '<button type="button" class="v3-chip' + (o.on ? ' is-on' : '') + '" ' + (o.attrs || '') + (o.on ? ' aria-pressed="true"' : '') + '>' + esc(label) +
      (o.hint ? ' <small class="v3-chip__n v3-num">' + esc(o.hint) + '</small>' : '') + (o.x ? ' ' + I.close(14) : '') + '</button>';
  }

  App.route('/listings', function () { return T('Quản lý căn'); }, function (ctx) {
    var el = ctx.el;
    var batchIds = String((ctx.query || {}).ids || '').split(',').map(function (id) { return id.trim(); }).filter(Boolean).slice(0, 20);
    var state = { q: '', status: '', bedrooms: '', district: '', minPrice: '', maxPrice: '', pet: false, flag: '', filter: String((ctx.query || {}).filter || '') === 'missing' ? 'missing' : '', ids: batchIds.join(','), batchCount: batchIds.length };
    var items = [], total = 0, loading = false, seq = 0, districts = {};
    /* BUNDLEGROUP 14/12: máy chủ gộp bài nhiều loại thành một dòng. `total`/offset/limit đếm DÒNG (nạp tiếp khớp); số «căn» hiện cho người dùng đếm CĂN thật
     * (listing_total) để khớp các chip trạng thái. Tập gửi/đếm gửi được duyệt theo thành viên, không theo dòng. */
    var listingTotal = null;
    function members(l) { return l.group ? l.group.members : [l]; }
    function flat() { var out = []; items.forEach(function (l) { members(l).forEach(function (m) { out.push(m); }); }); return out; }
    function shownTotal() { return listingTotal != null ? listingTotal : total; }
    var selectMode = false, selectPurpose = 'send', bulkBusy = false, selected = [], sendMax = 5, selectToast = '', sendableIds = null, sendMeta = {}, includeStale = false, staleIds = {}, staleCount = 0, sendEmptyTitle = '';
    /* Trạng thái tập gửi được: 'loading' | 'ready' | 'error' (sendErr giữ lỗi để hiện khối lỗi / hết phiên 401). */
    var sendLoad = 'loading', sendErr = null;

    el.innerHTML =
      '<div class="tn-page v3-page v3-llist">' +
      '<div class="v3-lhead"><label class="v3-search">' + I.search(18) +
      '<input type="search" id="search" aria-label="' + esc(T('Tìm theo tên hoặc khu vực')) + '" placeholder="' + esc(T('Tìm theo tên, khu vực…')) + '" autocomplete="off" enterkeyhint="search"></label>' +
      '<button type="button" class="v3-sq" id="filter-btn" aria-label="' + esc(T('Bộ lọc')) + '">' + I.sliders(20) + '<span class="v3-sq__n" id="filter-badge" hidden></span></button>' +
      '<button type="button" class="v3-sq" data-select-start aria-label="' + esc(T('Chọn để gửi')) + '" title="' + esc(T('Chọn để gửi')) + '">' + I.send(20) + '</button></div>' +
      '<div class="v3-chips" id="chips"></div>' +
      '<div data-lnav>' + U3.rows([
        U3.addRow({ to: '/listings/new', label: T('Thêm căn') }),   /* EMPTYCODE 13/12 (PA B): lối tạo căn duy nhất, đầu nhóm */
        U3.row({ to: '/shares', icon: 'share', label: T('Căn đã gửi') }),
        U3.row({ to: '/tools/marketing', icon: 'image', label: T('Bài đăng sẵn') })
      ]) + '</div>' +
      '<div id="listings-list" aria-live="polite"></div>' +
      '<div class="v3-cnt"><span id="l-sum"></span></div><div class="v3-foot" id="l-foot"></div></div>';
    var $ = function (id) { return el.querySelector('#' + id); };
    var listEl = $('listings-list'), chipsEl = $('chips'), badgeEl = $('filter-badge'), filterBtn = $('filter-btn'), searchEl = $('search'), footEl = $('l-foot');
    var pageEl = el.querySelector('.v3-llist'), selectStart = el.querySelector('[data-select-start]'), addBtn = el.querySelector('[data-addrow]'), lnav = el.querySelector('[data-lnav]');
    /* HIDEBTN (Khanh 04/12): căn nào đang ẩn khỏi trang công khai (GET /api/broker-page -> hidden_ids). Lỗi/402 thì coi như chưa ẩn. */
    var hiddenIds = {}, hideBusy = false;
    function loadHidden() {
      if (!API.brokerPage) return;
      API.brokerPage().then(function (d) {
        hiddenIds = {}; ((d && d.hidden_ids) || []).forEach(function (x) { hiddenIds[String(x)] = true; });
        if (selectMode) App.refreshChrome();
      }, function () {});
    }
    function allSelectedHidden() {
      return selected.length > 0 && selected.every(function (id) { return !!hiddenIds[String(id)]; });
    }
    function toggleHide() {
      if (hideBusy || !selected.length) return;
      var show = allSelectedHidden(), ids = selected.slice();
      hideBusy = true; App.refreshChrome();
      Promise.all(ids.map(function (id) { return API.hideListingOnPage(id, !show); })).then(function () {
        hideBusy = false;
        ids.forEach(function (id) { if (show) delete hiddenIds[String(id)]; else hiddenIds[String(id)] = true; });
        PF.haptic.success();
        if (!show) UI.toast(T('Đã ẩn {n} căn khỏi trang công khai. Hiện lại ở Cài đặt › Trang Môi giới cá nhân của tôi › Căn ẩn khỏi trang.', { n: ids.length }));
        App.refreshChrome();
      }, function (e) {
        hideBusy = false; PF.haptic.error(); UI.toast(UI.errorText(e)); loadHidden(); App.refreshChrome();
      });
    }
    /* BULKCONFIRM 16/12: hai chế độ chọn dùng chung hạ tầng: 'send' (Chọn để gửi, tối đa sendMax, cần tải tập gửi được)
     * và 'confirm' (Chọn tất cả ở chip Cần xác nhận: không giới hạn, không tải tập gửi được, nút đáy Đã thuê / Xác nhận còn trống). */
    function sendMode() { return selectMode && selectPurpose === 'send'; }
    function confirmMode() { return selectMode && selectPurpose === 'confirm'; }
    function confirmMembers(l) { return members(l).filter(function (m) { return !state.flag || m[state.flag] === true; }); }
    function attnIds() { var out = []; view().forEach(function (l) { confirmMembers(l).forEach(function (m) { out.push(String(m.id)); }); }); return out; }
    function enterSelect(ids, purpose) {
      selectPurpose = purpose === 'confirm' ? 'confirm' : 'send';
      if (selectPurpose === 'confirm') pageEl.setAttribute('data-confirm', ''); else pageEl.removeAttribute('data-confirm');
      if (selectPurpose === 'send') { if (sendLoad === 'error') loadSendable(); loadHidden(); }
      /* RANUT 08/12: màn rộng tự mở chi tiết căn đầu bên phải; nút đáy là của trang trên cùng nên «Tiếp (n)» bị nút
       * «Gửi khách» của căn đó che, môi giới gửi 1 căn thay vì các căn đã chọn. Vào chế độ chọn thì đóng khung chi tiết. */
      if (App.showListOnly) App.showListOnly('/listings');
      selectMode = true; selected = ids || []; selectStart.hidden = true; addBtn.hidden = true; lnav.hidden = true; render(); App.refreshChrome();
    }
    function leaveSelect() {
      if (!selectMode) return false;
      selectMode = false; selectPurpose = 'send'; selected = []; pageEl.removeAttribute('data-confirm'); selectStart.hidden = false; addBtn.hidden = false; lnav.hidden = false; render(); App.refreshChrome(); return true;
    }
    el.addEventListener('click', function (e) { if (e.target.closest('[data-select-start]')) enterSelect([], 'send'); });
    /* Nạp tập căn gửi được (luật y như v2): includeStale = công tắc "Hiện cả căn cũ", mặc định tắt. */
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
        if (sendLoad === 'ready') { if (selectMode) UI.toast(UI.errorText(e)); return; }
        sendLoad = 'error'; sendErr = e;
        if (selectMode) { render(); App.refreshChrome(); }
      });
    }
    loadSendable();

    function activeChips() {
      var c = [];
      if (state.status && !QUICK.some(function (q) { return q.k === 'status' && q.v === state.status; })) c.push({ key: 'status', label: T(STATUS_LABEL[state.status] || state.status) });
      if (state.bedrooms) c.push({ key: 'bedrooms', label: BED_LABEL[state.bedrooms] || state.bedrooms });
      if (state.district) c.push({ key: 'district', label: state.district });
      if (state.minPrice || state.maxPrice) {
        var lo = state.minPrice, hi = state.maxPrice;
        c.push({ key: 'price', label: lo && hi ? T('{lo} – {hi} tr/tháng', { lo: lo, hi: hi }) : lo ? T('Từ {lo} tr/tháng', { lo: lo }) : T('Đến {hi} tr/tháng', { hi: hi }) });
      }
      return c;
    }
    function anyFilter() { return !!state.filter || !!state.ids || !!state.status || !!state.flag || state.pet || activeChips().length > 0 || !!state.q.trim(); }
    var groupCounts = null, statusCounts = null, chipCounts = null;
    /* "Tất cả" = tổng status_counts (mỗi căn đúng một trạng thái). KHÔNG cộng status_group_counts: các nhóm chồng nhau (inactive chứa rented). */
    function allCount() {
      if (!statusCounts) return total;
      var n = 0; Object.keys(statusCounts).forEach(function (k) { n += Number(statusCounts[k]) || 0; });
      return n || total;
    }
    /* Chip Sắp trống / Cần xác nhận lọc PHÍA MÁY KHÁCH theo cờ item.soon / item.attn do máy chủ đánh. */
    function view() { return state.flag ? items.filter(function (l) { return l[state.flag] === true; }) : items; }
    /* BULKCONFIRM 16/12 (Khanh bắt): hàng chip cuộn ngang; chip đang bật phải hiện TRỌN, có mép đệm, không bị cắt. */
    function revealChip() {
      var on = chipsEl.querySelectorAll('.v3-chip.is-on'), chip = null, i;
      for (i = 0; i < on.length; i++) if (on[i].getAttribute('data-q') !== 'all') chip = on[i];
      if (!chip) return;
      var pad = 16, cr = chipsEl.getBoundingClientRect(), r = chip.getBoundingClientRect();
      if (r.left < cr.left + pad) chipsEl.scrollLeft -= (cr.left + pad - r.left);
      else if (r.right > cr.right - pad) chipsEl.scrollLeft += r.right - (cr.right - pad);
    }
    function renderChips() {
      var h = '';
      if (state.filter) {
        chipsEl.innerHTML = chip(T('Thiếu thông tin'), { on: true, x: true, attrs: 'id="missing-clear" aria-label="' + esc(T('Bỏ lọc {label}', { label: T('Thiếu thông tin') })) + '"' });
        badgeEl.hidden = true;
        return;
      }
      if (state.ids) {
        h += chip(TN('Đang xem {n} căn được gửi', state.batchCount), { on: true }) +
          chip(T('Bỏ lọc'), { attrs: 'id="ids-clear" aria-label="' + esc(T('Bỏ lọc danh sách căn được gửi')) + '"' });
      }
      h += chip(T('Tất cả'), { on: !state.status && !state.pet && !state.flag && !state.ids, hint: statusCounts || total ? String(allCount()) : '', attrs: 'data-q="all" aria-label="' + esc(T('Xem tất cả')) + '"' });
      QUICK.forEach(function (q) {
        if (q.k === 'flag' && !chipCounts) return;   // máy chủ cũ chưa trả chip_counts: không hiện chip cờ
        var on = q.k === 'pet' ? state.pet : q.k === 'flag' ? state.flag === q.v : state.status === q.v;
        var gc = q.k === 'status' && groupCounts ? groupCounts[q.v] : q.k === 'flag' ? chipCounts[q.v] : null;
        h += chip(T(q.label), { on: on, hint: gc != null && gc !== '' ? String(gc) : '', attrs: 'data-q="' + q.k + '" data-v="' + q.v + '" aria-label="' + esc(T('Lọc {label}', { label: T(q.label) })) + '"' });
      });
      activeChips().forEach(function (c) {
        h += chip(c.label, { on: true, x: true, attrs: 'data-k="' + c.key + '" aria-label="' + esc(T('Bỏ lọc {label}', { label: c.label })) + '"' });
      });
      var n = activeChips().length + (state.status && !activeChips().some(function (c) { return c.key === 'status'; }) ? 1 : 0) + (state.pet ? 1 : 0);
      if (n > 1) h += '<button type="button" class="v3-chip" id="chips-clear">' + esc(T('Xóa tất cả')) + '</button>';
      var keepLeft = chipsEl.scrollLeft;
      chipsEl.innerHTML = h;
      chipsEl.scrollLeft = keepLeft;
      revealChip();
      var badge = activeChips().length + (state.pet ? 1 : 0);
      badgeEl.hidden = badge === 0;
      badgeEl.textContent = badge;
      filterBtn.setAttribute('aria-label', badge ? T('Bộ lọc, {n} đang chọn', { n: badge }) : T('Bộ lọc'));
    }
    function setCount() {
      var sum = $('l-sum');
      if (confirmMode()) { sum.innerHTML = ''; footEl.innerHTML = ''; return; }
      if (selectMode) {
        var n = 0;
        if (sendLoad === 'ready' && sendableIds) flat().forEach(function (l) {
          var id = String(l.id);
          if (sendableIds[id] && (includeStale || !staleIds[id])) n++;
        });
        sum.innerHTML = n ? '<b>' + esc(TN('{n} căn gửi được', n)) + '</b>' : '';
        footEl.innerHTML = n ? esc(T('Hiển thị {a} / {b} căn gửi được', { a: n, b: n })) : '';
        return;
      }
      var count = state.flag ? view().reduce(function (n, l) { return n + members(l).filter(function (m) { return m[state.flag] === true; }).length; }, 0) : shownTotal();
      sum.innerHTML = count ? (anyFilter() ? (EN_ ? '<b>' + esc(TN('{n} căn khớp bộ lọc', count)) + '</b>' : '<b>' + count + ' căn</b> phù hợp với bộ lọc') : '<b>' + esc(TN('{n} căn', count)) + '</b>') : '';
      footEl.innerHTML = items.length && !state.flag ? esc(T('Hiển thị {a} / {b} căn', { a: flat().length, b: shownTotal() })) : '';
    }
    function clearKey(k) {
      if (k === 'price') { state.minPrice = ''; state.maxPrice = ''; } else if (k === 'pet') state.pet = false; else state[k] = '';
    }
    chipsEl.addEventListener('click', function (e) {
      var b = e.target.closest('.v3-chip'); if (!b) return;
      if (confirmMode()) leaveSelect();   /* đổi bộ lọc thì bỏ lượt chọn để xác nhận (tập đang hiện đã khác) */
      var refetch = true;
      PF.haptic.select();
      if (b.id === 'missing-clear') {
        state.filter = '';
        PF.clearQuery('filter');
        renderChips(); reload();
        return;
      }
      if (b.id === 'ids-clear') {
        state.ids = ''; state.batchCount = 0;
        PF.clearQuery('ids');
        renderChips(); reload();
        return;
      }
      if (b.id === 'chips-clear') {
        state.status = state.bedrooms = state.district = state.minPrice = state.maxPrice = ''; state.pet = false; state.flag = '';
      } else if (b.hasAttribute('data-q')) {
        var q = b.getAttribute('data-q');
        if (q === 'all') { refetch = !!(state.status || state.pet); state.status = ''; state.pet = false; state.flag = ''; }
        else if (q === 'flag') {
          var fv = b.getAttribute('data-v');
          refetch = !!state.status; state.status = ''; state.flag = state.flag === fv ? '' : fv;
        }
        else if (q === 'pet') state.pet = !state.pet;
        else { state.status = state.status === b.getAttribute('data-v') ? '' : b.getAttribute('data-v'); state.flag = ''; }
      } else if (b.hasAttribute('data-k')) clearKey(b.getAttribute('data-k'));
      else return;
      if (!refetch) { render(); return; }   // chip cờ / Tất cả không đổi gì gửi máy chủ: lọc tại chỗ
      reload();
    });

    function openFilters() {
      PF.haptic.tap();
      UI.sheet(T('Bộ lọc'), function (body, sh) {
        var draft = { status: state.status, bedrooms: state.bedrooms, district: state.district, pet: state.pet };
        function seg(label, field, options) {
          var h = '<div class="field"><span class="field__label">' + esc(label) + '</span><div class="seg" data-f="' + field + '">';
          h += '<button type="button" data-v="" aria-pressed="false">' + esc(T('Tất cả')) + '</button>';
          options.forEach(function (o) { h += '<button type="button" data-v="' + esc(o[0]) + '" aria-pressed="false">' + esc(o[2] ? o[1] : T(o[1])) + '</button>'; });
          return h + '</div></div>';
        }
        var dOpts = Object.keys(districts).sort().map(function (d) { return [d, d, 1]; });
        if (state.district && !districts[state.district]) dOpts.push([state.district, state.district, 1]);
        body.innerHTML =
          seg(T('Tình trạng'), 'status', [['active', 'Còn trống'], ['waiting', 'Chờ bổ sung'], ['rented', 'Đã thuê']]) +
          seg(T('Phòng ngủ'), 'bedrooms', [['studio', 'Studio'], ['1', BED_LABEL['1'], 1], ['2', BED_LABEL['2'], 1], ['3+', EN_ ? BED_LABEL['3+'] : '3PN+', 1]]) +
          (dOpts.length ? seg(T('Khu vực'), 'district', dOpts) : '') +
          '<div class="field"><span class="field__label">' + esc(T('Giá thuê (triệu/tháng)')) + '</span><div class="range">' +
          '<input type="number" id="f-min" inputmode="decimal" min="0" step="0.5" placeholder="' + esc(T('Từ')) + '" aria-label="' + esc(T('Giá từ, triệu mỗi tháng')) + '" value="' + esc(state.minPrice) + '"> – ' +
          '<input type="number" id="f-max" inputmode="decimal" min="0" step="0.5" placeholder="' + esc(T('Đến')) + '" aria-label="' + esc(T('Giá đến, triệu mỗi tháng')) + '" value="' + esc(state.maxPrice) + '"></div></div>' +
          '<div class="field"><span class="field__label">' + esc(T('Khác')) + '</span><div class="seg"><button type="button" id="f-pet" aria-pressed="' + state.pet + '">' + esc(T('Nuôi thú cưng')) + '</button></div></div>' +
          '<div class="sheet__actions"><button type="button" class="btn" id="f-reset">' + esc(T('Xóa bộ lọc')) + '</button><button type="button" class="btn btn--primary" id="f-apply">' + esc(T('Áp dụng')) + '</button></div>';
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
        pet_friendly: state.pet ? 'true' : '', ids: state.ids, filter: state.filter, group: 1, limit: PAGE, offset: offset || 0
      };
    }
    function selHead() {
      return '<div class="v3-selhead"><b>' + esc(T('Đã chọn')) + ' <span data-select-count>' + selected.length + '</span>' + (confirmMode() ? '' : '/' + sendMax) + '</b><button type="button" class="v3-tb" data-select-cancel>' + esc(T('Hủy')) + '</button></div>';
    }
    /* BULKCONFIRM: dòng «Chọn tất cả {n}» ngay trên danh sách khi chip Cần xác nhận đang bật. */
    function selAllRow() {
      var n = attnIds().length;
      return state.flag === 'attn' && n ? '<div class="v3-selhead v3-selhead--all"><button type="button" class="v3-tb" data-select-all>' + esc(T('Chọn tất cả {n}', { n: n })) + '</button></div>' : '';
    }
    /* EMPTYCODE 13/12: rỗng do lọc/tìm -> màn kiểu `filter` nêu đang lọc gì + nút Bỏ lọc / Xoá từ khoá. knownAll = tổng căn lúc không lọc (đã thấy ít nhất một lần). */
    var knownAll = null;
    function filterDescs() {
      var d = [];
      if (state.filter) d.push(T('Thiếu thông tin'));
      if (state.ids) d.push(T('căn được gửi'));
      if (state.status) { var qs = QUICK.filter(function (q) { return q.k === 'status' && q.v === state.status; })[0]; if (!qs) activeChips().forEach(function (c) { if (c.key === 'status') d.push(c.label); }); else d.push(T(qs.label)); }
      if (state.flag) QUICK.forEach(function (q) { if (q.k === 'flag' && q.v === state.flag) d.push(T(q.label)); });
      if (state.pet) d.push(T('Nuôi thú cưng'));
      activeChips().forEach(function (c) { if (c.key !== 'status') d.push(c.label); });
      return d;
    }
    function filterEmpty() {
      var d = filterDescs(), q = state.q.trim(), onlyQ = !d.length && !!q, text;
      if (onlyQ) text = T('Không có căn nào có «{q}». Thử tên đường hoặc khu khác.', { q: q });
      else {
        if (q) d.push(T('từ khoá «{q}»', { q: q }));
        text = knownAll ? T('Đang lọc {filters}. Bỏ lọc để xem cả {n} căn.', { filters: d.join(', '), n: knownAll }) : T('Đang lọc {filters}. Bỏ lọc để xem lại danh sách.', { filters: d.join(', ') });
      }
      return U3.empty({ kind: 'filter', icon: 'sliders', title: T('Không có căn nào khớp'), text: text, btn: { label: onlyQ ? T('Xóa từ khoá') : T('Bỏ lọc'), attrs: 'data-empty-clear' } });
    }
    function clearAllFilters() {
      state.status = state.bedrooms = state.district = state.minPrice = state.maxPrice = ''; state.pet = false; state.flag = ''; state.q = ''; searchEl.value = '';
      if (state.filter) { state.filter = ''; PF.clearQuery('filter'); }
      if (state.ids) { state.ids = ''; state.batchCount = 0; PF.clearQuery('ids'); }
      reload();
    }
    listEl.addEventListener('click', function (e) { if (e.target.closest('[data-empty-clear]')) { PF.haptic.select(); clearAllFilters(); } });
    function render() {
      if (confirmMode()) { var have = {}; flat().forEach(function (m) { have[String(m.id)] = true; }); selected = selected.filter(function (id) { return have[id]; }); }
      renderChips();
      if (!anyFilter() && !selectMode && !loading) knownAll = shownTotal();
      addBtn.hidden = selectMode;
      if (!view().length) {
        var filtered = anyFilter();
        /* DUPBTN 07/12: kho trống không bộ lọc -> khối rỗng đã có nút Thêm căn, ẩn nút + ở đầu trang. */
        if (!filtered && !selectMode) addBtn.hidden = true;
        listEl.__tnHtml = null;
        listEl.innerHTML = filtered ? filterEmpty()
          : U3.empty({ kind: 'first', icon: 'home', title: T('Chưa có căn nào'), text: T('Thêm căn đầu tiên ở đây, hoặc gửi tin cho thuê vào chat bot để bot đọc giúp. Ảnh gửi qua bot sau.'),
            btn: { to: '/listings/new', label: T('Thêm căn'), icon: 'plus' } });
      } else if (sendMode() && sendLoad !== 'ready') {
        listEl.__tnHtml = null;
        listEl.innerHTML = selHead() + (sendLoad === 'error' ? UI.errorState(sendErr, 'danh sách căn gửi được') : rowSkeleton(6));
      } else if (sendMode() && !Object.keys(sendableIds || {}).length) {
        listEl.__tnHtml = null;
        listEl.innerHTML = selHead() + (staleCount ? U3.staleToggle(includeStale, staleCount) : '') +
          UI.emptyState('send', T(sendEmptyTitle || 'Chưa có căn nào gửi được'), T(sendEmptyTitle ? 'Bật công tắc để xem các căn cũ.' : 'Chỉ căn đang đăng mới gửi được cho khách.'));
      } else {
        /* Máy chủ trả mới nhất trước; chế độ chọn giữ thứ tự tạo như v2 để gửi nhiều căn. */
        var visibleItems = sendMode() ? view().slice().reverse() : view();
        function pickCard(l, sub) {
          if (sendMode() && !includeStale && staleIds[String(l.id)]) return '';
          var bad = sendMode() && sendableIds ? !sendableIds[String(l.id)] : false;
          var meta = sendMeta[String(l.id)] || {};
          var h = pickRow(l, selected.indexOf(String(l.id)) >= 0, bad,
            (meta.same_building_label || meta.stale) ? [meta.same_building_label ? esc(meta.same_building_label) : '', UI.staleBadge(meta)].filter(Boolean).join(' ') : undefined);
          return sub ? h.replace('class="v3-lr v3-lr--pick', 'class="v3-lr v3-lr--sub v3-lr--pick') : h;
        }
        var cards = visibleItems.map(function (l) {
          if (!selectMode) return listRow(l);
          if (l.group) {
            var ms = confirmMode() ? confirmMembers(l) : l.group.members.filter(function (m) { return includeStale || !staleIds[String(m.id)]; });
            if (!ms.length) return '';
            var nOn = ms.filter(function (m) { return selected.indexOf(String(m.id)) >= 0; }).length;
            var nOk = confirmMode() ? ms.length : ms.filter(function (m) { return sendableIds && sendableIds[String(m.id)]; }).length;
            return groupPickRow(l, nOn, !nOk) + (nOn ? ms.map(function (m) { return pickCard(m, true); }).join('') : '');
          }
          return pickCard(l, false);
        }).join('');
        UI.setHtml(listEl, (selectMode ? selHead() + (sendMode() && staleCount ? U3.staleToggle(includeStale, staleCount) : '') : selAllRow()) + '<div class="v3-lst">' + cards + '</div>' +
          (items.length < total ? '<button type="button" class="v3-more" data-more>' + esc(TN('Xem thêm ({n} căn)', Math.max(1, shownTotal() - flat().length))) + '</button>' : ''));
        if (UI.scheduleListingAmenities) UI.scheduleListingAmenities(listEl);
      }
      setCount();
    }
    function absorb(data) {
      listingTotal = isFinite(Number(data.listing_total)) && data.listing_total != null ? Number(data.listing_total) : null;
      groupCounts = data.status_group_counts || null; statusCounts = data.status_counts || null; chipCounts = data.chip_counts || null;
      (data.items || []).forEach(function (l) { if (l.district) districts[l.district] = 1; });
      if (state.ids) state.batchCount = Number(data.total) || 0;
      renderChips();
    }

    function reload(quiet) {
      var my = ++seq;
      var oldCount = items.length, scrollY = window.pageYOffset || 0;
      if (!quiet) { renderChips(); items = []; total = 0; setCount(); listEl.__tnHtml = null; listEl.innerHTML = rowSkeleton(6); }
      loading = true;
      function fetchPage(offset, all, first) {
        return API.listings(params(offset)).then(function (data) {
          all = all.concat(data.items || []);
          var count = Number(data.total); if (!isFinite(count)) count = all.length;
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
        items = []; total = 0; setCount(); listEl.__tnHtml = null; listEl.innerHTML = UI.errorState(e, 'danh sách căn'); addBtn.hidden = selectMode; throw e;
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
      var row = listEl.querySelector('[data-pick="' + id + '"]');
      if (row) {
        var checked = selected.indexOf(id) >= 0;
        row.setAttribute('aria-checked', checked ? 'true' : 'false'); row.setAttribute('aria-pressed', checked ? 'true' : 'false');
        row.classList.toggle('is-on', checked);
        var dot = row.querySelector('.v3-ck');
        if (dot) dot.innerHTML = checked ? I.check(14) : '';
      }
      var count = listEl.querySelector('[data-select-count]');
      if (count) count.textContent = selected.length;
    }
    function togglePick(id, row) {
      if (!row) return;
      if (row.getAttribute('aria-disabled') === 'true') {   /* RANUT 08/12: trước đây chạm căn không gửi được thì im lặng */
        PF.haptic.error(); UI.toast(T('Căn này chưa gửi được: cần đang đăng, có giá và có ảnh.')); return;
      }
      var scrollY = window.pageYOffset || 0;
      var pos = selected.indexOf(id);
      if (pos >= 0) selected.splice(pos, 1);
      else if (sendMode() && selected.length >= sendMax) {
        selectToast = T('Tối đa {max} căn; bỏ chọn một căn trước', { max: sendMax });
        UI.toast(selectToast); PF.haptic.error(); return;
      } else selected.push(id);
      PF.haptic.select(); if (isGrouped(id)) render(); else updatePickUI(id); App.refreshChrome(); window.scrollTo(0, scrollY);
    }
    /* BUNDLEGROUP: chạm dòng nhóm = chọn cả nhóm (chỉ các loại gửi được, không quá sendMax); đã chọn rồi thì bỏ cả nhóm. */
    function toggleGroup(key, row) {
      var l = items.filter(function (x) { return x.group && String(x.group.key) === key; })[0]; if (!l) return;
      var ms = confirmMode() ? confirmMembers(l) : l.group.members.filter(function (m) { return includeStale || !staleIds[String(m.id)]; });
      var ids = ms.map(function (m) { return String(m.id); });
      var ok = confirmMode() ? ids : ids.filter(function (id) { return sendableIds && sendableIds[id]; });
      if (!ok.length) { PF.haptic.error(); UI.toast(T('Căn này chưa gửi được: cần đang đăng, có giá và có ảnh.')); return; }
      var scrollY = window.pageYOffset || 0, on = ids.filter(function (id) { return selected.indexOf(id) >= 0; });
      if (on.length) selected = selected.filter(function (id) { return ids.indexOf(id) < 0; });
      else {
        var room = confirmMode() ? ok.length : Math.max(0, sendMax - selected.length), take = ok.slice(0, room);
        take.forEach(function (id) { selected.push(id); });
        if (take.length < ok.length) { UI.toast(T('Tối đa {max} căn; bỏ chọn một căn trước', { max: sendMax })); PF.haptic.error(); if (!take.length) return; }
      }
      PF.haptic.select(); render(); App.refreshChrome(); window.scrollTo(0, scrollY);
    }
    function isGrouped(id) { return items.some(function (l) { return l.group && l.group.ids.indexOf(id) >= 0; }); }
    listEl.addEventListener('click', function (e) {
      if (!selectMode) return;
      var grow = e.target.closest('[data-pick-group]');
      if (grow) { e.preventDefault(); e.stopPropagation(); toggleGroup(String(grow.getAttribute('data-pick-group')), grow); return; }
      var row = e.target.closest('[data-pick]'); if (!row) return;
      e.preventDefault(); e.stopPropagation();
      togglePick(String(row.getAttribute('data-pick')), row);
    }, true);
    listEl.addEventListener('keydown', function (e) {
      if (!selectMode || (e.key !== 'Enter' && e.key !== ' ')) return;
      var grow = e.target.closest && e.target.closest('[data-pick-group]');
      if (grow) { e.preventDefault(); toggleGroup(String(grow.getAttribute('data-pick-group')), grow); return; }
      var row = e.target.closest && e.target.closest('[data-pick]'); if (!row) return;
      e.preventDefault(); togglePick(String(row.getAttribute('data-pick')), row);
    });
    listEl.addEventListener('click', function (e) {
      if (e.target.closest('[data-retry]')) { PF.haptic.tap(); return selectMode && sendLoad === 'error' ? loadSendable() : reload(); }
      if (e.target.closest('[data-more]')) return loadMore();
      if (e.target.closest('[data-select-all]')) { PF.haptic.select(); enterSelect(attnIds(), 'confirm'); return; }
      if (e.target.closest('[data-select-cancel]')) { leaveSelect(); return; }
      var st = e.target.closest('[data-stale]');
      if (st) {
        PF.haptic.select(); includeStale = st.getAttribute('data-stale') === '1';
        if (!includeStale) selected = selected.filter(function (k) { return !staleIds[k]; });
        render(); App.refreshChrome(); loadSendable();
      }
    });


    /* ---------- BULKCONFIRM 16/12: xác nhận / đánh dấu đã thuê nhiều căn một lúc ---------- */
    function bulkTitles(ids) {
      var map = {}; flat().forEach(function (m) { map[String(m.id)] = titleOf(m); });
      return ids.reduce(function (o, id) { o[id] = map[id] || id; return o; }, {});
    }
    function bulkFail(e) {
      bulkBusy = false; PF.haptic.error();
      if (e && e.status === 401) { leaveSelect(); listEl.__tnHtml = null; listEl.innerHTML = UI.errorState(e, 'danh sách căn'); return; }
      UI.toast(UI.errorText(e)); App.refreshChrome();
    }
    /* Sau khi xong: toàn bộ ok -> toast thành công, thoát chế độ; có căn lỗi -> toast một phần, giữ các căn lỗi ở trạng thái đã chọn. */
    function bulkDone(ids, d, action) {
      var res = (d && d.results) || [], okIds = [], byId = {};
      res.forEach(function (r) { byId[String(r.id)] = r; if (r.ok) okIds.push(String(r.id)); });
      var n = ids.length, ok = okIds.length, fail = n - ok;
      bulkBusy = false;
      var titles = bulkTitles(ids);
      var asks = action === 'rented' ? ids.filter(function (id) { var f = byId[id] && byId[id].ok && byId[id].followup; return f && ((f.ask_renter || []).length || (f.open_viewings || []).length); })
        .map(function (id) { return { id: id, title: titles[id], fu: byId[id].followup }; }) : [];
      if (!fail) {
        PF.haptic.success();
        if (!(action === 'rented' && asks.length)) UI.toast(action === 'rented' ? TN('Đã đánh dấu {n} căn đã thuê', ok) : (d.warning_vi ? T(d.warning_vi) : TN('Đã xác nhận {n} căn còn trống', ok)));
        leaveSelect();
      } else {
        PF.haptic.error();
        UI.toast(T('{ok}/{n} căn đã cập nhật; {fail} căn lỗi, thử lại', { ok: ok, n: n, fail: fail }));
        selected = ids.filter(function (id) { return okIds.indexOf(id) < 0; });
        render(); App.refreshChrome();
      }
      reload(true).then(function () { followChain(asks); }, function () { followChain(asks); });
    }
    function bulkRun(action) {
      if (bulkBusy || !selected.length) return;
      var ids = selected.slice();
      bulkBusy = true; App.refreshChrome();
      API.bulkListingStatus(ids, action).then(function (d) { bulkDone(ids, d, action); }, bulkFail);
    }
    function bulkRented() {
      if (bulkBusy || !selected.length) return;
      var n = selected.length;
      PF.confirm(TN('Đánh dấu {n} căn là đã thuê?', n), function (yes) { if (yes) bulkRun('rented'); });
    }
    /* Câu hỏi theo sau «Đã thuê» (db.deal_outcome.after_rented_followup): lần lượt từng căn có câu hỏi; đóng / trả lời hộp này thì mở hộp kế. */
    function followChain(list) {
      var i = 0, m = list.length;
      (function next() {
        if (i >= m) return;
        var cur = list[i++], idx = i;
        var sh = UI.sheet(T('Căn {i}/{m}: {name}', { i: idx, m: m, name: cur.title }), function (body, h) {
          body.innerHTML = '<p class="form-error" role="alert" data-err hidden></p>' + rentedFollowup(cur.fu);
          var err = body.querySelector('[data-err]'), busy = false, key = API.newKey();
          function cardsLeft() { return body.querySelectorAll('.tn-card').length; }
          body.addEventListener('click', function (ev) {
            var vw = ev.target.closest('[data-vw-cancel]');
            if (vw) {
              if (busy) return; PF.haptic.tap();
              PF.confirm(T('Hủy lịch xem này? Lịch sẽ chuyển sang Đã hủy.'), function (yes) {
                if (!yes || busy) return; busy = true; err.hidden = true;
                API.cancelViewing(vw.getAttribute('data-vw-cancel'), false).then(function () { busy = false; PF.haptic.success(); vw.closest('.tn-card').remove(); UI.toast(T('Đã hủy lịch xem')); if (!cardsLeft()) h.close(); },
                  function (e) { busy = false; err.textContent = UI.errorText(e); err.hidden = false; });
              });
              return;
            }
            var rb = ev.target.closest('[data-rb]');
            if (rb) {
              if (busy) return; PF.haptic.tap(); busy = true; err.hidden = true;
              var card = rb.closest('.tn-card');
              API.answerRentedBy(cur.id, rb.getAttribute('data-rb') || null, key).then(function () { busy = false; PF.haptic.success(); card.remove(); UI.toast(T('Đã ghi nhận')); if (!cardsLeft()) h.close(); },
                function (e) { busy = false; err.textContent = UI.errorText(e); err.hidden = false; });
            }
          });
        });
        var box = sh.box, mo = new MutationObserver(function () { if (!box.isConnected) { mo.disconnect(); next(); } });
        mo.observe(document.body, { childList: true, subtree: true });
      })();
    }

    var timer = null;
    searchEl.addEventListener('input', function () {
      clearTimeout(timer);
      if (confirmMode()) leaveSelect();
      timer = setTimeout(function () { state.q = searchEl.value; reload(); }, 300);
    });
    searchEl.addEventListener('keydown', function (e) { if (e.key === 'Enter') { clearTimeout(timer); state.q = searchEl.value; reload(); searchEl.blur(); } });

    /* Tên môi giới cho hàng 3: GET /api/profile; lỗi thì bỏ qua (hàng 3 chỉ còn trạng thái). */
    if (API.profile) API.profile().then(function (p) { var v = p && (p.id != null ? p.id : p.broker_id); viewerId = v != null ? String(v) : ''; if (items.length) render(); }, function () {});
    var fresh = UI.watch(el, reload);
    fresh.reload(false);
    return { buttons: function () {
      if (confirmMode()) {
        if (!selected.length) return {};
        return { main: { text: T('Xác nhận còn trống ({n})', { n: selected.length }), onClick: function () { bulkRun('available'); }, disabled: bulkBusy, loading: bulkBusy },
          secondary: { text: T('Đã thuê ({n})', { n: selected.length }), onClick: bulkRented, disabled: bulkBusy } };
      }
      if (!selectMode || sendLoad !== 'ready' || !selected.length) return {};
      return { main: { text: T('Tiếp ({n})', { n: selected.length }), onClick: function () {
        App.go('/send/clients', { ids: selected.join(',') });
      } }, secondary: { text: T(allSelectedHidden() ? 'Hiện lại trên trang công khai' : 'Ẩn khỏi trang công khai'),
        onClick: toggleHide, disabled: hideBusy, loading: hideBusy } };
    }, onBack: leaveSelect };
  });

  /* BUNDLEGROUP 14/12: nhãn một loại căn trên thanh chọn loại của trang nhóm (0 phòng ngủ = Studio). */
  function typeLabel(l) { return l.bedrooms === 0 || String(l.bedroom_label) === '0PN' ? 'Studio' : bedRow(l); }

  /* ---------- sửa giá ngay trên chi tiết căn ----------
   * Một ô + nút Lưu trong bảng. Gửi PUT /api/listing/<id> {fields:{price_vnd}}: cùng đường máy chủ với form Sửa
   * (listing_rules.edit_listing_field như bot), nhận 13tr / 12.5tr / 12500000. Lỗi tiếng Việt của máy chủ hiện dưới ô. */
  function priceSheet(l, onDone) {
    var busy = false;
    UI.sheet(T('Giá thuê'), function (body, sh) {
      var cur = fmtFullMoney(l.price_vnd);
      body.innerHTML = '<div class="field"><label class="field__label" for="price-in">' + esc(T('Giá thuê mỗi tháng (đồng)')) + '</label>' +
        '<input id="price-in" type="text" inputmode="decimal" autocomplete="off" placeholder="' + esc(T('Ví dụ 13tr hoặc 12,5tr')) + '" aria-describedby="price-err" value=""' + '>' +
        (cur ? '<p class="tn-hint">' + esc(T('Đang là {price}', { price: cur })) + '</p>' : '') + '</div>' +
        '<p class="form-error" id="price-err" role="alert" data-err hidden></p>' +
        '<div class="sheet__actions"><button type="button" class="btn btn--primary" data-price-save>' + esc(T('Lưu')) + '</button></div>';
      var input = body.querySelector('#price-in'), err = body.querySelector('[data-err]'), btn = body.querySelector('[data-price-save]');
      function fail(text) { err.textContent = text; err.hidden = false; input.setAttribute('aria-invalid', 'true'); }
      function save() {
        if (busy) return;
        var raw = input.value.trim();
        err.hidden = true; input.removeAttribute('aria-invalid');
        if (!raw) { PF.haptic.error(); fail(T('Nhập giá thuê trước khi lưu.')); return; }
        busy = true; btn.disabled = true; btn.textContent = T('Đang lưu…');
        API.updateListing(l.id, { price_vnd: window.TrueNestForms.moneyParse(raw).value }).then(function () {
          busy = false; PF.haptic.success(); sh.close(); UI.toast(T('Đã cập nhật giá thuê')); if (onDone) onDone();
        }, function (e) {
          busy = false; btn.disabled = false; btn.textContent = T('Lưu'); PF.haptic.error();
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
    if (v == null || v === '') return unit ? T(unit) : '';
    var n = Number(v), big = isFinite(n) && n >= 1000, base = big ? n.toLocaleString(EN_ ? 'en-US' : 'vi-VN') : String(v);
    if (!unit) return big ? base + 'đ' : base;
    if (unit.charAt(0) === 'đ') return base + T(unit);
    return (big ? base + 'đ' : base) + ' · ' + T(unit);
  }
  function fmtIso(v) { return UI.isoDay(v); }
  /* SRCINFO 13/12 (Khanh, mẫu source-info-13-12 01a/02/04a): khối «Nguồn tin» cuối trang chi tiết, sau «Ghi chú riêng».
   * Máy chủ chỉ gửi d.source cho môi giới chủ căn (GET /api/listing/<id>); căn cũ không ghi kênh -> null -> ẩn cả khối.
   * Không tên người gửi; Nhóm chỉ có với căn từ nhóm Telegram; Zalo/WhatsApp chỉ Kênh + Nhận lúc kèm phụ đề cầu. */
  var SRC_CH = { telegram: ['send', 'Telegram'], zalo: ['messageCircle', 'Zalo'], whatsapp: ['messageCircle', 'WhatsApp'], app: ['pencil', 'Gõ trong ứng dụng'] };
  var SRC_BRAND = { telegram: 1, zalo: 1, whatsapp: 1 };   /* CHANLOGO 13/12: kênh có logo hãng (kiểu A, ô nhỏ); 'app' giữ icon chung */;
  var SRC_SUB = { zalo: 'Chuyển tiếp qua cầu Zalo', whatsapp: 'Chuyển tiếp qua cầu WhatsApp' };
  function sourceWhen(sec) {
    var n = Number(sec); if (!isFinite(n) || n <= 0) return '';
    var t = new Date((n + 7 * 3600) * 1000), p2 = function (x) { return (x < 10 ? '0' : '') + x; };   /* giờ Việt Nam như UI.fmtDateTime */
    var hm = p2(t.getUTCHours()) + ':' + p2(t.getUTCMinutes());
    return (EN_ ? UI.dayShort(n) + ' ' + t.getUTCFullYear() : p2(t.getUTCDate()) + '/' + p2(t.getUTCMonth() + 1) + '/' + t.getUTCFullYear()) + ' · ' + hm;
  }
  function sourceBlock(src) {
    var ch = src && SRC_CH[src.channel];
    if (!ch) return '';
    var rows = [U3.row({ icon: SRC_BRAND[src.channel] ? '' : ch[0], brand: SRC_BRAND[src.channel] ? src.channel : '', label: T('Kênh'), sub: SRC_SUB[src.channel] ? T(SRC_SUB[src.channel]) : '', val: src.channel === 'app' ? T(ch[1]) : ch[1], attrs: ' data-src="channel"' })];
    if (src.channel === 'telegram' && cleanLabel(src.group)) rows.push(U3.row({ icon: 'users', label: T('Nhóm'), val: src.group, attrs: ' data-src="group"' }));
    var when = sourceWhen(src.at);
    if (when) rows.push(U3.row({ icon: 'clock', label: T(src.channel === 'app' ? 'Tạo lúc' : 'Nhận lúc'), val: when, attrs: ' data-src="at"' }));
    return UI.sec(T('Nguồn tin')) + '<div class="tn-rows v3-src" data-source="' + esc(src.channel) + '">' + rows.join('') + '</div>' +
      '<p class="v3-src-note">' + I.lock(13) + '<span>' + esc(T('Chỉ môi giới của căn này thấy, khách không thấy')) + '</span></p>';
  }
  function detailSkeleton() {
    return '<div role="status" aria-label="' + esc(T('Đang tải')) + '"><div class="tn-detail__hero">' + UI.sb('100%', 166, 'height:auto;aspect-ratio:4/3;border-radius:var(--r-card)') + '</div>' +
      '<div class="tn-dh">' + UI.sb('40%', 36) + UI.sb('75%', 18, 'margin-top:6px') + UI.sb('55%', 22, 'margin-top:8px') + UI.sb('70%', 16, 'margin-top:4px') + '</div>' +
      '<div class="tn-facts">' + [1, 2, 3, 4].map(function () { return '<div class="tn-fact">' + UI.sb('20px', 20) + UI.sb('55%', 15, 'margin-top:4px') + UI.sb('70%', 12, 'margin-top:2px') + '</div>'; }).join('') + '</div></div>';
  }

  function detailValue(d, field, value, label) {
    var row = (d.quality_rows || []).filter(function (x) { return x.field === field; })[0];
    if (value !== null && value !== undefined && value !== '') return { value: String(value), missing: false };
    return row ? { value: T('Chưa có'), missing: true, points: Math.max(0, Number(row.max) - Number(row.earned)), label: label || row.label } : null;
  }
  function detailTip(x) { return x && x.missing ? ' data-tip="' + esc(TN('Thêm {label} để tăng điểm chất lượng tin (+{points} điểm)', x.points, { label: T(x.label), points: x.points })) + '"' : ''; }
  function qualitySheetHtml(rows, score, recommended) {
    var more = (recommended || []).map(function (rec) {
      var q = (rows || []).filter(function (x) { return x.field === rec.field; })[0] || {};
      return UI.row({ icon: 'alert', label: T(rec.label), sub: T(q.reason || 'Bổ sung thông tin này'), val: q.max != null ? '+' + (Number(q.max) - Number(q.earned || 0)) : '' });
    });
    var moreHtml = more.length ? UI.sec(T('Nên thêm')) + UI.rows(more) : '';
    return moreHtml + UI.rows((rows || []).map(function (r) {
      return UI.row({ icon: r.ok ? 'check' : 'alert', label: T(r.label),
        sub: r.ok ? T('Đã đủ') : T(r.reason), val: r.earned + '/' + r.max });
    })) + '<div class="tn-score-total">' + esc(T('Tổng điểm')) + ' <b>' + Math.round(Number(score) || 0) + '/100</b></div>';
  }
  function fmtFullMoney(v) { return v === null || v === undefined || v === '' ? '' : UI.fmtMoney(v) + T('/tháng'); }
  function fmtDirection(v) { return T(({ north:'Bắc', northeast:'Đông Bắc', east:'Đông', southeast:'Đông Nam', south:'Nam', southwest:'Tây Nam', west:'Tây', northwest:'Tây Bắc' })[v] || v || ''); }
  function fmtType(v) { return T(({ apartment:'Căn hộ', studio:'Studio', house:'Nhà', villa:'Biệt thự', room:'Phòng' })[v] || v || ''); }
  /* Nhan may chu gui (nhom ma dung chung) -> tieng Anh qua bang; khong co thi giu nguyen. */
  function tl(v) { return v == null ? '' : T(String(v)); }
  function tlList(a) { return (a || []).map(tl).join(', '); }
  /* map_hint: may chu gui {kind, points, text}; tieng Anh dung lai cau tu kind + points. */
  function mapHintText(h) {
    if (!EN_) return h.text;
    var pts = Number(h.points) || 0;
    if (h.kind === 'confirm_area') return T('Vui lòng xác nhận khu vực để hiển thị vị trí gần đúng.');
    var what = h.kind === 'add_ward' ? 'phường' : h.kind === 'add_building' ? 'tên tòa nhà' : h.kind === 'add_street' ? 'tên đường' : '';
    if (!what) return h.text;
    return pts ? T('Thêm ' + what + ' để có vị trí gần đúng và hoàn thiện mục này ({points} điểm).', { points: pts }) : T('Thêm ' + what + ' để có vị trí gần đúng.');
  }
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
    if (!m) return '';
    var rangeKeys = ['price', 'median', 'p25', 'p75', 'min', 'max'];
    var hasRange = rangeKeys.some(function (key) { return Object.prototype.hasOwnProperty.call(m, key); });
    if (hasRange) {
      var valid = rangeKeys.every(function (key) { return typeof m[key] === 'number' && isFinite(m[key]); });
      valid = valid && m.min < m.max && m.min <= m.p25 && m.p25 <= m.p75 && m.p75 <= m.max &&
        m.min <= m.median && m.median <= m.max;
      if (!valid) return '<div class="tn-mkb tn-mkb--empty">' + esc(T('Chưa đủ dữ liệu để so sánh giá')) + '</div>';
      var span = m.max - m.min;
      function pos(value) { return Math.max(0, Math.min(100, (value - m.min) / span * 100)).toFixed(2) + '%'; }
      function money(value) {
        if (EN_) return UI.fmtMoney(value);
        var millions = Math.round(value / 10000) / 100;
        return String(millions).replace('.', ',') + 'tr';
      }
      function mkTitle(label) {
        var x = EN_ && /^(thấp hơn|cao hơn) (\d+)%/.exec(String(label || ''));
        if (x) return T(x[1] + ' {pct}% so với trung vị căn cùng quận, số PN, loại nhà', { pct: x[2] });
        if (EN_ && label === 'ngang trung vị căn cùng quận, số PN, loại nhà') return T(label);
        return label || '';
      }
      var dot = pos(m.price);
      var pct = typeof m.vs_median_pct === 'number' && isFinite(m.vs_median_pct) ? m.vs_median_pct :
        (m.median ? (m.price - m.median) / m.median * 100 : 0);
      var cls = Math.abs(pct) < 0.5 ? 'tn-mk--flat' : (pct < 0 ? 'tn-mk--good' : 'tn-mk--high');
      var verdict = Math.abs(pct) < 0.5 ? T('Sát trung vị') :
        T(pct < 0 ? 'Thấp hơn trung vị {pct}%' : 'Cao hơn trung vị {pct}%', { pct: Math.round(Math.abs(pct)) });
      var arrow = Math.abs(pct) < 0.5 ? '<path d="M5 12h14"/>' :
        (pct < 0 ? '<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/>' : '<path d="m5 12 7-7 7 7"/><path d="M12 19V5"/>');
      var icon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">' + arrow + '</svg>';
      var bandLeft = pos(m.p25), bandWidth = ((m.p75 - m.p25) / span * 100).toFixed(2) + '%';
      var count = m.count != null && m.count !== '' ? '<small> · ' + esc(TN('{n} căn', m.count)) + '</small>' : '';
      return '<div class="tn-mkb tn-mk ' + cls + '" title="' + esc(mkTitle(m.label_vi)) + '">' +
        '<div class="tn-mkb__verdict">' + icon + '<span>' + esc(verdict) + count + '</span></div>' +
        '<div class="tn-mkb__bar"><div class="tn-mkb__track"></div>' +
        '<div class="tn-mkb__band" style="left:' + bandLeft + ';width:' + bandWidth + '"></div>' +
        '<div class="tn-mkb__med" style="left:' + pos(m.median) + '"></div>' +
        '<div class="tn-mkb__dot" style="left:' + dot + '"></div></div>' +
        '<div class="tn-mkb__ends"><span>' + esc(money(m.min)) + '</span><span>' + esc(money(m.max)) + '</span></div></div>';
    }
    var hasPct = typeof m.vs_median_pct === 'number' && isFinite(m.vs_median_pct), pct = hasPct ? m.vs_median_pct : 0;
    if (!hasPct && !m.label_vi) return '';
    var cls = hasPct ? (Math.abs(pct) < 0.5 ? 'tn-mk--flat' : (pct < 0 ? 'tn-mk--good' : 'tn-mk--high')) : 'tn-mk--flat';
    var label = String(m.label_vi || ''), text = label.charAt(0).toUpperCase() + label.slice(1);
    function mkTitle(l2) {
      var x = EN_ && /^(thấp hơn|cao hơn) (\d+)%/.exec(String(l2 || ''));
      if (x) return T(x[1] + ' {pct}% so với trung vị căn cùng quận, số PN, loại nhà', { pct: x[2] });
      return EN_ ? T(l2) : l2;
    }
    if (hasPct) {
      text = Math.abs(pct) < 0.5 ? T('Sát trung vị') : T(pct < 0 ? 'Thấp hơn trung vị {pct}%' : 'Cao hơn trung vị {pct}%', { pct: Math.round(Math.abs(pct)) });
      if (m.count != null && m.count !== '') text += ' · ' + TN('{n} căn tương tự', m.count);
    }
    var title = [mkTitle(label), T(m.source_label_vi || '')].filter(Boolean).join(' · ');
    return '<span class="tn-mk ' + cls + '" title="' + esc(title) + '">' + I.chart(14) + '<span>' + esc(text) + '</span></span>';
  }
  function detailPetLabel(d) {
    var policy = String(d.pet_policy || '').toLowerCase();
    if (['allowed', 'yes', 'small_only'].indexOf(policy) >= 0) return T('Có');
    if (['not_allowed', 'no', 'none', 'no_pets'].indexOf(policy) >= 0) return T('Không');
    return tl(d.labels && d.labels.pet_policy);
  }
  /* STATUSROW 16/12: khối «Tình trạng» ở chi tiết căn (broker): công tắc phân đoạn «Còn trống | Đã thuê» (nửa nhô = tình trạng hiện tại, tình trạng khác thì không nửa nào nhô).
   * Căn cần làm mới (needs_refresh): không nửa nào nhô; chạm «Còn trống» gọi refreshListing. Nháp / chờ bổ sung: không có khối. */
  function statusChipsRow(d, st) {
    if (WAITING.indexOf(d.status) >= 0) return '';
    var refresh = AVAILABLE.indexOf(d.status) >= 0 && d.needs_refresh === true;
    var pos = refresh ? 'none' : d.status === 'submitted' || d.status === 'active' ? '0' : d.status === 'rented' ? '1' : 'none';   /* cần làm mới = đang hỏi lại: không nửa nào nhô; chạm «Còn trống» = xác nhận còn trống */
    function half(code, label, i) { return '<button type="button" role="radio" aria-checked="' + (pos === String(i)) + '" data-st-chip="' + code + '" data-i="' + i + '">' + esc(label) + '</button>'; }
    return '<div class="tn-r v3-strow" data-status-chips>' + I.refresh(22) + '<span class="tn-r__t"><b>' + esc(T('Tình trạng')) + '</b>' +
      (refresh ? '<small class="v3-strow__warn" data-st-warn>' + esc(T('Cần xác nhận')) + '</small>' : '') + '</span>' +
      '<div class="v3-sw" role="radiogroup" aria-label="' + esc(T('Tình trạng')) + '" data-pos="' + pos + '">' + half(refresh ? 'refresh' : 'submitted', T('Còn trống'), 0) + (pos === 'none' ? '<span class="v3-sw__div" aria-hidden="true"></span>' : '') + half('rented', T('Đã thuê'), 1) + '</div></div>';
  }
  function renderDetail(d, options) {
    options = options || { mode: 'broker' };
    var marks = options.marks || {};   /* mode 'preview' (admin danh mục): chấm 'bạn chọn' / 'bổ sung' của từng trường */
    function mk(field) { return marks[field] === 'chosen' ? 'bạn chọn' : marks[field] === 'filled' ? 'bổ sung' : ''; }
    function mkSmall(field) { return mk(field) ? ' <small class="v3-pv-mk">' + esc(mk(field)) + '</small>' : ''; }
    var id = String(d.id), st = UI.listingStatus(d), score = Math.round(Number(d.quality_score) || 0);
    var scoreKey = score >= 80 ? 'open' : score >= 50 ? 'soon' : 'urgent';
    var gallery = UI.listingGallery(d, 'tn-hero', st, true), heroLabel = st.key === 'open' ? T('Còn trống') : st.label;
    var h = '<div class="tn-detail" data-detail-id="' + esc(d.id) + '"><div class="tn-detail__hero">' + gallery +
      (options.mode === 'broker' ? '<button type="button" class="v3-hero-st tn-s-' + st.key + '" data-act="status"><i class="v3-dot v3-dot--' + (DOT[st.key] || 'soon') + '"></i>' + esc(heroLabel) + '</button>' : '') + '</div>';
    var missing = d.missing_required || [];
    h += '<div class="tn-dh"><div class="tn-dp"><span class="tn-num">' + esc((EN_ && d.price ? UI.moneyEn(d.price) : d.price) || UI.fmtPrice(d.price_vnd) || T('Chưa có giá')) + '</span><small>' + esc(T('/tháng')) + '</small>' + mkSmall('price_vnd') + '</div>' +
      '<h1 class="tn-dn">' + esc(U3.listingHead(d, addressLine(d)) || UI.listingTitle(d)) + '</h1>' + marketLine(d.market) + dupLine(d) + '</div>' + (options.typeBar || '');
    var specs = [
      ['bed',T('Phòng ngủ'), 'bedrooms', d.bedrooms != null ? d.bedrooms : cleanLabel(d.bedroom_label)], ['bath',T('Phòng tắm'),'bathrooms', d.bathrooms != null ? d.bathrooms : ''], ['area', T(bothAreas(d) ? 'Đất · Sàn' : 'Diện tích'), 'area_m2', bothAreas(d) ? d.land_area_m2 + ' · ' + d.floor_area_m2 + ' m²' : areaText(d)], ['sofa',T('Nội thất'),'furnishing', tl(d.labels && d.labels.furnishing)],
      ['eye',T('Tầm nhìn'),'view', tlList(d.view_labels)], ['paw',T('Thú cưng'),'pet_policy', detailPetLabel(d)],
      ['calendar',T('Trống từ'),'available_from', d.availability && d.availability.state === 'unavailable' ? '—' : d.availability && d.availability.state === 'unknown' ? '' : UI.availText(d.availability) || fmtIso(d.available_from)], ['tag',T('Cọc'),'deposit_months', d.deposit_months ? TN('{n} tháng', d.deposit_months) : '']
    ];
    var pt = String(d.property_type || '').toLowerCase();
    specs = specs.map(function (x) { var v = detailValue(d, x[2], x[3], x[1]); return v ? { icon:x[0], label:x[1], field:x[2], value:v.missing ? T('Chưa rõ') : v.value, missing:v.missing, tip:detailTip(v) } : { icon:x[0], label:x[1], field:x[2], value:T('Chưa rõ'), missing:true, tip:'' }; });
    var factsHtml = '<div class="tn-facts">' + specs.map(function (x) { var tag = x.missing && options.mode === 'broker' ? 'button' : 'div'; return '<' + tag + (tag === 'button' ? ' type="button"' : '') + ' class="tn-fact' + (x.missing ? ' is-missing' : '') + '" data-field="' + esc(x.field) + '" data-icon="' + esc(x.icon) + '"' + (x.missing && options.mode === 'broker' ? ' data-edit-field="' + esc(x.field) + '"' : '') + x.tip + '>' + I[x.icon](20) + '<b>' + esc(x.value) + '</b><span>' + esc(x.label) + '</span></' + tag + '>'; }).join('') + '</div>';
    var factsDone = false;
    if (options.mode === 'broker') {
      /* Thẻ chủ nhà (mẫu 03): avatar chữ cái đầu + "Chủ nhà" + số + nút Gọi chủ nhà (UI.bindCalls -> PF.openTel). Chưa có tên thì avatar CN. */
      var ownerName = cleanLabel(d.landlord_name || d.owner_name), ownerLetters = ownerName ? ownerName.split(/\s+/).filter(Boolean).slice(-2).map(function (w) { return w.charAt(0); }).join('').toUpperCase() : 'CN';
      var whoCard = d.landlord_phone ? '<div class="v3-who"><span class="v3-av" aria-hidden="true">' + esc(ownerLetters) + '</span><span class="v3-who__t"><b>' + esc(ownerName ? T('Chủ nhà · {name}', { name: ownerName }) : T('Chủ nhà')) + '</b><span class="v3-mono">' + esc(d.landlord_phone) + '</span></span><button type="button" class="tn-call" data-call="' + esc(d.landlord_phone) + '" aria-label="' + esc(T('Gọi chủ nhà')) + '"><i>' + I.phone(18) + '</i></button></div>' : '<div class="tn-grp tn-detail-contact"><button type="button" class="tn-r" data-edit-field="landlord_phone"><span class="tn-r__t">' + esc(T('Chủ nhà · Chưa có')) + '</span></button></div>';
      var ownLabel = d.phone_is_own && d.phone_own_label_vi ? '<span class="tn-own">' + esc(EN_ ? T('Số của __ADDRESS__') : d.phone_own_label_vi) + '</span>' : '';
      var postRow = d.phone ? '<div class="tn-r"><span class="tn-r__t"><span class="tn-c-l">' + esc(T('Số trong tin')) + '</span><span class="tn-mono tn-c-n">' + esc(d.phone) + '</span>' + ownLabel + '</span><button type="button" class="tn-call tn-call--q" data-call="' + esc(d.phone) + '" aria-label="' + esc(T('Gọi số trong tin')) + '"><i>' + I.phone(18) + '</i></button></div>' : '<button type="button" class="tn-r" data-edit-field="primary_phone"><span class="tn-r__t">' + esc(T('Số trong tin · Chưa có')) + '</span></button>';
      h += whoCard + factsHtml + '<div class="tn-grp tn-detail-contact">' + postRow + '</div>'; factsDone = true;
      var firstMissing = missing[0], lack = firstMissing ? '<span class="tn-lack" data-edit-field="' + esc(firstMissing.field) + '">' + I.alert(14) + esc(TN('Thiếu {n} mục', missing.length)) + '</span>' : '';
      var langs = { vi:'Tiếng Việt', en:'English', ko:'한국어', zh:'中文', ru:'Русский' };
      /* STATUSROW 16/12 (Khanh duyệt): khối «Tình trạng» 2 chip [Còn trống] [Đã thuê] là dòng ĐẦU của nhóm bo góc (khoảng cách khối do nhóm lo); chạm chip đổi ngay (statusChips). Nháp / chờ bổ sung: không có khối. */
      h += '<div class="tn-grp tn-detail-work">' + statusChipsRow(d, st) + '<a class="tn-r" href="' + U3.href('/listings/' + id + '/clients') + '" data-go="/listings/' + id + '/clients">' + I.users(22) + '<span class="tn-r__t"><b>' + esc(T('Khách phù hợp với căn này')) + '</b><small data-match-names></small></span><span class="tn-r__v" data-match-count>…</span>' + I.chevron(16) + '</a>' +
        '<a class="tn-r" href="' + U3.href('/listings/' + id + '/edit') + '" data-go="/listings/' + id + '/edit">' + I.pencil(22) + '<span class="tn-r__t"><b>' + esc(T('Sửa thông tin')) + '</b></span>' + lack + I.chevron(16) + '</a>' +
        (d.photos_deep_link && Number(d.photo_count) === 0 ? '<a class="tn-photo-link" href="#" data-photo-link="' + esc(d.photos_deep_link) + '">' + esc(T('Thêm ảnh qua bot')) + '</a>' : '') +
        '<a class="tn-r" href="' + U3.href('/listings/' + id + '/post') + '" data-go="/listings/' + id + '/post">' + I.doc(22) + '<span class="tn-r__t"><b>' + esc(T('Bài đăng')) + '</b></span>' + ((d.post_langs || []).length ? '<span class="tn-r__v">' + esc(d.post_langs.map(function (x) { return langs[x] || x; }).join(', ')) + '</span>' : '') + I.chevron(16) + '</a>' +
        '<button type="button" class="tn-r tn-r--act" data-copy-link>' + I.link(22) + '<span class="tn-r__t"><b>' + esc(T('Sao chép link')) + '</b><small>' + esc(T('Dán vào Zalo, WhatsApp')) + '</small></span></button></div>';
      /* LISTINGREPORT L4: thẻ «Hiệu quả của căn» thay mục hoạt động cũ (pages-report.js tải số khi chi tiết đã vẽ); giữ khung data-bookings. */
      h += '<div class="lr-slot" data-lr-slot></div><div data-bookings hidden><div data-bk></div></div>';
    }
    if (!factsDone) h += factsHtml;
    if (d.map) {
      var mapRoad = String(d.address || '').replace(/^\s*\d+[A-Za-z]?[-/]?\d*\s+/, '');
      var mapLabel = T(d.map.label) + (mapRoad ? ' · ' + mapRoad : '');
      h += '<section class="tn-card tn-map" data-map-level="' + esc(d.map.level) + '"><a class="tn-map__media" href="' + esc(d.map.maps_url) + '" target="_blank" rel="noopener noreferrer"><img src="' + esc(mapImageUrl(d.map)) + '" data-map-url-light="' + esc(d.map.url) + '" data-map-url-dark="' + esc(d.map.url_dark) + '" alt="' + esc(T(d.map.label)) + '" onerror="this.closest(\'.tn-map\').remove()"><span class="tn-map__chip">' + UI.ICON.pin(16) + esc(mapLabel) + '</span></a><a class="tn-map__link" href="' + esc(d.map.maps_url) + '" target="_blank" rel="noopener noreferrer">' + UI.ICON.pin(22) + '<b>' + esc(T('Mở Google Maps')) + '</b><span class="tn-map__chev">' + UI.ICON.chevron(16) + '</span></a></section>';
    }
    if ((d.amenities || []).length) h += UI.sec(T('Tiện ích'), mk('amenities') ? '<span class="v3-adm-secn">' + esc(mk('amenities')) + '</span>' : '') + '<div class="tn-card tn-tagbox tn-tagbox--amenities">' + d.amenities.map(function (x) { var auto = (d.amenities_auto || []).indexOf(x) >= 0; return '<span class="tn-am"' + (auto ? ' data-auto="1"' : '') + '>' + UI.amenityIcon(x) + esc(T(x)) + '</span>'; }).join('') + '</div>' + ((d.amenities_auto || []).length ? '<p class="tn-hint tn-am-note">' + esc(T('Mục viền nét đứt: em tự đọc từ bài. Sai thì gỡ ở Sửa.')) + '</p>' : '');
    if ((d.highlights || []).length) h += UI.sec(T('Điểm nổi bật'), mk('highlights') ? '<span class="v3-adm-secn">' + esc(mk('highlights')) + '</span>' : '') + '<div class="tn-card tn-tagbox tn-tagbox--highlights">' + d.highlights.map(function (x) { return '<span class="tn-tg tn-tg--hl">' + esc(x) + '</span>'; }).join('') + '</div>';
    function r(icon, label, field, value) {
      label = T(label); var v = detailValue(d, field, value, label); if (!v) return '';
      var add = v.missing && options.mode === 'broker';
      if (field === 'price_vnd' && !v.missing && options.mode === 'broker')   /* chạm hàng Giá mở bảng nhập giá mới (cùng đường PUT /api/listing/<id> như form Sửa) */
        return UI.row({ btn:'data-price-edit', icon:icon, label:label, val:v.value, attrs:' data-field="price_vnd" data-icon="' + esc(icon) + '"' });
      return UI.row({ btn:add ? 'data-edit-path="/listings/' + id + '/edit" data-edit-field="' + esc(field) + '"' : '', icon:icon, label:label, sub:mk(field),
        val:v.missing ? (add ? T('+ Chưa có') : T('Chưa có')) : v.value, valAttrs:add ? ' data-missing="true"' : '',
        attrs:' data-field="' + esc(field) + '" data-icon="' + esc(icon) + '"' });
    }
    var area = UI.areaLabel(d), areaV = detailValue(d, 'ward', area, T('Khu vực'));
    var posRows = r('pin','Địa chỉ','street',d.address) + (d.house_number ? r('pin','Số nhà','house_number',d.house_number) : '') + r('map','Khu vực','ward',area) + r('building','Tòa nhà','building_name',d.building_name) + r('door','Căn số','unit_number',d.unit_number) + r('home','Loại nhà','property_type',tl(d.labels && d.labels.property_type) || fmtType(d.property_type)) + r('compass','Hướng ban công','balcony_direction',fmtDirection(d.balcony_direction)) + r('eye','Tầm nhìn','view',tlList(d.view_labels)) +
      (pt === 'apartment' || pt === 'studio' ? r('stairs','Tầng','floor_number',d.floor_number != null ? d.floor_number : '') : '') +
      (pt === 'house' || pt === 'villa' ? r('pin','Hẻm/mặt tiền','alley_info',tl(d.alley_label || d.alley_info || '')) + r('stairs','Số tầng nhà','house_floors',d.house_floors != null ? TN('{n} tầng', d.house_floors) : '') : '');
    if (d.map_hint) posRows += '<p class="tn-map-hint">' + esc(mapHintText(d.map_hint)) + '</p>';
    var terms = r('wallet','Giá thuê','price_vnd',fmtFullMoney(d.price_vnd)) + r('calendar','Có thể vào ở từ','available_from',UI.availText(d.availability) || fmtIso(d.available_from)) + r('clock','Thuê tối thiểu','min_lease_months',d.min_lease_months ? TN('{n} tháng', d.min_lease_months) : '') + r('paw','Nuôi thú cưng','pet_policy',tl(d.labels && d.labels.pet_policy)) + r('lock','Tiền cọc','deposit_months',d.deposit_months ? TN('{n} tháng', d.deposit_months) : '');
    function cost(icon, label, field, value) {
      label = T(label); var v = detailValue(d, field, value, label) || { value:T('Chưa có'), missing:true };
      var add = v.missing && options.mode === 'broker';
      return UI.row({ btn:add ? 'data-edit-path="/listings/' + id + '/edit" data-edit-field="' + esc(field) + '"' : '', icon:icon, label:label, sub:mk(field),
        val:v.missing ? (add ? T('+ Chưa có') : T('Chưa có')) : v.value, valAttrs:add ? ' data-missing="true"' : '',
        attrs:' data-field="' + esc(field) + '" data-icon="' + esc(icon) + '"' });
    }
    var costRows = [cost('bolt','Điện','electricity_price',money(d.electricity_price, unitLabel(d, 'electricity_unit'))), cost('droplet','Nước','water_price',money(d.water_price, unitLabel(d, 'water_unit'))), cost('receipt','Phí quản lý','management_fee',money(d.management_fee))];
    h += UI.sec(T('Thông tin thêm')) + (posRows ? '<div class="tn-subhead">' + esc(T('Vị trí')) + '</div>' + UI.rows([posRows]) : '') + (terms ? '<div class="tn-subhead">' + esc(T('Điều kiện thuê')) + '</div>' + UI.rows([terms]) : '') + (costRows.length ? '<div class="tn-subhead">' + esc(T('Chi phí hằng tháng')) + '</div>' + UI.rows(costRows) : '');
    var descView = d.description_view || { kind: cleanLabel(d.description) ? 'description' : 'none', text: d.description || '', confirmed: true };
    var desc = { missing: descView.kind === 'none', value: descView.text || '' };
    var descAdd = desc.missing && options.mode === 'broker', descTag = descAdd ? 'button' : 'div';
    var descNote = descView.kind === 'post' ? '<div class="tn-hint">' + esc(T('Đây là bài đăng đã lưu')) + '</div>' :
      (descView.kind === 'description' && descView.confirmed === false ? '<div class="tn-hint" data-desc-unconfirmed>' + esc(T('Khách chưa thấy — mở Sửa, bấm Cho khách thấy')) + '</div>' : '');
    h += UI.sec(T('Mô tả'), mk('description') ? '<span class="v3-adm-secn">' + esc(mk('description')) + '</span>' : '') + '<' + descTag + ' class="tn-card tn-description' + (desc.missing ? (descAdd ? ' tn-description--add' : ' is-missing') : '') + '" data-desc-kind="' + esc(descView.kind) + '"' +
      (descAdd ? ' type="button" data-edit-path="/listings/' + id + '/edit" data-edit-field="description" data-field="description"' : '') +
      '><div data-desc>' + esc(desc.missing ? (descAdd ? T('+ Chưa có') : T('Chưa có')) : desc.value) + '</div>' + descNote + '<button type="button" data-more hidden>' + esc(T('Xem thêm')) + '</button></' + descTag + '>';
    if (options.mode === 'broker' && cleanLabel(d.private_note)) h += UI.sec(T('Ghi chú riêng')) + '<div class="tn-private">' + I.lock(16) + '<div><b>' + esc(T('Chỉ môi giới thấy, khách không thấy')) + '</b><span>' + esc(d.private_note) + '</span></div></div>';
    if (options.mode === 'broker') h += sourceBlock(d.source);
    return h + '</div>';
  }

  /* ---------- UI độ tươi (11/12): /listings/fresh «Căn sắp hết ưu tiên» (startapp fresh) ----------
   * Mẫu ui/freshness-2026-12-10/52–54. Mọi câu chữ do máy chủ gửi (GET /api/listings/fresh: title, explain, legend, faq, button).
   * Máy chủ tắt công tắc -> 404 -> khối «không tìm thấy» như mọi căn thiếu; bốn trạng thái: tải, rỗng, lỗi mạng / 401, có dữ liệu. */
  function pickPair(pair) { return pair ? (EN_ ? (pair.en || pair.vi) : pair.vi) || '' : ''; }
  function legendHtml(text) {
    var cls = ['green', 'yellow', 'red'];
    return String(text).split(' · ').map(function (seg, i) {
      var m = /^([^:]+):(.*)$/.exec(seg);
      if (m && i < 3) return '<span class="v3-fx__w v3-fx__w--' + cls[i] + '">' + esc(m[1]) + '</span>:' + esc(m[2]);
      return esc(seg);
    }).join(' · ');
  }
  function freshRow(l) {
    var shown = {}; for (var k in l) shown[k] = l[k];
    shown.age_days = null;   /* cột phải là nút «Đã thuê», không phải số ngày */
    var st = UI.listingStatus(l), id = String(l.id), to = '/listings/' + id;
    return '<div class="v3-lr v3-lr--fresh" data-id="' + esc(id) + '" data-go="' + esc(to) + '" role="link" tabindex="0">' + rowInner(shown, st, {}) +
      '<button type="button" class="v3-fx__rent" data-rent="' + esc(id) + '">' + esc(T('Đã thuê')) + '</button></div>';
  }
  App.route('/listings/fresh', T('Căn sắp hết ưu tiên'), function (ctx) {
    var data = null, busy = false, handle;
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-fx"><div data-fx-box></div></div>';
    var box = ctx.el.querySelector('[data-fx-box]');
    function view(d) {
      data = d;
      var items = (d && d.items) || [];
      var head = '<h1 class="v3-h1">' + esc(pickPair(d.title) || T('Căn sắp hết ưu tiên')) + '</h1>' +
        '<div class="v3-fx__card"><p class="v3-fx__ex">' + esc(pickPair(d.explain)) + '</p><p class="v3-fx__lg">' + legendHtml(pickPair(d.legend)) + '</p>' +
        '<a class="v3-fx__faq" href="' + U3.href('/help') + '" data-go="/help">' + esc(pickPair(d.faq)) + '</a></div>';
      if (!items.length) return head + U3.empty({ kind: 'quiet', icon: 'check', title: T('Không có căn nào sắp hết ưu tiên'), text: T('Căn nào gần hết ưu tiên sẽ hiện ở đây.') });
      return head + '<div class="v3-lst" data-fx-list>' + items.map(freshRow).join('') + '</div>';
    }
    function reload() { if (handle && handle.reload) handle.reload(); else App.refreshChrome(); }
    function confirmAll() {
      if (busy || !data || !(data.items || []).length) return;
      busy = true; App.refreshChrome(); PF.haptic.tap();
      API.confirmAvailable(data.items.map(function (x) { return String(x.id); })).then(function (r) {
        busy = false; PF.haptic.success();
        var bad = ((r && r.failed) || []).length;
        UI.toast(bad ? T('Đã xác nhận {n} căn, {m} căn chưa được.', { n: ((r && r.ok) || []).length, m: bad }) : T('Đã xác nhận còn trống {n} căn', { n: ((r && r.ok) || []).length }));
        data = null; App.refreshChrome(); reload();
      }, function (e) { busy = false; PF.haptic.error(); UI.toast(mutateError(e)); App.refreshChrome(); });
    }
    box.addEventListener('click', function (ev) {
      var rent = ev.target.closest('[data-rent]');
      if (!rent) return;
      ev.stopPropagation(); ev.preventDefault();
      var id = rent.getAttribute('data-rent'), l = ((data && data.items) || []).filter(function (x) { return String(x.id) === id; })[0];
      if (l) { PF.haptic.tap(); statusSheet(l, function () { data = null; App.refreshChrome(); reload(); }); }
    }, true);
    box.addEventListener('keydown', function (ev) {
      var r = ev.target.closest && ev.target.closest('.v3-lr--fresh');
      if (r && ev.target === r && (ev.key === 'Enter' || ev.key === ' ')) { ev.preventDefault(); App.go(r.getAttribute('data-go')); }
    });
    handle = UI.load(box, function () { return API.listingsFresh(); }, view, {
      what: T('căn sắp hết ưu tiên'), notFound: 'listings', skeleton: UI.skWrap(rowSkeleton(3)),
      onData: function () { App.refreshChrome(); }, onError: function () { data = null; App.refreshChrome(); }
    });
    return {
      buttons: function () {
        if (!data || !(data.items || []).length) return {};
        return { main: { text: pickPair(data.button), onClick: confirmAll, loading: busy, disabled: busy, testid: 'fresh-allavail' } };
      }
    };
  });

  /* BUNDLEGROUP 14/12 (Khanh duyệt): trang nhóm = đúng trang chi tiết căn + thanh chọn loại (Studio | 1PN | 2PN). Mỗi loại là một căn thật (id riêng):
   * đổi loại thì giá, m², WC, trạng thái, phần chung và nút đáy (Gửi khách, Hẹn xem...) đổi theo căn đó. Mở bằng /listings/group/<key>?ids=a,b,c. */
  App.route('/listings/:id', 'TrueNest', function (ctx) { return detailPage(ctx, { id: ctx.params.id }); });
  App.route('/listings/group/:key', 'TrueNest', function (ctx) {
    var ids = String((ctx.query || {}).ids || '').split(',').map(function (x) { return x.trim(); }).filter(Boolean).slice(0, 20);
    return detailPage(ctx, { group: { key: ctx.params.key, ids: ids } });
  });
  function detailPage(ctx, cfg) {
    var id = cfg.id || '', el = ctx.el, listing = null, busy = false, copyBusy = false, viewer = null, gmembers = null;
    el.innerHTML = '<div class="tn-page v3-page v3-detail"><div id="d-body" style="padding-top:12px"></div></div>';
    var body = el.querySelector('#d-body');
    UI.bindCalls(body);

    function share() {
      if (!listing || busy) return;
      App.go('/send/clients', { ids: String(id) });
    }
    function book() { if (listing) bookSheet(id, titleOf(listing)); }
    /* BWFIX3: nháp đủ mục -> PUT status submitted (change_listing_status -> submit_listing); thiếu mục thì máy chủ trả lỗi. */
    function publish() {
      if (!listing || busy) return;
      busy = true; App.refreshChrome(); PF.haptic.tap();
      API.setListingStatus(id, 'submitted').then(function () {
        busy = false; PF.haptic.success(); UI.toast(T('Đã đăng tin')); handle.reload();
      }, function (e) {
        busy = false; PF.haptic.error(); UI.toast(mutateError(e)); App.refreshChrome();
      });
    }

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
      viewer.className = 'tn-viewer'; viewer.setAttribute('role', 'dialog'); viewer.setAttribute('aria-modal', 'true'); viewer.setAttribute('aria-label', T('Xem ảnh căn'));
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

    /* Loại mặc định = loại còn trống rẻ nhất; không có loại còn trống thì loại đầu (theo thứ tự phòng rồi giá). */
    function defaultType(list) {
      var open = list.filter(function (m) { var k = UI.listingStatus(m).key; return k !== 'rented' && m.status !== 'draft' && m.status !== 'pending_info'; })
        .sort(function (a, b) { return (Number(a.price_vnd) || 1e15) - (Number(b.price_vnd) || 1e15); });
      return String((open[0] || list[0]).id);
    }
    function typeBar() {
      return '<div class="v3-chips v3-lgtypes" role="tablist" data-lg-types>' + gmembers.map(function (m) {
        return chip(typeLabel(m), { on: String(m.id) === String(id), hint: UI.listingStatus(m).key === 'rented' ? T('Đã thuê') : '', attrs: 'role="tab" data-lg-type="' + esc(m.id) + '"' });
      }).join('') + '</div>';
    }
    function render(data) {
      if (!data) return '';
      return renderDetail(data[0], { mode: 'broker', tier: data[1].tier, typeBar: cfg.group ? typeBar() : '' });
    }
    function loadAll() {
      var pre = !cfg.group || gmembers ? Promise.resolve() : API.listings({ ids: cfg.group.ids.join(','), limit: 100 }).then(function (d) {
        gmembers = (d && d.items) || [];
        if (gmembers.length) id = defaultType(gmembers);
      });
      return pre.then(function () {
        if (cfg.group && !gmembers.length) return null;
        return Promise.all([API.listing(id), API.profile ? API.profile() : Promise.resolve({ tier: 'pro' })]);
      });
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
      var lt = cfg.group && e.target.closest('[data-lg-type]');
      if (lt) {
        var nid = lt.getAttribute('data-lg-type');
        if (String(nid) !== String(id)) { PF.haptic.select(); closeTip(); id = nid; listing = null; App.refreshChrome(); handle.reload(); }
        return;
      }
      var copy = e.target.closest('[data-copy-link]');
      if (copy) {
        if (copyBusy) return;
        /* COPYLANG 07/12 (Khanh): hỏi ngôn ngữ trang trước khi chép link chưa gắn khách. Chạm vào chip ngôn ngữ chính là cử chỉ
         * gọi PF.copyLater (iOS chỉ cho ghi bộ nhớ tạm khi lệnh mở trong lúc chạm); mặc định tô sẵn ngôn ngữ dùng lần trước. */
        PF.haptic.tap();
        var pick = U3.savedSendLang();
        UI.sheet(T('Ngôn ngữ'), function (box, sh) {
          function paint() { box.innerHTML = '<div class="v3-snd-chips" data-copy-langs>' + U3.langChips(pick) + '</div>'; }
          paint();
          PF.prefLoad([U3.sendLangKey], function () { pick = U3.savedSendLang(); paint(); });
          box.addEventListener('click', function (ev) {
            var lg = ev.target.closest('[data-lang]');
            if (!lg || copyBusy || !U3.sendLangs[lg.getAttribute('data-lang')]) return;
            var lang = lg.getAttribute('data-lang');
            copyBusy = true; PF.haptic.select(); PF.prefSet(U3.sendLangKey, lang);
            PF.copyLater(API.listingLink(id, null, lang).then(function (r) { return r.url; })).then(function (c) {
              copyBusy = false;
              if (c.ok) { PF.haptic.success(); UI.toast(T('Đã chép link')); return; }
              PF.haptic.error();
              U3.copySheet(T('Link của căn'), c.text);
            }, function (err) {
              copyBusy = false;
              if (err && err.code === 'avail_cancelled') return;
              PF.haptic.error(); UI.toast(UI.errorText(err));
              if (err && err.code === 'all_rented') handle.reload();
            });
            if (sh && sh.close) sh.close();
          });
        });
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
          var eq = { field: field };
          ['demo', 'broker_id'].forEach(function (key) { var value = PF.query(key); if (value) eq[key] = value; });
          PF.replaceQuery(editPath, eq);
        } catch (err) { /* route đã mở; URL phụ thuộc nền tảng nếu History API không có */ }
        return;
      }
      var dup = e.target.closest('[data-act="dup-cx"]');
      if (dup && listing) { App.go('/canxem/draft/' + encodeURIComponent(listing.id)); return; }
      var quality = e.target.closest('[data-act="quality"]');
      if (quality && listing) {
        UI.sheet(T('Vì sao {n}/100', { n: Math.round(Number(listing.quality_score) || 0) }), function (sheet) {
          sheet.innerHTML = qualitySheetHtml(listing.quality_rows, listing.quality_score, listing.recommended);
        }); return;
      }
      var thumb = e.target.closest('[data-thumb]');
      if (thumb) { var track = body.querySelector('.tn-gallery__track'); if (track) track.scrollTo({ left: Number(thumb.getAttribute('data-thumb')) * track.clientWidth, behavior: 'smooth' }); return; }
      var collapse = e.target.closest('[data-collapse]');
      if (collapse) { var cb = body.querySelector('[data-body="' + collapse.getAttribute('data-collapse') + '"]'); if (cb) { cb.hidden = !cb.hidden; collapse.classList.toggle('is-open', !cb.hidden); } return; }
      var more = e.target.closest('[data-more]');
      if (more) { var box = more.closest('.tn-description'); box.classList.toggle('is-open'); more.textContent = box.classList.contains('is-open') ? T('Thu gọn') : T('Xem thêm'); return; }
      var tip = e.target.closest('[data-tip]');
      if (tip) { openTip(tip); return; }
      if (listing && e.target.closest('[data-gallery]') && (listing.photos || []).some(function (entry) { return entry && entry.web_url; })) { openViewer(); return; }
      var sc = e.target.closest('[data-st-chip]');
      if (sc && listing && !sc.disabled) { statusChipTap(sc, id, listing, function () { handle.reload(); }); return; }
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
        if (b.preferred_date) sub.push(T('muốn xem {date}', { date: EN_ ? UI.isoDay(b.preferred_date) : b.preferred_date }));
        if (b.created_at) sub.push(T('đặt {date}', { date: UI.dayShort(b.created_at) }));
        if (b.note) sub.push(b.note);
        return UI.row({
          avatar: b.name || T('Khách'), label: b.name || T('Khách'), sub: sub.join(' · '),
          pill: b.phone ? '<button type="button" class="tn-ibtn" data-call="' + esc(b.phone) + '" aria-label="' + esc(T('Gọi {name}', { name: b.name || T('khách') })) + '">' + I.phone(20) + '</button>' : ''
        });
      }));
    }
    var handle = UI.load(body, loadAll, render, { what: cfg.group ? 'bài nhiều loại căn' : 'căn này', notFound: 'listings', skeleton: detailSkeleton(),
      empty: cfg.group ? U3.empty({ kind: 'first', icon: 'home', title: T('Chưa có căn nào'), text: '', btn: { to: '/listings', label: T('Quản lý căn') } }) : '',
      onError: function () {
        /* no home on screen -> no bottom buttons for it */
        listing = null; App.refreshChrome();
      }, onData: function (data) {
        if (!data) { listing = null; App.refreshChrome(); return; }
        var d = data[0], tier = data[1].tier;
        listing = d; ctx.setTitle('TrueNest'); App.refreshChrome();
        bindGalleryCounters(body);
        var desc = body.querySelector('.tn-description [data-desc]'), more = body.querySelector('.tn-description [data-more]');
        if (desc && more && desc.scrollHeight > desc.clientHeight) more.hidden = false;
        API.listingClients(id).then(function (matches) {
          var row = body.querySelector('[data-match-count]');
          if (row) row.textContent = TN('{n} khách', matches.count == null ? (matches.items || []).length : matches.count);
          var names = body.querySelector('[data-match-names]');
          if (names) names.textContent = (matches.items || []).slice(0, 2).map(function (x) { return x.match_score != null ? T('{name} phù hợp {score}', { name: x.name || T('Khách'), score: Math.round(Number(x.match_score)) }) : (x.name || T('Khách')); }).join(' · '); // display-only
        }, function () {
          /* Không giữ dấu chờ khi endpoint bị từ chối gói hoặc lỗi mạng. */
          var row = body.querySelector('[data-match-count]');
          if (row) row.remove();
        });
        var lrSlot = body.querySelector('[data-lr-slot]');
        if (lrSlot && window.TrueNestReport) window.TrueNestReport.mountCard(lrSlot, id);
        var bk = body.querySelector('[data-bk]'), bookingBlock = body.querySelector('[data-bookings]'); if (!bk || !bookingBlock) return;
        /* bk nằm trong body (đã UI.bindCalls(body)): bind lần hai làm bấm Gọi chạy hai lần. */
        API.shareBookings().then(function (r) {
          var items = (r.items || []).filter(function (b) { return b.listing_id === d.id; });
          if (!items.length) return;
          bookingBlock.hidden = false;
          bk.innerHTML = UI.sec(T('Khách đặt xem qua link'), '<span class="tn-sec__n">' + esc(TN('{n} lượt', items.length)) + '</span>') + bookingRows({ items: items });
        }, function () { bookingBlock.hidden = true; });
      } });
    return {
      buttons: function () {
        if (!listing) return {};
        /* BWFIX2 H (broker-walk 28/11): còn thiếu mục bắt buộc thì hành động chính là bổ sung, không phải gửi. */
        var lack = listing.missing_required || [];
        if (lack.length) return {
          main: { text: T('Bổ sung thông tin'), onClick: function () { App.go('/listings/' + String(id) + '/edit', { field: lack[0].field }); } },
          secondary: { text: T('Hẹn xem'), onClick: book }
        };
        /* BWFIX3 (broker-walk 28/11, 12/13): căn nháp đủ mục bắt buộc mà chưa đăng (vd. còn câu hỏi trùng)
           thì hành động chính là đăng tin, không phải gửi khách; máy chủ đăng qua đúng luật submit_listing. */
        if (WAITING.indexOf(listing.status) >= 0) return {
          main: { text: T('Đăng tin'), onClick: publish, disabled: busy, loading: busy },
          secondary: { text: T('Hẹn xem'), onClick: book }
        };
        return {
          main: { text: T('Gửi khách'), onClick: share, disabled: busy, loading: busy },
          secondary: { text: T('Hẹn xem'), onClick: book }
        };
      },
      onHide: function () { closeTip(); closeViewer(); },
      destroy: function () { closeTip(); closeViewer(); if (window.removeEventListener) window.removeEventListener('scroll', closeTip, true); if (typeof document !== 'undefined' && document.removeEventListener) document.removeEventListener('keydown', onTipKey); }
    };
  }
  window.TrueNestV3Detail = { render: renderDetail };
  /* VIEWINGTIME 1a: màn chi tiết buổi xem dùng lại đúng ruột dòng căn của Quản lý căn. */
  window.TrueNestV3Rows = { inner: function (l, extra) { return rowInner(l, UI.listingStatus(l), extra); }, pick: pickRow, skeleton: rowSkeleton };
})();

