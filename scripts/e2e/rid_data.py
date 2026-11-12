"""Tin văn bản + ảnh THẬT của RID cho các kịch bản e2e (tất định, đọc từ fixtures/).

Tin bịa không giống đời thật nên bộ đọc luật/AI đọc khác; ảnh phẳng có dhash 0 nên mọi ảnh bị coi là một.
Nguồn: fixtures/rid_texts.json (build_rid_text_fixture.py) và fixtures/rid_photo_manifest.json."""
import json
import os

_ITEMS = []


def items():
    if not _ITEMS:
        path = os.path.join(os.path.dirname(__file__), "fixtures", "rid_texts.json")
        _ITEMS.extend(json.load(open(path, encoding="utf-8"))["items"])
    return _ITEMS


def text(i):
    """Tin RID thật theo chỉ số cố định trong m300 (0..299)."""
    return items()[i]["text"]


def item(i):
    return items()[i]


def pick(*, beds=None, district=None, price=None, nth=0, max_len=None):
    """Chỉ số tin RID đầu tiên (thứ nth) có thuộc tính đã cho; price=(lo, hi) tính theo VND."""
    hit = []
    for i, x in enumerate(items()):
        if beds is not None and x["beds"] != beds:
            continue
        if district is not None and x["district"] != district:
            continue
        if price is not None and not (x["price"] and price[0] <= x["price"] <= price[1]):
            continue
        if max_len is not None and len(x["text"]) > max_len:
            continue
        hit.append(i)
    return hit[nth]


def photo(key):
    """Ảnh thật RID (bytes JPEG) cho một khoá; khoá khác nhau cho ảnh khác nhau."""
    from scripts.e2e.fake_telegram import rid_photo_bytes
    return rid_photo_bytes(key)
