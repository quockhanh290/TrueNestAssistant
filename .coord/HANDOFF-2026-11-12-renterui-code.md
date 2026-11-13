# Bàn giao RENTERUI-CODE (luồng khách thuê) — 12/11/2026 tối

Main = c5002f5 (SEC7 của phiên bảo mật, đã gồm mọi lượt khách thuê dưới đây). Bot + mini app đang chạy bản này.

## Trạng thái: CODE ĐÃ BIẾT = XONG. Chưa thử Telegram thật.
Lên main 12/11: RUIFIX16 495656c, E2ERID 2ca94cc, HOLDAI 4c135a8, OFFERNEW 46b98ed, TRANSFIX c942794,
OFFERNEW2 a17c07f, OFFERDEDUP 3c8538c, TRANSFIX2 8539289, TRANSFIX2b 8458cca, RUIFIX17 53be193.
Nhật ký + số đo từng lượt: cuối `.coord/renter-backlog-2026-11-11.md` (mục "DÁN LẠI NHÃN" thay nhãn cũ ở mục 1–4 —
backlog cũ ghi sai 2 lần; nhãn mới đọc theo hành vi code).

## Còn mở (không chặn)
1. Đo tốc độ gửi 5 căn CÓ khoá AI lúc máy RẢNH HẲN (không pytest nào chạy). Mốc < 1 s. Lần 3 có AI: 1/12 lượt 1,08 s khi
   máy chạy pytest -n 8; đo không AI: p95 0,255 s. Script C:\tmp\s4re_3\measure.py (+score.py); khoá: script tự đọc
   anthropic_key.txt + anthropic_workspace.txt trong tiến trình như start-all.ps1, KHÔNG in/ghi khoá; bản sao DB trong C:\tmp.
   Báo cáo: .coord/slang/d21c-remeasure3-2026-11-12.md, d21c-sendtime-idle-2026-11-12.md. ~0,03 USD.
2. Văn phong bản dịch ko/zh/ru chưa ai chấm bằng mắt (máy chỉ kiểm giá/số/chữ Việt/SĐT: đều 0 lỗi).
3. Bản sao thứ 4 luật số nhiều ru: renter_text.py:1173-1182 offer_block_meta. Gộp vào ru_plural.ru_form cần nới guard
   append-only renterui2/3/4 + ruifix16 test_8 (giới hạn theo dải commit như đã làm với RF15). Câu chữ đúng, chỉ trùng code.
4. B3 xoá hẳn ghi chú: Khanh 11/11 "chưa làm". B9 đếm khoá en đã soát; M4 chụp 390px so mẫu s11.
5. Việc Khanh: thử Telegram thật (sáng/tối, bàn phím, nút đáy, initData 24h — danh sách K1–K5 trong backlog mục 5),
   tên miền cố định /s/, sao lưu DB ngoài máy. e2e vòng 2–3 hoãn tới sau thử máy thật (quyết 11/11).
   Lỗi từ đợt thử máy thật → ghi backlog → gom lượt sửa (Opus vòng 0, Sonnet code, cổng điều phối + đột biến).

## Đỏ đã biết (không chặn)
- pronoun test_pron_gate_r1 (phiên bảo mật); reqedit test_the_web_route_can_refuse (chỉ -n 8);
  multi test_deleted_after_tick (chập chờn); intake2/trialfix/fwdfix lỗi nạp trong cây phụ (thiếu .coord/fwdfix/sim/corpus.json, chưa track).
- Bộ lớn -n 8 có ~20 đỏ do tải máy, chạy riêng xanh (RUIFIX17 đã kiểm trên main lẫn nhánh).
- renterui5 d2: ĐÃ HẾT ĐỎ (RUIFIX17).

## Cây phụ dọn được (đều đã ff vào main)
TrueNestRF16, E2ER, ONEW, TRF, HAI, ON2, ODD, RF17, TF2. Trước khi xoá: kiểm không ai chạy trong cây; tệp chưa track phải
sao lưu (tar đường tương đối/--force-local, đếm tệp) rồi mới `git worktree remove`.

## Phiên khác
- truenestassistant-16 (môi giới), truenestassistant-fd (bảo mật: SEC7 đã lên c5002f5; SEC8 đang cổng — line_ai.py,
  db/rawdesc.py, feat_write.py, webapp/api.py+server.py+api2.js+pages-forms.js; sẽ báo trước khi merge).
- Bài canh SĐT tests/acceptance/transfix2 kiểm 2 lớp lọc (translations.py:43/64/68 → descsrc.clean_public_text; translate.py:375):
  nếu SEC8 đổi lọc thì bài này báo.

## Luật làm việc giữ nguyên
Điều phối không code, không chạy bộ dài; Sonnet code + một lệnh pytest -n 8 nền; Opus vòng 0 / truy nguyên; TEMP/TMP/BOT_DB_PATH
thư mục C:\tmp mới; không import app ngoài pytest; không đụng TrueNestProd; commit liệt kê tệp; SĐT thật không vào git (che +
gộp commit); start-all sau mỗi lần lên main; báo 2 phiên khác; tiếng Việt; quyết định bằng popup.

## Mức token
ĐỐT PHÍ tuần này. Ưu tiên cổng điều phối + đột biến; Opus chỉ khi viết test chấp nhận / truy nguyên.
