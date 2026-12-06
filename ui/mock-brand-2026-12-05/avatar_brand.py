"""06/12: anh dai dien Daisy/Ember co dau thuong hieu TrueNest (Khanh: robot khong co gi nhan ra TrueNest).
3 phuong an moi bot, 640x640 (Telegram cat tron) + to xem thu 48 px canh logo TrueNest.
  A: robot doi mai nha cua logo (net mai ^ thay ang-ten)
  B: mat robot nam trong khung nha (mai + tuong), mieng la net to
  C: logo TrueNest (mai + 3 net to) lam hinh chinh, 2 mat robot long vao giua mai va net to dau
Chay: python avatar_brand.py  -> png/182..188
"""
import pathlib
from playwright.sync_api import sync_playwright

import build
import export_brand
import geo_r

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "png"
C = build.C
BOTS = {"daisy": (C["clay"], "#ffffff"), "ember": (C["surface2"], C["clay"])}   # mau da chot: Daisy nen cam net trang, Ember nen kem net cam


def _robot_roof(fg):
    # A: than robot (nhu ROBOT cu), ang-ten thay bang mai ^ cua logo
    return (f'<path d="M13 25 L32 11 L51 25" fill="none" stroke="{fg}" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<rect x="17" y="29" width="30" height="23" rx="6.5" fill="none" stroke="{fg}" stroke-width="4.5"/>'
            f'<path d="M26.5 38v3.5M37.5 38v3.5" stroke="{fg}" stroke-width="4.5" stroke-linecap="round"/>'
            f'<path d="M11 37v6M53 37v6" stroke="{fg}" stroke-width="4.5" stroke-linecap="round"/>')


def _house_face(fg):
    # B: khung nha (mai logo + tuong bo goc), trong la mat robot; mieng = mot net to cong nhu logo
    return (f'<path d="M11 28 L32 12 L53 28" fill="none" stroke="{fg}" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M18 29 V47 Q18 53 24 53 H40 Q46 53 46 47 V29" fill="none" stroke="{fg}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M27 34.5v4M37 34.5v4" stroke="{fg}" stroke-width="4.5" stroke-linecap="round"/>'
            f'<path d="M25.5 45 Q32 47.5 38.5 45" fill="none" stroke="{fg}" stroke-width="4" stroke-linecap="round" opacity=".7"/>')


def _logo_eyes(fg):
    # C: dung hinh logo Rc45 (mai 5,5 + 3 net to 4,5, mo 100/70/45), ha 3 net to 4,5 don vi de cho 2 mat
    logo = geo_r.svg("Rc45").replace("{fg}", fg)
    parts = logo.split("/>")
    roof, nests = parts[0] + "/>", "/>".join(parts[1:])
    return (roof + f'<g transform="translate(0 4.5)">{nests}</g>'
            f'<circle cx="25" cy="26.5" r="3.2" fill="{fg}"/><circle cx="39" cy="26.5" r="3.2" fill="{fg}"/>')


VARIANTS = (("A", "mai-nha", _robot_roof, .80), ("B", "khung-nha", _house_face, .80), ("C", "logo-mat", _logo_eyes, .74))


def svg(bot, draw, scale, size=None):
    bg, fg = BOTS[bot]
    wh = f' width="{size}" height="{size}"' if size else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"{wh} style="display:block"><rect width="64" height="64" fill="{bg}"/>'
            f'<g transform="translate(32 32) scale({scale}) translate(-32 -31)">{draw(fg)}</g></svg>')


def circ(inner, px):
    return f"<div style='width:{px}px;height:{px}px;border-radius:50%;overflow:hidden;flex:none'>{inner}</div>"


def current(bot, size):
    """anh dai dien hien tai (robot cu) de dat canh so."""
    bg, fg = BOTS[bot]
    return (f"<div style='width:{size}px;height:{size}px;border-radius:50%;background:{bg};display:grid;place-items:center;flex:none'>"
            f"<div class='ic' style='width:{size * .56}px;height:{size * .56}px;color:{fg}'>{build.ROBOT}</div></div>")


def logo(size):
    return export_brand.mark_svg(export_brand.BIG, "#ffffff", C["clay"], rx=0, size=size).replace("<svg ", '<svg style="display:block" ', 1)


def sheet():
    row = lambda av, name, msg: (f"<div style='display:flex;gap:10px;align-items:center;padding:7px 12px'>{av}"
                                 f"<div style='min-width:0'><div style='font:600 15px BVP'>{name}</div>"
                                 f"<div style='font:400 14px BVP;color:{C['ink3']};white-space:nowrap'>{msg}</div></div></div>")
    blocks = []
    for key, label, draw, sc in VARIANTS:
        rows = (row(circ(svg("daisy", draw, sc, 48), 48), "Daisy · Trợ lý ảo TrueNest", "Em đã lưu căn Sơn Trà 12tr.")
                + row(circ(svg("ember", draw, sc, 48), 48), "Ember · TrueNest", "2 homes fit your request.")
                + row(circ(logo(48), 48), "TrueNest – Môi giới thử nghiệm", "Nhóm · logo TrueNest"))
        blocks.append(f"<div style='font:700 14px BVP;margin:12px 12px 2px;color:{C['clay']}'>Phương án {key}</div>"
                      f"<div style='background:#fff;border-radius:12px;margin:0 8px'>{rows}</div>")
    now = (row(current("daisy", 48), "Daisy (hiện tại)", "robot, chưa có dấu TrueNest")
           + row(current("ember", 48), "Ember (hiện tại)", "robot, chưa có dấu TrueNest"))
    blocks.append(f"<div style='font:700 14px BVP;margin:12px 12px 2px;color:{C['ink3']}'>Hiện tại</div>"
                  f"<div style='background:#fff;border-radius:12px;margin:0 8px'>{now}</div>")
    tiny = "".join(f"<div style='display:flex;gap:6px;align-items:center'><b style='width:12px'>{k}</b>"
                   f"{circ(svg('daisy', d, s, 20), 20)}{circ(svg('ember', d, s, 20), 20)}{circ(logo(20), 20)}</div>" for k, _, d, s in VARIANTS)
    blocks.append(f"<div style='font:700 14px BVP;margin:12px 12px 6px;color:{C['ink3']}'>Cỡ 20 px (Daisy · Ember · logo)</div>"
                  f"<div style='display:flex;gap:22px;margin:0 14px 14px;font:600 13px BVP'>{tiny}</div>")
    return build.page(390, 940, f"<div style='width:390px;padding:4px 0 2px'>"
                                f"<div style='font:600 13px BVP;color:{C['ink3']};margin:6px 12px'>Danh sách chat: ảnh 48 px cắt tròn, cạnh logo TrueNest</div>"
                      + "".join(blocks) + "</div>")


def main():
    OUT.mkdir(exist_ok=True)
    shots = []
    n = 182
    for bot in ("daisy", "ember"):
        for key, label, draw, sc in VARIANTS:
            shots.append((f"{n}-{bot}-avatar-{key}-{label}", 640, 640, 1,
                          f"<!doctype html><html><head><style>*{{margin:0}}</style></head><body>{svg(bot, draw, sc, 640)}</body></html>"))
            n += 1
    shots.append(("188-avatar-xem-thu-48px", 390, 940, 2, sheet()))
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, w, h, dsf, html in shots:
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dsf)
            src = HERE / "_tmp_av.html"
            src.write_text(html, encoding="utf-8")
            pg.goto(src.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(150)
            pg.screenshot(path=str(OUT / (name + ".png")))
            pg.close()
            print(name)
        b.close()
    (HERE / "_tmp_av.html").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
