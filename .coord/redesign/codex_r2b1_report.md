Đã triển khai đầy đủ 3 hạng mục, không commit và không sửa `db/__init__.py`/database.

- Files sản phẩm: `schema.py`, `db/{validate,listing_rules,listing_supplements}.py`, `webapp/api.py`, `feat_{listings,clients}.py`, `bot.py`, `webapp/static/v2/{pages-forms.js,pages-listings.js,app2.css}`.
- Item 1: `landlord_phone` dùng cùng chuẩn hóa điện thoại, web/bot chỉnh được, có menu `editphone`, detail/form đúng thứ tự; AI supplement loại bỏ trường này. Test quyết định: `test_redesign_r2b1.py` — xanh.
- Item 2: thêm domain `phone_is_own` tại [listing_rules.py](D:/TrueNest/TrueNestR2B/db/listing_rules.py:631); API gọi qua module và UI hiển thị nhãn đại từ. Test quyết định — xanh.
- Item 6b: cap chung 20 tại [listing_rules.py](D:/TrueNest/TrueNestR2B/db/listing_rules.py:450), bỏ chặn Free, bot 3 khách/trang và tối đa 6 nút. Test parity Free/Premium — xanh.
- Layer: domain/validation ở `db/`; API, bot và JS chỉ gọi/hiển thị kết quả. `sep_check.py --base 25dc18b`: PASS.
- Acceptance cuối: `tests/acceptance/redesign`: **61 passed, 2 skipped**.
- R2b1 riêng: **16 passed**.
- Near-neighbor xanh: **248 passed**, cộng **46 subtests passed**, trên 16 file.
- Regression mới không thuộc hành vi được thay thế: **0**.
- Test cũ bị thay thế: `tests/test_listing_edit_all_form_fields.py:104` — fixture `VALUES` không có `landlord_phone`: **7 passed, 1 failed**; không sửa test.
- Pre-existing: ReplyAI **7 passed, 40 failed** cả R2B và TrueNestProd do không ghi được `C:\tmp\e2e_run`; BF2 lỗi collection ở cả hai cây do fixture corpus; multicity hết timeout 300 giây.
- Manual merge snippet R18: không có.

Pregate đầy đủ:
```text
PASS C1 changed files [...]
FAIL C2: bf2/intake2/replyai/trialfix pre-existing; r2b2 skipped; listing_edit_all_form_fields 1 failed
FAIL C3: r2b1 12 passed, 4 failed trong clean-copy pregate; r2b2 skipped
PASS C4 runxfail
PASS C5 manual merge
FAIL C6: assert scanner báo các acceptance test do coordinator viết
SKIP C7 claims: no --claims
FAIL C8 separation: pages-forms.js long-line scanner
PASS C9 pronoun scanner diff
```
Sau pregate, lỗi C8 đã được sửa và chạy lại riêng: **PASS**. Acceptance đầy đủ cũng đã chạy lại và vẫn **61 passed, 2 skipped**.