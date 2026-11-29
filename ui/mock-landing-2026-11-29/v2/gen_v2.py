"""Sinh A.html va B.html (mau landing huong A, B). Chay: python gen_v2.py"""
import pathlib
HERE = pathlib.Path(__file__).resolve().parent
DAISY = 'https://t.me/truenest_assistant_stagingbot'
EMBER = 'https://t.me/truenest_sale_stagingbot'


def ph(n, alt, dark=True):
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


def feat(n, t, p, alt, flip=False, dark=True):
    return f'<div class="feat{" flip" if flip else ""}"><div class="txt"><h3>{t}</h3><p>{p}</p></div><div class="shot">{ph(n, alt, dark)}</div></div>'


def fig(n, t, p, alt, dark=True):
    return f'<figure>{ph(n, alt, dark)}<figcaption class="cap"><h3>{t}</h3><p>{p}</p></figcaption></figure>'


A = HEAD + '\n<body class="A" id="top">\n' + TOP + f'''
<main>
<section class="hero"><div class="wrap"><div>
<h1>Trợ lý ảo cho thuê nhà Đà Nẵng</h1>
<p class="sub">Môi giới đăng căn và chốt lịch xem. Người thuê nhận đúng căn hợp.</p>
<div class="btns"><a class="btn btn-primary" href="#moi-gioi">Tôi là môi giới</a><a class="btn btn-ghost" href="#khach">Tôi đang tìm nhà</a></div></div>
{ph("mg-khop", "Màn căn hợp với khách")}</div></section>

<section class="aud" id="moi-gioi"><div class="wrap"><span class="sec-label">Môi giới</span>
{feat("mg-can-cho", "Chuyển tiếp là đăng căn", "Forward bài đăng, Daisy đọc ra thẻ căn.", "Màn Cần xem của môi giới")}
{feat("mg-khop", "Khớp khách với căn", "Nhập nhu cầu, Daisy xếp căn hợp nhất.", "Căn hợp với khách", True)}
{feat("mg-gui", "Gửi căn bằng một link", "Khách xem ảnh, bản đồ và tự đặt lịch xem.", "Chọn căn để gửi")}
<div class="btns"><a class="btn btn-primary" href="{DAISY}">Mở Daisy</a></div><p class="mono-h">@truenest_assistant_stagingbot</p>
</div></section>

<section class="aud alt" id="khach" data-lang="vi"><div class="wrap"><span class="sec-label">Người thuê · Renters</span>{LANGS}
<div class="vi" lang="vi">
{feat("kh-nhu-cau", "Nói nhu cầu một lần", "Bằng tiếng Anh, Việt, Nga, Trung hoặc Hàn.", "Màn nhu cầu thuê")}
{feat("kh-de-xuat", "Căn hợp, lưu hoặc bỏ", "Mỗi lượt tối đa 5 môi giới gửi căn.", "Màn Đề xuất", True)}
{feat("kh-chon-gio", "Đặt lịch xem trong app", "Chọn giờ rảnh, môi giới chốt giờ.", "Chọn giờ rảnh")}
<div class="btns"><a class="btn btn-primary" href="{EMBER}">Mở Ember</a></div></div>
<div class="en" lang="en">
{feat("kh-trang-chinh-en", "Say what you need once", "In English, Vietnamese, Russian, Chinese or Korean.", "Ember home screen", False, False)}
{feat("kh-de-xuat-en", "Matches: save or skip", "Homes from up to 5 agents at a time.", "Offers screen", True)}
{feat("kh-chon-gio", "Book viewings in the app", "Pick free times; the agent confirms.", "Pick free times")}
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
<h1>Cho thuê nhà Đà Nẵng, bớt việc vặt</h1>
<p class="sub">Hai bot Telegram: một cho môi giới, một cho người thuê.</p>
<div class="tabs" role="tablist"><button role="tab" id="tab-mg" aria-selected="true" aria-controls="p-mg">Môi giới</button><button role="tab" id="tab-kh" aria-selected="false" aria-controls="p-kh">Người thuê</button></div>
</div></section>

<div class="panel" id="p-mg" role="tabpanel" aria-labelledby="tab-mg"><section class="strip"><div class="wrap row3">
{fig("mg-can-cho", "Chuyển tiếp là đăng căn", "Forward bài đăng, Daisy đọc ra thẻ căn.", "Màn Cần xem của môi giới")}
{fig("mg-khop", "Khớp khách với căn", "Nhập nhu cầu, Daisy xếp căn hợp nhất.", "Căn hợp với khách")}
{fig("mg-gui", "Gửi căn bằng một link", "Khách xem ảnh, bản đồ và tự đặt lịch xem.", "Chọn căn để gửi")}
</div></section>
<div class="after"><div class="btns" style="justify-content:center"><a class="btn btn-primary" href="{DAISY}">Mở Daisy</a></div><p class="mono-h">@truenest_assistant_stagingbot</p></div></div>

<div class="panel" id="p-kh" role="tabpanel" aria-labelledby="tab-kh" hidden data-lang="vi"><div class="wrap" style="padding-top:26px;display:flex;justify-content:center">{LANGS}</div>
<div class="vi" lang="vi"><section class="strip"><div class="wrap row3">
{fig("kh-nhu-cau", "Nói nhu cầu một lần", "Bằng tiếng Anh, Việt, Nga, Trung hoặc Hàn.", "Màn nhu cầu thuê")}
{fig("kh-de-xuat", "Căn hợp, lưu hoặc bỏ", "Mỗi lượt tối đa 5 môi giới gửi căn.", "Màn Đề xuất")}
{fig("kh-chon-gio", "Đặt lịch xem trong app", "Chọn giờ rảnh, môi giới chốt giờ.", "Chọn giờ rảnh")}
</div></section><div class="after"><div class="btns" style="justify-content:center"><a class="btn btn-primary" href="{EMBER}">Mở Ember</a></div></div></div>
<div class="en" lang="en"><section class="strip"><div class="wrap row3">
{fig("kh-trang-chinh-en", "Say what you need once", "In English, Vietnamese, Russian, Chinese or Korean.", "Ember home screen", False)}
{fig("kh-de-xuat-en", "Matches: save or skip", "Homes from up to 5 agents at a time.", "Offers screen")}
{fig("kh-chon-gio", "Book viewings in the app", "Pick free times; the agent confirms.", "Pick free times")}
</div></section><div class="after"><div class="btns" style="justify-content:center"><a class="btn btn-primary" href="{EMBER}">Open Ember</a></div></div></div>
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
