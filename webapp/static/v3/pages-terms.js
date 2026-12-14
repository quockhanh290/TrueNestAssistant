/* CONSENTGATE: /terms plus two full-text readers. Empty does not apply because versioned legal files are required.
 * Four states are loading, network error, expired 401 and data. All network access uses TrueNestAPI; all legal
 * document text is escaped before insertion. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp;
  var PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, esc = UI.esc, T = UI.T || function (x) { return x; };
  var COPY = {
    sum: 'Để giúp anh/chị đăng căn và tìm khách, em lưu tên, số điện thoại, tin và ảnh anh/chị gửi, và dùng AI Claude (Anthropic, Hoa Kỳ) để đọc tin. Số điện thoại và địa chỉ chi tiết không hiện trên danh mục cho thuê của hệ thống TrueNest. Anh/chị xem, sửa, xóa hoặc rút đồng ý được bất cứ lúc nào qua hotro@truenest.vn.',
    tos: 'Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách {rate} hoa hồng, chỉ áp dụng cho khách giao dịch với tôi thông qua hệ thống TrueNest, không áp dụng cho khách của cá nhân tôi được quản lý thông qua hệ thống TrueNest.',
    tosRent: 'Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách {rate} một tháng tiền nhà cho mỗi 12 tháng thuê, chỉ áp dụng cho khách giao dịch với tôi thông qua hệ thống TrueNest, không áp dụng cho khách của cá nhân tôi được quản lý thông qua hệ thống TrueNest.',
    privacy: 'Tôi đồng ý TrueNest xử lý dữ liệu cá nhân của tôi theo Chính sách quyền riêng tư.',
    grace: 'Anh/chị đồng ý trước ngày {date} để tiếp tục dùng Daisy.',
    agree: 'Tôi đồng ý',
    eff: 'Áp dụng từ ngày {date}',
    pend: 'Thay đổi từ {date}: {changes}.'
  };

  /* TERMSYNC: Vietnam-time date text, dd/mm/yyyy (or dd/mm). */
  function vnDate(ts, short) { var p = new Date((Number(ts) + 7 * 3600) * 1000).toISOString().slice(0, 10).split('-').reverse(); return (short ? p.slice(0, 2) : p).join('/'); }
  function dateText(ts) { return ts ? (UI.fmtDate ? UI.fmtDate(ts) : UI.fmtDateTime(ts)) : '' ; }
  function checkRow(name, text, checked, vars) {
    return '<label class="tn-card v3-card v3-cg__chk"><input type="checkbox" data-check="' + name + '"' + (checked ? ' checked' : '') + '> <span>' + esc(T(text, vars)) + '</span></label>';
  }
  function linkRow(to, label) {
    return U3.row({ to: to, icon: 'doc', label: T(label) });
  }

  App.route('/terms', T('Điều khoản và quyền riêng tư'), function (ctx) {
    var data = null, checks = { tos: false, privacy: false }, busy = false, handle;
    /* TERMSYNC: agreed to the version in force, a newer one waits for its day: the broker may agree to it early */
    function early() { return !!(data && data.tos_accepted && data.privacy_accepted && data.pending && !data.pending.accepted); }
    ctx.el.innerHTML = U3.page(T('Điều khoản và quyền riêng tư'), '<div data-consent></div>');
    var box = ctx.el.querySelector('[data-consent]');
    function view(d) {
      var h = '';
      if (d.consent_state === 'grace') h += UI.note('clock', T(COPY.grace, { date: dateText(d.grace_until) }));
      h += '<div class="tn-card v3-card v3-cg__card"><p>' + esc(T(COPY.sum)) + '</p></div>';
      h += '<p class="v3-sub">' + esc(d.fee_status && d.fee_status.charging ? UI.T('Hiện tại TrueNest đang thu phí giới thiệu khách, áp dụng cho giao dịch ghi nhận từ {date}.', { date: new Date((Number(d.fee_status.since) + 7 * 3600) * 1000).toISOString().slice(0, 10).split('-').reverse().join('/') }) : UI.T('Hiện tại TrueNest chưa thu phí giới thiệu khách.')) + '</p>';
      h += '<p class="v3-sub" data-effective>' + esc(T(COPY.eff, { date: vnDate(d.effective_at) })) + '</p>';
      if (d.pending) {      /* TERMSYNC 08/12: a saved change waits 7 days; the page keeps the numbers in force and lists the new ones */
        var en = !!(UI.lang && UI.lang() === 'en');
        h += '<div class="tn-card v3-card v3-cg__card" data-pending><p>' + esc(T(COPY.pend, {
          date: vnDate(d.pending.effective_at, true),
          changes: en ? d.pending.changes_en : d.pending.changes_vi })) + '</p></div>';
      }
      h += UI.rows([linkRow('/terms/tos', 'Điều khoản sử dụng'), linkRow('/terms/privacy', 'Chính sách quyền riêng tư')]);
      if (d.tos_accepted && d.privacy_accepted) {
        h += '<div class="tn-card v3-card v3-cg__card"><p>' + esc(T('Anh/chị đã đồng ý ngày {date} (bản {version}).', { date: dateText(d.consent_accepted_at), version: d.tos_version })) + '</p><p>' + esc(T('Muốn rút đồng ý hoặc xóa dữ liệu: hotro@truenest.vn')) + '</p></div>';
        if (early()) h += checkRow('tos', d.pending.numbers && d.pending.numbers.on_rent ? COPY.tosRent : COPY.tos, checks.tos, { rate: (d.pending.numbers && d.pending.numbers.rate_text) || '' }) + checkRow('privacy', COPY.privacy, checks.privacy);
      } else {
        h += checkRow('tos', d.numbers && d.numbers.on_rent ? COPY.tosRent : COPY.tos, checks.tos, { rate: (d.numbers && d.numbers.rate_text) || '' }) + checkRow('privacy', COPY.privacy, checks.privacy);
      }
      return h;
    }
    function repaint() { if (data) box.innerHTML = view(data); App.refreshChrome(); }
    function agree() {
      if (busy || !data || !checks.tos || !checks.privacy) return;
      busy = true; PF.haptic.tap(); App.refreshChrome();
      API.acceptTerms({ tos_version: data.tos_version, privacy_version: data.privacy_version, fee_version: early() ? data.pending.version : data.version, lang: UI.lang && UI.lang() === 'en' ? 'en' : 'vi',
        checks: { tos: true, privacy: true } }).then(function () {
        busy = false; PF.haptic.success();
        var back = App.consentReturnPath || '/'; App.consentReturnPath = '';
        App.replace(back);
      }, function (e) {
        busy = false; PF.haptic.error(); App.refreshChrome();
        if (e && e.status === 409) handle.reload(); else UI.toast(UI.errorText(e));
      });
    }
    handle = UI.load(box, function () { return API.terms(); }, function (d) { data = d; return view(d); }, {
      what: T('điều khoản'), skeleton: UI.skWrap(UI.skCard(100) + UI.skRows(2, 'tile') + UI.skRows(2, 'tile')),
      errorHtml: function (e) { return U3.failure(e, T('Không tải được điều khoản'), T('Kiểm tra mạng rồi thử lại.')); },
      onData: function () { App.refreshChrome(); }, onError: function () { data = null; App.refreshChrome(); }
    });
    box.addEventListener('change', function (e) {
      var key = e.target.getAttribute('data-check');
      if (!key) return; checks[key] = !!e.target.checked; PF.haptic.select(); App.refreshChrome();
    });
    return { buttons: function () {
      if (!data || (data.tos_accepted && data.privacy_accepted && !early())) return {};
      return { main: { text: T(COPY.agree), onClick: agree, loading: busy,
        disabled: busy || !checks.tos || !checks.privacy } };
    } };
  });

  function renderFee(items) {
    return '<ol>' + (items || []).map(function (a) {
      return '<li><b>' + esc(a.n + '. ' + a.title) + '</b>' + (a.clauses || []).map(function (c) {
        return '<p>' + esc(c.n + '. ' + c.text) + '</p>'; }).join('') + '</li>';
    }).join('') + '</ol>';
  }
  function renderBlock(block) {
    if (block.p !== undefined) return '<p>' + esc(block.p) + '</p>';
    if (block.h3 !== undefined) return '<h3>' + esc(block.h3) + '</h3>';
    if (block.ul) return '<ul>' + block.ul.map(function (x) { return '<li>' + esc(x.text) +
      (x.sub && x.sub.length ? '<ul>' + x.sub.map(function (s) { return '<li>' + esc(s) + '</li>'; }).join('') + '</ul>' : '') + '</li>'; }).join('') + '</ul>';
    if (block.ol) return '<ol>' + block.ol.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ol>';
    if (block.table) return '<div class="v3-table"><table>' + block.table.map(function (row) { return '<tr>' + row.map(function (cell) { return '<td>' + esc(cell) + '</td>'; }).join('') + '</tr>'; }).join('') + '</table></div>';
    if (block.fee) return renderFee(block.fee);
    return '';
  }
  function legalPage(kind, route, fallbackTitle) {
    App.route(route, T(fallbackTitle), function (ctx) {
      ctx.el.innerHTML = U3.page(T(fallbackTitle), '<div data-legal></div>');
      var box = ctx.el.querySelector('[data-legal]');
      UI.load(box, function () { return API.legal(kind, UI.lang && UI.lang() === 'en' ? 'en' : 'vi'); }, function (d) {
        /* TERMSFIX 13/12: one title only (the page frame's h1), no grey card; the text runs full width */
        return '<article class="v3-legal">' + (d.head ?'<p class="v3-sub">' + esc(d.head) + '</p>' : '') + (d.sections || []).map(function (s) {
          return '<section><h2>' + esc(s.h) + '</h2>' + (s.blocks || []).map(renderBlock).join('') + '</section>'; }).join('') + '</article>';
      }, { what: T('văn bản pháp lý'), skeleton: UI.skWrap(UI.skCard(500)),
        errorHtml: function (e) { return U3.failure(e, T('Không tải được văn bản'), T('Kiểm tra mạng rồi thử lại.')); } });
      return { buttons: function () { return {}; } };
    });
  }
  legalPage('tos', '/terms/tos', 'Điều khoản sử dụng');
  legalPage('privacy', '/terms/privacy', 'Chính sách quyền riêng tư');

  /* GROUPGATE (Khanh 05/12): a broker outside the Telegram test group lands here (api2.js 403 group_required).
   * Every sentence comes from the server (account/groupgate_text.py), so the wording lives in one place.
   * States: loading (skeleton), network error / 401 (U3.failure), member again (back to the hub), refused (text + link). */
  App.route('/groupgate', 'TrueNest', function (ctx) {
    var gate = null, en = !!(UI.lang && UI.lang() === 'en');
    ctx.el.innerHTML = '<div class="tn-page v3-page"><div data-groupgate></div></div>';   /* GATEPAGES 13/12: the title is the one h1, inside the content */
    var box = ctx.el.querySelector('[data-groupgate]');
    function pick(d, key) { return (en && d[key + '_en']) || d[key + '_vi'] || ''; }
    function openGroup() { if (gate && gate.invite_link) { PF.haptic.tap(); PF.openTelegramLink(gate.invite_link); } }
    UI.load(box, function () {
      return API.profile().then(function () { return { member: true }; }, function (e) {
        if (e && e.code === 'group_required') return { gate: e.data || App.groupGate || {} };
        throw e;
      });
    }, function (r) {
      if (r.member) { gate = null; window.setTimeout(function () { App.replace('/'); }, 0); return ''; }
      gate = r.gate;
      return '<div class="v3-cg__card v3-gate"><h1 class="v3-h1">' + esc(pick(gate, 'title')) + '</h1><p>' +
        esc(pick(gate, 'error')) + '</p></div>';
    }, { what: 'TrueNest', skeleton: UI.skWrap(UI.skCard(120)),
      errorHtml: function (e) { return U3.failure(e, T('Không tải được trang'), T('Kiểm tra mạng rồi thử lại.')); },
      onData: function () { App.refreshChrome(); }, onError: function () { gate = null; App.refreshChrome(); }
    });
    return { buttons: function () {
      if (!gate || !gate.invite_link) return {};
      return { main: { text: pick(gate, 'button'), onClick: openGroup } };
    } };
  });
  /* 06/12 account_blocked: a banned broker lands here (api2.js 403 account_blocked). The wording is fixed by Khanh; the only
   * variable is the form of address (UI.addressText, "bạn" until one is chosen). Not a task screen: no bottom button.
   * States: loading (skeleton), network error / 401 (U3.failure), unlocked again (back to the hub), blocked (the card).
   * The probe is GET /api/terms: any route but /api/profile answers 403 to a banned broker. */
  App.route('/accountblocked', 'TrueNest', function (ctx) {
    ctx.el.innerHTML = '<div class="tn-page v3-page"><div data-accountblocked></div></div>';   /* GATEPAGES 13/12: one h1, inside the content */
    var box = ctx.el.querySelector('[data-accountblocked]');
    UI.load(box, function () {
      /* /api/profile stays open to a banned broker: read the chosen form of address before painting (no flash of "bạn"). */
      return API.profile().then(function (p) { if (p && p.address) UI.setAddress(p.address); }, function () {}).then(function () {
        return API.terms().then(function () { return { open: true }; }, function (e) {
          if (e && e.code === 'account_blocked') return { blocked: true };
          throw e;
        });
      });
    }, function (r) {
      if (r.open) { window.setTimeout(function () { App.replace('/'); }, 0); return ''; }
      return '<div class="v3-cg__card v3-gate" role="alert"><h1 class="v3-h1">' +
        esc(UI.addressText(T('Tài khoản của __ADDRESS__ đang bị tạm khoá.'))) + '</h1><p>' +
        esc(UI.addressText(T('Nếu __ADDRESS__ cho rằng đây là nhầm lẫn, bấm Gửi yêu cầu hỗ trợ để TrueNest xem lại.'))) + '</p>' +
        '<a class="tn-btn" href="' + U3.href('/support/new?cat=khoa') + '" data-go="/support/new?cat=khoa">' + esc(T('Gửi yêu cầu hỗ trợ')) + '</a></div>';   /* HOTRO S15 */
    }, { what: 'TrueNest', skeleton: UI.skWrap(UI.skCard(120)),
      errorHtml: function (e) { return U3.failure(e, T('Không tải được trang'), T('Kiểm tra mạng rồi thử lại.')); }
    });
    return { buttons: function () { return {}; } };
  });
})();
