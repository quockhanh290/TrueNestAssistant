"""HLTRANS 23/11: dich lai mot so cap (can, ngon ngu) da luu bang duong dich binh thuong cua app.

Mac dinh chi xem truoc (in ban dich dang luu). --apply moi goi AI va ghi.
Chay trong thu muc release, voi env cua moi truong (BOT_DB_PATH, ANTHROPIC_API_KEY...):
  python scripts/dev/retranslate_items.py --pair tg:abc:en --pair tg:abc:ko [--backup /tmp/x.json] [--apply]
- Bo qua dong moi gioi sua tay (hand_edited=1): force=True se ghi de ca dong do.
- --backup: chep toan bang listing_translations ra JSON truoc khi ghi.
- Khong doi gi khac: chi translate_listing(force=True, include_extras=True) cho dung cac cap da neu.
"""
import argparse
import json
import os
import re
import sys
from contextlib import closing

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.getcwd())  # chep script ra ngoai release thi chay voi cwd = thu muc release

_PHONE = re.compile(r"(\+?\d[\d\s.\-()]{7,}\d)")


def _mask(text):
    return _PHONE.sub("[sdt]", str(text))


def _items(lid, lang):
    import db
    from db import translations
    src = ((db.get_listing(lid) or {}).get("parsed") or {}).get("highlights") or []
    row = translations.get_content_translation(lid, lang)
    return src, row


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pair", action="append", default=[], help="listing_id:lang (vd tg:abc123:en)")
    ap.add_argument("--backup", help="tep JSON chep bang listing_translations truoc khi ghi")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)
    pairs = [tuple(p.rsplit(":", 1)) for p in args.pair]
    if not pairs:
        ap.error("can it nhat mot --pair")
    from db.core import connect
    from ai import translate
    if args.apply:
        if not args.backup:
            ap.error("--apply can --backup")
        with closing(connect()) as conn:
            conn.row_factory = __import__("sqlite3").Row
            rows = [dict(r) for r in conn.execute("SELECT * FROM listing_translations")]
        with open(args.backup, "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False)
        print(f"backup rows={len(rows)} -> {args.backup}")
    done = skipped = failed = 0
    for lid, lang in pairs:
        src, row = _items(lid, lang)
        if row and row.get("hand_edited"):
            skipped += 1
            print(f"SKIP {lid} {lang}: hand_edited")
            continue
        before = list((row or {}).get("highlights") or [])
        if args.apply:
            translate.translate_listing(lid, lang, force=True, include_extras=True)
            _src, row2 = _items(lid, lang)
            after = list((row2 or {}).get("highlights") or [])
            ok = bool(row2) and row2.get("provider") == "ai" and not row2.get("content_stale") and len(after) == len(src)
            done += ok
            failed += not ok
        else:
            after = None
        print(f"== {lid} {lang}")
        for i, s in enumerate(src):
            b = before[i] if i < len(before) else ""
            line = f"  {_mask(s)} | truoc: {_mask(b)}"
            if after is not None:
                line += f" | sau: {_mask(after[i] if i < len(after) else '')}"
            print(line)
    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"[{mode}] pairs={len(pairs)} done={done} failed={failed} skipped={skipped}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
