# Bàn giao cho ChatGPT — biên tập tiếng Việt TrueNest

Ai làm gì:
- **ChatGPT** chịu trách nhiệm biên tập tiếng Việt.
- **Claude Code** chịu trách nhiệm kỹ thuật: trích câu, ngữ cảnh, kiểm và vá.
- **Chủ sản phẩm (Khanh)** chỉ quyết chính sách, thuật ngữ ảnh hưởng nghiệp vụ, và xung đột giữa các câu đã duyệt. Không duyệt từng câu.

Gói này dựng từ commit `18cb10ce` (15/12/2026), snapshot `20261215-18cb10ce-r2` (sửa phạm vi 15/12: thêm điều khoản, chỉ khoá landing đã duyệt). Mọi con số trong gói do máy đếm.

## 1. Trong gói có gì

| Đường dẫn | Nội dung |
|---|---|
| `HANDOFF_TO_CHATGPT.md` | Tệp này |
| `standards/voice-and-tone.md` | Giọng văn và xưng hô: D00 đã duyệt + chuẩn ngôn ngữ của đề bài, nguyên văn |
| `standards/terminology.md` | Bảng thuật ngữ đã duyệt, nguyên văn |
| `standards/approved-content-bot.md` | Câu bot đã duyệt (D00–D05.3), nguyên văn |
| `standards/approved-content-other.md` | Nội dung landing đã duyệt (A01–A11, B01–B10, C01), nguyên văn |
| `standards/standard-copy.md` | Kho câu chuẩn C-ID, nguyên văn |
| `schemas/EDITORIAL_RESPONSE_SCHEMA.json` | Lược đồ một dòng kết quả |
| `editorial-packs/<snapshot>/index.json` | Danh sách gói theo thứ tự ưu tiên |
| `editorial-packs/<snapshot>/<gói>.md` | Bản đọc: luồng → bước → câu, ngữ cảnh, biến, câu duyệt, lưu ý |
| `editorial-packs/<snapshot>/<gói>.jsonl` | Bản máy: một dòng một câu, có băm để trả kết quả |
| `editorial-packs/<snapshot>/<gói>.manifest.json` | Danh sách copy_id và tệp phụ thuộc của gói |
| `config/verified_facts.json` | Sự thật nghiệp vụ Claude đã xác minh bằng đọc code; câu viết lại không được trái với chúng |
| `reports/*.md` | Tổng hợp, ngoại lệ, đối chiếu baseline, kiểm kỹ thuật, quyết định sản phẩm |

Gói **không** chứa mã nguồn. Ngữ cảnh code đi kèm mỗi câu là 3 dòng trước và 3 dòng sau, đã lọc bí mật, email và số điện thoại.

## 2. Làm một gói

Làm theo thứ tự trong `EDITORIAL_PACK_INDEX.md`. Gói đầu là luồng dùng nhiều nhất của môi giới.

1. Đọc `standards/voice-and-tone.md` và `standards/terminology.md` một lần.
2. Mở `<gói>.md`, đọc **cả luồng** trước khi sửa câu nào. Mỗi bước có:
   - mô tả hàm lấy từ code;
   - điều kiện hiện câu (`if …`);
   - biến động và nghĩa của chúng;
   - câu đã duyệt hoặc dự thảo cũ (nếu có);
   - lưu ý kỹ thuật;
   - các vị trí khác dùng cùng câu.
3. Với mỗi câu, chọn một hành động:

| Hành động | Khi nào | `proposed_text` |
|---|---|---|
| `KEEP` | Câu hiện tại đã tốt | `null` hoặc đúng câu gốc |
| `REWRITE` | Sửa ngôn ngữ | Câu mới, giữ **đủ** biến động |
| `REUSE_APPROVED` | Nhóm A: dùng lại câu đã duyệt | **Nguyên văn** câu duyệt trong gói |
| `NEEDS_CONTEXT` | Chưa hiểu câu hiện ra lúc nào | `null`; nói rõ cần biết gì trong `reason` |
| `NEEDS_TECHNICAL_VERIFICATION` | Nghi câu không đúng với hành vi hệ thống | `null` |
| `NEEDS_PRODUCT_DECISION` | Đụng chính sách hoặc thuật ngữ nghiệp vụ | `null`; `product_question` bắt buộc |

4. Trả kết quả: tệp `<gói>.response.jsonl`, mỗi dòng một đối tượng theo lược đồ. Bắt buộc chép nguyên từ `<gói>.jsonl`:
   - `copy_id`
   - `source_content_hash`
   - `source_context_hash`
   - `original_text`

```json
{"copy_id":"Cxxxxxxxxxxxx","source_content_hash":"…","source_context_hash":"…","original_text":"…","proposed_text":"…","editorial_action":"REWRITE","applied_standard":["G01","D02.1.1"],"reason":"…","technical_notes":null,"product_question":null,"confidence":0.8}
```

Không cần trả dòng cho mọi câu. Câu không có dòng được coi là chưa biên tập.

## 3. Quy tắc cứng (máy sẽ từ chối nếu sai)

**Biến động giữ nguyên, đủ số lần.** Có thể đổi vị trí trong câu.
- Biến dạng `{pn}`, `{pn.capitalize()}`, `{you}`, `${UI.address()}`, `{name}`, `%s`, `__ADDRESS__`, `<<pn>>`, `[[You]]`.
- `{pn}` / `{you}` là biến xưng hô (anh/chị/bạn). Không viết cứng «anh/chị» thay cho biến. Câu mở đầu bằng biến thì dùng dạng `.capitalize()` nếu câu gốc đã có dạng đó.

**Giữ nguyên các thành phần kỹ thuật:**
- thẻ HTML (`<b>`, `<i>`, `<a href>`), URL, lệnh bot (`/start`, `/linkzalo`…);
- số, số tiền, đơn vị, giới hạn.

Không thêm `{` `}` lẻ vào câu Python, không thêm `${` vào câu JS.

**Không ghi đè câu đã duyệt.**
- Câu nhóm DONE (code đã đúng câu duyệt) không có trong gói biên tập.
- Câu có «Câu ĐÃ DUYỆT» chỉ nhận `REUSE_APPROVED` (nguyên văn) hoặc `NEEDS_PRODUCT_DECISION`.
- «Câu dự thảo cũ» **chưa** được duyệt; dùng làm gợi ý được, nhưng không coi là chuẩn.

**Gói «review» (nhóm P, AI) chỉ để rà soát.**
- Đó là điều khoản, chính sách, câu landing khớp mục đã duyệt, lời thoại demo trên landing, và prompt AI. Câu landing chưa duyệt (351) nằm trong gói biên tập thường.
- Không `REWRITE`. Thấy vấn đề thì `NEEDS_PRODUCT_DECISION`.

**Giới hạn Telegram:** tin tối đa 4096 ký tự; thông báo nổi tối đa 200; nhãn nút nên ≤ 40.

**Tên nút, tên màn trong «…» phải khớp nhãn thật trong app.** Máy cảnh báo khi không tìm thấy.

**Không viết câu trái với `config/verified_facts.json`.** Ví dụ F-DEBT-1: tin **không** tự đăng sau khi thanh toán.

## 4. Nhóm A/B/C trong gói

| Nhóm | Nghĩa | Việc của biên tập |
|---|---|---|
| A (466) | Có câu duyệt, biến động khớp | Thường `REUSE_APPROVED` |
| B (13.839) | Chưa ai biên tập | `KEEP` / `REWRITE` |
| C2 (886) | Có phụ thuộc kỹ thuật: câu bị so khớp ở chỗ khác (652), mảnh câu lồng trong câu khác (81), câu duyệt khác biến động so với code… | Cứ đề xuất. Bộ vá sẽ chặn và kỹ thuật làm tay cùng phần phụ thuộc. |
| C4 (2) | Một câu trong code mang hai câu duyệt khác nhau | `NEEDS_PRODUCT_DECISION` (PD-2) |
| C1 / C3 | 0 | Claude đã giải bằng đọc code: 121 câu chưa rõ người nhận → 77 của môi giới, 44 chuỗi so khớp kỹ thuật |

**Phụ thuộc bảng dịch tiếng Anh.**
- Rất nhiều câu là KHOÁ của bảng dịch tiếng Anh (bot: 712, app: 1.780).
- Biên tập cứ sửa tiếng Việt bình thường. Kỹ thuật sẽ cập nhật khoá EN cùng commit.
- Bộ vá tự động chặn những câu này cho tới khi làm việc đó.

## 5. Sau khi trả kết quả (Claude làm)

```
python copy-audit/tools/copy_audit.py validate editorial-results/<gói>.response.jsonl
python copy-audit/tools/copy_audit.py import editorial-results/<gói>.response.jsonl --batch <ngày>-<gói>
python copy-audit/tools/copy_audit.py patch --dry-run --accepted copy-audit/editorial-results/<batch>/accepted.jsonl --batch <batch>
```

**Bước nhập (import).**
- Trả `accepted.jsonl` / `rejected.jsonl` kèm lý do từng dòng.
- Dòng bị từ chối thì sửa và gửi lại; dòng được nhận thì không cần gửi lại.
- Kết quả **lỗi thời** (code đã đổi câu sau khi xuất gói) bị từ chối. Claude xuất gói mới cho các câu đó.

**Bước vá thử (dry-run).**
- Sinh `copy.patch`, `rollback.patch`, `before-after.csv`. Không sửa mã nguồn.
- **Áp thật là giai đoạn riêng, cần chủ sản phẩm cho phép.**

## 6. Điều chưa ai kiểm

- Máy chỉ kiểm hình thức: biến, thẻ, số, giới hạn. Máy không kiểm **nghĩa**. Đúng nghĩa nghiệp vụ là trách nhiệm biên tập, dựa trên ngữ cảnh trong gói và các sự thật đã xác minh.
- Câu do AI sinh lúc chạy không có trong gói. Chỉ có prompt (gói review AI, chỉ rà soát).
- Chất lượng tiếng Việt của 13.839 câu nhóm B **chưa được audit**. Pipeline chạy xong không có nghĩa là câu chữ đã đạt.
