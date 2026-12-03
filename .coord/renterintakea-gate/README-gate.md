# Cong do RENTERINTAKEA (03/12/2026)
Chay: `python gate.py <repo> new|old` (ghi out_<tag>.jsonl), cham: `python score.py [errs]`.
Duong do: `ai.demand_ai.read_demand_ex(text, now)` = AI that + `fill_missing_from_rules` (duong bot dung). `ai_raw` = JSON tho cua model (AI thuan).
Khoa: ANTHROPIC_API_KEY lay tu env, khong co thi doc `anthropic_key.txt` goc main (nhu start-all.ps1); khong in ra. ai_budget/ai_health bi vo hieu (khong ghi DB).
Gia: ai/ai_budget.py PRICES haiku-5-5 = 0,10 / 0,50 USD moi trieu token vao/ra.
Anh xa ten truong (expect -> dau ra bot): max_price_vnd->max_price; min_price_vnd->min_price; bedrooms[list]->bedroom_options (hoac [bedrooms]);
districts->areas[].district / district; move_in->move_in (expect YYYY-MM so theo tien to); lease_months, furnishing, property_type giu ten;
pets true/false->'allowed'/'none'; softreq_keys cham tung ma. Khong co o 'ambiguous' (bo "(ghi chu)" sau ten) thi moi tinh duong tinh gia.
Bedrooms cham bang nhau tap (expect [1,2] ma bot chi tra [1] = sai).

## Chay lai 03/12 (tuan tu 6 cau loi mang; 2 cau moi phai thu 3 lan)
out_*_orig.jsonl = ban truoc khi thay 6 cau. Cham lai bang score.py; phan loai FP bang fp.py/fp2.py.

## de xuat bo sung nhan, chua ap dung (khong sua holdout.jsonl)
- property_type=apartment: h02-vi, h03-vi, h22-en, h28-en, h30-en, h32-ru, h34-ru (cau noi ro "can ho/apartment/kvartira").
- bedrooms: h09-vi [0,1], h18-vi [0,1], h23-en [0], h24-en [0], h27-en [0], h29-en [0], h33-ru [0], h39-zh [0], h46-ko [0], h49-ko [0] (cau ghi studio/khai/원룸 ro rang).
- districts: h29-en ["Hoi An"] (cau ghi Hoi An).
- Khong de xuat: districts suy tu phuong/khu (My An, An Thuong, Hoa Xuan, Nam Viet A, My Khe...) - chinh sach nhan hien tai la khong suy quan; neu chap nhan suy dung (15/21 ca) thi can quyet dinh rieng.
- h42-zh, h43-zh property_type apartment (chi "一居室"): khong de xuat, AI tu them.

## Tinh lai voi nhan mu 03/12
Nhan mu: `blind_labels.jsonl` (31 cau; gan truoc khi mo README-gate/out_*). Tron vao `holdout_scored.jsonl` = holdout + nhan mu (chi bedrooms, property_type; y nhap nhang cua nhan mu them vao `ambiguous` cua cau do nen khong tinh FP), BO districts khoi expect va khoi cham (quan khong tinh vao cong A, Khanh quyet).
Cham: `HOLDOUT=holdout_scored.jsonl NODIST=1 python score.py` (score.py chi them 2 bien moi truong, luat cham khong doi).
Nhan mu: bedrooms 7 cau (h18 [0,1], h27 [0], h29 [0], h31 [0,1], h33 [0], h39 [0], h46 [0]), property_type 16 cau (apartment 11, room 2, studio 2, villa 1), 9 cau co y nhap nhang.
So voi de xuat: khop 13 (property_type 7, bedrooms 6), lech gia tri 0; chi nhan mu co 10 (property_type 9: h08,h10,h14,h27,h29,h33,h35,h44,h45; bedrooms 1: h31); chi de xuat co 4 (bedrooms h09,h23,h24,h49 - nhan mu danh nhap nhang).
Duong dau ra final (dung bot) - FP cu -> moi: bedrooms new 10 -> 0, old 10 -> 0; property_type new 9 -> 2, old 5 -> 0 (old chua dien truong, AI cu khong tra); districts bo.
FP moi con lai: property_type h42-zh, h43-zh (AI them apartment tu "一居室", chi noi so phong). Cac truong khac khong doi (min_price 1, move_in 3, lease 1, furnishing 2, softreq 1 cau).
Nguong FP <= 5 moi truong: bedrooms DAT (0), property_type DAT (2). Luu y: bedrooms 0 la nho nhan mu + ambiguous phu 10 cau FP cu; dung = 29/31 (h11, h20 AI tra du phong).
