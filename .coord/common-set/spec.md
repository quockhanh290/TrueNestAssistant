# COMMON-SET: ba môi giới cùng bộ ảnh phải ra một căn (23/11/2026)

Nguồn: Khanh qua điều phối 23/11 ("Vì sao ko gộp luôn?" → SỬA LUÔN, không mở lượt đo riêng).
Test chấp nhận: `tests/acceptance/kho_public/test_common_brokers.py` (8 đỏ / 4 xanh trước lượt này).

## Lỗi
`same_home.COMMON_BROKERS = 3`: ảnh gần ảnh của ≥3 môi giới bị coi là ảnh chung (ảnh toà nhà), không tính làm bằng
chứng ở nhánh khác môi giới. Khi 3 môi giới đăng cùng một căn, MỌI ảnh thành ảnh chung → `counted()` rỗng → khác căn.
Probe 23/11: A+B cùng ảnh = 1 thẻ; thêm C cùng ảnh = 3 thẻ.

## Luật mới (chỉ nhánh cross_broker, `db/same_home._judge_cross_broker`)
Giữ nguyên nhánh cũ (ảnh không chung: ≥2 ảnh → chắc; 1 ảnh + quận/PN/diện tích → chắc). Khi nhánh cũ KHÔNG ra
`SURE`, xét thêm "trùng gần cả bộ ảnh":
- Đếm trên TOÀN BỘ ảnh của hai tin (kể cả ảnh chung; bỏ ảnh phẳng một màu `flat_hash`): `shared` = min hai chiều số
  ảnh có ảnh gần (≤ HAMMING_MAX) bên kia, như nhánh cũ.
- Gộp khi `shared >= 3` VÀ `3 * shared >= 2 * min(số ảnh a, số ảnh b)` (≥ 2/3 bộ nhỏ hơn).
- Phủ quyết: quận cả hai có và khác nhau; hoặc diện tích cả hai > 0 và lệch > 10% bộ nhỏ (cùng công thức nhánh
  1 ảnh). Số PN khác đã bị chặn từ đầu hàm.
- Kết quả `Verdict(SURE, shared, ("photo-set:%d" % shared, ...))`.

Lý do ngưỡng (cơ chế, đặt trước khi đo): ảnh toà nhà Khanh mô tả là 1–2 tấm lẫn trong bộ → sàn 3 tấm loại hết;
một bộ 8 ảnh có 3 ảnh tiện ích chung (hồ bơi, gym, sảnh) chỉ 3/8 < 2/3 → vẫn khác căn; tin đăng lại cùng căn thường
giữ gần đủ bộ (4/4, 4/5, 3/3). Không chỉnh ngưỡng theo bộ 140 cặp (bộ giữ riêng); chỉ đo một lần trước/sau.

## Không đổi
Nhánh cùng môi giới (`_judge_kho_same_broker`, `same_broker_counted`, COMMON_HOMES), hằng số COMMON_BROKERS,
cách sinh cặp ứng viên trong `same_unit_groups`/`analyse`, nhãn tay của admin (vẫn thắng).

## Cổng
- `test_common_brokers.py` 12/12; `tests/acceptance/kho_public` + `tests/acceptance/kho` + `tests/acceptance/dupupdate2`
  không thêm đỏ so với gốc; tầng nhanh xanh.
- Bộ 140 cặp `D:\TrueNest\handoff-2026-11-17\kho-labels-140-17-11.jsonl` (+37 cặp kho_x 22/11, 15 nhãn dính lỗi dấu
  FB tính "không chắc"): khác căn bị gộp sai = 0; số cặp cùng căn được gộp tăng. Báo trước/sau.
- Tác động phụ: bot chống trùng khác môi giới (XBROKER) dùng cùng hàm → cũng gộp theo luật này; ghi trong báo cáo.
