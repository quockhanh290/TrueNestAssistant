"""Dựng scripts/e2e/fixtures/rid_photo_manifest.json: ảnh thật của tin RID (chỉ đọc).

Nguồn: .coord/ridseed/m300.json (300 căn lấy từ RID) + broker_bot.db của repo chính (chỉ đọc)
+ thư mục photos/ của repo chính. Mỗi ảnh ghi: rid, tên tệp, dhash. Bỏ ảnh gần trùng ảnh trước
(dhash cách <= 8) để hai file_id khác nhau không bao giờ ra hai ảnh bị coi là một.
Chạy: python -m scripts.e2e.build_rid_photo_manifest [main_repo]"""
import json
import os
import sqlite3
import sys

MAIN = sys.argv[1] if len(sys.argv) > 1 else r"D:\TrueNest\TrueNestAssistant"


def ham(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def main():
    seed = json.load(open(os.path.join(MAIN, ".coord", "ridseed", "m300.json"), encoding="utf-8"))
    con = sqlite3.connect("file:" + os.path.join(MAIN, "broker_bot.db").replace("\\", "/") + "?mode=ro", uri=True)
    have = set(os.listdir(os.path.join(MAIN, "photos")))
    out, kept = [], []
    for it in seed["items"]:
        row = con.execute("select photo_urls, photo_hashes from tg_listings where id=?", (it["listing_id"],)).fetchone()
        if not row:
            continue
        urls, hashes = json.loads(row[0] or "[]"), json.loads(row[1] or "{}")
        for u in urls:
            name, dh = u.rsplit("/", 1)[-1], hashes.get(u)
            if name not in have or not dh:
                continue
            if any(ham(dh, k) <= 8 for k in kept):
                continue
            kept.append(dh)
            out.append({"rid": it["rid"], "file": name, "dhash": dh})
    dst = os.path.join(os.path.dirname(__file__), "fixtures", "rid_photo_manifest.json")
    json.dump({"source": "RID m300 via broker_bot.db (read-only)", "photos": out}, open(dst, "w", encoding="utf-8"), indent=0)
    size = sum(os.path.getsize(os.path.join(MAIN, "photos", o["file"])) for o in out)
    print(len(out), "ảnh,", round(size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
