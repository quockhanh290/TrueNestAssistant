"""SECFIX15c tui nguoi moi (Khanh duyet 15/11 "Dem theo code roi lam").

Lo hong: ai nhan bot moi gioi cung co 100 luot AI/ngay -> khoang 25 tai khoan la la tieu het 5 USD tong,
moi gioi that mat AI ca ngay. Quyet dinh:
  - moi gioi CHUA co can da luu (moi can deu la nhap) la "nguoi moi": tran rieng moi nguoi
    AI_NEW_BROKER_DAILY_CAP (mac dinh 30 = ~3 lan so luot AI dem theo code truoc khi luu can dau tien),
    va ca nhom dung chung tui AI_NEW_BROKER_DAILY_USD (mac dinh 1 USD/ngay) trong 5 USD tong;
  - nguoi moi cham tran nhan cau broker_cap 1 lan/ngay (AICAP, Khanh duyet 03/12; truoc do im lang);
  - moi gioi da co can da luu: tran 100 nhu cu, khong bi tui nguoi moi anh huong; tai khoan mien tru giu nguyen.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sec3"))

from sec3_harness import BROKER, HAIKU, KEVIN, OTHER, bud, sbud, sec, world  # noqa: E402,F401

NEW_CAP = 30


def _settle_usd(b, uid, usd):
    ticket = b.mod.reserve("listing_ai", actor=(uid, "broker"))
    assert ticket is not None
    b.mod.settle(ticket, HAIKU, int(round(usd * 1e7)), 0)


def test_broker_without_a_saved_listing_gets_the_new_cap_notice_once_a_day(bud):
    # AICAP (Khanh 03/12): nguoi moi nhan cau broker_cap 1 lan/ngay (thay quyet dinh im lang SECFIX15c)
    bud.fill(OTHER, "broker", NEW_CAP)
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is None, "nguoi moi vuot tran rieng"
    assert len(bud.to(OTHER)) == 1 and bud.to(OTHER)[0][:2] == ("broker", OTHER)
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is None
    assert len(bud.to(OTHER)) == 1, "lan 2 cung ngay khong nhan nua"


def test_drafts_only_still_count_as_new(bud):
    bud.w.listing(broker=OTHER, status="draft")
    bud.fill(OTHER, "broker", NEW_CAP)
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is None


def test_listing_still_missing_fields_still_counts_as_new(bud):
    # Khanh 15/11: chi can DU THONG TIN moi ra khoi tui nguoi moi; bai thieu truong (pending_info) chua tinh,
    # neu khong ke pha chi can gui mot bai trong giong tin cho thue la len 100 luot.
    bud.w.listing(broker=OTHER, status="pending_info")
    bud.fill(OTHER, "broker", NEW_CAP)
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is None


def test_broker_with_a_saved_listing_keeps_100(bud):
    bud.w.listing(broker=OTHER)                       # status submitted
    bud.fill(OTHER, "broker", 100)
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is None
    assert bud.to(OTHER) != [], "moi gioi cu van duoc bao het luot nhu truoc"


def test_new_brokers_share_one_small_pool(bud):
    a, b = 7801, 7802
    for uid in (a, b):
        bud.w.db.get_or_create_broker(uid, username=f"n{uid}", display_name="N", path=bud.w.path)
    _settle_usd(bud, a, 1.0)
    assert bud.mod.reserve("listing_ai", actor=(b, "broker")) is None, "tui nguoi moi 1 USD da can"
    assert len(bud.to(b)) == 1, "AICAP: nhan broker_cap 1 lan"
    assert bud.mod.reserve("listing_ai", actor=(b, "broker")) is None
    assert len(bud.to(b)) == 1, "lan 2 cung ngay khong nhan nua"
    bud.w.listing(broker=OTHER)
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is not None, \
        "moi gioi da co can bi chan vi nguoi moi tieu het tui"


def test_established_spend_does_not_close_the_new_pool(bud):
    bud.w.listing(broker=OTHER)
    _settle_usd(bud, OTHER, 1.5)
    assert bud.mod.reserve("listing_ai", actor=(7803, "broker")) is not None


def test_exempt_account_is_not_a_new_broker(sbud):
    _settle_usd(sbud, 7804, 1.0)                      # tui nguoi moi da can hom nay
    sbud.fill(KEVIN, "broker", NEW_CAP + 5)


def test_new_cap_is_a_setting(bud, monkeypatch):
    orig = bud.mod._setting
    monkeypatch.setattr(bud.mod, "_setting",
                        lambda k, d, **kw: 3 if k == "AI_NEW_BROKER_DAILY_CAP" else orig(k, d, **kw))
    bud.fill(OTHER, "broker", 3)
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is None
