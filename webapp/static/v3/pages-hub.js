/* TrueNest v3 nhom N1: trang chinh (/), chao mung (/welcome), Dashboard phuong an A (/dashboard).
 * HUBSLIM 10/12 (Khanh duyet): dai thuong hieu dat set o dau trang, Hom nay toi da 3 o (moi o = MOT LOAI viec) + Xem tat ca,
 * Khach can can 2 khach (cham ca dong -> Can hop), man moi /today «Viec hom nay» liet ke du moi viec.
 * Du lieu va luat nghiep vu giu nguyen v2:
 * nam dong dieu huong, hop chao mung khi chua dang ky (data-open-bot). Dung qua TrueNestAPI; khong goi mang truc tiep.
 * Dang ky truoc cac trang v2 de route v3 thang route cung ten. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, esc = UI.esc, T = UI.T;
  var TIER = { free: 'Miễn phí', premium: 'Premium' };
  var TODAY_ICONS = { viewing: 'calendar', pending_viewings: 'calendar', stale: 'clock', fresh_soon: 'clock', followup: 'users', missing_info: 'alert', canxem: 'clipboard', xbroker: 'link' };

  /* BROKER-EN: en "Mon, 8 Dec" (Khanh 08/12) tu enDay; vi giu "T2, 08/12". Gio 05:00 UTC = 12:00 VN nen khong lech ngay. */
  function compactDay(iso) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || ''));
    if (UI.lang() === 'en') return m ? UI.enDay(Date.UTC(+m[1], +m[2] - 1, +m[3], 5) / 1000) : '';
    return UI.fmtDay(iso).replace(/^Chủ nhật/, 'CN').replace(/^Thứ Hai/, 'T2').replace(/^Thứ Ba/, 'T3')
      .replace(/^Thứ Tư/, 'T4').replace(/^Thứ Năm/, 'T5').replace(/^Thứ Sáu/, 'T6').replace(/^Thứ Bảy/, 'T7');
  }
  /* BROKER-EN: tom tat nhu cau khach la du lieu ghep (3PN, tr, hoac, khoang) -> dinh dang rieng o en, khong qua bang EN. */
  function reqEn(text) {
    var s = String(text == null ? '' : text);
    if (UI.lang() !== 'en') return s;
    return UI.reqType(UI.bed(s)).replace(/(\d+(?:[.,]\d+)?)\s?tr\b/g, function (m, n) { return n.replace(',', '.') + 'M'; })
      .replace(/\bhoặc\b/g, 'or').replace(/\bkhoảng\s+/g, '~');
  }
  /* Chu may chu: vi giu truong chu cu; en co *_tpl thi ve T(tpl, args), khong thi chu cu (xu ly rieng buoi xem / khach theo doi). */
  function itemText(item, which) {
    var tpl = item[which + '_tpl'], plain = item[which] || '';
    if (UI.lang() !== 'en') return plain;
    if (tpl) return UI.addressText(T(tpl, item.args || {}));
    if (which === 'sub' && item.kind === 'viewing' && typeof item.sub_base === 'string')
      return [item.sub_base, item.state === 'past' ? T('Đã qua giờ hẹn') : ''].filter(Boolean).join(' · ');
    if (which === 'sub' && item.kind === 'followup') return reqEn(plain);
    return plain;
  }
  function num(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  /* Viec cua khach dang cho can da co trong nhom Khach can can: khong lap lai o Hom nay. */
  function visibleToday(d) {
    var open = {};
    (d.open_clients || []).forEach(function (c) { open[String(c.id)] = true; });
    return (d.today_items || []).filter(function (item) {
      if (item.kind === 'viewing') return true;   /* QA1: buoi xem hom nay khong bi nhom Khach can can nuot (khong phai viec lap) */
      var match = /^\/clients\/([^/?]+)/.exec(String(item.target || ''));
      return !(match && open[decodeURIComponent(match[1])]);
    });
  }

  /* ---------- khung xuong ---------- */
  function hubSkeleton() {
    return { today: UI.skWrap(UI.skCard(70)), nav: UI.sec(T('Quản lý')) + UI.skWrap(UI.skRows(5, 'tile')) };
  }

  /* ---------- trang chinh ---------- */
  /* QA1 C-b: dong Hom nay loai buoi xem mo thang /viewings/<id> neu id co trong du lieu /api/today (item.id hoac d.viewings khop khach + gio); khong thi giu dich cu. */
  function viewingTarget(item, d) {
    if (item.kind !== 'viewing') return '';
    var id = item.id || item.viewing_id;
    if (!id) {
      var m = /^\/clients\/([^/?]+)/.exec(String(item.target || '')), cid = m ? decodeURIComponent(m[1]) : '', hit = null;
      (d.viewings || []).forEach(function (v) {
        if (!hit && v.id && String(v.client_id || '') === cid && cid && (!item.time || v.time === item.time)) hit = v;
      });
      id = hit && hit.id;
    }
    return id ? '/viewings/' + encodeURIComponent(id) : '';
  }
  function todayRow(item, d) {
    var time = item.kind === 'viewing' && item.time ? item.time : '';
    var lead = time ? '<span class="v3-trow__tm v3-num">' + esc(time) + '</span>'
      : '<span class="v3-trow__ic" aria-hidden="true">' + UI.ICON[TODAY_ICONS[item.kind] || 'calendar'](20) + '</span>';
    var to = viewingTarget(item, d || {}) || item.target || '/dashboard';
    return '<a class="v3-trow" href="' + U3.href(to) + '" data-go="' + esc(to) + '">' + lead +
      '<span class="v3-trow__b"><b>' + esc(itemText(item, 'label')) + '</b>' + (itemText(item, 'sub') ? '<span class="v3-mono">' + esc(itemText(item, 'sub')) + '</span>' : '') + '</span>' +
      '<span class="v3-chev">' + UI.ICON.chevron(16) + '</span></a>';
  }
  function todayBlock(d) {
    var list = visibleToday(d);
    if (!list.length) {
      if (!num((d.counts || {}).listings)) {
        return UI.emptyState('building', T('Hôm nay chưa có việc cần xử lý.'), T('Thêm căn đầu tiên để bắt đầu quản lý danh mục cho thuê.'),
          '<a class="tn-btn" href="' + U3.href('/listings/new') + '" data-go="/listings/new">' + esc(T('Thêm căn đầu tiên')) + '</a>');
      }
      return '<div class="v3-today v3-today--quiet">' + UI.note('calendar', T('Hôm nay chưa có việc cần xử lý.')) + '</div>';
    }
    return '<div class="v3-today"><div class="v3-today__top"><span class="v3-today__n v3-num">' + list.length + '</span>' +
      '<span class="v3-today__l">' + esc(T('việc cần xử lý hôm nay')) + (list.length > 3 ? '<small>' + U3.secLink('/today', T('Xem tất cả')) + '</small>' : '') + '</span></div>' +
      list.slice(0, 3).map(function (item) { return todayRow(item, d); }).join('') + '</div>'; // display-only
  }
  /* DEBTGATE: dong "Phi can thanh toan" chi hien khi may chu tra fee_due (co khoan qua 7 ngay); chạm = /pay (1 chạm). */
  function dueRow(d) {
    var f = d && d.fee_due;
    if (!f || !num(f.count)) return '';
    return '<a class="v3-due" href="' + U3.href('/pay') + '" data-go="/pay"><span class="v3-due__ic" aria-hidden="true">' + '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/></svg>' + '</span>' +
      '<span class="v3-due__l">' + esc(T('Phí cần thanh toán')) + '<small>' + esc(T('{n} khoản quá hạn', { n: num(f.count) })) + '</small></span>' +
      '<span class="v3-due__v">' + esc(String(Math.round(Number(f.total_vnd) || 0)).replace(/\B(?=(\d{3})+(?!\d))/g, '.') + ' ₫') + '</span><span class="v3-due__c" aria-hidden="true">' + UI.ICON.chevron(16) + '</span></a>';
  }
  function consentRow(terms) {
    if (!terms || terms.consent_state !== 'grace' || !terms.grace_until) return '';
    var date = UI.fmtDate ? UI.fmtDate(terms.grace_until) : '';
    var label = UI.T ? UI.T('Đồng ý điều khoản trước {date}', { date: date }) : 'Đồng ý điều khoản trước ' + date;
    return '<a class="v3-trow" href="' + U3.href('/terms') + '" data-go="/terms"><span class="v3-trow__b"><b>' + esc(label) + '</b></span><span class="v3-chev">' + UI.ICON.chevron(16) + '</span></a>';
  }
  function navItems(d, p, khoPairs) {
    var c = d.counts || {}, positive = function (v) { return num(v) > 0 ? String(num(v)) : ''; };
    /* Khanh quyet 23/11: dong Cham cap kho cho admin, di thang /admin/khoreview (2 cham); loi lay so thi chi an so. */
    var adminRow = p && p.is_admin ? [{ to: '/admin/khoreview', icon: 'grid', label: T('Chấm cặp danh mục'), val: khoPairs != null && num(khoPairs) > 0 ? String(num(khoPairs)) : '', admin: true }] : [];
    return adminRow.concat([
      { to: '/viewings', icon: 'calendar', label: T('Lịch xem'), val: num(c.viewings_pending) > 0 ? T('{n} chờ chốt', { n: num(c.viewings_pending) }) : '' },
      { to: '/dashboard', icon: 'chart', label: 'Dashboard' },
      { to: '/market', icon: 'gauge', label: T('Bản tin thị trường') },
      { to: '/listings', icon: 'building', label: T('Quản lý căn'), val: positive(c.listings) },
      { to: '/clients', icon: 'users', label: T('Quản lý khách'), val: positive(c.clients) },
      { to: '/profile', icon: 'user', label: T('Hồ sơ'), val: p && p.tier ? (TIER[p.tier] ? T(TIER[p.tier]) : p.tier) : '' },
      { to: '/settings', icon: 'settingsHub', label: T('Cài đặt') }
    ]);
  }
  function navRows(d, p, khoPairs) { return UI.rows(navItems(d, p, khoPairs).map(U3.navRow)); }
  window.TrueNestV3Nav = { items: navItems, todayBlock: todayBlock };

  /* ---------- HUBSLIM 10/12: dai thuong hieu + o viec + Viec hom nay ---------- */
  var KIND_ORDER = ['canxem', 'pending_viewings', 'viewing', 'stale', 'fresh_soon', 'missing_info', 'followup', 'xbroker'];
  var TILE = {
    canxem: { ic: 'clipboard', acc: 'purple', lab: 'Tin chờ xem', sub: 'bot đang giữ' },
    pending_viewings: { ic: 'calendar', acc: 'orange', lab: 'Chờ chốt', sub: 'yêu cầu' },
    viewing: { ic: 'clock', acc: 'blue' },
    stale: { ic: 'refresh', acc: 'teal', lab: 'Cần làm mới', sub: 'căn' },
    fresh_soon: { ic: 'clock', acc: 'orange', fresh: true },
    missing_info: { ic: 'alert', acc: 'red', lab: 'Thiếu tin', sub: 'căn', wide: 'Bổ sung để căn được đăng' },
    xbroker: { ic: 'link', acc: 'green', lab: 'Đang tìm căn', sub: 'yêu cầu' },
    followup: { ic: 'users', acc: 'blue' }
  };
  var TILE_MAX = 3;
  function byKind(a, b) { return KIND_ORDER.indexOf(a.kind) - KIND_ORDER.indexOf(b.kind); }
  /* Moi LOAI viec mot muc: today_kinds cua may chu (may chu cu: today_items, bo trung loai); bo viec cua khach da nam trong Khach can can. */
  function kindsOf(d) {
    var list = d.today_kinds || d.today_items || [], seen = {};
    return visibleToday({ today_items: list, open_clients: d.open_clients }).filter(function (item) {
      if (seen[item.kind]) return false;
      seen[item.kind] = true; return true;
    }).sort(byKind);
  }
  function allRowsOf(d) {
    return visibleToday({ today_items: d.today_all || d.today_items || [], open_clients: d.open_clients }).sort(byKind);
  }
  function itemTarget(item, d) { return viewingTarget(item, d || {}) || item.target || '/today'; }
  function listingOf(item) { return reqEn(item.listing_title || String(itemText(item, 'sub')).replace(/^\d{2}:\d{2}( · )?/, '')); }   /* 2PN -> 2 beds o en, nhu dong khach */
  function countOf(item) { return num(item.count || (item.args || {}).n); }
  function tileInfo(item) {
    var k = TILE[item.kind] || {}, v, lab, sub, wide;
    if (item.kind === 'viewing') { v = item.time || ''; lab = itemText(item, 'label'); sub = listingOf(item); wide = sub; }
    else if (item.kind === 'followup') { v = String(num(item.days)); lab = itemText(item, 'label'); sub = itemText(item, 'sub'); wide = sub; }
    else if (k.fresh) { v = String(countOf(item)); lab = String(itemText(item, 'label')).replace(/^\s*\d+\s*/, ''); sub = ''; wide = ''; }   /* chữ do máy chủ gửi (fresh.fall), bỏ số đầu vì số đã là ô lớn */
    else { v = String(countOf(item)); lab = T(k.lab); sub = T(k.sub); wide = k.wide ? T(k.wide) : itemText(item, 'sub'); }
    return { ic: k.ic || 'calendar', acc: k.acc || 'blue', v: v, lab: lab, sub: sub, wide: wide };
  }
  function tileHtml(item, d, wide) {
    var o = tileInfo(item), to = itemTarget(item, d), ic = '<span class="hs-st__ic" style="--acc:var(--acc-' + o.acc + ')" aria-hidden="true">' + UI.ICON[o.ic](wide ? 22 : 20) + '</span>';
    if (wide) {
      return '<a class="hs-st hs-st--wide" href="' + U3.href(to) + '" data-go="' + esc(to) + '">' + ic + '<span class="hs-st__v v3-num">' + esc(o.v) + '</span>' +
        '<span class="hs-st__w"><b>' + esc(o.lab) + '</b><span>' + esc(o.wide) + '</span></span><span class="v3-chev">' + UI.ICON.chevron(16) + '</span></a>';
    }
    return '<a class="hs-st hs-st--big" href="' + U3.href(to) + '" data-go="' + esc(to) + '">' + ic + '<span class="hs-st__v v3-num">' + esc(o.v) + '</span>' +
      '<span class="hs-st__l">' + esc(o.lab) + '</span><span class="hs-st__s">' + esc(o.sub || ' ') + '</span></a>';
  }
  var HIDDEN_PART = { stale: '{n} căn cần làm mới', fresh_soon: '{n} căn sắp hết ưu tiên', missing_info: '{n} thiếu tin', xbroker: '{n} đang tìm căn', followup: '{n} khách cần theo dõi' };
  function allLink(kinds, rows) {
    var hidden = kinds.slice(TILE_MAX).map(function (item) {
      return HIDDEN_PART[item.kind] ? T(HIDDEN_PART[item.kind], { n: countOf(item) }) : '';
    }).filter(Boolean).join(' · ');
    return '<a class="hs-all" href="' + U3.href('/today') + '" data-go="/today"><span class="hs-all__b"><b>' + esc(T('Xem tất cả {n} việc', { n: rows })) + '</b>' +
      (hidden ? '<span>' + esc(hidden) + '</span>' : '') + '</span><span class="v3-chev">' + UI.ICON.chevron(16) + '</span></a>';
  }
  /* N loai: 0 -> mot dong nhe; 1 -> mot o ngang; 2 -> hai o; 3 -> ba o; >=4 -> ba o + dong «Xem tat ca N viec». Tra {html, n}. */
  function slimToday(d) {
    var kinds = kindsOf(d), n = kinds.length;
    if (!n) {
      if (!num((d.counts || {}).listings)) {
        return { n: 0, html: UI.emptyState('building', T('Hôm nay chưa có việc cần xử lý.'), T('Thêm căn đầu tiên để bắt đầu quản lý danh mục cho thuê.'),
          '<a class="tn-btn" href="' + U3.href('/listings/new') + '" data-go="/listings/new">' + esc(T('Thêm căn đầu tiên')) + '</a>') };
      }
      return { n: 0, html: '<div class="hs-quiet"><span class="hs-quiet__ic" aria-hidden="true">' + UI.ICON.check(20) + '</span><span>' + esc(T('Hôm nay không có việc gấp')) + '</span></div>' };
    }
    var tiles = kinds.slice(0, TILE_MAX);
    return { n: n, html: '<div class="hs-stats hs-stats--n' + tiles.length + '">' + tiles.map(function (item) { return tileHtml(item, d, n === 1); }).join('') + '</div>' + (n > TILE_MAX ? allLink(kinds, allRowsOf(d).length) : '') };
  }
  /* Logo that (landing/static/favicon.svg): o vuong mau chu cua dai, ba net cong + mai mau nen dai. Mau qua token. */
  function logoSvg() { return UI.brandLogo(26, 'hs-logo'); }   /* HEADBRAND 13/12: SVG dung chung o UI.brandLogo (ui2.js) */
  function bandHtml(p, d, quiet) {
    var words = String((p && p.name) || '').trim().split(/\s+/), first = String((p && p.first_name) || (d && d.first_name) || '').trim() || words[words.length - 1] || '';
    /* HUBCHIP 10/12 (Khanh duyet): bo ngay va chip «Dung thu»; ben phai logo la chip cam «Trang ca nhan» mo /settings/kho. */
    var chip = '<a class="hs-fpill hs-mypg" href="' + U3.href('/settings/kho') + '" data-go="/settings/kho">' + UI.ICON.shop(16) + '<span>' + esc(T('Trang cá nhân')) + '</span></a>';
    return '<div class="hs-band' + (quiet ? ' hs-band--quiet' : '') + '"><div class="hs-hrow">' + logoSvg() + '<b class="hs-word">TrueNest</b>' + chip + '</div>' +
      '<div class="hs-hrow hs-hrow--2"><h1 class="hs-greet">' + (first ? esc(T('Chào {name}', { name: first })) : esc(T('Xin chào'))) + '</h1></div></div>';
  }
  function airyClients(d) {
    return '<div class="tn-rows hs-lrs">' + (d.open_clients || []).slice(0, 2).map(function (c) { // display-only
      var to = '/clients/' + String(c.id) + '/matches';
      return '<a class="hs-lr" href="' + U3.href(to) + '" data-go="' + esc(to) + '">' + UI.avatar(c.name || T('Khách'), 32) + '<span class="hs-lr__b"><b>' + esc(c.name || T('Khách')) +
        '</b><span>' + esc(reqEn(c.summary || '')) + '</span></span><span class="v3-chev">' + UI.ICON.chevron(16) + '</span></a>';
    }).join('') + '</div>';
  }

  /* ---------- man «Viec hom nay» (/today): dich cua «Xem tat ca» ---------- */
  var TODAY_GROUPS = [
    { title: 'Lịch xem', kinds: ['viewing', 'pending_viewings'] },
    { title: 'Tin và yêu cầu', kinds: ['canxem', 'xbroker', 'followup'] },
    { title: 'Danh mục căn', kinds: ['stale', 'fresh_soon', 'missing_info'] }
  ];
  function todayScreenRow(item, d) {
    var o = { to: itemTarget(item, d), label: itemText(item, 'label'), sub: item.kind === 'viewing' ? listingOf(item) : itemText(item, 'sub') };
    if (item.kind === 'viewing' && item.time) o.time = { t: item.time, s: '' }; else o.icon = TODAY_ICONS[item.kind] || 'calendar';
    return U3.navRow(o);
  }
  function todayScreen(d) {
    if (d && d.registered === false) { App.replace('/'); return ''; }
    var rows = allRowsOf(d);
    var head = '<h1 class="v3-h1 hs-tvh">' + esc(T('Việc hôm nay')) + '</h1><p class="hs-tvs">' + esc(compactDay(d.date) + ' · ' + T('{n} việc', { n: rows.length })) + '</p>';
    /* EMPTYCODE 13/12: rỗng vẫn giữ tiêu đề trang + ngày, thân là màn `quiet` (tin tốt, không nút). */
    if (!rows.length) return head + U3.empty({ kind: 'quiet', icon: 'check', title: T('Hôm nay không có việc gấp'), text: T('Lịch xem, tin cần trả lời và căn cần làm mới sẽ hiện ở đây khi có.') });
    return head + TODAY_GROUPS.map(function (g) {
      var part = []; g.kinds.forEach(function (k) { rows.forEach(function (item) { if (item.kind === k) part.push(item); }); });
      if (!part.length) return '';
      return UI.sec(T(g.title), '<span class="hs-gn">' + part.length + '</span>') + UI.rows(part.map(function (item) { return todayScreenRow(item, d); }));
    }).join('');
  }
  App.route('/today', T('Việc hôm nay'), function (ctx) {
    ctx.el.innerHTML = '<div class="tn-page v3-page hs-tv"><h1 class="sr-only">' + esc(T('Việc hôm nay')) + '</h1><div data-today-all></div></div>';
    var body = ctx.el.querySelector('[data-today-all]');
    UI.load(body, function () { return API.today(); }, todayScreen, { what: T('việc hôm nay'),
      skeleton: UI.skWrap(UI.skRows(2, 'tile') + '<div style="height:14px"></div>' + UI.skRows(2, 'tile') + '<div style="height:14px"></div>' + UI.skRows(2, 'tile')) });
    return { buttons: function () { return {}; } };
  });
  window.TrueNestV3Today = { kinds: kindsOf, slim: slimToday, rows: allRowsOf };
  function welcomeCard(d) {
    /* router.js xu ly data-open-bot: PF.openBotLink(...). */
    return '<div class="tn-card tn-empty v3-welcome" role="status"><h2>' + esc(T('Chào mừng đến TrueNest')) + '</h2><p>' + esc(T('Mở chat bot để bắt đầu tài khoản môi giới.')) + '</p>' +
      '<button type="button" class="tn-btn" data-open-bot="' + esc(d.bot_link || '') + '">Mở chat bot</button></div>';
  }

  /* RANUT 08/12 #8: mo lai trang chinh nhu man MOI (Ve trang chinh, rail man rong) ve ngay tu du lieu <= 30 s; chua co
   * lenh ghi tu luc lay thi khong hoi lai may chu, co ghi thi ve cu roi lam moi nen (giong Back sau ghi). */
  var HUB_KEEP_MS = 30000, hubMemo = null;
  function writeVer() { return API.writeVersion ? API.writeVersion() : 0; }
  App.route('/', 'TrueNest', function (ctx) {
    var el = ctx.el;
    el.innerHTML = '<div class="tn-page tn-page--hub v3-page v3-hub v3-hub--band"><h1 class="sr-only">TrueNest</h1><div data-greet></div><div data-today></div><div data-notes></div><div data-clients></div><div data-trial></div><div data-nav></div></div>';
    var greet = el.querySelector('[data-greet]'), today = el.querySelector('[data-today]'), notes = el.querySelector('[data-notes]'), clients = el.querySelector('[data-clients]'), trial = el.querySelector('[data-trial]'), nav = el.querySelector('[data-nav]');
    /* STAGEFIX: trang chinh dang ky bo tai voi router de Back sau xoa/huy ve lai so dem moi. */
    function paint(quiet) {
      var memo = hubMemo;
      if (!quiet && memo && Date.now() - memo.t < HUB_KEEP_MS) {
        draw(memo.r);
        if (memo.v === writeVer()) return Promise.resolve();
        quiet = true;
      }
      if (!quiet) { var sk = hubSkeleton(); greet.innerHTML = ''; notes.innerHTML = ''; today.innerHTML = sk.today; clients.innerHTML = ''; trial.innerHTML = ''; nav.innerHTML = sk.nav; }
      var ver = writeVer();
      return Promise.all([API.profile(), API.today(), API.terms().catch(function () { return null; })]).then(function (r) {
        hubMemo = { t: Date.now(), v: ver, r: r };
        draw(r);
      }, function (e) {
        if (quiet) return;
        greet.innerHTML = ''; notes.innerHTML = ''; clients.innerHTML = ''; trial.innerHTML = '';
        today.innerHTML = UI.blockError(e);
        nav.innerHTML = UI.sec(T('Quản lý')) + navRows({ counts: {} }, {});
      });
    }
    function draw(r) {
      var d = r[1];
      if (d && d.registered === false) { greet.innerHTML = ''; notes.innerHTML = ''; today.innerHTML = welcomeCard(d); clients.innerHTML = ''; trial.innerHTML = ''; nav.innerHTML = ''; return; }
      var total = num(d.open_clients_total), shown = (d.open_clients || []).length, slim = slimToday(d);
      greet.innerHTML = bandHtml(r[0] || {}, d, slim.n === 0);
      today.innerHTML = slim.html;
      notes.innerHTML = dueRow(d) + consentRow(r[2]);
      clients.innerHTML = shown ? UI.sec(UI.lang() === 'en' ? T('Khách cần căn|hub') : 'Khách cần căn', total > 2 ? U3.secLink('/clients', T('Xem cả {n}', { n: total })) : '') + airyClients(d) : '';
      trial.innerHTML = '';
      nav.innerHTML = UI.sec(T('Quản lý')) + navRows(d, r[0]);
      /* So cap cho cham: chi admin moi goi; ve dong truoc, so den sau; loi mang chi mat so, khong mat dong. */
      if (API.perfMark) API.perfMark('hub');   /* OPENPERF 14/12 */
      if (r[0] && r[0].is_admin) API.adminKhoReview().then(function (k) { nav.innerHTML = UI.sec(T('Quản lý')) + navRows(d, r[0], k && k.open_pairs); }, function () {});
    }
    UI.watch(today, paint).reload(false);
    return { buttons: function () { return {}; } };
  });

  /* ---------- chao mung ---------- */
  var STEPS = [
    ['Gửi tin cho thuê đầu tiên', 'Chuyển tiếp tin Zalo hoặc Facebook cho bot'],
    ['Thêm khách có nhu cầu thuê', 'Ngân sách, khu vực, số phòng'],
    ['Gửi căn phù hợp cho khách', 'Bot gợi ý căn, anh/chị chọn rồi gửi']
  ];
  function welcomeBody(d) {
    var steps = STEPS.map(function (s, i) {
      return '<div class="v3-step"><i class="v3-step__dot' + (i === 0 ? ' is-on' : '') + '" aria-hidden="true"></i><span><b>' + esc(T(s[0])) + '</b><span>' + esc(T(s[1])) + '</span></span></div>';
    }).join('');
    return '<div class="v3-welcome-top"><span class="v3-bigicon" aria-hidden="true">' + UI.ICON.home(34) + '</span><h1 class="v3-h1 v3-center">' + esc(T('Chào mừng đến TrueNest')) + '</h1>' +
      '<p class="v3-lede">' + esc(T('Gửi tin căn cho bot, app tự sắp xếp. Ba bước là xong.')) + '</p></div><div class="tn-rows v3-steps">' + steps + '</div>' +
      '<div class="v3-bottombar"><button type="button" class="v3-bbtn v3-bbtn--main" data-open-bot="' + esc(d.bot_link || '') + '">' + esc(T('Đăng căn đầu tiên')) + '</button>' +
      '<button type="button" class="v3-bbtn v3-bbtn--soft" data-later>' + esc(T('Để sau')) + '</button></div>';
  }
  App.route('/welcome', T('Chào mừng'), function (ctx) {
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-welcome-page"><h1 class="sr-only">' + esc(T('Chào mừng')) + '</h1><div data-welcome></div></div>';
    var body = ctx.el.querySelector('[data-welcome]');
    UI.load(body, function () { return API.today(); }, function (d) {
      if (d && d.registered === false) return welcomeBody(d);
      App.replace('/');
      return '';
    }, { what: T('màn chào'), skeleton: UI.skWrap(UI.skCard(60) + UI.skRows(3, 'tile')) });
    ctx.el.addEventListener('click', function (e) {
      if (!e.target.closest('[data-later]')) return;
      PF.haptic.tap(); PF.close();
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------- Dashboard phuong an A ---------- */
  function dashStatus(d) {
    var c = d.status_counts || {}, total = Object.keys(c).reduce(function (a, k) { return a + num(c[k]); }, 0);
    if (!total) return '';
    var segs = [
      { key: 'open', v: num(d.listed_count), label: T('Còn trống') },
      { key: 'soon', v: num(c.negotiating) + num(c.deposited), label: T('Đang giao dịch') },
      { key: 'rented', v: num(c.rented), label: T('Đã cho thuê') },
      { key: 'rest', v: num(c.draft) + num(c.pending_info) + num(c.expired), label: T('Chưa đăng / hết hạn') }
    ].filter(function (s) { return s.v; });
    return UI.sec(T('Trạng thái căn')) + '<div class="tn-card tn-chart tn-chart--row v3-card">' +
      UI.donut({ segs: segs, center: total, centerLabel: T('căn'), aria: T('{n} căn', { n: total }) }) + UI.legend(segs) + '</div>';
  }
  function dashToday(d) {
    var vs = (d.viewings || []).filter(function (v) { return v.status !== 'cancelled'; });
    if (!vs.length) return UI.sec(T('Hôm nay')) + '<div class="tn-card v3-card">' + UI.note('calendar', T('Hôm nay chưa có buổi xem nào.')) + '</div>';
    return UI.sec(T('Hôm nay')) + UI.rows(vs.map(function (v) {
      return U3.row({ to: v.client_id ? '/clients/' + encodeURIComponent(v.client_id) : '/viewings', icon: 'calendar', label: v.client_name || T('Buổi xem'), sub: [v.time || '', v.listing_title || ''].filter(Boolean).join(' · ') });
    }));
  }
  var RANGES = [['today', 'Hôm nay', 'so với hôm qua'], ['7d', '7 ngày', 'so với 7 ngày trước'], ['30d', '30 ngày', 'so với 30 ngày trước']];
  function signed(n, fmt) { n = num(n); return (n > 0 ? '+' : n < 0 ? '−' : '') + (fmt ? fmt(Math.abs(n)) : Math.abs(n)); }
  /* V3FIX 27/11: muc tang/giam la nhan mau trang thai (tang = tot, giam = xau, 0 = trung tinh), mau qua token --st-*. */
  function deltaPill(n, fmt) {
    n = num(n);
    var tone = n > 0 ? 'tn-s-open' : n < 0 ? 'tn-s-urgent' : 'tn-s-rented', word = T(n > 0 ? 'tăng' : n < 0 ? 'giảm' : 'không đổi');
    return '<span class="tn-pill ' + tone + '" data-delta="' + (n > 0 ? 'up' : n < 0 ? 'down' : 'flat') + '" aria-label="' + word + ' ' + esc(signed(n, fmt)) + '">' + esc(signed(n, fmt)) + '</span>';
  }
  /* O so lieu co dong phu mang nhan mau: U3.tile chi nhan chu tron, nen chen HTML vao dong phu sau khi dung. */
  function deltaTile(o, n, rest, fmt) {
    var html = U3.tile(Object.assign({}, o, { hint: '' }));
    return html.replace('<span class="v3-tile__s"></span>', '<span class="v3-tile__s">' + deltaPill(n, fmt) + ' ' + esc(rest) + '</span>');
  }
  function rangeTabs(cur) {
    return '<div class="v3-seg" role="tablist" aria-label="' + esc(T('Khoảng thời gian')) + '">' + RANGES.map(function (r) {
      return '<button type="button" role="tab" aria-selected="' + (r[0] === cur) + '" data-range="' + r[0] + '">' + esc(T(r[1])) + '</button>';
    }).join('') + '</div>';
  }
  function dashTiles(d, cur) {
    var c = d.counts || {}, fu = d.followups || [], ms = d.month_summary || {}, tr = d.trends && d.trends[cur];
    if (!tr) {   /* may chu cu chua co trends: giu so ton nhu truoc */
      return '<div class="v3-tiles">' +
        U3.tile({ to: '/listings', icon: 'building', acc: 'blue', label: T('Căn đang đăng'), value: num(d.listed_count) || num(c.listings), hint: T('trong danh mục') }) +
        U3.tile({ to: '/clients', icon: 'users', acc: 'orange', label: T('Khách cần căn'), value: num(d.open_clients_total), hint: fu.length ? T('{n} cần theo dõi', { n: fu.length }) : T('đang chờ căn') }) +
        U3.tile({ to: '/viewings', icon: 'calendar', acc: 'purple', label: T('Lịch xem'), value: num(c.viewings_upcoming), hint: T('sắp tới') }) +
        U3.tile({ to: '/deals', icon: 'card', acc: 'green', label: T('Hoa hồng đã chốt'), value: UI.fmtMoney(ms.total_commission_vnd || 0), hint: T('tháng này') }) + '</div>';
    }
    var vs = T(RANGES.filter(function (r) { return r[0] === cur; })[0][2]), t = function (k) { return tr[k] || {}; };
    var out = deltaTile({ to: '/listings', icon: 'building', acc: 'blue', label: T('Căn đang đăng'), value: num(t('listings').value), series: t('listings').series }, t('listings').delta, T('căn mới')) +
      deltaTile({ to: '/clients', icon: 'users', acc: 'orange', label: T('Khách cần căn'), value: num(t('clients').value), series: t('clients').series }, t('clients').delta, T('khách mới')) +
      deltaTile({ to: '/viewings', icon: 'calendar', acc: 'purple', label: T('Lịch xem'), value: num(t('viewings').value), series: t('viewings').series }, t('viewings').delta, vs);
    if (tr.fee) out += deltaTile({ to: '/deals', icon: 'card', acc: 'green', label: T('Hoa hồng đã chốt'), value: UI.fmtMoney(tr.fee.value || 0), series: tr.fee.series }, tr.fee.delta, vs, UI.fmtMoney);
    return '<div class="v3-tiles">' + out + '</div>';
  }
  function dashEmpty(d) {
    var c = d.counts || {}, st = d.status_counts || {};
    var any = num(c.listings) || num(c.clients) || num(c.viewings_upcoming) || (d.viewings || []).length || Object.keys(st).some(function (k) { return num(st[k]); });
    return !any;
  }
  /* H7 07/12: khoi «Khach xem can» (dac ta review-06-12/h7-pheu-mg-dac-ta-07-12.md muc 5.1 + 8.1 + 8.2; mau ui/mock-h7-funnel-2026-12-07/block.html).
   * So lay tu d.funnel[cur] / d.funnel_prev[cur] cua /api/today (khong goi mang them); doi tab ve lai tu du lieu da co.
   * MOI chu cua khoi nam trong FUNNEL_COPY (cau 8.2 con la nhap: doi chu chi sua bang nay); __ADDRESS__ = xung ho MG. */
  var FUNNEL_COPY = {
    title: 'Khách xem căn của __ADDRESS__',
    opens: 'Lượt mở link',
    taps: 'Bấm liên hệ',
    bookings: 'Đặt lịch xem',
    tapsSub: { phone: '{n} gọi', zalo: '{n} Zalo', whatsapp: '{n} WhatsApp', telegram: '{n} Telegram' },   /* CONTACTSUB 13/12: o «Bấm liên hệ» cộng đủ 4 kênh, dòng phụ in mọi kênh > 0 theo thứ tự này */
    hotHead: 'Xem nhiều, chưa ai đặt lịch',
    hotL2: '{n} lượt mở · 0 lịch hẹn · 7 ngày',
    hotUnit: 'lượt mở',
    hintPrice: 'Giá cao hơn thị trường ~{x}%',
    hintPhotos: 'Mới có {n} ảnh',
    hintSend: 'Khách mở nhưng chưa hẹn',
    empty: 'Chưa có khách mở link nào trong khoảng này. Gửi căn cho khách để bắt đầu thấy số.',
    emptyBtn: 'Gửi căn cho khách',
    clientsHead: 'Khách của __ADDRESS__ đã mở link',                     /* 8.2 nhap */
    clientL2: 'Mở {n} lần · bấm liên hệ {m} lần',                         /* 8.2 nhap */
    note: 'Tên chỉ hiện với khách __ADDRESS__ tự thêm và gửi link. Lượt khác chỉ đếm số, không biết ai xem. Không tính lượt __ADDRESS__ mở từ mini app.'   /* 8.2 nhap, thay cau 5.1 */
  };
  /* Dong phu o «Bam lien he»: moi kenh co so > 0, thu tu goi · Zalo · WhatsApp · Telegram; tong cac so = so cua o. */
  function tapsSub(ch) {
    return ['phone', 'zalo', 'whatsapp', 'telegram'].filter(function (k) { return num(ch && ch[k]) > 0; })
      .map(function (k) { return UI.T(FUNNEL_COPY.tapsSub[k], { n: num(ch[k]) }).replace(/ /g, ' '); }).join(' · ');   /* so + ten kenh khong tach dong (NOWRAP 14/12) */
  }
  function fc(key, slots) { return UI.addressText(UI.T(FUNNEL_COPY[key], slots)); }
  function funnelHint(h) {
    h = h || {};
    if (h.kind === 'price') return fc('hintPrice', { x: num(h.pct) });
    if (h.kind === 'photos') return fc('hintPhotos', { n: num(h.count) });
    return fc('hintSend');
  }
  function funnelHotRow(r) {
    var id = String(r.listing_id), to = '/listings/' + encodeURIComponent(id), n = num(r.opens);
    var ph = '<span class="v3-lr__ph" aria-hidden="true"><span class="v3-lr__ph0">' + UI.ICON.building(22) + '</span>' +
      (r.photo ? '<img src="' + esc(r.photo) + '" alt="" loading="lazy">' : '') + '</span>';
    return '<a class="v3-lr" data-h7-row href="' + U3.href(to) + '" data-go="' + esc(to) + '">' + ph +
      '<span class="v3-lr__b"><span class="v3-lr__l1"><span class="v3-lr__t">' + esc(r.title || id) + '</span></span>' +
      '<span class="v3-lr__l2">' + esc(fc('hotL2', { n: n })) + '</span>' +
      '<span class="v3-lr__l3"><span class="tn-pill tn-s-soon">' + esc(funnelHint(r.hint)) + '</span></span></span>' +
      '<span class="v3-lr__side"><span class="v3-lr__pr v3-num">' + esc(n) + '</span><span class="v3-age v3-num">' + esc(fc('hotUnit')) + '</span></span></a>';
  }
  function funnelClientRow(c) {
    var to = '/clients/' + encodeURIComponent(String(c.client_id));
    return U3.clientRow({ to: to, name: c.name, l2: fc('clientL2', { n: num(c.opens), m: num(c.taps) }),
      side: c.last_open_at ? '<span class="v3-age v3-num">' + esc(UI.fmtDate(num(c.last_open_at))) + '</span>' : '' });
  }
  function dashFunnel(d, cur) {
    var f = d.funnel && d.funnel[cur];
    if (!f) return '';
    var p = (d.funnel_prev && d.funnel_prev[cur]) || {}, ch = f.by_channel || {}, hot = f.hot_listings || [], cl = f.clients || [];
    var head = '<div data-funnel>' + UI.sec(fc('title'));
    if (!num(f.opens) && !num(f.contact_taps) && !num(f.bookings) && !hot.length && !cl.length) {
      return head + '<div class="tn-card v3-card">' + UI.note('eye', fc('empty')) +
        '<a class="tn-btn tn-btn--wide" href="' + U3.href('/send/clients') + '" data-go="/send/clients">' + esc(fc('emptyBtn')) + '</a></div></div>';
    }
    var vs = T(RANGES.filter(function (r) { return r[0] === cur; })[0][2]);
    var tiles = deltaTile({ icon: 'eye', acc: 'blue', label: fc('opens'), value: num(f.opens) }, num(f.opens) - num(p.opens), vs) +
      U3.tile({ icon: 'phone', acc: 'green', label: fc('taps'), value: num(f.contact_taps), hint: tapsSub(ch) }) +
      deltaTile({ icon: 'calendar', acc: 'purple', label: fc('bookings'), value: num(f.bookings) }, num(f.bookings) - num(p.bookings), vs);
    var out = head + '<div class="v3-tiles" data-h7-funnel>' + tiles + '</div>';
    if (hot.length) out += UI.sec(fc('hotHead')) + '<div class="tn-rows">' + hot.slice(0, 3).map(funnelHotRow).join('') + '</div>';   // display-only
    if (cl.length) out += UI.sec(fc('clientsHead')) + '<div class="tn-rows">' + cl.slice(0, 3).map(funnelClientRow).join('') + '</div>';   // display-only
    return out + '<p class="v3-foot">' + esc(fc('note')) + '</p></div>';
  }
  App.route('/dashboard', 'Dashboard', function (ctx) {
    ctx.el.innerHTML = U3.page('Dashboard', '<div data-body></div>', 'v3-dash');
    var body = ctx.el.querySelector('[data-body]');
    var cur = '7d', last = null;
    /* DASHFEE 07/12 (Khanh duyet): bieu do = hoa hong ghi nhan, 7 cot cua d.trends[cur].fee.series, doi theo tab.
       Khoang ngay tung cot tinh nhu buckets() trong _today_trends (webapp/api.py): ngay VN, cot cuoi ket thuc het hom nay;
       today/7d = 7 ngay moi cot 1 ngay; 30d = 7 nhom cuts=(i*30)//7. Khong goi API moi. */
    function feeFirstDays(cur) {   /* epoch giay (trong ngay VN) cua ngay dau tung cot */
      var n = cur === '30d' ? 30 : 7, now = Date.now() / 1000, out = [], i;
      for (i = 0; i < 7; i++) out.push(now - ((cur === '30d' ? n - Math.floor(i * 30 / 7) : 7 - i) - 1) * 86400);
      return out;
    }
    function feeChart(d) {
      var tr = d.trends && d.trends[cur], fee = tr && tr.fee, ser = fee && fee.series;
      if (!ser || !ser.length) return '';
      var cols = feeFirstDays(cur), now = Date.now() / 1000, total = 0, first = cols[0];
      var head = UI.sec(T('Hoa hồng ghi nhận'), '<span class="v3-mono" data-fee-range>' + esc(UI.fmtDate(first) + ' – ' + UI.fmtDate(now)) + '</span>');
      ser.forEach(function (v) { total += num(v); });
      if (!total) return head + '<div class="tn-card tn-chart">' + UI.note('chart', T('Chưa ghi deal nào trong khoảng này.')) + '</div>';
      var data = ser.map(function (v, i) {
        return { label: UI.fmtDate(cols[i]), value: num(v), text: num(v) > 0 ? UI.fmtMoney(num(v)) : '', cur: i === ser.length - 1 };
      });
      return head + '<div class="tn-card tn-chart v3-feebars" data-fee-chart>' + UI.bars(data, T('Biểu đồ hoa hồng đã ghi nhận, tổng {total}', { total: UI.fmtMoney(total) })) + '</div>';
    }
    function dashBody(d) {
      var market = UI.sec(T('Thị trường')) + UI.rows([U3.row({ to: '/market', icon: 'chart', label: T('Bản tin thị trường'), sub: T('Việc nên làm, xu hướng và số liệu giá') })]);
      return market + (d.trends ? rangeTabs(cur) : '') + '<div data-tiles>' + dashTiles(d, cur) + '</div>' + dashFunnel(d, cur) + dashStatus(d) + dashToday(d) + '<div data-fee-section>' + feeChart(d) + '</div>';
    }
    /* /api/today thuoc moi goi. */
    UI.load(body, function () { return API.today('dashboard'); }, function (d) {   /* H7: seen=dashboard dem mot lan MG xem phieu */
      /* TIERSPLIT 06/12: thong ke Dashboard chi Premium; may chu gui loi tu choi goi chung (dashboard_locked), man hien khoi moi nang cap san co. */
      if (d.dashboard_locked) return UI.sec(T('Thị trường')) + UI.rows([U3.row({ to: '/market', icon: 'chart', label: T('Bản tin thị trường'), sub: T('Việc nên làm, xu hướng và số liệu giá') })]) + U3.fix(UI.tierPrompt({ code: 'tier_required', status: 402, data: d.dashboard_locked }));
      if (dashEmpty(d)) return '';
      last = d;
      return dashBody(d);
    }, {
      what: 'dashboard', skeleton: UI.skWrap(UI.skTiles(2) + UI.skCard(80)),
      errorHtml: function (e) { return U3.failure(e, T('Không tải được {what}', { what: 'dashboard' })); },
      empty: UI.emptyState('chart', T('Chưa có số liệu'), UI.addressText(T('Số liệu sẽ hiện khi __ADDRESS__ có căn hoặc lịch xem.')),
        '<a class="tn-btn" href="' + U3.href('/listings/new') + '" data-go="/listings/new">' + esc(T('Thêm căn đầu tiên')) + '</a>')
    });
    /* Doi tab: ve lai ca bon o + sparkline tu du lieu da co, khong goi mang them. */
    ctx.el.addEventListener('click', function (e) {
      var tab = e.target.closest('[data-range]'); if (!tab || !last) return;
      PF.haptic.select();
      cur = tab.getAttribute('data-range');
      body.innerHTML = dashBody(last);
    });
    return { buttons: function () { return {}; } };
  });
  /* LAZYMARKET 11/12 (Khanh: «không làm chậm app»): 3 tệp bản tin thị trường (~35 KB) chỉ tải khi môi giới mở /market,
   * không tải lúc mở mini app. Đường dẫn có ?v= lấy từ thẻ meta tn-lazy-* do máy chủ chèn (giống gmap-near.js). */
  var marketWait = null;
  function lazyAsset(name, css) {
    return new Promise(function (resolve, reject) {
      var meta = document.querySelector('meta[name="tn-lazy-' + name + '"]');
      var url = (meta && meta.content) || ('/static/v3/' + name + (css ? '.css' : '.js'));
      var node = document.createElement(css ? 'link' : 'script');
      if (css) { node.rel = 'stylesheet'; node.href = url; } else { node.src = url; }
      node.onload = function () { resolve(); };
      node.onerror = function () { node.remove(); reject(new Error('lazy_load_failed')); };
      document.head.appendChild(node);
    });
  }
  function marketAssets() {
    if (window.TrueNestMarketScreen) return Promise.resolve();
    if (!marketWait) {
      marketWait = Promise.all([lazyAsset('market3', true),
        lazyAsset('market-copy').then(function () { return lazyAsset('pages-market'); })]);
      marketWait.catch(function () { marketWait = null; });
    }
    return marketWait;
  }
  function marketScreen(ctx) {
    var inner = null;
    function start() {
      ctx.el.innerHTML = UI.skWrap(UI.skRows(4));
      marketAssets().then(function () {
        if (!ctx.el.isConnected) return;
        inner = window.TrueNestMarketScreen(ctx);
      }, function (error) {
        if (!ctx.el.isConnected) return;
        ctx.el.innerHTML = UI.errorState(error, 'bản tin');
        var retry = ctx.el.querySelector('[data-retry]');
        if (retry) retry.addEventListener('click', function () { PF.haptic.select(); start(); });
      });
    }
    start();
    return { buttons: function () { return inner && inner.buttons ? inner.buttons() : {}; } };
  }
  App.route('/market', 'Bản tin thị trường', marketScreen);
  App.route('/market/thitruong', 'Bản tin thị trường', marketScreen);
  App.route('/market/solieu', 'Bản tin thị trường', marketScreen);
})();
