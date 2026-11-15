# So do truoc/sau (nhanh renter-fast-15-11) — 15/11/2026

Cung cach do voi REPORT.md (`tools/measure.py`, 4G cham 1,6 Mbps/150 ms, trung vi 3 lan, 127.0.0.1). Truoc = `measure.json`, sau = `measure-after-15-11.json`.

| Man | KB truyen | Thay noi dung 4G | Khong gioi han mang | Mo lan 2 (4G) |
|---|---|---|---|---|
| Trang chinh | 1107 -> 327 | 6244 -> 1779 ms | 840 -> 496 ms | 1130 -> 597 ms |
| De xuat | 1056 -> 277 | 5883 -> 1782 ms | 404 -> 480 ms | 705 -> 504 ms |
| Dat lich | 1117 -> 337 | 5924 -> 1885 ms | 492 -> 388 ms | 850 -> 703 ms |
| Lich su (LCP) | 1010 -> 231 | 5576 -> 1684 ms | 228 -> 256 ms | 484 -> 432 ms |

- Loi API trong luc tai: 0. CLS: 0. Lenh API bat dau o ~750 ms (truoc: sau khi tai het ma, ~5400 ms).
- Chua tach lenh /texts hoan toan: no chay SONG SONG voi lenh du lieu va duoc nho trong phien (khong con noi tiep).
- 4 trang thai (mat mang / loi du lieu / 401): moi man co chu, ke ca Lich su (`states-info-after.json`; truoc: trong).
- May chu trang chu: xem commit HUBPERF (576-581 -> 38-44 ms theo agent do rieng, `prof2.py`).
- Phan nay gom ca gzip (da len main b8b6a11c); khong tach rieng duoc phan dong gop cua gzip vs bo ma khach vi do mot lan sau khi gop.
