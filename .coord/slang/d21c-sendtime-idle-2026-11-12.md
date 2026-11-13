# D2.1c thoi gian tra ve khi gui can (main 53be193), 12/11/2026

Ham do: db.send_rules.prepare_send(BROKER, ids, None, lang=...), 30 luot moi cau hinh, 4 ngon ngu xoay vong (en ko ru zh), xoa listing_translations moi luot. 0 loi goi AI (khong nap khoa Anthropic), BOT_DB_PATH/TEMP/TMP = C:\tmp\s4re_4 (ban sao DB, da xoa sau do).

Muc tai: KHONG ranh. pytest -n 4 van chay suot luc cho (2 tien trinh pytest, 8 python.exe), CPU truoc do 26-38% (mau luc do: 38.2 30.5 26 35.6 38), sau do 28-29%. Da cho 2 lan (~5 + ~8 phut), pytest chua dung, nen do luon.

| cau hinh | min | trung vi | p95 | max | luot > 1 s | ok |
| 5 can | 0.159 | 0.195 | 0.255 | 0.304 | 0/30 | 30/30 |
| 1 can | 0.032 | 0.039 | 0.045 | 0.048 | 0/30 | 30/30 |

Luu y: khong co khoa nen luong dich nen khong tra loi; do chi phan dong bo cua lenh gui (ket qua cu 0.41-1.08 s co the gom them tranh chap voi luong dich/pytest -n 8). Chua do duoc tren may ranh that.
