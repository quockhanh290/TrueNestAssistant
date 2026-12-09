/* TrueNest v2 - trang tĩnh và trang "chưa có trên mini app": Hướng dẫn, không tìm thấy (Công cụ nằm ở pages-tools.js) (các form ghi nằm ở pages-forms.js).
 * Các trang này chưa có API (xem docs/design/navigation-2026-10-17.md mục 2 và 10, W11); nói thẳng điều đó thay vì giả vờ có form.
 * Dựng bằng bộ thành phần tn-* (ui2.js). Không gọi API nên không có trạng thái tải/lỗi; mỗi trang có đúng một hành động chính.
 */
(function () {
  'use strict';
  var UI = window.TrueNestUI, App = window.TrueNestApp, PF = window.TrueNestPlatform, I = UI.ICON, esc = UI.esc;

  function info(ctx, title, icon, acc, heading, text, actions, steps) {
    ctx.el.innerHTML = UI.tnPage(title, '<div class="tn-card tn-empty" style="margin-top:12px">' + UI.tile(icon, acc, 64, 32) + '<h2>' + esc(heading) + '</h2><p>' + esc(text) + '</p>' + (actions || '') + '</div>' + (steps || ''));
    ctx.el.addEventListener('click', function (e) {
      if (e.target.closest('[data-close]')) { PF.haptic.tap(); PF.close(); }
    });
    return { buttons: function () { return {}; } };
  }
  App.route('/help', 'Hướng dẫn', function (ctx) {
    var steps = [
      ['blue', 'Thêm căn', 'Gửi tin đăng và ảnh cho bot; bot tách thông tin và báo phần còn thiếu.'],
      ['orange', 'Gửi cho khách', 'Mở căn, bấm Gửi cho khách để tạo trang xem riêng rồi chọn người nhận trong Telegram.'],
      ['purple', 'Đặt lịch xem', 'Bấm Đặt lịch trên thẻ căn, chọn khách và giờ. Lịch hôm nay hiện ngay ở trang chính.'],
      ['green', 'Giữ tin mới', 'Căn quá 7 ngày chưa xác nhận còn trống sẽ được nhắc ở trang chính.']
    ];
    ctx.el.innerHTML = UI.tnPage('Hướng dẫn', '<div style="padding-top:12px">' + UI.sec('Bốn việc thường làm') +
      UI.rows(steps.map(function (x, i) { return '<div class="tn-row">' + UI.numTile(i + 1, x[0]) + '<span class="tn-row__lb"><b>' + esc(x[1]) + '</b><span class="tn-row__sub">' + esc(x[2]) + '</span></span></div>'; })) + '</div>');
    return { buttons: function () { return {}; } };
  });

  App.notFound(function (ctx) {
    var T = UI.T || function (x) { return x; };   /* BROKER-EN: bang EN co 3 cau nay; thieu bang (khach thue) -> giu cau Viet */
    return info(ctx, T('Không tìm thấy'), 'alert', 'red', T('Không tìm thấy trang này'), T('Đường dẫn không đúng hoặc trang đã đổi chỗ.'),
      '<a class="tn-btn" href="/v2/" data-go="/">' + esc(T('Về trang chính')) + '</a>');
  });
})();
