# QUYET DINH 29/11/2026 (Khanh, popup): BAT

Khanh duyet bat viec rule parser tra bang duong da hoc khi tin khong ghi quan. De khoi sua env tren VPS, mac dinh trong code la BAT:
`geo/locations.learned_streets_enabled()` doc `RULE_LEARNED_STREETS`, mac dinh "1" (bat); dat `RULE_LEARNED_STREETS=0` de tat.
Co so duyet: ~200 tin nhan that, bat co lam SAI them 1 (#40 Vu Dinh Lien, hai nguon doc lap ve Cam Le) va THIEU 85 -> 43
(KET-QUA.md, KET-QUA-dot2.md). Luat da siet: duong tren nhieu quan (ambiguous/dominant) khong bao gio doan.
measure.py / measure2.py nay dung "0" la TAT, "1" la BAT; so do khong doi (158: 75/12/71 -> 93/17/48; dot 2: 41/3/56 -> 65/3/32).
Tin sai #40 van de Khanh xem, chua co nguoi xac nhan chan ly.
