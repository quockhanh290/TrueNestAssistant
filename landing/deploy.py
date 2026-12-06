"""LANDING4 (Khanh 05/12/2026): the one command that puts the landing on truenest.vn, then reads it back.

  python landing/deploy.py --target staging            # truenest.vn reads the staging server (today)
  python landing/deploy.py --target prod --bot https://t.me/<prod bot>
  python landing/deploy.py --target staging --dry-run  # build + local checks only, nothing uploaded

Steps: read the live numbers from <API>/api/public/landing (they become the printed fallback); build landing/dist;
upload with wrangler (Cloudflare Pages project truenest-landing, branch main); then fetch the three pages from the
site and check the Pages Function answered (header x-landing-numbers: live on the home page and the FAQ) and that the
visible text equals the text of a local build with the same numbers. Exit 1 when a check fails.
"""
import argparse
import html as _html
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as B  # noqa: E402

PROJECT = "truenest-landing"
LIVE_PAGES = {"index.html": "/", "TrueNest-hoi-dap.html": "/TrueNest-hoi-dap", "TrueNest-dieu-khoan.html": "/TrueNest-dieu-khoan"}
FUNCTION_PAGES = ("index.html", "TrueNest-hoi-dap.html")


def get(url, timeout=15, agent="truenest-landing-deploy"):
    req = urllib.request.Request(url, headers={"User-Agent": agent, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, dict((k.lower(), v) for k, v in r.getheaders()), r.read().decode("utf-8")


def live_numbers(api_base):
    try:
        status, _h, body = get(api_base + "/api/public/landing")
        data = json.loads(body)
        return data if status == 200 and isinstance(data, dict) else None
    except Exception as e:                                   # noqa: BLE001 - any failure means "use the file"
        print("canh bao: khong doc duoc so tu", api_base, "->", e)
        return None


def visible_text(page):
    """Text a reader sees in either language: no scripts/styles, no hidden waiver span, tags -> spaces."""
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S)
    t = re.sub(r'<span data-when="fee_waived" hidden>.*?</span>', " ", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\s+", " ", _html.unescape(t)).strip()
    # truenest.vn turns on Cloudflare's email hiding: an address is served as "[email protected]" (decoded in the browser)
    return re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}|\[email protected\]", "<email>", t)


def check_site(site, expected, tries=8, wait_s=10):
    """expected: page -> visible text. Returns the list of problems (empty = all good)."""
    problems = []
    for name, path in LIVE_PAGES.items():
        last = None
        for i in range(tries):
            try:
                status, headers, body = get(site + path + "?v=%d" % time.time())
                got = visible_text(body)
                live = headers.get("x-landing-numbers") == "live"
                need_live = name in FUNCTION_PAGES
                if status == 200 and got == expected[name] and (live or not need_live):
                    last = None
                    print("  ok", site + path, "| chu khop", len(got), "ky tu", "| function" if live else "")
                    break
                k = next((j for j in range(min(len(got), len(expected[name]))) if got[j] != expected[name][j]),
                         min(len(got), len(expected[name])))
                last = "%s: status %s, function %s, chu lech tai %d: %r / mong %r" % (
                    path, status, live, k, got[max(0, k - 50):k + 50], expected[name][max(0, k - 50):k + 50])
            except Exception as e:                           # noqa: BLE001
                last = "%s: %s" % (path, e)
            time.sleep(wait_s)
        if last:
            problems.append(last)
    return problems


def og_of(page):
    head = page[:page.find("</head>")]
    return dict(re.findall(r'<meta property="(og:[a-z:]+)" content="([^"]*)"', head))


def check_og(site, dist):
    """Link previews (Telegram's crawler), every page: no lang -> the og as built (Vietnamese); ?lang=en -> data-en."""
    problems = []
    for name, path in LIVE_PAGES.items():
        problems += check_og_page(site, path, (dist / name).read_text(encoding="utf-8"))
    return problems


def check_og_page(site, path, built):
    want_vi = og_of(built)
    want_en = dict(want_vi)
    for prop, en in re.findall(r'<meta property="(og:[a-z:]+)" content="[^"]*" data-en="([^"]*)"', built):
        want_en[prop] = _html.unescape(en)
    want_vi = {k: _html.unescape(v) for k, v in want_vi.items()}
    problems = []
    for q, want in (("", want_vi), ("?lang=en", want_en)):
        try:
            if not want_vi:
                problems.append("og %s: trang dung khong co the og" % path)
                break
            _s, _h, body = get(site + path + q, agent="TelegramBot (like TwitterBot)")
            got = {k: _html.unescape(v) for k, v in og_of(body).items()}
            if got != want:
                problems.append("og %s%s: %r / mong %r" % (path, q or " (vi)", {k: v for k, v in got.items() if want.get(k) != v},
                                                         {k: v for k, v in want.items() if got.get(k) != v}))
            else:
                print("  ok og", site + path + q, "|", got.get("og:title"), "|", got.get("og:image"), "|", got.get("og:locale"))
        except Exception as e:                               # noqa: BLE001
            problems.append("og %s: %s" % (q, e))
    return problems


def utf8_console():
    """ADMINFIX 06/12: Windows console cp1252 died on Vietnamese text / wrangler output (UnicodeEncodeError) unless
    PYTHONIOENCODING=utf-8 was set. Re-open stdout/stderr as UTF-8; a character the console cannot show becomes '?'."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def main(argv=None):
    utf8_console()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--target", choices=sorted(B.TARGETS), required=True)
    ap.add_argument("--bot", help="broker bot link (prod)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check-only", action="store_true", help="build locally, upload nothing, check the site")
    ap.add_argument("--site", help="check this site instead of the target's (e.g. the pages.dev address)")
    a = ap.parse_args(argv)
    target = B.TARGETS[a.target]
    api = target["api_base"]
    nums = live_numbers(api)
    print("so tu", api + ":", "co" if nums else "KHONG (dung src/numbers.json)")
    dist = HERE / "dist"
    try:
        ctx = B.build(dist, a.target, nums, a.bot or (nums or {}).get("bot_url") or None)
        B.write_function_env(a.target)
    except B.BuildError as e:
        print("LOI build:", e)
        return 1
    expected = {n: visible_text((dist / n).read_text(encoding="utf-8")) for n in B.PAGES}
    print("build xong:", dist, "| bot", ctx["bot"], "| phi mien" if ctx["numbers"].get("fee_waived") else "| thu phi")
    if a.dry_run:
        return 0
    if a.check_only:
        bad = check_site(a.site or target["site"], expected) + check_og(a.site or target["site"], dist)
        for p in bad:
            print("  LOI", p)
        print("KET QUA:", "DAT" if not bad else "CO LOI (%d)" % len(bad))
        return 1 if bad else 0
    cmd = ["npx", "--yes", "wrangler", "pages", "deploy", "dist", "--project-name", PROJECT, "--branch", "main",
           "--commit-dirty=true"]
    print("chay:", " ".join(cmd))
    r = subprocess.run(cmd, cwd=str(HERE), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       shell=(sys.platform == "win32"), timeout=600)
    print((r.stdout or "")[-1500:], (r.stderr or "")[-1500:])
    if r.returncode != 0:
        print("LOI: wrangler thoat", r.returncode)
        return 1
    m = re.search(r"https://[0-9a-f]+\.%s\.pages\.dev" % PROJECT, r.stdout or "")
    sites = [m.group(0)] if m else []
    sites.append(a.site or target["site"])
    bad = []
    for site in sites:
        print("kiem", site)
        bad += check_site(site, expected)
        bad += check_og(site, dist)
    for p in bad:
        print("  LOI", p)
    print("KET QUA:", "DAT" if not bad else "CO LOI (%d)" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
