/* MẪU PILOTBUG 06/12 — tuyến mẫu nối vào app v3 thật lúc chụp (shoot.py chèn tệp này). CHƯA phải code thật:
 * dữ liệu bịa sẵn, không gọi API. Câu chữ = bảng cau-chu.md (đổi một chỗ thì đổi cả hai).
 * ?m=loading|net|401|empty|off|err|blank chọn trạng thái. */
(function () {
  'use strict';
  var App = window.TrueNestApp, UI = window.TrueNestUI, U3 = window.TrueNestUI3, esc = UI.esc, I = UI.ICON;
  function mode(ctx) { return (ctx.query && (ctx.query.m || (ctx.query.get && ctx.query.get('m')))) || ''; }
  function fake(ctx, data) {
    var m = mode(ctx);
    return function () {
      if (m === 'loading') return new Promise(function () {});
      if (m === 'net') return Promise.reject({ status: 0, code: 'network' });
      if (m === '401') return Promise.reject({ status: 401 });
      return Promise.resolve(data);
    };
  }
  function shell(inner) { return '<div class="tn-page v3-page pb">' + inner + '</div>'; }
  var SK = UI.skWrap ? UI.skWrap('<div class="pb-hero">' + UI.sb('40%', 30) + UI.sb('100%', 8, 'margin-top:12px') + UI.sb('80%', 12, 'margin-top:10px') + '</div><div class="tn-rows" style="margin-top:20px">' +
    [0, 1, 2, 3, 4].map(function (i) { return '<div class="tn-row tn-row--icon">' + UI.sb('24px', 24, 'flex:none;border-radius:6px') + '<span style="flex:1;margin-left:12px">' + UI.sb((60 + i * 7 % 25) + '%', 14) + UI.sb('80%', 10, 'margin-top:6px') + '</span></div>'; }).join('') + '</div>') : '';

  /* ------------------------------------------------------------ 1. Việc cần thử */
  var TASKS = [
    ['T1', 'building', 'Chuyển tiếp bài đăng vào bot', 'Chuyển tiếp một bài cho thuê từ Zalo hoặc Telegram vào chat bot.', 'Mở bot', null, 'căn'],
    ['T2', 'check', 'Xác nhận hoặc sửa thẻ căn', 'Bấm «Đúng rồi» dưới thẻ căn bot gửi, hoặc sửa một mục của căn.', 'Xem căn', '/listings', 'lần'],
    ['T3', 'userPlus', 'Nhập một khách đang tìm căn', 'Thêm khách và nhu cầu: khu vực, giá, số phòng ngủ.', 'Thêm khách', '/clients/new', 'khách'],
    ['T4', 'share', 'Gửi link căn cho khách', 'Chọn căn rồi bấm Chia sẻ để tạo link gửi khách.', 'Chọn căn', '/listings', 'link'],
    ['T5', 'calendarPlus', 'Đặt một lịch xem', 'Ghi lịch xem cho khách, hoặc để khách tự đặt từ link.', 'Đặt lịch', '/viewings/new', 'lịch'],
    ['T6', 'nodes', 'Đăng tìm căn với môi giới khác', 'Gửi nhu cầu của khách để môi giới khác có căn phù hợp báo lại.', 'Đăng tìm', '/xbroker', 'lần'],
    ['T7', 'link', 'Liên kết Zalo hoặc WhatsApp', 'Liên kết để chuyển tiếp bài từ Zalo hoặc WhatsApp về bot.', 'Liên kết', '/settings/bridges', 'kênh'],
    ['T9', 'globe', 'Mở trang môi giới cá nhân', 'Trang gom các căn đang cho thuê của bạn, gửi một link cho khách.', 'Mở trang', '/settings/kho', 'trang'],
    ['T10', 'clipboard', 'Ghi kết quả buổi xem hoặc giao dịch', 'Sau buổi xem, ghi khách thích căn nào, hoặc ghi giao dịch đã chốt.', 'Ghi kết quả', '/viewings', 'lần'],
    ['T11', 'users', 'Thêm bot vào nhóm Telegram của bạn', 'Bot đọc bài bạn đăng trong nhóm và tự lưu căn.', 'Thêm bot', null, 'lần'],
    ['T12', 'refresh', 'Gửi lại một căn cũ để cập nhật', 'Chuyển tiếp lại bài của căn đã có (ví dụ đổi giá), bot sẽ hỏi có cập nhật không.', 'Mở bot', null, 'lần'],
    ['T13', 'target', 'Nhận tin căn phù hợp với khách', 'Bot tự báo khi có căn mới phù hợp với khách bạn đã nhập.', 'Xem khách', '/clients', 'tin'],
    ['T14', 'bell', 'Nhận bản tin sáng và nhắc lịch xem', 'Bot gửi bản tin mỗi sáng và nhắc trước giờ xem.', 'Bật nhắc', '/profile/notifications', 'tin'],
    ['T15', 'sliders', 'Cài mặc định khi đăng căn', 'Đặt sẵn cọc, thuê tối thiểu, thú cưng để bot khỏi hỏi lại.', 'Cài đặt', '/settings/defaults', 'mục']
  ];
  var DONE = { T1: [3, '04/12'], T2: [5, '04/12'], T3: [2, '05/12'], T4: [1, '05/12'], T14: [4, '05/12'] };
  function taskRow(t, d) {
    var go = t[5] ? ' href="' + U3.href(t[5]) + '" data-go="' + esc(t[5]) + '"' : ' href="#" data-open-bot=""';
    var tag = 'a';
    var right = d ? UI.pill('Đã làm', 'open') + '<span class="tn-row__val">' + d[0] + ' ' + esc(t[6]) + '</span>' : '<span class="pb-go">' + esc(t[4]) + '</span>';
    var sub = d ? 'Lần đầu ' + d[1] : t[3];
    return '<' + tag + ' class="tn-row tn-row--icon"' + go + '><span class="tn-row__icon" aria-hidden="true">' + I[t[1]](23) + '</span>' +
      '<span class="tn-row__lb">' + esc(t[2]) + '<span class="tn-row__sub">' + esc(sub) + '</span></span>' + right +
      '<span class="tn-row__chev">' + I.chevron(16) + '</span></' + tag + '>';
  }
  function trialHtml(done) {
    var n = TASKS.filter(function (t) { return done[t[0]]; }).length, all = TASKS.length;
    var todo = TASKS.filter(function (t) { return !done[t[0]]; }), did = TASKS.filter(function (t) { return done[t[0]]; });
    var hero = '<div class="pb-hero"><div class="pb-hero__n"><b>' + n + '/' + all + '</b><span>việc đã làm</span></div>' +
      '<div class="pb-bar"><i style="width:' + Math.round(n * 100 / all) + '%"></i></div>' +
      '<p>' + esc(n === all ? 'Bạn đã thử đủ ' + all + ' việc. Cảm ơn bạn!' : 'Máy tự tích khi bạn làm xong, không cần đánh dấu. Cập nhật lúc 09:40.') + '</p></div>';
    return hero +
      (todo.length ? UI.sec('Chưa làm · ' + todo.length) + '<div class="tn-rows">' + todo.map(function (t) { return taskRow(t, null); }).join('') + '</div>' : '') +
      (did.length ? UI.sec('Đã làm · ' + did.length) + '<div class="tn-rows">' + did.map(function (t) { return taskRow(t, done[t[0]]); }).join('') + '</div>' : '') +
      UI.sec('Không tự tích') + UI.rows([U3.row({ icon: 'messageCircle', label: 'Trả lời 3 câu hỏi cuối tuần', sub: 'TrueNest nhắn hỏi bạn vào cuối tuần. Việc này không tự tích.' })]) +
      '<p class="pb-foot">Đã làm mà chưa được tích? <a href="' + U3.href('/report/new?cat=app') + '" data-go="/report/new?cat=app">Báo lỗi ›</a></p>';
  }
  App.route('/trial', 'Việc cần thử', function (ctx) {
    var m = mode(ctx);
    if (m === 'off') {
      ctx.el.innerHTML = shell(UI.msg('check', 'Đợt dùng thử đã kết thúc', 'Cảm ơn bạn đã thử TrueNest. Mọi tính năng vẫn dùng bình thường.',
        '<a class="tn-btn tn-btn--soft" href="' + U3.href('/') + '" data-go="/">Về trang chính</a>'));
      return { buttons: function () { return {}; } };
    }
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Việc cần thử</h1><div data-r></div>');
    var all = {}; TASKS.forEach(function (t, i) { all[t[0]] = [1 + i % 4, '0' + (3 + i % 3) + '/12']; });
    UI.load(ctx.el.querySelector('[data-r]'), fake(ctx, m === 'all' ? all : DONE), trialHtml, { what: 'việc cần thử', skeleton: SK });
    return { buttons: function () { return {}; } };
  });

  /* ------------------------------------------------------------ 2. Báo lỗi (môi giới) */
  var CATS = [
    ['bot_read', 'scanText', 'Bot đọc tin sai', 'Sai giá, địa chỉ, số phòng, tiện ích…'],
    ['photo', 'image', 'Ảnh', 'Mất ảnh, ghép nhầm căn, ảnh lỗi'],
    ['match', 'target', 'Khớp khách sai', 'Báo căn không phù hợp với khách, hoặc bỏ sót căn phù hợp'],
    ['viewing', 'calendarClock', 'Lịch xem và nhắc', 'Sai giờ, nhắc sai, không nhắc'],
    ['app', 'smartphone', 'Mini app hiển thị sai', 'Sai số, sai chữ, màn trống, nút bấm không được'],
    ['silent', 'messageCircle', 'Bot không trả lời', 'Gửi tin mà bot im lặng hoặc trả lời rất chậm'],
    ['bridge', 'link', 'Cầu Zalo / WhatsApp', 'Bài từ Zalo hoặc WhatsApp không về bot'],
    ['pay', 'wallet', 'Thanh toán và gói', 'Phí, hoá đơn, gói Premium'],
    ['other', 'help', 'Khác', 'Lỗi không thuộc các mục trên']
  ];
  function cat(k) { for (var i = 0; i < CATS.length; i++) if (CATS[i][0] === k) return CATS[i]; return CATS[8]; }
  App.route('/report', 'Báo lỗi', function (ctx) {
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Báo lỗi</h1><p class="pb-lead">Chọn loại lỗi. Bước sau ghi chuyện xảy ra và thêm ảnh chụp nếu có.</p>' +
      UI.rows(CATS.map(function (c) { return U3.row({ to: '/report/new?cat=' + c[0], icon: c[1], label: c[2], sub: c[3] }); })) +
      UI.sec('Đã báo') + UI.rows([U3.row({ to: '/report/mine', icon: 'clock', label: 'Lỗi bạn đã báo', val: '2' })]));
    return { buttons: function () { return {}; } };
  });
  var SAMPLE = 'Gửi bài căn 2PN đường Lê Quang Đạo, bot đọc giá 8 triệu thành 80 triệu.';
  App.route('/report/new', 'Báo lỗi', function (ctx) {
    var m = mode(ctx), q = ctx.query || {}, c = cat(q.cat || (q.get && q.get('cat')) || 'bot_read');
    var text = m === 'blank' ? '' : SAMPLE;
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Báo lỗi</h1><div class="tn-fg">' +
      '<div class="tn-fr"><div class="tn-fr__lb"><span>Loại lỗi</span></div><div class="pb-chosen"><span class="tn-row__icon">' + I[c[1]](22) + '</span><b>' + esc(c[2]) + '</b><button type="button">Đổi</button></div></div>' +
      '<div class="tn-fr"><label class="tn-fr__lb" for="pb-t"><span>Chuyện gì xảy ra?</span></label><textarea id="pb-t" rows="4" maxlength="2000" placeholder="Ví dụ: gửi bài căn 2PN Hải Châu, bot đọc giá 8 triệu thành 80 triệu">' + esc(text) + '</textarea>' +
      '<p class="tn-fr__hint">Ghi bạn đang làm gì và chỗ nào sai.</p></div>' +
      '<div class="tn-fr"><div class="tn-fr__lb"><span>Ảnh chụp màn hình (không bắt buộc, tối đa 3)</span></div><div class="pb-photos">' +
      (m === 'blank' ? '' : '<span class="pb-ph">' + I.image(26) + '<span class="pb-ph__x">' + I.close(12) + '</span></span>') +
      '<button type="button" class="pb-ph pb-ph--add">' + I.camera(22) + '<span>Thêm ảnh</span></button></div></div></div>' +
      '<div class="pb-auto"><h3>Gửi kèm tự động</h3><ul>' +
      '<li><b>Mã môi giới</b><span>790881</span></li><li><b>Màn đang mở</b><span>Chi tiết căn 2PN Lê Quang Đạo</span></li>' +
      '<li><b>Tin bot gần nhất</b><span>09:12 «Đã lưu căn. Bấm «Đúng rồi»…»</span></li><li><b>Thao tác gần nhất</b><span>5 thao tác trong 30 phút qua</span></li>' +
      '<li><b>Phiên bản</b><span>a1b2c3d</span></li></ul></div>' +
      (m === 'err' ? '<div class="pb-err" role="alert">' + I.alert(18) + '<span>Chưa gửi được báo lỗi vì mất kết nối. Nội dung vẫn giữ nguyên, bạn bấm Gửi lại.</span></div>' : ''));
    return { buttons: function () {
      if (m === 'blank') return { main: { text: 'Gửi báo lỗi', disabled: true, onClick: function () {} } };
      return { main: { text: m === 'err' ? 'Gửi lại' : 'Gửi báo lỗi', onClick: function () {} } };
    } };
  });
  App.route('/report/sent', 'Báo lỗi', function (ctx) {
    ctx.el.innerHTML = shell(UI.msg('check', 'Đã gửi báo lỗi #12', 'TrueNest sẽ xem và nhắn lại qua bot khi sửa xong.',
      '<a class="tn-btn tn-btn--soft" href="' + U3.href('/report/mine') + '" data-go="/report/mine">Xem lỗi đã báo</a>'));
    return { buttons: function () { return {}; } };
  });
  var ST = { new: ['Mới', 'rented'], doing: ['Đang xử lý', 'soon'], fixed: ['Đã sửa', 'open'], notbug: ['Không phải lỗi', 'rented'] };
  var MINE = [
    { id: 12, cat: 'bot_read', text: SAMPLE, at: '09:40 hôm nay', st: 'new' },
    { id: 9, cat: 'photo', text: 'Gửi 6 ảnh mà thẻ căn chỉ có 4 ảnh.', at: '04/12', st: 'fixed', reply: 'Đã sửa ngày 05/12. Bot giờ nhận đủ album tới 10 ảnh.' }
  ];
  function mineRow(r) {
    var c = cat(r.cat);
    return U3.row({ to: '/report/mine/' + r.id, icon: c[1], label: '#' + r.id + ' · ' + c[2], sub: r.at + ' · ' + r.text, pill: UI.pill(ST[r.st][0], ST[r.st][1]) });
  }
  App.route('/report/mine', 'Lỗi đã báo', function (ctx) {
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Lỗi đã báo</h1><div data-r></div>');
    UI.load(ctx.el.querySelector('[data-r]'), fake(ctx, mode(ctx) === 'empty' ? [] : MINE), function (list) {
      if (!list.length) return UI.emptyState('check', 'Bạn chưa báo lỗi nào', 'Gặp lỗi thì gõ /baoloi trong chat bot, hoặc bấm Báo lỗi ở Trợ giúp.');
      return UI.rows(list.map(mineRow));
    }, { what: 'lỗi đã báo' });
    return { buttons: function () { return {}; } };
  });
  App.route('/report/mine/:id', 'Báo lỗi #9', function (ctx) {
    var r = MINE[1], c = cat(r.cat);
    ctx.el.innerHTML = shell('<div class="pb-body"><div class="pb-body__cat"><b>' + esc(c[2]) + '</b>' + UI.pill(ST[r.st][0], ST[r.st][1]) + '</div><p>' + esc(r.text) + '</p><small>Gửi lúc 15:20 ngày 04/12 · từ chat bot</small></div>' +
      '<div class="pb-reply"><b>TrueNest trả lời</b>' + esc(r.reply) + '</div>' +
      '<p class="pb-foot">Vẫn còn lỗi? <a href="' + U3.href('/report/new?cat=photo') + '" data-go="/report/new?cat=photo">Báo lại ›</a></p>');
    return { buttons: function () { return {}; } };
  });

  /* ------------------------------------------------------------ 3. Quản trị */
  var BUGS = [
    { id: 12, who: 'Phạm Văn Bình', cat: 'bot_read', text: SAMPLE, at: '09:40', st: 'new' },
    { id: 11, who: 'Lê Minh Hùng', cat: 'silent', text: 'Gửi 3 tin liền mà bot không trả lời gì, 5 phút sau mới trả lời.', at: '08:15', st: 'new' },
    { id: 10, who: 'Nguyễn Thị Lan', cat: 'app', text: 'Màn Dashboard ghi 0 căn trong khi tôi có 12 căn.', at: 'Hôm qua', st: 'doing' },
    { id: 9, who: 'Trần Thu', cat: 'photo', text: 'Gửi 6 ảnh mà thẻ căn chỉ có 4 ảnh.', at: '04/12', st: 'fixed' }
  ];
  App.route('/admin/bugs', 'Báo lỗi môi giới', function (ctx) {
    var empty = mode(ctx) === 'empty';
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Báo lỗi môi giới</h1><div class="pb-chips">' +
      [['Mới', 2, 1], ['Đang xử lý', 1], ['Đã sửa', 1], ['Không phải lỗi', 0], ['Tất cả', 4]].map(function (x) {
        return '<button type="button" class="tn-chip' + (x[2] ? ' is-on' : '') + '">' + esc(x[0]) + ' · ' + (empty ? 0 : x[1]) + '</button>'; }).join('') + '</div><div data-r></div>');
    UI.load(ctx.el.querySelector('[data-r]'), fake(ctx, empty ? [] : BUGS.slice(0, 2)), function (list) {
      if (!list.length) return UI.emptyState('check', 'Không có báo lỗi mới', 'Môi giới gửi báo lỗi bằng /baoloi hoặc từ mini app; bot ops nhắn bạn ngay khi có.');
      return UI.rows(list.map(function (b) {
        return U3.row({ to: '/admin/bugs/' + b.id, avatar: b.who, label: '#' + b.id + ' · ' + cat(b.cat)[2], sub: b.who + ' · ' + b.text, val: b.at, pill: UI.pill(ST[b.st][0], ST[b.st][1]) });
      }));
    }, { what: 'báo lỗi' });
    return { buttons: function () { return {}; } };
  });
  App.route('/admin/bugs/:id', 'Báo lỗi #12', function (ctx) {
    var b = BUGS[0];
    ctx.el.innerHTML = shell('<div class="pb-head">' + UI.avatar(b.who, 48) + '<span><b>' + esc(b.who) + '</b><span>Mã 790881 · gửi 09:40 hôm nay từ mini app</span></span></div>' +
      '<div class="pb-body"><div class="pb-body__cat"><b>' + esc(cat(b.cat)[2]) + '</b>' + UI.pill('Mới', 'rented') + '</div><p>' + esc(b.text) + '</p>' +
      '<div class="pb-photos"><span class="pb-ph">' + I.image(26) + '</span></div></div>' +
      '<div class="pb-auto"><h3>Máy tự kèm</h3><ul>' +
      '<li><b>Màn đang mở</b><span>/listings/481 · Chi tiết căn</span></li><li><b>Tin bot gần nhất</b><span>09:12 «Đã lưu căn. Bấm «Đúng rồi» nếu thông tin đúng.»</span></li>' +
      '<li><b>Phiên bản</b><span>a1b2c3d · staging</span></li></ul></div>' +
      '<div class="pb-auto pb-acts"><h3>Thao tác gần nhất</h3><ul>' +
      [['09:38', 'mở /listings/481'], ['09:12', 'listing_saved #481'], ['09:11', 'ai_read ok 2,1 s'], ['09:11', 'forward_in telegram'], ['08:57', 'mở /']].map(function (a) {
        return '<li><b>' + a[0] + '</b><span>' + esc(a[1]) + '</span></li>'; }).join('') + '</ul></div>' +
      UI.sec('Trạng thái') + '<div class="pb-status">' + ['Mới', 'Đang xử lý', 'Đã sửa', 'Không phải lỗi'].map(function (s, i) {
        return '<button type="button" class="' + (i === 2 ? 'is-on' : '') + '" aria-pressed="' + (i === 2) + '">' + s + '</button>'; }).join('') + '</div>' +
      '<div class="tn-fg" style="margin-top:12px"><div class="tn-fr"><label class="tn-fr__lb" for="pb-n"><span>Ghi chú gửi môi giới (không bắt buộc)</span></label><textarea id="pb-n" rows="2" placeholder="Ví dụ: đã sửa cách đọc giá có chữ «tr»"></textarea></div></div>' +
      '<p class="pb-hint">Lưu «Đã sửa» hoặc «Không phải lỗi» thì bot nhắn môi giới, kèm ghi chú nếu có.</p>');
    return { buttons: function () { return { main: { text: 'Lưu trạng thái', onClick: function () {} } }; } };
  });
})();
