# Sinh D-mot-man-nhieu-kieu-xem.html.  Chay: python gen_d.py   |  chup + do: python shot_d.py
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
HOUSE = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/></svg>'
CHEV = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M9 5l7 7-7 7"/></svg>'
CK = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'
M = {'L': ('Linh Trần', 'Linh', 'var(--acc-blue)'), 'M': ('Mai Phạm', 'Mai', 'var(--acc-purple)'),
     'T': ('Tuấn Võ', 'Tuấn', 'var(--acc-teal)'), 'H': ('Hùng Lê', 'Hùng', 'var(--acc-orange)')}
FULL = {'Mai': 'Mai Phạm', 'Linh': 'Linh Trần', 'Tuấn': 'Tuấn Võ'}
SEL = {'L', 'M'}   # môi giới đã chọn
SENT = {'T'}       # đã gửi liên hệ
# id, mg, tên, màu ảnh, giá hiển thị, giá số, cọc, m2, PN/WC, khu, nội thất, thú cưng, trống, khớp, trùng
D = [
 ('a', 'L', 'Monarchy 2PN', 'var(--acc-orange)', '11', 11, '2 tháng', 68, '2PN · 2WC', 'Sơn Trà', 'Đầy đủ', 'Nuôi được', '1/11', 5, 'Mai: 10,5tr'),
 ('c', 'T', 'Sơn Thuỷ 2PN', 'var(--acc-purple)', '12,5', 12.5, '2 tháng', 74, '2PN · 2WC', 'Sơn Trà', 'Đầy đủ', 'Nuôi được', '1/11', 5, 'Linh: 12tr'),
 ('b', 'M', 'Monarchy 2PN', 'var(--acc-green)', '10,5', 10.5, '1 tháng', 68, '2PN · 2WC', 'Sơn Trà', 'Đầy đủ', 'Hỏi chủ nhà', '3/11', 4, 'Linh: 11tr'),
 ('d', 'L', 'Sơn Thuỷ 2PN', 'var(--acc-red)', '12', 12, '2 tháng', 70, '2PN · 1WC', 'Sơn Trà', 'Cơ bản', 'Không', '1/11', 4, 'Tuấn: 12,5tr'),
 ('e', 'H', 'Pearl 2PN', 'var(--acc-teal)', '12', 12, '1 tháng', 65, '2PN · 1WC', 'Ngũ Hành Sơn', 'Đầy đủ', 'Nuôi được', '5/11', 4, None)]
minp = min(x[5] for x in D); maxm = max(x[7] for x in D); maxk = max(x[13] for x in D)


def ph(c, w, h, r=6):
    return f'<div class="ph" style="width:{w}px;height:{h}px;--h:{c};border-radius:{r}px">{HOUSE}</div>'


def ck(on):
    return f'<span class="ck{" on" if on else ""}">{CK if on else ""}</span>'


def cheaper(x):
    # chỉ căn có bản trùng RẺ HƠN mới hiện câu; rẻ nhất nhóm và không trùng: không hiện gì
    return bool(x[14]) and float(x[14].split(': ')[1].replace('tr', '').replace(',', '.')) < x[5]


def gap(x):
    # mức chênh = giá căn này trừ giá thấp nhất trong nhóm trùng, in dạng chung: 500k, 1tr, 1,5tr
    low = float(x[14].split(': ')[1].replace('tr', '').replace(',', '.'))
    d = round(x[5] - low, 2)
    if d < 1:
        return f'{round(d * 1000)}k'
    return f'{d:g}'.replace('.', ',') + 'tr'


def nego(x):
    return f'Có môi giới đang đăng căn này rẻ hơn {gap(x)}, có thể thương lượng'


def segmented(view):
    c = lambda v: ' class="on"' if v == view else ''
    return (f'<div class="seg" role="tablist"><button{c("mg")} data-v="mg" role="tab">Theo môi giới</button>'
            f'<button{c("cmp")} data-v="cmp" role="tab">So sánh căn</button></div>')


SUMMARY = '<div class="sum"><span class="pill g">4 môi giới</span><span class="pill">5 căn</span><span class="pill q">Tuấn đã gửi</span></div>'


def mg_view():
    out = '<div class="sec" style="margin-top:10px">Đề xuất từ môi giới · chọn bao nhiêu tuỳ ý</div>'
    for k in ['L', 'M', 'T', 'H']:
        its = [x for x in D if x[1] == k]
        name, _, col = M[k]
        best = max(x[13] for x in its)
        lo = min(its, key=lambda x: x[5])[4]
        sel = k in SEL
        right = '<span class="sentlb">Đã gửi liên hệ</span>' if k in SENT else ck(sel)
        out += (f'<div class="card" style="{"box-shadow:inset 0 0 0 2px var(--c-primary)" if sel else ""}"><div class="row" style="padding:10px 4px 6px 12px">'
                f'<span class="av" style="background:{col}">{name[0]}</span><div style="flex:1;min-width:0"><b style="font:600 15px/20px var(--f-body)">{name}</b>'
                f'<div class="dim">{len(its)} căn · từ <span class="num">{lo}tr</span> · khớp tốt nhất {best}/5</div></div>{right}</div>')
        for x in its:
            dup = f'<div class="dup">{nego(x)}</div>' if cheaper(x) else ''
            out += (f'<div class="row it" style="padding:6px 8px 6px 12px;border-top:1px solid var(--c-border)">{ph(x[3], 52, 52, 8)}'
                    f'<div style="flex:1;min-width:0"><b style="font:600 14px/18px var(--f-body)">{x[2]}</b><div class="dim">{x[9]} · {x[7]}m² · Khớp {x[13]}/5</div>'
                    f'<div><span class="num" style="font-size:15px">{x[4]}tr</span>/tháng</div>{dup}</div><span style="color:var(--c-chevron)">{CHEV}</span></div>')
        out += '</div>'
    return out


def cmp_view():
    n = len(D)
    h = f'<div class="tbl" id="tbl"><div class="g" style="grid-template-columns:76px repeat({n},118px)">'
    h += '<div class="lbl corner"><span class="dim">Căn</span></div>'
    for x in D:
        h += f'<div class="hdc">{ph(x[3], 106, 38, 6)}<div class="nm">{x[2]}</div></div>'
    h += '<div class="lbl corner2"><span class="dim">Môi giới</span></div>'
    for x in D:
        name, short, col = M[x[1]]
        sel = x[1] in SEL; sent = x[1] in SENT
        h += (f'<div class="hdc2"><div class="mgb{" on" if sel else ""}{" sent" if sent else ""}"><span class="av2" style="background:{col}">{name[0]}</span>'
              f'<span class="mn">{short if not sent else "Đã gửi"}</span>{"" if sent else ck(sel)}</div></div>')
    rows = [('Giá/tháng', lambda x: f'<span class="num">{x[4]}tr</span>', lambda x: x[5] == minp),
            ('Khớp', lambda x: f'<span class="num">{x[13]}/5</span>', lambda x: x[13] == maxk),
            ('Khu', lambda x: x[9], None),
            ('Diện tích', lambda x: f'<span class="num">{x[7]}</span>m²', lambda x: x[7] == maxm),
            ('PN · WC', lambda x: x[8], None), ('Cọc', lambda x: x[6], None), ('Nội thất', lambda x: x[10], None),
            ('Thú cưng', lambda x: x[11], None), ('Trống từ', lambda x: x[12], None)]
    for lab, f, b in rows:
        h += f'<div class="lbl">{lab}</div>'
        for x in D:
            h += f'<div class="v{" best" if (b and b(x)) else ""}">{f(x)}</div>'
    h += '<div class="lbl" id="lastlbl">Thương lượng</div>'
    for x in D:
        h += f'<div class="v dupv">Rẻ hơn {gap(x)}</div>' if cheaper(x) else '<div class="v no">—</div>'
    h += '</div></div>'
    h += '<div class="key" id="lastel"><span class="kb"></span>Ô xanh = tốt nhất ở hàng đó. Vuốt bảng ngang để xem 2 căn còn lại.</div>'
    return h


BOT = '<div class="bot" id="bot"><button class="btn">Liên hệ 2 môi giới đã chọn</button></div>'


def sheet():
    x = D[0]; name, short, col = M[x[1]]
    return ('<div class="scrim"></div><div class="sheet"><div class="grab"></div>'
            f'<div class="row" style="align-items:flex-start;gap:12px">{ph(x[3], 72, 72, 10)}<div style="flex:1;min-width:0"><b style="font:600 16px/20px var(--f-body)">{x[2]}</b>'
            f'<div class="dim">{x[9]} · {x[7]}m² · {x[8]} · Khớp {x[13]}/5</div><div style="margin-top:2px"><span class="num" style="font-size:18px">{x[4]}tr</span>/tháng · cọc {x[6]}</div></div></div>'
            f'<div class="row" style="margin-top:10px"><span class="av" style="background:{col};width:28px;height:28px;font-size:13px">{name[0]}</span><span><b>{name}</b> <span class="dim">· đã chọn, liên hệ mở sau khi gửi</span></span></div>'
            f'<div class="dup" style="margin-top:8px">{nego(x)}</div>' if cheaper(x) else ''
            '<button class="btn" style="margin-top:12px">Xem chi tiết căn</button><button class="btn2">Bỏ chọn Linh Trần</button></div>')


def frame(cid, view, withsheet=False):
    return (f'<div class="fr" data-view="{view}" id="{cid}"><div class="top"><div class="tt">So sánh đề xuất<small>4 đề xuất · 5 căn</small></div></div>'
            f'<div class="sc" id="sc-{cid}">{segmented(view)}{SUMMARY}<div class="vw mg">{mg_view()}</div><div class="vw cmp">{cmp_view()}</div><div class="endpad"></div></div>'
            f'{"" if withsheet else BOT}{sheet() if withsheet else ""}</div>')


CSS = '''
.top{justify-content:center}
.sc{overflow-y:auto;overflow-x:hidden}
.endpad{height:16px}
.seg{display:flex;gap:4px;margin:12px 0 0;padding:3px;border-radius:var(--r-pill);background:var(--c-surface)}
.seg button{flex:1;height:36px;border:0;border-radius:var(--r-pill);background:transparent;color:var(--c-muted);font:var(--t-chip);cursor:pointer}
.seg button.on{background:var(--c-primary);color:var(--c-on-primary)}
.sum{display:flex;gap:6px;margin:8px 0 0;overflow:hidden}.sum .pill{white-space:nowrap}
.fr .vw{display:none}.fr[data-view=mg] .vw.mg{display:block}.fr[data-view=cmp] .vw.cmp{display:block}
.sentlb{padding:2px 8px;border-radius:var(--r-pill);background:var(--st-open-bg);color:var(--st-open-fg);font:var(--t-badge);white-space:nowrap;margin-right:8px}
.it{cursor:pointer}
.btn2{width:100%;height:44px;margin-top:10px;border-radius:12px;background:transparent;border:1.5px solid var(--c-primary);color:var(--c-primary);font:600 15px/20px var(--f-body)}
.tbl{margin:10px 0 0;overflow:auto;max-height:470px;background:var(--c-surface);border-radius:var(--r-card)}
.g{display:grid;width:max-content;align-items:stretch}
.lbl{position:sticky;left:0;z-index:2;background:var(--c-surface);padding:6px 8px;font:600 11px/14px var(--f-body);color:var(--c-section-title);display:flex;align-items:center;border-top:1px solid var(--c-border);box-shadow:1px 0 0 var(--c-border)}
.hdc{position:sticky;top:0;z-index:3;background:var(--c-surface);padding:6px 6px 0;cursor:pointer;height:72px}
.hdc .nm{font:600 12px/16px var(--f-body);margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hdc2{position:sticky;top:72px;z-index:3;background:var(--c-surface);padding:2px 6px 6px;height:40px}
.corner{top:0;z-index:5;border-top:0;height:72px}
.corner2{top:72px;z-index:5;border-top:0;height:40px;padding-bottom:6px}
.mgb{display:flex;align-items:center;gap:5px;height:32px;padding:0 6px;border-radius:8px;background:var(--c-bg);font:600 11px/14px var(--f-body)}
.mgb.on{box-shadow:inset 0 0 0 1.5px var(--c-primary)}.mgb.sent{background:var(--st-open-bg);color:var(--st-open-fg)}
.mgb .mn{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mgb .ck{width:18px;height:18px;border-width:1.5px}
.av2{width:18px;height:18px;border-radius:50%;display:grid;place-items:center;flex:none;color:var(--c-on-primary);font:600 10px/1 var(--f-body)}
.v{padding:6px 8px;font:500 12px/16px var(--f-body);display:flex;align-items:center;gap:3px;border-top:1px solid var(--c-border);background:var(--c-surface);min-height:30px}
.v .num{font-size:14px;font-variant-numeric:tabular-nums}
.v.best{background:var(--st-open-bg);color:var(--st-open-fg);font-weight:600}
.v.dupv{background:var(--st-attn-bg);color:var(--st-attn-fg);font:var(--t-badge)}.v.no{color:var(--c-muted)}
.key{display:flex;align-items:center;gap:6px;margin:8px 0 0;color:var(--c-muted);font:var(--t-quiet)}.kb{width:14px;height:14px;border-radius:4px;background:var(--st-open-bg);box-shadow:inset 0 0 0 1px var(--st-open-bd);flex:none}
.dup{display:flex;align-items:center;margin-top:4px;padding:3px 8px;border-radius:var(--r-tag);background:var(--st-attn-bg);color:var(--st-attn-fg);font:var(--t-badge);width:fit-content;max-width:100%}
.sheet .dup{margin-top:8px}
body.solo{background:var(--c-bg)}body.solo .pg{padding:0;max-width:none}body.solo .pg>h1,body.solo .pg>p,body.solo .cap,body.solo .note{display:none}
body.solo .board{margin:0}body.solo .cell{display:none}body.solo .cell.solo{display:block}body.solo .fr{border:0;border-radius:0}
'''
JS = '''<script>try{var q=new URLSearchParams(location.search),s=q.get('scheme');if(s)document.documentElement.setAttribute('data-scheme',s);
if(q.get('solo')){document.addEventListener('DOMContentLoaded',function(){document.body.classList.add('solo');var c=document.getElementById(q.get('solo'));if(c)c.closest('.cell').classList.add('solo')})}}catch(e){}
document.addEventListener('click',function(e){var b=e.target.closest('.seg button');if(b){b.closest('.fr').setAttribute('data-view',b.dataset.v);b.parentNode.querySelectorAll('button').forEach(function(x){x.classList.toggle('on',x===b)})}})</script>'''
cells = [('d1', 'D1', 'Theo môi giới: khối môi giới, chọn nhiều, căn có môi giới khác rẻ hơn có một câu thương lượng nêu mức chênh', frame('d1', 'mg'), 'Bấm vòng tròn để chọn môi giới; bấm dòng căn mở D3.'),
         ('d2', 'D2', 'So sánh căn: cả 5 căn cạnh nhau, cột nhãn ghim trái, cuộn ngang trong bảng', frame('d2', 'cmp'), 'Không có bước thả tim hay chọn căn trước. Bấm đầu cột mở D3. Ô chọn môi giới nằm dưới ảnh cột.'),
         ('d3', 'D3', 'Chạm một căn (từ D1 hoặc D2): tờ tóm tắt, nút đáy ẩn, hai nút trong tờ', frame('d3', 'cmp', True), '"Xem chi tiết căn" mở trang chi tiết A5 đã duyệt (không vẽ lại). BackButton Telegram về đúng kiểu xem đang dùng.')]
html = ('<!doctype html><html lang="vi" data-scheme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Phương án D: một màn nhiều kiểu xem</title>'
        '<link rel="stylesheet" href="../../webapp/static/v2/tokens.css"><link rel="stylesheet" href="mock.css"><style>' + CSS + '</style>' + JS + '</head><body><div class="pg"><h1>Phương án D: một màn đề xuất, hai kiểu xem</h1>'
        '<p>Nút đổi kiểu ở đầu màn: Theo môi giới | So sánh căn. Hai kiểu dùng chung bộ chọn môi giới và một nút đáy. Dữ liệu giả: 5 căn, 4 môi giới, 2 căn có môi giới khác rẻ hơn. Thêm ?scheme=light để xem sáng.</p><div class="board">'
        + ''.join(f'<div class="cell"><p class="cap"><b>{i}</b>{t}</p>{f}<p class="note">{n}</p></div>' for _, i, t, f, n in cells)
        + '</div></div></body></html>')
open('D-mot-man-nhieu-kieu-xem.html', 'w', encoding='utf8').write(html)
print('ok', len(html))
