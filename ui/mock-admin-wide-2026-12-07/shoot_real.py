"""ADMINWIDE 07/12: chup man Quan tri THAT (code app, du lieu gia tests/_adminwide_fake.py) dung kho cua mau.
Dung: python shoot_real.py --root <repo> --out <thu muc> [--widths 1280x800,820x1180,390x844] [--schemes dark,light] [--only brokers,kho]
`--root` tro toi cay ma nguon (de chup ban goc origin/main so 390 truoc/sau). Khong cham DB that: DB tam, chan /api/admin bang du lieu gia."""
import argparse
import re
import os
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--widths", default="1280x800,820x1180")
ap.add_argument("--schemes", default="dark")
ap.add_argument("--only", default="")
a = ap.parse_args()
ROOT = Path(a.root).resolve()
os.environ["ADMINWIDE_NOW"] = "1796650000"   # co dinh de so 390 truoc/sau
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import _layout  # noqa: F401  (dat cac thu muc chu de len sys.path)
sys.path.insert(0, str(ROOT / "webapp"))
import tempfile
from core import config, group_gate
import db
import server
import api_admin
import _adminwide_fake as fake
from playwright.sync_api import sync_playwright

ADMIN = 790991
config.DB_PATH = os.path.join(tempfile.mkdtemp(prefix="adminwide_"), "shoot.db")
server.DEV_MODE = True
config.ADMIN_TELEGRAM_ID = ADMIN
group_gate.enabled = lambda: False
db.init_db()
db.get_or_create_broker(ADMIN, "adm", "Khanh")
settings = api_admin.get_settings_api(ADMIN, True)[0]
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]

FAKE_TG = (ROOT / "tests" / "test_v3fix_post.py").read_text(encoding="utf-8").split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
SCREENS = {"ql": "/", "tongquan": "/admin", "mg": "/admin/brokers", "kho": "/admin/khoreview", "ops": "/admin/ops", "pilot": "/admin/pilot", "thoigian": "/admin/timeline",
           "tien": "/admin/money", "nhatky": "/admin/log", "gioihan": "/admin/spam", "mgchon": "/admin/brokers/9101", "khopair": "/admin/khoreview/k0a/k0b"}
only = [x for x in a.only.split(",") if x]
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for scheme in a.schemes.split(","):
        for size in a.widths.split(","):
            w, h = [int(x) for x in size.split("x")]
            for name, path in SCREENS.items():
                if only and name not in only:
                    continue
                ctx = br.new_context(viewport={"width": w, "height": h}, has_touch=w < 640, is_mobile=w < 640)
                ctx.route("**/telegram-web-app.js", lambda r, *_: r.fulfill(status=200, content_type="application/javascript", body=re.sub(r'viewportHeight:\d+,viewportStableHeight:\d+', 'viewportHeight:%d,viewportStableHeight:%d' % (h, h), FAKE_TG).replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)))
                fake.install(ctx, settings)
                try:
                    ctx.clock.set_fixed_time(datetime.fromtimestamp(float(os.environ["ADMINWIDE_NOW"]), timezone.utc))
                except Exception:
                    pass
                page = ctx.new_page()
                page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (base, path, ADMIN), wait_until="networkidle")
                page.wait_for_timeout(1500)
                page.screenshot(path=str(out / ("%s-%s-%s.png" % (name, size, scheme))), full_page=(w < 640))
                ctx.close()
    br.close()
srv.shutdown()
print("xong", out)
