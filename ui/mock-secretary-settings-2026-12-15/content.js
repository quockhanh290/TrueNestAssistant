/* SECUI 15/12: dựng mẫu Cài đặt › Thư ký bằng chính UI.row / UI.sec / UI.pill / UI.msg / UI.skeleton của app (ui2.js). */
(function () {
  var UI = window.TrueNestUI, I = UI.ICON, esc = UI.esc;
  var q = new URLSearchParams(location.search), S = q.get('s') || 'active';
  document.documentElement.setAttribute('data-scheme', q.get('scheme') === 'dark' ? 'dark' : 'light');
  document.getElementById('tg').innerHTML = I.chevron ? '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="transform:rotate(180deg)"><path d="m9 18 6-6-6-6"/></svg><span>TrueNest</span>' : '';
  function sw(on, name, dis) { return '<button type="button" class="switch" role="switch" aria-label="' + esc(name) + '" aria-checked="' + on + '"' + (dis ? ' aria-disabled="true"' : '') + '><i></i></button>'; }
  function opt(on, name, sub) {
    return '<button type="button" class="v3-opt" role="radio" aria-checked="' + on + '"><span class="v3-opt__t"><b>' + esc(name) + '</b><span>' + esc(sub) + '</span></span><span class="v3-radio" aria-hidden="true"></span></button>';
  }
  function title(extra) { return '<h1 class="v3-h1">Thư ký' + (extra || '') + '</h1>'; }
  var autosend = S === 'autosend', free = S === 'free', inactive = S === 'inactive';

  function status() {
    var pill = free ? UI.pill('Cần gói Premium', 'soon', 'lock') : inactive ? UI.pill('Chưa kích hoạt', 'soon') : UI.pill('Đã kích hoạt', 'open');
    var sub = free ? 'Gói Miễn phí chưa dùng được chế độ thư ký.' :
      inactive ? 'Thư ký chưa nhận được tin nhắn của khách.' : 'Thư ký đang nhận tin nhắn riêng của khách giúp bạn.';
    var h = UI.sec('Kết nối') + UI.rows([UI.row({ icon: 'user', label: 'Chế độ thư ký', sub: sub, pill: pill })]);
    if (!inactive && !free) h += '<p class="v3-note">' + I.building(16) + '<span>Thư ký dựa vào danh mục cho thuê để gửi căn, giữ thông tin các căn chính xác và đầy đủ.</span></p>';
    if (inactive) {
      h += '<div class="tn-card v3-card mk-steps" style="margin-top:12px">' +
        '<div>' + UI.numTile(1, 'blue') + '<span>Mở Hồ sơ › Sửa › Automation › Chatbot.</span></div>' +
        '<div>' + UI.numTile(2, 'blue') + '<span>Dán tên bot TrueNest và cho phép bot trả lời tin nhắn.</span></div>' +
        '<div>' + UI.numTile(3, 'blue') + '<span>Quay lại đây, trạng thái tự chuyển sang Đã kích hoạt.</span></div></div>' +
        '<p class="v3-note">' + I.help(16) + '<span>Bạn có thể chỉnh các mục bên dưới trước. Chúng có tác dụng sau khi kích hoạt chế độ thư ký.</span></p>' +
        '<div class="mk-actions"><button type="button" class="tn-btn">Mở cài đặt Telegram</button><button type="button" class="tn-btn tn-btn--soft">Chép tên bot</button></div>';
    }
    return h;
  }
  function upgrade() {
    return '<div class="tn-card v3-card v3-brg"><div class="v3-brg__h">' + UI.tile('lock', 'orange', 36, 20) + '<b class="v3-brg__n">Premium</b></div>' +
      '<p class="v3-brg__p">Thư ký trả lời và hỏi nhu cầu khách giúp bạn khi bạn chưa kịp xem tin. Mở khoá bằng gói Premium.</p>' +
      '<div class="v3-brg__acts"><button type="button" class="tn-btn">Nâng cấp Premium</button></div></div>';
  }
  function groups() {
    var d = free, wait = '5 phút', hours = inactive ? 'Chưa cài' : '08:00 – 21:00';
    var h = UI.sec('Tự hỏi khách') + UI.rows([
      UI.row({ icon: 'bell', label: 'Tự hỏi khách', sub: 'Khách nhắn mà bạn chưa trả lời, thư ký hỏi giúp.', pill: sw(true, 'Tự hỏi khách', d) }),
      UI.row({ icon: 'clock', label: 'Chờ trước khi hỏi', val: wait, btn: 'data-wait' }),
      UI.row({ icon: 'calendarClock', label: 'Khung giờ hỏi ngay', val: hours, btn: 'data-hours' })
    ]) + '<p class="v3-note">' + I.clock(16) + '<span>' + (inactive ?
      'Chưa cài khung giờ: thư ký luôn chờ ' + wait + ' rồi mới hỏi.' :
      'Trong khung giờ này thư ký hỏi khách ngay. Ngoài khung giờ, thư ký chờ ' + wait + ' rồi mới hỏi.') + '</span></p>';
    h += UI.sec('Thư ký làm gì') + UI.rows([
      UI.row({ icon: 'search', label: 'Hỏi nhu cầu', sub: 'Ngân sách, số phòng, khu vực, ngày vào ở.', pill: sw(true, 'Hỏi nhu cầu', d) }),
      UI.row({ icon: 'doc', label: 'Câu chào tự soạn', sub: 'Thư ký chào khách trước khi hỏi.', pill: sw(true, 'Câu chào tự soạn', d) }),
      UI.row({ icon: 'pencil', label: 'Câu chào', val: 'Mặc định', btn: 'data-greet' }),
      UI.row({ icon: 'send', label: 'Tự gửi căn hợp', sub: 'Khách xác nhận nhu cầu xong, thư ký gửi tối đa 5 căn hợp nhất của bạn. Chỉ gửi căn đã xác nhận còn trống trong 7 ngày.', pill: sw(autosend, 'Tự gửi căn hợp', d) })
    ].concat(autosend ? [UI.row({ icon: 'building', label: 'Xác nhận căn còn trống', val: '3 căn cần xác nhận', btn: 'data-fresh' })] : []))
 + '<p class="v3-note">' + I.help(16) + '<span>Thư ký chỉ trả lời khách hỏi thuê nhà, tin khác bạn tự trả lời. Tin khách nhắn được AI đọc để nhận biết có phải hỏi thuê nhà không.</span></p>';
    h += UI.sec('Khi thư ký không trả lời được') + '<div class="tn-rows v3-grp" role="radiogroup">' +
      opt(true, 'Báo ngay từng lần', 'Mỗi lần có khách thư ký chưa trả lời được, bạn nhận một tin.') +
      opt(false, 'Tóm tắt cuối ngày', 'Một tin gom các khách chưa được trả lời trong ngày.') +
      opt(false, 'Chỉ báo lỗi', 'Chỉ báo khi thư ký gặp sự cố, không báo từng khách.') +
      opt(false, 'Tắt', 'Không báo gì.') + '</div>';
    return d ? '<div class="mk-dim" aria-disabled="true">' + h + '</div>' : h;
  }
  function page() {
    var t = free ? title(' <span class="mk-sec-prem">' + UI.pill('Premium', 'soon', 'lock') + '</span>') : title();
    return '<div class="tn-page v3-page">' + t + (free ? upgrade() : '') + status() + groups() + '</div>';
  }
  function sheet(titleTxt, body, btn) {
    return '<div class="scrim"><div class="sheet" role="dialog"><div class="sheet__head"><h2>' + esc(titleTxt) + '</h2><button type="button" class="icon-btn" aria-label="Đóng">' + I.close(18) + '</button></div>' + body +
      '<div class="v3-bottombar" style="position:static;border:0;padding:0;margin-top:4px"><button type="button" class="v3-bbtn v3-bbtn--main">' + esc(btn) + '</button></div></div></div>';
  }
  var out;
  if (S === 'loading') out = '<div class="tn-page v3-page">' + title() + UI.skeleton(3, 76) + '</div>';
  else if (S === 'error') out = '<div class="tn-page v3-page">' + title() + UI.msg('alert', 'Không tải được cài đặt thư ký', 'Kiểm tra mạng rồi thử lại.', '<button type="button" class="tn-btn" data-retry>Thử lại</button>', 'alert') + '</div>';
  else if (S === 'sheet-wait') {
    out = page() + sheet('Chờ bao nhiêu phút', '<div class="mk-chips">' + [1, 3, 5, 10, 15, 30, 60, 120].map(function (n) { return '<button type="button" aria-pressed="' + (n === 5) + '">' + n + '</button>'; }).join('') + '</div>' +
      '<div class="mk-step"><button type="button" aria-label="Giảm">−</button><b>5<small>phút</small></b><button type="button" aria-label="Tăng">+</button></div>' +
      '<p class="mk-hint">Chọn từ 1 đến 120 phút. Khách nhắn xong, thư ký chờ chừng này mà bạn chưa trả lời thì mới hỏi.</p>', 'Lưu');
  } else if (S === 'sheet-greet') {
    out = page() + sheet('Câu chào', '<div class="field"><label>Câu thư ký chào khách</label><textarea rows="4" maxlength="300">Chào anh/chị, em là {tên MG}, cảm ơn anh/chị đã nhắn em ạ.</textarea><span class="mk-hint" style="text-align:right;margin:0">62/300</span></div>' +
      '<p class="mk-hint">{tên MG} tự thay bằng tên của bạn. Tối đa 300 ký tự.</p><div class="mk-actions" style="margin:0 0 12px"><button type="button" class="tn-btn tn-btn--soft">Dùng câu mặc định</button></div>', 'Lưu');
  } else if (S === 'sheet-hours') {
    out = page() + sheet('Khung giờ hỏi ngay', '<div class="mk-time"><label>Từ<span class="mk-in is-on">08:00</span></label><label>Đến<span class="mk-in">21:00</span></label></div>' +
      '<p class="mk-hint">Trong khung giờ này thư ký hỏi khách ngay, không chờ. Ngoài khung giờ, thư ký chờ theo số phút đã chọn.</p>' +
      '<p class="mk-hint"><a class="v3-link" href="#">Bỏ khung giờ</a> (thư ký luôn chờ theo số phút đã chọn)</p>', 'Lưu');
  } else out = page();
  document.getElementById('root').innerHTML = out;
})();
