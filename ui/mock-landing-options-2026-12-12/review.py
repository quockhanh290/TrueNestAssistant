"""Trang review mẫu H (Khanh 14/12: «tạo 1 trang html gồm toàn bộ màn để mình review, cùng với câu chữ của bot»).
Đọc thẳng dữ liệu của build_dg.py (mọi chuỗi bấm thử: tin bot + nút + màn app + vùng chạm + chú thích), không chép tay.
Chạy: python3 review.py            -> review/index.html (ảnh dẫn tương đối ../shared/img/)
      python3 review.py --mot-tep OUT.html  -> một tệp, ảnh nhúng base64 (để gửi điện thoại / đăng artifact)"""
import base64
import html
import re
import sys
from pathlib import Path

import build_dg as B

ROOT = Path(__file__).resolve().parent
E = html.escape
# ảnh chụp lại trong lượt rà 14/12 theo code mới (README «14/12 (25)»)
NEW = {"app/h2-deal.webp", "app/h2-done.webp", "app/h4-mk1.webp", "app/h4-mk2.webp", "app/h4-xb.webp", "app/h4-lr.webp",
       "app/h4-roff.webp", "app/h4-rcmp.webp", "app/h4-rhome.webp", "app/h4-rbook.webp", "app/h4-rwho.webp", "app/h4-rhist.webp"}
NEW |= {"r-offers.webp", "r-compare.webp", "r-home.webp", "r-sched.webp", "r-booked.webp", "r-debrief.webp", "r-me.webp",
        "r-request.webp", "r-kept.webp"}   # màn Ember của landing, chụp lại bằng ui/mock-landing-2026-11-29/v8/real_kh.py
HEADS = {"D": "Daisy · Trợ lý ảo TrueNest", "E": "Ember · Trợ lý thuê nhà TrueNest", "Ee": "Ember · TrueNest Rental Assistant"}


def src(img):
    return "../shared/img/" + img


def msg_html(m, hot):
    side, text = m[0], m[1]
    if side == "day":
        return '<div class="day">%s</div>' % E(text)
    t = m[3] if len(m) > 3 and m[3] else ""
    if side == "me":
        fw = ('<div class="fw">Chuyển tiếp từ <b>%s</b> · kèm 7 ảnh</div>' % E(m[2].replace("Chuyển tiếp từ ", ""))) if len(m) > 2 and m[2] else ""
        return '<div class="msg me">%s<div>%s</div><i>%s</i></div>' % (fw, E(text).replace("\n", "<br>"), t)
    body = text.replace("\n", "<br>")          # tin bot: chữ HTML của bot (<b>, <i>, <code>) giữ nguyên như Telegram
    rows = m[2] if len(m) > 2 else None
    kb = ""
    if rows:
        kb = '<div class="kb">' + "".join('<div class="kr">' + "".join(
            '<span class="%s">%s</span>' % ("hot" if b == hot else "", E(b)) for b in r) + "</div>" for r in rows) + "</div>"
    if hot and hot not in ("*",) and hot in text:
        body = body.replace(hot, '<mark>%s</mark>' % hot, 1)
    return '<div class="msg bot"><div>%s</div><i>%s</i></div>%s' % (body, t, kb)


def chain_html(title, steps, head0, sub=""):
    seen, out = {}, []
    for i, st in enumerate(steps):
        scr, hot, who, cap = st[:4]
        hd = st[4] if len(st) > 4 else head0
        lab = '<div class="cap"><b>%d</b><span class="who %s">%s</span>%s</div>' % (
            i + 1, who, "Môi giới" if who == "mg" else "Người thuê", E(cap))
        if isinstance(scr, list):
            sn = seen.setdefault(hd, set())
            new = [m for m in scr if (m[0], m[1]) not in sn]
            sn |= {(m[0], m[1]) for m in scr}
            act = ("Chạm cả tin để sang bước sau" if hot == "*" else ("Chạm «%s»" % hot) if hot else "Bước cuối")
            body = "".join(msg_html(m, hot) for m in new) or '<div class="day">(không có tin mới)</div>'
            out.append('<div class="step chat">%s<div class="tg"><div class="th">%s</div>%s</div><div class="act">%s</div></div>'
                       % (lab, E(HEADS.get(hd, hd)), body, E(act)))
        else:
            img, rect = scr
            nb = '<span class="new">Chụp lại 14/12</span>' if img in NEW else ""
            box = ""
            if rect:
                x, y, w, h = rect
                box = '<span class="hotbox" style="left:%.2f%%;top:%.2f%%;width:%.2f%%;height:%.2f%%"></span>' % (x * 100, y * 100, w * 100, h * 100)
            out.append('<div class="step app">%s<div class="shot"><img src="%s" alt="" loading="lazy">%s</div><div class="act">%s %s</div></div>'
                       % (lab, src(img), box, E(img.split("/")[-1]), nb))
    return '<section class="chain"><h3>%s</h3>%s<div class="steps">%s</div></section>' % (E(title), ('<p class="sub">%s</p>' % E(sub)) if sub else "", "".join(out))


def page():
    used = set()

    def walk(steps):
        for st in steps:
            if not isinstance(st[0], list):
                used.add(st[0][0])
        return steps

    mg = [chain_html("Bấm thử phần 1: chuyển tin Zalo → lưu căn → gửi khách → khách đặt lịch", walk(B.TRY), "D"),
          chain_html("Bấm thử phần 2: nhắc lịch → phản hồi → ghi giao dịch", walk(B.TRY_MG2), "D")]
    for gname, ids in B.H_GROUPS:
        for fid in ids:
            f = B.g_find(fid)
            if fid in B.CHAINS:
                mg.append(chain_html("Tính năng · %s · %s" % (gname, f["k"]), walk(B.CHAINS[fid]), "D", f.get("p", "")))
    kh = [chain_html("Bấm thử phần 1: nhận đề xuất → so sánh → chọn giờ → lịch xem", walk(B.R_TRY), "E"),
          chain_html("Bấm thử phần 2: nhắc lịch → sau buổi xem → chấm sao → đã thuê", walk(B.TRY_KH2), "E")]
    for f in B.KH:
        if f["id"] in B.CHAINS:
            kh.append(chain_html("Tính năng · %s" % f["k"], walk(B.CHAINS[f["id"]]), "E", f.get("p", "")))
    # ảnh khác có trên trang H (tường ảnh đầu trang, thẻ tính năng không có chuỗi...)
    hc = (ROOT / "h-chot" / "index.html").read_text(encoding="utf-8")
    rest = sorted({p for p in re.findall(r'\.\./shared/img/([\w/.-]+\.webp)', hc)} - used
                  - {p for p in re.findall(r'\.\./shared/img/([\w/.-]+\.webp)', hc) if p.startswith(("app/sh-", "bot/"))})
    gal = "".join('<figure><img src="%s" alt="" loading="lazy"><figcaption>%s %s</figcaption></figure>'
                  % (src(p), E(p), '<span class="new">Chụp lại 14/12</span>' if p in NEW else "") for p in rest)
    nav = ('<nav><a href="#mg">Môi giới (Daisy)</a><a href="#kh">Người đi thuê (Ember)</a><a href="#khac">Ảnh khác trên trang</a></nav>')
    return """<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Review mẫu H · toàn bộ màn và câu chữ bot</title><style>%s
%s</style></head><body>
<header><h1>Review mẫu H · toàn bộ màn app và câu chữ bot</h1>
<p>Dựng tự động từ dữ liệu của <code>build_dg.py</code> (cùng nguồn với trang landing H), cập nhật 14/12 sau khi gộp main. Mỗi chuỗi là các bước theo thứ tự bấm thử:
bước chat chỉ hiện tin <b>mới</b> ở bước đó (tin đã có ở bước trước không lặp lại), nút đang chờ chạm tô viền; bước màn app có khung đỏ là vùng chạm sang bước sau.
Nhãn <span class="new">Chụp lại 14/12</span> là màn vừa chụp lại theo code mới.</p>%s</header>
<main><h2 id="mg">Môi giới · Daisy</h2>%s<h2 id="kh">Người đi thuê · Ember</h2>%s
<h2 id="khac">Ảnh khác trên trang (tường ảnh đầu trang, thẻ tính năng)</h2><div class="gal">%s</div></main></body></html>""" % (
        (ROOT / "shared" / "tokens.css").read_text(encoding="utf-8"), CSS, nav, "".join(mg), "".join(kh), gal)


CSS = """
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
header{padding:24px 20px 8px;max-width:1280px;margin:auto}header h1{margin:0 0 8px;font-size:24px}header p{color:var(--ink-2);max-width:900px;margin:0}
nav{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0 0;position:sticky;top:0}nav a{padding:6px 12px;border-radius:999px;background:var(--surface);border:1px solid var(--line);color:var(--ink);text-decoration:none;font-weight:600}
main{max-width:1280px;margin:auto;padding:0 20px 60px}h2{margin:36px 0 6px;font-size:22px;border-bottom:2px solid var(--primary);padding-bottom:6px}
.chain{margin:22px 0;padding:16px;background:var(--surface);border:1px solid var(--line);border-radius:16px}.chain h3{margin:0 0 4px;font-size:17px}
.sub{margin:0 0 8px;color:var(--ink-2);font-size:14px}
.steps{display:flex;gap:14px;overflow-x:auto;padding:8px 2px 6px;align-items:flex-start}
.step{flex:0 0 280px;display:flex;flex-direction:column;gap:8px}
.cap{font-size:13px;color:var(--ink-2);min-height:40px}.cap b{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:50%;background:var(--primary);color:var(--on-primary);font-size:12px;margin-right:6px}
.who{font-size:11px;font-weight:700;padding:1px 7px;border-radius:999px;margin-right:6px;border:1px solid var(--line);background:var(--surface-2)}
.tg{background:var(--surface-2);border:1px solid var(--line);border-radius:14px;padding:0 8px 10px;font-size:13px}
.th{font-weight:700;font-size:12px;padding:8px 2px;color:var(--ink-2);border-bottom:1px solid var(--line);margin-bottom:6px}
.msg{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:7px 9px;margin:6px 0;position:relative;word-wrap:break-word}
.msg.me{margin-left:28px;border-color:var(--primary)}.msg.bot{margin-right:18px}.msg i{display:block;text-align:right;font-size:10px;color:var(--ink-3);font-style:normal}
.fw{font-size:11px;color:var(--ink-3);margin-bottom:3px}mark{background:none;outline:2px solid var(--signal);border-radius:3px}
.kb{margin:-2px 18px 6px 0}.kr{display:flex;gap:4px;margin-top:4px}.kr span{flex:1;text-align:center;font-size:12px;padding:5px 4px;border-radius:8px;background:var(--surface);border:1px solid var(--line)}
.kr span.hot{outline:2px solid var(--signal);font-weight:700}
.day{text-align:center;font-size:11px;color:var(--ink-3);margin:6px 0}
.act{font-size:12px;color:var(--ink-3)}
.shot{position:relative;border-radius:14px;overflow:hidden;border:1px solid var(--line)}.shot img{display:block;width:100%;height:auto}
.hotbox{position:absolute;border:3px solid var(--signal);border-radius:8px}
.new{display:inline-block;font-size:11px;font-weight:700;padding:1px 7px;border-radius:999px;background:var(--primary);color:var(--on-primary)}
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:14px}.gal figure{margin:0}.gal img{width:100%;border-radius:12px;border:1px solid var(--line)}
.gal figcaption{font-size:12px;color:var(--ink-3)}
"""

if __name__ == "__main__":
    doc = page()
    if len(sys.argv) > 2 and sys.argv[1] == "--mot-tep":
        def inline(m):
            p = ROOT / "shared" / "img" / m.group(1)
            return 'src="data:image/webp;base64,%s"' % base64.b64encode(p.read_bytes()).decode()
        Path(sys.argv[2]).write_text(re.sub(r'src="\.\./shared/img/([\w/.-]+)"', inline, doc), encoding="utf-8")
        print("ok", sys.argv[2])
    else:
        (ROOT / "review").mkdir(exist_ok=True)
        (ROOT / "review" / "index.html").write_text(doc, encoding="utf-8")
        print("ok review/index.html")
