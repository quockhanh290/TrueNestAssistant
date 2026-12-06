"""Đo tương phản khối nổi bật (phương án B) bằng màu tính thật trong trình duyệt, cả 4 bảng màu x sáng/tối."""
import sys, json, re, threading, http.server, functools, socketserver
from playwright.sync_api import sync_playwright
dist, out = sys.argv[1:3]
def rgb(s): return [float(x) for x in re.findall(r"[\d.]+", s)[:3]]
def lum(c):
    f = lambda v: (v/255)/12.92 if v/255 <= .03928 else ((v/255+.055)/1.055)**2.4
    r, g, b = map(f, c); return .2126*r+.7152*g+.0722*b
def cr(a, b):
    la, lb = sorted((lum(rgb(a)), lum(rgb(b))), reverse=True); return round((la+.05)/(lb+.05), 2)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Q, directory=dist)); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
rows = []
JS = """()=>{const g=e=>getComputedStyle(e);const r=[];for(const id of ['plan-free','plan-pre']){const p=document.getElementById(id);p.hidden=false;
const box=p.querySelector('.hlbox'),t=box.querySelector('.hlt'),li=box.querySelector('li');
r.push({plan:id,box_bg:g(box).backgroundColor,li_fg:g(li).color,tick:g(li,'::before').borderRightColor,hlt_bg:g(t).backgroundColor,hlt_fg:g(t).color,hlt_border:g(t).borderTopColor,card_bg:g(p).backgroundColor});}return r}"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 844})
    for pal in ("cl", "clm", "clo", "clb"):
        for sch in ("light", "dark"):
            pg.goto(f"http://127.0.0.1:{port}/index.html?lang=vi&scheme={sch}"); pg.wait_for_timeout(300)
            pg.evaluate(f"()=>{{const h=document.documentElement;h.dataset.palette='{pal}';h.dataset.scheme='{sch}'}}")
            for m in pg.evaluate(JS):
                rows.append({"palette": pal, "scheme": sch, "plan": m["plan"],
                             "chu_dong_tren_nen_khoi": cr(m["li_fg"], m["box_bg"]),
                             "dau_tick_tren_nen_khoi": cr(m["tick"], m["box_bg"]),
                             "chu_nhan_tren_nen_nhan": cr(m["hlt_fg"], m["hlt_bg"]),
                             "khoi_so_voi_the": cr(m["box_bg"], m["card_bg"]), "mau": m})
    b.close()
srv.shutdown()
json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for r in rows:
    if r["plan"] == "plan-pre": print(r["palette"], r["scheme"], r["chu_dong_tren_nen_khoi"], r["dau_tick_tren_nen_khoi"], r["chu_nhan_tren_nen_nhan"], r["khoi_so_voi_the"])
