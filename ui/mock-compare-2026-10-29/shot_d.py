# Chup 4 anh 390px + do. Chay: python shot_d.py
import os, json
from playwright.sync_api import sync_playwright
os.chdir(os.path.dirname(os.path.abspath(__file__)))
URL = 'file:///' + os.path.abspath('D-mot-man-nhieu-kieu-xem.html').replace('\\', '/')
JOBS = [('D-moi-gioi-light.png', 'd1', 'light'), ('D-moi-gioi-dark.png', 'd1', 'dark'),
        ('D-so-sanh-light.png', 'd2', 'light'), ('D-so-sanh-dark.png', 'd2', 'dark')]
MEAS = '''(id)=>{const fr=document.getElementById(id),sc=fr.querySelector('.sc'),bot=fr.querySelector('.bot');
const r=sc.getBoundingClientRect(),b=bot.getBoundingClientRect();
const vis=[...sc.querySelectorAll('.vw')].find(v=>getComputedStyle(v).display!='none');
const last=fr.dataset.view=='cmp'?document.querySelector('#'+id+' #lastel'):vis.lastElementChild.lastElementChild||vis.lastElementChild;
const tbl=fr.querySelector('.tbl');
const o={viewport_h:Math.round(r.height),content_h:sc.scrollHeight,bot_top:Math.round(b.top-r.top),bot_h:Math.round(b.height),
 page_scrollW:document.documentElement.scrollWidth,page_clientW:document.documentElement.clientWidth,sc_scrollW:sc.scrollWidth,sc_clientW:sc.clientWidth};
if(fr.dataset.view=='cmp'&&tbl){const t=tbl.getBoundingClientRect();o.tbl_clientW=Math.round(t.width);o.tbl_scrollW=tbl.scrollWidth;o.tbl_h=Math.round(t.height);o.tbl_scrollH=tbl.scrollHeight}
return o}'''
with sync_playwright() as p:
    br = p.chromium.launch()
    for fn, cid, sch in JOBS:
        pg = br.new_page(viewport={'width': 390, 'height': 780})
        pg.goto(f'{URL}?scheme={sch}&solo={cid}'); pg.wait_for_timeout(500)
        pg.evaluate('document.fonts.ready')
        m = pg.evaluate(MEAS, cid)
        # cuon xuong day: phan tu cuoi con cach nut day bao nhieu
        m['last_bottom_gap_to_bot_at_scroll_end'] = pg.evaluate('''(id)=>{const fr=document.getElementById(id),sc=fr.querySelector('.sc');sc.scrollTop=sc.scrollHeight;
          const bot=fr.querySelector('.bot').getBoundingClientRect();
          const vis=[...sc.querySelectorAll('.vw')].find(v=>getComputedStyle(v).display!='none');
          const el=fr.dataset.view=='cmp'?fr.querySelector('#lastel'):vis.lastElementChild;
          return Math.round(bot.top-el.getBoundingClientRect().bottom)}''', cid)
        m['last_bottom_gap_at_scroll_top'] = pg.evaluate('''(id)=>{const fr=document.getElementById(id),sc=fr.querySelector('.sc');sc.scrollTop=0;
          const bot=fr.querySelector('.bot').getBoundingClientRect();
          const vis=[...sc.querySelectorAll('.vw')].find(v=>getComputedStyle(v).display!='none');
          const el=fr.dataset.view=='cmp'?fr.querySelector('#lastel'):vis.lastElementChild;
          return Math.round(bot.top-el.getBoundingClientRect().bottom)}''', cid)
        if cid == 'd2':
            m['tbl_last_row_gap_in_tbl'] = pg.evaluate('''()=>{const t=document.getElementById('tbl');t.scrollTop=t.scrollHeight;const tb=t.getBoundingClientRect(),l=document.getElementById('lastlbl').getBoundingClientRect();return Math.round(tb.bottom-l.bottom)}''')
            pg.evaluate("document.getElementById('tbl').scrollTop=0")
        print(fn, json.dumps(m))
        pg.screenshot(path=fn, full_page=False)
        pg.close()
    br.close()
