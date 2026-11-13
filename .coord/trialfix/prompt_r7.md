Đọc D:\TrueNest\codex_rules.md trước và làm đúng theo. Cây: D:\TrueNest\TrueNestTRF (giữ mọi thay đổi r3–r6, chưa commit). KHÔNG sửa code sản phẩm ở lượt này.

Việc duy nhất: tests/acceptance/trialfix/test_trialfix2.py còn 4 ca tham số hoá đòi câu có chữ "sửa/nhầm" ghi thẳng giá trị khác vào trường đã có giá trị. Quyết định Khanh 4/11 (sau khi viết test này): kể cả câu có chữ sửa/nhầm, trường đã có giá trị khác thì vẫn hỏi Đổi/Giữ, chưa ghi DB. Ngoại lệ duy nhất (Khanh 5/11): đã bấm nút "Đây là nội dung sửa tin" (paste:fix) thì ghi thẳng. Điều phối MỞ KHOÁ đúng 4 ca đó: đổi assert sang "hỏi Đổi/Giữ, DB chưa đổi; bấm Đổi thì giá trị mới vào DB". Ghi chú tại chỗ: "đổi theo quyết định Khanh 4/11: sửa/nhầm vẫn hỏi Đổi/Giữ". Không đổi ca nào khác.

Kiểm: tests/acceptance/trialfix (mục tiêu 0 trượt), tests/acceptance/intake2 (0 trượt), replyjoin, paste_no_photo. Chạy song song nếu có pytest-xdist: `-n 12`. Sau đó pregate: python scripts/dev/pregate.py --base 56d1b51 (cho tới 90 phút). C3 lỗi chỉ do tệp chưa theo dõi thì ghi rõ. Không commit.

Báo cáo tiếng Việt ≤ 25 dòng: số đạt/trượt từng bộ, pregate C1–C9.

BỔ SUNG (r6 đã bị điều phối dừng khi đang chạy R26 tuần tự; code r6 đã xong và đã kiểm đột biến): thay R26 tuần tự bằng MỘT lệnh song song cho cả thư mục tests: `python -m pytest tests -n 12 -q -p no:cacheprovider --deselect tests/acceptance/fwdfix/test_fwdfix_r5.py` (fwdfix_r5 đọc dữ liệu máy, đỏ cả ở base). So danh sách trượt với base 56d1b51 (worktree tạm trong C:\tmp, cũng -n 12) và báo riêng trượt MỚI. Ghi thời gian chạy của cả hai lệnh.
