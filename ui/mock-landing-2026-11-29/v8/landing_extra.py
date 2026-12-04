"""Khoi moi cua landing v8 (Khanh duyet 04/12, bao cao docs/research/landing-v33-review-2026-12-04.md):
gia/goi dang tab, hoi dap ngan (gom ca rieng tu), keu goi cuoi trang, email ho tro o chan trang.
Cau hoi dap lay NGUYEN VAN tu build_legal.py (trang Hoi dap da duyet) - assert ben duoi giu hai noi khop nhau.
Cau chu moi (gia/goi, keu goi cuoi) la NHAP cho Khanh duyet nguyen van."""
import html
import pathlib

V8 = pathlib.Path(__file__).resolve().parent
LEGAL = (V8 / 'build_legal.py').read_text(encoding='utf-8')
FAQ_PAGE = 'TrueNest-hoi-dap.html'


def L(vi, en, tag='span', attrs=''):
    return '<%s data-l="vi"%s>%s</%s><%s data-l="en"%s>%s</%s>' % (tag, attrs, vi, tag, tag, attrs, en, tag)


def faq_item(qv, qe, av, ae):
    for s in (qv, qe, av, ae):
        assert s in LEGAL, ('cau hoi dap khong con khop build_legal.py', s[:60])
    return '<details><summary>%s</summary>%s</details>' % (L(qv, qe), L(av, ae, 'p'))


def faq(items, title):
    return ('<section class="faq"><div class="pg-w">' + L(*title, tag='h2')
            + '<div class="qa">' + ''.join(faq_item(*i) for i in items) + '</div>'
            + '<a class="all" href="%s">%s</a></div></section>' % (FAQ_PAGE, L('Xem tất cả câu hỏi', 'See all questions')))


WHO = ('Hiện tại ai có thể sử dụng TrueNest?', 'Who can use TrueNest now?',
       'Trong giai đoạn này, TrueNest chỉ mở cho môi giới được mời. Ember chưa mở cho người thuê.',
       'For now TrueNest is open to invited agents only. Ember is not yet open to renters.')

FAQ_MG = [
    ('Tôi cần cài đặt những gì?', 'What do I need to install?',
     'Bạn chỉ cần Telegram. Mini app của Daisy mở ngay trong Telegram, không cần cài thêm ứng dụng nào.',
     'Just Telegram. Daisy\'s mini app opens inside Telegram; nothing else to install.'),
    ('Tôi có phải trả phí đối với khách do mình tự tìm không?', 'Do I pay a fee for clients I find myself?',
     'Không. Phí chỉ áp dụng cho khách đến với bạn qua TrueNest. Khách bạn tự tìm và không đến qua TrueNest thì không tính phí, ở mọi gói. Riêng khách do TrueNest giới thiệu thì vẫn tính phí dù chốt căn nào, kể cả căn của bạn.',
     'No. The fee only applies to clients who reach you through TrueNest. Clients you find yourself, who do not come through TrueNest, carry no fee on any plan. A client TrueNest introduces carries the fee whichever home they take, including yours.'),
    # rieng tu gop vao hoi dap (Khanh 04/12)
    ('Kho căn công khai có hiển thị số điện thoại của tôi không?', 'Does the public list show my phone number?',
     'Không. Kho chỉ hiển thị giá, ảnh, thông số, bản đồ ở mức phường và tên công khai của bạn. Số điện thoại, Zalo, số nhà, tên đường và bài đăng gốc đều không được hiển thị.',
     'No. The list shows only price, photos, details, a ward-level map and your public name. Phone, Zalo, house number, street and the original post are never shown.'),
    ('Làm thế nào để gửi căn cho khách?', 'How do I send homes to a client?',
     'Bạn chọn tối đa 5 căn, Daisy sẽ tạo một trang giới thiệu căn bằng ngôn ngữ của khách. Trang hiển thị tên, số điện thoại và Zalo của bạn để khách liên hệ trực tiếp, và khách có thể đặt lịch xem ngay trên trang. Đường dẫn có hiệu lực trong 30 ngày.',
     'Pick up to 5 homes and Daisy makes a home page in the client\'s language. It shows your name, phone and Zalo so the client reaches you directly, and the client can book a viewing on the page. The link works for 30 days.'),
    WHO,
]
FAQ_KH = [
    ('Người thuê có phải trả phí không?', 'Do renters pay anything?',
     'Không. Người thuê sử dụng TrueNest miễn phí.', 'No. TrueNest is free for renters.'),
    ('Khi nào môi giới nhận được số điện thoại của tôi?', 'When does an agent get my phone number?',
     'Số điện thoại của bạn chỉ được chia sẻ khi môi giới xác nhận giờ xem. Quy tắc này áp dụng khi bạn tìm nhà qua Ember và khi bạn xin xem căn từ kho căn công khai. Nếu bạn đặt lịch trên trang giới thiệu căn mà môi giới gửi riêng cho bạn, số bạn điền được lưu ngay nhưng chỉ hiện với môi giới khi họ xác nhận giờ xem; nếu bạn đã là khách của môi giới đó, họ thấy số ngay.',
     'Your number is shared only when the agent confirms a viewing time. This applies when you search through Ember and when you ask to view a home from the public list. If you book on a home page an agent sent you, the number you enter is saved at once but shown to the agent only when they confirm a time; if you are already that agent\'s client, they see it right away.'),
    ('Tôi có thể xóa hồ sơ của mình không?', 'Can I delete my profile?',
     'Được. Bạn dùng nút «Xóa hồ sơ của tôi» trong Ember. Họ tên, số điện thoại, tin nhắn và nhu cầu của bạn sẽ bị xóa, các yêu cầu đang mở được đóng lại. Thông tin môi giới đã nhận được ẩn danh; TrueNest chỉ giữ bản ghi ẩn danh về những lần đã chia sẻ liên hệ, làm căn cứ tính phí với môi giới.',
     'Yes, with "Delete my profile" in Ember. Your name, phone, messages and needs are deleted and open requests are closed. What agents received is anonymised; TrueNest keeps only an anonymous record of past introductions, which the agent fee is based on.'),
    WHO,
]
# build_legal viet dau nhay kep thanh &quot; o mot vai cho? kiem ca hai dang
LEGAL = LEGAL + html.unescape(LEGAL).replace("\\'", "'")  # nguon viet \' trong chuoi Python

# ---- gia/goi dang tab (NHAP, cho Khanh duyet nguyen van). So lieu: db/settings.py, db/brokers.py, build_legal.py ----
for s in ('149.000 ₫', '14 ngày', '10 căn mới mỗi giờ', '500 ảnh mỗi ngày', '5 căn mỗi lần gửi', '30 căn mới mỗi giờ', '90 ngày', '30%'):
    assert s in LEGAL, s


def plan(pid, price, unit, rows, note, hidden):
    return ('<div class="plan" id="%s" role="tabpanel"%s><p class="pr">%s%s</p><ul>%s</ul>%s</div>'
            % (pid, ' hidden' if hidden else '', price, unit, ''.join('<li>%s</li>' % L(*r) for r in rows), note))


PLANS = (
    '<section class="plans"><div class="pg-w">'
    + L('Bắt đầu miễn phí. Nâng cấp khi cần.', 'Start free. Upgrade when you need to.', 'h2')
    + '<div class="ptabs" role="tablist">'
    + '<button class="ptab" type="button" role="tab" aria-selected="true" aria-controls="plan-free">%s</button>' % L('Miễn phí', 'Free')
    + '<button class="ptab" type="button" role="tab" aria-selected="false" aria-controls="plan-pre">Premium</button></div>'
    + plan('plan-free', '0 ₫', '', [
        ('Không giới hạn số tin đăng và số lần gửi khách', 'No limit on posts or on sending to clients'),
        ('Tối đa 10 căn mới mỗi giờ, 500 ảnh mỗi ngày, 5 căn mỗi lần gửi', 'Up to 10 new homes an hour, 500 photos a day, 5 homes per send'),
        ('Bài đăng tiếng Việt và tiếng Anh', 'Posts in Vietnamese and English')], '', False)
    + plan('plan-pre', '149.000 ₫', L('/tháng', '/month', 'small'), [
        ('Báo khi có căn mới hợp khách', 'Alerts when a new home matches a client'),
        ('Tìm căn bằng câu nói thường', 'Search in plain words'),
        ('Bài đăng thêm tiếng Trung, Hàn, Nga', 'Posts also in Chinese, Korean, Russian'),
        ('Đăng yêu cầu liên môi giới, mẫu tin riêng, 30 căn mới mỗi giờ', 'Cross-agent requests, your own templates, 30 new homes an hour')],
        L('Dùng thử 14 ngày. Trả trước mỗi 30 ngày, không tự gia hạn.', '14-day trial. Paid ahead every 30 days, no auto-renewal.', 'p', ' class="pn"'), True)
    + L('Khách do TrueNest giới thiệu chốt thuê trong 90 ngày: phí 30% trên hoa hồng, ở mọi gói. Giai đoạn thử nghiệm chưa thu. '
        '<a href="' + FAQ_PAGE + '#phi">Chi tiết phí</a>',
        'A client TrueNest introduced who signs within 90 days: a 30% fee on your commission, on every plan. Not charged during the pilot. '
        '<a href="' + FAQ_PAGE + '#phi">Fee details</a>', 'p', ' class="fee"')
    + '</div></section>')

# ---- keu goi cuoi trang (NHAP; tieu de lay tu V3.3) ----
END_CTA = (
    '<section class="endcta"><div class="pg-w">'
    + L('Bớt việc mỗi ngày. Thêm thời gian chốt khách.', 'Less busywork. More time to close.', 'h2')
    + L('Chỉ cần Telegram, không cài thêm ứng dụng.', 'All you need is Telegram. Nothing else to install.', 'p')
    + '<a class="cta inv" href="%%(bot)s">%s</a>' % L('Bắt đầu trên Telegram', 'Start on Telegram')
    + L('Hiện dành cho môi giới được mời.', 'Currently for invited agents.', 'p', ' class="note"')
    + '</div></section>')

MG_BLOCKS = PLANS.replace('%', '%%') + faq(FAQ_MG, ('Câu hỏi thường gặp', 'Questions')).replace('%', '%%') + END_CTA
KH_BLOCKS = faq(FAQ_KH, ('Câu hỏi của người thuê', 'Questions from renters'))
MAIL = '<a href="mailto:hotro@truenest.vn">hotro@truenest.vn</a>'
