"""Dung lai khung chat Telegram (390x844) bang HTML roi chup PNG. Noi dung bot lay tu chuoi that trong code/e2e.
Khong chup man hinh Telegram that (Khanh 29/11: xau, tu dung lai theo layout Telegram).
Chay: python chat.py   -> assets/chat-<ten>.jpg (+ -toi.jpg), 600px rong."""
import html
import json
import pathlib
import re
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / 'assets'
OUT.mkdir(exist_ok=True)
SRC = pathlib.Path('D:/TrueNest/TrueNestAssistant/.coord/chatshots')
PHOTO = sorted(p for p in pathlib.Path('D:/TrueNest/TrueNestAssistant/ui/mock-renter-2026-11-08/_base/img').glob('*.jpg') if p.stat().st_size > 30000)

# Mau cua khung chat = token bo cl cua mini app v3 (webapp/static/v3/tokens.css), sang va toi (Khanh 29/11).
_TK = re.sub(r'/\*.*?\*/', '', pathlib.Path(__file__).resolve().parents[3].joinpath('webapp/static/v3/tokens.css').read_text(encoding='utf-8'), flags=re.S)


def tok(sel):
    m = re.search(re.escape(sel) + r'\s*\{([^{}]*)\}', _TK)
    return dict(re.findall(r'(--b-[\w-]+)\s*:\s*([^;]+);', m.group(1)))


TOK = {False: tok(':root,\n:root[data-palette="cl"]'), True: tok(':root[data-scheme="dark"],\n:root[data-palette="cl"][data-scheme="dark"]')}


def vars_css(dark):
    t = TOK[dark]
    m = dict(hd=t['--b-bar'], hdt=t['--b-ink'], hds=t['--b-ink-2'], bg1=t['--b-bg'], bg2=t['--b-bg'], inn=t['--b-surface'], out=t['--b-primary'], outt=t['--b-on-primary'],
             tx=t['--b-ink'], meta=t['--b-ink-3'], fwd=t['--b-link'], kb=t['--b-surface-2'], kbt=t['--b-ink'], kbl=t['--b-line'], cmp=t['--b-surface'], cmpt=t['--b-ink-3'], av=t['--b-primary'], avt=t['--b-on-primary'], line=t['--b-line'])
    return ':root{' + ';'.join(f'--{k}:{v}' for k, v in m.items()) + '}'


CSS = '''
*{box-sizing:border-box}
body{margin:0;width:390px;height:844px;display:flex;flex-direction:column;font:15px/1.38 "Be Vietnam Pro","Segoe UI",system-ui,sans-serif;color:var(--tx);background:linear-gradient(170deg,var(--bg1),var(--bg2))}
.hd{flex:none;height:56px;background:var(--hd);display:flex;align-items:center;gap:12px;padding:0 14px;border-bottom:1px solid var(--line)}
.hd .back{width:22px;color:var(--hdt);font-size:22px}
.av{width:38px;height:38px;border-radius:50%;display:grid;place-items:center;color:var(--avt);background:var(--av);font-weight:700;font-size:16px}
.hd b{display:block;color:var(--hdt);font-size:15.5px;line-height:1.2}.hd small{color:var(--hds);font-size:12.5px}
.chat{flex:1;display:flex;flex-direction:column;justify-content:flex-end;gap:5px;padding:8px 10px 10px;overflow:hidden}
.m{max-width:86%;padding:7px 10px 4px;border-radius:15px;white-space:pre-wrap;overflow-wrap:anywhere;border:1px solid var(--line);position:relative}
.m.in{align-self:flex-start;background:var(--inn);border-bottom-left-radius:4px}
.m.out{align-self:flex-end;background:var(--out);border-bottom-right-radius:4px}
.m.out .t{color:var(--outt)}.m.out{color:var(--outt)}.t{display:block;text-align:right;font-size:11px;color:var(--meta);margin-top:1px}
.fwd{font-size:13px;color:var(--fwd);border-left:3px solid var(--fwd);padding-left:7px;margin-bottom:5px;white-space:normal}
.m img{display:block;width:100%;border-radius:10px;margin-bottom:5px}
.kb{align-self:flex-start;width:86%;display:flex;flex-direction:column;gap:3px}.kr{display:flex;gap:3px}
.kb span{flex:1;min-width:0;background:var(--kb);color:var(--kbt);border:1px solid var(--kbl);text-align:center;border-radius:9px;padding:7px 4px;font-size:13.5px;font-weight:500;overflow-wrap:anywhere}
.cmp{flex:none;height:54px;background:var(--cmp);border-top:1px solid var(--line);display:flex;align-items:center;gap:10px;padding:0 14px;color:var(--cmpt)}
.cmp i{font-style:normal;font-size:20px}.cmp .in{flex:1;font-size:15px}
b{font-weight:600}
'''

CHATS = {}


def from_json(cid, upto=None, drop_tap=True):
    d = json.loads((SRC / f'{cid}.json').read_text(encoding='utf-8'))
    ev = [e for e in d['events'] if not (drop_tap and e.get('kind') == 'tap')]
    return ev[:upto] if upto else ev


def esc(t):
    t = re.sub(r'<(?!/?(b|i|u|code)[\s>])', '&lt;', t)
    return re.sub(r'<a [^>]*>', '<u>', t).replace('</a>', '</u>')


def build(chat, dark):
    msgs = []
    for i, e in enumerate(chat['events']):
        cls = 'out' if e['d'] == 'me' else 'in'
        inner = ''
        if e.get('fwd'):
            inner += f'<div class="fwd">Chuyển tiếp từ<br><b>{html.escape(e["fwd"])}</b></div>'
        if e.get('kind') == 'photo' or e.get('photo'):
            inner += f'<img src="{PHOTO[chat.get("photo", 0) % len(PHOTO)].as_uri()}" alt="">'
        inner += esc(e['text']) if e.get('text') else ''
        inner += f'<span class="t">{e.get("time", chat.get("time", "09:41"))}</span>'
        msgs.append(f'<div class="m {cls}">{inner}</div>')
        if e.get('rows'):
            msgs.append('<div class="kb">' + ''.join('<div class="kr">' + ''.join(f'<span>{html.escape(b)}</span>' for b in r) + '</div>' for r in e['rows']) + '</div>')
    return (f'<!doctype html><html><meta charset="utf-8"><link rel="stylesheet" href="../v2/fonts.css"><style>{vars_css(dark)}{CSS}</style><body>'
            f'<div class="hd"><span class="back">‹</span><span class="av">{chat["av"]}</span><span><b>{chat["name"]}</b><small>bot</small></span></div>'
            f'<div class="chat">{"".join(msgs)}</div><div class="cmp"><i>📎</i><span class="in">Message</span><i>🎙️</i></div></body></html>')


def render(name, chat):
    with sync_playwright() as p:
        br = p.chromium.launch()
        for dark in (False, True):
            hp = HERE / f'_chat_{name}.html'
            hp.write_text(build(chat, dark), encoding='utf-8')
            pg = br.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
            pg.goto(hp.as_uri()); pg.wait_for_timeout(250)
            png = HERE / f'_chat_{name}.png'
            pg.screenshot(path=str(png)); pg.close(); hp.unlink()
            im = Image.open(png).convert('RGB').resize((600, 1298))
            im.save(OUT / f'chat-{name}{"-toi" if dark else ""}.jpg', quality=88)
            png.unlink()
        br.close()


DAISY = dict(name='Daisy · Trợ lý ảo TrueNest', av='D')

# Khối 1: forward tin + thẻ tóm tắt (chuỗi that tu e2e c01: .coord/chatshots/c01.json)
c01 = from_json('c01', 2)
c01[0]['text'] = 'Cho thuê căn hộ 2PN view biển Sơn Trà, 65m2, full nội thất. Giá 12tr/tháng. LH 0901234567'
CHATS['b1'] = dict(DAISY, events=c01, time='09:41')

# Khối 2: bot bóc nhu cầu khách + danh sách căn hợp (chuỗi that: .coord/chatshots/c10.json, tin «Em bóc được…» va «Em tìm được…»)
c10 = from_json('c10', None)
pick = lambda pre: next(e for e in c10 if (e.get('text') or '').startswith(pre))
c10 = [pick('Em tìm được')]
CHATS['b2'] = dict(DAISY, events=c10, time='09:41')

# Khối 3: Đăng tìm liên môi giới (chuỗi that: broker_clients/feat_match.py:421-428; test_ubr_wave1.py:110)
CHATS['b3'] = dict(DAISY, events=[
    dict(d='bot', text='📣 Đăng tìm liên môi giới cho <b>Nguyễn Thị Lan</b>?\nEm sẽ gửi nhu cầu này tới các môi giới có căn khớp:\n💰 2PN · 8 – 12tr/tháng · Sơn Trà\nChỉ hiện nhu cầu, không lộ tên và SĐT khách.', rows=[['📣 Đăng tìm'], ['⬅️ Quay lại']]),
], time='09:42')

# Khối 4: tin nhắc tin cũ (chuỗi that: reminders/feat_notify.py:318-325; tieu de tin la du lieu mau kieu SIM-TOWER cua e2e)
CHATS['b4'] = dict(DAISY, events=[
    dict(d='bot', text='📅 <b>3 tin của anh đã cũ (&gt;14 ngày)</b>\n\n• 2PN · SIM-TOWER-1 (21 ngày)\n• 2PN · SIM-TOWER-2 (34 ngày)\n• 1PN · SIM-TOWER-3 (62 ngày)\n\nTin cũ khó được khách chọn. Cập nhật trạng thái nhé!', rows=[['🔄 Cập nhật trong web app']]),
], time='08:00')

from ember_chats import add_ember
add_ember(CHATS, dict)

if __name__ == '__main__':
    for n, c in CHATS.items():
        render(n, c)
        print('ok', n)
