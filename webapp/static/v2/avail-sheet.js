/* AVAIL L3: tấm đáy hỏi «còn trống?» trước khi chép link / gửi trang /s/ (mọi đường dùng chung qua API.onAvailability).
 * Mọi câu do máy chủ trả (db/availability_text.py): tiêu đề A7, nút từng căn A9 (bấm = đánh dấu đã thuê, bấm lại = bỏ dấu),
 * nút đáy A8 gửi các căn còn lại (đang gửi hiện A12), S4 lưu «không hỏi nữa» rồi hiện S5. Tệp này không viết câu mới.
 * Trạng thái: đang gửi (nút khoá + A12), lỗi mạng / 401 / lỗi máy chủ (câu lỗi chung, giữ tấm để thử lại). */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform;
  if (!UI || !API || !PF) return;
  var esc = UI.esc;
  /* Lỗi giữ tấm lại để thử lại; lỗi khác (đã thuê hết, cần gói...) đóng tấm và trả cho trang đang gọi. */
  function retryable(e) { return !e || e.status === 0 || e.status === 401 || e.status === 408 || e.status >= 500 || e.code === 'network' || e.code === 'timeout'; }

  API.onAvailability = function (q, run) {
    return new Promise(function (resolve, reject) {
      var rented = [], busy = false, open = true;
      var scrim = document.createElement('div');
      scrim.className = 'scrim tn-avail';
      scrim.innerHTML = '<div class="sheet tn-avail__sheet" role="dialog" aria-modal="true" aria-label="' + esc(q.text) + '" data-testid="avail-sheet">' +
        '<div class="sheet__head"><h2>' + esc(q.text) + '</h2><button type="button" class="icon-btn" data-avail-close aria-label="' + esc((UI.T || String)('Đóng')) + '">' + UI.ICON.close(18) + '</button></div>' +
        '<div class="tn-avail__list">' + (q.rented_buttons || []).map(function (b) {
          return '<button type="button" class="tn-avail__row" aria-pressed="false" data-id="' + esc(b.listing_id) + '" data-testid="avail-rented-' + esc(b.listing_id) + '">' +
            '<span class="tn-avail__box" aria-hidden="true">' + UI.ICON.check(14) + '</span><span>' + esc(b.text) + '</span></button>';
        }).join('') + '</div>' +
        '<div class="tn-avail__foot"><p class="tn-avail__msg" role="status" data-avail-msg></p>' +
        '<button type="button" class="btn btn--primary tn-avail__send" data-testid="avail-all">' + esc(q.all_button) + '</button>' +
        '<button type="button" class="tn-avail__never" data-testid="avail-never">' + esc(q.never_button) + '</button></div></div>';
      var send = scrim.querySelector('[data-testid="avail-all"]'), never = scrim.querySelector('[data-testid="avail-never"]'), msg = scrim.querySelector('[data-avail-msg]');
      var total = (q.rented_buttons || []).length, previous = document.activeElement;

      function paint() {
        var left = total - rented.length;
        send.textContent = busy ? q.busy_text : (rented.length ? q.send_buttons[left] : q.all_button);
        send.disabled = busy; send.setAttribute('aria-busy', String(busy)); never.disabled = busy;
        Array.prototype.forEach.call(scrim.querySelectorAll('.tn-avail__row'), function (row) {
          row.disabled = busy; row.setAttribute('aria-pressed', String(rented.indexOf(row.getAttribute('data-id')) >= 0));
        });
      }
      function close() {
        if (!open) return;
        open = false;
        window.removeEventListener('popstate', cancel);
        document.removeEventListener('keydown', onKey);
        if (scrim.parentNode) scrim.parentNode.removeChild(scrim);
        if (previous && previous.focus) { try { previous.focus(); } catch (e) { /* bỏ qua */ } }
        if (App && App.refreshChrome) App.refreshChrome();     /* trả BackButton cho trang bên dưới */
      }
      function cancel() {
        if (!open || busy) { if (open) back(); return; }
        close();
        var e = new Error('avail_cancelled'); e.code = 'avail_cancelled'; e.data = {};
        reject(e);
      }
      function back() { PF.setBack(cancel); }
      function onKey(e) { if (e.key === 'Escape') cancel(); }
      function submit() {
        if (busy) return;
        busy = true; msg.textContent = ''; PF.haptic.tap(); paint(); back();
        run(rented.slice()).then(function (r) { PF.haptic.success(); close(); resolve(r); }, function (e) {
          busy = false; PF.haptic.error();
          if (!retryable(e)) { close(); reject(e); return; }
          msg.textContent = UI.errorText(e); paint(); back();
        });
      }
      scrim.addEventListener('click', function (e) {
        e.stopPropagation();
        if (e.target === scrim || e.target.closest('[data-avail-close]')) { cancel(); return; }
        if (busy) return;
        var row = e.target.closest('.tn-avail__row');
        if (row) {
          var id = row.getAttribute('data-id'), at = rented.indexOf(id);
          if (at >= 0) rented.splice(at, 1); else rented.push(id);
          PF.haptic.select(); paint(); return;
        }
        if (e.target.closest('[data-testid="avail-all"]')) { submit(); return; }
        if (e.target.closest('[data-testid="avail-never"]')) {
          PF.haptic.tap(); never.disabled = true; msg.textContent = '';
          API.setShareMode('auto').then(function () { PF.haptic.success(); never.hidden = true; msg.textContent = q.never_done; back(); },
            function (er) { PF.haptic.error(); never.disabled = false; msg.textContent = UI.errorText(er); back(); });
        }
      });
      window.addEventListener('popstate', cancel);
      document.addEventListener('keydown', onKey);
      document.body.appendChild(scrim);
      back();
      paint();
    });
  };
})();
