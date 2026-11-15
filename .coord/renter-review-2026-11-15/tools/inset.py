import sys,os; sys.argv=["x","C:/tmp/dbg"]
import measure as M, shots as SH
from playwright.sync_api import sync_playwright
OUT="D:/TrueNest/TrueNestAssistant/.claude/worktrees/renter-review-440aa8/.coord/renter-review-2026-11-15/shots"
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for name,path in (("hub","/v2/me"),("offers","/v2/offers/"+M.RID),("schedule","/v2/schedule/"+M.RID),("share","/s/KrTxVOd_aBcB")):
        ctx,page=SH.new_page(b,"light")
        SH.goto(page,path,"light")
        page.evaluate("document.documentElement.style.setProperty('--tg-safe-area-inset-top','47px');document.documentElement.style.setProperty('--tg-content-safe-area-inset-top','56px')")
        import time; time.sleep(.5)
        r=page.evaluate("""(()=>{const h=document.querySelector('.tn-page-header');const app=document.getElementById('app')||document.body;
          const first=[...app.querySelectorAll('*')].find(e=>e.getBoundingClientRect().height>0&&e.innerText&&e.innerText.trim().length>0&&e.children.length<3);
          return {header:h?Math.round(h.getBoundingClientRect().height):null, headerBottom:h?Math.round(h.getBoundingClientRect().bottom):null, firstTextTop:first?Math.round(first.getBoundingClientRect().top):null, safeTop:getComputedStyle(document.documentElement).getPropertyValue('--safe-top')}})()""")
        print(name,r)
        page.screenshot(path=f"{OUT}/13-inset-{name}.jpg",type="jpeg",quality=70)
        ctx.close()
    b.close()
