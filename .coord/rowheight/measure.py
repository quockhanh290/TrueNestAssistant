import json, sys, hmac, hashlib, time
from urllib.parse import urlencode
def sign(token,uid):
    d={"auth_date":str(int(time.time())),"query_id":"AAH_rh","user":json.dumps({"id":uid,"first_name":"T"},separators=(",",":"))}
    chk=chr(10).join(f"{k}={v}" for k,v in sorted(d.items()))
    sec=hmac.new(b"WebAppData",token.encode(),hashlib.sha256).digest(); d["hash"]=hmac.new(sec,chk.encode(),hashlib.sha256).hexdigest(); return urlencode(d)
STUBJS=open(".coord/rowheight/stub.js",encoding="utf-8").read()
from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:8791"; B="8214732977"
PATHS=json.loads(sys.argv[1]) if len(sys.argv)>1 else []
W=[430,390]
JS=r"""
() => {
 const sel='[class*="row"],[class*="-cr"],[class*="adm-"],[class*="item"],[class*="card"],a[class*="tn-"]';
 const all=[...document.querySelectorAll(sel)].filter(e=>{const r=e.getBoundingClientRect();return r.height>=24&&r.width>200&&getComputedStyle(e).display!=='none'});
 const bad=e=>e.className.toString().split(/\s+/).some(c=>/(rows|list|group|grid|__)/.test(c))&&!e.className.toString().split(/\s+/).some(c=>/^(tn-row|tn-cr|row|me-row|cx-row)$/.test(c));
 const all2=all.filter(e=>!bad(e));const set=new Set(all2);
 const rows=all2.filter(e=>{let p=e.parentElement;while(p){if(set.has(p))return false;p=p.parentElement}return true});
 const out=rows.map(e=>{
  const cs=getComputedStyle(e),r=e.getBoundingClientRect();
  const leaves=[...e.querySelectorAll('*')].filter(x=>x.children.length===0&&x.textContent.trim()&&x.getBoundingClientRect().height>0);
  const mid=r.left+r.width*0.62;const tops=[...new Set(leaves.filter(x=>x.getBoundingClientRect().left<mid&&x.getBoundingClientRect().height>6).map(x=>Math.round(x.getBoundingClientRect().top/6)))];
  const t=leaves[0]; const tcs=t?getComputedStyle(t):null;
  const ic=e.querySelector('svg,img,.ico,[class*="icon"]'); const ir=ic?ic.getBoundingClientRect():null;
  return {cls:e.className.toString().slice(0,60),h:+r.height.toFixed(1),lines:tops.length,title:t?t.textContent.trim().slice(0,22):'',tf:tcs?tcs.fontSize+'/'+tcs.fontWeight:'',ic:ir?Math.round(ir.width)+'x'+Math.round(ir.height):'',pt:cs.paddingTop,pb:cs.paddingBottom,mh:cs.minHeight,ch:cs.height,tag:e.tagName}});
 // group headings
 const gh=[...document.querySelectorAll('[class*="grp"],[class*="group"],[class*="sec"],[class*="head"],h2,h3')].filter(e=>e.textContent.trim().length>0&&e.textContent.trim().length<40&&e.getBoundingClientRect().height>0&&!set.has(e)).map(e=>{const c=getComputedStyle(e);return {cls:e.className.toString().slice(0,40),tag:e.tagName,txt:e.textContent.trim().slice(0,24),fs:c.fontSize,fw:c.fontWeight,col:c.color,tt:c.textTransform}}).slice(0,8);
 return {rows:out,gh};
}
"""
HJS=r'''() => { const vs=[...document.querySelectorAll('section.view')]; const v=vs[vs.length-1]; const h=v&&v.querySelector('[data-page-header]'); if(!h) return {has:false,nviews:vs.length,first:v?v.firstElementChild&&v.firstElementChild.outerHTML.slice(0,80):null};
 const r=h.getBoundingClientRect(),c=getComputedStyle(h),t=h.querySelector('[data-page-title]'),tr=t.getBoundingClientRect(),tc=getComputedStyle(t);
 const e=document.elementFromPoint(tr.left+tr.width/2,tr.top+tr.height/2);
 return {has:true,txt:t.textContent,top:Math.round(r.top),h:Math.round(r.height),tw:Math.round(tr.width),disp:c.display,vis:c.visibility,op:c.opacity,color:tc.color,bg:getComputedStyle(document.body).backgroundColor,topEl:e?(e.tagName+'.'+e.className.toString().slice(0,30)):null,inHeader:!!(e&&h.contains(e)),nviews:vs.length,scroll:scrollY}}'''
STUB="window.Telegram=undefined;"
res={}
with sync_playwright() as pw:
    br=pw.chromium.launch()
    for w in W:
        for p in PATHS:
            pg=br.new_page(viewport={"width":w,"height":900},color_scheme="dark")
            pg.add_init_script(STUBJS.replace("__INIT__",json.dumps(sign("x",int(B))))); pg.route("**/*",lambda r:r.continue_() if r.request.url.startswith(BASE) else r.abort())
            sep='&' if '?' in p else '?'
            try:
                pg.goto(f"{BASE}/v2{p}{sep}x=1",wait_until="networkidle",timeout=15000)
                pg.wait_for_timeout(1200)
                d=pg.evaluate(JS); d['hdr']=pg.evaluate(HJS); res[f"{w}|{p}"]=d
            except Exception as e: res[f"{w}|{p}"]={"err":str(e)[:100]}
            pg.close()
json.dump(res,open(".coord/rowheight/raw.json","w",encoding="utf-8"),ensure_ascii=False,indent=0)
for k,v in res.items():
    print("##",k, v.get("err",""), json.dumps(v.get("hdr"),ensure_ascii=False))
    for r in v.get("rows",[]): print(" ",r["cls"],r["h"],"L%d"%r["lines"],r["tf"],r["ic"],r["pt"],r["pb"],"min",r["mh"],r["title"])
    for g in v.get("gh",[])[:3]: print("  GH",g["cls"],g["tag"],g["txt"],g["fs"],g["fw"],g["col"],g["tt"])
