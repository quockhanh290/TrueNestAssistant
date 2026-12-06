"""Hai trang di kem landing v8 (chu du an 03/12): Dieu khoan su dung + Cau hoi thuong gap, vi + en theo nut ngon ngu
cua landing (data-lang, ?lang=en), cung token mau + 3 phong tu luu nhung san (lay tu v5 giong build_v8.py).

Noi dung lay tu hanh vi that cua code (nguon ghi canh tung muc). Cho code khong tra loi duoc (phap ly, thoi han luu,
lien he...) de o [CAN KHANH], khong tu dat dieu khoan. Moi cau chu phai duoc Khanh duyet nguyen van truoc khi gop.
Khong CDN, khong API key, khong URL ky (assert o cuoi).
Ra: TrueNest-dieu-khoan.html, TrueNest-hoi-dap.html"""
import pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import brand_web as BW  # logo Rc + favicon (BRAND 06/12)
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
MAIL = '<a href="mailto:hotro@truenest.vn">hotro@truenest.vn</a>'  # Khanh 03/12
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
               "var m=matchMedia('(prefers-color-scheme: dark)'),s=q.get('scheme');function f(){d.setAttribute('data-scheme',s||(m.matches?'dark':'light'));}f();if(!s){if(m.addEventListener)m.addEventListener('change',f);else if(m.addListener)m.addListener(f);}"
               "d.setAttribute('data-lang',q.get('lang')==='en'?'en':'vi');})();")
    # giu ?lang/?scheme khi bam qua lai giua landing va hai trang nay
    foot_js = ("(function(){var d=document.documentElement;"
               "document.getElementById('langBtn').onclick=function(){d.setAttribute('data-lang',d.getAttribute('data-lang')==='en'?'vi':'en');};"
               ""
               "[].forEach.call(document.querySelectorAll('a[data-keep]'),function(a){a.addEventListener('click',function(){"
               "var h=a.getAttribute('href'),i=h.indexOf('#'),b=i<0?h:h.slice(0,i),t=i<0?'':h.slice(i);"
               "if(d.getAttribute('data-lang')==='en')a.href=b+'?lang=en'+t;});});})();")
    hd = ('<header class="pg-hd"><a class="brand" href="%s" data-keep>' + BW.MARK + 'TrueNest</a><div class="ctl">'
          '<button class="pg-tg" id="langBtn" type="button" aria-label="Language / Ngôn ngữ"><span data-l="vi">English</span><span data-l="en">Tiếng Việt</span></button>'
          ''
          '<a class="pg-go" href="%s">%s</a></div></header>' % (LANDING, BOT_MG, L('Chat với Daisy', 'Chat with Daisy')))
    hero = ('<section class="lg-hero"><div class="pg-w">' + L(kick_vi, kick_en, 'span', ' class="kick"') + L(title_vi, title_en, 'h1')
            + L(lede_vi, lede_en, 'p') + L(upd_vi, upd_en, 'p', ' class="upd"') + '</div></section>')
    cur_attr = lambda n: ' aria-current="page"' if n == cur else ''
    ft = ('<footer class="ft"><div class="pg-w"><b>TrueNest</b><span>' + L('Đà Nẵng, 2026', 'Da Nang, 2026') + '</span>'
          '<a href="%s" data-keep>%s</a><a href="%s" data-keep%s>%s</a><a href="%s" data-keep%s>%s</a><a href="%s">Daisy</a></div></footer>'
          % (LANDING, L('Trang chủ', 'Home'), TERMS, cur_attr('terms'), L('Điều khoản', 'Terms'),
             FAQ, cur_attr('faq'), L('Câu hỏi thường gặp', 'FAQ'), BOT_MG))
    html = ('<!doctype html><html lang="vi" data-palette="cl"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<title>TrueNest · %s</title>' + BW.FAVICON_HEAD + '<script>%s</script><style>%s\n%s\n%s</style></head><body>%s<main id="top">%s%s</main>%s'
            '<script>%s</script></body></html>' % (title_vi, head_js, TOKENS, FONTS, css, hd, hero, body, ft, foot_js))
    assert not re.search(r'https?://(?!t\.me/)', html.replace('http://www.w3.org/2000/svg', '')), 'link ngoai / CDN'
    assert not re.search(r'AIza[0-9A-Za-z_-]{20,}|signature=|key=', html), 'key / URL ky'
    (V8 / name).write_text(html, encoding='utf-8')
    print(V8 / name, round((V8 / name).stat().st_size / 1e3), 'KB')


# ======================= DIEU KHOAN =======================
ACC = ['orange', 'blue', 'green', 'purple', 'teal', 'red']
T_SECTIONS = [  # (id, tieu de vi, en, noi dung)
    ('pham-vi', 'Phạm vi áp dụng', 'Scope',
     P('TrueNest cung cấp các dịch vụ dưới đây. Điều khoản sử dụng này áp dụng cho mọi người dùng các dịch vụ đó.',
       'TrueNest is made of the services below. These terms apply to everyone who uses them.')
     + UL([('<strong>Daisy</strong>: trợ lý AI trên Telegram và mini app dành cho môi giới cho thuê tại Đà Nẵng. Sau khi liên kết tài khoản, môi giới cũng có thể gửi tin cho Daisy qua Zalo hoặc WhatsApp.',
            '<strong>Daisy</strong>: a Telegram assistant and mini app for rental agents in Da Nang. Agents can also message Daisy through Zalo or WhatsApp after linking their account.'),
           ('<strong>Ember</strong>: trợ lý AI trên Telegram dành cho người thuê nhà. Ember hiện chưa mở cho người thuê.',
            '<strong>Ember</strong>: an AI assistant on Telegram for renters. Ember is not yet open to renters.'),
           ('<strong>Trang giới thiệu căn</strong>: trang web môi giới gửi cho khách, xem được mà không cần đăng nhập.',
            '<strong>Home pages for clients</strong>: web pages an agent sends to a client; no sign-in needed.'),
           ('<strong>Kho căn công khai</strong>: trang web công khai liệt kê các căn đang cho thuê của môi giới sử dụng TrueNest.',
            '<strong>Public home list</strong>: a web page listing homes for rent from TrueNest agents; anyone can view it.')])
     # Khanh 03/12: phap nhan ghi "TrueNest"; lien he = email rieng (chua co dia chi)
     + P('Bên cung cấp dịch vụ: <strong>TrueNest</strong>. Email liên hệ: ' + MAIL + '.',
         'Service provider: <strong>TrueNest</strong>. Contact email: ' + MAIL + '.')),

    ('tai-khoan', 'Điều kiện sử dụng', 'Eligibility',
     P('Trong giai đoạn hiện tại, TrueNest chỉ mở cho môi giới được mời. Môi giới cần có tài khoản Telegram để sử dụng Daisy. Ember chưa mở cho người thuê.',
       'For now TrueNest is open to invited agents only. Agents need a Telegram account to use Daisy. Ember is not yet open to renters.')
     # Khanh 03/12
     + P('Người dùng phải từ đủ 18 tuổi trở lên. Môi giới tự chịu trách nhiệm tuân thủ các quy định về hành nghề môi giới.',
         'Users must be 18 or older. Agents are responsible for following the rules that apply to working as an agent.')),

    ('goi', 'Gói dịch vụ cho môi giới', 'Plans for agents',
     # db/brokers.py:187, 550-551; db/settings.py PREMIUM_PRICE_VND, PERSONAL_TRIAL_DAYS
     # 04/12 khop bang goi landing da duyet: db/gate.py FEATURE_TIER (templates, s_stock premium), db/trial.py (lien MG thu 3+3)
     UL([('<strong>Miễn phí</strong>: <span class="num">0 ₫</span>. Không giới hạn tổng số tin đăng (áp dụng giới hạn tần suất tại mục 5); quản lý tin đăng và khách; gợi ý căn hợp với từng khách; trang giới thiệu căn gửi khách theo ngôn ngữ của khách; lịch xem nhà, ghi giao dịch và hoa hồng; soạn bài đăng tiếng Việt và tiếng Anh; dùng thử liên môi giới <span class="num">3</span> lần đăng yêu cầu và <span class="num">3</span> lần nhận yêu cầu.',
          '<strong>Free</strong>: <span class="num">0 ₫</span>. No cap on the total number of posts (rate limits in section 5); manage listings and clients; matching homes for each client; share pages for clients in the client\'s language; viewing schedule, deal and commission log; posts in Vietnamese and English; a cross-agent trial of <span class="num">3</span> requests posted and <span class="num">3</span> received.'),
         ('<strong>Premium</strong>: <span class="num">149.000 ₫</span>/tháng, dùng thử <span class="num">14</span> ngày một lần. Bổ sung: thông báo khi có căn mới phù hợp với khách, tìm kiếm bằng ngôn ngữ tự nhiên, bài đăng thêm tiếng Trung, Hàn và Nga, mẫu tin nhắn gửi khách (mẫu có sẵn và mẫu tự soạn), liên môi giới không giới hạn (đăng và nhận yêu cầu), trang Môi giới cá nhân mang tên môi giới, giới hạn <span class="num">30</span> căn mới mỗi giờ.',
          '<strong>Premium</strong>: <span class="num">149,000 ₫</span>/month, one <span class="num">14</span>-day trial. Adds: alerts when a new home matches a client, search in plain words, posts in Chinese, Korean and Russian too, message templates for clients (ready-made and your own), unlimited cross-agent requests (posting and receiving), your own public personal agent page, up to <span class="num">30</span> new homes an hour.')])
     + P('Gói Premium không miễn phí giới thiệu khách. Phí giới thiệu khách (%s hoa hồng) áp dụng cho mọi gói, kể cả Premium.' % RATE,
         'Premium does not waive the client introduction fee. The fee (%s of commission) applies to every plan, including Premium.' % RATE)
     # Khanh 03/12; db/brokers.py decide_premium_request(days=30): admin duyet tung 30 ngay, khong tu gia han
     + P('Gói Premium được thanh toán trước cho từng kỳ 30 ngày và không tự động gia hạn. Khi hết hạn, tài khoản tự chuyển về gói Miễn phí. TrueNest không hoàn tiền cho kỳ đã thanh toán.',
         'Premium is paid ahead for 30 days at a time and does not renew by itself. When it ends, the account goes back to Free. Months already paid are not refunded.')),

    ('phi', 'Phí giới thiệu khách hàng', 'Client introduction fee',
     P('Dưới đây là nguyên văn điều khoản phí mà môi giới đã đồng ý trong mini app (Cài đặt › Điều khoản, phiên bản 2026-12-01).',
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
     + L('Các hạn chế khác khi quá hạn thanh toán', 'Other limits while a fee is overdue', 'h3')
     + P('Ngoài việc tạm ngừng nhận khách TrueNest mới theo điều 5, khi có khoản phí quá hạn:', 'Besides article 5 (no new TrueNest clients), while a fee is overdue:')
     + UL([('Môi giới vẫn gửi tin và ảnh cho Daisy được, nhưng tin mới được giữ ở dạng nháp cho tới khi chứng từ thanh toán được xác nhận. Hạn chế này không áp dụng cho môi giới đang dùng gói Premium trả phí; thời gian dùng thử không được miễn.',
            'You can still send posts and photos to Daisy, but new homes are kept as drafts until the receipt is confirmed. This does not apply to agents on paid Premium; a trial does not count.'),
           ('Không đăng lại căn đã cho thuê hoặc đã hết hạn, và không làm mới tin cũ.', 'Rented or expired homes cannot be re-listed, and old listings cannot be refreshed.'),
           ('Căn chỉ do môi giới đó đăng được tạm ẩn khỏi kho căn công khai.', 'Homes posted only by that agent are hidden from the public list for now.'),
           ('Không gửi đề xuất cho yêu cầu liên môi giới.', 'No offers can be sent to cross-agent requests.'),
           ('Trả lời khách, lịch xem đã hẹn và báo căn đã cho thuê vẫn dùng như thường.', 'Replying to clients, booked viewings and marking homes rented work as usual.')])
     # Khanh 03/12: ghi dang thu nghiem (TRUENEST_FEE_ENABLED mac dinh tat, db/settings.py)
     + P('<strong>Giai đoạn thử nghiệm:</strong> TrueNest chưa thu khoản phí này.',
         '<strong>Pilot:</strong> TrueNest does not charge this fee yet.')),

    ('gioi-han', 'Giới hạn sử dụng', 'Usage limits',
     # db/settings.py REGISTRY (gia tri mac dinh)
     P('Để bảo đảm dịch vụ vận hành ổn định cho mọi người dùng, Daisy áp dụng các giới hạn sau:', 'To keep the service steady for everyone, Daisy has these limits:')
     + UL([('Đăng tối đa <span class="num">10</span> căn mới mỗi giờ (gói Premium: <span class="num">30</span>).', 'Up to <span class="num">10</span> new homes an hour (Premium: <span class="num">30</span>).'),
           ('Tối đa <span class="num">500</span> ảnh mỗi ngày, tính theo giờ Việt Nam.', 'Up to <span class="num">500</span> photos a day, Vietnam time.'),
           ('Tối đa <span class="num">5</span> căn mỗi lần gửi cho một khách.', 'Up to <span class="num">5</span> homes each time you send to a client.'),
           ('Gửi yêu cầu vào nhóm môi giới: tối đa <span class="num">3</span> lần mỗi ngày, <span class="num">10</span> lần mỗi tuần, cách nhau ít nhất <span class="num">6</span> giờ.',
            'Requests to the agent group: up to <span class="num">3</span> a day, <span class="num">10</span> a week, at least <span class="num">6</span> hours apart.'),
           ('Gửi <span class="num">5</span> tin nhắn không liên quan đến cho thuê nhà trong vòng <span class="num">60</span> phút được tính là một lần vi phạm.',
            '<span class="num">5</span> messages unrelated to renting within <span class="num">60</span> minutes count as one violation.')])
     # Khanh 03/12; db/spam.py: STRIKE_DECAY_DAYS 30, tu vi pham thu 4 khoa CONTENT_LONG_MUTE_S 7 ngay roi tu mo; admin_lock
     + L('Xử lý vi phạm', 'Handling violations', 'h3')
     + UL([('Lần vi phạm thứ <span class="num">1</span>: cảnh báo. Lần <span class="num">2</span>: tạm khóa <span class="num">1</span> giờ. Lần <span class="num">3</span>: tạm khóa <span class="num">24</span> giờ.',
            '1st violation: a warning. 2nd: locked for <span class="num">1</span> hour. 3rd: locked for <span class="num">24</span> hours.'),
           ('Từ lần thứ <span class="num">4</span>: nếu vi phạm là gửi tin không liên quan đến cho thuê nhà, tài khoản bị tạm khóa <span class="num">7</span> ngày, sau thời hạn này quyền sử dụng được tự động khôi phục; với các vi phạm khác (gửi tin quá nhanh, gửi tin trùng lặp), tài khoản bị khóa và không tự mở lại.',
            'From the <span class="num">4th</span>: for messages unrelated to renting, the account is locked for <span class="num">7</span> days and then restored automatically; for other violations (sending too fast, duplicate messages), the account is locked and does not reopen by itself.'),
           ('Trong thời gian bị khóa, Daisy không xử lý tin nhắn và mini app không cho thay đổi dữ liệu.', 'While locked, Daisy does not handle messages and the mini app does not allow changes.'),
           ('Một lần vi phạm hết được tính sau <span class="num">30</span> ngày không vi phạm thêm.', 'A violation stops counting after <span class="num">30</span> days without a new one.'),
           ('Đăng căn không có thật, đăng tin sai sự thật hoặc gian lận phí: TrueNest có thể khóa tài khoản.',
            'Posting homes that do not exist, false information, or cheating on fees: TrueNest may close the account.')])),

    ('noi-dung', 'Tin đăng, trang giới thiệu căn và kho căn công khai', 'Posts, home pages and the public list',
     # db/public_stock.py:1-11, 37, 59-97; webapp/share.py:693-740; db/share.py:23
     L('Kho căn công khai', 'Public home list', 'h3')
     + P('Các căn đang đăng của môi giới TrueNest, có đủ thông tin và ảnh, được hiển thị trên kho căn công khai. Nếu một căn được nhiều môi giới đăng, kho chỉ hiển thị tin có giá thấp nhất.',
         'Live homes from TrueNest agents with full details and photos go on the public list. When several agents post the same home, the list shows the lowest price.')
     + UL([('Thông tin được hiển thị: giá, ảnh, thông số, bản đồ ở mức phường và tên công khai của môi giới.', 'Shown: price, photos, details, a map at ward level, the agent\'s public name.'),
           ('Thông tin không hiển thị: số điện thoại, Zalo, đường dẫn, số nhà, tên đường, tòa nhà, ghi chú riêng và bài đăng gốc. Mọi dãy từ 8 chữ số trở lên đều bị xóa khỏi nội dung hiển thị.',
            'Not shown: phone, Zalo, links, house number, street, building, private notes, the original post. Any run of 8 or more digits is removed from the text.'),
           ('Căn được gỡ khỏi kho khi không còn ở trạng thái đang đăng.', 'A home leaves the list once it is no longer live.')])
     + L('Trang giới thiệu căn', 'Home pages sent to clients', 'h3')
     + P('Trang giới thiệu căn mà môi giới gửi cho khách hiển thị tên, số điện thoại và Zalo của môi giới đó để khách liên hệ trực tiếp. Đường dẫn có hiệu lực trong <span class="num">%d</span> ngày; môi giới có thể hủy đường dẫn bất cứ lúc nào.' % TTL,
         'A home page an agent sends shows that agent\'s name, phone and Zalo so the client can reach them. The link works for <span class="num">%d</span> days; the agent can cancel it at any time.' % TTL)
     + L('Trách nhiệm về nội dung', 'Responsibility for content', 'h3')
     # Khanh 03/12
     + P('Môi giới chịu trách nhiệm bảo đảm tin đăng đúng sự thật và có quyền đăng các hình ảnh trong tin. TrueNest được tóm tắt, dịch, hiển thị tin đăng trong phạm vi dịch vụ, và gỡ tin sai sự thật hoặc vi phạm điều khoản.',
         'Agents are responsible for posts being true and for having the right to post the photos. TrueNest may summarise, translate and show posts within the service, and remove posts that are false or break these terms.')),

    ('nguoi-thue', 'Người thuê nhà', 'Renters',
     # renter/renter_rules.py:18; renter/renter_profile.py:98-154; db/public_stock.py:11 (so mo sau khi chot gio)
     UL([('Ember hỗ trợ tiếng Việt, Anh, Nga, Trung và Hàn.', 'Ember speaks Vietnamese, English, Russian, Chinese and Korean.'),
         ('Số điện thoại của người thuê chỉ được chia sẻ với môi giới khi môi giới xác nhận giờ xem, dù người thuê tìm nhà qua Ember hay xin xem căn từ kho căn công khai. Khi đặt lịch trên trang giới thiệu căn do môi giới gửi, số điện thoại được lưu ngay và hiện với môi giới khi môi giới xác nhận giờ xem, hoặc hiện ngay nếu người thuê đã là khách của môi giới đó.',
          'A renter\'s phone number is shared with an agent only when the agent confirms a viewing time, whether the renter searches through Ember or asks to view a home from the public list. When booking on a home page an agent sent, the number is saved at once and shown to the agent when they confirm a time, or right away if the renter is already that agent\'s client.'),
         ('Người thuê có thể xóa hồ sơ thuê bất cứ lúc nào bằng nút «Xóa hồ sơ của tôi».', 'You can delete your rental profile any time with "Delete my profile".')])
     # Khanh 03/12: mien phi cho nguoi thue (code khong co khoan thu nao phia nguoi thue)
     + P('Người thuê sử dụng TrueNest miễn phí.', 'TrueNest is free for renters.')
     # Khanh 03/12: "khong la ben lien quan trong hop dong thue"
     + P('TrueNest không phải là một bên tham gia hợp đồng thuê nhà. Hợp đồng, tiền cọc và tiền thuê do người thuê, môi giới và chủ nhà tự thỏa thuận.',
         'TrueNest is not a party to the lease. The lease, deposit and rent are agreed between renter, agent and owner.')),

    ('du-lieu', 'Thu thập, sử dụng và lưu trữ dữ liệu', 'Collecting, using and keeping data',
     # db/core.py:28-299, 437-448; renter/renter_profile.py:151-152
     L('Dữ liệu được thu thập', 'What we collect', 'h3')
     + UL([('Môi giới: họ tên, tên người dùng Telegram, số điện thoại; Zalo và Facebook nếu môi giới cung cấp.', 'Agents: name, Telegram username, phone, Zalo and Facebook if given.'),
           ('Căn: bài đăng gốc, ảnh, thông số, giá.', 'Homes: the original post, photos, details, price.'),
           ('Khách của môi giới: họ tên, số điện thoại, ngân sách, khu vực và nhu cầu.', 'Agents\' clients: name, phone, budget, area, needs.'),
           ('Lịch xem; giao dịch (hoa hồng, tình trạng thanh toán); hình ảnh chứng từ thanh toán phí.', 'Viewings, deals (commission, paid), fee receipt photos.'),
           ('Người thuê: họ tên, số điện thoại, tin nhắn mô tả nhu cầu và các yêu cầu hệ thống ghi nhận từ tin nhắn đó.', 'Renters: name, phone, the message describing your needs, the needs we read from it.'),
           ('Người đặt lịch qua trang giới thiệu căn: họ tên, số điện thoại, ngày muốn xem và ghi chú.', 'People booking from a home page: name, phone, preferred date, note.')])
     + L('Các bên tiếp nhận và xử lý dữ liệu', 'Who receives and handles data', 'h3')
     # ai/*.py, account/bill_vision.py (claude-haiku); zalo_bridge/, db/whatsapp.py; CLAUDE.md B.15 (Google Maps Static)
     + UL([('Môi giới: nhận nhu cầu của người thuê (không kèm liên hệ) và nhận số điện thoại của người thuê theo quy tắc tại mục 7.', 'Agents: receive a renter\'s needs (without contact details) and the renter\'s phone number under the rules in section 7.'),
           ('Telegram, Zalo, WhatsApp: để chuyển tin nhắn và ảnh giữa người dùng và Daisy hoặc Ember.', 'Telegram, Zalo, WhatsApp: to carry messages and photos between users and Daisy or Ember.'),
           ('Anthropic (mô hình AI Claude): để đọc bài đăng và yêu cầu thuê, dịch bài đăng và kiểm tra hình ảnh chứng từ thanh toán phí của môi giới.', 'Anthropic (the Claude AI model): to read posts and rental requests, translate posts and check agents\' fee receipt photos.'),
           ('Google Maps: hiển thị bản đồ vị trí căn.', 'Google Maps: map images for homes.')])
     + L('Thời hạn lưu trữ dữ liệu', 'How long data is kept', 'h3')
     # db/intake_events.py:17-19; db/bridge.py:12-13; db/kho_metrics.py:24; db/reply_log.py:102; db/share.py:23, 289-290
     + UL([('Nhật ký nhận tin: <span class="num">7</span> ngày. Hàng đợi tin qua Zalo/WhatsApp: <span class="num">7</span> ngày.', 'Message intake log: <span class="num">7</span> days. Zalo/WhatsApp relay queue: <span class="num">7</span> days.'),
           ('Số liệu lượt xem kho công khai: <span class="num">90</span> ngày. Nhật ký trả lời: <span class="num">180</span> ngày.', 'Public list view stats: <span class="num">90</span> days. Reply log: <span class="num">180</span> days.'),
           ('Đặt lịch qua trang giới thiệu căn: xoá <span class="num">90</span> ngày sau khi link hết hạn.', 'Bookings from a home page: deleted <span class="num">90</span> days after the link expires.'),
           ('Hồ sơ người thuê: lưu đến khi người thuê xóa.', 'Renter profile: until the renter deletes it.'),
           # Khanh 03/12
           ('Tài khoản môi giới, căn, khách, giao dịch: lưu trong thời gian tài khoản còn hoạt động và xóa trong vòng <span class="num">30</span> ngày kể từ khi môi giới yêu cầu, trừ bản ghi giao dịch và phí cần lưu làm căn cứ.',
            'Agent accounts, homes, clients, deals: kept while the account is active; deleted within <span class="num">30</span> days of your request, except deal and fee records kept as evidence.')])
     + L('Xóa dữ liệu', 'Deleting data', 'h3')
     # renter/renter_profile.py:98-154
     + P('Người thuê: nút «Xóa hồ sơ của tôi» đóng các yêu cầu đang mở và xóa họ tên, số điện thoại, tin nhắn gốc và nhu cầu. Thông tin trong danh sách khách của môi giới được ẩn danh. Bản ghi những lần số điện thoại đã được chia sẻ với môi giới vẫn được giữ ở dạng ẩn danh, vì đó là căn cứ tính phí giới thiệu khách.',
         'Renters: "Delete my profile" closes open requests and deletes your name, phone, original message and needs. What was passed to agents is anonymised, but the record of the introduction stays because the fee is based on it.')
     # Khanh 03/12: email, xu ly tay
     + P('Môi giới muốn xóa tài khoản và dữ liệu có thể gửi yêu cầu tới email liên hệ tại mục 1; TrueNest xử lý yêu cầu trong vòng <span class="num">30</span> ngày.',
         'Agents who want their account and data deleted: email the contact address in section 1; TrueNest handles it within <span class="num">30</span> days.')),

    ('phap-ly', 'Trách nhiệm và luật áp dụng', 'Liability and governing law',
     # Khanh 03/12: khong tran trach nhiem, chi ghi ro khong chiu trach nhiem; bo "Da Nang" o noi giai quyet tranh chap
     L('Trách nhiệm', 'Liability', 'h3')
     + P('Dịch vụ được cung cấp theo hiện trạng. TrueNest không chịu trách nhiệm đối với căn, tin đăng và các giao dịch giữa các bên.',
         'The service is provided as is. TrueNest is not responsible for homes, posts or deals between the parties.')
     + L('Thay đổi điều khoản, tạm ngừng và chấm dứt tài khoản', 'Changes, suspension and closing', 'h3')
     + UL([('Khi thay đổi điều khoản chung hoặc chấm dứt tài khoản, TrueNest thông báo qua Daisy trước <span class="num">7</span> ngày và ghi ngày cập nhật trên trang này. Việc thay đổi điều khoản phí thực hiện theo điều 6 tại mục 4.',
            'Changing these general terms or closing an account: TrueNest tells you through Daisy <span class="num">7</span> days ahead and shows the update date on this page. The fee terms follow article 6 in section 4.'),
           ('Gian lận phí hoặc đăng căn không có thật: TrueNest khoá tài khoản ngay.', 'Cheating on fees or posting homes that do not exist: TrueNest closes the account at once.'),
           ('Người dùng có thể ngừng sử dụng TrueNest bất cứ lúc nào.', 'Users can stop using TrueNest at any time.')])
     + L('Luật áp dụng', 'Governing law', 'h3')
     + P('Điều khoản này được điều chỉnh bởi pháp luật Việt Nam. Tranh chấp trước hết được giải quyết bằng thương lượng; nếu không thương lượng được, tranh chấp được đưa ra tòa án có thẩm quyền.',
         'Vietnamese law applies. Disputes are first settled by talking; if that fails, they go to the competent court.')),
]

toc = '<nav class="toc">' + L('Mục lục', 'Contents', 'b') + '<ol>' + ''.join(
    '<li><a href="#%s"><span class="n">%02d</span>%s</a></li>' % (sid, i, L(tv, te)) for i, (sid, tv, te, _) in enumerate(T_SECTIONS, 1)) + '</ol></nav>'
art = '<article class="art">' + ''.join(
    '<section id="%s" style="--a:var(--acc-%s)"><h2><span class="n">%02d</span>%s</h2>%s</section>' % (sid, ACC[(i - 1) % 6], i, L(tv, te), body)
    for i, (sid, tv, te, body) in enumerate(T_SECTIONS, 1)) + '</article>'
page(TERMS, 'Điều khoản sử dụng', 'Terms of use', 'Điều khoản', 'Terms',
     'Điều khoản được viết ngắn gọn, phản ánh đúng cách Daisy và Ember đang hoạt động. Các con số trên trang này là thông số đang áp dụng trong hệ thống.',
     'Short, and written from how Daisy and Ember actually work. The numbers on this page are the settings the system currently applies.',
     'Bản nháp · 03/12/2026', 'Draft · 3 Dec 2026',
     '<div class="pg-w lg-body">' + toc + art + '</div>', 'terms')
n_terms = len(TODO)

# ======================= HOI DAP =======================
FAQ_GROUPS = [  # (id, mau, tieu de vi, en, [(hoi vi, hoi en, dap vi, dap en)])
    ('chung', 'orange', 'Về TrueNest', 'About TrueNest', [
        ('Daisy và Ember là gì?', 'What are Daisy and Ember?',
         P('Daisy là trợ lý AI trên Telegram dành cho môi giới cho thuê tại Đà Nẵng: thêm căn từ tin đăng, tìm khách phù hợp, gửi trang giới thiệu căn bằng ngôn ngữ của khách, nhắc lịch xem và ghi nhận giao dịch. Ember là trợ lý dành cho người thuê nhà, hiện chưa mở cho người thuê.',
           'Daisy is a Telegram assistant for rental agents in Da Nang: add homes, find matching clients, send the home page in the client\'s language, viewing reminders, log deals. Ember is the renters\' assistant and is not yet open to renters.')),
        ('Hiện tại ai có thể sử dụng TrueNest?', 'Who can use TrueNest now?',
         P('Trong giai đoạn này, TrueNest chỉ mở cho môi giới được mời. Ember chưa mở cho người thuê.', 'For now TrueNest is open to invited agents only. Ember is not yet open to renters.')),
        ('Tôi cần cài đặt những gì?', 'What do I need to install?',
         P('Bạn chỉ cần Telegram. Mini app của Daisy mở ngay trong Telegram, không cần cài thêm ứng dụng nào.', 'Just Telegram. Daisy\'s mini app opens inside Telegram; nothing else to install.')),
        ('Ứng dụng có tiếng Anh không?', 'Is the app in English?',
         P('Ứng dụng dành cho môi giới hiện chỉ có tiếng Việt; bản tiếng Anh đang được phát triển. Daisy soạn bài đăng bằng 5 ngôn ngữ: Việt, Anh, Trung, Hàn, Nga (tiếng Trung, Hàn và Nga thuộc gói Premium). Trang giới thiệu căn gửi khách và Ember cũng hỗ trợ đủ 5 ngôn ngữ này.',
           'The agent app is in Vietnamese for now; English is coming soon. Daisy writes posts in 5 languages: Vietnamese, English, Chinese, Korean, Russian (Chinese, Korean and Russian are on Premium). Home pages for clients and Ember come in those 5 languages.'))]),
    ('moi-gioi', 'blue', 'Dành cho môi giới', 'For agents', [
        ('Làm thế nào để thêm căn mới?', 'How do I add a home?',
         P('Bạn chuyển tiếp tin đăng (gồm chữ và ảnh) cho Daisy. Daisy đọc giá, khu vực, số phòng và lưu thành bản nháp; nếu thiếu thông tin, Daisy sẽ hỏi lại. Căn được đăng khi đủ thông tin và bạn xác nhận.',
           'Forward the post (text and photos) to Daisy. Daisy reads the price, area and rooms and saves a draft; if something is missing, Daisy asks. The home goes live once it is complete and you confirm.')),
        ('Tôi có thể dùng Zalo hoặc WhatsApp không?', 'Can I use Zalo or WhatsApp?',
         # bot.py /linkzalo /linkwhatsapp
         P('Được. Gõ /linkzalo hoặc /linkwhatsapp trong Daisy để liên kết tài khoản, sau đó bạn gửi tin đăng qua Zalo hoặc WhatsApp như trên Telegram. Bạn vẫn cần tài khoản Telegram để mở mini app.',
           'Yes. Type /linkzalo or /linkwhatsapp in Daisy to link your account, then send posts through Zalo or WhatsApp just like on Telegram. You still need a Telegram account to open the mini app.')),
        ('Daisy hoạt động thế nào trong nhóm chat?', 'How does Daisy work in a group chat?',
         # core/group_intake.py:1-19
         P('Tin đăng của mỗi thành viên trong nhóm được lưu vào kho căn của chính người đó. Daisy không trả lời trong nhóm mà chỉ nhắn riêng cho người đăng. Tin của thành viên chưa đăng ký TrueNest sẽ được bỏ qua.',
           'Each member\'s posts go into that member\'s own homes. Daisy says nothing in the group and only messages the poster privately. Posts from members not on TrueNest are ignored.')),
        ('Làm thế nào để gửi căn cho khách?', 'How do I send homes to a client?',
         P('Bạn chọn tối đa 5 căn, Daisy sẽ tạo một trang giới thiệu căn bằng ngôn ngữ của khách. Trang hiển thị tên, số điện thoại và Zalo của bạn để khách liên hệ trực tiếp, và khách có thể đặt lịch xem ngay trên trang. Đường dẫn có hiệu lực trong 30 ngày.',
           'Pick up to 5 homes and Daisy makes a home page in the client\'s language. It shows your name, phone and Zalo so the client reaches you directly, and the client can book a viewing on the page. The link works for 30 days.')),
        ('Kho căn công khai có hiển thị số điện thoại của tôi không?', 'Does the public list show my phone number?',
         P('Không. Kho chỉ hiển thị giá, ảnh, thông số, bản đồ ở mức phường và tên công khai của bạn. Số điện thoại, Zalo, số nhà, tên đường và bài đăng gốc đều không được hiển thị.',
           'No. The list shows only price, photos, details, a ward-level map and your public name. Phone, Zalo, house number, street and the original post are never shown.'))]),
    ('phi', 'green', 'Gói dịch vụ và chi phí', 'Plans and fees', [
        ('Gói Miễn phí có những giới hạn nào?', 'What are the limits on Free?',
         P('Gói Miễn phí không giới hạn tổng số tin đăng và số lần gửi căn cho khách, nhưng có giới hạn tần suất: tối đa 10 căn mới mỗi giờ, 500 ảnh mỗi ngày và 5 căn mỗi lần gửi. Liên môi giới được dùng thử 3 lần đăng yêu cầu và 3 lần nhận yêu cầu. Bài đăng tiếng Trung, Hàn, Nga, thông báo khi có căn mới phù hợp với khách, tìm kiếm bằng ngôn ngữ tự nhiên, mẫu tin nhắn gửi khách, liên môi giới không giới hạn và trang Môi giới cá nhân thuộc gói Premium.',
           'No limit on the total number of posts or on sending to clients, but there are rate limits: 10 new homes an hour, 500 photos a day and up to 5 homes per send. Cross-agent requests come with a trial of 3 posted and 3 received. Chinese, Korean and Russian posts, new-match alerts, plain-language search, message templates, unlimited cross-agent requests and your own public personal agent page are on Premium.')),
        ('Gói Premium có giá bao nhiêu và có thêm những gì?', 'How much is Premium and what does it add?',
         P('149.000 ₫ cho mỗi 30 ngày, thanh toán trước, không tự động gia hạn và không hoàn tiền cho kỳ đã thanh toán. Mỗi tài khoản được dùng thử 14 ngày một lần. Premium bổ sung: thông báo khi có căn mới phù hợp với khách, tìm kiếm bằng ngôn ngữ tự nhiên, bài đăng thêm tiếng Trung, Hàn và Nga, mẫu tin nhắn gửi khách (mẫu có sẵn và mẫu tự soạn), liên môi giới không giới hạn (đăng và nhận yêu cầu), trang Môi giới cá nhân mang tên bạn và giới hạn 30 căn mới mỗi giờ.',
           '149,000 ₫ per 30 days, paid ahead, with no auto-renewal and no refund for a period already paid; one 14-day trial per account. Adds: alerts when a new home matches a client, search in plain words, posts in Chinese, Korean and Russian too, message templates for clients (ready-made and your own), unlimited cross-agent requests (posting and receiving), your own public personal agent page, and 30 new homes an hour.')),
        ('Phí giới thiệu khách 30% được tính như thế nào?', 'How is the 30% client introduction fee calculated?',
         P('Khi bạn chốt hợp đồng thuê với khách do TrueNest giới thiệu trong vòng 90 ngày kể từ ngày giới thiệu, bạn trả TrueNest 30% số hoa hồng bạn nhận được. Phí tính trên hoa hồng, không tính trên tiền thuê hay giá trị hợp đồng, và áp dụng cho mọi căn khách chốt, kể cả căn của chính bạn. Giao dịch chốt sau 90 ngày không tính phí. Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này.',
           'When you close a lease with a client TrueNest introduced, within 90 days of the introduction, you pay TrueNest 30% of the commission you receive. It is counted on the commission, not on the rent or the lease value, and applies whichever home the client takes, including your own. Deals closed after 90 days carry no fee. During the pilot, TrueNest does not charge this fee yet.')),
        ('Tôi có phải trả phí đối với khách do mình tự tìm không?', 'Do I pay a fee for clients I find myself?',
         P('Không. Phí chỉ áp dụng cho khách đến với bạn qua TrueNest. Khách bạn tự tìm và không đến qua TrueNest thì không tính phí, ở mọi gói. Riêng khách do TrueNest giới thiệu thì vẫn tính phí dù chốt căn nào, kể cả căn của bạn.',
           'No. The fee only applies to clients who reach you through TrueNest. Clients you find yourself, who do not come through TrueNest, carry no fee on any plan. A client TrueNest introduces carries the fee whichever home they take, including yours.')),
        ('Sử dụng Premium có được miễn phí giới thiệu khách không?', 'Does Premium remove the introduction fee?',
         P('Không. Phí giới thiệu khách áp dụng cho mọi gói, kể cả Premium.', 'No. The client introduction fee applies to every plan, including Premium.')),
        ('Thanh toán phí như thế nào và nếu quá hạn thì sao?', 'How do I pay, and what if I\'m late?',
         P('Bạn thanh toán trong 7 ngày kể từ ngày chốt giao dịch: chuyển khoản tới tài khoản ghi trong ứng dụng, rồi gửi hình ảnh chứng từ ở mục «Phí cần thanh toán». Nếu quá 7 ngày chưa thanh toán: bạn tạm ngừng nhận khách TrueNest mới (khách đã hẹn xem vẫn giữ nguyên); căn mới được giữ ở dạng nháp, trừ khi bạn đang dùng Premium trả phí; căn chỉ do bạn đăng tạm ẩn khỏi kho công khai; bạn chưa thể đăng lại hay làm mới tin cũ và chưa gửi được đề xuất liên môi giới. Khi chứng từ được xác nhận, bạn nhận khách TrueNest lại ngay. Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này.',
           'Pay within 7 days of closing: transfer to the account shown in the app, then send a receipt photo under "Fees to pay". After 7 days unpaid: you stop receiving new TrueNest clients (clients already booked stay with you); new homes are kept as drafts unless you are on paid Premium; homes only you posted are hidden from the public list; you cannot re-list or refresh old listings or send cross-agent offers. Once the receipt is confirmed, new clients resume right away. During the pilot, TrueNest does not charge this fee yet.'))]),
    ('nguoi-thue', 'purple', 'Dành cho người thuê', 'For renters', [
        ('Kho căn công khai là gì?', 'What is the public home list?',
         P('Đây là trang web liệt kê các căn đang cho thuê của môi giới TrueNest; ai cũng xem được mà không cần đăng nhập. Nếu một căn được nhiều môi giới đăng, kho chỉ hiển thị một lần với giá thấp nhất.',
           'A web page of homes for rent from TrueNest agents. Anyone can view it, no sign-in. A home posted by several agents appears once, at the lowest price.')),
        ('Khi nào môi giới nhận được số điện thoại của tôi?', 'When does an agent get my phone number?',
         P('Số điện thoại của bạn chỉ được chia sẻ khi môi giới xác nhận giờ xem. Quy tắc này áp dụng khi bạn tìm nhà qua Ember và khi bạn xin xem căn từ kho căn công khai. Nếu bạn đặt lịch trên trang giới thiệu căn mà môi giới gửi riêng cho bạn, số bạn điền được lưu ngay nhưng chỉ hiện với môi giới khi họ xác nhận giờ xem; nếu bạn đã là khách của môi giới đó, họ thấy số ngay.',
           'Your number is shared only when the agent confirms a viewing time. This applies when you search through Ember and when you ask to view a home from the public list. If you book on a home page an agent sent you, the number you enter is saved at once but shown to the agent only when they confirm a time; if you are already that agent\'s client, they see it right away.')),
        ('Tôi có thể xóa hồ sơ của mình không?', 'Can I delete my profile?',
         P('Được. Bạn dùng nút «Xóa hồ sơ của tôi» trong Ember. Họ tên, số điện thoại, tin nhắn và nhu cầu của bạn sẽ bị xóa, các yêu cầu đang mở được đóng lại. Thông tin môi giới đã nhận được ẩn danh; TrueNest chỉ giữ bản ghi ẩn danh về những lần đã chia sẻ liên hệ, làm căn cứ tính phí với môi giới.',
           'Yes, with "Delete my profile" in Ember. Your name, phone, messages and needs are deleted and open requests are closed. What agents received is anonymised; TrueNest keeps only an anonymous record of past introductions, which the agent fee is based on.')),
        ('Người thuê có phải trả phí không?', 'Do renters pay anything?',
         P('Không. Người thuê sử dụng TrueNest miễn phí.', 'No. TrueNest is free for renters.'))]),
    ('du-lieu', 'teal', 'Dữ liệu và quyền riêng tư', 'Data and privacy', [
        ('TrueNest sử dụng AI nào?', 'Which AI does TrueNest use?',
         P('TrueNest dùng mô hình Claude của Anthropic để đọc bài đăng và yêu cầu thuê, dịch bài đăng và kiểm tra hình ảnh chứng từ thanh toán phí của môi giới.',
           'TrueNest uses Anthropic\'s Claude model to read posts and rental requests, translate posts and check agents\' fee receipt photos.')),
        ('Dữ liệu của tôi được lưu trữ trong bao lâu?', 'How long is my data kept?',
         P('Hồ sơ người thuê được lưu đến khi bạn xóa. Tài khoản và dữ liệu của môi giới được lưu khi tài khoản còn hoạt động và được xóa trong vòng 30 ngày kể từ khi có yêu cầu, trừ bản ghi giao dịch và phí. Thời hạn của từng loại dữ liệu khác được nêu tại mục «Thu thập, sử dụng và lưu trữ dữ liệu» trong <a href="%s#du-lieu" data-keep>Điều khoản</a>.' % TERMS,
           'A renter profile is kept until you delete it. Agent accounts and data are kept while the account is active and deleted within 30 days of a request, except deal and fee records. Other keep times are listed under "Collecting, using and keeping data" in the <a href="%s#du-lieu" data-keep>Terms</a>.' % TERMS)),
        ('Làm thế nào để liên hệ TrueNest?', 'How do I contact TrueNest?',
         P('Bạn gửi email tới ' + MAIL + '.', 'Email ' + MAIL + '.'))]),
]

faq_toc = '<nav class="toc">' + L('Chủ đề', 'Topics', 'b') + '<ol>' + ''.join(
    '<li><a href="#%s"><span class="n">%02d</span>%s</a></li>' % (gid, i, L(tv, te)) for i, (gid, _, tv, te, _) in enumerate(FAQ_GROUPS, 1)) + '</ol></nav>'
faq_art = '<article class="art">' + ''.join(
    '<div class="grp" id="%s" style="--a:var(--acc-%s)"><h2><i></i>%s</h2><div class="qa">%s</div></div>' % (
        gid, acc, L(tv, te), ''.join('<details><summary>%s</summary><div class="ans">%s</div></details>' % (L(qv, qe), ans) for qv, qe, _, ans in
                                     [(q[0], q[1], None, q[2]) for q in qs]))
    for gid, acc, tv, te, qs in FAQ_GROUPS) + (
    '<div class="more">' + L('Bạn vẫn còn thắc mắc?', 'Still have a question?', 'h3')
    + P('Môi giới có thể hỏi trực tiếp Daisy trên Telegram. Bạn cũng có thể gửi email tới ' + MAIL + ' hoặc đọc Điều khoản sử dụng đầy đủ.', 'Agents can ask Daisy on Telegram. You can also email ' + MAIL + ' or read the full Terms of use.')
    + '<a href="%s">%s</a></div>' % (BOT_MG, L('Chat với Daisy', 'Chat with Daisy'))) + '</article>'
page(FAQ, 'Câu hỏi thường gặp', 'Frequently asked questions', 'Hỏi đáp', 'FAQ',
     'Giải đáp ngắn gọn về Daisy, Ember, chi phí và dữ liệu. Nội dung đầy đủ có tại trang Điều khoản sử dụng.',
     'Short answers about Daisy, Ember, fees and data. The full details are in the Terms.',
     'Bản nháp · 03/12/2026', 'Draft · 3 Dec 2026',
     '<div class="pg-w lg-body">' + faq_toc + faq_art + '</div>', 'faq')

print('[CAN KHANH] dieu khoan: %d o (moi o in 2 lan vi+en nen dem 1 lan / cap), hoi dap: %d' % (n_terms, len(TODO) - n_terms))
seen = []
for t in TODO:
    if t not in seen:
        seen.append(t); print(' -', t)
