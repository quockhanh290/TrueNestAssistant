"""Dựng trang xem lại 6 cặp FP (chỉ đọc nhatot-evidence.db). Chạy: python -B .coord/dupharness/make_review6.py"""
import html, json, sqlite3
from pathlib import Path

DB = "file:D:/RentInDanang/DanangRental/sale-leads/hidden_files/nhatot-evidence.db?mode=ro"
OUT = Path(__file__).with_name("review6.html")
PAIRS = [
    ("134708698", "134583451", "Chữ mô tả giống hệt sau chuẩn hoá"),
    ("135119560", "134912203", "Chung 1 ảnh (ảnh này có ở ≥3 tin); mã đầu tin 074 vs 265"),
    ("134755481", "134947043", "Chung 1 ảnh tiện ích (có ở ≥3 tin)"),
    ("134123233", "134200403", "Chung 1 ảnh, cùng PN, cùng giá"),
    ("134720203", "134506572", "Chung 1 ảnh, các trường khác bằng nhau"),
    ("134943831", "134512359", "Chung 2 ảnh, cùng PN + diện tích, giá gần (cặp duy nhất lọt mức 'chắc chắn')"),
]

def ham(a, b):
    try:
        return bin(int(a, 16) ^ int(b, 16)).count("1")
    except Exception:
        return 99

c = sqlite3.connect(DB, uri=True)
c.row_factory = sqlite3.Row

def load(eid):
    o = c.execute("select * from normalized_observations where external_id=? limit 1", (eid,)).fetchone()
    imgs = c.execute("select media_index,image_url,dhash from media_fingerprints where external_id=? order by media_index", (eid,)).fetchall()
    j = {}
    if o and o["normalized_json"]:
        try:
            j = json.loads(o["normalized_json"])
        except Exception:
            pass
    return o, [dict(r) for r in imgs], j

def money(v):
    try:
        return f"{float(v)/1e6:.1f} tr"
    except Exception:
        return "—"

def side(eid, o, imgs, j, shared):
    title = j.get("title") or j.get("subject") or ""
    street = j.get("street") or j.get("street_name") or o["address_norm"] if o else ""
    body = (j.get("body") or j.get("description") or (o["text_norm"] if o else "") or "")[:900]
    rows = [("Giá", money(o["price_vnd"]) if o else "—"), ("Phòng ngủ", o["bedrooms"] if o else "—"),
            ("Diện tích", f'{o["area_m2"]} m²' if o and o["area_m2"] else "—"),
            ("Quận", o["district_norm"] if o else "—"), ("Địa chỉ", street or "—")]
    spec = "".join(f"<tr><th>{k}</th><td>{html.escape(str(v))}</td></tr>" for k, v in rows)
    pics = "".join(
        f'<a href="{html.escape(m["image_url"])}" target="_blank"><img loading="lazy" class="{"sh" if m["media_index"] in shared else ""}" src="{html.escape(m["image_url"])}"></a>'
        for m in imgs)
    return (f'<div class="side"><div class="id">Tin {eid} · <a href="https://www.nhatot.com/{eid}.htm" target="_blank">mở Nhà Tốt</a></div>'
            f'<div class="ttl">{html.escape(str(title))}</div><table>{spec}</table>'
            f'<div class="pics">{pics or "<i>không có ảnh</i>"}</div><details><summary>Chữ mô tả</summary><p>{html.escape(str(body))}</p></details></div>')

cards = []
for i, (a, b, why) in enumerate(PAIRS, 1):
    oa, ia, ja = load(a); ob, ib, jb = load(b)
    sa, sb = set(), set()
    for x in ia:
        for y in ib:
            if x["dhash"] and y["dhash"] and ham(x["dhash"], y["dhash"]) <= 5:
                sa.add(x["media_index"]); sb.add(y["media_index"])
    pid = f"{a}-{b}"
    cards.append(
        f'<section class="card"><h2>Cặp {i}</h2><p class="why">Vì sao bot hỏi: {html.escape(why)}. '
        f'Ảnh viền cam = ảnh bot coi là chung ({len(sa)} ảnh). Nhãn cũ của Khanh: <b>khác căn</b>.</p>'
        f'<div class="pair">{side(a, oa, ia, ja, sa)}{side(b, ob, ib, jb, sb)}</div>'
        f'<div class="vote" data-pair="{pid}">'
        + "".join(f'<label><input type="radio" name="p{i}" value="{v}"> {t}</label>' for v, t in
                  (("same", "Cùng một căn"), ("different", "Khác căn"), ("unsure", "Không chắc")))
        + '<input class="note" placeholder="Ghi chú (tuỳ chọn)"></div></section>')

page = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Xem lại 6 cặp</title><style>
:root{{--bg:#fff;--fg:#111;--mut:#666;--card:#f4f4f5;--line:#ddd;--hi:#f59e0b;--btn:#2481cc;--btnfg:#fff}}
@media (prefers-color-scheme:dark){{:root{{--bg:#17212b;--fg:#eee;--mut:#9aa;--card:#232e3c;--line:#334;--hi:#f59e0b;--btn:#5288c1}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,sans-serif;margin:0;padding:16px;max-width:1100px;margin:auto}}
.card{{background:var(--card);border-radius:12px;padding:12px;margin:14px 0}} h2{{margin:0 0 4px}} .why{{color:var(--mut);margin:0 0 8px}}
.pair{{display:grid;grid-template-columns:1fr 1fr;gap:10px}} @media(max-width:700px){{.pair{{grid-template-columns:1fr}}}}
.side{{border:1px solid var(--line);border-radius:10px;padding:8px;min-width:0}} .id{{font-size:13px;color:var(--mut)}} .ttl{{font-weight:600;margin:4px 0}}
table{{font-size:14px;border-collapse:collapse}} th{{text-align:left;color:var(--mut);font-weight:400;padding-right:10px}}
.pics{{display:flex;flex-wrap:wrap;gap:4px;margin:6px 0}} .pics img{{width:96px;height:96px;object-fit:cover;border-radius:6px;border:3px solid transparent}}
.pics img.sh{{border-color:var(--hi)}} .vote{{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin-top:10px}} .note{{flex:1;min-width:180px;padding:6px}}
button{{background:var(--btn);color:var(--btnfg);border:0;border-radius:8px;padding:10px 16px;font-size:15px}} textarea{{width:100%;height:120px}}
</style></head><body><h1>Xem lại 6 cặp bot hỏi trùng</h1>
<p>Khanh đã chấm 6 cặp này là <b>khác căn</b>, nhưng luật hiện tại vẫn hỏi "có phải căn cũ không". Xem ảnh + thông số, chọn lại cho từng cặp, rồi bấm nút cuối trang và dán kết quả vào chat.</p>
{''.join(cards)}
<button id="exp">Lấy kết quả</button><p><textarea id="out" readonly></textarea></p>
<script>document.getElementById('exp').onclick=()=>{{const r={{}};document.querySelectorAll('.vote').forEach(v=>{{const c=v.querySelector('input:checked');r[v.dataset.pair]={{v:c?c.value:null,note:v.querySelector('.note').value}}}});const t=JSON.stringify(r);const o=document.getElementById('out');o.value=t;try{{navigator.clipboard.writeText(t)}}catch(e){{}}}};</script>
</body></html>"""
OUT.write_text(page, encoding="utf-8")
print("ok", OUT, [(a, b) for a, b, _ in PAIRS])
