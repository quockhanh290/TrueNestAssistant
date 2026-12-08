from playwright.sync_api import sync_playwright
import os
H=os.path.dirname(os.path.abspath(__file__))
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':390,'height':844},device_scale_factor=2)
    pg.goto('file:///'+H.replace(chr(92),'/')+'/bot.html'); pg.screenshot(path=os.path.join(H,'06-bot-broker.png')); b.close()
