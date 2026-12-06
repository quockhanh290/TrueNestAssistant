"""Landing v8 (Khanh 01/12: v7 'xau va boring' -> lam v8). Do v7: chi 14% diem anh co mau, gan het nam o 1 anh + dai Ember.
Huong v8:
- Bo mau cl (kem + cam dat) = dung bo mau mac dinh cua app, nen anh chup man hinh that cua app khop mau trang.
- Man dau: nen cam dat tran mep, tieu de lon chu trang, 3 anh chup that cua app xoe ra (trang can cua moi gioi, trang khach
  nhan, man de xuat cua nguoi thue). Chuyen dong khi tai trang: 3 anh nang len lan luot. Mot lan duy nhat.
- Mot can, tu tin dang toi luc chot: 5 buoc that, moi buoc mot mau nhan rieng (bo 6 mau), moi buoc mot cach trinh bay:
  1 nhap can (tin goc <-> ban tom tat sang cung mau, chay khi cuon toi), 2 khop khach (anh man Can hop voi khach + tin bot),
  3 khach nhan (trang can cong khai + tin tieng Anh), 4 lich xem (man chon gio cua khach + tin nhac), 5 chot (tin hoi ket qua).
- Viec nho khac: danh sach chu ngan. Ember: dai muc dam, anh man de xuat that + tin chon ngon ngu that.
Chu bot: nguyen van tu kich ban demo v5 (window.TN_DEMOS). Anh: ui/mock-landing-2026-11-29/assets + webapp/static/landing/img
(anh chup app that, co ban toi '-toi'), thu nho 440px nhung vao trang. Khong ma hex ngoai tokens.
Ra: TrueNest-gioi-thieu-v8.html"""
import ast, base64, html, io, json, pathlib, re
from PIL import Image
V8 = pathlib.Path(__file__).resolve().parent
LAND = V8.parent; REPO = LAND.parent.parent
src = (LAND / 'v5' / 'TrueNest-gioi-thieu-v5.html').read_text(encoding='utf-8')
css = (V8 / 'v8.css').read_text(encoding='utf-8'); js = (V8 / 'v8.js').read_text(encoding='utf-8')
import landing_extra as EXTRA  # khoi gia/goi, hoi dap, keu goi cuoi, email (Khanh duyet 04/12)
assert not re.search(r'#[0-9a-fA-F]{3,8}\b', css + js), 'ma hex ngoai tokens.css'

styles = re.findall(r'<style>(.*?)</style>', src[:src.index('<body')], flags=re.S)
TOKENS = styles[0]; assert '--b-bg' in TOKENS and 'data-palette="cl"' in TOKENS
FONTS = '\n'.join(re.findall(r'@font-face\{[^}]*\}', styles[1])); assert FONTS.count('@font-face') >= 3
# trinh phat demo chat cua v5 (demo.js) + anh man app (TN_IMG) + chi phan CSS cua demo (bo luat trang v5 trung lop voi v8)
import sys; sys.path.insert(0, str(V8)); from demo_css import extract
import brand_web as BW  # logo Rc + favicon (BRAND 06/12)
SCRIPTS = re.findall(r'<script>(.*?)</script>', src, flags=re.S)
TN_IMG_JS = next(s for s in SCRIPTS if s.startswith('window.TN_IMG='))
TN_JOURNEY_JS = next(s for s in SCRIPTS if s.startswith('window.TN_JOURNEY='))  # du lieu cho cac man v5-* (JD())
# anh can trong demo (chu du an 01/12: "sao chon hinh xau vay"): v5 cat tu anh chup man app (phong tranh Dali, con dinh
# nhan "Con trong"/"1/5" in san trong anh) -> thay bang anh CC0 trong data/demo/img (CREDITS.md), cat dung khung cu.
# Coral Bay Suites (tam nhin bien) = living-11 (phong khach nhin ra bien); can 70 m2 = living-01; 'photo' (Sea Breeze) giu.
_img, _end = json.JSONDecoder().raw_decode(TN_IMG_JS, len('window.TN_IMG='))  # cung the script con TN_DEMOS phia sau
_rest = TN_IMG_JS[_end:]
def _demo_photo(src, w, h):
    im = Image.open(REPO / 'data' / 'demo' / 'img' / src).convert('RGB')
    r = w / h; cw, ch = (im.width, round(im.width / r)) if im.width / im.height < r else (round(im.height * r), im.height)
    x, y = (im.width - cw) // 2, (im.height - ch) // 2
    im = im.crop((x, y, x + cw, y + ch)).resize((w, h), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=82, optimize=True, progressive=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
for _k, _src in (('scr-ph2.jpg', 'living-11.jpg'), ('fwd-coral.jpg', 'living-11.jpg'), ('scr-ph1.jpg', 'living-01.jpg')):
    _old = Image.open(io.BytesIO(base64.b64decode(_img[_k].split(',', 1)[1])))
    _img[_k] = _demo_photo(_src, *_old.size)
# ct-c (man chi tiet Coral Bay trong mini app that) chup lai 01/12 voi anh bia living-11 (scratch shoot_ctc.py = real_text_two_way.py
# --shoot, chi doi anh L24 trong lan chay) -> nam o LAND/assets (uu tien truoc webapp/static/landing/img); demo cung dung ban moi
for _k in ('ct-c.jpg', 'ct-c-toi.jpg'):
    _new = Image.open(LAND / 'assets' / _k).convert('RGB')
    _old = Image.open(io.BytesIO(base64.b64decode(_img[_k].split(',', 1)[1])))
    _b = io.BytesIO(); _new.resize(_old.size, Image.LANCZOS).save(_b, 'JPEG', quality=80, optimize=True, progressive=True)
    _img[_k] = 'data:image/jpeg;base64,' + base64.b64encode(_b.getvalue()).decode()
# buoc 2 tab Mini app = chuoi man THAT (v8/shoot_m2.py chup mini app tren bo demo, khung 390x820 = khung man demo):
# Chon khach (/send/clients) -> Xem lai (/send/review); TAPS = vi tri nut duoc cham (ti le khung) do luc chup (chu du an 01/12)
M2 = V8 / 'shots_m2'; TAPS = json.loads((M2 / 'taps.json').read_text(encoding='utf-8'))
for _k in ('m2-clients', 'm2-review', 'm2-sent'):
    for _s in ('', '-toi'):
        _im = Image.open(M2 / (_k + _s + '.jpg')).convert('RGB'); assert abs(_im.width / _im.height - 390 / 820) < .005, _im.size
        _b = io.BytesIO(); _im.resize((480, round(480 * 820 / 390)), Image.LANCZOS).save(_b, 'JPEG', quality=78, optimize=True, progressive=True)
        _img[_k + _s + '.jpg'] = 'data:image/jpeg;base64,' + base64.b64encode(_b.getvalue()).decode()
# buoc 3 tab Trang khach nhan = trang /s/ THAT khach mo tu link (v8/shoot_m3.py chup ca trang, rong 390) -> tu cuon tu tren xuong
# (thay man share-a ve tay: nut Book a viewing bi cat chu, khung Location trong; chu du an 01/12)
M3 = V8 / 'shots_m3'; M3H = json.loads((M3 / 'meta.json').read_text(encoding='utf-8'))['light']['h390']
for _s in ('', '-toi'):
    _im = Image.open(M3 / ('m3-share' + _s + '.jpg')).convert('RGB'); assert abs(_im.height * 390 / _im.width - M3H) < 2, (_im.size, M3H)
    _b = io.BytesIO(); _im.save(_b, 'JPEG', quality=74, optimize=True, progressive=True)
    _img['m3-share' + _s + '.jpg'] = 'data:image/jpeg;base64,' + base64.b64encode(_b.getvalue()).decode()
# diem dung cuoi: khung "Book a viewing" nam ngay duoi thanh gio/pin (54 don vi), khong cuon toi day trang: cuon toi day thi
# tieu de khung (1612) lot duoi thanh gio/pin, nhin nhu bi cat (chu du an 01/12)
M3F = json.loads((M3 / 'meta.json').read_text(encoding='utf-8'))['light']['form']; assert M3F and M3F['box'] > 820, M3F
M3N = round(min(M3H - 820.44, M3F['box'] - 54))
# buoc 4 nut Mini app = man THAT nut [Xem chi tiet] trong tin bao dat lich mo (v8/shoot_m4s.py: /v3/viewings/<id>, da hen 11:00)
for _s in ('', '-toi'):
    _im = Image.open(V8 / 'shots_m4s' / ('m4s-detail' + _s + '.jpg')).convert('RGB'); assert abs(_im.width / _im.height - 390 / 820) < .005, _im.size
    _b = io.BytesIO(); _im.resize((480, round(480 * 820 / 390)), Image.LANCZOS).save(_b, 'JPEG', quality=78, optimize=True, progressive=True)
    _img['m4s-detail' + _s + '.jpg'] = 'data:image/jpeg;base64,' + base64.b64encode(_b.getvalue()).decode()
# buoc 5 nut Mini app = chuoi man THAT sau buoi xem (v8/shoot_m5s.py): buoi xem Emma da ghi Khach thich (Ghi phan hoi / Ghi deal)
# -> cham Ghi deal -> form Ghi nhan hoa hong (Emma + can 1204 dien san tu buoi xem - DEALPREFILL, go 11,5tr) -> cham Luu -> the Da ghi hoa hong
M5S_TAPS = json.loads((V8 / 'shots_m5s' / 'taps.json').read_text(encoding='utf-8'))
for _k in ('m5s-detail', 'm5s-form', 'm5s-done'):
    for _s in ('', '-toi'):
        _im = Image.open(V8 / 'shots_m5s' / (_k + _s + '.jpg')).convert('RGB'); assert abs(_im.width / _im.height - 390 / 820) < .005, _im.size
        _b = io.BytesIO(); _im.resize((480, round(480 * 820 / 390)), Image.LANCZOS).save(_b, 'JPEG', quality=78, optimize=True, progressive=True)
        _img[_k + _s + '.jpg'] = 'data:image/jpeg;base64,' + base64.b64encode(_b.getvalue()).decode()
# muc Tin cu: chuoi man THAT tu nut [Mo can] cua ban tin sang (v8/real_b4.py): chi tiet An Thuong Loft "Can kiem tra lai"
# -> cham nhan trang thai -> sheet Xac nhan con trong -> nhan "Con trong" + toast
B4_TAPS = json.loads((V8 / 'shots_b4' / 'taps.json').read_text(encoding='utf-8'))
for _k in ('b4-detail', 'b4-sheet', 'b4-done'):
    for _s in ('', '-toi'):
        _im = Image.open(V8 / 'shots_b4' / (_k + _s + '.jpg')).convert('RGB'); assert abs(_im.width / _im.height - 390 / 820) < .005, _im.size
        _b = io.BytesIO(); _im.resize((480, round(480 * 820 / 390)), Image.LANCZOS).save(_b, 'JPEG', quality=78, optimize=True, progressive=True)
        _img[_k + _s + '.jpg'] = 'data:image/jpeg;base64,' + base64.b64encode(_b.getvalue()).decode()
# muc Can trung (v8/real_m3d.py), Lien moi gioi (v8/real_m5x.py), Quan ly can / Quan ly khach (v8/real_mgmt.py): man THAT sang/toi
REAL_TAPS = {}
for _d, _ks in (('shots_m3d', ('m3d-pick', 'm3d-done')),
                ('shots_m5x', ('m5x-board', 'm5x-picked', 'm5x-open')),
                ('shots_mgmt', ('mg-listings', 'mg-listings-detail', 'mg-clients', 'mg-clients-detail'))):
    REAL_TAPS.update(json.loads((V8 / _d / 'taps.json').read_text(encoding='utf-8')))
    for _k in _ks:
        for _s in ('', '-toi'):
            _im = Image.open(V8 / _d / (_k + _s + '.jpg')).convert('RGB'); assert abs(_im.width / _im.height - 390 / 820) < .005, _im.size
            _b = io.BytesIO(); _im.resize((480, round(480 * 820 / 390)), Image.LANCZOS).save(_b, 'JPEG', quality=78, optimize=True, progressive=True)
            _img[_k + _s + '.jpg'] = 'data:image/jpeg;base64,' + base64.b64encode(_b.getvalue()).decode()
REAL_SCR = ['m3d-pick', 'm3d-done', 'm5x-board', 'm5x-picked', 'm5x-open',
            'mg-listings', 'mg-listings-detail', 'mg-clients', 'mg-clients-detail']
TN_IMG_JS ='window.TN_IMG=' + json.dumps(_img) + _rest
DEMO_JS = next(s for s in SCRIPTS if 'function boot(demos)' in s)
def _gmap():
    """Ban do man chi tiet can buoc 1: URL Google Static Maps ky bang chinh geo/ cua app (cung khoa voi app, doc tu moi truong
    hoac .env gan nhat phia tren repo). Duong Hoang Sa + Son Tra: phuong cu 'Man Thai' khong ra vung nao trong danh muc."""
    import os
    for d in (REPO, *REPO.parents):
        if (d / '.env').is_file():
            for ln in (d / '.env').read_text(encoding='utf-8').splitlines():
                k, _, v = ln.partition('=')
                if k in ('GOOGLE_MAPS_KEY', 'GOOGLE_MAPS_SIGNING_SECRET') and not os.environ.get(k):
                    os.environ[k] = v.strip().strip('"')
            break
    sys.path.insert(0, str(REPO)); from geo import map_geo, map_google
    map_google._count_signed_url = lambda: None   # dung trang gioi thieu khong dem vao so lieu ops
    parsed = {'street': 'Hoàng Sa', 'district': 'Sơn Trà', 'city': 'Đà Nẵng'}
    t = map_geo.resolve_map_target(parsed); assert t and t['level'] == 'street', t
    g = {'url': map_google.static_url(t), 'url_dark': map_google.static_url(t, dark=True),
         'maps_url': map_geo.maps_search_url(parsed, t, city=parsed['city'])}
    assert all(g.values()) and '"' not in ''.join(g.values()) and "'" not in ''.join(g.values()), 'thieu khoa Google Maps'
    return {k: html.escape(v) for k, v in g.items()}
GMAP = _gmap()
_ha = json.loads((V8 / 'shots_m5x' / 'real.json').read_text(encoding='utf-8'))['after_confirm']
assert len(_ha) == 1 and _ha[0]['chat'] == 900000103 and 'Liên hệ: Nguyễn Hải Yến' in _ha[0]['text'], _ha
M5X_HA = ('<div class="dm-msgs hachat"><div class="dm-in"><div class="dm-g in"><div class="dm-m in">'
          + html.escape(_ha[0]['text']) + '<span class="dm-t">09:42</span></div><div class="dm-kb">'
          + ''.join('<div class="dm-kr">' + ''.join('<span>' + html.escape(b['text']) + '</span>' for b in r) + '</div>'
                    for r in _ha[0]['full']) + '</div></div></div></div>')
M1_N = 1322 # do cao phan troi cua man m1-detail (don vi --u, khung 390): do lai bang scratch tm8.py moi khi doi noi dung man
# v8 (chu du an 01/12): nut phat lai gop vao nut Bot Telegram (bam = chay lai chat); nut Mini app luon co,
# kich ban khong co man app thi dung man 'mini' gan rieng (man mini app that, ham LSCR cua v5)
for a, b in [
    ("this.bC = h('button', 'on', 'Bot Telegram');",
     "this.bC = h('button', 'on', '<span aria-hidden=\"true\">↻ </span>Bot Telegram'); this.bC.setAttribute('aria-label', 'Bot Telegram, phát lại / replay');"),
    ("bar.appendChild(tabs); bar.appendChild(re);", "bar.appendChild(tabs);"),
    ("this.bC.onclick = function () { self.stop(); self.show(self.sc.steps.length); self.tab('chat'); };",
     "this.bC.onclick = function () { self.play(); };"),
    ("this.bA.onclick = function () { self.stop(); self.show(self.sc.steps.length); self.tab('app'); };",
     # man 'mini' dung lai moi lan bam, co hieu ung (anim=true): man dai (.tall) tu cuon cham xuong (chu du an 01/12)
     "this.bA.onclick = function () { self.stop(); self.show(self.sc.steps.length); if (self.sc.mini) self.mini(); self.tab('app'); };"),
    # mini = mot man hoac chuoi man: moi man dung ms, ve vong cham len nut 'tap' (bo chon trong man hoac [x,y,w,h] ti le khung)
    # roi sang man ke; bam tab khac / bam lai thi dung (tok) va chay lai tu dau
    ("Demo.prototype.stop = function () { this.tok++; };",
     "Demo.prototype.stop = function () { this.tok++; };\n"
     "  Demo.prototype.ring = function (t) {\n"
     "    var scr = this.app.querySelector('.scr'), r = t;\n"
     "    if (!t) return;   /* man chuyen goc nhin (vd Lien moi gioi: MG Thu Ha -> ban), khong cham nut nao */\n"
     "    if (typeof t === 'string') { var a = scr.getBoundingClientRect(), b = scr.querySelector(t).getBoundingClientRect();\n"
     "      r = [(b.left - a.left) / a.width, (b.top - a.top) / a.height, b.width / a.width, b.height / a.height]; }\n"
     "    var d = document.createElement('div'); d.className = 'mtap';\n"
     "    d.style.cssText = 'left:' + r[0] * 100 + '%;top:' + r[1] * 100 + '%;width:' + r[2] * 100 + '%;height:' + r[3] * 100 + '%';\n"
     "    scr.appendChild(d);\n"
     "  };\n"
     "  Demo.prototype.mini = function () {\n"
     "    var self = this, my = ++this.tok, M = [].concat(this.sc.mini);\n"
     "    function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }\n"
     "    self.add(M[0], true);\n"
     "    (async function () {\n"
     "      for (var i = 0; i < M.length - 1; i++) {\n"
     "        await wait(M[i].ms || 2400); if (my !== self.tok) return;\n"
     "        self.ring(M[i].tap); await wait(1000); if (my !== self.tok) return;\n"
     "        self.add(M[i + 1], true);\n"
     "      }\n"
     "    })();\n"
     "  };"),
    # man mini app trong kich ban (vd buoc 4: Cho chot -> khach -> Lich xem) dung 1,8 s thi chuyen: nhanh qua, chua kip doc
    # (chu du an 01/12) -> 4 s; nut chay lai / chuoi mini tinh rieng
    # buoc app co 'tap' (buoc 4 man that): het hold thi ve vong cham len nut, 1 s sau moi sang man ke
    ("if (i < S.length - 1) await wait(s.hold || 1800);",
     "if (i < S.length - 1) { await wait(s.hold || 4000); if (s.tap && ok()) { self.ring(s.tap); await wait(1000); } }"),
    # man buoc 2: anh chup that sang/toi + hop chon cuoc tro chuyen do Telegram ve khi bam Gui (shareMessage); ten chat = khach demo
    ("LSCR['v5-picker'] = function () {",
     "function shot2(n) { return '<img class=\"shot2 li\" src=\"' + isrc(n) + '\" alt=\"\"><img class=\"shot2 dk\" src=\"' + isrc(n + '-toi') + '\" alt=\"\">'; }\n"
     "  LSCR['m2-detail'] = function () { return LSCR['m1-detail']().replace('class=\"tall\"', 'class=\"tall still\"'); };\n"
     "  LSCR['m2-clients'] = function () { return shot2('m2-clients'); };\n"
     "  LSCR['m3-share'] = function () { return '<div class=\"tall\" style=\"--n:" + str(M3N) + ";transition-duration:16s;transition-delay:.8s\">' + shot2('m3-share').replace(/shot2/g, 'shot3') + '</div>'; };\n"
     "  LSCR['m2-review'] = function () { return shot2('m2-review'); };\n"
     "  LSCR['m2-sent'] = function () { return shot2('m2-sent'); };\n"
     "  LSCR['m4s-detail'] = function () { return shot2('m4s-detail'); };\n"
     "  " + json.dumps(['m5s-detail', 'm5s-form', 'm5s-done', 'b4-detail', 'b4-sheet', 'b4-done'] + REAL_SCR) + ".forEach(function (n) { LSCR[n] = function () { return shot2(n); }; });\n"
     # man cuoi Lien moi gioi (chu du an 02/12): tin THAT bot gui MG Thu Ha sau khi ban xac nhan (real_m5x.py, after_confirm)
     "  LSCR['m5x-ha'] = function () { return " + json.dumps(M5X_HA) + "; };\n"
     "  LSCR['m2-picker'] = function () {\n"
     "    var c = [['Emma Wilson', 'last seen recently'], ['Liu Wei', 'online'], ['Anna Novak', 'last seen yesterday']];\n"
     "    return shot2('m2-review') + '<div class=\"tgdim\"></div><div class=\"tgp\"><i class=\"tgg\"></i><b class=\"tgt\">Chọn cuộc trò chuyện</b>' +\n"
     "      '<div class=\"tgs\">' + I('srch', 16) + 'Tìm kiếm</div>' + c.map(function (x, i) {\n"
     "        return '<div class=\"tgc' + (i ? '' : ' on') + '\"><span class=\"av\">' + x[0].charAt(0) + '</span><div><b>' + x[0] + '</b><span>' + x[1] + '</span></div>' +\n"
     "          (i ? '' : '<span class=\"tgk\">' + I('chk', 14) + '</span>') + '</div>';\n"
     "      }).join('') + '<div class=\"tgsend\">Gửi</div></div>';\n"
     "  };\n"
     "  LSCR['v5-picker'] = function () {"),
    ("if (!sc.steps.some(function (s) { return s.k === 'app'; })) this.bA.style.display = 'none';",
     "if (!sc.mini && !sc.steps.some(function (s) { return s.k === 'app'; })) this.bA.style.display = 'none';"),
    # man chi tiet cho chinh can vua luu o buoc 1 (Coral Bay Suites 1204): so lieu lay tu ban tom tat that cua bot (m1 doan 1),
    # dung cac ham dung man cua v5 (ctc/detailTop: hero, price, facts, num, gr, abar); 2 khach hop = Liu Wei + Emma Wilson (m1 doan 4)
    ("LSCR['ct-c'] = ctc;",
     "LSCR['ct-c'] = ctc;\n  LSCR['m1-detail'] = function () {\n"
     "    var f = [['bed', '2', 'Phòng ngủ'], ['bath', '2', 'Phòng tắm'], ['area', '68 m²', 'Diện tích'], ['sofa', 'Full', 'Nội thất'],\n"
     "             ['eye', 'Biển', 'Tầm nhìn'], ['building', '12', 'Tầng'], ['clock', '6 tháng', 'Thuê tối thiểu'], ['tag', '1 tháng', 'Cọc']];\n"
     # ca trang nam trong .tall (co che cuon cua v5: translateY(-n), n do bang tm8.py); cuon cham 11 s de doc duoc (chu du an 01/12)
     "    return '<div class=\"hd\">TrueNest</div><div class=\"tall\" style=\"--n:" + str(M1_N) + ";top:calc(var(--u) * 44);transition-duration:11s\">' +\n"
     "      '<div class=\"hero\">' + PHX('scr-ph2') + '<span class=\"st\">Còn trống</span><span class=\"cnt\">1/5</span></div>' +\n"
     "      '<div class=\"price\">11,5tr<small>/tháng</small></div><div class=\"ttl\">Coral Bay Suites</div>' +\n"
     "      '<div class=\"facts\">' + f.map(function (x) { return '<div>' + I(x[0], 20) + '<b>' + x[1] + '</b><span>' + x[2] + '</span></div>'; }).join('') + '</div>' +\n"
     "      '<div class=\"num\"><div><span>Số trong tin</span><b>0900000101</b></div><span class=\"call\">' + I('phone', 18) + '</span></div>' +\n"
     # nhom viec duoi so dien thoai giong man that (webapp/static/v3/pages-listings.js tn-detail-work): Khach hop, Sua thong tin,
     # Bai dang, Sao chep link; khong co nhom nay thi man demo trong mot khoang duoi dong Khach hop (chu du an 01/12)
     "      '<div class=\"gpx\">' + gr('users', 'Khách hợp với căn này', '2 khách', { chev: 1, sub: 'Liu Wei · Emma Wilson' }) +\n"
     "        gr('edit', 'Sửa thông tin', '', { chev: 1 }) + gr('file', 'Bài đăng', '', { chev: 1 }) +\n"
     "        gr('link', 'Sao chép link', '', { sub: 'Dán vào Zalo, WhatsApp' }) + '</div>' +\n"
     # ban do ngay sau nhom viec nhu man that (pages-listings.js tn-map): anh Google Static Maps ky bang chinh geo/ cua app,
     # trinh duyet tai thang tu Google, khong luu anh (luat 08/11; chu du an chon 01/12); chip 'Vi tri gan dung · duong'
     "      '<div class=\"gpx mapx\"><a class=\"mm\" href=\"" + GMAP['maps_url'] + "\" target=\"_blank\" rel=\"noopener noreferrer\">' +\n"
     "        '<img class=\"li\" src=\"" + GMAP['url'] + "\" alt=\"Vị trí gần đúng\"><img class=\"dk\" src=\"" + GMAP['url_dark'] + "\" alt=\"\">' +\n"
     "        '<span class=\"chip\">' + I('pin', 14) + 'Vị trí gần đúng · Hoàng Sa</span></a>' + gr('pin', 'Mở Google Maps', '', { chev: 1 }) + '</div>' +\n"
     # phan duoi giong man that (pages-listings.js): Diem noi bat, Thong tin them (Vi tri / Dieu kien thue / Chi phi hang thang),
     # Mo ta. Tien ich bo vi tin khong neu (man that an muc rong); chi phi thieu hien '+ Chưa có' nhu che do moi gioi;
     # mo ta = tin goc bo gia + SDT, khach chua thay (luat RAWDESC 07/11). So lieu = ban tom tat that cua bot (m1 doan 1)
     "      '<div class=\"h3\">Điểm nổi bật</div><div class=\"chips2\"><i>View biển</i><i>Gần biển</i></div>' +\n"
     "      '<div class=\"h3\">Thông tin thêm</div><div class=\"h4\">Vị trí</div><div class=\"gpx kv\">' +\n"
     "      gr('pin', 'Địa chỉ', 'Hoàng Sa') + gr('map', 'Khu vực', 'Mân Thái, Sơn Trà') + gr('building', 'Tòa nhà', 'Coral Bay Suites') +\n"
     "      gr('door', 'Căn số', '1204') + gr('home', 'Loại nhà', 'Căn hộ') + gr('eye', 'Tầm nhìn', 'Biển') + gr('stairs', 'Tầng', '12') + '</div>' +\n"
     "      '<div class=\"h4\">Điều kiện thuê</div><div class=\"gpx kv\">' + gr('cash', 'Giá thuê', '11,5tr/tháng', { chev: 1 }) +\n"
     "      gr('clock', 'Thuê tối thiểu', '6 tháng') + gr('lock', 'Tiền cọc', '1 tháng') + '</div>' +\n"
     "      '<div class=\"h4\">Chi phí hằng tháng</div><div class=\"gpx kv\">' + gr('bolt', 'Điện', '+ Chưa có') + gr('drop', 'Nước', '+ Chưa có') +\n"
     "      gr('receipt', 'Phí quản lý', '+ Chưa có') + '</div>' +\n"
     "      '<div class=\"h3\">Mô tả</div><div class=\"desc\">Cho thuê căn hộ Coral Bay Suites 1204, đường Hoàng Sa, Sơn Trà. 2PN 2WC, 68m2, tầng 12, full nội thất, view biển, gần biển.</div>' +\n"
     "      '<div style=\"height:90px\"></div></div>' +\n"
     "      '<div class=\"abar\"><i class=\"soft\">Hẹn xem</i><i>Gửi khách</i></div>';\n  };"),
]:
    assert DEMO_JS.count(a) == 1, a
    DEMO_JS = DEMO_JS.replace(a, b)
DEMO_CSS = extract(re.sub(r'@font-face\{[^}]*\}', '', styles[1]) + '\n' + (styles[2] if len(styles) > 2 else ''))
assert '.dm-phone' in DEMO_CSS and '.scr' in DEMO_CSS and not re.search(r'(^|[},])\s*\.hero\{', DEMO_CSS)
i = src.index('window.TN_DEMOS='); D =json.loads(src[i + 16:src.index('</script>', i)].rstrip().rstrip(';'))
# anh cua tin chuyen tiep o buoc 1 nhung thang trong kich ban (khong qua TN_IMG) -> lan doi anh truoc bi sot; cung living-11
assert D['m1']['steps'][0]['photo'].startswith('data:image/jpeg')
_o = Image.open(io.BytesIO(base64.b64decode(D['m1']['steps'][0]['photo'].split(',', 1)[1])))
D['m1']['steps'][0]['photo'] = _demo_photo('living-11.jpg', *_o.size)
# gia can Coral Bay o buoc 1 = 11,5tr cho khop anh chup app that o man dau (ct-c) va buoc 3 (m3: "11.5tr anh da gui 6 ngay truoc"), v2
_ph = D['m1']['steps'][0].pop('photo'); _m1 = json.dumps(D['m1'], ensure_ascii=False)
for _a, _b, _n in (('12.5tr', '11.5tr', 1), ('12,5tr', '11,5tr', 2), ('12.5M', '11.5M', 2)):
    assert _m1.count(_a) == _n, (_a, _m1.count(_a)); _m1 = _m1.replace(_a, _b)
assert not re.search(r'12[.,]5', _m1); D['m1'] = json.loads(_m1); D['m1']['steps'][0]['photo'] = _ph
ST = lambda k, n: D[k]['steps'][n]
SCR = set(re.findall(r"LSCR\['([\w-]+)'\]\s*=", DEMO_JS))
# cat kich ban m1 thanh hai doan cho hai buoc: khop khach + tin cho khach; ghi da gui + trang khach nhan
D['m1a'] = dict(D['m1'], steps=D['m1']['steps'][0:4])  # chuyen tiep tin -> tom tat -> bam luu -> da luu
# bo doan 7-8 (bam Copy -> bot gui lai nguyen tin dang chu tron de chep): dung voi bot that (s2c_copy)
# nhung tren trang gioi thieu trong nhu trung hai tin (chu du an 01/12)
_m1 = D['m1']['steps']
assert _m1[7] == {'k': 'tap', 't': '📋 Copy tin nhắn'} and _m1[9]['t'] == '✅ Đã gửi cho khách'
# khep buoc 2 (chu du an 02/12): sau cham [Da gui cho khach] la tin that cua bot "Em da ghi gui 1 can cho Emma Wilson" (doan 10);
# buoc 3 mo dau bang chinh tin do (co link /s/) roi cham link -> hai buoc noi nhau
assert _m1[10]['k'] == 'msg' and 'Emma Wilson' in _m1[10]['text'] and '/s/' in _m1[10]['text'], _m1[10]
# SENTCONFIRM (chu du an 02/12): cau cu "Khi chi ay tra loi, anh bam [Khach da chon can]" la tan du truoc khi co link /s/;
# bot that doi cau -> lay nguyen van tu ham that broker_clients.feat_sendclient.sent_confirm_text (co link), giu dong link cu
sys.path[:0] = [str(REPO), str(REPO / 'webapp')]
from broker_clients.feat_sendclient import sent_confirm_text
_old, _link = _m1[10]['text'].split('\n🌐 ', 1)
assert _old == 'Em đã ghi gửi 1 căn cho <b>Emma Wilson</b> ✓. Khi chị ấy trả lời, anh bấm [Khách đã chọn căn]. Em sẽ nhắc lại sau 2 ngày.', _old
_m1[10]['text'] = sent_confirm_text(1, 'Emma Wilson', 'chị', 'anh', True) + '\n🌐 ' + _link
D['m1b'] = dict(D['m1'], steps=_m1[4:7] + _m1[9:11])
D['m1c'] = dict(D['m1'], steps=D['m1']['steps'][10:13])
# buoc 4 = duong link /s/ noi tiep buoc 2-3 (chu du an 01/12): Emma mo link Coral Bay, dat lich buoi sang 02/12 -> Daisy bao
# moi gioi kem nut gio trong buoi (feat_notify.build_booking_message) -> moi gioi cham 11:00 -> tin xac nhan. Chu + nut lay
# nguyen tu v8/real_m4s.py (ham/handler that tren bo demo, dong ho 01/12 20:00). 11:00: bo demo co lich 09:30 02/12 nen
# 09:00/10:00 kem canh bao trung lich. Thay tin cua duong bot khach (Chon can (2) / Chon gio xem) + 3 man ve tay.
# Nut Mini app = man that nut [Xem chi tiet] mo (/v3/viewings/<id>, shoot_m4s.py).
M4S = json.loads((V8 / 'shots_m4s' / 'real.json').read_text(encoding='utf-8'))
_rows = lambda full: [[b['text'] for b in r] for r in full]
_nt, _cf = M4S['notify'], M4S['confirm']
assert _nt['text'].startswith('📅 <b>Khách vừa đặt lịch xem!</b>') and 'Emma Wilson' in _nt['text'] and 'Coral Bay Suites' in _nt['text'], _nt
assert _rows(_nt['full'])[0] == ['✅ 09:00', '✅ 10:00', '✅ 11:00'] and ['👀 Xem chi tiết'] in _rows(_nt['full']), _nt
assert _cf['callback'].startswith('vw:cfh:11:') and _cf['status'] == 'scheduled' and 'trùng' not in _cf['sink'][-1]['text'], _cf
_v1s = D['v1']['steps']
assert [s['k'] for s in _v1s] == ['msg', 'tap', 'app', 'app', 'app'] and _v1s[1]['t'] == 'Chọn giờ xem', _v1s
D['v1'] = dict(D['v1'], steps=[{'k': 'msg', 'd': 'bot', 'text': _nt['text'], 'rows': _rows(_nt['full'])},
                               {'k': 'tap', 't': '✅ 11:00'},
                               {'k': 'msg', 'd': 'bot', 'text': _cf['sink'][-1]['text'], 'rows': _rows(_cf['sink'][-1]['full'])}],
              mini={'k': 'app', 'scr': 'm4s-detail'})
# buoc 5 = cung buoi xem Emma (khach rieng cua moi gioi, dat tu link): nhac 30 phut -> hoi sau buoi xem (ban khach rieng: Da xem /
# Khach thich / Khong den / Huy) -> cham Khach thich -> "Da ghi". Chu + nut nguyen tu real_m4s.py (frv._pre30_text/_feedback_text,
# handler vw_liked, dong ho 12:00 02/12). Thay kich ban Anna Novak (khach TrueNest, 2 can, vong ket qua tung can + Chot) cua v5:
# khach rieng khong co vong do; chot = man that Ghi deal -> form hoa hong (nut Mini app, shoot_m5s.py).
_p30, _fb, _lk = M4S['pre30'], M4S['feedback'], M4S['liked']
assert 'Emma Wilson' in _p30['text'] and '11:00, 02/12/2026' in _p30['text'] and 'Coral Bay Suites 11,5tr' in _p30['text'], _p30
assert _fb['is_truenest_viewing'] is False and 'Emma Wilson' in _fb['text'] and 'TrueNest' not in _fb['text'], _fb
assert _rows(_fb['full'])[0] == ['✅ Đã xem', '👍 Khách thích'], _fb
assert _lk and _lk[-1]['text'] == 'Đã ghi: Khách thích ✓', _lk
_v2s = D['v2']['steps']
assert _v2s[0]['k'] == 'msg' and 'Anna Novak' in _v2s[0]['text'] and _v2s[-2] == {'k': 'tap', 't': '🔑 Chốt'}, _v2s[0]
D['v2'] = dict(D['v2'], steps=[{'k': 'msg', 'd': 'bot', 'text': _p30['text'], 'rows': _rows(_p30['full'])},
                               {'k': 'msg', 'd': 'bot', 'text': _fb['text'], 'rows': _rows(_fb['full'])},
                               {'k': 'tap', 't': '👍 Khách thích'},
                               {'k': 'msg', 'd': 'bot', 'text': _lk[-1]['text'], 'rows': _rows(_lk[-1]['full'])}],
              mini=[{'k': 'app', 'scr': 'm5s-detail', 'tap': M5S_TAPS['m5s-detail'], 'ms': 3200},
                    {'k': 'app', 'scr': 'm5s-form', 'tap': M5S_TAPS['m5s-form'], 'ms': 4200},
                    {'k': 'app', 'scr': 'm5s-done'}])
# muc Tin cu (chu du an 02/12): thay tin v5 ve tay ("3 tin cua anh da cu", SIM-TOWER-1..3, nut "Cap nhat trong web app" khong co
# trong bot) bang ban tin sang THAT 08:00 02/12 (dong Tin can lam moi + nut) -> cham Xu ly tin cu -> 1 ✅ -> 2 ✅ -> "Xong! Da cap nhat 2 tin"
# (v8/real_b4.py, feat_remind_digests._morning + feat_stale.stale_action_cb). Nut Mini app = duong [Mo can]: chi tiet -> Xac nhan con trong
B4 = json.loads((V8 / 'shots_b4' / 'real.json').read_text(encoding='utf-8'))
assert D['b4']['steps'][0]['text'].startswith('📅 <b>3 tin của anh đã cũ'), D['b4']
_bf, _fl = B4['brief'], B4['flow']
assert [f['cb'].split(':')[1] for f in _fl] == ['more', 'ok', 'ok'] and _fl[-1]['text'].startswith('Xong! Đã cập nhật 2 tin'), _fl
D['b4'] = dict(D['b4'], steps=[{'k': 'msg', 'd': 'bot', 'text': _bf['text'], 'rows': _rows(_bf['full'])},
                               {'k': 'tap', 't': 'Xử lý tin cũ'},
                               {'k': 'msg', 'd': 'bot', 'text': _fl[0]['text'], 'rows': _rows(_fl[0]['full'])},
                               {'k': 'tap', 't': '1 ✅'},
                               {'k': 'msg', 'd': 'bot', 'text': _fl[1]['text'], 'rows': _rows(_fl[1]['full'])},
                               {'k': 'tap', 't': '2 ✅'},
                               {'k': 'msg', 'd': 'bot', 'text': _fl[2]['text'], 'rows': _rows(_fl[2]['full'])}],
              mini=[{'k': 'app', 'scr': 'b4-detail', 'tap': B4_TAPS['b4-detail'], 'ms': 3200},
                    {'k': 'app', 'scr': 'b4-sheet', 'tap': B4_TAPS['b4-sheet'], 'ms': 3200},
                    {'k': 'app', 'scr': 'b4-done'}])
# muc Can trung (chu du an 02/12): thay tin v5 ve tay bang bai chuyen tiep lai THAT qua bo dinh tuyen anh (v8/real_m3d.py:
# feat_intake.route_photo_intake, ma bam anh that) -> cau hoi trung that -> cham Cap nhat tat ca (dup_action_cb) -> "Da cap nhat can cu".
# Nut Mini app = duong [Chon truong…] (/v3/dupupdate) -> nut day Cap nhat 2 truong -> chi tiet can 10,8tr
M3D = json.loads((V8 / 'shots_m3d' / 'real.json').read_text(encoding='utf-8'))
assert D['m3']['steps'][0]['fwd'] == M3D['source'] and M3D['done']['text'].startswith('Đã cập nhật căn cũ'), M3D['done']
D['m3'] = dict(D['m3'], steps=[{'k': 'msg', 'd': 'me', 'text': M3D['post'], 'fwd': M3D['source'], 'photo': _img['fwd-coral.jpg']},
                               {'k': 'msg', 'd': 'bot', 'text': M3D['ask']['text'], 'rows': _rows(M3D['ask']['full'])},
                               {'k': 'tap', 't': '🔄 Cập nhật tất cả'},
                               {'k': 'msg', 'd': 'bot', 'text': M3D['done']['text'], 'rows': _rows(M3D['done']['full'])}],
              mini=[{'k': 'app', 'scr': 'm3d-pick', 'tap': REAL_TAPS['m3d-pick'], 'ms': 3600}, {'k': 'app', 'scr': 'm3d-done'}])
# muc Lien moi gioi (chu du an 02/12): thay chuoi v5 ve tay (Tran Minh Khoa, xb-*) bang luong THAT (v8/real_m5x.py): Yen dang tim cho
# Lukas Schneider -> hang doi bao Pham Thu Ha (co can 4PN 50tr) -> Ha de xuat trong app -> Yen nhan bao, xac nhan -> mo lien he
M5X = json.loads((V8 / 'shots_m5x' / 'real.json').read_text(encoding='utf-8'))
assert M5X['response']['text'].startswith('🎉 Có môi giới phản hồi') and M5X['lead']['chat'] == 900000103, M5X['lead']
HA = 'Mini app · MG Thu Hà'
# mo dau bang thao tac cua moi gioi (chu du an 02/12): /clients -> Chi tiet Lukas -> 🏠 Goi y tin -> 📣 Dang tim lien moi gioi
D['m5'] = dict(D['m5'], steps=[{'k': 'msg', 'd': 'me', 'text': '/clients'},
                               {'k': 'msg', 'd': 'bot', 'text': M5X['list']['text'], 'rows': _rows(M5X['list']['full'])},
                               {'k': 'tap', 't': M5X['list_tap']},
                               {'k': 'msg', 'd': 'bot', 'text': M5X['card']['text'], 'rows': _rows(M5X['card']['full'])},
                               {'k': 'tap', 't': M5X['card_tap']},
                               {'k': 'msg', 'd': 'bot', 'text': M5X['match']['text'], 'rows': _rows(M5X['match']['full'])},
                               {'k': 'tap', 't': M5X['match_tap']},
                               {'k': 'msg', 'd': 'bot', 'text': M5X['preview']['text'], 'rows': _rows(M5X['preview']['full'])},
                               {'k': 'tap', 't': '📣 Đăng tìm'},
                               {'k': 'msg', 'd': 'bot', 'text': M5X['posted']['text'], 'rows': _rows(M5X['posted']['full'])},
                               {'k': 'msg', 'd': 'bot', 'text': M5X['response']['text'], 'rows': _rows(M5X['response']['full'])},
                               {'k': 'tap', 't': '👀 Xem đề xuất'}],
              # Mini app = man NHAN de xuat cua ban (chu du an 02/12: chat la cua ban, bam Xem de xuat thi mo bang de xuat;
              # man MG Thu Ha gui de xuat bo khoi chuoi) -> chon -> mo lien he -> tin that bot gui MG Thu Ha
              mini=[{'k': 'app', 'scr': 'm5x-board', 'tap': REAL_TAPS['m5x-board'], 'ms': 3600},
                    {'k': 'app', 'scr': 'm5x-picked', 'tap': REAL_TAPS['m5x-picked'], 'ms': 3000},
                    {'k': 'app', 'scr': 'm5x-open', 'ms': 3600},
                    {'k': 'app', 'scr': 'm5x-ha', 'tab': 'Bot · MG Thu Hà'}])
# hai muc moi trong Nhung viec nho (chu du an 02/12): Quan ly can / Quan ly khach — menu that cua bot + danh sach that, Mini app:
# danh sach -> cham dong -> chi tiet (v8/real_mgmt.py)
MG = json.loads((V8 / 'shots_mgmt' / 'real.json').read_text(encoding='utf-8'))
# mo dau: moi gioi go /menu -> trang chinh cua bot (cmd_menu) -> cham Quan ly can / Quan ly khach (chu du an 02/12)
for _key, _htap, _menu, _tap, _list, _scr in (('mq', 'home_ltap', 'lmenu', 'lmenu_tap', 'llist', 'mg-listings'),
                                              ('mk', 'home_ctap', 'cmenu', 'cmenu_tap', 'clist', 'mg-clients')):
    D[_key] = dict(D['m3'], steps=[{'k': 'msg', 'd': 'me', 'text': '/menu'},
                                   {'k': 'msg', 'd': 'bot', 'text': MG['home']['text'], 'rows': _rows(MG['home']['full'])},
                                   {'k': 'tap', 't': MG[_htap]},
                                   {'k': 'msg', 'd': 'bot', 'text': MG[_menu]['text'], 'rows': _rows(MG[_menu]['full'])},
                                   {'k': 'tap', 't': MG[_tap]},
                                   {'k': 'msg', 'd': 'bot', 'text': MG[_list]['text'], 'rows': _rows(MG[_list]['full'])}],
                   mini=[{'k': 'app', 'scr': _scr, 'tap': REAL_TAPS[_scr], 'ms': 3600}, {'k': 'app', 'scr': _scr + '-detail'}])
assert D['m1c']['steps'][-1]['scr'] == 'share-a'
D['m1c']['steps'][-1] = {'k': 'app', 'scr': 'm3-share', 'tab': D['m1c']['steps'][-1]['tab']}
assert D['m1b']['steps'][0]['k'] == 'msg' and D['m1c']['steps'][-1]['k'] == 'app'
# man mini app cho nut Mini app o cac kich ban chi co chat: vua luu can -> chi tiet can; khop khach -> Can hop voi khach;
# (b4 Tin cu: chuoi man rieng gan o tren)
assert 'm1-detail' in SCR and not any(s['k'] == 'app' for s in D['m1a']['steps'])
D['m1a'] = dict(D['m1a'], mini={'k': 'app', 'scr': 'm1-detail'})
# buoc 2 trong mini app that: chi tiet can -> Gui khach -> Chon khach (cham Emma) -> Xem lai (cham Gui cho Emma Wilson) -> hop chon chat
# (pages-listings.js:821 App.go('/send/clients'), pages-matches.js:297 -> /send/review, pages-post3.js shareMessage).
# Thay man v5-match cu (Can hop voi khach: chieu nguoc lai, 3 dong Coral Bay trung nhau)
assert {'m2-detail', 'm2-clients', 'm2-review', 'm2-picker'} <= SCR and not any(s['k'] == 'app' for s in D['m1b']['steps'])
D['m1b'] = dict(D['m1b'], mini=[{'k': 'app', 'scr': 'm2-detail', 'tap': '.abar i:last-child', 'ms': 3200},
                                {'k': 'app', 'scr': 'm2-clients', 'tap': TAPS['m2-clients'], 'ms': 3800},
                                {'k': 'app', 'scr': 'm2-review', 'tap': TAPS['m2-review'], 'ms': 5000},
                                {'k': 'app', 'scr': 'm2-picker', 'tap': '.tgsend', 'ms': 3200},
                                {'k': 'app', 'scr': 'm2-sent'}])
ROWS = lambda s: (ast.literal_eval(s['rows']) if isinstance(s['rows'], str) else s['rows']) if s.get('rows') else []

# Hai muc moi (Khanh duyet 05/12): trang kho rieng /m/ (anh that tu nhanh claude/m-detail-0412, .coord/m-detail/shoot.py,
# bo du lieu demo) va goi @bot trong chat khac (chu + anh that tu real_inline.py; khung chat do Telegram ve nen dung lai)
for _k in ('mk-list', 'mk-detail', 'mk-saved', 'mk-sheet'):
    for _s in ('', '-toi'):
        _im = Image.open(V8 / 'shots_mk' / (_k + _s + '.jpg')).convert('RGB'); assert abs(_im.width / _im.height - 390 / 820) < .005, _im.size
        _b = io.BytesIO(); _im.save(_b, 'JPEG', quality=80, optimize=True)
        _img[_k + _s + '.jpg'] = 'data:image/jpeg;base64,' + base64.b64encode(_b.getvalue()).decode()
INL = json.loads((V8 / 'shots_inline' / 'real.json').read_text(encoding='utf-8'))
INL_AT = '@daisy_truenest_bot'   # ten chu du an chi dinh 05/12 (khong lay tu BOT_MG)
assert len(INL['cards']) == 3
for _c in INL['cards']:
    _img['inl-' + _c['thumb']] = 'data:image/jpeg;base64,' + base64.b64encode((V8 / 'shots_inline' / _c['thumb']).read_bytes()).decode()
_inl_top = ('<div class="inl"><div class="inl-hd"><span class="inl-av">E</span><div><b>Emma Wilson</b><small>last seen recently</small></div></div>'
            '<div class="inl-body"><div class="inl-in">Hi! Do you have a 2-bedroom flat in Son Tra?</div>')
_inl_bar = lambda t: '<div class="inl-bar">' + t + '</div></div>'
_inl_rows = ''.join('<div class="inl-r"><i data-t="%s"></i><div><b>%s</b><span>%s</span></div></div>'
                    % ('inl-' + c['thumb'], html.escape(c['title']), html.escape(c['desc'])) for c in INL['cards'])
INL_TYPE = (_inl_top + '</div><div class="inl-list">' + _inl_rows + '</div>'
            + _inl_bar('<b>' + INL_AT + '</b> ' + html.escape(INL['query'])))
_c0 = INL['cards'][0]
INL_SENT = (_inl_top + '<div class="inl-out"><small>via ' + INL_AT + '</small><p>' + html.escape(_c0['text']).replace('\n', '<br>')
            + '</p></div><div class="inl-btn">' + html.escape(_c0['button']) + '</div></div>' + _inl_bar('Message'))
for a, b in [
    ("bar.appendChild(tabs);\n", "bar.appendChild(tabs);\n    if (sc.only) { this.bC.innerHTML = '<span aria-hidden=\"true\">\u21bb </span>' + sc.only; this.bA.hidden = true; }\n"),
    ("this.show(RM ? sc.steps.length : 0);\n    if (RM) this.tab('chat');",
     "this.show(RM ? sc.steps.length : (sc.only ? 1 : 0));\n    if (RM) this.tab('chat');\n    if (sc.only) this.tab('app');"),
    ("this.bC.className = t === 'chat' ? 'on' : '';", "this.bC.className = t === 'chat' || this.sc.only ? 'on' : '';"),
    ("LSCR['v5-picker'] = function () {",
     "['mk-list', 'mk-detail', 'mk-saved', 'mk-sheet'].forEach(function (n) { LSCR[n] = function () { return shot2(n); }; });\n"
     "  function thumbs(s) { return s.replace(/<i data-t=\"([^\"]+)\"><\\/i>/g, function (m, n) { return '<' + 'img src=\"' + isrc(n.replace('.jpg', '')) + '\" alt=\"\">'; }); }\n"
     "  LSCR['inl-type'] = function () { return thumbs(" + json.dumps(INL_TYPE) + "); };\n"
     "  LSCR['inl-sent'] = function () { return " + json.dumps(INL_SENT) + "; };\n"
     "  LSCR['v5-picker'] = function () {"),
]:
    assert DEMO_JS.count(a) == 1, a
    DEMO_JS = DEMO_JS.replace(a, b)
D['mkho'] = dict(D['m3'], only='Trang khách mở', steps=[
    {'k': 'app', 'scr': 'mk-list', 'tab': 'Trang khách mở', 'hold': 3200, 'tap': [.03, .50, .94, .10]},
    {'k': 'app', 'scr': 'mk-detail', 'tab': 'Trang khách mở', 'hold': 3200, 'tap': [.75, .082, .21, .048]},
    {'k': 'app', 'scr': 'mk-saved', 'tab': 'Trang khách mở', 'hold': 2400, 'tap': [.03, .085, .23, .038]},
    {'k': 'app', 'scr': 'mk-sheet', 'tab': 'Trang khách mở'}])
D['inl'] = dict(D['m3'], only='Chat với khách', steps=[
    {'k': 'app', 'scr': 'inl-type', 'tab': 'Chat với khách', 'hold': 4200, 'tap': '.inl-r'},
    {'k': 'app', 'scr': 'inl-sent', 'tab': 'Chat với khách'}])

# shots_dash: man Dashboard that (v8/real_dash.py) cho muc Thong ke (chu du an 02/12)
IMG_DIRS = [LAND / 'assets', REPO / 'webapp' / 'static' / 'landing' / 'img', V8 / 'shots_dash']
_size = [0]


def uri(name, w=440, crop=None):
    f = next(d / name for d in IMG_DIRS if (d / name).exists())
    im = Image.open(f).convert('RGB')
    if crop: im = im.crop((0, 0, im.width, int(im.width * crop)))
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=80, optimize=True, progressive=True)
    _size[0] += b.tell()
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


# thanh trang thai dien thoai (gio, song, wifi, pin) dat tren anh o man dau: anh chup bat dau ngay mep tren app,
# khong co no thi noi dung sat mep va bi goc bo cat (chu du an 01/12). Mau = currentColor, nen = --b-bg (dai tren anh do ra dung mau nay)
SB = ('<div class="sb" aria-hidden="true"><b>9:41</b><span>'
      '<svg viewBox="0 0 18 12"><rect x="0" y="8" width="3" height="4" rx="1"/><rect x="5" y="5.5" width="3" height="6.5" rx="1"/>'
      '<rect x="10" y="3" width="3" height="9" rx="1"/><rect x="15" y="0" width="3" height="12" rx="1"/></svg>'
      '<svg viewBox="0 0 16 12"><path d="M8 2.2a9.6 9.6 0 0 1 6.6 2.6l1.4-1.5A11.7 11.7 0 0 0 8 .1 11.7 11.7 0 0 0 0 3.3l1.4 1.5A9.6 9.6 0 0 1 8 2.2Zm0 3.6a6 6 0 0 1 4.1 1.6l1.4-1.5A8 8 0 0 0 8 3.7a8 8 0 0 0-5.5 2.2l1.4 1.5A6 6 0 0 1 8 5.8Zm0 3.6c.6 0 1.2.2 1.6.6L8 11.8 6.4 10c.4-.4 1-.6 1.6-.6Z"/></svg>'
      '<svg viewBox="0 0 27 12"><rect x=".5" y=".5" width="23" height="11" rx="3" fill="none" stroke="currentColor" opacity=".4"/>'
      '<rect x="2" y="2" width="20" height="8" rx="1.8"/><path d="M25 4v4a2 2 0 0 0 0-4Z" opacity=".4"/></svg>'
      '</span></div>')


def shot(name, cls='', alt='', crop=1.55, sb=False):
    """anh chup app that, ban sang + ban toi (doi theo data-scheme)"""
    dark = name.replace('.jpg', '-toi.jpg')
    has_dark = any((d / dark).exists() for d in IMG_DIRS)
    a = html.escape(alt)
    # khong dung loading="lazy": anh la data URI da nam san trong trang (lazy khong tiet kiem gi),
    # va trong iframe (khung xem Artifact) anh lazy cao 0 nam duoi mep nen khong bao gio tai -> man dau trong
    out = SB if sb else ''
    out += '<img class="li" src="%s" alt="%s">' % (uri(name, crop=crop), a)
    out += '<img class="dk" src="%s" alt="%s">' % (uri(dark if has_dark else name, crop=crop), a)
    return '<figure class="shot %s">%s</figure>' % (cls, out)


def esc(t):
    t = html.escape(t, quote=False)
    return re.sub(r'&lt;(/?)(b|i|code)&gt;', r'<\1\2>', t)


def linkify(t):
    return re.sub(r'(https://truenest\.vn/s/\w+)', r'<span class="pg-lk">\1</span>', t)


def bubble(text, rows=(), tap=None, cls=''):
    kb = ''.join('<div class="kr">%s</div>' % ''.join('<span class="kb%s">%s</span>' % (' tap' if b == tap else '', esc(b)) for b in r) for r in rows)
    return '<div class="bb %s"><div class="pg-bt">%s</div>%s</div>' % (cls, linkify(esc(text)).replace('\n', '<br>'), '<div class="kbd">%s</div>' % kb if kb else '')


def L(vi, en, tag='span', attrs=''):
    return '<%s data-l="vi"%s>%s</%s><%s data-l="en"%s>%s</%s>' % (tag, attrs, vi, tag, tag, attrs, en, tag)


def dm(key):  # dien thoai chay kich ban chat that (demo.js cua v5), phat khi cuon toi
    assert key in D, key
    return '<div class="dm" data-demo="%s"></div>' % key


def step(n, acc, title, text, vis, wide=False):
    return ('<li class="step%s" style="--a:var(--acc-%s)"><div class="pg-txt"><span class="no">%d</span><h3>%s</h3>%s</div>'
            '<div class="vis">%s</div></li>') % (' wide' if wide else '', acc, n, title, text, vis)


STEPS = ''.join([
    step(1, 'orange', L('Thu thập và chuẩn hóa nguồn nhà', 'Forward a post, Daisy builds the listing'),
         L('Tạo tin mới hoặc chuyển tiếp tin đăng từ Telegram, WhatsApp, Zalo. Daisy tự động trích xuất thông tin và tạo bản nháp trong danh sách riêng để bạn rà soát. Khi được thêm vào nhóm Telegram, Daisy tiếp nhận tin đăng và nhắn riêng cho người đăng để xác nhận, giữ nguyên sự tập trung cho nhóm chung.',
           'From Zalo, Facebook or a group chat. Daisy reads the price, size, deposit and contact and saves a draft; you check it and confirm. If anything is missing, Daisy asks.', 'p'),
         dm('m1a')),
    step(2, 'blue', L('Đối chiếu khách hàng và nguồn nhà', 'Daisy finds matching clients'),
         L('Daisy ghi nhận nhu cầu của từng khách và đề xuất ngay các căn phù hợp khi bạn thêm khách mới. Ngược lại, khi có nguồn nhà mới, hệ thống tự động rà soát danh sách khách đang tìm để không bỏ lỡ cơ hội kết nối (thông báo tự động thuộc gói Premium).',
           'As soon as the home is saved, Daisy checks it against your clients, says what matches, and drafts a message in the client\'s language (automatic alerts are part of Premium).', 'p'),
         dm('m1b')),
    step(3, 'teal', L('Chia sẻ thông tin nhà chuyên nghiệp', 'Send the home page to the client'),
         L('Khởi tạo trang giới thiệu căn rõ ràng với đầy đủ hình ảnh, giá thuê và thông tin liên hệ của bạn. Bạn cũng có thể gọi Daisy ngay trong cuộc trò chuyện được hỗ trợ để gửi nhanh các lựa chọn phù hợp mà không cần chuyển đổi ứng dụng.',
           'Copy the message to Zalo or WhatsApp. The client opens a home page with photos, price and your contact.', 'p'),
         dm('m1c')),
    step(4, 'purple', L('Điều phối và xác nhận lịch xem', 'The client books, you confirm a time'),
         L('Quản lý và xác nhận lịch hẹn trực tiếp trong mini app. Daisy tiếp nhận yêu cầu, đề xuất khung giờ phù hợp và tự động nhắc lịch cho các bên, giảm thiểu tối đa việc trao đổi qua lại.',
           'The client books right on the home page, picking a day and part of the day. Daisy tells you with the hours in that slot; one tap confirms.', 'p'),
         dm('v1')),
    step(5, 'green', L('Theo dõi kết quả và phản hồi sau buổi xem', 'Reminders and deal logging'),
         L('Daisy nhắc lịch trước giờ hẹn, đồng thời hỗ trợ ghi nhận kết quả và phản hồi của khách ngay sau khi xem nhà. Toàn bộ thông tin được cập nhật giúp bạn theo sát tình trạng và chốt giao dịch hiệu quả hơn.',
           '30 minutes before the viewing Daisy reminds you with name, number and home. Afterwards it asks you how the client felt; one tap logs it. When the client signs, tap Ghi deal on the viewing and type your commission.', 'p'),
         dm('v2')),
])

# viec nho: viec nao co kich ban chat that thi la nut chon + dien thoai phat demo; viec khong co kich ban chi la dong chu
TABS = [
    ('m3', 'blue', 'Phát hiện và cập nhật tin trùng', 'Nhận diện các căn đã có trong danh sách, làm rõ thay đổi về giá thuê, hình ảnh, tiện ích hoặc điểm nổi bật để bạn cập nhật nhanh mà không cần nhập lại từ đầu. TrueNest cũng nhắc bạn xác nhận lại và tạm ẩn khỏi kho những căn có dấu hiệu đã cho thuê.',
     'Duplicate detection', 'Forward a home you already have: Daisy shows what changed; update it or keep both. TrueNest also reminds you to reconfirm and temporarily hides homes from the pool when there are signs they have been rented.'),
    ('b4', 'green', 'Nhắc xác thực tin cũ', 'Daisy nhắc bạn kiểm tra những căn đã lâu chưa cập nhật. Các tin quá hạn xác nhận sẽ tạm loại khỏi danh sách gợi ý mặc định cho khách.',
     'Listing refresh reminders', 'After 14 days Daisy asks you to confirm the home is still available. After 60 days unconfirmed, it is no longer suggested when you send to clients.'),
    ('mq', 'orange', 'Quản lý danh mục nhà cho thuê', 'Quản lý tập trung toàn bộ nguồn nhà tại một nơi; lọc nhanh theo tình trạng còn trống hay đã thuê và xem ngay danh sách khách có nhu cầu tương ứng.',
     'Listings', 'All your homes in one list: filter by available or soon; tap one for price, contact and matching clients.'),
    ('mkho', 'red', 'Trang Môi giới cá nhân mang tên bạn', 'Gửi một đường dẫn để khách xem các căn bạn chọn hiển thị, lọc theo nhu cầu, lưu căn thích, so sánh và đặt lịch xem. Tính năng gói Premium.',
     'Your own personal agent page', 'One link to the homes you choose to show: clients filter, save, compare and book a viewing. A Premium feature.'),
    ('mk', 'teal', 'Quản lý hồ sơ khách thuê', 'Quản lý chi tiết nhu cầu, ngân sách, lịch sử xem nhà và danh mục căn đã gửi cho từng khách hàng.',
     'Clients', 'Every client with needs, viewings and status; tap one for budget and the homes you sent.'),
    ('inl', 'orange', 'Gửi căn ngay trong cuộc trò chuyện', 'Trong chat Telegram với khách, gõ tên @ của Daisy kèm vài chữ như «2pn son tra», chọn một căn của bạn và tin kèm đường dẫn được gửi ngay tại đó. Thêm «en», «ko», «zh» hoặc «ru» để gửi bằng ngôn ngữ khác.',
     'Send a home from inside a chat', 'In a Telegram chat with a client, type Daisy\'s @name and a few words such as “2pn son tra”, pick one of your homes and it is sent right there with its page link. Add en, ko, zh or ru for another language.'),
    ('m5', 'purple', 'Kết nối mạng lưới môi giới', 'Chia sẻ nhu cầu tìm nhà với các môi giới khác mà vẫn bảo mật tuyệt đối thông tin liên hệ của khách. Xem xét và lựa chọn các đề xuất phù hợp ngay trên ứng dụng.',
     'Agent network', 'Post a need without revealing the client; agents with a match propose, you pick in the app. A Premium feature.'),
]
LINES = [
    ('orange', 'Đánh giá chất lượng tin đăng', 'Kiểm tra điểm chất lượng dữ liệu tin đăng và nhận gợi ý các trường thông tin cần bổ sung trước khi chia sẻ.', 'Listing score', 'A 0–100 score and what is missing, per home.'),
    ('teal', 'Khởi tạo nội dung đa ngôn ngữ', 'Tự động soạn thông tin giới thiệu nhà bằng tiếng Việt và tiếng Anh; gói Premium hỗ trợ thêm tiếng Trung, tiếng Hàn và tiếng Nga.', 'Multilingual posts', 'Vietnamese and English posts to copy and share; Premium adds Chinese, Korean and Russian.'),
    ('red', 'Daisy trong nhóm chat Telegram', 'Tin đăng trong nhóm Telegram được phân loại và lưu vào danh sách riêng của chính người đăng. Daisy nhắn riêng để xác nhận thông tin, không làm gián đoạn cuộc trò chuyện chung.', 'Daisy in group chats', 'Posts in a Telegram group go into the poster\'s own homes; Daisy replies privately, never in the group.'),
]
MGROUP = {'m3': ('Quản lý nguồn nhà cho thuê', 'Your homes'), 'mk': ('Kết nối và chăm sóc khách hàng', 'Clients and other agents')}
MTABS = ''.join(('<p class="mgh">%s</p>' % L(*MGROUP[k]) if k in MGROUP else '') + '<button class="mtab" type="button" role="tab" aria-selected="%s" data-k="%s" style="--a:var(--acc-%s)">%s%s</button>'
                % ('true' if n == 0 else 'false', dm(k) and k, a, L(t, te, 'b'), L(x, xe, 'span', ' class="md"')) for n, (k, a, t, x, te, xe) in enumerate(TABS))
assert [k for k, *_r in TABS] == ['m3', 'b4', 'mq', 'mkho', 'mk', 'inl', 'm5'], [k for k, *_r in TABS]
MDEMO = ''.join('<div class="dm%s" data-demo="%s"></div>' % ('' if n == 0 else ' off', k) for n, (k, *_r) in enumerate(TABS))
MLINES = ''.join('<li style="--a:var(--acc-%s)"><h3>%s</h3>%s</li>' % (a, L(t, te), L(x, xe, 'p')) for a, t, x, te, xe in LINES)

lang = ST('e14', 0)
BOT_MG = 'https://t.me/truenest_assistant_stagingbot'; BOT_KH = 'https://t.me/truenest_sale_stagingbot'
KH_PAGE = 'TrueNest-nguoi-thue-v8.html'  # trang rieng cho khach thue (chu du an 02/12), dung canh trang nay

# man Dashboard trong cung khung dien thoai cua demo (chu du an 03/12: "sao man So lieu khong nam trong mock dien thoai"):
# .dm[data-tab=app] > .dm-phone > thanh gio/pin .dm-sb + .dm-app > .scr > anh sang/toi .shot2 (giong man m2/m4s trong demo).
# Khong co data-demo nen JS demo khong dung vao; anh 540x1135 = khung dau 390x820 cua real_dash.py, khong can cuon.
DASH_SB = ('<div class="dm-sb"><b>9:41</b><span><svg viewBox="0 0 17 12" fill="currentColor"><rect x="0" y="8" width="3" height="4" rx=".8"/>'
           '<rect x="4.7" y="5.5" width="3" height="6.5" rx=".8"/><rect x="9.4" y="3" width="3" height="9" rx=".8"/><rect x="14" y="0" width="3" height="12" rx=".8"/></svg>'
           '<svg viewBox="0 0 16 12" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M1.2 4.3a9.6 9.6 0 0 1 13.6 0M3.6 6.9a6.2 6.2 0 0 1 8.8 0M6 9.4a2.8 2.8 0 0 1 4 0"/></svg>'
           '<svg viewBox="0 0 27 12" fill="currentColor"><rect x=".5" y=".5" width="22" height="11" rx="3.3" fill="none" stroke="currentColor" opacity=".4"/>'
           '<rect x="2" y="2" width="19" height="8" rx="2"/><path d="M24.2 4v4c.9-.3 1.6-1.1 1.6-2s-.7-1.7-1.6-2z" opacity=".45"/></svg></span></div>')
DASH_PHONE = ('<div class="dm dash-ph" data-tab="app"><div class="dm-phone">' + DASH_SB + '<div class="dm-app"><div class="scr">'
              '<img class="shot2 li" src="%s" alt="Dashboard"><img class="shot2 dk" src="%s" alt="Dashboard"></div></div></div></div>'
              % (uri('dash.jpg', w=480), uri('dash-toi.jpg', w=480)))

FAN = ('<div class="fan" aria-hidden="true">'
       # nguyen man (600x1298, ti le 2,16); cat 1,55 lam mat 28% day man nen trong cut (chu du an 01/12)
       + shot('ct-c.jpg', 'f1', crop=None, sb=True) + shot('app-b1e.jpg', 'f2', crop=None, sb=True)
       + shot('kh-de-xuat.jpg', 'f3', crop=None, sb=True) + '</div>')

BODY = (
    '<header class="pg-hd"><a class="brand" href="#top">' + BW.MARK + 'TrueNest</a><div class="ctl">'
    '<button class="pg-tg" id="langBtn" type="button" aria-label="Language / Ngôn ngữ"><span data-l="vi">English</span><span data-l="en">Tiếng Việt</span></button>'
    ''
    '<a class="pg-go" href="%s">%s</a></div></header>' % (BOT_MG, L('Chat với Daisy', 'Chat with Daisy'))
    + '<main id="top">'
    '<section class="pg-hero"><div class="pg-w hw"><div class="pg-ht">'
    + L('Bạn tập trung <span class="pg-nw">chốt khách.</span><br>Vận hành <span class="pg-nw">để Daisy lo.</span>',
        '<span class="pg-nw">You close the deals.</span><br>Daisy does <span class="pg-nw">the rest.</span>', 'h1', ' class="h1-mg"')
    + L('Daisy là trợ lý AI trên Telegram dành riêng cho môi giới cho thuê tại Đà Nẵng. Chuẩn hóa nguồn nhà, đối chiếu nhu cầu khách thuê, giao tiếp đa ngôn ngữ, điều phối lịch xem và theo dõi giao dịch — tất cả trong một khung chat.',
        'An AI assistant on Telegram for rental agents in Da Nang: add homes from your posts, find matching clients, send home pages in each client\'s language, get viewing reminders and log deals.', 'p', ' class="lede"')
    # app moi gioi v3 chi co tieng Viet: ban en giu anh man tieng Viet that va noi ro (chu du an 03/12: "english is coming soon")
    + '<p class="lede" data-l="en"><b>English is coming soon.</b> The agent app is in Vietnamese for now, so the screens on this page show the Vietnamese app.</p>'
    + '<div class="acts"><a class="cta" href="%s">%s</a><a class="cta2" href="#kh">%s</a></div>' % (
        BOT_MG, L('Chat với Daisy trên Telegram', 'Chat with Daisy'), L('Tôi đang tìm nhà thuê', 'I\'m looking for a rental'))
    + '</div>' + FAN + '</div></section>'

    + EXTRA.CORE
    + '<section class="path" id="mg-path"><div class="pg-w">'
    + L('Chuẩn hóa nguồn nhà, quản lý khách thuê và theo dõi giao dịch — tinh gọn và chính xác hơn cùng Daisy.', 'One home, from post to signed lease.', 'h2')
    + L('Quy trình Daisy hỗ trợ bạn trong từng tác vụ hằng ngày.', 'The five steps below are Daisy\'s real messages and screens, in order.', 'p', ' class="pg-sub"')
    + '<ol>' + STEPS + '</ol></div></section>'

    '<section class="more" id="mg-more"><div class="pg-w mw"><div class="mt">'
    + L('Hệ thống công cụ giúp vận hành công việc bài bản.', 'Daisy also helps with these.', 'h2')
    + '<div class="mtabs" role="tablist">' + MTABS + '</div></div>'
    + '<div class="vis mvis" style="--a:var(--acc-%s)">%s</div>' % (TABS[0][1], MDEMO)
    + '<ul class="mlines">' + MLINES + '</ul></div></section>'

    # Thong ke (chu du an 02/12): man Dashboard that /v3/dashboard, chu lay dung cac khoi tren man (real_dash.py)
    '<section class="stats"><div class="pg-w stw"><div class="stt">'
    + L('Toàn cảnh vận hành, trực quan trên một màn hình.', 'Your activity at a glance, on one screen.', 'h2')
    + L('Theo dõi nguồn nhà, khách hàng, lịch xem và hiệu suất giao dịch trên Dashboard của Daisy. Xem nhanh dữ liệu trong ngày hoặc tổng hợp theo chu kỳ 7 và 30 ngày.',
        'Open Dashboard from Daisy\'s home screen. View today, the last 7 days or 30 days.', 'p', ' class="pg-sub"')
    + '<ul class="mlines">' + ''.join('<li style="--a:var(--acc-%s)"><h3>%s</h3>%s</li>' % (a, L(t, te), L(x, xe, 'p')) for a, t, x, te, xe in (
        ('orange', 'Tổng quan hiệu suất', 'Nắm bắt số lượng căn đang mở cho thuê, khách đang tìm nhà, lịch xem và hoa hồng đã chốt kèm biểu đồ xu hướng theo thời gian.',
         'Activity overview', 'Live homes, clients needing a home, viewings, commission earned; each with its change and a trend line.'),
        ('green', 'Tình trạng căn cho thuê', 'Theo dõi tỷ lệ căn còn trống, đang giao dịch và đã cho thuê.',
         'Listing status', 'How many homes are available, closing or rented, in one ring.'),
        ('purple', 'Lịch xem nhà', 'Danh sách lịch hẹn trong ngày và số lượng lịch xem từng ngày trong 7 ngày tới.',
         'Viewings', 'Today\'s viewings and how many are booked each day for the next 7 days.'))) + '</ul>'
    + L('Giao diện thực tế của ứng dụng sử dụng dữ liệu minh họa.', 'Actual app screen with sample data.', 'p', ' class="note"')
    + '</div><div class="vis">' + DASH_PHONE + '</div></div></section>'

    # Ember (chu du an 02/12): sap ra mat, giai doan nay chi moi moi gioi; luong khach thue o trang rieng
    '<section class="ember" id="kh"><div class="pg-w ew"><div class="et">'
    + L('Sắp ra mắt', 'Coming soon', 'span', ' class="soon"')
    + L('Hai trợ lý. Một hệ thống kết nối.', "Ember, the renters' assistant.", 'h2')
    + L('Daisy hỗ trợ môi giới quản lý nguồn nhà và khách thuê. Ember được phát triển để người đi thuê mô tả nhu cầu, nhận đề xuất phù hợp và chủ động đặt lịch xem. Khi Ember ra mắt, hai trợ lý sẽ đồng bộ trực tiếp nhu cầu giữa hai phía.',
        'Ember is the renters\' assistant. Once it opens, a renter says what they need once, in their own language, and the request goes straight to agents with a matching home.', 'p')
    + L('Hiện tại, TrueNest chỉ mở cho môi giới được mời tham gia; Ember chưa mở cho người đi thuê.',
        'For now TrueNest is for invited agents only; Ember is not yet open to renters.', 'p', ' class="soonp"')
    + '<a class="cta inv" href="%s">%s</a></div>' % (KH_PAGE, L('Tìm hiểu cách Ember hoạt động', 'See what Ember does for renters'))
    + '<div class="evis"><div class="dm" data-demo="e12" data-l="vi"></div><div class="dm" data-demo="e12e" data-l="en"></div></div>'
    + '</div></section>'

    + EXTRA.MG_BLOCKS % {'bot': BOT_MG} +
    EXTRA.footer(BOT_MG, KH_PAGE, '#mg-path', '#mg-more', '#mg-plans')
    + '</main>'
)

HEAD_JS = ("(function(){var d=document.documentElement,q=new URLSearchParams(location.search);"
           "var m=matchMedia('(prefers-color-scheme: dark)'),s=q.get('scheme');function f(){d.setAttribute('data-scheme',s||(m.matches?'dark':'light'));}f();if(!s){if(m.addEventListener)m.addEventListener('change',f);else if(m.addListener)m.addListener(f);}"
           "d.setAttribute('data-lang',q.get('lang')==='en'?'en':'vi');})();")
BODY = EXTRA.botify(BODY)  # icon robot truoc moi chu Daisy/Ember (Khanh 04/12)
out_html = ('<!doctype html><html lang="vi" data-palette="cl"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<title>TrueNest · Daisy cho môi giới cho thuê</title>' + BW.FAVICON_HEAD + '<script>' + HEAD_JS + '</script>'
            '<style>' + TOKENS + '\n' + FONTS + '\n' + DEMO_CSS + '\n' + css + '</style></head><body>' + BODY
            + '<script>' + TN_IMG_JS + '</script>'
            + '<script>' + TN_JOURNEY_JS + '</script>'
            + '<script>window.TN_DEMOS=' + json.dumps(D, ensure_ascii=False) + ';</script>'
            + '<script>' + DEMO_JS + '</script>'
            + '<script>' + js + '</script></body></html>')
# moi gia can Coral Bay o cac buoc con lai (danh sach, so sanh, lich xem, bai dang, hoa hong = 1 thang) -> 11,5tr cho khop buoc 1
# (chu du an 01/12: "sua di"). Anh base64 khong co '.'/',' nen khong trung; duong ve icon wifi "8.500a15" khong khop mau
_PR = [(r'12([.,])5(tr|M)\b', r'11\g<1>5\g<2>'), (r'12(\.500\.000|,500,000)', r'11\g<1>')]
for _p, _r in _PR:
    out_html, _n = re.subn(_p, _r, out_html); print('gia', _p, _n)
assert not re.search(r'12[.,]5(tr|M)\b|12[.,]500[.,]000', out_html)
out = V8 / 'TrueNest-gioi-thieu-v8.html'
out.write_text(out_html, encoding='utf-8')
print(out, round(out.stat().st_size / 1e6, 2), 'MB; anh', round(_size[0] / 1e3), 'KB')
