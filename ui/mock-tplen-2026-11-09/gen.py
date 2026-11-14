import os
D = os.path.dirname(os.path.abspath(__file__)) + os.sep


def head(t):
    return f'''<!doctype html>
<html lang="vi" data-scheme="dark">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{t}</title>
<link rel="stylesheet" href="../../webapp/static/v2/tokens.css">
<link rel="stylesheet" href="../mock-redesign-2026-11-05/mock.css">
<link rel="stylesheet" href="tplen.css">
<script src="tplen.js"></script>
</head>
<body class="has-bar">
<div class="hdr">TrueNest</div>
<div class="tl-head"><h1>Báo giá</h1><div class="tl-tags"><span class="tl-tag">Có sẵn</span></div></div>
'''


ctx = '''<div class="tl-ctx"><div class="grp"><div class="r" style="--sep:14px"><svg class="ic" viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/></svg><div class="r__t"><b>Anna K.</b><small>Căn 2PN, Sơn Trà · 12 triệu</small></div><span class="r__v">Đổi</span></div></div></div>'''
bar = '''<div class="bar"><button class="btn btn--t" type="button">Gửi qua Telegram</button><button class="btn btn--p" type="button">Sao chép tin</button></div>
</body></html>'''
ok = '<span class="tl-ok">Sẵn sàng gửi</span>'
seg = '''<div class="seg seg2" role="tablist" aria-label="Ngôn ngữ tin nhắn"><button role="tab" data-lang="vi" type="button"><span class="fl">VI</span>Tiếng Việt</button><button role="tab" data-lang="en" type="button"><span class="fl">EN</span>English</button></div>
<p class="tl-note" data-note></p>'''
card = f'<div class="tl-card"><div class="tl-text" data-text></div><div class="tl-foot">{ok}</div></div>\n'


def w(n, s):
    open(D + n, 'w', encoding='utf8').write(s)


w('a.html', head('TPLEN - phương án A') + seg + ctx + card + bar)
w('b.html', head('TPLEN - phương án B') + ctx + f'''<div class="tl-card"><div class="tl-bar"><span>Ngôn ngữ tin</span><span class="tl-chips" role="group" aria-label="Ngôn ngữ tin nhắn"><button type="button" data-lang="vi" aria-pressed="false">VI</button><button type="button" data-lang="en" aria-pressed="false">EN</button></span></div><div class="tl-text" data-text></div><div class="tl-foot">{ok}</div></div>
<p class="tl-note" data-note></p>
''' + bar)
sheet = '''<div class="tl-sheet-bg"><div class="tl-sheet" role="radiogroup" aria-label="Ngôn ngữ tin nhắn"><h2>Ngôn ngữ tin nhắn</h2>
<button type="button" class="tl-opt" role="radio" data-lang="vi" aria-checked="false"><span class="t"><b>Tiếng Việt</b><small>VI</small></span><span class="tl-radio"></span></button>
<button type="button" class="tl-opt" role="radio" data-lang="en" aria-checked="false"><span class="t"><b>English</b><small>EN</small></span><span class="tl-radio"></span></button>
<p class="tl-note" data-note style="padding-bottom:4px"></p></div></div>'''
row = '''<div class="grp" style="margin-top:12px"><button type="button" class="r" data-open-sheet style="width:100%;text-align:left;--sep:48px"><svg class="ic" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/></svg><span class="r__t"><b>Ngôn ngữ tin nhắn</b><small data-cur-sub></small></span><span class="r__v" data-cur></span><svg class="ic chev" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg></button></div>'''
w('c.html', head('TPLEN - phương án C') + ctx + row + card + sheet + bar)
