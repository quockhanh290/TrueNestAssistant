"""Phân loại từng lần gửi (uid,k): đã thành căn / còn là nháp giữ / mất; ảnh có đúng của lần gửi đó không."""
import sqlite3, sys, json, re, glob, os
def code(uid, k):
    n = uid * 10 + k; s = ""
    for _ in range(6): s += chr(97 + n % 26); n //= 26
    return "Qz" + s
out = {}
for f in sorted(glob.glob("C:/tmp/multibroker/mb_load_*.db"), key=lambda p: (len(p), p)):
    tag = os.path.basename(f)[8:-3]
    n = int(tag.split("_")[0])
    c = sqlite3.connect(f); c.row_factory = sqlite3.Row
    tabs = [r[0] for r in c.execute("select name from sqlite_master where type='table' and name like '%draft%'")]
    L = [dict(r) for r in c.execute("select id,broker_id,status,raw_text,photos from tg_listings")]
    P = []
    for t in tabs:
        cols = [r[1] for r in c.execute(f"pragma table_info({t})")]
        for r in c.execute(f"select * from {t}"): P.append((t, dict(zip(cols, r))))
    cnt = {"listing": 0, "kept_draft": 0, "lost": 0}; wrongphoto = 0; nophoto = 0; multi = 0
    lost = []
    for i in range(n):
        uid = 9000 + i
        for k in range(4):
            cd = code(uid, k)
            hits = [l for l in L if cd in l["raw_text"] and l["broker_id"] == uid]
            if hits:
                cnt["listing"] += 1; multi += len(hits) > 1
                ph = hits[0]["photos"] or ""
                ids = re.findall(r'"telegram_file_id": "([^"]+)"', ph)
                if not ids: nophoto += 1
                elif any(not x.startswith(f"PH{uid}x{k}x") for x in ids): wrongphoto += 1
            elif any(cd in json.dumps(d, ensure_ascii=False, default=str) for _, d in P):
                cnt["kept_draft"] += 1
            else:
                cnt["lost"] += 1; lost.append((uid, k))
    out[tag] = {"sent_in": n * 4, **cnt, "listing_no_photo": nophoto, "listing_wrong_photo": wrongphoto, "dup_listing": multi, "lost_sample": lost[:6], "draft_tables": tabs}
    print(tag, out[tag])
