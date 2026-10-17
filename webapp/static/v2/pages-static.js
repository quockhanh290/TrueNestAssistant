/* TrueNest v2 - trang tĩnh và trang "chưa có trên mini app": Công cụ, Hướng dẫn, Thêm căn/khách, Đặt lịch xem, không tìm thấy.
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
  var closeBtn = function () { return PF.inTelegram() ? '<button type="button" class="tn-btn" data-close>Đóng và mở chat với bot</button>' : ''; };
  /** Ba bước ngắn dưới thẻ chính: số thứ tự + việc cần làm với bot. */
  function botSteps(list) {
    return UI.sec('Cách làm với bot') + UI.rows(list.map(function (x, i) { return '<div class="tn-row">' + UI.numTile(i + 1, x[0]) + '<span class="tn-row__lb">' + esc(x[1]) + '</span></div>'; }));
  }

  App.route('/listings/new', function (ctx) {
    return info(ctx, 'Thêm căn', 'plus', 'blue', 'Thêm căn bằng cách gửi tin cho bot',
      'Gửi nội dung tin đăng và ảnh cho bot, bot sẽ tạo căn và báo phần còn thiếu. Nhập trực tiếp trong ứng dụng này đang được dựng.', closeBtn(),
      botSteps([['blue', 'Mở chat với bot và gửi nội dung tin đăng.'], ['orange', 'Gửi ảnh của căn (càng nhiều ảnh, tin càng đầy đủ).'], ['green', 'Bot báo phần còn thiếu; bổ sung rồi xem căn ở mục Căn hộ.']]));
  });
  App.route('/clients/new', function (ctx) {
    return info(ctx, 'Thêm khách', 'userPlus', 'orange', 'Thêm khách bằng cách gửi yêu cầu cho bot',
      'Gửi yêu cầu của khách (số phòng, ngân sách, khu vực) cho bot. Form thêm khách trong ứng dụng này đang được dựng.', closeBtn(),
      botSteps([['orange', 'Mở chat với bot và gửi yêu cầu của khách.'], ['blue', 'Ghi rõ số phòng, ngân sách và khu vực.'], ['green', 'Khách hiện ở mục Khách, kèm danh sách căn hợp.']]));
  });
  App.route('/viewings/new', function (ctx) {
    return info(ctx, 'Đặt lịch xem', 'calendarPlus', 'purple', 'Đặt lịch từ căn cần xem',
      'Mở danh sách căn, bấm Đặt lịch trên thẻ căn rồi chọn khách và giờ xem.',
      '<a class="tn-btn" href="/v2/listings" data-go="/listings">Mở danh sách căn</a>',
      botSteps([['blue', 'Mở danh sách căn và chọn căn khách muốn xem.'], ['purple', 'Bấm Đặt lịch trên thẻ căn.'], ['green', 'Chọn khách và giờ xem; lịch hiện ở mục Lịch xem.']]));
  });

  App.route('/tools', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Công cụ', '<div style="padding-top:12px">' + UI.rows([
      UI.row({ icon: 'doc', acc: 'blue', label: 'Mẫu tin nhắn', sub: 'Dùng trong bot: mở menu bot, chọn Mẫu tin nhắn.', pill: UI.pill('Trong bot', 'open') }),
      UI.row({ icon: 'image', acc: 'purple', label: 'Bộ marketing', sub: 'Đang được dựng cho ứng dụng này.', pill: UI.pill('Sắp có', 'soon') })
    ]) + '</div>');
    return { buttons: function () { return {}; } };
  });

  App.route('/help', function (ctx) {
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
    return info(ctx, 'Không tìm thấy', 'alert', 'red', 'Không tìm thấy trang này', 'Đường dẫn không đúng hoặc trang đã đổi chỗ.',
      '<a class="tn-btn" href="/v2/" data-go="/">Về trang chính</a>');
  });
})();
