# DUPHARNESS — bộ đo luật trùng CÙNG MÔI GIỚI (đặc tả, 16/11/2026)

Quyết định Khanh 16/11: đo luật cùng môi giới trước; đáp án = phần Khanh đã chấm bên RentInDanang;
cổng đặt trước: ≥97% đúng trên cặp luật gọi là trùng, 0 nhóm nối sai. Chỉ đo, KHÔNG đổi luật production.
Câu hỏi cần trả lời: mang thẳng luật Danang (Rule B/C1) sang TrueNest có tốt hơn luật hiện tại (DUPFIX L1–L3) không?

## 1. Đầu vào (chỉ đọc, mở sqlite mode=ro)
- Bộ A (Khanh chấm 13/10): `D:\RentInDanang\DanangRental\rental-leads\nhatot_pipeline\data\processed\nhatot_pair_labels.jsonl`.
  Lấy cặp `feat_same_seller == 1.0`, bỏ `verdict == skip` → 115 duplicate + 45 different = 160 cặp.
  In thêm riêng 42 cặp khác môi giới (27/15) làm số phụ, không tính cổng.
- Dữ liệu tin của bộ A: `D:\RentInDanang\DanangRental\sale-leads\hidden_files\nhatot-evidence.db`
  (normalized_observations, media_fingerprints; 313/313 id nối được — đã đo 16/11).
- Bộ B (DUPFIX): `fixture_rid302.json` + 77 cặp chấm tay dùng trong `tests/test_dupfix_gate.py` (đọc nguyên cách test đó dựng).

## 2. Hai luật được đo
- T (TrueNest, code thật): dựng DB tạm theo schema thật (`db/core.py`), nạp tin vào `tg_listings` (một broker_id cho
  mỗi người bán), gọi `_DupContext(...).judge_pair` / `find_duplicate_listing` (`db/listings.py:1276-1430`). Không chép lại luật.
  Nhà Tốt chỉ có dHash: ghi rõ vế pHash bỏ trống trong báo cáo.
- D (Danang Rule B + C1), chép thành hàm thuần trong tệp harness, trích nguồn từng dòng:
  `D:\RentInDanang\DanangRental-v2-pullops\rental-leads\v2_dedup_worker.py:161-166, 173-244, 251-384`
  (giá ±15%, PN biết cả hai bên và bằng nhau, đường biết cả hai bên và `street_similar`, diện tích lệch ≤30% khi cả hai có;
  C1 chỉ nhóm đúng 2 tin). Khoá SĐT: mọi cặp cùng môi giới coi là cùng SĐT.
- Tuỳ chọn ghép (in thêm, không bắt buộc): T rồi D (ảnh trước, sau đó Rule B).
- Biến thể của T (Khanh duyệt 16/11, mỗi biến thể là bộ lọc đặt SAU kết quả của T, không sửa code production):
  - T+A: bỏ câu hỏi khi cả hai bên có diện tích và lệch >30% (lấy từ Rule B Danang, v2_dedup_worker.py:229-234).
  - T+G: bỏ câu hỏi luật TRƯỜNG khi cùng môi giới + cùng đường + giá ±15% có >2 tin (chốt nhóm C1, v2_dedup_worker.py:362-369).
  - T+A+G: cả hai.
  - T+V (DINOv2): thêm cặp khi T nói "không" nhưng độ giống DINOv2 ViT-S/14 ≥ ngưỡng; dùng embedding đã cache bên Danang nếu có
    (`D:\RentInDanang\DanangRental\rental-leads\nhatot_pipeline`, tìm bảng/cache embedding; không có thì in "không đo được V" và bỏ qua, KHÔNG tải mô hình).
    In đường cong ngưỡng (5 mức) để thấy đổi được bao nhiêu "bắt được" với bao nhiêu "đúng".
  - Mức "chắc chắn" (cho nút một chạm): trong các cặp T gọi trùng, tách nhóm ≥2 ảnh chung + cùng PN + giá ±10%; in độ đúng riêng nhóm này.
- Kiểm hỏi lại (việc 2): dựng 5 cặp trùng-theo-T trên DB tạm, ghi lựa chọn "căn khác" theo đúng đường code bot/web
  (`listings/write_core.py` + `listing_duplicate_holds`, đọc cách test `tests/acceptance/dupfix/test_dupfix_callers.py` dựng), rồi gọi lại
  `find_duplicate_listing` cho cùng tin: in số cặp bị hỏi lại. Chỉ đo, không sửa.

## 3. Đầu ra `.coord/dupharness/report.md` + `results.jsonl`
- Mỗi luật × mỗi bộ: TP, FP, FN, TN; độ đúng = TP/(TP+FP); bắt được = TP/(TP+FN); tách theo lý do khớp (photo/text/fields).
- Nhóm bắc cầu: union-find trên cặp luật gọi trùng trong toàn bộ tin của bộ A; đếm nhóm chứa ≥1 cặp nhãn "different".
- Danh sách từng cặp FP/FN (id, lý do, giá, PN, đường) để Khanh xem.
- Đầu báo cáo: đường dẫn + sha256 tệp nhãn, số dòng, commit TrueNest, phiên bản Python.

## 4. Tự kiểm bắt buộc (in [PASS]/[FAIL] trước kết quả; FAIL thì thoát mã 1)
- SC1 bộ A đúng 160 cặp (115/45); bộ B đúng 77 cặp như test DUPFIX.
- SC2 luật T chạy trên bộ B tái tạo đúng số cổng hiện tại của `test_dupfix_gate.py` (G1, G1b, G2, G3) — không khớp = harness đi lệch đường production.
- SC3 không cặp nào bị bỏ vì thiếu dữ liệu mà không đếm (in số cặp thiếu ảnh / thiếu đường / thiếu PN).
- SC4 harness không mở DB thật nào ở chế độ ghi (kiểm `broker_bot.db` mtime trước/sau không đổi).

## 5. Cổng (đặt trước, không nới)
Áp cho T và từng biến thể. Một luật "đạt" khi trên bộ A: độ đúng ≥97% VÀ 0 nhóm nối sai. Bắt được chỉ báo, không làm cổng
(cặp do DINOv2 chọn ra để chấm → lệch mẫu). Bộ B dùng để đối chiếu chéo, không đổi cổng.

## 6. Ràng buộc
- Tệp mới duy nhất: `.coord/dupharness/harness.py`, `report.md`, `results.jsonl`. Không sửa code ngoài `.coord/dupharness/`.
- Không ghi vào DB nào ngoài DB tạm trong thư mục tạm; dọn khi xong. Chạy được bằng một lệnh, < 2 phút.
- Không chạy ngoài pytest khi import package `db` có nguy cơ đụng DB thật: dựng DB tạm qua đường `path=` tường minh
  (bài học 7/11: import app trước test từng xoá broker_bot.db).
