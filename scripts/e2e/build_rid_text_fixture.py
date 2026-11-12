"""Dựng scripts/e2e/fixtures/rid_texts.json: tin văn bản THẬT của 300 căn RID (chỉ đọc).

Nguồn: .coord/ridseed/m300.json + broker_bot.db của repo chính (chỉ đọc). SĐT trong tin được che bằng số giả (mask_phones). Mỗi tin ghi: rid, raw_text,
và vài trường đã parse (số PN, giá, quận, diện tích) để kịch bản chọn tin theo thuộc tính.
Chạy: python -m scripts.e2e.build_rid_text_fixture [main_repo]"""
import json
import os
import re
import sqlite3
import sys

MAIN = sys.argv[1] if len(sys.argv) > 1 else r"D:\TrueNest\TrueNestAssistant"

# SĐT Việt Nam mọi dạng (09xx..., 84..., +84..., có dấu chấm/cách/gạch). Không bắt số đứng sau chữ số, dấu chấm hoặc
# dấu phẩy để khỏi nuốt giá kiểu 1.000.000.
PHONE_RE = re.compile(r"(?<![\d.,])(\+?84|0)((?:[ .\-]?\d){9})(?!\d)")


def mask_phones(text, idx):
    """Che SĐT: giữ tiền tố và kiểu phân cách, thay chín chữ số cuối bằng số giả tất định 9 00000 NNN
    (NNN theo chỉ số tin và thứ tự xuất hiện) để parser vẫn thấy là SĐT nhưng không phải số thật."""
    count = [0]

    def sub(m):
        fake = "9" + "0" * 5 + "%03d" % ((idx * 3 + count[0]) % 1000)
        count[0] += 1
        it = iter(fake)
        body = "".join(next(it) if c.isdigit() else c for c in m.group(2))
        return m.group(1) + body
    return PHONE_RE.sub(sub, text)


def main():
    seed = json.load(open(os.path.join(MAIN, ".coord", "ridseed", "m300.json"), encoding="utf-8"))
    con = sqlite3.connect("file:" + os.path.join(MAIN, "broker_bot.db").replace("\\", "/") + "?mode=ro", uri=True)
    out = []
    for idx, it in enumerate(seed["items"]):
        row = con.execute("select raw_text, parsed from tg_listings where id=?", (it["listing_id"],)).fetchone()
        if not row or not (row[0] or "").strip():
            continue
        p = json.loads(row[1] or "{}")
        out.append({"rid": it["rid"], "text": mask_phones(row[0], len(out)), "beds": p.get("bedrooms"), "price": p.get("price_vnd"),
                    "district": p.get("district"), "area": p.get("area_m2")})
    dst = os.path.join(os.path.dirname(__file__), "fixtures", "rid_texts.json")
    json.dump({"source": "RID m300 via broker_bot.db (read-only)", "items": out}, open(dst, "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    print(len(out), "tin,", os.path.getsize(dst) // 1024, "KB")


if __name__ == "__main__":
    main()
