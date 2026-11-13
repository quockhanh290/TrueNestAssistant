# UIPOLISH6 round 1: old tests, checked with Grep on main dcc232c

## Phai doi
Khong tim thay test cu nao khang dinh dau "?" trong tin gui khach (Grep `, ?`, `: ?`, `"?"` trong tests/): khong co. Neu co test mau chao dung `?` thi R26 se do.

## Phai giu nguyen (de tuong la phai doi)
- tests/acceptance/b7aud1/test_b7aud1.py:263 `utils.fmt_price(bad) == "?"` va dong 246-253 (`_fmt_price_lang` voi gia hop le, hau to "/thang"): PHAI van xanh. Chi doi nhanh "khong co gia" cua _fmt_price_lang hoac cho goi no trong send_message.
- tests/test_amenchips.py:40-47 va tests/test_detailfix.py:107-119: ve goi y "pool" khi chua chon gi roi bam; phai van xanh (goi y chua chon van hien).
- tests/acceptance/dataloss/test_dl_e5_photo_delete.py:11 va tests/test_listing_create_parity.py:305: cau "it nhat 1 anh" cua BOT / luong khac; chu cua man web khong doi, chi mau.
- tests/test_listing_edit_fields.py:86: management_fee an voi nha o; khong doi.

## R26: chay mot lan cac tep nhac tep da sua
forms.js / pages-forms.js: tests/acceptance/{clientbr_web,clientgender,dataloss,err1_clean,furn_ui,groupc,groupd,groupe,pronoun_web,smallfix,uifix,uistates,wardform}/ (cac tep test_*), tests/test_amenchips.py, test_btn6_clean_parity.py, test_detailfix.py, test_err1_clean_sites.py (Grep "forms.js|pages-forms" cho danh sach day du).
send_message.py: tests/acceptance/{b7aud1,cb2a,cb2b,clientgender,err1_clean,furn_send,labels_kzr,multi,pet_q7,pronoun,reqspecs_clean,reqspecs_clean2,send_share_link,uipolish5,x6close,xbcommit}/, tests/test_backend_hardening.py, test_bot_callback_limits.py, test_deal_edit_*.py, test_flows.py, test_high_fixes.py, test_hints_pronoun.py, test_html_escape.py (Grep "send_message|_listing_brief|fill_template|preview_send|build_client_message").


## Sua 31/10 (chu du an chan gia)
Khong doi send_message.py nua. R26 thay bang: moi test nhac is_sendable, send_refusal, dropped_listing_ids, preview_send, /api/share, feat_sendclient (Grep tests/). Chay toan bo tests/acceptance/{multi,b7aud1,xbcommit,send_share_link,uipolish5}/ va test_flows.py.
