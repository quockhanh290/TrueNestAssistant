"""BRAND 05/12: dung mau bo nhan dien (logo, anh dai dien bot, anh gioi thieu bot, og:image, mo phong o xem truoc).

Chay:  python ui/mock-brand-2026-12-05/build.py
Ra:    ui/mock-brand-2026-12-05/png/NN-ten.png, moi man mot anh, dung co that (640x640, 640x360, 1200x630, 390x844).
Mau lay tu bo cl trong webapp/static/v3/tokens.css (chep gia tri o duoi, ten bien ghi kem); phong tu luu trong
webapp/static/v2/fonts/. Day la MAU cho Khanh duyet, chua phai code san pham.
"""
import os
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


# 05/12 vong 2 (Khanh: «Them option di»): 5 phuong an moi, khac han A/B/C. Ve trong o 64x64, {fg} = mau net, {bg} = mau nen.
NEW_MARKS = {
    # D: chu T, thanh ngang la mai nha
    "D": ('<path d="M10 24 H22 L32 14 L42 24 H54" fill="none" stroke="{fg}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
          '<path d="M32 26 V52" stroke="{fg}" stroke-width="7" stroke-linecap="round"/>'),
    # E: chia khoa, dau chia la ngoi nha
    "E": ('<path d="M9 30 L19 21 L29 30 V43 H9 Z" fill="none" stroke="{fg}" stroke-width="5" stroke-linejoin="round"/>'
          '<path d="M29 36 H55 M47 36 V44 M54 36 V42" stroke="{fg}" stroke-width="5" stroke-linecap="round"/>'
          '<circle cx="19" cy="34" r="3" fill="{fg}"/>'),
    # F: khung cua so vom, bon o kinh
    "F": ('<path d="M16 52 V30 A16 16 0 0 1 48 30 V52 Z" fill="none" stroke="{fg}" stroke-width="5" stroke-linejoin="round"/>'
          '<path d="M32 15 V52 M16 34 H48" stroke="{fg}" stroke-width="4.5"/>'),
    # G: ghim vi tri, ruot la ngoi nha
    "G": ('<path d="M32 58 C32 58 51 40 51 26 A19 19 0 0 0 13 26 C13 40 32 58 32 58 Z" fill="{fg}"/>'
          '<path d="M23 28 L32 20 L41 28 V37 H23 Z" fill="{bg}"/>'),
    # vong 3 (Khanh: «To + nha nhung qua trung ko dep»): to ghep nha, KHONG trung, khong cham tron (tranh doc thanh mat nguoi)
    # I: nha (net, chan mo) ngoi trong long to hai vong
    "I": ('<path d="M20 38 V25 L32 15 L44 25 V38" fill="none" stroke="{fg}" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>'
          '<path d="M9 35 Q32 62 55 35" fill="none" stroke="{fg}" stroke-width="5.5" stroke-linecap="round"/>'
          '<path d="M15 44 Q32 56 49 44" fill="none" stroke="{fg}" stroke-width="3.5" stroke-linecap="round" opacity=".6"/>'),
    # J: mai nha la ba net to dan cheo, than nha dac co cua
    "J": ('<path d="M7 31 Q19 15 35 11" fill="none" stroke="{fg}" stroke-width="4.5" stroke-linecap="round"/>'
          '<path d="M57 31 Q45 15 29 11" fill="none" stroke="{fg}" stroke-width="4.5" stroke-linecap="round"/>'
          '<path d="M11 27 Q32 19 53 27" fill="none" stroke="{fg}" stroke-width="3.5" stroke-linecap="round" opacity=".6"/>'
          '<rect x="18" y="31" width="28" height="22" rx="3" fill="{fg}"/><rect x="28" y="40" width="8" height="13" rx="1.5" fill="{bg}"/>'),
    # K: to om phan chan ngoi nha dac (vien mau nen tach net to khoi nha)
    "K": ('<path d="M17 28 L32 14 L47 28 V44 H17 Z" fill="{fg}" stroke="{fg}" stroke-width="2" stroke-linejoin="round"/>'
          '<path d="M8 38 Q32 64 56 38" fill="none" stroke="{bg}" stroke-width="11" stroke-linecap="round"/>'
          '<path d="M8 38 Q32 64 56 38" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round"/>'
          '<path d="M13 41 Q32 50 51 41" fill="none" stroke="{fg}" stroke-width="3" stroke-linecap="round" opacity=".6"/>'),
    # L: ngoi nha ve bang cac net to cong, cheo nhau nhu cong rom
    "L": ('<path d="M10 52 Q9 31 33 12" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round"/>'
          '<path d="M54 52 Q55 31 31 12" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round"/>'
          '<path d="M6 49 Q32 59 58 49" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round"/>'
          '<path d="M15 33 Q32 42 49 33" fill="none" stroke="{fg}" stroke-width="3.5" stroke-linecap="round" opacity=".6"/>'),
    # M: toi gian: mai nha tren ba net to xep tang
    "M": ('<path d="M17 28 L32 15 L47 28" fill="none" stroke="{fg}" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>'
          '<path d="M10 36 Q32 46 54 36" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round"/>'
          '<path d="M14 44 Q32 53 50 44" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round"/>'
          '<path d="M20 51 Q32 57 44 51" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round"/>'),
    # vong 4: di sau vao K, cung "ho" voi robot Daisy (khoi dac, goc bo). Ka..Ke
    # Ka: nha dac, cua khoet, to MOT net cong nhu cai bat
    "Ka": ('<path d="M18 30 L32 17 L46 30 V43 H18 Z" fill="{fg}" stroke="{fg}" stroke-width="4" stroke-linejoin="round"/>'
           '<rect x="28" y="32" width="8" height="12" rx="2.5" fill="{bg}"/>'
           '<path d="M9 39 Q32 64 55 39" fill="none" stroke="{bg}" stroke-width="11" stroke-linecap="round"/>'
           '<path d="M9 39 Q32 64 55 39" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round"/>'),
    # Kb: to hai net dan nhe, day mong khac nhau
    "Kb": ('<path d="M18 30 L32 17 L46 30 V43 H18 Z" fill="{fg}" stroke="{fg}" stroke-width="4" stroke-linejoin="round"/>'
           '<rect x="28" y="32" width="8" height="12" rx="2.5" fill="{bg}"/>'
           '<path d="M8 38 Q32 64 56 38" fill="none" stroke="{bg}" stroke-width="12" stroke-linecap="round"/>'
           '<path d="M8 38 Q32 64 56 38" fill="none" stroke="{fg}" stroke-width="6.5" stroke-linecap="round"/>'
           '<path d="M11 50 Q30 41 55 46" fill="none" stroke="{bg}" stroke-width="7" stroke-linecap="round"/>'
           '<path d="M11 50 Q30 41 55 46" fill="none" stroke="{fg}" stroke-width="3" stroke-linecap="round"/>'),
    # Kc: mai bo tron cung kieu dau robot Daisy
    "Kc": ('<path d="M16 32 Q16 28 19.5 25.2 L28.5 18 Q32 15.2 35.5 18 L44.5 25.2 Q48 28 48 32 V40 Q48 44 44 44 H20 Q16 44 16 40 Z" fill="{fg}"/>'
           '<rect x="28" y="32" width="8" height="12" rx="4" fill="{bg}"/>'
           '<path d="M9 40 Q32 64 55 40" fill="none" stroke="{bg}" stroke-width="11" stroke-linecap="round"/>'
           '<path d="M9 40 Q32 64 55 40" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round"/>'),
    # Kd: khoang am trong nha la chu T
    "Kd": ('<path d="M17 30 L32 16 L47 30 V44 H17 Z" fill="{fg}" stroke="{fg}" stroke-width="4" stroke-linejoin="round"/>'
           '<rect x="23" y="28" width="18" height="5" rx="2" fill="{bg}"/><rect x="29.5" y="28" width="5" height="17" rx="2" fill="{bg}"/>'
           '<path d="M9 40 Q32 64 55 40" fill="none" stroke="{bg}" stroke-width="11" stroke-linecap="round"/>'
           '<path d="M9 40 Q32 64 55 40" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round"/>'),
    # vong 5 (Khanh: «Ka nhung phan canh duoi lam tron thi sao?»): Ka, day to bo tron. Kf = bo vua, Kg = bo nhieu
    "Kf": ('<path d="M18 30 L32 17 L46 30 V43 H18 Z" fill="{fg}" stroke="{fg}" stroke-width="4" stroke-linejoin="round"/>'
           '<rect x="28" y="32" width="8" height="12" rx="2.5" fill="{bg}"/>'
           '<path d="M9 39 C11 58 53 58 55 39" fill="none" stroke="{bg}" stroke-width="11" stroke-linecap="round"/>'
           '<path d="M9 39 C11 58 53 58 55 39" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round"/>'),
    "Kg": ('<path d="M18 30 L32 17 L46 30 V43 H18 Z" fill="{fg}" stroke="{fg}" stroke-width="4" stroke-linejoin="round"/>'
           '<rect x="28" y="32" width="8" height="12" rx="2.5" fill="{bg}"/>'
           '<path d="M9 37 C8 61 56 61 55 37" fill="none" stroke="{bg}" stroke-width="11" stroke-linecap="round"/>'
           '<path d="M9 37 C8 61 56 61 55 37" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round"/>'),
    # vong 6 (Khanh: «Them 1 vong nua theo huong khac»): huong "tro ly trong chat", khong con nha + to hinh bat
    # Na: bong bong chat, ruot la ngoi nha khoet rong
    "Na": ('<path d="M18 11 H46 Q54 11 54 19 V37 Q54 45 46 45 H27 L17 53 V45 Q10 44 10 37 V19 Q10 11 18 11 Z" fill="{fg}"/>'
           '<path d="M22 33 L32 23.5 L42 33 V39 H22 Z" fill="{bg}" stroke="{bg}" stroke-width="2" stroke-linejoin="round"/>'),
    # Nb: nha-robot cung ho Daisy: nha bo goc, ang-ten tren dinh, mat la hai khe doc nhu Daisy
    "Nb": ('<path d="M14 33 Q14 29 17.5 26.2 L28.5 17.6 Q32 15 35.5 17.6 L46.5 26.2 Q50 29 50 33 V48 Q50 53 45 53 H19 Q14 53 14 48 Z" fill="{fg}"/>'
           '<path d="M32 15 V9" stroke="{fg}" stroke-width="4" stroke-linecap="round"/><circle cx="32" cy="7" r="3.5" fill="{fg}"/>'
           '<rect x="23" y="35" width="5" height="9" rx="2.5" fill="{bg}"/><rect x="36" y="35" width="5" height="9" rx="2.5" fill="{bg}"/>'),
    # Nc: to nhin tu tren xuong: hai vong cung xoay (cong rom), ngoi nha nho o giua
    "Nc": ('<path d="M36.0 9.3 A23 23 0 0 1 54.5 36.8 M49.6 46.8 A23 23 0 0 1 16.6 49.1 M10.4 39.9 A23 23 0 0 1 24.9 10.1" fill="none" stroke="{fg}" stroke-width="5.5" stroke-linecap="round"/><path d="M47.0 26.5 A16 16 0 0 1 40.0 45.9 M29.2 47.8 A16 16 0 0 1 16.0 32.0 M19.7 21.7 A16 16 0 0 1 40.0 18.1" fill="none" stroke="{fg}" stroke-width="3.5" stroke-linecap="round" opacity=".7"/><path d="M25 34 L32 27.5 L39 34 V39.5 H25 Z" fill="{fg}" stroke="{fg}" stroke-width="2" stroke-linejoin="round"/>'),
    # Nd: ngoi nha ve mot net lien, cua la chu n (Nest)
    "Nd": ('<path d="M13 52 V30 L32 13 L51 30 V52" fill="none" stroke="{fg}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>'
           '<path d="M24 52 V41 Q24 33 32 33 Q40 33 40 41 V52" fill="none" stroke="{fg}" stroke-width="6.5" stroke-linecap="round"/>'),
    # vong 9 (Khanh: «Thu them cac options cho huong M»): bien the cua M (mai + to ba net)
    "Ma": '<path d="M15 27 L32 13 L49 27" fill="none" stroke="{fg}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><path d="M10 35 Q32 46 54 35" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/><path d="M15 44 Q32 54 49 44" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/><path d="M21 52.5 Q32 58.5 43 52.5" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>',
    "Mb": '<path d="M16 28 L32 14 L48 28" fill="none" stroke="{fg}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M9 38 Q32 50 55 38" fill="none" stroke="{fg}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M17 48.5 Q32 57 47 48.5" fill="none" stroke="{fg}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>',
    "Mc": '<path d="M8 22 Q32 36 56 22" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/><path d="M13 33 Q32 46 51 33" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/><path d="M19 44 Q32 54 45 44" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>',
    "Md": '<path d="M23 28 L32 19.5 L41 28 V33 H23 Z" fill="{fg}" stroke="{fg}" stroke-width="3" stroke-linejoin="round"/><path d="M10 37 Q32 47 54 37" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><path d="M14 45 Q32 54 50 45" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><path d="M20 52 Q32 57.5 44 52" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>',
    "Me": '<path d="M17 28 L32 15 L47 28" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="butt" stroke-linejoin="miter"/><path d="M10 36 Q32 46 54 36" fill="none" stroke="{fg}" stroke-width="5.5" stroke-linecap="butt" stroke-linejoin="round"/><path d="M14 44 Q32 53 50 44" fill="none" stroke="{fg}" stroke-width="5.5" stroke-linecap="butt" stroke-linejoin="round"/><path d="M20 51 Q32 57 44 51" fill="none" stroke="{fg}" stroke-width="5.5" stroke-linecap="butt" stroke-linejoin="round"/>',
    # vong 10 (Khanh: «Sao 3 duong o duoi dinh nhau vay? Lam mo dan dc ko?»): khe tach >= 1 px o 16 px (do bang measure_m.py)
    "Mf": '<path d="M19 24 L32 12 L45 24" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><path d="M10 30 Q32 36 54 30" fill="none" stroke="{fg}" stroke-width="4" stroke-linecap="round"/><path d="M15 40 Q32 46 49 40" fill="none" stroke="{fg}" stroke-width="4" stroke-linecap="round" opacity="0.7"/><path d="M20 50 Q32 56 44 50" fill="none" stroke="{fg}" stroke-width="4" stroke-linecap="round" opacity="0.45"/>',
    "Mg": '<path d="M19 24 L32 12 L45 24" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><path d="M10 30 Q32 36 54 30" fill="none" stroke="{fg}" stroke-width="4" stroke-linecap="round" opacity="0.45"/><path d="M15 40 Q32 46 49 40" fill="none" stroke="{fg}" stroke-width="4" stroke-linecap="round" opacity="0.7"/><path d="M20 50 Q32 56 44 50" fill="none" stroke="{fg}" stroke-width="4" stroke-linecap="round"/>',
    "Mh": '<path d="M19 24 L32 12 L45 24" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><path d="M10 30 Q32 36 54 30" fill="none" stroke="{fg}" stroke-width="5" stroke-linecap="round"/><path d="M15 40 Q32 46 49 40" fill="none" stroke="{fg}" stroke-width="4" stroke-linecap="round"/><path d="M20 50 Q32 56 44 50" fill="none" stroke="{fg}" stroke-width="3" stroke-linecap="round"/>',
}


def _m_roof(top, base, hw, rw, y1, dy, w, sag, ops=(1, .7, .45)):
    """Vong 11: Mf voi mai to hon. Hinh hoc do bang luoi tim, moi khe >= 1 px o 16 px (xem README 2k)."""
    out = '<path d="M%g %g L32 %g L%g %g" fill="none" stroke="{fg}" stroke-width="%g" stroke-linecap="round" stroke-linejoin="round"/>' % (32 - hw, base, top, 32 + hw, base, rw)
    for i, (a, b) in enumerate(((10, 54), (15, 49), (20, 44))):
        y = y1 + i * dy
        op = '' if ops[i] == 1 else ' opacity="%g"' % ops[i]
        out += '<path d="M%g %g Q32 %g %g %g" fill="none" stroke="{fg}" stroke-width="%g" stroke-linecap="round"%s/>' % (a, y, y + sag, b, y, w, op)
    return out


NEW_MARKS.update({
    "Mi": _m_roof(7, 28, 20, 5, 36.5, 10, 3.4, 5),
    "Mj": _m_roof(5, 28, 22, 5, 36.5, 9.5, 3.4, 5),
    "Mk": _m_roof(6, 31, 15, 6, 38.5, 9, 3.4, 5),
    "Ms": _m_roof(7, 28, 20, 5, 36.5, 10, 3.4, 5, (1, .82, .64)),
    # Ke: don sac, khong dua vao mau nen: cua va khe tach la lo thung that (mask), dung tren anh
    "Ke": ('<mask id="ke-m"><rect width="64" height="64" fill="white"/><rect x="28" y="30" width="8" height="12" rx="2.5" fill="black"/></mask>'
           '<path d="M18 29 L32 16 L46 29 V41 H18 Z" fill="{fg}" stroke="{fg}" stroke-width="4" stroke-linejoin="round" mask="url(#ke-m)"/>'
           '<path d="M8 44 Q32 66 56 44" fill="none" stroke="{fg}" stroke-width="6" stroke-linecap="round"/>'),
    # H: chi chu, o nho ghi "tn"
    "H": '<text x="32" y="43" text-anchor="middle" font-family="SG" font-weight="700" font-size="34" letter-spacing="-1.5" fill="{fg}">tn</text>',
})


# vong 12 (Khanh: Mi/Mj/Mk «Ko dep»: mai va to khong hai hoa, net qua manh): ba he hinh hoc R trong geo_r.py
import geo_r  # noqa: E402
NEW_MARKS.update({k: geo_r.svg(k) for k in geo_r.VARIANTS})


# 05/12 vong 2 (Khanh: «Cho them cac option robot khac»): cac kieu robot, khung 24x24, {bg} = mau nen de khoet mat.
_S = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ROBOTS = {
    "dau-tron": _S % ('<circle cx="12" cy="13.5" r="7.5"/><path d="M12 6V3.6"/><circle cx="12" cy="2.6" r="1.1" fill="currentColor"/>'
                      '<circle cx="9.3" cy="12.8" r="1.3" fill="currentColor" stroke="none"/><circle cx="14.7" cy="12.8" r="1.3" fill="currentColor" stroke="none"/>'
                      '<path d="M9.6 16.4 Q12 18.2 14.4 16.4"/>'),
    "man-hinh": _S % ('<rect x="2.5" y="6.5" width="19" height="13" rx="3.5"/><rect x="5.5" y="9.5" width="13" height="7" rx="2" fill="currentColor" stroke="none"/>'
                      '<path d="M8 6.5 6 3.5M16 6.5l2-3"/><path d="M9.5 12v2M14.5 12v2" stroke="{bg}" stroke-width="2.2"/>'),
    "khoi": ('<svg viewBox="0 0 24 24"><rect x="3" y="7" width="18" height="14" rx="4.5" fill="currentColor"/>'
             '<rect x="10.8" y="3" width="2.4" height="4.5" rx="1" fill="currentColor"/><circle cx="12" cy="2.8" r="1.8" fill="currentColor"/>'
             '<rect x="6.5" y="11" width="3.6" height="4.6" rx="1.8" fill="{bg}"/><rect x="13.9" y="11" width="3.6" height="4.6" rx="1.8" fill="{bg}"/>'
             '<rect x="1" y="12" width="2.4" height="5" rx="1.2" fill="currentColor"/><rect x="20.6" y="12" width="2.4" height="5" rx="1.2" fill="currentColor"/></svg>'),
    "net-don": _S % ('<rect x="4" y="8" width="16" height="11" rx="5.5"/><path d="M12 8V4.5"/>'
                     '<circle cx="9" cy="13.5" r="1.4" fill="currentColor" stroke="none"/><circle cx="15" cy="13.5" r="1.4" fill="currentColor" stroke="none"/>'),
    # Ember: robot dau tron, dau ang-ten la ngon lua nho
    "ember-ang-ten-lua": _S % ('<circle cx="12" cy="14.5" r="7"/><path d="M12 7.5V5.8"/>'
                               '<path d="M12 5.6c-1.5 0-2.3-1-2.3-2.1 0-1.2 1-1.8 1.6-3 .5 1 2.9 1.8 2.9 3 0 1.1-.8 2.1-2.2 2.1z" fill="currentColor" stroke="none"/>'
                               '<circle cx="9.5" cy="14" r="1.3" fill="currentColor" stroke="none"/><circle cx="14.5" cy="14" r="1.3" fill="currentColor" stroke="none"/>'
                               '<path d="M9.8 17.3 Q12 18.9 14.2 17.3"/>'),
    # Ember: robot khoi, mat la hai ngon lua nho
    "ember-khoi-mat-lua": ('<svg viewBox="0 0 24 24"><rect x="3" y="6" width="18" height="15" rx="5" fill="currentColor"/>'
                           '<rect x="10.8" y="2.5" width="2.4" height="4" rx="1" fill="currentColor"/>'
                           '<path d="M8.6 16.4c-1.4 0-2.2-.9-2.2-2 0-1.4 1.3-2 1.9-3.6.6 1.1 2.5 2.1 2.5 3.6 0 1.1-.8 2-2.2 2z" fill="{bg}"/>'
                           '<path d="M15.4 16.4c-1.4 0-2.2-.9-2.2-2 0-1.4 1.3-2 1.9-3.6.6 1.1 2.5 2.1 2.5 3.6 0 1.1-.8 2-2.2 2z" fill="{bg}"/></svg>'),
}


# vong 3 (Khanh: Ember «Them option di»): nen muc + net cam nhat, de khac Daisy (nen cam) ngay o 20 px
_F = lambda d: '<path d="%s" fill="currentColor" stroke="none"/>' % d
EMBER_NEW = {
    "36-ember-lua-don": ("Ember · lửa đặc đơn giản", '<svg viewBox="0 0 24 24">' + _F(
        "M12 22c-4 0-7-2.8-7-6.6 0-3.3 2.2-5.4 3.6-7.3.4 1.6 1.4 2.6 2.4 3 0-3.5 1.5-6.6 4-9.1.3 3 2.2 5 3.6 7 1.1 1.6 1.4 3.2 1.4 4.7C20 19 16.4 22 12 22z") + "</svg>"),
    "37-ember-lua-net-doi": ("Ember · lửa nét đôi", _S % (
        '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.07-2.14-.22-4.05 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.15.43-2.29 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>'
        '<path d="M12 19c-1.7 0-3-1.2-3-2.8 0-1.6 1.2-2.4 2-4 .9 1.5 4 2.5 4 4 0 1.6-1.3 2.8-3 2.8z"/>')),
    "38-ember-nha-than-hong": ("Ember · nhà có than hồng", _S % (
        '<path d="M3 11 12 3.5 21 11v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z"/>'
        + _F("M12 19.2c-1.9 0-3.2-1.3-3.2-3 0-1.8 1.4-2.7 2.2-4.6 1 1.7 4.2 2.8 4.2 4.6 0 1.7-1.3 3-3.2 3z"))),
    "39-ember-robot-cung-ho-daisy": ("Ember · robot họ Daisy, ăng-ten lửa", _S % (
        '<rect x="4" y="9" width="16" height="11" rx="3"/><path d="M12 9V7.2M9 14v1M15 14v1M2 14v3M22 14v3"/>'
        + _F("M12 6.8c-1.4 0-2.2-.9-2.2-2 0-1.2 1-1.8 1.6-3.3.5 1.1 2.8 1.9 2.8 3.3 0 1.1-.8 2-2.2 2z"))),
    "40-ember-ngon-nen": ("Ember · ngọn nến", _S % (
        '<rect x="8.5" y="11.5" width="7" height="9.5" rx="1.2"/><path d="M12 11.5V9.8M5.5 21h13"/>'
        + _F("M12 8.6c-1.3 0-2-.8-2-1.8 0-1.2 1-1.8 1.5-3.3.5 1.1 2.5 1.9 2.5 3.3 0 1-.7 1.8-2 1.8z"))),
}


def logo_compare(kinds=("A", "I", "J", "K", "L", "M"), head="SO SÁNH LOGO TỔ + NHÀ · vòng 3, không có trứng", ref="A"):
    cols = ""
    for k in kinds:
        circ = lambda px: ("<div style='width:%dpx;height:%dpx;border-radius:50%%;background:%s;display:grid;place-items:center'>%s</div>"
                           % (px, px, C["clay"], mark(k, int(px * .74), "#fff")))
        lab = {"K": "K gốc (vòng 3)", "A": "A (vòng 1, có trứng)", "Ka": "Ka gốc (vòng 4)", "M": "M gốc (vòng 3)", "Mf": "Mf gốc", "Mf0": "Mf gốc"}[ref] if k == ref else {"Kf": "Ka bo vừa (Kf)", "Kg": "Ka bo nhiều (Kg)", "Mi": "Mi · mái 46 %", "Mj": "Mj · mái rộng 49 %", "Mk": "Mk · mái cao 54 %", "Ms": "Ms · bản cỡ nhỏ", "Ra+Ra1": "Ra · khối tròn", "Rb+Rb1": "Rb · cùng góc", "Rc+Rc1": "Rc · cạnh xiên chung", "Ra45": "Ra · tổ 4,5", "Ra40": "Ra · tổ 4", "Rb45": "Rb · tổ 4,5", "Rb40": "Rb · tổ 4", "Rc45": "Rc · tổ 4,5", "Rc40": "Rc · tổ 4", "Rc45+Rc45s": "Rc chốt · lề cũ", "RcF+RcFs": "Rc · lề Mf · F", "RcT+RcTs": "Rc · lề Mf · T"}.get(k, "Phương án " + k)
        cols += f"""<div style='display:flex;flex-direction:column;align-items:center;gap:16px;padding:22px 0;border-left:1px solid {C["line"]}'>
          <div style='font:600 17px BVP;color:{C["ink3"] if k == ref else C["ink"]}'>{lab}</div>{mark(k, 112, "#fff", C["clay"])}
          <div style='display:flex;gap:14px;align-items:flex-end'>{mark(k, 64, "#fff", C["clay"])}{mark(k, 32, "#fff", C["clay"])}{mark(k, 16, "#fff", C["clay"])}</div>
          <div style='display:flex;gap:12px;align-items:center;background:#fff;border-radius:12px;padding:10px 14px'>{circ(54)}{circ(28)}{circ(20)}</div>
          <div style='background:{C["bg_d"]};border-radius:12px;padding:10px 14px;display:flex;gap:12px;align-items:flex-end'>{mark(k, 32, C["on_clay_d"], C["clay_d"])}{mark(k, 16, C["on_clay_d"], C["clay_d"])}</div></div>"""
    return page(1200, 630, f"""<div style='padding:26px 30px 0'><div class='mono' style='font-size:15px;color:{C["clay"]};letter-spacing:.08em'>{head}</div>
      <div style='font:400 15px BVP;color:{C["ink2"]};margin-top:6px'>Mỗi cột: icon 112 px · favicon 64, 32 và 16 px · ảnh tròn chat 54/28/20 px · favicon nền tối.</div></div>
      <div style='display:grid;grid-template-columns:repeat(6,1fr);margin-top:14px'>{cols}</div>""")


def ember_compare():
    daisy = ("Daisy · đã chốt (robot landing)", (ROBOT, C["clay"], "#ffffff"))
    opts = [("Ember · ngọn lửa (05)", AV["ember"]),
            ("Ember · robot ăng-ten lửa (26)", (ROBOT_AV["e2"][2], ROBOT_AV["e2"][3], ROBOT_AV["e2"][4])),
            ("Ember · robot khối mắt lửa (27)", (ROBOT_AV["e3"][2], ROBOT_AV["e3"][3], ROBOT_AV["e3"][4]))] + \
           [("%s (%s)" % (lab, f[:2]), (ic, C["ink"], C["clay_d"])) for f, (lab, ic) in EMBER_NEW.items()]
    row = lambda lab, a, hl: f"""<div style='display:flex;gap:12px;padding:6px 14px;align-items:center;{"background:" + C["bg"] if hl else ""}'>{avatar_html_small(*a, 50)}
      <div style='flex:1;min-width:0;border-bottom:1px solid #e6e6e6;padding-bottom:8px;display:flex;justify-content:space-between;align-items:center'>
       <b style='font:600 14px BVP'>{lab}</b><div style='display:flex;gap:8px;align-items:center'>{avatar_html_small(*daisy[1], 20)}{avatar_html_small(*a, 20)}</div></div></div>"""
    rows = row(*daisy, True) + "".join(row(lab, a, False) for lab, a in opts)
    return page(390, 844, f"""<div style='background:#fff;height:844px'>
     <div style='padding:46px 16px 8px;font:600 20px BVP;text-align:center;border-bottom:1px solid #eee'>Chats</div>{rows}
     <div style='margin:10px 16px 0;font-size:12px;line-height:1.45;color:#707070'>Cột phải: Daisy đã chốt và phương án Ember đặt cạnh nhau ở 20 px (cỡ nhắc tên, thông báo).</div></div>""")


# ------------------------------------------------------------------ vong 4
K_VARIANTS = ["Ka", "Kb", "Kc", "Kd", "Ke"]


def lockups(kinds=("K", "Ka", "Kb", "Kc", "Kd", "Ke")):
    def lock(k, dark):
        fg, bg, ink = (C["on_clay_d"], C["clay_d"], C["ink_d"]) if dark else ("#fff", C["clay"], C["ink"])
        return (f"<div style='display:flex;align-items:center;gap:12px'>{mark(k, 46, fg, bg)}"
                f"<span style='font:600 32px BVP;letter-spacing:-.02em;color:{ink}'>TrueNest</span></div>")
    rows = "".join(f"""<div style='display:grid;grid-template-columns:70px 1fr 1fr;align-items:center;border-top:1px solid {C["line"]}'>
       <div class='mono' style='font-size:15px;color:{C["ink3"]};padding-left:30px'>{k}</div>
       <div style='padding:14px 30px'>{lock(k, False)}</div>
       <div style='padding:14px 30px;background:{C["bg_d"]}'>{lock(k, True)}</div></div>""" for k in kinds)
    return page(1200, 630, f"""<div style='padding:24px 30px 14px'><div class='mono' style='font-size:15px;color:{C["clay"]};letter-spacing:.08em'>LOGO + CHỮ NGANG · đầu landing · nền sáng / nền tối</div></div>{rows}""")


def ke_on_photos():
    tiles = [("living-01.jpg", "#ffffff"), ("pool-02.jpg", "#ffffff"), ("kitchen-03.jpg", C["ink"]), ("bedroom-02.jpg", C["clay"])]
    cells = "".join(f"""<div style='border-radius:16px;background:url({img(p)}) center/cover;display:flex;align-items:flex-end;padding:20px;gap:12px'>
        {mark("Ke", 64, col)}<span style='font:600 34px BVP;color:{col};letter-spacing:-.02em'>TrueNest</span></div>""" for p, col in tiles)
    return page(1200, 630, f"""<div style='padding:24px 30px 0'><div class='mono' style='font-size:15px;color:{C["clay"]};letter-spacing:.08em'>PHƯƠNG ÁN Ke · ĐƠN SẮC TRÊN NỀN ẢNH</div>
      <div style='font:400 15px BVP;color:{C["ink2"]};margin-top:6px'>Cửa và khe giữa nhà với tổ là lỗ thủng thật (thấy ảnh xuyên qua), không vẽ bằng màu nền, nên đặt được lên ảnh căn, ảnh og.</div></div>
      <div style='display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;gap:14px;padding:16px 30px 30px;height:540px'>{cells}</div>""")


# Ember vong 4: BAT BUOC la robot, khac Daisy (dau vuong bo, net) bang HINH: dau tron/giot lua/vom, mat khac, dinh dau la ngon lua
FLAME_TIP = "M12 7c-1.5 0-2.4-1-2.4-2.2 0-1.3 1.1-2 1.8-3.6.6 1.2 3 2.1 3 3.6C14.4 6 13.5 7 12 7z"
EMBER_BOT = {
    "50-ember-bot-dau-tron-mat-cuoi": ("Ember bot · đầu tròn, mắt cười, đỉnh lửa", _S % (
        '<circle cx="12" cy="14.6" r="7.2"/>' + _F(FLAME_TIP) +
        '<path d="M8.6 14.2q1.2-1.6 2.4 0M13 14.2q1.2-1.6 2.4 0"/><path d="M10 17.6q2 1.2 4 0"/>')),
    "51-ember-bot-dau-giot-lua": ("Ember bot · đầu hình giọt lửa", _S % (
        '<path d="M12 2.5c2.6 3 6.8 6.6 6.8 11.6a6.8 6.8 0 0 1-13.6 0C5.2 9.1 9.4 5.5 12 2.5z"/>'
        '<circle cx="9.6" cy="14.4" r="1.4" fill="currentColor" stroke="none"/><circle cx="14.4" cy="14.4" r="1.4" fill="currentColor" stroke="none"/>'
        '<path d="M10.2 18q1.8 1 3.6 0"/>')),
    "52-ember-bot-dau-vom-mat-kinh": ("Ember bot · đầu vòm, mắt kính ngang", _S % (
        '<path d="M4.5 20.5v-6a7.5 7.5 0 0 1 15 0v6z"/>' + _F(FLAME_TIP) +
        '<rect x="7.5" y="13" width="9" height="3.4" rx="1.7" fill="currentColor" stroke="none"/>')),
    "53-ember-bot-khoi-tron-mat-lua": ("Ember bot · khối tròn đặc, mắt lửa", (
        '<svg viewBox="0 0 24 24"><circle cx="12" cy="14.4" r="7.8" fill="currentColor"/>'
        '<path d="' + FLAME_TIP + '" fill="currentColor"/>'
        '<path d="M9.2 16.6c-1.2 0-1.9-.8-1.9-1.7 0-1.2 1.1-1.7 1.6-3.1.5 1 2.2 1.8 2.2 3.1 0 .9-.7 1.7-1.9 1.7z" fill="{bg}"/>'
        '<path d="M14.8 16.6c-1.2 0-1.9-.8-1.9-1.7 0-1.2 1.1-1.7 1.6-3.1.5 1 2.2 1.8 2.2 3.1 0 .9-.7 1.7-1.9 1.7z" fill="{bg}"/></svg>')),
}


_BODY = '<rect x="4" y="8" width="16" height="12" rx="3"/><path d="M12 8V5M9 13v1M15 13v1M2 13v3M22 13v3"/>'
_TIP = "M12 5.2c-1.5 0-2.4-1-2.4-2.2 0-1.3 1.1-2 1.8-3.4.6 1.2 3 2 3 3.4 0 1.2-.9 2.2-2.4 2.2z"
EMBER_DAISY = {
    "60-ember-kieu-daisy-ang-ten-lua": ("Ember · như Daisy, ăng-ten là ngọn lửa, nền mực", _S % (_BODY + _F(_TIP))),
    "61-ember-kieu-daisy-than-hong": ("Ember · như Daisy, đầu ăng-ten là than hồng đặc, nền mực", _S % (
        _BODY + '<circle cx="12" cy="3.5" r="3.4" fill="currentColor" opacity=".28" stroke="none"/><circle cx="12" cy="3.5" r="1.9" fill="currentColor" stroke="none"/>')),
    "62-ember-kieu-daisy-nen-kem": ("Ember · như Daisy, ăng-ten lửa, nền kem nét cam", _S % (_BODY + _F(_TIP))),
}
# vong 14 (Khanh: «Logo icon ember co lam ngon lua co 2 mat dc ko?»): ngon lua tron day, khong xoan trong, de cho hai mat
_FL = ("M12 2.5c.6 3.1 2.6 4.9 4.4 6.8 1.6 1.7 2.6 3.6 2.6 5.7a7 7 0 0 1-14 0c0-2.2 1-3.9 2.2-5.1"
       ".3 1.4 1 2.3 2 2.7-.3-3.6.9-7.3 2.8-10.1z")
_DOTS = '<circle cx="9.6" cy="16" r="1.35" fill="currentColor" stroke="none"/><circle cx="14.4" cy="16" r="1.35" fill="currentColor" stroke="none"/>'
EMBER_EYES = {
    "119-ember-lua-net-mat-cham": ("Ember · lửa nét, 2 mắt chấm", _S % ('<path d="%s"/>' % _FL + _DOTS)),
    "120-ember-lua-dac-mat-khoet": ("Ember · lửa đặc, 2 mắt khoét", '<svg viewBox="0 0 24 24">' + _F(_FL) +
        '<rect x="8.5" y="14.2" width="2.2" height="3.4" rx="1.1" fill="{bg}"/><rect x="13.3" y="14.2" width="2.2" height="3.4" rx="1.1" fill="{bg}"/></svg>'),
    "121-ember-lua-net-mat-vach": ("Ember · lửa nét, mắt vạch như Daisy", _S % ('<path d="%s"/><path d="M9.8 15v1.4M14.2 15v1.4"/>' % _FL)),
    "122-ember-lua-net-mat-cuoi": ("Ember · lửa nét, 2 mắt + miệng cười", _S % ('<path d="%s"/>' % _FL +
        _DOTS.replace('cy="16"', 'cy="14.8"') + '<path d="M10.3 18.2q1.7 1.1 3.4 0"/>')),
}
# Khanh chot Ember moi 06/12: 121 (lua net, mat vach nhu Daisy), thay robot 62/65
EMBER_CHOT = EMBER_EYES["121-ember-lua-net-mat-vach"][1]
# Khanh doi lai 06/12: «Nhin lai lai thay ngon lua ko dep roi, dung chung icon robot voi Daisy di, nhung nen khac»
# -> Ember = dung robot Daisy, nen kem (surface2) net cam; Daisy giu nen cam net trang
EMBER_CHOT = ROBOT
EMBER_DAISY_COLORS = {"60": (C["ink"], C["clay_d"]), "61": (C["ink"], C["clay_d"]), "62": (C["surface2"], C["clay"]),
                      **{k: (C["surface2"], C["clay"]) for k in ("119", "120", "121", "122")}}


def ember_bot_compare(bots=None, note_style=False):
    bots = bots or EMBER_BOT
    daisy = (ROBOT, C["clay"], "#ffffff")
    head = f"""<div style='display:flex;gap:12px;padding:8px 14px;align-items:center;background:{C["bg"]}'>{avatar_html_small(*daisy, 54)}
      <div style='flex:1'><b style='font:600 15px BVP'>Daisy · đã chốt</b></div>{avatar_html_small(*daisy, 28)}{avatar_html_small(*daisy, 20)}</div>"""
    rows = ""
    for f, (lab, ic) in bots.items():
        ebg, efg = EMBER_DAISY_COLORS.get(f.split("-")[0], (C["surface2"], C["clay"]))
        e = (ic.replace("{bg}", ebg), ebg, efg)
        same = (ic.replace("{bg}", C["clay"]), C["clay"], "#ffffff")  # cung nen voi Daisy: chi con hinh de phan biet
        rows += f"""<div style='display:flex;gap:10px;padding:8px 14px;align-items:center;border-bottom:1px solid #eee'>{avatar_html_small(*e, 54)}
          <div style='flex:1;min-width:0'><b style='font:600 13.5px BVP'>{lab} ({f.split("-")[0]})</b>
           <div style='display:flex;gap:7px;align-items:center;margin-top:6px'>{avatar_html_small(*e, 28)}{avatar_html_small(*e, 20)}
            <span style='width:1px;height:20px;background:#ddd;margin:0 3px'></span>
            <span class='mono' style='font-size:10.5px;color:#888'>cùng nền Daisy:</span>{avatar_html_small(*daisy, 20)}{avatar_html_small(*same, 20)}</div></div></div>"""
    return page(390, 844, f"""<div style='background:#fff;height:844px'>
     <div style='padding:46px 16px 8px;font:600 20px BVP;text-align:center;border-bottom:1px solid #eee'>Chats</div>{head}{rows}
     <div style='margin:12px 16px 0;font-size:12px;line-height:1.45;color:#707070'>Mỗi kiểu Ember: 54 / 28 / 20 px trên nền của nó. Sau vạch: Daisy và Ember đặt CÙNG nền cam ở 20 px, để thấy hai bot vẫn khác nhau bằng hình chứ không chỉ bằng màu.</div></div>""")


def robot(key, bg):
    return ROBOTS[key].replace("{bg}", bg)


ROBOT_AV = {  # (ten tep, nhan, icon, nen, net)
    "d2": ("22-daisy-robot-2-dau-tron", "Daisy · đầu tròn", robot("dau-tron", C["clay"]), C["clay"], "#ffffff"),
    "d3": ("23-daisy-robot-3-man-hinh", "Daisy · mắt màn hình", robot("man-hinh", C["clay"]), C["clay"], "#ffffff"),
    "d4": ("24-daisy-robot-4-khoi", "Daisy · khối đặc", robot("khoi", C["clay"]), C["clay"], "#ffffff"),
    "d5": ("25-daisy-robot-5-net-don", "Daisy · nét đơn giản", robot("net-don", C["clay"]), C["clay"], "#ffffff"),
    "e2": ("26-ember-robot-ang-ten-lua", "Ember · robot ăng-ten lửa", robot("ember-ang-ten-lua", C["ink"]), C["ink"], C["clay_d"]),
    "e3": ("27-ember-robot-khoi-mat-lua", "Ember · robot khối, mắt lửa", robot("ember-khoi-mat-lua", C["clay_d"]), C["clay_d"], C["on_clay_d"]),
}


def mark(kind, size, fg, bg=None):
    """Ba phuong an dau logo. kind: A (mai nha + to), B (nha ngu giac, tien hoa tu o vuong hien tai), C (vong to + trung)."""
    if "+" in kind:  # vong 12: "Ra+Ra1" = ban lon tu 33 px tro len, ban co nho tu 32 px tro xuong
        big, small = kind.split("+")
        return mark(small if size <= 32 else big, size, fg, bg)
    if kind == "A":
        inner = ('<path d="M14 30 L32 15 L50 30" fill="none" stroke="%s" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
                 '<path d="M15 37 Q32 56 49 37" fill="none" stroke="%s" stroke-width="6" stroke-linecap="round"/>'
                 '<circle cx="32" cy="38" r="5" fill="%s"/>') % (fg, fg, fg)
        box = '<rect width="64" height="64" rx="16" fill="%s"/>' % bg if bg else ""
    elif kind == "B":
        inner = '<path d="M32 8 L56 26 L56 54 Q56 58 52 58 L12 58 Q8 58 8 54 L8 26 Z" fill="%s"/>' % fg
        box = ""
    elif kind in NEW_MARKS:
        inner = NEW_MARKS[kind].replace("{fg}", fg).replace("{bg}", bg or C["clay"])
        box = '<rect width="64" height="64" rx="16" fill="%s"/>' % bg if bg else ""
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
    circ = lambda px: ("<div style='width:%dpx;height:%dpx;border-radius:50%%;background:%s;display:grid;place-items:center;flex:none'>%s</div>"
                       % (px, px, C["clay"], mark(kind, int(px * (.6 if kind == "B" else .74)), "#fff")))
    circles = "".join(f"<div style='display:flex;align-items:center;gap:10px'>{circ(px)}<div><b style='font:600 15px BVP'>TrueNest</b>"
                      f"<div class='mono' style='font-size:12px;color:{C['ink3']}'>{px}px tròn</div></div></div>" for px in (54, 28))
    if kind == "H":
        word = lambda col, sz: ("<span style='font:600 %dpx BVP;letter-spacing:-.02em;color:%s'>True<span style='color:%s'>Nest</span></span>"
                                % (sz, col, C["clay"] if col == C["ink"] else C["clay_d"]))
        big = ""
    body = f"""
<div style='display:grid;grid-template-columns:700px 500px;height:630px'>
 <div style='padding:56px 56px;display:flex;flex-direction:column;justify-content:space-between'>
  <div class='mono' style='font-size:15px;color:{C["clay"]};letter-spacing:.08em'>LOGO · PHƯƠNG ÁN {kind.replace("+", " · ≤ 32 px dùng ")}</div>
  <div style='display:flex;align-items:center;gap:28px'>{big}{word(C["ink"], 84)}</div>
  <div><div style='font:600 26px BVP;margin-bottom:8px'>{title}</div><div style='font:400 19px/1.5 BVP;color:{C["ink2"]}'>{note}</div></div>
 </div>
 <div style='background:{C["surface"]};border-left:1px solid {C["line"]};padding:30px 36px;display:flex;flex-direction:column;gap:20px'>
  <div><div class='mono' style='font-size:13px;color:{C["ink3"]};margin-bottom:10px'>BIỂU TƯỢNG TAB (favicon) · sáng / tối</div>
   <div style='display:flex;gap:16px;align-items:center'><div style='display:flex;gap:22px;align-items:flex-end'>{sizes}</div>
    <div style='background:{C["bg_d"]};border-radius:12px;padding:12px 14px;display:flex;gap:16px;align-items:flex-end'>{sizes_d}</div></div></div>
  <div><div class='mono' style='font-size:13px;color:{C["ink3"]};margin-bottom:10px'>ẢNH TRÒN TRONG DANH SÁCH CHAT</div>
   <div style='display:flex;gap:28px;align-items:center;background:#fff;border-radius:12px;padding:12px 14px'>{circles}</div></div>
  <div><div class='mono' style='font-size:13px;color:{C["ink3"]};margin-bottom:10px'>ICON ỨNG DỤNG / thanh đầu landing</div>
   <div style='display:flex;gap:18px;align-items:center;zoom:.8'>{app_l}{app_d}
    <div style='display:flex;align-items:center;gap:10px;padding:10px 14px;border:1px solid {C["line"]};border-radius:12px;background:{C["bg"]}'>{fav(28, "l") if kind != "B" else mark("B", 22, C["clay"])}{word(C["ink"], 22)}</div></div></div>
 </div>
</div>"""
    return page(1200, 630, body)


# ------------------------------------------------------------------ vong 12
R_NAME = {"Ra": "Ra · khối tròn", "Rb": "Rb · cùng góc", "Rc": "Rc · hai cạnh xiên chung"}

R_NOTE = {
    "Ra": "Mái và đầu mọi nét tổ chạm cùng một vòng tròn; mái cách tổ đúng bằng bước giữa các nét tổ. Mọi nét dày 5,5 (Mf gốc: mái 5, tổ 4). Từ 32 px trở xuống tự đổi sang bản mái + 2 nét dày 7.",
    "Rb": "Đầu mỗi nét tổ có độ dốc bằng độ dốc mái (đối xứng gương), mái rộng bằng nét tổ trên. Mọi nét dày 5,5. Từ 32 px trở xuống đổi sang bản mái + 2 nét dày 7.",
    "Rc": "Chân mái và đầu ba nét tổ nằm trên hai cạnh xiên chung (mái chìa ra như mái hiên). Mọi nét dày 5,5. Từ 32 px trở xuống đổi sang bản mái + 2 nét dày 7.",
}
R_SMALL = "Bản lớn dùng từ 33 px trở lên. Ba lựa chọn cho cỡ ≤ 32 px; khe đo ở 16 px, ngưỡng ≥ 1 px. Tương phản nét nhạt nhất, ngưỡng ≥ 3."


def _faint(ops):
    import measure_m as mm
    a = min(ops)
    return mm.ratio(mm.blend("#ffffff", C["clay"], a), C["clay"]), mm.ratio(mm.blend(C["on_clay_d"], C["clay_d"], a), C["clay_d"])


def small_options(base, desc):
    """Ba lua chon ban co nho cua mot phuong an R, dat canh ban lon 64 px."""
    circ = lambda k, px: ("<div style='width:%dpx;height:%dpx;border-radius:50%%;background:%s;display:grid;place-items:center'>%s</div>"
                          % (px, px, C["clay"], mark(k, int(px * .74), "#fff")))
    labs = {"1": "mái + 2 nét, mờ 100/70 %", "2": "mái + 2 nét, không mờ", "3": "3 nét như bản lớn, mờ 100/82/64 %"}
    cols = ""
    for suf in "123":
        k = base + suf
        r = geo_r.report(k)
        cl, cd = _faint(r["ops"])
        cols += f"""<div style='display:flex;flex-direction:column;gap:14px;padding:20px 22px;border-left:1px solid {C["line"]}'>
          <div style='font:600 18px BVP'>{k} · {labs[suf]}</div>
          <div style='display:flex;gap:16px;align-items:flex-end'>{mark(k, 32, "#fff", C["clay"])}{mark(k, 16, "#fff", C["clay"])}
            <div style='background:{C["bg_d"]};border-radius:10px;padding:8px 10px;display:flex;gap:12px;align-items:flex-end'>{mark(k, 32, C["on_clay_d"], C["clay_d"])}{mark(k, 16, C["on_clay_d"], C["clay_d"])}</div></div>
          <div style='display:flex;gap:12px;align-items:center;background:#fff;border-radius:12px;padding:8px 12px;width:max-content'>{circ(k, 28)}{circ(k, 20)}</div>
          <div class='mono' style='font-size:13px;line-height:1.6;color:{C["ink2"]}'>nét {r["w"]:g} đv = {r["w"] / 4:.2f} px ở 16 px<br>khe ở 16 px: {" / ".join("%.2f" % g for g in r["gaps_px16"])}{"" if r["min_px16"] >= 1 else " <b style='color:" + C["clay"] + "'>· dưới 1 px</b>"}<br>nét nhạt nhất: tương phản {cl:.2f} sáng / {cd:.2f} tối</div></div>"""
    big = base
    rb_ = geo_r.report(big)
    return page(1200, 630, f"""<div style='padding:26px 30px 0'><div class='mono' style='font-size:15px;color:{C["clay"]};letter-spacing:.08em'>BẢN CỠ NHỎ (≤ 32 px) · {R_NAME[base]} · 3 lựa chọn</div>
      <div style='font:400 15px BVP;color:{C["ink2"]};margin-top:6px'>{desc}</div></div>
      <div style='display:grid;grid-template-columns:240px repeat(3,minmax(0,1fr));margin-top:18px'>
       <div style='padding:20px 22px;display:flex;flex-direction:column;gap:14px'><div style='font:600 18px BVP;color:{C["ink3"]}'>Bản lớn {base} (≥ 33 px)</div>{mark(big, 112, "#fff", C["clay"])}{mark(big, 64, "#fff", C["clay"])}
        <div class='mono' style='font-size:13px;line-height:1.6;color:{C["ink2"]}'>nét {rb_["w"]:g} đv<br>khe ở 32 px: {" / ".join("%.2f" % (g * 2) for g in rb_["gaps_px16"])} px</div></div>{cols}</div>""")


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


def intro_ember_62():
    ic = EMBER_DAISY["62-ember-kieu-daisy-nen-kem"][1]
    pills = "".join(f"<div style='padding:7px 12px;border-radius:999px;border:1px solid {C['line']};background:{C['surface']};font:500 14px BVP;color:{C['ink']}'>{p}</div>"
                    for p in ("Homes that fit", "Real photos", "Book a viewing"))
    return page(640, 360, f"""<div style='display:grid;grid-template-columns:340px 300px;height:360px;background:{C["surface2"]};color:{C["ink"]}'>
     <div style='padding:34px 0 30px 34px;display:flex;flex-direction:column;justify-content:space-between'>
      <div style='display:flex;align-items:center;gap:12px'>{avatar_html_small(ic, C["surface"], C["clay"], 52)}
       <div><div style='font:600 30px BVP;line-height:1'>Ember</div><div style='font:400 14px BVP;color:{C["ink3"]};margin-top:4px'>TrueNest Rental Assistant</div></div></div>
      <div style='font:600 22px/1.3 BVP'>Rent in Da Nang<br><span style='color:{C["clay"]}'>only homes that fit you</span></div>
      <div style='display:flex;flex-wrap:wrap;gap:7px'>{pills}</div></div>
     <div style='position:relative'>
      <div style='position:absolute;left:10px;top:40px;width:150px;height:200px;border-radius:14px;background:url({img("bedroom-04.jpg")}) center/cover;transform:rotate(-5deg);box-shadow:0 10px 30px rgba(20,20,19,.25)'></div>
      <div style='position:absolute;left:120px;top:70px;width:155px;height:205px;border-radius:14px;background:url({img("pool-03.jpg")}) center/cover;transform:rotate(4deg);box-shadow:0 10px 30px rgba(20,20,19,.25)'></div>
      <div class='num' style='position:absolute;left:132px;top:240px;padding:5px 10px;border-radius:8px;background:{C["clay"]};color:#fff;font-size:16px;transform:rotate(4deg)'>12.5M ₫/mo</div>
     </div></div>""")


# ------------------------------------------------------------------ vong 7: phac huong logo (chua ve chi tiet) + chu anh gioi thieu Ember
def sketch(num, name, desc, mk):
    return page(600, 315, f"""<div style='display:grid;grid-template-columns:230px 370px;height:315px'>
     <div style='display:grid;place-items:center;background:{C["surface"]};border-right:1px solid {C["line"]}'>{mk}</div>
     <div style='padding:26px 28px;display:flex;flex-direction:column;justify-content:space-between'>
      <div class='mono' style='font-size:13px;color:{C["clay"]};letter-spacing:.08em'>HƯỚNG {num} · PHÁC</div>
      <div><div style='font:600 24px/1.2 BVP;margin-bottom:8px'>{name}</div><div style='font:400 15.5px/1.5 BVP;color:{C["ink2"]}'>{desc}</div></div>
      <div style='font:600 22px BVP;letter-spacing:-.02em'>TrueNest</div></div></div>""")


def _box(inner, size=150, bg=None):
    return ("<div style='width:%dpx;height:%dpx;border-radius:%dpx;background:%s;display:grid;place-items:center;color:#fff'>%s</div>"
            % (size, size, size // 4, bg or C["clay"], inner))


SKETCHES = [
    ("73-huong-chi-chu", "Chỉ chữ (wordmark)", "Không hình. Chữ TrueNest vẽ riêng, một chi tiết nhỏ (mái trên chữ N). Ô tab dùng chữ T.",
     f"""<div style='text-align:center'><div style='position:relative;font:600 46px BVP;letter-spacing:-.03em'>True<span style='position:relative'>N<svg style='position:absolute;left:-2px;top:-14px' width='34' height='14' viewBox='0 0 34 14'><path d='M2 12 L17 2 L32 12' fill='none' stroke='{C["clay"]}' stroke-width='4' stroke-linecap='round' stroke-linejoin='round'/></svg></span>est</div>
       <div style='font:600 40px BVP;letter-spacing:-.03em;margin-top:14px'>truenest<span style='color:{C["clay"]}'>.</span></div></div>"""),
    ("74-huong-robot-la-logo", "Robot là logo", "Đầu robot (cùng dáng Daisy, Ember) chính là logo TrueNest; Daisy, Ember là hai màu của cùng một gương mặt.",
     _box("<div class='ic' style='width:96px;height:96px'>%s</div>" % ROBOT)),
    ("75-huong-chu-ghep-TN", "Chữ ghép T + N", "Hai chữ T và N dùng chung một nét dọc, trong ô bo góc. Thuần chữ, không nhà, không tổ.",
     _box('<svg width="96" height="96" viewBox="0 0 64 64" fill="none" stroke="#fff" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round">'
          '<path d="M8 15 H34 M21 15 V50 M21 17 L49 49 V15"/></svg>')),
    ("76-huong-to-truu-tuong", "Tổ trừu tượng, không nhà", "Ba vòng đan móc vào nhau như sợi rơm kết tổ: gợi «kết nối» môi giới và người thuê. Không có ngôi nhà.",
     _box('<svg width="100" height="100" viewBox="0 0 64 64" fill="none" stroke="#fff" stroke-width="4.5">'
          '<circle cx="32" cy="23" r="13"/><circle cx="23" cy="39" r="13"/><circle cx="41" cy="39" r="13"/></svg>')),
    ("77-huong-cua-mo", "Cánh cửa mở", "Khung cửa với cánh cửa hé và vệt sáng dưới sàn: lúc dọn vào nhà mới. Có nhà nhưng không vẽ mái.",
     _box('<svg width="100" height="100" viewBox="0 0 64 64">'
          '<path d="M18 52 V12 H46 V52" fill="none" stroke="#fff" stroke-width="5" stroke-linejoin="round"/>'
          '<path d="M18 12 L34 17 V56 L18 52 Z" fill="#fff"/><path d="M46 52 L58 58 H38 L34 56" fill="#fff" opacity=".45"/>'
          '<circle cx="30" cy="35" r="1.8" fill="%s"/></svg>' % C["clay"])),
]

# vong 8 (Khanh: «Them 1 vong nua»): 5 huong khac moi thu da thu (nha+to, bong bong chat, nha robot, nha mot net, 73-77)
_SV = '<svg width="100" height="100" viewBox="0 0 64 64">%s</svg>'
SKETCHES_8 = [
    ("81-huong-dau-tich-canh-cay", "Dấu tích bằng cành cây", "«True» là đúng, là thật: dấu tích ✓ làm từ một cành cây có lá, vật liệu chim kết tổ.",
     _box(_SV % ('<path d="M13 34 L26 47 L49 20" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
                 '<path d="M47 22 C47 12 55 8 60 6 C59 14 55 21 47 22 Z" fill="#fff"/>'))),
    ("82-huong-con-chim", "Con chim nhỏ", "Chủ nhân của tổ: một chú chim tối giản đang đậu, không có nhà. Gần gũi, dễ làm linh vật phụ.",
     _box(_SV % ('<path d="M12 40 C12 28 24 21 35 25 C39 17 49 17 52 23 L59 25 L52 29 C52 41 42 48 30 48 L19 53 L21 46 C15 45 12 43 12 40 Z" fill="#fff"/>'
                 '<path d="M22 42 C30 42 37 39 41 34" fill="none" stroke="%s" stroke-width="3.5" stroke-linecap="round"/>' % C["clay"]))),
    ("83-huong-manh-ghep", "Hai mảnh ghép khớp nhau", "Môi giới và người thuê là hai mảnh ghép; TrueNest làm chúng khớp. Không có nhà, không có tổ.",
     _box(_SV % ('<path d="M10 16 H30 V25 A5 5 0 1 1 30 35 V48 H10 Z" fill="#fff"/>'
                 '<path d="M34 16 H54 V48 H34 V37 A5 5 0 1 0 34 23 Z" fill="#fff" opacity=".55"/>'))),
    ("84-huong-con-dau-tron", "Con dấu tròn", "Như con dấu bảo chứng «tin thật»: chữ TRUENEST · ĐÀ NẴNG chạy quanh vòng, chữ T ở giữa.",
     _box('<svg width="110" height="110" viewBox="0 0 64 64"><defs><path id="seal" d="M32 32 m-21 0 a21 21 0 1 1 42 0 a21 21 0 1 1 -42 0"/></defs>'
          '<circle cx="32" cy="32" r="29" fill="none" stroke="#fff" stroke-width="2.5"/><circle cx="32" cy="32" r="15" fill="none" stroke="#fff" stroke-width="1.5"/>'
          '<text font-family="JBM" font-size="7.2" letter-spacing="1.6" fill="#fff"><textPath href="#seal">TRUENEST · ĐÀ NẴNG ·</textPath></text>'
          '<text x="32" y="38.5" text-anchor="middle" font-family="SG" font-weight="700" font-size="18" fill="#fff">T</text></svg>')),
    ("85-huong-song-bien-mat-troi", "Sóng biển + mặt trời Đà Nẵng", "Bản địa: mặt trời mọc trên sóng biển Mỹ Khê. Nói «Đà Nẵng» trước, «nhà» để cho tên gọi lo.",
     _box(_SV % ('<circle cx="32" cy="30" r="11" fill="#fff"/>'
                 '<path d="M6 40 Q13 34 20 40 T34 40 T48 40 T62 40" fill="none" stroke="%s" stroke-width="9" stroke-linecap="round"/>'
                 '<path d="M6 40 Q13 34 20 40 T34 40 T48 40 T62 40" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round"/>'
                 '<path d="M10 50 Q17 44 24 50 T38 50 T52 50" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".55"/>' % C["clay"]))),
]


def overview():
    """Moi huong da thu tu vong 1, thu nho canh nhau de loai dan."""
    items = [(k, mark(k, 70, "#fff", C["clay"]) if k != "B" else
              "<div style='width:70px;height:70px;border-radius:16px;background:%s;display:grid;place-items:center'>%s</div>" % (C["clay"], mark("B", 44, "#fff")), v)
             for v, ks in (
        ("v1", "ABC"), ("v2", "DEFGH"), ("v3", "IJKLM"), ("v4", ["Ka", "Kb", "Kc", "Kd", "Ke"]), ("v5", ["Kf", "Kg"]),
        ("v6", ["Na", "Nb", "Nc", "Nd"])) for k in ks]
    for v, lst in (("v7", SKETCHES), ("v8", SKETCHES_8)):
        for f, _, _, mk in lst:
            items.append((f[:2], "<div style='zoom:%s'>%s</div>" % (".34" if f[:2] == "73" else ".47", mk), v))
    cells = "".join(f"""<div style='display:flex;flex-direction:column;align-items:center;gap:5px'>
        <div style='width:84px;height:84px;display:grid;place-items:center;overflow:hidden'>{m}</div>
        <div class='mono' style='font-size:11.5px;color:{C["ink3"]}'>{k} · {v}</div></div>""" for k, m, v in items)
    return page(1200, 630, f"""<div style='padding:18px 26px 8px'><div class='mono' style='font-size:14px;color:{C["clay"]};letter-spacing:.08em'>MỌI HƯỚNG LOGO ĐÃ THỬ · vòng 1 → 8 · {len(items)} phương án</div></div>
      <div style='display:grid;grid-template-columns:repeat(12,1fr);row-gap:10px;padding:4px 18px'>{cells}</div>""")


EMBER_COPY = [  # (ten tep, ten phu, dong 1, dong 2, ba nhan) - chu MOI, chua duyet
    ("78-ember-chu-A", "Rental assistant · Da Nang", "Find a home in Da Nang", "without the endless scrolling",
     ("Matched to your needs", "Real photos", "Book viewings in chat")),
    ("79-ember-chu-B", "TrueNest Rental Assistant", "Tell me what you need.", "I'll bring the homes.",
     ("Budget & area", "Real photos", "Pick a viewing time")),
    ("80-ember-chu-C", "Your home search, by chat", "Rent in Da Nang,", "one chat away",
     ("Homes from local agents", "Clear prices", "Book a viewing")),
]


def intro_ember_copy(sub, h1, h2, pills, ic=None, h_px=22, note="", right=None, bottom=None):
    ic = ic or EMBER_DAISY["62-ember-kieu-daisy-nen-kem"][1]
    pl = "".join(f"<div style='padding:6px 11px;border-radius:999px;border:1px solid {C['line']};background:{C['surface']};font:500 13.5px BVP;color:{C['ink']}'>{p}</div>" for p in pills)
    return page(640, 360, f"""<div style='display:grid;grid-template-columns:350px 290px;height:360px;background:{C["surface2"]};color:{C["ink"]}'>
     <div style='padding:32px 0 28px 32px;display:flex;flex-direction:column;justify-content:space-between'>
      <div style='display:flex;align-items:center;gap:12px'>{avatar_html_small(ic, C["surface"], C["clay"], 52)}
       <div><div style='font:600 30px BVP;line-height:1'>Ember</div><div style='font:400 14px BVP;color:{C["ink3"]};margin-top:4px'>{sub}</div></div></div>
      <div><div style='font:600 {h_px}px/1.2 BVP;letter-spacing:-.01em'>{h1}<br><span style='color:{C["clay"]}'>{h2}</span></div>
       {f"<div style='font:400 15px/1.35 BVP;color:{C['ink2']};margin-top:8px'>{note}</div>" if note else ""}</div>
      {bottom if bottom is not None else "<div style='display:flex;flex-wrap:wrap;gap:6px'>" + pl + "</div>"}</div>
     <div style='position:relative'>{right if right is not None else _ember_photos()}</div></div>""")


def _ember_photos():
    return f"""
      <div style='position:absolute;left:0;top:40px;width:150px;height:200px;border-radius:14px;background:url({img("bedroom-04.jpg")}) center/cover;transform:rotate(-5deg);box-shadow:0 10px 30px rgba(20,20,19,.25)'></div>
      <div style='position:absolute;left:110px;top:70px;width:155px;height:205px;border-radius:14px;background:url({img("pool-03.jpg")}) center/cover;transform:rotate(4deg);box-shadow:0 10px 30px rgba(20,20,19,.25)'></div>
      <div class='num' style='position:absolute;left:100px;top:244px;padding:5px 10px;border-radius:8px;background:{C["clay"]};color:#fff;font-size:16px;transform:rotate(4deg)'>12.5M ₫/month</div>
     """


def _ember_fit():
    rows = (("living-03.jpg", "2-bed apartment", "Sơn Trà · 70 m²", "12.5M ₫/month"),
            ("bedroom-04.jpg", "2-bed apartment", "An Hải · 65 m²", "11M ₫/month"),
            ("kitchen-05.jpg", "2-bed house", "Mỹ An · 90 m²", "13M ₫/month"))
    r = "".join(f"""<div style='display:flex;gap:10px;align-items:center;padding:8px;border-radius:14px;background:{C["surface"]};box-shadow:0 6px 18px rgba(20,20,19,.12)'>
       <div style='width:62px;height:62px;border-radius:10px;flex:none;background:url({img(ph)}) center/cover'></div>
       <div style='min-width:0'><div style='font:600 14.5px BVP'>{t}</div><div style='font:400 12.5px BVP;color:{C["ink3"]};margin-top:2px'>{a}</div>
        <div class='num' style='font-size:15px;color:{C["clay"]};margin-top:3px'>{pr}</div></div></div>""" for ph, t, a, pr in rows)
    return f"<div style='position:absolute;left:14px;right:24px;top:44px;display:flex;flex-direction:column;gap:10px'>{r}</div>"


def _ember_book():
    chip = lambda t, on: (f"<span style='padding:7px 0;flex:1;text-align:center;border-radius:10px;font:500 13.5px BVP;"
                          f"{'background:' + C['clay'] + ';color:#fff' if on else 'background:' + C['surface2']}'>{t}</span>")
    return f"""<div style='position:absolute;left:14px;right:24px;top:40px;padding:14px;border-radius:16px;background:{C["surface"]};box-shadow:0 8px 24px rgba(20,20,19,.14)'>
      <div style='display:flex;gap:10px;align-items:center'><div style='width:46px;height:46px;border-radius:10px;background:url({img("living-03.jpg")}) center/cover'></div>
       <div><div style='font:600 14px BVP'>2-bed apartment</div><div class='num' style='font-size:14px;color:{C["clay"]}'>12.5M ₫/month</div></div></div>
      <div style='font:600 13px BVP;color:{C["ink3"]};margin:12px 0 6px'>Day</div>
      <div style='display:flex;gap:6px'>{chip("Sat 13", 1)}{chip("Sun 14", 0)}{chip("Mon 15", 0)}</div>
      <div style='font:600 13px BVP;color:{C["ink3"]};margin:10px 0 6px'>Time</div>
      <div style='display:flex;gap:6px'>{chip("Morning", 0)}{chip("Afternoon", 1)}{chip("Evening", 0)}</div>
      <div style='margin-top:12px;padding:9px 0;border-radius:10px;background:{C["ink"]};color:#fff;text-align:center;font:600 14px BVP'>Request a viewing</div></div>"""


# Slide show Ember (Khanh chon 06/12). Chu khung 2, 3 lay tu mo ta Ember, CHO KHANH DUYET NGUYEN VAN; chu trong the la du lieu mau.
_E_SUB = "TrueNest Rental Assistant"
_E_PILLS = ("Budget & area", "Photos of every home", "Request a viewing time")
_E_SPACE = "<div style='height:62px'></div>"
EMBER_SLIDES = (
    ("152-ember-slide-1", lambda: intro_ember_copy(_E_SUB, "Find a rental,", "effortlessly", _E_PILLS, EMBER_CHOT, 30,
                                                   "No comment spam.<br>No repeating yourself to every agent.")),
    ("153-ember-slide-2", lambda: intro_ember_copy(_E_SUB, "Only homes", "that fit", _E_PILLS, EMBER_CHOT, 30,
                                                   "Budget, area, bedrooms:<br>Ember filters for you.", _ember_fit(), _E_SPACE)),
    ("154-ember-slide-3", lambda: intro_ember_copy(_E_SUB, "Book a viewing", "in the app", _E_PILLS, EMBER_CHOT, 30,
                                                   "The agent confirms the time.", _ember_book(), _E_SPACE)),
)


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
def brand_row(col, sz=26, mk=C["clay"], kind="A"):
    return ("<div style='display:flex;align-items:center;gap:12px'>%s<span style='font:600 %dpx BVP;letter-spacing:-.02em;color:%s'>TrueNest</span></div>"
            % (mark(kind, int(sz * 1.35), "#fff", mk), sz, col))


OG_TEXT = {  # vi: da duyet; en: Khanh chon 2 cau Daisy/Ember 06/12 (cho duyet nguyen van), tieu de + nhan do Claude soan, cho duyet
    "vi": dict(h1="Trợ lý cho thuê nhà<br>ở <span style='color:{clay}'>Đà Nẵng</span>", daisy_who="môi giới", ember_who="người thuê",
               daisy="Lưu tin, gửi căn, chốt lịch xem"),
    "en": dict(h1="Rental assistants<br>in <span style='color:{clay}'>Da Nang</span>", daisy_who="agents", ember_who="renters",
               daisy="Listings, clients and viewings, all in one place"),  # Khanh chon B 06/12
}


def og_landing(kind="A", ember=None, ember_line="Chỉ căn hợp nhu cầu, có ảnh thật", lang="vi", daisy_line=None):
    """kind: dau logo; ember: (icon, nen, net) cua anh dai dien Ember. Mac dinh = ban mau 05/12 (anh 09)."""
    T = dict(OG_TEXT[lang])
    if daisy_line:
        T["daisy"] = daisy_line
    card = lambda icon, bg, fg, name, who, line: f"""<div style='display:flex;gap:16px;align-items:center;padding:20px 22px;border-radius:18px;background:{C["surface"]};border:1px solid {C["line"]}'>
      {avatar_html_small(icon, bg, fg, 64)}<div><div style='font:600 26px BVP'>{name} <span style='font-weight:400;color:{C["ink3"]};font-size:20px'>· {who}</span></div>
      <div style='font:400 18px BVP;color:{C["ink2"]};margin-top:3px;text-wrap:balance'>{line}</div></div></div>"""
    return page(1200, 630, f"""<div style='display:grid;grid-template-columns:600px 600px;height:630px'>
     <div style='padding:60px 0 56px 64px;display:flex;flex-direction:column;justify-content:space-between'>
      {brand_row(C["ink"], 30, kind=kind)}
      <div style='font:600 54px/1.12 BVP;letter-spacing:-.02em'>{T["h1"].replace("{clay}", C["clay"])}</div>
      <div class='mono' style='font-size:20px;color:{C["ink3"]}'>truenest.vn</div></div>
     <div style='padding:96px 64px 0 0;display:flex;flex-direction:column;gap:18px'>
      {card(*AV["daisy"], "Daisy", T["daisy_who"], T["daisy"])}
      {card(*(ember or AV["ember"]), "Ember", T["ember_who"], ember_line)}
      <div style='height:150px;border-radius:18px;background:url({img("living-02.jpg")}) center/cover'></div>
     </div></div>""")


# vong 15 (Khanh: the og cua Ember phai nhan loi ich: nhieu de xuat mot noi, khong phai nhan moi gioi lap di lap lai)
# Cau chu lay NGUYEN VAN tu landing da duyet (web/index.html muc Ember), tru tieu de "Nhieu de xuat, mot noi." (y Khanh, cho duyet)
EMBER_OG_ICON = None  # gan sau EMBER_DAISY


def _offer_list():
    rows = (("living-03.jpg", "The Monarchy · 2PN", "Sơn Trà · 68 m²", "11 triệu", "Linh Trần"),
            ("bedroom-04.jpg", "Căn hộ 2PN Sơn Trà", "Sơn Trà · 74 m²", "12,5 triệu", "Tuấn Võ"),
            ("kitchen-05.jpg", "Sea Breeze Tower", "An Hải · 65 m²", "12 triệu", "Nguyễn Hải Yến"))
    r = "".join(f"""<div style='display:flex;gap:14px;align-items:center;padding:12px 0;border-top:1px solid {C["line"]}'>
       <div style='width:76px;height:76px;border-radius:12px;flex:none;background:url({img(ph)}) center/cover'></div>
       <div style='flex:1;min-width:0'><div style='font:600 20px BVP'>{t}</div><div style='font:400 16px BVP;color:{C["ink3"]};margin-top:2px'>{a}</div>
        <div style='font:500 15px BVP;color:{C["ink2"]};margin-top:4px'>môi giới {b}</div></div>
       <div class='num' style='font-size:22px;color:{C["clay"]};white-space:nowrap'>{pr}</div></div>""" for ph, t, a, pr, b in rows)
    return f"""<div style='background:{C["surface"]};border:1px solid {C["line"]};border-radius:22px;padding:20px 24px 8px;box-shadow:0 10px 30px rgba(20,20,19,.08)'>
      <div style='display:flex;justify-content:space-between;align-items:baseline;padding-bottom:12px'><b style='font:600 22px BVP'>Đề xuất dành cho bạn</b>
       <span style='font:500 17px BVP;color:{C["ink3"]}'>5 căn · 3 môi giới</span></div>{r}</div>"""


def og_ember(head, sub):
    ic = EMBER_CHOT
    return page(1200, 630, f"""<div style='display:grid;grid-template-columns:560px 640px;height:630px;background:{C["bg"]}'>
     <div style='padding:56px 0 52px 64px;display:flex;flex-direction:column;justify-content:space-between'>
      <div style='display:flex;align-items:center;gap:16px'>{avatar_html_small(ic, C["surface2"], C["clay"], 64)}
       <div><div style='font:600 28px BVP'>Ember</div><div style='font:400 19px BVP;color:{C["ink3"]}'>trợ lý cho người thuê · Đà Nẵng</div></div></div>
      <div><div style='font:600 50px/1.12 BVP;letter-spacing:-.02em'>{head}</div>
       <div style='font:400 22px/1.4 BVP;color:{C["ink2"]};margin-top:18px;text-wrap:balance'>{sub}</div></div>
      {brand_row(C["ink"], 24, kind="Rc")}</div>
     <div style='padding:64px 64px 0 8px'>{_offer_list()}</div></div>""")


# 06/12 (Khanh duyet nguyen van chu): anh gioi thieu Daisy gioi thieu trang Moi gioi ca nhan /m/. Du lieu mau, khong moi gioi that.
def _m_phone():
    rows = (("living-03.jpg", "Căn hộ 1PN", "1PN · 1WC · 48 m²", "Ngũ Hành Sơn", "8,5tr", "Còn trống"),
            ("bedroom-04.jpg", "Căn hộ 2PN", "2PN · 2WC · 70 m²", "Sơn Trà", "12tr", "Còn trống"),
            ("pool-03.jpg", "Studio 1PN", "1PN · 1WC · 35 m²", "Mỹ An", "7tr", "Còn trống"),
            ("kitchen-05.jpg", "Nhà 3PN", "3PN · 3WC · 120 m²", "Hải Châu", "18tr", "Sắp trống"))
    r = "".join(f"""<div style='display:flex;gap:12px;padding:11px 0;border-top:1px solid {C["line"]}'>
       <div style='width:88px;height:88px;border-radius:12px;flex:none;background:url({img(ph)}) center/cover'></div>
       <div style='flex:1;min-width:0'><div style='font:600 19px BVP'>{t}</div><div style='font:400 15px BVP;color:{C["ink2"]};margin-top:3px'>{sp}</div>
        <div style='font:400 15px BVP;color:{C["ink3"]};margin-top:3px'>{a}</div></div>
       <div style='text-align:right'><div class='num' style='font-size:22px'>{pr}</div><div style='font:400 14px BVP;color:{C["ink3"]};margin-top:22px'>{st}</div></div></div>""" for ph, t, sp, a, pr, st in rows)
    chips = "".join(f"<span style='padding:8px 15px;border-radius:999px;font:500 16px BVP;{sty}'>{t}</span>" for t, sty in (
        ("Tất cả 18", f"background:{C['clay']};color:#fff"), ("Sơn Trà 6", f"border:1px solid {C['line']}"), ("Hải Châu 5", f"border:1px solid {C['line']}")))
    btn = lambda t, main: f"<div style='flex:1;padding:11px 0;border-radius:12px;text-align:center;font:600 17px BVP;{'background:' + C['clay'] + ';color:#fff' if main else 'background:#f1dfd6;color:' + C['clay']}'>{t}</div>"
    return f"""<div style='width:390px;background:{C["bg"]};color:{C["ink"]};padding:22px 20px 0'>
      <div style='display:flex;gap:14px;align-items:center'><div style='width:74px;height:74px;border-radius:50%;background:#dbe6f3;color:#2f5f9e;display:grid;place-items:center;font:600 32px BVP'>M</div>
       <div><div style='font:600 25px BVP'>Trần Minh Anh</div><div style='font:400 16px BVP;color:{C["ink3"]};margin-top:4px'>Môi giới · Đà Nẵng · 18 căn</div></div></div>
      <div style='display:flex;gap:9px;margin-top:16px'>{btn("Gọi", 1)}{btn("Telegram", 0)}{btn("Zalo", 0)}</div>
      <div style='margin-top:14px;padding:12px 16px;border-radius:14px;background:{C["surface"]};font:400 17px BVP;color:{C["ink3"]}'>Tìm theo tên, khu vực…</div>
      <div style='display:flex;gap:8px;margin-top:12px'>{chips}</div>
      <div style='margin-top:12px;background:{C["surface"]};border-radius:16px;padding:2px 14px'>{r}</div></div>"""


def intro_daisy_slide(h1, h2, bottom, screen, sub=""):
    """Khung anh gioi thieu Daisy (slide show 06/12): ben trai co dinh robot + dong nho; tieu de, dong duoi, man dien thoai doi theo khung."""
    return page(640, 360, f"""<div style='display:grid;grid-template-columns:372px 268px;height:360px;background:{C["clay"]};color:#fff;overflow:hidden'>
     <div style='padding:28px 0 26px 30px;display:flex;flex-direction:column;justify-content:space-between'>
      <div style='display:flex;align-items:center;gap:12px'>{avatar_html_small(ROBOT, "#fff", C["clay"], 52)}
       <div><div style='font:600 28px BVP;line-height:1'>Daisy <span style='font-weight:400;font-size:16px;opacity:.9'>· Trợ lý ảo TrueNest</span></div>
        <div style='font:400 14px BVP;opacity:.9;margin-top:5px'>Cho môi giới cho thuê Đà Nẵng</div></div></div>
      <div><div style='font:600 31px/1.15 BVP;letter-spacing:-.01em'>{h1}{"<br><span style='color:#ffd9c8'>" + h2 + "</span>" if h2 else ""}</div>{sub}</div>
      {bottom}</div>
     <div style='position:relative'>
      <div style='position:absolute;left:30px;top:26px;width:212px;height:420px;border-radius:30px;background:#141413;padding:7px;box-shadow:0 12px 34px rgba(20,20,19,.35)'>
       <div style='width:198px;height:406px;border-radius:24px;overflow:hidden;background:{C["bg"]}'>
        <div style='transform:scale(.5077);transform-origin:0 0'>{screen}</div></div></div></div></div>""")


def _pills_daisy(items):
    return "<div style='display:flex;flex-wrap:wrap;gap:7px'>" + "".join(
        f"<div style='padding:7px 12px;border-radius:999px;background:rgba(255,255,255,.18);font:500 14px BVP'>{p}</div>" for p in items) + "</div>"


def _sub_daisy(text):
    return f"<div style='font:400 18px/1.4 BVP;opacity:.95;max-width:320px;margin-top:10px'>{text}</div>"


def intro_daisy_m():
    return intro_daisy_slide("Trang Môi giới cá nhân", "mang tên bạn",
                             _pills_daisy(("Một link gửi khách", "Khách lọc, so sánh", "Khách tự đặt lịch xem")), _m_phone())


def _tg_chat(body):
    """Man chat Telegram gian luoc (390 px) voi Daisy: thanh dau + noi dung."""
    return f"""<div style='width:390px;height:800px;background:#e9e4d6;color:{C["ink"]}'>
      <div style='display:flex;gap:12px;align-items:center;padding:20px 18px 14px;background:{C["surface"]};border-bottom:1px solid {C["line"]}'>
       {avatar_html_small(ROBOT, C["clay"], "#fff", 46)}<div><div style='font:600 20px BVP'>Daisy</div><div style='font:400 15px BVP;color:{C["ink3"]}'>bot</div></div></div>
      <div style='padding:16px 14px;display:flex;flex-direction:column;gap:12px'>{body}</div></div>"""


def _bubble(html, me=False):
    return (f"<div style='align-self:{'flex-end' if me else 'flex-start'};max-width:84%;padding:12px 14px;border-radius:18px;"
            f"background:{'#e1f3c8' if me else C['surface']};font:400 17px/1.4 BVP;box-shadow:0 1px 1px rgba(0,0,0,.08)'>{html}</div>")


def _screen_saved(real=False):
    fwd = _bubble(f"<div style='font:500 14px BVP;color:#2f7bbf'>Chuyển tiếp từ Zalo</div>Cho thuê căn hộ 2PN Sơn Trà, 70m2, full nội thất, 12tr/tháng, ở ngay", me=True)
    card = f"""<div style='font:600 17px BVP;color:#2e7d32'>Đã lưu vào kho</div>
      <div style='margin-top:10px;border-radius:14px;overflow:hidden;background:{C["bg"]}'>
       <div style='height:150px;background:url({img("living-01.jpg")}) center/cover'></div>
       <div style='padding:10px 12px'><div class='num' style='font-size:24px;color:{C["clay"]}'>12tr<span style='font:500 15px BVP;color:{C["ink3"]}'>/tháng</span></div>
        <div style='font:600 18px BVP;margin-top:2px'>Căn hộ 2PN · 70 m²</div><div style='font:400 16px BVP;color:{C["ink2"]};margin-top:2px'>Sơn Trà · Full nội thất · Còn trống</div></div></div>
      <div style='display:flex;gap:8px;margin-top:10px'><div style='flex:1;text-align:center;padding:9px 0;border-radius:10px;background:{C["surface2"]};font:500 15px BVP'>Xem căn</div>
       <div style='flex:1;text-align:center;padding:9px 0;border-radius:10px;background:{C["surface2"]};font:500 15px BVP'>Gửi khách</div></div>"""
    if real:  # theo code: Daisy tao the tom tat, moi gioi bam "Dung roi, luu tin" (core/utils.py:1005)
        card = card.replace("Đã lưu vào kho", "Daisy đã đọc tin, kiểm lại rồi lưu nhé")
        card = card[:card.index("<div style='display:flex;gap:8px;margin-top:10px'>")] + (
            f"<div style='margin-top:10px;text-align:center;padding:10px 0;border-radius:10px;background:{C['surface2']};font:500 15px BVP'>✅ Đúng rồi, lưu tin</div>")
        card = card.replace("color:#2e7d32", "color:" + C["ink"])
    return _tg_chat(fwd + _bubble(card))


def _screen_viewing(real=False):
    ask = _bubble("<b>Khách đặt lịch xem</b><br>Chị Lan muốn xem Căn hộ 2PN Sơn Trà.<br>Giờ khách rảnh: Thứ Bảy 9:00, 14:00")
    ok = f"""<div style='font:600 17px BVP;color:#2e7d32'>Đã chốt lịch xem</div>
      <div style='margin-top:10px;display:flex;gap:12px;align-items:center;padding:10px;border-radius:14px;background:{C["bg"]}'>
       <div style='width:64px;height:64px;border-radius:12px;flex:none;background:url({img("living-01.jpg")}) center/cover'></div>
       <div><div style='font:600 17px BVP'>Căn hộ 2PN · Sơn Trà</div><div class='num' style='font-size:19px;color:{C["clay"]};margin-top:3px'>Thứ Bảy 14:00</div>
        <div style='font:400 15px BVP;color:{C["ink2"]};margin-top:2px'>Khách: Chị Lan</div></div></div>
      <div style='font:400 15px BVP;color:{C["ink3"]};margin-top:8px'>Daisy sẽ nhắc bạn và khách trước buổi xem.</div>"""
    if real:  # theo code: tin co nut "Xin xem" mo trang lich, moi gioi chon 1 gio; Daisy nhac moi gioi, Ember nhac khach
        ask = _bubble("<b>Khách đặt lịch xem</b><br>Chị Lan muốn xem Căn hộ 2PN Sơn Trà.<br>Giờ khách rảnh: Thứ Bảy 9:00, 14:00"
                      f"<div style='margin-top:10px;text-align:center;padding:9px 0;border-radius:10px;background:{C['surface2']};font:500 15px BVP'>Xin xem</div>")
        ok = ok.replace("Daisy sẽ nhắc bạn và khách trước buổi xem.",
                        real if isinstance(real, str) else "Daisy nhắc bạn, Ember nhắc khách trước buổi xem.")
        return _tg_chat(ask + _bubble(ok))
    return _tg_chat(ask + _bubble("Chọn 14:00", me=True) + _bubble(ok))


# Slide show Daisy ban 2 (Khanh 06/12): khung 2, 3 cung co hang nhan nhu khung 1. Nhan doi chieu code (xem bao cao), cho duyet.
# doi chieu code 06/12: "Gui khach tu the can" SAI (sau khi luu chi co Nhap tiep/Xong; nut "Khach hop voi can nay" o chi tiet can)
# "Chot mot cham" SAI mot phan (mo app, chon 1 gio, xac nhan) -> de xuat cau thay, cho Khanh duyet
DAISY_PILLS_2 = ("Telegram, Zalo, WhatsApp", "Tự tạo thẻ căn", "Gợi ý khách hợp căn")
DAISY_PILLS_3 = ("Khách tự chọn giờ", "Chốt giờ trong app", "Nhắc trước buổi xem")
DAISY_SUB_2 = "Chuyển tiếp tin Telegram, Zalo, WhatsApp, Daisy tạo thẻ căn, bạn bấm lưu."
DAISY_SLIDES_2 = (
    ("156-daisy-slide-1", lambda: intro_daisy_m()),
    ("157-daisy-slide-2", lambda: intro_daisy_slide("Lưu tin vào kho", "", _pills_daisy(DAISY_PILLS_2), _screen_saved(True),
                                                    _sub_daisy(DAISY_SUB_2))),
    ("158-daisy-slide-3", lambda: intro_daisy_slide("Chốt lịch xem", "", _pills_daisy(DAISY_PILLS_3), _screen_viewing(True),
                                                    _sub_daisy("Khách tự đặt, Daisy chốt lịch."))),
)


# Slide show Ember ban 2: nhan ca 3 khung (de xuat, doi chieu code 06/12, cho duyet); khung 3 gio cu the nhu code (viewing_bands)
_E_PILLS_2 = ("Budget & bedrooms", "Areas you choose", "Only matching homes")
_E_PILLS_3 = ("Pick several times", "Agent confirms one", "Reminder 30 min before")


def _ember_book_hours():
    chip = lambda t, on: (f"<span style='padding:7px 0;flex:1;text-align:center;border-radius:10px;font:500 13.5px BVP;"
                          f"{'background:' + C['clay'] + ';color:#fff' if on else 'background:' + C['surface2']}'>{t}</span>")
    return f"""<div style='position:absolute;left:14px;right:24px;top:36px;padding:14px;border-radius:16px;background:{C["surface"]};box-shadow:0 8px 24px rgba(20,20,19,.14)'>
      <div style='display:flex;gap:10px;align-items:center'><div style='width:46px;height:46px;border-radius:10px;background:url({img("living-03.jpg")}) center/cover'></div>
       <div><div style='font:600 14px BVP'>2-bed apartment</div><div class='num' style='font-size:14px;color:{C["clay"]}'>12.5M ₫/month</div></div></div>
      <div style='font:600 13px BVP;color:{C["ink3"]};margin:12px 0 6px'>Sat 13</div>
      <div style='display:flex;gap:6px'>{chip("9:00", 1)}{chip("10:00", 0)}{chip("14:00", 1)}</div>
      <div style='display:flex;gap:6px;margin-top:6px'>{chip("15:00", 0)}{chip("18:00", 1)}{chip("19:00", 0)}</div>
      <div style='margin-top:12px;padding:9px 0;border-radius:10px;background:{C["ink"]};color:#fff;text-align:center;font:600 14px BVP'>Request a viewing</div></div>"""


def _pills_ember(items):
    return "<div style='display:flex;flex-wrap:wrap;gap:6px'>" + "".join(
        f"<div style='padding:6px 11px;border-radius:999px;border:1px solid {C['line']};background:{C['surface']};font:500 13.5px BVP;color:{C['ink']}'>{p}</div>"
        for p in items) + "</div>"


EMBER_SLIDES_2 = (
    ("160-ember-slide-1", lambda: intro_ember_copy("TrueNest Rental Assistant", "Find a rental,", "effortlessly",
                                                   ("Budget & area", "Photos of every home", "Request a viewing time"), EMBER_CHOT, 30,
                                                   "No comment spam.<br>No repeating yourself to every agent.")),
    ("161-ember-slide-2", lambda: intro_ember_copy("TrueNest Rental Assistant", "Only homes", "that fit", (), EMBER_CHOT, 30,
                                                   "Budget, area, bedrooms:<br>Ember filters for you.", _ember_fit(), _pills_ember(_E_PILLS_2))),
    ("162-ember-slide-3", lambda: intro_ember_copy("TrueNest Rental Assistant", "Book a viewing", "in the app", (), EMBER_CHOT, 30,
                                                   "The agent confirms the time.", _ember_book_hours(), _pills_ember(_E_PILLS_3))),
)


# Ban 3 (Khanh duyet nguyen van 06/12) - ban de dan vao BotFather
DAISY_PILLS_2_V3 = ("Telegram, Zalo, WhatsApp", "Tự tạo thẻ căn", "Gợi ý khách hợp")
DAISY_SUB_2_V3 = "Chuyển tiếp tin, Daisy tạo thẻ căn."
DAISY_SLIDES_3 = (
    ("164-daisy-slide-1", lambda: intro_daisy_m()),
    ("165-daisy-slide-2", lambda: intro_daisy_slide("Lưu tin vào kho", "", _pills_daisy(DAISY_PILLS_2_V3), _screen_saved(True),
                                                    _sub_daisy(DAISY_SUB_2_V3))),
    ("166-daisy-slide-3", lambda: intro_daisy_slide("Chốt lịch xem", "", _pills_daisy(DAISY_PILLS_3),
                                                    _screen_viewing("Daisy nhắc bạn, Ember nhắc khách."),
                                                    _sub_daisy("Khách tự đặt, Daisy chốt lịch."))),
)
_E_PILLS_1_V3 = ("Budget & area", "Your number stays private", "Request a viewing time")
# ban 4 (Khanh duyet nguyen van 06/12): khung 1 Ember doi "Budget & area" -> "Homes from many agents"
_E_PILLS_1_V4 = ("Homes from many agents", "Your number stays private", "Request a viewing time")
_E_PILLS_2_V3 = ("Tell us once", "Areas you choose", "Only matching homes")
EMBER_SLIDES_3 = (
    ("168-ember-gioi-thieu-640x360", lambda: intro_ember_copy("TrueNest Rental Assistant", "Find a rental,", "effortlessly",
                                                   _E_PILLS_1_V3, EMBER_CHOT, 30,
                                                   "No comment spam.<br>No repeating yourself to every agent.")),
    ("169-ember-slide-2", lambda: intro_ember_copy("TrueNest Rental Assistant", "Only homes", "that fit", (), EMBER_CHOT, 30,
                                                   "Budget, area, bedrooms:<br>Ember filters for you.", _ember_fit(), _pills_ember(_E_PILLS_2_V3))),
    ("170-ember-slide-3", lambda: intro_ember_copy("TrueNest Rental Assistant", "Book a viewing", "in the app", (), EMBER_CHOT, 30,
                                                   "The agent confirms the time.", _ember_book_hours(), _pills_ember(_E_PILLS_3))),
)


# Slide show (Khanh chon 06/12). Chu khung 2, 3 lay tu mo ta bot, CHO KHANH DUYET NGUYEN VAN.
DAISY_SLIDES = (
    ("147-daisy-slide-1", lambda: intro_daisy_m()),
    ("148-daisy-slide-2", lambda: intro_daisy_slide("Lưu tin vào kho", "", "<div style='height:66px'></div>", _screen_saved(), _sub_daisy("Chuyển tiếp tin Telegram, Zalo, WhatsApp, Daisy tự lưu."))),
    ("149-daisy-slide-3", lambda: intro_daisy_slide("Chốt lịch xem", "", "<div style='height:66px'></div>", _screen_viewing(), _sub_daisy("Khách tự đặt, Daisy chốt lịch."))),
)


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


def robot_compare():
    opts = [("Daisy · robot hiện tại (landing)", (ROBOT, C["clay"], "#ffffff"))] + \
           [(lab, (ic, bg, fg)) for k, (_, lab, ic, bg, fg) in ROBOT_AV.items() if k.startswith("d")] + \
           [("Ember · ngọn lửa (05)", AV["ember"])] + \
           [(lab, (ic, bg, fg)) for k, (_, lab, ic, bg, fg) in ROBOT_AV.items() if k.startswith("e")]
    rows = "".join(f"""<div style='display:flex;gap:12px;padding:7px 14px;align-items:center'>{avatar_html_small(*a, 54)}
      <div style='flex:1;min-width:0;border-bottom:1px solid #e6e6e6;padding-bottom:9px;display:flex;justify-content:space-between;align-items:center'>
       <b style='font:600 15.5px BVP'>{lab}</b><div style='display:flex;gap:8px;align-items:center'>{avatar_html_small(*a, 28)}{avatar_html_small(*a, 20)}</div></div></div>"""
                   for lab, a in opts)
    return page(390, 844, f"""<div style='background:#fff;height:844px'>
     <div style='padding:50px 16px 8px;font:600 20px BVP;text-align:center;border-bottom:1px solid #eee'>Chats</div>{rows}
     <div style='margin:12px 16px 0;font-size:12px;line-height:1.45;color:#707070'>Mỗi dòng: cỡ 54 px (danh sách chat), 28 px và 20 px (nhắc tên, thông báo). Mô phỏng nền Telegram sáng.</div></div>""")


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
    # vong 2, 05/12
    ("17-logo-D-chu-T-mai-nha", 1200, 630, lambda: logo_sheet("D", "Chữ T, thanh ngang là mái nhà", "Chữ cái đầu của TrueNest, giữa thanh ngang nhô thành mái. Rõ ở 16px, nhưng vẫn có thể đọc thành mũi tên lên.")),
    ("18-logo-E-chia-khoa-nha", 1200, 630, lambda: logo_sheet("E", "Chìa khoá có đầu là ngôi nhà", "Giao chìa khoá = cho thuê xong. Hình dài ngang nên ở 16px chi tiết răng chìa khoá mất.")),
    ("19-logo-F-khung-cua-so", 1200, 630, lambda: logo_sheet("F", "Khung cửa sổ vòm", "Nhìn từ trong căn ra: nhà để ở, không phải để bán. Ở 16px còn thấy được khung và chữ thập.")),
    ("20-logo-G-ghim-nha", 1200, 630, lambda: logo_sheet("G", "Dấu ghim vị trí có ngôi nhà", "Căn ở đúng chỗ, đúng khu Đà Nẵng. Dễ hiểu nhất nhưng giống nhiều app bản đồ, bất động sản.")),
    ("21-logo-H-chi-chu", 1200, 630, lambda: logo_sheet("H", "Chỉ dùng chữ", "Không có hình: tên TrueNest, chữ Nest màu cam. Ô nhỏ (tab, ảnh tròn) dùng chữ tn.")),
    *[(f, 640, 640, (lambda ic=ic, bg=bg, fg=fg: avatar(ic, bg, fg))) for f, _, ic, bg, fg in ROBOT_AV.values()],
    ("28-so-sanh-robot-trong-danh-sach-chat", 390, 844, robot_compare),
    # vong 3, 05/12
    ("29-daisy-CHOT-640-robot-landing-nen-cam", 640, 640, lambda: avatar(*AV["daisy"])),
    ("30-logo-I-nha-trong-long-to", 1200, 630, lambda: logo_sheet("I", "Ngôi nhà ngồi trong lòng tổ", "Nhà vẽ nét, chân nhà mở xuống lòng tổ hai vòng. Không có chấm tròn nào nên không đọc thành mặt.")),
    ("31-logo-J-mai-la-net-to-dan", 1200, 630, lambda: logo_sheet("J", "Mái nhà là các nét tổ đan chéo", "Hai nét cong chéo nhau ở đỉnh như cọng rơm, thân nhà đặc có cửa. Ở 16 px nét đan thành mái nhọn bình thường.")),
    ("32-logo-K-to-om-chan-nha", 1200, 630, lambda: logo_sheet("K", "Tổ ôm phần chân ngôi nhà", "Nhà đặc, vòng tổ quấn ngang chân nhà, có viền tách. Khối đặc nên rõ nhất ở cỡ nhỏ.")),
    ("33-logo-L-nha-ghep-tu-net-to", 1200, 630, lambda: logo_sheet("L", "Ngôi nhà ghép từ nét tổ", "Tường và mái là các nét cong chéo nhau như tổ chim đan. Mềm, thủ công; ở 16 px còn dáng nhà nhưng mất nét đan.")),
    ("34-logo-M-to-ba-net-toi-gian", 1200, 630, lambda: logo_sheet("M", "Tổ tối giản ba nét + mái nhà", "Mái nhà đặt trên ba nét tổ xếp tầng. Gọn nhất; ở 16 px ba nét sát nhau thành một mảng.")),
    ("35-so-sanh-logo-to-nha", 1200, 630, logo_compare),
    *[(f, 640, 640, (lambda ic=ic: avatar(ic, C["ink"], C["clay_d"]))) for f, (_, ic) in EMBER_NEW.items()],
    ("41-so-sanh-ember-canh-daisy-chot", 390, 844, ember_compare),
    # vong 4, 05/12: di sau K + Ember bat buoc la robot
    ("42-logo-Ka-to-mot-net-bat", 1200, 630, lambda: logo_sheet("Ka", "K · tổ một nét như cái bát", "Nhà đặc, cửa khoét rỗng, một nét tổ dày bên dưới như cái bát. Gọn nhất trong họ K.")),
    ("43-logo-Kb-to-hai-net-dan", 1200, 630, lambda: logo_sheet("Kb", "K · tổ hai nét đan, dày mỏng khác nhau", "Nét dày ôm chân nhà, nét mảnh đan chéo qua. Ở 16 px nét mảnh gần như mất.")),
    ("44-logo-Kc-mai-bo-tron", 1200, 630, lambda: logo_sheet("Kc", "K · mái bo tròn kiểu đầu robot Daisy", "Mọi góc nhà bo tròn như đầu robot Daisy, cửa hình viên thuốc. Cùng họ với Daisy rõ nhất.")),
    ("45-logo-Kd-khoang-am-chu-T", 1200, 630, lambda: logo_sheet("Kd", "K · khoảng rỗng trong nhà là chữ T", "Cửa khoét thành chữ T (TrueNest). Ở 32 px thấy chữ T; ở 16 px chỉ còn như cửa sổ.")),
    ("46-logo-Ke-don-sac", 1200, 630, lambda: logo_sheet("Ke", "K · đơn sắc, đặt được trên ảnh", "Một màu, cửa là lỗ thủng thật, nhà và tổ tách bằng khoảng trống: không cần màu nền để tách nét.")),
    ("47-logo-Ke-tren-nen-anh", 1200, 630, ke_on_photos),
    ("48-logo-chu-ngang-dau-landing", 1200, 630, lockups),
    ("49-so-sanh-K-goc-va-bien-the", 1200, 630, lambda: logo_compare(["K"] + K_VARIANTS, "SO SÁNH K GỐC VỚI 5 BIẾN THỂ · vòng 4", "K")),
    *[(f, 640, 640, (lambda ic=ic: avatar(ic.replace("{bg}", C["ink"]), C["ink"], C["clay_d"]))) for f, (_, ic) in EMBER_BOT.items()],
    ("54-so-sanh-ember-bot-canh-daisy", 390, 844, ember_bot_compare),
    # vong 5, 05/12: Ka day to bo tron; Ember cung phong cach robot Daisy
    ("56-logo-Kf-Ka-day-to-bo-vua", 1200, 630, lambda: logo_sheet("Kf", "Ka · đáy tổ bo tròn vừa", "Giữ nguyên nhà của Ka; nét tổ từ hình chữ V nông đổi thành đáy tròn như lòng bát.")),
    ("57-logo-Kg-Ka-day-to-bo-nhieu", 1200, 630, lambda: logo_sheet("Kg", "Ka · đáy tổ bo tròn nhiều", "Tổ gần thành nửa vòng tròn chữ U, ôm sâu hơn quanh chân nhà.")),
    ("58-so-sanh-Ka-goc-va-Ka-bo-tron", 1200, 630, lambda: logo_compare(["Ka", "Kf", "Kg"], "SO SÁNH Ka GỐC ↔ Ka ĐÁY TỔ BO TRÒN · vòng 5 · cột: 112 · 64 / 32 / 16 px · ảnh tròn 54/28/20 · nền tối", "Ka")),
    ("59-logo-Ka-bo-tron-chu-ngang", 1200, 630, lambda: lockups(("Ka", "Kf", "Kg"))),
    *[(f, 640, 640, (lambda ic=ic, f=f: avatar(ic, *EMBER_DAISY_COLORS[f[:2]]))) for f, (_, ic) in EMBER_DAISY.items()],
    ("63-so-sanh-ember-kieu-daisy", 390, 844, lambda: ember_bot_compare(EMBER_DAISY)),
    # vong 6, 05/12: Ember CHOT 62; logo huong moi
    ("65-ember-CHOT-640-kieu-daisy-nen-kem", 640, 640, lambda: avatar(EMBER_DAISY["62-ember-kieu-daisy-nen-kem"][1], C["surface2"], C["clay"])),
    ("66-ember-CHOT-gioi-thieu-640x360", 640, 360, intro_ember_62),
    ("67-logo-Na-bong-bong-chat-mai-nha", 1200, 630, lambda: logo_sheet("Na", "Bong bóng chat có ngôi nhà bên trong", "TrueNest là trợ lý nói chuyện trong Telegram: bong bóng tin nhắn chứa ngôi nhà khoét rỗng. Không có nét tổ.")),
    ("68-logo-Nb-nha-robot", 1200, 630, lambda: logo_sheet("Nb", "Ngôi nhà là một con robot", "Nhà bo góc có ăng-ten và hai mắt khe dọc như Daisy: cùng họ với Daisy và Ember. Cố ý là gương mặt (linh vật), khác lỗi «vô tình thành mặt» của A, C.")),
    ("69-logo-Nc-to-nhin-tu-tren", 1200, 630, lambda: logo_sheet("Nc", "Tổ nhìn từ trên xuống, nhà ở giữa", "Hai vòng cung xoay như cọng rơm quấn, ngôi nhà nhỏ ở tâm. Ở 16 px dễ đọc thành vòng xoay đang tải.")),
    ("70-logo-Nd-nha-mot-net-chu-n", 1200, 630, lambda: logo_sheet("Nd", "Ngôi nhà vẽ một nét, cửa là chữ n", "Khung nhà một nét liền, cửa vòm là chữ n của Nest. Nét, không khối: nhẹ hơn họ K.")),
    ("71-so-sanh-huong-moi-canh-Ka-Kg", 1200, 630, lambda: logo_compare(["Ka", "Kg", "Na", "Nb", "Nc", "Nd"], "SO SÁNH HƯỚNG MỚI (Na–Nd) CẠNH Ka, Kg · vòng 6", "Ka")),
    ("72-logo-huong-moi-chu-ngang", 1200, 630, lambda: lockups(("Ka", "Kg", "Na", "Nb", "Nc", "Nd"))),
    # vong 7, 05/12: phac huong logo + 3 phuong an chu anh gioi thieu Ember
    *[(f, 600, 315, (lambda f=f, n=n, d=d, m=m: sketch(f[:2], n, d, m))) for f, n, d, m in SKETCHES],
    *[(f, 640, 360, (lambda a=a, b=b, c=c, d=d: intro_ember_copy(a, b, c, d))) for f, a, b, c, d in EMBER_COPY],
    # vong 8, 05/12
    *[(f, 600, 315, (lambda f=f, n=n, d=d, m=m: sketch(f[:2], n, d, m))) for f, n, d, m in SKETCHES_8],
    ("86-tong-hop-moi-huong-da-thu", 1200, 630, overview),
    ("87-ember-CHOT-gioi-thieu-B-640x360", 640, 360, lambda: intro_ember_copy(*EMBER_COPY[1][1:])),
    # vong 9, 05/12: bien the M
    ("88-logo-Ma-net-dam", 1200, 630, lambda: logo_sheet("Ma", "M · nét đậm", "Giữ ba nét tổ + mái, nét dày hơn (6–7 thay vì 5), mái rộng hơn. Đỡ dính hơn M gốc ở 16 px.")),
    ("89-logo-Mb-hai-net-to", 1200, 630, lambda: logo_sheet("Mb", "M · mái + hai nét tổ", "Bớt một nét tổ, khoảng hở rộng ra: rõ nhất ở 16 px, nhưng bớt cảm giác tổ đan.")),
    ("90-logo-Mc-chi-to-khong-nha", 1200, 630, lambda: logo_sheet("Mc", "M · chỉ tổ, không nhà", "Bỏ mái nhà, chỉ còn ba nét tổ hẹp dần. Trừu tượng nhất; có thể đọc thành ký hiệu sóng hay chồng bát.")),
    ("91-logo-Md-nha-nho-dac", 1200, 630, lambda: logo_sheet("Md", "M · ngôi nhà nhỏ đặc trên tổ", "Mái nét thay bằng một ngôi nhà nhỏ đặc nằm trên ba nét tổ mảnh. Ở 16 px nhà thành một chấm.")),
    ("92-logo-Me-dau-net-vuong", 1200, 630, lambda: logo_sheet("Me", "M · đầu nét vuông", "Như M gốc nhưng đầu nét cắt vuông, đỉnh mái nhọn: cứng, kiểu chữ in hơn là nét tay.")),
    ("93-so-sanh-M-va-bien-the", 1200, 630, lambda: logo_compare(["M", "Ma", "Mb", "Mc", "Md", "Me"], "SO SÁNH M GỐC VỚI 5 BIẾN THỂ · vòng 9", "M")),
    ("94-logo-M-chu-ngang", 1200, 630, lambda: lockups(("M", "Ma", "Mb", "Mc", "Md", "Me"))),
    # vong 10, 05/12: Ember chinh thuc chu da duyet; M mo dan
    ("95-ember-CHOT-gioi-thieu-640x360", 640, 360, lambda: intro_ember_copy(
        "TrueNest Rental Assistant", "Tell me what you need.", "I'll bring the homes.",
        ("Budget & area", "Photos of every home", "Request a viewing time"))),
    ("96-logo-Mf-mo-dan-xuong-duoi", 1200, 630, lambda: logo_sheet("Mf", "M · nét tổ mờ dần xuống dưới", "Ba nét tổ cách đều, khe ≥ 1 px ở 16 px; độ đậm 100 % → 70 % → 45 % từ trên xuống. Nét nhạt nhất tương phản 2,2 với nền.")),
    ("97-logo-Mg-mo-dan-len-tren", 1200, 630, lambda: logo_sheet("Mg", "M · nét tổ mờ dần lên trên", "Như Mf nhưng ngược lại: nét dưới đậm nhất, nét sát mái nhạt nhất (45 %). Đáy tổ nặng, mái nổi rõ.")),
    ("98-logo-Mh-net-mong-dan", 1200, 630, lambda: logo_sheet("Mh", "M · nét tổ mỏng dần, không làm mờ", "Mờ dần bằng độ dày (5 → 4 → 3) thay vì độ trong: mọi nét vẫn đủ màu, in một màu hay favicon vẫn giữ.")),
    ("99-so-sanh-M-mo-dan", 1200, 630, lambda: logo_compare(["M", "Mb", "Mf", "Mg", "Mh"], "SO SÁNH M GỐC, Mb VỚI BA BẢN MỜ DẦN · vòng 10", "M")),
    ("100-logo-M-mo-dan-chu-ngang", 1200, 630, lambda: lockups(("M", "Mb", "Mf", "Mg", "Mh"))),
    ("101-logo-Mi-mai-to-46", 1200, 630, lambda: logo_sheet("Mi", "Mf · mái to (46 % chiều cao khối)", "Mái rộng 40 đơn vị, cao 21; ba nét tổ dày 3,4, mờ 100/70/45 %. Khe tổ 1,37 và 1,30 px ở 16 px; khe mái–tổ 1,13 px.")),
    ("102-logo-Mj-mai-rong-49", 1200, 630, lambda: logo_sheet("Mj", "Mf · mái rộng bằng tổ (49 %)", "Mái rộng 44 đơn vị = nét tổ trên cùng, cao 23. Khe tổ 1,24 và 1,17 px ở 16 px; khe mái–tổ 1,07 px.")),
    ("103-logo-Mk-mai-cao-54", 1200, 630, lambda: logo_sheet("Mk", "Mf · mái rất to, dựng cao (54 %)", "Muốn mái chiếm 55 % mà khe vẫn ≥ 1 px thì mái phải hẹp lại (30 đơn vị) và dựng cao. Khe 1,12 / 1,05 px; mái–tổ 1,01 px (sát ngưỡng).")),
    ("104-logo-Ms-ban-co-nho", 1200, 630, lambda: logo_sheet("Ms", "Bản cỡ nhỏ (favicon ≤ 32 px): hình Mi, mờ 100/82/64 %", "Nét nhạt nhất 64 %: tương phản 3,01 (nền sáng) và 3,30 (nền tối), đạt ngưỡng 3. Bản lớn giữ 100/70/45 %.")),
    ("105-so-sanh-Mf-mai-to", 1200, 630, lambda: logo_compare(["Mf", "Mi", "Mj", "Mk", "Ms"], "SO SÁNH Mf HIỆN TẠI VỚI BA MỨC MÁI TO + BẢN CỠ NHỎ · vòng 11", "Mf")),
    ("106-logo-Mf-mai-to-chu-ngang", 1200, 630, lambda: lockups(("Mf", "Mi", "Mj", "Mk", "Ms"))),
    ("107-logo-Ra-khoi-tron", 1200, 630, lambda: logo_sheet("Ra+Ra1", "Ra · khối tròn", R_NOTE["Ra"])),
    ("108-logo-Rb-cung-goc", 1200, 630, lambda: logo_sheet("Rb+Rb1", "Rb · cùng góc", R_NOTE["Rb"])),
    ("109-logo-Rc-hai-canh-xien", 1200, 630, lambda: logo_sheet("Rc+Rc1", "Rc · hai cạnh xiên chung", R_NOTE["Rc"])),
    ("110-Ra-ban-co-nho", 1200, 630, lambda: small_options("Ra", R_SMALL)),
    ("111-Rb-ban-co-nho", 1200, 630, lambda: small_options("Rb", R_SMALL)),
    ("112-Rc-ban-co-nho", 1200, 630, lambda: small_options("Rc", R_SMALL)),
    ("113-so-sanh-R-voi-Mf-goc", 1200, 630, lambda: logo_compare(["Mf", "Ra+Ra1", "Rb+Rb1", "Rc+Rc1"], "SO SÁNH Mf GỐC VỚI BA PHƯƠNG ÁN R · vòng 12 · ≤ 32 px dùng bản cỡ nhỏ 1", "Mf")),
    ("114-logo-R-chu-ngang", 1200, 630, lambda: lockups(("Mf", "Ra", "Rb", "Rc"))),
    ("115-Ra-to-mong", 1200, 630, lambda: logo_compare(["Mf", "Ra+Ra1", "Ra45", "Ra40"], "Ra · BA NÉT TỔ MỎNG LẠI (mái giữ 5,5) · vòng 13", "Mf")),
    ("116-Rb-to-mong", 1200, 630, lambda: logo_compare(["Mf", "Rb+Rb1", "Rb45", "Rb40"], "Rb · BA NÉT TỔ MỎNG LẠI (mái giữ 5,5) · vòng 13", "Mf")),
    ("117-Rc-to-mong", 1200, 630, lambda: logo_compare(["Mf", "Rc+Rc1", "Rc45", "Rc40"], "Rc · BA NÉT TỔ MỎNG LẠI (mái giữ 5,5) · vòng 13", "Mf")),
    ("118-logo-R-to-mong-chu-ngang", 1200, 630, lambda: lockups(("Ra45", "Ra40", "Rb45", "Rb40", "Rc45", "Rc40"))),
    *[(f, 640, 640, (lambda ic=ic: avatar(ic.replace("{bg}", C["surface2"]), C["surface2"], C["clay"]))) for f, (_, ic) in EMBER_EYES.items()],
    ("128-Rc-le-Mf", 1200, 630, lambda: logo_compare(["Mf", "Rc45+Rc45s", "RcF+RcFs", "RcT+RcTs"], "Rc CHỐT (mái 5,5 · tổ 4,5) · LỀ TỚI MÉP Ô BẰNG Mf · vòng 14", "Mf")),
    ("129-ember-CHOT-121-640", 640, 640, lambda: avatar(EMBER_CHOT, C["surface2"], C["clay"])),
    ("130-ember-CHOT-121-gioi-thieu-640x360", 640, 360, lambda: intro_ember_copy(
        "TrueNest Rental Assistant", "Tell me what you need.", "I'll bring the homes.",
        ("Budget & area", "Photos of every home", "Request a viewing time"), EMBER_CHOT)),
    ("131-so-sanh-ember-121-canh-daisy", 390, 844, lambda: ember_bot_compare(
        {"121-ember-cu": ("Ember trước · lửa nét, mắt vạch", EMBER_EYES["121-ember-lua-net-mat-vach"][1]),
         "R-ember-chot": ("Ember chốt · robot Daisy, nền kem", EMBER_CHOT)})),
    ("133-og-landing-ember-cau-ngan", 1200, 630, lambda: og_landing("Rc", (EMBER_CHOT, C["surface2"], C["clay"]), "Nói một lần, nhận căn từ nhiều môi giới")),
    ("134-og-landing-ember-cau-ngan", 1200, 630, lambda: og_landing("Rc", (EMBER_CHOT, C["surface2"], C["clay"]), "Tìm nhà thuê không tốn sức")),
    ("135-og-landing-ember-cau-ngan", 1200, 630, lambda: og_landing("Rc", (EMBER_CHOT, C["surface2"], C["clay"]), "Tìm nhà thuê nhẹ nhàng, không hỏi từng nơi")),
    ("136-og-landing-ember-cau-ngan", 1200, 630, lambda: og_landing("Rc", (EMBER_CHOT, C["surface2"], C["clay"]), "Một yêu cầu, nhiều đề xuất")),
    ("138-og-landing-EN-mau", 1200, 630, lambda: og_landing("RcF", (EMBER_CHOT, C["surface2"], C["clay"]), "Find a rental, effortlessly", "en")),
    # Khanh 06/12: «Phần Daisy thì ghi là manage listing, clients cỏordinate, all in one place»
    # Khanh chon 06/12: tieu de anh gioi thieu Ember = «Find a rental, effortlessly» (thay 2 dong cu), chu to hon cho de doc tren dien thoai
    ("144-ember-gioi-thieu-find-a-rental", 640, 360, lambda: intro_ember_copy(
        "TrueNest Rental Assistant", "Find a rental,", "effortlessly",
        ("Budget & area", "Photos of every home", "Request a viewing time"), EMBER_CHOT, 34)),
    # Khanh duyet nguyen van 06/12 (ban A): them dong noi kho cua nguoi thue
    ("146-ember-gioi-thieu-them-noi-kho", 640, 360, lambda: intro_ember_copy(
        "TrueNest Rental Assistant", "Find a rental,", "effortlessly",
        ("Budget & area", "Photos of every home", "Request a viewing time"), EMBER_CHOT, 30,
        "No comment spam.<br>No repeating yourself to every agent.")),
    ("145-daisy-gioi-thieu-trang-moi-gioi", 640, 360, intro_daisy_m),
    *[(n, 640, 360, f) for n, f in DAISY_SLIDES],
    *[(n, 640, 360, f) for n, f in EMBER_SLIDES],
    *[(n, 640, 360, f) for n, f in DAISY_SLIDES_2],
    *[(n, 640, 360, f) for n, f in EMBER_SLIDES_2],
    *[(n, 640, 360, f) for n, f in DAISY_SLIDES_3],
    *[(n, 640, 360, f) for n, f in EMBER_SLIDES_3],
    ("172-ember-gioi-thieu-640x360", 640, 360, lambda: intro_ember_copy("TrueNest Rental Assistant", "Find a rental,", "effortlessly",
                                                   _E_PILLS_1_V4, EMBER_CHOT, 30,
                                                   "No comment spam.<br>No repeating yourself to every agent.")),
    # 06/12: Telegram phong anh 640 len ~1.100-1.200 px that -> mo. Ve lai 960x540 bang ti le 1,5 (khong phong anh)
    *[(n.replace("-slide-", "-slide-960-"), 640, 360, f) for n, f in
      (("174-daisy-slide-1", DAISY_SLIDES_3[0][1]), ("175-daisy-slide-2", DAISY_SLIDES_3[1][1]), ("176-daisy-slide-3", DAISY_SLIDES_3[2][1]),
       ("178-ember-slide-1", lambda: intro_ember_copy("TrueNest Rental Assistant", "Find a rental,", "effortlessly",
                                                      _E_PILLS_1_V4, EMBER_CHOT, 30,
                                                      "No comment spam.<br>No repeating yourself to every agent.")),
       ("179-ember-slide-2", EMBER_SLIDES_3[1][1]), ("180-ember-slide-3", EMBER_SLIDES_3[2][1]))],
    ("143-og-landing-EN-ban-cuoi", 1200, 630, lambda: og_landing("RcF", (EMBER_CHOT, C["surface2"], C["clay"]), "Find a rental, effortlessly", "en")),
    ("140-og-EN-daisy-a", 1200, 630, lambda: og_landing("RcF", (EMBER_CHOT, C["surface2"], C["clay"]), "Find a rental, effortlessly", "en",
                                                         "Manage listings, clients and coordination, all in one place")),
    ("141-og-EN-daisy-b", 1200, 630, lambda: og_landing("RcF", (EMBER_CHOT, C["surface2"], C["clay"]), "Find a rental, effortlessly", "en",
                                                         "Listings, clients and viewings, all in one place")),
    ("139-og-landing-VI-kiem", 1200, 630, lambda: og_landing("RcF", (EMBER_CHOT, C["surface2"], C["clay"]), "Tìm nhà thuê không tốn sức")),
    ("125-og-landing-dong-ember-moi", 1200, 630, lambda: og_landing("Rc", (EMBER_CHOT, C["surface2"], C["clay"]),
                                                                      "Không cần lặp lại yêu cầu tìm nhà với từng môi giới.")),
    ("126-og-ember-khong-lap-lai", 1200, 630, lambda: og_ember("Không cần lặp lại yêu cầu tìm nhà với từng môi giới.",
                                                               "Ember kết nối bạn với những môi giới có nguồn nhà phù hợp, giúp bạn so sánh minh bạch và chủ động sắp xếp lịch xem.")),
    ("127-og-ember-nhieu-de-xuat-mot-noi", 1200, 630, lambda: og_ember("Nhiều đề xuất,<br>một nơi.",
                                                                       "Không cần lặp lại yêu cầu tìm nhà với từng môi giới.")),
    ("123-so-sanh-ember-lua-co-mat", 390, 844, lambda: ember_bot_compare(
        {"62-ember-chot": ("Ember đã chốt · robot ăng-ten lửa", EMBER_DAISY["62-ember-kieu-daisy-nen-kem"][1]), **EMBER_EYES})),
]


def main():
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        only = os.environ.get("ONLY", "")
        for name, w, h, fn in SHOTS:
            if only and not name.startswith(tuple(only.split(","))):
                continue
            # anh "-960-": ve o ti le 1,5 -> 960x540 diem anh that, chu va net ve lai chu khong phong to
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1.5 if "-960-" in name else 1)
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
    # kiem bang anh xam (bo mau): o 20 px hai bot van phai phan biet duoc
    from PIL import Image
    if os.environ.get("ONLY"):
        if (OUT / "123-so-sanh-ember-lua-co-mat.png").exists():
            Image.open(OUT / "123-so-sanh-ember-lua-co-mat.png").convert("L").save(OUT / "124-so-sanh-ember-lua-co-mat-ban-xam.png")
        if (OUT / "131-so-sanh-ember-121-canh-daisy.png").exists():
            Image.open(OUT / "131-so-sanh-ember-121-canh-daisy.png").convert("L").save(OUT / "132-so-sanh-ember-121-ban-xam.png")
        return
    Image.open(OUT / "54-so-sanh-ember-bot-canh-daisy.png").convert("L").save(OUT / "55-so-sanh-ember-bot-ban-xam.png")
    Image.open(OUT / "63-so-sanh-ember-kieu-daisy.png").convert("L").save(OUT / "64-so-sanh-ember-kieu-daisy-ban-xam.png")
    print("55-so-sanh-ember-bot-ban-xam (xam)")


if __name__ == "__main__":
    main()
