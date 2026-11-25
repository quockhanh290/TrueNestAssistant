# KHO-M24 — code trang /kho theo mẫu duyệt 24/11/2026 (đặc tả cho Codex)

Mẫu: `ui/mock-kho-public-2026-11-24/` (`detail.html`, `list.html`, `states.html`, `kho.css`); ảnh duyệt 01–11 (bản chép:
thư mục ghi chú chung `kho-web-mock-24-11/`). Quyết định + bản đồ trang: `docs/design/kho-public-2026-11-24.md`.
Đọc trước: `D:\TrueNest\codex_rules.md` (R1–R19), CLAUDE.md của repo (mục thiết kế, cổng kiểm).

## 0. Luật chung (cả 3 lượt)
- Chỉ sửa: `webapp/static/kho/kho-ui.js`, `webapp/static/kho/kho.css`, `webapp/static/kho/kho-i18n.js`, `webapp/static/kho/kho-data.js`
  (lượt 2 thêm `needUrl`). KHÔNG sửa `webapp/kho_public.py`, `db/*`, `webapp/server.py`, router mini app, test có sẵn.
- Màu chỉ qua biến của `/static/v3/tokens.css` (đã nạp trên trang). 0 mã hex / rgb() trong tệp kho. Không phông/CDN ngoài.
- Không đổi luật nghiệp vụ đã duyệt, chỉ đổi bố cục:
  - nút chính giữ chữ khoá `ask` ("Xin xem") và `D.botUrl`; nút xám `ask.off` khi `request_unavailable`;
  - câu nhiều giá `D.priceStory` (decision 78);
  - bản đồ mức phường `areaMap`;
  - không hiện số điện thoại;
  - bảng giá thị trường `market(e)` giữ nguyên.
- Mọi câu mới là khoá i18n đủ 5 ngôn ngữ en/vi/ko/zh/ru (test node có sẵn bắt khoá thiếu).
- Mỗi màn giữ đủ trạng thái: đang tải, rỗng, lỗi mạng, 429, không tìm thấy (chi tiết).
- Không tràn ngang ở 390 và 1280. 0 lỗi JS.
- Test chấp nhận: `tests/acceptance/kho_public/test_kho_m24.py` (do điều phối viết, Codex KHÔNG sửa).
  Chạy: `python -m pytest tests/acceptance/kho_public/test_kho_m24.py -k l1` (lượt 1), `-k l2` (lượt 2),
  rồi `python -m pytest tests/acceptance/kho_public -q` (không làm đỏ test cũ; test cũ đỏ vì đổi bố cục thì báo, không tự sửa).

## 1. Lượt 1 — trang chi tiết `/kho/<id>` (ảnh 03, 04, 05, 07)
Thứ tự khối (điện thoại):
1. Ảnh trượt như cũ.
2. Khối đầu `.dh`: giá (`[data-k="price"]`, kèm nhãn "Giá tốt nhất" khi có priceStory), tiêu đề, địa chỉ.
   - Hàng nhãn `.badges`: loại nhà, nội thất (nếu có), "Trống từ dd/mm" (nếu có available_from, nhãn màu trạng thái open).
   - Hàng `.acts` gồm 3 nút:
     - `data-act="cmp"`: Lưu = thêm/bỏ khỏi so sánh, như nút cũ;
     - `data-act="compare"`: So sánh = mở màn so sánh;
     - `data-act="share"`: Chia sẻ = `navigator.share({url})`; không có thì chép `location.href` qua lớp KhoData (nav), báo "Đã chép liên kết" 2 giây.
     - UI không đọc `location` trực tiếp: thêm `D.nav.href()`.
   - Lưới `.kf` 4 ô: PN, WC, m², nội thất; thiếu thì "-".
   - Giá phải nằm trọn trong khung đầu 390×844.
3. Câu nhiều giá (nút mở bảng mức giá) như cũ, đặt ngay dưới giá.
4. Mô tả, rồi "Chi phí vào ở" `.cost`. Chỉ hiện khi `deposit_months` là số ≥ 0.
   - Dòng tiền thuê trả trước = giá × (pay_months, mặc định 1).
   - Dòng cọc = giá × deposit_months.
   - Dòng tổng `[data-k="total"]` có thuộc tính `data-vnd` = tổng (số nguyên VND), chữ theo `D.fmtMoney`.
   - Một câu chú thích: điện nước tính riêng.
5. Tiện ích (chip ✓), Điểm nổi bật, Thông số dạng bảng `.terms` (dùng `D.specs`, hai cột nhãn | giá trị), Giá so với khu vực (`market`), Vị trí (`areaMap`).
6. Khối môi giới `.agent`: chữ cái đầu + tên công khai, câu `story.text` nếu có, câu `ask.note`, nút phụ "Xin xem" (cùng link botUrl).
7. Ghi chú riêng tư.
8. Thanh ghim đáy `.bar` (điện thoại):
   - trái: giá + `/tháng`, dòng nhỏ "Giá tốt nhất" khi có story;
   - phải: nút "Xin xem".
   - Nội dung chừa chỗ `.pad`.

Desktop (≥ 960px, ảnh 07):
- Ảnh dạng lưới `.kgal`: 1 lớn + 2 nhỏ. Ô thứ 3 phủ `+N` khi số ảnh > 3, N = số ảnh − 3. Bấm lưới mở ảnh trượt.
- Thân hai cột: trái là các khối trên; phải là `.aside` ghim (sticky). Trong `.aside`: giá, nhãn Giá tốt nhất, "Cần có khi nhận nhà" (tổng, nếu có), "Trống từ", môi giới, nút "Xin xem", nút phụ Lưu.
- `.bar` ẩn trên desktop.

Ngoài ra:
- Đang tải: khung xương theo bố cục mới.
- Lỗi / 429 / không tìm thấy giữ `stateBlock`.

## 2. Lượt 2 — danh sách + 4 trạng thái (ảnh 01, 02, 06, 08–11)
- Thẻ `.kcard` thay dòng `.row` ở màn danh sách (trang chủ giữ dòng cũ):
  - ảnh 16:10 phủ giá (viên giá trên lớp tối của token);
  - nút so sánh `data-act="cmp"` trên ảnh, số ảnh trên ảnh;
  - dưới ảnh: tiêu đề, phường · quận, PN · WC · m², chữ cái đầu + tên môi giới, `story.listLine` / `suspectLine`.
  - Không ảnh thì ô màu nhấn + icon nhà.
  - Bấm thẻ mở chi tiết (`data-act="open"`).
- Điện thoại: hàng chip lọc cuộn ngang như cũ. Thẻ đầu tiên phải bắt đầu trong khung 844.
- Desktop ≥ 960px:
  - cột lọc trái `.kside` ghim, gồm quận, giá, PN, loại, sắp xếp; dùng lại các `opt(...)` của sheet, áp dụng ngay;
  - lưới 3 cột thẻ; không hiện hàng chip.
- Trạng thái:
  - đang tải: khung xương thẻ;
  - có kết quả / rỗng: dòng phụ `sub` có số căn, chip "Bộ lọc" có số bộ lọc đang bật;
  - **đang tải, lỗi mạng, 429: KHÔNG có số nào trong dòng phụ và chip `.n`.** Dòng phụ thành câu khoá mới `sub.plain` ("Kho căn từ môi giới TrueNest").
- Rỗng (ảnh 09): `stateBlock('empty')` có 2 nút:
  - "Bỏ bớt lọc" (`data-act="clear"`, chữ khoá `empty.b`);
  - `<a data-k="notify" href=needUrl target=_blank>` "Nhờ bot báo khi có căn" (khoá mới `notify.b`).
  - Không có bot (needUrl null) thì ẩn nút này.
- 429 (ảnh 11): giữ đếm ngược; thêm câu nhỏ khoá mới `rl.hint` ("Thử lại được sau khoảng 1 phút").
- `D.needUrl(meta, filters)` trong kho-data.js:
  - null khi không có bot hoặc `request_unavailable` (cùng kiểm như botUrl);
  - nếu có bot: `https://t.me/<bot>?start=kn_<quận>_<PN>_<giá>_<loại>`:
    - quận = tên bỏ dấu, chữ thường, bỏ khoảng trắng (đ→d), trống = `a`;
    - PN = các số nối bằng `x` (ví dụ `2x3`), trống = `a`;
    - giá = `a` | `p0` (0-8) | `p1` (8-15) | `p2` (15-25) | `p3` (25+);
    - loại = `a` | `ap` | `ho` | `st` | `vi`.
  - Ví dụ Sơn Trà, 2 PN, 8–15, căn hộ → `kn_sontra_2_p1_ap`.
  - Mã phải khớp `^[a-z0-9_]{1,64}$`, dài quá thì bỏ bớt PN thành `a`.

## 3. Lượt 3 — bot khách nhận `kn_...` (CHƯA GIAO, cần điều phối xếp phiên giữ `renter/`)
`/start kn_...` → bot khách giải mã → hiện tóm tắt nhu cầu (quận, PN, khoảng giá, loại) + 2 nút "Lưu nhu cầu" / "Sửa".
"Lưu nhu cầu" đi qua đường tạo yêu cầu có sẵn của bot khách (cùng luật 1 nhu cầu mở, giới hạn tài khoản). Khi kho có căn khớp, bot báo như yêu cầu thường.
Mã hỏng hoặc quận lạ → mở luồng tạo yêu cầu bình thường, không báo lỗi. Test chấp nhận viết khi giao lượt này.

## 4. Lượt 4 — Khanh quyết 25/11 (theo mẫu)
- Nút chính đổi chữ thành "Hỏi xem căn": khoá `ask` đổi giá trị ở cả 5 ngôn ngữ (en "Ask to view", vi "Hỏi xem căn", ko/zh/ru dịch tương ứng).
  Câu `ask.note`, `ask.off`, `ask.nobot` giữ nguyên. Không còn chữ "Xin xem" trên trang.
- Lỗi mạng theo mẫu:
  - `err.t` "Không tải được danh sách";
  - `err.p` "Mạng đang chậm hoặc mất kết nối. Dữ liệu căn không bị mất.";
  - nút giữ "Thử lại".
- 429 theo mẫu:
  - `rl.t` "Bạn xem hơi nhanh";
  - `rl.p` "Trang tạm dừng để chống quét tự động. Chờ một chút rồi thử lại.";
  - bỏ dòng mã `rl.code`;
  - nút phụ (kiểu `btn sec`), vẫn khoá đếm ngược như cũ;
  - câu `rl.hint` dưới nút.
  - Đủ 5 ngôn ngữ.
- Cờ `D.FLAGS = { needNotify: false }` trong kho-data.js: `needUrl` trả null khi cờ tắt, nên nút "Nhờ bot báo khi có căn" ẩn. Bật = đổi `true` + deploy, sau lượt 3.
- Ô tìm kiếm đầu danh sách theo mẫu: CHỜ điều phối OK tham số `q` của /api/kho; chưa code.
- "Chi phí vào ở" trước "Mô tả": giữ như code.

## 5. Ô tìm kiếm (điều phối OK phương án (a) 25/11)
- **Máy chủ** `webapp/kho_public.py` `list_stock`: tham số mới `q`.
  - Chuẩn hoá: bỏ dấu (NFD bỏ dấu kết hợp, đ/Đ→d), chữ thường, gộp khoảng trắng; cắt 60 ký tự ĐẦU TIÊN của q thô trước khi tách từ.
  - Chuỗi tìm của mỗi căn = phường + quận + nhãn loại nhà vi và en (căn hộ/apartment, nhà/house, studio, biệt thự/villa) + "N pn" + "N br".
  - Căn khớp khi MỌI từ của q là chuỗi con của chuỗi tìm.
  - KHÔNG đưa đường, toà nhà, mô tả, tiêu đề tự do vào chuỗi tìm.
  - q rỗng/chỉ khoảng trắng = như không có q.
  - Lọc q chạy cùng các bộ lọc cũ, TRƯỚC sắp xếp và chia trang (total đếm sau lọc).
  - Test: `tests/acceptance/kho_public/test_kho_search.py`.
- **Giao diện:**
  - Danh sách có ô tìm `.ksearch input[type=search]` theo mẫu `list.html` (hero "Căn cho thuê ở Đà Nẵng" + ô tìm), placeholder khoá mới `search.ph` = "Tìm phường, quận, loại nhà…" (5 ngôn ngữ).
  - Enter/gửi → đường dẫn `/kho?view=list&q=...` (giữ các bộ lọc khác); `parseLocation`/`routeUrl` đọc/ghi `q`; `loadList` gửi `q`.
  - "Xoá bộ lọc" xoá cả q. Ô hiện lại q khi tải lại trang. Có ở cả 390 và 1280.
  - Test: `test_kho_m24.py -k l5`.
