TIẾP TỤC VIỆC DỞ (lần trước dừng vì hết hạn mức). Cây đã có thay đổi của bạn: xem git status / git diff trước, KHÔNG làm lại từ đầu, không xoá việc đã làm. Chạy test để biết còn đỏ gì rồi hoàn tất theo đề bài gốc dưới đây.

Đọc D:\TrueNest\codex_rules.md trước và tuân thủ.

Việc: script ĐO (không đổi hành vi bot). Cây: D:/TrueNest/TrueNestRAI (tách từ main 0e20c18). Ghi script vào scripts/dev/replyai/, kết quả vào D:\TrueNest\TrueNestAssistant\.coord\replyai\results\.

KHÔNG được đọc .coord/replyai/holdout.jsonl khi viết prompt AI (bộ giữ riêng). Chỉ script chấm được nạp tệp đó lúc chạy.

1. baseline_rules.py: với mỗi ca trong holdout, gọi đúng đường code bot hiện dùng cho câu ngắn (parser + luật bổ sung thẻ trong feat_intake/db.listing_supplements, phân loại tìm thuê trong parser) mà KHÔNG ghi DB thật (dùng DB tạm). Ghi ra intent suy được (supplement/correct/conflict/renter_request/new_listing/status_update/unclear) và fields. Đánh dấu "uncertain" theo luật: không đọc ra trường nào; hoặc đọc ra giá trị khác giá trị đã có trên thẻ; hoặc câu khớp mẫu dễ nhầm (thuê tới/đến, hết hợp đồng, đã cho thuê, trống lại).
2. reply_ai.py: một hàm classify(context, text) gọi Claude Haiku 5.5 (model claude-haiku-5-5, cùng cách gọi và khoá như listing_ai.py), trả JSON {intent, fields}; prompt ngắn, output tối đa ~100 token; ghi input_tokens/output_tokens/cost theo công thức listing_ai ($2/$10 mỗi triệu). Chỉ chạy khi có cờ --yes.
3. score.py: chấm theo .coord/replyai/README.md (intent; từng trường; lỗi nặng = ghi đè trường đã có khi intent mong đợi không phải correct). Chạy 3 lần AI. In bảng: luật toàn bộ; luật trên ca "certain"; tỉ lệ ca uncertain; AI trên ca uncertain (3 lần, min/max); lai = luật khi certain + AI khi uncertain; số lỗi nặng mỗi cách; chi phí AI thật mỗi câu và tổng; độ trễ p50/p95.
Không sửa code sản phẩm. Tổng chi AI tối đa $2; vượt thì dừng.
