"""Copy Polish 03/12 — danh muc cau chu ba trang (Landing Daisy, Landing Ember, Hoi dap, Dieu khoan).
Mot nguon cho: apply_copy.py (sua nguon dung), build_review.py (trang duyet), bao cao TRUENEST_COPY_POLISH_REPORT.md.
status: applied = da sua tren nhanh (cho Khanh duyet nguyen van truoc khi gop main); owner = can Khanh quyet, CHUA sua;
legal = can xem phap ly / phien ban dieu khoan moi, CHUA sua; keep = giu nguyen (da ra, khong can doi).
src: danh sach (tep, cu, moi, so lan) tren nguon dung; mac dinh = (f, old_vi, new_vi) va (f, old_en, new_en).
Bang chung (ev) = duong dan:dong trong repo, doc 03/12 (hai luot doc code chi doc + doc truc tiep)."""

TABS = {'daisy': 'Landing Daisy', 'ember': 'Landing Ember', 'faq': 'Câu hỏi thường gặp', 'terms': 'Điều khoản',
        'cross': 'Đối chiếu giữa các trang'}
PRIO = {'P0': 'P0 · sai nghiệp vụ/chính sách', 'P1': 'P1 · không nhất quán/khó hiểu', 'P2': 'P2 · chưa tự nhiên',
        'KEEP': 'KEEP · giữ nguyên', 'NEEDS_OWNER_DECISION': 'Cần Khanh quyết', 'LEGAL_REVIEW_REQUIRED': 'Cần xem pháp lý'}
STATUS = {'applied': 'Đã sửa trên nhánh', 'owner': 'Chờ Khanh quyết (chưa sửa)', 'legal': 'Chờ pháp lý (chưa sửa)',
          'keep': 'Giữ nguyên'}
INTRO = {
    'daisy': 'Trang giới thiệu Daisy cho môi giới. Chữ trong ảnh chụp và tin nhắn bot trong khung điện thoại là giao diện thật, không sửa ở đây.',
    'ember': 'Trang giới thiệu Ember cho người thuê. Tên nút trong ngoặc «» là tên nút thật trong ứng dụng, giữ nguyên.',
    'faq': 'Trang Câu hỏi thường gặp. Câu trả lời phải tự đủ ý, không né điều kiện bất lợi.',
    'terms': 'Trang Điều khoản sử dụng. 7 điều phí (phiên bản 2026-12-01) là văn bản môi giới đã đồng ý: không sửa, chỉ đề xuất cho phiên bản sau.',
    'cross': 'Các điểm phải khớp giữa ba trang và với cách hệ thống đang chạy (P0 A–D, P1 E–I).'}

V8, KH, LG = 'build_v8.py', 'build_kh.py', 'build_legal.py'
ITEMS = []


def it(id, tab, section, prio, status, old_vi, new_vi='', why='', ev='', f=None, old_en='', new_en='', alts=(), src=None, n=1):
    if src is None:
        src = []
        if status == 'applied' and f:
            if new_vi and new_vi != old_vi:
                src.append((f, old_vi, new_vi, n))
            if new_en and old_en and new_en != old_en:
                src.append((f, old_en, new_en, n))
    ITEMS.append(dict(id=id, tab=tab, section=section, prio=prio, status=status, old_vi=old_vi, new_vi=new_vi, old_en=old_en,
                      new_en=new_en, why=why, ev=ev, alts=list(alts), src=[list(s) for s in src]))


# ============================ LANDING DAISY ============================
it('D01', 'daisy', 'Màn đầu · tiêu đề', 'NEEDS_OWNER_DECISION', 'owner',
   'Chuyển tiếp tin. Daisy lo phần còn lại.', 'Bạn lo chốt khách. Daisy lo việc còn lại.',
   'Tiêu đề hiện chỉ nói tới bước chuyển tiếp tin, trong khi Daisy còn tìm khách, gửi căn, xếp lịch, ghi giao dịch. '
   '«lo phần còn lại» hơi hứa quá: các bước gửi khách, chọn giờ, ghi deal vẫn cần môi giới chạm xác nhận. Đây là lựa chọn thương hiệu nên để Khanh chọn.',
   'build_v8.py:526', old_en='Forward the post. Daisy does the rest.', new_en='You close the deals. Daisy handles the rest.',
   alts=['Bớt việc mỗi ngày. Thêm thời gian chốt khách.', 'Từ tin đăng đến giao dịch. Luôn có Daisy.',
         'Chuyển tiếp tin. Daisy lo phần còn lại. (giữ nguyên)'])
it('D02', 'daisy', 'Màn đầu · mô tả', 'P1', 'applied', f=V8,
   old_vi='Trợ lý Telegram cho môi giới cho thuê ở Đà Nẵng: nhập căn, tìm khách hợp, gửi trang căn đúng ngôn ngữ khách, nhắc lịch xem, ghi chốt.',
   new_vi='Trợ lý AI trên Telegram dành cho môi giới cho thuê tại Đà Nẵng: thêm căn từ tin đăng, tìm khách phù hợp, gửi trang giới thiệu căn bằng ngôn ngữ của khách, nhắc lịch xem và ghi nhận giao dịch.',
   old_en="A Telegram assistant for rental agents in Da Nang: add homes, find matching clients, send the home page in the client\\'s language, get viewing reminders, log deals.",
   new_en="An AI assistant on Telegram for rental agents in Da Nang: add homes from your posts, find matching clients, send home pages in each client\\'s language, get viewing reminders and log deals.",
   why='Câu rút gọn kiểu ghi chú (nhập căn, khách hợp, ghi chốt); chuẩn hoá thuật ngữ: thêm căn, khách phù hợp, trang giới thiệu căn, ghi nhận giao dịch. Không thêm tính năng.',
   ev='build_v8.py:528')
it('D03', 'daisy', 'Màn đầu · ghi chú tiếng Anh', 'KEEP', 'keep',
   '(chỉ bản EN) English is coming soon. The agent app is in Vietnamese for now…', why='Đúng hiện trạng: app môi giới v3 chỉ có tiếng Việt, bản en đang làm (quyết định 03/12).',
   ev='build_v8.py:531')
it('D04', 'daisy', 'Màn đầu · nút', 'KEEP', 'keep', 'Mở Daisy trên Telegram · Tôi đang tìm nhà thuê',
   why='Rõ, đúng động từ + đối tượng.', ev='build_v8.py:533')
it('D05', 'daisy', 'Quy trình · tiêu đề mục', 'P2', 'applied', f=V8,
   old_vi='Một căn, từ tin đăng tới lúc chốt.', new_vi='Một căn, từ tin đăng đến khi chốt khách.',
   why='«tới lúc chốt» thiếu đối tượng; nói rõ chốt khách.', ev='build_v8.py:537')
it('D06', 'daisy', 'Quy trình · dòng dẫn', 'P2', 'applied', f=V8,
   old_vi='Năm bước dưới đây là tin và màn hình thật của Daisy, theo đúng thứ tự.',
   new_vi='Năm bước dưới đây là tin nhắn và màn hình thực tế của Daisy, theo đúng trình tự.',
   why='«tin» dễ hiểu nhầm là tin đăng; ở đây là tin nhắn của bot.', ev='build_v8.py:538')
it('D07', 'daisy', 'Bước 1 · tiêu đề', 'P1', 'applied', f=V8,
   old_vi='Chuyển tiếp tin, Daisy nhập căn', new_vi='Chuyển tiếp tin, Daisy tạo hồ sơ căn',
   old_en='Forward a post, Daisy adds the home', new_en='Forward a post, Daisy builds the listing',
   why='Thuật ngữ «nhập căn» → tạo hồ sơ căn (Daisy đọc tin, lưu nháp, hỏi lại trường thiếu).', ev='intake/feat_intake.py:5233-5272')
it('D08', 'daisy', 'Bước 1 · mô tả', 'P1', 'applied', f=V8,
   old_vi='Tin từ Zalo, Facebook hay nhóm chat. Daisy đọc ra giá, diện tích, cọc, liên hệ; bạn xem lại rồi bấm lưu.',
   new_vi='Chuyển tiếp tin đăng từ Zalo, Facebook hoặc nhóm chat. Daisy đọc giá, diện tích, tiền cọc và liên hệ, lưu thành bản nháp; bạn kiểm tra lại rồi xác nhận. Thiếu thông tin nào, Daisy sẽ hỏi lại.',
   old_en='From Zalo, Facebook or a group chat. Daisy reads out price, size, deposit and contact; you check and save.',
   new_en='From Zalo, Facebook or a group chat. Daisy reads the price, size, deposit and contact and saves a draft; you check it and confirm. If anything is missing, Daisy asks.',
   why='Câu thiếu chủ ngữ. Code lưu nháp trước, hỏi «Đúng rồi», thiếu trường thì hỏi từng trường; chỉ đủ trường mới công khai.',
   ev='intake/feat_intake.py:5233-5272, 5056')
it('D09', 'daisy', 'Bước 2 · tiêu đề', 'P1', 'applied', f=V8,
   old_vi='Daisy tìm khách hợp', new_vi='Daisy tìm khách phù hợp', why='Thuật ngữ: khách hợp → khách phù hợp.', ev='build_v8.py:457')
it('D10', 'daisy', 'Bước 2 · mô tả', 'P2', 'applied', f=V8,
   old_vi='Vừa lưu căn, Daisy so với nhu cầu khách của bạn, nói rõ khớp ở điểm nào, rồi soạn sẵn tin cho khách bằng ngôn ngữ của khách.',
   new_vi='Ngay khi căn được lưu, Daisy đối chiếu với nhu cầu của các khách bạn đang quản lý, nêu rõ căn phù hợp ở điểm nào và soạn sẵn tin nhắn bằng ngôn ngữ của từng khách.',
   why='Đúng gói Miễn phí: đối chiếu khớp ngay sau khi lưu (auto_match) là Free; chỉ thông báo đẩy về căn mới khớp mới là Premium.',
   ev='db/gate.py:40-52')
it('D11', 'daisy', 'Bước 3 · tiêu đề + mô tả', 'P1', 'applied', f=V8,
   old_vi='Bạn chép tin gửi qua Zalo hay WhatsApp. Khách mở link thấy trang căn có ảnh, giá và liên hệ của bạn.',
   new_vi='Bạn sao chép tin nhắn và gửi qua Zalo hoặc WhatsApp. Khách mở đường dẫn sẽ thấy trang giới thiệu căn với ảnh, giá và thông tin liên hệ của bạn.',
   why='Thuật ngữ: chép tin → sao chép tin nhắn, link → đường dẫn, trang căn → trang giới thiệu căn.', ev='webapp/share.py:693-707',
   src=[(V8, "L('Khách nhận trang căn', 'The client gets the home page')", "L('Gửi trang giới thiệu căn cho khách', 'Send the home page to the client')", 1),
        (V8, 'Bạn chép tin gửi qua Zalo hay WhatsApp. Khách mở link thấy trang căn có ảnh, giá và liên hệ của bạn.',
         'Bạn sao chép tin nhắn và gửi qua Zalo hoặc WhatsApp. Khách mở đường dẫn sẽ thấy trang giới thiệu căn với ảnh, giá và thông tin liên hệ của bạn.', 1)])
it('D12', 'daisy', 'Bước 4 · tiêu đề + mô tả', 'P2', 'applied', f=V8,
   old_vi='Khách đặt lịch, bạn chạm chọn giờ · Khách bấm đặt lịch ngay trên trang căn, chọn ngày và buổi. Daisy báo bạn kèm sẵn các giờ trong buổi đó; chạm một giờ là xác nhận.',
   new_vi='Khách đặt lịch, bạn xác nhận giờ xem · Khách đặt lịch ngay trên trang giới thiệu căn, chọn ngày và buổi. Daisy báo cho bạn kèm các khung giờ trong buổi đó; bạn chỉ cần chạm một giờ để xác nhận.',
   why='Tiêu đề theo đề bài; câu tự nhiên hơn, không đổi luồng.', ev='build_v8.py:268-284 (tin thật feat_notify.build_booking_message)',
   src=[(V8, "L('Khách đặt lịch, bạn chạm chọn giờ', 'The client books, you tap a time')", "L('Khách đặt lịch, bạn xác nhận giờ xem', 'The client books, you confirm a time')", 1),
        (V8, 'Khách bấm đặt lịch ngay trên trang căn, chọn ngày và buổi. Daisy báo bạn kèm sẵn các giờ trong buổi đó; chạm một giờ là xác nhận.',
         'Khách đặt lịch ngay trên trang giới thiệu căn, chọn ngày và buổi. Daisy báo cho bạn kèm các khung giờ trong buổi đó; bạn chỉ cần chạm một giờ để xác nhận.', 1)])
it('D13', 'daisy', 'Bước 5 · tiêu đề + mô tả', 'P1', 'applied', f=V8,
   old_vi='Nhắc lịch, hỏi kết quả, ghi chốt · 30 phút trước buổi xem Daisy nhắc đủ tên, số, căn nào. Xem xong Daisy hỏi khách thấy sao, một chạm là ghi. Khách chốt thì bấm Ghi deal trong buổi xem, gõ hoa hồng là xong.',
   new_vi='Nhắc lịch và ghi nhận giao dịch · 30 phút trước buổi xem, Daisy nhắc bạn tên khách, số điện thoại và căn sẽ xem. Sau buổi xem, Daisy hỏi bạn khách phản hồi thế nào; một chạm là ghi lại. Khi khách chốt, bạn bấm «Ghi deal» trong buổi xem và nhập hoa hồng.',
   old_en='Afterwards it asks how it went; one tap logs it.', new_en='Afterwards it asks you how the client felt; one tap logs it.',
   why='«Daisy hỏi khách thấy sao» dễ hiểu là Daisy nhắn khách; thật ra Daisy hỏi môi giới (tin hỏi sau buổi xem gửi môi giới). «Ghi deal» là tên nút thật, giữ nguyên trong ngoặc.',
   ev='build_v8.py:285-302 (frv._feedback_text, nút 👍 Khách thích)',
   src=[(V8, "L('Nhắc lịch, hỏi kết quả, ghi chốt', 'Reminder, outcome, deal')", "L('Nhắc lịch và ghi nhận giao dịch', 'Reminders and deal logging')", 1),
        (V8, '30 phút trước buổi xem Daisy nhắc đủ tên, số, căn nào. Xem xong Daisy hỏi khách thấy sao, một chạm là ghi. Khách chốt thì bấm Ghi deal trong buổi xem, gõ hoa hồng là xong.',
         '30 phút trước buổi xem, Daisy nhắc bạn tên khách, số điện thoại và căn sẽ xem. Sau buổi xem, Daisy hỏi bạn khách phản hồi thế nào; một chạm là ghi lại. Khi khách chốt, bạn bấm «Ghi deal» trong buổi xem và nhập hoa hồng.', 1),
        (V8, 'Afterwards it asks how it went; one tap logs it.', 'Afterwards it asks you how the client felt; one tap logs it.', 1)])
it('D14', 'daisy', 'Tính năng khác · tiêu đề mục', 'P1', 'applied', f=V8,
   old_vi='Và những việc nhỏ, cũng tự động.', new_vi='Daisy còn hỗ trợ bạn những việc này.',
   old_en='And the small jobs, handled too.', new_en='Daisy also helps with these.',
   why='Đề bài: không gọi là «những việc nhỏ». «cũng tự động» hứa quá: cập nhật căn trùng, chọn đề xuất liên môi giới đều cần môi giới chạm.',
   ev='build_v8.py:542')
it('D15', 'daisy', 'Tab · Căn trùng', 'P1', 'applied', f=V8,
   old_vi="'Căn trùng', 'Chuyển tiếp lại căn đã có: Daisy chỉ ra giá, ảnh nào đổi, bạn chọn cập nhật hay tạo mới.'",
   new_vi="'Phát hiện căn trùng', 'Khi bạn chuyển tiếp lại một căn đã có, Daisy chỉ ra giá và ảnh nào đã thay đổi để bạn chọn cập nhật căn cũ hay tạo căn mới.'",
   old_en="'Duplicates'", new_en="'Duplicate detection'",
   why='Tên tính năng theo đề bài; câu đủ chủ ngữ. Tính năng không có cổng gói (Free).', ev='intake/feat_intake.py:5047-5053')
it('D16', 'daisy', 'Tab · Liên môi giới', 'P0', 'applied', f=V8,
   old_vi="'Liên môi giới', 'Đăng nhu cầu không lộ khách; môi giới có căn khớp đề xuất, bạn chọn trong app.'",
   new_vi="'Kết nối liên môi giới', 'Đăng nhu cầu tìm căn mà không lộ thông tin khách; môi giới có căn phù hợp gửi đề xuất, bạn chọn trong ứng dụng. Tính năng của gói Premium.'",
   old_en="'Agent network', 'Post a need without revealing the client; agents with a match propose, you pick in the app.'",
   new_en="'Agent network', 'Post a need without revealing the client; agents with a match propose, you pick in the app. A Premium feature.'",
   why='Trang không nói đây là tính năng Premium; code chặn đăng yêu cầu liên môi giới với gói Miễn phí. Bỏ sót điều kiện → P0.',
   ev='db/gate.py:40-52 (broadcast), db/matching.py:889')
it('D17', 'daisy', 'Tab · Tin cũ', 'P0', 'applied', f=V8,
   old_vi="'Tin cũ', 'Quá 14 ngày Daisy nhắc cập nhật; quá 60 ngày chưa xác nhận thì không gửi khách.'",
   new_vi="'Nhắc cập nhật tin đăng', 'Sau 14 ngày, Daisy nhắc bạn xác nhận căn còn trống. Căn quá 60 ngày chưa xác nhận sẽ không còn được gợi ý khi gửi khách.'",
   old_en="'Old listings', 'After 14 days Daisy asks for an update; unconfirmed for 60 days, it is not sent to clients.'",
   new_en="'Listing refresh reminders', 'After 14 days Daisy asks you to confirm the home is still available. After 60 days unconfirmed, it is no longer suggested when you send to clients.'",
   why='«không gửi khách» là tuyệt đối; code chỉ ẩn khỏi gợi ý khi gửi, môi giới vẫn bật «Hiện cả căn cũ» để gửi được.',
   ev='db/today.py:16, db/matching.py:41, db/send_rules.py:214,235')
it('D18', 'daisy', 'Tab · Quản lý căn / khách', 'P2', 'applied', f=V8,
   old_vi="Mọi căn trong một danh sách: lọc còn trống, sắp trống; chạm một căn là thấy giá, liên hệ, khách hợp. · Danh sách khách kèm nhu cầu, lịch hẹn, trạng thái; chạm một khách là thấy ngân sách và căn đã gửi.",
   new_vi="Toàn bộ căn trong một danh sách, lọc theo còn trống hoặc sắp trống; chạm vào một căn để xem giá, liên hệ và khách phù hợp. · Danh sách khách kèm nhu cầu, lịch hẹn và trạng thái; chạm vào một khách để xem ngân sách và các căn đã gửi.",
   why='Câu kiểu ghi chú; thuật ngữ khách hợp → khách phù hợp.', ev='build_v8.py:483-486',
   src=[(V8, 'Mọi căn trong một danh sách: lọc còn trống, sắp trống; chạm một căn là thấy giá, liên hệ, khách hợp.',
         'Toàn bộ căn trong một danh sách, lọc theo còn trống hoặc sắp trống; chạm vào một căn để xem giá, liên hệ và khách phù hợp.', 1),
        (V8, 'Danh sách khách kèm nhu cầu, lịch hẹn, trạng thái; chạm một khách là thấy ngân sách và căn đã gửi.',
         'Danh sách khách kèm nhu cầu, lịch hẹn và trạng thái; chạm vào một khách để xem ngân sách và các căn đã gửi.', 1)])
it('D19', 'daisy', 'Dòng · Chấm điểm tin', 'P2', 'applied', f=V8,
   old_vi="'Chấm điểm tin', 'Điểm 0–100 và mục còn thiếu cho từng căn.'",
   new_vi="'Đánh giá chất lượng tin đăng', 'Mỗi căn có điểm từ 0 đến 100 kèm danh sách thông tin còn thiếu.'",
   why='Tên tính năng theo đề bài; câu đủ ý. Không có cổng gói (Free).', ev='core/schema.py:256')
it('D20', 'daisy', 'Dòng · Bài đăng 5 ngôn ngữ', 'P0', 'applied', f=V8,
   old_vi="'Bài đăng 5 ngôn ngữ', 'Việt, Anh, Trung, Hàn, Nga, chép đi đăng.'",
   new_vi="'Soạn tin đa ngôn ngữ', 'Daisy viết bài đăng tiếng Việt và tiếng Anh để bạn sao chép và đăng; gói Premium thêm tiếng Trung, Hàn và Nga.'",
   old_en="'Posts in 5 languages', 'Vietnamese, English, Chinese, Korean, Russian.'",
   new_en="'Multilingual posts', 'Vietnamese and English posts to copy and share; Premium adds Chinese, Korean and Russian.'",
   why='Trang ngầm hứa cả 5 ngôn ngữ cho mọi môi giới; code chặn tiếng Hàn, Trung, Nga ở gói Miễn phí.',
   ev='listings/listing_rules.py:1834-1836, db/gate.py:40-52 (fb_multilang)')
it('D21', 'daisy', 'Dòng · Daisy trong nhóm', 'P2', 'applied', f=V8,
   old_vi="'Daisy trong nhóm', 'Tin đăng trong nhóm vào thẳng kho người đăng.'",
   new_vi="'Daisy trong nhóm chat', 'Tin đăng trong nhóm Telegram được lưu vào kho căn của chính người đăng; Daisy chỉ nhắn riêng, không nói trong nhóm.'",
   old_en="'Daisy in groups', 'Posts in a group go into the poster\\'s stock.'",
   new_en="'Daisy in group chats', 'Posts in a Telegram group go into the poster\\'s own homes; Daisy replies privately, never in the group.'",
   why='Câu rút gọn; thêm điều người dùng cần biết (Daisy không nói trong nhóm).', ev='core/group_intake.py:1-20')
it('D22', 'daisy', 'Số liệu · tiêu đề + dòng dẫn', 'P1', 'applied', f=V8,
   old_vi='Số liệu của bạn, gọn trong một màn. · Mở Dashboard từ trang chính của Daisy. Xem theo hôm nay, 7 ngày hoặc 30 ngày.',
   new_vi='Tổng quan hoạt động, gọn trong một màn hình. · Mở Dashboard từ trang chính của Daisy để xem số liệu hôm nay, 7 ngày hoặc 30 ngày qua.',
   why='«Màn» → màn hình. Giữ chữ Dashboard vì đó là tên dòng thật trên trang chính của app.', ev='webapp/static/v3/pages-hub.js:187,230',
   src=[(V8, "L('Số liệu của bạn, gọn trong một màn.', 'Your numbers, on one screen.', 'h2')",
         "L('Tổng quan hoạt động, gọn trong một màn hình.', 'Your activity at a glance, on one screen.', 'h2')", 1),
        (V8, "L('Mở Dashboard từ trang chính của Daisy. Xem theo hôm nay, 7 ngày hoặc 30 ngày.',",
         "L('Mở Dashboard từ trang chính của Daisy để xem số liệu hôm nay, 7 ngày hoặc 30 ngày qua.',", 1)])
it('D23', 'daisy', 'Số liệu · ba dòng', 'P1', 'applied', f=V8,
   old_vi='Bốn ô số liệu · Trạng thái căn · Lịch xem (mô tả cấu trúc giao diện)',
   new_vi='Tổng quan hoạt động · Tình trạng nguồn căn · Lịch xem (mô tả giá trị)',
   why='Đề bài: mô tả giá trị thay vì cấu trúc UI.', ev='webapp/static/v3/pages-hub.js:215-218',
   src=[(V8, "('orange', 'Bốn ô số liệu', 'Căn đang đăng, khách cần căn, lịch xem, hoa hồng đã chốt; mỗi ô có số tăng thêm và đường xu hướng.',\n         'Four tiles',",
         "('orange', 'Tổng quan hoạt động', 'Số căn đang đăng, khách cần căn, lịch xem và hoa hồng đã chốt, kèm mức thay đổi và đường xu hướng.',\n         'Activity overview',", 1),
        (V8, "('green', 'Trạng thái căn', 'Bao nhiêu căn còn trống, đang chốt, đã thuê, trên một vòng.',\n         'Home status',",
         "('green', 'Tình trạng nguồn căn', 'Số căn còn trống, đang chốt và đã cho thuê, thể hiện trên một biểu đồ vòng.',\n         'Listing status',", 1),
        (V8, "'Các buổi xem hôm nay và số buổi từng ngày trong 7 ngày tới.'", "'Các buổi xem hôm nay và số buổi xem mỗi ngày trong 7 ngày tới.'", 1)])
it('D24', 'daisy', 'Số liệu · ghi chú ảnh', 'P1', 'applied', f=V8,
   old_vi='Màn hình thật của mini app, số liệu của tài khoản mẫu.', new_vi='Giao diện thực tế của ứng dụng với dữ liệu minh họa.',
   old_en='Real mini app screen, sample account data.', new_en='Actual app screen with sample data.',
   why='Theo đề bài; tránh hiểu «tài khoản mẫu» là tài khoản thật của ai đó.', ev='build_v8.py:559')
it('D25', 'daisy', 'Ember · mô tả', 'P1', 'applied', f=V8,
   old_vi='Ember là trợ lý của người thuê: nói nhu cầu một lần bằng ngôn ngữ của bạn, nhận đề xuất từ các môi giới có căn khớp, so sánh và đặt lịch xem ngay trong app.',
   new_vi='Ember là trợ lý dành cho người thuê nhà: chia sẻ nhu cầu một lần bằng ngôn ngữ của bạn, nhận đề xuất từ các môi giới có căn phù hợp, so sánh và đặt lịch xem nhà ngay trong ứng dụng.',
   why='Thuật ngữ: căn khớp → căn phù hợp, app → ứng dụng.', ev='build_v8.py:566')
it('D26', 'daisy', 'Ember · trạng thái', 'P1', 'applied', f=V8,
   old_vi='Giai đoạn này TrueNest chỉ mời môi giới. Ember sẽ mở cho người thuê sau.',
   new_vi='Hiện TrueNest chỉ dành cho môi giới được mời; Ember chưa mở cho người thuê.',
   old_en='For now TrueNest is open to invited agents only. Ember opens to renters later.',
   new_en='For now TrueNest is for invited agents only; Ember is not yet open to renters.',
   why='«sẽ mở sau» là lời hứa không có mốc; nói đúng trạng thái hiện tại. Câu này lặp ở trang Ember (2 chỗ) nên sửa cả ba.',
   ev='renter/ không có cờ mở/đóng bot khách — trạng thái theo quyết định 02/12', n=1,
   src=[(V8, 'Giai đoạn này TrueNest chỉ mời môi giới. Ember sẽ mở cho người thuê sau.',
         'Hiện TrueNest chỉ dành cho môi giới được mời; Ember chưa mở cho người thuê.', 1),
        (V8, 'For now TrueNest is open to invited agents only. Ember opens to renters later.',
         'For now TrueNest is for invited agents only; Ember is not yet open to renters.', 1)])
it('D27', 'daisy', 'Ember · nhãn «Sắp ra mắt» + chân trang', 'NEEDS_OWNER_DECISION', 'owner',
   'Sắp ra mắt · Ember (sắp ra mắt)', 'Chưa mở cho người thuê · Ember (chưa mở)',
   'Đề bài: không dùng «sắp» nếu chưa có kế hoạch xác định. Code không có mốc mở Ember. Khanh chọn: giữ «Sắp ra mắt» (nếu đã có kế hoạch) hay đổi.',
   'build_v8.py:564, 575; build_kh.py:180, 219', alts=['Đang thử nghiệm · Ember (đang thử nghiệm)', 'Sắp ra mắt · Ember (sắp ra mắt) (giữ nguyên)'])
it('D28', 'daisy', 'Ember · nút', 'P2', 'applied', f=V8,
   old_vi='Xem Ember làm gì cho người thuê', new_vi='Tìm hiểu Ember dành cho người thuê',
   why='Tự nhiên hơn.', ev='build_v8.py:570')
it('D29', 'daisy', 'Đầu trang / chân trang / tiêu đề tab', 'KEEP', 'keep', 'Mở Daisy · English · Nền tối · Daisy · Điều khoản · Câu hỏi thường gặp · Đà Nẵng, 2026',
   why='Ngắn, rõ, thống nhất ba trang.', ev='build_v8.py:520-523, 574-576')

# ============================ LANDING EMBER ============================
it('E01', 'ember', 'Màn đầu · tiêu đề', 'NEEDS_OWNER_DECISION', 'owner',
   'Nói một lần. Ember tìm căn.', 'Một lần chia sẻ. Nhiều lựa chọn phù hợp.',
   '«Ember tìm căn» tạo cảm giác Ember tự đi tìm và chắc chắn có căn; thật ra Ember kết nối với môi giới có căn phù hợp. Hướng đề bài đã gợi ý; là lựa chọn thương hiệu nên để Khanh chọn.',
   'build_kh.py:188', old_en='Say it once. Ember finds the home.', new_en='Share once. Get matching options.',
   alts=['Nói một lần. Nhiều môi giới gửi căn cho bạn.', 'Nói một lần. Ember tìm căn. (giữ nguyên)'])
it('E02', 'ember', 'Màn đầu · mô tả', 'P1', 'applied', f=KH,
   old_vi='Trợ lý Telegram cho người thuê nhà ở Đà Nẵng: nói nhu cầu bằng ngôn ngữ của bạn, nhận đề xuất từ các môi giới có căn khớp, so sánh, đặt lịch xem và được nhắc trước mỗi buổi.',
   new_vi='Không cần lặp lại nhu cầu với từng môi giới. Ember giúp bạn kết nối với những môi giới có căn phù hợp, so sánh các lựa chọn và sắp xếp lịch xem nhà.',
   old_en='A Telegram assistant for people renting in Da Nang: say what you need in your language, get offers from agents with matching homes, compare, book viewings and get reminders.',
   new_en='No need to repeat yourself to every agent. Ember connects you with agents who have matching homes, helps you compare options and arranges viewings.',
   why='Theo hướng đề bài: nói nỗi khó của người thuê (lặp lại nhu cầu), không hứa chắc tìm được nhà.', ev='build_kh.py:190')
it('E03', 'ember', 'Màn đầu · trạng thái', 'P1', 'applied', f=KH,
   old_vi='Giai đoạn này TrueNest chỉ mời môi giới. Ember sẽ mở cho người thuê sau.',
   new_vi='Hiện TrueNest chỉ dành cho môi giới được mời; Ember chưa mở cho người thuê.',
   old_en='For now TrueNest is open to invited agents only. Ember opens to renters later.',
   new_en='For now TrueNest is for invited agents only; Ember is not yet open to renters.',
   why='Như D26 (cùng câu).', ev='build_kh.py:192')
it('E04', 'ember', 'Màn đầu · nút', 'P2', 'applied', f=KH,
   old_vi="L('Xem Ember làm gì', 'See what Ember does')", new_vi="L('Xem cách Ember hoạt động', 'See how Ember works')",
   why='Tự nhiên hơn.', ev='build_kh.py:195')
it('E05', 'ember', 'Quy trình · tiêu đề + dòng dẫn', 'P2', 'applied', f=KH,
   old_vi='Một nhu cầu, từ tin đầu tiên tới lúc chọn được nhà. · …Nút Mini app trên mỗi điện thoại mở màn tương ứng.',
   new_vi='Một nhu cầu, từ tin nhắn đầu tiên đến khi chọn được nhà. · …Nút «Mini app» trên mỗi điện thoại mở màn hình tương ứng.',
   why='«tin» → tin nhắn, «màn» → màn hình.', ev='build_kh.py:199-201',
   src=[(KH, 'Một nhu cầu, từ tin đầu tiên tới lúc chọn được nhà.', 'Một nhu cầu, từ tin nhắn đầu tiên đến khi chọn được nhà.', 1),
        (KH, 'Sáu bước dưới đây là tin và màn hình thật của Ember, theo đúng thứ tự. Nút Mini app trên mỗi điện thoại mở màn tương ứng.',
         'Sáu bước dưới đây là tin nhắn và màn hình thực tế của Ember, theo đúng trình tự. Nút «Mini app» trên mỗi điện thoại mở màn hình tương ứng.', 1)])
it('E06', 'ember', 'Bước 1', 'P1', 'applied', f=KH,
   old_vi='Chọn ngôn ngữ, nói nhu cầu một lần · Ember nói 5 thứ tiếng: Việt, Anh, Nga, Trung, Hàn. Bạn viết nhu cầu trong một tin (hoặc trả lời từng câu hỏi); Ember đọc ra ngân sách, số phòng, khu vực, ngày vào ở rồi hỏi lại để bạn xác nhận. Sửa sau trong mini app.',
   new_vi='Chia sẻ nhu cầu tìm nhà · Ember hỗ trợ 5 ngôn ngữ: Việt, Anh, Nga, Trung và Hàn. Bạn mô tả nhu cầu trong một tin nhắn hoặc trả lời lần lượt từng câu hỏi; Ember ghi nhận ngân sách, số phòng ngủ, khu vực, ngày chuyển vào và gửi lại để bạn xác nhận. Bạn có thể chỉnh sửa sau trong mini app.',
   why='Tên bước theo đề bài; câu cuối thiếu chủ ngữ; thuật ngữ ngày vào ở → ngày chuyển vào.', ev='renter/renter_rules.py:18',
   src=[(KH, "L('Chọn ngôn ngữ, nói nhu cầu một lần', 'Pick a language, say what you need once')", "L('Chia sẻ nhu cầu tìm nhà', 'Share what you are looking for')", 1),
        (KH, 'Ember nói 5 thứ tiếng: Việt, Anh, Nga, Trung, Hàn. Bạn viết nhu cầu trong một tin (hoặc trả lời từng câu hỏi); Ember đọc ra ngân sách, số phòng, khu vực, ngày vào ở rồi hỏi lại để bạn xác nhận. Sửa sau trong mini app.',
         'Ember hỗ trợ 5 ngôn ngữ: Việt, Anh, Nga, Trung và Hàn. Bạn mô tả nhu cầu trong một tin nhắn hoặc trả lời lần lượt từng câu hỏi; Ember ghi nhận ngân sách, số phòng ngủ, khu vực, ngày chuyển vào và gửi lại để bạn xác nhận. Bạn có thể chỉnh sửa sau trong mini app.', 1)])
it('E07', 'ember', 'Bước 2', 'P0', 'applied', f=KH,
   old_vi='Môi giới có căn khớp gửi đề xuất · Nhu cầu đi tới tối đa 5 môi giới có căn hợp. Ember báo khi có đề xuất; …',
   new_vi='Nhận đề xuất căn phù hợp · Ember gửi nhu cầu của bạn, không kèm thông tin liên hệ, tới các môi giới có căn phù hợp và báo cho bạn khi có đề xuất. …',
   old_en='Your need goes to up to 5 agents with matching homes.', new_en='Ember sends your need, without your contact details, to agents with matching homes.',
   why='«tối đa 5 môi giới» không phải trần cứng: 5 là mỗi vòng mời (cài đặt chỉnh được), có nhiều vòng, và khi khách tự hỏi căn thì không giới hạn. Bỏ con số, nói điều người thuê cần biết: nhu cầu đi mà không kèm liên hệ.',
   ev='db/settings.py:143 LEAD_BROKERS_PER_ROUND, db/renter_owner.py:61,70-71, renter/renter_stock.py:361-362, renter/renter_schedule.py:128-131',
   src=[(KH, "L('Môi giới có căn khớp gửi đề xuất', 'Agents with matching homes send offers')", "L('Nhận đề xuất căn phù hợp', 'Get offers that match')", 1),
        (KH, 'Nhu cầu đi tới tối đa 5 môi giới có căn hợp. Ember báo khi có đề xuất; trong app bạn xem danh sách, so sánh giá, diện tích, cọc, thú cưng cạnh nhau, mở một căn và chạm “Chọn căn này”. Về danh sách, chạm “Đặt lịch xem” để sang chọn giờ. Số điện thoại hai bên vẫn ẩn ở bước này.',
         'Ember gửi nhu cầu của bạn, không kèm thông tin liên hệ, tới các môi giới có căn phù hợp và báo cho bạn khi có đề xuất. Trong mini app, bạn so sánh giá, diện tích, tiền cọc và chính sách thú cưng cạnh nhau, mở từng căn và chạm «Chọn căn này», rồi quay lại danh sách và chạm «Đặt lịch xem» để chọn giờ. Ở bước này, số điện thoại của cả hai bên vẫn được ẩn.', 1),
        (KH, 'Your need goes to up to 5 agents with matching homes. Ember tells you when offers arrive;',
         'Ember sends your need, without your contact details, to agents with matching homes and tells you when offers arrive;', 1)])
it('E08', 'ember', 'Bước 3', 'P0', 'applied', f=KH,
   old_vi='Chọn giờ rảnh, môi giới chốt một giờ · …chạm “Xem lịch” để mở Lịch đã đặt.',
   new_vi='Chọn thời gian xem nhà · …chạm «Xem lịch» để mở lịch đã đặt. Đến lúc này, môi giới mới nhận được số điện thoại của bạn.',
   old_en='…tap “View schedule” to open your booking.', new_en='…tap “View schedule” to open your booking. Only now does the agent receive your number.',
   why='Đề bài P0-A: nói rõ sự kiện mở số. Code: gửi giờ rảnh chỉ tạo lời mời chờ, số chỉ mở khi môi giới xác nhận giờ (contact_released_at).',
   ev='renter/renter_schedule.py:536-545, 961, 1021-1024',
   src=[(KH, "L('Chọn giờ rảnh, môi giới chốt một giờ', 'Pick your free times, the agent confirms one')", "L('Chọn thời gian xem nhà', 'Pick times to view')", 1),
        (KH, 'Trên màn chọn giờ, đánh dấu mọi giờ bạn rảnh (cả buổi hoặc từng giờ) rồi chạm “Gửi giờ rảnh”. Ember báo ngay đã gửi bao nhiêu giờ tới mấy môi giới, kèm nút “Sửa giờ rảnh” nếu muốn đổi. Khi môi giới chốt một giờ, Ember báo “Lịch xem đã được chốt” kèm tên, số của môi giới và căn sẽ xem; chạm “Xem lịch” để mở Lịch đã đặt.',
         'Trên màn hình chọn giờ, bạn đánh dấu tất cả khung giờ rảnh (cả buổi hoặc từng giờ) rồi chạm «Gửi giờ rảnh». Ember xác nhận ngay số khung giờ đã gửi và số môi giới nhận được, kèm nút «Sửa giờ rảnh» nếu bạn muốn thay đổi. Khi môi giới chốt một giờ, Ember báo «Lịch xem đã được chốt» kèm tên, số điện thoại của môi giới và căn sẽ xem; chạm «Xem lịch» để mở lịch đã đặt. Đến lúc này, môi giới mới nhận được số điện thoại của bạn.', 1),
        (KH, 'tap “View schedule” to open your booking.', 'tap “View schedule” to open your booking. Only now does the agent receive your number.', 1)])
it('E09', 'ember', 'Bước 4', 'P1', 'applied', f=KH,
   old_vi='Nhắc tối hôm trước và 30 phút trước · 20:00 tối hôm trước Ember gửi lịch ngày mai kèm 7 câu nên hỏi tại chỗ. 30 phút trước buổi xem, 4 điều cần nhớ để không mất cọc oan.',
   new_vi='Nhắc lịch và chuẩn bị trước buổi xem · Lúc 20:00 tối hôm trước, Ember gửi lịch xem ngày mai kèm 7 câu nên hỏi khi xem nhà. 30 phút trước buổi xem, Ember nhắc 4 điều cần lưu ý để tránh rủi ro mất tiền cọc.',
   why='Câu thứ hai thiếu chủ ngữ; «mất cọc oan» là khẩu ngữ. Giờ 20:00 và 7 câu đã kiểm; thời điểm gửi tin 30 phút chưa tìm thấy chỗ hẹn giờ (chỉ thấy câu chữ).',
   ev='renter/renter_prep.py:34-37, renter/renter_text.py:69-70, 833-839, 872',
   src=[(KH, "L('Nhắc tối hôm trước và 30 phút trước', 'Reminders the evening before and 30 minutes before')",
         "L('Nhắc lịch và chuẩn bị trước buổi xem', 'Reminders and getting ready')", 1),
        (KH, '20:00 tối hôm trước Ember gửi lịch ngày mai kèm 7 câu nên hỏi tại chỗ. 30 phút trước buổi xem, 4 điều cần nhớ để không mất cọc oan.',
         'Lúc 20:00 tối hôm trước, Ember gửi lịch xem ngày mai kèm 7 câu nên hỏi khi xem nhà. 30 phút trước buổi xem, Ember nhắc 4 điều cần lưu ý để tránh rủi ro mất tiền cọc.', 1)])
it('E10', 'ember', 'Bước 5', 'P2', 'applied', f=KH,
   old_vi='Xem xong, mỗi căn một chạm · Một giờ sau giờ xem Ember hỏi bạn thấy từng căn thế nào: Ưng, Không ưng, Có thể chốt hay Không xem được. Thêm chi tiết nếu muốn.',
   new_vi='Đánh giá sau mỗi buổi xem · Một giờ sau buổi xem, Ember hỏi cảm nhận của bạn về từng căn: Ưng, Không ưng, Có thể chốt hoặc Không xem được. Bạn có thể ghi thêm chi tiết nếu muốn.',
   why='Giữ đúng tên nút Ưng / Không ưng / Có thể chốt / Không xem được; câu cuối thiếu chủ ngữ.', ev='renter/renter_debrief.py:16, 87',
   src=[(KH, "L('Xem xong, mỗi căn một chạm', 'After the viewing, one tap per home')", "L('Đánh giá sau mỗi buổi xem', 'Rate each viewing')", 1),
        (KH, 'Một giờ sau giờ xem Ember hỏi bạn thấy từng căn thế nào: Ưng, Không ưng, Có thể chốt hay Không xem được. Thêm chi tiết nếu muốn.',
         'Một giờ sau buổi xem, Ember hỏi cảm nhận của bạn về từng căn: Ưng, Không ưng, Có thể chốt hoặc Không xem được. Bạn có thể ghi thêm chi tiết nếu muốn.', 1)])
it('E11', 'ember', 'Bước 6', 'P2', 'applied', f=KH,
   old_vi='Lịch đổi, nhu cầu kết thúc · Lịch bị huỷ thì Ember báo ngay và mở lại chỗ chọn giờ. …',
   new_vi='Linh hoạt thay đổi kế hoạch · Nếu lịch xem bị hủy, Ember báo ngay và cho bạn chọn lại giờ. …',
   why='Tên bước theo đề bài; câu tự nhiên hơn.', ev='build_kh.py:121 (tin thật cancelled/keep_ask)',
   src=[(KH, "L('Lịch đổi, nhu cầu kết thúc', 'Plans change, the request ends')", "L('Linh hoạt thay đổi kế hoạch', 'Plans can change')", 1),
        (KH, 'Lịch bị huỷ thì Ember báo ngay và mở lại chỗ chọn giờ. Khi nhu cầu kết thúc, bạn chọn giữ danh sách căn đã ưng để xem lại. Mọi thứ nằm ở trang chính của bạn trong mini app.',
         'Nếu lịch xem bị hủy, Ember báo ngay và cho bạn chọn lại giờ. Khi nhu cầu kết thúc, bạn có thể giữ lại danh sách căn đã ưng để xem sau. Mọi thông tin đều nằm ở trang chính của bạn trong mini app.', 1)])
it('E12', 'ember', 'Điều nhỏ · tiêu đề mục', 'P1', 'applied', f=KH,
   old_vi='Và vài điều nhỏ, cũng quan trọng.', new_vi='Những điều giúp bạn yên tâm hơn.',
   old_en='And a few small things that matter.', new_en='Things that give you peace of mind.',
   why='Đề bài: không gọi là «điều nhỏ»; tiêu đề nói lợi ích.', ev='build_kh.py:205')
it('E13', 'ember', 'Dòng · Sửa nhu cầu', 'P1', 'applied', f=KH,
   old_vi="'Sửa nhu cầu trong app', 'Ngân sách, số phòng, khu vực, ngày vào ở; mỗi nhu cầu có số lượt sửa và hạn rõ ràng.'",
   new_vi="'Linh hoạt điều chỉnh nhu cầu', 'Chỉnh ngân sách, số phòng, khu vực và ngày chuyển vào ngay trong ứng dụng; mỗi nhu cầu hiển thị số lượt sửa còn lại và thời hạn.'",
   why='Tên theo đề bài. Không ghi con số (3 lượt, 7 ngày) vì là cài đặt chỉnh được.', ev='db/settings.py:137,141; renter/renter_request_view.py:68-77')
it('E14', 'ember', 'Dòng · Giữ kín số', 'P0', 'applied', f=KH,
   old_vi="'Số của bạn được giữ kín', 'Môi giới chỉ thấy liên hệ của bạn khi bạn đặt lịch; trang Riêng tư cho biết ai đang có số của bạn.'",
   new_vi="'Bảo vệ thông tin cá nhân', 'Môi giới chỉ nhận được số điện thoại của bạn khi đã xác nhận giờ xem; trang Riêng tư cho biết những ai đang có số của bạn.'",
   old_en="'Your number stays private', 'Agents see your contact only once you book; the Privacy page shows who has your number.'",
   new_en="'Your details stay private', 'Agents get your number only after they confirm a viewing time; the Privacy page shows who has your number.'",
   why='«khi bạn đặt lịch» sai sự kiện: số mở khi môi giới xác nhận giờ, không phải khi khách gửi giờ. Câu trong app cũng nói vậy. Gộp ý «Quản lý thông tin liên hệ đã chia sẻ» (trang /me/privacy có thật).',
   ev='renter/renter_schedule.py:1021-1024, renter/renter_text.py:613, webapp/static/v3/pages-r3-me.js:141-185')
it('E15', 'ember', 'Dòng · Căn đã ưng', 'P2', 'applied', f=KH,
   old_vi="'Căn đã ưng, lịch sử', 'Căn đã ưng giữ lại sau khi nhu cầu kết thúc; lịch sử các buổi đã xem và cảm nhận của bạn.'",
   new_vi="'Lưu căn yêu thích và lịch sử xem', 'Căn đã ưng được giữ lại sau khi nhu cầu kết thúc, cùng lịch sử các buổi đã xem và cảm nhận của bạn.'",
   why='Tên theo đề bài.', ev='build_kh.py:165')
it('E16', 'ember', 'Ghi chú ảnh', 'P2', 'applied', f=KH,
   old_vi='Màn hình và tin nhắn thật của bản thử, dữ liệu mẫu (môi giới và căn không có thật).',
   new_vi='Giao diện và tin nhắn thực tế của bản thử nghiệm, dùng dữ liệu minh họa (môi giới và căn không có thật).',
   why='Đồng bộ với ghi chú trang Daisy.', ev='build_kh.py:207')
it('E17', 'ember', 'Cuối trang · thông báo chưa mở', 'P1', 'applied', f=KH,
   old_vi='Ember chưa mở cho người thuê. · Giai đoạn này TrueNest chỉ mời môi giới. Khi Ember mở, trang này sẽ có nút bắt đầu.',
   new_vi='Ember hiện chưa mở cho người thuê. · Trong giai đoạn này, TrueNest chỉ dành cho môi giới được mời. Chúng tôi sẽ cập nhật trên trang này khi Ember sẵn sàng phục vụ người thuê.',
   old_en='When Ember opens, this page will get a start button.', new_en='We will update this page when Ember is ready for renters.',
   why='Đề bài: «trang này sẽ có nút bắt đầu» là ghi chú developer.', ev='build_kh.py:212-214',
   src=[(KH, "L('Ember chưa mở cho người thuê.', 'Ember is not open to renters yet.', 'h2')", "L('Ember hiện chưa mở cho người thuê.', 'Ember is not open to renters yet.', 'h2')", 1),
        (KH, "L('Giai đoạn này TrueNest chỉ mời môi giới. Khi Ember mở, trang này sẽ có nút bắt đầu.',\n        'For now TrueNest is open to invited agents only. When Ember opens, this page will get a start button.'",
         "L('Trong giai đoạn này, TrueNest chỉ dành cho môi giới được mời. Chúng tôi sẽ cập nhật trên trang này khi Ember sẵn sàng phục vụ người thuê.',\n        'For now TrueNest is for invited agents only. We will update this page when Ember is ready for renters.'", 1)])
it('E18', 'ember', 'Đầu trang / chân trang / nút «Tôi là môi giới»', 'KEEP', 'keep', 'Cho môi giới · Tôi là môi giới · Xem Daisy cho môi giới · Daisy cho môi giới',
   why='Ngắn, rõ.', ev='build_kh.py:185,195,215,218')

# ============================ CAU HOI THUONG GAP ============================
it('F01', 'faq', 'Nhóm câu hỏi', 'P1', 'applied', f=LG,
   old_vi='Về TrueNest · Cho môi giới · Phí và gói · Cho người thuê · Dữ liệu',
   new_vi='Về TrueNest · Dành cho môi giới · Gói dịch vụ và chi phí · Dành cho người thuê · Dữ liệu và quyền riêng tư',
   why='Theo cấu trúc đề bài.', ev='build_legal.py:278-337',
   src=[(LG, "'Cho môi giới', 'For agents', [", "'Dành cho môi giới', 'For agents', [", 1),
        (LG, "'Phí và gói', 'Fees and plans', [", "'Gói dịch vụ và chi phí', 'Plans and fees', [", 1),
        (LG, "'Cho người thuê', 'For renters', [", "'Dành cho người thuê', 'For renters', [", 1),
        (LG, "'Dữ liệu', 'Your data', [", "'Dữ liệu và quyền riêng tư', 'Data and privacy', [", 1)])
it('F02', 'faq', 'Về TrueNest · Daisy và Ember là gì?', 'P1', 'applied', f=LG,
   old_vi='Daisy là trợ lý Telegram cho môi giới cho thuê ở Đà Nẵng: nhập căn, tìm khách hợp, gửi trang căn đúng ngôn ngữ khách, nhắc lịch xem, ghi chốt. Ember là trợ lý cho người thuê, sắp ra mắt.',
   new_vi='Daisy là trợ lý AI trên Telegram dành cho môi giới cho thuê tại Đà Nẵng: thêm căn từ tin đăng, tìm khách phù hợp, gửi trang giới thiệu căn bằng ngôn ngữ của khách, nhắc lịch xem và ghi nhận giao dịch. Ember là trợ lý dành cho người thuê nhà, hiện chưa mở cho người thuê.',
   old_en="Ember is the renters\\' assistant, coming soon.", new_en="Ember is the renters\\' assistant and is not yet open to renters.",
   why='Đồng bộ với mô tả ở landing (D02) và trạng thái Ember (D26).', ev='build_legal.py:280')
it('F03', 'faq', 'Về TrueNest · Ai dùng được', 'P2', 'applied', f=LG,
   old_vi="('Ai dùng được TrueNest bây giờ?', 'Who can use TrueNest now?',\n         P('Giai đoạn này TrueNest chỉ mở cho môi giới được mời. Ember sẽ mở cho người thuê sau.', 'For now TrueNest is open to invited agents only. Ember opens to renters later.'))",
   new_vi="('Hiện tại ai có thể sử dụng TrueNest?', 'Who can use TrueNest now?',\n         P('Trong giai đoạn này, TrueNest chỉ mở cho môi giới được mời. Ember chưa mở cho người thuê.', 'For now TrueNest is open to invited agents only. Ember is not yet open to renters.'))",
   why='Câu hỏi khẩu ngữ; trạng thái Ember như D26.', ev='build_legal.py:282-283')
it('F04', 'faq', 'Về TrueNest · Cần cài gì', 'P2', 'applied', f=LG,
   old_vi="('Tôi cần cài gì?', 'What do I need to install?',\n         P('Chỉ cần Telegram. Mini app của Daisy mở ngay trong Telegram, không cần cài thêm.',",
   new_vi="('Tôi cần cài đặt những gì?', 'What do I need to install?',\n         P('Bạn chỉ cần Telegram. Mini app của Daisy mở ngay trong Telegram, không cần cài thêm ứng dụng nào.',",
   why='Câu trả lời thiếu chủ ngữ.', ev='build_legal.py:284-285')
it('F05', 'faq', 'Về TrueNest · Tiếng Anh', 'P0', 'applied', f=LG,
   old_vi="('App có tiếng Anh không?', … 'App môi giới hiện chỉ có tiếng Việt, tiếng Anh sắp có. Bài đăng Daisy viết được 5 ngôn ngữ: Việt, Anh, Trung, Hàn, Nga. Trang căn gửi khách và Ember có đủ 5 ngôn ngữ đó.'",
   new_vi="('Ứng dụng có tiếng Anh không?', … 'Ứng dụng dành cho môi giới hiện chỉ có tiếng Việt; bản tiếng Anh đang được phát triển. Daisy soạn bài đăng bằng 5 ngôn ngữ: Việt, Anh, Trung, Hàn, Nga (tiếng Trung, Hàn và Nga thuộc gói Premium). Trang giới thiệu căn gửi khách và Ember cũng hỗ trợ đủ 5 ngôn ngữ này.'",
   old_en='Daisy writes posts in 5 languages: Vietnamese, English, Chinese, Korean, Russian.',
   new_en='Daisy writes posts in 5 languages: Vietnamese, English, Chinese, Korean, Russian (Chinese, Korean and Russian are on Premium).',
   why='Bỏ sót điều kiện gói như D20.', ev='listings/listing_rules.py:1834-1836',
   src=[(LG, "('App có tiếng Anh không?', 'Is the app in English?',", "('Ứng dụng có tiếng Anh không?', 'Is the app in English?',", 1),
        (LG, 'App môi giới hiện chỉ có tiếng Việt, tiếng Anh sắp có. Bài đăng Daisy viết được 5 ngôn ngữ: Việt, Anh, Trung, Hàn, Nga. Trang căn gửi khách và Ember có đủ 5 ngôn ngữ đó.',
         'Ứng dụng dành cho môi giới hiện chỉ có tiếng Việt; bản tiếng Anh đang được phát triển. Daisy soạn bài đăng bằng 5 ngôn ngữ: Việt, Anh, Trung, Hàn, Nga (tiếng Trung, Hàn và Nga thuộc gói Premium). Trang giới thiệu căn gửi khách và Ember cũng hỗ trợ đủ 5 ngôn ngữ này.', 1),
        (LG, 'Daisy writes posts in 5 languages: Vietnamese, English, Chinese, Korean, Russian.',
         'Daisy writes posts in 5 languages: Vietnamese, English, Chinese, Korean, Russian (Chinese, Korean and Russian are on Premium).', 1)])
it('F06', 'faq', 'Môi giới · Thêm căn', 'P1', 'applied', f=LG,
   old_vi="('Tôi nhập căn thế nào?', … 'Chuyển tiếp tin đăng (chữ và ảnh) cho Daisy. Daisy đọc giá, khu vực, số phòng, rồi lưu thành một căn; thiếu gì Daisy hỏi lại.'",
   new_vi="('Làm thế nào để thêm căn mới?', … 'Bạn chuyển tiếp tin đăng (gồm chữ và ảnh) cho Daisy. Daisy đọc giá, khu vực, số phòng và lưu thành bản nháp; nếu thiếu thông tin, Daisy sẽ hỏi lại. Căn được đăng khi đủ thông tin và bạn xác nhận.'",
   old_en="Daisy reads the price, area and rooms and saves it as a home; if something is missing, Daisy asks.",
   new_en="Daisy reads the price, area and rooms and saves a draft; if something is missing, Daisy asks. The home goes live once it is complete and you confirm.",
   why='Câu hỏi theo đề bài; nói đúng bước lưu nháp (P1-G).', ev='intake/feat_intake.py:5233-5272, 5056',
   src=[(LG, "('Tôi nhập căn thế nào?', 'How do I add a home?',", "('Làm thế nào để thêm căn mới?', 'How do I add a home?',", 1),
        (LG, 'Chuyển tiếp tin đăng (chữ và ảnh) cho Daisy. Daisy đọc giá, khu vực, số phòng, rồi lưu thành một căn; thiếu gì Daisy hỏi lại.',
         'Bạn chuyển tiếp tin đăng (gồm chữ và ảnh) cho Daisy. Daisy đọc giá, khu vực, số phòng và lưu thành bản nháp; nếu thiếu thông tin, Daisy sẽ hỏi lại. Căn được đăng khi đủ thông tin và bạn xác nhận.', 1),
        (LG, "Daisy reads the price, area and rooms and saves it as a home; if something is missing, Daisy asks.",
         "Daisy reads the price, area and rooms and saves a draft; if something is missing, Daisy asks. The home goes live once it is complete and you confirm.", 1)])
it('F07', 'faq', 'Môi giới · Zalo / WhatsApp', 'P2', 'applied', f=LG,
   old_vi="('Tôi dùng Zalo hoặc WhatsApp được không?', … 'Được. Gõ /linkzalo hoặc /linkwhatsapp trong Daisy để nối tài khoản, sau đó gửi tin đăng qua Zalo hoặc WhatsApp như gửi trên Telegram. …'",
   new_vi="('Tôi có thể dùng Zalo hoặc WhatsApp không?', … 'Được. Gõ /linkzalo hoặc /linkwhatsapp trong Daisy để liên kết tài khoản, sau đó bạn gửi tin đăng qua Zalo hoặc WhatsApp như trên Telegram. …'",
   why='Thuật ngữ: nối tài khoản → liên kết tài khoản.', ev='bot.py:2679-2682',
   src=[(LG, "('Tôi dùng Zalo hoặc WhatsApp được không?', 'Can I use Zalo or WhatsApp?',", "('Tôi có thể dùng Zalo hoặc WhatsApp không?', 'Can I use Zalo or WhatsApp?',", 1),
        (LG, 'Được. Gõ /linkzalo hoặc /linkwhatsapp trong Daisy để nối tài khoản, sau đó gửi tin đăng qua Zalo hoặc WhatsApp như gửi trên Telegram.',
         'Được. Gõ /linkzalo hoặc /linkwhatsapp trong Daisy để liên kết tài khoản, sau đó bạn gửi tin đăng qua Zalo hoặc WhatsApp như trên Telegram.', 1)])
it('F08', 'faq', 'Môi giới · Daisy trong nhóm', 'P1', 'applied', f=LG,
   old_vi="('Thêm Daisy vào nhóm thì sao?', … 'Tin đăng của ai trong nhóm vào kho căn của người đó. Daisy không nói gì trong nhóm, chỉ nhắn riêng cho người đăng. Thành viên chưa đăng ký TrueNest thì Daisy bỏ qua tin của họ.'",
   new_vi="('Daisy hoạt động thế nào trong nhóm chat?', … 'Tin đăng của mỗi thành viên trong nhóm được lưu vào kho căn của chính người đó. Daisy không trả lời trong nhóm mà chỉ nhắn riêng cho người đăng. Tin của thành viên chưa đăng ký TrueNest sẽ được bỏ qua.'",
   old_en="('What if I add Daisy to a group?',", new_en="('How does Daisy work in a group chat?',",
   why='Câu hỏi theo đề bài; câu trả lời bớt khẩu ngữ.', ev='core/group_intake.py:1-20, 323-326',
   src=[(LG, "('Thêm Daisy vào nhóm thì sao?', 'What if I add Daisy to a group?',", "('Daisy hoạt động thế nào trong nhóm chat?', 'How does Daisy work in a group chat?',", 1),
        (LG, 'Tin đăng của ai trong nhóm vào kho căn của người đó. Daisy không nói gì trong nhóm, chỉ nhắn riêng cho người đăng. Thành viên chưa đăng ký TrueNest thì Daisy bỏ qua tin của họ.',
         'Tin đăng của mỗi thành viên trong nhóm được lưu vào kho căn của chính người đó. Daisy không trả lời trong nhóm mà chỉ nhắn riêng cho người đăng. Tin của thành viên chưa đăng ký TrueNest sẽ được bỏ qua.', 1)])
it('F09', 'faq', 'Môi giới · Gửi căn cho khách', 'P2', 'applied', f=LG,
   old_vi="('Gửi căn cho khách thế nào?', … 'Chọn tối đa 5 căn, Daisy tạo một trang căn bằng ngôn ngữ của khách. Trang có tên, số điện thoại và Zalo của bạn để khách liên hệ thẳng, và khách đặt lịch xem ngay trên trang. Link mở được 30 ngày.'",
   new_vi="('Làm thế nào để gửi căn cho khách?', … 'Bạn chọn tối đa 5 căn, Daisy sẽ tạo một trang giới thiệu căn bằng ngôn ngữ của khách. Trang hiển thị tên, số điện thoại và Zalo của bạn để khách liên hệ trực tiếp, và khách có thể đặt lịch xem ngay trên trang. Đường dẫn có hiệu lực trong 30 ngày.'",
   why='Thuật ngữ trang giới thiệu căn, đường dẫn.', ev='db/share.py:23, db/send_rules.py:10',
   src=[(LG, "('Gửi căn cho khách thế nào?', 'How do I send homes to a client?',", "('Làm thế nào để gửi căn cho khách?', 'How do I send homes to a client?',", 1),
        (LG, 'Chọn tối đa 5 căn, Daisy tạo một trang căn bằng ngôn ngữ của khách. Trang có tên, số điện thoại và Zalo của bạn để khách liên hệ thẳng, và khách đặt lịch xem ngay trên trang. Link mở được 30 ngày.',
         'Bạn chọn tối đa 5 căn, Daisy sẽ tạo một trang giới thiệu căn bằng ngôn ngữ của khách. Trang hiển thị tên, số điện thoại và Zalo của bạn để khách liên hệ trực tiếp, và khách có thể đặt lịch xem ngay trên trang. Đường dẫn có hiệu lực trong 30 ngày.', 1)])
it('F10', 'faq', 'Môi giới · Kho công khai và số điện thoại', 'P2', 'applied', f=LG,
   old_vi="('Kho căn công khai có lộ số điện thoại của tôi không?', … 'Không. Kho chỉ hiện giá, ảnh, thông số, bản đồ ở mức phường và tên công khai của bạn. Số điện thoại, Zalo, số nhà, tên đường, bài gốc đều không hiện.'",
   new_vi="('Kho căn công khai có hiển thị số điện thoại của tôi không?', … 'Không. Kho chỉ hiển thị giá, ảnh, thông số, bản đồ ở mức phường và tên công khai của bạn. Số điện thoại, Zalo, số nhà, tên đường và bài đăng gốc đều không được hiển thị.'",
   why='«lộ», «hiện» khẩu ngữ.', ev='db/public_stock.py:24-43',
   src=[(LG, "('Kho căn công khai có lộ số điện thoại của tôi không?',", "('Kho căn công khai có hiển thị số điện thoại của tôi không?',", 1),
        (LG, 'Không. Kho chỉ hiện giá, ảnh, thông số, bản đồ ở mức phường và tên công khai của bạn. Số điện thoại, Zalo, số nhà, tên đường, bài gốc đều không hiện.',
         'Không. Kho chỉ hiển thị giá, ảnh, thông số, bản đồ ở mức phường và tên công khai của bạn. Số điện thoại, Zalo, số nhà, tên đường và bài đăng gốc đều không được hiển thị.', 1)])
it('F11', 'faq', 'Chi phí · Giới hạn gói Miễn phí', 'P1', 'applied', f=LG,
   old_vi="('Gói Miễn phí có giới hạn gì?', … 'Không giới hạn số tin và số lần gửi khách. Giới hạn chung: 10 tin mới mỗi giờ, 500 ảnh mỗi ngày, tối đa 5 căn mỗi lần gửi.'",
   new_vi="('Gói Miễn phí có những giới hạn nào?', … 'Gói Miễn phí không giới hạn tổng số tin đăng và số lần gửi căn cho khách, nhưng có giới hạn tần suất: tối đa 10 căn mới mỗi giờ, 500 ảnh mỗi ngày và 5 căn mỗi lần gửi. Bài đăng tiếng Trung, Hàn, Nga, thông báo khi có căn mới phù hợp với khách, tìm kiếm bằng ngôn ngữ tự nhiên, đăng yêu cầu liên môi giới và mẫu tin nhắn riêng thuộc gói Premium.'",
   old_en='No limit on posts or on sending to clients. General limits: 10 new homes an hour, 500 photos a day, up to 5 homes per send.',
   new_en='No limit on the total number of posts or on sending to clients, but there are rate limits: 10 new homes an hour, 500 photos a day and up to 5 homes per send. Chinese, Korean and Russian posts, new-match alerts, plain-language search, cross-agent requests and your own templates are on Premium.',
   why='P1-E: tách tổng số tin với giới hạn tần suất; nêu tính năng không có ở gói Miễn phí (không né điều kiện bất lợi).',
   ev='db/settings.py:108-120; media/photo_budget.py:34; db/gate.py:40-52',
   src=[(LG, "('Gói Miễn phí có giới hạn gì?', 'What are the limits on Free?',", "('Gói Miễn phí có những giới hạn nào?', 'What are the limits on Free?',", 1),
        (LG, 'Không giới hạn số tin và số lần gửi khách. Giới hạn chung: 10 tin mới mỗi giờ, 500 ảnh mỗi ngày, tối đa 5 căn mỗi lần gửi.',
         'Gói Miễn phí không giới hạn tổng số tin đăng và số lần gửi căn cho khách, nhưng có giới hạn tần suất: tối đa 10 căn mới mỗi giờ, 500 ảnh mỗi ngày và 5 căn mỗi lần gửi. Bài đăng tiếng Trung, Hàn, Nga, thông báo khi có căn mới phù hợp với khách, tìm kiếm bằng ngôn ngữ tự nhiên, đăng yêu cầu liên môi giới và mẫu tin nhắn riêng thuộc gói Premium.', 1),
        (LG, 'No limit on posts or on sending to clients. General limits: 10 new homes an hour, 500 photos a day, up to 5 homes per send.',
         'No limit on the total number of posts or on sending to clients, but there are rate limits: 10 new homes an hour, 500 photos a day and up to 5 homes per send. Chinese, Korean and Russian posts, new-match alerts, plain-language search, cross-agent requests and your own templates are on Premium.', 1)])
it('F12', 'faq', 'Chi phí · Premium', 'P0', 'applied', f=LG,
   old_vi="('Premium giá bao nhiêu, có gì thêm?', … '149.000 ₫ mỗi tháng, dùng thử 14 ngày một lần. Thêm: báo căn mới khớp khách, tìm bằng câu nói thường, viết bài 5 ngôn ngữ, đăng yêu cầu liên môi giới, mẫu tin riêng, và 30 tin mới mỗi giờ.'",
   new_vi="('Gói Premium có giá bao nhiêu và có thêm những gì?', … '149.000 ₫ cho mỗi 30 ngày, thanh toán trước, không tự động gia hạn và không hoàn tiền cho kỳ đã thanh toán. Mỗi tài khoản được dùng thử 14 ngày một lần. Premium bổ sung: thông báo khi có căn mới phù hợp với khách, tìm kiếm bằng ngôn ngữ tự nhiên, bài đăng thêm tiếng Trung, Hàn và Nga, đăng yêu cầu liên môi giới, mẫu tin nhắn riêng và giới hạn 30 căn mới mỗi giờ.'",
   old_en="149,000 ₫ a month, with one 14-day trial.", new_en="149,000 ₫ per 30 days, paid ahead, with no auto-renewal and no refund for a period already paid; one 14-day trial per account.",
   why='FAQ bỏ sót điều kiện bất lợi đã có trong Điều khoản (không tự gia hạn, không hoàn tiền). «câu nói thường» → ngôn ngữ tự nhiên. Giá không đổi.',
   ev='db/settings.py:92,95; db/brokers.py:215; build_legal.py:123 (quyết định Khanh 03/12)',
   src=[(LG, "('Premium giá bao nhiêu, có gì thêm?', 'How much is Premium and what does it add?',", "('Gói Premium có giá bao nhiêu và có thêm những gì?', 'How much is Premium and what does it add?',", 1),
        (LG, '149.000 ₫ mỗi tháng, dùng thử 14 ngày một lần. Thêm: báo căn mới khớp khách, tìm bằng câu nói thường, viết bài 5 ngôn ngữ, đăng yêu cầu liên môi giới, mẫu tin riêng, và 30 tin mới mỗi giờ.',
         '149.000 ₫ cho mỗi 30 ngày, thanh toán trước, không tự động gia hạn và không hoàn tiền cho kỳ đã thanh toán. Mỗi tài khoản được dùng thử 14 ngày một lần. Premium bổ sung: thông báo khi có căn mới phù hợp với khách, tìm kiếm bằng ngôn ngữ tự nhiên, bài đăng thêm tiếng Trung, Hàn và Nga, đăng yêu cầu liên môi giới, mẫu tin nhắn riêng và giới hạn 30 căn mới mỗi giờ.', 1),
        (LG, "149,000 ₫ a month, with one 14-day trial. Adds:", "149,000 ₫ per 30 days, paid ahead, with no auto-renewal and no refund for a period already paid; one 14-day trial per account. Adds:", 1)])
it('F13', 'faq', 'Chi phí · Phí 30%', 'P0', 'applied', f=LG,
   old_vi="('Phí 30% là gì?', … 'Khi bạn chốt thuê với khách do TrueNest giới thiệu, trong vòng 90 ngày kể từ ngày giới thiệu, bạn trả TrueNest 30% hoa hồng bạn nhận. Tính trên hoa hồng, không tính trên tiền thuê. Giai đoạn thử nghiệm: TrueNest chưa thu phí này.'",
   new_vi="('Phí giới thiệu khách 30% được tính như thế nào?', … 'Khi bạn chốt hợp đồng thuê với khách do TrueNest giới thiệu trong vòng 90 ngày kể từ ngày giới thiệu, bạn trả TrueNest 30% số hoa hồng bạn nhận được. Phí tính trên hoa hồng, không tính trên tiền thuê hay giá trị hợp đồng, và áp dụng cho mọi căn khách chốt, kể cả căn của chính bạn. Giao dịch chốt sau 90 ngày không tính phí. Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này.'",
   old_en="It is counted on the commission, not on the rent.", new_en="It is counted on the commission, not on the rent or the lease value, and applies whichever home the client takes, including your own. Deals closed after 90 days carry no fee.",
   why='P0-B: câu trả lời phải đủ để hiểu mà không cần đọc điều khoản. Code tính phí với khách TrueNest cho bất kỳ căn nào, kể cả căn của môi giới đó (điều 1 cũng ghi «cho bất kỳ căn nào»).',
   ev='db/deal_source.py:47-59, 115-117; db/settings.py:74,77,80; db/broker_terms.py điều 1',
   src=[(LG, "('Phí 30% là gì?', 'What is the 30% fee?',", "('Phí giới thiệu khách 30% được tính như thế nào?', 'How is the 30% client introduction fee calculated?',", 1),
        (LG, 'Khi bạn chốt thuê với khách do TrueNest giới thiệu, trong vòng 90 ngày kể từ ngày giới thiệu, bạn trả TrueNest 30% hoa hồng bạn nhận. Tính trên hoa hồng, không tính trên tiền thuê. Giai đoạn thử nghiệm: TrueNest chưa thu phí này.',
         'Khi bạn chốt hợp đồng thuê với khách do TrueNest giới thiệu trong vòng 90 ngày kể từ ngày giới thiệu, bạn trả TrueNest 30% số hoa hồng bạn nhận được. Phí tính trên hoa hồng, không tính trên tiền thuê hay giá trị hợp đồng, và áp dụng cho mọi căn khách chốt, kể cả căn của chính bạn. Giao dịch chốt sau 90 ngày không tính phí. Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này.', 1),
        (LG, "It is counted on the commission, not on the rent.", "It is counted on the commission, not on the rent or the lease value, and applies whichever home the client takes, including your own. Deals closed after 90 days carry no fee.", 1)])
it('F14', 'faq', 'Chi phí · Khách tự tìm', 'P0', 'applied', f=LG,
   old_vi="('Khách của riêng tôi có bị tính phí không?', … 'Không. Phí chỉ áp cho khách do TrueNest giới thiệu. Khách bạn tự có, căn bạn tự chốt thì không tính phí, ở mọi gói.'",
   new_vi="('Tôi có phải trả phí đối với khách do mình tự tìm không?', … 'Không. Phí chỉ áp dụng cho khách đến với bạn qua TrueNest. Khách bạn tự tìm và không đến qua TrueNest thì không tính phí, ở mọi gói. Riêng khách do TrueNest giới thiệu thì vẫn tính phí dù chốt căn nào, kể cả căn của bạn.'",
   old_en='No. The fee is only for clients TrueNest introduces. Your own clients carry no fee, on any plan.',
   new_en='No. The fee only applies to clients who reach you through TrueNest. Clients you find yourself, who do not come through TrueNest, carry no fee on any plan. A client TrueNest introduces carries the fee whichever home they take, including yours.',
   why='«căn bạn tự chốt thì không tính phí» SAI: code tính phí với khách TrueNest cho mọi căn. «Khách bạn tự có» cũng chưa chính xác: nếu khách đã có trong danh sách của bạn mà sau đó đến qua Ember và được ghép cho bạn, code tính là khách TrueNest (xem mục cần Khanh quyết X05).',
   ev='db/deal_source.py:47-59; renter/renter_schedule.py:1029-1040',
   src=[(LG, "('Khách của riêng tôi có bị tính phí không?', 'Is there a fee on my own clients?',", "('Tôi có phải trả phí đối với khách do mình tự tìm không?', 'Do I pay a fee for clients I find myself?',", 1),
        (LG, 'Không. Phí chỉ áp cho khách do TrueNest giới thiệu. Khách bạn tự có, căn bạn tự chốt thì không tính phí, ở mọi gói.',
         'Không. Phí chỉ áp dụng cho khách đến với bạn qua TrueNest. Khách bạn tự tìm và không đến qua TrueNest thì không tính phí, ở mọi gói. Riêng khách do TrueNest giới thiệu thì vẫn tính phí dù chốt căn nào, kể cả căn của bạn.', 1),
        (LG, 'No. The fee is only for clients TrueNest introduces. Your own clients carry no fee, on any plan.',
         'No. The fee only applies to clients who reach you through TrueNest. Clients you find yourself, who do not come through TrueNest, carry no fee on any plan. A client TrueNest introduces carries the fee whichever home they take, including yours.', 1)])
it('F15', 'faq', 'Chi phí · Premium và phí', 'P2', 'applied', f=LG,
   old_vi="('Premium có miễn phí 30% không?', … 'Không. Phí khách TrueNest áp dụng cho mọi gói, kể cả Premium.'",
   new_vi="('Sử dụng Premium có được miễn phí giới thiệu khách không?', … 'Không. Phí giới thiệu khách áp dụng cho mọi gói, kể cả Premium.'",
   old_en='No. The TrueNest client fee applies to every plan, including Premium.', new_en='No. The client introduction fee applies to every plan, including Premium.',
   why='Câu hỏi theo đề bài; thuật ngữ «Phí giới thiệu khách».', ev='db/broker_terms.py điều 2',
   src=[(LG, "('Premium có miễn phí 30% không?', 'Does Premium remove the 30% fee?',", "('Sử dụng Premium có được miễn phí giới thiệu khách không?', 'Does Premium remove the introduction fee?',", 1),
        (LG, "P('Không. Phí khách TrueNest áp dụng cho mọi gói, kể cả Premium.', 'No. The TrueNest client fee applies to every plan, including Premium.')",
         "P('Không. Phí giới thiệu khách áp dụng cho mọi gói, kể cả Premium.', 'No. The client introduction fee applies to every plan, including Premium.')", 1)])
it('F16', 'faq', 'Chi phí · Thanh toán và quá hạn', 'P0', 'applied', f=LG,
   old_vi="('Trả phí thế nào, quá hạn thì sao?', … 'Trả trong 7 ngày kể từ ngày chốt: chuyển khoản tới tài khoản ghi trong app, rồi gửi ảnh bill ở mục «Phí cần thanh toán». Quá 7 ngày, bạn tạm ngừng nhận khách TrueNest mới; khách đã hẹn xem vẫn giữ. Bill được xác nhận là nhận khách lại ngay.'",
   new_vi="('Thanh toán phí như thế nào và nếu quá hạn thì sao?', … 'Bạn thanh toán trong 7 ngày kể từ ngày chốt giao dịch: chuyển khoản tới tài khoản ghi trong ứng dụng, rồi gửi hình ảnh chứng từ ở mục «Phí cần thanh toán». Nếu quá 7 ngày chưa thanh toán: bạn tạm ngừng nhận khách TrueNest mới (khách đã hẹn xem vẫn giữ nguyên); căn mới được giữ ở dạng nháp, trừ khi bạn đang dùng Premium trả phí; căn chỉ do bạn đăng tạm ẩn khỏi kho công khai; bạn chưa thể đăng lại hay làm mới tin cũ và chưa gửi được đề xuất liên môi giới. Khi chứng từ được xác nhận, bạn nhận khách TrueNest lại ngay. Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này.'",
   old_en='After 7 days you stop receiving new TrueNest clients; clients already booked stay with you. Once the receipt is confirmed, new clients resume right away.',
   new_en='After 7 days unpaid: you stop receiving new TrueNest clients (clients already booked stay with you); new homes are kept as drafts unless you are on paid Premium; homes only you posted are hidden from the public list; you cannot re-list or refresh old listings or send cross-agent offers. Once the receipt is confirmed, new clients resume right away. During the pilot, TrueNest does not charge this fee yet.',
   why='P0-C: FAQ bỏ sót các hạn chế quan trọng khi quá hạn (nháp, ẩn khỏi kho, chặn đăng lại/làm mới, chặn đề xuất liên môi giới). «bill» → chứng từ. Miễn trừ Premium chỉ áp cho Premium trả phí, không cho thời gian dùng thử.',
   ev='listings/write_core.py:79-92; db/listing_rules.py:1095-1108, 1127-1130; listings/feat_stale.py:399; db/public_stock.py:143-150; db/match.py:1304-1311; db/deals.py:586,603',
   src=[(LG, "('Trả phí thế nào, quá hạn thì sao?', 'How do I pay, and what if I\\'m late?',", "('Thanh toán phí như thế nào và nếu quá hạn thì sao?', 'How do I pay, and what if I\\'m late?',", 1),
        (LG, 'Trả trong 7 ngày kể từ ngày chốt: chuyển khoản tới tài khoản ghi trong app, rồi gửi ảnh bill ở mục «Phí cần thanh toán». Quá 7 ngày, bạn tạm ngừng nhận khách TrueNest mới; khách đã hẹn xem vẫn giữ. Bill được xác nhận là nhận khách lại ngay.',
         'Bạn thanh toán trong 7 ngày kể từ ngày chốt giao dịch: chuyển khoản tới tài khoản ghi trong ứng dụng, rồi gửi hình ảnh chứng từ ở mục «Phí cần thanh toán». Nếu quá 7 ngày chưa thanh toán: bạn tạm ngừng nhận khách TrueNest mới (khách đã hẹn xem vẫn giữ nguyên); căn mới được giữ ở dạng nháp, trừ khi bạn đang dùng Premium trả phí; căn chỉ do bạn đăng tạm ẩn khỏi kho công khai; bạn chưa thể đăng lại hay làm mới tin cũ và chưa gửi được đề xuất liên môi giới. Khi chứng từ được xác nhận, bạn nhận khách TrueNest lại ngay. Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này.', 1),
        (LG, 'After 7 days you stop receiving new TrueNest clients; clients already booked stay with you. Once the receipt is confirmed, new clients resume right away.',
         'After 7 days unpaid: you stop receiving new TrueNest clients (clients already booked stay with you); new homes are kept as drafts unless you are on paid Premium; homes only you posted are hidden from the public list; you cannot re-list or refresh old listings or send cross-agent offers. Once the receipt is confirmed, new clients resume right away. During the pilot, TrueNest does not charge this fee yet.', 1)])
it('F17', 'faq', 'Người thuê · Kho công khai là gì', 'P2', 'applied', f=LG,
   old_vi='Trang web liệt kê căn đang cho thuê của các môi giới TrueNest, ai cũng xem được, không cần đăng nhập. Một căn nhiều môi giới đăng thì chỉ hiện một lần, với giá thấp nhất.',
   new_vi='Đây là trang web liệt kê các căn đang cho thuê của môi giới TrueNest; ai cũng xem được mà không cần đăng nhập. Nếu một căn được nhiều môi giới đăng, kho chỉ hiển thị một lần với giá thấp nhất.',
   why='Câu thiếu chủ ngữ.', ev='db/public_stock.py:4-7,140')
it('F18', 'faq', 'Người thuê · Khi nào môi giới có số', 'P0', 'applied', f=LG,
   old_vi="('Khi nào môi giới có số điện thoại của tôi?', … 'Khi bạn xin xem căn từ kho công khai, số điện thoại chỉ mở cho môi giới sau khi đã chốt giờ xem. Nếu bạn đặt lịch trên trang căn môi giới gửi, số bạn điền gửi thẳng cho môi giới đó.'",
   new_vi="('Khi nào môi giới nhận được số điện thoại của tôi?', … 'Số điện thoại của bạn chỉ được chia sẻ khi môi giới xác nhận giờ xem. Quy tắc này áp dụng khi bạn tìm nhà qua Ember và khi bạn xin xem căn từ kho căn công khai. Nếu bạn đặt lịch trên trang giới thiệu căn mà môi giới gửi riêng cho bạn, số bạn điền được lưu ngay nhưng chỉ hiện với môi giới khi họ xác nhận giờ xem; nếu bạn đã là khách của môi giới đó, họ thấy số ngay.'",
   old_en='When you ask to view a home from the public list, your number opens to the agent only once a viewing time is set. If you book on a home page an agent sent you, the number you enter goes straight to that agent.',
   new_en="Your number is shared only when the agent confirms a viewing time. This applies when you search through Ember and when you ask to view a home from the public list. If you book on a home page an agent sent you, the number you enter is saved at once but shown to the agent only when they confirm a time; if you are already that agent's client, they see it right away.",
   why='P0-A: «số bạn điền gửi thẳng cho môi giới» SAI. Code lưu ngay nhưng che số tới khi môi giới xác nhận/dời giờ, trừ khi khách đã là khách của môi giới đó. FAQ cũng thiếu luồng Ember.',
   ev='db/share.py:347-358, 408-430, 650, 676-690, 803-818; listings/write_core.py:614,646; renter/renter_schedule.py:1021-1024; renter/renter_kho_ask.py:15-60',
   src=[(LG, "('Khi nào môi giới có số điện thoại của tôi?', 'When does an agent get my phone number?',", "('Khi nào môi giới nhận được số điện thoại của tôi?', 'When does an agent get my phone number?',", 1),
        (LG, 'Khi bạn xin xem căn từ kho công khai, số điện thoại chỉ mở cho môi giới sau khi đã chốt giờ xem. Nếu bạn đặt lịch trên trang căn môi giới gửi, số bạn điền gửi thẳng cho môi giới đó.',
         'Số điện thoại của bạn chỉ được chia sẻ khi môi giới xác nhận giờ xem. Quy tắc này áp dụng khi bạn tìm nhà qua Ember và khi bạn xin xem căn từ kho căn công khai. Nếu bạn đặt lịch trên trang giới thiệu căn mà môi giới gửi riêng cho bạn, số bạn điền được lưu ngay nhưng chỉ hiện với môi giới khi họ xác nhận giờ xem; nếu bạn đã là khách của môi giới đó, họ thấy số ngay.', 1),
        (LG, 'When you ask to view a home from the public list, your number opens to the agent only once a viewing time is set. If you book on a home page an agent sent you, the number you enter goes straight to that agent.',
         "Your number is shared only when the agent confirms a viewing time. This applies when you search through Ember and when you ask to view a home from the public list. If you book on a home page an agent sent you, the number you enter is saved at once but shown to the agent only when they confirm a time; if you are already that agent\\'s client, they see it right away.", 1)])
it('F19', 'faq', 'Người thuê · Xóa hồ sơ', 'P0', 'applied', f=LG,
   old_vi="('Tôi xoá hồ sơ được không?', … 'Được, bằng nút «Xóa hồ sơ của tôi» trong Ember. Tên, số điện thoại, tin nhắn và yêu cầu của bạn bị xoá; các yêu cầu đang mở được đóng.'",
   new_vi="('Tôi có thể xóa hồ sơ của mình không?', … 'Được. Bạn dùng nút «Xóa hồ sơ của tôi» trong Ember. Họ tên, số điện thoại, tin nhắn và nhu cầu của bạn sẽ bị xóa, các yêu cầu đang mở được đóng lại. Thông tin môi giới đã nhận được ẩn danh; TrueNest chỉ giữ bản ghi ẩn danh về những lần đã chia sẻ liên hệ, làm căn cứ tính phí với môi giới.'",
   old_en='Yes, with "Delete my profile" in Ember. Your name, phone, messages and needs are deleted and open requests are closed.',
   new_en='Yes, with "Delete my profile" in Ember. Your name, phone, messages and needs are deleted and open requests are closed. What agents received is anonymised; TrueNest keeps only an anonymous record of past introductions, which the agent fee is based on.',
   why='P0-D: FAQ hứa xóa nhưng bỏ qua phần được ẩn danh và phần vẫn giữ (Điều khoản đã ghi). Tên nút «Xóa hồ sơ của tôi» đúng với app.',
   ev='renter/renter_profile.py:98-154 (144-147 giữ intent đã mở số, ẩn danh); renter/renter_text.py:1915',
   src=[(LG, "('Tôi xoá hồ sơ được không?', 'Can I delete my profile?',", "('Tôi có thể xóa hồ sơ của mình không?', 'Can I delete my profile?',", 1),
        (LG, 'Được, bằng nút «Xóa hồ sơ của tôi» trong Ember. Tên, số điện thoại, tin nhắn và yêu cầu của bạn bị xoá; các yêu cầu đang mở được đóng.',
         'Được. Bạn dùng nút «Xóa hồ sơ của tôi» trong Ember. Họ tên, số điện thoại, tin nhắn và nhu cầu của bạn sẽ bị xóa, các yêu cầu đang mở được đóng lại. Thông tin môi giới đã nhận được ẩn danh; TrueNest chỉ giữ bản ghi ẩn danh về những lần đã chia sẻ liên hệ, làm căn cứ tính phí với môi giới.', 1),
        (LG, 'Yes, with "Delete my profile" in Ember. Your name, phone, messages and needs are deleted and open requests are closed.',
         'Yes, with "Delete my profile" in Ember. Your name, phone, messages and needs are deleted and open requests are closed. What agents received is anonymised; TrueNest keeps only an anonymous record of past introductions, which the agent fee is based on.', 1)])
it('F20', 'faq', 'Người thuê · Phí', 'P2', 'applied', f=LG,
   old_vi="P('Không. TrueNest miễn phí cho người thuê.', 'No. TrueNest is free for renters.'))]),",
   new_vi="P('Không. Người thuê sử dụng TrueNest miễn phí.', 'No. TrueNest is free for renters.'))]),",
   why='Câu tự nhiên hơn. Bot khách cũng ghi dịch vụ miễn phí.', ev='renter/renter_text.py:101,137')
it('F21', 'faq', 'Dữ liệu · AI', 'P1', 'applied', f=LG,
   old_vi="('TrueNest dùng AI nào?', … 'Mô hình Claude của Anthropic, để đọc bài đăng và yêu cầu thuê, dịch bài và xét ảnh bill.'",
   new_vi="('TrueNest sử dụng AI nào?', … 'TrueNest dùng mô hình Claude của Anthropic để đọc bài đăng và yêu cầu thuê, dịch bài đăng và kiểm tra hình ảnh chứng từ thanh toán phí của môi giới.'",
   old_en="Anthropic\\'s Claude model, to read posts and rental requests, translate posts and check receipt photos.",
   new_en="TrueNest uses Anthropic\\'s Claude model to read posts and rental requests, translate posts and check agents\\' fee receipt photos.",
   why='Câu trả lời thiếu chủ ngữ; «xét ảnh bill» → kiểm tra chứng từ; nói rõ chứng từ là của môi giới (người thuê không gửi chứng từ).',
   ev='ai/listing_ai.py, ai/demand_ai.py, ai/translate.py:1, account/bill_vision.py:5-22',
   src=[(LG, "('TrueNest dùng AI nào?', 'Which AI does TrueNest use?',", "('TrueNest sử dụng AI nào?', 'Which AI does TrueNest use?',", 1),
        (LG, 'Mô hình Claude của Anthropic, để đọc bài đăng và yêu cầu thuê, dịch bài và xét ảnh bill.',
         'TrueNest dùng mô hình Claude của Anthropic để đọc bài đăng và yêu cầu thuê, dịch bài đăng và kiểm tra hình ảnh chứng từ thanh toán phí của môi giới.', 1),
        (LG, "'Anthropic\\'s Claude model, to read posts and rental requests, translate posts and check receipt photos.'",
         "'TrueNest uses Anthropic\\'s Claude model to read posts and rental requests, translate posts and check agents\\' fee receipt photos.'", 1)])
it('F22', 'faq', 'Dữ liệu · Thời hạn lưu', 'P1', 'applied', f=LG,
   old_vi="('Dữ liệu của tôi được giữ bao lâu?', … 'Mỗi loại một thời hạn, ghi ở mục «Dữ liệu chúng tôi lưu» trong Điều khoản.'",
   new_vi="('Dữ liệu của tôi được lưu trữ trong bao lâu?', … 'Hồ sơ người thuê được lưu đến khi bạn xóa. Tài khoản và dữ liệu của môi giới được lưu khi tài khoản còn hoạt động và được xóa trong vòng 30 ngày kể từ khi có yêu cầu, trừ bản ghi giao dịch và phí. Thời hạn của từng loại dữ liệu khác được nêu tại mục «Thu thập, sử dụng và lưu trữ dữ liệu» trong Điều khoản.'",
   why='Câu trả lời chỉ dẫn sang trang khác; đề bài yêu cầu tự đủ ý. Tên mục đổi theo T13.', ev='build_legal.py:232-247',
   src=[(LG, "('Dữ liệu của tôi được giữ bao lâu?', 'How long is my data kept?',", "('Dữ liệu của tôi được lưu trữ trong bao lâu?', 'How long is my data kept?',", 1),
        (LG, "P('Mỗi loại một thời hạn, ghi ở mục «Dữ liệu chúng tôi lưu» trong <a href=\"%s#du-lieu\" data-keep>Điều khoản</a>.' % TERMS,\n           'Each kind has its own keep time, listed under \"Data we keep\" in the <a href=\"%s#du-lieu\" data-keep>Terms</a>.' % TERMS)",
         "P('Hồ sơ người thuê được lưu đến khi bạn xóa. Tài khoản và dữ liệu của môi giới được lưu khi tài khoản còn hoạt động và được xóa trong vòng 30 ngày kể từ khi có yêu cầu, trừ bản ghi giao dịch và phí. Thời hạn của từng loại dữ liệu khác được nêu tại mục «Thu thập, sử dụng và lưu trữ dữ liệu» trong <a href=\"%s#du-lieu\" data-keep>Điều khoản</a>.' % TERMS,\n           'A renter profile is kept until you delete it. Agent accounts and data are kept while the account is active and deleted within 30 days of a request, except deal and fee records. Other keep times are listed under \"Collecting, using and keeping data\" in the <a href=\"%s#du-lieu\" data-keep>Terms</a>.' % TERMS)", 1)])
it('F23', 'faq', 'Dữ liệu · Liên hệ', 'P2', 'applied', f=LG,
   old_vi="('Liên hệ TrueNest thế nào?', … 'Gửi email tới hotro@truenest.vn.'",
   new_vi="('Làm thế nào để liên hệ TrueNest?', … 'Bạn gửi email tới hotro@truenest.vn.'",
   why='Câu hỏi khẩu ngữ.', ev='build_legal.py:344-345',
   src=[(LG, "('Liên hệ TrueNest thế nào?', 'How do I contact TrueNest?',\n         P('Gửi email tới ' + MAIL + '.',",
         "('Làm thế nào để liên hệ TrueNest?', 'How do I contact TrueNest?',\n         P('Bạn gửi email tới ' + MAIL + '.',", 1)])
it('F24', 'faq', 'Cuối trang · Còn thắc mắc', 'P1', 'applied', f=LG,
   old_vi='Chưa thấy câu bạn cần? · Hỏi thẳng Daisy trên Telegram, hoặc đọc Điều khoản đầy đủ.',
   new_vi='Bạn vẫn còn thắc mắc? · Môi giới có thể hỏi trực tiếp Daisy trên Telegram. Bạn cũng có thể gửi email tới hotro@truenest.vn hoặc đọc Điều khoản sử dụng đầy đủ.',
   old_en="Didn\\'t find your question? · Ask Daisy on Telegram, or read the full Terms.",
   new_en='Still have a question? · Agents can ask Daisy on Telegram. You can also email hotro@truenest.vn or read the full Terms of use.',
   why='Câu hỏi theo đề bài. Người thuê không dùng được Daisy (chỉ môi giới được mời) nên thêm email hỗ trợ.', ev='build_legal.py:355-357',
   src=[(LG, "L('Chưa thấy câu bạn cần?', 'Didn\\'t find your question?', 'h3')", "L('Bạn vẫn còn thắc mắc?', 'Still have a question?', 'h3')", 1),
        (LG, "P('Hỏi thẳng Daisy trên Telegram, hoặc đọc Điều khoản đầy đủ.', 'Ask Daisy on Telegram, or read the full Terms.')",
         "P('Môi giới có thể hỏi trực tiếp Daisy trên Telegram. Bạn cũng có thể gửi email tới ' + MAIL + ' hoặc đọc Điều khoản sử dụng đầy đủ.', 'Agents can ask Daisy on Telegram. You can also email ' + MAIL + ' or read the full Terms of use.')", 1)])
it('F25', 'faq', 'Đầu trang · mô tả', 'P2', 'applied', f=LG,
   old_vi='Câu trả lời ngắn về Daisy, Ember, phí và dữ liệu. Chi tiết đầy đủ ở trang Điều khoản.',
   new_vi='Giải đáp ngắn gọn về Daisy, Ember, chi phí và dữ liệu. Nội dung đầy đủ có tại trang Điều khoản sử dụng.',
   why='Tự nhiên hơn.', ev='build_legal.py:359')
it('F26', 'faq', 'Đầu trang · «Bản nháp · 03/12/2026»', 'NEEDS_OWNER_DECISION', 'owner',
   'Bản nháp · 03/12/2026 (cả Hỏi đáp và Điều khoản)', 'Cập nhật lần cuối: 03/12/2026',
   'Trang công khai mà ghi «Bản nháp» làm giảm độ tin cậy; nhưng chỉ đổi khi Khanh coi bản này là bản chính thức.', 'build_legal.py:272, 361',
   alts=['Hiệu lực từ: <ngày Khanh chọn>', 'Bản nháp · 03/12/2026 (giữ tới khi duyệt xong)'])

# ============================ DIEU KHOAN ============================
it('T01', 'terms', 'Đầu trang · mô tả', 'P1', 'applied', f=LG,
   old_vi='Viết ngắn, theo đúng cách Daisy và Ember đang chạy. Các con số trên trang này là con số thật trong hệ thống.',
   new_vi='Điều khoản được viết ngắn gọn, phản ánh đúng cách Daisy và Ember đang hoạt động. Các con số trên trang này là thông số đang áp dụng trong hệ thống.',
   old_en='Short, and written from how Daisy and Ember actually work. The numbers on this page are the ones the system uses.',
   new_en='Short, and written from how Daisy and Ember actually work. The numbers on this page are the settings the system currently applies.',
   why='Câu thiếu chủ ngữ. Lưu ý: số là giá trị mặc định trong code; giá trị trên prod nằm trong DB, chưa ai đối chiếu (xem X09).',
   ev='db/settings.py (mặc định)')
it('T02', 'terms', 'Mục 1 · tiêu đề + mở đầu', 'P1', 'applied', f=LG,
   old_vi='TrueNest là gì, điều khoản này áp dụng cho ai · TrueNest gồm các dịch vụ sau. Điều khoản này áp dụng cho mọi người dùng các dịch vụ đó.',
   new_vi='Phạm vi áp dụng · TrueNest cung cấp các dịch vụ dưới đây. Điều khoản sử dụng này áp dụng cho mọi người dùng các dịch vụ đó.',
   why='Tiêu đề dạng câu hỏi khẩu ngữ; văn phong điều khoản.', ev='build_legal.py:92-94',
   src=[(LG, "('pham-vi', 'TrueNest là gì, điều khoản này áp dụng cho ai', 'What TrueNest is, and who these terms cover',",
         "('pham-vi', 'Phạm vi áp dụng', 'Scope',", 1),
        (LG, 'TrueNest gồm các dịch vụ sau. Điều khoản này áp dụng cho mọi người dùng các dịch vụ đó.',
         'TrueNest cung cấp các dịch vụ dưới đây. Điều khoản sử dụng này áp dụng cho mọi người dùng các dịch vụ đó.', 1)])
it('T03', 'terms', 'Mục 1 · danh sách dịch vụ', 'P1', 'applied', f=LG,
   old_vi='Daisy: trợ lý Telegram và mini app cho môi giới… sau khi nối tài khoản. · Ember: … Ember sắp ra mắt. · Trang căn gửi khách … · Kho căn công khai …',
   new_vi='Daisy: trợ lý AI trên Telegram và mini app… Sau khi liên kết tài khoản… · Ember: … Ember hiện chưa mở cho người thuê. · Trang giới thiệu căn … · Kho căn công khai …',
   why='Thuật ngữ (liên kết tài khoản, trang giới thiệu căn); trạng thái Ember như D26.', ev='build_legal.py:95-102',
   src=[(LG, '<strong>Daisy</strong>: trợ lý Telegram và mini app cho môi giới cho thuê ở Đà Nẵng. Môi giới cũng gửi tin cho Daisy được qua Zalo hoặc WhatsApp sau khi nối tài khoản.',
         '<strong>Daisy</strong>: trợ lý AI trên Telegram và mini app dành cho môi giới cho thuê tại Đà Nẵng. Sau khi liên kết tài khoản, môi giới cũng có thể gửi tin cho Daisy qua Zalo hoặc WhatsApp.', 1),
        (LG, '<strong>Ember</strong>: trợ lý Telegram cho người thuê nhà. Ember sắp ra mắt.',
         '<strong>Ember</strong>: trợ lý AI trên Telegram dành cho người thuê nhà. Ember hiện chưa mở cho người thuê.', 1),
        (LG, '<strong>Ember</strong>: a Telegram assistant for renters. Ember is coming soon.',
         '<strong>Ember</strong>: an AI assistant on Telegram for renters. Ember is not yet open to renters.', 1),
        (LG, '<strong>Trang căn gửi khách</strong>: trang web môi giới gửi cho khách, mở không cần đăng nhập.',
         '<strong>Trang giới thiệu căn</strong>: trang web môi giới gửi cho khách, xem được mà không cần đăng nhập.', 1),
        (LG, '<strong>Kho căn công khai</strong>: trang web liệt kê căn đang cho thuê của các môi giới TrueNest, ai cũng xem được.',
         '<strong>Kho căn công khai</strong>: trang web công khai liệt kê các căn đang cho thuê của môi giới sử dụng TrueNest.', 1)])
it('T04', 'terms', 'Mục 1 · bên cung cấp', 'KEEP', 'keep', 'Bên cung cấp dịch vụ: TrueNest. Email liên hệ: hotro@truenest.vn.',
   why='Khanh quyết 03/12.', ev='build_legal.py:104')
it('T05', 'terms', 'Mục 2 · Điều kiện sử dụng', 'P1', 'applied', f=LG,
   old_vi='Ai được dùng · Giai đoạn này TrueNest chỉ mở cho môi giới được mời. Môi giới cần một tài khoản Telegram. Ember sẽ mở cho người thuê sau. · Người dùng phải đủ 18 tuổi. Môi giới tự chịu trách nhiệm tuân thủ quy định về hành nghề môi giới.',
   new_vi='Điều kiện sử dụng · Trong giai đoạn hiện tại, TrueNest chỉ mở cho môi giới được mời. Môi giới cần có tài khoản Telegram để sử dụng Daisy. Ember chưa mở cho người thuê. · Người dùng phải từ đủ 18 tuổi trở lên. Môi giới tự chịu trách nhiệm tuân thủ các quy định về hành nghề môi giới.',
   why='Tiêu đề theo đề bài; giữ nguyên nghĩa (18 tuổi, môi giới tự chịu trách nhiệm).', ev='build_legal.py:107-112',
   src=[(LG, "('tai-khoan', 'Ai được dùng', 'Who can use TrueNest',", "('tai-khoan', 'Điều kiện sử dụng', 'Eligibility',", 1),
        (LG, 'Giai đoạn này TrueNest chỉ mở cho môi giới được mời. Môi giới cần một tài khoản Telegram. Ember sẽ mở cho người thuê sau.',
         'Trong giai đoạn hiện tại, TrueNest chỉ mở cho môi giới được mời. Môi giới cần có tài khoản Telegram để sử dụng Daisy. Ember chưa mở cho người thuê.', 1),
        (LG, 'For now TrueNest is open to invited agents only. Agents need a Telegram account. Ember opens to renters later.',
         'For now TrueNest is open to invited agents only. Agents need a Telegram account to use Daisy. Ember is not yet open to renters.', 1),
        (LG, 'Người dùng phải đủ 18 tuổi. Môi giới tự chịu trách nhiệm tuân thủ quy định về hành nghề môi giới.',
         'Người dùng phải từ đủ 18 tuổi trở lên. Môi giới tự chịu trách nhiệm tuân thủ các quy định về hành nghề môi giới.', 1)])
it('T06', 'terms', 'Mục 3 · Gói dịch vụ', 'P0', 'applied', f=LG,
   old_vi='Miễn phí: 0 ₫. Không giới hạn số tin, … viết bài tiếng Việt và tiếng Anh. · Premium: 149.000 ₫/tháng… Thêm: báo căn mới khớp khách, tìm bằng câu nói thường, viết bài 5 ngôn ngữ… · Gói Premium không bao gồm việc giới thiệu khách… Phí khách TrueNest… · Premium trả trước từng 30 ngày…',
   new_vi='Miễn phí: 0 ₫. Không giới hạn tổng số tin đăng (giới hạn tần suất tại mục 5)… · Premium: 149.000 ₫/tháng… Bổ sung: thông báo khi có căn mới phù hợp với khách, tìm kiếm bằng ngôn ngữ tự nhiên, bài đăng thêm tiếng Trung, Hàn và Nga… · Gói Premium không miễn phí giới thiệu khách… · Gói Premium được thanh toán trước cho từng kỳ 30 ngày…',
   why='P1-E/F: «Không giới hạn số tin» cần dẫn tới giới hạn tần suất; Premium «viết bài 5 ngôn ngữ» thực chất là thêm 3 ngôn ngữ. Câu «không bao gồm việc giới thiệu khách» khó hiểu. Giá, thời hạn, không hoàn tiền giữ nguyên.',
   ev='db/gate.py:40-52; listings/listing_rules.py:1834-1836; db/brokers.py:215',
   src=[(LG, '<strong>Miễn phí</strong>: <span class="num">0 ₫</span>. Không giới hạn số tin, quản lý căn và khách, chọn căn gửi khách, viết bài tiếng Việt và tiếng Anh.',
         '<strong>Miễn phí</strong>: <span class="num">0 ₫</span>. Không giới hạn tổng số tin đăng (áp dụng giới hạn tần suất tại mục 5); quản lý căn và khách; chọn căn gửi khách; soạn bài đăng tiếng Việt và tiếng Anh.', 1),
        (LG, 'Unlimited posts, manage homes and clients, pick homes to send to clients, write posts in Vietnamese and English.',
         'No cap on the total number of posts (rate limits in section 5); manage homes and clients; pick homes to send to clients; posts in Vietnamese and English.', 1),
        (LG, 'Thêm: báo căn mới khớp khách, tìm bằng câu nói thường, viết bài 5 ngôn ngữ, đăng yêu cầu liên môi giới, mẫu tin riêng.',
         'Bổ sung: thông báo khi có căn mới phù hợp với khách, tìm kiếm bằng ngôn ngữ tự nhiên, bài đăng thêm tiếng Trung, Hàn và Nga, đăng yêu cầu liên môi giới, mẫu tin nhắn riêng, giới hạn <span class="num">30</span> căn mới mỗi giờ.', 1),
        (LG, 'Adds: alerts when a new home matches a client, search in plain words, posts in 5 languages, cross-agent requests, your own message templates.',
         'Adds: alerts when a new home matches a client, search in plain words, posts in Chinese, Korean and Russian too, cross-agent requests, your own message templates, up to <span class="num">30</span> new homes an hour.', 1),
        (LG, "P('Gói Premium không bao gồm việc giới thiệu khách từ hệ thống TrueNest. Phí khách TrueNest (%s hoa hồng) áp dụng cho mọi gói.' % RATE,\n         'Premium does not include clients introduced by TrueNest. The TrueNest client fee (%s of commission) applies to every plan.' % RATE)",
         "P('Gói Premium không miễn phí giới thiệu khách. Phí giới thiệu khách (%s hoa hồng) áp dụng cho mọi gói, kể cả Premium.' % RATE,\n         'Premium does not waive the client introduction fee. The fee (%s of commission) applies to every plan, including Premium.' % RATE)", 1),
        (LG, 'Premium trả trước từng 30 ngày, không tự gia hạn. Hết hạn thì tài khoản về gói Miễn phí. Không hoàn tiền tháng đã trả.',
         'Gói Premium được thanh toán trước cho từng kỳ 30 ngày và không tự động gia hạn. Khi hết hạn, tài khoản tự chuyển về gói Miễn phí. TrueNest không hoàn tiền cho kỳ đã thanh toán.', 1)])
it('T07', 'terms', 'Mục 4 · tiêu đề + mở đầu', 'P1', 'applied', f=LG,
   old_vi='Phí khách TrueNest · Đây là nguyên văn điều khoản phí môi giới đồng ý trong mini app (Cài đặt › Điều khoản, phiên bản 2026-12-01).',
   new_vi='Phí giới thiệu khách hàng · Dưới đây là nguyên văn điều khoản phí mà môi giới đã đồng ý trong mini app (Cài đặt › Điều khoản, phiên bản 2026-12-01).',
   why='Thuật ngữ theo đề bài. Không đổi nội dung 7 điều.', ev='db/broker_terms.py:20',
   src=[(LG, "('phi', 'Phí khách TrueNest', 'The TrueNest client fee',", "('phi', 'Phí giới thiệu khách hàng', 'Client introduction fee',", 1),
        (LG, 'Đây là nguyên văn điều khoản phí môi giới đồng ý trong mini app (Cài đặt › Điều khoản, phiên bản 2026-12-01).',
         'Dưới đây là nguyên văn điều khoản phí mà môi giới đã đồng ý trong mini app (Cài đặt › Điều khoản, phiên bản 2026-12-01).', 1)])
it('T08', 'terms', 'Mục 4 · 7 điều phí (phiên bản 2026-12-01)', 'KEEP', 'keep',
   '7 điều phí chép nguyên văn từ db/broker_terms.py', why='Văn bản đã được môi giới đồng ý, lưu theo phiên bản (bảng broker_terms_acceptance chỉ thêm, chặn sửa/xóa). Không sửa; đề xuất cho phiên bản sau ở L01–L05.',
   ev='db/broker_terms.py:20-32; webapp/api.py:2160-2171')
it('T09', 'terms', 'Mục 4 · hạn chế khác khi quá hạn', 'P0', 'applied', f=LG,
   old_vi='Ngoài điều 5 · Khi có khoản phí quá hạn, môi giới gói Miễn phí vẫn gửi tin và ảnh cho Daisy được, nhưng tin mới được giữ ở dạng nháp cho tới khi bill được xác nhận. Trả lời khách, lịch xem, báo căn đã thuê vẫn dùng như thường. Môi giới Premium còn hạn vẫn đăng tin như thường.',
   new_vi='Các hạn chế khác khi quá hạn thanh toán · Ngoài việc tạm ngừng nhận khách TrueNest mới theo điều 5: tin mới được giữ ở dạng nháp cho tới khi chứng từ được xác nhận (không áp dụng cho Premium trả phí; thời gian dùng thử không được miễn); không đăng lại căn đã cho thuê hoặc đã hết hạn và không làm mới tin cũ; căn chỉ do môi giới đó đăng tạm ẩn khỏi kho công khai; không gửi đề xuất cho yêu cầu liên môi giới. Trả lời khách, lịch xem đã hẹn và báo căn đã cho thuê vẫn dùng như thường.',
   why='P0-C: liệt kê thiếu bốn hạn chế có trong code; «Premium còn hạn» sai với thời gian dùng thử (code chỉ miễn Premium trả phí).',
   ev='listings/write_core.py:79-92; db/listing_rules.py:1095-1108, 1127-1130; listings/feat_stale.py:399; db/public_stock.py:143-150; db/match.py:1304-1311; tests/test_debtgate_01_12.py:861-882',
   src=[(LG, "L('Ngoài điều 5', 'Besides article 5', 'h3')", "L('Các hạn chế khác khi quá hạn thanh toán', 'Other limits while a fee is overdue', 'h3')", 1),
        (LG, "+ P('Khi có khoản phí quá hạn, môi giới gói Miễn phí vẫn gửi tin và ảnh cho Daisy được, nhưng tin mới được giữ ở dạng nháp cho tới khi bill được xác nhận. '\n         'Trả lời khách, lịch xem, báo căn đã thuê vẫn dùng như thường. Môi giới Premium còn hạn vẫn đăng tin như thường.',\n         'With an overdue fee, a Free agent can still send posts and photos to Daisy, but new homes are kept as drafts until the receipt is confirmed. '\n         'Replying to clients, viewings and marking homes rented work as usual. An agent with active Premium keeps posting as usual.')",
         "+ P('Ngoài việc tạm ngừng nhận khách TrueNest mới theo điều 5, khi có khoản phí quá hạn:', 'Besides article 5 (no new TrueNest clients), while a fee is overdue:')\n"
         "     + UL([('Môi giới vẫn gửi tin và ảnh cho Daisy được, nhưng tin mới được giữ ở dạng nháp cho tới khi chứng từ thanh toán được xác nhận. Hạn chế này không áp dụng cho môi giới đang dùng gói Premium trả phí; thời gian dùng thử không được miễn.',\n"
         "            'You can still send posts and photos to Daisy, but new homes are kept as drafts until the receipt is confirmed. This does not apply to agents on paid Premium; a trial does not count.'),\n"
         "           ('Không đăng lại căn đã cho thuê hoặc đã hết hạn, và không làm mới tin cũ.', 'Rented or expired homes cannot be re-listed, and old listings cannot be refreshed.'),\n"
         "           ('Căn chỉ do môi giới đó đăng được tạm ẩn khỏi kho căn công khai.', 'Homes posted only by that agent are hidden from the public list for now.'),\n"
         "           ('Không gửi đề xuất cho yêu cầu liên môi giới.', 'No offers can be sent to cross-agent requests.'),\n"
         "           ('Trả lời khách, lịch xem đã hẹn và báo căn đã cho thuê vẫn dùng như thường.', 'Replying to clients, booked viewings and marking homes rented work as usual.')])", 1)])
it('T10', 'terms', 'Mục 4 · giai đoạn thử nghiệm', 'P2', 'applied', f=LG,
   old_vi='Giai đoạn thử nghiệm: TrueNest chưa thu phí này.', new_vi='Trong giai đoạn thử nghiệm, TrueNest chưa thu khoản phí này.',
   why='Khớp mặc định code: TRUENEST_FEE_ENABLED = False.', ev='db/settings.py:74; db/deal_source.py:62-68',
   src=[(LG, "P('<strong>Giai đoạn thử nghiệm:</strong> TrueNest chưa thu phí này.',", "P('<strong>Giai đoạn thử nghiệm:</strong> TrueNest chưa thu khoản phí này.',", 1)])
it('T11', 'terms', 'Mục 5 · giới hạn sử dụng', 'P2', 'applied', f=LG,
   old_vi='Để giữ dịch vụ ổn định cho mọi người, Daisy có các giới hạn sau: · Đăng tối đa 10 tin mỗi giờ (Premium: 30). · 5 tin không liên quan tới cho thuê nhà trong 60 phút được tính là một vi phạm.',
   new_vi='Để bảo đảm dịch vụ vận hành ổn định cho mọi người dùng, Daisy áp dụng các giới hạn sau: · Đăng tối đa 10 căn mới mỗi giờ (gói Premium: 30). · Gửi 5 tin nhắn không liên quan đến cho thuê nhà trong vòng 60 phút được tính là một lần vi phạm.',
   why='Đồng bộ «căn mới» với bản tiếng Anh; câu đủ chủ ngữ. Số giữ nguyên.', ev='db/settings.py:108-114',
   src=[(LG, 'Để giữ dịch vụ ổn định cho mọi người, Daisy có các giới hạn sau:', 'Để bảo đảm dịch vụ vận hành ổn định cho mọi người dùng, Daisy áp dụng các giới hạn sau:', 1),
        (LG, "'Đăng tối đa <span class=\"num\">10</span> tin mỗi giờ (Premium: <span class=\"num\">30</span>).'",
         "'Đăng tối đa <span class=\"num\">10</span> căn mới mỗi giờ (gói Premium: <span class=\"num\">30</span>).'", 1),
        (LG, "'<span class=\"num\">5</span> tin không liên quan tới cho thuê nhà trong <span class=\"num\">60</span> phút được tính là một vi phạm.'",
         "'Gửi <span class=\"num\">5</span> tin nhắn không liên quan đến cho thuê nhà trong vòng <span class=\"num\">60</span> phút được tính là một lần vi phạm.'", 1)])
it('T12', 'terms', 'Mục 5 · Xử lý vi phạm', 'P0', 'applied', f=LG,
   old_vi='Khi vi phạm · Từ vi phạm thứ 4, tài khoản tạm ngừng đăng tin 7 ngày rồi tự mở lại. · Vi phạm hết được tính sau 30 ngày. · Đăng căn không có thật, tin sai sự thật, hoặc gian lận phí: TrueNest có thể khoá tài khoản.',
   new_vi='Xử lý vi phạm · Lần 1: cảnh báo. Lần 2: tạm khóa 1 giờ. Lần 3: tạm khóa 24 giờ. · Từ lần 4: với tin không liên quan đến cho thuê nhà, tạm khóa 7 ngày, sau đó quyền sử dụng được tự động khôi phục; với các vi phạm khác (gửi tin quá nhanh, gửi tin trùng lặp), tài khoản bị khóa và không tự mở lại. · Trong thời gian bị khóa, Daisy không xử lý tin nhắn và mini app không cho thay đổi dữ liệu. · Một lần vi phạm hết được tính sau 30 ngày không vi phạm thêm. · (giữ) Đăng căn không có thật, tin sai sự thật, hoặc gian lận phí: TrueNest có thể khóa tài khoản.',
   why='P1-H nhưng sai nghĩa nên xếp P0: Khanh quyết 03/12 «ghi đúng luật trong db/spam.py». Câu cũ sai ba chỗ: lần 1–3 cũng có xử lý; khóa chặn gần như mọi thao tác chứ không chỉ đăng tin; vi phạm loại khác từ lần 4 là khóa hẳn, không tự mở.',
   ev='db/spam.py:9,13,115-126,166-192,373-378; bot.py:1089-1093; webapp/server.py:214-224',
   src=[(LG, "+ L('Khi vi phạm', 'Violations', 'h3')", "+ L('Xử lý vi phạm', 'Handling violations', 'h3')", 1),
        (LG, "+ UL([('Từ vi phạm thứ <span class=\"num\">4</span>, tài khoản tạm ngừng đăng tin <span class=\"num\">7</span> ngày rồi tự mở lại.',\n            'From the <span class=\"num\">4th</span> violation, the account cannot post for <span class=\"num\">7</span> days, then reopens by itself.'),\n           ('Vi phạm hết được tính sau <span class=\"num\">30</span> ngày.', 'A violation stops counting after <span class=\"num\">30</span> days.'),",
         "+ UL([('Lần vi phạm thứ <span class=\"num\">1</span>: cảnh báo. Lần <span class=\"num\">2</span>: tạm khóa <span class=\"num\">1</span> giờ. Lần <span class=\"num\">3</span>: tạm khóa <span class=\"num\">24</span> giờ.',\n"
         "            '1st violation: a warning. 2nd: locked for <span class=\"num\">1</span> hour. 3rd: locked for <span class=\"num\">24</span> hours.'),\n"
         "           ('Từ lần thứ <span class=\"num\">4</span>: nếu vi phạm là gửi tin không liên quan đến cho thuê nhà, tài khoản bị tạm khóa <span class=\"num\">7</span> ngày, sau thời hạn này quyền sử dụng được tự động khôi phục; với các vi phạm khác (gửi tin quá nhanh, gửi tin trùng lặp), tài khoản bị khóa và không tự mở lại.',\n"
         "            'From the <span class=\"num\">4th</span>: for messages unrelated to renting, the account is locked for <span class=\"num\">7</span> days and then restored automatically; for other violations (sending too fast, duplicate messages), the account is locked and does not reopen by itself.'),\n"
         "           ('Trong thời gian bị khóa, Daisy không xử lý tin nhắn và mini app không cho thay đổi dữ liệu.', 'While locked, Daisy does not handle messages and the mini app does not allow changes.'),\n"
         "           ('Một lần vi phạm hết được tính sau <span class=\"num\">30</span> ngày không vi phạm thêm.', 'A violation stops counting after <span class=\"num\">30</span> days without a new one.'),", 1),
        (LG, "('Đăng căn không có thật, tin sai sự thật, hoặc gian lận phí: TrueNest có thể khoá tài khoản.',",
         "('Đăng căn không có thật, đăng tin sai sự thật hoặc gian lận phí: TrueNest có thể khóa tài khoản.',", 1)])
it('T13', 'terms', 'Mục 6 · Tin đăng, trang giới thiệu căn, kho', 'P1', 'applied', f=LG,
   old_vi='Tin đăng, trang căn và kho công khai · Căn đang đăng … được đưa lên kho công khai… · Kho hiện: … · Kho không hiện: … · Căn rời kho … · Trang căn môi giới gửi … Link mở được … huỷ link … · Môi giới chịu trách nhiệm tin đăng đúng sự thật và có quyền đăng ảnh. TrueNest được tóm tắt, dịch…',
   new_vi='Tin đăng, trang giới thiệu căn và kho căn công khai · (câu đủ chủ ngữ, thuật ngữ hiển thị / đường dẫn / trang giới thiệu căn; nghĩa giữ nguyên)',
   why='Khẩu ngữ «hiện», «rời kho», «link». Không đổi phạm vi quyền của TrueNest (tóm tắt, dịch, hiển thị, gỡ tin).',
   ev='db/public_stock.py:1-43; db/share.py:23,276-282; webapp/share.py:693-707',
   src=[(LG, "('noi-dung', 'Tin đăng, trang căn và kho công khai', 'Posts, home pages and the public list',",
         "('noi-dung', 'Tin đăng, trang giới thiệu căn và kho căn công khai', 'Posts, home pages and the public list',", 1),
        (LG, 'Căn đang đăng của môi giới TrueNest, có đủ thông tin và ảnh, được đưa lên kho công khai. Một căn có nhiều môi giới đăng thì kho hiện bản giá thấp nhất.',
         'Các căn đang đăng của môi giới TrueNest, có đủ thông tin và ảnh, được hiển thị trên kho căn công khai. Nếu một căn được nhiều môi giới đăng, kho chỉ hiển thị tin có giá thấp nhất.', 1),
        (LG, "('Kho hiện: giá, ảnh, thông số, bản đồ ở mức phường, tên công khai của môi giới.',",
         "('Thông tin được hiển thị: giá, ảnh, thông số, bản đồ ở mức phường và tên công khai của môi giới.',", 1),
        (LG, "('Kho không hiện: số điện thoại, Zalo, đường link, số nhà, tên đường, tòa nhà, ghi chú riêng, bài đăng gốc. Mọi dãy từ 8 chữ số trở lên bị xoá khỏi chữ hiển thị.',",
         "('Thông tin không hiển thị: số điện thoại, Zalo, đường dẫn, số nhà, tên đường, tòa nhà, ghi chú riêng và bài đăng gốc. Mọi dãy từ 8 chữ số trở lên đều bị xóa khỏi nội dung hiển thị.',", 1),
        (LG, "('Căn rời kho khi không còn ở trạng thái đang đăng.',", "('Căn được gỡ khỏi kho khi không còn ở trạng thái đang đăng.',", 1),
        (LG, "L('Trang căn gửi khách', 'Home pages sent to clients', 'h3')", "L('Trang giới thiệu căn', 'Home pages sent to clients', 'h3')", 1),
        (LG, "'Trang căn môi giới gửi cho khách hiện tên, số điện thoại và Zalo của môi giới gửi, để khách liên hệ thẳng. Link mở được trong <span class=\"num\">%d</span> ngày; môi giới huỷ link được bất cứ lúc nào.' % TTL",
         "'Trang giới thiệu căn mà môi giới gửi cho khách hiển thị tên, số điện thoại và Zalo của môi giới đó để khách liên hệ trực tiếp. Đường dẫn có hiệu lực trong <span class=\"num\">%d</span> ngày; môi giới có thể hủy đường dẫn bất cứ lúc nào.' % TTL", 1),
        (LG, "P('Môi giới chịu trách nhiệm tin đăng đúng sự thật và có quyền đăng ảnh. TrueNest được tóm tắt, dịch, hiển thị tin trong dịch vụ, và gỡ tin sai hoặc vi phạm.',",
         "P('Môi giới chịu trách nhiệm bảo đảm tin đăng đúng sự thật và có quyền đăng các hình ảnh trong tin. TrueNest được tóm tắt, dịch, hiển thị tin đăng trong phạm vi dịch vụ, và gỡ tin sai sự thật hoặc vi phạm điều khoản.',", 1)])
it('T14', 'terms', 'Mục 7 · Người thuê nhà', 'P0', 'applied', f=LG,
   old_vi='Ember nói chuyện bằng tiếng Việt, Anh, Nga, Trung và Hàn. · Khi bạn xin xem căn từ kho công khai, số điện thoại chỉ mở cho môi giới sau khi đã chốt giờ xem. · Bạn xoá hồ sơ thuê bất cứ lúc nào… · TrueNest miễn phí cho người thuê. · TrueNest không là bên liên quan trong hợp đồng thuê. Hợp đồng, tiền cọc và tiền thuê là thoả thuận giữa người thuê, môi giới và chủ nhà.',
   new_vi='Ember hỗ trợ tiếng Việt, Anh, Nga, Trung và Hàn. · Số điện thoại của người thuê chỉ được chia sẻ với môi giới khi môi giới xác nhận giờ xem, dù người thuê tìm nhà qua Ember hay xin xem căn từ kho căn công khai. Khi đặt lịch trên trang giới thiệu căn do môi giới gửi, số điện thoại được lưu ngay và hiện với môi giới khi môi giới xác nhận giờ xem, hoặc hiện ngay nếu người thuê đã là khách của môi giới đó. · Người thuê có thể xóa hồ sơ thuê bất cứ lúc nào… · Người thuê sử dụng TrueNest miễn phí. · TrueNest không phải là một bên tham gia hợp đồng thuê nhà. Hợp đồng, tiền cọc và tiền thuê do người thuê, môi giới và chủ nhà tự thỏa thuận.',
   why='P0-A: điều khoản chỉ nói luồng kho, bỏ sót luồng Ember và trang giới thiệu căn. Chủ thể «bạn» → «người thuê» cho văn phong điều khoản. Câu «không phải là một bên tham gia hợp đồng thuê nhà» theo đề bài, khớp bản tiếng Anh «not a party to the lease».',
   ev='renter/renter_schedule.py:1021-1024; db/share.py:408-430, 650, 676-690; renter/renter_text.py:1915',
   src=[(LG, "('Ember nói chuyện bằng tiếng Việt, Anh, Nga, Trung và Hàn.',", "('Ember hỗ trợ tiếng Việt, Anh, Nga, Trung và Hàn.',", 1),
        (LG, "('Khi bạn xin xem căn từ kho công khai, số điện thoại chỉ mở cho môi giới sau khi đã chốt giờ xem.', 'When you ask to view a home from the public list, your number opens to the agent only once a viewing time is set.'),",
         "('Số điện thoại của người thuê chỉ được chia sẻ với môi giới khi môi giới xác nhận giờ xem, dù người thuê tìm nhà qua Ember hay xin xem căn từ kho căn công khai. Khi đặt lịch trên trang giới thiệu căn do môi giới gửi, số điện thoại được lưu ngay và hiện với môi giới khi môi giới xác nhận giờ xem, hoặc hiện ngay nếu người thuê đã là khách của môi giới đó.',\n"
         "          'A renter\\'s phone number is shared with an agent only when the agent confirms a viewing time, whether the renter searches through Ember or asks to view a home from the public list. When booking on a home page an agent sent, the number is saved at once and shown to the agent when they confirm a time, or right away if the renter is already that agent\\'s client.'),", 1),
        (LG, "('Bạn xoá hồ sơ thuê bất cứ lúc nào bằng nút «Xóa hồ sơ của tôi».',", "('Người thuê có thể xóa hồ sơ thuê bất cứ lúc nào bằng nút «Xóa hồ sơ của tôi».',", 1),
        (LG, "+ P('TrueNest miễn phí cho người thuê.', 'TrueNest is free for renters.')", "+ P('Người thuê sử dụng TrueNest miễn phí.', 'TrueNest is free for renters.')", 1),
        (LG, "P('TrueNest không là bên liên quan trong hợp đồng thuê. Hợp đồng, tiền cọc và tiền thuê là thoả thuận giữa người thuê, môi giới và chủ nhà.',",
         "P('TrueNest không phải là một bên tham gia hợp đồng thuê nhà. Hợp đồng, tiền cọc và tiền thuê do người thuê, môi giới và chủ nhà tự thỏa thuận.',", 1)])
it('T15', 'terms', 'Mục 8 · tiêu đề + Dữ liệu được thu thập', 'P1', 'applied', f=LG,
   old_vi='Dữ liệu chúng tôi lưu · Lưu gì · (6 dòng liệt kê)', new_vi='Thu thập, sử dụng và lưu trữ dữ liệu · Dữ liệu được thu thập · (6 dòng, câu đầy đủ hơn; «ảnh bill» → chứng từ thanh toán)',
   why='Tiêu đề theo đề bài. Không thêm, bớt loại dữ liệu.', ev='db/core.py:28-299, 437-448',
   src=[(LG, "('du-lieu', 'Dữ liệu chúng tôi lưu', 'Data we keep',", "('du-lieu', 'Thu thập, sử dụng và lưu trữ dữ liệu', 'Collecting, using and keeping data',", 1),
        (LG, "L('Lưu gì', 'What we keep', 'h3')", "L('Dữ liệu được thu thập', 'What we collect', 'h3')", 1),
        (LG, "('Môi giới: tên, tên Telegram, số điện thoại, Zalo, Facebook nếu điền.',", "('Môi giới: họ tên, tên người dùng Telegram, số điện thoại; Zalo và Facebook nếu môi giới cung cấp.',", 1),
        (LG, "('Khách của môi giới: tên, số điện thoại, ngân sách, khu vực, yêu cầu.',", "('Khách của môi giới: họ tên, số điện thoại, ngân sách, khu vực và nhu cầu.',", 1),
        (LG, "('Lịch xem, giao dịch (hoa hồng, đã trả), ảnh bill phí.',", "('Lịch xem; giao dịch (hoa hồng, tình trạng thanh toán); hình ảnh chứng từ thanh toán phí.',", 1),
        (LG, "('Người thuê: tên, số điện thoại, tin nhắn mô tả nhu cầu, yêu cầu đã tách.',", "('Người thuê: họ tên, số điện thoại, tin nhắn mô tả nhu cầu và các yêu cầu hệ thống ghi nhận từ tin nhắn đó.',", 1),
        (LG, "('Khách đặt lịch qua trang căn: tên, số điện thoại, ngày muốn xem, ghi chú.',", "('Người đặt lịch qua trang giới thiệu căn: họ tên, số điện thoại, ngày muốn xem và ghi chú.',", 1)])
it('T16', 'terms', 'Mục 8 · Các bên tiếp nhận dữ liệu', 'P0', 'applied', f=LG,
   old_vi='Gửi cho ai · Telegram, Zalo, WhatsApp … giữa bạn và Daisy hoặc Ember. · Anthropic … xét ảnh bill. · Google Maps: ảnh bản đồ của căn.',
   new_vi='Các bên tiếp nhận và xử lý dữ liệu · Môi giới: nhận nhu cầu của người thuê (không kèm liên hệ) và nhận số điện thoại theo quy tắc tại mục 7. · Telegram, Zalo, WhatsApp … giữa người dùng và Daisy hoặc Ember. · Anthropic … kiểm tra hình ảnh chứng từ thanh toán phí của môi giới. · Google Maps: hiển thị bản đồ vị trí căn.',
   why='P0-D: liệt kê các bên tiếp cận dữ liệu nhưng bỏ sót bên nhận dữ liệu người thuê nhiều nhất là môi giới. Tiêu đề theo đề bài.',
   ev='renter/renter_schedule.py:128-131, 1021-1060; account/bill_vision.py:5-22; geo/map_service.py:20, webapp/share.py:311, webapp/kho_public.py:224',
   src=[(LG, "+ L('Gửi cho ai', 'Who else handles it', 'h3')", "+ L('Các bên tiếp nhận và xử lý dữ liệu', 'Who receives and handles data', 'h3')", 1),
        (LG, "+ UL([('Telegram, Zalo, WhatsApp: để chuyển tin nhắn và ảnh giữa bạn và Daisy hoặc Ember.', 'Telegram, Zalo, WhatsApp: to carry messages and photos between you and Daisy or Ember.'),",
         "+ UL([('Môi giới: nhận nhu cầu của người thuê (không kèm liên hệ) và nhận số điện thoại của người thuê theo quy tắc tại mục 7.', 'Agents: receive a renter\\'s needs (without contact details) and the renter\\'s phone number under the rules in section 7.'),\n"
         "           ('Telegram, Zalo, WhatsApp: để chuyển tin nhắn và ảnh giữa người dùng và Daisy hoặc Ember.', 'Telegram, Zalo, WhatsApp: to carry messages and photos between users and Daisy or Ember.'),", 1),
        (LG, "('Anthropic (mô hình AI Claude): để đọc bài đăng, yêu cầu thuê, dịch bài và xét ảnh bill.', 'Anthropic (the Claude AI model): to read posts and rental requests, translate posts and check receipt photos.'),",
         "('Anthropic (mô hình AI Claude): để đọc bài đăng và yêu cầu thuê, dịch bài đăng và kiểm tra hình ảnh chứng từ thanh toán phí của môi giới.', 'Anthropic (the Claude AI model): to read posts and rental requests, translate posts and check agents\\' fee receipt photos.'),", 1),
        (LG, "('Google Maps: ảnh bản đồ của căn.', 'Google Maps: map images for homes.')", "('Google Maps: hiển thị bản đồ vị trí căn.', 'Google Maps: map images for homes.')", 1)])
it('T17', 'terms', 'Mục 8 · Thời hạn lưu trữ + Xóa dữ liệu', 'P0', 'applied', f=LG,
   old_vi='Giữ bao lâu · … Hồ sơ người thuê: tới khi bạn xoá. · Tài khoản môi giới…: giữ khi tài khoản còn hoạt động; xoá trong 30 ngày sau khi bạn yêu cầu… · Xoá dữ liệu · Người thuê: nút «Xóa hồ sơ của tôi» đóng … Thông tin đã chuyển cho môi giới được ẩn danh nhưng vẫn giữ bản ghi đã giới thiệu… · Môi giới muốn xoá …',
   new_vi='Thời hạn lưu trữ dữ liệu · … Hồ sơ người thuê: lưu đến khi người thuê xóa. · Tài khoản môi giới…: lưu trong thời gian tài khoản còn hoạt động và xóa trong vòng 30 ngày kể từ khi môi giới yêu cầu… · Xóa dữ liệu · Người thuê: … xóa họ tên, số điện thoại, tin nhắn gốc và nhu cầu. Thông tin trong danh sách khách của môi giới được ẩn danh. Bản ghi những lần số điện thoại đã được chia sẻ với môi giới vẫn được giữ ở dạng ẩn danh, vì đó là căn cứ tính phí giới thiệu khách. · Môi giới muốn xóa …',
   why='P0-D: phân biệt rõ xóa / ẩn danh / giữ lại theo đúng code; chủ thể nhất quán (người thuê, môi giới).',
   ev='renter/renter_profile.py:98-154 (144-147)',
   src=[(LG, "+ L('Giữ bao lâu', 'How long we keep it', 'h3')", "+ L('Thời hạn lưu trữ dữ liệu', 'How long data is kept', 'h3')", 1),
        (LG, "('Hồ sơ người thuê: tới khi bạn xoá.', 'Renter profile: until you delete it.'),", "('Hồ sơ người thuê: lưu đến khi người thuê xóa.', 'Renter profile: until the renter deletes it.'),", 1),
        (LG, "('Tài khoản môi giới, căn, khách, giao dịch: giữ khi tài khoản còn hoạt động; xoá trong <span class=\"num\">30</span> ngày sau khi bạn yêu cầu, trừ bản ghi giao dịch và phí cần giữ làm căn cứ.',",
         "('Tài khoản môi giới, căn, khách, giao dịch: lưu trong thời gian tài khoản còn hoạt động và xóa trong vòng <span class=\"num\">30</span> ngày kể từ khi môi giới yêu cầu, trừ bản ghi giao dịch và phí cần lưu làm căn cứ.',", 1),
        (LG, "+ L('Xoá dữ liệu', 'Deleting your data', 'h3')", "+ L('Xóa dữ liệu', 'Deleting data', 'h3')", 1),
        (LG, "+ P('Người thuê: nút «Xóa hồ sơ của tôi» đóng các yêu cầu đang mở và xoá tên, số điện thoại, tin nhắn gốc, yêu cầu. Thông tin đã chuyển cho môi giới được ẩn danh nhưng vẫn giữ bản ghi đã giới thiệu, vì đó là căn cứ tính phí.',",
         "+ P('Người thuê: nút «Xóa hồ sơ của tôi» đóng các yêu cầu đang mở và xóa họ tên, số điện thoại, tin nhắn gốc và nhu cầu. Thông tin trong danh sách khách của môi giới được ẩn danh. Bản ghi những lần số điện thoại đã được chia sẻ với môi giới vẫn được giữ ở dạng ẩn danh, vì đó là căn cứ tính phí giới thiệu khách.',", 1),
        (LG, "+ P('Môi giới muốn xoá tài khoản và dữ liệu: gửi yêu cầu tới email liên hệ ở mục 1, TrueNest xử lý trong <span class=\"num\">30</span> ngày.',",
         "+ P('Môi giới muốn xóa tài khoản và dữ liệu có thể gửi yêu cầu tới email liên hệ tại mục 1; TrueNest xử lý yêu cầu trong vòng <span class=\"num\">30</span> ngày.',", 1)])
it('T18', 'terms', 'Mục 8 · Nhật ký trả lời 180 ngày', 'NEEDS_OWNER_DECISION', 'owner',
   'Nhật ký trả lời: 180 ngày.', '(chọn) Sửa code cho việc xóa sau 180 ngày thật sự chạy, rồi giữ câu; hoặc bỏ dòng này tới khi có job xóa.',
   'Hàm xóa sau 180 ngày có định nghĩa nhưng không nơi nào gọi: trang đang hứa một thời hạn hệ thống không thi hành. Thêm: số liệu kho (90 ngày) chỉ xóa khi có sự kiện mới trong ngày, không phải job theo lịch.',
   'db/reply_log.py:102 (purge_old không có nơi gọi); db/kho_metrics.py:24,106',
   alts=['Bỏ dòng «Nhật ký trả lời: 180 ngày» khỏi Điều khoản tới khi có job xóa', 'Giữ nguyên câu (chấp nhận lệch với code)'])
it('T19', 'terms', 'Mục 9 · Trách nhiệm + Thay đổi + Luật áp dụng', 'P2', 'applied', f=LG,
   old_vi='… TrueNest không chịu trách nhiệm về căn… · Thay đổi, tạm ngừng, chấm dứt · Đổi điều khoản chung … · Bạn ngừng dùng TrueNest bất cứ lúc nào. · Áp dụng pháp luật Việt Nam. Tranh chấp được thương lượng trước; không thương lượng được thì đưa ra toà án có thẩm quyền.',
   new_vi='… TrueNest không chịu trách nhiệm đối với căn… · Thay đổi điều khoản, tạm ngừng và chấm dứt tài khoản · Khi thay đổi điều khoản chung … · Người dùng có thể ngừng sử dụng TrueNest bất cứ lúc nào. · Điều khoản này được điều chỉnh bởi pháp luật Việt Nam. Tranh chấp trước hết được giải quyết bằng thương lượng; nếu không thương lượng được, tranh chấp được đưa ra tòa án có thẩm quyền.',
   why='Văn phong điều khoản; giữ nguyên nghĩa (7 ngày báo trước, không trần trách nhiệm, tòa án có thẩm quyền).', ev='build_legal.py:249-261 (quyết định Khanh 03/12)',
   src=[(LG, "P('Dịch vụ được cung cấp theo hiện trạng. TrueNest không chịu trách nhiệm về căn, tin đăng và giao dịch giữa các bên.',",
         "P('Dịch vụ được cung cấp theo hiện trạng. TrueNest không chịu trách nhiệm đối với căn, tin đăng và các giao dịch giữa các bên.',", 1),
        (LG, "+ L('Thay đổi, tạm ngừng, chấm dứt', 'Changes, suspension, closing', 'h3')", "+ L('Thay đổi điều khoản, tạm ngừng và chấm dứt tài khoản', 'Changes, suspension and closing', 'h3')", 1),
        (LG, "('Đổi điều khoản chung hoặc chấm dứt tài khoản: TrueNest báo qua Daisy trước <span class=\"num\">7</span> ngày và ghi ngày cập nhật trên trang này. Điều khoản phí theo điều 6 ở mục 4.',",
         "('Khi thay đổi điều khoản chung hoặc chấm dứt tài khoản, TrueNest thông báo qua Daisy trước <span class=\"num\">7</span> ngày và ghi ngày cập nhật trên trang này. Việc thay đổi điều khoản phí thực hiện theo điều 6 tại mục 4.',", 1),
        (LG, "('Bạn ngừng dùng TrueNest bất cứ lúc nào.', 'You can stop using TrueNest at any time.')", "('Người dùng có thể ngừng sử dụng TrueNest bất cứ lúc nào.', 'Users can stop using TrueNest at any time.')", 1),
        (LG, "P('Áp dụng pháp luật Việt Nam. Tranh chấp được thương lượng trước; không thương lượng được thì đưa ra toà án có thẩm quyền.',",
         "P('Điều khoản này được điều chỉnh bởi pháp luật Việt Nam. Tranh chấp trước hết được giải quyết bằng thương lượng; nếu không thương lượng được, tranh chấp được đưa ra tòa án có thẩm quyền.',", 1)])
it('T20', 'terms', 'Mục 5 vs mục 9 · khóa tài khoản khi gian lận', 'NEEDS_OWNER_DECISION', 'owner',
   'Mục 5: «Đăng căn không có thật, tin sai sự thật, hoặc gian lận phí: TrueNest có thể khóa tài khoản.» · Mục 9: «Gian lận phí hoặc đăng căn không có thật: TrueNest khóa tài khoản ngay.»',
   'Thống nhất một câu: «Đăng căn không có thật, đăng tin sai sự thật hoặc gian lận phí: TrueNest có thể khóa tài khoản ngay, không cần báo trước.»',
   'P1-H: hai mục nói hai mức khác nhau («có thể» vs «ngay») và hai danh sách hành vi khác nhau (mục 9 thiếu tin sai sự thật). Code: khóa vĩnh viễn chỉ do admin bấm (admin_lock), không tự động. Chọn mức là quyết định chính sách.',
   'db/spam.py:58; account/ops_signals_ai.py:289-293; build_legal.py:187, 257',
   alts=['Giữ «có thể khóa» ở cả hai mục (admin quyết từng ca)', 'Giữ «khóa ngay» ở cả hai mục và thêm «tin sai sự thật» vào mục 9'])
it('T21', 'terms', 'Mục 9 · Luật áp dụng / trách nhiệm', 'KEEP', 'keep', 'Không trần trách nhiệm; tòa án có thẩm quyền; không ghi Đà Nẵng',
   why='Khanh quyết 03/12, chỉ sửa văn phong (T19).', ev='build_legal.py:250-261')

# ============================ PHIEN BAN DIEU KHOAN PHI SAU (LEGAL) ============================
it('L01', 'terms', 'Điều khoản phí · điều 1 «Ngày giới thiệu»', 'LEGAL_REVIEW_REQUIRED', 'legal',
   '«Ngày giới thiệu» là ngày đầu tiên hệ thống TrueNest đưa khách tới anh/chị.',
   '«Ngày giới thiệu» là ngày TrueNest chia sẻ thông tin liên hệ của khách cho anh/chị, tức ngày anh/chị xác nhận giờ xem đầu tiên với khách đó.',
   'Code đếm 90 ngày từ lúc nhả liên hệ (contact_released_at), không phải từ lúc khách được «đưa tới» (đề xuất). Hai mốc lệch nhau vài ngày, ảnh hưởng ý nghĩa pháp lý của cửa sổ 90 ngày. Chỉ đề xuất cho phiên bản sau, không sửa bản 2026-12-01.',
   'db/deal_source.py:24,51; db/broker_terms.py:20')
it('L02', 'terms', 'Điều khoản phí · điều 2 câu Premium', 'LEGAL_REVIEW_REQUIRED', 'legal',
   'Gói Premium hiện tại không bao gồm việc giới thiệu khách từ hệ thống TrueNest.',
   'Gói Premium không miễn phí giới thiệu khách; phí tại điều này áp dụng cho cả gói Premium.',
   'Câu hiện tại dễ hiểu nhầm là Premium không được nhận khách TrueNest. Đề xuất cho phiên bản sau.', 'db/broker_terms.py')
it('L03', 'terms', 'Điều khoản phí · điều 4 «ảnh bill», «app»', 'LEGAL_REVIEW_REQUIRED', 'legal',
   'Anh/chị chuyển khoản tới tài khoản TrueNest ghi trong app, rồi gửi ảnh bill ở mục «Phí cần thanh toán». Khoản phí được tính là đã trả khi TrueNest xác nhận bill.',
   'Anh/chị chuyển khoản tới tài khoản TrueNest ghi trong ứng dụng, rồi gửi hình ảnh chứng từ thanh toán ở mục «Phí cần thanh toán». Khoản phí được tính là đã thanh toán khi TrueNest xác nhận chứng từ.',
   'Thuật ngữ theo đề bài. Không đổi nghĩa nhưng là văn bản đã được đồng ý nên phải ra phiên bản mới.', 'db/broker_terms.py')
it('L04', 'terms', 'Điều khoản phí · điều 6 «Khách đang dở luồng»', 'LEGAL_REVIEW_REQUIRED', 'legal',
   'Khách đang dở luồng không bị ảnh hưởng.', 'Khách đang được hỗ trợ không bị ảnh hưởng.',
   'Từ nội bộ «dở luồng». Đề xuất cho phiên bản sau.', 'db/broker_terms.py')
it('L05', 'terms', 'Điều khoản phí · điều 5 thiếu hạn chế', 'LEGAL_REVIEW_REQUIRED', 'legal',
   'Quá 7 ngày chưa trả: anh/chị tạm ngừng nhận khách TrueNest mới. (chỉ nêu một hạn chế)',
   'Bổ sung vào điều 5 các hạn chế đang chạy trong code (giữ nháp, ẩn khỏi kho, chặn đăng lại/làm mới, chặn đề xuất liên môi giới), hoặc dẫn chiếu sang mục «Các hạn chế khác khi quá hạn thanh toán».',
   'Văn bản môi giới đồng ý chỉ nói một hạn chế, nhưng code áp năm hạn chế. Rủi ro pháp lý: áp hạn chế chưa được đồng ý. Cần phiên bản mới và môi giới đồng ý lại.',
   'listings/write_core.py:79-92; db/public_stock.py:143-150; db/match.py:1304-1311')

# ============================ DOI CHIEU GIUA CAC TRANG ============================
it('X01', 'cross', 'A · Thời điểm chia sẻ số điện thoại người thuê', 'P0', 'applied',
   'Ba trang nói ba kiểu: «khi bạn đặt lịch» (Ember), «sau khi chốt giờ» (kho), «gửi thẳng cho môi giới» (trang giới thiệu căn).',
   'Một quy tắc: số chỉ chia sẻ khi môi giới xác nhận giờ xem, cho cả Ember và kho; trang giới thiệu căn lưu số ngay, che tới khi môi giới xác nhận, trừ khách quen của môi giới đó.',
   'Đã sửa ở E08, E14, F18, T14. Nguồn đúng là code: confirm() đặt contact_released_at; share booking che số theo contact_view.',
   'renter/renter_schedule.py:961,1021-1024; db/share.py:408-430,650,676-690,803-818')
it('X02', 'cross', 'B · Phí giới thiệu khách 30%', 'P0', 'applied',
   'FAQ: «căn bạn tự chốt thì không tính phí»; điều 1: «cho bất kỳ căn nào».',
   'Mọi trang: 30% hoa hồng (không phải tiền thuê), khách TrueNest, trong 90 ngày, mọi căn kể cả căn của môi giới, mọi gói, đang thử nghiệm chưa thu.',
   'Đã sửa ở F13, F14, F15, T06, T07. Hai điểm còn lại cần quyết: X05 (khách cũ đến lại qua Ember) và L01 (mốc ngày giới thiệu).',
   'db/deal_source.py:24,47-68,115-117; db/settings.py:74,77,80')
it('X03', 'cross', 'C · Quá hạn thanh toán', 'P0', 'applied',
   'FAQ chỉ nói một hạn chế; Điều khoản thiếu bốn hạn chế; «Premium còn hạn» gồm cả dùng thử.',
   'FAQ và Điều khoản liệt kê đủ năm hạn chế; miễn trừ giữ nháp chỉ cho Premium trả phí.',
   'Đã sửa ở F16, T09. Văn bản phí đã đồng ý (điều 5) vẫn thiếu: L05.', 'listings/write_core.py:79-92; db/listing_rules.py:1095-1130')
it('X04', 'cross', 'D · Xóa dữ liệu và quyền riêng tư', 'P0', 'applied',
   'FAQ hứa xóa hết; Điều khoản liệt kê bên nhận dữ liệu nhưng thiếu môi giới; một thời hạn lưu không được thi hành.',
   'FAQ và Điều khoản tách xóa / ẩn danh / giữ lại; thêm môi giới vào các bên tiếp nhận; thời hạn 180 ngày chờ Khanh quyết.',
   'Đã sửa ở F19, F22, T16, T17. Còn T18.', 'renter/renter_profile.py:98-154; db/reply_log.py:102')
it('X05', 'cross', 'B · Khách đã có của môi giới đến lại qua Ember', 'NEEDS_OWNER_DECISION', 'owner',
   'Code: nếu khách đã nằm trong danh sách của môi giới, sau đó gửi yêu cầu qua Ember và được ghép cho chính môi giới đó, giao dịch tính là khách TrueNest (có phí).',
   '(chọn) Giữ luật code và ghi rõ trên FAQ; hoặc đổi code để khách đã có trước của môi giới không tính phí.',
   'FAQ cũ hứa «khách bạn tự có thì không tính phí». Bản sửa F14 đã nói «khách không đến qua TrueNest», tránh hứa sai, nhưng chính sách cho ca này là quyết định của Khanh.',
   'renter/renter_schedule.py:1029-1040; db/deal_source.py:47-59',
   alts=['Giữ luật code, thêm vào FAQ: «Nếu khách đã có của bạn liên hệ lại qua Ember, giao dịch được tính là khách TrueNest.»',
         'Đổi code: khách đã có trong danh sách của môi giới trước ngày giới thiệu không tính phí (cần phiên bản điều khoản phí mới)'])
it('X06', 'cross', 'E · Giới hạn gói Miễn phí', 'P1', 'applied',
   '«Không giới hạn số tin» đứng cạnh «10 tin mỗi giờ» mà không giải thích.', 'Tách tổng số tin (không giới hạn) với giới hạn tần suất, ảnh, số căn mỗi lần gửi.',
   'Đã sửa ở F11, T06.', 'db/settings.py:108-120')
it('X07', 'cross', 'F · Tính năng Premium được quảng bá', 'P0', 'applied',
   'Landing quảng bá «Bài đăng 5 ngôn ngữ» và «Liên môi giới» như tính năng chung.', 'Ghi rõ phần thuộc Premium (tiếng Trung/Hàn/Nga, liên môi giới) ở landing và FAQ.',
   'Đã sửa ở D16, D20, F05, F11, F12. Các tính năng còn lại trên landing (khớp khách sau khi lưu, căn trùng, nhắc tin cũ, chấm điểm, nhóm, Dashboard) đều không có cổng gói.',
   'db/gate.py:40-52')
it('X08', 'cross', 'G/H/I · Thêm căn, khóa tài khoản, trạng thái triển khai', 'P1', 'applied',
   'Landing/FAQ «lưu thành một căn»; Điều khoản «tạm ngừng đăng tin»; Ember «sắp ra mắt / sẽ mở sau».',
   'Lưu nháp rồi xác nhận (D08, F06); thang xử lý vi phạm đúng code (T12); Ember «chưa mở cho người thuê» (D26, E03, T03, T05). Nhãn «Sắp ra mắt» chờ quyết (D27).',
   'Đã sửa phần chắc chắn; T20 và D27 chờ Khanh.', 'intake/feat_intake.py:5233-5272; db/spam.py:166-192')
it('X09', 'cross', 'Số liệu trên trang là giá trị mặc định trong code', 'NEEDS_OWNER_DECISION', 'owner',
   'Mọi con số (149.000 ₫, 14 ngày, 10/30 tin mỗi giờ, 500 ảnh, 5 căn, 3/10/6 giờ, 30%, 90 ngày, 7 ngày) lấy từ giá trị mặc định trong db/settings.py.',
   'Trước khi công bố: đối chiếu với giá trị cài đặt thật trên prod (bảng settings trong DB) — chưa ai đọc.',
   'Phiên này không đọc DB staging/prod (ràng buộc). Nếu prod đã chỉnh khác mặc định, trang sẽ sai số.', 'db/settings.py')
