
  /* ===== Landing v5 (may bay giay): man dung tay doc du lieu that tu window.TN_JOURNEY.data (gen_v5.py <- src/v5_real.json).
     MG: Can hop voi khach (pages-matches.js), Xem lai (pages-post3.js /send/review), hop chon chat cua Telegram.
     Khach: trang /s/ (webapp/share.py): danh sach, so sanh, dat lich, da gui yeu cau. ===== */
  P.globe = P.globe || '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>';
  P.chk = P.chk || '<path d="m5 12 5 5 9-10"/>';
  P.lockv = '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>';
  P.srch = '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>';
  P.chevv = '<path d="m9 6 6 6-6 6"/>';
  function JD() { return (window.TN_JOURNEY && window.TN_JOURNEY.data) || {}; }
  function mrow(r, on, pick) {
    return '<div class="v5r' + (on ? ' on' : '') + '">' + (pick ? '<span class="v5ck">' + (on ? I('chk', 14) : '') + '</span>' : '') +
      '<span class="v5ph">' + PHX(r.ph) + '</span><div class="v5rb"><b class="t">' + r.t + '</b><b class="p">' + r.pr + '</b>' +
      '<span>' + r.l2 + '</span><span></span><span>' + r.l3 + '</span><span class="ok">' + (r.av || '') + '</span></div></div>';
  }
  function matches(sel) {
    var m = JD().match, n = 0;
    var rows = m.rows.map(function (r) { var on = sel && r.sug; if (on) n++; return mrow(r, on, true); }).join('');
    return '<div class="hd">TrueNest</div><div class="pg"><h1 class="v5h1">' + m.title + '</h1>' +
      '<div class="v5cl"><span class="av">' + m.client.charAt(0) + '</span><div><b>' + m.client + '</b><span>' + m.tags.join(' · ') + '</span></div>' + I('chevv', 16) + '</div>' +
      '<div class="sec">' + m.sec + (sel ? '<span>Đã chọn ' + n + '</span>' : '<span class="v5tb">' + m.best + '</span>') + '</div>' +
      '<div class="v5grp">' + rows + '</div>' + (sel ? '' : '<p class="v5hint">' + m.hint + '</p>') + '</div>' +
      (sel ? '<div class="abar"><i>' + m.bottom + '</i></div>' : '');
  }
  LSCR['v5-match'] = function () { return matches(false); };
  LSCR['v5-match-sel'] = function () { return matches(true); };
  LSCR['v5-review'] = function () {
    var v = JD().review;
    return '<div class="hd">TrueNest</div><div class="pg v5rv"><h1 class="v5h1">' + v.h1 + '<small>' + v.sub + '</small></h1>' +
      '<div class="sec">Gửi cho</div><div class="v5cl"><span class="av">' + v.client.charAt(0) + '</span><div><b>' + v.client + '</b><span>' + v.summary + '</span></div></div>' +
      '<div class="sec">' + v.items.length + ' căn sẽ gửi</div><div class="v5grp">' + v.items.map(function (r) {
        return '<div class="v5it"><span class="v5ic">' + PHX(r.ph) + '</span><span class="nm">' + r.t + '</span><span class="pr"><b>' + r.pr + '</b><small>' + r.age + '</small></span><i>Bỏ</i></div>';
      }).join('') + '</div>' +
      '<div class="sec">Mẫu tin</div><div class="v5chips">' + v.templates.map(function (t, i) { return '<i' + (i ? '' : ' class="on"') + '>' + t + '</i>'; }).join('') + '</div>' +
      '<div class="sec">Ngôn ngữ</div><div class="v5chips">' + v.langs.map(function (t) { return '<i' + (t === v.lang ? ' class="on"' : '') + '>' + t + '</i>'; }).join('') + '</div>' +
      '<div class="sec">Lời nhắn</div><div class="v5msg">' + v.text + '</div></div>' +
      '<div class="abar"><i class="sec2">Quay lại chọn</i><i>Gửi cho ' + v.client + '</i></div>';
  };
  LSCR['v5-picker'] = function () {   /* hop chon cuoc tro chuyen do Telegram ve (shareMessage) */
    var k = JD().picker;
    return LSCR['v5-review']() + '<div class="dim"></div><div class="v5sh"><div class="v5gr"></div><b class="v5st">' + k.title + '</b>' +
      '<div class="v5sr">' + I('srch', 16) + k.search + '</div>' + k.chats.map(function (c, i) {
        return '<div class="v5ch' + (i ? '' : ' on') + '"><span class="av">' + c[0].charAt(0) + '</span><div><b>' + c[0] + '</b><span>' + c[1] + '</span></div>' + (i ? '' : '<span class="v5ck">' + I('chk', 14) + '</span>') + '</div>';
      }).join('') + '</div><div class="v5toast">' + k.toast + '</div>';
  };
  /* ---- trang khach /s/ (share.py), chu tieng Anh lay tu HTML that ---- */
  function shd(s) {
    return '<div class="pubhd"><div class="brd"><span class="mk">T</span><div><b class="bn">TrueNest</b><span class="tg">' + s.tag + '</span></div></div>' +
      '<span class="lgb">' + I('globe', 16) + 'EN</span></div>';
  }
  LSCR['v5-s-list'] = function () {
    var s = JD().s, a = s.items[0];
    return shd(s) + '<div class="pg"><div class="v5ttl"><b>' + s.head + '</b><span>' + s.sel + ' · ' + s.left + '</span></div>' +
      '<div class="v5ag"><span class="av">N</span><div><b>' + s.agent + '</b><span>' + s.picked + '</span></div><span class="v5ch2">Telegram</span><span class="v5ch2">Zalo</span></div>' +
      '<div class="v5big"><div class="v5hero">' + PHX(a.ph) + '<span class="okp">' + s.avail + '</span><span class="cnt">1/5</span></div>' +
      '<div class="v5bp"><b>' + a.pr + '</b><small>' + s.per + '</small></div><div class="v5bt">' + a.t + ' · ' + a.area + '</div><div class="v5bs">' + a.move + '</div>' +
      '<div class="v5f"><span><b>' + a.bed + '</b>Bedrooms</span><span><b>' + a.bath + '</b>Bathrooms</span><span><b>' + a.m2 + '</b>Area</span></div></div>' +
      '<div class="sec">' + s.more + '<span>' + (s.items.length - 1) + '</span></div><div class="v5grp">' +
      s.items.slice(1).map(function (r) { return '<div class="v5r"><span class="v5ph">' + PHX(r.ph) + '</span><div class="v5rb"><b class="t">' + r.t + '</b><b class="p">' + r.pr + '</b><span class="w">' + r.l2 + '</span></div></div>'; }).join('') +
      '</div><div class="v5btn line">' + s.compare + '</div></div>';   /* /s/ khong co thanh day (21bd675e): nut nam trong trang */
  };
  LSCR['v5-s-compare'] = function () {
    var s = JD().s, c = s.cmp;
    return shd(s) + '<div class="pg"><div class="v5ttl"><b>' + s.compare + '</b></div><div class="v5tbl"><div class="v5tr v5th"><span></span>' +
      s.items.map(function (r) { return '<span>' + PHX(r.ph) + '<b>' + r.t + '</b></span>'; }).join('') + '</div>' +
      c.map(function (row, i) { return '<div class="v5tr' + (i === 0 ? ' pr' : '') + '"><span>' + row[0] + '</span>' + row.slice(1).map(function (x) { return '<span>' + x + '</span>'; }).join('') + '</div>'; }).join('') +
      '</div></div>';
  };
  function bookForm(sent) {
    var s = JD().s, b = s.book, a = s.items[0];
    var top = shd(s) + '<div class="v5nav"><span>' + b.back + '</span><span>' + b.home + '</span></div>' +
      '<div class="pg"><div class="v5mini"><span class="v5ph">' + PHX(a.ph) + '</span><div><b>' + a.pr + ' <small>' + s.per + '</small></b><span>' + a.t + ' · ' + a.area + '</span></div></div>';
    if (sent) return top + '<div class="v5sent"><span class="v5ok">' + I('chk', 22) + '</span><b>' + b.sent + '</b><p>' + b.sentp + '</p></div></div>';
    return top + '<div class="v5bk"><b class="h">' + b.title + '<small>' + b.tz + '</small></b>' +
      '<div class="v5days">' + b.days.map(function (d, i) { return '<i' + (i === 1 ? ' class="on"' : '') + '><b>' + d[0] + '</b>' + d[1] + '</i>'; }).join('') + '</div>' +
      '<div class="v5bands">' + b.bands.map(function (d, i) { return '<i' + (i ? '' : ' class="on"') + '>' + d + '</i>'; }).join('') + '</div>' +
      '<p class="v5hint">' + b.hint + '</p><b class="h2">' + b.details + '</b>' +
      '<div class="v5in">' + b.name + '</div><div class="v5in">' + b.phone + '</div>' +
      '<b class="h2">' + b.by + '</b><div class="v5chips">' + b.ch.map(function (d) { return '<i' + (d === 'Telegram' ? ' class="on"' : '') + '>' + d + '</i>'; }).join('') + '</div>' +
      '<div class="v5btn">' + b.send + '</div></div></div>';
  }
  LSCR['v5-s-book'] = function () { return bookForm(false); };
  LSCR['v5-s-sent'] = function () { return bookForm(true); };
