"""Sinh 4 phương án landing D–G (Khanh 12/12: «mỗi highlight 1 màn điện thoại, nhưng có cách nào hợp lí hơn», «làm thêm
3-4 phương án», ảnh «chụp từ app v3 chạy demo»). Bốn trang dùng CHUNG một bộ tính năng nổi bật (FEAT), khác nhau ở cách bày:
  D  Sân khấu    — một điện thoại dính trên màn hình, cuộn chữ thì màn trong máy đổi theo.
  E  Một máy     — một điện thoại, chạm tên tính năng để đổi màn; tự chạy nếu không chạm.
  F  Kiểu store  — băng ảnh vuốt ngang như ảnh giới thiệu app trên App Store, mỗi khung một tiêu đề lớn + một màn.
  G  Một căn     — đi theo MỘT căn (Sông Hàn Residence) từ tin Zalo tới lúc chốt, mỗi chương một màn.
Chạy: python ui/mock-landing-options-2026-12-12/build_dg.py   (rồi sections.py để điền «Vì sao» + «Tất cả tính năng»).
Ảnh app thật: shared/img/app/*.webp (chụp 12/12 từ webapp v3, dữ liệu scripts/dev/seed_demo.py + lượt mở mẫu); ảnh cũ trong
shared/img/*.webp chép từ landing/static/img. Màn chat là minh hoạ HTML (ghi rõ nhãn)."""
import html
import pathlib

ROOT = pathlib.Path(__file__).parent
E = html.escape

# ---------------------------------------------------------------- tính năng nổi bật (một màn mỗi tính năng)
# tag: prem = Premium · roll = đang mở dần theo tài khoản · part = Miễn phí thấy một phần · ill = màn minh hoạ
MG = [
 dict(id="fwd", k="Nhập căn", ic="fwd", t="Chuyển tiếp bài là có thẻ căn",
      p="Chuyển tiếp hoặc dán bài từ nhóm Zalo, Telegram. Daisy đọc giá, vị trí, số phòng, ảnh và chỉ hỏi phần còn thiếu.",
      pts=["Không gõ lại từng ô", "Báo ngay nếu căn đã có trong danh mục", "Điểm chất lượng tin chỉ ra mục còn thiếu"],
      chat=True, tags=["ill"], save="≈ 5 phút mỗi căn"),
 dict(id="bridge", k="Cầu Zalo · WhatsApp", ic="swap", t="Lưu tin ngay trong Zalo",
      p="Liên kết Zalo một lần bằng mã. Từ đó chuyển tiếp bài ngay trong Zalo hoặc WhatsApp, gõ LUU để lưu, BO để bỏ.",
      pts=["Không phải mở app khác để nhập căn", "Bài chuyển tiếp tự về Daisy để đăng căn"], img="app/bridges.webp"),
 dict(id="post", k="Đăng bài", ic="send", t="Đăng Facebook, Zalo kèm ảnh trong 2 chạm",
      p="Daisy soạn sẵn bài theo kênh và ngôn ngữ. Chạm Chia sẻ: ảnh tự tải lên, bài viết đã sao chép, chỉ cần dán vào ô viết bài.",
      pts=["Ảnh tải về có dải tên, số điện thoại và link trang của bạn", "Bài tiếng Việt, tiếng Anh; thêm Trung, Hàn, Nga với Premium"],
      img="app/post.webp", over="app/namebar-kem.webp", tags=["roll"]),
 dict(id="today", k="Mỗi sáng", ic="sun", t="Mở app là biết việc hôm nay",
      p="Trang chính gom lịch xem, yêu cầu chờ chốt và khách đang cần căn. Chạm một ô là vào thẳng việc đó.",
      pts=["Tối đa 3 ô việc, phần còn lại ở «Xem tất cả»", "Bản tin việc buổi sáng, trưa, tối trong Telegram"], img="app/hub.webp"),
 dict(id="match", k="Khách mới", ic="match", t="Thêm khách là có căn hợp",
      p="Dán tin nhắn nhu cầu của khách. Daisy lọc danh mục của bạn và nói rõ vì sao từng căn hợp.",
      pts=["Có căn mới hợp, Daisy báo khách nào đang chờ", "Miễn phí, không giới hạn"], img="match.webp"),
 dict(id="send", k="Gửi khách", ic="globe", t="Một link, đúng ngôn ngữ của khách",
      p="Chọn tối đa 5 căn. Khách mở trang tiếng Việt, Anh, Hàn, Trung hoặc Nga, có so sánh, bản đồ và đặt lịch xem.",
      pts=["Trang có tên, số điện thoại, Zalo của bạn", "Biết khách đã mở link và bấm liên hệ"], img="shareen.webp"),
 dict(id="xbroker", k="Liên môi giới", ic="net", t="Thiếu căn? Hỏi cả mạng môi giới",
      p="Đăng nhu cầu của khách mà không lộ tên, số điện thoại. Môi giới khác đề xuất căn; hai bên xác nhận rồi mới mở liên hệ.",
      pts=["Miễn phí đăng 3 yêu cầu, nhận không giới hạn", "Premium đăng không giới hạn"], img="xboard.webp"),
 dict(id="mpage", k="Trang cá nhân", ic="home", t="Trang môi giới mang tên bạn",
      p="Một link có danh mục căn, bộ lọc và bản đồ. Khách tự lưu căn, so sánh và đặt lịch xem với bạn.",
      pts=["Chọn căn nổi bật, ẩn căn không muốn hiện", "Đặt link vào bio Facebook, Zalo"], img="app/mpage.webp", tags=["prem"]),
 dict(id="lreport", k="Hiệu quả căn", ic="eye", t="Biết căn nào được xem, căn nào nguội",
      p="Mỗi căn có lượt xem, liên hệ theo kênh, lịch xem và gợi ý sửa tin. Trang cá nhân cho biết khách đến từ Zalo hay Facebook.",
      pts=["Gợi ý cụ thể: đổi ảnh bìa, ghi rõ giá, gửi qua kênh hiệu quả", "Miễn phí xem lượt gửi, lượt xem, liên hệ"],
      img="app/lreport.webp", tags=["part"]),
 dict(id="viewings", k="Lịch xem", ic="cal", t="Khách đặt lịch, bạn chỉ xác nhận",
      p="Khách chọn giờ ngay trên trang. Daisy nhắc trước giờ xem và chép sẵn tin báo giờ để gửi khách.",
      pts=["Ghi kết quả từng căn sau buổi xem", "Ghi giao dịch và hoa hồng theo tháng"], img="pending.webp"),
 dict(id="market", k="Thị trường", ic="trend", t="Bản tin giá thuê mỗi tuần",
      p="Giá chào và mức khách chịu trả theo quận, số phòng; kèm việc nên làm cho đúng các căn của bạn.",
      pts=["Biết căn nào đang chào cao hơn mức khách trả", "Số liệu từ tin TrueNest theo dõi tại Đà Nẵng"],
      img="app/market-todo.webp", tags=["prem"]),
 dict(id="dash", k="Số liệu", ic="chart", t="Dashboard hôm nay, 7 và 30 ngày",
      p="Căn đang đăng, khách mới, lịch xem, hoa hồng đã chốt và trạng thái danh mục trong một màn.",
      pts=["Thống kê theo tháng với Premium"], img="app/dash.webp"),
]
KH = [
 dict(id="r-need", k="Nói nhu cầu", ic="chat", t="Nói nhu cầu một lần",
      p="Viết như nhắn tin, bằng tiếng Việt, Anh, Nga, Trung hoặc Hàn; ghim nơi muốn ở trên bản đồ.",
      pts=["Không phải gọi từng môi giới kể lại"], img="r-request.webp"),
 dict(id="r-offers", k="Nhận đề xuất", ic="star", t="Nhiều môi giới đề xuất, xếp theo mức khớp",
      p="Căn từ nhiều môi giới về một chỗ, căn khớp nhu cầu nhất lên đầu.", pts=["Hỏi thêm về căn bằng câu gợi ý"], img="r-offers.webp"),
 dict(id="r-compare", k="So sánh", ic="cols", t="So giá, cọc, diện tích cạnh nhau",
      p="Bảng so sánh các căn đã lưu, không phải lục lại ảnh chụp màn hình.",
      pts=["Được báo khi căn đã lưu đổi giá hoặc đã cho thuê"], img="r-compare.webp"),
 dict(id="r-sched", k="Đi xem", ic="cal", t="Một buổi xem cho cả danh sách",
      p="Chọn giờ rảnh một lần, môi giới chốt giờ cụ thể. Nhắc tối hôm trước kèm việc nên chuẩn bị.",
      pts=["Đổi lịch, chọn lại khung giờ khi kế hoạch thay đổi"], img="r-sched.webp"),
 dict(id="r-debrief", k="Sau buổi xem", ic="note", t="Ghi cảm nhận, biết nên hỏi gì trước khi cọc",
      p="Đánh giá từng căn sau buổi xem và nhận câu nên hỏi chủ nhà trước khi đặt cọc.",
      pts=["Đánh giá môi giới, điểm công khai được gộp ẩn danh"], img="r-debrief.webp"),
 dict(id="r-privacy", k="Riêng tư", ic="lock", t="Số của bạn chỉ tới môi giới đã nhận lịch",
      p="Số điện thoại chỉ tới môi giới khi họ xác nhận giờ xem. Mục Riêng tư liệt kê ai đã nhận số; xoá hồ sơ lúc nào cũng được.",
      pts=[], img="r-me.webp"),
]
SHOWN_ALL = " ".join(f["id"] for f in MG) + " list status dup score stale client matchnotice sharepage opens booking remind outcome deal " \
    "commission posts posts3 pagereport mypagepick digest dashpro zalo xpost xrecv xboard r-pin r-ask r-watch r-times r-prep r-rebook " \
    "r-rate r-who r-delete r-offers r-compare r-list"
TAGS = {"prem": '<span class="tag prem">Premium</span>', "roll": '<span class="tag roll">Đang mở dần theo tài khoản</span>',
        "part": '<span class="tag">Đủ báo cáo: Premium</span>', "ill": '<span class="tag ill">Màn minh hoạ</span>',
        "other": '<span class="tag ill">Màn Ember, dữ liệu mẫu khác</span>'}


def tags(f):
    return "".join(TAGS[t] for t in f.get("tags", []))


def chat_screen(cls="sc chatsc", attr=""):
    return ('<div class="' + cls + '"' + attr + '><div class="chead"><i></i><div>Daisy<small>trợ lý môi giới · TrueNest</small></div></div>'
            '<div class="chat">'
            '<div class="bub me"><div class="fw">Chuyển tiếp từ Zalo · Chủ nhà Sông Hàn</div>Cho thuê 3PN Sông Hàn Residence, 28tr/th, '
            'full nội thất, view sông, tầng 24, trống ngay. LH 09xx…<div class="fw" style="margin-top:4px">+ 7 ảnh</div></div>'
            '<div class="bub bot"><div class="who">Daisy</div>Em đọc được căn này:<div class="kv"><b>Loại</b><span>Căn hộ 3PN · 2WC</span>'
            '<b>Khu</b><span>An Hải, Sơn Trà</span><b>Giá</b><span class="num">28tr/tháng</span><b>Trống</b><span>ngay</span>'
            '<b>Ảnh</b><span>7 ảnh</span></div><div class="bt"><span>Đúng rồi</span><span>Sửa</span></div></div>'
            '</div></div>')


def dev(f, pw=None, cls="", extra=""):
    st = ' style="--pw:%s"' % pw if pw else ""
    if f.get("chat"):
        inner = chat_screen()
    else:
        inner = '<div class="sc"><img src="../shared/img/%s" alt="%s" loading="lazy"></div>' % (f["img"], E(f["t"]))
    over = '<img class="over" src="../shared/img/%s" alt="Ảnh căn có dải tên môi giới" loading="lazy">' % f["over"] if f.get("over") else ""
    return '<div class="dev %s"%s%s>%s%s</div>' % (cls, st, extra, inner, over)


def ftext(f, h="h3", pts=True):
    li = "".join('<li><svg class="ic"><use href="#i-tick"/></svg>%s</li>' % E(x) for x in f["pts"]) if pts else ""
    tg = tags(f)
    return ('<div class="ft"><p class="k"><svg class="ic" style="width:16px;height:16px"><use href="#i-%s"/></svg>%s</p>'
            '<%s>%s</%s><p>%s</p>%s%s</div>') % (f["ic"], E(f["k"]), h, E(f["t"]), h, E(f["p"]),
                                                 ("<ul>%s</ul>" % li) if li else "", ('<div class="ftags">%s</div>' % tg) if tg else "")


HEAD = """<!DOCTYPE html>
<html lang="vi" data-palette="{pal}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>TrueNest · Phương án {L} · {name}</title>
<meta name="claude:search" content="{desc}">
<link rel="icon" href="../shared/logo.svg">
<link rel="stylesheet" href="../shared/fonts.css">
<link rel="stylesheet" href="../shared/tokens.css">
<link rel="stylesheet" href="../shared/base.css">
<link rel="stylesheet" href="../shared/showcase.css">
<script src="../shared/icons.js"></script>
<style>
{css}
</style>
</head>
<body{bodyattr}>
<header class="top"><div class="wrap">
  <a class="brand" href="#"><img src="../shared/logo.svg" alt="">TrueNest</a><span class="sp"></span>
  <a class="lnk" href="#mg">Môi giới</a><a class="lnk" href="#kh">Người thuê</a><a class="btn btn-p btn-sm" href="#cta">Dùng thử</a>
</div></header>
"""

PLANS = """<section class="sec" id="gia" style="padding-top:0"><div class="wrap">
  <p class="eyebrow">Gói dành cho môi giới</p><h2 class="h2" style="margin:8px 0 20px">Bắt đầu miễn phí</h2>
  <div class="plans">
    <div class="plan"><h3>Miễn phí</h3><p class="pr num">0 đ</p><p class="muted">Đủ để quản lý nguồn nhà và khách hằng ngày.</p>
      <ul>
        <li><svg class="ic"><use href="#i-tick"/></svg>Không giới hạn số tin quản lý; tối đa 500 ảnh mỗi ngày, 5 căn mỗi lần gửi</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Thêm căn bằng chuyển tiếp hoặc dán bài từ Telegram, Zalo, WhatsApp</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Hồ sơ khách và gợi ý căn hợp với từng khách</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Trang giới thiệu căn theo ngôn ngữ của khách, có so sánh, bản đồ, đặt lịch</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Lịch xem, nhắc trước giờ, ghi giao dịch và hoa hồng</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Nhận khách tìm thuê qua hệ thống TrueNest*</li>
      </ul></div>
    <div class="plan hl"><h3>Premium <span class="tag prem">Thử 14 ngày</span></h3><p class="pr num">149.000 đ</p><p class="muted">mỗi 30 ngày, trả trước, không tự gia hạn.</p>
      <ul>
        <li><svg class="ic"><use href="#i-tick"/></svg>Toàn bộ gói Miễn phí, và:</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Ưu tiên nhận khách từ hệ thống TrueNest</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Trang môi giới cá nhân mang tên bạn, báo cáo hiệu quả căn và trang</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Soạn tin thêm tiếng Trung, Hàn, Nga; mẫu tin nhắn</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Tìm kiếm bằng câu nói thường</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Dashboard thống kê và bản tin thị trường</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>30 tin mới mỗi giờ; đăng yêu cầu liên môi giới không giới hạn</li>
      </ul></div>
  </div>
  <p class="note" style="margin-top:14px">* Phí 25% trên hoa hồng thực nhận, chỉ với khách do TrueNest giới thiệu và chốt hợp đồng trong 90 ngày. Số và câu này đọc từ máy chủ như landing hiện tại.</p>
</div></section>
"""

FAQ = """<section class="sec faq" style="padding-top:0"><div class="wrap" style="max-width:760px">
  <h2 class="h2" style="margin-bottom:12px">Câu hỏi thường gặp</h2>
  <details open><summary>Có cần cài thêm ứng dụng không?</summary><p>Không. Môi giới chỉ cần tài khoản Telegram; tin từ Zalo, WhatsApp vẫn chuyển tiếp được.</p></details>
  <details><summary>Khách tôi tự tìm có bị tính phí không?</summary><p>Không. Phí giới thiệu chỉ áp dụng cho khách giao dịch với bạn thông qua hệ thống TrueNest.</p></details>
  <details><summary>Người thuê có phải trả tiền không?</summary><p>Không. Ember miễn phí cho người thuê.</p></details>
  <details><summary>Ai dùng được lúc này?</summary><p>Daisy đang mở cho môi giới được mời tham gia thử nghiệm. Ember cho người thuê sắp ra mắt.</p></details>
</div></section>
"""

END = """<section class="sec end2" id="cta"><div class="wrap">
  <h2>{h}</h2><p>Hiện dành cho môi giới được mời tham gia thử nghiệm.</p>
  <div class="ctas"><a class="btn btn-w" href="#"><svg class="ic"><use href="#i-send"/></svg>Chat với Daisy trên Telegram</a>
  <a class="sub" href="#kh">Bạn đang tìm nhà? Ember sắp mở cho người thuê →</a></div>
</div></section>
<footer class="foot"><div class="wrap">
  <a class="brand" href="#"><img src="../shared/logo.svg" alt="">TrueNest</a>
  <p>Nền tảng cho thuê nhà tại Đà Nẵng · <a href="#">Điều khoản</a> · <a href="#">Hỏi đáp</a></p>
  <p class="note">Ảnh màn hình chụp 12/12/2026 từ mini app v3 với dữ liệu demo (tên, số điện thoại bịa). Màn chat Daisy là minh hoạ dựng bằng HTML.</p>
</div></footer>
<div class="mock-badge">MẪU {L} · 12/12</div>
"""

GEN = "<!-- gen:why --><!-- /gen:why -->\n{mid}<!-- gen:all --><!-- /gen:all -->\n"


def page(L, folder, name, desc, css, body, end_h, pal="cl", bodyattr="", js=""):
    out = HEAD.format(L=L, name=name, desc=E(desc), css=css.strip(), pal=pal, bodyattr=bodyattr) + body + PLANS + FAQ + END.format(h=end_h, L=L)
    out += ("<script>\n%s\n</script>\n" % js.strip() if js else "") + "</body>\n</html>\n"
    (ROOT / folder).mkdir(exist_ok=True)
    (ROOT / folder / "index.html").write_text(out, encoding="utf-8")
    print(folder, len(out))


# ================================================================ D · Sân khấu
D_CSS = """
.stagewrap{display:grid;gap:0;position:relative}
.stage{position:sticky;top:56px;z-index:2;display:flex;justify-content:center;padding:12px 0 14px;background:var(--bg);
  margin:0 -20px;box-shadow:0 10px 12px -10px var(--line)}
.stage .dev{--pw:min(48vw,220px)}
.stage .dev .sc img{opacity:0}
.stage .dev .sc img.on{opacity:1}
.stage .dev .chatsc.in{position:absolute;inset:0;opacity:0;transition:opacity .45s}
.stage .dev .chatsc.in.on{opacity:1}
.stage .over{opacity:0;transition:opacity .45s}
.stage .over.on{opacity:1}
.steps{display:grid}
.step{min-height:56vh;padding:20px 0 36px}
.step .num{font-size:13px;color:var(--ink-3)}
.prog{position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--line);border-radius:3px;display:none}
.prog i{display:block;width:100%;background:var(--primary);border-radius:3px;height:0}
.part{padding:36px 0 8px}
.part h2{font-size:28px}
@media (min-width:900px){
  .stagewrap{grid-template-columns:1fr 360px;gap:64px}
  .stage{order:2;top:76px;height:calc(100vh - 96px);align-items:center;background:none;padding:0;margin:0;box-shadow:none}
  .stage .dev{--pw:300px}
  .steps{order:1;padding-left:28px;position:relative}
  .prog{display:block}
  .step{min-height:78vh;display:flex;align-items:center;opacity:.35;transition:opacity .3s}
  .step.on{opacity:1}
  .part h2{font-size:44px}
}
"""


def d_section(sid, eyebrow, h2, lead, feats):
    imgs = []
    for i, f in enumerate(feats):
        on = " on" if i == 0 else ""
        if f.get("chat"):
            imgs.append(chat_screen("chatsc in" + on, ' data-i="%d"' % i))
        else:
            imgs.append('<img class="%s" data-i="%d" src="../shared/img/%s" alt="%s" loading="lazy">' % (on.strip(), i, f["img"], E(f["t"])))
    overs = "".join('<img class="over" data-i="%d" src="../shared/img/%s" alt="">' % (i, f["over"]) for i, f in enumerate(feats) if f.get("over"))
    screen = '<div class="sc">%s</div>' % "".join(imgs)
    chats = ""
    steps = "".join('<div class="step%s" data-i="%d"><div><p class="num mono">%02d / %02d</p>%s</div></div>'
                    % (" on" if i == 0 else "", i, i + 1, len(feats), ftext(f)) for i, f in enumerate(feats))
    return ('<section id="%s"><div class="wrap"><div class="part"><p class="eyebrow">%s</p><h2>%s</h2><p class="lead" style="margin-top:8px">%s</p></div>'
            '<div class="stagewrap" data-stage><div class="stage"><div class="dev">%s%s%s</div></div>'
            '<div class="steps"><div class="prog"><i></i></div>%s</div></div></div></section>\n') % (
        sid, eyebrow, h2, lead, screen, chats, overs, steps)


D_JS = """
document.querySelectorAll('[data-stage]').forEach(function(w){
  var steps=[].slice.call(w.querySelectorAll('.step')), shots=w.querySelectorAll('.stage [data-i]'), bar=w.querySelector('.prog i');
  function show(i){steps.forEach(function(s){s.classList.toggle('on',+s.dataset.i===i)});
    shots.forEach(function(s){s.classList.toggle('on',+s.dataset.i===i)});
    if(bar)bar.style.height=((i+1)/steps.length*100)+'%';}
  var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting)show(+e.target.dataset.i)})},{rootMargin:matchMedia('(min-width:900px)').matches?'-45% 0px -45% 0px':'-72% 0px -18% 0px'});
  steps.forEach(function(s){io.observe(s)});
});
"""


def build_d():
    hero = ('<section class="hx"><div class="wrap"><p class="eyebrow">TrueNest · Đà Nẵng</p>'
            '<h1>Một nơi cho mọi việc cho thuê.<br>Môi giới đỡ việc, người thuê đỡ mệt.</h1>'
            '<p class="lead">Cuộn xuống: chữ đổi, màn hình trong máy đổi theo. Mỗi bước là một màn thật của app.</p>'
            '<div class="ctas"><a class="btn btn-p" href="#cta"><svg class="ic"><use href="#i-send"/></svg>Chat với Daisy</a>'
            '<a class="btn btn-g" href="#kh">Tôi đang tìm nhà</a></div></div></section>\n')
    body = hero + d_section("mg", "Cho môi giới · Daisy", "12 việc Daisy làm thay bạn",
                            "Từ lúc nhận tin chủ nhà tới lúc chốt khách.", MG)
    body += GEN.format(mid=d_section("kh", "Cho người thuê · Ember (sắp mở)", "Tìm nhà không phải kể lại nhu cầu 10 lần",
                                     "Một yêu cầu, nhiều môi giới, một buổi xem.", KH))
    page("D", "d-san-khau", "Sân khấu", "Bản mẫu landing TrueNest: một điện thoại dính trên màn hình, cuộn chữ thì màn app trong máy đổi theo; "
         "12 tính năng cho môi giới, 6 cho người thuê, mỗi tính năng một màn app thật.", D_CSS, body,
         "Daisy làm phần lặp lại. Bạn lo phần chốt khách.", js=D_JS)


# ================================================================ E · Một máy
E_CSS = """
.demo{padding:24px 0 40px}
.demo .hd{display:flex;flex-wrap:wrap;align-items:end;justify-content:space-between;gap:14px;margin-bottom:18px}
.demo h2{font-size:28px}
.box{display:grid;gap:16px;align-items:start}
.chips{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none;margin:0 -20px;padding:2px 20px 6px;scroll-snap-type:x mandatory;scroll-padding:0 20px}
.chips::-webkit-scrollbar{display:none}
.chip{position:relative;overflow:hidden;flex:none;scroll-snap-align:start;display:flex;align-items:center;gap:8px;border:0;cursor:pointer;
  background:var(--surface);color:var(--ink-2);box-shadow:inset 0 0 0 1.5px var(--line);border-radius:99px;padding:10px 14px;
  font:600 14px/1 'Be Vietnam Pro',sans-serif;user-select:none;text-align:left}
.chip .ic{width:18px;height:18px}
.chip[aria-selected="true"]{background:var(--primary);color:var(--on-primary);box-shadow:none}
.chip .pg{position:absolute;left:0;bottom:0;height:3px;width:0;background:var(--on-primary);opacity:.6}
.chip .sub{display:none}
.mid{display:flex;justify-content:center;order:3}
.mid .dev{--pw:min(60vw,280px)}
.info{order:2;min-height:150px}
.info .ft ul{display:none}
.info .ft h3{font-size:21px;margin:4px 0}
.info .ft{display:none}
.info .ft.on{display:block;animation:fin .35s ease}
@keyframes fin{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.cnt{font-size:13px;color:var(--ink-3);margin-top:12px}
@media (min-width:900px){
  .demo{padding:56px 0 80px}.demo h2{font-size:44px}
  .box{grid-template-columns:300px 330px 1fr;gap:40px;align-items:center}
  .mid{order:0}.info{order:0}.info .ft ul{display:grid}.info .ft h3{font-size:30px}
  .chips{flex-direction:column;overflow:visible;margin:0;padding:0;gap:4px}
  .chip{border-radius:14px;padding:12px 14px;box-shadow:none;background:transparent;width:100%}
  .chip:hover{background:var(--surface-2)}
  .mid .dev{--pw:300px}
  .info{min-height:0}
}
"""


def e_demo(sid, eyebrow, h2, feats, auto=True):
    chips = "".join('<button class="chip" role="tab" aria-selected="%s" data-i="%d"><svg class="ic"><use href="#i-%s"/></svg>%s<span class="pg"></span></button>'
                    % ("true" if i == 0 else "false", i, f["ic"], E(f["k"])) for i, f in enumerate(feats))
    infos = "".join(ftext(f).replace('<div class="ft">', '<div class="ft%s" data-i="%d">' % (" on" if i == 0 else "", i), 1) for i, f in enumerate(feats))
    devs = "".join(dev(f, cls="", extra=' data-i="%d"%s' % (i, "" if i == 0 else " hidden")) for i, f in enumerate(feats))
    return ('<section class="demo" id="%s"><div class="wrap"><div class="hd"><div><p class="eyebrow">%s</p><h2 style="margin-top:6px">%s</h2></div></div>'
            '<div class="box" data-demo%s><div class="chips" role="tablist">%s</div><div class="mid">%s</div><div class="info">%s'
            '<p class="cnt mono"><span data-n>1</span> / %d · chạm tên tính năng để đổi màn</p></div></div></div></section>\n') % (
        sid, eyebrow, h2, " data-auto" if auto else "", chips, devs, infos, len(feats))


E_JS = """
document.querySelectorAll('[data-demo]').forEach(function(b){
  var chips=[].slice.call(b.querySelectorAll('.chip')), devs=b.querySelectorAll('.mid .dev'), infos=b.querySelectorAll('.info .ft'), n=b.querySelector('[data-n]');
  var cur=0, t0=0, user=false, DUR=6000, raf, visible=false;
  function show(i,fromUser){cur=i;t0=performance.now();if(fromUser)user=true;
    chips.forEach(function(c,k){c.setAttribute('aria-selected',k===i);c.querySelector('.pg').style.width='0'});
    devs.forEach(function(d,k){d.hidden=k!==i});infos.forEach(function(d,k){d.classList.toggle('on',k===i)});n.textContent=i+1;
    if(fromUser)chips[i].scrollIntoView({block:'nearest',inline:'nearest',behavior:'smooth'});}
  chips.forEach(function(c,k){c.addEventListener('click',function(){show(k,true)})});
  new IntersectionObserver(function(es){visible=es[0].isIntersecting;t0=performance.now()},{threshold:.4}).observe(b);
  var reduce=matchMedia('(prefers-reduced-motion:reduce)').matches;
  function tick(now){if(!user&&visible&&!reduce&&b.hasAttribute('data-auto')){var p=(now-t0)/DUR;
      chips[cur].querySelector('.pg').style.width=Math.min(p,1)*100+'%';
      if(p>=1){var nx=(cur+1)%chips.length;show(nx);chips[nx].parentNode.scrollTo({left:chips[nx].offsetLeft-chips[0].offsetLeft,behavior:'smooth'});}}
    raf=requestAnimationFrame(tick);}
  raf=requestAnimationFrame(tick);
});
"""


def build_e():
    hero = ('<section class="hx"><div class="wrap"><p class="eyebrow">TrueNest · Đà Nẵng</p>'
            '<h1>Bấm thử. Đây là app thật.</h1>'
            '<p class="lead">Một chiếc điện thoại, 12 màn cho môi giới, 6 màn cho người thuê. Chạm tên tính năng để xem màn đó, '
            'hoặc để yên cho máy tự chạy.</p></div></section>\n')
    body = hero + e_demo("mg", "Cho môi giới · Daisy", "Daisy làm phần việc lặp lại", MG)
    body += GEN.format(mid=e_demo("kh", "Cho người thuê · Ember (sắp mở)", "Tìm nhà gọn trong một cuộc chat", KH))
    page("E", "e-mot-may", "Một máy", "Bản mẫu landing TrueNest: một điện thoại ở giữa, chạm tên tính năng để đổi sang màn app thật tương ứng, "
         "tự chạy khi không chạm; một máy cho môi giới, một máy cho người thuê, trang ngắn.", E_CSS, body,
         "Mọi việc cho thuê, gọn trong một cuộc chat.", pal="clm", js=E_JS)


# ================================================================ F · Kiểu App Store
F_CSS = """
.rail{padding:28px 0 36px}
.rail .hd{display:flex;align-items:end;justify-content:space-between;gap:12px;margin-bottom:16px}
.rail h2{font-size:28px}
.rail .arw{display:none;gap:8px}
.rail .arw button{width:44px;height:44px;border-radius:50%;border:0;background:var(--surface-2);color:var(--ink);cursor:pointer;display:grid;place-items:center}
.rail .arw button:first-child svg{transform:scaleX(-1)}
.track{display:flex;gap:14px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;padding:4px 20px 10px;margin:0 -20px;scroll-padding:0 20px}
.track::-webkit-scrollbar{display:none}
.frame{flex:none;width:min(78vw,300px);scroll-snap-align:start;border-radius:28px;padding:22px 18px 0;overflow:hidden;
  display:flex;flex-direction:column;background:var(--surface-2)}
.frame.c0{background:var(--hero-bg);color:var(--hero-fg)}
.frame.c0 .k,.frame.c0 p{color:var(--hero-mute)}
.frame.c1{background:var(--surface-2)}
.frame.c2{background:var(--surface);box-shadow:inset 0 0 0 1.5px var(--line)}
.frame .k{font:500 11px/1.3 'JetBrains Mono',monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3)}
.frame h3{font-size:23px;line-height:1.15;margin:8px 0 6px}
.frame p{font-size:14px;color:var(--ink-2);min-height:6.2em}
.frame h3{min-height:2.3em}
.frame p.k{min-height:0}
.frame .ftags{margin-top:8px}
.frame .dev{--pw:min(56vw,210px);margin:16px auto 18px}
.frame .dev .over{width:74%;bottom:30%}
.frame.c0 .tag.prem{background:var(--hero-fg);color:var(--hero-bg)}
.frame.c0 .tag.ill,.frame.c0 .tag{color:var(--hero-fg);background:transparent;box-shadow:inset 0 0 0 1.5px var(--hero-line)}
.frame.c0 .tag.roll{color:var(--hero-fg)}
.dots{display:flex;justify-content:center;gap:6px;margin-top:14px}
.dots i{width:7px;height:7px;border-radius:99px;background:var(--line);transition:width .25s,background .25s}
.dots i.on{width:22px;background:var(--primary)}
.groups{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none;margin:0 -20px 14px;padding:0 20px}
.groups a{flex:none;font:600 13px/1 'Be Vietnam Pro',sans-serif;color:var(--ink-2);text-decoration:none;padding:9px 13px;border-radius:99px;background:var(--surface-2)}
.groups a.on{background:var(--ink);color:var(--bg)}
@media (min-width:744px){.rail h2{font-size:44px}.rail .arw{display:flex}.frame{width:300px}.frame .dev{--pw:220px}.track{margin:0;padding:4px 0 10px}}
"""


def f_rail(sid, eyebrow, h2, feats, groups=None):
    frames = "".join(('<article class="frame c%d" data-g="%s"><p class="k">%s</p><h3>%s</h3><p>%s</p>%s%s</article>')
                     % (i % 3, f.get("g", ""), E(f["k"]), E(f["t"]), E(f["p"]),
                        ('<div class="ftags">%s</div>' % tags(f)) if tags(f) else "", dev(f)) for i, f in enumerate(feats))
    dots = "".join('<i%s></i>' % (' class="on"' if i == 0 else "") for i in range(len(feats)))
    gr = ""
    if groups:
        gr = '<nav class="groups">%s</nav>' % "".join('<a href="#" data-to="%d"%s>%s</a>' % (start, ' class="on"' if j == 0 else "", E(n))
                                                      for j, (n, start) in enumerate(groups))
    return ('<section class="rail" id="%s"><div class="wrap"><div class="hd"><div><p class="eyebrow">%s</p><h2 style="margin-top:6px">%s</h2></div>'
            '<div class="arw"><button aria-label="Trước"><svg class="ic"><use href="#i-arrow"/></svg></button>'
            '<button aria-label="Sau"><svg class="ic"><use href="#i-arrow"/></svg></button></div></div>%s'
            '<div class="track" data-rail>%s</div><div class="dots">%s</div></div></section>\n') % (sid, eyebrow, h2, gr, frames, dots)


F_JS = """
document.querySelectorAll('.rail').forEach(function(r){
  var t=r.querySelector('[data-rail]'), fr=[].slice.call(t.children), dots=r.querySelectorAll('.dots i'), gs=r.querySelectorAll('.groups a');
  function idx(){var x=t.scrollLeft, best=0, d=1e9;fr.forEach(function(f,i){var dd=Math.abs(f.offsetLeft-t.offsetLeft-x-(t.firstElementChild.offsetLeft-t.offsetLeft));if(dd<d){d=dd;best=i}});return best}
  function upd(){var i=idx();dots.forEach(function(d,k){d.classList.toggle('on',k===i)});
    var g=-1;gs.forEach(function(a,k){if(+a.dataset.to<=i)g=k});gs.forEach(function(a,k){a.classList.toggle('on',k===g)});}
  t.addEventListener('scroll',function(){clearTimeout(t._s);t._s=setTimeout(upd,60)});
  function go(i){i=Math.max(0,Math.min(fr.length-1,i));t.scrollTo({left:fr[i].offsetLeft-fr[0].offsetLeft,behavior:'smooth'})}
  var b=r.querySelectorAll('.arw button');if(b.length){b[0].onclick=function(){go(idx()-1)};b[1].onclick=function(){go(idx()+1)}}
  gs.forEach(function(a){a.onclick=function(e){e.preventDefault();go(+a.dataset.to)}});
});
"""


def build_f():
    hero = ('<section class="hx"><div class="wrap"><p class="eyebrow">TrueNest · Đà Nẵng</p>'
            '<h1>Vuốt để xem từng màn.</h1>'
            '<p class="lead">Mỗi khung là một việc, một màn app thật. Môi giới xem hàng đầu, người thuê xem hàng dưới.</p>'
            '<div class="ctas"><a class="btn btn-p" href="#cta"><svg class="ic"><use href="#i-send"/></svg>Chat với Daisy</a>'
            '<a class="btn btn-g" href="#kh">Tôi đang tìm nhà</a></div></div></section>\n')
    groups = [("Đỡ việc", 0), ("Thêm khách", 4), ("Nắm số", 8)]
    body = hero + f_rail("mg", "Cho môi giới · Daisy", "Đỡ việc, thêm khách, nắm số", MG, groups)
    body += GEN.format(mid=f_rail("kh", "Cho người thuê · Ember (sắp mở)", "Tìm nhà không còn mệt", KH))
    page("F", "f-kieu-store", "Kiểu App Store", "Bản mẫu landing TrueNest theo kiểu ảnh giới thiệu app trên App Store: băng khung vuốt ngang, "
         "mỗi khung một tiêu đề lớn và một màn app thật, có chấm chỉ vị trí và nút nhảy nhóm; trang rất ngắn.", F_CSS, body,
         "Vuốt hết rồi? Thử với căn của bạn.", pal="cl", js=F_JS)


# ================================================================ G · Một căn
G = [  # (giờ, ai, tiêu đề chương, câu chuyện, id tính năng, ảnh thay riêng cho chương hoặc None)
 ("Thứ Năm 08:10", "mg", "Chủ nhà gửi tin trong nhóm Zalo",
  "Chị Yến chuyển tiếp bài cho Daisy. Daisy đọc ra căn 3PN Sông Hàn Residence, 28 triệu, 7 ảnh; chị chỉ bấm «Đúng rồi».", "fwd", None),
 ("08:12", "mg", "Đăng Facebook trước khi uống xong cà phê",
  "Bài đã soạn sẵn theo kênh. Chạm Chia sẻ: ảnh tự lên, mỗi ảnh có dải tên và số của chị Yến.", "post", None),
 ("10:30", "mg", "Ivan nhắn bằng tiếng Nga",
  "Ivan cần 3PN ở Sơn Trà, 25–48 triệu, dọn vào 22/12. Chị Yến dán tin nhắn; Daisy ghi ngân sách, khu vực và ngôn ngữ của Ivan.", "client", None),
 ("10:32", "mg", "Daisy thấy 3 căn hợp, có Sông Hàn",
  "Mỗi căn ghi rõ vì sao khớp. Chị Yến chọn cả 3.", "match", "app/g-match.webp"),
 ("10:35", "kh", "Ivan mở một link tiếng Nga",
  "Ivan xem 3 căn bằng tiếng Nga, so sánh, lưu căn và xin lịch xem ngay trên trang. Không ai phải dịch.", "send", "app/g-share.webp"),
 ("Thứ Sáu 19:00", "kh", "Ivan chọn giờ một lần cho cả buổi",
  "Số điện thoại của Ivan chỉ tới chị Yến khi chị xác nhận giờ xem.", "r-sched", None),
 ("Chủ nhật 10:00", "mg", "Buổi xem nằm sẵn trong lịch",
  "Chị Yến xác nhận bằng một chạm; Daisy nhắc trước giờ và chép sẵn tin báo giờ để gửi Ivan.", "viewings", "app/g-viewings.webp"),
 ("Chủ nhật 12:00", "kh", "Ivan ghi cảm nhận sau buổi xem",
  "Ivan chấm từng căn và nhận danh sách câu nên hỏi chủ nhà trước khi cọc.", "r-debrief", None),
 ("Thứ Hai", "mg", "Chị Yến biết link nào đã làm việc",
  "Sông Hàn: 13 lượt xem, 4 lượt liên hệ; Zalo mang lại nhiều liên hệ nhất. Gợi ý: lần sau gửi qua Zalo trước.", "lreport", None),
]
CLIENT = dict(id="client", k="Hồ sơ khách", ic="users", t="Hồ sơ khách từ một tin nhắn",
              p="Dán tin nhắn nhu cầu; Daisy ghi ngân sách, khu vực, số phòng và ngôn ngữ của khách.", pts=[], img="app/g-client.webp")


def g_find(fid):
    return next(f for f in MG + KH + [CLIENT] if f["id"] == fid)


G_CSS = """
.story{position:relative}
.rails{position:sticky;top:56px;z-index:5;background:var(--bg);border-bottom:1px solid var(--line)}
.rails .wrap{display:flex;align-items:center;gap:10px;height:44px;font-size:13px}
.rails .bar{flex:1;height:4px;border-radius:4px;background:var(--surface-2);overflow:hidden}
.rails .bar i{display:block;height:100%;width:0;background:var(--primary);transition:width .2s}
.rails .who{display:flex;gap:10px;color:var(--ink-3)}
.rails .who b{display:inline-flex;align-items:center;gap:5px;font-weight:600}
.rails .who b::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--primary)}
.rails .who b.kh::before{background:var(--acc-teal)}
.ch{min-height:calc(100svh - 100px);display:grid;align-content:center;gap:22px;padding:36px 0;border-bottom:1px solid var(--line)}
.ch .t{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.ch .when{font:600 13px/1 'JetBrains Mono',monospace;color:var(--ink-3)}
.who1{display:inline-flex;align-items:center;gap:6px;height:26px;padding:0 10px;border-radius:99px;font:600 12px/1 'Be Vietnam Pro',sans-serif;
  background:var(--primary);color:var(--on-primary)}
.who1.kh{background:var(--acc-teal);color:var(--white)}
.ch h2{font-size:28px;margin-top:6px}
.ch .story-p{font-size:17px;color:var(--ink);margin-top:10px}
.ch .ft{margin-top:16px;padding:16px;border-radius:18px;background:var(--surface);box-shadow:var(--shadow)}
.ch .ft h3{font-size:18px;margin:6px 0 4px}
.ch .ft p:not(.k){display:none}
.ch .ft{padding:12px 14px}
.ch .vis{display:flex;justify-content:center}
.ch .vis .dev{--pw:min(56vw,240px)}
.ch{min-height:0}
.intro{padding:24px 0 8px}
.cast{display:flex;gap:10px;margin-top:18px;flex-wrap:wrap}
.cast div{display:flex;align-items:center;gap:10px;padding:10px 14px 10px 10px;border-radius:16px;background:var(--surface);box-shadow:var(--shadow);font-size:14px;line-height:1.3}
.cast i{width:36px;height:36px;border-radius:50%;display:grid;place-items:center;font:700 14px/1 'Space Grotesk',sans-serif;font-style:normal;background:var(--primary);color:var(--on-primary)}
.cast i.kh{background:var(--acc-teal);color:var(--white)}
.tally{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:20px}
.tally div{padding:16px;border-radius:18px;background:var(--surface);box-shadow:var(--shadow)}
.tally b{display:block;font-size:28px}
.tally span{font-size:13px;color:var(--ink-3)}
@media (min-width:900px){
  .ch{grid-template-columns:1fr 340px;gap:64px;min-height:calc(100vh - 100px)}
  .ch .ft p:not(.k){display:block;font-size:14px}
  .ch:nth-child(even){grid-template-columns:340px 1fr}
  .ch:nth-child(even) .vis{order:-1}
  .ch h2{font-size:44px}
  .ch .vis .dev{--pw:300px}
}
"""


def build_g():
    hero = ('<section class="hx"><div class="wrap"><p class="eyebrow">TrueNest · Đà Nẵng · một căn, năm ngày</p>'
            '<h1>Theo chân một căn từ nhóm Zalo tới buổi xem.</h1>'
            '<p class="lead">Căn 3PN Sông Hàn Residence và khách Ivan, nói tiếng Nga. 9 màn app thật, cùng một bộ dữ liệu demo; tên và số là bịa.</p>'
            '<div class="cast"><div><i>Y</i><span><b>Chị Yến</b><br>môi giới · dùng Daisy</span></div>'
            '<div><i class="kh">I</i><span><b>Ivan</b><br>người thuê · nói tiếng Nga</span></div></div></div></section>\n')
    rails = ('<div class="rails"><div class="wrap"><span class="mono" data-c>1/%d</span><span class="bar"><i data-b></i></span>'
             '<span class="who"><b>Môi giới</b><b class="kh">Người thuê</b></span></div></div>\n') % len(G)
    chs = []
    for i, (when, who, h, story, fid, img) in enumerate(G):
        f = dict(g_find(fid))
        if img:
            f["img"] = img
        if fid.startswith("r-"):
            f["tags"] = f.get("tags", []) + ["other"]
        sid = ' id="mg"' if i == 0 else (' id="kh"' if fid == "send" else "")
        badge = '<span class="who1%s">%s</span>' % (" kh" if who == "kh" else "", "Chị Yến · Daisy" if who == "mg" else "Ivan · người thuê")
        chs.append(('<article class="ch"%s data-ch><div><div class="t">%s<span class="when">%s</span></div><h2>%s</h2>'
                    '<p class="story-p">%s</p>%s</div><div class="vis">%s</div></article>') % (
            sid, badge, E(when), E(h), E(story), ftext(f, pts=False), dev(f)))
    story = '<div class="story">%s<div class="wrap">%s</div></div>\n' % (rails, "".join(chs))
    rest = ('<section class="sec" style="padding-bottom:24px"><div class="wrap"><p class="eyebrow">Ngoài câu chuyện</p>'
            '<h2 class="h2" style="margin-top:6px">Còn mấy việc Daisy làm mỗi ngày</h2><div class="tally">'
            '<div><b class="num">Zalo</b><span>Lưu tin ngay trong Zalo, gõ LUU hoặc BO</span></div>'
            '<div><b class="num">/m/</b><span>Trang môi giới mang tên bạn (Premium)</span></div>'
            '<div><b class="num">≤ 2</b><span>chạm từ trang chính tới việc hay dùng</span></div></div></div></section>\n')
    js = """
var chs=[].slice.call(document.querySelectorAll('[data-ch]')), c=document.querySelector('[data-c]'), b=document.querySelector('[data-b]');
var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){var i=chs.indexOf(e.target);c.textContent=(i+1)+'/'+chs.length;b.style.width=((i+1)/chs.length*100)+'%'}})},{rootMargin:'-50% 0px -49% 0px'});
chs.forEach(function(x){io.observe(x)});
"""
    body = hero + story + GEN.format(mid=rest)
    page("G", "g-mot-can", "Một căn, năm ngày", "Bản mẫu landing TrueNest kể chuyện một căn hộ Sông Hàn Residence từ lúc chủ nhà gửi tin trong nhóm Zalo "
         "tới buổi xem và báo cáo hiệu quả, xen kẽ góc nhìn môi giới (Daisy) và người thuê (Ember); mỗi chương một màn app thật.",
         G_CSS, body, "Căn tiếp theo của bạn có thể đi nhanh như vậy.", pal="clo", js=js)


if __name__ == "__main__":
    build_d(); build_e(); build_f(); build_g()
