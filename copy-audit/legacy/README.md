# Baseline lịch sử (đợt audit bot ngày 14–15/12/2026, commit `399cda9d`)

- `legacy-399cda9d.zip` (KHÔNG lưu trong git, bản ở `D:/TrueNest/copy-audit-data/`, đường dẫn trong `config/data_paths.json`): 14 tệp gốc, **giữ nguyên byte**. Tệp zip dựng tất định (cùng đầu vào thì cùng byte).
- `MANIFEST.json`: kích thước và SHA-256 từng tệp. 5 tệp có SHA do chính đợt cũ ghi lại, cả 5 khớp.
- `binding-legacy-399cda9d.jsonl` (không lưu trong git; sinh lại bằng `legacy-bind`): mỗi mã S….. nối với một `copy_id` trong snapshot `legacy-399cda9d`, kèm loại phê duyệt và cách nối.
- `binding-legacy-399cda9d.stats.json`: số đếm của bước nối.

## Loại phê duyệt

| Loại | Số | Nghĩa |
|---|---|---|
| approved_direct | 372 | Tham chiếu câu duyệt gốc (APPROVED_REF) |
| approved_rule_mapped | 434 | Ánh xạ theo mẫu S01 đã duyệt |
| draft_abc | 157 | Đề xuất vòng A/B/C, **chưa duyệt**. Gồm 119 «language_edit» và 38 «reuse_verified_text» (câu trùng mẫu duyệt nhưng chưa duyệt cho vị trí đó) |
| needs_verification | 8 | CHECK_REF: phải kiểm trước khi dùng |
| unaudited | 4.674 | Chưa audit |

Cách giải nén để đọc:

```
python -c "import zipfile;zipfile.ZipFile('D:/TrueNest/copy-audit-data/legacy-399cda9d.zip').extractall('<thư mục tạm>')"
```
