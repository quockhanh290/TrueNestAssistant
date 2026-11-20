"""SEC-R20 (Khanh 20/11, real Telegram Web run): a card (Hoa Xuan 9tr) waits for 'save' and the broker pastes
a 97-char rental post (Ngo Thi Sy 3PN, 12tr). It must be a new post, not a correction of the card; short
corrections still correct the card."""
import pytest
from db import paste_drafts

POST = ("Cho thuê nhà nguyên căn kiệt ô tô Ngô Thì Sỹ, 3PN 3WC\n"
        "Giá 12tr/th\nGần biển Mỹ Khê, sân để xe rộng")


@pytest.fixture(autouse=True)
def _db(tmp_path, monkeypatch):
    import db
    from core import config
    path = str(tmp_path / "p.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()


CTX = {"pending_listing": True, "accept_context": True}


def test_short_rental_post_beside_waiting_card_is_new_post():
    assert len(POST) < 120
    assert paste_drafts.route_intake(POST, 1, dict(CTX))[0] == "new_post"


@pytest.mark.parametrize("text", ["giá 8tr nha", "3PN 3WC", "đường Ngô Thì Sỹ", "sửa lại giá 8tr, 2PN",
                                  "Hoà Xuân 3PN thôi nha"])
def test_short_corrections_stay_corrections(text):
    assert paste_drafts.route_intake(text, 1, dict(CTX))[0] != "new_post"


def test_shape_rule_needs_opening_and_price():
    from db import listing_rules
    assert listing_rules.pending_card_new_post(POST)
    assert not listing_rules.pending_card_new_post("Cho thuê nhà Ngô Thì Sỹ 3PN")  # no price
