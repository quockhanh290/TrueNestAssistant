"""Ghi bang-doi.md tu rows.json. Dung: gen_md.py <rows.json> <out.md>"""
import json, sys
rows = json.load(open(sys.argv[1], encoding="utf-8"))
G = [("sua-tay", "A. Sửa tay hoặc khác hình bản Lucide cùng tên (đổi sang icon Lucide 1.89 cùng nghĩa)"),
     ("cu", "B. Lucide bản cũ (0.200–0.460) — nâng lên 1.89"),
     ("khong-ten", "C. Không có tên tương ứng — KHANH CHỌN (đề xuất đầu tiên là mặc định, cột «Phương án khác» là lựa chọn)"),
     ("viet-thang", "D. Nét vẽ viết thẳng trong mã (gom theo hình)"),
     ("giu", "E. Giữ nguyên (logo thương hiệu / logo TrueNest), không đổi")]
out = ["# Bảng đổi icon sang Lucide 1.89.0 (ICONSWAP bước 1, 11/12/2026)", "",
       "Số đo trên origin/main 1f1009b0. Chưa sửa mã sản phẩm. Tờ ảnh trước/sau cùng thư mục (`to-01..06.png`, số `#` khớp bảng); ảnh màn thật 390px: `*-truoc.png` / `*-sau.png`.", ""]
cnt = {g: [r for r in rows if r["group"] == g] for g, _ in G}
uniq_choose = sorted({(r["key"].split(" (")[0].replace("i-a-", "")) for r in cnt["khong-ten"]})
out.append("Tổng: " + ", ".join(f"{len(cnt[g])} dòng nhóm {g}" for g, _ in G) + f". Khoá cần Khanh chọn (gộp trùng giữa ui2.js và share.py): {len(uniq_choose)} — " + ", ".join(uniq_choose) + ".")
out.append("")
for g, title in G:
    out += [f"## {title}", "", "| # | tệp:dòng | khoá | hiện là gì | đề xuất Lucide 1.89 | phương án khác |", "|---|---|---|---|---|---|"]
    for r in cnt[g]:
        out.append(f'| {r["n"]} | {r["where"]} | {r["key"]} | {r["what"]} | {("`" + r["prop"] + "`") if r["prop"] else "—"} | {", ".join("`" + a + "`" for a in r["alts"])} |')
    out.append("")
out += ["Ghi chú: `whatsapp/zalo/telegram` trong bảng P là biểu tượng bong bóng tự vẽ (không phải logo Simple Icons) nhưng vẫn để nhóm E theo luật «không đổi logo»; logo Simple Icons trong share.py (`i-wa`, `i-zalo`, `i-tg`) cũng nhóm E.",
        "Nhóm D: vài nhóm có nhiều icon trong một khối (ví dụ mũi tên tăng/giảm ở pages-listings, bảng trạng thái lịch xem ở pages-viewings) — chỉ đề xuất một đại diện, cần đọc mã khi sửa.", ""]
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(out))
print(out[4][:600])
