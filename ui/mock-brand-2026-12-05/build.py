"""BRAND 05/12: dung mau bo nhan dien (logo, anh dai dien bot, anh gioi thieu bot, og:image, mo phong o xem truoc).

Chay:  python ui/mock-brand-2026-12-05/build.py
Ra:    ui/mock-brand-2026-12-05/png/NN-ten.png, moi man mot anh, dung co that (640x640, 640x360, 1200x630, 390x844).
Mau lay tu bo cl trong webapp/static/v3/tokens.css (chep gia tri o duoi, ten bien ghi kem); phong tu luu trong
webapp/static/v2/fonts/. Day la MAU cho Khanh duyet, chua phai code san pham.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "png"
FONTS = ROOT / "webapp" / "static" / "v2" / "fonts"
DEMO = ROOT / "data" / "demo" / "img"

# bo cl (tokens.css): sang / toi
C = dict(bg="#f5f4ee", surface="#fbfaf6", surface2="#ece9de", line="#d9d5c7", ink="#141413", ink2="#4a4943",
         ink3="#5e5d59", clay="#b5502d", clay_d="#d97757", on_clay_d="#1f0f08", bg_d="#1f1e1d", surface_d="#282725",
         surface2_d="#31302d", ink_d="#faf9f5", ink2_d="#b8b5a9", hero_line="#cf7a58")


def face(fam, w, f):
    return "@font-face{font-family:'%s';font-weight:%s;src:url('%s') format('woff2')}" % (fam, w, (FONTS / f).as_uri())


FONT_CSS = "".join([
    *[face("BVP", w, "be-vietnam-pro-%s-%s.woff2" % (w, s)) for w in (400, 500, 600) for s in ("vietnamese", "latin-ext", "latin")],
    face("SG", 700, "space-grotesk-700-vietnamese.woff2"), face("SG", 700, "space-grotesk-700-latin.woff2"),
    face("JBM", 500, "jetbrains-mono-500-vietnamese.woff2"), face("JBM", 500, "jetbrains-mono-500-latin.woff2"),
])

# bieu tuong net (cung bo voi landing: robot = --bot-mask cua landing v8)
ROBOT = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<rect x="4" y="8" width="16" height="12" rx="3"/><path d="M12 8V5M9 13v1M15 13v1M2 13v3M22 13v3"/><circle cx="12" cy="3.5" r="1.5"/></svg>')
FLAME = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.07-2.14-.22-4.05 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.15.43-2.29 1-3a2.5 2.5 0 0 0 2.5 2.5z"/></svg>')
SHIELD = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
          '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg>')


def mark(kind, size, fg, bg=None):
    """Ba phuong an dau logo. kind: A (mai nha + to), B (nha ngu giac, tien hoa tu o vuong hien tai), C (vong to + trung)."""
    if kind == "A":
        inner = ('<path d="M14 30 L32 15 L50 30" fill="none" stroke="%s" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
                 '<path d="M15 37 Q32 56 49 37" fill="none" stroke="%s" stroke-width="6" stroke-linecap="round"/>'
                 '<circle cx="32" cy="38" r="5" fill="%s"/>') % (fg, fg, fg)
        box = '<rect width="64" height="64" rx="16" fill="%s"/>' % bg if bg else ""
    elif kind == "B":
        inner = '<path d="M32 8 L56 26 L56 54 Q56 58 52 58 L12 58 Q8 58 8 54 L8 26 Z" fill="%s"/>' % fg
        box = ""
    else:
        inner = ('<path d="M10 34 A22 22 0 0 0 54 34" fill="none" stroke="%s" stroke-width="6" stroke-linecap="round"/>'
                 '<path d="M17 34 A15 15 0 0 0 47 34" fill="none" stroke="%s" stroke-width="4" stroke-linecap="round" opacity=".55"/>'
                 '<ellipse cx="32" cy="25" rx="9" ry="11" fill="%s"/>') % (fg, fg, fg)
        box = '<rect width="64" height="64" rx="16" fill="%s"/>' % bg if bg else ""
    return '<svg width="%d" height="%d" viewBox="0 0 64 64">%s%s</svg>' % (size, size, box, inner)


def page(w, h, body, css=""):
    return ("<!doctype html><html><head><meta charset='utf-8'><style>%s*{box-sizing:border-box;margin:0;padding:0}"
            "html,body{width:%dpx;height:%dpx;overflow:hidden}body{font-family:BVP,sans-serif;color:%s;background:%s;"
            "-webkit-font-smoothing:antialiased}.num{font-family:SG;font-variant-numeric:tabular-nums}.mono{font-family:JBM}"
            ".ic svg{width:100%%;height:100%%;display:block}%s</style></head><body>%s</body></html>"
            % (FONT_CSS, w, h, C["ink"], C["bg"], css, body))


def img(name):
    return (DEMO / name).as_uri()


# ------------------------------------------------------------------ 01-03 logo
def logo_sheet(kind, title, note):
    word = lambda col, sz: "<span style='font:600 %dpx BVP;letter-spacing:-.02em;color:%s'>TrueNest</span>" % (sz, col)
    if kind == "B":
        big = mark("B", 120, C["clay"])
        app_l, app_d = ("<div style='width:96px;height:96px;border-radius:22px;background:%s;display:grid;place-items:center'>%s</div>" % (C["clay"], mark("B", 60, "#fff")),
                        "<div style='width:96px;height:96px;border-radius:22px;background:%s;display:grid;place-items:center'>%s</div>" % (C["surface2_d"], mark("B", 60, C["clay_d"])))
        fav = lambda s, bg: mark("B", s, C["clay"] if bg == "l" else C["clay_d"])
    else:
        big = mark(kind, 120, "#fff", C["clay"])
        app_l = mark(kind, 96, "#fff", C["clay"])
        app_d = mark(kind, 96, C["on_clay_d"], C["clay_d"])
        fav = lambda s, bg: mark(kind, s, "#fff" if bg == "l" else C["on_clay_d"], C["clay"] if bg == "l" else C["clay_d"])
    sizes = "".join("<div style='display:flex;flex-direction:column;align-items:center;gap:8px'>%s<span class='mono' style='font-size:13px;color:%s'>%dpx</span></div>"
                    % (fav(s, "l"), C["ink3"], s) for s in (64, 32, 16))
    sizes_d = "".join(fav(s, "d") for s in (64, 32, 16))
    body = f"""
<div style='display:grid;grid-template-columns:700px 500px;height:630px'>
 <div style='padding:56px 56px;display:flex;flex-direction:column;justify-content:space-between'>
  <div class='mono' style='font-size:15px;color:{C["clay"]};letter-spacing:.08em'>LOGO · PHƯƠNG ÁN {kind}</div>
  <div style='display:flex;align-items:center;gap:28px'>{big}{word(C["ink"], 84)}</div>
  <div><div style='font:600 26px BVP;margin-bottom:8px'>{title}</div><div style='font:400 19px/1.5 BVP;color:{C["ink2"]}'>{note}</div></div>
 </div>
 <div style='background:{C["surface"]};border-left:1px solid {C["line"]};padding:48px 40px;display:flex;flex-direction:column;gap:30px'>
  <div><div class='mono' style='font-size:13px;color:{C["ink3"]};margin-bottom:14px'>BIỂU TƯỢNG TAB (favicon) · nền sáng</div>
   <div style='display:flex;gap:30px;align-items:flex-end'>{sizes}</div></div>
  <div style='background:{C["bg_d"]};border-radius:14px;padding:18px 20px'><div class='mono' style='font-size:13px;color:{C["ink2_d"]};margin-bottom:12px'>nền tối</div>
   <div style='display:flex;gap:30px;align-items:flex-end'>{sizes_d}</div></div>
  <div><div class='mono' style='font-size:13px;color:{C["ink3"]};margin-bottom:14px'>ICON ỨNG DỤNG / thanh đầu landing</div>
   <div style='display:flex;gap:22px;align-items:center'>{app_l}{app_d}
    <div style='display:flex;align-items:center;gap:10px;padding:10px 14px;border:1px solid {C["line"]};border-radius:12px;background:{C["bg"]}'>{fav(28, "l") if kind != "B" else mark("B", 22, C["clay"])}{word(C["ink"], 22)}</div></div></div>
 </div>
</div>"""
    return page(1200, 630, body)


# ------------------------------------------------------------------ 04-06 anh dai dien bot (640x640, Telegram cat tron)
def avatar(icon, bg, fg, ring=None):
    ring_html = "<div style='position:absolute;inset:0;border-radius:50%%;box-shadow:inset 0 0 0 18px %s'></div>" % ring if ring else ""
    return page(640, 640, f"""<div style='position:relative;width:640px;height:640px;background:{bg};display:grid;place-items:center'>
      {ring_html}<div class='ic' style='width:360px;height:360px;color:{fg}'>{icon}</div></div>""",
                css="svg *{stroke-width:2.2}")


def avatar_html_small(icon, bg, fg, px):
    return ("<div style='width:%dpx;height:%dpx;border-radius:50%%;background:%s;display:grid;place-items:center;flex:none'>"
            "<div class='ic' style='width:%dpx;height:%dpx;color:%s'>%s</div></div>" % (px, px, bg, int(px * .56), int(px * .56), fg, icon))


AV = {"daisy": (ROBOT, C["clay"], "#ffffff"), "ember": (FLAME, C["ink"], C["clay_d"]), "ops": (SHIELD, C["ink2"], C["bg"])}


def chat_list():
    grey = lambda ch, col: ("<div style='width:54px;height:54px;border-radius:50%%;background:%s;color:#fff;display:grid;place-items:center;"
                            "font:600 20px BVP;flex:none'>%s</div>" % (col, ch))
    rows = [(avatar_html_small(*AV["daisy"], 54), "Daisy · Trợ lý ảo TrueNest", "Em đã lưu căn Sơn Trà 12tr vào kho.", "09:41", "bot"),
            (avatar_html_small(*AV["ember"], 54), "Ember · TrueNest Rental Assistant", "2 homes fit your request.", "09:30", "bot"),
            (avatar_html_small(*AV["ops"], 54), "TrueNest Ops", "Có 1 bill chờ duyệt.", "08:12", "bot"),
            (grey("H", "#8a8a8a"), "Hội môi giới Đà Nẵng", "Minh: Còn căn 2PN Mỹ Khê không?", "08:05", ""),
            (grey("L", "#a0a0a0"), "Lan", "Ok anh", "Hôm qua", "")]
    lis = "".join(f"""<div style='display:flex;gap:12px;padding:9px 14px;align-items:center'>{a}
      <div style='flex:1;min-width:0;border-bottom:1px solid #e6e6e6;padding-bottom:10px'>
       <div style='display:flex;justify-content:space-between'><b style='font:600 16px BVP;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'>{t}</b>
       <span style='font-size:13px;color:#8a8a8a'>{tm}</span></div>
       <div style='font-size:14.5px;color:#707070;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'>{m}</div></div></div>"""
                  for a, t, m, tm, _ in rows)
    small = "".join(f"<div style='display:flex;align-items:center;gap:8px'>{avatar_html_small(*AV[k], px)}<span class='mono' style='font-size:12px;color:#707070'>{px}px</span></div>"
                    for k in ("daisy", "ember", "ops") for px in (40, 28))
    return page(390, 844, f"""<div style='background:#fff;height:844px'>
     <div style='padding:54px 16px 10px;font:600 20px BVP;text-align:center;border-bottom:1px solid #eee'>Chats</div>{lis}
     <div style='margin:22px 16px 0;padding:14px;border-radius:12px;background:{C["bg"]}'>
      <div class='mono' style='font-size:12px;color:{C["ink3"]};margin-bottom:10px'>CỠ NHỎ (nhắc tên trong nhóm, thông báo)</div>
      <div style='display:grid;grid-template-columns:1fr 1fr;gap:10px'>{small}</div></div>
     <div style='margin:16px 16px 0;font-size:12.5px;line-height:1.5;color:#707070'>Mô phỏng danh sách chat Telegram nền sáng (màu khung Telegram mô phỏng, không thuộc token). Ba bot khác màu nền để phân biệt ở cỡ nhỏ.</div>
    </div>""")


# ------------------------------------------------------------------ 07-08 anh gioi thieu bot (640x360, /setdescriptionpic)
def intro_daisy():
    pills = "".join(f"<div style='padding:7px 12px;border-radius:999px;background:rgba(255,255,255,.16);font:500 14px BVP'>{p}</div>"
                    for p in ("Lưu tin vào kho", "Gửi căn cho khách", "Chốt lịch xem"))
    return page(640, 360, f"""<div style='display:grid;grid-template-columns:330px 310px;height:360px;background:{C["clay"]};color:#fff'>
     <div style='padding:34px 0 30px 34px;display:flex;flex-direction:column;justify-content:space-between'>
      <div style='display:flex;align-items:center;gap:12px'>{avatar_html_small(ROBOT, "#fff", C["clay"], 52)}
       <div><div style='font:600 30px BVP;line-height:1'>Daisy</div><div style='font:400 14px BVP;opacity:.9;margin-top:4px'>Trợ lý ảo TrueNest</div></div></div>
      <div style='font:600 22px/1.3 BVP'>Cho môi giới cho thuê<br>Đà Nẵng</div>
      <div style='display:flex;flex-wrap:wrap;gap:7px'>{pills}</div></div>
     <div style='position:relative'>
      <div style='position:absolute;right:26px;top:34px;width:250px;border-radius:16px;background:{C["surface"]};color:{C["ink"]};overflow:hidden;box-shadow:0 10px 30px rgba(20,20,19,.25)'>
       <div style='height:140px;background:url({img("living-01.jpg")}) center/cover'></div>
       <div style='padding:12px 14px'>
        <div class='num' style='font-size:24px;color:{C["clay"]}'>12tr<span style='font:500 13px BVP;color:{C["ink3"]}'>/tháng</span></div>
        <div style='font:600 14.5px BVP;margin-top:2px'>Căn hộ 2PN view biển</div>
        <div style='font:400 13px BVP;color:{C["ink2"]};margin-top:2px'>Sơn Trà · 65 m² · Full nội thất</div>
       </div></div></div></div>""")


def intro_ember():
    pills = "".join(f"<div style='padding:7px 12px;border-radius:999px;border:1px solid #46443f;font:500 14px BVP;color:{C['ink_d']}'>{p}</div>"
                    for p in ("Homes that fit", "Real photos", "Book a viewing"))
    return page(640, 360, f"""<div style='display:grid;grid-template-columns:340px 300px;height:360px;background:{C["bg_d"]};color:{C["ink_d"]}'>
     <div style='padding:34px 0 30px 34px;display:flex;flex-direction:column;justify-content:space-between'>
      <div style='display:flex;align-items:center;gap:12px'>{avatar_html_small(FLAME, C["clay_d"], C["on_clay_d"], 52)}
       <div><div style='font:600 30px BVP;line-height:1'>Ember</div><div style='font:400 14px BVP;color:{C["ink2_d"]};margin-top:4px'>TrueNest Rental Assistant</div></div></div>
      <div style='font:600 22px/1.3 BVP'>Rent in Da Nang<br><span style='color:{C["clay_d"]}'>only homes that fit you</span></div>
      <div style='display:flex;flex-wrap:wrap;gap:7px'>{pills}</div></div>
     <div style='position:relative'>
      <div style='position:absolute;left:10px;top:40px;width:150px;height:200px;border-radius:14px;background:url({img("bedroom-04.jpg")}) center/cover;transform:rotate(-5deg);box-shadow:0 10px 30px rgba(0,0,0,.45)'></div>
      <div style='position:absolute;left:120px;top:70px;width:155px;height:205px;border-radius:14px;background:url({img("pool-03.jpg")}) center/cover;transform:rotate(4deg);box-shadow:0 10px 30px rgba(0,0,0,.45)'></div>
      <div class='num' style='position:absolute;left:132px;top:240px;padding:5px 10px;border-radius:8px;background:{C["clay_d"]};color:{C["on_clay_d"]};font-size:16px;transform:rotate(4deg)'>12.5M ₫/mo</div>
     </div></div>""")


# ------------------------------------------------------------------ 09-11 og:image 1200x630
def brand_row(col, sz=26, mk=C["clay"]):
    return ("<div style='display:flex;align-items:center;gap:12px'>%s<span style='font:600 %dpx BVP;letter-spacing:-.02em;color:%s'>TrueNest</span></div>"
            % (mark("A", int(sz * 1.35), "#fff", mk), sz, col))


def og_landing():
    card = lambda icon, bg, fg, name, who, line: f"""<div style='display:flex;gap:16px;align-items:center;padding:20px 22px;border-radius:18px;background:{C["surface"]};border:1px solid {C["line"]}'>
      {avatar_html_small(icon, bg, fg, 64)}<div><div style='font:600 26px BVP'>{name} <span style='font-weight:400;color:{C["ink3"]};font-size:20px'>· {who}</span></div>
      <div style='font:400 18px BVP;color:{C["ink2"]};margin-top:3px'>{line}</div></div></div>"""
    return page(1200, 630, f"""<div style='display:grid;grid-template-columns:600px 600px;height:630px'>
     <div style='padding:60px 0 56px 64px;display:flex;flex-direction:column;justify-content:space-between'>
      {brand_row(C["ink"], 30)}
      <div style='font:600 54px/1.12 BVP;letter-spacing:-.02em'>Trợ lý cho thuê nhà<br>ở <span style='color:{C["clay"]}'>Đà Nẵng</span></div>
      <div class='mono' style='font-size:20px;color:{C["ink3"]}'>truenest.vn</div></div>
     <div style='padding:96px 64px 0 0;display:flex;flex-direction:column;gap:18px'>
      {card(*AV["daisy"], "Daisy", "môi giới", "Lưu tin, gửi căn, chốt lịch xem")}
      {card(*AV["ember"], "Ember", "người thuê", "Chỉ căn hợp nhu cầu, có ảnh thật")}
      <div style='height:150px;border-radius:18px;background:url({img("living-02.jpg")}) center/cover'></div>
     </div></div>""")


def og_share():
    return page(1200, 630, f"""<div style='display:grid;grid-template-columns:760px 440px;height:630px'>
     <div style='background:url({img("living-01.jpg")}) center/cover;position:relative'>
      <div style='position:absolute;left:24px;bottom:24px;display:flex;gap:8px'>
       {"".join(f"<div style='width:120px;height:84px;border-radius:10px;border:3px solid #fff;background:url({img(p)}) center/cover'></div>" for p in ("bedroom-02.jpg", "kitchen-03.jpg", "bath-02.jpg"))}
       <div class='num' style='width:84px;height:84px;border-radius:10px;background:rgba(20,20,19,.72);color:#fff;display:grid;place-items:center;font-size:26px'>+9</div></div></div>
     <div style='padding:52px 48px 44px;display:flex;flex-direction:column;justify-content:space-between;background:{C["surface"]}'>
      <div><div class='num' style='font-size:76px;line-height:1;color:{C["clay"]}'>12tr</div>
       <div style='font:500 22px BVP;color:{C["ink3"]};margin-top:6px'>/ tháng · cọc 1 tháng</div></div>
      <div><div style='font:600 34px/1.2 BVP'>Căn hộ 2PN view biển</div>
       <div style='font:400 23px BVP;color:{C["ink2"]};margin-top:10px'>Sơn Trà</div>
       <div style='display:flex;gap:10px;margin-top:18px;flex-wrap:wrap'>
        {"".join(f"<span style='padding:7px 13px;border-radius:10px;background:{C['surface2']};font:500 19px BVP'>{t}</span>" for t in ("2 PN", "65 m²", "Full nội thất"))}</div></div>
      {brand_row(C["ink"], 24)}</div></div>""")


def og_broker():
    tiles = "".join(f"<div style='border-radius:14px;background:url({img(p)}) center/cover'></div>" for p in ("living-05.jpg", "bedroom-07.jpg", "pool-02.jpg", "kitchen-08.jpg"))
    return page(1200, 630, f"""<div style='display:grid;grid-template-columns:560px 640px;height:630px'>
     <div style='padding:60px 0 56px 64px;display:flex;flex-direction:column;justify-content:space-between'>
      <div style='display:flex;align-items:center;gap:20px'>
       <div style='width:104px;height:104px;border-radius:50%;background:var(--x,{C["clay"]});color:#fff;display:grid;place-items:center;font:600 44px BVP'>MA</div>
       <div><div style='font:600 40px BVP;line-height:1.1'>Trần Minh Anh</div><div style='font:400 21px BVP;color:{C["ink3"]};margin-top:6px'>Môi giới cho thuê · Đà Nẵng</div></div></div>
      <div><div style='display:flex;align-items:baseline;gap:12px'><span class='num' style='font-size:84px;line-height:1;color:{C["clay"]}'>3</span>
        <span style='font:600 32px BVP'>căn đang cho thuê</span></div>
       <div style='font:400 23px BVP;color:{C["ink2"]};margin-top:12px'>Sơn Trà, Ngũ Hành Sơn · từ <span class='num'>7tr</span>/tháng</div></div>
      {brand_row(C["ink"], 24)}</div>
     <div style='padding:40px 40px 40px 0;display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;gap:12px'>{tiles}</div></div>""")


# ------------------------------------------------------------------ 12-15 mo phong o xem truoc
TG_BG = "#e6ebee"


def tg_chat(title, sub, bubbles, header_av):
    return page(390, 844, f"""<div style='height:844px;background:{TG_BG};display:flex;flex-direction:column'>
     <div style='background:#fff;padding:50px 14px 10px;display:flex;align-items:center;gap:10px;border-bottom:1px solid #ddd'>
      <span style='font-size:26px;color:#3a8fd9'>‹</span>{header_av}<div><b style='font:600 16px BVP'>{title}</b><div style='font-size:13px;color:#8a8a8a'>{sub}</div></div></div>
     <div style='flex:1;padding:14px 10px;display:flex;flex-direction:column;justify-content:flex-end;gap:8px'>{bubbles}</div>
     <div style='background:#fff;padding:10px 14px 30px;color:#9a9a9a;font-size:15px;border-top:1px solid #ddd'>Message</div></div>""")


def tg_link_bubble(text, site, title, desc, og_png, out=True):
    return f"""<div style='align-self:{"flex-end" if out else "flex-start"};max-width:330px;background:{"#effdde" if out else "#fff"};border-radius:14px;padding:8px 10px 6px;box-shadow:0 1px 1px rgba(0,0,0,.08)'>
      <div style='font-size:15px;color:#2a7bd0;word-break:break-all'>{text}</div>
      <div style='margin-top:6px;border-left:3px solid {"#5fb34a" if out else "#3a8fd9"};padding:2px 0 4px 8px'>
       <div style='font:600 14px BVP;color:{"#4a9a3a" if out else "#3a8fd9"}'>{site}</div>
       <div style='font:600 14px BVP'>{title}</div>
       <div style='font-size:13.5px;line-height:1.35;color:#333'>{desc}</div>
       <img src='{og_png.as_uri()}' style='display:block;width:100%;border-radius:8px;margin-top:6px'></div>
      <div style='text-align:right;font-size:11.5px;color:#6aa35a'>09:41 ✓✓</div></div>"""


def preview_tg_landing():
    b = tg_link_bubble("https://truenest.vn", "TrueNest", "TrueNest · Daisy cho môi giới · Ember cho người thuê",
                       "(mô tả og chờ Khanh duyệt câu chữ)", OUT / "09-og-landing.png")
    av = "<div style='width:38px;height:38px;border-radius:50%;background:#8a8a8a;color:#fff;display:grid;place-items:center;font:600 16px BVP'>M</div>"
    return tg_chat("Minh", "online", b, av)


def preview_tg_share():
    b = tg_link_bubble("https://truenest.vn/s/k3Xp9q", "TrueNest", "Căn hộ 2PN view biển · Sơn Trà", "12tr/tháng",
                       OUT / "10-og-trang-can-s.png")
    av = "<div style='width:38px;height:38px;border-radius:50%;background:#a0a0a0;color:#fff;display:grid;place-items:center;font:600 16px BVP'>E</div>"
    return tg_chat("Emma (khách)", "last seen recently", b, av)


def preview_zalo():
    card = f"""<div style='align-self:flex-end;width:300px;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 1px 2px rgba(0,0,0,.12)'>
      <div style='padding:9px 11px 4px;font-size:15px;color:#1a6fd6;word-break:break-all'>https://truenest.vn/m/tran-minh-anh</div>
      <img src='{(OUT / "11-og-trang-mg-m.png").as_uri()}' style='display:block;width:100%'>
      <div style='padding:8px 11px 10px'><div style='font:600 14.5px BVP'>Trần Minh Anh · 3 căn cho thuê ở Sơn Trà</div>
       <div style='font-size:13px;color:#666;margin-top:2px'>Căn hộ ở Sơn Trà từ 7tr/tháng</div>
       <div style='font-size:12.5px;color:#999;margin-top:4px'>truenest.vn</div></div></div>"""
    return page(390, 844, f"""<div style='height:844px;background:#e2e9f1;display:flex;flex-direction:column'>
     <div style='background:#0b74e5;color:#fff;padding:50px 14px 12px;display:flex;align-items:center;gap:10px'>
      <span style='font-size:24px'>‹</span><b style='font:600 17px BVP'>Chị Hoa (khách)</b></div>
     <div style='flex:1;padding:14px 10px;display:flex;flex-direction:column;justify-content:flex-end;gap:8px'>
      <div style='align-self:flex-start;background:#fff;border-radius:12px;padding:9px 12px;font-size:15px'>Em gửi chị mấy căn đang có nhé</div>{card}</div>
     <div style='background:#fff;padding:12px 14px 30px;color:#9a9a9a;font-size:15px'>Tin nhắn</div>
     <div style='position:absolute;left:10px;right:10px;top:104px;font-size:11.5px;color:#56636b;background:rgba(255,255,255,.85);border-radius:8px;padding:6px 8px'>
      Mô phỏng: Zalo tự đọc og:title, og:description, og:image (chưa thử trên Zalo thật; Zalo có bộ nhớ đệm riêng).</div></div>""")


def preview_bot_empty():
    desc = ("🌼 Em là Daisy – trợ lý ảo môi giới cho thuê Đà Nẵng.<br><br>📥 Lưu tin đăng vào kho – Chuyển tiếp tin Telegram, Zalo, WhatsApp, em tự lưu.<br>"
            "🏡 Gửi căn chuyên nghiệp – Trang riêng từng căn, đủ ảnh, thông tin.<br>📅 Đặt lịch xem – Khách tự đặt, em chốt lịch.<br>…")
    av = avatar_html_small(*AV["daisy"], 38)
    return page(390, 844, f"""<div style='height:844px;background:{TG_BG};display:flex;flex-direction:column'>
     <div style='background:#fff;padding:50px 14px 10px;display:flex;align-items:center;gap:10px;border-bottom:1px solid #ddd'>
      <span style='font-size:26px;color:#3a8fd9'>‹</span>{av}<div><b style='font:600 16px BVP'>Daisy · Trợ lý ảo TrueNest</b><div style='font-size:13px;color:#8a8a8a'>bot</div></div></div>
     <div style='flex:1;display:flex;align-items:center;justify-content:center;padding:0 22px'>
      <div style='background:#fff;border-radius:16px;overflow:hidden;width:100%;box-shadow:0 1px 2px rgba(0,0,0,.1)'>
       <img src='{(OUT / "07-gioi-thieu-daisy-640x360.png").as_uri()}' style='display:block;width:100%'>
       <div style='padding:12px 14px 14px'><div style='font:600 15px BVP;margin-bottom:6px'>What can this bot do?</div>
        <div style='font-size:14px;line-height:1.45;color:#222'>{desc}</div></div></div></div>
     <div style='background:#fff;padding:14px 14px 32px;text-align:center;font:600 16px BVP;color:#3a8fd9;border-top:1px solid #ddd'>START</div></div>""")


SHOTS = [
    ("01-logo-A-mai-va-to", 1200, 630, lambda: logo_sheet("A", "Mái nhà + tổ", "Mái nhà ôm một cái tổ có trứng: nhà thật, an toàn. Ô vuông bo góc cam đất sét, nét trắng. Đọc được ở 16px.")),
    ("02-logo-B-nha-ngu-giac", 1200, 630, lambda: logo_sheet("B", "Ngôi nhà đặc", "Đi tiếp từ ô vuông cam đang dùng trên landing: ô vuông thành ngôi nhà. Ít thay đổi nhất, nét đặc nên rõ nhất ở cỡ nhỏ.")),
    ("03-logo-C-vong-to", 1200, 630, lambda: logo_sheet("C", "Vòng tổ + quả trứng", "Chữ “Nest” vẽ thành tổ: hai vòng cung đan và quả trứng. Mềm hơn, ít giống bất động sản hơn; ở 16px hai vòng dễ dính nhau.")),
    ("04-avatar-daisy-640", 640, 640, lambda: avatar(*AV["daisy"])),
    ("05-avatar-ember-640", 640, 640, lambda: avatar(*AV["ember"])),
    ("06-avatar-ops-640", 640, 640, lambda: avatar(*AV["ops"])),
    ("07-gioi-thieu-daisy-640x360", 640, 360, intro_daisy),
    ("08-gioi-thieu-ember-640x360", 640, 360, intro_ember),
    ("09-og-landing", 1200, 630, og_landing),
    ("10-og-trang-can-s", 1200, 630, og_share),
    ("11-og-trang-mg-m", 1200, 630, og_broker),
    ("12-avatar-trong-danh-sach-chat", 390, 844, chat_list),
    ("13-xem-truoc-telegram-landing", 390, 844, preview_tg_landing),
    ("14-xem-truoc-telegram-trang-can", 390, 844, preview_tg_share),
    ("15-xem-truoc-zalo-trang-mg", 390, 844, preview_zalo),
    ("16-chat-trong-daisy-truoc-start", 390, 844, preview_bot_empty),
]


def main():
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, w, h, fn in SHOTS:
            pg = b.new_page(viewport={"width": w, "height": h})
            src = HERE / "_tmp.html"
            src.write_text(fn(), encoding="utf-8")
            pg.goto(src.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(150)
            pg.screenshot(path=str(OUT / (name + ".png")))
            pg.close()
            print(name, w, h)
        b.close()
    (HERE / "_tmp.html").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
