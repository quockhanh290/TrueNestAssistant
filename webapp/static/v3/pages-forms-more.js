/* TrueNest v3 N4 lượt A: đặt lịch xem (F6 /viewings/new), ghi hoa hồng (F7 /deals/new), sửa hồ sơ (F8 /profile/edit).
 * Dữ liệu và luật chép y v2 (Khanh 23/11): F6 giữ ô ngày + giờ, F7 giữ hoa hồng + ngày chốt, F8 giữ cách xưng hô + Facebook;
 * không có nút nháp, form sửa không có nút Huỷ. Khung form: v3/forms3.js. Dữ liệu chỉ qua TrueNestAPI. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, F = window.TrueNestForms,
    F3 = window.TrueNestForms3, U3 = window.TrueNestUI3, I = UI.ICON, esc = UI.esc;
  var TN = UI.TN || function (x, n) { return String(x).replace('{n}', n); };
  var T = UI.T || function (x) { return x; }, TK = UI.TK || function (x) { return x; }, SV = UI.sv || function (x) { return x; }, EN = !!(UI.lang && UI.lang() === 'en');   /* BROKER-EN nhóm 5 */
  function numFmt(n) { return EN ? Number(n).toLocaleString('en-US') : F.fmtNum(n); }
  var s = F3.s, money = F3.money, today = F3.today, preLabels = F3.preLabels, validateRoutePrefill = F3.validateRoutePrefill;
  function pill(text, key) { return UI.pill(text, key); }

  /** Chọn một hồ sơ khách từ hộp "có thể trùng": điền client_id, xoá tên gõ, gửi lại với mã gửi mới. */
  function pickClient(m, api, c, setName) {
    api.set('client_id', c.id); api.set('client_name', '');
    if (setName && c.name) setName(c.name);
    var typed = m.el.querySelector('[name="client_name"]'); if (typed) typed.value = '';
    var cur = m.el.querySelector('select[name="client_id"]');
    if (cur) Array.prototype.forEach.call(cur.options, function (o) { if (o.value === c.id && c.name) o.textContent = c.name; });
    api.newKey(); api.submit();
  }
  function clientSection() {
    return { title: T('Khách'), fields: [
      { name: 'client_id', label: T('Chọn khách'), type: 'client', placeholder: T('Chọn khách…') },
      { name: 'client_name', label: T('Hoặc gõ tên khách chưa chọn ở trên'), type: 'text', optional: true, maxlength: 100, placeholder: T('Tên khách') }
    ] };
  }
  function needClient(v) {
    var errs = {};
    if (!v.client_id && !String(v.client_name || '').trim()) errs.client_id = T('Chọn khách trong danh sách, hoặc gõ tên khách bên dưới');
    return errs;
  }
  function fillRoutePre(pre, q, withListingId) {
    if (!pre.client_id && q.client_id) pre.client_id = q.client_id;
    if (!pre.client_label && q.client_label) pre.client_label = q.client_label;
    if (withListingId) { if (!pre.listing_id && q.listing_id) pre.listing_id = q.listing_id; }
    else if ((!pre.listing_ids || !pre.listing_ids.length) && q.listing_id) pre.listing_ids = [q.listing_id];
  }

  /* ---------------------------------------------------------------- F6 /viewings/new */
  App.route('/viewings/new', TK('Đặt lịch xem', 'Đặt lịch xem|button'), function (ctx) {
    var m = F3.mount(ctx), pre = F.take('/viewings/new'), clientName = '';
    fillRoutePre(pre, PF.query(), false);
    clientName = pre.client_label || '';
    /* V3FIX 27/11 (Khanh chọn A): giữ bộ chọn 23/11, Ngày + Giờ chung một hàng, dòng "Đã hẹn ngày này" từ API.viewings()
     * có sẵn (tải một lần). Lỗi/403 (gói Free) = coi như không có hẹn, không báo gì trong form. */
    var busy = null;
    API.viewings().then(function (r) { busy = (r && r.viewings) || []; paintBusy(); }, function () { busy = []; });
    function paintBusy() {
      var line = m.el.querySelector('[data-vw-busy]'), inp = m.el.querySelector('input[name="date"]');
      if (!line) return;
      var day = inp ? inp.value : '', times = [];
      if (day && busy) busy.forEach(function (v) {
        var st = v.status || 'scheduled';
        if ((st === 'scheduled' || st === 'pending') && v.scheduled_at && UI.dayKey(v.scheduled_at) === day) times.push(UI.fmtDateTime(v.scheduled_at).slice(-5));
      });
      times.sort();
      line.textContent = times.length ? T('Đã hẹn ngày này: {times}', { times: times.join(' · ') }) : '';
      line.hidden = !times.length;
    }
    function layoutTime(body) {
      var d = body.querySelector('[data-row="date"]'), t = body.querySelector('[data-row="time"]');
      if (!d || !t || d.parentNode !== t.parentNode) return;
      d.parentNode.classList.add('v3-vwnew');
      if (!d.parentNode.querySelector('[data-vw-busy]')) t.insertAdjacentHTML('afterend', '<div class="v3-vwbusy" data-vw-busy role="status" hidden></div>');
      var inp = d.querySelector('input[name="date"]');
      if (inp && !inp.hasAttribute('data-vw-bound')) {
        inp.setAttribute('data-vw-bound', '1');
        inp.addEventListener('input', paintBusy); inp.addEventListener('change', paintBusy);
      }
      paintBusy();
    }
    return F3.create(m, {
      polish: true, title: TK('Đặt lịch xem', 'Đặt lịch xem|button'), mainText: TK('Đặt lịch xem', 'Đặt lịch xem|button'), what: 'form đặt lịch', clientField: true, clientLabel: pre.client_label, labels: preLabels(pre),
      fieldMap: { scheduled_at: 'date', listing_ids: 'listing_ids' },
      sections: [
        clientSection(),
        { title: T('Căn xem'), fields: [{ name: 'listing_ids', label: T('Căn (có thể chọn nhiều)'), type: 'listings', multi: true, clientField: 'client_id', optional: true, emptyText: T('Chưa chọn căn nào (không bắt buộc)') }] },
        { title: T('Thời gian (giờ Việt Nam)'), fields: [
          { name: 'date', label: T('Ngày'), type: 'date', required: true, min: today },
          { name: 'time', label: T('Giờ'), type: 'time', required: true }
        ] },
        { title: T('Ghi chú'), fields: [{ name: 'notes', label: T('Ghi chú cho buổi xem'), type: 'textarea', optional: true, rows: 3 }] }
      ],
      validate: needClient,
      afterPaint: layoutTime,
      load: function () {
        return validateRoutePrefill(pre, true).then(function (r) {
          return { sub: r.note, values: { client_id: pre.client_id || '', listing_ids: pre.listing_ids || [] }, labels: preLabels(pre) };
        });
      },
      values: { client_id: pre.client_id || '', listing_ids: pre.listing_ids || [] },
      build: function (v) {
        var b = { date: v.date, time: v.time };
        if (v.client_id) b.client_id = v.client_id; else b.client_name = String(v.client_name || '').trim();   // đã chọn hồ sơ thì không gửi tên gõ
        if (v.listing_ids && v.listing_ids.length) b.listing_ids = v.listing_ids;
        if (String(v.notes || '').trim()) b.notes = v.notes.trim();
        return b;
      },
      send: function (body, key) {
        var sel = m.el.querySelector('select[name="client_id"]');
        if (sel && sel.selectedOptions[0] && sel.value) clientName = sel.selectedOptions[0].text.split(' · ')[0];
        else clientName = body.client_name || clientName;
        return API.createViewing(body, key).then(function (r) { r._when = body.date + ' ' + body.time; return r; });
      },
      onConflict: function (e, api) {
        /* Gõ tên mà chưa chọn hồ sơ: máy chủ chưa đặt lịch, trả client_match / client_profile_required. */
        if (e.status === 409 && (e.code === 'client_match' || e.code === 'client_profile_required')) {
          F.clientMatchPrompt(api.bannerEl, { error: e, name: api.values().client_name, onPick: function (c) {
            pickClient(m, api, c, function (n) { clientName = n; });
          } });
          try { api.bannerEl.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (x) { /* bỏ qua */ }
          return true;
        }
        return false;
      },
      renderDone: function (res) {
        var d = /^(\d{4})-(\d{2})-(\d{2}) (\d{2}:\d{2})/.exec(res._when || '');
        /* Câu cảnh báo trùng giờ là của máy chủ (warning_vi), giữ nguyên văn. */
        return F.doneCard('calendarPlus', 'purple', T('Đã đặt lịch xem'), '', '') +
          F.kv([[T('Khách'), clientName], [T('Ngày'), d ? UI.isoDay(d[1] + '-' + d[2] + '-' + d[3]) : ''], [T('Giờ'), d ? d[4] : '']]) +
          (res.warning_vi ? '<div class="tn-banner tn-banner--warn" role="status" data-warn>' + I.alert(20) + '<div class="tn-banner__t"><b>' + esc(T('Trùng giờ')) + '</b>' + esc(SV(res.warning_vi)) + '</div></div>' : '');
      },
      afterDone: function (res, body) {
        var box = body.querySelector('[data-warn] .tn-banner__t'); if (!box || !res.warning_vi) return;
        API.viewings().then(function (r) {
          var by = {}; (r.viewings || []).forEach(function (v) { by[v.id] = v; });
          var lines = (res.warnings || []).map(function (w) { var v = by[w.viewing_id]; return v ? esc((v.client_name || T('Khách')) + ' · ' + UI.fmtDateTime(v.scheduled_at)) : ''; }).filter(Boolean);
          if (lines.length) box.innerHTML += '<br>' + lines.join('; ');
        }, function () { /* giữ câu của máy chủ */ });
      },
      doneButtons: function (res, api) {
        return { main: { text: T('Xem lịch xem'), onClick: function () { App.replace('/viewings'); } }, secondary: { text: T('Đặt lịch khác'), onClick: function () { api.reset(); } } };
      }
    });
  });

  /* ---------------------------------------------------------------- F7 /deals/new */
  /* FEERENT 5 (B2/B3, Khanh duyet nguyen van 11/12): while the admin switch «Tinh phi theo tien nha» is on, the small line
   * under the lease months replaces the old «chi de ghi» note. The switch and the months come from GET /api/terms (numbers). */
  function rentNote(body) {
    if (!body || body.querySelector('[data-rent-note]')) return;
    API.terms().then(function (d) {
      var n = d && d.numbers; if (!n || !n.on_rent || body.querySelector('[data-rent-note]')) return;
      var row = body.querySelector('[data-row="lease_months"]'); if (!row) return;
      var p = document.createElement('p');
      p.className = 'tn-hint'; p.setAttribute('data-rent-note', '');
      p.textContent = T('Phí tính theo số tháng thuê: 6 tháng bằng nửa phí 12 tháng. Bỏ trống = tính 12 tháng.');   // FEEMONTH 13/12
      row.appendChild(p);
      var old = T('Điều khoản (chỉ để ghi)');
      [].forEach.call(body.querySelectorAll('h2,h3,h4,legend,[class*="title"],[class*="head"]'), function (el) {
        if (!el.children.length && el.textContent.trim() === old) el.textContent = T('Điều khoản');
      });
    }).catch(function () { /* the note is a nicety: the form works without it */ });
  }

  /* NOCOMM 13/12 (Khanh «Giữ ô, không bắt buộc»): while the fee is on rent (GET /api/terms numbers.on_rent) the commission
   * field stays but is optional; switch off = required as before. The flag is read in load(), before the form paints. */
  var COMMISSION_FIELD_REQUIRED = true;
  function commissionOptional(field) {
    return API.terms().then(function (d) {
      var onRent = !!(d && d.numbers && d.numbers.on_rent);
      field.required = !onRent; field.optional = onRent;
    }, function () { /* no flag: keep the field required, the server decides */ });
  }

  App.route('/deals/new', T('Ghi nhận giao dịch'), function (ctx) {
    var m = F3.mount(ctx), pre = F.take('/deals/new');
    fillRoutePre(pre, PF.query(), true);
    var commissionField = { name: 'commission_amount', label: T('Hoa hồng nhận được'), type: 'money', required: COMMISSION_FIELD_REQUIRED, placeholder: T('14tr') };
    return F3.create(m, {
      polish: true, title: T('Ghi nhận giao dịch'), mainText: T('Lưu giao dịch'), what: 'form giao dịch', clientField: true, clientLabel: pre.client_label, labels: preLabels(pre),
      fieldMap: { commission_vnd: 'commission_amount', closed_at: 'closed_date', listing_id: 'listing_id', rent_price_vnd: 'rent_price_vnd', move_in_date: 'move_in_date', lease_months: 'lease_months' }, rankByClient: 'client_id',
      /* closed_at too_far = ngày chốt ở tương lai (theo lịch Việt Nam); câu chung của form lịch xem không đúng ở đây */
      reasons: { closed_date: { too_far: T('Ngày chốt không được ở tương lai.'), bad_date: T('Ngày chốt chưa đúng.') } },
      validate: function (v) { var errs = needClient(v), le = F3.leaseError(v.lease_months); if (le) errs.lease_months = le; return errs; },
      afterPaint: function (body) { F3.leaseChips(body); rentNote(body); },
      load: function () {
        return Promise.all([validateRoutePrefill(pre, true), commissionOptional(commissionField)]).then(function (all) {
          var r = all[0];
          return { sub: r.note, values: { client_id: pre.client_id || '', listing_id: pre.listing_id ? [pre.listing_id] : [], closed_date: today() }, labels: preLabels(pre) };
        });
      },
      sections: [
        clientSection(),
        { title: T('Căn đã chốt'), fields: [{ name: 'listing_id', label: T('Chọn căn đã chốt'), type: 'listings', multi: false, optional: true, noneLabel: T('Không gắn căn'), emptyText: T('Không gắn căn nào') }] },
        { title: T('Số tiền'), fields: [
          commissionField,
          { name: 'closed_date', label: T('Ngày chốt'), type: 'date', max: today }
        ] },
        /* QA3 Q15a (Khanh 23/11): dieu khoan chi de ghi, khong tinh phi tu gia chot. */
        { title: T('Điều khoản (chỉ để ghi)'), fields: [
          { name: 'rent_price_vnd', label: T('Giá thuê mỗi tháng'), type: 'money', optional: true, placeholder: T('17tr') },
          { name: 'move_in_date', label: T('Ngày dọn vào'), type: 'date', optional: true },
          { name: 'lease_months', label: T('Thời hạn thuê (tháng)'), type: 'text', optional: true, maxlength: 3, placeholder: T('Gõ số tháng khác') }
        ] },
        { title: T('Ghi chú'), fields: [{ name: 'notes', label: T('Nội dung ghi chú'), type: 'textarea', optional: true, rows: 3 }] }
      ],
      values: { client_id: pre.client_id || '', listing_id: pre.listing_id ? [pre.listing_id] : [], closed_date: today() },
      build: function (v) {
        var b = {};
        if (String(v.commission_amount || '').trim()) b.commission_amount = money(v.commission_amount);   // NOCOMM: optional while on rent
        if (v.client_id) b.client_id = v.client_id; else b.client_name = String(v.client_name || '').trim();   // đã chọn hồ sơ thì không gửi tên gõ
        if (v.listing_id && v.listing_id.length) b.listing_id = v.listing_id[0];
        if (v.closed_date) b.closed_date = v.closed_date;
        if (String(v.rent_price_vnd || '').trim()) b.rent_price_vnd = money(v.rent_price_vnd);
        if (v.move_in_date) b.move_in_date = v.move_in_date;
        if (F3.leaseValue(v.lease_months) !== null) b.lease_months = F3.leaseValue(v.lease_months);
        if (String(v.notes || '').trim()) b.notes = v.notes.trim();
        return b;
      },
      send: function (body, key) { return API.createDeal(body, key); },
      onConflict: function (e, api) {
        if (e.status === 409 && (e.code === 'client_match' || e.code === 'client_profile_required')) {
          F.clientMatchPrompt(api.bannerEl, { error: e, name: api.values().client_name, onPick: function (c) { pickClient(m, api, c, null); } });
          try { api.bannerEl.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (x) { /* bỏ qua */ }
          return true;
        }
        if (e.status === 409 && e.code === 'duplicate_deal') {
          api.banner('warn', T('Khoản này đã ghi trước đó'), T('Đã có giao dịch của cùng khách và cùng căn trong 30 ngày qua nên không thể ghi nhận thêm.') + ' ', '<a href="' + U3.href('/deals') + '" data-go="/deals" class="v3-link">' + esc(T('Xem hoa hồng ›')) + '</a>');
          return true;
        }
        return false;
      },
      renderDone: function (res) {
        var fee = res.fee;
        /* COMMREC 29/11: khong co khoi phi vi hai ly do khac nhau. Che do dung thu (fee_state 'hidden') hay khoan khong tinh phi
         * (khach rieng / cong tac thu phi tat, fee_state 'none', cau fee_note_vi cua may chu = cau bot). Truoc day ca hai deu ghi "dung thu". */
        var noFee = res.fee_state === 'none' ? esc(T('Đã ghi nhận giao dịch.')) + ' ' + esc(SV(res.fee_note_vi || '')) : esc(T('Đã ghi nhận giao dịch. Trong giai đoạn thử nghiệm, phí giới thiệu được miễn.'));
        var card = F.doneCard('wallet', 'green', T('Đã ghi giao dịch'), fee ? T('Giao dịch này đang <b>chờ trả phí giới thiệu</b>. Chuyển khoản theo hướng dẫn rồi gửi ảnh chứng từ cho bot.') : noFee, fee ? '<div>' + pill(T('Chờ trả phí giới thiệu'), 'soon') + '</div>' : '');
        /* NOCOMM 13/12 M8: no commission typed -> the rent and the lease months instead of an empty «Hoa hồng» row */
        var rows = res.commission_vnd != null ? [[T('Hoa hồng'), T('{n} đ', { n: numFmt(res.commission_vnd) })]] :
          [[T('Giá thuê mỗi tháng'), res.rent_vnd != null ? T('{n} đ', { n: numFmt(res.rent_vnd) }) : '—'],
            [T('Thời hạn thuê (tháng)'), res.lease_months != null ? String(res.lease_months) : '—']];
        if (fee) rows = rows.concat([
          [T('Phí giới thiệu cần chuyển'), fee.platform_fee_vnd != null ? T('{n} đ', { n: numFmt(fee.platform_fee_vnd) }) : ''],
          [T('Ngân hàng'), fee.bank], ['MoMo', fee.momo], [T('Nội dung chuyển khoản'), fee.transfer_note]]);
        return card + F.kv(rows) +
          (res.client_status === 'rented' ? '<p class="tn-hint v3-done__n">' + esc(T('Khách đã được chuyển sang trạng thái Đã thuê.')) + '</p>' : '') +
          (res.listing_rented ? '<p class="tn-hint v3-done__n">' + esc(T('Đã chuyển căn sang Đã cho thuê.')) + '</p>' : '') +
          (res.owner_asked_text ? '<p class="tn-hint v3-done__n" data-owner-asked>' + esc(SV(res.owner_asked_text)) + '</p>' : '');
      },
      doneButtons: function (res, api) {
        return { main: { text: T('Xem hoa hồng'), onClick: function () { App.replace('/deals'); } }, secondary: { text: T('Ghi khoản khác'), onClick: function () { api.reset(); } } };
      }
    });
  });

  /* ---------------------------------------------------------------- F8 /profile/edit */
  /* PUT /api/profile mỗi lần một trường: một ô sai không chặn các ô đúng; error_vi của máy chủ hiện nguyên văn cạnh ô. */
  /* BROKER-EN lượt 2: nhãn, chữ mờ, gợi ý dịch lúc vẽ; giá trị gửi lên (tên trường, anh/chị) giữ nguyên. */
  function trProfile(secs) {
    secs.forEach(function (sec) {
      sec.title = T(sec.title);
      sec.fields.forEach(function (f) { if (f.label) f.label = T(f.label); if (f.hint) f.hint = T(f.hint); });
    });
    return secs;
  }
  App.route('/profile/edit', T('Sửa hồ sơ'), function (ctx) {
    var m = F3.mount(ctx);
    return F3.create(m, {
      polish: true, title: T('Sửa hồ sơ'), mainText: 'Lưu hồ sơ', what: 'hồ sơ', requireChange: true, showChanged: true, dirtyLine: true,
      sections: trProfile([
        { title: 'Tên và cách xưng hô', fields: [
          { name: 'name', label: 'Tên hiển thị', type: 'text', required: true, maxlength: 50 },
          { name: 'pronoun', label: 'Cách xưng hô', type: 'chips', options: [['anh', 'Anh'], ['chị', 'Chị']] }] },
        { title: 'Liên hệ', fields: [
          { name: 'phone', label: 'Số điện thoại', type: 'tel', required: true, placeholder: '0905 123 456' },
          { name: 'zalo', label: 'Zalo', type: 'tel', optional: true, placeholder: '0905 123 456', hint: 'Để trống ô này để bỏ số Zalo.' },
          { name: 'facebook', label: 'Facebook', type: 'text', optional: true, maxlength: 200, placeholder: 'facebook.com/ten' }] }
      ]),
      load: function () {
        return API.profile().then(function (p) {
          return { sub: T('Tên, số điện thoại và Zalo hiện trên trang giới thiệu căn gửi khách.'), values: { name: s(p.name), phone: s(p.phone), zalo: s(p.zalo), facebook: s(p.facebook), pronoun: s(p.pronoun) } };
        });
      },
      /* V3FIX 27/11: ô Zalo để trống = bỏ số Zalo. Máy chủ (db/brokers.update_broker_contact) nhận lệnh xoá là chữ "xoa"
       * (chuỗi rỗng bị từ chối bad_phone), nên lớp giao diện đổi ô trống thành "xoa" khi gửi; người dùng không phải gõ mã. */
      build: function (v, changed) {
        var f = {};
        changed.forEach(function (n) { f[n] = String(v[n] == null ? '' : v[n]).trim(); });
        if (f.zalo === '') f.zalo = 'xoa';
        return { fields: f };
      },
      send: function (body) {
        var names = Object.keys(body.fields), bad = [], done = [];
        return names.reduce(function (chain, n) {
          return chain.then(function () {
            var one = {}; one[n] = body.fields[n];
            return API.updateProfile(one).then(function () { done.push(n); }, function (e) {
              if (e.status === 400 && e.data && e.data.field) {
                var d = e.data;
                bad.push({ field: d.field, reason: d.reason, error_vi: d.error_vi });
                return;
              }
              throw e;
            });
          });
        }, Promise.resolve()).then(function () {
          if (bad.length) throw API.ApiError(400, 'bad_field', bad[0].error_vi, { error: 'bad_field', fields: bad, saved: done });
          return { ok: true, saved: done };
        });
      },
      renderDone: function (res) {
        return F.doneCard('check', 'green', T('Đã lưu hồ sơ'), esc(TN('Đã cập nhật {n} mục.', res.saved.length)));
      },
      doneButtons: function () { return { main: { text: T('Xong'), onClick: function () { App.back(); } } }; }
    });
  });
})();
