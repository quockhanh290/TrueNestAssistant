import asyncio

from core import config
import db
from listings import feat_templates
from listings import templates_core
from webapp import api_templates


KEYS = ["chao", "baogia", "hen", "thuongluong", "sauxem", "chot", "dathue", "imlang"]
EXPECTED = {
    "chao": "Chào Minh! Em là Khanh, môi giới nhà cho thuê ở Đà Nẵng. Minh đang tìm căn như thế nào ạ? Cho em xin số phòng ngủ, khu vực và ngân sách khoảng bao nhiêu để em lọc căn hợp nhé.",
    "baogia": "Dạ căn 2PN ở Sơn Trà giá 12tr/tháng ạ. Minh muốn đi xem lúc nào để em hẹn chủ nhà ạ?",
    "hen": "Dạ em dẫn Minh đi xem căn ở Sơn Trà vào [giờ] ngày [ngày] được không ạ? Nếu giờ này chưa tiện, Minh cho em xin giờ khác nhé.",
    "thuongluong": "Dạ giá chủ nhà đang đưa ra là 12tr/tháng ạ. Em sẽ trao đổi lại với chủ để xin mức tốt hơn cho Minh, có kết quả em báo ngay nhé.",
    "sauxem": "Dạ Minh thấy căn 2PN ở Sơn Trà hôm trước thế nào ạ? Nếu chưa ưng điểm nào, Minh nói em biết để em tìm căn sát hơn nhé.",
    "chot": "Dạ để giữ căn 2PN ở Sơn Trà giá 12tr/tháng, Minh đặt cọc [tiền cọc] và cho em xin ngày dọn vào dự kiến ạ. Hôm ký hợp đồng Minh mang theo CCCD/hộ chiếu giúp em nhé.",
    "dathue": "Dạ căn 2PN ở Sơn Trà vừa có người thuê rồi ạ, em xin lỗi Minh. Em đang có vài căn tương tự, em gửi Minh xem thử nhé?",
    "imlang": "Dạ em chào Minh, Minh còn đang tìm căn không ạ? Nếu nhu cầu có thay đổi (khu vực, ngân sách, ngày dọn vào), Minh nhắn em để em lọc lại căn mới nhé.",
}


def _render_all(broker, client):
    listing = {"parsed": {"bedrooms": 2.0, "district": "Sơn Trà", "price_vnd": 12_000_000}}
    return {
        key: templates_core.render(item["content"], broker, client, listing)
        for key, item in templates_core.BUILTINS.items()
    }


def test_all_eight_named_renders_match_owner_text_exactly():
    assert list(templates_core.BUILTINS) == KEYS
    assert _render_all({"display_name": "Khanh"}, {"name": "Minh"}) == EXPECTED
    assert templates_core.blanks(EXPECTED["chot"]) == ["[tiền cọc]"]


def test_missing_broker_name_never_renders_em_la_em():
    rendered = _render_all({}, {"name": "Minh"})
    assert "Em là môi giới nhà cho thuê ở Đà Nẵng." in rendered["chao"]
    assert all("Em là em" not in text for text in rendered.values())


def test_empty_client_name_capitalizes_only_at_sentence_start():
    rendered = _render_all({"display_name": "Khanh"}, {})
    assert "Chào anh/chị!" in rendered["chao"]
    assert ". Anh/chị đang" in rendered["chao"]
    assert ". Anh/chị muốn" in rendered["baogia"]
    assert "Dạ em dẫn anh/chị" in rendered["hen"]
    assert ", anh/chị cho" in rendered["hen"]
    assert "cho anh/chị," in rendered["thuongluong"]
    assert "Dạ anh/chị thấy" in rendered["sauxem"]
    assert ", anh/chị nói" in rendered["sauxem"]
    assert ", anh/chị đặt cọc" in rendered["chot"]
    assert ". Hôm ký hợp đồng anh/chị mang" in rendered["chot"]
    assert "xin lỗi anh/chị." in rendered["dathue"]
    assert "em gửi anh/chị" in rendered["dathue"]
    assert "chào anh/chị, anh/chị còn" in rendered["imlang"]
    assert "), anh/chị nhắn" in rendered["imlang"]


def test_bot_and_web_return_same_eight_keys_and_texts(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "tplfix.db"))
    db.init_db()
    broker_id = 880011
    db.get_or_create_broker(broker_id, "khanh", "Khanh")

    data, status = api_templates.list_templates_api(broker_id)
    assert status == 200
    assert list(feat_templates.TPL_BUILTINS) == KEYS
    assert [item["key"] for item in data["items"]] == KEYS
    assert [item["content"] for item in data["items"]] == [
        feat_templates.TPL_BUILTINS[key][1] for key in KEYS
    ]


def test_bot_pages_make_all_eight_builtins_reachable(monkeypatch):
    monkeypatch.setattr(feat_templates.db, "list_templates", lambda _uid: [])

    class Capture:
        markup = None

        async def reply_text(self, _text, **kwargs):
            self.markup = kwargs["reply_markup"]

    found = set()
    for page in range(3):
        capture = Capture()
        asyncio.run(feat_templates._tpl_list_send(capture, 1, "-", False, page=page))
        buttons = [button for row in capture.markup.inline_keyboard for button in row]
        assert len(buttons) <= 6
        for button in buttons:
            callback = button.callback_data or ""
            if callback.startswith("tpl:use:"):
                found.add(callback.split(":", 2)[2].split("@", 1)[0])
    assert found == set(KEYS)
