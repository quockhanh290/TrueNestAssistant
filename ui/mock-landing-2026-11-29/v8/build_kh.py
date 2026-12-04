"""Trang gioi thieu RIENG cho nguoi thue (Ember) - chu du an 02/12: "Looking for a rental" ghi ro sap ra mat, giai doan nay chi
moi moi gioi, "nhung can tach rieng va lam tuong tu nhu trang moi gioi, day du cac luong cua khach thue".
Dung lai khung cua trang moi gioi (build_v8: token, phong, css, trinh phat demo chat + man mini app), khong sua phan BODY cua no.
Noi dung = man + tin THAT do real_kh.py chup/ghi (shots_kh/*.jpg, shots_kh/real.json): man mini app khach v3 that tren the gioi
thu cua tests/acceptance, tin bot qua ham that (feat_renter._step_view/_saved_view/keep_ask_content, feat_renter_outbox._content).
Khong co nut mo bot khach (chua mo cho nguoi thue).
Chay: python build_kh.py (import build_v8 = dung lai ca trang moi gioi, ket qua trang do khong doi)
Ra: TrueNest-nguoi-thue-v8.html"""
import base64, html, io, json, re
from PIL import Image
import build_v8 as B
from build_v8 import L, step, dm, shot

V8 = B.V8
KH = V8 / 'shots_kh'
R = json.loads((KH / 'real.json').read_text(encoding='utf-8'))
T = R['text']
B.IMG_DIRS.append(KH)          # shot() (anh o man dau) tim them trong shots_kh

# --- anh man that -> TN_IMG (chi anh cua trang nay; trang moi gioi giu bo anh rieng)
SCR = ['kh-request', 'kh-offers', 'kh-compare', 'kh-home', 'kh-offers-picked', 'kh-schedule0', 'kh-schedule1', 'kh-schedule',
       'kh-booked', 'kh-me', 'kh-debrief', 'kh-kept']
EN = list(SCR)          # moi man deu co ban tieng Anh that (real_kh.py chup ca vi + en, chu du an 02/12)
TAPS = R['taps']        # khung that cua nut khach cham tren tung man (bounding box / 390x820), theo ngon ngu
IMG = {}
for k in SCR + [n + '-en' for n in EN]:
    for s in ('', '-toi'):
        im = Image.open(KH / (k + s + '.jpg')).convert('RGB'); assert abs(im.width / im.height - 390 / 820) < .005, (k, im.size)
        b = io.BytesIO(); im.resize((480, round(480 * 820 / 390)), Image.LANCZOS).save(b, 'JPEG', quality=78, optimize=True, progressive=True)
        IMG[k + s + '.jpg'] = 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
TN_IMG_JS = 'window.TN_IMG=' + json.dumps(IMG) + B._rest
# man that trong trinh phat demo: them ten cac man kh-* vao bo man anh chup (shot2 cua build_v8)
_a = "  LSCR['m5x-ha'] = function"
assert B.DEMO_JS.count(_a) == 1
DEMO_JS = B.DEMO_JS.replace(_a, "  " + json.dumps(SCR + [n + '-en' for n in EN])
                            + ".forEach(function (n) { LSCR[n] = function () { return shot2(n); }; });\n" + _a)
# buoc 3 di man app -> tin bot: tin moi cua bot dua khung ve tab Chat (chi trang nay; trang moi gioi giu nguyen)
_b = "        if (s.k === 'msg') {\n          if (s.d !== 'me') {"
assert DEMO_JS.count(_b) == 1
DEMO_JS = DEMO_JS.replace(_b, "        if (s.k === 'msg') {\n          self.tab('chat');\n          if (s.d !== 'me') {")
# tin bot gui parse_mode HTML (RENTERMSG2: <b>...</b>): s.html = chu da escape, chi tra lai the <b>/<i> (build dung o bot())
_c = "html += esc(s.text).replace("
assert DEMO_JS.count(_c) == 1
DEMO_JS = DEMO_JS.replace(_c, "html += (s.html || esc(s.text)).replace(")


# --- kich ban chat: chu + nut nguyen van tu real.json (vi va en)
def tg_html(text):
    """Chu Telegram parse_mode HTML -> HTML an toan: escape het, chi tra lai <b> <i> <code> (cac the bot khach dung)."""
    out = html.escape(html.unescape(text), quote=False)
    for t in ('b', 'i', 'code'):
        out = out.replace('&lt;%s&gt;' % t, '<%s>' % t).replace('&lt;/%s&gt;' % t, '</%s>' % t)
    return out


def bot(key, lang):
    m = T[key][lang]
    s = {'k': 'msg', 'd': 'bot', 'text': html.unescape(m['text']), 'rows': m['rows']}
    if '<' in m['text'] or '&' in m['text']:
        s['html'] = tg_html(m['text'])
    return s


def tap(key, lang, r=0, c=0):
    return {'k': 'tap', 't': T[key][lang]['rows'][r][c]}


def app(n, lang, hold=None, ring=False, ms=None):
    """ring=True: vong cham len nut that khach cham tiep tren man nay (TAPS do real_kh.py ghi)."""
    s = {'k': 'app', 'scr': n + ('-en' if lang == 'en' and n in EN else '')}
    if hold: s['hold'] = hold
    if ring: s['tap'] = TAPS[n][lang]
    if ms: s['ms'] = ms
    return s


# tin khach tu go o buoc 1: cau mau viet khop dung cac truong cua yeu cau trong the gioi thu (real.json _request.parsed_fields:
# 2 PN, Son Tra, toi da 15 trieu, vao o 13/11, co thu cung); the xac nhan phia sau la ham that tren chinh cac truong do
PF = R['text']['_request']['parsed_fields']
assert PF['bedrooms'] == 2 and PF['district'] == 'Sơn Trà' and PF['max_price'] == 15_000_000 and PF['pets'] == 'allowed' \
    and PF['move_in'].endswith('-11-13'), PF
NEED = {'vi': 'Mình cần thuê căn 2 phòng ngủ ở Sơn Trà, tối đa 15 triệu, vào ở 13/11. Mình có nuôi mèo.',
        'en': 'Looking for a 2-bedroom in Son Tra, up to 15 million, moving in on 13/11. I have a cat.'}
NAME = {'vi': 'Ember · Trợ lý thuê nhà TrueNest', 'en': 'Ember · TrueNest renter assistant'}
# nut chon ngon ngu: o ban en khach cham English
LANG_TAP = {'vi': (0, 0), 'en': (1, 0)}
for k in ('lang', 'mode', 'ask_text', 'confirm', 'saved', 'proposals', 'times_sent', 'booked', 'prep_evening', 'prep_soon', 'debrief_ask',
          'cancelled', 'keep_ask'):
    assert T[k]['vi']['text'] and T[k]['en']['text'], k
# tin that da gui qua renter_tick khop tin dung tu _content (doi chieu)
assert any(m['text'] == T['proposals']['vi']['text'] for m in T['_sent']['proposals']), T['_sent']['proposals']
assert [r[0] for r in T['saved']['vi']['rows']][:1] == ['Xem / sửa nhu cầu'] and \
    not any('So sánh' in b for r in T['saved']['vi']['rows'] for b in r), T['saved']   # chua co de xuat: khong nut So sanh
# gui gio: bot khach bao da gui (RENTERTIMESACK); tin that da gui qua renter_tick khop tin dung tu _content (doi chieu)
assert 'notice:times_sent' in T['_after_times']['queued_notices'], T['_after_times']
for k in ('times_sent', 'booked', 'prep_evening', 'prep_soon', 'debrief_ask'):
    assert T['_sent'][k] and T['_sent'][k][-1]['text'] == T[k]['vi']['text'], k

D = {}
for lang in ('vi', 'en'):
    sfx = '' if lang == 'vi' else 'e'
    sc = lambda steps, mini: {'name': NAME[lang], 'av': 'E', 'steps': steps, 'mini': mini}
    D['k1' + sfx] = sc([bot('lang', lang), tap('lang', lang, *LANG_TAP[lang]), bot('mode', lang), tap('mode', lang, 0, 0),
                        bot('ask_text', lang), {'k': 'msg', 'd': 'me', 'text': NEED[lang]},
                        bot('confirm', lang), tap('confirm', lang), bot('saved', lang),
                        tap('saved', lang), app('kh-request', lang)],      # nut 'Xem / sua nhu cau' (RENTERMSG2) mo man Nhu cau
                       [app('kh-request', lang)])
    # buoc 2: De xuat (cham So sanh) -> So sanh (cham can) -> Chi tiet (cham 'Chon can nay') -> De xuat voi 1 can da chon
    # (cham nut day dat lich = renterShortlist) -> man chon gio
    K2 = [('kh-offers', 1), ('kh-compare', 1), ('kh-home', 1), ('kh-offers-picked', 1), ('kh-schedule0', 0)]
    D['k2' + sfx] = sc([bot('proposals', lang), tap('proposals', lang)] + [app(n, lang, 4200, r) for n, r in K2],
                       [app(n, lang, ring=r, ms=3600) for n, r in K2])
    # buoc 3 noi tiep: chon gio (cham Ca buoi Sang, cham 14:00, cham Gui) -> tin 'Da gui N gio ranh toi M moi gioi'
    # (RENTERTIMESACK, nut Sua gio ranh) -> tin 'Lich xem da duoc chot' -> cham Xem lich -> Lich da dat
    K3 = [('kh-schedule0', 1), ('kh-schedule1', 1), ('kh-schedule', 1)]
    D['k3' + sfx] = sc([app(n, lang, 4200, r) for n, r in K3] + [bot('times_sent', lang), bot('booked', lang),
                        tap('booked', lang), app('kh-booked', lang)],
                       [app(n, lang, ring=r, ms=3600) for n, r in K3] + [app('kh-booked', lang)])
    D['k4' + sfx] = sc([bot('prep_evening', lang), bot('prep_soon', lang)], [app('kh-booked', lang)])
    D['k5' + sfx] = sc([bot('debrief_ask', lang)], [app('kh-debrief', lang)])
    D['k6' + sfx] = sc([bot('cancelled', lang), bot('keep_ask', lang)], [dict(app('kh-kept', lang), ms=3600), app('kh-me', lang)])
for k in D:                         # moi nut duoc cham phai co trong tin ngay truoc no
    S = D[k]['steps']
    for i, s in enumerate(S):
        if s['k'] == 'tap':
            assert any(s['t'] in r for r in S[i - 1]['rows']), (k, s)
B.D.update(D)                       # dm() kiem ten kich ban trong B.D


def dmL(key):
    return '<div class="dm" data-demo="%s" data-l="vi"></div><div class="dm" data-demo="%se" data-l="en"></div>' % (key, key)


STEPS = ''.join([
    step(1, 'orange', L('Chia sẻ nhu cầu tìm nhà', 'Share what you are looking for'),
         L('Ember hỗ trợ 5 ngôn ngữ: Việt, Anh, Nga, Trung và Hàn. Bạn mô tả nhu cầu trong một tin nhắn hoặc trả lời lần lượt từng câu hỏi; Ember ghi nhận ngân sách, số phòng ngủ, khu vực, ngày chuyển vào và gửi lại để bạn xác nhận. Bạn có thể chỉnh sửa sau trong mini app.',
           'Ember speaks 5 languages: Vietnamese, English, Russian, Chinese, Korean. Write your need in one message (or answer a few questions); Ember reads out budget, bedrooms, area and move-in date and asks you to confirm. Edit it later in the mini app.', 'p'),
         dmL('k1')),
    step(2, 'blue', L('Nhận đề xuất căn phù hợp', 'Get offers that match'),
         L('Ember gửi nhu cầu của bạn, không kèm thông tin liên hệ, tới các môi giới có căn phù hợp và báo cho bạn khi có đề xuất. Trong mini app, bạn so sánh giá, diện tích, tiền cọc và chính sách thú cưng cạnh nhau, mở từng căn và chạm «Chọn căn này», rồi quay lại danh sách và chạm «Đặt lịch xem» để chọn giờ. Ở bước này, số điện thoại của cả hai bên vẫn được ẩn.',
           'Ember sends your need, without your contact details, to agents with matching homes and tells you when offers arrive; in the app you see the list, compare price, size, deposit and pets side by side, open a home and tap “Choose this home”. Back on the list, tap “Book viewings” to pick times. Both sides\' phone numbers stay hidden at this point.', 'p'),
         dmL('k2')),
    step(3, 'teal', L('Chọn thời gian xem nhà', 'Pick times to view'),
         L('Trên màn hình chọn giờ, bạn đánh dấu tất cả khung giờ rảnh (cả buổi hoặc từng giờ) rồi chạm «Gửi giờ rảnh». Ember xác nhận ngay số khung giờ đã gửi và số môi giới nhận được, kèm nút «Sửa giờ rảnh» nếu bạn muốn thay đổi. Khi môi giới chốt một giờ, Ember báo «Lịch xem đã được chốt» kèm tên, số điện thoại của môi giới và căn sẽ xem; chạm «Xem lịch» để mở lịch đã đặt. Đến lúc này, môi giới mới nhận được số điện thoại của bạn.',
           'On the times screen, mark every time you are free (a whole part of the day or single hours), then tap “Send free hours”. Ember confirms right away how many times went to how many agents, with an “Edit free times” button if you want to change them. When the agent confirms one, Ember sends “Your viewing is booked” with the agent\'s name, number and the home; tap “View schedule” to open your booking. Only now does the agent receive your number.', 'p'),
         dmL('k3')),
    step(4, 'purple', L('Nhắc lịch và chuẩn bị trước buổi xem', 'Reminders and getting ready'),
         L('Lúc 20:00 tối hôm trước, Ember gửi lịch xem ngày mai kèm 7 câu nên hỏi khi xem nhà. 30 phút trước buổi xem, Ember nhắc 4 điều cần lưu ý để tránh rủi ro mất tiền cọc.',
           'At 20:00 the evening before, Ember sends tomorrow\'s viewings with 7 questions worth asking on the spot. 30 minutes before, 4 things to keep your deposit safe.', 'p'),
         dmL('k4')),
    step(5, 'green', L('Đánh giá sau mỗi buổi xem', 'Rate each viewing'),
         L('Một giờ sau buổi xem, Ember hỏi cảm nhận của bạn về từng căn: Ưng, Không ưng, Có thể chốt hoặc Không xem được. Bạn có thể ghi thêm chi tiết nếu muốn.',
           'An hour after the viewing Ember asks about each home: liked, not for me, may sign, or could not view. Add details if you like.', 'p'),
         dmL('k5')),
    step(6, 'red', L('Linh hoạt thay đổi kế hoạch', 'Plans can change'),
         L('Nếu lịch xem bị hủy, Ember báo ngay và cho bạn chọn lại giờ. Khi nhu cầu kết thúc, bạn có thể giữ lại danh sách căn đã ưng để xem sau. Mọi thông tin đều nằm ở trang chính của bạn trong mini app.',
           'If a viewing is cancelled Ember tells you right away and lets you book another time. When the request ends you can keep the list of homes you liked. Everything sits on your home screen in the mini app.', 'p'),
         dmL('k6')),
])
# nhan giai doan cho 6 buoc (Khanh duyet 04/12, hoc tu V3.3): dat o buoc mo dau moi giai doan
import landing_extra as EXTRA
for _n, _vi, _en in ((1, 'Giai đoạn 1 · Chia sẻ nhu cầu', 'Stage 1 · Share your need'),
                     (2, 'Giai đoạn 2 · Khám phá lựa chọn', 'Stage 2 · Explore options'),
                     (3, 'Giai đoạn 3 · Đặt lịch và xem nhà', 'Stage 3 · Book and view')):
    _o = '<span class="no">%d</span><h3>' % _n
    assert STEPS.count(_o) == 1, _n
    STEPS = STEPS.replace(_o, '<span class="no">%d</span>%s<h3>' % (_n, L(_vi, _en, 'span', ' class="phase"')))
LINES = [
    ('orange', 'Linh hoạt điều chỉnh nhu cầu', 'Chỉnh ngân sách, số phòng, khu vực và ngày chuyển vào ngay trong ứng dụng; mỗi nhu cầu hiển thị số lượt sửa còn lại và thời hạn.',
     'Edit your need in the app', 'Budget, bedrooms, area, move-in date; each request shows its edits left and end date.'),
    ('teal', 'Bảo vệ thông tin cá nhân', 'Môi giới chỉ nhận được số điện thoại của bạn khi đã xác nhận giờ xem; trang Riêng tư cho biết những ai đang có số của bạn.',
     'Your details stay private', 'Agents get your number only after they confirm a viewing time; the Privacy page shows who has your number.'),
    ('purple', 'Lưu căn yêu thích và lịch sử xem', 'Căn đã ưng được giữ lại sau khi nhu cầu kết thúc, cùng lịch sử các buổi đã xem và cảm nhận của bạn.',
     'Liked homes, history', 'Liked homes kept after a request ends; a history of past viewings and your notes.'),
]
MLINES = ''.join('<li style="--a:var(--acc-%s)"><h3>%s</h3>%s</li>' % (a, L(t, te), L(x, xe, 'p')) for a, t, x, te, xe in LINES)

MG_PAGE = 'TrueNest-gioi-thieu-v8.html'
def fan(sfx, lang):
    """3 man o dau trang, theo ngon ngu trang (chu du an 03/12: ban en phai la anh tieng Anh)"""
    return ('<div class="fan" aria-hidden="true" data-l="%s">' % lang
            + shot('kh-offers%s.jpg' % sfx, 'f1', crop=None, sb=True)
            + shot('kh-me%s.jpg' % sfx, 'f2', crop=None, sb=True)
            + shot('kh-booked%s.jpg' % sfx, 'f3', crop=None, sb=True) + '</div>')


FAN = fan('', 'vi') + fan('-en', 'en')
SOON = L('Sắp ra mắt', 'Coming soon', 'span', ' class="soon"')
BODY = (
    '<header class="pg-hd"><a class="brand" href="#top">TrueNest</a><div class="ctl">'
    '<button class="pg-tg" id="langBtn" type="button" aria-label="Language / Ngôn ngữ"><span data-l="vi">English</span><span data-l="en">Tiếng Việt</span></button>'
    '<button class="pg-tg" id="schemeBtn" type="button" aria-label="Sáng / Tối"><span data-l="vi">Nền tối</span><span data-l="en">Dark</span></button>'
    '<a class="pg-go" href="%s">%s</a></div></header>' % (MG_PAGE, L('Cho môi giới', 'For agents'))
    + '<main id="top">'
    '<section class="pg-hero"><div class="pg-w hw"><div class="pg-ht"><div class="soonw">' + SOON + '</div>'
    + L('<span class="pg-nw">Nói một lần.</span><br>Ember <span class="pg-nw">tìm căn.</span>',
        '<span class="pg-nw">Say it once.</span><br>Ember <span class="pg-nw">finds the home.</span>', 'h1')
    + L('Không cần lặp lại nhu cầu với từng môi giới. Ember giúp bạn kết nối với những môi giới có căn phù hợp, so sánh các lựa chọn và sắp xếp lịch xem nhà.',
        'No need to repeat yourself to every agent. Ember connects you with agents who have matching homes, helps you compare options and arranges viewings.', 'p', ' class="lede"')
    + L('Hiện TrueNest chỉ dành cho môi giới được mời; Ember chưa mở cho người thuê.',
        'For now TrueNest is for invited agents only; Ember is not yet open to renters.', 'p', ' class="lede soonh"')
    + '<div class="acts"><a class="cta" href="#path">%s</a><a class="cta2" href="%s">%s</a></div>' % (
        L('Xem cách Ember hoạt động', 'See how Ember works'), MG_PAGE, L('Tôi là môi giới', 'I\'m an agent'))
    + '</div>' + FAN + '</div></section>'

    '<section class="path" id="path"><div class="pg-w">'
    + L('Một nhu cầu, từ tin nhắn đầu tiên đến khi chọn được nhà.', 'One request, from the first message to the right home.', 'h2')
    + L('Sáu bước dưới đây là tin nhắn và màn hình thực tế của Ember, theo đúng trình tự. Nút «Mini app» trên mỗi điện thoại mở màn hình tương ứng.',
        'The six steps below are Ember\'s real messages and screens, in order. The Mini app button on each phone opens the matching screen.', 'p', ' class="pg-sub"')
    + '<ol>' + STEPS + '</ol></div></section>'

    '<section class="stats"><div class="pg-w"><div class="stt">'
    + L('Những điều giúp bạn yên tâm hơn.', 'Things that give you peace of mind.', 'h2')
    + '<ul class="mlines">' + MLINES + '</ul>'
    + L('Giao diện và tin nhắn thực tế của bản thử nghiệm, dùng dữ liệu minh họa (môi giới và căn không có thật).',
        'Real screens and messages from the test build, sample data (agents and homes are not real).', 'p', ' class="note"')
    + '</div></div></section>'
    + EXTRA.KH_BLOCKS +
    '<section class="ember" id="kh"><div class="pg-w ew"><div class="et">' + SOON
    + L('Ember hiện chưa mở cho người thuê.', 'Ember is not open to renters yet.', 'h2')
    + L('Trong giai đoạn này, TrueNest chỉ dành cho môi giới được mời. Chúng tôi sẽ cập nhật trên trang này khi Ember sẵn sàng phục vụ người thuê.',
        'For now TrueNest is for invited agents only. We will update this page when Ember is ready for renters.', 'p', ' class="soonp"')
    + '<a class="cta inv" href="%s">%s</a></div></div></section>' % (MG_PAGE, L('Xem Daisy cho môi giới', 'See Daisy for agents'))

    + '<footer class="ft"><div class="pg-w"><b>TrueNest</b><span>' + L('Đà Nẵng, 2026', 'Da Nang, 2026') + '</span>'
    '<a href="%s">%s</a><span>%s</span>' % (MG_PAGE, L('Daisy cho môi giới', 'Daisy for agents'),
                                           L('Ember (sắp ra mắt)', 'Ember (coming soon)'))
    + '<a href="TrueNest-dieu-khoan.html">' + L('Điều khoản', 'Terms') + '</a><a href="TrueNest-hoi-dap.html">' + L('Câu hỏi thường gặp', 'FAQ') + '</a>' + EXTRA.MAIL + '</div></footer>'
    + '</main>'
)
assert 'truenest_sale_stagingbot' not in BODY and 't.me/' not in BODY      # chua mo cho nguoi thue: khong co nut mo bot khach
# tren nen hero (mau dat) nhan Sap ra mat dao mau; dong "chi moi moi gioi" dam hon
CSS_KH = ('.pg-hero .soon{background:var(--b-hero-fg);color:var(--b-hero-bg)}.soonw{margin-bottom:14px}'
          '.pg-hero .soonh{font-weight:600;margin-top:10px}'
          '.ember .ew{padding-bottom:48px}')
assert not re.search(r'#[0-9a-fA-F]{3,8}\b', CSS_KH)
out_html = ('<!doctype html><html lang="vi" data-palette="cl"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<title>TrueNest · Ember cho người thuê (sắp ra mắt)</title><script>' + B.HEAD_JS + '</script>'
            '<style>' + B.TOKENS + '\n' + B.FONTS + '\n' + B.DEMO_CSS + '\n' + B.css + '\n' + CSS_KH + '</style></head><body>' + BODY
            + '<script>' + TN_IMG_JS + '</script>'
            + '<script>' + B.TN_JOURNEY_JS + '</script>'
            + '<script>window.TN_DEMOS=' + json.dumps(D, ensure_ascii=False) + ';</script>'
            + '<script>' + DEMO_JS + '</script>'
            + '<script>' + B.js + '</script></body></html>')
out = V8 / B.KH_PAGE
out.write_text(out_html, encoding='utf-8')
print(out, round(out.stat().st_size / 1e6, 2), 'MB; _rest', len(B._rest), 'journey', len(B.TN_JOURNEY_JS))
