"""ENREGRESS (10/12): in phien ban + sha256 cua van ban dong y (consent_texts) cho vi/en o cay hien tai.

Chay trong cay can do (cwd = goc repo cua cay do):
    python <duong_dan>/enregress_consent_hash.py
Dung DB tam moi (BOT_DB_PATH), khong dung broker_bot.db. So hai cay: hash vi phai trung khi TOS/PRIVACY
version trung; hash en lech ma version khong doi = store_texts se bao ops va ghi text_id None cho MG en.
"""
import hashlib
import os
import sys
import tempfile

tmp = tempfile.mkdtemp(prefix="enregress_")
os.environ["BOT_DB_PATH"] = os.path.join(tmp, "x.db")
sys.path.insert(0, os.getcwd())

from db import consent  # noqa: E402
from db.core import init_db  # noqa: E402

init_db(os.environ["BOT_DB_PATH"])
print("TOS_VERSION", consent.TOS_VERSION, "PRIVACY_VERSION", consent.PRIVACY_VERSION)
for doc in ("tos", "privacy"):
    for lang in ("vi", "en"):
        try:
            body = consent._render_text(doc, lang, os.environ["BOT_DB_PATH"])
            print(doc, lang, hashlib.sha256(body.encode("utf-8")).hexdigest()[:16], len(body))
        except Exception as exc:  # noqa: BLE001
            print(doc, lang, "LOI", type(exc).__name__, exc)
try:
    from account.consent_text import TEXTS
    for code in sorted(TEXTS):
        for lang in ("vi", "en"):
            if lang in TEXTS[code]:
                v = TEXTS[code][lang]
                v = v if isinstance(v, str) else repr(v)
                print("TEXT", code, lang, hashlib.sha256(v.encode("utf-8")).hexdigest()[:16])
except Exception as exc:  # noqa: BLE001
    print("TEXTS LOI", exc)
