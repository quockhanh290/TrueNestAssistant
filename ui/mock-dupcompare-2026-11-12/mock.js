/* Mẫu Tin trùng: dựng từ window.CASE (dữ liệu thật đọc từ broker_bot.db, đã che số điện thoại). Chỉ để duyệt, không nối app. */
(function () {
  var C = window.CASE, picked = 0;
  var T = { house: 'Nhà', apartment: 'Căn hộ', studio: 'Studio', villa: 'Biệt thự', room: 'Phòng' };
  var F = { full: 'Đầy đủ', empty: 'Không nội thất', partial: 'Cơ bản' };
  var P = { allowed: 'Cho nuôi', not_allowed: 'Không cho nuôi', small_only: 'Thú nhỏ', ask: 'Hỏi chủ' };
  var S = { submitted: ['open', 'Đang đăng'], draft: ['soon', 'Nháp'], rented: ['rented', 'Đã thuê'] };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function dm(iso) { var d = new Date(iso); return ('0' + d.getDate()).slice(-2) + '/' + ('0' + (d.getMonth() + 1)).slice(-2); }
  function money(v) { var m = v / 1e6; return (m % 1 ? String(m).replace('.', ',') : m) + ' triệu'; }
  function ymd(s) { var p = s.split('-'); return p[2] + '/' + p[1]; }
  function addr(p) {
    var a = [p.building_name, p.unit_number && ('căn ' + p.unit_number), p.street, p.ward].filter(Boolean);
    return a.join(', ');
  }
  /* Thứ tự dòng = thứ tự ưu tiên khi hai tin khác nhau. pin = luôn nằm trên cùng (giá + địa chỉ trả lời "có phải cùng căn không"). */
  var ROWS = [
    { k: 'price_vnd', l: 'Giá', pin: 1, num: 1, f: function (p) { return p.price_vnd ? money(p.price_vnd) : ''; } },
    { k: 'address', l: 'Địa chỉ', pin: 1, f: addr, sub: 1 },
    { k: 'district', l: 'Quận', f: function (p) { return p.district || ''; } },
    { k: 'bedrooms', l: 'Phòng ngủ', num: 1, f: function (p) { return p.bedrooms != null ? p.bedrooms : ''; } },
    { k: 'bathrooms', l: 'WC', num: 1, f: function (p) { return p.bathrooms != null ? p.bathrooms : ''; } },
    { k: 'property_type', l: 'Loại nhà', f: function (p) { return T[p.property_type] || ''; } },
    { k: 'area_m2', l: 'Diện tích', num: 1, f: function (p) { return p.area_m2 ? p.area_m2 + ' m²' : ''; } },
    { k: 'floor_number', l: 'Tầng', num: 1, f: function (p) { return p.floor_number != null ? p.floor_number : ''; } },
    { k: 'furnishing', l: 'Nội thất', f: function (p) { return F[p.furnishing] || ''; } },
    { k: 'available_from', l: 'Ngày trống', num: 1, f: function (p) { return p.available_from ? ymd(p.available_from) : ''; } },
    { k: 'deposit_months', l: 'Cọc', num: 1, f: function (p) { return p.deposit_months != null ? p.deposit_months + ' tháng' : ''; } },
    { k: 'min_lease_months', l: 'Thuê tối thiểu', num: 1, f: function (p) { return p.min_lease_months != null ? p.min_lease_months + ' tháng' : ''; } },
    { k: 'pet_policy', l: 'Thú cưng', f: function (p) { return P[p.pet_policy] || ''; } }
  ];
  /* Khác nhau = cả hai bên có giá trị và giá trị khác (đúng luật DIFF_FIELDS hiện nay). Địa chỉ: bên này nằm trong bên kia thì coi là bổ sung, không phải khác. */
  function isDiff(r, a, b) {
    if (!a || !b) return false;
    if (r.k === 'address') { var x = a.toLowerCase(), y = b.toLowerCase(); return x.indexOf(y) < 0 && y.indexOf(x) < 0; }
    return a !== b;
  }
  function cell(r, v, diff) {
    if (v === '' || v == null) return '<div class="dc-miss">—</div>';
    return '<div class="' + (diff ? 'is-diff ' : '') + (r.num ? 'dc-num' : '') + '">' + esc(v) + '</div>';
  }
  function rowHtml(r, nv, ov) {
    var d = isDiff(r, nv, ov);
    return '<div class="cx-cmp__k">' + r.l + '</div>' + cell(r, nv, d) + cell(r, ov, d);
  }
  function strip(rec, who) {
    var n = rec.photos.length;
    if (!n) return '<p class="dc-note">Chưa có ảnh.</p>';
    return '<div class="dc-strip">' + rec.photos.map(function (u, i) {
      return '<button type="button" class="dc-th" data-zoom="' + esc(u) + '" data-cap="' + who + ' · ảnh ' + (i + 1) + '/' + n + '" aria-label="Phóng to ảnh ' + (i + 1) + '">' +
        (u ? '<img src="' + esc(u) + '" alt="" loading="lazy">' : '<i>' + (i + 1) + '</i>') + '</button>';
    }).join('') + '</div>';
  }
  function pill(rec) { var s = S[rec.status] || S.submitted; return '<span class="tn-pill tn-s-' + s[0] + '">' + s[1] + '</span>'; }
  function render() {
    var nw = C.new, od = C.olds[picked];
    var h = '<div class="cx-pills"><span class="tn-pill tn-s-open">Tin trùng</span><span class="tn-pill tn-s-soon">Còn 2 ngày</span></div>';
    h += '<p class="cx-ask">Có phải cùng một căn không?</p>';
    if (C.olds.length > 1) {
      h += '<div class="dc-pick__h">Tin mới giống ' + C.olds.length + ' căn cũ, chọn căn để so</div><div class="dc-pick" role="radiogroup" aria-label="Căn cũ để so">' +
        C.olds.map(function (o, i) {
          var p = o.parsed;
          return '<button type="button" class="dc-chip' + (i === picked ? ' is-on' : '') + '" role="radio" aria-checked="' + (i === picked) + '" data-pick="' + i + '"><b>' + esc(money(p.price_vnd)) + '</b>' +
            '<span>' + esc(addr(p) || p.district || 'Chưa có địa chỉ') + '</span><span>' + esc((T[p.property_type] || '') + ' · ' + p.bedrooms + 'PN · ' + (S[o.status] || S.submitted)[1]) + '</span></button>';
        }).join('') + '</div>';
    }
    h += '<div class="tn-card dc-ph" data-cx-photos>' +
      '<div class="dc-ph__row"><div class="dc-ph__h"><b>Tin mới</b><span class="tn-pill tn-s-soon">Vừa nhận</span><span class="dc-mut">' + nw.photos.length + ' ảnh · ' + dm(nw.created) + '</span></div>' + strip(nw, 'Tin mới') + '</div>' +
      '<div class="dc-ph__row"><div class="dc-ph__h"><b>Tin cũ</b>' + pill(od) + '<span class="dc-mut">' + od.photos.length + ' ảnh · đăng ' + dm(od.created) + '</span></div>' + strip(od, 'Tin cũ') + '</div></div>';

    var np = nw.parsed, op = od.parsed, diffs = [], same = [], pins = [];
    ROWS.forEach(function (r) {
      var nv = r.f(np), ov = r.f(op);
      if (r.pin) pins.push(r); else if (isDiff(r, nv, ov)) diffs.push(r); else same.push(r);
    });
    var cmp = '<div class="cx-cmp" data-cx-compare><div class="cx-cmp__h"></div><div class="cx-cmp__h">Tin mới<span class="dc-cmp__sub">vừa nhận</span></div><div class="cx-cmp__h">Tin cũ<span class="dc-cmp__sub">' + (S[od.status] || S.submitted)[1] + '</span></div>';
    pins.forEach(function (r) { cmp += rowHtml(r, r.f(np), r.f(op)); });
    if (diffs.length) { cmp += '<div class="dc-sec is-diff"><b>Khác nhau · ' + diffs.length + '</b></div>'; diffs.forEach(function (r) { cmp += rowHtml(r, r.f(np), r.f(op)); }); }
    if (same.length) { cmp += '<div class="dc-sec"><b>Giống nhau hoặc thiếu tin · ' + same.length + '</b></div>'; same.forEach(function (r) { cmp += rowHtml(r, r.f(np), r.f(op)); }); }
    cmp += '</div>';
    h += '<div class="dc-cmp">' + cmp + '</div>';
    h += '<p class="dc-note">Dấu — là tin đó không ghi mục này. Chỉ mục có ở cả hai tin mà khác nhau mới tô màu.</p>';
    h += '<details class="dc-raw"><summary>Chữ gốc của tin mới</summary><p class="cx-quote">' + esc(nw.raw) + '</p></details>';
    h += '<details class="dc-raw"><summary>Chữ gốc của tin cũ</summary><p class="cx-quote">' + esc(od.raw) + '</p></details>';
    h += '<a class="cx-link" href="#" onclick="return false">Mở tin cũ để xem đủ ›</a>';
    document.getElementById('view').innerHTML = h;
  }
  document.addEventListener('click', function (e) {
    var pk = e.target.closest('[data-pick]'), z = e.target.closest('[data-zoom]');
    if (pk) { picked = +pk.getAttribute('data-pick'); var sc = document.querySelector('.phone__scroll').scrollTop; render(); document.querySelector('.phone__scroll').scrollTop = sc; }
    if (z) { var lb = document.getElementById('lb'); lb.querySelector('img').src = z.getAttribute('data-zoom'); lb.querySelector('p').textContent = z.getAttribute('data-cap'); lb.classList.add('is-on'); }
    if (e.target.closest('[data-lb-close]') || e.target.id === 'lb') document.getElementById('lb').classList.remove('is-on');
    var th = e.target.closest('[data-theme-set]');
    if (th) setTheme(th.getAttribute('data-theme-set'));
  });
  function setTheme(t) { document.documentElement.setAttribute('data-scheme', t); document.documentElement.setAttribute('data-theme', t); }
  var q = new URLSearchParams(location.search);
  setTheme(q.get('theme') === 'light' ? 'light' : 'dark');
  if (q.get('bare')) document.body.classList.add('bare');
  if (q.get('full')) document.body.classList.add('full');
  var pi = +q.get('pick'); if (pi > 0 && pi < C.olds.length) picked = pi;
  render();
})();
