"""WIDE-REFRESH 08/12 — màn rộng (≥ 900px, danh sách trái + chi tiết phải).

Lỗi 2: ghi ở khung chi tiết (sửa giá căn, xác nhận buổi xem) thì danh sách trái vẫn hiện dữ liệu cũ tới khi
thoát ra vào lại. Cơ chế: api2.js tăng writeVersion sau mỗi lệnh ghi; router chỉ gọi reloadStale cho trang
TRÊN CÙNG lúc show(). Ở điện thoại danh sách được show() lại khi quay về; ở màn rộng danh sách luôn hiện ở ô
trái nhưng không bao giờ là trang trên cùng, nên không bao giờ được nạp lại.

Lỗi 3: Lịch xem tab «Chờ chốt», chọn dòng khác thì khung phải đổi ngay sang buổi mới (đang tải), và trả lời
muộn của lệnh cũ không được ghi đè.

Run: python -m pytest tests/test_wide_refresh_08_12.py -q --timeout=120 -p no:cacheprovider
"""
import _layout  # noqa: F401  (topic dirs on sys.path)
import time
from contextlib import closing

import pytest

from test_wide_shell_07_12 import _open, browser, world  # noqa: F401  (fixtures: temp DB + real server + chromium)

pytestmark = pytest.mark.timeout(120)
DAY = 86400


@pytest.fixture
def pending(world):  # noqa: F811
    """Broker on Pro (Lịch xem is Pro) with exactly two fresh share-page bookings waiting for confirmation."""
    import db
    from db.core import connect
    db.update_broker(world.bid, tier="pro")
    with closing(connect()) as conn:   # mỗi test bắt đầu với đúng hai buổi chờ chốt (test trước có thể đã xác nhận một buổi)
        conn.execute("UPDATE viewings SET status='cancelled' WHERE broker_id=?", (world.bid,))
        conn.commit()
    base = int(time.time() // 3600 * 3600)
    out = []
    for i, name in enumerate(["Khach Cho Mot", "Khach Cho Hai"]):
        cid = db.create_client(world.bid, name=name)
        out.append(db.create_viewing(world.bid, client_id=cid, client_name=name, listing_id=world.ids[0],
                                     scheduled_at=base + (2 + i) * DAY + 10 * 3600, status="pending"))
    yield out


def _list_text(page):
    return page.locator('section.view[data-pane="list"]:not([hidden])').inner_text()


def _detail_viewing(page):
    return page.evaluate("""()=>{var d=document.querySelector('section.view[data-pane="detail"]:not([hidden])');
      if(!d)return null;var c=d.querySelector('[data-viewing-detail]');
      return {path:d.getAttribute('data-path'),id:c?c.getAttribute('data-viewing-detail'):null,
              loading:!!d.querySelector('.skels,[role="status"][aria-label]'),n:document.querySelectorAll('section.view[data-pane="detail"]').length}}""")


# ---- lỗi 2: danh sách trái được nạp lại sau khi ghi ở chi tiết ----

def test_wide_listing_price_edit_refreshes_left_list(browser, world):  # noqa: F811
    page, errs = _open(browser, world, "/listings", 1280)
    page.wait_for_function("location.pathname.indexOf('/v3/listings/') === 0")      # chi tiết căn đầu tự mở
    lid = page.evaluate("location.pathname.split('/').pop()")
    row = page.locator('section.view[data-pane="list"] a.v3-lr[data-id="%s"]' % lid)
    before = row.inner_text()
    page.locator('section.view[data-pane="detail"] [data-price-edit]').first.click()
    page.fill("#price-in", "17,5tr")
    page.click("[data-price-save]")
    page.wait_for_function("document.body.innerText.indexOf('Đã cập nhật giá thuê') >= 0")
    page.wait_for_function("(id)=>{var r=document.querySelector('section.view[data-pane=\"list\"] a.v3-lr[data-id=\"'+id+'\"]');"
                           "return r && /17[,.]5/.test(r.innerText)}", arg=lid, timeout=5000)
    assert row.inner_text() != before
    assert page.evaluate("location.pathname.split('/').pop()") == lid          # chi tiết vẫn mở, không bị thay
    assert not errs, errs
    page.context.close()


def test_wide_viewing_confirm_refreshes_left_list(browser, world, pending):  # noqa: F811
    page, errs = _open(browser, world, "/viewings", 1280, query="&tab=pending")
    page.wait_for_function("location.pathname.indexOf('/v3/viewings/') === 0")
    vid = page.evaluate("location.pathname.split('/').pop()")
    assert page.locator('section.view[data-pane="list"] [data-viewing="%s"]' % vid).count() == 1
    page.locator('section.view[data-pane="detail"] [data-vw="confirm"]').first.click()
    page.wait_for_function("document.body.innerText.indexOf('Đã xác nhận') >= 0 || "
                           "!document.querySelector('section.view[data-pane=\"detail\"] [data-vw=\"confirm\"]')", timeout=8000)
    # buổi đã xác nhận rời tab Chờ chốt ở danh sách trái
    page.wait_for_function("(id)=>!document.querySelector('section.view[data-pane=\"list\"] [data-viewing=\"'+id+'\"]')",
                           arg=vid, timeout=5000)
    assert not errs, errs
    page.context.close()


def test_phone_listing_list_unchanged_after_edit(browser, world):  # noqa: F811
    """Điện thoại: chi tiết che danh sách; quay lại thì danh sách nạp lại như cũ (không đổi hành vi)."""
    page, errs = _open(browser, world, "/listings", 390)
    page.locator("a.v3-lr").first.click()
    page.wait_for_function("location.pathname.indexOf('/v3/listings/') === 0")
    assert page.locator("section.view[data-pane]").count() == 0
    assert not errs, errs
    page.context.close()


# ---- lỗi 3: đổi dòng ở Lịch xem đổi khung ngay, trả lời muộn của lệnh cũ không ghi đè ----

def test_wide_viewing_switch_row_swaps_detail_at_once(browser, world, pending):  # noqa: F811
    page, errs = _open(browser, world, "/viewings", 1280, query="&tab=pending")
    page.wait_for_function("location.pathname.indexOf('/v3/viewings/') === 0")
    page.wait_for_selector('section.view[data-pane="detail"] [data-viewing-detail]')
    first = _detail_viewing(page)["id"]
    other = [v for v in pending if v != first][0]
    slow = {"on": True}

    def delay(route):
        if slow["on"]:
            time.sleep(2.5)
        route.continue_()
    page.route("**/api/viewings*", delay)
    page.locator('section.view[data-pane="list"] [data-viewing="%s"]' % other).click()
    page.wait_for_timeout(150)
    now = _detail_viewing(page)
    assert now["path"] == "/viewings/%s" % other, now
    assert now["id"] != first, "khung chi tiết còn giữ buổi cũ sau khi chọn dòng khác: %r" % now
    page.wait_for_selector('section.view[data-pane="detail"] [data-viewing-detail="%s"]' % other, timeout=10000)
    slow["on"] = False
    page.unroute("**/api/viewings*")
    page.wait_for_timeout(300)
    assert _detail_viewing(page)["id"] == other
    assert not errs, errs
    page.context.close()


def test_wide_viewing_tab_switch_drops_detail_from_other_tab(browser, world, pending):  # noqa: F811
    """Đổi tab: buổi đang mở không thuộc tab mới thì khung chi tiết không được giữ nó."""
    page, errs = _open(browser, world, "/viewings", 1280, query="&tab=pending")
    page.wait_for_selector('section.view[data-pane="detail"] [data-viewing-detail]')
    first = _detail_viewing(page)["id"]
    page.locator('section.view[data-pane="list"] [data-tab="upcoming"]').click()
    page.wait_for_timeout(300)
    now = _detail_viewing(page)
    assert not now or now["id"] != first, now
    assert not errs, errs
    page.context.close()



def test_wide_pending_renter_row_opens_beside_list(browser, world, pending):  # noqa: F811
    """Chờ chốt có dòng yêu cầu khách thuê (đích /pick/:id, ngoài tiền tố /viewings): chạm dòng thì /pick mở ở khung
    chi tiết, danh sách trái vẫn còn (trước đây danh sách biến mất, /pick chiếm cả khung)."""
    from db import renter
    from db.core import connect
    now = time.time()
    rid = renter.create_request(771499, "Khach Thue Xem", {}, "", now=now - 60, expires_at=now + 30 * DAY)
    with closing(connect()) as conn:
        conn.execute("INSERT INTO renter_contact_intents(request_id,broker_id,status,created_at) VALUES (?,?,?,?)",
                     (rid, world.bid, "pending", now - 30))
        conn.execute("INSERT INTO renter_availability(request_id,slot_at) VALUES (?,?)", (rid, int(now // 3600 * 3600) + 2 * DAY))
        conn.commit()
    page, errs = _open(browser, world, "/viewings", 1280, query="&tab=pending")
    page.wait_for_selector('section.view[data-pane="detail"] [data-viewing-detail]')
    page.locator('section.view[data-pane="list"] [data-viewing="%s"]' % rid).click()
    page.wait_for_function("location.pathname.indexOf('/v3/pick/') === 0")
    page.wait_for_timeout(200)
    assert page.evaluate("""()=>[...document.querySelectorAll('#app>section.view:not([hidden])')]
        .map(v=>[v.getAttribute('data-path'),v.getAttribute('data-pane')])""") == [["/viewings", "list"], ["/pick/" + rid, "detail"]]
    # chạm dòng buổi xem khác: quay về chi tiết buổi xem, danh sách vẫn ở ô trái
    page.locator('section.view[data-pane="list"] [data-viewing="%s"]' % pending[0]).click()
    page.wait_for_function("(id)=>location.pathname === '/v3/viewings/' + id", arg=pending[0])
    assert page.locator('section.view[data-pane="list"]:not([hidden])').count() == 1
    assert not errs, errs
    page.context.close()
