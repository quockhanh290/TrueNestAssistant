"""06/12 (lam sau, khong gap): 3 huong anh dai dien KHAC HAN A/B/C (khong robot, khong mat, khong ghep nha vao mat).
  M: chu cai don D / E (kieu Erica cua Bank of America), phong Space Grotesk 700 cua thuong hieu
  S: dau truu tuong khong mat (kieu PremiumBot sao, Wallet soc, Claude/Gemini/Perplexity): sao AI thay mot nua logo
     Daisy = sao + 3 net to (giu phan "to" cua logo), Ember = mai ^ + sao (giu phan "mai")
  N: hinh theo nghia ten (kieu linh vat BotFather nhung chi la hinh don): Daisy = hoa cuc, Ember = than hong toa 3 net cong nhu net to
Chay: python avatar_brand2.py -> png/189..195
"""
import base64
import pathlib
from playwright.sync_api import sync_playwright

import build
import export_brand
from avatar_brand import BOTS, circ, current, logo

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "png"
C = build.C
SPARK = "M32 {y0} C33.2 {y1} {xr1} {y2} {xr} {y3} C{xr1} {y4} 33.2 {y5} 32 {y6} C30.8 {y5} {xl1} {y4} {xl} {y3} C{xl1} {y2} 30.8 {y1} 32 {y0} Z"


def spark(cx, cy, r, fg):
    # sao 4 canh bo cong (dau "AI" quen thuoc), ve quanh (cx, cy)
    k = .22
    d = (f"M{cx} {cy - r} C{cx + r * k} {cy - r * k} {cx + r * k} {cy - r * k} {cx + r} {cy} "
         f"C{cx + r * k} {cy + r * k} {cx + r * k} {cy + r * k} {cx} {cy + r} "
         f"C{cx - r * k} {cy + r * k} {cx - r * k} {cy + r * k} {cx - r} {cy} "
         f"C{cx - r * k} {cy - r * k} {cx - r * k} {cy - r * k} {cx} {cy - r} Z")
    return f'<path d="{d}" fill="{fg}"/>'


def mono(bot, fg):
    ch = "D" if bot == "daisy" else "E"
    return (f'<text x="32" y="44.5" text-anchor="middle" font-family="SG" font-weight="700" font-size="36" letter-spacing="-1" fill="{fg}">{ch}</text>')


def sparkmark(bot, fg):
    nest = lambda y, op, x0: (f'<path d="M{x0} {y} Q32 {y + 5} {64 - x0} {y}" fill="none" stroke="{fg}" stroke-width="4.5" '
                              f'stroke-linecap="round" opacity="{op}"/>')
    if bot == "daisy":   # sao thay mai, giu 3 net to
        return spark(32, 19, 10, fg) + nest(35, 1, 16) + nest(43.5, .7, 18) + nest(52, .45, 20)
    return (f'<path d="M13 31 L32 17 L51 31" fill="none" stroke="{fg}" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>'
            + spark(32, 43, 10, fg))   # Ember: giu mai, sao thay 3 net to


def namemark(bot, fg, bg):
    if bot == "daisy":   # hoa cuc 8 canh, nhuy tron mau nen
        petals = "".join(f'<ellipse cx="32" cy="17.5" rx="5.2" ry="10" fill="{fg}" transform="rotate({a} 32 32)"/>' for a in range(0, 360, 45))
        return petals + f'<circle cx="32" cy="32" r="8" fill="{bg}"/><circle cx="32" cy="32" r="5" fill="{fg}"/>'
    # Ember: hon than tron + 3 net cong toa len, cung kieu net to cua logo (mo 100/70/45)
    arc = lambda r, op: (f'<path d="M{32 - r} {40 - r * .35} Q32 {40 - r * 1.25} {32 + r} {40 - r * .35}" fill="none" stroke="{fg}" '
                         f'stroke-width="4.5" stroke-linecap="round" opacity="{op}"/>')
    return f'<circle cx="32" cy="42" r="8.5" fill="{fg}"/>' + arc(15, 1) + arc(21, .7) + arc(27, .45)


DIRS = (("M", "chu-cai", lambda b, fg, bg: mono(b, fg), 1),
        ("S", "sao-ai", lambda b, fg, bg: sparkmark(b, fg), .82),
        ("N", "nghia-ten", lambda b, fg, bg: namemark(b, fg, bg), .82))


def svg(bot, draw, scale, size):
    bg, fg = BOTS[bot]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="{size}" height="{size}" style="display:block">'
            f'<rect width="64" height="64" fill="{bg}"/><g transform="translate(32 32) scale({scale}) translate(-32 -32)">{draw(bot, fg, bg)}</g></svg>')


def ref(name):
    return f"<img src='{(OUT / 'ref' / (name + '.png')).as_uri()}' style='width:48px;height:44px;object-fit:cover;border-radius:50%;flex:none'>"


def sheet():
    row = lambda av, name, msg: (f"<div style='display:flex;gap:10px;align-items:center;padding:7px 12px'>{av}"
                                 f"<div style='min-width:0'><div style='font:600 15px BVP'>{name}</div>"
                                 f"<div style='font:400 13.5px BVP;color:{C['ink3']};white-space:nowrap'>{msg}</div></div></div>")
    refs = {"M": ("", "Tham khảo: Erica (Bank of America) dùng chữ «E»; chưa xem được ảnh"),
            "S": (ref("premiumbot") + ref("wallet"), "Tham khảo: @PremiumBot (sao), @wallet (dấu sọc), t.me 06/12"),
            "N": (ref("botfather"), "Tham khảo: @BotFather (nhân vật theo tên), t.me 06/12")}
    names = {"M": "Chữ cái D / E", "S": "Sao AI + nửa logo", "N": "Hình theo nghĩa tên"}
    blocks = []
    for key, _, draw, sc in DIRS:
        r_img, r_txt = refs[key]
        rows = (row(circ(svg("daisy", draw, sc, 48), 48), "Daisy · Trợ lý ảo TrueNest", "Em đã lưu căn Sơn Trà 12tr.")
                + row(circ(svg("ember", draw, sc, 48), 48), "Ember · TrueNest", "2 homes fit your request.")
                + row(circ(logo(48), 48), "TrueNest – Môi giới thử nghiệm", "Nhóm · logo TrueNest"))
        blocks.append(f"<div style='font:700 14px BVP;margin:12px 12px 2px;color:{C['clay']}'>Hướng {key} · {names[key]}</div>"
                      f"<div style='display:flex;gap:6px;align-items:center;margin:2px 12px 6px;font:400 12.5px BVP;color:{C['ink3']}'>{r_img}<span>{r_txt}</span></div>"
                      f"<div style='background:#fff;border-radius:12px;margin:0 8px'>{rows}</div>")
    now = row(current("daisy", 48), "Daisy (hiện tại, giữ cho đợt mời)", "") + row(current("ember", 48), "Ember (hiện tại)", "")
    blocks.append(f"<div style='font:700 14px BVP;margin:12px 12px 2px;color:{C['ink3']}'>Hiện tại</div>"
                  f"<div style='background:#fff;border-radius:12px;margin:0 8px'>{now}</div>")
    tiny = "".join(f"<div style='display:flex;gap:6px;align-items:center'><b style='width:14px'>{k}</b>"
                   f"{circ(svg('daisy', d, s, 20), 20)}{circ(svg('ember', d, s, 20), 20)}</div>" for k, _, d, s in DIRS)
    blocks.append(f"<div style='font:700 14px BVP;margin:12px 12px 6px;color:{C['ink3']}'>Cỡ 20 px (Daisy · Ember)</div>"
                  f"<div style='display:flex;gap:26px;margin:0 14px 14px;font:600 13px BVP'>{tiny}</div>")
    return build.page(390, 1080, "<div style='width:390px;padding:4px 0 2px'>"
                                 f"<div style='font:600 13px BVP;color:{C['ink3']};margin:6px 12px'>3 hướng mới · ảnh 48 px cắt tròn cạnh logo TrueNest</div>"
                      + "".join(blocks) + "</div>")


def main():
    shots, n = [], 189
    for bot in ("daisy", "ember"):
        for key, label, draw, sc in DIRS:
            shots.append((f"{n}-{bot}-avatar-{key}-{label}", 640, 640, 1,
                          build.page(640, 640, svg(bot, draw, sc, 640))))
            n += 1
    shots.append(("195-avatar-huong-moi-xem-thu-48px", 390, 1080, 2, sheet()))
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, w, h, dsf, html in shots:
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dsf)
            src = HERE / "_tmp_av2.html"
            src.write_text(html, encoding="utf-8")
            pg.goto(src.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(OUT / (name + ".png")))
            pg.close()
            print(name)
        b.close()
    (HERE / "_tmp_av2.html").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
