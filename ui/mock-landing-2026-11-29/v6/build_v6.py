"""Landing v6 (Khanh giao toan quyen 01/12): cung du lieu + demo that cua v5, bo cuc gon lai.
v5 dai 26 man dien thoai (21.886 px o 390px), 17 khoi demo giong nhau, man dau khong co hinh.
v6: (1) man dau = chu + vong may bay giay (journey) ngay ben canh; (2) Vi sao: 3 the; (3) Daisy: 11 viec gom vao
MOT khoi co tab (mot dien thoai, bam tab doi demo); (4) Ember: 4 viec, cung kieu tab; (5) hai loi vao cuoi trang.
Bo: khoi gioi thieu nhom, chuoi 5 buoc (vong may bay da ke), muc 'Sap co' (tinh nang chua co).
Vao: ../v5/TrueNest-gioi-thieu-v5.html (chay ../v5/build_v5.py truoc), v6.css, v6.js. Ra: TrueNest-gioi-thieu-v6.html"""
import pathlib, re
V6 = pathlib.Path(__file__).resolve().parent
src = (V6.parent / 'v5' / 'TrueNest-gioi-thieu-v5.html').read_text(encoding='utf-8')
css = (V6 / 'v6.css').read_text(encoding='utf-8'); js = (V6 / 'v6.js').read_text(encoding='utf-8')
assert not re.search(r'#[0-9a-fA-F]{3,8}\b', css + js), 'ma hex ngoai tokens.css'


def L(vi, en, tag='span', attrs=''):
    return '<%s data-l="vi"%s>%s</%s><%s data-l="en"%s>%s</%s>' % (tag, attrs, vi, tag, tag, attrs, en, tag)


# lay chu mo ta tieng Viet cua tung demo tu v5 (giu nguyen loi da duyet), them ban tieng Anh
sec = {k: (t, p) for k, t, p in re.findall(r'<section class="blk" id="([\w-]+)"[^>]*><div class="wrap"><div class="txt"><span class="who">[^<]*</span><h2>(.*?)</h2><p>(.*?)</p>', src)}

MG = [  # (nhom vi, nhom en, [(id demo, nhan vi, nhan en, tieu de en, mo ta en)])
    ('Nhập căn', 'Add homes', [
        ('b1', 'Chuyển tiếp tin', 'Forward posts', 'Forward a post, get a listing.',
         'Forward posts from Zalo, Facebook or Telegram groups to Daisy, or add Daisy to a group you already use. Daisy summarises, you tap save. Missing details take 1–2 taps.'),
        ('m3', 'Căn trùng', 'Duplicates', 'Forwarded a home you already have? Update it, no copies.',
         'Daisy recognises the home, shows what would change (price, photos) and lets you update all, keep it separate, or pick field by field.'),
        ('m4', 'Chấm điểm tin', 'Quality score', 'A quality score that shows what is missing.',
         'Every home gets a 0–100 score. Open it to see each missing item and how many points it adds, so the listing is complete before a client sees it.'),
        ('b4', 'Căn cũ tự ẩn', 'Old homes hidden', 'Rented homes still being forwarded around?',
         'Homes not confirmed available for 60 days are hidden from the send list. Turn on Show old homes when you need them.')]),
    ('Khớp và gửi', 'Match and send', [
        ('m1', 'Căn mới → khách', 'New home → clients', 'Save a home, matching clients appear.',
         'Right after you save a home, Daisy tells you which of your clients fit. Tap send: a message in the client\'s language, with a share page of photos and details.'),
        ('m2', 'Khách mới → căn', 'New client → homes', 'Save a client, matching homes appear.',
         'Enter the needs once and Daisy finds the available homes in your stock. Review, then send.'),
        ('f3', 'Trang chia sẻ', 'Share page', 'A professional share page, one link.',
         'Each home has its own client page: photos, price, specs, map, your contact and a viewing form. Paste the link into Zalo or WhatsApp; clients switch to their own language.'),
        ('f4', 'Bài đăng đa ngôn ngữ', 'Multilingual posts', 'One home, posts in many languages.',
         'Daisy writes the post from the home\'s details: Vietnamese, English, Chinese, Korean, Russian. Pick a channel, preview, copy, post. No retyping.'),
        ('m5', 'Liên môi giới', 'Agent network', 'No matching home? Ask other agents.',
         'Post your client\'s need in one tap without revealing their name or number. Agents with matching homes are notified and propose through the mini app. Heart the ones you like and confirm; only then are contacts shared, and the two agents agree on the commission.')]),
    ('Lịch xem và chốt', 'Viewings and deals', [
        ('v1', 'Lịch xem', 'Viewings', 'Clients book a viewing, it lands with you.',
         'Clients pick homes and free times on Ember and Daisy tells you straight away. Pick a time in the app; client details appear and the viewing records which home and when.'),
        ('v2', 'Sau buổi xem', 'After the viewing', 'After the viewing Daisy asks; when the client signs, log the deal.',
         'Daisy reminds you before the viewing, asks afterwards, and sends you the client\'s feedback on each home. When the client signs, tap to log the deal.')]),
]
KH = [  # (id vi, id en, nhan vi, nhan en)
    ('renter', 'renter-en', 'Một yêu cầu', 'One request'),
    ('b12', 'b12e', 'Chỉ căn khớp', 'Only matches'),
    ('b13', 'b13e', 'Hẹn giờ xem', 'Book viewings'),
    ('b14', 'b14e', '5 ngôn ngữ', '5 languages'),
]
DEMO = {k: re.search(r'id="%s".*?data-demo="(\w+)"' % k, src).group(1) for k in [x[0] for g in MG for x in g[2]] + [i for p in KH for i in p[:2]]}


def tabs(name, groups, panels):
    nav = ''.join(('<b>%s</b>' % L(gv, ge) if gv else '') + ''.join(
        '<button type="button" role="tab" data-k="%s" aria-selected="%s">%s</button>' % (k, 'true' if first else 'false', L(lv, le))
        for k, lv, le, first in items) for gv, ge, items in groups)
    return '<div class="t6" data-tabs="%s"><div class="t6n" role="tablist">%s</div><div class="t6p">%s</div></div>' % (name, nav, panels)


first = True; groups = []; panels = ''
for gv, ge, items in MG:
    it = []
    for k, lv, le, te, pe in items:
        tv, pv = sec[k]
        it.append((k, lv, le, first))
        panels += ('<div class="pn" data-k="%s"%s><div class="pt"><h3>%s</h3>%s</div><div class="dm" data-demo="%s"></div></div>'
                   % (k, '' if first else ' hidden', L(tv, te, 'span'), L(pv, pe, 'p'), DEMO[k]))
        first = False
    groups.append((gv, ge, it))
MGTABS = tabs('mg', groups, panels)

it = []; panels = ''
for n, (kv, ke, lv, le) in enumerate(KH):
    tv, pv = sec[kv]; te, pe = sec[ke]
    it.append((kv, lv, le, n == 0))
    panels += ('<div class="pn" data-k="%s"%s><div class="pt"><h3>%s</h3>%s</div>'
               '<div class="dm" data-demo="%s" data-l="vi"></div><div class="dm" data-demo="%s" data-l="en"></div></div>'
               % (kv, '' if n == 0 else ' hidden', L(tv, te), L(pv, pe, 'p'), DEMO[kv], DEMO[ke]))
KHTABS = tabs('kh', [(None, None, it)], panels)

BOT_MG = 'https://t.me/truenest_assistant_stagingbot'; BOT_KH = 'https://t.me/truenest_sale_stagingbot'
MAIN = (
    '<section class="blk hero v6h" id="top"><div class="wrap"><div class="txt">'
    '<span class="who">TrueNest · Đà Nẵng</span>'
    + L('Từ lúc gửi căn đến lúc ghi hoa hồng, ngay trong Telegram.', 'From sending homes to logging the commission, right in Telegram.', 'h1')
    + L('Daisy là trợ lý của môi giới cho thuê: lưu căn từ tin chuyển tiếp, khớp khách, gửi trang chia sẻ, nhắc lịch xem. '
        'Người thuê dùng Ember: nói nhu cầu một lần, nhận căn khớp.',
        'Daisy is the assistant for rental agents: save homes from forwarded posts, match clients, send share pages, get viewing reminders. '
        'Renters use Ember: say what they need once, get matching homes.', 'p')
    + '<div class="btns"><a class="btn btn-primary" href="%s">%s</a><a class="btn btn-ghost" href="#kh">%s</a></div>' % (
        BOT_MG, L('Dùng Daisy · môi giới', 'Use Daisy · agents'), L('Tôi đang tìm nhà', 'I am looking for a home'))
    + '<p class="note6">' + L('Bên cạnh: một vòng thật, môi giới Hải Yến gửi 3 căn cho khách Emma, tới lúc ký hợp đồng.',
                               'Alongside: one real round, agent Hai Yen sends 3 homes to Emma, through to signing.') + '</p>'
    + '</div><div class="jr" data-journey></div></div></section>'

    '<section class="blk v6s why6" id="why"><div class="wrap">'
    '<span class="who">' + L('Vì sao có TrueNest', 'Why TrueNest') + '</span>'
    + L('Tin cho thuê nằm rải khắp nơi. Ai cũng mất thời gian.', 'Rental listings are scattered everywhere. Everyone loses time.', 'h2')
    + '<div class="c6">'
    + '<div class="d6"><b>%s</b>%s</div>' % (L('Môi giới', 'Agents'), L('Căn nằm trong nhóm chat, mỗi tin một kiểu, một căn bị đăng lại nhiều lần.', 'Homes sit in chat groups, every post different, one home reposted many times.', 'p'))
    + '<div class="d6"><b>%s</b>%s</div>' % (L('Người thuê', 'Renters'), L('Hỏi từng môi giới, nhắc lại nhu cầu, tự canh lịch xem.', 'Ask each agent, repeat their needs, track viewings alone.', 'p'))
    + '<div class="d6 hl"><b>TrueNest</b>%s</div>' % L('Gom tin thành một kho, khớp nhu cầu với đúng môi giới, mỗi việc ít thao tác nhất.', 'One stock of homes, needs matched to the right agent, every step kept minimal.', 'p')
    + '</div></div></section>'

    '<section class="blk v6s" id="mg"><div class="wrap">'
    '<span class="who">' + L('Daisy · cho môi giới', 'Daisy · for agents') + '</span>'
    + L('Việc hằng ngày của môi giới, gọn trong một bot.', 'An agent\'s daily work, in one bot.', 'h2')
    + L('Bot Telegram làm phần nhập liệu và theo dõi, mini app để xem và sửa. Chọn một việc để xem chạy thử.',
        'The Telegram bot does the data entry and follow-up; the mini app is for viewing and editing. Pick a task to see it run.', 'p', ' class="lead6"')
    + MGTABS + '</div></section>'

    '<section class="blk v6s" id="kh"><span id="kh-en"></span><div class="wrap">'
    '<span class="who">' + L('Ember · cho người thuê', 'Ember · for renters') + '</span>'
    + L('Tìm nhà thuê mà không phải hỏi từng người.', 'Find a rental without asking everyone.', 'h2')
    + L('Nói nhu cầu một lần, nhận căn khớp từ các môi giới, đặt giờ xem ngay trong app.',
        'Say what you need once, get matching homes from agents, book a viewing in the app.', 'p', ' class="lead6"')
    + KHTABS + '</div></section>'

    '<section class="blk v6s cta6" id="cta"><div class="wrap"><div class="c6">'
    '<div class="d6"><b>%s</b>%s<a class="btn btn-primary" href="%s">%s</a></div>' % (
        L('Bạn là môi giới?', 'Are you an agent?'), L('Chuyển tiếp tin đầu tiên cho Daisy, căn vào kho ngay.', 'Forward your first post to Daisy and it is in your stock.', 'p'),
        BOT_MG, L('Mở Daisy trên Telegram', 'Open Daisy on Telegram'))
    + '<div class="d6"><b>%s</b>%s<a class="btn btn-ghost" href="%s">%s</a></div>' % (
        L('Đang tìm nhà ở Đà Nẵng?', 'Looking for a home in Da Nang?'), L('Nói nhu cầu với Ember một lần, môi giới có căn khớp sẽ gửi cho bạn.', 'Tell Ember once; agents with matching homes send them to you.', 'p'),
        BOT_KH, L('Nhập nhu cầu thuê', 'Tell Ember what you need'))
    + '</div></div></section>'
)

a = src.index('<main>') + len('<main>'); b = src.index('</main>')
h = src[:a] + MAIN + src[b:]
h = h.replace('</head>', '<style>' + css + '</style></head>', 1)
h = h.replace('</body>', '<script>document.addEventListener("DOMContentLoaded",function(){' + js + '});</script></body>', 1)
out = V6 / 'TrueNest-gioi-thieu-v6.html'
out.write_text(h, encoding='utf-8')
print(out, round(out.stat().st_size / 1e6, 2), 'MB', 'demos', len(re.findall(r'class="dm" data-demo', MAIN)))
