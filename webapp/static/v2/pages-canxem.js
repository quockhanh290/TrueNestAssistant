(function (root) {
  'use strict';
  /* CANXEM 08/11: "Cần xem" - the posts, photos and duplicate questions the bot is holding for the broker.
     Data and every action come from /api/canxem (review_queue.py, the same functions the bot buttons call).
     Colours via tokens only; irreversible actions ask again through PF.confirm. */
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var esc = UI.esc;
  var KIND = {
    hold: { icon: 'clipboard', name: 'Bài chờ ảnh' },
    photohold: { icon: 'camera', name: 'Ảnh chờ chữ' },
    stray: { icon: 'image', name: 'Ảnh chờ chọn bài' },
    dup: { icon: 'refresh', name: 'Tin trùng' },
    draft: { icon: 'building', name: 'Căn nháp' },
    cap: { icon: 'help', name: 'Chờ trả lời' }
  };
  /* CANXEM2 (Khanh 18/11): the section a row sits in is decided by the server (item.group); `kind` only routes the actions. */
  var GROUP = {
    cap: { icon: 'help', name: 'Chờ trả lời' },
    bundle: { icon: 'building', name: 'Bài nhiều loại căn' },
    hold: KIND.hold, photohold: KIND.photohold,
    straypick: { icon: 'image', name: 'Ảnh chờ chọn bài' },
    strayattach: { icon: 'image', name: 'Ảnh thêm cho căn đã lưu' },
    dup: KIND.dup, draft: KIND.draft,
    draftold: { icon: 'building', name: 'Nháp cũ' }
  };
  var GROUP_ORDER = ['cap', 'bundle', 'hold', 'photohold', 'straypick', 'strayattach', 'dup', 'draft', 'draftold'];
  var CANCEL_GROUPS = { hold: 1, photohold: 1, straypick: 1, strayattach: 1 };
  function groupOf(item) { return item.group || item.kind; }
  var ERR = {
    gone: 'Mục này đã được xử lý hoặc hết hạn rồi ạ.',
    not_found: 'Mục này không còn nữa ạ.',
    rate_limited: '__ADDRESS__ đăng nhanh quá, đợi một lát rồi thử lại nhé.',
    empty_text: 'Dán chữ mô tả trước đã ạ.',
    not_rental: 'Đoạn chữ này chưa giống tin cho thuê ạ.',
    bad_target: 'Chọn căn hoặc bài để ghép trước ạ.'
  };

  function ageText(ts) {
    var sec = Math.max(0, Date.now() / 1000 - Number(ts || 0)), min = Math.floor(sec / 60);
    if (min < 1) return 'vừa xong';
    if (min < 60) return min + ' phút trước';
    if (min < 1440) return Math.floor(min / 60) + ' giờ trước';
    return Math.floor(min / 1440) + ' ngày trước';
  }
  function leftText(item) {
    if (item.expires_at == null) return 'giữ đến khi xử lý';
    var sec = Number(item.expires_at) - Date.now() / 1000;
    if (sec <= 0) return 'sắp hết hạn';
    if (sec < 86400) return 'còn ' + Math.max(1, Math.ceil(sec / 3600)) + ' giờ';
    return 'còn ' + Math.ceil(sec / 86400) + ' ngày';
  }
  function errText(e) {
    var code = e && e.body && e.body.error || e && e.code || '';
    var vi = e && e.body && e.body.error_vi || e && e.error_vi || '';
    return UI.addressText(vi || ERR[code] || 'Chưa làm được, thử lại giúp em nhé.');
  }
  var VALUE = {
    furnishing: { full: 'Đầy đủ', basic: 'Cơ bản', partial: 'Cơ bản', none: 'Không nội thất', empty: 'Không nội thất' },
    pet_policy: { allowed: 'Cho nuôi', not_allowed: 'Không nuôi', negotiable: 'Thương lượng', small_only: 'Thú nhỏ', ask: 'Hỏi chủ' },
    property_type: { apartment: 'Căn hộ', house: 'Nhà nguyên căn', studio: 'Studio', villa: 'Villa', room: 'Phòng' },
    electricity_unit: { per_kwh: 'Theo số điện', state_price: 'Giá nhà nước', per_person: 'đ/người/tháng', included: 'Đã gồm' },
    water_unit: { per_m3: 'Theo khối', per_kwh: 'Theo số nước', state_price: 'Giá nhà nước', per_person: 'đ/người/tháng', included: 'Đã gồm' }
  };
  function fmtValue(key, value) {
    if (value == null || value === '') return '-';
    if (key === 'price_vnd') return UI.fmtPrice(value) || String(value);
    return (VALUE[key] && VALUE[key][value]) || String(value);
  }
  function itemPath(item) { return '/canxem/' + encodeURIComponent(item.kind) + '/' + encodeURIComponent(item.id); }

  /* CXTHUMB 08/11: real photo thumbnails (signed temporary URLs from the server); a photo that fails to load
     falls back to the kind icon tile. One capture listener per screen catches every <img> error. */
  function iconTile(kind) {
    var meta = KIND[kind] || KIND.draft;
    return '<span class="tn-th tn-th--none cx-th" aria-hidden="true">' + UI.ICON[meta.icon](26) + '</span>';
  }
  function watchImages(el) {
    el.addEventListener('error', function (ev) {
      var img = ev.target;
      if (!img || img.tagName !== 'IMG' || !img.classList.contains('cx-img')) return;
      var box = img.parentNode;
      if (img.classList.contains('cx-gimg')) {
        var grid = box.parentNode, card = grid && grid.parentNode;
        box.parentNode.removeChild(box);
        if (grid && !grid.children.length && card && card.parentNode) card.parentNode.removeChild(card);
        return;
      }
      var row = img.closest('[data-cx-row]');
      var holder = document.createElement('span');
      holder.innerHTML = iconTile(row ? row.getAttribute('data-kind') : 'draft');
      var badge = box.querySelector('.cx-tbadge');
      if (badge) box.removeChild(badge);
      box.replaceChild(holder.firstChild, img);
    }, true);
  }
  function photoGrid(d, title) {
    var list = d.thumbs || [];
    if (!list.length) return '';
    return '<div class="tn-card cx-card" data-cx-photos><h3>' + esc(title + ' · ' + list.length) + '</h3><div class="cx-grid">' +
      list.map(function (url) {
        return '<span class="cx-gcell"><img class="cx-img cx-gimg" src="' + esc(url) + '" alt="" loading="lazy"></span>';
      }).join('') + '</div></div>';
  }

  /* ---------------------------------------------------------------- list */
  function listRow(item) {
    var meta = GROUP[groupOf(item)] || KIND[item.kind] || KIND.draft;
    var late = item.expiring_soon;
    var thumb = item.thumb
      ? '<span class="cx-thw"><img class="tn-th cx-img" src="' + esc(item.thumb) + '" alt="" loading="lazy"><i class="cx-tbadge" aria-hidden="true">' + UI.ICON[meta.icon](13) + '</i></span>'
      : iconTile(item.kind);
    var photos = item.photo_count ? UI.ICON.camera(14) + item.photo_count : '';
    return '<a class="tn-cr cx-row" data-cx-row data-kind="' + esc(item.kind) + '" data-group="' + esc(groupOf(item)) + '" href="/v2' + itemPath(item) + '" data-go="' + esc(itemPath(item)) + '">' + thumb +
      '<span class="tn-cr__b"><span class="tn-ln tn-ln1"><span>' + esc(item.title) + '</span><span class="cx-age' + (late ? ' is-late' : '') + '">' + esc(ageText(item.received_at)) + '</span></span>' +
      '<span class="tn-ln tn-ln2"><span>' + esc(meta.name + (item.sub ? ' · ' + item.sub : '')) + '</span></span>' +
      '<span class="tn-ln tn-ln3"><span>' + (photos ? '<span class="tn-sp">' + photos + '</span>' : '') + '</span>' +
      '<span class="' + (late ? 'tn-lack' : '') + '">' + (late ? UI.ICON.alert(14) : '') + esc(leftText(item)) + '</span></span></span></a>';
  }

  App.route('/canxem', 'Cần xem', function (ctx) {
    watchImages(ctx.el);
    ctx.el.innerHTML = '<main class="cx-page" data-canxem-list><div data-cx-body></div></main>';
    var body = ctx.el.querySelector('[data-cx-body]');
    /* 17/11: quick action per group - cancel every item of that reason after one confirm. */
    body.addEventListener('click', function (ev) {
      var btn = ev.target.closest && ev.target.closest('[data-cx-cancelgroup]');
      if (!btn) return;
      var grp = btn.getAttribute('data-cx-cancelgroup');
      var rows = body.querySelectorAll('[data-cx-row][data-group="' + grp + '"]');
      var ids = [].map.call(rows, function (r) { return [r.getAttribute('data-kind'), (r.getAttribute('data-go') || '').split('/').pop()]; });
      if (!ids.length) return;
      PF.confirm('Hủy ' + ids.length + ' mục "' + GROUP[grp].name + '"? Không hoàn tác được.', function (ok) {
        if (!ok) return;
        Promise.all(ids.map(function (pair) { return API.canxemAct(pair[0], decodeURIComponent(pair[1]), 'cancel', {}).then(function () { return 1; }, function () { return 0; }); }))
          .then(function (r) {
            UI.toast('Đã hủy ' + r.reduce(function (a, b) { return a + b; }, 0) + ' mục ạ.');
            App.replace('/canxem');
          });
      });
    });
    UI.load(body, function () { return API.canxem(); }, function (data) {
      var items = data && data.items || [];
      if (!items.length) return '';
      /* CANXEM2: one section per group, the server decides the group (bot /huy counts the same way). */
      var groups = {};
      items.forEach(function (it) { var k = groupOf(it); (groups[k] = groups[k] || []).push(it); });
      var html = '<p class="tn-hint cx-sum">' + items.length + ' mục bot đang giữ, mới nhất ở trên cùng</p>';
      GROUP_ORDER.forEach(function (k) {
        if (!groups[k]) return;
        var quick = CANCEL_GROUPS[k]
          ? '<button type="button" class="tn-sec__n" data-cx-cancelgroup="' + k + '">Hủy cả nhóm</button>' : "";
        html += UI.sec(GROUP[k].name, '<span class="tn-sec__n">' + groups[k].length + '</span>' + quick) +
          '<div class="tn-grp" style="--sep:90px" data-cx-group="' + k + '">' + groups[k].map(listRow).join('') + '</div>';
      });
      return html;
    }, {
      what: 'danh sách Cần xem',
      /* Same shape as listRow: hint line, then 64px-thumb rows with three lines (Khanh 08/11). */
      skeleton: UI.skWrap('<div class="tn-hint cx-sum" style="margin:1em 0">' + UI.sb('55%', 12, 'margin:3px 0') + '</div><div class="tn-grp" style="--sep:90px">' +
        [0, 1, 2, 3].map(function () { return '<div class="tn-cr cx-row tn-cr--sk"><div class="tn-th tn-skb"></div><span class="tn-cr__b">' + UI.sb('62%', 16) + UI.sb('48%', 12) + UI.sb('80%', 12) + '</span></div>'; }).join('') + '</div>'),
      empty: UI.emptyState('clipboard', 'Không có gì cần xem', UI.addressText('Bot hiện không giữ bài, ảnh hay câu hỏi nào của __ADDRESS__.'))
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- detail */
  function fieldRows(fields, labels) {
    var keys = Object.keys(fields || {});
    if (!keys.length) return '';
    return '<div class="tn-rows cx-kv">' + keys.map(function (key) {
      return UI.row({ label: (labels || {})[key] || key, val: fmtValue(key, fields[key]), plain: true });
    }).join('') + '</div>';
  }
  /* DUPCMP 12/11: the server decides which rows differ and how they group; this only draws them. */
  var UNIT = { area_m2: ' m²', deposit_months: ' tháng', min_lease_months: ' tháng' };
  function cellText(key, value) {
    if (value == null || value === '') return '';
    if (key === 'address') return String(value);
    if (key === 'available_from' && /^\d{4}-\d{2}-\d{2}$/.test(String(value))) { var q = String(value).split('-'); return q[2] + '/' + q[1]; }
    return fmtValue(key, value) + (UNIT[key] || '');
  }
  function cell(row, who) {
    var text = cellText(row.key, row[who]);
    if (!text) return '<div data-cx-cell="' + who + '" class="dc-miss">—</div>';
    return '<div data-cx-cell="' + who + '" class="' + (row.differs ? 'is-diff ' : '') + (/^(price_vnd|area_m2|floor_number|bedrooms|bathrooms|deposit_months|min_lease_months|available_from)$/.test(row.key) ? 'dc-num' : '') + '">' + esc(text) + '</div>';
  }
  function strip(who, label, list, count) {
    if (!list.length) return '<p class="dc-note">' + (count ? 'Ảnh chưa hiện được.' : 'Chưa có ảnh.') + '</p>';
    return '<div class="dc-strip">' + list.map(function (u, i) {
      return '<button type="button" class="dc-th" data-zoom="' + esc(u) + '" data-cap="' + esc(label + ' · ảnh ' + (i + 1) + '/' + list.length) + '" aria-label="Phóng to ảnh ' + (i + 1) + '"><img src="' + esc(u) + '" alt="" loading="lazy"></button>';
    }).join('') + '</div>';
  }
  function photoRows(d, od) {
    var nw = d.new || {};
    var newCount = nw.photo_count != null ? nw.photo_count : (nw.thumbs || []).length;
    var oldPill = od.status_label ? '<span class="tn-pill ' + (od.status === 'rented' ? 'tn-s-rented' : (od.status === 'hold' || od.status === 'draft' || od.status === 'pending_info' || od.status === 'expired' || od.status === 'uncertain' ? 'tn-s-soon' : 'tn-s-open')) + '">' + esc(od.status_label) + '</span>' : '';
    return '<div class="tn-card dc-ph" data-cx-photos>' +
      '<div class="dc-ph__row" data-cx-photorow="new"><div class="dc-ph__h"><b>Tin mới</b><span class="dc-mut">' + esc(newCount + ' ảnh' + (nw.date_label ? ' · ' + nw.date_label : '')) + '</span></div>' + strip('new', 'Tin mới', nw.thumbs || [], newCount) + '</div>' +
      '<div class="dc-ph__row" data-cx-photorow="old"><div class="dc-ph__h"><b>Tin cũ</b>' + oldPill + '<span class="dc-mut">' + esc((od.photo_count != null ? od.photo_count : (od.thumbs || []).length) + ' ảnh' + (od.date_label ? ' · đăng ' + od.date_label : '')) + '</span></div>' + strip('old', 'Tin cũ', od.thumbs || [], od.photo_count) + '</div></div>';
  }
  function pickCards(olds, pickedId) {
    return '<div class="dc-pick__h">Tin mới có thể trùng với ' + olds.length + ' căn cũ, chọn căn để so</div><div class="dc-pick" role="radiogroup" aria-label="Căn cũ để so">' +
      olds.map(function (o) {
        var f = o.fields || {}, on = String(o.id) === String(pickedId);
        return '<button type="button" class="dc-chip' + (on ? ' is-on' : '') + '" role="radio" aria-checked="' + on + '" data-cx-old="' + esc(o.id) + '"><b>' + esc(f.price_vnd != null ? (UI.fmtPrice(f.price_vnd) || f.price_vnd) : 'Chưa có giá') + '</b>' +
          '<span>' + esc(f.address || f.district || 'Chưa có địa chỉ') + '</span>' +
          '<span>' + esc([fmtValue('property_type', f.property_type), f.bedrooms != null ? f.bedrooms + 'PN' : '', o.status_label].filter(function (x) { return x && x !== '-'; }).join(' · ')) + '</span></button>';
      }).join('') + '</div>';
  }
  function compareBlock(d, od) {
    var rows = od.rows || [], html = '', seen = {};
    html += '<div class="dc-cmp"><div class="cx-cmp" data-cx-compare><div class="cx-cmp__h"></div><div class="cx-cmp__h">Tin mới</div><div class="cx-cmp__h">Tin cũ<span class="dc-cmp__sub">' + esc(od.status_label || '') + '</span></div>';
    rows.forEach(function (r) {
      if (r.group === 'diff' && !seen.diff && od.diff_count > 0) { seen.diff = 1; html += '<div class="dc-sec is-diff" data-cx-group="diff"><b>Khác nhau · ' + od.diff_count + '</b></div>'; }
      if (r.group === 'same' && !seen.same && od.same_count > 0) { seen.same = 1; html += '<div class="dc-sec" data-cx-group="same"><b>Giống nhau hoặc thiếu thông tin · ' + od.same_count + '</b></div>'; }
      html += '<div class="cx-cmp__r" data-cx-row="' + esc(r.key) + '"><div class="cx-cmp__k">' + esc(r.label || r.key) + '</div>' + cell(r, 'new') + cell(r, 'old') + '</div>';
    });
    html += '</div></div><p class="dc-note">Dấu — cho biết tin đó không có thông tin ở mục này. Chỉ tô màu những mục có thông tin ở cả hai tin nhưng giá trị khác nhau.</p>';
    html += '<details class="dc-raw" data-cx-raw="new"><summary>Nội dung gốc của tin mới</summary><p class="cx-quote">' + esc(d.new && d.new.raw_text || '') + '</p></details>';
    html += '<details class="dc-raw" data-cx-raw="old"><summary>Nội dung gốc của tin cũ</summary><p class="cx-quote">' + esc(od.raw_text || '') + '</p></details>';
    return html;
  }
  /* The whole compare section for the duplicate screen and the duplicate draft. */
  function comparison(d, pickedId) {
    var olds = d.olds || [];
    if (!olds.length) return photoGrid(d, 'Ảnh tin mới');
    var od = olds[0];
    olds.forEach(function (o) { if (String(o.id) === String(pickedId)) od = o; });
    return (olds.length > 1 ? pickCards(olds, od.id) : '') + photoRows(d, od) + compareBlock(d, od);
  }
  function lightbox(src, cap) {
    var box = document.createElement('div');
    box.className = 'dc-lb is-on'; box.setAttribute('data-cx-lightbox', '');
    box.innerHTML = '<button type="button" class="dc-lb__x" data-lb-close aria-label="Đóng">×</button><img alt="" src="' + esc(src) + '"><p>' + esc(cap || '') + '</p>';
    box.addEventListener('click', function () { if (box.parentNode) box.parentNode.removeChild(box); });
    document.body.appendChild(box);
    return box;
  }

  App.route('/canxem/:kind/:id', 'Chi tiết', function (ctx) {
    var kind = ctx.params.kind, id = ctx.params.id;
    var data = null, picked = '', pickedOld = '', busy = false, text = '', alive = true, zoomed = null;
    var ticks = {};   /* SPLIT70: the home types ticked on a post with 3+ types */
    watchImages(ctx.el);
    ctx.el.innerHTML = '<main class="cx-page" data-canxem-detail data-kind="' + esc(kind) + '"><div data-cx-body></div></main>';
    var body = ctx.el.querySelector('[data-cx-body]');
    var loader;

    function done(message) {
      busy = false; PF.haptic.success && PF.haptic.success();
      if (message) UI.toast(message);
      App.back();
    }
    function fail(e) {
      busy = false; App.refreshChrome();
      if (e && e.status === 401) { UI.toast('Phiên đã hết, mở lại app giúp em nhé.'); return; }
      if (e && (e.status === 404 || e.status === 409)) { UI.toast(errText(e)); App.back(); return; }
      UI.toast(errText(e));
    }
    function run(action, payload, message, then) {
      if (busy) return;
      busy = true; App.refreshChrome();
      API.canxemAct(kind, id, action, payload || {}).then(function (res) {
        if (!alive) return;
        if (then) { busy = false; then(res); return; }
        done(message);
      }, fail);
    }
    function ask(message, action, payload, doneMessage, then) {
      PF.confirm(message, function (ok) { if (ok) run(action, payload, doneMessage, then); });
    }
    function openListing(res) {
      busy = false;
      if (res && res.open) App.replace(res.open); else App.back();
    }

    function pickedOldEntry(d) {
      var olds = d.olds || [], found = olds[0] || null;
      olds.forEach(function (o) { if (String(o.id) === String(pickedOld)) found = o; });
      return found;
    }
    function pickedOldId(d) { var o = pickedOldEntry(d); return o ? o.id : (d.old && d.old.id); }
    /* SPLIT70 (mẫu ask-2 / ask-3-tick, Khanh 23/11): the server sends the question and its options; 2 types = three
       rows that answer at once, 3+ types = tick rows + "Chọn tất cả" + the bottom button "Đăng N căn". */
    function bundleKeys(d) { return (d.options || []).filter(function (o) { return o.key !== 'both' && o.key !== 'all'; }).map(function (o) { return o.key; }); }
    function tickedKeys(d) { return bundleKeys(d).filter(function (k) { return ticks[k]; }); }
    function bundleRow(o, d, multi) {
      var isAll = o.key === 'both' || o.key === 'all';
      var sub = isAll ? 'Mỗi loại một tin đúng phòng và giá, chung ' + (d.photo_count || 0) + ' ảnh' : 'Đăng một tin ' + o.label.replace(' · ', ', giá ');
      if (multi) {
        var on = !!ticks[o.key];
        return '<button type="button" class="tn-row cx-cand' + (on ? ' is-on' : '') + '" role="checkbox" aria-checked="' + on + '" data-cx-tick="' + esc(o.key) + '"><span class="tn-chk tn-chk--sq" aria-hidden="true">' + UI.ICON.check(14) + '</span>' +
          '<span class="tn-row__lb">' + esc(o.label) + '<span class="tn-row__sub">' + esc(sub) + '</span></span></button>';
      }
      return UI.row({ icon: isAll ? 'grid' : 'building', label: o.label, sub: sub, btn: 'data-cx-bundle="' + esc(o.key) + '"' });
    }
    function bundleView(d) {
      var multi = !!d.multi, keys = bundleKeys(d), picked2 = tickedKeys(d).length;
      var rows = (d.options || []).filter(function (o) { return multi ? keys.indexOf(o.key) >= 0 : true; });
      var right = multi ? '<button type="button" class="tn-sec__n" data-cx-tickall>' + (picked2 === keys.length ? 'Bỏ chọn hết' : 'Chọn tất cả') + '</button>' : '';
      return '<p class="cx-ask" data-cx-question>' + esc(d.title || '') + '</p>' +
        '<p class="tn-hint cx-sum">' + (multi ? 'Tick các loại muốn đăng, mỗi loại thành một tin, chung ' + (d.photo_count || 0) + ' ảnh.' : 'Bot đọc thấy hai loại căn, mỗi loại một giá.') + '</p>' +
        photoGrid(d, 'Ảnh của bài') +
        UI.sec(multi ? 'Chọn căn để đăng · đã chọn ' + picked2 : 'Chọn căn để đăng', right) +
        '<div class="tn-rows" data-cx-bundle-rows>' + rows.map(function (o) { return bundleRow(o, d, multi); }).join('') + '</div>';
    }
    function view(d) {
      data = d;
      var meta = GROUP[d.group] || KIND[kind] || KIND.draft, late = d.expiring_soon;
      var pills = '<div class="cx-pills">' + UI.pill(meta.name, 'open') + (d.expires_at != null ? UI.pill(leftText(d), late ? 'urgent' : 'soon') : '') + '</div>';
      var inner = '';
      if (kind === 'cap') {
        inner = '<p class="cx-ask">' + esc(d.question_vi || '').replace(/\n/g, '<br>') + '</p>' +
          '<div class="tn-card cx-card"><h3>Bài mới</h3><p class="cx-quote">' + esc(d.raw_text || '') + '</p></div>' +
          fieldRows(d.fields, d.labels) +
          '<p class="tn-hint cx-sum">Câu hỏi này chỉ chờ trả lời trong 10 phút.</p>';
      } else if (kind === 'hold') {
        inner = '<div class="tn-card cx-card"><h3>Bài đã dán</h3><p class="cx-quote">' + esc(d.raw_text || '') + '</p></div>' +
          photoGrid(d, 'Ảnh đang giữ') + fieldRows(d.fields, d.labels) +
          '<p class="tn-hint cx-sum">' + (d.photo_count ? d.photo_count + ' ảnh đang chờ cùng bài này.' : 'Chưa có ảnh. Gửi ảnh vào bot để ghép thành căn.') + '</p>';
      } else if (kind === 'photohold') {
        inner = '<p class="cx-ask">' + esc(d.photo_count + ' ảnh đang chờ chữ mô tả') + '</p>' + photoGrid(d, 'Ảnh đang giữ') +
          '<div class="tn-card cx-card"><textarea class="cx-text" data-cx-text maxlength="4000" placeholder="Dán chữ mô tả căn vào đây">' + esc(text) + '</textarea></div>';
      } else if (kind === 'stray') {
        var cands = d.candidates || [];
        inner = '<p class="cx-ask">' + esc(d.title) + '</p><p class="tn-hint cx-sum">' + esc(d.photo_count + ' ảnh chưa xác định được thuộc căn nào.') + '</p>' + photoGrid(d, 'Ảnh đang giữ') +
          (cands.length ? '<div class="tn-rows" data-cx-cands>' + cands.map(function (c) {
            var key = c.kind + ':' + c.id, on = picked === key;
            return '<button type="button" class="tn-row cx-cand' + (on ? ' is-on' : '') + '" data-cand="' + esc(key) + '" role="radio" aria-checked="' + on + '">' +
              '<span class="tn-row__lb">' + esc(c.label || 'Căn') + '<span class="tn-row__sub">' + (c.kind === 'hold' ? 'Bài đang chờ ảnh' : 'Căn trong danh mục') + '</span></span>' +
              '<span class="cx-radio' + (on ? ' is-on' : '') + '" aria-hidden="true">' + UI.ICON.check(14) + '</span></button>';
          }).join('') + '</div>' : '<p class="tn-hint cx-sum">Chưa có căn hoặc tin nào để ghép ảnh. Chọn Tạo tin mới để giữ ảnh trong lúc chờ nội dung mô tả.</p>');
      } else if (kind === 'dup') {
        var oldId = d.old && d.old.id, oldKind = d.old && d.old.kind;
        var po = pickedOldEntry(d);
        if (po) { oldId = po.id; oldKind = po.kind; }
        inner = '<p class="cx-ask">Tin này giống một tin đã có</p>' + comparison(d, pickedOld) +
          (oldId && oldKind === 'listing' ? '<a class="cx-link" href="/v2/listings/' + esc(oldId) + '" data-go="/listings/' + esc(oldId) + '">Xem tin cũ ›</a>' : '') +
          (po && po.preview && (po.preview.change || []).length ? '<a class="cx-link" data-dupu-open href="/v2/dupupdate/' + esc(id) + '" data-go="/dupupdate/' + encodeURIComponent(id) + '/' + encodeURIComponent(oldId) + '">Chọn mục thông tin để cập nhật ›</a>' : '');
      } else if (d.group === 'bundle') {
        inner = bundleView(d);
      } else if (d.old) {
        var oldDraft = d.old.status === 'draft' || d.old.status === 'pending_info';
        inner = '<p class="cx-ask">' + (oldDraft ? 'Căn nháp này giống một nháp khác' : 'Căn nháp này giống một căn đã có') + '</p>' +
          comparison(d, pickedOld) +
          (oldDraft ? '' : '<a class="cx-link" href="/v2/listings/' + esc(pickedOldId(d)) + '" data-go="/listings/' + esc(pickedOldId(d)) + '">Xem căn hiện có ›</a>');
      } else {
        var miss = d.missing || [];
        inner = '<div class="tn-card cx-card"><h3>' + esc(d.title) + '</h3><p>' + (miss.length ? 'Còn thiếu ' + miss.length + ' mục trước khi lưu.' : 'Đủ thông tin, mở form để xác nhận.') + '</p></div>' + photoGrid(d, 'Ảnh của căn') +
          (miss.length ? '<div class="tn-rows">' + miss.map(function (m) { return UI.row({ icon: 'alert', label: m.label || m.field, plain: false }); }).join('') + '</div>' : '');
      }
      return '<div class="cx-detail">' + pills + inner + '</div>';
    }
    function bind() {
      Array.prototype.forEach.call(body.querySelectorAll('[data-cand]'), function (b) {
        b.addEventListener('click', function () { picked = b.getAttribute('data-cand'); PF.haptic.select(); body.innerHTML = view(data); bind(); App.refreshChrome(); });
      });
      Array.prototype.forEach.call(body.querySelectorAll('[data-cx-old]'), function (b) {
        b.addEventListener('click', function () {
          pickedOld = b.getAttribute('data-cx-old'); PF.haptic.select();
          var host = document.scrollingElement || document.documentElement, y = host.scrollTop;
          body.innerHTML = view(data); bind(); App.refreshChrome(); host.scrollTop = y;
        });
      });
      Array.prototype.forEach.call(body.querySelectorAll('[data-zoom]'), function (b) {
        b.addEventListener('click', function () {
          if (zoomed && zoomed.parentNode) zoomed.parentNode.removeChild(zoomed);
          zoomed = lightbox(b.getAttribute('data-zoom'), b.getAttribute('data-cap'));
        });
      });
      Array.prototype.forEach.call(body.querySelectorAll('[data-cx-bundle]'), function (b) {
        b.addEventListener('click', function () {
          var key = b.getAttribute('data-cx-bundle');
          PF.haptic.select && PF.haptic.select();
          run('bundle' + key, {}, key === 'both' ? 'Đã tách thành hai bản nháp ạ.' : 'Đã ghi loại căn ạ.');
        });
      });
      Array.prototype.forEach.call(body.querySelectorAll('[data-cx-tick]'), function (b) {
        b.addEventListener('click', function () {
          var key = b.getAttribute('data-cx-tick');
          ticks[key] = !ticks[key]; PF.haptic.select && PF.haptic.select();
          body.innerHTML = view(data); bind(); App.refreshChrome();
        });
      });
      var all = body.querySelector('[data-cx-tickall]');
      if (all) all.addEventListener('click', function () {
        var keys = bundleKeys(data), every = tickedKeys(data).length === keys.length;
        keys.forEach(function (k) { ticks[k] = !every; });
        PF.haptic.select && PF.haptic.select();
        body.innerHTML = view(data); bind(); App.refreshChrome();
      });
      var box = body.querySelector('[data-cx-text]');
      if (box) box.addEventListener('input', function () { text = box.value; App.refreshChrome(); });
    }

    var loaded = false;
    /* Back from the form after the item was settled: it is gone (404/409). That is not an error, go back quietly. */
    function loadItem() {
      return API.canxemItem(kind, id).then(function (d) { loaded = true; return d; }, function (e) {
        if (loaded && alive && e && (e.status === 404 || e.status === 409)) { App.back(); return new Promise(function () {}); }
        throw e;
      });
    }
    loader = UI.load(body, loadItem, function (d) { var html = view(d); return html; }, {
      what: 'mục này', notFound: 'Mục này đã được xử lý hoặc hết hạn rồi ạ.',
      onData: function () { bind(); App.refreshChrome(); }
    });

    function buttons() {
      if (!data) return {};
      if (kind === 'draft' && data.group === 'bundle') {
        var chosen = data.multi ? tickedKeys(data) : [];
        if (!chosen.length) return {};
        return { main: { text: 'Đăng ' + chosen.length + ' căn', loading: busy,
          onClick: function () { run('bundlepick', { keys: chosen }, 'Đã tách thành ' + chosen.length + ' nháp ạ.'); } } };
      }
      if (kind === 'draft' && data.old) {
        var intoDraft = data.old.status === 'draft' || data.old.status === 'pending_info';
        return {
          secondary: { text: data.published ? 'Khác căn' : (intoDraft ? 'Giữ riêng' : 'Giữ làm căn mới'), loading: busy,
            onClick: function () { run('keep', {}, '', openListing); } },
          main: { text: data.published ? 'Cùng căn' : (intoDraft ? 'Gộp vào nháp kia' : 'Cập nhật căn cũ'), loading: busy,
            onClick: function () {
              run('update', { old_id: pickedOldId(data) }, '', function (res) {
                if (res && res.conflicts) UI.toast('Có ' + res.conflicts + ' mục khác nhau, em để ' + UI.address() + ' chọn Đổi hay Giữ.');
                openListing(res);
              });
            } }
        };
      }
      if (kind === 'draft') return {
        secondary: { text: 'Xóa nháp', destructive: true, loading: busy, onClick: function () { ask('Xóa bản nháp này? Không thể hoàn tác.', 'delete', {}, 'Đã xóa nháp ạ.'); } },
        main: { text: 'Mở form xác nhận', loading: busy, onClick: function () { App.replace(data.form || ('/listings/' + id + '/edit')); } }
      };
      if (kind === 'cap') return {
        secondary: { text: 'Giữ như cũ, không lưu bài mới', loading: busy, onClick: function () { run('capno', {}, 'Đã giữ như cũ ạ.'); } },
        main: { text: 'Bỏ bài cũ, giữ bài mới', loading: busy, onClick: function () { run('capyes', {}, 'Đã giữ bài mới ạ.'); } }
      };
      if (kind === 'hold') return {
        secondary: { text: 'Hủy bài này', destructive: true, loading: busy, onClick: function () { ask('Hủy bài này? Bot sẽ bỏ bài đang giữ.', 'cancel', {}, 'Đã hủy bài ạ.'); } },
        main: { text: 'Ghép thành căn', loading: busy, disabled: !(data.photo_count > 0),
          onClick: function () { run('merge', {}, '', openListing); } }
      };
      if (kind === 'photohold') return {
        secondary: { text: 'Hủy ảnh', destructive: true, loading: busy, onClick: function () { ask('Hủy các ảnh đang chờ? Không hoàn tác được.', 'cancel', {}, 'Đã hủy ảnh ạ.'); } },
        main: { text: 'Dán chữ mô tả', loading: busy, disabled: !String(text).trim(),
          onClick: function () { run('text', { text: text }, '', openListing); } }
      };
      if (kind === 'stray') {
        var has = (data.candidates || []).length > 0;
        var make = { text: 'Tạo tin mới', loading: busy, onClick: function () { ask('Giữ ảnh này để tạo tin mới, chờ nội dung mô tả?', 'new', {}, '', function (res) { busy = false; if (res && res.open) App.replace(res.open); else App.back(); }); } };
        if (!has) return { main: make };
        return {
          secondary: { text: make.text, loading: busy, onClick: make.onClick },
          main: { text: 'Ghép vào căn đã chọn', loading: busy, disabled: !picked,
            onClick: function () { var p = picked.split(':'); run('attach', { target_kind: p[0], target_id: p.slice(1).join(':') }, '', openListing); } }
        };
      }
      return {
        secondary: { text: 'Vẫn tạo tin mới', loading: busy, onClick: function () { ask('Giữ tin này làm tin mới, không gộp vào tin cũ?', 'new', {}, '', openListing); } },
        main: { text: 'Cập nhật căn cũ', loading: busy, onClick: function () { run('update', { old_id: pickedOldId(data) }, '', openListing); } }
      };
    }
    return { buttons: buttons, destroy: function () { alive = false; if (zoomed && zoomed.parentNode) zoomed.parentNode.removeChild(zoomed); } };
  });

  /* ------------------------------------------------------------------------------------------------
     DUPUPDATE2 L4 (Khanh 19/11): "Cập nhật căn cũ" with a tick per changed field.
     One screen, two doors:
       /dupupdate/<token>[/<old id>]  a duplicate question the bot holds (Cần xem, the bot button; startapp du_<token>)
       /dupupdate/form                the web create form's 409 (the form hands over the candidate + its own body)
     The server decides every group and count (preview = dupupdate.dup_update_preview, the data the bot lists);
     this only draws it and sends the ticks: accept_fields (changed fields), accept_fill (empty fields) and
     add_photos (the photo block), L4b 19/11; the server rule is dupupdate.update_listing_from_duplicate. */
  var LONG_TEXT = { description: 1, highlights: 1, amenities: 1, private_note: 1 };
  function dupValue(key, value) {
    if (Array.isArray(value)) return value.join(', ');
    if (typeof value === 'boolean') return value ? 'có' : 'không';
    return cellText(key, value) || String(value);
  }
  function dupLong(item) {
    return !!LONG_TEXT[item.field] || String(item.old == null ? '' : dupValue(item.field, item.old)).length > 28 ||
      String(item.new == null ? '' : dupValue(item.field, item.new)).length > 28;
  }
  function dupDateLabel(ts) {
    if (!ts) return '';
    var d = new Date(Number(ts) * 1000);
    return ('0' + d.getDate()).slice(-2) + '/' + ('0' + (d.getMonth() + 1)).slice(-2);
  }
  function dupCheck(on) {
    return '<span class="du-chk' + (on ? ' on' : '') + '" aria-hidden="true">' + UI.ICON.check(14) + '</span>';
  }
  /* L4b (Khanh 19/11): the label counts what is really ticked; nothing ticked = the main button is off. */
  function dupLabel(src, pick) {
    var pv = src.preview, n = pick.sel.length, ch = (pv.change || []).length, fill = pick.fill.length,
      ph = pick.photos ? pv.photos_new || 0 : 0;
    if (n > 0) return { text: 'Cập nhật ' + n + ' trường' };
    if (ch > 0 && fill && ph) return { text: 'Chỉ thêm ảnh và ô trống' };
    if (ph > 0) return { text: 'Thêm ' + ph + ' ảnh' };
    if (fill > 0) return { text: 'Điền ' + fill + ' ô trống' };
    return ch > 0 ? { text: 'Giữ nguyên căn cũ', disabled: true } : { text: 'Không có gì để cập nhật', disabled: true };
  }
  function dupView(src, pick) {
    var sel = pick.sel, pv = src.preview, change = pv.change || [], fill = pv.fill || [], old = src.old || {};
    var html = '<div class="du-page" data-dupu-page><h2 class="du-title">Cập nhật căn hiện có</h2>' +
      '<p class="du-hint">' + (src.mode === 'form' ? 'Căn vừa nhập trùng với căn đã có.' : 'Tin mới trùng với căn đã có.') + ' Bỏ chọn những trường muốn giữ nguyên giá trị cũ.</p>' +
      '<div class="du-old" data-dupu-old><span class="du-old__ph">' + UI.ICON.image(22) + '</span><div class="du-old__t"><strong>' + esc(old.title || 'Căn đã có') + '</strong><small>' +
      esc([old.date_label ? 'Tin cũ đăng ' + old.date_label : 'Tin cũ', old.photo_count != null ? old.photo_count + ' ảnh' : ''].filter(Boolean).join(' · ')) + '</small></div>' +
      (old.status_label ? '<span class="du-pill">' + esc(old.status_label) + '</span>' : '') + '</div>';
    if (change.length) {
      html += '<div class="du-sec" data-dupu-group="change"><span>Khác nhau · ' + sel.length + '/' + change.length + ' được chọn</span>' +
        '<a role="button" tabindex="0" data-dupu-all>' + (sel.length ? 'Bỏ chọn hết' : 'Chọn hết') + '</a></div><div class="du-card">' +
        change.map(function (c) {
          var on = sel.indexOf(c.field) >= 0, key = c.field;
          var body = dupLong(c)
            ? '<div class="du-d"><p><span class="du-lb">Cũ</span><span class="du-o">' + esc(dupValue(key, c.old)) + '</span></p><p><span class="du-lb">Mới</span>' + esc(dupValue(key, c.new)) + '</p></div>'
            : '<div class="du-v"><span class="du-o">' + esc(dupValue(key, c.old)) + '</span><span class="du-ar">&rarr;</span><span class="du-n">' + esc(dupValue(key, c.new)) + '</span><span class="du-keep">giữ giá trị cũ</span></div>';
          return '<button type="button" class="du-f' + (on ? '' : ' off') + '" role="checkbox" aria-checked="' + on + '" data-dupu-field="' + esc(key) + '">' + dupCheck(on) +
            '<span class="du-f__b"><span class="du-f__k">' + esc(String(c.label || key).toUpperCase()) + '</span>' + body + '</span></button>';
        }).join('') + '</div>';
    }
    var addN = fill.length, ph = pv.photos_new || 0;
    if (addN || ph) {
      /* L4b: one tick per empty field + one for the block of new photos (the photo block counts as one item) */
      var total = addN + (ph ? 1 : 0), on = pick.fill.length + (ph && pick.photos ? 1 : 0);
      html += '<div class="du-sec is-fill" data-dupu-group="fill"><span>Sẽ tự thêm · ' + on + '/' + total + ' được chọn</span>' +
        '<a role="button" tabindex="0" data-dupu-fill-all>' + (on ? 'Bỏ chọn hết' : 'Chọn hết') + '</a></div>';
    }
    if (addN) {
      html += '<div class="du-card">' +
        fill.map(function (f) {
          var on = pick.fill.indexOf(f.field) >= 0;
          return '<button type="button" class="du-f' + (on ? '' : ' off') + '" role="checkbox" aria-checked="' + on + '" data-dupu-fill="' + esc(f.field) + '">' + dupCheck(on) +
            '<span class="du-f__b"><span class="du-f__k">' + esc(String(f.label || f.field).toUpperCase()) +
            '</span><div class="du-v"><span class="du-e">trống</span><span class="du-ar">&rarr;</span><span class="du-n">' + esc(dupValue(f.field, f.value)) + '</span><span class="du-keep">để trống</span></div></span></button>';
        }).join('') + '</div>';
    }
    if (ph || pv.photos_dup) {
      var thumbs = !pv.photos_dup && (src.newThumbs || []).length ? (src.newThumbs || []).slice(0, 3) : [];
      var count = '<strong>' + (ph ? '+' + ph + ' ảnh mới' : 'Không có ảnh mới') + '</strong>' +
        (pv.photos_dup ? '<span>' + pv.photos_dup + ' ảnh trùng đã bỏ</span>' : '');
      html += '<div class="du-ph" data-dupu-photos>' + (thumbs.length ? '<div class="du-ph__row">' + thumbs.map(function (u) {
        return '<div class="du-th"><em>Mới</em><img src="' + esc(u) + '" alt="" loading="lazy"></div>';
      }).join('') + '</div>' : '') + (ph
        ? '<button type="button" class="du-ph__pick' + (pick.photos ? '' : ' off') + '" role="checkbox" aria-checked="' + !!pick.photos + '" data-dupu-photos-pick>' +
          dupCheck(!!pick.photos) + '<span class="du-ph__n">' + count + '</span></button>'
        : '<p class="du-ph__n">' + count + '</p>') + '</div>';
    }
    if (!change.length && addN === 0 && !ph) html += '<p class="du-only">Tin mới không có thông tin khác với tin cũ.</p>';
    else if (!change.length) html += '<p class="du-only" data-dupu-only>Không có trường nào khác nhau. Chỉ bổ sung thông tin hoặc ảnh mới vào căn hiện có.</p>';
    if (src.mode === 'token') {
      /* Khanh 20/11: tin trùng không có gì mới = căn chắc còn trống; hỏi lại rồi bỏ tin mới. */
      if (pv.nothing_new || pick.ask) {
        html += '<div class="du-card du-ask" data-dupu-ask><p class="du-only">' + esc(STILL_FREE_Q) + '</p>' +
          '<div class="du-ask__row"><button type="button" class="du-ask__b" data-dupu-free="a">Còn trống</button>' +
          '<button type="button" class="du-ask__b" data-dupu-free="r">Đã cho thuê</button></div></div>';
      } else {
        html += '<p class="du-only"><a role="button" tabindex="0" data-dupu-keepold>Bỏ tin mới, giữ căn hiện có</a></p>';
      }
    }
    return html + '</div>';
  }
  var STILL_FREE_Q = 'Căn này vẫn còn trống phải không ạ?';

  function dupSource(kind, id, oldId) {
    if (kind === 'form') {
      var give = root.TrueNestForms && root.TrueNestForms.take ? root.TrueNestForms.take('/dupupdate/form') : {};
      var cand = give && give.cand;
      if (!cand || !cand.preview || !give.body) return Promise.resolve(null);
      var photos = give.body.fields && give.body.fields.photo_add_urls || [];
      return Promise.resolve({ mode: 'form', body: give.body, preview: cand.preview, newThumbs: photos,
        old: { id: cand.id, title: cand.name || 'Căn đã có', status_label: '', date_label: dupDateLabel(cand.created_at), photo_count: cand.photo_count } });
    }
    return API.canxemItem('dup', id).then(function (d) {
      var olds = (d.olds || []).filter(function (o) { return o.kind === 'listing' && o.preview; }), od = olds[0];
      olds.forEach(function (o) { if (oldId && String(o.id) === String(oldId)) od = o; });
      if (!od) return { mode: 'token', none: true };
      return { mode: 'token', token: id, preview: od.preview, newThumbs: (d.new && d.new.thumbs) || [],
        old: { id: od.id, title: od.title, status_label: od.status_label, date_label: od.date_label, photo_count: od.photo_count } };
    });
  }

  App.route('/dupupdate/:id', 'Cập nhật căn cũ', function (ctx) { return dupScreen(ctx, ctx.params.id, ''); });
  App.route('/dupupdate/:id/:old', 'Cập nhật căn cũ', function (ctx) { return dupScreen(ctx, ctx.params.id, ctx.params.old); });

  function dupScreen(ctx, id, oldId) {
    var kind = id === 'form' ? 'form' : 'token';
    var src = null, busy = false, alive = true;
    var pick = { sel: [], fill: [], photos: false };   // ticked changed fields, ticked empty fields, the photo block
    ctx.el.innerHTML = '<main class="cx-page" data-dupupdate data-mode="' + kind + '"><div data-dupu-body></div></main>';
    var body = ctx.el.querySelector('[data-dupu-body]');
    var offered = false;
    function draw() { body.innerHTML = dupView(src, pick); App.refreshChrome(); }
    function fillFields() { return (src.preview.fill || []).map(function (f) { return f.field; }); }
    function fail(e) {
      busy = false; App.refreshChrome();
      if (e && e.status === 401) { UI.toast('Phiên đã hết, mở lại app giúp em nhé.'); return; }
      if (e && (e.status === 404 || e.status === 409)) { UI.toast(errText(e)); App.back(); return; }
      UI.toast(errText(e));
    }
    function toggle(list, field) {
      var at = list.indexOf(field);
      if (at >= 0) list.splice(at, 1); else list.push(field);
      PF.haptic.select(); draw();
    }
    body.addEventListener('click', function (ev) {
      if (!src || src.none || !ev.target.closest) return;
      var t = ev.target;
      if (t.closest('[data-dupu-all]')) {
        pick.sel = pick.sel.length ? [] : (src.preview.change || []).map(function (c) { return c.field; });
        PF.haptic.select(); draw(); return;
      }
      if (t.closest('[data-dupu-fill-all]')) {
        var any = pick.fill.length || pick.photos;
        pick.fill = any ? [] : fillFields();
        pick.photos = !any && (src.preview.photos_new || 0) > 0;
        PF.haptic.select(); draw(); return;
      }
      if (t.closest('[data-dupu-photos-pick]')) { pick.photos = !pick.photos; PF.haptic.select(); draw(); return; }
      var free = t.closest('[data-dupu-free]');
      if (free) { keepOld(free.getAttribute('data-dupu-free') === 'a'); return; }
      if (t.closest('[data-dupu-keepold]')) { askFree(); return; }
      var fillRow = t.closest('[data-dupu-fill]');
      if (fillRow) { toggle(pick.fill, fillRow.getAttribute('data-dupu-fill')); return; }
      var row = t.closest('[data-dupu-field]');
      if (row) toggle(pick.sel, row.getAttribute('data-dupu-field'));
    });
    function opened(res) {
      busy = false;
      if (res && res.open) App.replace(res.open);
      else if (res && res.id) App.replace('/listings/' + encodeURIComponent(res.id));
      else App.back();
    }
    function save() {
      if (busy || !src || src.none) return;
      busy = true; App.refreshChrome();
      var choice = { accept_fields: pick.sel.slice(), accept_fill: pick.fill.slice(), add_photos: !!pick.photos };
      var go = src.mode === 'form'
        ? API.createListing(Object.assign({}, src.body, { duplicate_action: 'update', duplicate_of: src.old.id }, choice))
        : API.canxemAct('dup', src.token, 'update', Object.assign({ old_id: src.old.id }, choice));
      go.then(function (res) { if (!alive) return; PF.haptic.success && PF.haptic.success(); UI.toast('Đã cập nhật căn cũ ạ.'); opened(res); }, fail);
    }
    function makeNew() {
      if (busy || !src || src.none) return;
      PF.confirm('Giữ tin này làm căn mới, không gộp vào căn cũ?', function (ok) {
        if (!ok) return;
        busy = true; App.refreshChrome();
        var go = src.mode === 'form'
          ? API.createListing(Object.assign({}, src.body, { duplicate_action: 'new' }))
          : API.canxemAct('dup', src.token, 'new', {});
        go.then(function (res) { if (!alive) return; opened(res); }, fail);
      });
    }
    /* "Bỏ tin mới, giữ căn cũ": hỏi còn trống/đã thuê qua lớp nền tảng; không có popup thì hỏi ngay trong trang. */
    function askFree() {
      if (busy || !src || src.none) return;
      PF.haptic.tap();
      var shown = PF.choose && PF.choose(STILL_FREE_Q, [{ id: 'a', text: 'Còn trống' }, { id: 'r', text: 'Đã thuê' }],
        function (choice) { if (choice === 'a' || choice === 'r') keepOld(choice === 'a'); });
      if (!shown) { pick.ask = true; draw(); }
    }
    function keepOld(available) {
      if (busy || !src || src.none) return;
      busy = true; App.refreshChrome();
      API.canxemAct('dup', src.token, 'keepold', { old_id: src.old.id, available: available }).then(function (res) {
        if (!alive) return;
        PF.haptic.success && PF.haptic.success();
        UI.toast(available ? 'Đã bỏ tin mới, căn cũ vẫn còn trống ạ.' : 'Đã bỏ tin mới, căn hiện có đã chuyển sang trạng thái Đã cho thuê ạ.');
        opened(res);
      }, fail);
    }
    UI.load(body, function () { return dupSource(kind, id, oldId); }, function (s) {
      src = s;
      if (!s) return '';
      if (s.none) { App.replace('/canxem/dup/' + encodeURIComponent(id)); return ''; }
      if (!offered) {
        offered = true;   // every tick on by default (Khanh Q3 a, L4b)
        pick.sel = (s.preview.change || []).map(function (c) { return c.field; });
        pick.fill = (s.preview.fill || []).map(function (f) { return f.field; });
        pick.photos = (s.preview.photos_new || 0) > 0;
      }
      return dupView(s, pick);
    }, {
      what: 'tin trùng',
      empty: UI.emptyState('refresh', 'Không còn gì để so sánh', UI.addressText('Mở lại biểu mẫu rồi bấm Lưu lần nữa để __ADDRESS__ xem căn trùng nhé.')),
      onData: function () { App.refreshChrome(); }
    });
    return {
      buttons: function () {
        if (!src || src.none) return {};
        var lab = dupLabel(src, pick);
        return {
          main: { text: lab.text, loading: busy, disabled: !!lab.disabled, onClick: save },
          secondary: { text: 'Vẫn tạo căn mới', loading: busy, onClick: makeNew }
        };
      },
      destroy: function () { alive = false; }
    };
  }
})(window);
