#!/usr/bin/env python
"""Chấm tự động một lượt thử Telegram thật RID50 (bot môi giới TrueNest).

Chỉ đọc: log lượt chạy (jsonl), tệp ca (jsonl), DB bot (mode=ro), ảnh ca (Pillow).
Không sửa DB, không đụng code bot.

Ví dụ:
  python grade_run.py --log .coord/tgtrial/rid50/run1.jsonl \
      --cases .coord/tgtrial/rid50/cases_masked.jsonl \
      --db _db_backups/tgtrial-20261105-231711.db --since 1793942289 \
      --out run1_grade.md

Sáu tiêu chí (mỗi ca): 1 mất ảnh, 2 ghép nhầm, 3 trả lời đầu <= 5 s,
4 câu báo ảnh <= 2 s, 5 có chữ "trục trặc", 6 kết quả cuối khớp nhãn.
Ký hiệu: OK đạt, X trượt, ? chưa chấm được, - không áp dụng / ca không chạy.

Độ phân giải thời gian: log ghi latency_s và date tin nhắn theo GIÂY NGUYÊN
(Telegram message.date), nên mỗi số đo có sai số tới +-1 s; "<= 2 s" có nghĩa
log ghi 0, 1 hoặc 2.
"""
import argparse
import datetime as dt
import json
import os
import re
import sqlite3
import sys

FIRST_REPLY_MAX = 5.0
PHOTO_ACK_MAX = 2.0
DHASH_THRESHOLD = 10          # khoảng cách Hamming tối đa coi là cùng ảnh
WINDOW_SLACK = 2.0            # giây, cho lệch đồng hồ / làm tròn giây

REJECT_RE = re.compile(
    r"chưa thể nhận|nhu cầu tìm nhà|không phải (tin )?cho thuê|thêm khách",
    re.I)
ASK_RE = re.compile(r"muốn ghép|ghép với|cập nhật căn cũ|đổi|giữ bản", re.I)
DUP_RE = re.compile(r"trùng|đã có (căn|tin)|cập nhật căn cũ", re.I)
WAIT_PHOTO_RE = re.compile(r"đang đợi ảnh|gửi.*ít nhất 1 ảnh|giữ bài", re.I)
TROUBLE_RE = re.compile(r"trục trặc", re.I)

# Bảng suy luận nhãn -> kết quả mong đợi (xem báo cáo).
#   non_rental : bài xe máy / tìm nhà / không phải cho thuê -> từ chối, không tạo
#                căn, nháp, bài giữ.
#   duplicate  : cặp pair-N; ca đứng sau trong cặp phải có dấu trùng
#                (duplicate_of hoặc câu báo trùng / cập nhật căn cũ).
#   studio     : nếu có dữ liệu parse thì property_type=studio hoặc bedrooms=0.
#   usd        : nếu có dữ liệu parse thì price_vnd >= 1.000.000 (đã quy đổi VND).
#   daily, multi_price, old_ward : chưa có quy tắc đo được -> chỉ kiểm "có kết
#                quả hợp lệ", phần còn lại ghi "chưa chấm được".
RENTAL_OK_KINDS = {"căn", "nháp", "chờ ảnh", "giữ ảnh", "hỏi"}


# ---------------------------------------------------------------- dhash
def dhash_file(path):
    """dHash 64 bit (16 hex), cùng thuật toán photos.compute_dhash của bot."""
    from PIL import Image
    im = Image.open(path).convert("L").resize((9, 8), Image.LANCZOS)
    px = list(im.getdata())
    bits = 0
    for r in range(8):
        for c in range(8):
            bits = (bits << 1) | (1 if px[r * 9 + c] > px[r * 9 + c + 1] else 0)
    return format(bits, "016x")


def hamming(a, b):
    try:
        return bin(int(a, 16) ^ int(b, 16)).count("1")
    except (TypeError, ValueError):
        return 64


# ---------------------------------------------------------------- nạp dữ liệu
def parse_iso(s):
    return dt.datetime.fromisoformat(s).timestamp()


def load_jsonl(path):
    out = []
    with open(path, encoding="utf8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def _jl(s, default):
    try:
        v = json.loads(s) if isinstance(s, str) else s
        return v if v is not None else default
    except (TypeError, ValueError):
        return default


def load_db_objects(db_path, since, broker):
    """Trả về danh sách đối tượng: listing / draft / hold sau mốc since."""
    uri = "file:" + db_path.replace("\\", "/") + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    objs = []
    try:
        for r in con.execute(
                "SELECT * FROM tg_listings WHERE broker_id=? AND created_at>=?",
                (broker, since)):
            hashes = list(_jl(r["photo_hashes"], {}).values()) \
                if isinstance(_jl(r["photo_hashes"], {}), dict) else []
            urls = _jl(r["photo_urls"], [])
            fids = _jl(r["photo_file_ids"], [])
            photos = _jl(r["photos"], [])
            n = max(len(photos), len(urls), len(fids))
            objs.append({
                "kind": "căn", "id": r["id"], "created": r["created_at"],
                "n_photos": n, "hashes": hashes, "status": r["status"],
                "duplicate_of": r["duplicate_of"],
                "parsed": _jl(r["parsed"], {}),
                "text": (r["raw_text"] or "")[:60],
            })
        for r in con.execute(
                "SELECT * FROM paste_drafts WHERE broker_id=? AND created_at>=?",
                (broker, since)):
            fids = _jl(r["photo_file_ids"], [])
            objs.append({
                "kind": "nháp", "id": r["id"], "created": r["created_at"],
                "n_photos": len(fids), "hashes": [], "status": "",
                "duplicate_of": r["duplicate_of"], "parsed": {},
                "text": (r["raw_text"] or "")[:60],
            })
        for r in con.execute(
                "SELECT * FROM paste_photo_holds WHERE broker_id=? "
                "AND created_at>=?", (broker, since)):
            fids = _jl(r["photo_file_ids"], [])
            objs.append({
                "kind": "giữ ảnh", "id": r["id"], "created": r["created_at"],
                "n_photos": len(fids), "hashes": [], "status": "",
                "duplicate_of": None, "parsed": {}, "text": "",
            })
    finally:
        con.close()
    objs.sort(key=lambda o: o["created"])
    return objs


def case_photo_hashes(case, photo_root=None):
    """Danh sách dhash ảnh của ca (None nếu tệp thiếu)."""
    out = []
    for p in case.get("photos") or []:
        cand = [p]
        if photo_root:
            cand.append(os.path.join(photo_root, case["id"],
                                     os.path.basename(p)))
        h = None
        for c in cand:
            if os.path.exists(c):
                try:
                    h = dhash_file(c)
                except Exception:
                    h = None
                break
        out.append(h)
    return out


# ---------------------------------------------------------------- lõi chấm
def build_windows(events, case_order):
    """id ca -> (bắt đầu, kết thúc) epoch theo thời điểm gửi trong log."""
    start = {}
    last_t = 0.0
    for e in events:
        if e.get("event") == "case_exchange" and e.get("sent"):
            start[e["id"]] = min(parse_iso(s["date"]) for s in e["sent"])
        if e.get("time"):
            last_t = max(last_t, parse_iso(e["time"]))
    ordered = sorted(start, key=lambda i: start[i])
    win = {}
    for i, cid in enumerate(ordered):
        end = start[ordered[i + 1]] if i + 1 < len(ordered) else last_t + 30
        win[cid] = (start[cid] - WINDOW_SLACK, end - WINDOW_SLACK)
    return win


def assign_objects(objs, windows, case_hashes, threshold=DHASH_THRESHOLD):
    """Gán đối tượng DB về ca: cửa sổ thời gian, đối chiếu dhash.

    Trả về (gán: cid -> [obj], không_gán: [obj]). Mỗi obj được thêm:
      _own_match   số ảnh khớp ảnh của chính ca được gán
      _foreign     {cid khác: số ảnh khớp} (chỉ ảnh không khớp ảnh ca mình)
      _moved_from  ca theo thời gian nếu đã dời theo dhash
    """
    assigned = {c: [] for c in windows}
    loose = []

    def match_counts(obj):
        counts = {}
        for h in obj["hashes"]:
            for cid, hs in case_hashes.items():
                if any(x and hamming(h, x) <= threshold for x in hs):
                    counts[cid] = counts.get(cid, 0) + 1
        return counts

    for o in objs:
        t = o["created"]
        by_time = None
        for cid, (a, b) in windows.items():
            if a <= t < b:
                by_time = cid
                break
        counts = match_counts(o) if o["hashes"] else {}
        o["_dhash_ok"] = bool(o["hashes"]) and any(
            case_hashes.get(c) for c in case_hashes)
        cid = by_time
        if by_time is None and not counts:
            loose.append(o)
            continue
        if counts and (by_time is None or counts.get(by_time, 0) == 0):
            best = max(counts, key=counts.get)
            o["_moved_from"] = by_time
            cid = best
        o["_case"] = cid
        # ảnh của đối tượng không khớp ảnh ca mình nhưng khớp ca khác
        own = case_hashes.get(cid, [])
        foreign = {}
        for h in o["hashes"]:
            if any(x and hamming(h, x) <= threshold for x in own):
                continue
            for c2, hs in case_hashes.items():
                if c2 != cid and any(x and hamming(h, x) <= threshold
                                     for x in hs):
                    foreign[c2] = foreign.get(c2, 0) + 1
        o["_foreign"] = foreign
        o["_unmatched"] = sum(
            1 for h in o["hashes"]
            if not any(x and hamming(h, x) <= threshold
                       for hs in case_hashes.values() for x in hs))
        o["_own_match"] = counts.get(cid, 0)
        assigned.setdefault(cid, []).append(o)
    return assigned, loose


def _texts(*events):
    out = []
    for e in events:
        if not e:
            continue
        for m in e.get("bot_messages", []):
            out.append(m)
        if e.get("final_text"):
            out.append({"text": e["final_text"], "buttons": [],
                        "latency_s": e.get("final_latency_s")})
    return out


def result_kind(objs, msgs, final_kind=None):
    for k in ("căn", "nháp", "giữ ảnh"):
        if any(o["kind"] == k for o in objs):
            # nháp không chữ và không ảnh coi như chờ ảnh
            if k == "nháp":
                real = [o for o in objs if o["kind"] == "nháp"]
                if all(o["n_photos"] == 0 for o in real):
                    return "chờ ảnh"
            return k
    texts = " ".join(m["text"] for m in msgs)
    if REJECT_RE.search(texts):
        return "từ chối"
    if any(m.get("buttons") for m in msgs) and ASK_RE.search(texts):
        return "hỏi"
    if WAIT_PHOTO_RE.search(texts):
        return "chờ ảnh"
    if final_kind:
        return str(final_kind)
    return "không có"


def grade_case(case, ex, cancel, objs, windows_known, order_idx, pair_first,
               n_hash_ok):
    """Chấm một ca; trả về dict các cột."""
    labels = case.get("labels") or []
    sent_photos = [s for s in (ex.get("sent") or []) if s.get("kind") == "photo"]
    n_sent = len(sent_photos)
    msgs = _texts(ex, cancel)
    has_final = any(k in ex for k in ("final_text", "final_kind",
                                      "final_latency_s", "timeout_no_final"))
    row = {"id": case["id"], "labels": labels, "mode": case.get("send_mode"),
           "n_sent": n_sent, "notes": []}
    notes = row["notes"]
    listing_like = [o for o in objs if o["kind"] in ("căn", "nháp")]
    holds = [o for o in objs if o["kind"] == "giữ ảnh"]
    row["objs"] = ",".join(o["id"].split(":")[0] + ":" + o["id"][-4:]
                           for o in objs) or "-"

    # (1) mất ảnh
    cands = listing_like + holds
    if n_sent == 0:
        row["c1"] = "-"
        row["n_db"] = "-"
    elif not cands:
        row["n_db"] = 0
        if has_final:
            row["c1"] = "X"
            notes.append("không có căn/nháp/bài giữ nào cho ca này")
        else:
            row["c1"] = "?"
            notes.append("DB không có gì cho ca (log cũ không có kết quả "
                         "cuối; ca bị huỷ sớm?)")
    else:
        n_db = max(o["n_photos"] for o in cands)
        row["n_db"] = n_db
        if n_db < n_sent:
            row["c1"] = "X"
            notes.append(f"mất ảnh {n_sent}->{n_db}")
        else:
            row["c1"] = "OK"
        if any(o["kind"] == "nháp" for o in cands):
            notes.append("ảnh nháp chỉ đếm file_id, không so được dhash")

    # (2) ghép nhầm
    bad = []
    for o in objs:
        if o.get("_foreign"):
            bad.append("ảnh của ca " + ",".join(
                f"{c[-4:]}x{n}" for c, n in o["_foreign"].items())
                + f" nằm trong {o['id'][-4:]}")
    if len(listing_like) > 1:
        bad.append(f"{len(listing_like)} căn/nháp cho một bài")
    unk = sum(o.get("_unmatched", 0) for o in objs)
    if bad:
        row["c2"] = "X"
        notes.extend(bad)
    elif unk:
        row["c2"] = "?"
        notes.append(f"{unk} ảnh của căn không khớp ảnh nào của ca nào")
    elif not objs:
        row["c2"] = "-"
    else:
        row["c2"] = "OK"
        if not any(o["hashes"] for o in objs):
            row["c2"] = "?"
            notes.append("không so được dhash (chỉ có file_id)")
    for o in objs:
        if "_moved_from" in o:
            notes.append(f"{o['id'][-4:]} dời theo dhash từ ca "
                         f"{str(o.get('_moved_from'))[-4:]}")

    # (3) trả lời đầu
    lat = [m.get("latency_s") for m in ex.get("bot_messages", [])
           if m.get("latency_s") is not None]
    if not lat:
        row["c3"] = "X"
        row["first"] = None
        notes.append("bot không trả lời")
    else:
        row["first"] = lat[0]
        row["c3"] = "OK" if lat[0] <= FIRST_REPLY_MAX else "X"
    row["max_lat"] = ex.get("max_latency_s")

    # (4) câu báo ảnh
    ack = ex.get("photo_ack_s")
    if n_sent == 0:
        row["c4"] = "-"
    elif ack is None:
        row["c4"] = "X"
        notes.append("không thấy câu báo ảnh")
    else:
        row["c4"] = "OK" if ack <= PHOTO_ACK_MAX else "X"
    row["ack"] = ack

    # (5) trục trặc
    tr = bool(ex.get("trouble")) or any(TROUBLE_RE.search(m["text"])
                                        for m in msgs)
    row["c5"] = "X" if tr else "OK"
    if tr:
        notes.append("có chữ trục trặc")

    # (6) kết quả cuối
    kind = result_kind(objs, msgs, ex.get("final_kind"))
    row["kind"] = kind
    verdict = "OK"
    why = []
    if ex.get("timeout_no_final"):
        verdict = "X"
        why.append("hết hạn không có kết quả cuối")
    elif kind == "không có" and not has_final and "non_rental" not in labels:
        verdict = "?"
        why.append("log không có kết quả cuối, DB không có đối tượng")
    if "non_rental" in labels:
        if kind != "từ chối":
            verdict = "X"
            why.append(f"nhãn non_rental nhưng ra '{kind}'")
    else:
        if kind == "không có" and verdict == "?":
            pass
        elif kind not in RENTAL_OK_KINDS:
            verdict = "X"
            why.append(f"bài cho thuê nhưng ra '{kind}'")
        elif kind == "hỏi":
            if verdict == "OK":
                verdict = "?"
            why.append("chỉ thấy câu hỏi, chưa biết quyết định")
        elif kind == "giữ ảnh" and (case.get("text") or "").strip() \
                and n_sent > 0:
            verdict = "X"
            why.append("ảnh bị giữ lẻ, không ghép với chữ")
        elif kind == "chờ ảnh" and n_sent > 0:
            if has_final or listing_like or holds:
                verdict = "X"
                why.append("đã gửi ảnh nhưng ra 'chờ ảnh'")
            else:
                verdict = "?"
                why.append("chỉ có câu 'giữ bài' trong log, DB trống")
        elif kind == "chờ ảnh" and n_sent == 0 and verdict == "OK":
            pass
        if verdict == "OK":
            parsed = {}
            for o in objs:
                if o["kind"] == "căn" and o.get("parsed"):
                    parsed = o["parsed"]
            if "studio" in labels:
                if parsed:
                    ok = parsed.get("property_type") == "studio" or \
                        parsed.get("bedrooms") == 0
                    if not ok:
                        verdict = "X"
                        why.append("nhãn studio nhưng parse không phải studio")
                else:
                    verdict, why = "?", why + ["studio: chưa có dữ liệu parse"]
            if "usd" in labels and verdict == "OK":
                if parsed:
                    p = parsed.get("price_vnd")
                    if not p or p < 1_000_000:
                        verdict = "X"
                        why.append(f"nhãn usd nhưng price_vnd={p}")
                else:
                    verdict, why = "?", why + ["usd: chưa có dữ liệu parse"]
            if verdict == "OK" and set(labels) & {"daily", "multi_price",
                                                  "old_ward"}:
                verdict = "?"
                why.append("nhãn " + "/".join(sorted(
                    set(labels) & {"daily", "multi_price", "old_ward"}))
                    + ": chưa có luật đo")
        if "duplicate" in labels and not pair_first and verdict in ("OK", "?"):
            dup = any(o.get("duplicate_of") for o in objs) or any(
                DUP_RE.search(m["text"]) for m in msgs)
            if dup:
                why.append("có dấu trùng")
            else:
                verdict = "?"
                why.append("ca trùng nhưng chưa thấy dấu trùng "
                           "(có thể chỉ hiện lúc xác nhận)")
    row["c6"] = verdict
    notes.extend(why)
    return row


def grade_run(events, cases, objs, case_hashes, threshold=DHASH_THRESHOLD):
    """Điểm vào thuần: trả (rows, loose_objs)."""
    ex_by = {}
    cancel_by = {}
    for e in events:
        if e.get("event") == "case_exchange":
            ex_by[e["id"]] = e
        elif e.get("event") == "case_cancel":
            cancel_by[e["id"]] = e
    windows = build_windows(events, [c["id"] for c in cases])
    assigned, loose = assign_objects(objs, windows, case_hashes, threshold)
    # cặp trùng: ca xuất hiện sớm hơn trong log là "đầu cặp"
    first_of_pair = {}
    for c in sorted((c for c in cases if c["id"] in windows),
                    key=lambda c: windows[c["id"]][0]):
        for lb in c.get("labels") or []:
            if lb.startswith("pair-"):
                first_of_pair.setdefault(lb, c["id"])
    rows = []
    for i, c in enumerate(cases):
        cid = c["id"]
        if cid not in ex_by:
            rows.append({"id": cid, "labels": c.get("labels") or [],
                         "mode": c.get("send_mode"), "not_run": True,
                         "notes": ["ca không có trong log"],
                         "n_sent": len(c.get("photos") or [])})
            continue
        pf = True
        for lb in c.get("labels") or []:
            if lb.startswith("pair-") and first_of_pair.get(lb) != cid:
                pf = False
        rows.append(grade_case(c, ex_by[cid], cancel_by.get(cid),
                               assigned.get(cid, []), True, i, pf, 0))
    return rows, loose


# ---------------------------------------------------------------- báo cáo
CRIT = [("c1", "1 mất ảnh"), ("c2", "2 ghép nhầm"), ("c3", "3 trả lời đầu <=5s"),
        ("c4", "4 câu báo ảnh <=2s"), ("c5", "5 không 'trục trặc'"),
        ("c6", "6 kết quả khớp nhãn")]


def totals(rows):
    ran = [r for r in rows if not r.get("not_run")]
    out = {}
    for k, name in CRIT:
        ok = sum(1 for r in ran if r[k] == "OK")
        bad = sum(1 for r in ran if r[k] == "X")
        unk = sum(1 for r in ran if r[k] == "?")
        out[k] = (ok, bad, unk, len(ran))
    return out


def render(rows, loose, meta):
    L = []
    L.append("# Chấm lượt RID50 tự động")
    L.append("")
    L.append(f"- log: {meta['log']}  | db: {meta['db']}  | since: {meta['since']}"
             f"  | broker: {meta['broker']}")
    L.append(f"- Ca trong tệp: {len(rows)}; ca có trong log: "
             f"{sum(1 for r in rows if not r.get('not_run'))}")
    L.append("- Độ phân giải thời gian log: GIÂY NGUYÊN (message.date), sai số "
             "+-1 s; dhash ngưỡng Hamming <= " + str(meta["threshold"]))
    L.append("- OK đạt | X trượt | ? chưa chấm được | - không áp dụng")
    L.append("")
    L.append("| # | ca | nhãn | chế độ | ảnh gửi/DB | đối tượng | 1 | 2 | 3 | 4 "
             "| 5 | 6 | trả lời đầu (s) | ack (s) | kết quả | ghi chú |")
    L.append("|" + "---|" * 16)
    for i, r in enumerate(rows, 1):
        if r.get("not_run"):
            L.append(f"| {i} | {r['id'][-10:]} | {','.join(r['labels'])} | "
                     f"{r.get('mode')} | {r['n_sent']}/- | - | - | - | - | - | "
                     f"- | - | - | - | không chạy | {r['notes'][0]} |")
            continue
        L.append(
            f"| {i} | {r['id'][-10:]} | {','.join(r['labels'])} | {r['mode']} | "
            f"{r['n_sent']}/{r['n_db']} | {r['objs']} | {r['c1']} | {r['c2']} | "
            f"{r['c3']} | {r['c4']} | {r['c5']} | {r['c6']} | {r['first']} | "
            f"{r['ack']} | {r['kind']} | {'; '.join(r['notes'])} |")
    T = totals(rows)
    L.append("")
    L.append("**Tổng** (đạt/áp dụng; X trượt, ? chưa chấm): "
             + " | ".join(f"{name}: {T[k][0]}/{T[k][3]} (X{T[k][1]}, ?{T[k][2]})"
                          for k, name in CRIT))
    if loose:
        L.append("")
        L.append("Đối tượng DB không gán được ca nào (ngoài cửa sổ thời gian, "
                 "không khớp dhash): " + ", ".join(
                     f"{o['id']}({o['kind']},{o['n_photos']} ảnh)"
                     for o in loose))
    return "\n".join(L) + "\n"


def summary(rows, loose):
    T = totals(rows)
    ran = T["c1"][3]
    lines = [f"Ca chạy {ran}/{len(rows)}; không chạy {len(rows) - ran}."]
    for k, name in CRIT:
        ok, bad, unk, n = T[k]
        lines.append(f"  {name}: {ok}/{n}  (X={bad}, ?={unk})")
    flagged = [r for r in rows if not r.get("not_run") and
               (r["c1"] == "X" or r["c2"] == "X")]
    for r in flagged[:6]:
        lines.append(f"  ! {r['id'][-6:]}: " + "; ".join(r["notes"])[:110])
    if loose:
        lines.append(f"  Đối tượng DB không gán được: {len(loose)}")
    return "\n".join(lines[:15])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--log", required=True)
    ap.add_argument("--cases", required=True)
    ap.add_argument("--db", default=r"D:\TrueNest\TrueNestAssistant\broker_bot.db")
    ap.add_argument("--since", type=float, required=True,
                    help="epoch (như run1_since.txt)")
    ap.add_argument("--broker", type=int, default=9119079238)
    ap.add_argument("--out", required=True)
    ap.add_argument("--photo-root", default=None,
                    help="thư mục ảnh ca nếu đường dẫn trong cases không còn")
    ap.add_argument("--threshold", type=int, default=DHASH_THRESHOLD)
    a = ap.parse_args(argv)
    events = [e for e in load_jsonl(a.log) if "id" in e]
    cases = load_jsonl(a.cases)
    objs = load_db_objects(a.db, a.since, a.broker)
    run_ids = {e["id"] for e in events}
    case_hashes = {c["id"]: case_photo_hashes(c, a.photo_root)
                   for c in cases if c["id"] in run_ids}
    rows, loose = grade_run(events, cases, objs, case_hashes, a.threshold)
    meta = {"log": a.log, "db": a.db, "since": a.since, "broker": a.broker,
            "threshold": a.threshold}
    with open(a.out, "w", encoding="utf8") as f:
        f.write(render(rows, loose, meta))
    out = summary(rows, loose)
    sys.stdout.buffer.write((out + "\n").encode("utf8", "replace"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
