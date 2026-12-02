"""BTNLABEL (Khanh 02/12/2026): nút dưới danh sách /clients và kết quả tìm căn ghi tên khách / tên căn,
không còn «1. Chi tiết» … «4. Chi tiết» bắt môi giới dò số ở tin phía trên."""
import asyncio

import db
from broker_clients import feat_clients
from listings import feat_listings


class _Msg:
    def __init__(self):
        self.sent = []

    async def reply_text(self, text, **kw):
        self.sent.append((text, kw.get("reply_markup")))


def _client_buttons(uid):
    m = _Msg()
    asyncio.run(feat_clients._send_client_list(m, uid, 0, "a", "a", False))
    text, markup = m.sent[-1]
    return text, [b for row in markup.inline_keyboard for b in row if (b.callback_data or "").startswith("client:")]


def test_client_list_buttons_name_each_client_in_list_order():
    db.init_db()
    uid = 98120
    names = ["Liu Wei", "Emma Wilson", "Lukas Schneider"]
    for n in names:
        db.create_client(uid, name=n, status="new")
    text, btns = _client_buttons(uid)
    assert len(btns) == 3, [b.text for b in btns]
    assert not any(b.text.endswith("Chi tiết") for b in btns), [b.text for b in btns]
    for b in btns:
        num, rest = b.text.split(". ", 1)
        # số trên nút vẫn khớp số dòng trong tin, và dòng mang số đó là đúng khách ghi trên nút
        name = next(n for n in names if rest.startswith(n))
        assert f"{num}. 👤 {name}" in text, (b.text, text)
        assert len(b.text) <= feat_clients.CLIENT_BTN_MAX


def test_client_button_long_label_is_cut_with_ellipsis_and_empty_name_has_fallback():
    long = {"name": "Nguyễn Thị Phương Thảo Anh Chị Em Nhà Bên", "bedrooms": 3}
    lab = feat_clients._client_btn_label(12, long)
    assert lab.startswith("12. Nguyễn Thị") and lab.endswith("…") and len(lab) <= feat_clients.CLIENT_BTN_MAX
    villa = feat_clients._client_btn_label(4, {"name": "Lukas Schneider", "bedrooms": 4, "district": "Ngũ Hành Sơn",
                                               "min_price": 35_000_000, "max_price": 60_000_000})
    lukas = {"name": "Lukas Schneider", "bedrooms": 4, "district": "Ngũ Hành Sơn",
             "min_price": 35_000_000, "max_price": 60_000_000}
    full = f"4. Lukas Schneider · {feat_clients._client_req_summary(lukas)}"
    head = villa.rstrip("…")
    assert len(villa) <= feat_clients.CLIENT_BTN_MAX and full.startswith(head), (villa, full)
    assert len(head) == len(full) or full[len(head)] in " ·", (villa, full)  # không cắt giữa một từ
    blank =feat_clients._client_btn_label(1, {"name": "  "})
    assert blank.startswith("1. ") and blank[3:].strip() and "None" not in blank


def test_query_result_button_names_the_listing():
    l = {"id": "x", "parsed": {"bedrooms": 2, "district": "Sơn Trà", "property_type": "căn hộ"}}
    lab = feat_listings._query_btn_label(3, l)
    assert lab.startswith("3. ") and "Chi tiết" not in lab and len(lab) <= feat_listings.QUERY_BTN_MAX
    assert lab[3:].rstrip("…") and lab[3:] != "Căn", lab
    assert feat_listings._query_btn_label(1, {"id": "y", "parsed": {}}).startswith("1. ")
