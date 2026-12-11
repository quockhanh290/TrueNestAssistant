"""Chup cac to HTML thanh PNG. Dung: shots.py <html_dir> <out_dir>"""
import glob, os, sys
from playwright.sync_api import sync_playwright
H, O = sys.argv[1], sys.argv[2]
os.makedirs(O, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1180, "height": 800})
    for f in sorted(glob.glob(os.path.join(H, "to-*.html"))):
        pg.goto("file:///" + f.replace("\\", "/"))
        pg.screenshot(path=os.path.join(O, os.path.basename(f)[:-5] + ".png"), full_page=True)
    b.close()
print(sorted(os.listdir(O)))
