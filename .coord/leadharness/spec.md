# LEADHARNESS — bộ đo lọc "bài này là người đang tìm thuê" (đặc tả, 16/11/2026)

Khanh duyệt 16/11. Chỉ đo, không đổi code RID hay Radar, không deploy, không đụng dịch vụ trên VPS.
Câu hỏi: luật RID và luật Radar đúng tới đâu trên cùng bộ nhãn tay của Khanh?

## 1. Đầu vào (chỉ đọc)
- Nhãn: `D:\RentInDanang\_scratch\pulse_eval\labeled_r1r2.json` — 195 bài, `label` seeker 94 / not 101, có `text`, `stratum`, `round`.
- Luật RID: `D:\RentInDanang\DanangRental-v2-pullops\rental-leads\demand_pulse_intent.py` — gọi `classify_post` (:1210);
  lead = intent QUESTION + topic HOUSING (đúng như `pulse_daily.py:369` is_lead_rule). Import từ đúng thư mục đó, không chép lại.
- Luật Radar: chép CHỈ ĐỌC từ VPS về thư mục tạm (scp, không sửa gì trên VPS):
  `/root/workspace/fb-scan-chromium/sweep/classifier_ml.py` + `sweep/legacy/demand_pulse_intent.py` + module nó import.
  ssh: `ssh.exe -i $HOME\.ssh\id_ed25519_vps -o BatchMode=yes root@103.82.26.218`. Không chép tệp .env/bí mật.
  Gọi `classify_ml` (~:520): in riêng lớp A, lớp B, veto quảng cáo dịch vụ, và kết quả cuối.
- Thiếu tên tác giả (nhãn không có) thì truyền rỗng và ghi rõ trong báo cáo.

### Bổ sung 16/11 (điều phối đo)
- Mã Radar đã chép sẵn về `.coord/leadharness/radar_src/` (classifier_ml.py md5 2b592016…, legacy/demand_pulse_intent.py md5 f0593780…).
  Không cần SSH; dùng thư mục này.
- RID có 4 bản demand_pulse_intent khác nhau: `D:\RentInDanang\rental-leads\` (f0593780…, 1530 dòng — GIỐNG HỆT bản Radar),
  `DanangRental\rental-leads\` (8d59f743…, 1530), `DanangRental-v2\rental-leads\` (8b68b63a…, 1527), `DanangRental-v2-pullops\rental-leads\` (85e6ddb7…, 1527).
  Chạy luật RID với CẢ 4 bản, in bảng theo md5, và ghi bản nào tái tạo được số PULSE_PLAN (SC2).

## 2. Đầu ra `.coord/leadharness/report.md` + `results.jsonl`
- Mỗi luật: TP, FP, FN, TN; độ đúng = TP/(TP+FP); bắt được = TP/(TP+FN); tách theo `stratum` và `round`.
- Danh sách từng bài sai (id, 200 ký tự đầu, nhãn, luật nói gì) để Khanh xem.
- Đầu báo cáo: sha256 tệp nhãn, sha256 từng tệp luật, md5 hai bản demand_pulse_intent (RID vs Radar) — giống hay khác.
- Phần AI: KHÔNG gọi AI. Chỉ in ước lượng chi phí nếu chạy prompt RID (pulse_ai.py) và Radar (llm_analyzer.py) trên 195 bài
  (số token ước theo độ dài chữ, ghi rõ là ước lượng). Chạy AI cần Khanh duyệt riêng.

## 3. Tự kiểm (in [PASS]/[FAIL] trước kết quả; FAIL thoát mã 1)
- SC1 đúng 195 bài, 94/101.
- SC2 tái tạo số đã công bố của luật RID trên bộ 150 bài vòng 1 (`round == 1`): PULSE_PLAN.md:20-31 ghi luật 34/35 ở nhóm luật-nói-tìm,
  0/25 ở nhóm không-ai-nói-tìm; lệch → in rõ và FAIL (nghĩa là harness gọi sai đường hoặc code đã đổi).
- SC3 lớp A của Radar cho kết quả giống hệt luật RID trên cả 195 bài nếu hai tệp cùng md5; khác md5 thì in số bài khác kết quả.
- SC4 không ghi tệp nào ngoài `.coord/leadharness/` và thư mục tạm; không lệnh ghi nào lên VPS.

## 4. Ràng buộc
- Tệp mới duy nhất: `.coord/leadharness/harness.py`, `report.md`, `results.jsonl`. Một lệnh, < 2 phút.
- Không cổng đạt/trượt trong đợt này: chỉ đo để Khanh quyết; độ đúng và bắt được in ngang nhau.
