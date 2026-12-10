"""GMAPPIN 10/12: pin, radius circle and chip colours of the renter request map must come from tokens.css (never black/empty).
Real tokens.css + the real NEAR_CSS from pages-r3-request.js, fake map cell, light and dark, 4 palettes; 390px screenshots go to GMAPPIN_SHOTS."""
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
V3 = HERE.parent / "webapp" / "static" / "v3"


def _near_css():
    src = (V3 / "pages-r3-request.js").read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(src) if "var NEAR_CSS =" in line)
    end = next(i for i in range(start, len(src)) if src[i].rstrip().endswith("';"))
    block = "\n".join(src[start:end + 1])
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    js = block.replace("var NEAR_CSS =", "const NEAR_CSS =") + "\nprocess.stdout.write(NEAR_CSS)"
    done = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=25, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return done.stdout


def test_every_colour_variable_used_by_the_near_map_is_defined_by_tokens():
    css = (V3 / "tokens.css").read_text(encoding="utf-8")
    defined = set(re.findall(r"(--[a-z0-9-]+)\s*:", css))
    for name in ("pages-r3-request.js", "gmap-near.js"):
        text = (V3 / name).read_text(encoding="utf-8")
        for var in set(re.findall(r"var\((--b-[a-z0-9-]+)", text)) | set(re.findall(r"'(--b-[a-z0-9-]+)'", text)):
            if name == "gmap-near.js" and var in ("--b-btn", "--b-btn-ink"):
                continue  # first-choice names that fall back to --b-primary / --b-on-primary
            assert var in defined, (name, var)
    assert "--b-btn" not in (V3 / "pages-r3-request.js").read_text(encoding="utf-8")


@pytest.mark.timeout(120)
def test_pin_circle_and_chip_are_not_black_in_light_and_dark(tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    css = (V3 / "tokens.css").read_text(encoding="utf-8")
    near = _near_css()
    html = ("<style>" + css + near + "</style><div class='r3'><div data-near-host><div class='r3-near'>"
            "<button class='r3-near__chip' aria-pressed='true'>1 km</button><button class='r3-near__chip' aria-pressed='false'>2 km</button>"
            "<div class='r3-near__map' data-near-map style='width:358px'><svg viewBox='0 0 100 100'><circle id='c' cx='50' cy='50' r='20' "
            "fill='var(--b-primary)' stroke='var(--b-primary)'/></svg><i class='r3-near__pin' style='left:50%;top:50%'></i></div></div></div></div>")
    out = Path(os.environ.get("GMAPPIN_SHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    bad = ("", "rgba(0, 0, 0, 0)", "rgb(0, 0, 0)")
    with sync.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as e:  # browser binary missing
            pytest.skip(str(e))
        page = browser.new_page(viewport={"width": 390, "height": 500})
        page.set_content(html)
        for scheme in ("light", "dark"):
            for pal in ("cl", "clm", "clo", "clb"):
                page.evaluate("([s,p]) => { document.documentElement.dataset.scheme = s; document.documentElement.dataset.palette = p; }", [scheme, pal])
                got = page.evaluate("""() => { const g = (s, k) => getComputedStyle(document.querySelector(s))[k];
                  return { pin: g('.r3-near__pin','backgroundColor'), pinEdge: g('.r3-near__pin','borderTopColor'),
                  chipBg: g('.r3-near__chip[aria-pressed=true]','backgroundColor'), chipInk: g('.r3-near__chip[aria-pressed=true]','color'),
                  circle: g('#c','fill'), circleStroke: g('#c','stroke') } }""")
                for k, v in got.items():
                    assert v not in bad, (scheme, pal, k, v)
                assert got["chipBg"] != got["chipInk"]
                if pal == "cl":
                    page.screenshot(path=str(out / f"gmappin-390-{scheme}.png"))
        browser.close()
