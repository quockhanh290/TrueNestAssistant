# DEMANDHOOK — đề bài code phương án A (Khanh duyệt 29/11/2026)

Nguồn: `docs/research/broker-onboarding-2026-11-29.md`, mục 4A và mục 6.
Người làm code đọc `D:\TrueNest\codex_rules.md` (R1–R19) trước khi bắt đầu.
Test chấp nhận do Opus viết trước, đặt ở `tests/acceptance/demandhook/`. Người code không viết hay sửa test quyết định đạt/trượt của chính mình.

## Mục tiêu

MG mới bấm Bắt đầu thì thấy ngay có bao nhiêu người đang tìm thuê ở khu của mình. Mỗi sáng MG nhận một khối số đếm trong bản tin sáng. MG không phải làm thêm thao tác nào hằng ngày.

Dữ liệu chỉ là **số đếm** do Radar xuất ra. Không có tên, SĐT, link hay nội dung bài của ai đi vào TrueNest.

## Quyết định của Khanh (29/11, không đổi khi chưa hỏi lại)

1. Làm phương án A, chỉ dùng số đếm. Làm A xong mới mời 2–3 MG.
2. Bài trong nhóm vẫn cần 1 chạm "Đúng rồi" để lưu. **Không** tự lưu nháp. Lô A-0 trong tài liệu nghiên cứu bị bỏ.
3. MG kho trống vẫn nhận bản tin sáng: tối đa 1 tin mỗi ngày, có nút tắt.
4. Luật "hợp căn": cùng quận, số phòng nằm trong khoảng người đó tìm, giá căn không vượt ngân sách quá 20%. Người thiếu quận hoặc thiếu số phòng thì không được đếm vào "hợp".
5. Không nói nguồn cụ thể. Câu chữ chỉ ghi "người đang tìm thuê ở Đà Nẵng".

## Hợp đồng dữ liệu: tệp số đếm từ Radar

- **Đường dẫn.** Lấy từ biến môi trường `DEMAND_COUNTS_PATH`. Mặc định trên VPS là `/var/lib/radar-export/demand_counts.json`.
- **Ai ghi, ai đọc.** Radar ghi, TrueNest chỉ đọc. TrueNest không bao giờ ghi vào tệp này.
- **Lịch.** Radar ghi lại mỗi giờ, ghi nguyên tử (ghi tệp tạm rồi đổi tên).
- **Nội dung** (mẫu dưới là ví dụ, không phải số thật):

```json
{
  "schema": 1,
  "generated_at": "2026-11-29T08:00:00+07:00",
  "windows": {
    "24h": {"people_total": 46, "people_with_district": 32,
             "cells": [{"districts": ["Ngũ Hành Sơn", "Sơn Trà"], "bed_min": 1, "bed_max": 1,
                        "budget_bucket_m": 10, "people": 3}, "..."]},
    "7d":  {"...": "cùng cấu trúc"}
  }
}
```

- **Một ô (`cell`)** là một nhóm người có cùng tổ hợp: các quận tìm, khoảng số phòng, bậc ngân sách. Số người của mỗi ô là số người riêng, đã gom trùng.
  - `districts` là danh sách quận theo tên cũ: Ngũ Hành Sơn, Sơn Trà, Hải Châu, Thanh Khê, Cẩm Lệ, Liên Chiểu, Hội An. Danh sách rỗng nghĩa là không rõ quận.
  - `bed_min` / `bed_max`: studio tính là 0 phòng. Bằng null nghĩa là không rõ.
  - `budget_bucket_m` là ngân sách tính bằng triệu, làm tròn xuống bậc 1 triệu. Bằng null nghĩa là không rõ.
- **Không có trường nào định danh người.** Ô nào có dưới 1 người thì không được xuất.
- Vì mỗi ô giữ nguyên **cả danh sách quận** của người trong ô, TrueNest đếm được "người có tính quận X" và "người có tính X hoặc Y" mà không đếm trùng.

## Luật nghiệp vụ chung (một hàm thuần, đặt trong tệp mới `db/demand_counts.py`)

- **L1. Đọc tệp.** Tệp thiếu, sai dạng, `schema` khác 1, hoặc `generated_at` cũ hơn 3 giờ → coi như **không có số**. Mọi chỗ dùng số thì quay về hành vi cũ, không ghi log lỗi ồn ào (chỉ một dòng log mức info mỗi giờ).
- **L2. Đếm theo khu.** Số người có tính ít nhất một quận trong tập S bằng tổng `people` của các ô có danh sách quận giao với S.
  - **Không bao giờ cộng số của từng quận với nhau.**
  - Ví dụ thật ngày 29/11, khung 7 ngày: Ngũ Hành Sơn hoặc Sơn Trà ra 171 người. Cộng 117 + 113 = 230 là sai.
- **L3. Đếm "hợp căn" cho một MG.** Một ô được tính là hợp khi có ít nhất một căn "đang cho thuê" của MG thoả cả ba điều:
  - quận của căn nằm trong danh sách quận của ô;
  - số phòng của căn nằm trong khoảng `bed_min` – `bed_max`;
  - giá căn không vượt quá ngân sách × 1,2. Ngân sách lấy cận trên của bậc, tức `budget_bucket_m` + 1 triệu.

  Kết quả là tổng `people` của các ô hợp.
  - Ô thiếu quận, thiếu số phòng hoặc thiếu ngân sách thì **không** được tính vào "hợp".
  - Căn thiếu quận, số phòng hoặc giá thì không dùng để khớp.
  - "Đang cho thuê" là căn có trạng thái đang mở cho thuê, theo đúng định nghĩa của Quản lý căn. Không tính căn nháp, căn đã thuê, căn đã xoá.
  - Quận của căn lấy từ trường `district` trong dữ liệu đã đọc của căn. So khớp tên quận qua `geo.locations` và `district_code`, không tự viết hàm chuẩn hoá mới.
- **L4. "Căn hợp nhiều nhất".** Là căn của MG khớp với nhiều người nhất. Hai căn bằng nhau thì lấy căn mới cập nhật hơn. Tên căn hiện theo cách Quản lý căn đang hiện.
- **L5. "Người ta tìm mà kho chưa có".** Trong các quận của MG, lấy nhóm "số phòng × khoảng giá" có nhiều người nhất mà không ô nào trong nhóm được căn nào của MG khớp. Khoảng giá dùng 4 mức: dưới 7 tr, 7–12 tr, 12–20 tr, từ 20 tr trở lên. Chỉ in một dòng, và chỉ in khi nhóm đó có từ 3 người trở lên.
- **L6. Khu của MG.**
  - MG chưa có căn: lấy quận từ mã khu đã lưu lúc bấm Bắt đầu (lô A-1).
  - MG đã có căn: lấy tối đa 2 quận có nhiều căn đang cho thuê nhất.
  - Không có cả hai: dùng toàn thành phố, tức `people_total`.
- **L7. Không bao giờ in số 0.** Dòng nào có số bằng 0 thì bỏ cả dòng.
- **L8. Câu chữ.**
  - Dùng "người đang tìm thuê".
  - Với một quận, viết "có tính <quận>". Không viết "ở <quận>", vì phần lớn người tìm một quận còn tìm thêm quận khác.
  - Hai quận: "ở <A> hoặc <B>".
  - Toàn thành phố: "ở Đà Nẵng".
  - Không nhắc Facebook, Radar hay bất kỳ nguồn nào.

## Lô A-R (phiên Radar làm)

Xem `.coord/demandhook-2026-11-29/radar-brief.md`. Các lô dưới đây không phải chờ A-R: làm và test bằng tệp mẫu đặt trong `tests/acceptance/demandhook/fixtures/`.

## Lô A-1: mã khu trong link Bắt đầu, câu số đếm sau đăng ký

- **Tệp sửa:**
  - `bot.py`: chỗ nhận lệnh Bắt đầu (`cmd_start`, đoạn đọc mã sau `start=`) và bước cuối đăng ký `_onboard2_finish`;
  - thêm cột lưu mã khu của MG (migration trong `db/core.py`, theo mẫu migration có sẵn).
- **Luật:**
  - Mã khu có dạng `k_<mã quận>`, mã quận lấy từ `district_code` (ví dụ `k_ngu_hanh_son`). Giới hạn của `startapp` là 64 ký tự, chữ thường, số và gạch dưới.
  - Có thể ghép với mã giới thiệu đang có. Định dạng ghép (ví dụ `ref_<id>__k_<mã>`) do người code đề xuất, nhưng **mã `ref_` cũ phải chạy y như trước**.
  - Mã khu chỉ dùng để chọn câu chào. **Không** dùng để phân quyền.
  - Mã sai hoặc lạ thì bỏ qua im lặng.
- **Câu mới:** thay câu "điểm uy tín" ở bước cuối đăng ký, **chỉ khi có số** theo luật L1. Câu dùng khung 7 ngày theo L2 và L6, có thêm loại căn được tìm nhiều nhất. Ví dụ:
  > "7 ngày qua có 117 người đang tìm thuê có tính Ngũ Hành Sơn, nhiều nhất là 1PN và studio 7–20 triệu. Anh đưa căn vào: có khách tìm căn hợp căn của anh, em báo ngay để anh gửi căn. Mỗi sáng em báo thêm bao nhiêu người đang tìm thuê hợp căn của anh."

  Kèm 2 nút: "➕ Thêm Daisy vào nhóm đăng bài" (lô A-2) và "📝 Chuyển tiếp bài ở đây" (giữ hành vi của nút "Gửi tin đầu tiên" hiện nay).
- **Không có số** thì giữ nguyên câu và nút hiện nay.
- **Test chấp nhận cần có:**
  1. Có mã khu và tệp mẫu → câu có đúng số theo L2, có chữ "có tính", không có số 0.
  2. Không mã khu → số toàn thành phố.
  3. Tệp cũ hơn 3 giờ, hoặc thiếu tệp → câu cũ, byte giống hệt.
  4. `ref_<id>` vẫn báo người mời như cũ.
  5. Mã lạ thì không lỗi.
  6. Câu không chứa "Facebook" hay "Radar".

## Lô A-2: nút thêm Daisy vào nhóm

- **Tệp sửa:** `bot.py` (nút trong câu của lô A-1), `core/group_intake.py` (nếu cần nhận mã `startgroup`).
- **Luật:**
  - Nút mở link `https://t.me/<tên bot>?startgroup=<mã>`. Tên bot lấy từ cấu hình đang có, không ghi cứng.
  - Khi bot được thêm vào nhóm, giữ nguyên luật GROUPINTAKE 29/11: chỉ MG đã đăng ký mới thêm được bot; bot im lặng trong nhóm; tin riêng gửi cho người thêm dùng câu đang có `joined_text`.
- **Đường lùi:** cùng tin có thêm một dòng hướng dẫn 1 câu thêm tay, phòng khi máy không mở được link.
- **Thử máy thật** (mục C của CLAUDE.md): iOS, Android và Desktop đều mở được danh sách nhóm. Ghi kết quả vào báo cáo, ảnh chụp do phiên thử làm.
- **Test chấp nhận cần có:**
  1. Nút có đúng URL dạng `startgroup`.
  2. Bot được thêm bởi MG đã đăng ký → đúng một tin riêng, không có tin nào trong nhóm.
  3. Bot được thêm bởi người chưa đăng ký → bot rời nhóm như cũ.

## Lô A-3: khối số đếm trong bản tin sáng

- **Tệp sửa:** `reminders/feat_remind_digests.py` (hàm `_morning`), `db/remind_digests.py` (hàm `build_morning_brief`).
- **Nội dung khối** (tiêu đề ví dụ "👀 Người đang tìm thuê"), dùng khung 24 giờ, tức "hôm qua":
  1. "Hôm qua N người đang tìm thuê <khu>" (L2, L6, L8).
  2. "M người hợp ít nhất một căn của anh/chị — căn hợp nhiều nhất: <tên căn> (K người)" (L3, L4). Chỉ in khi M > 0.
  3. "P người tìm <loại> <khoảng giá> mà kho anh/chị chưa có" (L5). Chỉ in khi P ≥ 3.
  4. Nút "📝 Chuyển tiếp thêm căn" và "✏️ Bổ sung căn thiếu thông tin". Nút thứ hai chỉ hiện khi MG có căn thiếu quận, số phòng hoặc giá.
- **Luật:**
  - Khối nằm trong bản tin sáng đang có, cửa sổ gửi 08:00–11:00 giờ VN. Mỗi MG tối đa 1 tin mỗi ngày, dùng chung khoá gửi-một-lần của bản tin sáng.
  - **MG kho trống:** hôm nay hàm ghép bản tin trả về rỗng thì không gửi gì. Sửa để khi có khối số đếm thì vẫn gửi, chỉ gồm khối này. Câu dòng 1 thêm "chuyển tiếp 1 bài là sáng mai có số người hợp căn".
  - **Nút tắt:** khối theo cờ thông báo bản tin (`notify_digest` ở /thongbao). Nếu Khanh muốn tách thành cờ riêng thì hỏi điều phối trước khi làm. Khối có thêm một nút "Tắt bản tin sáng" dẫn về đúng cờ đó.
  - Không có số (L1) → bản tin y như hôm nay. MG kho trống thì không nhận gì.
  - Mọi số đếm phải tính trước rồi ghép chữ. Hàm ghép chữ là hàm thuần, test được không cần bot.
- **Test chấp nhận cần có:**
  1. MG có căn và tệp mẫu → đúng N, M, K, P như tính tay trong test, gồm ca một người tìm 2 quận chỉ được đếm 1 lần.
  2. Ô thiếu quận hoặc thiếu số phòng không làm tăng M.
  3. Giá căn bằng đúng ngân sách × 1,2 thì hợp; vượt 1 đồng thì không.
  4. MG kho trống → có tin, chỉ gồm khối số đếm.
  5. Cờ bản tin tắt → không có tin.
  6. Tệp cũ hơn 3 giờ → bản tin giống hệt bản hiện nay, MG kho trống không có tin.
  7. Không có số 0 nào trong chữ. Không có chữ "Facebook" hay "Radar".
  8. Chạy cửa sổ gửi 2 lần trong một ngày → chỉ 1 tin.

## Lô A-4: giữ nhật ký nhập trong đợt thử

- **Tệp sửa:** `db/intake_events.py` (hàm `purge_intake_events`). Hiện tại bot chỉ giữ nhật ký 7 ngày.
- **Luật:** thêm biến môi trường `INTAKE_EVENTS_KEEP_DAYS`, mặc định 7. Bản thử đặt 30 để đo cổng A4 (căn lưu được mà không phải hỏi, hoặc chỉ hỏi 1 lượt). Không đổi gì khác.
- **Test chấp nhận cần có:**
  1. Mặc định xoá bản ghi quá 7 ngày như cũ.
  2. Đặt 30 thì giữ bản ghi 29 ngày.

## Lô A-5: số đo cổng cho đợt thử (chỉ đọc)

- **Tệp mới:** `scripts/ops/demandhook_gates.py`. Script chỉ đọc DB bản thử (mở `?mode=ro`) và in 7 cổng A1–A7 cho từng MG: đã bấm Bắt đầu chưa, giờ có căn thứ 5, tỷ lệ căn vào qua nhóm, tỷ lệ lưu không phải hỏi hoặc chỉ hỏi 1 lượt, số ngày có bài mới, có tắt bản tin không.
- **Không in** tên hay SĐT, chỉ in id nội bộ và số.
- **Test chấp nhận cần có:** trên DB mẫu, script in đúng 7 số tính tay; mở DB bằng chế độ chỉ đọc.

## Thứ tự và cổng

1. Opus viết test chấp nhận cho cả 5 lô và tệp mẫu.
2. Codex code A-1 + A-2 (cùng chỗ trong `bot.py`, làm một người), rồi A-3, A-4, A-5.
3. Mỗi lô chạy test của lô cộng tầng nhanh. A-3 sửa `db/remind_digests.py` là tệp dùng chung, nên trước khi gộp chạy thêm `python -m pytest tests --ignore=tests/acceptance -n 4`.
4. Chụp tin ở khổ 390px (Telegram Web) cho: câu sau đăng ký, bản tin sáng của MG có căn, bản tin sáng của MG kho trống. Khanh duyệt câu chữ trước khi coi là xong.
5. Gộp main, deploy bản thử bằng `.\deploy\vps\deploy-staging.ps1`. Chỉ mời MG sau khi Radar đã xuất tệp thật và Khanh duyệt ảnh.
