# Dung 6 mau tinh RFREE (HTML) tu bang cau chu; chup bang Chrome headless 390x844 (xem README.md)
import pathlib
D = pathlib.Path(__file__).parent
T = {
 "en": dict(lang="en", more="More detail", furn="Furnishing", f1="Fully furnished", f2="Basic", f3="Unfurnished is fine",
   wants="Also important to you", wsub="When a home fits, its agent is asked whether it meets these. Tap to add or remove.",
   w=["Close to the beach","Quiet","No construction nearby","No damp or mold","Shops & cafés nearby","Private kitchen","Workspace","Car parking","Private bathroom"],
   lab="Anything else?", ph="e.g. a balcony for my plants, a landlord who allows a small dog, a sunny bedroom",
   note="We pick out what matters and ask the agents of matching homes. They never see your exact words.",
   bad="Write me a poem about the sea", ref="We can only use requests about the home you want. Please describe the home.", cnt2="32/500", add="+ Add another request", save="Save changes", cnt="0/500"),
 "vi": dict(lang="vi", more="Thông tin thêm", furn="Nội thất", f1="Đủ nội thất", f2="Cơ bản", f3="Không cần",
   wants="Mong muốn thêm", wsub="Khi có căn hợp, môi giới sẽ được hỏi căn có đáp ứng không. Chạm để thêm hoặc bỏ.",
   w=["Gần biển","Yên tĩnh","Không gần công trình","Không ẩm mốc","Gần chợ, siêu thị, cà phê","Bếp riêng","Chỗ làm việc","Chỗ để ô tô","Phòng tắm riêng"],
   lab="Yêu cầu khác", ph="Ví dụ: có ban công để cây, chủ nhà cho nuôi chó nhỏ, phòng ngủ nhiều nắng",
   note="Hệ thống chọn ra ý chính và hỏi môi giới của các căn hợp. Môi giới không thấy nguyên văn bạn viết.",
   bad="Viết cho mình bài thơ về biển", ref="Mình chỉ dùng được yêu cầu về căn nhà bạn muốn. Bạn mô tả giúp mình căn nhà nhé.", cnt2="30/500", add="+ Thêm yêu cầu khác", save="Lưu thay đổi", cnt="0/500"),
}
CSS = """
*{box-sizing:border-box}body{margin:0;background:var(--b-bg);color:var(--b-ink);font:400 15px/1.45 'Be Vietnam Pro',system-ui,sans-serif;width:390px;height:844px;overflow:hidden;position:relative}
.pg{padding:0 16px 120px}.hd{height:44px;display:flex;align-items:center;color:var(--b-ink-2);font-size:13px}
.card{background:var(--b-surface);border:1px solid var(--b-line);border-radius:14px;padding:14px;margin-bottom:12px}
.lb{font-weight:600;font-size:14px;margin:0 0 4px}.sub{color:var(--b-ink-3);font-size:13px;margin:0 0 8px}
.chips{display:flex;flex-wrap:wrap;gap:8px}.c{border:1px solid var(--b-line);background:var(--b-surface-2);color:var(--b-ink);border-radius:999px;padding:7px 12px;font-size:14px}
.c.on{background:var(--b-primary);color:var(--b-on-primary);border-color:var(--b-primary)}
.ta{width:100%;min-height:92px;border:1px solid var(--b-line);background:var(--b-bg);color:var(--b-ink-3);border-radius:12px;padding:10px 12px}
.ta.foc{border-color:var(--b-primary);box-shadow:0 0 0 2px var(--b-primary)}
.row{display:flex;justify-content:space-between;color:var(--b-ink-3);font-size:12px;margin-top:6px}
.note{color:var(--b-ink-3);font-size:13px;margin:8px 0 0}
.add{color:var(--b-link);font-weight:600;font-size:15px;padding:10px 0;display:block}
.bar{position:absolute;left:0;right:0;bottom:0;padding:12px 16px 24px;background:var(--b-bar);border-top:1px solid var(--b-line)}
.btn{background:var(--b-primary);color:var(--b-on-primary);border-radius:12px;text-align:center;padding:13px;font-weight:600}
"""
def chips(items, on=()):
    return '<div class="chips">'+''.join('<span class="c%s">%s</span>'%(' on' if i in on else '',x) for i,x in enumerate(items))+'</div>'
def page(lang, variant):
    t = T[lang]
    if variant == 'A':
        field = '<div class="card"><p class="lb">%s</p><div class="ta">%s</div><div class="row"><span></span><span>%s</span></div><p class="note">%s</p></div>' % (t['lab'], t['ph'], t['cnt'], t['note'])
    elif variant == 'R':
        field = '<div class="card"><p class="lb">%s</p><div class="ta" style="color:var(--b-ink);border-color:var(--b-urgent)">%s</div><div class="row"><span style="color:var(--b-urgent)">%s</span><span>%s</span></div><p class="note">%s</p></div>' % (t['lab'], t['bad'], t['ref'], t['cnt2'], t['note'])
    elif variant == 'B1':
        field = '<span class="add">%s</span>' % t['add']
    else:
        field = '<div class="card"><p class="lb">%s</p><div class="ta foc"><span style="border-left:2px solid var(--b-primary)"></span></div><div class="row"><span></span><span>%s</span></div><p class="note">%s</p></div>' % (t['lab'], t['cnt'], t['note'])
    bar = '' if variant == 'B2' else '<div class="bar"><div class="btn">%s</div></div>' % t['save']
    return ('<!doctype html><html lang="%s" data-palette="cl" data-scheme="dark"><head><meta charset="utf-8"><link rel="stylesheet" href="../mock-renter-2026-11-08/_base/fonts.css"><link rel="stylesheet" href="../../webapp/static/v3/tokens.css"><style>%s</style></head><body><div class="pg"><div class="hd">&#8249; &nbsp;%s</div>'
      '<div class="card"><p class="lb">%s</p>%s</div><div class="card"><p class="lb">%s</p><p class="sub">%s</p>%s</div>%s</div>%s</body></html>') % (
      t['lang'], CSS, t['more'], t['furn'], chips([t['f1'],t['f2'],t['f3']],(0,)), t['wants'], t['wsub'], chips(t['w'],(1,7)), field, bar)
files = [("01-A-en","en","A"),("02-A-vi","vi","A"),("03-B-en-dong","en","B1"),("04-B-en-mo","en","B2"),("05-B-vi-dong","vi","B1"),("06-B-vi-mo","vi","B2"),("07-A-en-tuchoi","en","R"),("08-A-vi-tuchoi","vi","R")]
for n,l,v in files:
    (D/(n+".html")).write_text(page(l,v), encoding="utf-8")
print(len(files))
