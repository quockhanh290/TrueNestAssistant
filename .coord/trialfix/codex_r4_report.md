Không sửa thêm code ở r4; giữ nguyên toàn bộ thay đổi r3, không commit.

Tệp sản phẩm đang thay đổi từ r3:
`db/__init__.py`, `db/listing_rules.py`, `db/listing_supplements.py`, `db/paste_drafts.py`, `db/reply_log.py`, `db/summary_links.py`, `feat_intake.py`, `parser.py`, `translate.py`, `webapp/static/v2/app2.css`, `webapp/static/v2/forms.js`.

Không có diff ở các tệp cấm: `bot.py`, `db/core.py`, `db/send_queue.py`, `locations.py`.
Không sửa hai test acceptance.

Kết quả test:

- `test_trialfix.py`: 17 đạt, 0 trượt.
- `test_trialfix2.py`: 49 đạt, 2 trượt.
- Toàn `tests/acceptance/trialfix`: 66 đạt, 2 trượt.
- `tests/acceptance/textfirst`: 31 đạt, 0 trượt.
- `tests/acceptance/simshape`: 16 đạt, 0 trượt.
- R26, 293 tệp: chạy một pytest call; công cụ kết thúc ở 61% sau 49 phút nên không có tổng số cuối.

Hai mục đã có trong `.coord/trialfix/deferred.md`:

- N4 — `bot.py:1068-1070`: cần bỏ “trong 5s” khỏi câu nhận text; nếu chỉ sửa `feat_intake.py` sẽ phá acceptance cũ đang yêu cầu cả tin chờ và tin giữ.
- TRÍCH TIN — `bot.py:1059-1063`: cần lưu `update.message.message_id` vào buffer. `feat_intake._keep_and_tell` đã hỗ trợ `reply_to_message_id` và `allow_sending_without_reply`, nhưng hiện không nhận được id nguồn.

Pregate `--base 56d1b51`: FAIL C2/C3; PASS C1, C4, C5, C8, C9. C2 còn đỏ ở `fwdsplit`, `multi_ui`, `pnp_r4`, `regen_regenerate`, `replyjoin`, hai test deferred; `fwdfix_r5`, `hoian`, `intake2` cũng đỏ ở base. Không sửa các lane này theo R25.