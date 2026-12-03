"""Hai trang di kem landing v8 (chu du an 03/12): Dieu khoan su dung + Cau hoi thuong gap, vi + en theo nut ngon ngu
cua landing (data-lang, ?lang=en), cung token mau + 3 phong tu luu nhung san (lay tu v5 giong build_v8.py).

Noi dung lay tu hanh vi that cua code (nguon ghi canh tung muc). Cho code khong tra loi duoc (phap ly, thoi han luu,
lien he...) de o [CAN KHANH], khong tu dat dieu khoan. Moi cau chu phai duoc Khanh duyet nguyen van truoc khi gop.
Khong CDN, khong API key, khong URL ky (assert o cuoi).
Ra: TrueNest-dieu-khoan.html, TrueNest-hoi-dap.html"""
import pathlib, re, sys
sys.stdout.reconfigure(encoding='utf-8')

V8 = pathlib.Path(__file__).resolve().parent
LAND = V8.parent; REPO = LAND.parent.parent
src = (LAND / 'v5' / 'TrueNest-gioi-thieu-v5.html').read_text(encoding='utf-8')
styles = re.findall(r'<style>(.*?)</style>', src[:src.index('<body')], flags=re.S)
TOKENS = styles[0]; assert '--b-bg' in TOKENS and 'data-palette="cl"' in TOKENS
FONTS = '\n'.join(re.findall(r'@font-face\{[^}]*\}', styles[1])); assert FONTS.count('@font-face') >= 3
css = (V8 / 'legal.css').read_text(encoding='utf-8')
assert not re.search(r'#[0-9a-fA-F]{3,8}\b', css), 'ma hex ngoai tokens'

# --- so lieu that (mac dinh trong code; gia tri prod nam trong DB, xem muc CAN KHANH ve phi) ---
# db/settings.py: TRUENEST_FEE_RATE 0.30, TRUENEST_FEE_WINDOW_DAYS 90, PREMIUM_PRICE_VND 149000, PERSONAL_TRIAL_DAYS 14,
# LISTING_RATE_FREE/PREMIUM_PER_HOUR 10/30, PHOTO_DAILY_CAP 500, SEND_MAX_LISTINGS 5,
# BROADCAST_DAILY/WEEKLY_LIMIT 3/10, BROADCAST_COOLDOWN_HOURS 6; db/deals.py DEBT_GRACE_DAYS 7; db/share.py SHARE_TTL_DAYS 30
RATE, WIN, GRACE, TTL = '30%', 90, 7, 30
BT = (REPO / 'db' / 'broker_terms.py').read_text(encoding='utf-8')
# dieu khoan phi 7 dieu = nguyen van db/broker_terms.py articles() (Khanh duyet 01/12, ban 2026-12-01); kiem khong lech
for frag in ('«Khách TrueNest» là khách tìm đến môi giới qua hệ thống TrueNest.', 'Giao dịch chốt sau {win} ngày thì không tính phí.',
             'Khoản phí được tính là đã trả khi TrueNest xác nhận bill.', 'Anh/chị xem lại điều khoản bất cứ lúc nào trong Cài đặt.'):
    assert frag in BT, 'dieu khoan phi trong code da doi: ' + frag

BOT_MG = 'https://t.me/truenest_assistant_stagingbot'  # giong build_v8.py (ban thu); doi sang bot that khi len prod
LANDING = 'TrueNest-landing-v8.html'; TERMS = 'TrueNest-dieu-khoan.html'; FAQ = 'TrueNest-hoi-dap.html'


def L(vi, en, tag='span', attrs=''):
    return '<%s data-l="vi"%s>%s</%s><%s data-l="en"%s>%s</%s>' % (tag, attrs, vi, tag, tag, attrs, en, tag)


TODO = []  # danh sach o can Khanh dien, in ra cuoi


def K(vi, en=None):
    """O trong danh dau [CAN KHANH]: chu ghi dieu can Khanh quyet."""
    TODO.append(vi)
    return L('[CẦN KHANH: %s]' % vi, '[NEEDS KHANH: %s]' % (en or vi), 'span', ' class="todo"')


def P(vi, en):
    return L(vi, en, 'p')


def UL(items):
    return '<ul>' + ''.join('<li>%s</li>' % L(v, e) for v, e in items) + '</ul>'


def page(name, title_vi, title_en, kick_vi, kick_en, lede_vi, lede_en, upd_vi, upd_en, body, cur):
    head_js = ("(function(){var d=document.documentElement,q=new URLSearchParams(location.search);"
               "d.setAttribute('data-scheme',q.get('scheme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'));"
               "d.setAttribute('data-lang',q.get('lang')==='en'?'en':'vi');})();")
    # giu ?lang/?scheme khi bam qua lai giua landing va hai trang nay
    foot_js = ("(function(){var d=document.documentElement;"
               "document.getElementById('langBtn').onclick=function(){d.setAttribute('data-lang',d.getAttribute('data-lang')==='en'?'vi':'en');};"
               "document.getElementById('schemeBtn').onclick=function(){d.setAttribute('data-scheme',d.getAttribute('data-scheme')==='dark'?'light':'dark');};"
               "[].forEach.call(document.querySelectorAll('a[data-keep]'),function(a){a.addEventListener('click',function(){"
               "var h=a.getAttribute('href'),i=h.indexOf('#'),b=i<0?h:h.slice(0,i),t=i<0?'':h.slice(i);"
               "if(d.getAttribute('data-lang')==='en')a.href=b+'?lang=en'+t;});});})();")
    hd = ('<header class="pg-hd"><a class="brand" href="%s" data-keep>TrueNest</a><div class="ctl">'
          '<button class="pg-tg" id="langBtn" type="button" aria-label="Language / Ngôn ngữ"><span data-l="vi">English</span><span data-l="en">Tiếng Việt</span></button>'
          '<button class="pg-tg" id="schemeBtn" type="button" aria-label="Sáng / Tối"><span data-l="vi">Nền tối</span><span data-l="en">Dark</span></button>'
          '<a class="pg-go" href="%s">%s</a></div></header>' % (LANDING, BOT_MG, L('Mở Daisy', 'Open Daisy')))
    hero = ('<section class="lg-hero"><div class="pg-w">' + L(kick_vi, kick_en, 'span', ' class="kick"') + L(title_vi, title_en, 'h1')
            + L(lede_vi, lede_en, 'p') + L(upd_vi, upd_en, 'p', ' class="upd"') + '</div></section>')
    cur_attr = lambda n: ' aria-current="page"' if n == cur else ''
    ft = ('<footer class="ft"><div class="pg-w"><b>TrueNest</b><span>' + L('Đà Nẵng, 2026', 'Da Nang, 2026') + '</span>'
          '<a href="%s" data-keep>%s</a><a href="%s" data-keep%s>%s</a><a href="%s" data-keep%s>%s</a><a href="%s">Daisy</a></div></footer>'
          % (LANDING, L('Trang chủ', 'Home'), TERMS, cur_attr('terms'), L('Điều khoản', 'Terms'),
             FAQ, cur_attr('faq'), L('Câu hỏi thường gặp', 'FAQ'), BOT_MG))
    html = ('<!doctype html><html lang="vi" data-palette="cl"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<title>TrueNest · %s</title><script>%s</script><style>%s\n%s\n%s</style></head><body>%s<main id="top">%s%s</main>%s'
            '<script>%s</script></body></html>' % (title_vi, head_js, TOKENS, FONTS, css, hd, hero, body, ft, foot_js))
    assert not re.search(r'https?://(?!t\.me/)', html.replace('http://www.w3.org/2000/svg', '')), 'link ngoai / CDN'
    assert not re.search(r'AIza[0-9A-Za-z_-]{20,}|signature=|key=', html), 'key / URL ky'
    (V8 / name).write_text(html, encoding='utf-8')
    print(V8 / name, round((V8 / name).stat().st_size / 1e3), 'KB')


# ======================= DIEU KHOAN =======================
ACC = ['orange', 'blue', 'green', 'purple', 'teal', 'red']
T_SECTIONS = [  # (id, tieu de vi, en, noi dung)
    ('pham-vi', 'TrueNest là gì, điều khoản này áp dụng cho ai', 'What TrueNest is, and who these terms cover',
     P('TrueNest gồm các dịch vụ sau. Điều khoản này áp dụng cho mọi người dùng các dịch vụ đó.',
       'TrueNest is made of the services below. These terms apply to everyone who uses them.')
     + UL([('<strong>Daisy</strong>: trợ lý Telegram và mini app cho môi giới cho thuê ở Đà Nẵng. Môi giới cũng gửi tin cho Daisy được qua Zalo hoặc WhatsApp sau khi nối tài khoản.',
            '<strong>Daisy</strong>: a Telegram assistant and mini app for rental agents in Da Nang. Agents can also message Daisy through Zalo or WhatsApp after linking their account.'),
           ('<strong>Ember</strong>: trợ lý Telegram cho người thuê nhà. Ember sắp ra mắt.',
            '<strong>Ember</strong>: a Telegram assistant for renters. Ember is coming soon.'),
           ('<strong>Trang căn gửi khách</strong>: trang web môi giới gửi cho khách, mở không cần đăng nhập.',
            '<strong>Home pages for clients</strong>: web pages an agent sends to a client; no sign-in needed.'),
           ('<strong>Kho căn công khai</strong>: trang web liệt kê căn đang cho thuê của các môi giới TrueNest, ai cũng xem được.',
            '<strong>Public home list</strong>: a web page listing homes for rent from TrueNest agents; anyone can view it.')])
     + P('Bên cung cấp dịch vụ: <strong>TrueNest</strong>. Địa chỉ và cách liên hệ: ' + K('địa chỉ, email hoặc kênh liên hệ chính thức', 'official address, email or contact channel') + '.',
         'Service provider: <strong>TrueNest</strong>. Address and contact: ' + K('địa chỉ, email hoặc kênh liên hệ chính thức', 'official address, email or contact channel') + '.')),

    ('tai-khoan', 'Ai được dùng', 'Who can use TrueNest',
     P('Giai đoạn này TrueNest chỉ mở cho môi giới được mời. Môi giới cần một tài khoản Telegram. Ember sẽ mở cho người thuê sau.',
       'For now TrueNest is open to invited agents only. Agents need a Telegram account. Ember opens to renters later.')
     + P('Điều kiện khác (tuổi tối thiểu, môi giới có cần giấy phép hành nghề...): ' + K('điều kiện người dùng, nếu có', 'user eligibility, if any') + '.',
         'Other conditions (minimum age, whether agents need a licence...): ' + K('điều kiện người dùng, nếu có', 'user eligibility, if any') + '.')),

    ('goi', 'Gói dịch vụ cho môi giới', 'Plans for agents',
     # db/brokers.py:187, 550-551; db/settings.py PREMIUM_PRICE_VND, PERSONAL_TRIAL_DAYS
     UL([('<strong>Miễn phí</strong>: <span class="num">0 ₫</span>. Không giới hạn số tin, quản lý căn và khách, chọn căn gửi khách, viết bài tiếng Việt và tiếng Anh.',
          '<strong>Free</strong>: <span class="num">0 ₫</span>. Unlimited posts, manage homes and clients, pick homes to send to clients, write posts in Vietnamese and English.'),
         ('<strong>Premium</strong>: <span class="num">149.000 ₫</span>/tháng, dùng thử <span class="num">14</span> ngày một lần. Thêm: báo căn mới khớp khách, tìm bằng câu nói thường, viết bài 5 ngôn ngữ, đăng yêu cầu liên môi giới, mẫu tin riêng.',
          '<strong>Premium</strong>: <span class="num">149,000 ₫</span>/month, one <span class="num">14</span>-day trial. Adds: alerts when a new home matches a client, search in plain words, posts in 5 languages, cross-agent requests, your own message templates.')])
     + P('Gói Premium không bao gồm việc giới thiệu khách từ hệ thống TrueNest. Phí khách TrueNest (%s hoa hồng) áp dụng cho mọi gói.' % RATE,
         'Premium does not include clients introduced by TrueNest. The TrueNest client fee (%s of commission) applies to every plan.' % RATE)
     + P('Cách gia hạn, huỷ và hoàn tiền gói Premium: ' + K('luật gia hạn / huỷ / hoàn tiền Premium', 'Premium renewal / cancellation / refund rules') + '.',
         'Premium renewal, cancellation and refunds: ' + K('luật gia hạn / huỷ / hoàn tiền Premium', 'Premium renewal / cancellation / refund rules') + '.')),

    ('phi', 'Phí khách TrueNest', 'The TrueNest client fee',
     P('Đây là nguyên văn điều khoản phí môi giới đồng ý trong mini app (Cài đặt › Điều khoản, phiên bản 2026-12-01).',
       'This is the fee agreement agents accept in the mini app (Settings › Terms, version 2026-12-01).')
     + '<div class="box">' + ''.join(
         L('<strong>%s</strong>' % tv, '<strong>%s</strong>' % te, 'h3') + '<ul>' + ''.join('<li>%s</li>' % L(cv, ce) for cv, ce in cl) + '</ul>'
         for tv, te, cl in [
             ('1. Định nghĩa', '1. Definitions', [
                 ('«Khách TrueNest» là khách tìm đến môi giới qua hệ thống TrueNest.', '"TrueNest client" means a client who reaches the agent through TrueNest.'),
                 ('«Ngày giới thiệu» là ngày đầu tiên hệ thống TrueNest đưa khách tới anh/chị.', '"Introduction date" means the first day TrueNest brings the client to you.'),
                 ('«Giao dịch» là hợp đồng thuê mà anh/chị chốt với khách TrueNest, cho bất kỳ căn nào.', '"Deal" means a lease you close with a TrueNest client, for any home.')]),
             ('2. Phí và cách tính', '2. Fee and how it is counted', [
                 ('Mỗi giao dịch với khách TrueNest chốt trong vòng %d ngày kể từ Ngày giới thiệu: anh/chị trả TrueNest phí bằng %s hoa hồng anh/chị nhận được.' % (WIN, RATE),
                  'For each deal with a TrueNest client closed within %d days of the introduction date, you pay TrueNest a fee of %s of the commission you receive.' % (WIN, RATE)),
                 ('Giao dịch chốt sau %d ngày thì không tính phí.' % WIN, 'Deals closed after %d days carry no fee.' % WIN),
                 ('Phí áp dụng cho mọi gói, gồm Miễn phí và Premium. Gói Premium hiện tại không bao gồm việc giới thiệu khách từ hệ thống TrueNest.',
                  'The fee applies to every plan, Free and Premium. The current Premium plan does not include clients introduced by TrueNest.')]),
             ('3. Ghi giao dịch trung thực', '3. Logging deals honestly', [
                 ('Anh/chị ghi giao dịch trong app ngay khi chốt, đúng khách, đúng căn, đúng hoa hồng.', 'Log each deal in the app as soon as it closes, with the right client, home and commission.'),
                 ('Không ghi, hoặc ghi sai để giảm phí, là vi phạm điều khoản này.', 'Not logging a deal, or logging it wrongly to lower the fee, breaks these terms.')]),
             ('4. Thời hạn và cách thanh toán', '4. When and how to pay', [
                 ('Anh/chị trả phí trong %d ngày kể từ ngày chốt giao dịch.' % GRACE, 'Pay the fee within %d days of closing the deal.' % GRACE),
                 ('Anh/chị chuyển khoản tới tài khoản TrueNest ghi trong app, rồi gửi ảnh bill ở mục «Phí cần thanh toán».',
                  'Transfer to the TrueNest account shown in the app, then send a photo of the receipt under "Fees to pay".'),
                 ('Khoản phí được tính là đã trả khi TrueNest xác nhận bill.', 'A fee counts as paid once TrueNest confirms the receipt.')]),
             ('5. Khi quá hạn', '5. When a fee is overdue', [
                 ('Quá %d ngày chưa trả: anh/chị tạm ngừng nhận khách TrueNest mới.' % GRACE, 'Unpaid after %d days: you stop receiving new TrueNest clients for now.' % GRACE),
                 ('Khách đã được gửi lời mời xem hoặc đã chốt lịch với anh/chị vẫn giữ nguyên.', 'Clients already invited to a viewing or booked with you stay with you.'),
                 ('Trả xong và được xác nhận bill: anh/chị nhận khách TrueNest lại ngay.', 'Once paid and the receipt is confirmed, you receive TrueNest clients again right away.')]),
             ('6. Thay đổi điều khoản', '6. Changes to these terms', [
                 ('TrueNest có thể thay đổi điều khoản này. Mỗi lần thay đổi là một phiên bản mới.', 'TrueNest may change these terms. Each change is a new version.'),
                 ('Anh/chị cần đồng ý phiên bản mới thì mới tiếp tục nhận khách TrueNest mới. Khách đang dở luồng không bị ảnh hưởng.',
                  'You need to accept the new version to keep receiving new TrueNest clients. Clients already in progress are not affected.')]),
             ('7. Hiệu lực', '7. When the terms start', [
                 ('Điều khoản có hiệu lực từ lúc anh/chị bấm «Tôi đồng ý», và áp dụng cho khách TrueNest giới thiệu từ thời điểm đó.',
                  'The terms start when you tap "I agree" and cover TrueNest clients introduced from then on.'),
                 ('Anh/chị xem lại điều khoản bất cứ lúc nào trong Cài đặt.', 'You can read them again any time in Settings.')])]) + '</div>'
     # debtgate-spec-2026-12-01.md:7-10, 20 (Premium con han khong bi chan dang)
     + L('Ngoài điều 5', 'Besides article 5', 'h3')
     + P('Khi có khoản phí quá hạn, môi giới gói Miễn phí vẫn gửi tin và ảnh cho Daisy được, nhưng tin mới được giữ ở dạng nháp cho tới khi bill được xác nhận. '
         'Trả lời khách, lịch xem, báo căn đã thuê vẫn dùng như thường. Môi giới Premium còn hạn vẫn đăng tin như thường.',
         'With an overdue fee, a Free agent can still send posts and photos to Daisy, but new homes are kept as drafts until the receipt is confirmed. '
         'Replying to clients, viewings and marking homes rented work as usual. An agent with active Premium keeps posting as usual.')
     + P('Phí hiện có đang được thu không: ' + K('giai đoạn thử nghiệm phí đang tắt (TRUENEST_FEE_ENABLED mặc định tắt). Ghi "đang thử nghiệm, chưa thu" hay bỏ câu này?',
                                                  'fee collection is off by default in the pilot. Say "pilot, not charged yet" or drop this line?') + '.',
         'Is the fee charged today: ' + K('giai đoạn thử nghiệm phí đang tắt (TRUENEST_FEE_ENABLED mặc định tắt). Ghi "đang thử nghiệm, chưa thu" hay bỏ câu này?',
                                          'fee collection is off by default in the pilot. Say "pilot, not charged yet" or drop this line?') + '.')),

    ('gioi-han', 'Giới hạn sử dụng', 'Usage limits',
     # db/settings.py REGISTRY (gia tri mac dinh)
     P('Để giữ dịch vụ ổn định cho mọi người, Daisy có các giới hạn sau:', 'To keep the service steady for everyone, Daisy has these limits:')
     + UL([('Đăng tối đa <span class="num">10</span> tin mỗi giờ (Premium: <span class="num">30</span>).', 'Up to <span class="num">10</span> new homes an hour (Premium: <span class="num">30</span>).'),
           ('Tối đa <span class="num">500</span> ảnh mỗi ngày, tính theo giờ Việt Nam.', 'Up to <span class="num">500</span> photos a day, Vietnam time.'),
           ('Tối đa <span class="num">5</span> căn mỗi lần gửi cho một khách.', 'Up to <span class="num">5</span> homes each time you send to a client.'),
           ('Gửi yêu cầu vào nhóm môi giới: tối đa <span class="num">3</span> lần mỗi ngày, <span class="num">10</span> lần mỗi tuần, cách nhau ít nhất <span class="num">6</span> giờ.',
            'Requests to the agent group: up to <span class="num">3</span> a day, <span class="num">10</span> a week, at least <span class="num">6</span> hours apart.'),
           ('<span class="num">5</span> tin không liên quan tới cho thuê nhà trong <span class="num">60</span> phút được tính là một vi phạm.',
            '<span class="num">5</span> messages unrelated to renting within <span class="num">60</span> minutes count as one violation.')])
     + P('Hậu quả khi vi phạm nhiều lần, và các hành vi bị cấm khác (tin sai sự thật, căn không có thật, spam...): ' + K('luật xử lý vi phạm', 'rules on violations') + '.',
         'What happens after repeated violations, and other banned conduct (false posts, fake homes, spam...): ' + K('luật xử lý vi phạm', 'rules on violations') + '.')),

    ('noi-dung', 'Tin đăng, trang căn và kho công khai', 'Posts, home pages and the public list',
     # db/public_stock.py:1-11, 37, 59-97; webapp/share.py:693-740; db/share.py:23
     L('Kho căn công khai', 'Public home list', 'h3')
     + P('Căn đang đăng của môi giới TrueNest, có đủ thông tin và ảnh, được đưa lên kho công khai. Một căn có nhiều môi giới đăng thì kho hiện bản giá thấp nhất.',
         'Live homes from TrueNest agents with full details and photos go on the public list. When several agents post the same home, the list shows the lowest price.')
     + UL([('Kho hiện: giá, ảnh, thông số, bản đồ ở mức phường, tên công khai của môi giới.', 'Shown: price, photos, details, a map at ward level, the agent\'s public name.'),
           ('Kho không hiện: số điện thoại, Zalo, đường link, số nhà, tên đường, tòa nhà, ghi chú riêng, bài đăng gốc. Mọi dãy từ 8 chữ số trở lên bị xoá khỏi chữ hiển thị.',
            'Not shown: phone, Zalo, links, house number, street, building, private notes, the original post. Any run of 8 or more digits is removed from the text.'),
           ('Căn rời kho khi không còn ở trạng thái đang đăng.', 'A home leaves the list once it is no longer live.')])
     + P('Môi giới có được chọn không đưa căn lên kho không: ' + K('hiện code chưa có nút tắt; có cho tắt không?', 'the code has no opt-out today; allow one?') + '.',
         'Can an agent keep homes off the list: ' + K('hiện code chưa có nút tắt; có cho tắt không?', 'the code has no opt-out today; allow one?') + '.')
     + L('Trang căn gửi khách', 'Home pages sent to clients', 'h3')
     + P('Trang căn môi giới gửi cho khách hiện tên, số điện thoại và Zalo của môi giới gửi, để khách liên hệ thẳng. Link mở được trong <span class="num">%d</span> ngày; môi giới huỷ link được bất cứ lúc nào.' % TTL,
         'A home page an agent sends shows that agent\'s name, phone and Zalo so the client can reach them. The link works for <span class="num">%d</span> days; the agent can cancel it at any time.' % TTL)
     + L('Trách nhiệm về nội dung', 'Responsibility for content', 'h3')
     + P(K('ai chịu trách nhiệm về tính đúng của tin đăng, ảnh, giá; quyền TrueNest dùng / sửa / gỡ tin', 'who is responsible for posts, photos and prices being accurate; TrueNest\'s right to use / edit / remove posts') + '.',
         K('ai chịu trách nhiệm về tính đúng của tin đăng, ảnh, giá; quyền TrueNest dùng / sửa / gỡ tin', 'who is responsible for posts, photos and prices being accurate; TrueNest\'s right to use / edit / remove posts') + '.')),

    ('nguoi-thue', 'Người thuê nhà', 'Renters',
     # renter/renter_rules.py:18; renter/renter_profile.py:98-154; db/public_stock.py:11 (so mo sau khi chot gio)
     UL([('Ember nói chuyện bằng tiếng Việt, Anh, Nga, Trung và Hàn.', 'Ember speaks Vietnamese, English, Russian, Chinese and Korean.'),
         ('Khi bạn xin xem căn từ kho công khai, số điện thoại chỉ mở cho môi giới sau khi đã chốt giờ xem.', 'When you ask to view a home from the public list, your number opens to the agent only once a viewing time is set.'),
         ('Bạn xoá hồ sơ thuê bất cứ lúc nào bằng nút «Xóa hồ sơ của tôi».', 'You can delete your rental profile any time with "Delete my profile".')])
     + P('TrueNest có thu phí người thuê không: ' + K('code không có khoản thu nào phía người thuê; ghi "miễn phí cho người thuê"?', 'the code charges renters nothing; say "free for renters"?') + '.',
         'Does TrueNest charge renters: ' + K('code không có khoản thu nào phía người thuê; ghi "miễn phí cho người thuê"?', 'the code charges renters nothing; say "free for renters"?') + '.')
     + P('TrueNest là bên kết nối. Hợp đồng thuê, tiền cọc và tiền thuê là thoả thuận giữa người thuê, môi giới và chủ nhà: ' + K('xác nhận vai trò của TrueNest trong giao dịch thuê', 'confirm TrueNest\'s role in the lease') + '.',
         'TrueNest connects people. The lease, deposit and rent are agreed between renter, agent and owner: ' + K('xác nhận vai trò của TrueNest trong giao dịch thuê', 'confirm TrueNest\'s role in the lease') + '.')),

    ('du-lieu', 'Dữ liệu chúng tôi lưu', 'Data we keep',
     # db/core.py:28-299, 437-448; renter/renter_profile.py:151-152
     L('Lưu gì', 'What we keep', 'h3')
     + UL([('Môi giới: tên, tên Telegram, số điện thoại, Zalo, Facebook nếu điền.', 'Agents: name, Telegram username, phone, Zalo and Facebook if given.'),
           ('Căn: bài đăng gốc, ảnh, thông số, giá.', 'Homes: the original post, photos, details, price.'),
           ('Khách của môi giới: tên, số điện thoại, ngân sách, khu vực, yêu cầu.', 'Agents\' clients: name, phone, budget, area, needs.'),
           ('Lịch xem, giao dịch (hoa hồng, đã trả), ảnh bill phí.', 'Viewings, deals (commission, paid), fee receipt photos.'),
           ('Người thuê: tên, số điện thoại, tin nhắn mô tả nhu cầu, yêu cầu đã tách.', 'Renters: name, phone, the message describing your needs, the needs we read from it.'),
           ('Khách đặt lịch qua trang căn: tên, số điện thoại, ngày muốn xem, ghi chú.', 'People booking from a home page: name, phone, preferred date, note.')])
     + L('Gửi cho ai', 'Who else handles it', 'h3')
     # ai/*.py, account/bill_vision.py (claude-haiku); zalo_bridge/, db/whatsapp.py; CLAUDE.md B.15 (Google Maps Static)
     + UL([('Telegram, Zalo, WhatsApp: để chuyển tin nhắn và ảnh giữa bạn và Daisy hoặc Ember.', 'Telegram, Zalo, WhatsApp: to carry messages and photos between you and Daisy or Ember.'),
           ('Anthropic (mô hình AI Claude): để đọc bài đăng, yêu cầu thuê, dịch bài và xét ảnh bill.', 'Anthropic (the Claude AI model): to read posts and rental requests, translate posts and check receipt photos.'),
           ('Google Maps: ảnh bản đồ của căn.', 'Google Maps: map images for homes.')])
     + L('Giữ bao lâu', 'How long we keep it', 'h3')
     # db/intake_events.py:17-19; db/bridge.py:12-13; db/kho_metrics.py:24; db/reply_log.py:102; db/share.py:23, 289-290
     + UL([('Nhật ký nhận tin: <span class="num">7</span> ngày. Hàng đợi tin qua Zalo/WhatsApp: <span class="num">7</span> ngày.', 'Message intake log: <span class="num">7</span> days. Zalo/WhatsApp relay queue: <span class="num">7</span> days.'),
           ('Số liệu lượt xem kho công khai: <span class="num">90</span> ngày. Nhật ký trả lời: <span class="num">180</span> ngày.', 'Public list view stats: <span class="num">90</span> days. Reply log: <span class="num">180</span> days.'),
           ('Đặt lịch qua trang căn: xoá <span class="num">90</span> ngày sau khi link hết hạn.', 'Bookings from a home page: deleted <span class="num">90</span> days after the link expires.'),
           ('Hồ sơ người thuê: tới khi bạn xoá.', 'Renter profile: until you delete it.'),
           ('Tài khoản môi giới, căn, khách, giao dịch: ' + K('thời hạn lưu (code chưa có hạn xoá)', 'keep time (no expiry in the code today)'),
            'Agent accounts, homes, clients, deals: ' + K('thời hạn lưu (code chưa có hạn xoá)', 'keep time (no expiry in the code today)'))])
     + L('Xoá dữ liệu', 'Deleting your data', 'h3')
     # renter/renter_profile.py:98-154
     + P('Người thuê: nút «Xóa hồ sơ của tôi» đóng các yêu cầu đang mở và xoá tên, số điện thoại, tin nhắn gốc, yêu cầu. Thông tin đã chuyển cho môi giới được ẩn danh nhưng vẫn giữ bản ghi đã giới thiệu, vì đó là căn cứ tính phí.',
         'Renters: "Delete my profile" closes open requests and deletes your name, phone, original message and needs. What was passed to agents is anonymised, but the record of the introduction stays because the fee is based on it.')
     + P('Môi giới muốn xoá tài khoản và dữ liệu: ' + K('cách yêu cầu (app chưa có nút xoá tài khoản)', 'how to ask (the app has no delete-account button yet)') + '.',
         'Agents who want their account and data deleted: ' + K('cách yêu cầu (app chưa có nút xoá tài khoản)', 'how to ask (the app has no delete-account button yet)') + '.')),

    ('phap-ly', 'Trách nhiệm và luật áp dụng', 'Liability and governing law',
     UL([('Giới hạn trách nhiệm của TrueNest: ' + K('nội dung', 'wording'), 'TrueNest\'s limitation of liability: ' + K('nội dung', 'wording')),
         ('Tạm ngừng hoặc chấm dứt tài khoản: ' + K('khi nào, báo trước bao lâu', 'when, and how much notice'), 'Suspending or closing an account: ' + K('khi nào, báo trước bao lâu', 'when, and how much notice')),
         ('Luật áp dụng và nơi giải quyết tranh chấp: ' + K('luật áp dụng, toà án / trọng tài', 'governing law, court / arbitration'), 'Governing law and disputes: ' + K('luật áp dụng, toà án / trọng tài', 'governing law, court / arbitration')),
         ('Thay đổi điều khoản chung (ngoài điều khoản phí ở trên): ' + K('báo thế nào, trước bao lâu', 'how and how far ahead users are told'), 'Changes to these general terms (beyond the fee terms above): ' + K('báo thế nào, trước bao lâu', 'how and how far ahead users are told'))])),
]

toc = '<nav class="toc">' + L('Mục lục', 'Contents', 'b') + '<ol>' + ''.join(
    '<li><a href="#%s"><span class="n">%02d</span>%s</a></li>' % (sid, i, L(tv, te)) for i, (sid, tv, te, _) in enumerate(T_SECTIONS, 1)) + '</ol></nav>'
art = '<article class="art">' + ''.join(
    '<section id="%s" style="--a:var(--acc-%s)"><h2><span class="n">%02d</span>%s</h2>%s</section>' % (sid, ACC[(i - 1) % 6], i, L(tv, te), body)
    for i, (sid, tv, te, body) in enumerate(T_SECTIONS, 1)) + '</article>'
page(TERMS, 'Điều khoản sử dụng', 'Terms of use', 'Điều khoản', 'Terms',
     'Viết ngắn, theo đúng cách Daisy và Ember đang chạy. Các con số trên trang này là con số thật trong hệ thống.',
     'Short, and written from how Daisy and Ember actually work. The numbers on this page are the ones the system uses.',
     'Bản nháp · 03/12/2026', 'Draft · 3 Dec 2026',
     '<div class="pg-w lg-body">' + toc + art + '</div>', 'terms')
n_terms = len(TODO)

# ======================= HOI DAP =======================
FAQ_GROUPS = [  # (id, mau, tieu de vi, en, [(hoi vi, hoi en, dap vi, dap en)])
    ('chung', 'orange', 'Về TrueNest', 'About TrueNest', [
        ('Daisy và Ember là gì?', 'What are Daisy and Ember?',
         P('Daisy là trợ lý Telegram cho môi giới cho thuê ở Đà Nẵng: nhập căn, tìm khách hợp, gửi trang căn đúng ngôn ngữ khách, nhắc lịch xem, ghi chốt. Ember là trợ lý cho người thuê, sắp ra mắt.',
           'Daisy is a Telegram assistant for rental agents in Da Nang: add homes, find matching clients, send the home page in the client\'s language, viewing reminders, log deals. Ember is the renters\' assistant, coming soon.')),
        ('Ai dùng được TrueNest bây giờ?', 'Who can use TrueNest now?',
         P('Giai đoạn này TrueNest chỉ mở cho môi giới được mời. Ember sẽ mở cho người thuê sau.', 'For now TrueNest is open to invited agents only. Ember opens to renters later.')),
        ('Tôi cần cài gì?', 'What do I need to install?',
         P('Chỉ cần Telegram. Mini app của Daisy mở ngay trong Telegram, không cần cài thêm.', 'Just Telegram. Daisy\'s mini app opens inside Telegram; nothing else to install.')),
        ('App có tiếng Anh không?', 'Is the app in English?',
         P('App môi giới hiện chỉ có tiếng Việt, tiếng Anh sắp có. Bài đăng Daisy viết được 5 ngôn ngữ: Việt, Anh, Trung, Hàn, Nga. Trang căn gửi khách và Ember có đủ 5 ngôn ngữ đó.',
           'The agent app is in Vietnamese for now; English is coming soon. Daisy writes posts in 5 languages: Vietnamese, English, Chinese, Korean, Russian. Home pages for clients and Ember come in those 5 languages.'))]),
    ('moi-gioi', 'blue', 'Cho môi giới', 'For agents', [
        ('Tôi nhập căn thế nào?', 'How do I add a home?',
         P('Chuyển tiếp tin đăng (chữ và ảnh) cho Daisy. Daisy đọc giá, khu vực, số phòng, rồi lưu thành một căn; thiếu gì Daisy hỏi lại.',
           'Forward the post (text and photos) to Daisy. Daisy reads the price, area and rooms and saves it as a home; if something is missing, Daisy asks.')),
        ('Tôi dùng Zalo hoặc WhatsApp được không?', 'Can I use Zalo or WhatsApp?',
         # bot.py /linkzalo /linkwhatsapp
         P('Được. Gõ /linkzalo hoặc /linkwhatsapp trong Daisy để nối tài khoản, sau đó gửi tin đăng qua Zalo hoặc WhatsApp như gửi trên Telegram. Bạn vẫn cần tài khoản Telegram để mở mini app.',
           'Yes. Type /linkzalo or /linkwhatsapp in Daisy to link your account, then send posts through Zalo or WhatsApp just like on Telegram. You still need a Telegram account to open the mini app.')),
        ('Thêm Daisy vào nhóm thì sao?', 'What if I add Daisy to a group?',
         # core/group_intake.py:1-19
         P('Tin đăng của ai trong nhóm vào kho căn của người đó. Daisy không nói gì trong nhóm, chỉ nhắn riêng cho người đăng. Thành viên chưa đăng ký TrueNest thì Daisy bỏ qua tin của họ.',
           'Each member\'s posts go into that member\'s own homes. Daisy says nothing in the group and only messages the poster privately. Posts from members not on TrueNest are ignored.')),
        ('Gửi căn cho khách thế nào?', 'How do I send homes to a client?',
         P('Chọn tối đa 5 căn, Daisy tạo một trang căn bằng ngôn ngữ của khách. Trang có tên, số điện thoại và Zalo của bạn để khách liên hệ thẳng, và khách đặt lịch xem ngay trên trang. Link mở được 30 ngày.',
           'Pick up to 5 homes and Daisy makes a home page in the client\'s language. It shows your name, phone and Zalo so the client reaches you directly, and the client can book a viewing on the page. The link works for 30 days.')),
        ('Kho căn công khai có lộ số điện thoại của tôi không?', 'Does the public list show my phone number?',
         P('Không. Kho chỉ hiện giá, ảnh, thông số, bản đồ ở mức phường và tên công khai của bạn. Số điện thoại, Zalo, số nhà, tên đường, bài gốc đều không hiện.',
           'No. The list shows only price, photos, details, a ward-level map and your public name. Phone, Zalo, house number, street and the original post are never shown.'))]),
    ('phi', 'green', 'Phí và gói', 'Fees and plans', [
        ('Gói Miễn phí có giới hạn gì?', 'What are the limits on Free?',
         P('Không giới hạn số tin và số lần gửi khách. Giới hạn chung: 10 tin mới mỗi giờ, 500 ảnh mỗi ngày, tối đa 5 căn mỗi lần gửi.',
           'No limit on posts or on sending to clients. General limits: 10 new homes an hour, 500 photos a day, up to 5 homes per send.')),
        ('Premium giá bao nhiêu, có gì thêm?', 'How much is Premium and what does it add?',
         P('149.000 ₫ mỗi tháng, dùng thử 14 ngày một lần. Thêm: báo căn mới khớp khách, tìm bằng câu nói thường, viết bài 5 ngôn ngữ, đăng yêu cầu liên môi giới, mẫu tin riêng, và 30 tin mới mỗi giờ.',
           '149,000 ₫ a month, with one 14-day trial. Adds: alerts when a new home matches a client, search in plain words, posts in 5 languages, cross-agent requests, your own templates, and 30 new homes an hour.')),
        ('Phí 30% là gì?', 'What is the 30% fee?',
         P('Khi bạn chốt thuê với khách do TrueNest giới thiệu, trong vòng 90 ngày kể từ ngày giới thiệu, bạn trả TrueNest 30% hoa hồng bạn nhận. Tính trên hoa hồng, không tính trên tiền thuê.',
           'When you close a lease with a client TrueNest introduced, within 90 days of the introduction, you pay TrueNest 30% of the commission you receive. It is counted on the commission, not on the rent.')),
        ('Khách của riêng tôi có bị tính phí không?', 'Is there a fee on my own clients?',
         P('Không. Phí chỉ áp cho khách do TrueNest giới thiệu. Khách bạn tự có, căn bạn tự chốt thì không tính phí, ở mọi gói.',
           'No. The fee is only for clients TrueNest introduces. Your own clients carry no fee, on any plan.')),
        ('Premium có miễn phí 30% không?', 'Does Premium remove the 30% fee?',
         P('Không. Phí khách TrueNest áp dụng cho mọi gói, kể cả Premium.', 'No. The TrueNest client fee applies to every plan, including Premium.')),
        ('Trả phí thế nào, quá hạn thì sao?', 'How do I pay, and what if I\'m late?',
         P('Trả trong 7 ngày kể từ ngày chốt: chuyển khoản tới tài khoản ghi trong app, rồi gửi ảnh bill ở mục «Phí cần thanh toán». Quá 7 ngày, bạn tạm ngừng nhận khách TrueNest mới; khách đã hẹn xem vẫn giữ. Bill được xác nhận là nhận khách lại ngay.',
           'Pay within 7 days of closing: transfer to the account shown in the app, then send a receipt photo under "Fees to pay". After 7 days you stop receiving new TrueNest clients; clients already booked stay with you. Once the receipt is confirmed, new clients resume right away.'))]),
    ('nguoi-thue', 'purple', 'Cho người thuê', 'For renters', [
        ('Kho căn công khai là gì?', 'What is the public home list?',
         P('Trang web liệt kê căn đang cho thuê của các môi giới TrueNest, ai cũng xem được, không cần đăng nhập. Một căn nhiều môi giới đăng thì chỉ hiện một lần, với giá thấp nhất.',
           'A web page of homes for rent from TrueNest agents. Anyone can view it, no sign-in. A home posted by several agents appears once, at the lowest price.')),
        ('Khi nào môi giới có số điện thoại của tôi?', 'When does an agent get my phone number?',
         P('Khi bạn xin xem căn từ kho công khai, số điện thoại chỉ mở cho môi giới sau khi đã chốt giờ xem. Nếu bạn đặt lịch trên trang căn môi giới gửi, số bạn điền gửi thẳng cho môi giới đó.',
           'When you ask to view a home from the public list, your number opens to the agent only once a viewing time is set. If you book on a home page an agent sent you, the number you enter goes straight to that agent.')),
        ('Tôi xoá hồ sơ được không?', 'Can I delete my profile?',
         P('Được, bằng nút «Xóa hồ sơ của tôi» trong Ember. Tên, số điện thoại, tin nhắn và yêu cầu của bạn bị xoá; các yêu cầu đang mở được đóng.',
           'Yes, with "Delete my profile" in Ember. Your name, phone, messages and needs are deleted and open requests are closed.')),
        ('Người thuê có phải trả phí không?', 'Do renters pay anything?',
         P(K('code không có khoản thu nào phía người thuê; ghi "Không, TrueNest miễn phí cho người thuê"?', 'the code charges renters nothing; say "No, TrueNest is free for renters"?'),
           K('code không có khoản thu nào phía người thuê; ghi "Không, TrueNest miễn phí cho người thuê"?', 'the code charges renters nothing; say "No, TrueNest is free for renters"?')))]),
    ('du-lieu', 'teal', 'Dữ liệu', 'Your data', [
        ('TrueNest dùng AI nào?', 'Which AI does TrueNest use?',
         P('Mô hình Claude của Anthropic, để đọc bài đăng và yêu cầu thuê, dịch bài và xét ảnh bill.',
           'Anthropic\'s Claude model, to read posts and rental requests, translate posts and check receipt photos.')),
        ('Dữ liệu của tôi được giữ bao lâu?', 'How long is my data kept?',
         P('Mỗi loại một thời hạn, ghi ở mục «Dữ liệu chúng tôi lưu» trong <a href="%s#du-lieu" data-keep>Điều khoản</a>.' % TERMS,
           'Each kind has its own keep time, listed under "Data we keep" in the <a href="%s#du-lieu" data-keep>Terms</a>.' % TERMS)),
        ('Liên hệ TrueNest thế nào?', 'How do I contact TrueNest?',
         P(K('kênh liên hệ / hỗ trợ', 'contact / support channel'), K('kênh liên hệ / hỗ trợ', 'contact / support channel')))]),
]

faq_toc = '<nav class="toc">' + L('Chủ đề', 'Topics', 'b') + '<ol>' + ''.join(
    '<li><a href="#%s"><span class="n">%02d</span>%s</a></li>' % (gid, i, L(tv, te)) for i, (gid, _, tv, te, _) in enumerate(FAQ_GROUPS, 1)) + '</ol></nav>'
faq_art = '<article class="art">' + ''.join(
    '<div class="grp" id="%s" style="--a:var(--acc-%s)"><h2><i></i>%s</h2><div class="qa">%s</div></div>' % (
        gid, acc, L(tv, te), ''.join('<details><summary>%s</summary><div class="ans">%s</div></details>' % (L(qv, qe), ans) for qv, qe, _, ans in
                                     [(q[0], q[1], None, q[2]) for q in qs]))
    for gid, acc, tv, te, qs in FAQ_GROUPS) + (
    '<div class="more">' + L('Chưa thấy câu bạn cần?', 'Didn\'t find your question?', 'h3')
    + P('Hỏi thẳng Daisy trên Telegram, hoặc đọc Điều khoản đầy đủ.', 'Ask Daisy on Telegram, or read the full Terms.')
    + '<a href="%s">%s</a></div>' % (BOT_MG, L('Mở Daisy', 'Open Daisy'))) + '</article>'
page(FAQ, 'Câu hỏi thường gặp', 'Frequently asked questions', 'Hỏi đáp', 'FAQ',
     'Câu trả lời ngắn về Daisy, Ember, phí và dữ liệu. Chi tiết đầy đủ ở trang Điều khoản.',
     'Short answers about Daisy, Ember, fees and data. The full details are in the Terms.',
     'Bản nháp · 03/12/2026', 'Draft · 3 Dec 2026',
     '<div class="pg-w lg-body">' + faq_toc + faq_art + '</div>', 'faq')

print('[CAN KHANH] dieu khoan: %d o (moi o in 2 lan vi+en nen dem 1 lan / cap), hoi dap: %d' % (n_terms, len(TODO) - n_terms))
seen = []
for t in TODO:
    if t not in seen:
        seen.append(t); print(' -', t)
