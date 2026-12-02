"""Landing v7 (Khanh giao toan quyen thiet ke 01/12, ke ca UI; v6 bi che 'van giu may bay').
Thiet ke lai tu dau, khong khung dien thoai, khong may bay:
- Man dau = viec dac trung nhat cua moi gioi: mot tin cho thue chuyen tiep tu nhom chat. Daisy doc tin: tung manh trong tin
  sang len (mau nhan) va hien thanh dong tuong ung trong ban tom tat THAT cua bot, roi bam luu. Chuyen dong duy nhat cua trang.
- Can vao kho roi: 4 tin that cua Daisy theo thu tu (khop khach, soan tin dung ngon ngu khach, nhac lich xem, hoi ket qua + chot).
- Viec nho khac: danh sach chu, khong the, khong anh.
- Ember (nguoi thue): dai mau --b-hero-bg, tin chon ngon ngu that.
Bang mau: bo clb (xanh khoi) co san trong tokens.css (<html data-palette="clb">), da do tuong phan. Khong ma hex ngoai tokens.
Chu cua bot: lay nguyen van tu kich ban demo cua v5 (window.TN_DEMOS, sinh tu ham that o v4/real_text_*.py).
Vao: ../v5/TrueNest-gioi-thieu-v5.html (phong, token, kich ban demo). Ra: TrueNest-gioi-thieu-v7.html"""
import ast, html, json, pathlib, re
V7 = pathlib.Path(__file__).resolve().parent
src = (V7.parent / 'v5' / 'TrueNest-gioi-thieu-v5.html').read_text(encoding='utf-8')
css = (V7 / 'v7.css').read_text(encoding='utf-8'); js = (V7 / 'v7.js').read_text(encoding='utf-8')
assert not re.search(r'#[0-9a-fA-F]{3,8}\b', css + js), 'ma hex ngoai tokens.css'

# --- nguon: token (khoi style dau tien = tokens.css), phong tu luu (@font-face woff2), kich ban demo that ---
styles = re.findall(r'<style>(.*?)</style>', src[:src.index('<body')], flags=re.S)
TOKENS = styles[0]; assert '--b-bg' in TOKENS and 'data-palette="clb"' in TOKENS
FONTS = '\n'.join(re.findall(r'@font-face\{[^}]*\}', styles[1])); assert FONTS.count('@font-face') >= 3
i = src.index('window.TN_DEMOS='); D = json.loads(src[i + 16:src.index('</script>', i)].rstrip().rstrip(';'))
ST = lambda k, n: D[k]['steps'][n]
ROWS = lambda s: (ast.literal_eval(s['rows']) if isinstance(s['rows'], str) else s['rows']) if s.get('rows') else []


def esc(t):  # chu bot co the co <b> <i> <code>: giu, con lai thoat
    t = html.escape(t, quote=False)
    return re.sub(r'&lt;(/?)(b|i|code)&gt;', r'<\1\2>', t)


def linkify(t):
    return re.sub(r'(https://truenest\.vn/s/\w+)', r'<span class="lk">\1</span>', t)


def bubble(text, rows=(), tap=None, cls=''):
    kb = ''.join('<div class="kr">%s</div>' % ''.join('<span class="kb%s">%s</span>' % (' tap' if b == tap else '', esc(b)) for b in r) for r in rows)
    return '<div class="bb %s"><div class="bt">%s</div>%s</div>' % (cls, linkify(esc(text)).replace('\n', '<br>'), '<div class="kbd">%s</div>' % kb if kb else '')


def L(vi, en, tag='span', attrs=''):
    return '<%s data-l="vi"%s>%s</%s><%s data-l="en"%s>%s</%s>' % (tag, attrs, vi, tag, tag, attrs, en, tag)


# --- man dau: tin chuyen tiep that (m1) -> ban tom tat that ---
post, summ, saved = ST('m1', 0), ST('m1', 1), ST('m1', 3)
RAW = post['text']
# manh trong tin goc -> khoa truong; dong tom tat bat dau bang bieu tuong -> khoa truong (mau nhan = bo 6 mau)
F = [('addr', 'Coral Bay Suites 1204, đường Hoàng Sa, Sơn Trà', 'blue'), ('rooms', '2PN 2WC', 'purple'), ('area', '68m2', 'teal'),
     ('addr', 'tầng 12', 'blue'), ('furn', 'full nội thất', 'green'), ('hl', 'view biển, gần biển', 'teal'),
     ('price', 'Giá 12.5tr/tháng', 'orange'), ('dep', 'cọc 1 tháng', 'orange'), ('term', 'thuê tối thiểu 6 tháng', 'purple'), ('phone', 'LH 0900000101', 'red')]
raw = html.escape(RAW, quote=False)
for k, frag, c in F:
    assert html.escape(frag) in raw, frag
    raw = raw.replace(html.escape(frag), '<mark data-f="%s" style="--c:var(--acc-%s)">%s</mark>' % (k, c, html.escape(frag)), 1)
COL = {k: c for k, _, c in F}
LINE = [('🏠', 'rooms'), ('📍', 'addr'), ('💰', 'price'), ('💵', 'dep'), ('📆', 'term'), ('📐', 'area'), ('🛏', 'rooms'), ('🛋', 'furn'),
        ('📱', 'phone'), ('📸', 'photo'), ('✨', 'hl'), ('•', 'hl')]
lines = []
for ln in summ['text'].split('\n'):
    k = next((kk for p, kk in LINE if ln.startswith(p)), None)
    if not ln.strip(): lines.append('<i class="sp"></i>'); continue
    st = ' style="--c:var(--acc-%s)"' % COL.get(k, 'blue') if k else ''
    lines.append('<span class="ln%s"%s%s>%s</span>' % (' f' if k else '', ' data-f="%s"' % k if k else '', st, esc(ln)))
img = post['photo']
HERO_DEMO = (
    '<div class="flow" aria-label="Minh hoạ: Daisy đọc một tin chuyển tiếp">'
    '<div class="col"><div class="who2">%s</div>'
    '<div class="bb me"><div class="fw">%s</div><div class="ph" data-f="photo" style="--c:var(--acc-green)"><img src="%s" alt="" loading="eager"></div>'
    '<div class="bt raw">%s</div></div></div>'
    '<div class="col"><div class="who2">Daisy</div>'
    '<div class="bb sum" id="sum"><div class="bt">%s</div><div class="kbd">%s</div></div>'
    '<div class="bb ok" id="ok"><div class="bt">%s</div></div>'
    '</div></div>' % (
        L('Bạn chuyển tiếp', 'You forward'), esc('Chuyển tiếp từ ' + post['fwd']), img, raw, ''.join(lines),
        ''.join('<div class="kr">%s</div>' % ''.join('<span class="kb%s">%s</span>' % (' tap' if b.startswith('✅') else '', esc(b)) for b in r) for r in ROWS(summ)),
        esc(saved['text'])))

# --- sau khi can vao kho: 4 tin that, dung thu tu ---
STEPS = [
    (L('Daisy tìm khách hợp', 'Daisy finds matching clients'),
     L('Vừa lưu căn, Daisy so với nhu cầu khách của bạn và nói rõ khớp ở điểm nào.', 'As soon as the home is saved, Daisy checks it against your clients and says what matches.', 'p'),
     bubble(ST('m1', 4)['text'], ROWS(ST('m1', 4)), tap='2. Gửi cho Emma Wilson')),
    (L('Tin cho khách, đúng ngôn ngữ của khách', 'A message for the client, in their language'),
     L('Tin soạn sẵn kèm link trang căn có ảnh và chi tiết. Bạn chép, gửi qua Zalo hay WhatsApp, rồi bấm đã gửi.', 'A ready message with a link to the home\'s page with photos and details. Copy it, send it on Zalo or WhatsApp, tap sent.', 'p'),
     bubble(ST('m1', 6)['text'], ROWS(ST('m1', 6)))),
    (L('Nhắc trước buổi xem', 'A reminder before the viewing'),
     L('Khách đặt lịch trên trang căn, bạn xác nhận giờ. 30 phút trước, Daisy nhắc đủ tên, số, căn nào.', 'The client books on the home page and you confirm a time. 30 minutes before, Daisy reminds you with the name, number and homes.', 'p'),
     bubble(ST('v2', 0)['text'], ROWS(ST('v2', 0)))),
    (L('Hỏi kết quả, ghi chốt', 'Ask how it went, log the deal'),
     L('Sau buổi xem Daisy hỏi khách thế nào. Một chạm là ghi, khách chốt thì ghi luôn giao dịch.', 'After the viewing Daisy asks how it went. One tap logs it; when the client signs, log the deal too.', 'p'),
     bubble(ST('v2', 6)['text'], ROWS(ST('v2', 6)), tap='🔑 Chốt') + bubble(ST('v2', 8)['text'], ROWS(ST('v2', 8)))),
]
SEQ = ''.join('<li><div class="st"><h3>%s</h3>%s</div><div class="sb">%s</div></li>' % s for s in STEPS)

MORE = [  # (vi tieu de, vi mo ta, en tieu de, en mo ta) - chi viec da co trong code (xem STORYBOARD v4/v5)
    ('Chấm điểm tin', 'Mỗi căn có điểm 0–100 và danh sách mục còn thiếu, thêm mục nào được bao nhiêu điểm.',
     'Listing score', 'Each home gets a 0–100 score and a list of what is missing, with the points each item adds.'),
    ('Căn trùng', 'Chuyển tiếp lại căn đã có: Daisy chỉ ra giá, ảnh nào đổi, bạn chọn cập nhật hay giữ riêng.',
     'Duplicates', 'Forward a home you already have: Daisy shows what changed and you choose to update or keep it separate.'),
    ('Bài đăng 5 ngôn ngữ', 'Từ thông tin căn, Daisy viết bài đăng tiếng Việt, Anh, Trung, Hàn, Nga để chép đi đăng.',
     'Posts in 5 languages', 'From the home\'s details Daisy writes posts in Vietnamese, English, Chinese, Korean and Russian.'),
    ('Đăng tìm liên môi giới', 'Chưa có căn hợp: đăng nhu cầu, không lộ tên và số khách. Môi giới có căn khớp đề xuất cho bạn.',
     'Agent network', 'No matching home: post the need without the client\'s name or number. Agents with a match propose to you.'),
    ('Căn cũ tự ẩn', 'Căn quá 60 ngày chưa xác nhận còn trống thì không hiện trong danh sách gửi khách.',
     'Old homes hidden', 'Homes not confirmed available for 60 days drop out of the send list.'),
    ('Thêm Daisy vào nhóm', 'Thêm bot vào nhóm chat có sẵn, tin đăng trong nhóm vào thẳng kho của người đăng.',
     'Add Daisy to a group', 'Add the bot to a group you already use; posts there go into the poster\'s own stock.'),
]
MOREL = ''.join('<li><h3>%s</h3>%s</li>' % (L(a, c), L(b, d, 'p')) for a, b, c, d in MORE)

lang = ST('e14', 0); req = ST('e11', 0)
BOT_MG = 'https://t.me/truenest_assistant_stagingbot'; BOT_KH = 'https://t.me/truenest_sale_stagingbot'

BODY = (
    '<header class="hd"><a class="brand" href="#top">TrueNest</a><div class="ctl">'
    '<button class="tg" id="langBtn" type="button" aria-label="Language / Ngôn ngữ"><span data-l="vi">English</span><span data-l="en">Tiếng Việt</span></button>'
    '<button class="tg" id="schemeBtn" type="button" aria-label="Sáng / Tối"><span data-l="vi">Nền tối</span><span data-l="en">Dark</span></button>'
    '<a class="go" href="%s">%s</a></div></header>' % (BOT_MG, L('Mở Daisy', 'Open Daisy'))
    + '<main id="top">'
    '<section class="hero"><div class="w">'
    + L('Chuyển tiếp tin.<br>Daisy nhập căn.', 'Forward the post.<br>Daisy adds the home.', 'h1')
    + '<div class="lede">' + L('Daisy là trợ lý Telegram cho môi giới cho thuê ở Đà Nẵng. Tin từ Zalo, Facebook hay nhóm chat thành căn trong kho của bạn, đủ giá, diện tích, liên hệ. Bạn chỉ xem lại và bấm lưu.',
                               'Daisy is a Telegram assistant for rental agents in Da Nang. Posts from Zalo, Facebook or group chats become homes in your stock, with price, size and contact. You just check and save.', 'p')
    + '<a class="cta" href="%s">%s</a></div>' % (BOT_MG, L('Mở Daisy trên Telegram', 'Open Daisy on Telegram'))
    + HERO_DEMO
    + '<button class="again" id="again" type="button">%s</button>' % L('Xem lại', 'Play again')
    + '</div></section>'

    '<section class="seq"><div class="w">'
    + L('Căn vào kho rồi, Daisy làm tiếp.', 'Once the home is in, Daisy keeps going.', 'h2')
    + L('Bốn tin dưới đây là tin thật của bot, theo đúng thứ tự một căn đi tới lúc chốt.', 'The four messages below are the bot\'s real messages, in the order a home goes from saved to signed.', 'p', ' class="sub"')
    + '<ol>' + SEQ + '</ol></div></section>'

    '<section class="more"><div class="w">'
    + L('Những việc nhỏ khác, cũng tự động.', 'The small jobs, handled too.', 'h2')
    + '<ul>' + MOREL + '</ul></div></section>'

    '<section class="ember" id="kh"><div class="w">'
    '<div class="et">' + L('Đang tìm nhà thuê ở Đà Nẵng?', 'Looking for a rental in Da Nang?', 'h2')
    + L('Nhắn Ember, trợ lý của người thuê. Nói nhu cầu một lần, bằng ngôn ngữ của bạn. Mỗi lượt tối đa 5 môi giới có căn khớp gửi đề xuất; không ai nhắn thẳng cho bạn. Chọn căn, đặt giờ xem ngay trong app.',
        'Message Ember, the renters\' assistant. Say what you need once, in your language. Up to 5 agents with matching homes send offers each round; nobody messages you directly. Pick homes and book a viewing in the app.', 'p')
    + '<a class="cta inv" href="%s">%s</a></div>' % (BOT_KH, L('Nhắn Ember', 'Message Ember'))
    + '<div class="eb">' + bubble(lang['text'], ROWS(lang), tap='English') + bubble(req['text'], ROWS(req), tap='Confirm') + '</div>'
    + '</div></section>'

    '<footer class="ft"><div class="w"><b>TrueNest</b><span>' + L('Đà Nẵng, 2026', 'Da Nang, 2026') + '</span>'
    '<a href="%s">Daisy</a><a href="%s">Ember</a></div></footer>' % (BOT_MG, BOT_KH)
    + '</main>'
)

HEAD_JS = ("(function(){var d=document.documentElement,q=new URLSearchParams(location.search);"
           "d.setAttribute('data-scheme',q.get('scheme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'));"
           "d.setAttribute('data-lang',q.get('lang')==='en'?'en':'vi');})();")
out_html = ('<!doctype html><html lang="vi" data-palette="clb"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<title>TrueNest · Daisy cho môi giới cho thuê</title><script>' + HEAD_JS + '</script>'
            '<style>' + TOKENS + '\n' + FONTS + '\n' + css + '</style></head><body>' + BODY
            + '<script>' + js + '</script></body></html>')
out = V7 / 'TrueNest-gioi-thieu-v7.html'
out.write_text(out_html, encoding='utf-8')
print(out, round(out.stat().st_size / 1e6, 2), 'MB')
