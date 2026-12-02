"""Sinh src/journey.json cho landing v5 (may bay giay) tu src/v5_real.json (real_text_v5.py: chu that cua bot/mini app/trang /s/).
Theo STORYBOARD.md. Chu nguoi go (Emma nhan MG, MG go so tien) danh dau LOI NHAN VAT. Chay: python gen_v5.py && python build_v5.py"""
import json, pathlib
V5 = pathlib.Path(__file__).resolve().parent
R = json.loads((V5 / 'src' / 'v5_real.json').read_text(encoding='utf-8'))
VIS = R['s_page_en']['visible_text_in_order']


def V(t):   # chu trang /s/: bat buoc co trong HTML that
    assert t in VIS, 'khong co tren trang /s/ that: %r' % t
    return t


def PH(title, area):   # anh tu luu trong landing (TN_IMG), khong dung anh /media
    if 'Sea Breeze' in title: return 'photo'
    return {68: 'scr-ph2', 70: 'scr-ph1'}.get(int(area or 0), 'fwd-coral')


L = {x['id']: x for x in R['listings']}
m = R['match_screen']
rows = []
for r in m['rows']:
    x = L.get(r['id'])
    area = x['area_m2'] if x else (68 if '68' in r['title'] else 70 if '70' in r['title'] else 0)
    t = x['display_name'] if x else r['title'].split(' · ')[0] + ' · ' + r['title'].split(' · ')[1]
    pr = x['price_text'] if x else ('%g' % (r['price_vnd'] / 1e6)).replace('.', ',') + 'tr'
    l2 = '2PN · 2WC' + (' · %d m²' % area if area else '')
    rows.append(dict(t=t, pr=pr, l2=l2, l3=r['ward'], av=r.get('availability') or '', ph=PH(r['title'], area), sug=r['id'] in m['suggested_ids']))
rows.sort(key=lambda r: not r['sug'])   # 3 can goi y len dau cho ro (thu tu that theo diem, 4 can deu 100)

rv = R['review']
AGE = lambda a: 'Hôm nay' if not a else '%d ngày' % a
review = dict(h1='Xem lại trước khi gửi', sub='%d căn cho 1 khách' % len(rv['listings']), client=rv['client']['name'], summary=rv['client']['summary'],
              items=[dict(t=x['title'], pr=('%g' % (x['price'] / 1e6)).replace('.', ',') + 'tr', age=AGE(x.get('age_days')),
                          ph='photo' if 'Sea Breeze' in x['title'] else 'scr-ph2') for x in rv['listings']],
              templates=[t['label'] for t in rv['templates']], langs=['Tiếng Việt', 'English', '한국어', '中文', 'Русский'], lang='English', text=rv['text'])
# Coral Bay: 2 can cung ten -> anh theo thu tu share (can dau = 68 m2 moi, can cuoi = 70 m2)
cor = [i for i in review['items'] if 'Coral' in i['t']]
if len(cor) == 2: cor[0]['ph'], cor[1]['ph'] = 'scr-ph2', 'scr-ph1'

cmp = R['s_page_en']['compare_table_rows']
if cmp and isinstance(cmp[0][0], list): cmp = cmp[0]   # real_text_v5 tra danh sach bang (mot bang)
assert len(cmp) > 8, 'bang so sanh rong'
keep = ['Rent', 'Area', 'Floor', 'Direction', 'View', 'Move-in', 'Pets', 'Management fee']
sh_items = [dict(t='Coral Bay Suites', area=V('Son Tra'), pr=V('12.5M ₫'), move=V('Available now'), bed='2', bath='2', m2=V('68 m²'), ph='scr-ph2'),
            dict(t=V('Sea Breeze Tower'), pr='16.5M ₫', l2=V('2 BR · 78 m² · An Hai · Available now'), ph='photo'),
            dict(t='Coral Bay Suites', pr='12.5M ₫', l2=V('2 BR · 70 m² · An Hai · Available from 11/12'), ph='scr-ph1')]
seen = set(); crow = []
for row in cmp[1:]:
    if row[0] in keep and row[0] not in seen:   # 'Area' xuat hien 2 lan (m2 va khu vuc): giu lan dau
        seen.add(row[0]); crow.append(row)
s = dict(tag=V('Trusted Da Nang rentals'), head=V('Homes for Emma Wilson'), sel=V(R['s_page_en']['selected_title']), left=V('30 days left'),
         agent=V('Nguyễn Hải Yến'), picked=V('picked these homes for you'), avail=V('Available'), per=V('/ month'), more=V('More homes'),
         compare=V('Compare 3 homes'), items=sh_items, cmp=crow,
         book=dict(back=V('‹ Listings'), home=V('Home 1/3'), title=V('Book a viewing'), tz=V('Vietnam time'),
                   days=[[V('Today'), '02/12'], [V('Tomorrow'), V('03/12')], [V('Day after'), V('04/12')], [V('Other date'), '']],
                   bands=[V('Morning · from 09:00'), V('Afternoon · from 13:00'), V('Evening · from 18:00')],
                   hint=V('The agent will confirm the exact time within the part of day you choose.'), details=V('Your details'),
                   name=R['booking']['request']['name'], phone=R['booking']['request']['phone'], by=V('Contact me by'),
                   ch=[V('Call'), V('Zalo'), V('Telegram'), V('WhatsApp')], send=V('Send request →'), sent=V('Request sent'),
                   sentp=V('The agent will contact you to confirm the exact time. Nothing is booked until then.')))
picker = dict(title='Chọn cuộc trò chuyện', search='Tìm kiếm', toast='Chọn cuộc trò chuyện để gửi',   # toast: pages-post3.js; hop chon do Telegram ve
              chats=[['Emma Wilson', 'last seen recently'], ['Anna Novak', 'last seen yesterday'], ['Liu Wei', 'online']])

B, sr, cg = R['booking'], R['share']['result'], R['congrats']
mg = lambda **k: dict(who='mg', **k)
kh = lambda **k: dict(who='kh', **k)
AG = V('Nguyễn Hải Yến')           # ten moi gioi mau (ho so seed) - trang /s/ that in ten nay, nen gioi thieu tu buoc dau
AGS = ' '.join(AG.split()[-2:])     # 'Hải Yến'
steps = [
    dict(k='cap', t='Môi giới %s tìm căn cho Emma Wilson' % AG),
    mg(k='app', scr='v5-match', img='v5-match', dark=True, hold=1900),
    mg(k='app', scr='v5-match-sel', img='v5-match-sel', dark=True, hold=1900),
    mg(k='app', scr='v5-review', img='v5-review', dark=True, hold=2300),
    mg(k='app', scr='v5-picker', img='v5-picker', dark=True, hold=1700),
    dict(k='fly', to='kh'),
    dict(k='cap', t='Emma nhận tin %s gửi trên Telegram' % AGS),
    kh(k='msg', d='bot', photo='img:fwd-coral', text=sr['caption'], rows=[[b['text'] for b in sr['reply_markup']['inline_keyboard'][0]]]),
    kh(k='tap', t=sr['reply_markup']['inline_keyboard'][0][0]['text']),
    kh(k='app', scr='v5-s-list', img='v5-s-list', dark=True, hold=2300),
    kh(k='app', scr='v5-s-compare', img='v5-s-compare', dark=True, hold=2600),
    kh(k='app', scr='v5-s-book', img='v5-s-book', dark=True, hold=2300),
    kh(k='app', scr='v5-s-sent', img='v5-s-sent', dark=True, hold=1900),
    dict(k='fly', to='mg'),
    dict(k='cap', t='%s · bot Daisy báo ngay' % AGS),
    mg(k='msg', d='bot', text=B['notify']['text'], rows=B['notify']['rows']),
    mg(k='tap', t=B['notify']['rows'][0][0]),
    mg(k='msg', d='bot', text=B['confirmed']['text'], rows=B['confirmed']['rows']),
    dict(k='cap', t='Thứ 5, 3/12 · 08:30'),
    mg(k='msg', d='bot', text=R['pre30']['text'], rows=R['pre30']['rows']),
    dict(k='cap', t='Sau buổi xem'),
    mg(k='msg', d='bot', text=R['feedback']['text'], rows=R['feedback']['rows']),
    mg(k='tap', t='👍 Khách thích'),
    mg(k='msg', d='bot', text=R['feedback']['liked']['text'], rows=R['feedback']['liked']['rows']),
    dict(k='fly', to='kh'),
    kh(k='msg', d='me', text="Coral Bay is perfect. I'll take it! When can we sign?"),   # LOI NHAN VAT (Emma go)
    dict(k='fly', to='mg'),
    dict(k='cap', t='Emma ký HĐ · trạng thái: Đã kí HĐ'),
    mg(k='msg', d='bot', text=cg['set_status_reply']['text'], rows=cg['set_status_reply']['rows']),
    mg(k='msg', d='me', text=R['deal_saved']['typed']),   # LOI MG (go so tien)
    mg(k='msg', d='bot', text=R['deal_saved']['replies'][0]['text'], rows=R['deal_saved']['replies'][0]['rows'], hold=3200),
    dict(k='cap', t='Trọn vòng: gửi → xem → ký → hoa hồng'),
]
assert '👍 Khách thích' in sum(R['feedback']['rows'], [])
J = dict(mg=dict(label='Môi giới · ' + AGS, av='D', name='Daisy', sub='bot'),
         kh=dict(label='Khách · Emma', av='N', name=AG, sub='last seen recently'),   # may Emma: chat voi moi gioi (shareMessage gui tu tai khoan MG)
         data=dict(match=dict(title='Căn hợp với khách', client=m['client'], tags=m['needTags'], sec=m['section_title'], best=m['best_button'],
                              hint='Chạm ô tròn để chọn nhiều căn, gửi chung một tin.', bottom=m['bottom_button'], rows=rows),
                   review=review, picker=picker, s=s),
         steps=steps)
(V5 / 'src' / 'journey.json').write_text(json.dumps(J, ensure_ascii=False), encoding='utf-8')
print('journey.json', len(steps), 'buoc')
