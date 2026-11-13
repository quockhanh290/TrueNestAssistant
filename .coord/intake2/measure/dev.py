"""DEV run only: gold 300, sim corpus 30, hand variants. Holdout sets are NOT touched here."""
import json, sys, os, re, logging
sys.path.insert(0, r"C:\tmp\ik2"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.update(LISTING_AI="0", BOT_DB_PATH=r"C:\tmp\ik2_run\m.sqlite"); os.chdir(r"C:\tmp\ik2")
sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.CRITICAL)
import cand
G = r"D:\TrueNest\TrueNestPARSEGOLD\\"
posts = json.load(open(G + "gold_posts.json", encoding="utf-8")); labels = json.load(open(G + "gold_labels.json", encoding="utf-8"))
corpus = json.load(open(r"D:\TrueNest\TrueNestAssistant\.coord\fwdfix\sim\corpus.json", encoding="utf-8"))
RENT = ["Khách em cần tìm căn 2PN Sơn Trà dưới 12tr", "Cần thuê 2PN Hải Châu 10tr", "Mình cần thuê nhà nguyên căn ở Ngũ Hành Sơn, ngân sách 15tr", "Em đang tìm phòng trọ gần ĐH Duy Tân", "Tìm căn hộ 1PN view biển dài hạn", "Cần tìm nhà cho thuê 3PN Sơn Trà", "Looking for a 2 bedroom apartment in An Thuong", "Hi everyone, I'm looking to rent a studio in My Khe", "Anyone have a 1BR near the beach?", "Gia đình mình cần thuê căn 2PN gần biển", "Can thue can ho 2pn Son Tra", "Bạn em muốn thuê studio Hải Châu tầm 7tr"]
NOT_RENT = ["Cho thuê 2PN 12tr An Thượng", "Cần cho thuê căn hộ 2PN Hải Châu", "Tìm khách thuê căn 2PN Sơn Trà 12tr", "For rent 2BR, looking for tenant, 15m", "Nhà đang tìm khách thuê dài hạn 8tr", "Phù hợp cho gia đình cần thuê dài hạn, 2PN 12tr", "Need tenant for 2 bedroom apartment 12 million", "Apartment for rent. Looking for long term tenants", "Cần pass lại phòng 5tr", "Cho thuê nhà, khách cần thuê liên hệ 0905123456"]
SALE = ["Bán nhà 3 tỷ", "Bán nhà 2 tầng Hải Châu giá 3 tỷ 2", "Cần bán căn hộ Monarchy 2PN giá 3,5 tỷ", "Bán đất mặt tiền Sơn Trà 5 tỷ, sổ đỏ chính chủ", "ban nha 3 ty hai chau", "Bán iPhone 14 Pro Max 256GB giá 15tr", "Bán xe SH 2020 giá 60tr nha, chính chủ", "House for sale in Son Tra 5 billion", "Thanh lý tủ lạnh 3 triệu nha, ai cần ib", "Pass lại laptop Dell 8tr nha mọi người"]
NOT_SALE = ["Cho thuê nhà gần chợ, bán kính 1km có siêu thị, 12tr", "Ban công rộng, 2PN 12tr An Thượng", "Căn hộ có ban công view biển 2PN 15tr/tháng", "Nhà mặt tiền cho thuê hoặc bán, 2PN 20tr/tháng", "Bán đảo Sơn Trà, cho thuê villa 40tr", "Rental near market, 2BR 12m", "Phòng 25m2 bàn ghế đầy đủ, 5tr"]
out = {}
print("RENTER hits gold", [p["text"][:90].replace("\n", " ") for p in posts if cand.looks_like_renter_request(p["text"])])
print("RENTER hits corpus", [(c["n"], c["text"][:70]) for c in corpus if cand.looks_like_renter_request(c["text"])])
print("RENT miss", [t for t in RENT if not cand.looks_like_renter_request(t)]); print("RENT fp", [t for t in NOT_RENT if cand.looks_like_renter_request(t)])
print("SALE hits gold", [p["text"][:90].replace("\n", " ") for p in posts if cand.looks_like_sale(p["text"])])
print("SALE hits corpus", [(c["n"], c["text"][:70]) for c in corpus if cand.looks_like_sale(c["text"])])
print("SALE miss", [t for t in SALE if not cand.looks_like_sale(t)]); print("SALE fp", [t for t in NOT_SALE if cand.looks_like_sale(t)])
tp = fp = fn = 0; fps = []; fns = []
for p in posts:
    m = bool(labels.get(p["id"], {}).get("multi_unit")); h = cand.has_several_prices(p["text"])
    tp += m and h; fp += (not m) and h; fn += m and not h
    if h and not m: fps.append((cand.rent_amounts(p["text"]), p["text"][:80].replace("\n", " ")))
    if m and not h: fns.append((cand.rent_amounts(p["text"]), p["text"][:80].replace("\n", " ")))
print(f"MULTI dev tp={tp} fp={fp} fn={fn}"); print("FP", *fps[:30], sep="\n  "); print("FN n", len(fns))
def ctx(t):
    f = cand._fold(t); return [f[max(0,m.start()-40):m.end()+25].replace("\n"," ") for m in cand._AMT.finditer(re.sub(r"₫\s*[\d.,]+(?:\s*-\s*\d+)?"," ",f))][:5]
for p in posts:
    if cand.has_several_prices(p["text"]) and not labels.get(p["id"],{}).get("multi_unit"): print("CTX", cand.rent_amounts(p["text"]), ctx(p["text"]))

