"""Render the ADMINCFG/Settings icon inventory at 96 px before and after the icon audit."""
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
V2 = ROOT / "webapp" / "static" / "v2"
OUT = ROOT / ".coord" / "admincfg"
BASE = "9dfa323"

BEFORE = [
    "users", "user", "wallet", "settings", "share", "clock", "doc", "bell", "calendar", "pencil",
    "chart", "card", "phone", "tag", "nodes", "lock", "wifi", "chevron", "close",
]
AFTER = [
    "users", "user", "wallet", "settings", "share", "timer", "doc", "listPlus", "bell", "moon",
    "mailPlus", "calendar", "clipboard", "pencil", "target", "circleDollar", "percent", "calendarClock",
    "landmark", "smartphone", "flask", "crown", "calendarPlus", "send", "languages", "scanText",
    "messageCircle", "gauge", "globe", "userCheck", "clock", "lock", "wifi", "tag", "chevron", "close",
]

STYLE = """
  * { box-sizing: border-box; }
  html, body { margin: 0; background: rgb(239, 244, 248); color: rgb(24, 34, 45); font-family: Arial, sans-serif; }
  main { width: 900px; padding: 24px; display: grid; grid-template-columns: repeat(5, 1fr); gap: 16px; }
  figure { height: 144px; margin: 0; border-radius: 14px; background: rgb(255, 255, 255); display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 10px; box-shadow: 0 1px 3px rgb(196, 207, 218); }
  svg { display: block; color: rgb(62, 82, 101); }
  figcaption { max-width: 148px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 14px; line-height: 18px; }
"""


def base_source():
    return subprocess.run(
        ["git", "show", f"{BASE}:webapp/static/v2/ui2.js"], cwd=ROOT, check=True,
        capture_output=True, text=True, encoding="utf-8",
    ).stdout


def render(browser, source, names, output):
    page = browser.new_page(viewport={"width": 900, "height": 800}, device_scale_factor=1)
    page.set_content(f"<style>{STYLE}</style><main></main><script>{source}</script>")
    missing = page.evaluate("""names => {
      const ui = window.TrueNestUI, main = document.querySelector('main'), absent = [];
      names.forEach(name => {
        if (!ui.ICON[name]) { absent.push(name); return; }
        const fig = document.createElement('figure');
        fig.innerHTML = ui.ICON[name](96) + '<figcaption></figcaption>';
        fig.querySelector('figcaption').textContent = name;
        main.appendChild(fig);
      });
      return absent;
    }""", names)
    if missing:
        raise RuntimeError("Missing icons: " + ", ".join(missing))
    page.screenshot(path=str(output), full_page=True)
    page.close()


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        render(browser, base_source(), BEFORE, OUT / "icons-sheet-before.png")
        render(browser, (V2 / "ui2.js").read_text(encoding="utf-8"), AFTER, OUT / "icons-sheet.png")
        browser.close()
    print(json.dumps({"before": BEFORE, "after": AFTER}, ensure_ascii=False))


if __name__ == "__main__":
    main()
