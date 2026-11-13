# Nhiều môi giới dùng bot cùng lúc — đo lại 2/11/2026 (thay bản 1/11, bản đó có hai lỗi đo)

Nguồn: bản chép C:\tmp\multibroker-tree chép mới từ D:\TrueNest\TrueNestNAME @30cbdaa + chưa commit, hash `git diff HEAD` e81e1f48232f (bản 1/11 là 71e00792cabd). PTB 21.6. bot.main() nguyên văn; Request giả 80 ms (nhóm sens200: 200 ms); DB tạm C:\tmp qua BOT_DB_PATH; mạng chặn ở socket; AI giả tại listing_ai._call_model, trễ đo được trung bình 2,79 s, tối đa 5,9 s (poisson_1_on). Script: mb_harness.py (mode poisson|burst|n1; mode load cũ bị khoá, cần --legacy), run_matrix.sh, table.py. Số liệu: C:\tmp\multibroker\v2\*.json + *_sent.jsonl. Mỗi cấu hình chạy MỘT lần, seed 7. Mỗi lần gửi dùng một uid riêng (mỗi môi giới 1 tin), tỉ lệ bài chữ+ảnh / forward / album 4 ảnh đều nhau.

## Ba lỗi công cụ đã sửa
1. first_reply cũ lấy mọi tin bot gửi uid sau t_in (gồm trả lời của tin trước). Nay mỗi lần gửi là một uid riêng nên mọi tin tới uid đó thuộc đúng lần gửi; T1/T2 tính từ lúc phần cuối vào hàng đợi, T3 từ lúc bấm Lưu.
2. run_seconds cũ dừng trước khi hàng đợi cạn. Nay đo tới khi hàng đợi rỗng và updates_in == started == done (assert). Số lần broker_run hết giờ (bỏ cuộc): 0 ở mọi lần chạy (trần 7200 s mỗi lần gửi).
3. Lỗi thứ ba tìm ra giữa chừng (lượt chạy đầu đã bỏ): quy tắc "im 25 s thì coi là không có thẻ" cắt sớm album khi hệ thống nghẽn, làm 94/337 ca ở tốc độ 1/giây thành "không phản hồi" giả. Nay chỉ kết luận khi hàng đợi rỗng và cả hệ thống không gửi tin nào 40 s.

## Tự kiểm
- N=1, AI tắt, tính lại từ file *_sent.jsonl độc lập với bộ đo: khớp từng số. paste T1 0,33 / T2 7,44 / T3 0,25 s; forward T2 1,80; album T2 4,09 (≈ cửa gom ảnh 2 s + chờ 1,0–1,5 s + các lệnh gửi 80 ms; paste ≈ cửa 5 s + 1,0–1,5 s + xử lý). Đây là tính lại từ log, không có đồng hồ bấm tay bên ngoài. AI bật N=1 (chạy trước khi sửa lỗi 3, N=1 không bị ảnh hưởng): paste T2 9,66; forward 4,19; album 6,16.
- Mọi lần chạy: T2 >= T1 mỗi ca, max chờ <= tổng thời gian chạy, số lần gửi = kế hoạch, updates vào = xong. Ngoại lệ: kiểm "thử mạng = 0" báo 5 lần thử bị chặn ở các lần chạy dài hơn 300 s (0 ở lần ngắn); JSON vẫn được lưu trước khi tiến trình thoát mã lỗi. Nghi job map_tick 300 s; chưa ai kiểm. Mạng đã bị chặn nên không đổi số đo ngoài thời gian job.
- Tải máy: CPU toàn máy trung bình 18–35% (đỉnh 83–99% khi Poisson nặng) ở lượt chạy này, 75–83% ở lượt chạy đã bỏ; Codex và phiên khác chạy cùng. Tối đa 5 tiến trình đo cùng lúc. Chênh giữa hai lượt (burst_50_off 90 s so với 117 s) cho thấy nhiễu cỡ 20–30%; chỉ chênh lớn hơn mới đáng tin.

## Bảng (giây, p50/p95/max). T1 = phản hồi đầu tiên sau phần cuối, T2 = thẻ xác nhận, T3 = bấm Lưu tới tin kế. Ca nhận câu "ghép ảnh vào bài nào?" thay thẻ nằm ở cột "không phản hồi" của T2/T3.

| lần chạy | AI | số lần gửi | chạy hết (s) | T1 p50/p95/max | T2 p50/p95/max | T3 p50/p95/max | nháp do hẹn 5s | hàng đợi giữa->cuối | T2 p50 theo 3 phần thời gian | không phản hồi | bỏ cuộc | CPU máy mean/max | CPU tiến trình |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| burst_5_off | off | 5 | 12.8 | 0.2/3.1/3.1 | 4.7/9.1/9.1 | 0.2/0.3/0.3 | 0/5 (giữ bài tổng 1) | 2->2 | 4.6/4.7/9.0 | T1 0 T2 0 T3 0 | 0 | 24.8/28.8 | 12.3 |
| burst_5_on | on | 5 | 15.2 | 5.1/11.5/11.5 | 6.6/11.8/11.8 | 0.2/0.2/0.2 | 0/5 (giữ bài tổng 1) | 2->2 | 5.1/6.6/11.5 | T1 0 T2 0 T3 0 | 0 | 21.0/25.6 | 8.5 |
| burst_20_off | off | 20 | 72.6 | 9.2/19.5/20.5 | 12.0/23.4/25.1 | 12.0/16.5/16.9 | 3/20 (giữ bài tổng 9) | 30->44 | 4.8/11.3/20.2 | T1 0 T2 1 T3 1 | 0 | 19.0/29.1 | 9.2 |
| sens200_burst_20_off | off | 20 | 86.7 | 14.9/28.2/31.1 | 19.2/32.5/35.0 | 15.7/24.3/24.3 | 4/20 (giữ bài tổng 10) | 32->45 | 6.3/17.7/28.5 | T1 0 T2 2 T3 2 | 0 | 27.4/41.6 | 8.2 |
| burst_20_on | on | 20 | 96.9 | 23.5/45.4/47.8 | 28.5/52.0/52.4 | 19.3/38.5/38.9 | 5/20 (giữ bài tổng 11) | 30->43 | 8.1/28.0/45.4 | T1 0 T2 3 T3 3 | 0 | 18.2/29.4 | 6.5 |
| sens200_burst_20_on | on | 20 | 109.4 | 32.1/51.1/52.3 | 37.6/55.4/59.8 | 20.7/45.0/45.5 | 4/20 (giữ bài tổng 10) | 32->44 | 9.1/36.9/51.1 | T1 0 T2 3 T3 3 | 0 | 28.2/41.1 | 6.8 |
| burst_50_off | off | 50 | 116.7 | 16.5/40.9/45.6 | 23.1/47.6/50.6 | 40.4/48.7/48.9 | 16/50 (giữ bài tổng 33) | 82->112 | 6.7/23.3/41.2 | T1 0 T2 14 T3 14 | 0 | 18.8/28.7 | 11.0 |
| burst_50_on | on | 50 | 164.1 | 32.6/82.0/90.1 | 40.3/90.4/99.8 | 70.2/94.6/95.7 | 17/50 (giữ bài tổng 34) | 85->112 | 11.7/42.0/81.9 | T1 0 T2 16 T3 16 | 0 | 22.3/59.4 | 8.7 |
| poisson_0.1_off | off | 46 | 333.7 | 3.7/7.2/8.7 | 3.8/7.6/8.7 | 0.2/0.8/1.3 | 0/46 (giữ bài tổng 15) | 0->0 | 4.1/3.8/4.0 | T1 0 T2 0 T3 0 | 0 | 35.3/58.9 | 6.1 |
| poisson_0.1_on | on | 46 | 336.7 | 5.0/11.2/13.1 | 7.0/13.2/15.0 | 0.2/1.2/4.6 | 0/46 (giữ bài tổng 15) | 0->0 | 7.0/6.4/8.3 | T1 0 T2 0 T3 0 | 0 | 33.8/55.0 | 6.3 |
| poisson_0.2_off | off | 73 | 313.5 | 3.3/7.3/8.4 | 4.0/8.4/11.0 | 0.2/1.9/2.5 | 0/73 (giữ bài tổng 25) | 0->0 | 4.9/4.0/3.9 | T1 0 T2 0 T3 0 | 0 | 33.9/59.3 | 8.5 |
| poisson_0.2_on | on | 73 | 316.4 | 5.4/10.8/14.1 | 8.0/15.3/17.5 | 1.1/5.9/10.2 | 0/73 (giữ bài tổng 25) | 0->3 | 9.0/8.0/7.5 | T1 0 T2 0 T3 0 | 0 | 34.8/61.2 | 9.0 |
| poisson_0.3_off | off | 112 | 334.5 | 2.7/7.3/9.2 | 4.5/10.5/12.7 | 0.9/3.9/5.7 | 0/112 (giữ bài tổng 37) | 0->0 | 4.5/4.0/5.6 | T1 0 T2 0 T3 0 | 0 | 27.5/83.2 | 12.2 |
| sens200_poisson_0.3_off | off | 112 | 339.8 | 4.8/10.4/14.3 | 8.0/14.2/17.4 | 4.1/9.2/11.9 | 0/112 (giữ bài tổng 37) | 0->10 | 8.1/6.7/9.0 | T1 0 T2 0 T3 0 | 0 | 35.0/68.8 | 13.8 |
| poisson_0.3_on | on | 112 | 339.6 | 8.0/17.1/19.7 | 12.2/20.8/24.2 | 6.5/12.7/16.5 | 0/112 (giữ bài tổng 37) | 0->7 | 13.3/11.8/11.9 | T1 0 T2 0 T3 0 | 0 | 33.0/61.3 | 12.4 |
| sens200_poisson_0.3_on | on | 112 | 419.2 | 31.1/41.6/47.0 | 36.8/47.1/53.8 | 30.6/38.2/45.2 | 1/112 (giữ bài tổng 38) | 41->46 | 28.3/40.0/37.9 | T1 0 T2 1 T3 1 | 0 | 33.5/67.9 | 11.6 |
| poisson_0.5_off | off | 184 | 340.0 | 5.0/12.1/15.4 | 8.4/15.7/20.2 | 4.2/10.4/13.4 | 0/184 (giữ bài tổng 61) | 1->18 | 7.2/6.4/11.7 | T1 0 T2 0 T3 0 | 0 | 28.2/99.7 | 18.9 |
| poisson_0.5_on | on | 184 | 511.4 | 40.6/112.9/121.8 | 47.1/117.2/125.4 | 44.9/112.4/116.5 | 4/184 (giữ bài tổng 65) | 69->155 | 25.2/46.5/103.8 | T1 0 T2 3 T3 3 | 0 | 29.0/83.5 | 12.6 |
| poisson_1_off | off | 337 | 552.3 | 80.8/146.2/153.4 | 84.1/149.8/158.8 | 89.5/144.9/151.8 | 0/337 (giữ bài tổng 112) | 203->361 | 31.9/84.1/142.8 | T1 0 T2 0 T3 0 | 0 | 27.2/97.5 | 19.2 |
| poisson_1_on | on | 337 | 1071.4 | 279.7/493.7/511.1 | 277.5/503.2/530.9 | 312.1/498.4/530.0 | 24/337 (giữ bài tổng 135) | 351->629 | 99.5/285.7/476.3 | T1 0 T2 12 T3 12 | 0 | 31.1/99.3 | 17.2 |

Quy đổi: lần gửi/giây x 3600 / 5 tin mỗi môi giới mỗi giờ cao điểm = số môi giới
  0.1 lần/giây = 360 tin/giờ = 72 môi giới (5 tin/giờ/người)
  0.2 lần/giây = 720 tin/giờ = 144 môi giới (5 tin/giờ/người)
  0.3 lần/giây = 1080 tin/giờ = 216 môi giới (5 tin/giờ/người)
  0.5 lần/giây = 1800 tin/giờ = 360 môi giới (5 tin/giờ/người)
  1 lần/giây = 3600 tin/giờ = 720 môi giới (5 tin/giờ/người)


## Đọc số
- Đã xác minh (đo, một lần chạy mỗi mức): nghẽn thật khi Poisson. AI tắt: 0,3 ổn (hàng đợi 0, T2 p50 4,5), 0,5 bắt đầu nghẽn (hàng đợi 1 -> 18, T2 p50 theo ba phần thời gian 7,2/6,4/11,7), 1,0 nghẽn hẳn (hàng đợi 203 -> 361, T2 p50 32 -> 84 -> 143, 552 s để cạn 337 lần gửi). AI bật: 0,3 sát ngưỡng (hàng đợi 0 -> 7, T2 p50 12,2), 0,5 nghẽn (69 -> 155; T2 p50 25 -> 47 -> 104), 1,0 nghẽn nặng (cạn sau 1071 s, T2 p50 277, p95 503).
- Công suất xấp xỉ suy từ lúc nghẽn: AI tắt ~0,6 lần gửi/giây, AI bật ~0,31 lần/giây (337 lần gửi cạn trong 552 / 1071 s). Quy đổi 5 tin/giờ/người: 0,1/giây = 72 môi giới; 0,2 = 144; 0,3 = 216; 0,5 = 360; 1 = 720. Ngưỡng nghẽn: AI bật ~220 môi giới, AI tắt ~430 môi giới. Một lần chạy mỗi mức, chưa lặp.
- Dồn một lúc: 5 người xong sau 13–15 s (T2 p95 9–12 s). 20 người: T2 p95 23 s (AI tắt) / 52 s (AI bật), cả nhóm xong sau 73 / 97 s. 50 người: T2 p95 48 / 90 s, T3 (bấm Lưu) p95 49 / 95 s, xong sau 117 / 164 s; hàng đợi đỉnh ~112 update.
- Bài thành nháp vì quá cửa 5 giây (tin giữ do hẹn giờ): 0 ở Poisson tới 0,3 và ở 0,5 AI tắt; 4/184 ở 0,5 AI bật; 24/337 ở 1,0 AI bật; dồn 20 người 3–5 ca (15–25%); dồn 50 người 16–17 ca (~33%).
- Hệ quả thấy được: ở burst_50 có 14–16 ca forward không nhận thẻ mà nhận "Anh muốn ghép ảnh này vào bài nào ạ?" (chữ bị giữ, ảnh tới sau cửa 5 s); poisson_1_on 12 ca; burst_20 1–3 ca. Là hành vi sản phẩm (đã xem chuỗi tin một ca), không phải lỗi công cụ; người dùng phải bấm chọn thêm một lần.
- Độ nhạy Request giả 200 ms: burst_20 chậm thêm ~19% (AI tắt 73 -> 87 s) và ~13% (AI bật); Poisson 0,3 AI tắt T2 p50 4,5 -> 8,0; AI bật từ sát ngưỡng sang nghẽn (T2 p50 12 -> 37, hàng đợi 41 -> 46). Độ trễ mạng Telegram thật làm dịch ngưỡng; 80 ms có thể lạc quan.
- Thiếu bằng chứng: thời gian tải ảnh thật và mạng Telegram thật (Request giả); mỗi cấu hình một lần, chưa có khoảng dao động; ngưỡng nằm giữa hai mức đo, không phải điểm đo; AI giả mô phỏng phân phối trễ, không phải API thật.
- Chưa ai kiểm: nguồn 5 lần thử mạng; ảnh hưởng tải máy lên từng lần chạy riêng lẻ (chỉ có chỉ số CPU).

## Đo trần với xử lý song song (2/11, C:/tmp/multibroker/v3, run_ceiling.sh)
Chỉ thêm concurrent_updates(256), không khoá theo người, không sửa code khác. Máy bận (CPU toàn máy 94% ở mức 1 và 2 tin/giây vì Codex chạy cùng).
1 tin/giây: ổn, thẻ p50 5,3 giây AI tắt, 8,1 AI bật; mất thẻ 3/143 và 1/143. 2 tin/giây: hỏng, thẻ p50 26 và 61 giây, 81 và 130/247 quá cửa 5 giây, 26 và 29 mất thẻ. Vòng lặp sự kiện đứng tới 9-29 giây từ mức 2 trở lên. Chưa rõ nguyên nhân đứng vòng lặp: cần đo lại lúc máy rảnh, có ghi hàm chặn.
