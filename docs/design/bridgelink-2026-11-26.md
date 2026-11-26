# BRIDGELINK — link trên cầu mở thẳng mục Cần xem (Khanh 26/11, popup "Mở thẳng mọi loại")

## Vì sao
BRIDGEOPEN (92ab32b1) gửi `t.me/<bot>?startapp=cx` khi chỉ còn 1 bài chờ: mở danh sách Cần xem, môi giới phải tìm lại bài.
Đo trên 40833329: `fromStartParam` (webapp/static/v2/router.js, v3 nạp chung) chỉ có `cx` -> /canxem, chưa có mã mở /canxem/:kind/:id.

## Mã startapp
`cx_<k>_<hex>` -> `/canxem/<kind>/<id>`, chỉ chữ thường/số/gạch dưới (CLAUDE.md B.16), tối đa 21 ký tự.

| k | kind | id |
|---|---|---|
| h | hold | `pd:` + 16 hex |
| p | photohold | `pd:` + 16 hex |
| c | cap | `pd:` + 16 hex |
| s | stray | `ph:` + 16 hex |
| d | draft | `tg:` + 12 hex |
| u | dup | token 12 hex |

Sai độ dài, chữ hoa, k lạ -> chuỗi rỗng (không mở màn nào). `cx`, `l_…` giữ nguyên.

## Cầu (bridge_save._remind, ca đúng 1 bài + số không thuộc câu)
- Khoá bài của câu đó (tg:/pd:/ph: trong nút) đối chiếu với `review_queue.list_items(<chính môi giới>)`.
- Một bài nhiều mục: dup (tin trùng giữ bài đó: draft_id của hold trùng khoá) > stray > hold/photohold/cap > draft.
- Không thấy mục nào (bài đã xong, khoá của môi giới khác) -> lùi `startapp=cx`.
- Cả Zalo và WhatsApp. Từ 2 bài: vẫn không link. Câu chữ giữ nguyên "{Anh} mở mini app để làm tiếp căn này: <link>".
- Quyền: start_param chỉ chọn màn; `get_item` của máy chủ lọc theo môi giới đang đăng nhập, mở mã của người khác -> not_found.

## Cổng
- `tests/test_bridgelink_26_11.py` xanh (trên 40833329: 6 đỏ; 4 chốt xanh: lùi cx hai ca, 2 bài không link, router từ chối mã sai).
- Test cầu BRIDGEOPEN không đỏ thêm; tầng nhanh; `tests --ignore=tests/acceptance -n 4` (router.js là tệp chung; nền 8 đỏ).
- Đột biến: bỏ ưu tiên stray -> test ghép ảnh đỏ; bỏ lọc môi giới -> test môi giới khác đỏ; router đổi tiền tố -> test router đỏ.
