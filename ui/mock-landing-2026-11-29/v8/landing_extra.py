"""Khoi moi cua landing v8 (Khanh duyet 04/12, bao cao docs/research/landing-v33-review-2026-12-04.md):
gia/goi dang tab, hoi dap ngan (gom ca rieng tu), keu goi cuoi trang, email ho tro o chan trang.
Cau hoi dap lay NGUYEN VAN tu build_legal.py (trang Hoi dap da duyet); 05/12: chu VI theo ban copy cua Khanh, assert chi con giu ban EN khop.
Cau chu moi (gia/goi, keu goi cuoi) la NHAP cho Khanh duyet nguyen van."""
import html
import pathlib

V8 = pathlib.Path(__file__).resolve().parent
LEGAL = (V8 / 'build_legal.py').read_text(encoding='utf-8')
FAQ_PAGE = 'TrueNest-hoi-dap.html'


def L(vi, en, tag='span', attrs=''):
    return '<%s data-l="vi"%s>%s</%s><%s data-l="en"%s>%s</%s>' % (tag, attrs, vi, tag, tag, attrs, en, tag)


def faq_item(qv, qe, av, ae):
    for s in (qe, ae):  # VI theo copy Khanh 05/12, khong con nguyen van trang Hoi dap
        assert s in LEGAL, ('cau hoi dap khong con khop build_legal.py', s[:60])
    return '<details><summary>%s</summary>%s</details>' % (L(qv, qe), L(av, ae, 'p'))


def faq(items, title):
    return ('<section class="faq"><div class="pg-w">' + L(*title, tag='h2')
            + '<div class="qa">' + ''.join(faq_item(*i) for i in items) + '</div>'
            + '<a class="all" href="%s">%s</a></div></section>' % (FAQ_PAGE, L('Xem tất cả câu hỏi thường gặp', 'See all questions')))


WHO = ('Hiện tại ai có thể sử dụng TrueNest?', 'Who can use TrueNest now?',
       'Trong giai đoạn này, TrueNest chỉ mở cho môi giới được mời. Ember chưa mở cho người thuê.',
       'For now TrueNest is open to invited agents only. Ember is not yet open to renters.')

FAQ_MG = [
    ('Sử dụng Daisy có cần cài đặt thêm ứng dụng không?', 'What do I need to install?',
     'Không. Bạn chỉ cần tài khoản Telegram để sử dụng Daisy.',
     'Just Telegram. Daisy\'s mini app opens inside Telegram; nothing else to install.'),
    ('Khách tôi tự tìm có bị tính phí giới thiệu không?', 'Do I pay a fee for clients I find myself?',
     'Không. Phí giới thiệu chỉ áp dụng đối với khách do TrueNest kết nối theo đúng điều khoản.',
     'No. The fee only applies to clients who reach you through TrueNest. Clients you find yourself, who do not come through TrueNest, carry no fee on any plan. A client TrueNest introduces carries the fee whichever home they take, including yours.'),
    # rieng tu gop vao hoi dap (Khanh 04/12)
    ('Kho căn công khai có hiển thị số điện thoại của tôi không?', 'Does the public list show my phone number?',
     'Không. Kho chỉ hiển thị giá, ảnh, thông số, bản đồ ở mức phường và tên công khai của bạn. Số điện thoại, Zalo, số nhà, tên đường và bài đăng gốc đều không được hiển thị.',
     'No. The list shows only price, photos, details, a ward-level map and your public name. Phone, Zalo, house number, street and the original post are never shown.'),
    ('Làm thế nào để gửi căn cho khách?', 'How do I send homes to a client?',
     'Bạn chọn tối đa 5 căn, Daisy sẽ tạo một trang giới thiệu căn bằng ngôn ngữ của khách. Trang hiển thị tên, số điện thoại và Zalo của bạn để khách liên hệ trực tiếp, và khách có thể đặt lịch xem ngay trên trang. Đường dẫn có hiệu lực trong 30 ngày.',
     'Pick up to 5 homes and Daisy makes a home page in the client\'s language. It shows your name, phone and Zalo so the client reaches you directly, and the client can book a viewing on the page. The link works for 30 days.'),
    ('Ai có thể sử dụng Daisy ở thời điểm hiện tại?', WHO[1],
     'TrueNest hiện đang mở dành cho các môi giới được mời tham gia giai đoạn thử nghiệm.', WHO[3]),
]
FAQ_KH = [
    ('Người đi thuê có mất phí sử dụng không?', 'Do renters pay anything?',
     'Không. TrueNest miễn phí dành cho người đi thuê.', 'No. TrueNest is free for renters.'),
    ('Khi nào môi giới nhận được số điện thoại của tôi?', 'When does an agent get my phone number?',
     'Số điện thoại của bạn chỉ được chia sẻ khi môi giới xác nhận giờ xem. Quy tắc này áp dụng khi bạn tìm nhà qua Ember và khi bạn xin xem căn từ kho căn công khai. Nếu bạn đặt lịch trên trang giới thiệu căn mà môi giới gửi riêng cho bạn, số bạn điền được lưu ngay nhưng chỉ hiện với môi giới khi họ xác nhận giờ xem; nếu bạn đã là khách của môi giới đó, họ thấy số ngay.',
     'Your number is shared only when the agent confirms a viewing time. This applies when you search through Ember and when you ask to view a home from the public list. If you book on a home page an agent sent you, the number you enter is saved at once but shown to the agent only when they confirm a time; if you are already that agent\'s client, they see it right away.'),
    ('Tôi có thể xóa hồ sơ của mình không?', 'Can I delete my profile?',
     'Được. Bạn dùng nút «Xóa hồ sơ của tôi» trong Ember. Họ tên, số điện thoại, tin nhắn và nhu cầu của bạn sẽ bị xóa, các yêu cầu đang mở được đóng lại. Thông tin môi giới đã nhận được ẩn danh; TrueNest chỉ giữ bản ghi ẩn danh về những lần đã chia sẻ liên hệ, làm căn cứ tính phí với môi giới.',
     'Yes, with "Delete my profile" in Ember. Your name, phone, messages and needs are deleted and open requests are closed. What agents received is anonymised; TrueNest keeps only an anonymous record of past introductions, which the agent fee is based on.'),
    ('Khi nào tôi có thể sử dụng Ember?', WHO[1],
     'Hiện tại Ember chưa mở cho người đi thuê.', WHO[3]),
]
# build_legal viet dau nhay kep thanh &quot; o mot vai cho? kiem ca hai dang
LEGAL = LEGAL + html.unescape(LEGAL).replace("\\'", "'")  # nguon viet \' trong chuoi Python

# ---- gia/goi dang tab (NHAP, cho Khanh duyet nguyen van). So lieu: db/settings.py, db/brokers.py, build_legal.py ----
for s in ('149.000 ₫', '14 ngày', '10 căn mới mỗi giờ', '500 ảnh mỗi ngày', '5 căn mỗi lần gửi', '30 căn mới mỗi giờ', '90 ngày', '30%'):
    assert s in LEGAL, s


def plan(pid, price, unit, rows, note, hidden):
    # dong ('#', vi, en) = tieu de nhom trong goi (Khanh 04/12: liet ke du tinh nang)
    li = ''.join('<li class="pg">%s</li>' % L(*r[1:]) if r[0] == '#' else '<li>%s</li>' % L(*r) for r in rows)
    return ('<div class="plan" id="%s" role="tabpanel"%s><p class="pr">%s%s</p><ul>%s</ul>%s</div>'
            % (pid, ' hidden' if hidden else '', price, unit, li, note))


PLANS = (
    '<section class="plans"><div class="pg-w">'
    + L('Bắt đầu miễn phí. Nâng cấp khi mở rộng quy mô.', 'Start free. Upgrade when you need to.', 'h2')
    + '<div class="ptabs" role="tablist">'
    + '<button class="ptab" type="button" role="tab" aria-selected="true" aria-controls="plan-free">%s</button>' % L('Miễn phí', 'Free')
    + '<button class="ptab" type="button" role="tab" aria-selected="false" aria-controls="plan-pre">Premium</button></div>'
    # DA DUYET nguyen van 04/12 (nhap lan 2; Khanh: "chua thay quan ly tin dang, trang chia se, bao dat lich"): kiem ke theo
    # db/gate.py FEATURE_TIER, db/trial.py, db/settings.py, db/send_rules.py, webapp/share_text.py, reminders/feat_notify.py
    + plan('plan-free', '0 ₫', '', [
        ('#', 'Quản lý tin đăng', 'Your listings'),
        ('Thêm căn bằng cách chuyển tiếp tin, dán bài, hoặc gửi qua nhóm Telegram, Zalo, WhatsApp. Daisy tự đọc giá, vị trí, ảnh', 'Add homes by forwarding a post, pasting it, or sending it through a Telegram group, Zalo or WhatsApp. Daisy reads the price, location and photos'),
        ('Danh sách căn có bộ lọc, trạng thái còn trống hoặc đã thuê, sửa nhanh', 'A home list with filters, available or rented status, quick edits'),
        ('Phát hiện căn trùng, chấm điểm tin, nhắc cập nhật tin cũ', 'Duplicate detection, listing quality score, reminders to refresh old posts'),
        ('Soạn tin tiếng Việt và tiếng Anh', 'Ready-made posts in Vietnamese and English'),
        ('Tối đa 10 căn mới mỗi giờ, 500 ảnh mỗi ngày', 'Up to 10 new homes an hour, 500 photos a day'),
        ('#', 'Khách', 'Clients'),
        ('Quản lý khách và nhu cầu, gợi ý căn hợp với từng khách', 'Clients and their needs, matching homes for each client'),
        ('Trang chia sẻ căn chuyên nghiệp: tối đa 5 căn mỗi lần, hiện theo ngôn ngữ của khách (Việt, Anh, Hàn, Trung, Nga), có bảng so sánh, bản đồ, nút gọi và đặt lịch xem', "A polished share page: up to 5 homes at a time, in the client's language (Vietnamese, English, Korean, Chinese, Russian), with a comparison table, map, call and booking buttons"),
        ('Báo ngay khi khách đặt lịch xem nhà trên trang chia sẻ', 'An alert as soon as a client books a viewing on the share page'),
        ('Nhắc theo dõi khách: chưa gửi căn, đã gửi chưa chọn, lâu chưa liên lạc', "Follow-up reminders: homes not sent yet, sent but not chosen, no contact for a while"),
        ('#', 'Lịch xem và giao dịch', 'Viewings and deals'),
        ('Lịch xem nhà, nhắc trước giờ xem, ghi kết quả từng căn', 'Viewing schedule, reminders before each viewing, an outcome for each home'),
        ('Ghi giao dịch và hoa hồng, Dashboard', 'Deal and commission log, Dashboard'),
        ('Bản tin việc trong ngày: sáng, trưa, tối', "Daily briefings: morning, noon and evening"),
        ('#', 'Liên môi giới', 'Other agents'),
        ('Thử liên môi giới: 3 lần đăng yêu cầu, 3 lần nhận yêu cầu', 'Try cross-agent requests: post 3, receive 3')], '', False)
    + plan('plan-pre', '149.000 ₫', L('/tháng', '/month', 'small'), [
        ('Bao gồm toàn bộ tính năng gói Miễn phí', 'Everything in Free, plus:'),
        ('Cảnh báo ngay khi có nguồn nhà mới phù hợp', 'Alerts when a new home matches a client'),
        ('Tìm kiếm bằng ngôn ngữ tự nhiên', 'Search in plain words'),
        ('Hỗ trợ thêm tiếng Trung, Hàn và Nga', 'Posts also in Chinese, Korean, Russian'),
        ('Mẫu tin nhắn gửi khách: mẫu có sẵn và mẫu tự soạn', 'Message templates for clients: ready-made and your own'),
        ('Liên môi giới không giới hạn: đăng yêu cầu và nhận yêu cầu', 'Unlimited cross-agent requests, posting and receiving'),
        ('Trang kho căn riêng mang tên bạn', 'Your own public home list page'),
        ('Tối đa 30 tin mới mỗi giờ', 'Up to 30 new homes an hour')],
        L('Thanh toán trước theo chu kỳ 30 ngày, không tự động gia hạn và không hoàn tiền cho kỳ đã thanh toán; mỗi tài khoản được dùng thử một lần trong 14 ngày.', '14-day trial. Paid ahead every 30 days, no auto-renewal.', 'p', ' class="pn"'), True)
    + L('Phí 30% tính trên hoa hồng thực nhận (không tính trên giá thuê) khi khách do TrueNest giới thiệu chốt hợp đồng trong vòng 90 ngày, áp dụng cho bất kỳ căn nào kể cả nguồn nhà của riêng bạn. Quy định này áp dụng cho cả hai gói và không tính đối với khách do bạn tự tìm. Trong giai đoạn thử nghiệm, TrueNest miễn khoản phí này. '
        '<a href="' + FAQ_PAGE + '#phi">Xem chi tiết quyền lợi và giới hạn các gói</a>',
        'A client TrueNest introduced who signs within 90 days: a 30% fee on your commission, on every plan. Not charged during the pilot. '
        '<a href="' + FAQ_PAGE + '#phi">Fee details</a>', 'p', ' class="fee"')
    + '</div></section>')

# ---- keu goi cuoi trang (NHAP; tieu de lay tu V3.3) ----
END_CTA = (
    '<section class="endcta"><div class="pg-w">'
    + L('Tinh gọn vận hành. Tập trung chốt giao dịch.', 'Less busywork. More time to close.', 'h2')
    + L('Quản lý nguồn nhà, khách hàng và lịch xem ngay trên Telegram cùng Daisy.', 'All you need is Telegram. Nothing else to install.', 'p')
    + '<a class="cta inv" href="%%(bot)s">%s</a>' % L('Chat với Daisy ngay', 'Chat with Daisy')
    + L('Hiện dành cho môi giới được mời tham gia thử nghiệm.', 'Currently for invited agents.', 'p', ' class="note"')
    + '</div></section>')

MG_BLOCKS = PLANS.replace('%', '%%') + faq(FAQ_MG, ('Câu hỏi thường gặp', 'Questions')).replace('%', '%%') + END_CTA
KH_BLOCKS = faq(FAQ_KH, ('Câu hỏi từ người đi thuê', 'Questions from renters'))
MAIL = '<a href="mailto:hotro@truenest.vn">hotro@truenest.vn</a>'


# ---- icon robot truoc moi chu Daisy/Ember trong chu cua trang (Khanh 04/12): chi sua phan chu, khong dung the/thuoc tinh/script ----
import re as _re
_BOT = '<i class="bot-i" aria-hidden="true"></i>'
_SKIP = _re.compile(r'(<script\b.*?</script>|<style\b.*?</style>|<title>.*?</title>|<[^>]+>)', _re.S)


def botify(h):
    parts = _SKIP.split(h)
    for i in range(0, len(parts), 2):  # phan chan = chu giua cac the
        parts[i] = _re.sub(r'(?<![\w-])(Daisy|Ember)\b', _BOT + r'\1', parts[i])
    return ''.join(parts)
