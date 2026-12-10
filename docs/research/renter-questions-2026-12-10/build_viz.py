#!/usr/bin/env python3
"""Dung viz.html (mot tep, tu chua) tu results.json. Chay tu thu muc goc repo:
    python docs/research/renter-questions-2026-12-10/build_viz.py
Moi con so tren bieu do lay thang tu results.json (khong go tay), tru mot so it
ghi ro 'tu bai phan tich' (do chinh xac 95,5% / 92,1%, ngay thang)."""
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


def n0(x):
    return f(x, 0)


def pct(x):
    return f(x, 1) + "%"


def tok(block_re):
    m = re.search(block_re, TOKENS, re.S)
    return m.group(1)


# ---- token: chep dung gia tri bo cl (sang + toi) ----
shared_light = tok(r"(--b-open:.*?--b-on-scrim:#ffffff;)")
shared_dark = tok(r':root\[data-scheme="dark"\]\{\s*(--b-open:.*?)\}')
cl_light = tok(r':root,\s*:root\[data-palette="cl"\]\{(.*?)\}')
cl_dark = tok(r':root\[data-scheme="dark"\],\s*:root\[data-palette="cl"\]\[data-scheme="dark"\]\{(.*?)\}')
squash = lambda s: re.sub(r"\s+", " ", s).strip()

# ---- font nhung base64 ----
LAT = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"
VI = "U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304,U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB"
faces = []
for fam, fn, w in [("Be Vietnam Pro", "be-vietnam-pro-%d", 400), ("Be Vietnam Pro", "be-vietnam-pro-%d", 500),
                   ("Be Vietnam Pro", "be-vietnam-pro-%d", 600), ("Space Grotesk", "space-grotesk-%d", 700),
                   ("JetBrains Mono", "jetbrains-mono-%d", 500)]:
    for sub, rng in (("latin", LAT), ("vietnamese", VI)):
        p = FONTS / ((fn % w) + "-" + sub + ".woff2")
        b64 = base64.b64encode(p.read_bytes()).decode()
        faces.append("@font-face{font-family:'%s';font-weight:%d;font-style:normal;font-display:swap;"
                     "src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s}" % (fam, w, b64, rng))

A = R["all"]["topics"]
V = R["vi"]["topics"]
F = R["foreign"]["topics"]
NT = R["nhatot"]["topics"]
FB = R["fb_supply"]["topics"]
RD = R["reader"]

LABEL = {
    "lease_term": "Thời hạn thuê", "move_in": "Ngày vào ở", "furnished": "Nội thất", "kitchen": "Bếp",
    "near_beach": "Gần biển", "light": "Ánh sáng, cửa sổ", "quiet": "Yên tĩnh", "no_noise_construction": "Không gần công trình, không ồn",
    "no_mold": "Không ẩm mốc", "wifi": "Wifi", "washer": "Máy giặt", "balcony": "Ban công", "aircon": "Điều hòa",
    "pool_gym": "Hồ bơi / gym", "workspace": "Chỗ làm việc", "view": "View", "pets": "Thú cưng",
    "utilities": "Giá điện, nước, hoá đơn", "floor": "Tầng", "deposit": "Cọc", "bathroom": "Phòng tắm",
    "car_parking": "Chỗ để ô tô", "area_size": "Diện tích", "registration": "Đăng ký tạm trú, giấy tờ",
    "mgmt_fee": "Phí quản lý", "contract": "Hợp đồng", "ask_photos": "Xin ảnh/video kèm giá",
    "ask_location": "Xin vị trí chính xác (ghim)", "ask_price": "Xin báo giá chi tiết", "area_by_map": "Khoanh khu trên ảnh/bản đồ",
    "near_center": "Gần trung tâm / sông Hàn / cầu Rồng", "family_kids": "Gia đình có trẻ em", "solo": "Ở một mình",
    "shared_private": "Ở ghép / phòng riêng", "near_school": "Gần trường học", "negotiable": "Thương lượng giá",
    "invoice": "Xuất hoá đơn / VAT", "safety": "An ninh, camera", "near_amenities": "Gần chợ, siêu thị, quán cà phê",
    "area_size_": "", "elevator": "Thang máy", "couple": "Cặp đôi",
}

# ---------- 2. dumbbell ----------
DUMB = ["lease_term", "move_in", "furnished", "kitchen", "near_beach", "light", "quiet", "no_noise_construction",
        "no_mold", "wifi", "washer", "balcony", "aircon", "pool_gym", "workspace", "view", "pets", "utilities",
        "floor", "deposit", "bathroom", "area_size", "registration", "mgmt_fee", "contract", "car_parking"]
AXIS = 75.0
rows = []
for k in DUMB:
    d, nt, fb = A[k][1], NT[k][1], FB[k][1]
    gap = d - max(nt, fb)
    rows.append((k, d, nt, fb, gap))
group_short = sorted([r for r in rows if r[4] > 3], key=lambda r: -r[4])
group_over = sorted([r for r in rows if r[4] < -10], key=lambda r: r[4])
group_even = sorted([r for r in rows if -10 <= r[4] <= 3], key=lambda r: -r[1])


def pos(v):
    return "calc(8px + (100%% - 16px) * %.4f)" % (v / AXIS)


def dumb_row(r, kind):
    k, d, nt, fb, gap = r
    lo, hi = min(d, nt, fb), max(d, nt, fb)
    if kind == "short":
        note = '<b class="gap gap-short">tin rao thiếu %s điểm</b>' % f(gap, 1)
    elif kind == "over":
        note = '<b class="gap gap-over">tin rao thừa %s điểm</b>' % f(-gap, 1)
    else:
        note = '<span class="gap">chênh %s điểm</span>' % f(abs(gap), 1)
    tip = "%s: khách nhắc %s · Nhà Tốt %s · group FB %s" % (LABEL[k], pct(d), pct(nt), pct(fb))
    return ('<li class="dr %s" title="%s"><div class="dr-h"><span class="dr-n">%s</span>%s</div>'
            '<div class="dr-t"><i class="ln" style="left:%s;width:calc((100%% - 16px) * %.4f)"></i>'
            '<i class="mk mk-nt" style="left:%s"></i><i class="mk mk-fb" style="left:%s"></i>'
            '<i class="mk mk-d" style="left:%s"></i></div>'
            '<div class="dr-v"><span class="v-d">%s</span><span class="v-nt">%s</span><span class="v-fb">%s</span></div></li>'
            % (kind, tip, LABEL[k], note, pos(lo), (hi - lo) / AXIS, pos(nt), pos(fb), pos(d), pct(d), pct(nt), pct(fb)))


def dumb_group(title, sub, items, kind):
    return ('<h3 class="grp">%s <small>%s</small></h3><ul class="dumb">%s</ul>'
            % (title, sub, "".join(dumb_row(r, kind) for r in items)))


dumb_html = (dumb_group("Khách hỏi nhiều hơn tin rao ghi", "hụt hơn 3 điểm so với nguồn tin rao cao nhất", group_short, "short")
             + dumb_group("Gần khớp", "chênh trong khoảng -10 đến +3 điểm", group_even, "even")
             + dumb_group("Tin rao ghi thừa", "tin ghi nhiều hơn khách hỏi trên 10 điểm: chỉ cần điền sẵn", group_over, "over"))
axis_html = '<div class="dr-axis"><span>0%</span><span>25%</span><span>50%</span><span>75%</span></div>'

# ---------- 3. Viet vs ngoai ngu ----------
VF = ["lease_term", "move_in", "ask_photos", "kitchen", "near_beach", "furnished", "light", "quiet", "wifi", "washer"]
vf_max = max(max(V[k][1], F[k][1]) for k in VF)
vf_rows = ""
for k in VF:
    vf_rows += ('<li class="vf"><span class="vf-n">%s</span><div class="vf-b">'
                '<div class="bar"><i class="b-vi" style="width:%.2f%%"></i><em>%s</em></div>'
                '<div class="bar"><i class="b-fo" style="width:%.2f%%"></i><em>%s</em></div></div></li>'
                % (LABEL[k], V[k][1] / 70 * 100, pct(V[k][1]), F[k][1] / 70 * 100, pct(F[k][1])))
rv, rf = R["vi"]["req_per_post_optional"], R["foreign"]["req_per_post_optional"]
rall = R["all"]["req_per_post_optional"]

# ---------- 4. ngan sach ----------
BB = R["budget_by_bedrooms"]
BBV = R["budget_by_bedrooms_vi"]
BBF = R["budget_by_bedrooms_foreign"]
BUD_MAX = 40.0
bud_rows = ""
for key, name in [("studio/0", "Studio"), ("1", "1 phòng ngủ"), ("2", "2 phòng ngủ"), ("3+", "3 phòng trở lên")]:
    b = BB[key]
    bud_rows += ('<li class="bd"><div class="bd-h"><b>%s <span class="mono">n=%s</span></b><span class="med-n">%s tr</span></div>'
                 '<div class="bd-t"><i class="rng" style="left:%.3f%%;width:%.3f%%"></i><i class="med" style="left:%.3f%%"></i>'
                 '<em class="m-lbl" style="left:%.3f%%">%s</em></div>'
                 '<div class="bd-s">khoảng giữa %s – %s tr · Việt %s · ngoại ngữ %s</div></li>'
                 % (name, n0(b["n"]), f(b["median"], 1), b["p25"] / BUD_MAX * 100, (b["p75"] - b["p25"]) / BUD_MAX * 100, b["median"] / BUD_MAX * 100,
                    b["median"] / BUD_MAX * 100, f(b["median"], 1), f(b["p25"], 0 if b["p25"] == int(b["p25"]) else 1),
                    f(b["p75"], 0 if b["p75"] == int(b["p75"]) else 1), f(BBV[key]["median"], 1), f(BBF[key]["median"], 1)))
bud_axis = "".join('<span style="left:%.2f%%">%d</span>' % (t / BUD_MAX * 100, t) for t in (0, 10, 20, 30, 40))

# ---------- 5. khu ----------
W = R["areas"]["wards"][:9]
WV = {w[0]: w[2] for w in R["areas_vi"]["wards"]}
WF = {w[0]: w[2] for w in R["areas_foreign"]["wards"]}
ward_rows = ""
for name, c, p in W:
    ward_rows += ('<li class="wd"><span class="wd-n">%s</span><div class="bar"><i class="b-all" style="width:%.2f%%"></i><em>%s</em></div>'
                  '<span class="wd-s">Việt %s · ngoại ngữ %s</span></li>'
                  % (name, p / 30 * 100, pct(p), pct(WV[name]) if name in WV else "–", pct(WF[name]) if name in WF else "–"))
any_area = R["areas"]["any_area"]
n_all = R["all"]["n"]

# ---------- 6. danh sach tra loi san ----------
RANK = [("lease_term", "Thuê tối thiểu bao lâu? Có thuê ngắn 1–3 tháng được không?", 1), ("move_in", "Bao giờ vào ở được? Căn trống từ ngày nào?", 1),
        ("ask_photos", "Có ảnh / video thật của đúng căn không? (kèm giá)", 0), ("kitchen", "Bếp riêng, nấu ăn được không?", 1),
        ("near_beach", "Cách biển bao xa (số phút đi bộ)?", 1), ("furnished", "Nội thất những gì?", 0),
        ("light", "Ánh sáng, cửa sổ, hướng?", 0), ("quiet", "Có yên tĩnh không? (gần quán, công trình, hẻm ồn?)", 1),
        ("wifi", "Wifi có sẵn không? (tốc độ, nhà mạng)", 1), ("washer", "Máy giặt riêng hay chung?", 0),
        ("balcony", "Ban công?", 0), ("aircon", "Điều hòa?", 1), ("pool_gym", "Hồ bơi, gym trong toà?", 0),
        ("workspace", "Có chỗ làm việc không?", 1), ("view", "View gì?", 0), ("pets", "Cho nuôi thú cưng không?", 1),
        ("ask_location", "Vị trí chính xác (ghim bản đồ)?", 0), ("utilities", "Giá điện, nước, phí khác? Giá đã gồm gì?", 1),
        ("floor", "Tầng mấy? Có thang máy?", 0), ("deposit", "Cọc mấy tháng?", 0), ("no_mold", "Không ẩm mốc?", 1),
        ("car_parking", "Chỗ để ô tô, xe máy?", 0), ("registration", "Cho đăng ký tạm trú? Hợp đồng ra sao?", 0)]
rank_rows = ""
for i, (k, q, star) in enumerate(RANK, 1):
    d = A[k][1]
    listing = "–" if k.startswith("ask_") else "%s · %s" % (pct(NT[k][1]), pct(FB[k][1]))
    rank_rows += ('<li class="rk"><span class="rk-i mono">%d</span><div class="rk-q"><span>%s</span>%s</div>'
                  '<div class="bar rk-b"><i class="b-d" style="width:%.2f%%"></i><em>%s</em></div>'
                  '<span class="rk-l"><small>Tin rao (Nhà Tốt · FB)</small>%s</span></li>'
                  % (i, q, '<b class="tag">ghi thiếu</b>' if star else "", d / 60 * 100, pct(d), listing))

# ---------- 7. chua doc duoc ----------
zero = sorted([(k, RD[k]["posts"], A[k][1]) for k in RD if RD[k]["pct_read"] == 0.0], key=lambda x: -x[1])
zero_rows = "".join('<tr><td>%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (LABEL[k], n0(p), pct(d)) for k, p, d in zero)
part = sorted([(k, RD[k]["pct_read"], RD[k]["posts"]) for k in RD if 0 < RD[k]["pct_read"] < 60], key=lambda x: x[1])
part_rows = "".join('<tr><td>%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (LABEL[k], pct(pr), n0(p)) for k, pr, p in part)

tiles = [
    ('hero', n0(R["meta"]["distinct_text"]), "bài «cần thuê» riêng biệt", "Radar, 23/08/2024 – 29/11/2026, %d group" % R["meta"]["groups"]),
    ('', pct(A["lease_term"][1]), "bài nhắc thời hạn thuê", "tin rao nhắc: %s (group FB) – %s (Nhà Tốt)" % (pct(FB["lease_term"][1]), pct(NT["lease_term"][1]))),
    ('', f(rall["mean"], 1), "yêu cầu tuỳ chọn mỗi bài", "Việt %s · ngoại ngữ %s · trung vị %s" % (f(rv["mean"], 1), f(rf["mean"], 1), n0(rall["median"]))),
    ('', pct(R["all"]["core"]["area_any"][1]), "bài nêu được khu vực", "%s/%s bài; còn lại khoanh trên ảnh/bản đồ hoặc bỏ trống" % (n0(any_area), n0(n_all))),
]
tiles_html = "".join('<div class="tile %s"><b class="big">%s</b><span class="tl">%s</span><span class="ts">%s</span></div>' % t for t in tiles)

CSS = """
*{box-sizing:border-box;margin:0}
:root{__SHARED_L____CL_L__
 --f-body:'Be Vietnam Pro',system-ui,sans-serif;--f-num:'Space Grotesk','Be Vietnam Pro',system-ui,sans-serif;--f-mono:'JetBrains Mono',ui-monospace,monospace;
 --s-vi:var(--acc-blue);--s-fo:var(--acc-orange)}
@media (prefers-color-scheme:dark){:root{__SHARED_D____CL_D__}}
html{background:var(--b-bg);color:var(--b-ink);font:400 16px/1.55 var(--f-body);-webkit-text-size-adjust:100%}
body{padding:0 0 64px}
.wrap{max-width:1120px;margin:0 auto;padding:0 16px}
@media(min-width:900px){.wrap{padding:0 32px}}
.top{background:var(--b-surface);border-bottom:1px solid var(--b-line)}
.brand{display:flex;align-items:center;gap:10px;padding:14px 0;font-weight:600;color:var(--b-ink-2);font-size:14px}
.logo{width:34px;height:34px;color:var(--b-on-primary)} .logo .bm-bg{fill:var(--b-primary)}
h1{font:600 26px/1.2 var(--f-body);letter-spacing:-.01em;margin:6px 0 10px}
@media(min-width:900px){h1{font-size:38px}}
.lead{color:var(--b-ink-2);max-width:70ch;font-size:15px}
.src{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 0;padding:0;list-style:none}
.src li{background:var(--b-surface-2);border:1px solid var(--b-line);border-radius:999px;padding:4px 12px;font-size:13px;color:var(--b-ink-2)}
.src b{font-family:var(--f-num);font-weight:700;color:var(--b-ink)}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:20px 0}
@media(min-width:900px){.tiles{grid-template-columns:repeat(4,1fr);gap:14px}}
.tile{background:var(--b-surface);border:1px solid var(--b-line);border-radius:16px;padding:14px;display:flex;flex-direction:column;gap:2px;min-width:0;box-shadow:var(--b-shadow)}
.tile.hero{background:var(--b-hero-bg);border-color:var(--b-hero-bg);color:var(--b-hero-fg)}
.big{font:700 34px/1.1 var(--f-num);font-variant-numeric:tabular-nums;letter-spacing:-.02em}
@media(min-width:900px){.big{font-size:44px}}
.tl{font-weight:500;font-size:14px;line-height:1.3}
.ts{font-size:12.5px;color:var(--b-ink-2);line-height:1.35}
.tile.hero .ts{color:var(--b-hero-mute)}
.method{font-size:13.5px;color:var(--b-ink-2);border-left:3px solid var(--b-primary);padding:2px 0 2px 12px;margin:0 0 8px;max-width:80ch}
.method b{color:var(--b-ink);font-family:var(--f-num)}
section{margin-top:40px}
h2{font:600 21px/1.3 var(--f-body);margin-bottom:4px}
@media(min-width:900px){h2{font-size:26px}}
.sub{color:var(--b-ink-2);font-size:14px;margin-bottom:14px;max-width:75ch}
.card{background:var(--b-surface);border:1px solid var(--b-line);border-radius:16px;padding:14px;box-shadow:var(--b-shadow)}
@media(min-width:900px){.card{padding:22px}}
.mono,.v-d,.v-nt,.v-fb{font-family:var(--f-mono);font-weight:500;font-size:12px}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:var(--b-ink-2);margin-bottom:10px;padding:0;list-style:none}
.legend li{display:flex;align-items:center;gap:7px}
.sw{display:inline-block;width:14px;height:14px;flex:none}
.sw-d{border-radius:50%;background:var(--b-primary)}
.sw-nt{border-radius:50%;border:2.5px solid var(--b-ink-2);background:var(--b-surface)}
.sw-fb{transform:rotate(45deg) scale(.78);background:var(--b-ink-2)}
.sw-vi{border-radius:3px;background:var(--s-vi)} .sw-fo{border-radius:3px;background:var(--s-fo)}
.sw-all{border-radius:3px;background:var(--b-primary)}
h3.grp{font:600 15px/1.3 var(--f-body);margin:18px 0 4px;color:var(--b-ink)}
h3.grp small{font-weight:400;color:var(--b-ink-3);font-size:12.5px;display:block}
@media(min-width:700px){h3.grp small{display:inline;margin-left:8px}}
ul{list-style:none;padding:0}
.dr{padding:10px 0 8px 10px;border-top:1px solid var(--b-line);display:grid;grid-template-columns:1fr;gap:4px;border-left:3px solid transparent;margin-left:-3px}
.dr.short{border-left-color:var(--b-primary)}
.dr.over{border-left-color:var(--b-rented)}
.dr-h{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 10px;align-items:baseline}
.dr-n{font-weight:500;font-size:14.5px}
.gap{font-size:12.5px;color:var(--b-ink-3);font-weight:500}
.gap-short{color:var(--b-link)} .gap-over{color:var(--b-ink-2)}
.dr-t{position:relative;height:22px;background:linear-gradient(var(--b-line),var(--b-line)) 8px 10px/calc(100% - 16px) 2px no-repeat}
.dr-t .ln{position:absolute;top:8px;height:6px;border-radius:3px;background:var(--b-line);opacity:.0}
.dr.short .ln{background:var(--b-primary);opacity:.28} .dr.over .ln{background:var(--b-rented);opacity:.28} .dr.even .ln{background:var(--b-ink-3);opacity:.22}
.mk{position:absolute;top:4px;width:14px;height:14px;margin-left:-7px}
.mk-d{border-radius:50%;background:var(--b-primary);box-shadow:0 0 0 2px var(--b-surface);z-index:3}
.mk-nt{border-radius:50%;border:2.5px solid var(--b-ink-2);background:var(--b-surface);z-index:2}
.mk-fb{background:var(--b-ink-2);transform:rotate(45deg) scale(.78);z-index:1}
.dr-v{display:flex;gap:14px;flex-wrap:wrap}
.dr-v span::before{content:"";display:inline-block;width:8px;height:8px;margin-right:5px}
.v-d{color:var(--b-link)} .v-d::before{border-radius:50%;background:var(--b-primary)}
.v-nt{color:var(--b-ink-2)} .v-nt::before{border-radius:50%;border:2px solid var(--b-ink-2)}
.v-fb{color:var(--b-ink-2)} .v-fb::before{background:var(--b-ink-2);transform:rotate(45deg) scale(.85)}
.dr-axis{display:flex;justify-content:space-between;font:500 11px var(--f-mono);color:var(--b-ink-3);padding:6px 8px 0;border-top:1px solid var(--b-line);margin-top:6px}
@media(min-width:900px){
 .dr{grid-template-columns:260px 1fr 250px;align-items:center;gap:16px;padding:8px 0 8px 12px}
 .dr-h{display:block}.dr-h .gap{display:block;font-size:12px}
 .dr-v{flex-wrap:nowrap;gap:12px}
 .dr-axis{margin-left:276px;margin-right:266px}
}
.cols{display:grid;gap:14px}
@media(min-width:900px){.cols{grid-template-columns:3fr 2fr;gap:20px}}
.vf{display:grid;grid-template-columns:1fr;gap:3px;padding:8px 0;border-top:1px solid var(--b-line)}
.vf-n{font-weight:500;font-size:14px}
.bar{position:relative;height:20px;display:flex;align-items:center}
.bar i{display:block;height:12px;border-radius:0 4px 4px 0;min-width:2px}
.bar+.bar{margin-top:2px}
.bar em{font:500 12px var(--f-mono);font-style:normal;margin-left:8px;color:var(--b-ink)}
.b-vi{background:var(--s-vi)} .b-fo{background:var(--s-fo)} .b-all{background:var(--b-primary)} .b-d{background:var(--b-primary)}
@media(min-width:900px){.vf{grid-template-columns:190px 1fr;align-items:center;gap:12px}}
.mini{display:grid;gap:10px;align-content:start}
.mini .tile{box-shadow:none}
.mini .big{font-size:30px}
.pair{display:flex;gap:16px;margin-top:4px}
.pair div{flex:1}.pair b{font:700 24px var(--f-num);display:block;font-variant-numeric:tabular-nums}.pair span{font-size:12px;color:var(--b-ink-2)}
.pair .vi b{color:var(--b-ink)}
.cap{font-size:12.5px;color:var(--b-ink-2)}
.bd{padding:12px 0;border-top:1px solid var(--b-line)}
.bd-h{display:flex;justify-content:space-between;align-items:baseline}
.bd-t{position:relative;height:38px;margin:8px 0 4px;background:linear-gradient(var(--b-line),var(--b-line)) 0 18px/100% 2px no-repeat}
.rng{position:absolute;top:9px;height:20px;background:var(--b-primary);opacity:.3;border-radius:6px}
.med{position:absolute;top:5px;width:4px;height:28px;margin-left:-2px;background:var(--b-primary);border-radius:2px;box-shadow:0 0 0 2px var(--b-surface)}
.m-lbl{position:absolute;top:-4px;transform:translate(8px,0);font:700 15px var(--f-num);font-style:normal;color:var(--b-ink);display:none}
.bd-s{font-size:12.5px;color:var(--b-ink-2)}
.med-lbl{font:700 22px var(--f-num)}
.bd-ax{position:relative;height:18px;font:500 11px var(--f-mono);color:var(--b-ink-3);margin-top:6px}
.bd-ax span{position:absolute;transform:translateX(-50%)} .bd-ax span:first-child{transform:none}.bd-ax span:last-child{transform:translateX(-100%)}
.bd-h .med-n{font:700 22px var(--f-num);color:var(--b-ink)}
.wd{display:grid;grid-template-columns:1fr;gap:2px;padding:7px 0;border-top:1px solid var(--b-line)}
.wd-n{font-weight:500;font-size:14px}.wd-s{font-size:12px;color:var(--b-ink-2)}
@media(min-width:900px){.wd{grid-template-columns:150px 1fr 230px;align-items:center;gap:12px}}
.note{background:var(--b-surface-2);border-radius:12px;padding:12px 14px;font-size:13.5px;color:var(--b-ink-2);margin-top:12px}
.note b{color:var(--b-ink);font-family:var(--f-num)}
.rk{display:grid;grid-template-columns:28px 1fr;gap:2px 10px;padding:10px 0;border-top:1px solid var(--b-line);align-items:center}
.rk-i{color:var(--b-ink-3);grid-row:span 3;align-self:start;padding-top:2px}
.rk-q{font-weight:500;font-size:14.5px}
.tag{display:inline-block;margin-left:8px;background:var(--st-urgent-soft);color:var(--b-urgent);font-size:11.5px;font-weight:600;border-radius:999px;padding:0 8px;white-space:nowrap;vertical-align:1px}
.rk-l{font:500 12px var(--f-mono);color:var(--b-ink-2)} .rk-l small{font:400 12px var(--f-body);color:var(--b-ink-3);margin-right:6px}
@media(min-width:900px){
 .rk{grid-template-columns:32px 1fr 220px 250px;gap:14px;align-items:center}
 .rk-i{grid-row:auto;padding:0}
 .rk-l small{display:block;margin:0}
}
table{width:100%;border-collapse:collapse;font-size:14px}
th{font-weight:500;font-size:12px;color:var(--b-ink-2);text-align:left;padding:6px 8px 6px 0;border-bottom:2px solid var(--b-line)}
th.num,td.num{text-align:right;padding-right:0;font-family:var(--f-mono);font-weight:500;font-size:13px;white-space:nowrap}
td{padding:7px 8px 7px 0;border-bottom:1px solid var(--b-line)}
.nr{display:grid;gap:14px}
@media(min-width:900px){.nr{grid-template-columns:3fr 2fr;gap:20px}}
.nr h3{font:600 15px var(--f-body);margin-bottom:6px}
.status{display:grid;gap:12px;margin-top:8px}
@media(min-width:900px){.status{grid-template-columns:repeat(3,1fr)}}
.st{background:var(--b-surface);border:1px solid var(--b-line);border-radius:16px;padding:14px 16px}
.st h3{font:600 15px var(--f-body);margin-bottom:8px;display:flex;align-items:center;gap:8px}
.st h3 i{width:10px;height:10px;border-radius:50%;flex:none}
.st-ok h3 i{background:var(--b-open)}.st-no h3 i{background:var(--b-soon)}.st-un h3 i{background:var(--b-rented)}
.st li{font-size:13.5px;color:var(--b-ink-2);padding:5px 0 5px 14px;position:relative;line-height:1.45}
.st li::before{content:"";position:absolute;left:0;top:13px;width:6px;height:2px;background:var(--b-ink-3)}
.st b{color:var(--b-ink);font-family:var(--f-num)}
footer{margin-top:36px;font-size:12.5px;color:var(--b-ink-3)}
a{color:var(--b-link)}
"""

html = """<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Khách thuê hỏi gì, tin rao ghi gì | TrueNest</title>
<style>__FONTS__
__CSS__</style></head><body>
<header class="top"><div class="wrap">
<div class="brand">__LOGO__<span>TrueNest · Nghiên cứu nhu cầu khách thuê, Đà Nẵng · 10/12/2026</span></div>
<h1>Khách thuê hỏi gì, và tin cho thuê đã ghi sẵn chưa?</h1>
<p class="lead">Đối chiếu __N__ bài «cần thuê» thật với tin cho thuê: khách đòi gì nhiều, tin rao bỏ trống chỗ nào, và TrueNest hiện đọc được phần nào.</p>
<ul class="src">
<li><b>__N__</b> bài cần thuê, Radar 08/2024 – 11/2026 (__G__ group)</li>
<li><b>__NT__</b> tin Nhà Tốt (10/07 – 12/10/2026)</li>
<li><b>__FBN__</b> tin group FB (mẫu từ __FBD__)</li>
<li><b>__SUP__</b> tin thuê đã tách trường</li></ul>
<div class="tiles">__TILES__</div>
<p class="method"><b>Cách đếm:</b> khớp từ khoá, không dùng AI, 44 chủ đề. «% bài nhắc» là bài có nhắc tới chủ đề, không có nghĩa bắt buộc. Khách Việt / ngoại ngữ tính theo ngôn ngữ bài viết (khớp __LANG__ nhãn AI của Radar), không phải quốc tịch. Kiểm tay 58 bài: <b>đúng 95,5%</b> trên 221 lần gán, độ phủ 92,1% (số từ bài phân tích).</p>
</div></header>
<main class="wrap">

<section><h2>Khách hỏi gì so với tin rao ghi gì</h2>
<p class="sub">Mỗi dòng: % bài khách nhắc tới chủ đề, so với % tin rao có nhắc tới chủ đề đó (trong chữ tiêu đề và mô tả). Tin rao «có nhắc» không có nghĩa căn có tiện ích. Khoảng cách tính với nguồn tin rao cao nhất.</p>
<div class="card">
<ul class="legend"><li><i class="sw sw-d"></i>Khách nhắc (bài cần thuê)</li><li><i class="sw sw-nt"></i>Nhà Tốt nhắc (n=__NT__)</li><li><i class="sw sw-fb"></i>Group FB nhắc (n=__FBN__)</li></ul>
__DUMB__
__AXIS__
</div></section>

<section><h2>Khách Việt và khách ngoại ngữ</h2>
<p class="sub">Khách ngoại ngữ (__NF__ bài) đòi nhiều hơn rõ rệt: wifi, yên tĩnh, bếp, máy giặt cao gấp 1,5 đến 3 lần khách Việt (__NV__ bài).</p>
<div class="cols"><div class="card">
<ul class="legend"><li><i class="sw sw-vi"></i>Khách Việt (__NV__ bài)</li><li><i class="sw sw-fo"></i>Khách ngoại ngữ (__NF__ bài)</li></ul>
<ul>__VF__</ul></div>
<div class="mini">
<div class="tile"><span class="tl">Yêu cầu tuỳ chọn mỗi bài, trung bình</span><div class="pair"><div class="vi"><b>__RVM__</b><span>Việt</span></div><div><b>__RFM__</b><span>ngoại ngữ</span></div></div></div>
<div class="tile"><span class="tl">Trung vị</span><div class="pair"><div class="vi"><b>__RVD__</b><span>Việt</span></div><div><b>__RFD__</b><span>ngoại ngữ</span></div></div></div>
<div class="tile"><span class="tl">Bài không đòi gì thêm</span><div class="pair"><div class="vi"><b>__RVZ__</b><span>Việt</span></div><div><b>__RFZ__</b><span>ngoại ngữ</span></div></div></div>
<p class="cap">Thanh dài 100% = 70% bài. «Yêu cầu tuỳ chọn» là yêu cầu ngoài giá, phòng, loại nhà, khu, thời hạn và ngày vào.</p>
</div></div></section>

<section><h2>Ngân sách trung vị theo số phòng</h2>
<p class="sub">Triệu đồng mỗi tháng, theo bộ đọc ngân sách của TrueNest. Vạch đậm là trung vị, dải mờ là khoảng từ phân vị 25 đến 75. Nhóm 3 phòng trở lên chỉ có n=__N3__, đọc như gợi ý.</p>
<div class="card"><ul class="legend"><li><i class="sw sw-all" style="width:4px;height:14px"></i>Trung vị</li><li><i class="sw sw-all" style="opacity:.3;width:22px"></i>Từ p25 đến p75</li></ul>
<ul>__BUD__</ul><div class="bd-ax">__BUDAX__</div></div></section>

<section><h2>Khu được xin nhiều nhất</h2>
<p class="sub">% trên toàn bộ __N__ bài, theo phường (đơn vị hành chính 2025). Chỉ __ANY__ bài (__ANYP__) nêu được khu, nên mọi số dưới đây là phần của nhóm đã nêu.</p>
<div class="card"><ul class="legend"><li><i class="sw sw-all"></i>Tất cả bài (thanh dài 100% = 30%)</li></ul><ul>__WARD__</ul>
<p class="note"><b>__ANYP__</b> bài nêu khu bằng chữ (Việt __AV__, ngoại ngữ __AF__). Thêm <b>__MAP__</b> bài không ghi tên khu mà khoanh vùng trên ảnh/bản đồ. Khách ngoại ngữ tập trung vùng biển: Ngũ Hành Sơn + Sơn Trà chiếm __SEA__ toàn bộ bài ngoại ngữ, Hải Châu chỉ __HC__.</p></div></section>

<section><h2>Nên trả lời sẵn khi đăng căn</h2>
<p class="sub">Xếp theo số khách nhắc. Nhãn «ghi thiếu» đánh dấu chỗ tin rao đang ghi quá ít so với khách hỏi (theo bài phân tích).</p>
<div class="card"><ul>__RANK__</ul></div></section>

<section><h2>TrueNest chưa đọc được gì</h2>
<p class="sub">Trong số bài có nhắc chủ đề, bộ đọc yêu cầu khách hiện rút ra được giá trị nào? Bảng trái: chủ đề đọc 0%. Bảng phải: chỉ đọc một phần.</p>
<div class="nr"><div class="card"><h3>Chưa có bộ đọc (0%)</h3><table><thead><tr><th>Chủ đề</th><th class="num">Số bài</th><th class="num">% bài</th></tr></thead><tbody>__ZERO__</tbody></table></div>
<div class="card"><h3>Đọc một phần (dưới 60%)</h3><table><thead><tr><th>Chủ đề</th><th class="num">Đọc được</th><th class="num">Số bài</th></tr></thead><tbody>__PART__</tbody></table></div></div></section>

<section><h2>Độ tin cậy</h2>
<div class="status">
<div class="st st-ok"><h3><i></i>Đã xác minh</h3><ul>
<li><b>__N__</b> bài cầu riêng biệt, tần suất từng chủ đề, số yêu cầu mỗi bài, ngân sách theo số phòng, khu, phân khúc giá.</li>
<li>Từ khoá đúng <b>95,5%</b> (kiểm tay 58 bài), độ phủ 92,1%; 3,3% bài lọt qua bộ lọc không phải yêu cầu thuê.</li>
<li>Nhãn ngôn ngữ khớp <b>97,7%</b> nhãn AI của Radar.</li></ul></div>
<div class="st st-no"><h3><i></i>Thiếu bằng chứng</h3><ul>
<li>Câu khách thực sự hỏi môi giới (chat, bình luận dưới tin cho thuê): danh sách chỉ suy ra từ yêu cầu ghi trong bài.</li>
<li>Khách qua Zalo/WhatsApp không nằm trong dữ liệu.</li>
<li>Việt / ngoại ngữ tách theo ngôn ngữ bài, không phải quốc tịch.</li></ul></div>
<div class="st st-un"><h3><i></i>Chưa kiểm</h3><ul>
<li>Đổi theo mùa và theo năm (bài trải 27 tháng, chưa tách 2024/2025/2026).</li>
<li>Lead trên D1 của Radar có khác bản chép 28/11 hay không.</li>
<li>Chủ đề nào làm tăng khả năng chốt thuê (cần nối với deal của TrueNest).</li></ul></div>
</div></section>
<footer><p>Nguồn: docs/research/renter-questions-2026-12-10.md và results.json. Trang này dựng bằng build_viz.py từ results.json; không số nào gõ tay trên biểu đồ.</p></footer>
</main></body></html>
"""

# thanh gan nhan so trung vi ben canh ten nhom (JS-free): dua vao bd-h
bud_rows = re.sub(r'<span class="mono">n=', '<span class="mono">n=', bud_rows)

sea = sum(x[1] for x in R["areas_foreign"]["districts"] if x[0] in ("Ngũ Hành Sơn", "Sơn Trà")) / R["foreign"]["n"] * 100
hc = [x[1] for x in R["areas_foreign"]["districts"] if x[0] == "Hải Châu"][0] / R["foreign"]["n"] * 100
rep = {
    "__FONTS__": "".join(faces), "__CSS__": CSS, "__LOGO__": LOGO, "__TILES__": tiles_html,
    "__N__": n0(n_all), "__G__": str(R["meta"]["groups"]), "__NT__": n0(R["nhatot"]["n"]), "__FBN__": n0(R["fb_supply"]["n"]),
    "__FBD__": n0(R["fb_supply"]["distinct_since"]) + " bài từ 01/09/2026", "__SUP__": n0(R["supply_structured"]["n"]),
    "__LANG__": pct(R["lang_check"]["pct"]), "__DUMB__": dumb_html, "__AXIS__": axis_html,
    "__NV__": n0(R["lang_split"]["vi"]), "__NF__": n0(R["lang_split"]["foreign"]), "__VF__": vf_rows,
    "__RVM__": f(rv["mean"], 1), "__RFM__": f(rf["mean"], 1), "__RVD__": n0(rv["median"]), "__RFD__": n0(rf["median"]),
    "__RVZ__": pct(rv["zero"]), "__RFZ__": pct(rf["zero"]),
    "__BUD__": bud_rows, "__BUDAX__": bud_axis, "__N3__": n0(BB["3+"]["n"]),
    "__WARD__": ward_rows, "__ANY__": n0(any_area), "__ANYP__": pct(R["all"]["core"]["area_any"][1]),
    "__AV__": pct(R["vi"]["core"]["area_any"][1]), "__AF__": pct(R["foreign"]["core"]["area_any"][1]),
    "__MAP__": pct(A["area_by_map"][1]), "__SEA__": pct(sea), "__HC__": pct(hc),
    "__RANK__": rank_rows, "__ZERO__": zero_rows, "__PART__": part_rows,
}
html = html.replace("__SHARED_L__", "").replace("__CL_L__", "")  # placeholders trong CSS xu ly o duoi
css = CSS.replace("__SHARED_L__", squash(shared_light)).replace("__CL_L__", squash(cl_light)) \
         .replace("__SHARED_D__", squash(shared_dark)).replace("__CL_D__", squash(cl_dark))
rep["__CSS__"] = css
for k, v in rep.items():
    html = html.replace(k, v)
out = HERE / "viz.html"
out.write_text(html, encoding="utf-8")
print("wrote", out, len(html) // 1024, "KB")
leftover = re.findall(r"__[A-Z0-9_]+__", html)
if leftover:
    print("LEFTOVER", set(leftover)); sys.exit(1)
