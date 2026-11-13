# D2.1c gui 5 can CO khoa AI, may ranh, 12/11/2026

Da do. Ham: db.send_rules.prepare_send(MG 9119079238, ids, None, lang) voi luong dich nen that (Anthropic), xoa listing_translations moi luot. Script C:\tmp\s4re_3\measure.py (ban chay C:\tmp\s4re_5, DB sao tu broker_bot.db goc bang sqlite backup read-only). Khoa khong in/ghi. Khong sua code, khong commit.

May ranh: truoc khi chay 0 tien trinh python/pytest, CPU 12-19%; trong luc do 13-28% (trung binh ~16%).

| cau hinh | luot | p50 | p95 | max | > 1 s |
| 5 can + AI | 11 (tran 84 loi goi AI dung som, 1 luot chua chay) | 0.198 | 0.246 | 0.246 | 0 |
| 1 can + AI | 24 | 0.040 | 0.064 | 0.072 | 0 |

Dat moc < 1 s (p95 va max): DAT trong 35/35 luot tra ve. Luong dich nen xong sau 1.8-13.7 s (khong chan nguoi gui).
Chi phi AI: 88 loi goi, 0.034 USD.
Ban dich hong (score.py): 1/79 khong luu (en, 5 can, 4/5 luu); 7 canh bao log (untranslated x5, line layout mismatch x2) -> luong tu tu choi, khong luu ban hong. 0 sai chu viet, 0 mat SDT.
So voi lan truoc (1/12 luot 1.08 s khi pytest -n 8): lan nay khong luot nao vuot 1 s, max 0.246 s, cung ham/cung script. Khong AI + may tai: p95 0.255 (nhat quan).
Chua do: 12 luot 5 can theo ke hoach chi chay 11 (tran goi AI); Viet-letters con trong ban dich (dia danh) khong lam gi them.
