"""Chu THAT cho muc «Goi @bot trong chat khac» (Khanh duyet 05/12): moi gioi go @bot "2pn son tra en" trong chat voi khach ->
ham that broker_clients.feat_inline tra the can CUA CHINH MG -> cham mot dong -> tin gui di (InputTextMessageContent) + nut
[Xem can]. Bang ket qua do Telegram ve, nen khung hinh la dung lai; tieu de, dong phu, anh, noi dung tin, chu nut la that.
Chay (o thu muc v8): python real_inline.py -> shots_inline/real.json + anh nho."""
import json
import os
import pathlib
import sys
import tempfile

from PIL import Image

V8 = pathlib.Path(__file__).resolve().parent
ROOT = V8.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'webapp'), str(ROOT / 'scripts' / 'dev')]
import seed_demo
seed_demo.LISTINGS[:] = [((r[0], ['living-11.jpg'] + list(r[1][1:])) + tuple(r[2:])) if r[0] == 'L24' else r for r in seed_demo.LISTINGS]
from core import config
config.WEBAPP_URL = 'https://truenest.vn'
config.WEBAPP_UI = 'v3'
BROKER = 900000101
seed_demo.seed(os.path.join(tempfile.mkdtemp(prefix='inl'), 'demo.db'), quiet=True)
import db
db.update_broker(BROKER, pronoun='anh')
from broker_clients import feat_inline as FI
from media import photos as PH

OUT = V8 / 'shots_inline'
OUT.mkdir(exist_ok=True)
QUERY = '2pn son tra en'

state, cards, _next = FI._answer_data(BROKER, QUERY, 0)
assert state == 'ok' and len(cards) >= 3, (state, len(cards))
seen, pick = set(), []
for c in cards:                       # bo dong trung ten + gia cho de doc
    if c['title'] not in seen:
        seen.add(c['title'])
        pick.append(c)
cards = pick[:3]
out = []
for i, c in enumerate(cards):
    res = FI.to_result(c)
    thumb = c['thumb']
    assert thumb, c['title']
    local = PH._local_photo_path(thumb.replace('https://truenest.vn', '').replace('.thumb.jpg', '.jpg'))
    assert local, thumb
    im = Image.open(local).convert('RGB')
    side = min(im.size)
    im = im.crop(((im.width - side) // 2, (im.height - side) // 2, (im.width + side) // 2, (im.height + side) // 2))
    im.resize((144, 144), Image.LANCZOS).save(OUT / ('thumb%d.jpg' % i), quality=82)
    out.append({'title': res.title, 'desc': res.description, 'text': res.input_message_content.message_text,
                'button': res.reply_markup.inline_keyboard[0][0].text, 'thumb': 'thumb%d.jpg' % i})
(OUT / 'real.json').write_text(json.dumps({'query': QUERY, 'cards': out}, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(out, ensure_ascii=False, indent=1))
