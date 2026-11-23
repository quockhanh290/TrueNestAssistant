"""Decision 54 end to end: REAL RID posts with REAL RID photos of the same post.

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

Real: the post's text, its district, bedrooms and area, its photos. Every hash is photos.compute_dhash of the photo file,
a second broker's copy is that file re-encoded (the way a forward arrives), stored by db.add_photo_hash.
Substituted: price and broker (the case under test), phone-like numbers, handles, links and contact lines of the text
(removed before it reaches the temporary DB), and the required fields the RID fixture does not carry (good_parsed).
Not covered: forwarding through Telegram, the parser, downloading and serving the photo bytes.
Never print a post text: assertions of the cases using this harness show ids and numbers only.
"""
import collections
import io
import json
import os
import pathlib
import re

import pytest

from khorule_renter_harness import _photos, good_parsed, sql

FIXTURES = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "e2e" / "fixtures"
COMPARABLE_POSTS = 5
HOME_PHOTOS = 6
# which photos of the post each copy has: a photo is never shared by three brokers (it would stop counting)
LAYOUT = {2: ((0, 1, 2, 3, 4, 5), (0, 1, 2, 3, 4, 5)), 3: ((0, 1, 2, 3), (0, 1, 4, 5), (2, 3, 4, 5))}
CONTACT = re.compile(r"liên hệ|lien he|\blh\b|contact|zalo|whats|telegram|kakao|wechat|call|inbox|phone|hotline|sđt",
                     re.I)
_POSTS = []


def scrub(text):
    kept = "\n".join(line for line in text.splitlines() if not CONTACT.search(line))
    kept = re.sub(r"https?://\S+|\bt\.me/\S+|@[\w.]+", " ", kept)
    return re.sub(r"\+?\d(?:[\s().-]*\d){7,}", " ", kept).strip() or "RID post"


def _far(value, taken):
    return all((int(value, 16) ^ int(other, 16)).bit_count() > 10 for other in taken)


def _resent(path):
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB").resize((max(9, int(im.width * 0.85)), max(8, int(im.height * 0.85))))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=70)
    buf.seek(0)
    return buf


def posts():
    """[home post, five comparable posts]: 2 bedrooms in Hải Châu, all photos far from each other."""
    if _POSTS:
        return _POSTS
    from media import photos
    folder = os.environ.get("E2E_RID_PHOTOS") or r"D:\TrueNest\TrueNestAssistant\photos"
    files = collections.defaultdict(list)
    for item in json.loads((FIXTURES / "rid_photo_manifest.json").read_text(encoding="utf-8"))["photos"]:
        path = os.path.join(folder, item["file"])
        if os.path.exists(path):
            files[item["rid"]].append(path)
    texts = [x for x in json.loads((FIXTURES / "rid_texts.json").read_text(encoding="utf-8"))["items"]
             if x["beds"] == 2 and x["district"] == "Hải Châu" and files[x["rid"]]]
    texts.sort(key=lambda x: -len(files[x["rid"]]))          # the post with most photos is the home
    out, taken = [], []
    for item in texts:
        pics = []
        for path in files[item["rid"]]:
            own, resent = photos.compute_dhash(path), photos.compute_dhash(_resent(path))
            if not own or not resent or int(own, 16).bit_count() in (0, 64):
                continue
            if (int(own, 16) ^ int(resent, 16)).bit_count() > 5:
                continue
            others = taken + [h for pair in pics for h in pair]
            if _far(own, others) and _far(resent, others):
                pics.append((own, resent))
        if len(pics) < (1 if out else HOME_PHOTOS):
            continue
        out.append({"text": scrub(item["text"]), "area": item["area"], "pics": pics})
        taken += [h for pair in pics for h in pair]
        if len(out) == 1 + COMPARABLE_POSTS:
            _POSTS.extend(out)
            return _POSTS
    pytest.fail("not enough real RID posts with photos in %s (%d usable); set E2E_RID_PHOTOS" % (folder, len(out)))


def listed(rw, uid, million, post, which, resent=False, status=None):
    price = int(round(million * 1_000_000))
    lid = rw.home(uid, price, 2, "Hải Châu")
    parsed = good_parsed(price_vnd=price, area_m2=post["area"] or 65)
    kept = json.loads(next(iter(_photos(rw, lid))) or "[]")[:len(which)]
    urls = ["https://img.test/rid/%s/%d.jpg" % (lid.replace(":", "-"), i) for i in range(len(which))]
    for i, url in enumerate(urls):
        if i < len(kept) and isinstance(kept[i], dict):
            kept[i]["web_url"] = url
        else:
            kept.append({"id": "rid%d" % i, "web_url": url})
    sql(rw, "UPDATE tg_listings SET raw_text=?, parsed=?, photos=?, photo_hashes='{}' WHERE id=?",
        (post["text"], json.dumps(parsed, ensure_ascii=False), json.dumps(kept), lid))
    from db import add_photo_hash
    for url, index in zip(urls, which):
        assert add_photo_hash(lid, url, post["pics"][index][1 if resent else 0], path=rw.path), "hash not stored"
    if status:
        rw.set_status(lid, status)
    return lid


def real_home(rw, brokers, millions):
    """One real post listed by several brokers, the photos of the later ones re-encoded."""
    post = posts()[0]
    ids = [listed(rw, uid, million, post, which, resent=i > 0)
           for i, (uid, million, which) in enumerate(zip(brokers, millions, LAYOUT[len(millions)]))]
    from db import public_stock, same_unit
    assert len(same_unit.same_unit_groups(ids, rw.path)) == 1, "fixture: one real home by rule F"
    short = [i for i, lid in enumerate(ids) if not public_stock.eligible(rw.db.get_listing(lid))]
    assert not short, "fixture: every copy up to the bar"
    return ids


def real_area(rw, broker, millions):
    """Comparable homes, one price each, from other real posts. 'uncertain': counted by the area (decision 17) and on
    neither stock, so the home under test is the only card."""
    ids = [listed(rw, broker, million, post, range(len(post["pics"])), status="uncertain")
           for million, post in zip(millions, posts()[1:])]
    from db import same_unit
    assert len(same_unit.same_unit_groups(ids, rw.path)) == len(ids), "fixture: each post is its own home"
    return ids
