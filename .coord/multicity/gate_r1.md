# MULTICITY1 — cổng chốt vòng 1 (Opus, 2/11)

Cây: D:\TrueNest\TrueNestCity = c65946c + diff chưa commit (11 tệp sản phẩm sửa, cities.py mới, 1 test cũ).
DB thử: C:\tmp\mc_gate\ (frozen.db, old.db, real.db = bản sao chỉ-đọc của broker_bot.db, big.db). Không ghi DB thật.

## Kết luận: ĐẠT có một điều kiện nhỏ (không chặn)

## 1. Di trú schema (chạy db/migrate.main — đúng đường production)
- Đã xác minh, 3 DB (frozen 14 căn/1 khách/3 môi giới; bản sao DB thật cùng số; old_schema rỗng):
  chạy 2 lần không lỗi; sqlite_master lần 1 = lần 2; dữ liệu lần 1 = lần 2.
- Đã xác minh: số dòng mọi bảng giữ nguyên, 0 ô cũ đổi giá trị, không mất cột nào.
- Đã xác minh: cột mới đúng mặc định — tg_listings.city='danang' 14/14, city_source='migrated' 14/14,
  clients.city='danang', brokers.default_city='danang' 3/3, renter_requests.city có (0 dòng).
  Cả 5 cột NOT NULL DEFAULT; thử ghi NULL vào clients.city → bị chặn. integrity_check ok, 0 vi phạm khoá ngoại.
- Thời gian: di trú cả bộ 190–280 ms lần đầu, ~110 ms lần sau (phần lớn là các bước có sẵn + sao lưu).
  Riêng _migrate_city trên ~100k căn: xem mục "Thời gian lớn" cuối tệp.
- Thiếu bằng chứng ở quy mô thật: DB thật chỉ có 14 căn / 1 khách (dữ liệu thử), nên "không đổi dòng" mới đo trên tập nhỏ.

## 2. Diff ngoài phạm vi đặc tả
- Đã xác minh: 12 tệp đổi đều nằm trong danh sách được phép (mục "Files you may change"); không đụng data/, INTAKE2, bot khách, webapp/.
- buildings / client_request / normalize / map_geo / validate / listing_ai: chỉ đổi đường dẫn sang cities.catalog_path, cùng tệp (cities dùng Path(__file__).resolve(), tương đương abspath cũ). listing_ai cũ dùng dirname(__file__) không abspath — kết quả cùng tệp.
- locations.py: tham số city mặc định danang, đọc danh sách quận từ catalogue = OLD_DISTRICTS cùng thứ tự; infer_city đúng mục 4. Không thấy hành vi mới khác.
- db/listings.py, clients.py, matching.py, core.py: khớp gần như nguyên văn mục 5–7.
- Test cũ sửa (test_compare_more.py): chỉ nới đúng 3 hàm mục 6 cho phép; hàm bị XOÁ vẫn bị bắt. Hợp lý.

## 3. Đà Nẵng mặc định
- Đã xác minh: trên bản sao DB thật, client_matches / listing_clients / search_listings của main (chưa di trú)
  và của cây mới (đã di trú) cho kết quả giống hệt 16/16 khoá (id + điểm). Độ phủ thấp: 1 khách, 14 căn.
- Đã xác minh: same_city coi thiếu khoá là danang; căn của môi giới không có dòng brokers vẫn ra danang.
- infer_city tốn 0,02–0,08 ms mỗi lần lưu — không đáng kể.

## Phát hiện (không chặn, nên sửa ở vòng sau hoặc trước commit)
F1. Lưu căn có street / building_name KHÔNG phải chuỗi giờ ném TypeError, main thì lưu được.
  Tái hiện: create_listing(111, raw_text="x", parsed={"street": 12, "price": 5000000}) → main OK, cây mới
  TypeError; tương tự update_listing(..., parsed={...street:12}), update_listing_field(lid,"street",12),
  listing_rules.edit_listing_field(111, lid, "location", {"building_name": 7}). Nguyên nhân: infer_city gọi
  _norm()/find_street_in_text() trên giá trị không phải chuỗi; _check_parsed_value không ép kiểu street/building_name.
  Đường tới được: API web nhận JSON số cho street/building_name (api.py 575–632 không ép str); bot/parser/AI
  luôn gửi chuỗi (listing_ai kiểm isinstance str cho street, không sinh building_name). DB thật: 0/14 căn có giá trị lạ.
  Mức: chưa ai kiểm form mini app có thể gửi số hay không → thiếu bằng chứng là tới được thật.
  Cách sửa gợi ý (1 dòng, trong infer_city): chỉ đọc giá trị là str, còn lại coi như rỗng.

## Thời gian lớn (đã xác minh)
- big.db: 98.014 căn (nhân bản 14 căn thật, bỏ trigger trên bản sao): _migrate_city 55 ms lần đầu, 1,6 ms lần hai;
  98.014/98.014 dòng = ('danang','migrated'); quick_check ok. SQLite ADD COLUMN có DEFAULT không viết lại bảng.
