"""Khoi moi cua landing v8 (Khanh duyet 04/12, bao cao docs/research/landing-v33-review-2026-12-04.md):
gia/goi dang tab, hoi dap ngan (gom ca rieng tu), keu goi cuoi trang, email ho tro o chan trang.
Cau hoi dap lay NGUYEN VAN tu build_legal.py (trang Hoi dap da duyet); 05/12: chu VI theo ban copy cua Khanh, assert chi con giu ban EN khop.
Cau chu moi (gia/goi, keu goi cuoi) la NHAP cho Khanh duyet nguyen van."""
import html
import pathlib

V8 = pathlib.Path(__file__).resolve().parent
LEGAL = (V8 / 'build_legal.py').read_text(encoding='utf-8')
FAQ_PAGE = 'TrueNest-hoi-dap.html'
MAIL = '<a href="mailto:hotro@truenest.vn">hotro@truenest.vn</a>'


def L(vi, en, tag='span', attrs=''):
    return '<%s data-l="vi"%s>%s</%s><%s data-l="en"%s>%s</%s>' % (tag, attrs, vi, tag, tag, attrs, en, tag)


NEW_QA = ('Does TrueNest rent out homes itself?',)  # cau moi cua ban copy, trang Hoi dap khong co


def faq_item(qv, qe, av, ae):
    for s in () if qe in NEW_QA else (qe, ae):  # VI theo copy Khanh 05/12, khong con nguyen van trang Hoi dap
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
    ('TrueNest có trực tiếp cho thuê nhà không?', 'Does TrueNest rent out homes itself?', 'Không. TrueNest không phải là một bên tham gia hợp đồng thuê nhà.', 'No. TrueNest is not a party to the rental contract.'),
    ('Khi nào môi giới nhận được số điện thoại của tôi?', 'When does an agent get my phone number?',
     'Số điện thoại của bạn chỉ được chia sẻ khi môi giới xác nhận giờ xem. Quy tắc này áp dụng khi bạn tìm nhà qua Ember và khi bạn xin xem căn từ kho căn công khai. Nếu bạn đặt lịch trên trang giới thiệu căn mà môi giới gửi riêng cho bạn, số bạn điền được lưu ngay nhưng chỉ hiện với môi giới khi họ xác nhận giờ xem; nếu bạn đã là khách của môi giới đó, họ thấy số ngay.',
     'Your number is shared only when the agent confirms a viewing time. This applies when you search through Ember and when you ask to view a home from the public list. If you book on a home page an agent sent you, the number you enter is saved at once but shown to the agent only when they confirm a time; if you are already that agent\'s client, they see it right away.'),
    ('Tôi có thể xóa hồ sơ của mình không?', 'Can I delete my profile?',
     'Được. Bạn chọn «Xóa hồ sơ của tôi» trong Ember để xóa họ tên, số điện thoại, tin nhắn và nhu cầu, đồng thời đóng các yêu cầu đang mở. Dữ liệu chia sẻ liên hệ liên quan sẽ được ẩn danh hóa; TrueNest chỉ giữ bản ghi ẩn danh làm căn cứ đối soát phí với môi giới.',
     'Yes, with "Delete my profile" in Ember. Your name, phone, messages and needs are deleted and open requests are closed. What agents received is anonymised; TrueNest keeps only an anonymous record of past introductions, which the agent fee is based on.'),
    ('Khi nào tôi có thể sử dụng Ember?', WHO[1],
     'Hiện tại Ember chưa mở cho người đi thuê.', WHO[3]),
]
# build_legal viet dau nhay kep thanh &quot; o mot vai cho? kiem ca hai dang
LEGAL = LEGAL + html.unescape(LEGAL).replace("\\'", "'")  # nguon viet \' trong chuoi Python

# ---- gia/goi dang tab (NHAP, cho Khanh duyet nguyen van). So lieu: db/settings.py, db/brokers.py, build_legal.py ----
for s in ('149.000 ₫', '14 ngày', '10 căn mới mỗi giờ', '500 ảnh mỗi ngày', '5 căn mỗi lần gửi', '30 căn mới mỗi giờ', '90 ngày', '30%'):
    assert s in LEGAL, s


def plan(pid, price, unit, rows, note, hidden, desc=''):
    # dong ('#', vi, en) = tieu de nhom trong goi (Khanh 04/12: liet ke du tinh nang)
    li = ''.join('<li class="pg">%s</li>' % L(*r[1:]) if r[0] == '#' else '<li>%s</li>' % L(*r) for r in rows)
    return ('<div class="plan" id="%s" role="tabpanel"%s><p class="pr">%s%s</p>%s<ul>%s</ul>%s</div>'
            % (pid, ' hidden' if hidden else '', price, unit, desc, li, note))


PLANS = (
    '<section class="plans" id="mg-plans"><div class="pg-w">'
    + L('Bắt đầu miễn phí. Nâng cấp khi mở rộng quy mô.', 'Start free. Upgrade when you need to.', 'h2')
    + '<div class="ptabs" role="tablist">'
    + '<button class="ptab" type="button" role="tab" aria-selected="true" aria-controls="plan-free">%s</button>' % L('Miễn phí', 'Free')
    + '<button class="ptab" type="button" role="tab" aria-selected="false" aria-controls="plan-pre">Premium</button></div>'
    # DA DUYET nguyen van 04/12 (nhap lan 2; Khanh: "chua thay quan ly tin dang, trang chia se, bao dat lich"): kiem ke theo
    # db/gate.py FEATURE_TIER, db/trial.py, db/settings.py, db/send_rules.py, webapp/share_text.py, reminders/feat_notify.py
    + plan('plan-free', '0 ₫', '', [
        ('#', 'Quản lý tin đăng', 'Your listings'),
        ('Thêm căn bằng cách chuyển tiếp tin, dán bài hoặc gửi qua nhóm Telegram, Zalo, WhatsApp. Daisy tự đọc giá thuê, vị trí, hình ảnh và chi tiết căn nhà.', 'Add homes by forwarding a post, pasting it, or sending it through a Telegram group, Zalo or WhatsApp. Daisy reads the price, location and photos'),
        ('Danh sách căn có bộ lọc theo tình trạng trống hoặc đã thuê, hỗ trợ cập nhật nhanh.', 'A home list with filters, available or rented status, quick edits'),
        ('Phát hiện căn trùng, chấm điểm tin, nhắc cập nhật tin cũ', 'Duplicate detection, listing quality score, reminders to refresh old posts'),
        ('Soạn tin tiếng Việt và tiếng Anh', 'Ready-made posts in Vietnamese and English'),
        ('Tối đa 10 tin mới mỗi giờ', 'Up to 10 new listings per hour'),
        ('#', 'Khách', 'Clients'),
        ('Lưu thông tin khách thuê và tiêu chí tìm nhà', 'Save renter details and search criteria'),
        ('Chọn căn phù hợp và gửi trang giới thiệu cho khách', 'Shortlist and share homes with clients'),
        ('Quản lý khách và nhu cầu, gợi ý căn hợp với từng khách', 'Clients and their needs, matching homes for each client'),
        ('Trang giới thiệu căn chuyên nghiệp: tối đa 5 căn mỗi lần, hiện theo ngôn ngữ của khách (Việt, Anh, Hàn, Trung, Nga), có bảng so sánh, bản đồ, nút gọi và đặt lịch xem', "A polished share page: up to 5 homes at a time, in the client's language (Vietnamese, English, Korean, Chinese, Russian), with a comparison table, map, call and booking buttons"),
        ('Báo ngay khi khách đặt lịch xem nhà trên trang giới thiệu căn', 'An alert as soon as a client books a viewing on the share page'),
        ('Nhắc theo dõi khách: chưa gửi căn, đã gửi chưa chọn, lâu chưa liên lạc', "Follow-up reminders: homes not sent yet, sent but not chosen, no contact for a while"),
        ('#', 'Lịch xem và giao dịch', 'Viewings and deals'),
        ('Lịch xem nhà, nhắc trước giờ xem, ghi kết quả từng căn', 'Viewing schedule, reminders before each viewing, an outcome for each home'),
        ('Ghi giao dịch và hoa hồng, Dashboard', 'Deal and commission log, Dashboard'),
        ('Bản tin việc trong ngày: sáng, trưa, tối', "Daily briefings: morning, noon and evening"),
        ('#', 'Liên môi giới', 'Other agents'),
        ('Thử liên môi giới: 3 lần đăng yêu cầu, 3 lần nhận yêu cầu', 'Try cross-agent requests: post 3, receive 3')], '', False,
           L('Không giới hạn tổng số tin quản lý. Tối đa 500 ảnh mỗi ngày và 5 căn mỗi lần chia sẻ.', 'No limit on the total number of listings you manage. Up to 500 photos per day and 5 homes per share.', 'p', ' class="pn"'))
    + plan('plan-pre', '149.000 ₫', L('/tháng', '/month', 'small'), [
        ('Bao gồm toàn bộ tính năng gói Miễn phí', 'Everything in Free, plus:'),
        ('Được báo khách mới trước (vài giây)', 'Get new renter alerts first (a few seconds earlier)'),
        ('Cảnh báo ngay khi có nguồn nhà mới phù hợp', 'Alerts when a new home matches a client'),
        ('Tìm kiếm bằng ngôn ngữ tự nhiên', 'Search in plain words'),
        ('Hỗ trợ thêm tiếng Trung, Hàn và Nga', 'Posts also in Chinese, Korean, Russian'),
        ('Kết nối môi giới và tùy chỉnh mẫu tin nhắn', 'Agent network and custom message templates'),
        ('Mẫu tin nhắn gửi khách: mẫu có sẵn và mẫu tự soạn', 'Message templates for clients: ready-made and your own'),
        ('Liên môi giới không giới hạn: đăng yêu cầu và nhận yêu cầu', 'Unlimited cross-agent requests, posting and receiving'),
        ('Trang Môi giới cá nhân mang tên bạn', 'Your own public personal agent page'),
        ('Tối đa 30 tin mới mỗi giờ', 'Up to 30 new homes an hour')],
        L('Thanh toán trước theo chu kỳ 30 ngày, không tự động gia hạn và không hoàn tiền cho kỳ đã thanh toán; mỗi tài khoản được dùng thử một lần trong 14 ngày.', '14-day trial. Paid ahead every 30 days, no auto-renewal.', 'p', ' class="pn"'), True)
    + '<p class="fee"><b>%s</b></p>' % L('Phí giới thiệu khách', 'Client referral fee')
    + L('Phí 30% tính trên hoa hồng thực nhận (không tính trên giá thuê) khi khách do TrueNest giới thiệu chốt hợp đồng trong vòng 90 ngày, áp dụng cho bất kỳ căn nào kể cả nguồn nhà của riêng bạn. Quy định này áp dụng cho cả hai gói và không tính đối với khách do bạn tự tìm. Trong giai đoạn thử nghiệm, TrueNest miễn khoản phí này.',
        'A client TrueNest introduced who signs within 90 days: a 30% fee on your commission, on every plan. Not charged during the pilot.', 'p', ' class="fee"')
    + L('<a href="TrueNest-dieu-khoan.html#goi">Xem chi tiết quyền lợi và giới hạn các gói</a>',
        '<a href="TrueNest-dieu-khoan.html#goi">See plan benefits and limits</a>', 'p', ' class="fee"')
    + '</div></section>')

# ---- keu goi cuoi trang (NHAP; tieu de lay tu V3.3) ----
END_CTA = (
    '<section class="endcta"><div class="pg-w">'
    + L('Tinh gọn vận hành. Tập trung chốt giao dịch.', 'Less busywork. More time to close.', 'h2')
    + L('Quản lý nguồn nhà, khách hàng và lịch xem ngay trên Telegram cùng Daisy.', 'All you need is Telegram. Nothing else to install.', 'p')
    + '<a class="cta inv" href="%%(bot)s">%s</a>' % L('Chat với Daisy ngay', 'Chat with Daisy')
    + L('Hiện dành cho môi giới được mời tham gia thử nghiệm.', 'Currently for invited agents.', 'p', ' class="note"')
    + '</div></section>')

# ---- 05/12 (Khanh): them cac muc cua ban copy chua co tren trang; dung lai .stats/.stt/.mlines/.fee/.phase ----
def cards(title, items, link=None, accents=("blue", "green", "teal", "purple")):
    li = ''.join('<li style="--a:var(--acc-%s)"><h3>%s</h3>%s</li>' % (a, L(t, te), L(x, xe, 'p'))
                 for a, (t, te, x, xe) in zip(accents, items))
    more = '<p class="fee"><a href="%s">%s</a></p>' % (link[0], L(*link[1])) if link else ''
    return ('<section class="stats"><div class="pg-w"><div class="stt">' + L(*title, tag='h2')
            + '<ul class="mlines">' + li + '</ul>' + more + '</div></div></section>')


CORE = cards(('Trợ lý vận hành tối ưu cho công việc mỗi ngày.', 'An operations assistant built for your daily work.'), [('Quản lý nguồn nhà tập trung', 'Your listings in one place', 'Quản lý tập trung nguồn nhà, tự động phát hiện tin trùng và nhắc xác thực thông tin định kỳ.', 'Manage all your homes in one place, with automatic duplicate detection and regular reminders to reconfirm details.'), ('Đối chiếu nhu cầu tự động', 'Automatic needs matching', 'Khớp tiêu chí của khách thuê với danh sách nhà bạn đang quản lý theo thời gian thực.', 'Match renter criteria against the homes you manage, in real time.'), ('Giao tiếp đa ngôn ngữ', 'Multilingual communication', 'Chia sẻ thông tin căn nhà bằng chính ngôn ngữ của từng khách hàng.', "Share home details in each client's own language."), ('Điều phối lịch hẹn thông minh', 'Smart viewing coordination', 'Sắp xếp lịch xem, ghi nhận phản hồi và theo dõi xuyên suốt tiến độ giao dịch.', 'Arrange viewings, record feedback and follow each deal all the way through.')])
PRIVACY_MG = cards(('Chia sẻ thông tin có kiểm soát, bảo mật dữ liệu liên hệ.', 'Controlled sharing, protected contact details.'), [('Danh sách nhà cho thuê công khai', 'Public rental list', 'Hiển thị giá thuê, hình ảnh, thông tin căn nhà và vị trí ở cấp độ phường; ẩn hoàn toàn số điện thoại, Zalo và địa chỉ chi tiết. Bạn chọn căn nào được hiển thị và có thể thay đổi bất cứ lúc nào ngay trong ứng dụng.', 'Shows rent, photos, home details and a ward-level location; phone numbers, Zalo and the exact address are fully hidden. You choose which homes are shown and can change this at any time right in the app.'), ('Trang giới thiệu nhà gửi riêng', 'Private home page', 'Khách hàng xem thông tin chi tiết và liên hệ trực tiếp với bạn qua đường dẫn riêng tư. Đường dẫn có hiệu lực trong vòng 30 ngày.', 'Clients see the full details and contact you directly through a private link. The link is valid for 30 days.')], ('TrueNest-dieu-khoan.html#du-lieu', ('Tìm hiểu quy định về dữ liệu và quyền riêng tư', 'Read our data and privacy rules')))
BENEFITS_KH = cards(('Trải nghiệm tìm nhà mạch lạc, không phải bắt đầu lại từ đầu.', 'A seamless home search, without starting over.'), [('Chia sẻ một lần', 'Share once', 'Mô tả tiêu chí tìm nhà bằng ngôn ngữ bạn quen dùng.', 'Describe what you are looking for in the language you are used to.'), ('So sánh trực quan', 'Compare visually', 'Xem đầy đủ thông số và đối chiếu các căn được đề xuất.', 'See full details and compare the suggested homes.'), ('Chủ động lịch xem', 'Viewings on your terms', 'Lựa chọn khung giờ phù hợp và theo dõi toàn bộ lịch hẹn.', 'Pick the times that suit you and follow every viewing.')])
PRIVACY_KH = cards(('Khi nào thông tin liên hệ của bạn được chia sẻ?', 'When is your contact information shared?'), [('Qua danh sách nhà cho thuê công khai', 'Through the public rental list', 'Số điện thoại của bạn chỉ được chia sẻ với môi giới sau khi họ xác nhận giờ xem.', 'Your phone number is shared with an agent only after they confirm a viewing time.'), ('Qua trang giới thiệu căn được gửi riêng', 'Through a home page sent to you privately', 'Khi bạn đặt lịch trên trang giới thiệu căn do môi giới gửi riêng, số điện thoại được ghi nhận và chỉ hiển thị cho môi giới sau khi họ xác nhận giờ xem (hoặc hiển thị ngay nếu bạn đã là khách của môi giới đó).', 'When you book on a home page an agent sent you privately, your phone number is recorded and shown to that agent only after they confirm a viewing time (or right away if you are already a client of that agent).')], ('TrueNest-dieu-khoan.html#du-lieu', ('Xem điều khoản về dữ liệu', 'See the data terms')))


def footer(daisy, ember, path, feat, plans):
    """chan trang 3 cot (muc Footer cua ban copy); ember=None: trang nguoi thue, khong tu lien ket"""
    em = L('Ember — Dành cho người thuê (sắp ra mắt)', 'Ember (coming soon)')
    a = lambda href, vi, en: '<a href="%s">%s</a>' % (href, L(vi, en))
    col = lambda head, *rows: '<div class="fcol">' + L(*head, tag='span', attrs=' class="phase"') + ''.join(rows) + '</div>'
    return ('<footer class="ft"><div class="pg-w"><b>TrueNest</b><span>' + L('Đà Nẵng, Việt Nam · 2026', 'Da Nang, 2026') + '</span>'
            + L('Kết nối môi giới và người thuê. Tối ưu hóa hành trình tìm và cho thuê bất động sản.', 'Connecting agents and renters. A better journey for finding and leasing property.', 'p', ' class="ftag"')
            + col(('Sản phẩm', 'Product'), a(daisy, 'Daisy — Dành cho môi giới', 'Daisy'), '<a href="%s">%s</a>' % (ember, em) if ember else '<span>%s</span>' % em)
            + col(('Tìm hiểu', 'Learn'), a(path, *('Cách hoạt động', 'How it works')), a(feat, *('Tính năng', 'Features')), a(plans, *('Gói dịch vụ', 'Plans')))
            + col(('Hỗ trợ & pháp lý', 'Support & legal'), a(FAQ_PAGE, 'Câu hỏi thường gặp', 'FAQ'), a('TrueNest-dieu-khoan.html', 'Điều khoản sử dụng', 'Terms'), MAIL)
            + '</div></footer>')


MG_BLOCKS = PRIVACY_MG.replace('%', '%%') + PLANS.replace('%', '%%') + faq(FAQ_MG, ('Câu hỏi thường gặp', 'Questions')).replace('%', '%%') + END_CTA
KH_BLOCKS = PRIVACY_KH + faq(FAQ_KH, ('Câu hỏi từ người đi thuê', 'Questions from renters'))


# ---- icon robot truoc moi chu Daisy/Ember trong chu cua trang (Khanh 04/12): chi sua phan chu, khong dung the/thuoc tinh/script ----
import re as _re
_BOT = '<i class="bot-i" aria-hidden="true"></i>'
_SKIP = _re.compile(r'(<script\b.*?</script>|<style\b.*?</style>|<title>.*?</title>|<[^>]+>)', _re.S)


def botify(h):
    parts = _SKIP.split(h)
    for i in range(0, len(parts), 2):  # phan chan = chu giua cac the
        parts[i] = _re.sub(r'(?<![\w-])(Daisy|Ember)\b', _BOT + r'\1', parts[i])
    return ''.join(parts)
