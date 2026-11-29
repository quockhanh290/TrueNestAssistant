"""Sinh v3/index.html: moi khoi = mot tinh nang + noi dau cua no, cao mot man hinh, scroll-snap. Chay: python gen_v3.py"""
import pathlib
HERE = pathlib.Path(__file__).resolve().parent
DAISY = 'https://t.me/truenest_assistant_stagingbot'
EMBER = 'https://t.me/truenest_sale_stagingbot'


def img(path, cls, alt, dark=True):
    d = f'<img class="d" src="{path[:-4]}-toi.jpg" alt="" width="600" height="1298" loading="lazy">' if dark else ''
    return f'<figure class="phone"><img class="l" src="{path}" alt="{alt}" width="600" height="1298" loading="lazy">{d}<figcaption>{cls}</figcaption></figure>'


def wait(label):
    return f'<figure class="phone wait"><div>Ảnh chờ dựng<br><b>{label}</b></div><figcaption>Chat</figcaption></figure>'


def block(n, who, q, p, chat, app, last=False, lang=''):
    c = img(chat[0], 'Chat với bot', chat[1]) if chat else wait('chat với bot')
    a = img(app[0], 'Mini app', app[1], app[2] if len(app) > 2 else True)
    bid = f'b{n}' + ('e' if 'data-l="en"' in lang else '')
    return (f'<section class="blk" id="{bid}"{lang}><div class="wrap"><div class="txt"><span class="who">{who}</span>'
            f'<h2>{q}</h2><p>{p}</p></div><div class="pair">{c}{a}</div></div></section>')


MG = 'Daisy · Môi giới'
KH = 'Ember · Người thuê'
B = []
B.append(block(1, MG, 'Vẫn còn quản lý tin đăng cho thuê thủ công?',
               'Daisy giúp bạn quản lý các căn cho thuê. Chỉ việc chuyển tiếp tin đăng, hoặc thêm Daisy vào nhóm Telegram có sẵn. Thiếu thông tin thì bổ sung 1–2 chạm, hoặc tự quản lý ngay trong mini app.',
               ('assets/chat-b1.jpg', 'Daisy tóm tắt tin chuyển tiếp'), ('assets/app-b1.jpg', 'Quản lý căn')))
B.append(block(2, MG, 'Giới thiệu căn không hợp, mất công mà không chốt được khách?',
               'Nhập nhu cầu khách một lần. Daisy xếp căn hợp nhất trong kho của bạn, bạn chọn tới 3 căn để gửi.',
               ('assets/chat-b2.jpg', 'Lưu khách, Tìm tin phù hợp'), ('../assets/mg-khop.jpg', 'Căn hợp với khách')))
B.append(block(3, MG, 'Có khách mà thiếu căn, lại phải đăng Facebook ngồi chờ?',
               'Bấm Đăng tìm liên môi giới: nhu cầu tới các môi giới có căn khớp. Tên và số điện thoại khách được giấu.',
               ('assets/chat-b3.jpg', 'Xác nhận đăng tìm'), ('../assets/mg-dang-tim.jpg', 'Chưa có căn khớp, Đăng tìm liên môi giới')))
B.append(block(4, MG, 'Căn đã thuê rồi mà vẫn bị chuyển tiếp khắp nhóm?',
               'Căn quá 60 ngày chưa xác nhận còn trống sẽ tự ẩn khỏi danh sách gửi. Cần thì bật Hiện cả căn cũ.',
               ('assets/chat-b4.jpg', 'Tin nhắc tin cũ'), ('../assets/mg-het-han.jpg', 'Công tắc Hiện cả căn cũ')))

K = []
K.append(block(11, KH, 'Hỏi đi hỏi lại từng môi giới cùng một việc?',
               'Nói nhu cầu một lần. Ember gửi tới các môi giới có căn hợp.', ('assets/chat-e11.jpg', 'Ember chat'), ('../assets/kh-nhu-cau.jpg', 'Màn nhu cầu thuê'), lang=' data-l="vi"'))
K.append(block(12, KH, 'Không có nguồn tin cậy, toàn spam không liên quan?',
               'Chỉ nhận căn khớp khu vực, giá, số phòng. Mỗi lượt tối đa 5 môi giới, không ai nhắn thẳng cho bạn.', ('assets/chat-e12.jpg', 'Ember chat'), ('../assets/kh-de-xuat.jpg', 'Màn Đề xuất'), lang=' data-l="vi"'))
K.append(block(13, KH, 'Tự hẹn giờ xem nhà với từng người?',
               'Chọn giờ rảnh trong app, môi giới chốt một giờ. Ember nhắc bạn trước buổi xem.', ('assets/chat-e13.jpg', 'Ember chat'), ('../assets/kh-chon-gio.jpg', 'Chọn giờ rảnh'), lang=' data-l="vi"'))
K.append(block(14, KH, 'Môi giới không nói được ngôn ngữ của mình?',
               'Dùng bot bằng English, Tiếng Việt, Русский, 中文, 한국어.', ('assets/chat-e14.jpg', 'Ember chat'), ('../assets/kh-trang-chinh.jpg', 'Trang chính Ember', False), lang=' data-l="vi"'))
KE = []
KE.append(block(11, KH, 'Asking every agent the same questions?', 'Say what you need once. Ember sends it to agents with matching homes.', ('assets/chat-e11.jpg', 'Ember chat'), ('../assets/kh-trang-chinh-en.jpg', 'Ember home', False), lang=' data-l="en"'))
KE.append(block(12, KH, 'No trusted source, just irrelevant spam?', 'You only get homes matching area, budget and bedrooms. Up to 5 agents per round, nobody messages you directly.', ('assets/chat-e12.jpg', 'Ember chat'), ('../assets/kh-de-xuat-en.jpg', 'Offers'), lang=' data-l="en"'))
KE.append(block(13, KH, 'Arranging every viewing yourself?', 'Pick free times in the app; the agent confirms one. Ember reminds you before the viewing.', ('assets/chat-e13.jpg', 'Ember chat'), ('../assets/kh-chon-gio.jpg', 'Pick free times'), lang=' data-l="en"'))
KE.append(block(14, KH, 'Agents who do not speak your language?', 'Use the bot in English, Tiếng Việt, Русский, 中文 or 한국어.', ('assets/chat-e14.jpg', 'Ember chat'), ('../assets/kh-trang-chinh-en.jpg', 'Ember home', False), lang=' data-l="en"'))

HERO = ('<section class="blk hero" id="top"><div class="wrap"><div class="txt"><span class="who">TrueNest · Đà Nẵng</span>'
        '<h1 data-l="vi">Giải pháp toàn diện cho thuê bất động sản</h1><h1 data-l="en">The end-to-end solution for rental agents and renters</h1>'
        '<p data-l="vi">Từ đăng tin đến chốt deal, cho môi giới và người tìm thuê.</p><p data-l="en">From listing to closing the deal, for agents and renters.</p>'
        f'<div class="btns"><a class="btn btn-primary" href="{DAISY}">Mở Daisy</a><a class="btn btn-ghost" href="{EMBER}">Mở Ember</a></div></div></div></section>')
STEPS = [('Đăng căn', 'List'), ('Khớp khách', 'Match'), ('Gửi căn', 'Send'), ('Lịch xem', 'Viewing'), ('Chốt deal', 'Close')]
E2E = ('<section class="blk e2e" id="e2e"><div class="wrap"><div class="txt"><span class="who"><span data-l="vi">Từ đầu đến cuối</span><span data-l="en">End to end</span></span><h2 data-l="vi">Một chuỗi, không đứt đoạn.</h2><h2 data-l="en">One chain, no gaps.</h2>'
       '<ol class="steps">' + ''.join(f'<li><span data-l="vi">{a}</span><span data-l="en">{b}</span></li>' for a, b in STEPS) + '</ol></div></div></section>')
WHY = ('<section class="blk why" id="why"><div class="wrap"><div class="txt"><span class="who"><span data-l="vi">Vì sao TrueNest ra đời</span><span data-l="en">Why TrueNest exists</span></span>'
       '<h2 data-l="vi">Tin cho thuê nằm rải khắp nơi. Môi giới và người thuê đều mất thời gian.</h2><h2 data-l="en">Rental listings are scattered everywhere. Agents and renters both lose time.</h2>'
       '<ul class="whyl"><li data-l="vi">Căn nằm trong nhóm chat, mỗi tin một kiểu, một căn bị đăng lại nhiều lần.</li><li data-l="vi">Người thuê hỏi từng môi giới, nhắc lại nhu cầu, tự canh lịch xem.</li><li data-l="vi">TrueNest gom tin thành một kho, khớp nhu cầu với đúng môi giới, giữ mọi thao tác ít nhất.</li>'
       '<li data-l="en">Homes sit in chat groups, every post different, one home reposted many times.</li><li data-l="en">Renters ask each agent, repeat their needs, and track viewings alone.</li><li data-l="en">TrueNest gathers posts into one stock, matches needs to the right agent, and keeps every step minimal.</li></ul></div></div></section>')
SOON = ('<section class="blk soon" id="sap-co"><div class="wrap"><div class="txt"><span class="who">Sắp có</span><h2>Còn nhiều việc nữa đang làm.</h2>'
        '<ul class="sooner"><li>Gõ @bot ở bất kỳ chat nào, ra căn dạng dòng <em>sắp có</em></li><li>Trang căn tự theo khách <em>sắp có</em></li>'
        '<li>Trợ lý soạn sẵn tin, bạn bấm gửi <em>sắp có</em></li></ul></div></div></section>')
KHO = '/kho'  # trang kho tin cong khai (route GET /kho trong webapp/server.py); duong dan tuong doi, ten mien that chon khi dung
CTA = ('<section class="blk cta" id="cta"><div class="wrap"><div class="txt"><h2 data-l="vi">Đang tìm nhà thuê ở Đà Nẵng?</h2><h2 data-l="en">Looking for a rental in Da Nang?</h2>'
       f'<div class="btns"><a class="btn btn-primary" href="{EMBER}"><span data-l="vi">Nhập nhu cầu thuê</span><span data-l="en">Tell Ember what you need</span></a>'
       f'<a class="btn btn-ghost" href="{KHO}"><span data-l="vi">Xem kho tin TrueNest</span><span data-l="en">Browse TrueNest listings</span></a></div>'
       '<p class="mono-h">Bản thử · Đà Nẵng · Liên hệ: <span class="ph">[chờ Khanh]</span></p></div></div></section>')

HEAD = '''<!doctype html>
<html lang="vi" data-palette="cl">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TrueNest · Trợ lý ảo cho thuê nhà Đà Nẵng</title>
<link rel="stylesheet" href="../../../webapp/static/v3/tokens.css"><link rel="stylesheet" href="../v2/fonts.css"><link rel="stylesheet" href="v3.css">
<script>(function(){var q=new URLSearchParams(location.search),s=q.get('scheme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');document.documentElement.setAttribute('data-scheme',s);document.documentElement.setAttribute('data-lang',q.get('lang')==='en'?'en':'vi');window.__q=q})();</script></head>'''
TOP = ('<header class="top"><a class="brand" href="#b1"><i></i>TrueNest</a><nav><a href="#b1">Môi giới</a><a id="navKh" href="#b11">Người thuê</a></nav>'
       '<div class="ctl"><button class="chip" id="langBtn" type="button" aria-label="Language">VI / EN</button><button class="chip" id="schemeBtn" type="button" aria-label="Sáng / Tối">◐</button></div></header>')
JS = ('var d=document.documentElement;document.getElementById("schemeBtn").onclick=function(){d.setAttribute("data-scheme",d.getAttribute("data-scheme")==="dark"?"light":"dark")};'
      'document.getElementById("langBtn").onclick=function(){var e=d.getAttribute("data-lang")!=="en";d.setAttribute("data-lang",e?"en":"vi");document.getElementById("navKh").setAttribute("href",e?"#b11e":"#b11")};')
html = HEAD + '<body>' + TOP + '<main>' + HERO + ''.join(B) + ''.join(K) + ''.join(KE) + E2E + WHY + SOON + CTA + '</main><script>' + JS + '</script></body></html>'
(HERE / 'index.html').write_text(html, encoding='utf-8')
print('ok')
