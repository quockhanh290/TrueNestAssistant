"""Do tung man khach thue. Chay: python measure.py  (server o localhost:8765, token gia cua rieng minh)."""
import hmac, hashlib, json, time, sys, os, urllib.parse, statistics
from playwright.sync_api import sync_playwright

S = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]            # thu muc bao cao
os.makedirs(OUT + "/shots", exist_ok=True)
BASE = "http://127.0.0.1:8765"
RID = "rr:4cad0e30ee10"
TOKEN = "test_renter_tok"
UID = 9119079238
TG_JS = open(S + "/tgweb.js", "rb").read()


def init_data():
    user = json.dumps({"id": UID, "first_name": "Khach", "language_code": "vi"}, separators=(",", ":"))
    d = {"auth_date": str(int(time.time())), "query_id": "AAtest", "user": user}
    check = "\n".join(f"{k}={v}" for k, v in sorted(d.items()))
    secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(d)


def hash_for(scheme):
    bg = "#17212b" if scheme == "dark" else "#ffffff"
    tp = json.dumps({"bg_color": bg, "text_color": "#ffffff" if scheme == "dark" else "#000000"})
    return ("#tgWebAppData=" + urllib.parse.quote(init_data(), safe="") + "&tgWebAppVersion=8.0&tgWebAppPlatform=android"
            "&tgWebAppThemeParams=" + urllib.parse.quote(tp, safe=""))


SCREENS = [
    ("hub", "/v2/me"),
    ("offers", f"/v2/offers/{RID}"),
    ("home", f"/v2/offers/{RID}/home/d2c51a80ed78"),
    ("schedule", f"/v2/schedule/{RID}"),
    ("booked", f"/v2/booked/{RID}"),
    ("history", f"/v2/history/{RID}"),
    ("privacy", "/v2/me/privacy"),
    ("kept", f"/v2/kept/{RID}"),
    ("contacts", f"/v2/contacts/{RID}"),
    ("debrief", f"/v2/debrief/{RID}"),
    ("share", "/s/KrTxVOd_aBcB"),
]

INIT_JS = """
window.__m = {cls: [], lcp: 0, fcp: 0, longtasks: 0, textlog: []};
try { new PerformanceObserver(l => { for (const e of l.getEntries()) { if (!e.hadRecentInput) window.__m.cls.push({t: Math.round(e.startTime), v: e.value, n: (e.sources||[]).map(s => { const n = s.node; return n ? (n.tagName||'#t') + (n.className && n.className.baseVal === undefined ? '.' + String(n.className).split(' ').slice(0,2).join('.') : '') : '?'; })}); } }).observe({type: 'layout-shift', buffered: true}); } catch (e) {}
try { new PerformanceObserver(l => { for (const e of l.getEntries()) window.__m.lcp = Math.round(e.startTime); }).observe({type: 'largest-contentful-paint', buffered: true}); } catch (e) {}
try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (e.name === 'first-contentful-paint') window.__m.fcp = Math.round(e.startTime); }).observe({type: 'paint', buffered: true}); } catch (e) {}
try { new PerformanceObserver(l => { for (const e of l.getEntries()) window.__m.longtasks += e.duration; }).observe({type: 'longtask', buffered: true}); } catch (e) {}
(function tick() { const a = document.getElementById('app'); const t = a ? a.innerText.length : 0; const im = a ? a.querySelectorAll('img').length : 0; window.__m.textlog.push([Math.round(performance.now()), t, im]); if (performance.now() < 25000) setTimeout(tick, 100); })();
"""

PROFILES = {
    "nhanh": None,   # khong gioi han mang
    "4g": {"latency": 150, "down": 1.6 * 1024 * 1024 / 8, "up": 750 * 1024 / 8},
}


def run_load(browser, path, scheme, profile, cpu=1, warm_ctx=None, shot=None, route_tg=True):
    ctx = warm_ctx or browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                          is_mobile=True, has_touch=True, color_scheme=scheme)
    page = ctx.new_page()
    page.add_init_script(INIT_JS)
    if route_tg:
        ctx.route("https://telegram.org/js/telegram-web-app.js",
                  lambda r: r.fulfill(status=200, content_type="application/javascript", body=TG_JS))
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    if PROFILES[profile]:
        p = PROFILES[profile]
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": p["latency"],
                                                      "downloadThroughput": p["down"], "uploadThroughput": p["up"]})
    if cpu != 1:
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": cpu})
    reqs = {}
    def on_resp(resp):
        reqs[resp.url] = resp.headers
    page.on("response", on_resp)
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page.on("console", lambda m: errs.append("console:" + m.text[:160]) if m.type == "error" else None)
    url = BASE + path + (hash_for(scheme) if path.startswith("/v2") else "")
    t0 = time.time()
    page.goto(url, wait_until="commit")
    try:
        page.wait_for_load_state("networkidle", timeout=45000)
    except Exception:
        pass
    time.sleep(1.2)
    wall = round((time.time() - t0) * 1000)
    m = page.evaluate("window.__m")
    res = page.evaluate("""performance.getEntriesByType('resource').map(e => ({u: e.name, i: e.initiatorType, s: Math.round(e.startTime), d: Math.round(e.responseEnd), ts: e.transferSize, es: e.encodedBodySize, ds: e.decodedBodySize, st: e.responseStatus}))""")
    nav = page.evaluate("(() => { const n = performance.getEntriesByType('navigation')[0]; return {dcl: Math.round(n.domContentLoadedEventEnd), load: Math.round(n.loadEventEnd)}; })()")
    fonts = page.evaluate("Array.from(document.fonts).filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.weight)")
    if shot:
        page.screenshot(path=shot)
    return page, ctx, dict(m=m, res=res, nav=nav, fonts=fonts, headers=reqs, wall=wall, errs=errs)


def summarize(r):
    res = r["res"]
    own = [x for x in res if x["u"].startswith(BASE)]
    api = [x for x in own if "/api/" in x["u"]]
    st = [x for x in own if "/static/" in x["u"]]
    # thoi diem thay noi dung: lan dau chu trong #app >= 60 ky tu va khong doi them 400ms sau do
    tl = r["m"]["textlog"]
    content = None
    for i, (t, n, im) in enumerate(tl):
        if n >= 60 and all(abs(x[1] - n) <= max(8, n * 0.05) for x in tl[i:i + 4]):
            content = t
            break
    last_api = max([x["d"] for x in api], default=0)
    slow = sorted(own, key=lambda x: -(x["d"] - x["s"]))[:3]
    return {
        "so_request": len(own),
        "kb_truyen": round(sum(x["ts"] for x in own) / 1024),
        "kb_giai_nen": round(sum(x["ds"] for x in own) / 1024),
        "kb_static": round(sum(x["ts"] for x in st) / 1024),
        "n_api": len(api),
        "api_ms": [(x["u"].replace(BASE, "")[:60], x["s"], x["d"]) for x in api],
        "fcp": r["m"]["fcp"], "lcp": r["m"]["lcp"],
        "thay_noi_dung_ms": content,
        "api_cuoi_xong_ms": last_api,
        "cls": round(sum(c["v"] for c in r["m"]["cls"]), 3),
        "cls_chi_tiet": r["m"]["cls"][:6],
        "longtask_ms": round(r["m"]["longtasks"]),
        "load": r["nav"]["load"],
        "cham_nhat": [(x["u"].replace(BASE, "")[:60], x["d"] - x["s"]) for x in slow],
        "fonts": r["fonts"],
        "errs": r["errs"][:4],
    }


if __name__ == "__main__":
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    results = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        # lay key cua mot can de mo man chi tiet
        for name, path in SCREENS:
            if only and name not in only:
                continue
            for prof, cpu in (("nhanh", 1), ("4g", 1), ("4g", 4)):
                runs = []
                n = 3 if prof == "4g" else 2
                for k in range(n):
                    page, ctx, r = run_load(browser, path, "light", prof, cpu)
                    runs.append(summarize(r))
                    page.close(); ctx.close()
                key = f"{name}|{prof}|cpu{cpu}"
                results[key] = runs
                med = statistics.median([x["thay_noi_dung_ms"] or 0 for x in runs])
                print(key, "request", runs[0]["so_request"], "KB", runs[0]["kb_truyen"], "noi dung(ms) med", med, "CLS", runs[0]["cls"], flush=True)
            # lan 2 (cache am) o 4g
            page, ctx, r = run_load(browser, path, "light", "4g", route_tg=False)
            page.close()
            page2, ctx2, r2 = run_load(browser, path, "light", "4g", warm_ctx=ctx, route_tg=False)
            results[f"{name}|4g-lan2|cpu1"] = [summarize(r2)]
            page2.close(); ctx.close()
            print(name, "lan2 request", results[f"{name}|4g-lan2|cpu1"][0]["so_request"], "KB", results[f"{name}|4g-lan2|cpu1"][0]["kb_truyen"], flush=True)
        browser.close()
    json.dump(results, open(OUT + "/measure.json", "w"), ensure_ascii=False, indent=1)
    print("XONG")
