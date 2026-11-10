# Bản đồ độ phủ kiểm thử luồng MÔI GIỚI (10/11/2026, bản b)

**Tóm tắt bản b:** 94 -> 101 tính năng. Có e2e 64 -> 72; chỉ test đơn vị 28 -> 28; chưa ai kiểm 2 -> 1 (chia sẻ thật). Mức cao chưa có e2e 9 -> 5: đọc khu/đường/phường (13), AI viết Mô tả (22), xếp mềm MATCHCODE (47), chia sẻ thật (59), màn Cần xem (72). Kịch bản 154 -> 160 (họ F). Chi tiết lý do và kịch bản đề xuất ở mục b.

Phạm vi: tính năng luồng môi giới đã lên Prod từ 25/10 tới 10/11 (bản a: HEAD 240852d; bản b: main 941d26a). Bỏ luồng khách thuê (trừ trang /s/).
Nguồn: `scripts/e2e/runner.py` (SCENARIO_COUNTS: O9 L15 E10 C10 S12 R10 V11 T9 P7 X8 Z13 Q40 = 154 kịch bản; từ bản b thêm họ F6 = 160 kịch bản, runner SCENARIO_COUNTS F:6), các HANDOFF broker, `git log` từ 25/10, `tests/` và `tests/acceptance/`, `webapp/static/v2/pages-*.js`.

## Cách đọc và độ tin cậy (phải nói trước)
- Chỉ thân hàm E1 (sửa giá) được đọc hết. Các mã còn lại tôi đọc docstring và nhãn kết quả. Nên "đã kiểm" nghĩa là "tên và mô tả kịch bản nói nó kiểm việc đó". Chưa ai kiểm lại từng phép kiểm bên trong có đúng ý nghiệp vụ.
- Bộ Q (mô phỏng nhập căn) chạy với `LISTING_AI=0`: chỉ đo bộ đọc luật, KHÔNG đo AI đọc bài hay AI viết mô tả. Bộ e2e dùng Telegram giả (`fake_telegram.py`), nên mọi thứ phụ thuộc Telegram thật (độ trễ album, shareMessage, tel:, bàn phím, vuốt cạnh) nằm ngoài bộ này.
- Kiểm trên Telegram thật có script riêng `scripts/dev/tgtrial/run_trial.py` (chạy tay, không nằm trong 154 kịch bản).
- Ba nhãn: **E2E** = đã thấy mã e2e kiểm; **TEST-ĐV** = chỉ có test đơn vị / chấp nhận trong `tests/` (nêu tệp), không có kịch bản luồng; **CHƯA** = tôi không tìm thấy cái nào.
- Mức: cao = mất dữ liệu / gửi sai cho khách / hỏng luồng chính; vừa; thấp.
- Tìm test chỉ bằng grep tên lượt và từ khoá; test nhắc tới một từ khoá chưa chắc kiểm đúng hành vi đó.

## a) Bảng tính năng

### 1. Nhập căn (bot, forward, dán)
| # | Tính năng | Lượt / commit | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|---|
| 1 | Dán đủ bài + ảnh, bấm lưu, được một căn, SĐT hồ sơ tự điền | L1, N1 | L1, Q1, Q15, Q16 | E2E | cao |
| 2 | Thiếu một trường (cọc): bot hỏi một câu, trả lời là lưu | MISSFIX | L2 | E2E | vừa |
| 3 | Thiếu nhiều trường: bot mở form bổ sung cho nháp | MISSFIX | L3 | E2E | vừa |
| 4 | Forward 1 ảnh / album có chú thích từ channel, tạo ngay | FWDFIX, TEXTALBUM2S | Q19, Q22, REAL-A | E2E | cao |
| 5 | Ghép ảnh với chữ ở cả hai chiều, album từ người (chú thích chỉ ở ảnh đầu) | FWDSPLIT, ALBUMTEXT, RESTARTJOIN | L6, L7, Q20, Q21, REAL-B, REAL-A1 | E2E | cao |
| 6 | Ảnh muộn tự ghép bài giữ mới nhất ≤10 phút; ảnh lẻ >10 phút hỏi ghép | LATEPHOTO, INTAKERACE | tests/acceptance/latephoto, intakerace | TEST-ĐV | vừa |
| 7 | Trùng căn: nhận ra theo ảnh / chữ, hỏi, nút Cập nhật căn cũ | DUPUPDATE, DUPHELDALBUM, QUEUEDUP | L8, Q7 | E2E | cao |
| 8 | Câu hỏi trùng hết hạn 3 ngày, nhắc 1 lần sau 10 phút | DUPTTL, DUPREMIND | tests/acceptance/dupupdate; Z4 chỉ kiểm nút cũ nói chung | TEST-ĐV | vừa |
| 9 | Bot khởi động lại giữa chừng: album đang gom, thẻ chưa xác nhận, câu hỏi chờ, tắt mềm | ALBUMRESTART, CONFIRMRESEND, WAITSTATE, SOFTSTOP | F4a (crash giữa album, ảnh b1..b5 đủ, không trùng), F4b (bản ghi 25 giờ không tạo bài), F4c (tắt mềm đúng thứ tự, không mất ảnh), F5a (thẻ chưa bấm gửi lại đúng 1 lần), F5b (chờ giá, "12tr" sau khởi lại), F5c (đang sửa giá: chỉ ghi hiện trạng qs, chưa có quyết định giữ editing), F5d (nút "Vẫn tạo tin mới" cũ còn sống) + tests/acceptance/albumrestart, confirmresend, test_softstop2 | E2E | cao |
| 10 | Nhập dồn nhiều căn, bấm "Xong" ở màn hàng loạt | B6 | Q5, Q9 | E2E | vừa |
| 11 | Hạn mức nhập theo giờ (Free 10, Premium 30), hết thử | tier 30/10 | Q6, Q-E1..E3 (mã thật: Q B3, E1-E3 trong q.py), P6 | E2E | vừa |
| 12 | Đọc giá viết tắt (5tr9, 6TR7, 6mlm, USD+VND, giá đêm bỏ) | PRICEFIX | Q10-Q14, L14 | E2E | cao |
| 13 | Đọc khu / đường / phường / hẻm / toà nhà / tầng (AREAFIX, PARSER4-5, STREETCAT, DOANFIX, HIFLOOR, LOCCREATE) | nhiều lượt 06-10/11 | Ở e2e chỉ L11 (Hội An). Còn lại: tests/test_loccreate.py, tests/acceptance/parser5, hifloor, addrfix, golden multicity1 (85 ca) | TEST-ĐV | cao |
| 14 | Bài dài / nhiều loại phòng / studio | L3-L4 | Q15-Q18, L10 | E2E | vừa |
| 15 | Bài tiếng Anh, USD/tháng | L9 | L9 (ghi hiện trạng) | E2E | vừa |
| 16 | Tin không phải cho thuê, rỗng sau cắt nhiễu, chân trang channel, người ẩn danh | F7-F10 | Q23-Q25 | E2E | thấp |
| 17 | Nhập từng bước từ menu | L12 | L12 | E2E | thấp |
| 18 | Mini app: thêm căn, gõ giá, thoát form có hỏi | L4, L13-L15 | L4, L13, L14, L15 | E2E | cao |
| 19 | Form vị trí LOCFORM: phường theo quận, gợi ý đường/toà, mã hẻm | LOCFORM | tests/acceptance/locform (server + parity) | TEST-ĐV | vừa |
| 20 | Ảnh: báo đã nhận ≤2 s, tải-băm-lưu ngay (cả nháp), video lẻ, ảnh dẫn | PHOTOACK, PHOTOINV, GUIDEDPHOTO, LONEVIDEO | tests/acceptance/photoack, photoinv; script thật tgtrial | TEST-ĐV | vừa |
| 21 | 100 môi giới nhập cùng 3 giây, mỗi người trả lời ~2 s | CONCUR, CONCUR2 | scripts/dev/concur_load.py (đo 10/50/100 người, đường production, mạng giả; báo cáo .coord/concur100/report.md: 10 và 50 ĐẠT, 100 KHÔNG ĐẠT, p95 trả lời 9,3-13,5 s). Công cụ đo riêng, không nằm trong 154 kịch bản; chưa có cổng tự chạy | TEST-ĐV | vừa |

### 2. Mô tả AI và bộ đọc tin
| # | Tính năng | Lượt | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|---|
| 22 | AI viết Mô tả từ tin gốc: không bịa tiện ích, không lọt SĐT, nút Viết lại / Lấy từ bài đăng | RAWDESC 1-4, DESCFIX 1-4, DESCBTN | tests/acceptance/rawdesc, rawdesc3-4, descfix..descfix4 (holdout-8: bịa 0, SĐT 0/180). Sim e2e chạy AI tắt | TEST-ĐV | cao |
| 23 | Mô tả chỉ tới khách khi môi giới xác nhận; chi tiết trống thì hiện bài đăng | DESCSRC | thân r.py nhắc DESCSRC + tests/acceptance/descsrc | E2E | cao |
| 24 | Dịch bài đăng ngoại ngữ, giữ bản sửa tay, địa danh bỏ dấu | POSTLANG | tests/acceptance/postlang, postlang2; tests/test_aitrans1.py | TEST-ĐV | vừa |
| 25 | Bộ đọc nhu cầu khách (khu sau chữ "đường", ru/zh/ko) | AREAFIX client, reader_en | tests/acceptance/reader_en, reader_en2, readerfix | TEST-ĐV | vừa |
| 26 | Lead RID: AI chấm, Premium báo ngay, Free sau 1 giờ | lead 30/10 | tests/acceptance/leadprio | TEST-ĐV | vừa |

### 3. Sửa căn và chi tiết căn
| # | Tính năng | Lượt | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|---|
| 27 | Sửa giá qua bot: thẻ căn, Sửa tin, Giá thuê, gõ "10tr" (E1 đã đọc: kiểm DB, ≤3 chạm, 1 tin gõ, dòng xác nhận giá cũ → mới) | EDITFIX | E1, Q27 | E2E | cao |
| 28 | Sửa nhiều trường từ app, hai nơi sửa cùng căn | R2FIX | E2, E10 | E2E | cao |
| 29 | Sửa căn thì khớp lại / gợi ý khách | match | E3 | E2E | cao |
| 30 | Tin nhắc sáng căn thiếu một trường; sửa từng căn | MISSFIX | E4, E9 | E2E | vừa |
| 31 | Thêm / xoá ảnh, xoá ảnh cuối | | E5 | E2E | cao |
| 32 | Xoá căn; đổi Đã thuê / Còn trống, nhãn, tạo lại | | E6, E7, E8 | E2E | cao |
| 33 | Số chủ nhà (chỉ sửa trong app), cờ "số trong bài là của chính anh" | BOTPHONE, R2b-1 | tests/acceptance/redesign (r2b1) | TEST-ĐV | vừa |
| 34 | Sao chép link /s/ (hàng trong chi tiết căn), câu từ chối ngắn | COPYLINK, SMALLFIX4 | tests/test_copylink.py | TEST-ĐV | vừa |
| 35 | Bản đồ Google Maps Static (URL ký ở máy chủ), cụm đường gần phường | GMAP, MAPFIX1-2 | tests/acceptance/gmap, mapfix1, mapfix2 | TEST-ĐV | vừa |
| 36 | Danh sách căn dòng B4, chip trạng thái có số, đầu chi tiết căn mẫu A | REDESIGN, UIROW, LISTINGHEAD | tests/acceptance/redesign, uirow | TEST-ĐV | thấp |

### 4. Khách
| # | Tính năng | Lượt | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|---|
| 37 | Thêm khách: dán, từng bước, form app (quận → phường) | | C1, C2, C3 | E2E | cao |
| 38 | Trùng SĐT: hỏi, "Vẫn tạo mới" một chạm | | C4 | E2E | vừa |
| 39 | Sửa nhu cầu (thêm Hải Châu là THÊM, khớp theo ngay); giới hạn 3 lần sửa | REQEDIT | C5 + tests/acceptance/reqedit | E2E | cao |
| 40 | Khách tiếng Anh: ngân sách USD, ngôn ngữ nhớ cho lần gửi sau | | C6 | E2E | vừa |
| 41 | Huỷ khách / mở lại | | C7 | E2E | vừa |
| 42 | Ghi chú khách | | C8 | E2E | thấp |
| 43 | Khách không tiêu chí: lưu, không ghép, nhắc Sửa nhu cầu | | C9 | E2E | vừa |
| 44 | "Đã kí HĐ" hỏi hoa hồng một lần | | C10 | E2E | vừa |
| 45 | Chi tiết khách một thẻ (lưới 8 ô nhu cầu, khối ghi chú) | CLIENTINFO | tests/acceptance/uifix, uipolish* | TEST-ĐV | thấp |

### 5. Ghép căn - khách
| # | Tính năng | Lượt | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|---|
| 46 | Ghép cứng theo giá / quận / số phòng, căn mới khớp 2 khách | | E3, S2, S8 | E2E | cao |
| 47 | Xếp mềm theo mã nhu cầu, thú cưng, ngày dọn vào, thời hạn thuê; câu "vì sao hợp" | MATCHCODE | tests/mc_harness.py, test_mc_multiplier / parse / pets_surfaces | TEST-ĐV | cao |
| 48 | Màn web "Căn hợp với khách" (`/clients/:id/matches`) | MULTI, CBW | F1, F2, F3: GET /api/clients/:id/matches (thứ tự L1 trước L2, matched, suggested_ids, đếm) + thẻ Gợi ý của bot; màn web không bấm bằng trình duyệt. Thêm 36 tệp test nhắc /matches | E2E | cao |
| 49 | "Khách hợp với căn này" (`/listings/:id/clients`) | | 17 tệp test nhắc đường này; e2e chỉ O (liên kết sâu) | TEST-ĐV | vừa |

### 6. Gửi khách và trang /s/
| # | Tính năng | Lượt | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|---|
| 50 | Bot gửi 1 căn, ghi sent_listings |  | S1, F1, F2 | E2E | cao |
| 51 | Ba lối gửi: B chọn 3 căn hợp nhất, A chia sẻ trên thẻ, C không chọn khách | MULTI | S2, S3, S4 | E2E | cao |
| 52 | Tin theo ngôn ngữ khách (en) + trang /s/ cùng ngôn ngữ; bài đăng sẵn tiếng Việt | | S5, S11 | E2E | vừa |
| 53 | Free gửi qua bot và app (đã BỎ giới hạn 08/11) | FREESEND | S6: không bị từ chối, picker không có chữ nâng cấp, POST /api/share ghi sent_listings (chỉ 1 lượt gửi; chưa có kịch bản 12 lượt liên tiếp) + tests/test_freesend.py | E2E | cao |
| 54 | Khách không có căn hợp; gửi lại căn đã gửi; thứ tự căn | | S7, S9, S10 | E2E | vừa |
| 55 | Gửi cùng người tên giống ở hai môi giới | | S12 | E2E | thấp |
| 56 | Màn Chọn khách / Xem lại / Chọn để gửi: 4 trạng thái, nút đáy chỉ khi đã chọn, đếm theo danh sách gửi được | SENDSTATES 1-2, SETCOUNT | F3 (`_picker_state`: bot picker lật hết trang, tick giữ qua công tắc, nhãn công tắc) + F1/F2 (căn đã thuê rời danh sách gửi, GET /api/send/listings); KHÔNG kiểm "nút đáy chỉ khi đã chọn" và 4 trạng thái màn web. + tests/test_gd_s5_web_send.py, acceptance/sendstates | E2E | cao |
| 57 | Công tắc "Hiện cả căn cũ" ở hai màn web và nút Ẩn/Hiện căn cũ ở bot | OLDTOGGLE, BOTSTALE | F3: web include_stale=0/1 (stale_count, ls hiện/ẩn, lr đã thuê không bao giờ hiện), bot nút "Hiện cả căn cũ (1)" / "Ẩn", tập tắt = tập web; nút bấm trên màn web chưa chạy bằng trình duyệt. + tests/acceptance/oldtoggle | E2E | cao |
| 58 | Mẫu tin nhắn: 8 mẫu duyệt, bản en, nút VI/EN, mẫu riêng | TPLFIX, TPLEN | tests/test_tplen.py, test_tplen2_api.py, test_templates_*.py | TEST-ĐV | vừa |
| 59 | Chia sẻ thật: savePreparedInlineMessage (máy chủ) + shareMessage (app) | | Chỉ mô phỏng; chưa ai thử máy thật (mục C CLAUDE.md) | CHƯA | cao |
| 60 | /s/ một căn / ba căn / so sánh: nội dung, riêng tư, đếm, ảnh | | R1, R2 | E2E | cao |
| 61 | Khách đặt lịch trên /s/; môi giới nhận thẻ, xác nhận ở bot và app |  | R3, R8, R9 + F1 (bot), F2 (web), F3 (en): khách đặt lịch trên /s/, môi giới nhận thẻ và xác nhận | E2E | cao |
| 62 | Báo sai căn, khoá link đã huỷ / hết hạn, căn đã thuê rút khỏi link | | R4, R5, R6, R7 | E2E | cao |
| 63 | /s/ theo ngôn ngữ (vi/en/ko/zh/ru), giá bản địa 12.5M ₫/month, 1,250만 | SLANG, SLANG2 | R9 (chỉ tiếng Anh: html lang=en, không còn chữ UI Việt, một nút đổi về Việt, bản dịch en) + tests/acceptance/slang, slang2, sfix. ko/zh/ru và giá bản địa chỉ có test, không có kịch bản (đã sửa mã R10 thành R9) | E2E | vừa |

### 7. Lịch xem và hoa hồng (deal)
| # | Tính năng | Lượt | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|---|
| 64 | Đặt lịch từ thẻ khách ở bot; đặt trên web (mọi dạng sai); cảnh báo trùng giờ ±1 giờ |  | V1, V2, V3 + F1 (xác nhận bằng nút giờ), F2 (POST /confirm {time}) | E2E | cao |
| 65 | Nhắc 1 giờ trước, hỏi phản hồi sau, khách không đến, dời lịch | | V4, V5, V6, V7 | E2E | cao |
| 66 | Nhãn buổi xem đã qua + giữ nút phản hồi; S9 hỏi khách sau xem (phía môi giới) | VIEWDONE, VIEWDONEFIX, S9 | tests/acceptance/viewdonefix, s9, s9one | TEST-ĐV | vừa |
| 67 | Ghi / sửa / huỷ hoa hồng: phí 30% chỉ khách từ TrueNest, khoá hoá đơn, miễn phí trong đợt thử | deal30 | V9-V12 + F1 (deal bot), F2 (POST /api/deals, commission 12tr, fee 0) | E2E | cao |
| 68 | Môi giới báo chốt qua tin nhắc mở rộng; nhắc +24h / +3 ngày | S9b, 4B, 4C | tests/acceptance/s5s12, s9 | TEST-ĐV | vừa |

### 8. Hôm nay, nhắc việc
| # | Tính năng | Lượt | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|---|
| 69 | Hôm nay: ngày yên chỉ 1 tin, ngày bận mỗi việc báo một lần, 7 ngày liên tục | | T1, T2, T3 | E2E | cao |
| 70 | Công tắc nhắc, giờ yên lặng, bot dừng 07:30-09:30, 31 ngày không dùng, xưng hô | | T4, T5, T7, T8, T9 | E2E | vừa |
| 71 | Hôm nay ở bot = ở app | | T6 | E2E | vừa |
| 72 | Màn "Cần xem": mọi thứ bot đang giữ (nháp, ảnh lạc, bài giữ), mở / gộp / giữ / xoá, ảnh thu nhỏ | CANXEM, CXDRAFT, CXTHUMB, FIXPACK | tests/acceptance/canxem, cxdraft, cxthumb | TEST-ĐV | cao |
| 73 | Nhật ký liên hệ + nhắc khách đang chờ căn | CONTACTLOG | tests/acceptance/contactlog | TEST-ĐV | vừa |

### 9. Cài đặt, gói, tài khoản
| # | Tính năng | Lượt | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|---|
| 74 | Mở tài khoản: /start, xưng hô, SĐT, /help, deep link không lộ của người khác, /moi | | O1-O9 | E2E | cao |
| 75 | Đổi xưng hô trên app, bot dùng từ mới; tắt SĐT trong bài | | P1, P2 | E2E | vừa |
| 76 | Yêu cầu Premium (web + bot), admin duyệt | | P3 | E2E | vừa |
| 77 | Bật / tắt đợt thử (bot + web admin), đúng một tin báo; hết hạn giữa ngày | | P4, P5, P6 | E2E | vừa |
| 78 | Telegram cũ không có SettingsButton | | P7 | E2E | thấp |
| 79 | Bảng cấu hình ADMINCFG: đổi khoá trên màn quản trị thì bot/app đổi theo (DB > env > mặc định), nhật ký | ADMINCFG | tests/acceptance/admincfg; P4 chỉ chạm công tắc đợt thử | TEST-ĐV | vừa |
| 80 | Cài đặt thông báo, màn Bài đăng hiện gì | | test_uistates_xbroker_empty.py, test_err1_clean_sites.py (chỉ trạng thái màn) | TEST-ĐV | thấp |
| 81 | Dashboard (số liệu) | | test_redesign_r1.py, test_uipolish1.py (giao diện, chưa thấy đối chiếu số với DB) | TEST-ĐV | vừa |
| 82 | Trang chính: Hôm nay, khách cần căn, 5 dòng điều hướng | HUBMAP | O5, T6 + acceptance/uirow | E2E | cao |

### 10. Liên môi giới
| # | Tính năng | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|
| 83 | Đăng nhu cầu khách lên nhóm (3 chạm), riêng tư, tin tới người khớp | X1 | E2E | cao |
| 84 | Trả lời trong nhóm, chọn căn trên web, người yêu cầu thấy 1/3 | X2 | E2E | cao |
| 85 | Giữ chỗ hết hạn sau 60 phút, mở lại | X3 | E2E | vừa |
| 86 | Chủ sửa nhu cầu thì yêu cầu đang mở theo kịp | X4 | E2E | vừa |
| 87 | Xem phản hồi, chuyển lời qua bot, Kết nối | X5 | E2E | cao |
| 88 | Đóng yêu cầu: nhóm, DB, nút cũ | X6 | E2E | vừa |
| 89 | Nợ / bị cấm chặn giữ chỗ; đếm lượt thử | X7, X8 | E2E | vừa |

### 11. Lỗi, an ninh, thiết bị (mọi luồng)
| # | Tính năng | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|
| 90 | Phiên hết hạn 24 giờ: API 401 và app hiện màn hết phiên | Z1 | E2E | cao |
| 91 | initData giả: sai hash, sai token bot, thiếu header, ?demo=1 ở production | Z2 | E2E | cao |
| 92 | Môi giới A dùng id của B: luôn 404, dữ liệu B nguyên | Z3 | E2E | cao |
| 93 | Nút cũ, mất mạng khi lưu khách, một khối trang chính lỗi 500, bấm đúp, quá nhiều yêu cầu, lưu ảnh lỗi, giá đọc không ra, sticker/voice, dán bài giữa lúc chờ giá | Z4-Z12 | E2E | cao |
| 94 | Bàn phím thu nhỏ khung nhìn: nút đáy không che ô nhập (giả lập Chromium 390px, KHÔNG phải máy thật) | Z13 | E2E | vừa |


### 12. Bổ sung sau 10/11 sáng (main 941d26a; commit 35c8855..main)
| # | Tính năng | Lượt | Kiểm bằng | Nhãn | Mức |
|---|---|---|---|---|---|
| 95 | Chuỗi trọn nối liền: forward căn, khách (bot và web), gợi ý, gửi, /s/, khách đặt buổi, chốt giờ, chốt deal, căn đã thuê rời danh sách gửi; bot = web cho cùng đầu vào | E2EF13 | F1 (cửa bot), F2 (cửa web), F3 (khách en + căn đã thuê + căn cũ) | E2E | cao |
| 96 | Môi giới chọn giờ trong buổi khách đặt: lịch chờ bắt đầu ở giờ đầu hợp lệ, bot có nút giờ, API nhận time | BANDHOUR | F1 (nút vw:cfh:13..16, chọn 14 thành scheduled 14:00), F2 (từ chối thiếu/ngoài giờ rồi POST /confirm {time}), F3 (thông báo en). Chưa kiểm: bảng chọn giờ trong mini app (giao diện) + tests/acceptance/bandhour | E2E | cao |
| 97 | Căn cũ (>60 ngày) ẩn mặc định ở mọi picker / gợi ý; "N căn hợp" đếm theo danh sách mặc định; mọi căn cũ thì all_stale + nhắc công tắc | OLDDEFAULT | F3 (web include_stale 0/1, bot picker, Gợi ý tin N, Căn hợp, all_stale) + tests/acceptance/olddefault. Chưa kiểm: bấm công tắc trên màn web | E2E | cao |
| 98 | Khởi động lại giữa chừng giữ trạng thái "đang sửa" / "chờ giá"; dán bài mới lúc đang hỏi giá hoặc sửa giá được hiểu là bài mới, câu giá ngắn vẫn là giá | WAITFIX, REDFIX2 | F5b, F5c (soft), F6a, F6b, F6c, Z11 + tests/acceptance/waitstate | E2E | cao |
| 99 | Bài dài là rác ở câu hỏi giá: giữ đường hỏi lại, không thành bài mới | REDFIX3 | tests (S22 t_junk_long); F6 chỉ phủ bài đầy đủ, không phủ bài rác dài | TEST-ĐV | vừa |
| 100 | "High floor N" (N<=3) nghĩa là tầng N, bỏ "tầng cao" | HIFLOOR | tests/acceptance/hifloor (trong e2e chỉ Q T5 đọc P301) | TEST-ĐV | thấp |
| 101 | Trang /s/ gọn: giá số lớn + đồng nhỏ (en/ko/zh), ru số nhiều, ko /월, chữ công tắc ngôn ngữ, icon nội thất, tiêu đề danh sách không bị cắt | SFIX | tests/acceptance/sfix (31), slang2, slang; e2e chỉ R9 / F3 xem trang en | TEST-ĐV | vừa |

## b) Chỗ trống, xếp theo mức (bản b, sau khi grep mã kịch bản thật)
**Đã đóng so với bản a:** chuỗi trọn nối liền (F1 bot, F2 web, F3 khách en); khởi động lại giữa album/thẻ/chờ giá/câu hỏi trùng/tắt mềm (F4, F5); công tắc căn cũ ở API + bot (F3); dán bài mới lúc hỏi giá (F6). Bản a ghi sai mã R10 cho /s/ đa ngôn ngữ: kịch bản thật là R9, chỉ tiếng Anh.

**Cao, vẫn chưa có e2e (5 mục; mỗi mục: lý do, kịch bản đề xuất)**
1. **Mục 13 Đọc khu / đường / phường / hẻm / toà / tầng.** Lý do: bộ Q chạy LISTING_AI=0 nhưng chỉ vài bài có địa danh khó; ca khó (Doãn/Đoàn Khuê, Hòa Quý, An Hải Bắc, Hóa Sơn 7) nằm ở tests/acceptance/parser5, addrfix, hifloor, golden multicity1, không đi qua bot rồi tới ghép khách. Đề xuất Q41: forward 10 tin tên khó, kiểm quận/phường/đường của căn trong DB, rồi khách ở quận đó thấy căn trong /matches, khách quận khác thì không.
2. **Mục 22 AI viết Mô tả.** Lý do: sim luôn tắt AI, cần giả lời AI (hoặc holdout đã có) mới đi qua đường thật. Đề xuất R11: bật AI giả có SĐT và tiện ích bịa trong đầu ra, kiểm mô tả lưu không SĐT, /s/ không hiện mô tả khi chưa mark_broker.
3. **Mục 47 Xếp mềm MATCHCODE.** Lý do: F1-F3 chỉ ghi trường khách (ngày dọn, thuê tháng), không kiểm thứ tự xếp hay câu "vì sao hợp". Đề xuất F7: khách nuôi mèo, dọn 1/12, thuê 12 tháng với 3 căn khác chính sách thú cưng/ngày trống: thứ tự và lý do giống nhau ở bot và /api/clients/:id/matches.
4. **Mục 59 Chia sẻ thật (shareMessage / savePreparedInlineMessage).** Lý do: cần Telegram thật, giả lập chỉ chứng minh máy chủ gọi đúng API. Đề xuất: giữ ở danh sách thiết bị (mục 8) và thêm 1 kịch bản chỉ kiểm máy chủ gọi savePreparedInlineMessage với đúng URL /s/<token> và chặn khi thiếu quyền.
5. **Mục 72 Màn Cần xem.** Lý do: 3 loại (nháp, ảnh lạc, bài giữ) chỉ có test chấp nhận; F4/F5 dựng được các trạng thái này nhưng không mở màn. Đề xuất F8: sau F4a/F5a, GET /api/canxem liệt kê đúng 3, xoá 1 thì Hôm nay giảm đúng 1, ảnh lạc quá 3 ngày biến mất.

**Cao, có e2e nhưng một phần giao diện chưa kiểm (chỉ máy thật hoặc trình duyệt)**
- Mục 96 BANDHOUR: bảng chọn giờ trong mini app (bot và API đã có F1/F2). Lý do: giao diện. Đề xuất: dựng Chromium 390px như Z13, bấm một giờ trong bảng.
- Mục 97 + 57 OLDDEFAULT: bấm công tắc "Hiện cả căn cũ" trên màn web Chọn để gửi / Căn hợp. Đề xuất như trên (Chromium 390px).
- Mục 56: nút đáy chỉ hiện khi đã chọn và 4 trạng thái của màn web.

**Vừa**
- Mục 6, 8: ảnh muộn/ảnh lẻ >10 phút hỏi ghép, nhắc 10 phút và hết hạn 3 ngày của câu hỏi trùng (F5d mới chứng minh nút cũ còn sống qua khởi động lại).
- Mục 21: tải 100 người đã đo bằng scripts/dev/concur_load.py, KHÔNG ĐẠT (p95 ack 9,3-13,5 s > 5 s); chưa thành cổng tự chạy.
- Mục 26, 73, 66, 68, 79, 81: lead RID, nhật ký liên hệ, S9/S9b, ADMINCFG, Dashboard (đối chiếu số với DB) chỉ có test.
- Mục 99 REDFIX3 (bài rác dài), 101 SFIX (ko/zh/ru), 35 bản đồ, 58 mẫu tin en: chỉ test.
- Mục 53: S6 chỉ gửi 1 lượt; chưa có kịch bản 12 lượt liên tiếp của Free.
- F5c còn ở mức ghi hiện trạng (chưa có quyết định khi khởi lại lúc đang sửa giá).

## c) Bản đồ màn mini app môi giới
Số chạm lấy từ `docs/design/navigation-2026-10-17.md` (mục 3.3 và cây trang), KHÔNG đo lại trên bản đang chạy. Bốn trạng thái: tôi chỉ grep mã, chưa chạy.
Cơ chế chung: `ui2.js` có `UI.load` (dòng ~398-421: dựng skeleton, lỗi qua `errorState`; `errorState` xử lý riêng 401 và không có nút Thử lại), `emptyState`, `skeleton`. Màn dùng `UI.load` tự có tải / lỗi / 401; trạng thái rỗng thì mỗi trang tự truyền.

| Route | Tệp | Chạm từ trang chính | Tải | Rỗng | Lỗi | 401 |
|---|---|---|---|---|---|---|
| `/` trang chính | pages-hub | 0 | có | có (4 chỗ) | có | có |
| `/dashboard` | pages-hub | 1 | có | có | có | có |
| `/listings` Quản lý căn | pages-listings | 1 | có | có (4) | có (8) | có |
| `/listings/:id` chi tiết căn | pages-listings | 2 | có | có | có | có |
| `/listings/:id/clients` khách hợp | pages-listings | 3-4 | có | có | có | có |
| `/listings/new`, `/listings/:id/edit` | pages-forms | 1 / 3 | có | không cần | có (15) | có (6) |
| `/listings/:id/post` bài đăng | pages-more | 3 | có | có | có | có |
| `/clients`, `/clients/:id` | pages-lists | 1 / 2 | có | có (6) | có | có |
| `/clients/new`, `/clients/:id/edit` | pages-forms | 1 / 3 | có | không cần | có | có |
| `/clients/:id/matches` Căn hợp với khách | pages-more | 3 (ngoại lệ có chủ ý) | có | có | có | có |
| `/send/clients`, `/send/review` | pages-more | từ chế độ Chọn để gửi hoặc Căn hợp: 3+ | có | có (SENDSTATES) | có | có |
| `/viewings`, `/viewings/new` | pages-lists, pages-forms | 1 / 1 | có | có | có | có |
| `/deals`, `/deals/:id`, `/deals/new` | pages-lists, pages-forms | 1 / 2 / 2 | có | có | có | có |
| `/shares` | pages-lists | 2 (qua hàng lối tắt Căn hộ) | có | có | có | có |
| `/xbroker`, `/xbroker/:id` | pages-lists, pages-more | 1 / 2 | có | có | có | có |
| `/tools`, `/tools/templates` (+ `/new`, `/:key`, `/:id/edit`), `/tools/marketing` | pages-tools | 1 / 2 / 3 | có | có (3) | có (13) | có (7) |
| `/canxem`, `/canxem/:kind/:id` | pages-canxem | 1 (dòng trong Hôm nay) / 2 | có (16 chỗ skeleton) | có (1) | KHÔNG thấy xử lý lỗi riêng, dựa UI.load | có (1) |
| `/profile`, `/profile/edit`, `/profile/notifications`, `/profile/upgrade` | pages-lists, forms, more | 1 / 2 / 2 / 2 (gửi yêu cầu nâng gói: 3) | có | có | có | có |
| `/settings`, `/settings/post` | pages-more | 1 / 2 | có | có | có | có |
| `/admin`, `/admin/log`, `/admin/:group` | pages-admin | ẩn với người thường | có | KHÔNG (0 chỗ) | có (3) | có (2) |
| `/help`, `/welcome` | pages-static, pages-hub | 1 | không cần | có | không cần | không cần |

Điểm cần nhìn: (1) `/canxem` không có xử lý lỗi riêng trong tệp, chỉ trông vào cơ chế chung; (2) `/admin` không có trạng thái rỗng (danh sách cấu hình ít khi rỗng); (3) tài liệu điều hướng ghi nhiều ngoại lệ 3 chạm đã duyệt (sửa căn/khách, ghi chú, huỷ/mở lại khách, nâng gói, Căn hợp với khách), số chạm lấy từ tài liệu, chưa ai đếm lại.

## d) Con số tổng (bản b: đếm theo 101 dòng ở bảng a)
| Chỉ số | Bản a (sáng 10/11) | Bản b |
|---|---|---|
| Tính năng luồng môi giới liệt kê | 94 | 101 (thêm 7: mục 95-101) |
| Có kịch bản e2e | 64 (68%) | 72 (71%) |
| Chỉ có test đơn vị / chấp nhận (kể cả đo tải riêng) | 28 (30%) | 28 (28%) |
| Chưa ai kiểm | 2 (mục 21, 59) | 1 (mục 59; mục 21 chuyển sang "có công cụ đo", kết quả KHÔNG ĐẠT) |
| Mức cao mà không có e2e | 9 | 5 (mục 13, 22, 47, 59, 72) |

Đối chiếu: 72+28+1 = 101. Chuyển TEST-ĐV sang E2E: mục 9, 48, 56, 57 (các mục 48, 56, 57 chỉ ở mức API + bot, màn web chưa bấm bằng trình duyệt). Mục thêm e2e: 95, 96, 97, 98; thêm TEST-ĐV: 99, 100, 101. Kịch bản: 154 -> 160 (F1-F6). Cách kiểm: grep mã F1-F6 và nhãn `result(...)` của các họ O L E C S R V T P X Z Q; chưa đọc từng phép kiểm bên trong các họ cũ.
