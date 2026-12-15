# Khảo sát repository — nguồn câu chữ TrueNest

Khảo sát trên commit `18cb10ce` (15/12/2026). Số đếm do `copy_audit.py discover --commit 18cb10ce` sinh ra.

## Kết quả đếm

Có 7.958 tệp trong cây, chọn 584 tệp nguồn có câu chữ hiển thị.

| Thành phần | Ngôn ngữ | Tệp | Là gì |
|---|---|---|---|
| daisy | py | 287 | Bot môi giới: `bot.py`, `intake/`, `listings/`, `broker_clients/`, `account/`, `core/`, `db/`… |
| ember | py | 35 | Bot khách thuê: `renter/`, trong đó `renter/renter_text.py` cũng cấp chữ cho mini app khách |
| ops | py | 38 | Bot/tin quản trị: `tgkit/`, `ops_*`, `admin*`, `billing`, `pilot_*` |
| ops_tools | py | 33 | Script nội bộ trong `scripts/`; ngoài phạm vi biên tập (người đọc là kỹ thuật) |
| miniapp_broker | js 71, html 2 | 73 | Mini app môi giới: `webapp/static/v3/`, `v2/`, phần dùng chung |
| miniapp_admin | js | 7 | Mini app quản trị |
| miniapp_renter | js | 5 | Mini app khách (`pages-r3-*`); gần như toàn bộ chữ lấy từ `renter_text.py` |
| app_backend | py | 16 | API của mini app trả chữ cho giao diện |
| public | py 16, js 22, html 8, json 2 | 48 | Landing, trang chia sẻ `/s/`, kho công khai, bản đồ, điều khoản |
| bridge | js 14, py 8 | 22 | Cầu Zalo / WhatsApp: nhắn 1:1 với môi giới |
| ai | py 15, txt 5 | 20 | Prompt và câu dự phòng của AI |

## Những điều phát hiện khi đọc code (ảnh hưởng thiết kế công cụ)

**Bảng dịch tiếng Anh dùng câu tiếng Việt làm khoá.**
- Bot: `core/bot_text_en_data.json` (cặp vi→en), đọc qua `core/bot_text_en.py`.
- App: `webapp/broker_text.py`, sinh ra `webapp/static/v3/i18n-en.js`.
- Sửa một câu tiếng Việt mà không sửa khoá thì người dùng tiếng Anh thấy lại tiếng Việt, và không có lỗi nào báo. Công cụ đánh dấu các câu này: bot 712, app 1.780, bảng dịch khác 360.

**Test khẳng định nguyên văn rất nhiều câu.** 6.338 vị trí trong phạm vi biên tập có test chứa nguyên văn (literal ≥ 15 ký tự, hoặc trùng nguyên đoạn). Áp câu mới phải sửa test cùng commit.

**Có chỗ code so khớp chính câu chữ.** Ví dụ: `==`, `in`, `startswith`, `replace`, khoá dict, danh sách từ. Có 652 vị trí như vậy, xếp nhóm C2.

**Xưng hô là biến.**
- Bot: `{pn}`, `{pn.capitalize()}`, `{you}`, `get_pronoun(uid)`.
- App: `${UI.address()}`, `__ADDRESS__`.
- Prompt: `<<pn>>`, `[[You]]`.
- Biên tập phải giữ biến, không viết cứng «anh/chị».

**Mini app v2 và v3 chạy song song.** Tách thành hai luồng gói riêng (`miniapp_broker_v2`).

**Điều khoản và chính sách** (`docs/legal/current/*.vi.md`) có băm phiên bản. Landing đã duyệt (A01–A11, B01–B10, C01). Cả hai xếp vào gói chỉ rà soát (nhóm P), không viết lại.

**Không quét:**
- `tests/`, `ui/`, `UI/`, `docs/` (trừ điều khoản đang hiệu lực);
- `scripts/e2e*` (dữ liệu tin thật);
- `data/*.json` (địa danh);
- bảng EN và tệp sinh ra.
- Lý do từng mục nằm trong `config/sources.json`.

## Baseline lịch sử

- Commit `399cda9d` chứa chính công cụ quét đã sinh baseline: `ui/bot-texts-2026-12-14/build.py`.
- Pipeline chạy lại công cụ đó trên cây của commit đó (đọc qua `git archive`, không checkout). Kết quả tái tạo đủ **5.645/5.645** mục: 5.387 khớp nguyên văn; 258 khớp theo thứ tự và vị trí, vì CSV cũ đã qua định dạng Markdown.
- Các con số của đợt cũ khớp với đề bài: 372 tham chiếu duyệt gốc, 434 ánh xạ S01, 157 dự thảo A/B/C, 8 cần kiểm, 4.674 chưa audit.
- Đợt cũ chỉ quét bot. Snapshot của pipeline trên cùng commit có 18.588 vị trí, vì quét thêm mini app, web và trang công khai.
