/* LISTINGREPORT L5 (11-12/12/2026): báo cáo trang cá nhân /m/ trong mini app môi giới v3.
 *   - lối vào «Hiệu quả trang» trong /settings/kho (window.TrueNestPageReport.entry, gọi từ pages-broker-page.js)
 *   - màn C /settings/kho/report (startapp mrep)
 *   - màn D /settings/kho/report/listings (startapp mrl) và .../listings/cold (startapp mrl_cold)
 * Mẫu Khanh duyệt 11/12: ui/mock-listingreport-2026-12-11/ (m01-m11, m15, m16). Đặc tả: docs/spec/listingreport-2026-12-11.md.
 * Máy chủ chỉ trả số và mã; câu chữ dựng ở đây từ khoá T(...) (bảng EN: webapp/broker_text.py). Câu chưa được duyệt thì ẩn phần đó.
 * Bốn trạng thái qua UI.load: tải (khung xương), rỗng (m15, m16), lỗi mạng (thử lại), 401 (UI.blockError). Màu chỉ qua token. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, T = UI.T || function (x) { return x; },
      TN = UI.TN || function (vi, n, s) { return T(vi, Object.assign({ n: n }, s || {})); },
      API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3;
  var esc = UI.esc;

  /* Hai câu Việt trùng khoá có sẵn trong bảng EN với nghĩa khác («Xem căn» = nút, «{n} lượt» = yêu cầu): màn này dùng bản riêng. */
  var OV = { 'Xem căn': ['Listing views'], '{n} lượt': ['{n} contacts', '{n} contact'] };
  function isEn() { return !!(UI.lang && UI.lang() === 'en'); }
  function T2(vi) { return isEn() && OV[vi] ? OV[vi][0] : T(vi); }
  function TN2(vi, n) { return isEn() && OV[vi] ? (n === 1 && OV[vi][1] ? OV[vi][1] : OV[vi][0]).split('{n}').join(String(n)) : TN(vi, n); }
  /* READYFIX 12/12 (A3): bảng icon chung (ui2.js) chưa có eyeOff; giữ nét Lucide eye-off tại chỗ, cùng khung với UI.ICON. */
  var LOCAL_ICON = { eyeOff: '<path d="M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.8 10.8 0 0 1-1.444 2.49"/><path d="M14.084 14.158a3 3 0 0 1-4.242-4.242"/><path d="M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143"/><path d="m2 2 20 20"/>' };
  function ic(name, size) {
    if (UI.ICON && UI.ICON[name]) return UI.ICON[name](size || 20);
    var s = size || 20;
    return LOCAL_ICON[name] ? '<svg width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + LOCAL_ICON[name] + '</svg>' : '';
  }
  function tileIcon(icon, acc) { try { return UI.tile(icon, acc, 22, 13); } catch (e) { return ''; } }
  function num(n) { return Number(n || 0).toLocaleString(UI.lang && UI.lang() === 'en' ? 'en-US' : 'vi-VN'); }
  function bold(x) { return '<b>' + esc(x) + '</b>'; }
  function gap(inner) { return '<div class="v3-gap">' + inner + '</div>'; }
  function dm(iso) { var m = /^\d{4}-(\d{2})-(\d{2})/.exec(String(iso || '')); return m ? m[2] + '/' + m[1] : ''; }
  function dmy(iso) { var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || '')); return m ? m[3] + '/' + m[2] + '/' + m[1] : ''; }
  function failure(e) { return U3.failure(e, T('Chưa tải được trang. Kiểm tra mạng rồi thử lại.'), ''); }
  function go(path) { return 'href="' + U3.href(path) + '" data-go="' + esc(path) + '"'; }
  function sec(title, right) { return '<div class="lr-sec"><b>' + esc(title) + '</b>' + (right || '') + '</div>'; }
  function more(text, link) { return link ? '<a class="lr-more" ' + go(link) + '>' + esc(text) + ic('chevron', 16) + '</a>' : '<span class="lr-more is-quiet">' + esc(text) + '</span>'; }

  var SRC = { facebook: ['Facebook', '--acc-blue'], zalo: ['Zalo', '--brand-zalo'], google: ['Google', '--acc-orange'], telegram: ['Telegram', '--brand-tg'],
              whatsapp: ['WhatsApp', '--brand-wa'], direct: ['Mở trực tiếp', '--b-primary', 1], m: ['Mở trực tiếp', '--b-primary', 1], unknown: ['Không rõ', '--b-ink-3', 1] };
  function srcName(s) { var x = SRC[s]; return x ? (x[2] ? T(x[0]) : x[0]) : String(s || ''); }
  function srcColor(s) { return (SRC[s] || [0, '--b-ink-3'])[1]; }
  var CH = { zalo: ['Zalo', '--brand-zalo'], phone: ['Gọi', '--brand-call', 1], telegram: ['Telegram', '--brand-tg'], whatsapp: ['WhatsApp', '--brand-wa'] };
  var TILES = [['globe', 'blue', 'Mở trang', 'page_opens'], ['users', 'orange', 'Khách xem', 'visitors'], ['eye', 'purple', 'Xem căn', 'listing_views'],
               ['phone', 'teal', 'Liên hệ', 'contacts'], ['calendar', 'green', 'Lịch xem', 'viewings'], ['check', 'red', 'Chốt thuê', 'deals']];
  var ACTS = [['map', 'Mở bản đồ', 'map'], ['sliders', 'Lọc hoặc tìm căn', 'filter'], ['swap', 'So sánh căn', 'compare'], ['heart', 'Lưu căn', 'save'], ['share', 'Chia sẻ trang', 'share']];
  var FIELDS = { price_vnd: 'Giá thuê', primary_phone: 'Số điện thoại', district: 'Quận/khu vực', photos: 'Ảnh', bedrooms: 'Phòng ngủ', bathrooms: 'Phòng tắm',
                 property_type: 'Loại hình', furnishing: 'Nội thất', available_from: 'Ngày trống', min_lease_months: 'Thời hạn thuê tối thiểu',
                 deposit_months: 'Tiền cọc', pet_policy: 'Chính sách thú cưng' };
  var LOCK_TEXT = 'Xem khách đến từ đâu, căn nào được xem nhiều và lượt khách bấm gọi hoặc mở Zalo, Telegram, WhatsApp từ trang của __ADDRESS__.';

  /* ---- 402: trang chưa mở được (gói hết hạn) dùng đúng khối của /settings/kho ---- */
  function pairOf(copy, code, fallback) {
    var p = copy && copy[code]; return p ? p[UI.lang && UI.lang() === 'en' ? 1 : 0] : fallback;
  }
  function blockedHtml(d) {
    var en = UI.lang && UI.lang() === 'en', copy = d.copy || {};
    var text = (en ? d.text_en : d.text_vi) || d.text_vi || '';
    return UI.msg('lock', pairOf(copy, 'C1', T('Trang Môi giới cá nhân của tôi')), esc(text),
      '<button type="button" class="tn-btn" data-go="/profile/upgrade">' + esc(pairOf(copy, 'C38', T('Xem gói Premium'))) + '</button>', 'info');
  }
  /* 402 {error:no_page}: trang chưa tạo (mở thẳng bằng startapp) -> GET /api/broker-page tạo trang rồi tải lại một lần. */
  function guarded(fn) {
    return fn().then(null, function (e) {
      if (e && e.status === 402) {
        var d = e.data || {};
        if (d.error === 'no_page' && !d.text_vi) {
          return API.brokerPage().then(fn, function (e2) {
            if (e2 && e2.status === 402) return { blocked: e2.data || {} };
            throw e2;
          });
        }
        return { blocked: d };
      }
      throw e;
    });
  }

  /* ---- khối dùng chung ---- */
  function tilesHtml(tiles, lock, hideVisitors) {
    var cells = TILES.filter(function (t) { return !(hideVisitors && t[3] === 'visitors'); }).map(function (t) {
      var v = tiles[t[3]], hidden = v === null || v === undefined;
      return '<div' + (hidden ? ' class="lk"' : '') + '><span class="h">' + tileIcon(t[0], t[1]) + '<span>' + esc(T2(t[2])) + '</span></span><b>' + (hidden ? '88' : esc(num(v))) + '</b></div>';
    });
    return '<div class="lr-oa' + (lock ? ' lr-lock' : '') + '">' + cells.join('') + '</div>';
  }
  function lockCard() {
    return '<a class="lr-card lr-go" ' + go('/profile/upgrade') + '><div class="lr-tip">' + ic('lock', 18) + '<span>' + esc(UI.addressText(LOCK_TEXT)) + '</span></div>' +
      '<div class="lr-foot"><span>' + esc(T('Xem gói Premium')) + '</span>' + ic('chevron', 16) + '</div></a>';
  }
  function tipParts(t) {
    var s = srcName(t.src);
    if (t.kind === 'best_src') {
      var zf = t.src === 'zalo' || t.src === 'facebook', slots = { src: bold(s), x: t.contacts, n: t.views, srcp: esc(s) };
      return ['target', zf ? UI.addressText('Khách từ {src} liên hệ nhiều nhất: {x} trên {n} lượt mở trang. Dán link trang vào các nhóm {srcp} __ADDRESS__ hay đăng.', slots)
                           : T('Khách từ {src} liên hệ nhiều nhất: {x} trên {n} lượt mở trang. Chia sẻ trang qua {srcp} nhiều hơn.', slots), null];
    }
    if (t.kind === 'src_low_contact') {
      return ['alert', T('{src} mang nhiều lượt mở nhất ({n}) nhưng chỉ {k} liên hệ. Bài {srcp} nên ghi giá và khu vực cụ thể.', { src: bold(s), n: t.opens, k: t.contacts, srcp: esc(s) }), null];
    }
    if (t.kind === 'cold') {
      return ['clock', TN('{n} căn không ai mở 14 ngày qua. Đổi ảnh bìa hoặc cập nhật giá.', t.n, { n: bold(t.n) }), '/settings/kho/report/listings/cold'];
    }
    return null;
  }
  function tipHtml(t) {
    var p = tipParts(t); if (!p) return '';
    var inner = ic(p[0], 18) + '<span>' + p[1] + '</span>';
    return p[2] ? '<a class="lr-tip lr-tipa" ' + go(p[2]) + '>' + inner + ic('chevron', 16) + '</a>' : '<div class="lr-tip">' + inner + '</div>';
  }
  function thumb(photo) {
    if (photo) return '<img class="lr-th" src="' + esc(photo) + '" alt="" loading="lazy">';
    try { return UI.tile('home', 'blue', 40, 20); } catch (e) { return ''; }
  }

  /* ================================================================ lối vào trong /settings/kho */
  var entryCache = null;
  function entryHtml(d) {
    if (d.blocked) return '';
    var t = d.tiles || {};
    if (d.locked) {
      return sec(T('Hiệu quả trang'), '<span class="lr-pchip">' + ic('crown', 13) + 'Premium</span>') + tilesHtml(t, true, false) + lockCard();
    }
    var h = sec(T('Hiệu quả trang'), more(T('30 ngày qua'))) + '<div class="lr-oa">' + TILES.slice(0, 3).map(function (x) {
      return '<div><span class="h">' + tileIcon(x[0], x[1]) + '<span>' + esc(T2(x[2])) + '</span></span><b>' + esc(num(t[x[3]])) + '</b></div>';
    }).join('') + '</div>';
    var first = (d.tips || []).map(tipHtml).filter(Boolean)[0] || '';
    return h + '<a class="lr-card lr-go" ' + go('/settings/kho/report') + '>' + first +
      '<div class="lr-foot"><span>' + esc(T('Xem báo cáo trang')) + '</span>' + ic('chevron', 16) + '</div></a>';
  }
  function entry(el) {
    if (!el) return;
    if (entryCache && Date.now() - entryCache.t < 30000) { el.innerHTML = entryCache.html; return; }
    UI.load(el, function () { return guarded(function () { return API.pageReport('30d'); }); }, function (d) {
      var html = entryHtml(d); entryCache = { t: Date.now(), html: html }; return html;
    }, { what: T('trang'), skeleton: UI.skWrap(UI.skRows(2, 'tile')), errorHtml: failure });
  }

  /* ================================================================ màn C */
  function segBar(attr, items, cur) {
    return '<div class="v3-seg" role="tablist">' + items.map(function (it) {
      return '<button type="button" role="tab" ' + attr + '="' + esc(it[0]) + '" aria-selected="' + (it[0] === cur) + '">' + esc(it[1]) + '</button>';
    }).join('') + '</div>';
  }
  function unit(vi, n) { return TN(vi, n, { n: '' }).trim(); }
  function sourcesHtml(d) {
    var list = d.sources || [], max = Math.max.apply(null, list.map(function (s) { return s.opens; }).concat([1]));
    return '<div class="lr-card lr-src">' + list.map(function (s) {
      return '<div class="lr-srow"><span class="l"><i class="lr-dot" style="background:var(' + srcColor(s.src) + ')"></i>' + esc(srcName(s.src)) + '</span><span class="v">' +
        '<b>' + esc(num(s.opens)) + '</b> ' + esc(unit('{n} mở', s.opens)) + ' · ' +
        (s.contacts ? '<b>' + esc(num(s.contacts)) + '</b> ' + esc(unit('{n} liên hệ', s.contacts)) : esc(T('chưa liên hệ'))) +
        '</span><span class="lr-bar"><i style="width:' + Math.round(s.opens * 100 / max) + '%;background:var(' + srcColor(s.src) + ')"></i></span></div>';
    }).join('') + '</div>';
  }
  function topHtml(d) {
    return '<div class="lr-cl">' + d.top_listings.map(function (l) {
      return '<a ' + go('/listings/' + l.id + '/report') + '>' + thumb(l.photo) + '<span class="b"><b>' + esc(l.title) + '</b><small>' + esc(TN('{n} lượt xem', l.views)) + ' · ' +
        esc(l.contacts ? TN('{n} liên hệ', l.contacts) : T('chưa liên hệ')) + '</small></span>' + ic('chevron', 16) + '</a>';
    }).join('') + '</div>';
  }
  function donutHtml(d) {
    var list = (d.by_channel || []).filter(function (c) { return c.n > 0 && CH[c.channel]; }), tot = list.reduce(function (a, c) { return a + c.n; }, 0);
    if (!tot) return '';
    var R = 46, C = 2 * Math.PI * R, off = 0, segs = '';
    list.forEach(function (c) {
      var len = Math.max(C * c.n / tot - (list.length > 1 ? 3 : 0), 0.5), col = CH[c.channel][1];
      segs += '<circle r="46" cx="60" cy="60" fill="none" stroke="var(' + col + ')" stroke-width="16" stroke-dasharray="' + len.toFixed(1) + ' ' + (C - len).toFixed(1) + '" stroke-dashoffset="' + (-off).toFixed(1) + '"></circle>';
      off += C * c.n / tot;
    });
    return '<div class="lr-card lr-chk"><div class="lr-dn"><svg class="lr-donut" viewBox="0 0 120 120" role="img" aria-label="' + esc(T('Liên hệ theo kênh')) + '"><g transform="rotate(-90 60 60)">' + segs + '</g>' +
      '<text x="60" y="58" text-anchor="middle" class="n">' + esc(num(tot)) + '</text><text x="60" y="76" text-anchor="middle" class="u">' + esc(T('lượt')) + '</text></svg><div class="lg">' +
      list.map(function (c) { var m = CH[c.channel]; return '<div data-ch="' + c.channel + '"><i class="lr-dot" style="background:var(' + m[1] + ')"></i><span>' + esc(m[2] ? T(m[0]) : m[0]) + '</span><b>' + esc(num(c.n)) + '</b></div>'; }).join('') +
      '</div></div></div>';
  }
  function actionsHtml(d) {
    var a = d.actions || {}, rows = ACTS.filter(function (x) { return a[x[2]] > 0; });   /* «Chia sẻ trang»: chỉ hiện khi đã có lượt (nút chia sẻ /m/ đã lên) */
    if (!rows.length) return '';
    var max = Math.max.apply(null, rows.map(function (x) { return a[x[2]]; }));
    return sec(T('Khách làm gì trên trang')) + '<div class="lr-card lr-chk lr-acts">' + rows.map(function (x) {
      return '<div class="lr-ck" data-act-kind="' + x[2] + '"><span class="l">' + ic(x[0], 18) + esc(T(x[1])) + '</span><span class="lr-bar"><i style="width:' + Math.round(a[x[2]] * 100 / max) + '%"></i></span><b>' + esc(num(a[x[2]])) + '</b></div>';
    }).join('') + '</div>';
  }
  function dailyHtml(d, hideVisitors) {
    var days = d.daily || []; if (!days.length) return '';
    var max = Math.max.apply(null, days.map(function (x) { return x.opens; }).concat([1])), t = d.tiles || {};
    var sum = '<span><b>' + esc(num(t.page_opens)) + '</b>' + esc(T('lượt mở')) + '</span>' + (hideVisitors || t.visitors === null ? '' : '<span><b>' + esc(num(t.visitors)) + '</b>' + esc(T('khách')) + '</span>') +
      '<span><b>' + esc(num(t.contacts)) + '</b>' + esc(T('liên hệ')) + '</span>';
    var mid = days[Math.floor(days.length / 2)];
    return sec(T('Lượt mở theo ngày')) + '<div class="lr-card lr-chart"><div class="sum">' + sum + '</div><div class="bars">' + days.map(function (x) {
      return '<i' + (x.opens ? '' : ' class="z"') + ' style="height:' + Math.round(x.opens * 100 / max) + '%"></i>';
    }).join('') + '</div><div class="ax"><span>' + esc(dm(days[0].day)) + '</span><span>' + esc(dm(mid.day)) + '</span><span>' + esc(T('hôm nay')) + '</span></div></div>';
  }
  function sinceNote(d) {
    var ds = (d.data_since || {}).page_opens;
    return ds && d.first_day && ds > d.first_day ? '<p class="lr-note" data-since>' + esc(T('Số liệu nguồn và lượt mở trang có từ {date}. Trước ngày đó chỉ có lượt xem từng căn.', { date: dmy(ds) })) + '</p>' : '';
  }
  function reportHtml(d, range) {
    if (d.blocked) return blockedHtml(d.blocked);
    var t = d.tiles || {}, lock = !!d.locked, hideV = range === 'all' && d.visitors_note === 'code_30d';   /* Q1: «Tất cả» chỉ có mã 30 ngày -> ẩn ô Khách xem */
    var head = '<p class="v3-sub lr-subhead">' + esc('/m/' + d.slug + ' · ' + TN('{n} căn đang hiện', d.shown)) + '</p>' +
      segBar('data-rng', [['7d', T('7 ngày')], ['30d', T('30 ngày')], ['all', T('Tất cả')]], range) + '<div class="lr-sp"></div>';
    var h = head + tilesHtml(t, lock, hideV);
    if (lock) return h + '<div class="lr-sp"></div>' + lockCard();
    if (!t.page_opens && !t.listing_views) {   /* m15 */
      return h + '<div class="lr-card lr-sp lr-emptycard"><div class="lr-empty"><b>' + esc(T('Trang chưa có lượt mở nào')) + '</b>' +
        esc(T('Chia sẻ link trang lên Zalo, Facebook để khách tìm tới. Số liệu hiện ở đây khi có khách mở trang.')) + '</div>' +
        '<button type="button" class="lr-foot" data-act="copy"><span>' + esc(T('Chép link trang')) + '</span>' + ic('chevron', 16) + '</button></div>' + sinceNote(d);
    }
    var tips = (d.tips || []).map(tipHtml).filter(Boolean);
    if (tips.length) h += sec(UI.addressText('Gợi ý cho __ADDRESS__')) + '<div class="lr-card lr-tips">' + tips.join('') + '</div>';
    if ((d.sources || []).length) h += sec(T('Khách đến từ đâu'), more(TN('{n} lượt mở', t.page_opens))) + sourcesHtml(d);
    if ((d.top_listings || []).length) h += sec(T('Căn được xem nhiều nhất'), more(TN('Tất cả {n} căn', d.shown), '/settings/kho/report/listings')) + topHtml(d);
    var donut = donutHtml(d);
    if (donut) {
      var cc = d.contact_clients, right = TN2('{n} lượt', t.contacts) + (cc === null || cc === undefined ? '' : ' · ' + TN('{n} khách', cc));   /* contact_clients null: chỉ «{N} lượt» */
      h += sec(T('Liên hệ theo kênh'), more(right)) + donut;
    }
    h += actionsHtml(d) + dailyHtml(d, hideV);
    return h + '<p class="lr-note">' + esc(UI.addressText('Một khách mở trang nhiều lần trong 30 phút tính một lượt. Lượt __ADDRESS__ tự mở và bot xem trước link không tính. «Xem căn» gồm cả căn mở từ trang này, không gồm link gửi riêng cho khách.')) + '</p>' + sinceNote(d);
  }
  App.route('/settings/kho/report', T('Hiệu quả trang cá nhân'), function (ctx) {
    ctx.el.innerHTML = U3.page(T('Hiệu quả trang cá nhân'), '<div data-body></div>');
    var body = ctx.el.querySelector('[data-body]'), range = '30d', shown = '30d', last = null, loader;
    loader = UI.load(body, function () {
      var asked = range;
      return guarded(function () { return API.pageReport(asked); }).then(function (d) { shown = asked; return d; });   /* REPORTTAB: nhớ tab đã tải được */
    }, function (d) { last = d; return reportHtml(d, shown); }, {
      what: T('trang'), skeleton: UI.skWrap(UI.skRows(3, 'tile') + gap(UI.skRows(4, 'tile'))), errorHtml: failure
    });
    body.addEventListener('click', function (e) {
      var r = e.target.closest('[data-rng]');
      if (r) {
        var v = r.getAttribute('data-rng'); if (v === range) return;
        PF.haptic.select(); range = v; body.classList.add('lr-busy');
        loader.reloadQuietly().then(null, function () {}).then(function () { body.classList.remove('lr-busy'); range = shown; });   /* REPORTTAB: lỗi thì chạm lại được */
        return;
      }
      if (e.target.closest('[data-act="copy"]') && last && last.slug) {
        PF.haptic.tap();
        PF.copyText(PF.absUrl ? PF.absUrl('/m/' + last.slug) : '/m/' + last.slug).then(function (ok) {
          if (ok) { PF.haptic.success(); UI.toast(T('Đã chép link trang.')); }
          else { PF.haptic.error(); UI.toast(isEn() ? 'Could not copy. Open the page and copy the link by hand.' : 'Không chép được, mở trang rồi chép tay link giúp em nhé.'); }   /* READYFIX 12/12 (A2): câu có sẵn của nút chép link ở pages-broker-page.js */
        });
      }
    });
    return { buttons: function () { return {}; } };
  });

  /* ================================================================ màn D */
  function reasonHtml(r) {
    if (!r) return '';
    var m = null;
    if (r.kind === 'price') m = ['circleDollar', T('Giá cao hơn thị trường {p}%', { p: r.pct })];
    else if (r.kind === 'photos') m = ['camera', TN('Mới có {n} ảnh', r.count)];
    else if (r.kind === 'send') m = ['send', TN('Chưa gửi khách nào · {n} khách hợp', r.n)];
    else if (r.kind === 'missing') m = ['clipboard', T('Thiếu {fields}', { fields: (r.labels && r.labels.length ? r.labels.map(function (x) { var t = T(x); return t.charAt(0).toLowerCase() + t.slice(1); }) : (r.fields || []).map(function (f) { return FIELDS[f] ? T(FIELDS[f]) : f; })).join(', ') })];
    else if (r.kind === 'hidden') m = ['eyeOff', T('Đang ẩn khỏi trang')];
    else if (r.kind === 'seen_not_tapped') m = ['eye', TN('Hiện {n} lần, chưa ai bấm', r.seen)];
    else if (r.kind === 'stale' && r.days) m = ['clock', TN('Xác nhận còn trống {n} ngày trước', r.days)];   /* m11; thiếu days thì ẩn, không bịa số */
    return m ? '<span class="why" data-why="' + esc(r.kind) + '">' + ic(m[0], 14) + esc(m[1]) + '</span>' : '';
  }
  function rowsHtml(rows, cold) {
    return '<div class="lr-cl' + (cold ? ' lr-cold' : '') + '">' + rows.map(function (r) {
      var sub;
      if (cold) sub = TN('Chưa ai xem {n} ngày', r.days || 14);
      else if (!r.views) sub = T('Chưa ai xem');
      else sub = TN('{n} xem', r.views) + ' · ' + TN('{n} liên hệ', r.contacts) + (r.viewings ? ' · ' + TN('{n} lịch xem', r.viewings) : '');
      return '<a ' + go('/listings/' + r.id + '/report') + '>' + thumb(r.photo) + '<span class="b"><b>' + esc(r.title) + '</b><small>' + esc(sub) + '</small>' + (cold ? reasonHtml(r.reason) : '') + '</span>' +
        (r.won ? '<span class="r"><span class="lr-st won">' + esc(T('Đã chốt')) + '</span></span>' : '') + ic('chevron', 16) + '</a>';
    }).join('') + '</div>';
  }
  function listingsRoute(path, startSort) {
    App.route(path, T('Hiệu quả từng căn'), function (ctx) {
      ctx.el.innerHTML = U3.page(T('Hiệu quả từng căn'), '<div data-body></div>');
      var body = ctx.el.querySelector('[data-body]'), sort = startSort, shownSort = startSort, total = null, loader;
      function load() {
        var asked = sort;
        return API.pageReportListings('30d', asked).then(function (d) { shownSort = asked; return d; }, function (e) {
          if (e && e.status === 403) return { free: true };
          if (e && e.status === 402) {
            var d = e.data || {};
            if (d.error === 'no_page' && !d.text_vi) return API.brokerPage().then(load, function (e2) { if (e2 && e2.status === 402) return { blocked: e2.data || {} }; throw e2; });
            return { blocked: d };
          }
          throw e;
        });
      }
      function render(d) {
        if (d.blocked) return blockedHtml(d.blocked);
        if (d.free) return UI.msg('lock', T('Hiệu quả từng căn'), esc(UI.addressText(LOCK_TEXT)), '<button type="button" class="tn-btn" data-go="/profile/upgrade">' + esc(T('Xem gói Premium')) + '</button>', 'info');
        var cold = d.sort === 'cold'; if (!cold) total = d.total;
        var sub = cold ? TN('{n} căn không ai mở 14 ngày qua', d.total) : (total === null ? '' : TN('{n} căn trên trang', total) + ' · ' + T('30 ngày qua'));
        var h = (sub ? '<p class="v3-sub lr-subhead">' + esc(sub) + '</p>' : '') + segBar('data-sort', [['views', T('Lượt xem')], ['contacts', T('Liên hệ')], ['cold', T('Chưa ai xem')]], d.sort) + '<div class="lr-sp"></div>';
        if (!d.rows.length) {   /* rỗng lọc Lượt xem / Liên hệ: chưa có câu duyệt -> ẩn */
          return h + (cold ? '<div class="lr-card"><div class="lr-empty"><b>' + esc(T('Căn nào cũng có khách xem')) + '</b>' + esc(T('Mọi căn đang hiện trên trang đều đã có ít nhất một lượt xem.')) + '</div></div>' : '');
        }
        return h + rowsHtml(d.rows, cold) + '<p class="lr-note">' + esc(cold ? T('Mỗi căn ghi một lý do có thể làm khách không mở. Chạm để xem đủ gợi ý và sửa ngay.')
          : T('Chạm một căn để mở báo cáo của căn đó. Lượt xem gồm cả lượt mở từ trang cá nhân và từ link gửi khách.')) + '</p>';
      }
      loader = UI.load(body, load, render, { what: T('căn'), skeleton: UI.skWrap(UI.skRows(5, 'tile')), errorHtml: failure });
      body.addEventListener('click', function (e) {
        var b = e.target.closest('[data-sort]'); if (!b) return;
        var v = b.getAttribute('data-sort'); if (v === sort) return;
        PF.haptic.select(); sort = v; body.classList.add('lr-busy');
        loader.reloadQuietly().then(null, function () {}).then(function () { body.classList.remove('lr-busy'); sort = shownSort; });   /* REPORTTAB */
      });
      return { buttons: function () { return {}; } };
    });
  }
  listingsRoute('/settings/kho/report/listings', 'views');
  listingsRoute('/settings/kho/report/listings/cold', 'cold');

  window.TrueNestPageReport = { entry: entry };
})();
