# Cổng INTAKE2 vòng 6, 2/11/2026 (Opus)

Cây `D:\TrueNest\TrueNestNAME` = main a76d672 + phần sửa INTAKE2 chưa commit. Không sửa code sản phẩm, không commit, không ghi DB thật (DB tạm của khung test_flows). Chạy với `PYTHONIOENCODING=utf-8 PYTHONUTF8=1 LISTING_AI=0`. Đột biến làm trong tiến trình (sửa mã nguồn hàm trong bộ nhớ lúc chạy, plugin `C:\tmp\gate6\gate6_mut.py`), không ghi đĩa.

## Kết luận: KHÔNG ĐẠT

Ba lỗi vòng 5 đã sửa ở đường chính. Nhưng bấm thật từng nút ở bốn cửa lộ ra ba lỗi chặn, cả ba nằm trong phạm vi L1 mà đề vòng 6 ghi rõ ("Xem tin cũ rồi Quay lại phải chạy được", "cả ba cửa").

## Ba lỗi vòng 5

| Lỗi | Trạng thái | Bằng chứng |
|---|---|---|
| L1 album (forward + gửi tay): Vẫn tạo / Gộp / 60 giây | **đã xác minh** sửa | ảnh mới n1, n2 thành 1 căn; Gộp có `duplicate_of` = tin gốc, tin gốc giữ nguyên trạng thái và ảnh; 60 giây tự tạo và báo. Đột biến `nohold`, `nomaterialize`, `nolink`, `notimer` làm đỏ đúng ô |
| L1 tin cũ là nháp: Xem tin cũ tìm thấy | **đã xác minh** | `test_old_item_is_a_draft_view_finds_it` xanh, đỏ với `nohold`/`nomaterialize` |
| L2 căn đã xoá không còn "đã nhận" | **đã xác minh** | 2 cửa album xanh; đột biến `deletedcounts` đỏ cả 2 + test vòng 5 |
| L3 ảnh trễ không vào căn đang chờ | **đã xác minh** cho từ chối tin bán, cầu thuê, đã nhận, trần giờ | mỗi đột biến `l3_refuse/renter/repeat/limit` đỏ đúng ô của nó |
| L3 nhánh hỏi trùng | **thiếu bằng chứng** | ô xanh nhưng đột biến `l3_dup` (bỏ dấu ở nhánh hỏi trùng) KHÔNG làm đỏ: ô này không chứng minh dấu đó có tác dụng |

5 test vòng 5 trong `tests/test_flows.py::TestForwardHandling` xanh ở nền.

## Lỗi chặn (3)

**B1. Nút "Xem tin cũ" văng lỗi ở cả bốn cửa khi tin cũ là căn.** `feat_intake.py:2025-2027` ghép `[[nút quay lại]] + rows` với `rows = kb.inline_keyboard`; python-telegram-bot 21.6 trả tuple nên `TypeError: can only concatenate list (not "tuple") to list`. Môi giới bấm thì không có gì xảy ra; không mất tin (bấm "Vẫn tạo" trên tin cũ vẫn chạy). Lỗi có sẵn trên main, cùng mẫu ở `imgdup:view` (dòng 2260). Trước đây chỉ gặp sau 10 phút; nay nằm trên đường chính của luật 3.
Tái hiện: forward album có chú thích, lưu; forward lại cùng chữ với ảnh khác; bấm `dup:view`.

**B2. Màn hỏi trùng văng lỗi khi bản cũ còn trong giỏ đang mở.** `route_intake` (`db/paste_drafts.py:384-397`) dựng bản trùng từ `existing_units` của giỏ, không có `id` hay `created_at`; `_ask_duplicate_confirm` (`feat_intake.py:1898`) tính `time.time() - None` → `TypeError`. Cửa gõ chữ: lỗi bung khỏi `on_text`, môi giới không nhận được gì. Cửa album: "Album này xử lý bị lỗi, bạn gửi lại giúp em nhé". Bài vẫn nằm trong nháp `duplicate_hold`, không mất hẳn.
Tái hiện: gõ bài; gửi 1 ảnh; trong cửa sổ gom, gõ lại đúng bài đó. Hoặc: gõ bài, rồi gửi album có chú thích giống hệt.

**B3. Cửa chữ (forward chữ, gõ tay): bấm "Vẫn tạo" hoặc "Gộp" thì bot nói "Tin này không còn nữa."** ngay sau câu "Em đã giữ bài… gửi ít nhất 1 ảnh". Bài chữ không ảnh được `_process_buffer` giữ thành nháp chờ ảnh nên trả về None, `dup_action_cb` (`feat_intake.py:2051-2056`) coi None là mất. Dữ liệu còn: gửi 1 ảnh sau đó thì thành căn (đo). Nhưng hai câu mâu thuẫn nhau, và "Gộp" không ghi liên kết nào. Đường thật hay gặp: forward chữ rồi forward album không chú thích. Lần hai thì hỏi trùng ngay khi chữ tới, album tới sau bị hỏi tiếp "ghép ảnh vào bài nào", bấm "Vẫn tạo" ra "không còn nữa" (đo). Lần đó ảnh nằm ở chỗ giữ ảnh chờ chọn, chưa vào căn nào.

## Không chặn, ghi lại
- Ảnh tới trễ của album đang bị hỏi trùng bị bỏ im lặng: album n1, n2, ảnh n3 tới sau cửa sổ gom; bấm Vẫn tạo thì căn chỉ có n1, n2 (đo, ô `test_late_photo_of_a_held_album_joins_the_held_post` đỏ). Do dấu bỏ qua mà vòng 5 đề nghị; tần suất thật **chưa ai kiểm**.
- Hai câu hỏi trùng liên tiếp: nút ở câu hỏi đầu tác động lên câu sau (`dup_check` chỉ có một chỗ); bài đầu nằm lại ở nháp `duplicate_hold`, không mất (đo).
- Một cảnh báo trần giờ mỗi album: **đã xác minh** đúng 1 cảnh báo, 1 vi phạm ở 5 trạng thái. Nhưng gỡ cả `seen` trong `listing_rate_limit_attempt`, cả `already_recorded` trong `_allow_new_listing`, và dấu album ở nhánh trần giờ thì vẫn ra 1: đường hiện tại xử lý album một lần nên ô này không đỏ được. Độ nhạy của ô: **thiếu bằng chứng**. Ca r5 m3 (3 cảnh báo) không tái hiện được trên code này.

## Tệp test mới `tests/acceptance/intake2/test_intake_matrix_taps.py`
18 hàm test, bấm thật các nút `dup:*` ở 4 cửa (forward album, gửi album tay, forward chữ, gõ chữ), cộng ô căn đã xoá, ảnh trễ sau album bị từ chối (5 nhánh), đếm cảnh báo (5 trạng thái). Bộ đếm giờ 60 giây được ghi lại qua `loop.call_later` rồi cho chạy.
Ở nền: **11 ô đỏ, 17 test xanh + 10 ô con xanh** (kèm 1 test test_flows). 11 ô đỏ là đúng 4 nhóm lỗi: B1 (4 cửa), B2 (2), B3 (4: Vẫn tạo/Gộp × 2 cửa chữ), ảnh trễ của album hỏi trùng (1).
Đột biến (bảng ô đỏ thêm so với nền): nohold +12, notimer +4, nomaterialize +9, nolink +3, deletedcounts +3, l3_refuse +2, l3_renter +1, l3_repeat +1, l3_limit +1; l3_dup, warnmany, warnall: 0.

## Nhãn
- Đã xác minh: L1 album 4 hành động, L1 tin cũ là nháp, L2, L3 bốn nhánh, B1, B2, B3 (đo bằng test), số cảnh báo = 1.
- Thiếu bằng chứng: tác dụng dấu L3 ở nhánh hỏi trùng; độ nhạy ô cảnh báo; ảnh tới giữa lúc album đang xử lý (`initial_count`) có vào bản giữ hay không (chưa dựng được ô).
- Chưa ai kiểm: Telegram thật (`file_id` đổi khi forward lại), sim và bảng sau tệp mới (điều phối đã chạy trước đó), toàn bộ test.

## Việc giao Codex (đề xuất)
1. B1: `rows = [list(r) for r in kb.inline_keyboard]`, sửa cả `imgdup:view`.
2. B2: khi bản trùng là giỏ đang mở (không id), ghép vào giỏ hoặc coi như lặp, không gọi màn hỏi trùng; hoặc `_ask_duplicate_confirm` chịu được `created_at`/`id` rỗng.
3. B3: phân biệt "đã giữ chờ ảnh" với "không còn": trả lời đúng một câu, giữ ý Gộp để gắn `duplicate_of` khi nháp thành căn.
Cổng kiểm: `test_intake_matrix_taps.py` xanh hết trừ ô ảnh trễ của album hỏi trùng nếu chủ dự án chấp nhận bỏ ảnh đó.

Tệp tạm: probe trong cây đã xoá; plugin và kết quả đột biến ở `C:\tmp\gate6\` (muts.txt, muts2.txt, muts3.txt).
