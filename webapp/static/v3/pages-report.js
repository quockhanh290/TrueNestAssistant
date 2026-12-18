/* TrueNest v3: báo cáo hiệu quả một căn (LISTINGREPORT L4, đặc tả docs/spec/listingreport-2026-12-11.md).
 *   - thẻ «Hiệu quả của căn» (màn A) trong chi tiết căn: window.TrueNestReport.mountCard(slot, listingId);
 *   - màn /listings/:id/report (màn B, startapp lr_<mã>): 6 ô, gợi ý, liên hệ theo kênh, nguồn, theo ngày, từng khách, «Vì sao chưa ai xem?».
 * Mẫu duyệt 11–12/12: ui/mock-listingreport-2026-12-11/ (ảnh 01–10, 15, m11–m14). Máy chủ trả số và mã; ở đây chỉ ghép câu.
 * Màu chỉ qua token (tokens.css + report3.css). Không gọi mạng hay đọc đối tượng Telegram ở đây: API qua api2.js, nền tảng qua PF. */
(function (root) {
  'use strict';
  var U3 = root.TrueNestUI3, UI = root.TrueNestUI, API = root.TrueNestAPI, App = root.TrueNestApp, PF = root.TrueNestPlatform;
  if (!U3 || !UI || !API || !App) return;
  var I = UI.ICON, esc = UI.esc, T = UI.T, TN = UI.TN || function (vi, n) { return vi.replace('{n}', n); };

  /* Câu nhãn C Khanh duyệt nguyên văn 12/12: đặt false thì ẩn lại (một dòng). */
  var T2_REASON_APPROVED = true;        /* câu lý do của gợi ý «mang N lượt xem nhưng chưa ai liên hệ» (a, b, c) */
  var DATA_SINCE_NOTE_APPROVED = true;  /* ghi chú dữ liệu cũ ở mục Nguồn lượt xem */

  var DEFAULT_RANGE = '30d';
  var RANGES = [['7d', '7 ngày'], ['30d', '30 ngày'], ['all', 'Tất cả']];
  /* Sáu ô, đúng thứ tự mẫu PA A: [khoá API, icon, màu nhấn, nhãn]. */
  var TILES = [['sent', 'send', 'blue', 'Đã gửi'], ['views', 'eye', 'orange', 'Lượt xem'], ['contacts', 'phone', 'purple', 'Liên hệ'],
    ['viewings', 'calendar', 'teal', 'Lịch xem'], ['deals', 'check', 'green', 'Chốt thuê'], ['truenest', 'userCheck', 'red', 'TrueNest']];
  var CHANNEL_NAME = { phone: 'Gọi', zalo: 'Zalo', telegram: 'Telegram', whatsapp: 'WhatsApp' };
  var CHANNEL_COLOR = { phone: '--brand-call', zalo: '--brand-zalo', telegram: '--brand-tg', whatsapp: '--brand-wa' };
  var SRC_NAME = { zalo: 'Zalo', facebook: 'Facebook', telegram: 'Telegram', whatsapp: 'WhatsApp', google: 'Google', m: 'Trang cá nhân', direct: 'Mở trực tiếp', truenest: 'TrueNest', unknown: 'Không rõ' };
  var SRC_COLOR = { zalo: '--brand-zalo', facebook: '--acc-blue', telegram: '--brand-tg', whatsapp: '--brand-wa', google: '--acc-orange', m: '--b-primary', direct: '--b-primary', truenest: '--acc-red', unknown: '--b-ink-3' };
  /* Thứ tự gợi ý (Khanh Q5 11/12): nguồn liên hệ nhiều nhất (T3) -> nguồn nhiều lượt xem mà 0 liên hệ (T2) -> khách chưa xem sau 3 ngày (T1). */
  var TIP_RANK = { best_src: 0, src_no_contact: 1, unseen: 2 };
  var TIP_ICON = { best_src: 'target', src_no_contact: 'alert', unseen: 'clock' };
  var TIPS_MAX = 3;

  function num(x) { var n = Number(x); return isFinite(n) ? n : 0; }
  function srcName(k) { return T(SRC_NAME[k] || SRC_NAME.unknown); }
  function chName(k) { return T(CHANNEL_NAME[k] || k); }
  function dot(color) { return '<i class="lr-dot" style="background:var(' + color + ')"></i>'; }
  /* 'YYYY-MM-DD' -> 'dd/mm' (ngày dd/mm cả tiếng Anh, Khanh 12/12). */
  function ddmm(day) { var m = /^\d{4}-(\d{2})-(\d{2})/.exec(String(day || '')); return m ? m[2] + '/' + m[1] : ''; }
  /* Câu có chữ đậm: giá trị trong `bold` được bọc \u0001..\u0002 trước khi dịch + esc, rồi đổi thành <b>. */
  function sentence(vi, slots, bold) {
    var s = {}, k;
    for (k in slots) s[k] = slots[k];
    (bold || []).forEach(function (b) { s[b] = '\u0001' + s[b] + '\u0002'; });
    return esc(UI.addressText(vi, s)).replace(/\u0001/g, '<b>').replace(/\u0002/g, '</b>');
  }
  function priceLine(text) {
    var s = String(text || '');
    if (UI.lang && UI.lang() === 'en') s = s.replace(/(\d+),(\d)/g, '$1.$2').replace(/(\d)\s*tr\b/g, '$1M');
    return s;
  }
  function icon(name, size) { return I[name] ? I[name](size || 18) : ''; }

  /* ------------------------------------------------------------------ gợi ý (T3 -> T2 -> T1) */
  function sortedTips(tips) {
    return (tips || []).filter(function (t) { return TIP_RANK.hasOwnProperty(t.kind); })
      .sort(function (a, b) { return TIP_RANK[a.kind] - TIP_RANK[b.kind]; }).slice(0, TIPS_MAX);
  }
  /* Câu lý do của T2: giá cao hơn thị trường > ít ảnh > ghi rõ giá (luật của máy chủ), câu duyệt 12/12. */
  function t2Reason(t) {
    if (!T2_REASON_APPROVED) return '';
    if (t.reason === 'price' && t.pct != null) return ' ' + esc(T('Giá đang cao hơn thị trường khoảng {p}%.', { p: num(t.pct) }));
    if (t.reason === 'photos' && t.count != null) return ' ' + esc(T('Căn mới có {n} ảnh, thêm ảnh để khách thấy rõ căn.', { n: num(t.count) }));
    if (t.reason === 'state_price') return ' ' + esc(T('Bài đăng {src} nên ghi rõ giá và thêm ảnh.', { src: srcName(t.src) }));
    return '';
  }
  function tipText(t) {
    if (t.kind === 'best_src') {
      return sentence('Khách xem qua {src} liên hệ nhiều nhất: {x} trên {n} lượt xem. Gửi căn này cho khách qua {src} trước.',
        { src: srcName(t.src), x: num(t.contacts), n: num(t.views) }, ['src']);
    }
    if (t.kind === 'src_no_contact') {
      return sentence('{src} mang {n} lượt xem nhưng chưa ai liên hệ.', { src: srcName(t.src), n: num(t.views) }, ['src']) + t2Reason(t);
    }
    return sentence('{n} khách chưa xem link sau 3 ngày. Nhắc lại họ.', { n: num(t.n) }, ['n']);
  }
  function tipHtml(t) { return '<div class="lr-tip" data-lr-tip="' + esc(t.kind) + '">' + icon(TIP_ICON[t.kind], 18) + '<span>' + tipText(t) + '</span></div>'; }

  /* ------------------------------------------------------------------ 6 ô */
  function tiles(t, locked) {
    t = t || {};
    return '<div class="lr-oa' + (locked ? ' lr-lock' : '') + '" data-lr-tiles>' + TILES.map(function (x) {
      var v = t[x[0]], lk = v == null;
      return '<div data-lr-tile="' + x[0] + '"' + (lk ? ' class="lk" aria-hidden="true"' : '') + '><span class="h">' + UI.tile(x[1], x[2], 22, 13) + '<span>' + esc(T(x[3])) + '</span></span>' +
        '<b>' + (lk ? '00' : esc(num(v.value))) + '</b></div>';
    }).join('') + '</div>';
  }
  function lockBlock() {
    return '<div class="lr-card" data-lr-lock><div class="lr-over">' + icon('lock', 26).replace('<svg', '<svg class="lk"') +
      '<p>' + esc(T('Xem lịch xem, chốt thuê, khách TrueNest giới thiệu, liên hệ theo kênh và nguồn lượt xem của căn này.')) + '</p>' +
      '<button type="button" class="lr-btn" data-go="/profile/upgrade">' + esc(T('Xem gói Premium')) + '</button></div></div>';
  }
  function premiumChip() { return '<span class="lr-pchip" data-lr-chip>' + icon('crown', 13) + esc(T('Premium')) + '</span>'; }
  function emptyBlock() {
    return '<div class="lr-card" data-lr-empty><div class="lr-empty"><b>' + esc(T('Chưa gửi căn này cho khách nào')) + '</b>' +
      esc(UI.addressText('Gửi căn cho khách hợp để xem ai xem link, ai liên hệ __ADDRESS__.')) + '</div></div>';
  }
  function isEmpty(d) {
    var t = d.tiles || {};
    return !d.cold && !num(t.sent && t.sent.value) && !num(t.views && t.views.value);
  }

  /* ------------------------------------------------------------------ thẻ A trong chi tiết căn */
  function cardSec(right) { return '<div class="lr-sec"><b>' + esc(T('Hiệu quả của căn')) + '</b>' + (right || '') + '</div>'; }
  function cardHtml(id, d) {
    if (d.locked) return cardSec(premiumChip()) + (isEmpty(d) ? emptyBlock() : tiles(d.tiles, true) + lockBlock());
    var more = '<span class="lr-more" data-lr-range>' + esc(T('30 ngày qua')) + '</span>';
    if (isEmpty(d)) return cardSec(more) + emptyBlock();
    var first = sortedTips(d.tips)[0], to = '/listings/' + id + '/report';
    return cardSec(more) + tiles(d.tiles, false) +
      '<a class="lr-card lr-go" data-lr-go href="' + U3.href(to) + '" data-go="' + esc(to) + '">' + (first ? tipHtml(first) : '') +
      '<div class="lr-foot"><span>' + esc(T('Xem chi tiết')) + '</span>' + icon('chevron', 16) + '</div></a>';
  }
  function cardSkeleton() {
    var cell = '<div class="lr-sk"></div>';
    return UI.skWrap(cardSec('') + '<div class="lr-sk-grid">' + cell + cell + cell + cell + cell + cell + '</div>');
  }
  function cardError(e) {
    var gone = e && e.status === 401;
    return cardSec('') + '<div class="lr-card lr-err" role="alert" data-lr-error>' + '<span>' +
      esc(gone ? UI.sessionExpiredText(e) : T('Chưa tải được trang. Kiểm tra mạng rồi thử lại.')) + '</span>' +
      (gone ? '' : '<button type="button" class="tn-btn tn-btn--soft" data-retry>' + esc(T('Thử lại')) + '</button>') + '</div>';
  }
  function mountCard(slot, id) {
    slot.setAttribute('data-lr-card', '');
    return UI.load(slot, function () { return API.listingReport(id, DEFAULT_RANGE); }, function (d) { return cardHtml(id, d); },
      { what: T('báo cáo căn'), skeleton: cardSkeleton(), errorHtml: cardError });
  }

  /* ------------------------------------------------------------------ màn B: các mục */
  function sec(title, right) { return '<div class="lr-sec"><b>' + esc(title) + '</b>' + (right ? '<span class="lr-more" style="color:var(--b-ink-3)">' + esc(right) + '</span>' : '') + '</div>'; }

  function donut(rows, total) {
    var R = 46, W = 16, C = 2 * Math.PI * R, gap = 3, off = 0, segs = '';
    rows.filter(function (c) { return c.n > 0; }).forEach(function (c) {
      var len = C * c.n / total - gap;
      segs += '<circle r="' + R + '" cx="60" cy="60" fill="none" stroke="var(' + CHANNEL_COLOR[c.channel] + ')" stroke-width="' + W + '" stroke-dasharray="' + len.toFixed(1) + ' ' + (C - len).toFixed(1) +
        '" stroke-dashoffset="' + (-off).toFixed(1) + '" data-ch="' + c.channel + '"></circle>';
      off += C * c.n / total;
    });
    return '<svg class="lr-donut" viewBox="0 0 120 120" role="img" aria-label="' + esc(T('Liên hệ theo kênh')) + '"><g transform="rotate(-90 60 60)">' + segs + '</g>' +
      '<text x="60" y="58" text-anchor="middle" class="n">' + total + '</text><text x="60" y="76" text-anchor="middle" class="u">' + esc(T('lượt')) + '</text></svg>';
  }
  function channelsSection(d) {
    var rows = (d.by_channel || []).filter(function (c) { return CHANNEL_NAME[c.channel]; }).map(function (c) { return { channel: c.channel, n: num(c.n) }; });
    var total = rows.reduce(function (a, c) { return a + c.n; }, 0);
    if (!total) return '';
    var clients = num(d.tiles && d.tiles.contacts && d.tiles.contacts.clients);
    return '<div data-lr-channels>' + sec(T('Liên hệ theo kênh'), T('{n} lượt · {k} khách', { n: total, k: clients })) +
      '<div class="lr-card lr-chk"><div class="lr-dn">' + donut(rows, total) + '<div class="lg">' + rows.map(function (c) {
        return '<div>' + dot(CHANNEL_COLOR[c.channel]) + '<span>' + esc(chName(c.channel)) + '</span><b>' + c.n + '</b></div>';
      }).join('') + '</div></div></div></div>';
  }
  function tipsSection(d) {
    var tips = sortedTips(d.tips);
    return tips.length ? '<div data-lr-tips>' + sec(UI.addressText('Gợi ý cho __ADDRESS__')) + '<div class="lr-card lr-tips">' + tips.map(tipHtml).join('') + '</div></div>' : '';
  }
  function sourcesSection(d) {
    var rows = d.sources || [];
    if (!rows.length) return '';
    var max = rows.reduce(function (a, s) { return Math.max(a, num(s.views)); }, 1);
    var body = rows.map(function (s) {
      var color = SRC_COLOR[s.src] || SRC_COLOR.unknown, c = num(s.contacts);
      return '<div class="lr-srow" data-lr-src="' + esc(s.src) + '"><span class="l">' + dot(color) + esc(srcName(s.src)) + '</span><span class="v">' +
        esc(c ? T('{n} xem · {k} liên hệ', { n: num(s.views), k: c }) : T('{n} xem · chưa liên hệ', { n: num(s.views) })) + '</span>' +
        '<span class="lr-bar"><i style="width:' + Math.round(num(s.views) * 100 / max) + '%;background:var(' + color + ')"></i></span></div>';
    }).join('');
    var since = d.data_since && d.data_since.sources;
    var note = DATA_SINCE_NOTE_APPROVED && since && d.first_day && String(d.first_day) < String(since)
      ? '<p class="lr-hint" data-lr-since>' + esc(T('Nguồn lượt xem và liên hệ theo kênh có từ {date}. Trước ngày đó chỉ có tổng lượt xem.', { date: ddmm(since) })) + '</p>' : '';
    return '<div data-lr-sources>' + sec(T('Nguồn lượt xem')) + '<div class="lr-card lr-src">' + body + '</div>' + note + '</div>';
  }
  function dailySection(d) {
    var days = d.daily || [], t = d.tiles || {}, views = num(t.views && t.views.value);
    if (!views || !days.length) return '';
    var mx = days.reduce(function (a, x) { return Math.max(a, num(x.views)); }, 1);
    var mid = days[Math.floor(days.length / 2)];
    return '<div data-lr-daily>' + sec(T('Lượt xem theo ngày')) + '<div class="lr-card lr-chart"><div class="sum"><span><b>' + views + '</b>' + esc(T('lượt xem')) + '</span>' +
      '<span><b>' + num(t.views.clients_seen) + '</b>' + esc(T('khách xem')) + '</span><span><b>' + num(t.contacts && t.contacts.value) + '</b>' + esc(T('lượt liên hệ')) + '</span></div>' +
      '<div class="bars">' + days.map(function (x) { var v = num(x.views); return '<i class="' + (v ? '' : 'z') + '" style="height:' + Math.max(3, Math.round(v * 100 / mx)) + '%"></i>'; }).join('') + '</div>' +
      '<div class="ax"><span>' + esc(ddmm(days[0].day)) + '</span><span>' + esc(ddmm(mid.day)) + '</span><span>' + esc(T('hôm nay')) + '</span></div></div></div>';
  }
  /* Logo TrueNest 16 px cạnh tên khách TrueNest giới thiệu (Khanh 11/12), màu qua token, aria-label thay chữ. */
  function logo() {
    return '<svg class="lr-logo" viewBox="0 0 64 64" role="img" aria-label="' + esc(T('Khách TrueNest giới thiệu')) + '"><rect width="64" height="64" rx="16" fill="var(--b-primary)"/>' +
      '<g transform="translate(32 32) scale(0.904) translate(-32 -32)" fill="none" stroke="var(--b-on-primary)" stroke-linecap="round" stroke-linejoin="round">' +
      '<path d="M12 22 L32 8 L52 22" stroke-width="5.5"/><path d="M14.1 32.5 Q32 37.5 49.9 32.5" stroke-width="4.5"/>' +
      '<path d="M16.2 43 Q32 48 47.8 43" stroke-width="4.5" opacity=".82"/><path d="M18.3 53.5 Q32 58.5 45.7 53.5" stroke-width="4.5" opacity=".64"/></g></svg>';
  }
  var STATE = { closed: ['Đã chốt', 'won'], contacted: ['Đã liên hệ', ''], seen: ['Đã xem', ''], unseen: ['Chưa xem', ''] };
  function clientRow(c) {
    var label, cls = '';
    if (c.state === 'viewing') { label = T('Xem {date}', { date: UI.fmtDate(num(c.viewing_at)) }); cls = 'vw'; }
    else { var st = STATE[c.state] || STATE.unseen; label = T(st[0]); cls = st[1]; }
    var parts = [T('Đã gửi {date}', { date: UI.fmtDate(num(c.sent_at)) })];
    if (num(c.opens) > 0) parts.push(TN('mở {n} lần', num(c.opens)));
    if ((c.channels || []).length) parts.push(c.channels.map(chName).join(', '));
    var to = '/clients/' + encodeURIComponent(String(c.client_id));
    return '<a href="' + U3.href(to) + '" data-go="' + esc(to) + '" data-lr-client="' + esc(c.client_id) + '">' + UI.avatar(c.name, 40) +
      '<span class="b"><b>' + esc(c.name || '') + (c.truenest ? logo() : '') + '</b><small>' + esc(parts.join(' · ')) + '</small></span>' +
      '<span class="r"><span class="lr-st ' + cls + '">' + esc(label) + '</span></span>' + icon('chevron', 16) + '</a>';
  }
  function clientsSection(d) {
    var rows = d.clients || [];
    if (!rows.length) return '';
    return '<div data-lr-clients>' + sec(T('Từng khách ({n})', { n: rows.length })) + '<div class="lr-cl">' + rows.map(clientRow).join('') + '</div>' +
      '<p class="lr-note" data-lr-note>' + esc(T('Nguồn «Không rõ»: khách mở link mà không biết từ ứng dụng nào.')) + '</p></div>';
  }

  /* ------------------------------------------------------------------ «Vì sao chưa ai xem?» (mục E) */
  function bedsLabel(f) { var b = num(f.bedrooms); return b > 0 ? b + 'PN' : ''; }
  /* Mỗi gợi ý: [biểu tượng, tiêu đề (html), dòng phụ, nhãn nút, đích | hành động]. Câu đã duyệt nguyên văn (README m12–m14, Q7). */
  function fixModel(f, id) {
    var edit = '/listings/' + id + '/edit';
    switch (f.kind) {
      case 'price':
        return ['chart', sentence('Giá {price} cao hơn thị trường {p}%', { price: UI.fmtMoney(num(f.price)), p: num(f.pct) }, ['price', 'p']),
          T('Giá giữa của {n} căn {beds} tương tự ở {district} là {median}.', { n: num(f.n), beds: bedsLabel(f), district: f.district || '', median: UI.fmtMoney(num(f.median)) }).replace(/\s{2,}/g, ' '),
          T('Sửa giá'), { to: edit }];
      case 'photos':
        return ['camera', sentence('Mới có {n} ảnh', { n: num(f.count) }, ['n']),
          T('Thêm ảnh phòng ngủ, bếp, view để khách thấy rõ căn.'), T('Thêm ảnh'), { to: edit }];
      case 'send':
        return ['users', sentence('{n} khách của __ADDRESS__ có nhu cầu phù hợp nhưng chưa được gửi căn này', { n: num(f.n) }, ['n']),
          T('Ngân sách và khu vực khớp với căn.'), T('Gửi cho {n} khách', { n: num(f.n) }), { to: '/listings/' + id + '/clients' }];
      case 'missing':
        return ['pencil', sentence('Còn thiếu {fields}', { fields: (f.labels && f.labels.length ? f.labels : f.fields || []).map(function (x) { var t = T(x); return t.charAt(0).toLowerCase() + t.slice(1); }).join(', ') }, ['fields']),
          T('Điền đủ để khách so được căn này với căn khác.'), T('Sửa thông tin'), { to: edit }];
      case 'stale':
        return ['clock', sentence('Lần cuối xác nhận còn trống {n} ngày trước', { n: num(f.days) }, ['n']),
          T('Xác nhận lại để khách biết căn vẫn còn.'), T('Xác nhận còn trống'), { act: 'confirm' }];
      case 'hidden':
        return ['eye', sentence('Căn đang {word} khỏi trang cá nhân', { word: T('ẩn') }, ['word']),
          UI.addressText('Khách mở trang của __ADDRESS__ không thấy căn này.'), T('Hiện lại trên trang'), { act: 'unhide' }];
      case 'seen_not_tapped':
        return ['alert', sentence('Thẻ căn hiện {n} lần trên trang nhưng chưa ai bấm', { n: num(f.seen) }, ['n']),
          T('Thử đổi ảnh bìa hoặc ghi giá rõ hơn.'), T('Đổi ảnh bìa'), { to: edit }];
    }
    return null;
  }
  function fixHtml(f, id) {
    var m = fixModel(f, id);
    if (!m) return '';
    var tag = m[4].to ? 'a' : 'button', attrs = m[4].to ? ' href="' + U3.href(m[4].to) + '" data-go="' + esc(m[4].to) + '"' : ' type="button" data-lr-act="' + m[4].act + '"';
    return '<' + tag + ' class="lr-fx" data-lr-fix="' + esc(f.kind) + '"' + attrs + '>' + icon(m[0], 20) + '<span class="fxt"><span>' + m[1] + '</span><small>' + esc(m[2]) + '</small><em>' + esc(m[3]) + ' ›</em></span></' + tag + '>';
  }
  function coldSection(d, id) {
    var cold = d.cold;
    if (!cold || !(cold.fixes || []).length) return '';
    return '<div data-lr-cold>' + sec(T('Vì sao chưa ai xem?')) + '<div class="lr-card lr-fix">' + cold.fixes.slice(0, TIPS_MAX).map(function (f) { return fixHtml(f, id); }).join('') + '</div>' +
      '<p class="lr-note">' + esc(UI.addressText('Gợi ý tính từ giá, ảnh, thông tin của căn và danh sách khách của __ADDRESS__. Giá thị trường chỉ so khi có từ 5 căn tương tự.')) + '</p></div>';
  }

  /* ------------------------------------------------------------------ màn B */
  function rangeTabs(cur) {
    return '<div class="v3-seg" role="tablist" aria-label="' + esc(T('Khoảng thời gian')) + '">' + RANGES.map(function (r) {
      return '<button type="button" role="tab" aria-selected="' + (r[0] === cur) + '" data-lr-range="' + r[0] + '">' + esc(T(r[1])) + '</button>';
    }).join('') + '</div>';
  }
  function head(d) {
    var l = d.listing || {}, sub = d.cold ? T('{price} /tháng · chưa ai xem {n} ngày', { price: priceLine(l.price_text), n: num(d.cold.days) }) : priceLine(l.price_text) + ' ' + T('/tháng');
    return '<div class="lr-head">' + (l.photo ? '<img src="' + esc(l.photo) + '" alt="">' : '') + '<span class="b"><h1>' + esc(l.title || '') + '</h1><p data-lr-sub>' + esc(sub) + '</p></span></div>';
  }
  function screenHtml(id, d, range) {
    var out = head(d) + rangeTabs(range);
    if (d.locked) return out + tiles(d.tiles, true) + (isEmpty(d) ? emptyBlock() : lockBlock());
    if (isEmpty(d)) return out + emptyBlock();
    return out + tiles(d.tiles, false) + channelsSection(d) + tipsSection(d) + sourcesSection(d) + dailySection(d) + clientsSection(d) + coldSection(d, id) + '<div style="height:24px"></div>';
  }
  function screenSkeleton() {
    var cell = '<div class="lr-sk"></div>';
    return UI.skWrap('<div class="lr-head"><div class="lr-sk" style="width:56px;height:56px"></div></div><div class="lr-sk" style="height:44px;margin:14px 0 12px"></div><div class="lr-sk-grid">' +
      cell + cell + cell + cell + cell + cell + '</div><div class="lr-sk" style="height:160px;margin-top:28px"></div>');
  }

  App.route('/listings/:id/report', function () { return T('Hiệu quả của căn'); }, function (ctx) {
    var id = ctx.params.id, range = DEFAULT_RANGE, shown = DEFAULT_RANGE, handle, busy = false;
    ctx.el.innerHTML = '<div class="tn-page v3-page lr-wrap" data-lr-screen><div data-lr-body></div></div>';
    var box = ctx.el.querySelector('[data-lr-body]');
    handle = UI.load(box, function () {
      var asked = range;
      return API.listingReport(id, asked).then(function (d) { shown = asked; return d; });   /* REPORTTAB: nhớ tab đã tải được */
    }, function (d) { return screenHtml(id, d, shown); }, {
      what: T('báo cáo căn'), notFound: 'listings', skeleton: screenSkeleton(), errorHtml: U3.loadError(T('báo cáo căn'), 'listings')
    });
    function reloadQuiet() {
      var wrap = ctx.el.querySelector('.lr-wrap'); if (wrap) wrap.classList.add('is-busy');
      return handle.reloadQuietly().then(function () { return null; }, function () { return null; }).then(function () {
        if (wrap) wrap.classList.remove('is-busy');
        range = shown;   /* REPORTTAB: tải lỗi thì tab chưa được ghi nhận, chạm lại đúng tab đó sẽ tải lại */
      });
    }
    ctx.el.addEventListener('click', function (e) {
      var tab = e.target.closest('[data-lr-range]');
      if (tab) {
        var next = tab.getAttribute('data-lr-range');
        if (next === range || busy) return;
        PF.haptic.select(); range = next; busy = true;
        reloadQuiet().then(function () { busy = false; });
        return;
      }
      var act = e.target.closest('[data-lr-act]');
      if (!act || busy) return;
      e.preventDefault(); e.stopPropagation(); busy = true; PF.haptic.tap();
      var kind = act.getAttribute('data-lr-act');
      var run = kind === 'confirm' ? API.confirmAvailable([String(id)]) : API.hideListingOnPage(String(id), false);
      run.then(function () {
        PF.haptic.success();
        if (kind === 'confirm') UI.toast(T('Đã xác nhận còn trống {n} căn', { n: 1 }));
        return reloadQuiet();
      }, function (err) { PF.haptic.error(); UI.toast(UI.errorText(err)); }).then(function () { busy = false; });
    }, true);
    return { buttons: function () { return {}; } };
  });

  root.TrueNestReport = { mountCard: mountCard };
})(window);
