# BRIDGELANE — sửa lỗi 2 (27/11, nhánh claude/bridgeload-552ba5)
**Cập nhật cuối ngày:** (b), (c), AI, khoá parser đã gộp main (c1825950). (a) chốt trần 3 làn (đo 2/3/4/8/16). Cổng tron 100 ≤ 15 s không đạt được bằng làn: trần lý thuyết ~77 s gửi cho 31 s tới, chi tiết và cổng mới ở `scale-research.md`. motkenh 10/50/100 trần 3: 6,2·6,1 / 6,4·6,6 / 7,4·7,6 s (trước 5,9·6,1 / 6,8·6,6 / 7,3·7,7). Bản sửa AI: vòng lặp đứng 4,0–5,4 → 0,6–0,95 s, lag max 1,5–1,8 → 0,42–0,71 s, _model_answer hết khỏi chuỗi đứng. Phần dưới là bản đo giữa ngày (16 làn, trước (b)/(c)).
Đã làm: mỗi môi giới một làn outbox cầu, các dòng của một người chạy nối tiếp và cũ trước; tối đa 16 làn cùng lúc, đổi bằng `BRIDGE_OUTBOX_PARALLEL`. Job 0,25 s chỉ mở làn rồi trả về ngay. Hàng chung 2 s không còn lấy dòng cầu: trước đây nó lấy được, nên có thể chen bài sau lên trước. Test chấp nhận do Opus viết: 9 test, gồm song song, thứ tự, dòng lỗi, dòng treo, hàng chung và trần làn; 4 đột biến đều làm đỏ đúng test.
**Kết quả đo — KHÔNG ĐẠT cổng tron 100, và đầu-cuối tệ hơn:**
| | trước (a95366f0) | sau (làn) |
|---|---|---|
| tron 100: chờ outbox p50 / p95 | 23,7 / 31–34 s | 4,2 / 19,3–20,3 s |
| tron 100: một dòng cầu chạy | ~0,28 s (> 1 s: 11–16 dòng) | 12–16 s (> 1 s: 113–129 dòng) |
| tron 100: T_done p95 · mất bước · ăn nhầm | 37–40 s · 84–86 · 3–4 | 50 s · 84–97 · 23–38 |
| tron 100: chờ hàng Telegram (album TG) p95 | 1,3–1,6 s | 12–15 s |
| motkenh 10/50/100: chờ outbox p95 | 0,5–0,8 / 0,7–0,9 / 1,0–1,25 s | 0,5–0,6 / 0,5–0,6 / 0,65 s |
| motkenh 10/50/100: T_done p95 | 5,9–6,1 / 6,6–6,8 / 7,3–7,7 s | 5,9–6,1 / 6,5–6,6 / 7,1–7,25 s |
Ở mọi lượt: locked 0, sai thứ tự 0. CPU 10 s trước mỗi lượt 12–27%.
**Vì sao:** nút cổ chai thật nằm SAU outbox, ở bộ giới hạn 30 lời gọi/giây của bot (`tgkit/tg_rate_limit.py`, giới hạn thật của Telegram). Đo ở tron 100: lời gọi chờ trong bộ giới hạn p95 5,4 s, lâu nhất 12,9 s; sendMessage p95 6,0 s. Cả lượt có 2.242 lời gọi dồn vào khoảng 30 s, tức nhu cầu khoảng 70 lời gọi/giây, trong khi trần là 30. Outbox nối tiếp cũ vô tình làm van điều tiết. Mở làn song song thì bài cầu đăng lại (mỗi bài 2 lời gọi) tràn vào bộ giới hạn và chen trước thẻ/câu hỏi mà môi giới đang chờ. Ăn nhầm tăng vì 3 thẻ của một người mở cùng lúc nhiều hơn, khiến lỗi 1 (CHANNELQ) lộ ra nhiều hơn; đây không phải lỗi mới của làn.
**Cổng "chờ outbox p95 ≤ 2 s" đo sai chỗ.** Bỏ trần làn thì đạt ngay, vì việc lấy dòng ra gần như tức thì, nhưng thời gian đầu-cuối không khá lên: dòng chỉ chuyển sang chờ ở bộ giới hạn. Cổng nên đo T_done hoặc chờ bộ giới hạn. Ba hướng chờ quyết:
(a) Giữ làn, trần thấp (2–4): nhanh hơn ở motkenh, không làm ngộp tron. Cần đo lại.
(b) Bớt lời gọi cho mỗi bài cầu: gộp dòng "📥 Tin chuyển từ…" vào chú thích album, bớt 1/2 lời gọi đăng lại. Đổi giao diện tin, cần Khanh duyệt.
(c) Ưu tiên trong bộ giới hạn: trả lời môi giới đi trước bài đăng lại.
**Đường AI đứng vòng lặp — đã xác minh là gọi đồng bộ trên luồng vòng lặp:** bot.on_text:1042 → feat_intake.handle_summary_card_supplement:494 → db.understand_reply → listing_supplements.apply_listing_supplement:136 → listing_ai.read_listing → _model_answer → gọi model, 1,15–1,45 s mỗi lượt. feat_intake.py:5280 cũng gọi theo cùng mẫu. ĐÃ SỬA (ea7d6cc1, điều phối cho phép đúng 2 dòng): số trước/sau ở đầu tệp.
**Traceback "intake album flush failed" (15–27 lần/lượt tron 100 sau làn; 2–3 lần trước làn, khi đó chưa đọc được traceback):**
1. `KeyError: 'confirming'` ở feat_intake.py:3190 (`_process_buffer`). Sau các lệnh await gửi "em hiện tin này tiếp", mục `confirming` đã bị việc khác của cùng người xoá, nên album bị bỏ. Tệp cấm nên chưa sửa; cách sửa: đọc `.get("confirming")` và bỏ qua nếu không còn.
2. `RuntimeError: dictionary changed size during iteration` ở intake/parser.py:2030: bộ nhớ đệm của parse_listing bị luồng phụ và vòng lặp cùng sửa. ĐÃ SỬA: thêm khoá quanh phần dọn và ghi. Chưa có test riêng cho cuộc đua giữa các luồng.
Tầng test nhanh: xem dòng commit. Công cụ thêm: chờ bộ giới hạn, chuỗi gọi lúc đứng, traceback, chờ outbox từ DB.
