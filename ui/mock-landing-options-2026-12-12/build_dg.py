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
 dict(id="bridge", k="Zalo · WhatsApp", ic="swap", t="Lưu tin cho thuê ngay từ Zalo",
      p="Liên kết tài khoản Zalo một lần bằng mã. Sau đó, thấy tin đăng nào trên Zalo hoặc WhatsApp bạn cứ chuyển tiếp; gõ LUU để lưu vào kho, BO để bỏ qua.",
      pts=["Không phải thoát ra vào lại để nhập tay từng căn", "Tin chuyển tiếp tự động đổ về Daisy thành bài đăng hoàn chỉnh"], img="app/bridges.webp"),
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


def dev(f, pw=None, cls="", extra="", sbar=False):
    st = ' style="--pw:%s"' % pw if pw else ""
    sb = SBAR if sbar else ""  # H (Khanh 13/12): mọi máy có status bar 9:41 như mock hoàn chỉnh
    if sbar:
        cls = (cls + " sb").strip()
    if f.get("chat"):
        inner = chat_screen().replace('<div class="chead">', sb + '<div class="chead">', 1)
    else:
        inner = '<div class="sc">%s<img src="../shared/img/%s" alt="%s" loading="lazy"></div>' % (sb, f["img"], E(f["t"]))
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
<link rel="preload" href="../shared/fonts/db92f684a8be.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="../shared/fonts/3abedf1c5144.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="../shared/fonts/f5afbb40bcac.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="../shared/fonts/4d966fea578d.woff2" as="font" type="font/woff2" crossorigin>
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

H_PLANS = """<section class="sec" id="mg-goi" style="padding-top:0"><div class="wrap">
  <p class="eyebrow">Gói dịch vụ TrueNest</p><h2 class="h2" style="margin:8px 0 20px">Quản lý miễn phí. Nâng cấp để mở rộng cơ hội kinh doanh.</h2>
  <div class="pbox" data-plans>
  <div class="pseg" role="tablist" aria-label="Chọn gói"><button type="button" role="tab" id="pt-free" aria-controls="pp-free" aria-selected="true" tabindex="0">Miễn phí</button><button type="button" role="tab" id="pt-prem" aria-controls="pp-prem" aria-selected="false" tabindex="-1">Premium</button></div>
  <div class="plans">
    <div class="plan on" role="tabpanel" id="pp-free" aria-labelledby="pt-free"><h3>Miễn phí</h3><p class="pr num">0 đ</p><p class="muted">Đầy đủ công cụ quản lý công việc môi giới hằng ngày.</p>
      <ul>
        <li><svg class="ic"><use href="#i-tick"/></svg>Lưu trữ tin đăng không giới hạn, tối đa 500 ảnh/ngày và chia sẻ tối đa 5 căn mỗi lần.</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Tự động tạo tin đăng từ tin nhắn chuyển tiếp qua Telegram, Zalo và WhatsApp.</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Quản lý nhu cầu khách hàng và tự động thông báo khi có căn phù hợp.</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Trang giới thiệu căn hỗ trợ 5 ngôn ngữ, tích hợp bản đồ và đặt lịch xem nhà.</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Quản lý lịch xem nhà, nhắc hẹn, ghi nhận giao dịch và hoa hồng.</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Nhận thêm khách thuê từ TrueNest.*</li>
      </ul></div>
    <div class="plan hl" role="tabpanel" id="pp-prem" aria-labelledby="pt-prem" aria-hidden="true" inert><h3>Premium <span class="tag prem">Dùng thử 14 ngày</span></h3><p class="pr num">299.000 đ<small>/tháng</small></p><p class="muted">Toàn bộ quyền lợi của gói Miễn phí, cùng các công cụ phát triển thương hiệu và mở rộng cơ hội kinh doanh.</p>
      <ul>
        <li><svg class="ic"><use href="#i-tick"/></svg>Ưu tiên tiếp nhận khách thuê từ TrueNest.</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Trang cá nhân mang thương hiệu riêng, tích hợp báo cáo lượt xem.</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Tạo bài đăng Facebook bằng 5 ngôn ngữ và lưu mẫu tin nhắn cá nhân.</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Tìm kiếm căn từ mạng lưới môi giới không giới hạn.</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Tải hình ảnh mang thương hiệu cá nhân, không kèm logo TrueNest.</li>
        <li><svg class="ic"><use href="#i-tick"/></svg>Thống kê hiệu quả từng tin đăng và phân tích mặt bằng giá thuê tại Đà Nẵng.</li>
      </ul></div>
  </div>
  </div>
<script>(function(s){var b=[].slice.call(s.querySelectorAll('[role=tab]')),p=[].slice.call(s.querySelectorAll('[role=tabpanel]'));function go(i,f){b.forEach(function(x,k){var o=k===i;x.setAttribute('aria-selected',o);x.tabIndex=o?0:-1;p[k].classList.toggle('on',o);if(o){p[k].removeAttribute('aria-hidden');p[k].removeAttribute('inert')}else{p[k].setAttribute('aria-hidden','true');p[k].setAttribute('inert','')}});s.style.setProperty('--pi',i);if(f)b[i].focus()}b.forEach(function(x,k){x.onclick=function(){go(k)};x.onkeydown=function(e){var d=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;if(d){e.preventDefault();go((k+d+b.length)%b.length,1)}}})})(document.currentScript.previousElementSibling)</script>
  <p class="note" style="margin-top:14px">* Phí dịch vụ bằng 25% hoa hồng thực nhận, chỉ áp dụng đối với giao dịch thành công trong vòng 90 ngày với khách hàng do TrueNest giới thiệu. Không thu phí đối với khách hàng do bạn tự tìm.<br>Gói Premium được thanh toán trước cho 30 ngày sử dụng và không tự động gia hạn.<br>Phí quảng bá tin đăng là 25.000 đ/căn, chỉ tính phí khi khách mở xem. Phí được thanh toán bằng credit riêng, không bao gồm trong gói dịch vụ.</p>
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
.chip .pg{position:absolute;left:0;bottom:0;height:3px;width:100%;transform:scaleX(0);transform-origin:left;background:var(--on-primary);opacity:.6}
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
  var chips=[].slice.call(b.querySelectorAll('.chip')), devs=b.querySelectorAll('.mid>[data-i]'), infos=b.querySelectorAll('.info .ft'), n=b.querySelector('.info [data-n]');
  var cur=0, t0=0, user=false, DUR=6000, raf, visible=false, tl=null;
  // tab có máy bấm thử (chat → mini app): tự chạy chuỗi khi mở tab, xong chuỗi mới sang tab sau
  function tryOf(i){var d=devs[i];return d&&d.matches('.try')?d:null}
  function show(i,fromUser){var o=tryOf(cur);if(o&&o._stop)o._stop();cur=i;t0=performance.now();tl=null;if(fromUser)user=true;
    var nt=tryOf(i);if(nt&&nt._play&&visible)setTimeout(function(){if(cur===i)nt._play()},400);
    chips.forEach(function(c,k){c.setAttribute('aria-selected',k===i);c.querySelector('.pg').style.transform='scaleX(0)'});
    devs.forEach(function(d,k){d.hidden=k!==i});infos.forEach(function(d,k){d.classList.toggle('on',k===i)});n.textContent=i+1;
    if(fromUser){var sc=b.querySelector('.chips'),r=chips[i].getBoundingClientRect(),q=sc.getBoundingClientRect();if(sc.scrollWidth>sc.clientWidth&&(r.left<q.left||r.right>q.right))sc.scrollTo({left:sc.scrollLeft+r.left-q.left-20,behavior:'smooth'});}}
  chips.forEach(function(c,k){c.addEventListener('click',function(){show(k,true)})});
  new IntersectionObserver(function(es){var was=visible;visible=es[0].isIntersecting;t0=performance.now();if(visible&&!raf)raf=requestAnimationFrame(tick);var nt=tryOf(cur);
    if(nt&&nt._play&&visible&&!was&&nt._st().cur===0&&!nt._st().busy)nt._play()},{threshold:.4}).observe(b);
  var reduce=matchMedia('(prefers-reduced-motion:reduce)').matches;
  function tick(now){if(!user&&visible&&!reduce&&b.hasAttribute('data-auto')){var p=(now-t0)/DUR,tt=tryOf(cur);
      if(tt&&tt._st){var q=tt._st();if(q.cur<q.N-1||q.busy){tl=null;p=(q.cur+.5)/q.N*.95}else{if(!tl)tl=now;p=.95+(now-tl)/3500*.05}}
      chips[cur].querySelector('.pg').style.transform='scaleX('+Math.min(p,1).toFixed(4)+')';
      if(p>=1){var nx=(cur+1)%chips.length;show(nx);var sc=b.querySelector('.chips');if(sc.scrollWidth>sc.clientWidth)sc.scrollTo({left:sc.scrollLeft+chips[nx].getBoundingClientRect().left-sc.getBoundingClientRect().left-20,behavior:'smooth'});}}
    raf=visible?requestAnimationFrame(tick):0;}
  raf=0;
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


# Câu chữ theo giọng landing hiện tại (landing/src/strings.json, Khanh 14/12): câu đầy đủ, «người đi thuê», «tin cho thuê», «giao dịch».
_COPY = {
 "fwd": ("Nhập căn", "Biến tin đăng thành thẻ căn đầy đủ",
         "Chuyển tiếp hoặc dán tin đăng từ nhóm Zalo, Telegram. Daisy tự động trích xuất giá thuê, vị trí, số phòng, hình ảnh và chỉ hỏi lại phần còn thiếu.",
         ["Không cần nhập lại từng thông tin", "Phát hiện ngay căn đã có trong danh mục", "Điểm chất lượng tin chỉ ra mục cần bổ sung"]),
 "bridge": ("Zalo · WhatsApp", "Lưu tin cho thuê ngay từ Zalo",  # đặc tả 14/12 D.1
            "Liên kết tài khoản Zalo một lần bằng mã. Sau đó, thấy tin đăng nào trên Zalo hoặc WhatsApp bạn cứ chuyển tiếp; gõ LUU để lưu vào kho, BO để bỏ qua.",
            ["Không phải thoát ra vào lại để nhập tay từng căn", "Tin chuyển tiếp tự động đổ về Daisy thành bài đăng hoàn chỉnh"]),
 "post": ("Đăng bài", "Đăng tin lên Facebook, Zalo kèm hình ảnh trong 2 chạm",
          "Daisy soạn sẵn bài đăng theo từng kênh và ngôn ngữ. Khi bạn chọn Chia sẻ, hình ảnh được tải lên và nội dung đã được sao chép sẵn, bạn chỉ cần dán vào ô soạn bài.",
          ["Hình ảnh tải về kèm tên, số điện thoại và đường dẫn trang của bạn", "Bài đăng tiếng Việt, tiếng Anh; thêm tiếng Trung, Hàn và Nga với gói Premium"]),
 "today": ("Hôm nay", "Nắm việc trong ngày ngay khi mở ứng dụng",
           "Trang chính tổng hợp lịch xem, yêu cầu chờ xác nhận và khách đang cần căn. Chạm vào từng mục để xử lý ngay.",
           ["Hiển thị tối đa 3 mục việc, phần còn lại trong «Xem tất cả»", "Bản tin việc buổi sáng, trưa và tối trên Telegram"]),
 "match": ("Khớp yêu cầu", "Đề xuất căn khớp ngay khi thêm khách",
           "Dán tin nhắn nhu cầu của khách, Daisy đối chiếu với danh mục nhà bạn đang quản lý và giải thích vì sao từng căn khớp.",
           ["Khi có tin cho thuê mới, Daisy báo ngay khách nào đang tìm", "Miễn phí, không giới hạn"]),
 "send": ("Gửi khách", "Trang giới thiệu căn theo ngôn ngữ của khách",
          "Chọn tối đa 5 căn để tạo một trang giới thiệu bằng tiếng Việt, Anh, Hàn, Trung hoặc Nga, kèm bảng so sánh, bản đồ và công cụ đặt lịch xem.",
          ["Trang hiển thị tên, số điện thoại và Zalo của bạn", "Biết khi khách mở trang và bấm liên hệ"]),
 "xbroker": ("Liên môi giới", "Tìm căn cùng các môi giới khác",
             "Đăng nhu cầu của khách lên mạng lưới môi giới TrueNest; tên và số điện thoại của khách được giữ kín. Hai bên cùng xác nhận rồi mới mở liên hệ.",
             ["Gói Miễn phí đăng 3 yêu cầu, nhận yêu cầu không giới hạn", "Gói Premium đăng yêu cầu không giới hạn"]),
 "mpage": ("Trang cá nhân", "Trang giới thiệu riêng mang tên bạn",
           "Một đường dẫn gồm các căn bạn chọn, bộ lọc và bản đồ; khách tự xem, lưu căn, so sánh và đặt lịch với bạn.",
           ["Chọn căn nổi bật, ẩn những căn không muốn hiển thị", "Gắn đường dẫn vào phần giới thiệu Facebook, Zalo"]),
 "lreport": ("Hiệu quả tin", "Theo dõi hiệu quả từng tin cho thuê",
             "Mỗi căn có số lượt xem, lượt liên hệ theo kênh, lịch xem và gợi ý chỉnh sửa tin. Trang cá nhân cho biết khách đến từ Zalo hay Facebook.",
             ["Gợi ý cụ thể: đổi ảnh bìa, ghi rõ giá thuê, gửi qua kênh hiệu quả hơn", "Gói Miễn phí xem được lượt gửi, lượt xem và lượt liên hệ"]),
 "viewings": ("Lịch xem", "Khách tự đặt lịch, bạn chỉ cần xác nhận",
              "Khách chọn giờ xem ngay trên trang giới thiệu căn. Daisy nhắc bạn trước giờ hẹn và soạn sẵn tin báo giờ để gửi khách.",
              ["Ghi nhận kết quả từng căn sau buổi xem", "Ghi giao dịch và theo dõi hoa hồng theo tháng"]),
 "market": ("Thị trường", "Bản tin giá thuê hằng tuần",
            "Giá chào thuê và mức giá khách sẵn sàng trả theo quận và số phòng, kèm việc nên làm với từng căn của bạn.",
            ["Biết căn nào đang chào giá cao hơn mức khách trả", "Số liệu tổng hợp từ tin cho thuê TrueNest theo dõi tại Đà Nẵng"]),
 "dash": ("Dashboard", "Số liệu công việc trong một màn hình",
          "Số căn đang mở cho thuê, khách mới, lịch xem, hoa hồng đã chốt và tình trạng danh mục, theo ngày hoặc chu kỳ 7 và 30 ngày.",
          ["Thống kê theo tháng với gói Premium"]),
 "client": ("Hồ sơ khách", "Tạo hồ sơ khách từ một tin nhắn",
            "Dán tin nhắn nhu cầu, Daisy ghi nhận ngân sách, khu vực, số phòng và ngôn ngữ của khách.", []),
 "r-need": ("Nhu cầu", "Nêu nhu cầu một lần",
            "Viết nhu cầu như một tin nhắn, bằng tiếng Việt, Anh, Nga, Trung hoặc Hàn; thả ghim nơi bạn muốn ở trên bản đồ.",
            ["Không cần lặp lại yêu cầu với từng môi giới"]),
 "r-offers": ("Đề xuất", "Nhận đề xuất từ nhiều môi giới",
              "Các căn khớp nhu cầu từ nhiều môi giới được tập hợp tại một nơi; căn khớp tiêu chí nhất hiển thị đầu tiên.",
              ["Hỏi thêm về căn bằng câu hỏi gợi ý sẵn"]),
 "r-compare": ("So sánh", "Đặt các căn đã lưu cạnh nhau",
               "Đối chiếu giá thuê, tiền cọc, diện tích và nội thất trên cùng một bảng, không cần tìm lại ảnh chụp màn hình.",
               ["Nhận thông báo khi căn đã lưu đổi giá hoặc đã cho thuê"]),
 "r-sched": ("Lịch xem", "Một buổi xem cho cả danh sách",
             "Chọn khung giờ rảnh một lần, môi giới chốt giờ cụ thể. Ember nhắc bạn tối hôm trước kèm những việc nên chuẩn bị.",
             ["Chọn lại khung giờ khác khi kế hoạch thay đổi"]),
 "r-debrief": ("Sau buổi xem", "Đánh giá sau khi xem, chuẩn bị trước khi đặt cọc",
               "Ghi đánh giá cho từng căn sau buổi xem và nhận gợi ý những câu nên hỏi chủ nhà trước khi đặt cọc.",
               ["Đánh giá môi giới; điểm công khai được tổng hợp ẩn danh"]),
 "r-privacy": ("Quyền riêng tư", "Số điện thoại chỉ được chia sẻ khi lịch xem được xác nhận",
               "Môi giới chỉ nhận số điện thoại của bạn khi xác nhận giờ xem. Mục Quyền riêng tư liệt kê những môi giới đã nhận số; bạn có thể xóa hồ sơ bất cứ lúc nào.", []),
}
for _f in MG + KH + [CLIENT]:
    if _f["id"] in _COPY:
        _f["k"], _f["t"], _f["p"], _f["pts"] = _COPY[_f["id"]]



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


# ================================================================ H · Phương án chốt (Claude đề xuất 12/12)
# Khung chữ của A + phần trưng bày kiểu E (một máy, 11 màn MG chia 3 nhóm, 6 màn KH) + app bấm thử ở đầu trang.
# Luồng bấm thử chụp 12/12 từ app thật, cùng căn Sông Hàn + khách Ivan (Khanh: khách dùng tiếng Anh): MG 4 chạm, khách 2 chạm.
# Luồng bấm thử (Khanh 12/12: «thiếu từng bước tương tác với bot... fw tin thì bot hỏi thêm và xác nhận»).
# Mọi câu của Daisy dưới đây do chính code bot sinh ra trên DB demo (scratchpad sim_intake.py, môi giới đã đặt mặc định cọc 2 / thuê 12 tháng; Khanh 12/12 «bỏ bớt phần hỏi thông tin mặc định»):
# intake/feat_intake._confirm_summary, _finalize_after_confirm, _ask_missing, listings.edit_value_cb (câu «Đã lưu»),
# db/listing_match_notice, broker_clients/feat_sendclient._compose + sent_confirm_text, db/viewings.format_share_booking_lines,
# feat_viewings.band_hour_rows. Câu «Đã xác nhận lịch xem» theo mẫu v1 của landing đang chạy (TN_DEMOS, Khanh duyệt).
CARD = ("Em tóm tắt lại tin này nhé:\n\n↗️ (chuyển tiếp từ Zalo · Chủ nhà Sông Hàn)\n\n🏠 Loại: Căn hộ 3PN\n"
        "📍 Địa chỉ: Sông Hàn Residence, Trần Hưng Đạo, Sơn Trà, An Hải (An Hải Bắc), tầng 24, căn C2402\n"
        "💰 Giá: 28tr/tháng\n💵 Cọc: 2 tháng (mặc định)\n📆 Thuê tối thiểu: 12 tháng (mặc định)\n📐 Diện tích: 112m²\n🛏️ Phòng ngủ: 3 | 🛁 Phòng tắm: 2\n🛋️ Nội thất: Full\n"
        "📱 SĐT: 0900000101\n📸 Ảnh: 7 ảnh\n✨ Điểm nổi bật:\n• View sông\n• Gần cầu Rồng\n• Phòng gym\n• Chỗ đậu ô tô\n\n"
        "Đúng hết chưa chị? Chỗ nào chưa đúng chị gõ lại luôn (vd: 2PN, giá 13tr).")
CARD_ROWS = [["✅ Đúng rồi, lưu tin"], ["✨ Thêm điểm nổi bật"], ["✏️ Sửa", "📱 Sửa trong app"]]
FWD = ("me", "Cho thuê 3PN Sông Hàn Residence, 28tr/th, full nội thất, view sông, tầng 24, trống ngay, "
              "không nuôi thú cưng. LH 0900000101", "Chuyển tiếp từ Zalo · Chủ nhà Sông Hàn")
SAVED = ("bot", "Đã lưu ✅ (🏠 3PN · Sông Hàn Residence, 28tr/tháng 🟢 mới)\n\nNhập tiếp căn nữa không?", [["➕ Nhập tiếp"], ["✅ Xong"]])
MATCH = ("bot", "🏠 Căn vừa đăng 3PN · Sông Hàn Residence phù hợp với 1 khách của chị:\n1. Ivan Petrov — Sơn Trà, 3PN, tối đa 48.000.000đ\n"
                "   ✅ Khớp: nhận khách nước ngoài, hợp thời hạn thuê", [["1. Gửi cho Ivan Petrov"], ["Tắt thông báo này"]])
LINK = "https://truenest.vn/s/DvFKul1LHQo5"
EN_MSG = ("Hi Ivan Petrov! I found 1 property matching your needs:\n\n1. 🏠 3BR apartment — Song Han Residence, Tran Hung Dao, "
          "Son Tra: VND 28M/month\n   📐 112m², Fully furnished\n   ✨ River view, Near the Dragon Bridge, Gym\n"
          "🔗 View photos and details:\n" + LINK + "\n\nWould you like to view it? 😊")
COMPOSE = ("bot", EN_MSG + "\n\n<i>👆 Tin nhắn đã soạn xong (🇬🇧 English)</i>",
           [["📋 Copy tin nhắn"], ["📝 Đổi mẫu"], ["✅ Đã gửi cho khách"], ["🌐 Đổi ngôn ngữ"], ["⬅️ Chọn lại"]])
SENT = ("bot", "Em đã ghi gửi 1 căn cho <b>Ivan Petrov</b> ✓. Anh ấy mở link đặt lịch xem là em báo chị ngay. Nếu anh ấy trả lời "
               "qua Zalo hay WhatsApp, chị bấm [Khách đã chọn căn] để ghi lại.\n🌐 " + LINK, [["Khách đã chọn căn"], ["☰ Trang chính"]])
BOOK = ("bot", "📅 <b>Khách vừa đặt lịch xem!</b>\n\n👤 Ivan Petrov\n📱 0905 ••• 209 · Khách chọn WhatsApp\n"
               "🏠 3PN · Sông Hàn Residence · 28tr\n📍 Trần Hưng Đạo, An Hải\n📅 Muốn xem: Chủ nhật, 13/12 · buổi sáng",
        [["✅ 09:00", "✅ 10:00", "✅ 11:00"], ["🕙 Giờ khác", "🚫 Từ chối"], ["👀 Xem chi tiết"], ["Nhắn WhatsApp"]])
DONE = ("bot", "Đã xác nhận lịch xem ✓\n🕙 Chủ nhật, 13/12 lúc 10:00\n👤 Ivan Petrov · 📱 0905 ••• 209 · Khách chọn WhatsApp",
        [["Nhắn WhatsApp"], ["☰ Trang chính"]])
DAY11 = ("day", "11 tháng 12")
DAY12 = ("day", "12 tháng 12")
DAY13 = ("day", "13 tháng 12")
BOOK = BOOK[:3] + ("19:05",)
DONE = DONE[:3] + ("19:06",)
# Mỗi bước: (màn, nút đang chờ chạm, ai làm, chú thích). Màn là list tin chat, hoặc (ảnh app, vùng chạm).
RECV = ("bot", "Đã nhận ảnh, em đang đọc tin của chị…", None)
# cả demo là MỘT cuộc chat liền mạch: mỗi bước giữ các tin trước đó; tin bot sửa tại chỗ (báo hợp → lời nhắn
# soạn sẵn → đã ghi gửi) thì thay đúng chỗ, như bot thật dùng edit_message_text.
# SAVEMSG (main 12/12): chạm «Đúng rồi, lưu tin» giữ thẻ căn (chỉ bỏ nút), «Đã lưu ✅» là tin MỚI (intake/feat_intake._keep_card_send_new).
CARD_KEPT = ("bot", CARD, None)
CTX = [FWD, RECV, CARD_KEPT, SAVED]
TRY = [
 ([DAY11, FWD, RECV], "*", "mg",
  "Chuyển tiếp tin Zalo cho Daisy."),
 ([DAY11, FWD, RECV, ("bot", CARD, CARD_ROWS)], "✅ Đúng rồi, lưu tin", "mg",
  "Daisy đọc ra thẻ căn."),
 ([DAY11] + CTX + [MATCH], "1. Gửi cho Ivan Petrov", "mg",
  "Daisy báo: hợp với Ivan."),
 ([DAY11] + CTX + [COMPOSE], "✅ Đã gửi cho khách", "mg",
  "Lời nhắn tiếng Anh viết sẵn, chép gửi Ivan."),
 ([DAY11] + CTX + [SENT], LINK, "mg",
  "Sang phía Ivan: mở link."),
 (("app/h-en-fit.webp", [0.3256, 0.9305, 0.6359, 0.0585]), None, "kh",
  "Trang căn bằng tiếng Anh."),
 (("app/h-book-fit.webp", [0.0744, 0.635, 0.4462, 0.0512]), None, "kh",
  "Ivan chọn ngày và buổi xem."),
 ([DAY11] + CTX + [SENT[:2] + (None,), DAY12, BOOK], "✅ 10:00", "mg",
  "Daisy báo, bạn chốt giờ."),
 ([DAY11] + CTX + [SENT[:2] + (None,), DAY12, BOOK[:2] + (None, "19:05"), DONE], None, "mg",
  "Đã chốt lịch xem 10:00."),
]
H_GROUPS = [("Vận hành hằng ngày", ["bridge", "post", "today"]), ("Kết nối khách thuê", ["match", "send", "xbroker", "mpage"]),
            ("Theo dõi hiệu quả", ["viewings", "lreport", "market"])]

H_CSS = """
/* phần đã khuất (.off do IntersectionObserver gắn): dừng mọi hoạt ảnh lặp, trình duyệt không phải vẽ lại ngầm */
/* chỉ nhắm đúng các hoạt ảnh lặp (luật «.off *» bắt tính lại kiểu cả khối mỗi lần vào/ra màn hình = giật khi cuộn) */
.off .phone::after,.off .tm.typing i,.off .pring::after,.off .hot::after,.off .tap::after,.off [data-next]::after{animation-play-state:paused!important}
/* hero kiểu phòng trưng bày (C): nền đêm, vòng cung 5 màn app, kèm giới thiệu TrueNest + 2 trợ lý */
.hh{background:var(--night-bg);color:var(--night-ink);overflow:hidden;padding:30px 0 0}
.hh .eyebrow{color:var(--night-ink-2)}
.hh h1{font-size:40px;line-height:1.05;letter-spacing:-.03em;margin-top:10px;color:var(--night-ink)}
.hh h1 .c{color:var(--night-signal)}
.hh .lead{margin-top:14px;color:var(--night-ink-2);max-width:620px}
.bi{display:inline-block;width:.95em;height:.95em;vertical-align:-.12em;margin-right:.25em}
.btn .bi{width:.95em;height:.95em;flex:none;vertical-align:-.12em}  /* 16/12: trong nút icon robot đáy ngang đáy chữ */
.asxs{display:grid;gap:10px;margin-top:20px;max-width:760px}
.asx{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;align-items:start;padding:14px;border-radius:18px;box-shadow:inset 0 0 0 1.5px var(--night-line);color:var(--night-ink);text-decoration:none}
.asx .av{grid-row:span 2;width:40px;height:40px;border-radius:12px;display:grid;place-items:center;background:var(--night-signal);color:var(--night-on-signal)}
.asx .av svg{width:24px;height:24px}
.asx.off .av{background:transparent;color:var(--night-ink);box-shadow:inset 0 0 0 1.5px var(--night-line)}
.asx b{font-size:17px;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.asx b small{font:600 11px/1 'Be Vietnam Pro',sans-serif;padding:4px 8px;border-radius:99px;box-shadow:inset 0 0 0 1.5px var(--night-line);color:var(--night-ink-2)}
.asx .d{font-size:14px;line-height:1.4;color:var(--night-ink-2)}
.hh .ctas{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}
.hh .btn-p{background:var(--night-signal);color:var(--night-on-signal)}
.hh .btn-g{color:var(--night-ink);box-shadow:inset 0 0 0 1.5px var(--night-line)}
.cnt{display:flex;gap:22px;margin-top:26px}
.cnt div{display:grid}
.cnt .num{font-size:34px;color:var(--night-ink)}
.cnt span{font-size:12px;color:var(--night-ink-2)}
.cnt div{grid-template-columns:auto 1fr;align-items:center;column-gap:8px}
.cnt div{flex:none}.hh .cnt{justify-content:space-between;max-width:620px}.cnt span{grid-column:1/-1;white-space:nowrap}
.cnt .ic{width:22px;height:22px;color:var(--night-signal)}
@media (max-width:389px){.hh .cnt{gap:12px}.hh .cnt span{font-size:11.5px}}
/* vòng cung hero chạy như slideshow (Khanh 12/12): 5 vị trí cung giữ nguyên, các màn trượt qua; máy giữa to nhất, trên cùng */
.wall{position:relative;height:calc(var(--pw)*2.11 + 52px);margin-top:30px;--pw:185px;--x1:-.75;--x2:-1.24;--y1:34px;--y2:78px;--s1:.865;--s2:.757}
.wall .phone{position:absolute;left:50%;top:0;margin-left:calc(var(--pw)/-2);transform-origin:50% 0;box-shadow:0 30px 60px var(--scrim);
  transform:translate(calc(var(--pw)*var(--x,0)),var(--y,0px)) rotate(var(--r,0deg)) scale(var(--s,1));z-index:var(--z,3);opacity:var(--o,1);
  transition:transform .9s cubic-bezier(.2,.8,.2,1),opacity .7s ease}
.wall .phone .scr img{height:100%;object-fit:cover;object-position:top}
/* máy hero đủ như mock hoàn chỉnh (Khanh 13/12): có status bar 9:41 + tai thỏ, ảnh nằm dưới thanh, không bị cắt */
.wall .phone{--u:calc(var(--pw)*.0094)}.wall .phone::before{display:none}.wall .phone .scr{position:relative;padding-top:calc(var(--u)*10.5)}.wall .sbar{background:var(--bg)}
.wall .phone[data-slot="0"]{--x:0;--y:0px;--r:0deg;--s:1;--z:5}
.wall .phone[data-slot="-1"]{--x:var(--x1);--y:var(--y1);--r:-4deg;--s:var(--s1);--z:4}
.wall .phone[data-slot="1"]{--x:calc(var(--x1)*-1);--y:var(--y1);--r:4deg;--s:var(--s1);--z:4}
.wall .phone[data-slot="-2"]{--x:var(--x2);--y:var(--y2);--r:-9deg;--s:var(--s2);--z:3}
.wall .phone[data-slot="2"]{--x:calc(var(--x2)*-1);--y:var(--y2);--r:9deg;--s:var(--s2);--z:3}
.wall .phone[data-slot="-3"]{--x:calc(var(--x2)*1.5);--y:140px;--r:-14deg;--s:.6;--z:1;--o:0}
.wall .phone[data-slot="3"]{--x:calc(var(--x2)*-1.5);--y:140px;--r:14deg;--s:.6;--z:1;--o:0}
@media (max-width:767px){.wall{--pw:236px;--x1:-.8;--y1:26px;--s1:.86}  /* 16/12: to hơn (210→236px), máy giữa chồng lên hai máy bên ~35px */
  .wall .phone[data-slot="2"],.wall .phone[data-slot="-2"]{--o:0}}
.wall .scr{position:relative}.wall .hpo{position:absolute;z-index:3;border-radius:10px;background-repeat:no-repeat;font-style:normal;pointer-events:none;transition:transform .6s cubic-bezier(.2,1.25,.35,1),box-shadow .6s;transform-origin:50% 50%}
.wall .hpo.up{transform:scale(1.14) translateY(-6px);box-shadow:var(--shadow-lg),0 0 0 2px var(--night-signal)}.wall .hb{position:absolute;left:0;right:0;z-index:2;background-repeat:no-repeat;font-style:normal;animation:hbin .55s cubic-bezier(.2,.8,.3,1) backwards}
@keyframes hbin{from{opacity:0;transform:translate3d(0,14px,0)}to{opacity:1;transform:none}}
.wall .phone[data-slot="0"]::after{content:"";position:absolute;inset:-1px;border-radius:inherit;box-shadow:0 0 0 2px var(--night-signal);opacity:0;animation:ring 3.4s ease-in-out infinite}
@keyframes ring{40%{opacity:.55}100%{opacity:0}}
/* hiện dần lúc vào trang và khi cuộn tới */
@keyframes up{from{opacity:0;transform:translateY(18px)}}
.hh .wrap>*{animation:up .7s cubic-bezier(.2,.8,.2,1) both}
.hh .wrap>:nth-child(2){animation-delay:.08s}.hh .wrap>:nth-child(3){animation-delay:.16s}.hh .wrap>:nth-child(4){animation-delay:.24s}
.hh .wrap>:nth-child(5){animation-delay:.32s}.hh .wrap>:nth-child(6){animation-delay:.4s}.hh .wrap>.wall{animation-delay:.45s;animation-duration:1s}
.rv{opacity:0;transform:translateY(24px);transition:opacity .7s ease,transform .7s cubic-bezier(.2,.8,.2,1)}
.rv.in{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){.hh .wrap>*,.wall .phone{animation:none;transition:none}.rv{opacity:1;transform:none;transition:none}}
.tr{padding:36px 0 28px}
.tr .wrap{display:grid;gap:22px}
.tr .hd p.t{margin-top:10px;color:var(--ink-2);max-width:520px}
.tr .steps{margin-top:14px;display:grid;gap:6px;font-size:14px;color:var(--ink-2);padding:0;list-style:none}
.tr .steps li{display:flex;gap:8px;align-items:baseline}
.tr .steps i{font:600 12px/1 'Space Grotesk',sans-serif;font-style:normal;min-width:20px;height:20px;border-radius:99px;display:inline-grid;place-items:center;background:var(--surface-2)}
.try{display:grid;justify-items:center;gap:12px;overflow-anchor:none}  /* tin trong máy dịch chỗ thì trình duyệt không tự cuộn trang theo */
.try{--pw:min(84vw,320px,calc((100svh - 150px)*.462));--u:calc((var(--pw) - 12px)/100)}
.try .dev .zw>img,.try .dev .zw>.tgw{opacity:0;visibility:hidden;transition:opacity .35s,visibility 0s .35s;pointer-events:none}
.try .dev .zw>.on{opacity:1;visibility:visible;transition:opacity .35s,visibility 0s;pointer-events:auto}
/* hiệu ứng kiểu video quảng cáo app: tin hiện dần, «đang gõ», máy nghiêng, tin/nút cần chạm bật ra khỏi máy */
.zw{position:absolute;inset:0}
.tgw .nw{display:none}
.tgs .tday{align-self:center;margin:calc(var(--u)*1.2) 0;padding:calc(var(--u)*.7) calc(var(--u)*2.6);border-radius:99px;background:var(--surface-2);color:var(--ink-2);font-size:calc(var(--u)*2.9);font-weight:600;line-height:1.3}
.tgw .nw{display:none}.tgw .tday.nw.in{display:block;animation:none}
.tgw .nw.in{display:block;animation:pop .45s cubic-bezier(.2,1.2,.3,1) backwards}
.tgw .kb.nw.in{display:flex;animation-delay:.08s}
.tgw .tm.me.nw.in{animation-name:popr}
@keyframes pop{from{opacity:0;transform:translateY(12px) scale(.92);transform-origin:0 100%}}
@keyframes popr{from{opacity:0;transform:translateX(24px) scale(.94)}}
.tm.typing{animation:pop .3s ease-out backwards;display:flex;gap:4px;padding:9px 11px;align-self:flex-start}
.tm.typing i{width:6px;height:6px;border-radius:50%;background:var(--ink-3);animation:dot 1s infinite}
.tm.typing i:nth-child(2){animation-delay:.15s}.tm.typing i:nth-child(3){animation-delay:.3s}
@keyframes dot{0%,60%,100%{opacity:.3;transform:none}30%{opacity:1;transform:translateY(-3px)}}
.try{position:relative}
.try .dev{transition:transform .8s cubic-bezier(.2,.8,.2,1);transform-style:preserve-3d}
.try{--tilt:rotateY(-18deg) rotateX(10deg) rotateZ(-3deg)}  /* góc nghiêng gốc, bạn giữ 14/12 cho mọi khổ màn hình */
/* bảng tuỳ chọn của bản mẫu (không thuộc trang thật) */
.try .dev{transform:translate(-33.333%,-33.333%) perspective(3000px) rotateY(var(--fy,0deg)) scale(.3333)}
.try.tilt .dev{transform:translate(-33.333%,-33.333%) perspective(3000px) var(--tilt) rotateY(var(--fy,0deg)) scale(.3067)}
.try .dimv{position:absolute;inset:0;z-index:5;border-radius:24px;background:var(--scrim);opacity:0;transition:opacity .5s ease;pointer-events:none}
.try.dim .dimv{opacity:0}
.try .hot{opacity:0;transition:opacity .3s}  /* ô chạm vẫn bấm được; vòng nhấn hiện trên khối nổi, không hiện lại ở chỗ gốc */
.pop{position:absolute;z-index:8;outline:2px solid transparent;outline-offset:2px;display:flex;flex-direction:column;gap:5px;opacity:0;pointer-events:none;transform-origin:50% 50%;
  transition:transform .55s cubic-bezier(.45,0,.4,1),opacity .12s linear .55s;font:500 calc(var(--u)*3.7)/1.38 'Be Vietnam Pro',sans-serif;color:var(--ink)}
.pop.on{opacity:1;pointer-events:auto;transition:transform .6s cubic-bezier(.3,1.12,.4,1),opacity 0s}
/* nhãn chạm và nút được nhấn có lớp riêng: mờ / co lại không bắt cả khối nổi vẽ lại mỗi khung */
.pop .tap,.pop [data-next]{will-change:transform,opacity}
/* hạ về màn: bóng và viền nhấn mờ dần cùng lúc, lúc đổi sang tin thật không còn gì khác nhau (Khanh 13/12) */
/* hạ xong thì tin thật đã nằm đúng chỗ bên dưới, lớp nổi mờ đi .18 giây (chỉ opacity, không vẽ lại); nhãn chạm mờ trước khi hạ */
.pop.dn .tap{opacity:0;transition:opacity .2s}
/* chat → chat: màn mới bắt đầu y hệt màn cũ nên đổi tức thì, không mờ chồng hai màn (Khanh 13/12) */
/* chỉ gắn lên đúng hai màn cũ/mới: gắn lên cả máy với luật kết thúc bằng * bắt tính lại kiểu cho mọi phần tử của máy = khung giật */
.try .dev .zw>.cut{transition:none!important}
/* màn mini app: từng khối của màn từ trên cao hạ xuống mặt máy */
.sl{position:absolute;z-index:7;outline:1px solid transparent;outline-offset:1px;background-repeat:no-repeat;pointer-events:none;animation:land .55s cubic-bezier(.25,.8,.3,1) both}
.sl.cd{background:var(--surface);animation-name:landc}
@keyframes land{from{opacity:0;transform:translateZ(100px) translateY(-20px)}45%{opacity:1}to{opacity:1;transform:translateZ(1px)}}
@keyframes landc{from{opacity:0;transform:translateZ(100px) translateY(-20px)}45%{opacity:1}to{opacity:1;transform:none}}
.try .dev .zw>img.bld{opacity:0}
.tgw .ghost{visibility:hidden}
.tgw .was{transition:opacity .35s ease,transform .35s ease}.tgw .was.out{opacity:0;transform:scale(.97)}
.tm.ed .tt{font-style:italic}
.pop [data-next],.pop .tap,.pop .pim,.pop a{cursor:pointer}
.pop>.tm,.pop>.kb,.pop>.kr{width:100%;max-width:none;align-self:stretch;margin:0}.pop>.tm{box-shadow:var(--shadow-lg)}
.pop .tm .ph img{width:100%;height:auto;aspect-ratio:4/3;object-fit:cover;display:block}
.pop .kr span{box-shadow:var(--shadow-lg)}
.pop .kr span[data-next]{box-shadow:0 0 0 3px var(--signal)}
.pop .tap{position:relative;align-self:center;margin-top:8px;white-space:nowrap;font:600 1.15em/1 'Be Vietnam Pro',sans-serif;padding:8px 12px;border-radius:99px;
  background:var(--primary);color:var(--on-primary);}
.pop .pim{position:relative;overflow:hidden;border-radius:12px;box-shadow:var(--shadow-lg),0 0 0 3px var(--signal);background:var(--bg)}
.pop .pim img{position:absolute;max-width:none}
.pop .pim.z{box-shadow:var(--shadow-lg)}.pop .pring{position:absolute;border-radius:12px;box-shadow:0 0 0 3px var(--signal);pointer-events:none}
.pop .pring::after{content:"";position:absolute;inset:-3px;border-radius:inherit;box-shadow:0 0 0 3px var(--signal);animation:hotr 1.6s ease-out infinite}
.pop .prs{animation:prs .3s ease}
@keyframes prs{50%{transform:scale(.93)}}
.rip{position:absolute;z-index:6;width:60px;height:60px;margin:-30px 0 0 -30px;border-radius:50%;background:var(--signal);opacity:0;pointer-events:none}
.rip.go{animation:rip .55s ease-out}
@keyframes rip{from{opacity:.45;transform:scale(.2)}to{opacity:0;transform:scale(2.4)}}
@media (prefers-reduced-motion:reduce){.try .dev,.try.tilt .dev{transition:none;transform:translate(-33.333%,-33.333%) scale(.3333)}.dimv{display:none}.pop{display:none}
  .tgw .was{display:none}.tgw .nw{display:block}.tgw .kb.nw{display:flex}.rip{display:none}.try .hot{opacity:1}}
/* chat kiểu Telegram, dựng bằng HTML, chữ là câu thật của bot */
.tgw{position:absolute;inset:0;contain:strict}
.tgw[data-next]{cursor:pointer}
/* chat kiểu Telegram, cùng số đo với khung máy ở landing hiện tại (đơn vị --u = 1% bề rộng màn) */
.tgw .tap{position:absolute;z-index:3;left:50%;top:calc(var(--u)*19);transform:translateX(-50%);white-space:nowrap;font:600 calc(var(--u)*3.7)/1 'Be Vietnam Pro',sans-serif;padding:calc(var(--u)*2.4) calc(var(--u)*3.6);border-radius:99px;background:var(--primary);color:var(--on-primary);box-shadow:0 0 0 3px var(--signal);}
.tgw .tap{display:none}
@media (prefers-reduced-motion:reduce){.tgw .tap{display:block}}
/* chữ tin nhắn đậm 500 (bạn 14/12 «chữ trong tin nhắn»): chữ chỉ ~11px trên trang, nét 400 qua phép thu nhỏ 3D bị mỏng, rỗ */
.tgc{position:absolute;inset:0;display:flex;flex-direction:column;background:var(--bg);font:500 calc(var(--u)*3.7)/1.38 'Be Vietnam Pro',sans-serif}
.tgh{flex:none;height:calc(var(--u)*14.4);background:var(--surface);border-bottom:1px solid var(--line);display:flex;align-items:center;gap:calc(var(--u)*3);padding:0 calc(var(--u)*3.6);
  font:600 calc(var(--u)*4)/1.2 'Be Vietnam Pro',sans-serif;color:var(--ink)}
.tgh i{width:calc(var(--u)*9.7);height:calc(var(--u)*9.7);border-radius:50%;background:var(--primary);color:var(--on-primary);flex:none;display:grid;place-items:center;font:700 calc(var(--u)*4.1)/1 'Be Vietnam Pro',sans-serif;font-style:normal}
/* thẻ «Bot này có thể làm gì?» rộng 92%, chữ 3,45u (bạn 14/12 «chữ trong khung bot»): chữ 3,15u ~9,5px trên trang bị rỗ; rộng ra để chữ to mà xuống dòng như cũ */
.tgd{flex:none;align-self:center;width:92%;margin-bottom:calc(var(--u)*1.5);overflow:hidden;border-radius:calc(var(--u)*3.9);background:var(--surface);border:1px solid var(--line);color:var(--ink);font-size:calc(var(--u)*3.45);line-height:1.3}
.tgdt{padding:calc(var(--u)*3) calc(var(--u)*3.4)}.tgv{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;background:var(--surface-2)}.dev .sc .tgh i img{position:static;width:100%;height:100%;border-radius:50%;display:block;object-fit:cover;opacity:1}
.tgd b{display:block;text-align:center;font-weight:600;margin-bottom:calc(var(--u)*1.6)}
.tgh small{display:block;font-weight:400;color:var(--ink-2);font-size:calc(var(--u)*3.2)}
.tgs{flex:1;min-height:0;padding:calc(var(--u)*2) calc(var(--u)*2.6);display:flex;flex-direction:column;justify-content:flex-end;gap:calc(var(--u)*1.3);overflow:hidden}
.tgm{flex:none;height:calc(var(--u)*13.8);background:var(--surface);border-top:1px solid var(--line);display:flex;align-items:center;padding:0 calc(var(--u)*3.6);font-size:calc(var(--u)*3.8);color:var(--ink-3)}
.tm{max-width:88%;padding:calc(var(--u)*1.8) calc(var(--u)*2.6) calc(var(--u)*1.1);border-radius:calc(var(--u)*3.9);border:1px solid var(--line);background:var(--surface);color:var(--ink);overflow-wrap:anywhere;flex:none}
.tm .tt{display:block;text-align:right;font-style:normal;font-size:calc(var(--u)*2.8);margin-top:calc(var(--u)*.3);color:var(--ink-3)}
.tm.bot{align-self:flex-start;border-bottom-left-radius:calc(var(--u)*1)}
.tm.me{align-self:flex-end;background:var(--primary);color:var(--on-primary);border-color:var(--primary);border-bottom-right-radius:calc(var(--u)*1)}
.tm.me .tt{color:var(--on-primary)}
.tm .fw{font-size:calc(var(--u)*3.2);color:var(--on-primary);border-left:calc(var(--u)*.8) solid var(--on-primary);padding-left:calc(var(--u)*1.8);margin-bottom:calc(var(--u)*1.3);line-height:1.3}
.tm .ph{display:grid;grid-template-columns:1fr 1fr;gap:2px;border-radius:calc(var(--u)*2.6);overflow:hidden;margin-bottom:calc(var(--u)*1.3);position:relative}
.tgc .tm .ph img{position:static;inset:auto;width:100%;height:auto;aspect-ratio:4/3;object-fit:cover;display:block;opacity:1}
.tm .ph span{position:absolute;right:6px;bottom:5px;font-size:.85em;color:var(--white);font-weight:600}
.tm a[data-next]{position:relative;display:inline-block;color:var(--link);text-decoration:underline;cursor:pointer;border-radius:4px;box-shadow:0 0 0 3px var(--signal);outline:4px solid transparent;outline-offset:6px;transform:translateZ(0)}
/* link trong máy 2×: khung dày gấp đôi, khối riêng (inline-block + lớp riêng) để khung không vỡ thành nét đứt khi máy nghiêng */
.try .dev .tm a[data-next]{border-radius:8px;padding:0 4px;margin:0 -4px;box-shadow:0 0 0 6px var(--signal);outline:8px solid transparent;outline-offset:10px}
.kb{display:flex;flex-direction:column;gap:calc(var(--u)*.8);max-width:88%;width:88%;flex:none}
.kr{display:flex;gap:calc(var(--u)*.8)}
.kr span{flex:1;min-width:0;text-align:center;padding:calc(var(--u)*1.8) calc(var(--u)*1);border-radius:calc(var(--u)*2.3);background:var(--surface-2);color:var(--ink);border:1px solid var(--line);
  font:500 calc(var(--u)*3.45)/1.2 'Be Vietnam Pro',sans-serif;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kr span[data-next]{overflow:visible;cursor:pointer;box-shadow:0 0 0 3px var(--signal);;position:relative;z-index:1}
/* khung máy giống landing hiện tại: viền mực mỏng, bo 30px, tỉ lệ 600/1298, thanh trạng thái 9:41 có đảo */
.try .dev{outline:2px solid transparent;outline-offset:2px;width:var(--pw);aspect-ratio:600/1298;padding:0;border:6px solid var(--phone-frame);border-radius:30px;background:var(--bg);box-sizing:border-box}
.try .dev::after{display:none}
.try .dev .sc{position:absolute;inset:0;aspect-ratio:auto;border-radius:24px}
.sbar{position:absolute;z-index:3;left:0;right:0;top:0;height:calc(var(--u)*10.5);background:var(--surface);color:var(--ink);display:flex;align-items:center;justify-content:space-between;padding:calc(var(--u)*1.6) calc(var(--u)*8) 0;transition:background .35s}
.try.app .sbar{background:var(--bg)}
.sbar b{font:600 calc(var(--u)*4)/1 'Be Vietnam Pro',sans-serif;letter-spacing:.01em}
.sbar:before{content:'';position:absolute;left:50%;top:calc(var(--u)*2.4);width:calc(var(--u)*25);height:calc(var(--u)*6.6);margin-left:calc(var(--u)*-12.5);border-radius:99px;background:var(--phone-frame)}
.sbar span{display:flex;align-items:center;gap:calc(var(--u)*1.8)}
.sbar svg{display:block;height:calc(var(--u)*3.1);width:auto}
.try .zw{top:calc(var(--u)*10.5)}
.try .dev .zw>img{object-fit:fill}
.try .scv{position:absolute;left:0;top:0;width:100%;overflow:hidden;z-index:2;pointer-events:none}
.try .scv img{display:block;width:100%;max-width:none;transition:transform 1.6s cubic-bezier(.45,.05,.2,1);will-change:transform}
.hot{position:absolute;z-index:4;border:0;padding:0;background:transparent;cursor:pointer;border-radius:14px;box-shadow:0 0 0 3px var(--signal);}
.hot::after,.tap::after,.kr span[data-next]::after,.tm a[data-next]::after{content:"";position:absolute;inset:-3px;border-radius:inherit;box-shadow:0 0 0 3px var(--signal);pointer-events:none;animation:hotr 1.6s ease-out infinite;outline:4px solid transparent;outline-offset:6px}
@keyframes hotr{0%{opacity:.95;transform:scale(1)}75%{opacity:0;transform:scale(1.07)}100%{opacity:0;transform:scale(1.07)}}
/* vòng nhấn trong chat: chỉ bước đang hiện có hoạt ảnh (bước ẩn không giữ hoạt ảnh nào); trước đây mọi bước giữ hoạt ảnh tạm dừng, bật/tắt .dim bắt trình duyệt tính lại ~140 hoạt ảnh một lượt = khung giật lúc đổi màn */
.tgw [data-next]::after{animation:none}.try.dim .tgw.on [data-next]::after{animation:hotr 1.6s ease-out infinite}
@media (prefers-reduced-motion:reduce){.hot::after,.tap::after,.kr span[data-next]::after,.tm a[data-next]::after{animation:none}}
/* chữ nét trong máy nghiêng (Khanh 13/12: «răng cưa»): có perspective thì Chrome vẽ nội dung máy ở độ phân giải thấp (đo độ nét còn ~1/2).
   Dựng máy to GẤP --k LẦN (--pw2) rồi thu 1/k trong chính phép 3D: trình duyệt vẽ ở độ phân giải cao hơn, cỡ nhìn thấy giữ nguyên.
   Lề âm trả chỗ trong bố cục về đúng cỡ cũ; các số px bên trong máy (viết theo k = 2) nhân --q = k/2 để nhìn như cũ.
   14/12 (bạn báo còn răng cưa, giữ nguyên góc): k từ 2 lên 3, GPU có dư điểm ảnh để làm mịn mép và chữ khi xoay; đo k = 4 không hơn k = 3. */
.try{--k:3;--q:calc(var(--k)/2)}
.mid>.try[hidden]{display:none}.mid .try .dev{--pw:inherit}.mid>.try .cap{max-width:var(--pw)}
/* chú thích bước lên trên máy, chữ nhỏ (bạn 14/12 «hơi nhiều khoảng trắng, phần giải thích nhỏ lại, đưa lên trên»): ngữ cảnh ở trên, điều khiển sát dưới máy */
/* khối «Vì sao …» trên điện thoại (bạn 14/12): thẻ bằng cao, hít từng thẻ, thẻ sau ló ~15–20 %, 5 chấm theo vị trí cuộn */
/* 6 lý do (bạn 15/12): máy tính xếp 3 cột × 2 hàng thay vì 5 cột */
@media (min-width:1024px){.why-h .whys:has(> .wy:nth-child(6)){grid-template-columns:repeat(3,minmax(0,1fr))}}
@media (max-width:1023px){.why-h .whys{align-items:stretch;scroll-padding-inline:20px;overscroll-behavior-x:contain}.why-h .wy{width:calc(80vw - 16px);max-width:340px;scroll-snap-stop:always}}
/* ---- Khối 4 «Bộ công cụ chuyên sâu» (bạn 14/12) ---- */
.tools .h2{margin-top:8px;max-width:760px}.tools .lead{margin-top:10px;max-width:640px}
.tseg{position:sticky;top:var(--toph,57px);z-index:6;margin:18px 0 14px;display:grid;grid-template-columns:repeat(3,1fr);background:color-mix(in srgb,var(--bg) 80%,transparent);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);border-bottom:1px solid color-mix(in srgb,var(--ink) 8%,transparent);--ti:0}
/* tab gạch chân (bạn 14/12): không khung nền, vạch mảnh dưới cả hàng, gạch 2px màu nút dưới tab đang chọn */
.tseg .tind{position:absolute;left:0;bottom:-1px;height:2px;width:calc(100%/3);border-radius:2px;background:var(--primary);
  transform:translateX(calc(var(--ti)*100%));transition:transform .32s cubic-bezier(.3,.7,.2,1)}
.tseg button{border:0;background:transparent;color:var(--ink-3);font:600 13px/1.3 'Be Vietnam Pro',sans-serif;padding:10px 4px 11px;cursor:pointer;
  min-height:48px;text-wrap:balance;transition:color .2s;user-select:none;-webkit-tap-highlight-color:transparent}
.tseg button[aria-selected="true"]{color:var(--ink)}
.tseg button:focus-visible{outline:2px solid var(--primary);outline-offset:-2px}
/* mọi tab chồng cùng một ô lưới: khung cao bằng tab cao nhất, đổi tab không xô trang */
.tstage{display:grid}
.tpane{grid-area:1/1;display:grid;gap:14px;align-content:start;opacity:0;visibility:hidden;transform:translateY(8px);transition:opacity .28s ease,transform .28s ease,visibility 0s .28s}
.tpane.on{opacity:1;visibility:visible;transform:none;transition:opacity .28s ease,transform .28s ease,visibility 0s}
@media (prefers-reduced-motion:reduce){.tpane,.tpane.on,.tseg .tind{transition:none}}
/* 3 tính năng nằm thẳng trên nền trang, ngăn bằng vạch mảnh, mục cuối không vạch (bạn 14/12: bớt cảm giác nhiều thẻ chồng nhau) */
.tcards{display:grid}
.tcard{display:grid;grid-template-columns:auto 1fr;gap:12px;align-items:start;padding:14px 2px;border-bottom:1px solid var(--line)}.tcard:last-child{border-bottom:0}
.tcard .chipic{width:32px;height:32px;border-radius:9px;margin-top:1px}.tcard .chipic .ic{width:17px;height:17px}
.tcard h3{font-size:15px;line-height:1.3}.tcard p{margin-top:4px;font-size:13.5px;line-height:1.5;color:var(--ink-2)}
.tcard code{font:500 12.5px/1 'JetBrains Mono',monospace;background:var(--surface-2);padding:2px 5px;border-radius:5px;color:var(--ink)}
/* mockup: khung trắng bo 16, cao vừa phải */
.tmk{min-width:0}  /* màn minh hoạ tràn trên nền trang, không hộp (bạn 14/12) */
.tmh{display:flex;align-items:center;gap:6px;font-size:12.5px;color:var(--ink-2)}.tmh .ic{width:15px;height:15px;color:var(--primary)}.tmh b{color:var(--ink)}
.tsp{display:flex;gap:6px;margin:0 0 12px}.tsp span{flex:1;text-align:center;font:600 12px/1 'Be Vietnam Pro',sans-serif;padding:8px 4px;border-radius:99px;border:1px solid var(--line);color:var(--ink-2);white-space:nowrap}
.tsp span.on{background:var(--primary);border-color:var(--primary);color:var(--on-primary)}
.tph{margin:0;border-radius:16px;overflow:hidden;aspect-ratio:16/9;background:var(--surface-2)}.tph img{width:100%;height:100%;object-fit:cover;object-position:50% 100%;display:block}  /* giữ dải tên ở đáy ảnh */
.tli{display:flex;justify-content:space-between;align-items:flex-end;gap:10px;margin-top:10px}.tli b{font-size:14px;display:block}.tli small{font-size:12px;color:var(--ink-3)}
.tli p{font:700 22px/1 'Space Grotesk',sans-serif;white-space:nowrap}.tli p small{font:500 11px 'Be Vietnam Pro',sans-serif}
.tlang{display:flex;align-items:center;gap:5px;margin-top:10px;padding-top:10px;border-top:1px solid var(--line)}.tlang small{font-size:12px;color:var(--ink-3);margin-right:auto}
.tlang span{font:500 11.5px/1 'JetBrains Mono',monospace;padding:6px 8px;border-radius:8px;background:var(--surface-2);color:var(--ink-2)}.tlang span.on{background:var(--primary);color:var(--on-primary)}
.tm-nguon{width:100%}.tmh1{margin-bottom:10px}.tmh2{margin-top:14px;padding-top:12px;border-top:1px solid var(--line)}.tm-nguon{grid-template-rows:auto 1fr}.tm-song .tmh1{margin-bottom:-8px}.tph{max-height:200px}@media (max-width:384px){.tmo{display:none}.mvf{min-height:738px!important}}.tmr{margin-left:auto;padding-left:8px;font-size:11px;color:var(--ink-3);white-space:nowrap}.tm-song .tmh2{margin-top:0}.tmh3{margin-top:16px;padding-top:14px}.tmh3+.tkc{margin-top:10px}.tmh2+.tlang{border-top:0;padding-top:0;margin-top:8px}  /* khung xem trước cuộn được (bạn 14/12): chừa lề kem hai bên để vẫn vuốt được trang ngoài */
.mvf{position:relative;height:450px;border-radius:20px;border:1px solid color-mix(in srgb,var(--ink) 8%,transparent);overflow:hidden;background:var(--surface);isolation:isolate}
.mvs{height:100%;overflow-y:auto;-webkit-overflow-scrolling:touch;scrollbar-width:thin;font-size:12.5px;line-height:1.4;color:var(--ink)}
.mvs::-webkit-scrollbar{width:3px}.mvs::-webkit-scrollbar-thumb{background:var(--line);border-radius:9px}
.mvu{position:sticky;top:0;z-index:2;display:flex;align-items:center;justify-content:center;gap:5px;height:30px;font:500 11.5px/1 'Be Vietnam Pro',sans-serif;color:var(--ink-3);
  background:color-mix(in srgb,var(--surface) 88%,transparent);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);border-bottom:1px solid color-mix(in srgb,var(--ink) 6%,transparent)}
.mvu .ic{width:11px;height:11px}
/* bố cục theo trang /m/ thật (webapp/broker_page.py, MPROFILE + MAVALEFT 10/12), thu nhỏ ~0,85 cho khung */
.mvc{position:relative;height:104px;background:var(--photo-bg)}.mvc>img{width:100%;height:100%;object-fit:cover;object-position:50% 62%;display:block}
.mvlg{position:absolute;right:10px;top:9px;display:flex;align-items:center;gap:3px;padding:5px 8px;border-radius:99px;background:color-mix(in srgb,var(--surface) 92%,transparent);font:600 11px/1 'Be Vietnam Pro',sans-serif;color:var(--ink)}
.mvlg .ic{width:12px;height:12px}
.mvp{padding:0 14px}
.mva{width:72px;height:72px;margin-top:-36px;border-radius:50%;box-shadow:0 0 0 3px var(--surface);background:color-mix(in srgb,var(--acc-blue) 18%,var(--surface));color:var(--acc-blue);
  display:grid;place-items:center;font:600 30px/1 'Be Vietnam Pro',sans-serif;position:relative}
.mvn{display:flex;align-items:center;gap:8px;margin-top:9px}.mvn b{font:700 17px/1.2 'Be Vietnam Pro',sans-serif}
.mvn i{flex:none;width:16px;height:16px;border-radius:50%;background:var(--primary);color:var(--on-primary);display:grid;place-items:center}.mvn i .ic{width:10px;height:10px;stroke-width:3}
.mvn span{margin-left:auto;display:inline-flex;align-items:center;gap:5px;padding:6px 10px;border-radius:10px;border:1px solid var(--line);font:600 11.5px/1 'Be Vietnam Pro',sans-serif}.mvn span .ic{width:13px;height:13px;color:var(--primary)}
.mvm{margin-top:3px;font:500 12px/1.4 'Space Grotesk',sans-serif;color:var(--ink-2)}
.mvo{display:flex;align-items:center;gap:5px;margin-top:3px;font-size:12px;color:var(--ink-2)}.mvo .ic{width:13px;height:13px}
.mvtb{display:grid;grid-template-columns:1fr 1fr;padding:3px;margin-top:12px;border-radius:12px;background:var(--surface-2)}
.mvtb span{text-align:center;padding:7px 0;border-radius:9px;font:600 12px/1 'Be Vietnam Pro',sans-serif;color:var(--ink-2)}.mvtb span.on{background:var(--primary);color:var(--on-primary)}
.mvh{display:flex;justify-content:space-between;align-items:baseline;margin:16px 2px 8px;font:700 13.5px/1.2 'Be Vietnam Pro',sans-serif}.mvh small{font:500 11.5px 'Space Grotesk',sans-serif;color:var(--ink-3)}
.mvft{border-radius:16px;overflow:hidden;border:1px solid var(--line);background:var(--surface)}
.mvft figure{position:relative;margin:0;aspect-ratio:16/10;background:var(--photo-bg)}.mvft figure img{width:100%;height:100%;object-fit:cover;display:block}
.mvst{position:absolute;left:8px;top:8px;padding:3px 8px;border-radius:99px;font:600 10.5px/1.4 'Be Vietnam Pro',sans-serif;background:color-mix(in srgb,var(--open) 85%,var(--surface));color:var(--white)}
.mvst.so{background:color-mix(in srgb,var(--soon) 85%,var(--surface))}
.mvhe{position:absolute;right:8px;top:8px;width:26px;height:26px;border-radius:50%;display:grid;place-items:center;background:color-mix(in srgb,var(--surface) 90%,transparent);color:var(--ink)}.mvhe .ic{width:14px;height:14px}
.mvfb{display:flex;justify-content:space-between;gap:8px;padding:9px 11px 10px}.mvfb b{display:block;font-size:13.5px}.mvfb small{display:block;font-size:11.5px;color:var(--ink-3);margin-top:1px}
.mvfb p{text-align:right;white-space:nowrap}.mvfb p strong{font:700 20px/1 'Space Grotesk',sans-serif}.mvfb p small{font-size:10.5px}.mvfb p em{font:600 9.5px 'Space Grotesk',sans-serif;font-style:normal;margin-right:3px}
.mvsp{padding:0 11px 10px;font-size:11px;color:var(--ink-2)}
.mvd{display:flex;justify-content:center;gap:4px;margin-top:8px}.mvd i{width:5px;height:5px;border-radius:9px;background:var(--line)}.mvd i.on{width:14px;background:var(--primary)}
.mvsb{display:grid;grid-template-columns:1fr 34px 34px;gap:6px;margin-top:14px}
.mvsb span{height:34px;border-radius:11px;background:var(--surface-2);display:grid;place-items:center;color:var(--ink-2)}.mvsb span .ic{width:15px;height:15px}
.mvsb span:first-child{display:flex;align-items:center;gap:6px;padding:0 10px;font-size:12px;color:var(--ink-3)}.mvsb span.on{background:var(--primary);color:var(--on-primary)}
.mvt{display:flex;gap:6px;margin:10px -14px 0;padding:0 14px;overflow:hidden}
.mvt span{flex:none;padding:7px 11px;border-radius:99px;border:1px solid var(--line);font:600 11.5px/1 'Be Vietnam Pro',sans-serif;color:var(--ink-2);white-space:nowrap}
.mvt span small{font:500 10.5px 'Space Grotesk',sans-serif;color:var(--ink-3);margin-left:3px}
.mvt span.on{background:var(--primary);border-color:var(--primary);color:var(--on-primary)}.mvt span.on small{color:inherit;opacity:.8}
.mvgr{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px}
.mvgc{border-radius:14px;overflow:hidden;background:var(--surface-2)}
.mvgc figure{position:relative;margin:0;height:92px;background:var(--photo-bg)}.mvgc figure img{width:100%;height:100%;object-fit:cover;display:block}
.mvgc .mvst{left:6px;top:6px;font-size:9.5px;padding:2px 6px}.mvgc .mvhe{right:6px;top:6px;width:22px;height:22px}.mvgc .mvhe .ic{width:12px;height:12px}
.mvgc div{padding:7px 9px 9px}.mvgc b{display:block;font-size:12px;line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mvgc small{display:block;font-size:10.5px;color:var(--ink-3);margin-top:1px}.mvgc strong{display:block;margin-top:5px;font:700 15px/1 'Space Grotesk',sans-serif}.mvgc strong small{display:inline;font:500 10px 'Be Vietnam Pro',sans-serif}
.mvsl{display:flex;gap:7px;margin-top:3px;white-space:nowrap;overflow:hidden;font-size:10.5px;color:var(--ink-2)}
.mvsx{display:inline-flex;align-items:center;gap:2px;flex:none}.mvsx .ic{width:11px;height:11px;color:var(--ink-3)}
.mvfr{display:flex;align-items:center;gap:3px;margin-top:3px;font-size:10.5px;color:var(--open)}.mvfr .ic{width:11px;height:11px;stroke-width:2.6}
.mvsp{display:grid;gap:2px;font-size:11.5px}.mvsp .mvsl{font-size:11.5px;margin:0}.mvsp .mvsx .ic{width:13px;height:13px}.mvsp .mvfr{margin:0;font-size:11.5px}
.mvnf{display:flex;align-items:center;justify-content:center;gap:10px;margin:18px 0 6px;font:500 12.5px/1.3 'Be Vietnam Pro',sans-serif}
.mvnf span{display:inline-flex;align-items:center;gap:5px;padding:8px 12px;border-radius:11px;background:var(--primary);color:var(--on-primary);font-weight:600}.mvnf span .ic{width:14px;height:14px}
.mvx{display:flex;align-items:center;justify-content:center;gap:5px;padding:8px 0 22px;font-size:11.5px;color:var(--ink-2)}.mvx img{width:16px;height:16px}.mvx b{color:var(--ink)}
/* gợi ý cuộn: lớp mờ 36px ở đáy + nhãn, tự ẩn khi bắt đầu vuốt; lớp mờ tắt khi đã tới cuối */
.mvg{position:absolute;left:0;right:0;bottom:0;height:36px;pointer-events:none;z-index:3;background:linear-gradient(to bottom,color-mix(in srgb,var(--surface) 0%,transparent),var(--surface));transition:opacity .3s}
.mvg span{position:absolute;left:50%;bottom:8px;transform:translateX(-50%);white-space:nowrap;font:600 11px/1 'Be Vietnam Pro',sans-serif;color:var(--on-primary);background:color-mix(in srgb,var(--primary) 92%,transparent);
  padding:6px 10px;border-radius:99px;box-shadow:var(--shadow);transition:opacity .25s,transform .25s}
.mvf.sc .mvg span{opacity:0;transform:translate(-50%,6px)}.mvf.end .mvg{opacity:0}
@media (prefers-reduced-motion:reduce){.mvg,.mvg span{transition:none}}
.turl{display:flex;align-items:center;justify-content:center;gap:6px;font:500 12px/1 'Be Vietnam Pro',sans-serif;color:var(--ink-3);padding:0 0 10px}
.turl .ic{width:12px;height:12px;color:var(--ink-3)}
.tm-song{display:grid;gap:18px}
/* Bộ công cụ Ember (bạn 15/12), theo màn thật pages-r3-*.js */
.tm-r{display:block}.tm-r .tmh .tmr{margin-left:auto}
.rbub{margin:0 0 10px auto;max-width:86%;padding:9px 12px;border-radius:16px 16px 4px 16px;background:color-mix(in srgb,var(--primary) 14%,var(--surface));font-size:13px;line-height:1.45}
.rreq,.rof,.rsum>div,.rdbc,.rkp,.tm-r .tdo{border-radius:16px;background:var(--surface);border:1px solid var(--line)}
.rreq{padding:12px 14px}.rreqh{display:flex;justify-content:space-between;align-items:center}.rreqh p{font-size:13px;color:var(--ink-2)}
.rreqh strong{font:700 26px/1 'Space Grotesk',sans-serif;color:var(--ink);margin-right:4px}
.rreqh i{font:600 11px/1 'Be Vietnam Pro',sans-serif;font-style:normal;padding:5px 8px;border-radius:99px;background:color-mix(in srgb,var(--open) 14%,transparent);color:var(--open)}
.rreq>small{display:block;margin-top:3px;font-size:11.5px;color:var(--ink-3)}
.rch{display:flex;flex-wrap:wrap;gap:5px;margin-top:9px}.rch span{display:inline-flex;align-items:center;gap:4px;padding:5px 9px;border-radius:99px;border:1px solid var(--line);font-size:11.5px;font-weight:600}
.rch .ic{width:13px;height:13px}.rreqf{margin-top:9px;font-size:11.5px;color:var(--ink-3)}.rreqf b{color:var(--ink-2)}
.rmap{position:relative;height:110px;margin-top:10px;border-radius:14px;overflow:hidden;border:1px solid var(--line);background:linear-gradient(100deg,transparent 18%,color-mix(in srgb,var(--acc-blue) 26%,var(--surface)) 18% 26%,transparent 26%),repeating-linear-gradient(0deg,transparent 0 25px,color-mix(in srgb,var(--white) 70%,transparent) 25px 29px),repeating-linear-gradient(90deg,transparent 0 31px,color-mix(in srgb,var(--white) 70%,transparent) 31px 35px),color-mix(in srgb,var(--photo-bg) 80%,var(--surface))}
.rmap .rr{position:absolute;left:56%;top:58%;width:140px;height:140px;margin:-70px 0 0 -70px;border-radius:50%;border:1.5px solid var(--primary);background:color-mix(in srgb,var(--primary) 8%,transparent)}
.rmap .rp{position:absolute;left:56%;top:58%;transform:translate(-50%,-90%);color:var(--primary)}.rmap .rp .ic{width:24px;height:24px;display:block}
.rmap span{position:absolute;left:8px;top:8px;font:500 10px/1 'JetBrains Mono',monospace;color:var(--ink-2)}
.rof{display:grid;grid-template-columns:76px 1fr;gap:10px;padding:9px;margin-top:8px}
.rof figure{position:relative;margin:0;width:76px;height:76px;border-radius:11px;overflow:hidden;background:var(--photo-bg)}.rof figure img{width:100%;height:100%;object-fit:cover;display:block}
.rof figure span{position:absolute;left:5px;top:5px;padding:2px 5px;border-radius:6px;background:color-mix(in srgb,var(--phone-frame) 60%,transparent);color:var(--white);font:600 10px/1.2 'JetBrains Mono',monospace}
.rofh{display:flex;justify-content:space-between;gap:6px;align-items:baseline}.rofh b{font-size:13px;line-height:1.25}.rofh strong{font:700 14px/1 'Space Grotesk',sans-serif;white-space:nowrap}
.rofs{display:flex;align-items:center;gap:4px;margin-top:3px;font-size:11.5px;color:var(--ink-2)}.rofs .ic{width:13px;height:13px}
.rofm{display:flex;justify-content:space-between;font-size:11.5px;color:var(--ink-3);margin-top:1px}.rofm em{font:600 11px 'JetBrains Mono',monospace;font-style:normal;color:var(--open)}
.rofa{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:7px}.rofa span{display:flex;justify-content:center;align-items:center;gap:4px;padding:6px;border-radius:99px;border:1px solid var(--line);font-size:11.5px;font-weight:600}
.rofa .ic{width:13px;height:13px}
.rsum{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:2px}.rsum>div{display:flex;gap:8px;padding:10px}
.rsum>div>.ic{flex:none;width:28px;height:28px;padding:6px;border-radius:50%;background:color-mix(in srgb,var(--open) 14%,transparent);color:var(--open)}
.rsum small{display:block;font-size:10.5px;color:var(--ink-3)}.rsum b{display:block;font:700 15px/1.2 'Space Grotesk',sans-serif}
.rcmp{width:100%;border-collapse:collapse;margin-top:10px;font-size:12px;table-layout:fixed}
.rcmp th{text-align:left;padding:0 4px 6px;vertical-align:top;font-weight:400}.rcmp th:first-child{width:84px}
.rcmp th img{display:block;width:100%;height:52px;object-fit:cover;border-radius:9px;background:var(--photo-bg)}
.rcmp th{position:relative}.rcmp th span{position:absolute;left:9px;top:5px;padding:1px 4px;border-radius:5px;background:color-mix(in srgb,var(--phone-frame) 60%,transparent);color:var(--white);font:600 9.5px/1.2 'JetBrains Mono',monospace}
.rcmp th b{display:block;margin-top:4px;font-size:11.5px;line-height:1.25}.rcmp th small{display:block;font-size:10.5px;color:var(--ink-3)}
.rcmp td{padding:6px;border-top:1px solid var(--line);color:var(--ink)}.rcmp td:first-child{padding-left:0;color:var(--ink-3);white-space:nowrap}
.rcmp td:first-child .ic{width:13px;height:13px;margin-right:4px;vertical-align:-2px}
.rcmp td.best{background:color-mix(in srgb,var(--open) 12%,transparent);color:var(--open);font-weight:600}.rcmp td.best .ic{width:12px;height:12px;float:right;margin-top:2px}
.rsl{margin-top:8px}.rsl p{display:flex;align-items:baseline;gap:5px;font-size:12.5px}.rsl small{font-size:11px;color:var(--ink-3)}
.rsl p i{margin-left:auto;font:600 10.5px/1 'Be Vietnam Pro',sans-serif;font-style:normal;padding:5px 8px;border-radius:99px;border:1px solid var(--primary);color:var(--primary)}
.rsl p i.on{background:var(--primary);color:var(--on-primary)}
.rsl div{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:6px}.rsl div span{padding:8px 0;text-align:center;border-radius:10px;border:1px solid var(--line);font:600 12px/1 'Space Grotesk',sans-serif}
.rsl div span.on{background:var(--primary);border-color:var(--primary);color:var(--on-primary)}
.tm-r .tdo{margin-top:8px}.rqh{display:flex;justify-content:space-between;gap:8px;padding:9px 12px 0;font-size:12px;font-weight:600}.rqh i{font-style:normal;color:var(--link);white-space:nowrap}
.rq{margin:0;padding:6px 12px 11px 30px;font-size:12px;line-height:1.45;color:var(--ink-2)}.rq li+li{margin-top:3px}
.rdbm{font:500 10.5px/1.4 'JetBrains Mono',monospace;text-transform:uppercase;color:var(--ink-3);letter-spacing:.02em}
.rdbc,.rkp{display:grid;grid-template-columns:58px 1fr auto;gap:10px;align-items:center;padding:8px;margin-top:7px}
.rdbc img,.rkp img{width:58px;height:44px;border-radius:9px;object-fit:cover;background:var(--photo-bg)}
.rdbc b,.rkp b{display:block;font-size:13px}.rdbc small,.rkp small{display:block;font-size:11px;color:var(--ink-3)}.rdbc strong{font:700 13px/1.3 'Space Grotesk',sans-serif}
.rkp strong{font:700 13px 'Space Grotesk',sans-serif;white-space:nowrap}
.rdbc>i{font:600 10.5px/1 'Be Vietnam Pro',sans-serif;font-style:normal;padding:5px 8px;border-radius:99px;background:color-mix(in srgb,var(--open) 14%,transparent);color:var(--open)}
.rdbq{margin-top:10px;font-size:15px;font-weight:700}
.rdb{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin-top:8px}
.rdb span{display:flex;align-items:center;gap:8px;padding:9px 10px;border-radius:14px;border:1px solid var(--line);background:var(--surface);font-size:12.5px;font-weight:600}
.rdb span i{display:grid;place-items:center;width:26px;height:26px;border-radius:50%;--c:var(--open);color:var(--c);background:color-mix(in srgb,var(--c) 14%,transparent)}
.rdb span.r i{--c:var(--urgent)}.rdb span.o i{--c:var(--soon)}.rdb .ic{width:14px;height:14px}
.rdb span.on{border-color:var(--open);box-shadow:inset 0 0 0 1px var(--open)}
.rtgh{margin-top:9px;font-size:11.5px;font-weight:600;color:var(--ink-2)}.rbq{margin-top:6px;font-size:12.5px;color:var(--ink-2)}
.rtg{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}.rtg span{font-size:11px;font-weight:600;padding:5px 9px;border-radius:99px;border:1px solid var(--line);color:var(--ink-2)}
.rtg span.on{background:var(--primary);border-color:var(--primary);color:var(--on-primary)}.rsc span{font-family:'Space Grotesk',sans-serif}
.tkh2{display:flex;justify-content:space-between;align-items:baseline;margin:4px 0 2px;font-size:12.5px;font-weight:600}.tkh2 small{font-size:11px;font-weight:400;color:var(--ink-3)}
.tcl{display:grid;grid-template-columns:32px 1fr auto;gap:9px;align-items:center;padding:6px 0}
.tav{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;font:700 13px/1 'Be Vietnam Pro',sans-serif;color:var(--a);background:color-mix(in srgb,var(--a) 16%,var(--surface))}
.tcl b{display:block;font-size:13px}.tcl small{display:block;font-size:11.5px;color:var(--ink-3);margin-top:1px}
.tcl i{font:600 10.5px/1 'Be Vietnam Pro',sans-serif;font-style:normal;padding:5px 8px;border-radius:99px;background:var(--surface-2);color:var(--ink-2);white-space:nowrap}
.tcl i.ok{background:color-mix(in srgb,var(--open) 12%,transparent);color:var(--open)}
.mvst.re{background:color-mix(in srgb,var(--rented) 85%,var(--surface))}
.tkc{margin:8px 0 4px}
.tkl{display:grid;grid-template-columns:72px 1fr auto;gap:10px;padding:8px 0}
.tkl figure{position:relative;margin:0;width:72px;height:72px;border-radius:12px;overflow:hidden;background:var(--photo-bg)}.tkl figure img{width:100%;height:100%;object-fit:cover;display:block}
.tkl figure i{position:absolute;left:5px;top:5px;width:10px;height:10px;border-radius:50%;background:var(--open);box-shadow:0 0 0 2px var(--white)}
.tkl.s-soon figure i{background:var(--soon)}.tkl.s-rent figure i{background:var(--rented)}.tkl.s-rent img{opacity:.6}
.tkl>div{min-width:0}.tkl b{display:block;font-size:13.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tkl>div>small{display:block;font-size:11.5px;color:var(--ink-3);margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tka{display:flex;gap:7px;margin-top:3px;font-size:10.5px;color:var(--ink-3);white-space:nowrap;overflow:hidden}
.tkp{text-align:right;white-space:nowrap}.tkp strong{display:block;font:700 16px/1.1 'Space Grotesk',sans-serif}.tkp small{display:block;margin-top:3px;font:500 11px 'Space Grotesk',sans-serif;color:var(--ink-3)}
.tkp .tks{font-family:'Be Vietnam Pro',sans-serif;color:var(--open)}.s-soon .tkp .tks{color:var(--soon)}.s-rent .tkp .tks{color:var(--rented)}
.tkg{margin-top:8px}.tkg .mvgc>div{display:flex;flex-direction:column}.tkg .mvgc strong{margin-top:auto;padding-top:5px}.tkg .mvgc small{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.tkg .mvgc{background:var(--surface)}.tkg .mvgc figure{height:96px}
.tdo{border-radius:14px;background:var(--surface);border:1px solid var(--line);overflow:hidden}
.tdoh{padding:10px 12px;border-left:3px solid var(--primary);border-bottom:1px solid var(--line)}.tdoh b{display:block;font-size:13px}.tdoh small{display:block;font-size:11px;color:var(--ink-3);margin-top:2px}
.tdoi{display:grid;grid-template-columns:22px 1fr;gap:9px;padding:10px 12px 11px}
.tdoi>span{width:22px;height:22px;border-radius:50%;background:var(--primary);color:var(--on-primary);display:grid;place-items:center;font:700 12px/1 'Space Grotesk',sans-serif}
.tdoi b{display:block;font-size:13px;line-height:1.35}.tdoi p{margin-top:3px;font-size:12px;line-height:1.45;color:var(--ink-2)}
.tdom{display:flex;justify-content:space-between;align-items:center;gap:8px}.tdom small{font-size:11px;color:var(--ink-3)}.tdom i{font-style:normal;font-weight:600;color:var(--link);white-space:nowrap}
.tpv{margin-top:12px;padding:11px 12px;border-radius:14px;background:var(--surface);border:1px solid var(--line);font-size:12.5px;line-height:1.5}
.tpvh{display:flex;justify-content:space-between;align-items:center;margin-bottom:5px}.tpvh span{font:500 11px/1 'JetBrains Mono',monospace;color:var(--ink-3)}
.tpvh i{font:600 11px/1 'Be Vietnam Pro',sans-serif;font-style:normal;color:var(--on-primary);background:var(--primary);padding:6px 9px;border-radius:99px}
.tmv{display:grid;grid-template-columns:14px 40px 1fr auto;gap:9px;align-items:center;padding:5px 0}.tmh+.tmv{margin-top:8px}
.tmv>span{font:700 12px/1 'Space Grotesk',sans-serif;color:var(--ink-3);text-align:center}
.tmv img{width:40px;height:40px;border-radius:9px;object-fit:cover;display:block;background:var(--photo-bg)}
.tmv b{display:block;font-size:13px;line-height:1.25}.tmv small{display:block;font-size:11.5px;color:var(--ink-3);margin-top:1px}
.tmv p{text-align:right}.tmv strong{display:block;font:700 17px/1 'Space Grotesk',sans-serif}.tmv p small{font-size:10.5px}
.tkh{display:flex;justify-content:space-between;align-items:baseline;margin:20px 0 4px;font-size:13px}.tkh small{font-size:11.5px;color:var(--ink-3)}
.tkr{display:grid;grid-template-columns:48px 1fr auto;gap:10px;align-items:center;padding:11px 0;border-top:1px solid var(--line)}
.tkr img{width:48px;height:48px;border-radius:10px;object-fit:cover;display:block;background:var(--photo-bg)}
.tkr b{display:block;font-size:13.5px}.tkr small{display:block;font-size:11.5px;color:var(--ink-3);margin-top:1px}
.tkr p{text-align:right}.tkr strong{display:block;font:700 17px/1 'Space Grotesk',sans-serif}.tkr strong small{display:inline;font:500 10.5px 'Be Vietnam Pro',sans-serif}
.tkr i{display:inline-block;margin-top:5px;font:600 10.5px/1 'Be Vietnam Pro',sans-serif;font-style:normal;color:var(--open);background:color-mix(in srgb,var(--open) 12%,transparent);padding:3px 6px;border-radius:99px}
.tkr.s-soon i{color:var(--soon);background:color-mix(in srgb,var(--soon) 12%,transparent)}.tkr.s-rent i{color:var(--rented);background:color-mix(in srgb,var(--rented) 14%,transparent)}.tkr.s-rent img{opacity:.6}
.tef{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:10px 0 12px}.tef span{padding:8px 9px;border-radius:12px;background:var(--surface-2)}
.tef small{display:block;font-size:11px;color:var(--ink-3)}.tef b{display:block;margin-top:3px;font:700 20px/1 'Space Grotesk',sans-serif}
.tch{display:grid;gap:7px}.tch p{display:grid;grid-template-columns:82px 1fr auto;gap:8px;align-items:center;font-size:12px;color:var(--ink-2)}
.tch i{height:6px;border-radius:9px;background:linear-gradient(to right,var(--acc-blue) var(--w),var(--line) var(--w))}.tch b{font:600 11px/1 'Space Grotesk',sans-serif;color:var(--ink);white-space:nowrap;min-width:92px;text-align:right}
.tsg{display:flex;gap:6px;align-items:flex-start;margin-top:10px;font-size:12.5px;line-height:1.45;color:var(--ink-2)}.tsg .ic{flex:none;width:14px;height:14px;margin-top:2px;color:var(--primary)}
/* tab 2 kéo theo chiều cao khung chung: khung cuộn giãn hết chỗ, không chừa khoảng trống (bạn 14/12) */
.tm-nguon{display:grid}.mvf{height:auto!important;min-height:758px}.mvs{position:absolute;inset:0;height:auto}

.tbot{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:10px 12px;font-size:13px;line-height:1.45}
.tbh{display:flex;align-items:center;gap:7px;margin-bottom:6px}.tbh .av{width:22px;height:22px;border-radius:50%;background:var(--primary);color:var(--on-primary);display:grid;place-items:center;font:700 11px/1 'Be Vietnam Pro',sans-serif}
.tbh small{margin-left:auto;color:var(--ink-3);font-size:11px}.tbl{color:var(--ink-2);margin-top:4px}
.tbk{display:flex;gap:6px;margin-top:9px}.tbk span{flex:1;text-align:center;padding:8px 4px;border-radius:10px;background:var(--surface-2);border:1px solid var(--line);font:600 12.5px/1 'Be Vietnam Pro',sans-serif}
.tmkt{padding:0 2px}
.tq{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:10px 0 6px}.tq small{display:flex;align-items:center;gap:5px;font-size:11.5px;color:var(--ink-3)}
.tq b{font:700 22px/1.1 'Space Grotesk',sans-serif}.tq i{width:8px;height:8px;border-radius:50%}
.d1,.trg .p1{background:var(--acc-blue)}.d2,.trg .p2{background:var(--primary)}
.trg{position:relative;height:34px;margin:6px 8px 0}.trg .bar{position:absolute;left:0;right:0;top:6px;height:6px;border-radius:9px;background:var(--line)}
.trg .p1,.trg .p2{position:absolute;top:3px;width:12px;height:12px;border-radius:50%;margin-left:-6px;border:2px solid var(--bg)}
.trg span{position:absolute;top:18px;transform:translateX(-50%);font:500 10.5px/1 'JetBrains Mono',monospace;color:var(--ink-3)}
.tft{font-size:12px;color:var(--ink-2);margin-top:4px}.tft span{white-space:nowrap}.tft b{color:var(--ink)}
.tcap{text-align:center;font-size:13.5px;line-height:1.5;color:var(--ink-2);max-width:420px;margin:2px auto 0;text-wrap:balance}
.tpane{width:min(100%,440px)}
/* mỗi tab cao đúng nội dung (bạn 15/12, ảnh iPhone: khoảng trống dưới tab 3 và khoảng cách giãn không đều): tab đang mở nằm trong
   luồng, tab ẩn đè tuyệt đối lên nó nên vẫn mờ dần chéo; nội dung dưới khối dịch theo khi đổi tab */
/* vùng minh hoạ (bạn 15/12): nền chìm nhẹ ~4 % mực trên nền trang, bo 20, đệm 16, viền siêu mảnh + nhãn «Giao diện trong app» */
.tshow{position:relative;width:min(100%,480px);margin:0 auto;padding:16px;border-radius:20px;
  background:color-mix(in srgb,var(--ink) 4%,var(--bg));border:1px solid color-mix(in srgb,var(--ink) 6%,transparent)}
.tshl{text-align:right;margin:0 0 10px;font:500 11px/1.2 'Be Vietnam Pro',sans-serif;color:var(--ink-3);letter-spacing:.01em}
@media (max-width:420px){.tshow{margin:0 -8px;width:auto;padding:16px 14px}}
.tstage{display:block;position:relative}.tpane{margin:0 auto}.tpane:not(.on){position:absolute;top:0;left:0;right:0}
@media (min-width:900px){.tseg{max-width:640px;margin-left:auto;margin-right:auto}.tools .eyebrow,.tools .h2,.tools .lead{text-align:center;margin-left:auto;margin-right:auto}}
.why-h .wdots{display:flex;justify-content:center;gap:6px;margin-top:14px}
.why-h .wdots i{width:6px;height:6px;border-radius:9px;background:var(--line);transition:width .25s,background .25s;cursor:pointer}
.why-h .wdots i.on{width:16px;background:var(--primary)}
@media (min-width:1024px){.why-h .wdots{display:none}}
.try .cap{order:-1;font-size:13px;line-height:1.45;min-height:0}.try .cap b{font-size:11px;padding:4px 8px;margin-right:5px}
.try .cap{margin-bottom:-40px;position:relative;z-index:2}
/* đổi góc nhìn (bạn 14/12): bỏ chú thích trên đỉnh máy, thay bằng nhãn vai; khách mở /s/ thì máy là trình duyệt có thanh địa chỉ */
.try .cap{display:none!important}
.try{--role:var(--primary);--role-kh:var(--acc-teal)}.try.r-kh{--role:var(--role-kh)}
/* nền tối (bạn 14/12 «hơi sáng quá trên nền đen»): xanh ngọc pha 35 % nền, quầng sáng nhạt hơn */
@media (prefers-color-scheme:dark){.try{--role-kh:color-mix(in srgb,var(--acc-teal) 65%,var(--bg))}.try .dev{box-shadow:0 0 0 calc(3px*var(--q)) var(--role),0 calc(24px*var(--q)) calc(80px*var(--q)) calc(-14px*var(--q)) color-mix(in srgb,var(--role) 40%,transparent)}}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.trypos .tbi{display:flex;align-items:stretch;margin-right:4px;border:1px solid var(--line);border-radius:99px;overflow:hidden;height:26px}  /* một viên chung (bạn 14/12) */
.trypos .tbi button{position:relative;width:30px;height:100%;border:0;background:transparent;color:var(--ink-2);padding:0;border-radius:0;cursor:pointer;display:grid;place-items:center}
.trypos .tbi .ic{width:11px;height:11px;stroke-width:2.4;display:block;fill:currentColor;stroke-linejoin:round}  /* icon đặc, nhỏ (bạn 14/12) */.trypos .tbi button:hover{color:var(--primary)}
.trypos .tbi .au[aria-pressed="true"]{color:var(--primary)}.trypos .tbi .go{border-left:1px solid var(--line)}
.trypos .tbi .au .ic{margin-left:2px}.trypos .tbi .go .ic{margin-left:1px;width:13px;height:13px}
.trypos .tbi .go{color:var(--primary);transition:opacity .25s}.trypos .tbi .go:disabled{color:var(--ink-3);cursor:default}.trypos .tbi .go:disabled .ic{opacity:.45}
.trypos .tbi .go:not(:disabled) .ic{animation:tbp 1.4s ease-in-out infinite}@keyframes tbp{50%{opacity:.35}}.try.auto .trypos .tbi .go .ic{animation:none}  /* đang tự chạy thì không giục bấm (bạn 14/12) */@media (prefers-reduced-motion:reduce){.trypos .tbi .go .ic{animation:none}}
.off .trypos .go::after,.off .trypos .go .ic{animation-play-state:paused}@media (prefers-reduced-motion:reduce){.trypos .go::after{animation:none}}
.try .dev{box-shadow:0 0 0 calc(3px*var(--q)) var(--role),0 calc(24px*var(--q)) calc(80px*var(--q)) calc(-14px*var(--q)) color-mix(in srgb,var(--role) 70%,transparent);transition:transform .8s cubic-bezier(.2,.8,.2,1)}
.urlb{position:absolute;z-index:3;left:0;right:0;top:calc(var(--u)*10.5);height:calc(var(--u)*10);padding:0 calc(var(--u)*3.5) calc(var(--u)*1.6);background:var(--surface);display:none;align-items:flex-end}
.try.web .urlb{display:flex}.try.web .zw{top:calc(var(--u)*20.5)}.try.web .sbar{background:var(--surface)}
.urlb .url{flex:1;display:flex;align-items:center;justify-content:center;gap:calc(var(--u)*1.6);height:calc(var(--u)*7.6);border-radius:calc(var(--u)*2.6);background:var(--surface-2);color:var(--ink)}
.urlb svg{width:calc(var(--u)*3.4);height:calc(var(--u)*3.4);color:var(--ink-3);flex:none}.urlb b{font:500 calc(var(--u)*3.4)/1 'Be Vietnam Pro',sans-serif;white-space:nowrap}
.stp>.try{margin-top:-22px}  /* bỏ chú thích trên máy thì thu khoảng trống trên đỉnh (bạn 14/12) */
.fnote{position:absolute;left:50%;top:0;z-index:9;transform:translate(-50%,-50%) translateY(6px);opacity:0;pointer-events:none;margin:0;padding:10px 16px;border-radius:14px;
  background:var(--role);color:var(--on-primary);font:600 13px/1.3 'Be Vietnam Pro',sans-serif;white-space:nowrap;box-shadow:var(--shadow);transition:opacity .3s,transform .3s}
.fnote.on{opacity:1;transform:translate(-50%,-50%)}
/* nhãn chuyển màn hiện ngay hàng chấm chỉ bước, che hàng đó lúc lật (bạn 14/12) */
.try .trypos{transition:opacity .25s}.try.fl .trypos{opacity:0;pointer-events:none}.try .trypos{margin-top:-14px}
.try .dev{--pw2:calc(var(--pw)*var(--k));--u:calc((var(--pw2) - 24px*var(--q))/100);width:var(--pw2);border-width:calc(12px*var(--q));border-radius:calc(60px*var(--q));outline-width:calc(4px*var(--q));outline-offset:calc(4px*var(--q));
/* viền khung chat dày theo tỉ lệ máy (bạn 14/12 «răng cưa ở khung bot»): viền 1px cố định dựng gấp k rồi thu 1/k chỉ còn ~0,3px, vẽ thành bậc thang;
   u × 0,35 hiện ra ~1px, đường viền liền và mịn */
.try .dev .tm,.try .dev .tgd,.try .dev .kr span{border-width:calc(var(--u)*.35)}
.try .dev .tgh{border-bottom-width:calc(var(--u)*.35)}.try .dev .tgm{border-top-width:calc(var(--u)*.35)}
  margin:0 calc(var(--pw)*(1 - var(--k))) calc(var(--pw)*(1 - var(--k))*1298/600) 0}
.try .dev .sc,.try .dimv{border-radius:calc(48px*var(--q))}
.try .dev .pop{gap:calc(10px*var(--q))}.try .dev .pop .tap{margin-top:calc(16px*var(--q));padding:calc(16px*var(--q)) calc(24px*var(--q))}
.try .dev .pop .pim,.try .dev .pop .pring{border-radius:calc(24px*var(--q))}.try .dev .hot{border-radius:calc(28px*var(--q))}
.try .dev .hot,.try .dev .pop .kr span[data-next],.try .dev .kr span[data-next],.try .dev .pop .pring{box-shadow:0 0 0 calc(6px*var(--q)) var(--signal)}
.try .dev .pop .pim{box-shadow:var(--shadow-lg),0 0 0 calc(6px*var(--q)) var(--signal)}.try .dev .pop .pim.z{box-shadow:var(--shadow-lg)}
.try .dev .hot::after,.try .dev .tap::after,.try .dev .kr span[data-next]::after,.try .dev .tm a[data-next]::after,.try .dev .pop .pring::after{inset:calc(-6px*var(--q));box-shadow:0 0 0 calc(6px*var(--q)) var(--signal)}
.try .dev .hot,.try .dev .pop .kr span[data-next],.try .dev .kr span[data-next],.try .dev .pop .pring,.try .dev .pop .tap,.try .dev .pop .pim{outline:calc(6px*var(--q)) solid transparent;outline-offset:calc(8px*var(--q))}
.try .dev .hot::after,.try .dev .tap::after,.try .dev .kr span[data-next]::after,.try .dev .tm a[data-next]::after,.try .dev .pop .pring::after{outline:calc(8px*var(--q)) solid transparent;outline-offset:calc(10px*var(--q))}
.try .pslot{position:absolute;z-index:3;background:var(--bg);pointer-events:none}.try .pslot.surface{background:var(--surface)}
.try .dev .pop .pim.parts{background:none;box-shadow:none;overflow:visible;border-radius:0}.pop .pp{position:absolute;overflow:hidden;box-shadow:var(--shadow-lg);outline:calc(6px*var(--q)) solid transparent;outline-offset:calc(8px*var(--q))}.pop .pp img{position:absolute;max-width:none}
.try .dev .rip{width:calc(120px*var(--q));height:calc(120px*var(--q));margin:calc(-60px*var(--q)) 0 0 calc(-60px*var(--q))}
.try .dev .tm,.try .dev .kr span,.try .dev .tgd{border-width:calc(2px*var(--q))}
.cap{max-width:360px;text-align:center;font-size:15px;color:var(--ink-2);min-height:1.6em;white-space:nowrap}
.cap b{display:inline-flex;align-items:center;gap:6px;font:600 12px/1 'Be Vietnam Pro',sans-serif;padding:5px 9px;border-radius:99px;background:var(--primary);color:var(--on-primary);margin-right:6px;vertical-align:1px}
.cap b.kh{background:var(--acc-teal);color:var(--white)}
.trypos{display:flex;align-items:center;gap:10px;font-size:13px;color:var(--ink-3)}
.trypos .dots{display:flex;gap:4px}
.trypos .dots i{width:6px;height:6px;border-radius:9px;background:var(--line);transition:width .25s}
.trypos .dots i.on{width:16px;background:var(--primary)}
.trybar{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:8px;margin-top:-4px}
.trybar .go{position:relative;background:var(--primary);color:var(--on-primary);transition:opacity .25s,background .25s}
.trybar .go:not(:disabled)::after{content:"";position:absolute;inset:-3px;border-radius:inherit;box-shadow:0 0 0 3px var(--signal);animation:hotr 1.6s ease-out infinite;pointer-events:none}
.trybar .go:disabled{background:var(--surface-2);color:var(--ink-3);cursor:default}
.off .trybar .go::after{animation-play-state:paused}
@media (prefers-reduced-motion:reduce){.trybar .go::after{animation:none}}
/* một khối bấm thử, ba giai đoạn (đặc tả 14/12 C.1): thanh giai đoạn ngay trên máy, nút «Tiếp: …» dưới máy */
.stg{display:grid;justify-items:center;gap:14px;scroll-margin-top:72px}
/* thanh giai đoạn kiểu bước tiến trình (bạn 14/12: «xuống dòng», «có điểm nhấn hơn»): một dòng; giai đoạn đang xem là viên đất nung
   ghi đủ tên, giai đoạn khác thu thành vòng số; đường nối và vòng của giai đoạn đã qua tô màu */
.stabs{display:flex;align-items:center;justify-content:center;width:100%;max-width:420px;user-select:none}
.stabs .ln{flex:1 1 14px;min-width:10px;max-width:44px;height:2px;border-radius:2px;background:var(--line);transition:background .35s}
.stabs .ln.dn{background:var(--primary)}
.stabs button{flex:none;display:inline-flex;align-items:center;gap:0;height:44px;padding:0 4px;border:0;border-radius:99px;background:transparent;
  color:var(--ink-2);font:600 14px/1 'Be Vietnam Pro',sans-serif;cursor:pointer;white-space:nowrap;transition:background .35s,color .35s,padding .35s,box-shadow .35s}
.stabs button i{display:grid;place-items:center;width:32px;height:32px;border-radius:99px;font:600 14px/1 'Space Grotesk',sans-serif;font-style:normal;
  box-shadow:inset 0 0 0 1.5px var(--line);background:var(--surface);color:var(--ink-2);transition:background .35s,color .35s,box-shadow .35s}
.stabs button span{max-width:0;overflow:hidden;opacity:0;transition:max-width .4s cubic-bezier(.2,.8,.2,1),opacity .25s,margin .4s}
.stabs button:hover i{box-shadow:inset 0 0 0 1.5px var(--primary);color:var(--primary)}
.stabs button.dn i{background:var(--primary);color:var(--on-primary);box-shadow:none}
.stabs button[aria-selected="true"]{background:var(--primary);color:var(--on-primary);padding:0 18px 0 6px;box-shadow:var(--shadow-lg)}
.stabs button[aria-selected="true"] i{background:var(--on-primary);color:var(--primary);box-shadow:none}
.stabs button[aria-selected="true"] span{max-width:240px;opacity:1;margin-left:10px}
@media (prefers-reduced-motion:reduce){.stabs *,.stabs button{transition:none}}
/* tên giai đoạn dài (nội dung duyệt 15/12): nút đang chọn co lại và cho tên xuống 2 dòng thay vì tràn ngang (bạn chọn 15/12) */
.stabs button[aria-selected="true"]{flex:0 1 auto;min-width:0;height:auto;min-height:44px;border-radius:22px}
.stabs button[aria-selected="true"] span{white-space:normal;text-wrap:balance;text-align:left;line-height:1.2;padding:4px 0}
.stp{display:grid;justify-items:center;gap:12px}.stp[hidden]{display:none}
@keyframes stin{from{opacity:0;transform:translateX(var(--sd,24px))}to{opacity:1;transform:none}}
.stg .stp.sin,.hd .sin{animation:stin .5s cubic-bezier(.2,.8,.2,1) both}  /* 16/12: chuyển giai đoạn mượt */
section.tr{overflow-x:clip}
/* 16/12 rà khoảng trống: hai khối cùng nền liền nhau chỉ cách một lớp đệm (như Gói → Hỏi đáp) */
.tools+.allh{padding-top:0}
#mg-gioi-thieu{padding-bottom:4px}@media (min-width:768px){#mg-gioi-thieu{padding-bottom:48px}}
@media (prefers-reduced-motion:reduce){.stg .stp.sin,.hd .sin{animation:none}}
.stnext{position:absolute;z-index:8;left:calc(var(--u)*4);right:calc(var(--u)*4);bottom:calc(var(--u)*5);display:flex;flex-direction:column;align-items:flex-start;gap:calc(var(--u)*.8);border:0;border-radius:calc(var(--u)*3.6);background:var(--primary);color:var(--on-primary);padding:calc(var(--u)*3) calc(var(--u)*4);text-align:left;cursor:pointer;box-shadow:var(--shadow-lg);font:600 calc(var(--u)*3.9)/1.3 'Be Vietnam Pro',sans-serif;visibility:hidden;opacity:0;transform:translateY(calc(var(--u)*3));transition:opacity .4s,transform .4s,visibility 0s .4s}.stnext small{font:500 calc(var(--u)*2.9)/1.3 'Be Vietnam Pro',sans-serif;opacity:.85}.stnext span{display:flex;align-items:center;justify-content:space-between;gap:calc(var(--u)*2);width:100%}.stnext span span{display:block;width:auto;flex:1 1 auto}.stnext .ic{flex:none;width:calc(var(--u)*4.6);height:calc(var(--u)*4.6);stroke-width:2}.stnext:hover{filter:brightness(1.08)}.stp.end .stnext{visibility:visible;opacity:1;transform:none;transition:opacity .4s,transform .4s,visibility 0s}@media (prefers-reduced-motion:reduce){.stnext{transition:none}}
.tr .steps[hidden]{display:none}
@media (max-width:767px){.cap{white-space:normal;max-width:min(92vw,340px);min-height:3.2em;text-wrap:balance}.try .cap{min-height:2.9em}}
.tr .stl{margin-top:18px;font:600 15px/1.3 'Be Vietnam Pro',sans-serif;color:var(--primary)}
.tr .stl+.steps{margin-top:8px}
.trybar button{border:0;background:var(--surface-2);color:var(--ink);font:600 13px/1 'Be Vietnam Pro',sans-serif;padding:10px 14px;border-radius:99px;cursor:pointer;white-space:nowrap}
/* hai nút cân đối (bạn 14/12): chính «Bước tiếp theo →», phụ «▶ Tự chạy» / «⏸ Tạm dừng»; «Từ đầu» thành icon ↺ cạnh số bước, ẩn ở bước 1 */
.trybar{flex-wrap:nowrap}.trybar button{display:inline-flex;align-items:center;justify-content:center;gap:6px}.trybar .ic{width:16px;height:16px;stroke-width:2}.trybar .au .ic{width:14px;height:14px}.trypos .rs .ic{width:16px;height:16px;stroke-width:2;display:block}.trybar .go,.trybar .au{flex:0 0 auto;padding:9px 14px}  /* co theo chữ, không kéo giãn (bạn 14/12 «nút to, tràn chữ») */
.trybar .au{background:transparent;border:1px solid var(--line);color:var(--ink)}.trybar .au[aria-pressed="true"]{border-color:var(--primary);color:var(--primary)}
.trypos .rs{border:0;background:transparent;color:var(--ink-3);font:600 15px/1 'Be Vietnam Pro',sans-serif;padding:2px 4px;cursor:pointer;border-radius:6px}.trypos .rs:hover{color:var(--primary)}.trypos .rs[hidden]{display:none}
@media (min-width:900px){
  .hh{padding:80px 0 0}
  .hh h1{font-size:64px;max-width:960px}
  .asxs{grid-template-columns:1fr 1fr}
  .wall{--pw:260px;--x1:-.913;--x2:-1.673;--y1:44px;--y2:110px;--s1:.904;--s2:.808}
  .tr{padding:72px 0 40px}
  .tr .wrap{grid-template-columns:1fr 380px;align-items:center;gap:56px}
  .try{--pw:min(320px,calc((100svh - 150px)*.462))}
}
/* phần trưng bày kiểu E, có nhóm */
.chips .grp{flex:none;display:flex;flex-direction:column;gap:6px}
.chips .grp+.grp{padding-left:12px;margin-left:4px;box-shadow:inset 1.5px 0 0 var(--line)}
.chips .gc{display:flex;gap:8px}
.chips .gl{font:500 11px/1 'JetBrains Mono',monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3);padding:0 2px}
@media (min-width:900px){.chips .grp{display:block}.chips .grp+.grp{padding-left:0;margin-left:0;box-shadow:none}
  .chips .gc{flex-direction:column;gap:4px}.chips .gl{display:block;padding:14px 14px 6px}}
/* chuyển màn mượt khi đổi chip */
@keyframes devin{from{opacity:0;transform:translateY(14px) scale(.98)}}
@keyframes ftin{from{opacity:0;transform:translateY(8px)}}
.box .mid .dev:not([hidden]){animation:devin .5s cubic-bezier(.2,.8,.2,1)}
.dev.sb{--u:calc(var(--pw,240px)*.0094)}.dev.sb::after{display:none}.dev.sb .sc>img{top:calc(var(--u)*10.5);height:calc(100% - var(--u)*10.5)}.dev.sb .sbar{background:var(--bg)}.dev.sb .chatsc .sbar{background:var(--surface)}
.box .info .ft.on{animation:ftin .45s ease-out}
@media (prefers-reduced-motion:reduce){.box .mid .dev,.box .info .ft.on{animation:none!important}}
.allf .fg{box-shadow:none}
.allh .fgs{display:block;max-width:760px;margin-top:22px;border-top:1px solid color-mix(in srgb,var(--ink) 9%,transparent)}
.allh .fg{border-radius:0;background:none;box-shadow:none;padding:0 2px;border-bottom:1px solid color-mix(in srgb,var(--ink) 9%,transparent)}
.allh .fg summary{min-height:58px;font-size:16px}
.allh .fg summary .num{font-size:14px}
.allh .fg ul{padding:2px 0 18px 2px}
.allh .fg li{gap:12px}
.allh .fg li .ic{color:var(--ink-2);width:19px;height:19px;margin-top:1px}
.allh .note{margin-top:16px}
"""


# khung giới thiệu bot ở đầu lịch sử chat, như Telegram hiện cho bot (lấy đúng mô tả đang đặt cho bot thật:
# deploy/vps/set_bot_profile_staging.py, BROKER[""] và RENTER["vi"]), Khanh hỏi 13/12
BOT_DESC = {
    "D": ("🌼 Em là Daisy – trợ lý ảo môi giới cho thuê Đà Nẵng.\n\n"
          "📥 Lưu tin đăng vào danh mục cho thuê – Chuyển tiếp tin, em tự lưu.\n"
          "🏡 Gửi căn chuyên nghiệp – Trang riêng từng căn, đủ ảnh, thông tin.\n"
          "📅 Đặt lịch xem – Khách tự đặt, em chốt lịch.\n"
          "👥 Quản lý khách – Ghi nhu cầu, em lọc căn phù hợp.\n"
          "🤝 Kết nối môi giới – Danh mục chưa có căn, em tìm môi giới có căn.\n"
          "🔒 Bảo mật – Liên hệ khách mở khi chốt lịch.\n"
          "📱 Gọn trong Mini App.\n\n"
          "✨ Bớt việc thủ công, thêm thời gian chốt khách."),
    "Ee": ("Hi, I'm Ember, your Da Nang rental helper (beta).\n\n"
           "😩 Posted in a group and got buried in agent comments, DMs and homes that don't fit?\n"
           "📝 Tell me your needs once.\n"
           "🏠 Only homes matching your area, budget and bedrooms, from up to 5 agents at a time.\n"
           "🖼️ Photos and comparison in one place: keep what you like, skip the rest.\n"
           "📅 Book a viewing in the app; the agent confirms the time.\n"
           "🔒 Both sides' contact details show once it's confirmed.\n"
           "✏️ Check or update your request in the mini app.\n\n"
           "Free for renters."),
    "E": ("Chào bạn, mình là Ember, trợ lý thuê nhà ở Đà Nẵng (bản thử).\n\n"
          "😩 Đăng tìm nhà trên nhóm là ngập bình luận, tin nhắn môi giới và căn không đúng ý?\n"
          "📝 Bạn chỉ cần nói nhu cầu một lần.\n"
          "🏠 Chỉ nhận căn khớp khu vực, ngân sách, số phòng, mỗi lượt tối đa 5 môi giới.\n"
          "🖼️ Ảnh và bảng so sánh ở một chỗ. Giữ căn ưng, bỏ qua căn không ưng.\n"
          "📅 Đặt lịch xem ngay trong app, môi giới chốt giờ.\n"
          "🔒 Thông tin liên hệ hai bên chỉ hiện khi đã chốt lịch.\n"
          "✏️ Xem và cập nhật nhu cầu trong mini app.\n\n"
          "Miễn phí cho người thuê."),
}


BOT_NAME = {"D": "daisy", "E": "ember", "Ee": "ember"}


def tg_chat(msgs, hot, seen=(), head=("D", "Daisy · Trợ lý ảo TrueNest"), was=None):
    """was: {vị trí: tin cũ} — tin bot sửa tại chỗ (edit_message_text): tin cũ hiện trước, mờ đi, tin mới thay đúng chỗ, giờ có «đã sửa»."""
    was = was or {}
    out = []

    def one(m, cls, hot, ed=False):
        side, text = m[0], m[1]
        if side == "day":  # nhãn ngày giữa cuộc chat, như Telegram: đoạn chat không liền một mạch
            return '<div class="tday%s">%s</div>' % (cls, E(text))
        if side == "me" and (len(m) < 3 or not m[2]):  # tin gõ tay của người dùng
            return '<div class="tm me%s">%s<i class="tt">%s</i></div>' % (cls, E(text), m[3] if len(m) > 3 else "09:41")
        if side == "me":
            src = m[2].replace("Chuyển tiếp từ ", "")
            return ('<div class="tm me' + cls + '"><div class="fw">Chuyển tiếp từ<br><b>%s</b></div><div class="ph"><img src="../shared/img/app/sh-0.webp" alt="" loading="lazy" decoding="async">'
                    '<img src="../shared/img/app/sh-1.webp" alt="" loading="lazy" decoding="async"><span>+5</span></div>%s<i class="tt">09:41</i></div>' % (E(src), E(text)))
        body = text.replace("\n", "<br>")
        if hot == LINK and LINK in body:
            body = body.replace(LINK, '<a data-next role="button" tabindex="0">%s</a>' % LINK, 1)
        rows = m[2] if len(m) > 2 else None
        kb = ""
        if rows:
            kb = '<div class="kb' + cls + '">' + "".join('<div class="kr">' + "".join(
                ('<span data-next role="button" tabindex="0">%s</span>' % E(b)) if b == hot else '<span>%s</span>' % E(b)
                for b in r) + "</div>" for r in rows) + "</div>"
        qt = " qt" if (text == EN_MSG and not rows) else ""  # bản chép để copy: hiện nhẹ trong chat, không bật ra (trùng chữ lời nhắn)
        return '<div class="tm bot%s%s%s"><div>%s</div><i class="tt">%s%s</i></div>%s' % (
            cls, qt, " ed" if ed else "", body, "đã sửa " if ed else "", m[3] if len(m) > 3 else "09:41", kb)

    for j, m in enumerate(msgs):
        isnew = (m[0], m[1]) not in seen
        if isnew and j in was:
            out.append(one(was[j], " was", None))
        out.append(one(m, " nw" if isnew else "", hot, isnew and j in was))
    desc = BOT_DESC.get(head[0])
    bn = BOT_NAME.get(head[0])
    if desc:
        # ảnh giới thiệu của bot thật (/setdescriptionpic: slide MP4 960×540, docs/brand/bots/); video chỉ nạp + chạy ở màn đang xem
        media = ('<video class="tgv" muted loop playsinline preload="none" poster="../shared/img/bot/%s-intro.webp" data-src="../shared/img/bot/%s-intro.mp4"></video>'
                 % (bn, bn)) if bn else ""
        out.insert(0, '<div class="tgd">%s<div class="tgdt"><b>%s</b>%s</div></div>' % (media, "What can this bot do?" if head[0] == "Ee" else "Bot này có thể làm gì?", E(desc).replace("\n", "<br>")))
    av = '<img src="../shared/img/bot/%s-av.webp" alt="" loading="lazy" decoding="async">' % bn if bn else head[0]
    return ('<div class="tgc"><div class="tgh"><i>%s</i><div>%s<small>bot</small></div></div><div class="tgs">%s</div>'
            '<div class="tgm">Message</div></div>' % (av, E(head[1]), "".join(out)))


# phần tử trong ảnh màn mini app (px trên ảnh 780×1641): «c» = nền card (vẽ bằng màu surface), «e» = phần tử cắt từ ảnh; x0 y0 x1 y1 bo-góc
BLOCKS = {"app/h-en-fit.webp": 'e 28 22 400 132 0;e 586 22 750 94 36;e 26 172 162 222 0;e 620 172 754 222 0;e 32 247 748 786 40;e 30 810 500 906 0;e 548 808 752 914 0;e 30 926 626 970 0;c 32 992 748 1160 32;e 44 1010 204 1142 0;e 220 1010 386 1142 0;e 396 1010 566 1142 0;e 574 1010 744 1142 0;c 32 1185 748 1320 32;e 54 1206 146 1298 46;e 162 1212 410 1294 0;e 640 1210 728 1294 44;c 32 1345 748 1509 32/32/0/0;e 58 1366 196 1408 0;e 58 1428 724 1500 0;e 30 1527 238 1623 26;e 254 1527 750 1623 26',
          "app/h-book-fit.webp": 'e 28 22 400 132 0;e 586 22 750 94 36;e 26 172 162 222 0;e 28 252 600 388 0;e 28 390 660 428 0;c 32 455 748 788 40;e 56 484 420 538 0;e 56 538 680 614 0;e 56 642 560 750 0;c 32 812 748 1641 40/40/0/0;e 56 838 420 892 0;e 545 842 726 892 0;e 58 900 512 964 32;e 58 968 494 1032 0;e 58 1042 406 1126 18;e 58 1138 426 1222 18;e 58 1234 394 1318 18;e 56 1328 672 1406 0;e 56 1432 272 1488 0;e 58 1506 722 1602 22;e 58 1620 722 1641 0'}


# thanh trạng thái giống khung máy ở landing hiện tại (giờ, sóng, wifi, pin, đảo)
SBAR = ('<div class="sbar"><b>9:41</b><span><svg viewBox="0 0 17 12" fill="currentColor"><rect x="0" y="8" width="3" height="4" rx=".8"/>'
        '<rect x="4.7" y="5.5" width="3" height="6.5" rx=".8"/><rect x="9.4" y="3" width="3" height="9" rx=".8"/><rect x="14" y="0" width="3" height="12" rx=".8"/></svg>'
        '<svg viewBox="0 0 16 12" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M1.2 4.3a9.6 9.6 0 0 1 13.6 0M3.6 6.9a6.2 6.2 0 0 1 8.8 0M6 9.4a2.8 2.8 0 0 1 4 0"/></svg>'
        '<svg viewBox="0 0 27 12" fill="currentColor"><rect x=".5" y=".5" width="22" height="11" rx="3.3" fill="none" stroke="currentColor" opacity=".4"/>'
        '<rect x="2" y="2" width="19" height="8" rx="2"/><path d="M24.2 4v4c.9-.3 1.6-1.1 1.6-2s-.7-1.7-1.6-2z" opacity=".45"/></svg></span></div>')


def h_try(steps=None, blocks=None, head=("D", "Daisy · Trợ lý ảo TrueNest"), seen0=(), hint="Chạm để Daisy đọc tin", tid="mg", attrs=""):
    from PIL import Image
    steps = steps or TRY
    blocks = BLOCKS if blocks is None else blocks
    shots, hots = [], []
    # mỗi bước có thể là chat của bot khác (phần bấm thử thứ hai đổi qua lại Daisy ↔ Ember): giữ «đã thấy» và «tin trước» riêng từng cuộc chat
    heads = {"D": ("D", "Daisy · Trợ lý ảo TrueNest"), "E": ("E", "Ember · Trợ lý thuê nhà TrueNest"), "Ee": ("Ee", "Ember · TrueNest Rental Assistant")}
    seen = {head[0]: set(seen0)}
    last = {}
    for i, st in enumerate(steps):
        scr, hot, who, cap = st[:4]
        hd = heads[st[4]] if len(st) > 4 else head
        on = " on" if i == 0 else ""
        if isinstance(scr, list):
            sn = seen.setdefault(hd[0], set()); ls = last.get(hd[0], [])
            prev = set(sn); sn |= {(m[0], m[1]) for m in scr}  # cả cuộc chat là một: tin đã hiện ở bước trước không bật lại
            keys = {(m[0], m[1]) for m in scr}
            was = {j: ls[j] for j in range(min(len(scr), len(ls))) if (ls[j][0], ls[j][1]) not in keys and ls[j][0] == "bot"}
            last[hd[0]] = scr
            whole = ' data-next role="button" tabindex="0" aria-label="Chạm để sang bước sau"' if hot == "*" else ""
            tip = ""
            shots.append('<div class="tgw%s" data-i="%d" data-h="%s"%s>%s%s</div>' % (on, i, hd[0], whole, tg_chat(scr, hot, prev, hd, was), tip))
        else:
            img, rect = scr
            bw, bh = Image.open(ROOT / "shared" / "img" / img).size
            sc_ = ""
            if img in SCROLL:  # dựng xong thì cuộn xuống phần chi tiết rồi mới bật nút (Khanh 13/12)
                lng, sy, sbar = SCROLL[img]
                lh = Image.open(ROOT / "shared" / "img" / lng).size[1]
                sc_ = ' data-scroll="../shared/img/%s" data-sy="%d" data-lh="%d" data-sbar="%d"' % (lng, sy, lh, sbar)
            shots.append('<img class="%s" data-i="%d" src="../shared/img/%s" alt="%s" loading="lazy" decoding="async" data-bw="%d" data-bh="%d" data-blocks="%s"%s>'
                         % (on.strip(), i, img, E(cap), bw, bh, blocks.get(img, ""), sc_))
            if rect:
                # rect[4:8] (nếu có): vùng phóng to quanh nút, để người xem thấy cả ngữ cảnh (ví dụ ngày + buổi), không chỉ một nút
                z = ""
                if img in PARTS:  # chỉ nhấc các nút của màn (Khanh 13/12), che chỗ gốc bằng màu nền
                    cov, ps = PARTS[img]
                    z = ' data-cover="%s" data-parts="%s"' % (cov, ";".join("%.4f %.4f %.4f %.4f %.4f" % (a / bw, b / bh, c / bw, d / bh, r / bw) for a, b, c, d, r in ps))
                hots.append('<button class="hot" data-i="%d" hidden aria-label="Chạm để sang bước sau"%s style="left:%.1f%%;top:%.1f%%;width:%.1f%%;height:%.1f%%"></button>'
                            % (i, z, rect[0] * 100, rect[1] * 100, rect[2] * 100, rect[3] * 100))
    def role(st):
        if st[2] != "kh": return "mg"
        return "web" if not isinstance(st[0], list) and st[0][0] in WEB else "kh"
    caps = "".join('<p class="cap" data-i="%d" data-r="%s"%s><b class="%s">%s</b>%s</p>' % (i, role(st), "" if i == 0 else " hidden", who,
                   "Môi giới" if who == "mg" else "Người thuê", E(st[3])) for i, st in enumerate(steps) for who in [st[2]])
    dots = "".join("<i%s></i>" % (' class="on"' if i == 0 else "") for i in range(len(steps)))
    r0 = role(steps[0])
    return ('<div class="try r-%s%s" data-try="%s" data-hint="%s"%s>'
            '<div class="dev scope-light"><div class="sc">' % ("kh" if r0 != "mg" else "mg", " web" if r0 == "web" else "", tid, E(hint), attrs) + SBAR + URLB +
            '<div class="zw">%s%s</div><i class="dimv"></i><i class="rip"></i></div></div>%s'
            # nút icon cỡ như nút ↺, nằm trước chấm chỉ bước (bạn 14/12)
            '<div class="trypos"><span class="tbi"><button type="button" class="au" data-auto aria-pressed="false" title="Tự chạy"><svg class="ic"><use href="#i-play"/></svg><span class="vh">Tự chạy</span></button>'
            '<button type="button" class="go" data-go disabled title="Bước tiếp theo"><svg class="ic"><use href="#i-ff"/></svg><span class="vh">Bước tiếp theo</span></button></span>'
            '<span class="dots">%s</span><span data-n>1/%d</span>'
            '<button type="button" class="rs" data-reset hidden aria-label="Làm lại từ đầu" title="Làm lại từ đầu"><svg class="ic"><use href="#i-redo"/></svg></button>'
            '</div></div>') % (
        "".join(shots), "".join(hots), caps, dots, len(steps))


# demo bấm thử phía người thuê (Ember): chữ là câu thật của bot (TN_DEMOS k1, k2, k45 ở landing đang chạy), màn là ảnh mini app người thuê
R_REQ = ("bot", "Đã gửi nhu cầu thuê của bạn ✅\n🏠 2PN · Sơn Trà · tối đa 15 triệu · vào ở 13/11\nChưa đủ dữ liệu giá khu này.\n\n"
         "Mình đã gửi nhu cầu này tới các môi giới có căn khớp. Có đề xuất là mình nhắn bạn tại đây; nếu sau 2 giờ chưa có, mình sẽ báo lại và gợi ý các căn đang có sẵn. "
         "Nhu cầu này có hiệu lực 7 ngày, tới 10/11.\nBạn có thể xem và sửa nhu cầu trong mini app (tối đa 3 lần, trước khi bạn gửi giờ rảnh): bấm <b>Xem / sửa nhu cầu</b> bên dưới.\n\n"
         "Mã nhu cầu (đọc cho hỗ trợ khi cần): <code>c8b90eb9b40d</code>", [["Xem / sửa nhu cầu"], ["Đóng nhu cầu"]])
R_NEW = ("bot", "Chào bạn 👋 Có <b>5 căn mới</b> hợp nhu cầu của bạn (2PN · Sơn Trà · tối đa 15 triệu), do <b>4 môi giới</b> gửi.\n"
         "Bấm <b>So sánh đề xuất</b> để xem ảnh, giá, vị trí từng căn. Ưng căn nào thì lưu lại rồi chọn giờ rảnh để đặt lịch xem.", [["So sánh đề xuất"]])
R_SCH = ("bot", "Đã gửi <b>4 giờ rảnh</b> của bạn tới <b>1 môi giới</b> (1 căn bạn chọn) ✅\nMôi giới sẽ chọn một giờ trong số đó. Có lịch xem là mình nhắn bạn ngay.\n"
         "Muốn đổi giờ: bấm <b>Sửa giờ rảnh</b> bên dưới.", [["Sửa giờ rảnh"]])
R_OK = ("bot", "Môi giới Linh Trần đã xác nhận lịch xem 🎉\n🕒 09:00 04/11\n🏠 The Monarchy\n📞 0911000111\n"
        "Mình sẽ nhắc bạn tối hôm trước và 30 phút trước giờ xem. Không đi được? Bấm <b>Xem lịch</b> để báo lại.", [["Xem lịch"]])
# giờ thật cho chuỗi người thuê 3/11: nhắn nhu cầu 08:14 → có căn 10:30 → gửi giờ rảnh 10:48 → môi giới chốt 11:20 → nhắc tối 20:00
R_REQ, R_NEW, R_SCH, R_OK = (m[:2] + (m[2] if len(m) > 2 else None, t) for m, t in ((R_REQ, "08:14"), (R_NEW, "10:30"), (R_SCH, "10:48"), (R_OK, "11:20")))
R_TRY = [
 ([("day", "3 tháng 11"), R_REQ, R_NEW], "So sánh đề xuất", "kh", "Ember báo: có 5 căn mới hợp nhu cầu."),
 (("r-offers.webp", [0.041, 0.922, 0.9179, 0.0634]), None, "kh", "5 căn từ 4 môi giới, một danh sách."),
 (("r-compare.webp", [0.2667, 0.3463, 0.3487, 0.1573]), None, "kh", "So sánh giá, độ khớp cạnh nhau."),
 (("r-home.webp", [0.041, 0.922, 0.9179, 0.0634]), None, "kh", "Xem kỹ căn, chọn căn ưng."),
 (("r-sched.webp", [0.041, 0.9293, 0.9179, 0.0561]), None, "kh", "Chọn giờ rảnh, gửi một chạm."),
 ([("day", "3 tháng 11"), R_REQ, R_NEW, R_SCH, R_OK], "Xem lịch", "kh", "Môi giới xác nhận, Ember báo ngay."),
 (("r-booked.webp", None), None, "kh", "Lịch xem 09:00, đủ liên hệ."),
]
# phần tử trong ảnh màn người thuê (px trên ảnh 480×1009), xem khung kiểm ở README
R_BLOCKS = {
"r-offers.webp": "e 150 6 332 50 0;e 18 70 332 142 0;e 14 140 480 188 0;"
 "c 18 196 462 340 16;e 28 202 140 332 12;e 144 204 352 278 0;e 356 202 454 264 0;e 146 280 450 334 0;"
 "c 18 355 462 498 16;e 28 360 140 490 12;e 144 362 344 436 0;e 344 362 454 422 0;e 146 438 450 492 0;"
 "c 18 514 462 656 16;e 28 518 140 650 12;e 144 520 344 594 0;e 344 520 454 582 0;e 146 596 450 650 0;"
 "c 18 672 462 815 16;e 28 676 140 808 12;e 144 678 344 752 0;e 350 678 454 740 0;e 146 754 450 808 0;"
 "c 18 832 462 922 16/16/0/0;e 28 836 140 918 0;e 144 838 344 914 0;e 344 838 454 900 0;e 14 926 466 1000 30",
"r-compare.webp": "e 152 6 332 50 0;e 18 70 332 142 0;e 14 146 464 208 30;c 20 216 232 332 16;e 28 222 200 324 0;c 245 216 460 332 16;e 252 222 422 306 0;"
 "e 126 346 298 458 14;e 302 346 474 458 14;e 126 456 298 570 0;e 302 456 474 570 0;"
 "c 14 572 474 1009 0;e 14 572 474 624 0;e 14 624 474 678 0;e 14 678 474 732 0;e 14 732 474 786 0;e 14 786 474 840 0;e 14 840 474 894 0;e 14 894 474 948 0;e 14 948 474 1002 0",
"r-home.webp": "e 160 6 318 50 0;e 0 58 480 384 0;e 14 390 470 464 0;e 14 466 200 532 0;"
 "e 18 546 160 642 14;e 168 546 312 642 14;e 318 546 462 642 14;c 18 662 460 770 18;e 28 672 452 764 0;e 18 786 198 824 0;"
 "c 0 826 480 918 0;e 18 832 462 914 0;e 14 924 466 1002 30",
"r-sched.webp": "e 12 10 432 70 0;c 14 70 462 158 18;e 18 72 452 156 0;"
 "c 14 166 462 615 18;e 22 172 458 232 0;e 22 244 448 298 0;e 28 294 348 354 0;e 24 360 448 400 0;e 28 400 448 462 0;e 24 468 448 508 0;e 28 508 448 608 0;"
 "e 18 636 462 670 0;c 14 672 462 766 16;e 22 674 458 762 0;e 18 778 262 818 0;c 14 820 462 920 16;e 26 824 452 896 0;e 14 930 466 1002 30",
"r-booked.webp": "e 164 6 308 50 0;c 20 78 460 268 18;e 30 88 292 176 0;e 262 88 452 142 16;e 28 184 452 262 0;e 20 286 94 320 0;"
 "c 20 326 460 440 18;e 26 332 454 436 0;e 20 460 462 522 0;c 20 530 460 732 18;e 32 542 442 720 0;e 20 750 152 788 0;c 20 790 460 918 18;e 32 800 448 916 0;e 14 924 466 1004 0",
}


# các nút nhấc khỏi màn mini app (px trên ảnh 780×1641, tách tự động theo nền; x0 y0 x1 y1 bo-góc), màu nền để che chỗ gốc
# màn cuộn được: (ảnh cả trang 780 px, cuộn bao nhiêu px, mép trên thanh nút ghim đáy trên ảnh màn) — thanh nút đứng yên, phần trên cuộn
WEB = {"app/h-en-fit.webp", "app/h-book-fit.webp"}  # màn trang /s/ khách mở trong trình duyệt
URLB = ('<div class="urlb" aria-hidden="true"><span class="url"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">'
        '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg><b>truenest.vn/s/song-han-3pn</b></span></div>')
SCROLL = {"app/h-en-fit.webp": ("app/h-en-long.webp", 1600, 1509)}
PARTS = {
    "app/h-en-fit.webp": ("bg", [(30, 1527, 240, 1624, 24), (254, 1527, 752, 1624, 24)]),
    "app/h2-after.webp": ("surface", [(64, 732, 314, 820, 44)]),
    "app/h2-sheet.webp": ("bg", [(32, 1517, 382, 1609, 28)]),
    "app/h2-liked.webp": ("surface", [(64, 836, 716, 924, 44)]),
    "app/h2-deal.webp": ("bg", [(32, 1525, 748, 1617, 28)]),
    "r-booked.webp": ("bg", [(247, 931, 459, 993, 31)]),
    "app/h3-br0.webp": ("surface", [(64, 524, 716, 596, 36)]),
    "app/h3-br1.webp": ("surface", [(271, 909, 569, 949, 8)]),
    "app/h3-detail.webp": ("surface", [(32, 791, 748, 895, 0)]),
    "app/h3-post.webp": ("bg", [(32, 1525, 382, 1617, 28)]),
    "app/h3-hub.webp": ("bg", [(400, 205, 748, 553, 40)]),
    "app/h4-new0.webp": ("surface", [(60, 383, 217, 455, 18)]),
    "app/h4-new1.webp": ("bg", [(32, 1525, 748, 1617, 28)]),
    "app/h4-sel.webp": ("bg", [(32, 1525, 748, 1617, 28)]),
    "app/h4-review.webp": ("bg", [(398, 1525, 748, 1617, 28)]),
    "app/h4-xc.webp": ("surface", [(56, 800, 724, 888, 20)]),
    "app/h4-xp.webp": ("bg", [(32, 1525, 748, 1617, 28)]),
    "app/h4-xb.webp": ("bg", [(32, 1525, 748, 1617, 28)]),
    "app/h4-mset.webp": ("surface", [(398, 465, 720, 545, 20)]),
    "app/h4-vw0.webp": ("surface", [(64, 942, 398, 1030, 44)]),
    "app/h-book-fit.webp": ("surface", [(60, 904, 252, 960, 28), (263, 903, 510, 961, 29), (60, 972, 292, 1028, 28), (304, 968, 492, 1028, 30),
                                        (60, 1044, 404, 1124, 22), (60, 1140, 424, 1220, 22), (60, 1236, 392, 1316, 22)]),
}


# ---- bấm thử phần 2 (Khanh 13/12: thêm nhắc lịch, phản hồi, follow up; rồi «tách môi giới và khách ra»): hai máy riêng.
# Môi giới (Daisy) nối tiếp phần 1: Ivan đặt lịch trên trang /s/ bằng trình duyệt, nên Daisy hỏi kết quả kiểu chung (không phải nút Chốt của khách Ember).
# Nguồn: reminders/feat_remind_viewings._pre30_text/_pre30_markup, _feedback_text/_feedback_markup; broker_clients/feat_viewings (vw:liked → «Đã ghi: Khách thích ✓»
# + deal_button_rows), broker_clients/feat_deals._ask_deal_amount + câu «Đã lưu giao dịch…».
S_D_DONE = DONE
S_D_PRE = ("bot", "⏰ Chị ơi, còn 30 phút nữa là lịch xem nhà.\n\nKhách: Ivan Petrov\nĐiện thoại: 0905 ••• 209\nThời gian: 10:00, 13/12/2026\nCăn xem:\n• 3PN · Sông Hàn Residence",
           [["Xem lịch trong app"], ["Tắt thông báo này"]], "09:30")
S_D_FB = ("bot", "💬 Sáng nay chị dẫn Ivan Petrov đi xem:\n• 3PN · Sông Hàn Residence\n\nKhách phản ứng thế nào ạ?",
          [["✅ Đã xem", "👍 Khách thích"], ["🚫 Không đến", "❌ Hủy lịch"], ["📱 Mở buổi xem trong app"], ["Tắt thông báo này"]], "12:00")
S_D_LIKED = ("bot", "Đã ghi: Khách thích ✓", [["Ghi deal"], ["☰ Trang chính"]], "12:01")
S_D_ASK = ("bot", "Hoa hồng giao dịch này bao nhiêu ạ? 🎉\n👤 Ivan Petrov — 🏠 3PN · Sông Hàn Residence\n(vd: 15tr, hoặc gõ “bỏ qua”)", [["❌ Hủy"]], "16:20")
S_D_AMT = ("me", "14tr", None, "16:21")
S_D_DEAL = ("bot", "Đã lưu giao dịch Ivan Petrov: hoa hồng 14tr 🎉 Căn 3PN · Sông Hàn Residence đã chuyển sang Đã cho thuê.", None, "16:21")
MG2_CTX = [DAY12, S_D_DONE, DAY13]
TRY_MG2 = [
 (MG2_CTX + [S_D_PRE], "*", "mg", "Chủ nhật 09:30: Daisy nhắc 30 phút trước giờ xem."),
 (MG2_CTX + [S_D_PRE, S_D_FB], "📱 Mở buổi xem trong app", "mg", "12:00: xem xong, Daisy hỏi khách phản ứng thế nào."),
 (("app/h2-after.webp", [0.0821, 0.4461, 0.3205, 0.0536]), None, "mg", "Buổi xem trong app: ghi kết quả một chạm."),
 (("app/h2-sheet.webp", [0.041, 0.9244, 0.4487, 0.0561]), None, "mg", "Ghi lại ý kiến của khách."),
 (("app/h2-liked.webp", [0.0821, 0.5094, 0.8359, 0.0536]), None, "mg", "Khách chốt thì ghi giao dịch luôn."),
 (("app/h2-deal.webp", [0.041, 0.9293, 0.9179, 0.0561]), None, "mg", "Khách, căn đã điền sẵn; gõ hoa hồng."),
 (("app/h2-done.webp", None), None, "mg", "Đã ghi giao dịch; căn tự chuyển sang Đã cho thuê."),
]
# Người thuê (Ember) nối tiếp demo Ember có sẵn (2PN Sơn Trà, The Monarchy, môi giới Linh Trần, 09:00 04/11), tiếng Việt.
# Nguồn: renter/renter_prep.build_texts (tối hôm trước, 30 phút trước), renter/feat_renter.debrief_ask_content/_debrief_optional,
# renter/broker_review (chấm sao), renter/renter_followup (T1 sau «Có thể chốt», chúc mừng), renter_text (bản vi hiệu lực).
R2_EVE = ("bot", "Ngày mai (04/11) bạn có 1 buổi xem:\n• 09:00 — The Monarchy · môi giới Linh Trần\n\nVài câu nên hỏi chủ nhà/môi giới ngay tại chỗ:\n"
          "1. Giá thuê đã gồm những gì (phí quản lý, internet, dọn phòng, gửi xe)?\n"
          "2. Điện nước tính giá nhà nước (EVN) hay giá dịch vụ? Bao nhiêu một số/khối?\n"
          "3. Cọc mấy tháng? Điều kiện để lấy lại cọc khi trả nhà?\n"
          "4. Hợp đồng có bản tiếng Anh/song ngữ không?\n"
          "5. Chủ nhà có đăng ký tạm trú cho bạn không?\n"
          "6. Có cho nuôi thú cưng, có khách ở qua đêm được không?\n"
          "7. Đồ hỏng trong lúc ở thì ai sửa, ai trả tiền?", [["Xem lịch"], ["Mở lại danh sách câu hỏi"]], "20:00")
R2_SOON = ("bot", "Còn 30 phút nữa là tới buổi xem lúc 09:00 với Linh Trần. Nhớ 4 điều này:\n"
           "✅ Xem sổ hồng hoặc giấy uỷ quyền của người cho thuê.\n✅ Không đặt cọc giữ chỗ cho căn mình chưa xem tận mắt.\n"
           "✅ Mọi khoản tiền đã thoả thuận phải ghi vào hợp đồng.\n✅ Khi nhận nhà, chụp ảnh hiện trạng từng phòng.", [["Xem lịch"]], "08:30")
R2_DEB = ("bot", "Buổi xem lúc 09:00 04/11 với Linh Trần: bạn thấy căn này thế nào? Mỗi căn một chạm.\n\n🏠 The Monarchy · 11 triệu · Còn trống",
          [["Ưng", "Không ưng"], ["Có thể chốt", "Không xem được"]], "10:00")
R2_OPT = ("bot", "Đã ghi: Có thể chốt. Thêm vài điểm nếu muốn (bỏ qua cũng được):",
          [["Đúng như ảnh", "Sáng", "Yên tĩnh"], ["Môi giới nhiệt tình", "Ồn"], ["Mùi/ẩm", "Giá chưa xứng"], ["Gõ thêm ghi chú", "Xong"]], "10:00")
R2_THX = ("bot", "Cảm ơn bạn, mình đã ghi lại buổi xem này.", None, "10:01")
R2_RATE = ("bot", "Linh Trần hỗ trợ buổi xem lúc 09:00 04/11 thế nào? Nếu bạn thuê căn qua môi giới này, số sao bạn chấm sẽ được gộp ẩn danh vào điểm công khai của họ.",
           [["1★", "2★", "3★", "4★", "5★"], ["Bỏ qua"]], "10:01")
R2_FU = ("bot", "Căn The Monarchy: bạn đang ở bước nào rồi?", [["Đã đặt cọc / ký"], ["Đang thương lượng"], ["Chưa, còn nghĩ"]], "18:00")
R2_YAY = ("bot", "Chúc mừng bạn với The Monarchy! Mình dừng gửi căn mới cho bạn nhé?", [["Ừ, mình xong rồi"], ["Chưa, tìm tiếp"]], "18:01")
R2_CTX = [("day", "3 tháng 11"), R_REQ, R_NEW, R_SCH, R_OK]
TRY_KH2 = [
 (R2_CTX + [R2_EVE], "*", "kh", "20:00 tối hôm trước: nhắc giờ, kèm câu nên hỏi tại chỗ."),
 (R2_CTX + [R2_EVE, ("day", "4 tháng 11"), R2_SOON], "Xem lịch", "kh", "30 phút trước giờ xem: 4 điều nên nhớ."),
 (("r-booked.webp", [0.5146, 0.9227, 0.4417, 0.0614]), None, "kh", "Lịch đã đặt: giờ, môi giới, câu nên hỏi; tới nơi gọi một chạm."),
 (R2_CTX + [R2_EVE, ("day", "4 tháng 11"), R2_SOON, R2_DEB], "Có thể chốt", "kh", "Xem xong, mỗi căn một chạm."),
 (R2_CTX + [R2_EVE, ("day", "4 tháng 11"), R2_SOON, R2_OPT], "Xong", "kh", "Thêm vài ý nếu muốn, bỏ qua cũng được."),
 (R2_CTX + [R2_EVE, ("day", "4 tháng 11"), R2_SOON, R2_THX, R2_RATE], "5★", "kh", "Chấm sao môi giới, gộp ẩn danh vào điểm công khai."),
 (R2_CTX + [R2_EVE, ("day", "4 tháng 11"), R2_SOON, R2_THX, R2_RATE, R2_FU], "Đã đặt cọc / ký", "kh", "Chiều hôm đó: Ember hỏi bạn tới bước nào."),
 (R2_CTX + [R2_EVE, ("day", "4 tháng 11"), R2_SOON, R2_THX, R2_RATE, R2_FU, R2_YAY], None, "kh", "Thuê xong, Ember hỏi có dừng gửi căn mới không."),
]



# ---- 3 tính năng «Đỡ việc» thành chuỗi chat ↔ mini app (Khanh 13/12 «làm như phần 2»). Màn app chụp 13/12 trên webapp dev + DB demo (giờ giả 08:05 13/12).
# Cầu Zalo: /settings/bridges «Lấy mã liên kết» → «Gửi lại link vào Telegram» → tin Daisy (db/bridge_links.link_texts, intake/feat_bridge_link)
#   → «🔗 Đã liên kết Zalo!» (zalo_bridge/core.js) → tin chuyển từ Zalo (intake/feat_bridge._post_original) + thẻ căn → «Đã lưu».
# Đăng bài: «Đã lưu» → chi tiết căn, dòng «Bài đăng» → màn Bài đăng «Chia sẻ» (chưa bật chia sẻ kèm ảnh: chép chữ, toast thật).
# Mỗi sáng: bản tin sáng sinh bằng reminders/feat_remind_digests._morning trên DB demo (rút bớt phần Việc khách hàng còn 2 dòng) → trang chính → buổi xem 10:00.
A_REQ = ("bot", "Link liên kết Zalo chị vừa xin trong app:\n\n🔗 <b>Liên kết Zalo</b>\n\nMã của chị: <code>ZN-6W6UAH</code>\nHiệu lực 15 phút, dùng 1 lần.\n\n"
         "1. Chép mã rồi bấm «Mở Zalo»: Zalo mở trang của TrueNest.\n2. Trong Zalo bấm Nhắn tin, dán mã rồi gửi.\n"
         "3. Nhận tin «Đã liên kết» là xong: tin chị chuyển tiếp trên Zalo sẽ tự về bot Telegram này.", [["Mở Zalo"]], "08:10")
A_OK = ("bot", "🔗 Đã liên kết Zalo! Tin chuyển tiếp vào tài khoản Zalo nhận tin sẽ về đây như tin chuyển tiếp; bấm lưu trên thẻ thì tin mới vào kho.", None, "08:11")
A_ZFWD = ("bot", "📥 Tin chuyển từ Zalo — em đọc như tin chuyển tiếp nhé:\n\n" + FWD[1], None, "09:20")
A_CARD = ("bot", CARD, CARD_ROWS, "09:20")
A_SAVED = SAVED[:3] + ("09:21",)
CH_BRIDGE = [
 (("app/h3-br0.webp", [0.0821, 0.3193, 0.8359, 0.0439]), None, "mg", "Cài đặt › Liên kết Zalo: lấy mã một chạm."),
 (("app/h3-br1.webp", [0.3526, 0.5564, 0.3718, 0.0195]), None, "mg", "Mã hiện ngay; gửi link vào Telegram nếu cần."),
 ([("day", "13 tháng 12"), A_REQ], "*", "mg", "Daisy gửi mã và nút Mở Zalo."),
 ([("day", "13 tháng 12"), A_REQ, A_OK, A_ZFWD, A_CARD], "✅ Đúng rồi, lưu tin", "mg", "Gửi mã trong Zalo là liên kết xong. Bài chuyển tiếp trong Zalo về thành thẻ căn."),
 ([("day", "13 tháng 12"), A_REQ, A_OK, A_ZFWD, CARD_KEPT + ("09:20",), A_SAVED], None, "mg", "Lưu một chạm, không phải mở app khác."),
]
B_SAVED = SAVED[:3] + ("09:21",)
CH_POST = [
 ([("day", "13 tháng 12"), FWD[:3] + ("09:20",), CARD_KEPT + ("09:20",), B_SAVED], "*", "mg", "Căn vừa lưu. Mở app, vào căn đó."),
 (("app/h3-detail.webp", [0.041, 0.482, 0.9179, 0.0634]), None, "mg", "Chi tiết căn › Bài đăng: bài viết sẵn tiếng Việt, tiếng Anh."),
 (("app/h3-post.webp", [0.041, 0.9293, 0.4487, 0.0561]), None, "mg", "Chọn kênh, ngôn ngữ; ảnh kèm tên của bạn."),
 (("app/h3-shared.webp", None), None, "mg", "Bài đã chép, mở Facebook rồi dán."),
]
C_BRIEF = ("bot", "☀️ Chào buổi sáng chị!\n\n📌 Hôm nay:\n• 2 yêu cầu chờ chốt — Khách đã gửi giờ xem, chờ chị xác nhận\n• Ivan Petrov — 10:00 · 3PN · Sông Hàn Residence\n\n"
           "👀 Khách xem căn hôm qua:\n• 22 lượt mở link · 40 lượt bấm liên hệ · 0 lịch hẹn\n• Xem nhiều, chưa ai đặt lịch: 1PN · Lotus Garden (10 lượt mở / 7 ngày) — Mới có 4 ảnh\n\n"
           "📌 Việc khách hàng:\n1. Khách mới Nguyễn Văn Phúc chưa được gửi tin.\n2. Khách mới Lukas Schneider chưa được gửi tin.",
           [["1. Gửi", "2. Gửi"], ["Xem phễu", "Thêm ảnh", "Tắt nhắc follow-up"], ["Tắt bản tin sáng", "Dashboard"]], "08:05")
CH_TODAY = [
 ([("day", "13 tháng 12"), C_BRIEF], "*", "mg", "08:05: bản tin sáng gom việc hôm nay."),
 (("app/h3-hub.webp", [0.5128, 0.1249, 0.4462, 0.2121]), None, "mg", "Mở app: trang chính hiện đúng việc hôm nay."),
 (("app/h3-vw.webp", None), None, "mg", "Chạm ô lịch xem: mở thẳng buổi xem 10:00."),
]
# ---- 13 tab còn lại của phần trưng bày thành chuỗi chat ↔ mini app (Khanh 13/12: «làm cho đầy đủ hết luôn»).
# Màn app: webapp demo thật (giờ giả 13–14/12) và bộ chụp Ember của repo (ui/v3-renter-code-2026-11-28, harness acceptance);
# lời bot: chạy đúng hàm của bot trên DB demo (client_match_notice, lead xbroker, build_booking_message, _morning, _step_view_base,
# listing_changed_text) hoặc chép nguyên câu trong code. Bản tin sáng chỉ giữ phần liên quan tab (đã rút gọn).
D14 = ("day", "14 tháng 12")
D3_11 = ("day", "3 tháng 11")
D4_11 = ("day", "4 tháng 11")
MN_NOTICE = ("bot", "👥 Khách Anna Kowalski — Sơn Trà, 2PN, tối đa 20.000.000đ. Danh mục cho thuê của chị có 3 căn phù hợp:\n"
             "1. 2PN · Sea Breeze Tower — 16,5tr\n2. 2PN · Coral Bay Suites — 12,5tr\n3. 2PN · Coral Bay Suites — 11,5tr",
             [["📱 Xem 3 căn phù hợp"], ["Tắt thông báo này"]], "08:06")
SD_BRIEF = ("bot", "☀️ Chào buổi sáng chị!\n\n📌 Hôm nay:\n• Lukas Schneider — 09:00 · Villa 3PN · Hà Bổng, Ngũ Hành Sơn\n"
            "• Trần Minh Thư — 11:00 · 3PN · Sông Hàn Residence\n\n👀 Khách xem căn hôm qua:\n"
            "• 11 lượt mở link · 0 lượt bấm liên hệ · 1 lịch hẹn\n"
            "• Xem nhiều, chưa ai đặt lịch: 1PN · Lotus Garden (8 lượt mở / 7 ngày) — Mới có 4 ảnh",
            [["Xem phễu", "Thêm ảnh"], ["Dashboard"]], "08:05")
MK_BRIEF = ("bot", "☀️ Chào buổi sáng chị!\n\n📊 Bản tin thị trường:\n📈 Tuần 07/12–13/12: 5 việc nên làm\n"
            "1. 2PN · Sea Breeze Tower: 16 tr thay vì 16,5 tr mở thêm khách\n2. 2PN · Coral Bay Suites: 12 tr thay vì 12,5 tr mở thêm khách\n"
            "3. Ghi thời hạn thuê và độ yên tĩnh cho 21 căn\n4. Gửi 2PN · Green Leaf Apartment (10,5 tr) cho khách của bạn\n"
            "5. Ghi số tháng cọc ngay trong bài đăng\nThị trường: 57,0% khách hỏi thời hạn thuê, chỉ 7,9% tin ghi.\nTính lúc 08:05 sáng nay.",
            [["Bản tin thị trường tuần"]], "08:05")
XB_LEAD = ("bot", "🎯 Có lead mới phù hợp với tin của chị!\n\nCần: 4PN · Ngũ Hành Sơn · 35tr-60tr · villa\n\n"
           "Tin phù hợp:\n• Villa 4PN · Trường Sa, Ngũ Hành Sơn — 50tr (Match 100%)",
           [["📱 Đề xuất ngay"], ["🔕 Tắt thông báo loại này"]], "08:31")
XB_RESP = ("bot", "🎉 Có môi giới phản hồi cho khách <b>Lukas Schneider</b> (1/3).", [["👀 Xem đề xuất"]], "09:01")
MP_BOOK = ("bot", "📅 <b>Khách vừa đặt lịch xem!</b>\n\n👤 Trần Minh Thư\n📱 •••••••112 · Khách chọn Zalo, số hiện sau khi chị xác nhận\n"
           "🏠 3PN · Sông Hàn Residence · 28tr\n📍 Trần Hưng Đạo, An Hải\n📅 Muốn xem: Thứ 2, 14/12 · buổi sáng (từ 09:00)\n📌 Trạng thái tin: đang đăng",
           [["✅ 09:00", "✅ 10:00", "✅ 11:00"], ["🕙 Giờ khác", "🚫 Từ chối"], ["👀 Xem chi tiết"]], "19:41")
VW_PRE = ("bot", "⏰ Chị ơi, còn 30 phút nữa là lịch xem nhà.\n\nKhách: Trần Minh Thư\nĐiện thoại: 0905778112\nThời gian: 11:00, 14/12/2026\n"
          "Căn xem:\n• 3PN · Sông Hàn Residence", [["Xem lịch trong app"], ["Tắt thông báo này"]], "10:30")
E_NEED = ("me", "Cần căn hộ 2PN ở Sơn Trà, tối đa 15 triệu, vào ở 13/11, mình có nuôi mèo", None, "08:14")
E_SUM = ("bot", "Mình đã hiểu nhu cầu của bạn như sau:\n🏠 2 phòng ngủ · Sơn Trà · tối đa 15 triệu/tháng · vào ở 13/11\n"
         "Đúng chưa? Bấm <b>Gửi nhu cầu</b> để mình gửi tới các môi giới có căn khớp.\nĐã ghi thêm: Tôi có thú cưng.\n"
         "Chưa đủ dữ liệu giá khu này.\n\nGửi rồi bạn vẫn sửa được (tối đa 3 lần) trong mini app, cho tới khi bạn gửi giờ rảnh cho môi giới.",
         [["Gửi nhu cầu", "Viết lại", "Hủy"]], "08:14")
E_PRICE = ("bot", "Căn bạn đang xem có thay đổi: Căn hộ 2PN Sơn Trà nay giá 11,5 triệu (trước đó 12,5 triệu).",
           [["So sánh đề xuất"], ["Vẫn muốn xem", "Bỏ qua căn này"]], "21:10")
E_KEEP = ("bot", "Đã giữ căn này trong danh sách đề xuất của bạn.", None, "21:11")

CH_MATCH = [
 (("app/h4-new0.webp", [0.0769, 0.2334, 0.2013, 0.0439]), None, "mg", "Dán tin nhắn của khách vào ô Thêm khách."),
 (("app/h4-new1.webp", [0.041, 0.9293, 0.9179, 0.0561]), None, "mg", "Daisy điền sẵn tên, số, nhu cầu. Bạn lưu."),
 ([DAY13, MN_NOTICE], "📱 Xem 3 căn phù hợp", "mg", "Lưu xong, Daisy báo ngay: có 3 căn hợp."),
 (("app/h4-cmatch.webp", None), None, "mg", "3 căn hợp nhất, kèm lý do khớp."),
]
CH_SEND = [
 (("app/h4-sel.webp", [0.041, 0.9293, 0.9179, 0.0561]), None, "mg", "Chọn 3 căn hợp nhất cho Anna."),
 (("app/h4-review.webp", [0.5103, 0.9293, 0.4487, 0.0561]), None, "mg", "Xem lại, chọn tiếng Anh, gửi."),
 (("app/h4-guest.webp", [0.0308, 0.3784, 0.9385, 0.1511]), None, "kh", "Anna mở link: trang tiếng Anh có tên bạn."),
 ([D14, SD_BRIEF], "Xem phễu", "mg", "Sáng hôm sau: bao nhiêu lượt mở, bấm liên hệ."),
 (("app/h4-funnel.webp", None), None, "mg", "Phễu khách xem căn trên Dashboard."),
]
CH_XB = [
 (("app/h4-xc.webp", [0.0718, 0.4875, 0.8564, 0.0536]), None, "mg", "Thiếu căn cho Lukas: đăng tìm, không lộ tên, số khách."),
 ([DAY13, XB_LEAD], "📱 Đề xuất ngay", "mg", "Môi giới có căn khớp nhận tin."),
 (("app/h4-xp.webp", [0.041, 0.9293, 0.9179, 0.0561]), None, "mg", "Họ xác nhận căn còn trống, gửi đề xuất."),
 ([DAY13, XB_RESP], "👀 Xem đề xuất", "mg", "Daisy báo bạn: có đề xuất."),
 (("app/h4-xb.webp", [0.041, 0.9293, 0.9179, 0.0561]), None, "mg", "Ưng căn thì xác nhận."),
 (("app/h4-xok.webp", None), None, "mg", "Liên hệ hai bên mở cùng lúc."),
]
CH_MP = [
 (("app/h4-mset.webp", [0.5103, 0.2834, 0.4128, 0.0488]), None, "mg", "Trang mang tên bạn: chép link, gắn vào bio."),
 (("app/h4-mpage.webp", [0.041, 0.4558, 0.9179, 0.3778]), None, "kh", "Khách mở trang, xem căn nổi bật."),
 (("app/h4-mdet.webp", [0.5115, 0.9317, 0.4474, 0.0561]), None, "kh", "Đủ giá, ảnh, tiện ích; đặt lịch ngay."),
 (("app/h4-mform.webp", [0.0769, 0.766, 0.8462, 0.0548]), None, "kh", "Chọn ngày, buổi, kênh liên lạc."),
 ([DAY13, MP_BOOK], None, "mg", "Daisy báo bạn có lịch mới."),
]
CH_VW = [
 ([DAY13, MP_BOOK], "👀 Xem chi tiết", "mg", "Khách đặt lịch qua trang của bạn."),
 (("app/h4-vw0.webp", [0.0821, 0.574, 0.4282, 0.0536]), None, "mg", "Buổi xem chờ xác nhận."),
 (("app/h4-vw1.webp", [0.5103, 0.9147, 0.2141, 0.0561]), None, "mg", "Chọn giờ trong buổi khách chọn."),
 (("app/h4-vw2.webp", [0.0821, 0.5679, 0.4269, 0.0439]), None, "mg", "Đã hẹn: số khách hiện, chép sẵn tin báo giờ."),
 ([DAY13, MP_BOOK[:2] + (None, "19:41"), D14, VW_PRE], None, "mg", "Hôm sau, Daisy nhắc trước 30 phút."),
]
CH_LR = [
 (("app/h4-lrd.webp", [0.041, 0.8367, 0.9179, 0.0408]), None, "mg", "Mỗi căn có ô Hiệu quả của căn."),
 (("app/h4-lr.webp", [0.0513, 0.4839, 0.8974, 0.1073]), None, "mg", "84 lượt xem, chưa ai liên hệ: Daisy gợi ý thêm ảnh."),
 ([D14, SD_BRIEF], "Thêm ảnh", "mg", "Bản tin sáng nhắc căn xem nhiều mà chưa ai hẹn."),
 (("app/h4-lphoto.webp", None), None, "mg", "Mở thẳng ô ảnh của căn để thêm."),
]
CH_MK = [
 ([D14, MK_BRIEF], "Bản tin thị trường tuần", "mg", "Thứ Hai, bản tin sáng có thêm tin thị trường."),
 (("app/h4-mk1.webp", [0.0487, 0.0743, 0.2962, 0.039]), None, "mg", "Năm điều đáng biết trong tuần."),
 (("app/h4-mk2.webp", None), None, "mg", "Việc nên làm cho từng khách, từng căn của bạn."),
]
CH_RNEED = [
 ([D3_11, E_NEED], "*", "kh", "Nhắn nhu cầu như nhắn tin."),
 ([D3_11, E_NEED, E_SUM], "Gửi nhu cầu", "kh", "Ember đọc lại, bạn xác nhận."),
 ([D3_11, E_NEED, E_SUM[:2] + (None, "08:14"), R_REQ], "Xem / sửa nhu cầu", "kh", "Đã gửi tới môi giới có căn khớp."),
 (("app/h4-rreq.webp", None), None, "kh", "Xem, sửa nhu cầu trong app."),
]
CH_ROFF = [
 ([D3_11, R_NEW], "So sánh đề xuất", "kh", "Ember báo có 5 căn mới."),
 (("app/h4-roff.webp", [0.041, 0.1639, 0.9179, 0.1609]), None, "kh", "5 căn từ 4 môi giới, khớp nhất lên đầu."),
 (("app/h4-rhome.webp", None), None, "kh", "Xem kỹ một căn: giá, độ khớp, môi giới."),
]
CH_RCMP = [
 (("app/h4-rcmp.webp", [0.659, 0.4893, 0.3026, 0.0329]), None, "kh", "So giá, khớp, diện tích cạnh nhau; lưu căn ưng."),
 ([D3_11, E_PRICE], "Vẫn muốn xem", "kh", "Căn đã lưu giảm giá, Ember báo ngay."),
 ([D3_11, E_PRICE[:2] + (None, "21:10"), E_KEEP], None, "kh", "Căn vẫn nằm trong danh sách của bạn."),
]
CH_RSCH = [
 (("r-home.webp", [0.041, 0.922, 0.9179, 0.0634]), None, "kh", "Ưng căn nào thì chọn căn đó."),
 (("r-sched.webp", [0.041, 0.9293, 0.9179, 0.0561]), None, "kh", "Chọn giờ rảnh một lần cho cả danh sách."),
 ([D3_11, R_SCH, R_OK], "Xem lịch", "kh", "Môi giới chốt giờ, Ember báo ngay."),
 (("app/h4-rbook.webp", None), None, "kh", "Lịch đã đặt: giờ, môi giới, câu nên hỏi."),
]
CH_RDEB = [
 ([D4_11, R2_DEB], "Có thể chốt", "kh", "Xem xong, mỗi căn một chạm."),
 ([D4_11, R2_DEB[:2] + (None, "10:00"), R2_OPT], "Xong", "kh", "Thêm vài ý nếu muốn."),
 ([D4_11, R2_DEB[:2] + (None, "10:00"), R2_OPT[:2] + (None, "10:00"), R2_THX], "*", "kh", "Ember ghi lại cảm nhận của bạn."),
 (("app/h4-rhist.webp", None), None, "kh", "Lịch sử căn đã xem, kèm ghi chú."),
]
CH_RPRIV = [
 ([D3_11, R_SCH, R_OK], "*", "kh", "Số của bạn chỉ tới môi giới khi họ chốt giờ xem."),
 (("app/h4-rpriv.webp", [0.041, 0.1548, 0.9179, 0.0743]), None, "kh", "Mục Riêng tư: ai đang giữ số của bạn."),
 (("app/h4-rwho.webp", None), None, "kh", "Hủy lịch là số được gỡ."),
]
CHAINS = {"bridge": CH_BRIDGE, "post": CH_POST, "today": CH_TODAY, "match": CH_MATCH, "send": CH_SEND, "xbroker": CH_XB,
          "mpage": CH_MP, "viewings": CH_VW, "lreport": CH_LR, "market": CH_MK,
          "r-need": CH_RNEED, "r-offers": CH_ROFF, "r-compare": CH_RCMP, "r-sched": CH_RSCH, "r-debrief": CH_RDEB, "r-privacy": CH_RPRIV}


def try_mg2():
    return h_try(TRY_MG2, {}, ("D", "Daisy · Trợ lý ảo TrueNest"), {DAY12[:2], S_D_DONE[:2]}, "Chạm để đọc tiếp", "mg2")


def try_kh2():
    return h_try(TRY_KH2, {}, ("E", "Ember · Trợ lý thuê nhà TrueNest"), {m[:2] for m in R2_CTX}, "Chạm để đọc tiếp", "kh2")


def r_try():
    return h_try(R_TRY, R_BLOCKS,
                 ("E", "Ember · Trợ lý thuê nhà TrueNest"), {R_REQ[:2], ("day", "3 tháng 11")}, "Chạm để xem", "kh")


# ---- một khối bấm thử, 3 giai đoạn mỗi trang, mỗi giai đoạn 3–5 bước (đặc tả 14/12 mục C.1) ----
# Dùng lại đúng các tin thật và ảnh màn ở trên; chỉ chia lại bước. Mỗi giai đoạn là một máy bấm thử riêng (h_try),
# giai đoạn sau mở ra với cuộc chat đã có sẵn các tin của giai đoạn trước.
D_C2 = [DAY11] + CTX + [SENT[:2] + (None,)]
D_C3 = [DAY12, S_D_DONE, DAY13, S_D_PRE]
D_STAGES = [
 ("Tạo tin đăng & Tìm khách phù hợp", [
   "Chuyển tiếp tin từ Zalo, WhatsApp hoặc Telegram. Daisy tự động trích xuất thông tin và tạo tin đăng trong ứng dụng quản lý TrueNest.",
   "Ngay khi tin đăng được lưu, Daisy thông báo những khách hàng có nhu cầu phù hợp và soạn sẵn tin nhắn giới thiệu bằng ngôn ngữ của khách.",
   "Khách hàng xem hình ảnh, thông tin chi tiết của căn qua trang giới thiệu và chủ động đặt lịch xem nhà."],
  [([DAY11, FWD, RECV, ("bot", CARD, CARD_ROWS)], "✅ Đúng rồi, lưu tin", "mg", "Chuyển tiếp tin Zalo, Daisy đọc ra thẻ căn."),
   ([DAY11] + CTX + [MATCH], "1. Gửi cho Ivan Petrov", "mg", "Daisy báo: căn hợp với Ivan."),
   ([DAY11] + CTX + [COMPOSE], LINK, "mg", "Lời nhắn tiếng Anh soạn sẵn; Ivan mở link."),
   (("app/h-en-fit.webp", [0.3256, 0.9305, 0.6359, 0.0585]), None, "kh", "Trang căn bằng tiếng Anh."),
   (("app/h-book-fit.webp", None), None, "kh", "Ivan chọn ngày và buổi xem.")],
  ("D", {DAY11[:2]})),
 ("Đặt lịch & Nhắc hẹn", [
   "Khi khách đặt lịch xem nhà, Daisy gửi thông báo ngay trên Telegram để bạn xác nhận thời gian phù hợp.",
   "Trước giờ hẹn 30 phút, Daisy gửi lời nhắc kèm thông tin căn và thông tin liên hệ của khách hàng."],
  [(D_C2 + [DAY12, BOOK], "✅ 10:00", "mg", "Ivan vừa đặt lịch; bạn chốt giờ."),
   (D_C2 + [DAY12, BOOK[:2] + (None, "19:05"), DONE], "*", "mg", "Đã chốt lịch xem 10:00."),
   (D_C2 + [DAY12, BOOK[:2] + (None, "19:05"), DONE, DAY13, S_D_PRE], None, "mg", "Chủ nhật 09:30: nhắc 30 phút trước giờ xem.")],
  ("D", {m[:2] for m in D_C2})),
 ("Theo dõi & Ghi nhận giao dịch", [
   "Sau buổi xem nhà, Daisy nhắc bạn cập nhật kết quả và lưu lại phản hồi của khách hàng trên TrueNest.",
   "Khi khách đặt cọc, bạn có thể ghi nhận giao dịch với thông tin khách hàng và căn đã được điền sẵn. Chỉ cần nhập hoa hồng, trạng thái căn sẽ tự động chuyển sang Đã cho thuê."],
  [(D_C3 + [S_D_FB], "📱 Mở buổi xem trong app", "mg", "Xem xong, Daisy hỏi khách phản ứng thế nào."),
   (("app/h2-after.webp", [0.0821, 0.4461, 0.3205, 0.0536]), None, "mg", "Mở buổi xem: ghi kết quả một chạm."),
   (("app/h2-liked.webp", [0.0821, 0.5094, 0.8359, 0.0536]), None, "mg", "Khách chốt thì ghi giao dịch luôn."),
   (("app/h2-deal.webp", [0.041, 0.9293, 0.9179, 0.0561]), None, "mg", "Khách, căn đã điền sẵn; gõ hoa hồng."),
   (("app/h2-done.webp", None), None, "mg", "Căn tự chuyển sang Đã cho thuê.")],
  ("D", {m[:2] for m in D_C3})),
]
R2_DAY4 = ("day", "4 tháng 11")
R_C3 = R2_CTX + [R2_EVE, R2_DAY4, R2_SOON]
E_STAGES = [
 ("Nhận đề xuất & So sánh", [
   "Ember thông báo ngay khi có căn mới phù hợp với nhu cầu của bạn từ các môi giới khác nhau. Trong ví dụ này, bạn nhận được 5 căn từ 4 môi giới.",
   "Dễ dàng so sánh giá thuê và mức độ phù hợp với từng tiêu chí, xem thông tin chi tiết và lưu lại những căn bạn quan tâm."],
  R_TRY[:3] + [(("r-home.webp", None), None, "kh", "Xem kỹ căn, chọn căn ưng.")],
  ("E", {R_REQ[:2], ("day", "3 tháng 11")})),
 ("Đặt lịch & Nhắc hẹn", [
   "Chọn những khung giờ thuận tiện để gửi yêu cầu đặt lịch xem nhà. Số điện thoại của bạn chỉ được chia sẻ khi môi giới xác nhận lịch hẹn trong quy trình tìm nhà qua Ember.",
   "Khi môi giới xác nhận lịch xem, Ember gửi thông báo ngay trên Telegram.",
   "Vào 20 giờ tối hôm trước, Ember nhắc lịch hẹn kèm 7 câu hỏi hữu ích dành cho chủ nhà. Trước giờ xem 30 phút, Ember gửi thêm 4 lưu ý và thông tin để bạn dễ dàng liên hệ với môi giới."],
  [(("r-sched.webp", [0.041, 0.9293, 0.9179, 0.0561]), None, "kh", "Chọn giờ rảnh, gửi một chạm."),
   (R2_CTX, "*", "kh", "Môi giới xác nhận, Ember báo ngay."),
   (R2_CTX + [R2_EVE], "*", "kh", "20:00 tối hôm trước: nhắc giờ, kèm câu nên hỏi."),
   (R_C3, "Xem lịch", "kh", "30 phút trước giờ xem: 4 điều nên nhớ."),
   (("r-booked.webp", None), None, "kh", "Lịch đã đặt; tới nơi gọi môi giới một chạm.")],
  ("E", {R_REQ[:2], R_NEW[:2], ("day", "3 tháng 11")})),
 ("Đánh giá & Hoàn tất tìm kiếm", [
   "Sau mỗi buổi xem nhà, bạn có thể nhanh chóng đánh giá từng căn và lưu lại cảm nhận của mình.",
   "Đánh giá trải nghiệm làm việc với môi giới. Điểm đánh giá công khai được tổng hợp ẩn danh theo chính sách của TrueNest.",
   "Chiều cùng ngày, Ember hỏi thăm tiến độ tìm nhà. Khi bạn thông báo đã thuê được nhà, Ember sẽ tự động dừng gửi đề xuất mới."],
  TRY_KH2[3:],
  ("E", {m[:2] for m in R_C3})),
]


H_JS = """
[].forEach.call(document.querySelectorAll('[data-wall]'),function(w){var ps=[].slice.call(w.children),N=ps.length,k=0,
   reduce=matchMedia('(prefers-reduced-motion:reduce)').matches,vis=true,hover=false;
 var base=ps.map(function(p){return +p.dataset.slot});
 function place(){ps.forEach(function(p,i){var d=((base[i]-k)%N+N)%N;if(d>N/2)d-=N;p.dataset.slot=Math.max(-3,Math.min(3,d))})}
 new IntersectionObserver(function(es){vis=es[0].isIntersecting}).observe(w);
 w.addEventListener('mouseenter',function(){hover=true});w.addEventListener('mouseleave',function(){hover=false});
 // bản thử (?hero=dung): máy vừa vào giữa thì màn trong máy dựng lại thành 4 dải hạ xuống, nhẹ và ngắn (~0,7 giây)
 var hm=(location.search.match(/[?&]hero=(\\w+)/)||[])[1]||'off';(window.tnHs=window.tnHs||[]).push(function(m){hm=m});window.tnHero=function(m){tnHs.forEach(function(f){f(m)})};
 // kiểu «bật ra»: thẻ chính của màn nổi khỏi máy về phía người xem rồi hạ lại, trước khi máy trượt đi
 function popOut(){var ph=w.querySelector('.phone[data-slot="0"]'),sc=ph&&ph.querySelector('.scr'),im=sc&&sc.querySelector('img');if(!im||!ph.dataset.pop)return;
   [].forEach.call(w.querySelectorAll('.hpo'),function(x){x.remove()});var v=ph.dataset.pop.split(' ').map(Number),f=sc.clientWidth/780,
     x0=v[0]*f,y0=v[1]*f,ww=(v[2]-v[0])*f,hh=(v[3]-v[1])*f,d=document.createElement('i');d.className='hpo';
   d.style.cssText='left:'+(sc.offsetLeft+x0)+'px;top:'+(sc.offsetTop+im.offsetTop+y0)+'px;width:'+ww+'px;height:'+hh+'px;background-image:url('+im.getAttribute('src')+');background-size:'+sc.clientWidth+'px auto;background-position:'+(-x0)+'px '+(-y0)+'px';
   ph.appendChild(d);setTimeout(function(){d.classList.add('up')},350);setTimeout(function(){d.classList.remove('up')},2300);setTimeout(function(){d.remove()},3000)}
 // «dựng màn» (Khanh 13/12): máy vào giữa thì ảnh mờ dần, rồi từng thẻ của màn (dải tách sẵn từ ảnh thật) nhô lên lần lượt;
 // xong thì ảnh hiện lại tức thì (cùng điểm ảnh, không nháy) và bỏ các dải sau 2 khung hình
 var bt=[];function rebuild(){if(hm==='bat'&&!reduce)return popOut();if(hm!=='dung'||reduce)return;var ph=w.querySelector('.phone[data-slot="0"]'),sc=ph&&ph.querySelector('.scr'),im=sc&&sc.querySelector('img');if(!im||!ph.dataset.bands)return;
   bt.forEach(clearTimeout);bt=[];[].forEach.call(w.querySelectorAll('.hb'),function(x){x.remove()});[].forEach.call(w.querySelectorAll('.scr img'),function(x){x.style.opacity='';x.style.transition=''});
   var W=im.clientWidth,H=im.clientHeight,f=Math.max(W/780,H/1688),ox=(W-780*f)/2,top=im.offsetTop,src=im.getAttribute('src'),n=0;
   im.style.transition='opacity .28s ease';im.style.opacity=0;
   ph.dataset.bands.split(' ').forEach(function(b){var v=b.split('-').map(Number),y0=Math.max(0,v[0]-4)*f,y1=Math.min(1688,v[1]+4)*f;if(y0>=H)return;y1=Math.min(y1,H);
     var d=document.createElement('i');d.className='hb';
     d.style.cssText='top:'+(top+y0)+'px;height:'+(y1-y0)+'px;background-image:url('+src+');background-size:'+(780*f)+'px auto;background-position:'+ox+'px '+(-y0)+'px;animation-delay:'+(380+n*85)+'ms';
     sc.appendChild(d);n++});
   bt.push(setTimeout(function(){im.style.transition='none';im.style.opacity='';requestAnimationFrame(function(){requestAnimationFrame(function(){[].forEach.call(sc.querySelectorAll('.hb'),function(x){x.remove()});im.style.transition=''})})},380+(n-1)*85+600))}
 if(!reduce)setInterval(function(){if(vis&&!hover&&!document.hidden){k=(k+1)%N;place();rebuild()}},3200);
});
(function(){var els=document.querySelectorAll('section:not(.hh) .wrap>*');if(!('IntersectionObserver' in window))return;
 var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{rootMargin:'0px 0px -8% 0px'});
 els.forEach(function(el){if(el.getBoundingClientRect().top>innerHeight){el.classList.add('rv');io.observe(el)}});
})();
// ảnh sẵn sàng = đã tải và đã giải mã (decode), kèm ảnh cuộn của màn dài; lỗi thì vẫn cho đi tiếp
function tnReady(im){if(im._rd)return im._rd;var ps=[];im.loading='eager';
  ps.push(im.decode?im.decode():new Promise(function(r){if(im.complete)r();else{im.onload=im.onerror=r}}));
  if(im.dataset.scroll){var x=new Image();x.src=im.dataset.scroll;ps.push(x.decode?x.decode():Promise.resolve())}
  return im._rd=Promise.all(ps.map(function(p){return p.catch(function(){})}))}
// phần đã ra khỏi màn hình: dừng vòng nhấn, chấm «đang gõ», video giới thiệu bot (không vẽ lại ngầm); quay lại thì chạy tiếp
(function(){if(!('IntersectionObserver' in window))return;
 var io=new IntersectionObserver(function(es){es.forEach(function(e){var el=e.target,on=e.isIntersecting;el.classList.toggle('off',!on);
   [].forEach.call(el.querySelectorAll('video'),function(v){if(!on){if(!v.paused){v._was=1;v.pause()}}else if(v._was){v._was=0;var pr=v.play();if(pr&&pr.catch)pr.catch(function(){})}})})},{rootMargin:'120px 0px'});
 [].forEach.call(document.querySelectorAll('[data-try],[data-wall],section'),function(el){io.observe(el)});})();
// ba giai đoạn bấm thử: đổi thanh giai đoạn thì dừng máy đang chạy, mở máy của giai đoạn mới từ bước 1
[].forEach.call(document.querySelectorAll('[data-stages]'),function(S){var sec=S.closest('section'),tabs=[].slice.call(S.querySelectorAll('.stabs button')),
   ps=[].slice.call(S.querySelectorAll('.stp')),ls=[].slice.call(sec.querySelectorAll('.hd [data-s]')),cur=0;
 function go(i,sc){if(i===cur)return;var a=ps[cur].querySelector('[data-try]');if(a&&a._stop)a._stop();S.style.setProperty('--sd',(i>cur?24:-24)+'px');sec.style.setProperty('--sd',(i>cur?24:-24)+'px');cur=i;
   tabs.forEach(function(b,k){b.setAttribute('aria-selected',k===i?'true':'false');b.classList.toggle('dn',k<i)});
   [].forEach.call(S.querySelectorAll('.stabs .ln'),function(l,k){l.classList.toggle('dn',k<i)});
   ps.forEach(function(p){p.hidden=+p.dataset.s!==i});ps[i].classList.remove('end');ls.forEach(function(l){l.hidden=+l.dataset.s!==i});ps.concat(ls).forEach(function(el){el.classList.remove('sin')});void S.offsetWidth;ps[i].classList.add('sin');ls.forEach(function(l){if(!l.hidden)l.classList.add('sin')});
   if(sc){var r=S.getBoundingClientRect();if(r.top<0||r.top>innerHeight*.4)S.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}
   var t=ps[i].querySelector('[data-try]');if(t&&t._play)setTimeout(function(){if(cur===i)t._play(false)},sc?350:0)}
 tabs.forEach(function(b,k){b.onclick=function(){go(k)}});
 [].forEach.call(S.querySelectorAll('[data-go-s]'),function(b){b.onclick=function(e){e.stopPropagation();go(+b.dataset.goS,1)}});
});
[].forEach.call(document.querySelectorAll('[data-try]'),function(t){
 var zw=t.querySelector('.zw'),sc=t.querySelector('.sc'),dev=t.querySelector('.dev'),rip=t.querySelector('.rip'),
     shots=zw.querySelectorAll(':scope>[data-i]:not(.hot)'),hots=t.querySelectorAll('.hot'),caps=t.querySelectorAll('.cap'),dots=t.querySelectorAll('.dots i'),
     n=t.querySelector('[data-n]'),go=t.querySelector('[data-go]'),ab=t.querySelector('[data-auto]'),rs=t.querySelector('[data-reset]'),N=caps.length,cur=0,auto=false,tok=0,busy=false,started=false,
     reduce=matchMedia('(prefers-reduced-motion:reduce)').matches,
     Q=parseFloat(getComputedStyle(t).getPropertyValue('--k'))/2||1;  // số px trong máy viết theo khổ vẽ gấp 2
 var pop=document.createElement('div');pop.className='pop scope-light';pop.setAttribute('aria-hidden','true');dev.appendChild(pop);
 pop.addEventListener('click',function(e){if(pop._wh||e.target.closest('[data-next],.tap,.pim')){A(false);tap()}});
 // nút gợi ý nằm DƯỚI máy, cùng hàng «Tự chạy | Từ đầu» (đặc tả 14/12 C.4): không còn viên chữ đè lên ô Message và tin cuối
 go.addEventListener('click',function(){A(false);tap()});
 // nút phụ: ▶ Tự chạy ↔ ⏸ Tạm dừng (bạn 14/12)
 // bản tiếng Anh (16/12): L() của en.py; đổi ngôn ngữ thì vẽ lại nút theo trạng thái
 var L=window.TNL||function(v){return v};document.addEventListener('tn-lang',function(){A(auto)});
 function A(v){auto=v;t.classList.toggle('auto',v);ab.querySelector('use').setAttribute('href',v?'#i-pause':'#i-play');var T=v?L('Tạm dừng','Pause'):L('Tự chạy','Autoplay');ab.querySelector('span').textContent=T;ab.title=T;ab.setAttribute('aria-pressed',v?'true':'false')}
 function wait(ms,k){return new Promise(function(r){setTimeout(function(){r(k===tok)},reduce?0:ms)})}
 function unlift(keep){pop._wh=0;if(!keep)t.classList.remove('dim');if(pop.classList.contains('on'))pop.classList.add('dn');pop.classList.remove('on');pop.style.transform='none';
   // khối nổi hạ xong thì hiện tin thật đúng chỗ và tắt khối nổi gần như cùng khung (không lúc nào thấy hai bản chồng nhau)
   var gs=(pop._src||[]).map(function(e){return e.closest('.ghost')}).filter(Boolean),sl=pop._slots||[];pop._src=null;pop._slots=null;setTimeout(function(){sl.forEach(function(c){c.remove()});gs.forEach(function(g){g.classList.remove('ghost')})},reduce?0:550)}
 function flip(box,fn){if(reduce){fn();return}var kids=[].slice.call(box.children),y=new Map();
   kids.forEach(function(e){if(e.offsetParent)y.set(e,e.offsetTop)});fn();var mv=[];
   // đọc hết vị trí mới rồi mới ghi transform: đọc/ghi xen kẽ bắt trình duyệt tính lại kiểu từng tin một (giật)
   var nd=[],D=0;y.forEach(function(v,e){if(!e.parentNode||!e.offsetParent)return;var d=v-e.offsetTop;D=Math.max(D,Math.abs(d));if(Math.abs(d)>=.5)nd.push([e,d])});
   nd.forEach(function(x){var e=x[0];e.style.transition='none';e.style.transform='translateY('+x[1]+'px)';mv.push(e)});
   if(!mv.length)return;void box.offsetWidth;var du=Math.round(Math.min(900,Math.max(420,300+D*1.2)));
   mv.forEach(function(e){e.style.transition='transform '+du+'ms cubic-bezier(.45,.05,.25,1)';e.style.transform=''});
   setTimeout(function(){mv.forEach(function(e){if(!e.style.transform)e.style.transition=''})},du+50)}
 function loc(e){var x=0,y=0;while(e&&e!==dev){x+=e.offsetLeft;y+=e.offsetTop;e=e.offsetParent}return{x:x,y:y}}
 // nhấc tin ra khỏi máy: chép vào lớp nổi đặt trùng chỗ cũ (cùng góc nghiêng), rồi đẩy về phía người xem và phóng to
 // nhấc tin ra khỏi máy: lớp nổi nằm trong khung máy (cùng mặt phẳng nghiêng), đặt trùng chỗ cũ rồi đẩy lên phía người xem
 function lift(els,extra,maxS,geo,air){if(reduce)return;
   if(!geo){var l=1e9,r=-1e9,tp=1e9;
     els.forEach(function(e){var o=loc(e);e._w=parseFloat(getComputedStyle(e).width)||e.offsetWidth;l=Math.min(l,o.x);r=Math.max(r,o.x+e._w);tp=Math.min(tp,o.y)});geo={x:l,y:tp,w:r-l};}
   if(air)geo.air=1;
   pop.classList.remove('dn');pop.innerHTML='';pop._src=geo.raw?null:els.slice();
   els.forEach(function(e){var c=geo.raw?e:e.cloneNode(true);c.classList.remove('nw','in','ghost');c.removeAttribute('tabindex');c.style.transform='';c.style.transition='';if(!geo.raw&&e._w&&els.length>1)c.style.width=e._w+'px';pop.appendChild(c)});
   if(extra)pop.insertAdjacentHTML('beforeend',extra);
   pop.style.transition='none';pop.style.transform='none';pop.style.width=geo.w+'px';pop.style.left=geo.x+'px';pop.style.top=geo.y+'px';
   var h=pop.offsetHeight,DW=dev.offsetWidth,DH=dev.offsetHeight;void pop.offsetWidth;pop.style.transition='';
   var S=Math.min(maxS,DW*(geo.fw||.9)/geo.w,DH*.8/h),cy=geo.y+h/2,lo=h*S/2+32*Q,hi=DH-h*S/2-44*Q,
       c2=lo>hi?DH/2:Math.max(lo,Math.min(hi,cy)),tx=DW/2-(geo.x+geo.w/2),ty=c2-cy;
   var fin='translate3d('+tx+'px,'+ty+'px,'+(110*Q)+'px) scale('+S+')';t.classList.add('dim');
   if(geo.air){pop.style.transition='none';pop.style.transform='scale(.97)';void pop.offsetWidth;pop.style.transition='';}
   pop.classList.add('on');pop.style.transform=fin;}
 // nhấc phần tử khỏi màn mini app. data-parts (Khanh 13/12): chỉ nhấc TỪNG NÚT (không kèm nền thẻ), mỗi nút một mảnh ảnh bo góc có bóng riêng;
 // chỗ gốc của từng nút được che bằng màu nền (data-cover) trong lúc nổi để không thấy hai bản. Không có data-parts: nhấc riêng ô chạm.
 function liftImg(h,maxS){if(reduce)return;var img=zw.querySelector(':scope>img[data-i="'+cur+'"]'),src=img.getAttribute('src'),
     zW=zw.offsetWidth,zH=zw.offsetHeight,o=loc(h),el=document.createElement('div'),bx=h.offsetLeft,by=h.offsetTop,
     parts=(h.dataset.parts||'').split(';').filter(Boolean).map(function(q){var v=q.split(' ').map(Number);return{x:v[0]*zW,y:v[1]*zH,w:(v[2]-v[0])*zW,h:(v[3]-v[1])*zH,r:v[4]*zW}});
   if(!parts.length){var p=12*Q;parts=[{x:bx-p,y:by-p,w:h.offsetWidth+2*p,h:h.offsetHeight+2*p,r:24*Q}]}
   var x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;parts.forEach(function(q){x0=Math.min(x0,q.x);y0=Math.min(y0,q.y);x1=Math.max(x1,q.x+q.w);y1=Math.max(y1,q.y+q.h)});
   var cx=bx+h.offsetWidth/2,cy=by+h.offsetHeight/2,hit=null;
   el.className='pim'+(h.dataset.parts?' parts':'');el.style.width=(x1-x0)+'px';el.style.height=(y1-y0)+'px';
   el.innerHTML=parts.map(function(q){if(!hit&&cx>=q.x&&cx<=q.x+q.w&&cy>=q.y&&cy<=q.y+q.h)hit=q;
     return '<div class="pp" style="left:'+(q.x-x0)+'px;top:'+(q.y-y0)+'px;width:'+q.w+'px;height:'+q.h+'px;border-radius:'+q.r+'px"><img alt="" src="'+src+'" style="width:'+zW+'px;height:'+zH+'px;left:'+(-q.x)+'px;top:'+(-q.y)+'px;object-fit:fill"></div>'}).join('')
     +(h.dataset.parts&&hit?'<i class="pring" style="left:'+(hit.x-x0)+'px;top:'+(hit.y-y0)+'px;width:'+hit.w+'px;height:'+hit.h+'px;border-radius:'+hit.r+'px"></i>':'');
   lift([el],null,parts.length?Math.min(maxS,1.12):maxS,{raw:1,w:x1-x0,x:o.x-bx+x0,y:o.y-by+y0,fw:(x1-x0)>zW*.8?.98:0});
   var cvc=h.dataset.cover;if(cvc){pop._slots=parts.map(function(q){var c=document.createElement('i');c.className='pslot '+cvc;
     var g=Math.max(3,zW*.006);c.style.cssText='left:'+(q.x-g)+'px;top:'+(q.y-g)+'px;width:'+(q.w+2*g)+'px;height:'+(q.h+2*g)+'px;border-radius:'+(q.r+g)+'px';h.parentNode.insertBefore(c,h);return c})}}
 // màn dài (trang căn): phần trên thanh nút cuộn xuống phần chi tiết như người xem tự vuốt, thanh nút ghim đáy đứng yên
 function scrollShot(img,k){if(reduce)return Promise.resolve(true);var v=document.createElement('div'),im=document.createElement('img');
   var f=zw.offsetHeight/(+img.dataset.bh);  // cùng tỉ lệ dọc với ảnh màn (ảnh màn kéo vừa khung, object-fit:fill)
   v.className='scv';v.style.height=(img.dataset.sbar*f)+'px';im.src=img.dataset.scroll;im.alt='';im.style.height=(img.dataset.lh*f)+'px';v.appendChild(im);zw.appendChild(v);
   return wait(300,k).then(function(ok){if(!ok)return false;im.style.transform='translateY('+(-img.dataset.sy*f)+'px)';return wait(1900,k)})}
 // màn mini app dựng dần: cắt ảnh theo từng khối (data-bands), mỗi khối từ trên cao hạ xuống đúng chỗ
 async function build(img,k){var bl=(img.dataset.blocks||'').split(';').filter(Boolean);if(reduce||!bl.length)return true;
   var o=loc(zw),W=zw.offsetWidth,H=zw.offsetHeight,fx=W/(+img.dataset.bw||780),fy=H/(+img.dataset.bh||1641),src=img.getAttribute('src'),made=[],at=0;
   img.classList.add('bld');
   // nền card hạ xuống trước, rồi từng phần tử trong card hạ lên trên nó
   bl.forEach(function(b,j){var v=b.trim().split(/ +/),c=v[0]==='c',x0=v[1]*fx,y0=v[2]*fy,x1=v[3]*fx,y1=v[4]*fy,
       r=(v[5]||'0').split('/').map(function(n){return n*fx+'px'}).join(' '),d=document.createElement('div');
     d.className='sl '+(c?'cd':'el');
     d.style.cssText='left:'+(o.x+x0)+'px;top:'+(o.y+y0)+'px;width:'+(x1-x0)+'px;height:'+(y1-y0)+'px;border-radius:'+r+';animation-delay:'+at+'ms'+
       (c?'':';background-image:url('+src+');background-size:'+W+'px '+H+'px;background-position:'+(-x0)+'px '+(-y0)+'px');
     at+=c?140:55;dev.appendChild(d);made.push(d);});
   var ok=await wait(at+620,k);img.style.transition='none';img.classList.remove('bld');void img.offsetWidth;
   requestAnimationFrame(function(){requestAnimationFrame(function(){made.forEach(function(d){d.remove()});img.style.transition=''})});return ok;}
 // khối nổi cuối: tin ngắn thì nhấc cùng bàn phím; tin dài (thẻ căn, báo đặt lịch) để lại; hàng 3 nút thì chỉ nhấc hàng đó
 function tgGroup(tg){if(!tg)return[];var kb=tg.closest('.kb'),pm=kb&&kb.previousElementSibling,kr=tg.closest('.kr'),
     grp=[kb?(kr.children.length<3?kb:kr):tg.closest('.tm')];
   if(pm&&grp[0]===kb&&pm.offsetHeight<sc.offsetHeight*.25)grp.unshift(pm);return grp}
 async function play(i){var k=++tok,s=zw.querySelector(':scope>[data-i="'+i+'"]');busy=true;unlift();
   if(s.classList.contains('tgw')){var nw=[].slice.call(s.querySelectorAll('.nw'));nw.forEach(function(x){x.classList.remove('in','ghost');x.style.transform='';x.style.transition=''});
     [].forEach.call(s.querySelectorAll('.was'),function(x){x.classList.remove('out');x.style.display=''});
     var box=s.querySelector('.tgs');[].forEach.call(box.querySelectorAll('.typing'),function(x){x.remove()});
     // tìm khối cần chạm trước, để tin chứa nó không bật ra hai lần
     var tg=s.matches('[data-next]')?null:s.querySelector('[data-next]'),tm0=s.matches('[data-next]')?[].slice.call(s.querySelectorAll('.tgs>.tm')).pop():(tg&&(tg.closest('.kb')||tg.closest('.tm')));
     var lifted=0;for(var q=0;q<nw.length;q++){var m=nw[q],g=[m],ty=null;
       if(m.classList.contains('tday')){if(!await wait(300,k))return;flip(box,function(){m.classList.add('in')});if(!await wait(500,k))return;continue}
       var ed=m.classList.contains('ed'),wv=[];
       if(ed){var pv=m.previousElementSibling;while(pv&&pv.classList.contains('was')){wv.unshift(pv);pv=pv.previousElementSibling}
         if(!await wait(700,k))return;wv.forEach(function(x){x.classList.add('out')});if(!await wait(400,k))return;}
       else if(m.classList.contains('bot')){ty=document.createElement('div');ty.className='tm typing';ty.innerHTML='<i></i><i></i><i></i>';
         flip(box,function(){box.insertBefore(ty,m)});if(!await wait(q?800:650,k)){ty.remove();return}}
       else if(!await wait(450,k))return;
       if(ty){ty.style.transition='opacity .18s';ty.style.opacity=0;if(!await wait(180,k)){ty.remove();return}}
       var qt=m.classList.contains('qt'),nx=nw[q+1]&&nw[q+1].classList.contains('kb')?nw[q+1]:null;
       // gỡ «đang gõ» và chừa chỗ cho tin mới trong cùng một lượt, tin cũ trượt lên chứ không nhảy
       flip(box,function(){if(ty)ty.remove();wv.forEach(function(x){x.style.display='none'});if(!reduce&&!qt)m.classList.add('ghost');m.classList.add('in');
         if(nx){if(!reduce)nx.classList.add('ghost');nx.classList.add('in')}});ty=null;
       if(nx){g.push(nx);q++}
       if(!await wait(reduce?450:40,k))return;
       // tin mới tới thì bật ra, đọc xong tự vào lại màn hình
       // tin chứa nút cần chạm: nếu khối cuối không gồm tin này (thẻ căn dài) thì vẫn cho tin bật ra một lượt trước
       if(qt&&!await wait(1000,k))return;
       if(qt||reduce)continue;
       // tin bật ra MỘT lần, cùng các nút của nó; tin có nút cần chạm thì ở nguyên trên cao chờ chạm
       var whole=s.matches('[data-next]'),hasT=whole?q===nw.length-1:!!(tg&&g.some(function(x){return x.contains(tg)}));
       lift(g,null,1.1,null,1);if(hasT&&whole)pop._wh=1;
       if(hasT){lifted=1;break}
       if(!await wait(2100,k))return;unlift(1);if(!await wait(690,k))return;}
     if(!lifted&&!reduce){if(!await wait(350,k))return;
       if(s.matches('[data-next]')){lift([tm0],null,1.08,null,1);pop._wh=1}
       else if(tg){var grp=tgGroup(tg);lift(grp,null,tg.closest('.kb')?1.15:1.1,null,1);}}
   } else {if(!await build(s,k))return;if(!await wait(250,k))return;if(s.dataset.scroll&&!await scrollShot(s,k))return;var h=t.querySelector('.hot[data-i="'+i+'"]');if(h)liftImg(h,1.25)}
   busy=false;go.disabled=i===N-1;if(i===N-1){unlift();var sp=t.closest('.stp');if(sp)sp.classList.add('end')}
   if(i===N-1&&auto)A(false);
   if(auto){if(!await wait(2400,k))return;if(auto&&cur<N-1)tap()}}
 function show0(i){var nx0=zw.querySelector(':scope>[data-i="'+i+'"]'),sp0=t.closest('.stp');if(sp0&&i<N-1)sp0.classList.remove('end');
   if(nx0.tagName==='IMG'&&!nx0._ok){var k0=++tok;tnReady(nx0).then(function(){nx0._ok=1;if(k0===tok)show0(i)});return}
   cur=i;go.disabled=true;[].forEach.call(zw.querySelectorAll('.scv'),function(x){x.remove()});var nx=zw.querySelector(':scope>[data-i="'+i+'"]'),pv=zw.querySelector(':scope>.on');
   if(pv&&pv!==nx&&pv.classList.contains('tgw')&&nx.classList.contains('tgw')&&pv.dataset.h===nx.dataset.h){pv.classList.add('cut');nx.classList.add('cut');requestAnimationFrame(function(){requestAnimationFrame(function(){pv.classList.remove('cut');nx.classList.remove('cut')})})}if(!reduce&&nx.tagName==='IMG'&&nx.dataset.blocks)nx.classList.add('bld');t.classList.toggle('app',zw.querySelector(':scope>[data-i="'+i+'"]').tagName==='IMG');shots.forEach(function(s){s.classList.toggle('on',+s.dataset.i===i)});
   // cùng một bot: chuyển CHÍNH video đang chạy sang màn mới (đổi chỗ hai thẻ video), không mở trình phát mới mỗi bước = hết khung giật
   var va=pv&&pv!==nx&&pv.querySelector('video.tgv'),vb=nx.querySelector('video.tgv'),vt=0;
   if(va&&vb&&va!==vb&&va.src&&va.dataset.src===vb.dataset.src){var ph=document.createComment('');va.replaceWith(ph);vb.replaceWith(va);ph.replaceWith(vb);vt=-1}
   else if(va&&va.src)vt=va.currentTime;[].forEach.call(zw.querySelectorAll('video.tgv'),function(v){if(v.closest('[data-i]')!==nx){v.pause()}else if(!reduce){if(!v.src)v.src=(window.TNV&&TNV[v.dataset.src])||v.dataset.src;if(vt>0){try{v.currentTime=vt}catch(e){}}var pr=v.play();if(pr&&pr.catch)pr.catch(function(){})}});
   hots.forEach(function(h){h.hidden=+h.dataset.i!==i});caps.forEach(function(c){c.hidden=+c.dataset.i!==i});
   dots.forEach(function(d,k){d.classList.toggle('on',k===i)});n.textContent=(i+1)+'/'+N;rs.hidden=i===0;
   // dựng màn mới trong khung này, chạy tin ở khung sau: không dồn đổi màn + đo vị trí tin vào cùng một khung (giật lúc chuyển bước)
   busy=true;var k1=++tok,pd=hold;hold=0;if(reduce)play(i);else requestAnimationFrame(function(){setTimeout(function(){if(k1===tok)play(i)},pd)});
   var nn=zw.querySelector(':scope>[data-i="'+(i+1)+'"]');if(nn&&nn.tagName==='IMG')tnReady(nn).then(function(){nn._ok=1});}
 // đổi góc nhìn (bạn 14/12): màu quầng sáng theo người đang dùng; đổi vai thì máy lật ngang, nhãn nổi ~1 giây
 var role=caps[0].dataset.r,ftok=0,TOV={web:'Chuyển sang màn hình của khách Ivan…',mg:'Quay lại màn hình của bạn (môi giới)…',kh:'Chuyển sang màn hình người thuê…'},TOE={web:'Switching to Ivan’s screen…',mg:'Back to your screen (broker)…',kh:'Switching to the renter’s screen…'};
 var fn=document.createElement('p');fn.className='fnote';fn.setAttribute('aria-hidden','true');t.appendChild(fn);
 function setRole(r){role=r;t.classList.toggle('r-kh',r!=='mg');t.classList.toggle('r-mg',r==='mg');t.classList.toggle('web',r==='web')}
 var hold=0;
 // lật chậm + mượt (bạn 14/12 «hơi nhanh, bị giật»): chờ ảnh màn mới sẵn rồi mới lật; quầng sáng đổi màu tức thì lúc máy nằm nghiêng hẳn
 // (không chuyển dần: vẽ lại bóng mờ của khung máy cỡ gấp 3 mỗi khung hình = giật); dựng nội dung màn mới sau khi lật xong
 function show(i){var r=caps[i].dataset.r,kf=++ftok;if(r===role||reduce||!started){fn.classList.remove('on');t.classList.remove('fl');dev.style.removeProperty('--fy');dev.style.transition='';setRole(r);show0(i);return}
   var tl=t.classList.contains('tilt'),a=tl?108:90,b=tl?-72:-90,nx=zw.querySelector(':scope>[data-i="'+i+'"]');go.disabled=true;
   Promise.resolve(nx&&nx.tagName==='IMG'?tnReady(nx).then(function(){nx._ok=1}):0).then(function(){if(kf!==ftok)return;
   fn.textContent=window.TNL?TNL(TOV[r],TOE[r]):TOV[r];fn.style.background=r==='mg'?'var(--primary)':'var(--role-kh)';
   var tp=t.querySelector('.trypos').getBoundingClientRect();fn.style.top=(tp.top+tp.height/2-t.getBoundingClientRect().top)+'px';t.classList.add('fl');fn.classList.add('on');
   dev.style.transition='transform .55s cubic-bezier(.55,0,.75,.2)';dev.style.setProperty('--fy',a+'deg');
   setTimeout(function(){if(kf!==ftok)return;setRole(r);hold=700;show0(i);dev.style.transition='none';dev.style.setProperty('--fy',b+'deg');
     requestAnimationFrame(function(){requestAnimationFrame(function(){if(kf!==ftok)return;dev.style.transition='transform .7s cubic-bezier(.2,.75,.3,1)';dev.style.setProperty('--fy','0deg')})});
     setTimeout(function(){if(kf===ftok){dev.style.transition='';dev.style.removeProperty('--fy')}},800);
     setTimeout(function(){if(kf===ftok){fn.classList.remove('on');t.classList.remove('fl')}},1100)},560)})}
 function ripple(el){var e=el||sc,a=loc(sc),b=loc(e);
   rip.style.left=(b.x-a.x+e.offsetWidth/2)+'px';rip.style.top=(b.y-a.y+e.offsetHeight/2)+'px';rip.classList.remove('go');void rip.offsetWidth;rip.classList.add('go');}
 function tap(el){if(cur>=N-1)return;go.disabled=true;var s=zw.querySelector(':scope>[data-i="'+cur+'"]'),k=++tok,d=0;
   if(pop.classList.contains('on')){var pt=pop.querySelector('[data-next],.tap,.pim');if(pt){pt.classList.add('prs')}d=180}
   else ripple(el||t.querySelector('.hot[data-i="'+cur+'"]')||(s.matches('[data-next]')?null:s.querySelector('[data-next]')));
   setTimeout(function(){if(k!==tok)return;unlift();setTimeout(function(){if(k===tok)show(cur+1)},reduce?0:700)},reduce?0:d);}
 hots.forEach(function(h){h.addEventListener('click',function(){A(false);tap(h)})});
 t.querySelectorAll('.zw [data-next]').forEach(function(c0){c0.addEventListener('click',function(e){e.stopPropagation();A(false);tap(c0.matches('.tgw')?null:c0)});
   c0.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();A(false);tap(c0)}})});
 rs.onclick=function(){A(false);show(0)};
 ab.onclick=function(){if(auto){A(false);return}A(true);if(cur===N-1)show(0);else if(!busy)tap();};
 if(!reduce)t.classList.add('tilt');
 // máy bấm thử nằm trong phần trưng bày tính năng (data-emb): phần trưng bày gọi _play khi mở tab, _stop khi rời tab; _st cho biết đang ở bước nào
 t._st=function(){return{cur:cur,N:N,busy:busy}};
 t._play=function(a){started=true;A(a!==false);show(0)};t._stop=function(){A(false);tok++;unlift();busy=false};
 if(t.hasAttribute('data-emb'))return;
 // chỉ chạy khi đã thấy (gần) trọn máy, để người xem thấy từ tin đầu tiên
 new IntersectionObserver(function(es){var e=es[0],need=Math.min(.92,innerHeight/Math.max(1,e.boundingClientRect.height)*.92);if(!started&&e.intersectionRatio>=need-.001){started=true;show(0)}},{threshold:[0,.2,.4,.5,.6,.7,.8,.85,.9,.92,1]}).observe(dev);
});
"""

# ---- Khối 4 «Bộ công cụ chuyên sâu» (bạn 14/12): 3 tab, mỗi tab 1 mockup gọn + 3 thẻ; không lặp phần bấm thử (Khối 2) ----
TOOLS = [  # chữ rút gọn 2–3 dòng (bạn 14/12; tab 1 đúng chữ bạn đưa, tab 2–3 rút theo cùng tinh thần)
 ("Đăng tin & quản lý", "kho",
  [("t-blue", "dup", "Tách tin & Dò trùng tự động",
    "Tự động tách tin nhiều loại phòng từ Zalo/WhatsApp/Telegram, lọc trùng căn/ảnh và điền sẵn điều khoản mặc định của bạn."),
   ("t-orange", "photo", "Gắn sẵn tên & SĐT lên ảnh",
    "Tải ảnh về đăng Facebook/Zalo có sẵn dải thương hiệu cá nhân, không lo mất bản quyền tin."),
   ("t-purple", "globe", "Soạn sẵn bài đăng 5 ngôn ngữ",
    "Chép bài chuẩn format chỉ trong 2 chạm; sửa tiếng Việt là các bản Anh, Hàn, Trung, Nga tự dịch lại.")]),
 ("Danh mục & Trang cá nhân", "nguon",
  [("t-green", "home", "Trang Môi giới cá nhân",
    "Một link riêng mang tên bạn, gom căn nổi bật theo nhóm để gắn lên bio Zalo, Facebook hay danh thiếp."),
   ("t-teal", "group", "Tìm căn liên môi giới",
    "Đăng nhu cầu khách vào nhóm đồng nghiệp để nhận đề xuất, số điện thoại khách vẫn được giấu kín."),
   ("t-blue", "at", "Gửi nhanh bằng <code>@bot</code>",
    "Gõ <code>@bot</code> kèm từ khóa trong bất kỳ chat Telegram nào để chèn thẻ căn có ảnh và nút xem chi tiết.")]),
 ("Thống kê & Thị trường", "song",
  [("t-green", "repeat", "Giữ giỏ hàng luôn «sống»",
    "Nhắc làm mới tin cũ, hỏi còn trống hay đã thuê chỉ 1 chạm — không dẫn khách đi xem căn đã chốt."),
   ("t-orange", "sun", "Bản tin sáng – trưa – tối & Checklist 21h",
    "Gom việc tồn trong ngày, lọc căn thiếu thông tin, nhắc lịch xem nhà đúng giờ."),
   ("t-purple", "chart", "Bản tin thị trường quét AI mỗi đêm",
    "Xu hướng tìm kiếm, mặt bằng giá thực tế theo khu vực và lượt xem từng căn của bạn.")]),
]


TOOL_CAP = {  # một dòng chú thích dưới mỗi màn (bạn 14/12: bỏ danh sách 3 tính năng)
 "kho": "Ảnh có sẵn tên và SĐT của bạn; bài đăng soạn sẵn 5 ngôn ngữ; mọi căn gom một chỗ, đổi trạng thái 1 chạm, khách luôn thấy đúng căn còn trống.",
 "nguon": "Trang Môi giới cá nhân mang tên bạn: một link gom các căn nổi bật để gắn lên bio Zalo, Facebook.",
 "song": "Việc nên làm cho từng căn cập nhật mỗi sáng, kèm giá chào và mức khách chịu trả theo khu; biết căn nào được xem nhiều, khách đến từ kênh nào.",
}


def _tool_mock(k):
    if k == "kho":  # thẻ căn tách từ một tin nhiều loại phòng + ảnh có dải tên + chọn ngôn ngữ bài đăng
        return ('<div class="tmk tm-kho" aria-hidden="true">'
                '<p class="tmh tmh1"><svg class="ic"><use href="#i-photo"/></svg>Cá nhân hóa hình ảnh tin đăng với thương hiệu riêng</p>'
                '<figure class="tph"><img src="../shared/img/app/namebar-kem.webp" alt="" loading="lazy" decoding="async"></figure>'
                '<div class="tli"><div><b>Căn hộ 3PN · Sông Hàn Residence</b><small>An Hải, Sơn Trà · 112 m² · Cọc 2 tháng</small></div>'
                '<p class="num">28<small> tr/tháng</small></p></div>'
                '<p class="tmh tmh2"><svg class="ic"><use href="#i-globe"/></svg>Tạo bài đăng chuyên nghiệp bằng 5 ngôn ngữ</p>'
                '<div class="tlang"><small>Bài đăng</small><span class="on" data-en-a=\'{"class":""}\'>VI</span><span class="" data-en-a=\'{"class":"on"}\'>EN</span><span>KR</span><span>CN</span><span>RU</span></div>'
                '<div class="tpv"><p class="tpvh"><span>Xem trước · Facebook</span><i>Sao chép bài đăng</i></p>'
                '<p>🏡 CHO THUÊ 3PN SÔNG HÀN RESIDENCE – SƠN TRÀ</p><p>💰 Giá: 28 triệu/tháng · cọc 2 tháng</p>'
                '<p>📐 112 m² · 3PN 2WC · An Hải</p><p>📞 Hải Yến · 0905 ••• 286</p></div>'
                '<p class="tmh tmh2 tmh3"><svg class="ic"><use href="#i-list"/></svg>Quản lý danh mục cho thuê chuyên nghiệp</p>'
                '<div class="mvt tkc"><span class="on">Tất cả<small>22</small></span><span>Còn trống<small>14</small></span><span>Sắp trống<small>3</small></span><span>Đã thuê<small>5</small></span></div>'
                + "".join('<div class="tkl %s"><figure><img src="../shared/img/%s" alt="" loading="lazy" decoding="async"><i></i></figure>'
                          '<div><b>%s</b><p class="mvsl">%s</p><small>%s</small><p class="tka">%s</p></div>'
                          '<p class="tkp"><strong class="num">%s</strong><small>%s</small><small class="tks">%s</small></p></div>'
                          % (c, f, t, "".join('<span class="mvsx"><svg class="ic"><use href="#i-%s"/></svg>%s</span>' % x for x in zip(("bed", "bath", "area"), sp)),
                             st_, "".join('<span class="mvsx"><svg class="ic"><use href="#i-%s"/></svg>%s</span>' % x for x in am), pr, age, stt)
                          for c, f, t, sp, st_, am, pr, age, stt in [
                              ("s-open", "photo2.webp", "Sông Hàn Residence", ("3PN", "2WC", "112 m²"), "Trần Hưng Đạo, An Hải", (("pool", "Hồ bơi"), ("gym", "Gym"), ("lift", "Thang máy")), "28tr", "1 ngày", "Trống ngay"),
                              ("s-soon", "app/sh-1.webp", "Sea Breeze Tower", ("2PN", "2WC", "78 m²"), "Võ Nguyên Giáp, An Hải", (("pool", "Hồ bơi"), ("lift", "Thang máy")), "16,5tr", "2 ngày", "Trống 20/12"),
]) + '</div>')
    if k == "nguon":  # Trang Môi giới cá nhân /m/ theo đúng bố cục thật (broker_page.py), khung cuộn được (bạn 14/12)
        ic = lambda n: '<svg class="ic"><use href="#i-%s"/></svg>' % n
        heart = '<span class="mvhe">' + ic("bmark") + '</span>'  # nút lưu là bookmark (Khanh 12/12 thay tim, share._BM_PATH)
        sp = lambda bd, ba, m2: ('<span class="mvsx">' + ic("bed") + bd + '</span><span class="mvsx">' + ic("bath") + ba
                                 + '</span><span class="mvsx">' + ic("area") + m2 + ' m²</span>')
        grid = [("photo1.webp", "", "Còn trống", "2PN · An Thượng", "Mỹ An", "15", ("2PN", "2WC", "78"), "Xác nhận hôm nay"),
                ("app/sh-1.webp", "so", "Sắp trống", "2PN · Sea Breeze", "Mân Thái", "18", ("2PN", "2WC", "86"), "Xác nhận hôm qua"),
                ("photo3.webp", "", "Còn trống", "Biệt thự hồ bơi 4PN", "Hoà Hải", "65", ("4PN", "5WC", "320"), "Xác nhận 2 ngày trước"),
                ("photo1.webp#r", "", "Còn trống", "1PN · Lotus Garden", "Phước Mỹ", "9", ("1PN", "1WC", "52"), "Xác nhận 3 ngày trước")]
        cards = "".join('<div class="mvgc"><figure><img src="../shared/img/%s" alt="" loading="lazy" decoding="async"%s>'
                        '<span class="mvst %s">%s</span>%s</figure><div><b>%s</b><p class="mvsl">%s</p><small>%s</small>'
                        '<p class="mvfr">%s%s</p><strong class="num">%s<small> triệu/tháng</small></strong></div></div>'
                        % (f.split("#")[0], ' style="object-position:100% 50%;transform:scaleX(-1)"' if f.endswith("#r") else "",
                           c, st, heart, E(t), sp(*spec), E(a), ic("tick"), E(fr), pr)
                        for f, c, st, t, a, pr, spec, fr in grid)
        return ('<div class="tmk tm-nguon" aria-hidden="true"><p class="tmh tmh1"><svg class="ic"><use href="#i-home"/></svg>Trang cá nhân mang thương hiệu của bạn</p><div class="mvf"><div class="mvs">'
                '<div class="mvc"><img src="../shared/img/photo3.webp" alt="" decoding="async"><span class="mvlg">' + ic("globe") + 'VI ›</span></div>'
                '<div class="mvp"><div class="mva">N</div>'
                '<p class="mvn"><b>Nguyễn Hải Yến</b><i>' + ic("tick") + '</i><span>' + ic("chat") + 'Liên hệ</span></p>'
                '<p class="mvm">22 căn · 4 khu vực · 9 căn đã cho thuê</p>'
                '<p class="mvo">' + ic("brief") + 'Môi giới · Đà Nẵng</p>'
                '<div class="mvtb"><span class="on">Danh sách</span><span>Bản đồ</span></div>'
                '<p class="mvh">Căn nổi bật<small>3</small></p>'
                '<div class="mvft"><figure><img src="../shared/img/photo2.webp" alt="" loading="lazy" decoding="async"><span class="mvst">Còn trống</span>' + heart + '</figure>'
                '<div class="mvfb"><div><b>Căn hộ 3PN</b><small>An Hải</small></div><p><em>VND</em><strong class="num">28</strong><small> triệu / tháng</small></p></div>'
                '<p class="mvsp"><span class="mvsl">' + sp("3PN", "2WC", "112") + '</span><span class="mvfr">' + ic("tick") + 'Xác nhận 2 ngày trước</span></p></div><div class="mvd"><i class="on"></i><i></i><i></i></div>'
                '<div class="mvsb"><span>' + ic("search") + 'Tìm theo tên, khu vực…</span><span>' + ic("sliders") + '</span><span class="on">' + ic("grid") + '</span></div>'
                '<div class="mvt"><span class="on">Tất cả<small>22</small></span><span>Sơn Trà<small>8</small></span><span>Ngũ Hành Sơn<small>7</small></span><span>Hải Châu<small>4</small></span></div>'
                '<div class="mvgr">' + cards + '</div>'
                '<p class="mvnf">Chưa ưng căn nào?<span>Nhắn ' + ic("bot") + 'Ember</span></p></div>'
                '<p class="mvx">Powered by <img src="../shared/logo.svg" alt=""><b>TrueNest</b></p>'
                '</div><div class="mvg"><span>Vuốt để xem toàn trang ↓</span></div></div>'
                '<script>(function(f){var s=f.querySelector(".mvs");s.addEventListener("scroll",function(){'
                'if(s.scrollTop>4)f.classList.add("sc");f.classList.toggle("end",s.scrollTop+s.clientHeight>=s.scrollHeight-2)},{passive:true})'
                '})(document.currentScript.previousElementSibling)</script></div>')
    # Tin thị trường (bạn 14/12): việc nên làm + giá theo khu (số từ màn Thị trường thật) + hiệu quả căn
    return ('<div class="tmk tm-song" aria-hidden="true">'
            '<p class="tmh tmh1"><svg class="ic"><use href="#i-check"/></svg>Đề xuất công việc và cải thiện hiệu quả tin đăng hằng tuần</p>'
            '<div class="tdo"><p class="tdoh"><b>5 việc nên làm tuần này cho 3 căn của bạn.</b><small>Cập nhật 07:00 sáng nay · chỉ bạn thấy</small></p>'
            '<div class="tdoi"><span class="num">1</span><div><b>Xem lại giá căn 2PN · Sơn Trà (22 tr)</b>'
            '<p>Chỉ 28,8% khách tìm 2 phòng ngủ ở Sơn Trà có ngân sách từ 22 tr; 62,0% tin cùng loại tuần này chào bằng hoặc thấp hơn.</p>'
            '<p class="tdom"><small>52 khách có ngân sách, 90 ngày qua</small><i>Sửa giá ›</i></p></div></div></div>'
            '<div class="tmkt"><p class="tmh tmh2"><svg class="ic"><use href="#i-chart"/></svg>Phân tích mặt bằng giá thuê theo khu vực<small class="tmr">Sơn Trà · 2PN</small></p>'
            '<div class="tq"><div><small><i class="d1"></i>Giá chào</small><b class="num">20 tr</b></div>'
            '<div><small><i class="d2"></i>Khách chịu trả</small><b class="num">16 tr</b></div></div>'
            '<div class="trg"><i class="bar"></i><i class="p2" style="left:30%"></i><i class="p1" style="left:50%"></i>'
            '<span style="left:0">10</span><span style="left:25%">15</span><span style="left:50%">20</span><span style="left:75%">25</span><span style="left:100%">30</span></div>'
            '<p class="tft"><span>Khách đủ ngân sách nếu đặt giá</span> <span>18 tr: <b>40 %</b> · 16 tr: <b>71 %</b></span></p></div>'
            '<div class="tmkt"><p class="tmh tmh2"><svg class="ic"><use href="#i-eye"/></svg>Theo dõi hiệu quả từng tin đăng<small class="tmr">3PN Sông Hàn<span class="tmo"> · 30 ngày</span></small></p>'
            '<div class="tef"><span><small>Đã gửi</small><b class="num">5</b></span><span><small>Lượt xem</small><b class="num">13</b></span>'
            '<span><small>Liên hệ</small><b class="num">4</b></span><span><small>Lịch xem</small><b class="num">2</b></span></div>'
            '<p class="tkh2">Từng khách<small>2 / 5 khách đã mở link</small></p>'
            + "".join('<div class="tcl"><span class="tav" style="--a:var(--acc-%s)">%s</span><div><b>%s</b><small>%s</small></div><i class="%s">%s</i></div>'
                      % x for x in [("blue", "T", "Anh Tuấn", "Gửi 12/12 · xem 9 lần · Zalo", "ok", "Đã liên hệ"),
                                    ("purple", "K", "Ms. Kim", "Gửi 13/12 · xem 4 lần · Facebook", "", "Chưa liên hệ")]) + '</div>'
            '<div class="tmkt"><p class="tmh tmh2"><svg class="ic"><use href="#i-trend"/></svg>Nắm bắt những căn được khách hàng quan tâm nhất<small class="tmr tmo">30 ngày</small></p>'
            + "".join('<div class="tmv"><span class="num">%d</span><img src="../shared/img/%s" alt="" loading="lazy" decoding="async"><div><b>%s</b><small>%s</small></div><p><strong class="num">%s</strong><small>lượt xem</small></p></div>'
                      % (n, f, t, sub, v) for n, f, t, sub, v in [(1, "photo1.webp", "1PN · Lotus Garden", "Chưa ai liên hệ", "84"),
                                                                 (2, "app/sh-1.webp", "3PN · Sea Breeze Tower", "3 liên hệ · 1 lịch xem", "52")]) + '</div>'
            '</div>')


def h_tools(sid, tools=None, mock=None, eyebrow="Bộ công cụ chuyên nghiệp",
            h2="Không chỉ quản lý. TrueNest giúp bạn phát triển công việc kinh doanh.",
            lead="Từ xây dựng thương hiệu cá nhân, quản lý danh mục cho thuê đến phân tích thị trường và theo dõi hiệu quả tin đăng — tất cả trong một ứng dụng."):
    tools, mock = tools or TOOLS, mock or _tool_mock
    tabs, panes = [], []
    for i, (name, k, cards) in enumerate(tools):
        on = i == 0
        tabs.append('<button type="button" role="tab" id="tt-%s" aria-controls="tp-%s" aria-selected="%s" tabindex="%d">%s</button>'
                    % (k, k, "true" if on else "false", 0 if on else -1, E(name)))
        panes.append('<div class="tpane%s" role="tabpanel" id="tp-%s" aria-labelledby="tt-%s"%s>%s</div>'
                     % (" on" if on else "", k, k, "" if on else ' aria-hidden="true" inert', mock(k)))  # bỏ dòng chú thích dưới mỗi tab (bạn 14/12); TOOL_CAP giữ để khôi phục
    js = ("<script>(function(s){var b=[].slice.call(s.querySelectorAll('.tseg [role=tab]')),p=[].slice.call(s.querySelectorAll('.tpane')),g=s.querySelector('.tseg');"
          "function go(i,f){b.forEach(function(x,k){var o=k===i;x.setAttribute('aria-selected',o);x.tabIndex=o?0:-1;p[k].classList.toggle('on',o);"
          "if(o){p[k].removeAttribute('aria-hidden');p[k].removeAttribute('inert')}else{p[k].setAttribute('aria-hidden','true');p[k].setAttribute('inert','')}});"
          "g.style.setProperty('--ti',i);if(f)b[i].focus();var w=s.querySelector('.tshow'),r=w.getBoundingClientRect(),gb=g.getBoundingClientRect().bottom;"
          "if(r.top<gb+12)scrollTo({top:scrollY+r.top-gb-12,behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}"
          "function th(){var h=document.querySelector('header.top');if(h)s.style.setProperty('--toph',h.offsetHeight+'px')}th();addEventListener('resize',th);"
          "b.forEach(function(x,k){x.onclick=function(){go(k)};x.onkeydown=function(e){var d=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;if(d){e.preventDefault();go((k+d+b.length)%b.length,1)}}})"
          "})(document.currentScript.parentElement)</script>")
    return ('<section class="sec tools" id="%s"><div class="wrap"><p class="eyebrow">' + eyebrow + '</p>'
            '<h2 class="h2">' + h2 + '</h2>'
            '<p class="lead">' + lead + '</p>'
            '<div class="tseg" role="tablist" aria-label="Nhóm công cụ"><i class="tind" aria-hidden="true"></i>%s</div>'
            '<div class="tshow"><div class="tstage">%s</div></div></div>%s</section>\n') % (sid, "".join(tabs), "".join(panes), js)


R_TOOLS = [("Nhu cầu & Đề xuất", "rnhu", []), ("So sánh & Đặt lịch", "rxem", []), ("Sau buổi xem", "rsau", [])]


def _ic(n):
    return '<svg class="ic"><use href="#i-%s"/></svg>' % n


def _rrow(img, title, specs, sub, price, right, cls="s-open", extra=""):
    sp = "".join('<span class="mvsx">%s%s</span>' % (_ic(i), x) for i, x in specs)
    return ('<div class="tkl %s"><figure><img src="../shared/img/%s" alt="" loading="lazy" decoding="async"%s><i></i></figure>'
            '<div><b>%s</b><p class="mvsl">%s</p><small>%s</small></div>'
            '<p class="tkp"><strong class="num">%s</strong>%s</p></div>') % (cls, img, extra, title, sp, sub, price, right)


def _rtool_mock(k):
    # màn theo app người thuê thật (webapp/static/v3/pages-r3-*.js, pages-schedule3.js; chữ ở renter/renter_text.py; ảnh shared/img/r-*.webp)
    if k == "rnhu":
        def offer(rank, img, name, specs, sub, price, fit):
            return ('<div class="rof"><figure><img src="../shared/img/%s" alt="" loading="lazy" decoding="async"><span>#%d</span></figure>'
                    '<div class="rofb"><div class="rofh"><b>%s</b><strong class="num">%s</strong></div>'
                    '<p class="rofs">%s%s</p><p class="rofm"><span>%s</span><em>Khớp %s</em></p>'
                    '<p class="rofa"><span>%sBỏ qua</span><span>%sLưu</span></p></div></div>') % (
                img, rank, name, price, _ic("bed"), specs, sub, fit, _ic("x"), _ic("bmark"))
        return ('<div class="tmk tm-r" aria-hidden="true">'
                '<p class="tmh tmh1">' + _ic("chat") + 'Chia sẻ nhu cầu tìm nhà bằng ngôn ngữ của bạn</p>'
                '<p class="rbub">2 bedrooms in Son Tra, under 15 million, I have a cat, moving in mid-January.</p>'
                '<div class="rreq"><div class="rreqh"><p><strong class="num">≤ 15</strong> triệu / tháng</p><i>Đang mở</i></div>'
                '<small>Môi giới đang tìm theo nhu cầu này</small>'
                '<p class="rch"><span>' + _ic("bed") + '2 PN</span><span>' + _ic("pin") + 'Sơn Trà</span><span>' + _ic("cal") + '15/01</span>'
                '<span>' + _ic("heart") + 'Tôi có thú cưng</span></p>'
                '<p class="rreqf"><b>Còn 3 lượt sửa</b> · Còn 7 ngày</p></div>'
                '<p class="tmh tmh2">' + _ic("pin") + 'Chọn vị trí và bán kính khu vực muốn thuê<small class="tmr">Sơn Trà · 2 km</small></p>'
                '<div class="rmap"><i class="rr"></i><i class="rp">' + _ic("pin") + '</i><span>Sông Hàn</span></div>'
                '<p class="tmh tmh2">' + _ic("star") + 'Nhận đề xuất được sắp xếp theo mức độ phù hợp<small class="tmr">4 môi giới · 5 căn</small></p>'
                + offer(1, "photo1.webp", "Căn hộ 2PN An Thượng", "2 PN · 2 WC · 78 m²", "Sơn Trà · Hải Yến", "14 triệu", "5/5")
                + offer(2, "app/sh-1.webp", "Sea Breeze Tower", "2 PN · 2 WC · 86 m²", "Sơn Trà · Minh Quân", "15 triệu", "4/5")
                + '</div>')
    if k == "rxem":
        th = ''.join('<th><img src="../shared/img/%s" alt="" loading="lazy" decoding="async"><span>#%d</span><b>%s</b><small>%s</small></th>'
                     % (i, n + 1, a, b) for n, (i, a, b) in enumerate((("photo1.webp", "Căn hộ 2PN An Thượng", "Hải Yến"),
                                                                        ("app/sh-1.webp", "Sea Breeze Tower", "Minh Quân"))))
        ok = '<svg class="ic"><use href="#i-check"/></svg>'
        rows = (("coin", "Giá/tháng", ("14 triệu", 0), ("15 triệu", 0)), ("check", "Khớp", ("Khớp 5/5", 1), ("Khớp 4/5", 0)),
                ("area", "Diện tích", ("78 m²", 0), ("86 m²", 1)), ("lock", "Cọc", ("1 tháng", 1), ("2 tháng", 0)),
                ("heart", "Thú cưng", ("Cho nuôi", 1), ("Cho nuôi", 1)))
        tb = "".join('<tr><td>%s%s</td>%s</tr>' % (_ic(ic), lab, "".join('<td%s>%s%s</td>' % (' class="best"' if b else "", v, ok if b else "")
                                                                         for v, b in cells)) for ic, lab, *cells in rows)
        band = lambda name, rng, hs, on, tot: ('<div class="rsl"><p><b>%s</b><small>%s</small><i%s>Cả buổi %d/%d</i></p><div>%s</div></div>' % (
            name, rng, ' class="on"' if len(on) == len(hs) else "", len(on), tot, "".join('<span%s>%s</span>' % (' class="on"' if h in on else "", h) for h in hs)))
        return ('<div class="tmk tm-r" aria-hidden="true">'
                '<p class="tmh tmh1">' + _ic("cols") + 'So sánh chi tiết các căn trên cùng một giao diện</p>'
                '<div class="rsum"><div>' + _ic("coin") + '<p><small>Rẻ nhất</small><b class="num">14 triệu</b><small>An Thượng · Hải Yến</small></p></div>'
                '<div>' + _ic("check") + '<p><small>Hợp nhất</small><b>Khớp 5/5</b><small>An Thượng</small></p></div></div>'
                '<table class="rcmp"><thead><tr><th></th>' + th + '</tr></thead><tbody>' + tb + '</tbody></table>'
                '<p class="tmh tmh2">' + _ic("cal") + 'Chủ động chọn khung giờ xem nhà phù hợp với lịch của bạn<small class="tmr">Thứ Bảy, 20/12</small></p>'
                + band("Sáng", "9–11h", ("09:00", "10:00", "11:00"), ("09:00", "10:00", "11:00"), 3)
                + band("Chiều", "13–16h", ("13:00", "14:00", "15:00", "16:00"), ("14:00",), 4)
                + '<p class="tmh tmh2">' + _ic("bell") + 'Nhắc lịch hẹn kèm những câu hỏi hữu ích khi xem nhà<small class="tmr">20:00</small></p>'
                '<div class="tdo"><p class="tdoh"><b>Ngày mai (20/12) bạn có 2 buổi xem:</b>'
                '<small>• 09:00 — Căn hộ 2PN An Thượng · môi giới Hải Yến<br>• 14:00 — Sea Breeze Tower · môi giới Minh Quân</small></p>'
                '<p class="rqh">Vài câu nên hỏi chủ nhà/môi giới ngay tại chỗ<i>Xem cả 7</i></p>'
                '<ol class="rq"><li>Giá thuê đã gồm những gì (phí quản lý, internet, dọn phòng, gửi xe)?</li>'
                '<li>Điện nước tính giá nhà nước (EVN) hay giá dịch vụ? Bao nhiêu một số/khối?</li></ol></div>'
                '</div>')
    tiles = (("heart", "Ưng", "g", True), ("x", "Không ưng", "r", False), ("check", "Có thể chốt", "g", False), ("clock", "Không xem được", "o", False))
    return ('<div class="tmk tm-r" aria-hidden="true">'
            '<p class="tmh tmh1">' + _ic("note") + 'Đánh giá và lưu lại cảm nhận về từng căn</p>'
            '<p class="rdbm">Căn 1 trên 2 · Đã xem 20/12, 09:00 · Hải Yến</p>'
            '<div class="rdbc"><img src="../shared/img/photo1.webp" alt="" loading="lazy" decoding="async"><div><b>Căn hộ 2PN An Thượng</b>'
            '<small>2PN · 78 m²</small><strong class="num">14 triệu</strong></div><i>Còn trống</i></div>'
            '<p class="rdbq">Bạn thấy căn này thế nào?</p>'
            '<div class="rdb">' + "".join('<span class="%s%s"><i>%s</i>%s</span>' % (c, " on" if on else "", _ic(ic), n) for ic, n, c, on in tiles) + '</div>'
            '<p class="rtgh">Điểm cộng</p><p class="rtg"><span class="on">Đúng như ảnh</span><span class="on">Yên tĩnh</span><span>Sáng</span><span>Môi giới nhiệt tình</span></p>'
            '<p class="tmh tmh2">' + _ic("star") + 'Đánh giá trải nghiệm làm việc với môi giới<small class="tmr">gộp ẩn danh</small></p>'
            '<p class="rbq">Hải Yến hỗ trợ buổi xem lúc 09:00 thế nào?</p>'
            '<p class="rtg rsc">' + "".join('<span%s>%d★</span>' % (' class="on"' if n == 5 else "", n) for n in range(1, 6)) + '</p>'
            '<p class="rtg"><span class="on">Đúng giờ</span><span class="on">Căn đúng như mô tả</span><span>Không ép</span></p>'
            '<p class="tmh tmh2">' + _ic("bmark") + 'Lưu lại những căn bạn quan tâm để xem lại khi cần<small class="tmr">Lưu tới 20/12/2027</small></p>'
            '<div class="rkp"><img src="../shared/img/photo1.webp" alt="" loading="lazy" decoding="async"><div><b>Căn hộ 2PN An Thượng</b><small>Sơn Trà</small></div>'
            '<strong class="num">14 triệu</strong></div>'
            '</div>')


def h_demo(sid, eyebrow, h2, groups):
    feats, chips = [], []
    for gname, ids in groups:
        row = []
        for fid in ids:
            f = g_find(fid)
            i = len(feats)
            feats.append(f)
            row.append('<button class="chip" role="tab" aria-selected="%s" data-i="%d"><svg class="ic"><use href="#i-%s"/></svg>%s<span class="pg"></span></button>'
                       % ("true" if i == 0 else "false", i, f["ic"], E(f["k"])))
        # nhóm: nhãn nằm TRÊN các chip của nhóm (Khanh 12/12: nhãn nằm ngang cạnh chip trông như một nút)
        chips.append('<div class="grp">%s<div class="gc">%s</div></div>' % (('<span class="gl">%s</span>' % E(gname)) if gname else "", "".join(row)))
    infos = "".join(ftext(f).replace(TAGS["roll"], "").replace('<div class="ft">', '<div class="ft%s" data-i="%d">' % (" on" if i == 0 else "", i), 1) for i, f in enumerate(feats))
    def one(i, f):
        if f["id"] in CHAINS:  # chuỗi chat ↔ mini app, tự chạy khi mở tab (Khanh 13/12)
            ch = CHAINS[f["id"]]
            hd = ("E", "Ember · Trợ lý thuê nhà TrueNest") if f["id"].startswith("r-") else ("D", "Daisy · Trợ lý ảo TrueNest")
            days = {m[:2] for st in ch if isinstance(st[0], list) for m in st[0] if m[0] == "day"}
            return h_try(ch, {}, hd, days, "Chạm để đọc tiếp", "f-" + f["id"],
                         ' data-i="%d" data-emb%s' % (i, "" if i == 0 else " hidden"))
        return dev(f, extra=' data-i="%d"%s' % (i, "" if i == 0 else " hidden"), sbar=True)
    devs = "".join(one(i, f) for i, f in enumerate(feats))
    return ('<section class="demo" id="%s"><div class="wrap"><div class="hd"><div><p class="eyebrow">%s</p><h2 style="margin-top:6px">%s</h2></div></div>'
            '<div class="box" data-demo data-auto><div class="chips" role="tablist">%s</div><div class="mid">%s</div><div class="info">%s'
            '<p class="cnt mono"><span data-n>1</span> / %d · chạm tên tính năng để đổi màn</p></div></div></div></section>\n') % (
        sid, eyebrow, h2, "".join(chips), devs, infos, len(feats))


# Hai nhánh như landing hiện tại (Khanh 14/12): một tệp, hai trang <div data-page="moi-gioi"> và <div data-page="nguoi-thue">,
# đổi trang theo #moi-gioi / #nguoi-thue; mã neo bắt đầu bằng mg- hoặc kh- tự mở đúng nhánh. Câu chữ theo giọng landing/src/strings.json.
H_SPLIT_CSS = """
html:not([data-show=nguoi-thue]) [data-page=nguoi-thue],html[data-show=nguoi-thue] [data-page=moi-gioi]{display:none}
.pgsw{display:inline-flex;padding:3px;border-radius:99px;box-shadow:inset 0 0 0 1.5px var(--line);user-select:none}
.pgsw a{font-size:13px;font-weight:600;line-height:1;padding:8px 12px;border-radius:99px;color:var(--ink-2);text-decoration:none;white-space:nowrap}
.pgsw a[aria-current]{background:var(--ink);color:var(--bg)}
@media (max-width:767px){.tr{padding:48px 0 8px}.demo{padding:48px 0 8px}.sec{padding:52px 0}
  .info{order:4}.box{gap:12px}.chips .gl{display:none}.chips .grp+.grp{padding-left:8px;margin-left:0}
  .top .wrap{gap:8px}.top .lg{display:none}.pgsw a{padding:8px 10px}.top .btn-sm{padding-left:12px;padding-right:12px}}
.top .sm{display:none}
/* header bớt chật (bạn 16/12): logo không co; liên kết không xuống dòng, chỉ hiện từ 1024px; máy tính giãn khoảng cách */
.top .brand,.top .brand img{flex:none}.top .lnk{white-space:nowrap}
@media (max-width:1023px){.top .lnk{display:none}}
@media (min-width:1024px){.top .wrap{gap:22px}.top .pgsw{margin-left:6px}}
@media (max-width:380px){.top .wrap{gap:8px}.pgsw a{padding:8px 9px;font-size:12.5px}.top .btn-sm{padding-left:11px;padding-right:11px}}
@media (max-width:767px){.top .sp{display:none}.top .pgsw{margin-left:auto}}
@media (max-width:340px){.top .wrap{gap:6px;padding-left:14px;padding-right:14px}.pgsw a{padding:8px 5px;font-size:12px}.top .btn-sm{padding-left:8px;padding-right:8px}}
@media (max-width:400px){.top .btn-sm .bi{display:none}}
.top .lng{flex:none;display:inline-flex;align-items:center;justify-content:center;min-width:34px;min-height:44px;padding:0 6px;margin:0 -4px;border:0;border-radius:8px;background:none;font:600 13px/1 'Be Vietnam Pro',sans-serif;letter-spacing:.05em;color:var(--ink-2);cursor:pointer;user-select:none}
.top .lng:hover{color:var(--ink)}
a.sw .go,a.sub .go{white-space:nowrap}  /* «Meet Ember →» không để mũi tên rơi một mình xuống dòng (bản tiếng Anh 16/12) */
/* nút đổi vai trò phương án B (bạn chọn 16/12): ≤767px (cả điện thoại lớn) chỉ hiện vai trò kia «Người thuê ⇄» dạng chữ, không viền (bạn: 2 pill cạnh nhau không đẹp); từ 768px giữ công tắc 2 nút */
@media (max-width:767px){.top .wrap{gap:8px;padding-left:20px;padding-right:20px}.pgsw{padding:0;box-shadow:none}.pgsw a[aria-current]{display:none}
  .pgsw a{display:inline-flex;align-items:center;gap:5px;min-height:44px;padding:0 4px!important;font-size:13.5px!important;font-weight:600;color:var(--ink-2);border-radius:8px}
  .pgsw a::after{content:"⇄";font-size:14px;line-height:1;color:var(--ink-2)}.pgsw a:active{color:var(--ink)}.top .btn-sm{padding-left:14px;padding-right:14px}}
@media (max-width:340px){.top .wrap{padding-left:16px;padding-right:16px}.top .lng{min-width:30px;padding:0 3px}}  /* 320px có thêm nút EN (16/12) */  /* icon robot trong nút đầu trang chỉ hiện từ 401px (16/12) */
/* 320px: nút đầu trang dài hơn (15/12) */
@media (max-width:767px){.top .lnk{display:none}.top .btn-sm .lg{display:none}.top .sm{display:inline}}
@media (max-width:439px){.top .brand{font-size:0;gap:0}}
.hh h1{text-wrap:balance}
.hh .sw{display:inline-block;margin-top:14px;font-size:15px;color:var(--night-ink-2)}
.hh .sw{text-decoration:none}.hh .sw .go{color:var(--night-signal);font-weight:600}.hh .sw:hover .go{text-decoration:underline;text-underline-offset:3px}
/* «Khám phá Ember» phông mono (bạn 14/12); JetBrains Mono chỉ tự lưu độ đậm 500 nên không dùng 600 (tránh tô đậm giả) */
/* đầu trang + CTA cuối (bạn 15/12): đổi phông hai vế — câu hỏi dùng mono, «Khám phá Ember →» dùng phông chữ thường */
.hh a.sw u,.end2 a.sub u{font-family:'JetBrains Mono',monospace;font-weight:500;font-size:.9em;letter-spacing:-.01em}
.end2 .sub{text-decoration:none}.hh .sw u,.end2 .sub u{text-underline-offset:3px;text-decoration-thickness:1px}.end2 .sub .go{font-weight:600}.end2 .sub:hover .go{text-decoration:underline;text-underline-offset:3px}
.hh .sw:hover{color:var(--night-ink)}
.hh .pend{margin-top:12px;font-size:14px;color:var(--night-ink-2);max-width:620px}
.hh .pend.fine{font-size:12px;line-height:1.5;opacity:.85;max-width:520px;font-style:italic}
.btn .fn{font-size:.7em;line-height:0;vertical-align:.55em;margin-left:1px}
.wall .phone.rk .scr img{object-fit:cover;object-position:top}
.duo{display:grid;gap:14px;align-items:center;padding:22px;border-radius:24px;background:var(--surface);box-shadow:inset 0 0 0 1px var(--line)}
.duo .h2{margin-top:6px}
.duo p{color:var(--ink-2);margin-top:8px;max-width:640px}
.duo .btn{justify-self:start;max-width:100%;white-space:normal;text-align:left}
/* Bảng giá gộp 1 bảng 2 tab (bạn 15/12): hai gói xếp chồng cùng ô lưới để bảng không đổi cao khi đổi tab */
.pbox{max-width:560px}
.pseg{position:relative;display:grid;grid-template-columns:1fr 1fr;padding:4px;margin-bottom:12px;border-radius:999px;background:color-mix(in srgb,var(--ink) 6%,transparent)}
.pseg::before{content:"";position:absolute;top:4px;bottom:4px;left:4px;width:calc(50% - 4px);border-radius:999px;background:var(--surface);box-shadow:0 1px 3px color-mix(in srgb,var(--ink) 14%,transparent);transform:translateX(calc(var(--pi,0)*100%));transition:transform .25s cubic-bezier(.2,.8,.2,1)}
.pseg button{position:relative;border:0;background:none;padding:10px 8px;border-radius:999px;font:600 15px/1.2 'Be Vietnam Pro',sans-serif;color:var(--ink-3);cursor:pointer;user-select:none}
.pseg button[aria-selected="true"]{color:var(--ink)}
.pseg button:focus-visible{outline:2px solid var(--primary);outline-offset:2px}
.pbox .plans{display:grid;grid-template-columns:1fr}
.pbox .plan{grid-area:1/1;visibility:hidden;opacity:0;transition:opacity .2s}
.pbox .plan.on{visibility:visible;opacity:1}
@media (prefers-reduced-motion:reduce){.pseg::before,.pbox .plan{transition:none}}
.plan .pr small{font-size:.45em;font-weight:500;color:var(--ink-3)}
.priv{display:grid;gap:12px;margin-top:18px}
.priv div{padding:18px;border-radius:20px;background:var(--surface);box-shadow:inset 0 0 0 1px var(--line)}
.priv h3{font-size:17px}
.priv p{color:var(--ink-2);margin-top:6px}
.faq .all{display:inline-block;margin-top:14px;font-size:15px}
@media (min-width:744px){.duo{grid-template-columns:1fr auto;padding:32px}.priv{grid-template-columns:1fr 1fr}}
"""

H_ROUTE_JS = """
// hai nhánh (giống landing hiện tại): #moi-gioi, #nguoi-thue; mã neo mg-… / kh-… mở đúng nhánh rồi cuộn tới
(function(){var d=document.documentElement;function show(){var h=location.hash.slice(1),
   p=(h==='nguoi-thue'||h.indexOf('kh-')===0)?'nguoi-thue':((h==='moi-gioi'||!h||h.indexOf('mg-')===0)?'moi-gioi':null);if(!p)return;
   if(d.getAttribute('data-show')!==p){d.setAttribute('data-show',p);if(h==='nguoi-thue'||h==='moi-gioi')scrollTo(0,0);
     var t=h.indexOf('-')>0&&h!=='nguoi-thue'&&h!=='moi-gioi'&&document.getElementById(h);if(t)t.scrollIntoView()}}
 addEventListener('hashchange',show);show()})();
"""


# link bot: trang thật đọc tên bot từ máy chủ (như landing hiện tại); bản mẫu dùng hai bot thử
D_BOT = "https://t.me/truenest_assistant_stagingbot"
E_BOT = "https://t.me/truenest_sale_stagingbot"


# nút đổi ngôn ngữ (bản tiếng Anh 16/12, en.py): ghi ngôn ngữ kia
LNG = '<button type="button" class="lng" data-lang-toggle aria-label="Switch to English">EN</button>'


def h_top(pg):
    mg = pg == "mg"
    # điện thoại < 768px: chỉ logo + công tắc + «Dùng thử» (đặc tả C.6)
    sw = ('<nav class="pgsw" aria-label="Chọn trang"><a href="#moi-gioi"%s>Môi giới</a><a href="#nguoi-thue"%s>Người thuê</a></nav>'
          % (' aria-current="page"' if mg else "", "" if mg else ' aria-current="page"'))
    links = ('<a class="lnk" href="#mg-thu">Cách hoạt động</a><a class="lnk" href="#mg-tinh-nang">Tính năng</a><a class="lnk" href="#mg-goi">Gói dịch vụ</a>'
             if mg else '<a class="lnk" href="#kh-thu">Cách hoạt động</a><a class="lnk" href="#kh-tinh-nang">Tính năng</a><a class="lnk" href="#kh-rieng-tu">Quyền riêng tư</a>')
    btn = ('<a class="btn btn-p btn-sm" href="%s"><span class="lg">Chat với Daisy</span><span class="sm">Chat với Daisy</span></a>' % D_BOT if mg
           else '<a class="btn btn-p btn-sm" href="%s"><span class="lg">Nhận thông báo ra mắt</span><span class="sm">Nhận thông báo</span></a>' % E_BOT)
    return ('<header class="top"><div class="wrap"><a class="brand" href="#%s"><img src="../shared/logo.svg" alt="">TrueNest</a>'
            '<span class="sp"></span>%s%s%s%s</div></header>\n') % ("moi-gioi" if mg else "nguoi-thue", links, LNG, sw, btn)


def h_foot(pg):
    return ('<footer class="foot"><div class="wrap">'
            '<a class="brand" href="#%s"><img src="../shared/logo.svg" alt="">TrueNest</a>'
            '<p>Nền tảng cho thuê nhà tại Đà Nẵng · 2026</p>'
            '<p><a href="#moi-gioi">TrueNest &amp; Daisy dành cho môi giới</a> · <a href="#nguoi-thue">Ember dành cho người thuê</a></p>'
            '<p><a href="#">Câu hỏi thường gặp</a> · <a href="#">Điều khoản sử dụng</a> · <a href="#">Chính sách bảo mật</a> · '
            '<a href="mailto:hotro@truenest.vn">hotro@truenest.vn</a></p>'
            '<p class="note"><i>Giao diện ứng dụng sử dụng dữ liệu minh họa. Nội dung hội thoại được trích từ tương tác thực tế với Daisy và Ember.</i></p>'
            '</div></footer>\n') % ("moi-gioi" if pg == "mg" else "nguoi-thue")


def h_steps(items):
    return '<ol class="steps">' + "".join('<li><i>%d</i>%s</li>' % (i + 1, s) for i, s in enumerate(items)) + '</ol>'


def h_trysec(sid, eyebrow, h2, t, steps, dev):
    return ('<section class="tr" id="%s"><div class="wrap"><div class="hd"><p class="eyebrow">%s</p>'
            '<h2 style="margin-top:6px">%s</h2><p class="t">%s</p>%s</div>%s</div></section>\n') % (sid, eyebrow, h2, t, h_steps(steps), dev)


def h_stages(sid, eyebrow, h2, t, stages, pre, blocks=None, nexts=None):
    heads = {"D": ("D", "Daisy · Trợ lý ảo TrueNest"), "E": ("E", "Ember · Trợ lý thuê nhà TrueNest")}
    tabs, lists, panes = [], [], []
    for i, (name, items, steps, (hd, seen)) in enumerate(stages):
        sel = "true" if i == 0 else "false"
        tabs.append('<button type="button" role="tab" aria-selected="%s" data-s="%d" aria-label="Giai đoạn %d: %s" title="%s"><i>%d</i><span>%s</span></button>'
                    % (sel, i, i + 1, E(name), E(name), i + 1, E(name)))
        lists.append('<p class="stl" data-s="%d"%s>Giai đoạn %d · %s</p>' % (i, "" if i == 0 else " hidden", i + 1, E(name))
                     + h_steps(items).replace('<ol class="steps">', '<ol class="steps" data-s="%d"%s>' % (i, "" if i == 0 else " hidden"), 1))
        tr = h_try(steps, blocks if blocks is not None else {}, heads[hd], seen, "Chạm để đọc tiếp", "%s%d" % (pre, i + 1),
                   "" if i == 0 else " data-emb")
        lead = (nexts or {}).get(i)
        if i + 1 < len(stages):
            nx = ('<button type="button" class="stnext" data-go-s="%d"><small>Tiếp theo · Giai đoạn %d: %s</small>'
                  '<span>%s<svg class="ic"><use href="#i-arrow"/></svg></span></button>') % (
                i + 1, i + 2, E(stages[i + 1][0]), E(lead) if lead else "Sang Giai đoạn %d" % (i + 2))
        else:
            nx = ('<button type="button" class="stnext" data-go-s="0"><small>Bạn đã xem hết %d giai đoạn</small>'
                  '<span>Xem lại từ đầu<svg class="ic"><use href="#i-redo"/></svg></span></button>') % len(stages)
        tr = tr.replace('<i class="dimv"></i>', nx + '<i class="dimv"></i>', 1)  # nút sang giai đoạn nằm TRONG màn hình máy (bạn 14/12)
        panes.append('<div class="stp" data-s="%d"%s>%s</div>' % (i, "" if i == 0 else " hidden", tr))
    return ('<section class="tr" id="%s"><div class="wrap"><div class="hd"><p class="eyebrow">%s</p>'
            '<h2 style="margin-top:6px">%s</h2>%s%s</div>'
            '<div class="stg" data-stages><div class="stabs" role="tablist" aria-label="Giai đoạn">%s</div>%s</div></div></section>\n') % (
        sid, eyebrow, h2, ('<p class="t">%s</p>' % t) if t else "", "".join(lists), '<b class="ln" aria-hidden="true"></b>'.join(tabs), "".join(panes))


def h_faq(items, more=None):  # chưa có trang FAQ riêng (bạn 15/12): không hiện link «Xem tất cả»
    return ('<section class="sec faq" style="padding-top:0"><div class="wrap" style="max-width:760px">'
            '<h2 class="h2" style="margin-bottom:12px">%s</h2>%s%s</div></section>\n') % (
        items[0], "".join('<details%s><summary>%s</summary><p>%s</p></details>' % (" open" if i == 0 else "", q, a)
                          for i, (q, a) in enumerate(items[1:])), ('<a class="all" href="#">%s →</a>' % more) if more else "")


def h_end(sid, h, p, btn, href, sub, sub_href, icon=True):
    ic = '<svg class="ic"><use href="#i-send"/></svg>' if icon else ""
    return ('<section class="sec end2" id="%s"><div class="wrap"><h2>%s</h2><p>%s</p>'
            '<div class="ctas"><a class="btn btn-w" href="%s">%s%s</a><a class="sub" href="%s">%s</a></div></div></section>\n') % (
        sid, h, p, href, ic, btn, sub_href, sub)


def build_h():
    bot = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="8" width="16" height="12" rx="3"/><path d="M12 8V5M9 13v1M15 13v1M2 13v3M22 13v3"/><circle cx="12" cy="3.5" r="1.5"/></svg>'
    wall = ("dash.webp", "g-match.webp", "h-detail.webp", "mpage.webp", "market-data.webp", "hub.webp", "post.webp")
    slots = (-2, -1, 0, 1, 2, 3, -3)
    # vùng thẻ bật ra khỏi máy ở kiểu hero «Bật ra» (px trên ảnh 780×1688): ô số liệu, căn hợp khách, giá, căn nổi bật, giá chào, việc hôm nay, ảnh bài đăng
    popr = {"dash.webp": "31 515 377 806", "g-match.webp": "39 603 754 754", "h-detail.webp": "26 689 754 832", "mpage.webp": "31 793 754 1417",
            "market-data.webp": "26 559 754 936", "hub.webp": "26 247 754 559", "post.webp": "39 273 741 520"}
    # dải thẻ của từng màn cho kiểu «Dựng màn» (px dọc trên ảnh 780×1688, tách tự động theo hàng nền trống)
    bands = {"dash.webp": "26-61 127-180 233-273 285-396 400-819 836-1204 1248-1284 1300-1588 1612-1688",
             "g-match.webp": "25-67 126-189 196-332 346-452 517-557 593-1076 1117-1161 1172-1688",
             "h-detail.webp": "26-61 122-678 697-759 785-827 846-1316 1340-1485 1504-1553 1567-1670",
             "mpage.webp": "0-356 372-452 458-488 505-544 580-756 788-1457 1472-1568 1575-1688",
             "market-data.webp": "12-110 128-228 240-268 273-351 364-477 500-540 548-977 1003-1076 1087-1485 1511-1688",
             "hub.webp": "83-157 172-217 249-572 628-668 694-806 814-926 986-1024 1052-1688",
             "post.webp": "26-67 126-190 201-231 256-708 732-1244 1260-1552 1567-1674"}
    ph = "".join('<div class="phone bare" data-slot="%d" data-pop="%s" data-bands="%s"><div class="scr">%s<img src="../shared/img/app/%s" alt=""></div></div>' % (sl, popr[x], bands[x], SBAR, x)
                 for x, sl in zip(wall, slots))
    rwall = ("r-home.webp", "r-offers.webp", "r-compare.webp", "r-list.webp", "r-sched.webp", "r-debrief.webp", "r-me.webp")
    rph = "".join('<div class="phone bare rk" data-slot="%d"><div class="scr">%s<img src="../shared/img/%s" alt="" loading="lazy" decoding="async"></div></div>' % (sl, SBAR, x)
                  for x, sl in zip(rwall, slots))
    bi = bot.replace('<svg ', '<svg class="bi" ', 1)

    # ---------- nhánh môi giới (câu chữ theo đặc tả 14/12, mục D.1) ----------
    m = h_top("mg") + '<main>'
    m += ('<section class="hh"><div class="wrap"><p class="eyebrow">Nền tảng cho thuê nhà tại Đà Nẵng</p>'
          '<h1>Bạn tập trung chốt khách.<br><span class="c">Vận hành để Daisy lo.</span></h1>'
          '<p class="lead">TrueNest là ứng dụng quản lý dành riêng cho môi giới cho thuê bất động sản, tích hợp trợ lý AI Daisy trên Telegram. '
          'Từ tạo tin đăng, quản lý khách hàng, kết nối nhu cầu đến theo dõi giao dịch — tất cả trong một hệ thống.</p>'
          '<div class="ctas"><a class="btn btn-p" href="' + D_BOT + '"><span>Chat với Daisy</span></a>'
          '<a class="btn btn-g" href="#mg-thu">Trải nghiệm thử</a></div>'
          '<p class="pend fine">Hiện đang thử nghiệm tại Đà Nẵng, dành cho môi giới được mời tham gia.</p>'
          '<a class="sw" href="#nguoi-thue"><u>Bạn đang tìm thuê nhà?</u> <span class="go">Khám phá ' + bi + 'Ember →</span></a>'
          '<div class="cnt"><div><svg class="ic"><use href="#i-globe"/></svg><b class="num">5</b><span>ngôn ngữ gửi khách</span></div>'
          '<div><svg class="ic"><use href="#i-bolt"/></svg><b class="num">≤ 2</b><span>chạm tới việc chính</span></div>'
          '<div><svg class="ic"><use href="#i-gift"/></svg><b class="num">0 đ</b><span>gói Miễn phí</span></div></div>'
          '<div class="wall" aria-hidden="true" data-wall>' + ph + '</div>'
          '</div></section>\n')
    # A04 (nội dung duyệt 15/12): khối riêng ngay sau Hero, dùng lại thẻ .priv có sẵn, không dòng dẫn
    m += ('<section class="sec" id="mg-gioi-thieu"><div class="wrap">'
          '<h2 class="h2" style="max-width:760px">Một ứng dụng quản lý. Một trợ lý AI đồng hành.</h2>'
          '<div class="priv"><div><h3>TrueNest — Ứng dụng quản lý của bạn.</h3>'
          '<p>Quản lý danh mục cho thuê, hồ sơ khách hàng, lịch xem nhà, giao dịch và theo dõi hiệu quả kinh doanh trên một ứng dụng duy nhất.</p></div>'
          '<div><h3>Daisy — Trợ lý AI của riêng bạn.</h3>'
          '<p>Chỉ cần nhắn tin hoặc chuyển tiếp thông tin trên Telegram, Daisy giúp bạn tạo tin đăng, cập nhật dữ liệu, tìm căn phù hợp cho khách hàng và chủ động nhắc nhở những công việc cần thực hiện.</p></div></div>'
          '</div></section>\n')
    m += h_stages("mg-thu", "Trải nghiệm tương tác · Giao diện ứng dụng thực tế", "Từ một tin nhắn đến lúc chốt cọc.",
                  "",
                  D_STAGES, "mg", BLOCKS, {0: "Xem Daisy giúp bạn quản lý lịch xem như thế nào", 1: "Xem Daisy theo khách từ lúc xem nhà tới chốt cọc"})
    m += "<!-- gen:why-mg --><!-- /gen:why-mg -->\n"
    # Khối 4 (bạn 14/12): bộ công cụ chuyên sâu thay khối «Tính năng · Daisy» (h_demo giữ lại, bật lại bằng dòng dưới)
    # m += h_demo("mg-tinh-nang", "Tính năng · Daisy", "Mỗi đầu việc quen thuộc, một công cụ vừa tay.", H_GROUPS)
    m += h_tools("mg-tinh-nang")
    m += "<!-- gen:all-mg --><!-- /gen:all-mg -->\n"
    # thẻ «Ember · Sắp ra mắt» trước Bảng giá đã bỏ (bạn 15/12): đã có nút «Người thuê» ở đầu trang và link «Khám phá Ember →» ở CTA cuối
    m += H_PLANS
    m += h_faq(["Câu hỏi thường gặp",
                ("Nếu Daisy đọc sai thông tin tin đăng thì sao?", "Daisy sẽ tóm tắt thông tin để bạn kiểm tra và hỏi tối đa 2 câu về những thông tin còn thiếu. Bạn có thể chỉnh sửa thông tin trực tiếp bằng tin nhắn."),
                ("Khách hàng do tôi tự tìm có bị tính phí không?", "Không. TrueNest chỉ thu phí dịch vụ đối với giao dịch thành công trong vòng 90 ngày với khách hàng do TrueNest giới thiệu, bằng 25% hoa hồng thực nhận."),
                ("Tôi có thể gửi thông tin căn cho khách hàng như thế nào?", "Chọn tối đa 5 căn, Daisy sẽ tạo trang giới thiệu bằng ngôn ngữ của khách hàng, kèm thông tin liên hệ của bạn. Đường dẫn có hiệu lực trong 30 ngày."),
                ("Ai có thể sử dụng TrueNest?", "TrueNest hiện đang được triển khai thử nghiệm tại Đà Nẵng, dành cho môi giới cho thuê được mời tham gia."),
                ("Tôi có thể sử dụng TrueNest trên máy tính hoặc iPad không?", "Có. Giao diện TrueNest tự động điều chỉnh theo kích thước màn hình, giúp bạn xem, nhập và quản lý thông tin thuận tiện hơn trên điện thoại, iPad và máy tính."),
                # A10.7 Câu hỏi bổ sung: nối tiếp cùng danh sách, cùng kiểu
                ("TrueNest và Daisy khác nhau như thế nào?", "TrueNest là ứng dụng quản lý công việc dành cho môi giới cho thuê bất động sản. Daisy là trợ lý AI trên Telegram, giúp bạn xử lý thông tin, cập nhật dữ liệu và quản lý công việc trên TrueNest."),
                ("Tôi có cần cài đặt thêm ứng dụng không?", "Không. Bạn có thể sử dụng TrueNest và tương tác với Daisy ngay trên Telegram."),
                ("Tôi có thể sử dụng TrueNest miễn phí trong bao lâu?", "Gói Miễn phí không giới hạn thời gian sử dụng. Bạn có thể nâng cấp lên Premium bất cứ lúc nào khi cần thêm các công cụ chuyên sâu."),
                ("Gói Premium có tự động gia hạn không?", "Không. Gói Premium có mức giá 299.000 đ cho 30 ngày sử dụng, được thanh toán trước và không tự động gia hạn."),
                ("TrueNest hỗ trợ những ngôn ngữ nào?", "TrueNest hỗ trợ giới thiệu căn bằng 5 ngôn ngữ: tiếng Việt, Anh, Nga, Trung và Hàn, giúp bạn thuận tiện hơn khi tư vấn khách hàng quốc tế.")])
    m += h_end("mg-tham-gia", "Quản lý chuyên nghiệp hơn. Kinh doanh hiệu quả hơn.",
               "Trải nghiệm ứng dụng quản lý TrueNest cùng trợ lý AI Daisy. Bắt đầu miễn phí ngay hôm nay.",
               "Chat với Daisy", D_BOT, "<u>Bạn đang tìm thuê nhà?</u> <span class=\"go\">Khám phá " + bi + "Ember →</span>", "#nguoi-thue")
    m += '</main>' + h_foot("mg")

    # ---------- nhánh người đi thuê (đặc tả 14/12, mục D.2; Ember chạy trên Telegram) ----------
    k = h_top("kh") + '<main>'
    k += ('<section class="hh"><div class="wrap"><p class="eyebrow">Nền tảng cho thuê nhà tại Đà Nẵng</p>'
          '<h1>Chia sẻ nhu cầu một lần.<br><span class="c">Chỉ nhận những căn phù hợp.</span></h1>'
          '<p class="lead">Không cần liên hệ từng môi giới hay lặp lại nhu cầu tìm nhà. Cùng Ember, trợ lý AI của TrueNest, bạn dễ dàng nhận các đề xuất phù hợp, '
          'so sánh thông tin từng căn và chủ động đặt lịch xem nhà ngay trên Telegram.</p>'
          '<div class="ctas"><a class="btn btn-p" href="' + E_BOT + '"><span>Nhận thông báo ra mắt</span></a>'
          '<a class="btn btn-g" href="#kh-thu">Trải nghiệm thử</a></div>'
          '<p class="pend fine">Ember đang trong giai đoạn hoàn thiện và thử nghiệm tại Đà Nẵng.</p>'
          '<a class="sw" href="#moi-gioi"><u>Bạn là môi giới?</u> <span class="go">Khám phá ' + bi + 'Daisy →</span></a>'
          '<div class="cnt"><div><svg class="ic"><use href="#i-chat"/></svg><b class="num">1 lần</b><span>nhắn nhu cầu</span></div>'
          '<div><svg class="ic"><use href="#i-globe"/></svg><b class="num">5</b><span>ngôn ngữ</span></div>'
          '<div><svg class="ic"><use href="#i-gift"/></svg><b class="num">0 đ</b><span>cho người đi thuê</span></div></div>'
          '<div class="wall" aria-hidden="true" data-wall>' + rph + '</div>'
          '</div></section>\n')
    k += h_stages("kh-thu", "Trải nghiệm tương tác · Giao diện ứng dụng thực tế", "Từ nhu cầu tìm nhà đến lựa chọn phù hợp.",
                  "",
                  E_STAGES, "kh", R_BLOCKS, {0: "Xem Ember giúp bạn đặt lịch và nhắc giờ xem nhà", 1: "Xem Ember giúp bạn đánh giá căn và kết thúc tìm nhà"})
    k += "<!-- gen:why-kh --><!-- /gen:why-kh -->\n"
    # bạn 15/12: luồng khách giống luồng môi giới — bộ công cụ 3 tab thay khối «Tính năng · Ember» (h_demo giữ lại, bật lại bằng dòng dưới)
    # k += h_demo("kh-tinh-nang", "Tính năng · Ember", "Mọi bước tìm nhà đều nằm trong tay bạn.", [("", [f["id"] for f in KH])])
    k += h_tools("kh-tinh-nang", R_TOOLS, _rtool_mock, "Công cụ hỗ trợ tìm nhà",
                 "Dễ dàng tìm kiếm, so sánh và lựa chọn nơi bạn muốn sống.",
                 "Từ xác định khu vực muốn thuê, nhận đề xuất phù hợp đến so sánh thông tin, đặt lịch và đánh giá từng căn — tất cả trong một ứng dụng.")
    k += "<!-- gen:all-kh --><!-- /gen:all-kh -->\n"
    k += ('<section class="sec" id="kh-rieng-tu" style="padding-top:0"><div class="wrap"><p class="eyebrow">Quyền riêng tư</p>'
          '<h2 class="h2" style="margin-top:8px;max-width:760px">Khi nào số điện thoại của bạn được chia sẻ với môi giới?</h2>'
          '<div class="priv"><div><h3>Khi tìm nhà qua Ember hoặc danh mục cho thuê công khai</h3>'
          '<p>Số điện thoại của bạn được giữ kín trong quá trình tìm kiếm và xem các đề xuất. Môi giới chỉ nhận được số điện thoại của bạn sau khi xác nhận lịch xem nhà mà bạn đã đặt.</p></div>'
          '<div><h3>Khi đặt lịch từ đường dẫn do môi giới gửi riêng</h3>'
          '<p>Nếu đây là môi giới bạn chưa từng làm việc cùng, số điện thoại của bạn chỉ được chia sẻ sau khi môi giới xác nhận lịch hẹn.</p>'
          '<p>Đối với môi giới bạn đã từng làm việc cùng, số điện thoại của bạn sẽ được hiển thị ngay khi bạn đặt lịch xem nhà.</p></div>'
          '<div><h3>Chủ động quản lý thông tin cá nhân</h3>'
          '<p>Bạn có thể kiểm tra danh sách những môi giới đã được chia sẻ số điện thoại của mình tại mục Quyền riêng tư trong ứng dụng.</p></div></div>'
          '</div></section>\n')
    k += h_faq(["Câu hỏi thường gặp",
                ("Sử dụng Ember có mất phí không?", "Không. Bạn có thể sử dụng Ember để tìm nhà, nhận đề xuất, so sánh các căn và đặt lịch xem nhà hoàn toàn miễn phí."),
                ("TrueNest có phải là đơn vị cho thuê nhà không?", "Không. TrueNest là nền tảng kết nối người thuê với môi giới bất động sản, không trực tiếp tham gia ký kết hợp đồng thuê nhà và không thu phí trung gian từ người thuê."),
                ("Tôi có cần cài đặt thêm ứng dụng không?", "Không. Bạn có thể trò chuyện với Ember và sử dụng các công cụ hỗ trợ tìm nhà ngay trên Telegram."),
                ("Tôi cần làm gì khi đã tìm được nhà?", "Chỉ cần thông báo với Ember rằng bạn đã thuê được nhà, Ember sẽ tự động dừng gửi đề xuất mới. Những căn bạn đã lưu và lịch sử xem nhà vẫn được giữ lại."),
                ("Khi nào tôi có thể sử dụng Ember?", "Ember đang trong giai đoạn hoàn thiện và thử nghiệm tại Đà Nẵng. Bạn có thể đăng ký nhận thông báo khi Ember chính thức ra mắt."),
                # B09.7 Câu hỏi bổ sung: nối tiếp cùng danh sách, cùng kiểu
                ("Ember hỗ trợ tìm nhà ở những khu vực nào?", "Hiện tại, TrueNest tập trung phát triển mạng lưới môi giới và hỗ trợ người thuê tìm nhà tại Đà Nẵng."),
                ("Tôi cần cung cấp những thông tin gì để tìm nhà?", "Bạn chỉ cần chia sẻ khu vực muốn thuê, ngân sách, số phòng ngủ, thời điểm dự kiến chuyển vào và các yêu cầu khác nếu có, chẳng hạn như cho phép nuôi thú cưng. Ember sẽ dựa trên những thông tin này để tìm các căn phù hợp."),
                ("Nếu nhu cầu tìm nhà của tôi thay đổi thì sao?", "Bạn có thể cập nhật nhu cầu tìm nhà ngay trong ứng dụng để nhận những đề xuất phù hợp với yêu cầu mới."),
                ("Môi giới có nhận được số điện thoại của tôi ngay khi tôi gửi nhu cầu tìm nhà không?", "Không. Khi tìm nhà qua Ember, số điện thoại của bạn chỉ được chia sẻ với môi giới sau khi họ xác nhận lịch xem nhà mà bạn đã đặt."),
                ("Tôi có thể tìm nhà bằng tiếng Anh hoặc các ngôn ngữ khác không?", "Có. Ember hỗ trợ 5 ngôn ngữ: tiếng Việt, Anh, Nga, Trung và Hàn, từ khi chia sẻ nhu cầu đến khi xem thông tin chi tiết từng căn."),
                ("Nếu chưa có căn phù hợp với nhu cầu của tôi thì sao?", "Ember sẽ thông báo cho bạn khi chưa nhận được đề xuất phù hợp và có thể gợi ý những căn đang có sẵn để bạn tham khảo. Khi có căn mới phù hợp với nhu cầu, Ember sẽ gửi thông báo cho bạn.")])
    k += h_end("kh-tham-gia", "Tìm nhà dễ dàng hơn cùng Ember.",
               "Trải nghiệm cách tìm nhà thuận tiện hơn cùng Ember, trợ lý AI của TrueNest. Đăng ký nhận thông báo khi Ember chính thức ra mắt tại Đà Nẵng.",
               "Nhận thông báo ra mắt", E_BOT, "<u>Bạn là môi giới?</u> <span class=\"go\">Khám phá " + bi + "Daisy →</span>", "#moi-gioi")
    k += '</main>' + h_foot("kh")

    body = '<div data-page="moi-gioi">' + m + '</div>\n<div data-page="nguoi-thue">' + k + '</div>\n'
    desc = ("Bản mẫu landing TrueNest được đề xuất, tách hai nhánh như landing hiện tại: #moi-gioi (Daisy cho môi giới) và #nguoi-thue "
            "(Ember cho người đi thuê). Mỗi nhánh có đầu trang, phần bấm thử luồng thật, tính năng, Hỏi đáp và lời kêu gọi riêng.")
    head = HEAD.format(L="H", name="Phương án đề xuất", desc=E(desc), css=(E_CSS + H_CSS + H_SPLIT_CSS).strip(), pal="cl", bodyattr="")
    head = head[:head.index('<header class="top">')]
    out = head + body + "<script>\n%s\n</script>\n</body>\n</html>\n" % (H_ROUTE_JS + E_JS + H_JS).strip()
    (ROOT / "h-chot").mkdir(exist_ok=True)
    (ROOT / "h-chot" / "index.html").write_text(out, encoding="utf-8")
    print("h-chot", len(out))


if __name__ == "__main__":
    build_d(); build_e(); build_f(); build_g(); build_h()
