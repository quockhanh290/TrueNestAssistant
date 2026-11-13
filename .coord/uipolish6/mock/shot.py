from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); 
    for scheme in ("light","dark"):
        pg=b.new_page(viewport={"width":390,"height":700},color_scheme=scheme)
        pg.goto("file:///D:/TrueNest/TrueNestAssistant/.coord/uipolish6/mock/m.html"); pg.wait_for_timeout(500)
        pg.screenshot(path=f"D:/TrueNest/TrueNestAssistant/.coord/uipolish6/mock/mock-{scheme}.png",full_page=True)
    b.close()
