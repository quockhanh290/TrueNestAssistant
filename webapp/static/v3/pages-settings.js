/* TrueNest v3 nhom N1: Cai dat (/settings, /settings/post), Ho so (/profile), Thong bao (/profile/notifications),
 * Nang cap (/profile/upgrade), Tro giup (/help). Du lieu va luat nghiep vu giu nguyen v2 (cung loi goi TrueNestAPI).
 * Moi man co du bon trang thai: tai (khung xuong), rong, loi mang (Thu lai), 401 (huong dan mo lai tu bot, khong Thu lai).
 * Bo mau + kieu danh sach: bam la ap ngay va luu (TrueNestTheme), rung selectionChanged. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, T = UI.T || function (x) { return x; }, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, TH = window.TrueNestTheme, I = UI.ICON, esc = UI.esc;
  var TN = UI.TN || function (s, n, o) { return T(s, Object.assign({ n: n }, o || {})); }, TK = UI.TK || function (vi, key, o) { return T(vi, o); };   /* BROKER-EN lượt 2: Hồ sơ, Thông báo, Nâng cấp gói, Hướng dẫn */
  var TIER = { free: 'Miễn phí', premium: 'Premium' };
  function tierName(t) { return T(TIER[t] || t || ''); }
  var TIER_ACC = { free: 'blue', premium: 'orange' };
  var RANK = { free: 0, premium: 1 };
  function num(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function vnd(n) { return String(Math.round(Number(n))).replace(/\B(?=(\d{3})+(?!\d))/g, '.') + ' đ'; }
  function gap(inner) { return '<div class="v3-gap">' + inner + '</div>'; }

  /* =====================================================================
   * Cai dat
   * ===================================================================== */
  function radioRow(attr, code, on, lead, name, sub) {
    return '<button type="button" class="v3-opt" role="radio" aria-checked="' + on + '" ' + attr + '="' + code + '">' + lead +
      '<span class="v3-opt__t"><b>' + esc(name) + '</b>' + (sub ? '<span>' + esc(sub) + '</span>' : '') + '</span><span class="v3-radio" aria-hidden="true"></span></button>';
  }
  function paletteRows(cur) {
    return '<div class="tn-rows v3-grp" role="radiogroup" aria-label="' + esc(T('Bộ màu')) + '">' + TH.PALETTES.map(function (x) {
      return radioRow('data-pal', x.code, x.code === cur, '<span class="v3-sw sw-' + x.code + '" aria-hidden="true"><i></i><i></i></span>', T(x.name), T(x.sub));
    }).join('') + '</div>';
  }
  function listRows(cur) {
    return '<div class="tn-rows v3-grp" role="radiogroup" aria-label="' + esc(T('Kiểu danh sách căn')) + '">' + TH.LISTS.map(function (x) {
      return radioRow('data-lst', x.code, x.code === cur, '', T(x.name), T(x.sub));
    }).join('') + '</div>';
  }
  /* BROKER-EN 03/12: chon ngon ngu app (mac dinh tieng Viet). Ten ngon ngu viet bang chinh no, khong dich. */
  function langRows(cur) {
    return '<div class="tn-rows v3-grp" role="radiogroup" aria-label="' + esc(T('Ngôn ngữ · Language')) + '">' + (TH.LANGS || []).map(function (x) {
      return radioRow('data-lang', x.code, x.code === cur, '', x.name, '');
    }).join('') + '</div>';
  }
  /* Xem thu: dong cua can that dau tien cua moi gioi (GET /api/listings), kieu hien theo <html data-list>. */
  /* Chấm tình trạng như dòng căn ở Quản lý căn (pages-listings rowState): đã thuê xám, sắp trống vàng, cần chú ý đỏ. */
  var DOT = { open: 'open', soon: 'soon', rented: 'rented', urgent: 'attn' };
  function previewDot(l, st) { return l.soon === true ? 'soon' : l.attn === true ? 'attn' : (DOT[st.key] || 'soon'); }
  function preview(l) {
    var st = UI.listingStatus(l), photos = Array.isArray(l.photos) ? l.photos : [], ph = photos.filter(function (x) { return x && (x.thumbnail || x.web_url); })[0];
    var img = ph ? '<img src="' + esc(ph.thumbnail || ph.web_url) + '" alt="" loading="lazy">' : UI.tile('building', 'blue', 48, 24);
    var specs = [UI.cleanLabel(l.bedroom_label), l.area_m2 ? num(l.area_m2) + ' m²' : '', UI.areaLabel(l)].filter(Boolean).join(' · ');
    var price = UI.fmtPrice(l.price_vnd);
    return '<div class="v3-prev" aria-label="' + esc(T('Xem trước kiểu danh sách')) + '"><div class="v3-prow"><span class="v3-prow__img">' + img + '<i class="v3-dot v3-dot--' + previewDot(l, st) + '" aria-hidden="true"></i>' +
      '<b class="v3-phtag v3-phtag--' + previewDot(l, st) + '" aria-hidden="true">' + esc(l.soon === true ? T('Sắp trống') : l.attn === true ? T('Cần xác nhận') : st.label) + '</b></span>' +
      '<span class="v3-prow__b"><b>' + esc(UI.listingTitle(l)) + '</b><span>' + esc(specs) + '</span><span class="v3-prow__st">' + esc(st.label) + '</span></span>' +
      '<span class="v3-prow__r">' + (price ? '<b class="v3-num">' + esc(price) + '</b>' : '') + '</span></div></div><p class="tn-fnote">' + esc(T('Căn mới nhất được hiển thị theo kiểu danh sách đang chọn.')) + '</p>';
  }
  /* Trang thai lien ket di kem /api/profile (p.bridges), khong goi them API (Cai dat chi goi profile + listings). */
  function settingsHtml(p) {
    var st = TH.current();
    var h = UI.sec(T('Bộ màu')) + paletteRows(st.palette) +
      '<p class="v3-note">' + I.globe(16) + '<span>' + esc(T('Chế độ sáng hoặc tối vẫn theo Telegram. Khách thuê luôn thấy bộ màu mặc định.')) + '</span></p>' +
      UI.sec(T('Kiểu danh sách căn')) + listRows(st.list) + '<div data-prev></div>' +
      '<div data-share-mode></div>' +
      UI.sec(T('Ngôn ngữ · Language')) + langRows(st.lang) +
      UI.sec(T('Thiết lập')) + UI.rows([
        U3.row({ to: '/profile/notifications', icon: 'bell', label: T('Cài đặt thông báo') }),
        U3.row({ to: '/settings/secretary', icon: 'messageCircle', label: T('Thư ký'), sub: T('Trả lời và hỏi nhu cầu khách khi bạn chưa kịp xem tin') }),   /* SECSCREEN 15/12 */
        U3.row({ to: '/settings/post', icon: 'doc', label: T('Bài đăng hiện gì') }),
        U3.row({ to: '/settings/defaults', icon: 'sliders', label: T('Mặc định khi đăng căn'), sub: T('Tiền cọc, thời hạn thuê tối thiểu, thú cưng, ngày có thể vào ở') }),
        U3.row({ to: '/settings/contacts', icon: 'phone', label: T('Thông tin liên hệ'), sub: p && p.contacts ? contactSummary(p.contacts) : T('Chọn kênh liên hệ với khách') }),
        U3.row({ to: '/settings/kho', icon: 'globe', label: T('Trang Môi giới cá nhân của tôi') }),
        U3.row({ to: '/settings/bridges', icon: 'link', label: T('Liên kết Zalo / WhatsApp'), sub: p && p.bridges ? bridgeSummary(p.bridges) : T('Liên kết để chuyển tiếp bài về bot') }),
        U3.row({ to: '/support', icon: 'alert', label: T('Hỗ trợ'), sub: T('Hỏi, khiếu nại hoặc báo lỗi cho TrueNest') }),   /* HOTRO A1 */
        U3.row({ to: '/terms', icon: 'doc', label: T('Điều khoản và quyền riêng tư'), sub: T('Xem lại điều khoản') }),
        U3.row({ to: '/help', icon: 'help', label: T('Hướng dẫn') })
      ]);
    if (p && p.is_admin) h += UI.sec(T('Quản trị')) + UI.rows([U3.row({ to: '/admin', icon: 'settings', label: T('Quản trị') })]);
    return h;
  }
  /* AVAIL L3: «Khi chia sẻ căn cho khách» (GET/PUT /api/share-mode). Chữ S1/S2/S3/S6 do máy chủ trả; lựa chọn lưu ở máy chủ;
   * mode "off" (tính năng tắt) thì ẩn cả mục. Dữ liệu đi kèm GET /api/profile (khoá share_mode), nên có đủ bốn trạng thái của trang Cài đặt;
   * lưu lỗi thì trả lại lựa chọn cũ và báo bằng câu lỗi chung. */
  function shareModeHtml(d) {
    if (!d || d.mode === 'off' || !(d.options || []).length) return '';
    return UI.sec(d.title) + '<div class="tn-rows v3-grp" role="radiogroup" aria-label="' + esc(d.title) + '">' + d.options.map(function (o) {
      return radioRow('data-share', o.key, o.key === d.mode, '', o.label, o.hint || '').replace('<button ', '<button data-testid="share-mode-' + esc(o.key) + '" ');
    }).join('') + '</div>';
  }
  function bindShareMode(slot, first) {
    var data = first, busy = false;
    function paint() { slot.innerHTML = shareModeHtml(data); }
    slot.addEventListener('click', function (e) {
      var b = e.target.closest('[data-share]');
      if (!b || busy || !data || b.getAttribute('data-share') === data.mode) return;
      var before = data.mode; busy = true; PF.haptic.select();
      data.mode = b.getAttribute('data-share'); paint();
      API.setShareMode(data.mode).then(function () { busy = false; PF.haptic.success(); }, function (er) {
        busy = false; data.mode = before; paint(); PF.haptic.error(); UI.toast(UI.errorText(er));
      });
    });
    paint();
  }
  function syncChoices(body, st) {
    [['[data-pal]', 'data-pal', st.palette], ['[data-lst]', 'data-lst', st.list]].forEach(function (g) {
      Array.prototype.forEach.call(body.querySelectorAll(g[0]), function (b) { b.setAttribute('aria-checked', String(b.getAttribute(g[1]) === g[2])); });
    });
  }
  App.route('/settings', T('Cài đặt'), function (ctx) {
    ctx.el.innerHTML = U3.page(T('Cài đặt'), '<div data-body></div>');
    var body = ctx.el.querySelector('[data-body]');
    UI.load(body, function () { return API.profile(); }, settingsHtml, {
      what: T('cài đặt'), skeleton: UI.skWrap(UI.skRows(4, 'tile') + gap(UI.skRows(4, 'tile'))),
      errorHtml: function (e) { return U3.failure(e, T('Không tải được cài đặt'), T('Kiểm tra mạng rồi thử lại. Các lựa chọn vẫn được giữ nguyên.')); },
      onData: function (d) {
        var share = body.querySelector('[data-share-mode]'); if (share && !share.__bound) { share.__bound = true; bindShareMode(share, d && d.share_mode); }
        var slot = body.querySelector('[data-prev]'); if (!slot) return;
        API.listings({ limit: 1 }).then(function (r) {
          var first = ((r && (r.items || r.listings)) || [])[0];
          if (first) slot.innerHTML = UI.sec(T('Xem thử')) + preview(first);
        }, function () { /* khong co du lieu that thi khong hien khoi Xem thu */ });
      }
    });
    body.addEventListener('click', function (e) {
      var pal = e.target.closest('[data-pal]'), lst = e.target.closest('[data-lst]'), lng = e.target.closest('[data-lang]');
      if (lng) { PF.haptic.select(); TH.choose('lang', lng.getAttribute('data-lang')); return; }   /* doi ngon ngu -> tai lai trang */
      if (!pal && !lst) return;
      PF.haptic.select();
      var st = pal ? TH.choose('palette', pal.getAttribute('data-pal')) : TH.choose('list', lst.getAttribute('data-lst'));
      syncChoices(body, st);
    });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================
   * Lien ket Zalo / WhatsApp (/settings/bridges, Khanh 27/11). Cung ham may chu voi lenh bot /linkzalo, /linkwhatsapp,
   * /unlinkzalo, /unlinkwhatsapp (db/bridge_links.py): lay ma o day thi ma cu o bot het dung va nguoc lai.
   * Moi kenh mot the: trang thai, Lay ma noi (ma + Sao chep + 3 buoc), Huy noi (chi khi da noi, hoi lai showConfirm).
   * WhatsApp chua bat cau tren may chu (khong WA_PHONE_NUMBER_ID) thi ghi "chua bat", khong cap ma.
   * ===================================================================== */
  var BRIDGE = {
    zalo: { name: 'Zalo', icon: 'zalo', acc: 'blue', to: 'tài khoản Zalo nhận tin của TrueNest', app: 'Zalo' },
    whatsapp: { name: 'WhatsApp', icon: 'whatsapp', acc: 'green', to: 'số WhatsApp nhận tin của TrueNest', app: 'WhatsApp' }
  };
  var BRIDGE_ORDER = ['zalo', 'whatsapp'];
  function bridgeState(c) { return !c ? 'off' : c.linked ? 'on' : c.enabled ? 'none' : 'off'; }
  function bridgeSummary(d) {
    return BRIDGE_ORDER.map(function (k) {
      var s = bridgeState(d && d[k]);
      return T(s === 'on' ? '{name} đã liên kết' : s === 'none' ? '{name} chưa liên kết' : '{name} chưa bật', { name: BRIDGE[k].name });
    }).join(' · ');
  }
  /* Câu máy chủ ghép sẵn cho các bước liên kết (db/bridge_links.py): câu cố định tra bảng; hai câu có chỗ điền thì khớp khuôn rồi điền khe. */
  function bridgeText(t) {
    t = String(t == null ? '' : t);
    var en = T(t); if (en !== t) return en;
    var m = /^Nhận tin «Đã liên kết» là xong: tin (.+) chuyển tiếp trên (Zalo|WhatsApp) sẽ tự về bot Telegram này\.$/.exec(t);
    if (m) return T('Nhận tin «Đã liên kết» là xong: tin chuyển tiếp trên {app} sẽ tự về bot Telegram này.', { app: m[2] });   /* đại từ ({pn}) bỏ ở bản Anh */
    m = /^Mở (Zalo|WhatsApp), gửi mã cho (.+)\.$/.exec(t);
    if (m) return T('Mở {app}, gửi mã cho {to}.', { app: m[1], to: T(m[2]) });
    return t;
  }
  function bridgeCard(k, c, code) {
    var b = BRIDGE[k], s = bridgeState(c);
    var badge = s === 'on' ? '<span class="v3-bd">' + esc(T('Đã liên kết')) + '</span>' : s === 'none' ? '<span class="v3-bd v3-bd--soft">' + esc(T('Chưa liên kết')) + '</span>' : '<span class="v3-bd v3-bd--soft">' + esc(T('Chưa bật')) + '</span>';
    var h = '<div class="tn-card v3-card v3-brg"><div class="v3-brg__h">' + UI.brandTile(k, 44) +
      '<b class="v3-brg__n">' + esc(b.name) + '</b>' + badge + '</div>';
    if (s === 'on') {
      h += '<ul class="v3-brg__ls">' + c.links.map(function (l) {
        return '<li><span class="v3-mono">' + esc(l.handle) + '</span>' + (l.name ? '<span>' + esc(l.name) + '</span>' : '') +
          '<span class="v3-brg__t">' + esc(T('Liên kết lúc {time}', { time: UI.fmtDateTime(l.linked_at) })) + '</span></li>';
      }).join('') + '</ul>';
    } else if (s === 'none') {
      h += '<p class="v3-brg__p">' + esc(T('Chưa liên kết. Tin chuyển tiếp trên {app} chưa về được bot.', { app: b.app })) + '</p>';
    } else {
      h += '<p class="v3-brg__p">' + esc(T('Bot này chưa bật cầu {name} nên chưa liên kết được. Khi bật, mục này sẽ cho lấy mã.', { name: b.name })) + '</p>';
    }
    if (code) {
      /* LINKQR (Khanh 28/11): câu bước, nhãn nút, link, QR đều do máy chủ trả (db/bridge_links.link_payload), cùng câu với bot. */
      var tx = code.texts || {}, steps = tx.steps && tx.steps.length ? tx.steps :
        [T('Sao chép mã ở trên.'), T('Mở {app}, gửi mã cho {to}.', { app: b.app, to: T(b.to) }), T('Nhận tin «Đã liên kết» là xong: tin chuyển tiếp trên {app} sẽ tự về bot Telegram này.', { app: b.app })];
      h += '<div class="v3-brg__code"><span class="v3-brg__lb">' + esc(T('Mã liên kết')) + '</span><b class="v3-brg__c" data-brg-code>' + esc(code.code) + '</b>' +
        '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-brg-copy="' + esc(code.code) + '">' + I.clipboard(16) + esc(T('Sao chép')) + '</button></div>';
      if (code.open_url && tx.button) {
        h += '<button type="button" class="tn-btn v3-brg__open" data-brg-open="' + k + '">' + I.send(16) + esc(bridgeText(tx.button)) + '</button>';
        if (code.qr && PF.isDesktop()) {
          h += '<figure class="v3-brg__qr"><img src="' + esc(code.qr) + '" width="168" height="168" alt="' + esc(T('Mã QR mở {app}', { app: b.app })) + '">' +
            '<figcaption>' + esc(T('Đang dùng máy tính? Quét mã này bằng điện thoại để mở {app}.', { app: b.app })) + '</figcaption></figure>';
        }
      }
      h += '<ol class="v3-brg__steps">' + steps.map(function (s) { return '<li>' + esc(bridgeText(s)) + '</li>'; }).join('') + '</ol>';
      if (code.contact_copy) {
        h += '<div class="v3-brg__fb"><span>' + esc(bridgeText(tx.contact_label || 'Số TrueNest')) + ': <b class="v3-mono">' + esc(code.contact_copy) + '</b></span>' +
          '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-brg-copy="' + esc(code.contact_copy) + '" data-brg-what="số">' + I.clipboard(16) + esc(T('Sao chép số')) + '</button></div>';
      }
      h += '<p class="tn-fnote v3-brg__resend">' + esc(T('Không mở được?')) + ' <button type="button" class="tn-btn--text v3-brg__lnk" data-brg-send="' + k + '">' + esc(T('Gửi lại link vào Telegram')) + '</button></p>' +
        '<p class="tn-fnote">' + esc(T('Mã dùng 1 lần, hiệu lực {n} phút. Lấy mã mới (ở đây hoặc trong bot) thì mã cũ hết dùng.', { n: Number(code.ttl_min || 15) })) + '</p>';
    }
    if (s !== 'off') {
      h += '<div class="v3-brg__acts"><button type="button" class="tn-btn' + (code ? ' tn-btn--soft' : '') + '" data-brg-act="get:' + k + '">' + I.link(16) + esc(code ? T('Lấy mã mới') : T('Lấy mã liên kết')) + '</button>' +
        (s === 'on' ? '<button type="button" class="tn-btn tn-btn--danger" data-brg-act="off:' + k + '">' + esc(T('Hủy liên kết')) + '</button>' : '') + '</div>';
    }
    return h + '</div>';
  }
  function bridgeTierCard(tier) {
    return '<div class="tn-card v3-card v3-brg"><div class="v3-brg__h">' + UI.tile('lock', 'orange', 36, 20) +
      '<b class="v3-brg__n">Premium</b></div><p class="v3-brg__p">' + esc(bridgeText(tier.text || '')) + '</p>' +
      '<div class="v3-brg__acts"><button type="button" class="tn-btn" data-go="/profile/upgrade">' + esc(T('Xem gói Premium')) + '</button></div></div>';
  }
  /* =====================================================================
   * Thong tin lien lac (/settings/contacts, CONTACTSET 29/11). Khac "Lien ket Zalo / WhatsApp" (cau chuyen tiep bai ve bot):
   * day la kenh KHACH dung de lien he moi gioi, hien thanh nut tren trang chia se /s/. Du lieu: GET /api/profile (khoa contacts)
   * + PUT /api/profile/contacts (lop API). Moi kenh mot dong nhap + cong tac "Hien tren trang chia se"; gia tri tu dien tu du lieu
   * da co (username Telegram, so Zalo/SDT, WhatsApp da lien ket cau). Bam Luu mot lan thi ba cong tac duoc ghi ro.
   * Bon trang thai: tai (khung xuong), loi mang (Thu lai), 401 (mo lai tu bot); "rong" khong ap dung (luon du 3 kenh, kenh chua co so de trong).
   * ===================================================================== */
  var CT_ORDER = ['telegram', 'zalo', 'whatsapp'];
  var CT = {
    telegram: { name: 'Telegram', icon: 'send', acc: 'blue', label: T('Tên người dùng Telegram'), ph: '@ten_cua_ban', mode: 'text',
      bad: T('Nhập tên người dùng Telegram dạng @ten_nguoi_dung (5–32 ký tự chữ, số hoặc dấu gạch dưới) hoặc link t.me/ten.') },
    zalo: { name: 'Zalo', icon: 'zalo', acc: 'blue', label: T('Số điện thoại hoặc liên kết Zalo'), ph: T('0905 123 456 hoặc zalo.me/...'), mode: 'text',
      bad: T('Nhập số điện thoại Zalo gồm 10 chữ số hoặc liên kết dạng zalo.me/...') },
    whatsapp: { name: 'WhatsApp', icon: 'whatsapp', acc: 'green', label: T('Số điện thoại WhatsApp'), ph: '+84 905 123 456', mode: 'tel',
      bad: T('Nhập số WhatsApp kèm mã quốc gia, ví dụ +84 905 123 456, hoặc số 0905 123 456.') }
  };
  var CT_SRC = { phone: T('Lấy từ số điện thoại trong hồ sơ'), telegram: T('Lấy từ tên người dùng Telegram'), bridge: T('Lấy từ tài khoản WhatsApp đã liên kết') };
  var CT_IDLE = T('Nút Gọi luôn hiển thị nếu hồ sơ có số điện thoại. Các kênh đã tắt sẽ không hiển thị trên trang giới thiệu căn.');
  var CT_DIRTY = T('Có thay đổi chưa lưu. Bấm «Lưu thay đổi» để áp dụng cho trang giới thiệu căn.');
  var QR_TYPES = ['image/png', 'image/jpeg', 'image/webp'], QR_MAX = 2 * 1024 * 1024;
  var QR_BAD_TYPE = T('Vui lòng chọn ảnh PNG, JPG hoặc WebP.'), QR_BAD_SIZE = T('Ảnh vượt quá 2 MB. Vui lòng chọn ảnh nhỏ hơn.');
  function ctShown(c) {
    var ch = (c && c.channels) || {};
    return CT_ORDER.filter(function (k) {
      var x = ch[k] || {};
      return c.saved ? !!(x.show && x.value) : ((k === 'zalo' && x.source === 'saved') || (k === 'telegram' && !!x.value));   // chưa lưu: Telegram mặc định bật khi có username, Zalo khi đã có số
    });
  }
  function contactSummary(c) {
    if (!c || !c.channels) return T('Chọn kênh liên hệ với khách');
    var on = ctShown(c).map(function (k) { return CT[k].name; });
    return on.length ? T('Hiển thị: Gọi · {list}', { list: on.join(' · ') }) : T('Chỉ hiển thị nút Gọi');
  }
  function ctInputText(k, v) { v = String(v || ''); return !v ? '' : k === 'telegram' ? '@' + v.replace(/^@/, '') : k === 'whatsapp' ? '+' + v.replace(/^\+/, '') : v; }
  function ctCheck(k, raw) {
    var v = String(raw || '').trim(); if (!v) return '';
    if (k === 'telegram') {
      var u = v.replace(/^(https?:\/\/)?(www\.)?(t|telegram)\.me\//i, '').split('?')[0].split('/')[0].replace(/^@/, '');
      return /^[A-Za-z][A-Za-z0-9_]{4,31}$/.test(u) ? '' : CT.telegram.bad;
    }
    var digits = v.replace(/\D/g, '');
    if (k === 'zalo') {
      if (/zalo\.me/i.test(v) || /^(https?:|www\.)/i.test(v)) return /^(https:\/\/)?zalo\.me\/[A-Za-z0-9_][A-Za-z0-9_\-.\/?=&%]{0,119}$/.test(v) && v.indexOf('..') < 0 ? '' : CT.zalo.bad;
      return /^(\+?84|0)\d{9,10}$/.test(v.replace(/[\s.\-]/g, '')) ? '' : CT.zalo.bad;
    }
    return /[A-Za-z]/.test(v) || digits.length < 9 || digits.length > 15 ? CT.whatsapp.bad : '';
  }
  function ctCard(k, c) {
    var m = CT[k], src = c.source && c.source !== 'saved' ? '<span class="v3-bd v3-bd--soft">' + esc(CT_SRC[c.source] || '') + '</span>' : '';
    return '<div class="tn-card v3-card v3-ct" data-ct="' + k + '"><div class="v3-ct__h">' + UI.brandTile(k, 44) +
      '<b class="v3-ct__n">' + esc(m.name) + '</b>' + src + '</div>' +
      '<label class="v3-spost__lb" for="ct-' + k + '">' + esc(m.label) + '</label>' +
      '<input id="ct-' + k + '" class="v3-ct__in" name="' + k + '" type="text" inputmode="' + m.mode + '" autocomplete="off" autocapitalize="off" spellcheck="false" maxlength="80" placeholder="' + esc(m.ph) + '" value="' + esc(ctInputText(k, c.value)) + '">' +
      '<p class="v3-ct__err" data-ct-err role="alert" hidden></p>' +
      '<div class="v3-ct__sw"><span id="ct-sw-' + k + '">' + esc(T('Hiện trên trang giới thiệu căn')) + '</span><button type="button" class="switch" role="switch" aria-labelledby="ct-sw-' + k + '" aria-checked="' + (!!c.show) + '" data-ct-sw="' + k + '"><i></i></button></div>' +
      (k === 'zalo' ? '<div class="v3-ct__qr" data-ct-qrbox>' + ctQrHtml(c.qr) + '</div>' : '') + '</div>';
  }
  /* Anh ma QR Zalo (30/11): tai len ngay (khong cho bam Luu), khach cham nut Zalo tren /s/ thi thay ma. */
  function ctQrHtml(qr) {
    return '<span class="v3-ct__qrl">' + esc(T('Mã QR Zalo')) + '</span>' +
      (qr ? '<div class="v3-ct__qrrow"><img class="v3-ct__qrimg" src="' + esc(qr) + '" alt="' + esc(T('Mã QR Zalo')) + '" width="96" height="96"><div class="v3-ct__qrb">' +
        '<button type="button" class="tn-btn tn-btn--soft" data-ct-qr-pick>' + esc(T('Đổi ảnh')) + '</button>' +
        '<button type="button" class="tn-btn tn-btn--danger" data-ct-qr-del>' + esc(T('Xóa ảnh')) + '</button></div></div>'
        : '<button type="button" class="tn-btn tn-btn--soft" data-ct-qr-pick>' + esc(T('Tải ảnh lên')) + '</button>') +
      '<input type="file" accept="image/png,image/jpeg,image/webp" hidden data-ct-qr-file>' +
      '<p class="v3-ct__err" data-ct-qr-err role="alert" hidden></p>' +
      '<p class="tn-fnote">' + esc(T('Định dạng PNG, JPG hoặc WebP, tối đa 2 MB. Khách có thể quét mã QR khi bấm nút Zalo trên trang giới thiệu căn.')) + '</p>';
  }
  function ctPreview(phone, d) {
    var chips = [];
    if (phone) chips.push('<span class="v3-ctchip">' + I.phone(14) + '<span class="v3-mono">' + esc(phone) + '</span></span>');
    ['zalo', 'whatsapp', 'telegram'].forEach(function (k) {      /* cùng thứ tự các nút trên trang /s/ */
      if (d[k].show && String(d[k].value || '').trim() && !ctCheck(k, d[k].value)) chips.push('<span class="v3-ctchip v3-ctchip--' + k + '">' + I[CT[k].icon](14) + esc(CT[k].name) + '</span>');
    });
    return chips.length ? chips.join('') : '<span class="tn-fnote">' + esc(T('Chưa có kênh liên hệ nào')) + '</span>';
  }
  function ctHtml(p, d) {
    return '<p class="v3-note">' + I.phone(16) + '<span>' + esc(T('Chọn các kênh liên hệ hiển thị trên trang giới thiệu căn. Nút Gọi sử dụng số điện thoại trong hồ sơ.')) + '</span></p>' +
      '<div class="tn-card v3-card v3-ct-pv"><div class="v3-spost-pv__h"><b>' + esc(T('Xem trước thông tin liên hệ')) + '</b></div><div class="v3-ct-pv__c" data-ct-pv>' + ctPreview(p.phone, d) + '</div></div>' +
      CT_ORDER.map(function (k) { return ctCard(k, d[k]); }).join('') +
      '<p class="tn-fnote v3-spost__msg" data-ct-msg role="status">' + CT_IDLE + '</p>';
  }
  App.route('/settings/contacts', T('Thông tin liên hệ'), function (ctx) {
    ctx.el.innerHTML = U3.page(T('Thông tin liên hệ'), '<div data-ct-body></div>');
    var body = ctx.el.querySelector('[data-ct-body]');
    var saved = null, draft = null, phone = '', neverSaved = false, saving = false, alive = true;
    function clone(src) {
      var o = {}; CT_ORDER.forEach(function (k) { o[k] = { value: String((src[k] && src[k].value) || ''), show: !!(src[k] && src[k].show), source: (src[k] && src[k].source) || '', qr: String((src[k] && src[k].qr) || '') }; });
      return o;
    }
    function trimmed(k, o) { return String(o[k].value || '').replace(/^[@+]/, '').trim() + '|' + !!o[k].show; }
    function changed() { return !!draft && CT_ORDER.some(function (k) { return trimmed(k, draft) !== trimmed(k, saved); }); }
    function isDirty() { return !!draft && (neverSaved || changed()); }   // lần đầu: bấm Lưu mới ghi các công tắc, nên vẫn nhắc
    function say(text, cls) {
      var m = body.querySelector('[data-ct-msg]'); if (!m) return;
      m.textContent = text; m.classList.remove('is-bad', 'is-ok', 'is-dirty'); if (cls) m.classList.add(cls);
      m.setAttribute('role', cls === 'is-bad' ? 'alert' : 'status');
    }
    function showErr(k, text) {
      var card = body.querySelector('[data-ct="' + k + '"]'); if (!card) return;
      var e = card.querySelector('[data-ct-err]'), inp = card.querySelector('input');
      e.textContent = text || ''; e.hidden = !text; inp.classList.toggle('is-bad', !!text);
      if (text) inp.setAttribute('aria-invalid', 'true'); else inp.removeAttribute('aria-invalid');
    }
    function repaint() {
      var pv = body.querySelector('[data-ct-pv]'); if (pv) pv.innerHTML = ctPreview(phone, draft);
      var d = isDirty();
      PF.setClosingConfirm(changed());
      say(d ? CT_DIRTY : CT_IDLE, d ? 'is-dirty' : '');
      App.refreshChrome();
    }
    UI.load(body, function () { return API.profile(); }, function (p) {
      var c = (p && p.contacts) || {}; phone = String((p && p.phone) || '');
      neverSaved = !c.saved; saved = clone(c.channels || {}); draft = clone(c.channels || {});
      return ctHtml({ phone: phone }, draft);
    }, { what: T('thông tin liên hệ'), skeleton: UI.skWrap(UI.skRows(4, 'tile')),
      errorHtml: function (e) { return U3.failure(e, T('Không tải được thông tin liên hệ'), T('Kiểm tra kết nối mạng rồi thử lại. Thông tin đã lưu vẫn được giữ nguyên.')); },
      onData: function () { if (neverSaved) say(CT_DIRTY, 'is-dirty'); App.refreshChrome(); },
      onError: function () { saved = null; draft = null; App.refreshChrome(); } });
    body.addEventListener('click', function (e) {
      var sw = e.target.closest('[data-ct-sw]'); if (!sw || !draft || saving) return;
      var k = sw.getAttribute('data-ct-sw');
      draft[k].show = !draft[k].show; sw.setAttribute('aria-checked', String(draft[k].show));
      PF.haptic.select(); repaint();
    });
    body.addEventListener('input', function (e) {
      var t = e.target; if (!draft || !t || !CT[t.name]) return;
      draft[t.name].value = t.value; if (t.classList.contains('is-bad')) showErr(t.name, ctCheck(t.name, t.value)); repaint();
    });
    body.addEventListener('change', function (e) {
      var t = e.target; if (!draft || !t || !CT[t.name]) return;
      showErr(t.name, ctCheck(t.name, t.value));            // kiểm định dạng khi rời ô
    });
    function qrErr(text) {
      var e = body.querySelector('[data-ct-qr-err]'); if (!e) return;
      e.textContent = text || ''; e.hidden = !text;
    }
    function qrPaint(qr) {
      if (draft) draft.zalo.qr = qr; if (saved) saved.zalo.qr = qr;
      var box = body.querySelector('[data-ct-qrbox]'); if (box) box.innerHTML = ctQrHtml(qr);
    }
    body.addEventListener('click', function (e) {
      var pick = e.target.closest('[data-ct-qr-pick]'), del = e.target.closest('[data-ct-qr-del]');
      if (pick) { var fi = body.querySelector('[data-ct-qr-file]'); if (fi) fi.click(); return; }
      if (!del) return;
      PF.haptic.tap();
      PF.confirm(T('Xóa ảnh mã QR Zalo?'), function (ok) {
        if (!ok) return;
        API.deleteZaloQr().then(function () { if (!alive) return; qrPaint(''); PF.haptic.success(); UI.toast(T('Đã xóa mã QR ✓')); },
          function (er) { if (!alive) return; PF.haptic.error(); qrErr(UI.errorText(er)); });
      });
    });
    body.addEventListener('change', function (e) {
      var t = e.target; if (!t || !t.matches || !t.matches('[data-ct-qr-file]')) return;
      var f = t.files && t.files[0]; t.value = ''; if (!f) return;
      if (QR_TYPES.indexOf(f.type) < 0) { PF.haptic.error(); qrErr(QR_BAD_TYPE); return; }
      if (f.size > QR_MAX) { PF.haptic.error(); qrErr(QR_BAD_SIZE); return; }
      qrErr('');
      var btn = body.querySelector('[data-ct-qr-pick]'), label = btn ? btn.textContent : '';
      if (btn) { btn.disabled = true; btn.setAttribute('aria-busy', 'true'); btn.textContent = T('Đang tải ảnh…'); }
      PF.haptic.tap();
      API.uploadZaloQr(f).then(function (r) {
        if (!alive) return;
        var z = r && r.contacts && r.contacts.channels && r.contacts.channels.zalo;
        qrPaint((z && z.qr) || ''); PF.haptic.success(); UI.toast(T('Đã lưu mã QR ✓'));
      }, function (er) {
        if (!alive) return; PF.haptic.error();
        if (btn) { btn.disabled = false; btn.removeAttribute('aria-busy'); btn.textContent = label; }
        qrErr((er && er.data && er.data.error_vi) || UI.errorText(er));
      });
    });
    function save() {
      if (!draft || saving) return;
      var bad = false;
      CT_ORDER.forEach(function (k) { var m = ctCheck(k, draft[k].value); showErr(k, m); if (m) bad = true; });
      if (bad) { PF.haptic.error(); say(T('Vui lòng kiểm tra các trường được đánh dấu trước khi lưu.'), 'is-bad'); return; }
      saving = true; App.refreshChrome();
      var out = {}; CT_ORDER.forEach(function (k) { out[k] = { value: String(draft[k].value || '').trim(), show: !!draft[k].show }; });
      API.saveContacts(out).then(function (r) {
        saving = false; if (!alive) return;
        var c = (r && r.contacts) || {};
        saved = clone(c.channels || draft); draft = clone(c.channels || draft); neverSaved = false;
        CT_ORDER.forEach(function (k) {
          var inp = body.querySelector('[data-ct="' + k + '"] input'); if (inp) inp.value = ctInputText(k, draft[k].value);
          var sw = body.querySelector('[data-ct-sw="' + k + '"]'); if (sw) sw.setAttribute('aria-checked', String(draft[k].show));
          showErr(k, '');
        });
        PF.setClosingConfirm(false); PF.haptic.success();
        var now = new Date(), hh = ('0' + now.getHours()).slice(-2) + ':' + ('0' + now.getMinutes()).slice(-2);
        var pv = body.querySelector('[data-ct-pv]'); if (pv) pv.innerHTML = ctPreview(phone, draft);
        say(T('Đã lưu lúc {time} ✓. Thay đổi sẽ hiển thị khi khách mở lại trang giới thiệu căn.', { time: hh }), 'is-ok');
        UI.toast(T('Đã lưu thông tin liên hệ ✓')); App.refreshChrome();
      }, function (err) {
        saving = false; if (!alive) return;
        PF.haptic.error();
        var d = (err && err.data) || {};
        if (err && err.status === 400 && Array.isArray(d.fields)) {
          d.fields.forEach(function (f) { if (CT[f.field]) showErr(f.field, f.error_vi || CT[f.field].bad); });
          say(T('Vui lòng kiểm tra các trường được đánh dấu trước khi lưu.'), 'is-bad');
        } else { say(UI.errorText(err), 'is-bad'); }
        App.refreshChrome();
      });
    }
    return {
      buttons: function () {
        if (!draft) return {};
        return { main: { text: saving ? T('Đang lưu…') : T('Lưu thay đổi'), disabled: saving, loading: saving, onClick: save } };
      },
      onShow: function () { PF.setClosingConfirm(changed()); },
      onHide: function () { PF.setClosingConfirm(false); },
      destroy: function () { alive = false; PF.setClosingConfirm(false); },
      confirmLeave: function (proceed, cancel) {
        if (!changed()) { proceed(); return; }
        PF.confirm(T('Bỏ những thay đổi chưa lưu?'), function (ok) { if (ok) { PF.setClosingConfirm(false); proceed(); } else if (cancel) { cancel(); } });
      }
    };
  });

  App.route('/settings/bridges', T('Liên kết Zalo / WhatsApp'), function (ctx) {
    ctx.el.innerHTML = U3.page(T('Liên kết Zalo / WhatsApp'), '<p class="v3-note v3-brg__intro">' + I.link(16) + '<span>' + esc(T('Liên kết một lần, từ đó bài chuyển tiếp trên Zalo hoặc WhatsApp tự về bot để đăng căn.')) + '</span></p><div data-body></div>');
    var body = ctx.el.querySelector('[data-body]');
    var data = null, codes = {};
    function html() {
      var tier = (data && data.tier) || {};
      var cards = tier.locked ? bridgeTierCard(tier) : BRIDGE_ORDER.map(function (k) { return bridgeCard(k, data && data[k], codes[k]); }).join('');
      if (!tier.locked && tier.grace_until && tier.text) cards = '<p class="v3-note">' + I.clock(16) + '<span>' + esc(bridgeText(tier.text)) + '</span></p>' + cards;
      return cards +
        '<p class="tn-fnote" data-brg-msg role="status"></p>';
    }
    function paint() { body.innerHTML = html(); }
    function say(text, bad) { var m = body.querySelector('[data-brg-msg]'); if (m) { m.textContent = text; m.classList.toggle('is-bad', !!bad); } }
    var loader = UI.load(body, function () { return API.bridges(); }, function (d) { data = d; return d && (d.zalo || d.whatsapp) ? html() : ''; }, {
      what: T('trạng thái liên kết'), skeleton: UI.skWrap(UI.skRows(2, 'tile') + gap(UI.skRows(2, 'tile'))),
      errorHtml: function (e) { return U3.failure(e, T('Không tải được trạng thái liên kết'), T('Kiểm tra mạng rồi thử lại.')); },
      empty: UI.emptyState('link', T('Chưa có kênh liên kết nào'), T('Chưa nhận được thông tin kênh Zalo hoặc WhatsApp từ hệ thống.'))
    });
    body.addEventListener('click', function (e) {
      var cp = e.target.closest('[data-brg-copy]'), act = e.target.closest('[data-brg-act]');
      var op = e.target.closest('[data-brg-open]'), sd = e.target.closest('[data-brg-send]');
      var parts = act ? act.getAttribute('data-brg-act').split(':') : [], get = parts[0] === 'get' ? act : null, off = parts[0] === 'off' ? act : null;
      if (cp) {
        var isNum = cp.getAttribute('data-brg-what') === 'số';
        PF.haptic.tap();
        PF.copyText(cp.getAttribute('data-brg-copy')).then(function (ok) {
          if (ok) { PF.haptic.success(); UI.toast(isNum ? T('Đã sao chép số.') : T('Đã sao chép mã liên kết.')); } else { PF.haptic.error(); UI.toast(T('Chưa sao chép được. Anh/chị sao chép thủ công giúp em nhé.')); }
        });
        return;
      }
      if (op) {
        /* WhatsApp: wa.me mở chat, mã điền sẵn (1 chạm). Zalo: chép mã trước rồi mở zalo.me (dán mã = chạm thứ 2).
         * openLink gọi ngay trong lần chạm (không chờ Promise chép) để Telegram không chặn vì hết "thao tác người dùng". */
        var ok = op.getAttribute('data-brg-open'), c = codes[ok];
        if (!c || !c.open_url) return;
        PF.haptic.tap();
        if (ok === 'zalo') {
          PF.copyText(c.code).then(function (done) {
            UI.toast(done ? T('Đã chép mã, dán vào Zalo rồi gửi') : T('Chưa sao chép được mã. Anh/chị nhập mã {code} vào Zalo rồi gửi nhé.', { code: c.code }));
          });
        }
        PF.openLink(c.open_url);
        return;
      }
      if (sd) {
        var sk = sd.getAttribute('data-brg-send'); if (sd.getAttribute('aria-busy') === 'true') return;
        PF.haptic.tap(); sd.setAttribute('aria-busy', 'true');
        API.bridgeSend(sk).then(function (r) {
          codes[sk] = r; paint(); PF.haptic.success(); UI.toast(T('Đã gửi link vào chat Telegram với bot.'));
        }, function (er) { sd.removeAttribute('aria-busy'); PF.haptic.error(); say(UI.errorText(er), true); });
        return;
      }
      if (get) {
        var k = parts[1]; if (get.getAttribute('aria-busy') === 'true') return;
        PF.haptic.tap(); get.setAttribute('aria-busy', 'true');
        API.bridgeCode(k).then(function (r) {
          codes[k] = r; paint(); PF.haptic.success();
        }, function (er) {
          get.removeAttribute('aria-busy'); PF.haptic.error();
          if (er && er.status === 409) { loader.reloadQuietly(); say(T('Bot này chưa bật cầu {name} nên chưa lấy mã được.', { name: BRIDGE[k].name }), true); }
          else say(UI.errorText(er), true);
        });
        return;
      }
      if (off) {
        var ch = parts[1];
        PF.haptic.tap();
        PF.confirm(T('Hủy liên kết {name}? Tin chuyển tiếp trên {app} sẽ không về bot nữa. Muốn liên kết lại thì lấy mã mới.', { name: BRIDGE[ch].name, app: BRIDGE[ch].app }), function (ok) {
          if (!ok) return;
          off.setAttribute('aria-busy', 'true');
          API.bridgeUnlink(ch).then(function (r) {
            data = (r && r.status) || data; delete codes[ch]; paint(); PF.haptic.success(); UI.toast(T('Đã hủy liên kết {name}.', { name: BRIDGE[ch].name }));
          }, function (er) { off.removeAttribute('aria-busy'); PF.haptic.error(); say(UI.errorText(er), true); });
        });
      }
    });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================
   * Bai dang hien gi (QA3 Q9, Khanh 23/11 thay mau 19/11: bo "Ca hai", bo dong dau anh, bo mau mac dinh).
   * Cham chi doi tai cho; mot PUT /api/post-settings khi bam "Luu cai dat", than chi gom khoa da doi.
   * Co doi chua luu: dong trang thai "Chua luu" + xac nhan khi dong app; luu xong: "Da luu" + rung + toast.
   * Xem thu: GET /api/post/preview (chi doc) mot lan khi mo man, mot lan sau moi lan luu thanh cong.
   * ===================================================================== */
  var LEVELS = { district: T('Chỉ quận'), ward: T('Quận + phường'), street: T('Thêm tên đường'), full: T('Đầy đủ') };
  var POST_LANGS = [['vi', 'Tiếng Việt'], ['en', 'English'], ['ko', '한국어'], ['zh', '中文'], ['ru', 'Русский']];
  var LANG_NAME = { vi: T('tiếng Việt'), en: T('tiếng Anh'), ko: T('tiếng Hàn'), zh: T('tiếng Trung'), ru: T('tiếng Nga') };
  var POST_SWITCHES = [['show_phone', 'phone', T('Thêm số điện thoại'), T('Hiện ở cuối bài đăng')],
    ['hashtags', 'tag', T('Tự thêm hashtag khu vực'), T('Ví dụ #chothue #danang #sontra')]];
  var POST_SHOWS = [['show_deposit', T('Cọc và thuê tối thiểu')], ['show_costs', T('Chi phí')], ['show_terms', T('Điều kiện thuê')]];
  var POST_KEYS = ['default_lang', 'signature', 'show_phone', 'hashtags', 'location_level', 'show_deposit', 'show_costs', 'show_terms', 'photo_namebar_style', 'photo_namebar_brand'];
  /* NAMEBAR 11/12 (Khanh): dai ten tren anh tai tu man soan bai; hai kieu, Premium duoc tat logo TrueNest. */
  var NAMEBAR_STYLES = [['kem', T('Thẻ kem'), T('Dải kem ghép dưới ảnh, không che ảnh')], ['trong', T('Thẻ trong suốt'), T('Dải kính mờ đè lên mép dưới ảnh')]];
  var namebarInfo = { can_hide_brand: false, link: null };
  var POST_IDLE = T('Đổi xong bấm Lưu cài đặt. Bài đăng mới dùng cài đặt đã lưu.');
  function postVal(k, v) {
    if (k === 'signature') return v || '';
    if (k === 'default_lang' || k === 'location_level') return v;
    if (k === 'photo_namebar_style') return v === 'trong' ? 'trong' : 'kem';
    if (k === 'photo_namebar_brand') return v !== false;
    return !!v;
  }
  function postSwitch(key, on, name) {
    return '<button type="button" class="switch" role="switch" aria-label="' + esc(name) + '" aria-checked="' + (!!on) + '" data-post-key="' + key + '"><i></i></button>';
  }
  function postHtml(s) {
    var tick = I.check(14);
    var content = '<div class="tn-card v3-card v3-spost"><b class="v3-sub">' + esc(T('Nội dung')) + '</b>' +
      '<p class="v3-spost__lb" id="spost-lang">' + esc(T('Ngôn ngữ bài đăng')) + '</p><div class="v3-chips v3-spost__langs" role="group" aria-labelledby="spost-lang">' +
      POST_LANGS.map(function (l) {
        var on = s.default_lang === l[0];
        return '<button type="button" class="v3-chip' + (on ? ' is-on' : '') + '" aria-pressed="' + on + '" data-post-key="default_lang" data-post-value="' + l[0] + '">' + esc(l[1]) + '</button>';
      }).join('') + '</div>' +
      '<label class="v3-spost__lb" for="spost-sig">' + esc(T('Chữ ký cuối bài')) + '</label>' +
      '<textarea id="spost-sig" class="v3-spost__sig" name="signature" maxlength="200" rows="2" placeholder="' + esc(T('Ví dụ: Kevin · 09xx xxx 123 · Zalo')) + '">' + esc(s.signature || '') + '</textarea>' +
      '<p class="tn-fnote">' + esc(T('Tối đa 200 ký tự, 3 dòng.')) + '</p></div>';
    var switches = UI.rows(POST_SWITCHES.map(function (w) {
      return U3.row({ icon: w[1], label: w[2], sub: w[3], pill: postSwitch(w[0], s[w[0]], w[2]) });
    }));
    var address = UI.sec(T('Địa chỉ')) + UI.rows(Object.keys(LEVELS).map(function (k) {
      var on = s.location_level === k;
      return '<button type="button" class="tn-row" role="radio" aria-checked="' + on + '" data-post-key="location_level" data-post-value="' + k + '"><span class="tn-chk" aria-hidden="true">' + tick + '</span><span class="tn-row__lb">' + LEVELS[k] + '</span></button>';
    }));
    var shows = UI.sec(T('Hiển thị')) + UI.rows(POST_SHOWS.map(function (w) {
      return U3.row({ label: w[1], plain: true, pill: postSwitch(w[0], s[w[0]], w[1]) });
    }));
    var locked = !namebarInfo.can_hide_brand;
    var photo = UI.sec(T('Ảnh kèm bài')) + UI.rows(NAMEBAR_STYLES.map(function (st) {
      var on = s.photo_namebar_style === st[0];
      return '<button type="button" class="tn-row" role="radio" aria-checked="' + on + '" data-post-key="photo_namebar_style" data-post-value="' + st[0] + '"><span class="tn-chk" aria-hidden="true">' + tick + '</span><span class="tn-row__lb">' + esc(st[1]) + '<small class="v3-spost__hint">' + esc(st[2]) + '</small></span></button>';
    }).concat([U3.row({ label: T('Hiện logo TrueNest'), plain: true,
      pill: locked ? '<button type="button" class="switch" role="switch" aria-label="' + esc(T('Hiện logo TrueNest')) + '" aria-checked="true" aria-disabled="true" data-namebar-locked><i></i></button>' : postSwitch('photo_namebar_brand', s.photo_namebar_brand, T('Hiện logo TrueNest')) })])) +
      (locked ? '<p class="tn-fnote">' + esc(T('Gói Premium mới tắt được')) + ' · <a href="' + U3.href('/profile/upgrade') + '" data-go="/profile/upgrade">' + esc(T('Xem gói Premium')) + '</a></p>' : '');
    return content + gap(switches) + address + shows + photo +
      '<p class="tn-fnote v3-spost__msg" data-post-msg role="status">' + POST_IDLE + '</p>' +
      '<div class="tn-card v3-card v3-spost-pv" data-post-preview hidden></div>';
  }
  function previewHtml(state, r) {
    var lang = r && r.lang && LANG_NAME[r.lang] ? '<span>' + LANG_NAME[r.lang] + '</span>' : '';
    var head = '<div class="v3-spost-pv__h"><b>' + esc(T('Xem thử bài đăng')) + '</b>' + lang + '</div>';
    if (state === 'loading') return head + '<p class="tn-fnote">' + esc(T('Đang tạo bản xem trước…')) + '</p>';
    if (state === 'error') return head + '<p class="tn-fnote" role="alert">' + esc(r) + '</p>';
    if (!r || !r.listing || !r.text) return head + '<p class="tn-fnote">' + esc(T('Chưa có căn nào để xem trước. Thêm căn đầu tiên để xem bài đăng mẫu.')) + '</p>';
    return head + '<p class="v3-spost-pv__src">' + esc(T('Căn: {name}', { name: r.listing.title || '' })) + '</p><div class="v3-spost-pv__t">' + esc(r.text) + '</div>';
  }
  App.route('/settings/post', T('Bài đăng hiện gì'), function (ctx) {
    ctx.el.innerHTML = U3.page(T('Bài đăng hiện gì'), '<div data-post-settings></div>');
    var body = ctx.el.querySelector('[data-post-settings]');
    var saved = null, draft = null, saving = false, alive = true;
    function changed() {
      var out = {};
      if (!saved) return out;
      POST_KEYS.forEach(function (k) { if (draft[k] !== saved[k]) out[k] = draft[k]; });
      return out;
    }
    function isDirty() { return Object.keys(changed()).length > 0; }
    function say(text, cls) {
      var m = body.querySelector('[data-post-msg]'); if (!m) return;
      m.textContent = text; m.classList.remove('is-bad', 'is-ok', 'is-dirty'); if (cls) m.classList.add(cls);
      m.setAttribute('role', cls === 'is-bad' ? 'alert' : 'status');
    }
    function syncDirty() {
      var d = isDirty();
      PF.setClosingConfirm(d);
      say(d ? T('Chưa lưu: bấm Lưu cài đặt để áp dụng cho bài đăng mới.') : POST_IDLE, d ? 'is-dirty' : '');
    }
    function paintPreview(state, r) {
      var box = body.querySelector('[data-post-preview]'); if (!box) return;
      box.hidden = false;
      box.innerHTML = state === 'session' ? U3.failure(r, T('Chưa tải được bản xem trước')) : previewHtml(state, r);
    }
    function loadPreview() {
      /* Ham API.postPreview() goi GET /api/post/preview (chi doc). Lop API chua co ham nay thi khung an, khong tu goi fetch. */
      if (typeof API.postPreview !== 'function') return;
      paintPreview('loading');
      API.postPreview().then(function (r) { if (alive) paintPreview('ok', r || {}); }, function (e) {
        if (!alive) return;
        if (e && e.status === 401) { paintPreview('session', e); return; }
        var d = (e && e.data) || {};
        paintPreview('error', typeof d.error_vi === 'string' && d.error_vi.trim() ? d.error_vi : T('Chưa tải được bài xem thử'));
      });
    }
    UI.load(body, function () { return API.postSettings(); }, function (r) {
      var s = r.settings || {};
      namebarInfo = r.namebar || { can_hide_brand: false, link: null };
      saved = {}; draft = {};
      POST_KEYS.forEach(function (k) { saved[k] = postVal(k, s[k]); draft[k] = saved[k]; });
      return postHtml(saved);
    }, { what: T('cài đặt bài đăng'), skeleton: UI.skWrap(UI.skRows(4, 'tile')),
      errorHtml: function (e) { return U3.failure(e, T('Không tải được cài đặt bài đăng')); },
      onData: function () { App.refreshChrome(); loadPreview(); },
      onError: function () { saved = null; draft = null; App.refreshChrome(); } });
    body.addEventListener('click', function (e) {
      if (e.target.closest('[data-namebar-locked]')) { PF.haptic.error(); UI.toast(T('Gói Premium mới tắt được')); return; }
      var b = e.target.closest('[data-post-key]'); if (!b || !draft || saving) return;
      var key = b.getAttribute('data-post-key');
      PF.haptic.select();
      if (key === 'default_lang' || key === 'location_level' || key === 'photo_namebar_style') {
        draft[key] = b.getAttribute('data-post-value');
        body.querySelectorAll('[data-post-key="' + key + '"]').forEach(function (x) {
          var on = x.getAttribute('data-post-value') === draft[key];
          x.setAttribute(key === 'default_lang' ? 'aria-pressed' : 'aria-checked', String(on));
          if (key === 'default_lang') x.classList.toggle('is-on', on);
        });
      } else {
        draft[key] = !draft[key];
        b.setAttribute('aria-checked', String(draft[key]));
      }
      syncDirty();
    });
    body.addEventListener('input', function (e) {
      var t = e.target; if (!draft || !t || t.name !== 'signature') return;
      draft.signature = t.value; syncDirty();
    });
    function save() {
      if (!draft || saving) return;
      var patch = changed();
      if (!Object.keys(patch).length) { UI.toast(T('Chưa có thay đổi')); say(T('Chưa có thay đổi để lưu.'), ''); return; }
      saving = true; App.refreshChrome();
      API.setPostSettings(patch).then(function (r) {
        saving = false; if (!alive) return;
        var s = (r && r.settings) || {};
        POST_KEYS.forEach(function (k) {
          if (k in s) saved[k] = postVal(k, s[k]); else if (k in patch) saved[k] = patch[k];
          draft[k] = saved[k];
        });
        var sig = body.querySelector('textarea[name="signature"]'); if (sig && sig.value !== saved.signature) sig.value = saved.signature;
        PF.setClosingConfirm(false); PF.haptic.success();
        var now = new Date(), hh = ('0' + now.getHours()).slice(-2) + ':' + ('0' + now.getMinutes()).slice(-2);
        say(T('Đã lưu ✓ lúc {time}. Bài đăng mới sẽ dùng cài đặt này.', { time: hh }), 'is-ok');
        UI.toast(T('Đã lưu cài đặt bài đăng ✓'));
        App.refreshChrome(); loadPreview();
      }, function (err) {
        saving = false; if (!alive) return;
        PF.haptic.error(); say(UI.errorText(err), 'is-bad'); App.refreshChrome();
      });
    }
    return {
      buttons: function () {
        if (!draft) return {};
        return { main: { text: saving ? T('Đang lưu…') : T('Lưu cài đặt'), disabled: saving, loading: saving, onClick: save } };
      },
      onShow: function () { PF.setClosingConfirm(isDirty()); },
      onHide: function () { PF.setClosingConfirm(false); },
      destroy: function () { alive = false; PF.setClosingConfirm(false); },
      confirmLeave: function (proceed, cancel) {
        if (!isDirty()) { proceed(); return; }
        PF.confirm(T('Bỏ những thay đổi chưa lưu?'), function (ok) { if (ok) { PF.setClosingConfirm(false); proceed(); } else if (cancel) { cancel(); } });
      }
    };
  });

  /* =====================================================================
   * Mac dinh khi dang can (/settings/defaults, DEFAULTS1 29/11). Dich den cua cau "Cai dat > Mac dinh khi dang can" trong bot.
   * Du lieu qua GET/PUT /api/listing-defaults (lop API, khong fetch o day). Moi truong mot nhom lua chon lay tu API
   * (mot nguon voi bot /macdinh) + "Khong dat (hoi tung can)" = PUT value null. Mot nut day "Luu mac dinh".
   * Bon trang thai: tai (khung xuong), loi mang (Thu lai), 401 (huong dan mo lai tu bot); "rong" khong ap dung (luon du 4 truong).
   * ===================================================================== */
  var DEF_NONE = T('Không đặt (hỏi từng căn)');
  var DEF_IDLE = T('Chọn xong bấm Lưu mặc định. Em tự điền các mục này khi tin thiếu và ghi «(mặc định)» trên thẻ; chữ trong bài luôn được ưu tiên.');
  /* Nhãn lựa chọn do máy chủ ghép (db/listing_defaults.py): «Cọc 2 tháng», «Thuê tối thiểu 6 tháng» khớp khuôn rồi điền số; nhãn còn lại tra bảng. */
  function defLabel(t) {
    t = String(t == null ? '' : t);
    var m = /^Cọc (\d+) tháng$/.exec(t); if (m) return T('Cọc {n} tháng', { n: m[1] });
    m = /^Thuê tối thiểu (\d+) tháng$/.exec(t); if (m) return T('Thuê tối thiểu {n} tháng', { n: m[1] });
    return T(t);
  }
  function defVal(v) { return v === null || v === undefined ? '' : String(v); }
  function defHtml(fields, draft) {
    return fields.map(function (f) {
      var cur = draft[f.field];
      var rows = [['', DEF_NONE]].concat((f.choices || []).map(function (c) { return [String(c.value), defLabel(c.label)]; }));
      return UI.sec(T(f.label)) + '<div class="tn-rows v3-grp" role="radiogroup" aria-label="' + esc(T(f.label)) + '">' + rows.map(function (r) {
        var on = r[0] === cur;
        return '<button type="button" class="v3-opt" role="radio" aria-checked="' + on + '" data-df="' + esc(f.field) + '" data-dv="' + esc(r[0]) + '">' +
          '<span class="v3-opt__t"><b>' + esc(r[1]) + '</b></span><span class="v3-radio" aria-hidden="true"></span></button>';
      }).join('') + '</div>';
    }).join('') + '<p class="tn-fnote v3-spost__msg" data-def-msg role="status">' + DEF_IDLE + '</p>';
  }
  App.route('/settings/defaults', T('Mặc định khi đăng căn'), function (ctx) {
    ctx.el.innerHTML = U3.page(T('Mặc định khi đăng căn'), '<div data-def-body></div>');
    var body = ctx.el.querySelector('[data-def-body]');
    var fields = null, saved = null, draft = null, saving = false, alive = true;
    function changed() {
      var out = [];
      if (!fields) return out;
      fields.forEach(function (f) { if (draft[f.field] !== saved[f.field]) out.push(f.field); });
      return out;
    }
    function isDirty() { return changed().length > 0; }
    function say(text, cls) {
      var m = body.querySelector('[data-def-msg]'); if (!m) return;
      m.textContent = text; m.classList.remove('is-bad', 'is-ok', 'is-dirty'); if (cls) m.classList.add(cls);
      m.setAttribute('role', cls === 'is-bad' ? 'alert' : 'status');
    }
    function syncDirty() {
      var d = isDirty();
      PF.setClosingConfirm(d); App.refreshChrome();
      say(d ? T('Chưa lưu: bấm Lưu mặc định để áp dụng cho căn mới.') : DEF_IDLE, d ? 'is-dirty' : '');
    }
    UI.load(body, function () { return API.listingDefaults(); }, function (r) {
      fields = (r && r.fields) || [];
      saved = {}; draft = {};
      fields.forEach(function (f) { saved[f.field] = defVal(f.value); draft[f.field] = saved[f.field]; });
      return defHtml(fields, draft);
    }, { what: T('mặc định khi đăng căn'), skeleton: UI.skWrap(UI.skRows(4, 'tile') + gap(UI.skRows(4, 'tile'))),
      errorHtml: function (e) { return U3.failure(e, T('Chưa tải được cài đặt mặc định'), T('Kiểm tra kết nối mạng rồi thử lại. Cài đặt mặc định đã lưu vẫn được giữ nguyên.')); },
      onData: function () { App.refreshChrome(); },
      onError: function () { fields = null; App.refreshChrome(); } });
    body.addEventListener('click', function (e) {
      var b = e.target.closest('[data-df]'); if (!b || !draft || saving) return;
      var field = b.getAttribute('data-df');
      PF.haptic.select();
      draft[field] = b.getAttribute('data-dv');
      body.querySelectorAll('[data-df="' + field + '"]').forEach(function (x) {
        x.setAttribute('aria-checked', String(x.getAttribute('data-dv') === draft[field]));
      });
      syncDirty();
    });
    function save() {
      if (!fields || saving) return;
      var todo = changed();
      if (!todo.length) { UI.toast(T('Chưa có thay đổi')); say(T('Chưa có thay đổi để lưu.'), ''); return; }
      saving = true; App.refreshChrome();
      (function next(i) {
        if (i >= todo.length) {
          saving = false; if (!alive) return;
          PF.setClosingConfirm(false); PF.haptic.success();
          say(T('Đã lưu ✓. Căn mới sẽ tự điền theo mặc định.'), 'is-ok'); UI.toast(T('Đã lưu mặc định ✓')); App.refreshChrome();
          return;
        }
        var field = todo[i];
        API.setListingDefault(field, draft[field] === '' ? null : draft[field]).then(function () {
          saved[field] = draft[field]; if (alive) next(i + 1);
        }, function (err) {
          saving = false; if (!alive) return;
          PF.haptic.error(); say(UI.errorText(err), 'is-bad'); App.refreshChrome();
        });
      })(0);
    }
    return {
      buttons: function () {
        if (!fields) return {};
        return { main: { text: saving ? T('Đang lưu…') : T('Lưu mặc định'), disabled: saving, loading: saving, onClick: save } };
      },
      onShow: function () { PF.setClosingConfirm(isDirty()); },
      onHide: function () { PF.setClosingConfirm(false); },
      destroy: function () { alive = false; PF.setClosingConfirm(false); },
      confirmLeave: function (proceed, cancel) {
        if (!isDirty()) { proceed(); return; }
        PF.confirm(T('Bỏ những thay đổi chưa lưu?'), function (ok) { if (ok) { PF.setClosingConfirm(false); proceed(); } else if (cancel) { cancel(); } });
      }
    };
  });

  /* =====================================================================
   * Thong bao (cong tac luu ngay: PUT /api/notify/prefs)
   * ===================================================================== */
  var PREF_UI = {
    notify_match: ['users', 'Khi có khách của môi giới khác khớp căn của __ADDRESS__'],
    notify_booking: ['calendar', 'Nhắc lại khi khách đặt lịch qua trang giới thiệu căn mà __ADDRESS__ chưa phản hồi'],
    notify_viewing: ['clock', 'Nhắc lịch xem nhà sắp tới'],
    notify_followup: ['bell', 'Nhắc khách và tin cũ cần xử lý'],
    notify_quality: ['alert', 'Khi một tin sắp bị trừ điểm vì quá cũ'],
    notify_trial: ['tag', 'Nhắc khi sắp hết lượt thử liên môi giới, và khi gói Premium hết hạn'],
    notify_digest: ['doc', 'Bản tin tóm tắt sáng, trưa và tối'],
    notify_news: ['bolt', 'Tính năng mới của TrueNest'],
    /* PILOTBUG: câu phụ chờ Khanh duyệt sáng 07/12 */
    notify_pilot: ['clipboard', 'Nhắc việc nên thử ngày 1, 3, 7 khi đang dùng thử']
  };
  var NOTIFY_GROUPS = [[T('Việc cần làm'), ['notify_match', 'notify_booking', 'notify_viewing', 'notify_followup']], [T('Khác'), ['notify_quality', 'notify_trial', 'notify_digest', 'notify_pilot', 'notify_news']]];
  function notifyRow(p) {
    var meta = PREF_UI[p.key] || ['alert', ''], name = UI.stripLeadingEmoji(p.label || p.key);
    name = T(name);
    return U3.row({ icon: meta[0], label: name, sub: meta[1] ? UI.addressText(meta[1]) : '',
      pill: '<button type="button" class="switch" role="switch" aria-label="' + esc(name) + '" aria-checked="' + (p.enabled ? 'true' : 'false') + '" data-key="' + esc(p.key) + '"><i></i></button>' });
  }
  var QUIET_MODES = [['off', T('Tắt')], ['night', '23:00-6:00'], ['custom', T('Tuỳ chọn')]];
  function quietHtml(q) {
    q = q || {}; var mode = q.mode || 'off';
    return '<div class="tn-card v3-card v3-quiet-card"><b class="v3-sub">' + esc(T('Giờ yên lặng')) + '</b><div class="v3-quiet" role="radiogroup" aria-label="' + esc(T('Giờ yên lặng')) + '">' + QUIET_MODES.map(function (m) {
      return '<button type="button" role="radio" aria-checked="' + (m[0] === mode) + '" data-quiet="' + m[0] + '">' + esc(m[1]) + '</button>';
    }).join('') + '</div>' + (mode === 'custom' ? '<div class="v3-quiet__t"><label>' + esc(T('Từ')) + '<input type="time" data-quiet-time="start" value="' + esc(q.start || '22:00') + '"></label>' +
      '<label>' + esc(T('Đến')) + '<input type="time" data-quiet-time="end" value="' + esc(q.end || '06:00') + '"></label></div>' : '') +
      '<p class="tn-fnote">' + esc(T('Tính theo giờ Việt Nam.')) + '</p></div>';
  }
  function notifyHtml(d) {
    var prefs = d.prefs || [];
    if (!prefs.length) return '';
    var known = {}, h = '';
    NOTIFY_GROUPS.forEach(function (g) {
      var rows = prefs.filter(function (p) { return g[1].indexOf(p.key) >= 0; });
      rows.forEach(function (p) { known[p.key] = true; });
      if (rows.length) h += UI.sec(g[0]) + UI.rows(rows.map(notifyRow));
    });
    var rest = prefs.filter(function (p) { return !known[p.key]; });
    if (rest.length) h += UI.sec(T('Khác')) + UI.rows(rest.map(notifyRow));
    return h + '<div data-quiet-box>' + quietHtml(d.quiet) + '</div><p class="tn-fnote" data-msg role="status">' + esc(T('Thông báo gửi qua tin nhắn của bot trong Telegram.')) + '</p>';
  }
  App.route('/profile/notifications', T('Thông báo'), function (ctx) {
    ctx.el.innerHTML = U3.page(T('Thông báo'), '<div data-body></div>');
    var body = ctx.el.querySelector('[data-body]');
    UI.load(body, function () { return API.notifyPrefs().then(function (d) { quiet = (d && d.quiet) || quiet; return d; }); }, notifyHtml, {
      what: T('cài đặt thông báo'), skeleton: UI.skWrap(UI.skRows(4, 'tile') + gap(UI.skRows(3, 'tile'))),
      errorHtml: function (e) { return U3.failure(e, T('Không tải được cài đặt thông báo')); },
      empty: UI.emptyState('alert', T('Chưa có cài đặt thông báo'), T('Máy chủ chưa trả về loại thông báo nào.')),
      onData: function () { U3.nativeDateTime(body); }
    });
    var NORMAL = T('Thông báo gửi qua tin nhắn của bot trong Telegram.');
    body.addEventListener('change', function (e) {
      var t = e.target && e.target.closest && e.target.closest('[data-quiet-time]'); if (!t || quiet.mode !== 'custom') return;
      var next = { mode: 'custom', start: quiet.start, end: quiet.end }; next[t.getAttribute('data-quiet-time')] = t.value;
      if (/^\d\d:\d\d$/.test(next.start || '') && /^\d\d:\d\d$/.test(next.end || '')) saveQuiet(next);
    });
    var quiet = { mode: 'off', start: null, end: null };
    function paintQuiet() { var box = body.querySelector('[data-quiet-box]'); if (box) { box.innerHTML = quietHtml(quiet); U3.nativeDateTime(box); } }
    function saveQuiet(next) {
      var was = quiet; quiet = next; paintQuiet();
      var payload = { mode: next.mode }; if (next.mode === 'custom') { payload.start = next.start; payload.end = next.end; }
      API.setNotifyQuiet(payload).then(function () { PF.haptic.success(); }, function (er) {
        PF.haptic.error(); quiet = was; paintQuiet();
        var msg = body.querySelector('[data-msg]'); if (msg) { msg.textContent = UI.errorText(er); msg.classList.add('is-bad'); }
      });
    }
    body.addEventListener('click', function (e) {
      var qb = e.target.closest('[data-quiet]');
      if (qb) {
        PF.haptic.select();
        var mode = qb.getAttribute('data-quiet');
        saveQuiet({ mode: mode, start: mode === 'custom' ? (quiet.start || '23:00') : null, end: mode === 'custom' ? (quiet.end || '06:00') : null });
        return;
      }
      var sw = e.target.closest('.switch'); if (!sw || sw.getAttribute('aria-busy') === 'true') return;
      var msg = body.querySelector('[data-msg]');
      var was = sw.getAttribute('aria-checked') === 'true', now = !was;
      PF.haptic.select();
      sw.setAttribute('aria-checked', String(now)); sw.setAttribute('aria-busy', 'true');
      if (msg) { msg.textContent = NORMAL; msg.classList.remove('is-bad'); }
      API.setNotifyPref(sw.getAttribute('data-key'), now).then(function () {
        sw.removeAttribute('aria-busy'); PF.haptic.success();
      }, function (er) {
        sw.removeAttribute('aria-busy'); sw.setAttribute('aria-checked', String(was)); PF.haptic.error();
        if (msg) { msg.textContent = UI.errorText(er); msg.classList.add('is-bad'); }
      });
    });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================
   * Ho so
   * ===================================================================== */
  function bar(label, v) {
    var known = v != null;
    return '<div class="v3-bar"><span>' + esc(label) + '</span><b class="v3-num">' + (known ? Math.round(v) + '%' : '—') + '</b>' + UI.meter(known ? v : 0, label) + '</div>';
  }
  function copyLink(text) {
    PF.copyText(text).then(function (ok) { if (ok) { PF.haptic.success(); UI.toast(T('Đã sao chép liên kết mời.')); } else { PF.haptic.error(); UI.toast(T('Chưa sao chép được. Anh/chị sao chép thủ công giúp em nhé.')); } });
  }
  function profileHtml(p) {
    var s = p.stats || {}, score = p.score == null ? null : Math.round(num(p.score));
    var key = score == null ? 'rest' : score >= 80 ? 'open' : score >= 50 ? 'soon' : 'urgent';
    var exp = p.tier && p.tier !== 'free' && p.tier_expires_at ? ' ' + T('· đến {date}', { date: UI.dayShort(p.tier_expires_at) }) : '';
    var h = '<div class="v3-id">' + UI.avatar(p.name || T('Môi giới'), 64) + '<div class="v3-id__t"><h1 class="v3-h1">' + esc(p.name || T('Môi giới')) + '</h1>' +
      '<span class="v3-bd">' + esc(T('Gói ' + (TIER[p.tier] || p.tier || ''))) + '</span><div class="v3-mono">' + esc((p.phone || T('Chưa có số điện thoại')) + exp) + '</div></div></div>';
    h += '<div class="v3-tiles">' +
      U3.tile({ icon: 'building', acc: 'blue', label: T('Căn đang đăng'), value: num(s.active_listings), hint: TN('trên {n} căn', num(s.total_listings)) }) +
      U3.tile({ icon: 'check', acc: 'green', label: T('Căn đã thuê'), value: num(s.rented_listings), hint: T('đã chốt') }) + '</div>';
    h += UI.sec(T('Điểm uy tín')) + '<div class="tn-card tn-chart tn-chart--row v3-card">' +
      UI.donut({ segs: [{ key: key, v: score || 0 }, { key: 'rest', v: Math.max(100 - (score || 0), 0) }], center: score == null ? '—' : score, centerLabel: '/100', aria: score == null ? T('Chưa có điểm uy tín') : T('Điểm uy tín {n} trên 100', { n: score }) }) +
      '<div class="v3-bars">' + bar(T('Độ đầy đủ của tin đăng (60%)'), p.completeness == null ? null : num(p.completeness)) + bar(T('Độ mới của tin (40%)'), p.freshness == null ? null : num(p.freshness)) +
      (num(p.false_refresh_reports) > 0 ? '<div class="tn-hint">' + esc(T('Trừ {n} điểm do báo sai trạng thái', { n: num(p.false_refresh_reports) * 10 })) + '</div>' : '') + '</div></div>';
    return h;
  }
  function referralHtml(r) {
    var inv = num(r.invited), ok = num(r.qualified), need = num(r.needed);
    return '<div class="tn-card tn-ref v3-card"><div class="tn-ref__top">' + UI.tile('userPlus', 'orange', 36, 20) + '<div class="tn-ref__t"><b>' + esc(T('Mời bạn bè dùng TrueNest')) + '</b><span class="tn-hint">' + esc(T('Đã mời {a} · đủ điều kiện {b}/{c}', { a: inv, b: ok, c: need })) + '</span></div></div>' +
      UI.meter(need ? ok / need * 100 : 0, T('Tiến độ giới thiệu')) +
      (r.link ? '<button type="button" class="tn-btn tn-btn--soft tn-ref__btn" data-copy="' + esc(r.link) + '">' + I.link(16) + esc(T('Sao chép liên kết mời')) + '</button>' : '') + '</div>';
  }
  function sponsorCreditHtml(profile, credit) {
    var item = profile && profile.sponsor_credit;
    if (!item || !item.show) return '';
    var open = credit && (credit.topup_open || credit.pending);
    var row = { icon: 'circleDollar', label: T('Credit quảng cáo: {n}', { n: num(item.available) }) };
    if (open) row.to = '/credit'; else row.plain = true;
    return UI.sec(T('Quảng cáo căn')) + UI.rows([U3.row(row)]);
  }
  App.route('/profile', T('Hồ sơ'), function (ctx) {
    ctx.el.innerHTML = '<div class="tn-page v3-page"><h1 class="sr-only">' + esc(T('Hồ sơ')) + '</h1><div data-b="me"></div><div data-zref>' + UI.sec(T('Giới thiệu bạn bè')) + '<div data-b="ref"></div></div>' + UI.sec(T('Tài khoản')) + '<div data-b="acct"></div><div data-b="credit"></div></div>';
    var q = function (k) { return ctx.el.querySelector('[data-b=' + k + ']'); };
    var link = UI.failLink(q('me'), ctx.el.querySelector('[data-zref]'));   /* hai khối cùng lỗi cùng kiểu: chỉ hiện lỗi một lần */
    UI.load(q('me'), function () { return API.profile(); }, function (p) {
      q('credit').innerHTML = sponsorCreditHtml(p, null);
      paintAcct(p.pilot);
      if (p.sponsor_credit && p.sponsor_credit.show) {
        API.credit().then(function (credit) { q('credit').innerHTML = sponsorCreditHtml(p, credit); }, function () {});
      }
      return profileHtml(p);
    }, link.a({
      what: T('hồ sơ'), skeleton: UI.skWrap('<div class="v3-id">' + UI.sb('64px', 64, 'border-radius:50%;flex:none') + '<div style="flex:1">' + UI.sb('50%', 18) + UI.sb('35%', 14, 'margin-top:8px') + '</div></div>' + gap(UI.skTiles(2)))
    }));
    var refLoad = UI.load(q('ref'), function () { return API.referral(); }, referralHtml,
      link.b({ what: T('thông tin giới thiệu'), skeleton: UI.skWrap(UI.skCard(30)), errorHtml: function (e) { return UI.blockError(e); } }));
    link.onRetry(refLoad.reload);
    /* TRIALPROFILE 10/12 (Khanh): số lượt dùng thử là một dòng ở Hồ sơ (chip trang chính đã bỏ); chỉ hiện khi đang dùng thử (profile.pilot.on). */
    function paintAcct(pl) {
      var rows = [];
      if (pl && pl.on) rows.push(U3.row({ to: '/trial', icon: 'check', label: T('Dùng thử'), val: num(pl.done) + '/' + num(pl.total || 15) }));
      rows.push(U3.row({ to: '/profile/edit', icon: 'pencil', label: T('Sửa hồ sơ'), sub: T('Tên, số điện thoại, Zalo, Facebook, cách xưng hô') }),
        U3.row({ to: '/profile/upgrade', icon: 'crown', label: T('Nâng cấp gói'), sub: T('Thêm quyền lợi cho tài khoản') }));
      q('acct').innerHTML = UI.rows(rows);
    }
    paintAcct(null);
    ctx.el.addEventListener('click', function (e) {
      var b = e.target.closest('[data-copy]'); if (!b) return;
      PF.haptic.tap(); copyLink(b.getAttribute('data-copy'));
    });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================
   * Nang cap goi. The goi lay tu plan_cards cua may chu (price_vnd, benefits_vi, transfer_info).
   * Gui yeu cau: POST /api/premium/request { tier } (khong idempotent: khoa nut khi dang gui).
   * Nut day tu ve (mot chinh + mot phu); loi tu choi (error_vi) hien nguyen van.
   * ===================================================================== */
  var FEATURE = { xbroker_match: 'Liên môi giới: trả lời yêu cầu không giới hạn' };
  /* db.brokers.plan_cards trả câu này khi quản trị chưa cài ngân hàng/MoMo: không cho môi giới thấy (V3FIX 27/11). */
  var NO_TRANSFER = 'Chưa cài thông tin chuyển khoản';
  /* PAYSAFE (04/12): hai câu chép nguyên văn db/paysafe_text.py R5_TITLE_VI và phần chữ của R1_CODE_VI (test so). */
  var SAFE_TITLE = T('Gói của tôi'), SAFE_CODE = T('Mã tài khoản: ');
  function planCard(pl, cur, pend, safe) {
    var lines = pl.benefits_vi || [];
    return '<article class="v3-plan' + (pl.tier === cur ? ' is-cur' : '') + '"><b class="v3-plan__n">' + esc(tierName(pl.tier)) + '</b>' +
      (pl.tier === cur ? '<span class="v3-bd">' + esc(T('Gói hiện tại')) + '</span>' : pl.tier === pend ? '<span class="v3-bd v3-bd--soft">' + esc(T('Đang chờ duyệt')) + '</span>' : '') +
      (safe ? '' : '<div class="v3-plan__p v3-num">' + (pl.price_vnd ? esc(vnd(pl.price_vnd).replace(' đ', ' ₫')) : '0 ₫') + '</div>' + (pl.price_vnd ? '<div class="v3-plan__u">' + esc(T('mỗi tháng')) + '</div>' : '')) +
      (lines.length ? '<ul class="tn-ticks">' + lines.map(function (x) { return '<li>' + I.check(16) + '<span>' + esc(UI.sv(x)) + '</span></li>'; }).join('') + '</ul>' : '') +
      /* FEEBLOCK: Premium khong bao gom khach TrueNest (note_vi tu plan_cards; hien tren the Premium, mau 08). */
      (pl.note_vi && pl.tier === 'premium' ? '<div class="v3-plan__x">' + '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg><span>' + esc(UI.sv(pl.note_vi)) + '</span></div>' : '') +
      (pl.price_vnd && pl.transfer_info && String(pl.transfer_info).trim() !== NO_TRANSFER ?'<div class="tn-plan__bank"><span class="tn-hint">' + esc(T('Chuyển khoản')) + '</span><div class="tn-plan__bt">' + esc(pl.transfer_info) + '</div></div>' : '') + '</article>';
  }
  /* PAYSAFE: tiêu đề là hàm để setTitle(SAFE_TITLE) đổi được khi chế độ an toàn bật (router.js chỉ đổi tiêu đề hàm). */
  App.route('/profile/upgrade', function (data) { return data || T('Nâng cấp gói'); }, function (ctx) {
    ctx.el.innerHTML = U3.page(T('Nâng cấp gói'), '<div data-body></div>');
    var body = ctx.el.querySelector('[data-body]'), asking = false, askErr = '', handle = null;
    body.addEventListener('click', function (ev) {
      var trial = ev.target.closest('[data-trial]');
      if (trial && !asking) {
        asking = true; trial.disabled = true; PF.haptic.tap();
        API.startPersonalTrial().then(function () {
          asking = false; PF.haptic.success(); UI.toast(T('Đã bắt đầu 14 ngày dùng thử Premium.')); handle.reload();
        }, function (e) { asking = false; trial.disabled = false; PF.haptic.error(); UI.toast(UI.errorText(e)); });
        return;
      }
      var b = ev.target.closest('[data-ask]'); if (!b || asking) return;
      var tier = b.getAttribute('data-ask');
      asking = true; askErr = ''; PF.haptic.tap(); b.disabled = true;
      API.requestPremium(tier).then(function () {
        asking = false; PF.haptic.success(); UI.toast(T('Đã gửi yêu cầu nâng cấp {plan}', { plan: tierName(tier) })); handle.reload();
      }, function (e) {
        asking = false; PF.haptic.error(); askErr = UI.errorText(e);
        /* pending_exists / not_upgrade: tai lai de the khop trang thai that; loi may chu van giu trong askErr. */
        if (e.status === 409) { handle.reload(); return; }
        b.disabled = false;
        var box = body.querySelector('[data-asknote]'); if (box) { box.hidden = false; box.textContent = askErr; }
      });
    });
    handle = UI.load(body, function () { return API.premiumStatus(); }, function (st) {
      var safe = !!st.safe_mode;
      if (safe) {
        if (ctx.setTitle) ctx.setTitle(SAFE_TITLE);
        var head = ctx.el.querySelector('h1'); if (head) head.textContent = SAFE_TITLE;
      }
      var cur = st.tier || 'free', exp = num(st.tier_expires_at), days = exp ? Math.ceil((exp - Date.now() / 1000) / 86400) : 0;
      var pend = st.pending ? st.pending.tier_requested : '';
      var planLine = !(exp && cur !== 'free') ? T('Gói đang dùng: {plan}', { plan: tierName(cur) }) : days > 0 ? TN('Gói đang dùng: {plan} · đến {date} (còn {n} ngày)', days, { plan: tierName(cur), date: UI.dayShort(exp) }) : T('Gói đang dùng: {plan} · đến {date}', { plan: tierName(cur), date: UI.dayShort(exp) });
      var h = '<p class="v3-sub v3-mono">' + esc(planLine) + '</p>';
      if (st.pending) h += '<div class="tn-card v3-card" role="status">' + UI.note('clock', st.pending.created_at ? T('Yêu cầu nâng cấp {plan} đang chờ duyệt (gửi {date}).', { plan: tierName(pend), date: UI.dayShort(st.pending.created_at) }) : T('Yêu cầu nâng cấp {plan} đang chờ duyệt.', { plan: tierName(pend) })) + '</div>';
      if (askErr) h += '<p class="form-error" role="alert">' + esc(askErr) + '</p>';
      var plans = st.plans || [];
      if (safe) h += '<p class="v3-sub v3-mono">' + SAFE_CODE + esc(st.account_code || '') + '</p>';
      h += '<div class="v3-plans">' + plans.map(function (pl) { return planCard(pl, cur, pend, safe); }).join('') + '</div><p class="form-error" role="alert" data-asknote hidden></p>';
      if (!safe) h += '<p class="tn-fnote">' + esc(T('Thanh toán trước theo chu kỳ 30 ngày, không tự động gia hạn và không hoàn tiền cho kỳ đã thanh toán.')) + '</p>';
      var tr = Object.keys(st.trials || {}).filter(function (f) { return FEATURE[f]; });
      if (tr.length) {
        h += UI.sec(UI.addressText('Lượt dùng thử của __ADDRESS__')) + UI.rows(tr.map(function (f) {
          var t = st.trials[f], unl = t.remaining === -1;
          return U3.row({ icon: 'link', label: T(FEATURE[f]).replace(' không giới hạn', '').replace(': trả lời yêu cầu', '').replace(': unlimited replies to requests', ''),
            pill: UI.pill(unl ? T('Không giới hạn') : T('còn {r}/{l} lượt', { r: t.remaining, l: t.limit }), unl || t.remaining > 1 ? 'open' : t.remaining === 1 ? 'soon' : 'urgent') });
        }));
      }
      if (!safe) h += '<p class="v3-note">' + I.lock(16) + '<span>' + esc(T('Yêu cầu nâng cấp được admin duyệt thủ công sau khi nhận chuyển khoản.')) + '</span></p>';
      /* Nut day: dung mot hanh dong chinh (gui yeu cau nang cap), mot nut phu (dung thu) khi con. PAYSAFE: khong nut nang cap. */
      var up = safe ? null : plans.filter(function (pl) { return (RANK[pl.tier] || 0) > (RANK[cur] || 0) && pl.price_vnd; })[0];
      if (up && !st.pending) {
        h += '<div class="v3-bottombar"><button type="button" class="v3-bbtn v3-bbtn--main" data-ask="' + esc(up.tier) + '">' + esc(T('Nâng cấp {plan}', { plan: tierName(up.tier) })) + '</button>' +
          (st.trial_available ? '<button type="button" class="v3-bbtn v3-bbtn--soft" data-trial>' + esc(T('Thử 14 ngày')) + '</button>' : '') + '</div>';
      } else if (st.trial_available) {
        h += '<div class="v3-bottombar"><button type="button" class="v3-bbtn v3-bbtn--main" data-trial>' + esc(T('Dùng thử Premium 14 ngày')) + '</button></div>';
      }
      return h;
    }, { what: T('thông tin gói'), skeleton: UI.skWrap(UI.skCard(10) + gap(UI.skCard(60))) });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================
   * Tro giup (/help). Mo dau bang 4 danh muc (Dang can, Gui can cho khach, Tra loi khach, Quan ly), mo rong tai cho
   * (HELPMODES, Khanh duyet mau 29/11): moi che do 3 buoc + 1 dong gioi han, moi lenh 1 dong cham de chep; dong cuoi
   * "Tat ca lenh" mo trang con /help/all. Tat ca doc GET /api/help, tuc account/help_commands.py (che do + lenh cung
   * mot nguon voi menu lenh cua bot, bot = web). Che do chua gop vao main co nhan "Sap co" (co SOON_MODES o nguon).
   * Bon trang thai cho ca hai trang: tai (khung xuong), rong, loi mang (Thu lai), 401 (mo lai tu bot).
   * Cham mot dong co lenh de chep; dong la mau (ma ZN-..., so 1, 2, 3) khong chep. Trang tra cuu: khong nut day.
   * ===================================================================== */
  /* BROKER-EN lượt 2: chữ máy chủ (account/help_commands.py) dịch lúc vẽ; khoá «chữ Việt|help» ưu tiên khi chữ trần còn nghĩa khác. */
  function ht(s) { var r = TK(s, s + '|help'); return r !== s ? r : T(s); }
  function helpCmdRow(c) {
    var inner = '<span class="tn-row__lb"><b class="v3-help__cmd">' + esc(c.cmd) + '</b><span class="tn-row__sub">' + esc(ht(c.text)) + '</span></span>' +
      '<span class="tn-row__val v3-help__where">' + esc(c.where_label) + '</span>';
    if (!c.copy) return '<div class="tn-row tn-row--plain v3-help__row">' + inner + '</div>';
    return '<button type="button" class="tn-row tn-row--plain v3-help__row" data-copy="' + esc(c.copy) + '" aria-label="' + esc(T('Chép {cmd}', { cmd: c.copy })) + '">' + inner +
      '<span class="tn-row__chev v3-help__cp" aria-hidden="true">' + I.clipboard(16) + '</span></button>';
  }
  function helpGroupsHtml(d) {
    var groups = (d && d.groups || []).filter(function (g) { return g.items && g.items.length; });
    if (!groups.length) return '';
    return '<p class="v3-note">' + I.clipboard(16) + '<span>' + esc(T('Chạm vào một lệnh để sao chép, rồi dán vào khung chat. Cột bên phải cho biết nơi sử dụng lệnh.')) + '</span></p>' +
      groups.map(function (g) { return UI.sec(ht(g.title)) + UI.rows(g.items.map(helpCmdRow)); }).join('');
  }
  function helpIcon(names) {
    for (var i = 0; i < names.length; i++) if (I[names[i]]) return names[i];
    return 'help';
  }
  function helpModeHtml(k, m) {
    var steps = m.steps.map(function (t, i) {
      return '<div class="v3-hm__step">' + UI.numTile(i + 1, m.acc) + '<span class="v3-hm__t">' + esc(ht(t)) + '</span></div>';
    }).join('');
    return '<div class="v3-hm" data-hm="' + esc(k) + '">' +
      UI.row({ label: ht(m.title), pill: m.soon ? UI.pill(T('Sắp có'), 'soon') : '', btn: 'data-hm-toggle aria-expanded="false"' }) +
      '<div class="v3-hm__body">' + steps + '<div class="v3-hm__lim">' + I.help(14) + '<span>' + esc(ht(m.limit)) + '</span></div></div></div>';
  }
  function helpCatCmdHtml(c) {
    var inner = '<b>' + esc(c.cmd) + '</b><span>' + esc(ht(c.text)) + '</span>' + I.clipboard(14);
    if (!c.copy) return '<div class="v3-hm__cmd">' + inner + '</div>';
    return '<button type="button" class="v3-hm__cmd" data-copy="' + esc(c.copy) + '" aria-label="' + esc(T('Chép {cmd}', { cmd: c.copy })) + '">' + inner + '</button>';
  }
  function helpHomeHtml(d) {
    var cats = (d && d.categories || []).filter(function (c) { return c.items && c.items.length; });
    var report = U3.row({ to: '/support', icon: 'alert', label: T('Hỗ trợ'), sub: T('Gõ /hotro trong cuộc trò chuyện với bot hoặc gửi yêu cầu tại đây') });   /* HOTRO A2 */
    // Empty catalogue: keep the empty state (4 states rule) and still offer «Hỗ trợ».
    if (!cats.length) return UI.rows([report]) + UI.emptyState('help', T('Chưa có hướng dẫn'), T('Chưa nhận được nội dung hướng dẫn từ hệ thống.'));
    var modes = d.modes || {};
    var html = cats.map(function (c) {
      var inner = c.items.map(function (it) {
        if (it.mode) return modes[it.mode] ? helpModeHtml(it.mode, modes[it.mode]) : '';
        return it.cmd ? helpCatCmdHtml(it.cmd) : '';
      }).join('');
      return '<div class="v3-hm" data-hm="' + esc(c.k) + '">' +
        UI.row({ icon: helpIcon(c.icon || []), label: ht(c.title), val: String(c.items.length), btn: 'data-hm-toggle aria-expanded="false"' }) +
        '<div class="v3-hm__sub">' + inner + '</div></div>';
    }).join('');
    return UI.rows([report + html + U3.row({ to: '/help/all', icon: 'clipboard', label: T('Tất cả lệnh') })]);
  }
  function helpBind(body) {
    body.addEventListener('click', function (e) {
      var t = e.target.closest('[data-hm-toggle]');
      if (t) {
        PF.haptic.tap();
        var open = t.parentNode.classList.toggle('is-open');
        t.setAttribute('aria-expanded', open ? 'true' : 'false');
        return;
      }
      var cp = e.target.closest('[data-copy]');
      if (!cp) return;
      PF.haptic.tap();
      var text = cp.getAttribute('data-copy');
      PF.copyText(text).then(function (ok) {
        if (ok) { PF.haptic.success(); UI.toast(T('Đã chép {cmd}', { cmd: text })); } else { PF.haptic.error(); UI.toast(T('Chưa sao chép được. Hãy nhập lệnh này thủ công.')); }
      });
    });
  }
  function helpLoad(ctx, title, render, empty, skeleton) {
    ctx.el.innerHTML = U3.page(title, '<div data-cmds></div>');
    var body = ctx.el.querySelector('[data-cmds]');
    UI.load(body, function () { return API.helpCommands(); }, render, {
      what: T('danh sách lệnh'), skeleton: skeleton,
      errorHtml: function (e) { return U3.failure(e, T('Không tải được danh sách lệnh'), T('Kiểm tra mạng rồi thử lại.')); },
      empty: empty
    });
    helpBind(body);
    return { buttons: function () { return {}; } };
  }
  App.route('/help', T('Hướng dẫn'), function (ctx) {
    return helpLoad(ctx, T('Hướng dẫn'), helpHomeHtml,
      UI.emptyState('help', T('Chưa có hướng dẫn'), T('Chưa nhận được nội dung hướng dẫn từ hệ thống.')),
      UI.skWrap(UI.skRows(5)));
  });
  App.route('/help/all', T('Tất cả lệnh'), function (ctx) {
    return helpLoad(ctx, T('Tất cả lệnh'), helpGroupsHtml,
      UI.emptyState('help', T('Chưa có lệnh nào'), T('Chưa nhận được danh sách lệnh của bot từ hệ thống.')),
      UI.skWrap(UI.skRows(4) + gap(UI.skRows(3))));
  });
})();
