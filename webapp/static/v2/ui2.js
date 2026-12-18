/* TrueNest v2 - tiện ích giao diện dùng chung (định dạng, biểu tượng, hộp thoại, thông báo, bốn trạng thái).
 * Không gọi API, không đụng nền tảng (việc của platform.js).
 */
(function (root) {
  'use strict';
  var doc = root.document;
  /* Tam che co dinh duoi nut Telegram o dinh man hinh. Dat o day (khong o pages-forms.js) de man khach thue,
   * khong nap pages-forms.js, van co. pages-forms.js bo qua neu da co. */
  if (doc && doc.body && doc.createElement && !doc.querySelector('.tn-safe-top-cover')) {
    var topCover = doc.createElement('div');
    topCover.className = 'tn-safe-top-cover';
    topCover.setAttribute('aria-hidden', 'true');
    doc.body.appendChild(topCover);
  }

  var PF = function () { return root.TrueNestPlatform; };

  /* BROKER-EN 03/12 (Khanh): chu mini app moi gioi khoa bang chinh cau tieng Viet goc. Bang vi->en nam o
   * webapp/broker_text.py (nguon duy nhat), sinh ra v3/i18n-en.js (window.TrueNestI18nEN) nap truoc tep nay.
   * Mac dinh tieng Viet; chi tieng Anh khi moi gioi chon English o Cai dat (khoa tn3.lang) VA bang da nap
   * (man khach thue khong nap bang -> luon tieng Viet nhu cu). Ngon ngu chot luc nap trang; doi thi tai lai trang. */
  var LANG = (function () {
    var v = null;
    try { v = PF() && PF().prefGet ? PF().prefGet('tn3.lang') : null; } catch (e) { v = null; }
    return v === 'en' && root.TrueNestI18nEN ? 'en' : 'vi';
  })();
  /* BROKER-EN: CSS rieng cho tieng Anh (cat chu co dau ... o dong danh sach hep) bam vao thuoc tinh nay; tieng Viet khong co thuoc tinh -> giu nguyen. */
  if (LANG === 'en' && doc && doc.documentElement) doc.documentElement.setAttribute('data-lang', 'en');
  function fill(s, slots) {
    return slots ? String(s).replace(/\{(\w+)\}/g, function (m, k) { return k in slots ? String(slots[k]) : m; }) : String(s);
  }
  /** T('Lưu') -> 'Save' khi dang tieng Anh; T('Chào {name}', { name: x }) dien cho trong. Thieu bang -> giu cau Viet. */
  function T(vi, slots) {
    var en = LANG === 'en' ? root.TrueNestI18nEN[vi] : null;
    /* So it: slots.n === 1 va bang co khoa «|one» thi dung dang so it ("1 request", khong "1 requests"); khong co khoa -> nhu cu. */
    if (LANG === 'en' && slots && Number(slots.n) === 1 && typeof root.TrueNestI18nEN[vi + '|one'] === 'string') en = root.TrueNestI18nEN[vi + '|one'];
    return fill(typeof en === 'string' ? en : vi, slots);
  }
  function lang() { return LANG; }
  /** Dang so it/nhieu (BROKER-EN nhom 3): TN('{n} căn', 1) -> "1 listing" khi bang co khoa '{n} căn|one'; tieng Viet khong doi. */
  function TN(vi, n, slots) {
    var s2 = Object.assign({ n: n }, slots || {});
    if (LANG === 'en' && Number(n) === 1) {
      var one = root.TrueNestI18nEN[vi + '|one'];
      if (typeof one === 'string') return fill(one, s2);
    }
    return T(vi, s2);
  }
  var MONTHS_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  /** 'YYYY-MM-DD...' -> "25/12/2026" (vi, nhu cu) | "25 Dec" / "25 Dec 2026" (en; them nam khi khac nam hien tai theo gio VN). */
  function isoDay(v) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(v || ''));
    if (!m) return v ? String(v) : '';
    if (LANG !== 'en') return m[3] + '/' + m[2] + '/' + m[1];
    var nowYear = vn(Date.now() / 1000).getUTCFullYear();
    return String(+m[3]) + ' ' + MONTHS_EN[+m[2] - 1] + (+m[1] !== nowYear ? ' ' + m[1] : '');
  }
  /** Nhan ngay trong cua mot can (availability do may chu gui: label co dinh hoac "Từ 25/12" kem date ISO). */
  function availText(av) {
    if (!av || !av.label) return '';
    if (av.state === 'dated' && av.date && LANG === 'en') return T('Từ {date}', { date: isoDay(av.date) });
    return T(av.label);
  }
  /** Tieu de can do may chu ghep san ("Nhà 3PN · Mỹ An"): tien to loai nha doi sang tieng Anh, PN -> beds. */
  function titleText(s) {
    s = cleanLabel(s);
    if (LANG !== 'en' || !s) return s;
    if (T(s) !== s) return T(s);
    return moneyEn(s.replace(/^(Căn hộ|Nhà|Phòng|Mặt bằng)(?=$|\s+\d|\s·)/, function (w) { return T(w); }));
  }
  /** So phong tam: "2WC" (vi) | "2 baths" / "1 bath" (en). */
  function bath(n) { return LANG === 'en' ? TN('{n}WC', n) : n + 'WC'; }
  /** Dang viet tat cho dong danh sach hep: en "5 ba"; vi giu "5WC". */
  function bathShort(n) { return LANG === 'en' ? T('{n}WC|short', { n: n }) : n + 'WC'; }

  /** TK('Khách', 'Quản lý khách'): tieng Viet hien chu dau, tieng Anh tra theo khoa thu hai (khi mot chu Viet can hai ban dich). */
  function TK(vi, key, slots) {
    var en = LANG === 'en' ? root.TrueNestI18nEN[key] : null;
    return fill(typeof en === 'string' ? en : vi, slots);
  }
  function lcFirst(s) { s = String(s); return s.charAt(0).toLowerCase() + s.slice(1); }
  function ucFirst(s) { s = String(s); return s.charAt(0).toUpperCase() + s.slice(1); }
  /** "1,5tr" -> "1.5M" (tieng Anh); "500k" giu nguyen. */
  function moneyEn(s) { return String(s).replace(/(\d+(?:[.,]\d+)?)\s?tr\b/g, function (m, n) { return n.replace(',', '.') + 'M'; }); }
  /** Tom tat nhu cau khach may chu ghep san ("2PN hoặc 3PN Hai Chau khoảng 12,5tr"): en doi PN, tr, hoặc, khoảng; vi giu nguyen. */
  /* Loai nha may chu ghep o cuoi tom tat ("... 12tr căn hộ"): chi doi o cuoi chuoi / truoc dau ' ·' hay ',' de khong cham ten dia danh ("Nhà Bè"). Cum dai truoc cum ngan. */
  var REQ_TYPE_EN = { 'nhà nguyên căn': 'entire house', 'mặt bằng/văn phòng': 'commercial', 'mặt bằng': 'commercial', 'căn hộ': 'apartment', 'biệt thự': 'villa', 'nhà': 'house', 'phòng': 'room' };
  function reqType(text) {
    var s = String(text == null ? '' : text);
    if (LANG !== 'en') return s;
    return s.replace(/(^|[\s,])(nhà nguyên căn|mặt bằng\/văn phòng|mặt bằng|căn hộ|biệt thự|nhà|phòng)(?=\s*$|\s·|,)/gi, function (m, pre, w) { return pre + REQ_TYPE_EN[w.toLowerCase()]; });
  }
  function reqText(text) {
    var s = String(text == null ? '' : text);
    if (LANG !== 'en') return s;
    s = reqType(bed(s)).replace(/(\d+(?:[.,]\d+)?)tr-(\d+(?:[.,]\d+)?)tr\b/g, function (m, a, b) { return a.replace(',', '.') + '–' + b.replace(',', '.') + 'M'; });
    return moneyEn(s).replace(/\bhoặc\b/g, 'or').replace(/\bkhoảng\s+/g, '~');
  }
  function fitPart(p) {
    if (typeof root.TrueNestI18nEN[p] === 'string') return T(p);
    var v = /^view (.+)$/.exec(p);
    if (v) return T('view {label}', { label: lcFirst(T(ucFirst(v[1]))) });
    return lcFirst(T(ucFirst(p)));
  }
  function dmEn(d, m) { return String(+d) + ' ' + MONTHS_EN[+m - 1]; }
  /* Cau may chu ghep san dai tu/so/ngay/ten: nhan dang bang mau roi dung khuon T() (BROKER-EN nhom 4). Moi dong: [mau, khoa, ham lay tham so, ten tham so dem so it/nhieu]. */
  var SV_RULES = [
    [/^Tối đa (\d+) tin mới mỗi giờ$/, 'Tối đa {n} tin mới mỗi giờ', function (m) { return { n: m[1] }; }],   /* quyền lợi gói (db/brokers.py): số theo cấu hình máy chủ */
    [/^Vượt ngân sách khoảng (.+)$/, 'Vượt ngân sách khoảng {amount}', function (m) { return { amount: moneyEn(m[1]) }; }],
    [/^đã gửi ngày (\d{2})\/(\d{2})$/, 'đã gửi ngày {date}', function (m) { return { date: dmEn(m[1], m[2]) }; }],
    [/^đăng (\d{2})\/(\d{2})$/, 'đăng {date}', function (m) { return { date: dmEn(m[1], m[2]) }; }],
    [/^Khớp: (.+)$/, 'Khớp: {items}', function (m) { return { items: m[1].split(', ').map(fitPart).join(', ') }; }],
    /* SPONSOR en 10/12: tên các trường còn thiếu của căn quảng cáo (db/sponsor_rules.missing_text_vi) và câu hết credit (xưng hô máy chủ điền). */
    [/^Thiếu (.+)$/, 'Thiếu {labels}', function (m) { return { labels: m[1].split(', ').map(fitPart).join(', ') }; }],
    [/^\S+ đã hết credit quảng cáo\. Nạp thêm để quảng cáo căn này\.$/, '__ADDRESS__ đã hết credit quảng cáo. Nạp thêm để quảng cáo căn này.', function () { return {}; }],
    [/^Từ tầng (\d+) trở lên$/, 'Từ tầng {n} trở lên', function (m) { return { n: m[1] }; }],
    [/^Khách cần thêm: (.+) — trả lời khi gửi căn\.$/, 'Khách cần thêm: {labels} — trả lời khi gửi căn.', function (m) { return { labels: m[1].split(', ').map(function (x) { return T(x); }).join(', ') }; }],
    [/^Mỗi lần chỉ gửi tối đa (\d+) căn nhé\.$/, 'Mỗi lần chỉ gửi tối đa {max} căn nhé.', function (m) { return { max: m[1] }; }],
    [/^Khách này đã hủy\. \S+ mở lại khách trước rồi mới đặt lịch, ghi giao dịch hay gửi căn nhé\.$/, 'Khách này đã hủy. __ADDRESS__ mở lại khách trước rồi mới đặt lịch, ghi giao dịch hay gửi căn nhé.', function () { return {}; }],
    [/^\S+ dùng nút Hủy khách để xác nhận nhé\.$/, '__ADDRESS__ dùng nút Hủy khách để xác nhận nhé.', function () { return {}; }],
    [/^giống (.+)$/, 'giống {label}', function (m) { return { label: titleText(m[1]) }; }],
    [/^bỏ (.+)\?$/, 'bỏ {old}?', function (m) { return { old: titleText(m[1]) }; }],
    [/^Ảnh cho (.+)\?$/, 'Ảnh cho {label}?', function (m) { return { label: titleText(m[1]) }; }],
    [/^(\d+) loại căn$/, '{n} loại căn', function (m) { return { n: m[1] }; }, 'n'],
    [/^thiếu (\d+) mục$/, 'thiếu {n} mục', function (m) { return { n: m[1] }; }, 'n'],
    [/^còn hỏi: (.+)$/, 'còn hỏi: {fields}', function (m) { return { fields: m[1].split(', ').map(function (x) { var dots = /…$/.test(x); x = x.replace(/…$/, ''); return (x ? T(x) : '') + (dots ? '…' : ''); }).join(', ') }; }],
    [/^Để sau lúc (\d{1,2}:\d{2})$/, 'Để sau lúc {hhmm}', function (m) { return { hhmm: m[1] }; }],
    [/^(\d+) ảnh$/, '{n} ảnh', function (m) { return { n: m[1] }; }, 'n'],
    [/^\S+ đang có (\d+) bài chờ ảnh rồi nên em chưa giữ thêm được bài này: ([\s\S]+?)\.\s*Em bỏ bài cũ nhất \(([\s\S]+)\) để giữ bài mới nhé\?$/,
      '__ADDRESS__ đang có {max} bài chờ ảnh rồi nên em chưa giữ thêm được bài này: {new}. Em bỏ bài cũ nhất ({old}) để giữ bài mới nhé?',
      function (m) { return { max: m[1], new: titleText(m[2]), old: titleText(m[3]) }; }],
    [/^Đang có (\d+) bài chờ ảnh rồi ạ\. Gửi ảnh cho một bài đang chờ hoặc hủy bớt một bài trước nhé\.$/, 'Đang có {max} bài chờ ảnh rồi ạ. Gửi ảnh cho một bài đang chờ hoặc hủy bớt một bài trước nhé.', function (m) { return { max: m[1] }; }],
    [/^Tin này em thấy (.+), nên chưa nhận được ạ\.$/, 'Tin này em thấy {reason}, nên chưa nhận được ạ.', function (m) { return { reason: T(m[1]) }; }],
    /* BROKER-EN nhom 6 (Lien moi gioi): cau may chu ghep san dai tu/ngay/so; cau khong co bien da co trong bang chinh xac. */
    [/^Đã xem lúc (\d{2}):(\d{2}) (\d{2})\/(\d{2})$/, 'Đã xem lúc {when}', function (m) { return { when: dmEn(m[3], m[4]) + ', ' + m[1] + ':' + m[2] }; }],
    [/^\S+ còn công nợ chưa thanh toán 💰\n\S+ up bill chuyển khoản vào chat riêng với em để tiếp tục nhé!$/,
      '__ADDRESS__ còn công nợ chưa thanh toán 💰\n__ADDRESS__ up bill chuyển khoản vào chat riêng với em để tiếp tục nhé!', function () { return {}; }],
    [/^Để nhận khách TrueNest, \S+ xem và đồng ý điều khoản \(1 phút\)\.$/, 'Để nhận khách TrueNest, __ADDRESS__ xem và đồng ý điều khoản (1 phút).', function () { return {}; }],
    [/^\S+ đang bị hạn chế đề xuất đến (\d{2})\/(\d{2})\/(\d{4}) do báo sai trạng thái tin 3 lần\.$/,
      '__ADDRESS__ đang bị hạn chế đề xuất đến {until} do báo sai trạng thái tin 3 lần.', function (m) { return { until: isoDay(m[3] + '-' + m[2] + '-' + m[1]) }; }],
    [/^\S+ chưa giữ slot cho yêu cầu này\.$/, '__ADDRESS__ chưa giữ slot cho yêu cầu này.', function () { return {}; }],
    [/^\S+ đã dùng hết 3 lượt thử liên môi giới\. Nâng gói Premium để trả lời tiếp nhé\.$/, '__ADDRESS__ đã dùng hết 3 lượt thử liên môi giới. Nâng gói Premium để trả lời tiếp nhé.', function () { return {}; }],
    [/^\S+ chưa có tin nào phù hợp với yêu cầu này\. \S+ gửi tin vào bot trước đã nhé! 📝$/, '__ADDRESS__ chưa có tin nào phù hợp với yêu cầu này. __ADDRESS__ gửi tin vào bot trước đã nhé! 📝', function () { return {}; }],
    [/^Các căn ([\s\S]+) đã quá 60 ngày chưa xác nhận còn trống\. \S+ xác nhận còn trống trước rồi đề xuất lại nhé\.$/,
      'Các căn {listing_titles} đã quá 60 ngày chưa xác nhận còn trống. __ADDRESS__ xác nhận còn trống trước rồi đề xuất lại nhé.',
      function (m) { return { listing_titles: m[1].split(', ').map(titleText).join(', ') }; }],
    [/^Mỗi môi giới chỉ đề xuất tối đa (\d+) căn cho một yêu cầu thôi ạ\.$/, 'Mỗi môi giới chỉ đề xuất tối đa {n} căn cho một yêu cầu thôi ạ.', function (m) { return { n: m[1] }; }],
    [/^Yêu cầu này đã đủ (\d+) căn đề xuất rồi ạ\.$/, 'Yêu cầu này đã đủ {n} căn đề xuất rồi ạ.', function (m) { return { n: m[1] }; }],
    [/^Yêu cầu này không gửi cho \S+\.$/, 'Yêu cầu này không gửi cho __ADDRESS__.', function () { return {}; }],
    [/^Đã ghi: \S+ không có căn hợp khách này\. Lần này không tính là bỏ lỡ khách\.$/, 'Đã ghi: __ADDRESS__ không có căn hợp khách này. Lần này không tính là bỏ lỡ khách.', function () { return {}; }],
    [/^Trong (\d+) phút ưu tiên, chỉ gửi tin đạt từ (\d+) điểm: ([\s\S]+)\.$/, 'Trong {m} phút ưu tiên, chỉ gửi tin đạt từ {score} điểm: {labels}.',
      function (m) { return { m: m[1], score: m[2], labels: m[3].split(', ').map(titleText).join(', ') }; }],
    [/^Điểm chất lượng tốt nhất của \S+ là (\d+); cần bổ sung: ([\s\S]+?); Lead mở cho \S+ lúc (\d{1,2}:\d{2}) nếu còn chỗ\.$/,
      'Điểm chất lượng tốt nhất của __ADDRESS__ là {score}; cần bổ sung: {missing}; Lead mở cho __ADDRESS__ lúc {time} nếu còn chỗ.',
      function (m) { return { score: m[1], missing: m[2].split(', ').map(function (x) { return T(x); }).join(', '), time: m[3] }; }],
    [/^Điểm chất lượng tốt nhất của \S+ là (\d+); cần bổ sung: ([\s\S]+?); Lead mở cho \S+ sau 30 phút nếu còn chỗ\.$/,
      'Điểm chất lượng tốt nhất của __ADDRESS__ là {score}; cần bổ sung: {missing}; Lead mở cho __ADDRESS__ sau 30 phút nếu còn chỗ.',
      function (m) { return { score: m[1], missing: m[2].split(', ').map(function (x) { return T(x); }).join(', ') }; }],
    /* BROKER-EN nhom 5 (Lich xem + Ghi giao dich): cau may chu ghep dai tu/so/ten (listings/write_core.py, db/deals.py). */
    [/^⚠️ Giờ này trùng với (\d+) lịch khác trong vòng 1 tiếng\.$/, '⚠️ Giờ này trùng với {n} lịch khác trong vòng 1 tiếng.', function (m) { return { n: m[1] }; }, 'n'],
    [/^Lịch xem cần có ngày giờ\. \S+ chọn giờ giúp em nhé\.$/, 'Lịch xem cần có ngày giờ. __ADDRESS__ chọn giờ giúp em nhé.', function () { return {}; }],
    [/^Giờ hẹn đã qua rồi ạ\. \S+ chọn giờ khác giúp em nhé\.$/, 'Giờ hẹn đã qua rồi ạ. __ADDRESS__ chọn giờ khác giúp em nhé.', function () { return {}; }],
    [/^Giờ hẹn xa hơn 1 năm\. \S+ chọn giờ gần hơn giúp em nhé\.$/, 'Giờ hẹn xa hơn 1 năm. __ADDRESS__ chọn giờ gần hơn giúp em nhé.', function () { return {}; }],
    [/^Mỗi lịch xem tối đa 5 căn thôi ạ\. \S+ bỏ bớt căn giúp em nhé\.$/, 'Mỗi lịch xem tối đa 5 căn thôi ạ. __ADDRESS__ bỏ bớt căn giúp em nhé.', function () { return {}; }],
    [/^Có căn trong lịch không còn dùng được \(đã xóa hoặc không phải của \S+\)\. \S+ chọn lại căn giúp em nhé\.$/, 'Có căn trong lịch không còn dùng được (đã xóa hoặc không phải của __ADDRESS__). __ADDRESS__ chọn lại căn giúp em nhé.', function () { return {}; }],
    [/^Em tìm thấy hồ sơ khách “([\s\S]+)”\. \S+ chọn hồ sơ này để đặt lịch nhé\?$/, 'Em tìm thấy hồ sơ khách “{name}”. __ADDRESS__ chọn hồ sơ này để đặt lịch nhé?', function (m) { return { name: m[1] }; }],
    [/^Em tìm thấy hồ sơ khách “([\s\S]+)”\. \S+ chọn hồ sơ này nhé\?$/, 'Em tìm thấy hồ sơ khách “{name}”. __ADDRESS__ chọn hồ sơ này nhé?', function (m) { return { name: m[1] }; }],
    [/^Chưa có hồ sơ khách này\. \S+ tạo hồ sơ trước rồi tiếp tục đặt lịch nhé\?$/, 'Chưa có hồ sơ khách này. __ADDRESS__ tạo hồ sơ trước rồi tiếp tục đặt lịch nhé?', function () { return {}; }],
    [/^Chưa có hồ sơ khách này\. \S+ tạo hồ sơ trước rồi tiếp tục giao dịch nhé\?$/, 'Chưa có hồ sơ khách này. __ADDRESS__ tạo hồ sơ trước rồi tiếp tục giao dịch nhé?', function () { return {}; }],
    [/^Khi đổi lịch, giờ xem mới phải cách thời điểm hiện tại ít nhất 1 giờ\. \S+ chọn thời gian khác nhé\.$/, 'Khi đổi lịch, giờ xem mới phải cách thời điểm hiện tại ít nhất 1 giờ. __ADDRESS__ chọn thời gian khác nhé.', function () { return {}; }],
    [/^Lịch này không còn chờ xác nhận\. Muốn bỏ lịch thì \S+ dùng nút Hủy lịch nhé\.$/, 'Lịch này không còn chờ xác nhận. Muốn bỏ lịch thì __ADDRESS__ dùng nút Hủy lịch nhé.', function () { return {}; }],
    [/^Căn ([\s\S]+) đang được đánh dấu «Đã thuê» theo giao dịch vừa xóa\. \S+ muốn chuyển căn này về «Còn trống» không\?$/, 'Căn {label} đang được đánh dấu «Đã thuê» theo giao dịch vừa xóa. __ADDRESS__ muốn chuyển căn này về «Còn trống» không?', function (m) { return { label: m[1] === 'căn này' ? T('căn này') : titleText(m[1]) }; }],
    /* BROKER-EN nhom 3b: loi luu can do may chu ghep nhan truong + dai tu (db/listing_rules.py, webapp/api.py). Nhan truong dich bang T(); "Mỗi {nhan viet thuong}" doi nguoc ve nhan viet hoa. */
    [/^(.+) là thông tin bắt buộc\. \S+ bổ sung giúp em nhé\.$/, '{label} là thông tin bắt buộc. __ADDRESS__ bổ sung giúp em nhé.', function (m) { return { label: T(m[1]) }; }],
    [/^(.+) chưa rõ: ý \S+ là (\S+) triệu\/tháng phải không\? \S+ nhập lại giúp em, VD: 8tr nhé\.$/,
      '{label} chưa rõ: ý __ADDRESS__ là {amount} triệu/tháng phải không? __ADDRESS__ nhập lại giúp em, VD: 8tr nhé.', function (m) { return { label: T(m[1]), amount: m[2] }; }],
    [/^(.+) chưa rõ: ý \S+ là (\S+) nghìn\/tháng phải không\? \S+ nhập lại giúp em, VD: 500k nhé\.$/,
      '{label} chưa rõ: ý __ADDRESS__ là {amount} nghìn/tháng phải không? __ADDRESS__ nhập lại giúp em, VD: 500k nhé.', function (m) { return { label: T(m[1]), amount: m[2] }; }],
    [/^Phường\/xã này không thuộc quận đã chọn, \S+ chọn lại giúp em nhé\.$/, 'Phường/xã này không thuộc quận đã chọn, __ADDRESS__ chọn lại giúp em nhé.', function () { return {}; }],
    [/^(.+) phải là danh sách các mục bằng chữ\. \S+ nhập lại giúp em nhé\.$/, '{label} phải là danh sách các mục bằng chữ. __ADDRESS__ nhập lại giúp em nhé.', function (m) { return { label: T(m[1]) }; }],
    [/^Mỗi (.+) dài tối đa 40 ký tự\. \S+ nhập lại giúp em nhé\.$/, 'Mỗi {label} dài tối đa 40 ký tự. __ADDRESS__ nhập lại giúp em nhé.', function (m) { return { label: lcFirst(T(ucFirst(m[1]))) }; }],
    [/^(.+) có tối đa 20 mục\. \S+ nhập lại giúp em nhé\.$/, '{label} có tối đa 20 mục. __ADDRESS__ nhập lại giúp em nhé.', function (m) { return { label: T(m[1]) }; }],
    [/^(.+) chưa hợp lệ\. \S+ kiểm tra và nhập lại giúp em nhé\.$/, '{label} chưa hợp lệ. __ADDRESS__ kiểm tra và nhập lại giúp em nhé.', function (m) { return { label: T(m[1]) }; }],
    [/^Căn đã được sửa ở nơi khác, \S+ tải lại giúp em nhé\.$/, 'Căn đã được sửa ở nơi khác, __ADDRESS__ tải lại giúp em nhé.', function () { return {}; }],
    [/^Dữ liệu đối chiếu không hợp lệ, \S+ thử lại nhé\.$/, 'Dữ liệu đối chiếu không hợp lệ, __ADDRESS__ thử lại nhé.', function () { return {}; }],
    [/^Căn này có vẻ giống một căn đã đăng\. \S+ xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác\.$/,
      'Căn này có vẻ giống một căn đã đăng. __ADDRESS__ xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác.', function () { return {}; }]
  ];
  /** Dich cau do may chu ghep san (gia tri, ngay, dai tu): bang chinh xac truoc, roi mau SV_RULES; khong khop thi giu nguyen. */
  function sv(s) {
    s = s == null ? '' : String(s);
    if (LANG !== 'en' || !s) return s;
    var hit = root.TrueNestI18nEN[s];
    if (typeof hit === 'string') return hit;
    for (var i = 0; i < SV_RULES.length; i++) {
      var r = SV_RULES[i], m = r[0].exec(s);
      if (m) { var args = r[2](m); return r[3] ? TN(r[1], args[r[3]], args) : T(r[1], args); }
    }
    return s;
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (m) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m];
    });
  }

  /** 12500000 -> "12,5tr"; 500000 -> "500k"; rỗng -> "" */
  function fmtPrice(vnd) {
    var n = Number(vnd);
    if (!isFinite(n) || n <= 0) return '';
    if (n < 1e6) return Math.round(n / 1e3) + 'k';
    return millions(n);
  }
  /* BROKER-EN: tieng Anh viet 12.5M (dau cham), tieng Viet 12,5tr. */
  function millions(n) {
    var s = (Math.round(n / 1e5) / 10).toString();
    return LANG === 'en' ? s + 'M' : s.replace('.', ',') + 'tr';
  }
  function fmtMoney(vnd) {
    var n = Number(vnd);
    if (!isFinite(n) || n === 0) return '0 ₫';   /* 0tr trong Space Grotesk đọc như chữ O */
    if (n > 0 && n < 1e6) return Math.round(n / 1e3) + 'k';
    return millions(n);
  }
  /** epoch giay -> "25 Dec" (en) | "25/12" (vi, = fmtDate). */
  function dayShort(sec) {
    if (LANG !== 'en') return fmtDate(sec);
    var n = Number(sec); if (!isFinite(n) || n <= 0) return '';
    var d = vn(n); return d.getUTCDate() + ' ' + MONTHS_EN[d.getUTCMonth()];
  }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  /* Lịch xem tính theo giờ Việt Nam (UTC+7) dù máy người xem ở múi giờ nào. */
  function vn(sec) { return new Date((Number(sec) + 7 * 3600) * 1000); }
  /** epoch giây -> "15/11 14:30" */
  function fmtDateTime(sec) {
    var n = Number(sec); if (!isFinite(n) || n <= 0) return '';
    var d = vn(n);
    if (LANG === 'en') return d.getUTCDate() + ' ' + MONTHS_EN[d.getUTCMonth()] + ' ' + pad(d.getUTCHours()) + ':' + pad(d.getUTCMinutes());   /* BROKER-EN nhóm 5: «8 Dec 14:30» */
    return pad(d.getUTCDate()) + '/' + pad(d.getUTCMonth() + 1) + ' ' + pad(d.getUTCHours()) + ':' + pad(d.getUTCMinutes());
  }
  function fmtDate(sec) {
    var n = Number(sec); if (!isFinite(n) || n <= 0) return '';
    var d = vn(n);
    return pad(d.getUTCDate()) + '/' + pad(d.getUTCMonth() + 1);
  }
  /** epoch giây -> "2026-10-17" theo ngày Việt Nam (dùng để gom lịch theo ngày). */
  function dayKey(sec) { var d = vn(sec); return d.getUTCFullYear() + '-' + pad(d.getUTCMonth() + 1) + '-' + pad(d.getUTCDate()); }
  /** epoch giây -> thứ trong tuần theo giờ Việt Nam (0 = Chủ nhật). */
  function dayOfWeek(sec) { return vn(sec).getUTCDay(); }
  var DOW = ['Chủ nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'];
  /** "2026-10-17" -> "Thứ Bảy, 17/10" (chuỗi ngày do máy chủ tính theo giờ Việt Nam, không dùng đồng hồ máy). */
  function fmtDay(iso) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || '')); if (!m) return '';
    var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
    if (LANG === 'en') return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getUTCDay()] + ', ' + (+m[3]) + ' ' + MONTHS_EN[+m[2] - 1];   /* «Tue, 8 Dec» */
    return DOW[d.getUTCDay()] + ', ' + m[3] + '/' + m[2];
  }
  /** epoch giây -> "hôm nay" / "3 ngày trước" */
  function ago(sec) {
    var n = Number(sec); if (!isFinite(n) || n <= 0) return '';
    var days = Math.floor((Date.now() / 1000 - n) / 86400);
    if (days <= 0) return 'hôm nay';
    if (days < 60) return days + ' ngày trước';
    return Math.floor(days / 30) + ' tháng trước';
  }

  function svg(inner, size, extra) {
    return '<svg width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"' + (extra || '') + '>' + inner + '</svg>';
  }
  /* Đường nét lấy từ mẫu UI/Main.dc.html (bộ biểu tượng Lucide) */
  var P = {
    building: '<path d="M10 12h4"/><path d="M10 8h4"/><path d="M14 21v-3a2 2 0 0 0-4 0v3"/><path d="M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2"/><path d="M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/>',
    map: '<path d="M14.106 5.553a2 2 0 0 0 1.788 0l3.659-1.83A1 1 0 0 1 21 4.619v12.764a1 1 0 0 1-.553.894l-4.553 2.277a2 2 0 0 1-1.788 0l-4.212-2.106a2 2 0 0 0-1.788 0l-3.659 1.83A1 1 0 0 1 3 19.381V6.618a1 1 0 0 1 .553-.894l4.553-2.277a2 2 0 0 1 1.788 0z"/><path d="M15 5.764v15"/><path d="M9 3.236v15"/>',
    door: '<path d="M10 21H2"/><path d="M10 3H7a2 2 0 0 0-2 2v16"/><path d="M14 12h.01"/><path d="M19 21V5a2 2 0 0 0-1.675-1.974l-6.163-1.013A1 1 0 0 0 10 3v18a1 1 0 0 0 1.124.992z"/><path d="M22 21h-3"/>',
    home: '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    compass: '<circle cx="12" cy="12" r="10"/><path d="m16.24 7.76-1.804 5.411a2 2 0 0 1-1.265 1.265L7.76 16.24l1.804-5.411a2 2 0 0 1 1.265-1.265z"/>',
    paw: '<circle cx="11" cy="4" r="2"/><circle cx="18" cy="8" r="2"/><circle cx="20" cy="16" r="2"/><path d="M9 10a5 5 0 0 1 5 5v3.5a3.5 3.5 0 0 1-6.84 1.045q-.64-2.065-2.7-2.705A3.5 3.5 0 0 1 5.5 10Z"/>',
    bolt: '<path d="M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z"/>',
    droplet: '<path d="M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5S5 13 5 15a7 7 0 0 0 7 7"/>',
    receipt: '<path d="M12 17V7"/><path d="M16 8h-6a2 2 0 0 0 0 4h4a2 2 0 0 1 0 4H8"/><path d="M4 3a1 1 0 0 1 1-1 1.3 1.3 0 0 1 .7.2l.933.6a1.3 1.3 0 0 0 1.4 0l.934-.6a1.3 1.3 0 0 1 1.4 0l.933.6a1.3 1.3 0 0 0 1.4 0l.933-.6a1.3 1.3 0 0 1 1.4 0l.934.6a1.3 1.3 0 0 0 1.4 0l.933-.6A1.3 1.3 0 0 1 19 2a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1 1.3 1.3 0 0 1-.7-.2l-.933-.6a1.3 1.3 0 0 0-1.4 0l-.934.6a1.3 1.3 0 0 1-1.4 0l-.933-.6a1.3 1.3 0 0 0-1.4 0l-.933.6a1.3 1.3 0 0 1-1.4 0l-.934-.6a1.3 1.3 0 0 0-1.4 0l-.933.6a1.3 1.3 0 0 1-.7.2 1 1 0 0 1-1-1z"/>',
    car: '<path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><path d="M9 17h6"/><circle cx="17" cy="17" r="2"/>',
    sea: '<path d="M10 2v15"/><path d="M7 22a4 4 0 0 1-4-4 1 1 0 0 1 1-1h16a1 1 0 0 1 1 1 4 4 0 0 1-4 4z"/><path d="M9.159 2.46a1 1 0 0 1 1.521-.193l9.977 8.98A1 1 0 0 1 20 13H4a1 1 0 0 1-.824-1.567z"/>',
    city: '<path d="M10 12h4"/><path d="M10 8h4"/><path d="M14 21v-3a2 2 0 0 0-4 0v3"/><path d="M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2"/><path d="M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/>',
    shield: '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
    laundry: '<path d="M3 6h3"/><path d="M17 6h.01"/><rect width="18" height="20" x="3" y="2" rx="2"/><circle cx="12" cy="13" r="5"/><path d="M12 18a2.5 2.5 0 0 0 0-5 2.5 2.5 0 0 1 0-5"/>',
    kitchen: '<path d="M2 12h20"/><path d="M20 12v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-8"/><path d="m4 8 16-4"/><path d="m8.86 6.78-.45-1.81a2 2 0 0 1 1.45-2.43l1.94-.48a2 2 0 0 1 2.43 1.46l.45 1.8"/>',
    snowflake: '<path d="m10 20-1.25-2.5L6 18"/><path d="M10 4 8.75 6.5 6 6"/><path d="m14 20 1.25-2.5L18 18"/><path d="m14 4 1.25 2.5L18 6"/><path d="m17 21-3-6h-4"/><path d="m17 3-3 6 1.5 3"/><path d="M2 12h6.5L10 9"/><path d="m20 10-1.5 2 1.5 2"/><path d="M22 12h-6.5L14 15"/><path d="m4 10 1.5 2L4 14"/><path d="m7 21 3-6-1.5-3"/><path d="m7 3 3 6h4"/>',
    cleaning: '<path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/><path d="M20 2v4"/><path d="M22 4h-4"/><circle cx="4" cy="20" r="2"/>',
    elevator: '<path d="m21 16-4 4-4-4"/><path d="M17 20V4"/><path d="m3 8 4-4 4 4"/><path d="M7 4v16"/>',
    users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><path d="M16 3.128a4 4 0 0 1 0 7.744"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><circle cx="9" cy="7" r="4"/>',
    calendar: '<path d="M8 2v3"/><path d="M16 2v3"/><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/>',
    calendarPlus: '<path d="M16 18h6"/><path d="M16 2v3"/><path d="M19 15v6"/><path d="M21 11.5V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h8.3"/><path d="M3 9h18"/><path d="M8 2v3"/>',
    wallet: '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
    back: '<path d="m15 18-6-6 6-6"/>',
    close: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    search: '<path d="m21 21-4.34-4.34"/><circle cx="11" cy="11" r="8"/>',
    sliders: '<path d="M10 5H3"/><path d="M12 19H3"/><path d="M14 3v4"/><path d="M16 17v4"/><path d="M21 12h-9"/><path d="M21 19h-5"/><path d="M21 5h-7"/><path d="M8 10v4"/><path d="M8 12H3"/>',
    plus: '<path d="M5 12h14"></path><path d="M12 5v14"></path>',
    image: '<rect width="18" height="18" x="3" y="3" rx="2" ry="2"></rect><circle cx="9" cy="9" r="2"></circle><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"></path>',
    pin: '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    bed: '<path d="M2 20v-8a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v8"/><path d="M4 10V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4"/><path d="M12 4v6"/><path d="M2 18h20"/>',
    bath: '<path d="M10 4 8 6"/><path d="M17 19v2"/><path d="M2 12h20"/><path d="M7 19v2"/><path d="M9 5 7.621 3.621A2.121 2.121 0 0 0 4 5v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/>',
    ruler: '<path d="M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.41 2.41 0 0 1 0-3.4l2.6-2.6a2.41 2.41 0 0 1 3.4 0Z"/><path d="m14.5 12.5 2-2"/><path d="m11.5 9.5 2-2"/><path d="m8.5 6.5 2-2"/><path d="m17.5 15.5 2-2"/>',
    wifi: '<path d="M12 20h.01"/><path d="M2 8.82a15 15 0 0 1 20 0"/><path d="M5 12.859a10 10 0 0 1 14 0"/><path d="M8.5 16.429a5 5 0 0 1 7 0"/>',
    waves: '<path d="M2 12q2.5 2 5 0t5 0 5 0 5 0"/><path d="M2 19q2.5 2 5 0t5 0 5 0 5 0"/><path d="M2 5q2.5 2 5 0t5 0 5 0 5 0"/>',
    dumbbell: '<path d="M17.596 12.768a2 2 0 1 0 2.829-2.829l-1.768-1.767a2 2 0 0 0 2.828-2.829l-2.828-2.828a2 2 0 0 0-2.829 2.828l-1.767-1.768a2 2 0 1 0-2.829 2.829z"/><path d="m2.5 21.5 1.4-1.4"/><path d="m20.1 3.9 1.4-1.4"/><path d="M5.343 21.485a2 2 0 1 0 2.829-2.828l1.767 1.768a2 2 0 1 0 2.829-2.829l-6.364-6.364a2 2 0 1 0-2.829 2.829l1.768 1.767a2 2 0 0 0-2.828 2.829z"/><path d="m9.6 14.4 4.8-4.8"/>',
    tag: '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r=".5" fill="currentColor"/>',
    phone: '<path d="M13.832 16.568a1 1 0 0 0 1.213-.303l.355-.465A2 2 0 0 1 17 15h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2A18 18 0 0 1 2 4a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-.8 1.6l-.468.351a1 1 0 0 0-.292 1.233 14 14 0 0 0 6.392 6.384"/>',
    share: '<path d="M12 2v13"/><path d="m16 6-4-4-4 4"/><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/>',
    refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"></path><path d="M21 3v5h-5"></path><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"></path><path d="M8 16H3v5"></path>',
    chevron: '<path d="m9 18 6-6-6-6"></path>',
    lock: '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    link: '<path d="m11 6 1.5-1.5a5 5 0 0 1 8.415 3.51A5 5 0 0 1 19.5 11.5L18 13"/><path d="m13 18-1.5 1.5a5 5 0 0 1-8.415-3.51A5 5 0 0 1 4.5 12.5L6 11"/><path d="m9 15 6-6"/>',
    wrench: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.106-3.105c.32-.322.863-.22.983.218a6 6 0 0 1-8.259 7.057l-7.91 7.91a1 1 0 0 1-2.999-3l7.91-7.91a6 6 0 0 1 7.057-8.259c.438.12.54.662.219.984z"/>',
    pencil: '<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/><path d="m15 5 4 4"/>',
    shop: '<path d="M15 21v-5a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v5"/><path d="M17.774 10.31a1.12 1.12 0 0 0-1.549 0 2.5 2.5 0 0 1-3.451 0 1.12 1.12 0 0 0-1.548 0 2.5 2.5 0 0 1-3.452 0 1.12 1.12 0 0 0-1.549 0 2.5 2.5 0 0 1-3.77-3.248l2.889-4.184A2 2 0 0 1 7 2h10a2 2 0 0 1 1.653.873l2.895 4.192a2.5 2.5 0 0 1-3.774 3.244"/><path d="M4 10.95V19a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8.05"/>',
    houseCheck: '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    user: '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle>',
    userPlus: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="19" x2="19" y1="8" y2="14"/><line x1="22" x2="16" y1="11" y2="11"/>',
    help: '<circle cx="12" cy="12" r="10"/><path d="M9 9.5a3 2.5 0 0 1 6 0c0 2-2 2-3 3.5"/><path d="M12 17h.01"/>',
    doc: '<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/><path d="M14 2v5a1 1 0 0 0 1 1h5"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"></path><path d="M12 9v4"></path><path d="M12 17h.01"></path>',
    area: '<path d="M15 3h6v6"/><path d="m21 3-7 7"/><path d="m3 21 7-7"/><path d="M9 21H3v-6"/>',
    camera: '<path d="M13.997 4a2 2 0 0 1 1.76 1.05l.486.9A2 2 0 0 0 18.003 7H20a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2h1.997a2 2 0 0 0 1.759-1.048l.489-.904A2 2 0 0 1 10.004 4z"/><circle cx="12" cy="13" r="3"/>',
    nodes: '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" x2="15.42" y1="13.51" y2="17.49"/><line x1="15.41" x2="8.59" y1="6.51" y2="10.49"/>',
    grid: '<rect width="7" height="7" x="3" y="3" rx="1"/><rect width="7" height="7" x="14" y="3" rx="1"/><rect width="7" height="7" x="14" y="14" rx="1"/><rect width="7" height="7" x="3" y="14" rx="1"/>',
    card: '<rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" x2="22" y1="10" y2="10"/><path d="M6 14h2"/>',
    sofa: '<path d="M20 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3"/><path d="M2 16a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a2 2 0 0 0-4 0v1.5a.5.5 0 0 1-.5.5h-11a.5.5 0 0 1-.5-.5V11a2 2 0 0 0-4 0z"/><path d="M4 18v2"/><path d="M20 18v2"/><path d="M12 4v9"/>',
    stairs: '<path d="M4 16v-2.38C4 11.5 2.97 10.5 3 8c.03-2.72 1.49-6 4.5-6C9.37 2 10 3.8 10 5.5c0 3.11-2 5.66-2 8.68V16a2 2 0 1 1-4 0"/><path d="M20 20v-2.38c0-2.12 1.03-3.12 1-5.62-.03-2.72-1.49-6-4.5-6C14.63 6 14 7.8 14 9.5c0 3.11 2 5.66 2 8.68V20a2 2 0 1 0 4 0"/><path d="M16 17h4"/><path d="M4 13h4"/>',
    eye: '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/>',
    clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    bell: '<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
    chart: '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    settings: '<path d="M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915"/><circle cx="12" cy="12" r="3"/>',
    timer: '<path d="M5 22h14"/><path d="M5 2h14"/><path d="M17 22v-4.172a2 2 0 0 0-.586-1.414L12 12l-4.414 4.414A2 2 0 0 0 7 17.828V22"/><path d="M7 2v4.172a2 2 0 0 0 .586 1.414L12 12l4.414-4.414A2 2 0 0 0 17 6.172V2"/>',
    send: '<path d="M10.03 15.76a3 3 0 0 0-1.8-1.8l-5.71-2.08a1 1 0 0 1 .1-1.8l17-7a1 1 0 0 1 1.3 1.3l-7 17a1 1 0 0 1-1.86-.04z"/><path d="M20.7 3.3 9.34 14.66"/>',
    moon: '<path d="M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401"/>',
    mailPlus: '<path d="M22 13V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v12c0 1.1.9 2 2 2h8"></path><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"></path><path d="M19 16v6M16 19h6"></path>',
    clipboard: '<rect width="8" height="4" x="8" y="2" rx="1" ry="1"></rect><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"></path><path d="M12 11h4M12 16h4M8 11h.01M8 16h.01"></path>',
    target: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    listPlus: '<path d="M16 5H3"/><path d="M11 12H3"/><path d="M16 19H3"/><path d="M18 9v6"/><path d="M21 12h-6"/>',
    circleDollar: '<circle cx="12" cy="12" r="10"/><path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8"/><path d="M12 18V6"/>',
    percent: '<line x1="19" x2="5" y1="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
    calendarClock: '<path d="M16 2v3"/><path d="M17 15.5v1.7l1 .625"/><path d="M21 8.936V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h3.935"/><path d="M3 9h9.873"/><path d="M8 2v3"/><circle cx="17" cy="17" r="5"/>',
    landmark: '<path d="M10 18v-7"/><path d="M11.119 2.205a2 2 0 0 1 1.762 0l7.84 3.846A.5.5 0 0 1 20.5 7h-17a.5.5 0 0 1-.22-.949z"/><path d="M14 18v-7"/><path d="M18 18v-7"/><path d="M3 22h18"/><path d="M6 18v-7"/>',
    smartphone: '<rect x="6" y="2" width="12" height="20" rx="2" ry="2"/><path d="M12 18h.01"/>',
    flask: '<path d="M14 2v6a2 2 0 0 0 .245.96l5.51 10.08A2 2 0 0 1 18 22H6a2 2 0 0 1-1.755-2.96l5.51-10.08A2 2 0 0 0 10 8V2"/><path d="M6.453 15h11.094"/><path d="M8.5 2h7"/>',
    crown: '<path d="M11.562 3.266a.5.5 0 0 1 .876 0L15.39 8.87a1 1 0 0 0 1.516.294L21.183 5.5a.5.5 0 0 1 .798.519l-2.834 10.246a1 1 0 0 1-.956.734H5.81a1 1 0 0 1-.957-.734L2.02 6.02a.5.5 0 0 1 .798-.519l4.276 3.664a1 1 0 0 0 1.516-.294z"/><path d="M5 21h14"/>',
    userCheck: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="m16 11 2 2 4-4"></path>',
    languages: '<path d="m5 8 6 6"/><path d="m4 14 6-6 2-3"/><path d="M2 5h12"/><path d="M7 2h1"/><path d="m22 22-5-10-5 10"/><path d="M14 18h6"/>',
    scanText: '<path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><path d="M7 8h8"/><path d="M7 12h10"/><path d="M7 16h6"/>',
    /* messageCircle = Lucide 1.89.0 "message-circle" nguyên bản (ISC); thay bản vẽ tay lệch (Khanh 10/12/2026) */
    messageCircle: '<path d="M2.992 16.342a2 2 0 0 1 .094 1.167l-1.065 3.29a1 1 0 0 0 1.236 1.168l3.413-.998a2 2 0 0 1 1.099.092 10 10 0 1 0-4.777-4.719"></path>',
    gauge: '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    globe: '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>'
    ,bookmark: '<path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/>'   /* BOOKMARK3 12/12: Luu = dau trang, giong /m/ va /s/ */
    ,heart: '<path d="M2 9.5a5.5 5.5 0 0 1 9.591-3.676.56.56 0 0 0 .818 0A5.49 5.49 0 0 1 22 9.5c0 2.29-1.5 4-3 5.5l-5.492 5.313a2 2 0 0 1-3 .019L5 15c-1.5-1.5-3-3.2-3-5.5"/>'
    ,settingsHub: '<path d="M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915"/><circle cx="12" cy="12" r="3"/>'
    ,whatsapp: '<path d="M21 11.5a8.4 8.4 0 0 1-12.4 7.4L3 21l1.7-4.9A8.4 8.4 0 1 1 21 11.5Z"></path><g transform="translate(6.6 6.1) scale(0.45)" stroke-width="3.6"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"></path></g>'
    ,zalo: '<path d="M7 3.5h10a5 5 0 0 1 5 5v5a5 5 0 0 1-5 5h-7.5L4 21.5v-4.2A5 5 0 0 1 2 13.5v-5a5 5 0 0 1 5-5Z"></path><g stroke-width="1.4"><path d="M5 8.4h3.4L5 13.6h3.6"></path><path d="M13.4 10.2v3.4"></path><circle cx="11.5" cy="11.9" r="1.7"></circle><path d="M15.6 8.2v5.4"></path><circle cx="18.6" cy="11.9" r="1.7"></circle></g>'
    ,zap: '<path d="M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z"/>'
    ,spark: '<path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/><path d="M20 2v4"/><path d="M22 4h-4"/><circle cx="4" cy="20" r="2"/>'
    ,swap: '<path d="M8 3 4 7l4 4"></path><path d="M4 7h16"></path><path d="m16 21 4-4-4-4"></path><path d="M20 17H4"></path>'
    ,book: '<path d="M12 5v16"/><path d="M20.001 19A2 2 0 0 0 22 17V5a2 2 0 0 0-1.999-2L16 3.002A5 5 0 0 0 12 5a5 5 0 0 0-4-2H4a2 2 0 0 0-2 2v12a2 2 0 0 0 1.999 2H8a5 5 0 0 1 4 2 5 5 0 0 1 4-2z"/>'
    ,cpuCoin: '<path d="M12 20v2"/><path d="M12 2v2"/><path d="M17 20v2"/><path d="M17 2v2"/><path d="M2 12h2"/><path d="M2 17h2"/><path d="M2 7h2"/><path d="M20 12h2"/><path d="M20 17h2"/><path d="M20 7h2"/><path d="M7 20v2"/><path d="M7 2v2"/><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="8" y="8" width="8" height="8" rx="1"/>'
    ,cpuClock: '<path d="M12 20v2"/><path d="M12 2v2"/><path d="M17 20v2"/><path d="M17 2v2"/><path d="M2 12h2"/><path d="M2 17h2"/><path d="M2 7h2"/><path d="M20 12h2"/><path d="M20 17h2"/><path d="M20 7h2"/><path d="M7 20v2"/><path d="M7 2v2"/><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="8" y="8" width="8" height="8" rx="1"/>'
  };
  var ICON = {};
  Object.keys(P).forEach(function (k) {
    ICON[k] = function (size, extra) { return svg(P[k], size || 16, extra); };
  });
  ICON.imageThin = function () { return svg(P.image, 30).replace('stroke-width="2"', 'stroke-width="1.75"'); };

  /** Giữ chữ ký cũ: 'ok' = báo thành công, còn lại = chạm nút. Rung thật nằm ở platform.js. */
  function haptic(kind) {
    var h = PF().haptic;
    if (kind === 'ok') h.success(); else if (kind === 'select') h.select(); else if (kind === 'err') h.error(); else h.tap();
  }

  /* Mọi lỗi đi từ api2.js qua giao diện đều phải qua bảng này. error_vi hợp lệ
   * của máy chủ được ưu tiên để bot và web hiển thị cùng một lời từ chối; mã
   * thô hoặc HTTP nnn luôn rơi về câu cố định bên dưới. */
  var ADDRESS = 'bạn';
  function setAddress(word) { ADDRESS = String(word); }
  function address() { return ADDRESS; }

  var ERROR_TEXT = {
    network: `Không kết nối được máy chủ, __ADDRESS__ kiểm tra mạng rồi thử lại giúp em nhé.`,
    timeout: `Máy chủ phản hồi hơi lâu, __ADDRESS__ thử lại giúp em nhé.`,
    tier_required: `Tính năng này cần nâng cấp gói, __ADDRESS__ xem các gói rồi thử lại nhé.`,
    not_found: `Không tìm thấy dữ liệu, __ADDRESS__ kiểm tra lại rồi thử lại giúp em nhé.`,
    invalid_status: `Trạng thái hiện tại không phù hợp, __ADDRESS__ tải lại trang rồi thử lại nhé.`,
    bad_request: `Thông tin gửi lên chưa đúng, __ADDRESS__ kiểm tra lại rồi thử lại giúp em nhé.`,
    bad_field: `Có thông tin chưa hợp lệ, __ADDRESS__ kiểm tra lại các ô được đánh dấu nhé.`,
    required: `__ADDRESS__ bổ sung thông tin còn thiếu rồi thử lại giúp em nhé.`,
    duplicate_client: `Khách này có thể đã có hồ sơ, __ADDRESS__ mở hồ sơ hiện có hoặc chọn tạo mới nhé.`,
    duplicate_deal: `Deal này có thể đã được ghi rồi, __ADDRESS__ kiểm tra danh sách deal nhé.`,
    possible_duplicate: `Tin này có thể trùng với tin đã có, __ADDRESS__ kiểm tra tin được gợi ý rồi chọn cách xử lý nhé.`,
    rate_limited: `__ADDRESS__ thao tác hơi nhanh, chờ một chút rồi thử lại giúp em nhé.`,
    trial_exhausted: `Lượt dùng thử đã hết, __ADDRESS__ xem các gói để tiếp tục nhé.`,
    not_upgrade: `Gói đã chọn không cao hơn gói hiện tại, __ADDRESS__ chọn lại giúp em nhé.`,
    pending_exists: `Yêu cầu trước đang chờ duyệt, __ADDRESS__ đợi kết quả giúp em nhé.`,
    bad_tier: `Gói được chọn chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé.`,
    use_cancel: `__ADDRESS__ dùng nút Hủy khách để xác nhận nhé.`,
    client_cancelled: `Khách đã hủy, __ADDRESS__ mở lại khách trước rồi thử lại nhé.`,
    not_cancelled: 'Khách chưa ở trạng thái đã hủy nên chưa thể mở lại nhé.',
    in_progress: `Lần gửi trước còn đang xử lý, __ADDRESS__ đợi vài giây rồi thử lại nhé.`,
    empty: `Nội dung đang trống, __ADDRESS__ bổ sung rồi thử lại giúp em nhé.`,
    bad_text: `Nội dung chưa hợp lệ, __ADDRESS__ kiểm tra lại rồi thử lại giúp em nhé.`,
    bad_kind: `Loại yêu cầu chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé.`,
    no_fields: `Chưa có thông tin thay đổi, __ADDRESS__ nhập ít nhất một mục nhé.`,
    no_eligible: `Chưa có căn phù hợp, __ADDRESS__ chọn căn khác rồi thử lại nhé.`,
    no_slot: `Suất đề xuất đã hết, __ADDRESS__ chọn yêu cầu khác giúp em nhé.`,
    propose_cooldown: `__ADDRESS__ đang bị hạn chế gửi đề xuất, __ADDRESS__ thử lại sau nhé.`,
    expired: `Yêu cầu này đã hết hạn, __ADDRESS__ mở yêu cầu mới giúp em nhé.`,
    closed: `Yêu cầu này đã đóng, __ADDRESS__ chọn yêu cầu khác giúp em nhé.`,
    stale: `Thông tin căn không còn mới, __ADDRESS__ tải lại danh sách rồi thử lại nhé.`,
    no_valid_listings: `Chưa có tin hợp lệ để gửi, __ADDRESS__ chọn căn khác giúp em nhé.`,
    too_many: `__ADDRESS__ giảm số căn xuống rồi thử lại giúp em nhé.`,
    no_photo: `Căn cần có ảnh, __ADDRESS__ bổ sung ảnh rồi thử lại nhé.`,
    bad_lang: `Ngôn ngữ bài đăng chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé.`,
    generation_failed: `Chưa tạo được bài đăng, __ADDRESS__ thử lại sau ít phút nhé.`,
    limit_reached: `__ADDRESS__ đã đạt giới hạn, xóa bớt mục cũ rồi thử lại nhé.`,
    deal_paid: 'Deal đã trả phí sàn nên chưa thể sửa hoặc xóa nhé.',
    bill_pending: `Bill đang chờ admin duyệt, __ADDRESS__ đợi rồi thử lại nhé.`,
    nothing_to_change: `Chưa có thay đổi để lưu, __ADDRESS__ kiểm tra lại giúp em nhé.`,
    bad_amount: `Số tiền chưa hợp lệ, __ADDRESS__ kiểm tra lại rồi thử lại nhé.`,
    bad_month: `Tháng chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé.`,
    unknown_feature: `Tính năng chưa được hỗ trợ, __ADDRESS__ thử lại sau giúp em nhé.`,
    forbidden: `__ADDRESS__ không có quyền thực hiện thao tác này.`,
    not_admin: 'Thao tác này chỉ dành cho quản trị viên.',
    bad_scope: `Phạm vi xem chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé.`,
    unknown_pref: `Mục cài đặt chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé.`,
    duplicate_field: `Thông tin bị trùng, __ADDRESS__ kiểm tra lại rồi thử lại nhé.`,
    bad_date: `Ngày chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé.`,
    bad_time: `Giờ hẹn chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé.`,
    too_many_listings: `__ADDRESS__ chọn tối đa 3 căn cho một lịch xem nhé.`,
    viewing_closed: `Lịch xem đã đóng, __ADDRESS__ chọn lịch khác giúp em nhé.`,
    not_pending: 'Lịch xem không còn chờ xác nhận nữa nhé.',
    feedback_bad_type: `Phản hồi phải ở dạng văn bản, __ADDRESS__ kiểm tra lại nhé.`,
    feedback_too_long: `Phản hồi hơi dài, __ADDRESS__ rút gọn giúp em nhé.`,
    feedback_foreign_listing: `Căn này không thuộc lịch xem, __ADDRESS__ kiểm tra lại nhé.`,
    client_match: `Có thể đã có hồ sơ khách phù hợp, __ADDRESS__ chọn hồ sơ đó nhé.`,
    client_profile_required: `__ADDRESS__ tạo hồ sơ khách trước rồi thử lại nhé.`,
    bad_duplicate_action: `Cách xử lý tin trùng chưa hợp lệ, __ADDRESS__ chọn lại nhé.`,
    linked_duplicate: `Tin đã liên kết với tin trùng, __ADDRESS__ kiểm tra lại danh sách nhé.`,
    missing_info: `Còn thông tin cần bổ sung, __ADDRESS__ hoàn thiện rồi thử lại nhé.`,
    bad_transition: `Trạng thái không thể chuyển như yêu cầu, __ADDRESS__ tải lại rồi thử lại nhé.`,
    bad_value: `Giá trị chưa hợp lệ, __ADDRESS__ kiểm tra lại rồi thử lại nhé.`,
    bad_outcome: `Kết quả chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé.`,
    too_far: `Thời gian chọn quá xa, __ADDRESS__ chọn ngày gần hơn giúp em nhé.`,
    not_a_number: `Giá trị phải là số, __ADDRESS__ kiểm tra lại giúp em nhé.`,
    not_allowed: `Giá trị này chưa được hỗ trợ, __ADDRESS__ chọn lại giúp em nhé.`,
    invalid_choice: `Lựa chọn chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé.`
    ,not_an_integer: `Giá trị phải là số nguyên, __ADDRESS__ kiểm tra lại giúp em nhé.`
    ,min_gt_max: `Mức tối thiểu đang lớn hơn mức tối đa, __ADDRESS__ kiểm tra lại nhé.`
    ,must_be_positive: `Giá trị phải lớn hơn 0, __ADDRESS__ kiểm tra lại nhé.`
    ,not_in_catalog: `Lựa chọn chưa có trong danh mục, __ADDRESS__ chọn lại giúp em nhé.`
    ,not_an_object: `Dữ liệu gửi lên chưa đúng, __ADDRESS__ kiểm tra lại giúp em nhé.`
    ,price_maybe_millions: `Số tiền có vẻ chưa đúng đơn vị, __ADDRESS__ kiểm tra lại nhé.`
    ,unknown_field: `Có trường thông tin chưa được hỗ trợ, __ADDRESS__ kiểm tra lại nhé.`
    ,use_notes_route: `__ADDRESS__ dùng mục ghi chú riêng để lưu nội dung này nhé.`
    ,bad_type: `Kiểu dữ liệu chưa đúng, __ADDRESS__ kiểm tra lại giúp em nhé.`
    ,not_a_boolean: `Giá trị bật/tắt chưa đúng, __ADDRESS__ chọn lại giúp em nhé.`
    ,not_a_list: `Danh sách gửi lên chưa đúng, __ADDRESS__ kiểm tra lại giúp em nhé.`
    ,not_a_list_of_ids: `Danh sách lựa chọn chưa đúng, __ADDRESS__ chọn lại giúp em nhé.`
    ,not_epoch_seconds: `Thời gian chưa đúng, __ADDRESS__ chọn lại giúp em nhé.`
    ,out_of_range: `Giá trị nằm ngoài khoảng cho phép, __ADDRESS__ kiểm tra lại nhé.`
    ,bad_phone: `Số điện thoại chưa đúng, __ADDRESS__ kiểm tra lại nhé.`
    ,invalid: `Thông tin chưa hợp lệ, __ADDRESS__ kiểm tra lại nhé.`
    ,too_large: `Ảnh vượt quá 10 MB, __ADDRESS__ chọn ảnh nhỏ hơn giúp em nhé.`
    ,unsupported_media_type: `__ADDRESS__ chọn ảnh JPEG, PNG hoặc WebP giúp em nhé.`
    // webapp/server.py:464-674, webapp/api.py:476
    ,unauthorized: `Phiên đăng nhập không hợp lệ, __ADDRESS__ mở lại Mini App từ bot giúp em nhé.`
    ,server_error: `Máy chủ đang gặp trục trặc, __ADDRESS__ thử lại sau ít phút giúp em nhé.`
    ,key_reused: `Yêu cầu này đã được gửi trước đó, __ADDRESS__ tải lại danh sách để kiểm tra nhé.`
    ,idempotency_key_required: `Yêu cầu cần mã gửi lại an toàn, __ADDRESS__ thử lại giúp em nhé.`
    ,bad_json: `Dữ liệu gửi lên chưa đúng định dạng, __ADDRESS__ kiểm tra rồi thử lại nhé.`
    ,body_must_be_object: `Dữ liệu gửi lên chưa đúng, __ADDRESS__ kiểm tra lại rồi thử lại nhé.`
    ,bad_content_length: `Kích thước dữ liệu chưa đúng, __ADDRESS__ thử lại với nội dung ngắn hơn nhé.`
    ,empty_photo: `Ảnh không có dữ liệu, __ADDRESS__ chọn lại ảnh rồi thử lại nhé.`
    ,incomplete_body: `Ảnh chưa được tải lên đầy đủ, __ADDRESS__ chọn lại ảnh rồi thử lại nhé.`
    ,invalid_image: `Ảnh chưa hợp lệ, __ADDRESS__ chọn ảnh JPEG, PNG hoặc WebP nhé.`
    ,photo_store_failed: `Chưa lưu được ảnh, __ADDRESS__ thử lại sau ít phút nhé.`
    ,photo_not_found: `Không tìm thấy ảnh, __ADDRESS__ chọn lại ảnh rồi thử lại nhé.`
    // db/match.py:755-892
    ,banned: `__ADDRESS__ đang bị hạn chế gửi đề xuất, __ADDRESS__ thử lại sau nhé.`
    ,debt: `__ADDRESS__ còn phí sàn chưa thanh toán, __ADDRESS__ xử lý công nợ trước rồi thử lại nhé.`
    ,own: `Đây là yêu cầu của __ADDRESS__, __ADDRESS__ chọn yêu cầu của khách khác nhé.`
    ,no_inventory: `__ADDRESS__ chưa có tin đăng phù hợp với yêu cầu này, __ADDRESS__ kiểm tra lại danh sách căn cho thuê nhé.`
    // webapp/api.py:476 and validation rules used by webapp/api.py
    ,not_an_id: `Mã chưa đúng, __ADDRESS__ kiểm tra lại giúp em nhé.`
    ,legacy_status: `Trạng thái cũ không còn được hỗ trợ, __ADDRESS__ tải lại rồi thử lại nhé.`
    ,in_the_past: `Thời gian đã qua, __ADDRESS__ chọn thời gian sắp tới nhé.`
    ,too_long: `Nội dung hơi dài, __ADDRESS__ rút gọn giúp em nhé.`
    ,unknown_placeholder: `Có chỗ trống chưa được hỗ trợ, __ADDRESS__ chọn nhãn bên dưới nhé.`
  };
  var UNKNOWN_ERROR = `Có lỗi, __ADDRESS__ thử lại giúp em nhé.`;
  function addressText(text, o) {
    var raw = LANG === 'en' ? 'you' : String(address());   /* BROKER-EN: cau dich qua T(), xung ho tieng Anh la "you" */
    return String(T(text, o)).replace(/__ADDRESS__/g, function (_, offset, whole) {
      var before = whole.slice(0, offset);
      var startsSentence = !before || /[.!?]\s*$/.test(before);
      var lower = raw.toLocaleLowerCase('vi');
      return startsSentence ? lower.charAt(0).toLocaleUpperCase('vi') + lower.substring(1) : lower;
    });
  }
  function sessionExpiredText(e) {
    var bot = PF().botUsername ? PF().botUsername() : '';
    var text = addressText(T('Phiên đã hết hạn, __ADDRESS__ đóng ứng dụng rồi mở lại từ bot{bot}.', { bot: bot ? ' @' + bot : '' }));
    if (e && e.data && e.data.dev && PF().authMode() === 'none') {
      text += '\n' + T('Khi thử trên máy, thêm ?demo=1&broker_id=… vào địa chỉ.');
    }
    return text;
  }
  var STATUS_TPL = { missing_info: 'Tin còn thiếu thông tin bắt buộc, __ADDRESS__ bổ sung giúp em nhé.',
    debt_overdue: 'Em chưa đăng lại tin này được: __ADDRESS__ còn phí quá {n} ngày chưa thanh toán. Thanh toán xong, em đăng tiếp.' };
  function errorText(e) {
    e = e || {};
    if (e.code === 'avail_cancelled') return '';     /* AVAIL L3: đóng tấm hỏi «còn trống?» không phải lỗi */
    if (e.status === 401) return sessionExpiredText(e);
    if (e.code === 'timeout' || e.timeout || e.status === 408 || e.status === 504) return addressText(ERROR_TEXT.timeout);
    if (e.status === 0 || e.code === 'network') return addressText(ERROR_TEXT.network);
    var d = e.data || {};
    /* BROKER-EN: cau may chu da ghep dai tu (khong tra bang duoc): dung khuon co dinh theo ma loi. */
    var tpl = LANG === 'en' ? STATUS_TPL[d.error] : '';
    if (tpl) return addressText(tpl, { n: d.grace_days != null ? d.grace_days : 7 });   /* DEBTDAYS: so ngay an han song tu may chu */
    var serverText = d.error_vi;
    if (typeof serverText === 'string' && serverText.trim() &&
        !/^[a-z]+_[a-z_0-9]*\b/.test(serverText.trim()) &&
        !/^HTTP\s+\d+\b/i.test(serverText.trim())) { serverText = sv(serverText); return serverText; }   /* BROKER-EN: dich cau may chu; giu 'return serverText;' cho pha thu cua test_v2_errors */
    if (e.status === 413) return addressText(ERROR_TEXT.too_large);
    if (e.status === 415) return addressText(ERROR_TEXT.unsupported_media_type);
    if (e.status === 500 || e.status === 502 || e.status === 503) return addressText(ERROR_TEXT.server_error);
    var reason = d.reason;
    return addressText(ERROR_TEXT[reason] || ERROR_TEXT[e.code || d.error || d.kind] || UNKNOWN_ERROR);
  }

  var toastTimer = null;
  function toast(msg) {
    if (!msg) return;
    var el = doc.getElementById('toast');
    if (!el) { el = doc.createElement('div'); el.id = 'toast'; el.className = 'toast'; el.setAttribute('role', 'status'); doc.body.appendChild(el); }
    el.textContent = msg; el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.hidden = true; }, 3200);
  }

  /** Thanh tên trang do router đặt trên mọi màn con.  Router giữ quyền cập
   * nhật tên sau khi dữ liệu chi tiết tải xong. */
  function pageHeader(title) {
    return '<header class="tn-page-header" data-page-header><span class="tn-page-header__title" data-page-title>' + esc(title) + '</span></header>';
  }

  /* HEADBRAND 13/12: logo that (landing/static/favicon.svg), dung chung cho dai thuong hieu trang chinh (hs-logo) va dai tren moi man (tn-page-header__logo). Mau qua token. */
  function brandLogo(size, cls) {
    size = size || 26;
    return '<svg class="' + (cls || 'hs-logo') + '" width="' + size + '" height="' + size + '" viewBox="0 0 64 64" role="img" aria-label="TrueNest"><rect width="64" height="64" rx="16" fill="var(--b-primary)"/>' +
      '<g transform="translate(32 32) scale(0.904) translate(-32 -32)" fill="none" stroke="var(--b-on-primary)" stroke-linecap="round" stroke-linejoin="round">' +
      '<path d="M12 22 L32 8 L52 22" stroke-width="5.5"/><path d="M14.1 32.5 Q32 37.5 49.9 32.5" stroke-width="4.5"/>' +
      '<path d="M16.2 43 Q32 48 47.8 43" stroke-width="4.5" opacity=".82"/><path d="M18.3 53.5 Q32 58.5 45.7 53.5" stroke-width="4.5" opacity=".64"/></g></svg>';
  }

  /** Mở hộp thoại dưới. build(contentEl, api) điền nội dung. Trả về { close }. */
  function sheet(title, build) {
    var scrim = doc.createElement('div');
    scrim.className = 'scrim';
    var box = doc.createElement('div');
    box.className = 'sheet'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', title);
    box.innerHTML = '<div class="sheet__head"><h2>' + esc(title) + '</h2><button type="button" class="icon-btn" aria-label="Đóng">' + ICON.close(18) + '</button></div><div class="sheet__body"></div>';
    scrim.appendChild(box); doc.body.appendChild(scrim);
    var prevFocus = doc.activeElement;
    function close() {
      doc.removeEventListener('keydown', onKey);
      if (scrim.parentNode) scrim.parentNode.removeChild(scrim);
      if (prevFocus && prevFocus.focus) { try { prevFocus.focus(); } catch (e) { /* bỏ qua */ } }
    }
    function onKey(e) { if (e.key === 'Escape') close(); }
    doc.addEventListener('keydown', onKey);
    scrim.addEventListener('click', function (e) { if (e.target === scrim) close(); });
    box.querySelector('.icon-btn').addEventListener('click', close);
    var api = { close: close, box: box };
    build(box.querySelector('.sheet__body'), api);
    var first = box.querySelector('input,select,button.btn');
    if (first) { try { first.focus(); } catch (e) { /* bỏ qua */ } }
    return api;
  }

  function pageOf(el) {
    while (el && !(el.tagName === 'SECTION' && (' ' + el.className + ' ').indexOf(' view ') >= 0)) el = el.parentNode;
    return el;
  }
  function version() { return root.TrueNestAPI && root.TrueNestAPI.writeVersion ? root.TrueNestAPI.writeVersion() : 0; }
  /** Register a display loader with its mounted router page.  `reload(true)`
   * must retain current content; the router only calls it after a write. */
  function watch(el, reload, canRefresh) {
    var page = pageOf(el), seen = -1;
    var entry = {
      reload: function (quiet) {
        var started = version();
        /* Đánh dấu lượt tải đã bắt đầu trước khi router gọi reloadStale lúc
           vừa show route. Nếu không, seen=-1 khiến một reload yên lặng chạy
           đè lượt tải đầu: 403 sau đó chỉ toast và để lại skeleton. */
        seen = started;
        return Promise.resolve(reload(!!quiet)).then(function () { seen = started; }, function () {});
      },
      stale: function () { return seen < version(); },
      reloadIfStale: function () {
        if (entry.stale() && (!canRefresh || canRefresh())) return entry.reload(true);
      }
    };
    if (page) (page.__tnLoaders || (page.__tnLoaders = [])).push(entry);
    return entry;
  }
  /** SWIPEFIX 2.3: set el.innerHTML only when it differs from the last html set
   *  through here; returns true when the DOM was touched. */
  function setHtml(el, html) {
    if (el.__tnHtml === html) return false;
    el.innerHTML = html; el.__tnHtml = html;
    return true;
  }
  function reloadStale(page) {
    (page && page.__tnLoaders || []).forEach(function (entry) { entry.reloadIfStale(); });
  }

  /** Tải dữ liệu vào el với đủ bốn trạng thái. loader() -> Promise; render(data) -> html ('' = rỗng).
   *  opts: { what, skeletonN, skeletonH, empty (html), onData(data) }. Bấm [data-retry] trong el thì tải lại. */
  function load(el, loader, render, opts) {
    opts = opts || {};
    var seq = 0, lastHtml = null;
    function run(quiet) {
      var my = ++seq;
      var scrollY = root.pageYOffset || 0;
      if (!quiet) el.innerHTML = opts.skeleton || skeleton(opts.skeletonN || 3, opts.skeletonH);
      if (!quiet) lastHtml = null;
      return loader().then(function (data) {
        if (my !== seq) return;
        var html = render(data);
        var next = html || opts.empty || '';
        /* SWIPEFIX 2.3: a quiet reload whose HTML is identical to the last
           paint leaves the DOM alone (no img re-creation, no flash). */
        if (quiet && lastHtml === next) { if (opts.onData) opts.onData(data); return; }
        el.innerHTML = next;
        lastHtml = next;
        if (quiet) root.scrollTo(0, scrollY);
        if (opts.onData) opts.onData(data);
      }, function (e) {
        if (my !== seq) return;
        if (quiet) { toast(errorText(e)); throw e; }
        el.innerHTML = opts.errorHtml ? opts.errorHtml(e) : errorState(e, opts.what, opts.notFound);
        lastHtml = null;
        if (opts.onError) opts.onError(e);
        throw e;
      });
    }
    var fresh = watch(el, run, opts.canRefresh);
    el.addEventListener('click', function (ev) { if (ev.target.closest('[data-retry]')) { ev.stopPropagation(); haptic(); fresh.reload(false); } });
    /* Lần tải đầu chạy nền khi route vừa dựng. `run` đã vẽ trạng thái lỗi
       vào el; nuốt rejection này để một khối phụ không tạo lỗi Promise toàn trang. */
    fresh.reload(false).catch(function () {});
    return { reload: function () { return fresh.reload(false); }, reloadQuietly: function () { return fresh.reload(true); }, reloadIfStale: fresh.reloadIfStale };
  }

  /** Bấm [data-call] trong el thì gọi số (một lần cho mỗi el). */
  function bindCalls(el) {
    el.addEventListener('click', function (e) {
      var b = e.target.closest('[data-call]'); if (!b) return;
      PF().haptic.tap();
      if (!callPhone(b.getAttribute('data-call'))) toast('Không có số điện thoại');
    });
  }

  function callPhone(phone) { return PF().openTel(phone); }

  /* ---------- bốn trạng thái: tải / rỗng / lỗi mạng / hết phiên (401) ---------- */
  function skeleton(n, h) {
    var out = '';
    for (var i = 0; i < (n || 3); i++) out += '<div class="skel"' + (h ? ' style="height:' + h + 'px"' : '') + '></div>';
    return '<div class="skels" role="status" aria-label="' + esc(T('Đang tải')) + '">' + out + '</div>';
  }
  function msg(iconName, title, text, actionHtml, role) {
    return '<div class="msg"' + (role ? ' role="' + role + '"' : '') + '>' + ICON[iconName](40) + '<h3>' + esc(title) + '</h3>' +
      (text ? '<p>' + text + '</p>' : '') + (actionHtml || '') + '</div>';
  }
  /** Lỗi tải: 401 thì hướng dẫn mở lại từ bot, KHÔNG có nút Thử lại (initData cố định nên gọi lại vẫn 401). */
  var NOT_FOUND_KINDS = {
    listings: { title: 'căn này', href: '/listings', label: 'Về danh sách căn' },
    clients: { title: 'khách này', href: '/clients', label: 'Về danh sách khách' },
    deals: { title: 'deal này', href: '/deals', label: 'Về danh sách hoa hồng' },
    xbroker: { title: 'yêu cầu này', href: '/xbroker', label: 'Về danh sách yêu cầu' },
    templates: { title: 'mẫu này', href: '/tools/templates', label: 'Về danh sách mẫu' },
    hub: { title: 'mục này', href: '/', label: 'Về trang chính' }
  };
  function notFoundState(list) {
    var kind = NOT_FOUND_KINDS[list] || NOT_FOUND_KINDS.hub;
    return msg('search', T('Không tìm thấy ' + kind.title),
      esc(T('Mục này có thể đã bị xóa hoặc không thuộc tài khoản đang đăng nhập.')),
      '<a class="tn-btn tn-btn--soft" href="/v2' + kind.href + '" data-go="' + kind.href + '">' + esc(T(kind.label)) + '</a>', 'alert');
  }
  function errorState(e, what, notFound) {
    if (e && e.status === 401) {
      return msg('lock', T('Phiên đã hết hạn'), esc(sessionExpiredText(e)), '', 'alert');
    }
    if (isTier(e)) return tierPrompt(e);
    if (e && e.status === 404) return notFoundState(notFound);
    return msg('alert', T('Không tải được {what}', { what: T(what || 'dữ liệu') }), esc(errorText(e)),
      '<button type="button" class="add add--quiet" data-retry>' + ICON.refresh(16) + esc(T('Thử lại')) + '</button>', 'alert');
  }
  function emptyState(iconName, title, text, actionHtml) { return msg(iconName, title, esc(text || ''), actionHtml); }

  /** Máy chủ từ chối vì gói chưa đủ: 403 { error:'tier_required', error_vi, required_tier } (bài đăng đa ngôn ngữ trả 400 cùng mã). */
  function isTier(e) { return !!e && e.code === 'tier_required'; }
  var TIER_NAME = { premium: 'Premium' };
  /** Khối mời nâng cấp: câu của máy chủ (error_vi) nguyên văn, kèm nút sang Nâng cấp gói. */
  function tierPrompt(e) {
    var d = (e && e.data) || {}, need = TIER_NAME[d.required_tier] || '';
    return msg('lock', need ? T('Cần gói {plan}', { plan: need }) : T('Cần nâng cấp gói'), esc(errorText(e)),
      '<a class="tn-btn" href="/v2/profile/upgrade" data-go="/profile/upgrade">' + ICON.tag(16) + esc(T('Xem các gói')) + '</a>', 'alert');
  }

  /* ===================================================================================================
   * Thành phần dùng chung theo mẫu 3 (UI/mock3-*.html). Chỉ dựng HTML; màu đi qua var() ở app2.css.
   * Bộ 6 màu nhấn: blue, orange, purple, red, green, teal (tokens.css).
   * ================================================================================================= */
  var ACCS = ['blue', 'orange', 'purple', 'red', 'green', 'teal'];
  function hashStr(s) {
    var h = 0; s = String(s == null ? '' : s);
    for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
    return h;
  }
  /** Màu nhấn chọn cố định theo chuỗi (cùng tên luôn cùng màu). Trả về tên: 'blue'... */
  function accOf(seed) { return ACCS[hashStr(seed) % ACCS.length]; }

  /** Ảnh đại diện chữ cái đầu của tên gọi (từ cuối của họ tên: "Thu Hà" -> "H"). */
  function avatar(name, size) {
    var words = String(name || '').trim().split(/\s+/), named = words.filter(function (word) { return !/^\d+$/.test(word); });
    var last = named[named.length - 1] || words[words.length - 1] || '?';
    var ch = (Array.from(last)[0] || '?').toUpperCase();
    return '<span class="tn-avatar" style="--acc:var(--acc-' + accOf(name) + ');--sz:' + (size || 40) + 'px" aria-hidden="true">' + esc(ch) + '</span>';
  }
  /** Ô icon nền màu. */
  function tile(icon, acc, size, iconSize) {
    size = size || 30;
    return '<span class="tn-tile" style="--acc:var(--acc-' + (acc || 'blue') + ');--sz:' + size + 'px" aria-hidden="true">' + ICON[icon](iconSize || Math.round(size * 0.6)) + '</span>';
  }
  /* CHANLOGO 13/12 (Khanh chon kieu A): logo hang Zalo / WhatsApp / Telegram, o 44px bo 12, nen mau hang (token --brand-*), logo trang.
   * Path = Simple Icons, CC0 1.0 (cung nguon webapp/broker_page_icons.py), tu luu trong ma, khong nap CDN. */
  var BRAND = {
    zalo: ['--brand-zalo', 'Zalo', 'M12.49 10.2722v-.4496h1.3467v6.3218h-.7704a.576.576 0 01-.5763-.5729l-.0006.0005a3.273 3.273 0 01-1.9372.6321c-1.8138 0-3.2844-1.4697-3.2844-3.2823 0-1.8125 1.4706-3.2822 3.2844-3.2822a3.273 3.273 0 011.9372.6321l.0006.0005zM6.9188 7.7896v.205c0 .3823-.051.6944-.2995 1.0605l-.03.0343c-.0542.0615-.1815.206-.2421.2843L2.024 14.8h4.8948v.7682a.5764.5764 0 01-.5767.5761H0v-.3622c0-.4436.1102-.6414.2495-.8476L4.8582 9.23H.1922V7.7896h6.7266zm8.5513 8.3548a.4805.4805 0 01-.4803-.4798v-7.875h1.4416v8.3548H15.47zM20.6934 9.6C22.52 9.6 24 11.0807 24 12.9044c0 1.8252-1.4801 3.306-3.3066 3.306-1.8264 0-3.3066-1.4808-3.3066-3.306 0-1.8237 1.4802-3.3044 3.3066-3.3044zm-10.1412 5.253c1.0675 0 1.9324-.8645 1.9324-1.9312 0-1.065-.865-1.9295-1.9324-1.9295s-1.9324.8644-1.9324 1.9295c0 1.0667.865 1.9312 1.9324 1.9312zm10.1412-.0033c1.0737 0 1.945-.8707 1.945-1.9453 0-1.073-.8713-1.9436-1.945-1.9436-1.0753 0-1.945.8706-1.945 1.9436 0 1.0746.8697 1.9453 1.945 1.9453z'],
    whatsapp: ['--brand-wa', 'WhatsApp', 'M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z'],
    telegram: ['--brand-tg', 'Telegram', 'M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z']
  };
  function brandTile(key, size) {
    var b = BRAND[key]; if (!b) return '';
    size = size || 44;
    return '<span class="tn-brand" data-brand="' + key + '" style="--bc:var(' + b[0] + ');--sz:' + size + 'px" aria-hidden="true"><svg viewBox="0 0 24 24" width="' + Math.round(size * 0.56) + '" height="' + Math.round(size * 0.56) + '" fill="currentColor" focusable="false"><path d="' + b[2] + '"/></svg></span>';
  }
  /** Nhãn trạng thái. key: open | soon | rented | urgent. */
  function pill(label, key, icon) {
    return '<span class="tn-pill tn-s-' + key + '">' + (icon ? ICON[icon](12) : '') + esc(label) + '</span>';
  }
  /** Đầu mục. rightHtml: thường là secLink(). */
  function sec(title, rightHtml) { return '<div class="tn-sec"><span>' + esc(title) + '</span>' + (rightHtml || '') + '</div>'; }
  function secLink(path, label) { return '<a href="/v2' + path + '" data-go="' + esc(path) + '">' + esc(label) + ' ›</a>'; }

  /** Một dòng trong cụm. Icon của dòng luôn là nét đơn sắc; ô màu chỉ dành cho thẻ/stat/avatar. */
  function row(o) {
    var lead = '', cls = 'tn-row', attrs = o.attrs || '';
    if (o.time) { lead = '<span class="tn-tm"><b>' + esc(o.time.t) + '</b><i>' + esc(o.time.s) + '</i></span>'; cls += ' tn-row--time tn-row--plain'; }
    else if (o.avatar) { lead = avatar(o.avatar, 36); cls += ' tn-row--av'; }
    else if (o.brand && BRAND[o.brand]) { lead = brandTile(o.brand, 28); cls += ' tn-row--icon tn-row--brand'; }
    else if (o.icon) { lead = '<span class="tn-row__icon' + (o.danger ? ' is-danger' : '') + '" aria-hidden="true">' + (ICON[o.icon] ? ICON[o.icon](23) : '') + '</span>'; cls += ' tn-row--icon'; }
    else cls += ' tn-row--plain';
    if (o.plain && cls.indexOf('--plain') < 0) cls += ' tn-row--plain';
    var inner = lead + '<span class="tn-row__lb">' + esc(o.label) + (o.sub ? '<span class="tn-row__sub">' + esc(o.sub) + '</span>' : '') + '</span>' +
      (o.pill || '') +
      (o.badge ? '<span class="tn-badge" aria-label="' + esc(o.badge) + ' đang chờ">' + esc(o.badge) + '</span>' : '') +
      (o.val != null && o.val !== '' ? '<span class="tn-row__val"' + (o.valAttrs || '') + '>' + esc(o.val) + '</span>' : '') +
      ((o.to || o.btn || o.chev) ? '<span class="tn-row__chev">' + ICON.chevron(16) + '</span>' : '');
    if (o.to) return '<a class="' + cls + '"' + attrs + ' href="/v2' + o.to + '" data-go="' + esc(o.to) + '">' + inner + '</a>';
    /* o.tip: dòng chỉ mở tooltip (trường thiếu thông tin) — không đi đâu nên không có mũi tên ›; giá trị gạch chân nét đứt. */
    if (o.tip) return '<button type="button" class="' + cls + ' tn-row--tip"' + attrs + ' ' + o.tip + '>' + inner + '</button>';
    if (o.btn) return '<button type="button" class="' + cls + '"' + attrs + ' ' + o.btn + '>' + inner + '</button>';
    return '<div class="' + cls + '"' + attrs + '>' + inner + '</div>';
  }
  function rows(list) { return '<div class="tn-rows">' + list.join('') + '</div>'; }
  /** Dòng điều hướng cấp một của hub. */
  function navRow(o) { o = o || {}; o.nav = true; var h = row(o); return h.replace('tn-row', 'tn-row tn-row--nav'); }

  /** Ô số liệu lớn. o: { to, icon, acc, label, value, hint } */
  function statTile(o) {
    var inner = '<div class="tn-nh">' + tile(o.icon, o.acc, 28, 16) + '<span>' + esc(o.label) + '</span></div><div class="tn-num tn-big">' + esc(o.value) + '</div><div class="tn-hint">' + esc(o.hint || '') + '</div>';
    return o.to ? '<a class="tn-card tn-nt" href="/v2' + o.to + '" data-go="' + esc(o.to) + '">' + inner + '</a>' : '<div class="tn-card tn-nt">' + inner + '</div>';
  }
  /** Lối tắt. o: { to, icon, acc, label } */
  function shortcut(o) {
    return '<a class="tn-card tn-sc" href="/v2' + o.to + '" data-go="' + esc(o.to) + '">' + tile(o.icon, o.acc, 40, 22) + '<span>' + esc(o.label) + '</span></a>';
  }
  /** Lưới thông số có icon. items: [{ icon, acc, label, value }] */
  function specGrid(items) {
    return '<div class="tn-spec">' + items.map(function (x) {
      return '<div class="tn-spec__it">' + tile(x.icon, x.acc, 28, 16) + '<span>' + esc(x.label) + '</span><b>' + esc(x.value) + '</b></div>';
    }).join('') + '</div>';
  }
  /** Chip. o: { on, x(bool: có dấu x), attrs } */
  function chip(label, o) {
    o = o || {};
    return '<button type="button" class="tn-chip' + (o.on ? ' is-on' : '') + '" ' + (o.attrs || '') + '>' + esc(label) + (o.hint ? '<small class="tn-chip__hint">' + esc(o.hint) + '</small>' : '') + (o.x ? ' ' + ICON.close(14) : '') + '</button>';
  }

  /* ---------- biểu đồ nhỏ (SVG nội tuyến) ---------- */
  /** Vòng tròn chia phần. o: { segs:[{key:'open'|'soon'|'rented'|'urgent', v, label}], center, centerLabel, aria } */
  function donut(o) {
    var C = 2 * Math.PI * 38, total = 0, shown = 0, off = 0, arcs = '';
    o.segs.forEach(function (s) { total += s.v; if (s.v > 0) shown++; });
    if (total <= 0) arcs = '<circle class="tn-arc tn-arc--track" cx="44" cy="44" r="38"/>';
    else o.segs.forEach(function (s) {
      if (s.v <= 0) return;
      var len = s.v / total * C, vis = Math.max(len - (shown > 1 ? 2 : 0), 0.5);
      arcs += '<circle class="tn-arc tn-arc--' + s.key + '" cx="44" cy="44" r="38" stroke-dasharray="' + vis.toFixed(2) + ' ' + (C - vis).toFixed(2) + '" stroke-dashoffset="' + (-off).toFixed(2) + '"/>';
      off += len;
    });
    return '<svg width="88" height="88" viewBox="0 0 88 88" role="img" aria-label="' + esc(o.aria || '') + '"><g transform="rotate(-90 44 44)">' + arcs + '</g>' +
      '<text x="44" y="46" text-anchor="middle" class="tn-dn">' + esc(o.center) + '</text><text x="44" y="60" text-anchor="middle" class="tn-axl">' + esc(o.centerLabel || '') + '</text></svg>';
  }
  function legend(segs) {
    return '<div class="tn-legend">' + segs.map(function (s) {
      return '<div class="tn-lg tn-s-' + s.key + '"><i class="tn-dot"></i>' + esc(s.label) + '<b>' + esc(s.v) + '</b></div>';
    }).join('') + '</div>';
  }
  /** Cột đứng. data: [{ label, value, cur, text (nhãn số, mặc định = value), err (tháng lỗi: cột nét đứt + nhãn "lỗi") }] (tối đa 7 cột) */
  function bars(data, aria) {
    var max = 0, out = '';
    data.forEach(function (d) { if (!d.err && d.value > max) max = d.value; });
    data.forEach(function (d, i) {
      var x = 14 + i * 40, h = (!d.err && max > 0 && d.value > 0) ? Math.max(6, Math.round(d.value / max * 56)) : 2, y = 70 - h;
      if (d.err) {
        out += '<rect class="tn-bar is-err" x="' + x + '" y="40" width="24" height="30" rx="5"/>' +
          '<text x="' + (x + 12) + '" y="36" text-anchor="middle" class="tn-axv">lỗi</text>';
      } else {
        out += '<rect class="tn-bar' + (d.cur ? ' is-cur' : '') + '" x="' + x + '" y="' + y + '" width="24" height="' + h + '" rx="5"/>' +
          (d.value > 0 ? '<text x="' + (x + 12) + '" y="' + (y - 4) + '" text-anchor="middle" class="tn-axv">' + esc(d.text != null ? d.text : d.value) + '</text>' : '');
      }
      out += '<text x="' + (x + 12) + '" y="86" text-anchor="middle" class="tn-axl">' + esc(d.label) + '</text>';
    });
    return '<svg class="tn-bars" viewBox="0 0 292 92" width="100%" role="img" aria-label="' + esc(aria || '') + '">' + out + '</svg>';
  }

  /* ---------- ảnh căn: ảnh thật nếu API trả, nếu không thì tranh minh hoạ mẫu 3 ---------- */
  function illus(seed) {
    var sx = 78 + hashStr(seed) % 14;
    return '<svg class="tn-pic" viewBox="0 0 124 112" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><rect class="tn-sky" width="124" height="112"/><circle class="tn-sun" cx="' + sx + '" cy="22" r="10"/>' +
      '<rect class="tn-b3" x="6" y="52" width="26" height="60"/><rect class="tn-b2" x="68" y="38" width="30" height="74"/><rect class="tn-b1" x="30" y="26" width="42" height="86" rx="2"/><rect class="tn-b3" x="96" y="60" width="24" height="52"/>' +
      '<g class="tn-wn"><rect x="37" y="34" width="8" height="8"/><rect x="51" y="34" width="8" height="8"/><rect x="37" y="50" width="8" height="8"/><rect x="51" y="50" width="8" height="8"/><rect x="37" y="66" width="8" height="8"/><rect x="51" y="66" width="8" height="8"/><rect x="75" y="46" width="7" height="7"/><rect x="86" y="46" width="7" height="7"/><rect x="75" y="62" width="7" height="7"/><rect x="86" y="62" width="7" height="7"/></g><rect class="tn-gr" y="102" width="124" height="10"/></svg>';
  }
  function accPair(seed) {
    var h = hashStr(seed);
    return '--a:var(--acc-' + ACCS[h % 6] + ');--b:var(--acc-' + ACCS[(h + 2 + (h >> 3) % 3) % 6] + ')';
  }
  /** Khối ảnh: cls 'tn-ph' (thẻ) hoặc 'tn-hero' (chi tiết). */
  function listingPhoto(l, cls, st, noBadge) {
    var entries = Array.isArray(l.photos) ? l.photos : [], firstEntry = entries.filter(function (entry) { return entry && entry.web_url; })[0] || {}, first = firstEntry.web_url || '', thumb = firstEntry.thumbnail || first, photos = Number(l.photo_count) || entries.length;
    var score = Math.round(Number(l.quality_score) || 0);
    var qualityKey = score >= 80 ? 'open' : score >= 50 ? 'soon' : 'urgent';
    var empty = !first && !photos;
    return '<div class="' + cls + ' tn-s-' + st.key + (empty ? ' tn-ph--empty' : '') + '" style="' + accPair(l.id) + '">' + (empty ? '<span class="tn-ph__empty">' + ICON.camera(28) + '</span>' : illus(l.id)) +
      (first ? '<img src="' + esc(thumb) + '" data-full="' + esc(first) + '" alt="" loading="lazy" onerror="if(this.dataset.full&&!this.dataset.fullUsed){this.dataset.fullUsed=\'1\';this.src=this.dataset.full}else{this.remove()}">' : '') +
      (score ? '<span class="tn-ph__qs tn-s-' + qualityKey + '" aria-label="' + esc(T('Điểm chất lượng tin {n}', { n: score })) + '"><i></i>' + score + '</span>' : '') +
      (photos ? '<span class="tn-ph__pc">' + ICON.camera(11) + photos + '</span>' : '') +
      (noBadge ? '' : '<button type="button" class="tn-ph__stat" data-act="status" aria-label="Đổi trạng thái: ' + esc(st.label) + '">' + ICON[st.key === 'urgent' ? 'alert' : 'check'](12) + '<span>' + esc(st.label) + '</span></button>') + '</div>';
  }

  function listingGallery(l, cls, st, noBadge) {
    var photos = (l.photos || []).map(function (entry) { return entry && entry.web_url; }).filter(function (url) { return !!url; });
    if (!photos.length) return listingPhoto(l, cls + ' tn-gallery--empty', st, noBadge);
    var many = photos.length > 1;
    var imgs = photos.map(function (url, i) {
      return '<img src="' + esc(url) + '" alt="' + esc(T('Ảnh {n}', { n: i + 1 })) + '"' + (i ? ' loading="lazy"' : '') + ' onerror="this.remove()">';
    }).join('');
    return '<div class="' + cls + ' tn-gallery tn-s-' + st.key + (many ? '' : ' tn-gallery--single') + '" style="' + accPair(l.id) + '" data-gallery aria-label="' + esc(TN('Ảnh căn, {n} ảnh', photos.length)) + '">' +
      '<div class="tn-gallery__track">' + imgs + '</div>' +
      (many ? '<span class="tn-gallery__count" aria-live="polite">1/' + photos.length + '</span>' : '') +
      (noBadge ? '' : '<span class="tn-ph__stat">' + esc(st.label) + '</span>') + '</div>';
  }

  /* ---------- trạng thái và tiêu đề của căn ---------- */
  function cleanLabel(s) { return (!s || s === '—' || s === '-') ? '' : bed(String(s)); }
  /* BROKER-EN: so phong ngu viet tat "3PN" (phong ngu) -> "3 beds" / "1 bed" o tieng Anh (Khanh 08/12); nhan may chu gui di qua cleanLabel. */
  function bedShort(s) { s = String(s == null ? '' : s); return LANG === 'en' ? s.replace(/(\d)\s?PN\b/g, function (m, n) { return T('{n}PN|short', { n: n }); }) : s; }
  function bed(s) { s = String(s == null ? '' : s); return LANG === 'en' ? s.replace(/(\d)\s?PN\b/g, function (m, n) { return n + (n === '1' ? ' bed' : ' beds'); }) : s; }
  /** Bỏ đúng cụm emoji đầu nhãn do API thêm để trình bày, còn chữ máy chủ gửi giữ nguyên. */
  function stripLeadingEmoji(s) {
    var label = cleanLabel(s);
    /* Emoji có thể là một cụm (cờ, skin tone, ZWJ) và có variation selector. Chỉ bỏ khi sau cụm có khoảng trắng. */
    return label.replace(/^(?:(?:\p{Emoji_Presentation}|\p{Extended_Pictographic}\uFE0F?|\p{Emoji}\uFE0F)(?:\p{Emoji_Modifier}|\uFE0F|\u20E3|\u200D(?:\p{Emoji_Presentation}|\p{Extended_Pictographic}\uFE0F?|\p{Emoji}\uFE0F))*)\s+/u, '');
  }
  function listingTitle(l) {
    var br = cleanLabel(l.bedroom_label);
    var area = cleanLabel(l.ward) || cleanLabel(l.district);
    var price = fmtPrice(l.price_vnd);
    return titleText(l.title) || [br, area, price].filter(Boolean).join(' · ') || T('Căn chưa có tiêu đề');
  }
  /** Đưa trạng thái máy chủ về bốn nhóm của mẫu 3. Trả { key, label, quiet, days (số ngày chưa xác nhận) }.
   *  "Sắp trống" của mẫu 3 chưa có trạng thái tương ứng trong API (xem báo cáo): chưa dùng. */
  function listingStatus(l) {
    var code = l.status, days = Number(l.refresh_days) || 0;
    if (l.needs_refresh === true) return { key: 'urgent', label: T('Cần kiểm tra lại'), quiet: false, days: days };
    if (code === 'rented') return { key: 'rented', label: T('Đã thuê'), quiet: true, days: days };
    if (code === 'contracted') return { key: 'rented', label: T('Đã ký HĐ'), quiet: true, days: days };
    if (code === 'expired') return { key: 'rented', label: T('Hết hạn'), quiet: true, days: days };
    if (code === 'negotiating') return { key: 'soon', label: T('Đang thương lượng'), quiet: false, days: days };
    if (code === 'deposited') return { key: 'soon', label: T('Đã cọc'), quiet: false, days: days };
    if (code === 'uncertain') return { key: 'soon', label: T('Chưa xác nhận'), quiet: false, days: days };   // máy chủ vẫn tính là còn trống (AVAILABLE_LISTING_STATUSES)
    /* BWFIX3: nhãn nháp theo một luật máy chủ (listing_rules.draft_label): "Bổ sung" khi thiếu mục, "Chưa đăng" khi đủ. */
    if (code === 'draft' || code === 'pending_info') return { key: 'soon', label: T(cleanLabel(l.draft_label) || 'Bổ sung'), quiet: false, days: days };
    if (code === 'submitted' || code === 'active') return { key: 'open', label: T(code === 'active' ? 'Đang đăng' : 'Còn trống'), quiet: false, days: days };
    return { key: 'soon', label: T('Chưa rõ'), quiet: false, days: days };
  }

  /** Administrative districts were superseded in 2025.  Keep old records
   * useful without ever showing the same place twice. */
  function areaLabel(l) {
    var ward = cleanLabel(l && l.ward), district = cleanLabel(l && l.district);
    if (ward) return ward;
    return district;
  }

  function amenityIcon(label, size) {
    var raw = String(label || '').toLowerCase();
    var name = raw.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
    var table = { pool:'waves', gym:'dumbbell', parking:'car', seaview:'sea', cityview:'city', balcony:'door', pet:'paw', security:'shield', laundry:'laundry', wifi:'wifi', kitchen:'kitchen', ac:'snowflake', cleaning:'cleaning', elevator:'elevator', washing_machine:'laundry', laundry_service:'laundry', dryer:'laundry', rooftop_terrace:'door', garden:'home', bathtub:'bath', spa_sauna:'waves', bbq:'kitchen' };
    var icon = table[raw] || (name.indexOf('ho boi') >= 0 ? 'waves' : name.indexOf('gym') >= 0 ? 'dumbbell' : name.indexOf('dau xe') >= 0 || name.indexOf('do xe') >= 0 ? 'car' : name.indexOf('view bien') >= 0 ? 'sea' : name.indexOf('view thanh pho') >= 0 ? 'city' : name.indexOf('ban cong') >= 0 ? 'door' : name.indexOf('pet') >= 0 || name.indexOf('thu cung') >= 0 ? 'paw' : name.indexOf('bao ve') >= 0 || name.indexOf('an ninh') >= 0 ? 'shield' : name.indexOf('may giat') >= 0 || name.indexOf('giat') >= 0 ? 'laundry' : name.indexOf('wifi') >= 0 || name.indexOf('wi-fi') >= 0 ? 'wifi' : name.indexOf('bep') >= 0 ? 'kitchen' : name.indexOf('dieu hoa') >= 0 || name.indexOf('may lanh') >= 0 ? 'snowflake' : name.indexOf('don phong') >= 0 ? 'cleaning' : name.indexOf('thang may') >= 0 ? 'elevator' : 'check');
    return ICON[icon](size || 14);
  }

  var AMENITY_LABELS = {
    pool: 'Hồ bơi', gym: 'Gym', parking: 'Chỗ đậu xe', balcony: 'Ban công', security: 'An ninh 24/7',
    wifi: 'Wifi mạnh', kitchen: 'Bếp đầy đủ', ac: 'Điều hoà', cleaning: 'Dọn phòng', elevator: 'Thang máy',
    washing_machine: 'Máy giặt riêng', laundry_service: 'Dịch vụ giặt', dryer: 'Máy sấy',
    rooftop_terrace: 'Sân thượng', garden: 'Sân vườn', bathtub: 'Bồn tắm', spa_sauna: 'Xông hơi/spa', bbq: 'Khu BBQ'
  };

  function listingAmenities(l) {
    var labels = Array.isArray(l.amenities) ? l.amenities.filter(Boolean) : [];
    if (labels.length) return labels;
    return (Array.isArray(l.amenity_codes) ? l.amenity_codes : []).filter(Boolean).map(function (code) {
      return AMENITY_LABELS[code] || code;
    });
  }

  /** Measure once, then update once: whole amenity labels only, followed by +N. */
  function fitListingAmenities(scope) {
    if (!root.document) return;
    scope = scope && scope.querySelectorAll ? scope : root.document;
    Array.prototype.forEach.call(scope.querySelectorAll('.tn-ln4[data-amenities]'), function (row) {
      var items = Array.prototype.slice.call(row.querySelectorAll('[data-amenity], [data-amenity-hidden]'));
      var more = row.querySelector('[data-amenity-more], [data-amenity-more-hidden]');
      if (!items.length || !more) return;
      items.forEach(function (item) { item.hidden = false; item.setAttribute('data-amenity', ''); item.removeAttribute('data-amenity-hidden'); });
      more.textContent = '+' + items.length;
      more.hidden = false;
      more.setAttribute('data-amenity-more', '');
      more.removeAttribute('data-amenity-more-hidden');
      var style = root.getComputedStyle ? root.getComputedStyle(row) : null;
      var gap = style ? parseFloat(style.columnGap || style.gap) || 0 : 0;
      var available = row.clientWidth;
      var widths = items.map(function (item) { return item.offsetWidth; });
      var moreWidth = more.offsetWidth;
      var shown = items.length, used = 0;
      widths.forEach(function (width, index) { used += width + (index ? gap : 0); });
      while (shown > 0 && used + gap + moreWidth > available) {
        used -= widths[shown - 1] + (shown > 1 ? gap : 0);
        shown -= 1;
      }
      items.forEach(function (item, index) {
        item.hidden = index >= shown;
        if (index >= shown) { item.removeAttribute('data-amenity'); item.setAttribute('data-amenity-hidden', ''); }
      });
      var rest = items.length - shown;
      more.textContent = '+' + rest;
      more.hidden = rest === 0;
      if (!rest) { more.removeAttribute('data-amenity-more'); more.setAttribute('data-amenity-more-hidden', ''); }
    });
  }

  var amenityFitFrame = 0;
  function scheduleListingAmenities(scope) {
    if (amenityFitFrame && root.cancelAnimationFrame) root.cancelAnimationFrame(amenityFitFrame);
    var run = function () { amenityFitFrame = 0; fitListingAmenities(scope); };
    amenityFitFrame = root.requestAnimationFrame ? root.requestAnimationFrame(run) : root.setTimeout(run, 0);
  }

  if (typeof root.addEventListener === 'function') root.addEventListener('resize', function () { scheduleListingAmenities(); });
  if (root.document && root.document.fonts && root.document.fonts.ready) root.document.fonts.ready.then(function () { scheduleListingAmenities(); });

  /** Dòng căn kiểu danh sách chat, ba hàng chữ (tên + giá, thông số, địa chỉ + trạng thái), thêm hàng tiện ích chỉ khi căn có tiện ích. opts.left3/right3 thay hàng ba; opts.pick biến thành dòng chọn. */
  function listingRow(l, opts) {
    opts = opts || {};
    var st = listingStatus(l), title = opts.title || listingTitle(l), price = fmtPrice(l.price_vnd);
    var id = String(l.id), entries = Array.isArray(l.photos) ? l.photos : [];
    var photo = entries.filter(function (entry) { return entry && (entry.thumbnail || entry.web_url); })[0] || {};
    var src = photo.thumbnail || photo.web_url || '';
    var thumb = src
      ? '<img class="tn-th" src="' + esc(src) + '" alt="" loading="lazy" onerror="if(this.dataset.full&&!this.dataset.fullUsed){this.dataset.fullUsed=\'1\';this.src=this.dataset.full}else{this.outerHTML=\'<span class=&quot;tn-th tn-th--none&quot;\' + this.dataset.empty + \'</span>\'}" data-full="' + esc(photo.web_url || '') + '" data-empty="&gt;' + ICON.camera(22).replace(/"/g, '&quot;') + '">'
      : '<span class="tn-th tn-th--none">' + ICON.camera(22) + '</span>';
    var specs = [];
    var bedroom = cleanLabel(l.bedroom_label);
    /* 21/11: ô thông số trống thì ẩn hẳn (không in "?"), như dòng danh sách chat; chỉ ô có số mới hiện. */
    if (bedroom) specs.push('<span class="tn-sp">' + ICON.bed(14) + esc(bedroom) + '</span>');
    if (l.bathrooms != null && l.bathrooms !== '') specs.push('<span class="tn-sp">' + ICON.bath(14) + esc(bath(l.bathrooms)) + '</span>');
    if (l.area_m2 != null && l.area_m2 !== '') specs.push('<span class="tn-sp">' + ICON.area(14) + esc(l.area_m2) + ' m²</span>');
    var statusClass = st.key === 'rented' ? ' tn-st--rented' : (st.key === 'soon' || st.key === 'urgent' ? ' tn-st--soon' : '');
    var statusLabel = l.photo_badge || (st.key === 'open' && l.availability && l.availability.label ? availText(l.availability) : st.label);
    var status = opts.noStatus ? '' : '<span class="tn-st' + (l.photo_badge ? ' tn-st--photo' : statusClass) + '">' + esc(statusLabel) + '</span>';
    var where = [cleanLabel(l.street), areaLabel(l)].filter(Boolean).join(', ') || 'Chưa có địa chỉ';
    var missing = cardMissing(l);
    var left3 = opts.left3 !== undefined ? opts.left3 : esc(where);
    var right3 = opts.right3 !== undefined ? opts.right3 : (missing.length ? '<span class="tn-lack">' + ICON.alert(14) + 'Thiếu ' + missing.length + '</span>' : '');
    var lackLabel = 'Thiếu ' + missing.length + ' mục';
    var shortLack = missing.length ? '<span class="tn-lack tn-lack--hit" data-edit-field="' + esc(missing[0].name) + '" data-edit-path="/listings/' + esc(id) + '/edit" aria-label="' + lackLabel + '" title="' + lackLabel + '">' + ICON.alert(14) + missing.length + '</span>' : '';
    var amenities = listingAmenities(l);
    var amenityLine = amenities.length
      ? amenities.map(function (label) { return '<span data-amenity>' + amenityIcon(label, 13) + esc(label) + '</span>'; }).join('') + '<span data-amenity-more hidden></span>'
      : '';
    var body = thumb + '<span class="tn-cr__b"><span class="tn-ln tn-ln1"><span>' + esc(title) + '</span><span class="tn-pr' + (price ? '' : ' is-none') + '">' + esc(price || 'Chưa có giá') + '</span></span>' +
      '<span class="tn-ln tn-ln2"><span>' + specs.join('') + '</span>' + shortLack + '</span>' +
      '<span class="tn-ln tn-ln3"><span>' + left3 + '</span>' + (opts.right3 !== undefined ? right3 : status) + '</span>' +
      (amenityLine ? '<span class="tn-ln tn-ln4" data-amenities>' + amenityLine + '</span>' : '') + '</span>';

    var base = 'tn-cr tn-lr' + (st.quiet ? ' tn-cr--rented' : '');
    var href = '/listings/' + id;
    if (typeof opts.pick === 'boolean') {
      var disabled = !!opts.disabled, on = !!opts.pick;
      return '<div class="' + base + ' tn-cr--pick" data-id="' + esc(l.id) + '" data-title="' + esc(title) + '"><button type="button" class="tn-sel' + (on ? ' tn-sel--on' : '') + '" data-pick="' + esc(l.id) + '" aria-pressed="' + on + '" aria-disabled="' + disabled + '" aria-label="Chọn ' + esc(title) + '"><i>' + (on ? ICON.check(14) : '') + '</i></button><a class="tn-cr__go" href="/v2' + href + '" data-go="' + href + '">' + body + '</a></div>';
    }
    return '<a class="' + base + '" data-id="' + esc(l.id) + '" data-title="' + esc(title) + '" href="/v2' + href + '" data-go="' + href + '">' + body + '</a>';
  }

  /* Picker switch "Hiện cả căn cũ" (một dòng của danh sách gom nhóm). on = đang hiện cả căn cũ; data-stale mang giá trị SAU khi chạm. */
  function staleToggle(on, staleCount) {
    var n = Number(staleCount) || 0;
    return '<div class="tn-grp tn-stale-tg"><button type="button" class="tn-row tn-row--plain" role="switch" aria-checked="' + (on ? 'true' : 'false') + '" data-stale="' + (on ? '0' : '1') + '">' +
      '<span class="tn-row__lb">' + esc(T('Hiện cả căn cũ')) + '<span class="tn-row__sub">' + esc(n ? TN('{n} căn quá 60 ngày chưa xác nhận', n) : T('Căn quá 60 ngày chưa xác nhận')) + '</span></span>' +
      '<span class="tn-chk tn-chk--sq" aria-hidden="true">' + ICON.check(14) + '</span></button></div>';
  }
  /* Nhãn căn cũ trong dòng chọn căn: màu bộ trạng thái (attn), không màu mới. */
  function staleBadge(l) {
    return l && l.stale ? '<span class="tn-st tn-st--stale">' + esc(T('Cũ · {n} ngày', { n: l.age_days != null ? l.age_days : '' })) + '</span>' : '';
  }

  function rowSkeleton(n) {
    var one = '<div class="tn-cr tn-lr tn-cr--sk"><div class="tn-th tn-skb"></div><span class="tn-cr__b">' + sb('58%', 16) + sb('82%', 12) + sb('68%', 12) + sb('74%', 12) + '</span></div>';
    var out = ''; for (var i = 0; i < (n || 3); i++) out += one;
    return skWrap('<div class="tn-grp">' + out + '</div>');
  }

  /* Missing fields are owned by the server (MISSFIX 08/11): the required list, same as the detail. */
  function cardMissing(l) {
    var out = [], seen = {};
    (Array.isArray(l.missing_required) ? l.missing_required : []).forEach(function (item) {
      var name = String(item && item.field || ''); if (name && !seen[name]) { seen[name] = true; out.push({ name: name, label: item.label || 'thông tin' }); }
    });
    return out;
  }
  function cardFooterAge(l) {
    var confirmed = Number(l.confirmed_at), created = Number(l.created_at), now = Date.now() / 1000;
    if (confirmed > 0) { var days = Math.max(0, Math.floor((now - confirmed) / 86400)); return 'Xác nhận ' + (days ? days + ' ngày trước' : 'hôm nay'); }
    if (created > 0) { var old = Math.max(0, Math.floor((now - created) / 86400)); return old ? 'Tạo ' + old + ' ngày trước' : 'Tạo hôm nay'; }
    return 'Tạo hôm nay';
  }

  /* ---------- khung xương cùng bố cục (trạng thái đang tải) ---------- */
  function sb(w, h, extra) { return '<div class="tn-skb" style="width:' + w + ';height:' + h + 'px;' + (extra || '') + '"></div>'; }
  function listingSkeleton(n) {
    var one = '<div class="tn-skc"><div class="tn-skc__top"><div class="tn-skc__ph tn-skb"></div><div class="tn-skc__ln">' + sb('55%', 22) + sb('85%', 16) + sb('65%', 14) + sb('75%', 12, 'margin-top:auto') + '</div></div><div class="tn-skc__fo"></div></div>';
    var out = ''; for (var i = 0; i < (n || 3); i++) out += one;
    return '<div class="tn-list" role="status" aria-label="' + esc(T('Đang tải')) + '">' + out + '</div>';
  }

  /* ---------- trạng thái gọn trong một khối (trang chính): đang tải / rỗng / lỗi mạng / hết phiên ---------- */
  function note(iconName, text, retry) { return noteHtml(iconName, esc(text), retry); }
  /** Như note nhưng nhận HTML tin cậy (đã tự thoát phần chữ động): chỉ dùng cho khối có liên kết, ví dụ lỗi gói. */
  function noteHtml(iconName, html, retry) {
    return '<div class="tn-note">' + ICON[iconName](18) + '<span>' + html + '</span>' + (retry ? '<button type="button" data-retry>' + esc(T('Thử lại')) + '</button>' : '') + '</div>';
  }
  /** Khung chờ của màn debrief và deal: một khối thẻ ảnh và hai hàng (RUIFIX7 E5). */
  function debriefSkeleton() {
    return '<div class="debrief-skeleton debrief-skeleton--card" data-skeleton></div>' +
      '<div class="debrief-skeleton debrief-skeleton--row" data-skeleton></div><div class="debrief-skeleton debrief-skeleton--row" data-skeleton></div>';
  }
  /** Khối lỗi gọn trong thẻ: 401 -> hướng dẫn mở lại từ bot (không có Thử lại); 404 -> chưa có dữ liệu; còn lại -> Thử lại. */
  function blockError(e) {
    if (e && e.status === 401) return '<div class="tn-card" role="alert">' + note('lock', sessionExpiredText(e)) + '</div>';
    if (isTier(e)) return '<div class="tn-card" role="alert">' + noteHtml('lock', esc(errorText(e)) + ' <a href="/v2/profile/upgrade" data-go="/profile/upgrade" style="color:var(--c-accent)">' + esc(T('Xem các gói')) + ' ›</a>') + '</div>';
    if (e && e.status === 404) return '<div class="tn-card">' + note('alert', 'Chưa có dữ liệu') + '</div>';
    return '<div class="tn-card" role="alert">' + note('alert', errorText(e), true) + '</div>';
  }


  /** Kiểu lỗi để so hai khối của cùng một màn: '401' (hết phiên), 'tier' (cần nâng gói), 'net' (mạng / máy chủ). */
  function failKind(e) { return e && e.status === 401 ? '401' : isTier(e) ? 'tier' : e && e.status === 404 ? '404' : 'net'; }
  /** Màn có hai khối tải riêng (firstEl trên, zoneEl dưới): khi CẢ HAI lỗi cùng kiểu thì chỉ khối trên hiện lỗi, vùng dưới (đầu mục + khối) ẩn.
   *  Lỗi khác kiểu thì mỗi khối giữ lỗi của mình. Thử lại ở khối trên tải lại cả khối dưới (khi nó đang lỗi). 401 không có nút thử lại.
   *  Trả { a(opts), b(opts), onRetry(fn) }: bọc opts của UI.load cho khối trên (a) và dưới (b). */
  function failLink(firstEl, zoneEl) {
    var f = { a: null, b: null }, reloadB = null;
    function sync() { zoneEl.style.display = f.a && f.b && failKind(f.a) === failKind(f.b) ? 'none' : ''; }
    firstEl.addEventListener('click', function (ev) { if (ev.target.closest('[data-retry]') && f.b && reloadB) reloadB(); }, true);
    function wrap(side, o) {
      var d = o.onData, er = o.onError;
      o.onData = function (x) { f[side] = null; sync(); if (d) d(x); };
      o.onError = function (e) { f[side] = e; sync(); if (er) er(e); };
      return o;
    }
    return { a: function (o) { return wrap('a', o); }, b: function (o) { return wrap('b', o); }, onRetry: function (fn) { reloadB = fn; } };
  }

  /* ===================================================================================================
   * Thành phần bổ sung cho các màn con (vòng 2): khung trang, dòng có nút riêng, khung xương, tiện ích nhỏ.
   * ================================================================================================= */
  /** Khung trang con: tiêu đề chỉ cho trình đọc màn hình (thanh đầu do Telegram vẽ), nội dung nằm trong .tn-page. */
  function tnPage(title, inner) { return '<div class="tn-page"><h1 class="sr-only">' + esc(title) + '</h1>' + inner + '</div>'; }
  /** Dòng đếm đầu danh sách: left là HTML (số liệu in đậm), right là HTML (nút). */
  function countLine(left, right) { return '<div class="tn-count"><span>' + left + '</span>' + (right || '') + '</div>'; }
  /** Nút mềm dẫn tới trang khác. */
  function softLink(path, icon, label) {
    return '<a class="tn-btn tn-btn--soft tn-btn--sm" href="/v2' + path + '" data-go="' + esc(path) + '">' + (icon ? ICON[icon](16) : '') + esc(label) + '</a>';
  }
  /** Dòng vừa dẫn tới trang chi tiết vừa có nút hành động riêng (không lồng nút trong liên kết). o như row() (cần to); act: HTML nút. */
  function rowAct(o, act) {
    return '<div class="tn-rowx">' + row(o) + (act || '') + '</div>';
  }
  /** Nút gọi dạng icon; bindCalls bắt [data-call]. */
  function callBtn(phone, name) {
    return phone ? '<button type="button" class="tn-ibtn" data-call="' + esc(phone) + '" aria-label="' + esc(T('Gọi {name}', { name: name || T('khách') })) + '">' + ICON.phone(20) + '</button>' : '';
  }
  /** Ô tròn có số thứ tự (bước hướng dẫn). */
  function numTile(n, acc) { return '<span class="tn-tile" style="--acc:var(--acc-' + (acc || 'blue') + ');--sz:30px;font-weight:700" aria-hidden="true">' + esc(n) + '</span>'; }
  /** Thanh tiến độ nhỏ 0..100. */
  function meter(pct, label) {
    var v = Math.max(0, Math.min(100, Math.round(Number(pct) || 0)));
    return '<span class="tn-meter" role="img" aria-label="' + esc(label || '') + ' ' + v + '%"><i style="width:' + v + '%"></i></span>';
  }
  /** epoch giây -> { t: "14:30", s: "15/11" } cho dòng có cột giờ. */
  function splitDT(sec) {
    if (LANG === 'en') { var n = Number(sec); if (!isFinite(n) || n <= 0) return { t: '', s: '' }; var d = vn(n); return { t: pad(d.getUTCHours()) + ':' + pad(d.getUTCMinutes()), s: d.getUTCDate() + ' ' + MONTHS_EN[d.getUTCMonth()] }; }
    var p = fmtDateTime(sec).split(' ');
    return { t: p[1] || '', s: p[0] || '' };
  }
  /** Danh sách khách đặt xem từ trang chia sẻ (GET /api/share-bookings): ảnh đại diện, tên, căn, ngày muốn xem, nút gọi [data-call]. */
  function bookingRows(items, opts) {
    opts = opts || {};
    if (!(items || []).length) return '';
    return rows(items.map(function (b) {
      var sub = [];
      if (!opts.hideListing && b.listing_title && b.listing_title !== '—') sub.push(titleText(b.listing_title));
      if (b.preferred_date) sub.push(T('muốn xem {date}', { date: b.preferred_date }));
      if (b.created_at) sub.push(T('đặt {date}', { date: dayShort(b.created_at) }));
      if (b.note) sub.push(b.note);
      return row({ avatar: b.name || 'Khách', label: b.name || 'Khách', sub: sub.join(' · '), pill: callBtn(b.phone, b.name) });
    }));
  }
  /** Cột lịch xem 7 ngày tới (thẻ có tiêu đề). list: viewings[] của GET /api/viewings. */
  var WD = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'];
  function weekBars(list) {
    var nowSec = Date.now() / 1000, keys = [], data = [], total = 0;
    for (var i = 0; i < 7; i++) {
      var sec = nowSec + i * 86400;
      keys.push(dayKey(sec));
      data.push({ label: i === 0 ? 'Nay' : WD[dayOfWeek(sec)], value: 0, cur: i === 0 });
    }
    (list || []).forEach(function (v) {
      var k = keys.indexOf(dayKey(Number(v.scheduled_at)));
      if (k >= 0) { data[k].value++; total++; }
    });
    var h = '<div class="tn-card tn-chart"><div class="tn-chart__hd"><b>Lịch xem 7 ngày tới</b><span class="tn-hint">' + total + ' buổi sắp tới</span></div>';
    if (!total) return h + note('calendar', 'Chưa có buổi xem nào trong 7 ngày tới.') + '</div>';
    return h + bars(data, 'Số buổi xem theo từng ngày trong 7 ngày tới, tổng ' + total) + '</div>';
  }

  /* ---------- khung xương cùng bố cục cho các màn con ---------- */
  function skTiles(n) {
    var one = '<div class="tn-card tn-nt"><div class="tn-nh">' + sb('28px', 28, 'border-radius:9px') + sb('60%', 12) + '</div>' + sb('30%', 30) + sb('70%', 12) + '</div>', out = '';
    for (var i = 0; i < (n || 3); i++) out += one;
    return '<div class="tn-tiles' + (n === 2 ? ' tn-tiles--2' : '') + '">' + out + '</div>';
  }
  /** kind: 'av' (ảnh đại diện tròn), 'time' (cột giờ), 'tile' (ô icon). */
  function skRows(n, kind) {
    var out = '', lead = kind === 'time' ? sb('46px', 30) : kind === 'tile' ? sb('30px', 30, 'border-radius:9px') : sb('36px', 36, 'border-radius:50%');
    for (var i = 0; i < (n || 3); i++) out += '<div class="tn-row' + (kind === 'time' ? ' tn-row--time tn-row--plain' : kind === 'tile' ? '' : ' tn-row--av') + '">' + lead + '<span class="tn-row__lb">' + sb('50%', 14) + sb('72%', 12, 'margin-top:6px') + '</span></div>';
    return '<div class="tn-rows">' + out + '</div>';
  }
  function skCard(h) { return '<div class="tn-card tn-skcard">' + sb('45%', 16) + sb('85%', 12, 'margin-top:10px') + sb('100%', h || 60, 'margin-top:12px') + '</div>'; }
  /** Gói khung xương thành vùng trạng thái "đang tải" (đọc được bằng trình đọc màn hình). */
  function skWrap(inner) { return '<div role="status" aria-label="' + esc(T('Đang tải')) + '">' + inner + '</div>'; }

  /* A missing-field chip navigates through router.js.  Once the async form is
   * painted, focus the requested row's first real control (chip fields use a
   * button rather than an input). */
  if (root.document && typeof root.document.addEventListener === 'function' && !root.document.__tnMissingFieldFocus) {
    root.document.__tnMissingFieldFocus = true;
    root.document.addEventListener('click', function (ev) {
      var chip = ev.target.closest && ev.target.closest('.tn-lc__gap[data-edit-field]');
      if (!chip) return;
      var name = chip.getAttribute('data-edit-field'), tries = 0;
      function focusRow() {
        var row = root.document.querySelector('.view:not([hidden]) [data-row="' + name + '"]');
        var control = row && row.querySelector('input,select,textarea,button');
        if (control) { try { control.focus({ preventScroll: true }); } catch (e) { control.focus(); } return; }
        if (++tries < 40) root.setTimeout(focusRow, 50);
      }
      root.setTimeout(focusRow, 50);
    }, true);
  }

  // Khanh 16/11: every English renter screen writes a day as "Wed, 4 Nov" (weekday, day, month name in letters).
  function enParts(ts) {
    var parts = {};
    new Intl.DateTimeFormat('en-US', {
      timeZone: 'Asia/Ho_Chi_Minh', weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
    }).formatToParts(new Date(Number(ts) * 1000)).forEach(function (part) { parts[part.type] = part.value; });
    return parts;
  }
  function enDay(ts, withYear) { var p = enParts(ts); return p.weekday + ', ' + p.day + ' ' + p.month + (withYear ? ' ' + p.year : ''); }
  function enStamp(ts) { var p = enParts(ts); return p.weekday + ', ' + p.day + ' ' + p.month + ', ' + p.hour + ':' + p.minute; }

  root.TrueNestUI = {
    T: T, TN: TN, TK: TK, sv: sv, reqText: reqText, reqType: reqType, moneyEn: moneyEn, dayShort: dayShort, lang: lang, bed: bed, bath: bath, bedShort: bedShort, bathShort: bathShort, isoDay: isoDay, availText: availText, titleText: titleText,
    enDay: enDay, enStamp: enStamp,
    esc: esc, pageHeader: pageHeader, brandLogo: brandLogo, isTier: isTier, tierPrompt: tierPrompt, errorText: errorText, sessionExpiredText: sessionExpiredText,
    setAddress: setAddress, address: address, addressText: addressText,
    fmtPrice: fmtPrice, fmtMoney: fmtMoney, fmtDateTime: fmtDateTime, fmtDate: fmtDate, fmtDay: fmtDay, ago: ago, dayKey: dayKey, dayOfWeek: dayOfWeek,
    ICON: ICON, haptic: haptic, toast: toast, sheet: sheet, callPhone: callPhone, bindCalls: bindCalls,
    skeleton: skeleton, setHtml: setHtml, load: load, watch: watch, reloadStale: reloadStale, msg: msg, errorState: errorState, notFoundState: notFoundState, emptyState: emptyState,
    accOf: accOf, avatar: avatar, tile: tile, brandTile: brandTile, pill: pill, sec: sec, secLink: secLink, row: row, navRow: navRow, rows: rows, statTile: statTile, shortcut: shortcut,
    specGrid: specGrid, chip: chip, donut: donut, legend: legend, bars: bars, illus: illus, accPair: accPair, listingPhoto: listingPhoto, listingGallery: listingGallery,
    cleanLabel: cleanLabel, stripLeadingEmoji: stripLeadingEmoji, listingTitle: listingTitle, listingStatus: listingStatus, amenityIcon: amenityIcon, areaLabel: areaLabel, listingRow: listingRow, staleToggle: staleToggle, staleBadge: staleBadge, fitListingAmenities: fitListingAmenities, scheduleListingAmenities: scheduleListingAmenities, cardMissing: cardMissing,
    sb: sb, listingSkeleton: listingSkeleton, rowSkeleton: rowSkeleton, note: note, noteHtml: noteHtml, debriefSkeleton: debriefSkeleton, blockError: blockError, failKind: failKind, failLink: failLink,
    tnPage: tnPage, countLine: countLine, softLink: softLink, rowAct: rowAct, callBtn: callBtn, numTile: numTile, meter: meter, splitDT: splitDT,
    bookingRows: bookingRows, weekBars: weekBars, skTiles: skTiles, skRows: skRows, skCard: skCard, skWrap: skWrap
  };
})(window);
