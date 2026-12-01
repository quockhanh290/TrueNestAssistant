# STREETGATE dot 2 (Khanh: giu co TAT, do them) - 100 tin RID GHI RO quan trong chu

Nguon: D:/TrueNest/radar-backup-2026-11-28/sweep.db (ban chep, mo chi-doc), bang stories, is_demand=0, rowid%23=0, 150-1500 ky tu;
loai 300 tin cu va tin trung chu; chi lay tin co DUNG MOT quan viet kem tien to (quan/Q./district/dist/huyen), khong nhac quan nao khac.
Nhan = quan viet trong chu (khong dung parsed.district, khong dung bo dien ngau nhien). Che moi cho nhac ten quan do roi chay parser co TAT/BAT
(`measure2.py`, `out2.txt`, `result2.json`). 495 ung vien, lay 100 theo sha1(post_id); sau che con 78/100 tin tim ra duong.
Phan bo nhan lech: Ngu Hanh Son 40, Son Tra 31, Hai Chau 20, Cam Le 4, Lien Chieu 3, Thanh Khe 2.

SUA SAU KHI THAY LOI (ghi thang): lan do dau cua dot 2 ra sai 3->4: tin 1499517709906158 "Doan Khue" (duong nam ca Hai Chau lan Ngu Hanh Son,
bang hoc 80/81 Ngu Hanh Son, bang doan duong status "dominant") bi doan Ngu Hanh Son, dap an Hai Chau. Da siet luat: duong co hon mot quan
(status ambiguous HOAC dominant) khong bao gio doan; co test + dot bien. Siet nay lam SAU khi thay tap do, nen so dot 2 la "da chinh theo chinh no".
So dot 1 chay lai sau khi siet: khong doi (158: 75/12/71 -> 93/17/48).

| tap | truoc dung/sai/thieu | sau dung/sai/thieu |
|---|---|---|
| dot 2: 100 tin quan ghi trong chu | 41 / 3 / 56 | 65 / 3 / 32 |
| dot 1 nhan that (100) | 71 / 0 / 29 | 88 / 1 / 11 |
| GOP ~200 | 112 / 3 / 85 | 153 / 4 / 43 |

Sai san khi CO TAT (3 tin dot 2; khong do co moi): Ngo Quyen nhan Son Tra ra Hai Chau (nhac phuong); Nguyen Thien Ke nhan Son Tra ra Ngu Hanh Son
(ward Ngu Hanh Son); Hoa Xuan nhan Ngu Hanh Son ra Cam Le. Bat co khong them tin sai nao o dot 2. Sai moi duy nhat cua ~200 tin = #40.

## #40 Vu Dinh Lien - hai phia
- Chu: "1-BEDROOM APARTMENT - VU DINH LIEN STREET ... Location: Vu Dinh Lien Street", khong ghi quan.
- Nhan luu (parsed.district, nguon sinh khong ro, khong phai bo dien ngau nhien): Lien Chieu.
- Bang hoc: Cam Le 14/14 tin (ratio 1.0). OSM street_segments: 33 diem, mot quan Cam Le, phuong Hoa Xuan. Parser BAT ra Cam Le.
- Hai nguon doc lap cung ve Cam Le, chi nhan luu lech; chua co nguoi xem -> Khanh xem.

## 4 tin sai khac cua dot 1 (nhan ngau nhien, khong phai chan ly): #201 Nguyen Duc An, #235 Pho Duc Chinh, #256 Pham Van, #266 Dinh Dat,
deu ra Son Tra (bang hoc 5/5..10/10 + OSM 12-77 diem). Chi tiet o KET-QUA.md.

## De xuat nguong
Sai <= 1 tren ~200: DAT (4 tong, nhung truoc khi bat da co 3; them do co = 1, la #40). THIEU 85 -> 43. Van de xuat KHONG tu bat; cho Khanh xem #40.
