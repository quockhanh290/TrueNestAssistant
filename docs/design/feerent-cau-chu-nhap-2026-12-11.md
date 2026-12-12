# FEERENT — câu chữ NHÁP, chờ Khanh duyệt nguyên văn (11/12/2026)

Chưa câu nào dưới đây tới môi giới. Công tắc `deal_source.FEE_BASIS` vẫn là `"commission"`. Khi Khanh duyệt xong
(và có ý kiến luật sư về Điều 63), một commit sẽ làm cùng lúc: bật `"rent"`, thay các câu cũ bằng câu dưới đây, nâng
phiên bản Điều khoản (mọi môi giới đồng ý lại), đổi mặc định tỉ lệ 30% → 25%.

`{rate}`, `{floor}`, `{cap}` là số đọc từ Quản trị (TERMSYNC): hôm nay 25%, 1.000.000 ₫, 30.000.000 ₫.

## A. Câu cũ phải thay (đang nói «% hoa hồng»)

| # | Chỗ | Câu cũ (rút gọn) | Câu mới đề xuất |
|---|---|---|---|
| A1 | Điều khoản Điều 8 (`db/broker_terms.py` ~372) | «phí bằng {rate} hoa hồng <<pn>> nhận được» | «phí bằng {rate} một tháng tiền nhà niêm yết của căn trên TrueNest, tối thiểu {floor} nhưng không quá {rate} tiền nhà, tối đa {cap}. Hợp đồng dưới 6 tháng: nửa phí. Gia hạn không tính thêm.» |
| A2 | Điều khoản dùng chung (`docs/legal/current/tos.vi.md:31`) | «Phí giới thiệu khách ({{fee_rate}} hoa hồng)» | «Phí giới thiệu khách ({{fee_rate}} một tháng tiền nhà)» |
| A3 | Ghi chú gói (`broker_terms.py` ~335) | «Phí khách TrueNest ({rate} hoa hồng) áp dụng cho mọi gói» | «Phí khách TrueNest ({rate} một tháng tiền nhà) áp dụng cho mọi gói» |
| A4 | Ô tick đồng ý (`webapp/broker_text.py:77`) | «gồm phí giới thiệu khách {rate} hoa hồng» | «gồm phí giới thiệu khách {rate} một tháng tiền nhà» |
| A5 | Tin bật thu phí (`broker_terms.py` ~126 notice_on_vi) | «{rate} hoa hồng cho giao dịch với khách…» | «{rate} một tháng tiền nhà cho giao dịch với khách…» |
| A6 | Tin đổi số (`terms_sync.change_text`) | «phí giới thiệu khách X% → Y% hoa hồng» | «phí giới thiệu khách X% → Y% một tháng tiền nhà» |
| A7 | Tin đổi số, ô mới | (chưa có) | «phí tối thiểu {cũ} → {mới}» · «phí tối đa {cũ} → {mới}» |
| A8 | Tin đồng ý lại (`db/consent.py:365`) | «phí giới thiệu khách {rate} hoa hồng; …» | «phí giới thiệu khách {rate} một tháng tiền nhà; …» |
| A9 | Bot hướng dẫn trả phí (`account/feat_payment.py:123`) | «chuyển phí platform (N% hoa hồng)» | «chuyển phí giới thiệu (N% một tháng tiền nhà)» |
| A10 | Gợi ý (`core/hints.py:37`) | «có phí 30% trên hoa hồng thực nhận» (số viết cứng) | «có phí {rate} một tháng tiền nhà» (đọc số Quản trị) |
| A11 | Landing (`landing/src/strings.json:800`) | «…% số hoa hồng bạn nhận được… Phí tính trên hoa hồng, không tính trên tiền thuê» | «Bạn trả TrueNest {rate} một tháng tiền nhà của căn, tối thiểu {floor}, tối đa {cap}; hợp đồng dưới 6 tháng chỉ một nửa.» |
| A12 | Landing :1016, :1060, :1516 | «phí bằng N% hoa hồng» | «phí bằng N% một tháng tiền nhà» |
| A13 | Bản tiếng Anh: `tos.en.md`, `i18n-en.js:1511`, notice_on_en, change_text en | «of commission» | «of one month's rent» |

## B. Câu mới trên phiếu ghi deal (khi bật)

| # | Chỗ | Câu đề xuất |
|---|---|---|
| B1 | Lỗi khi deal khách TrueNest không gắn căn có giá mà để trống tiền nhà | «Nhập tiền nhà mỗi tháng để tính phí giới thiệu.» |
| B2 | Dòng nhỏ dưới ô số tháng thuê | «Hợp đồng dưới 6 tháng: phí còn một nửa. Bỏ trống = tính đủ phí.» |
| B3 | Bỏ chú thích cũ «chỉ để ghi, không tính phí từ giá chốt» (`pages-forms-more.js` ~160) | thay bằng B2 |
| B4 | Bot ghi deal (`broker_clients/feat_deals.py`) chưa hỏi tiền nhà/số tháng | đề xuất: bot thêm nút «Mở phiếu đầy đủ» trỏ mini app khi deal khách TrueNest không có căn có giá (theo luật «chọn cụt chữ → mở app» 16/11) |

## C. Câu cho Khanh ở Quản trị (không tới môi giới, vẫn ghi để Khanh xem)

- Ô `TRUENEST_FEE_RATE`: «Phần trăm một tháng tiền nhà niêm yết TrueNest thu khi deal đến từ khách của TrueNest.»
- Ô sàn: «Phí tối thiểu (không vượt 25% tiền nhà).» Ô trần: «Phí tối đa; 0 = không trần.»
- Nhãn danh sách deal: «giá tự khai», «thiếu tiền nhà».
