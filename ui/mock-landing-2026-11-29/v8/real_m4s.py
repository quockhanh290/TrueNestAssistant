"""Chu THAT cho buoc 4-5 theo duong link /s/ (chu du an 01/12: buoc 4 ke duong link, noi thang buoc 2-3):
Emma Wilson mo link can Coral Bay 1204 (11,5tr) -> dat lich buoi sang 02/12 -> tin Daisy bao moi gioi (nut gio trong buoi)
-> moi gioi cham 09:00 -> tin xac nhan -> nhac 30 phut -> hoi sau buoi xem.
Chay qua ham/handler that tren bo demo (seed_demo khong sua), giong v5/real_text_v5.py; dong ho may chu dat 01/12/2026 20:00 gio VN.
Ra: v8/shots_m4s/real.json (chu + nut + callback) va viewing id de shoot_m4s.py chup man Xem chi tiet."""
import os as _os; _os.environ['GROUPGATE_ENABLED'] = 'false'
import asyncio, concurrent.futures, copy, datetime as _dt, json, os, pathlib, sys, tempfile, time
V8 = pathlib.Path(__file__).resolve().parent; LAND = V8.parent; ROOT = LAND.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'webapp'), str(ROOT / 'scripts' / 'dev')]
import seed_demo
seed_demo.LISTINGS[:] = [((r[0], ['living-11.jpg'] + list(r[1][1:])) + tuple(r[2:])) if r[0] == 'L24' else r for r in seed_demo.LISTINGS]
from core import config as _config
_config.WEBAPP_URL = 'https://truenest.vn'; _config.WEBAPP_UI = 'v3'
import db
B = 900000101
DBP = os.path.join(tempfile.mkdtemp(prefix='m4s'), 'demo.db')
res = seed_demo.seed(DBP, quiet=True); ids = res['ids']
db.update_broker(B, pronoun='anh')

VN = _dt.timezone(_dt.timedelta(hours=7))
FAKE = _dt.datetime(2026, 12, 1, 20, 0, tzinfo=VN).timestamp(); _t0 = time.time(); _real = time.time
time.time = lambda: FAKE + (_real() - _t0)
from db import vntime
vntime.now = lambda: _dt.datetime.fromtimestamp(time.time(), VN)
assert vntime.now().strftime('%d/%m %H') == '01/12 20'


def arun(coro):
    with concurrent.futures.ThreadPoolExecutor(1) as ex:
        return ex.submit(asyncio.run, coro).result()


def full_rows(m):
    return [[{'text': b.text, 'cb': getattr(b, 'callback_data', None), 'web_app': getattr(getattr(b, 'web_app', None), 'url', None),
              'url': getattr(b, 'url', None)} for b in r] for r in (m.inline_keyboard if m else [])]


class FakeUser: id = B
class Msg:
    message_id = 1; chat_id = B
    def __init__(s, sink): s.sink = sink
    async def reply_text(s, text, reply_markup=None, **k): s.sink.append({'text': text, 'full': full_rows(reply_markup)})
class FakeQuery:
    def __init__(s, data, sink): s.data, s.from_user, s.sink, s.message = data, FakeUser(), sink, Msg(sink)
    async def answer(s, *a, **k): pass
    async def edit_message_text(s, text, reply_markup=None, **k): s.sink.append({'text': text, 'full': full_rows(reply_markup)})
    async def edit_message_reply_markup(s, reply_markup=None, **k): s.sink.append({'text': None, 'full': full_rows(reply_markup)})
class FakeBot:
    def __init__(s, sink): s.sink = sink
    async def send_message(s, chat_id=None, text=None, reply_markup=None, *a, **k): s.sink.append({'text': text, 'full': full_rows(reply_markup)})
class Ctx:
    def __init__(s, sink): s.user_data = {}; s.bot = FakeBot(sink)


# can Coral Bay 1204 + trang /s/ gui Emma (giong shoot_m3.py)
base = db.get_listing(ids['L24']); p = copy.deepcopy(base['parsed']); p.update(unit_number='1204', floor_number=12.0, price_vnd=11_500_000.0)
_cl = db.create_listing(B, raw_text='Coral Bay Suites 1204, Sơn Trà, 2PN view biển. Giá 11.5tr. LH 0900000101',
                        status='submitted', photos=list(base.get('photos') or [])[:5], parsed=p, lenient=True)
lid = _cl[0] if isinstance(_cl, (tuple, list)) else _cl
from db.clients import list_clients
emma = [c for c in list_clients(B, limit=500) if c.get('name') == 'Emma Wilson']; assert len(emma) == 1, emma; emma = emma[0]
from db.share import create_share_page
token = create_share_page(B, [lid], client_id=emma['id'], lang='en')

# khach dat lich tren /s/ (ham that cua trang), buoi sang 02/12
import share
bk = {'listing_id': lid, 'name': 'Emma Wilson', 'phone': emma.get('phone') or '', 'contact_channel': 'telegram',
      'preferred_date': '2026-12-02', 'band': 'morning', 'note': '', 'consent': True}
bres, bst = share.handle_booking(token, bk, client_ip='203.0.113.7'); assert bst == 200, bres
vid = bres['viewing_id']
queued = [n for n in db.pop_unsent_notifications(100) if n['ntype'] == 'booking_created']; assert queued
payload = queued[-1]['payload']
from reminders import feat_notify
sink = []; arun(feat_notify.notify_new_booking(Ctx(sink), B, {**payload, 'token': token})); sent = sink[-1]
out = {'token': token, 'viewing_id': vid, 'listing_id': lid, 'emma_phone_seed': emma.get('phone'),
       'booking_request': bk, 'booking_response': bres, 'notify': sent}

# moi gioi cham 09:00 (ham that duoi handler vw:cfh)
from broker_clients import feat_viewings
# 11:00: bo demo co lich 09:30 02/12 (Tran Minh Khoa) -> cham 09:00/10:00 thi tin xac nhan kem canh bao trung lich trong 1 tieng
HOUR = os.environ.get('M4S_HOUR', '11')
cb = next(b['cb'] for r in sent['full'] for b in r if (b['cb'] or '').startswith('vw:cfh:%s:' % HOUR))
op = cb.split(':')[1]; sink2 = []
arun(feat_viewings._vw_card_action(FakeQuery(cb, sink2), Ctx(sink2), B, op, cb[len('vw:' + op + ':'):]))
v = db.get_viewing(vid)
out['confirm'] = {'callback': cb, 'sink': sink2, 'status': v.get('status'),
                  'at': vntime.from_ts(v['scheduled_at']).strftime('%H:%M %d/%m/%Y')}
assert v.get('status') == 'scheduled', v

# buoc 5: nhac 30 phut + hoi sau buoi xem (cung ham v5 dung)
from reminders import feat_remind_viewings as frv
from db import deal_outcome
now30 = vntime.from_ts(v['scheduled_at']) - _dt.timedelta(minutes=30)
after = vntime.from_ts(v['scheduled_at']) + _dt.timedelta(hours=1)
out['pre30'] = {'text': frv._pre30_text(v, now30), 'full': full_rows(frv._pre30_markup(vid))}
out['feedback'] = {'is_truenest_viewing': deal_outcome.is_truenest_viewing(vid, B),
                   'text': frv._feedback_text(v, after), 'full': full_rows(frv._feedback_markup(vid))}
sink3 = []


def after_viewing():
    """Doi dong ho toi 12:00 02/12 (1 tieng sau gio hen) - luc moi gioi tra loi tin hoi sau buoi xem."""
    global FAKE
    FAKE = after.timestamp() - (_real() - _t0)
    assert vntime.now().strftime('%d/%m %H') == '02/12 12'


# shoot_m4s.py chup trang thai da hen (truoc buoi xem): khong bam Khach thich
if os.environ.get('M4S_SHOOT') != '1': after_viewing()
if os.environ.get('M4S_SHOOT') != '1': arun(feat_viewings.vw_liked(type('U', (), {'callback_query': FakeQuery('vw:liked:' + vid, sink3), 'effective_user': FakeUser(),
                                                        'message': None})(), Ctx(sink3)))
out['liked'] = sink3
OUT = V8 / 'shots_m4s'; OUT.mkdir(exist_ok=True)
if os.environ.get('M4S_SHOOT') != '1': (OUT / 'real.json').write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
print(json.dumps({k: out[k] for k in ('notify', 'confirm', 'pre30', 'feedback')}, ensure_ascii=False, indent=1, default=str))
