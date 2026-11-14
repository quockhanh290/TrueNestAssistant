import json, hashlib, os
from playwright.sync_api import sync_playwright
OUT = os.path.dirname(os.path.abspath(__file__))
B = "http://127.0.0.1:8791/v2"; Q = "demo=1&broker_id=900000001"
LID = "tg:36f97ede8918"
SCREENS = {"home": "/", "list": "/listings", "detail": "/listings/%s" % LID,
           "edit": "/listings/%s/edit" % LID, "dashboard": "/dashboard"}
JS = r"""() => {
 const cs = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
 const lum = h => { h=h.replace('#',''); if(h.length==3)h=h.split('').map(c=>c+c).join('');
   const v=[0,2,4].map(i=>parseInt(h.substr(i,2),16)/255).map(c=>c<=0.03928?c/12.92:Math.pow((c+0.055)/1.055,2.4));
   return 0.2126*v[0]+0.7152*v[1]+0.0722*v[2]; };
 const muted=cs('--c-muted'), surf=cs('--c-surface'), bg=cs('--c-bg');
 let cr=null, crbg=null; try{ const a=lum(muted), b=lum(surf), c=lum(bg);
   cr=(Math.max(a,b)+.05)/(Math.min(a,b)+.05); crbg=(Math.max(a,c)+.05)/(Math.min(a,c)+.05);}catch(e){}
 const rect = s => { const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); return {top:Math.round(r.top+scrollY),bottom:Math.round(r.bottom+scrollY),h:Math.round(r.height)}; };
 const fs = s => { const e=document.querySelector(s); return e? parseFloat(getComputedStyle(e).fontSize):null; };
 let small=0, minfs=99, minel=null, vis=0;
 const hist={};
 document.querySelectorAll('body *').forEach(e=>{ if(!e.childNodes.length) return;
   const hasText=[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim()); if(!hasText) return;
   const r=e.getBoundingClientRect(); if(!r.width||!r.height) return;
   const f=parseFloat(getComputedStyle(e).fontSize); vis++; hist[f]=(hist[f]||0)+1;
   if(f<12) small++; if(f<minfs){minfs=f;minel=e.className+'|'+e.textContent.trim().slice(0,25);} });
 const cards=[...document.querySelectorAll('.tn-list > *')].slice(0,3).map(e=>Math.round(e.getBoundingClientRect().height));
 const call=document.querySelector('[data-tile="call"]'); const cb=call?call.getBoundingClientRect():null;
 const bar=document.querySelector('[class*=bottom],[class*=actionbar],[class*=tn-bar]');
 return {scheme:document.documentElement.dataset.scheme, muted, surf, bg, contrast_muted_on_surface:cr, contrast_muted_on_bg:crbg,
  title:document.title, bodyH:document.documentElement.scrollHeight, price:rect('.tn-price'), price_fs:fs('.tn-price'), lc_price_fs:fs('.tn-lc__price-row'), lc_info_fs:fs('.tn-lc__info'),
  call_tile:cb?{top:Math.round(cb.top+scrollY),bottom:Math.round(cb.bottom+scrollY)}:null,
  hero:rect('.tn-detail__hero'), dhead:rect('.tn-dhead'), cardHeights:cards, n_lc:document.querySelectorAll('.tn-list > *').length,
  bottomBar: bar? (bar.className+' '+Math.round(bar.getBoundingClientRect().height)) : null,
  text_nodes:vis, small_lt12:small, min_fs:minfs, min_el:minel, fs_hist:hist,
  text:document.body.innerText.slice(0,160)}; }"""
res = {}; hashes = {}
with sync_playwright() as p:
    br = p.chromium.launch()
    for name, path in SCREENS.items():
        for sch in ("light", "dark"):
            ctx = br.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, color_scheme=sch)
            pg = ctx.new_page(); msgs=[]
            pg.on("pageerror", lambda e: msgs.append(str(e)))
            pg.goto("%s%s?%s" % (B, path, Q), wait_until="load")
            try: pg.wait_for_load_state("networkidle", timeout=6000)
            except Exception: pass
            try: pg.wait_for_function("!document.querySelector('.tn-skc,.tn-skb,[aria-label=\"Đang tải\"]') && document.querySelector('.tn-page,main')", timeout=150000)
            except Exception: msgs.append("TIMEOUT_STILL_LOADING")
            pg.wait_for_timeout(1500); pg.evaluate("document.fonts.ready.then(()=>1)"); pg.wait_for_timeout(500)
            for kind, fp in (("first", False), ("full", True)):
                fn = os.path.join(OUT, "%s-%s-%s.png" % (name, sch, kind))
                pg.screenshot(path=fn, full_page=fp)
                hashes[(name, kind, sch)] = hashlib.sha256(open(fn,"rb").read()).hexdigest()
            m = pg.evaluate(JS); m["errors"]=msgs; res["%s-%s" % (name, sch)] = m
            ctx.close()
    br.close()
diff = {}
for name in SCREENS:
    for kind in ("first","full"):
        diff["%s-%s" % (name, kind)] = hashes[(name,kind,"light")] != hashes[(name,kind,"dark")]
res["_hash_light_dark_differ"] = diff; res["_listing_id"] = LID
json.dump(res, open(os.path.join(OUT, "measure.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(diff)
