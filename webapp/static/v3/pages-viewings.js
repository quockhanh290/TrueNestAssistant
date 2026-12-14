/* TrueNest v3 N5 + QA1: Lịch xem (/viewings) và chi tiết buổi xem (/viewings/:id).
 * Hành vi chép đúng từ trang v2 cùng tên (GET /api/viewings?scope=all, bộ nút theo loại buổi, lệnh ghi, câu hỏi lại, câu báo,
 * sheet Đổi giờ / Ghi phản hồi / Chọn giờ); chỉ đổi giao diện sang v3: ba tab Sắp tới / Chờ chốt / Đã xem.
 * QA1 (Khanh duyệt 23/11): dòng buổi gọn như mẫu 38, KHÔNG nút; chạm cả dòng mở chi tiết, nơi giữ bộ nút ba cấp (trong nội dung, không nút đáy).
 * Lối Đặt lịch là nút "+" ở đầu trang. Dữ liệu chỉ qua TrueNestAPI; liên kết qua TrueNestUI3.href. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, T = UI.T || function (x) { return x; }, TN = UI.TN || function (x, n, o) { return T(x, Object.assign({ n: n }, o || {})); }, TK = UI.TK || function (x) { return x; }, SV = UI.sv || function (x) { return x; }, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, F = window.TrueNestForms, I = UI.ICON, esc = UI.esc;
  var titleOf = UI.listingTitle;
  var EN = !!(UI.lang && UI.lang() === 'en');
  function mn(x) { return EN ? UI.moneyEn(x) : x; }   /* giá server «13tr» -> «13M» ở bản Anh */
  function viewedTitle() { return TK('Căn đã xem', 'Căn đã xem|title'); }
  function bandWord(b) { var w = { morning: 'sáng', afternoon: 'chiều', evening: 'tối' }[b]; return w ? T(w) : ''; }

  function clean(s) { return (!s || s === '—' || s === '-') ? '' : String(s); }
  function goLink(path, label, cls, extra) { return '<a class="' + (cls || 'tn-btn tn-btn--soft') + '" href="' + U3.href(path) + '" data-go="' + esc(path) + '"' + (extra || '') + '>' + label + '</a>'; }

  function vwStatusPill(v) {
    var state = v.state || v.status;
    var key = state === 'pending' ? 'urgent' : state === 'done' ? 'open' : state === 'cancelled' ? 'rented' : 'soon';
    return UI.pill(SV(v.status_label || v.status_vi || v.status || ''), key, state === 'pending' ? 'clock' : '');
  }
  function vwTitleLine(v) {
    var homes = v.homes || [], titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), nl = (v.listing_ids || []).length;
    if (nl > 1 && (homes[0] || titles[0])) return [TN('{n} căn', nl) + ' · ' + (homes[0] ? UI.titleText(homes[0].title) : titles[0]) + ' +' + (nl - 1), clean(v.notes)].filter(Boolean).join(' · ');   /* BOOKALL: B04 */
    var first = homes[0], home = first ? UI.titleText(first.title) + (first.price ? ' · ' + mn(first.price) : '') + (homes.length > 1 ? ' +' + (homes.length - 1) : '') : (titles[0] ? titles[0] + (titles.length > 1 ? ' +' + (titles.length - 1) : '') : (nl ? TN('{n} căn', nl) : ''));
    return [home, clean(v.notes)].filter(Boolean).join(' · ');
  }
  /* VIEWINGTIME 1a: «Căn sẽ xem» = danh sách dòng căn đúng kiểu Quản lý căn (ruột dòng do pages-listings.js xuất ra).
   * Máy chủ chỉ trả tên/giá/địa chỉ/ảnh của căn gắn buổi xem, nên dòng hiện ngay từ dữ liệu đó, rồi nâng lên đủ thông số khi tải được căn. */
  function homeAddr(l, h) {
    var a = h ? clean(h.address_short) : [clean(l.street), UI.areaLabel(l)].filter(Boolean).join(', ');
    return '<span class="v3-where">' + esc(a) + '</span>';
  }
  function homeRow(h, full, pill, cls) {
    var R = window.TrueNestV3Rows, id = String(h.id);
    if (full) { full = Object.assign({}, full); delete full.age_days; }   /* cột «N ngày» không hợp ngữ cảnh buổi xem */
    var l = full || { id: id, title: h.title, photos: h.thumb ? [{ thumbnail: h.thumb }] : [] };
    var inner = R ? R.inner(l, { left3: homeAddr(l, full ? null : h) }) : '<span class="v3-lr__b"><span class="v3-lr__l1"><span class="v3-lr__t">' + esc(h.title) + '</span></span></span>';
    if (!full && h.price) inner = inner.replace(/<span class="v3-lr__pr v3-num is-none">[^<]*<\/span>/, '<span class="v3-lr__pr v3-num">' + esc(mn(h.price)) + '</span>');
    /* BOOKALL B06: nhãn trạng thái từng căn đặt ở dòng đầu của căn, cạnh tên và giá (dòng đầu có ở mọi kiểu danh sách). */
    if (pill) inner = inner.replace('</span><span class="v3-lr__l2">', pill + '</span><span class="v3-lr__l2">');
    return '<a class="v3-lr' + (cls ? ' ' + cls : '') + '" data-home="' + esc(id) + '" href="' + U3.href('/listings/' + encodeURIComponent(id)) + '" data-go="/listings/' + esc(encodeURIComponent(id)) + '">' + inner + '</a>';
  }
  function homeGone(title) {
    return '<div class="v3-lr is-rented" aria-disabled="true"><span class="v3-lr__ph" aria-hidden="true"><span class="v3-lr__ph0">' + I.home(22) + '</span></span><span class="v3-lr__b"><span class="v3-lr__l1"><span class="v3-lr__t">' + esc(title || T('Căn đã xóa')) + '</span></span><span class="v3-lr__l3"><span class="v3-where">' + esc(T('Căn không còn để mở')) + '</span></span></span></div>';
  }
  /* BOOKALL 08/12 (B06): buổi nhiều căn, mỗi căn một nhãn trạng thái riêng (Xem được / Chờ xác nhận / Không xem được);
   * căn chờ trong buổi đã hẹn có hai nút trả lời ngay trong dòng. Buổi một căn giữ nguyên như cũ (không nhãn). */
  var HOME_PILL = { ok: ['Xem được', 'open', 'check'], pending: ['Chờ xác nhận', 'urgent', 'clock'], no: ['Không xem được', 'rented', ''] };
  function homeState(v, id) { return (v.listing_states || {})[id] || (v.status === 'pending' ? 'pending' : 'ok'); }
  function stateSummary(v) {
    var ids = v.listing_ids || [], n = { ok: 0, pending: 0, no: 0 };
    ids.forEach(function (id) { n[homeState(v, id)]++; });
    return TN('{n} căn · {ok} xem được · {pending} chờ', ids.length, { ok: n.ok, pending: n.pending }) + (n.no ? ' ' + T('· {no} không xem được', { no: n.no }) : '');
  }
  function homeHas(v) { return (v.listing_ids || []).length && !((v.listing_ids || []).length < 2 && v.status === 'pending'); }
  /* B3a (Khanh duyệt 08/12): trạng thái căn = icon nét 18px cạnh tên (clock chờ / check-circle xem được / x-circle không xem được), không chữ. */
  var HOME_SVG = {
    pending: ['Chờ xác nhận', 'var(--b-soon)', '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>'],
    ok: ['Xem được', 'var(--b-open)', '<circle cx="12" cy="12" r="10"/><path d="m16 9-5.5 5.5L8 12"/>'],
    no: ['Không xem được', 'var(--b-ink-3)', '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>']
  };
  function stLabel(st) { var d = HOME_SVG[st] || HOME_SVG.ok; return st === 'pending' ? TK(d[0], 'Chờ xác nhận|legend') : T(d[0]); }   /* chú giải 11px nowrap: «Pending» */
  function stateIcon(st, extra) {
    var d = HOME_SVG[st] || HOME_SVG.ok;
    return '<span class="v3-vwhome-ic"' + (extra || '') + ' role="img" aria-label="' + esc(stLabel(st)) + '"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="' + d[1] + '" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d[2] + '</svg></span>';
  }
  function homePill(v, id) { return homeHas(v) ? stateIcon(homeState(v, id), ' data-hstate') : ''; }
  function stateLegend() {
    return '<p class="v3-vwhome-legend">' + ['pending', 'ok', 'no'].map(function (k) { return stateIcon(k) + '<span>' + esc(stLabel(k)) + '</span>'; }).join('') + '</p>';
  }
  /* Căn chờ trong buổi đã hẹn: hai nút tròn 40px ở cột phải dưới giá (đặt chồng lên góc phải dòng căn), bấm áp cho đúng căn. */
  function homeAnswer(v, id) {
    if (!homeHas(v) || homeState(v, id) !== 'pending' || v.status !== 'scheduled') return '';
    var chk = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.575" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"></path></svg>';
    var x = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.575" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 6 6 18"></path><path d="m6 6 12 12"></path></svg>';
    return '<div class="v3-vwhome-cta" data-hcta="' + esc(id) + '"><div class="v3-vwhome-cta__in"><button type="button" class="v3-vwhome-rc v3-vwhome-rc--ok" aria-label="' + esc(T('Xem được')) + '" data-vw="lok" data-id="' + esc(v.id) + '" data-lid="' + esc(id) + '">' + chk + '</button>' +
      '<button type="button" class="v3-vwhome-rc" aria-label="' + esc(T('Không xem được')) + '" data-vw="lno" data-id="' + esc(v.id) + '" data-lid="' + esc(id) + '">' + x + '</button></div></div>';
  }
  function homesList(v, homes) {
    var ids = v.listing_ids || [], titles = v.listing_titles || [], byId = {}, rows = [];
    homes.forEach(function (h) { byId[String(h.id)] = h; });
    if (!homes.length && !ids.length) return '<b>' + esc(T('Chưa gắn căn')) + '</b>';
    (ids.length ? ids : homes.map(function (h) { return h.id; })).forEach(function (id, i) {
      rows.push((byId[String(id)] ? homeRow(byId[String(id)], null, homePill(v, id), homeHas(v) && homeState(v, id) === 'no' ? 'is-vwno' : '') : homeGone(titles[i] ? titleOf({ title: titles[i] }) : '')) + homeAnswer(v, id));
    });
    return (ids.length > 1 ? '<p class="v3-vw__sub" style="margin:6px 0">' + esc(stateSummary(v)) + '</p>' + stateLegend() : '') + '<div class="v3-lst v3-vwlst" data-homes>' + rows.join('') + '</div>';
  }
  /* Tải đủ căn để có phòng ngủ / WC / m² và giá số; lỗi thì giữ dòng đã có. */
  function upgradeHomes(box, homes) {
    homes.forEach(function (h) {
      API.listing(h.id).then(function (l) {
        var el = box.isConnected && box.querySelector('[data-home="' + String(h.id).replace(/"/g, '') + '"]');
        if (!el || !l || l.status === 'deleted') return;
        var t = document.createElement('div');
        var op = el.querySelector('[data-hstate]');
        t.innerHTML = homeRow(h, l, op ? op.outerHTML : '', el.classList.contains('is-vwno') ? 'is-vwno' : '');
        el.replaceWith(t.firstChild);
      }, function () {});
    });
  }

  function homeThumb(home, more) {
    var fallback = '<span class="v3-vwhome__fallback">' + I.home(20) + '</span>';
    return '<span class="v3-vwhome__pic">' + (home && home.thumb ? '<img src="' + esc(home.thumb) + '" alt="" onerror="this.hidden=true;this.nextElementSibling.hidden=false"><span hidden class="v3-vwhome__fallback">' + I.home(20) + '</span>' : fallback) + (more ? '<i>+' + more + '</i>' : '') + '</span>';
  }
  function channelName(v) { return ({ call: T('Gọi'), zalo: 'Zalo', telegram: 'Telegram', whatsapp: 'WhatsApp' })[v.contact_channel] || ''; }
  function channelHint(v) { var c = channelName(v); return c ? (v.contact_channel === 'call' ? T('Gọi') : T('Khách chọn {channel}', { channel: c })) : ''; }
  function feedbackLines(v) {
    var map = v.feedback || {}, ids = v.listing_ids || [], titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), out = [];
    if (!ids.length && map._all) out.push(T('Nhận xét chung: {text}', { text: map._all }));
    ids.forEach(function (id, i) { if (map[id]) out.push((titles[i] || viewedTitle()) + ': ' + map[id]); });
    return out.join(' · ');
  }
  /* VWSKEL (Khanh 04/12): khung đang tải dựng đúng khung dòng thật (.v3-vw--row > .v3-vw__top flex: ảnh | giờ | tên + 2 dòng phụ | nhãn),
   * không dùng .v3-vw trần (display:block) vì ô ảnh sẽ chồng sát lên thanh chữ. Cao ~ dòng thật để không nhảy khi dữ liệu về. */
  function skeleton() {
    var one = '<div class="tn-card v3-vw v3-vw--row" aria-hidden="true"><div class="v3-vw__top">' + UI.sb('40px', 40, 'flex:none;border-radius:10px') +
      '<div class="v3-vw__tm">' + UI.sb('44px', 18) + UI.sb('36px', 12, 'margin-top:6px') + '</div>' +
      '<div class="v3-vw__b">' + UI.sb('60%', 16) + UI.sb('85%', 12, 'margin-top:8px') + UI.sb('70%', 12, 'margin-top:8px') + '</div>' +
      UI.sb('56px', 24, 'flex:none;border-radius:12px') + '</div></div>';
    return UI.skWrap(UI.sb('100%', 44, 'border-radius:14px') + '<div class="v3-gap">' + one + '</div><div class="v3-gap">' + one + '</div><div class="v3-gap">' + one + '</div>');
  }


  /* Loại buổi quyết định bộ nút. Khớp máy chủ/bot: sắp tới = scheduled còn giờ; scheduled đã qua giờ trong cửa sổ chờ phản hồi = await;
   * scheduled qua giờ ngoài cửa sổ (máy chủ xếp vào past) vẫn cho Đã xem / Khách không đến để không bị kẹt. */
  function answeredOnly(v) { return v.status === 'done' || (v.status === 'scheduled' && v.state === 'done'); }
  function kindOf(v, awaiting, nowSec) {
    if (awaiting[v.id]) return 'await';
    if (answeredOnly(v)) return 'answered';
    if (v.status === 'pending') return v.scheduled_at != null && Number(v.scheduled_at) < nowSec ? 'overdue' : 'pending';
    if (v.status === 'scheduled') return Number(v.scheduled_at) >= nowSec ? 'scheduled' : 'await';
    return 'past';
  }
  var VWK = { confirm: 'primary', done: 'primary', deal: 'primary', rebook: 'primary', resched: 'soft', decline: 'danger', cancel: 'danger', noshow: 'danger' };
  /* OUTCOMEUI (Khanh 29/11): buổi xem của khách TrueNest còn câu hỏi kết quả (máy chủ báo truenest + outcome_open) thì Đã xem / Khách không đến
   * thành "Ghi kết quả", mở thẳng /viewings/:id/outcome (Hub > Lịch xem > dòng = 2 chạm). Buổi khách riêng giữ nguyên. */
  function outcomeOpen(v, kind) { return v.truenest === true && v.outcome_open === true && v.status === 'scheduled' && (kind === 'await' || kind === 'past'); }
  /* Đã ghi đủ kết quả từng căn (bot hoặc app) nhưng buổi vẫn "scheduled": không còn câu hỏi, bỏ nút Đã xem / Khách không đến cũ. */
  function outcomeDone(v, kind) { return v.truenest === true && v.outcome_open === false && v.outcome_happened !== false && v.status === 'scheduled' && (kind === 'await' || kind === 'past'); }
  function outcomePath(v) { return '/viewings/' + encodeURIComponent(v.id) + '/outcome'; }
  /* BOOKALL B06: buổi nhiều căn còn đổi giờ được thì «Nhắn Zalo» nằm cuối thẻ cùng «Đổi giờ cả buổi» (không lặp ở ô Liên hệ). */
  function zaloInActs(v, kind) {
    return (v.listing_ids || []).length > 1 && !!v.contact_link && !!v.contact_channel && v.contact_channel !== 'call' &&
      (kind === 'pending' || kind === 'overdue' || kind === 'scheduled') && !outcomeOpen(v, kind) && !outcomeDone(v, kind);
  }
  function actionsHtml(v, kind) {
    if (outcomeOpen(v, kind)) return '<div class="v3-vw__act" data-head-actions>' + goLink(outcomePath(v), I.check(16) + esc(T('Ghi kết quả')), 'tn-btn tn-btn--primary v3-vw__btn v3-vw__btn--primary', ' data-outcome="' + esc(v.id) + '"') + '</div>';
    if (outcomeDone(v, kind)) return '';
    var acts = [], id = esc(v.id);
    var multi = (v.listing_ids || []).length > 1;
    var zalo = zaloInActs(v, kind) ? '<button type="button" class="tn-btn tn-btn--soft v3-vw__btn v3-vw__btn--soft" data-contact-link="' + esc(v.contact_link) + '">' + esc(T('Nhắn {channel}', { channel: channelName(v) })) + '</button>' : '';
    function withZalo(list) {
      if (!zalo) return list.join('');
      var i = -1; list.forEach(function (x, k) { if (i < 0 && x.indexOf('data-vw="resched"') >= 0) i = k; });
      var c = list.slice(); c.splice(i < 0 ? c.length : i, 0, zalo); return c.join('');
    }
    function b(act, cls, icon, text) {
      text = T(text); if (multi && act === 'resched') text = T('Đổi giờ cả buổi'); return '<button type="button" class="tn-btn ' + cls + ' v3-vw__btn v3-vw__btn--' + (VWK[act] || 'soft') + '" data-vw="' + act + '" data-id="' + id + '">' + I[icon](16) + text + '</button>'; }
    if (kind === 'pending') acts = [b('resched', 'tn-btn--soft', 'clock', 'Đổi giờ'), b('decline', 'tn-btn--danger', 'close', 'Từ chối')];
    if (kind === 'pending' && (!v.preferred_band || (v.band_hours || []).length)) acts.unshift(b('confirm', '', multi ? 'clock' : 'check', multi ? T('Chốt giờ và căn') : 'Xác nhận'));
    else if (kind === 'overdue') acts = [b('resched', 'tn-btn--soft', 'clock', 'Đổi giờ'), b('decline', 'tn-btn--danger', 'close', 'Từ chối')];
    else if (kind === 'await') acts = [b('done', 'tn-btn--soft', 'check', 'Đã xem'), b('noshow', 'tn-btn--danger', 'close', 'Khách không đến')];
    else if (kind === 'answered') acts = [b('done', 'tn-btn--soft', 'check', 'Ghi phản hồi')].concat(v.status === 'done' && v.client_id ? [b('deal', 'tn-btn--primary', 'wallet', 'Ghi nhận giao dịch')] : []);
    else if (kind === 'past' && v.no_show && v.client_id) acts = [b('rebook', 'tn-btn--soft', 'calendar', 'Hẹn lại')];
    else if (kind === 'scheduled') {
      /* VIEWFUTURE: máy chủ chỉ nhận kết quả từ 15 phút trước giờ hẹn; chưa tới thì ẩn Đã xem và ghi một dòng nhỏ. */
      var early = Number(v.scheduled_at) - Date.now() / 1000 > 900;
      acts = (early ? [] : [b('done', 'tn-btn--soft', 'check', 'Đã xem')]).concat([b('resched', 'tn-btn--soft', 'clock', 'Đổi giờ'), b('cancel', 'tn-btn--danger', 'close', 'Hủy lịch')]);
      if (early) return '<div class="v3-vw__act" data-head-actions>' + withZalo(acts) + '</div><div class="v3-vw__hint">' + esc(T('Sau giờ hẹn mới ghi kết quả')) + '</div>';
    }
    return acts.length ? '<div class="v3-vw__act" data-head-actions>' + withZalo(acts) + '</div>' : '';
  }
  function whenText(v, kind) {
    if (v.scheduled_at == null) return '';
    var dt = UI.splitDT(v.scheduled_at);
    return ((kind === 'scheduled' || kind === 'pending' ? '' : dt.s + ' ') + (kind === 'overdue' ? T('đã quá giờ') : kind === 'await' ? T('đã qua giờ hẹn') : '')).trim();
  }

  /* Lệnh ghi + câu hỏi lại + sheet: dùng chung cho chi tiết (và mọi nơi cần). Chép nguyên từ màn danh sách cũ.
   * env: { find(id) -> buổi, reload(), setNotice(text), sheet(main|null) }. Trả về { onClick(e) }. */
  function makeActions(ctx, env) {
    var keys = {}, busy = {};
    function keyFor(id, act) { var k = id + ':' + act; if (!keys[k]) keys[k] = API.newKey(); return keys[k]; }
    function lock(id, on) { Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-vw][data-id="' + id + '"]'), function (x) { x.disabled = on; }); }
    function run(v, act, call, okText) {
      if (busy[v.id]) return;
      busy[v.id] = true; lock(v.id, true); env.setNotice('');
      call(keyFor(v.id, act)).then(function (res) {
        busy[v.id] = false; delete keys[v.id + ':' + act]; PF.haptic.success(); UI.toast(okText);
        if (res && res.warning_vi) env.setNotice(res.warning_vi);
        env.reload();
      }, function (e) {
        busy[v.id] = false; PF.haptic.error(); UI.toast(UI.errorText(e));
        if (e && (e.status === 409 || e.status === 404 || e.status === 400)) env.reload(); else lock(v.id, false);
      });
    }

    function feedbackSheet(v) {
      UI.sheet(v.client_name || T('Khách'), function (body, sh) {
        var ids = v.listing_ids || [], titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), key = API.newKey(), saving = false;
        var fields = ids.length ? ids.map(function (id, i) {
          return '<div class="field"><label for="fb-' + esc(id) + '">' + esc(titles[i] || viewedTitle()) + '</label><textarea id="fb-' + esc(id) + '" data-feedback="' + esc(id) + '" maxlength="1000" placeholder="' + esc(T('Khách nói gì về căn này?')) + '"></textarea></div>';
        }).join('') : '<div class="field"><label for="fb-all">' + esc(T('Nhận xét chung')) + '</label><textarea id="fb-all" data-feedback="_all" maxlength="1000" placeholder="' + esc(T('Khách nói gì về căn này?')) + '"></textarea></div>';
        body.innerHTML = '<p class="tn-hint tn-feedback-sheet__intro">' + esc(T('Lưu lại ý kiến của khách để tiện theo dõi sau buổi xem.')) + '</p>' + fields +
          '<p class="form-error" role="alert" data-err hidden></p><div class="sheet__actions"><button type="button" class="btn btn--primary" data-liked>' + esc(T('👍 Khách thích')) + '</button><button type="button" class="btn tn-btn--quiet" data-skip>' + esc(T('Bỏ qua, chỉ ghi đã xem')) + '</button>' +
          (PF.inTelegram() ? '' : '<button type="button" class="btn btn--primary" data-save>' + esc(T('Lưu phản hồi')) + '</button>') + '</div>';
        var err = body.querySelector('[data-err]'), areas = body.querySelectorAll('textarea[data-feedback]');
        function map() { var out = {}; Array.prototype.forEach.call(areas, function (area) { if (area.value.trim()) out[area.getAttribute('data-feedback')] = area.value; }); return out; }
        function dirty() { return Object.keys(map()).length > 0; }
        function teardown() { env.sheet(null); PF.setClosingConfirm(false); App.refreshChrome(); }
        function submit(withFeedback) {
          if (saving) return;
          saving = true; err.hidden = true; PF.haptic.tap();
          var save = body.querySelector('[data-save]'); if (save) save.disabled = true;
          PF.setButtons({ main: { text: T('Lưu phản hồi'), onClick: function () {}, disabled: true, loading: true } });
          API.doneViewing(v.id, withFeedback ? map() : null, key).then(function () {
            PF.haptic.success(); teardown(); sh.close(); UI.toast(T('Đã ghi buổi xem đã diễn ra')); env.reload();
          }, function (e) {
            saving = false; if (save) save.disabled = false; PF.haptic.error(); err.textContent = UI.errorText(e); err.hidden = false;
            env.sheet({ text: T('Lưu phản hồi'), onClick: function () { submit(true); } }); App.refreshChrome();
          });
        }
        function submitLiked() {
          if (saving) return;
          saving = true; err.hidden = true; PF.haptic.tap();
          API.doneViewing(v.id, null, key, true).then(function () {
            PF.haptic.success(); teardown(); sh.close(); UI.toast(T('Đã ghi khách thích')); env.reload();
          }, function (e) {
            saving = false; PF.haptic.error(); err.textContent = UI.errorText(e); err.hidden = false;
          });
        }
        Array.prototype.forEach.call(areas, function (area) { area.addEventListener('input', function () { PF.setClosingConfirm(dirty()); }); });
        body.querySelector('[data-skip]').addEventListener('click', function () { submit(false); });
        body.querySelector('[data-liked]').addEventListener('click', submitLiked);
        var save0 = body.querySelector('[data-save]'); if (save0) save0.addEventListener('click', function () { submit(true); });
        env.sheet({ text: T('Lưu phản hồi'), onClick: function () { submit(true); } }); App.refreshChrome();
        sh.box.querySelector('.icon-btn').addEventListener('click', teardown);
        sh.box.parentNode.addEventListener('click', function (e) { if (e.target === sh.box.parentNode) teardown(); });
        document.addEventListener('keydown', function onEsc(e) { if (e.key === 'Escape') { document.removeEventListener('keydown', onEsc); teardown(); } });
      });
    }
    /* Lịch khách đặt theo buổi: môi giới chọn giờ trong buổi (band_hours do máy chủ tính), "Giờ khác" mở Đổi giờ. */
    function hourSheet(v) {
      UI.sheet(T('Chọn giờ xem'), function (body, sh) {
        var hrs = v.band_hours || [];
        body.innerHTML = '<p class="tn-hint">' + esc(T('{name} · khách chọn buổi {band} ngày {date} (giờ Việt Nam)', { name: v.client_name || T('Khách'), band: bandWord(v.preferred_band), date: UI.fmtDay(UI.dayKey(Number(v.scheduled_at))) })) + '</p>' +
          '<div class="sheet__actions v3-wrap">' + hrs.map(function (t) { return '<button type="button" class="btn btn--primary" data-hour="' + esc(t) + '">' + esc(t) + '</button>'; }).join('') +
          '<button type="button" class="btn" data-other>' + esc(T('Giờ khác')) + '</button></div>';
        body.addEventListener('click', function (e) {
          if (e.target.closest('[data-other]')) { sh.close(); rescheduleSheet(v); return; }
          var btn = e.target.closest('[data-hour]'); if (!btn) return;
          var t = btn.getAttribute('data-hour'); sh.close();
          run(v, 'confirm', function (k) { return API.confirmViewing(v.id, k, t); }, T('Đã xác nhận lịch xem'));
        });
      });
    }
    /* BOOKALL 08/12 (B05): «Chốt giờ và căn» — một giờ cho cả buổi + mỗi căn một ô «Chủ nhà đồng ý» (mặc định tích hết);
     * bỏ tích căn nào thì căn đó thành «Không xem được». Gửi giờ + danh sách căn đã tích lên một lệnh xác nhận. */
    function chotSheet(v) {
      UI.sheet(T('Chốt giờ và căn'), function (body, sh) {
        var hrs = v.band_hours || [], ids = v.listing_ids || [], titles = (v.homes || []), pick = hrs[0] || '', ticks = {};
        ids.forEach(function (id) { ticks[id] = true; });
        function homeTitle(id, i) { var h = (v.homes || []).filter(function (x) { return String(x.id) === String(id); })[0]; return h ? UI.titleText(h.title) + (h.price ? ' · ' + mn(h.price) : '') : ((v.listing_titles || [])[i] || viewedTitle()); }
        function draw() {
          var n = ids.filter(function (id) { return ticks[id]; }).length;
          body.innerHTML = '<p class="tn-hint">' + esc(T('{name} · khách chọn buổi {band} {date} (giờ Việt Nam)', { name: v.client_name || T('Khách'), band: bandWord(v.preferred_band), date: UI.fmtDay(UI.dayKey(Number(v.scheduled_at))) })) + '</p>' +
            (hrs.length ? '<div class="sheet__actions v3-wrap">' + hrs.map(function (t) { return '<button type="button" class="btn ' + (t === pick ? 'btn--primary' : '') + '" data-hour="' + esc(t) + '">' + esc(t) + '</button>'; }).join('') + '</div>' : '') +
            ids.map(function (id, i) {
              return '<label style="display:flex;gap:10px;align-items:center;padding:10px 0;border-top:1px solid var(--b-line);color:var(--b-ink)"><input type="checkbox" data-tick="' + esc(id) + '"' + (ticks[id] ? ' checked' : '') + '>' +
                '<span style="flex:1">' + esc(homeTitle(id, i)) + '</span><small style="color:var(--b-ink-3)">' + T('Chủ nhà đồng ý') + '</small></label>';
            }).join('') +
            '<p class="tn-hint">' + T('Mặc định tích hết các căn. Bỏ tích căn nào thì căn đó thành «Không xem được» (khách thấy trên trang). Một giờ cho các căn đã tích.') + '</p>' +
            '<p class="form-error" role="alert" data-err hidden></p><div class="sheet__actions"><button type="button" class="btn" data-other>' + T('Giờ khác') + '</button><button type="button" class="btn btn--primary" data-ok' + (n ? '' : ' disabled') + '>' + esc(TN('Xác nhận buổi · {n} căn', n)) + '</button></div>';
        }
        draw();
        body.addEventListener('change', function (e) { var c = e.target.closest('[data-tick]'); if (c) { ticks[c.getAttribute('data-tick')] = c.checked; draw(); } });
        body.addEventListener('click', function (e) {
          var hb = e.target.closest('[data-hour]'); if (hb) { pick = hb.getAttribute('data-hour'); draw(); return; }
          if (e.target.closest('[data-other]')) { sh.close(); rescheduleSheet(v); return; }
          if (!e.target.closest('[data-ok]')) return;
          var chosen = ids.filter(function (id) { return ticks[id]; });
          if (!chosen.length) return;
          if (hrs.length && !pick) { var er = body.querySelector('[data-err]'); er.textContent = T('Chọn một giờ trong buổi.'); er.hidden = false; return; }
          sh.close();
          run(v, 'confirm', function (k) { return API.confirmViewingListings ? API.confirmViewingListings(v.id, k, pick, chosen) : API.confirmViewing(v.id, k, pick); }, T('Đã xác nhận lịch xem'));
        });
      });
    }
    function answerHome(v, lid, ok) {
      if (!API.answerViewingListing) { UI.toast(T('Chưa dùng được, hãy cập nhật ứng dụng.')); return; }
      run(v, ok ? 'lok' : 'lno', function (k) { return API.answerViewingListing(v.id, lid, ok, k); }, ok ? T('Đã ghi: xem được cùng buổi') : T('Đã ghi: không xem được'));
    }
    function rescheduleSheet(v) {
      UI.sheet(T('Đổi giờ xem'), function (body, sh) {
        var today = UI.dayKey(Date.now() / 1000), dk = UI.dayKey(Number(v.scheduled_at)); if (dk < today) dk = today;
        body.innerHTML = '<p class="tn-hint">' + esc(T('{name} · giờ hiện tại {datetime} (giờ Việt Nam)', { name: v.client_name || T('Khách'), datetime: UI.fmtDateTime(v.scheduled_at) })) + '</p>' +
          '<div class="field"><label for="rs-d">' + esc(T('Ngày')) + '</label><input id="rs-d" type="date" min="' + esc(today) + '" max="' + esc(U3.addYears(today, 1)) + '" value="' + esc(dk) + '"></div>' +
          '<div class="field"><label for="rs-t">' + esc(T('Giờ')) + '</label><input id="rs-t" type="time" value="' + esc(UI.splitDT(v.scheduled_at).t) + '"></div>' +
          '<p class="form-error" role="alert" data-err hidden></p><div class="sheet__actions"><button type="button" class="btn" data-cancel>' + esc(T('Đóng')) + '</button><button type="button" class="btn btn--primary" data-ok>' + esc(T('Đổi giờ')) + '</button></div>';
        var d = body.querySelector('#rs-d'), t = body.querySelector('#rs-t'), err = body.querySelector('[data-err]'), ok = body.querySelector('[data-ok]'), key = API.newKey();
        U3.nativeDateTime(body);
        function changed() { key = API.newKey(); err.hidden = true; }
        d.addEventListener('input', changed); t.addEventListener('input', changed);
        body.querySelector('[data-cancel]').addEventListener('click', sh.close);
        ok.addEventListener('click', function () {
          if (!d.value || !t.value) { err.textContent = T('Chọn ngày và giờ.'); err.hidden = false; PF.haptic.error(); return; }
          ok.disabled = true; err.hidden = true; PF.haptic.tap(); env.setNotice('');
          API.rescheduleViewing(v.id, d.value, t.value, key).then(function (res) {
            PF.haptic.success(); sh.close(); UI.toast(T('Đã đổi giờ xem'));
            if (res && res.warning_vi) env.setNotice(res.warning_vi);
            env.reload();
          }, function (e) {
            ok.disabled = false; PF.haptic.error(); err.textContent = UI.errorText(e); err.hidden = false;
            if (e && e.status === 409) env.reload();
          });
        });
      });
    }

    function onClick(e) {
      var bt = e.target.closest('[data-vw]'); if (!bt) return false;
      var v = env.find(bt.getAttribute('data-id')); if (!v) return true;
      var act = bt.getAttribute('data-vw');
      PF.haptic.tap();
      if (act === 'lok' || act === 'lno') answerHome(v, bt.getAttribute('data-lid'), act === 'lok');
      else if (act === 'confirm' && (v.listing_ids || []).length > 1) chotSheet(v);
      else if (act === 'confirm') { if (v.preferred_band && (v.band_hours || []).length) hourSheet(v); else run(v, act, function (k) { return API.confirmViewing(v.id, k); }, T('Đã xác nhận lịch xem')); }
      else if (act === 'resched') rescheduleSheet(v);
      else if (act === 'done') feedbackSheet(v);
      else if (act === 'decline') PF.confirm(UI.addressText('Từ chối lịch xem này? Lịch chuyển sang Đã hủy, em vẫn giữ dòng để __ADDRESS__ xem lại.'), function (ok) { if (ok) run(v, act, function (k) { return API.declineViewing(v.id, k); }, T('Đã từ chối lịch xem')); });
      else if (act === 'cancel') PF.confirm(UI.addressText('Hủy lịch xem này? Lịch chuyển sang Đã hủy, em vẫn giữ dòng để __ADDRESS__ xem lại.'), function (ok) { if (ok) run(v, act, function (k) { return API.cancelViewing(v.id, false, k); }, T('Đã hủy lịch xem')); });
      else if (act === 'noshow') PF.confirm(T('Ghi khách không đến? Lịch chuyển sang Đã hủy với ghi chú Khách không đến.'), function (ok) { if (ok) run(v, act, function (k) { return API.cancelViewing(v.id, true, k); }, T('Đã ghi khách không đến')); });
      else if (act === 'rebook') F.open('/viewings/new', { client_id: v.client_id, client_label: v.client_name || T('Khách') });
      else if (act === 'deal' && v.client_id) {
        /* DEALPREFILL (Khanh 01/12): buổi xem đúng một căn thì mang sẵn căn đó sang form (như Ghi kết quả của khách TrueNest);
         * nhiều căn thì để môi giới chọn căn đã chốt. Form tự kiểm căn còn thuộc tài khoản (validateRoutePrefill). */
        var lids = v.listing_ids || [], dargs = { client_id: v.client_id, client_label: v.client_name || T('Khách') };
        if (lids.length === 1) { dargs.listing_id = lids[0]; dargs.listing_ids = [lids[0]]; dargs.listing_labels = (v.listing_titles || [])[0] || ''; }
        F.open('/deals/new', dargs);
      }
      return true;
    }
    return { onClick: onClick };
  }
  function noticeHtml(text) {
    return text ? '<div class="tn-banner tn-banner--warn" role="status">' + I.alert(20) + '<div class="tn-banner__t"><b>' + esc(T('Lưu ý')) + '</b>' + esc(SV(text)) + '</div></div>' : '';
  }

  /* Dòng gọn (mẫu 38): giờ, tên, căn, nhãn trạng thái; không nút, không liên kết lồng; chạm cả dòng mở chi tiết. */
  function row(v, kind) {
    var id = esc(v.id), dt = v.scheduled_at == null ? { t: '—', s: '' } : UI.splitDT(v.scheduled_at), when = whenText(v, kind), fb = feedbackLines(v), target = v.target || '/viewings/' + encodeURIComponent(v.id), oc = outcomeOpen(v, kind);
    if (oc) target = outcomePath(v);
    var homes = v.homes || [], first = homes[0];
    return '<article class="tn-card v3-vw v3-vw--row" role="link" tabindex="0" data-viewing="' + id + '" data-card="' + id + '" data-go="' + esc(target) + '">' +
      '<div class="v3-vw__top">' + homeThumb(first, homes.length > 1 ? homes.length - 1 : 0) + '<span class="v3-vw__tm v3-num">' + esc(dt.t) + '<small>' + esc(dt.s) + '</small></span>' +
      '<div class="v3-vw__b"><b class="v3-vw__who">' + esc(v.client_name || T('Khách')) + (v.source_label ? ' ' + UI.pill(SV(v.source_label), 'soon') : '') + '</b>' +
      (vwTitleLine(v) ? '<span class="v3-vw__sub">' + esc(vwTitleLine(v)) + '</span>' : '') + (first && first.address_short ? '<span class="v3-vw__sub">' + esc(first.address_short) + '</span>' : '') + (channelHint(v) ? '<span class="v3-vw__sub">' + esc(channelHint(v)) + '</span>' : '') + (when ? '<span class="v3-vw__sub">' + esc(when) + '</span>' : '') + '</div>' + (oc ? UI.pill(T('Ghi kết quả'), 'soon', 'clock') : outcomeDone(v, kind) ? UI.pill(T('Đã ghi kết quả'), 'open', 'check') : vwStatusPill(v)) + '</div>' +
      (fb ? '<div class="v3-vw__fb">' + esc(fb) + '</div>' : '') + '</article>';
  }
  function enterToGo(ctx) {
    ctx.el.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter') return;
      var r = e.target.closest && e.target.closest('[role="link"][data-go]');
      if (r) { e.preventDefault(); App.go(r.getAttribute('data-go')); }
    });
  }

  App.route('/viewings', T('Lịch xem'), function (ctx) {
    ctx.el.innerHTML = U3.page(T('Lịch xem'), '<div class="tn-rows v3-addrow-grp" data-vwhead hidden>' + U3.addRow({ to: '/viewings/new', label: TK('Đặt lịch xem', 'Đặt lịch xem|button') }) + '</div><div data-list></div>');
    var list = ctx.el.querySelector('[data-list]'), head = ctx.el.querySelector('[data-vwhead]');
    /* V3FIX 27/11: nút + Đặt lịch chỉ hiện khi đã tải được lịch (có dữ liệu hoặc rỗng); đang tải, lỗi mạng, hết phiên thì ẩn. */
    function showHead(on) { if (head) head.hidden = !on; }
    var requestedTab = String((ctx.query || {}).tab || ''), tab = ['pending', 'upcoming', 'past'].indexOf(requestedTab) >= 0 ? requestedTab : 'upcoming', model = null, handle;
    enterToGo(ctx);
    ctx.el.addEventListener('click', function (e) {
      var tb = e.target.closest('[data-tab],[data-tabgo]');
      if (tb && model) { PF.haptic.select(); tab = tb.getAttribute('data-tab') || tb.getAttribute('data-tabgo'); list.innerHTML = view(); followTab(); window.scrollTo(0, 0); }
    });
    /* WIDE-REFRESH 08/12 (lỗi 3): màn rộng, khung phải đang mở một buổi xem mà tab mới không có dòng đó -> mở ngay dòng đầu
     * của tab mới (hoặc đóng khung khi tab rỗng); trước đây khung giữ buổi của tab cũ. Điện thoại: danh sách là trang trên
     * cùng (App.current() === '/viewings') nên không làm gì. Form (/viewings/new) không bị đóng. */
    function followTab() {
      var cur = App.current();
      if (!/^\/(viewings\/(?!new$)[^/]+(\/outcome)?|pick\/[^/]+)$/.test(cur)) return;
      var rows = list.querySelectorAll('[data-viewing][data-go]');
      for (var i = 0; i < rows.length; i++) if (rows[i].getAttribute('data-go') === cur) return;
      if (rows.length && App.goFromList) App.goFromList(rows[0].getAttribute('data-go'));
      else if (App.showListOnly) App.showListOnly('/viewings');
    }

    function sec(title, n) { return UI.sec(title, '<span class="tn-sec__n">' + n + '</span>'); }
    /* EMPTYCODE 13/12: tab trống mà tab khác còn dữ liệu -> màn trống kiểu `tab` + nút sang tab đầu tiên có dữ liệu (không tự mở tab). */
    function tabName(k) { return k === 'upcoming' ? T('Sắp tới') : k === 'pending' ? T('Chờ chốt') : TK('Đã xem', 'Đã xem|tab'); }
    function tabCount(k) { return k === 'upcoming' ? model.sched.length : k === 'pending' ? model.pend.length : model.aw.length + model.past.length; }
    function tabEmpty(here, title, text) {
      var go = ['upcoming', 'pending', 'past'].filter(function (k) { return k !== here && tabCount(k) > 0; })[0], n = go ? tabCount(go) : 0;
      var label = go === 'pending' ? T('Xem Chờ chốt ({n})', { n: n }) : go ? T('Xem {tab} ({n})', { tab: tabName(go), n: n }) : '';
      return U3.empty({ kind: 'tab', icon: 'calendar', title: title, text: text, btn: go ? { label: label, attrs: 'data-tabgo="' + go + '"' } : null });
    }
    function view() {
      var m = model, today = UI.dayKey(Date.now() / 1000);
      var tabs = [['upcoming', T('Sắp tới'), m.sched.length], ['pending', T('Chờ chốt'), m.pend.length], ['past', TK('Đã xem', 'Đã xem|tab'), m.aw.length + m.past.length]];
      var h = '<div class="v3-seg" role="tablist" aria-label="' + esc(T('Lịch xem')) + '">' + tabs.map(function (t) {
        return '<button type="button" role="tab" data-tab="' + t[0] + '" aria-selected="' + (tab === t[0] ? 'true' : 'false') + '">' + t[1] + ' ' + t[2] + '</button>';
      }).join('') + '</div>';
      if (tab === 'pending') {
        h += m.pend.length ? sec(UI.addressText('Chờ __ADDRESS__ xác nhận'), TN('{n} lịch', m.pend.length)) + '<div class="tn-list">' +
          m.pend.map(function (v) { return row(v, m.kind[v.id]); }).join('') + '</div>' : tabEmpty('pending', T('Không có lịch chờ xác nhận'), UI.addressText('Lịch cần __ADDRESS__ xác nhận giờ sẽ hiện ở đây.'));
      } else if (tab === 'past') {
        if (m.aw.length) h += sec(T('Chưa ghi kết quả'), TN('{n} lịch', m.aw.length)) + '<div class="tn-list">' + m.aw.map(function (v) { return row(v, 'await'); }).join('') + '</div>';
        if (m.past.length) h += sec(T('Đã qua'), TN('{n} lịch', m.past.length)) + '<div class="tn-list">' + m.past.map(function (v) { return row(v, m.kind[v.id]); }).join('') + '</div>';
        if (!m.aw.length && !m.past.length) h += tabEmpty('past', T('Chưa có buổi xem nào đã qua'), UI.addressText('Qua giờ hẹn, buổi xem chuyển sang đây để __ADDRESS__ ghi kết quả.'));
      } else {
        var groups = [], idx = {};
        m.sched.forEach(function (v) {
          var k = UI.dayKey(Number(v.scheduled_at));
          if (!(k in idx)) { idx[k] = groups.length; groups.push({ k: k, items: [] }); }
          groups[idx[k]].items.push(v);
        });
        groups.forEach(function (g) {
          h += sec(g.k === today ? T('{day} · Hôm nay', { day: UI.fmtDay(g.k) }) : UI.fmtDay(g.k), TN('{n} buổi', g.items.length)) + '<div class="tn-list">' + g.items.map(function (v) { return row(v, 'scheduled'); }).join('') + '</div>';
        });
        if (!groups.length) h += tabEmpty('upcoming', T('Không có lịch sắp tới'), m.pend.length ? UI.addressText('Có {n} lịch khách đặt đang chờ __ADDRESS__ xác nhận. Xác nhận xong, lịch chuyển sang đây.', { n: m.pend.length }) : T('Lịch đã hẹn với khách sẽ hiện ở đây, xếp theo ngày.'));
      }
      return h;
    }
    handle = UI.load(list, function () { return API.viewings('all'); }, function (data) {
      var nowSec = Date.now() / 1000;
      var all = (data.viewings || []).slice(), aw = (data.awaiting_feedback || []).slice().sort(function (a, b) { return Number(b.scheduled_at) - Number(a.scheduled_at); }), awaiting = {};
      /* OUTCOMEUI: buổi TrueNest đã ghi đủ kết quả rời "Chưa ghi kết quả" sang "Đã qua" (máy chủ vẫn xếp nó vào chờ phản hồi). */
      aw = aw.filter(function (v) { return !(v.truenest === true && v.outcome_open === false); });
      aw.forEach(function (v) { awaiting[v.id] = true; });
      var kind = {};
      all.forEach(function (v) { kind[v.id] = kindOf(v, awaiting, nowSec); });
      /* Q5: scheduled đã qua giờ mà máy chủ không xếp vào chờ phản hồi -> Đã xem › Đã qua (khớp upcoming/past của máy chủ và bot). */
      var vs = all.filter(function (v) { return !awaiting[v.id] && !answeredOnly(v) && (v.status === 'pending' || (v.status === 'scheduled' && Number(v.scheduled_at) >= nowSec)); })
        .sort(function (a, b) { return Number(a.scheduled_at) - Number(b.scheduled_at); });
      var inVs = {}; vs.forEach(function (v) { inVs[v.id] = true; });
      var past = all.filter(function (v) { return !awaiting[v.id] && !inVs[v.id] && (v.status === 'done' || v.status === 'cancelled' || v.status === 'scheduled'); })
        .sort(function (a, b) { return Number(b.scheduled_at) - Number(a.scheduled_at); });
      if (!vs.length && !aw.length && !past.length) { model = null; return ''; }
      model = {
        pend: vs.filter(function (v) { return v.status === 'pending'; }),
        sched: vs.filter(function (v) { return v.status !== 'pending'; }), aw: aw, past: past, kind: kind
      };
      return view();
    }, {
      what: 'lịch xem', skeleton: skeleton(), errorHtml: U3.loadError('lịch xem'),
      /* DUPBTN 07/12: rỗng (model null) -> khối rỗng đã có nút Đặt lịch xem, ẩn nút đầu trang. */
      onData: function () { showHead(!!model); }, onError: function () { showHead(false); },
      empty: U3.empty({ kind: 'first', icon: 'calendarPlus', title: T('Chưa có lịch xem nào'), text: T('Khi khách muốn xem căn, đặt lịch ở đây hoặc ngay trên thẻ căn. Bot sẽ nhắc trước giờ hẹn.'),
        btn: { to: '/viewings/new', label: TK('Đặt lịch xem', 'Đặt lịch xem|button'), icon: 'plus' } })
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- /viewings/:id (QA1 C2): chi tiết + bộ nút ba cấp trong nội dung (không nút đáy).
   * Đăng ký SAU /viewings/new (router khớp theo thứ tự). Bốn trạng thái: tải (skeleton), không tìm thấy (empty), lỗi mạng (Thử lại), 401 (UI.errorState). */
  App.route('/viewings/:id', T('Buổi xem'), function (ctx) {
    var vid = ctx.params.id;
    ctx.el.innerHTML = U3.page(T('Buổi xem'), '<div data-notice></div><div data-detail></div>', 'v3-vwdetail');
    var box = ctx.el.querySelector('[data-detail]'), notice = ctx.el.querySelector('[data-notice]');
    var cur = null, sheetMain = null, handle, openedSheet = false;
    var acts = makeActions(ctx, {
      find: function (id) { return cur && String(cur.id) === String(id) ? cur : null; },
      reload: function () { handle.reload(); },
      setNotice: function (t) { notice.innerHTML = noticeHtml(t); },
      sheet: function (m) { sheetMain = m; App.refreshChrome(); }
    });
    ctx.el.addEventListener('click', function (e) {
      var copy = e.target.closest('[data-copy-notice]');
      if (copy && cur && cur.time_notice_text) {
        var ch = cur.contact_channel === 'call' ? 'SMS' : channelName(cur);
        navigator.clipboard.writeText(cur.time_notice_text).then(function () { PF.haptic.success(); UI.toast(T('Đã chép. Dán vào {channel} gửi khách nhé.', { channel: ch })); }, function () { PF.haptic.error(); UI.toast(UI.addressText('Chưa chép được, __ADDRESS__ giữ và chọn tin bên dưới.') + '\n' + cur.time_notice_text); });
        return;
      }
      var link = e.target.closest('[data-contact-link]');
      if (link) { PF.openLink(link.getAttribute('data-contact-link')); return; }
      acts.onClick(e);
    });
    function detail(v, kind) {
      var homes = v.homes || [], fb = feedbackLines(v), dt = UI.splitDT(v.scheduled_at);
      var who = esc(v.client_name || T('Khách'));
      var name = v.client_id ? '<a class="v3-link" href="' + U3.href('/clients/' + encodeURIComponent(v.client_id)) + '" data-go="/clients/' + esc(encodeURIComponent(v.client_id)) + '">' + who + '</a>' : who;
      var when = whenText(v, kind), wide = ' style="grid-column:1/-1"';
      return '<article class="tn-card v3-vwd" data-viewing-detail="' + esc(v.id) + '"><div class="v3-vwd__top"><div class="v3-vw__b"><b class="v3-vwd__who">' + name + '</b>' +
        (when ? '<span class="v3-vw__sub">' + esc(when) + '</span>' : '') + '</div>' + vwStatusPill(v) + '</div>' +
        '<div class="v3-vwd__facts"><div><span>' + esc(T('Giờ hẹn')) + '</span><b>' + esc(dt.t + ' · ' + dt.s) + '</b></div><div><span>' + esc(T('Số căn')) + '</span><b>' + (v.listing_ids || []).length + '</b></div>' +
        (homes.length || (v.listing_ids || []).length ? '</div><div class="v3-vwd__facts" style="border:0;margin-top:6px;padding-top:0"><div' + wide + '><span>' + esc(T('Căn sẽ xem')) + '</span></div></div>' + homesList(v, homes) + '<div class="v3-vwd__facts" style="border:0;margin-top:6px;padding-top:0">' : '<div' + wide + '><span>' + esc(T('Căn sẽ xem')) + '</span><b>' + esc(T('Chưa gắn căn')) + '</b></div>') +
        (v.contact_channel ? '<div' + wide + '><span>' + esc(T('Liên hệ')) + '</span><b>' + esc(channelHint(v)) + '</b>' + (v.contact_link && v.contact_channel !== 'call' ? (zaloInActs(v, kind) ? '' : '<button type="button" class="tn-btn tn-btn--soft v3-vwd__contact" data-contact-link="' + esc(v.contact_link) + '">' + esc(T('Nhắn {channel}', { channel: channelName(v) })) + '</button>') : (!v.contact_link ? '<small>' + esc(UI.addressText('Số hiện sau khi __ADDRESS__ xác nhận giờ')) + '</small>' : '')) + '</div>' : '') +
        (clean(v.notes) ? '<div' + wide + '><span>' + esc(T('Ghi chú')) + '</span><b>' + esc(clean(v.notes)) + '</b></div>' : '') +
        (fb ? '<div' + wide + '><span>' + esc(T('Phản hồi')) + '</span><b>' + esc(fb) + '</b></div>' : '') + '</div>' + (v.time_notice_text && v.contact_channel ? '<button type="button" class="tn-btn tn-btn--soft v3-vwd__copy" data-copy-notice>' + esc(T('📋 Chép tin gửi {channel}', { channel: v.contact_channel === 'call' ? 'SMS' : channelName(v) })) + '</button>' : '') + actionsHtml(v, kind) + '</article>';
    }
    handle = UI.load(box, function () { return API.viewings('all'); }, function (data) {
      var nowSec = Date.now() / 1000, awaiting = {}, v = null;
      (data.awaiting_feedback || []).forEach(function (x) { awaiting[x.id] = true; });
      (data.viewings || []).concat(data.awaiting_feedback || []).forEach(function (x) { if (!v && String(x.id) === String(vid)) v = x; });
      cur = v;
      if (v) setTimeout(function () { upgradeHomes(box, v.homes || []); }, 0);
      /* BOOKALL: nút «Chốt giờ và căn» của tin bot mở thẳng sheet (?sheet=confirm), chỉ khi buổi còn chờ và có từ 2 căn. */
      if (v && String((ctx.query || {}).sheet || '') === 'confirm' && v.status === 'pending' && (v.listing_ids || []).length > 1 && !openedSheet) {
        openedSheet = true; setTimeout(function () { var b = box.querySelector('[data-vw="confirm"]'); if (b) b.click(); }, 0);
      }
      return v ? detail(v, kindOf(v, awaiting, nowSec)) : '';
    }, {
      what: 'buổi xem', skeleton: UI.skWrap(UI.sb('100%', 160, 'border-radius:16px;margin-top:12px')), errorHtml: U3.loadError('buổi xem'),
      empty: UI.msg('search', T('Không tìm thấy buổi xem'), esc(T('Buổi xem này có thể đã bị xóa hoặc không thuộc tài khoản đang đăng nhập.')),
        goLink('/viewings', esc(T('Về lịch xem'))), 'alert')
    });
    return { buttons: function () { return sheetMain ? { main: sheetMain } : {}; } };
  });
})();
