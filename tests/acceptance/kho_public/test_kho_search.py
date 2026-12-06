"""KHO-M24 o tim kiem (Khanh 25/11 "lam theo mau, co o tim kiem"; dieu phoi OK phuong an (a) 25/11):
GET /api/kho?q=... loc phia may chu. Pham vi khop (va CHI pham vi nay): phuong + quan + ten loai nha (vi+en) + "N PN"/"N BR",
bo dau, chu thuong, d/đ nhu nhau; moi tu cua q phai xuat hien. KHONG tim theo duong, toa nha, mo ta (kho chi cong khai
toi muc phuong, D13/D34). q dai hon 60 ky tu bi cat. Rong = nhu cu. Ket hop bo loc cu va chia trang.
Spec .coord/kho-public-mock24/spec.md muc 5."""
import time
from urllib.parse import quote

from kho_public_harness import A, B, C, D, add, db  # noqa: F401
from test_api import web  # noqa: F401

BROKERS = [A, B, C, D]


def _h(i):
    return (0x0101010101010101 * (i + 1) + i * 977) % (1 << 64)


def seed(db):
    # 22 homes in Hai Chau / Thach Thang (street Bach Dang, building Secret Tower: harness defaults), 2 PN, apartment
    for i in range(22):
        add(db, "hc%02d" % i, BROKERS[i % 4], hashes=[_h(i)], price_vnd=(9_000_000 + i * 100_000), district="Hải Châu",
            ward="Thạch Thang", bedrooms=2)
    # 1 villa in Ngu Hanh Son / My An, 4 PN, street Le Van Hien
    add(db, "vl", D, hashes=[_h(40)], price_vnd=40_000_000, district="Ngũ Hành Sơn", ward="Mỹ An", bedrooms=4,
        property_type="villa", house_floors=3, street="Le Van Hien", building_name="Ocean Villa")
    # 1 house in Son Tra / An Hai Bac, 3 PN
    add(db, "sh", C, hashes=[_h(41)], price_vnd=15_000_000, district="Sơn Trà", ward="An Hải Bắc", bedrooms=3,
        property_type="house", house_floors=3)


def q(web, query, ip):
    status, data, _ = web.get("/api/kho?" + query, headers={"X-Forwarded-For": ip})
    assert status == 200, (status, data)
    return data


def ids(data):
    return sorted(i["id"] for i in data["items"])


def test_q_empty_is_the_same_as_no_q(web, db):
    seed(db)
    base = q(web, "limit=50", "10.0.0.1")
    assert base["total"] == 24, "guard: the fixture really fills the danh mục"
    for empty in ("q=", "q=%20%20", "q=" + quote("   ")):
        assert ids(q(web, "limit=50&" + empty, "10.0.0.1")) == ids(base)


def test_q_matches_ward_district_type_and_bedrooms(web, db):
    seed(db)
    assert q(web, "q=" + quote("Mỹ An"), "10.0.1.1")["total"] == 1
    assert ids(q(web, "q=" + quote("ngũ hành sơn"), "10.0.1.1")) == ids(q(web, "q=villa", "10.0.1.1"))
    assert ids(q(web, "q=" + quote("biệt thự"), "10.0.1.1")) == ids(q(web, "q=villa", "10.0.1.1"))
    assert q(web, "q=" + quote("3 PN"), "10.0.1.1")["total"] == 1
    assert q(web, "q=" + quote("son tra nha"), "10.0.1.1")["total"] == 1, "every word must match, across fields"
    assert q(web, "q=" + quote("son tra villa"), "10.0.1.1")["total"] == 0


def test_q_never_matches_street_building_or_description(web, db):
    seed(db)
    for private in ("Bach Dang", "Secret Tower", "Le Van Hien", "Ocean Villa", "12 Bach Dang"):
        data = q(web, "q=" + quote(private), "10.0.2.1")
        assert data["total"] == 0, "%r must not find a home (address is public only to ward level)" % private


def test_q_with_and_without_accents_gives_the_same_result(web, db):
    seed(db)
    pairs = [("Thạch Thang", "thach thang"), ("Hải Châu", "HAI CHAU"), ("An Hải Bắc", "an hai bac"),
             ("Ngũ Hành Sơn", "ngu hanh son"), ("Căn hộ", "can ho")]
    for accented, plain in pairs:
        a, b = q(web, "limit=50&q=" + quote(accented), "10.0.3.1"), q(web, "limit=50&q=" + quote(plain), "10.0.3.2")
        assert a["total"] > 0 and ids(a) == ids(b), (accented, plain)


def test_q_longer_than_60_characters_is_cut(web, db):
    seed(db)
    head = "Mỹ An"
    long_q = head + " " * (61 - len(head)) + "zzzzzzzz"   # 'zzzzzzzz' starts at character 62
    assert len(long_q) > 60
    assert q(web, "q=" + quote(head + " zzzzzzzz"), "10.0.4.1")["total"] == 0, "control: the extra word blocks a match"
    assert q(web, "q=" + quote(long_q), "10.0.4.1")["total"] == 1, "words past 60 characters are dropped"


def test_q_combines_with_filters_sort_and_paging(web, db):
    seed(db)
    hc = quote("thach thang")
    p1 = q(web, "q=%s&limit=20&page=1&sort=price_asc" % hc, "10.0.5.1")
    p2 = q(web, "q=%s&limit=20&page=2&sort=price_asc" % hc, "10.0.5.1")
    assert p1["total"] == p2["total"] == 22
    assert len(p1["items"]) == 20 and len(p2["items"]) == 2, "home 21 and 22 are found on page 2"
    assert not set(ids(p1)) & set(ids(p2))
    assert [i["price_vnd"] for i in p2["items"]] == [11_000_000, 11_100_000]
    both = q(web, "q=%s&max_price=9500000" % hc, "10.0.5.1")
    assert both["total"] == 6, "q AND price filter (9.0 .. 9.5 M)"
    assert q(web, "q=%s&bedrooms=4" % hc, "10.0.5.1")["total"] == 0
    assert q(web, "q=%s&district=%s" % (quote("villa"), quote("Ngũ Hành Sơn")), "10.0.5.1")["total"] == 1


def _age(db, lid, days):
    import sqlite3
    import time
    from contextlib import closing
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=? WHERE id=?",
                     (time.time() - days * 86400, time.time() - days * 86400, lid))
        conn.commit()


def test_updated_at_comes_from_the_filtered_result(web, db):
    """Dieu phoi 25/11: dong phu 'N can . cap nhat <luc>' tinh tu du lieu that: lan cap nhat moi nhat TRONG KET QUA
    (sau q + bo loc), khong phai cua ca kho."""
    seed(db)
    _age(db, "vl", 5)
    everything = q(web, "limit=50", "10.0.6.1")
    villa = q(web, "limit=50&q=villa", "10.0.6.1")
    assert villa["total"] == 1
    # the kho entry time is max(created_at, confirmed_at, public_updated_at) of its copies (db/kho_review.py)
    assert abs(villa["facets"]["updated_at"] - (time.time() - 5 * 86400)) < 120, "the villa's own time"
    assert villa["facets"]["updated_at"] < everything["facets"]["updated_at"] - 4 * 86400, \
        "the villa alone was updated 5 days ago, the kho today"
    filt = q(web, "limit=50&district=%s" % quote("Ngũ Hành Sơn"), "10.0.6.1")
    assert filt["facets"]["updated_at"] == villa["facets"]["updated_at"], "same rule for the old filters"
    none = q(web, "q=zzzz", "10.0.6.1")
    assert none["total"] == 0 and not none["facets"]["updated_at"], "nothing found -> no update time"
