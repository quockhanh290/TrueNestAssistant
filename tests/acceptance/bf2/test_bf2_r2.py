"""BF2 round 2 acceptance (coordinator, 2/11). Codex must not edit this file (R21).

Found after round 1: Task 2's branch in route_intake ("when field_name is available_from, or a listing is
waiting, and the shared function reads a date, the action is context") runs before the full-post check.
So a whole new rental post that happens to say "đang thuê đến 15/12" while a summary is waiting is routed
to the correction path of the waiting listing instead of new_post: the new post lands on the wrong home.
Before BF2 the same text was new_post in every context (measured on main cec17f3).

Rule: the occupied-until step only claims text that would not otherwise be a new full post.
Short answers keep Task 2's behaviour (tests in test_bf2.py stay green).

Run from the tree root: python -m pytest <this file> -q -p no:cacheprovider
"""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("BF_ROOT") or os.getcwd())
sys.path.insert(0, str(ROOT))
os.environ.setdefault("LISTING_AI", "0")

FULL_POSTS = [
    "Cho thuê căn hộ 2PN tại Monarchy, đường Trần Hưng Đạo, quận Sơn Trà. Diện tích 70m2, full nội thất, "
    "view sông. Giá 12 triệu/tháng. Hiện đang thuê đến 15/12, xem nhà liên hệ 0905123456.",
    "Cho thuê nhà nguyên căn 3 tầng kiệt Nguyễn Văn Linh, Hải Châu, 3PN 3WC, giá 15tr/tháng. "
    "Khách đang thuê tới tháng 12, có thể xem trước. LH 0905123457",
    "Cho thuê căn hộ studio Hòa Bình Green, Sơn Trà, 35m2, giá 6,5 triệu. Hết hợp đồng 15/12, "
    "nhận khách từ 16/12. Liên hệ 0905123458",
]
SHORT_ANSWERS = ["đang thuê đến 15/12", "khách đang thuê tới tháng 12", "hết hợp đồng 15/12"]
CONTEXTS = [{"pending_listing": True}, {"field_name": "available_from"}]


@pytest.fixture(scope="module")
def route(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("bf2r2") / "t.db"
    old = os.environ.get("BOT_DB_PATH")
    os.environ["BOT_DB_PATH"] = str(db_path)
    from core import config
    old_cfg = getattr(config, "DB_PATH", None)
    config.DB_PATH = str(db_path)
    import db
    db.init_db(str(db_path))
    from db import paste_drafts
    yield paste_drafts.route_intake
    config.DB_PATH = old_cfg
    if old is None:
        os.environ.pop("BOT_DB_PATH", None)
    else:
        os.environ["BOT_DB_PATH"] = old


def test_control_full_posts_are_new_posts_with_nothing_waiting(route):
    for text in FULL_POSTS:
        assert route(text, 1, context={})[0] == "new_post", text[:60]


@pytest.mark.parametrize("ctx", CONTEXTS, ids=["pending_listing", "field_available_from"])
@pytest.mark.parametrize("i", range(len(FULL_POSTS)))
def test_a_whole_new_post_with_an_occupied_until_phrase_stays_a_new_post(route, ctx, i):
    action, _ = route(FULL_POSTS[i], 1, context=dict(ctx))
    assert action == "new_post", (FULL_POSTS[i][:60], ctx, action)


@pytest.mark.parametrize("ctx", CONTEXTS, ids=["pending_listing", "field_available_from"])
@pytest.mark.parametrize("text", SHORT_ANSWERS)
def test_a_short_answer_still_goes_to_the_waiting_listing(route, ctx, text):
    action, _ = route(text, 1, context=dict(ctx))
    assert action == "context", (text, ctx, action)
