# Thêm dải Đã thích (A1) + A6 + A7 vào A-theo-moi-gioi.html. Chạy lại được (idempotent).
# Chụp ảnh: python gen_a6.py shot  (playwright, cửa sổ 1360px, mỗi khung 390px)
import re, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
P = 'A-theo-moi-gioi.html'
s = open(P, encoding='utf8').read()
s = re.sub(r'<!--A6S-->.*?<!--A6E-->', '', s, flags=re.S)
s = re.sub(r'<!--A1S-->.*?<!--A1E-->', '', s, flags=re.S)

HOUSE = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/></svg>'
HEART = '<svg width="%d" height="%d" viewBox="0 0 24 24" fill="currentColor"><path d="M12 21s-7.5-4.6-9.6-9.2C.9 8.4 3 5 6.4 5c2 0 3.6 1.1 4.6 2.7h2C14 6.1 15.6 5 17.6 5 21 5 23.1 8.4 21.6 11.8 19.5 16.4 12 21 12 21z"/></svg>'
CHEV = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M9 5l7 7-7 7"/></svg>'
CK = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'

css = '''<!--A6S--><style>
.lk{display:flex;align-items:center;gap:10px;margin:10px 0 0;padding:0 4px 0 12px;min-height:48px;border-radius:var(--r-card);background:var(--c-surface);color:var(--c-text);font:600 14px/20px var(--f-body)}
.lk .hs{color:var(--st-urgent);display:grid}.lk .go{margin-left:auto;display:flex;align-items:center;gap:2px;color:var(--c-accent);height:44px}
.pk{display:flex;gap:6px;margin:4px 0 0}.pk .it{flex:1;min-width:0;border-radius:8px;padding:3px;box-shadow:inset 0 0 0 1.5px transparent}.pk .it.on{box-shadow:inset 0 0 0 2px var(--c-primary)}
.pk .it .ph{width:100%;height:28px;border-radius:6px}.pk .it b{display:block;margin-top:2px;font:600 10px/12px var(--f-body);text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cmp{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
.cmp>.col{background:var(--c-surface);border-radius:var(--r-card);overflow:hidden;min-width:0}
.cmp .hd{padding:6px}.cmp .hd .ph{width:100%;height:44px;border-radius:6px}
.cmp .hd .nm{font:600 12px/15px var(--f-body);margin-top:4px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.cmp .hd .mg{display:flex;align-items:center;gap:4px;margin-top:2px;color:var(--c-muted);font:500 11px/14px var(--f-body);min-width:0}.cmp .hd .mg span:last-child{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.cmp .av2{width:18px;height:18px;border-radius:50%;display:grid;place-items:center;flex:none;color:#fff;font:600 10px/1 var(--f-body)}
.cmp .pick{display:flex;align-items:center;gap:6px;margin:0 6px 6px;padding:0 6px;height:32px;border-radius:8px;background:var(--c-bg);font:600 11px/14px var(--f-body);color:var(--c-text);white-space:nowrap}
.cmp .pick .ck{width:18px;height:18px;border-width:1.5px}.cmp .pick.sent{background:var(--st-open-bg);color:var(--st-open-fg)}
.lb{margin:4px 4px 1px;color:var(--c-section-title);font:600 11px/14px var(--f-body)}
.cmp .v{min-height:24px;padding:2px 6px;font:500 12px/16px var(--f-body);display:flex;align-items:center;gap:3px;flex-wrap:wrap;width:100%}
.cmp .v .num{font-size:14px;font-variant-numeric:tabular-nums}
.cmp .v.best{background:var(--st-open-bg);color:var(--st-open-fg);font-weight:600}
.cmp .v.dupv{background:var(--st-attn-bg);color:var(--st-attn-fg);font:var(--t-badge)}
.cmp .v.no{color:var(--c-muted)}
.cmp .empty{border-radius:var(--r-card);border:1.5px dashed var(--c-chevron);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;text-align:center;color:var(--c-muted);font:var(--t-quiet);padding:10px 6px}
.cmp .empty .hr{color:var(--c-chevron)}
.hint{margin:8px 0 0;padding:8px 12px;border-radius:var(--r-card);background:var(--c-chip-bg);color:var(--c-accent);font:var(--t-quiet);display:flex;gap:8px;align-items:center}
.cmp .pick.wide{grid-column:span 2}
</style><!--A6E-->'''

# --- A1: dải Đã thích ---
strip = ('<!--A1S--><div class="lk"><span class="hs">' + HEART % (20, 20) +
         '</span><span>Đã thích <span class="num">5</span> căn</span><span class="go">So sánh' + CHEV + '</span></div><!--A1E-->')
a = '</div></div><div class="sec">Đề xuất từ môi giới · chọn bao nhiêu tuỳ ý</div>'
assert a in s
s = s.replace(a, '</div></div>' + strip + '<div class="sec">Đề xuất từ môi giới · chọn bao nhiêu tuỳ ý</div>', 1)
n = '<p class="note">Chọn bao nhiêu tuỳ ý; nút đáy đếm'
if n in s:
  s = s.replace(n, '<p class="note">Dải "Đã thích 5 căn · So sánh" chỉ xuất hiện khi đã thích từ 2 căn trở lên; là lối vào trong nội dung, không phải nút nổi, bấm mở A6. Chọn bao nhiêu tuỳ ý; nút đáy đếm', 1)
s = s.replace('</head>', css + '</head>', 1)

M = {'L': ('Linh Trần', 'L', 'var(--acc-blue)'), 'M': ('Mai Phạm', 'M', 'var(--acc-purple)'),
     'T': ('Tuấn Võ', 'T', 'var(--acc-teal)'), 'H': ('Hùng Lê', 'H', 'var(--acc-orange)')}
# mg, tên, màu ảnh, giá, cọc, m2, PN/WC, khu, nội thất, thú cưng, trống, khớp, trùng
D = {
 'a': ('L', 'Monarchy 2PN', 'var(--acc-orange)', '11', '2 tháng', 68, '2PN · 2WC', 'Sơn Trà', 'Đầy đủ', 'Nuôi được', '1/11', '5/5', 'Mai: 10,5tr'),
 'b': ('M', 'Monarchy 2PN', 'var(--acc-green)', '10,5', '1 tháng', 68, '2PN · 2WC', 'Sơn Trà', 'Đầy đủ', 'Hỏi chủ nhà', '3/11', '4/5', 'Linh: 11tr'),
 'c': ('T', 'Sơn Thuỷ 2PN', 'var(--acc-purple)', '12,5', '2 tháng', 74, '2PN · 2WC', 'Sơn Trà', 'Đầy đủ', 'Nuôi được', '1/11', '5/5', 'Linh: 12tr'),
 'd': ('L', 'Sơn Thuỷ 2PN', 'var(--acc-red)', '12', '2 tháng', 70, '2PN · 1WC', 'Sơn Trà', 'Cơ bản', 'Không', '1/11', '4/5', 'Tuấn: 12,5tr'),
 'e': ('H', 'Pearl 2PN', 'var(--acc-teal)', '12', '1 tháng', 65, '2PN · 1WC', 'Ngũ Hành Sơn', 'Đầy đủ', 'Nuôi được', '5/11', '4/5', None)}


def pk(sel, keys=('a', 'b', 'c', 'd', 'e')):
    o = ''
    for k in keys:
        d = D[k]
        o += '<div class="it%s"><div class="ph" style="--h:%s">%s</div><b>%s · %str</b></div>' % (' on' if k in sel else '', d[2], HOUSE.replace('width="22" height="22"', 'width="16" height="16"'), M[d[0]][1], d[3])
    return '<div class="pk">' + o + '</div>'


def num(x): return float(x.replace(',', '.'))


def table(keys, picks, total=3, empty_text=None):
    ds = [D[k] for k in keys]
    nbest = len(ds) > 1
    tp = min(num(d[3]) for d in ds); ta = max(d[5] for d in ds); tm = max(int(d[11][0]) for d in ds)
    head = ''
    seen = set()
    for d in ds:
        nme, ini, col = M[d[0]]
        head += '<div class="col"><div class="hd"><div class="ph" style="--h:%s">%s</div><div class="nm">%s</div><div class="mg"><span class="av2" style="background:%s">%s</span><span>%s</span></div></div>' % (d[2], HOUSE, d[1], col, ini, nme)
        st = picks.get(d[0])
        same = [x for x in ds if x[0] == d[0]]
        if len(same) > 1 and d[0] in seen:
            head += '<div class="pick" style="color:var(--c-muted)"><span>Cùng môi giới</span></div></div>'
            continue
        if st == 'sent':
            head += '<div class="pick sent"><span>Đã gửi liên hệ</span></div>'
        else:
            head += '<div class="pick%s"><span class="ck%s">%s</span><span>Liên hệ MG</span></div>' % (' wide' if len(same) > 1 else '', ' on' if st == 'on' else '', CK if st == 'on' else '')
        seen.add(d[0])
        head += '</div>'
    empties = total - len(ds)
    for _ in range(empties):
        head += '<div class="empty"><span class="hr">%s</span><span>%s</span></div>' % (HEART % (26, 26), empty_text or 'Thả tim thêm căn để so')
    rows = [
     ('Giá/tháng', lambda d: ('<span class="num">%s</span><span class="dim">tr</span>' % d[3], nbest and num(d[3]) == tp)),
     ('Cọc', lambda d: (d[4], False)),
     ('Diện tích', lambda d: ('<span class="num">%d</span><span class="dim">m²</span>' % d[5], nbest and d[5] == ta)),
     ('Phòng ngủ · WC', lambda d: (d[6], False)),
     ('Khu', lambda d: (d[7], False)),
     ('Nội thất', lambda d: (d[8], False)),
     ('Thú cưng', lambda d: (d[9], False)),
     ('Ngày trống', lambda d: ('<span class="num">%s</span>' % d[10], False)),
     ('Khớp yêu cầu', lambda d: ('<span class="num">%s</span>' % d[11], nbest and int(d[11][0]) == tm)),
     ('Căn trùng', lambda d: (('Cũng có ở ' + d[12]) if d[12] else '—', None))]
    out = '<div class="cmp">' + head + '</div>'
    for lab, fn in rows:
        out += '<div class="lb">%s</div><div class="cmp">' % lab
        for d in ds:
            t, b = fn(d)
            cls = 'v' + (' best' if b else '') + (' dupv' if (b is None and d[12]) else '') + (' no' if (b is None and not d[12]) else '')
            out += '<div class="col"><div class="%s">%s</div></div>' % (cls, t)
        out += '<div></div>' * empties + '</div>'
    return out


def frame(cap, sub, body, btn, note):
    return ('<div class="cell"><p class="cap"><b>%s</b>%s</p><div class="fr"><div class="top"><div class="tt">So sánh căn đã thích<small>%s</small></div></div>'
            '<div class="sc">%s</div><div class="bot">%s</div></div><p class="note">%s</p></div>') % (cap[0], cap[1], sub, body, btn, note)


lbl = '<div class="lb" style="margin-top:8px">%s</div>'
A6 = frame(('A6', 'So sánh căn đã thích: 5 căn thích, đang so 3'), '5 căn đã thích · 4 môi giới',
           lbl % 'Đang so 3 trong 5 căn · chạm ảnh nhỏ để đổi căn' + pk({'a', 'b', 'c'}) + table(['a', 'b', 'c'], {'L': 'on', 'M': 'on', 'T': 'sent'}),
           '<button class="btn">Liên hệ 2 môi giới đã chọn</button>',
           'Cố định 3 cột, không vuốt ngang (vuốt ngang va cử chỉ vuốt cạnh quay lại của iOS, mục C). Hơn 3 căn thì hàng ảnh nhỏ phía trên chọn 3 căn để đặt cạnh nhau. Ô xanh = tốt nhất ở hàng đó (rẻ nhất, rộng nhất, khớp nhất; hoà thì cùng xanh). Chạm cột mở A5. Ô "Liên hệ MG" (liên hệ môi giới này) cùng cơ chế với nút đáy A1; Tuấn đã được gửi từ A1 nên hiện nhãn thay ô chọn. Màn cuộn dọc.')
A7a = frame(('A7a', 'Mới thích 1 căn'), '1 căn đã thích',
            pk({'a'}, ('a',)) + '<div class="hint">' + HEART % (16, 16) + '<span>Mới thích 1 căn. Thả tim thêm ít nhất 1 căn nữa để so sánh.</span></div>' + table(['a'], {'L': 'off'}, empty_text='Thả tim thêm căn để so sánh'),
            '<button class="btn off">Liên hệ 0 môi giới đã chọn</button>',
            'Chỉ 1 căn: chưa có "tốt nhất" nên không tô màu; hai ô trống gợi ý thả tim thêm. Dải "So sánh" ở A1 không hiện khi N=1 (mở A6 từ trang chi tiết A5 hoặc từ danh sách tim). Nút đáy tắt vì chưa tích môi giới nào.')
A7b = frame(('A7b', '2 căn cùng một môi giới'), '2 căn · 1 môi giới',
            pk({'a', 'd'}, ('a', 'd')) + '<div class="hint">' + HEART % (16, 16) + '<span>Cả hai căn cùng của Linh Trần: liên hệ một lần cho cả hai.</span></div>' + table(['a', 'd'], {'L': 'on'}),
            '<button class="btn">Liên hệ 1 môi giới đã chọn</button>',
            'Hai căn cùng môi giới: một ô chọn trải hai cột (liên hệ theo người, không theo căn), nút đáy đếm 1. Nhãn "Cũng có ở Tuấn" của căn Sơn Thuỷ vẫn hiện.')

blk = '<!--A6S-->' + A6 + A7a + A7b + '<!--A6E-->'
end = '</div></div></body></html>'
s = s.rstrip()
assert s.endswith(end)
s = s[:-len(end)] + blk + end
open(P, 'w', encoding='utf8').write(s)
print('ok', len(s))

if len(sys.argv) > 1 and sys.argv[1] == 'shot':
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        for sch in ('dark', 'light'):
            pg = b.new_page(viewport={'width': 1360, 'height': 900})
            pg.goto('file:///' + os.path.abspath(P).replace('\\', '/') + '?scheme=' + sch)
            pg.wait_for_timeout(600)
            pg.screenshot(path='A-theo-moi-gioi-%s.png' % sch, full_page=True)
            # đo: cột có tràn ngang không
            print(sch, pg.evaluate("[...document.querySelectorAll('.sc')].map(e=>e.scrollWidth>e.clientWidth)"))
        b.close()
