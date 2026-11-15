"""Chup moi man 390px sang/toi + 3 trang thai (dang tai / loi mang / het phien 401). JPEG de nhe."""
import sys, os, time, json
sys.argv = [sys.argv[0], sys.argv[1]] + sys.argv[2:]
OUT = sys.argv[1]
import measure as M
from playwright.sync_api import sync_playwright

os.makedirs(OUT, exist_ok=True)
RID, KEY = M.RID, "d2c51a80ed78"
SCREENS = [
    ("01-hub", "/v2/me"),
    ("02-offers", f"/v2/offers/{RID}"),
    ("03-home", f"/v2/offers/{RID}/home/{KEY}"),
    ("05-schedule", f"/v2/schedule/{RID}"),
    ("06-booked", f"/v2/booked/{RID}"),
    ("07-history", f"/v2/history/{RID}"),
    ("08-privacy", "/v2/me/privacy"),
    ("09-kept", f"/v2/kept/{RID}"),
    ("10-contacts", f"/v2/contacts/{RID}"),
    ("11-debrief", f"/v2/debrief/{RID}"),
    ("12-share", "/s/KrTxVOd_aBcB"),
]


def new_page(browser, scheme, ctxkw=None):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                              has_touch=True, color_scheme=scheme)
    ctx.route("https://telegram.org/js/telegram-web-app.js",
              lambda r: r.fulfill(status=200, content_type="application/javascript", body=M.TG_JS))
    page = ctx.new_page()
    return ctx, page


def goto(page, path, scheme):
    url = M.BASE + path + (M.hash_for(scheme) if path.startswith("/v2") else "")
    page.goto(url, wait_until="commit")
    try:
        page.wait_for_load_state("networkidle", timeout=30000)
    except Exception:
        pass
    time.sleep(1.0)


def shot(page, name, full=False):
    page.screenshot(path=f"{OUT}/{name}.jpg", type="jpeg", quality=72, full_page=full)


if __name__ == "__main__":
    info = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name, path in ([] if os.environ.get('STATES_ONLY') else SCREENS):
            for scheme in ("light", "dark"):
                ctx, page = new_page(b, scheme)
                goto(page, path, scheme)
                shot(page, f"{name}-{scheme}")
                if scheme == "light":
                    shot(page, f"{name}-light-full", full=True)
                    info[name] = {"h": page.evaluate("document.documentElement.scrollHeight"),
                                  "text": page.evaluate("(document.getElementById('app')||document.body).innerText.slice(0,400)")}
                    # man so sanh: bam nut doi cach xem neu co
                    if name == "02-offers":
                        btn = page.query_selector("[data-view-toggle], [data-compare], [data-view='compare'], button:has-text('So sánh')")
                        info[name]["compare_btn"] = bool(btn)
                        if btn:
                            btn.click(); time.sleep(1.0); shot(page, "04-compare-light")
                ctx.close()
        # trang thai: loi mang / 401 / dang tai (chi sang)
        for name, path in SCREENS:
            if name.startswith("12"):
                continue
            for state in ("neterr", "dataerr", "401"):
                ctx, page = new_page(b, "light")
                def make(state):
                  def handler(route, *_):
                      is_text = "texts" in route.request.url
                      if state == "neterr":
                          route.abort("failed")
                      elif is_text:
                          route.continue_()
                      elif state == "dataerr":
                          route.abort("failed")
                      else:
                          route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
                  return handler
                if state != "loading":
                    page.route("**/api/renter/**", make(state))
                url = M.BASE + path + M.hash_for("light")
                if state == "loading":
                    cdp = ctx.new_cdp_session(page)
                    cdp.send("Network.enable")
                    cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 1500, "downloadThroughput": 1e6, "uploadThroughput": 1e6})
                    page.goto(url, wait_until="commit")
                    time.sleep(7.0)   # lan dau co noi dung la sau khi du tai JS; chup khi API dang cho
                else:
                    goto(page, path, "light")
                shot(page, f"{name}-{state}")
                info.setdefault(name, {})[state] = page.evaluate("(document.getElementById('app')||document.body).innerText.slice(0,200)")
                ctx.close()
        b.close()
    json.dump(info, open(OUT + ("/states-info.json" if os.environ.get("STATES_ONLY") else "/shots-info.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("XONG-SHOTS")
