/* TrueNest v3 N5: Hoa hồng (/deals) và chi tiết deal (/deals/:id).
 * Dữ liệu, thân lệnh ghi (PUT chỉ trường đổi, xóa deal -> hỏi trạng thái khách), câu hỏi lại, khoá khi đã trả phí / chờ duyệt: chép đúng từ v2.
 * Chỉ đổi giao diện sang v3 (dòng avatar ba hàng, ô số liệu, nút đáy tự vẽ "Lưu thay đổi"). Dữ liệu chỉ qua TrueNestAPI. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, I = UI.ICON, esc = UI.esc;
  var titleOf = UI.listingTitle;
  var T = UI.T || function (x) { return x; }, TN = UI.TN || function (x, n, o) { return T(x, Object.assign({ n: n }, o || {})); }, TK = UI.TK || function (x) { return x; }, SV = UI.sv || function (x) { return x; }, EN = !!(UI.lang && UI.lang() === 'en');   /* BROKER-EN nhóm 5 */
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  function clean(s) { return (!s || s === '—' || s === '-') ? '' : String(s); }
  function n0(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function goLink(path, label, cls) { return '<a class="' + (cls || 'tn-btn tn-btn--soft') + '" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' + label + '</a>'; }
  function dealDay(ts) { return new Date((Number(ts) + 7 * 3600) * 1000).toISOString().slice(0, 10); }
  function fullDay(ts) { if (!isFinite(Number(ts)) || ts === null || ts === '') return T('chưa có ngày chốt'); return UI.isoDay(dealDay(ts)); }

  /* V3FIX 27/11 (mẫu L4): mốc Chốt thuê -> Phí sàn trên chi tiết giao dịch. Chỉ dựng từ dữ liệu GET /api/deals đang có:
   * không có mốc Dọn vào (move_in_date chỉ có ở GET /api/deal/{id}, api2.js chưa có hàm deal()), không có nút nộp phí
   * (Khanh 23/11: nút là "Đã nộp phí sàn" = tải ảnh bill, cần API.dealFeeBill chưa có trong api2.js). */
  function feeStep(d, data) {
    if (d.paid) return { done: true, text: T('Đã thanh toán phí giới thiệu, TrueNest đã xác nhận') };
    if (d.bill_pending) return { done: false, text: T('Chờ admin duyệt · đã gửi ảnh chuyển khoản') };
    if (d.fee_paid === null || d.fee_paid === undefined || data.fee_owed_vnd === null || data.fee_owed_vnd === undefined) return { done: false, text: T('Phí giới thiệu được miễn trong giai đoạn thử nghiệm') };
    /* COMMREC 29/11: phi cua chinh deal nay (may chu tra platform_fee_vnd khi phi hien), khong lay tong no ca thang. */
    if (d.platform_fee_vnd !== null && d.platform_fee_vnd !== undefined && n0(d.platform_fee_vnd) <= 0) return { done: true, text: T('Không có phí giới thiệu phải trả') };
    if (n0(data.fee_owed_vnd) <= 0) return { done: true, text: T('Không có phí giới thiệu phải trả') };
    return { done: false, text: T('Chưa thanh toán phí giới thiệu · Gửi ảnh chứng từ chuyển khoản cho bot') };
  }
  function stepHtml(key, done, title, sub) {
    return '<li class="v3-dstep' + (done ? ' is-done' : '') + '" data-step="' + key + '"><span class="v3-dstep__dot" aria-hidden="true"></span>' +
      '<b class="v3-dstep__t">' + esc(title) + '</b><span class="v3-dstep__s">' + esc(sub) + '</span></li>';
  }
  function stepsHtml(d, data) {
    var fee = feeStep(d, data || {});
    return '<ol class="tn-card v3-dsteps v3-gap" aria-label="' + esc(T('Các mốc giao dịch')) + '">' +
      stepHtml('closed', true, T('Chốt thuê'), hasAmount(d) ? T('{date} · hoa hồng {amount}', { date: fullDay(d.closed_at), amount: UI.fmtMoney(d.commission_vnd) }) : fullDay(d.closed_at)) +
      stepHtml('fee', fee.done, T('Phí giới thiệu'), fee.text) + '</ol>';
  }

  /* COMMREC 29/11: deal khong tinh phi (khach rieng, phi 0) khong mang nhan phi; may chu xep no vao nhom closed. */
  /* NOCOMM 13/12 M9/M10: a deal saved without a commission (fee on rent) shows only the date, and its rent on the right. */
  function hasAmount(d) { return n0(d.commission_vnd) > 0; }
  function sideMoney(d) { return hasAmount(d) || !d.rent_vnd ? UI.fmtMoney(d.commission_vnd) : UI.fmtMoney(d.rent_vnd); }
  function noFee(d) { return !d.paid && d.platform_fee_vnd !== null && d.platform_fee_vnd !== undefined && n0(d.platform_fee_vnd) <= 0; }
  function dealRow(d, feeLabel) {
    var sub = [titleOf({ title: d.listing_title }), UI.dayShort(d.closed_at), clean(d.notes)].filter(Boolean).join(' · ');
    return U3.clientRow({
      to: '/deals/' + encodeURIComponent(d.id), name: d.client_name || TK('Giao dịch', 'Giao dịch|one'), l2: sub,
      side: '<span class="v3-dl__pr v3-num">' + esc(sideMoney(d)) + '</span>' + (feeLabel && !noFee(d) ? UI.pill(d.paid ? T('Đã trả phí') : T('Chờ phí'), d.paid ? 'open' : 'soon') : '')
    });
  }

  /* ---------------------------------------------------------------- /deals */
  App.route('/deals', T('Hoa hồng'), function (ctx) {
    ctx.el.innerHTML = U3.page(T('Hoa hồng'), '<div data-list></div>');
    var list = ctx.el.querySelector('[data-list]');
    UI.load(list, function () { return API.deals(); }, function (data) {
      var closed = data.closed || [], pending = data.negotiating || [];
      var m = String(data.month || '').split('-');
      var showFee = data.fee_paid_vnd !== null && data.fee_paid_vnd !== undefined && data.fee_owed_vnd !== null && data.fee_owed_vnd !== undefined;
      var monthLabel = m.length === 2 ? (EN ? MON[+m[1] - 1] + ' ' + m[0] : 'tháng ' + m[1] + '/' + m[0]) : T('tháng này');
      /* Nút chỉ hiện khi dữ liệu đã tải được: gói bị khoá Pro, lỗi mạng, hết phiên đều không có nút. */
      var total = closed.length + pending.length;
      /* QA2 Q8: mọi deal trong /deals đều đã có ngày chốt. Chỉ khi phí hiện VÀ còn nợ > 0 mới tách nhóm nợ phí + nhãn Chờ phí. */
      var owing = showFee && n0(data.fee_owed_vnd) > 0;
      /* V3FIX 27/11 (mẫu L3): hai ô đầu = số giao dịch + tổng hoa hồng, cùng một tổng. Ô phí sàn chỉ còn MỘT, số lấy thẳng từ
       * month_summary (đã nộp / còn nợ). Bỏ "N giao dịch · hoa hồng X" theo nhóm: nhóm closed của máy chủ = đã nộp HOẶC được miễn,
       * nên giao dịch khách riêng phí 0 nằm ở negotiating và ô "đã trả" ghi "0 giao dịch" cạnh "1 giao dịch" (ảnh 31). */
      /* EMPTYCODE 13/12 (PA B): lối ghi nhận giao dịch duy nhất, dòng «+» ngay dưới tiêu đề, trước ô số liệu. */
      var h = UI.rows([U3.addRow({ to: '/deals/new', label: T('Ghi nhận giao dịch') })]).replace('class="tn-rows"', 'class="tn-rows v3-addrow-grp"') + '<div class="v3-tiles">' +
        U3.tile({ icon: 'check', acc: 'blue', label: T('Giao dịch'), value: total, hint: T('đã chốt trong tháng') }) +
        U3.tile({ icon: 'card', acc: 'green', label: T('Hoa hồng {month}', { month: monthLabel }), value: UI.fmtMoney(data.month_total), hint: total ? TN('tổng {n} giao dịch', total) : T('chưa có giao dịch') }) + '</div>';
      if (total) h += '<div class="v3-count"><span><b>' + esc(TN('{n} giao dịch', total)) + '</b></span></div>';
      if (!total) return h + U3.empty({ kind: 'tab', icon: 'wallet', title: T('Chưa có giao dịch trong tháng'), text: T('Chốt được căn trong tháng thì ghi giao dịch ở đây.') });
      h += '<div class="v3-tiles v3-tiles--one v3-gap">' + (showFee ?
        U3.tile({ icon: 'clock', acc: 'orange', label: T('Phí giới thiệu còn nợ'), value: UI.fmtMoney(data.fee_owed_vnd), hint: (owing ? '' : T('không còn nợ') + ' · ') + T('đã nộp {amount} trong tháng', { amount: UI.fmtMoney(data.fee_paid_vnd) }) }) :
        U3.tile({ icon: 'clock', acc: 'orange', label: T('Phí giới thiệu còn nợ'), value: T('được miễn'), hint: T('giai đoạn thử nghiệm miễn phí giới thiệu') })) + '</div>';
      if (owing) {
        if (closed.length) h += UI.sec(closed.some(noFee) ? T('Không còn nợ phí giới thiệu') : T('Đã trả phí giới thiệu'), '<span class="tn-sec__n">' + closed.length + '</span>') + '<div class="tn-rows v3-grp">' + closed.map(function (d) { return dealRow(d, true); }).join('') + '</div>';
        if (pending.length) h += UI.sec(T('Còn nợ phí giới thiệu'), '<span class="tn-sec__n">' + pending.length + '</span>') + '<div class="tn-rows v3-grp">' + pending.map(function (d) { return dealRow(d, true); }).join('') + '</div>';
      } else {
        h += UI.sec(T('Đã chốt'), '<span class="tn-sec__n">' + total + '</span>') + '<div class="tn-rows v3-grp">' + closed.concat(pending).map(function (d) { return dealRow(d, false); }).join('') + '</div>';
      }
      return h;
    }, {
      what: 'hoa hồng', skeleton: U3.clientSkeleton(4, true), errorHtml: U3.loadError('hoa hồng', 'deals'),
      empty: U3.empty({ kind: 'first', icon: 'wallet', title: T('Chưa có giao dịch nào'), text: T('Chốt được căn thì ghi giao dịch ở đây để theo dõi hoa hồng và phí.'),
        btn: { to: '/deals/new', label: T('Ghi nhận giao dịch'), icon: 'plus' } })
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- /deals/:id */
  App.route('/deals/:id', T('Sửa hoa hồng'), function (ctx) {
    var id = ctx.params.id, deal = null, listData = {}, saving = false, key = API.newKey();
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-detail"><h1 class="sr-only">' + esc(T('Sửa hoa hồng')) + '</h1><div data-detail></div></div>';
    var box = ctx.el.querySelector('[data-detail]');
    function lockedText(d) {
      return d.paid ? T('Giao dịch này đã thanh toán phí giới thiệu nên không thể sửa hoặc xóa. Nếu cần chỉnh sửa, hãy liên hệ quản trị viên.') :
        T('Hóa đơn của giao dịch này đang chờ quản trị viên duyệt. Hãy chờ kết quả duyệt hoặc liên hệ quản trị viên.');
    }
    function values() {
      return { commission_amount: box.querySelector('[name=commission_amount]').value,
        closed_date: box.querySelector('[name=closed_date]').value,
        notes: box.querySelector('[name=notes]').value };
    }
    function commissionValid() {
      var input = box.querySelector('[name=commission_amount]');
      /* NOCOMM 13/12 M11: a deal saved without a commission may stay without one (the field is not required then) */
      if (input && deal && !hasAmount(deal) && !String(input.value || '').trim()) return true;
      return !!input && window.TrueNestForms.moneyParse(input.value).n > 0;
    }
    function paintCommissionError() {
      var input = box.querySelector('[name=commission_amount]'); if (!input) return false;
      var row = input.closest('.tn-fr'), err = row && row.querySelector('.tn-fr__err'), valid = commissionValid();
      if (row) row.classList.toggle('is-bad', !valid);
      if (err) { err.hidden = valid; err.textContent = valid ? '' : T('Nhập số tiền hoa hồng.'); }
      var main = ctx.el.querySelector('.actionbar__btn--main');
      if (main) main.disabled = saving || !valid;
      return valid;
    }
    function bodyForChanges() {
      var v = values(), body = {};
      var amount = window.TrueNestForms.moneyParse(v.commission_amount).value;
      if (amount !== String(deal.commission_vnd) && !(!hasAmount(deal) && !String(v.commission_amount || '').trim())) body.commission_amount = amount;
      var oldDay = dealDay(deal.closed_at);
      if (v.closed_date !== oldDay) body.closed_date = v.closed_date;
      if (v.notes !== (deal.notes || '')) body.notes = v.notes;
      return body;
    }
    function render(d) {
      deal = d;
      var sub = [titleOf({ title: d.listing_title }), UI.dayShort(d.closed_at)].filter(Boolean).join(' · ');
      if (!d.can_edit) {
        box.innerHTML = '<div class="tn-card v3-idc"><div class="v3-idc__top">' + UI.avatar(d.client_name || T('Khách'), 56) + '<div class="v3-idc__t"><h1 class="v3-h1">' + esc(d.client_name || T('Khách')) + '</h1><div class="v3-idc__pills">' +
          UI.pill(sideMoney(d), d.paid ? 'open' : 'soon') + '</div></div></div>' + (sub ? '<p class="tn-hint">' + esc(sub) + '</p>' : '') + '</div>' +
          stepsHtml(d, listData) + '<div class="tn-card v3-gap" role="status">' + UI.note('lock', lockedText(d)) + '</div>';
        App.refreshChrome(); return;
      }
      var day = dealDay(d.closed_at);
      box.innerHTML = '<div class="tn-card v3-idc"><div class="v3-idc__top">' + UI.avatar(d.client_name || T('Khách'), 56) + '<div class="v3-idc__t"><h1 class="v3-h1">' + esc(d.client_name || TK('Giao dịch', 'Giao dịch|one')) + '</h1>' +
        (sub ? '<div class="v3-idc__pills tn-hint">' + esc(sub) + '</div>' : '') + '</div></div></div>' +
        stepsHtml(d, listData) + UI.sec(T('Thông tin giao dịch')) + '<div class="tn-fg"><div class="tn-fr"><label class="tn-fr__lb" for="edit-commission"><span>' + esc(T('Hoa hồng nhận được (đồng)')) + '</span></label><input id="edit-commission" name="commission_amount" type="text" inputmode="decimal" autocomplete="off" pattern="[0-9.,]*" data-money value="' + esc(window.TrueNestForms.moneyFormat(d.commission_vnd)) + '"><div class="tn-fr__err" role="alert" hidden></div></div>' +
        '<div class="tn-fr"><label class="tn-fr__lb" for="edit-closed-date"><span>' + esc(T('Ngày chốt')) + '</span></label><input id="edit-closed-date" name="closed_date" type="date" max="' + esc(UI.dayKey(Date.now() / 1000)) + '" inputmode="text" autocomplete="off" lang="vi" class="tn-dt" data-ph="' + esc(T('Chọn ngày')) + '" value="' + esc(day) + '"></div>' +
        '<div class="tn-fr"><label class="tn-fr__lb" for="edit-notes"><span>' + esc(T('Ghi chú')) + '</span></label><textarea id="edit-notes" name="notes" rows="3">' + esc(d.notes || '') + '</textarea></div></div>' +
        '<button type="button" class="tn-btn tn-btn--danger v3-gap" data-delete>' + esc(T('Xóa giao dịch')) + '</button>';
      var commission = box.querySelector('[name=commission_amount]');
      commission.addEventListener('input', paintCommissionError);
      commission.addEventListener('change', function () { window.TrueNestForms.moneyCommit(this); paintCommissionError(); });
      U3.nativeDateTime(box);
      box.querySelector('[data-delete]').addEventListener('click', function () {
        PF.haptic.tap(); PF.confirm(T('Xóa giao dịch này? Không thể hoàn tác và quản trị viên sẽ nhận được thông báo.'), function (ok) {
          if (!ok) return;
          API.cancelDeal(id, key).then(function (res) {
            PF.haptic.success();
            var next = function () { if (res.ask_client_status && res.client) showStatusQuestion(res.client); else App.replace('/deals'); };
            if (res.reopen) showReopenQuestion(res.reopen, next); else next();   // FLOWFIX-D F15: "Mở lại căn này?" như bot
          }, showError);
        });
      });
      App.refreshChrome();
    }
    function showError(e) {
      PF.haptic.error();
      if (e.status === 409) { box.innerHTML = '<div class="tn-card" role="alert">' + UI.note('lock', UI.errorText(e)) + '</div>'; App.refreshChrome(); return; }
      UI.toast(UI.errorText(e));
    }
    function showReopenQuestion(q, next) {
      deal = null;
      box.innerHTML = '<div class="tn-card"><b>' + esc(T('Đã xóa giao dịch ✓')) + '</b><p>' + esc(SV(q.text_vi)) + '</p><div class="tn-list"><button type="button" class="tn-btn tn-btn--soft" data-ro="free">' + esc(SV(q.free_vi)) + '</button><button type="button" class="tn-btn tn-btn--soft" data-ro="rented">' + esc(SV(q.keep_vi)) + '</button></div></div>';
      var asked = false;
      box.addEventListener('click', function (e) {
        var b = e.target.closest('[data-ro]'); if (!b || asked) return;
        asked = true; PF.haptic.tap();
        API.reopenListing(q.listing_id, b.getAttribute('data-ro')).then(function (r) { PF.haptic.success(); UI.toast(SV(r.message_vi)); next(); }, function (err) { if (err && err.status === 409) { UI.toast(UI.errorText(err)); next(); } else { asked = false; showError(err); } });
      });
      App.refreshChrome();
    }
    function showStatusQuestion(client) {
      deal = null;
      box.innerHTML = '<div class="tn-card"><b>' + esc(T('Đã xóa giao dịch ✓')) + '</b><p>' + esc(T('Khách {name} đang là Đã thuê. Đổi lại thành:', { name: client.name || (EN ? T('Khách này') : 'này') })) + '</p><div class="tn-list"><button type="button" class="tn-btn tn-btn--soft" data-status="negotiating">' + esc(T('Đang đàm phán')) + '</button><button type="button" class="tn-btn tn-btn--soft" data-status="deposited">' + esc(T('Đã cọc')) + '</button><button type="button" class="tn-btn tn-btn--soft" data-status="keep">' + esc(T('Giữ nguyên')) + '</button></div></div>';
      var asking = false;
      box.addEventListener('click', function (e) {
        var b = e.target.closest('[data-status]'); if (!b) return;
        if (asking) { UI.toast(T('Đang lưu…')); return; }
        PF.haptic.tap(); var status = b.getAttribute('data-status');
        if (status === 'keep') { App.replace('/deals'); return; }
        asking = true; b.disabled = true;
        API.updateClient(client.id, { status: status }).then(function () { asking = false; PF.haptic.success(); App.replace('/deals'); },
          function (err) { asking = false; b.disabled = false; showError(err); });
      });
      App.refreshChrome();
    }
    UI.load(box, function () { return API.deals(); }, function (data) {
      var all = (data.closed || []).concat(data.negotiating || []), found = all.filter(function (d) { return d.id === id; })[0];
      if (!found) { deal = null; return U3.fix(UI.notFoundState('deals')); }
      deal = found; listData = data;
      return '<div data-ready></div>';
    }, { what: 'giao dịch', notFound: 'deals', skeleton: U3.clientSkeleton(2, false), errorHtml: U3.loadError('giao dịch', 'deals'),
      onData: function () { if (deal) render(deal); else App.refreshChrome(); }, onError: function () { deal = null; App.refreshChrome(); } });
    return {
      buttons: function () {
        if (!deal || !deal.can_edit) return {};
        return { main: { text: saving ? T('Đang lưu…') : T('Lưu thay đổi'), disabled: saving || !commissionValid(), onClick: function () {
          if (!commissionValid()) { paintCommissionError(); return; }
          var body = bodyForChanges();
          if (!Object.keys(body).length) { UI.toast(T('Chưa có thay đổi để lưu.')); return; }
          saving = true; App.refreshChrome();
          API.updateDeal(id, body, key).then(function (res) { saving = false; key = API.newKey(); PF.haptic.success(); render(Object.assign({}, deal, res || {})); UI.toast(T('Đã sửa ✓')); },
            function (e) { saving = false; App.refreshChrome(); showError(e); });
        } } };
      }
    };
  });
})();
