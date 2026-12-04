"""CHỈ ĐỌC: rà các căn có ảnh trông giống giấy tờ (biên lai, hoá đơn, ảnh chụp màn hình), không dùng AI.

Sự cố 04/12: căn tg:bb03b3657d83 lên trang công khai với 4 ảnh đều là giấy tờ (biên lai chuyển khoản, biểu mẫu có
chữ ký, bảng kê). Script này tìm các ca giống vậy để người xem bằng mắt; nó KHÔNG sửa, KHÔNG xoá, KHÔNG gửi ảnh đi đâu
(luật 04/12: bill không qua AI). Mở DB bằng sqlite URI mode=ro nên không thể ghi.

Dấu hiệu "giấy tờ" (luật đếm điểm ảnh, đo trên ảnh thu nhỏ 128x128):
  paper = tỉ lệ điểm ảnh gần trắng và gần như không màu (V >= 0.85, S <= 0.12): nền giấy / nền app ngân hàng.
  ink   = tỉ lệ điểm ảnh tối (V <= 0.35): chữ.
  Ảnh bị đánh dấu khi paper >= --paper (mặc định 0.55) và 0.01 <= ink <= 0.30: giấy tờ phải có chữ (ảnh phòng
  tường trắng có ink ~0.003 bị loại), ảnh quá tối bị loại.
  Đo 04/12 trên DB Windows (314 căn, 1.716 ảnh): ngưỡng ink 0 đánh dấu 5 ảnh / 1 căn, đều là phòng trắng (báo nhầm).
  Chưa đo trên giấy tờ thật (không có mẫu ngoài 4 ảnh sự cố): độ bắt được CHƯA KIỂM.
Căn bị liệt kê khi ảnh bìa bị đánh dấu, hoặc >= một nửa số ảnh bị đánh dấu.
Đây là bộ lọc gợi ý cho người xem, không phải phán quyết: ảnh phòng tường trắng sáng có thể bị đánh dấu.

Dùng (Windows, máy chủ thử hoặc thật đều chỉ đọc):
  python scripts/dev/scan_doc_photos.py --db broker_bot.db --photo-dir photos --out C:/tmp/doc_scan.csv
  python scripts/dev/scan_doc_photos.py --db ... --photo-dir ... --listing tg:bb03b3657d83
Không chạy trên prod khi chưa có Khanh duyệt; muốn tra sự kiện tạo một căn (chỉ đọc) thì:
  SELECT received_at, kind, media_group_id, substr(text,1,80), caption, door, status FROM intake_events
   WHERE broker_id=? AND received_at BETWEEN ? AND ? ORDER BY received_at;
"""
import argparse
import csv
import json
import os
import sqlite3
import sys

PHOTO_STATUSES = ("submitted", "draft", "negotiating")


def photo_features(path):
    """(paper, ink) in [0, 1], or None when the file cannot be read."""
    from PIL import Image
    try:
        with Image.open(path) as im:
            hsv = im.convert("RGB").resize((128, 128)).convert("HSV")
    except Exception:
        return None
    data = list(hsv.get_flattened_data() if hasattr(hsv, 'get_flattened_data') else hsv.getdata())
    n = len(data) or 1
    paper = sum(1 for _h, s, v in data if v >= 217 and s <= 31) / n
    ink = sum(1 for _h, _s, v in data if v <= 89) / n
    return round(paper, 3), round(ink, 3)


def looks_like_document(features, paper_min):
    return bool(features) and features[0] >= paper_min and 0.01 <= features[1] <= 0.30


def _local_names(photos_json):
    try:
        items = json.loads(photos_json or "[]")
    except ValueError:
        return []
    names = []
    for item in items if isinstance(items, list) else []:
        url = str((item or {}).get("web_url") or "") if isinstance(item, dict) else str(item or "")
        if "/media/" in url:
            names.append(url.rsplit("/media/", 1)[1])
        elif "/broker/" in url:          # R2 copy keeps the same uuid name
            names.append(url.rsplit("/broker/", 1)[1])
    return names


def scan(db_path, photo_dir, paper_min=0.55, listing=None):
    conn = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(db_path).replace("\\", "/"), uri=True)
    conn.row_factory = sqlite3.Row
    sql = "SELECT id, broker_id, status, photos, created_at FROM tg_listings WHERE status IN (%s)" % \
        ",".join("?" * len(PHOTO_STATUSES))
    args = list(PHOTO_STATUSES)
    if listing:
        sql, args = "SELECT id, broker_id, status, photos, created_at FROM tg_listings WHERE id=?", [listing]
    stats = {"listings": 0, "photos": 0, "missing_files": 0, "flagged_photos": 0, "flagged_listings": 0}
    rows_out = []
    for row in conn.execute(sql, args):
        names = _local_names(row["photos"])
        if not names:
            continue
        stats["listings"] += 1
        feats = []
        for name in names:
            path = os.path.join(photo_dir, os.path.basename(name))
            f = photo_features(path) if os.path.isfile(path) else None
            if f is None:
                stats["missing_files"] += 1
            stats["photos"] += 1
            feats.append((name, f))
        flags = [looks_like_document(f, paper_min) for _n, f in feats]
        stats["flagged_photos"] += sum(flags)
        cover = flags[0] if flags else False
        if cover or (flags and sum(flags) * 2 >= len(flags)):
            stats["flagged_listings"] += 1
            rows_out.append({"listing_id": row["id"], "broker_id": row["broker_id"], "status": row["status"],
                             "photos": len(flags), "doc_like": sum(flags), "cover_doc_like": cover,
                             "detail": " ".join("%s:%s" % (n[:8], f) for n, f in feats)})
    conn.close()
    return stats, rows_out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", required=True)
    ap.add_argument("--photo-dir", required=True)
    ap.add_argument("--paper", type=float, default=0.55)
    ap.add_argument("--listing")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    stats, rows = scan(a.db, a.photo_dir, a.paper, a.listing)
    print(json.dumps(stats, ensure_ascii=False))
    for r in rows[:50]:
        print(r["listing_id"], r["status"], "%d/%d" % (r["doc_like"], r["photos"]), "bia" if r["cover_doc_like"] else "")
    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["listing_id"])
            w.writeheader()
            w.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
