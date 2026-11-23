/* TrueNest v3 N5: Lịch xem (/viewings).
 * Hành vi chép đúng từ trang v2 cùng tên (GET /api/viewings?scope=all, bộ nút theo loại buổi, lệnh ghi, câu hỏi lại, câu báo,
 * sheet Đổi giờ / Ghi phản hồi / Chọn giờ); chỉ đổi giao diện sang v3: ba tab Sắp tới / Chờ chốt / Đã xem, thẻ buổi có nút ngay trên thẻ,
 * lối Đặt lịch là nút "+" ở đầu trang. Không nút đáy. Dữ liệu chỉ qua TrueNestAPI; liên kết qua TrueNestUI3.href. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, F = window.TrueNestForms, I = UI.ICON, esc = UI.esc;
  var titleOf = UI.listingTitle;

  function clean(s) { return (!s || s === '—' || s === '-') ? '' : String(s); }
  function goLink(path, label, cls, extra) { return '<a class="' + (cls || 'tn-btn tn-btn--soft') + '" href="' + U3.href(path) + '" data-go="' + esc(path) + '"' + (extra || '') + '>' + label + '</a>'; }

  function vwStatusPill(v) {
    var state = v.state || v.status;
    var key = state === 'pending' ? 'urgent' : state === 'done' ? 'open' : state === 'cancelled' ? 'rented' : 'soon';
    return UI.pill(v.status_label || v.status_vi || v.status || '', key, state === 'pending' ? 'clock' : '');
  }
  function vwTitleLine(v) {
    var titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), nl = (v.listing_ids || []).length;
    return [titles[0] ? titles[0] + (titles.length > 1 ? ' +' + (titles.length - 1) : '') : (nl ? nl + ' căn' : ''), clean(v.notes)].filter(Boolean).join(' · ');
  }
  function feedbackLines(v) {
    var map = v.feedback || {}, ids = v.listing_ids || [], titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), out = [];
    if (!ids.length && map._all) out.push('Nhận xét chung: ' + map._all);
    ids.forEach(function (id, i) { if (map[id]) out.push((titles[i] || 'Căn đã xem') + ': ' + map[id]); });
    return out.join(' · ');
  }
  function skeleton() {
    var one = '<div class="tn-card v3-vw">' + UI.sb('56px', 40, 'flex:none') + '<div class="v3-vw__b">' + UI.sb('55%', 16) + UI.sb('75%', 12, 'margin-top:6px') + '</div></div>';
    return UI.skWrap(UI.sb('100%', 44, 'border-radius:14px') + '<div class="v3-gap">' + one + '</div><div class="v3-gap">' + one + '</div><div class="v3-gap">' + one + '</div>');
  }

  App.route('/viewings', 'Lịch xem', function (ctx) {
    ctx.el.innerHTML = U3.page('Lịch xem', '<div class="v3-vwhead">' + goLink('/viewings/new', I.plus(16) + 'Đặt lịch', 'tn-btn tn-btn--soft tn-btn--sm') + '</div><div data-notice></div><div data-list></div>');
    var list = ctx.el.querySelector('[data-list]'), notice = ctx.el.querySelector('[data-notice]');
    var byId = {}, keys = {}, busy = {}, handle, sheetMain = null, tab = 'upcoming', model = null;
    function setNotice(text) {
      notice.innerHTML = text ? '<div class="tn-banner tn-banner--warn" role="status">' + I.alert(20) + '<div class="tn-banner__t"><b>Lưu ý</b>' + esc(text) + '</div></div>' : '';
    }
    function keyFor(id, act) { var k = id + ':' + act; if (!keys[k]) keys[k] = API.newKey(); return keys[k]; }

    function card(v, kind) {
      var acts = [], id = esc(v.id);
      var VWK = { confirm: 'primary', done: 'primary', rebook: 'primary', resched: 'soft', decline: 'danger', cancel: 'danger', noshow: 'danger' };
      function b(act, cls, icon, text) { return '<button type="button" class="tn-btn ' + cls + ' v3-vw__btn v3-vw__btn--' + (VWK[act] || 'soft') + '" data-vw="' + act + '" data-id="' + id + '">' + I[icon](16) + text + '</button>'; }
      if (kind === 'pending') acts = [b('resched', 'tn-btn--soft', 'clock', 'Đổi giờ'), b('decline', 'tn-btn--danger', 'close', 'Từ chối')];
      if (kind === 'pending' && (!v.preferred_band || (v.band_hours || []).length)) acts.unshift(b('confirm', '', 'check', 'Xác nhận'));
      else if (kind === 'overdue') acts = [b('resched', 'tn-btn--soft', 'clock', 'Đổi giờ'), b('decline', 'tn-btn--danger', 'close', 'Từ chối')];
      else if (kind === 'await') acts = [b('done', 'tn-btn--soft', 'check', 'Đã xem'), b('noshow', 'tn-btn--danger', 'close', 'Khách không đến')];
      else if (kind === 'answered') acts = [b('done', 'tn-btn--soft', 'check', 'Ghi phản hồi')];
      else if (kind === 'past' && v.no_show && v.client_id) acts = [b('rebook', 'tn-btn--soft', 'calendar', 'Hẹn lại')];
      else if (kind === 'scheduled') acts = [b('done', 'tn-btn--soft', 'check', 'Đã xem'), b('resched', 'tn-btn--soft', 'clock', 'Đổi giờ'), b('cancel', 'tn-btn--danger', 'close', 'Hủy lịch')];
      var who = esc(v.client_name || 'Khách');
      var name = v.client_id ? '<a href="' + U3.href('/clients/' + encodeURIComponent(v.client_id)) + '" data-go="/clients/' + esc(encodeURIComponent(v.client_id)) + '">' + who + '</a>' : who;
      var dt = UI.splitDT(v.scheduled_at);
      var when = (kind === 'scheduled' || kind === 'pending' ? '' : dt.s + ' ') + (kind === 'overdue' ? 'đã quá giờ' : kind === 'await' ? 'đã qua giờ hẹn' : '');
      var fb = feedbackLines(v);
      return '<article class="tn-card v3-vw" data-viewing="' + id + '" data-card="' + id + '">' +
        '<div class="v3-vw__top"><span class="v3-vw__tm v3-num">' + esc(dt.t) + '<small>' + esc(dt.s) + '</small></span>' +
        '<div class="v3-vw__b"><b class="v3-vw__who">' + name + '</b>' +
        (vwTitleLine(v) ? '<span class="v3-vw__sub">' + esc(vwTitleLine(v)) + '</span>' : '') + (when.trim() ? '<span class="v3-vw__sub">' + esc(when.trim()) + '</span>' : '') + '</div>' + vwStatusPill(v) + '</div>' +
        (fb ? '<div class="v3-vw__fb">' + esc(fb) + '</div>' : '') +
        (acts.length ? '<div class="v3-vw__act">' + acts.join('') + '</div>' : '') + '</article>';
    }
    function lock(id, on) { Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-card="' + id + '"] button'), function (x) { x.disabled = on; }); }
    function run(v, act, call, okText) {
      if (busy[v.id]) return;
      busy[v.id] = true; lock(v.id, true); setNotice('');
      call(keyFor(v.id, act)).then(function (res) {
        busy[v.id] = false; delete keys[v.id + ':' + act]; PF.haptic.success(); UI.toast(okText);
        if (res && res.warning_vi) setNotice(res.warning_vi);
        handle.reload();
      }, function (e) {
        busy[v.id] = false; PF.haptic.error(); UI.toast(UI.errorText(e));
        if (e && (e.status === 409 || e.status === 404 || e.status === 400)) handle.reload(); else lock(v.id, false);
      });
    }

    function feedbackSheet(v) {
      UI.sheet(v.client_name || 'Khách', function (body, sh) {
        var ids = v.listing_ids || [], titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), key = API.newKey(), saving = false;
        var fields = ids.length ? ids.map(function (id, i) {
          return '<div class="field"><label for="fb-' + esc(id) + '">' + esc(titles[i] || 'Căn đã xem') + '</label><textarea id="fb-' + esc(id) + '" data-feedback="' + esc(id) + '" maxlength="1000" placeholder="Khách nói gì về căn này?"></textarea></div>';
        }).join('') : '<div class="field"><label for="fb-all">Nhận xét chung</label><textarea id="fb-all" data-feedback="_all" maxlength="1000" placeholder="Khách nói gì về căn này?"></textarea></div>';
        body.innerHTML = '<p class="tn-hint tn-feedback-sheet__intro">Lưu lại ý kiến của khách để tiện theo dõi sau buổi xem.</p>' + fields +
          '<p class="form-error" role="alert" data-err hidden></p><div class="sheet__actions"><button type="button" class="btn btn--primary" data-liked>👍 Khách thích</button><button type="button" class="btn tn-btn--quiet" data-skip>Bỏ qua, chỉ ghi đã xem</button>' +
          (PF.inTelegram() ? '' : '<button type="button" class="btn btn--primary" data-save>Lưu phản hồi</button>') + '</div>';
        var err = body.querySelector('[data-err]'), areas = body.querySelectorAll('textarea[data-feedback]');
        function map() { var out = {}; Array.prototype.forEach.call(areas, function (area) { if (area.value.trim()) out[area.getAttribute('data-feedback')] = area.value; }); return out; }
        function dirty() { return Object.keys(map()).length > 0; }
        function teardown() { sheetMain = null; PF.setClosingConfirm(false); App.refreshChrome(); }
        function submit(withFeedback) {
          if (saving) return;
          saving = true; err.hidden = true; PF.haptic.tap();
          var save = body.querySelector('[data-save]'); if (save) save.disabled = true;
          PF.setButtons({ main: { text: 'Lưu phản hồi', onClick: function () {}, disabled: true, loading: true } });
          API.doneViewing(v.id, withFeedback ? map() : null, key).then(function () {
            PF.haptic.success(); teardown(); sh.close(); UI.toast('Đã ghi buổi xem đã diễn ra'); handle.reload();
          }, function (e) {
            saving = false; if (save) save.disabled = false; PF.haptic.error(); err.textContent = UI.errorText(e); err.hidden = false;
            sheetMain = { text: 'Lưu phản hồi', onClick: function () { submit(true); } }; App.refreshChrome();
          });
        }
        function submitLiked() {
          if (saving) return;
          saving = true; err.hidden = true; PF.haptic.tap();
          API.doneViewing(v.id, null, key, true).then(function () {
            PF.haptic.success(); teardown(); sh.close(); UI.toast('Đã ghi khách thích'); handle.reload();
          }, function (e) {
            saving = false; PF.haptic.error(); err.textContent = UI.errorText(e); err.hidden = false;
          });
        }
        Array.prototype.forEach.call(areas, function (area) { area.addEventListener('input', function () { PF.setClosingConfirm(dirty()); }); });
        body.querySelector('[data-skip]').addEventListener('click', function () { submit(false); });
        body.querySelector('[data-liked]').addEventListener('click', submitLiked);
        var save0 = body.querySelector('[data-save]'); if (save0) save0.addEventListener('click', function () { submit(true); });
        sheetMain = { text: 'Lưu phản hồi', onClick: function () { submit(true); } }; App.refreshChrome();
        sh.box.querySelector('.icon-btn').addEventListener('click', teardown);
        sh.box.parentNode.addEventListener('click', function (e) { if (e.target === sh.box.parentNode) teardown(); });
        document.addEventListener('keydown', function onEsc(e) { if (e.key === 'Escape') { document.removeEventListener('keydown', onEsc); teardown(); } });
      });
    }
    /* Lịch khách đặt theo buổi: môi giới chọn giờ trong buổi (band_hours do máy chủ tính), "Giờ khác" mở Đổi giờ. */
    function hourSheet(v) {
      UI.sheet('Chọn giờ xem', function (body, sh) {
        var hrs = v.band_hours || [];
        body.innerHTML = '<p class="tn-hint">' + esc((v.client_name || 'Khách') + ' · khách chọn buổi ' + ({ morning: 'sáng', afternoon: 'chiều', evening: 'tối' }[v.preferred_band] || '') + ' ngày ' + UI.fmtDay(UI.dayKey(Number(v.scheduled_at))) + ' (giờ Việt Nam)') + '</p>' +
          '<div class="sheet__actions v3-wrap">' + hrs.map(function (t) { return '<button type="button" class="btn btn--primary" data-hour="' + esc(t) + '">' + esc(t) + '</button>'; }).join('') +
          '<button type="button" class="btn" data-other>Giờ khác</button></div>';
        body.addEventListener('click', function (e) {
          if (e.target.closest('[data-other]')) { sh.close(); rescheduleSheet(v); return; }
          var btn = e.target.closest('[data-hour]'); if (!btn) return;
          var t = btn.getAttribute('data-hour'); sh.close();
          run(v, 'confirm', function (k) { return API.confirmViewing(v.id, k, t); }, 'Đã xác nhận lịch xem');
        });
      });
    }
    function rescheduleSheet(v) {
      UI.sheet('Đổi giờ xem', function (body, sh) {
        var today = UI.dayKey(Date.now() / 1000), dk = UI.dayKey(Number(v.scheduled_at)); if (dk < today) dk = today;
        body.innerHTML = '<p class="tn-hint">' + esc((v.client_name || 'Khách') + ' · giờ hiện tại ' + UI.fmtDateTime(v.scheduled_at) + ' (giờ Việt Nam)') + '</p>' +
          '<div class="field"><label for="rs-d">Ngày</label><input id="rs-d" type="date" min="' + esc(today) + '" value="' + esc(dk) + '"></div>' +
          '<div class="field"><label for="rs-t">Giờ</label><input id="rs-t" type="time" value="' + esc(UI.splitDT(v.scheduled_at).t) + '"></div>' +
          '<p class="form-error" role="alert" data-err hidden></p><div class="sheet__actions"><button type="button" class="btn" data-cancel>Đóng</button><button type="button" class="btn btn--primary" data-ok>Đổi giờ</button></div>';
        var d = body.querySelector('#rs-d'), t = body.querySelector('#rs-t'), err = body.querySelector('[data-err]'), ok = body.querySelector('[data-ok]'), key = API.newKey();
        function changed() { key = API.newKey(); err.hidden = true; }
        d.addEventListener('input', changed); t.addEventListener('input', changed);
        body.querySelector('[data-cancel]').addEventListener('click', sh.close);
        ok.addEventListener('click', function () {
          if (!d.value || !t.value) { err.textContent = 'Chọn ngày và giờ.'; err.hidden = false; PF.haptic.error(); return; }
          ok.disabled = true; err.hidden = true; PF.haptic.tap(); setNotice('');
          API.rescheduleViewing(v.id, d.value, t.value, key).then(function (res) {
            PF.haptic.success(); sh.close(); UI.toast('Đã đổi giờ xem');
            if (res && res.warning_vi) setNotice(res.warning_vi);
            handle.reload();
          }, function (e) {
            ok.disabled = false; PF.haptic.error(); err.textContent = UI.errorText(e); err.hidden = false;
            if (e && e.status === 409) handle.reload();
          });
        });
      });
    }

    ctx.el.addEventListener('click', function (e) {
      var tb = e.target.closest('[data-tab]');
      if (tb && model) { PF.haptic.select(); tab = tb.getAttribute('data-tab'); list.innerHTML = view(); return; }
      var bt = e.target.closest('[data-vw]'); if (!bt) return;
      var v = byId[bt.getAttribute('data-id')]; if (!v) return;
      var act = bt.getAttribute('data-vw');
      PF.haptic.tap();
      if (act === 'confirm') { if (v.preferred_band && (v.band_hours || []).length) hourSheet(v); else run(v, act, function (k) { return API.confirmViewing(v.id, k); }, 'Đã xác nhận lịch xem'); }
      else if (act === 'resched') rescheduleSheet(v);
      else if (act === 'done') feedbackSheet(v);
      else if (act === 'decline') PF.confirm('Từ chối lịch xem này? Lịch chuyển sang Đã hủy, em vẫn giữ dòng để ' + UI.address() + ' xem lại.', function (ok) { if (ok) run(v, act, function (k) { return API.declineViewing(v.id, k); }, 'Đã từ chối lịch xem'); });
      else if (act === 'cancel') PF.confirm('Hủy lịch xem này? Lịch chuyển sang Đã hủy, em vẫn giữ dòng để ' + UI.address() + ' xem lại.', function (ok) { if (ok) run(v, act, function (k) { return API.cancelViewing(v.id, false, k); }, 'Đã hủy lịch xem'); });
      else if (act === 'noshow') PF.confirm('Ghi khách không đến? Lịch chuyển sang Đã hủy với ghi chú Khách không đến.', function (ok) { if (ok) run(v, act, function (k) { return API.cancelViewing(v.id, true, k); }, 'Đã ghi khách không đến'); });
      else if (act === 'rebook') F.open('/viewings/new', { client_id: v.client_id, client_label: v.client_name || 'Khách' });
    });

    /* Khách đã trả lời S9 (máy chủ tính state = done) nhưng lịch còn lưu scheduled: nhãn Đã xem, ngoài nhóm chờ phản hồi, vẫn ghi phản hồi được. */
    function answeredOnly(v) { return v.status === 'scheduled' && v.state === 'done'; }
    function sec(title, n) { return UI.sec(title, '<span class="tn-sec__n">' + n + '</span>'); }
    function none(text) { return '<div class="tn-card">' + UI.note('calendar', text) + '</div>'; }
    function view() {
      var m = model, today = UI.dayKey(Date.now() / 1000), nowSec = Date.now() / 1000;
      var tabs = [['upcoming', 'Sắp tới', m.sched.length], ['pending', 'Chờ chốt', m.pend.length], ['past', 'Đã xem', m.aw.length + m.past.length]];
      var h = '<div class="v3-seg" role="tablist" aria-label="Lịch xem">' + tabs.map(function (t) {
        return '<button type="button" role="tab" data-tab="' + t[0] + '" aria-selected="' + (tab === t[0] ? 'true' : 'false') + '">' + t[1] + ' ' + t[2] + '</button>';
      }).join('') + '</div>';
      if (tab === 'pending') {
        h += m.pend.length ? sec('Chờ ' + UI.address() + ' xác nhận', m.pend.length + ' lịch') + '<div class="tn-list">' +
          m.pend.map(function (v) { return card(v, Number(v.scheduled_at) < nowSec ? 'overdue' : 'pending'); }).join('') + '</div>' : none('Không có lịch chờ xác nhận.');
      } else if (tab === 'past') {
        if (m.aw.length) h += sec('Chưa ghi kết quả', m.aw.length + ' lịch') + '<div class="tn-list">' + m.aw.map(function (v) { return card(v, 'await'); }).join('') + '</div>';
        if (m.past.length) h += sec('Đã qua', m.past.length + ' lịch') + '<div class="tn-list">' + m.past.map(function (v) { return card(v, answeredOnly(v) ? 'answered' : 'past'); }).join('') + '</div>';
        if (!m.aw.length && !m.past.length) h += none('Chưa có buổi xem nào đã qua.');
      } else {
        var groups = [], idx = {};
        m.sched.forEach(function (v) {
          var k = UI.dayKey(Number(v.scheduled_at));
          if (!(k in idx)) { idx[k] = groups.length; groups.push({ k: k, items: [] }); }
          groups[idx[k]].items.push(v);
        });
        groups.forEach(function (g) {
          h += sec(UI.fmtDay(g.k) + (g.k === today ? ' · Hôm nay' : ''), g.items.length + ' buổi') + '<div class="tn-list">' + g.items.map(function (v) { return card(v, 'scheduled'); }).join('') + '</div>';
        });
        if (!groups.length) h += none('Chưa có lịch sắp tới.');
      }
      return h;
    }
    handle = UI.load(list, function () { return API.viewings('all'); }, function (data) {
      var all = (data.viewings || []).slice(), aw = (data.awaiting_feedback || []).slice().sort(function (a, b) { return Number(b.scheduled_at) - Number(a.scheduled_at); }), awaiting = {};
      aw.forEach(function (v) { awaiting[v.id] = true; });
      var vs = all.filter(function (v) { return !awaiting[v.id] && !answeredOnly(v) && (v.status === 'scheduled' || v.status === 'pending'); }).sort(function (a, b) { return Number(a.scheduled_at) - Number(b.scheduled_at); });
      var past = all.filter(function (v) { return v.status === 'done' || v.status === 'cancelled' || answeredOnly(v); }).sort(function (a, b) { return Number(b.scheduled_at) - Number(a.scheduled_at); });
      if (!vs.length && !aw.length && !past.length) { model = null; return ''; }
      byId = {}; vs.concat(aw, past).forEach(function (v) { byId[v.id] = v; });
      model = {
        pend: vs.filter(function (v) { return v.status === 'pending'; }),
        sched: vs.filter(function (v) { return v.status !== 'pending'; }), aw: aw, past: past
      };
      return view();
    }, {
      what: 'lịch xem', skeleton: skeleton(), errorHtml: U3.loadError('lịch xem'),
      empty: UI.emptyState('calendar', 'Chưa có lịch xem sắp tới', 'Đặt lịch xem cho khách, hoặc đặt từ thẻ căn.',
        goLink('/viewings/new', I.plus(16) + 'Đặt lịch xem') + ' ' + goLink('/listings', 'Gửi căn cho khách', 'tn-btn tn-btn--quiet'))
    });
    return { buttons: function () { return sheetMain ? { main: sheetMain } : {}; } };
  });
})();
