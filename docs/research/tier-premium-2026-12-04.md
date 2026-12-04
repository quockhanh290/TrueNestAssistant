# Có nên thêm gói cao hơn Premium, kèm "báo khách chậm 30 phút" cho gói thường? (04/12/2026)

Câu hỏi của Khanh: tách một gói cao. Gói cao có trang kho riêng `/m/<username>`, cầu Zalo/WhatsApp và được báo khách ngay. Gói trả phí hiện tại thì bị báo khách chậm hơn 30 phút.

Lượt này chỉ nghiên cứu, không sửa code. Mỗi ý trong báo cáo mang một trong ba nhãn: **đã xác minh** (đọc code hoặc DB), **thiếu bằng chứng** (chưa có số), **chưa ai kiểm**.

---

## Kết luận ngắn

**Không nên làm như đề bài, ít nhất là bây giờ.** Có bốn lý do, xếp theo mức nặng:

1. **Chậm 30 phút đúng vào lúc lead còn đáng tiền nhất.**
   - Mỗi yêu cầu khách chỉ có 5 chỗ trả lời mỗi vòng, ai nhanh thì giữ chỗ.
   - Môi giới bị chậm 30 phút trên thực tế gần như **mất hẳn** lead, chứ không phải "thấy sau".
   - Họ sẽ thấy gói của mình bị phạt, không thấy mình được ưu đãi.
2. **Code đã có sẵn một cửa sổ 30 phút** cho môi giới có tin chất lượng tốt.
   - Thêm cửa sổ theo gói thì hai cửa sổ chồng nhau: môi giới gói thường có tin yếu có thể chờ tới 60 phút.
   - Nếu ít môi giới gói cao, khách có thể chờ thêm 30 phút mà không ai trả lời.
3. **Chưa có ai trả phí để mà chia tầng.**
   - DB local: 5 môi giới, cả 5 ở gói Free, 0 deal.
   - Số thật trên staging/prod: thiếu bằng chứng.
   - Ngày 29–30/10 đã gộp ba gói Free/Pro/Max về hai gói Free + Premium 149.000 ₫. Thêm gói thứ ba là đảo lại quyết định đó khi chưa có số mới.
4. **Đề bài lệch hiện trạng ở hai chỗ:**
   - Trang kho `/m/` **đã** là quyền Premium.
   - Báo khách từ bot khách hiện **không xét gói**: Free cũng nhận ngay.

   Vậy "gói trả phí hiện tại bị chậm 30 phút" nghĩa là lấy bớt một thứ Premium đang có (và Free đang có), không phải thêm quyền cho gói cao.

**Nên làm thay (phương án B bên dưới):** giữ hai gói. Đưa cầu Zalo/WA vào Premium, vì hiện cầu miễn phí mà tốn chi phí vận hành thật. Ưu tiên lead theo gói chỉ ở dạng **không chặn**: Premium được xếp trước trong hàng gửi, không ai bị trễ. Cửa sổ độc quyền ngắn theo gói (5–10 phút) để dành cho lúc có ≥ 10 môi giới trả phí, và phải qua cổng đo.

---

## 1. Hiện trạng code (đã xác minh, đọc code ngày 04/12, nhánh từ main `cb2ffce4`)

### 1.1 Các gói

| | Free | Premium |
|---|---|---|
| Giá | 0 | 149.000 ₫/tháng, chỉnh được ở trang quản trị (`db/settings.py:92`) |
| Dùng thử | — | 14 ngày, mỗi người một lần (`db/settings.py:95`, `db/gate.py:155-171`) |
| Gửi căn cho khách | không giới hạn (đúng quyết định 08/11; không còn bộ đếm gửi) | không giới hạn |
| Nhận khách từ bot khách | **có, ngay, như Premium** | có |
| Lịch xem, ghi deal, làm mới tin, nhắc theo dõi | có | có |
| Trang kho riêng `/m/` (`s_stock`) | không (trả 402, `webapp/broker_page.py:458`) | có |
| Báo "Căn vừa đăng hợp với N khách" (`match_notice`) | không | có |
| Lead liên môi giới «🎯 Có lead mới phù hợp» | 3 lượt thử | có |
| Mẫu tin, tìm bằng câu tự nhiên, đăng FB nhiều tiếng | không | có |
| Cầu Zalo/WhatsApp | **có, không kiểm gói** | có |

- Bảng quyền: `db/gate.py:40-53`. Gói hiệu lực: `db/gate.py:107-131`.
  - Khi bật PILOT_MODE, mọi môi giới thành Premium.
  - Còn hạn dùng thử cũng tính là Premium.
- Chỉ có 2 gói. `pro` và `max` là bí danh của `premium` (`db/brokers.py:181-187`). Commit `0026b8b4` ghi lý do: Khanh quyết 29–30/10 gộp về hai gói, bỏ hết chữ Pro/Max.
- Cầu Zalo/WA: các tệp `intake/feat_bridge*.py`, `feat_zalo.py`, `feat_whatsapp.py`, `db/bridge*.py`, `webapp/api_bridges.py` đều không kiểm gói.

### 1.2 Phí 30% không đi cùng gói

- Phí chỉ thu khi deal đến từ khách của TrueNest, trong 90 ngày (`db/deal_source.py:47-59`, `:100-118`).
- Phí áp dụng cho **mọi gói**. Code ghi rõ là cố ý không đọc gói Premium (`db/broker_terms.py:81-88`, `:131-135`).
- Công tắc `TRUENEST_FEE_ENABLED` **mặc định tắt** (`db/settings.py:74`). PILOT_MODE cũng tắt đòi phí, chỉ ghi số phí bóng (`db/deal_source.py:62-68`).
- Trạng thái công tắc trên prod/staging: thiếu bằng chứng (nằm trong DB, không đọc).
- Hệ quả cho câu hỏi này: nếu phí bị tắt (phiên fee-toggle đang khảo sát), doanh thu chỉ còn từ gói. Lúc đó ý tách gói có lý hơn về tiền. Nhưng 149.000 ₫ × số môi giới trả phí (hiện 0) vẫn là con số cần đo trước.

### 1.3 Ba đường báo khách, và đường nào là "báo khách"

| Đường | Câu báo | Ai nhận | Gói ảnh hưởng? |
|---|---|---|---|
| A. Khách bot khách → môi giới | «Có khách TrueNest mới hợp với căn của…» | Mọi môi giới có căn qua lọc cứng và điểm ≥ 40 (`db/renter_scan.py:239-244`); hàng gửi `send_queue`, theo thứ tự id, ≤ 25 tin/giây (`db/send_queue.py:14`) | **Không** |
| B. Lead liên môi giới | «🎯 Có lead mới phù hợp» | Môi giới có căn hợp, mỗi người ≤ 3 căn, ≤ 5 tin/24 giờ (`db/xbroker.py:28`, `:107-160`); thứ tự theo danh sách môi giới | Free chỉ có 3 lượt (`db/matching.py:902-918`); thứ tự và độ trễ không đổi |
| C. Căn mới hợp khách của chính mình | «Căn vừa đăng hợp với N khách…» | Chủ căn (`db/listing_match_notice.py:23-71`) | Chỉ Premium |

Đường quan trọng cho câu hỏi là **A**. Đường này có sẵn hai luật:

- **5 chỗ mỗi vòng** (`LEAD_BROKERS_PER_ROUND`, `db/settings.py:143`). Môi giới nào trả lời trước thì giữ chỗ. Đủ 5 thì người tới sau nhận «Yêu cầu này đã đủ môi giới trả lời» (`db/renter_scan.py:427-460`).
- **Cửa sổ ưu tiên 30 phút theo chất lượng tin** (`db/lead_priority.py:12-13`, `:98-112`, `:222-254`):
  - Trong 30 phút đầu, chỉ môi giới có tin đạt ≥ 50 điểm được gửi căn.
  - Người còn lại nhận câu "Lead mở cho anh/chị lúc HH:MM nếu còn chỗ".
  - Cửa sổ **chỉ bật khi có ít nhất một môi giới đủ điểm**. Không ai đủ điểm thì mở cho tất cả ngay, khách không phải chờ vô ích.
  - Cửa sổ dời theo giờ yên lặng của khách (`quiet_until`).
  - Tài khoản không giới hạn được miễn.

DB local (dữ liệu thử, không phải thị trường thật) cho thấy cửa sổ này đã chạy: 4 trong 12 vòng lead có `window_ends_at − first_sent_at = 1.800 giây`.

**Ý nghĩa:** đề xuất "Premium chậm 30 phút" thực chất là cửa sổ thứ hai, xét theo **gói** thay vì theo **chất lượng tin**, chồng lên cửa sổ có sẵn.

---

## 2. Dữ liệu

| Chỉ số | Số đo | Nhãn |
|---|---|---|
| Số môi giới (DB local Windows) | 5, cả 5 Free; 1 yêu cầu Premium đang chờ duyệt | đã xác minh, nhưng là dữ liệu thử |
| Yêu cầu khách | 12 yêu cầu, từ 04/11 tới 07/11 (1–6 mỗi ngày) | đã xác minh, dữ liệu thử |
| Lead khách → môi giới đã gửi | 5 tin, 4 yêu cầu, 2 môi giới | đã xác minh, dữ liệu thử |
| Thời gian từ lúc báo lead tới lúc môi giới trả lời | 57 giây, 59 giây, 203 giây (3 mẫu) | đã xác minh, dữ liệu thử; quá ít để kết luận |
| Deal | 0 | đã xác minh |
| Số môi giới trả phí, số lead mỗi ngày, thời gian phản hồi trên staging/prod | — | **thiếu bằng chứng**: không ghi và lượt này không đọc DB staging. Hiện đang thử 2–3 môi giới quen (quyết 27/11) |

Ba mẫu trả lời (1–3,5 phút) có một ý nghĩa: khi được báo ngay, môi giới trả lời trong vài phút. **Cả 5 chỗ có thể đầy trước khi cửa sổ 30 phút kết thúc.** Ý này cần đo lại trên staging trước khi dựa vào.

Câu đếm sẵn cho staging (chỉ đọc), nên chạy trước khi quyết:

```sql
-- yêu cầu khách mỗi ngày (giờ VN)
SELECT date(created_at,'unixepoch','+7 hours') d, COUNT(*) FROM renter_requests GROUP BY d;
-- thời gian từ lúc báo tới lúc môi giới trả lời
SELECT r.created_at - q.sent_at FROM match_responses r
  JOIN send_queue q ON q.request_id=r.request_id AND q.broker_id=r.responder_broker_id
  AND q.kind='renter_lead' WHERE q.status='sent';
-- vòng nào đầy 5 chỗ, sau bao lâu
SELECT match_request_id, full_at - first_sent_at FROM lead_rounds WHERE full_at IS NOT NULL;
-- môi giới trả phí còn hạn
SELECT COUNT(*) FROM brokers WHERE tier IN ('premium','pro','max')
  AND (tier_expires_at IS NULL OR tier_expires_at > strftime('%s','now'));
```

---

## 3. Phân tích "chậm 30 phút"

### 3.1 Khách có bị thiệt không?

Có ba trường hợp. Gọi môi giới gói cao là "gói Cao".

| Trường hợp | Khách thấy gì |
|---|---|
| Có ≥ 1 môi giới gói Cao có căn hợp | Khách vẫn nhận trả lời nhanh, nhưng chỉ từ người trả tiền, không phải người có căn tốt nhất. Nếu gói Cao lấp đủ 5 chỗ, môi giới thường không bao giờ được vào. **Khách mất lựa chọn**, không mất thời gian. |
| Không môi giới gói Cao nào có căn hợp | Nếu làm ngây thơ (chặn theo thời gian cố định), khách **chờ thêm 30 phút mà không ai trả lời**. Cửa sổ chất lượng có sẵn đã tránh lỗi này: chỉ bật khi có người đủ điểm. Cửa sổ theo gói cũng phải làm vậy. |
| Có cả cửa sổ chất lượng lẫn cửa sổ gói | Môi giới thường có tin < 50 điểm có thể chờ 30 + 30 = 60 phút. Lúc đó lead gần như chắc đã hết chỗ. |

Nghiên cứu ngoài (mục 4) cho thấy mốc 30 phút đúng là lúc lead "nguội". Trong bán hàng qua điện thoại, gọi trong 5 phút so với 30 phút thì khả năng liên lạc được cao hơn khoảng 100 lần (theo tỉ số odds). Nghiên cứu đó làm trên lead B2B, **chưa có số cho thuê nhà Đà Nẵng**.

### 3.2 Mua bằng tiền thì có thành lợi thế công bằng không?

- Cửa sổ có sẵn thưởng cho **chất lượng tin**: ảnh, giá, địa chỉ đủ. Thứ này **khách cũng được lợi**.
- Cửa sổ theo gói thưởng cho **tiền**, khách không được gì thêm.
- Bài học từ Zillow: tranh chấp lớn nhất của họ (kiện tập thể 11/2025) xoay quanh **tiêu chí ưu tiên lead không minh bạch**, không phải độ trễ.
- Nếu có ưu tiên theo gói, phải viết rõ trong điều khoản và trong mô tả gói.

### 3.3 Rủi ro môi giới gói thường thấy bị phạt và rời đi

- Chậm 30 phút cộng 5 chỗ ai nhanh thì giữ ⇒ môi giới gói thường trên thực tế nhận **"lead đã đủ người"**.
- Họ trả 149.000 ₫ mà nhận ít khách hơn tháng trước: đó là **bị lấy bớt**, không phải **gói kia hơn**.
- HomeAdvisor tự khai khoảng 50% việc rơi vào người liên hệ đầu tiên. Thumbtack nói 78% (nguồn blog, chưa xác minh).
- Đang trong giai đoạn **mời môi giới đầu tiên** (thử 2–3 môi giới quen, bàn mời qua Radar). Một luật làm người mới thấy mình hạng hai là rủi ro lớn hơn khoản tiền gói cao mang lại.

### 3.4 Ít môi giới gói Cao thì khách có bị bỏ rơi trong 30 phút không?

- **Có**, nếu cửa sổ bật theo đồng hồ mà không xét gói Cao có căn hợp hay không.
- **Không**, nếu làm theo kiểu cửa sổ chất lượng: chỉ bật khi có ít nhất một môi giới gói Cao có căn hợp ≥ 40 điểm.
- Nhưng kể cả khi đó: một môi giới gói Cao trả lời, khách vẫn chỉ có 1 lựa chọn trong 30 phút, thay vì 5.

### 3.5 So với các cách khác

| Cách | Khách chờ thêm? | Môi giới thường bị mất lead? | Tạo lý do trả tiền? | Độ khó |
|---|---|---|---|---|
| Chặn 30 phút theo gói (đề bài) | có thể tới 30–60 phút | gần như mất hết khi có gói Cao | mạnh, nhưng bằng cách phạt | trung bình |
| Cửa sổ độc quyền ngắn 5–10 phút, chỉ khi gói Cao có căn hợp ≥ 50 điểm | ≤ 10 phút, chỉ khi có người trả lời | mất một phần | vừa | trung bình |
| Giữ chỗ: 2 trong 5 chỗ dành cho trả phí trong 10 phút đầu, 3 chỗ mở cho mọi người ngay | không | không mất hẳn | vừa | trung bình |
| Xếp trước trong hàng gửi (Premium nhận trước vài giây), không chặn | không | không | yếu | nhỏ |
| Gắn tiền vào **công cụ**, không vào lead: cầu Zalo/WA, `/m/`, mẫu tin, báo căn mới | không | không | vừa, đo được | nhỏ |

---

## 4. Nền tảng khác làm thế nào

Nguồn do subagent tra web ngày 04/12. Phần lớn là nguồn thứ cấp; chỗ nào chưa đối chiếu bản gốc đều có ghi.

- **Zillow Premier Agent**
  - Bán "share of voice" theo mã vùng: trả nhiều thì xuất hiện nhiều. Lead vẫn tới nhiều agent cạnh tranh ([zillow.com](https://www.zillow.com/agents/understand-zillow-premier-agent-costs)).
  - Gói Flex: 0 đồng trả trước, phí giới thiệu 20–35% khi chốt ([zillow.com/premier-agent/flex-pricing](https://www.zillow.com/premier-agent/flex-pricing)).
  - Lead định tuyến từng agent một, ưu tiên theo **hiệu suất**: tỉ lệ nghe máy ≥ 40%, nộp hồ sơ chốt ≥ 75% ([zillow performance standards](https://www.zillow.com/z/flex-performance-terms/performance-standards)).
  - Không thấy tầng "báo sớm / báo chậm" công khai: thiếu bằng chứng.
  - Kiện tụng: 2019 agent kiện vì bị lấy lead; 11/2025 kiện tập thể về ưu tiên lead đổi lấy việc gửi khách sang Zillow Home Loans ([inman.com](https://www.inman.com/2025/11/10/zillow-hit-with-new-class-action-suit-over-alleged-broker-kickbacks/)).
- **Realtor.com**
  - Connections Plus: thuê bao theo mã vùng, chia sẻ khoảng 200 USD/tháng, độc quyền từ 1.000 USD/tháng.
  - ReadyConnect Concierge: trả khi chốt, khoảng 25–35%.
  - Nguồn blog ([listwithclever.com](https://listwithclever.com/real-estate-blog/realtor-com-leads-reviews-costs-pros-cons/)).
- **Redfin Partner**: mỗi lead tới **một** agent, có 1 giờ để nhận, phí 33–40% khi chốt (nguồn thứ cấp, [redfin.com/partner](https://www.redfin.com/partner)).
- **HomeAdvisor / Angi / Thumbtack**
  - Một yêu cầu bán cho nhiều thợ; ai liên hệ trước thì thắng phần lớn.
  - Phàn nàn chính là lead "ma" và lead dùng chung.
  - FTC xử HomeAdvisor năm 2023 vì khai sai chất lượng lead ([ftc.gov](https://www.ftc.gov/system/files/ftc_gov/pdf/D09407%20-%20ANSWER%20AND%20DEFENSES%20OF%20RESPONDENT%20HOMEADVISOR%2C%20INC%202022.pdf)).
- **Chợ Tốt / Nhà Tốt**
  - Gói PRO Bất Động Sản ra 16/11/2022, 3 bậc Basic / Chuyên nghiệp / VIP, chia theo **số tin và đẩy tin**, không theo tốc độ lead ([chotot.com](https://www.chotot.com/kinh-nghiem/?p=61105)).
  - Giá từng bậc: thiếu bằng chứng.
- **Batdongsan.com.vn**: không tìm được bảng giá tin VIP hay hội viên: thiếu bằng chứng.
- **Muaban.net**: chia gói theo **vị trí hiển thị** (Nổi bật, VIP 1/2, tin thường) ([muaban.net](https://muaban.net/wiki/goi-dang-tin-muabannet/)).
- **Tốc độ trả lời lead**
  - Nghiên cứu MIT/InsideSales: 5 phút so với 30 phút, khả năng liên lạc gấp khoảng 100 lần (tỉ số odds) ([pdf](https://www.mortech.com/hs-fs/hub/25649/file-13535879-pdf/docs/mit_study.pdf)).
  - HBR 2011 "The Short Life of Online Sales Leads" ([byu.edu](https://scholarsarchive.byu.edu/facpub/9711)).
  - Cả hai là bán hàng B2B qua điện thoại.

**Rút ra:**
- Không nền tảng nào tìm được công khai làm chậm lead cho gói thường.
- Nền tảng Việt chia gói theo **hiển thị tin**.
- Nền tảng Mỹ chia theo **khu vực, độc quyền hoặc hiệu suất**.
- Mô hình "trả khi chốt" (Zillow Flex, Redfin, Realtor.com Concierge) giống đúng phí 30% của TrueNest, và ở đó lead **không** đi theo gói.

---

## 5. Các phương án

Mọi giá dưới đây là **giả định**, chưa đo khả năng chi trả của môi giới Đà Nẵng.

### Phương án A: làm như đề bài (gói Cao + Premium chậm 30 phút). **Không đề xuất.**

- **Quyền:**
  - Free như hiện tại (tức Free cũng chậm, hoặc chậm hơn: cần Khanh nói rõ).
  - Premium mất `/m/`, lead chậm 30 phút.
  - Gói Cao có `/m/`, cầu Zalo/WA, lead ngay.
- **Giá giả định:** gói Cao 349.000–499.000 ₫/tháng.
- **Sửa khoảng 14–18 tệp:**
  - Thêm gói: `db/brokers.py`, `db/gate.py`, `db/settings.py`, `feat_premium`, luồng duyệt `premium_requests`.
  - Gỡ bí danh `pro`/`max` đang trỏ về premium.
  - Lead: `db/lead_priority.py`, `db/renter_scan.py`, `db/send_queue.py`, `db/renter_owner.py`.
  - Cầu: chặn cầu ở 3–4 điểm vào.
  - Mini app: màn gói và Cài đặt v3, trang `/v3/pay`.
  - Câu chữ bot.
  - Khoảng 60–100 test sửa theo luật mới.
- **Lý do không đề xuất:** mục 3. Thêm nữa: chưa có môi giới trả phí để chia tầng, và đảo quyết định 29–30/10.

### Phương án B (đề xuất): hai gói, gắn tiền vào công cụ, ưu tiên lead không chặn

- **Quyền:**
  - Free: như hiện tại, lead ngay.
  - Premium 149.000 ₫ (giữ giá): thêm **cầu Zalo/WA**, vì cầu tốn chi phí thật (phiên Zalo, VPS). `/m/` giữ ở Premium. Premium được **xếp trước trong hàng gửi lead** (vài giây, không ai bị chặn).
  - Môi giới Free đang dùng cầu thì cho dùng tiếp 30 ngày rồi mới khoá, kèm câu báo trước.
- **Sửa khoảng 6–8 tệp:**
  - `db/gate.py` (thêm quyền `bridge`).
  - 3–4 điểm vào cầu: `intake/feat_bridge*.py`, `webapp/api_bridges.py`.
  - `db/send_queue.py` (thứ tự theo gói).
  - Câu chữ bot và màn gói.
  - Test.
- **Cổng đo sau khi bật**, đặt ngưỡng trước:
  - Số môi giới dùng cầu chuyển sang Premium trong 30 ngày. Lùi nếu dưới 20% và số môi giới bỏ cầu (ngừng gửi qua cầu) quá 50%.
  - Số tin vào kho qua cầu mỗi tuần không giảm quá 30% so với 2 tuần trước khi bật.
  - Thời gian tới lần trả lời đầu tiên của khách không tăng (trung vị và p90, so 2 tuần trước).

### Phương án C (để sau, khi có ≥ 10 môi giới trả phí): cửa sổ độc quyền ngắn theo gói, gộp vào cửa sổ chất lượng

- **Luật:**
  - Gộp vào cửa sổ có sẵn, không chồng thêm.
  - Trong 10 phút đầu (không phải 30), chỉ môi giới **trả phí và có tin ≥ 50 điểm** được gửi căn.
  - Cửa sổ chỉ bật khi có ít nhất một người như vậy.
  - **Giữ 2 trong 5 chỗ** mở cho mọi người ngay từ đầu.
  - Sau 10 phút, cửa sổ chất lượng hiện tại tiếp tục cho phần còn lại.
- **Giá:** có thể làm gói thứ ba lúc này. Giả định 349.000 ₫ nếu Premium đã có ≥ 10 người.
- **Sửa khoảng 5–7 tệp:** `db/lead_priority.py`, `db/renter_scan.py`, `db/send_queue.py`, `db/settings.py` (số phút và số chỗ giữ, chỉnh ở quản trị), câu báo, test.
- **Cổng đo**, làm theo kiểu thử có đối chứng: 2–4 tuần, nửa số yêu cầu bật, nửa tắt.
  - Thời gian tới lần trả lời đầu tiên của khách: p90 tăng không quá 5 phút.
  - Tỉ lệ yêu cầu khách có ≥ 1 trả lời trong 1 giờ: không giảm.
  - Tỉ lệ khách đặt lịch xem: không giảm quá 10%.
  - Số môi giới Free còn gửi căn mỗi tuần: không giảm quá 20%.
  - Trượt bất kỳ chỉ số nào thì tắt bằng cài đặt (số phút = 0), không cần deploy.

### Khi phí 30% bị tắt

- Phí tắt thì doanh thu chỉ còn từ gói. Lúc đó B càng nên làm trước: thêm lý do trả tiền mà không làm khách thiệt.
- C chỉ nên bật khi có ≥ 10 người trả phí. Có ít người trả phí, ưu tiên theo gói gần như không thay đổi doanh thu, mà vẫn làm môi giới Free thấy bị loại.
- Doanh thu ước tính: 10 môi giới × 149.000 ₫ = 1,49 triệu ₫/tháng. So với **một** deal thuê 8 triệu ₫, hoa hồng 1 tháng, phí 30% ≈ 2,4 triệu ₫. Các con số này đều là giả định.
- ⇒ Nếu fee-toggle tắt phí, cần đo xem gói có đủ bù không, trước khi chia thêm tầng.

---

## 6. Quyết định Khanh cần chốt

| # | Quyết định | Đề xuất |
|---|---|---|
| Q1 | Có chặn lead theo gói (chậm 30 phút) không? | **Không** ở giai đoạn này. Xem lại khi có ≥ 10 môi giới trả phí, theo phương án C (10 phút, giữ 2 chỗ, thử có đối chứng). |
| Q2 | Có thêm gói thứ ba không? | **Chưa.** Giữ Free + Premium 149.000 ₫ như đã chốt 29–30/10. |
| Q3 | Cầu Zalo/WA có thu phí không? | **Có, đưa vào Premium.** Môi giới Free đang dùng được 30 ngày chuyển tiếp, báo trước bằng câu duyệt nguyên văn. |
| Q4 | Premium có được xếp trước trong hàng gửi lead (không chặn ai) không? | **Có**, ghi rõ trong mô tả gói và điều khoản. |
| Q5 | Trước khi quyết C, đo gì trên staging? | Chạy 4 câu đếm ở mục 2 (chỉ đọc) khi đã có ≥ 30 yêu cầu khách thật: thời gian vòng lead đầy 5 chỗ, thời gian tới lần trả lời đầu tiên. |
| Q6 | Nếu phí 30% bị tắt hẳn, gói phải bù bao nhiêu? | Đặt một con số mục tiêu (ví dụ: doanh thu gói ≥ doanh thu phí bóng `fee_shadow_vnd` của cùng tháng) rồi mới quyết giá. |

---

### Khanh đã chốt (popup qua điều phối, 04/12/2026)

- Q1: «Không, xem lại sau». Chưa chặn hay làm chậm lead theo gói; xem lại khi có ≥ 10 môi giới trả phí.
- Q2: «Chưa». Chưa thêm gói thứ ba.
- Q3: «Có, chuyển tiếp 30 ngày». Cầu Zalo/WA vào Premium.
- Q4: «Có, ghi trong điều khoản». Premium xếp trước trong hàng gửi lead, không chặn ai.
- Q5, Q6: giữ như đề xuất, ghi lại ở đây, chưa làm.

Làm phương án B. Câu chữ mới gửi Khanh duyệt nguyên văn trước khi dán.

---

## 7. Chưa kiểm

- Số liệu thật trên staging/prod: số môi giới trả phí, thời gian phản hồi, trạng thái `TRUENEST_FEE_ENABLED` và `PILOT_MODE`.
- Trang `/m/` của môi giới đã hết Premium còn xem được hay không (`db/broker_page.py` `resolve_public` chưa đọc).
- Màn chọn môi giới của khách (chọn một hay nhiều người, `renter_offers` / `renter_schedule`) chưa đọc hết.
- Khả năng chi trả của môi giới Đà Nẵng cho mức 149.000 ₫ hay 349.000 ₫: chưa ai hỏi.
