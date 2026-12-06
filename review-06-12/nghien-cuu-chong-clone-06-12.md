# Nghiên cứu: chặn người khác chép / dịch ngược mini app và bot TrueNest (06/12/2026)

Phạm vi: chỉ đọc code + vài lệnh GET công khai vào staging (robots.txt, một JS, /api/kho?limit=1, /api/listing-codes, /api/health). Không cào, không dò. Không sửa code sản phẩm.
Ba nhãn dùng xuyên suốt: **[ĐÃ XÁC MINH]** = đọc code hoặc đo được; **[THIẾU BẰNG CHỨNG]** = nghe hợp lý, chưa có số; **[CHƯA KIỂM]** = chưa ai chạm.

## 0. Trả lời thẳng câu hỏi của Khanh

**Không có cách nào chặn hoàn toàn.** Mini app Telegram là web: trình duyệt phải tải được giao diện thì ai cũng tải được. Bot thì khác: logic nằm ở máy chủ, người ngoài chỉ thấy hành vi. Thứ làm được là **nâng chi phí** của đối thủ và **giữ phần có giá trị thật (dữ liệu, luật, AI) ở máy chủ sau cổng đăng nhập**. Phần ý tưởng và luồng sản phẩm thì không kỹ thuật nào chặn được.

## 1. Hiện trạng đo được

### 1.1 Mini app (giao diện / JS)
- [ĐÃ XÁC MINH] JS **không rút gọn, không đóng gói, không có build**: không `package.json`, không `.map`. Đo: v3 = 49 tệp, 961.826 byte, 12.540 dòng; v2 = 55 tệp, 923.035 byte, 12.145 dòng; kho = 118.928 byte; cộng ~2,0 MB mã đọc được nguyên văn.
- [ĐÃ XÁC MINH] Staging trả `/static/v3/pages-hub.js` (20.256 byte) cho **người chưa đăng nhập** (HTTP 200). Tệp tĩnh `/static/*` không qua xác thực (phải thế, vì app cần tải trước khi có initData).
- [ĐÃ XÁC MINH] Trong JS có **664 dòng chú thích** (v3) và **448 dòng** nhắc tên chủ dự án / mã review / quyết định (đếm `khanh|quyet|SECFIX|review` trên v2+v3+kho). Ví dụ có trong tệp phục vụ công khai: "Chỉ Khanh thấy trang này", "(Khanh 04/12) 13 nhóm trong 8 mục". Đối thủ đọc được lịch sử quyết định thiết kế, tên route quản trị.
- [ĐÃ XÁC MINH] Cả JS trang Quản trị (`pages-admin*.js`) cũng được phục vụ cho mọi người. Dữ liệu quản trị vẫn sau API có vai trò (xem 1.2), nhưng **danh sách route + tên trường** thì lộ.
- [ĐÃ XÁC MINH] Phông Be Vietnam Pro / Space Grotesk / JetBrains Mono: giấy phép OFL, **được phép** chép, không cần chặn.

### 1.2 API
- [ĐÃ XÁC MINH] `webapp/server.py`: 200 `Route(...)`, 28 đánh `public=True`. Phần còn lại đi qua `_auth` → `validate_init_data` (HMAC với token bot, kiểm `auth_date`, tuổi tối đa `INIT_DATA_MAX_AGE` = 86.400 s, lệch giờ tương lai 60 s). Thiếu/sai header → 401. Đo: `GET /api/listing-codes` không header → **401**.
- [ĐÃ XÁC MINH] `?demo=1` chỉ chạy khi `WEBAPP_DEV=1`, và code **bỏ qua trên VPS** (có cảnh báo log). Đúng luật A.5.
- [ĐÃ XÁC MINH] Route công khai (không cần đăng nhập): `/api/health`, `/api/bot-status`, `/api/renter/texts/*`, `/api/renter/schedule-texts/*`, `/s/*` và các POST đi kèm, `/m/*` + `/api/m/{slug}/listings|areas`, `/kho`, `/api/kho*`, `/gioi-thieu`, `/premium`, `/api/public/{pricing,config,landing}`.
- [ĐÃ XÁC MINH] 3 điểm cần lưu ý: (a) initData hợp lệ **dùng lại được tới 24 giờ** (replay trong cửa sổ đó); (b) CORS `Access-Control-Allow-Origin: *` trên API đăng nhập (không nguy hiểm vì xác thực bằng header chứ không bằng cookie, nhưng trang lạ gọi được nếu có initData); (c) có `X-Frame-Options: DENY` cho `/s/ /m/ /kho`, riêng `/v2 /v3` cố ý cho nhúng vì Telegram Web.
- [ĐÃ XÁC MINH] Ai có initData **thật** (một môi giới đã đăng ký) thì gọi API của chính họ bằng script thoải mái; luồng đó chỉ chặn bằng giới hạn theo người, xem 1.3.

### 1.3 Trang công khai và chống cào
| Trang | Lộ gì (đọc code) | Giới hạn tốc độ |
|---|---|---|
| `/api/kho` | Thẻ căn: quận, phường, giá, phòng ngủ, loại, nội thất, ảnh đại diện + số ảnh; **bỏ** mô tả và danh sách ảnh. Chi tiết `/api/kho/<id>`: cả căn + mọi ảnh + bản đồ phường + số liệu thị trường. Số điện thoại **không** nằm ở /kho (quyết định "contact is not a card field"; khách liên hệ qua bot khách) | 60 yêu cầu/phút/IP (cài đặt `KHO_WEB_PER_MINUTE`), lưu DB nên sống qua restart; trần 50 mục/trang |
| `/api/m/{slug}/listings` | Căn mở của một môi giới (khối html sẵn); không lộ số nhà, toà nhà, SĐT trong bài | Dùng chung bộ đếm 60/phút/IP với /kho |
| `/s/<token>` | Căn gửi cho một khách + **tên, SĐT đầy đủ, Zalo của môi giới** (có tel:, Zalo) | 3 lần/10 phút theo (link, IP) cho thao tác ghi; 20 lần sai/10 phút; GET xem thì không thấy giới hạn riêng — [THIẾU BẰNG CHỨNG] |
| `/media/<32 hex>.jpg` | Ảnh căn, **không xác thực**, `Cache-Control: public, max-age=604800` | **Không có** (không rate limit, không chữ ký, không kiểm Referer) |

- [ĐÃ XÁC MINH] IP lấy từ `CF-Connecting-IP` chỉ khi kết nối đến từ dải Cloudflare cấu hình (review bảo mật 15/11). Cloudflare đứng trước (header `Server: cloudflare`).
- [ĐÃ XÁC MINH] `/kho` và `/api/kho*` có `X-Robots-Tag: noindex, nofollow` và `<meta robots>`. `robots.txt` ở staging là **bản mẫu của Cloudflare** (content signals), không phải do ta viết: [CHƯA KIỂM] ta chưa cài tín hiệu `ai-train=no` hay `Disallow` riêng.
- [ĐÃ XÁC MINH] **Điều khoản sử dụng đã cấm cào**: `docs/legal/current/tos.en.md:70` "Scrape the public home list or home pages with automated tools". Nhưng điều khoản này ràng buộc **môi giới đã đăng ký**; kẻ cào ẩn danh chưa đồng ý điều khoản nào. [THIẾU BẰNG CHỨNG] hiệu lực ở VN với người chưa ký — hỏi luật sư.
- [ĐÃ XÁC MINH] Không có watermark ảnh, không bẫy dữ liệu (honeypot) nào trong code sản phẩm (grep chỉ ra tệp test không liên quan).
- Số đo cụ thể (từ code, không phải thử tấn công): một IP lấy tối đa **60 × 50 = 3.000 thẻ/phút**. Với kho cỡ vài nghìn căn, **một IP lấy cạn trong vài phút**; đổi IP (proxy, VPN) thì giới hạn theo IP vô nghĩa. Staging hiện kho **0 căn** (`total=0`), nên danh sách trường thật của một thẻ sống [CHƯA KIỂM] bằng dữ liệu thật; chỉ biết từ code.
- [ĐÃ XÁC MINH] Token `/s/` = `secrets.token_urlsafe(9)` = 72 bit, không đoán được; id /kho dạng `tg:` + 12 hex (48 bit) lộ trong URL.

### 1.4 Bot
- [ĐÃ XÁC MINH] Toàn bộ logic, prompt AI, luật ghép, mẫu tin nằm trên máy chủ (Python). Người ngoài **không** tải được mã bot.
- Phần người dùng bot **thật sự thấy** (và đối thủ có thể ghi lại khi dùng thử): câu chữ mẫu tin nhắn, thứ tự nút, luồng hỏi–đáp, kết quả AI. Prompt gốc chỉ rò qua câu trả lời nếu bị "prompt injection" — [CHƯA KIỂM] chưa có thử nghiệm moi prompt. Luật lạc đề / bảo mật bot đã làm (quyết 10/11), nhưng chưa đo khả năng chống moi prompt.
- [ĐÃ XÁC MINH] Bot cho môi giới (@truenest_assistant_bot) có cổng nhóm thử nghiệm (chỉ môi giới trong nhóm Telegram của Khanh mới dùng được) — đây đã là hàng rào chống người lạ vào xem luồng.

## 2. Ba loại rủi ro

### (a) Chép giao diện / JS mini app
- Mức độ: **cao về khả năng, thấp về thiệt hại**. 2 MB JS đọc được, đối thủ lấy HTML/CSS/JS trong vài phút bằng trình duyệt thường. [ĐÃ XÁC MINH]
- Nhưng JS chỉ là lớp vẽ; không có luật nghiệp vụ lõi (ghép căn, tính điểm, AI, chống trùng) — những phần đó ở Python. [ĐÃ XÁC MINH cho các route đã đọc; chưa rà từng tệp JS xem có luật nghiệp vụ nào nằm riêng ở client — **CHƯA KIỂM**].
- Thứ lộ thật: tên route/trường API, hợp đồng dữ liệu, ghi chú quyết định nội bộ trong chú thích.

### (b) Cào dữ liệu căn / giá / môi giới
- Mức độ: **trung bình–cao**, đây là rủi ro thật nhất vì dữ liệu căn là tài sản. Khung đo ở 1.3: 3.000 thẻ/phút/IP, ảnh không giới hạn, `/kho` công khai toàn bộ, `/m/` theo từng slug, `/s/` cần token nên cào hàng loạt khó hơn.
- Thứ **không** lộ ở /kho: SĐT môi giới và số nhà. Thứ lộ khi có token `/s/`: SĐT môi giới (nhưng token chỉ đến tay người được gửi).
- Dữ liệu căn gốc thật ra có nguồn công khai (Nhà Tốt, nhóm Zalo/Facebook): đối thủ có thể lấy từ đó. Cái TrueNest thêm là **gộp trùng liên môi giới + ảnh đã lọc + giá thị trường**. Đó mới là thứ đáng bảo vệ. [THIẾU BẰNG CHỨNG: chưa đo phần nào của /kho không có sẵn ngoài chợ].

### (c) Sao chép ý tưởng / luồng sản phẩm
- **Không chặn được bằng kỹ thuật.** Ai dùng thử bot vài ngày là thấy hết luồng. Khóa lại chỉ làm chậm. Chỉ có: tốc độ ra tính năng, dữ liệu độc quyền, quan hệ với môi giới, thương hiệu.

## 3. Biện pháp, chặn tới đâu, giá, ảnh hưởng luật

| # | Biện pháp | Loại | Chặn tới đâu | Chi phí ước lượng | Ảnh hưởng UX / luật CLAUDE.md | Nguồn |
|---|---|---|---|---|---|---|
| 1 | Bỏ chú thích nội bộ khỏi JS phục vụ ra ngoài (build bước "strip comments", không đổi code) | a | Chỉ che thông tin nội bộ, **không** che logic | ~0,5–1 ngày (script build + thêm vào deploy) | Phải thêm bước build → đổi quy trình deploy (rủi ro lệch bản). Không vi phạm luật nào; cổng "không hex ngoài tokens.css" không đổi | — |
| 2 | Rút gọn (minify) JS | a | Làm đọc khó hơn ~3–5 lần, vẫn **tách lại được** bằng công cụ định dạng (prettier) trong 1 phút | 1–2 ngày, kèm sửa version/cache `?v=` đang dùng sha256 từng tệp | Không UX. Dễ vỡ test hiện có (đọc chuỗi trong JS). Cần map riêng để debug | MDN, tài liệu esbuild |
| 3 | Obfuscate mạnh (đổi tên, mã hoá chuỗi) | a | Chậm đối thủ vài giờ–vài ngày; **không** chặn; có thể sinh false positive ở WebView | 2–4 ngày + rủi ro lỗi chạy ở Telegram iOS/Android | Làm chậm tải, khó gỡ lỗi; đụng B.15 (không CDN — không ảnh hưởng) nhưng tăng kích thước | OWASP MASVS-RESILIENCE: nói rõ obfuscation chỉ là "làm chậm" |
| 4 | Giữ mọi logic có giá trị ở máy chủ, JS chỉ vẽ | a,b | **Đây là cách duy nhất chắc chắn.** Cần rà từng JS xem có luật nằm ở client | 1–2 ngày rà + sửa tuỳ phát hiện | Không UX | OWASP: "never trust the client" |
| 5 | Rà tất cả route xem route nào không cần đăng nhập mà trả dữ liệu thừa (đối chiếu danh sách 28 route `public=True`) | b | Bịt rò rỉ vô ý | 0,5 ngày | Không | OWASP API Security Top 10 (API3 lộ thuộc tính thừa) |
| 6 | Giữ nguyên xác thực initData hiện tại (đã đúng: HMAC, `auth_date`). Cân nhắc giảm `INIT_DATA_MAX_AGE` 24 h → 1–4 h | b | Giảm cửa sổ replay; **không** chặn môi giới thật cào bằng chính tài khoản | 0,5 ngày + thử Telegram có cấp initData mới khi mở lại không (mục C CLAUDE.md, **CHƯA KIỂM**) | Có thể sinh màn 401 nhiều hơn → cần bốn trạng thái đã có | Tài liệu Telegram: validating data received via the mini app (khuyến nghị kiểm `auth_date` ngắn) |
| 7 | Giới hạn theo **tài khoản** (không chỉ IP) cho môi giới: số căn xuất/ngày qua API; cảnh báo khi một môi giới kéo bất thường | b | Chặn môi giới (hoặc tài khoản ma) cào hàng loạt; không chặn người không đăng nhập | 1–2 ngày + ngưỡng cần đo từ dùng thật | Có thể chặn nhầm môi giới hoạt động nhiều; đặt ngưỡng cao + chỉ cảnh báo trước | OWASP API4 (tiêu thụ tài nguyên không giới hạn) |
| 8 | Cloudflare (đã đứng trước): bật Rate Limiting rule / Bot Fight / Managed Challenge riêng cho `/api/kho*`, `/media/*`, `/m/*` | b | Chặn bot đơn giản + IP xấu; **đổi IP vẫn qua** nếu bot khéo. Nhưng rẻ nhất | ~2 giờ cấu hình, gói Free có hạn mức; kiểm giá gói | Challenge có thể làm trình duyệt trong Telegram WebView bị chặn nhầm — phải thử máy thật | Tài liệu Cloudflare Rate Limiting / Bot Fight Mode |
| 9 | Hotlink + chữ ký ảnh: `/media/` kiểm Referer, hoặc URL ảnh có chữ ký + hạn | b | Chống nhúng ảnh sang site khác; **không** chống tải ảnh về. Chữ ký làm ảnh `/kho` không bookmark được lâu | 1–2 ngày (đổi cách sinh `web_url`, cache) | Ảnh trong tin Telegram/preview có thể hỏng nếu Referer rỗng; thử nhiều ứng dụng | OWASP; Cloudflare Hotlink Protection |
| 10 | Watermark ảnh `/kho` (logo mờ + mã) | b | Bằng chứng nguồn khi bị chép, không chặn. Rẻ | 1–2 ngày xử lý ảnh khi ghi `web_url` | Ảnh xấu hơn chút; xung đột với ảnh gốc môi giới? cần Khanh quyết | — |
| 11 | Honeypot / "căn bẫy": vài căn giả hoặc giá lệch nhẹ có dấu riêng, xuất hiện ở kênh công khai | b | Phát hiện bằng chứng sao chép, không chặn | 1 ngày + quy trình theo dõi | Căn giả hiển thị cho khách thật → rủi ro khiếu nại, **cần Khanh quyết kỹ**. Cách an toàn hơn: sai lệch vài ký tự trong mô tả/giá cuối làm "vân tay" | — |
| 12 | Cập nhật robots.txt + điều khoản công khai cho `/kho` ("không cào", `ai-train=no`) và ghi vào trang | b | Cơ sở pháp lý, không chặn kỹ thuật | 0,5 ngày + luật sư | Không UX | Tín hiệu nội dung Cloudflare; luật sư VN |
| 13 | Đăng ký **nhãn hiệu** "TrueNest" + biểu tượng tại Cục Sở hữu trí tuệ VN; nộp **bản quyền tác giả** cho phần mềm, giao diện, tài liệu | c, a | Cho căn cứ pháp lý khi bị nhái tên/giao diện, **không** ngăn việc chép ý tưởng | Lệ phí + luật sư, vài tháng; [THIẾU BẰNG CHỨNG số tiền] | Không UX | Luật Sở hữu trí tuệ VN (bản quyền tự động, đăng ký giúp chứng minh); Cục SHTT |
| 14 | Chống moi prompt bot (kiểm đầu ra có chứa đoạn prompt, test dò) | c | Giảm rò prompt; không che hành vi | 1 ngày làm bộ thử + chặn đầu ra | Có thể chặn nhầm | OWASP LLM Top 10 (LLM07 system prompt leakage) |

## 4. Mâu thuẫn với luật dự án (cần biết trước khi làm)
- **A.5 xác thực**: đã đúng. Không cần nới. Giảm `INIT_DATA_MAX_AGE` chỉ nên làm sau khi thử trên máy thật (mục C: Telegram có cấp initData mới khi mở lại hay không).
- **B.15 không CDN**: biện pháp 8 dùng Cloudflare **làm proxy** (đã có sẵn), không nạp tài nguyên từ CDN → không vi phạm.
- **Telegram Web nhúng iframe**: không bật `X-Frame-Options` cho `/v3` được (đã có chú thích trong code).
- Minify/obfuscate **thêm bước build** vào repo vốn chạy JS thô; đụng quy trình `deploy-staging.ps1` và test đang đọc JS dạng chữ. Chi phí thật cao hơn con số "ngày" nếu test đọc JS nhiều — [CHƯA KIỂM] chưa đếm số test đọc chuỗi trong JS.

## 5. Kết luận: 3–5 việc đáng làm, theo thứ tự

1. **Cloudflare rate limit + bot challenge cho `/api/kho*`, `/media/*`, `/m/*`** (biện pháp 8). Rẻ nhất, chặn phần lớn bot đơn giản, không đụng code.
   *Cổng kiểm*: bật rule → chạy 1 phút GET 100 lần từ một IP (chỉ trên staging của mình) thấy 429/challenge; mở /kho trong Telegram WebView iOS **và** Android vẫn thấy trang; ghi số.
2. **Rà "lộ thừa" của 28 route công khai + JS có chứa luật nghiệp vụ không** (biện pháp 4, 5). Đây là việc quyết định "cái gì thật sự cần giấu".
   *Cổng kiểm*: bảng 28 route × trường trả về, mỗi trường có lý do; grep JS không có hằng số ngưỡng/giá/ghép nào quyết định kết quả nghiệp vụ; Khanh duyệt bảng.
3. **Bỏ chú thích nội bộ khỏi JS khi phục vụ ra ngoài** (biện pháp 1). Việc nhỏ, gỡ 448 dòng nhắc quyết định/ tên chủ dự án.
   *Cổng kiểm*: số dòng chứa `khanh|quyet|SECFIX` trong tệp phục vụ = 0; bộ test tầng nhanh xanh; ảnh chụp 390px không đổi.
4. **Giới hạn theo tài khoản + cảnh báo bất thường** trước khi mời môi giới thật (biện pháp 7) và **cập nhật robots/điều khoản cho /kho** (biện pháp 12).
   *Cổng kiểm*: số căn/ngày/môi giới đo từ dữ liệu thử (p95) rồi đặt ngưỡng = 3 × p95; một báo động thử đến bot ops.
5. **Nhãn hiệu "TrueNest"** (biện pháp 13): bắt đầu sớm vì mất vài tháng. *Cổng kiểm*: có số đơn + ngày nộp; hỏi luật sư luôn cả ToS với người chưa ký.

**Không nên làm lúc này**: obfuscate mạnh (chi phí cao, lợi ít, dễ vỡ trong WebView), căn bẫy hiển thị cho khách thật (rủi ro khiếu nại).

## 6. Nói thẳng
- JS mini app **sẽ luôn bị đọc**; rút gọn chỉ làm chậm. Đối thủ quyết tâm lấy giao diện vẫn lấy được.
- Dữ liệu /kho **công khai theo thiết kế**; 1 IP vẫn kéo ~3.000 thẻ/phút. Chặn được bot đơn giản; chặn không nổi người có proxy xoay và kiên nhẫn. Đã có điều khoản cấm cào nhưng chưa chắc ràng buộc người chưa đăng ký.
- Bot an toàn hơn mini app nhiều (mã ở máy chủ), nhưng **hành vi** vẫn xem được khi dùng thử, và chưa đo khả năng chống moi prompt.
- Ý tưởng và luồng: chỉ có thể thắng bằng tốc độ + dữ liệu + quan hệ môi giới, không bằng kỹ thuật.

## 7. Còn chưa kiểm (để vòng sau)
- Danh sách trường thật của một thẻ /kho có dữ liệu (staging có 0 căn).
- Số test đang đọc chuỗi trong JS (ảnh hưởng chi phí minify).
- Có luật nghiệp vụ nằm trong JS client không.
- GET `/s/<token>` có giới hạn xem riêng không.
- Telegram có cấp initData mới khi mở lại app không (mục C).
- Thử moi prompt AI của bot.

---
# PHẦN 2 — Rà toàn bộ mở rộng (06/12, sau yêu cầu «rà hết + chống cả dịch ngược»)
Nguồn: hai agent đọc code (route web; bot) + 9 lệnh GET thường vào staging. Nhãn: [XM] đã xác minh, [TB] thiếu bằng chứng, [CK] chưa kiểm.

## 2.1 Route web (202 route; 28 công khai)
| Hạng mục | Kết quả |
|---|---|
| Xác thực | [XM] initData HMAC + tuổi; thiếu initData → 401 trước khi đọc body. Route `/api/...` không tồn tại cũng trả 401 (không lộ danh sách route) |
| Sở hữu (IDOR) | [XM] lớp chung `_ownership_ok` (server.py:306) kiểm listing/client/viewing/deal/share/template ở path + body → 404. Chưa thấy route đăng nhập thiếu kiểm. Điểm yếu cấu trúc: tham số ngoài danh sách (request, entry, offer, home, group, slug, bid) do từng handler tự nhớ kiểm; route mới dễ sót |
| Danh sách [CK] | `_gate` xbroker, `send_rules(client_id)`, các hàm renter còn lại, từng route admin ↔ `_is_admin` (17 chỗ đếm, chưa đối chiếu từng cặp); `GET /api/propose/{request}` không kiểm môi giới có thuộc danh sách nhận lead, chưa biết id yêu cầu có đoán được không |
| Rate limit | [XM] công khai có giới hạn: /kho + /m/ chung 60/phút/IP; `/premium/paid` 5/phút/IP; `/s/` POST 3/10 phút. **Không có**: `GET /s/{token}` (mỗi GET còn tăng view_count), `booking-status/cancel` (cần mã 256-bit nên khó đoán), `/media/*`, `/static/*`, route đăng nhập môi giới (chỉ renter 120/phút theo tg id; AI có trần riêng) |
| Lấy IP | [XM] chỉ tin CF-Connecting-IP khi peer thuộc TRUSTED_PROXIES; không đọc X-Forwarded-For. [TB] chưa đọc Caddyfile/env VPS |
| Trường thừa | [XM] `/api/kho/{id}` trả cả entry: id tin gốc của một môi giới, copies, broker_count, tên môi giới công khai, other_prices, price_counts, suspect_prices, quality (không SĐT/đường). `/s/` gắn id tin nội bộ + `prefill_name`; `maps_url` dựng từ **tên đường** khi không có tên toà nhà, mâu thuẫn luật «khách chỉ thấy toà nhà + quận» [CK hiệu ứng thật] |
| `/premium/paid` | [XM] chỉ cần mã 5–15 chữ số (= Telegram id môi giới, đoán được) để tạo yêu cầu Premium + báo admin; chỉ gây phiền |
| Khung nhúng | [XM] thiếu `X-Frame-Options`/CSP cho `/premium`, `/gioi-thieu` (có form POST) |
| Tệp tĩnh | [XM] phục vụ mọi tệp dưới static (kể cả `brand/README.md`, `landing/demos.json`); chống traversal tốt. Không có khoá/token/đường dẫn máy (grep AIza, sk-, ghp_, BEGIN PRIVATE...: 0). Tên chủ dự án: v2 19 dòng/9 tệp, v3 70 dòng/29 tệp, chuỗi hiển thị «Chỉ để Khanh xem». 38 chuỗi `/api/admin/...` trong JS (máy chủ bảo vệ bằng is_admin) |
| Hạ tầng (GET staging) | [XM] `Server: cloudflare`, không `X-Powered-By`; `/.env`, `/.git/config`, `.map` đều 404; lỗi chung `{"error":...}`, traceback chỉ ghi log; JS không có `console.*`. Origin còn `server_version="TrueNestWebApp/0.1"` (server.py:1002). [CK] IP gốc VPS có lộ sau Cloudflare không (không dò: VPS dùng chung Radar) |
| `/media/` | [XM] 128-bit tên, công khai, cache 7 ngày, không giới hạn, không hotlink |
| `?demo=1` | [XM] chỉ khi WEBAPP_DEV=1 và bị bỏ qua trên VPS; JS dev nhắc tới trong chú thích |

## 2.2 Bot
| Hạng mục | Kết quả |
|---|---|
| AI | [XM] không có AI chat tự do: mọi lời gọi (Haiku 5.5) trả JSON/phân loại; câu lạc đề là mẫu cố định. Đường moi prompt qua câu trả lời rất hẹp |
| Prompt | [XM] nằm ở 4 tệp `data/*.txt` + `ai/offtopic_ai.py:22`, `ai/translate.py:548`, `ai/demand_ai.py:286`, `account/bill_vision.py:25`. Chỉ `translate.py:471-506` có bộ lọc rò prompt ở đầu ra. [TB] `desc_ai`/`line_ai` chưa chắc chặn trích ngoài nguồn |
| Chống tiêm lệnh | [XM] `listing_ai.py:463-476` bọc bài trong thẻ + vô hiệu thẻ giả + `_INJECT_LINE`; `offtopic_ai` coi dòng là dữ liệu |
| Lệnh | [XM] bot MG ~29 lệnh; admin-only: `/metrics /deallog /baocao /approve /pilotmode /testtier` kiểm `config.is_admin`. Người thường nhận «Lệnh này chỉ dành cho admin» — **lộ tên lệnh** nhưng không lộ dữ liệu. Bot khách chỉ 4 lệnh |
| Deep-link | [XM] `bizChat`, `photos_` kiểm chủ; `m_/k_` 12 hex (48 bit), `m_` xem danh sách căn đã lưu **không hết hạn**; [TB] chưa đo giới hạn tốc độ mã `m_` |
| Cổng | [XM] RENTERGATE (khách chỉ qua link MG mặc định) + GROUPGATE; [CK] giá trị thật trên prod |
| Mẫu tin | [XM] ~841 khoá mẫu bot khách, ~149 hằng bot MG. [TB] chưa quét mẫu có chứa thông tin nội bộ |
| Test | [XM] có bộ sec1–sec7, offtopic; [TB] chưa biết có ca «đọc lại system prompt» thật |

## 2.3 Dịch ngược (reverse) — chặn tới đâu
| Mục | Hiện trạng | Biện pháp | Chặn tới đâu | Cổng kiểm |
|---|---|---|---|---|
| JS đọc lại logic | 2 MB JS thô, không map | Bỏ chú thích, rút gọn + đổi tên | Làm chậm; tách lại bằng công cụ định dạng (mất tên có nghĩa) | Đọc bản phục vụ không còn tên/chú thích nghiệp vụ; test trình duyệt xanh |
| Luật ghép/giá/phí ở client | [CK] chưa rà từng tệp | Rà hằng số/ngưỡng trong JS, chuyển về máy chủ | Chặn thật nếu chuyển | Grep ngưỡng; bảng tay |
| Giao thức API | initData HMAC đúng chuẩn; replay tới 24 h | Hạ `INIT_DATA_MAX_AGE`, giả initData bị 401 (đã kiểm bằng test) | Không chặn người có tài khoản thật | Test giả initData/hết hạn |
| Lộ bản máy chủ | Cloudflare che `Server` | Đặt `server_version` trung tính ở origin | Chỉ khi lộ IP gốc | curl nội bộ |
| Fuzz bot suy ra luật | [CK] | Thông báo từ chối đồng nhất, giới hạn theo người | Làm chậm | Bộ 15 câu thử |
| Lộ IP gốc VPS | [CK] | Hướng dẫn cho Khanh: firewall chỉ nhận dải Cloudflare | Chặn nếu cấu hình đúng | Khanh tự kiểm |

## 2.4 Quyết định cần điều phối/Khanh (chưa làm)
1. **Công cụ rút gọn JS**: máy có Node 20.19 nhưng **không** có esbuild/terser. Cần tải về (npm) = tải tệp ngoài, phải có duyệt; thêm Node vào VPS hoặc build trên Windows rồi chép. Phương án thay thế không cần tải: tự viết bộ gỡ chú thích bằng Python (rủi ro với regex/chuỗi mẫu) — tôi **không khuyên**.
2. 7 mục trong bảng 2.1/2.2 ghi [CK].
