"""Them 2 khoi tieu de nhom (Danh cho moi gioi / Danh cho nguoi thue, vi+en) vao landing_template.html + CSS + nav. Idempotent."""
import pathlib, html
R = pathlib.Path(__file__).resolve().parents[3]
T = R / 'webapp/landing_template.html'; C = R / 'webapp/static/landing/landing.css'; J = R / 'webapp/static/landing/landing.js'
def grp(sid, lang, who, title, sub, chips):
    a = ' data-l="%s"' % lang if lang else ''
    return ('<section class="blk grp" id="%s"%s><div class="wrap"><div class="txt"><span class="who">%s</span><h2>%s</h2><p>%s</p>'
            '<ul class="chips">%s</ul></div></div></section>') % (sid, a, who, html.escape(title), html.escape(sub), ''.join('<li>%s</li>' % html.escape(c) for c in chips))
MG = grp('mg', '', 'Daisy · Trợ lý của môi giới', 'Dành cho môi giới', 'Bot Telegram làm phần nhập liệu và theo dõi, mini app để xem và sửa. Sáu việc bạn dùng hằng ngày:',
         ['Forward tin tạo căn', 'Điểm chất lượng tin', 'Khớp căn ↔ khách hai chiều', 'Trang chia sẻ cho khách', 'Tin nhắn đa ngôn ngữ', 'Đăng tìm liên môi giới'])
KH = grp('kh', 'vi', 'Ember · Trợ lý của người thuê', 'Dành cho người thuê', 'Nói nhu cầu một lần, nhận căn khớp từ các môi giới, đặt giờ xem ngay trong app.',
         ['Một yêu cầu, nhiều môi giới', 'Chỉ căn khớp, không spam', 'Đặt giờ xem, có nhắc', '5 ngôn ngữ'])
KE = grp('kh-en', 'en', 'Ember · For renters', 'For renters', 'Say what you need once, get matching homes from agents, book a viewing in the app.',
         ['One request, many agents', 'Only matching homes, no spam', 'Book a viewing, get a reminder', '5 languages'])
h = T.read_text(encoding='utf-8')
if 'id="mg"' not in h:
    k = h.index('<section class="blk" id="b1"'); h = h[:k] + MG + h[k:]
    k = h.index('<section class="blk" id="renter"'); h = h[:k] + KH + KE + h[k:]
    h = h.replace('<a href="#b1">Môi giới</a>', '<a href="#mg">Môi giới</a>').replace('<a class="brand" href="#b1">', '<a class="brand" href="#top">')
    h = h.replace('href="#renter">Người thuê', 'href="#kh">Người thuê')
    T.write_text(h, encoding='utf-8')
c = C.read_text(encoding='utf-8')
if '.grp' not in c:
    c += '\n.grp{padding-block:56px 8px}.grp .txt{max-width:640px}.grp h2{font-size:clamp(30px,4vw,44px)}\n.chips{list-style:none;padding:0;margin-top:18px;display:flex;flex-wrap:wrap;gap:8px}\n.chips li{border:1px solid var(--b-line);border-radius:999px;padding:6px 12px;font-size:15px}\n'
    C.write_text(c, encoding='utf-8')
j = J.read_text(encoding='utf-8')
j = j.replace("en ? '#renter-en' : '#renter'", "en ? '#kh-en' : '#kh'"); J.write_text(j, encoding='utf-8')
print('ok')
