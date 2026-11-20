"""20/11: bang chon anh: bai dan gan nhat dung DAU (nut va dong chu)."""
from db import paste_drafts
from intake import feat_intake


def _draft(i, created, text):
    return {"id": i, "created_at": created, "raw_text": text,
            "source": "text", "photo_file_ids": None,
            "parsed": {"name": text}}


def test_three_posts_newest_is_first_button_and_numbered_line():
    drafts = [_draft("a", 100, "Bai Cu"), _draft("b", 200, "Bai Giua"),
              _draft("c", 300, "Bai Moi")]
    targets = paste_drafts.summary_photo_targets(None, [], drafts)
    assert [t["id"] for t in targets] == ["c", "b", "a"]
    buttons, body = feat_intake._photo_choice_rows(targets, "h1")
    assert buttons[0][0].callback_data == "paste:pick:c:h1"
    assert buttons[0][0].text.startswith("1.")
    lines = body.splitlines()
    assert lines[0].startswith("1. ")
    assert lines[0].split(". ", 1)[1] == targets[0]["label"]
    assert lines[2].split(". ", 1)[1] == targets[2]["label"]


def test_listing_and_drafts_sorted_together_newest_first():
    listing = {"id": 7, "created_at": 150, "parsed": {"name": "Can Cho"}}
    drafts = [_draft("a", 100, "Bai Cu"), _draft("c", 300, "Bai Moi")]
    targets = paste_drafts.summary_photo_targets(listing, [], drafts)
    assert [t["id"] for t in targets] == ["c", 7, "a"]


def test_paged_first_page_holds_newest_and_saved_in_same_order():
    drafts = [_draft(f"d{i}", 100 + i, f"Bai {i}") for i in range(12)]
    targets = paste_drafts.photo_choice_targets(drafts)
    buttons, _ = feat_intake._photo_choice_rows(targets, "h2")
    assert buttons[0][0].callback_data == "paste:pick:d11:h2"
    entry = feat_intake._CHOICE_PAGES["h2"]
    assert entry["items"][0][1] == "paste:pick:d11:h2"
    assert entry["items"][-1][1] == "paste:pick:d0:h2"
