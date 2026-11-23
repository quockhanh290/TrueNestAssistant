"""Mẫu tĩnh căn nhiều giá theo câu 51–54. Ảnh và khung từ mẫu kho đã duyệt; giá và thông số là GIẢ ĐỊNH.
Chạy: python build.py && python shoot.py. Không phải code sản phẩm."""
import math
import pathlib

H = pathlib.Path(__file__).resolve().parent
LF = "../mock-kho-lf-2026-11-22/"
MEDIAN = 12


def flagged(p, m):
    return p > 3 * m or p * 3 < m


def big_price(ps, m):
    """Câu 54: rẻ nhất trong vùng hợp lý."""
    ok = [p for p in ps if not flagged(p, m)]
    if not ok:
        return min(ps)
    anchor = min(ok, key=lambda p: (round(abs(math.log(p / m)), 12), p))
    return min(p for p in ok if p * 5 >= anchor * 4)


for prices, med, want in (([11, 12], 12, 11), ([5, 12], 10, 12), ([19, 25], 24, 25),
                          ([19, 25], 20, 19), ([11, 12, 120], 12, 11), ([1.2, 12], 10, 12)):
    assert big_price(prices, med) == want, (prices, med)

IC = {
    'pin': '<path d="M12 21s-7-6.2-7-11a7 7 0 0114 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    'cal': '<path d="M4 6h16v14H4zM4 10h16M8 3v4M16 3v4"/>',
    'photo': '<path d="M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4"/><circle cx="9" cy="9" r="1.2"/>',
    'eye': '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    'down': '<path d="M6 9l6 6 6-6"/>',
    'back': '<path d="M15 5l-7 7 7 7"/>',
    'moon': '<path d="M20 14a8 8 0 11-10-10 6.5 6.5 0 0010 10z"/>',
    'filter': '<path d="M4 6h16M7 12h10M10 18h4"/>',
    'info': '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>',
    'warn': '<path d="M12 4l9 16H3zM12 10v4M12 17v.01"/>',
    'users': '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-4 3-6 6-6s6 2 6 6M16 5a3 3 0 010 6M18 14c2 1 3 3 3 6"/>',
}

# id, ảnh, số ảnh có trong thư mục mẫu, số ghi trên huy hiệu, loại, diện tích + quận, khu, các giá
HOMES = {
    'gan':  ('f', 1, 8, 'Căn hộ · 1 PN', '45 m² · Sơn Trà', 'Mỹ Khê, Sơn Trà', [12.5, 13.5]),
    'xa':   ('q', 1, 6, 'Căn hộ · 2 PN', '68 m² · Ngũ Hành Sơn', 'Ngũ Hành Sơn', [5, 12]),
    'nham': ('p', 1, 8, 'Căn hộ · 1 PN', '40 m² · Ngũ Hành Sơn', 'Ngũ Hành Sơn', [1.2, 12]),
    'ba':   ('n', 1, 10, 'Nhà phố · 6 PN', '95 m² · Thanh Khê', 'Vĩnh Trung, Thanh Khê', [11, 12, 120]),
    'mot':  ('r', 1, 8, 'Căn hộ · 2 PN', '76 m² · Sơn Trà', 'Sơn Trà', [1.2]),
}


def ic(name, cls=''):
    return f'<svg class="i {cls}" viewBox="0 0 24 24" aria-hidden="true">{IC[name]}</svg>'


def money(p):
    return f'{p:g}tr'.replace('.', ',')


def src(prefix, i):
    name = {'q': 'q0', 'r': 'f3'}.get(prefix, f'{prefix}{i}')
    return f'{LF}img/{name}.jpg'


def flag(text='Giá có thể sai'):
    return f'<span class="flag">{ic("warn")}{text}</span>'


def is_best(prices, big):
    # Chữ "Giá tốt nhất" chỉ gắn khi không còn giá thường nào rẻ hơn, để không nói sai với khách.
    fine = [p for p in prices if not flagged(p, MEDIAN)]
    return len(prices) > 1 and bool(fine) and big == min(fine)


def best():
    return '<span class="best">Giá tốt nhất</span>'


def lead(big):
    return '' if flagged(big, MEDIAN) else ' lead'


def top(title, back=False):
    left = f'<button class="ibtn">{ic("back")}</button>' if back else '<button class="logo">TN</button>'
    return (f'<div class="top">{left}<h1>{title}</h1><label class="lsel"><select><option>VI</option></select>'
            f'{ic("down", "s")}</label><button class="ibtn">{ic("moon")}</button></div>')


def row(key):
    pre, _, count, kind, size, _, prices = HOMES[key]
    big = big_price(prices, MEDIAN)
    others = [p for p in sorted(prices) if p != big]
    fine = [p for p in others if not flagged(p, MEDIAN)]
    lines = ''
    if len(prices) > 1:
        lines += f'<div class="l3"><span class="nm">Gộp từ {len(prices)} tin đăng</span></div>'
    else:
        lines += '<div class="l3"><span class="av a1">E</span><span class="nm">Môi giới E</span></div>'
    if fine:
        lines += f'<div class="l4">Còn được rao ở {", ".join(money(p) for p in fine)}</div>'
    for p in others:
        if flagged(p, MEDIAN):
            lines += flag(f'{money(p)} · giá có thể sai')
    if flagged(big, MEDIAN):
        lines += flag()
    return (f'<div class="row" data-case="{key}"><div class="th"><img src="{src(pre, 0)}" alt="">'
            f'<span class="badge br">{ic("photo")}{count}</span></div>'
            f'<div class="tx"><div class="l1">{kind}</div><div class="l2">{size}</div>{lines}</div>'
            f'<div class="rc"><div class="price{lead(big)}">{money(big)}<small>/tháng</small></div>'
            f'{best() if is_best(prices, big) else ""}'
            f'<div class="upd">06/10</div></div></div>')


def listing():
    chips = f'<button class="chip">{ic("filter", "s")} Bộ lọc</button>' + ''.join(
        f'<button class="chip">{t} {ic("down", "s")}</button>' for t in ('Quận', 'Giá', 'PN'))
    return (top('Kho TrueNest') + '<div class="sub">Đà Nẵng · cập nhật hôm nay</div>'
            f'<div class="chips">{chips}</div><div class="group">{"".join(row(k) for k in HOMES)}</div>')


def detail(key):
    pre, have, count, kind, size, place, prices = HOMES[key]
    big = big_price(prices, MEDIAN)
    many = len(prices) > 1
    big_flag = flag() if flagged(big, MEDIAN) else ''
    pics = ''.join(f'<div class="ph"><img src="{src(pre, i)}" alt=""></div>' for i in range(have))
    out = (top('Chi tiết căn', True)
           + f'<div class="carw"><div class="car">{pics}</div><span class="badge">{ic("photo")}1/{count}</span></div>'
           + f'<div class="hero"><div class="p{lead(big)}"><span>{money(big)}</span><small>/tháng</small>{big_flag}{best() if is_best(prices, big) else ""}</div>'
             f'<div class="ty">{kind} · {size.split(" · ")[0]}</div><div class="ad">{ic("pin", "s")} {place}</div></div>')
    if many:
        rest = sorted((p for p in prices if p != big), key=lambda p: (flagged(p, MEDIAN), p))
        rows = ''
        for p in [big] + rest:
            text = 'Còn được rao ở mức này'
            if p == big:
                text = 'Giá tốt nhất' if is_best(prices, big) else 'Giá đang hiện ở trên'
            rows += (f'<div class="lv__r{" lv__r--lo" if p == big else ""}">'
                     f'<span class="lv__p">{money(p)}<small>/tháng</small></span>'
                     f'<span class="lv__t">{text}<small>1 tin đăng</small>{flag() if flagged(p, MEDIAN) else ""}</span></div>')
        out += (f'<div class="lv"><div class="lv__h"><b>Các mức giá</b><span>{ic("cal", "s")} Cập nhật 06/10/2026</span></div>'
                f'{rows}</div>'
                f'<div class="brk"><span class="av many">{ic("users")}</span><div><b>Gộp từ {len(prices)} tin đăng</b>'
                '<span>Yêu cầu được gửi tới mọi môi giới đang rao căn này</span></div></div>')
    else:
        out += '<div class="brk"><span class="av a1">E</span><div><b>Môi giới E</b><span>1 tin đăng</span></div></div>'
    out += (f'<div class="priv">{ic("info", "s")}<span>Số điện thoại môi giới được giữ kín. Bấm "Xin xem" để mở bot khách '
            'TrueNest trên Telegram và đặt lịch xem.</span></div><div class="pad"></div>'
            f'<div class="bar"><div class="info"><div class="p{lead(big)}">{money(big)}<small>/tháng</small></div>{big_flag}</div>'
            f'<a class="btn">{ic("eye", "s")} Xin xem</a></div>')
    return out


def write(name, title, body, scheme='light'):
    links = ''.join(f'<link rel="stylesheet" href="{u}">' for u in (
        '../../webapp/static/v2/tokens.css', '../mock-kho-2026-11-18/fonts.css',
        '../../webapp/static/kho/kho.css', LF + 'lf.css', 'gia.css'))
    (H / f'{name}.html').write_text(
        f'<!doctype html><html lang="vi" data-scheme="{scheme}"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>{title}</title>'
        f'{links}</head><body><div id="kho" style="width:390px;margin:0 auto;position:relative">{body}</div></body></html>',
        encoding='utf-8')


def sheet(name, title, phones, note):
    figs = ''.join(f'<figure><div class="phone"><iframe src="{p}.html"></iframe></div>'
                   f'<figcaption><b>{head}</b><br>{text}</figcaption></figure>' for p, head, text in phones)
    links = ''.join(f'<link rel="stylesheet" href="{u}">' for u in (
        '../../webapp/static/v2/tokens.css', '../mock-kho-2026-11-18/fonts.css', LF + 'sheet.css'))
    (H / f'{name}.html').write_text(
        f'<!doctype html><html lang="vi" data-scheme="dark"><head><meta charset="utf-8"><title>{title}</title>{links}</head>'
        f'<body><h1>{title}</h1><div class="row">{figs}</div><p class="note">{note}</p></body></html>', encoding='utf-8')


write('list', 'Danh sách', listing())
for k in HOMES:
    write(k, 'Chi tiết căn', detail(k), 'dark' if k == 'ba' else 'light')

NOTE = ('GIẢ ĐỊNH để xem bố cục: ảnh là ảnh tin thật từ mẫu đã duyệt (căn cuối dùng lại bộ ảnh căn đầu), còn giá, thông số, việc các tin là cùng một căn '
        'và mức khu thường 12tr đều đặt ra cho mẫu, không phải giá thật của các căn trong ảnh. '
        'Chữ CHỜ DUYỆT: "Giá tốt nhất" (chỉ khi không có giá thường nào rẻ hơn), "Giá đang hiện ở trên" (ca còn lại) và chỗ đặt nhãn "Giá có thể sai".')
sheet('sheet-1', 'Căn nhiều giá, bản 2 (1/2): giá tốt nhất nổi bật', [
    ('list', 'Danh sách', 'Giá chính to, màu xanh lá. Giá khác lùi về chữ xám. Giá bị ghi có nhãn riêng.'),
    ('gan', '12,5 và 13,5: hai giá gần nhau', '12,5 vừa hợp lý vừa rẻ nhất nên có chữ Giá tốt nhất. 13,5 lùi xuống.'),
    ('xa', '5 và 12: rẻ hơn nhiều, chưa tới 3 lần', '12 vẫn nổi bật và là giá Xin xem, nhưng KHÔNG ghi Giá tốt nhất vì khách thấy 5 rẻ hơn.'),
], NOTE)
sheet('sheet-2', 'Căn nhiều giá, bản 2 (2/2): giá có thể sai', [
    ('nham', '1,2 và 12: một giá bị ghi', 'Giá to 12. Giá 1,2 vẫn hiện, kèm nhãn.'),
    ('ba', '11, 12 và 120: ba giá, nền tối', 'Giá to 11. Giá 12 hiện thường. Giá 120 kèm nhãn.'),
    ('mot', 'Chỉ có 1,2: giá nào cũng bị ghi', 'Giá có thể sai thì không tô xanh. Nhãn đi theo giá to và giá ở nút Xin xem.'),
], NOTE)
for k, v in HOMES.items():
    print(k, v[-1], '->', big_price(v[-1], MEDIAN), 'flag', [p for p in v[-1] if flagged(p, MEDIAN)])
