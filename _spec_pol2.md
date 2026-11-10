# POL2 (10/11/2026) - 3 viec don /s/ sau SFIX
1. .lrow__l1: toi da 2 dong (line-clamp 2, dau ... o dong 2), khong cat canh nhan.
2. .pstrip: bo le ngoai 8px (margin 0) de so gia thang mep trai voi ten can (14px).
3. Diem noi bat: chu moi gioi tu go (listings.highlights), khong phai tap nhan co dinh. Da co duong dich:
   translate.listing_for_public_render dung ban dich luu (listing_translations.highlights_json) khi con moi.
   Khong co ban luu -> van tieng Viet. DUNG muc nay; de xuat: cho /s/ nhan ban dich luc gui (SLANG D2 da lam) va
   chip hien nhan trung tinh khi chua dich; khong tu goi AI.
Test: tests/acceptance/pol2/test_pol2.py
