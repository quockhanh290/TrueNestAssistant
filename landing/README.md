# Landing truenest.vn (LANDING4, 06/12/2026)

Nguồn duy nhất của landing. Thư mục cũ `ui/mock-landing-2026-11-29/v8/web` đã chuyển hẳn về đây; các script build cũ trong `v8/` chỉ còn để tham khảo.

| Muốn đổi | Sửa ở đâu |
|---|---|
| Câu chữ (Việt + Anh) | `src/strings.json`: mỗi khoá có `vi` và `en` |
| Giao diện | `src/site.css`: một tệp cho cả 3 trang |
| Đầu trang, chân trang, khối «Tham gia nhóm thử nghiệm» | `src/partials/*.html`, dùng chung cho 3 trang |
| Bố cục từng trang | `src/pages/*.html` |
| Con số (giá, phí, giới hạn) và giai đoạn | **Không sửa ở đây**: đổi trong Quản trị của mini app, landing tự đổi theo |
| Điều khoản | `src/pages/TrueNest-dieu-khoan.html` + bảng câu. Mọi số trong Điều khoản đọc số đang chạy (bốn số tiền chờ 7 ngày qua `db/terms_sync`; bảy hạn mức áp ngay, 09/12); `TERMS_PRINTED` trong `db/landing_public.py` chỉ là số in khi dựng không có máy chủ |

## Lệnh
- Dựng thử: `python landing/build.py` → `landing/dist/`.
- Đưa lên: `python landing/deploy.py --target staging`. Lệnh đọc số từ máy chủ, dựng, đẩy lên Cloudflare Pages (dự án `truenest-landing`), rồi tự đọc lại 3 trang trên trang thật và so chữ. Khi chuyển sang bản thật: `--target prod --bot https://t.me/<bot thật>`.
- So trước/sau (ảnh + style + chữ): `python landing/tools/compare_pages.py THƯ_MỤC_CŨ THƯ_MỤC_MỚI THƯ_MỤC_ẢNH --block-net --schemes light,dark`.

## Cách số lên trang
`functions/_middleware.js` là Pages Function, chạy ở Cloudflare trước khi trang tới người xem:
- Đọc `GET <máy chủ>/api/public/landing`. Máy chủ giữ câu trả lời 60 giây; câu trả lời tốt gần nhất được giữ 30 ngày.
- Ghi số vào giữa các chú thích `<!--n:…-->` và vào các `<span data-n>`.
- Hiện hoặc ẩn câu «miễn phí trong giai đoạn thử».
- Áp công tắc nhóm thử nghiệm và gắn `data-phase` vào thẻ `<html>`.
- Máy chủ lỗi thì dùng số lần trước; không có số lần trước thì dùng số in sẵn lúc dựng.
- Luật nằm trong `lib/logic.mjs`, có test bằng node trong `tests/test_landing4.py`.
