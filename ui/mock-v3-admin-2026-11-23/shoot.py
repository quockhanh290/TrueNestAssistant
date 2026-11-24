"""Chup moi man (390x844) sang + toi ghep ngang thanh mot PNG. Chay: python shoot.py [ten_man ...]"""
import os, sys
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "png")
os.makedirs(OUT, exist_ok=True)
SCREENS = {
    "01-hub": "aHub", "02-list": "aList", "03-pair": "aPair", "03b-pair-bang": "aPair2", "04-merge": "aMerge", "05-preview": "aPreview",
    "06-posted": "aPosted", "07-gallery": "aGallery", "08-labeled": "aLabeled", "09-stock": "aStock", "10-age": "aAge", "11-metrics": "aMetrics",
    "12-group": "aGroup", "12b-group-sheet": "aGroupSheet", "13-log": "aLog", "14-reviews": "aRev", "14b-review-one": "aRevOne",
    "15-st-loading": "aStLoad", "15-st-empty": "aStEmpty", "15-st-error": "aStErr", "15-st-401": "aSt401", "15-st-403": "aSt403",
    "16-dupupdate": "dDup", "16b-dupupdate-empty": "dDupEmpty", "17-xboard": "xBoard", "17b-xboard-empty": "xBoardEmpty",
}
want = sys.argv[1:]
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, scr in SCREENS.items():
        if want and name not in want and scr not in want:
            continue
        imgs = []
        for th in ("light", "dark"):
            pg = b.new_page(viewport={"width": 430, "height": 900}, device_scale_factor=2)
            pg.goto("file:///" + HERE.replace("\\", "/") + "/admin.html?theme=%s&screen=%s" % (th, scr))
            pg.wait_for_selector(".phone .scroll")
            pg.wait_for_timeout(250)
            f = os.path.join(OUT, "_%s_%s.png" % (name, th))
            pg.locator(".phone").screenshot(path=f)
            imgs.append(Image.open(f))
            pg.close()
        W = sum(i.width for i in imgs) + 24
        c = Image.new("RGB", (W, imgs[0].height), (128, 128, 128))
        x = 0
        for i in imgs:
            c.paste(i, (x, 0)); x += i.width + 24
        c.save(os.path.join(OUT, name + ".png"))
        for th in ("light", "dark"):
            os.remove(os.path.join(OUT, "_%s_%s.png" % (name, th)))
        print(name)
    b.close()
