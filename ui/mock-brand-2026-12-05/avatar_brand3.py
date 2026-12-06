"""06/12: huong S (Khanh chon) - sao AI + nua logo. Daisy: 3 bien the de khong giong anh nhom o 48 / 20 px; Ember: 2 bien the.
So voi ANH NHOM THAT (docs/brand/bots/nhom-moi-gioi-thu-nghiem-640.png) va robot hien tai.
Chay: python avatar_brand3.py -> png/196..201 + in do lech xam voi anh nhom o 48 va 20 px
"""
import pathlib
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

import build
from avatar_brand import BOTS, circ, current
from avatar_brand2 import spark

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "png"
GROUP = HERE.parents[1] / "docs" / "brand" / "bots" / "nhom-moi-gioi-thu-nghiem-640.png"
C = build.C


def nest(fg, y, op, x0, w=4.5):
    return (f'<path d="M{x0} {y} Q32 {y + 5} {64 - x0} {y}" fill="none" stroke="{fg}" stroke-width="{w}" '
            f'stroke-linecap="round" opacity="{op}"/>')


ROOF = lambda fg, y0=17, y1=31: (f'<path d="M13 {y1} L32 {y0} L51 {y1}" fill="none" stroke="{fg}" stroke-width="5.5" '
                                 f'stroke-linecap="round" stroke-linejoin="round"/>')

VARS = (
    # ban truoc (190) de so: sao r10 tren 3 net to
    ("daisy", "S0-ban-truoc", lambda fg: spark(32, 19, 10, fg) + nest(fg, 35, 1, 16) + nest(fg, 43.5, .7, 18) + nest(fg, 52, .45, 20), .82, None),
    ("daisy", "S1-sao-to-2-net", lambda fg: spark(32, 21, 14.5, fg) + nest(fg, 42, 1, 15, 5) + nest(fg, 51.5, .6, 18, 5), .84, 196),
    ("daisy", "S2-sao-1-net", lambda fg: spark(32, 27, 16, fg) + nest(fg, 49, 1, 15, 5.5), .84, 197),
    ("daisy", "S3-sao-lech-goc", lambda fg: spark(43, 18, 10.5, fg) + nest(fg, 34, 1, 13, 5) + nest(fg, 44, .7, 15, 5) + nest(fg, 54, .45, 17, 5), .82, 198),
    ("ember", "S1-sao-duoi-mai", lambda fg: ROOF(fg) + spark(32, 43, 10, fg), .82, 199),
    ("ember", "S2-sao-trong-mai", lambda fg: ROOF(fg, 15, 35) + spark(32, 36, 11, fg), .86, 200),
)


def svg(bot, draw, scale, size):
    bg, fg = BOTS[bot]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="{size}" height="{size}" style="display:block">'
            f'<rect width="64" height="64" fill="{bg}"/><g transform="translate(32 32) scale({scale}) translate(-32 -32)">{draw(fg)}</g></svg>')


def group(px):
    return f"<img src='{GROUP.as_uri()}' style='width:{px}px;height:{px}px;display:block'>"


def sheet():
    row = lambda av, name, msg: (f"<div style='display:flex;gap:10px;align-items:center;padding:6px 12px'>{av}"
                                 f"<div><div style='font:600 15px BVP'>{name}</div>"
                                 f"<div style='font:400 13.5px BVP;color:{C['ink3']}'>{msg}</div></div></div>")
    ref = (row(circ(group(48), 48), "TrueNest – Môi giới thử nghiệm", "ảnh nhóm thật")
           + row(current("daisy", 48), "Daisy hiện tại (robot)", "giữ cho đợt mời") + row(current("ember", 48), "Ember hiện tại (robot)", ""))
    out = [f"<div style='font:700 14px BVP;margin:10px 12px 2px;color:{C['ink3']}'>Để so</div><div style='background:#fff;border-radius:12px;margin:0 8px'>{ref}</div>"]
    for bot, title in (("daisy", "Daisy · biến thể S"), ("ember", "Ember · biến thể S")):
        rows = "".join(row(circ(svg(b, d, s, 48), 48), k, "bản trước (190)" if n is None else f"ảnh {n}")
                       for b, k, d, s, n in VARS if b == bot)
        out.append(f"<div style='font:700 14px BVP;margin:12px 12px 2px;color:{C['clay']}'>{title}</div>"
                   f"<div style='background:#fff;border-radius:12px;margin:0 8px'>{rows}</div>")
    tiny = lambda items: "".join(f"<div style='display:flex;flex-direction:column;align-items:center;gap:4px'>{circ(av, 20)}"
                                 f"<span style='font:500 10px BVP;color:{C['ink3']}'>{lab}</span></div>" for av, lab in items)
    items = [(group(20), "nhóm")] + [(svg(b, d, s, 20), k.split("-")[0] + ("D" if b == "daisy" else "E")) for b, k, d, s, n in VARS]
    out.append(f"<div style='font:700 14px BVP;margin:12px 12px 6px;color:{C['ink3']}'>Cỡ 20 px</div>"
               f"<div style='display:flex;gap:14px;margin:0 14px 14px'>{tiny(items)}</div>")
    return build.page(390, 900, "<div style='width:390px;padding:4px 0'>" + "".join(out) + "</div>")


def measure():
    """do lech xam trung binh (0-255) giua moi bien the va anh nhom that, thu nho ve 48 va 20 px, cat tron. Lon hon = khac hon."""
    g = Image.open(GROUP).convert("L")
    mask = lambda s: Image.new("L", (s, s), 0)
    from PIL import ImageDraw
    res = []
    for b, k, d, s, n in VARS:
        if b != "daisy":
            continue
        src = OUT / (f"{n}-daisy-avatar-{k}.png" if n else "190-daisy-avatar-S-sao-ai.png")
        im = Image.open(src).convert("L")
        row = [k]
        for px in (48, 20):
            m = mask(px); ImageDraw.Draw(m).ellipse((0, 0, px - 1, px - 1), fill=255)
            diff = ImageChops.difference(im.resize((px, px), Image.LANCZOS), g.resize((px, px), Image.LANCZOS))
            row.append(round(ImageStat.Stat(diff, m).mean[0], 1))
        res.append(row)
    return res


def main():
    shots = [(f"{n}-{b}-avatar-{k}", 640, 640, 1, build.page(640, 640, svg(b, d, s, 640))) for b, k, d, s, n in VARS if n]
    shots.append(("201-avatar-S-bien-the-xem-thu", 390, 900, 2, sheet()))
    with sync_playwright() as p:
        br = p.chromium.launch()
        for name, w, h, dsf, html in shots:
            pg = br.new_page(viewport={"width": w, "height": h}, device_scale_factor=dsf)
            src = HERE / "_tmp_av3.html"
            src.write_text(html, encoding="utf-8")
            pg.goto(src.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(150)
            pg.screenshot(path=str(OUT / (name + ".png")))
            pg.close()
            print(name)
        br.close()
    (HERE / "_tmp_av3.html").unlink(missing_ok=True)
    print("lech xam so voi anh nhom (48 px, 20 px):")
    for r in measure():
        print(" ", r)


if __name__ == "__main__":
    main()
