/* Mau Can xem - cau Zalo (25/11/2026). Mo: index.html?screen=list|merge|sheet|done|nosug|loading|empty|error|expired|chat|chat2|chat3|chat4|chat5&scheme=light|dark */
(function () {
  var Q = new URLSearchParams(location.search);
  var screen = Q.get('screen') || 'list', scheme = Q.get('scheme') || 'light';
  document.documentElement.setAttribute('data-scheme', scheme);
  var IMG = '../mock-renter-2026-11-08/_base/img/';
  var P = ['l2-1', 'l2-2', 'l1-1', 'l3-1', 'l4-1', 'l7-1', 'l8-1', 'l3-2'].map(function (n) { return IMG + n + '.jpg'; });
  var S = {
    back: '<path d="M15 5l-7 7 7 7"/>', more: '<circle cx="5" cy="12" r="1.2"/><circle cx="12" cy="12" r="1.2"/><circle cx="19" cy="12" r="1.2"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>', img: '<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="1.6"/><path d="M4 18l5-5 4 4 3-3 4 4"/>',
    text: '<path d="M5 7h14M5 12h14M5 17h9"/>', chev: '<path d="M9 6l6 6-6 6"/>', down: '<path d="M6 9l6 6 6-6"/>', check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    warn: '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17.5v.2"/>', chat: '<path d="M5 6h14a2 2 0 012 2v7a2 2 0 01-2 2h-7l-4 3v-3H5a2 2 0 01-2-2V8a2 2 0 012-2z"/>',
    spark: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>', plus: '<path d="M12 5v14M5 12h14"/>', home: '<path d="M4 11l8-7 8 7v8a1 1 0 01-1 1h-4v-6H9v6H5a1 1 0 01-1-1z"/>',
    wifi: '<path d="M3 9a14 14 0 0118 0M6 12.5a9.5 9.5 0 0112 0M9 16a5 5 0 016 0"/><path d="M4 4l16 16"/>', lock: '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>',
    inbox: '<path d="M4 13l2-8h12l2 8v5a1 1 0 01-1 1H5a1 1 0 01-1-1z"/><path d="M4 13h5l1 2h4l1-2h5"/>', hand: '<path d="M9 11V5.5a1.5 1.5 0 013 0V11m0-1.5a1.5 1.5 0 013 0V12m0-1a1.5 1.5 0 013 0v4a6 6 0 01-6 6h-1a6 6 0 01-5-3l-2-3.5a1.5 1.5 0 012.5-1.5L9 15"/>',
    send: '<path d="M4 12l16-8-6 16-3-7z"/>', file: '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/>', cam: '<path d="M4 8h3l2-2h6l2 2h3v11H4z"/><circle cx="12" cy="13" r="3.2"/>'
  };
  function ic(n, c) { return '<svg class="i ' + (c || '') + '" viewBox="0 0 24 24" aria-hidden="true">' + S[n] + '</svg>'; }
  function tg(title, back) {
    return '<div class="tg"><span class="bk">' + (back === false ? '' : ic('back') + 'Quay lại') + '</span><span class="ti">' + title + '</span><span class="mo">' + ic('more') + '</span></div>';
  }
  function src() { return '<span class="src">' + ic('chat') + 'Zalo</span>'; }
  function th(i, n) { return '<div class="th"><img src="' + P[i] + '" alt="">' + (n ? '<span class="bdg">' + ic('img') + n + '</span>' : '') + '</div>'; }
  function tt(label) { return '<div class="th tt">' + ic('text') + label + '</div>'; }
  function row(o) {
    return '<div class="row">' + o.th + '<div class="tx"><div class="l1">' + o.t + '</div><div class="l2">' + (o.s || '') + '</div><div class="l3">' + (o.m || '') + '</div>' + (o.g ? '<div class="l4">' + o.g + '</div>' : '') + '</div>' +
      '<div class="rc"><span class="tm">' + o.tm + '</span>' + (o.rs ? '<small>' + o.rs + '</small>' : '') + '</div></div>';
  }
  function sec(name, n, rows) { return '<div class="sech"><h2>' + name + '</h2><span>' + n + '</span></div><div class="group">' + rows.join('') + '</div>'; }
  var gap44 = ic('clock', 'xs') + 'Sau bài 2PN 44 giây';

  var R1 = row({ th: th(0, 8), t: '8 ảnh chưa rõ bài', s: '<span class="ok">' + ic('spark') + 'Bot gợi ý sẵn</span>', m: src() + 'còn 5 ngày', g: gap44, tm: '07:32' });
  var R2 = row({ th: th(3, 3), t: '3 ảnh chưa rõ bài', s: '<span class="flag">' + ic('warn') + 'Chưa có gợi ý</span>', m: src() + 'còn 5 ngày', tm: '09:05' });
  var H1 = row({ th: tt('Chữ'), t: 'Căn hộ 2PN An Thượng 2', s: 'chưa có ảnh · 14 triệu', m: src() + 'còn 5 ngày', tm: '07:31' });
  var H2 = row({ th: tt('Chữ'), t: 'Studio gần biển Mỹ Khê', s: 'chưa có ảnh · 8 triệu', m: src() + 'còn 5 ngày', tm: '07:09' });
  var H3 = row({ th: th(5, 2), t: 'Nhà 3PN Sơn Trà', s: '2 ảnh · chờ thêm ảnh', m: 'Telegram · còn 3 ngày', tm: 'Hôm qua' });
  var D1 = row({ th: th(4, 4), t: 'Căn hộ 1PN Hải Châu', s: '<span class="flag">' + ic('warn') + 'Thiếu 2 mục</span>', m: 'giá, cọc', tm: 'Hôm qua', rs: '' });
  var DN = row({ th: th(0, 8), t: 'Căn hộ 2PN An Thượng 2', s: '<span class="flag">' + ic('warn') + 'Thiếu 1 mục</span>', m: 'cọc', tm: '07:33', rs: '' });

  function listBody(withDone) {
    var h = '';
    if (withDone) {
      h += '<div class="done"><div class="dh"><span class="ck">' + ic('check') + '</span><div><b>Đã ghép 8 ảnh vào Căn hộ 2PN An Thượng 2</b><p>Căn nháp đã có 8 ảnh, còn thiếu 1 mục (cọc).</p></div></div><button class="btn sm" style="width:100%;margin-top:12px">Mở căn nháp</button></div>';
      h += '<h1 class="pg">Cần xem</h1><div class="pgsub">4 mục đang chờ, 3 từ Zalo.</div>';
      h += sec('Ảnh chờ chọn bài', 1, [R2]) + sec('Bài chờ ảnh', 3, [H1.replace('chưa có ảnh · 14 triệu', 'chưa có ảnh · 14 triệu'), H2, H3]);
      return h.replace(H1 + H2 + H3, H2 + H3).replace('<span>3</span>', '<span>2</span>') + '';
    }
    h += '<h1 class="pg">Cần xem</h1><div class="pgsub">6 mục đang chờ, 4 từ Zalo.</div>';
    h += sec('Ảnh chờ chọn bài', 2, [R1, R2]) + sec('Bài chờ ảnh', 3, [H1, H2, H3]) + sec('Căn nháp', 1, [D1]);
    return h + '<div style="height:24px"></div>';
  }
  function pageList(withDone) { return tg('TrueNest') + '<div class="scroll">' + listBody(withDone) + '</div>'; }
  function pageListDone() {
    var h = '<div class="done"><div class="dh"><span class="ck">' + ic('check') + '</span><div><b>Đã ghép 8 ảnh vào Căn hộ 2PN An Thượng 2</b><p>Căn nháp đã có 8 ảnh, còn thiếu 1 mục (cọc).</p></div></div><button class="btn sm" style="width:100%;margin-top:12px">Mở căn nháp</button></div>';
    h += '<h1 class="pg">Cần xem</h1><div class="pgsub">5 mục đang chờ, 3 từ Zalo.</div>';
    h += sec('Ảnh chờ chọn bài', 1, [R2]) + sec('Bài chờ ảnh', 2, [H2, H3]) + sec('Căn nháp', 2, [DN, D1]);
    return tg('TrueNest') + '<div class="scroll">' + h + '</div>';
  }

  /* ---- man ghep ---- */
  function strip() {
    var s = '<div class="strip">';
    for (var i = 0; i < 5; i++) s += '<div class="p"><img src="' + P[i] + '" alt=""></div>';
    return s + '<div class="p more">+3</div></div>';
  }
  function ev(t, cls, inner) { return '<div class="ev ' + (cls || '') + '"><span class="t">' + t + '</span><span class="dot"><i></i></span><div class="blk">' + inner + '</div></div>'; }
  function chip(c, label, chevr) { return '<span class="bai ' + c + '">' + label + (chevr === false ? '' : ic('down')) + '</span>'; }
  function head(title, sub) { return tg('Ghép ảnh') + '<h1 class="pg" style="font-size:22px">' + title + '</h1><div class="pgsub">' + sub + '</div>'; }
  function mergeBody() {
    var h = head('8 ảnh này vào bài nào?', '8 ảnh nhận 07:32 từ Zalo. Bot chọn sẵn theo giờ nhận; anh/chị chỉ cần xác nhận hoặc chạm khối để đổi.');
    h += '<div class="tl">';
    h += ev('07:09', '', '<div class="bh"><span class="k">' + ic('text') + 'Chữ · Zalo</span>' + chip('b1', 'Bài 1 · Mỹ Khê') + '</div><div class="snip">Studio gần biển Mỹ Khê, 35m², full nội thất, ban công, 8tr/tháng, trống từ 1/12.</div>');
    h += '<div class="gp"><span>cách 23 phút</span></div>';
    h += ev('07:31', '', '<div class="bh"><span class="k">' + ic('text') + 'Chữ · Zalo</span>' + chip('b2', 'Bài 2 · An Thượng 2') + '</div><div class="snip">Căn hộ 2PN An Thượng 2, 65m², 2WC, full nội thất, hồ bơi, 14tr/tháng, cọc 1 tháng.</div>');
    h += '<div class="gp"><span class="good">44 giây</span></div>';
    h += ev('07:32', 'hot', '<div class="bh"><span class="k">' + ic('img') + '8 ảnh · Zalo</span>' + chip('b2', 'Bài 2 · An Thượng 2') + '</div>' + strip() +
      '<div class="why">' + ic('spark') + '<span>Gợi ý chọn sẵn: nhận cách bài 2PN <span class="gap">44 giây</span>, gần nhất trong 10 phút.</span></div>');
    h += '</div><div class="hint">' + ic('hand', 's') + 'Chạm một khối để đổi sang bài khác.</div>';
    return h;
  }
  function bar(sum, label, off) {
    return '<div class="bar">' + (sum ? '<div class="sum">' + sum + '</div>' : '') + '<button class="btn' + (off ? ' off' : '') + '">' + label + '</button></div>';
  }
  var SUM1 = '<b>8 ảnh</b>' + ic('chev', 'xs') + chip('b2', 'Bài 2 · Căn hộ 2PN An Thượng 2', false);
  function pageMerge() { return mergeBody() + bar(SUM1, 'Ghép vào bài'); }

  function opt(on, o1, o2, tag, extra) {
    return '<div class="opt' + (on ? ' on' : '') + '"><span class="rad">' + (on ? ic('check') : '') + '</span><div class="ox"><div class="o1">' + o1 + '</div><div class="o2">' + o2 + '</div></div>' + (tag ? '<span class="sug">' + tag + '</span>' : '') + '</div>';
  }
  function pageSheet() {
    var sh = '<div class="sheet"><div class="gr"></div><h3>Chọn bài cho 8 ảnh</h3><div class="sd">Bot gợi ý Bài 2 vì nhận sát nhất; chọn bài khác nếu không đúng.</div><div class="opts">' +
      opt(false, 'Bài 2 · Căn hộ 2PN An Thượng 2', 'chữ nhận 07:31 · cách ảnh 44 giây', 'Gợi ý') +
      opt(true, 'Bài 1 · Studio gần biển Mỹ Khê', 'chữ nhận 07:09 · cách ảnh 23 phút') +
      opt(false, 'Căn đã lưu · 1PN Hải Châu', 'lưu hôm qua · thêm ảnh vào căn này') +
      opt(false, 'Bài mới chỉ có ảnh', 'giữ ảnh, chờ chữ mô tả sau') +
      '</div><div class="btnw"><button class="btn">Chọn bài này</button></div></div>';
    return mergeBody().replace(SUM1, SUM1) + bar(SUM1, 'Ghép vào bài') + '<div class="dim"></div>' + sh;
  }

  function pageNoSug() {
    var h = head('3 ảnh này vào bài nào?', '3 ảnh nhận 09:05 từ Zalo.');
    h += '<div class="note">' + ic('warn') + '<div><b>Bot chưa gợi ý</b><p>Bài chữ gần nhất nhận lúc 07:31, cách 1 giờ 34 phút (quá 10 phút) nên em không đoán. Anh/chị chọn bài giúp em.</p></div></div>';
    h += '<div class="ph"><div class="bh" style="margin-bottom:8px"><span class="k">' + ic('img') + '3 ảnh · Zalo · 09:05</span>' + chip('none', 'Chưa chọn bài', false) + '</div><div class="strip">' +
      [3, 4, 5].map(function (i) { return '<div class="p"><img src="' + P[i] + '" alt=""></div>'; }).join('') + '</div></div>';
    h += '<div class="sech"><h2>Chọn bài</h2><span>4 lựa chọn</span></div><div class="opts">' +
      opt(false, 'Bài 2 · Căn hộ 2PN An Thượng 2', 'chữ nhận 07:31 · cách 1 giờ 34 phút') +
      opt(false, 'Bài 1 · Studio gần biển Mỹ Khê', 'chữ nhận 07:09 · cách 1 giờ 56 phút') +
      opt(false, 'Căn đã lưu · 1PN Hải Châu', 'lưu hôm qua · thêm ảnh vào căn này') +
      opt(false, 'Bài mới chỉ có ảnh', 'giữ ảnh, chờ chữ mô tả sau') + '</div>';
    return h + bar('Chọn một bài để bật nút', 'Ghép vào bài', true);
  }

  /* ---- trang thai ---- */
  function skRow() { return '<div class="row sk"><div class="th"></div><div class="tx" style="padding-top:4px"><div class="sb" style="width:70%"></div><div class="sb" style="width:50%"></div><div class="sb" style="width:60%"></div></div></div>'; }
  function pageLoading() { return tg('TrueNest') + '<div class="scroll sk"><h1 class="pg">Cần xem</h1><div class="pgsub">Đang tải…</div><div class="sh"></div><div class="group">' + skRow() + skRow() + '</div><div class="sh"></div><div class="group">' + skRow() + skRow() + '</div></div>'; }
  function st(icon, h, p, btn) { return tg('TrueNest') + '<div class="scroll"><h1 class="pg">Cần xem</h1><div class="state"><span class="ic">' + ic(icon) + '</span><h2>' + h + '</h2><p>' + p + '</p>' + (btn ? '<button class="btn">' + btn + '</button>' : '') + '</div></div>'; }

  /* ---- chat Zalo gia ---- */
  function pgrid() {
    var s = '<div class="pgrid">';
    for (var i = 0; i < 7; i++) s += '<div class="p"><img src="' + P[i] + '" alt=""></div>';
    return s + '<div class="p more">+1</div></div>';
  }
  function chatHead() { return '<div class="ch"><span class="bk">' + ic('back') + '</span><span class="av">TN</span><div><div class="nm">Trợ lý TrueNest</div><div class="st">đang hoạt động</div></div></div>'; }
  function chatFoot() { return '<div class="cin">' + ic('plus') + '<span class="fld">Nhắn tin</span></div>'; }
  var Q1 = '<div class="qt"><b>Anh/chị</b>[8 ảnh]</div>';
  var QS = '<div class="qt"><b>Anh/chị</b>Studio gần biển Mỹ Khê, 35m², full nội thất…</div>';
  function choices(a) { var o = '<span class="ln" style="margin-top:6px"><i class="it">Gõ số để chọn:</i></span>'; for (var i = 0; i < a.length; i++) o += '<span class="ln"><b>' + (i + 1) + '.</b> ' + a[i] + '</span>'; return o; }
  /* 09: co goi y nhung chua chac (chu 07:09, anh 07:32 = 23 phut > 10 phut, <= 60 phut) -> hoi Co/Khong, tra loi 1 */
  function pageChat() {
    return chatHead() + '<div class="cv"><span class="day">Hôm nay</span>' +
      '<div class="bub me">Studio gần biển Mỹ Khê, 35m², full nội thất, 8tr/tháng.<span class="ts">07:09</span></div>' +
      '<div class="bub bot">' + QS + 'Đã nhận tin, anh/chị gửi ảnh trong 10 phút nhé.<span class="ts">07:09</span></div>' +
      '<div class="bub bot">' + QS + 'Em chưa chắc tin này đi với ảnh nào, đã đưa vào mục Cần xem trong TrueNest để anh/chị ghép.<span class="ts">07:19</span></div>' +
      '<div class="bub me" style="margin-top:10px">' + pgrid() + '<span class="ts">07:32</span></div>' +
      '<div class="bub bot">' + QS + '<span class="ln"><b>Ghép 8 ảnh này vào bài «Studio gần biển Mỹ Khê…»?</b></span>' + choices(['Có', 'Không']) + '<span class="ts">07:32</span></div>' +
      '</div>' + chatFoot();
  }
  /* 09c: khong co goi y (khong bai chu nao trong 60 phut) */
  function pageChat3() {
    return chatHead() + '<div class="cv"><span class="day">Hôm nay</span>' +
      '<div class="bub me">' + pgrid() + '<span class="ts">07:32</span></div>' +
      '<div class="bub bot">' + Q1 + 'Em chưa chắc 8 ảnh này thuộc bài nào, đã đưa vào mục Cần xem trong TrueNest để anh/chị ghép.<span class="ts">07:32</span></div>' +
      '</div>' + chatFoot();
  }
  /* 09e: co goi y, moi gioi tra loi 1 (Co) -> ghep + bao, roi the */
  function pageChat5() {
    return chatHead() + '<div class="cv"><span class="day">Hôm nay</span>' +
      '<div class="bub bot">' + QS + '<span class="ln"><b>Ghép 8 ảnh này vào bài «Studio gần biển Mỹ Khê…»?</b></span>' + choices(['Có', 'Không']) + '<span class="ts">07:32</span></div>' +
      '<div class="bub me" style="margin-top:10px">1<span class="ts">07:33</span></div>' +
      '<div class="bub bot"><div class="qt"><b>Anh/chị</b>1</div>Đã ghép 8 ảnh vào bài Studio gần biển Mỹ Khê.<span class="ts">07:33</span></div>' +
      '<div class="bub bot"><div class="qt"><b>Anh/chị</b>1</div><span class="ln"><b>Studio gần biển Mỹ Khê</b></span>' +
      '<span class="ln">Loại: <b>Studio</b></span><span class="ln">Diện tích: <b>35 m²</b></span><span class="ln">Nội thất: <b>Đầy đủ</b></span>' +
      '<span class="ln">Khu vực: <b>Mỹ An, Ngũ Hành Sơn</b></span><span class="ln"><b>💰 Giá: 8.000.000đ/tháng</b></span>' +
      choices(['✅ Đúng rồi, lưu tin']) + '<span class="ts">07:33</span></div>' +
      '</div>' + chatFoot();
  }
  /* 09d: co goi y, moi gioi tra loi 2 (Khong) -> Can xem */
  function pageChat4() {
    return chatHead() + '<div class="cv"><span class="day">Hôm nay</span>' +
      '<div class="bub me">' + pgrid() + '<span class="ts">07:32</span></div>' +
      '<div class="bub bot">' + QS + '<span class="ln"><b>Ghép 8 ảnh này vào bài «Studio gần biển Mỹ Khê…»?</b></span>' + choices(['Có', 'Không']) + '<span class="ts">07:32</span></div>' +
      '<div class="bub me" style="margin-top:10px">2<span class="ts">07:33</span></div>' +
      '<div class="bub bot"><div class="qt"><b>Anh/chị</b>2</div>Dạ, em đã đưa 8 ảnh này vào mục Cần xem trong TrueNest để anh/chị ghép.<span class="ts">07:33</span></div>' +
      '</div>' + chatFoot();
  }
  function pageChat2() {
    return chatHead() + '<div class="cv"><span class="day">Hôm nay</span>' +
      '<div class="bub me">' + pgrid() + '<span class="ts">07:32</span></div>' +
      '<div class="bub bot">' + Q1 + 'Đã ghép 8 ảnh vào bài Căn hộ 2PN An Thượng 2.<span class="ts">07:32</span></div>' +
      '<div class="bub bot"><div class="qt"><b>Anh/chị</b>[8 ảnh]</div>' +
      '<span class="ln"><b>Căn hộ 2PN An Thượng 2</b></span>' +
      '<span class="ln">Loại: <b>Căn hộ</b></span><span class="ln">Phòng: <b>2 PN · 2 WC</b></span><span class="ln">Diện tích: <b>65 m²</b></span>' +
      '<span class="ln">Nội thất: <b>Đầy đủ</b></span><span class="ln">Khu vực: <b>An Thượng, Ngũ Hành Sơn</b></span>' +
      '<span class="ln">Cọc: <span class="red">còn thiếu</span></span><span class="ln"><b>💰 Giá: 14.000.000đ/tháng</b></span>' +
      '<span class="ln" style="margin-top:6px"><i class="it">Gõ số để chọn:</i></span><span class="ln"><b>1.</b> ✅ Đúng rồi, lưu tin</span>' +
      '<span class="ts">07:32</span></div></div>' + chatFoot();
  }

  var pages = {
    list: pageList, merge: pageMerge, sheet: pageSheet, done: pageListDone, nosug: pageNoSug, loading: pageLoading,
    empty: function () { return st('inbox', 'Không có gì cần xem', 'Tin từ Zalo bot chưa chắc sẽ hiện ở đây để anh/chị ghép.', 'Về trang chính'); },
    error: function () { return st('wifi', 'Không tải được', 'Mạng đang chập chờn. Kiểm tra kết nối rồi thử lại nhé.', 'Thử lại'); },
    expired: function () { return st('lock', 'Phiên đã hết hạn', 'Đóng rồi mở lại TrueNest từ Telegram để đăng nhập lại.', 'Đóng'); },
    chat: pageChat, chat2: pageChat2, chat3: pageChat3, chat4: pageChat4, chat5: pageChat5
  };
  if (screen.indexOf('chat') === 0) document.body.className = 'chat';
  document.body.innerHTML = pages[screen]();
})();
