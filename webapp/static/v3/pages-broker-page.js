/* BROKER-KHO (03/12/2026): Cài đặt › Trang kho của tôi (/settings/kho), Nhóm căn (/settings/kho/groups[/:id]),
 * Căn ẩn khỏi trang (/settings/kho/hidden). Mẫu duyệt: ui/mock-broker-kho-2026-12-03/06-caidat-trang-kho.
 * Câu chữ: máy chủ trả bảng câu (webapp/broker_page_copy.py, vi + en) trong data.copy; các câu đã duyệt có thêm bản
 * ghi cứng làm dự phòng. Đổi gì cũng lưu ngay (không nút đáy). Đủ bốn trạng thái qua UI.load: tải, rỗng, lỗi mạng, 401;
 * 402 (MG free / hết Premium) hiện C37 hoặc C39 kèm nút "Xem gói Premium" (C38). */
(function () {
  'use strict';
  var UI = window.TrueNestUI, T = UI.T || function (x) { return x; }, API = window.TrueNestAPI, App = window.TrueNestApp,
      PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, TH = window.TrueNestTheme;
  var esc = UI.esc;
  var COPY = {};          /* bảng câu của máy chủ, {mã: [vi, en]} */

  function isEn() { try { return TH && TH.current && TH.current().lang === 'en'; } catch (e) { return false; } }
  /* Trước khi máy chủ trả bảng câu (tiêu đề màn, màn lỗi) dùng bản en cứng này. */
  var EN0 = { C1: 'My personal agent page', C23: 'Groups', C24: 'Hidden homes', K19: "Couldn't load the page. Check your connection and try again." };
  function cp(code, fallback, vars) {
    var pair = COPY[code], s = pair ? pair[isEn() ? 1 : 0] : ((isEn() && EN0[code]) || fallback || '');
    Object.keys(vars || {}).forEach(function (k) { s = s.split('{' + k + '}').join(String(vars[k])); });
    return s;
  }
  function gap(inner) { return '<div class="v3-gap">' + inner + '</div>'; }
  function failure(e) { return U3.failure(e, cp('K19', 'Chưa tải được trang. Kiểm tra mạng rồi thử lại.'), ''); }
  function fail(e) { PF.haptic.error(); UI.toast((e && e.data && e.data.error_vi) || cp('C32', 'Chưa lưu được. Kiểm tra mạng rồi thử lại.')); }

  /* GET /api/broker-page: 402 không phải lỗi mạng mà là một trạng thái của màn (MG free hoặc hết Premium). */
  function loadPage() {
    return API.brokerPage().then(function (d) { COPY = d.copy || COPY; return d; }, function (e) {
      if (e && e.status === 402) { COPY = (e.data && e.data.copy) || COPY; return { locked: e.data || {} }; }
      throw e;
    });
  }
  function lockedHtml(l) {
    var text = (isEn() ? l.text_en : l.text_vi) || l.text_vi || '';
    return UI.msg('lock', cp('C1', 'Trang Môi giới cá nhân của tôi'), esc(text),
      '<button type="button" class="tn-btn" data-go="/profile/upgrade">' + esc(cp('C38', 'Xem gói Premium')) + '</button>', 'info');
  }

  /* Chỉ căn có thể lên trang (căn mở: đang hiện + đang ẩn); căn đã thuê, đã cọc không lên trang nên không liệt kê.
   * Danh sách do máy chủ tính (page_listing_ids), app không tự đoán trạng thái. */
  function onPage(d, items) {
    var ok = {}; ((d && d.page_listing_ids) || []).forEach(function (x) { ok[x] = true; });
    return items.filter(function (l) { return ok[l.id]; });
  }
  function viewUrl(d) { return d.url || ('/m/' + d.slug); }
  function sw(on, attr) { return '<button type="button" class="switch" role="switch" aria-checked="' + on + '" ' + attr + '><i></i></button>'; }
  /* Bộ màu + kiểu danh sách của trang: dùng lại đúng dòng chọn (.v3-opt) của Cài đặt app (pages-settings.js radioRow),
   * không dùng nút phân đoạn (tiếng Anh dài bị dính mép / xuống dòng ở 360px, Khanh 04/12). */
  function radioRow(attr, code, on, lead, name, sub) {
    return '<button type="button" class="v3-opt" role="radio" aria-checked="' + on + '" ' + attr + '="' + code + '">' + lead +
      '<span class="v3-opt__t"><b>' + esc(name) + '</b>' + (sub ? '<span>' + esc(sub) + '</span>' : '') + '</span><span class="v3-radio" aria-hidden="true"></span></button>';
  }
  function paletteRows(cur) {
    return '<div class="tn-rows v3-grp" role="radiogroup" aria-label="' + esc(cp('C20', 'Bộ màu')) + '">' + (TH && TH.PALETTES ? TH.PALETTES : []).map(function (x) {
      return radioRow('data-pal', x.code, x.code === cur, '<span class="v3-sw sw-' + x.code + '" aria-hidden="true"><i></i><i></i></span>', T(x.name), '');
    }).join('') + '</div>';
  }
  function listStyleRows(cur) {
    return '<div class="tn-rows v3-grp" role="radiogroup" aria-label="' + esc(cp('C21', 'Kiểu danh sách căn')) + '">' +
      [['chat', 'C22a'], ['dense', 'C22b'], ['luoi', 'C22c'], ['anh', 'C22d']].map(function (x) {
        return radioRow('data-style', x[0], x[0] === cur, '', cp(x[1]), '');
      }).join('') + '</div>';
  }
  function avatarHtml(d) {
    if (d.avatar_url) return '<img class="tn-avatar kh-photo" src="' + esc(d.avatar_url) + '" alt="" style="--sz:44px">';
    return UI.avatar ? UI.avatar(d.initial || '?', 44) : '<span class="tn-avatar" style="--sz:44px">' + esc(d.initial || '?') + '</span>';
  }
  function mainHtml(d) {
    var I = UI.ICON, c = d.counts || { shown: 0, hidden: 0 };
    var h = '<p class="v3-sub">' + esc(cp('C2', 'Đổi gì cũng lưu ngay. Khách thấy bản mới khi mở lại trang.')) + '</p>' +
      '<div class="tn-card kh-prev"><div class="v3-id kh-id">' + avatarHtml(d) + '<div class="v3-id__t"><b class="kh-prev__u" data-url>' + esc(viewUrl(d).replace(/^https?:\/\//, '')) +
      '</b><span class="kh-sub">' + esc(cp('C3', '', { n: c.shown, k: c.hidden })) + '</span></div></div>' +
      '<div class="kh-act kh-act--2"><button type="button" class="tn-btn tn-btn--soft" data-act="view">' + I.eye(16) + esc(cp('C4', 'Xem như khách')) + '</button>' +
      '<button type="button" class="tn-btn" data-act="share">' + I.share(16) + esc(cp('C5', 'Chia sẻ link')) + '</button></div></div><div data-rep></div>';
    h += UI.sec(cp('C6', 'Hồ sơ')) + UI.rows([
      U3.row({ btn: 'data-act="avatar"', icon: 'user', label: cp('C7'), sub: cp('C8'), val: d.avatar_url ? '' : cp('C9', '', { x: d.initial || '?' }) }),
      U3.row({ btn: 'data-act="cover"', icon: 'image', label: cp('C10'), sub: cp('C11'), val: d.cover_url ? '' : cp('C12') }),
      U3.row({ to: '/profile', icon: 'pencil', label: cp('C13'), val: (d.bio_len || 0) + '/300' }),
      /* Tên trang = username Telegram (Khanh 04/12): chỉ xem, không ô tự đặt. Câu do máy chủ trả theo xưng hô.
       * Không lặp tên trang ở cột phải: thẻ trên cùng đã ghi đủ /m/<tên>; cột phải làm dòng phụ C40 xuống 2 dòng (Khanh duyệt 04/12). */
      U3.row({ icon: 'link', label: cp('C14'), sub: isEn() ? d.name_sub_en : d.name_sub_vi }),
      U3.row({ btn: 'data-act="verify"', icon: 'smartphone', label: cp('C15'), sub: cp('C16'), val: d.verified ? cp('C17') : cp('C18') })
    ]) + (d.name_note_vi ? '<p class="tn-fnote kh-note">' + esc(isEn() ? d.name_note_en : d.name_note_vi) + '</p>' : '') + '<div data-form></div>';
    if (d.avatar_url || d.cover_url) {
      h += '<p class="tn-fnote">' + (d.avatar_url ? '<button type="button" class="tn-link" data-act="clear-avatar">' + esc(cp('C7') + ': ' + cp('U2')) + '</button> ' : '') +
        (d.cover_url ? '<button type="button" class="tn-link" data-act="clear-cover">' + esc(cp('C10') + ': ' + cp('U2')) + '</button>' : '') + '</p>';
    }
    h += UI.sec(cp('C20', 'Bộ màu')) + paletteRows(d.palette) + UI.sec(cp('C21', 'Kiểu danh sách căn')) + listStyleRows(d.list_style);
    h += UI.sec(cp('C19', 'Hiển thị')) + UI.rows([
      U3.row({ to: '/settings/kho/groups', icon: 'listPlus', label: cp('C23'), val: cp('C23v', '', { n: (d.groups || []).length }) }),
      U3.row({ to: '/settings/kho/hidden', icon: 'eye', label: cp('C24'), val: cp('C24v', '', { n: c.hidden }) }),
      U3.row({ icon: 'globe', label: cp('C25', 'Cho Google tìm thấy trang'), sub: cp('C26', 'Tắt thì chỉ người có link mới mở được'), pill: sw(!!d.seo_index, 'data-seo') })
    ]);
    h += UI.sec(cp('C27')) + UI.rows([
      U3.row({ btn: 'data-act="ogimg"', icon: 'image', label: cp('C28'), val: d.og_image_title || cp('C28v') }),
      U3.row({ btn: 'data-act="ogdesc"', icon: 'pencil', label: cp('C29'), val: d.og_description ? d.og_description.slice(0, 24) : cp('C12') })
    ]) + '<div data-form-og></div>';
    return h + '<p class="tn-fnote">' + esc(cp('C30', 'Dòng «Đã xác minh · N căn đã cho thuê» do TrueNest tính, không sửa tay. Chỉ đếm căn chốt qua TrueNest; chưa có căn nào thì ẩn số.')) + '</p>';
  }

  function pickFile(accept, cb) {
    var inp = document.createElement('input'); inp.type = 'file'; inp.accept = accept || 'image/*';
    inp.addEventListener('change', function () { if (inp.files && inp.files[0]) cb(inp.files[0]); });
    inp.click();
  }

  App.route('/settings/kho', cp('C1', T('Trang Môi giới cá nhân của tôi')), function (ctx) {
    ctx.el.innerHTML = U3.page(cp('C1', T('Trang Môi giới cá nhân của tôi')), '<div data-body></div>');
    var body = ctx.el.querySelector('[data-body]'), data = null;
    var loader = UI.load(body, loadPage, function (d) { data = d; return d.locked ? lockedHtml(d.locked) : mainHtml(d); }, {
      what: T('trang Môi giới cá nhân'), skeleton: UI.skWrap(UI.skRows(3, 'tile') + gap(UI.skRows(4, 'tile'))), errorHtml: failure,
      onData: function (d) { if (d && !d.locked && window.TrueNestPageReport) window.TrueNestPageReport.entry(body.querySelector('[data-rep]')); }
    });
    var busy = false;   /* chặn bấm đúp: một lượt lưu / tải ảnh / xác minh tại một thời điểm */
    function waiting() { if (busy) { UI.toast(T('Đang lưu…')); return true; } return false; }
    function save(fields, keep) {
      if (waiting()) return Promise.resolve(null);
      busy = true;
      return API.updateBrokerPage(fields).then(function (d) { busy = false; COPY = d.copy || COPY; data = d; PF.haptic.success(); if (!keep) loader.reload(true); return d; },
        function (e) { busy = false; fail(e); });
    }
    /* Form mở ngay dưới nhóm có dòng vừa bấm; mở form này thì đóng form kia. */
    function form(html, og) {
      var main = body.querySelector('[data-form]'), low = body.querySelector('[data-form-og]');
      if (main) main.innerHTML = og ? '' : html;
      if (low) low.innerHTML = og ? html : '';
      var el = og ? low : main;
      var f = el && el.querySelector('.kh-field'); if (f && f.focus) f.focus();
      return el;
    }
    function upload(field) {
      pickFile('image/*', function (file) {
        if (waiting()) return;
        busy = true; UI.toast(T('Đang tải ảnh lên…'));
        API.uploadPhoto(file).then(function (r) { busy = false; var o = {}; o[field] = r.url; return save(o); }, function () { busy = false; PF.haptic.error(); UI.toast(cp('U1')); });
      });
    }
    body.addEventListener('click', function (e) {
      var go = e.target.closest('[data-go]');
      if (go && data && data.locked) { PF.haptic.tap(); App.go(go.getAttribute('data-go')); return; }
      if (!data || data.locked) return;
      var pal = e.target.closest('[data-pal]'), st = e.target.closest('[data-style]'), seo = e.target.closest('[data-seo]'), a = e.target.closest('[data-act]');
      if (pal) { PF.haptic.select(); save({ palette: pal.getAttribute('data-pal') }); return; }
      if (st) { PF.haptic.select(); save({ list_style: st.getAttribute('data-style') }); return; }
      if (seo) { PF.haptic.select(); save({ seo_index: seo.getAttribute('aria-checked') !== 'true' }); return; }
      if (!a) return;
      PF.haptic.tap();
      var act = a.getAttribute('data-act');
      if (act === 'view') { PF.openLink(viewUrl(data) + (viewUrl(data).indexOf('?') >= 0 ? '&' : '?') + 'own=1'); return; }   /* LISTINGREPORT L2: the broker's own look is not a visitor */
      if (act === 'share') {
        PF.copyText(viewUrl(data)).then(function (ok) {
          if (ok) { PF.haptic.success(); UI.toast(cp('C31', 'Đã chép link trang Môi giới cá nhân.')); }
          else { PF.haptic.error(); UI.toast(isEn() ? 'Could not copy. Open the page and copy the link by hand.' : 'Không chép được, mở trang rồi chép tay link giúp em nhé.'); }
        });
        return;
      }
      if (act === 'avatar') { upload('avatar_url'); return; }
      if (act === 'cover') { upload('cover_url'); return; }
      if (act === 'clear-avatar') { save({ avatar_url: '' }); return; }
      if (act === 'clear-cover') { save({ cover_url: '' }); return; }
      if (act === 'verify') {
        if (data.verified || waiting()) return;
        busy = true;
        API.verifyPhone().then(function () { busy = false; PF.haptic.success(); UI.toast(cp('P4')); }, function (e) { busy = false; fail(e); });
        return;
      }
      if (act === 'ogdesc') {
        form('<div class="kh-form"><textarea class="kh-field" data-ogd rows="3" maxlength="200">' + esc(data.og_description || '') + '</textarea>' +
          '<button type="button" class="tn-btn" data-act="ogdesc-save">' + esc(T('Lưu')) + '</button></div>', true);
        return;
      }
      if (act === 'ogdesc-save') { save({ og_description: body.querySelector('[data-ogd]').value }); return; }
      if (act === 'ogimg') {
        API.listingsAll().then(function (all) {
          var items = onPage(data, all);
          form('<div class="kh-form"><select class="kh-field" data-ogi><option value="">' + esc(cp('C28v')) + '</option>' +
            items.map(function (l) { return '<option value="' + esc(l.id) + '"' + (l.id === data.og_image_listing_id ? ' selected' : '') + '>' + esc(UI.listingTitle(l)) + '</option>'; }).join('') + '</select></div>', true);
          body.querySelector('[data-ogi]').addEventListener('change', function (ev) { save({ og_image_listing_id: ev.target.value }); });
        }, fail);
      }
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- Nhóm căn */
  function groupsHtml(d) {
    var groups = d.groups || [];
    var list = groups.length ? UI.rows(groups.map(function (g) {
      return U3.row({ to: '/settings/kho/groups/' + g.id, icon: 'listPlus', label: g.title, val: cp('C24v', '', { n: (g.listing_ids || []).length }) });
    })) : '<p class="v3-sub">' + esc(cp('G6', '', { you: d.you || '' })) + '</p>';
    return list + '<div class="kh-nofit"><button type="button" class="tn-btn tn-btn--soft" data-act="add">' + esc(cp('G1')) + '</button></div><div data-form></div>';
  }
  App.route('/settings/kho/groups', cp('C23', T('Nhóm căn')), function (ctx) {
    ctx.el.innerHTML = U3.page(cp('C23', T('Nhóm căn')), '<div data-body></div>');
    var body = ctx.el.querySelector('[data-body]'), data = null, creating = false;
    var loader = UI.load(body, loadPage, function (d) { data = d; return d.locked ? lockedHtml(d.locked) : groupsHtml(d); }, {
      what: T('nhóm căn'), skeleton: UI.skWrap(UI.skRows(3, 'tile')), errorHtml: failure
    });
    body.addEventListener('click', function (e) {
      var a = e.target.closest('[data-act]'); if (!a || !data || data.locked) return;
      PF.haptic.tap();
      if (a.getAttribute('data-act') === 'add') {
        body.querySelector('[data-form]').innerHTML = '<div class="kh-form"><input class="kh-field" data-title type="text" maxlength="40" placeholder="' + esc(cp('G2')) + '">' +
          '<p class="tn-fnote">' + esc(cp('G7')) + '</p><button type="button" class="tn-btn" data-act="add-save">' + esc(T('Lưu')) + '</button></div>';
      } else if (a.getAttribute('data-act') === 'add-save') {
        if (creating) { UI.toast(T('Đang lưu…')); return; }
        creating = true; a.disabled = true;
        API.createPageGroup(body.querySelector('[data-title]').value).then(function (g) { creating = false; PF.haptic.success(); App.go('/settings/kho/groups/' + g.id); },
          function (e) { creating = false; a.disabled = false; fail(e); });
      }
    });
    return { buttons: function () { return {}; } };
  });

  App.route('/settings/kho/groups/:id', cp('C23', T('Nhóm căn')), function (ctx) {
    var id = ctx.params.id, group = null, picked = {}, saving = false, alive = true;
    ctx.el.innerHTML = U3.page(cp('C23', T('Nhóm căn')), '<div data-body></div>');
    var body = ctx.el.querySelector('[data-body]');
    UI.load(body, function () {
      return Promise.all([loadPage(), API.listingsAll()]).then(function (r) {
        if (r[0].locked) return { locked: r[0].locked };
        var g = (r[0].groups || []).filter(function (x) { return String(x.id) === String(id); })[0];
        return { group: g, items: onPage(r[0], r[1]) };
      });
    }, function (d) {
      if (d.locked) return lockedHtml(d.locked);
      if (!d.group) return UI.msg('alert', cp('C23'), esc(cp('K18')), '', 'info');
      group = d.group; picked = {}; (group.listing_ids || []).forEach(function (x) { picked[x] = true; });
      return '<div class="kh-form"><input class="kh-field" data-title type="text" maxlength="40" value="' + esc(group.title) + '" aria-label="' + esc(cp('G3')) + '"></div>' +
        '<div class="v3-lst">' + d.items.map(function (l) { return window.TrueNestV3Rows.pick(l, !!picked[l.id], false); }).join('') + '</div>' + '<div class="kh-nofit"><button type="button" class="tn-btn tn-btn--soft" data-act="delete">' + esc(cp('G4')) + '</button></div>';
    }, { what: T('nhóm căn'), skeleton: UI.skWrap(UI.skRows(4, 'tile')), errorHtml: failure,
         /* nút đáy «Lưu thay đổi» vẽ theo group: tải xong phải vẽ lại (BROKERKHO-GROUPS 04/12) */
         onData: function () { App.refreshChrome(); }, onError: function () { group = null; App.refreshChrome(); } });
    function save() {
      if (!group || saving) return;
      saving = true; App.refreshChrome();
      var ids = Object.keys(picked).filter(function (k) { return picked[k]; });
      API.updatePageGroup(group.id, { title: body.querySelector('[data-title]').value, listing_ids: ids }).then(function () {
        PF.haptic.success(); App.back();
      }, function (e) { saving = false; App.refreshChrome(); fail(e); });
    }
    /* LISTPICK 07/12: nhóm căn chọn bằng đúng dòng căn của Quản lý căn (ảnh, giá, trạng thái); chạm dòng = bật/tắt. */
    body.addEventListener('click', function (e) {
      var p = e.target.closest('.v3-lr--pick[data-pick]'); if (!p) return;
      var id = p.getAttribute('data-pick'), on = !picked[id]; picked[id] = on; PF.haptic.select();
      p.classList.toggle('is-on', on); p.setAttribute('aria-checked', String(on)); p.setAttribute('aria-pressed', String(on));
      var ck = p.querySelector('.v3-ck'); if (ck) ck.innerHTML = on ? UI.ICON.check(14) : '';
    });
    body.addEventListener('keydown', function (e) { var p = e.target.closest && e.target.closest('.v3-lr--pick[data-pick]'); if (p && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); p.click(); } });
    body.addEventListener('click', function (e) {
      if (!e.target.closest('[data-act="delete"]') || !group) return;
      PF.haptic.tap();
      PF.confirm(cp('G5', '', { title: group.title }), function (ok) {
        if (ok) API.deletePageGroup(group.id).then(function () { PF.haptic.success(); App.back(); }, fail);
      });
    });
    return {
      buttons: function () { return group ? { main: { text: saving ? T('Đang lưu…') : T('Lưu thay đổi'), disabled: saving, loading: saving, onClick: save } } : {}; },
      destroy: function () { alive = false; }
    };
  });

  /* ---------------------------------------------------------------- Căn ẩn khỏi trang */
  App.route('/settings/kho/hidden', cp('C24', T('Căn ẩn khỏi trang')), function (ctx) {
    ctx.el.innerHTML = U3.page(cp('C24', T('Căn ẩn khỏi trang')), '<div data-body></div>');
    var body = ctx.el.querySelector('[data-body]'), hidden = {};
    UI.load(body, function () {
      return Promise.all([loadPage(), API.listingsAll()]).then(function (r) {
        if (r[0].locked) return { locked: r[0].locked };
        return { hidden_ids: r[0].hidden_ids || [], items: onPage(r[0], r[1]) };
      }, function (e) { throw e; });
    }, function (d) {
      if (d.locked) return lockedHtml(d.locked);
      hidden = {}; d.hidden_ids.forEach(function (x) { hidden[x] = true; });
      if (!d.items.length) return '<p class="v3-sub">' + esc(cp('H1')) + '</p>';
      return '<p class="v3-sub">' + esc(cp('H3')) + '</p>' + UI.rows(d.items.map(function (l) {
        return '<div class="tn-row tn-row--plain"><span class="tn-row__lb">' + esc(UI.listingTitle(l)) + '<span class="tn-row__sub">' + esc(UI.areaLabel(l)) + '</span></span>' +
          sw(!hidden[l.id], 'data-lid="' + esc(l.id) + '" aria-label="' + esc(cp('H2')) + '"') + '</div>';
      }));
    }, { what: T('căn'), skeleton: UI.skWrap(UI.skRows(4, 'tile')), errorHtml: failure });
    body.addEventListener('click', function (e) {
      var s = e.target.closest('[data-lid]'); if (!s) return;
      PF.haptic.select();
      var on = s.getAttribute('aria-checked') === 'true';          /* đang hiện -> bấm là ẩn */
      s.setAttribute('aria-checked', String(!on));
      API.hideListingOnPage(s.getAttribute('data-lid'), on).then(null, function (err) { s.setAttribute('aria-checked', String(on)); fail(err); });
    });
    return { buttons: function () { return {}; } };
  });
})();
