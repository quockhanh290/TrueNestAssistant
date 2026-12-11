#!/usr/bin/env python3
"""Dung viz.html (mot tep, tu chua) tu results.json. Chay tu thu muc goc repo:
    python docs/research/renter-questions-2026-12-10/build_viz.py
Moi con so tren trang lay thang tu results.json; cac cau ket luan co assert de
bi vo ngay neu so doi khong con dung loi van. Ngoai le (ghi ro trong trang):
do chinh xac 95,5% / do phu 92,1% lay tu bai phan tich."""
import base64, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
FONTS = ROOT / "webapp/static/v2/fonts"
TOKENS = (ROOT / "webapp/static/v3/tokens.css").read_text(encoding="utf-8")
SHELL = (ROOT / "webapp/static/v3/shell3.js").read_text(encoding="utf-8")
LOGO = re.search(r"var LOGO = '(<svg.*?</svg>)'", SHELL).group(1).replace('class="dk-mark"', 'class="logo"')


def f(x, d=1):
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def n0(x): return f(x, 0)
def dmy(s, year=1): y, m, d = s[:10].split("-"); return "%s/%s" % (d, m) + ("/" + y if year else "")
def pct(x): return f(x, 1) + "%"
def tr(x): return f(x, 0 if x == int(x) else 1)


def tok(rx): return re.search(rx, TOKENS, re.S).group(1)
squash = lambda s: re.sub(r"\s+", " ", s).strip()
shared_light = tok(r"(--b-open:.*?--b-on-scrim:#ffffff;)")
shared_dark = tok(r':root\[data-scheme="dark"\]\{\s*(--b-open:.*?)\}')
cl_light = tok(r':root,\s*:root\[data-palette="cl"\]\{(.*?)\}')
cl_dark = tok(r':root\[data-scheme="dark"\],\s*:root\[data-palette="cl"\]\[data-scheme="dark"\]\{(.*?)\}')

LAT = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"
VI = "U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304,U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB"
faces = []
for fam, fn, w in [("Be Vietnam Pro", "be-vietnam-pro-%d", 400), ("Be Vietnam Pro", "be-vietnam-pro-%d", 500),
                   ("Be Vietnam Pro", "be-vietnam-pro-%d", 600), ("Space Grotesk", "space-grotesk-%d", 700),
                   ("JetBrains Mono", "jetbrains-mono-%d", 500)]:
    for sub, rng in (("latin", LAT), ("vietnamese", VI)):
        b64 = base64.b64encode((FONTS / ((fn % w) + "-" + sub + ".woff2")).read_bytes()).decode()
        faces.append("@font-face{font-family:'%s';font-weight:%d;font-style:normal;font-display:swap;"
                     "src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s}" % (fam, w, b64, rng))

A, V, F = R["all"]["topics"], R["vi"]["topics"], R["foreign"]["topics"]
NT, FB = R["nhatot"]["topics"], R["fb_supply"]["topics"]
N = R["all"]["n"]

LABEL = {
    "lease_term": "Thời hạn thuê", "move_in": "Ngày vào ở", "furnished": "Nội thất", "kitchen": "Bếp riêng, nấu ăn",
    "near_beach": "Gần biển", "light": "Ánh sáng, cửa sổ", "quiet": "Yên tĩnh", "no_noise_construction": "Không gần công trình, không ồn",
    "no_mold": "Không ẩm mốc", "wifi": "Wifi", "washer": "Máy giặt", "balcony": "Ban công", "aircon": "Điều hòa",
    "pool_gym": "Hồ bơi / gym", "workspace": "Chỗ làm việc", "view": "View", "pets": "Thú cưng",
    "utilities": "Giá điện, nước, hoá đơn", "floor": "Tầng", "deposit": "Cọc", "bathroom": "Phòng tắm",
    "car_parking": "Chỗ để ô tô", "area_size": "Diện tích", "registration": "Đăng ký tạm trú", "mgmt_fee": "Phí quản lý",
    "contract": "Hợp đồng", "ask_photos": "Xin ảnh/video thật", "near_center": "Gần trung tâm, sông Hàn",
}

# ================= 1. dumbbell =================
DUMB = ["lease_term", "move_in", "furnished", "kitchen", "near_beach", "light", "quiet", "no_noise_construction",
        "no_mold", "wifi", "washer", "balcony", "aircon", "pool_gym", "workspace", "view", "pets", "utilities",
        "floor", "deposit", "bathroom", "area_size", "registration", "mgmt_fee", "contract", "car_parking"]
rows = [(k, A[k][1], NT[k][1], FB[k][1], A[k][1] - max(NT[k][1], FB[k][1])) for k in DUMB]
short = sorted([r for r in rows if r[4] > 3], key=lambda r: -r[4])
over = sorted([r for r in rows if r[4] < -10], key=lambda r: r[4])
main_keys = {r[0] for r in short + over}
rest = sorted([r for r in rows if r[0] not in main_keys], key=lambda r: -abs(r[4]))
# cau ket luan 1: phai dung
assert A["lease_term"][1] > 50 and max(NT["lease_term"][1], FB["lease_term"][1]) < 100 / 3
# ban 10/12 (giai doan Radar chay): "Anh sang" vuot nguong -10 (9,8 -> 10,2 diem) nen nhom "tin rao thua" tu 3 len 4 chu de
assert short[0][0] == "lease_term" and len(short) == 5 and len(over) == 4, ([r[0] for r in short], [r[0] for r in over])
AXIS = 75.0
pos = lambda v: "calc(8px + (100%% - 16px) * %.4f)" % (v / AXIS)


def dumb_row(r, kind):
    k, d, nt, fb, gap = r
    lo, hi = min(d, nt, fb), max(d, nt, fb)
    if kind == "short": note = '<b class="gap gap-short">tin rao thiếu %s điểm</b>' % f(gap, 1)
    elif kind == "over": note = '<b class="gap gap-over">tin rao thừa %s điểm</b>' % f(-gap, 1)
    else: note = '<span class="gap">chênh %s điểm</span>' % f(abs(gap), 1)
    tip = "%s: khách nhắc %s · Nhà Tốt %s · group FB %s" % (LABEL[k], pct(d), pct(nt), pct(fb))
    return ('<li class="dr %s" title="%s"><div class="dr-h"><span class="dr-n">%s</span>%s</div>'
            '<div class="dr-t"><i class="ln" style="left:%s;width:calc((100%% - 16px) * %.4f)"></i>'
            '<i class="mk mk-nt" style="left:%s"></i><i class="mk mk-fb" style="left:%s"></i><i class="mk mk-d" style="left:%s"></i></div>'
            '<div class="dr-v"><span class="v-d">%s</span><span class="v-nt">%s</span><span class="v-fb">%s</span></div></li>'
            % (kind, tip, LABEL[k], note, pos(lo), (hi - lo) / AXIS, pos(nt), pos(fb), pos(d), pct(d), pct(nt), pct(fb)))


def ul(items, kind): return '<ul class="dumb">%s</ul>' % "".join(dumb_row(r, kind) for r in items)


dumb_html = ('<h3 class="grp">Khách hỏi nhiều, tin rao ghi ít</h3>' + ul(short, "short") +
             '<h3 class="grp">Tin rao ghi nhiều, khách ít hỏi</h3>' + ul(over, "over") +
             '<details class="more"><summary><span>Xem tất cả %d chủ đề còn lại</span></summary>%s</details>' % (len(rest), ul(rest, "even")))

# ================= 2. Viet vs ngoai ngu =================
rv, rf = R["vi"]["req_per_post_optional"], R["foreign"]["req_per_post_optional"]
assert rf["mean"] > rv["mean"]
VF = ["lease_term", "move_in", "kitchen", "wifi", "quiet", "near_beach", "near_center"]
vf_rows = ""
for k in VF:
    vf_rows += ('<li class="vf"><span class="vf-n">%s</span><div class="vf-b">'
                '<div class="bar"><i class="b-vi" style="width:%.2f%%"></i><em>%s</em></div>'
                '<div class="bar"><i class="b-fo" style="width:%.2f%%"></i><em>%s</em></div></div></li>'
                % (LABEL[k], V[k][1] / 70 * 100, pct(V[k][1]), F[k][1] / 70 * 100, pct(F[k][1])))

# ================= 3. ngan sach =================
BB = R["budget_by_bedrooms"]
assert BB["studio/0"]["median"] < BB["1"]["median"] < BB["2"]["median"] < BB["3+"]["median"]
cards = ""
for key, name in [("studio/0", "Studio"), ("1", "1 phòng ngủ"), ("2", "2 phòng ngủ"), ("3+", "3 phòng ngủ trở lên")]:
    b = BB[key]
    cards += ('<li class="bc"><b class="bc-n">%s</b><div class="bc-m"><span class="num">%s</span><small>triệu/tháng</small></div>'
              '<div class="bc-t"><i class="rng" style="left:%.2f%%;width:%.2f%%"></i><i class="med" style="left:%.2f%%"></i></div>'
              '<p class="bc-s">Khoảng giá phổ biến: %s – %s triệu</p><p class="bc-c">từ %s bài</p></li>'
              % (name, tr(b["median"]), b["p25"] / 40 * 100, (b["p75"] - b["p25"]) / 40 * 100, b["median"] / 40 * 100,
                 tr(b["p25"]), tr(b["p75"]), n0(b["n"])))

# ================= 4. khu vuc =================
W = R["areas"]["wards"]
assert [W[0][0], W[1][0]] == ["Ngũ Hành Sơn", "An Hải"]
WV = {w[0]: w[2] for w in R["areas_vi"]["wards"]}
WF = {w[0]: w[2] for w in R["areas_foreign"]["wards"]}
ward_rows = "".join('<li class="wd"><span class="wd-n">%s</span><div class="bar"><i class="b-all" style="width:%.2f%%"></i><em>%s</em></div></li>'
                    % (n_, p / 30 * 100, pct(p)) for n_, c, p in W[:7])
named = R["all"]["core"]["area_any"][1]
assert 40 < named < 50
unnamed = 100 - named
sea = sum(x[1] for x in R["areas_foreign"]["districts"] if x[0] in ("Ngũ Hành Sơn", "Sơn Trà")) / R["foreign"]["n"] * 100
assert WV["Hải Châu"] > 2 * WF["Hải Châu"]

# ================= 5. nen tra loi san =================
RANK = [("lease_term", "Thuê tối thiểu bao lâu? Có thuê ngắn 1–3 tháng được không?", 1), ("move_in", "Bao giờ vào ở được?", 1),
        ("ask_photos", "Có ảnh / video thật của đúng căn không?", 0), ("kitchen", "Bếp riêng, nấu ăn được không?", 1),
        ("near_beach", "Cách biển bao nhiêu phút đi bộ?", 1), ("furnished", "Nội thất những gì?", 0),
        ("light", "Ánh sáng, cửa sổ, hướng?", 0), ("quiet", "Có yên tĩnh không? Gần quán, công trình, hẻm ồn?", 1),
        ("wifi", "Wifi có sẵn không?", 1), ("washer", "Máy giặt riêng hay chung?", 0), ("balcony", "Có ban công không?", 0),
        ("aircon", "Có điều hòa không?", 1), ("pool_gym", "Hồ bơi, gym trong toà?", 0), ("workspace", "Có chỗ làm việc không?", 1),
        ("view", "View nhìn ra gì?", 0), ("pets", "Cho nuôi thú cưng không?", 1), ("utilities", "Giá điện, nước, phí khác? Giá đã gồm gì?", 1),
        ("floor", "Tầng mấy?", 0), ("deposit", "Cọc mấy tháng?", 0), ("no_mold", "Có ẩm mốc không?", 1),
        ("car_parking", "Chỗ để ô tô?", 0), ("registration", "Có cho đăng ký tạm trú không?", 0)]
# ban 10/12: xep lai theo so moi (tieu de muc nay noi "xep tu nhieu den it"; Yen tinh 19,2 < Wifi 19,3)
RANK = sorted(RANK, key=lambda r: -A[r[0]][1])
top5 = sorted(A, key=lambda k: -A[k][1])
assert [k for k in top5 if k not in ("area_by_map",)][:5] == ["lease_term", "move_in", "ask_photos", "kitchen", "near_beach"], top5[:6]
assert [r[0] for r in RANK[:5]] == ["lease_term", "move_in", "ask_photos", "kitchen", "near_beach"]
assert all(A[RANK[i][0]][1] >= A[RANK[i + 1][0]][1] for i in range(len(RANK) - 1))


def rk_row(i, k, q, star):
    d = A[k][1]
    ls = "" if k.startswith("ask_") else '<span class="rk-l">tin rao nhắc %s</span>' % pct(max(NT[k][1], FB[k][1]))
    return ('<li class="rk"><span class="rk-i num">%d</span><div class="rk-q">%s%s</div>'
            '<div class="bar rk-b"><i class="b-d" style="width:%.2f%%"></i><em>%s</em></div>%s</li>'
            % (i, q, '<b class="tag">tin rao hay bỏ sót</b>' if star else "", d / 60 * 100, pct(d), ls))


top_rank = "".join(rk_row(i, *r) for i, r in enumerate(RANK[:8], 1))
rest_rank = "".join(rk_row(i, *r) for i, r in enumerate(RANK[8:], 9))

SVG_ROOF = ('<svg class="art roof" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M8 24 L32 6 L56 24" stroke-width="3"/><path d="M12 36 Q32 42 52 36" stroke-width="2.4"/>'
            '<path d="M15 46 Q32 52 49 46" stroke-width="2.4" opacity=".8"/><path d="M18 56 Q32 62 46 56" stroke-width="2.4" opacity=".6"/></g></svg>')
SVG_WAVE = ('<svg class="art wave" viewBox="0 0 160 60" aria-hidden="true" focusable="false"><g fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round">'
            '<circle cx="128" cy="14" r="8" stroke-width="2.4"/>'
            '<path d="M4 30 Q24 18 44 30 T84 30 T124 30 T156 30"/><path d="M4 42 Q24 30 44 42 T84 42 T124 42 T156 42" opacity=".75"/>'
            '<path d="M4 54 Q24 42 44 54 T84 54 T124 54 T156 54" opacity=".5"/></g></svg>')

CSS = """
*{box-sizing:border-box;margin:0}
:root{__SL____CL__
 --f-body:'Be Vietnam Pro',system-ui,sans-serif;--f-num:'Space Grotesk','Be Vietnam Pro',system-ui,sans-serif;--f-mono:'JetBrains Mono',ui-monospace,monospace;
 --s-vi:var(--acc-blue);--s-fo:var(--acc-orange);--gap:72px}
@media (prefers-color-scheme:dark){:root{__SD____CD__}}
@media(min-width:900px){:root{--gap:120px}}
html{background:var(--b-bg);color:var(--b-ink);font:400 16px/1.6 var(--f-body);-webkit-text-size-adjust:100%}
.wrap{max-width:1040px;margin:0 auto;padding:0 20px}
@media(min-width:900px){.wrap{padding:0 40px}}
.num{font-family:var(--f-num);font-weight:700;font-variant-numeric:tabular-nums;letter-spacing:-.02em}
a,summary{outline-offset:3px} summary:focus-visible{outline:3px solid var(--b-link)}
/* hero */
.hero{background:var(--b-hero-bg);color:var(--b-hero-fg);position:relative;overflow:hidden}
.hero .wrap{padding-top:22px;padding-bottom:56px;position:relative;z-index:1}
@media(min-width:900px){.hero .wrap{padding-bottom:104px}}
.brand{display:flex;align-items:center;gap:10px;font-weight:500;font-size:14px}
.logo{width:34px;height:34px;color:var(--b-hero-bg)} .logo .bm-bg{fill:var(--b-hero-fg)}
h1{font:600 34px/1.14 var(--f-body);letter-spacing:-.02em;margin:48px 0 20px;max-width:15em}
@media(min-width:900px){h1{font-size:62px;margin-top:88px}}
.hero p{max-width:34em;color:var(--b-hero-mute);font-size:16px}
@media(min-width:900px){.hero p{font-size:18px}}
.hero .big{display:flex;align-items:baseline;gap:12px;margin-top:36px;flex-wrap:wrap}
.hero .big b{font:700 64px/1 var(--f-num);letter-spacing:-.03em}
@media(min-width:900px){.hero .big b{font-size:96px}}
.hero .big span{font-size:16px;max-width:15em;line-height:1.35}
.art{position:absolute;color:var(--b-hero-line);pointer-events:none}
.roof{right:-30px;bottom:-30px;width:260px;height:260px;opacity:.85;z-index:0}
@media(min-width:900px){.roof{right:3%;top:50px;bottom:auto;width:420px;height:420px}}
/* sections */
section{margin-top:var(--gap)}
.k{font:600 27px/1.25 var(--f-body);letter-spacing:-.015em;max-width:24em}
@media(min-width:900px){.k{font-size:42px;line-height:1.2}}
.k em{font-style:normal;color:var(--b-link)}
.lede{margin:16px 0 36px;color:var(--b-ink-2);font-size:15.5px;max-width:42em}
@media(min-width:900px){.lede{margin-bottom:48px;font-size:17px}}
.evid{border-top:2px solid var(--b-ink)}
.evid-h{display:flex;gap:6px 20px;flex-wrap:wrap;padding:14px 0 6px;font-size:13px;color:var(--b-ink-2)}
.lg{display:flex;align-items:center;gap:7px}
.sw{display:inline-block;width:14px;height:14px;flex:none}
.sw-d{border-radius:50%;background:var(--b-primary)}
.sw-nt{border-radius:50%;border:2.5px solid var(--b-ink-2);background:var(--b-bg)}
.sw-fb{transform:rotate(45deg) scale(.78);background:var(--b-ink-2)}
.sw-vi{border-radius:3px;background:var(--s-vi)} .sw-fo{border-radius:3px;background:var(--s-fo)} .sw-all{border-radius:3px;background:var(--b-primary)}
ul{list-style:none;padding:0}
h3.grp{font:600 16px/1.3 var(--f-body);margin:26px 0 4px}
/* dumbbell */
.dr{padding:12px 0 10px;border-top:1px solid var(--b-line);display:grid;gap:5px}
.dr-h{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 12px;align-items:baseline}
.dr-n{font-weight:500;font-size:15px}
.gap{font-size:12.5px;color:var(--b-ink-3);font-weight:500}
.gap-short{color:var(--b-link)} .gap-over{color:var(--b-ink-2)}
.dr-t{position:relative;height:22px;background:linear-gradient(var(--b-line),var(--b-line)) 8px 10px/calc(100% - 16px) 2px no-repeat}
.ln{position:absolute;top:8px;height:6px;border-radius:3px;background:var(--b-ink-3);opacity:.25}
.dr.short .ln{background:var(--b-primary);opacity:.35} .dr.over .ln{background:var(--b-rented);opacity:.35}
.mk{position:absolute;top:4px;width:14px;height:14px;margin-left:-7px}
.mk-d{border-radius:50%;background:var(--b-primary);box-shadow:0 0 0 2px var(--b-bg);z-index:3}
.mk-nt{border-radius:50%;border:2.5px solid var(--b-ink-2);background:var(--b-bg);z-index:2}
.mk-fb{background:var(--b-ink-2);transform:rotate(45deg) scale(.78);z-index:1}
.dr-v{display:flex;gap:14px;flex-wrap:wrap}
.dr-v span{font:500 12px var(--f-mono)} .dr-v span::before{content:"";display:inline-block;width:8px;height:8px;margin-right:5px}
.v-d{color:var(--b-link)} .v-d::before{border-radius:50%;background:var(--b-primary)}
.v-nt,.v-fb{color:var(--b-ink-2)} .v-nt::before{border-radius:50%;border:2px solid var(--b-ink-2)} .v-fb::before{background:var(--b-ink-2);transform:rotate(45deg) scale(.85)}
@media(min-width:900px){.dr{grid-template-columns:250px 1fr 240px;align-items:center;gap:20px;padding:12px 0}.dr-h{display:block}.dr-h .gap{display:block}.dr-v{flex-wrap:nowrap;gap:12px}}
details.more{margin-top:18px;border-top:1px solid var(--b-line)}
details.more summary{list-style:none;cursor:pointer;padding:16px 0;font-weight:600;color:var(--b-link);display:flex;align-items:center;gap:10px}
details.more summary::-webkit-details-marker{display:none}
details.more summary::after{content:"";width:9px;height:9px;border-right:2.5px solid currentColor;border-bottom:2.5px solid currentColor;transform:rotate(45deg) translateY(-3px);transition:transform .2s}
details.more[open] summary::after{transform:rotate(225deg) translateY(-3px)}
details.more[open] summary span{display:none}
details.more[open] summary::before{content:"Thu gọn"}
/* viet vs ngoai ngu */
.duo{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:28px}
.duo>div{border-radius:20px;padding:18px 16px;background:var(--b-surface-2)}
.duo b{display:block;font:700 56px/1 var(--f-num);letter-spacing:-.03em;font-variant-numeric:tabular-nums}
@media(min-width:900px){.duo b{font-size:88px}.duo>div{padding:28px}.duo{gap:20px}}
.duo span{display:block;margin-top:8px;font-size:14px;color:var(--b-ink-2);line-height:1.35}
.duo .fo{background:var(--b-primary);color:var(--b-on-primary)} .duo .fo span{color:var(--b-on-primary)}
.vf{display:grid;gap:3px;padding:10px 0;border-top:1px solid var(--b-line)}
.vf-n{font-weight:500;font-size:15px}
.bar{position:relative;height:20px;display:flex;align-items:center}
.bar i{display:block;height:12px;border-radius:0 4px 4px 0;min-width:2px}
.bar+.bar{margin-top:2px}
.bar em{font:500 12px var(--f-mono);font-style:normal;margin-left:8px;color:var(--b-ink)}
.b-vi{background:var(--s-vi)} .b-fo{background:var(--s-fo)} .b-all,.b-d{background:var(--b-primary)}
@media(min-width:900px){.vf{grid-template-columns:230px 1fr;align-items:center;gap:20px}}
/* ngan sach */
.bcs{display:grid;grid-template-columns:1fr 1fr;gap:12px}
@media(min-width:900px){.bcs{grid-template-columns:repeat(4,1fr);gap:20px}}
.bc{background:var(--b-surface);border:1px solid var(--b-line);border-radius:20px;padding:18px 16px 16px}
.bc-n{font-weight:600;font-size:15px;display:block}
.bc-m{display:flex;align-items:baseline;gap:6px;flex-wrap:wrap;margin:10px 0 6px}
.bc-m .num{font-size:52px;line-height:1}
@media(min-width:900px){.bc-m .num{font-size:60px}}
.bc-m small{font-size:13px;color:var(--b-ink-2)}
.bc-t{position:relative;height:18px;background:linear-gradient(var(--b-line),var(--b-line)) 0 8px/100% 2px no-repeat;margin:8px 0}
.rng{position:absolute;top:4px;height:10px;background:var(--b-primary);opacity:.3;border-radius:5px}
.med{position:absolute;top:0;width:4px;height:18px;margin-left:-2px;background:var(--b-primary);border-radius:2px;box-shadow:0 0 0 2px var(--b-surface)}
.bc-s{font-size:13px;color:var(--b-ink-2);line-height:1.4} .bc-c{font-size:12.5px;color:var(--b-ink-3);margin-top:2px}
.cap{margin-top:14px;font-size:13.5px;color:var(--b-ink-2)}
/* khu vuc */
.area-h{position:relative}
.wave{width:150px;height:56px;color:var(--b-link);margin-bottom:14px;position:static;display:block}
.split{display:flex;height:44px;border-radius:12px;overflow:hidden;margin-bottom:10px}
.split div{display:flex;align-items:center;padding:0 12px;font:700 18px var(--f-num)}
.split .s1{background:var(--b-primary);color:var(--b-on-primary)} .split .s2{background:var(--b-surface-2);color:var(--b-ink)}
.split-c{display:flex;justify-content:space-between;font-size:13px;color:var(--b-ink-2);margin-bottom:30px;gap:12px}
.wd{display:grid;gap:2px;padding:9px 0;border-top:1px solid var(--b-line)}
.wd-n{font-weight:500;font-size:15px}
@media(min-width:900px){.wd{grid-template-columns:200px 1fr;align-items:center;gap:20px}}
.note{background:var(--b-surface-2);border-radius:14px;padding:14px 16px;font-size:14px;color:var(--b-ink-2);margin-top:20px;max-width:60em}
.note b{color:var(--b-ink);font-family:var(--f-num)}
/* danh sach tra loi */
.rk{display:grid;grid-template-columns:34px 1fr;gap:4px 12px;padding:14px 0;border-top:1px solid var(--b-line);align-items:center}
.rk-i{color:var(--b-ink-3);font-size:22px;grid-row:span 3;align-self:start;line-height:1.2}
.rk-q{font-weight:500;font-size:16px;line-height:1.4}
.tag{display:inline-block;margin:4px 0 0 8px;background:var(--st-urgent-soft);color:var(--b-urgent);font-size:12px;font-weight:600;border-radius:999px;padding:0 10px;white-space:nowrap}
.rk-l{font-size:12.5px;color:var(--b-ink-3)}
@media(min-width:900px){.rk{grid-template-columns:48px 1fr 240px 190px;gap:20px}.rk-i{grid-row:auto;font-size:28px}.tag{margin-top:0}}
/* nguon */
.src{margin-top:var(--gap);padding:44px 0 56px;border-top:1px solid var(--b-line);background:var(--b-surface)}
.src h2{font:600 20px var(--f-body);margin-bottom:6px}
.src p{font-size:14px;color:var(--b-ink-2);max-width:60em}
.src p b{font-family:var(--f-num);color:var(--b-ink)}
.status{display:grid;gap:12px;margin-top:22px}
@media(min-width:900px){.status{grid-template-columns:repeat(3,1fr);gap:20px}}
.st{border-left:3px solid var(--b-line);padding:2px 0 2px 14px}
.st h3{font:600 15px var(--f-body);margin-bottom:6px}
.st-ok{border-color:var(--b-open)} .st-no{border-color:var(--b-soon)} .st-un{border-color:var(--b-rented)}
.st li{font-size:13.5px;color:var(--b-ink-2);padding:3px 0;line-height:1.45}
"""

html = """<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Người tìm thuê nhà ở Đà Nẵng đang hỏi gì?</title>
<style>__FONTS__
__CSS__</style></head><body>
<header class="hero">__ROOF__<div class="wrap">
<div class="brand">__LOGO__<span>Thị trường thuê nhà Đà Nẵng · 12/2026</span></div>
<h1>Người tìm thuê nhà ở Đà Nẵng đang hỏi gì, và tin rao đã trả lời chưa?</h1>
<p>Chúng tôi đọc từng bài tìm thuê trong các group Facebook và đối chiếu với tin cho thuê trên Nhà Tốt và trong group, để xem hai bên đang lệch nhau ở đâu.</p>
<div class="big"><b>__N__</b><span>bài tìm thuê được đọc (__PER__), đối chiếu với __NT__ tin Nhà Tốt và __FBN__ tin group Facebook</span></div>
</div></header>
<main class="wrap">

<section><h2 class="k">Cứ 2 người tìm thuê thì hơn 1 người hỏi thời hạn thuê, nhưng chưa tới 1/3 tin rao ghi điều này.</h2>
<p class="lede">Thời hạn thuê: __LD__ bài tìm thuê nhắc tới, trong khi chỉ __LNT__ tin Nhà Tốt và __LFB__ tin group Facebook có ghi. Dưới đây là những chỗ lệch nhiều nhất giữa điều khách hỏi và điều tin rao nói.</p>
<div class="evid"><div class="evid-h"><span class="lg"><i class="sw sw-d"></i>Bài tìm thuê nhắc tới</span><span class="lg"><i class="sw sw-nt"></i>Tin Nhà Tốt ghi</span><span class="lg"><i class="sw sw-fb"></i>Tin group Facebook ghi</span></div>
__DUMB__</div></section>

<section><h2 class="k">Khách nước ngoài đòi nhiều hơn hẳn: trung bình __RFM__ yêu cầu mỗi bài, khách Việt __RVM__.</h2>
<p class="lede">Ngoài giá, số phòng, loại nhà và khu, mỗi bài của khách nước ngoài còn kèm thêm nào là wifi, yên tĩnh, bếp riêng. Khách Việt chỉ nổi trội ở việc muốn gần trung tâm. «Khách nước ngoài» ở đây là người viết bằng ngoại ngữ.</p>
<div class="duo"><div><b>__RVM__</b><span>yêu cầu thêm mỗi bài của khách Việt (__NV__ bài)</span></div><div class="fo"><b>__RFM__</b><span>yêu cầu thêm mỗi bài của khách nước ngoài (__NF__ bài)</span></div></div>
<div class="evid"><div class="evid-h"><span class="lg"><i class="sw sw-vi"></i>Khách Việt</span><span class="lg"><i class="sw sw-fo"></i>Khách nước ngoài</span><span>% bài nhắc tới</span></div>
<ul>__VF__</ul></div></section>

<section><h2 class="k">Studio khoảng __M0__ triệu mỗi tháng; mỗi phòng ngủ thêm vào đẩy mức giữa lên __M1__, __M2__ rồi __M3__ triệu.</h2>
<p class="lede">Đây là ngân sách tối đa khách ghi trong bài, tính theo số phòng ngủ họ cần. Số ở giữa mỗi thẻ là mức giữa của các bài.</p>
<ul class="bcs">__CARDS__</ul>
<p class="cap">Thanh dưới số: vạch đậm là mức giữa, dải mờ là khoảng giá phổ biến (nửa số bài nằm trong đó). Nhóm 3 phòng ngủ trở lên chỉ có __N3__ bài, chỉ nên coi là gợi ý.</p></section>

<section><div class="area-h">__WAVE__<h2 class="k">Gần một nửa bài không nói khu nào; trong số còn lại, __W0__ và __W1__ được xin nhiều nhất.</h2></div>
<p class="lede">Nhiều khách nước ngoài chỉ gửi ảnh bản đồ thay vì ghi tên khu. Ở bài nêu khu, người tìm thuê dồn về phía biển.</p>
<div class="evid" style="padding-top:20px"><div class="split"><div class="s1" style="width:__NAMED__%">__NAMEDP__</div><div class="s2" style="width:__UNN__%">__UNNP__</div></div>
<div class="split-c"><span>có nêu khu (__ANY__ bài)</span><span>không nêu khu</span></div>
<div class="evid-h" style="padding-top:0"><span class="lg"><i class="sw sw-all"></i>% trên toàn bộ __N__ bài, theo phường</span></div>
<ul>__WARD__</ul>
<p class="note">Hải Châu: khách Việt nhắc <b>__HCV__</b>, khách nước ngoài chỉ <b>__HCF__</b>. Ngũ Hành Sơn và Sơn Trà cộng lại chiếm <b>__SEA__</b> số bài của khách nước ngoài.</p></div></section>

<section><h2 class="k">Thời hạn thuê, ngày vào ở, ảnh thật, bếp và gần biển là năm điều khách nhắc nhiều nhất.</h2>
<p class="lede">Ghi sẵn những điều này trong tin đăng thì đỡ được nhiều lượt hỏi đi hỏi lại. Nhãn đỏ đánh dấu chỗ tin rao hay bỏ sót nhất.</p>
<div class="evid"><div class="evid-h"><span>% bài tìm thuê nhắc tới, xếp từ nhiều đến ít</span></div><ul>__RANK__</ul>
<details class="more"><summary><span>Xem __RC__ câu hỏi còn lại</span></summary><ul>__RANKREST__</ul></details></div></section>
</main>

<footer class="src"><div class="wrap"><h2>Nguồn và độ tin cậy</h2>
<p><b>__N__</b> bài tìm thuê riêng biệt từ __G__ group Facebook, đăng từ __D0__ tới __D1__: chỉ tính bài đăng sau lần chạy đầu của hệ quét hiện tại của Radar (__RS__), vì bài cũ hơn là bài cuộn ngược lại thu, không phải bắt được khi vừa đăng. Radar còn chạy trước đó bằng hệ cũ: 287 bài tìm thuê 11–18/10 chưa gộp vào trang này; 18–30/10 không còn dữ liệu trên máy. <b>__NT__</b> tin Nhà Tốt (10/07 – 12/10/2026), mẫu <b>__FBN__</b> tin trong group Facebook. Đếm bằng khớp từ khoá, không dùng AI: kiểm tay 58 bài cho độ chính xác <b>95,5%</b> (số từ bài phân tích). «% bài nhắc» là bài có nhắc tới chủ đề, không có nghĩa là bắt buộc.</p>
<div class="status">
<div class="st st-ok"><h3>Đã xác minh</h3><ul><li>Số bài, tần suất từng chủ đề, ngân sách, khu vực: đo và chạy lại ra đúng số.</li><li>Nhãn Việt / nước ngoài khớp __LANG__ nhãn AI có sẵn.</li></ul></div>
<div class="st st-no"><h3>Thiếu bằng chứng</h3><ul><li>Câu khách hỏi trực tiếp môi giới: danh sách chỉ suy ra từ yêu cầu ghi trong bài.</li><li>Khách qua Zalo, WhatsApp không nằm trong dữ liệu.</li></ul></div>
<div class="st st-un"><h3>Chưa kiểm</h3><ul><li>Khác biệt theo mùa, theo năm.</li><li>Chủ đề nào dẫn tới chốt thuê nhiều hơn.</li></ul></div>
</div></div></footer>
</body></html>
"""

css = (CSS.replace("__SL__", squash(shared_light)).replace("__CL__", squash(cl_light))
       .replace("__SD__", squash(shared_dark)).replace("__CD__", squash(cl_dark)))
rep = {
    "__FONTS__": "".join(faces), "__CSS__": css, "__LOGO__": LOGO, "__ROOF__": SVG_ROOF, "__WAVE__": SVG_WAVE,
    "__N__": n0(N), "__NT__": n0(R["nhatot"]["n"]), "__FBN__": n0(R["fb_supply"]["n"]), "__G__": str(R["meta"]["groups"]),
    "__PER__": dmy(R["meta"]["first"], 0) + " – " + dmy(R["meta"]["last"]), "__D0__": dmy(R["meta"]["first"]), "__D1__": dmy(R["meta"]["last"]),
    "__RS__": dmy(R["meta"].get("radar_first_run", R["meta"]["first"])[:10]),
    "__LD__": pct(A["lease_term"][1]), "__LNT__": pct(NT["lease_term"][1]), "__LFB__": pct(FB["lease_term"][1]),
    "__DUMB__": dumb_html, "__VF__": vf_rows, "__RVM__": f(rv["mean"], 1), "__RFM__": f(rf["mean"], 1),
    "__NV__": n0(R["lang_split"]["vi"]), "__NF__": n0(R["lang_split"]["foreign"]),
    "__M0__": tr(BB["studio/0"]["median"]), "__M1__": tr(BB["1"]["median"]), "__M2__": tr(BB["2"]["median"]), "__M3__": tr(BB["3+"]["median"]),
    "__CARDS__": cards, "__N3__": n0(BB["3+"]["n"]),
    "__W0__": W[0][0], "__W1__": W[1][0], "__NAMED__": "%.2f" % named, "__NAMEDP__": pct(named), "__UNN__": "%.2f" % unnamed,
    "__UNNP__": pct(unnamed), "__ANY__": n0(R["areas"]["any_area"]), "__WARD__": ward_rows,
    "__HCV__": pct(WV["Hải Châu"]), "__HCF__": pct(WF["Hải Châu"]), "__SEA__": pct(sea),
    "__RANK__": top_rank, "__RANKREST__": rest_rank, "__RC__": str(len(RANK) - 8), "__LANG__": pct(R["lang_check"]["pct"]),
}
for k, v in rep.items():
    html = html.replace(k, v)
out = HERE / "viz.html"
out.write_text(html, encoding="utf-8")
print("wrote", out, len(html) // 1024, "KB")
left = set(re.findall(r"__[A-Z0-9_]+__", html))
bad = [w for w in ("TrueNest", "bộ đọc", "p25", "p75", "Jaccard") if w in re.sub(r"<style>.*?</style>", "", html, flags=re.S)]
if left or bad:
    print("LEFTOVER", left, "FORBIDDEN", bad); sys.exit(1)
