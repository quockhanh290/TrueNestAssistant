"""Sinh A.html va B.html (mau landing huong A, B). Chay: python gen_v2.py"""
import pathlib
HERE = pathlib.Path(__file__).resolve().parent
DAISY = 'https://t.me/truenest_assistant_stagingbot'
EMBER = 'https://t.me/truenest_sale_stagingbot'


def ph(n, alt, dark=True):
    if n is None:
        return f'<figure class="phone wait"><div>Ảnh chờ chụp<br><b>{alt}</b></div></figure>'
    d = f'<img class="d" src="../assets/{n}-toi.jpg" alt="" width="600" height="1298">' if dark else ''
    return f'<figure class="phone"><img class="l" src="../assets/{n}.jpg" alt="{alt}" width="600" height="1298">{d}</figure>'


HEAD = '''<!doctype html>
<html lang="vi" data-palette="cl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TrueNest · Trợ lý ảo cho thuê nhà Đà Nẵng</title>
<link rel="stylesheet" href="../../../webapp/static/v3/tokens.css">
<link rel="stylesheet" href="fonts.css">
<link rel="stylesheet" href="lp.css">
<script>(function(){var q=new URLSearchParams(location.search),s=q.get('scheme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');document.documentElement.setAttribute('data-scheme',s);window.__q=q})();</script>
</head>'''
TOP = '<header class="top"><div class="wrap"><a class="brand" href="#top"><i></i>TrueNest</a><button class="chip" id="schemeBtn" type="button" aria-label="Sáng / Tối">◐</button></div></header>'
FAQ = '''<section class="faq" id="hoi-dap"><div class="wrap"><h2>Hỏi đáp</h2>
<details><summary>Có mất phí không?</summary><p>Không. Bản thử miễn phí.</p></details>
<details><summary>Bot có tự nhắn khách không?</summary><p>Không. Môi giới copy tin và tự gửi.</p></details>
<details><summary>Số điện thoại khách có bị lộ không?</summary><p>Liên hệ chỉ mở khi lịch xem được chốt.</p></details>
<details><summary>Hỗ trợ ngôn ngữ nào?</summary><p>English, Tiếng Việt, Русский, 中文, 한국어.</p></details>
</div></section>'''
FOOT = '<footer><div class="wrap row"><span>Bản thử · Đà Nẵng</span><span>Liên hệ: <span class="ph">[chờ Khanh]</span></span></div></footer>'
JS = '''var d=document.documentElement;document.getElementById('schemeBtn').onclick=function(){d.setAttribute('data-scheme',d.getAttribute('data-scheme')==='dark'?'light':'dark')};
document.querySelectorAll('[data-lang]').forEach(function(box){var l=box.querySelector('.langs');if(!l)return;function set(x){box.setAttribute('data-lang',x);l.querySelectorAll('button').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.l===x)})}
l.querySelectorAll('button').forEach(function(b){b.onclick=function(){set(b.dataset.l)}});if(window.__q.get('lang')==='en')set('en')});'''
LANGS = '<div class="langs" role="group" aria-label="Language"><button class="chip" type="button" data-l="vi" aria-pressed="true">VI</button><button class="chip" type="button" data-l="en" aria-pressed="false">EN</button></div>'

ICON = {
 'link': '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
 'check': '<path d="M4 12l5 5L20 6"/>',
 'bell': '<path d="M6 17V11a6 6 0 0 1 12 0v6l2 2H4zM10 21h4"/>',
 'lock': '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
 'globe': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
 'cols': '<rect x="4" y="5" width="7" height="14" rx="1.5"/><rect x="13" y="5" width="7" height="14" rx="1.5"/>',
 'free': '<path d="M12 3l2.6 5.4 5.9.9-4.3 4.1 1 5.9L12 16.6 6.8 19.3l1-5.9L3.5 9.3l5.9-.9z"/>',
}


def pains(items):
    """items: [(cau, nguon)]; nguon chi ghi trong chu thich HTML, khong hien tren trang."""
    li = ''.join(f'<li><span class="pn mono">{i}</span><span>{t}</span></li><!-- nguon: {src} -->' for i, (t, src) in enumerate(items, 1))
    return f'<ul class="pains">{li}</ul>'


def pro(items):
    li = ''.join(f'<li><svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON[k]}</svg><span>{t}</span></li>' for k, t in items)
    return f'<ul class="pro">{li}</ul>'


MG1 = 'Giới thiệu căn không hợp, mất công không chốt.<!-- nguon: Khanh 29/11 -->'
MG2 = 'Có khách mà thiếu căn, phải đăng Facebook chờ.<!-- nguon: Khanh 29/11 -->'
MG3 = 'Căn đã thuê vẫn bị chuyển tiếp khắp nhóm.<!-- nguon: Khanh 29/11 -->'
KV1 = 'Không có nguồn tin cậy, toàn spam không liên quan.<!-- nguon: Khanh 29/11; docs/pilot/ten-mo-ta-bot-duyet-lan-cuoi.md:124 -->'
KV2 = 'Hỏi đi hỏi lại từng môi giới cùng một việc.<!-- nguon: Khanh 29/11 -->'
KV3 = 'Tự hẹn giờ xem nhà với từng người.<!-- nguon: Khanh 29/11 -->'
KE1 = 'No trusted source, just irrelevant spam.'
KE2 = 'Asking every agent the same questions.'
KE3 = 'Arranging every viewing by yourself.'
PRO_MG = pro([('link', 'Link căn có ảnh, bản đồ'), ('check', 'Chỉ gửi căn đủ giá, ảnh'), ('bell', 'Nhắc giờ trước buổi xem'), ('lock', 'Liên hệ mở khi chốt lịch')])
PRO_KH_VI = pro([('globe', 'Xem bằng 5 ngôn ngữ'), ('cols', 'Ảnh, so sánh ở một chỗ'), ('lock', 'Liên hệ hiện khi chốt lịch'), ('free', 'Bản thử miễn phí')])
PRO_KH_EN = pro([('globe', 'Use it in 5 languages'), ('cols', 'Photos and comparison in one place'), ('lock', 'Contact shown once confirmed'), ('free', 'Free during the trial')])


def feat(n, t, p, alt, flip=False, dark=True, pain=''):
    pn = f'<span class="pain">{pain}</span>' if pain else ''
    return f'<div class="feat{" flip" if flip else ""}"><div class="txt">{pn}<h3>{t}</h3><p>{p}</p></div><div class="shot">{ph(n, alt, dark)}</div></div>'


def fig(n, t, p, alt, dark=True, pain=''):
    pn = f'<span class="pain">{pain}</span>' if pain else ''
    return f'<figure>{ph(n, alt, dark)}<figcaption class="cap">{pn}<h3>{t}</h3><p>{p}</p></figcaption></figure>'


A = HEAD + '\n<body class="A" id="top">\n' + TOP + f'''
<main>
<section class="hero"><div class="wrap"><div>
<h1>Đúng căn, đúng khách, ngay trong Telegram</h1>
<p class="sub">Daisy giúp môi giới. Ember giúp người thuê.</p>
<div class="btns"><a class="btn btn-primary" href="#moi-gioi">Tôi là môi giới</a><a class="btn btn-ghost" href="#khach">Tôi đang tìm nhà</a></div></div>
{ph("mg-khop", "Màn căn hợp với khách")}</div></section>

<section class="aud" id="moi-gioi"><div class="wrap"><span class="sec-label">Môi giới</span>
{feat("mg-khop", "Khớp khách với căn", "Nhập nhu cầu, Daisy xếp căn hợp nhất.", "Căn hợp với khách", False, True, MG1)}
{feat("mg-dang-tim", "Đăng tìm liên môi giới", "Chưa có căn khớp, nhờ môi giới khác tìm giúp.", "Đăng tìm liên môi giới", True, True, MG2)}
{feat("mg-het-han", "Căn quá 60 ngày tự ẩn", "Chưa xác nhận còn trống thì không bị gửi đi.", "Căn quá 60 ngày bị ẩn", False, True, MG3)}
{PRO_MG}
<div class="btns"><a class="btn btn-primary" href="{DAISY}">Mở Daisy</a></div><p class="mono-h">@truenest_assistant_stagingbot</p>
</div></section>

<section class="aud alt" id="khach" data-lang="vi"><div class="wrap"><span class="sec-label">Người thuê · Renters</span>{LANGS}
<div class="vi" lang="vi">
{feat("kh-de-xuat", "Chỉ nhận căn hợp", "Lưu hoặc bỏ. Mỗi lượt tối đa 5 môi giới.", "Màn Đề xuất", False, True, KV1)}
{feat("kh-nhu-cau", "Nói nhu cầu một lần", "Bằng tiếng Anh, Việt, Nga, Trung hoặc Hàn.", "Màn nhu cầu thuê", True, True, KV2)}
{feat("kh-chon-gio", "Đặt lịch xem trong app", "Chọn giờ rảnh, môi giới chốt giờ.", "Chọn giờ rảnh", False, True, KV3)}
{PRO_KH_VI}
<div class="btns"><a class="btn btn-primary" href="{EMBER}">Mở Ember</a></div></div>
<div class="en" lang="en">
{feat("kh-de-xuat-en", "Only homes that fit", "Save or skip. Up to 5 agents per round.", "Offers screen", False, True, KE1)}
{feat("kh-trang-chinh-en", "Say what you need once", "In English, Vietnamese, Russian, Chinese or Korean.", "Ember home screen", True, False, KE2)}
{feat("kh-chon-gio", "Book viewings in the app", "Pick free times; the agent confirms.", "Pick free times", False, True, KE3)}
{PRO_KH_EN}
<div class="btns"><a class="btn btn-primary" href="{EMBER}">Open Ember</a></div></div>
<p class="mono-h">@truenest_sale_stagingbot</p>
</div></section>
</main>
{FAQ}
{FOOT}
<script>{JS}</script>
</body></html>'''

B = HEAD + '\n<body class="B" id="top">\n' + TOP + f'''
<main>
<section class="hero"><div class="wrap">
<h1>Môi giới gặp người thuê, ngay trên Telegram</h1>
<p class="sub">Daisy giúp môi giới. Ember giúp người thuê.</p>
<div class="tabs" role="tablist"><button role="tab" id="tab-mg" aria-selected="true" aria-controls="p-mg">Môi giới</button><button role="tab" id="tab-kh" aria-selected="false" aria-controls="p-kh">Người thuê</button></div>
</div></section>

<div class="panel" id="p-mg" role="tabpanel" aria-labelledby="tab-mg"><section class="strip"><div class="wrap row3">
{fig("mg-khop", "Khớp khách với căn", "Nhập nhu cầu, Daisy xếp căn hợp nhất.", "Căn hợp với khách", True, MG1)}
{fig("mg-dang-tim", "Đăng tìm liên môi giới", "Chưa có căn khớp, nhờ môi giới khác tìm giúp.", "Đăng tìm liên môi giới", True, MG2)}
{fig("mg-het-han", "Căn quá 60 ngày tự ẩn", "Chưa xác nhận còn trống thì không bị gửi đi.", "Căn quá 60 ngày bị ẩn", True, MG3)}
</div></section>
<div class="wrap">{PRO_MG}</div>
<div class="after"><div class="btns" style="justify-content:center"><a class="btn btn-primary" href="{DAISY}">Mở Daisy</a></div><p class="mono-h">@truenest_assistant_stagingbot</p></div></div>

<div class="panel" id="p-kh" role="tabpanel" aria-labelledby="tab-kh" hidden data-lang="vi"><div class="wrap" style="padding-top:26px;display:flex;justify-content:center">{LANGS}</div>
<div class="vi" lang="vi"><section class="strip"><div class="wrap row3">
{fig("kh-de-xuat", "Chỉ nhận căn hợp", "Lưu hoặc bỏ. Mỗi lượt tối đa 5 môi giới.", "Màn Đề xuất", True, KV1)}
{fig("kh-nhu-cau", "Nói nhu cầu một lần", "Bằng tiếng Anh, Việt, Nga, Trung hoặc Hàn.", "Màn nhu cầu thuê", True, KV2)}
{fig("kh-chon-gio", "Đặt lịch xem trong app", "Chọn giờ rảnh, môi giới chốt giờ.", "Chọn giờ rảnh", True, KV3)}
</div></section><div class="wrap">{PRO_KH_VI}</div><div class="after"><div class="btns" style="justify-content:center"><a class="btn btn-primary" href="{EMBER}">Mở Ember</a></div></div></div>
<div class="en" lang="en"><section class="strip"><div class="wrap row3">
{fig("kh-de-xuat-en", "Only homes that fit", "Save or skip. Up to 5 agents per round.", "Offers screen", True, KE1)}
{fig("kh-trang-chinh-en", "Say what you need once", "In English, Vietnamese, Russian, Chinese or Korean.", "Ember home screen", False, KE2)}
{fig("kh-chon-gio", "Book viewings in the app", "Pick free times; the agent confirms.", "Pick free times", True, KE3)}
</div></section><div class="wrap">{PRO_KH_EN}</div><div class="after"><div class="btns" style="justify-content:center"><a class="btn btn-primary" href="{EMBER}">Open Ember</a></div></div></div>
<p class="mono-h" style="text-align:center;padding-bottom:30px">@truenest_sale_stagingbot</p></div>
</main>
{FAQ}
{FOOT}
<script>{JS}
(function(){{var t={{mg:document.getElementById('tab-mg'),kh:document.getElementById('tab-kh')}},p={{mg:document.getElementById('p-mg'),kh:document.getElementById('p-kh')}};
function show(k){{for(var x in t){{t[x].setAttribute('aria-selected',x===k);p[x].hidden=x!==k}}}}
t.mg.onclick=function(){{show('mg')}};t.kh.onclick=function(){{show('kh')}};if(window.__q.get('tab')==='kh')show('kh')}})();</script>
</body></html>'''

(HERE / 'A.html').write_text(A, encoding='utf-8')
(HERE / 'B.html').write_text(B, encoding='utf-8')
print('ok')
