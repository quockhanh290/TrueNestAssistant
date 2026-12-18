(function (root) {
  'use strict';
  /* CANXEM 08/11: "Cần xem" - the posts, photos and duplicate questions the bot is holding for the broker.
     Data and every action come from /api/canxem (review_queue.py, the same functions the bot buttons call).
     Colours via tokens only; irreversible actions ask again through PF.confirm. */
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var U3 = root.TrueNestUI3, esc = UI.esc;
  var T = UI.T || function (vi, s) { return s ? String(vi).replace(/\{(\w+)\}/g, function (m, k) { return k in s ? s[k] : m; }) : vi; };
  var TN = UI.TN || function (vi, n, s) { return T(vi, Object.assign({ n: n }, s || {})); }, SV = UI.sv || function (x) { return x; }, EN_ = UI.lang && UI.lang() === 'en';
  /* Chu may chu: nhan roi ten can (titleText doi 3PN, loai nha sang tieng Anh). */
  function srv(s) { return UI.titleText ? UI.titleText(SV(s)) : SV(s); }
  /* "25/12" (may chu) -> "25 Dec" (en). */
  function dmText(s) { var m = /^(\d{1,2})\/(\d{1,2})$/.exec(String(s || '')); return EN_ && m && UI.isoDay ? UI.isoDay('2000-' + ('0' + m[2]).slice(-2) + '-' + ('0' + m[1]).slice(-2)).replace(/ 2000$/, '') : String(s || ''); }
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
  /* Luoi an toan: nhom may chu tra ve ma v3 chua biet van hien (cuoi danh sach), ten lay theo loai (kind), khong bi an im. */
  function groupMeta(k, item) { return GROUP[k] || (item && KIND[item.kind]) || KIND.draft; }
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
    if (min < 1) return T('vừa xong');
    if (min < 60) return T('{n} phút trước', { n: min });
    if (min < 1440) return T('{n} giờ trước', { n: Math.floor(min / 60) });
    return T('{n} ngày trước', { n: Math.floor(min / 1440) });
  }
  function gapText(sec) {
    sec = Number(sec); if (!(sec > 0)) sec = 0;
    if (sec < 60) return T('dưới 1 phút');
    if (sec < 3600) return T('{n} phút', { n: Math.floor(sec / 60) });
    if (sec < 86400) {
      var h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60);
      return m > 0 ? T('{h} giờ {m} phút', { h: h, m: m }) : T('{h} giờ', { h: h });
    }
    return T('{n} ngày', { n: Math.floor(sec / 86400) });
  }
  function leftText(item) {
    if (item.expires_at == null) return T('giữ đến khi xử lý');
    var sec = Number(item.expires_at) - Date.now() / 1000;
    if (sec <= 0) return T('sắp hết hạn');
    if (sec < 86400) return T('còn {n} giờ', { n: Math.max(1, Math.ceil(sec / 3600)) });
    return T('còn {n} ngày', { n: Math.ceil(sec / 86400) });
  }
  function errText(e) {
    var code = e && e.body && e.body.error || e && e.code || '';
    var vi = e && e.body && e.body.error_vi || e && e.error_vi || '';
    return UI.addressText(SV(vi) || ERR[code] || 'Chưa làm được, thử lại giúp em nhé.');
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
    return (VALUE[key] && VALUE[key][value]) ? T(VALUE[key][value]) : String(value);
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
    var meta = groupMeta(groupOf(item), item);
    var late = item.expiring_soon;
    var thumb = item.thumb
      ? '<span class="cx-thw"><img class="tn-th cx-img" src="' + esc(item.thumb) + '" alt="" loading="lazy"><i class="cx-tbadge" aria-hidden="true">' + UI.ICON[meta.icon](13) + '</i></span>'
      : iconTile(item.kind);
    var photos = item.photo_count ? UI.ICON.camera(14) + item.photo_count : '';
    return '<a class="tn-cr cx-row" data-cx-row data-kind="' + esc(item.kind) + '" data-group="' + esc(groupOf(item)) + '" href="' + U3.href(itemPath(item)) + '" data-go="' + esc(itemPath(item)) + '">' + thumb +
      '<span class="tn-cr__b"><span class="tn-ln tn-ln1"><span>' + esc(srv(item.title)) + '</span><span class="cx-age' + (late ? ' is-late' : '') + '">' + esc(ageText(item.received_at)) + '</span></span>' +
      '<span class="tn-ln tn-ln2"><span>' + esc(T(meta.name) + (item.sub ? ' · ' + srv(item.sub) : '')) + '</span></span>' +
      '<span class="tn-ln tn-ln3"><span>' + (photos ? '<span class="tn-sp">' + photos + '</span>' : '') + '</span>' +
      /* PENDSKIP C13: a question left for later shows «Để sau lúc HH:MM» (server text, Vietnam time) in place of the time left. */
      (item.skipped_label
        ? '<span class="cx-later">' + esc(SV(item.skipped_label)) + '</span>'
        : '<span class="' + (late ? 'tn-lack' : '') + '">' + (late ? UI.ICON.alert(14) : '') + esc(leftText(item)) + '</span>') +
      '</span></span></a>';
  }

  App.route('/canxem', function () { return T('Cần xem'); }, function (ctx) {
    watchImages(ctx.el);
    ctx.el.innerHTML = '<main class="cx-page v3-page" data-canxem-list><h1 class="v3-h1">' + esc(T('Cần xem')) + '</h1><div data-cx-body></div></main>';
    var body = ctx.el.querySelector('[data-cx-body]');
    var cancelling = false;
    /* 17/11: quick action per group - cancel every item of that reason after one confirm. */
    body.addEventListener('click', function (ev) {
      var btn = ev.target.closest && ev.target.closest('[data-cx-cancelgroup]');
      if (!btn) return;
      var grp = btn.getAttribute('data-cx-cancelgroup');
      var rows = body.querySelectorAll('[data-cx-row][data-group="' + grp + '"]');
      var ids = [].map.call(rows, function (r) { return [r.getAttribute('data-kind'), (r.getAttribute('data-go') || '').split('/').pop()]; });
      if (!ids.length || cancelling) return;
      PF.haptic.tap();
      PF.confirm(TN('Hủy {n} mục "{group}"? Không hoàn tác được.', ids.length, { group: T(GROUP[grp].name) }), function (ok) {
        if (!ok || cancelling) return;
        cancelling = true; btn.disabled = true;
        Promise.all(ids.map(function (pair) { return API.canxemAct(pair[0], decodeURIComponent(pair[1]), 'cancel', {}).then(function () { return 1; }, function () { return 0; }); }))
          .then(function (r) {
            cancelling = false;
            var done = r.reduce(function (a, b) { return a + b; }, 0), failed = r.length - done;
            if (failed) { PF.haptic.error(); UI.toast(TN('Đã hủy {n} mục, {m} mục chưa hủy được, thử lại giúp em ạ.', done, { m: failed })); }
            else { PF.haptic.success(); UI.toast(TN('Đã hủy {n} mục ạ.', done)); }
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
      var html = '<p class="tn-hint cx-sum">' + esc(TN('{n} mục bot đang giữ', items.length)) + '</p>';
      var order = GROUP_ORDER.concat(Object.keys(groups).filter(function (k) { return GROUP_ORDER.indexOf(k) < 0; }));
      order.forEach(function (k) {
        if (!groups[k]) return;
        var quick = CANCEL_GROUPS[k]
          ? '<button type="button" class="tn-sec__n" data-cx-cancelgroup="' + k + '">' + esc(T('Hủy cả nhóm')) + '</button>' : "";
        html += UI.sec(T(groupMeta(k, groups[k][0]).name), '<span class="tn-sec__n">' + groups[k].length + '</span>' + quick) +
          '<div class="tn-grp" style="--sep:90px" data-cx-group="' + k + '">' + groups[k].map(listRow).join('') + '</div>';
      });
      return html;
    }, {
      what: 'danh sách Cần xem',
      /* Same shape as listRow: hint line, then 64px-thumb rows with three lines (Khanh 08/11). */
      skeleton: UI.skWrap('<div class="tn-hint cx-sum" style="margin:1em 0">' + UI.sb('55%', 12, 'margin:3px 0') + '</div><div class="tn-grp" style="--sep:90px">' +
        [0, 1, 2, 3].map(function () { return '<div class="tn-cr cx-row tn-cr--sk"><div class="tn-th tn-skb"></div><span class="tn-cr__b">' + UI.sb('62%', 16) + UI.sb('48%', 12) + UI.sb('80%', 12) + '</span></div>'; }).join('') + '</div>'),
      empty: U3.empty({ kind: 'quiet', icon: 'check', title: T('Không có gì cần xem'), text: UI.addressText('Bot hiện không giữ bài, ảnh hay câu hỏi nào của __ADDRESS__.') })
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- detail */
  function fieldRows(fields, labels) {
    var keys = Object.keys(fields || {});
    if (!keys.length) return '';
    return '<div class="tn-rows cx-kv">' + keys.map(function (key) {
      return UI.row({ label: T((labels || {})[key] || key), val: fmtValue(key, fields[key]), plain: true });
    }).join('') + '</div>';
  }
  /* DUPCMP 12/11: the server decides which rows differ and how they group; this only draws them. */
  var UNIT = { area_m2: ' m²', deposit_months: ' tháng', min_lease_months: ' tháng' };
  function cellText(key, value) {
    if (value == null || value === '') return '';
    if (key === 'address') return String(value);
    if (key === 'available_from' && /^\d{4}-\d{2}-\d{2}$/.test(String(value))) { var q = String(value).split('-'); return EN_ && UI.isoDay ? UI.isoDay(String(value)) : q[2] + '/' + q[1]; }
    if (key === 'deposit_months' || key === 'min_lease_months') return TN('{n} tháng', value);
    return fmtValue(key, value) + (UNIT[key] || '');
  }
  function cell(row, who) {
    var text = cellText(row.key, row[who]);
    if (!text) return '<div data-cx-cell="' + who + '" class="dc-miss">—</div>';
    return '<div data-cx-cell="' + who + '" class="' + (row.differs ? 'is-diff ' : '') + (/^(price_vnd|area_m2|floor_number|bedrooms|bathrooms|deposit_months|min_lease_months|available_from)$/.test(row.key) ? 'dc-num' : '') + '">' + esc(text) + '</div>';
  }
  function strip(who, label, list, count) {
    if (!list.length) return '<p class="dc-note">' + esc(count ? T('Ảnh chưa hiện được.') : T('Chưa có ảnh.')) + '</p>';
    return '<div class="dc-strip">' + list.map(function (u, i) {
      return '<button type="button" class="dc-th" data-zoom="' + esc(u) + '" data-cap="' + esc(T('{label} · ảnh {i}/{n}', { label: label, i: i + 1, n: list.length })) + '" aria-label="' + esc(T('Phóng to ảnh {n}', { n: i + 1 })) + '"><img src="' + esc(u) + '" alt="" loading="lazy"></button>';
    }).join('') + '</div>';
  }
  function photoRows(d, od) {
    var nw = d.new || {};
    var newCount = nw.photo_count != null ? nw.photo_count : (nw.thumbs || []).length;
    var oldPill = od.status_label ? '<span class="tn-pill ' + (od.status === 'rented' ? 'tn-s-rented' : (od.status === 'hold' || od.status === 'draft' || od.status === 'pending_info' || od.status === 'expired' || od.status === 'uncertain' ? 'tn-s-soon' : 'tn-s-open')) + '">' + esc(T(od.status_label)) + '</span>' : '';
    var oldCount = od.photo_count != null ? od.photo_count : (od.thumbs || []).length;
    return '<div class="tn-card dc-ph" data-cx-photos>' +
      '<div class="dc-ph__row" data-cx-photorow="new"><div class="dc-ph__h"><b>' + esc(T('Tin mới')) + '</b><span class="dc-mut">' + esc(nw.date_label ? TN('{n} ảnh · {date}', newCount, { date: dmText(nw.date_label) }) : TN('{n} ảnh', newCount)) + '</span></div>' + strip('new', T('Tin mới'), nw.thumbs || [], newCount) + '</div>' +
      '<div class="dc-ph__row" data-cx-photorow="old"><div class="dc-ph__h"><b>' + esc(T('Tin cũ')) + '</b>' + oldPill + '<span class="dc-mut">' + esc(od.date_label ? TN('{n} ảnh · đăng {date}', oldCount, { date: dmText(od.date_label) }) : TN('{n} ảnh', oldCount)) + '</span></div>' + strip('old', T('Tin cũ'), od.thumbs || [], od.photo_count) + '</div></div>';
  }
  function pickCards(olds, pickedId) {
    return '<div class="dc-pick__h">' + esc(TN('Tin mới giống {n} căn cũ, chọn căn để so', olds.length)) + '</div><div class="dc-pick" role="radiogroup" aria-label="' + esc(T('Căn cũ để so')) + '">' +
      olds.map(function (o) {
        var f = o.fields || {}, on = String(o.id) === String(pickedId);
        return '<button type="button" class="dc-chip' + (on ? ' is-on' : '') + '" role="radio" aria-checked="' + on + '" data-cx-old="' + esc(o.id) + '"><b>' + esc(f.price_vnd != null ? (UI.fmtPrice(f.price_vnd) || f.price_vnd) : T('Chưa có giá')) + '</b>' +
          '<span>' + esc(f.address || f.district || T('Chưa có địa chỉ')) + '</span>' +
          '<span>' + esc([fmtValue('property_type', f.property_type), f.bedrooms != null ? (window.TrueNestUI.bed || String)(f.bedrooms + 'PN') : '', T(o.status_label || '')].filter(function (x) { return x && x !== '-'; }).join(' · ')) + '</span></button>';
      }).join('') + '</div>';
  }
  function compareBlock(d, od) {
    var rows = od.rows || [], html = '', seen = {};
    /* v3 (Khanh 27/11 "Theo mau"): a differing pinned row (Gia, Dia chi) sits under the "Khac nhau" band; N counted here from rows. */
    var pinSame = [], pinDiff = [], diffRows = [], sameRows = [];
    rows.forEach(function (r) {
      if (r.group === 'pin') (r.differs ? pinDiff : pinSame).push(r);
      else if (r.group === 'diff') diffRows.push(r);
      else sameRows.push(r);
    });
    var diffAll = pinDiff.concat(diffRows);
    html += '<div class="dc-cmp"><div class="cx-cmp" data-cx-compare><div class="cx-cmp__h"></div><div class="cx-cmp__h">' + esc(T('Tin mới')) + '</div><div class="cx-cmp__h">' + esc(T('Tin cũ')) + '<span class="dc-cmp__sub">' + esc(T(od.status_label || '')) + '</span></div>';
    function one(r) { return '<div class="cx-cmp__r" data-cx-row="' + esc(r.key) + '"><div class="cx-cmp__k">' + esc(T(r.label || r.key)) + '</div>' + cell(r, 'new') + cell(r, 'old') + '</div>'; }
    pinSame.forEach(function (r) { html += one(r); });
    if (diffAll.length) html += '<div class="dc-sec is-diff" data-cx-group="diff"><b>' + esc(T('Khác nhau · {n}', { n: diffAll.length })) + '</b></div>';
    diffAll.forEach(function (r) { html += one(r); });
    sameRows.forEach(function (r) {
      if (r.group === 'same' && !seen.same && od.same_count > 0) { seen.same = 1; html += '<div class="dc-sec" data-cx-group="same"><b>' + esc(T('Giống nhau hoặc thiếu tin · {n}', { n: od.same_count })) + '</b></div>'; }
      html += one(r);
    });
    html += '</div></div><p class="dc-note">' + esc(T('Dấu — là tin đó không ghi mục này. Chỉ mục có ở cả hai tin mà khác nhau mới tô màu.')) + '</p>';
    html += '<details class="dc-raw v3-disc" data-cx-raw="new"><summary>' + esc(T('Chữ gốc của tin mới')) + '</summary><p class="cx-quote">' + esc(d.new && d.new.raw_text || '') + '</p></details>';
    html += '<details class="dc-raw v3-disc" data-cx-raw="old"><summary>' + esc(T('Chữ gốc của tin cũ')) + '</summary><p class="cx-quote">' + esc(od.raw_text || '') + '</p></details>';
    return html;
  }
  /* The whole compare section for the duplicate screen and the duplicate draft. */
  function comparison(d, pickedId) {
    var olds = d.olds || [];
    if (!olds.length) return photoGrid(d, T('Ảnh tin mới'));
    var od = olds[0];
    olds.forEach(function (o) { if (String(o.id) === String(pickedId)) od = o; });
    return (olds.length > 1 ? pickCards(olds, od.id) : '') + photoRows(d, od) + compareBlock(d, od);
  }
  function lightbox(src, cap) {
    var box = document.createElement('div');
    box.className = 'dc-lb is-on'; box.setAttribute('data-cx-lightbox', '');
    box.innerHTML = '<button type="button" class="dc-lb__x" data-lb-close aria-label="' + esc(T('Đóng')) + '">×</button><img alt="" src="' + esc(src) + '"><p>' + esc(cap || '') + '</p>';
    box.addEventListener('click', function () { if (box.parentNode) box.parentNode.removeChild(box); });
    document.body.appendChild(box);
    return box;
  }

  App.route('/canxem/:kind/:id', function () { return T('Chi tiết'); }, function (ctx) {
    var kind = ctx.params.kind, id = ctx.params.id;
    var data = null, picked = '', pickedOld = '', busy = false, text = '', alive = true, zoomed = null;
    var ticks = {};   /* SPLIT70: cac loai can duoc tick tren bai co tu 3 loai tro len */
    watchImages(ctx.el);
    ctx.el.innerHTML = '<main class="cx-page v3-page" data-canxem-detail data-kind="' + esc(kind) + '"><div data-cx-body></div></main>';
    var body = ctx.el.querySelector('[data-cx-body]');
    var loader;

    function done(message) {
      busy = false; PF.haptic.success && PF.haptic.success();
      if (message) UI.toast(message);
      App.back();
    }
    function fail(e) {
      busy = false; App.refreshChrome(); PF.haptic.error();
      if (e && e.status === 401) { UI.toast(T('Phiên đã hết, mở lại app giúp em nhé.')); return; }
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
    /* SPLIT70: bao ket qua bang chinh chu may chu tra ve (text_vi, giong tin bot), roi quay lai danh sach. */
    function bundleDone(res) { done(res && res.text_vi ? UI.addressText(SV(res.text_vi)) : T('Đã ghi ạ.')); }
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
    /* SPLIT70 (mau ask-2 / ask-3-tick, Khanh 23/11): cau hoi va nhan nut do may chu gui (bundle70, giong nut b70: cua bot);
       2 loai = ba dong tra loi ngay, tu 3 loai = dong tick + "Chon tat ca" + nut day "Dang N can". */
    function isAllKey(k) { return k === 'both' || k === 'all'; }
    function bundleKeys(d) { return (d.options || []).filter(function (o) { return !isAllKey(o.key); }).map(function (o) { return o.key; }); }
    function tickedKeys(d) { return bundleKeys(d).filter(function (k) { return ticks[k]; }); }
    function bundleRow(o, d, multi) {
      var sub = isAllKey(o.key) ? TN('Mỗi loại một tin đúng phòng và giá, chung {n} ảnh', d.photo_count || 0)
        : T('Đăng một tin {label}', { label: SV(o.label).replace(' · ', ', giá ') });
      if (multi) {
        var on = !!ticks[o.key];
        return '<button type="button" class="tn-row cx-cand' + (on ? ' is-on' : '') + '" role="checkbox" aria-checked="' + on + '" data-cx-tick="' + esc(o.key) + '"><span class="tn-chk tn-chk--sq" aria-hidden="true">' + UI.ICON.check(14) + '</span>' +
          '<span class="tn-row__lb">' + esc(SV(o.label)) + '<span class="tn-row__sub">' + esc(sub) + '</span></span></button>';
      }
      return UI.row({ icon: isAllKey(o.key) ? 'grid' : 'building', label: SV(o.label), sub: sub, btn: 'data-cx-bundle="' + esc(o.key) + '"' });
    }
    function bundleView(d) {
      var multi = !!d.multi, keys = bundleKeys(d), n = tickedKeys(d).length;
      var rows = (d.options || []).filter(function (o) { return multi ? keys.indexOf(o.key) >= 0 : true; });
      var right = multi ? '<button type="button" class="tn-sec__n" data-cx-tickall>' + esc(n === keys.length ? T('Bỏ chọn hết') : T('Chọn tất cả')) + '</button>' : '';
      return '<p class="cx-ask" data-cx-question>' + esc(UI.addressText(SV(d.title || ''))).replace(/\n/g, '<br>') + '</p>' +
        '<p class="tn-hint cx-sum">' + esc(multi ? TN('Tick các loại muốn đăng, mỗi loại thành một tin, chung {n} ảnh.', d.photo_count || 0) : T('Bot đọc thấy hai loại căn, mỗi loại một giá.')) + '</p>' +
        photoGrid(d, T('Ảnh của bài')) +
        UI.sec(multi ? TN('Chọn căn để đăng · đã chọn {n}', n) : T('Chọn căn để đăng'), right) +
        '<div class="tn-rows" data-cx-bundle-rows>' + rows.map(function (o) { return bundleRow(o, d, multi); }).join('') + '</div>';
    }
    function view(d) {
      data = d;
      var meta = GROUP[d.group] || KIND[kind] || KIND.draft, late = d.expiring_soon;
      var pills = '<div class="cx-pills">' + '<span class="v3-bd v3-bd--soft">' + esc(T(meta.name)) + '</span>' +(d.expires_at != null ? UI.pill(leftText(d), late ? 'urgent' : 'soon') : '') + '</div>';
      var inner = '';
      if (kind === 'cap') {
        inner = '<p class="cx-ask">' + esc(UI.addressText(SV(d.question_vi || ''))).replace(/\n/g, '<br>') + '</p>' +
          '<div class="tn-card cx-card"><h3>' + esc(T('Bài mới')) + '</h3><p class="cx-quote">' + esc(d.raw_text || '') + '</p></div>' +
          fieldRows(d.fields, d.labels) +
          '<p class="tn-hint cx-sum">' + esc(T('Câu hỏi này chỉ chờ trả lời trong 10 phút.')) + '</p>';
      } else if (kind === 'hold') {
        inner = '<div class="tn-card cx-card"><h3>' + esc(T('Bài đã dán')) + '</h3><p class="cx-quote">' + esc(d.raw_text || '') + '</p></div>' +
          photoGrid(d, T('Ảnh đang giữ')) + fieldRows(d.fields, d.labels) +
          '<p class="tn-hint cx-sum">' + esc(d.photo_count ? TN('{n} ảnh đang chờ cùng bài này.', d.photo_count) : T('Chưa có ảnh. Gửi ảnh vào bot để ghép thành căn.')) + '</p>';
      } else if (kind === 'photohold') {
        inner = '<p class="cx-ask">' + esc(TN('{n} ảnh đang chờ chữ mô tả', d.photo_count)) + '</p>' + photoGrid(d, T('Ảnh đang giữ')) +
          '<div class="tn-card cx-card"><textarea class="cx-text" data-cx-text maxlength="4000" placeholder="' + esc(T('Dán chữ mô tả căn vào đây')) + '">' + esc(text) + '</textarea></div>';
      } else if (kind === 'stray') {
        var cands = (d.targets && d.targets.length) ? d.targets : (d.candidates || []);
        if (!picked && d.suggest) picked = d.suggest.target_kind + ':' + d.suggest.target_id;
        var blocks = (d.timeline || []).map(function (b) {
          return '<div class="tn-card cx-card"><h3>' + esc(b.title || (b.block_kind === 'photos' ? TN('{n} ảnh', b.photo_count) : T('Bài đã nhận'))) + '</h3>' +
            '<p class="tn-hint">' + esc((b.source ? b.source + ' · ' : '') + ageText(b.received_at)) + '</p></div>';
        }).join('');
        var hint = d.suggest ? T('Bot gợi ý sẵn · sau bài {gap}', { gap: gapText(d.suggest.gap_s) }) :
          (d.no_suggest_reason && d.no_suggest_reason.nearest_gap_s != null ? T('Bài gần nhất cách {gap}.', { gap: gapText(d.no_suggest_reason.nearest_gap_s) }) : T('Chưa có bài phù hợp trong 10 phút.'));
        inner = '<p class="cx-ask">' + esc(srv(d.title)) + '</p><p class="tn-hint cx-sum">' + esc(hint) + '</p>' + blocks + photoGrid(d, T('Ảnh đang giữ')) +
          (cands.length ? '<div class="tn-rows" data-cx-cands>' + cands.map(function (c) {
            var ck = c.target_kind || c.kind, ci = c.target_id || c.id, key = ck + ':' + ci, on = picked === key;
            return '<button type="button" class="tn-row cx-cand' + (on ? ' is-on' : '') + '" data-cand="' + esc(key) + '" role="radio" aria-checked="' + on + '">' +
              '<span class="tn-row__lb">' + esc(c.label ? srv(c.label) : T('Căn')) + '<span class="tn-row__sub">' + esc(ck === 'hold' ? T('Bài đang chờ ảnh') : T('Căn trong danh mục')) + '</span></span>' +
                '<span class="cx-radio' + (on ? ' is-on' : '') + '" aria-hidden="true">' + UI.ICON.check(14) + '</span><span class="sr-only">' + esc(T('Chọn bài này')) + '</span></button>';
          }).join('') + '</div>' : '<p class="tn-hint cx-sum">' + esc(T('Chưa có căn hay bài nào để ghép.')) + '</p>') +
          '<button type="button" class="tn-row cx-cand' + (picked === 'new_post:' ? ' is-on' : '') + '" data-new-post role="radio" aria-checked="' + (picked === 'new_post:') + '"><span class="tn-row__lb">' + esc(T('Bài mới chỉ có ảnh')) + '<span class="tn-row__sub">' + esc(T('Chờ bổ sung nội dung mô tả')) + '</span></span><span class="cx-radio' + (picked === 'new_post:' ? ' is-on' : '') + '" aria-hidden="true">' + UI.ICON.check(14) + '</span></button>';
      } else if (kind === 'dup') {
        var oldId = d.old && d.old.id, oldKind = d.old && d.old.kind;
        var po = pickedOldEntry(d);
        if (po) { oldId = po.id; oldKind = po.kind; }
        inner = '<p class="cx-ask">' + esc(T('Tin này giống một tin đã có')) + '</p>' + comparison(d, pickedOld) +
          (oldId && oldKind === 'listing' ? '<a class="cx-link" href="' + U3.href('/listings/' + oldId) + '" data-go="/listings/' + esc(oldId) + '">' + esc(T('Xem tin cũ ›')) + '</a>' : '') +
          (po && po.preview && (po.preview.change || []).length ? '<a class="cx-link" data-dupu-open href="' + U3.href('/dupupdate/' + encodeURIComponent(id) + '/' + encodeURIComponent(oldId)) + '" data-go="/dupupdate/' + encodeURIComponent(id) + '/' + encodeURIComponent(oldId) + '">' + esc(T('Chọn trường để cập nhật ›')) + '</a>' : '');
      } else if (d.group === 'bundle') {
        inner = bundleView(d);
      } else if (d.old) {
        var oldDraft = d.old.status === 'draft' || d.old.status === 'pending_info';
        inner = '<p class="cx-ask">' + esc(oldDraft ? T('Căn nháp này giống một nháp khác') : T('Căn nháp này giống một căn đã có')) + '</p>' +
          comparison(d, pickedOld) +
          (oldDraft ? '' : '<a class="cx-link" href="' + U3.href('/listings/' + pickedOldId(d)) + '" data-go="/listings/' + esc(pickedOldId(d)) + '">' + esc(T('Xem căn cũ ›')) + '</a>');
      } else {
        var miss = d.missing || [];
        inner = '<div class="tn-card cx-card"><h3>' + esc(srv(d.title)) + '</h3><p>' + esc(miss.length ? TN('Còn thiếu {n} mục trước khi lưu.', miss.length) : T('Đủ thông tin, mở form để xác nhận.')) + '</p></div>' + photoGrid(d, T('Ảnh của căn')) +
          (miss.length ? '<div class="tn-rows">' + miss.map(function (m) { return UI.row({ icon: 'alert', label: T(m.label || m.field), plain: false }); }).join('') + '</div>' : '');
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
      var box = body.querySelector('[data-cx-text]');
      if (box) box.addEventListener('input', function () { text = box.value; App.refreshChrome(); });
      var newPost = body.querySelector('[data-new-post]');
      if (newPost) newPost.addEventListener('click', function () { picked = 'new_post:'; PF.haptic.select(); body.innerHTML = view(data); bind(); App.refreshChrome(); });
    }

    /* SPLIT70: mot bo lang nghe tren body (khong gan lai moi lan ve lai), xu ly dong loai can / tick / chon tat ca. */
    body.addEventListener('click', function (ev) {
      var t = ev.target && ev.target.closest ? ev.target : null;
      if (!t || !data || data.group !== 'bundle') return;
      var one = t.closest('[data-cx-bundle]'), tick = t.closest('[data-cx-tick]'), all = t.closest('[data-cx-tickall]');
      if (one) { PF.haptic.select(); run('bundle' + one.getAttribute('data-cx-bundle'), {}, '', bundleDone); return; }
      if (tick) {
        var key = tick.getAttribute('data-cx-tick');
        ticks[key] = !ticks[key];
      } else if (all) {
        var keys = bundleKeys(data), every = tickedKeys(data).length === keys.length;
        keys.forEach(function (k) { ticks[k] = !every; });
      } else return;
      PF.haptic.select(); body.innerHTML = view(data); bind(); App.refreshChrome();
    });

    var loaded = false;
    /* Back from the form after the item was settled: it is gone (404/409). That is not an error, go back quietly. */
    function loadItem() {
      return API.canxemItem(kind, id).then(function (d) { loaded = true; return d; }, function (e) {
        if (loaded && alive && e && (e.status === 404 || e.status === 409)) { App.back(); return new Promise(function () {}); }
        throw e;
      });
    }
    loader = UI.load(body, loadItem, function (d) { var html = view(d); return html; }, {
      what: 'mục này', notFound: T('Mục này đã được xử lý hoặc hết hạn rồi ạ.'),
      onData: function () { bind(); App.refreshChrome(); }
    });

    function buttons() {
      if (!data) return {};
      if (kind === 'draft' && data.group === 'bundle') {
        var chosen = data.multi ? tickedKeys(data) : [];
        if (!chosen.length) return {};
        return { main: { text: TN('Đăng {n} căn', chosen.length), loading: busy,
          onClick: function () { run('bundlepick', { keys: chosen }, '', bundleDone); } } };
      }
      if (kind === 'draft' && data.old) {
        var intoDraft = data.old.status === 'draft' || data.old.status === 'pending_info';
        return {
          secondary: { text: T(data.published ? 'Khác căn' : (intoDraft ? 'Giữ riêng' : 'Giữ làm căn mới')), loading: busy,
            onClick: function () { run('keep', {}, '', openListing); } },
          main: { text: T(data.published ? 'Cùng căn' : (intoDraft ? 'Gộp vào nháp kia' : 'Cập nhật căn cũ')), loading: busy,
            onClick: function () {
              run('update', { old_id: pickedOldId(data) }, '', function (res) {
                if (res && res.conflicts) UI.toast(UI.addressText(TN('Có {n} mục khác nhau. __ADDRESS__ chọn Đổi hoặc Giữ cho từng mục nhé.', res.conflicts)));
                openListing(res);
              });
            } }
        };
      }
      if (kind === 'draft') return {
        secondary: { text: T('Xóa nháp'), destructive: true, loading: busy, onClick: function () { ask(T('Xóa bản nháp này? Không thể hoàn tác.'), 'delete', {}, T('Đã xóa nháp ạ.')); } },
        main: { text: T('Mở form xác nhận'), loading: busy, onClick: function () { App.replace(data.form || ('/listings/' + id + '/edit')); } }
      };
      if (kind === 'cap') return {
        secondary: { text: T('Giữ như cũ, không lưu bài mới'), loading: busy, onClick: function () { run('capno', {}, T('Đã giữ như cũ ạ.')); } },
        main: { text: T('Bỏ bài cũ, giữ bài mới'), loading: busy, onClick: function () { run('capyes', {}, T('Đã giữ bài mới ạ.')); } }
      };
      if (kind === 'hold') return {
        secondary: { text: T('Hủy bài này'), destructive: true, loading: busy, onClick: function () { ask(T('Hủy bài này? Bot sẽ bỏ bài đang giữ.'), 'cancel', {}, T('Đã hủy bài ạ.')); } },
        main: { text: T('Ghép thành căn'), loading: busy, disabled: !(data.photo_count > 0),
          onClick: function () { run('merge', {}, '', openListing); } }
      };
      if (kind === 'photohold') return {
        secondary: { text: T('Hủy ảnh'), destructive: true, loading: busy, onClick: function () { ask(T('Hủy các ảnh đang chờ? Không hoàn tác được.'), 'cancel', {}, T('Đã hủy ảnh ạ.')); } },
        main: { text: T('Dán chữ mô tả'), loading: busy, disabled: !String(text).trim(),
          onClick: function () { run('text', { text: text }, '', openListing); } }
      };
      if (kind === 'stray') {
        return {
          main: { text: T('Ghép vào bài'), loading: busy, disabled: !picked,
            onClick: function () { var p = picked.split(':'); if (p[0] === 'new_post') run('new_post', {}, '', openListing); else run('attach', { target_kind: p[0], target_id: p.slice(1).join(':') }, '', openListing); } }
        };
      }
      return {
        secondary: { text: T('Vẫn tạo tin mới'), loading: busy, onClick: function () { ask(T('Giữ tin này làm tin mới, không gộp vào tin cũ?'), 'new', {}, '', openListing); } },
        main: { text: T('Cập nhật căn cũ'), loading: busy, onClick: function () { run('update', { old_id: pickedOldId(data) }, '', openListing); } }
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
})(window);
