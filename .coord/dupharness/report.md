# DUPHARNESS — FP và bộ lọc ứng viên

- Nguồn A sha256 `dea6dbcf7f05ca3b735e84e58e6bd8747ebbaf4d10faf523b770609dbc96c869` (213 dòng); commit `bb34c9d9744a8d9795802dd00ac0188b6e6568a4`; Python 3.11.4; DB nguồn chỉ đọc.
- Lệnh kiểm: `python .coord/dupharness/harness.py` và `python .coord/dupharness/harness.py --fp`; mã thoát 0 khi SC1–SC4 PASS.
- Tự kiểm: SC1=PASS; SC2=PASS; SC3=PASS; SC4=PASS
- Cảnh báo: 6 cặp FP này đã được dùng để đặt bộ lọc nên kết quả trên chúng là lạc quan — cần bộ giữ riêng.

## Bốn tín hiệu (đặt sau T, không sửa production)

- T+A: lệch diện tích >30% theo Rule B; T+2IMG: ảnh chỉ đủ mạnh khi ≥2 ảnh độc lập; T+COMMON3: ảnh có ở ≥3 tin cùng môi giới là ảnh dùng chung; T+UNIT: mã đầu tin/mã căn/tầng tường minh khác nhau là hai căn.
## Kết quả A và B (TP/FP/FN/TN)

| Luật | Bộ A; đúng; bắt; nhóm sai; cổng | Bộ B; đúng; bắt; nhóm sai | Giữ G2 / G3 ở B |
|---|---|---|---|
| T | 50/6/65/39; đúng 89.3%; bắt 43.5%; nhóm 7; KHÔNG | 13/6/0/58; đúng 68.4%; bắt 100.0%; nhóm 6 | 13/13 / 22/22 |
| T+A | 50/6/65/39; đúng 89.3%; bắt 43.5%; nhóm 7; KHÔNG | 13/4/0/60; đúng 76.5%; bắt 100.0%; nhóm 5 | 13/13 / 20/22 |
| T+2IMG | 39/2/76/43; đúng 95.1%; bắt 33.9%; nhóm 4; KHÔNG | 12/5/1/59; đúng 70.6%; bắt 92.3%; nhóm 5 | 12/13 / 22/22 |
| T+COMMON3 | 39/4/76/41; đúng 90.7%; bắt 33.9%; nhóm 5; KHÔNG | 10/3/3/61; đúng 76.9%; bắt 76.9%; nhóm 3 | 10/13 / 14/22 |
| T+UNIT | 50/5/65/40; đúng 90.9%; bắt 43.5%; nhóm 7; KHÔNG | 13/6/0/58; đúng 68.4%; bắt 100.0%; nhóm 6 | 13/13 / 22/22 |
## Sáu FP của T

- `134708698–134583451`: T=text vì text chuẩn hoá giống hệt; PN 1.0/1.0, giá 13500000.0/13500000.0, DT 35.0/35.0; không bóc được mã mâu thuẫn.
- `135119560–134912203`: T=photo vì 1 ảnh chung (d=0), ảnh xuất hiện tối đa 3 tin; PN 3.0/3.0, giá 16000000.0/16000000.0, DT 60.0/60.0; mã {'leading': ['074'], 'unit': [], 'floor': []}≠{'leading': ['265'], 'unit': [], 'floor': []}.
- `134755481–134947043`: T=photo vì 1 ảnh chung (d=0), ảnh xuất hiện tối đa 3 tin; PN 1.0/1.0, giá 8000000.0/8000000.0, DT 40.0/40.0; không bóc được mã mâu thuẫn.
- `134123233–134200403`: T=photo vì 1 ảnh chung (d=0), ảnh xuất hiện tối đa 2 tin; PN 1.0/1.0, giá 23000000.0/23000000.0, DT 60.0/55.0; không bóc được mã mâu thuẫn.
- `134720203–134506572`: T=photo vì 1 ảnh chung (d=0), ảnh xuất hiện tối đa 2 tin; PN 2.0/2.0, giá 12000000.0/12000000.0, DT 94.0/94.0; không bóc được mã mâu thuẫn.
- `134943831–134512359`: T=photo vì 2 ảnh chung (d=0,0), ảnh xuất hiện tối đa 2 tin; PN 2.0/2.0, giá 18000000.0/17500000.0, DT 80.0/80.0; không bóc được mã mâu thuẫn.
## Bảy nhóm nối sai

- Nhóm 1: chuỗi 134123233→134200403; cặp `different`: 134123233≠134200403.
- Nhóm 2: chuỗi 134658459→134473126→134529618; cặp `different`: 134658459≠134529618.
- Nhóm 3: chuỗi 134720203→134506572; cặp `different`: 134720203≠134506572.
- Nhóm 4: chuỗi 134943831→134512359; cặp `different`: 134943831≠134512359.
- Nhóm 5: chuỗi 134708698→134583451; cặp `different`: 134708698≠134583451.
- Nhóm 6: chuỗi 135119560→134912203; cặp `different`: 135119560≠134912203.
- Nhóm 7: chuỗi 134755481→134947043; cặp `different`: 134755481≠134947043.
- Mức chắc chắn: 25 cặp = TP 24, FP 1; FP duy nhất `134943831–134512359` (2 ảnh chung).
- Đạt cổng ≥97% và 0 nhóm nối sai: không có bộ lọc nào
