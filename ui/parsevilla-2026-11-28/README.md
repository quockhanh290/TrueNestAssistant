# PARSEVILLA — diện tích đất + sàn của villa, khu suy ra quận (28/11/2026)

Khung 390×844, bộ màu `cl`. Chụp bằng `test_shoot.py`: máy chủ thật, SQLite tạm, căn gieo từ tin villa RID thật
(`tests/fixtures/parsevilla_rid_villas.json`, đã che số; ảnh dùng số bịa 0905000111), trường do `parse_listing` thật đọc.
`python -m pytest ui/parsevilla-2026-11-28/test_shoot.py -q -p no:cacheprovider`. Ảnh PNG không vào git (`.gitignore`), nằm ở `png/`.

| Ảnh | Màn | Tin | Thấy gì |
|---|---|---|---|
| 01 | Thẻ căn trong bot | Villa Nam Việt Á (đất 250, sàn 388) | «Diện tích: Đất 250 m² · Sàn 388 m²»; quận Ngũ Hành Sơn suy từ khu Nam Việt Á |
| 02 | Thẻ căn trong bot | Villa chỉ ghi đất 800 m² | «Diện tích: 150m²» như cũ (diện tích chung; tin chỉ có một số có nhãn đất/sàn) |
| 03–04 | Danh sách căn v3 sáng / tối | 4 villa | dòng 1 «Đất 250 · Sàn 388 m²»; dòng 4 có cả số WC nên bị cắt (xem dưới) |
| 05–06 | Chi tiết căn v3 sáng / tối | Villa Nam Việt Á | ô số liệu «250 · 388 m²» nhãn «Đất · Sàn»; đầu màn «Ngũ Hành Sơn» |
| 07–08 | Chi tiết căn v3 sáng / tối | Villa chỉ một số | ô «150 m²» nhãn «Diện tích» như cũ |
| 09–10 | Chi tiết căn v3 sáng / tối | Villa Euro Village (không ghi quận) | đầu màn «An Hải, Sơn Trà» suy từ khu |

Khung bong bóng chat ở 01–02 là mô phỏng; chữ và nút bên trong do `listings.feat_listings._detail_content` thật dựng.
Bot ghi «Đất X m² · Sàn Y m²» (đúng câu chữ quyết định); v3 ghi gọn «Đất X · Sàn Y m²» vì dòng 390px không đủ chỗ.

Cần Khanh quyết: dòng danh sách có cả phòng ngủ + WC + hai diện tích (ảnh 03, dòng 4) vẫn bị cắt cuối dòng
(«4P · 3W · Đất 230 · Sàn 2…»).
Không có màn mới, không đổi số chạm, không thêm nút.
