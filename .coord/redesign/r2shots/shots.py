import sys, pathlib, tempfile, os, io, json
ROOT = pathlib.Path("D:/TrueNest/TrueNestAssistant")
sys.path[:0] = [str(ROOT), str(ROOT / "tests/acceptance/multi"), str(ROOT / "webapp")]
os.chdir(ROOT)
tmp = pathlib.Path(tempfile.mkdtemp(prefix="r2shots_"))
os.environ["PHOTO_DIR"] = str(tmp / "photos")
from _pytest.monkeypatch import MonkeyPatch
from mt_harness import Harness, Mini
import config, db, photos, listing_photos
from PIL import Image, ImageDraw, ImageFont
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(exist_ok=True, parents=True)
mp = MonkeyPatch()
h = Harness(mp, tmp)
assert str(tmp) in config.DB_PATH and "broker_bot.db" not in config.DB_PATH, config.DB_PATH
print("DB_PATH =", config.DB_PATH, "PHOTO_DIR =", photos.get_photo_dir())

def make_jpg(i, w=1200, h_=900):
    cols = [(200, 90, 60), (50, 120, 190), (70, 150, 90)]
    im = Image.new("RGB", (w, h_), cols[i % 3]); d = ImageDraw.Draw(im)
    d.rectangle([60, 60, w - 60, h_ - 60], outline=(255, 255, 255), width=8)
    d.line([0, 0, w, h_], fill=(255, 255, 255), width=6)  # diagonal shows distortion
    try: f = ImageFont.truetype("arial.ttf", 160)
    except Exception: f = ImageFont.load_default()
    d.text((120, 300), f"PHOTO {i+1}", fill=(255, 255, 255), font=f)
    b = io.BytesIO(); im.save(b, "JPEG", quality=88); return b.getvalue()

urls = []
for i in range(3):
    r = photos.store_photo_bytes(make_jpg(i), "image/jpeg")
    assert r, "store_photo_bytes failed"
    urls.append(r[0])
print("photo urls", urls, [photos.thumb_url(u) for u in urls])

me = h.broker(9555)
lids = []
for i in range(8):
    if i % 3 != 0:
        ents = listing_photos.add_entry([], web_url=urls[i % 3])
        lid = db.create_listing(me, status="submitted", photos=ents,
              raw_text=f"Cho thue can ho toa S{i}", parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9e6 + i * 5e5,
              "building_name": f"S{i}", "area_m2": 60.0, "furnishing": "full", "primary_phone": "0912345678"}, missing_fields=[])
    else:
        lid = h.listing(me, "S%d" % i, photos=False, price=9e6 + i * 5e5)
    lids.append(lid)
# one home missing bedrooms/area to test the "?" icons
lids.append(db.create_listing(me, status="submitted", photo_file_ids=[], raw_text="thieu thong so",
    parsed={"district": "Hải Châu", "price_vnd": 12e6, "building_name": "Thiếu số", "primary_phone": "0912345678"}, missing_fields=[]))
c = h.client(me, name="Lan"); h.client(me, name="Minh"); h.client(me, name="Hoa")
h.move_clock(5 * 86400)
empty = h.broker(9556)
ce = h.client(empty, name="Khách trống")  # client with no homes -> empty matches
h.move_clock(0)

def run(m, who, tag_prefix=""):
    pass

SCREENS = {  # name -> (path, empty path)
    "home": ("/", "/"),
    "list": ("/listings", "/listings"),
    "matches": (f"/clients/{c}/matches", f"/clients/{ce}/matches"),
    "detail": (f"/listings/{lids[1]}", f"/listings/tg:nonexistent00"),
}
m_full = Mini(h, me); m_empty = m_full
count = 0
def shot(m, name, state, scheme, full=False):
    global count
    m.page.screenshot(path=str(OUT / f"{name}__{state}__{scheme}.png")); count += 1
    if full:
        m.page.screenshot(path=str(OUT / f"{name}__{state}__{scheme}__full.png"), full_page=True); count += 1
def setscheme(m, scheme):
    m.page.add_init_script(f"window.addEventListener('DOMContentLoaded',()=>{{}});if(window.Telegram)window.Telegram.WebApp.colorScheme='{scheme}';")
def go(m, path, broker):
    m.page.goto(m.base + "/v2" + (path if path != "/" else "/") + f"?demo=1&broker_id={broker}", wait_until="domcontentloaded")
    m.page.wait_for_timeout(1800)
try:
    for scheme in ("light", "dark"):
        setscheme(m_full, scheme)
        for name, (p, pe) in SCREENS.items():
            go(m_full, p, me); shot(m_full, name, "loaded", scheme, full=True)
            go(m_empty, pe, empty); shot(m_empty, name, "empty", scheme)
            # network error
            m_full.route_hook = lambda r: (r.abort(), True)[1] if "/api/" in r.request.url else False
            go(m_full, p, me); shot(m_full, name, "neterr", scheme)
            # 401
            m_full.route_hook = lambda r: (r.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}'), True)[1] if "/api/" in r.request.url else False
            go(m_full, p, me); shot(m_full, name, "401", scheme)
            # loading: hold API requests
            held = []
            m_full.route_hook = lambda r: (held.append(r), True)[1] if "/api/" in r.request.url else False
            m_full.page.goto(m_full.base + "/v2" + p + f"?demo=1&broker_id={me}", wait_until="domcontentloaded")
            m_full.page.wait_for_timeout(1200); shot(m_full, name, "loading", scheme)
            print(name, scheme, "held api reqs:", len(held))
            for r in held:
                try: r.abort()
                except Exception: pass
            m_full.route_hook = None
        # select mode
        go(m_full, "/listings", me)
        m_full.page.click("[data-select-start]"); m_full.page.wait_for_timeout(500)
        shot(m_full, "select", "entered", scheme)
        picks = m_full.page.locator("[data-pick]:not([aria-disabled=true])")
        for i in range(min(2, picks.count())): picks.nth(i).click(); m_full.page.wait_for_timeout(200)
        m_full.page.wait_for_timeout(500)
        shot(m_full, "select", "picked2", scheme, full=True)
        # matches selected
        go(m_full, f"/clients/{c}/matches", me)
        sels = m_full.page.locator(".tn-sel:not([aria-disabled=true])")
        print("matches .tn-sel", sels.count())
        for i in range(min(2, sels.count())): sels.nth(i).click()
        m_full.page.wait_for_timeout(500); shot(m_full, "matches", "picked2", scheme, full=True)
finally:
    m_full.close(); mp.undo()
print("images", count)
