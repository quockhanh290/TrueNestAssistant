"""Gộp A.json, D.json, B_*.json thành bundle JSON + bảng markdown."""
import collections
import json
import os
import re
import sys

import common

TIERS = ("free", "premium", "trial")
TIER_VI = {"free": "Free", "premium": "Premium", "trial": "Đang dùng thử"}


def ai_status(tree, prod):
    """Chỉ nói bật hay tắt; không đọc/in giá trị khoá."""
    out = {}
    src = open(os.path.join(tree, "listing_ai.py"), encoding="utf-8").read()
    out["code_gate"] = ("gọi API khi LISTING_AI != '0' VÀ biến môi trường ANTHROPIC_API_KEY không rỗng; thiếu một trong hai thì trả None và rơi về bộ đọc luật"
                        if 'os.environ.get("LISTING_AI", "1") == "0"' in src and "ANTHROPIC_API_KEY" in src else "không xác định được cổng trong mã")
    start = os.path.join(prod, "start-all.ps1")
    keyf = os.path.join(prod, "anthropic_key.txt")
    s = open(start, encoding="utf-8", errors="replace").read() if os.path.exists(start) else ""
    out["start_all_loads_key_file"] = "anthropic_key.txt" in s and "ANTHROPIC_API_KEY" in s
    out["start_all_sets_LISTING_AI"] = "LISTING_AI" in s
    out["key_file_non_empty"] = os.path.exists(keyf) and os.path.getsize(keyf) > 20
    envf = os.path.join(prod, ".env")
    out["dotenv_has_LISTING_AI_or_ANTHROPIC"] = bool(os.path.exists(envf) and re.search(r"^\s*(LISTING_AI|ANTHROPIC)", open(envf, encoding="utf-8", errors="replace").read(), re.M))
    on = out["start_all_loads_key_file"] and out["key_file_non_empty"] and not out["start_all_sets_LISTING_AI"]
    out["production_ai"] = "BẬT (theo cấu hình: start-all nạp khoá từ tệp, không có công tắc tắt)" if on else "TẮT hoặc không xác định"
    out["verified_level"] = "cấu hình đã xác minh; tiến trình đang chạy thật chưa kiểm (không đọc được biến môi trường của tiến trình khác)"
    out["sim_ai"] = "TẮT (LISTING_AI=0 và ANTHROPIC_API_KEY bị xoá khỏi môi trường của sim); không gọi API"
    out["gap"] = ("Khoảng cách: production dùng AI Haiku đọc giá/quận/phường/đường/cọc/thuê tối thiểu/điện nước trước rồi mới tới bộ luật; "
                  "sim chỉ đo bộ luật. Số trường giá, quận, cọc, thuê tối thiểu trong bảng A là CẬN DƯỚI của chất lượng production.")
    return out


def fmt(v):
    if v is None:
        return "–"
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v)


def build(run_dir, tree, prod, out_dir):
    A = json.load(open(os.path.join(run_dir, "A.json"), encoding="utf-8"))["results"]
    D = json.load(open(os.path.join(run_dir, "D.json"), encoding="utf-8"))
    B = {t: json.load(open(os.path.join(run_dir, f"B_{t}.json"), encoding="utf-8")) for t in TIERS if os.path.exists(os.path.join(run_dir, f"B_{t}.json"))}
    bundle = {"tree": tree, "A": A, "D": D["results"], "D_speedup_K": D.get("K"), "B": B, "C": ai_status(tree, prod)}
    json.dump(bundle, open(os.path.join(out_dir, "brokersim.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    L = []
    P = L.append
    P(f"# Bài giả lập môi giới toàn luồng — cây `{tree}`")
    P("")
    P("Mọi số dưới đây do máy đo trên DB tạm (C:\\tmp\\brokersim), bot giả, máy chủ mini app thật và Chromium thật. AI đọc bài TẮT. Không gọi Telegram/API thật.")
    P("")
    # ---- C
    c = bundle["C"]
    P("## Phần C. AI đọc bài")
    for k in ("production_ai", "verified_level", "code_gate", "sim_ai", "gap"):
        P(f"- **{k}**: {c[k]}")
    P(f"- chi tiết kiểm: start-all nạp tệp khoá={c['start_all_loads_key_file']}, tệp khoá không rỗng={c['key_file_non_empty']}, start-all đặt LISTING_AI={c['start_all_sets_LISTING_AI']}")
    P("")
    # ---- A
    corp = [r for r in A if r["group"] == "corpus"]
    bad = [r for r in A if r["group"] == "bad"]
    P("## Phần A1. Mỗi tin một dòng")
    P("Cột: căn = số căn tạo ra; tt = trạng thái ngay sau Lưu; hỏi = bot hỏi tiếp (nút nhanh/form); đăng = số căn `submitted` sau khi trả lời hết câu hỏi (trả lời tổng hợp: 2PN, 1 WC, full, trống ngay, 6 tháng, cọc 1, thú cưng 'allowed'); gold = so với PARSEGOLD (area/nội thất/cọc/thuê tối thiểu; giá, phòng ngủ, quận KHÔNG có đáp án gold).")
    P("")
    P("| bài | cách | căn | tt | giá | PN | quận | m² | thiếu | hỏi | đăng | gold | bot trả lời đầu tiên |")
    P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")

    def goldcell(g):
        if not g:
            return "–"
        parts = []
        for f, short in (("area_m2", "m2"), ("furnishing", "nt"), ("deposit_months", "cọc"), ("min_lease_months", "thuê")):
            s = g[f]
            if s.startswith("không"):
                continue
            parts.append(f"{short}:{s}" + (f"({fmt(g[f + '_vals'][0])}→{fmt(g[f + '_vals'][1])})" if s in ("sai", "thừa") else ""))
        return ", ".join(parts) or "không có đáp án"
    for r in corp + bad:
        ls = r.get("listings") or [{}]
        l = ls[0]
        miss = l.get("missing")
        miss = len(miss) if isinstance(miss, list) else fmt(miss)
        lab = r.get("label") if r["group"] == "bad" else f"#{r['n']}"
        P(f"| {lab} | {r['mode_vi']} | {r.get('n_listings', 'lỗi')} | {fmt(l.get('status'))} | {fmt(l.get('price'))} | {fmt(l.get('bedrooms'))} | {fmt(l.get('district'))} | {fmt(l.get('area_m2'))} | {miss} | "
          f"{'có' if r.get('asked_followup') else 'không'} | {fmt(r.get('live_after_answers'))} | {goldcell(r.get('gold'))} | {(r.get('first_reply') or '').replace('|', '/')[:70]} |")
    P("")
    P("### Gold theo cách gửi (30 bài, trường có đáp án)")
    P("| cách | trường | có đáp án | đúng | trống | sai | thừa (đáp án trống mà máy đọc ra) |")
    P("|---|---|---|---|---|---|---|")
    for mode in ("hand", "fwd2", "album", "photo_first"):
        for f in ("area_m2", "furnishing", "deposit_months", "min_lease_months"):
            cnt = collections.Counter()
            for r in corp:
                if r["mode"] == mode and r.get("gold"):
                    cnt[r["gold"][f].split(" ")[0]] += 1
            has = cnt["đúng"] + cnt["trống"] + cnt["sai"]
            P(f"| {mode} | {f} | {has} | {cnt['đúng']} | {cnt['trống']} | {cnt['sai']} | {cnt['thừa']} |")
    P("")
    # ---- A2
    P("## Phần A2. Mức trễ giữa các tin (GIẢ ĐỊNH, chưa đo trên Telegram thật)")
    P(f"Đồng hồ giả tăng tốc {D.get('K')} lần; cửa sổ ảo: album 2 giây, gom 5 giây, thêm ảnh 3 giây. 'ghép đúng' = đúng 1 căn mang đúng chữ và đủ ảnh của nó; 'ảnh về đúng' = mọi ảnh đã nằm trong căn nào đó, không ảnh lạ.")
    P("")
    P("| tình huống | căn | nháp chờ ảnh | ghép đúng | ảnh về đúng | số ảnh mỗi căn | bot trả lời đầu |")
    P("|---|---|---|---|---|---|---|")
    for r in D["results"]:
        P(f"| {r['id']} | {r.get('n_listings', 'lỗi')} | {r.get('n_drafts_kept', '')} | {'có' if r.get('matched_ok') else 'KHÔNG'} | "
          f"{'có' if r.get('photos_all_landed') and not r.get('photos_dupe_or_stray') else 'KHÔNG'} | {[len(x['photos']) for x in r.get('listings', [])]} | {(r.get('first_reply') or '')[:50].replace('|', '/')} |")
    P("")
    # ---- B
    P("## Phần B. Phủ tính năng")
    for t, d in B.items():
        rows = d["rows"]
        inv = d["inventory"]
        P(f"### Gói {TIER_VI[t]} (thiết lập: {d.get('setup') or ('tier=' + t)}; gói thật lúc chạy web={d.get('tier_at_web')}, sau khi duyệt nút bot={d.get('tier_after_crawl')})")
        cnt = collections.Counter((r["kind"], r["status"].split(" (")[0]) for r in rows)
        kinds = ["lệnh bot", "nút bot", "web API", "trang khách /s/", "trang mini app", "thao tác Chromium"]
        P("| loại | đã đi | chặn theo gói | lỗi | chưa đi | tổng dòng |")
        P("|---|---|---|---|---|---|")
        for k in kinds:
            tot = sum(v for (kk, _), v in cnt.items() if kk == k)
            P(f"| {k} | {cnt[(k, 'đã đi')]} | {cnt[(k, 'chặn theo gói')]} | {cnt[(k, 'lỗi')]} | {cnt[(k, 'chưa đi')]} | {tot} |")
        tapped = [r["name"].split(" [")[0] for r in rows if r["kind"] == "nút bot"]
        covered = [p for p in inv["callback_prefixes"] if any(x.startswith(p) for x in tapped)]
        P(f"- Lệnh bot đăng ký: {len(inv['commands'])}; tiền tố nút (callback) trong on_callback: {len(inv['callback_prefixes'])}, đã bấm ít nhất một nút thuộc {len(covered)}; "
          f"tuyến mini app khai báo: {len(inv['routes'])} (đi {sum(1 for r in rows if r['kind']=='trang mini app' and r['status'].startswith('đã đi'))}).")
        P("")
        P("| loại | mục | kết quả | chi tiết / lỗi |")
        P("|---|---|---|---|")
        for r in rows:
            if r["kind"] == "nút bot" and r["status"].startswith("đã đi"):
                continue
            P(f"| {r['kind']} | {r['name'][:60].replace('|', '/')} | {r['status']} | {(r['detail'] + ' ' + r['error']).strip().replace('|', '/')[:150]} |")
        notcovered = [p for p in inv["callback_prefixes"] if p not in covered]
        P("")
        P(f"Tiền tố nút CHƯA bấm được ({len(notcovered)}): " + ", ".join(notcovered))
        P("")
    open(os.path.join(out_dir, "brokersim.md"), "w", encoding="utf-8").write("\n".join(L))
    return bundle


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
