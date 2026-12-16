"""Sinh 2 khối dùng chung cho 3 phương án (Khanh 12/12): «Vì sao nên dùng TrueNest» và «Tất cả tính năng».
Chạy: python ui/mock-landing-options-2026-12-12/sections.py  → ghi vào giữa các chú thích <!-- gen:TÊN --> ... <!-- /gen:TÊN -->.
Danh sách tính năng: review-06-12/danh-sach-tinh-nang-mg.md (70 dòng, 06/12), cập nhật theo MATCHFREE 12/12 (báo khớp
khách là Miễn phí), help_commands.SOON_MODES (@bot trong chat còn «Sắp có»), gói theo landing/src/strings.json (mg-plans);
phía người thuê đọc từ renter/*.py. Mỗi trang khai ID đã được nêu nổi bật; khối «Tất cả tính năng» liệt kê phần còn lại."""
import html, pathlib, re

ROOT = pathlib.Path(__file__).parent
P, S, R = "Premium", "Sắp có", "Đang mở dần"

MG = [  # (nhóm, [(id, chữ, nhãn)])
 ("Nhập căn", [
  ("fwd", "Chuyển tiếp hoặc dán bài, Daisy tự đọc giá, vị trí, phòng, ảnh", ""),
  ("confirm", "Kiểm thẻ căn rồi bấm «Đúng rồi»; Daisy chỉ hỏi tối đa 2 câu phần còn thiếu", ""),
  ("album", "Gửi ảnh lẻ hoặc cả album, Daisy ghép vào đúng căn", ""),
  ("dup", "Phát hiện căn trùng, chọn trường muốn cập nhật thay vì nhập lại", ""),
  ("defaults", "Mặc định khi đăng căn (cọc, thuê tối thiểu, thú cưng) để Daisy bớt hỏi", ""),
  ("score", "Điểm chất lượng tin 0–100, chỉ ra mục còn thiếu", ""),
  ("posts", "Bài đăng soạn sẵn tiếng Việt, tiếng Anh", ""),
  ("postshare", "Chia sẻ bài kèm ảnh lên Facebook, Zalo, WhatsApp, Telegram: ảnh tự tải lên, bài đã sao chép, chỉ cần dán", R),
  ("namebar", "Ảnh tải về có dải tên, số điện thoại, link trang của bạn; Premium tắt được dòng TrueNest", ""),
  ("posts3", "Bài đăng thêm tiếng Trung, Hàn, Nga", P),
  ("stale", "Nhắc xác nhận căn còn trống; tin quá hạn tạm ẩn khỏi gợi ý cho khách", ""),
  ("status", "Đổi trạng thái một chạm: còn trống, đang thương lượng, đã cọc, đã thuê", ""),
  ("edit", "Sửa giá, ảnh, thông tin của tin đã lưu", ""),
  ("form", "Nhập căn bằng form trong mini app", ""),
  ("canxem", "Hộp «Cần xem»: ảnh chờ chọn bài, bài chưa xác nhận", ""),
  ("list", "Danh mục căn lọc theo còn trống, sắp trống, đã thuê", ""),
 ]),
 ("Cầu Zalo, WhatsApp và nhóm Telegram", [
  ("zalo", "Nối Zalo bằng mã QR, nối WhatsApp bằng một lệnh", ""),
  ("bridge", "Chuyển tiếp bài ngay trong Zalo, WhatsApp; gõ LUU để lưu, BO để bỏ", ""),
  ("group", "Thêm Daisy vào nhóm môi giới: tin đăng nhóm tự về danh mục người đăng, Daisy không nói trong nhóm", ""),
  ("invite", "Mời môi giới khác dùng TrueNest và xem tiến độ mời", ""),
 ]),
 ("Khách", [
  ("client", "Hồ sơ khách: nhu cầu, ngân sách, lịch sử xem, căn đã gửi", ""),
  ("clientpaste", "Thêm khách bằng cách dán tin nhắn nhu cầu", ""),
  ("match", "Gợi ý căn hợp khi thêm khách, kèm lý do khớp từng căn", ""),
  ("matchnotice", "Có căn mới hợp, Daisy báo ngay khách nào đang chờ", ""),
  ("similar", "Tìm căn tương tự cho khách chưa rõ nhu cầu", ""),
  ("followup", "Nhắc theo dõi khách gấp, khách không đến, khách lâu chưa liên lạc", ""),
  ("nlsearch", "Tìm căn bằng câu nói thường", P),
 ]),
 ("Gửi căn cho khách", [
  ("send", "Chọn tối đa 5 căn, gửi một trang cho một khách", ""),
  ("sharepage", "Trang giới thiệu căn theo ngôn ngữ của khách (Việt, Anh, Hàn, Trung, Nga): ảnh, so sánh, bản đồ, đặt lịch", ""),
  ("review", "Xem lại lời nhắn, chọn mẫu và ngôn ngữ trước khi gửi", ""),
  ("contacts", "Chọn kênh liên hệ hiện trên trang: số điện thoại, Telegram, Zalo, WhatsApp", ""),
  ("shares", "«Căn đã gửi»: mở lại, sao chép hoặc hủy trang; mỗi trang hiệu lực 30 ngày", ""),
  ("opens", "Biết khách đã mở link và bấm liên hệ", ""),
  ("templates", "Mẫu tin nhắn có sẵn và mẫu tự soạn", P),
  ("inline", "Gõ @Daisy trong mọi cuộc chat để gửi căn", S),
 ]),
 ("Lịch xem và chốt", [
  ("booking", "Khách đặt lịch trên trang; bạn xác nhận, đổi giờ hoặc từ chối", ""),
  ("viewnew", "Tạo lịch xem tay trên dải 7 ngày, lưới 30 phút", ""),
  ("remind", "Nhắc trước giờ xem, chép sẵn tin báo giờ gửi khách", ""),
  ("outcome", "Ghi kết quả từng căn: Chốt, Sắp chốt, Cân nhắc, Loại, Khách không đến", ""),
  ("deal", "Ghi giao dịch: giá thuê, ngày dọn vào, thời hạn hợp đồng", ""),
  ("commission", "Theo dõi hoa hồng theo tháng", ""),
  ("dealgap", "Nhắc ghi giao dịch khi khách báo đã cọc mà chưa ghi", ""),
 ]),
 ("Liên môi giới và nguồn khách", [
  ("xpost", "Đăng tìm liên môi giới, giữ kín tên và số điện thoại của khách (Miễn phí 3 lần, Premium không giới hạn)", ""),
  ("xrecv", "Nhận yêu cầu từ môi giới khác và đề xuất căn của bạn", ""),
  ("xboard", "Bảng đề xuất: chọn căn, xác nhận rồi mới mở liên hệ hai bên", ""),
  ("leads", "Nhận khách tìm thuê qua hệ thống TrueNest, hợp với danh mục của bạn*", ""),
  ("priority", "Ưu tiên nhận khách từ hệ thống TrueNest", P),
 ]),
 ("Trang cá nhân và danh mục công khai", [
  ("mypage", "Trang môi giới cá nhân mang tên bạn, có danh sách và bản đồ", P),
  ("mypagepick", "Chọn căn ẩn, hiện, căn nổi bật trên trang cá nhân", P),
  ("lreport", "Hiệu quả từng căn: lượt xem, liên hệ theo kênh, lịch xem, gợi ý sửa tin (đủ báo cáo với Premium)", ""),
  ("pagereport", "Hiệu quả trang: khách đến từ đâu, căn nào được xem nhiều, căn nào chưa ai mở", ""),
  ("catalog", "Căn vào danh mục cho thuê chung của TrueNest, ẩn số điện thoại và địa chỉ chi tiết", ""),
 ]),
 ("Số liệu và thông báo", [
  ("today", "Trang Hôm nay: tối đa 3 ô việc, chạm là vào việc", ""),
  ("digest", "Bản tin việc buổi sáng, trưa, tối", ""),
  ("dash", "Dashboard theo hôm nay, 7 và 30 ngày", ""),
  ("dashpro", "Dashboard thống kê doanh thu, hoa hồng, xu hướng theo tháng", P),
  ("market", "Bản tin thị trường: giá thuê theo quận và loại căn, cung cầu hằng tuần", P),
  ("notif", "Bật, tắt từng loại thông báo; đặt giờ yên lặng", ""),
 ]),
 ("Cài đặt và hỗ trợ", [
  ("theme", "4 bộ màu, 4 kiểu danh sách; sáng, tối theo Telegram", ""),
  ("profile", "Hồ sơ, tên hiển thị, cách xưng hô", ""),
  ("help", "Trợ giúp trong app; gửi câu hỏi hoặc báo lỗi cho TrueNest", ""),
 ]),
]

KH = [
 ("Nhu cầu", [
  ("r-need", "Viết nhu cầu như nhắn tin, bằng tiếng Việt, Anh, Nga, Trung, Hàn", ""),
  ("r-pin", "Ghim bản đồ nơi muốn ở, chọn bán kính", ""),
  ("r-edit", "Sửa nhu cầu trong app, thấy rõ số lượt sửa còn lại và hạn của yêu cầu", ""),
 ]),
 ("Chọn căn", [
  ("r-offers", "Nhận đề xuất từ nhiều môi giới, xếp theo mức khớp với nhu cầu", ""),
  ("r-compare", "Bảng so sánh giá, diện tích, cọc, nội thất", ""),
  ("r-ask", "Hỏi thêm về căn bằng câu gợi ý; tin đã có thì trả lời ngay", ""),
  ("r-watch", "Báo ngay khi căn bạn đang xem đổi giá, đổi số phòng hoặc đã cho thuê", ""),
  ("r-catalog", "Xem danh mục cho thuê công khai và xin xem căn", ""),
  ("r-mpage", "Lưu căn từ trang của môi giới, đặt lịch ngay trên trang", ""),
 ]),
 ("Lịch xem", [
  ("r-list", "Danh sách xem: một ngày, một buổi cho cả danh sách", ""),
  ("r-times", "Chọn giờ rảnh một lần; môi giới chốt giờ cụ thể", ""),
  ("r-prep", "Nhắc tối hôm trước và trước giờ xem, kèm việc nên chuẩn bị", ""),
  ("r-rebook", "Đổi lịch, chọn lại khung giờ khi kế hoạch thay đổi", ""),
 ]),
 ("Sau buổi xem", [
  ("r-debrief", "Đánh giá từng căn, kèm câu nên hỏi chủ nhà trước khi cọc", ""),
  ("r-kept", "Giữ căn đã ưng và lịch sử xem, kể cả khi đã thôi tìm", ""),
  ("r-rate", "Đánh giá môi giới sau buổi xem; điểm công khai được gộp ẩn danh", ""),
 ]),
 ("Quyền riêng tư", [
  ("r-privacy", "Số điện thoại chỉ tới môi giới khi họ xác nhận giờ xem", ""),
  ("r-who", "Mục Riêng tư liệt kê môi giới đã nhận số của bạn", ""),
  ("r-delete", "Xoá hồ sơ: họ tên, số điện thoại, tin nhắn, nhu cầu", ""),
 ]),
]

# ID đã nêu nổi bật ở phần trên của từng trang (đọc từ chính trang, cập nhật khi sửa trang)
SHOWN = {
 "a-mg": "today digest fwd dup client list shares status match matchnotice send sharepage review booking remind outcome followup deal commission dash opens "
         "stale score inline group xpost mypage pagereport templates market leads priority posts3 nlsearch dashpro",
 "a-kh": "r-need r-pin r-offers r-compare r-list r-times r-debrief r-kept r-privacy r-who r-delete r-home",
 "b-mg": "r-need match send sharepage review booking remind outcome followup deal dash fwd dup client matchnotice stale xpost "
         "today digest score inline group mypage pagereport templates market commission leads priority posts3 nlsearch dashpro",
 "b-kh": "r-need r-pin r-compare r-list r-booking r-privacy r-debrief r-kept r-delete r-who",
 "c": "fwd mglist dup score status stale group match client xpost templates sharepage send review mypage inline shares "
      "booking remind outcome followup dash today pagereport market deal commission r-need r-pin r-compare r-ask r-list "
      "r-debrief r-privacy r-who r-delete r-kept leads priority posts3 nlsearch dashpro list",
}

_DG_MG = ("fwd confirm dup score album bridge zalo postshare namebar posts posts3 today digest match matchnotice client clientpaste send sharepage "
          "opens contacts review xpost xrecv xboard mypage mypagepick lreport pagereport booking remind outcome deal commission market dash dashpro")
_DG_KH = "r-need r-pin r-offers r-ask r-compare r-watch r-list r-times r-prep r-rebook r-debrief r-rate r-privacy r-who r-delete"
SHOWN.update({"h": _DG_MG.replace(" dash dashpro", ""), "dg-mg": _DG_MG, "dg-kh": _DG_KH,
              "g": "fwd confirm postshare namebar posts clientpaste match client send sharepage opens r-list r-times r-privacy booking remind "
                   "r-debrief lreport zalo bridge mypage today"})

ESC = html.escape
def tag(t):
    if not t: return ""
    cls = "prem" if t == P else ("roll" if t == R else "soon")
    return f' <span class="tag {cls}">{t}</span>'

def all_list(groups, shown, title, sub, data_for="", opened=True, note=True, note_text=None):
    shown = set(shown.split())
    out, n = [], 0
    for g, items in groups:
        rest = [(i, t, l) for i, t, l in items if i not in shown]
        if not rest: continue
        n += len(rest)
        lis = "".join(f'<li><svg class="ic"><use href="#i-tick"/></svg><span>{ESC(t)}{tag(l)}</span></li>' for i, t, l in rest)
        out.append(f'<details class="fg"{" open" if opened else ""}><summary>{ESC(g)} <b class="num">{len(rest)}</b></summary><ul>{lis}</ul></details>')
    df = f' data-for="{data_for}"' if data_for else ""
    return (f'<section class="sec allf"{df}><div class="wrap">\n  <p class="eyebrow">Tất cả tính năng</p>\n'
            f'  <h2 class="h2" style="margin-top:8px;max-width:760px">{title}</h2>\n'
            f'  <p class="lead" style="margin-top:10px">{sub.format(n=n)}</p>\n  <div class="fgs">{"".join(out)}</div>\n'
            + (f'  <p class="note" style="margin-top:14px">{note_text}</p>\n' if note and note_text else '')
            + (f'  <p class="note" style="margin-top:14px">«Premium»: gói 149.000 đ mỗi 30 ngày. «Sắp có»: đang hoàn thiện, chưa mở. «Đang mở dần»: đã chạy, đang bật cho từng tài khoản. '
            f'* Phí giới thiệu chỉ áp dụng cho khách do TrueNest giới thiệu.</p>\n' if note and not note_text else '') + '</div></section>')

WHY_MG = '''<section class="sec why"{df}><div class="wrap">
  <p class="eyebrow">Vì sao môi giới chọn Daisy</p>
  <h2 class="h2" style="margin-top:8px;max-width:820px">Gọn việc hơn, chuyên nghiệp hơn trong mắt khách, mà không phải đổi cách làm quen thuộc.</h2>
  <div class="whys">
    <div class="wy"><span class="chipic t-blue"><svg class="ic"><use href="#i-chat"/></svg></span><b class="k num">0</b><h3>Không cần cài thêm ứng dụng</h3><p>Daisy hoạt động ngay trên Telegram. Tin đăng chủ nhà gửi qua Zalo, WhatsApp vẫn được chuyển tiếp như bạn vẫn làm.</p></div>
    <div class="wy"><span class="chipic t-orange"><svg class="ic"><use href="#i-clock"/></svg></span><b class="k num">≤ 2</b><h3>Giảm việc lặp lại</h3><p>Daisy tiếp nhận tin đăng, ghi nhận nhu cầu khách, đề xuất căn phù hợp và nhắc lịch xem. Mọi việc thường dùng chỉ cách trang chính tối đa 2 chạm.</p></div>
    <div class="wy"><span class="chipic t-purple"><svg class="ic"><use href="#i-globe"/></svg></span><b class="k num">5</b><h3>Chuyên nghiệp trong mắt khách</h3><p>Gửi khách trang giới thiệu căn bằng chính ngôn ngữ của họ, hiển thị tên, số điện thoại và Zalo của bạn.</p></div>
    <div class="wy"><span class="chipic t-green"><svg class="ic"><use href="#i-users"/></svg></span><b class="k num">+</b><h3>Mở rộng nguồn khách</h3><p>Nhận người đi thuê tìm qua TrueNest và yêu cầu từ môi giới khác. Khách bạn tự tìm không bị tính phí.</p></div>
    <div class="wy"><span class="chipic t-teal"><svg class="ic"><use href="#i-shield"/></svg></span><b class="k num">0 đ</b><h3>Bắt đầu miễn phí</h3><p>Gói Miễn phí không thời hạn, không giới hạn tổng số tin quản lý. Thông tin liên hệ của khách luôn được bảo mật khi chia sẻ với môi giới khác.</p></div>
  </div>
  <div class="cmp">
    <div class="ch"><span></span><span>Zalo, nhóm, sổ tay</span><span>Với TrueNest</span></div>
    <div class="cr"><b>Nhập tin</b><span>Chép tay, lưu ảnh vào album</span><span>Chuyển tiếp, Daisy tự đọc</span></div>
    <div class="cr"><b>Nhớ khách</b><span>Trong đầu, trong sổ</span><span>Hồ sơ khách, báo khi có căn hợp</span></div>
    <div class="cr"><b>Gửi khách</b><span>Ảnh lẻ, tự dịch</span><span>Một trang, 5 ngôn ngữ</span></div>
    <div class="cr"><b>Hẹn xem</b><span>Nhắn qua lại</span><span>Khách tự chọn, bạn xác nhận</span></div>
    <div class="cr"><b>Tin cũ</b><span>Khách hỏi căn đã thuê</span><span>Nhắc xác nhận, tự ẩn tin quá hạn</span></div>
    <div class="cr"><b>Hiệu quả</b><span>Không biết khách đã xem chưa</span><span>Lượt mở link, bấm liên hệ</span></div>
  </div>
</div></section>'''

WHY_KH = '''<section class="sec why"{df}><div class="wrap">
  <p class="eyebrow">Vì sao tìm nhà cùng Ember</p>
  <h2 class="h2" style="margin-top:8px;max-width:820px">Tìm nhà nhẹ nhàng hơn, từ lúc nêu nhu cầu đến buổi xem.</h2>
  <div class="whys">
    <div class="wy"><span class="chipic t-blue"><svg class="ic"><use href="#i-chat"/></svg></span><b class="k num">1 lần</b><h3>Nêu nhu cầu một lần</h3><p>Ember chuyển yêu cầu đến những môi giới có căn phù hợp, bạn không cần lặp lại với từng người.</p></div>
    <div class="wy"><span class="chipic t-green"><svg class="ic"><use href="#i-check"/></svg></span><b class="k num">Thật</b><h3>Căn được xác nhận còn trống</h3><p>Tin quá hạn xác nhận được tạm ẩn; khi căn đổi giá hoặc đã cho thuê, Ember báo ngay cho bạn.</p></div>
    <div class="wy"><span class="chipic t-teal"><svg class="ic"><use href="#i-shield"/></svg></span><b class="k num">Kín</b><h3>Bảo mật số điện thoại</h3><p>Môi giới chỉ nhận số điện thoại của bạn khi xác nhận giờ xem bạn đã đặt.</p></div>
    <div class="wy"><span class="chipic t-purple"><svg class="ic"><use href="#i-globe"/></svg></span><b class="k num">5</b><h3>Bằng ngôn ngữ của bạn</h3><p>Tiếng Việt, Anh, Nga, Trung, Hàn, từ khi mô tả nhu cầu đến trang giới thiệu căn.</p></div>
    <div class="wy"><span class="chipic t-orange"><svg class="ic"><use href="#i-heart"/></svg></span><b class="k num">0 đ</b><h3>Miễn phí cho người đi thuê</h3><p>TrueNest miễn phí dành cho người đi thuê và không phải là một bên tham gia hợp đồng thuê nhà.</p></div>
  </div>
  <div class="cmp">
    <div class="ch"><span></span><span>Tự tìm qua nhóm</span><span>Qua TrueNest</span></div>
    <div class="cr"><b>Nhu cầu</b><span>Kể lại cho từng người</span><span>Nói một lần</span></div>
    <div class="cr"><b>Tin</b><span>Không biết còn trống không</span><span>Được xác nhận, báo khi đổi</span></div>
    <div class="cr"><b>Số điện thoại</b><span>Đăng lên nhóm là bị gọi</span><span>Chỉ đi khi bạn đặt lịch</span></div>
    <div class="cr"><b>So sánh</b><span>Lục lại tin nhắn</span><span>Một bảng</span></div>
    <div class="cr"><b>Hẹn xem</b><span>Hẹn với từng người</span><span>Một danh sách, một buổi</span></div>
    <div class="cr"><b>Ngôn ngữ</b><span>Tự dịch</span><span>5 ngôn ngữ</span></div>
  </div>
</div></section>'''


# ---- trang H theo đặc tả 14/12 (Truenest_Landing_H_Chinh_Sua.md, mục B và D) ----
# «Tất cả tính năng»: chỉ giữ tính năng đã chạy (bỏ «Sắp có», «Đang mở dần»); đổi «Cầu» thành «Kênh»;
# nhóm «Trang cá nhân và danh mục công khai» chỉ còn 1 dòng ở trang H nên gộp vào «Gửi căn cho khách».
def mg_h():
    out = []
    for g, items in MG:
        items = [x for x in items if x[2] not in (S, R)]
        if g == "Cầu Zalo, WhatsApp và nhóm Telegram":
            g = "Kênh Zalo, WhatsApp và nhóm Telegram"
        if g == "Trang cá nhân và danh mục công khai":
            for g2, it2 in out:
                if g2 == "Gửi căn cho khách":
                    it2.extend(items)
            continue
        out.append((g, list(items)))
    return out

H_NOTE = "«Premium»: gói 299.000 đ / tháng. * Phí giới thiệu chỉ áp dụng cho khách do TrueNest giới thiệu."

def why_h(eyebrow, h2, items, icons=None):
    ics = [("t-blue", "chat"), ("t-orange", "clock"), ("t-purple", "globe"), ("t-green", "users"), ("t-teal", "shield")]
    # lướt ngang trên điện thoại: thẻ bằng cao, hít từng thẻ, thẻ sau ló ~15–20 %, chấm chỉ báo theo vị trí cuộn (bạn 14/12)
    dots = "".join('<i%s></i>' % (' class="on"' if i == 0 else "") for i in range(len(items)))
    js = ("<script>(function(s){var w=s.querySelector('.whys'),d=[].slice.call(s.querySelectorAll('.wdots i')),c=[].slice.call(w.children);"
          "function up(){var a=w.getBoundingClientRect().left+parseFloat(getComputedStyle(w).paddingLeft),k=0,b=1e9;"
          "if(w.scrollLeft>=w.scrollWidth-w.clientWidth-2)k=c.length-1;else c.forEach(function(e,i){var x=Math.abs(e.getBoundingClientRect().left-a);if(x<b){b=x;k=i}});"
          "d.forEach(function(e,i){e.classList.toggle('on',i===k)})}"
          "w.addEventListener('scroll',function(){requestAnimationFrame(up)},{passive:true});"
          "d.forEach(function(e,i){e.addEventListener('click',function(){w.scrollTo({left:c[i].offsetLeft-c[0].offsetLeft,behavior:'smooth'})})})"
          "})(document.currentScript.parentElement)</script>")
    return ('<section class="sec why why-h"><div class="wrap">\n  <p class="eyebrow">%s</p>\n'
            '  <h2 class="h2" style="margin-top:8px;max-width:820px">%s</h2>\n  <div class="whys">\n%s  </div>\n'
            '  <div class="wdots" aria-hidden="true">%s</div>\n</div>%s</section>') % (
        eyebrow, h2, "".join('    <div class="wy"><span class="chipic %s"><svg class="ic"><use href="#i-%s"/></svg></span><b class="k num">%02d</b><h3>%s</h3><p>%s</p></div>\n'
                             % (c, ic, i + 1, t, d) for i, ((c, ic), (t, d)) in enumerate(zip(icons or ics, items))), dots, js)

MG_ICONS = [("t-blue", "chat"), ("t-orange", "spark"), ("t-red", "list"), ("t-purple", "globe"), ("t-green", "users"), ("t-teal", "shield")]
WHY_MG_H = why_h("Vì sao môi giới chọn TrueNest", "Quản lý hiệu quả hơn. Làm việc chuyên nghiệp hơn.", [
 ("Làm việc ngay trên Telegram", "Không cần cài đặt thêm ứng dụng. Chỉ cần chuyển tiếp tin từ Zalo, WhatsApp hoặc các nhóm chat Telegram, Daisy sẽ xử lý thông tin và tạo tin đăng trên TrueNest."),
 ("Danh mục chính xác, thông tin cập nhật", "Daisy tự động phát hiện tin đăng trùng lặp, đánh giá chất lượng tin theo thang điểm 100 và tạm ẩn những căn chưa được xác nhận lại đúng hạn khỏi danh sách đề xuất cho khách hàng."),
 ("Hệ thống quản lý chuyên nghiệp", "Mỗi sáng, TrueNest tổng hợp tối đa 3 công việc cần ưu tiên: lịch xem nhà, khách hàng cần chăm sóc và tin đăng cần xác nhận. Bạn có thể xử lý ngay mà không bỏ sót những công việc quan trọng."),
 ("Xây dựng thương hiệu cá nhân", "Chuyên nghiệp hóa hình ảnh, bài đăng, trang giới thiệu căn và trang cá nhân với thông tin thương hiệu của riêng bạn. Nội dung giới thiệu được hiển thị bằng ngôn ngữ phù hợp với khách hàng."),
 ("Mở rộng nguồn khách và cơ hội hợp tác", "Tiếp cận thêm khách thuê từ TrueNest và hợp tác cùng các môi giới khác mà vẫn đảm bảo quyền riêng tư của khách hàng. TrueNest không thu phí đối với khách hàng do bạn tự tìm."),
 ("Sử dụng miễn phí, không giới hạn thời gian", "Quản lý không giới hạn số lượng tin đăng và hồ sơ khách hàng với gói Miễn phí. Bạn có thể nâng cấp bất cứ lúc nào khi cần thêm công cụ hỗ trợ công việc kinh doanh.")], MG_ICONS)
KH_ICONS = [("t-blue", "chat"), ("t-green", "check"), ("t-teal", "shield"), ("t-purple", "globe"), ("t-orange", "heart")]
WHY_KH_H = why_h("Vì sao tìm nhà cùng Ember", "Tìm nhà dễ dàng hơn. Chủ động trong từng lựa chọn.", [
 ("Chỉ cần chia sẻ nhu cầu một lần", "Ember kết nối bạn với những môi giới đang có căn phù hợp. Bạn không cần mất thời gian liên hệ từng người hay lặp lại nhu cầu tìm nhà."),
 ("Thông tin căn được cập nhật thường xuyên", "Những tin đăng chưa được xác nhận lại đúng hạn sẽ tự động tạm ẩn. Ember thông báo ngay khi căn bạn quan tâm thay đổi giá hoặc đã được cho thuê."),
 ("Bảo vệ quyền riêng tư của bạn", "Tìm nhà và xem các đề xuất mà không cần công khai số điện thoại. Thông tin liên hệ của bạn chỉ được chia sẻ với môi giới theo chính sách quyền riêng tư của TrueNest."),
 ("Tìm nhà bằng ngôn ngữ của bạn", "Hỗ trợ 5 ngôn ngữ: tiếng Việt, Anh, Nga, Trung và Hàn, từ khi chia sẻ nhu cầu tìm nhà đến khi xem thông tin chi tiết từng căn."),
 ("Hoàn toàn miễn phí cho người thuê", "Tìm kiếm, so sánh các căn và đặt lịch xem nhà cùng Ember hoàn toàn miễn phí. TrueNest kết nối bạn với môi giới, không trực tiếp tham gia ký kết hợp đồng thuê nhà.")], KH_ICONS)

# «Tiện ích khác» (trước là «Chi tiết đắt giá khác») ngay trước Bảng giá (bạn 15/12): chỉ tiện ích chưa giới thiệu ở Khối 2 và Khối 4,
# 3 nhóm accordion kẻ mảnh, mặc định đóng, không khung thẻ.
H_EXTRA = [
 ("Tiếp nhận & Hoàn thiện tin đăng", [
  ("group", "Thêm Daisy vào nhóm Telegram của bạn để tự động tiếp nhận và xử lý tin đăng, không cần chuyển tiếp từng tin.", ""),
  ("sliders", "Tập hợp những tin đăng còn thiếu giá hoặc hình ảnh để bạn dễ dàng bổ sung thông tin.", ""),
  ("star", "Gợi ý thông tin cần bổ sung cho từng tin đăng.", ""),  # bạn 16/12
  ("note", "Thiết lập mức đặt cọc và thời hạn thuê mặc định cho các tin đăng mới.", "")]),
 ("Chăm sóc khách hàng & Tìm căn", [
  ("users", "Nhắc bạn chăm sóc những khách hàng có nhu cầu gấp hoặc đã lâu chưa liên hệ.", ""),
  ("search", "Gợi ý những căn tương tự cho khách hàng chưa xác định rõ nhu cầu.", ""),
  ("tpl", "Lưu sẵn các mẫu tin nhắn chào hỏi và báo giá để sử dụng nhanh khi tư vấn khách hàng.", ""),
  ("eye", "Tập hợp hình ảnh đang chờ gắn vào tin đăng và các tin đăng chưa được xác nhận tại mục Cần xem.", ""),
  ("send", "Quảng bá tin đăng đến khách hàng đang tìm thuê với mức phí 25.000 đ/căn, chỉ tính phí khi khách mở xem.", "")]),
 ("Nhắc việc & Cá nhân hóa", [
  ("bell", "Tổng hợp công việc vào buổi sáng, trưa và tối. Nhắc bạn hoàn thành những công việc còn lại lúc 21 giờ.", ""),
  ("coin", "Nhắc ghi nhận những giao dịch khách đã đặt cọc nhưng chưa được cập nhật trên hệ thống.", ""),
  ("cols", "Giao diện phù hợp với điện thoại, iPad và máy tính.", ""),
  ("sun", "Tùy chọn 4 màu giao diện và tự động chuyển chế độ sáng, tối theo thiết bị.", "")]),
]

H_EXTRA_KH = [  # nội dung duyệt 15/12, mục B07
 ("Tìm kiếm & Tìm hiểu thông tin", [
  ("chat", "Sử dụng các câu hỏi gợi ý để tìm hiểu thêm về căn bạn quan tâm. Ember trả lời ngay nếu thông tin đã có trên hệ thống.", ""),
  ("list", "Khám phá danh mục cho thuê công khai và gửi yêu cầu đặt lịch xem những căn bạn quan tâm.", ""),
  ("home", "Lưu căn yêu thích và đặt lịch xem nhà trực tiếp từ trang giới thiệu của môi giới.", "")]),
 ("Nhu cầu & Lịch xem nhà", [
  ("note", "Cập nhật nhu cầu tìm nhà ngay trong ứng dụng.", ""),
  ("repeat", "Chủ động thay đổi lịch xem nhà và lựa chọn khung giờ khác khi kế hoạch thay đổi.", "")]),
 ("Hồ sơ & Quyền riêng tư", [
  ("users", "Kiểm tra danh sách những môi giới đã được chia sẻ số điện thoại của bạn tại mục Quyền riêng tư.", ""),
  ("trash", "Chủ động xóa hồ sơ cá nhân, bao gồm họ tên, số điện thoại, tin nhắn và nhu cầu tìm nhà.", ""),
  ("bmark", "Xem lại những căn đã lưu và lịch sử xem nhà, ngay cả khi bạn đã kết thúc quá trình tìm kiếm.", "")]),
]

def all_h(groups, eyebrow="Tiện ích khác", h2="Thêm nhiều tính năng nhỏ mà tiện.", sub="Gom theo từng đầu việc hằng ngày của môi giới."):
    out = []
    for g, items in groups:
        lis = "".join(f'<li><svg class="ic"><use href="#i-{ic}"/></svg><span>{ESC(t)}{tag(l)}</span></li>' for ic, t, l in items)
        out.append(f'<details class="fg"><summary>{ESC(g)} <b class="num">{len(items)}</b></summary><ul>{lis}</ul></details>')
    return ('<section class="sec allf allh"><div class="wrap">\n  <p class="eyebrow">%s</p>\n'
            '  <h2 class="h2" style="margin-top:8px;max-width:760px">%s</h2>\n'
            '  <p class="lead" style="margin-top:10px">%s</p>\n'
            '  <div class="fgs">%s</div>\n</div></section>') % (eyebrow, h2, sub, "".join(out))

T_MG = ("Còn nhiều công cụ khác cho công việc hằng ngày.", "{n} tính năng nữa dành cho môi giới, nhóm theo công việc.")
T_KH = ("Ember còn hỗ trợ bạn những việc này.", "{n} tính năng nữa dành cho người đi thuê.")

BLOCKS = {
 "a-mot-ngay/index.html": {"why": WHY_MG.format(df=""), "all": all_list(MG, SHOWN["a-mg"], *T_MG)},
 "a-mot-ngay/thue.html": {"why": WHY_KH.format(df=""), "all": all_list(KH, SHOWN["a-kh"], *T_KH)},
 "b-hai-phia/index.html": {
   "why": WHY_MG.format(df=' data-for="mg"') + "\n" + WHY_KH.format(df=' data-for="kh"'),
   "all": all_list(MG, SHOWN["b-mg"], *T_MG, data_for="mg") + "\n" + all_list(KH, SHOWN["b-kh"], *T_KH, data_for="kh")},
 **{f: {"why": WHY_MG.format(df="") + "\n" + WHY_KH.format(df="").replace('class="sec why"', 'class="sec why alt"'),
        "all": all_list(MG, SHOWN["dg-mg"], *T_MG) + "\n" + all_list(KH, SHOWN["dg-kh"], *T_KH).replace('class="sec allf"', 'class="sec allf" style="padding-top:0"')}
    for f in ("d-san-khau/index.html", "e-mot-may/index.html", "f-kieu-store/index.html")},
 "g-mot-can/index.html": {"why": WHY_MG.format(df="") + "\n" + WHY_KH.format(df="").replace('class="sec why"', 'class="sec why alt"'),
   "all": all_list(MG, SHOWN["g"], "Câu chuyện mới kể một phần. Đây là phần còn lại.", "{n} tính năng nữa cho môi giới, gom theo việc.")
          + "\n" + all_list(KH, SHOWN["g"], *T_KH).replace('class="sec allf"', 'class="sec allf" style="padding-top:0"')},
 "h-chot/index.html": {
   "why-mg": WHY_MG_H,
   "all-mg": all_h(H_EXTRA, "Tiện ích bổ sung", "Hỗ trợ bạn trong từng công việc hằng ngày.", "Những tiện ích giúp bạn tiết kiệm thời gian và quản lý công việc thuận tiện hơn."),
   "why-kh": WHY_KH_H,
   "all-kh": all_h(H_EXTRA_KH, "Tiện ích bổ sung", "Thuận tiện hơn trong từng bước tìm nhà.", "Những tiện ích giúp bạn chủ động quản lý nhu cầu, lịch xem nhà và thông tin cá nhân.")},
 "c-trung-bay/index.html": {
   "why": WHY_MG.format(df="").replace('class="sec why"', 'class="sec why"') + "\n" + WHY_KH.format(df="").replace('class="sec why"', 'class="sec why alt"'),
   "all": all_list(MG, SHOWN["c"], "Chưa hết: những tính năng môi giới chưa có thẻ ở trên.", "{n} tính năng nữa cho môi giới, gom theo việc.")
          + "\n" + all_list(KH, SHOWN["c"], "Và phía người thuê.", "{n} tính năng nữa cho người thuê.").replace('class="sec allf"', 'class="sec allf" style="padding-top:0"')},
}

# Icon robot trước mọi chữ Daisy/Ember trên landing H (bạn 16/12), như <i class="bot-i"> của landing thật.
# Chỉ chữ của trang landing: bỏ qua màn hình app minh họa (khung chat .tgw, giao diện app .tmk), script, style, thuộc tính.
BI = ('<svg class="bi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
      '<rect x="4" y="8" width="16" height="12" rx="3"/><path d="M12 8V5M9 13v1M15 13v1M2 13v3M22 13v3"/><circle cx="12" cy="3.5" r="1.5"/></svg>')
BOT_SKIP = {"tgw", "tmk"}
VOID = {"br", "img", "input", "meta", "link", "use", "path", "rect", "circle", "source", "wbr", "hr", "line", "polyline", "polygon", "ellipse"}


def botify(doc, start='<div data-page="moi-gioi">'):
    i0 = doc.index(start)
    out, stack, prev = [doc[:i0]], [], ""
    for m in re.finditer(r"<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->|<[^>]+>|[^<]+", doc[i0:], re.S):
        tok = m.group(0)
        if tok.startswith("<"):
            t = re.match(r"</?([a-zA-Z0-9]+)", tok)
            if t and not tok.startswith(("<script", "<style", "<!--")):
                name = t.group(1).lower()
                if tok.startswith("</"):
                    for k in range(len(stack) - 1, -1, -1):
                        if stack[k][0] == name:
                            del stack[k:]
                            break
                elif name not in VOID and not tok.endswith("/>"):
                    c = re.search(r'class="([^"]*)"', tok)
                    stack.append((name, set(c.group(1).split()) if c else set()))
            out.append(tok)
            prev = tok
            continue
        skip = any(cl & BOT_SKIP for _, cl in stack)
        if not skip:
            lead = prev.endswith("</svg>")  # đã có icon ngay trước (Khám phá ⟨icon⟩Ember →, nút Chat với ⟨icon⟩Daisy)
            def rep(mm, _lead=[lead]):
                at_start = not tok[:mm.start()].strip()
                if at_start and _lead[0]:
                    return mm.group(0)
                return BI + mm.group(0)
            new = re.sub(r"\b(Daisy|Ember)\b", rep, tok)
            # bọc cả đoạn chữ trong <span>: cha là flex/grid (summary, .steps li) thì chữ + icon vẫn là một khối, không tách cột
            tok = ("<span>%s</span>" % new) if new != tok else tok
        out.append(tok)
        prev = tok
    return "".join(out)


if __name__ == "__main__":
    for f, blocks in BLOCKS.items():
        p = ROOT / f
        s = p.read_text(encoding="utf-8")
        for name, frag in blocks.items():
            pat = re.compile(rf"<!-- gen:{name} -->.*?<!-- /gen:{name} -->", re.S)
            assert pat.search(s), (f, name)
            s = pat.sub(lambda m: f"<!-- gen:{name} -->\n{frag}\n<!-- /gen:{name} -->", s)
        if f == "h-chot/index.html":
            s = botify(s)
        p.write_text(s, encoding="utf-8")
        print(f, {k: v.count("<li>") for k, v in blocks.items()})
