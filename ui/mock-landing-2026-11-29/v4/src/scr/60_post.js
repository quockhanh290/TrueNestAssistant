
  /* ===== /listings/:id/post (pages-post3.js): bai dang da ngon ngu. Chu bai = db.post_build that (real_text_post.py -> src/post_real.json) ===== */
  var POSTS = {"vi": "🏠 Cho thuê căn hộ 2PN — Coral Bay Suites, Sơn Trà\n💰 12.500.000đ/tháng · cọc 1 tháng\n📍 Võ Nguyên Giáp, Sơn Trà\n🛏️ 2PN · 🛁 2WC · 📐 68m²\n✨ Tiện ích: hồ bơi, gym, thang máy, ban công, máy giặt riêng\n💡 Chi phí: điện 3.500đ/kWh · nước 100.000đ/người/tháng\n💬 Inbox để biết thêm", "en": "🏠 2BR Apartment for Rent — Coral Bay Suites, Son Tra\n💰 12,500,000 VND/month · 1-month deposit\n📍 Vo Nguyen Giap, Son Tra\n🛏️ 2BR · 🛁 2BA · 📐 68m²\n✨ Amenities: Pool, Gym, Elevator, Balcony, Private washing machine\n💡 Costs: electricity 3,500 VND/kWh · water 100,000 VND/person/month\n💬 Message for details", "zh": "🏠 2 卧室 公寓 出租 — Coral Bay Suites, Son Tra\n💰 12.500.000 VND/月 · 1个月押金\n📍 Vo Nguyen Giap, Son Tra\n🛏️ 2 卧室 · 🛁 2 浴室 · 📐 68m²\n✨ 设施: 游泳池, 健身房, 电梯, 阳台, 独立洗衣机\n💡 费用: 电费 3.500 VND/kWh · 水费 100.000 VND/人/月\n💬 请留言详询"};
  function postScr(lang) {
    var L = [['vi', 'Tiếng Việt'], ['en', 'English'], ['ko', '한국어'], ['zh', '中文'], ['ru', 'Русский']], has = ['vi', 'en', 'zh'];
    var t = POSTS[lang], chars = Array.from(t).length, lines = t.split('\n').filter(function (x) { return x.trim(); }).length;
    var nm = L.filter(function (l) { return l[0] === lang; })[0][1];
    return '<div class="hd">Bài đăng</div><div class="pg pst"><div class="sub">2PN · CORAL BAY SUITES</div>' +
      '<div class="cfg"><b class="ct">Ảnh kèm bài (5)</b><div class="strip">' + ['scr-ph2', 'photo', 'photo', 'photo'].map(function (p, i) {
        return '<span class="pt">' + PHX(p) + (i === 0 ? '<b class="cv">Ảnh bìa</b>' : '') + '</span>'; }).join('') + '</div></div>' +
      '<div class="cfg"><b class="ct">Đăng ở đâu</b><div class="lb">Kênh</div><div class="chs"><i class="on">Facebook</i><i>Zalo</i><i>Nhóm Telegram</i></div>' +
      '<div class="lb">Ngôn ngữ</div><div class="seg">' + L.map(function (l) {
        return '<i' + (l[0] === lang ? ' class="on"' : (has.indexOf(l[0]) < 0 ? ' class="em"' : '')) + '>' + l[1] + (has.indexOf(l[0]) < 0 ? '<small>chưa có</small>' : '') + '</i>'; }).join('') + '</div></div>' +
      '<div class="prev"><div class="ph"><span>XEM TRƯỚC</span><span>Facebook · ' + I('edit', 13) + 'Sửa bài</span></div><div class="txt">' + t.replace(/&/g, '&amp;').replace(/</g, '&lt;') + '</div>' +
      '<div class="mt"><span>Ký tự <b>' + chars + '</b></span><span>Dòng <b>' + lines + '</b></span><span>Ngôn ngữ <b>3/5</b></span></div></div></div>' +
      '<div class="abar"><i class="soft">Chia sẻ</i><i>Sao chép bài đăng</i></div>';
  }
  LSCR['post-vi'] = function () { return postScr('vi'); };
  LSCR['post-en'] = function () { return postScr('en'); };
  LSCR['post-zh'] = function () { return postScr('zh'); };
